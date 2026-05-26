"""Pipeline de entendimento documental com estratégia native-layout-first para PDF.

Este módulo prioriza extração nativa orientada a coordenadas para PDFs
(PyMuPDF) e aplica OCR apenas como fallback por página quando a camada de
texto nativa for insuficiente/corrompida. Para imagens rasterizadas, mantém
pipeline de layout + OCR por região.
"""

from __future__ import annotations

from dataclasses import dataclass
import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from vetinsight.ingest import read_image_text, read_pdf_pages_text, read_pdf_text

LOGGER = logging.getLogger(__name__)

LAB_LAYOUT_KEYWORDS: Dict[str, Tuple[str, ...]] = {
    "onco_support": ("onco support", "oncosupport", "hematologia veterinaria"),
    "labsul": ("labsul", "labsul vet", "porto alegre"),
    "bluts": ("bluts", "blut's", "blutsvet"),
}


@dataclass
class DocumentClassifier:
    """Classifica documentos de entrada para definir a estratégia de extração."""

    def classify(self, file_path: str) -> str:
        path = Path(file_path)
        suffix = path.suffix.lower()

        if suffix in {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}:
            return "image"

        if suffix == ".pdf":
            return "pdf_hybrid"

        raise ValueError(f"Formato não suportado: {suffix}")


@dataclass
class LayoutAwareOCRPipeline:
    """Executa extração híbrida para PDFs e imagens.

    PDF: native-layout-first com OCR fallback por página.
    Imagem: OCR por página completa.
    """

    def extract(self, file_path: str) -> Dict[str, Any]:
        path = Path(file_path)
        if path.suffix.lower() == ".pdf":
            return self._extract_pdf_hybrid(file_path)

        try:
            page_images = self._load_pages(file_path)
            collected_regions: List[Dict[str, Any]] = []
            text_blocks: List[str] = []

            for page_number, image in enumerate(page_images, start=1):
                preprocessed = self._preprocess_image(image)

                h, w = preprocessed.shape[:2]
                layout_regions = [{"label": "full_page", "bbox": [0, 0, w, h], "confidence": 1.0}]

                region_texts = self._ocr_regions(preprocessed, layout_regions, page_number=page_number)
                reading_order = self._sort_regions_reading_order(region_texts)
                collected_regions.extend(reading_order)
                text_blocks.extend(r["text"] for r in reading_order if r.get("text"))

            reconstructed_text = "\n".join(text_blocks)

            return {
                "raw_text": reconstructed_text,
                "document_regions": collected_regions,
                "document_type": "layout_ocr",
            }
        except RuntimeError:
            fallback_text = read_pdf_text(file_path)
            return {
                "raw_text": fallback_text,
                "document_regions": [],
                "document_type": "layout_ocr_fallback",
            }

    def _extract_pdf_hybrid(self, file_path: str) -> Dict[str, Any]:
        native_payload = self._extract_pdf_native_layout(file_path)
        pages_meta = native_payload["page_metrics"]
        native_page_texts = native_payload["page_texts"]
        page_count = native_payload["page_count"]

        if page_count == 0:
            pages = read_pdf_pages_text(file_path)
            return {
                "raw_text": "\n".join(page.strip() for page in pages if page.strip()),
                "document_regions": [],
                "document_type": "pdf_hybrid",
                "extraction_pages": [],
                "layout_template": "unknown",
            }

        collected_regions: List[Dict[str, Any]] = []
        page_texts: List[str] = []
        extraction_pages: List[Dict[str, Any]] = []

        for page_number in range(1, page_count + 1):
            metric = pages_meta.get(page_number, {"quality_score": 0.0})
            should_ocr = metric.get("needs_ocr", True)
            quality = float(metric.get("quality_score", 0.0))

            if should_ocr:
                LOGGER.info("Applying OCR fallback to PDF page %s (quality=%.2f)", page_number, quality)
                page_text, regions = self._extract_pdf_page_with_ocr(file_path, page_number)
                collected_regions.extend(regions)
                if page_text.strip():
                    page_texts.append(page_text.strip())
                extraction_pages.append(
                    {
                        "page_number": page_number,
                        "extraction_mode": "ocr_fallback",
                        "quality_score": quality,
                    }
                )
            else:
                native_regions = [
                    region
                    for region in native_payload["document_regions"]
                    if int(region.get("page", 0)) == page_number
                ]
                collected_regions.extend(native_regions)
                page_text = native_page_texts.get(page_number, "")
                if page_text.strip():
                    page_texts.append(page_text.strip())
                extraction_pages.append(
                    {
                        "page_number": page_number,
                        "extraction_mode": "native_text",
                        "quality_score": quality,
                    }
                )

        raw_text = "\n\n".join(chunk for chunk in page_texts if chunk.strip())
        template = self._detect_lab_template(raw_text, regions=collected_regions)
        return {
            "raw_text": raw_text,
            "document_regions": self._sort_regions_reading_order(collected_regions),
            "document_type": "pdf_hybrid",
            "extraction_pages": extraction_pages,
            "layout_template": template,
        }

    def _extract_pdf_native_layout(self, file_path: str) -> Dict[str, Any]:
        try:
            import fitz  # type: ignore
        except Exception:
            pages = read_pdf_pages_text(file_path)
            return {
                "page_count": len(pages),
                "page_texts": {i: text for i, text in enumerate(pages, start=1)},
                "document_regions": [
                    {
                        "label": "native_text",
                        "page": page_idx,
                        "bbox": [0, 0, 0, 0],
                        "confidence": 1.0,
                        "text": text.strip(),
                        "source": "native",
                        "region_type": "page_text",
                    }
                    for page_idx, text in enumerate(pages, start=1)
                    if text.strip()
                ],
                "page_metrics": {
                    i: self._assess_native_text_quality(text=text, word_count=len(text.split()), block_count=1)
                    for i, text in enumerate(pages, start=1)
                },
            }

        with fitz.open(file_path) as doc:
            header_footer_rules = self._estimate_header_footer_regions(doc)
            page_regions: List[Dict[str, Any]] = []
            page_texts: Dict[int, str] = {}
            page_metrics: Dict[int, Dict[str, Any]] = {}

            for page_number, page in enumerate(doc, start=1):
                page_dict = page.get_text("dict") or {}
                blocks = page_dict.get("blocks", [])
                words = page.get_text("words") or []
                width = float(page.rect.width)
                height = float(page.rect.height)

                native_regions = self._regions_from_native_blocks(
                    blocks=blocks,
                    page_number=page_number,
                    page_width=width,
                    page_height=height,
                    header_footer_rules=header_footer_rules,
                )
                ordered = self._sort_regions_reading_order(native_regions)
                page_regions.extend(ordered)
                page_text = "\n".join(region["text"] for region in ordered if region.get("text"))
                page_texts[page_number] = page_text

                page_metrics[page_number] = self._assess_native_text_quality(
                    text=page_text,
                    word_count=len(words),
                    block_count=len(blocks),
                    page_width=width,
                    page_height=height,
                )

            return {
                "page_count": len(doc),
                "page_texts": page_texts,
                "document_regions": page_regions,
                "page_metrics": page_metrics,
            }

    def _extract_pdf_page_with_ocr(self, file_path: str, page_number: int) -> Tuple[str, List[Dict[str, Any]]]:
        page_image = self._render_pdf_page(file_path, page_number)
        if page_image is None:
            return "", []
        return self._extract_page_with_layout_ocr(page_image, page_number)

    def _render_pdf_page(self, file_path: str, page_number: int) -> Optional[np.ndarray]:
        try:
            import fitz  # type: ignore

            with fitz.open(file_path) as doc:
                if page_number < 1 or page_number > len(doc):
                    return None
                page = doc[page_number - 1]
                matrix = fitz.Matrix(2.0, 2.0)
                pix = page.get_pixmap(matrix=matrix, alpha=False)
                array = np.frombuffer(pix.samples, dtype=np.uint8)
                return array.reshape(pix.height, pix.width, pix.n)
        except Exception as exc:
            LOGGER.warning("Failed to render PDF page %s for OCR fallback: %s", page_number, exc)
            return None

    def _estimate_header_footer_regions(self, doc: Any) -> Dict[int, Tuple[float, float]]:
        if len(doc) < 2:
            return {}

        top_lines: Dict[str, int] = {}
        bottom_lines: Dict[str, int] = {}

        for page in doc:
            rect = page.rect
            blocks = (page.get_text("dict") or {}).get("blocks", [])
            top_threshold = rect.height * 0.12
            bottom_threshold = rect.height * 0.88
            for block in blocks:
                if block.get("type", 0) != 0:
                    continue
                text = self._block_text(block)
                if not text:
                    continue
                y0 = float(block.get("bbox", [0, 0, 0, 0])[1])
                y1 = float(block.get("bbox", [0, 0, 0, 0])[3])
                norm = self._normalize_noise_key(text)
                if y1 <= top_threshold:
                    top_lines[norm] = top_lines.get(norm, 0) + 1
                elif y0 >= bottom_threshold:
                    bottom_lines[norm] = bottom_lines.get(norm, 0) + 1

        repeated_top = {line for line, count in top_lines.items() if count >= max(2, len(doc) // 2)}
        repeated_bottom = {line for line, count in bottom_lines.items() if count >= max(2, len(doc) // 2)}

        rules: Dict[int, Tuple[float, float]] = {}
        for page_number, page in enumerate(doc, start=1):
            rect = page.rect
            top_cut = 0.0
            bottom_cut = rect.height
            blocks = (page.get_text("dict") or {}).get("blocks", [])
            for block in blocks:
                text = self._block_text(block)
                if not text:
                    continue
                norm = self._normalize_noise_key(text)
                y0 = float(block.get("bbox", [0, 0, 0, 0])[1])
                y1 = float(block.get("bbox", [0, 0, 0, 0])[3])
                if norm in repeated_top:
                    top_cut = max(top_cut, y1)
                if norm in repeated_bottom:
                    bottom_cut = min(bottom_cut, y0)
            if top_cut > 0.0 or bottom_cut < rect.height:
                rules[page_number] = (top_cut, bottom_cut)
        return rules

    def _regions_from_native_blocks(
        self,
        blocks: List[Dict[str, Any]],
        page_number: int,
        page_width: float,
        page_height: float,
        header_footer_rules: Dict[int, Tuple[float, float]],
    ) -> List[Dict[str, Any]]:
        filtered_blocks: List[Dict[str, Any]] = []
        top_cut, bottom_cut = header_footer_rules.get(page_number, (0.0, page_height))

        for block in blocks:
            if block.get("type", 0) != 0:
                continue
            text = self._block_text(block)
            if not text:
                continue
            bbox = [float(v) for v in block.get("bbox", [0, 0, 0, 0])]
            y0, y1 = bbox[1], bbox[3]
            if y1 <= top_cut or y0 >= bottom_cut:
                continue
            filtered_blocks.append({"text": text, "bbox": bbox})

        column_split = self._detect_column_split(filtered_blocks, page_width)
        regions: List[Dict[str, Any]] = []
        for block in filtered_blocks:
            x0, y0, x1, y1 = block["bbox"]
            column = 0 if x0 < column_split else 1
            regions.append(
                {
                    "label": "native_block",
                    "page": page_number,
                    "bbox": [int(x0), int(y0), int(x1), int(y1)],
                    "confidence": 1.0,
                    "text": block["text"],
                    "source": "native",
                    "column": column,
                    "region_type": "block",
                }
            )
        return regions

    @staticmethod
    def _block_text(block: Dict[str, Any]) -> str:
        lines = block.get("lines", [])
        chunks: List[str] = []
        for line in lines:
            spans = line.get("spans", [])
            text = "".join(span.get("text", "") for span in spans)
            compact = re.sub(r"\s+", " ", text).strip()
            if compact:
                chunks.append(compact)
        return "\n".join(chunks).strip()

    @staticmethod
    def _normalize_noise_key(text: str) -> str:
        lowered = re.sub(r"\d+", "#", text.lower())
        lowered = re.sub(r"\s+", " ", lowered)
        return lowered.strip()

    def _detect_column_split(self, blocks: List[Dict[str, Any]], page_width: float) -> float:
        if len(blocks) < 4:
            return page_width
        x_positions = sorted(float(block["bbox"][0]) for block in blocks)
        gaps = [(x_positions[i + 1] - x_positions[i], i) for i in range(len(x_positions) - 1)]
        if not gaps:
            return page_width
        largest_gap, idx = max(gaps, key=lambda item: item[0])
        if largest_gap < page_width * 0.18:
            return page_width
        split = (x_positions[idx] + x_positions[idx + 1]) / 2.0
        if split < page_width * 0.25 or split > page_width * 0.75:
            return page_width
        return split

    def _assess_native_text_quality(
        self,
        text: str,
        word_count: int,
        block_count: int,
        page_width: float = 1000.0,
        page_height: float = 1400.0,
    ) -> Dict[str, Any]:
        normalized = (text or "").strip()
        chars = len(normalized)
        alpha_chars = len(re.findall(r"[A-Za-zÀ-ÿ]", normalized))
        alpha_ratio = alpha_chars / max(chars, 1)
        page_area = max(page_width * page_height, 1.0)
        density = word_count / page_area * 100000

        lines = [line.strip() for line in normalized.splitlines() if line.strip()]
        duplicate_ratio = 0.0
        if lines:
            unique = len(set(self._normalize_noise_key(line) for line in lines))
            duplicate_ratio = 1.0 - (unique / len(lines))

        score = 0.0
        score += min(chars / 500.0, 1.0) * 0.35
        score += min(word_count / 120.0, 1.0) * 0.2
        score += min(block_count / 30.0, 1.0) * 0.15
        score += min(density / 3.0, 1.0) * 0.1
        score += min(alpha_ratio / 0.6, 1.0) * 0.2
        score -= min(duplicate_ratio, 0.7) * 0.2
        score = max(0.0, min(1.0, score))

        has_noise = bool(re.search(r"[\x00-\x08\x0B\x0C\x0E-\x1F]", normalized))
        needs_ocr = chars < 70 or alpha_ratio < 0.35 or has_noise or score < 0.45 or block_count == 0

        return {
            "quality_score": round(score, 4),
            "char_count": chars,
            "word_count": word_count,
            "alpha_ratio": round(alpha_ratio, 4),
            "block_count": block_count,
            "duplicate_ratio": round(duplicate_ratio, 4),
            "needs_ocr": needs_ocr,
        }

    def _detect_lab_template(self, raw_text: str, regions: List[Dict[str, Any]]) -> str:
        source = raw_text or "\n".join(str(region.get("text", "")) for region in regions)
        normalized = source.lower()
        for template, tokens in LAB_LAYOUT_KEYWORDS.items():
            if any(token in normalized for token in tokens):
                return template
        return "generic" if source.strip() else "unknown"

    def _extract_page_with_layout_ocr(self, page_image: np.ndarray, page_number: int) -> Tuple[str, List[Dict[str, Any]]]:
        preprocessed = self._preprocess_image(page_image)
        h, w = preprocessed.shape[:2]
        layout_regions = [{"label": "full_page", "bbox": [0, 0, w, h], "confidence": 1.0}]

        region_texts = self._ocr_regions(preprocessed, layout_regions, page_number=page_number)
        reading_order = self._sort_regions_reading_order(region_texts)
        for region in reading_order:
            region["source"] = "ocr"
            region["region_type"] = "ocr_region"
        text = "\n".join(r["text"] for r in reading_order if r.get("text"))
        return text, reading_order

    def _load_pages(self, file_path: str) -> List[np.ndarray]:
        path = Path(file_path)
        if path.suffix.lower() == ".pdf":
            raise RuntimeError("Rasterização completa de PDF desativada; use fallback por página")

        try:
            import cv2  # type: ignore

            image = cv2.imread(str(path))
            if image is None:
                raise ValueError(f"Falha ao abrir imagem: {file_path}")
            return [image]
        except Exception:
            from PIL import Image  # type: ignore

            return [np.array(Image.open(path).convert("RGB"))]

    def _preprocess_image(self, image: np.ndarray) -> np.ndarray:
        try:
            import cv2  # type: ignore

            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image
            denoised = cv2.fastNlMeansDenoising(gray, None, h=15)
            thresh = cv2.adaptiveThreshold(
                denoised,
                255,
                cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY,
                35,
                11,
            )
            return self._deskew_with_cv2(thresh)
        except Exception:
            if image.ndim == 3:
                gray = np.mean(image, axis=2).astype(np.uint8)
            else:
                gray = image.astype(np.uint8)
            return (gray > 170).astype(np.uint8) * 255

    def _deskew_with_cv2(self, image: np.ndarray) -> np.ndarray:
        try:
            import cv2  # type: ignore

            coords = np.column_stack(np.where(image < 255))
            if coords.size == 0:
                return image

            angle = cv2.minAreaRect(coords)[-1]
            angle = -(90 + angle) if angle < -45 else -angle
            h, w = image.shape[:2]
            center = (w // 2, h // 2)
            matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
            return cv2.warpAffine(
                image,
                matrix,
                (w, h),
                flags=cv2.INTER_CUBIC,
                borderMode=cv2.BORDER_REPLICATE,
            )
        except Exception:
            return image

    def _ocr_regions(self, image: np.ndarray, regions: List[Dict[str, Any]], page_number: int = 1) -> List[Dict[str, Any]]:
        extracted: List[Dict[str, Any]] = []
        for region in regions:
            x1, y1, x2, y2 = self._safe_bbox(region["bbox"], image.shape)
            crop = image[y1:y2, x1:x2]
            text = self._run_ocr(crop)
            extracted.append({**region, "page": page_number, "bbox": [x1, y1, x2, y2], "text": text.strip()})
        return extracted

    def _run_ocr(self, crop: np.ndarray) -> str:
        try:
            from paddleocr import PaddleOCR  # type: ignore

            ocr = PaddleOCR(use_angle_cls=True, lang="pt", show_log=False)
            result = ocr.ocr(crop, cls=True)
            lines = []
            for block in result or []:
                for line in block or []:
                    lines.append(line[1][0])
            return " ".join(lines)
        except Exception:
            from tempfile import NamedTemporaryFile

            try:
                import cv2  # type: ignore

                with NamedTemporaryFile(suffix=".png") as tmp:
                    cv2.imwrite(tmp.name, crop)
                    return read_image_text(tmp.name)
            except Exception:
                return ""

    @staticmethod
    def _safe_bbox(bbox: List[int], image_shape: Tuple[int, ...]) -> Tuple[int, int, int, int]:
        h, w = image_shape[:2]
        x1, y1, x2, y2 = bbox
        x1 = max(0, min(x1, w - 1))
        x2 = max(x1 + 1, min(x2, w))
        y1 = max(0, min(y1, h - 1))
        y2 = max(y1 + 1, min(y2, h))
        return x1, y1, x2, y2

    @staticmethod
    def _sort_regions_reading_order(regions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        def _key(region: Dict[str, Any]) -> Tuple[int, int, float, int]:
            bbox = region.get("bbox", [0, 0, 0, 0])
            col = int(region.get("column", 0))
            return (int(region.get("page", 0)), col, bbox[1] // 18, bbox[0])

        return sorted(regions, key=_key)


class DocumentIngestionService:
    """Orquestra classificação e extração para PDFs/imagens."""

    def __init__(
        self,
        classifier: Optional[DocumentClassifier] = None,
        ocr_pipeline: Optional[LayoutAwareOCRPipeline] = None,
    ) -> None:
        self.classifier = classifier or DocumentClassifier()
        self.ocr_pipeline = ocr_pipeline or LayoutAwareOCRPipeline()

    def ingest_document(self, file_path: str) -> Dict[str, Any]:
        doc_type = self.classifier.classify(file_path)

        if doc_type in {"pdf_hybrid", "image"}:
            result = self.ocr_pipeline.extract(file_path)
            result["document_type"] = doc_type
            return result

        raise ValueError(f"Tipo de documento não suportado: {doc_type}")
