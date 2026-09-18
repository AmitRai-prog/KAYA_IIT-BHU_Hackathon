"""
Two-Level Modus Operandi (MO) Linkage and Pattern Analysis Module
AI-Powered Criminal Network Analysis System

Architecture:
LEVEL 1 — Cluster within each domain separately (never cyber + physical together):
  - Cyber domain: Primary signal is shared UPI ID / phone numbers; secondary is matching scam template.
  - Physical domain: Primary signals are entry method, weapon, geo-proximity (same city/vicinity), and time-of-day.
  - Connected-components on shared-identifier and pattern graphs. Free-text narrative similarity is capped at <= 15% weight.
  - Cluster size capped at <= 8 cases (split via hierarchical clustering).
  - Explicit confidence scoring and case membership reasoning ("direct evidence: shared X" vs "pattern-only, confidence Y%").
  - Clusters below 60% confidence are labeled as weak patterns needing manual review.

LEVEL 2 — Bridge cyber and physical clusters ONLY via hard, named evidence:
  - Connects cases across domains if and only if they share hard identifiers (Phone, UPI, Vehicle, Person).
  - Emits [:CROSS_DOMAIN_LINK] edges (never [:SIMILAR_MO] across domains).
  - Confidence scaled by independent shared identifier count: min(0.95, round(0.75 + 0.10 * len(shared_identifiers), 4)).
"""

import os
import sys
import json
from datetime import datetime
from typing import List, Dict, Any, Tuple, Set, Optional
import numpy as np
import pandas as pd
import networkx as nx
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.cluster import AgglomerativeClustering

# Ensure repository root is on sys.path
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from backend.graph.connection import run_query, run_write_query

DATA_DIR = os.path.join(REPO_ROOT, "backend", "data")
CSV_DIR = os.path.join(DATA_DIR, "csv")
MO_CLUSTERS_JSON = os.path.join(DATA_DIR, "mo_clusters.json")

PLANTED_CASE_IDS = [
    "FIR-2024-VNS-0012",
    "CYBER-2024-GGM-0451",
    "CYBER-2024-VNS-0198",
    "FIR-2024-LKO-0310",
    "FIR-2024-VNS-0087"
]

PLANTED_CYBER_CASES = ["CYBER-2024-GGM-0451", "CYBER-2024-VNS-0198"]
PLANTED_PHYSICAL_CASES = ["FIR-2024-VNS-0012", "FIR-2024-LKO-0310", "FIR-2024-VNS-0087"]

def load_data() -> Tuple[pd.DataFrame, Dict[str, Set[str]], Dict[str, Dict[str, str]]]:
    """
    Loads cases and case entities from CSV.
    Returns:
      - cases DataFrame
      - case_to_hard_entities: dict of case_id -> set of entity_ids (Phone, UPI, Vehicle, Person)
      - entity_metadata: dict of entity_id -> {entity_type, role}
    """
    cases_csv = os.path.join(CSV_DIR, "cases.csv")
    entities_csv = os.path.join(CSV_DIR, "case_entities.csv")
    
    if not os.path.exists(cases_csv):
        raise FileNotFoundError(f"Cases CSV not found at: {cases_csv}")
    if not os.path.exists(entities_csv):
        raise FileNotFoundError(f"Case Entities CSV not found at: {entities_csv}")
        
    df_cases = pd.read_csv(cases_csv)
    df_entities = pd.read_csv(entities_csv)
    
    # Filter hard entities (exclude generic Locations)
    hard_entities = df_entities[df_entities["entity_type"].isin(["Phone", "UPI", "Vehicle", "Person"])]
    
    case_to_hard_entities: Dict[str, Set[str]] = {}
    entity_metadata: Dict[str, Dict[str, str]] = {}
    
    for _, row in hard_entities.iterrows():
        cid = str(row["case_id"]).strip()
        eid = str(row["entity_id"]).strip()
        etype = str(row["entity_type"]).strip()
        
        if cid not in case_to_hard_entities:
            case_to_hard_entities[cid] = set()
        case_to_hard_entities[cid].add(eid)
        
        if eid not in entity_metadata:
            entity_metadata[eid] = {
                "entity_type": etype,
                "role": str(row.get("role_in_case", ""))
            }
            
    return df_cases, case_to_hard_entities, entity_metadata

def compute_narrative_embeddings(df_cases: pd.DataFrame) -> Tuple[np.ndarray, Dict[str, int]]:
    """Computes dense narrative embeddings and cosine similarity matrix."""
    print("Loading SentenceTransformer model 'all-MiniLM-L6-v2'...")
    model = SentenceTransformer("all-MiniLM-L6-v2")
    narratives = df_cases["narrative_text"].astype(str).tolist()
    embeddings = model.encode(narratives, convert_to_numpy=True, show_progress_bar=False)
    
    norm = np.linalg.norm(embeddings, axis=1, keepdims=True)
    norm[norm == 0] = 1.0
    normalized_embeddings = embeddings / norm
    
    case_id_to_idx = {cid: idx for idx, cid in enumerate(df_cases["case_id"])}
    return normalized_embeddings, case_id_to_idx

# =====================================================================
# LEVEL 1: Intra-Domain Clustering
# =====================================================================

def compute_cyber_pairwise_edge(
    c1: pd.Series,
    c2: pd.Series,
    case_to_entities: Dict[str, Set[str]],
    text_sim: float
) -> Optional[Dict[str, Any]]:
    """
    Computes Level 1 Cyber edge:
    1. Primary: Shared hard identifier (Phone, UPI, Person) -> Direct evidence link (0.95).
    2. Secondary: Matching template_hash -> Pattern link (0.65 - 0.85). Text sim contributes max 15%.
    3. Different template_hash and no shared identifiers -> None (0.0).
    """
    e1 = case_to_entities.get(c1["case_id"], set())
    e2 = case_to_entities.get(c2["case_id"], set())
    shared_ents = sorted(list(e1.intersection(e2)))
    
    mo1 = json.loads(c1["mo_features"]) if pd.notna(c1["mo_features"]) else {}
    mo2 = json.loads(c2["mo_features"]) if pd.notna(c2["mo_features"]) else {}
    t1 = mo1.get("template_hash")
    t2 = mo2.get("template_hash")
    
    if shared_ents:
        return {
            "similarity_score": 0.95,
            "evidence_type": "DIRECT_EVIDENCE",
            "is_direct": True,
            "shared_artifacts": shared_ents,
            "matching_dimensions": ["shared_cyber_identifier"],
            "reason": f"direct evidence: shared {', '.join(shared_ents)}"
        }
        
    # Hard gate: without hard evidence, cases with different scam templates NEVER cluster
    if not (t1 and t2 and t1 == t2):
        return None
        
    same_vector = (mo1.get("attack_vector") == mo2.get("attack_vector"))
    same_channel = (mo1.get("communication_channel") == mo2.get("communication_channel"))
    
    # Text similarity weight is capped at 15%
    pattern_score = 0.55 + (0.15 if same_vector else 0.0) + (0.15 if same_channel else 0.0) + (0.15 * min(1.0, max(0.0, text_sim)))
    score_rounded = round(pattern_score, 4)
    
    if score_rounded < 0.65:
        return None
        
    return {
        "similarity_score": score_rounded,
        "evidence_type": "PATTERN_MATCH",
        "is_direct": False,
        "shared_artifacts": [],
        "matching_dimensions": [f"scam_template:{t1}"],
        "reason": f"pattern-only, confidence {int(score_rounded * 100)}%: matching scam template {t1}"
    }

def compute_physical_pairwise_edge(
    c1: pd.Series,
    c2: pd.Series,
    case_to_entities: Dict[str, Set[str]],
    text_sim: float
) -> Optional[Dict[str, Any]]:
    """
    Computes Level 1 Physical edge:
    1. Primary: Shared hard identifier (Vehicle, Person, Phone, UPI) -> Direct evidence link (0.95).
    2. Secondary: Same entry_method AND same weapon AND same city/vicinity -> Pattern link (0.65 - 0.85).
       Text similarity contributes max 15%.
    3. Different entry_method, different weapon, or different city -> None (0.0).
       Faker template wording similarity alone CANNOT link two cases.
    """
    e1 = case_to_entities.get(c1["case_id"], set())
    e2 = case_to_entities.get(c2["case_id"], set())
    shared_ents = sorted(list(e1.intersection(e2)))
    
    mo1 = json.loads(c1["mo_features"]) if pd.notna(c1["mo_features"]) else {}
    mo2 = json.loads(c2["mo_features"]) if pd.notna(c2["mo_features"]) else {}
    
    if shared_ents:
        return {
            "similarity_score": 0.95,
            "evidence_type": "DIRECT_EVIDENCE",
            "is_direct": True,
            "shared_artifacts": shared_ents,
            "matching_dimensions": ["shared_physical_identifier"],
            "reason": f"direct evidence: shared {', '.join(shared_ents)}"
        }
        
    same_entry = (mo1.get("entry_method") == mo2.get("entry_method") and bool(mo1.get("entry_method")))
    same_weapon = (mo1.get("weapon") == mo2.get("weapon") and bool(mo1.get("weapon")))
    same_city = (c1["city"] == c2["city"])
    
    # Hard gate: without hard evidence, physical cases MUST match entry, weapon, and city
    if not (same_entry and same_weapon and same_city):
        return None
        
    same_tod = (mo1.get("time_of_day") == mo2.get("time_of_day"))
    same_vehicle = (mo1.get("escape_vehicle") == mo2.get("escape_vehicle"))
    
    # Text similarity weight is capped at 15%
    pattern_score = 0.35 + 0.30 + (0.10 if same_tod else 0.0) + (0.10 if same_vehicle else 0.0) + (0.15 * min(1.0, max(0.0, text_sim)))
    score_rounded = round(pattern_score, 4)
    
    if score_rounded < 0.65:
        return None
        
    entry_val = mo1.get("entry_method", "unknown")
    weapon_val = mo1.get("weapon", "unknown")
    city_val = c1["city"]
    
    return {
        "similarity_score": score_rounded,
        "evidence_type": "PATTERN_MATCH",
        "is_direct": False,
        "shared_artifacts": [],
        "matching_dimensions": [f"entry:{entry_val}", f"weapon:{weapon_val}", f"city:{city_val}"],
        "reason": f"pattern-only, confidence {int(score_rounded * 100)}%: matching {entry_val} with {weapon_val} in {city_val}"
    }

def split_cluster_if_large(
    case_ids: List[str],
    embeddings: np.ndarray,
    case_id_to_idx: Dict[str, int],
    max_size: int = 8
) -> List[List[str]]:
    """
    Caps cluster size at max_size (default 8).
    If a connected component exceeds max_size, splits it into cohesive sub-clusters
    via AgglomerativeClustering (linkage='average', cosine distance).
    """
    if len(case_ids) <= max_size:
        return [case_ids]
        
    n_sub = int(np.ceil(len(case_ids) / 6.0))
    sub_emb = np.array([embeddings[case_id_to_idx[cid]] for cid in case_ids])
    clustering = AgglomerativeClustering(n_clusters=n_sub, metric="cosine", linkage="average")
    sub_labels = clustering.fit_predict(sub_emb)
    
    sub_clusters = []
    for l in sorted(list(set(sub_labels))):
        members = [case_ids[i] for i in range(len(case_ids)) if sub_labels[i] == l]
        # Recursively ensure no sub-cluster exceeds max_size
        if len(members) > max_size:
            sub_clusters.extend(split_cluster_if_large(members, embeddings, case_id_to_idx, max_size))
        else:
            sub_clusters.append(members)
    return sub_clusters

def build_level1_clusters_for_domain(
    df_domain: pd.DataFrame,
    domain_name: str,
    case_to_entities: Dict[str, Set[str]],
    embeddings: np.ndarray,
    case_id_to_idx: Dict[str, int],
    max_cluster_size: int = 8
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Builds Level 1 intra-domain clusters and SIMILAR_MO edges for either 'cyber' or 'physical'.
    Returns:
      - clusters_meta: list of cluster summary dicts
      - edges_list: list of intra-domain SIMILAR_MO edge dicts
    """
    G = nx.Graph()
    for _, row in df_domain.iterrows():
        G.add_node(row["case_id"])
        
    edges_map: Dict[Tuple[str, str], Dict[str, Any]] = {}
    
    n_cases = len(df_domain)
    for i in range(n_cases):
        c1 = df_domain.iloc[i]
        cid1 = c1["case_id"]
        idx1 = case_id_to_idx[cid1]
        
        for j in range(i + 1, n_cases):
            c2 = df_domain.iloc[j]
            cid2 = c2["case_id"]
            idx2 = case_id_to_idx[cid2]
            
            text_sim = float(np.dot(embeddings[idx1], embeddings[idx2]))
            
            if domain_name == "cyber":
                edge_res = compute_cyber_pairwise_edge(c1, c2, case_to_entities, text_sim)
            else:
                edge_res = compute_physical_pairwise_edge(c1, c2, case_to_entities, text_sim)
                
            if edge_res:
                G.add_edge(cid1, cid2, **edge_res)
                pair_key = (min(cid1, cid2), max(cid1, cid2))
                edges_map[pair_key] = edge_res

    # 1. Connected components
    raw_components = [sorted(list(comp)) for comp in nx.connected_components(G) if len(comp) > 1]
    
    # 2. Split large clusters
    final_components: List[List[str]] = []
    for comp in raw_components:
        splits = split_cluster_if_large(comp, embeddings, case_id_to_idx, max_size=max_cluster_size)
        final_components.extend(splits)
        
    # Sort clusters: planted cluster first, then descending by size
    prefix = "CYB" if domain_name == "cyber" else "PHYS"
    
    def cluster_sort_key(comp):
        is_planted = any(cid in PLANTED_CASE_IDS for cid in comp)
        return (0 if is_planted else 1, -len(comp))
        
    final_components.sort(key=cluster_sort_key)
    
    clusters_meta = []
    similar_mo_edges = []
    
    for cl_idx, comp_cases in enumerate(final_components):
        cluster_id_str = f"{prefix}_CL_{cl_idx:02d}"
        
        # Intra-cluster edges
        intra_edges = []
        direct_count = 0
        total_sim = 0.0
        
        for i in range(len(comp_cases)):
            for j in range(i + 1, len(comp_cases)):
                c_a = min(comp_cases[i], comp_cases[j])
                c_b = max(comp_cases[i], comp_cases[j])
                edge_data = edges_map.get((c_a, c_b))
                
                # If cases are in the same sub-cluster but edge wasn't directly in G (due to multi-hop),
                # compute direct edge representation
                if not edge_data:
                    c1_row = df_domain[df_domain["case_id"] == c_a].iloc[0]
                    c2_row = df_domain[df_domain["case_id"] == c_b].iloc[0]
                    sim = float(np.dot(embeddings[case_id_to_idx[c_a]], embeddings[case_id_to_idx[c_b]]))
                    if domain_name == "cyber":
                        edge_data = compute_cyber_pairwise_edge(c1_row, c2_row, case_to_entities, sim)
                    else:
                        edge_data = compute_physical_pairwise_edge(c1_row, c2_row, case_to_entities, sim)
                        
                if edge_data:
                    is_dir = edge_data.get("is_direct", False)
                    if is_dir:
                        direct_count += 1
                    total_sim += edge_data.get("similarity_score", 0.65)
                    
                    similar_mo_edges.append({
                        "case_id_1": c_a,
                        "case_id_2": c_b,
                        "domain": domain_name,
                        "cluster_id": cluster_id_str,
                        "similarity_score": edge_data["similarity_score"],
                        "evidence_type": edge_data["evidence_type"],
                        "matching_dimensions": edge_data["matching_dimensions"],
                        "shared_artifacts": edge_data["shared_artifacts"],
                        "reason": edge_data["reason"],
                        "is_direct": is_dir
                    })
                    intra_edges.append(edge_data)

        edge_cnt = len(intra_edges) if intra_edges else 1
        direct_ratio = (direct_count / edge_cnt) if edge_cnt > 0 else 0.0
        avg_sim = (total_sim / edge_cnt) if edge_cnt > 0 else 0.65
        
        # Real confidence score formula:
        # Reflects how much of the cluster is backed by direct evidence vs pattern-only similarity
        cluster_conf = round(min(0.99, (direct_ratio * 0.40) + (avg_sim * 0.60)), 4)
        
        # Determine cluster label: >= 60% is named syndicate; < 60% is weak pattern
        is_syndicate = (cluster_conf >= 0.60)
        label_status = "Named Syndicate" if is_syndicate else "Weak pattern needing manual review"
        
        # Determine membership reasons per case
        membership_reasons: Dict[str, str] = {}
        for cid in comp_cases:
            # Check if this case participates in any direct evidence edge
            c_direct_edges = [
                e for e in intra_edges
                if (e.get("case_id_1") == cid or e.get("case_id_2") == cid) and e.get("is_direct")
            ]
            if c_direct_edges:
                arts = c_direct_edges[0].get("shared_artifacts", [])
                membership_reasons[cid] = f"direct evidence: shared {', '.join(arts)}" if arts else "direct evidence: shared identifier"
            else:
                membership_reasons[cid] = f"pattern-only, confidence {int(cluster_conf * 100)}%"

        clusters_meta.append({
            "cluster_id": cluster_id_str,
            "domain": domain_name,
            "case_ids": comp_cases,
            "size": len(comp_cases),
            "confidence": cluster_conf,
            "status": label_status,
            "is_syndicate": is_syndicate,
            "has_planted": any(cid in PLANTED_CASE_IDS for cid in comp_cases),
            "membership_reasons": membership_reasons
        })
        
    return clusters_meta, similar_mo_edges

# =====================================================================
# LEVEL 2: Cross-Domain Bridging (Hard Named Evidence Only)
# =====================================================================

def compute_cross_domain_confidence(shared_identifiers: List[str]) -> float:
    """
    Computes confidence score for cross-domain link based on number of shared identifiers:
    confidence = min(0.95, round(0.75 + 0.10 * len(shared_identifiers), 4))
    - 1 shared identifier -> 0.85
    - 2+ shared identifiers -> 0.95 (capped at 0.95)
    """
    if not shared_identifiers:
        return 0.0
    return min(0.95, round(0.75 + 0.10 * len(shared_identifiers), 4))

def build_level2_cross_domain_links(
    df_cases: pd.DataFrame,
    case_to_entities: Dict[str, Set[str]],
    cyber_clusters: List[Dict[str, Any]],
    physical_clusters: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """
    LEVEL 2: Bridges a cyber cluster to a physical cluster ONLY via hard named evidence
    (same phone, same UPI ID, same resolved entity).
    
    Formula for confidence:
      confidence = min(0.95, round(0.75 + 0.10 * len(shared_identifiers), 4))
      - 1 shared identifier -> 0.85
      - 2 shared identifiers -> 0.95 (capped)
    """
    case_to_cyber_cluster: Dict[str, str] = {}
    for cl in cyber_clusters:
        for cid in cl["case_ids"]:
            case_to_cyber_cluster[cid] = cl["cluster_id"]
            
    case_to_phys_cluster: Dict[str, str] = {}
    for cl in physical_clusters:
        for cid in cl["case_ids"]:
            case_to_phys_cluster[cid] = cl["cluster_id"]
            
    cyber_cases = df_cases[df_cases["case_type"] == "cyber"]["case_id"].tolist()
    phys_cases = df_cases[df_cases["case_type"] == "physical"]["case_id"].tolist()
    
    cross_domain_links: List[Dict[str, Any]] = []
    
    for c_cy in cyber_cases:
        e_cy = case_to_entities.get(c_cy, set())
        for c_ph in phys_cases:
            e_ph = case_to_entities.get(c_ph, set())
            shared = sorted(list(e_cy.intersection(e_ph)))
            
            # Hard Evidence Only: If no shared identifier, create NO link!
            if shared:
                n_shared = len(shared)
                scaled_conf = compute_cross_domain_confidence(shared)
                summary = f"Shared hard identifiers across domains: {', '.join(shared)}"
                
                cross_domain_links.append({
                    "case_id_cyber": c_cy,
                    "case_id_physical": c_ph,
                    "shared_identifiers": shared,
                    "shared_identifiers_count": n_shared,
                    "confidence": scaled_conf,
                    "evidence_summary": summary,
                    "cyber_cluster_id": case_to_cyber_cluster.get(c_cy),
                    "physical_cluster_id": case_to_phys_cluster.get(c_ph)
                })
                
    return cross_domain_links

# =====================================================================
# Database Ingestion (Neo4j)
# =====================================================================

def write_to_neo4j(
    similar_mo_edges: List[Dict[str, Any]],
    cross_domain_links: List[Dict[str, Any]],
    all_clusters: List[Dict[str, Any]]
):
    """
    Writes Level 1 SIMILAR_MO edges and Level 2 CROSS_DOMAIN_LINK edges to Neo4j.
    Also updates Case nodes with cluster metadata and membership reasoning.
    """
    print("\nIngesting Two-Level MO Linkage Graph into Neo4j...")
    
    # 1. Clean existing SIMILAR_MO and CROSS_DOMAIN_LINK edges
    run_write_query("MATCH ()-[r:SIMILAR_MO|CROSS_DOMAIN_LINK]-() DELETE r")
    
    # 2. Write intra-domain SIMILAR_MO edges
    q_mo = """
    UNWIND $batch AS row
    MATCH (c1:Case {case_id: row.case_id_1})
    MATCH (c2:Case {case_id: row.case_id_2})
    MERGE (c1)-[r:SIMILAR_MO]->(c2)
    SET r.similarity_score = row.similarity_score,
        r.domain = row.domain,
        r.cluster_id = row.cluster_id,
        r.evidence_type = row.evidence_type,
        r.matching_dimensions = row.matching_dimensions,
        r.shared_artifacts = row.shared_artifacts,
        r.reason = row.reason,
        r.cross_boundary = false
    """
    run_write_query(q_mo, {"batch": similar_mo_edges})
    print(f"  [LEVEL 1] Ingested {len(similar_mo_edges)} intra-domain [:SIMILAR_MO] edges.")
    
    # 3. Write cross-domain CROSS_DOMAIN_LINK edges
    q_cross = """
    UNWIND $batch AS row
    MATCH (c1:Case {case_id: row.case_id_cyber})
    MATCH (c2:Case {case_id: row.case_id_physical})
    MERGE (c1)-[r:CROSS_DOMAIN_LINK]->(c2)
    SET r.confidence = row.confidence,
        r.shared_identifiers = row.shared_identifiers,
        r.shared_identifiers_count = row.shared_identifiers_count,
        r.evidence_summary = row.evidence_summary,
        r.cyber_cluster_id = row.cyber_cluster_id,
        r.physical_cluster_id = row.physical_cluster_id,
        r.cross_boundary = true
    """
    run_write_query(q_cross, {"batch": cross_domain_links})
    print(f"  [LEVEL 2] Ingested {len(cross_domain_links)} cross-domain [:CROSS_DOMAIN_LINK] edges.")
    
    # 4. Update Case node properties
    case_updates = []
    for cl in all_clusters:
        cl_id = cl["cluster_id"]
        dom = cl["domain"]
        conf = cl["confidence"]
        status = cl["status"]
        reasons = cl["membership_reasons"]
        
        for cid in cl["case_ids"]:
            case_updates.append({
                "case_id": cid,
                "cluster_id": cl_id,
                "cluster_domain": dom,
                "cluster_confidence": conf,
                "cluster_status": status,
                "membership_reason": reasons.get(cid, "clustered member")
            })
            
    q_cases = """
    UNWIND $batch AS row
    MATCH (c:Case {case_id: row.case_id})
    SET c.cluster_id = row.cluster_id,
        c.cluster_domain = row.cluster_domain,
        c.cluster_confidence = row.cluster_confidence,
        c.cluster_status = row.cluster_status,
        c.membership_reason = row.membership_reason
    """
    run_write_query(q_cases, {"batch": case_updates})
    print(f"  Updated {len(case_updates)} Case nodes with cluster attributes in Neo4j.")

# =====================================================================
# Main Execution Pipeline
# =====================================================================

def run_mo_linkage_pipeline() -> Dict[str, Any]:
    """Executes the full two-level MO linkage pipeline and exports JSON cache."""
    print("=" * 70)
    print("STARTING TWO-LEVEL MODUS OPERANDI (MO) LINKAGE PIPELINE")
    print("=" * 70)
    
    # 1. Load Data
    df_cases, case_to_entities, entity_metadata = load_data()
    embeddings, case_id_to_idx = compute_narrative_embeddings(df_cases)
    
    # 2. Level 1: Cyber Clustering
    df_cyber = df_cases[df_cases["case_type"] == "cyber"].copy()
    cyber_clusters, cyber_edges = build_level1_clusters_for_domain(
        df_cyber, "cyber", case_to_entities, embeddings, case_id_to_idx, max_cluster_size=8
    )
    print(f"\n[LEVEL 1 CYBER] Found {len(cyber_clusters)} clusters across {len(df_cyber)} cyber cases.")
    for cl in cyber_clusters:
        planted_tag = " * [PLANTED]" if cl["has_planted"] else ""
        print(f"  Cluster {cl['cluster_id']} (size {cl['size']}, conf {cl['confidence']:.2%}) [{cl['status']}]{planted_tag}")
        
    # 3. Level 1: Physical Clustering
    df_physical = df_cases[df_cases["case_type"] == "physical"].copy()
    phys_clusters, phys_edges = build_level1_clusters_for_domain(
        df_physical, "physical", case_to_entities, embeddings, case_id_to_idx, max_cluster_size=8
    )
    print(f"\n[LEVEL 1 PHYSICAL] Found {len(phys_clusters)} clusters across {len(df_physical)} physical cases.")
    for cl in phys_clusters:
        planted_tag = " * [PLANTED]" if cl["has_planted"] else ""
        print(f"  Cluster {cl['cluster_id']} (size {cl['size']}, conf {cl['confidence']:.2%}) [{cl['status']}]{planted_tag}")
        
    # 4. Level 2: Cross-Domain Bridging
    cross_links = build_level2_cross_domain_links(df_cases, case_to_entities, cyber_clusters, phys_clusters)
    print(f"\n[LEVEL 2 CROSS-DOMAIN] Found {len(cross_links)} evidence-justified bridges:")
    for clk in cross_links:
        print(f"  {clk['case_id_cyber']} <==[CROSS_DOMAIN_LINK conf={clk['confidence']:.2f}]==> {clk['case_id_physical']}")
        print(f"    Evidence: {clk['evidence_summary']}")
        
    # 5. Ingestion into Neo4j
    all_clusters = cyber_clusters + phys_clusters
    all_similar_mo = cyber_edges + phys_edges
    write_to_neo4j(all_similar_mo, cross_links, all_clusters)
    
    # 6. Export Cache JSON
    output_data = {
        "generated_at": datetime.now().isoformat(),
        "summary": {
            "total_cases": len(df_cases),
            "cyber_clusters_count": len(cyber_clusters),
            "physical_clusters_count": len(phys_clusters),
            "similar_mo_edges_count": len(all_similar_mo),
            "cross_domain_links_count": len(cross_links)
        },
        "cyber_clusters": cyber_clusters,
        "physical_clusters": phys_clusters,
        "cross_domain_links": cross_links
    }
    
    with open(MO_CLUSTERS_JSON, "w", encoding="utf-8") as f:
        json.dump(output_data, f, indent=2)
    print(f"\nExported MO clusters metadata to: {MO_CLUSTERS_JSON}")
    print("=" * 70)
    return output_data

if __name__ == "__main__":
    run_mo_linkage_pipeline()
