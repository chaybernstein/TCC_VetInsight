"""Tests for the VetexParser and Vetex lab detection.

Covers: lab detection, hemogram (erythrogram/leukogram/platelets),
biochemistry single-result and multi-line, and metadata extraction.
"""
from __future__ import annotations

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from vetinsight.pdf_lab_parser import detect_lab_layout, parse_pdf_lab_records

from fixtures_pdf_samples import VETEX_HEMOGRAM_TEXT, VETEX_BIOCHEM_TEXT


# ---------------------------------------------------------------------------
# Lab detection
# ---------------------------------------------------------------------------


def test_vetex_detection_by_email() -> None:
    assert detect_lab_layout("portoalegre@vetex.vet.br") == "vetex"


def test_vetex_detection_by_clinic_name() -> None:
    assert detect_lab_layout("Esquina Dos Bichos -  Porto Alegre") == "vetex"


def test_vetex_detection_in_hemogram_fixture() -> None:
    assert detect_lab_layout(VETEX_HEMOGRAM_TEXT) == "vetex"


def test_vetex_detection_in_biochem_fixture() -> None:
    assert detect_lab_layout(VETEX_BIOCHEM_TEXT) == "vetex"


def test_labsul_not_triggered_by_porto_alegre_alone() -> None:
    # "porto alegre" alone must not resolve to labsul — it's too generic.
    assert detect_lab_layout("Clínica em Porto Alegre") == "unknown"


def test_unknown_lab_returns_unknown() -> None:
    assert detect_lab_layout("Laboratório Labsul Vet - Porto Alegre") == "unknown"


# ---------------------------------------------------------------------------
# Hemogram — erythrogram
# ---------------------------------------------------------------------------


def _analyte_map(records):
    return {a["name"]: a for r in records for a in r.get("analytes", [])}


def test_vetex_erythrogram_values() -> None:
    records = parse_pdf_lab_records(VETEX_HEMOGRAM_TEXT, exam_date="2026-01-03")
    erythro = next(r for r in records if r["subgroup"] == "Eritrograma")
    analytes = {a["name"]: a for a in erythro["analytes"]}

    assert analytes["Eritrócitos"]["value"] == 8.89
    assert analytes["Eritrócitos"]["unit"] == "milhões/µL"
    assert analytes["Eritrócitos"]["refMin"] == 5.0
    assert analytes["Eritrócitos"]["refMax"] == 10.0

    assert analytes["Hematócrito"]["value"] == 42.0
    assert analytes["Hematócrito"]["unit"] == "%"
    assert analytes["Hematócrito"]["refMin"] == 24.0
    assert analytes["Hematócrito"]["refMax"] == 45.0

    assert analytes["Hemoglobina"]["value"] == 14.2
    assert analytes["Hemoglobina"]["unit"] == "g/dL"

    assert analytes["V.C.M"]["value"] == 47.24
    assert analytes["V.C.M"]["unit"] == "fl"

    assert analytes["Rdw"]["value"] == 19.10


# ---------------------------------------------------------------------------
# Hemogram — leukogram
# ---------------------------------------------------------------------------


def test_vetex_leukogram_total_leucocytes() -> None:
    records = parse_pdf_lab_records(VETEX_HEMOGRAM_TEXT, exam_date="2026-01-03")
    leuko = next(r for r in records if r["subgroup"] == "Leucograma")
    analytes = {a["name"]: a for a in leuko["analytes"]}

    assert analytes["Leucócitos"]["value"] == 14.1
    assert analytes["Leucócitos"]["unit"] == "mil/µL"
    assert analytes["Leucócitos"]["refMin"] == 5.5
    assert analytes["Leucócitos"]["refMax"] == 19.5


def test_vetex_leukogram_differential_relative_and_absolute() -> None:
    records = parse_pdf_lab_records(VETEX_HEMOGRAM_TEXT, exam_date="2026-01-03")
    leuko = next(r for r in records if r["subgroup"] == "Leucograma")
    analytes = {a["name"]: a for a in leuko["analytes"]}

    assert analytes["Segmentados"]["relative_value"] == 76.0
    assert analytes["Segmentados"]["absolute_value"] == 10716.0
    assert analytes["Linfócitos"]["relative_value"] == 11.0
    assert analytes["Linfócitos"]["absolute_value"] == 1551.0
    assert analytes["Monócitos"]["relative_value"] == 6.0
    assert analytes["Monócitos"]["absolute_value"] == 846.0


def test_vetex_leukogram_zero_cells_parsed() -> None:
    records = parse_pdf_lab_records(VETEX_HEMOGRAM_TEXT, exam_date="2026-01-03")
    leuko = next(r for r in records if r["subgroup"] == "Leucograma")
    analytes = {a["name"]: a for a in leuko["analytes"]}

    assert analytes["Mielócitos"]["relative_value"] == 0.0
    assert analytes["Mielócitos"]["absolute_value"] == 0.0


# ---------------------------------------------------------------------------
# Hemogram — platelets and PPT
# ---------------------------------------------------------------------------


def test_vetex_platelets_flagged_value() -> None:
    records = parse_pdf_lab_records(VETEX_HEMOGRAM_TEXT, exam_date="2026-01-03")
    plat = next(r for r in records if r["subgroup"] == "Plaquetas")
    analytes = {a["name"]: a for a in plat["analytes"]}

    assert analytes["PLAQUETAS"]["value"] == 94.0
    assert analytes["PLAQUETAS"]["unit"] == "mil/µL"
    assert analytes["PLAQUETAS"]["refMin"] == 175.0
    assert analytes["PLAQUETAS"]["refMax"] == 500.0
    assert analytes["PLAQUETAS"]["note"] == "flagged"


def test_vetex_ppt_in_erythrogram_subgroup() -> None:
    records = parse_pdf_lab_records(VETEX_HEMOGRAM_TEXT, exam_date="2026-01-03")
    erythro = next(r for r in records if r["subgroup"] == "Eritrograma")
    analytes = {a["name"]: a for a in erythro["analytes"]}

    assert "PROTEÍNA PLASMÁTICA TOTAL" in analytes
    assert analytes["PROTEÍNA PLASMÁTICA TOTAL"]["value"] == 8.4


# ---------------------------------------------------------------------------
# Observation capture
# ---------------------------------------------------------------------------


def test_vetex_hemogram_observation_captured() -> None:
    records = parse_pdf_lab_records(VETEX_HEMOGRAM_TEXT, exam_date="2026-01-03")
    erythro = next(r for r in records if r["subgroup"] == "Eritrograma")
    assert "Morfologia celular sem alterações." in erythro["observations"]


# ---------------------------------------------------------------------------
# Biochemistry — single-result exams
# ---------------------------------------------------------------------------


def test_vetex_biochem_alt() -> None:
    records = parse_pdf_lab_records(VETEX_BIOCHEM_TEXT, exam_date="2026-01-08")
    analytes = _analyte_map(records)

    assert analytes["ALT"]["value"] == 95.0
    assert analytes["ALT"]["unit"] == "UI/L"
    assert analytes["ALT"]["refMin"] == 7.0
    assert analytes["ALT"]["refMax"] == 92.0


def test_vetex_biochem_creatinina() -> None:
    records = parse_pdf_lab_records(VETEX_BIOCHEM_TEXT, exam_date="2026-01-08")
    analytes = _analyte_map(records)

    assert analytes["Creatinina"]["value"] == 3.80
    assert analytes["Creatinina"]["refMin"] == 0.5
    assert analytes["Creatinina"]["refMax"] == 1.4


def test_vetex_biochem_no_junk_analyte_names() -> None:
    records = parse_pdf_lab_records(VETEX_BIOCHEM_TEXT, exam_date="2026-01-08")
    analytes = _analyte_map(records)

    for name in analytes:
        assert "resultado" not in name.lower(), f"Stray 'resultado' key: {name!r}"
        assert "observa" not in name.lower(), f"Stray 'observa' key: {name!r}"
        assert "material" not in name.lower(), f"Stray 'material' key: {name!r}"


# ---------------------------------------------------------------------------
# Metadata extraction
# ---------------------------------------------------------------------------


def test_vetex_metadata_patient_name() -> None:
    records = parse_pdf_lab_records(VETEX_HEMOGRAM_TEXT, exam_date="2026-01-03")
    assert records
    meta = records[0]["metadata"]
    assert meta["patient_name"] == "Nina"


def test_vetex_metadata_tutor() -> None:
    records = parse_pdf_lab_records(VETEX_HEMOGRAM_TEXT, exam_date="2026-01-03")
    meta = records[0]["metadata"]
    assert meta["tutor"] == "Joao Eder"


def test_vetex_metadata_species() -> None:
    records = parse_pdf_lab_records(VETEX_HEMOGRAM_TEXT, exam_date="2026-01-03")
    meta = records[0]["metadata"]
    assert meta["species"] == "Felina"


def test_vetex_metadata_exam_date() -> None:
    records = parse_pdf_lab_records(VETEX_HEMOGRAM_TEXT, exam_date="2026-01-03")
    meta = records[0]["metadata"]
    assert "2026-01-03" in meta["exam_dates"]


def test_vetex_laboratory_label() -> None:
    records = parse_pdf_lab_records(VETEX_HEMOGRAM_TEXT, exam_date="2026-01-03")
    assert all(r["laboratory"] == "vetex" for r in records)
