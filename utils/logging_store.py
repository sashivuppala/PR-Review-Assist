"""SQLite and JSONL logging for review outcomes."""

from __future__ import annotations

import json
from pathlib import Path
import sqlite3
from typing import Any


class ReviewLogger:
    """Persist analysis events for dashboards and auditability."""

    def __init__(self, sqlite_path: Path, json_log_path: Path, backend: str = "sqlite") -> None:
        self.sqlite_path = sqlite_path
        self.json_log_path = json_log_path
        self.backend = backend
        self.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        self.json_log_path.parent.mkdir(parents=True, exist_ok=True)
        if backend == "sqlite":
            self._init_sqlite()

    def log(self, payload: dict[str, Any]) -> None:
        if self.backend == "json":
            self._write_json(payload)
            return
        self._write_sqlite(payload)
        self._write_json(payload)

    def recent(self, limit: int = 100) -> list[dict[str, Any]]:
        if self.backend == "json" and self.json_log_path.exists():
            return [json.loads(line) for line in self.json_log_path.read_text(encoding="utf-8").splitlines()[-limit:]]
        if not self.sqlite_path.exists():
            return []
        with sqlite3.connect(self.sqlite_path) as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(
                "SELECT created_at, repo, quality_score, issue_count, suggestion_count, payload "
                "FROM reviews ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(row) | {"payload": json.loads(row["payload"])} for row in rows]

    def _init_sqlite(self) -> None:
        with sqlite3.connect(self.sqlite_path) as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS reviews (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    repo TEXT,
                    quality_score REAL NOT NULL,
                    issue_count INTEGER NOT NULL,
                    suggestion_count INTEGER NOT NULL,
                    payload TEXT NOT NULL
                )
                """
            )

    def _write_sqlite(self, payload: dict[str, Any]) -> None:
        with sqlite3.connect(self.sqlite_path) as connection:
            connection.execute(
                """
                INSERT INTO reviews (repo, quality_score, issue_count, suggestion_count, payload)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    payload.get("repo_url") or payload.get("repo_path") or "local",
                    payload.get("quality_score", 0.0),
                    len(payload.get("issues_detected", [])),
                    len(payload.get("suggestions", [])),
                    json.dumps(payload),
                ),
            )

    def _write_json(self, payload: dict[str, Any]) -> None:
        with self.json_log_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload) + "\n")

