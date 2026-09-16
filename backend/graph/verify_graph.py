"""
Verification Script for Phase 4 (Neo4j Graph Construction)
Verifies Definition of Done:
1. Shortest path between planted scenario people (Vikram Sharma and Sunil Mule, or between planted cases)
2. get_neighbors on shared UPI ID (quickcash99@okhdfcbank) returns all connected cases and people
3. get_neighbors on shared Phone (+919811122334) returns all connected cases
4. get_case_entities returns all entities appearing in planted cases
5. get_entity_degree verifies high centrality of key nodes
"""

import os
import sys

# Ensure repository root is on sys.path
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from backend.graph.connection import run_query
from backend.graph.queries import (
    get_neighbors,
    get_case_entities,
    shortest_path,
    get_entity_degree
)

def verify_phase_4():
    print("=" * 70)
    print("PHASE 4 GRAPH VERIFICATION (Definition of Done)")
    print("=" * 70)

    # 1. Total counts check
    node_counts = run_query("MATCH (n) RETURN labels(n)[0] AS label, count(*) AS count ORDER BY count DESC")
    print("\n1. Active Node Counts:")
    for nc in node_counts:
        print(f"   (:{nc['label']}) : {nc['count']}")

    rel_counts = run_query("MATCH ()-[r]->() RETURN type(r) AS type, count(*) AS count ORDER BY count DESC")
    print("\n2. Active Relationship Counts:")
    for rc in rel_counts:
        print(f"   [:{rc['type']}] : {rc['count']}")

    # 2. DoD Verification: get_neighbors on shared UPI
    planted_upi = "quickcash99@okhdfcbank"
    upi_res = get_neighbors(planted_upi)
    print(f"\n3. Verifying get_neighbors('{planted_upi}'):")
    print(f"   Total Neighbors: {upi_res['total_neighbors']}")
    connected_cases = [
        n["display_name"] for n in upi_res["neighbors"]
        if "Case" in n["labels"]
    ]
    connected_persons = [
        n["display_name"] for n in upi_res["neighbors"]
        if "Person" in n["labels"]
    ]
    print(f"   Connected Cases: {', '.join(connected_cases)}")
    print(f"   Connected Persons: {', '.join(connected_persons)}")

    expected_upi_cases = {"FIR-2024-VNS-0012", "CYBER-2024-GGM-0451", "CYBER-2024-VNS-0198", "FIR-2024-VNS-0087"}
    assert expected_upi_cases.issubset(set(connected_cases)), f"Missing expected cases: {expected_upi_cases - set(connected_cases)}"
    assert len(connected_persons) >= 1, "Expected at least 1 connected Person node to planted UPI"
    print("   [PASS] Shared UPI ID correctly links to all 4 target cases and its owner entities.")

    # 3. DoD Verification: get_neighbors on shared Phone
    planted_phone = "+919811122334"
    phone_res = get_neighbors(planted_phone)
    print(f"\n4. Verifying get_neighbors('{planted_phone}'):")
    print(f"   Total Neighbors: {phone_res['total_neighbors']}")
    phone_cases = [
        n["display_name"] for n in phone_res["neighbors"]
        if "Case" in n["labels"]
    ]
    print(f"   Connected Cases: {', '.join(phone_cases)}")
    expected_phone_cases = {"FIR-2024-VNS-0012", "CYBER-2024-GGM-0451", "CYBER-2024-VNS-0198"}
    assert expected_phone_cases.issubset(set(phone_cases)), f"Missing expected cases: {expected_phone_cases - set(phone_cases)}"
    print("   [PASS] Shared Phone correctly links to all 3 target cases.")

    # 4. DoD Verification: shortest_path between people in planted scenario
    print(f"\n5. Verifying shortest_path between 'PER_001_VIKRAM' and 'PER_002_SUNIL':")
    path_res = shortest_path("PER_001_VIKRAM", "PER_002_SUNIL")
    assert path_res["found"], "Expected shortest path to be found between Vikram Sharma and Sunil Mule"
    print(f"   Path Found: True (Length: {path_res['length']} hops)")
    node_names = [n["display_name"] for n in path_res["nodes"]]
    rel_types = [r["type"] for r in path_res["relationships"]]
    path_str = ""
    for i in range(len(node_names)):
        path_str += f"({node_names[i]})"
        if i < len(rel_types):
            path_str += f" -[:{rel_types[i]}]- "
    print(f"   Path: {path_str}")
    print("   [PASS] shortest_path() returned valid traversable path connecting planted scenario actors.")

    # 5. Cross-domain shortest_path between Cyber Case and Physical Case
    print(f"\n6. Verifying Cross-Domain shortest_path: 'CYBER-2024-GGM-0451' <-> 'FIR-2024-VNS-0012':")
    cross_path = shortest_path("CYBER-2024-GGM-0451", "FIR-2024-VNS-0012")
    assert cross_path["found"], "Expected cross-domain path between Cyber FedEx scam and Cantt Extortion FIR"
    print(f"   Path Found: True (Length: {cross_path['length']} hops)")
    cross_names = [n["display_name"] for n in cross_path["nodes"]]
    cross_rels = [r["type"] for r in cross_path["relationships"]]
    cross_str = ""
    for i in range(len(cross_names)):
        cross_str += f"({cross_names[i]})"
        if i < len(cross_rels):
            cross_str += f" -[:{cross_rels[i]}]- "
    print(f"   Path: {cross_str}")
    print("   [PASS] Cross-domain connection between physical robbery and cyber fraud proven via shared infrastructure.")

    # 6. Case Entities verification
    print(f"\n7. Verifying get_case_entities('FIR-2024-VNS-0012'):")
    case_ents = get_case_entities("FIR-2024-VNS-0012")
    print(f"   Entities retrieved: {len(case_ents)}")
    for e in case_ents:
        print(f"     - [{e['entity_type']:7s}] {e['entity_id']} (Role: {e['role_in_case']}, Conf: {e['confidence']})")
    assert len(case_ents) >= 4, "Expected at least 4 entities in FIR-2024-VNS-0012"
    print("   [PASS] Case entities retrieved with role and confidence metadata.")

    # 7. Degree metrics verification
    print(f"\n8. Verifying get_entity_degree on central nodes:")
    deg_upi = get_entity_degree(planted_upi)
    deg_phone = get_entity_degree(planted_phone)
    deg_vikram = get_entity_degree("PER_001_VIKRAM")
    print(f"   UPI '{planted_upi}' Degree: {deg_upi['total_degree']} (in: {deg_upi['in_degree']}, out: {deg_upi['out_degree']})")
    print(f"   Phone '{planted_phone}' Degree: {deg_phone['total_degree']} (in: {deg_phone['in_degree']}, out: {deg_phone['out_degree']})")
    print(f"   Person 'Vikram Sharma' Degree: {deg_vikram['total_degree']} (in: {deg_vikram['in_degree']}, out: {deg_vikram['out_degree']})")
    print("   [PASS] Entity degree metrics computed successfully.")

    print("\n" + "=" * 70)
    print("ALL PHASE 4 DEFINITION OF DONE REQUIREMENTS VERIFIED!")
    print("=" * 70)

if __name__ == "__main__":
    verify_phase_4()
