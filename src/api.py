"""HTTP API.  Run:  uvicorn api:app --app-dir src --reload   then open http://127.0.0.1:8000/docs"""
import logging
import time

from fastapi import FastAPI
from pydantic import BaseModel, Field, field_validator

from generation import make_generator_from_env
from pipeline import RagPipeline

logger = logging.getLogger("handbook_rag")
MAX_QUESTION_CHARS = 500


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=MAX_QUESTION_CHARS)
    top_k: int | None = Field(default=None, ge=1, le=8)

    @field_validator("question")
    @classmethod
    def not_blank(cls, value):
        value = value.strip()
        if len(value) < 3:
            raise ValueError("question is too short")
        return value


class Source(BaseModel):
    rank: int
    chunk_id: str
    document: str
    section: str
    text: str
    score: float
    coverage: float


class AskResponse(BaseModel):
    answer: str
    abstained: bool
    citations: list[int]
    coverage: float
    generator: str
    sources: list[Source]
    latency_ms: float


def build_default_pipeline():
    """Pipeline from the handbook folder; the generator comes from LLM_PROVIDER (default: offline)."""
    pipeline = RagPipeline.from_directory()
    pipeline.generator = make_generator_from_env(pipeline.lexical)
    return pipeline


def create_app(pipeline=None):
    pipeline = pipeline or build_default_pipeline()
    app = FastAPI(title="Handbook RAG assistant", version="1.0.0",
                  description="Answers questions about a (fictional) company handbook, with sources.")

    @app.get("/health")
    def health():
        return {"status": "ok", "chunks": len(pipeline.chunks), "generator": pipeline.generator.name}

    @app.post("/ask", response_model=AskResponse)
    def ask(request: AskRequest):
        started = time.perf_counter()
        response = pipeline.ask(request.question, request.top_k)
        elapsed = (time.perf_counter() - started) * 1000
        # the question text is not logged: it may contain personal information
        logger.info("ask chars=%d abstained=%s coverage=%.2f latency_ms=%.1f",
                    len(request.question), response.abstained, response.coverage, elapsed)
        sources = [Source(rank=n, chunk_id=h.chunk.chunk_id, document=h.chunk.doc_title,
                          section=h.chunk.section, text=h.chunk.text, score=round(h.score, 4),
                          coverage=round(h.coverage, 3))
                   for n, h in enumerate(response.sources, start=1)]
        return AskResponse(answer=response.answer.text, abstained=response.abstained,
                           citations=response.answer.citations, coverage=round(response.coverage, 3),
                           generator=response.answer.generator, sources=sources,
                           latency_ms=round(elapsed, 1))

    return app


app = create_app()
