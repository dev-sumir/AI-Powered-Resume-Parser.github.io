"""
run_evaluation.py  –  Master evaluation runner

Runs NER + Ranking evaluations and prints a clean summary table
suitable for screenshot in the research paper.

Usage:
    python run_evaluation.py [--ner] [--ranking] [--version v1.0]
"""

import argparse
import sys
from datetime import datetime

from evaluator.ner_eval     import evaluate_ner
from evaluator.ranking_eval import evaluate_ranking
from config import METRICS_FILE
from utils.logger import get_logger

logger = get_logger("run_evaluation")


def print_banner():
    print("\n" + "╔" + "═" * 68 + "╗")
    print("║" + "  AI Resume Parsing & Candidate Ranking System – Evaluation".center(68) + "║")
    print("║" + f"  Run timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}".center(68) + "║")
    print("╚" + "═" * 68 + "╝")


def print_ner_summary(ner_results: dict):
    if not ner_results:
        print("\n[NER] No results to display.")
        return

    print("\n┌─ NER Evaluation Summary " + "─" * 45 + "┐")
    print(f"│ {'Entity Type':<20} {'Precision':>10} {'Recall':>10} {'F1':>10} {'Support':>8} │")
    print("│" + "─" * 66 + "│")
    for label, m in ner_results.items():
        print(
            f"│ {label:<20} {m['precision']:>10.4f} {m['recall']:>10.4f} "
            f"{m['f1']:>10.4f} {m.get('support', '-'):>8} │"
        )
    print("└" + "─" * 66 + "┘")


def print_ranking_summary(ranking_results: list):
    if not ranking_results:
        print("\n[Ranking] No results to display.")
        return

    print("\n┌─ Ranking Evaluation Summary " + "─" * 55 + "┐")
    print(f"│ {'JD':<25} {'Method':<10} {'NDCG@5':>8} {'NDCG@10':>9} {'P@5':>7} {'P@10':>7} │")
    print("│" + "─" * 72 + "│")
    for r in ranking_results:
        print(
            f"│ {r['jd_name'][:25]:<25} {r['method']:<10} "
            f"{r['ndcg5']:>8.4f} {r['ndcg10']:>9.4f} "
            f"{r['precision5']:>7.4f} {r['precision10']:>7.4f} │"
        )
    print("└" + "─" * 72 + "┘")


def main():
    parser = argparse.ArgumentParser(
        description="Run NER and/or Ranking evaluation for the resume AI system."
    )
    parser.add_argument("--ner",     action="store_true", help="Run NER evaluation")
    parser.add_argument("--ranking", action="store_true", help="Run Ranking evaluation")
    parser.add_argument("--all",     action="store_true", help="Run all evaluations (default)")
    parser.add_argument("--version", default="v1.0",      help="Model version tag (default: v1.0)")
    args = parser.parse_args()

    run_ner     = args.ner     or args.all or not (args.ner or args.ranking)
    run_ranking = args.ranking or args.all or not (args.ner or args.ranking)

    print_banner()

    ner_results     = {}
    ranking_results = []

    # ── NER Evaluation ────────────────────────────────────────────────────────
    if run_ner:
        logger.info("Starting NER evaluation …")
        try:
            ner_results = evaluate_ner(model_version=args.version)
        except Exception as exc:
            logger.error("NER evaluation failed: %s", exc)

    # ── Ranking Evaluation ────────────────────────────────────────────────────
    if run_ranking:
        logger.info("Starting Ranking evaluation …")
        try:
            ranking_results = evaluate_ranking(model_version=args.version)
        except Exception as exc:
            logger.error("Ranking evaluation failed: %s", exc)

    # ── Final summary (screenshot-ready) ─────────────────────────────────────
    print_ner_summary(ner_results)
    print_ranking_summary(ranking_results)

    print(f"\n  ✓  Results saved to: {METRICS_FILE}")
    print("  ✓  Evaluation complete.\n")


if __name__ == "__main__":
    main()