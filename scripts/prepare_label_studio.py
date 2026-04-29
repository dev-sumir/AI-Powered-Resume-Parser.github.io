"""
scripts/prepare_label_studio.py
───────────────────────────────────────────────────────────────────────────────
Converts data/csv/Resume.csv into Label Studio NER task JSON files.

Output:
    data/label_studio/tasks_batch_<N>.json   — importable into Label Studio

Usage:
    python scripts/prepare_label_studio.py [--batch-size 200] [--max-chars 5000]

Options:
    --batch-size   Number of tasks per JSON file  (default: 200)
    --max-chars    Truncate resume text to this length (default: 5000, 0 = no limit)
    --sample N     Only export the first N resumes (0 = all)
"""

import argparse
import json
import os
import sys
from pathlib import Path

# ── Allow running from project root ─────────────────────────────────────────
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

CSV_PATH = ROOT / "data" / "csv" / "Resume.csv"
OUTPUT_DIR = ROOT / "data" / "label_studio"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def clean_text(text: str, max_chars: int) -> str:
    """Strip excess whitespace and optionally truncate."""
    text = " ".join(str(text).split())          # normalise whitespace
    if max_chars and len(text) > max_chars:
        text = text[:max_chars]
    return text


def build_tasks(csv_path: Path, max_chars: int, sample: int) -> list:
    """Read CSV and build Label Studio task list."""
    try:
        import pandas as pd
    except ImportError:
        print("ERROR: pandas is not installed. Run:  pip install pandas")
        sys.exit(1)

    print(f"Reading {csv_path} …")
    df = pd.read_csv(csv_path, encoding="utf-8", encoding_errors="replace")
    print(f"  Loaded {len(df):,} rows. Columns: {df.columns.tolist()}")

    # ── Identify the text column ─────────────────────────────────────────────
    if "Resume_str" in df.columns:
        text_col = "Resume_str"
    elif "resume_text" in df.columns:
        text_col = "resume_text"
    elif "text" in df.columns:
        text_col = "text"
    else:
        # Fall back to the first string-like column
        text_col = df.select_dtypes(include="object").columns[0]
    print(f"  Using column '{text_col}' as resume text.")

    category_col = "Category" if "Category" in df.columns else None
    id_col       = "ID"       if "ID"       in df.columns else None

    if sample:
        df = df.head(sample)
        print(f"  Sampling first {sample} rows.")

    tasks = []
    for idx, row in df.iterrows():
        raw_text = row[text_col]
        if not isinstance(raw_text, str) or not raw_text.strip():
            continue

        text = clean_text(raw_text, max_chars)

        task: dict = {
            "data": {
                "text": text,
            }
        }

        # Attach metadata as extra fields (visible in Label Studio as read-only)
        if id_col and id_col in row:
            task["data"]["resume_id"] = str(row[id_col])
        if category_col and category_col in row:
            task["data"]["category"] = str(row[category_col])

        tasks.append(task)

    print(f"  Built {len(tasks):,} tasks.")
    return tasks


def save_batches(tasks: list, output_dir: Path, batch_size: int) -> None:
    """Write tasks in batches of *batch_size* to separate JSON files."""
    total = len(tasks)
    n_batches = (total + batch_size - 1) // batch_size

    for b in range(n_batches):
        chunk = tasks[b * batch_size : (b + 1) * batch_size]
        out_file = output_dir / f"tasks_batch_{b + 1:03d}.json"
        with open(out_file, "w", encoding="utf-8") as fh:
            json.dump(chunk, fh, ensure_ascii=False, indent=2)
        print(f"  Batch {b+1}/{n_batches}: {len(chunk)} tasks -> {out_file}")

    print(f"\n✓ Done! {n_batches} file(s) written to: {output_dir}")
    print(f"  Total tasks: {total}")


def main():
    parser = argparse.ArgumentParser(description="Prepare Label Studio NER tasks from Resume CSV")
    parser.add_argument("--batch-size", type=int, default=200,
                        help="Number of tasks per output JSON file (default: 200)")
    parser.add_argument("--max-chars",  type=int, default=5000,
                        help="Truncate resume text to this many characters (0 = no limit, default: 5000)")
    parser.add_argument("--sample",     type=int, default=0,
                        help="Only export first N resumes (0 = all)")
    args = parser.parse_args()

    tasks = build_tasks(CSV_PATH, args.max_chars, args.sample)
    if not tasks:
        print("No valid tasks generated. Check your CSV.")
        sys.exit(1)

    save_batches(tasks, OUTPUT_DIR, args.batch_size)

    # ── Print the Label Studio labeling config ───────────────────────────────
    print("\n" + "="*70)
    print("  LABEL STUDIO LABELING CONFIG (copy into your project's XML box)")
    print("="*70)
    print(LABEL_CONFIG)
    print("="*70)


LABEL_CONFIG = """
<View>
  <Style>
    .lsf-main-content.lsf-requesting .paragraph { opacity: 0.4 }
  </Style>

  <!-- Show metadata (read-only) above the text -->
  <View style="padding:10px;background:#f5f5f5;border-radius:6px;margin-bottom:12px">
    <Header value="Resume ID: $resume_id  |  Category: $category"/>
  </View>

  <!-- The labeling area -->
  <Labels name="label" toName="text">
    <Label value="PERSON"         background="#F7464A"/>
    <Label value="CONTACT"        background="#FF8C00"/>
    <Label value="EDUCATION"      background="#3498DB"/>
    <Label value="EXPERIENCE"     background="#2ECC71"/>
    <Label value="SKILLS"         background="#9B59B6"/>
    <Label value="CERTIFICATIONS" background="#1ABC9C"/>
  </Labels>

  <Text name="text" value="$text" granularity="word"/>
</View>
""".strip()


if __name__ == "__main__":
    main()
