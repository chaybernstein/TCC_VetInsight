from vetinsight.pdf_lab_parser import (
    detect_lab_layout,
    normalize_numeric_value,
    parse_pdf_lab_records,
    parse_reference_range,
)


def test_normalize_numeric_value_supports_decimal_comma() -> None:
    assert normalize_numeric_value("2,10") == 2.1
    assert normalize_numeric_value("1.234,56") == 1234.56


def test_parse_reference_range_variants() -> None:
    between = parse_reference_range("2,10 - 3,30")
    assert between.reference_operator == "between"
    assert between.reference_min == 2.1
    assert between.reference_max == 3.3

    up_to = parse_reference_range("até 10 segundos")
    assert up_to.reference_operator == "<="
    assert up_to.reference_max == 10.0


def test_detect_lab_layout() -> None:
    assert detect_lab_layout("portoalegre@vetex.vet.br") == "vetex"
    assert detect_lab_layout("Esquina Dos Bichos - Porto Alegre") == "vetex"
    assert detect_lab_layout("Laboratório genérico sem identificação") == "unknown"
