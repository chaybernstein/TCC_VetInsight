from __future__ import annotations

from pathlib import Path
import sys

import pandas as pd
import sqlite3
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from vetinsight.api import app
from vetinsight.config import AppConfig
from vetinsight.data_store import DataStore
from vetinsight.pdf_lab_parser import parse_pdf_lab_records


def _configure_temp_store(monkeypatch, tmp_path: Path) -> tuple[Path, Path]:
    csv_path = tmp_path / "records.csv"
    sqlite_path = tmp_path / "vetinsight.db"
    documents_dir = tmp_path / "documents"

    def build_store():
        config = AppConfig(csv_path=str(csv_path), sqlite_path=str(sqlite_path), documents_dir=str(documents_dir))
        return DataStore(csv_path=config.csv_path, sqlite_path=config.sqlite_path), config

    monkeypatch.setattr("vetinsight.api._build_store", build_store)
    return csv_path, sqlite_path


def test_manual_registration_and_record_persist_via_api(monkeypatch, tmp_path: Path) -> None:
    csv_path, sqlite_path = _configure_temp_store(monkeypatch, tmp_path)
    client = TestClient(app)

    create_tutor_response = client.post(
        "/api/tutors",
        json={
            "tutor": {
                "name": "Ana Souza",
                "documentId": "12345678900",
                "phone": "(11) 99999-0000",
                "email": "ana@example.com",
                "address": "Rua A, 100",
                "notes": "Contato preferencial por WhatsApp",
            },
            "pet": {
                "name": "Luna",
                "species": "Canino",
                "breed": "SRD",
                "sex": "Fêmea",
                "birthDate": "2022-01-10",
                "ageLabel": "4 anos",
                "weight": 12.4,
                "coat": "Curta",
                "microchip": "900100000000001",
                "notes": "Sem comorbidades",
            },
        },
    )
    assert create_tutor_response.status_code == 200
    created = create_tutor_response.json()
    tutor_id = created["tutor"]["id"]
    pet_id = created["pet"]["id"]

    add_pet_response = client.post(
        f"/api/tutors/{tutor_id}/pets",
        json={
            "name": "Nina",
            "species": "Felino",
            "breed": "SRD",
            "sex": "Fêmea",
            "birthDate": "2023-05-12",
            "ageLabel": "2 anos",
            "weight": 4.1,
            "coat": "Preta",
            "microchip": "900100000000002",
            "notes": "Nova paciente",
        },
    )
    assert add_pet_response.status_code == 200
    assert any(pet["name"] == "Nina" for pet in add_pet_response.json()["tutor"]["pets"])

    add_record_response = client.post(
        f"/api/pets/{pet_id}/records",
        json={
            "examDate": "2026-03-19",
            "panel": "renal",
            "subgroup": "",
            "examType": "Função renal",
            "observations": "Coleta manual pela UI",
            "analytes": [
                {
                    "name": "Creatinina",
                    "value": 1.6,
                    "unit": "mg/dL",
                    "refMin": 0.5,
                    "refMax": 1.5,
                    "note": "levemente alta",
                }
            ],
        },
    )
    assert add_record_response.status_code == 200
    history_payload = add_record_response.json()
    assert history_payload["pet"]["id"] == pet_id
    assert history_payload["pet"]["records"][0]["examDate"] == "2026-03-19"

    history_response = client.get(f"/api/pets/{pet_id}/history")
    assert history_response.status_code == 200
    assert history_response.json()["pet"]["records"][0]["analytes"][0]["name"] == "Creatinina"

    dataframe = pd.read_csv(csv_path)
    assert "Creatinina" in dataframe["name"].tolist()

    persisted_store = DataStore(csv_path=str(csv_path), sqlite_path=str(sqlite_path))
    persisted_tutor = next(item for item in persisted_store.list_tutors_with_pets() if item["id"] == tutor_id)
    assert any(pet["id"] == pet_id for pet in persisted_tutor["pets"])


def test_update_and_delete_endpoints_cascade_children(monkeypatch, tmp_path: Path) -> None:
    csv_path, sqlite_path = _configure_temp_store(monkeypatch, tmp_path)
    client = TestClient(app)

    create_tutor_response = client.post(
        "/api/tutors",
        json={
            "tutor": {
                "name": "João Pereira",
                "documentId": "DOC-001",
                "phone": "(31) 90000-1234",
                "email": "joao@example.com",
                "address": "Rua Central, 10",
                "notes": "Tutor inicial",
            },
            "pet": {
                "name": "Bob",
                "species": "Canino",
                "breed": "SRD",
                "sex": "Macho",
                "birthDate": "2021-02-11",
                "ageLabel": "5 anos",
                "weight": 18.7,
                "coat": "Caramelo",
                "microchip": "900100000000010",
                "notes": "Paciente ativo",
            },
        },
    )
    payload = create_tutor_response.json()
    tutor_id = payload["tutor"]["id"]
    pet_id = payload["pet"]["id"]

    add_record_response = client.post(
        f"/api/pets/{pet_id}/records",
        json={
            "examDate": "2026-03-20",
            "panel": "renal",
            "subgroup": "",
            "examType": "Função renal",
            "observations": "Primeiro exame",
            "analytes": [
                {"name": "Creatinina", "value": 1.4, "unit": "mg/dL", "refMin": 0.5, "refMax": 1.5, "note": "normal"},
                {"name": "Ureia", "value": 55.0, "unit": "mg/dL", "refMin": 21.0, "refMax": 60.0, "note": "normal"},
            ],
        },
    )
    record_id = add_record_response.json()["pet"]["records"][0]["id"]

    update_tutor_response = client.put(
        f"/api/tutors/{tutor_id}",
        json={
            "name": "João Pedro Pereira",
            "documentId": "DOC-001-A",
            "phone": "(31) 90000-9999",
            "email": "joaopedro@example.com",
            "address": "Rua Atualizada, 20",
            "notes": "Tutor atualizado",
        },
    )
    assert update_tutor_response.status_code == 200
    assert update_tutor_response.json()["tutor"]["name"] == "João Pedro Pereira"

    update_pet_response = client.put(
        f"/api/pets/{pet_id}",
        json={
            "name": "Bob Jr.",
            "species": "Canino",
            "breed": "Labrador",
            "sex": "Macho",
            "birthDate": "2021-02-11",
            "ageLabel": "5 anos",
            "weight": 19.2,
            "coat": "Dourado",
            "microchip": "900100000000010",
            "notes": "Pet atualizado",
        },
    )
    assert update_pet_response.status_code == 200
    assert update_pet_response.json()["pet"]["name"] == "Bob Jr."

    update_record_response = client.put(
        f"/api/pets/{pet_id}/records/{record_id}",
        json={
            "examDate": "2026-03-21",
            "panel": "hepatica",
            "subgroup": "",
            "examType": "Perfil hepático",
            "observations": "Registro atualizado",
            "analytes": [
                {"name": "ALT", "value": 92.0, "unit": "U/L", "refMin": 10.0, "refMax": 88.0, "note": "alto"},
            ],
        },
    )
    assert update_record_response.status_code == 200
    history_after_update = update_record_response.json()
    assert history_after_update["pet"]["records"][0]["examType"] == "Perfil hepático"
    assert history_after_update["pet"]["records"][0]["analytes"][0]["name"] == "ALT"

    delete_record_response = client.delete(f"/api/pets/{pet_id}/records/{record_id}")
    assert delete_record_response.status_code == 200
    assert delete_record_response.json()["pet"]["records"] == []

    with sqlite3.connect(sqlite_path) as conn:
        remaining_analytes = conn.execute("SELECT COUNT(*) FROM record_analytes WHERE record_id = ?", (record_id,)).fetchone()[0]
    assert remaining_analytes == 0

    second_record_response = client.post(
        f"/api/pets/{pet_id}/records",
        json={
            "examDate": "2026-03-22",
            "panel": "renal",
            "subgroup": "",
            "examType": "Função renal",
            "observations": "Registro para testar cascata",
            "analytes": [
                {"name": "Creatinina", "value": 1.8, "unit": "mg/dL", "refMin": 0.5, "refMax": 1.5, "note": "alto"},
            ],
        },
    )
    second_record_id = second_record_response.json()["pet"]["records"][0]["id"]

    delete_pet_response = client.delete(f"/api/pets/{pet_id}")
    assert delete_pet_response.status_code == 200
    assert delete_pet_response.json()["deleted"] is True

    with sqlite3.connect(sqlite_path) as conn:
        pet_exists = conn.execute("SELECT COUNT(*) FROM pets WHERE id = ?", (pet_id,)).fetchone()[0]
        pet_records = conn.execute("SELECT COUNT(*) FROM pet_records WHERE pet_id = ?", (pet_id,)).fetchone()[0]
        pet_analytes = conn.execute(
            "SELECT COUNT(*) FROM record_analytes WHERE record_id = ?",
            (second_record_id,),
        ).fetchone()[0]
    assert pet_exists == 0
    assert pet_records == 0
    assert pet_analytes == 0

    add_pet_response = client.post(
        f"/api/tutors/{tutor_id}/pets",
        json={
            "name": "Lola",
            "species": "Felino",
            "breed": "SRD",
            "sex": "Fêmea",
            "birthDate": "2024-04-01",
            "ageLabel": "2 anos",
            "weight": 4.0,
            "coat": "Cinza",
            "microchip": "900100000000011",
            "notes": "Novo pet para cascata do tutor",
        },
    )
    new_pet_id = add_pet_response.json()["pet"]["id"]
    client.post(
        f"/api/pets/{new_pet_id}/records",
        json={
            "examDate": "2026-03-22",
            "panel": "glicemia",
            "subgroup": "",
            "examType": "Glicemia",
            "observations": "",
            "analytes": [
                {"name": "Glicose", "value": 99.0, "unit": "mg/dL", "refMin": 70.0, "refMax": 150.0, "note": "normal"},
            ],
        },
    )

    delete_tutor_response = client.delete(f"/api/tutors/{tutor_id}")
    assert delete_tutor_response.status_code == 200
    assert delete_tutor_response.json() == {"deleted": True, "tutorId": tutor_id}

    with sqlite3.connect(sqlite_path) as conn:
        tutor_exists = conn.execute("SELECT COUNT(*) FROM tutors WHERE id = ?", (tutor_id,)).fetchone()[0]
        orphan_pets = conn.execute("SELECT COUNT(*) FROM pets WHERE tutor_id = ?", (tutor_id,)).fetchone()[0]
        orphan_records = conn.execute(
            """
            SELECT COUNT(*)
            FROM pet_records pr
            JOIN pets p ON p.id = pr.pet_id
            WHERE p.tutor_id = ?
            """,
            (tutor_id,),
        ).fetchone()[0]
    assert tutor_exists == 0
    assert orphan_pets == 0
    assert orphan_records == 0

    dataframe = pd.read_csv(csv_path)
    assert new_pet_id not in dataframe["pet_id"].astype(str).tolist()


def test_delete_records_from_same_day_keeps_history_consistent(monkeypatch, tmp_path: Path) -> None:
    _configure_temp_store(monkeypatch, tmp_path)
    client = TestClient(app)

    create_tutor_response = client.post(
        "/api/tutors",
        json={
            "tutor": {
                "name": "Clara Mendes",
                "documentId": "DOC-777",
                "phone": "(21) 98888-7777",
                "email": "clara@example.com",
                "address": "Av. Brasil, 700",
                "notes": "Caso para regressão",
            },
            "pet": {
                "name": "Thor",
                "species": "Canino",
                "breed": "Border Collie",
                "sex": "Macho",
                "birthDate": "2021-08-05",
                "ageLabel": "4 anos",
                "weight": 16.2,
                "coat": "Preto e branco",
                "microchip": "900100000000077",
                "notes": "Paciente importado de laboratório",
            },
        },
    )
    assert create_tutor_response.status_code == 200
    pet_id = create_tutor_response.json()["pet"]["id"]

    record_ids = []
    for exam_type, analyte_name in [
        ("Eritrograma", "Hemácias"),
        ("Leucograma", "Leucócitos"),
        ("Função renal", "Creatinina"),
    ]:
        add_record_response = client.post(
            f"/api/pets/{pet_id}/records",
            json={
                "examDate": "2026-03-20",
                "panel": "hemograma" if exam_type != "Função renal" else "renal",
                "subgroup": exam_type if exam_type != "Função renal" else "",
                "examType": exam_type,
                "observations": "Mesmo dia",
                "analytes": [
                    {
                        "name": analyte_name,
                        "value": 10.0,
                        "unit": "U",
                        "refMin": 1.0,
                        "refMax": 20.0,
                        "note": "ok",
                    }
                ],
            },
        )
        assert add_record_response.status_code == 200
        record_ids.append(
            next(record["id"] for record in add_record_response.json()["pet"]["records"] if record["examType"] == exam_type)
        )

    for index, record_id in enumerate(record_ids, start=1):
        delete_record_response = client.delete(f"/api/pets/{pet_id}/records/{record_id}")
        assert delete_record_response.status_code == 200
        payload = delete_record_response.json()
        assert payload["pet"]["id"] == pet_id
        assert len(payload["pet"]["records"]) == len(record_ids) - index

    final_history_response = client.get(f"/api/pets/{pet_id}/history")
    assert final_history_response.status_code == 200
    assert final_history_response.json()["pet"]["records"] == []




def test_pdf_import_persists_records_for_pet(monkeypatch, tmp_path: Path) -> None:
    csv_path, sqlite_path = _configure_temp_store(monkeypatch, tmp_path)

    def fake_ingest_document(_file_path: str):
        return {
            "raw_text": """
            HEMOGRAMA
            Eritrograma
            Hemácias 5,10 milhões/µL 5,50 - 8,50 baixo
            Hemoglobina 11,2 g/dL 12,0 - 18,0 baixo
            Leucograma
            Leucócitos 12,4 mil/µL 6,0 - 17,0 normal
            Função renal e eletrólitos
            Creatinina 1,9 mg/dL 0,5 - 1,5 alto
            Ureia 74 mg/dL 21 - 60 alto
            Observações: coleta com leve hemólise
            """,
            "document_regions": [],
            "document_type": "pdf_layout_ocr",
        }

    monkeypatch.setattr("vetinsight.api.ingest_document", fake_ingest_document)
    _fake_metadata = {
        "patient_name": "Bidu", "species": "Canino", "breed": "SRD", "sex": "M",
        "age": "", "tutor": "Paula Lima", "veterinarian": "", "clinic": "",
        "protocol": "", "exam_dates": ["2026-03-19"], "laboratory": "vetex",
    }
    monkeypatch.setattr(
        "vetinsight.api.parse_pdf_lab_records",
        lambda _raw, exam_date, document_regions: [
            {
                "examDate": exam_date, "panel": "hemograma", "subgroup": "Eritrograma",
                "examType": "Hemograma completo", "laboratory": "vetex", "observations": "",
                "metadata": _fake_metadata, "analytes": [
                    {"name": "Hemácias", "value": 5.1, "unit": "milhões/µL", "refMin": 5.5, "refMax": 8.5, "note": ""},
                    {"name": "Hemoglobina", "value": 11.2, "unit": "g/dL", "refMin": 12.0, "refMax": 18.0, "note": ""},
                ],
            },
            {
                "examDate": exam_date, "panel": "hemograma", "subgroup": "Leucograma",
                "examType": "Hemograma completo", "laboratory": "vetex", "observations": "",
                "metadata": _fake_metadata, "analytes": [
                    {"name": "Leucócitos", "value": 12.4, "unit": "mil/µL", "refMin": 6.0, "refMax": 17.0, "note": ""},
                ],
            },
            {
                "examDate": exam_date, "panel": "renal", "subgroup": "",
                "examType": "Função renal e eletrólitos", "laboratory": "vetex", "observations": "",
                "metadata": _fake_metadata, "analytes": [
                    {"name": "Creatinina", "value": 1.9, "unit": "mg/dL", "refMin": 0.5, "refMax": 1.5, "note": ""},
                    {"name": "Ureia", "value": 74.0, "unit": "mg/dL", "refMin": 21.0, "refMax": 60.0, "note": ""},
                ],
            },
        ],
    )
    client = TestClient(app)

    create_tutor_response = client.post(
        "/api/tutors",
        json={
            "tutor": {
                "name": "Paula Lima",
                "documentId": "98765432100",
                "phone": "(11) 98888-7777",
                "email": "paula@example.com",
                "address": "Rua B, 200",
                "notes": "",
            },
            "pet": {
                "name": "Bidu",
                "species": "Canino",
                "breed": "SRD",
                "sex": "Macho",
                "birthDate": "2020-04-10",
                "ageLabel": "5 anos",
                "weight": 10.8,
                "coat": "Curta",
                "microchip": "900100000000003",
                "notes": "",
            },
        },
    )
    pet_id = create_tutor_response.json()["pet"]["id"]

    files = {"file": ("exames.pdf", b"%PDF-1.4 fake", "application/pdf")}
    data = {"exam_date": "2026-03-19"}
    response = client.post(f"/api/pets/{pet_id}/records/import-pdf", data=data, files=files)

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["importedRecords"] == 3
    assert payload["importedAnalytes"] == 5
    assert any(record["panel"] == "renal" for record in payload["pet"]["records"])

    history_response = client.get(f"/api/pets/{pet_id}/history")
    assert history_response.status_code == 200
    history = history_response.json()
    assert len(history["pet"]["records"]) == 3
    assert any(analyte["name"] == "Creatinina" for record in history["pet"]["records"] for analyte in record["analytes"])

    dataframe = pd.read_csv(csv_path)
    assert {"Hemácias", "Creatinina", "Ureia"}.issubset(set(dataframe["name"].tolist()))

    with sqlite3.connect(sqlite_path) as conn:
        record_count = conn.execute("SELECT COUNT(*) FROM pet_records WHERE pet_id = ?", (pet_id,)).fetchone()[0]
        analyte_count = conn.execute(
            """
            SELECT COUNT(*)
            FROM record_analytes ra
            JOIN pet_records pr ON pr.id = ra.record_id
            WHERE pr.pet_id = ?
            """,
            (pet_id,),
        ).fetchone()[0]
    assert record_count == 3
    assert analyte_count == 5


