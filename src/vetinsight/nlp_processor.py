"""Processamento NLP para limpeza, normalização e extração de entidades clínicas."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

import spacy
from spacy.language import Language
from spacy.pipeline import EntityRuler

from vetinsight.terminology import VetTerminology


class NLPProcessor:
    """Encapsula uso de spaCy para pré-processamento e extração de entidades."""

    KNOWN_ANALYTES = {
        "ALT",
        "TGP",
        "AST",
        "UREIA",
        "BUN",
        "CREATININA",
        "DENSIDADE URINÁRIA",
        "PROTEÍNA URINÁRIA",
        "IDADE",
        "PESO",
        "TEMPERATURA",
    }

    def __init__(self, model_name: str = "pt_core_news_sm") -> None:
        self.nlp = self._load_model(model_name)
        self.terminology = VetTerminology()
        self._add_patterns()

    def _load_model(self, model_name: str) -> Language:
        try:
            return spacy.load(model_name)
        except Exception:
            # Fallback para pipeline em branco.
            return spacy.blank("pt")

    def _add_patterns(self) -> None:
        if "entity_ruler" in self.nlp.pipe_names:
            return

        ruler = self.nlp.add_pipe("entity_ruler")
        assert isinstance(ruler, EntityRuler)
        patterns = [
            {"label": "ANALITO", "pattern": "ALT"},
            {"label": "ANALITO", "pattern": "AST"},
            {"label": "ANALITO", "pattern": "ureia"},
            {"label": "ANALITO", "pattern": "bun"},
            {"label": "ANALITO", "pattern": "creatinina"},
            {"label": "ANALITO", "pattern": "densidade urinária"},
            {"label": "ANALITO", "pattern": "proteína urinária"},
            {"label": "ANALITO", "pattern": "idade"},
            {"label": "ANALITO", "pattern": "peso"},
            {"label": "ANALITO", "pattern": "temperatura"},
        ]
        ruler.add_patterns(patterns)

    @staticmethod
    def clean_text(text: str) -> str:
        text = re.sub(r"\s+", " ", text).strip()
        return text

    @staticmethod
    def _to_float(raw_value: str) -> Optional[float]:
        try:
            return float(raw_value.replace(",", "."))
        except ValueError:
            return None

    def normalize_name(self, name: str) -> str:
        normalized = self.terminology.canonicalize(name)
        aliases = {
            "UREIA": "UREIA_BUN",
            "DENSIDADE URINARIA": "DENSIDADE_URINARIA",
            "PROTEÍNA URINÁRIA": "PROTEINA_URINARIA",
            "PROTEINA URINARIA": "PROTEINA_URINARIA",
            "URINARY PROTEIN": "PROTEINA_URINARIA",
            "IDADE": "IDADE",
            "PESO": "PESO",
        }
        return aliases.get(normalized, normalized)

    def normalize_unit(self, name: str, unit: str) -> str:
        normalized_name = self.normalize_name(name)
        u = unit.strip().replace("µ", "u")
        if normalized_name in {"CREATININA", "UREIA", "UREIA_BUN"}:
            return "mg/dL" if not u else u
        if normalized_name == "DENSIDADE_URINARIA":
            return "g/mL" if not u else u
        if normalized_name == "PESO":
            return "kg" if not u else u
        if normalized_name == "IDADE":
            return "anos" if not u else u
        return u

    def extract_measurements(self, text: str) -> List[Dict[str, Any]]:
        """Extrai pares nome/valor/unidade por regex orientada por entidades spaCy."""
        cleaned = self.clean_text(text)
        doc = self.nlp(cleaned)

        candidate_names = {ent.text.upper() for ent in doc.ents if ent.label_ == "ANALITO"}
        # Inclui analitos conhecidos para não perder parâmetros quando o NER detectar
        # apenas parte deles (ex.: "ALT" detectado e "Creatinina" não detectada).
        candidate_names |= self.KNOWN_ANALYTES

        measurements: List[Dict[str, Any]] = []
        for name in sorted(candidate_names):
            pattern = rf"{re.escape(name)}\s*[:=]?\s*(\d+[\.,]?\d*)\s*([A-Za-z/%°]+)?"
            match = re.search(pattern, cleaned, flags=re.IGNORECASE)
            if not match:
                continue

            parsed = self._to_float(match.group(1))
            if parsed is None:
                continue

            normalized_name = self.normalize_name(name)
            unit = self.normalize_unit(normalized_name, match.group(2) or "")
            measurements.append(
                {
                    "name": normalized_name,
                    "value": parsed,
                    "unit": unit,
                    "ref_min": None,
                    "ref_max": None,
                }
            )

        return measurements

    def extract_clinical_fields(self, text: str) -> Dict[str, Any]:
        """Extrai campos clínicos prioritários do texto OCR/parseado."""
        fields: Dict[str, Any] = {
            "creatinine": None,
            "urea_bun": None,
            "urine_density": None,
            "urinary_protein": None,
            "age": None,
            "weight": None,
        }

        for item in self.extract_measurements(text):
            name = item["name"]
            if name == "CREATININA":
                fields["creatinine"] = item
            elif name in {"UREIA", "UREIA_BUN"}:
                fields["urea_bun"] = item
            elif name == "DENSIDADE_URINARIA":
                fields["urine_density"] = item
            elif name == "PROTEINA_URINARIA":
                fields["urinary_protein"] = item
            elif name == "IDADE":
                fields["age"] = item
            elif name == "PESO":
                fields["weight"] = item

        return fields
