"""SQLite persistence for TER080 cases."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class SavedCase:
    id: int
    name: str
    pathway: str
    fp: float
    efi_kwh_year: float
    eff_kwh_year: float
    delta_kwh_year: float
    aetotal_kwh_year: float
    warnings_json: str
    details_json: str
    created_at: str


class CaseRepository:
    """Simple repository backed by SQLite."""

    def __init__(self, db_path: str = "ter080_cases.db") -> None:
        self.db_path = Path(db_path)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS cases (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    pathway TEXT NOT NULL,
                    fp REAL NOT NULL,
                    efi_kwh_year REAL NOT NULL,
                    eff_kwh_year REAL NOT NULL,
                    delta_kwh_year REAL NOT NULL,
                    aetotal_kwh_year REAL NOT NULL,
                    warnings_json TEXT NOT NULL,
                    details_json TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

    def save_case(self, payload: dict[str, Any]) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO cases (
                    name, pathway, fp, efi_kwh_year, eff_kwh_year,
                    delta_kwh_year, aetotal_kwh_year, warnings_json, details_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payload["name"],
                    payload["pathway"],
                    payload["fp"],
                    payload["efi_kwh_year"],
                    payload["eff_kwh_year"],
                    payload["delta_kwh_year"],
                    payload["aetotal_kwh_year"],
                    json.dumps(payload.get("warnings", []), ensure_ascii=False),
                    json.dumps(payload.get("details", {}), ensure_ascii=False),
                ),
            )
            return int(cur.lastrowid)

    def list_cases(self) -> list[SavedCase]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM cases ORDER BY created_at DESC, id DESC").fetchall()
        return [SavedCase(*row) for row in rows]
