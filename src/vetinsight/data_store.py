"""Persistência em DataFrame, CSV e SQLite."""

from __future__ import annotations

import sqlite3
from datetime import date
from pathlib import Path
from typing import Any, Dict, Iterable, List
from uuid import uuid4

import pandas as pd

from vetinsight.ui import MOCK_TUTORS


class DataStore:
    def __init__(self, csv_path: str, sqlite_path: str) -> None:
        self.csv_path = Path(csv_path)
        self.sqlite_path = Path(sqlite_path)

        self.csv_path.parent.mkdir(parents=True, exist_ok=True)
        self.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_app_schema()

    @staticmethod
    def records_to_dataframe(records: Iterable[Dict[str, Any]]) -> pd.DataFrame:
        rows: List[Dict[str, Any]] = []
        for rec in records:
            base = {
                "pet_id": rec.get("pet_id"),
                "species": rec.get("species"),
                "exam_type": rec.get("exam_type"),
                "exam_date": rec.get("exam_date"),
                "notes": rec.get("notes", ""),
            }
            for m in rec.get("measurements", []):
                rows.append(
                    {
                        **base,
                        "name": m.get("name"),
                        "value": m.get("value"),
                        "unit": m.get("unit"),
                        "ref_min": m.get("ref_min"),
                        "ref_max": m.get("ref_max"),
                    }
                )
        df = pd.DataFrame(rows)
        if not df.empty:
            df["exam_date"] = pd.to_datetime(df["exam_date"], format="mixed")
        return df

    def save_csv(self, df: pd.DataFrame) -> None:
        df.to_csv(self.csv_path, index=False)

    def save_sqlite(self, df: pd.DataFrame, table_name: str = "clinical_measurements") -> None:
        with sqlite3.connect(self.sqlite_path) as conn:
            df.to_sql(table_name, conn, if_exists="replace", index=False)

    def append_records(self, records: Iterable[Dict[str, Any]], table_name: str = "clinical_measurements") -> pd.DataFrame:
        """Acrescenta registros ao CSV e SQLite sem sobrescrever histórico."""
        new_df = self.records_to_dataframe(records)
        if new_df.empty:
            return new_df

        if self.csv_path.exists() and self.csv_path.stat().st_size > 0:
            existing_df = pd.read_csv(self.csv_path)
            combined_df = pd.concat([existing_df, new_df], ignore_index=True)
        else:
            combined_df = new_df

        self.save_csv(combined_df)

        with sqlite3.connect(self.sqlite_path) as conn:
            new_df.to_sql(table_name, conn, if_exists="append", index=False)

        return new_df

    @staticmethod
    def _generate_id(prefix: str) -> str:
        return f"{prefix}{uuid4().hex[:8].upper()}"

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.sqlite_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _ensure_app_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS tutors (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    document_id TEXT NOT NULL,
                    phone TEXT NOT NULL,
                    email TEXT NOT NULL,
                    address TEXT NOT NULL,
                    notes TEXT NOT NULL DEFAULT ''
                );

                CREATE TABLE IF NOT EXISTS pets (
                    id TEXT PRIMARY KEY,
                    tutor_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    species TEXT NOT NULL,
                    breed TEXT NOT NULL,
                    sex TEXT NOT NULL,
                    birth_date TEXT NOT NULL,
                    age_label TEXT NOT NULL,
                    weight REAL,
                    coat TEXT NOT NULL,
                    microchip TEXT NOT NULL,
                    notes TEXT NOT NULL DEFAULT '',
                    FOREIGN KEY (tutor_id) REFERENCES tutors(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS pet_records (
                    id TEXT PRIMARY KEY,
                    pet_id TEXT NOT NULL,
                    exam_date TEXT NOT NULL,
                    panel TEXT NOT NULL,
                    subgroup TEXT NOT NULL DEFAULT '',
                    exam_type TEXT NOT NULL,
                    observations TEXT NOT NULL DEFAULT '',
                    FOREIGN KEY (pet_id) REFERENCES pets(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS record_analytes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    record_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    value REAL,
                    unit TEXT NOT NULL,
                    ref_min REAL,
                    ref_max REAL,
                    note TEXT NOT NULL DEFAULT '',
                    FOREIGN KEY (record_id) REFERENCES pet_records(id) ON DELETE CASCADE
                );
                """
            )
            tutor_count = conn.execute("SELECT COUNT(*) FROM tutors").fetchone()[0]
            if tutor_count == 0:
                self._seed_demo_dataset(conn)
            conn.commit()
        self._refresh_measurements_store()

    def _seed_demo_dataset(self, conn: sqlite3.Connection) -> None:
        for tutor in MOCK_TUTORS:
            conn.execute(
                """
                INSERT INTO tutors (id, name, document_id, phone, email, address, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    tutor["id"],
                    tutor["name"],
                    tutor["documentId"],
                    tutor["phone"],
                    tutor["email"],
                    tutor["address"],
                    tutor.get("notes", ""),
                ),
            )
            for pet in tutor.get("pets", []):
                conn.execute(
                    """
                    INSERT INTO pets (
                        id, tutor_id, name, species, breed, sex, birth_date,
                        age_label, weight, coat, microchip, notes
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        pet["id"],
                        tutor["id"],
                        pet["name"],
                        pet["species"],
                        pet["breed"],
                        pet["sex"],
                        pet["birthDate"],
                        pet["ageLabel"],
                        pet.get("weight"),
                        pet["coat"],
                        pet["microchip"],
                        pet.get("notes", ""),
                    ),
                )
                for record in pet.get("records", []):
                    conn.execute(
                        """
                        INSERT INTO pet_records (id, pet_id, exam_date, panel, subgroup, exam_type, observations)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            record["id"],
                            pet["id"],
                            record["examDate"],
                            record["panel"],
                            record.get("subgroup", ""),
                            record["examType"],
                            record.get("observations", ""),
                        ),
                    )
                    for analyte in record.get("analytes", []):
                        conn.execute(
                            """
                            INSERT INTO record_analytes (record_id, name, value, unit, ref_min, ref_max, note)
                            VALUES (?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                record["id"],
                                analyte["name"],
                                analyte.get("value"),
                                analyte.get("unit", ""),
                                analyte.get("refMin"),
                                analyte.get("refMax"),
                                analyte.get("note", ""),
                            ),
                        )

    def seed_ckd_test_dataset(self) -> Dict[str, int]:
        """Cria/atualiza pacientes sintéticos felinos para teste do modo current_ckd."""
        return self._upsert_synthetic_dataset(_build_ckd_synthetic_rows())

    def seed_future_ckd_test_dataset(self) -> Dict[str, int]:
        """Cria/atualiza pacientes sintéticos felinos para teste do modo future_ckd_12m."""
        return self._upsert_synthetic_dataset(_build_future_ckd_synthetic_rows())

    def _upsert_synthetic_dataset(self, rows: List[Dict[str, Any]]) -> Dict[str, int]:
        created_pets = 0
        created_visits = 0
        created_analytes = 0

        with self._connect() as conn:
            for row in rows:
                tutor_id = row["tutor"]["id"]
                pet_id = row["pet"]["id"]
                records = row["records"]

                conn.execute(
                    """
                    INSERT INTO tutors (id, name, document_id, phone, email, address, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        name = excluded.name,
                        document_id = excluded.document_id,
                        phone = excluded.phone,
                        email = excluded.email,
                        address = excluded.address,
                        notes = excluded.notes
                    """,
                    (
                        tutor_id,
                        row["tutor"]["name"],
                        row["tutor"]["documentId"],
                        row["tutor"]["phone"],
                        row["tutor"]["email"],
                        row["tutor"]["address"],
                        row["tutor"]["notes"],
                    ),
                )
                conn.execute("DELETE FROM pets WHERE id = ?", (pet_id,))
                conn.execute(
                    """
                    INSERT INTO pets (
                        id, tutor_id, name, species, breed, sex, birth_date,
                        age_label, weight, coat, microchip, notes
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        pet_id,
                        tutor_id,
                        row["pet"]["name"],
                        row["pet"]["species"],
                        row["pet"]["breed"],
                        row["pet"]["sex"],
                        row["pet"]["birthDate"],
                        row["pet"]["ageLabel"],
                        row["pet"]["weight"],
                        row["pet"]["coat"],
                        row["pet"]["microchip"],
                        row["pet"]["notes"],
                    ),
                )
                created_pets += 1

                for record in records:
                    conn.execute(
                        """
                        INSERT INTO pet_records (id, pet_id, exam_date, panel, subgroup, exam_type, observations)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            record["id"],
                            pet_id,
                            record["examDate"],
                            record["panel"],
                            record["subgroup"],
                            record["examType"],
                            record["observations"],
                        ),
                    )
                    created_visits += 1
                    for analyte in record["analytes"]:
                        conn.execute(
                            """
                            INSERT INTO record_analytes (record_id, name, value, unit, ref_min, ref_max, note)
                            VALUES (?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                record["id"],
                                analyte["name"],
                                analyte["value"],
                                analyte["unit"],
                                analyte["refMin"],
                                analyte["refMax"],
                                analyte["note"],
                            ),
                        )
                        created_analytes += 1
            conn.commit()
        self._refresh_measurements_store()
        return {"patients": created_pets, "visits": created_visits, "analytes": created_analytes}

    def list_tutors_with_pets(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            tutors = [self._hydrate_tutor(conn, row["id"]) for row in conn.execute("SELECT id FROM tutors ORDER BY name").fetchall()]
        return tutors

    def search_tutors_and_pets(self, term: str) -> List[Dict[str, Any]]:
        normalized = term.strip().lower()
        results: List[Dict[str, Any]] = []
        for tutor in self.list_tutors_with_pets():
            tutor_fields = " ".join(
                str(tutor.get(field, "")) for field in ["name", "documentId", "phone", "email", "address", "notes"]
            ).lower()
            tutor_matched = not normalized or normalized in tutor_fields
            pet_matches = []
            for pet in tutor.get("pets", []):
                pet_fields = " ".join(
                    str(pet.get(field, "")) for field in ["name", "species", "breed", "sex", "microchip", "notes"]
                ).lower()
                if not normalized or tutor_matched or normalized in pet_fields:
                    pet_matches.append(pet)
            if not normalized:
                results.append({"tutor": tutor, "petMatches": tutor.get("pets", []), "tutorMatched": False})
            elif tutor_matched:
                results.append({"tutor": tutor, "petMatches": tutor.get("pets", []), "tutorMatched": True})
            elif pet_matches:
                results.append({"tutor": tutor, "petMatches": pet_matches, "tutorMatched": False})
        return results


    def get_pet(self, pet_id: str) -> Dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT id, species FROM pets WHERE id = ?", (pet_id,)).fetchone()
            if row is None:
                return None
            return {"id": row["id"], "species": row["species"]}

    def get_pet_history(self, pet_id: str) -> Dict[str, Any] | None:
        with self._connect() as conn:
            pet_row = conn.execute("SELECT tutor_id FROM pets WHERE id = ?", (pet_id,)).fetchone()
            if pet_row is None:
                return None
            tutor = self._hydrate_tutor(conn, pet_row["tutor_id"])
            pet = next((item for item in tutor.get("pets", []) if item["id"] == pet_id), None)
            if pet is None:
                return None
            return {"tutor": tutor, "pet": pet}

    def create_tutor_with_pet(self, tutor: Dict[str, Any], pet: Dict[str, Any]) -> Dict[str, Any]:
        tutor_id = tutor.get("id") or self._generate_id("TUT")
        pet_id = pet.get("id") or self._generate_id("PET")

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO tutors (id, name, document_id, phone, email, address, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    tutor_id,
                    tutor["name"],
                    tutor["documentId"],
                    tutor["phone"],
                    tutor["email"],
                    tutor["address"],
                    tutor.get("notes", ""),
                ),
            )
            conn.execute(
                """
                INSERT INTO pets (
                    id, tutor_id, name, species, breed, sex, birth_date,
                    age_label, weight, coat, microchip, notes
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    pet_id,
                    tutor_id,
                    pet["name"],
                    pet["species"],
                    pet["breed"],
                    pet["sex"],
                    pet.get("birthDate") or str(date.today()),
                    pet.get("ageLabel", ""),
                    pet.get("weight"),
                    pet.get("coat", ""),
                    pet.get("microchip", ""),
                    pet.get("notes", ""),
                ),
            )
            conn.commit()
            created_tutor = self._hydrate_tutor(conn, tutor_id)
            created_pet = next(item for item in created_tutor["pets"] if item["id"] == pet_id)
            return {"tutor": created_tutor, "pet": created_pet}

    def add_pet_to_tutor(self, tutor_id: str, pet: Dict[str, Any]) -> Dict[str, Any]:
        with self._connect() as conn:
            tutor_exists = conn.execute("SELECT 1 FROM tutors WHERE id = ?", (tutor_id,)).fetchone()
            if tutor_exists is None:
                raise ValueError("Tutor não encontrado")

            pet_id = pet.get("id") or self._generate_id("PET")
            conn.execute(
                """
                INSERT INTO pets (
                    id, tutor_id, name, species, breed, sex, birth_date,
                    age_label, weight, coat, microchip, notes
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    pet_id,
                    tutor_id,
                    pet["name"],
                    pet["species"],
                    pet["breed"],
                    pet["sex"],
                    pet.get("birthDate") or str(date.today()),
                    pet.get("ageLabel", ""),
                    pet.get("weight"),
                    pet.get("coat", ""),
                    pet.get("microchip", ""),
                    pet.get("notes", ""),
                ),
            )
            conn.commit()
            created_tutor = self._hydrate_tutor(conn, tutor_id)
            created_pet = next(item for item in created_tutor["pets"] if item["id"] == pet_id)
            return {"tutor": created_tutor, "pet": created_pet}

    def add_pet_record(self, pet_id: str, record: Dict[str, Any]) -> Dict[str, Any]:
        return self.add_pet_records(pet_id, [record])

    def add_pet_records(self, pet_id: str, records: List[Dict[str, Any]]) -> Dict[str, Any]:
        with self._connect() as conn:
            pet_row = conn.execute(
                """
                SELECT p.id, p.tutor_id, p.species
                FROM pets p
                WHERE p.id = ?
                """,
                (pet_id,),
            ).fetchone()
            if pet_row is None:
                raise ValueError("Pet não encontrado")

            normalized_records: List[Dict[str, Any]] = []
            for record in records:
                record_id = record.get("id") or self._generate_id("REC")
                conn.execute(
                    """
                    INSERT INTO pet_records (id, pet_id, exam_date, panel, subgroup, exam_type, observations)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        record_id,
                        pet_id,
                        record["examDate"],
                        record["panel"],
                        record.get("subgroup", ""),
                        record["examType"],
                        record.get("observations", ""),
                    ),
                )

                analytes = record.get("analytes", [])
                for analyte in analytes:
                    conn.execute(
                        """
                        INSERT INTO record_analytes (record_id, name, value, unit, ref_min, ref_max, note)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            record_id,
                            analyte["name"],
                            analyte.get("value"),
                            analyte.get("unit", ""),
                            analyte.get("refMin"),
                            analyte.get("refMax"),
                            analyte.get("note", ""),
                        ),
                    )

                normalized_records.append(
                    {
                        "pet_id": pet_id,
                        "species": str(pet_row["species"]).lower(),
                        "exam_type": record["examType"],
                        "exam_date": record["examDate"],
                        "notes": record.get("observations", ""),
                        "measurements": [
                            {
                                "name": analyte["name"],
                                "value": analyte.get("value"),
                                "unit": analyte.get("unit", ""),
                                "ref_min": analyte.get("refMin"),
                                "ref_max": analyte.get("refMax"),
                            }
                            for analyte in analytes
                        ],
                    }
                )

            conn.commit()

        self._refresh_measurements_store()
        return self.get_pet_history(pet_id) or {}

    def update_tutor(self, tutor_id: str, tutor: Dict[str, Any]) -> Dict[str, Any]:
        with self._connect() as conn:
            updated = conn.execute(
                """
                UPDATE tutors
                SET name = ?, document_id = ?, phone = ?, email = ?, address = ?, notes = ?
                WHERE id = ?
                """,
                (
                    tutor["name"],
                    tutor["documentId"],
                    tutor["phone"],
                    tutor["email"],
                    tutor["address"],
                    tutor.get("notes", ""),
                    tutor_id,
                ),
            )
            if updated.rowcount == 0:
                raise ValueError("Tutor não encontrado")
            conn.commit()
            return self._hydrate_tutor(conn, tutor_id)

    def update_pet(self, pet_id: str, pet: Dict[str, Any]) -> Dict[str, Any]:
        with self._connect() as conn:
            pet_row = conn.execute("SELECT tutor_id FROM pets WHERE id = ?", (pet_id,)).fetchone()
            if pet_row is None:
                raise ValueError("Pet não encontrado")
            conn.execute(
                """
                UPDATE pets
                SET name = ?, species = ?, breed = ?, sex = ?, birth_date = ?, age_label = ?,
                    weight = ?, coat = ?, microchip = ?, notes = ?
                WHERE id = ?
                """,
                (
                    pet["name"],
                    pet["species"],
                    pet["breed"],
                    pet["sex"],
                    pet.get("birthDate") or str(date.today()),
                    pet.get("ageLabel", ""),
                    pet.get("weight"),
                    pet.get("coat", ""),
                    pet.get("microchip", ""),
                    pet.get("notes", ""),
                    pet_id,
                ),
            )
            conn.commit()
            tutor = self._hydrate_tutor(conn, pet_row["tutor_id"])
            updated_pet = next(item for item in tutor["pets"] if item["id"] == pet_id)
        self._refresh_measurements_store()
        return {"tutor": tutor, "pet": updated_pet}

    def update_pet_record(self, pet_id: str, record_id: str, record: Dict[str, Any]) -> Dict[str, Any]:
        with self._connect() as conn:
            pet_row = conn.execute("SELECT tutor_id FROM pets WHERE id = ?", (pet_id,)).fetchone()
            if pet_row is None:
                raise ValueError("Pet não encontrado")
            record_row = conn.execute(
                "SELECT id FROM pet_records WHERE id = ? AND pet_id = ?",
                (record_id, pet_id),
            ).fetchone()
            if record_row is None:
                raise ValueError("Registro não encontrado")

            conn.execute(
                """
                UPDATE pet_records
                SET exam_date = ?, panel = ?, subgroup = ?, exam_type = ?, observations = ?
                WHERE id = ?
                """,
                (
                    record["examDate"],
                    record["panel"],
                    record.get("subgroup", ""),
                    record["examType"],
                    record.get("observations", ""),
                    record_id,
                ),
            )
            conn.execute("DELETE FROM record_analytes WHERE record_id = ?", (record_id,))
            for analyte in record.get("analytes", []):
                conn.execute(
                    """
                    INSERT INTO record_analytes (record_id, name, value, unit, ref_min, ref_max, note)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        record_id,
                        analyte["name"],
                        analyte.get("value"),
                        analyte.get("unit", ""),
                        analyte.get("refMin"),
                        analyte.get("refMax"),
                        analyte.get("note", ""),
                    ),
                )
            conn.commit()

        self._refresh_measurements_store()
        return self.get_pet_history(pet_id) or {}

    def delete_tutor(self, tutor_id: str) -> None:
        with self._connect() as conn:
            pet_ids = [row["id"] for row in conn.execute("SELECT id FROM pets WHERE tutor_id = ?", (tutor_id,)).fetchall()]
            if pet_ids:
                placeholders = ",".join("?" for _ in pet_ids)
                record_ids = [
                    row["id"]
                    for row in conn.execute(
                        f"SELECT id FROM pet_records WHERE pet_id IN ({placeholders})",
                        pet_ids,
                    ).fetchall()
                ]
                if record_ids:
                    record_placeholders = ",".join("?" for _ in record_ids)
                    conn.execute(f"DELETE FROM record_analytes WHERE record_id IN ({record_placeholders})", record_ids)
                    conn.execute(f"DELETE FROM pet_records WHERE id IN ({record_placeholders})", record_ids)
                conn.execute(f"DELETE FROM pets WHERE id IN ({placeholders})", pet_ids)
            deleted = conn.execute("DELETE FROM tutors WHERE id = ?", (tutor_id,))
            if deleted.rowcount == 0:
                raise ValueError("Tutor não encontrado")
            conn.commit()
        self._refresh_measurements_store()

    def delete_pet(self, pet_id: str) -> Dict[str, Any]:
        with self._connect() as conn:
            pet_row = conn.execute("SELECT tutor_id FROM pets WHERE id = ?", (pet_id,)).fetchone()
            if pet_row is None:
                raise ValueError("Pet não encontrado")
            record_ids = [
                row["id"] for row in conn.execute("SELECT id FROM pet_records WHERE pet_id = ?", (pet_id,)).fetchall()
            ]
            if record_ids:
                placeholders = ",".join("?" for _ in record_ids)
                conn.execute(f"DELETE FROM record_analytes WHERE record_id IN ({placeholders})", record_ids)
                conn.execute(f"DELETE FROM pet_records WHERE id IN ({placeholders})", record_ids)
            conn.execute("DELETE FROM pets WHERE id = ?", (pet_id,))
            conn.commit()
            tutor = self._hydrate_tutor(conn, pet_row["tutor_id"])
        self._refresh_measurements_store()
        return tutor

    def delete_pet_record(self, pet_id: str, record_id: str) -> Dict[str, Any]:
        with self._connect() as conn:
            pet_row = conn.execute("SELECT tutor_id FROM pets WHERE id = ?", (pet_id,)).fetchone()
            if pet_row is None:
                raise ValueError("Pet não encontrado")
            record_row = conn.execute(
                "SELECT id FROM pet_records WHERE id = ? AND pet_id = ?",
                (record_id, pet_id),
            ).fetchone()
            if record_row is None:
                raise ValueError("Registro não encontrado")
            conn.execute("DELETE FROM record_analytes WHERE record_id = ?", (record_id,))
            conn.execute("DELETE FROM pet_records WHERE id = ?", (record_id,))
            conn.commit()
            tutor = self._hydrate_tutor(conn, pet_row["tutor_id"])
            pet = next((item for item in tutor.get("pets", []) if item["id"] == pet_id), None)
        self._refresh_measurements_store()
        if pet is None:
            return {"tutor": tutor, "pet": None}
        return {"tutor": tutor, "pet": pet}

    def _refresh_measurements_store(self) -> None:
        rows = self._list_measurement_rows()
        df = pd.DataFrame(
            rows,
            columns=["pet_id", "species", "exam_type", "exam_date", "notes", "name", "value", "unit", "ref_min", "ref_max"],
        )
        if not df.empty:
            df["exam_date"] = pd.to_datetime(df["exam_date"], format="mixed")
        self.save_csv(df)
        self.save_sqlite(df)

    def _list_measurement_rows(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    pr.pet_id,
                    p.species,
                    pr.exam_type,
                    pr.exam_date,
                    pr.observations AS notes,
                    ra.name,
                    ra.value,
                    ra.unit,
                    ra.ref_min,
                    ra.ref_max
                FROM pet_records pr
                JOIN pets p ON p.id = pr.pet_id
                JOIN record_analytes ra ON ra.record_id = pr.id
                ORDER BY pr.exam_date ASC, pr.id ASC, ra.id ASC
                """
            ).fetchall()
        return [
            {
                "pet_id": row["pet_id"],
                "species": row["species"],
                "exam_type": row["exam_type"],
                "exam_date": row["exam_date"],
                "notes": row["notes"],
                "name": row["name"],
                "value": row["value"],
                "unit": row["unit"],
                "ref_min": row["ref_min"],
                "ref_max": row["ref_max"],
            }
            for row in rows
        ]

    def _hydrate_tutor(self, conn: sqlite3.Connection, tutor_id: str) -> Dict[str, Any]:
        tutor_row = conn.execute(
            "SELECT id, name, document_id, phone, email, address, notes FROM tutors WHERE id = ?",
            (tutor_id,),
        ).fetchone()
        tutor = {
            "id": tutor_row["id"],
            "name": tutor_row["name"],
            "documentId": tutor_row["document_id"],
            "phone": tutor_row["phone"],
            "email": tutor_row["email"],
            "address": tutor_row["address"],
            "notes": tutor_row["notes"],
            "pets": [],
        }

        pet_rows = conn.execute(
            """
            SELECT id, name, species, breed, sex, birth_date, age_label, weight, coat, microchip, notes
            FROM pets
            WHERE tutor_id = ?
            ORDER BY name
            """,
            (tutor_id,),
        ).fetchall()

        for pet_row in pet_rows:
            pet = {
                "id": pet_row["id"],
                "name": pet_row["name"],
                "species": pet_row["species"],
                "breed": pet_row["breed"],
                "sex": pet_row["sex"],
                "birthDate": pet_row["birth_date"],
                "ageLabel": pet_row["age_label"],
                "weight": pet_row["weight"],
                "coat": pet_row["coat"],
                "microchip": pet_row["microchip"],
                "notes": pet_row["notes"],
                "records": [],
            }
            record_rows = conn.execute(
                """
                SELECT id, exam_date, panel, subgroup, exam_type, observations
                FROM pet_records
                WHERE pet_id = ?
                ORDER BY exam_date DESC, id DESC
                """,
                (pet_row["id"],),
            ).fetchall()

            for record_row in record_rows:
                analyte_rows = conn.execute(
                    """
                    SELECT name, value, unit, ref_min, ref_max, note
                    FROM record_analytes
                    WHERE record_id = ?
                    ORDER BY id ASC
                    """,
                    (record_row["id"],),
                ).fetchall()
                pet["records"].append(
                    {
                        "id": record_row["id"],
                        "examDate": record_row["exam_date"],
                        "panel": record_row["panel"],
                        "subgroup": record_row["subgroup"],
                        "examType": record_row["exam_type"],
                        "observations": record_row["observations"],
                        "analytes": [
                            {
                                "name": analyte_row["name"],
                                "value": analyte_row["value"],
                                "unit": analyte_row["unit"],
                                "refMin": analyte_row["ref_min"],
                                "refMax": analyte_row["ref_max"],
                                "note": analyte_row["note"],
                            }
                            for analyte_row in analyte_rows
                        ],
                    }
                )
            tutor["pets"].append(pet)
        return tutor


def _build_ckd_synthetic_rows() -> List[Dict[str, Any]]:
    profiles = [
        ("low", [1.2, 1.3, 1.2, 1.3, 1.2], [22, 24, 23, 25, 24], [9, 10, 9, 11, 10], [3.8, 4.0, 3.9, 4.1, 4.0], [1.055, 1.052, 1.054, 1.050, 1.053], [0.12, 0.14, 0.13, 0.15, 0.14], "2018-01-10"),
        ("low", [1.2, 1.3, 1.2, 1.3, 1.2], [22, 24, 23, 25, 24], [9, 10, 9, 11, 10], [3.8, 4.0, 3.9, 4.1, 4.0], [1.055, 1.052, 1.054, 1.050, 1.053], [0.12, 0.14, 0.13, 0.15, 0.14], "2017-04-15"),
        ("low", [1.2, 1.3, 1.2, 1.3, 1.2], [22, 24, 23, 25, 24], [9, 10, 9, 11, 10], [3.8, 4.0, 3.9, 4.1, 4.0], [1.055, 1.052, 1.054, 1.050, 1.053], [0.12, 0.14, 0.13, 0.15, 0.14], "2020-08-21"),
        ("moderate", [1.6, 1.7, 1.8, 1.9, 2.0], [28, 30, 33, 36, 39], [14, 15, 16, 18, 19], [4.6, 4.8, 5.0, 5.3, 5.6], [1.045, 1.042, 1.039, 1.036, 1.034], [0.20, 0.24, 0.28, 0.32, 0.36], "2015-11-30"),
        ("moderate", [1.6, 1.7, 1.8, 1.9, 2.0], [28, 30, 33, 36, 39], [14, 15, 16, 18, 19], [4.6, 4.8, 5.0, 5.3, 5.6], [1.045, 1.042, 1.039, 1.036, 1.034], [0.20, 0.24, 0.28, 0.32, 0.36], "2014-06-02"),
        ("moderate", [1.6, 1.7, 1.8, 1.9, 2.0], [28, 30, 33, 36, 39], [14, 15, 16, 18, 19], [4.6, 4.8, 5.0, 5.3, 5.6], [1.045, 1.042, 1.039, 1.036, 1.034], [0.20, 0.24, 0.28, 0.32, 0.36], "2016-09-08"),
        ("high", [2.2, 2.5, 2.9, 3.2, 3.6], [40, 48, 55, 66, 75], [21, 24, 28, 32, 36], [5.6, 6.0, 6.5, 7.1, 7.8], [1.035, 1.031, 1.028, 1.024, 1.020], [0.38, 0.45, 0.52, 0.62, 0.75], "2012-03-13"),
        ("high", [2.2, 2.5, 2.9, 3.2, 3.6], [40, 48, 55, 66, 75], [21, 24, 28, 32, 36], [5.6, 6.0, 6.5, 7.1, 7.8], [1.035, 1.031, 1.028, 1.024, 1.020], [0.38, 0.45, 0.52, 0.62, 0.75], "2011-12-19"),
        ("high", [2.2, 2.5, 2.9, 3.2, 3.6], [40, 48, 55, 66, 75], [21, 24, 28, 32, 36], [5.6, 6.0, 6.5, 7.1, 7.8], [1.035, 1.031, 1.028, 1.024, 1.020], [0.38, 0.45, 0.52, 0.62, 0.75], "2013-07-27"),
        ("borderline", [1.5, 1.6, 1.7, 1.7, 1.8], [27, 29, 31, 33, 35], [13, 14, 15, 15, 16], [4.4, 4.6, 4.8, 5.0, 5.2], [1.046, 1.043, 1.040, 1.038, 1.036], [0.18, 0.22, 0.25, 0.28, 0.31], "2016-01-05"),
    ]
    visits = ["2024-01-15", "2024-06-15", "2024-11-15", "2025-04-15", "2025-10-15"]
    rows: List[Dict[str, Any]] = []
    for idx, (risk, creats, buns, sdmas, phosphorus, usgs, upcs, birth_date) in enumerate(profiles, start=1):

        records = []
        for visit_i, exam_date in enumerate(visits, start=1):
            records.append(
                {
                    "id": f"CKDREC{idx:02d}{visit_i:02d}",
                    "examDate": exam_date,
                    "panel": "renal",
                    "subgroup": "",
                    "examType": "Função renal e eletrólitos",
                    "observations": f"Dado sintético para validação CKD ({risk}).",
                    "analytes": [
                        {"name": "Creatinina", "value": creats[visit_i - 1], "unit": "mg/dL", "refMin": 0.8, "refMax": 1.8, "note": ""},
                        {"name": "Ureia", "value": buns[visit_i - 1], "unit": "mg/dL", "refMin": 18.0, "refMax": 34.0, "note": ""},
                        {"name": "SDMA", "value": sdmas[visit_i - 1], "unit": "µg/dL", "refMin": 0.0, "refMax": 14.0, "note": ""},
                        {"name": "Fósforo", "value": phosphorus[visit_i - 1], "unit": "mg/dL", "refMin": 2.6, "refMax": 6.0, "note": ""},
                        {"name": "Densidade urinária", "value": usgs[visit_i - 1], "unit": "USG", "refMin": 1.015, "refMax": 1.060, "note": ""},
                        {"name": "UPC", "value": upcs[visit_i - 1], "unit": "ratio", "refMin": 0.0, "refMax": 0.2, "note": ""},
                        {"name": "Microalbuminúria", "value": round(7 + (upcs[visit_i - 1] * 90), 1), "unit": "mg/dL", "refMin": 0.0, "refMax": 30.0, "note": ""},
                        {"name": "Pressão arterial sistólica", "value": round(125 + (phosphorus[visit_i - 1] - 3.5) * 8), "unit": "mmHg", "refMin": 110.0, "refMax": 160.0, "note": ""},
                        {"name": "Albumina", "value": round(3.7 - (max(0.0, phosphorus[visit_i - 1] - 4.0) * 0.08), 2), "unit": "g/dL", "refMin": 2.6, "refMax": 3.9, "note": ""},
                        {"name": "Potássio", "value": round(4.4 - (upcs[visit_i - 1] * 0.6), 2), "unit": "mEq/L", "refMin": 3.5, "refMax": 5.8, "note": ""},
                        {"name": "Cálcio", "value": round(10.0 - (upcs[visit_i - 1] * 0.5), 2), "unit": "mg/dL", "refMin": 8.2, "refMax": 11.8, "note": ""},
                    ],
                }
            )
        rows.append(
            {
                "tutor": {
                    "id": f"CKDTUT{idx:02d}",
                    "name": f"CKD Tutor Teste {idx:02d}",
                    "documentId": f"CKD-TEST-{idx:04d}",
                    "phone": f"(00) 90000-{idx:04d}",
                    "email": f"ckd.teste{idx:02d}@vetinsight.local",
                    "address": f"Endereço Fictício {idx:02d}, Ambiente Dev",
                    "notes": "Tutor sintético para testes locais de predição CKD.",
                },
                "pet": {
                    "id": f"CKDPET{idx:02d}",
                    "name": f"CKD Test Cat {idx:02d}",
                    "species": "Felino",
                    "breed": "SRD",
                    "sex": "Fêmea" if idx % 2 == 0 else "Macho",
                    "birthDate": birth_date,
                    "ageLabel": "",
                    "weight": round(3.4 + (idx * 0.2), 1),
                    "coat": "Pelagem sintética",
                    "microchip": f"9900000000{idx:04d}",
                    "notes": f"Paciente sintético de teste - perfil {risk}.",
                },
                "records": records,
            }
        )
    return rows


def _build_future_ckd_synthetic_rows() -> List[Dict[str, Any]]:
    """Pacientes felinos sem DRC atual mas com trajetórias de risco variadas.

    Perfis (creatininas / BUNs / SDMAs / fósforos / USGs por visita):
      low      — valores estáveis dentro da normalidade
      moderate — tendência lenta de elevação, ainda abaixo do limiar
      high     — tendência rápida, aproximando-se do limiar sem cruzá-lo
      borderline — oscilação próxima ao limite superior
    """
    # fmt: off
    profiles = [
        # risk,  creatininas,                        BUNs,                     SDMAs,                    fósforos,                   USGs,                                    birth_date
        ("low",        [1.0, 1.0, 1.1, 1.0, 1.1], [20, 21, 20, 22, 21], [ 7,  7,  8,  7,  8], [3.5, 3.6, 3.5, 3.6, 3.5], [1.052, 1.050, 1.053, 1.051, 1.052], "2020-03-10"),
        ("low",        [0.9, 1.0, 0.9, 1.0, 1.0], [18, 20, 19, 20, 20], [ 6,  7,  6,  7,  7], [3.4, 3.5, 3.4, 3.5, 3.5], [1.055, 1.053, 1.054, 1.052, 1.053], "2021-07-22"),
        ("low",        [1.1, 1.1, 1.0, 1.1, 1.1], [21, 22, 21, 23, 22], [ 8,  8,  7,  8,  8], [3.6, 3.7, 3.6, 3.7, 3.6], [1.050, 1.051, 1.052, 1.050, 1.051], "2019-11-05"),
        ("moderate",   [1.3, 1.4, 1.5, 1.5, 1.6], [26, 28, 30, 31, 33], [12, 13, 13, 14, 15], [4.0, 4.2, 4.4, 4.5, 4.7], [1.042, 1.040, 1.038, 1.037, 1.035], "2015-04-18"),
        ("moderate",   [1.3, 1.4, 1.4, 1.5, 1.6], [25, 27, 29, 30, 32], [11, 12, 13, 14, 15], [3.9, 4.1, 4.3, 4.4, 4.6], [1.043, 1.041, 1.039, 1.037, 1.035], "2014-09-30"),
        ("moderate",   [1.4, 1.4, 1.5, 1.6, 1.6], [27, 29, 31, 33, 34], [13, 13, 14, 15, 16], [4.1, 4.3, 4.5, 4.6, 4.8], [1.041, 1.039, 1.037, 1.036, 1.034], "2016-02-14"),
        ("high",       [1.4, 1.5, 1.6, 1.7, 1.75],[28, 33, 38, 44, 50], [14, 17, 20, 23, 26], [4.3, 4.7, 5.1, 5.6, 6.0], [1.038, 1.034, 1.030, 1.025, 1.022], "2011-08-03"),
        ("high",       [1.4, 1.5, 1.65,1.7, 1.75],[29, 34, 40, 46, 52], [15, 18, 21, 24, 27], [4.4, 4.8, 5.2, 5.7, 6.1], [1.037, 1.033, 1.029, 1.024, 1.021], "2010-12-25"),
        ("high",       [1.5, 1.6, 1.65,1.7, 1.75],[30, 36, 42, 48, 54], [16, 19, 22, 25, 28], [4.5, 4.9, 5.3, 5.8, 6.2], [1.036, 1.032, 1.028, 1.023, 1.020], "2012-05-17"),
        ("borderline", [1.4, 1.5, 1.4, 1.6, 1.55],[27, 30, 28, 33, 31], [13, 14, 13, 16, 15], [4.2, 4.5, 4.3, 4.8, 4.6], [1.040, 1.037, 1.041, 1.035, 1.038], "2017-01-09"),
    ]
    # fmt: on
    visits = ["2024-01-15", "2024-06-15", "2024-11-15", "2025-04-15", "2025-10-15"]
    rows: List[Dict[str, Any]] = []
    for idx, (risk, creats, buns, sdmas, phosphorus, usgs, birth_date) in enumerate(profiles, start=1):
        records = []
        for visit_i, exam_date in enumerate(visits, start=1):
            records.append(
                {
                    "id": f"RIKREC{idx:02d}{visit_i:02d}",
                    "examDate": exam_date,
                    "panel": "renal",
                    "subgroup": "",
                    "examType": "Função renal e eletrólitos",
                    "observations": f"Dado sintético para risco prospectivo DRC ({risk}).",
                    "analytes": [
                        {"name": "Creatinina",        "value": creats[visit_i - 1],   "unit": "mg/dL",  "refMin": 0.8,  "refMax": 1.8,  "note": ""},
                        {"name": "Ureia",              "value": buns[visit_i - 1],     "unit": "mg/dL",  "refMin": 18.0, "refMax": 34.0, "note": ""},
                        {"name": "SDMA",               "value": sdmas[visit_i - 1],    "unit": "µg/dL",  "refMin": 0.0,  "refMax": 14.0, "note": ""},
                        {"name": "Fósforo",            "value": phosphorus[visit_i - 1], "unit": "mg/dL", "refMin": 2.6, "refMax": 6.0,  "note": ""},
                        {"name": "Densidade urinária", "value": usgs[visit_i - 1],     "unit": "USG",    "refMin": 1.015,"refMax": 1.060,"note": ""},
                    ],
                }
            )
        rows.append(
            {
                "tutor": {
                    "id": f"RIKTUT{idx:02d}",
                    "name": f"Risk Tutor Teste {idx:02d}",
                    "documentId": f"RISK-TEST-{idx:04d}",
                    "phone": f"(00) 91000-{idx:04d}",
                    "email": f"risk.teste{idx:02d}@vetinsight.local",
                    "address": f"Endereço Fictício Risco {idx:02d}, Ambiente Dev",
                    "notes": "Tutor sintético para testes de risco prospectivo DRC.",
                },
                "pet": {
                    "id": f"RISKPET{idx:02d}",
                    "name": f"Risk Cat {idx:02d}",
                    "species": "Felino",
                    "breed": "SRD",
                    "sex": "Fêmea" if idx % 2 == 0 else "Macho",
                    "birthDate": birth_date,
                    "ageLabel": "",
                    "weight": round(3.5 + (idx * 0.15), 1),
                    "coat": "Pelagem sintética",
                    "microchip": f"9910000000{idx:04d}",
                    "notes": f"Paciente sintético - risco prospectivo DRC ({risk}).",
                },
                "records": records,
            }
        )
    return rows
