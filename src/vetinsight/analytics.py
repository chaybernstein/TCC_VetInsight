"""Módulo analítico: tendência, média móvel, regressão linear e anomalias."""

from __future__ import annotations

from typing import Dict, List

import numpy as np
import pandas as pd


class Analytics:
    @staticmethod
    def compute_time_series(df: pd.DataFrame, metric_name: str) -> pd.DataFrame:
        ts = df[df["name"].str.upper() == metric_name.upper()].sort_values("exam_date").copy()
        if ts.empty:
            return ts

        ts["moving_avg_3"] = ts["value"].rolling(window=3, min_periods=1).mean()

        # Regressão linear simples sobre índice temporal (0..n-1)
        x = np.arange(len(ts))
        y = ts["value"].astype(float).values
        if len(ts) >= 2:
            coef = np.polyfit(x, y, 1)
            ts["trend_line"] = coef[0] * x + coef[1]
        else:
            ts["trend_line"] = y

        return ts

    @staticmethod
    def detect_anomalies(ts_df: pd.DataFrame, method: str = "zscore", threshold: float = 2.0) -> pd.DataFrame:
        if ts_df.empty:
            return ts_df

        ts_df = ts_df.copy()
        if method == "iqr":
            q1, q3 = ts_df["value"].quantile(0.25), ts_df["value"].quantile(0.75)
            iqr = q3 - q1
            lower = q1 - 1.5 * iqr
            upper = q3 + 1.5 * iqr
            ts_df["is_anomaly"] = (ts_df["value"] < lower) | (ts_df["value"] > upper)
        else:
            std = ts_df["value"].std(ddof=0)
            if std == 0:
                ts_df["is_anomaly"] = False
            else:
                z = (ts_df["value"] - ts_df["value"].mean()) / std
                ts_df["is_anomaly"] = z.abs() > threshold
        return ts_df

    @staticmethod
    def generate_rule_alerts(df: pd.DataFrame, alert_rules: Dict[str, Dict[str, float]]) -> List[str]:
        alerts: List[str] = []
        if df.empty:
            return alerts

        latest = df.sort_values("exam_date").groupby("name", as_index=False).tail(1)
        for _, row in latest.iterrows():
            name = str(row["name"]).upper()
            value = float(row["value"])
            rule = alert_rules.get(name)
            if not rule:
                continue

            min_v = rule.get("min")
            max_v = rule.get("max")
            if min_v is not None and value < min_v:
                alerts.append(f"Alerta: {name} abaixo do limite mínimo ({value} < {min_v}).")
            if max_v is not None and value > max_v:
                alerts.append(f"Alerta: {name} acima do limite máximo ({value} > {max_v}).")
        return alerts
