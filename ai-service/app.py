"""
app.py — CareerGuide AI Microservice
=====================================
Flask endpoints:
  POST /analyze-gap   → SGI score and skill gap analysis
  POST /recommend     → Hybrid (cosine + CF) job recommendations
  POST /extract-skills→ NER-based skill extraction from free text
  GET  /health        → Service health + model status

On startup this service attempts to load:
  models/tfidf_vectorizer.pkl  — TF-IDF vectorizer from data_pipeline.py
  data/processed_jobs.json     — TF-IDF-weighted job records
  data/user_profiles.json      — 500 user profiles for collaborative filtering

When those files are absent the service falls back to the legacy
skills_ontology.json behaviour so existing integrations continue to work.
"""
from __future__ import annotations

import json
import logging
import os
import pickle
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from flask import Flask, jsonify, request
from flask_cors import CORS
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.neighbors import NearestNeighbors
from sklearn.decomposition import TruncatedSVD

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# ---------------------------------------------------------------------------
# spaCy (optional)
# ---------------------------------------------------------------------------
try:
    import spacy

    try:
        nlp = spacy.load("en_core_web_sm")
        logger.info("spaCy model 'en_core_web_sm' loaded.")
    except OSError:
        nlp = None
        logger.warning(
            "spaCy model 'en_core_web_sm' not found. "
            "Run: python -m spacy download en_core_web_sm"
        )
except ImportError:
    nlp = None
    logger.warning("spaCy not installed. /extract-skills will use fallback matching.")

# ---------------------------------------------------------------------------
# Service root directory
# ---------------------------------------------------------------------------
_SERVICE_DIR = Path(__file__).parent

# ---------------------------------------------------------------------------
# Load legacy skills_ontology.json (always needed as ultimate fallback)
# ---------------------------------------------------------------------------
_ONTOLOGY_PATH = _SERVICE_DIR / "skills_ontology.json"
with open(_ONTOLOGY_PATH, "r") as fh:
    _ontology_data: Dict[str, Any] = json.load(fh)

ALL_SKILLS: List[str] = []
SKILL_META: Dict[str, Dict[str, str]] = {}
for _domain, _skills in _ontology_data["domains"].items():
    for _skill in _skills:
        _name = _skill["name"].lower()
        if _name not in SKILL_META:
            ALL_SKILLS.append(_name)
            SKILL_META[_name] = {
                "name": _skill["name"],
                "domain": _domain,
                "category": _skill["category"],
                "description": _skill["description"],
            }

# ---------------------------------------------------------------------------
# Load TF-IDF vectorizer (Task 2)
# ---------------------------------------------------------------------------
_VECTORIZER_PATH = _SERVICE_DIR / "models" / "tfidf_vectorizer.pkl"
_tfidf_vectorizer = None
_tfidf_loaded = False

if _VECTORIZER_PATH.exists():
    try:
        with open(_VECTORIZER_PATH, "rb") as fh:
            _tfidf_vectorizer = pickle.load(fh)
        _tfidf_loaded = True
        logger.info("TF-IDF vectorizer loaded from %s", _VECTORIZER_PATH)
    except Exception as exc:
        logger.warning("Failed to load TF-IDF vectorizer: %s", exc)
else:
    logger.info(
        "TF-IDF vectorizer not found at %s — run data_pipeline.py first.", _VECTORIZER_PATH
    )

# ---------------------------------------------------------------------------
# Load processed jobs (Task 2)
# ---------------------------------------------------------------------------
_JOBS_PATH = _SERVICE_DIR / "data" / "processed_jobs.json"
_processed_jobs: List[Dict[str, Any]] = []
_job_index: Dict[str, Dict[str, Any]] = {}  # job_id → record
_jobs_loaded = False

if _JOBS_PATH.exists():
    try:
        with open(_JOBS_PATH, "r") as fh:
            _processed_jobs = json.load(fh)
        _job_index = {j["job_id"]: j for j in _processed_jobs}
        _jobs_loaded = True
        logger.info("Loaded %d processed jobs from %s", len(_processed_jobs), _JOBS_PATH)
    except Exception as exc:
        logger.warning("Failed to load processed_jobs.json: %s", exc)
else:
    logger.info("processed_jobs.json not found — run data_pipeline.py first.")

# ---------------------------------------------------------------------------
# Load user profiles + fit NearestNeighbors for CF (Task 2)
# ---------------------------------------------------------------------------
_PROFILES_PATH = _SERVICE_DIR / "data" / "user_profiles.json"
_user_profiles: List[Dict[str, Any]] = []
_profiles_loaded = False
_nn_model: Optional[NearestNeighbors] = None
_nn_skill_universe: List[str] = []
_nn_profile_vectors: Optional[np.ndarray] = None
_svd_model: Optional[TruncatedSVD] = None

MODEL_VERSION = "1.1.0-tfidf-cf"


def _build_profile_vector(skill_list: List[Dict[str, Any]], universe: List[str]) -> np.ndarray:
    """Convert a list of {name, weight} skills to a dense vector over the universe."""
    skill_map = {s["name"].lower(): float(s.get("weight", 0.5)) for s in skill_list}
    vec = np.zeros(len(universe))
    for i, skill_name in enumerate(universe):
        vec[i] = skill_map.get(skill_name.lower(), 0.0)
    return vec


def _load_user_profiles_and_build_nn() -> None:
    global _user_profiles, _profiles_loaded, _nn_model
    global _nn_skill_universe, _nn_profile_vectors

    if not _PROFILES_PATH.exists():
        logger.info("user_profiles.json not found — run data_pipeline.py first.")
        return

    try:
        with open(_PROFILES_PATH, "r") as fh:
            _user_profiles = json.load(fh)
        _profiles_loaded = True
        logger.info("Loaded %d user profiles from %s", len(_user_profiles), _PROFILES_PATH)
    except Exception as exc:
        logger.warning("Failed to load user_profiles.json: %s", exc)
        return

    if not _user_profiles:
        return

    # Build a shared skill universe from all profile skills + ALL_SKILLS
    universe_set = set(ALL_SKILLS)
    for profile in _user_profiles:
        for sk in profile.get("skills", []):
            universe_set.add(sk["name"].lower())

    _nn_skill_universe = sorted(universe_set)

    # Build matrix: one row per profile
    matrix_rows = [
        _build_profile_vector(p.get("skills", []), _nn_skill_universe)
        for p in _user_profiles
    ]
    _nn_profile_vectors = np.vstack(matrix_rows)

    # Apply SVD (Task 2 / Fix 1)
    global _svd_model
    svd_path = _SERVICE_DIR / "models" / "svd_model.pkl"
    if svd_path.exists():
        try:
            with open(svd_path, "rb") as fh:
                _svd_model = pickle.load(fh)
            logger.info("Loaded SVD model from %s", svd_path)
        except Exception as exc:
            logger.warning("Failed to load SVD model: %s", exc)
    
    if _svd_model is None:
        _svd_model = TruncatedSVD(n_components=min(50, _nn_profile_vectors.shape[1] - 1))
        _svd_model.fit(_nn_profile_vectors)
        try:
            with open(svd_path, "wb") as fh:
                pickle.dump(_svd_model, fh)
            logger.info("Fitted and saved SVD model to %s", svd_path)
        except Exception as exc:
            logger.warning("Failed to save SVD model: %s", exc)

    _nn_profile_vectors_reduced = _svd_model.transform(_nn_profile_vectors)

    # Fit NearestNeighbors
    n_neighbors = min(26, len(_user_profiles))  # 25 + 1
    _nn_model = NearestNeighbors(n_neighbors=n_neighbors, metric="cosine", algorithm="brute")
    _nn_model.fit(_nn_profile_vectors_reduced)
    logger.info(
        "NearestNeighbors model fitted on %d profiles, skill universe size=%d, reduced to %d dimensions.",
        len(_user_profiles),
        len(_nn_skill_universe),
        _nn_profile_vectors_reduced.shape[1]
    )


_load_user_profiles_and_build_nn()

# ---------------------------------------------------------------------------
# Core math helpers
# ---------------------------------------------------------------------------

def build_skill_vector(user_skills: List[Dict[str, Any]], all_skill_names: List[str]) -> np.ndarray:
    """Build a dense skill vector from a skill list over an ordered universe."""
    skill_map: Dict[str, float] = {}
    for s in user_skills:
        name = s.get("name", "").lower().strip()
        weight = float(s.get("weight", s.get("proficiency", 0.0)))
        skill_map[name] = weight

    vec = np.zeros(len(all_skill_names))
    for i, skill in enumerate(all_skill_names):
        if skill.lower() in skill_map:
            vec[i] = skill_map[skill.lower()]
    return vec


def compute_sgi(user_vector: np.ndarray, job_vector: np.ndarray) -> float:
    """
    SGI(u, r) = 1 − cosine_similarity(S_u, S_r)
    SGI = 0 → perfect match; SGI = 1 → no match.
    """
    norm_u = np.linalg.norm(user_vector)
    norm_r = np.linalg.norm(job_vector)
    if norm_u == 0 or norm_r == 0:
        return 1.0
    cos_sim = float(np.dot(user_vector, job_vector) / (norm_u * norm_r))
    return round(max(0.0, min(1.0, 1.0 - cos_sim)), 4)


def get_matched_missing_skills(
    user_skills_list: List[Dict[str, Any]],
    job_requirements: List[Dict[str, Any]],
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Return matched and missing skills with metadata."""
    user_map = {
        s.get("name", "").lower(): float(s.get("weight", s.get("proficiency", 0.0)))
        for s in user_skills_list
    }
    job_map = {
        s.get("name", "").lower(): float(s.get("importance", s.get("tfidf_weight", s.get("weight", 0.5))))
        for s in job_requirements
    }

    matched: List[Dict[str, Any]] = []
    missing: List[Dict[str, Any]] = []

    for skill_name, importance in job_map.items():
        display_name = skill_name.title()
        for meta_key, meta in SKILL_META.items():
            if meta_key == skill_name or meta["name"].lower() == skill_name:
                display_name = meta["name"]
                break

        user_weight = user_map.get(skill_name, 0.0)
        if user_weight > 0:
            matched.append({"name": display_name, "user_weight": user_weight, "importance": importance})
        else:
            missing.append({"name": display_name, "importance": importance})

    missing.sort(key=lambda x: x["importance"], reverse=True)
    return matched, missing


# ---------------------------------------------------------------------------
# Collaborative Filtering helpers (Task 2)
# ---------------------------------------------------------------------------

def _get_cf_score_for_job(
    user_vector: np.ndarray,
    job_vector: np.ndarray,
    skill_universe: List[str],
    k: int = 15,
) -> Tuple[float, int]:
    """
    Find k nearest neighbour profiles and compute the CF score for a job.

    CF score = weighted mean of neighbors' SGI scores for this job,
               weighted by (1 - cosine distance) → neighbour similarity.

    Returns (cf_score, similar_user_count).
    """
    if _nn_model is None or _nn_profile_vectors is None:
        return -1.0, 0

    # Project user_vector onto the NN skill universe
    universe_set = {s.lower() for s in skill_universe}
    nn_vec = np.zeros(len(_nn_skill_universe))
    for i, skill in enumerate(_nn_skill_universe):
        if skill.lower() in universe_set:
            idx = skill_universe.index(skill) if skill in skill_universe else -1
            if 0 <= idx < len(user_vector):
                nn_vec[i] = user_vector[idx]

    if _svd_model is not None:
        nn_vec_reduced = _svd_model.transform(nn_vec.reshape(1, -1))
    else:
        nn_vec_reduced = nn_vec.reshape(1, -1)

    # Query NearestNeighbors (distances are cosine distances)
    distances, indices = _nn_model.kneighbors(
        nn_vec_reduced, n_neighbors=min(k + 1, len(_user_profiles))
    )
    distances = distances[0]
    indices = indices[0]

    # Filter out exact-match (distance ≈ 0) — likely the user themselves
    neighbour_sims_and_sgis: List[Tuple[float, float]] = []
    for dist, idx in zip(distances, indices):
        if dist >= 0.999:  # effectively orthogonal → skip
            continue
        sim = 1.0 - float(dist)
        neighbour_profile = _user_profiles[idx]

        # Build neighbour job vector in the NN universe
        n_skills = neighbour_profile.get("skills", [])
        # We need the job vector in the same universe; just reuse job_vector
        # by projecting: for the CF score we only need the SGI between
        # the neighbour's skill vector and this job.
        n_vec = _build_profile_vector(n_skills, _nn_skill_universe)

        job_in_nn_universe = np.zeros(len(_nn_skill_universe))
        # The job_vector is in `skill_universe`, map to NN universe
        for i, nn_skill in enumerate(_nn_skill_universe):
            if nn_skill in skill_universe:
                j_idx = skill_universe.index(nn_skill)
                if j_idx < len(job_vector):
                    job_in_nn_universe[i] = job_vector[j_idx]

        neighbour_sgi = compute_sgi(n_vec, job_in_nn_universe)
        neighbour_sims_and_sgis.append((sim, neighbour_sgi))

    if not neighbour_sims_and_sgis:
        return -1.0, 0

    total_sim = sum(s for s, _ in neighbour_sims_and_sgis)
    if total_sim == 0:
        cf_score = float(np.mean([sg for _, sg in neighbour_sims_and_sgis]))
    else:
        cf_score = sum(s * sg for s, sg in neighbour_sims_and_sgis) / total_sim

    return round(cf_score, 4), len(neighbour_sims_and_sgis)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/analyze-gap", methods=["POST"])
def analyze_gap():
    """
    Input:
      {
        user_skills: [{name, weight}],
        job_requirements: [{name, importance}],    # legacy
        job_id: "..."                              # optional: use TF-IDF weights
      }
    Output (envelope):
      { status, data: {sgi_score, matched_skills, missing_skills_ranked, confidence_score} }
    """
    data = request.json
    if not data:
        return jsonify({"status": "error", "error": "Missing request body"}), 400

    user_skills: List[Dict[str, Any]] = data.get("user_skills", [])
    job_requirements: List[Dict[str, Any]] = data.get("job_requirements", [])

    # If job_id is supplied and processed_jobs loaded, enrich requirements with TF-IDF weights
    job_id: Optional[str] = data.get("job_id")
    if job_id and _jobs_loaded and job_id in _job_index:
        tfidf_reqs = _job_index[job_id].get("required_skills", [])
        if tfidf_reqs:
            # Merge: TF-IDF weights take precedence; keep caller-supplied extras
            caller_skills = {r.get("name", "").lower(): r for r in job_requirements}
            merged: List[Dict[str, Any]] = []
            for req in tfidf_reqs:
                merged.append(
                    {"name": req["name"], "importance": req.get("tfidf_weight", 0.5)}
                )
                caller_skills.pop(req["name"].lower(), None)
            for extra in caller_skills.values():
                merged.append(
                    {"name": extra.get("name", ""), "importance": extra.get("importance", 0.3)}
                )
            job_requirements = merged

    # Build skill universe
    relevant_names = set(ALL_SKILLS)
    for s in user_skills:
        relevant_names.add(s.get("name", "").lower())
    for s in job_requirements:
        relevant_names.add(s.get("name", "").lower())
    skill_names_list = sorted(relevant_names)

    user_vector = build_skill_vector(user_skills, skill_names_list)
    job_vector = build_skill_vector(
        [{"name": r.get("name"), "weight": r.get("importance", 0.5)} for r in job_requirements],
        skill_names_list,
    )

    sgi_score = compute_sgi(user_vector, job_vector)
    matched, missing = get_matched_missing_skills(user_skills, job_requirements)
    total_job_skills = len(job_requirements)
    confidence_score = round(len(matched) / total_job_skills, 4) if total_job_skills > 0 else 0.0

    payload = {
        "sgi_score": sgi_score,
        "matched_skills": matched,
        "missing_skills_ranked": missing,
        "confidence_score": confidence_score,
    }
    return jsonify({"status": "ok", "data": payload, **payload})


@app.route("/recommend", methods=["POST"])
def recommend():
    """
    Input:
      {
        user_id: "...",
        user_skills: [{name, weight}],
        all_jobs: [{id, required_skills: [{name, importance}]}],  # legacy / optional
        all_users: [...]                                           # ignored; using profiles.json
      }
    Output:
      {
        status: "ok",
        recommendations: [{
          job_id, sgi_score, cf_score, hybrid_score, final_score,
          confidence_score, matched_skills, missing_skills, explanation,
          similar_user_count
        }]
      }
    """
    data = request.json
    if not data:
        return jsonify({"status": "error", "error": "Missing request body"}), 400

    user_id: str = data.get("user_id", "")
    user_skills: List[Dict[str, Any]] = data.get("user_skills", [])
    all_jobs: List[Dict[str, Any]] = data.get("all_jobs", [])

    # If processed_jobs are loaded, merge/override with real TF-IDF data
    if _jobs_loaded and _processed_jobs:
        # Build a lookup from the caller-supplied jobs by id
        caller_job_map: Dict[str, Dict[str, Any]] = {}
        for job in all_jobs:
            caller_job_map[str(job.get("id", ""))] = job

        # Use processed_jobs as authoritative list, falling back to caller jobs
        enriched_jobs: List[Dict[str, Any]] = []
        for pjob in _processed_jobs:
            jid = pjob["job_id"]
            caller = caller_job_map.get(jid, {})
            enriched_jobs.append(
                {
                    "id": jid,
                    "title": pjob.get("title", caller.get("title", "")),
                    "required_skills": [
                        {"name": rs["name"], "importance": rs.get("tfidf_weight", 0.5)}
                        for rs in pjob.get("required_skills", [])
                    ]
                    or caller.get("required_skills", []),
                }
            )
        # Also include caller-supplied jobs that weren't in processed_jobs
        for jid, cjob in caller_job_map.items():
            if not any(j["id"] == jid for j in enriched_jobs):
                enriched_jobs.append(cjob)
        all_jobs = enriched_jobs
    elif not all_jobs:
        return jsonify(
            {
                "status": "error",
                "error": (
                    "No job data available. "
                    "Either supply all_jobs in request or run data_pipeline.py first."
                ),
            }
        ), 400

    # Build skill universe from user skills + all job requirements + ontology
    all_skill_names_set = set(ALL_SKILLS)
    for s in user_skills:
        all_skill_names_set.add(s.get("name", "").lower())
    for job in all_jobs:
        for req in job.get("required_skills", []):
            all_skill_names_set.add(req.get("name", "").lower())
    skill_names_list = sorted(all_skill_names_set)

    user_vector = build_skill_vector(user_skills, skill_names_list)

    results: List[Dict[str, Any]] = []
    for job in all_jobs:
        job_reqs: List[Dict[str, Any]] = job.get("required_skills", [])
        job_vector = build_skill_vector(
            [{"name": r.get("name"), "weight": r.get("importance", 0.5)} for r in job_reqs],
            skill_names_list,
        )

        cosine_score: float = compute_sgi(user_vector, job_vector)

        # ── Collaborative Filtering ──────────────────────────────────────────
        if _nn_model is not None:
            cf_score_raw, similar_user_count = _get_cf_score_for_job(
                user_vector, job_vector, skill_names_list, k=15
            )
            if cf_score_raw < 0:
                cf_score = cosine_score  # absolute fallback
                similar_user_count = 0
            else:
                cf_score = cf_score_raw
        else:
            cf_score = cosine_score
            similar_user_count = 0

        # ── Hybrid score (0.8 content + 0.2 collaborative) ──────────────────
        hybrid_score = round(0.8 * cosine_score + 0.2 * cf_score, 4)

        matched, missing = get_matched_missing_skills(user_skills, job_reqs)
        total_req = len(job_reqs)
        confidence = round(len(matched) / total_req, 4) if total_req > 0 else 0.0
        readiness_pct = round((1 - hybrid_score) * 100, 1)

        matched_names = [m["name"] for m in matched]
        missing_names = [m["name"] for m in missing]
        explanation = (
            f"You are {readiness_pct}% ready for this role. "
            f"You have: {', '.join(matched_names) if matched_names else 'None of the required skills yet'}. "
            f"You need to learn: {', '.join(missing_names[:5]) if missing_names else 'Nothing — you meet all requirements!'}."
        )

        results.append(
            {
                "job_id": str(job.get("id", "")),
                "sgi_score": cosine_score,
                "cf_score": cf_score,
                "hybrid_score": hybrid_score,
                "final_score": hybrid_score,       # backward-compat alias
                "confidence_score": confidence,
                "matched_skills": matched_names,
                "missing_skills": [{"name": m["name"], "importance": m["importance"]} for m in missing],
                "explanation": explanation,
                "similar_user_count": similar_user_count,
            }
        )

    results.sort(key=lambda x: x["hybrid_score"])
    top5 = results[:5]

    return jsonify({"status": "ok", "recommendations": top5})


@app.route("/extract-skills", methods=["POST"])
def extract_skills():
    """
    Input:  { text: "..." }
    Output: { status, data: { skills_found: [{name, category, confidence, domain}] } }
    """
    data = request.json
    if not data:
        return jsonify({"status": "error", "error": "Missing request body"}), 400

    text: str = data.get("text", "")
    if not text:
        return jsonify({"status": "ok", "data": {"skills_found": []}, "skills_found": []}), 200

    found_skills: List[Dict[str, Any]] = []
    text_lower = text.lower()

    # Pattern matching against ontology
    for skill_lower, meta in SKILL_META.items():
        if skill_lower in text_lower:
            idx = text_lower.find(skill_lower)
            before = text_lower[idx - 1] if idx > 0 else " "
            after = (
                text_lower[idx + len(skill_lower)]
                if idx + len(skill_lower) < len(text_lower)
                else " "
            )
            if not before.isalpha() and not after.isalpha():
                found_skills.append(
                    {
                        "name": meta["name"],
                        "category": meta["category"],
                        "domain": meta["domain"],
                        "confidence": 0.95,
                    }
                )

    # spaCy NER enhancement
    if nlp and text:
        doc = nlp(text[:10_000])
        for ent in doc.ents:
            ent_lower = ent.text.lower().strip()
            if ent_lower in SKILL_META and not any(s["name"].lower() == ent_lower for s in found_skills):
                meta = SKILL_META[ent_lower]
                found_skills.append(
                    {
                        "name": meta["name"],
                        "category": meta["category"],
                        "domain": meta["domain"],
                        "confidence": 0.80,
                    }
                )

    # Deduplicate
    seen: set = set()
    unique_skills: List[Dict[str, Any]] = []
    for s in found_skills:
        key = s["name"].lower()
        if key not in seen:
            seen.add(key)
            unique_skills.append(s)

    payload = {"skills_found": unique_skills}
    return jsonify({"status": "ok", "data": payload, **payload})


@app.route("/health", methods=["GET"])
def health():
    """
    Returns service health and model loading status.
    """
    return jsonify(
        {
            "status": "ok",
            "skills_loaded": len(ALL_SKILLS),
            "tfidf_loaded": _tfidf_loaded,
            "profiles_loaded": _profiles_loaded,
            "jobs_loaded": _jobs_loaded,
            "job_count": len(_processed_jobs),
            "profile_count": len(_user_profiles),
            "model_version": MODEL_VERSION,
            "cf_enabled": _nn_model is not None,
        }
    )


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=os.getenv("FLASK_ENV") != "production")
