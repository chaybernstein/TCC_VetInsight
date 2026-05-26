"""Training pipeline for feline CKD risk models using longitudinal lab data."""

from __future__ import annotations

import argparse
import json
import logging
import pickle
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

TargetMode = Literal["current_ckd", "future_ckd_12m"]
ModelType = Literal["random_forest", "logistic_regression"]

REQUIRED_COLUMNS = {
    "patient_id",
    "exam_date",
    "age",
    "creatinine",
    "BUN",
    "USG",
    "weight",
    "CKD_label",
}
OPTIONAL_COLUMNS = {"proteinuria", "SDMA"}
NUMERIC_COLUMNS = {"age", "creatinine", "BUN", "USG", "weight", "CKD_label", *OPTIONAL_COLUMNS}


@dataclass
class TrainingArtifacts:
    """Container with persisted outputs from a training run."""

    output_dir: Path
    metrics: dict[str, Any]
    features: list[str]
    target_column: str


def load_and_validate_dataset(csv_path: str) -> tuple[pd.DataFrame, list[str]]:
    """Load CSV, validate schema and coerce data types required by the pipeline."""
    df = pd.read_csv(csv_path)
    missing = sorted(REQUIRED_COLUMNS - set(df.columns))
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    available_optional = [name for name in sorted(OPTIONAL_COLUMNS) if name in df.columns]

    df = df.copy()
    df["exam_date"] = pd.to_datetime(df["exam_date"], errors="coerce")
    invalid_dates = int(df["exam_date"].isna().sum())
    if invalid_dates:
        logger.warning("Found %s rows with invalid exam_date; they will be dropped.", invalid_dates)
        df = df.dropna(subset=["exam_date"])

    for col in sorted(NUMERIC_COLUMNS.intersection(df.columns)):
        df[col] = pd.to_numeric(df[col], errors="coerce")
        missing_after = int(df[col].isna().sum())
        if missing_after:
            logger.warning("Column '%s' has %s missing/invalid values after numeric conversion.", col, missing_after)

    unknown_cols = sorted(set(df.columns) - REQUIRED_COLUMNS - OPTIONAL_COLUMNS)
    if unknown_cols:
        logger.warning("Dataset has %s extra columns not used directly by training: %s", len(unknown_cols), unknown_cols)

    df = df.sort_values(["patient_id", "exam_date"]).reset_index(drop=True)
    return df, available_optional


def _rolling_slope(values: pd.Series) -> float:
    clean = values.dropna()
    if len(clean) < 2:
        return np.nan
    x = np.arange(len(clean), dtype=float)
    slope, _intercept = np.polyfit(x, clean.to_numpy(dtype=float), 1)
    return float(slope)


def build_longitudinal_features(df: pd.DataFrame, optional_features: list[str]) -> pd.DataFrame:
    """Create per-exam temporal features using each patient's own historical records."""
    feature_df = df.copy()
    grp = feature_df.groupby("patient_id", sort=False)

    for col in ["creatinine", "BUN", "USG", "weight"]:
        feature_df[f"prev_{col}"] = grp[col].shift(1)
        feature_df[f"delta_{col}"] = feature_df[col] - feature_df[f"prev_{col}"]

    feature_df["days_since_prev"] = grp["exam_date"].diff().dt.days
    feature_df["n_prior_exams"] = grp.cumcount()

    feature_df["creatinine_mean_3"] = grp["creatinine"].transform(lambda s: s.rolling(3, min_periods=1).mean())
    feature_df["BUN_mean_3"] = grp["BUN"].transform(lambda s: s.rolling(3, min_periods=1).mean())
    feature_df["USG_mean_3"] = grp["USG"].transform(lambda s: s.rolling(3, min_periods=1).mean())
    feature_df["weight_mean_3"] = grp["weight"].transform(lambda s: s.rolling(3, min_periods=1).mean())

    feature_df["max_creatinine_so_far"] = grp["creatinine"].cummax()
    feature_df["max_BUN_so_far"] = grp["BUN"].cummax()
    feature_df["min_USG_so_far"] = grp["USG"].cummin()

    feature_df["weight_change_from_first"] = feature_df["weight"] - grp["weight"].transform("first")
    feature_df["creatinine_change_from_first"] = feature_df["creatinine"] - grp["creatinine"].transform("first")
    feature_df["BUN_change_from_first"] = feature_df["BUN"] - grp["BUN"].transform("first")
    feature_df["USG_change_from_first"] = feature_df["USG"] - grp["USG"].transform("first")

    feature_df["creatinine_slope"] = grp["creatinine"].transform(lambda s: s.rolling(3, min_periods=2).apply(_rolling_slope, raw=False))
    feature_df["BUN_slope"] = grp["BUN"].transform(lambda s: s.rolling(3, min_periods=2).apply(_rolling_slope, raw=False))
    feature_df["USG_slope"] = grp["USG"].transform(lambda s: s.rolling(3, min_periods=2).apply(_rolling_slope, raw=False))

    for col in optional_features:
        feature_df[col] = pd.to_numeric(feature_df[col], errors="coerce")

    return feature_df


def build_future_target(df: pd.DataFrame, horizon_days: int = 365) -> pd.Series:
    """Return 1 when CKD appears within horizon days after current exam in same patient."""
    result = pd.Series(data=0, index=df.index, dtype=int)

    for _patient_id, idx in df.groupby("patient_id", sort=False).groups.items():
        patient_rows = df.loc[idx].sort_values("exam_date")
        dates = patient_rows["exam_date"].to_numpy()
        labels = patient_rows["CKD_label"].fillna(0).astype(int).to_numpy()

        for pos in range(len(patient_rows)):
            end_date = dates[pos] + np.timedelta64(horizon_days, "D")
            future_mask = (dates > dates[pos]) & (dates <= end_date)
            has_future_ckd = int(np.any(labels[future_mask] == 1))
            result.loc[patient_rows.index[pos]] = has_future_ckd

    return result


def build_training_frame(df: pd.DataFrame, target_mode: TargetMode, optional_features: list[str]) -> tuple[pd.DataFrame, str]:
    """Create model-ready frame and target column according to selected training mode."""
    if target_mode == "current_ckd":
        target_column = "current_ckd"
        work_df = df.copy()
        work_df[target_column] = work_df["CKD_label"].fillna(0).astype(int)
        return work_df, target_column

    if target_mode == "future_ckd_12m":
        logger.warning(
            "Modo 'future_ckd_12m' requer dados clínicos reais com acompanhamento longitudinal confirmado. "
            "Com dados sintéticos as métricas não têm validade clínica."
        )
        target_column = "future_ckd_12m"
        work_df = df.copy()
        work_df[target_column] = build_future_target(work_df, horizon_days=365)
        baseline_count = len(work_df)
        work_df = work_df[work_df["CKD_label"].fillna(0).astype(int) == 0].copy()
        logger.info(
            "Filtered rows for future risk mode: kept %s of %s rows with CKD_label == 0.",
            len(work_df),
            baseline_count,
        )
        return work_df, target_column

    raise ValueError(f"Unsupported target mode: {target_mode}")


def get_feature_columns(optional_features: list[str]) -> list[str]:
    """Return the set of feature columns used in model training."""
    features = [
        "age",
        "creatinine",
        "BUN",
        "USG",
        "weight",
        *optional_features,
        "prev_creatinine",
        "prev_BUN",
        "prev_USG",
        "prev_weight",
        "delta_creatinine",
        "delta_BUN",
        "delta_USG",
        "delta_weight",
        "days_since_prev",
        "n_prior_exams",
        "creatinine_mean_3",
        "BUN_mean_3",
        "USG_mean_3",
        "weight_mean_3",
        "max_creatinine_so_far",
        "max_BUN_so_far",
        "min_USG_so_far",
        "weight_change_from_first",
        "creatinine_change_from_first",
        "BUN_change_from_first",
        "USG_change_from_first",
        "creatinine_slope",
        "BUN_slope",
        "USG_slope",
    ]
    return features


def split_by_patient(df: pd.DataFrame, test_size: float, random_state: int) -> tuple[np.ndarray, np.ndarray]:
    """Split rows using patient_id groups to prevent leakage across train and test."""
    from sklearn.model_selection import GroupShuffleSplit

    splitter = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=random_state)
    train_idx, test_idx = next(splitter.split(df, groups=df["patient_id"]))
    return train_idx, test_idx


def build_model(model_type: ModelType, random_state: int) -> Any:
    """Create training pipeline with imputation and selected classifier."""
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.impute import SimpleImputer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import Pipeline

    if model_type == "random_forest":
        estimator = RandomForestClassifier(
            n_estimators=300,
            random_state=random_state,
            class_weight="balanced",
            min_samples_leaf=2,
        )
    elif model_type == "logistic_regression":
        estimator = LogisticRegression(
            max_iter=2000,
            class_weight="balanced",
            random_state=random_state,
        )
    else:
        raise ValueError(f"Unsupported model_type: {model_type}")

    return Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("model", estimator),
        ]
    )


def evaluate_model(model: Any, x_test: pd.DataFrame, y_test: pd.Series) -> tuple[dict[str, Any], pd.DataFrame]:
    """Compute classification metrics and return detailed predictions."""
    from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score

    y_pred = model.predict(x_test)
    if hasattr(model, "predict_proba"):
        y_score = model.predict_proba(x_test)[:, 1]
    else:
        y_score = model.decision_function(x_test)

    auc: float | None
    if len(np.unique(y_test)) < 2:
        auc = None
        logger.warning("ROC AUC is undefined because y_test has a single class.")
    else:
        auc = float(roc_auc_score(y_test, y_score))

    metrics: dict[str, Any] = {
        "roc_auc": auc,
        "precision": float(precision_score(y_test, y_pred, zero_division=0)),
        "recall": float(recall_score(y_test, y_pred, zero_division=0)),
        "f1_score": float(f1_score(y_test, y_pred, zero_division=0)),
        "confusion_matrix": confusion_matrix(y_test, y_pred).tolist(),
        "test_size": int(len(y_test)),
        "positive_rate_test": float(np.mean(y_test)),
    }

    preds = pd.DataFrame(
        {
            "y_true": y_test,
            "y_pred": y_pred,
            "y_score": y_score,
        },
        index=y_test.index,
    )
    return metrics, preds


def extract_feature_importance(model: Any, feature_names: list[str]) -> pd.DataFrame:
    """Extract ranked feature importance or coefficients when available."""
    estimator = model.named_steps["model"]
    if hasattr(estimator, "feature_importances_"):
        values = estimator.feature_importances_
    elif hasattr(estimator, "coef_"):
        values = np.abs(estimator.coef_[0])
    else:
        return pd.DataFrame(columns=["feature", "importance"])

    imp = pd.DataFrame({"feature": feature_names, "importance": values})
    return imp.sort_values("importance", ascending=False).reset_index(drop=True)


def persist_artifacts(
    output_dir: str,
    model: Any,
    metrics: dict[str, Any],
    predictions: pd.DataFrame,
    feature_names: list[str],
    feature_importance: pd.DataFrame,
    target_mode: str = "current_ckd",
) -> TrainingArtifacts:
    """Persist model, features, metrics and predictions for reproducible runs."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    with open(out / "model.pkl", "wb") as f:
        pickle.dump(model, f)

    with open(out / "features.json", "w", encoding="utf-8") as f:
        json.dump(feature_names, f, indent=2)

    metrics_with_mode = {**metrics, "target_mode": target_mode}
    with open(out / "metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics_with_mode, f, indent=2)

    predictions.to_csv(out / "test_predictions.csv", index=True)
    feature_importance.to_csv(out / "feature_importance.csv", index=False)

    return TrainingArtifacts(
        output_dir=out,
        metrics=metrics,
        features=feature_names,
        target_column="",
    )


def train_ckd_model(
    data_path: str,
    output_dir: str,
    target_mode: TargetMode,
    model_type: ModelType,
    test_size: float = 0.25,
    random_state: int = 42,
) -> TrainingArtifacts:
    """Run end-to-end training for feline CKD current status or future risk prediction."""
    raw_df, optional_features = load_and_validate_dataset(data_path)
    fe_df = build_longitudinal_features(raw_df, optional_features=optional_features)
    training_df, target_col = build_training_frame(fe_df, target_mode=target_mode, optional_features=optional_features)

    features = get_feature_columns(optional_features)
    train_idx, test_idx = split_by_patient(training_df, test_size=test_size, random_state=random_state)

    x_train = training_df.iloc[train_idx][features]
    y_train = training_df.iloc[train_idx][target_col].astype(int)
    x_test = training_df.iloc[test_idx][features]
    y_test = training_df.iloc[test_idx][target_col].astype(int)

    model = build_model(model_type=model_type, random_state=random_state)
    model.fit(x_train, y_train)

    metrics, predictions = evaluate_model(model, x_test=x_test, y_test=y_test)
    predictions = predictions.copy()
    predictions["patient_id"] = training_df.iloc[test_idx]["patient_id"].values
    predictions["exam_date"] = training_df.iloc[test_idx]["exam_date"].dt.strftime("%Y-%m-%d").values
    feature_importance = extract_feature_importance(model, features)

    artifacts = persist_artifacts(
        output_dir=output_dir,
        model=model,
        metrics=metrics,
        predictions=predictions,
        feature_names=features,
        feature_importance=feature_importance,
        target_mode=target_mode,
    )
    artifacts.target_column = target_col
    return artifacts


def build_arg_parser() -> argparse.ArgumentParser:
    """Build CLI argument parser for CKD model training."""
    parser = argparse.ArgumentParser(description="Train feline CKD model from longitudinal laboratory dataset.")
    parser.add_argument("--data", required=True, help="Path to longitudinal CSV dataset.")
    parser.add_argument("--target", choices=["current_ckd", "future_ckd_12m"], default="current_ckd")
    parser.add_argument("--model", choices=["random_forest", "logistic_regression"], default="random_forest")
    parser.add_argument("--output-dir", default="output/ckd_training")
    parser.add_argument("--test-size", type=float, default=0.25)
    parser.add_argument("--random-state", type=int, default=42)
    return parser


def main() -> None:
    """CLI entrypoint for feline CKD model training."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s - %(message)s")
    args = build_arg_parser().parse_args()

    artifacts = train_ckd_model(
        data_path=args.data,
        output_dir=args.output_dir,
        target_mode=args.target,
        model_type=args.model,
        test_size=args.test_size,
        random_state=args.random_state,
    )

    logger.info("Training completed with target=%s.", artifacts.target_column)
    logger.info("Artifacts saved to: %s", artifacts.output_dir)
    logger.info("Metrics: %s", artifacts.metrics)


if __name__ == "__main__":
    main()
