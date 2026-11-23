"""PDF to text, page by page."""
from __future__ import annotations
import pdfplumber


def read_pages(path: str) -> list[str]:
    pages = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            pages.append(page.extract_text(layout=False) or "")
    return pages


def full_text(pages: list[str]) -> str:
    return "\n".join(f"[page {i + 1}]\n{t}" for i, t in enumerate(pages))
