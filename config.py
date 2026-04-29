"""
Global configuration for the Resume Parsing & Candidate Ranking System.
All weights, paths, and model settings are centralised here.
"""

import os

# ─── Base paths ────────────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATA_DIR             = os.path.join(BASE_DIR, "data")
ANNOTATED_DIR        = os.path.join(DATA_DIR, "annotated")
JD_DIR               = os.path.join(DATA_DIR, "job_descriptions")
RESUME_DIR           = os.path.join(DATA_DIR, "resumes")

RESULTS_DIR          = os.path.join(BASE_DIR, "results")
METRICS_FILE         = os.path.join(RESULTS_DIR, "metrics.xlsx")

MODEL_DIR            = os.path.join(BASE_DIR, "resume_ner")
UPLOAD_FOLDER        = os.path.join(BASE_DIR, "uploads")
LOG_FILE             = os.path.join(RESULTS_DIR, "system.log")

# ─── spaCy NER training ────────────────────────────────────────────────────────
SPACY_BASE_MODEL     = "en_core_web_sm"          # fallback if transformer unavailable
SPACY_TRF_MODEL      = "en_core_web_trf"
NER_ITERATIONS       = 30
NER_DROPOUT          = 0.2
ENTITY_LABELS        = ["PERSON", "CONTACT", "EDUCATION",
                         "EXPERIENCE", "SKILLS", "CERTIFICATIONS"]

# ─── Scoring weights ───────────────────────────────────────────────────────────
WEIGHT_SKILLS        = 0.45
WEIGHT_EXPERIENCE    = 0.35
WEIGHT_EDUCATION     = 0.20

COSINE_WEIGHT        = 0.50
WEIGHTED_WEIGHT      = 0.50

# ─── Education level mapping ───────────────────────────────────────────────────
EDUCATION_LEVELS = {
    "phd":       4, "doctorate": 4, "d.phil": 4,
    "masters":   3, "master":    3, "msc":    3, "mba": 3, "m.tech": 3, "m.e": 3,
    "bachelors": 2, "bachelor":  2, "bsc":    2, "b.tech": 2, "b.e": 2, "b.a": 2,
    "diploma":   1, "associate": 1,
}

# ─── Flask ─────────────────────────────────────────────────────────────────────
FLASK_HOST           = "0.0.0.0"
FLASK_PORT           = 5000
FLASK_DEBUG          = True
MAX_CONTENT_LENGTH   = 16 * 1024 * 1024   # 16 MB
ALLOWED_EXTENSIONS   = {"pdf", "docx", "txt"}

# ─── TF-IDF ────────────────────────────────────────────────────────────────────
TFIDF_MAX_FEATURES   = 5000
TFIDF_NGRAM_RANGE    = (1, 2)

# ─── Evaluation ────────────────────────────────────────────────────────────────
NDCG_K_VALUES        = [5, 10]
PRECISION_K_VALUES   = [5, 10]

# ─── Ensure all directories exist ──────────────────────────────────────────────
for _d in [DATA_DIR, ANNOTATED_DIR, JD_DIR, RESUME_DIR,
           RESULTS_DIR, MODEL_DIR, UPLOAD_FOLDER]:
    os.makedirs(_d, exist_ok=True)
