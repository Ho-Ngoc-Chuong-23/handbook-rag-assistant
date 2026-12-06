"""Three ways to find chunks for a question.

  BM25Retriever   word matching with length normalisation. Strong baseline, needs no model.
  DenseRetriever  compares vectors. The vectors come from an `encoder`; the default one (LSA)
                  is built from the corpus itself, so it runs offline. A sentence-transformers
                  model can be plugged in instead.
  HybridRetriever merges the two rankings with reciprocal rank fusion.

Every retriever has search(query, k) -> [(chunk_index, score), ...], best first.
"""
import math
from collections import Counter

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize as l2_normalize

from text_processing import TextAnalyzer, fold_accents, normalize


def top_k_indices(scores, k):
    """Indices of the k largest scores. Ties go to the lower index, so results are stable."""
    order = sorted(range(len(scores)), key=lambda i: (-scores[i], i))
    return order[:k]


class BM25Retriever:
    def __init__(self, chunks, analyzer, include_header=True, k1=1.5, b=0.75):
        self.analyzer = analyzer
        self.k1, self.b = k1, b
        texts = [c.indexed_text(include_header) for c in chunks]
        self.term_counts = [Counter(analyzer.terms(t)) for t in texts]
        self.word_sets = [set(analyzer.words(t)) for t in texts]
        self.lengths = [sum(c.values()) for c in self.term_counts]
        self.average_length = sum(self.lengths) / len(self.lengths)

        self.size = len(chunks)
        document_frequency = Counter()
        for counts in self.term_counts:
            document_frequency.update(counts.keys())
        self.document_frequency = document_frequency
        self.max_idf = self._idf_from_df(0)

    def _idf_from_df(self, df):
        return math.log(1 + (self.size - df + 0.5) / (df + 0.5))

    def idf(self, term):
        """A term that is not in the corpus gets the highest idf (it is very 'rare')."""
        return self._idf_from_df(self.document_frequency.get(term, 0))

    def scores(self, query):
        terms = self.analyzer.terms(query)
        result = [0.0] * self.size
        for term in set(terms):
            df = self.document_frequency.get(term)
            if not df:
                continue
            idf = self._idf_from_df(df)
            for i, counts in enumerate(self.term_counts):
                tf = counts.get(term, 0)
                if tf:
                    norm = 1 - self.b + self.b * self.lengths[i] / self.average_length
                    result[i] += idf * tf * (self.k1 + 1) / (tf + self.k1 * norm)
        return result

    def search(self, query, k):
        scores = self.scores(query)
        return [(i, scores[i]) for i in top_k_indices(scores, k)]

    def coverage(self, query, chunk_index):
        """Share of the question's information (idf mass) found in one chunk, from 0 to 1.

        Words of the question that exist nowhere in the handbook count as missing. This is the
        signal used to decide that the handbook cannot answer the question.
        """
        words = set(self.analyzer.words(query))
        if not words:
            return 0.0
        total = sum(self.idf(w) for w in words)
        found = sum(self.idf(w) for w in words if w in self.word_sets[chunk_index])
        return found / total if total else 0.0


def has_accents(text):
    """True if the text contains Vietnamese accents (so the person typed them on purpose)."""
    text = normalize(text)
    return text != fold_accents(text)


class LexicalIndex:
    """BM25 with a sensible rule for accents.

    Removing accents helps people who type 'nghi phep', but it also merges different words:
    'năm' (year) and 'nam' (male), 'mạng' (network) and 'mang' (carry). So there are two indexes
    and the question picks one: accents typed -> exact index, no accents -> accent-free index.
    mode: "auto" (this rule), "keep" (always exact) or "fold" (always accent-free).
    """

    def __init__(self, chunks, use_bigrams=True, include_header=True, mode="auto"):
        if mode not in ("auto", "keep", "fold"):
            raise ValueError(f"unknown accent mode '{mode}'")
        self.mode = mode
        self.exact = self.plain = None
        if mode in ("auto", "keep"):
            self.exact = BM25Retriever(chunks, TextAnalyzer(False, use_bigrams), include_header)
        if mode in ("auto", "fold"):
            self.plain = BM25Retriever(chunks, TextAnalyzer(True, use_bigrams), include_header)

    def pick(self, query):
        if self.mode == "keep":
            return self.exact
        if self.mode == "fold":
            return self.plain
        return self.exact if has_accents(query) else self.plain

    def search(self, query, k):
        return self.pick(query).search(query, k)

    def coverage(self, query, chunk_index):
        return self.pick(query).coverage(query, chunk_index)


class LsaEncoder:
    """TF-IDF followed by a truncated SVD (latent semantic analysis). Fitted on the chunks."""

    def __init__(self, analyzer, dimensions=48):
        self.analyzer = analyzer
        self.dimensions = dimensions

    def fit(self, texts):
        self.vectorizer = TfidfVectorizer(analyzer=self.analyzer.terms, sublinear_tf=True)
        matrix = self.vectorizer.fit_transform(texts)
        size = max(2, min(self.dimensions, matrix.shape[0] - 1, matrix.shape[1] - 1))
        self.svd = TruncatedSVD(n_components=size, algorithm="arpack", random_state=0)
        self.svd.fit(matrix)
        return self

    def encode(self, texts):
        reduced = self.svd.transform(self.vectorizer.transform(list(texts)))
        return l2_normalize(reduced)


class SentenceTransformerEncoder:
    """Wrapper for a sentence-transformers model, for example 'intfloat/multilingual-e5-small'.

    Not used by default (it needs `pip install sentence-transformers` and a model download).
    A ready model object can be passed in, which is how the unit test uses it.
    """

    def __init__(self, model_name="intfloat/multilingual-e5-small", model=None):
        if model is None:
            from sentence_transformers import SentenceTransformer
            model = SentenceTransformer(model_name)
        self.model = model

    def fit(self, texts):
        return self

    def encode(self, texts):
        return np.asarray(self.model.encode(list(texts), normalize_embeddings=True))


class DenseRetriever:
    def __init__(self, chunks, encoder, include_header=True):
        texts = [c.indexed_text(include_header) for c in chunks]
        self.encoder = encoder.fit(texts)
        self.matrix = self.encoder.encode(texts)

    def search(self, query, k):
        similarity = (self.matrix @ self.encoder.encode([query])[0]).tolist()
        return [(i, similarity[i]) for i in top_k_indices(similarity, k)]


def reciprocal_rank_fusion(rankings, k=60):
    """Merge ranked lists. Each list gives 1 / (k + rank) to the items it contains."""
    fused = Counter()
    for ranking in rankings:
        for rank, index in enumerate(ranking, start=1):
            fused[index] += 1 / (k + rank)
    ordered = sorted(fused, key=lambda i: (-fused[i], i))
    return [(i, fused[i]) for i in ordered]


class HybridRetriever:
    def __init__(self, lexical, dense, candidates=20):
        self.lexical, self.dense, self.candidates = lexical, dense, candidates

    def search(self, query, k):
        lexical = [i for i, _ in self.lexical.search(query, self.candidates)]
        dense = [i for i, _ in self.dense.search(query, self.candidates)]
        return reciprocal_rank_fusion([lexical, dense])[:k]
