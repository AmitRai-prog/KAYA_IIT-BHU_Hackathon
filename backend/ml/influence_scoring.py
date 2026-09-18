"""
Influence Scoring & Kingpin Centrality Module
AI-Powered Criminal Network Analysis System (Phase 6)
Extracts the knowledge graph into NetworkX, calculates PageRank,
Betweenness Centrality, Louvain community detection, and computes the
composite Kingpin Score with explainable structural reasons.
"""

import os
import sys
from typing import Dict, Any, List, Tuple
import networkx as nx

# Ensure repository root is on sys.path
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from backend.graph.connection import run_query

def fetch_graph_from_neo4j() -> nx.Graph:
    """
    Extracts all nodes and relationships from Neo4j into an undirected NetworkX graph.
    """
    print("Extracting graph nodes and edges from Neo4j...")
    q_nodes = """
    MATCH (n)
    RETURN elementId(n) AS elem_id, labels(n)[0] AS label,
           coalesce(n.person_id, n.phone_number, n.upi_id, n.registration_number, n.case_id, n.location_id) AS node_id,
           coalesce(n.canonical_name, n.name, n.phone_number, n.upi_id, n.registration_number, n.case_id, n.location_id) AS display_name,
           n.flagged_role AS flagged_role
    """
    nodes = run_query(q_nodes)

    q_rels = """
    MATCH (n1)-[r]->(n2)
    RETURN coalesce(n1.person_id, n1.phone_number, n1.upi_id, n1.registration_number, n1.case_id, n1.location_id) AS source,
           coalesce(n2.person_id, n2.phone_number, n2.upi_id, n2.registration_number, n2.case_id, n2.location_id) AS target,
           type(r) AS rel_type,
           coalesce(r.similarity_score, 1.0) AS weight
    """
    rels = run_query(q_rels)

    G = nx.Graph()
    for n in nodes:
        if n["node_id"]:
            G.add_node(
                n["node_id"],
                label=n["label"],
                name=n["display_name"],
                flagged_role=n.get("flagged_role") or "UNFLAGGED"
            )

    for r in rels:
        if r["source"] and r["target"]:
            G.add_edge(
                r["source"],
                r["target"],
                rel_type=r["rel_type"],
                weight=float(r["weight"])
            )

    print(f"NetworkX graph built: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges.")
    return G

def compute_influence_scores(G: nx.Graph = None) -> Dict[str, Dict[str, Any]]:
    """
    Computes PageRank, betweenness centrality, Louvain communities, and the composite
    Kingpin Score for every Person entity in the network.
    
    Formula:
      kingpin_score = 0.4 * pagerank_norm + 0.4 * betweenness_norm + 0.2 * (1 if leader else 0)
      scaled to 0-100.
    """
    if G is None:
        G = fetch_graph_from_neo4j()

    print("Computing PageRank centrality over knowledge graph...")
    pr = nx.pagerank(G, weight="weight")

    print("Computing Betweenness Centrality over knowledge graph...")
    bc = nx.betweenness_centrality(G, weight="weight")

    print("Detecting network communities via Louvain modularity algorithm...")
    communities = list(nx.community.louvain_communities(G, seed=42))
    print(f"Identified {len(communities)} network communities.")

    # Filter to Person nodes
    person_nodes = [n for n in G.nodes if G.nodes[n].get("label") == "Person"]

    # Maximum centralities among persons for min-max normalization
    max_pr = max((pr[p] for p in person_nodes), default=1.0)
    max_bc = max((bc[p] for p in person_nodes), default=1.0)
    if max_pr == 0:
        max_pr = 1.0
    if max_bc == 0:
        max_bc = 1.0

    # Map each node to its community ID and determine community leaders
    node_to_community = {}
    community_leaders = set()
    community_sizes = {}

    for c_id, comm in enumerate(communities):
        community_sizes[c_id] = len(comm)
        comm_persons = [n for n in comm if G.nodes[n].get("label") == "Person"]
        for node in comm:
            node_to_community[node] = c_id

        if comm_persons and len(comm) > 1:
            # Community leader is the person with the highest graph degree in this multi-node community
            leader = max(comm_persons, key=lambda n: G.degree(n))
            if G.degree(leader) > 0:
                community_leaders.add(leader)

    results: Dict[str, Dict[str, Any]] = {}

    for p in person_nodes:
        degree = G.degree(p)
        p_pr = pr.get(p, 0.0)
        p_bc = bc.get(p, 0.0)
        c_id = node_to_community.get(p, -1)
        c_size = community_sizes.get(c_id, 0)
        is_leader = p in community_leaders

        if degree == 0:
            pr_norm = 0.0
            bc_norm = 0.0
            leader_factor = 0.0
            kingpin_score = 0.0
        else:
            pr_norm = min(1.0, p_pr / max_pr)
            bc_norm = min(1.0, p_bc / max_bc) if max_bc > 0 else 0.0
            leader_factor = 1.0 if is_leader else 0.0
            # Kingpin score weighted sum (0-100)
            kingpin_score = round(
                (0.40 * pr_norm + 0.40 * bc_norm + 0.20 * leader_factor) * 100.0,
                2
            )

        # Generate human-readable structural reason bullets from underlying numbers
        reasons: List[str] = []
        if is_leader:
            reasons.append(f"Identified as community leader in network cluster #{c_id} ({c_size} member nodes)")
        if degree > 0:
            reasons.append(f"Connected to {degree} direct network entities (accounts, phones, vehicles, cases)")
        if pr_norm >= 0.50:
            reasons.append(f"High network flow influence (PageRank: {p_pr:.5f}, {pr_norm*100:.1f}% of network max)")
        elif pr_norm >= 0.20:
            reasons.append(f"Moderate network flow influence (PageRank: {p_pr:.5f}, {pr_norm*100:.1f}% of network max)")
        if bc_norm >= 0.50:
            reasons.append(f"Critical structural bridge/broker across disparate crime clusters (Betweenness: {p_bc:.5f})")
        elif bc_norm >= 0.15:
            reasons.append(f"Notable intermediary bridging network components (Betweenness: {p_bc:.5f})")

        if not reasons:
            reasons.append("Isolated entity with no recorded connections in the knowledge graph")

        display_name = G.nodes[p].get("name", p)
        results[p] = {
            "person_id": p,
            "display_name": display_name,
            "kingpin_score": kingpin_score,
            "pagerank_raw": round(p_pr, 6),
            "pagerank_norm": round(pr_norm, 4),
            "betweenness_raw": round(p_bc, 6),
            "betweenness_norm": round(bc_norm, 4),
            "degree": degree,
            "is_community_leader": bool(is_leader),
            "community_id": c_id,
            "community_size": c_size,
            "reasons": reasons
        }

    return results

def main():
    print("=" * 70)
    print("STARTING INFLUENCE & KINGPIN SCORING (Phase 6)")
    print("=" * 70)

    scores = compute_influence_scores()
    sorted_entities = sorted(scores.values(), key=lambda x: x["kingpin_score"], reverse=True)

    print("\nTop 10 High-Influence Entities (Kingpin Score):")
    print("-" * 70)
    for rank, item in enumerate(sorted_entities[:10], 1):
        leader_badge = "[LEADER]" if item["is_community_leader"] else "        "
        print(f"#{rank:<2} {item['person_id']:<15} {leader_badge} Score: {item['kingpin_score']:>5.2f} | "
              f"Degree: {item['degree']:>2} | PR_norm: {item['pagerank_norm']:>5.3f} | BC_norm: {item['betweenness_norm']:>5.3f} | {item['display_name']}")
        for r in item["reasons"][:2]:
            print(f"     -> {r}")

    # Verify Vikram Sharma
    if "PER_001_VIKRAM" in scores:
        v = scores["PER_001_VIKRAM"]
        print("\nPlanted Mastermind Verification (Vikram Sharma):")
        print(f"  Kingpin Score: {v['kingpin_score']}")
        print(f"  Is Community Leader: {v['is_community_leader']}")
        print(f"  Degree: {v['degree']}")
        print("  Reasons:")
        for r in v["reasons"]:
            print(f"   * {r}")

if __name__ == "__main__":
    main()
