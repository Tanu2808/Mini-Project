#!/usr/bin/env python3
"""
evaluate.py — CareerGuide Hybrid Recommender Evaluation
=========================================================
Loads data/user_profiles.json, calls the hybrid recommendation
endpoint for each user, and computes:

  Precision@5    — fraction of top-5 recommended jobs in ground truth
  Recall@5       — fraction of ground-truth jobs found in top-5 recs
  MAP            — Mean Average Precision across all users
  SGI MAE        — mean absolute error of hybrid_score vs ideal SGI
  Cold-start P@5 — Precision@5 restricted to users with < 3 skills

Results are saved to data/evaluation_results.json and a bar chart to
data/eval_chart.png.

Usage:
  python ai-service/evaluate.py
  python ai-service/evaluate.py --host http://localhost:5000 --output data/
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import requests

# Matplotlib in non-interactive (headless) mode
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

_SERVICE_DIR = Path(__file__).parent

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
K = 5            # evaluation rank cutoff
CF_WEIGHT = 0.4  # must match app.py
COSINE_WEIGHT = 0.6


# ---------------------------------------------------------------------------
# Endpoint helpers
# ---------------------------------------------------------------------------

def call_recommend(
    host: str,
    user_id: str,
    user_skills: List[Dict[str, Any]],
    max_retries: int = 3,
) -> Optional[List[Dict[str, Any]]]:
    """
    Call POST /recommend and return the recommendations list, or None on failure.
    all_jobs is intentionally omitted so the service uses its loaded processed_jobs.json.
    If the service has no loaded jobs, fall back to empty list gracefully.
    """
    payload = {
        "user_id": user_id,
        "user_skills": user_skills,
        "all_jobs": [],   # service uses processed_jobs.json when loaded
    }
    for attempt in range(1, max_retries + 1):
        try:
            resp = requests.post(
                f"{host}/recommend",
                json=payload,
                timeout=30,
            )
            resp.raise_for_status()
            body = resp.json()
            return body.get("recommendations", [])
        except requests.exceptions.ConnectionError:
            if attempt == 1:
                logger.error(
                    "Cannot connect to AI service at %s. "
                    "Start the Flask server first: python ai-service/app.py",
                    host,
                )
            return None
        except Exception as exc:
            logger.warning("Attempt %d/%d failed for user %s: %s", attempt, max_retries, user_id, exc)
            time.sleep(0.5 * attempt)

    return None


def call_health(host: str) -> Dict[str, Any]:
    """Check /health and return the body dict. Returns {} on failure."""
    try:
        resp = requests.get(f"{host}/health", timeout=10)
        resp.raise_for_status()
        return resp.json()
    except Exception as exc:
        logger.warning("Health check failed: %s", exc)
        return {}


# ---------------------------------------------------------------------------
# Metric computation
# ---------------------------------------------------------------------------

def precision_at_k(recommended_ids: List[str], ground_truth: List[str], k: int = K) -> float:
    """P@K = |recommended[:K] ∩ ground_truth| / K"""
    top_k = recommended_ids[:k]
    hits = sum(1 for jid in top_k if jid in set(ground_truth))
    return hits / k if k > 0 else 0.0


def recall_at_k(recommended_ids: List[str], ground_truth: List[str], k: int = K) -> float:
    """R@K = |recommended[:K] ∩ ground_truth| / |ground_truth|"""
    if not ground_truth:
        return 0.0
    top_k = recommended_ids[:k]
    hits = sum(1 for jid in top_k if jid in set(ground_truth))
    return hits / len(ground_truth)


def average_precision(recommended_ids: List[str], ground_truth: List[str]) -> float:
    """
    Average Precision (AP) for a single user.
    AP = (1/|relevant|) * Σ P@k * rel(k)
    """
    if not ground_truth:
        return 0.0
    gt_set = set(ground_truth)
    hits = 0
    precision_sum = 0.0
    for rank, jid in enumerate(recommended_ids, start=1):
        if jid in gt_set:
            hits += 1
            precision_sum += hits / rank
    return precision_sum / len(ground_truth) if ground_truth else 0.0


def sgi_mae_for_user(
    recommendations: List[Dict[str, Any]],
) -> float:
    """
    SGI MAE for a single user:
    MAE = mean |hybrid_score(u, r) - sgi_gt(u, r)|
    where sgi_gt is the pure cosine metric (returned as 'sgi_score').
    """
    if not recommendations:
        return float("nan")
    errors: List[float] = []
    for rec in recommendations:
        score = float(rec.get("hybrid_score", rec.get("final_score", 1.0)))
        ideal = float(rec.get("sgi_score", 1.0))
        errors.append(abs(score - ideal))
    return float(np.mean(errors)) if errors else float("nan")


# ---------------------------------------------------------------------------
# Cosine-only and random baselines (local, no server call)
# ---------------------------------------------------------------------------

def cosine_baseline_score(
    user_skills: List[Dict[str, Any]],
    processed_jobs: List[Dict[str, Any]],
) -> List[str]:
    """Return job IDs ranked by pure cosine SGI (lower = better)."""
    # Build skill universe
    user_map = {s["name"].lower(): float(s.get("weight", 0.5)) for s in user_skills}
    all_skill_names = sorted(
        {s.lower() for s in user_map}
        | {rs["name"].lower() for j in processed_jobs for rs in j.get("required_skills", [])}
    )
    u_vec = np.array([user_map.get(sk, 0.0) for sk in all_skill_names])

    scored: List[Tuple[str, float]] = []
    for job in processed_jobs:
        req_map = {rs["name"].lower(): float(rs.get("tfidf_weight", 0.5)) for rs in job.get("required_skills", [])}
        j_vec = np.array([req_map.get(sk, 0.0) for sk in all_skill_names])
        norm_u = np.linalg.norm(u_vec)
        norm_j = np.linalg.norm(j_vec)
        if norm_u == 0 or norm_j == 0:
            sgi = 1.0
        else:
            sgi = 1.0 - float(np.dot(u_vec, j_vec) / (norm_u * norm_j))
        scored.append((job["job_id"], sgi))

    scored.sort(key=lambda x: x[1])
    return [jid for jid, _ in scored[:K]]


def random_baseline_score(
    processed_jobs: List[Dict[str, Any]],
    rng: np.random.Generator,
) -> List[str]:
    """Return K random job IDs."""
    all_ids = [j["job_id"] for j in processed_jobs]
    chosen = rng.choice(all_ids, size=min(K, len(all_ids)), replace=False).tolist()
    return chosen


# ---------------------------------------------------------------------------
# Chart generation
# ---------------------------------------------------------------------------

def generate_chart(
    metrics: Dict[str, float],
    output_path: Path,
) -> None:
    """
    Bar chart comparing CareerGuide Hybrid vs Cosine-only vs Random baselines
    across Precision@5, Recall@5, MAP.
    """
    labels = ["Precision@5", "Recall@5", "MAP"]
    hybrid_vals = [
        metrics.get("precision_at_5", 0),
        metrics.get("recall_at_5", 0),
        metrics.get("map", 0),
    ]
    cosine_vals = [
        metrics.get("cosine_precision_at_5", 0),
        metrics.get("cosine_recall_at_5", 0),
        metrics.get("cosine_map", 0),
    ]
    random_vals = [
        metrics.get("random_precision_at_5", 0),
        metrics.get("random_recall_at_5", 0),
        metrics.get("random_map", 0),
    ]

    x = np.arange(len(labels))
    width = 0.25

    fig, ax = plt.subplots(figsize=(9, 6))
    ax.bar(x - width, hybrid_vals, width, label="Hybrid (Cosine + CF)", color="#4C72B0", zorder=3)
    ax.bar(x, cosine_vals, width, label="Cosine-Only Baseline", color="#DD8452", zorder=3)
    ax.bar(x + width, random_vals, width, label="Random Baseline", color="#55A868", zorder=3)

    if metrics.get("cold_start_precision_at_5") is not None:
        labels.append("Cold-Start P@5")
        x = np.arange(len(labels))
        ax.bar(x[-1] - width, metrics["cold_start_precision_at_5"], width, color="#9370DB", label="Hybrid Cold-Start", zorder=3)
        ax.set_xticks(x)


    ax.set_xlabel("Metric", fontsize=13)
    ax.set_ylabel("Score", fontsize=13)
    ax.set_title("CareerGuide Recommender Evaluation — System vs Baselines", fontsize=14, pad=15)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=12)
    ax.set_ylim(0, 1.05)
    ax.legend(fontsize=11)
    ax.yaxis.grid(True, linestyle="--", alpha=0.7)
    ax.set_axisbelow(True)

    # Annotate bars
    for bars in [
        ax.patches[:len(labels)],
        ax.patches[len(labels): 2 * len(labels)],
        ax.patches[2 * len(labels):],
    ]:
        for bar in bars:
            h = bar.get_height()
            if h > 0.01:
                ax.text(
                    bar.get_x() + bar.get_width() / 2.0,
                    h + 0.015,
                    f"{h:.3f}",
                    ha="center",
                    va="bottom",
                    fontsize=9,
                )

    plt.tight_layout()
    plt.savefig(output_path, dpi=150)
    plt.close()
    logger.info("Evaluation chart saved → %s", output_path)


# ---------------------------------------------------------------------------
# Main evaluation loop
# ---------------------------------------------------------------------------

def run_evaluation(host: str, output_dir: Path) -> None:
    """Full evaluation pipeline."""
    output_dir.mkdir(parents=True, exist_ok=True)

    # ── Health check ─────────────────────────────────────────────────────────
    health = call_health(host)
    if not health:
        logger.error("Service unreachable at %s. Aborting.", host)
        sys.exit(1)

    logger.info("Service health: %s", json.dumps(health, indent=2))

    if not health.get("profiles_loaded") and not health.get("jobs_loaded"):
        logger.warning(
            "Service has no processed_jobs or user_profiles loaded. "
            "Run data_pipeline.py first for meaningful evaluation."
        )

    # ── Load user profiles ────────────────────────────────────────────────────
    profiles_path = _SERVICE_DIR / "data" / "user_profiles.json"
    if not profiles_path.exists():
        logger.error(
            "user_profiles.json not found at %s. Run data_pipeline.py first.", profiles_path
        )
        sys.exit(1)

    with open(profiles_path, "r") as fh:
        user_profiles: List[Dict[str, Any]] = json.load(fh)

    logger.info("Evaluating %d user profiles …", len(user_profiles))

    # ── Load processed jobs for baselines ─────────────────────────────────────
    jobs_path = _SERVICE_DIR / "data" / "processed_jobs.json"
    processed_jobs: List[Dict[str, Any]] = []
    if jobs_path.exists():
        with open(jobs_path, "r") as fh:
            processed_jobs = json.load(fh)

    rng = np.random.default_rng(42)

    # ── Per-user metric accumulation ─────────────────────────────────────────
    p5_list: List[float] = []
    r5_list: List[float] = []
    ap_list: List[float] = []
    mae_list: List[float] = []
    cold_p5_list: List[float] = []

    cosine_p5_list: List[float] = []
    cosine_r5_list: List[float] = []
    cosine_ap_list: List[float] = []

    random_p5_list: List[float] = []
    random_r5_list: List[float] = []
    random_ap_list: List[float] = []

    failed = 0

    for i, profile in enumerate(user_profiles):
        uid = profile["user_id"]
        user_skills: List[Dict[str, Any]] = profile.get("skills", [])
        ground_truth: List[str] = profile.get("ground_truth_top5_jobs", [])

        if not ground_truth:
            continue

        # ── Hybrid system ────────────────────────────────────────────────────
        recs = call_recommend(host, uid, user_skills)
        if recs is None:
            logger.error("Service call failed — aborting evaluation.")
            sys.exit(1)
        if not recs:
            failed += 1
            rec_ids: List[str] = []
        else:
            rec_ids = [r.get("job_id", "") for r in recs]

        p5 = precision_at_k(rec_ids, ground_truth)
        r5 = recall_at_k(rec_ids, ground_truth)
        ap = average_precision(rec_ids, ground_truth)
        mae = sgi_mae_for_user(recs)

        p5_list.append(p5)
        r5_list.append(r5)
        ap_list.append(ap)
        if not np.isnan(mae):
            mae_list.append(mae)

        # ── Cosine-only baseline (local computation) ─────────────────────────
        if processed_jobs:
            cos_ids = cosine_baseline_score(user_skills, processed_jobs)
            cosine_p5_list.append(precision_at_k(cos_ids, ground_truth))
            cosine_r5_list.append(recall_at_k(cos_ids, ground_truth))
            cosine_ap_list.append(average_precision(cos_ids, ground_truth))

        # ── Random baseline ───────────────────────────────────────────────────
        if processed_jobs:
            rand_ids = random_baseline_score(processed_jobs, rng)
            random_p5_list.append(precision_at_k(rand_ids, ground_truth))
            random_r5_list.append(recall_at_k(rand_ids, ground_truth))
            random_ap_list.append(average_precision(rand_ids, ground_truth))

        if (i + 1) % 50 == 0:
            logger.info("Progress: %d/%d users evaluated …", i + 1, len(user_profiles))

    # ── Cold-Start Evaluation ────────────────────────────────────────────────
    import copy
    cold_start_profiles = []
    for profile in user_profiles[:50]:
        cp = copy.deepcopy(profile)
        skills = cp.get("skills", [])
        skills.sort(key=lambda x: x.get("weight", 0), reverse=True)
        cp["skills"] = skills[:2]
        cold_start_profiles.append(cp)

    logger.info("Evaluating %d cold-start profiles (2 skills only) …", len(cold_start_profiles))
    for profile in cold_start_profiles:
        uid = profile["user_id"]
        user_skills = profile.get("skills", [])
        ground_truth = profile.get("ground_truth_top5_jobs", [])
        if not ground_truth:
            continue
        recs = call_recommend(host, uid, user_skills)
        if recs:
            rec_ids = [r.get("job_id", "") for r in recs]
            cold_p5_list.append(precision_at_k(rec_ids, ground_truth))

    # ── Aggregate ─────────────────────────────────────────────────────────────
    def safe_mean(lst: List[float]) -> float:
        return float(np.mean(lst)) if lst else 0.0

    metrics: Dict[str, Any] = {
        # Hybrid system
        "precision_at_5": round(safe_mean(p5_list), 4),
        "recall_at_5": round(safe_mean(r5_list), 4),
        "map": round(safe_mean(ap_list), 4),
        "sgi_mae": round(safe_mean(mae_list), 4),
        "cold_start_precision_at_5": round(safe_mean(cold_p5_list), 4) if cold_p5_list else None,
        # Baselines
        "cosine_precision_at_5": round(safe_mean(cosine_p5_list), 4),
        "cosine_recall_at_5": round(safe_mean(cosine_r5_list), 4),
        "cosine_map": round(safe_mean(cosine_ap_list), 4),
        "random_precision_at_5": round(safe_mean(random_p5_list), 4),
        "random_recall_at_5": round(safe_mean(random_r5_list), 4),
        "random_map": round(safe_mean(random_ap_list), 4),
        # Meta
        "n_users_evaluated": len(p5_list),
        "n_cold_start_users": len(cold_p5_list),
        "n_failed_calls": failed,
        "data_mode": "real" if health.get("jobs_loaded") else "synthetic",
        "cf_enabled": health.get("cf_enabled", False),
        "model_version": health.get("model_version", "unknown"),
    }

    # ── Print summary ─────────────────────────────────────────────────────────
    divider = "=" * 60
    print(f"\n{divider}", flush=True)
    print("  CareerGuide Hybrid Recommender — Evaluation Results", flush=True)
    print(divider, flush=True)
    print(f"  Users evaluated     : {metrics['n_users_evaluated']}", flush=True)
    print(f"  Cold-start users    : {metrics['n_cold_start_users']}", flush=True)
    print(f"  Data mode           : {metrics['data_mode'].upper()}", flush=True)
    print(f"  CF enabled          : {metrics['cf_enabled']}", flush=True)
    print(f"  Model version       : {metrics['model_version']}", flush=True)
    print(divider, flush=True)
    print(f"  {'Metric':<28} {'Hybrid':>8}  {'Cosine':>8}  {'Random':>8}", flush=True)
    print(f"  {'-'*56}", flush=True)
    print(
        f"  {'Precision@5':<28} {metrics['precision_at_5']:>8.4f}  "
        f"{metrics['cosine_precision_at_5']:>8.4f}  {metrics['random_precision_at_5']:>8.4f}",
        flush=True,
    )
    print(
        f"  {'Recall@5':<28} {metrics['recall_at_5']:>8.4f}  "
        f"{metrics['cosine_recall_at_5']:>8.4f}  {metrics['random_recall_at_5']:>8.4f}",
        flush=True,
    )
    print(
        f"  {'MAP':<28} {metrics['map']:>8.4f}  "
        f"{metrics['cosine_map']:>8.4f}  {metrics['random_map']:>8.4f}",
        flush=True,
    )
    print(f"  {'SGI MAE':<28} {metrics['sgi_mae']:>8.4f}", flush=True)
    if metrics["cold_start_precision_at_5"] is not None:
        print(
            f"  {'Cold-start P@5':<28} {metrics['cold_start_precision_at_5']:>8.4f}",
            flush=True,
        )
    print(divider, flush=True)

    if metrics["data_mode"] == "synthetic":
        print(
            "\n  ⚠  WARNING: Running on SYNTHETIC data.\n"
            "     Metrics above will NOT match paper claims.\n"
            "     Download real data and re-run data_pipeline.py for paper-replicable results.\n",
            flush=True,
        )
    print(flush=True)

    # ── Save results JSON ─────────────────────────────────────────────────────
    results_path = output_dir / "evaluation_results.json"
    with open(results_path, "w", encoding="utf-8") as fh:
        json.dump(metrics, fh, indent=2)
    logger.info("Evaluation results saved → %s", results_path)

    # ── Generate chart ────────────────────────────────────────────────────────
    chart_path = output_dir / "eval_chart.png"
    generate_chart(metrics, chart_path)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Evaluate the CareerGuide hybrid recommender."
    )
    parser.add_argument(
        "--host",
        type=str,
        default="http://localhost:5000",
        help="Base URL of the Flask AI service (default: http://localhost:5000)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data"),
        help="Directory for evaluation_results.json and eval_chart.png (default: data/)",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    script_dir = Path(__file__).parent
    output_dir = args.output if args.output.is_absolute() else script_dir / args.output
    run_evaluation(host=args.host, output_dir=output_dir)
