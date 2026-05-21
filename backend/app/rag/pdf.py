from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader


@dataclass
class PageText:
    page_number: int
    text: str


def extract_pdf_pages(path: Path) -> tuple[list[PageText], dict]:
    reader = PdfReader(str(path))
    pages: list[PageText] = []
    for index, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if text.strip():
            pages.append(PageText(page_number=index, text=text))
    metadata = {str(k).strip("/"): str(v) for k, v in (reader.metadata or {}).items()}
    metadata["page_count"] = str(len(reader.pages))
    return pages, metadata

