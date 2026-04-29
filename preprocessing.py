"""
preprocessing.py  –  Feature 2: NLP Preprocessing Pipeline
Steps (in order):
  1. Remove special chars / bullet symbols / extra whitespace  (regex)
  2. NLTK word tokenisation
  3. Stopword removal
  4. Lemmatisation (WordNetLemmatizer)
  5. POS tagging
Returns both cleaned text and token list.
"""

import re
import string
from typing import Dict, List, Any

from utils.logger import get_logger

logger = get_logger("preprocessing")

# ─── NLTK bootstrap (downloads only if missing) ────────────────────────────────
def _ensure_nltk():
    import nltk
    resources = [
        ("tokenizers/punkt",        "punkt"),
        ("tokenizers/punkt_tab",    "punkt_tab"),
        ("corpora/stopwords",       "stopwords"),
        ("corpora/wordnet",         "wordnet"),
        ("taggers/averaged_perceptron_tagger", "averaged_perceptron_tagger"),
        ("taggers/averaged_perceptron_tagger_eng", "averaged_perceptron_tagger_eng"),
    ]
    for path, pkg in resources:
        try:
            nltk.data.find(path)
        except LookupError:
            logger.info("Downloading NLTK resource: %s", pkg)
            nltk.download(pkg, quiet=True)

_ensure_nltk()

import nltk
from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from nltk import pos_tag
from nltk.corpus import wordnet

_STOP_WORDS = set(stopwords.words("english"))
_LEMMATIZER = WordNetLemmatizer()

# ─── Regex patterns ────────────────────────────────────────────────────────────
_BULLET_PATTERN  = re.compile(r"[•·▪▸►◆◇●○\-–—*]+")
_SPECIAL_PATTERN = re.compile(r"[^\w\s.,;:()\[\]@+]")
_WHITESPACE      = re.compile(r"\s+")
_EMAIL_PATTERN   = re.compile(r"\b[\w.+-]+@[\w-]+\.[a-zA-Z]{2,}\b")
_PHONE_PATTERN   = re.compile(r"\+?[\d\s\-().]{7,15}")
_URL_PATTERN     = re.compile(r"https?://\S+|www\.\S+")


def _wordnet_pos(treebank_tag: str) -> str:
    """Map Penn Treebank POS tag → WordNet POS for lemmatisation."""
    if treebank_tag.startswith("J"):
        return wordnet.ADJ
    if treebank_tag.startswith("V"):
        return wordnet.VERB
    if treebank_tag.startswith("N"):
        return wordnet.NOUN
    if treebank_tag.startswith("R"):
        return wordnet.ADV
    return wordnet.NOUN  # default


# ─── Step 1: text cleaning ─────────────────────────────────────────────────────
def clean_text(text: str) -> str:
    """
    Remove bullet symbols, special characters, and excess whitespace.
    Preserves emails and phone numbers so NER can still find them.
    """
    try:
        # Remove URLs
        text = _URL_PATTERN.sub(" ", text)
        # Remove bullet / list symbols
        text = _BULLET_PATTERN.sub(" ", text)
        # Strip remaining non-alphanumeric chars except for useful punctuation
        text = _SPECIAL_PATTERN.sub(" ", text)
        # Collapse whitespace
        text = _WHITESPACE.sub(" ", text)
        return text.strip()
    except Exception as exc:
        logger.error("clean_text failed: %s", exc)
        raise


# ─── Steps 2-5: full pipeline ─────────────────────────────────────────────────
def preprocess(text: str, remove_stopwords: bool = True) -> Dict[str, Any]:
    """
    Full preprocessing pipeline.

    Parameters
    ----------
    text : str
        Raw document text (typically from ingestion).
    remove_stopwords : bool
        Whether to filter stop words from the token list (default True).

    Returns
    -------
    dict with keys:
        cleaned_text  – str  : regex-cleaned text
        tokens        – list : lemmatised, (optionally) stop-word-free tokens
        pos_tags      – list : [(token, POS), ...] on raw tokens
        token_count   – int
    """
    try:
        # Step 1 – clean
        cleaned = clean_text(text)

        # Step 2 – tokenise
        raw_tokens = word_tokenize(cleaned)

        # Step 5 – POS tag (done on raw tokens for accuracy)
        pos_tags = pos_tag(raw_tokens)

        # Step 3 – stopword removal
        if remove_stopwords:
            filtered = [
                (tok, tag) for tok, tag in pos_tags
                if tok.lower() not in _STOP_WORDS
                and tok not in string.punctuation
                and len(tok) > 1
            ]
        else:
            filtered = [
                (tok, tag) for tok, tag in pos_tags
                if tok not in string.punctuation and len(tok) > 1
            ]

        # Step 4 – lemmatise using POS-aware lemmatiser
        lemmatised = [
            _LEMMATIZER.lemmatize(tok.lower(), _wordnet_pos(tag))
            for tok, tag in filtered
        ]

        logger.debug(
            "preprocess: raw_tokens=%d  after_filter=%d  lemmatised=%d",
            len(raw_tokens), len(filtered), len(lemmatised),
        )

        return {
            "cleaned_text": cleaned,
            "tokens":       lemmatised,
            "pos_tags":     pos_tags,
            "token_count":  len(lemmatised),
        }

    except Exception as exc:
        logger.error("preprocess failed: %s", exc)
        raise


def get_keywords(tokens: List[str], top_n: int = 30) -> List[str]:
    """
    Return the top-N most frequent tokens from a lemmatised token list.
    Useful for quick skill extraction fallback.
    """
    try:
        from collections import Counter
        freq = Counter(tokens)
        return [word for word, _ in freq.most_common(top_n)]
    except Exception as exc:
        logger.error("get_keywords failed: %s", exc)
        return []
