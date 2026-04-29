"""
app.py  –  Feature 6: Flask REST API (consumed by the React/Vite frontend)

Routes:
  GET  /health            → liveness probe
  POST /analyze           → analyse one resume against a JD
  POST /rank              → rank multiple resumes against one JD
"""

import os
import uuid
import json
from pathlib import Path
from typing import List

from flask import Flask, request, jsonify
from flask_cors import CORS
from werkzeug.utils import secure_filename

from config import (
    UPLOAD_FOLDER, ALLOWED_EXTENSIONS,
    MAX_CONTENT_LENGTH, FLASK_HOST, FLASK_PORT, FLASK_DEBUG
)
from ingestion     import ingest_document
from preprocessing import preprocess
from ner.ner_model import get_ner_model
from ranking.ranker import rank_candidates
from utils.logger  import get_logger

logger = get_logger("flask.app")

# ─── App setup ────────────────────────────────────────────────────────────────
app = Flask(__name__)
CORS(app)   # allow Vite dev-server (port 5173) to call Flask (port 5000)
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH
app.config["UPLOAD_FOLDER"]      = UPLOAD_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _allowed(filename: str) -> bool:
    return "." in filename and \
           filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def _save_upload(file_storage) -> str:
    """Save an uploaded file with a unique name; return filepath."""
    orig  = secure_filename(file_storage.filename)
    ext   = orig.rsplit(".", 1)[-1] if "." in orig else "txt"
    unique = f"{uuid.uuid4().hex}.{ext}"
    path   = os.path.join(UPLOAD_FOLDER, unique)
    file_storage.save(path)
    return path


def _process_resume(filepath: str) -> dict:
    """Full pipeline for one resume file → profile + text."""
    doc     = ingest_document(filepath)
    prep    = preprocess(doc["text"])
    profile = get_ner_model().extract(doc["text"])
    return {
        "filename":    doc["filename"],
        "format":      doc["format"],
        "page_count":  doc["page_count"],
        "word_count":  doc["word_count"],
        "text":        prep["cleaned_text"],
        "tokens":      prep["tokens"],
        "profile":     profile,
    }


def _parse_jd_from_request(data: dict) -> dict:
    """
    Build a JD dict from POST data.
    Accepts either 'jd_text' field or 'jd' object with full metadata.
    """
    if "jd" in data and isinstance(data["jd"], dict):
        jd = data["jd"]
        if "text" not in jd:
            jd["text"] = ""
        return jd

    jd_text = data.get("jd_text", "")
    return {
        "text":              jd_text,
        "required_skills":   data.get("required_skills", []),
        "required_years":    float(data.get("required_years", 0)),
        "required_education":data.get("required_education", "bachelors"),
    }


# ─────────────────────────────────────────────────────────────────────────────
# Routes
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/health")
def health():
    return jsonify({"status": "ok"})


@app.route("/analyze", methods=["POST"])
def analyze():
    """
    Analyze a single uploaded resume against a job description.
    Form fields:
      resume   – file upload
      jd_text  – job description text
      required_skills   – comma-separated string (optional)
      required_years    – float (optional)
      required_education – str (optional)
    Returns JSON with profile + score breakdown.
    """
    try:
        if "resume" not in request.files:
            return jsonify({"error": "No resume file provided"}), 400

        file = request.files["resume"]
        if not file or not _allowed(file.filename):
            return jsonify({"error": "Invalid file type. Use PDF, DOCX, or TXT."}), 400

        filepath = _save_upload(file)
        try:
            candidate = _process_resume(filepath)
        finally:
            # Clean up upload
            try:
                os.remove(filepath)
            except OSError:
                pass

        jd_text = request.form.get("jd_text", "")
        skills_raw = request.form.get("required_skills", "")
        required_skills = [s.strip() for s in skills_raw.split(",") if s.strip()]

        jd = {
            "text":              jd_text,
            "required_skills":   required_skills,
            "required_years":    float(request.form.get("required_years", 0)),
            "required_education":request.form.get("required_education", "bachelors"),
        }

        ranked = rank_candidates([candidate], jd)
        result = ranked[0] if ranked else {}

        return jsonify({
            "profile": candidate["profile"],
            "scores":  {
                "cosine_score":     result.get("cosine_score", 0),
                "skills_score":     result.get("skills_score", 0),
                "experience_score": result.get("experience_score", 0),
                "education_score":  result.get("education_score", 0),
                "weighted_score":   result.get("weighted_score", 0),
                "final_score":      result.get("final_score", 0),
            },
            "metadata": {
                "filename":   candidate["filename"],
                "format":     candidate["format"],
                "page_count": candidate["page_count"],
                "word_count": candidate["word_count"],
            }
        })

    except Exception as exc:
        logger.error("/analyze error: %s", exc)
        return jsonify({"error": str(exc)}), 500


@app.route("/rank", methods=["POST"])
def rank():
    """
    Rank multiple uploaded resumes against one job description.
    Form fields:
      resumes[]    – multiple file uploads
      jd_text      – job description text
      required_skills   – comma-separated
      required_years    – float
      required_education – str
    Returns JSON ranking table.
    """
    try:
        files = request.files.getlist("resumes[]")
        if not files or all(f.filename == "" for f in files):
            return jsonify({"error": "No resume files provided"}), 400

        valid_files = [f for f in files if f and _allowed(f.filename)]
        if not valid_files:
            return jsonify({"error": "No valid resume files (PDF/DOCX/TXT)."}), 400

        # Save uploads temporarily
        saved_paths = [_save_upload(f) for f in valid_files]

        candidates = []
        errors = []
        for path in saved_paths:
            try:
                candidates.append(_process_resume(path))
            except Exception as exc:
                errors.append(str(exc))
            finally:
                try:
                    os.remove(path)
                except OSError:
                    pass

        jd_text    = request.form.get("jd_text", "")
        skills_raw = request.form.get("required_skills", "")
        required_skills = [s.strip() for s in skills_raw.split(",") if s.strip()]

        jd = {
            "text":              jd_text,
            "required_skills":   required_skills,
            "required_years":    float(request.form.get("required_years", 0)),
            "required_education":request.form.get("required_education", "bachelors"),
        }

        ranked = rank_candidates(candidates, jd)

        return jsonify({
            "ranked_candidates": ranked,
            "total":  len(ranked),
            "errors": errors,
        })

    except Exception as exc:
        logger.error("/rank error: %s", exc)
        return jsonify({"error": str(exc)}), 500


# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    logger.info("Starting Flask app on %s:%d", FLASK_HOST, FLASK_PORT)
    app.run(host=FLASK_HOST, port=FLASK_PORT, debug=FLASK_DEBUG)
