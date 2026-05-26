from __future__ import annotations

import json
import logging
import pickle
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

REQUIRED_FEATURES = ["creatinine", "urea", "sdma", "phosphorus"]

_DEFAULT_MODEL_DIR = Path(__file__).resolve().parents[3] / "output" / "ckd_training"
_DEFAULT_FUTURE_MODEL_DIR = Path(__file__).resolve().parents[3] / "output" / "ckd_training_future"


@dataclass
class FeatureBuildResult:
    features: Dict[str, float]
    used_exams: List[Dict[str, Any]]
    missing_features: List[str]


class CkdFeatureService:
    """Builds normalized CKD features from raw pet records."""

    FEATURE_ALIASES = {
        "creatinina": "creatinine",
        "creatinine": "creatinine",
        "ureia": "urea",
        "urea": "urea",
        "sdma": "sdma",
        "fosforo": "phosphorus",
        "fósforo": "phosphorus",
        "phosphorus": "phosphorus",
    }

    # Maps analyte names from exam records to training DataFrame column names
    TRAINING_FEATURE_MAP = {
        "creatinina": "creatinine",
        "creatinine": "creatinine",
        "ureia": "BUN",
        "urea": "BUN",
        "bun": "BUN",
        "usg": "USG",
        "densidade urinaria": "USG",
        "densidade urinária": "USG",
        "urine specific gravity": "USG",
        "peso": "weight",
        "weight": "weight",
        "idade": "age",
        "age": "age",
        "sdma": "SDMA",
        "proteinuria": "proteinuria",
        "proteinúria": "proteinuria",
    }

    def build(self, records: List[Dict[str, Any]]) -> FeatureBuildResult:
        latest_by_feature: Dict[str, Dict[str, Any]] = {}
        for record in sorted(records, key=lambda item: str(item.get("examDate", "")), reverse=True):
            for analyte in record.get("analytes", []):
                normalized_name = self._normalize_name(analyte.get("name", ""))
                feature_name = self.FEATURE_ALIASES.get(normalized_name)
                if feature_name is None or feature_name in latest_by_feature:
                    continue
                latest_by_feature[feature_name] = {
                    "examId": record.get("id"),
                    "name": feature_name,
                    "value": analyte.get("value"),
                    "unit": analyte.get("unit", ""),
                    "examDate": record.get("examDate"),
                }

        features = {name: float(meta["value"]) for name, meta in latest_by_feature.items() if meta.get("value") is not None}
        used_exams = [latest_by_feature[name] for name in sorted(latest_by_feature.keys())]
        missing = [feature for feature in REQUIRED_FEATURES if feature not in features]
        return FeatureBuildResult(features=features, used_exams=used_exams, missing_features=missing)

    def build_for_model(self, records: List[Dict[str, Any]], patient_id: str = "p") -> Dict[str, float]:
        """Build full longitudinal feature vector from all exam records for model inference.

        Mirrors the feature engineering in ckd_training.build_longitudinal_features().
        Missing analytes become NaN; the model pipeline's SimpleImputer handles them.
        """
        from vetinsight.ckd_training import build_longitudinal_features, get_feature_columns

        _REQUIRED_COLS = ["creatinine", "BUN", "USG", "weight"]

        rows = []
        for record in sorted(records, key=lambda r: str(r.get("examDate", ""))):
            row: Dict[str, Any] = {"patient_id": patient_id, "exam_date": record.get("examDate")}
            for analyte in record.get("analytes", []):
                normalized = self._normalize_name(analyte.get("name", ""))
                training_col = self.TRAINING_FEATURE_MAP.get(normalized)
                if training_col and analyte.get("value") is not None:
                    try:
                        row[training_col] = float(analyte["value"])
                    except (ValueError, TypeError):
                        pass
            rows.append(row)

        if not rows:
            return {}

        df = pd.DataFrame(rows)
        df["exam_date"] = pd.to_datetime(df["exam_date"], errors="coerce")
        df = df.sort_values("exam_date").reset_index(drop=True)

        # Ensure all columns needed by build_longitudinal_features exist
        for col in _REQUIRED_COLS + ["SDMA", "proteinuria"]:
            if col not in df.columns:
                df[col] = np.nan

        fe_df = build_longitudinal_features(df, optional_features=["SDMA", "proteinuria"])
        feature_cols = get_feature_columns(optional_features=["SDMA", "proteinuria"])

        latest = fe_df.iloc[-1]
        result: Dict[str, float] = {}
        for col in feature_cols:
            val = latest[col] if col in latest.index else np.nan
            result[col] = float(val) if not pd.isna(val) else float("nan")
        return result

    @staticmethod
    def _normalize_name(name: str) -> str:
        return str(name or "").strip().lower()


class CkdModelClient:
    """Loads the trained CKD model from disk and runs inference via predict_proba."""

    model_type = "feline_ckd"
    model_version = "1.0.0"

    def __init__(self, model_dir: str | Path | None = None) -> None:
        model_path = Path(model_dir) if model_dir else _DEFAULT_MODEL_DIR
        pkl_path = model_path / "model.pkl"
        features_path = model_path / "features.json"
        metrics_path = model_path / "metrics.json"

        if not pkl_path.exists():
            raise FileNotFoundError(
                f"Modelo CKD não encontrado em {pkl_path}. "
                "Execute 'python train_ckd_model.py' para gerar o artefato."
            )

        with open(pkl_path, "rb") as f:
            self._model = pickle.load(f)

        with open(features_path, encoding="utf-8") as f:
            self._feature_names: List[str] = json.load(f)

        self._target_mode: str = "current_ckd"
        if metrics_path.exists():
            with open(metrics_path, encoding="utf-8") as f:
                metrics = json.load(f)
                self._target_mode = metrics.get("target_mode", "current_ckd")

        if self._target_mode == "future_ckd_12m":
            logger.warning(
                "CkdModelClient: modelo carregado foi treinado em modo 'future_ckd_12m', "
                "que não foi validado com dados clínicos reais. Scores não têm validade clínica."
            )

    def predict(self, features: Dict[str, float]) -> Dict[str, Any]:
        if not features:
            raise ValueError("No features provided")

        # Build the feature matrix in the exact column order used during training;
        # features absent from the dict become NaN and are handled by the pipeline's SimpleImputer.
        x = pd.DataFrame([{name: features.get(name, np.nan) for name in self._feature_names}])
        prob = float(self._model.predict_proba(x)[0, 1])

        if prob >= 0.7:
            level = "high"
        elif prob >= 0.4:
            level = "moderate"
        else:
            level = "low"

        result: Dict[str, Any] = {
            "riskScore": round(prob, 4),
            "riskLevel": level,
            "modelType": self.model_type,
            "modelVersion": self.model_version,
            "predictionDate": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        }
        if self._target_mode == "future_ckd_12m":
            result["clinicalWarning"] = (
                "Modelo treinado no modo prospectivo (future_ckd_12m) sem validação clínica real."
            )
        return result
