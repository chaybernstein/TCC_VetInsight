from pathlib import Path
import sys

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from vetinsight.api import app


def test_parse_document_endpoint_compatible_with_new_pdf_metadata(monkeypatch, tmp_path: Path) -> None:
    client = TestClient(app)

    monkeypatch.setattr(
        "vetinsight.api.AppConfig",
        lambda: type("DummyConfig", (), {"documents_dir": str(tmp_path), "reference_ranges": {}})(),
    )
    monkeypatch.setattr(
        "vetinsight.api._parse_report",
        lambda raw_text, **_kwargs: {
            "pet_id": "PET-1",
            "species": "dog",
            "exam_type": "blood",
            "exam_date": "2026-04-20",
            "measurements": [{"name": "ALT", "value": 45.0, "unit": "U/L"}],
            "notes": raw_text,
        },
    )
    monkeypatch.setattr("vetinsight.api.apply_reference_ranges", lambda parsed, _ranges: parsed)
    monkeypatch.setattr("vetinsight.api._persist_record", lambda _record, _config: None)
    monkeypatch.setattr(
        "vetinsight.api.ingest_document",
        lambda _path: {
            "raw_text": "ALT 45 U/L",
            "document_regions": [{"page": 1, "text": "ALT 45", "source": "native"}],
            "document_type": "pdf_hybrid",
            "extraction_pages": [{"page_number": 1, "extraction_mode": "native_text", "quality_score": 0.9}],
        },
    )

    response = client.post(
        "/api/parse-document",
        files={"file": ("exame.pdf", b"%PDF-1.4 fake", "application/pdf")},
        data={
            "pet_id": "PET-1",
            "species": "dog",
            "exam_type": "blood",
            "exam_date": "2026-04-20",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["document_type"] == "pdf_hybrid"
    assert payload["document_regions"][0]["source"] == "native"


