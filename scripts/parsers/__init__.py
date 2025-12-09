"""Parsers module for text extraction from PDFs and HTML."""

from .pdf_parser import (
    extract_text_from_pdf,
    clean_pdf_text,
    extract_sections,
    get_key_content,
)

__all__ = [
    "extract_text_from_pdf",
    "clean_pdf_text",
    "extract_sections",
    "get_key_content",
]
