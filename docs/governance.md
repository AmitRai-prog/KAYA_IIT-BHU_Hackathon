# System Governance, Ethical Guardrails & Legal Accountability

## 1. The Flag-Not-Accuse Principle

### 1.1 Philosophical & Operational Definition
In modern criminal intelligence analysis, artificial intelligence must operate strictly as an **investigative decision-support system**, never as a judicial arbiter. The **Flag-Not-Accuse Principle** dictates that:
1. The system **never declares guilt, innocence, or legal culpability**.
2. Telemetry and graph models produce **probabilistic investigative leads for human review**, characterized by statistical indicators, network topology, and corroborated physical artifacts.
3. Every output must be **factually grounded and directly auditable** against source documentation (First Information Reports, cybercrime complaints, CDR transcripts, or banking UTR records).

### 1.2 Code-Level Enforcement

The Flag-Not-Accuse Principle is not merely a policy statement; it is enforced programmatically throughout the architecture:

#### A. Phase 6: Objective Scoring & Non-Accusatory Nomenclature
In [`backend/ml/risk_scoring.py`](file:///d:/IIT%20BHU/backend/ml/risk_scoring.py):
- **Role Taxonomy (Lines 52–68)**: Entity roles are strictly categorized into administrative investigative statuses:
  - `HIGH_CENTRALITY_LEAD`: Network topology indicates high bridge or flow centrality.
  - `LEAD_FOR_REVIEW`: Elevated statistical or modus operandi telemetry requiring review.
  - `UNFLAGGED`: Baseline entity with zero adverse indicators.
  - *No entity is ever labeled "criminal", "perpetrator", or "guilty".*
- **Decomposed, White-Box Mathematical Scoring (Lines 85–155)**:
  `compute_hybrid_risk_score()` computes scores transparently across 4 distinct dimensions:
  $$\text{Risk Score} = 0.35 \times \text{Network Risk} + 0.30 \times \text{Txn Risk} + 0.25 \times \text{MO Risk} + 0.10 \times \text{Behavior Risk}$$
  - **Transaction Risk**: Driven by a transparent statistical Z-score against population baselines ($\mu = \text{Rs. } 27,682$, $\sigma = \text{Rs. } 19,504$):
    $$Z = \frac{\text{Transfer Amount} - \mu}{\sigma}$$
  - **Evidence Bullets**: The engine outputs explicit, mathematically verifiable evidence statements (e.g. `Anomalous financial velocity: Rs. 330,000 across 5 transfers; single transfer +6.27 sigma above baseline`) rather than subjective characterizations.

In [`backend/ml/influence_scoring.py`](file:///d:/IIT%20BHU/backend/ml/influence_scoring.py):
- **Centrality Metrics (Lines 60–115)**: `compute_kingpin_scores()` relies on objective NetworkX graph mathematics (PageRank, betweenness centrality, Louvain community detection).
- Structural explanations (`reasons`) describe graph connectivity objectively (e.g. *"Connected to 12 direct network entities"*, *"Acts as an intermediary bridging network components"*), completely avoiding moral or criminal judgments.

#### B. Phase 9: System Prompts & Negative Guilt Assertions
In [`backend/agent/agent.py`](file:///d:/IIT%20BHU/backend/agent/agent.py):
- **System Prompt Rules (Lines 48–105)**:
  ```text
  1. STRICT FACTUAL GROUNDING:
     You may ONLY state facts, connections, scores, and timelines explicitly returned
     by your tool calls. NEVER infer, hallucinate, assume, or speculate about any
     connection between entities unless a tool call result explicitly proves it.

  3. ZERO UNHEDGED GUILT LANGUAGE:
     NEVER use unhedged guilt assertions such as: "is guilty of", "committed the crime",
     "is the criminal", "convicted of", or "perpetrated the offense".
     INSTEAD, use objective evidentiary phrasing such as: "is named as an accused in [Case ID]",
     "is linked via shared phone [Phone] to [Case ID]", "is flagged with a risk score of [Score]",
     "evidence indicates association with...", or "suspected of involvement in...".

  5. UNFLAGGED AND UNCONNECTED ENTITIES:
     If an entity has no adverse records, 0 risk score, or no criminal links in the
     database, clearly state that no adverse criminal records, connections, or risk
     flags were found in the database.
  ```
- **Automated Test Enforcement (`backend/agent/test_agent.py`)**:
  - The verification suite explicitly tests all model outputs against `FORBIDDEN_GUILT_WORDS = ["is guilty of", "committed the crime", "is the criminal", "convicted of", "perpetrated the offense"]`. Any assertion of unhedged guilt triggers an immediate test failure.
  - An adversarial test (`test_live_unflagged_adversarial_query`) verifies that querying an innocent/unconnected entity produces an explicit finding of no adverse links, proving the system does not fabricate culpability.

---

## 2. Requirements for Production Deployment

While this hackathon prototype demonstrates graph analytics, ML linkages, and AI copilot interaction, deploying in an active law enforcement or intelligence environment mandates enterprise legal, security, and governance frameworks:

```mermaid
graph TD
    subgraph Data Sources & Legal Basis
        DS1[FIRs & Crime Diary - Sec 154/173 CrPC / BNSS]
        DS2[CDR & Tower Dumps - Sec 91 CrPC / BNSS]
        DS3[Banking & UPI - PMLA Sec 12 / Sec 91 CrPC]
        DS4[ANPR & CCTV - Police Act / State CCTV Rules]
    end

    subgraph Security & Access Control
        RBAC[Role-Based Access Control - ABAC / RBAC]
        Masking[Field-Level PII Masking & Vault]
        Audit[Immutable Audit Logging - WORM / HMAC]
    end

    subgraph Governance & Compliance
        DPDP[DPDP Act 2023 - Purpose Limitation]
        TTL[Automated Data Retention & Expungement TTL]
        HITL[Human-in-the-Loop Review Queue]
    end

    DS1 & DS2 & DS3 & DS4 --> RBAC
    RBAC --> Masking --> Audit --> HITL --> TTL
```

### 2.1 Role-Based Access Control (RBAC) & Dynamic Masking
1. **Hierarchical Permissions**:
   - **Investigating Officer (IO)**: Restricted access scoped exclusively to cases assigned to their police station or jurisdiction.
   - **Forensic & Data Analyst**: Read access to graph analytics, embeddings, and telemetry; cannot unmask sensitive citizen records without supervisory approval.
   - **Supervisory Officer (SP / Commissioner)**: Cross-boundary syndicate views and authorization to sign off on entity unmasking.
   - **Auditor / Oversight Magistrate**: Read-only access to immutable audit trails and compliance logs.
2. **Field-Level PII Masking**:
   - Identity parameters (Aadhaar numbers, bank account numbers, exact home addresses, phone numbers) must be masked at rest and in transit (e.g. `+919811****34`, `XXXX-XXXX-1234`).
   - Unmasking requires a dual-authorization token and an entry in the legal warrant log.

### 2.2 Data Retention Limits & Automated Expungement
In accordance with the **Digital Personal Data Protection (DPDP) Act 2023** and procedural criminal law:
1. **Retention Schedules (TTL)**:
   - **Unflagged Peripheral Entities (Witnesses, Bystanders, Informants)**: Retained for a maximum of 90 days following case closure, after which automated tombstoning and deletion occurs.
   - **Active Cases**: Maintained until the final charge-sheet / closure report is filed in court.
   - **Acquittals & Discharges**: Judicial acquittal orders must trigger an automated purge of derived graph linkages and score properties to honor the right to privacy and legal rehabilitation.
2. **Tombstoning vs. Soft-Delete**:
   - Deleted entities must be cryptographically excised from the graph database (`DETACH DELETE`), and embeddings updated to prevent ghost clustering.

### 2.3 Legal Basis & Chain-of-Custody for Ingested Data Sources

| Data Source | Legal Basis under Indian Law | Mandatory Compliance & Authorizations |
| :--- | :--- | :--- |
| **Physical FIRs & Case Diaries** | Section 154 CrPC / Section 173 BNSS | Ingested directly from official CCTNS (Crime and Criminal Tracking Network & Systems) feeds. |
| **Call Detail Records (CDR) & IPDR** | Section 91 CrPC / Section 94 BNSS; Indian Telegraph Act | Requires formal written requisition approved by an officer of Superintendent of Police (SP) rank or judicial magistrate. |
| **UPI VPAs & Banking Transactions** | Section 91 CrPC; Prevention of Money Laundering Act (PMLA) Section 12 | Requisition to designated nodal officers of member banks; UTR logs cryptographically verified. |
| **CCTV & ANPR Vehicle Logs** | State Public Safety / CCTV Implementation Acts | Public domain surveillance footage certified under Section 65B of Indian Evidence Act / Section 63 BSA. |

### 2.4 Immutable Audit Logging Architecture
Implemented in prototype via [`backend/api/audit.py`](file:///d:/IIT%20BHU/backend/api/audit.py):
- Every query records `{timestamp, query_type, query_params, endpoint, client_ip, status_code}`.
- In production, this table is mirrored to **Write-Once-Read-Many (WORM)** cloud storage or cryptographic hash-chained ledgers (HMAC-SHA256) to ensure logs cannot be altered by administrators or rogue actors.

---

## 3. Mitigating Entity Resolution Errors (Phase 3) & Preventing False Linkage

### 3.1 The False Linkage Threat
In Phase 3 ([`backend/nlp/resolution.py`](file:///d:/IIT%20BHU/backend/nlp/resolution.py)), Natural Language Processing extracts person names using spaCy NER and deduplicates spelling variants using RapidFuzz string similarity and phonetic heuristics.

**How False Linkage Happens**:
Common Indian names (e.g. *"Ramesh Kumar"*, *"Sunil Verma"*, *"Md. Rafiq"*) frequently share high string similarity (>85%) or identical soundex encodings with syndicate members. If an entity resolution algorithm aggressively merges records based solely on name similarity without secondary corroboration:
1. An innocent civilian named *"Sunil Verma"* would be collapsed into the same graph node as syndicate operative *"Sunil Kumar"*.
2. The innocent person would erroneously inherit the syndicate operative's high Kingpin Score, risk classification, and criminal case linkages.
3. This constitutes an egregious violation of civil liberties and investigative integrity.

### 3.2 Production Human-in-the-Loop (HITL) Workflow

To prevent false linkage, production deployments implement a **Three-Tier Resolution Architecture**:

```mermaid
graph TD
    A[Extracted Name Pair] --> B{Fuzzy Similarity Score}
    B -->|Score < 75%| C[Auto-Reject: Keep Separate Nodes]
    B -->|Score >= 95% AND Hard Anchor Match| D[Auto-Merge: Corroborated Identity]
    B -->|Score 75% - 94% OR Missing Anchor| E[Staged for HITL Review Queue]
    E --> F[Investigator Verification Console]
    F -->|Review FIR Excerpts, DOB, Address| G{Investigator Decision}
    G -->|Confirmed Merge| H[Merge Entities in Neo4j with Electronic Signature]
    G -->|Confirmed Distinct| I[Mark as Disambiguated Alias / Separate Nodes]
```

#### 1. Corroborating Hard Anchors
A name match is **never** merged automatically unless accompanied by at least one verified hard identifier:
- Common Phone Number IMEI / IMSI.
- Verified Bank Account / PAN / Aadhaar Hash.
- Parentage / Guardian Name Match (*Father's Name* extracted from FIR).
- Geographic Co-location within verified residential pin code.

#### 2. The Disambiguation Safeguard (Code-Enforced)
As implemented in Phase 9 ([`backend/agent/tools.py`](file:///d:/IIT%20BHU/backend/agent/tools.py#L30-L105)):
When an investigator queries a name that resolves to multiple candidates (such as searching for *"Sunil"* matching both `Sunil Kumar Mule` and `Sunil Verma`):
- The system **prohibits automated assumption**.
- The API returns `is_ambiguous: True` along with the candidate profiles.
- The AI Agent generates an interactive clarifying question asking the investigator to disambiguate based on location, age, or case reference.

#### 3. Reversible Merges & Lineage Auditing
- Merged entities in Neo4j retain complete provenance in an `alias_history` JSON property.
- The system provides an idempotent `SPLIT_ENTITY` mutation allowing investigators to instantaneously undo an erroneous merge and recalculate centrality and risk scores across the network without data loss.
