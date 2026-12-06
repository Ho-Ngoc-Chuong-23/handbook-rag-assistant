# Handbook RAG assistant

A question-answering service over a company handbook, written in Vietnamese. You ask a question, it finds the
relevant passages, answers from them with numbered citations, and says "I could not find this" when the handbook
does not cover the question. It runs fully offline by default and can optionally call Claude for the final answer.

The point of the project is less the pipeline (a 50-chunk corpus is easy) and more **measuring it honestly**:
separate dev and test questions, confidence intervals, a quality gate in CI, and a written record of what went
wrong along the way. The weak spot is knowing when *not* to answer. The numbers below show it.

> **Data is fictional.** The ten handbook files in `data/handbook/` describe an invented company ("Công ty Sông
> Hương"). All questions in `eval/questions.jsonl` were written by me for this project. Results on a real handbook
> would differ, and this corpus is far smaller than a real one.

## What it does

```
markdown files ──> chunks ──> BM25 index ──> top 4 chunks ──> enough overlap with the question?
 (data/handbook)   (≤500 chars,  (words +     + coverage score      │ no  -> "not found" (abstain)
                    sentence-    word pairs,                        │ yes -> generator -> answer with [1] [2] citations
                    aware)       accent-aware)
```

- **Chunking** keeps sentences whole, never crosses a section, repeats one sentence between neighbouring chunks,
  and indexes the document title and section name together with the text.
- **Retrieval** is BM25 written from scratch (`src/retrievers.py`). A TF-IDF + SVD ("LSA") vector retriever and a
  hybrid (rank fusion) are included and compared; at this size they are equal to BM25, so BM25 is the default.
- **Accents.** Vietnamese is often typed without accents. Removing accents everywhere merges different words
  ("năm" = year, "nam" = male), so there are two indexes and the question picks one: accents typed → exact index,
  none typed → accent-free index.
- **Abstaining.** "Coverage" is the share of the question's words (weighted by rarity) found in the best retrieved
  chunk. Below a threshold (0.527, tuned on the dev questions only) the system refuses instead of answering.
- **Generation.** Default: an extractive generator that picks the best sentences from the retrieved chunks.
  Optional: Claude via the `anthropic` package, with a prompt that requires citations, treats the passages as data
  rather than instructions, and falls back to "not found" if the reply has no valid citation.
- **API.** FastAPI with `/health` and `/ask`, input validation, and logs that never contain the question text.

## Quick start

Python 3.13 (the version everything here was run with; others untested).

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python src/ask.py "Nhân viên chính thức được nghỉ phép năm bao nhiêu ngày?" --sources
make check                           # ruff + tests + quality gate (or run the three commands by hand)
uvicorn api:app --app-dir src        # then open http://127.0.0.1:8000/docs
```

Example (real output of the command above):

```
Nhân viên chính thức được hưởng 12 ngày phép năm mỗi năm, tính theo năm dương lịch. [1] Mỗi tháng thử việc được tích lũy 1 ngày phép, và chỉ được sử dụng sau khi ký hợp đồng chính thức. [1]

[1] Chính sách nghỉ phép > Nghỉ phép năm (score 25.67, coverage 1.00)
[2] Chính sách nghỉ phép > Nghỉ ốm (score 16.40, coverage 0.77)
[3] Chế độ phúc lợi > Khám sức khỏe định kỳ (score 11.78, coverage 0.58)
[4] Chế độ phúc lợi > Ngân sách học tập (score 10.65, coverage 0.75)
```

Note the second sentence: it is correct but was not asked for, a typical quirk of the extractive generator.

With Claude as the generator (optional, needs an API key, **not covered by CI**):

```bash
pip install -r requirements-llm.txt
export ANTHROPIC_API_KEY=...          # never put the key in a file you commit
export LLM_PROVIDER=anthropic
python src/ask.py "..."
python src/evaluate.py --llm          # writes reports/eval_results_llm.md, does not touch the CI report
```

Docker: `docker build -t handbook-rag . && docker run -p 8000:8000 handbook-rag`.

## Results

Numbers come from `python src/evaluate.py` (full tables in `reports/eval_results.md`). The **test set** is 26 questions
(18 answerable, 8 not) written after all settings were frozen and run once. The **dev set** is 116 questions used for
every decision. Intervals are 95% Wilson intervals; with 26 questions one question moves a score by 4-6 points.

| Test set (26 questions) | Result |
|---|---|
| Chunk with the answer in the top 3 | 18/18 = 100% (CI 82-100%) |
| Chunk with the answer in the top 1 | 16/18 = 89% (CI 67-97%) |
| Answerable questions answered correctly | 16/18 = 89% (CI 67-97%) |
| Unanswerable questions refused | **5/8 = 62% (CI 31-86%)** |
| Balanced accuracy (answer vs refuse) | 0.757 |

On the dev set, balanced accuracy at the chosen threshold is 0.858, but that number is optimistic because the
threshold was tuned on it. The cross-validated estimate is 0.793, and the test set (0.757) agrees with that rather
than with 0.858.

### What does not work well

- **Refusing unanswerable questions is the weak part.** The system answered 3 of the 8 test questions the handbook
  cannot answer (for example, asking about life insurance returned the health-insurance paragraph). Questions about a
  topic close to the handbook share most of their words with it, and a word-overlap score cannot tell the difference.
  An earlier round gave 4/8 refused on a different set. Treat 50-65% as the real rate.
- **Real failures in the other direction too.** "làm remote một tuần được mấy ngày" is refused because the handbook says
  "làm việc từ xa"; the system has no notion of synonyms beyond shared words.
- **The extractive generator sometimes appends a second, loosely related sentence.** On the dev set the answer
  contains the right fact for 79 of the 92 answerable questions (86%), although a chunk containing the fact is in the top 3 for all 92.
- **Small and synthetic.** 10 documents, 51 chunks, about 3,500 words. Retrieval looks near-perfect here because the
  corpus is small; do not read it as evidence it would do so on 10,000 pages.
- **Not tested:** the Claude generator (only against a fake client in unit tests), the sentence-transformers wrapper
  (fake model only), and the Docker image (the CI job builds it and calls the API, but I could not run Docker where I
  built this). Latency numbers for any LLM path do not exist.

The quality gate in CI (`src/evaluate.py`) fails the build if fact-in-top-3 < 0.90, correct answers < 0.65, or
balanced accuracy < 0.65. The last floor was lowered from 0.75 after a test round, which is a post-hoc decision;
the story is in `docs/evaluation_history.md`.

## Experiments

`python src/experiments.py` compares settings on the dev questions only (`reports/experiments.md`). Short version:
chunks of 250 characters or less hurt (fact@3 0.98 or below against 1.00); adding the title and section to the indexed
text raises fact@1 from 0.88 to 0.92; BM25, LSA and the hybrid are indistinguishable on 51 chunks; handling accents
carefully raised how well coverage separates answerable from unanswerable questions (AUC 0.90-0.91 → 0.93).

## Repository layout

```
data/handbook/     fictional handbook, 10 markdown files
eval/              questions.jsonl: 142 questions with gold document and gold fact, split dev / test
src/               text_processing, ingest, retrievers, generation, pipeline, metrics, evaluate, experiments, api, ask
tests/             191 tests, run in under a second
reports/           generated results (committed so you can read them without running anything)
docs/              design_decisions.md, evaluation_history.md, history/ (archived report), notes/ (Vietnamese study notes)
.github/workflows/ ci.yml: lint, tests, quality gate, Docker build and API call
```

## Design decisions and history

- `docs/design_decisions.md`: why each choice was made, and what I would try next.
- `docs/evaluation_history.md`: the three question rounds, the test-set contamination, and the changed gate.
- `docs/notes/`: study notes in Vietnamese (how to run, concepts, interview Q&A, CV bullets).

## Next steps (not done)

1. A second refusal check with an LLM that sees the passages and the question ("do these passages answer it?").
2. Real multilingual embeddings and a cross-encoder reranker, compared on a corpus of a few hundred pages.
3. A larger, independently written question set, ideally by someone who did not write the handbook.
