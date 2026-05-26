"""Seeder para pacientes felinos sintéticos de validação CKD."""

from __future__ import annotations

from vetinsight.config import AppConfig
from vetinsight.data_store import DataStore


def main() -> None:
    config = AppConfig()
    store = DataStore(csv_path=config.csv_path, sqlite_path=config.sqlite_path)
    summary = store.seed_ckd_test_dataset()
    print(
        "Seed CKD concluído:",
        f"{summary['patients']} pacientes, {summary['visits']} visitas e {summary['analytes']} resultados laboratoriais.",
    )


if __name__ == "__main__":
    main()
