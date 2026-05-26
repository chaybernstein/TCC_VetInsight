"""Configurações centrais do VetInsight.

Este arquivo concentra parâmetros que podem ser ajustados sem alterar
regras de negócio em outros módulos.
"""

from dataclasses import dataclass, field
from typing import Dict, Optional


@dataclass
class AppConfig:
    """Configuração principal da aplicação."""

    spacy_model: str = "pt_core_news_sm"
    csv_path: str = "data/vetinsight_records.csv"
    sqlite_path: str = "data/vetinsight.db"
    documents_dir: str = "data/patient_documents"
    output_dir: str = "output"

    # Faixas de referência configuráveis (exemplo didático; substitua por referências clínicas validadas).
    reference_ranges: Dict[str, Dict[str, Optional[float]]] = field(
        default_factory=lambda: {
            "ALT": {"ref_min": None, "ref_max": None},
            "AST": {"ref_min": None, "ref_max": None},
            "UREIA": {"ref_min": None, "ref_max": None},
            "UREIA_BUN": {"ref_min": None, "ref_max": None},
            "CREATININA": {"ref_min": None, "ref_max": None},
            "DENSIDADE_URINARIA": {"ref_min": None, "ref_max": None},
            "PROTEINA_URINARIA": {"ref_min": None, "ref_max": None},
            "IDADE": {"ref_min": None, "ref_max": None},
            "PESO": {"ref_min": None, "ref_max": None},
            "TEMPERATURA": {"ref_min": None, "ref_max": None},
        }
    )

    # Regras de alerta configuráveis.
    alert_rules: Dict[str, Dict[str, Optional[float]]] = field(
        default_factory=lambda: {
            "ALT": {"max": 100.0, "min": None},
            "CREATININA": {"max": 1.8, "min": None},
            "UREIA": {"max": None, "min": None},
            "PESO": {"max": None, "min": None},
            "TEMPERATURA": {"max": 39.5, "min": 37.5},
        }
    )
