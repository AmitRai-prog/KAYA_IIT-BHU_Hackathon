"""
Evidentiary Tools Suite for AI Investigation Agent
AI-Powered Criminal Network Analysis System (Phase 9)
Provides 11 robust, defensive tool functions mapping 1:1 to graph, ML, and case endpoints.
Every tool catches its own exceptions and returns structured empty-result objects
rather than raising exceptions to the model.
"""

import os
import sys
import json
from typing import List, Dict, Any, Optional

# Ensure repository root is on sys.path
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from backend.graph.connection import run_query
from backend.graph.queries import get_case_entities, get_neighbors, shortest_path, _find_node_filter_clause
from backend.ml.timeline import get_case_timeline as _ml_get_case_timeline
from backend.ml.lead_generator import generate_leads as _ml_generate_leads, load_entity_risk_scores

DATA_DIR = os.path.join(REPO_ROOT, "backend", "data")
ENTITY_SCORES_JSON = os.path.join(DATA_DIR, "entity_scores.json")

# =====================================================================
# 1. Search Entity Tool (Fuzzy / Disambiguation)
# =====================================================================
def search_entity(query: str) -> Dict[str, Any]:
    """
    Fuzzy resolves a plain-text name, alias, phone number, UPI handle, vehicle plate,
    or case ID to canonical graph entities.
    Returns multiple candidates if query is ambiguous (e.g. 'Sunil').
    """
    try:
        q_str = str(query).strip().lower()
        if not q_str:
            return {"found": False, "is_ambiguous": False, "candidates": [], "message": "Search query was empty."}

        # Search across Person, Phone, UPI, Vehicle, Case in Neo4j
        cypher = """
        MATCH (n)
        WHERE (n.person_id IS NOT NULL AND toLower(n.person_id) CONTAINS $q)
           OR (n.name IS NOT NULL AND toLower(n.name) CONTAINS $q)
           OR (n.canonical_name IS NOT NULL AND toLower(n.canonical_name) CONTAINS $q)
           OR (n.aliases IS NOT NULL AND toLower(n.aliases) CONTAINS $q)
           OR (n.phone_number IS NOT NULL AND toLower(n.phone_number) CONTAINS $q)
           OR (n.upi_id IS NOT NULL AND toLower(n.upi_id) CONTAINS $q)
           OR (n.registration_number IS NOT NULL AND toLower(n.registration_number) CONTAINS $q)
           OR (n.case_id IS NOT NULL AND toLower(n.case_id) CONTAINS $q)
        RETURN labels(n)[0] AS label,
               coalesce(n.person_id, n.phone_number, n.upi_id, n.registration_number, n.case_id) AS entity_id,
               coalesce(n.canonical_name, n.name, n.phone_number, n.upi_id, n.registration_number, n.case_id) AS display_name,
               n.flagged_role AS flagged_role,
               n.risk_score AS risk_score,
               n.city AS city,
               n.aliases AS aliases
        LIMIT 10
        """
        records = run_query(cypher, {"q": q_str})

        if not records:
            return {
                "found": False,
                "is_ambiguous": False,
                "candidates": [],
                "message": f"No entity matching '{query}' was found in the graph database."
            }

        candidates = []
        for r in records:
            candidates.append({
                "entity_id": r["entity_id"],
                "entity_type": r["label"],
                "display_name": r["display_name"],
                "city": r.get("city") or "",
                "flagged_role": r.get("flagged_role") or "UNFLAGGED",
                "risk_score": r.get("risk_score") or 0.0
            })

        # Check for ambiguity (more than 1 match of same entity type, e.g. two persons named Sunil)
        if len(candidates) > 1:
            return {
                "found": True,
                "is_ambiguous": True,
                "candidate_count": len(candidates),
                "candidates": candidates,
                "message": (
                    f"Multiple matching entities found for '{query}'. "
                    f"Please ask a clarifying question to confirm which entity is intended."
                )
            }

        single = candidates[0]
        return {
            "found": True,
            "is_ambiguous": False,
            "entity_id": single["entity_id"],
            "entity_type": single["entity_type"],
            "display_name": single["display_name"],
            "candidate": single,
            "message": f"Resolved '{query}' to {single['entity_type']} entity: {single['entity_id']} ({single['display_name']})."
        }
    except Exception as e:
        return {"found": False, "is_ambiguous": False, "candidates": [], "error": str(e)}

# =====================================================================
# 2. Risk Breakdown Tool
# =====================================================================
def get_risk_breakdown(entity_id: str) -> Dict[str, Any]:
    """
    Returns risk score, sub-scores (network, transaction, MO, behavior), reasons,
    and evidence bullets for a person entity.
    """
    try:
        eid = str(entity_id).strip()
        q = """
        MATCH (p:Person)
        WHERE p.person_id = $id OR p.name = $id OR p.canonical_name = $id
        RETURN p.person_id AS person_id, p.canonical_name AS canonical_name,
               p.kingpin_score AS kingpin_score, p.risk_score AS risk_score,
               p.network_risk AS network_risk, p.txn_risk AS txn_risk,
               p.mo_risk AS mo_risk, p.behavior_risk AS behavior_risk,
               p.is_community_leader AS is_community_leader,
               p.reasons AS reasons, p.evidence_bullets AS evidence_bullets
        LIMIT 1
        """
        records = run_query(q, {"id": eid})
        scores_data = load_entity_risk_scores()

        if not records:
            # Check JSON cache fallback
            if eid in scores_data:
                cached = scores_data[eid]
                return {
                    "found": True,
                    "person_id": eid,
                    "canonical_name": cached.get("canonical_name", eid),
                    "kingpin_score": cached.get("kingpin_score", 0.0),
                    "risk_score": cached.get("risk_score", 0.0),
                    "sub_scores": cached.get("sub_scores", {}),
                    "reasons": cached.get("reasons", []),
                    "evidence_bullets": cached.get("evidence_bullets", []),
                    "metrics": cached.get("metrics", {})
                }
            return {
                "found": False,
                "entity_id": eid,
                "message": f"No person record or risk breakdown found for entity identifier '{eid}'."
            }

        r = records[0]
        pid = r["person_id"]
        cached = scores_data.get(pid) or {}

        return {
            "found": True,
            "person_id": pid,
            "canonical_name": r["canonical_name"] or pid,
            "kingpin_score": r.get("kingpin_score") or cached.get("kingpin_score") or 0.0,
            "risk_score": r.get("risk_score") or cached.get("risk_score") or 0.0,
            "sub_scores": {
                "network_risk": r.get("network_risk") or cached.get("sub_scores", {}).get("network_risk") or 0.0,
                "txn_risk": r.get("txn_risk") or cached.get("sub_scores", {}).get("txn_risk") or 0.0,
                "mo_risk": r.get("mo_risk") or cached.get("sub_scores", {}).get("mo_risk") or 0.0,
                "behavior_risk": r.get("behavior_risk") or cached.get("sub_scores", {}).get("behavior_risk") or 0.0
            },
            "is_community_leader": bool(r.get("is_community_leader")),
            "reasons": r.get("reasons") or cached.get("reasons") or [],
            "evidence_bullets": r.get("evidence_bullets") or cached.get("evidence_bullets") or [],
            "metrics": cached.get("metrics") or {}
        }
    except Exception as e:
        return {"found": False, "entity_id": entity_id, "error": str(e)}

# =====================================================================
# 3. Kingpin Score Tool
# =====================================================================
def get_kingpin_score(entity_id: str) -> Dict[str, Any]:
    """
    Returns PageRank, betweenness centrality, community leadership, and structural network reasons.
    """
    try:
        eid = str(entity_id).strip()
        q = """
        MATCH (p:Person)
        WHERE p.person_id = $id OR p.name = $id OR p.canonical_name = $id
        RETURN p.person_id AS person_id, p.canonical_name AS canonical_name,
               p.kingpin_score AS kingpin_score, p.is_community_leader AS is_community_leader,
               p.reasons AS reasons
        LIMIT 1
        """
        records = run_query(q, {"id": eid})
        scores_data = load_entity_risk_scores()

        if not records:
            if eid in scores_data:
                cached = scores_data[eid]
                return {
                    "found": True,
                    "person_id": eid,
                    "canonical_name": cached.get("canonical_name", eid),
                    "kingpin_score": cached.get("kingpin_score", 0.0),
                    "is_community_leader": cached.get("metrics", {}).get("is_community_leader", False),
                    "reasons": cached.get("reasons", [])
                }
            return {"found": False, "entity_id": eid, "message": f"Entity '{eid}' not found for influence scoring."}

        r = records[0]
        cached = scores_data.get(r["person_id"]) or {}
        return {
            "found": True,
            "person_id": r["person_id"],
            "canonical_name": r["canonical_name"] or r["person_id"],
            "kingpin_score": r.get("kingpin_score") or cached.get("kingpin_score") or 0.0,
            "is_community_leader": bool(r.get("is_community_leader")),
            "reasons": r.get("reasons") or cached.get("reasons") or [],
            "metrics": cached.get("metrics") or {}
        }
    except Exception as e:
        return {"found": False, "entity_id": entity_id, "error": str(e)}

# =====================================================================
# 4. Linked Cases Tool (SIMILAR_MO)
# =====================================================================
def get_linked_cases(case_id: str) -> Dict[str, Any]:
    """
    Returns cases sharing Modus Operandi linkages with the target case.
    """
    try:
        cid = str(case_id).strip()
        chk = run_query("MATCH (c:Case {case_id: $id}) RETURN count(c) AS cnt", {"id": cid})
        if not chk or chk[0]["cnt"] == 0:
            return {"found": False, "case_id": cid, "linked_cases": [], "message": f"Case '{cid}' does not exist in the database."}

        q = """
        MATCH (c:Case {case_id: $id})-[r:SIMILAR_MO]-(other:Case)
        RETURN other.case_id AS case_id, other.case_type AS case_type, other.title AS title,
               other.city AS city, r.similarity_score AS similarity_score,
               r.matching_dimensions AS matching_dimensions,
               r.shared_artifacts AS shared_artifacts,
               r.cross_boundary AS cross_boundary,
               r.cluster_id AS cluster_id
        ORDER BY r.similarity_score DESC
        """
        records = run_query(q, {"id": cid})
        linked = []
        for r in records:
            linked.append({
                "case_id": r["case_id"],
                "case_type": r["case_type"],
                "title": r["title"],
                "city": r["city"],
                "similarity_score": round(float(r["similarity_score"]), 3),
                "matching_dimensions": r["matching_dimensions"] or [],
                "shared_artifacts": r["shared_artifacts"] or [],
                "cross_boundary": bool(r["cross_boundary"]),
                "cluster_id": r["cluster_id"]
            })

        return {
            "found": True,
            "case_id": cid,
            "count": len(linked),
            "linked_cases": linked,
            "message": f"Found {len(linked)} cases sharing verified Modus Operandi linkages with '{cid}'."
        }
    except Exception as e:
        return {"found": False, "case_id": case_id, "linked_cases": [], "error": str(e)}

# =====================================================================
# 5. Shortest Path Tool
# =====================================================================
def find_path(entity_a_id: str, entity_b_id: str, max_depth: int = 6) -> Dict[str, Any]:
    """
    Finds shortest path between two graph entities across all relationship types.
    """
    try:
        id_a = str(entity_a_id).strip()
        id_b = str(entity_b_id).strip()

        # Check existence
        q_chk = f"MATCH (n) WHERE {_find_node_filter_clause('id')} RETURN count(n) AS cnt"
        c_a = run_query(q_chk, {"id": id_a})
        if not c_a or c_a[0]["cnt"] == 0:
            return {"path_found": False, "from_id": id_a, "to_id": id_b, "reason": f"Origin entity '{id_a}' not found in graph."}

        c_b = run_query(q_chk, {"id": id_b})
        if not c_b or c_b[0]["cnt"] == 0:
            return {"path_found": False, "from_id": id_a, "to_id": id_b, "reason": f"Destination entity '{id_b}' not found in graph."}

        res = shortest_path(id_a, id_b, max_depth=max_depth)
        if not res.get("found"):
            return {
                "found": False,
                "path_found": False,
                "from_id": id_a,
                "to_id": id_b,
                "reason": f"No traversable connection between '{id_a}' and '{id_b}' found within {max_depth} hops."
            }

        return {
            "found": True,
            "path_found": True,
            "from_id": id_a,
            "to_id": id_b,
            "length": res["length"],
            "nodes": res["nodes"],
            "relationships": res["relationships"]
        }
    except Exception as e:
        return {"found": False, "path_found": False, "from_id": entity_a_id, "to_id": entity_b_id, "error": str(e)}

# =====================================================================
# 6. Top Influencers Tool
# =====================================================================
def get_top_influencers(limit: int = 5) -> Dict[str, Any]:
    """
    Returns top N entities ranked by Kingpin Score.
    """
    try:
        q = """
        MATCH (p:Person)
        RETURN p.person_id AS person_id, p.canonical_name AS canonical_name,
               p.kingpin_score AS kingpin_score, p.risk_score AS risk_score,
               p.is_community_leader AS is_community_leader, p.reasons AS reasons
        ORDER BY p.kingpin_score DESC
        LIMIT $limit
        """
        records = run_query(q, {"limit": limit})
        top_list = []
        for rank, r in enumerate(records, 1):
            top_list.append({
                "rank": rank,
                "entity_id": r["person_id"],
                "person_id": r["person_id"],
                "canonical_name": r["canonical_name"] or r["person_id"],
                "kingpin_score": round(float(r["kingpin_score"] or 0.0), 2),
                "risk_score": round(float(r["risk_score"] or 0.0), 2),
                "is_community_leader": bool(r["is_community_leader"]),
                "reasons": r["reasons"] or []
            })
        return {"found": True, "count": len(top_list), "influencers": top_list}
    except Exception as e:
        return {"found": False, "count": 0, "influencers": [], "error": str(e)}

# =====================================================================
# 7. Prioritized Leads Tool
# =====================================================================
def get_leads(limit: int = 5) -> Dict[str, Any]:
    """
    Returns prioritized Modus Operandi cluster leads ranked by confidence score.
    """
    try:
        all_leads = _ml_generate_leads()
        top_leads = all_leads[:limit]
        return {
            "found": True,
            "count": len(top_leads),
            "leads": top_leads
        }
    except Exception as e:
        return {"found": False, "count": 0, "leads": [], "error": str(e)}

# =====================================================================
# 8. Case Timeline Tool
# =====================================================================
def get_case_timeline(case_id: str) -> Dict[str, Any]:
    """
    Returns chronological sub-events for a case.
    """
    try:
        cid = str(case_id).strip()
        chk = run_query("MATCH (c:Case {case_id: $id}) RETURN count(c) AS cnt", {"id": cid})
        if not chk or chk[0]["cnt"] == 0:
            return {"found": False, "case_id": cid, "timeline": [], "message": f"Case '{cid}' was not found in records."}

        tl = _ml_get_case_timeline(cid)
        return {
            "found": True,
            "case_id": cid,
            "event_count": len(tl),
            "timeline": tl
        }
    except Exception as e:
        return {"found": False, "case_id": case_id, "timeline": [], "error": str(e)}

# =====================================================================
# 9. Case Summary Data Tool
# =====================================================================
def get_case_summary_data(case_id: str) -> Dict[str, Any]:
    """
    Returns raw case metadata, narrative, loss amount, and connected entities for summarization.
    """
    try:
        cid = str(case_id).strip()
        q = """
        MATCH (c:Case {case_id: $id})
        RETURN c.case_id AS case_id, c.case_type AS case_type, c.title AS title,
               c.narrative_text AS narrative_text, c.timestamp AS timestamp,
               c.city AS city, c.location_name AS location_name,
               c.loss_amount AS loss_amount, c.mo_features AS mo_features
        LIMIT 1
        """
        records = run_query(q, {"id": cid})
        if not records:
            return {"found": False, "case_id": cid, "message": f"Case '{cid}' not found in the database."}

        rec = records[0]
        entities = get_case_entities(cid)

        mo_dict = {}
        if rec.get("mo_features"):
            try:
                mo_dict = json.loads(str(rec["mo_features"]))
            except Exception:
                mo_dict = {"raw": str(rec["mo_features"])}

        return {
            "found": True,
            "case_id": rec["case_id"],
            "case_type": rec["case_type"],
            "title": rec["title"],
            "timestamp": rec["timestamp"],
            "city": rec["city"],
            "location_name": rec["location_name"],
            "loss_amount": rec["loss_amount"],
            "narrative_text": rec["narrative_text"],
            "mo_features": mo_dict,
            "connected_entities": entities
        }
    except Exception as e:
        return {"found": False, "case_id": case_id, "error": str(e)}

# =====================================================================
# 10. Entity Neighbors Tool (Outward Exploration)
# =====================================================================
def get_entity_neighbors(entity_id: str) -> Dict[str, Any]:
    """
    Returns 1-hop connected nodes across all relationships (direct connections).
    """
    try:
        eid = str(entity_id).strip()
        res = get_neighbors(eid)
        if not res.get("central_node"):
            return {
                "found": False,
                "entity_id": eid,
                "neighbors": [],
                "message": f"Entity '{eid}' not found or has zero network connections."
            }

        return {
            "found": True,
            "entity_id": eid,
            "total_neighbors": res["total_neighbors"],
            "neighbors": res["neighbors"]
        }
    except Exception as e:
        return {"found": False, "entity_id": entity_id, "neighbors": [], "error": str(e)}

# =====================================================================
# 11. Compare Cases Tool
# =====================================================================
def compare_cases(case_id_a: str, case_id_b: str) -> Dict[str, Any]:
    """
    Cross-examines two cases for shared entities, common artifacts, and MO similarity.
    """
    try:
        cid_a = str(case_id_a).strip()
        cid_b = str(case_id_b).strip()

        case_a = get_case_summary_data(cid_a)
        if not case_a.get("found"):
            return {"found": False, "message": f"Case '{cid_a}' was not found."}

        case_b = get_case_summary_data(cid_b)
        if not case_b.get("found"):
            return {"found": False, "message": f"Case '{cid_b}' was not found."}

        ent_a = set(e["entity_id"] for e in case_a.get("connected_entities", []))
        ent_b = set(e["entity_id"] for e in case_b.get("connected_entities", []))
        shared = list(ent_a.intersection(ent_b))

        # Check SIMILAR_MO edge in Neo4j
        q_mo = """
        MATCH (c1:Case {case_id: $ca})-[r:SIMILAR_MO]-(c2:Case {case_id: $cb})
        RETURN r.similarity_score AS score, r.matching_dimensions AS dims,
               r.shared_artifacts AS artifacts, r.cross_boundary AS cb
        LIMIT 1
        """
        mo_res = run_query(q_mo, {"ca": cid_a, "cb": cid_b})
        mo_data = mo_res[0] if mo_res else {}

        return {
            "found": True,
            "case_a": {"case_id": cid_a, "title": case_a["title"], "city": case_a["city"], "type": case_a["case_type"]},
            "case_b": {"case_id": cid_b, "title": case_b["title"], "city": case_b["city"], "type": case_b["case_type"]},
            "shared_entities": shared,
            "is_mo_linked": bool(mo_res),
            "mo_similarity_score": mo_data.get("score"),
            "matching_dimensions": mo_data.get("dims") or [],
            "shared_artifacts": mo_data.get("artifacts") or [],
            "cross_boundary": mo_data.get("cb", False)
        }
    except Exception as e:
        return {"found": False, "case_a_id": case_id_a, "case_b_id": case_id_b, "error": str(e)}

# Registry mapping tool names to callable Python functions
TOOLS_REGISTRY = {
    "search_entity": search_entity,
    "get_risk_breakdown": get_risk_breakdown,
    "get_kingpin_score": get_kingpin_score,
    "get_linked_cases": get_linked_cases,
    "find_path": find_path,
    "get_top_influencers": get_top_influencers,
    "get_leads": get_leads,
    "get_case_timeline": get_case_timeline,
    "get_case_summary_data": get_case_summary_data,
    "get_entity_neighbors": get_entity_neighbors,
    "compare_cases": compare_cases
}
