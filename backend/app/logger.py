
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = Path(__file__).resolve().parents[2] / "intelliroute.db"


def initialize_database():
    with sqlite3.connect(DB_PATH) as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS request_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                model TEXT,
                route TEXT,
                fallback_used INTEGER,
                prompt_tokens INTEGER,
                completion_tokens INTEGER,
                total_tokens INTEGER,
                latency_seconds REAL,
                cost_usd REAL DEFAULT 0
            )
        """)

        columns = [
            row[1]
            for row in connection.execute(
                "PRAGMA table_info(request_logs)"
            ).fetchall()
        ]

        if "cost_usd" not in columns:
            connection.execute("""
                ALTER TABLE request_logs
                ADD COLUMN cost_usd REAL DEFAULT 0
            """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS tool_execution_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                tool_name TEXT NOT NULL,
                status TEXT NOT NULL,
                latency_seconds REAL NOT NULL,
                error TEXT
            )
        """)


def log_request(
    model,
    route,
    fallback_used,
    usage,
    latency_seconds,
    cost_usd=0
):
    with sqlite3.connect(DB_PATH) as connection:

        connection.execute("""
            INSERT INTO request_logs (
                timestamp,
                model,
                route,
                fallback_used,
                prompt_tokens,
                completion_tokens,
                total_tokens,
                latency_seconds,
                cost_usd
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            datetime.now(timezone.utc).isoformat(),
            model,
            route,
            int(fallback_used),
            usage.get("prompt_tokens", 0),
            usage.get("completion_tokens", 0),
            usage.get("total_tokens", 0),
            latency_seconds,
            cost_usd
        ))


def log_tool_execution(
    tool_name,
    status,
    latency_seconds,
    error=None
):
    """Store individual AI agent tool execution details."""

    with sqlite3.connect(DB_PATH) as connection:

        connection.execute("""
            INSERT INTO tool_execution_logs (
                timestamp,
                tool_name,
                status,
                latency_seconds,
                error
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            datetime.now(timezone.utc).isoformat(),
            tool_name,
            status,
            latency_seconds,
            error
        ))
