"""Paths and a few settings shared by all scripts."""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DOCS_DIR = PROJECT_ROOT / "data" / "handbook"
QUESTIONS_PATH = PROJECT_ROOT / "eval" / "questions.jsonl"
REPORTS_DIR = PROJECT_ROOT / "reports"
EVAL_REPORT_PATH = REPORTS_DIR / "eval_results.md"
EVAL_JSON_PATH = REPORTS_DIR / "eval_results.json"
EXPERIMENTS_REPORT_PATH = REPORTS_DIR / "experiments.md"
