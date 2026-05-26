"""Gera CSV sintético para treino do modelo future_ckd_12m.

Pacientes "em progressão": iniciam com CKD_label=0 e transitam para CKD_label=1
na visita 5 ou 6, dando ao build_future_target() janelas de 365 dias para aprender.

Pacientes "estáveis": CKD_label=0 em todas as visitas.

Uso:
    python generate_future_ckd_data.py
    python generate_future_ckd_data.py --out data/synthetic_future_ckd.csv --seed 42
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


# Visitas a cada ~4 meses por 20 meses (6 visitas total).
# Com CKD_label=1 na visita 5, as visitas 2-4 ficam dentro da janela de 365 dias
# e são marcadas como future_ckd_12m=1 pelo build_future_target().
_VISIT_OFFSETS_DAYS = [0, 122, 244, 366, 488, 610]


def _stable_patient(patient_id: str, start: pd.Timestamp, rng: np.random.Generator) -> list[dict]:
    age_base = float(rng.uniform(2, 9))
    creat = float(rng.uniform(0.8, 1.35))
    bun = float(rng.uniform(18, 27))
    usg = float(rng.uniform(1.042, 1.060))
    weight = float(rng.uniform(3.5, 6.0))
    sdma = float(rng.uniform(4, 11))
    prot = float(rng.uniform(0.04, 0.14))

    rows = []
    for offset in _VISIT_OFFSETS_DAYS:
        rows.append({
            "patient_id": patient_id,
            "exam_date": (start + pd.Timedelta(days=offset)).strftime("%Y-%m-%d"),
            "age": round(age_base + offset / 365, 1),
            "creatinine": round(float(rng.normal(creat, 0.04)), 2),
            "BUN": round(float(rng.normal(bun, 1.0)), 1),
            "USG": round(float(np.clip(rng.normal(usg, 0.001), 1.010, 1.070)), 3),
            "weight": round(float(rng.normal(weight, 0.10)), 2),
            "SDMA": round(float(rng.normal(sdma, 0.8)), 1),
            "proteinuria": round(float(np.clip(rng.normal(prot, 0.015), 0.01, 0.30)), 2),
            "CKD_label": 0,
        })
    return rows


def _progressing_patient(patient_id: str, start: pd.Timestamp, rng: np.random.Generator) -> list[dict]:
    """Inicia próximo ao limite superior normal e cruza o limiar na visita 5."""
    age_base = float(rng.uniform(7, 14))
    creat_start = float(rng.uniform(1.30, 1.65))
    bun_start = float(rng.uniform(25, 34))
    usg_start = float(rng.uniform(1.030, 1.044))
    weight_start = float(rng.uniform(3.0, 5.5))
    sdma_start = float(rng.uniform(12, 18))

    # Slopes suficientes para cruzar ~1.80 mg/dL na visita 5
    creat_slope = float(rng.uniform(0.09, 0.18))
    bun_slope = float(rng.uniform(4.5, 9.0))
    usg_slope = float(rng.uniform(-0.0030, -0.0014))
    sdma_slope = float(rng.uniform(2.5, 5.0))
    prot_slope = float(rng.uniform(0.025, 0.055))

    rows = []
    for visit_i, offset in enumerate(_VISIT_OFFSETS_DAYS):
        creat = creat_start + creat_slope * visit_i + float(rng.normal(0, 0.04))
        bun = bun_start + bun_slope * visit_i + float(rng.normal(0, 1.0))
        usg = float(np.clip(usg_start + usg_slope * visit_i + rng.normal(0, 0.001), 1.006, 1.060))
        sdma = sdma_start + sdma_slope * visit_i + float(rng.normal(0, 0.8))
        prot = float(np.clip(0.10 + prot_slope * visit_i + rng.normal(0, 0.015), 0.01, 0.80))
        weight = float(np.clip(weight_start - 0.06 * visit_i + rng.normal(0, 0.10), 1.5, 9.0))

        # CKD diagnosticado quando creatinina cruza 1.80 mg/dL (IRIS Stage 1 felino)
        ckd_label = 1 if creat >= 1.80 and visit_i >= 4 else 0

        rows.append({
            "patient_id": patient_id,
            "exam_date": (start + pd.Timedelta(days=offset)).strftime("%Y-%m-%d"),
            "age": round(age_base + offset / 365, 1),
            "creatinine": round(creat, 2),
            "BUN": round(bun, 1),
            "USG": round(usg, 3),
            "weight": round(weight, 2),
            "SDMA": round(sdma, 1),
            "proteinuria": round(prot, 2),
            "CKD_label": ckd_label,
        })
    return rows


def generate(n_stable: int = 150, n_progressing: int = 100, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    base_date = pd.Timestamp("2022-01-01")
    all_rows: list[dict] = []

    for i in range(n_stable):
        start = base_date + pd.Timedelta(days=int(rng.integers(0, 365)))
        all_rows.extend(_stable_patient(f"STBL{i:03d}", start, rng))

    for i in range(n_progressing):
        start = base_date + pd.Timedelta(days=int(rng.integers(0, 365)))
        all_rows.extend(_progressing_patient(f"PROG{i:03d}", start, rng))

    df = pd.DataFrame(all_rows)
    df = df.sort_values(["patient_id", "exam_date"]).reset_index(drop=True)
    return df


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera CSV sintético para treino future_ckd_12m.")
    parser.add_argument("--out", default="data/synthetic_future_ckd.csv")
    parser.add_argument("--n-stable", type=int, default=150)
    parser.add_argument("--n-progressing", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    df = generate(n_stable=args.n_stable, n_progressing=args.n_progressing, seed=args.seed)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out, index=False)

    total = len(df)
    positives = int(df["CKD_label"].sum())
    patients = df["patient_id"].nunique()
    print(f"Gerado: {args.out}")
    print(f"  Pacientes: {patients}  |  Exames: {total}  |  CKD_label=1: {positives} ({positives/total*100:.1f}%)")


if __name__ == "__main__":
    main()
