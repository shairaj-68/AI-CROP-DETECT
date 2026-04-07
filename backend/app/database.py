import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Any

from app.config import DB_PATH, WORK_DIR

WORK_DIR.mkdir(parents=True, exist_ok=True)


def init_db() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS prediction_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                image_name TEXT NOT NULL,
                crop_name TEXT NOT NULL,
                disease_name TEXT NOT NULL,
                confidence REAL NOT NULL,
                uncertain INTEGER NOT NULL,
                health_score INTEGER NOT NULL,
                region TEXT NOT NULL DEFAULT 'Unknown',
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                prediction_id INTEGER,
                report_path TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(prediction_id) REFERENCES prediction_history(id)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS community_posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                farmer_name TEXT NOT NULL,
                region TEXT NOT NULL,
                crop_name TEXT NOT NULL,
                question TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS growth_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                farmer_name TEXT NOT NULL,
                crop_name TEXT NOT NULL,
                health_score INTEGER NOT NULL,
                notes TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()

        # Lightweight migration for older schema.
        cols = {row[1] for row in conn.execute("PRAGMA table_info(prediction_history)").fetchall()}
        if "health_score" not in cols:
            conn.execute("ALTER TABLE prediction_history ADD COLUMN health_score INTEGER NOT NULL DEFAULT 0")
        if "region" not in cols:
            conn.execute("ALTER TABLE prediction_history ADD COLUMN region TEXT NOT NULL DEFAULT 'Unknown'")
        conn.commit()


@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def insert_prediction(
    image_name: str,
    crop_name: str,
    disease_name: str,
    confidence: float,
    uncertain: bool,
    health_score: int,
    region: str,
) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO prediction_history (
                image_name, crop_name, disease_name, confidence, uncertain, health_score, region, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                image_name,
                crop_name,
                disease_name,
                float(confidence),
                int(uncertain),
                int(health_score),
                region,
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        conn.commit()
        return int(cur.lastrowid)


def fetch_history(limit: int = 200) -> List[Dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT image_name, crop_name, disease_name, confidence, uncertain, health_score, region, created_at
            FROM prediction_history
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


def fetch_prediction_by_id(prediction_id: int) -> Dict[str, Any] | None:
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT id, image_name, crop_name, disease_name, confidence, uncertain, health_score, region, created_at
            FROM prediction_history
            WHERE id = ?
            """,
            (prediction_id,),
        ).fetchone()
    return dict(row) if row else None


def insert_report(prediction_id: int, report_path: str) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO reports (prediction_id, report_path, created_at)
            VALUES (?, ?, ?)
            """,
            (prediction_id, report_path, datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()
        return int(cur.lastrowid)


def add_community_post(farmer_name: str, region: str, crop_name: str, question: str) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO community_posts (farmer_name, region, crop_name, question, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (farmer_name, region, crop_name, question, datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()
        return int(cur.lastrowid)


def fetch_community_posts(limit: int = 100) -> List[Dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, farmer_name, region, crop_name, question, created_at
            FROM community_posts
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


def add_growth_entry(farmer_name: str, crop_name: str, health_score: int, notes: str) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO growth_entries (farmer_name, crop_name, health_score, notes, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (farmer_name, crop_name, int(health_score), notes, datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()
        return int(cur.lastrowid)


def fetch_growth_entries(crop_name: str | None = None, limit: int = 100) -> List[Dict[str, Any]]:
    with get_connection() as conn:
        if crop_name:
            rows = conn.execute(
                """
                SELECT id, farmer_name, crop_name, health_score, notes, created_at
                FROM growth_entries
                WHERE crop_name = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (crop_name, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT id, farmer_name, crop_name, health_score, notes, created_at
                FROM growth_entries
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
    return [dict(row) for row in rows]


def outbreak_summary(min_count: int = 3) -> List[Dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT region, disease_name, COUNT(*) AS occurrences
            FROM prediction_history
            WHERE disease_name != 'Healthy'
            GROUP BY region, disease_name
            HAVING COUNT(*) >= ?
            ORDER BY occurrences DESC
            """,
            (min_count,),
        ).fetchall()
    return [dict(row) for row in rows]
