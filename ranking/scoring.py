"""
ranking/scoring.py  –  Feature 4b: Weighted Relevance Scoring

Computes a weighted composite score from three signals:
  - Skills match   (weight = 0.45)
  - Experience match (weight = 0.35)
  - Education match  (weight = 0.20)

All weights are configurable in config.py.
"""

import re
from typing import List, Dict, Any

from config import (
    WEIGHT_SKILLS, WEIGHT_EXPERIENCE, WEIGHT_EDUCATION,
    EDUCATION_LEVELS
)
from utils.logger import get_logger

logger = get_logger("ranking.scoring")

# ─── Year extraction regex ────────────────────────────────────────────────────
_YEARS_RE = re.compile(
    r"""
    (\d+(?:\.\d+)?)\s*(?:years?|yrs?|yr)  # "3 years" / "2.5 yr"
    |(\d+)\s*\+?\s*years?\s+(?:of\s+)?(?:experience|exp)  # "5+ years experience"
    """,
    re.IGNORECASE | re.VERBOSE,
)

_DEGREE_WORDS = {
    "phd", "ph.d", "doctorate", "doctoral",
    "masters", "master", "m.sc", "msc", "mba", "m.tech", "m.e",
    "bachelors", "bachelor", "b.sc", "bsc", "b.tech", "b.e", "b.a", "b.s",
    "diploma", "associate",
}


# ─────────────────────────────────────────────────────────────────────────────
# Individual signal functions
# ─────────────────────────────────────────────────────────────────────────────

def _skills_score(candidate_skills: List[str], required_skills: List[str]) -> float:
    """
    Fraction of required skills present in the candidate's skill list.
    Matching is case-insensitive.
    Returns 0.0 if required_skills is empty.
    """
    if not required_skills:
        logger.warning("No required skills provided – skills_score defaults to 0.5")
        return 0.5  # neutral when JD has no explicit skills

    cand_lower = {s.lower().strip() for s in candidate_skills}
    req_lower  = {s.lower().strip() for s in required_skills}

    matched = cand_lower & req_lower
    score = len(matched) / len(req_lower)
    logger.debug(
        "Skills: matched=%d / required=%d  → score=%.4f",
        len(matched), len(req_lower), score,
    )
    return min(score, 1.0)


def _extract_years(text: str) -> float:
    """Extract the maximum years-of-experience mentioned in *text*."""
    hits = _YEARS_RE.findall(text)
    values = []
    for g1, g2 in hits:
        val = g1 or g2
        if val:
            try:
                values.append(float(val))
            except ValueError:
                pass
    return max(values) if values else 0.0


def _experience_score(candidate_text: str, required_years: float) -> float:
    """
    Compare candidate's extracted experience years against required years.
    Score = min(candidate_years / required_years, 1.0).
    If required_years == 0, return 1.0 (no experience requirement).
    """
    if required_years <= 0:
        return 1.0

    candidate_years = _extract_years(candidate_text)
    score = min(candidate_years / required_years, 1.0)
    logger.debug(
        "Experience: candidate_years=%.1f  required=%.1f  → score=%.4f",
        candidate_years, required_years, score,
    )
    return score


def _detect_degree_level(text: str) -> int:
    """
    Scan *text* for degree keywords and return the highest education level found.
    Uses EDUCATION_LEVELS from config.
    Returns 0 if no degree found.
    """
    text_lower = text.lower()
    best = 0
    for keyword, level in EDUCATION_LEVELS.items():
        if re.search(r"\b" + re.escape(keyword) + r"\b", text_lower):
            best = max(best, level)
    return best


def _education_score(candidate_text: str,
                     required_level_str: str,
                     candidate_education: List[str]) -> float:
    """
    Compare candidate education level vs. required level.
    Score = 1.0 if candidate_level >= required_level else 0.5.
    """
    # Determine required level
    req_level = EDUCATION_LEVELS.get(required_level_str.lower().strip(), 2)  # default: Bachelors

    # Search candidate education fields + full resume text
    combined = " ".join(candidate_education) + " " + candidate_text
    cand_level = _detect_degree_level(combined)

    score = 1.0 if cand_level >= req_level else 0.5
    logger.debug(
        "Education: cand_level=%d  req_level=%d  → score=%.1f",
        cand_level, req_level, score,
    )
    return score


# ─────────────────────────────────────────────────────────────────────────────
# Main public API
# ─────────────────────────────────────────────────────────────────────────────

def compute_weighted_score(
    candidate_profile: Dict[str, Any],
    resume_text: str,
    job_description: Dict[str, Any],
) -> Dict[str, float]:
    """
    Compute the weighted relevance score for one candidate against one JD.

    Parameters
    ----------
    candidate_profile : dict   Output of ner_model.extract()
    resume_text       : str    Raw/cleaned resume text (for year extraction)
    job_description   : dict   Must contain:
        {
          "required_skills":   List[str],
          "required_years":    float,
          "required_education": str   e.g. "bachelors", "masters", "phd"
        }

    Returns
    -------
    dict:
      {
        "skills_score":     float,
        "experience_score": float,
        "education_score":  float,
        "weighted_score":   float,   # final weighted composite
      }
    """
    try:
        required_skills    = job_description.get("required_skills", [])
        required_years     = float(job_description.get("required_years", 0))
        required_education = job_description.get("required_education", "bachelors")

        candidate_skills    = candidate_profile.get("skills", [])
        candidate_education = candidate_profile.get("education", [])

        s_score = _skills_score(candidate_skills, required_skills)
        e_score = _experience_score(resume_text, required_years)
        d_score = _education_score(resume_text, required_education, candidate_education)

        weighted = (
            s_score * WEIGHT_SKILLS +
            e_score * WEIGHT_EXPERIENCE +
            d_score * WEIGHT_EDUCATION
        )
        weighted = min(weighted, 1.0)

        result = {
            "skills_score":     round(s_score, 4),
            "experience_score": round(e_score, 4),
            "education_score":  round(d_score, 4),
            "weighted_score":   round(weighted, 4),
        }
        logger.info(
            "Weighted score breakdown: skills=%.3f  exp=%.3f  edu=%.3f  → weighted=%.4f",
            s_score, e_score, d_score, weighted,
        )
        return result

    except Exception as exc:
        logger.error("compute_weighted_score failed: %s", exc)
        raise
