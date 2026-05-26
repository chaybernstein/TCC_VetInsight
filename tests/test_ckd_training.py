from __future__ import annotations

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd
import pytest

from vetinsight.ckd_training import (
    build_future_target,
    build_longitudinal_features,
    build_training_frame,
    split_by_patient,
)


def test_build_future_target_flags_transition_within_365_days() -> None:
    df = pd.DataFrame(
        {
            "patient_id": ["p1", "p1", "p1", "p2", "p2"],
            "exam_date": pd.to_datetime(["2025-01-01", "2025-06-01", "2026-01-01", "2025-01-05", "2025-09-10"]),
            "age": [8, 8.4, 8.9, 5, 5.5],
            "creatinine": [1.3, 1.5, 1.9, 1.0, 1.1],
            "BUN": [28, 34, 45, 20, 22],
            "USG": [1.04, 1.035, 1.028, 1.05, 1.049],
            "weight": [4.8, 4.7, 4.6, 4.2, 4.3],
            "CKD_label": [0, 0, 1, 0, 0],
        }
    ).sort_values(["patient_id", "exam_date"])

    target = build_future_target(df)
    assert target.tolist() == [1, 1, 0, 0, 0]

    feature_df = build_longitudinal_features(df, optional_features=[])
    train_df, target_col = build_training_frame(feature_df, target_mode="future_ckd_12m", optional_features=[])

    assert target_col == "future_ckd_12m"
    assert set(train_df["CKD_label"].unique()) == {0}
    assert train_df[target_col].tolist() == [1, 1, 0, 0]


def test_patient_split_has_no_overlap_and_features_are_created() -> None:
    pytest.importorskip("sklearn")

    df = pd.DataFrame(
        {
            "patient_id": ["a", "a", "b", "b", "c", "c"],
            "exam_date": pd.to_datetime(
                ["2025-01-01", "2025-04-01", "2025-02-01", "2025-05-01", "2025-03-01", "2025-06-01"]
            ),
            "age": [6, 6.2, 7, 7.3, 9, 9.4],
            "creatinine": [1.1, 1.2, 1.3, 1.5, 1.7, 1.8],
            "BUN": [21, 24, 33, 37, 44, 49],
            "USG": [1.05, 1.048, 1.041, 1.038, 1.032, 1.029],
            "weight": [4.9, 4.8, 4.7, 4.6, 4.5, 4.4],
            "CKD_label": [0, 0, 0, 1, 1, 1],
            "proteinuria": [0.1, 0.2, None, 0.3, 0.4, None],
        }
    )

    fe_df = build_longitudinal_features(df, optional_features=["proteinuria"])

    assert "prev_creatinine" in fe_df.columns
    assert "delta_BUN" in fe_df.columns
    assert "creatinine_slope" in fe_df.columns
    assert "proteinuria" in fe_df.columns

    train_idx, test_idx = split_by_patient(fe_df, test_size=0.34, random_state=123)
    train_patients = set(fe_df.iloc[train_idx]["patient_id"])
    test_patients = set(fe_df.iloc[test_idx]["patient_id"])
    assert train_patients.isdisjoint(test_patients)
