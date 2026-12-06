# Retrieval experiments (dev questions only)

116 dev questions, 92 answerable (25 of them hard). With so few questions one question moves a score by 1 points (on the hard subset: 4), so only large differences mean something.

- fact@k: a chunk from the right document that contains the answer is in the top k
- hard fact@3: fact@3 on the hard questions only (little word overlap with the handbook)
- doc@3: a chunk from the right document is in the top 3
- AUC: how well the coverage score separates answerable from unanswerable questions (1.0 = perfectly, 0.5 = not at all)

## Terms: single words vs word pairs

| setting | chunks | fact@1 | fact@3 | hard fact@3 | doc@3 | MRR@5 | AUC |
|---|---|---|---|---|---|---|---|
| words only | 51 | 0.92 | 0.99 | 0.96 | 0.99 | 0.97 | 0.94 |
| words + pairs (default) | 51 | 0.92 | 1.00 | 1.00 | 1.00 | 0.99 | 0.93 |

## Accents

| setting | chunks | fact@1 | fact@3 | hard fact@3 | doc@3 | MRR@5 | AUC |
|---|---|---|---|---|---|---|---|
| always keep accents | 51 | 0.92 | 1.00 | 1.00 | 1.00 | 0.99 | 0.91 |
| always remove accents | 51 | 0.95 | 1.00 | 1.00 | 1.00 | 1.00 | 0.90 |
| remove only if the question has none (default) | 51 | 0.92 | 1.00 | 1.00 | 1.00 | 0.99 | 0.93 |

## Chunk header (title + section added to the searched text)

| setting | chunks | fact@1 | fact@3 | hard fact@3 | doc@3 | MRR@5 | AUC |
|---|---|---|---|---|---|---|---|
| without header | 51 | 0.88 | 0.98 | 0.92 | 0.99 | 0.97 | 0.95 |
| with header (default) | 51 | 0.92 | 1.00 | 1.00 | 1.00 | 0.99 | 0.93 |

## Chunk size (characters)

| setting | chunks | fact@1 | fact@3 | hard fact@3 | doc@3 | MRR@5 | AUC |
|---|---|---|---|---|---|---|---|
| 150 | 142 | 0.85 | 0.93 | 0.80 | 1.00 | 0.99 | 0.95 |
| 250 | 95 | 0.90 | 0.98 | 0.96 | 1.00 | 0.99 | 0.94 |
| 500 (default) | 51 | 0.92 | 1.00 | 1.00 | 1.00 | 0.99 | 0.93 |
| 2000 (whole section) | 50 | 0.92 | 1.00 | 1.00 | 1.00 | 0.99 | 0.93 |

## Retriever

| setting | chunks | fact@1 | fact@3 | hard fact@3 | doc@3 | MRR@5 | AUC |
|---|---|---|---|---|---|---|---|
| BM25 (default) | 51 | 0.92 | 1.00 | 1.00 | 1.00 | 0.99 | 0.93 |
| LSA vectors | 51 | 0.90 | 1.00 | 1.00 | 1.00 | 0.99 | 0.93 |
| BM25 + LSA, rank fusion | 51 | 0.92 | 1.00 | 1.00 | 1.00 | 0.99 | 0.93 |
