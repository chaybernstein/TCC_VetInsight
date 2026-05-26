"""Normalização de vocabulário clínico veterinário com suporte a abreviações."""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Mapping, MutableMapping, Set


@dataclass
class VetTerminology:
    """Mantém um léxico de sinônimos para padronização de termos clínicos.

    A ideia é permitir agrupar exames/termos equivalentes (incluindo abreviações
    e apelidos) sem depender exclusivamente de fine-tuning de modelo.
    """

    aliases: MutableMapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.aliases:
            self.aliases = {self._normalize_key(k): self._normalize_key(v) for k, v in self.aliases.items()}
        else:
            self.aliases = self._default_aliases()

    @staticmethod
    def _normalize_key(term: str) -> str:
        compact = re.sub(r"\s+", " ", term.strip().upper())
        return compact.replace("-", " ")

    def canonicalize(self, term: str) -> str:
        key = self._normalize_key(term)
        return self.aliases.get(key, key)

    def are_equivalent(self, left: str, right: str) -> bool:
        return self.canonicalize(left) == self.canonicalize(right)

    def register_aliases(self, pairs: Mapping[str, str]) -> None:
        for source, target in pairs.items():
            self.aliases[self._normalize_key(source)] = self._normalize_key(target)

    def group_terms(self, terms: Iterable[str]) -> Dict[str, List[str]]:
        groups: Dict[str, Set[str]] = defaultdict(set)
        for term in terms:
            canonical = self.canonicalize(term)
            groups[canonical].add(term)
        return {canonical: sorted(variants) for canonical, variants in groups.items()}

    @classmethod
    def _default_aliases(cls) -> Dict[str, str]:
        return {
            # Hepático
            "ALT": "ALANINA AMINOTRANSFERASE",
            "TGP": "ALANINA AMINOTRANSFERASE",
            "ALANINA AMINOTRANSFERASE": "ALANINA AMINOTRANSFERASE",
            # Renal
            "URÉIA": "UREIA",
            "UREA": "UREIA",
            "BUN": "UREIA",
            "CREAT": "CREATININA",
            "CREATININE": "CREATININA",
            # Vias de administração
            "IV": "INTRAVENOSO",
            "EV": "INTRAVENOSO",
            "INTRAVENOSO": "INTRAVENOSO",
            "ENDOVENOSO": "INTRAVENOSO",
            # Exemplo laboratorial comum
            "DENSIDADE URINÁRIA": "DENSIDADE URINARIA",
            "URINE DENSITY": "DENSIDADE URINARIA",
        }
