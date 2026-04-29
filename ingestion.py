"""
ingestion.py  –  Feature 1: Document Ingestion
Supports PDF (PyMuPDF), DOCX (python-docx), and plain-text files.
Returns clean raw text plus a metadata dict.
"""

import os
import re
from typing import Tuple, Dict, Any

from utils.logger import get_logger

logger = get_logger("ingestion")


# ─────────────────────────────────────────────────────────────────────────────
# Internal helpers
# ─────────────────────────────────────────────────────────────────────────────

def _clean_raw(text: str) -> str:
    """Collapse excessive whitespace / blank lines while preserving structure."""
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _parse_pdf(filepath: str) -> Tuple[str, int]:
    """
    Extract text from a PDF using PyMuPDF.
    Handles multi-column layouts by using the 'blocks' extraction mode,
    then sorts blocks by vertical position so reading order is preserved.
    Returns (text, page_count).
    """
    try:
        import fitz  # PyMuPDF
    except ImportError as exc:
        raise ImportError("PyMuPDF (fitz) is not installed. Run: pip install pymupdf") from exc

    try:
        doc = fitz.open(filepath)
        pages_text = []
        for page_num, page in enumerate(doc):
            # Get blocks sorted top-to-bottom then left-to-right
            blocks = page.get_text("blocks")
            blocks_sorted = sorted(blocks, key=lambda b: (round(b[1] / 20), b[0]))
            page_lines = [b[4].strip() for b in blocks_sorted if b[4].strip()]
            pages_text.append("\n".join(page_lines))
        page_count = len(doc)
        doc.close()
        return _clean_raw("\n\n".join(pages_text)), page_count
    except Exception as exc:
        logger.error("PDF parsing failed for %s: %s", filepath, exc)
        raise RuntimeError(f"PDF parsing error: {exc}") from exc


def _parse_docx(filepath: str) -> Tuple[str, int]:
    """
    Extract text from a DOCX file using python-docx.
    Returns (text, paragraph_count_as_proxy_for_page_count).
    """
    try:
        from docx import Document
    except ImportError as exc:
        raise ImportError("python-docx is not installed. Run: pip install python-docx") from exc

    try:
        doc = Document(filepath)
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        # Also pull text from tables
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    cell_text = cell.text.strip()
                    if cell_text:
                        paragraphs.append(cell_text)
        # Rough page estimate: ~40 paragraphs per page
        page_count = max(1, len(paragraphs) // 40)
        return _clean_raw("\n".join(paragraphs)), page_count
    except Exception as exc:
        logger.error("DOCX parsing failed for %s: %s", filepath, exc)
        raise RuntimeError(f"DOCX parsing error: {exc}") from exc


def _parse_txt(filepath: str) -> Tuple[str, int]:
    """Read a plain-text file; returns (text, 1)."""
    try:
        with open(filepath, "r", encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        return _clean_raw(text), 1
    except Exception as exc:
        logger.error("TXT parsing failed for %s: %s", filepath, exc)
        raise RuntimeError(f"TXT parsing error: {exc}") from exc


# ─────────────────────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────────────────────

def ingest_document(filepath: str) -> Dict[str, Any]:
    """
    Ingest a single document and return a result dict:

    {
        "filepath":   str,
        "filename":   str,
        "format":     "pdf" | "docx" | "txt",
        "page_count": int,
        "text":       str,          # clean raw text
        "char_count": int,
        "word_count": int,
    }

    Raises FileNotFoundError if the path does not exist.
    Raises ValueError if the file extension is unsupported.
    """
    if not os.path.isfile(filepath):
        raise FileNotFoundError(f"File not found: {filepath}")

    ext = os.path.splitext(filepath)[1].lower().lstrip(".")
    filename = os.path.basename(filepath)

    logger.info("Ingesting '%s'  (format=%s)", filename, ext)

    if ext == "pdf":
        text, page_count = _parse_pdf(filepath)
    elif ext == "docx":
        text, page_count = _parse_docx(filepath)
    elif ext == "txt":
        text, page_count = _parse_txt(filepath)
    else:
        raise ValueError(f"Unsupported file format: '.{ext}'. "
                         f"Accepted formats: pdf, docx, txt")

    word_count = len(text.split())
    char_count = len(text)

    logger.info(
        "  → pages=%d  words=%d  chars=%d",
        page_count, word_count, char_count,
    )

    return {
        "filepath":   filepath,
        "filename":   filename,
        "format":     ext,
        "page_count": page_count,
        "text":       text,
        "char_count": char_count,
        "word_count": word_count,
    }


def ingest_multiple(filepaths: list) -> list:
    """
    Ingest a list of document paths.
    Skips (with a warning) any file that raises an exception.
    Returns list of result dicts.
    """
    results = []
    for fp in filepaths:
        try:
            results.append(ingest_document(fp))
        except Exception as exc:
            logger.warning("Skipping '%s': %s", fp, exc)
    logger.info("Ingested %d / %d documents successfully.", len(results), len(filepaths))
    return results
