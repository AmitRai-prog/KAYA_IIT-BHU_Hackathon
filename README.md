# Sherlock AI — Criminal Network Analysis System

An AI-powered multi-jurisdictional criminal intelligence platform bridging physical FIRs and cybercrime complaints using Knowledge Graphs, Semantic Modus Operandi Clustering, Centrality Scoring, and a Conversational AI Copilot.

---

## 🚀 Quick Start Guide

### Option A: 1-Click Launchers (Easiest on Windows)

We provide three pre-configured batch scripts in the project root:

1. **`run_pipeline.bat`** — Wipes and deterministically regenerates data, Neo4j graph, ML clusters, and risk scores from scratch (fixed seed `42`).
2. **`start_backend.bat`** — Starts FastAPI backend on `http://127.0.0.1:8000` (automatically clears any orphaned process holding port 8000).
3. **`start_frontend.bat`** — Starts the Vite React dashboard on `http://127.0.0.1:5173`.

---

### Option B: Step-by-Step PowerShell Commands

#### Step 1: Start Neo4j Database
Start the Neo4j container using Docker:
```powershell
docker compose up -d
```
*(Neo4j will be available at `bolt://localhost:7687`. Browser UI at `http://localhost:7474`)*

#### Step 2: Ensure Environment Variables
Verify that `.env` exists in the project root:
```env
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=hackathon_secret_pass
GEMINI_API_KEY=your_gemini_api_key_here
```

#### Step 3: Seed & Run Data Pipeline (Clean State)
> [!IMPORTANT]
> **Always use `.\.venv\Scripts\python.exe`**, not system `python`. System Python will throw `ModuleNotFoundError: No module named 'neo4j'` because project dependencies are isolated inside `.venv`.

In PowerShell:
```powershell
.\.venv\Scripts\python.exe -m backend.reproduce_pipeline
```
This automatically runs:
- Synthetic data generation (fixed seed `42`)
- spaCy NLP extraction & RapidFuzz entity resolution
- Neo4j graph construction (491 nodes, 895 relationships)
- MiniLM semantic embedding & DBSCAN Modus Operandi linkage
- Network centrality (PageRank, Betweenness, Louvain) & Hybrid Risk Engine
- Automated validation test suites

#### Step 4: Start Backend API (Terminal 1)
```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```
API runs on: **`http://127.0.0.1:8000`**  
API Documentation (Swagger): **`http://127.0.0.1:8000/docs`**

> [!TIP]
> If you see `[WinError 10013] An attempt was made to access a socket in a way forbidden by its access permissions`, port 8000 is already in use by a background process. Run this to free it:
> ```powershell
> Stop-Process -Id (Get-NetTCPConnection -LocalPort 8000).OwningProcess -Force
> ```

#### Step 5: Start Frontend UI (Terminal 2)
```powershell
cd frontend
npm install
npm run dev
```
Dashboard runs on: **`http://127.0.0.1:5173/`**

---

## 🧭 Live Demo & Presentation
For a 4-minute rehearsed presentation script for judges and law enforcement analysts, see:
- [docs/demo_script.md](docs/demo_script.md)

For detailed system documentation:
- **Planted Scenario Specification**: [docs/planted_scenario.md](docs/planted_scenario.md)
- **Governance & Legal Safeguards**: [docs/governance.md](docs/governance.md)
- **Neo4j Graph Schema**: [docs/schema.md](docs/schema.md)

How to Start Now
You can now start everything in either of two ways:

Way 1: Double-Click the Batch Files
Double-click start_backend.bat (Starts FastAPI on http://127.0.0.1:8000)
Double-click start_frontend.bat (Starts Vite UI on http://127.0.0.1:5173)
Way 2: From PowerShell
Backend (Terminal 1):
powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
Frontend (Terminal 2):
powershell
cd frontend
npm run dev
