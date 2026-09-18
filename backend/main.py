"""
FastAPI Main Application Entrypoint
AI-Powered Criminal Network Analysis System (Phase 8)
Initializes FastAPI, configures CORS, registers API routers, and provides health checks.
"""

import os
import sys
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Ensure repository root is on sys.path
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from backend.api.routes import router as api_router
from backend.api.agent import router as agent_router
from backend.api.audit import AuditLoggingMiddleware, get_recent_audit_logs
from backend.graph.connection import run_query

app = FastAPI(
    title="AI-Powered Criminal Network Analysis API",
    description=(
        "REST API serving knowledge graph traversals, Modus Operandi linkages, "
        "hybrid risk scoring, chronological event timelines, and prioritized investigative leads."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS for Frontend Development Server
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "*"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register Audit Logging Middleware
app.add_middleware(AuditLoggingMiddleware)

# Register API Routers
app.include_router(api_router)
app.include_router(agent_router)

@app.get("/audit-logs", summary="Get Audit Logs", tags=["Governance"])
def audit_logs(limit: int = 50):
    """Retrieves recent API query audit logs recorded in SQLite."""
    logs = get_recent_audit_logs(limit=limit)
    return {
        "count": len(logs),
        "audit_logs": logs
    }

@app.get("/", summary="Root Status", tags=["Health"])
def root():
    return {
        "system": "AI-Powered Criminal Network Analysis System",
        "status": "online",
        "docs_url": "/docs",
        "version": "1.0.0"
    }

@app.get("/health", summary="Health Check", tags=["Health"])
def health():
    # Verify Neo4j connectivity
    try:
        res = run_query("RETURN 1 AS ping")
        db_status = "connected" if res and res[0]["ping"] == 1 else "unhealthy"
    except Exception as e:
        db_status = f"error: {str(e)}"

    return {
        "status": "healthy" if db_status == "connected" else "degraded",
        "database": db_status
    }

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    print(f"Starting Criminal Network Analysis API server on http://127.0.0.1:{port}...")
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="info")
