"""
Master End-to-End Pipeline Reproduction Script
AI-Powered Criminal Network Analysis System (Phase 12)

Executes a complete clean-slate wipe and deterministic reproduction from Phase 2 through Phase 9:
1. Wipes Neo4j graph database and resets SQLite tables.
2. Phase 2: Generates synthetic cases & planted scenario (seed 42).
3. Phase 3: Executes spaCy NER & RapidFuzz entity resolution.
4. Phase 4: Idempotently loads graph nodes & relationships into Neo4j; verifies connectivity.
5. Phase 5: Computes semantic embeddings (MiniLM), structured features, DBSCAN clusters & SIMILAR_MO edges.
6. Phase 6: Computes Kingpin Scores (PageRank, betweenness) and Hybrid Risk Scores.
7. Phase 7: Extracts event timelines and generates ranked investigative leads.
8. Phase 8 & 9: Runs comprehensive API and Agent test suites.
"""

import os
import sys
import subprocess
import sqlite3
import time

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

PYTHON_EXE = sys.executable

def step(title):
    print("\n" + "=" * 70)
    print(f">> {title}")
    print("=" * 70)

def run_cmd(cmd_list, description):
    print(f"\n--- Running: {description} ---")
    start = time.time()
    res = subprocess.run(cmd_list, cwd=REPO_ROOT, capture_output=True, text=True)
    duration = round(time.time() - start, 2)
    if res.returncode != 0:
        print(f"FAILED (code {res.returncode}) in {duration}s:\n{res.stderr}\n{res.stdout}")
        raise RuntimeError(f"Step failed: {description}")
    print(f"SUCCESS in {duration}s")
    if res.stdout:
        # print concise last 5 lines
        lines = [l for l in res.stdout.splitlines() if l.strip()]
        for l in lines[-4:]:
            print(f"   | {l}")

def main():
    total_start = time.time()
    step("CLEAN-SLATE RESET: Wiping Neo4j and SQLite databases")

    from backend.graph.connection import run_query
    print("Wiping Neo4j graph nodes and relationships...")
    run_query("MATCH (n) DETACH DELETE n")
    print("Neo4j database cleared.")

    db_path = os.path.join(REPO_ROOT, "backend", "data", "crime_data.sqlite")
    if os.path.exists(db_path):
        conn = sqlite3.connect(db_path)
        with conn:
            conn.execute("DROP TABLE IF EXISTS agent_messages;")
            conn.execute("DROP TABLE IF EXISTS agent_sessions;")
            conn.execute("DROP TABLE IF EXISTS audit_logs;")
        conn.close()
        print("SQLite agent sessions and audit logs cleared.")

    # Re-initialize tables
    from backend.agent.session import init_session_tables
    from backend.api.audit import init_audit_table
    init_session_tables()
    init_audit_table()

    # Phase 2: Synthetic Data Generation (Seed 42)
    step("PHASE 2: Generating Deterministic Synthetic Crime Dataset")
    run_cmd(
        [PYTHON_EXE, os.path.join("backend", "data", "generate_synthetic_data.py")],
        "Phase 2 Data Generation (Seed 42)"
    )

    # Phase 3: NLP Entity Extraction & Resolution
    step("PHASE 3: Running spaCy NER & RapidFuzz Entity Resolution")
    run_cmd(
        [PYTHON_EXE, os.path.join("backend", "nlp", "pipeline.py")],
        "Phase 3 NLP Pipeline"
    )

    # Phase 4: Neo4j Graph Ingestion & Verification
    step("PHASE 4: Ingesting Graph Nodes & Relationships into Neo4j")
    run_cmd(
        [PYTHON_EXE, os.path.join("backend", "graph", "loader.py")],
        "Phase 4 Graph Loader"
    )
    run_cmd(
        [PYTHON_EXE, os.path.join("backend", "graph", "verify_graph.py")],
        "Phase 4 Graph Verification Suite"
    )

    # Phase 5: MO Linkages & DBSCAN Clustering
    step("PHASE 5: Modus Operandi Linkage & DBSCAN Clustering")
    run_cmd(
        [PYTHON_EXE, os.path.join("backend", "ml", "mo_linkage.py")],
        "Phase 5 MO Linkage"
    )

    # Phase 6: Influence Scoring & Hybrid Risk Engine
    step("PHASE 6: Kingpin Scoring & Hybrid Risk Engine")
    run_cmd(
        [PYTHON_EXE, os.path.join("backend", "ml", "influence_scoring.py")],
        "Phase 6 Influence Scoring"
    )
    run_cmd(
        [PYTHON_EXE, os.path.join("backend", "ml", "risk_scoring.py")],
        "Phase 6 Hybrid Risk Scoring"
    )

    # Phase 7: Lead Generator & Timelines
    step("PHASE 7: Lead Generator & Event Timelines")
    run_cmd(
        [PYTHON_EXE, os.path.join("backend", "ml", "lead_generator.py")],
        "Phase 7 Lead Generator"
    )

    # Phase 8: API Integration Tests
    step("PHASE 8: Backend API Verification Suite")
    run_cmd(
        [PYTHON_EXE, os.path.join("backend", "api", "test_api.py")],
        "Phase 8 FastAPI Test Suite"
    )

    # Phase 9: AI Investigation Agent Verification Tests
    step("PHASE 9: AI Investigation Agent Verification Suite")
    run_cmd(
        [PYTHON_EXE, "-m", "unittest", "backend.agent.test_agent", "-v"],
        "Phase 9 Agent Test Suite (19 Tests)"
    )

    total_duration = round(time.time() - total_start, 2)
    step(f"ALL PHASES REPRODUCED & VERIFIED SUCCESSFULLY IN {total_duration}s!")

if __name__ == "__main__":
    main()
