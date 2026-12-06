"""Read the markdown handbook and cut it into chunks.

A chunk is the unit that gets searched and shown as a source. Rules:
  - a chunk never crosses a section heading (a section is about one topic)
  - inside a long section we pack whole sentences up to `max_chars`
  - consecutive chunks of the same section share `overlap_sentences` sentences, so an
    answer that sits on a boundary is still complete in at least one chunk
"""
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    doc_id: str
    doc_title: str
    section: str
    text: str

    def indexed_text(self, include_header=True):
        """Text used for search. The header repeats the title and section so that a chunk that
        only says '12 ngày' still carries the word 'phép'."""
        if include_header:
            return f"{self.doc_title}. {self.section}. {self.text}"
        return self.text


def split_sentences(text):
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def parse_markdown(markdown):
    """Return (title, [(section_heading, section_text), ...])."""
    title = ""
    sections = []
    heading, lines = None, []
    for raw in markdown.splitlines():
        line = raw.strip()
        if line.startswith("# ") and not title:
            title = line[2:].strip()
        elif line.startswith("## "):
            if heading is not None:
                sections.append((heading, " ".join(lines)))
            heading, lines = line[3:].strip(), []
        elif line and heading is not None:
            lines.append(line)
    if heading is not None:
        sections.append((heading, " ".join(lines)))
    return title, sections


def pack_sentences(sentences, max_chars, overlap_sentences):
    packed, current = [], []
    for sentence in sentences:
        if current and len(" ".join(current + [sentence])) > max_chars:
            packed.append(current)
            current = current[-overlap_sentences:] if overlap_sentences else []
            if current and len(" ".join(current + [sentence])) > max_chars:
                current = []  # the overlap would make the chunk too long: start clean
        current.append(sentence)
    if current:
        packed.append(current)
    return [" ".join(group) for group in packed]


def build_chunks(docs_dir, max_chars=500, overlap_sentences=1):
    chunks = []
    for path in sorted(Path(docs_dir).glob("*.md")):
        title, sections = parse_markdown(path.read_text(encoding="utf-8"))
        number = 0
        for heading, section_text in sections:
            for text in pack_sentences(split_sentences(section_text), max_chars, overlap_sentences):
                number += 1
                chunks.append(Chunk(f"{path.stem}:{number}", path.stem, title or path.stem,
                                    heading, text))
    return chunks
