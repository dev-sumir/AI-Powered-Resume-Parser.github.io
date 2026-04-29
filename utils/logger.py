"""
utils/logger.py  –  Centralised logger for the entire system.
"""

import logging
import os
from config import LOG_FILE, RESULTS_DIR

os.makedirs(RESULTS_DIR, exist_ok=True)

_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_DATE_FMT = "%Y-%m-%d %H:%M:%S"


def get_logger(name: str) -> logging.Logger:
    """
    Return a named logger that writes to both the console and the log file.
    Calling this multiple times with the same name is safe – handlers are
    only added once.
    """
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(logging.DEBUG)

    # ── console handler ──────────────────────────────────────────────────────
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(logging.Formatter(_FORMAT, datefmt=_DATE_FMT))
    logger.addHandler(ch)

    # ── file handler ─────────────────────────────────────────────────────────
    try:
        fh = logging.FileHandler(LOG_FILE, encoding="utf-8")
        fh.setLevel(logging.DEBUG)
        fh.setFormatter(logging.Formatter(_FORMAT, datefmt=_DATE_FMT))
        logger.addHandler(fh)
    except Exception as exc:
        logger.warning("Could not open log file %s: %s", LOG_FILE, exc)

    return logger
