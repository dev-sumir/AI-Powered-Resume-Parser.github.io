"""
ner/ner_model.py  –  Feature 3 (Inference): Load trained NER model and run inference.

Returns a structured candidate profile dict:
{
  "name":            str,
  "contact":         {"email": str, "phone": str},
  "education":       [{"text": str, "label": "EDUCATION"}, ...],
  "experience":      [...],
  "skills":          [...],
  "certifications":  [...],
  "raw_entities":    [(text, label), ...]
}
"""

import re
import os
from typing import Dict, List, Any, Optional

import spacy

from config import MODEL_DIR, ENTITY_LABELS, SPACY_BASE_MODEL
from utils.logger import get_logger

logger = get_logger("ner.model")

# ─── Regex fallbacks for contact info ─────────────────────────────────────────
_EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+\.[a-zA-Z]{2,}\b")
_PHONE_RE = re.compile(r"(?:\+?\d[\d\s\-().]{6,14}\d)")


class NERModel:
    """
    Wrapper around the trained (or fallback) spaCy NER model.
    Lazily loads the model on first call.
    """

    def __init__(self, model_dir: str = MODEL_DIR):
        self.model_dir = model_dir
        self._nlp: Optional[spacy.Language] = None

    def _load(self) -> spacy.Language:
        if self._nlp is not None:
            return self._nlp

        # Prefer trained model; fall back to base spaCy model
        if os.path.isdir(self.model_dir) and os.listdir(self.model_dir):
            try:
                self._nlp = spacy.load(self.model_dir)
                logger.info("Loaded trained NER model from: %s", self.model_dir)
                return self._nlp
            except Exception as exc:
                logger.warning("Could not load trained model (%s); falling back.", exc)

        # Fallback: base spaCy model
        try:
            self._nlp = spacy.load(SPACY_BASE_MODEL)
            logger.info("Loaded fallback spaCy model: %s", SPACY_BASE_MODEL)
        except OSError:
            logger.warning("Base model '%s' not found – using blank model.", SPACY_BASE_MODEL)
            self._nlp = spacy.blank("en")

        return self._nlp

    # ──────────────────────────────────────────────────────────────────────────
    def extract(self, text: str) -> Dict[str, Any]:
        """
        Run NER on *text* and return a structured candidate profile.

        Entity labels expected from the trained model:
          PERSON, CONTACT, EDUCATION, EXPERIENCE, SKILLS, CERTIFICATIONS

        For models that don't have these labels, we apply regex/heuristic
        fallbacks so the pipeline always returns a valid structure.
        """
        try:
            nlp = self._load()
            doc = nlp(text[:100_000])  # guard against very long documents

            # Collect entities by label
            entity_map: Dict[str, List[str]] = {label: [] for label in ENTITY_LABELS}
            raw_entities: List[tuple] = []

            for ent in doc.ents:
                raw_entities.append((ent.text.strip(), ent.label_))
                if ent.label_ in entity_map:
                    entity_map[ent.label_].append(ent.text.strip())
                # Map standard spaCy labels to our schema
                elif ent.label_ == "ORG":
                    entity_map["EXPERIENCE"].append(ent.text.strip())
                elif ent.label_ in ("GPE", "FAC", "LOC"):
                    pass  # skip location
                elif ent.label_ in ("WORK_OF_ART", "PRODUCT"):
                    entity_map["SKILLS"].append(ent.text.strip())

            # ── Contact info via regex (always reliable) ──────────────────────
            emails = _EMAIL_RE.findall(text)
            phones = _PHONE_RE.findall(text)
            email_str = emails[0] if emails else ""
            phone_str = phones[0].strip() if phones else ""

            # ── Name: first PERSON entity or first line heuristic ─────────────
            name = entity_map["PERSON"][0] if entity_map["PERSON"] else _heuristic_name(text)

            # ── De-duplicate ──────────────────────────────────────────────────
            def _dedup(lst):
                seen, out = set(), []
                for item in lst:
                    key = item.lower()
                    if key not in seen:
                        seen.add(key)
                        out.append(item)
                return out

            profile = {
                "name":           name,
                "contact":        {"email": email_str, "phone": phone_str},
                "education":      _dedup(entity_map["EDUCATION"]),
                "experience":     _dedup(entity_map["EXPERIENCE"]),
                "skills":         _dedup(entity_map["SKILLS"] + _heuristic_skills(text)),
                "certifications": _dedup(entity_map["CERTIFICATIONS"]),
                "raw_entities":   raw_entities,
            }

            logger.info(
                "NER extract done – name='%s'  skills=%d  experience=%d  education=%d",
                profile["name"],
                len(profile["skills"]),
                len(profile["experience"]),
                len(profile["education"]),
            )
            return profile

        except Exception as exc:
            logger.error("NER extraction failed: %s", exc)
            raise


# ─────────────────────────────────────────────────────────────────────────────
# Heuristic helpers
# ─────────────────────────────────────────────────────────────────────────────

_SKILL_KEYWORDS = {
    "python", "java", "javascript", "typescript", "c++", "c#", "golang", "rust",
    "sql", "nosql", "mongodb", "postgresql", "mysql", "redis",
    "docker", "kubernetes", "aws", "azure", "gcp", "terraform",
    "react", "angular", "vue", "node", "django", "flask", "fastapi",
    "machine learning", "deep learning", "nlp", "computer vision",
    "tensorflow", "pytorch", "scikit-learn", "pandas", "numpy",
    "git", "linux", "agile", "scrum", "jira", "excel", "powerbi", "tableau",
    "communication", "leadership", "teamwork", "problem solving",
    "project management", "data analysis", "r", "scala", "spark", "hadoop",
}


def _heuristic_skills(text: str) -> List[str]:
    """Extract skills by keyword matching as a fallback."""
    text_lower = text.lower()
    found = []
    for skill in _SKILL_KEYWORDS:
        # Use word-boundary matching for multi-word skills
        pattern = r"\b" + re.escape(skill) + r"\b"
        if re.search(pattern, text_lower):
            found.append(skill.title() if " " not in skill else skill.title())
    return found


def _heuristic_name(text: str) -> str:
    """
    Guess the candidate name from the first non-empty line that looks like
    a proper name (2-4 capitalised words, no digits).
    """
    for line in text.split("\n")[:10]:
        line = line.strip()
        if not line or any(c.isdigit() for c in line):
            continue
        words = line.split()
        if 2 <= len(words) <= 4 and all(w[0].isupper() for w in words if w):
            return line
    return "Unknown"


# ─────────────────────────────────────────────────────────────────────────────
# Module-level convenience instance
# ─────────────────────────────────────────────────────────────────────────────
_default_model: Optional[NERModel] = None


def get_ner_model() -> NERModel:
    global _default_model
    if _default_model is None:
        _default_model = NERModel()
    return _default_model


def extract_entities(text: str) -> Dict[str, Any]:
    """Module-level shortcut: extract_entities(text) → profile dict."""
    return get_ner_model().extract(text)
