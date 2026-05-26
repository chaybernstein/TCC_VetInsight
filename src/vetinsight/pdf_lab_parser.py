"""Extração heurística de registros laboratoriais a partir de OCR de PDFs.

O objetivo é reconstruir registros por painel/subgrupo e capturar apenas:
- analitos
- resultados
- faixas de referência
- observações

Informações do paciente, tutor e laboratório são deliberadamente ignoradas.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Tuple
import logging

from pydantic import BaseModel, Field

LOGGER = logging.getLogger(__name__)

try:
    from rapidfuzz import fuzz
except Exception:  # pragma: no cover - optional dependency in runtime
    LOGGER.warning("rapidfuzz não instalado; fuzzy matching desativado. Instale com: pip install rapidfuzz")
    fuzz = None
try:
    from unidecode import unidecode
except Exception:  # pragma: no cover - optional dependency in runtime
    LOGGER.warning("unidecode não instalado; normalização de acentos desativada. Instale com: pip install unidecode")
    def unidecode(value: str) -> str:  # type: ignore
        return value


PANEL_KEYWORDS: Dict[str, Tuple[str, str]] = {
    "hemograma": ("hemograma", "Hemograma completo"),
    "eritrograma": ("hemograma", "Hemograma completo"),
    "leucograma": ("hemograma", "Hemograma completo"),
    "plaquetas": ("hemograma", "Hemograma completo"),
    "coagula": ("coagulacao", "Coagulação"),
    "bioquim": ("bioquimica", "Bioquímica básica"),
    "metab": ("bioquimica", "Bioquímica básica"),
    "renal": ("renal", "Função renal e eletrólitos"),
    "ureia": ("renal", "Função renal e eletrólitos"),
    "creatinina": ("renal", "Função renal e eletrólitos"),
    "eletr": ("renal", "Função renal e eletrólitos"),
    "hepat": ("hepatica", "Perfil hepático"),
    "alt": ("hepatica", "Perfil hepático"),
    "ast": ("hepatica", "Perfil hepático"),
    "fa ": ("hepatica", "Perfil hepático"),
    "fosfatase": ("hepatica", "Perfil hepático"),
    "lipid": ("lipidico", "Perfil lipídico"),
    "colesterol": ("lipidico", "Perfil lipídico"),
    "triglicer": ("lipidico", "Perfil lipídico"),
    "glic": ("glicemia", "Glicemia e controle glicêmico"),
    "frutosamina": ("glicemia", "Glicemia e controle glicêmico"),
    "inflamat": ("inflamatorios", "Marcadores inflamatórios"),
    "pcr": ("inflamatorios", "Marcadores inflamatórios"),
    "vitamina": ("nutricional", "Ferro/vitaminas/metabolismo nutricional"),
    "ferro": ("nutricional", "Ferro/vitaminas/metabolismo nutricional"),
    "endocr": ("hormonal", "Hormonal/Endócrino"),
    "horm": ("hormonal", "Hormonal/Endócrino"),
    "t4": ("hormonal", "Hormonal/Endócrino"),
    "tsh": ("hormonal", "Hormonal/Endócrino"),
    "sorolog": ("imunologia", "Sorologias/Imunologia"),
    "imunolog": ("imunologia", "Sorologias/Imunologia"),
    "urin": ("urinalise", "Urinálise"),
    "usg": ("urinalise", "Urinálise"),
    "densidade urinaria": ("urinalise", "Urinálise"),
}

SUBGROUP_KEYWORDS: Dict[str, str] = {
    "eritrograma": "Eritrograma",
    "leucograma": "Leucograma",
    "plaquetas": "Plaquetas",
}

IGNORE_LINE_KEYWORDS = (
    "paciente",
    "pet",
    "animal",
    "propriet",
    "tutor",
    "espécie",
    "especie",
    "raça",
    "raca",
    "sexo",
    "idade",
    "laborat",
    "clínica",
    "clinica",
    "veterin",
    "endereço",
    "endereco",
    "telefone",
    "cpf",
    "cnpj",
    "amostra",
    "coleta",
    "assinado eletronicamente",
    "crmv",
)

OBSERVATION_PREFIXES = ("observa", "nota", "coment", "interpr", "obs")
STATUS_TOKENS = {
    "alto",
    "alta",
    "baixo",
    "baixa",
    "normal",
    "aumentado",
    "reduzido",
    "limítrofe",
    "limitrofe",
    "discreto",
    "discreta",
}

METADATA_PREFIXES = (
    "material",
    "metodologia",
    "equipamento",
    "resultado",
    "valores de referencia",
    "valor de referencia",
)

KNOWN_ANALYTE_ALIASES = {
    "alt",
    "ast",
    "bun",
    "creat",
    "creatinina",
    "fosfatase alcalina",
    "glicose",
    "glicemia",
    "hematocrito",
    "hemacias",
    "hemoglobina",
    "leucocitos",
    "plaquetas",
    "proteina total",
    "tgp",
    "tgo",
    "triglicerideos",
    "ureia",
    "ureia/bun",
}

LAB_LAYOUT_KEYWORDS: Dict[str, Tuple[str, ...]] = {
    "vetex": ("portoalegre@vetex.vet.br", "esquina dos bichos"),
}


class ReferenceRange(BaseModel):
    reference_text: str = ""
    reference_min: float | None = None
    reference_max: float | None = None
    reference_operator: str | None = None


class PageMetadata(BaseModel):
    patient_name: str = ""
    species: str = ""
    breed: str = ""
    sex: str = "unknown"
    age: str = ""
    tutor: str = ""
    veterinarian: str = ""
    clinic: str = ""
    protocol: str = ""
    exam_dates: List[str] = Field(default_factory=list)
    laboratory: str = "unknown"


@dataclass
class ParsedRecord:
    panel: str
    subgroup: str
    exam_type: str
    observations: List[str] = field(default_factory=list)
    analytes: List[Dict[str, Any]] = field(default_factory=list)

    def to_payload(self, exam_date: str) -> Dict[str, Any]:
        return {
            "examDate": exam_date,
            "panel": self.panel,
            "subgroup": self.subgroup,
            "examType": self.exam_type,
            "observations": " ".join(item.strip() for item in self.observations if item.strip()),
            "analytes": self.analytes,
        }


@dataclass
class CanonicalAnalyte:
    """Modelo interno mínimo canônico para analitos.

    A serialização externa permanece compatível com o payload público atual
    (chaves `refMin`/`refMax`, `note` e quaisquer campos extras legados).
    """

    name: str
    value: float | None
    unit: str = ""
    ref_min: float | None = None
    ref_max: float | None = None
    note: str = ""
    extras: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_public_payload(cls, payload: Dict[str, Any]) -> "CanonicalAnalyte":
        extras = {
            key: value
            for key, value in payload.items()
            if key not in {"name", "value", "unit", "refMin", "refMax", "note"}
        }
        return cls(
            name=str(payload.get("name", "")),
            value=payload.get("value"),
            unit=str(payload.get("unit", "")),
            ref_min=payload.get("refMin"),
            ref_max=payload.get("refMax"),
            note=str(payload.get("note", "")),
            extras=extras,
        )

    def to_public_payload(self) -> Dict[str, Any]:
        payload = {
            "name": self.name,
            "value": self.value,
            "unit": self.unit,
            "refMin": self.ref_min,
            "refMax": self.ref_max,
            "note": self.note,
        }
        payload.update(self.extras)
        return payload


def parse_pdf_lab_records(
    raw_text: str,
    exam_date: str,
    document_regions: Optional[Iterable[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """Reconstrói registros laboratoriais a partir do texto OCR consolidado."""
    lines = _prepare_lines(raw_text, document_regions=document_regions)
    if not lines:
        return []
    laboratory = detect_lab_layout(raw_text, document_regions=document_regions)
    if laboratory != "vetex":
        LOGGER.warning(
            "PDF não reconhecido como laboratório Vetex (layout detectado: %r). "
            "Apenas PDFs do laboratório Vetex são suportados.",
            laboratory,
        )
        return []
    parser = _build_layout_parser(laboratory)
    return parser.parse(raw_text=raw_text, exam_date=exam_date, document_regions=document_regions)


def _prepare_lines(raw_text: str, document_regions: Optional[Iterable[Dict[str, Any]]] = None) -> List[str]:
    region_lines: List[str] = []
    if document_regions:
        ordered_regions = sorted(
            document_regions,
            key=lambda item: (
                int(item.get("page", 0)),
                int(item.get("column", 0)),
                item.get("bbox", [0, 0, 0, 0])[1],
                item.get("bbox", [0, 0, 0, 0])[0],
            ),
        )
        native_regions = [region for region in ordered_regions if str(region.get("source", "")).lower() == "native"]
        selected_regions = native_regions or ordered_regions

        for region in selected_regions:
            if str(region.get("region_type", "")).lower() in {"header", "footer"}:
                continue
            text = str(region.get("text", "")).strip()
            if text:
                region_lines.extend(text.splitlines())

    source_lines = region_lines or raw_text.splitlines()
    cleaned_lines: List[str] = []
    for line in source_lines:
        compact = re.sub(r"\s+", " ", line).strip(" |-:\t")
        if not compact:
            continue
        if _should_ignore_institutional_noise(compact):
            continue
        cleaned_lines.append(compact)
    return cleaned_lines


def _should_ignore_institutional_noise(line: str) -> bool:
    normalized = _normalize_for_match(line)
    noisy_tokens = (
        "pagina",
        "página",
        "laudo emitido",
        "assinado digitalmente",
        "www.",
        "http://",
        "https://",
        "cnpj",
        "crmv",
    )
    if re.match(r"^p[aá]gina\s+\d+\s+(de|/)\s*\d+", normalized):
        return True
    has_exam_signal = bool(re.search(r"\d", normalized) and re.search(r"[a-zà-ÿ]", normalized))
    return any(token in normalized for token in noisy_tokens) and not has_exam_signal


def _normalize_for_match(text: str) -> str:
    no_accents = "".join(
        char for char in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(char)
    )
    return re.sub(r"\s+", " ", no_accents).strip()


def _to_iso_date(date_str: str) -> str:
    """Convert DD/MM/YYYY → YYYY-MM-DD; return the input unchanged for any other format."""
    m = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", date_str.strip())
    if m:
        return f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
    return date_str


def _should_ignore_line(line: str) -> bool:
    normalized = _normalize_for_match(line)
    if len(normalized) < 3:
        return True
    return any(keyword in normalized for keyword in IGNORE_LINE_KEYWORDS)


def _extract_observation(line: str) -> str | None:
    normalized = _normalize_for_match(line)
    if any(normalized.startswith(prefix) for prefix in OBSERVATION_PREFIXES):
        return re.sub(r"^[^:]+:\s*", "", line).strip()
    return None


def _extract_heading_context(line: str) -> Tuple[str | None, str | None, str | None]:
    normalized = _normalize_for_match(line)
    if any(char.isdigit() for char in normalized):
        return None, None, None
    if _is_metadata_line(line) or _looks_like_known_analyte_header(line):
        return None, None, None

    panel: str | None = None
    subgroup: str | None = None
    exam_type: str | None = None

    for keyword, subgroup_name in SUBGROUP_KEYWORDS.items():
        if keyword in normalized:
            subgroup = subgroup_name
            panel = "hemograma"
            exam_type = "Hemograma completo"
            break

    for keyword, (panel_key, label) in PANEL_KEYWORDS.items():
        if keyword in normalized:
            panel = panel or panel_key
            exam_type = exam_type or label
            break

    if panel or subgroup or exam_type:
        return panel, subgroup, exam_type
    return None, None, None


def _extract_analyte_from_line(line: str) -> Dict[str, Any] | None:
    if _is_metadata_line(line):
        return None

    if _looks_like_reference_only_line(line):
        return None

    if not re.search(r"\d", line):
        return None

    match = re.match(
        r"^(?P<name>[A-Za-zÀ-ÿ0-9/%\-\+\(\)\. ]{2,}?)\s+"
        r"(?P<value>-?\d+(?:[.,]\d+)?)"
        r"(?:\s+(?P<tail>.+))?$",
        line,
    )
    if not match:
        return _extract_value_prefixed_analyte_from_line(line)

    name = match.group("name").strip(" .:-")
    if not name or len(name) < 2:
        return None
    normalized_name = _normalize_name(name)
    if _should_ignore_line(normalized_name):
        return None

    value = _to_float(match.group("value"))
    if value is None:
        return None

    tail = (match.group("tail") or "").strip()
    unit, ref_min, ref_max, note = _parse_tail(tail)
    if not unit and note and not re.search(r"[A-Za-z]", normalized_name):
        return None

    return {
        "name": normalized_name,
        "value": value,
        "unit": unit,
        "refMin": ref_min,
        "refMax": ref_max,
        "note": _clean_analyte_note(normalized_name, unit, note),
    }


def _extract_value_prefixed_analyte_from_line(line: str) -> Dict[str, Any] | None:
    match = re.match(r"^(?P<value>-?\d+(?:[.,]\d+)?)\s+(?P<tail>.+)$", line)
    if not match:
        return None

    value = _to_float(match.group("value"))
    if value is None:
        return None

    tail = (match.group("tail") or "").strip()
    ref_match = re.search(
        r"(?P<min>-?\d+(?:[.,]\d+)?)\s*(?:-|a|até|ate|to)\s*(?P<max>-?\d+(?:[.,]\d+)?)",
        tail,
        flags=re.IGNORECASE,
    )
    ref_min = _to_float(ref_match.group("min")) if ref_match else None
    ref_max = _to_float(ref_match.group("max")) if ref_match else None
    before_ref = tail[: ref_match.start()].strip() if ref_match else tail
    note = tail[ref_match.end() :].strip(" ;,-.") if ref_match else ""

    parts = before_ref.split()
    if len(parts) < 2:
        return None

    first_token = parts[0].strip(" ;,-.")
    if _looks_like_unit_token(first_token):
        unit = first_token
        name = " ".join(parts[1:]).strip(" .:-")
    else:
        unit = ""
        name = before_ref.strip(" .:-")
    if not name:
        return None

    normalized_name = _normalize_name(name)
    if _should_ignore_line(normalized_name):
        return None

    return {
        "name": normalized_name,
        "value": value,
        "unit": unit,
        "refMin": ref_min,
        "refMax": ref_max,
        "note": _clean_analyte_note(normalized_name, unit, note),
    }


def _looks_like_unit_token(token: str) -> bool:
    normalized = _normalize_for_match(token)
    common_units = {
        "u/l",
        "ui/l",
        "g/dl",
        "mg/dl",
        "mmol/l",
        "g/l",
        "fl",
        "pg",
        "%",
        "mil/ul",
        "mil/µl",
        "milhoes/ul",
        "milhoes/µl",
    }
    if normalized in common_units:
        return True
    return any(marker in token for marker in ("/", "%", "µ"))


def _extract_pending_analyte(name_line: str, detail_line: str) -> Dict[str, Any] | None:
    if _is_metadata_line(detail_line):
        detail_match = re.match(
            r"^(?:resultado)\s*[:.]*\s*(?P<value>-?\d+(?:[.,]\d+)?)\s*(?P<tail>.*)$",
            detail_line,
            flags=re.IGNORECASE,
        )
        if not detail_match:
            return None
        value = _to_float(detail_match.group("value"))
        if value is None:
            return None
        unit, ref_min, ref_max, note = _parse_tail((detail_match.group("tail") or "").strip())
        normalized_name = _normalize_name(name_line.strip(" .:-"))
        return {
            "name": normalized_name,
            "value": value,
            "unit": unit,
            "refMin": ref_min,
            "refMax": ref_max,
            "note": _clean_analyte_note(normalized_name, unit, note),
        }

    inline_match = re.search(r"(?P<value>-?\d+(?:[.,]\d+)?)\s+(?P<tail>.+)$", detail_line)
    if not inline_match:
        return None

    value = _to_float(inline_match.group("value"))
    if value is None:
        return None

    unit, ref_min, ref_max, note = _parse_tail((inline_match.group("tail") or "").strip())
    normalized_name = _normalize_name(name_line.strip(" .:-"))
    return {
        "name": normalized_name,
        "value": value,
        "unit": unit,
        "refMin": ref_min,
        "refMax": ref_max,
        "note": _clean_analyte_note(normalized_name, unit, note),
    }


def _augment_last_analyte_with_reference(
    records: Dict[Tuple[str, str, str], ParsedRecord],
    last_record_key: Tuple[str, str, str] | None,
    line: str,
) -> bool:
    if last_record_key is None:
        return False

    record = records.get(last_record_key)
    if record is None or not record.analytes:
        return False

    analyte = record.analytes[-1]
    if analyte.get("refMin") is not None or analyte.get("refMax") is not None:
        return False

    if _is_metadata_line(line):
        return False

    ref_min, ref_max, unit = _extract_reference_only(line)
    if ref_min is None and ref_max is None:
        return False

    analyte["refMin"] = ref_min
    analyte["refMax"] = ref_max
    if unit and not analyte.get("unit"):
        analyte["unit"] = unit
    return True


def _looks_like_reference_only_line(line: str) -> bool:
    ref_min, ref_max, _unit = _extract_reference_only(line)
    if ref_min is None and ref_max is None:
        return False
    prefix = re.split(r"-?\d+(?:[.,]\d+)?\s*(?:-|a|até|ate|to)", line, maxsplit=1, flags=re.IGNORECASE)[0]
    return not re.search(r"[A-Za-zÀ-ÿ]", prefix)


def _looks_like_known_analyte_header(line: str) -> bool:
    normalized = _normalize_for_match(line)
    if not normalized:
        return False
    if normalized in KNOWN_ANALYTE_ALIASES:
        return True

    pieces = [piece for piece in re.split(r"[^A-Za-zÀ-ÿ0-9]+", normalized) if piece]
    if not pieces:
        return False
    joined_pairs = {" ".join(pieces[i : i + 2]) for i in range(len(pieces) - 1)}
    candidate_names = set(pieces) | joined_pairs
    return any(candidate in KNOWN_ANALYTE_ALIASES for candidate in candidate_names)


def _extract_reference_only(line: str) -> Tuple[float | None, float | None, str]:
    ref_match = re.search(
        r"(?P<min>-?\d+(?:[.,]\d+)?)\s*(?:-|a|até|ate|to)\s*(?P<max>-?\d+(?:[.,]\d+)?)",
        line,
        flags=re.IGNORECASE,
    )
    if not ref_match:
        return None, None, ""

    ref_min = _to_float(ref_match.group("min"))
    ref_max = _to_float(ref_match.group("max"))
    tail = line[ref_match.end() :].strip(" ;,-.")
    unit_tokens = []
    for token in tail.split():
        if re.search(r"\d", token):
            break
        unit_tokens.append(token)
    return ref_min, ref_max, " ".join(unit_tokens).strip(" ;,-.")


def _looks_like_analyte_header(line: str) -> bool:
    normalized = _normalize_for_match(line)
    if not normalized or re.search(r"\d", normalized):
        return False
    if _is_metadata_line(line) or _should_ignore_line(line):
        return False

    words = normalized.split()
    if len(words) > 4:
        return False

    if normalized in KNOWN_ANALYTE_ALIASES:
        return True

    return line.isupper() and len(words) <= 3


def _is_metadata_line(line: str) -> bool:
    normalized = _normalize_for_match(line)
    return any(normalized.startswith(prefix) for prefix in METADATA_PREFIXES)


def _parse_tail(tail: str) -> Tuple[str, float | None, float | None, str]:
    if not tail:
        return "", None, None, ""

    ref_match = re.search(
        r"(?P<min>-?\d+(?:[.,]\d+)?)\s*(?:-|a|até|ate|to)\s*(?P<max>-?\d+(?:[.,]\d+)?)",
        tail,
        flags=re.IGNORECASE,
    )
    ref_min = _to_float(ref_match.group("min")) if ref_match else None
    ref_max = _to_float(ref_match.group("max")) if ref_match else None

    unit_part = tail
    note = ""
    if ref_match:
        unit_part = tail[: ref_match.start()].strip()
        note = tail[ref_match.end() :].strip(" ;,-.")
    else:
        parts = tail.split()
        if parts and parts[-1].lower() in STATUS_TOKENS:
            note = parts[-1]
            unit_part = " ".join(parts[:-1]).strip()

    unit_tokens = []
    for token in unit_part.split():
        if re.search(r"\d", token):
            break
        unit_tokens.append(token)
    unit = " ".join(unit_tokens).strip(" ;,-.")
    if note:
        note = note.strip(" ;,-.")
    elif unit_part and unit_part != unit:
        note = unit_part[len(unit) :].strip(" ;,-.")

    return unit, ref_min, ref_max, note


def _clean_analyte_note(name: str, unit: str, note: str) -> str:
    cleaned = note.strip(" ;,-.")
    if not cleaned:
        return ""

    normalized_note = _normalize_for_match(cleaned)
    normalized_unit = _normalize_for_match(unit)
    normalized_name = _normalize_for_match(name)

    removable_parts = [part for part in (normalized_unit, normalized_name) if part]
    if normalized_note in removable_parts:
        return ""

    pieces = [piece for piece in re.split(r"\s+", normalized_note) if piece]
    filtered_pieces = [piece for piece in pieces if piece not in {part for part in removable_parts if " " not in part}]
    filtered_note = " ".join(filtered_pieces).strip()
    if not filtered_note:
        return ""

    if filtered_note in STATUS_TOKENS:
        return filtered_note

    if filtered_note == normalized_note:
        return cleaned

    return ""


def _infer_record_context(
    analyte_name: str,
    current_panel: str,
    current_subgroup: str,
    current_exam_type: str,
) -> Tuple[str, str, str]:
    normalized = _normalize_for_match(analyte_name)

    hemograma_groups = {
        "hemacias": "Eritrograma",
        "eritrocitos": "Eritrograma",
        "hemoglobina": "Eritrograma",
        "hematocrito": "Eritrograma",
        "vcm": "Eritrograma",
        "hcm": "Eritrograma",
        "chcm": "Eritrograma",
        "rdw": "Eritrograma",
        "leucocitos": "Leucograma",
        "neutrofilos": "Leucograma",
        "linfocitos": "Leucograma",
        "monocitos": "Leucograma",
        "eosinofilos": "Leucograma",
        "basofilos": "Leucograma",
        "plaquetas": "Plaquetas",
        "vpm": "Plaquetas",
    }
    for keyword, subgroup in hemograma_groups.items():
        if keyword in normalized:
            return "hemograma", subgroup, "Hemograma completo"

    for keyword, (panel_key, exam_type) in PANEL_KEYWORDS.items():
        if keyword.strip() and keyword in normalized:
            if current_panel != "outros" and panel_key != "hemograma":
                subgroup = current_subgroup if current_panel == "hemograma" else ""
                return current_panel, subgroup, current_exam_type
            subgroup = current_subgroup if panel_key == "hemograma" else ""
            return panel_key, subgroup, exam_type

    return current_panel, current_subgroup, current_exam_type


def _normalize_name(name: str) -> str:
    cleaned = re.sub(r"\s+", " ", name).strip()
    replacements = {
        "creat.": "Creatinina",
        "creat": "Creatinina",
        "creatinina": "Creatinina",
        "uréia": "Ureia",
        "ureia": "Ureia",
        "uréia/bun": "Ureia",
        "ureia/bun": "Ureia",
        "leucocitos": "Leucócitos",
        "hemacias": "Hemácias",
    }
    return replacements.get(_normalize_for_match(cleaned), cleaned)


def _to_float(value: str | None) -> float | None:
    if value is None:
        return None
    normalized = str(value).strip()
    if "," in normalized and "." in normalized:
        if normalized.rfind(",") > normalized.rfind("."):
            normalized = normalized.replace(".", "").replace(",", ".")
        else:
            normalized = normalized.replace(",", "")
    elif normalized.count(",") > 1:
        normalized = normalized.replace(".", "").replace(",", ".")
    elif normalized.count(".") >= 1 and "," not in normalized:
        parts = normalized.split(".")
        if all(part.isdigit() for part in parts) and len(parts[-1]) == 3:
            normalized = "".join(parts)
    else:
        normalized = normalized.replace(",", ".")
    try:
        return float(normalized)
    except ValueError:
        return None


def normalize_numeric_value(value: str | None) -> float | None:
    return _to_float(value)


def parse_reference_range(reference_text: str) -> ReferenceRange:
    text = (reference_text or "").strip()
    normalized = _normalize_for_match(text)

    between_match = re.search(r"(?P<min>\d+(?:[.,]\d+)?)\s*(?:-|a|ate|até|to)\s*(?P<max>\d+(?:[.,]\d+)?)", normalized)
    if between_match:
        return ReferenceRange(
            reference_text=text,
            reference_min=_to_float(between_match.group("min")),
            reference_max=_to_float(between_match.group("max")),
            reference_operator="between",
        )

    lt_match = re.search(r"(<|<=)\s*(\d+(?:[.,]\d+)?)", normalized)
    if lt_match:
        return ReferenceRange(
            reference_text=text,
            reference_max=_to_float(lt_match.group(2)),
            reference_operator=lt_match.group(1),
        )

    up_to_match = re.search(r"(ate|até)\s*(\d+(?:[.,]\d+)?)", normalized)
    if up_to_match:
        return ReferenceRange(
            reference_text=text,
            reference_max=_to_float(up_to_match.group(2)),
            reference_operator="<=",
        )

    return ReferenceRange(reference_text=text)


def detect_lab_layout(raw_text: str, document_regions: Optional[Iterable[Dict[str, Any]]] = None) -> str:
    source = raw_text
    if document_regions:
        source = "\n".join(str(region.get("text", "")) for region in document_regions) or raw_text
    normalized = _normalize_for_match(unidecode(source.lower()))

    # Exact substring matching in priority order (most specific lab first).
    for lab, patterns in LAB_LAYOUT_KEYWORDS.items():
        if any(pattern in normalized for pattern in patterns):
            return lab
    return "unknown"


def _normalize_sex(raw_value: str) -> str:
    normalized = _normalize_for_match(raw_value)
    if normalized in {"m", "macho", "masculino"}:
        return "M"
    if normalized in {"f", "femea", "fêmea", "feminino"}:
        return "F"
    return "unknown"


def _extract_metadata(lines: List[str], laboratory: str) -> PageMetadata:
    metadata = PageMetadata(laboratory=laboratory)
    for line in lines:
        norm = _normalize_for_match(line)
        if ":" not in line:
            continue
        key, value = [piece.strip() for piece in line.split(":", 1)]
        key_norm = _normalize_for_match(key)
        if "paciente" in key_norm:
            metadata.patient_name = value
        elif "especie" in key_norm:
            metadata.species = value
        elif "raca" in key_norm:
            metadata.breed = value
        elif "sexo" in key_norm:
            metadata.sex = _normalize_sex(value)
        elif "idade" in key_norm:
            metadata.age = value
        elif "tutor" in key_norm or "propriet" in key_norm:
            metadata.tutor = value
        elif "veterin" in key_norm:
            metadata.veterinarian = value
        elif "clinica" in key_norm:
            metadata.clinic = value
        elif "protocolo" in key_norm or "codigo" in key_norm:
            metadata.protocol = value

        date_match = re.findall(r"\d{2}/\d{2}/\d{4}", line)
        for found in date_match:
            iso = _to_iso_date(found)
            if iso not in metadata.exam_dates:
                metadata.exam_dates.append(iso)
    return metadata



class BaseParser:
    laboratory: str = "unknown"

    def parse(
        self,
        raw_text: str,
        exam_date: str,
        document_regions: Optional[Iterable[Dict[str, Any]]] = None,
    ) -> List[Dict[str, Any]]:
        return []


class VetexParser(BaseParser):
    """Parser for Vetex lab format (Esquina dos Bichos / Porto Alegre).

    This lab emits PDFs where each analyte block is laid out as:
        VALUE [UNIT]
        REF_MIN a REF_MAX [UNIT]   (optional)
        Analyte name...........    (name ends with 3+ dots)

    Leukogram differential lines use the format:
        REL% ABS/µL
    Flagged values are prefixed with "*".
    """

    laboratory = "vetex"

    _NAME_RE = re.compile(r'^(.+?)\s*\.{3,}\s*$')
    _LEUKO_DIFF_RE = re.compile(r'^(\d[\d,.]*)\s*%\s+(\d[\d,.]*)\s*/[µu]?[Ll]', re.I)
    _FLAGGED_RE = re.compile(r'^\*\s*(\d[\d,.]*)\s+(.*)\s*$')
    _REF_A_RE = re.compile(r'^(\d[\d,.]*)\s+a\s+(\d[\d,.]*)\s*(.*)', re.I)
    _VALUE_RE = re.compile(r'^(\d[\d,.]*)\s*(.*)\s*$')

    _NOISE_STARTS = (
        "valores de referencia",
        "valor de referencia",
        "int ref.",
        "vlr ref.",
        "material...",
        "metodologia",
        "equipamento",
        "volume da amostra",
        "volume do tubo",
        "em todos os hemogramas",
        "assinado eletronicamente",
        "avenida prot",
        "petropolis",
        "telefone:",
        "portoalegre@",
        "cep:",
    )

    _SECTION_MAP: Dict[str, Tuple[str, str, str]] = {
        "eritrograma": ("hemograma", "Eritrograma", "Hemograma completo"),
        "leucograma": ("hemograma", "Leucograma", "Hemograma completo"),
        "plaquetas": ("hemograma", "Plaquetas", "Hemograma completo"),
        "analise fisica": ("urinalise", "Análise Física", "Urinálise"),
        "analise bioquimica": ("urinalise", "Análise Bioquímica", "Urinálise"),
        "analise microscopica": ("urinalise", "Análise Microscópica", "Urinálise"),
    }

    # Maps normalized exam header → (canonical_name, panel, subgroup, exam_type).
    # canonical_name="" means the name comes from the name-line, not the header.
    _EXAM_HEADER_MAP: Dict[str, Tuple[str, str, str, str]] = {
        "alt/tgp": ("ALT", "hepatica", "", "Perfil hepático"),
        "alt": ("ALT", "hepatica", "", "Perfil hepático"),
        "ast/tgo": ("AST/TGO", "hepatica", "", "Perfil hepático"),
        "fosfatase alcalina": ("Fosfatase Alcalina", "hepatica", "", "Perfil hepático"),
        "creatinina": ("Creatinina", "renal", "", "Função renal e eletrólitos"),
        "ureia": ("Ureia", "renal", "", "Função renal e eletrólitos"),
        "ureia/bun": ("Ureia", "renal", "", "Função renal e eletrólitos"),
        "glicose": ("Glicose", "glicemia", "", "Glicemia e controle glicêmico"),
        "glicemia": ("Glicose", "glicemia", "", "Glicemia e controle glicêmico"),
        "fosforo": ("Fósforo", "renal", "", "Função renal e eletrólitos"),
        "calcio ionico": ("Cálcio Iônico", "renal", "", "Função renal e eletrólitos"),
        "sdma": ("SDMA", "renal", "", "Função renal e eletrólitos"),
        "proteina total e fracoes": ("", "bioquimica", "", "Bioquímica básica"),
        "hemograma": ("", "hemograma", "", "Hemograma completo"),
        "urinalise": ("", "urinalise", "", "Urinálise"),
    }

    _SKIP_SECTIONS = frozenset({
        "urocultura", "antibiograma", "cultura fungica", "dermatofitos",
        "citologia", "histopatologia", "pcr", "babesia", "leishmaniose",
        "brucella", "pesquisa de acaros",
    })

    _META_KEYS: Dict[str, str] = {
        "nome do paciente": "patient_name",
        "nome do responsavel": "tutor",
        "especie": "species",
        "raca": "breed",
        "sexo": "sex",
        "idade": "age",
        "medico veterinario": "veterinarian",
        "clinica veterinaria": "clinic",
    }

    def parse(
        self,
        raw_text: str,
        exam_date: str,
        document_regions: Optional[Iterable[Dict[str, Any]]] = None,
    ) -> List[Dict[str, Any]]:
        lines = _prepare_lines(raw_text, document_regions=document_regions)
        if not lines:
            return []

        metadata = self._extract_meta(lines)
        pdf_date = metadata.exam_dates[0] if metadata.exam_dates else exam_date

        records: Dict[Tuple[str, str, str], ParsedRecord] = {}
        current_panel = "outros"
        current_subgroup = ""
        current_exam_type = "Exames laboratoriais importados por PDF"
        current_exam_header: Optional[str] = None
        skipping = False
        buf: List[Tuple[str, str]] = []  # (raw_line, classification)

        for line in lines:
            if _should_ignore_line(line):
                continue
            norm = _normalize_for_match(unidecode(line))

            if self._is_noise(norm):
                continue

            # Section subsection headers: ERITROGRAMA, LEUCOGRAMA, etc.
            if norm in self._SECTION_MAP:
                current_panel, current_subgroup, current_exam_type = self._SECTION_MAP[norm]
                current_exam_header = None
                skipping = False
                buf.clear()
                continue

            # Exam panel headers: ALT/TGP, HEMOGRAMA, etc.
            if norm in self._EXAM_HEADER_MAP:
                canonical, panel, subgroup, exam_type = self._EXAM_HEADER_MAP[norm]
                if panel:
                    current_exam_header = canonical or None
                    current_panel, current_subgroup, current_exam_type = panel, subgroup, exam_type
                skipping = False
                buf.clear()
                continue

            # Skip unsupported section types (PCR, cytology, antibiogram, etc.)
            if any(kw in norm for kw in self._SKIP_SECTIONS):
                skipping = True
                buf.clear()
                continue

            if skipping:
                continue

            # Name line: ends with 3+ dots
            name_m = self._NAME_RE.match(line)
            if name_m:
                raw_name = name_m.group(1).strip()
                norm_name = _normalize_for_match(unidecode(raw_name))

                # Volume lines (sample/tube volume) → skip
                if norm_name.startswith("volume"):
                    buf.clear()
                    continue

                # Observation labels → collect buffered obs text
                if norm_name.startswith("observa") or norm_name.startswith("avalia"):
                    obs = " ".join(raw for raw, cls in buf if cls == "obs")
                    if obs:
                        # "Observações série vermelha" → erythrogram; "série branca" → leukogram
                        if "serie vermelha" in norm_name:
                            obs_key = ("hemograma", "Eritrograma", "Hemograma completo")
                        elif "serie branca" in norm_name:
                            obs_key = ("hemograma", "Leucograma", "Hemograma completo")
                        else:
                            obs_key = (current_panel, current_subgroup, current_exam_type)
                        rec = records.setdefault(
                            obs_key, ParsedRecord(panel=obs_key[0], subgroup=obs_key[1], exam_type=obs_key[2])
                        )
                        rec.observations.append(obs)
                    buf.clear()
                    continue

                # "Resultado.................." → use the current exam header as name
                is_resultado = norm_name.startswith("resultado")
                analyte_name = current_exam_header if (is_resultado and current_exam_header) else raw_name

                analyte = self._build_analyte(analyte_name, buf)
                if analyte:
                    inferred_panel, inferred_subgroup, inferred_exam_type = self._infer_context(
                        analyte_name, current_panel, current_subgroup, current_exam_type
                    )
                    key = (inferred_panel, inferred_subgroup, inferred_exam_type)
                    rec = records.setdefault(
                        key, ParsedRecord(panel=key[0], subgroup=key[1], exam_type=key[2])
                    )
                    rec.analytes.append(analyte)

                buf.clear()
                if is_resultado:
                    current_exam_header = None
                continue

            # Classify remaining lines as value/reference/observation candidates
            cls = self._classify(line, norm)
            if cls:
                buf.append((line, cls))
            elif not _is_metadata_line(line):
                buf.append((line, "obs"))

        result = [rec.to_payload(pdf_date) for rec in records.values() if rec.analytes]
        for r in result:
            r["laboratory"] = self.laboratory
            r["metadata"] = metadata.model_dump()
        return result

    # ------------------------------------------------------------------
    # Classification helpers
    # ------------------------------------------------------------------

    def _is_noise(self, norm: str) -> bool:
        return any(norm.startswith(p) for p in self._NOISE_STARTS)

    def _classify(self, line: str, norm: str) -> Optional[str]:
        """Returns 'leuko', 'ref', 'flagged', 'val', or None."""
        if self._LEUKO_DIFF_RE.match(line):
            return "leuko"
        if self._FLAGGED_RE.match(line):
            return "flagged"
        if self._REF_A_RE.match(norm):
            return "ref"
        if self._VALUE_RE.match(line):
            return "val"
        return None

    # ------------------------------------------------------------------
    # Analyte building
    # ------------------------------------------------------------------

    def _build_analyte(self, name: str, buf: List[Tuple[str, str]]) -> Optional[Dict[str, Any]]:
        value_entry: Optional[Tuple[str, str]] = None
        ref_entry: Optional[Tuple[str, str]] = None

        for raw, cls in reversed(buf):
            if cls == "ref" and ref_entry is None:
                ref_entry = (raw, cls)
            elif cls in ("val", "leuko", "flagged") and value_entry is None:
                value_entry = (raw, cls)
            if value_entry and ref_entry:
                break

        # Positional fallback: two consecutive value lines → earlier=value, later=reference
        if value_entry and not ref_entry:
            val_lines = [(r, c) for r, c in buf if c in ("val", "leuko", "flagged")]
            if len(val_lines) >= 2:
                ref_entry = val_lines[-1]
                value_entry = val_lines[-2]

        if not value_entry:
            return None

        val_line, val_cls = value_entry
        value, unit, flagged = self._parse_value(val_line, val_cls)
        if value is None:
            return None

        ref_min, ref_max, ref_unit = self._parse_ref(ref_entry[0] if ref_entry else None)
        final_unit = unit or ref_unit

        analyte: Dict[str, Any] = {
            "name": _normalize_name(name),
            "value": value,
            "unit": final_unit,
            "refMin": ref_min,
            "refMax": ref_max,
            "note": "flagged" if flagged else "",
        }

        if val_cls == "leuko":
            m = self._LEUKO_DIFF_RE.match(val_line)
            if m:
                analyte.update({
                    "relative_value": _to_float(m.group(1)),
                    "relative_unit": "%",
                    "absolute_value": _to_float(m.group(2)),
                    "absolute_unit": "/µL",
                    "value": _to_float(m.group(1)),
                    "unit": "%",
                })

        return analyte

    def _parse_value(self, line: str, cls: str) -> Tuple[Optional[float], str, bool]:
        if cls == "flagged":
            m = self._FLAGGED_RE.match(line)
            if m:
                return _to_float(m.group(1)), m.group(2).strip(), True
        elif cls == "leuko":
            m = self._LEUKO_DIFF_RE.match(line)
            if m:
                return _to_float(m.group(1)), "%", False
        else:
            m = self._VALUE_RE.match(line)
            if m:
                unit = m.group(2).strip()
                return _to_float(m.group(1)), unit, False
        return None, "", False

    def _parse_ref(self, line: Optional[str]) -> Tuple[Optional[float], Optional[float], str]:
        if not line:
            return None, None, ""
        norm = _normalize_for_match(unidecode(line))
        m = self._REF_A_RE.match(norm)
        if m:
            return _to_float(m.group(1)), _to_float(m.group(2)), m.group(3).strip()
        return None, None, ""

    # ------------------------------------------------------------------
    # Context inference (subgroup override for hemogram analytes)
    # ------------------------------------------------------------------

    def _infer_context(
        self,
        name: str,
        current_panel: str,
        current_subgroup: str,
        current_exam_type: str,
    ) -> Tuple[str, str, str]:
        norm = _normalize_for_match(unidecode(name))
        if "plaqueta" in norm:
            return "hemograma", "Plaquetas", "Hemograma completo"
        if "proteina plasmatica" in norm:
            return "hemograma", "Eritrograma", "Hemograma completo"
        return _infer_record_context(name, current_panel, current_subgroup, current_exam_type)

    # ------------------------------------------------------------------
    # Metadata extraction (handles Vetex multi-line key/value layout)
    # ------------------------------------------------------------------

    def _extract_meta(self, lines: List[str]) -> PageMetadata:
        metadata = PageMetadata(laboratory=self.laboratory)
        for i, line in enumerate(lines):
            # Date extraction from any line
            for dm in re.finditer(r'\b(\d{2}/\d{2}/\d{4})\b', line):
                iso = _to_iso_date(dm.group(1))
                if iso not in metadata.exam_dates:
                    metadata.exam_dates.append(iso)

            # Support both "Key: value" lines and standalone key lines whose
            # trailing colon was stripped by _prepare_lines (e.g. "Nome do Paciente")
            if ":" in line:
                colon_idx = line.index(":")
                key_raw = line[:colon_idx].strip()
                val_raw = line[colon_idx + 1:].strip()
            else:
                key_raw = line.strip()
                val_raw = ""

            key_norm = _normalize_for_match(unidecode(key_raw))

            # Value may be on the next line (multi-line Vetex layout)
            if not val_raw and i + 1 < len(lines):
                candidate = lines[i + 1].strip()
                # Only use next line as value if it looks like a plain name/word
                if candidate and not re.search(r'[:.]', candidate[:6]):
                    val_raw = candidate

            for key_prefix, attr in self._META_KEYS.items():
                if key_norm.startswith(key_prefix):
                    if attr == "sex":
                        setattr(metadata, attr, _normalize_sex(val_raw))
                    elif val_raw:
                        setattr(metadata, attr, val_raw)
                    break

        # Normalize species to canonical form
        if metadata.species:
            sp = _normalize_for_match(unidecode(metadata.species))
            if any(k in sp for k in ("felina", "felino", "gato")):
                metadata.species = "Felina"
            elif any(k in sp for k in ("canina", "canino", "cao", "cachorro")):
                metadata.species = "Canina"

        return metadata


def _build_layout_parser(lab_layout: str) -> BaseParser:
    return VetexParser()
