"""API HTTP do VetInsight com interface web acessível.

Este módulo expõe endpoints REST para o backend existente e uma UI simples
em HTML que consome esses endpoints via ``fetch``.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, Literal

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from vetinsight.config import AppConfig
from vetinsight.data_store import DataStore
from vetinsight.ingest import ingest_document
from vetinsight.main import apply_reference_ranges
from vetinsight.nlp_processor import NLPProcessor
from vetinsight.pdf_lab_parser import parse_pdf_lab_records
from vetinsight.ui import build_ui_html
from vetinsight.services.ckd_prediction import CkdFeatureService, CkdModelClient, _DEFAULT_FUTURE_MODEL_DIR

app = FastAPI(title="VetInsight API", version="0.1.0")


class ParseTextRequest(BaseModel):
    """Payload para parse de texto bruto de laudo."""

    raw_text: str = Field(..., min_length=1, description="Texto bruto do laudo")
    pet_id: str = Field(..., min_length=1)
    species: Literal["dog", "cat"]
    exam_type: Literal["blood", "imaging", "clinical"] = "blood"
    exam_date: str = Field(..., min_length=1, description="Data no formato YYYY-MM-DD")


class AnalytePayload(BaseModel):
    name: str = Field(..., min_length=1)
    value: float
    unit: str = Field(..., min_length=1)
    refMin: float | None = None
    refMax: float | None = None
    note: str = ""


class PetPayload(BaseModel):
    name: str = Field(..., min_length=1)
    species: str = Field(..., min_length=1)
    breed: str = ""
    sex: str = ""
    birthDate: str = Field(..., min_length=1)
    ageLabel: str = ""
    weight: float | None = None
    coat: str = ""
    microchip: str = ""
    notes: str = ""


class TutorPayload(BaseModel):
    name: str = Field(..., min_length=1)
    documentId: str = Field(..., min_length=1)
    phone: str = Field(..., min_length=1)
    email: str = Field(..., min_length=1)
    address: str = Field(..., min_length=1)
    notes: str = ""


class TutorRegistrationPayload(BaseModel):
    tutor: TutorPayload
    pet: PetPayload


class PetRecordPayload(BaseModel):
    examDate: str = Field(..., min_length=1)
    panel: str = Field(..., min_length=1)
    subgroup: str = ""
    examType: str = Field(..., min_length=1)
    observations: str = ""
    analytes: list[AnalytePayload] = Field(..., min_length=1)


class PDFImportResponse(BaseModel):
    importedRecords: int
    importedAnalytes: int
    storedDocumentPath: str
    storedDocumentName: str
    tutor: Dict[str, Any]
    pet: Dict[str, Any]


def _parse_report(
    raw_text: str,
    pet_id: str,
    species: str,
    exam_type: str,
    exam_date: str,
    config: AppConfig,
) -> Dict[str, Any]:
    nlp = NLPProcessor(model_name=config.spacy_model)
    return {
        "pet_id": pet_id,
        "species": species,
        "exam_type": exam_type,
        "exam_date": exam_date,
        "measurements": nlp.extract_measurements(raw_text),
        "notes": "Extraído por regex+spaCy.",
        "clinical_fields": nlp.extract_clinical_fields(raw_text),
    }


def _build_store() -> tuple[DataStore, AppConfig]:
    config = AppConfig()
    return DataStore(csv_path=config.csv_path, sqlite_path=config.sqlite_path), config


def _sanitize_identifier(value: str) -> str:
    """Normaliza IDs para uso seguro em caminhos de arquivos."""
    normalized = re.sub(r"[^a-zA-Z0-9_-]", "_", value.strip())
    return normalized or "unknown_pet"


def _persist_record(record: Dict[str, Any], config: AppConfig) -> None:
    """Persiste um registro estruturado em CSV e SQLite."""
    store = DataStore(csv_path=config.csv_path, sqlite_path=config.sqlite_path)
    store.append_records([record])


@app.get("/health")
def health() -> Dict[str, str]:
    """Endpoint simples de verificação de disponibilidade."""
    return {"status": "ok"}


@app.post("/api/parse-text")
def parse_text(payload: ParseTextRequest) -> Dict[str, Any]:
    """Converte texto de laudo em JSON clínico estruturado."""
    config = AppConfig()
    parsed = _parse_report(
        payload.raw_text,
        pet_id=payload.pet_id,
        species=payload.species,
        exam_type=payload.exam_type,
        exam_date=payload.exam_date,
        config=config,
    )
    parsed["document_type"] = "manual_text"
    parsed["document_regions"] = []
    parsed = apply_reference_ranges(parsed, config.reference_ranges)
    _persist_record(parsed, config)
    return parsed


@app.post("/api/parse-document")
async def parse_document(
    file: UploadFile = File(...),
    pet_id: str = Form(...),
    species: Literal["dog", "cat"] = Form(...),
    exam_type: Literal["blood", "imaging", "clinical"] = Form("blood"),
    exam_date: str = Form(...),
) -> Dict[str, Any]:
    """Recebe PDF, armazena por paciente, processa e devolve JSON estruturado."""
    config = AppConfig()

    original_suffix = Path(file.filename or "documento.pdf").suffix.lower() or ".pdf"
    if original_suffix != ".pdf":
        return {
            "error": "Formato inválido. Envie um arquivo PDF.",
            "pet_id": pet_id,
        }

    safe_pet_id = _sanitize_identifier(pet_id)
    safe_name = _sanitize_identifier(Path(file.filename or "documento").stem)
    patient_dir = Path(config.documents_dir) / safe_pet_id
    patient_dir.mkdir(parents=True, exist_ok=True)

    stored_filename = f"{exam_date}_{safe_name}.pdf"
    stored_path = patient_dir / stored_filename
    content = await file.read()
    stored_path.write_bytes(content)

    try:
        ingested = ingest_document(str(stored_path))
        parsed = _parse_report(
            ingested.get("raw_text", ""),
            pet_id=pet_id,
            species=species,
            exam_type=exam_type,
            exam_date=exam_date,
            config=config,
        )
        parsed["document_type"] = ingested.get("document_type")
        parsed["document_regions"] = ingested.get("document_regions", [])
        parsed["stored_document_path"] = str(stored_path)
        parsed["stored_document_name"] = stored_filename
        parsed = apply_reference_ranges(parsed, config.reference_ranges)
        _persist_record(parsed, config)
        return parsed
    except Exception as exc:
        return {
            "error": "Falha ao processar documento.",
            "details": str(exc),
            "pet_id": pet_id,
            "stored_document_path": str(stored_path),
            "stored_document_name": stored_filename,
        }


@app.get("/api/tutors")
def list_tutors() -> Dict[str, Any]:
    """Lista todos os tutores com seus pets e registros laboratoriais."""
    store, _ = _build_store()
    tutors = store.list_tutors_with_pets()
    return {"items": tutors, "total": len(tutors)}


@app.get("/api/search")
def search_tutor_pet(q: str = Query("", description="Nome, documento, telefone, e-mail, pet ou microchip")) -> Dict[str, Any]:
    """Busca tutores e pets de forma unificada."""
    store, _ = _build_store()
    matches = store.search_tutors_and_pets(q)
    return {"query": q, "items": matches, "total": len(matches)}


@app.get("/api/pets/{pet_id}/history")
def get_pet_history(pet_id: str) -> Dict[str, Any]:
    """Retorna o histórico laboratorial completo de um pet."""
    store, _ = _build_store()
    payload = store.get_pet_history(pet_id)
    if payload is None:
        raise HTTPException(status_code=404, detail="Pet não encontrado")
    return payload


@app.post("/api/tutors")
def create_tutor(payload: TutorRegistrationPayload) -> Dict[str, Any]:
    """Cria um novo tutor já vinculado a um pet."""
    store, _ = _build_store()
    return store.create_tutor_with_pet(payload.tutor.model_dump(), payload.pet.model_dump())


@app.post("/api/tutors/{tutor_id}/pets")
def create_pet_for_tutor(tutor_id: str, payload: PetPayload) -> Dict[str, Any]:
    """Vincula um novo pet a um tutor existente."""
    store, _ = _build_store()
    try:
        return store.add_pet_to_tutor(tutor_id, payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.put("/api/tutors/{tutor_id}")
def update_tutor(tutor_id: str, payload: TutorPayload) -> Dict[str, Any]:
    """Atualiza os dados cadastrais de um tutor."""
    store, _ = _build_store()
    try:
        tutor = store.update_tutor(tutor_id, payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"tutor": tutor}


@app.delete("/api/tutors/{tutor_id}")
def delete_tutor(tutor_id: str) -> Dict[str, Any]:
    """Remove um tutor e todos os seus filhos em cascata."""
    store, _ = _build_store()
    try:
        store.delete_tutor(tutor_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"deleted": True, "tutorId": tutor_id}


@app.put("/api/pets/{pet_id}")
def update_pet(pet_id: str, payload: PetPayload) -> Dict[str, Any]:
    """Atualiza os dados cadastrais de um pet."""
    store, _ = _build_store()
    try:
        return store.update_pet(pet_id, payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.delete("/api/pets/{pet_id}")
def delete_pet(pet_id: str) -> Dict[str, Any]:
    """Remove um pet e seus registros laboratoriais."""
    store, _ = _build_store()
    try:
        tutor = store.delete_pet(pet_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"deleted": True, "petId": pet_id, "tutor": tutor}


@app.post("/api/pets/{pet_id}/records")
def create_pet_record(pet_id: str, payload: PetRecordPayload) -> Dict[str, Any]:
    """Persiste um novo registro manual para o pet informado."""
    store, _ = _build_store()
    try:
        return store.add_pet_record(pet_id, payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.put("/api/pets/{pet_id}/records/{record_id}")
def update_pet_record(pet_id: str, record_id: str, payload: PetRecordPayload) -> Dict[str, Any]:
    """Atualiza um registro manual/laboratorial existente."""
    store, _ = _build_store()
    try:
        return store.update_pet_record(pet_id, record_id, payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.delete("/api/pets/{pet_id}/records/{record_id}")
def delete_pet_record(pet_id: str, record_id: str) -> Dict[str, Any]:
    """Remove um registro laboratorial do pet."""
    store, _ = _build_store()
    try:
        return store.delete_pet_record(pet_id, record_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/pets/{pet_id}/records/import-pdf", response_model=PDFImportResponse)
async def import_pet_records_pdf(
    pet_id: str,
    file: UploadFile = File(...),
    exam_date: str = Form(default=""),
) -> Dict[str, Any]:
    """Importa um PDF laboratorial para um pet usando layout OCR + parser heurístico."""
    from datetime import date as _date

    store, config = _build_store()

    original_suffix = Path(file.filename or "documento.pdf").suffix.lower() or ".pdf"
    if original_suffix != ".pdf":
        raise HTTPException(status_code=400, detail="Formato inválido. Envie um arquivo PDF.")

    safe_pet_id = _sanitize_identifier(pet_id)
    safe_name = _sanitize_identifier(Path(file.filename or "documento").stem)
    patient_dir = Path(config.documents_dir) / safe_pet_id
    patient_dir.mkdir(parents=True, exist_ok=True)

    date_prefix = exam_date or _date.today().isoformat()
    stored_filename = f"{date_prefix}_{safe_name}.pdf"
    stored_path = patient_dir / stored_filename
    content = await file.read()
    stored_path.write_bytes(content)

    try:
        ingested = ingest_document(str(stored_path))
        extracted_records = parse_pdf_lab_records(
            ingested.get("raw_text", ""),
            exam_date=exam_date,
            document_regions=ingested.get("document_regions", []),
        )
        if not extracted_records:
            raise HTTPException(
                status_code=422,
                detail="Nenhum analito válido foi identificado no PDF enviado.",
            )

        history_payload = store.add_pet_records(pet_id, extracted_records)
        return {
            "importedRecords": len(extracted_records),
            "importedAnalytes": sum(len(record.get("analytes", [])) for record in extracted_records),
            "storedDocumentPath": str(stored_path),
            "storedDocumentName": stored_filename,
            "tutor": history_payload["tutor"],
            "pet": history_payload["pet"],
        }
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Falha ao processar PDF laboratorial: {exc}",
        ) from exc


@app.get("/ui", response_class=HTMLResponse)
def ui() -> str:
    """UI acessível em HTML para uso do backend via API."""
    return build_ui_html()

@app.post("/api/patients/{patient_id}/predictions/ckd")
def predict_feline_ckd(patient_id: str) -> Dict[str, Any]:
    """Runs feline CKD prediction from stored biochemical exams."""
    store, _ = _build_store()
    pet = store.get_pet(patient_id)
    if pet is None:
        raise HTTPException(status_code=404, detail="Paciente não encontrado")

    species = str(pet.get("species", "")).strip().lower()
    if species not in {"felino", "cat", "feline"}:
        raise HTTPException(status_code=422, detail="Predição disponível apenas para pacientes felinos")

    history = store.get_pet_history(patient_id) or {}
    records = history.get("pet", {}).get("records", [])
    feature_service = CkdFeatureService()
    built = feature_service.build(records)

    payload: Dict[str, Any] = {
        "patientId": patient_id,
        "species": "feline",
        "modelType": "feline_ckd",
        "modelVersion": "1.0.0",
        "usedExams": built.used_exams,
        "missingFeatures": built.missing_features,
        "message": "Resultado auxiliar. A confirmação diagnóstica deve ser feita por avaliação veterinária.",
    }

    if built.missing_features:
        payload.update({"riskScore": None, "riskLevel": None, "predictionDate": None})
        return payload

    try:
        model_features = feature_service.build_for_model(records)
        model = CkdModelClient()
        result = model.predict(model_features)
    except Exception:
        raise HTTPException(status_code=503, detail="Serviço de predição indisponível. Tente novamente.")

    payload.update(result)
    return payload


@app.post("/api/patients/{patient_id}/predictions/ckd-future")
def predict_feline_ckd_future(patient_id: str) -> Dict[str, Any]:
    """Risco prospectivo de DRC felina nos próximos 12 meses (modelo future_ckd_12m)."""
    store, _ = _build_store()
    pet = store.get_pet(patient_id)
    if pet is None:
        raise HTTPException(status_code=404, detail="Paciente não encontrado")

    species = str(pet.get("species", "")).strip().lower()
    if species not in {"felino", "cat", "feline"}:
        raise HTTPException(status_code=422, detail="Predição disponível apenas para pacientes felinos")

    history = store.get_pet_history(patient_id) or {}
    records = history.get("pet", {}).get("records", [])
    feature_service = CkdFeatureService()
    built = feature_service.build(records)

    payload: Dict[str, Any] = {
        "patientId": patient_id,
        "species": "feline",
        "modelType": "feline_ckd_future_12m",
        "modelVersion": "1.0.0",
        "usedExams": built.used_exams,
        "missingFeatures": built.missing_features,
        "message": (
            "Estimativa de risco de desenvolver DRC nos próximos 12 meses. "
            "Resultado auxiliar — confirmação diagnóstica por avaliação veterinária."
        ),
    }

    if built.missing_features:
        payload.update({"riskScore": None, "riskLevel": None, "predictionDate": None})
        return payload

    try:
        model_features = feature_service.build_for_model(records)
        model = CkdModelClient(model_dir=_DEFAULT_FUTURE_MODEL_DIR)
        result = model.predict(model_features)
    except Exception:
        raise HTTPException(status_code=503, detail="Serviço de predição prospectiva indisponível. Tente novamente.")

    payload.update(result)
    return payload


@app.post("/api/seed/future-ckd-patients")
def seed_future_ckd_patients() -> Dict[str, Any]:
    """Popula o banco com os 10 pacientes sintéticos para teste do modo prospectivo."""
    store, _ = _build_store()
    summary = store.seed_future_ckd_test_dataset()
    return {"status": "ok", **summary}

