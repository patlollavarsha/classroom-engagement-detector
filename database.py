"""
database.py
------------
SQLite storage layer.

PRIVACY NOTE: Only aggregate numbers are ever stored (counts and
percentages per timestamp). There is no students/identity table
anywhere in this schema, by design.
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "engagement.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            class_name TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT,
            avg_engagement REAL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS engagement_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            timestamp REAL NOT NULL,
            num_faces INTEGER NOT NULL,
            num_engaged INTEGER NOT NULL,
            engagement_pct REAL NOT NULL,
            FOREIGN KEY (session_id) REFERENCES sessions (id)
        )
    """)

    conn.commit()
    conn.close()


def start_session(class_name, start_time):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO sessions (class_name, start_time) VALUES (?, ?)",
        (class_name, start_time),
    )
    conn.commit()
    session_id = cur.lastrowid
    conn.close()
    return session_id


def log_engagement(session_id, timestamp, num_faces, num_engaged, engagement_pct):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO engagement_logs
           (session_id, timestamp, num_faces, num_engaged, engagement_pct)
           VALUES (?, ?, ?, ?, ?)""",
        (session_id, timestamp, num_faces, num_engaged, engagement_pct),
    )
    conn.commit()
    conn.close()


def end_session(session_id, end_time):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT AVG(engagement_pct) as avg_pct FROM engagement_logs WHERE session_id = ?",
                (session_id,))
    row = cur.fetchone()
    avg_pct = row["avg_pct"] if row and row["avg_pct"] is not None else 0.0

    cur.execute(
        "UPDATE sessions SET end_time = ?, avg_engagement = ? WHERE id = ?",
        (end_time, avg_pct, session_id),
    )
    conn.commit()
    conn.close()
    return avg_pct


def get_all_sessions():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM sessions ORDER BY id DESC")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def get_session_logs(session_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM engagement_logs WHERE session_id = ? ORDER BY timestamp ASC",
        (session_id,),
    )
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def get_session(session_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM sessions WHERE id = ?", (session_id,))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None
