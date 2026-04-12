#!/usr/bin/env python3
"""
build_onet_ontology.py — O*NET 28.0 Skill Ontology Builder
============================================================
Reads the O*NET Skills.txt (tab-separated, available free from
https://www.onetcenter.org/database.html) and produces a structured
skills_ontology.json that replaces the previous hand-crafted version.

O*NET Skills.txt columns (28.0):
  O*NET-SOC Code | Title | Element ID | Element Name |
  Scale ID | Data Value | N | SE | Lower CI Bound | Upper CI Bound |
  Recommend Suppress | Not Relevant | Date | Domain Source

The script filters to:
  - Scale ID == "IM" (Importance) OR "LV" (Level)
  - Data Value >= IMPORTANCE_THRESHOLD (default 3.0 on a 1–5 scale)

Output schema per skill:
  {
    "name":       "Active Learning",
    "element_id": "2.A.1.b",
    "category":   "Basic Skills",
    "domains":    ["Information Technology", "Data Science"],
    "occupations": [
        {"code": "15-1252.00", "title": "Software Developer", "importance": 4.25}
    ],
    "importance": 4.25        # mean IM score across qualifying occupations
  }

Usage:
  python ai-service/build_onet_ontology.py
  python ai-service/build_onet_ontology.py --skills data/Skills.txt --output skills_ontology.json
  python ai-service/build_onet_ontology.py --threshold 2.5

When Skills.txt is absent the script exits with a clear download message
rather than generating empty output.
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Set

import pandas as pd

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
_SERVICE_DIR = Path(__file__).parent
DEFAULT_SKILLS_TXT = _SERVICE_DIR / "data" / "Skills.txt"
DEFAULT_OUTPUT     = _SERVICE_DIR / "skills_ontology.json"
IMPORTANCE_THRESHOLD = 3.0

# O*NET broad categories (Element ID prefix → category name)
_ELEMENT_CATEGORY_MAP: Dict[str, str] = {
    "2.A.1": "Basic Skills",
    "2.A.2": "Cross-Functional Skills",
    "2.B.1": "Complex Problem Solving",
    "2.B.2": "Resource Management Skills",
    "2.B.3": "Social Skills",
    "2.B.4": "Systems Skills",
    "2.B.5": "Technical Skills",
    "2.C":   "Knowledge",
}

# Heuristic domain assignment based on O*NET occupation codes
# (first two digits of the SOC code → domain)
_SOC_DOMAIN_MAP: Dict[str, str] = {
    "11": "Business & Finance",  # Management
    "13": "Business & Finance",  # Business & Financial Operations
    "15": "Information Technology",  # Computer & Mathematical
    "17": "Information Technology",  # Architecture & Engineering (SW-heavy)
    "19": "Data Science",           # Life, Physical, Social Science
    "21": "Healthcare",             # Community & Social Service
    "23": "Business & Finance",     # Legal
    "25": "Business & Finance",     # Education, Training
    "27": "Design",                 # Arts, Design, Entertainment
    "29": "Healthcare",             # Healthcare Practitioners
    "31": "Healthcare",             # Healthcare Support
    "33": "Healthcare",             # Protective Service
    "35": "Design",                 # Food Preparation / Design adjacent
    "41": "Business & Finance",     # Sales
    "43": "Business & Finance",     # Office & Administrative
    "47": "Information Technology", # Construction (overlaps IT in smart)
}


def _infer_category(element_id: str) -> str:
    """Map an O*NET element ID to a human-readable category."""
    for prefix, category in _ELEMENT_CATEGORY_MAP.items():
        if element_id.startswith(prefix):
            return category
    return "General Skills"


def _infer_domains(occupation_codes: List[str]) -> List[str]:
    """Derive a list of domains from a set of O*NET occupational codes."""
    domains: Set[str] = set()
    for code in occupation_codes:
        prefix = code[:2]
        domain = _SOC_DOMAIN_MAP.get(prefix)
        if domain:
            domains.add(domain)
    return sorted(domains) if domains else ["General"]


def _load_skills_txt(path: Path) -> pd.DataFrame:
    """Load and normalise the O*NET Skills.txt file."""
    logger.info("Reading O*NET Skills.txt from %s …", path)

    # Try tab-separated first; fall back to comma
    try:
        df = pd.read_csv(path, sep="\t", encoding="utf-8", low_memory=False)
    except UnicodeDecodeError:
        df = pd.read_csv(path, sep="\t", encoding="latin-1", low_memory=False)

    # Normalise column names
    df.columns = [c.strip() for c in df.columns]

    required_cols = {"O*NET-SOC Code", "Title", "Element ID", "Element Name", "Scale ID", "Data Value"}
    missing = required_cols - set(df.columns)
    if missing:
        logger.error(
            "O*NET Skills.txt is missing required columns: %s\n"
            "Expected file with columns: %s\n"
            "Download from https://www.onetcenter.org/database.html",
            missing, required_cols,
        )
        sys.exit(1)

    logger.info("Loaded %d rows from Skills.txt.", len(df))
    return df


def build_ontology(df: pd.DataFrame, threshold: float) -> List[Dict[str, Any]]:
    """
    Filter to qualifying IM/LV rows and aggregate per skill element.
    Returns a list of skill dicts in the skills_ontology.json schema.
    """
    # Filter to IM (importance) and LV (level) scales
    df_filtered = df[df["Scale ID"].isin(["IM", "LV"])].copy()
    df_filtered["Data Value"] = pd.to_numeric(df_filtered["Data Value"], errors="coerce")
    df_filtered = df_filtered[df_filtered["Data Value"] >= threshold].dropna(subset=["Data Value"])

    logger.info(
        "After filtering (scale ∈ {IM, LV}, value ≥ %.1f): %d rows.", threshold, len(df_filtered)
    )

    # Aggregate per Element Name
    # ── key: (element_id, element_name)  value: list of (soc_code, title, mean_value)
    skill_data: Dict[tuple, Dict[str, Any]] = defaultdict(
        lambda: {"occupations_map": {}, "values": []}
    )

    for _, row in df_filtered.iterrows():
        key = (str(row["Element ID"]).strip(), str(row["Element Name"]).strip())
        soc_code = str(row["O*NET-SOC Code"]).strip()
        title    = str(row["Title"]).strip()
        value    = float(row["Data Value"])

        entry = skill_data[key]
        entry["values"].append(value)

        if soc_code not in entry["occupations_map"]:
            entry["occupations_map"][soc_code] = {"code": soc_code, "title": title, "importance": value}
        else:
            # Keep max importance for duplicate scale rows
            if value > entry["occupations_map"][soc_code]["importance"]:
                entry["occupations_map"][soc_code]["importance"] = value

    # Build output list
    ontology: List[Dict[str, Any]] = []
    for (element_id, element_name), data in skill_data.items():
        occupations = sorted(
            data["occupations_map"].values(),
            key=lambda o: o["importance"],
            reverse=True,
        )
        occupation_codes = [o["code"] for o in occupations]
        mean_importance = round(sum(data["values"]) / len(data["values"]), 3) if data["values"] else 0.0

        ontology.append(
            {
                "name":        element_name,
                "element_id":  element_id,
                "category":    _infer_category(element_id),
                "domains":     _infer_domains(occupation_codes),
                "occupations": occupations[:50],  # cap at 50 per skill to keep file ≤ ~5 MB
                "importance":  mean_importance,
            }
        )

    # Sort by importance descending
    ontology.sort(key=lambda s: s["importance"], reverse=True)
    logger.info("Generated ontology with %d unique skill elements.", len(ontology))
    return ontology


def _wrap_in_domains_schema(flat_skills: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Wrap the flat skill list in the legacy 'domains' dict schema so the
    existing Flask app.py and Spring Boot DataLoader continue to work
    without modification.

    Legacy schema:
    {
      "domains": {
        "Information Technology": [{ "name", "category", "description", ... }],
        ...
      }
    }
    """
    domain_buckets: Dict[str, List[Dict[str, Any]]] = defaultdict(list)

    for skill in flat_skills:
        # Place skill in every domain it belongs to, or 'General' if none
        target_domains = skill.get("domains") or ["General"]
        for domain in target_domains:
            domain_buckets[domain].append(
                {
                    "name":        skill["name"],
                    "category":    skill["category"],
                    "description": (
                        f"{skill['name']} ({skill['category']}) — "
                        f"mean importance {skill['importance']:.2f}/5.0 across "
                        f"{len(skill['occupations'])} occupations."
                    ),
                    "element_id":  skill["element_id"],
                    "importance":  skill["importance"],
                }
            )

    # The new top-level also exposes the flat list for data_pipeline.py
    return {
        "meta": {
            "source":    "O*NET 28.0",
            "url":       "https://www.onetcenter.org/database.html",
            "skill_count": len(flat_skills),
        },
        "skills": flat_skills,          # used by data_pipeline.py
        "domains": dict(domain_buckets),  # used by legacy app.py / DataLoader
    }


def run(skills_txt: Path, output_path: Path, threshold: float) -> None:
    """Full ontology build pipeline."""
    if not skills_txt.exists():
        print(
            "\n" + "=" * 70 + "\n"
            "⚠  O*NET Skills.txt not found at:\n"
            f"     {skills_txt}\n\n"
            "   Download it free from:\n"
            "     https://www.onetcenter.org/database.html\n"
            "     → Database → Skills.txt  (or complete ZIP)\n\n"
            "   Save as:  ai-service/data/Skills.txt\n"
            "   Then re-run:  python ai-service/build_onet_ontology.py\n"
            + "=" * 70 + "\n",
            file=sys.stderr,
            flush=True,
        )
        sys.exit(1)

    df = _load_skills_txt(skills_txt)
    flat_ontology = build_ontology(df, threshold)
    wrapped = _wrap_in_domains_schema(flat_ontology)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as fh:
        json.dump(wrapped, fh, indent=2, ensure_ascii=False)

    logger.info(
        "skills_ontology.json saved → %s  (%d skills, %d domain buckets)",
        output_path,
        len(flat_ontology),
        len(wrapped["domains"]),
    )
    print(
        f"\n✅  Ontology built successfully.\n"
        f"   Skills: {len(flat_ontology)}\n"
        f"   Domains: {', '.join(sorted(wrapped['domains'].keys()))}\n"
        f"   Output: {output_path}\n",
        flush=True,
    )


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Build skills_ontology.json from O*NET 28.0 Skills.txt. "
            "Download Skills.txt from https://www.onetcenter.org/database.html"
        )
    )
    parser.add_argument(
        "--skills",
        type=Path,
        default=DEFAULT_SKILLS_TXT,
        help=f"Path to O*NET Skills.txt (default: {DEFAULT_SKILLS_TXT})",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Output path for skills_ontology.json (default: {DEFAULT_OUTPUT})",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=IMPORTANCE_THRESHOLD,
        help=f"Minimum importance/level score to include (default: {IMPORTANCE_THRESHOLD})",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run(skills_txt=args.skills, output_path=args.output, threshold=args.threshold)
