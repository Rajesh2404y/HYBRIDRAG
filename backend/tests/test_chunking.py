from app.rag.chunking import chunk_pages
from app.rag.pdf import PageText


def test_chunk_pages_keeps_page_numbers():
    chunks = chunk_pages([PageText(page_number=3, text="Alpha. " * 400)])
    assert chunks
    assert all(chunk.page_number == 3 for chunk in chunks)
    assert chunks[0].metadata["token_estimate"] > 0

