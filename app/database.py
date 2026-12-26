"""SQLite audit storage dedicated to UCI model predictions."""
import json
import os
import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = Path(os.getenv(
    "FINANCIAL_MODEL_DB_PATH",
    PROJECT_ROOT / "data" / "predictions_uci.db"
))

def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection

def initialize_database():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS prediction_audit (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_id TEXT NOT NULL UNIQUE,
                input_json TEXT NOT NULL,
                prediction INTEGER NOT NULL,
                default_probability REAL NOT NULL,
                created_at TEXT NOT NULL DEFAULT
                    (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
            )
        """)

def save_prediction(request_id, input_data, prediction, probability):
    with get_connection() as connection:
        connection.execute("""
            INSERT INTO prediction_audit
            (request_id, input_json, prediction, default_probability)
            VALUES (?, ?, ?, ?)
        """, (request_id, json.dumps(input_data), int(prediction), float(probability)))

def get_prediction_count():
    with get_connection() as connection:
        row = connection.execute(
            "SELECT COUNT(*) AS total FROM prediction_audit"
        ).fetchone()
        return int(row["total"])

def get_recent_predictions(limit=500):
    limit = max(1, min(int(limit), 5000))
    with get_connection() as connection:
        rows = connection.execute("""
            SELECT request_id, input_json, prediction,
                   default_probability, created_at
            FROM prediction_audit ORDER BY id DESC LIMIT ?
        """, (limit,)).fetchall()
    return [{
        "request_id": row["request_id"],
        "input": json.loads(row["input_json"]),
        "prediction": int(row["prediction"]),
        "default_probability": float(row["default_probability"]),
        "created_at": row["created_at"],
    } for row in rows]


def search_predictions(limit=100, request_id=None):
    """Return recent audit rows, optionally matching a request ID prefix."""
    limit = max(1, min(int(limit), 5000))
    with get_connection() as connection:
        if request_id:
            rows = connection.execute("""
                SELECT request_id, input_json, prediction, default_probability, created_at
                FROM prediction_audit WHERE request_id LIKE ?
                ORDER BY id DESC LIMIT ?
            """, (f"%{request_id}%", limit)).fetchall()
        else:
            rows = connection.execute("""
                SELECT request_id, input_json, prediction, default_probability, created_at
                FROM prediction_audit ORDER BY id DESC LIMIT ?
            """, (limit,)).fetchall()
    return [{
        "request_id": row["request_id"],
        "input": json.loads(row["input_json"]),
        "prediction": int(row["prediction"]),
        "default_probability": float(row["default_probability"]),
        "created_at": row["created_at"],
    } for row in rows]
