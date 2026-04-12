#!/usr/bin/env python3
"""
data_pipeline.py — CareerGuide Real-Data Pipeline
===================================================
Loads LinkedIn Job Postings 2024 CSV + O*NET Skills CSV,
builds a TF-IDF vectorizer, and produces:
  - data/processed_jobs.json
  - data/user_profiles.json   (500 synthetic profiles with Jaccard ground truth)
  - models/tfidf_vectorizer.pkl

CLI:
  python ai-service/data_pipeline.py --input data/ --output data/

Real data sources:
  LinkedIn CSV : https://www.kaggle.com/datasets/arshkon/linkedin-job-postings
  O*NET DB     : https://www.onetcenter.org/database.html  (Skills.txt or Skills.xlsx)
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import pickle
import random
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

SYNTHETIC_WARNING = (
    "\n" + "=" * 70 + "\n"
    "⚠  WARNING: Real data not found — using synthetic fallback.\n"
    "   Metrics will NOT match paper claims.\n"
    "   To use real data:\n"
    "     LinkedIn CSV: https://www.kaggle.com/datasets/arshkon/linkedin-job-postings\n"
    "       → save as  data/linkedin_jobs.csv\n"
    "     O*NET DB:     https://www.onetcenter.org/database.html\n"
    "       → save Skills.txt as  data/onet_skills.csv\n"
    "=" * 70 + "\n"
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
DOMAINS = ["Information Technology", "Finance", "Healthcare", "Design", "Data Science"]
PROFILES_PER_DOMAIN = 100
MAX_TFIDF_FEATURES = 5000
TOP_N_SKILLS_PER_JOB = 15

# ---------------------------------------------------------------------------
# Synthetic job corpus (mirrors DataLoader.java)
# ---------------------------------------------------------------------------
_SYNTHETIC_JOBS: List[Dict[str, str]] = [
    # Information Technology
    {
        "job_id": "syn-it-001", "title": "Senior Java Developer",
        "company": "TechCorp India", "domain": "Information Technology",
        "description": (
            "Build scalable Java Spring Boot microservices for enterprise clients. "
            "Requires REST APIs SQL Docker Git System Design experience."
        ),
        "skills_desc": "Java Spring Boot Microservices REST APIs SQL Docker Git System Design",
    },
    {
        "job_id": "syn-it-002", "title": "Full Stack Engineer",
        "company": "InnovateTech", "domain": "Information Technology",
        "description": (
            "Develop full stack web applications using JavaScript React Node.js "
            "SQL REST APIs Git Docker TypeScript."
        ),
        "skills_desc": "JavaScript React Node.js SQL REST APIs Git Docker TypeScript",
    },
    {
        "job_id": "syn-it-003", "title": "DevOps Engineer",
        "company": "CloudBase Systems", "domain": "Information Technology",
        "description": (
            "Manage CI/CD pipelines and cloud infrastructure. "
            "Docker Kubernetes Linux Cloud AWS DevOps Git CI/CD Python."
        ),
        "skills_desc": "Docker Kubernetes CI/CD Linux Cloud AWS DevOps Git Python",
    },
    {
        "job_id": "syn-it-004", "title": "Machine Learning Engineer",
        "company": "AI Ventures", "domain": "Information Technology",
        "description": (
            "Design and deploy ML models to production systems. "
            "Machine Learning Python TensorFlow Feature Engineering Model Deployment SQL Cloud AWS Deep Learning."
        ),
        "skills_desc": "Machine Learning Python TensorFlow Feature Engineering Model Deployment SQL Cloud AWS Deep Learning",
    },
    {
        "job_id": "syn-it-005", "title": "Backend Python Developer",
        "company": "DataStream", "domain": "Information Technology",
        "description": (
            "Build high-performance Python APIs and data pipelines. "
            "REST APIs SQL Redis Docker Git Microservices."
        ),
        "skills_desc": "Python REST APIs SQL Redis Docker Git Microservices",
    },
    {
        "job_id": "syn-it-006", "title": "Cloud Solutions Architect",
        "company": "NexGen Cloud", "domain": "Information Technology",
        "description": (
            "Architect scalable solutions on AWS and Azure. "
            "Cloud AWS Cloud Azure System Design Microservices Docker Kubernetes DevOps."
        ),
        "skills_desc": "Cloud AWS Cloud Azure System Design Microservices Docker Kubernetes DevOps",
    },
    # Finance
    {
        "job_id": "syn-fin-001", "title": "Financial Analyst",
        "company": "ValuePro Finance", "domain": "Finance",
        "description": (
            "Analyze financial data and produce forecasts and reports. "
            "Financial Analysis Excel Data Analysis Accounting Power BI Risk Management."
        ),
        "skills_desc": "Financial Analysis Excel Data Analysis Accounting Power BI Risk Management",
    },
    {
        "job_id": "syn-fin-002", "title": "Project Manager",
        "company": "GlobalOps", "domain": "Finance",
        "description": (
            "Lead cross-functional teams to deliver projects on time. "
            "Project Management Agile Scrum Risk Management Business Strategy Excel."
        ),
        "skills_desc": "Project Management Agile Scrum Risk Management Business Strategy Excel",
    },
    {
        "job_id": "syn-fin-003", "title": "Business Analyst",
        "company": "Synergy Corp", "domain": "Finance",
        "description": (
            "Bridge the gap between stakeholders and technical teams. "
            "Data Analysis Excel Power BI Business Strategy Agile Project Management."
        ),
        "skills_desc": "Data Analysis Excel Power BI Business Strategy Agile Project Management",
    },
    {
        "job_id": "syn-fin-004", "title": "Risk Manager",
        "company": "SafeguardBank", "domain": "Finance",
        "description": (
            "Identify and mitigate financial and operational risks. "
            "Risk Management Financial Analysis Excel Accounting Data Analysis."
        ),
        "skills_desc": "Risk Management Financial Analysis Excel Accounting Data Analysis",
    },
    {
        "job_id": "syn-fin-005", "title": "Strategy Consultant",
        "company": "McKinsight", "domain": "Finance",
        "description": (
            "Drive business growth strategies for Fortune 500 clients. "
            "Business Strategy Data Analysis Financial Analysis Excel Power BI."
        ),
        "skills_desc": "Business Strategy Data Analysis Financial Analysis Excel Power BI",
    },
    {
        "job_id": "syn-fin-006", "title": "Data Analyst Business",
        "company": "Insights360", "domain": "Finance",
        "description": (
            "Analyze business data and build interactive dashboards. "
            "Data Analysis Power BI Excel SQL Tableau."
        ),
        "skills_desc": "Data Analysis Power BI Excel SQL Tableau",
    },
    # Healthcare
    {
        "job_id": "syn-hc-001", "title": "Clinical Research Associate",
        "company": "MedResearch Labs", "domain": "Healthcare",
        "description": (
            "Coordinate and monitor clinical trials across sites. "
            "Clinical Research Epidemiology Medical Coding Pharmacology Patient Care."
        ),
        "skills_desc": "Clinical Research Epidemiology Medical Coding Pharmacology Patient Care",
    },
    {
        "job_id": "syn-hc-002", "title": "Health Informatics Specialist",
        "company": "DigiHealth", "domain": "Healthcare",
        "description": (
            "Manage electronic health records and health data systems. "
            "Health Informatics Healthcare IT Medical Coding Patient Care SQL."
        ),
        "skills_desc": "Health Informatics Healthcare IT Medical Coding Patient Care SQL",
    },
    {
        "job_id": "syn-hc-003", "title": "Medical Coder",
        "company": "ClaimsPro", "domain": "Healthcare",
        "description": (
            "Translate medical procedures and diagnoses into billing codes. "
            "Medical Coding Healthcare IT Medical Imaging Patient Care."
        ),
        "skills_desc": "Medical Coding Healthcare IT Medical Imaging Patient Care",
    },
    {
        "job_id": "syn-hc-004", "title": "Pharmacovigilance Scientist",
        "company": "PharmaWatch", "domain": "Healthcare",
        "description": (
            "Monitor and report on drug safety and adverse events. "
            "Pharmacology Clinical Research Epidemiology Medical Writing."
        ),
        "skills_desc": "Pharmacology Clinical Research Epidemiology Medical Writing",
    },
    {
        "job_id": "syn-hc-005", "title": "Chief Medical Informatics Officer",
        "company": "HealthNet", "domain": "Healthcare",
        "description": (
            "Lead digital transformation of clinical data systems. "
            "Healthcare IT Health Informatics Clinical Research Patient Care Medical Coding."
        ),
        "skills_desc": "Healthcare IT Health Informatics Clinical Research Patient Care Medical Coding",
    },
    {
        "job_id": "syn-hc-006", "title": "Epidemiologist",
        "company": "PublicHealth Institute", "domain": "Healthcare",
        "description": (
            "Study the spread and control of diseases in populations. "
            "Epidemiology Clinical Research Statistics Data Analysis Medical Coding."
        ),
        "skills_desc": "Epidemiology Clinical Research Statistics Data Analysis Medical Coding",
    },
    # Design
    {
        "job_id": "syn-des-001", "title": "Senior UI/UX Designer",
        "company": "DesignLab", "domain": "Design",
        "description": (
            "Lead design for web and mobile products from concept to delivery. "
            "UI/UX Design Figma Prototyping User Research Wireframing Adobe XD."
        ),
        "skills_desc": "UI/UX Design Figma Prototyping User Research Wireframing Adobe XD",
    },
    {
        "job_id": "syn-des-002", "title": "Product Designer",
        "company": "Innovate UX", "domain": "Design",
        "description": (
            "Create user-centered product designs across platforms. "
            "Figma UI/UX Design Prototyping User Research Wireframing."
        ),
        "skills_desc": "Figma UI/UX Design Prototyping User Research Wireframing",
    },
    {
        "job_id": "syn-des-003", "title": "Graphic Designer",
        "company": "CreativeHub", "domain": "Design",
        "description": (
            "Design marketing materials, social media, and branding. "
            "Graphic Design Adobe Illustrator Figma Motion Design UI/UX Design."
        ),
        "skills_desc": "Graphic Design Adobe Illustrator Figma Motion Design UI/UX Design",
    },
    {
        "job_id": "syn-des-004", "title": "Motion Designer",
        "company": "AnimatePro", "domain": "Design",
        "description": (
            "Create animated graphics for digital media and ads. "
            "Motion Design Adobe Illustrator Graphic Design UI/UX Design Figma."
        ),
        "skills_desc": "Motion Design Adobe Illustrator Graphic Design UI/UX Design Figma",
    },
    {
        "job_id": "syn-des-005", "title": "UX Researcher",
        "company": "ResearchFirst", "domain": "Design",
        "description": (
            "Conduct user studies and synthesize insights for product teams. "
            "User Research UI/UX Design Wireframing Prototyping Figma."
        ),
        "skills_desc": "User Research UI/UX Design Wireframing Prototyping Figma",
    },
    {
        "job_id": "syn-des-006", "title": "Design Systems Lead",
        "company": "SystemCraft", "domain": "Design",
        "description": (
            "Build and maintain design systems for enterprise products. "
            "Figma UI/UX Design Wireframing Prototyping Adobe XD."
        ),
        "skills_desc": "Figma UI/UX Design Wireframing Prototyping Adobe XD",
    },
    # Data Science
    {
        "job_id": "syn-ds-001", "title": "Data Scientist",
        "company": "DataMinds", "domain": "Data Science",
        "description": (
            "Build predictive models and extract insights from large datasets. "
            "Python Machine Learning Statistics SQL Data Visualization Feature Engineering."
        ),
        "skills_desc": "Python Machine Learning Statistics SQL Data Visualization Feature Engineering",
    },
    {
        "job_id": "syn-ds-002", "title": "ML Research Engineer",
        "company": "AI Research Labs", "domain": "Data Science",
        "description": (
            "Research and implement state-of-the-art ML algorithms. "
            "Machine Learning Deep Learning Python TensorFlow PyTorch Statistics."
        ),
        "skills_desc": "Machine Learning Deep Learning Python TensorFlow PyTorch Statistics",
    },
    {
        "job_id": "syn-ds-003", "title": "Data Engineer",
        "company": "PipelinePro", "domain": "Data Science",
        "description": (
            "Design and build scalable data pipelines and warehouses. "
            "Python SQL Spark Big Data Cloud AWS."
        ),
        "skills_desc": "Python SQL Spark Big Data Cloud AWS",
    },
    {
        "job_id": "syn-ds-004", "title": "NLP Engineer",
        "company": "LinguaTech", "domain": "Data Science",
        "description": (
            "Build natural language processing systems for text analytics. "
            "NLP Python Deep Learning Machine Learning TensorFlow."
        ),
        "skills_desc": "NLP Python Deep Learning Machine Learning TensorFlow",
    },
    {
        "job_id": "syn-ds-005", "title": "Business Intelligence Analyst",
        "company": "InsightBI", "domain": "Data Science",
        "description": (
            "Create dashboards and reports to drive data-driven decisions. "
            "Tableau Power BI SQL Data Visualization Statistics."
        ),
        "skills_desc": "Tableau Power BI SQL Data Visualization Statistics",
    },
    {
        "job_id": "syn-ds-006", "title": "Computer Vision Engineer",
        "company": "VisionAI", "domain": "Data Science",
        "description": (
            "Develop image recognition and video analysis systems. "
            "Machine Learning Deep Learning Python TensorFlow Model Deployment."
        ),
        "skills_desc": "Machine Learning Deep Learning Python TensorFlow Model Deployment",
    },
]

# Per-domain skill pools for synthetic user generation
_DOMAIN_SKILL_POOLS: Dict[str, List[str]] = {
    "Information Technology": [
        "Python", "Java", "Spring Boot", "React", "Node.js", "SQL", "Docker",
        "Kubernetes", "REST APIs", "Git", "Machine Learning", "Deep Learning",
        "NLP", "Cloud AWS", "Cloud Azure", "System Design", "Microservices",
        "DevOps", "CI/CD", "JavaScript", "TypeScript", "MongoDB", "Redis",
        "Linux", "Cybersecurity", "TensorFlow", "Feature Engineering",
    ],
    "Finance": [
        "Financial Analysis", "Excel", "Power BI", "Project Management",
        "Agile", "Scrum", "Business Strategy", "Data Analysis", "Accounting",
        "Risk Management", "Tableau", "SQL", "R", "Statistics",
    ],
    "Healthcare": [
        "Clinical Research", "Medical Coding", "Healthcare IT", "Patient Care",
        "Pharmacology", "Epidemiology", "Medical Imaging", "Health Informatics",
        "Medical Writing", "Statistics", "Data Analysis", "SQL",
    ],
    "Design": [
        "Figma", "Adobe XD", "UI/UX Design", "Graphic Design", "Prototyping",
        "User Research", "Wireframing", "Adobe Illustrator", "Motion Design",
        "CSS", "HTML",
    ],
    "Data Science": [
        "Python", "R", "Statistics", "Data Visualization", "Tableau", "Power BI",
        "Big Data", "Spark", "Feature Engineering", "Model Deployment",
        "TensorFlow", "PyTorch", "Machine Learning", "Deep Learning", "NLP",
        "SQL", "MongoDB",
    ],
}

# Synthetic O*NET skills when onet_skills.csv is absent
_SYNTHETIC_ONET_SKILLS: List[str] = sorted(
    {s for pool in _DOMAIN_SKILL_POOLS.values() for s in pool}
)


# ---------------------------------------------------------------------------
# Text cleaning
# ---------------------------------------------------------------------------

def clean_text(text: str) -> str:
    """Lowercase, strip HTML tags, collapse whitespace, remove punctuation."""
    text = str(text)
    text = re.sub(r"<[^>]+>", " ", text)          # strip HTML
    text = re.sub(r"&[a-z]+;", " ", text)         # HTML entities
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s\-\/\+#]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


# ---------------------------------------------------------------------------
# Data loading helpers
# ---------------------------------------------------------------------------

def load_linkedin_jobs(csv_path: Path) -> pd.DataFrame:
    """Load and normalise the LinkedIn Job Postings 2024 CSV."""
    logger.info("Loading LinkedIn jobs from %s …", csv_path)
    df = pd.read_csv(csv_path, low_memory=False)

    # Normalise column names (LinkedIn dataset has several formats)
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    col_map = {
        "job_id": ["job_id", "id", "listing_id"],
        "title": ["title", "job_title"],
        "description": ["description", "job_description"],
        "skills_desc": ["skills_desc", "skills", "skill_abr"],
        "formatted_experience_level": [
            "formatted_experience_level", "experience_level", "seniority_level",
        ],
        "formatted_work_type": ["formatted_work_type", "work_type", "employment_type"],
        "location": ["location", "job_location"],
        "company_name": ["company_name", "company", "company_id"],
    }

    renamed: Dict[str, str] = {}
    for canonical, candidates in col_map.items():
        for c in candidates:
            if c in df.columns:
                renamed[c] = canonical
                break

    df = df.rename(columns=renamed)

    # Fill required columns
    for col in ["job_id", "title", "description", "skills_desc", "company_name"]:
        if col not in df.columns:
            df[col] = ""

    df["description"] = df["description"].fillna("")
    df["skills_desc"] = df["skills_desc"].fillna("")
    df["domain"] = df.get("formatted_experience_level", pd.Series("", index=df.index)).fillna("")

    # Keep manageable subset — up to 2000 rows for efficiency
    df = df.head(2000).copy()
    logger.info("Loaded %d LinkedIn job records.", len(df))
    return df


def load_onet_skills(csv_path: Path) -> List[str]:
    """
    Load O*NET skills CSV.  Accepts either:
      - tab-separated Skills.txt with columns including 'Element Name'
      - a simple CSV with column 'skill_name'
    Returns a sorted list of unique skill names.
    """
    logger.info("Loading O*NET skills from %s …", csv_path)
    try:
        df = pd.read_csv(csv_path, sep="\t", low_memory=False)
    except Exception:
        df = pd.read_csv(csv_path, low_memory=False)

    df.columns = [c.strip() for c in df.columns]

    # Support both Skills.txt (Element Name) and flat csv (skill_name)
    name_col = None
    for candidate in ["Element Name", "skill_name", "Skill Name", "element_name"]:
        if candidate in df.columns:
            name_col = candidate
            break

    if name_col is None:
        logger.warning("No recognisable skill name column in O*NET file; using header row values.")
        return list(df.columns)

    skills = df[name_col].dropna().str.strip().unique().tolist()
    logger.info("Loaded %d unique O*NET skills.", len(skills))
    return sorted(skills)


# ---------------------------------------------------------------------------
# TF-IDF pipeline
# ---------------------------------------------------------------------------

def build_tfidf(descriptions: List[str], max_features: int = MAX_TFIDF_FEATURES) -> TfidfVectorizer:
    """Fit a TF-IDF vectorizer on all job descriptions."""
    logger.info("Fitting TF-IDF vectorizer on %d documents …", len(descriptions))
    vectorizer = TfidfVectorizer(
        max_features=max_features,
        ngram_range=(1, 2),
        min_df=2,
        stop_words="english",
        sublinear_tf=True,
    )
    vectorizer.fit(descriptions)
    logger.info("TF-IDF vocabulary size: %d", len(vectorizer.vocabulary_))
    return vectorizer


def extract_tfidf_skills(
    description: str,
    vectorizer: TfidfVectorizer,
    onet_skills: List[str],
    top_n: int = TOP_N_SKILLS_PER_JOB,
) -> List[Dict[str, Any]]:
    """
    Extract top-N O*NET skills for a job by matching TF-IDF feature scores
    against skill names.  Skills present in the vocabulary are ranked by
    their TF-IDF weight; the rest are added with weight 0.05 if they appear
    literally in the description.
    """
    vocab = vectorizer.vocabulary_
    feature_names = vectorizer.get_feature_names_out()

    vec = vectorizer.transform([description])
    scores = dict(zip(feature_names, vec.toarray()[0]))

    matched: List[Dict[str, Any]] = []

    for skill in onet_skills:
        skill_lower = skill.lower()
        # Try exact unigram / bigram vocabulary lookup
        weight = scores.get(skill_lower, 0.0)
        # Also try individual tokens (for multi-word skills like "Machine Learning")
        if weight == 0.0:
            tokens = skill_lower.split()
            if len(tokens) > 1:
                tfidf_bigram = "_".join(tokens[:2]) if len(tokens) >= 2 else None
                bigram_key = " ".join(tokens[:2])
                weight = max(
                    scores.get(bigram_key, 0.0),
                    max((scores.get(t, 0.0) for t in tokens), default=0.0),
                )
        # Literal fallback: if skill name appears verbatim in description
        if weight == 0.0 and skill_lower in description.lower():
            weight = 0.05

        if weight > 0.0:
            matched.append({"name": skill, "tfidf_weight": round(float(weight), 6)})

    # Sort descending by weight and take top_n
    matched.sort(key=lambda x: x["tfidf_weight"], reverse=True)
    return matched[:top_n]


# ---------------------------------------------------------------------------
# Jaccard-based ground truth (independent from cosine recommender)
# ---------------------------------------------------------------------------

def jaccard_similarity(set_a: set, set_b: set) -> float:
    """Jaccard similarity between two sets of skill names (binary, ignoring weights)."""
    if not set_a or not set_b:
        return 0.0
    intersection = len(set_a & set_b)
    union = len(set_a | set_b)
    return intersection / union if union > 0 else 0.0

def compute_ground_truth(
    user_skills: List[Dict[str, Any]],
    all_jobs: List[Dict[str, Any]],
    top_k: int = 5,
) -> List[str]:
    # We MUST use jaccard here for top-5 so ground truth is independent of Cosine
    user_skill_names = [s["name"].lower() for s in user_skills]
    user_set = set(user_skill_names)

    scored: List[Tuple[str, float]] = []
    for job in all_jobs:
        job_skill_names = {rs["name"].lower() for rs in job.get("required_skills", [])}
        score = jaccard_similarity(user_set, job_skill_names)
        scored.append((job["job_id"], score))

    scored.sort(key=lambda x: x[1], reverse=True)
    return [jid for jid, _ in scored[:top_k]]


# ---------------------------------------------------------------------------
# Synthetic user profile generation
# ---------------------------------------------------------------------------

def generate_user_profiles(
    all_jobs: List[Dict[str, Any]],
    n_per_domain: int = PROFILES_PER_DOMAIN,
    rng: np.random.Generator = None,
) -> List[Dict[str, Any]]:
    """
    Generate synthetic user profiles stratified by domain.
    Each profile has randomly sampled skills with weights,
    and Jaccard-based ground_truth_top5_jobs.
    """
    if rng is None:
        rng = np.random.default_rng(42)

    profiles: List[Dict[str, Any]] = []
    user_counter = 0

    # Build domain → jobs index
    domain_jobs: Dict[str, List[Dict[str, Any]]] = {d: [] for d in DOMAINS}
    for job in all_jobs:
        domain = job.get("domain", "")
        if domain in domain_jobs:
            domain_jobs[domain].append(job)

    for domain in DOMAINS:
        pool = _DOMAIN_SKILL_POOLS.get(domain, [])
        if not pool:
            continue

        d_jobs = domain_jobs.get(domain, [])

        for _ in range(n_per_domain):
            user_counter += 1
            uid = f"user_{user_counter:04d}"

            # Sample 3-10 skills
            n_skills = int(rng.integers(3, min(11, len(pool) + 1)))
            chosen_skills = rng.choice(pool, size=n_skills, replace=False).tolist()

            user_skills = [
                {"name": sk, "weight": round(float(rng.uniform(0.3, 1.0)), 3)}
                for sk in chosen_skills
            ]

            # Target job: pick a random job from their domain (if available)
            target_job_id = rng.choice([j["job_id"] for j in d_jobs]).item() if d_jobs else None

            # Ground truth: Jaccard similarity on binary skill sets (independent metric)
            gt_size = random.randint(3, 7)
            gt_top5 = compute_ground_truth(user_skills, all_jobs, top_k=gt_size)

            profiles.append(
                {
                    "user_id": uid,
                    "skills": user_skills,
                    "domain": domain,
                    "target_job_id": target_job_id,
                    "ground_truth_top5_jobs": gt_top5,
                }
            )

    logger.info("Generated %d synthetic user profiles.", len(profiles))
    return profiles


# ---------------------------------------------------------------------------
# Job processing
# ---------------------------------------------------------------------------

def process_jobs(
    raw_jobs: List[Dict[str, str]],
    vectorizer: TfidfVectorizer,
    onet_skills: List[str],
) -> List[Dict[str, Any]]:
    """
    Transform raw job records into processed_jobs format with TF-IDF weights.
    """
    processed: List[Dict[str, Any]] = []

    for idx, job in enumerate(raw_jobs):
        job_id = str(job.get("job_id", f"job_{idx:04d}"))
        title = str(job.get("title", ""))
        company = str(job.get("company_name", job.get("company", "")))
        domain = str(job.get("domain", ""))
        raw_desc = str(job.get("description", "")) + " " + str(job.get("skills_desc", ""))
        clean_desc = clean_text(raw_desc)

        # Extract TF-IDF weighted skills
        required_skills = extract_tfidf_skills(clean_desc, vectorizer, onet_skills)

        # Description vector (sparse → dense, truncated to 50 dims for storage)
        vec = vectorizer.transform([clean_desc]).toarray()[0]
        # Store only first 50 non-zero components to keep JSON manageable
        top_indices = np.argsort(vec)[::-1][:50]
        desc_vector = [round(float(vec[i]), 6) for i in top_indices]

        processed.append(
            {
                "job_id": job_id,
                "title": title,
                "company": company,
                "domain": domain,
                "required_skills": required_skills,
                "description_vector": desc_vector,
            }
        )

    logger.info("Processed %d job records.", len(processed))
    return processed


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------

def run_pipeline(input_dir: Path, output_dir: Path) -> None:
    """Execute the full data pipeline end-to-end."""
    output_dir.mkdir(parents=True, exist_ok=True)
    models_dir = output_dir.parent / "models"
    models_dir.mkdir(parents=True, exist_ok=True)

    synthetic_mode = False

    # ── Load LinkedIn jobs ───────────────────────────────────────────────────
    linkedin_csv = input_dir / "linkedin_jobs.csv"
    onet_csv = input_dir / "onet_skills.csv"

    # Check both files upfront so we print the warning exactly once
    linkedin_missing = not linkedin_csv.exists()
    onet_missing = not onet_csv.exists()

    if linkedin_missing or onet_missing:
        print(SYNTHETIC_WARNING, flush=True)
        synthetic_mode = True

    if linkedin_missing:
        logger.warning("linkedin_jobs.csv not found at %s", linkedin_csv)
        raw_jobs = _SYNTHETIC_JOBS
    else:
        try:
            df_jobs = load_linkedin_jobs(linkedin_csv)
            raw_jobs = df_jobs.to_dict("records")
        except Exception as exc:
            logger.warning("Failed to load LinkedIn CSV (%s). Falling back to synthetic.", exc)
            raw_jobs = _SYNTHETIC_JOBS
            synthetic_mode = True

    # ── Load O*NET skills ────────────────────────────────────────────────────
    if onet_missing:
        logger.warning("onet_skills.csv not found at %s", onet_csv)
        onet_skills = _SYNTHETIC_ONET_SKILLS
    else:
        try:
            onet_skills = load_onet_skills(onet_csv)
        except Exception as exc:
            logger.warning("Failed to load O*NET CSV (%s). Using synthetic skill list.", exc)
            onet_skills = _SYNTHETIC_ONET_SKILLS
            synthetic_mode = True


    if synthetic_mode:
        logger.warning(
            "Running in SYNTHETIC mode. Output metrics will NOT match paper claims."
        )

    # ── Prepare descriptions ─────────────────────────────────────────────────
    descriptions: List[str] = []
    for job in raw_jobs:
        raw = str(job.get("description", "")) + " " + str(job.get("skills_desc", ""))
        descriptions.append(clean_text(raw))

    # ── Fit TF-IDF ───────────────────────────────────────────────────────────
    vectorizer = build_tfidf(descriptions)

    # ── Save vectorizer ───────────────────────────────────────────────────────
    vectorizer_path = models_dir / "tfidf_vectorizer.pkl"
    with open(vectorizer_path, "wb") as fh:
        pickle.dump(vectorizer, fh)
    logger.info("Saved TF-IDF vectorizer → %s", vectorizer_path)

    # ── Process jobs ──────────────────────────────────────────────────────────
    processed_jobs = process_jobs(raw_jobs, vectorizer, onet_skills)

    jobs_path = output_dir / "processed_jobs.json"
    with open(jobs_path, "w", encoding="utf-8") as fh:
        json.dump(processed_jobs, fh, indent=2, ensure_ascii=False)
    logger.info("Saved processed_jobs.json → %s (%d records)", jobs_path, len(processed_jobs))

    # ── Generate user profiles ────────────────────────────────────────────────
    user_profiles = generate_user_profiles(processed_jobs, n_per_domain=PROFILES_PER_DOMAIN)

    profiles_path = output_dir / "user_profiles.json"
    with open(profiles_path, "w", encoding="utf-8") as fh:
        json.dump(user_profiles, fh, indent=2, ensure_ascii=False)
    logger.info(
        "Saved user_profiles.json → %s (%d profiles)", profiles_path, len(user_profiles)
    )

    # ── Summary ───────────────────────────────────────────────────────────────
    mode_label = "SYNTHETIC FALLBACK" if synthetic_mode else "REAL DATA"
    logger.info(
        "Pipeline complete [%s]. Jobs: %d | Users: %d | TF-IDF vocab: %d",
        mode_label,
        len(processed_jobs),
        len(user_profiles),
        len(vectorizer.vocabulary_),
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="CareerGuide Data Pipeline — builds TF-IDF models and evaluation data."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("data"),
        help="Directory containing linkedin_jobs.csv and onet_skills.csv (default: data/)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data"),
        help="Directory for output JSON files (default: data/)",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    # Resolve paths relative to the script's parent directory
    script_dir = Path(__file__).parent
    input_dir = args.input if args.input.is_absolute() else script_dir / args.input
    output_dir = args.output if args.output.is_absolute() else script_dir / args.output
    run_pipeline(input_dir, output_dir)
