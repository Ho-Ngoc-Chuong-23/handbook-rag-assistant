import pytest

from ingest import Chunk
from pipeline import RagPipeline


@pytest.fixture(scope="session")
def pipeline():
    """The real handbook with the default settings (built once, it takes well under a second)."""
    return RagPipeline.from_directory()


def make_chunk(number, title, section, text):
    return Chunk(f"doc:{number}", "doc", title, section, text)
