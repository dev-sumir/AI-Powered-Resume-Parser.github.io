"""
scripts/export_label_studio.py
───────────────────────────────────────────────────────────────────────────────
Converts a Label Studio NER export (JSON format) into the training annotation
format expected by ner/trainer.py  →  data/annotated/*.json

Label Studio export format expected:
  [ { "data": { "text": "...", "resume_id": "..." },
      "annotations": [
        { "result": [
            { "value": { "start": 0, "end": 8, "text": "John Doe", "labels": ["PERSON"] } }
          ]
        }
      ]
  }, ... ]

Output format (data/annotated/from_label_studio.json):
  [ { "text": "...", "entities": [{"start":0,"end":8,"label":"PERSON"}, ...] }, ... ]

Usage:
    python scripts/export_label_studio.py --input path/to/ls_export.json
    python scripts/export_label_studio.py --input path/to/ls_export.json --output data/annotated/my_batch.json
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = ROOT / "data" / "annotated" / "from_label_studio.json"


def convert(ls_export_path: Path, output_path: Path) -> None:
    with open(ls_export_path, "r", encoding="utf-8") as fh:
        ls_data = json.load(fh)

    print(f"Loaded {len(ls_data):,} Label Studio tasks from {ls_export_path}")

    records = []
    skipped = 0

    for task in ls_data:
        text = task.get("data", {}).get("text", "")
        if not text:
            skipped += 1
            continue

        annotations = task.get("annotations", [])
        if not annotations:
            skipped += 1
            continue

        # Use the first accepted/completed annotation
        ann = annotations[0]
        results = ann.get("result", [])

        entities = []
        for r in results:
            if r.get("type") != "labels":
                continue
            val = r.get("value", {})
            start  = val.get("start")
            end    = val.get("end")
            labels = val.get("labels", [])
            if start is None or end is None or not labels:
                continue
            entities.append({
                "start": start,
                "end":   end,
                "label": labels[0],   # take the first label if multiple
            })

        if entities:
            records.append({"text": text, "entities": entities})
        else:
            skipped += 1

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as fh:
        json.dump(records, fh, ensure_ascii=False, indent=2)

    print(f"\n✓ Converted {len(records):,} annotated tasks  ({skipped} skipped / no annotations)")
    print(f"  Output: {output_path}")
    print(f"\nYou can now train the NER model:")
    print(f"  python -m ner.trainer")


def main():
    parser = argparse.ArgumentParser(description="Convert Label Studio export → NER training JSON")
    parser.add_argument("--input",  required=True,
                        help="Path to the Label Studio JSON export file")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT),
                        help=f"Output file path (default: {DEFAULT_OUTPUT})")
    args = parser.parse_args()

    input_path  = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        print(f"ERROR: Input file not found: {input_path}")
        sys.exit(1)

    convert(input_path, output_path)


if __name__ == "__main__":
    main()
