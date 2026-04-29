"""
evaluator/ner_eval.py  –  Feature 5a: NER Evaluation

Loads annotated ground-truth JSON files from data/annotated/,
runs NER model inference, computes per-entity Precision / Recall / F1
using token-level matching (seqeval-style), and saves to metrics.xlsx.
"""

import json
import os
from pathlib import Path
from typing import Dict, List, Tuple, Any

from config import ANNOTATED_DIR, ENTITY_LABELS
from ner.ner_model import get_ner_model
from utils.metrics_logger import append_ner_results
from utils.logger import get_logger

logger = get_logger("evaluator.ner")


# ─────────────────────────────────────────────────────────────────────────────
# Data loading
# ─────────────────────────────────────────────────────────────────────────────

def load_ground_truth(annotated_dir: str) -> List[Dict]:
    """
    Load all JSON annotation files.
    Expected format (each file):
    [
      {
        "text": "...",
        "entities": [{"start": int, "end": int, "label": str, "text": str}, ...]
      }
    ]
    Returns flat list of record dicts.
    """
    records = []
    for jf in Path(annotated_dir).glob("*.json"):
        try:
            with open(jf, encoding="utf-8") as fh:
                data = json.load(fh)
            if isinstance(data, list):
                records.extend(data)
            else:
                records.append(data)
        except Exception as exc:
            logger.warning("Skipping %s: %s", jf.name, exc)
    logger.info("Loaded %d ground-truth records from %s", len(records), annotated_dir)
    return records


# ─────────────────────────────────────────────────────────────────────────────
# Span-level matching helpers
# ─────────────────────────────────────────────────────────────────────────────

def _extract_span_set(entities: List[Dict]) -> set:
    """Convert a list of entity dicts → set of (start, end, label) tuples."""
    return {(e["start"], e["end"], e["label"]) for e in entities
            if e.get("label") in ENTITY_LABELS}


def _compute_prf(tp: int, fp: int, fn: int) -> Tuple[float, float, float]:
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall    = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1        = (2 * precision * recall / (precision + recall)
                 if (precision + recall) > 0 else 0.0)
    return precision, recall, f1


# ─────────────────────────────────────────────────────────────────────────────
# Main evaluation function
# ─────────────────────────────────────────────────────────────────────────────

def evaluate_ner(
    annotated_dir: str = ANNOTATED_DIR,
    model_version: str = "v1.0",
    save_results: bool = True,
) -> Dict[str, Any]:
    """
    Run full NER evaluation.

    Returns
    -------
    dict  {entity_label: {"precision": ..., "recall": ..., "f1": ..., "support": int},
           "weighted_avg": {...}}
    """
    records = load_ground_truth(annotated_dir)
    if not records:
        logger.warning(
            "No ground-truth records found in %s.\n"
            "Add annotated JSON files to run NER evaluation.",
            annotated_dir,
        )
        return {}

    ner_model = get_ner_model()

    # Counters per label
    counters: Dict[str, Dict[str, int]] = {
        label: {"tp": 0, "fp": 0, "fn": 0, "support": 0}
        for label in ENTITY_LABELS
    }

    for rec in records:
        text    = rec.get("text", "")
        gt_ents = rec.get("entities", [])
        if not text:
            continue

        # Ground truth spans
        gt_spans = _extract_span_set(gt_ents)

        # Predicted spans
        profile    = ner_model.extract(text)
        raw_ents   = profile.get("raw_entities", [])

        # Rebuild predicted spans via spaCy doc
        import spacy
        nlp = ner_model._load()
        doc = nlp(text[:100_000])
        pred_spans = {(ent.start_char, ent.end_char, ent.label_) for ent in doc.ents
                      if ent.label_ in ENTITY_LABELS}

        for label in ENTITY_LABELS:
            gt_label   = {s for s in gt_spans   if s[2] == label}
            pred_label = {s for s in pred_spans if s[2] == label}

            tp = len(gt_label & pred_label)
            fp = len(pred_label - gt_label)
            fn = len(gt_label - pred_label)

            counters[label]["tp"]      += tp
            counters[label]["fp"]      += fp
            counters[label]["fn"]      += fn
            counters[label]["support"] += len(gt_label)

    # Compute per-label metrics
    results: Dict[str, Any] = {}
    log_rows = []

    total_tp = total_fp = total_fn = total_support = 0

    print(f"\n{'='*72}")
    print(f"  NER Evaluation Results")
    print(f"{'='*72}")
    print(f"{'Entity':<20} {'Precision':>10} {'Recall':>10} {'F1':>10} {'Support':>10}")
    print(f"{'-'*20} {'-'*10} {'-'*10} {'-'*10} {'-'*10}")

    for label in ENTITY_LABELS:
        c  = counters[label]
        p, r, f = _compute_prf(c["tp"], c["fp"], c["fn"])
        support = c["support"]

        results[label] = {"precision": round(p, 4), "recall": round(r, 4),
                          "f1": round(f, 4), "support": support}
        log_rows.append({"entity_type": label, "precision": p, "recall": r,
                         "f1": f, "support": support})

        total_tp      += c["tp"]
        total_fp      += c["fp"]
        total_fn      += c["fn"]
        total_support += support

        print(f"{label:<20} {p:>10.4f} {r:>10.4f} {f:>10.4f} {support:>10}")

    # Weighted average
    wp, wr, wf = _compute_prf(total_tp, total_fp, total_fn)
    results["weighted_avg"] = {"precision": round(wp, 4), "recall": round(wr, 4),
                                "f1": round(wf, 4), "support": total_support}
    log_rows.append({"entity_type": "weighted_avg", "precision": wp, "recall": wr,
                     "f1": wf, "support": total_support})

    print(f"{'-'*20} {'-'*10} {'-'*10} {'-'*10} {'-'*10}")
    print(f"{'weighted_avg':<20} {wp:>10.4f} {wr:>10.4f} {wf:>10.4f} {total_support:>10}")
    print(f"{'='*72}\n")

    if save_results:
        append_ner_results(log_rows, model_version=model_version)

    return results
