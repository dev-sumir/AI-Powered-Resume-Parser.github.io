"""
ranking/similarity.py  –  Feature 4a: TF-IDF Cosine Similarity

Vectorises resume text and job-description text using scikit-learn TF-IDF,
then computes cosine similarity in [0, 1].
"""

from typing import List, Tuple

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

from config import TFIDF_MAX_FEATURES, TFIDF_NGRAM_RANGE
from utils.logger import get_logger

logger = get_logger("ranking.similarity")

# ─── Module-level vectoriser – shared across calls ────────────────────────────
_vectorizer = TfidfVectorizer(
    max_features=TFIDF_MAX_FEATURES,
    ngram_range=TFIDF_NGRAM_RANGE,
    sublinear_tf=True,          # log TF scaling
    strip_accents="unicode",
    analyzer="word",
    min_df=1,
)


def compute_cosine_similarity(resume_text: str, jd_text: str) -> float:
    """
    Compute TF-IDF cosine similarity between a single resume and a job description.

    Parameters
    ----------
    resume_text : str   Pre-processed resume text (cleaned, lemmatised).
    jd_text     : str   Pre-processed job description text.

    Returns
    -------
    float in [0.0, 1.0]
    """
    try:
        if not resume_text.strip() or not jd_text.strip():
            logger.warning("Empty text passed to compute_cosine_similarity – returning 0.")
            return 0.0

        tfidf_matrix = _vectorizer.fit_transform([resume_text, jd_text])
        score = float(cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0])
        score = max(0.0, min(1.0, score))     # clamp to [0,1]
        logger.debug("Cosine similarity = %.4f", score)
        return score

    except Exception as exc:
        logger.error("compute_cosine_similarity failed: %s", exc)
        raise


def compute_batch_cosine(resume_texts: List[str], jd_text: str) -> List[float]:
    """
    Efficiently compute cosine similarity for a batch of resumes against one JD.
    Fits TF-IDF on all documents together for consistent vocabulary.

    Parameters
    ----------
    resume_texts : List[str]   List of pre-processed resume texts.
    jd_text      : str         Pre-processed job description.

    Returns
    -------
    List[float]  Scores in [0, 1], one per resume.
    """
    try:
        if not resume_texts:
            return []

        corpus = resume_texts + [jd_text]
        tfidf_matrix = _vectorizer.fit_transform(corpus)

        jd_vector = tfidf_matrix[-1]          # last row
        resume_matrix = tfidf_matrix[:-1]     # all but last

        scores = cosine_similarity(resume_matrix, jd_vector).flatten()
        scores = np.clip(scores, 0.0, 1.0)
        logger.info(
            "Batch cosine: %d resumes  –  mean=%.4f  max=%.4f  min=%.4f",
            len(resume_texts), scores.mean(), scores.max(), scores.min(),
        )
        return scores.tolist()

    except Exception as exc:
        logger.error("compute_batch_cosine failed: %s", exc)
        raise
