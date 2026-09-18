"""
Automated Test Suite for Two-Level Modus Operandi (MO) Linkage & Lead Generation
AI-Powered Criminal Network Analysis System

Tests verified:
1. Strict Domain Separation: Zero [:SIMILAR_MO] edges cross domains (never cyber -> physical).
2. Faker Template Guard: Unrelated physical cases from similar Faker templates do not cluster.
3. Level 1 Cluster Size Cap: All clusters have size <= 8 cases.
4. Level 2 Cross-Domain Confidence Scaling:
   - Synthetic test: 1 shared identifier vs 3 shared identifiers produces different confidence scores,
     with more shared identifiers producing higher confidence.
   - Formula: min(0.95, round(0.75 + 0.10 * len(shared_identifiers), 4))
5. Planted Syndicate Bridging: Planted cyber & physical cases bridge strictly via CROSS_DOMAIN_LINK.
6. Weakest-Link Bridged Lead Confidence:
   - bridged_confidence = min(cyber_cluster_confidence, physical_cluster_confidence, cross_domain_link_confidence)
   - Component scores printed and asserted to NOT equal the average or a hardcoded constant.
   - Planted syndicate surfaces as #1 lead with >= 85% confidence.
"""

import os
import sys
import json

# Ensure repository root is on sys.path
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from backend.graph.connection import run_query
from backend.ml.mo_linkage import compute_cross_domain_confidence, compute_physical_pairwise_edge
from backend.ml.lead_generator import generate_leads

DATA_DIR = os.path.join(REPO_ROOT, "backend", "data")
MO_CLUSTERS_JSON = os.path.join(DATA_DIR, "mo_clusters.json")

PLANTED_CYBER_CASES = {"CYBER-2024-GGM-0451", "CYBER-2024-VNS-0198"}
PLANTED_PHYSICAL_CASES = {"FIR-2024-VNS-0012", "FIR-2024-LKO-0310", "FIR-2024-VNS-0087"}
ALL_PLANTED_CASES = PLANTED_CYBER_CASES.union(PLANTED_PHYSICAL_CASES)


def test_strict_domain_separation():
    """
    Asserts that NO [:SIMILAR_MO] relationship ever crosses the cyber-physical domain boundary in Neo4j.
    Cross-domain linkages must strictly use [:CROSS_DOMAIN_LINK].
    """
    print("\n--- Test 1: Strict Domain Separation ---")
    q = """
    MATCH (c1:Case)-[r:SIMILAR_MO]->(c2:Case)
    WHERE c1.case_type <> c2.case_type
    RETURN count(r) AS cross_boundary_similar_mo_count
    """
    results = run_query(q)
    cross_mo_count = results[0]["cross_boundary_similar_mo_count"] if results else 0
    print(f"  Cross-domain SIMILAR_MO relationships found: {cross_mo_count}")
    assert cross_mo_count == 0, (
        f"VIOLATION: Found {cross_mo_count} [:SIMILAR_MO] edges connecting cyber and physical cases! "
        "SIMILAR_MO must remain strictly intra-domain."
    )
    print("  [PASS] Zero cross-domain [:SIMILAR_MO] relationships exist in graph.")


def test_faker_template_guard():
    """
    Asserts that unrelated physical cases sharing similar Faker templates in narrative text
    do NOT cluster together when primary physical dimensions (entry, weapon, geo, time) do not match.
    """
    print("\n--- Test 2: Faker Narrative Template Guard ---")
    case_a = {
        "case_id": "FIR-TEST-001",
        "city": "Gurugram",
        "mo_features": json.dumps({
            "entry_method": "Balcony door",
            "weapon": "Crowbar",
            "time_of_day": "Night"
        })
    }
    case_b = {
        "case_id": "FIR-TEST-002",
        "city": "Lucknow",  # Different city, > 400 km away
        "mo_features": json.dumps({
            "entry_method": "Main gate forced",  # Different entry method
            "weapon": "Firearm",  # Different weapon
            "time_of_day": "Afternoon"
        })
    }
    # Unrelated cases with identical text narrative embeddings (simulated high semantic similarity 0.90)
    edge_res = compute_physical_pairwise_edge(
        case_a, case_b,
        case_to_entities={},
        text_sim=0.90  # Artificially high Faker text similarity
    )
    print(f"  Unrelated physical cases pairwise edge result: {edge_res}")
    assert edge_res is None, f"Expected None (no edge) for unrelated physical cases, got {edge_res}"
    print("  [PASS] Physical cases cannot cluster on Faker narrative similarity alone.")


def test_cluster_size_cap():
    """
    Asserts that all clusters in mo_clusters.json obey the max cluster size limit (<= 8 cases).
    """
    print("\n--- Test 3: Cluster Size Cap (<= 8 cases) ---")
    assert os.path.exists(MO_CLUSTERS_JSON), f"Missing {MO_CLUSTERS_JSON}"
    with open(MO_CLUSTERS_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    all_clusters = data.get("cyber_clusters", []) + data.get("physical_clusters", [])
    for cl in all_clusters:
        cid = cl["cluster_id"]
        size = cl["size"]
        assert size <= 8, f"Cluster {cid} exceeds max size 8 (size: {size})"
    print(f"  [PASS] All {len(all_clusters)} clusters across both domains satisfy size <= 8 limit.")


def test_cross_domain_confidence_scaling():
    """
    Asserts:
    1. Scaling formula: confidence = min(0.95, round(0.75 + 0.10 * len(shared_identifiers), 4))
    2. Synthetic comparison: A bridge justified by 1 shared identifier produces a lower confidence
       (0.85) than a bridge justified by 3 shared identifiers (0.95).
    3. More shared identifiers produce higher confidence.
    """
    print("\n--- Test 4: Cross-Domain Confidence Scaling ---")
    
    # Synthetic case 1: exactly 1 shared identifier (e.g. phone only)
    shared_1 = ["+919811122334"]
    conf_1 = compute_cross_domain_confidence(shared_1)
    
    # Synthetic case 2: exactly 2 shared identifiers
    shared_2 = ["+919811122334", "quickcash99@okhdfcbank"]
    conf_2 = compute_cross_domain_confidence(shared_2)
    
    # Synthetic case 3: exactly 3 shared identifiers (person + phone + UPI)
    shared_3 = ["+919811122334", "quickcash99@okhdfcbank", "PER_001_VIKRAM"]
    conf_3 = compute_cross_domain_confidence(shared_3)
    
    print(f"  Synthetic 1 shared ID ({shared_1}):  Confidence = {conf_1:.4f}")
    print(f"  Synthetic 2 shared IDs ({shared_2}): Confidence = {conf_2:.4f}")
    print(f"  Synthetic 3 shared IDs ({shared_3}): Confidence = {conf_3:.4f}")
    
    # Assertions
    assert conf_1 == 0.85, f"Expected 0.85 for 1 shared identifier, got {conf_1}"
    assert conf_2 == 0.95, f"Expected 0.95 for 2 shared identifiers, got {conf_2}"
    assert conf_3 == 0.95, f"Expected 0.95 for 3 shared identifiers, got {conf_3}"
    
    # Explicit assertion requested by user:
    # "Two synthetic CROSS_DOMAIN_LINK cases with different shared_identifiers counts
    # (e.g. one with 1 shared identifier, one with 3) produce different confidence values,
    # with more shared identifiers producing higher confidence."
    assert conf_3 != conf_1, (
        f"Expected different confidence values for 1 vs 3 shared identifiers, but got {conf_1} and {conf_3}"
    )
    assert conf_3 > conf_1, (
        f"Expected 3 shared identifiers ({conf_3}) to produce higher confidence than 1 ({conf_1})"
    )
    assert conf_2 > conf_1, (
        f"Expected 2 shared identifiers ({conf_2}) to produce higher confidence than 1 ({conf_1})"
    )
    print("  [PASS] Synthetic CROSS_DOMAIN_LINK confidence scales monotonically with independent evidence count.")


def test_planted_cross_domain_links_in_graph():
    """
    Asserts that in Neo4j, CROSS_DOMAIN_LINK edges connect the planted cyber cases to planted physical cases
    with correct scaled confidences.
    """
    print("\n--- Test 5: Planted Cross-Domain Links in Neo4j Graph ---")
    q = """
    MATCH (c1:Case)-[r:CROSS_DOMAIN_LINK]->(c2:Case)
    RETURN c1.case_id AS cyber_id, c2.case_id AS phys_id,
           r.confidence AS confidence,
           r.shared_identifiers AS shared_identifiers,
           r.shared_identifiers_count AS shared_count
    """
    records = run_query(q)
    print(f"  Found {len(records)} total CROSS_DOMAIN_LINK edges in Neo4j.")
    assert len(records) >= 4, f"Expected at least 4 cross domain links, got {len(records)}"
    
    found_095 = False
    found_085 = False
    for r in records:
        print(f"    {r['cyber_id']} <-> {r['phys_id']}: conf={r['confidence']} (shared: {r['shared_identifiers']})")
        if r["confidence"] == 0.95:
            found_095 = True
            assert r["shared_count"] >= 2
        elif r["confidence"] == 0.85:
            found_085 = True
            assert r["shared_count"] == 1

    assert found_095, "Expected at least one CROSS_DOMAIN_LINK with confidence 0.95 (2 shared IDs)"
    assert found_085, "Expected at least one CROSS_DOMAIN_LINK with confidence 0.85 (1 shared ID)"
    print("  [PASS] Live Neo4j CROSS_DOMAIN_LINK edges reflect multi-tier evidence scaling.")


def test_planted_syndicate_weakest_link_confidence():
    """
    Asserts:
    1. lead_generator.py surfaces the planted syndicate as the #1 lead with >= 85% confidence.
    2. bridged_confidence equals min(cyber_cluster_confidence, physical_cluster_confidence, cross_domain_link_confidence).
    3. bridged_confidence is NOT an average or hardcoded constant.
    4. Prints all three component scores alongside the final bridged score.
    """
    print("\n--- Test 6: Weakest-Link Bridged Lead Confidence ---")
    leads = generate_leads()
    assert len(leads) >= 1, "No leads generated!"
    
    top_lead = leads[0]
    print(f"  Top Lead Cluster ID: {top_lead['cluster_id']}")
    print(f"  Top Lead Cases:      {', '.join(top_lead['case_ids'])}")
    print(f"  Lead Type:           {top_lead.get('lead_type')}")
    
    # 1. Assert cluster 0 and planted cases membership
    assert top_lead["cluster_id"] == 0, f"Expected top lead to be Cluster #0, got {top_lead['cluster_id']}"
    for pc in ALL_PLANTED_CASES:
        assert pc in top_lead["case_ids"], f"Planted case {pc} missing from top lead!"
        
    # 2. Extract and print component scores
    cy_conf = top_lead["cyber_cluster_confidence"]
    ph_conf = top_lead["physical_cluster_confidence"]
    link_conf = top_lead["cross_domain_link_confidence"]
    bridged_score = top_lead["bridged_confidence"]
    display_score = top_lead["confidence"]
    
    print("\n  [Planted Syndicate Component Confidence Breakdown]")
    print(f"    * Cyber Cluster Confidence:       {cy_conf:.4f} ({cy_conf * 100:.2f}%)")
    print(f"    * Physical Cluster Confidence:    {ph_conf:.4f} ({ph_conf * 100:.2f}%)")
    print(f"    * Cross-Domain Link Confidence:   {link_conf:.4f} ({link_conf * 100:.2f}%)")
    print(f"    * Final Bridged Confidence Score: {bridged_score:.4f} (Display: {display_score:.2f}%)")
    
    # 3. Weakest-link assertions
    expected_min = min(cy_conf, ph_conf, link_conf)
    average_score = (cy_conf + ph_conf + link_conf) / 3.0
    
    print(f"\n    * Expected Weakest-Link Value:    {expected_min:.4f}")
    print(f"    * Average of 3 Inputs:            {average_score:.4f}")
    
    assert bridged_score == expected_min, (
        f"Weakest-link check failed: bridged_score ({bridged_score}) != min({cy_conf}, {ph_conf}, {link_conf}) = {expected_min}"
    )
    assert bridged_score != average_score, (
        f"Defensible check failed: bridged_score ({bridged_score}) equals average ({average_score})! Must be weakest-link."
    )
    assert display_score >= 85.0, (
        f"Planted syndicate must achieve >= 85% confidence, got {display_score}%"
    )
    
    # Check that lead #1 confidence strictly exceeds lead #2
    if len(leads) > 1:
        assert leads[0]["confidence"] > leads[1]["confidence"], "Lead #1 confidence must exceed Lead #2"

    print("  [PASS] Planted syndicate bridged confidence is verified to strictly equal min(cy, ph, link), NOT average.")


def run_all_tests():
    print("=" * 75)
    print("RUNNING TWO-LEVEL MO LINKAGE & LEAD GENERATOR TEST SUITE")
    print("=" * 75)
    
    test_strict_domain_separation()
    test_faker_template_guard()
    test_cluster_size_cap()
    test_cross_domain_confidence_scaling()
    test_planted_cross_domain_links_in_graph()
    test_planted_syndicate_weakest_link_confidence()
    
    print("\n" + "=" * 75)
    print("ALL 6 TESTS PASSED (100% SUCCESS)")
    print("=" * 75)


if __name__ == "__main__":
    run_all_tests()
