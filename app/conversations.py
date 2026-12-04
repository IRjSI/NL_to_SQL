import sqlite3
from datetime import datetime, timezone

DB_PATH = "database/conversations.sqlite"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_db():
    conn = get_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


def create_conversation(conversation_id, title):
    now = datetime.now(timezone.utc).isoformat()

    conn = get_connection()

    conn.execute("""
        INSERT INTO conversations
        (id, title, created_at, updated_at)
        VALUES (?, ?, ?, ?)
    """, (conversation_id, title, now, now))

    conn.commit()
    conn.close()


def list_conversations():
    conn = get_connection()

    rows = conn.execute("""
        SELECT id, title, created_at, updated_at
        FROM conversations
        ORDER BY updated_at DESC
    """).fetchall()

    conn.close()

    return [dict(row) for row in rows]


def update_conversation(conversation_id, title=None):
    conn = get_connection()

    if title is not None:
        conn.execute("""
            UPDATE conversations
            SET title = ?, updated_at = ?
            WHERE id = ?
        """, (
            title,
            datetime.now(timezone.utc).isoformat(),
            conversation_id
        ))

    conn.commit()
    conn.close()


def get_conversation(conversation_id):
    conn = get_connection()

    row = conn.execute("""
        SELECT id, title, created_at, updated_at
        FROM conversations
        WHERE id = ?
    """, (conversation_id,)).fetchone()

    conn.close()

    return dict(row) if row else None


def touch_conversation(conversation_id):
    conn = get_connection()

    conn.execute("""
        UPDATE conversations
        SET updated_at = ?
        WHERE id = ?
    """, (
        datetime.now(timezone.utc).isoformat(),
        conversation_id
    ))

    conn.commit()
    conn.close()
