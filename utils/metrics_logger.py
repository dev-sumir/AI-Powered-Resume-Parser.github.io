"""
utils/metrics_logger.py  –  Feature 7: Results Logging to metrics.xlsx

Auto-appends evaluation rows to results/metrics.xlsx.
Two sheets: "NER_Results" and "Ranking_Results".
"""

import os
from datetime import datetime
from typing import Dict, Any, Optional

import pandas as pd
from openpyxl import load_workbook

from config import METRICS_FILE, RESULTS_DIR
from utils.logger import get_logger

logger = get_logger("metrics_logger")

os.makedirs(RESULTS_DIR, exist_ok=True)

# ─── Column definitions ───────────────────────────────────────────────────────
NER_COLUMNS = [
    "timestamp", "model_version", "entity_type",
    "precision", "recall", "f1",
    "support",
]

RANKING_COLUMNS = [
    "timestamp", "model_version", "jd_name", "method",
    "ndcg5", "ndcg10", "precision5", "precision10",
]


def _ensure_workbook():
    """Create the workbook with correct sheets if it does not exist."""
    if not os.path.isfile(METRICS_FILE):
        with pd.ExcelWriter(METRICS_FILE, engine="openpyxl") as writer:
            pd.DataFrame(columns=NER_COLUMNS).to_excel(writer, sheet_name="NER_Results", index=False)
            pd.DataFrame(columns=RANKING_COLUMNS).to_excel(writer, sheet_name="Ranking_Results", index=False)
        logger.info("Created metrics workbook: %s", METRICS_FILE)


def append_ner_results(rows: list, model_version: str = "v1.0") -> None:
    """
    Append NER evaluation rows to the "NER_Results" sheet.

    Parameters
    ----------
    rows : list of dict   Keys: entity_type, precision, recall, f1, support
    model_version : str
    """
    try:
        _ensure_workbook()
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        new_rows = []
        for row in rows:
            new_rows.append({
                "timestamp":     ts,
                "model_version": model_version,
                "entity_type":   row.get("entity_type", ""),
                "precision":     round(row.get("precision", 0.0), 4),
                "recall":        round(row.get("recall", 0.0), 4),
                "f1":            round(row.get("f1", 0.0), 4),
                "support":       row.get("support", 0),
            })

        _append_to_sheet(new_rows, "NER_Results", NER_COLUMNS)
        logger.info("Logged %d NER result rows to %s", len(new_rows), METRICS_FILE)

    except Exception as exc:
        logger.error("append_ner_results failed: %s", exc)
        raise


def append_ranking_results(rows: list, model_version: str = "v1.0") -> None:
    """
    Append ranking evaluation rows to the "Ranking_Results" sheet.

    Parameters
    ----------
    rows : list of dict   Keys: jd_name, method, ndcg5, ndcg10, precision5, precision10
    model_version : str
    """
    try:
        _ensure_workbook()
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        new_rows = []
        for row in rows:
            new_rows.append({
                "timestamp":     ts,
                "model_version": model_version,
                "jd_name":       row.get("jd_name", ""),
                "method":        row.get("method", "hybrid"),
                "ndcg5":         round(row.get("ndcg5", 0.0), 4),
                "ndcg10":        round(row.get("ndcg10", 0.0), 4),
                "precision5":    round(row.get("precision5", 0.0), 4),
                "precision10":   round(row.get("precision10", 0.0), 4),
            })

        _append_to_sheet(new_rows, "Ranking_Results", RANKING_COLUMNS)
        logger.info("Logged %d ranking result rows to %s", len(new_rows), METRICS_FILE)

    except Exception as exc:
        logger.error("append_ranking_results failed: %s", exc)
        raise


def _append_to_sheet(new_rows: list, sheet_name: str, columns: list) -> None:
    """Load existing sheet, append new rows, save back."""
    wb = load_workbook(METRICS_FILE)

    if sheet_name in wb.sheetnames:
        existing_df = pd.read_excel(METRICS_FILE, sheet_name=sheet_name)
    else:
        existing_df = pd.DataFrame(columns=columns)

    new_df  = pd.DataFrame(new_rows, columns=columns)
    combined = pd.concat([existing_df, new_df], ignore_index=True)

    # Remove and re-add sheet to avoid duplicates
    if sheet_name in wb.sheetnames:
        del wb[sheet_name]
    wb.save(METRICS_FILE)

    with pd.ExcelWriter(METRICS_FILE, engine="openpyxl", mode="a") as writer:
        combined.to_excel(writer, sheet_name=sheet_name, index=False)
