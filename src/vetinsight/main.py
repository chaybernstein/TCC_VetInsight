"""Pipeline principal do VetInsight (backend didático)."""

from __future__ import annotations

import json
from pathlib import Path

from vetinsight.analytics import Analytics
from vetinsight.config import AppConfig
from vetinsight.data_store import DataStore
from vetinsight.ingest import ingest_document, ingest_manual_record
from vetinsight.nlp_processor import NLPProcessor
from vetinsight.visualization import Visualizer


def apply_reference_ranges(record: dict, reference_ranges: dict) -> dict:
    """Anexa faixas de referência configuráveis às medições."""
    for measurement in record.get("measurements", []):
        name = str(measurement.get("name", "")).upper()
        ref = reference_ranges.get(name, {"ref_min": None, "ref_max": None})
        measurement["ref_min"] = ref.get("ref_min")
        measurement["ref_max"] = ref.get("ref_max")
    return record


def parse_document_report(file_path: str, pet_id: str, species: str, exam_type: str, exam_date: str, nlp: NLPProcessor) -> dict:
    """Processa documento com classificação automática e retorna registro clínico."""
    ingested = ingest_document(file_path)
    raw_text = ingested.get("raw_text", "")
    parsed = {
        "pet_id": pet_id,
        "species": species,
        "exam_type": exam_type,
        "exam_date": exam_date,
        "measurements": nlp.extract_measurements(raw_text),
        "notes": "Extraído por regex+spaCy.",
        "clinical_fields": nlp.extract_clinical_fields(raw_text),
        "document_type": ingested.get("document_type"),
        "document_regions": ingested.get("document_regions", []),
    }
    return parsed


def run_demo() -> None:
    config = AppConfig()

    nlp = NLPProcessor(model_name=config.spacy_model)
    store = DataStore(csv_path=config.csv_path, sqlite_path=config.sqlite_path)
    viz = Visualizer(output_dir=config.output_dir)

    def _parse(raw_text: str, pet_id: str, species: str, exam_type: str, exam_date: str) -> dict:
        return {
            "pet_id": pet_id, "species": species, "exam_type": exam_type, "exam_date": exam_date,
            "measurements": nlp.extract_measurements(raw_text),
            "notes": "Extraído por regex+spaCy.",
            "clinical_fields": nlp.extract_clinical_fields(raw_text),
        }

    # Dados fictícios para demonstração de fluxo fim-a-fim.
    raw_report_1 = "Paciente canino. Data: 2025-01-10. ALT: 78 U/L. Creatinina: 1,2 mg/dL."
    raw_report_2 = "Retorno clínico 2025-02-10. ALT 95 U/L. Creatinina 1.6 mg/dL."

    rec1 = _parse(raw_report_1, pet_id="PET001", species="dog", exam_type="blood", exam_date="2025-01-10")
    rec2 = _parse(raw_report_2, pet_id="PET001", species="dog", exam_type="blood", exam_date="2025-02-10")

    manual_record = ingest_manual_record(
        pet_id="PET001",
        species="dog",
        exam_date="2025-03-10",
        manual_measurements=[
            {"name": "PESO", "value": 11.4, "unit": "kg", "ref_min": None, "ref_max": None},
            {"name": "TEMPERATURA", "value": 38.9, "unit": "°C", "ref_min": None, "ref_max": None},
            {"name": "ALT", "value": 110.0, "unit": "U/L", "ref_min": None, "ref_max": None},
            {"name": "CREATININA", "value": 1.9, "unit": "mg/dL", "ref_min": None, "ref_max": None},
        ],
        notes="Dados inseridos manualmente durante consulta.",
    )

    records = [
        apply_reference_ranges(rec1, config.reference_ranges),
        apply_reference_ranges(rec2, config.reference_ranges),
        apply_reference_ranges(manual_record, config.reference_ranges),
    ]

    # Salva JSON exemplo estruturado.
    Path(config.output_dir).mkdir(parents=True, exist_ok=True)
    with open(Path(config.output_dir) / "structured_records.json", "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)

    df = store.records_to_dataframe(records)
    store.save_csv(df)
    store.save_sqlite(df)

    alt_ts = Analytics.compute_time_series(df, "ALT")
    alt_ts = Analytics.detect_anomalies(alt_ts, method="zscore", threshold=1.5)
    chart_path = viz.plot_metric_evolution(alt_ts, "ALT")

    alerts = Analytics.generate_rule_alerts(df, config.alert_rules)

    print("Pipeline concluído com sucesso.")
    print(f"CSV salvo em: {config.csv_path}")
    print(f"SQLite salvo em: {config.sqlite_path}")
    print(f"Gráfico salvo em: {chart_path}")
    print("Alertas:")
    for alert in alerts:
        print(f"- {alert}")


if __name__ == "__main__":
    run_demo()
