"""Visualização de séries temporais clínicas."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


class Visualizer:
    def __init__(self, output_dir: str) -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def plot_metric_evolution(self, ts_df: pd.DataFrame, metric_name: str) -> str:
        if ts_df.empty:
            raise ValueError(f"Sem dados para o indicador {metric_name}.")

        fig, ax = plt.subplots(figsize=(8, 4))
        ax.plot(ts_df["exam_date"], ts_df["value"], marker="o", label="Valor")

        if "moving_avg_3" in ts_df.columns:
            ax.plot(ts_df["exam_date"], ts_df["moving_avg_3"], linestyle="--", label="Média móvel (3)")

        if "trend_line" in ts_df.columns:
            ax.plot(ts_df["exam_date"], ts_df["trend_line"], linestyle=":", label="Tendência linear")

        anomalies = ts_df[ts_df.get("is_anomaly", False) == True]
        if not anomalies.empty:
            ax.scatter(anomalies["exam_date"], anomalies["value"], color="red", label="Anomalia", zorder=5)

        ax.set_title(f"Evolução de {metric_name}")
        ax.set_xlabel("Data")
        ax.set_ylabel("Valor")
        ax.legend()
        ax.grid(alpha=0.2)

        out_path = self.output_dir / f"{metric_name.lower()}_timeseries.png"
        fig.tight_layout()
        fig.savefig(out_path)
        plt.close(fig)
        return str(out_path)
