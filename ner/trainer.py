"""
ner/trainer.py  –  Feature 3 (Training): spaCy custom NER trainer.

Training data format expected in data/annotated/*.json:
[
  {
    "text": "John Doe is a Python developer ...",
    "entities": [
      {"start": 0, "end": 8,  "label": "PERSON"},
      {"start": 18, "end": 24, "label": "SKILLS"}
    ]
  },
  ...
]

Usage:
    python -m ner.trainer
"""

import json
import os
import random
from pathlib import Path
from typing import List, Dict, Any

import spacy
from spacy.training import Example
from spacy.util import minibatch, compounding

from config import (
    ANNOTATED_DIR, MODEL_DIR, ENTITY_LABELS,
    NER_ITERATIONS, NER_DROPOUT, SPACY_BASE_MODEL
)
from utils.logger import get_logger

logger = get_logger("ner.trainer")


# ─────────────────────────────────────────────────────────────────────────────
def load_training_data(annotated_dir: str) -> List[Dict[str, Any]]:
    """
    Load all JSON annotation files from *annotated_dir*.
    Each file may contain a list of annotation dicts.
    Returns a flat list of {"text": ..., "entities": [...]} dicts.
    """
    records = []
    ann_path = Path(annotated_dir)
    json_files = list(ann_path.glob("*.json"))

    if not json_files:
        logger.warning("No annotation files found in %s", annotated_dir)
        return records

    for jf in json_files:
        try:
            with open(jf, encoding="utf-8") as fh:
                data = json.load(fh)
            if isinstance(data, list):
                records.extend(data)
            elif isinstance(data, dict):
                records.append(data)
            logger.debug("Loaded %d records from %s", len(data) if isinstance(data, list) else 1, jf.name)
        except Exception as exc:
            logger.warning("Skipping %s: %s", jf.name, exc)

    logger.info("Total training records loaded: %d", len(records))
    return records


def records_to_spacy(records: List[Dict]) -> List[tuple]:
    """
    Convert annotation records to spaCy training format:
    [(text, {"entities": [(start, end, label), ...]}), ...]
    """
    spacy_data = []
    for rec in records:
        text = rec.get("text", "")
        ents = rec.get("entities", [])
        entity_tuples = [
            (e["start"], e["end"], e["label"])
            for e in ents
            if e.get("label") in ENTITY_LABELS
        ]
        if text and entity_tuples:
            spacy_data.append((text, {"entities": entity_tuples}))
    return spacy_data


def train_ner(training_data: List[tuple], output_dir: str) -> None:
    """
    Train a blank spaCy NER model on *training_data* for NER_ITERATIONS epochs.
    Prints loss per epoch for inclusion in paper training curves.
    Saves the trained model to *output_dir*.
    """
    if not training_data:
        raise ValueError("training_data is empty – cannot train NER model.")

    # ── Build / load base model ──────────────────────────────────────────────
    try:
        nlp = spacy.load(SPACY_BASE_MODEL, disable=["tagger", "parser", "lemmatizer"])
        logger.info("Loaded base model: %s", SPACY_BASE_MODEL)
    except OSError:
        logger.warning("Base model '%s' not found – using blank 'en' model.", SPACY_BASE_MODEL)
        nlp = spacy.blank("en")

    # ── Ensure NER pipe exists ───────────────────────────────────────────────
    if "ner" not in nlp.pipe_names:
        ner = nlp.add_pipe("ner", last=True)
    else:
        ner = nlp.get_pipe("ner")

    for label in ENTITY_LABELS:
        ner.add_label(label)

    # ── Convert to Example objects ───────────────────────────────────────────
    examples = []
    for text, annots in training_data:
        try:
            doc = nlp.make_doc(text)
            example = Example.from_dict(doc, annots)
            examples.append(example)
        except Exception as exc:
            logger.warning("Skipping bad example: %s", exc)

    if not examples:
        raise ValueError("All training examples were invalid.")

    # ── Training loop ────────────────────────────────────────────────────────
    other_pipes = [p for p in nlp.pipe_names if p != "ner"]
    losses_log = []

    print(f"\n{'='*60}")
    print(f"  spaCy NER Training  –  {len(examples)} examples, {NER_ITERATIONS} iterations")
    print(f"  Dropout: {NER_DROPOUT}   Output: {output_dir}")
    print(f"{'='*60}")
    print(f"{'Epoch':>6}  {'NER Loss':>12}")
    print(f"{'-'*6}  {'-'*12}")

    with nlp.disable_pipes(*other_pipes):
        optimizer = nlp.begin_training()
        for epoch in range(1, NER_ITERATIONS + 1):
            random.shuffle(examples)
            losses: Dict[str, float] = {}
            batches = minibatch(examples, size=compounding(4.0, 32.0, 1.001))
            for batch in batches:
                nlp.update(batch, drop=NER_DROPOUT, losses=losses, sgd=optimizer)
            ner_loss = losses.get("ner", 0.0)
            losses_log.append(ner_loss)
            print(f"{epoch:>6}  {ner_loss:>12.4f}")
            logger.debug("Epoch %d  NER loss=%.4f", epoch, ner_loss)

    print(f"{'='*60}\n")

    # ── Save model ───────────────────────────────────────────────────────────
    os.makedirs(output_dir, exist_ok=True)
    nlp.to_disk(output_dir)
    logger.info("Trained NER model saved to: %s", output_dir)

    # ── Save loss log for plotting ───────────────────────────────────────────
    loss_file = os.path.join(output_dir, "training_losses.json")
    with open(loss_file, "w") as fh:
        json.dump({"epoch_losses": losses_log}, fh, indent=2)
    logger.info("Training losses saved to: %s", loss_file)


# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    logger.info("Starting NER training pipeline …")
    records = load_training_data(ANNOTATED_DIR)
    spacy_data = records_to_spacy(records)

    if not spacy_data:
        logger.warning(
            "No usable training data found in %s.\n"
            "Please add annotated JSON files before training.\n"
            "See data/annotated/sample_annotation.json for the expected format.",
            ANNOTATED_DIR,
        )
    else:
        train_ner(spacy_data, MODEL_DIR)
