from __future__ import annotations

from pathlib import Path
import sys

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from vetinsight.api import app
from vetinsight.document_pipeline import LayoutAwareOCRPipeline
from vetinsight.pdf_lab_parser import detect_lab_layout, parse_pdf_lab_records

from fixtures_pdf_samples import (
    OCR_FALLBACK_REGIONS,
    VETEX_HEMOGRAM_TEXT,
    VETEX_BIOCHEM_TEXT,
)


def test_vetex_detection_by_fixture() -> None:
    assert detect_lab_layout(VETEX_HEMOGRAM_TEXT) == "vetex"
    assert detect_lab_layout(VETEX_BIOCHEM_TEXT) == "vetex"


def test_unknown_lab_returns_empty() -> None:
    assert parse_pdf_lab_records("Exames laboratoriais\nFósforo 4,2 mg/dL", exam_date="2026-01-01") == []


def test_vetex_parser_extracts_hemogram_and_biochem() -> None:
    hemo_records = parse_pdf_lab_records(VETEX_HEMOGRAM_TEXT, exam_date="2026-01-03")
    bio_records = parse_pdf_lab_records(VETEX_BIOCHEM_TEXT, exam_date="2026-01-08")

    assert hemo_records and bio_records
    assert all(r["laboratory"] == "vetex" for r in hemo_records + bio_records)
    assert all("metadata" in r for r in hemo_records + bio_records)

    hemo_analytes = {a["name"]: a for r in hemo_records for a in r["analytes"]}
    assert "Eritrócitos" in hemo_analytes
    assert "Segmentados" in hemo_analytes

    bio_analytes = {a["name"]: a for r in bio_records for a in r["analytes"]}
    assert "ALT" in bio_analytes
    assert "Creatinina" in bio_analytes


def test_pipeline_page_level_ocr_fallback_contract(monkeypatch) -> None:
    pipeline = LayoutAwareOCRPipeline()
    monkeypatch.setattr(
        pipeline,
        "_extract_pdf_native_layout",
        lambda _path: {
            "page_count": 2,
            "page_texts": {1: "portoalegre@vetex.vet.br\nALT/TGP 95 UI/L 7 a 92", 2: ""},
            "document_regions": OCR_FALLBACK_REGIONS[:2],
            "page_metrics": {
                1: {"quality_score": 0.9, "needs_ocr": False},
                2: {"quality_score": 0.21, "needs_ocr": True},
            },
        },
    )
    monkeypatch.setattr(
        pipeline,
        "_extract_pdf_page_with_ocr",
        lambda _path, page_number: (
            OCR_FALLBACK_REGIONS[2]["text"],
            [dict(OCR_FALLBACK_REGIONS[2], page=page_number)],
        ),
    )

    payload = pipeline._extract_pdf_hybrid("fake.pdf")

    assert payload["document_type"] == "pdf_hybrid"
    assert [page["extraction_mode"] for page in payload["extraction_pages"]] == ["native_text", "ocr_fallback"]
    assert any(region["source"] == "ocr" for region in payload["document_regions"])


def test_contract_parse_document_endpoint_payload_shape(monkeypatch, tmp_path: Path) -> None:
    client = TestClient(app)

    monkeypatch.setattr(
        "vetinsight.api.AppConfig",
        lambda: type("DummyConfig", (), {"documents_dir": str(tmp_path), "reference_ranges": {}})(),
    )
    monkeypatch.setattr(
        "vetinsight.api._parse_report",
        lambda *_args, **_kwargs: {
            "pet_id": "PET-CT-1",
            "species": "dog",
            "exam_type": "blood",
            "exam_date": "2026-04-20",
            "measurements": [{"name": "ALT", "value": 85.0, "unit": "U/L"}],
            "notes": "ok",
        },
    )
    monkeypatch.setattr("vetinsight.api.apply_reference_ranges", lambda parsed, _ranges: parsed)
    monkeypatch.setattr("vetinsight.api._persist_record", lambda _record, _config: None)
    monkeypatch.setattr(
        "vetinsight.api.ingest_document",
        lambda _path: {"raw_text": VETEX_HEMOGRAM_TEXT, "document_regions": OCR_FALLBACK_REGIONS, "document_type": "pdf_hybrid"},
    )

    response = client.post(
        "/api/parse-document",
        files={"file": ("exame.pdf", b"%PDF", "application/pdf")},
        data={"pet_id": "PET-CT-1", "species": "dog", "exam_type": "blood", "exam_date": "2026-04-20"},
    )

    payload = response.json()
    assert response.status_code == 200
    assert {"document_type", "document_regions", "stored_document_path", "stored_document_name"}.issubset(payload.keys())


def test_contract_import_pdf_endpoint_payload_shape(monkeypatch, tmp_path: Path) -> None:
    client = TestClient(app)

    monkeypatch.setattr(
        "vetinsight.api._build_store",
        lambda: (
            type("Store", (), {
                "add_pet_records": lambda self, _pet_id, extracted_records: {
                    "tutor": {"id": "T-1"},
                    "pet": {"id": "P-1", "records": extracted_records},
                }
            })(),
            type("Cfg", (), {"documents_dir": str(tmp_path / "petdocs")})(),
        ),
    )
    monkeypatch.setattr(
        "vetinsight.api.ingest_document",
        lambda _path: {"raw_text": VETEX_HEMOGRAM_TEXT, "document_regions": OCR_FALLBACK_REGIONS, "document_type": "pdf_hybrid"},
    )
    monkeypatch.setattr(
        "vetinsight.api.parse_pdf_lab_records",
        lambda _raw, exam_date, document_regions: [
            {
                "examDate": exam_date,
                "panel": "renal",
                "subgroup": "",
                "examType": "Função renal",
                "observations": "",
                "analytes": [{"name": "Creatinina", "value": 3.8, "unit": "mg/dL", "refMin": 0.5, "refMax": 1.4, "note": ""}],
            }
        ],
    )

    response = client.post(
        "/api/pets/P-1/records/import-pdf",
        files={"file": ("exame.pdf", b"%PDF", "application/pdf")},
    )
    payload = response.json()
    assert response.status_code == 200
    assert {
        "importedRecords",
        "importedAnalytes",
        "storedDocumentPath",
        "storedDocumentName",
        "tutor",
        "pet",
    } == set(payload.keys())
