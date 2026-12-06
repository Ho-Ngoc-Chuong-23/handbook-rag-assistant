import pytest
from fastapi.testclient import TestClient

from api import MAX_QUESTION_CHARS, create_app


@pytest.fixture(scope="module")
def client(pipeline):
    return TestClient(create_app(pipeline))


def test_health(client):
    body = client.get("/health").json()
    assert body["status"] == "ok" and body["chunks"] > 30 and body["generator"] == "extractive"


def test_ask_returns_answer_sources_and_citations(client):
    body = client.post("/ask", json={"question": "Phụ cấp ăn khi đi công tác là bao nhiêu?"}).json()
    assert not body["abstained"]
    assert body["citations"] and body["sources"]
    assert {"rank", "chunk_id", "document", "section", "text", "score", "coverage"} <= body["sources"][0].keys()
    assert body["latency_ms"] >= 0


def test_ask_refuses_off_topic_question(client):
    body = client.post("/ask", json={"question": "Giá bitcoin hôm nay là bao nhiêu?"}).json()
    assert body["abstained"] and body["citations"] == []


def test_top_k_is_respected(client):
    body = client.post("/ask", json={"question": "nghỉ phép năm", "top_k": 2}).json()
    assert len(body["sources"]) == 2


@pytest.mark.parametrize("payload", [
    {},
    {"question": ""},
    {"question": "  a "},
    {"question": "x" * (MAX_QUESTION_CHARS + 1)},
    {"question": "nghỉ phép", "top_k": 0},
    {"question": "nghỉ phép", "top_k": 99},
    {"question": 123},
])
def test_bad_requests_get_422(client, payload):
    assert client.post("/ask", json=payload).status_code == 422


def test_question_text_is_not_written_to_the_log(client, caplog):
    secret = "Lương của anh Nguyễn Văn Bí Mật là bao nhiêu?"
    with caplog.at_level("INFO", logger="handbook_rag"):
        client.post("/ask", json={"question": secret})
    assert "ask chars=" in caplog.text
    assert "Bí Mật" not in caplog.text
