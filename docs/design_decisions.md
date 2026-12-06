# Design decisions

Each entry: what I chose, why, what I rejected, and how sure I am. "Dev" numbers come from `reports/experiments.md`.

## Corpus and chunking
- **Chose** sentence-aware chunks of at most 500 characters, one sentence of overlap, no chunk crossing a section,
  title and section name indexed with the text.
- **Why** the sections in these files are short and each holds one rule. Dev experiment: 150-character chunks gave
  fact@3 0.93, 250 gave 0.98, 500 and whole-section chunks gave 1.00. The header raised fact@1 from 0.88 to 0.92.
- **Rejected** fixed-size character windows: they cut sentences ("1.200.000" split in two would be a real bug).
- **Caveat** whole-section chunks (2000) tie with 500 here only because sections are short. On long documents the
  result would likely differ; I did not test it.

## Tokenisation for Vietnamese
- Words are split on spaces (no Vietnamese word segmenter), plus word pairs ("nghỉ_phép"), which approximate
  compound words. Numbers like `300.000`, emails and percentages stay in one piece.
- Stopwords include question words (bao nhiêu, mấy, thế nào), otherwise every question matches every chunk.
- **Rejected** a segmenter such as underthesea/pyvi: extra dependency, and on this corpus words + pairs already put the
  right chunk in the top 3 for all 92 dev questions. Words only: 0.99, with pairs: 1.00 (one question).

## Accents
- Two indexes, selected per question. See `docs/evaluation_history.md` for the bug that caused it.
- On dev: always-keep 0.91 AUC, always-remove 0.90, per-question rule 0.93. Always-remove actually has the best fact@1
  (0.95 against 0.92), so the rule trades a little retrieval accuracy for fewer wrong merges. I kept it because the
  merged words gave visibly wrong answers; that is a judgement, not a measurement.

## Retriever
- **Chose** BM25 written by hand (about 60 lines) so I can explain every term. LSA vectors and a rank-fusion hybrid are
  implemented and tested, and are indistinguishable from BM25 on 51 chunks. The default is the simplest one.
- `SentenceTransformerEncoder` is a thin wrapper for real embeddings; tested with a fake model only.

## Abstaining
- **Chose** a lexical coverage score: the rarity-weighted share of question words present in the best retrieved
  chunk. Words never seen in the handbook get the maximum weight, so "thú cưng" (pets) pulls coverage down.
- **Why not** use the BM25 score directly: it grows with chunk length and query length and has no natural scale.
- **Threshold** 0.527 chosen on dev by balanced accuracy (ties: middle of the best range).
- **Known weakness** questions near the handbook's topics pass the check. See the README. A model that reads the
  passages and decides would be the next step.

## Generation
- Default is extractive so the project runs offline and CI is deterministic. It scores sentences by question-word
  overlap, discounting later passages (`rank_decay`), and takes up to two.
- The Claude generator: citations required; reply without a valid `[n]` is discarded; invalid numbers are dropped and
  noted; passages are wrapped in `<passages>` tags with that tag stripped from the content so a passage cannot close the
  block and inject instructions. No temperature parameter is sent, because some current models reject it.
- This reduces prompt-injection risk but does not remove it; the handbook is trusted content in this project.

## API
- Validation with pydantic (3-500 characters, `top_k` 1-8), question text never logged, non-root user in Docker.
- No authentication, rate limit or persistent storage. Not production-ready; do not expose it as is.

## Evaluation
- Gold labels are a document plus a short fact string that must appear in the chunk, so scoring is automatic. The test
  `test_gold_fact_really_is_in_the_gold_document` checks every label against the source text.
- A test fails if the default threshold is no longer the one tuned on dev, so nobody changes data and forgets to re-tune.
