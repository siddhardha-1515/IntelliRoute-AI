import sqlite3
import json
import hashlib
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[2] / "intelliroute.db"


def get_cache_key(prompt: str):
    normalized = prompt.strip().lower()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def get_cached_response(prompt: str):
    key = get_cache_key(prompt)

    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS response_cache (
                cache_key TEXT PRIMARY KEY,
                response_data TEXT NOT NULL
            )
        """)

        row = connection.execute(
            "SELECT response_data FROM response_cache WHERE cache_key = ?",
            (key,)
        ).fetchone()

    if row:
        return json.loads(row[0])

    return None


def save_cached_response(prompt: str, response: dict):
    key = get_cache_key(prompt)

    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS response_cache (
                cache_key TEXT PRIMARY KEY,
                response_data TEXT NOT NULL
            )
        """)

        connection.execute(
            "INSERT OR REPLACE INTO response_cache VALUES (?, ?)",
            (key, json.dumps(response))
        )


def record_cache_hit():
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS cache_stats (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                total_hits INTEGER NOT NULL DEFAULT 0
            )
        """)
        connection.execute("""
            INSERT OR IGNORE INTO cache_stats (id, total_hits)
            VALUES (1, 0)
        """)
        connection.execute("""
            UPDATE cache_stats
            SET total_hits = total_hits + 1
            WHERE id = 1
        """)
