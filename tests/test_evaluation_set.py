"""Checks on the evaluation data itself: a wrong gold fact would silently corrupt every number."""
import json
from collections import Counter

import pytest

from config import DOCS_DIR, QUESTIONS_PATH
from evaluate import best_threshold, cross_validated_balanced_accuracy, load_questions
from metrics import fact_in_text
from pipeline import PipelineConfig

ROWS = load_questions()
DOCS = {p.stem: p.read_text(encoding="utf-8") for p in DOCS_DIR.glob("*.md")}


def test_ids_are_unique_and_fields_present():
    assert len({r["id"] for r in ROWS}) == len(ROWS)
    for r in ROWS:
        assert {"id", "split", "question", "answerable", "gold_doc", "gold_fact", "kind"} <= r.keys()
        assert r["split"] in ("dev", "test")


def test_no_question_text_appears_twice():
    questions = [r["question"].strip().lower() for r in ROWS]
    assert len(set(questions)) == len(questions)


@pytest.mark.parametrize("row", [r for r in ROWS if r["answerable"]], ids=lambda r: r["id"])
def test_gold_fact_really_is_in_the_gold_document(row):
    assert row["gold_doc"] in DOCS
    assert fact_in_text(row["gold_fact"], DOCS[row["gold_doc"]]), row["gold_fact"]


def test_unanswerable_questions_have_no_gold():
    for r in ROWS:
        if not r["answerable"]:
            assert not r["gold_doc"] and not r["gold_fact"]
            assert r["kind"] in ("near_domain", "out_of_domain")


def test_dev_and_test_are_both_balanced_enough_to_mean_something():
    counts = Counter((r["split"], r["answerable"]) for r in ROWS)
    assert counts[("test", True)] >= 15 and counts[("test", False)] >= 6
    assert counts[("dev", True)] >= 60 and counts[("dev", False)] >= 20


def test_questions_file_is_valid_jsonl():
    for line in QUESTIONS_PATH.read_text(encoding="utf-8").splitlines():
        json.loads(line)


def test_best_threshold_separates_a_clean_example():
    pairs = [(0.9, True), (0.8, True), (0.3, False), (0.2, False)]
    threshold, score = best_threshold(pairs)
    assert 0.3 < threshold <= 0.8 and score == 1.0


def test_cross_validation_is_deterministic_and_bounded():
    pairs = [(0.9, True)] * 10 + [(0.2, False)] * 10
    first = cross_validated_balanced_accuracy(pairs)
    assert first == cross_validated_balanced_accuracy(pairs)
    assert 0.9 <= first <= 1.0


def test_default_threshold_is_the_one_tuned_on_dev_only():
    """If someone changes the data or the code, the default must be re-tuned (python src/evaluate.py --tune)."""
    from evaluate import coverage_pairs
    from pipeline import RagPipeline

    pipe = RagPipeline.from_directory()
    tuned, _ = best_threshold(coverage_pairs(pipe, load_questions(split="dev")))
    assert PipelineConfig().abstain_threshold == pytest.approx(tuned, abs=0.001)
