"""Compare retrieval settings on the DEV questions only and write reports/experiments.md.

    python src/experiments.py

Only retrieval is compared here (does the right chunk come back?). The test questions are not
touched, so the final numbers in eval_results.md stay a fair check of the chosen settings.
"""
import statistics
from dataclasses import replace

from config import EXPERIMENTS_REPORT_PATH
from evaluate import load_questions, retrieval_flags
from metrics import auc, reciprocal_rank
from pipeline import PipelineConfig, RagPipeline

BASE = PipelineConfig()

GROUPS = {
    "Terms: single words vs word pairs": [
        ("words only", replace(BASE, use_bigrams=False)),
        ("words + pairs", BASE),
    ],
    "Accents": [
        ("always keep accents", replace(BASE, accents="keep")),
        ("always remove accents", replace(BASE, accents="fold")),
        ("remove only if the question has none", BASE),
    ],
    "Chunk header (title + section added to the searched text)": [
        ("without header", replace(BASE, include_header=False)),
        ("with header", BASE),
    ],
    "Chunk size (characters)": [
        ("150", replace(BASE, max_chars=150)),
        ("250", replace(BASE, max_chars=250)),
        ("500", BASE),
        ("2000 (whole section)", replace(BASE, max_chars=2000)),
    ],
    "Retriever": [
        ("BM25", BASE),
        ("LSA vectors", replace(BASE, retriever="lsa")),
        ("BM25 + LSA, rank fusion", replace(BASE, retriever="hybrid")),
    ],
}


def score_config(config, questions):
    pipeline = RagPipeline.from_directory(config=config)
    answerable = [q for q in questions if q["answerable"]]
    fact1 = fact3 = doc3 = hard3 = 0
    ranks = []
    for q in answerable:
        flags = retrieval_flags(q, pipeline.retrieve(q["question"], 5))
        fact1 += any(d and f for d, f in flags[:1])
        fact3 += any(d and f for d, f in flags[:3])
        hard3 += q["kind"] == "hard" and any(d and f for d, f in flags[:3])
        doc3 += any(d for d, _ in flags[:3])
        ranks.append(reciprocal_rank([d for d, _ in flags]))
    coverage = {True: [], False: []}
    for q in questions:
        hits = pipeline.retrieve(q["question"])
        coverage[q["answerable"]].append(max((h.coverage for h in hits), default=0.0))
    n = len(answerable)
    n_hard = sum(q["kind"] == "hard" for q in answerable)
    return {"chunks": len(pipeline.chunks), "fact@1": fact1 / n, "fact@3": fact3 / n, "doc@3": doc3 / n,
            "hard@3": hard3 / n_hard, "mrr": statistics.mean(ranks),
            "auc": auc(coverage[True], coverage[False])}


def main():
    dev = load_questions(split="dev")
    n = sum(q["answerable"] for q in dev)
    n_hard = sum(q["kind"] == "hard" for q in dev)
    lines = ["# Retrieval experiments (dev questions only)", "",
             f"{len(dev)} dev questions, {n} answerable ({n_hard} of them hard). With so few questions one question "
             f"moves a score by {100 / n:.0f} points (on the hard subset: {100 / n_hard:.0f}), so only large "
             "differences mean something.", "",
             "- fact@k: a chunk from the right document that contains the answer is in the top k",
             "- hard fact@3: fact@3 on the hard questions only (little word overlap with the handbook)",
             "- doc@3: a chunk from the right document is in the top 3",
             "- AUC: how well the coverage score separates answerable from unanswerable questions "
             "(1.0 = perfectly, 0.5 = not at all)", ""]
    for title, options in GROUPS.items():
        lines += [f"## {title}", "", "| setting | chunks | fact@1 | fact@3 | hard fact@3 | doc@3 | MRR@5 | AUC |",
                  "|---|---|---|---|---|---|---|---|"]
        for name, config in options:
            name = name + (" (default)" if config == BASE else "")
            r = score_config(config, dev)
            lines.append(f"| {name} | {r['chunks']} | {r['fact@1']:.2f} | {r['fact@3']:.2f} | "
                         f"{r['hard@3']:.2f} | {r['doc@3']:.2f} | {r['mrr']:.2f} | {r['auc']:.2f} |")
        lines.append("")
    EXPERIMENTS_REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
