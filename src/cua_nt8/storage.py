from __future__ import annotations

import sqlite3
from pathlib import Path


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    return connection


def ensure_schema(connection: sqlite3.Connection) -> None:
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS runs (
            run_id TEXT PRIMARY KEY,
            started_at TEXT NOT NULL,
            command TEXT NOT NULL,
            status TEXT NOT NULL,
            asset TEXT,
            window_title TEXT,
            run_dir TEXT,
            notes TEXT
        );

        CREATE TABLE IF NOT EXISTS detections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id TEXT NOT NULL,
            region_id TEXT NOT NULL,
            label TEXT,
            left_px INTEGER NOT NULL,
            top_px INTEGER NOT NULL,
            right_px INTEGER NOT NULL,
            bottom_px INTEGER NOT NULL,
            FOREIGN KEY(run_id) REFERENCES runs(run_id)
        );

        CREATE TABLE IF NOT EXISTS captures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id TEXT NOT NULL,
            chart_id TEXT NOT NULL,
            label TEXT,
            phase TEXT,
            asset TEXT NOT NULL,
            trade_date TEXT NOT NULL,
            path TEXT NOT NULL,
            FOREIGN KEY(run_id) REFERENCES runs(run_id)
        );
        """
    )
    columns = {row["name"] for row in connection.execute("PRAGMA table_info(captures)")}
    if "phase" not in columns:
        connection.execute("ALTER TABLE captures ADD COLUMN phase TEXT")
    connection.commit()


def insert_run(
    connection: sqlite3.Connection,
    *,
    run_id: str,
    started_at: str,
    command: str,
    status: str,
    asset: str | None,
    window_title: str | None,
    run_dir: str | None,
    notes: str | None = None,
) -> None:
    connection.execute(
        """
        INSERT OR REPLACE INTO runs (run_id, started_at, command, status, asset, window_title, run_dir, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (run_id, started_at, command, status, asset, window_title, run_dir, notes),
    )
    connection.commit()


def insert_detection(
    connection: sqlite3.Connection,
    *,
    run_id: str,
    region_id: str,
    label: str | None,
    rect: tuple[int, int, int, int],
) -> None:
    connection.execute(
        """
        INSERT INTO detections (run_id, region_id, label, left_px, top_px, right_px, bottom_px)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (run_id, region_id, label, *rect),
    )


def insert_capture(
    connection: sqlite3.Connection,
    *,
    run_id: str,
    chart_id: str,
    label: str,
    phase: str | None,
    asset: str,
    trade_date: str,
    path: str,
) -> None:
    connection.execute(
        """
        INSERT INTO captures (run_id, chart_id, label, phase, asset, trade_date, path)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (run_id, chart_id, label, phase, asset, trade_date, path),
    )


def commit(connection: sqlite3.Connection) -> None:
    connection.commit()
