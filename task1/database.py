import sqlite3
from pathlib import Path
from typing import Iterable

from .models import MaintenanceResult


class MaintenanceDatabase:
    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS maintenance_complaints (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    complaint TEXT NOT NULL,
                    category TEXT NOT NULL CHECK (
                        category IN ('Electrical', 'Mechanical', 'Sensor', 'Unknown')
                    ),
                    priority TEXT NOT NULL CHECK (
                        priority IN ('Low', 'Medium', 'High')
                    ),
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

    def insert(self, result: MaintenanceResult, max_records: int | None = None) -> int:
        if max_records is not None and max_records < 1:
            raise ValueError("max_records must be at least 1")
        with self._connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO maintenance_complaints (complaint, category, priority)
                VALUES (?, ?, ?)
                """,
                (result.complaint, result.category, result.priority),
            )
            record_id = int(cursor.lastrowid)
            if max_records is not None:
                connection.execute(
                    """
                    DELETE FROM maintenance_complaints
                    WHERE id NOT IN (
                        SELECT id FROM maintenance_complaints
                        ORDER BY id DESC
                        LIMIT ?
                    )
                    """,
                    (max_records,),
                )
            return record_id

    def list_records(self, limit: int = 100) -> list[dict]:
        if limit < 1:
            raise ValueError("limit must be at least 1")
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT id, complaint, category, priority, created_at
                FROM maintenance_complaints
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]
