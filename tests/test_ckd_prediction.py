from pathlib import Path
import sys

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from vetinsight.api import app
from vetinsight.config import AppConfig
from vetinsight.data_store import DataStore
from vetinsight.services.ckd_prediction import CkdFeatureService


def test_ckd_feature_builder_maps_latest_values() -> None:
    service = CkdFeatureService()
    built = service.build([
        {"id": "REC1", "examDate": "2026-04-20", "analytes": [{"name": "Creatinina", "value": 2.4, "unit": "mg/dL"}]},
        {"id": "REC2", "examDate": "2026-04-22", "analytes": [{"name": "Ureia", "value": 70.0, "unit": "mg/dL"}]},
    ])
    assert built.features["creatinine"] == 2.4
    assert built.features["urea"] == 70.0
    assert "sdma" in built.missing_features


def test_ckd_prediction_requires_feline_species() -> None:
    client = TestClient(app)
    response = client.post("/api/patients/PET001/predictions/ckd")
    assert response.status_code == 422


def test_ckd_prediction_returns_missing_features_for_feline() -> None:
    client = TestClient(app)
    response = client.post("/api/patients/PET002/predictions/ckd")
    assert response.status_code == 200
    payload = response.json()
    assert payload["species"] == "feline"
    assert payload["missingFeatures"]
    assert payload["riskLevel"] is None


def test_ckd_prediction_success(monkeypatch) -> None:
    client = TestClient(app)

    monkeypatch.setattr("vetinsight.api.CkdFeatureService.build", lambda self, records: type("R", (), {"features": {"creatinine": 2.0, "urea": 60.0, "sdma": 15.0, "phosphorus": 6.0}, "used_exams": [], "missing_features": []})())
    monkeypatch.setattr("vetinsight.api.CkdModelClient.predict", lambda self, features: {"riskScore": 0.8, "riskLevel": "high", "modelType": "feline_ckd", "modelVersion": "1.0.0", "predictionDate": "2026-04-28T10:30:00"})

    response = client.post("/api/patients/PET002/predictions/ckd")
    assert response.status_code == 200
    assert response.json()["riskLevel"] == "high"


def test_ckd_prediction_model_error(monkeypatch) -> None:
    client = TestClient(app)

    monkeypatch.setattr("vetinsight.api.CkdFeatureService.build", lambda self, records: type("R", (), {"features": {"creatinine": 2.0, "urea": 60.0, "sdma": 15.0, "phosphorus": 6.0}, "used_exams": [], "missing_features": []})())

    def _raise(_self, _features):
        raise RuntimeError("model down")

    monkeypatch.setattr("vetinsight.api.CkdModelClient.predict", _raise)

    response = client.post("/api/patients/PET002/predictions/ckd")
    assert response.status_code == 503


def test_ckd_seed_patient_has_all_required_features() -> None:
    config = AppConfig()
    store = DataStore(csv_path=config.csv_path, sqlite_path=config.sqlite_path)
    store.seed_ckd_test_dataset()

    history = store.get_pet_history("CKDPET01")
    assert history is not None
    records = history["pet"]["records"]
    assert len(records) == 5

    built = CkdFeatureService().build(records)
    assert built.missing_features == []
    assert "creatinine" in built.features
    assert "urea" in built.features
    assert "sdma" in built.features
    assert "phosphorus" in built.features
