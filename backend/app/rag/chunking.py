import re
from dataclasses import dataclass

from app.rag.pdf import PageText


@dataclass
class TextChunk:
    content: str
    page_number: int
    chunk_index: int
    metadata: dict


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def split_page(page: PageText, chunk_size: int = 900, overlap: int = 130) -> list[str]:
    paragraphs = [normalize_text(p) for p in re.split(r"\n\s*\n|(?<=\.)\s+(?=[A-Z0-9])", page.text) if normalize_text(p)]
    chunks: list[str] = []
    current = ""
    for paragraph in paragraphs:
        if len(current) + len(paragraph) + 1 <= chunk_size:
            current = f"{current} {paragraph}".strip()
            continue
        if current:
            chunks.append(current)
        if len(paragraph) <= chunk_size:
            current = paragraph
            continue
        for start in range(0, len(paragraph), chunk_size - overlap):
            chunks.append(paragraph[start : start + chunk_size])
        current = ""
    if current:
        chunks.append(current)
    if len(chunks) > 1 and overlap:
        merged = []
        previous_tail = ""
        for chunk in chunks:
            merged.append(f"{previous_tail} {chunk}".strip()[: chunk_size + overlap])
            previous_tail = chunk[-overlap:]
        return merged
    return chunks


def chunk_pages(pages: list[PageText]) -> list[TextChunk]:
    output: list[TextChunk] = []
    index = 0
    for page in pages:
        for content in split_page(page):
            output.append(
                TextChunk(
                    content=content,
                    page_number=page.page_number,
                    chunk_index=index,
                    metadata={"strategy": "recursive-heading-aware", "token_estimate": max(1, len(content) // 4)},
                )
            )
            index += 1
    return output

