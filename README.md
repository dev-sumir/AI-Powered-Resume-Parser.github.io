# ResumeAI – AI-Powered Resume Parsing & Candidate Ranking System

> Research system for NLP-based resume analysis, entity extraction, and intelligent candidate ranking.
> Produces Precision / Recall / F1 / NDCG metrics for academic research papers.

---

## Table of Contents

1. [System Overview](#system-overview)
2. [Project Structure](#project-structure)
3. [Prerequisites](#prerequisites)
4. [Installation](#installation)
5. [Quick Start](#quick-start)
6. [Feature Guide](#feature-guide)
7. [Training the NER Model](#training-the-ner-model)
8. [Running Evaluations](#running-evaluations)
9. [Dataset Instructions](#dataset-instructions)
10. [Configuration](#configuration)
11. [API Reference](#api-reference)
12. [Troubleshooting](#troubleshooting)

---

## System Overview

```
Resume (PDF/DOCX/TXT)
        │
        ▼
  [Feature 1] Document Ingestion  (PyMuPDF / python-docx)
        │
        ▼
  [Feature 2] NLP Preprocessing   (NLTK: tokenise → stopwords → lemmatise → POS)
        │
        ▼
  [Feature 3] Named Entity Recog. (spaCy custom NER → PERSON, SKILLS, EDUCATION …)
        │
        ├─────────────────────┐
        ▼                     ▼
[Feature 4a]           [Feature 4b]
TF-IDF Cosine      Weighted Relevance
Similarity         Score (skills/exp/edu)
        │                     │
        └──────────┬──────────┘
                   ▼
           [Feature 4c]
        Hybrid Final Score
        (0.5×cosine + 0.5×weighted)
                   │
                   ▼
        Ranked Candidate List

[Feature 5] Evaluation → NER P/R/F1, NDCG@5/10, Precision@5/10
[Feature 6] Flask Web Interface
[Feature 7] Auto-log to results/metrics.xlsx
```

---

## Project Structure

```
system/
├── app.py                    # Flask REST API (CORS-enabled, no templates)
├── config.py                 # Central configuration
├── ingestion.py              # Feature 1: document parsing
├── preprocessing.py          # Feature 2: NLP pipeline
├── run_evaluation.py         # Master evaluation runner
├── requirements.txt
│
├── frontend/                 # ◀ React + Vite Node.js frontend
│   ├── package.json
│   ├── vite.config.js        # Proxies /analyze & /rank → Flask :5000
│   ├── index.html
│   └── src/
│       ├── main.jsx
│       ├── App.jsx
│       ├── index.css
│       └── components/
│           ├── Header.jsx / .module.css
│           ├── Hero.jsx   / .module.css
│           ├── AnalyzeSection.jsx   (single resume analysis)
│           ├── RankSection.jsx      (multi-resume ranking)
│           ├── MetricsSection.jsx   (evaluation commands)
│           ├── ScoreRing.jsx        (animated SVG score ring)
│           ├── ScoreBars.jsx        (animated score bars)
│           ├── ProfileGrid.jsx      (NER entity cards)
│           ├── RankTable.jsx        (ranking results table)
│           └── Footer.jsx
│
├── ner/
│   ├── trainer.py            # Feature 3: train custom NER
│   └── ner_model.py          # Feature 3: run NER inference
│
├── ranking/
│   ├── similarity.py         # Feature 4a: TF-IDF cosine
│   ├── scoring.py            # Feature 4b: weighted scores
│   └── ranker.py             # Feature 4c: hybrid ranker
│
├── evaluator/
│   ├── ner_eval.py           # Feature 5a: NER evaluation
│   └── ranking_eval.py       # Feature 5b: ranking evaluation
│
├── utils/
│   ├── logger.py             # Centralised logger
│   └── metrics_logger.py     # Feature 7: Excel results logging
│
├── data/
│   ├── annotated/            # NER ground-truth JSON files
│   ├── job_descriptions/     # JD .txt files + metadata JSON
│   └── resumes/              # Test resume files
│
├── resume_ner/               # Trained spaCy NER model (auto-created)
├── results/                  # metrics.xlsx + system.log
└── uploads/                  # Temp upload directory (auto-created)
```


---

## Prerequisites

- Python 3.10+
- pip
- (Optional) CUDA GPU for transformer-based spaCy model

---

## Installation

### Step 1 – Clone / open the project

```powershell
cd "c:\Users\Sumir\Desktop\research paper\system"
```

### Step 2 – Create a virtual environment

```powershell
python -m venv venv
.\venv\Scripts\activate
```

### Step 3 – Install Python dependencies

```powershell
pip install -r requirements.txt
```

### Step 4 – Download spaCy models

```powershell
# Small model (fast, works offline)
python -m spacy download en_core_web_sm

# Transformer model (best accuracy, requires ~500 MB download)
python -m spacy download en_core_web_trf
```

### Step 5 – Download NLTK data (auto-downloaded on first run, or manually)

```powershell
python -c "import nltk; nltk.download('all', quiet=True)"
```

---

## Quick Start

### Terminal 1 – Start Flask API (backend)

```powershell
# Step 1 – activate the virtualenv
.\venv\Scripts\activate

# Step 2 – run Flask  (use ; not && in PowerShell 5.x)
python app.py
# Flask API runs on http://localhost:5000
```

### Terminal 2 – Start React frontend

```powershell
cd frontend
npm run dev
# Vite dev server runs on http://localhost:5173
```

Open **http://localhost:5173** in your browser.

> The Vite proxy in `vite.config.js` forwards `/analyze`, `/rank`, and `/health` to Flask automatically, so no CORS issues during development.

### Production build (optional)

```powershell
cd frontend
npm run build
# Output in frontend/dist/ — serve with any static host
```

### Run the evaluation suite

```powershell
# Full evaluation (NER + Ranking)
python run_evaluation.py --all

# NER only
python run_evaluation.py --ner

# Ranking only
python run_evaluation.py --ranking

# With custom model version tag
python run_evaluation.py --all --version v2.0
```

---

## Feature Guide

### Feature 1 – Document Ingestion

```python
from ingestion import ingest_document, ingest_multiple

doc = ingest_document("path/to/resume.pdf")
# Returns: {filename, format, page_count, text, char_count, word_count}

docs = ingest_multiple(["resume1.pdf", "resume2.docx"])
```

### Feature 2 – Preprocessing

```python
from preprocessing import preprocess

result = preprocess(doc["text"])
# Returns: {cleaned_text, tokens, pos_tags, token_count}
```

### Feature 3 – NER Extraction

```python
from ner.ner_model import extract_entities

profile = extract_entities(text)
# Returns: {name, contact, education, experience, skills, certifications, raw_entities}
```

### Feature 4 – Ranking

```python
from ranking.ranker import rank_candidates

candidates = [
    {"filename": "john.pdf", "text": cleaned_text, "profile": ner_profile},
    ...
]
job_description = {
    "text":              "We need a Python developer…",
    "required_skills":   ["Python", "SQL", "Docker"],
    "required_years":    3,
    "required_education":"bachelors",
}

ranked = rank_candidates(candidates, job_description)
# Returns: sorted list with rank, final_score, cosine_score, skills_score, …
```

---

## Training the NER Model

### Step 1 – Prepare annotations

Use [doccano](https://github.com/doccano/doccano) or [Label Studio](https://labelstud.io/) to annotate resumes.

Install doccano:
```powershell
pip install doccano
doccano init
doccano runserver
```

Export annotations as **JSONL** then convert to the expected JSON format:

```json
[
  {
    "text": "John Doe is a Python developer at Google...",
    "entities": [
      {"start": 0,  "end": 8,  "label": "PERSON"},
      {"start": 17, "end": 23, "label": "SKILLS"},
      {"start": 34, "end": 40, "label": "EXPERIENCE"}
    ]
  }
]
```

Save files as `data/annotated/*.json`.

### Step 2 – Train the model

```powershell
python -m ner.trainer
```

Training output (per epoch) is printed to the console and saved to `resume_ner/training_losses.json`.

### Step 3 – Verify the trained model

```powershell
python -c "from ner.ner_model import extract_entities; print(extract_entities('John Doe, Python developer at Google'))"
```

---

## Running Evaluations

### NER Evaluation

- Ground truth: `data/annotated/*.json`
- Computed metrics: **Precision, Recall, F1** per entity type + weighted average
- Results saved to: `results/metrics.xlsx` → sheet `NER_Results`

### Ranking Evaluation

- Job descriptions: `data/job_descriptions/*.txt`
- Resumes: `data/resumes/`
- Relevance labels: `data/job_descriptions/relevance_labels.json` (0-3 scale)
- Computed metrics: **NDCG@5, NDCG@10, Precision@5, Precision@10**
- Methods compared: cosine-only, weighted-only, hybrid
- Results saved to: `results/metrics.xlsx` → sheet `Ranking_Results`

---

## Dataset Instructions

### Kaggle Resume Dataset (962 resumes)

1. Go to: https://www.kaggle.com/datasets/gauravduttakiit/resume-dataset
2. Download and extract to `data/resumes/`
3. The CSV contains `Resume_str` and `Category` columns
4. Run the conversion helper:

```python
import pandas as pd, os
df = pd.read_csv("data/resumes/Resume.csv")
for idx, row in df.iterrows():
    fname = f"data/resumes/kaggle_{idx:04d}.txt"
    with open(fname, "w", encoding="utf-8") as f:
        f.write(row["Resume_str"])
```

### Annotation Target (for research paper)

| Task               | Target   | Tool          |
|--------------------|----------|---------------|
| NER training data  | 150 docs | doccano       |
| Ranking evaluation | 5 JDs × 30 resumes = 150 ratings | manual (0-3 scale) |

---

## Configuration

Edit `config.py` to change:

| Setting            | Default   | Description                        |
|--------------------|-----------|------------------------------------|
| `WEIGHT_SKILLS`    | 0.45      | Skills component weight            |
| `WEIGHT_EXPERIENCE`| 0.35      | Experience component weight        |
| `WEIGHT_EDUCATION` | 0.20      | Education component weight         |
| `COSINE_WEIGHT`    | 0.50      | Cosine similarity weight in final  |
| `NER_ITERATIONS`   | 30        | spaCy NER training epochs          |
| `NER_DROPOUT`      | 0.2       | Dropout during NER training        |
| `FLASK_PORT`       | 5000      | Web server port                    |
| `TFIDF_MAX_FEATURES`| 5000     | TF-IDF vocabulary size             |

---

## API Reference

### `POST /analyze`

Analyse a single resume against a job description.

**Form fields:**
| Field              | Type   | Required | Description                       |
|--------------------|--------|----------|-----------------------------------|
| `resume`           | file   | ✅       | PDF, DOCX, or TXT                 |
| `jd_text`          | string | ✅       | Job description text              |
| `required_skills`  | string | ❌       | Comma-separated skill list        |
| `required_years`   | float  | ❌       | Minimum years of experience       |
| `required_education`| string| ❌      | `bachelors` / `masters` / `phd`   |

**Response:**
```json
{
  "profile":  {"name": "...", "skills": [...], ...},
  "scores":   {"final_score": 0.74, "cosine_score": 0.68, ...},
  "metadata": {"filename": "...", "page_count": 2}
}
```

### `POST /rank`

Rank multiple resumes against one job description.

**Form fields:**  Same as `/analyze` but with `resumes[]` (multiple files).

**Response:**
```json
{
  "ranked_candidates": [
    {"rank": 1, "name": "...", "final_score": 0.82, ...},
    ...
  ],
  "total": 5
}
```

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `ModuleNotFoundError: spacy` | Run `pip install spacy` |
| `OSError: [E050] Can't find model 'en_core_web_sm'` | Run `python -m spacy download en_core_web_sm` |
| `LookupError: NLTK resource not found` | Run `python -c "import nltk; nltk.download('all')"` |
| `No module named fitz` | Run `pip install pymupdf` |
| NER model not trained yet | System uses fallback heuristics automatically |
| Flask port 5000 in use | Change `FLASK_PORT` in `config.py` |
| `results/metrics.xlsx` not created | Run `python run_evaluation.py` at least once |

---

## Citation

If you use this system in a research paper, please cite:

```
@misc{resumeai2024,
  title  = {AI-Powered Resume Parsing and Candidate Ranking System},
  year   = {2024},
  note   = {Research system using spaCy NER, TF-IDF cosine similarity,
            and weighted relevance scoring for automated candidate ranking}
}
```
