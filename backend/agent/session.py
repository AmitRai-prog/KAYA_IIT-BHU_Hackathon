"""
Persistent SQLite Session Management Module
AI-Powered Criminal Network Analysis System (Phase 9)
Stores multi-turn conversational sessions, messages, cited sources, and tool call histories
persistently in backend/data/crime_data.sqlite.
Supports session labeling, listing, isolation, and targeted cleanup.
"""

import os
import sys
import sqlite3
import json
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional

# Ensure repository root is on sys.path
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

DB_PATH = os.path.join(REPO_ROOT, "backend", "data", "crime_data.sqlite")

def get_db_connection() -> sqlite3.Connection:
    """Returns a SQLite connection with row factory enabled."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_session_tables():
    """Idempotently initializes agent_sessions and agent_messages tables."""
    conn = get_db_connection()
    try:
        with conn:
            conn.execute("""
            CREATE TABLE IF NOT EXISTS agent_sessions (
                session_id TEXT PRIMARY KEY,
                label TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """)
            conn.execute("""
            CREATE TABLE IF NOT EXISTS agent_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                cited_sources TEXT,
                tool_calls_made TEXT,
                timestamp TEXT NOT NULL,
                FOREIGN KEY (session_id) REFERENCES agent_sessions(session_id) ON DELETE CASCADE
            );
            """)
            conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_agent_messages_session 
            ON agent_messages(session_id);
            """)
    finally:
        conn.close()

# Initialize tables upon module import
init_session_tables()

def create_session(label: Optional[str] = None, session_id: Optional[str] = None) -> Dict[str, Any]:
    """Creates a new isolated conversational session, optionally with a human-readable label."""
    sid = session_id or f"session_{uuid.uuid4().hex[:12]}"
    now_iso = datetime.now().isoformat()
    lbl = label.strip() if label else sid

    conn = get_db_connection()
    try:
        with conn:
            conn.execute(
                """
                INSERT INTO agent_sessions (session_id, label, created_at, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(session_id) DO UPDATE SET
                    label = coalesce(excluded.label, agent_sessions.label),
                    updated_at = excluded.updated_at;
                """,
                (sid, lbl, now_iso, now_iso)
            )
    finally:
        conn.close()

    return {
        "session_id": sid,
        "label": lbl,
        "created_at": now_iso
    }

def get_or_create_session(session_id: Optional[str] = None, label: Optional[str] = None) -> str:
    """Ensures a session exists and returns its session_id."""
    if not session_id:
        new_sess = create_session(label=label)
        return new_sess["session_id"]

    conn = get_db_connection()
    try:
        row = conn.execute("SELECT session_id FROM agent_sessions WHERE session_id = ?", (session_id,)).fetchone()
        if not row:
            create_session(label=label, session_id=session_id)
        return session_id
    finally:
        conn.close()

def list_sessions() -> List[Dict[str, Any]]:
    """Returns list of all sessions with metadata and message counts."""
    conn = get_db_connection()
    try:
        query = """
        SELECT s.session_id, s.label, s.created_at, s.updated_at,
               count(m.id) AS message_count
        FROM agent_sessions s
        LEFT JOIN agent_messages m ON s.session_id = m.session_id
        GROUP BY s.session_id, s.label, s.created_at, s.updated_at
        ORDER BY s.updated_at DESC;
        """
        rows = conn.execute(query).fetchall()
        return [
            {
                "session_id": r["session_id"],
                "label": r["label"] or r["session_id"],
                "created_at": r["created_at"],
                "updated_at": r["updated_at"],
                "message_count": r["message_count"]
            }
            for r in rows
        ]
    finally:
        conn.close()

def get_session_history(session_id: str) -> List[Dict[str, Any]]:
    """Returns full chronological conversation history for a specific session."""
    conn = get_db_connection()
    try:
        query = """
        SELECT id, role, content, cited_sources, tool_calls_made, timestamp
        FROM agent_messages
        WHERE session_id = ?
        ORDER BY id ASC;
        """
        rows = conn.execute(query, (session_id,)).fetchall()
        history = []
        for r in rows:
            cited = json.loads(r["cited_sources"]) if r["cited_sources"] else []
            tools = json.loads(r["tool_calls_made"]) if r["tool_calls_made"] else []
            history.append({
                "id": r["id"],
                "role": r["role"],
                "content": r["content"],
                "cited_sources": cited,
                "tool_calls_made": tools,
                "timestamp": r["timestamp"]
            })
        return history
    finally:
        conn.close()

def append_message(
    session_id: str,
    role: str,
    content: str,
    cited_sources: Optional[List[str]] = None,
    tool_calls_made: Optional[List[Dict[str, Any]]] = None
):
    """Appends a user or assistant message to the session history."""
    now_iso = datetime.now().isoformat()
    get_or_create_session(session_id=session_id)

    cited_json = json.dumps(cited_sources or [], ensure_ascii=False)
    tools_json = json.dumps(tool_calls_made or [], ensure_ascii=False)

    conn = get_db_connection()
    try:
        with conn:
            conn.execute(
                """
                INSERT INTO agent_messages (session_id, role, content, cited_sources, tool_calls_made, timestamp)
                VALUES (?, ?, ?, ?, ?, ?);
                """,
                (session_id, role, content, cited_json, tools_json, now_iso)
            )
            conn.execute(
                "UPDATE agent_sessions SET updated_at = ? WHERE session_id = ?;",
                (now_iso, session_id)
            )
    finally:
        conn.close()

def delete_session(session_id: str) -> bool:
    """Deletes a single session and all its associated messages."""
    conn = get_db_connection()
    try:
        with conn:
            conn.execute("DELETE FROM agent_messages WHERE session_id = ?;", (session_id,))
            cursor = conn.execute("DELETE FROM agent_sessions WHERE session_id = ?;", (session_id,))
            return cursor.rowcount > 0
    finally:
        conn.close()

def delete_all_sessions() -> int:
    """Clears all sessions and messages (safety valve)."""
    conn = get_db_connection()
    try:
        with conn:
            conn.execute("DELETE FROM agent_messages;")
            cursor = conn.execute("DELETE FROM agent_sessions;")
            return cursor.rowcount
    finally:
        conn.close()
