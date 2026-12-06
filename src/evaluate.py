"""Measure the pipeline on the question set and write reports/eval_results.md.

  python src/evaluate.py          evaluate the default config, write the report, apply the quality gate
  python src/evaluate.py --tune   only print the abstain threshold that is best on the DEV questions

Rules that keep the numbers honest:
  - the abstain threshold is tuned on dev questions only
  - the headline numbers are on the test questions, which no decision was based on
  - failures are listed in the report, not hidden
"""
import argparse
import json
import random
import statistics
import sys

from config import EVAL_JSON_PATH, EVAL_REPORT_PATH, QUESTIONS_PATH
from metrics import balanced_accuracy, fact_in_text, reciprocal_rank, wilson_interval
from pipeline import RagPipeline

RETRIEVAL_KS = (1, 3, 5)


def load_questions(path=QUESTIONS_PATH, split=None):
    rows = [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]
    return [r for r in rows if split is None or r["split"] == split]


def retrieval_flags(question, hits):
    """For each retrieved chunk: (from the right document, contains the answer fact)."""
    return [(h.chunk.doc_id == question["gold_doc"], fact_in_text(question["gold_fact"], h.chunk.text))
            for h in hits]


def evaluate(pipeline, questions):
    answerable = [q for q in questions if q["answerable"]]
    unanswerable = [q for q in questions if not q["answerable"]]
    counts = {f"doc_hit@{k}": 0 for k in RETRIEVAL_KS} | {f"fact_recall@{k}": 0 for k in RETRIEVAL_KS}
    reciprocal_ranks, answered, answer_correct = [], 0, 0
    failures = []

    for q in answerable:
        hits = pipeline.retrieve(q["question"], max(RETRIEVAL_KS))
        flags = retrieval_flags(q, hits)
        for k in RETRIEVAL_KS:
            counts[f"doc_hit@{k}"] += any(doc for doc, _ in flags[:k])
            counts[f"fact_recall@{k}"] += any(doc and fact for doc, fact in flags[:k])
        reciprocal_ranks.append(reciprocal_rank([doc for doc, _ in flags]))

        response = pipeline.ask(q["question"])
        if not response.abstained:
            answered += 1
            if fact_in_text(q["gold_fact"], response.answer.text):
                answer_correct += 1
                continue
        failures.append({"id": q["id"], "question": q["question"], "problem":
                         "refused to answer" if response.abstained else "answer misses the fact",
                         "coverage": round(response.coverage, 2),
                         "top_chunk": response.sources[0].chunk.chunk_id if response.sources else None})

    refused, wrongly_answered = 0, []
    for q in unanswerable:
        response = pipeline.ask(q["question"])
        if response.abstained:
            refused += 1
        else:
            wrongly_answered.append({"id": q["id"], "question": q["question"], "kind": q["kind"],
                                     "coverage": round(response.coverage, 2)})

    n, m = len(answerable), len(unanswerable)
    result = {"questions": len(questions), "answerable": n, "unanswerable": m,
              "mrr@5": statistics.mean(reciprocal_ranks) if reciprocal_ranks else 0.0,
              "answered_rate": answered / n if n else 0.0,
              "answer_correct_rate": answer_correct / n if n else 0.0,
              "refused_rate": refused / m if m else 0.0,
              "balanced_accuracy": balanced_accuracy(answered, n, refused, m),
              "counts": {**counts, "answered": answered, "answer_correct": answer_correct, "refused": refused},
              "failures": failures, "wrongly_answered": wrongly_answered}
    for name, value in counts.items():
        result[name] = value / n if n else 0.0
    return result


def coverage_pairs(pipeline, questions):
    """[(best coverage among the retrieved chunks, is the question answerable)] for each question."""
    return [(max((h.coverage for h in pipeline.retrieve(q["question"])), default=0.0), q["answerable"])
            for q in questions]


def best_threshold(pairs):
    """Threshold with the best balanced accuracy. Ties: the middle of the best range."""
    values = sorted({c for c, _ in pairs})
    candidates = [0.0] + [(a + b) / 2 for a, b in zip(values, values[1:])] + [values[-1] + 0.01]
    n = sum(1 for _, a in pairs if a)
    m = len(pairs) - n
    results = []
    for t in candidates:
        answered = sum(1 for c, a in pairs if a and c >= t)
        refused = sum(1 for c, a in pairs if not a and c < t)
        results.append((balanced_accuracy(answered, n, refused, m), t))
    best = max(score for score, _ in results)
    tied = sorted(t for score, t in results if abs(score - best) < 1e-12)
    return round(tied[len(tied) // 2], 3), best


def cross_validated_balanced_accuracy(pairs, folds=5, repeats=20):
    """How well does the threshold CHOICE generalise? Tune on 4/5 of the questions, score on the rest.

    The accuracy at the best threshold on the same questions is optimistic; this number is not.
    """
    n = sum(1 for _, a in pairs if a)
    m = len(pairs) - n
    scores = []
    for repeat in range(repeats):
        order = list(range(len(pairs)))
        random.Random(repeat).shuffle(order)
        answered = refused = 0
        for fold in range(folds):
            held_out = set(order[fold::folds])
            threshold, _ = best_threshold([pairs[i] for i in order if i not in held_out])
            for i in held_out:
                coverage, answerable = pairs[i]
                answered += answerable and coverage >= threshold
                refused += (not answerable) and coverage < threshold
        scores.append(balanced_accuracy(answered, n, refused, m))
    return statistics.mean(scores)


def format_rate(successes, total):
    if total == 0:
        return "n/a"
    low, high = wilson_interval(successes, total)
    return f"{successes}/{total} = {successes / total * 100:.0f}% (95% CI {low * 100:.0f}-{high * 100:.0f}%)"


def metrics_table(result):
    c, n, m = result["counts"], result["answerable"], result["unanswerable"]
    rows = [
        ("Right document in top 1", format_rate(c["doc_hit@1"], n)),
        ("Right document in top 3", format_rate(c["doc_hit@3"], n)),
        ("Chunk with the answer fact in top 1", format_rate(c["fact_recall@1"], n)),
        ("Chunk with the answer fact in top 3", format_rate(c["fact_recall@3"], n)),
        ("Chunk with the answer fact in top 5", format_rate(c["fact_recall@5"], n)),
        ("MRR@5 (right document)", f"{result['mrr@5']:.3f}"),
        ("Answerable questions answered", format_rate(c["answered"], n)),
        ("Answer contains the fact", format_rate(c["answer_correct"], n)),
    ]
    if m:
        rows += [("Unanswerable questions refused", format_rate(c["refused"], m)),
                 ("Balanced accuracy (answer vs refuse)", f"{result['balanced_accuracy']:.3f}")]
    return "| Metric | Result |\n|---|---|\n" + "\n".join(f"| {a} | {b} |" for a, b in rows)


def write_report(config, test, dev, test_hard, threshold_from_dev, cv_accuracy, generator_name="extractive (no LLM)"):
    report_path = EVAL_REPORT_PATH if generator_name.startswith("extractive") else EVAL_REPORT_PATH.with_name(
        "eval_results_llm.md")
    lines = [
        "# Evaluation results", "",
        "_Generated by `python src/evaluate.py`. No setting was chosen using these test questions. "
        "How the question sets came about: `docs/evaluation_history.md`._", "",
        "## Configuration", "",
        "```", json.dumps(config.__dict__, indent=2), "```", "",
        f"Abstain threshold tuned on the dev questions: {threshold_from_dev}. Cross-validated balanced accuracy "
        f"of that tuning on dev (the honest estimate before looking at test): {cv_accuracy:.3f}", "",
        f"## Test questions ({test['questions']}: {test['answerable']} answerable, {test['unanswerable']} not)", "",
        metrics_table(test), "",
        f"Answer generator: {generator_name}. Small samples give wide intervals: one question is about "
        f"{100 / test['answerable']:.0f} points.", "",
        "### Test questions that went wrong", ""]
    if test["failures"]:
        lines += ["| id | question | problem | coverage | top chunk |", "|---|---|---|---|---|"]
        lines += [f"| {f['id']} | {f['question']} | {f['problem']} | {f['coverage']} | {f['top_chunk']} |"
                  for f in test["failures"]]
    else:
        lines.append("None.")
    lines += ["", f"### Only the {test_hard['answerable']} hard test questions "
              "(little word overlap with the handbook: synonyms, slang, brand names)", "",
              metrics_table(test_hard), ""]
    if test_hard["failures"]:
        lines += ["| id | question | problem | coverage | top chunk |", "|---|---|---|---|---|"]
        lines += [f"| {f['id']} | {f['question']} | {f['problem']} | {f['coverage']} | {f['top_chunk']} |"
                  for f in test_hard["failures"]]
    lines += ["", "### Test questions the handbook cannot answer but the system answered", ""]
    if test["wrongly_answered"]:
        lines += ["| id | question | kind | coverage |", "|---|---|---|---|"]
        lines += [f"| {w['id']} | {w['question']} | {w['kind']} | {w['coverage']} |" for w in test["wrongly_answered"]]
    else:
        lines.append("None.")
    lines += ["", f"## Dev questions ({dev['questions']}), for reference", "", metrics_table(dev), ""]
    report_path.write_text("\n".join(lines), encoding="utf-8")
    if not generator_name.startswith("extractive"):
        return
    EVAL_JSON_PATH.write_text(json.dumps({"config": config.__dict__, "test": test, "dev": dev},
                                         indent=2, ensure_ascii=False), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--tune", action="store_true", help="print the best threshold on dev and stop")
    parser.add_argument("--llm", action="store_true",
                        help="answer with Claude (needs ANTHROPIC_API_KEY); writes eval_results_llm.md")
    parser.add_argument("--min-fact-recall-3", type=float, default=0.90)
    parser.add_argument("--min-answer-correct", type=float, default=0.65)
    parser.add_argument("--min-balanced-accuracy", type=float, default=0.65)
    args = parser.parse_args()

    pipeline = RagPipeline.from_directory()
    if args.llm:
        from generation import ClaudeGenerator
        pipeline.generator = ClaudeGenerator()
    dev_questions = load_questions(split="dev")
    dev_pairs = coverage_pairs(pipeline, dev_questions)
    tuned_threshold, best_score = best_threshold(dev_pairs)
    if args.tune:
        print(f"best threshold on dev: {tuned_threshold} (balanced accuracy {best_score:.3f})")
        print(f"current default:       {pipeline.config.abstain_threshold}")
        return 0

    test_questions = load_questions(split="test")
    test = evaluate(pipeline, test_questions)
    test_hard = evaluate(pipeline, [q for q in test_questions if q["kind"] == "hard"])
    dev = evaluate(pipeline, dev_questions)
    write_report(pipeline.config, test, dev, test_hard, tuned_threshold,
                 cross_validated_balanced_accuracy(dev_pairs),
                 f"Claude ({pipeline.generator.model})" if args.llm else "extractive (no LLM)")
    print(metrics_table(test))

    problems = []
    if test["fact_recall@3"] < args.min_fact_recall_3:
        problems.append(f"fact_recall@3 {test['fact_recall@3']:.2f} < {args.min_fact_recall_3}")
    if test["answer_correct_rate"] < args.min_answer_correct:
        problems.append(f"answer_correct_rate {test['answer_correct_rate']:.2f} < {args.min_answer_correct}")
    if test["balanced_accuracy"] < args.min_balanced_accuracy:
        problems.append(f"balanced_accuracy {test['balanced_accuracy']:.2f} < {args.min_balanced_accuracy}")
    if problems:
        print("QUALITY GATE FAILED: " + "; ".join(problems))
        return 1
    print("quality gate passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
