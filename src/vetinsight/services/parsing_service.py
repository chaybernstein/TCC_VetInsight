"""Service helpers for parsing clinical records.

This module provides a stable API used by tests and older integrations.
"""

from __future__ import annotations

from typing import Any, Dict

from vetinsight.ingest import ingest_pdf_record


def parse_pdf_record(pdf_path: str) -> Dict[str, Any]:
    """Parse a PDF exam record into a normalized dictionary."""
    return ingest_pdf_record(pdf_path)


def parse_text_record(text: str) -> Dict[str, Any]:
    """Normalize free-text clinical notes into a record payload.

    The structure mirrors the document ingestion shape used elsewhere in the
    project while keeping text-only parsing lightweight.
    """
    cleaned_text = (text or "").strip()
    return {
        "exam_type": "text",
        "raw_text": cleaned_text,
        "notes": cleaned_text,
        "measurements": [],
    }
