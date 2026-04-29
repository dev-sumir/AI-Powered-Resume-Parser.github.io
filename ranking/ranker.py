"""
ranking/ranker.py  –  Feature 4c: Final Hybrid Ranking

Combines:
  final_score = 0.5 * cosine_similarity + 0.5 * weighted_relevance_score

Returns candidates sorted descending by final_score, each annotated with
all component scores.
"""

from typing import List, Dict, Any

from ranking.similarity import compute_batch_cosine
from ranking.scoring   import compute_weighted_score
from config import COSINE_WEIGHT, WEIGHTED_WEIGHT
from utils.logger import get_logger

logger = get_logger("ranking.ranker")


def rank_candidates(
    candidates: List[Dict[str, Any]],
    job_description: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """
    Rank a list of candidates against a job description using the hybrid score.

    Parameters
    ----------
    candidates : List[dict]
        Each dict must contain:
          {
            "filename":  str,
            "text":      str,          # pre-processed text for TF-IDF
            "profile":   dict,         # output of ner_model.extract()
          }

    job_description : dict
        {
          "text":              str,    # JD text for cosine similarity
          "required_skills":   List[str],
          "required_years":    float,
          "required_education":str,
        }

    Returns
    -------
    List[dict] sorted descending by 'final_score':
        {
          "rank":            int,
          "filename":        str,
          "name":            str,
          "cosine_score":    float,
          "skills_score":    float,
          "experience_score":float,
          "education_score": float,
          "weighted_score":  float,
          "final_score":     float,
        }
    """
    try:
        if not candidates:
            logger.warning("rank_candidates called with empty candidate list.")
            return []

        jd_text = job_description.get("text", "")
        resume_texts = [c["text"] for c in candidates]

        # ── Step 1: batch cosine similarity ──────────────────────────────────
        logger.info("Computing cosine similarities for %d candidates …", len(candidates))
        cosine_scores = compute_batch_cosine(resume_texts, jd_text)

        # ── Step 2: weighted scores per candidate ─────────────────────────────
        results = []
        for idx, candidate in enumerate(candidates):
            profile     = candidate.get("profile", {})
            resume_text = candidate.get("text", "")

            weighted_result = compute_weighted_score(profile, resume_text, job_description)
            cosine_score    = cosine_scores[idx]

            final_score = (
                COSINE_WEIGHT   * cosine_score +
                WEIGHTED_WEIGHT * weighted_result["weighted_score"]
            )
            final_score = round(min(final_score, 1.0), 4)

            results.append({
                "filename":         candidate.get("filename", f"resume_{idx+1}"),
                "name":             profile.get("name", "Unknown"),
                "cosine_score":     round(cosine_score, 4),
                "skills_score":     weighted_result["skills_score"],
                "experience_score": weighted_result["experience_score"],
                "education_score":  weighted_result["education_score"],
                "weighted_score":   weighted_result["weighted_score"],
                "final_score":      final_score,
            })

        # ── Step 3: sort descending ───────────────────────────────────────────
        results.sort(key=lambda x: x["final_score"], reverse=True)

        for i, r in enumerate(results, start=1):
            r["rank"] = i
            logger.info(
                "Rank %2d | %-30s | cosine=%.3f  weighted=%.3f  final=%.4f",
                i, r["filename"][:30], r["cosine_score"], r["weighted_score"], r["final_score"],
            )

        return results

    except Exception as exc:
        logger.error("rank_candidates failed: %s", exc)
        raise
