import sqlite3
from datetime import datetime


def init_db():
    conn = sqlite3.connect("logs.db")

    conn.execute("""
        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY,
            timestamp TEXT NOT NULL,
            model TEXT NOT NULL,
            question TEXT NOT NULL,
            answer TEXT,
            latency_ms INTEGER NOT NULL,
            status TEXT NOT NULL,
            error_message TEXT
        )
    """)

    conn.commit()
    conn.close()


def save_log(model, question, answer, latency_ms, status, error_message=None):
    conn = sqlite3.connect("logs.db")

    timestamp = datetime.now().isoformat()

    conn.execute("""
        INSERT INTO logs (
            timestamp, model, question, answer, latency_ms, status, error_message
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (timestamp, model, question, answer, latency_ms, status, error_message))

    conn.commit()
    conn.close()