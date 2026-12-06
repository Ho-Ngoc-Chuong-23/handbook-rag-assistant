"""The whole question answering flow in one object.

question -> retrieve top chunks -> is the handbook able to answer? -> generate -> answer + sources
"""
from dataclasses import dataclass

from config import DOCS_DIR
from generation import ExtractiveGenerator, Passage
from ingest import build_chunks
from retrievers import DenseRetriever, HybridRetriever, LexicalIndex, LsaEncoder
from text_processing import TextAnalyzer


@dataclass(frozen=True)
class PipelineConfig:
    max_chars: int = 500
    overlap_sentences: int = 1
    include_header: bool = True
    accents: str = "auto"          # "auto": accent-free index only for questions typed without accents
    use_bigrams: bool = True
    retriever: str = "bm25"        # "bm25", "lsa" or "hybrid"
    top_k: int = 4
    # Answer only if the best chunk contains at least this share of the question's information.
    # Chosen on the dev questions (python src/evaluate.py --tune), see reports/eval_results.md.
    abstain_threshold: float = 0.527


@dataclass
class ScoredChunk:
    chunk: object
    score: float
    coverage: float


@dataclass
class Response:
    question: str
    answer: object
    sources: list
    coverage: float

    @property
    def abstained(self):
        return self.answer.abstained


class RagPipeline:
    def __init__(self, chunks, config=None, generator=None, encoder=None):
        self.config = config or PipelineConfig()
        self.chunks = chunks
        self.lexical = LexicalIndex(chunks, self.config.use_bigrams, self.config.include_header,
                                    self.config.accents)
        self.retriever = self._make_retriever(encoder)
        self.generator = generator or ExtractiveGenerator(self.lexical)

    @classmethod
    def from_directory(cls, docs_dir=DOCS_DIR, config=None, generator=None, encoder=None):
        config = config or PipelineConfig()
        chunks = build_chunks(docs_dir, config.max_chars, config.overlap_sentences)
        return cls(chunks, config, generator, encoder)

    def _make_retriever(self, encoder):
        kind = self.config.retriever
        if kind == "bm25":
            return self.lexical
        if kind not in ("lsa", "hybrid"):
            raise ValueError(f"unknown retriever '{kind}'")
        encoder = encoder or LsaEncoder(TextAnalyzer(fold_accents=True, use_bigrams=self.config.use_bigrams))
        dense = DenseRetriever(self.chunks, encoder, self.config.include_header)
        return dense if kind == "lsa" else HybridRetriever(self.lexical, dense)

    def retrieve(self, question, k=None):
        k = k or self.config.top_k
        hits = self.retriever.search(question, k)
        return [ScoredChunk(self.chunks[i], score, self.lexical.coverage(question, i)) for i, score in hits]

    def ask(self, question, top_k=None):
        hits = self.retrieve(question, top_k)
        coverage = max((h.coverage for h in hits), default=0.0)
        if coverage < self.config.abstain_threshold:
            from generation import NO_ANSWER_TEXT, Answer
            answer = Answer(NO_ANSWER_TEXT, abstained=True, generator="threshold",
                            note=f"best coverage {coverage:.2f} is below {self.config.abstain_threshold}")
            return Response(question, answer, hits, coverage)
        passages = [Passage(n, h.chunk.doc_title, h.chunk.section, h.chunk.text)
                    for n, h in enumerate(hits, start=1)]
        return Response(question, self.generator.generate(question, passages), hits, coverage)
