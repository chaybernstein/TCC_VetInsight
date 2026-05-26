"""Backward-compatible services package exports."""

from vetinsight.services.parsing_service import parse_pdf_record, parse_text_record

__all__ = ["parse_pdf_record", "parse_text_record"]
