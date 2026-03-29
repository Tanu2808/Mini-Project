import json
import os
import numpy as np
from flask import Flask, request, jsonify
from flask_cors import CORS
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer

app = Flask(__name__)
CORS(app)

# Load skills ontology
ONTOLOGY_PATH = os.path.join(os.path.dirname(__file__), "skills_ontology.json")
with open(ONTOLOGY_PATH, "r") as f:
    ontology_data = json.load(f)

# Build flat skill list and name-to-domain/category mapping
ALL_SKILLS = []
SKILL_META = {}
for domain, skills in ontology_data["domains"].items():
    for skill in skills:
        name = skill["name"].lower()
        if name not in SKILL_META:
            ALL_SKILLS.append(name)
            SKILL_META[name] = {
                "name": skill["name"],
                "domain": domain,
                "category": skill["category"],
                "description": skill["description"]
            }

# Try to load spaCy for skill extraction
try:
    import spacy
    try:
        nlp = spacy.load("en_core_web_sm")
    except OSError:
        nlp = None
        print("WARNING: spaCy model 'en_core_web_sm' not found. Run: python -m spacy download en_core_web_sm")
except ImportError:
    nlp = None
    print("WARNING: spaCy not installed. /extract-skills will use fallback matching.")


def build_skill_vector(user_skills: list, all_skill_names: list) -> np.ndarray:
    """
    Build a dense skill vector from user skills list.
    Each dimension = a skill name; value = proficiency/importance weight (0.0–1.0).
    """
    skill_map = {}
    for s in user_skills:
        name = s.get("name", "").lower().strip()
        weight = float(s.get("weight", s.get("proficiency", 0.0)))
        skill_map[name] = weight

    vector = np.zeros(len(all_skill_names))
    for i, skill in enumerate(all_skill_names):
        if skill in skill_map:
            vector[i] = skill_map[skill]
    return vector


def compute_sgi(user_vector: np.ndarray, job_vector: np.ndarray) -> float:
    """
    SGI(u,r) = 1 - cosine_similarity(Su, Sr)
    SGI of 0 = perfect match. SGI of 1 = no match.
    """
    norm_u = np.linalg.norm(user_vector)
    norm_r = np.linalg.norm(job_vector)
    if norm_u == 0 or norm_r == 0:
        return 1.0
    cos_sim = np.dot(user_vector, job_vector) / (norm_u * norm_r)
    sgi = 1.0 - float(cos_sim)
    return round(max(0.0, min(1.0, sgi)), 4)


def get_matched_missing_skills(user_skills_list: list, job_requirements: list):
    """
    Return matched and missing skill names.
    Matched = skills user has AND job needs (user_weight > 0, job_importance > 0).
    Missing = job needs but user doesn't have (or user_weight == 0).
    """
    user_map = {s.get("name", "").lower(): float(s.get("weight", s.get("proficiency", 0.0))) for s in user_skills_list}
    job_map = {s.get("name", "").lower(): float(s.get("importance", s.get("weight", 0.5))) for s in job_requirements}

    matched = []
    missing = []

    for skill_name, importance in job_map.items():
        display_name = skill_name.title()
        for meta_name, meta in SKILL_META.items():
            if meta_name == skill_name or meta["name"].lower() == skill_name:
                display_name = meta["name"]
                break

        user_weight = user_map.get(skill_name, 0.0)
        if user_weight > 0:
            matched.append({
                "name": display_name,
                "user_weight": user_weight,
                "importance": importance
            })
        else:
            missing.append({
                "name": display_name,
                "importance": importance
            })

    # Sort missing by importance descending
    missing.sort(key=lambda x: x["importance"], reverse=True)
    return matched, missing


@app.route("/analyze-gap", methods=["POST"])
def analyze_gap():
    """
    Input:
      { user_skills: [{name, weight}], job_requirements: [{name, importance}] }
    Output:
      { sgi_score, matched_skills, missing_skills_ranked, confidence_score }
    """
    data = request.json
    if not data:
        return jsonify({"error": "Missing request body"}), 400

    user_skills = data.get("user_skills", [])
    job_requirements = data.get("job_requirements", [])

    # Build all relevant skill names (union of user+job skills plus ontology)
    relevant_names = set(ALL_SKILLS)
    for s in user_skills:
        relevant_names.add(s.get("name", "").lower())
    for s in job_requirements:
        relevant_names.add(s.get("name", "").lower())
    skill_names_list = sorted(list(relevant_names))

    user_vector = build_skill_vector(user_skills, skill_names_list)
    job_vector = build_skill_vector(
        [{"name": r.get("name"), "weight": r.get("importance", 0.5)} for r in job_requirements],
        skill_names_list
    )

    sgi_score = compute_sgi(user_vector, job_vector)

    matched, missing = get_matched_missing_skills(user_skills, job_requirements)

    # Confidence = how many job skills the user has covered (0–1)
    total_job_skills = len(job_requirements)
    confidence_score = round(len(matched) / total_job_skills, 4) if total_job_skills > 0 else 0.0

    return jsonify({
        "sgi_score": sgi_score,
        "matched_skills": matched,
        "missing_skills_ranked": missing,
        "confidence_score": confidence_score
    })


@app.route("/recommend", methods=["POST"])
def recommend():
    """
    Input:
      { user_id, user_skills: [{name, weight}], all_jobs: [{id, required_skills: [{name, importance}]}],
        all_users (optional): [{user_id, skills: [{name, weight}]}] }
    Output: top 5 jobs sorted by final_score ascending (lower sgi = better)
    """
    data = request.json
    if not data:
        return jsonify({"error": "Missing request body"}), 400

    user_id = data.get("user_id")
    user_skills = data.get("user_skills", [])
    all_jobs = data.get("all_jobs", [])
    all_users = data.get("all_users", [])

    # Build skill universe for vectors
    all_skill_names = set(ALL_SKILLS)
    for s in user_skills:
        all_skill_names.add(s.get("name", "").lower())
    for job in all_jobs:
        for req in job.get("required_skills", []):
            all_skill_names.add(req.get("name", "").lower())
    skill_names_list = sorted(list(all_skill_names))

    user_vector = build_skill_vector(user_skills, skill_names_list)

    # Compute collaborative score: avg SGI improvement from similar users
    similar_user_vectors = []
    for u in all_users:
        if u.get("user_id") == user_id:
            continue
        other_vec = build_skill_vector(u.get("skills", []), skill_names_list)
        norm_u = np.linalg.norm(user_vector)
        norm_o = np.linalg.norm(other_vec)
        if norm_u > 0 and norm_o > 0:
            sim = np.dot(user_vector, other_vec) / (norm_u * norm_o)
            if sim > 0.8:
                similar_user_vectors.append(other_vec)

    results = []
    for job in all_jobs:
        job_reqs = job.get("required_skills", [])
        job_vector = build_skill_vector(
            [{"name": r.get("name"), "weight": r.get("importance", 0.5)} for r in job_reqs],
            skill_names_list
        )

        content_score = compute_sgi(user_vector, job_vector)

        # Collaborative score: average SGI of similar users for this job
        if similar_user_vectors:
            collab_scores = [compute_sgi(uv, job_vector) for uv in similar_user_vectors]
            collaborative_score = float(np.mean(collab_scores))
        else:
            collaborative_score = content_score  # fallback to content score

        final_score = round(0.7 * content_score + 0.3 * collaborative_score, 4)

        matched, missing = get_matched_missing_skills(user_skills, job_reqs)
        total_req = len(job_reqs)
        confidence = round(len(matched) / total_req, 4) if total_req > 0 else 0.0
        readiness_pct = round((1 - final_score) * 100, 1)

        matched_names = [m["name"] for m in matched]
        missing_names = [m["name"] for m in missing]

        explanation = (
            f"You are {readiness_pct}% ready for this role. "
            f"You have: {', '.join(matched_names) if matched_names else 'None of the required skills yet'}. "
            f"You need to learn: {', '.join(missing_names[:5]) if missing_names else 'Nothing — you meet all requirements!'}."
        )

        results.append({
            "job_id": job.get("id"),
            "sgi_score": content_score,
            "final_score": final_score,
            "confidence_score": confidence,
            "matched_skills": matched_names,
            "missing_skills": [{"name": m["name"], "importance": m["importance"]} for m in missing],
            "explanation": explanation
        })

    # Sort by final_score ascending (lower = better match)
    results.sort(key=lambda x: x["final_score"])
    top5 = results[:5]

    return jsonify({"recommendations": top5})


@app.route("/extract-skills", methods=["POST"])
def extract_skills():
    """
    Input: { text }
    Output: { skills_found: [{name, category, confidence, domain}] }
    """
    data = request.json
    if not data:
        return jsonify({"error": "Missing request body"}), 400

    text = data.get("text", "")
    if not text:
        return jsonify({"skills_found": []}), 200

    found_skills = []
    text_lower = text.lower()

    # Pattern matching against ontology
    for skill_lower, meta in SKILL_META.items():
        if skill_lower in text_lower:
            # Check word boundaries roughly
            idx = text_lower.find(skill_lower)
            before = text_lower[idx - 1] if idx > 0 else " "
            after = text_lower[idx + len(skill_lower)] if idx + len(skill_lower) < len(text_lower) else " "

            if not before.isalpha() and not after.isalpha():
                found_skills.append({
                    "name": meta["name"],
                    "category": meta["category"],
                    "domain": meta["domain"],
                    "confidence": 0.95
                })

    # spaCy NER enhancement for additional entity detection
    if nlp and text:
        doc = nlp(text[:10000])  # Limit to 10k chars for performance
        for ent in doc.ents:
            ent_lower = ent.text.lower().strip()
            if ent_lower in SKILL_META and not any(s["name"].lower() == ent_lower for s in found_skills):
                meta = SKILL_META[ent_lower]
                found_skills.append({
                    "name": meta["name"],
                    "category": meta["category"],
                    "domain": meta["domain"],
                    "confidence": 0.80
                })

    # Deduplicate
    seen = set()
    unique_skills = []
    for s in found_skills:
        key = s["name"].lower()
        if key not in seen:
            seen.add(key)
            unique_skills.append(s)

    return jsonify({"skills_found": unique_skills})


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "skills_loaded": len(ALL_SKILLS)})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
