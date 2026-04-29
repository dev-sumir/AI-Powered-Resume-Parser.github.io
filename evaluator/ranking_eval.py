"""
evaluator/ranking_eval.py  –  Feature 5b: Ranking Evaluation

For each of 5 sample job descriptions:
  1. Rank all test resumes using cosine-only, weighted-only, and hybrid methods
  2. Compare to expert-annotated relevance scores (0-3 scale)
  3. Compute NDCG@5, NDCG@10, Precision@5, Precision@10
  4. Save results to metrics.xlsx sheet "Ranking_Results"

Expected relevance labels file: data/job_descriptions/relevance_labels.json
Format:
{
  "software_engineer": {
    "resume_001.pdf": 3,
    "resume_002.pdf": 1,
    ...
  },
  ...
}
"""

import json
import os
from pathlib import Path
from typing import Dict, List, Any, Optional

import numpy as np

from config import JD_DIR, RESUME_DIR
from ingestion import ingest_document
from preprocessing import preprocess
from ner.ner_model import get_ner_model
from ranking.similarity import compute_batch_cosine
from ranking.scoring import compute_weighted_score
from utils.metrics_logger import append_ranking_results
from utils.logger import get_logger

logger = get_logger("evaluator.ranking")


# ─────────────────────────────────────────────────────────────────────────────
# NDCG & Precision helpers
# ─────────────────────────────────────────────────────────────────────────────

def _dcg_at_k(relevances: List[float], k: int) -> float:
    """Compute Discounted Cumulative Gain at k."""
    relevances = relevances[:k]
    return sum(
        (2 ** rel - 1) / np.log2(idx + 2)
        for idx, rel in enumerate(relevances)
    )


def _ndcg_at_k(predicted_relevances: List[float], k: int) -> float:
    """Compute Normalised DCG at k."""
    dcg  = _dcg_at_k(predicted_relevances, k)
    ideal = sorted(predicted_relevances, reverse=True)
    idcg = _dcg_at_k(ideal, k)
    return dcg / idcg if idcg > 0 else 0.0


def _precision_at_k(relevances: List[float], k: int, threshold: float = 2.0) -> float:
    """Fraction of top-k results that are 'relevant' (relevance >= threshold)."""
    top_k = relevances[:k]
    if not top_k:
        return 0.0
    return sum(1 for r in top_k if r >= threshold) / len(top_k)


# ─────────────────────────────────────────────────────────────────────────────
# Load helpers
# ─────────────────────────────────────────────────────────────────────────────

def _load_jd_texts(jd_dir: str) -> Dict[str, str]:
    """
    Load job description text files from jd_dir.
    Supports .txt files named after the JD (e.g., software_engineer.txt).
    Returns {jd_name: text}.
    """
    jds = {}
    for fp in Path(jd_dir).glob("*.txt"):
        try:
            with open(fp, encoding="utf-8") as fh:
                jds[fp.stem] = fh.read().strip()
        except Exception as exc:
            logger.warning("Could not read JD %s: %s", fp.name, exc)
    return jds


def _load_jd_metadata(jd_dir: str) -> Dict[str, Dict]:
    """
    Load JD metadata JSON (required_skills, required_years, required_education).
    Falls back to empty defaults if not found.
    """
    meta_file = os.path.join(jd_dir, "jd_metadata.json")
    if os.path.isfile(meta_file):
        with open(meta_file, encoding="utf-8") as fh:
            return json.load(fh)
    return {}


def _load_relevance_labels(jd_dir: str) -> Dict[str, Dict[str, int]]:
    """Load expert relevance labels {jd_name: {resume_filename: score 0-3}}."""
    label_file = os.path.join(jd_dir, "relevance_labels.json")
    if os.path.isfile(label_file):
        with open(label_file, encoding="utf-8") as fh:
            return json.load(fh)
    logger.warning("relevance_labels.json not found – evaluation will use dummy scores.")
    return {}


def _load_resumes(resume_dir: str) -> List[Dict]:
    """Ingest and preprocess all resumes from resume_dir."""
    resumes = []
    ner_model = get_ner_model()
    for ext in ("*.pdf", "*.docx", "*.txt"):
        for fp in Path(resume_dir).glob(ext):
            try:
                doc = ingest_document(str(fp))
                prep = preprocess(doc["text"])
                profile = ner_model.extract(doc["text"])
                resumes.append({
                    "filename": fp.name,
                    "text":     prep["cleaned_text"],
                    "tokens":   prep["tokens"],
                    "profile":  profile,
                })
            except Exception as exc:
                logger.warning("Skipping resume %s: %s", fp.name, exc)
    logger.info("Loaded %d resumes from %s", len(resumes), resume_dir)
    return resumes


# ─────────────────────────────────────────────────────────────────────────────
# Core evaluation logic per JD
# ─────────────────────────────────────────────────────────────────────────────

def _rank_by_method(resumes, jd_text, jd_meta, method="hybrid"):
    """Return list of (filename, score) sorted descending."""
    texts = [r["text"] for r in resumes]
    cosine_scores = compute_batch_cosine(texts, jd_text)

    scored = []
    for idx, resume in enumerate(resumes):
        cs = cosine_scores[idx]
        ws_result = compute_weighted_score(resume["profile"], resume["text"], jd_meta)
        ws = ws_result["weighted_score"]

        if method == "cosine":
            score = cs
        elif method == "weighted":
            score = ws
        else:  # hybrid
            score = 0.5 * cs + 0.5 * ws

        scored.append((resume["filename"], score))

    scored.sort(key=lambda x: x[1], reverse=True)
    return scored


def evaluate_ranking(
    jd_dir: str = JD_DIR,
    resume_dir: str = RESUME_DIR,
    model_version: str = "v1.0",
    save_results: bool = True,
) -> List[Dict]:
    """
    Full ranking evaluation across all JDs and three methods.
    Returns list of result dicts.
    """
    jd_texts    = _load_jd_texts(jd_dir)
    jd_metas    = _load_jd_metadata(jd_dir)
    rel_labels  = _load_relevance_labels(jd_dir)
    resumes     = _load_resumes(resume_dir)

    if not jd_texts:
        logger.warning(
            "No JD .txt files found in %s.\n"
            "Please add job description text files to run ranking evaluation.",
            jd_dir,
        )
        return []

    if not resumes:
        logger.warning(
            "No resumes found in %s.\n"
            "Please add PDF/DOCX/TXT resumes to run ranking evaluation.",
            resume_dir,
        )
        return []

    all_results = []
    methods = ["cosine", "weighted", "hybrid"]

    print(f"\n{'='*88}")
    print(f"  Ranking Evaluation – {len(jd_texts)} JDs × {len(resumes)} resumes × {len(methods)} methods")
    print(f"{'='*88}")
    print(f"{'JD':<25} {'Method':<10} {'NDCG@5':>8} {'NDCG@10':>9} {'P@5':>8} {'P@10':>8}")
    print(f"{'-'*25} {'-'*10} {'-'*8} {'-'*9} {'-'*8} {'-'*8}")

    for jd_name, jd_text in jd_texts.items():
        jd_meta = jd_metas.get(jd_name, {
            "text": jd_text,
            "required_skills":   [],
            "required_years":    0,
            "required_education": "bachelors",
        })
        jd_meta["text"] = jd_text

        gt_labels = rel_labels.get(jd_name, {})

        for method in methods:
            ranked = _rank_by_method(resumes, jd_text, jd_meta, method)

            # Build relevance list in ranked order (0 for unknown)
            predicted_relevances = [
                gt_labels.get(fname, 0) for fname, _ in ranked
            ]

            ndcg5  = _ndcg_at_k(predicted_relevances, 5)
            ndcg10 = _ndcg_at_k(predicted_relevances, 10)
            p5     = _precision_at_k(predicted_relevances, 5)
            p10    = _precision_at_k(predicted_relevances, 10)

            row = {
                "jd_name":    jd_name,
                "method":     method,
                "ndcg5":      round(ndcg5,  4),
                "ndcg10":     round(ndcg10, 4),
                "precision5": round(p5,     4),
                "precision10":round(p10,    4),
            }
            all_results.append(row)

            print(
                f"{jd_name[:25]:<25} {method:<10} {ndcg5:>8.4f} {ndcg10:>9.4f} "
                f"{p5:>8.4f} {p10:>8.4f}"
            )

    print(f"{'='*88}\n")

    if save_results:
        append_ranking_results(all_results, model_version=model_version)

    return all_results
