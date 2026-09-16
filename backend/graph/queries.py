"""
Reusable Cypher Query Wrappers
AI-Powered Criminal Network Analysis System (Phase 4)
Provides clean Python objects (not raw Neo4j records) for graph traversal,
shortest path discovery, neighbor queries, and case entity retrieval.
"""

import os
import sys
from typing import Any, Dict, List, Optional

# Ensure repository root is on sys.path
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from backend.graph.connection import run_query

def _find_node_filter_clause(param_name: str = "id") -> str:
    """Helper that returns Cypher WHERE conditions to match any entity identifier."""
    return (
        f"(n.person_id = ${param_name} OR "
        f"n.name = ${param_name} OR "
        f"n.canonical_name = ${param_name} OR "
        f"n.phone_number = ${param_name} OR "
        f"n.upi_id = ${param_name} OR "
        f"n.registration_number = ${param_name} OR "
        f"n.case_id = ${param_name} OR "
        f"n.location_id = ${param_name})"
    )

def get_neighbors(entity_id: str, limit: int = 50) -> Dict[str, Any]:
    """
    Returns 1-hop connected neighbors for any given entity identifier.
    Returns clean Python dictionary with central node and neighbor list.
    """
    # 1. Fetch central node
    find_cypher = f"MATCH (n) WHERE {_find_node_filter_clause('id')} RETURN n, labels(n) AS labels LIMIT 1"
    central_res = run_query(find_cypher, {"id": entity_id})

    if not central_res:
        return {
            "entity_id": entity_id,
            "central_node": None,
            "neighbors": [],
            "total_neighbors": 0
        }

    c_node = central_res[0]["n"]["properties"]
    c_labels = central_res[0]["labels"]

    # 2. Fetch neighbors and relationships
    neighbors_cypher = f"""
    MATCH (n) WHERE {_find_node_filter_clause('id')}
    MATCH (n)-[r]-(m)
    RETURN m, labels(m) AS m_labels,
           type(r) AS rel_type,
           properties(r) AS rel_props,
           CASE WHEN startNode(r) = n THEN 'OUTGOING' ELSE 'INCOMING' END AS direction
    LIMIT $limit
    """
    results = run_query(neighbors_cypher, {"id": entity_id, "limit": limit})

    neighbors = []
    for row in results:
        m_props = row["m"]["properties"]
        m_labels = row["m_labels"]
        # Canonical display name
        display_name = (
            m_props.get("name") or
            m_props.get("case_id") or
            m_props.get("phone_number") or
            m_props.get("upi_id") or
            m_props.get("registration_number") or
            m_props.get("location_id") or
            "Unknown"
        )
        neighbors.append({
            "display_name": display_name,
            "labels": m_labels,
            "properties": m_props,
            "relationship": {
                "type": row["rel_type"],
                "direction": row["direction"],
                "properties": row["rel_props"]
            }
        })

    return {
        "entity_id": entity_id,
        "central_node": {
            "labels": c_labels,
            "properties": c_node
        },
        "neighbors": neighbors,
        "total_neighbors": len(neighbors)
    }

def get_case_entities(case_id: str) -> List[Dict[str, Any]]:
    """
    Returns all entities connected to a specific case along with their roles and contexts.
    """
    cypher = """
    MATCH (c:Case {case_id: $case_id})<-[r:APPEARS_IN]-(e)
    RETURN e, labels(e) AS labels, r.role_in_case AS role, r.mention_context AS context, r.confidence AS confidence
    ORDER BY r.confidence DESC
    """
    results = run_query(cypher, {"case_id": case_id})

    entities = []
    for row in results:
        e_props = row["e"]["properties"]
        e_labels = row["labels"]
        primary_label = e_labels[0] if e_labels else "Unknown"

        identifier = (
            e_props.get("person_id") or
            e_props.get("phone_number") or
            e_props.get("upi_id") or
            e_props.get("registration_number") or
            e_props.get("location_id") or
            e_props.get("name")
        )

        entities.append({
            "case_id": case_id,
            "entity_id": identifier,
            "entity_type": primary_label,
            "role_in_case": row["role"],
            "mention_context": row["context"],
            "confidence": row["confidence"],
            "properties": e_props
        })

    return entities

def shortest_path(id_a: str, id_b: str, max_depth: int = 6) -> Dict[str, Any]:
    """
    Finds the shortest path between any two nodes in the graph up to max_depth hops.
    Returns ordered lists of nodes and connecting relationships.
    """
    cond_a = _find_node_filter_clause("id_a").replace("n.", "a.")
    cond_b = _find_node_filter_clause("id_b").replace("n.", "b.")

    cypher = f"""
    MATCH (a) WHERE {cond_a}
    MATCH (b) WHERE {cond_b}
    MATCH p = shortestPath((a)-[*..{max_depth}]-(b))
    RETURN p
    LIMIT 1
    """
    results = run_query(cypher, {"id_a": id_a, "id_b": id_b})

    if not results or not results[0].get("p"):
        return {
            "found": False,
            "from_id": id_a,
            "to_id": id_b,
            "length": 0,
            "nodes": [],
            "relationships": []
        }

    raw_path = results[0]["p"]
    nodes = []
    for n in raw_path["nodes"]:
        props = n["properties"]
        display_name = (
            props.get("name") or
            props.get("case_id") or
            props.get("phone_number") or
            props.get("upi_id") or
            props.get("registration_number") or
            props.get("location_id")
        )
        nodes.append({
            "display_name": display_name,
            "labels": n["labels"],
            "properties": props
        })

    relationships = []
    for r in raw_path["relationships"]:
        relationships.append({
            "type": r["type"],
            "properties": r["properties"]
        })

    return {
        "found": True,
        "from_id": id_a,
        "to_id": id_b,
        "length": len(relationships),
        "nodes": nodes,
        "relationships": relationships
    }

def get_entity_degree(entity_id: str) -> Dict[str, Any]:
    """
    Computes degree metrics for an entity: in-degree, out-degree, and total degree.
    """
    cypher = f"""
    MATCH (n) WHERE {_find_node_filter_clause('id')}
    RETURN labels(n) AS labels,
           properties(n) AS properties,
           count {{ (n)-->() }} AS out_degree,
           count {{ (n)<--() }} AS in_degree,
           count {{ (n)--() }} AS total_degree
    LIMIT 1
    """
    res = run_query(cypher, {"id": entity_id})
    if not res:
        return {
            "entity_id": entity_id,
            "found": False,
            "total_degree": 0,
            "in_degree": 0,
            "out_degree": 0
        }

    row = res[0]
    return {
        "entity_id": entity_id,
        "found": True,
        "labels": row["labels"],
        "total_degree": row["total_degree"],
        "in_degree": row["in_degree"],
        "out_degree": row["out_degree"]
    }

def get_subgraph(entity_ids: List[str], max_hops: int = 1) -> Dict[str, Any]:
    """
    Extracts a subgraph around a list of entity identifiers for visual graph rendering.
    """
    cypher = f"""
    MATCH (n) WHERE n.person_id IN $ids OR n.case_id IN $ids OR n.phone_number IN $ids OR n.upi_id IN $ids OR n.registration_number IN $ids
    MATCH (n)-[r]-(m)
    RETURN DISTINCT n, r, m, labels(n) AS n_labels, labels(m) AS m_labels, type(r) AS rel_type
    LIMIT 200
    """
    results = run_query(cypher, {"ids": entity_ids})

    nodes_map = {}
    edges_list = []

    for row in results:
        # Process n
        n_id = (
            row["n"]["properties"].get("person_id") or
            row["n"]["properties"].get("case_id") or
            row["n"]["properties"].get("phone_number") or
            row["n"]["properties"].get("upi_id") or
            row["n"]["properties"].get("registration_number")
        )
        if n_id and n_id not in nodes_map:
            nodes_map[n_id] = {
                "id": n_id,
                "label": row["n_labels"][0],
                "properties": row["n"]["properties"]
            }

        # Process m
        m_id = (
            row["m"]["properties"].get("person_id") or
            row["m"]["properties"].get("case_id") or
            row["m"]["properties"].get("phone_number") or
            row["m"]["properties"].get("upi_id") or
            row["m"]["properties"].get("registration_number")
        )
        if m_id and m_id not in nodes_map:
            nodes_map[m_id] = {
                "id": m_id,
                "label": row["m_labels"][0],
                "properties": row["m"]["properties"]
            }

        if n_id and m_id:
            edges_list.append({
                "source": n_id,
                "target": m_id,
                "type": row["rel_type"],
                "properties": row["r"]["properties"]
            })

    return {
        "nodes": list(nodes_map.values()),
        "edges": edges_list
    }
