# Sherlock AI — Criminal Network Analysis System

An AI-powered multi-jurisdictional criminal intelligence platform bridging physical FIRs and cybercrime complaints using Knowledge Graphs, Semantic Modus Operandi Clustering, Centrality Scoring, and a Conversational AI Copilot.

## Table of Contents

- [What It Does](#what-it-does)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Setup](#setup)
  - [Prerequisites](#prerequisites)
  - [1. Clone & Environment](#1-clone--environment)
  - [2. Start Neo4j](#2-start-neo4j)
  - [3. Backend Setup](#3-backend-setup)
  - [4. Generate & Load Data](#4-generate--load-data)
  - [5. Frontend Setup](#5-frontend-setup)
  - [6. Run Everything](#6-run-everything)
- [Environment Variables](#environment-variables)
- [Deployment (Demo Hosting)](#deployment-demo-hosting)
- [Core Design Principles](#core-design-principles)
- [Team](#team)
- [Roadmap](#roadmap)

---

## What It Does

- **Ingests** FIRs (physical crime) and cybercrime complaints, and extracts entities (people, phones, UPI IDs, vehicles) via NLP + fuzzy entity resolution.
- **Builds a unified Neo4j knowledge graph** — one connected structure for both crime domains.
- **Links cases** two ways:
  - *Direct evidence* — shared phone calls, transactions, co-occurrence in a case.
  - *MO pattern linkage* — cyber cases cluster with cyber cases, physical with physical, using domain-appropriate signals (never raw text similarity alone).
- **Bridges cyber and physical crime** — but *only* when a hard, named piece of evidence (shared phone, UPI ID, or resolved person) connects them. No evidence, no link — by design, most cyber/physical pairs show zero connection.
- **Scores** entities with an explainable Kingpin (influence) score and a Hybrid Risk score — every number is weighted, cited, and traceable to its evidence.
- **Answers investigator questions** via a tool-grounded conversational AI agent — every claim is cited back to a real case/entity ID, and it is adversarially tested to never fabricate a connection.
- **Flags, never accuses** — every output is a lead for human review, not a verdict.

---

## Architecture

```
Cyber Complaints ─┐                                    ┌─ Cyber MO Clustering ─┐
                   ├─ NLP Extraction ─ Neo4j Graph ─────┤                       ├─ Cross-Domain Bridge ─ Scoring ─ Dashboard + Agent
Physical FIRs ─────┘                                    └─ Physical MO Cluster ─┘        (evidence-gated)
```

Cyber and physical cases are processed in parallel, merge into one knowledge graph, split again for domain-specific pattern clustering, and merge a final time — only with hard evidence — into a unified scoring and delivery layer. See `docs/architecture.png` for the full diagram.

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Backend** | Python · FastAPI · Neo4j (Community Edition) |
| **NLP / Entity Resolution** | spaCy (NER) · regex extractors · fuzzy/phonetic matching |
| **Machine Learning** | sentence-transformers · scikit-learn (DBSCAN, Isolation Forest) |
| **AI Agent** | Tool-grounded LLM (function-calling) · session-based multi-turn memory |
| **Frontend** | React (Vite) · Cytoscape.js (graph) · Leaflet (geospatial) |
| **Deployment** | Docker Compose (dev) · Neo4j Aura · Render/Railway (API) · Vercel (frontend) |

---

## Project Structure

```
/backend
  /data      → synthetic data generation scripts + generated CSV/SQLite
  /nlp       → entity extraction, entity resolution
  /graph     → Neo4j loader, Cypher query wrappers
  /ml        → MO clustering, Kingpin/risk scoring, lead generation
  /agent     → LLM tool-calling wrapper (the investigation agent)
  /api       → FastAPI app, routers per feature
  main.py
/frontend
  /src
    /components  → GraphView, ScoreCard, LeadCard, Timeline, AgentChat, HeatMap
    /api         → API client functions
    App.jsx
/docs
  schema.md
  planted_scenario.md
  governance.md
  architecture.png
docker-compose.yml
```

---

## Setup

### Prerequisites

- [Docker](https://www.docker.com/) (for Neo4j)
- [Python 3.10+](https://www.python.org/)
- [Node.js 18+](https://nodejs.org/) and npm
- An API key for your chosen LLM provider (Claude or Gemini)

### 1. Clone & Environment

```bash
git clone <your-repo-url>
cd <repo-folder>
cp .env.example .env   # fill in your real values — see Environment Variables below
```

### 2. Start Neo4j

```bash
docker-compose up -d
```

Neo4j Browser will be available at `http://localhost:7474` (default credentials are set in `docker-compose.yml` / your `.env`).

### 3. Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 4. Generate & Load Data

```bash
python data/generate_synthetic_data.py     # creates the demo dataset
python nlp/extract_entities.py             # entity extraction + resolution
python graph/load_graph.py                 # loads everything into Neo4j
python ml/mo_linkage.py                    # runs MO clustering + cross-domain bridging
python ml/scoring.py                       # computes Kingpin + Hybrid Risk scores
```

> Re-run the full pipeline any time from a clean Neo4j instance — it's designed to be idempotent and reproducible (fixed random seed).

### 5. Frontend Setup

```bash
cd frontend
npm install
```

### 6. Run Everything

```bash
# Terminal 1 — backend
cd backend && uvicorn main:app --reload --port 8000

# Terminal 2 — frontend
cd frontend && npm run dev
```

Open the frontend at `http://localhost:5173` (or whatever port Vite reports).

---

## Environment Variables

Create `backend/.env` (never commit this — only commit `.env.example`):

```
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password_here

ANTHROPIC_API_KEY=your_key_here
# or: GEMINI_API_KEY=your_key_here
```

Create `frontend/.env`:

```
VITE_API_URL=http://localhost:8000
```

---

## Deployment (Demo Hosting)

For a live demo URL:

1. **Neo4j Aura** (free tier) — cloud-hosted graph DB, no Docker needed.
2. **Render or Railway** — deploy `/backend` as a Python web service; set env vars in the host dashboard.
3. **Vercel** — deploy `/frontend`; set `VITE_API_URL` to your deployed backend URL.
4. Update CORS in the backend to allow your deployed frontend origin.

> Free-tier backends may cold-start after inactivity — open your demo URL a few minutes before presenting to warm it up.

---

## Core Design Principles

- **Flag, never accuse** — every output is a lead with a confidence score, never a stated verdict.
- **Evidence over inference** — identifier-based evidence (shared phone/UPI/person) always outweighs text similarity; free-text similarity is capped at ~15% weight and can never solely justify a link.
- **Cyber and physical crime are never linked directly** — only bridged through a dedicated, evidence-gated cross-domain step.
- **Honest confidence** — clusters below a 60% confidence floor are labeled "needs manual review," never presented as a confirmed syndicate.
- **Explainable scoring** — every Kingpin/Risk score is a fixed, visible weighted formula, never a tuned-to-fit black box.
- **Adversarially tested** — the AI agent is deliberately probed with trick questions and unrelated entities to confirm it never fabricates a connection.
- **Auditable** — every query is logged for governance and accountability.

---

## Roadmap

- **Near term:** real case-management data intake, role-based access control + audit trail, multilingual entity resolution
- **Mid term:** voice/call-record ingestion, human-in-the-loop feedback for clustering, mobile app for field investigators
- **Long term:** pilot with a state cybercrime cell or police intelligence wing, cross-jurisdiction data sharing, predictive resourcing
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

##Team

Amit Vikram Rai , Arjun Chandgude
