"""Text-Extraktion aus PDF, DOCX, TXT, MD."""
from __future__ import annotations

import io
from typing import Any

from src.config import MAX_MATERIAL_CHARS


def extract_text(uploaded_file: Any) -> tuple[str, str, int]:
    """Gibt (name, text, seitenanzahl) zurück."""
    name   = uploaded_file.name
    suffix = name.lower().rsplit(".", 1)[-1] if "." in name else ""

    if suffix == "pdf":
        text, pages = _from_pdf(uploaded_file)
    elif suffix == "docx":
        text  = _from_docx(uploaded_file)
        pages = 1
    elif suffix in ("txt", "md"):
        text  = uploaded_file.read().decode("utf-8", errors="ignore")
        pages = 1
    else:
        raise ValueError(f"Dateityp `.{suffix}` nicht unterstützt. Erlaubt: PDF, DOCX, TXT, MD.")

    text = text.strip()
    if len(text) > MAX_MATERIAL_CHARS:
        text = text[:MAX_MATERIAL_CHARS] + "\n\n[... Material wurde gekürzt ...]"
    return name, text, pages


def _from_pdf(uploaded_file: Any) -> tuple[str, int]:
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(uploaded_file.read()))
    parts  = []
    for i, page in enumerate(reader.pages, start=1):
        try:
            t = (page.extract_text() or "").strip()
        except Exception:
            t = "[Extraktion fehlgeschlagen]"
        if t:
            parts.append(f"[Seite {i}]\n{t}")
    return "\n\n".join(parts), len(reader.pages)


def _from_docx(uploaded_file: Any) -> str:
    from docx import Document
    doc = Document(io.BytesIO(uploaded_file.read()))
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
