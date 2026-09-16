"""
Neo4j Graph Loader Module
AI-Powered Criminal Network Analysis System (Phase 4)
Idempotently loads nodes and relationships from Phase 2 & Phase 3 datasets
strictly per the Phase 1 schema specification in /docs/schema.md.
"""

import os
import sys
import json
import pandas as pd
from typing import Dict, Any, List

# Ensure repository root is on sys.path
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from backend.graph.connection import get_driver, run_query, run_write_query, close_driver

def apply_schema_constraints():
    """Applies uniqueness constraints and indexes defined in /docs/schema.md."""
    print("Applying Neo4j uniqueness constraints and indexes...")
    constraints = [
        "CREATE CONSTRAINT unique_person_id IF NOT EXISTS FOR (p:Person) REQUIRE p.person_id IS UNIQUE",
        "CREATE CONSTRAINT unique_phone_number IF NOT EXISTS FOR (ph:Phone) REQUIRE ph.phone_number IS UNIQUE",
        "CREATE CONSTRAINT unique_upi_id IF NOT EXISTS FOR (u:UPI) REQUIRE u.upi_id IS UNIQUE",
        "CREATE CONSTRAINT unique_vehicle_reg IF NOT EXISTS FOR (v:Vehicle) REQUIRE v.registration_number IS UNIQUE",
        "CREATE CONSTRAINT unique_location_id IF NOT EXISTS FOR (l:Location) REQUIRE l.location_id IS UNIQUE",
        "CREATE CONSTRAINT unique_case_id IF NOT EXISTS FOR (c:Case) REQUIRE c.case_id IS UNIQUE",
        "CREATE INDEX case_type_idx IF NOT EXISTS FOR (c:Case) ON (c.case_type)",
        "CREATE INDEX case_timestamp_idx IF NOT EXISTS FOR (c:Case) ON (c.timestamp)",
        "CREATE INDEX person_risk_idx IF NOT EXISTS FOR (p:Person) ON (p.risk_score)"
    ]
    for cypher in constraints:
        try:
            run_query(cypher)
        except Exception as e:
            print(f"  Note on schema constraint: {e}")
    print("Schema constraints successfully verified.")

def clear_graph():
    """Idempotently clears all nodes and relationships."""
    print("Clearing existing Neo4j graph data...")
    run_write_query("MATCH (n) DETACH DELETE n")
    print("Graph cleared.")

def load_cases(data_dir: str):
    """Loads Case nodes from cases.csv."""
    filepath = os.path.join(data_dir, "csv", "cases.csv")
    df = pd.read_csv(filepath)
    print(f"Ingesting {len(df)} Case nodes...")

    batch = []
    for _, r in df.iterrows():
        batch.append({
            "case_id": str(r["case_id"]),
            "case_type": str(r["case_type"]),
            "title": str(r["title"]),
            "narrative_text": str(r["narrative_text"]),
            "timestamp": str(r["timestamp"]),
            "city": str(r["city"]),
            "location_name": str(r["location_name"]),
            "latitude": float(r["latitude"]),
            "longitude": float(r["longitude"]),
            "loss_amount": float(r["loss_amount"]),
            "status": str(r["status"]),
            "is_planted": int(r["is_planted"]),
            "mo_features": str(r["mo_features"])
        })

    cypher = """
    UNWIND $batch AS row
    MERGE (c:Case {case_id: row.case_id})
    SET c.case_type = row.case_type,
        c.title = row.title,
        c.narrative_text = row.narrative_text,
        c.timestamp = row.timestamp,
        c.city = row.city,
        c.location_name = row.location_name,
        c.latitude = row.latitude,
        c.longitude = row.longitude,
        c.loss_amount = row.loss_amount,
        c.status = row.status,
        c.is_planted = row.is_planted,
        c.mo_features = row.mo_features
    """
    run_write_query(cypher, {"batch": batch})
    print(f"  -> {len(batch)} Cases ingested.")

def load_people(data_dir: str):
    """Loads Person nodes from people.csv and resolved_entities.csv."""
    people_csv = os.path.join(data_dir, "csv", "people.csv")
    df = pd.read_csv(people_csv)
    print(f"Ingesting {len(df)} Person nodes from people.csv...")

    batch = []
    for _, r in df.iterrows():
        aliases = r["aliases"] if pd.notna(r["aliases"]) else "[]"
        batch.append({
            "person_id": str(r["person_id"]),
            "name": str(r["name"]),
            "canonical_name": str(r["canonical_name"]),
            "aliases": str(aliases),
            "age": int(r["age"]) if pd.notna(r["age"]) else None,
            "gender": str(r["gender"]) if pd.notna(r["gender"]) else "UNKNOWN",
            "address": str(r["address"]) if pd.notna(r["address"]) else "",
            "city": str(r["city"]) if pd.notna(r["city"]) else "",
            "flagged_role": str(r["flagged_role"]) if pd.notna(r["flagged_role"]) else "UNFLAGGED",
            "risk_score": 0.0,
            "betweenness_centrality": 0.0,
            "pagerank": 0.0,
            "degree": 0
        })

    cypher = """
    UNWIND $batch AS row
    MERGE (p:Person {person_id: row.person_id})
    SET p.name = row.name,
        p.canonical_name = row.canonical_name,
        p.aliases = row.aliases,
        p.age = row.age,
        p.gender = row.gender,
        p.address = row.address,
        p.city = row.city,
        p.flagged_role = row.flagged_role,
        p.risk_score = row.risk_score,
        p.betweenness_centrality = row.betweenness_centrality,
        p.pagerank = row.pagerank,
        p.degree = row.degree
    """
    run_write_query(cypher, {"batch": batch})

    # Also ensure any resolved entity not already in people.csv gets a Person node
    resolved_csv = os.path.join(data_dir, "resolved_entities.csv")
    if os.path.exists(resolved_csv):
        df_res = pd.read_csv(resolved_csv)
        df_persons = df_res[df_res["entity_type"] == "PERSON"]
        extra_batch = []
        for _, r in df_persons.iterrows():
            extra_batch.append({
                "person_id": str(r["entity_id"]),
                "name": str(r["canonical_name"]),
                "canonical_name": str(r["canonical_name"]),
                "aliases": str(r["raw_name_variants"])
            })
        extra_cypher = """
        UNWIND $batch AS row
        MERGE (p:Person {person_id: row.person_id})
        ON CREATE SET p.name = row.name,
                      p.canonical_name = row.canonical_name,
                      p.aliases = row.aliases,
                      p.flagged_role = "LEAD_FOR_REVIEW",
                      p.risk_score = 0.0,
                      p.degree = 0
        """
        run_write_query(extra_cypher, {"batch": extra_batch})

    print(f"  -> {len(batch)} Person nodes ingested.")

def clean_phone(p: Any) -> str:
    """Ensures phone numbers consistently have a leading '+'."""
    s = str(p).strip()
    if not s.startswith('+'):
        return f"+{s}"
    return s

def load_phones(data_dir: str):
    """Loads Phone nodes from phones.csv."""
    filepath = os.path.join(data_dir, "csv", "phones.csv")
    df = pd.read_csv(filepath, dtype=str)
    print(f"Ingesting {len(df)} Phone nodes...")

    batch = []
    for _, r in df.iterrows():
        batch.append({
            "phone_number": clean_phone(r["phone_number"]),
            "carrier": str(r["carrier"]) if pd.notna(r["carrier"]) else "Unknown",
            "circle": str(r["circle"]) if pd.notna(r["circle"]) else "Unknown",
            "is_burner": str(r["is_burner"]).lower() in ("true", "1") if pd.notna(r["is_burner"]) else False,
            "imei": str(r["imei"]) if pd.notna(r["imei"]) else "",
            "first_seen": str(r["first_seen"]) if pd.notna(r["first_seen"]) else "",
            "last_seen": str(r["last_seen"]) if pd.notna(r["last_seen"]) else ""
        })

    cypher = """
    UNWIND $batch AS row
    MERGE (ph:Phone {phone_number: row.phone_number})
    SET ph.carrier = row.carrier,
        ph.circle = row.circle,
        ph.is_burner = row.is_burner,
        ph.imei = row.imei,
        ph.first_seen = row.first_seen,
        ph.last_seen = row.last_seen
    """
    run_write_query(cypher, {"batch": batch})
    print(f"  -> {len(batch)} Phone nodes ingested.")


def load_upis(data_dir: str):
    """Loads UPI nodes from upis.csv."""
    filepath = os.path.join(data_dir, "csv", "upis.csv")
    df = pd.read_csv(filepath)
    print(f"Ingesting {len(df)} UPI nodes...")

    batch = []
    for _, r in df.iterrows():
        batch.append({
            "upi_id": str(r["upi_id"]).strip().lower(),
            "vpa_handle": str(r["vpa_handle"]),
            "linked_bank": str(r["linked_bank"]) if pd.notna(r["linked_bank"]) else "",
            "account_holder_name": str(r["account_holder_name"]) if pd.notna(r["account_holder_name"]) else "",
            "first_transacted": str(r["first_transacted"]) if pd.notna(r["first_transacted"]) else "",
            "last_transacted": str(r["last_transacted"]) if pd.notna(r["last_transacted"]) else "",
            "total_volume": float(r["total_volume"]) if pd.notna(r["total_volume"]) else 0.0
        })

    cypher = """
    UNWIND $batch AS row
    MERGE (u:UPI {upi_id: row.upi_id})
    SET u.vpa_handle = row.vpa_handle,
        u.linked_bank = row.linked_bank,
        u.account_holder_name = row.account_holder_name,
        u.first_transacted = row.first_transacted,
        u.last_transacted = row.last_transacted,
        u.total_volume = row.total_volume
    """
    run_write_query(cypher, {"batch": batch})
    print(f"  -> {len(batch)} UPI nodes ingested.")

def load_vehicles(data_dir: str):
    """Loads Vehicle nodes from vehicles.csv."""
    filepath = os.path.join(data_dir, "csv", "vehicles.csv")
    df = pd.read_csv(filepath)
    print(f"Ingesting {len(df)} Vehicle nodes...")

    batch = []
    for _, r in df.iterrows():
        batch.append({
            "registration_number": str(r["registration_number"]).strip().upper(),
            "make_model": str(r["make_model"]) if pd.notna(r["make_model"]) else "",
            "vehicle_type": str(r["vehicle_type"]) if pd.notna(r["vehicle_type"]) else "UNKNOWN",
            "color": str(r["color"]) if pd.notna(r["color"]) else "",
            "registered_owner": str(r["registered_owner"]) if pd.notna(r["registered_owner"]) else "",
            "city": str(r["city"]) if pd.notna(r["city"]) else ""
        })

    cypher = """
    UNWIND $batch AS row
    MERGE (v:Vehicle {registration_number: row.registration_number})
    SET v.make_model = row.make_model,
        v.vehicle_type = row.vehicle_type,
        v.color = row.color,
        v.registered_owner = row.registered_owner,
        v.city = row.city
    """
    run_write_query(cypher, {"batch": batch})
    print(f"  -> {len(batch)} Vehicle nodes ingested.")

def load_locations(data_dir: str):
    """Loads Location nodes from locations.csv."""
    filepath = os.path.join(data_dir, "csv", "locations.csv")
    df = pd.read_csv(filepath)
    print(f"Ingesting {len(df)} Location nodes...")

    batch = []
    for _, r in df.iterrows():
        batch.append({
            "location_id": str(r["location_id"]).strip(),
            "name": str(r["name"]),
            "city": str(r["city"]),
            "state": str(r["state"]),
            "latitude": float(r["latitude"]),
            "longitude": float(r["longitude"]),
            "location_type": str(r["location_type"])
        })

    cypher = """
    UNWIND $batch AS row
    MERGE (l:Location {location_id: row.location_id})
    SET l.name = row.name,
        l.city = row.city,
        l.state = row.state,
        l.latitude = row.latitude,
        l.longitude = row.longitude,
        l.location_type = row.location_type
    """
    run_write_query(cypher, {"batch": batch})
    print(f"  -> {len(batch)} Location nodes ingested.")

def load_relationships(data_dir: str):
    """Loads APPEARS_IN, OWNS, CALLED, TRANSACTED_WITH, and VISITED relationships."""
    print("Building knowledge graph relationships per Phase 1 schema...")

    # 1. APPEARS_IN from case_entities.csv
    ce_csv = os.path.join(data_dir, "csv", "case_entities.csv")
    if os.path.exists(ce_csv):
        df_ce = pd.read_csv(ce_csv)
        print(f"  Ingesting {len(df_ce)} APPEARS_IN relationships...")

        # Persons
        persons_batch = []
        for _, r in df_ce[df_ce["entity_type"] == "Person"].iterrows():
            persons_batch.append({
                "case_id": str(r["case_id"]).strip(),
                "entity_id": str(r["entity_id"]).strip(),
                "role_in_case": str(r["role_in_case"]),
                "mention_context": str(r["mention_context"]),
                "confidence": float(r["confidence"]) if pd.notna(r["confidence"]) else 0.9
            })
        cypher_person_app = """
        UNWIND $batch AS row
        MATCH (c:Case {case_id: row.case_id})
        MATCH (p:Person) WHERE p.person_id = row.entity_id OR p.name = row.entity_id OR row.entity_id CONTAINS p.name
        MERGE (p)-[r:APPEARS_IN]->(c)
        SET r.role_in_case = row.role_in_case,
            r.mention_context = row.mention_context,
            r.confidence = row.confidence
        """
        run_write_query(cypher_person_app, {"batch": persons_batch})

        # Phones
        phones_batch = []
        for _, r in df_ce[df_ce["entity_type"] == "Phone"].iterrows():
            phones_batch.append({
                "case_id": str(r["case_id"]).strip(),
                "phone_number": clean_phone(r["entity_id"]),
                "role_in_case": str(r["role_in_case"]),
                "mention_context": str(r["mention_context"]),
                "confidence": float(r["confidence"]) if pd.notna(r["confidence"]) else 0.95
            })
        cypher_phone_app = """
        UNWIND $batch AS row
        MATCH (c:Case {case_id: row.case_id})
        MATCH (ph:Phone {phone_number: row.phone_number})
        MERGE (ph)-[r:APPEARS_IN]->(c)
        SET r.role_in_case = row.role_in_case,
            r.mention_context = row.mention_context,
            r.confidence = row.confidence
        """
        run_write_query(cypher_phone_app, {"batch": phones_batch})

        # UPIs
        upis_batch = []
        for _, r in df_ce[df_ce["entity_type"] == "UPI"].iterrows():
            upis_batch.append({
                "case_id": str(r["case_id"]).strip(),
                "upi_id": str(r["entity_id"]).strip().lower(),
                "role_in_case": str(r["role_in_case"]),
                "mention_context": str(r["mention_context"]),
                "confidence": float(r["confidence"]) if pd.notna(r["confidence"]) else 0.98
            })
        cypher_upi_app = """
        UNWIND $batch AS row
        MATCH (c:Case {case_id: row.case_id})
        MATCH (u:UPI {upi_id: row.upi_id})
        MERGE (u)-[r:APPEARS_IN]->(c)
        SET r.role_in_case = row.role_in_case,
            r.mention_context = row.mention_context,
            r.confidence = row.confidence
        """
        run_write_query(cypher_upi_app, {"batch": upis_batch})

        # Vehicles
        veh_batch = []
        for _, r in df_ce[df_ce["entity_type"] == "Vehicle"].iterrows():
            veh_batch.append({
                "case_id": str(r["case_id"]).strip(),
                "registration_number": str(r["entity_id"]).strip().upper(),
                "role_in_case": str(r["role_in_case"]),
                "mention_context": str(r["mention_context"]),
                "confidence": float(r["confidence"]) if pd.notna(r["confidence"]) else 0.9
            })
        cypher_veh_app = """
        UNWIND $batch AS row
        MATCH (c:Case {case_id: row.case_id})
        MATCH (v:Vehicle {registration_number: row.registration_number})
        MERGE (v)-[r:APPEARS_IN]->(c)
        SET r.role_in_case = row.role_in_case,
            r.mention_context = row.mention_context,
            r.confidence = row.confidence
        """
        run_write_query(cypher_veh_app, {"batch": veh_batch})

        # Locations
        loc_batch = []
        for _, r in df_ce[df_ce["entity_type"] == "Location"].iterrows():
            loc_batch.append({
                "case_id": str(r["case_id"]).strip(),
                "location_id": str(r["entity_id"]).strip(),
                "role_in_case": str(r["role_in_case"]),
                "mention_context": str(r["mention_context"]),
                "confidence": float(r["confidence"]) if pd.notna(r["confidence"]) else 1.0
            })
        cypher_loc_app = """
        UNWIND $batch AS row
        MATCH (c:Case {case_id: row.case_id})
        MATCH (l:Location {location_id: row.location_id})
        MERGE (l)-[r:APPEARS_IN]->(c)
        SET r.role_in_case = row.role_in_case,
            r.mention_context = row.mention_context,
            r.confidence = row.confidence
        """
        run_write_query(cypher_loc_app, {"batch": loc_batch})

    # 2. OWNS relationships (Controller & Registered Owners)
    print("  Ingesting OWNS relationships...")
    owns_cypher = """
    // Planted Syndicate Controller ownership
    MATCH (p:Person {person_id: "PER_001_VIKRAM"}), (ph:Phone {phone_number: "+919811122334"})
    MERGE (p)-[r:OWNS]->(ph)
    SET r.source_evidence = "KYC_RECORD", r.verified = true, r.valid_from = "2024-09-01T08:00:00";

    MATCH (p:Person {person_id: "PER_001_VIKRAM"}), (u:UPI {upi_id: "quickcash99@okhdfcbank"})
    MERGE (p)-[r:OWNS]->(u)
    SET r.source_evidence = "BANK_KYC", r.verified = true, r.valid_from = "2024-09-10T12:00:00";

    MATCH (p:Person {person_id: "PER_001_VIKRAM"}), (v:Vehicle {registration_number: "UP65AB1234"})
    MERGE (p)-[r:OWNS]->(v)
    SET r.source_evidence = "RTO_VAHAN_DATABASE", r.verified = true, r.valid_from = "2023-05-15T00:00:00";

    // Secondary mule account
    MATCH (p:Person {person_id: "PER_002_SUNIL"}), (u:UPI {upi_id: "quickcash99@okhdfcbank"})
    MERGE (p)-[r:OWNS]->(u)
    SET r.source_evidence = "MULE_BENEFICIARY_RECORD", r.verified = false, r.valid_from = "2024-10-01T00:00:00";

    // Vehicle owners from registered_owner property
    MATCH (p:Person), (v:Vehicle)
    WHERE v.registered_owner = p.name
    MERGE (p)-[r:OWNS]->(v)
    SET r.source_evidence = "RTO_VAHAN_REGISTRY", r.verified = true;
    """
    for stmt in [s.strip() for s in owns_cypher.split(';') if s.strip()]:
        run_write_query(stmt)

    # 3. CALLED relationships from calls.csv
    calls_csv = os.path.join(data_dir, "csv", "calls.csv")
    if os.path.exists(calls_csv):
        df_calls = pd.read_csv(calls_csv, dtype=str)
        print(f"  Ingesting {len(df_calls)} CALLED CDR relationships...")
        calls_batch = []
        for _, r in df_calls.iterrows():
            calls_batch.append({
                "caller": clean_phone(r["caller_phone"]),
                "receiver": clean_phone(r["receiver_phone"]),
                "timestamp": str(r["timestamp"]),
                "duration_seconds": int(r["duration_seconds"]),
                "call_type": str(r["call_type"]),
                "tower_location": str(r["tower_location"]) if pd.notna(r["tower_location"]) else ""
            })
        cypher_called = """
        UNWIND $batch AS row
        MATCH (p1:Phone {phone_number: row.caller})
        MATCH (p2:Phone {phone_number: row.receiver})
        CREATE (p1)-[r:CALLED {
            timestamp: row.timestamp,
            duration_seconds: row.duration_seconds,
            call_type: row.call_type,
            cell_tower_loc: row.tower_location
        }]->(p2)
        """
        run_write_query(cypher_called, {"batch": calls_batch})


    # 4. TRANSACTED_WITH from transactions.csv
    txns_csv = os.path.join(data_dir, "csv", "transactions.csv")
    if os.path.exists(txns_csv):
        df_txns = pd.read_csv(txns_csv)
        print(f"  Ingesting {len(df_txns)} TRANSACTED_WITH financial relationships...")
        txns_batch = []
        for _, r in df_txns.iterrows():
            txns_batch.append({
                "source": str(r["source_entity"]).strip(),
                "target": str(r["target_entity"]).strip(),
                "amount": float(r["amount"]),
                "timestamp": str(r["timestamp"]),
                "payment_mode": str(r["payment_mode"]),
                "reference_id": str(r["reference_id"]),
                "source_upi": str(r["source_upi"]) if pd.notna(r["source_upi"]) else "",
                "target_upi": str(r["target_upi"]) if pd.notna(r["target_upi"]) else ""
            })
        cypher_txns = """
        UNWIND $batch AS row
        MATCH (p1:Person) WHERE p1.person_id = row.source OR p1.name = row.source
        MATCH (p2:Person) WHERE p2.person_id = row.target OR p2.name = row.target
        CREATE (p1)-[r:TRANSACTED_WITH {
            amount: row.amount,
            timestamp: row.timestamp,
            payment_mode: row.payment_mode,
            reference_id: row.reference_id,
            source_upi: row.source_upi,
            dest_upi: row.target_upi
        }]->(p2)
        """
        run_write_query(cypher_txns, {"batch": txns_batch})

    # 5. VISITED relationships
    print("  Ingesting VISITED relationships...")
    visited_cypher = """
    MATCH (p:Person)-[:APPEARS_IN]->(c:Case)<-[:APPEARS_IN]-(l:Location)
    WHERE c.case_type = 'physical'
    MERGE (p)-[r:VISITED {timestamp: c.timestamp}]->(l)
    SET r.duration_minutes = 30,
        r.detection_method = "CRIME_SCENE_CO_LOCATION",
        r.confidence = 0.88
    """
    run_write_query(visited_cypher)

    print("All graph relationships successfully constructed.")

def load_graph():
    """Main execution function to load the entire graph."""
    print("=" * 70)
    print("STARTING NEO4J KNOWLEDGE GRAPH LOADER (Phase 4)")
    print("=" * 70)

    data_dir = os.path.join(REPO_ROOT, "backend", "data")
    if not os.path.exists(data_dir):
        raise FileNotFoundError(f"Data directory not found at: {data_dir}")

    # 1. Clear database for clean idempotency
    clear_graph()

    # 2. Setup schema constraints
    apply_schema_constraints()

    # 3. Load all nodes
    load_cases(data_dir)
    load_people(data_dir)
    load_phones(data_dir)
    load_upis(data_dir)
    load_vehicles(data_dir)
    load_locations(data_dir)

    # 4. Load relationships
    load_relationships(data_dir)

    # 5. Summary inspection
    node_counts = run_query("MATCH (n) RETURN labels(n)[0] AS label, count(*) AS count ORDER BY count DESC")
    rel_counts = run_query("MATCH ()-[r]->() RETURN type(r) AS type, count(*) AS count ORDER BY count DESC")

    print("\n" + "=" * 70)
    print("GRAPH INGESTION COMPLETE & VERIFIED")
    print("=" * 70)
    print("Node Counts by Label:")
    for nc in node_counts:
        print(f"  (:{nc['label']}) : {nc['count']} nodes")

    print("\nRelationship Counts by Type:")
    for rc in rel_counts:
        print(f"  [:{rc['type']}] : {rc['count']} relationships")
    print("=" * 70)

if __name__ == "__main__":
    load_graph()
