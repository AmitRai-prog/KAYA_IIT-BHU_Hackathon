# Sherlock AI — Live Demonstration Script & Judge Walkthrough

**Target Presentation Time:** 3.5 – 4.0 Minutes  
**Audience:** Hackathon Judges, Law Enforcement / Cybercrime Analysts  
**Presenter Setup:**  
- Web browser open to `http://127.0.0.1:5173/` (Vite Frontend)
- Backend API running on `http://127.0.0.1:8000` (FastAPI with live Neo4j and SQLite)
- Side panel open or tabbed to initial Inspector / Graph view

---

## Script & Action Flow

```
[0:00 - 0:35] ACT 1: THE CORE PROBLEM & EXECUTIVE OVERVIEW
```
**Screen Action:**  
- Display main dashboard. Point to top navigation bar showing **API ONLINE** and live syndicate summary metrics (491 entities, 10 key relationship types, top kingpin: Vikram Sharma, top lead: Cluster #0).  
- Smoothly pan/zoom Cytoscape graph canvas showing the multi-jurisdictional network.

**Verbatim Narration:**  
> *"Good morning, judges. In modern criminal investigations, physical crimes and cybercrimes are investigated in silos. When an armed merchant extortion occurs at midnight in Varanasi, a warehouse heist happens in Lucknow, and a sophisticated FedEx customs extortion targets a citizen in Gurugram, they are logged across separate police stations, distinct state jurisdictions, and separate databases. To human officers, they look completely unrelated.*
> 
> *Sherlock AI is an intelligence copilot that automatically bridges physical FIRs and cyber complaints. By unifying graph intelligence, modus operandi NLP embeddings, network centrality, and a strictly fact-grounded conversational agent, it turns fragmented police records into actionable syndicate takedown intelligence in seconds."*

---

```
[0:35 - 1:15] ACT 2: MODUS OPERANDI LEADS & SHARED INFRASTRUCTURE
```
**Screen Action:**  
- Click the **"Leads"** tab in the sidebar.  
- Point out **Cluster #0 — #1 Priority Lead** with **46.7% Confidence**.  
- Point out the 4 shared evidence bullets: Shared UPI (`quickcash99@okhdfcbank`), Shared Phone (`+919811122334`), Shared Vehicle (`UP65AB1234`), and Shared Person (`PER_001_VIKRAM`).  
- Click the **"Highlight Cluster in Graph"** button on Cluster #0.

**Verbatim Narration:**  
> *"Rather than forcing investigators to manually sift through thousands of FIRs, our ML pipeline pairs MiniLM narrative embeddings with DBSCAN clustering. Let's look at the Leads panel.*
> 
> *Sherlock has surfaced Cluster #0 as our number-one priority lead with a 46.7% confidence rating—more than double any baseline cluster. Notice the shared infrastructure it automatically extracted: a single UPI ID `quickcash99`, a burner mobile number, and a black Bajaj Pulsar motorcycle.*
> 
> *When I click 'Highlight Cluster in Graph', the canvas immediately isolates these 5 cases spanning across Varanasi, Lucknow, and Gurugram, connected by dashed amber Modus Operandi linkages."*

---

```
[1:15 - 2:00] ACT 3: CENTRALITY SCORING & THE HYBRID RISK ENGINE
```
**Screen Action:**  
- In the highlighted graph, click on the central purple node **"Vikram Sharma"** (`PER_001_VIKRAM`).  
- The side panel automatically switches to **Inspector View**.  
- Show the two radial gauges: **Kingpin Score (68.5/100)** and **Risk Score (83.5/100)**.  
- Scroll through the 8 granular evidence telemetry bullets underneath.

**Verbatim Narration:**  
> *"Who is orchestrating this cross-state operation? When we inspect Vikram Sharma, the system displays two mathematically grounded scores.*
> 
> *First, his Kingpin Score is 68.5/100—ranked number one across the entire jurisdiction. This isn't an arbitrary number; it combines PageRank, Betweenness Centrality, and Louvain community leadership.*
> 
> *Second, our Hybrid Risk Engine scores him at 83.5/100. As you can see from the evidence cards, this is completely transparent: it flags twelve structural graph links, an abnormal Rs 330,000 transaction velocity that is 6.2 standard deviations above normal, a rapid 17-minute layering time, and direct coordination across five syndicate cases. Down below, we can even observe his mule operative, Sunil Kumar, who scores at 38.3 with direct financial conduit links."*

---

```
[2:00 - 2:35] ACT 4: RECONSTRUCTING THE CRIME TIMELINE
```
**Screen Action:**  
- Click **"View Timeline"** button on the Inspector card (or click **"Timeline"** tab and ensure `FIR-2024-VNS-0012` is selected).  
- Hover over the chronological event cards with color-coded category badges.

**Verbatim Narration:**  
> *"Detectives don't just need static networks; they need the sequence of events. In the Timeline tab for the Varanasi Cantt robbery, Sherlock reconstructs the micro-event chronology:*
> 
> *At 23:20, toll CCTV records motorcycle UP-65-AB-1234 circling the area. At 23:45, the armed ambush occurs. At 23:51, the victim is coerced into an instant digital transfer to `quickcash99`. And at 23:54, the getaway pillion rider places a call using the syndicate's burner phone. Every sub-event is timestamped and categorized chronologically for court preparation."*

---

```
[2:35 - 3:20] ACT 5: CONVERSATIONAL AI COPILOT & BIDIRECTIONAL CITATIONS
```
**Screen Action:**  
- Click the **"AI Agent"** tab.  
- Type or click the example prompt: *"Why is Vikram considered suspicious?"*  
- Press Send. Notice the tool execution status pill (`⚙ 2 Evidentiary Tools Executed`).  
- Point to the generated response, highlighting the strictly grounded evidence and interactive citation badge: `PER_001_VIKRAM ↗`.  
- Click the citation badge `PER_001_VIKRAM ↗` — show the graph re-centering and highlighting Vikram in the Cytoscape view.  
- Send a quick multi-turn follow-up: *"How are Vikram and Sunil connected?"*  
- Watch the agent call `find_path` and return the exact single-hop financial link between them.

**Verbatim Narration:**  
> *"Investigators can converse directly with our AI Investigation Copilot. When I ask 'Why is Vikram considered suspicious?', the agent doesn't guess or hallucinate. It executes live tool calls against our graph and risk engines, then synthesizes a verified factual summary.*
> 
> *Notice every single claim cites the underlying record. When I click this citation badge, the system immediately syncs the graph canvas, panning right to the target entity. And when I ask a conversational follow-up—'How are Vikram and Sunil connected?'—it maintains session state and proves their direct transaction link."*

---

```
[3:20 - 3:55] ACT 6: GEOGRAPHIC INTELLIGENCE & GOVERNANCE
```
**Screen Action:**  
- Click the **"Geo Map"** tab in the sidebar.  
- Show the interactive dark-mode Leaflet map with colored incident markers in Varanasi, Lucknow, and Gurugram.  
- Click on one of the markers to open its case popup. Filter by Varanasi.

**Verbatim Narration:**  
> *"Finally, the Geo Map visualizes spatial distribution. By sizing markers according to financial loss, investigators instantly spot the geographical footprint of the syndicate operating along the Uttar Pradesh and Haryana corridor.*
> 
> *Crucially, Sherlock is built on ethical governance:  
> 1. Our 'Flag-Not-Accuse' architecture strictly prohibits definitive guilt labels, protecting citizens against unverified accusations.  
> 2. An automated Human-in-the-Loop review catches entity-resolution false matches.  
> 3. And every single query is immutably logged to an audit trail meeting statutory requirements under the Bharatiya Nagarik Suraksha Sanhita (BNSS)."*

---

```
[3:55 - 4:00] CLOSING
```
**Screen Action:**  
- Click **"Fit"** on the GraphView to restore the full network visualization.

**Verbatim Narration:**  
> *"From raw, fragmented police reports to a fully mapped, court-admissible syndicate prosecution in under four minutes. That is Sherlock AI. Thank you, and we welcome your questions."*

---

## Quick Reference Q&A for Judges

| Potential Judge Question | Technical Fact to Cite |
|---|---|
| *"How do you prevent the AI from hallucinating criminal links?"* | The agent operates under a strict analyst prompt enforcing tool-only grounding. It has a `MAX_TOOL_LOOP_DEPTH` guard and automated test suites asserting zero unhedged guilt words and explicit confirmation of innocence for unflagged entities. |
| *"How is Modus Operandi calculated?"* | We use `SentenceTransformers(all-MiniLM-L6-v2)` to embed narratives combined with cyclical time encodings, spatial coordinates, and 13 structured features, clustered with cosine DBSCAN (`eps=0.30`). |
| *"What happens if two people have the same name?"* | RapidFuzz fuzzy resolution flags ambiguous matches with `is_ambiguous=True`. The AI Copilot detects this and prompts the officer for disambiguation (e.g. Sunil Kumar vs Sunil Verma) instead of falsely merging records. |
| *"Is this scalable for real police departments?"* | The graph architecture uses Neo4j indexes and constraints. Risk scores use deterministic NumPy Z-scores. The FastAPI backend logs every query to a tamper-evident audit table ready for CJIS / DPDP compliance. |
