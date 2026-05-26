"""Módulo de ingestão de dados.

Suporta:
- Upload de PDF (simulado por leitura de bytes + extração opcional)
- Upload de imagens (OCR opcional; texto vazio se OCR indisponível)
- Inserção manual de dados clínicos
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List
import logging

LOGGER = logging.getLogger(__name__)


def read_pdf_text(pdf_path: str) -> str:
    """Extrai texto de um PDF.

    Usa PyMuPDF primeiro (mais robusto em laudos complexos), depois
    pdfplumber e por fim PyPDF2. Em caso de erro, retorna string vazia
    para não interromper o fluxo.
    """
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF não encontrado: {pdf_path}")

    try:
        native_pages = read_pdf_pages_text(pdf_path)
        return "\n".join(native_pages)
    except Exception as exc:  # pragma: no cover - defensive fallback
        LOGGER.warning("Native PDF extraction failed for %s: %s", pdf_path, exc)
        return ""


def read_pdf_pages_text(pdf_path: str) -> List[str]:
    """Extracts text per page using a prioritized strategy.

    The function keeps page order to support per-page OCR fallback in
    higher-level pipelines.
    """
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF não encontrado: {pdf_path}")

    texts = _read_pdf_with_pymupdf(path)
    if _looks_useful_pdf_text(texts):
        return texts

    texts = _read_pdf_with_pdfplumber(path)
    if _looks_useful_pdf_text(texts):
        return texts

    texts = _read_pdf_with_pypdf2(path)
    return texts


def _read_pdf_with_pymupdf(path: Path) -> List[str]:
    try:
        import fitz  # type: ignore
    except Exception:
        return []

    pages: List[str] = []
    with fitz.open(path) as doc:
        for page in doc:
            pages.append((page.get_text("text") or "").strip())
    return pages


def _read_pdf_with_pdfplumber(path: Path) -> List[str]:
    try:
        import pdfplumber  # type: ignore
    except Exception:
        return []

    pages: List[str] = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            pages.append((page.extract_text() or "").strip())
    return pages


def _read_pdf_with_pypdf2(path: Path) -> List[str]:
    try:
        import PyPDF2  # type: ignore
    except Exception:
        return []

    with path.open("rb") as file_obj:
        reader = PyPDF2.PdfReader(file_obj)
        return [(page.extract_text() or "").strip() for page in reader.pages]


def _looks_useful_pdf_text(pages: List[str]) -> bool:
    joined = "\n".join(piece for piece in pages if piece)
    # Heuristic: OCR fallback is preferred when extraction is too short/noisy.
    return len(joined) >= 80


def read_image_text(image_path: str) -> str:
    """Extrai texto de imagem com OCR, quando disponível.

    Requer pytesseract + tesseract instalado no sistema.
    """
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Imagem não encontrada: {image_path}")

    try:
        import pytesseract  # type: ignore
        from PIL import Image  # type: ignore

        return pytesseract.image_to_string(Image.open(path), lang="por")
    except Exception:
        return ""


def ingest_manual_record(
    pet_id: str,
    species: str,
    exam_date: str,
    manual_measurements: List[Dict[str, Any]],
    notes: str = "",
) -> Dict[str, Any]:
    """Constrói um registro a partir de inserção manual."""
    return {
        "pet_id": pet_id,
        "species": species,
        "exam_type": "clinical",
        "exam_date": exam_date,
        "measurements": manual_measurements,
        "notes": notes,
    }



def ingest_pdf_record(pdf_path: str) -> Dict[str, Any]:
    """Backward-compatible helper that ingests a PDF exam record."""
    return ingest_document(pdf_path)

def ingest_document(file_path: str) -> Dict[str, Any]:
    """Ingestão para PDF e imagem com pipeline de layout + OCR.

    Mantém as funções de baixo nível (`read_pdf_text`, `read_image_text`) para
    fallback e utilitários, mas direciona documentos para entendimento de layout
    com OCR por região para preservar a estrutura de leitura.
    """
    from vetinsight.document_pipeline import DocumentIngestionService

    service = DocumentIngestionService()
    return service.ingest_document(file_path)
