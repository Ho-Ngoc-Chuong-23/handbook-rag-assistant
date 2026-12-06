import pytest

from generation import NO_ANSWER_TEXT
from pipeline import PipelineConfig, RagPipeline


def test_answers_a_plain_question_with_the_right_fact(pipeline):
    response = pipeline.ask("Nhân viên chính thức được nghỉ phép năm bao nhiêu ngày?")
    assert not response.abstained
    assert "12 ngày" in response.answer.text
    assert response.sources[0].chunk.doc_id == "nghi_phep"


def test_question_typed_without_accents_works(pipeline):
    response = pipeline.ask("khach san di cong tac toi da bao nhieu mot dem")
    assert not response.abstained
    assert "1.200.000" in response.answer.text


def test_year_is_not_confused_with_male(pipeline):
    # regression: removing accents everywhere used to merge 'năm' (year) with 'nam' (male)
    response = pipeline.ask("Một năm được nghỉ phép mấy ngày?")
    assert "12 ngày phép năm" in response.answer.text


def test_off_topic_question_is_refused(pipeline):
    response = pipeline.ask("Giá bitcoin hôm nay là bao nhiêu?")
    assert response.abstained
    assert response.answer.text == NO_ANSWER_TEXT
    assert response.answer.citations == []


def test_every_answer_carries_a_citation_that_points_to_a_returned_source(pipeline):
    response = pipeline.ask("Mật khẩu phải dài tối thiểu bao nhiêu ký tự?")
    assert not response.abstained and response.answer.citations
    assert all(1 <= n <= len(response.sources) for n in response.answer.citations)


def test_top_k_changes_the_number_of_sources(pipeline):
    assert len(pipeline.retrieve("nghỉ phép năm", k=2)) == 2
    assert len(pipeline.ask("nghỉ phép năm", top_k=6).sources) == 6


def test_threshold_decides_between_answer_and_refusal():
    strict = RagPipeline.from_directory(config=PipelineConfig(abstain_threshold=1.01))
    assert strict.ask("Nghỉ phép năm bao nhiêu ngày?").abstained
    lenient = RagPipeline.from_directory(config=PipelineConfig(abstain_threshold=0.0))
    assert not lenient.ask("Nghỉ phép năm bao nhiêu ngày?").abstained


def test_every_retriever_option_builds_and_finds_the_leave_policy():
    for kind in ("bm25", "lsa", "hybrid"):
        pipe = RagPipeline.from_directory(config=PipelineConfig(retriever=kind))
        hits = pipe.retrieve("nghỉ phép năm bao nhiêu ngày", k=3)
        assert any(h.chunk.doc_id == "nghi_phep" for h in hits), kind


def test_unknown_retriever_is_rejected():
    with pytest.raises(ValueError):
        RagPipeline.from_directory(config=PipelineConfig(retriever="magic"))


def test_same_question_gives_the_same_answer_twice(pipeline):
    first = pipeline.ask("Làm thế nào để xin nghỉ ốm?")
    second = pipeline.ask("Làm thế nào để xin nghỉ ốm?")
    assert first.answer.text == second.answer.text
    assert [h.chunk.chunk_id for h in first.sources] == [h.chunk.chunk_id for h in second.sources]
