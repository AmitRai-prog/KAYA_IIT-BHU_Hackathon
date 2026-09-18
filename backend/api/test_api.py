"""
Automated Test Suite for FastAPI REST Endpoints (Phase 8)
Tests both happy paths with planted scenario entities and negative 404 validation.
"""

import os
import sys
from fastapi.testclient import TestClient

# Ensure repository root is on sys.path
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from backend.main import app

client = TestClient(app)

def test_health():
    print("Testing GET /health...")
    response = client.get("/health")
    assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    data = response.json()
    assert data["status"] == "healthy"
    assert data["database"] == "connected"
    print("  [PASS] /health is healthy and connected to Neo4j.")

def test_graph_endpoint():
    print("Testing GET /graph...")
    # Full graph
    res = client.get("/graph?limit=500")
    assert res.status_code == 200
    data = res.json()
    assert "nodes" in data and "links" in data
    assert len(data["nodes"]) >= 50
    assert len(data["links"]) >= 50
    print(f"  [PASS] /graph returned {data['total_nodes']} nodes, {data['total_links']} links.")

    # Filtered graph by case_type
    res_filt = client.get("/graph?case_type=cyber&limit=100")
    assert res_filt.status_code == 200
    data_filt = res_filt.json()
    assert "nodes" in data_filt
    print(f"  [PASS] /graph with case_type=cyber returned {data_filt['total_nodes']} nodes.")

def test_person_endpoint():
    print("Testing GET /person/{id}...")
    # 1. Planted Mastermind: Vikram Sharma
    res_vikram = client.get("/person/PER_001_VIKRAM")
    assert res_vikram.status_code == 200
    v = res_vikram.json()
    assert v["person_id"] == "PER_001_VIKRAM"
    assert "Vikram" in v["canonical_name"]
    assert v["kingpin_score"] >= 60.0
    assert v["risk_score"] >= 70.0
    assert len(v["evidence_bullets"]) >= 4
    assert len(v["reasons"]) >= 2
    assert "sub_scores" in v
    print(f"  [PASS] /person/PER_001_VIKRAM: Kingpin={v['kingpin_score']}, Risk={v['risk_score']}")

    # 2. Planted Mule: Sunil Kumar
    res_sunil = client.get("/person/PER_002_SUNIL")
    assert res_sunil.status_code == 200
    s = res_sunil.json()
    assert s["person_id"] == "PER_002_SUNIL"
    assert s["risk_score"] >= 35.0
    print(f"  [PASS] /person/PER_002_SUNIL: Risk={s['risk_score']}")

    # 3. Negative test: Unknown Person ID -> 404
    res_404 = client.get("/person/UNKNOWN_PERSON_9999")
    assert res_404.status_code == 404, f"Expected 404, got {res_404.status_code}"
    assert "not found" in res_404.json()["detail"].lower()
    print("  [PASS] /person/UNKNOWN_PERSON_9999 returned clean 404.")

def test_case_endpoints():
    print("Testing GET /case/{id} and /case/{id}/timeline...")
    # 1. Planted Physical FIR
    res_case = client.get("/case/FIR-2024-VNS-0012")
    assert res_case.status_code == 200
    c = res_case.json()
    assert c["case_id"] == "FIR-2024-VNS-0012"
    assert c["case_type"] == "physical"
    assert c["city"] == "Varanasi"
    assert len(c["connected_entities"]) >= 3
    print(f"  [PASS] /case/FIR-2024-VNS-0012: {len(c['connected_entities'])} connected entities.")

    # 2. Timeline for Planted Cyber Case
    res_tl = client.get("/case/CYBER-2024-GGM-0451/timeline")
    assert res_tl.status_code == 200
    tl = res_tl.json()
    assert len(tl) == 5
    ts_list = [ev["timestamp"] for ev in tl]
    assert ts_list == sorted(ts_list), "Timeline must be strictly chronological"
    print(f"  [PASS] /case/CYBER-2024-GGM-0451/timeline returned {len(tl)} chronological sub-events.")

    # 3. Negative tests: Unknown Case ID -> 404
    res_case_404 = client.get("/case/NONEXISTENT_CASE_9999")
    assert res_case_404.status_code == 404
    print("  [PASS] /case/NONEXISTENT_CASE_9999 returned clean 404.")

    res_tl_404 = client.get("/case/NONEXISTENT_CASE_9999/timeline")
    assert res_tl_404.status_code == 404
    print("  [PASS] /case/NONEXISTENT_CASE_9999/timeline returned clean 404.")

def test_cases_endpoint():
    print("Testing GET /cases (geospatial & list)...")
    res = client.get("/cases")
    assert res.status_code == 200
    cases = res.json()
    assert len(cases) == 85
    # Verify all have required schema fields
    for c in cases[:10]:
        assert "id" in c and "lat" in c and "lng" in c and "loss" in c and "location_name" in c
        assert c["lat"] is not None and c["lng"] is not None
    # Verify filtering
    res_phys = client.get("/cases?case_type=physical")
    assert res_phys.status_code == 200
    assert len(res_phys.json()) == 50
    res_vns = client.get("/cases?city=Varanasi")
    assert res_vns.status_code == 200
    assert len(res_vns.json()) == 25
    print(f"  [PASS] /cases returned all {len(cases)} cases with valid coordinates and filters.")

def test_linked_cases_endpoint():
    print("Testing GET /linked-cases/{id}...")
    # Planted Case: FIR-2024-VNS-0012
    res = client.get("/linked-cases/FIR-2024-VNS-0012")
    assert res.status_code == 200
    linked = res.json()
    assert len(linked) >= 4, f"Expected at least 4 linked cases, got {len(linked)}"
    linked_ids = [item["case_id"] for item in linked]
    assert "FIR-2024-VNS-0087" in linked_ids
    assert "FIR-2024-LKO-0310" in linked_ids
    assert "CYBER-2024-VNS-0198" in linked_ids
    assert "CYBER-2024-GGM-0451" in linked_ids
    # Verify properties
    first = linked[0]
    assert "similarity_score" in first
    assert "matching_dimensions" in first
    assert "shared_artifacts" in first
    assert "cross_boundary" in first
    print(f"  [PASS] /linked-cases/FIR-2024-VNS-0012 returned {len(linked)} cross-domain linked cases.")

    # Negative test: Unknown Case ID -> 404
    res_404 = client.get("/linked-cases/UNKNOWN_CASE_999")
    assert res_404.status_code == 404
    print("  [PASS] /linked-cases/UNKNOWN_CASE_999 returned clean 404.")

def test_leads_endpoint():
    print("Testing GET /leads...")
    res = client.get("/leads")
    assert res.status_code == 200
    leads = res.json()
    assert len(leads) >= 1
    top_lead = leads[0]
    assert top_lead["cluster_id"] == 0, f"Expected Cluster #0 as #1 lead, got {top_lead['cluster_id']}"
    assert top_lead["confidence"] >= 45.0
    ev_str = " ".join(top_lead["evidence"])
    assert "quickcash99@okhdfcbank" in ev_str
    assert "+919811122334" in ev_str
    assert "UP65AB1234" in ev_str
    print(f"  [PASS] /leads correctly surfaced Cluster #0 as #1 lead (Confidence: {top_lead['confidence']:.2f}).")

def test_path_endpoint():
    print("Testing GET /path?from=...&to=...")
    # 1. Financial path between Vikram and Sunil
    res_path1 = client.get("/path?from=PER_001_VIKRAM&to=PER_002_SUNIL")
    assert res_path1.status_code == 200
    p1 = res_path1.json()
    assert p1["found"] is True
    assert p1["length"] >= 1
    print(f"  [PASS] /path (Vikram -> Sunil): Found={p1['found']}, Hops={p1['length']}.")

    # 2. Path between Cyber complaint and Physical FIR (connected directly via SIMILAR_MO or via shared UPI/Phone)
    res_path2 = client.get("/path?from=CYBER-2024-GGM-0451&to=FIR-2024-VNS-0012")
    assert res_path2.status_code == 200
    p2 = res_path2.json()
    assert p2["found"] is True
    assert p2["length"] >= 1
    print(f"  [PASS] /path (Cyber -> FIR): Found={p2['found']}, Hops={p2['length']}.")

    # 3. Path between Mastermind Vikram and Cyber complaint (2 hops via owned Phone / UPI)
    res_path3 = client.get("/path?from=PER_001_VIKRAM&to=CYBER-2024-GGM-0451")
    assert res_path3.status_code == 200
    p3 = res_path3.json()
    assert p3["found"] is True
    assert p3["length"] == 2
    print(f"  [PASS] /path (Vikram -> Cyber): Found={p3['found']}, Hops={p3['length']}.")

    # 4. Negative test: Unknown endpoints -> 404
    res_path_404 = client.get("/path?from=NONEXISTENT_A&to=NONEXISTENT_B")
    assert res_path_404.status_code == 404
    print("  [PASS] /path with nonexistent entity returned clean 404.")

def test_kingpin_scores_endpoint():
    print("Testing GET /kingpin-scores...")
    res = client.get("/kingpin-scores?limit=5")
    assert res.status_code == 200
    top_entities = res.json()
    assert len(top_entities) == 5
    assert top_entities[0]["person_id"] == "PER_001_VIKRAM"
    assert top_entities[0]["kingpin_score"] >= 60.0
    print(f"  [PASS] /kingpin-scores: Top entity is {top_entities[0]['canonical_name']} ({top_entities[0]['kingpin_score']:.2f}).")

def run_all_tests():
    print("=" * 70)
    print("RUNNING FASTAPI ENDPOINT AUTOMATED TEST SUITE (Phase 8)")
    print("=" * 70)
    test_health()
    test_graph_endpoint()
    test_person_endpoint()
    test_case_endpoints()
    test_cases_endpoint()
    test_linked_cases_endpoint()
    test_leads_endpoint()
    test_path_endpoint()
    test_kingpin_scores_endpoint()
    print("=" * 70)
    print("ALL 8 ENDPOINTS TESTED & VERIFIED (100% PASS)")
    print("=" * 70)

if __name__ == "__main__":
    run_all_tests()
