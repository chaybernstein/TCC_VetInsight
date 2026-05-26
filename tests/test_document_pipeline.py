from vetinsight.document_pipeline import LayoutAwareOCRPipeline
from vetinsight.ingest import ingest_document


def test_pdf_native_layout_first_without_ocr(monkeypatch) -> None:
    pipeline = LayoutAwareOCRPipeline()

    native_payload = {
        "page_count": 2,
        "page_texts": {1: "Hemograma\nHemácias 5,1", 2: "Bioquímica\nALT 45"},
        "document_regions": [
            {
                "label": "native_block",
                "page": 1,
                "bbox": [10, 100, 300, 120],
                "confidence": 1.0,
                "text": "Hemograma",
                "source": "native",
                "column": 0,
                "region_type": "block",
            },
            {
                "label": "native_block",
                "page": 2,
                "bbox": [10, 90, 300, 120],
                "confidence": 1.0,
                "text": "Bioquímica",
                "source": "native",
                "column": 0,
                "region_type": "block",
            },
        ],
        "page_metrics": {
            1: {"quality_score": 0.92, "needs_ocr": False},
            2: {"quality_score": 0.88, "needs_ocr": False},
        },
    }

    monkeypatch.setattr(pipeline, "_extract_pdf_native_layout", lambda _file_path: native_payload)
    monkeypatch.setattr(
        pipeline,
        "_extract_pdf_page_with_ocr",
        lambda _file_path, _page: (_ for _ in ()).throw(AssertionError("OCR não deveria ser chamado")),
    )

    payload = pipeline._extract_pdf_hybrid("fake.pdf")

    assert payload["document_type"] == "pdf_hybrid"
    assert len(payload["document_regions"]) == 2
    assert all(region["source"] == "native" for region in payload["document_regions"])
    assert all(page["extraction_mode"] == "native_text" for page in payload["extraction_pages"])


def test_pdf_uses_ocr_only_for_low_quality_page(monkeypatch) -> None:
    pipeline = LayoutAwareOCRPipeline()

    native_payload = {
        "page_count": 2,
        "page_texts": {1: "Hemograma\nHemácias 5,1", 2: ""},
        "document_regions": [
            {
                "label": "native_block",
                "page": 1,
                "bbox": [10, 100, 300, 120],
                "confidence": 1.0,
                "text": "Hemograma",
                "source": "native",
                "column": 0,
                "region_type": "block",
            }
        ],
        "page_metrics": {
            1: {"quality_score": 0.82, "needs_ocr": False},
            2: {"quality_score": 0.22, "needs_ocr": True},
        },
    }

    monkeypatch.setattr(pipeline, "_extract_pdf_native_layout", lambda _file_path: native_payload)
    monkeypatch.setattr(
        pipeline,
        "_extract_pdf_page_with_ocr",
        lambda _file_path, page: (
            "Leucócitos 12,2" if page == 2 else "",
            [
                {
                    "label": "full_page",
                    "page": page,
                    "bbox": [0, 0, 100, 100],
                    "confidence": 1.0,
                    "text": "Leucócitos 12,2",
                    "source": "ocr",
                    "region_type": "ocr_region",
                }
            ],
        ),
    )

    payload = pipeline._extract_pdf_hybrid("fake.pdf")

    assert len(payload["document_regions"]) == 2
    assert {p["extraction_mode"] for p in payload["extraction_pages"]} == {"native_text", "ocr_fallback"}
    assert any(region["source"] == "ocr" for region in payload["document_regions"])


def test_ingest_document_keeps_public_contract(monkeypatch) -> None:
    monkeypatch.setattr(
        "vetinsight.document_pipeline.DocumentIngestionService.ingest_document",
        lambda _self, _path: {
            "raw_text": "ALT 85 U/L",
            "document_regions": [],
            "document_type": "pdf_hybrid",
            "extraction_pages": [{"page_number": 1, "extraction_mode": "native_text", "quality_score": 0.91}],
        },
    )

    payload = ingest_document("any.pdf")
    assert payload["raw_text"]
    assert "document_regions" in payload
    assert payload["document_type"] == "pdf_hybrid"
