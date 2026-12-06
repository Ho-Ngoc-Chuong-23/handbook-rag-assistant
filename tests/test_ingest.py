from config import DOCS_DIR
from ingest import build_chunks, pack_sentences, parse_markdown, split_sentences

MARKDOWN = """# Tiêu đề

## Phần một

Câu một. Câu hai.

## Phần hai

Chỉ một câu ở đây.
"""


def test_parse_markdown_returns_title_and_sections():
    title, sections = parse_markdown(MARKDOWN)
    assert title == "Tiêu đề"
    assert [name for name, _ in sections] == ["Phần một", "Phần hai"]
    assert sections[0][1] == "Câu một. Câu hai."


def test_sentence_split_keeps_numbers_together():
    sentences = split_sentences("Khách sạn tối đa 1.200.000 đồng mỗi đêm. Phụ cấp 250.000 đồng.")
    assert sentences == ["Khách sạn tối đa 1.200.000 đồng mỗi đêm.", "Phụ cấp 250.000 đồng."]


def test_pack_sentences_respects_limit_and_overlaps():
    sentences = ["a" * 40 + ".", "b" * 40 + ".", "c" * 40 + ".", "d" * 40 + "."]
    packed = pack_sentences(sentences, max_chars=90, overlap_sentences=1)
    assert all(len(p) <= 90 for p in packed)
    # the last sentence of each chunk starts the next one
    assert packed[0].split(" ")[-1] == packed[1].split(" ")[0]
    assert "d" * 40 in packed[-1]


def test_pack_sentences_without_overlap_has_no_repeats():
    sentences = [f"{c * 30}." for c in "abcd"]
    packed = pack_sentences(sentences, max_chars=70, overlap_sentences=0)
    assert " ".join(packed).count("a" * 30) == 1


def test_a_sentence_longer_than_the_limit_is_kept_whole():
    assert pack_sentences(["x" * 200 + "."], max_chars=50, overlap_sentences=1) == ["x" * 200 + "."]


def test_chunks_never_cross_sections(tmp_path):
    (tmp_path / "a.md").write_text(MARKDOWN, encoding="utf-8")
    chunks = build_chunks(tmp_path, max_chars=500)
    assert [c.section for c in chunks] == ["Phần một", "Phần hai"]
    assert "Chỉ một câu" not in chunks[0].text


def test_real_handbook_chunks_are_well_formed():
    chunks = build_chunks(DOCS_DIR, max_chars=500)
    assert len(chunks) > 30
    assert len({c.chunk_id for c in chunks}) == len(chunks)
    assert all(c.text and c.section and c.doc_title for c in chunks)
    assert len({c.doc_id for c in chunks}) == 10


def test_header_is_part_of_indexed_text_only_when_asked():
    chunk = build_chunks(DOCS_DIR)[0]
    assert chunk.doc_title in chunk.indexed_text(include_header=True)
    assert chunk.indexed_text(include_header=False) == chunk.text
