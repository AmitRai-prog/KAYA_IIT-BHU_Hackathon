"""
Case Timeline Extraction Module
AI-Powered Criminal Network Analysis System
Reconstructs sub-events and chronological timelines for individual cases.
Reads from Phase 2 case timeline sub-events when present, or falls back to
the case's primary incident report timestamp.
"""

import os
import sys
from typing import List, Dict, Any, Optional
import pandas as pd

# Ensure repository root is on sys.path
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from backend.graph.connection import run_query

DATA_DIR = os.path.join(REPO_ROOT, "backend", "data")
TIMELINE_CSV = os.path.join(DATA_DIR, "csv", "case_timeline_events.csv")
CASES_CSV = os.path.join(DATA_DIR, "csv", "cases.csv")

def get_case_timeline(case_id: str) -> List[Dict[str, Any]]:
    """
    Returns chronological sub-events for a given case_id.
    
    Format:
    [
        {
            "timestamp": "2024-10-15T11:20:00",
            "event_type": "Spoofed Fraud Call Initiated",
            "description": "Inbound VoIP call from +919811122334 delivering recorded IVR warning of parcel seizure."
        },
        ...
    ]
    
    If the case has granular multi-stage sub-events recorded in case_timeline_events.csv,
    they are returned sorted chronologically. Otherwise, falls back to the case's single
    incident timestamp and report narrative.
    """
    case_id_clean = str(case_id).strip()

    # 1. Attempt lookup in case_timeline_events.csv
    if os.path.exists(TIMELINE_CSV):
        df_events = pd.read_csv(TIMELINE_CSV)
        case_events = df_events[df_events["case_id"] == case_id_clean]

        if not case_events.empty:
            # Sort by event_order if available, otherwise by timestamp
            if "event_order" in case_events.columns:
                sorted_events = case_events.sort_values(by=["event_order", "timestamp"])
            else:
                sorted_events = case_events.sort_values(by="timestamp")

            timeline: List[Dict[str, Any]] = []
            for _, r in sorted_events.iterrows():
                # Map event_title or event_type
                ev_type = str(r.get("event_title") or r.get("event_type") or "INCIDENT_STAGE")
                timeline.append({
                    "timestamp": str(r["timestamp"]),
                    "event_type": ev_type,
                    "description": str(r["description"])
                })
            return timeline

    # 2. Fallback: Lookup in cases.csv
    if os.path.exists(CASES_CSV):
        df_cases = pd.read_csv(CASES_CSV)
        case_row = df_cases[df_cases["case_id"] == case_id_clean]
        if not case_row.empty:
            r = case_row.iloc[0]
            return [{
                "timestamp": str(r["timestamp"]),
                "event_type": "INCIDENT_REPORTED",
                "description": str(r["narrative_text"])
            }]

    # 3. Fallback: Lookup directly in Neo4j Case node
    q = "MATCH (c:Case {case_id: $cid}) RETURN c.timestamp AS ts, c.narrative_text AS narrative, c.title AS title"
    records = run_query(q, {"cid": case_id_clean})
    if records:
        rec = records[0]
        return [{
            "timestamp": str(rec.get("ts") or "UNKNOWN"),
            "event_type": "INCIDENT_REPORTED",
            "description": str(rec.get("narrative") or rec.get("title") or "Case record found without detailed sub-events.")
        }]

    # 4. If case_id not found anywhere
    return []

def main():
    print("=" * 70)
    print("TESTING CASE TIMELINE EXTRACTION MODULE")
    print("=" * 70)

    # 1. Test Planted Cyber Case (Multi-stage sub-events)
    test_cyber_case = "CYBER-2024-GGM-0451"
    print(f"\n1. Retrieving timeline for Planted Cyber Case ({test_cyber_case}):")
    cyber_timeline = get_case_timeline(test_cyber_case)
    print(f"   Found {len(cyber_timeline)} chronological sub-events:")
    for idx, ev in enumerate(cyber_timeline, 1):
        print(f"   [{idx}] {ev['timestamp']} | {ev['event_type']}")
        print(f"       -> {ev['description']}")

    assert len(cyber_timeline) >= 4, f"Expected at least 4 sub-events for {test_cyber_case}, got {len(cyber_timeline)}"
    # Verify chronological order
    timestamps = [ev["timestamp"] for ev in cyber_timeline]
    assert timestamps == sorted(timestamps), "Timestamps must be sorted in strictly non-decreasing chronological order!"
    print("   -> [PASS] Planted cyber case timeline verified in exact chronological order.")

    # 2. Test Planted Physical FIR
    test_physical_case = "FIR-2024-VNS-0012"
    print(f"\n2. Retrieving timeline for Planted Physical Case ({test_physical_case}):")
    phys_timeline = get_case_timeline(test_physical_case)
    print(f"   Found {len(phys_timeline)} chronological sub-events:")
    for idx, ev in enumerate(phys_timeline, 1):
        print(f"   [{idx}] {ev['timestamp']} | {ev['event_type']}")
        print(f"       -> {ev['description']}")
    assert len(phys_timeline) >= 3, "Expected at least 3 sub-events for Cantt robbery"
    print("   -> [PASS] Planted physical case timeline verified.")

    # 3. Test Generic / Unplanted Case Fallback
    generic_case = "FIR-2024-GUR-0101"
    print(f"\n3. Retrieving timeline for Generic Case ({generic_case}):")
    generic_timeline = get_case_timeline(generic_case)
    print(f"   Found {len(generic_timeline)} fallback event:")
    for ev in generic_timeline:
        print(f"   [1] {ev['timestamp']} | {ev['event_type']}")
        print(f"       -> {ev['description'][:100]}...")
    assert len(generic_timeline) == 1, "Expected single fallback event for generic case"
    assert generic_timeline[0]["event_type"] == "INCIDENT_REPORTED"
    print("   -> [PASS] Generic case fallback verified.")

    print("\n" + "=" * 70)
    print("ALL TIMELINE TESTS PASSED")
    print("=" * 70)

if __name__ == "__main__":
    main()
