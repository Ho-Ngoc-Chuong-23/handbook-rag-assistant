import numpy as np
import pytest

from conftest import make_chunk
from retrievers import (
    BM25Retriever,
    DenseRetriever,
    HybridRetriever,
    LexicalIndex,
    LsaEncoder,
    SentenceTransformerEncoder,
    has_accents,
    reciprocal_rank_fusion,
    top_k_indices,
)
from text_processing import TextAnalyzer

CHUNKS = [
    make_chunk(1, "Nghỉ phép", "Phép năm", "Nhân viên được nghỉ phép 12 ngày mỗi năm."),
    make_chunk(2, "Công tác", "Khách sạn", "Khách sạn tối đa 1.200.000 đồng mỗi đêm."),
    make_chunk(3, "Bảo mật", "Mật khẩu", "Mật khẩu tối thiểu 12 ký tự."),
    make_chunk(4, "Thai sản", "Nam giới", "Lao động nam được nghỉ 5 ngày khi vợ sinh con."),
]


def test_top_k_is_stable_for_ties():
    assert top_k_indices([1.0, 3.0, 3.0, 2.0], 3) == [1, 2, 3]


def test_bm25_puts_the_matching_chunk_first():
    bm25 = BM25Retriever(CHUNKS, TextAnalyzer())
    assert bm25.search("khách sạn bao nhiêu một đêm", 1)[0][0] == 1
    assert bm25.search("mật khẩu dài bao nhiêu ký tự", 1)[0][0] == 2


def test_bm25_gives_zero_score_to_unrelated_chunks():
    bm25 = BM25Retriever(CHUNKS, TextAnalyzer())
    scores = bm25.scores("khách sạn")
    assert scores[1] > 0 and scores[0] == 0 and scores[2] == 0


def test_unknown_term_has_the_highest_idf():
    bm25 = BM25Retriever(CHUNKS, TextAnalyzer())
    assert bm25.idf("không_có_từ_này") == bm25.max_idf
    assert bm25.idf("nghỉ") < bm25.max_idf


def test_coverage_is_one_when_every_word_is_in_the_chunk():
    bm25 = BM25Retriever(CHUNKS, TextAnalyzer())
    assert bm25.coverage("khách sạn đêm", 1) == pytest.approx(1.0)


def test_words_missing_from_the_handbook_lower_coverage():
    bm25 = BM25Retriever(CHUNKS, TextAnalyzer())
    assert bm25.coverage("khách sạn thú cưng", 1) < bm25.coverage("khách sạn", 1)
    assert bm25.coverage("thời tiết", 1) == 0.0


def test_coverage_of_an_empty_question_is_zero():
    assert BM25Retriever(CHUNKS, TextAnalyzer()).coverage("???", 0) == 0.0


def test_reciprocal_rank_fusion_rewards_agreement():
    fused = reciprocal_rank_fusion([[5, 1, 2], [1, 5, 9]], k=60)
    assert [i for i, _ in fused][:2] == [5, 1] or [i for i, _ in fused][:2] == [1, 5]
    assert fused[0][1] == pytest.approx(1 / 61 + 1 / 62)
    assert {i for i, _ in fused} == {1, 2, 5, 9}


def test_has_accents():
    assert has_accents("nghỉ phép")
    assert not has_accents("nghi phep")
    assert has_accents("Đà Nẵng")


def test_accented_question_does_not_match_a_different_word():
    # 'năm' (year) must not match 'nam' (male) when the person typed the accents
    index = LexicalIndex(CHUNKS, mode="auto")
    top = index.search("nghỉ phép mỗi năm", 1)[0][0]
    assert top == 0


def test_question_without_accents_still_finds_the_chunk():
    index = LexicalIndex(CHUNKS, mode="auto")
    assert index.search("khach san toi da bao nhieu mot dem", 1)[0][0] == 1
    assert index.pick("khach san") is index.plain
    assert index.pick("khách sạn") is index.exact


def test_forced_accent_modes():
    assert LexicalIndex(CHUNKS, mode="keep").pick("khach san") is not None
    assert LexicalIndex(CHUNKS, mode="fold").pick("khách sạn").analyzer.fold_accents
    with pytest.raises(ValueError):
        LexicalIndex(CHUNKS, mode="sometimes")


def test_lsa_vectors_are_unit_length_and_deterministic():
    analyzer = TextAnalyzer(fold_accents=True)
    first = LsaEncoder(analyzer, dimensions=3).fit([c.indexed_text() for c in CHUNKS])
    second = LsaEncoder(analyzer, dimensions=3).fit([c.indexed_text() for c in CHUNKS])
    vectors = first.encode([c.text for c in CHUNKS])
    assert np.allclose(np.linalg.norm(vectors, axis=1), 1.0)
    assert np.allclose(vectors, second.encode([c.text for c in CHUNKS]))


class StubEncoder:
    """Maps a text to a fixed vector so the dense retriever can be tested without any model."""
    def fit(self, texts):
        return self

    def encode(self, texts):
        table = {"a": [1, 0], "b": [0, 1]}
        return np.array([table["a" if "khách" in t.lower() else "b"] for t in texts], dtype=float)


def test_dense_retriever_uses_the_encoder():
    dense = DenseRetriever(CHUNKS, StubEncoder())
    best = dense.search("khách sạn", 1)[0]
    assert best[0] == 1 and best[1] == pytest.approx(1.0)


def test_hybrid_returns_k_results_from_both_lists():
    lexical = BM25Retriever(CHUNKS, TextAnalyzer())
    hybrid = HybridRetriever(lexical, DenseRetriever(CHUNKS, StubEncoder()))
    results = hybrid.search("khách sạn", 2)
    assert len(results) == 2 and results[0][0] == 1


def test_sentence_transformer_wrapper_with_a_given_model():
    class FakeModel:
        def encode(self, texts, normalize_embeddings=True):
            return [[1.0, 0.0] for _ in texts]

    encoder = SentenceTransformerEncoder(model=FakeModel())
    assert encoder.fit(["x"]) is encoder
    assert encoder.encode(["a", "b"]).shape == (2, 2)
