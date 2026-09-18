"""
Audit Logging Module
AI-Powered Criminal Network Analysis System (Governance & Accountability)

Logs all incoming API queries to a persistent SQLite table:
{timestamp, query_type, query_params, endpoint, client_ip, status_code}.
Demonstrates immutable auditability for legal chain-of-custody and compliance.
"""

import os
import sys
import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Any, Optional
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request

# Ensure repository root is on sys.path
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

DB_PATH = os.path.join(REPO_ROOT, "backend", "data", "crime_data.sqlite")


def get_db_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_audit_table():
    """Idempotently initializes the audit_logs table."""
    conn = get_db_connection()
    try:
        with conn:
            conn.execute("""
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                query_type TEXT NOT NULL,
                query_params TEXT,
                endpoint TEXT NOT NULL,
                client_ip TEXT,
                status_code INTEGER
            );
            """)
            conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_audit_timestamp ON audit_logs(timestamp);
            """)
    finally:
        conn.close()


init_audit_table()


def record_audit_log(
    timestamp: str,
    query_type: str,
    query_params: str,
    endpoint: str,
    client_ip: Optional[str] = None,
    status_code: Optional[int] = 200
):
    """Inserts a single immutable audit log record."""
    conn = get_db_connection()
    try:
        with conn:
            conn.execute(
                """
                INSERT INTO audit_logs (timestamp, query_type, query_params, endpoint, client_ip, status_code)
                VALUES (?, ?, ?, ?, ?, ?);
                """,
                (timestamp, query_type, query_params, endpoint, client_ip or "127.0.0.1", status_code)
            )
    except Exception as e:
        # Never crash request pipeline if audit logging encounters a disk or locking error
        print(f"[AUDIT WARNING] Failed to record audit log: {e}", file=sys.stderr)
    finally:
        conn.close()


def get_recent_audit_logs(limit: int = 50) -> List[Dict[str, Any]]:
    """Retrieves recent audit logs sorted by most recent first."""
    conn = get_db_connection()
    try:
        rows = conn.execute(
            """
            SELECT id, timestamp, query_type, query_params, endpoint, client_ip, status_code
            FROM audit_logs
            ORDER BY id DESC
            LIMIT ?;
            """,
            (limit,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


class AuditLoggingMiddleware(BaseHTTPMiddleware):
    """
    FastAPI middleware capturing and logging every request:
    {timestamp, query_type, query_params, endpoint, client_ip, status_code}.
    """

    async def dispatch(self, request: Request, call_next):
        timestamp = datetime.now().isoformat()
        query_type = request.method
        endpoint = request.url.path
        client_ip = request.client.host if request.client else "unknown"

        # Capture query parameters
        params_dict = dict(request.query_params)
        params_str = json.dumps(params_dict, ensure_ascii=False) if params_dict else "{}"

        # Proceed with request execution
        response = await call_next(request)

        # Record to SQLite audit table (exclude noisy /docs and /openapi assets if desired, but log API calls)
        record_audit_log(
            timestamp=timestamp,
            query_type=query_type,
            query_params=params_str,
            endpoint=endpoint,
            client_ip=client_ip,
            status_code=response.status_code
        )

        return response
