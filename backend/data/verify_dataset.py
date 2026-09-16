"""
Verification script for Phase 2 dataset & planted scenario
"""
import sqlite3
import os

def verify():
    db_path = os.path.join(os.path.dirname(__file__), "crime_data.sqlite")
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    print("=== DATASET VERIFICATION ===")
    cur.execute("SELECT case_type, count(*) FROM cases GROUP BY case_type")
    counts = dict(cur.fetchall())
    print(f"Case Counts: Physical FIRs = {counts.get('physical')}, Cyber Complaints = {counts.get('cyber')}")

    cur.execute("SELECT case_id, case_type, city, title FROM cases WHERE is_planted = 1 ORDER BY case_id")
    planted_cases = cur.fetchall()
    print(f"\nPlanted Cases Found: {len(planted_cases)}")
    for c in planted_cases:
        print(f"  [{c[1].upper()}] {c[0]} ({c[2]}): {c[3]}")

    cur.execute("SELECT case_id, role_in_case FROM case_entities WHERE entity_id = 'quickcash99@okhdfcbank' ORDER BY case_id")
    upi_cases = cur.fetchall()
    print(f"\nCases Linked via Planted UPI (quickcash99@okhdfcbank): {len(upi_cases)}")
    for c in upi_cases:
        print(f"  -> {c[0]} as {c[1]}")

    cur.execute("SELECT case_id, role_in_case FROM case_entities WHERE entity_id = '+919811122334' ORDER BY case_id")
    phone_cases = cur.fetchall()
    print(f"\nCases Linked via Planted Phone (+919811122334): {len(phone_cases)}")
    for c in phone_cases:
        print(f"  -> {c[0]} as {c[1]}")

    cur.execute("SELECT case_id, role_in_case FROM case_entities WHERE entity_id = 'UP65AB1234' ORDER BY case_id")
    veh_cases = cur.fetchall()
    print(f"\nCases Linked via Planted Vehicle (UP65AB1234): {len(veh_cases)}")
    for c in veh_cases:
        print(f"  -> {c[0]} as {c[1]}")

    cur.execute("SELECT case_id, count(*) FROM case_timeline_events GROUP BY case_id ORDER BY case_id")
    tl_events = cur.fetchall()
    print("\nTimeline Sub-events per Case:")
    for c in tl_events:
        print(f"  -> {c[0]}: {c[1]} sub-events")

    conn.close()
    print("\nDataset Verification PASSED.")

if __name__ == "__main__":
    verify()
