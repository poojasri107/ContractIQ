"""
services/pdf_service.py
-------------------------
Extracts plain text from an uploaded PDF contract using PyMuPDF (fitz).
"""

import fitz  # PyMuPDF


def extract_text_from_pdf(file_path, max_chars=120000):
    """
    Reads every page of the PDF and returns the concatenated text.
    The output is trimmed to `max_chars` to keep LLM prompts within
    reasonable context-window limits.

    Returns: (text, page_count)
    """
    text_parts = []
    page_count = 0

    with fitz.open(file_path) as doc:
        page_count = doc.page_count
        for page in doc:
            text_parts.append(page.get_text("text"))

    full_text = "\n".join(text_parts).strip()

    if not full_text:
        raise ValueError(
            "No extractable text was found in this PDF. "
            "It may be a scanned image without OCR text."
        )

    if len(full_text) > max_chars:
        full_text = full_text[:max_chars] + "\n...[truncated for analysis]..."

    return full_text, page_count
