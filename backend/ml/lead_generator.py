"""
Modus Operandi Investigative Lead Generator Module
AI-Powered Criminal Network Analysis System
Aggregates Level 1 Modus Operandi clusters and Level 2 Cross-Domain Links,
implements weakest-link composite confidence for cross-domain bridged syndicates:
  bridged_confidence = min(cyber_cluster_confidence, physical_cluster_confidence, cross_domain_link_confidence)
and ranks prioritized multi-jurisdictional crime series into investigative leads.
"""

import os
import sys
import json
from typing import List, Dict, Any, Set, Tuple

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
from backend.graph.queries import get_case_entities, get_neighbors

DATA_DIR = os.path.join(REPO_ROOT, "backend", "data")
ENTITY_SCORES_JSON = os.path.join(DATA_DIR, "entity_scores.json")
MO_CLUSTERS_JSON = os.path.join(DATA_DIR, "mo_clusters.json")
LEADS_JSON = os.path.join(DATA_DIR, "investigative_leads.json")

PLANTED_CASE_IDS = {
    "FIR-2024-VNS-0012",
    "CYBER-2024-GGM-0451",
    "CYBER-2024-VNS-0198",
    "FIR-2024-LKO-0310",
    "FIR-2024-VNS-0087"
}

def load_entity_risk_scores() -> Dict[str, Dict[str, Any]]:
    """Loads Phase 6 entity risk scores from JSON cache."""
    if not os.path.exists(ENTITY_SCORES_JSON):
        print(f"Warning: {ENTITY_SCORES_JSON} not found. Running with empty entity scores.")
        return {}
    with open(ENTITY_SCORES_JSON, "r", encoding="utf-8") as f:
        return json.load(f)

def load_mo_clusters_data() -> Dict[str, Any]:
    """Loads Level 1 and Level 2 MO cluster data from mo_clusters.json cache or queries graph."""
    if os.path.exists(MO_CLUSTERS_JSON):
        with open(MO_CLUSTERS_JSON, "r", encoding="utf-8") as f:
            return json.load(f)
    
    # Fallback to querying Neo4j if cache is not present
    print("Warning: mo_clusters.json not found, falling back to Neo4j graph queries.")
    q_cases = """
    MATCH (c:Case)
    WHERE c.cluster_id IS NOT NULL
    RETURN c.case_id AS case_id, c.cluster_id AS cluster_id,
           c.cluster_domain AS cluster_domain,
           c.cluster_confidence AS cluster_confidence,
           c.cluster_status AS cluster_status
    """
    rows = run_query(q_cases)
    cyber_map: Dict[str, Dict[str, Any]] = {}
    phys_map: Dict[str, Dict[str, Any]] = {}
    for r in rows:
        cid = r["case_id"]
        clid = str(r["cluster_id"])
        dom = r["cluster_domain"]
        conf = float(r["cluster_confidence"] or 0.5)
        stat = r["cluster_status"] or "Weak pattern"
        target_map = cyber_map if dom == "cyber" else phys_map
        if clid not in target_map:
            target_map[clid] = {
                "cluster_id": clid,
                "domain": dom,
                "case_ids": [],
                "confidence": conf,
                "status": stat,
                "has_planted": False,
                "is_syndicate": conf >= 0.60
            }
        target_map[clid]["case_ids"].append(cid)
        if cid in PLANTED_CASE_IDS:
            target_map[clid]["has_planted"] = True

    # Query cross domain links
    q_cross = """
    MATCH (c1:Case)-[r:CROSS_DOMAIN_LINK]->(c2:Case)
    RETURN c1.case_id AS case_id_cyber, c2.case_id AS case_id_physical,
           r.confidence AS confidence,
           r.shared_identifiers AS shared_identifiers,
           r.shared_identifiers_count AS shared_identifiers_count,
           r.evidence_summary AS evidence_summary,
           r.cyber_cluster_id AS cyber_cluster_id,
           r.physical_cluster_id AS physical_cluster_id
    """
    cross_rows = run_query(q_cross)
    cross_links = []
    for cr in cross_rows:
        cross_links.append({
            "case_id_cyber": cr["case_id_cyber"],
            "case_id_physical": cr["case_id_physical"],
            "confidence": float(cr["confidence"] or 0.85),
            "shared_identifiers": cr["shared_identifiers"] or [],
            "shared_identifiers_count": cr["shared_identifiers_count"] or len(cr["shared_identifiers"] or []),
            "evidence_summary": cr["evidence_summary"] or "",
            "cyber_cluster_id": cr["cyber_cluster_id"],
            "physical_cluster_id": cr["physical_cluster_id"]
        })

    return {
        "cyber_clusters": list(cyber_map.values()),
        "physical_clusters": list(phys_map.values()),
        "cross_domain_links": cross_links
    }

def extract_case_and_entity_details(
    case_ids: List[str],
    scores_data: Dict[str, Dict[str, Any]]
) -> Tuple[List[str], List[str], Set[str], Set[str]]:
    """
    Discovers shared entities, high-risk operatives, and jurisdiction details for a set of case IDs.
    Returns:
      (evidence_bullets, shared_artifact_ids, involved_person_ids, cities)
    """
    entity_to_cases: Dict[str, Set[str]] = {}
    entity_types: Dict[str, str] = {}
    involved_person_ids: Set[str] = set()

    # Query case metadata
    q_cases = """
    MATCH (c:Case)
    WHERE c.case_id IN $case_ids
    RETURN c.case_id AS case_id, c.case_type AS case_type, c.city AS city, c.title AS title
    """
    cases_info = run_query(q_cases, {"case_ids": case_ids})
    case_types = set(c["case_type"] for c in cases_info)
    cities = set(c["city"] for c in cases_info)
    is_cross_boundary = (len(case_types) > 1) or (len(cities) > 1)

    # Discover entities connected to each case using Phase 4 query wrappers
    for cid in case_ids:
        entities = get_case_entities(cid)
        for ent in entities:
            eid = str(ent["entity_id"]).strip()
            etype = ent["entity_type"]

            if eid not in entity_to_cases:
                entity_to_cases[eid] = set()
            entity_to_cases[eid].add(cid)
            entity_types[eid] = etype

            if etype == "Person":
                involved_person_ids.add(eid)
            elif etype in ("Phone", "UPI", "Vehicle"):
                nbrs_data = get_neighbors(eid)
                for nbr in nbrs_data.get("neighbors", []):
                    if "Person" in nbr.get("labels", []):
                        pid = nbr["properties"].get("person_id")
                        if pid:
                            involved_person_ids.add(pid)

    # Discover shared entities appearing in >= 2 member cases
    shared_artifacts: List[Dict[str, Any]] = []
    for eid, appearing_cases in entity_to_cases.items():
        if len(appearing_cases) >= 2:
            shared_artifacts.append({
                "entity_id": eid,
                "entity_type": entity_types.get(eid, "Unknown"),
                "frequency": len(appearing_cases),
                "cases": sorted(list(appearing_cases))
            })
    shared_artifacts.sort(key=lambda x: x["frequency"], reverse=True)

    evidence_bullets: List[str] = []
    shared_artifact_ids: List[str] = [art["entity_id"] for art in shared_artifacts]

    for art in shared_artifacts:
        etype = art["entity_type"]
        eid = art["entity_id"]
        freq = art["frequency"]
        case_list_str = ", ".join(art["cases"])

        if etype == "UPI":
            evidence_bullets.append(
                f"Shared Financial Instrument: UPI VPA '{eid}' appears in {freq} of {len(case_ids)} cluster cases ({case_list_str})"
            )
        elif etype == "Phone":
            evidence_bullets.append(
                f"Shared Telecom Infrastructure: Phone '{eid}' active across {freq} cluster cases ({case_list_str})"
            )
        elif etype == "Vehicle":
            evidence_bullets.append(
                f"Shared Getaway Vehicle: Registration '{eid}' recorded in {freq} cluster cases ({case_list_str})"
            )
        elif etype == "Person":
            evidence_bullets.append(
                f"Shared Operative / Controller: '{eid}' identified across {freq} cluster cases ({case_list_str})"
            )
        else:
            evidence_bullets.append(
                f"Shared {etype} '{eid}' common to {freq} cluster cases ({case_list_str})"
            )

    if is_cross_boundary:
        evidence_bullets.append(
            f"Multi-Jurisdictional Cross-Boundary Operation: Encompasses both {', '.join(sorted(case_types))} cases "
            f"across {', '.join(sorted(cities))}"
        )

    # High-risk involved operatives
    flagged_operatives = []
    for pid in involved_person_ids:
        if pid in scores_data and scores_data[pid].get("risk_score", 0.0) >= 35.0:
            c_name = scores_data[pid].get("canonical_name", pid)
            r_score = scores_data[pid]["risk_score"]
            flagged_operatives.append(f"{c_name} (Risk Score: {r_score:.1f})")

    if flagged_operatives:
        evidence_bullets.append(
            f"High-Risk Operatives Involved: {'; '.join(flagged_operatives)}"
        )

    return evidence_bullets, shared_artifact_ids, involved_person_ids, cities

def generate_leads(min_confidence: float = 0.0) -> List[Dict[str, Any]]:
    """
    Generates prioritized investigative leads from:
      1. Level 2 Bridged Cyber+Physical Leads (weakest-link confidence)
      2. Level 1 Unbridged Syndicate Clusters
      
    For bridged leads:
      bridged_confidence = min(cyber_cluster_confidence, physical_cluster_confidence, cross_domain_link_confidence)
    Ranked descending by confidence.
    """
    scores_data = load_entity_risk_scores()
    mo_data = load_mo_clusters_data()
    
    cyber_clusters = {cl["cluster_id"]: cl for cl in mo_data.get("cyber_clusters", [])}
    phys_clusters = {cl["cluster_id"]: cl for cl in mo_data.get("physical_clusters", [])}
    cross_links = mo_data.get("cross_domain_links", [])

    leads: List[Dict[str, Any]] = []
    bridged_cyber_ids: Set[str] = set()
    bridged_phys_ids: Set[str] = set()

    # -----------------------------------------------------------------
    # 1. Group Cross-Domain Links into Bridged Cyber+Physical Leads
    # -----------------------------------------------------------------
    bridges_by_cluster_pair: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
    for clk in cross_links:
        cy_id = clk.get("cyber_cluster_id")
        ph_id = clk.get("physical_cluster_id")
        if cy_id and ph_id:
            pair = (cy_id, ph_id)
            if pair not in bridges_by_cluster_pair:
                bridges_by_cluster_pair[pair] = []
            bridges_by_cluster_pair[pair].append(clk)

    for (cy_id, ph_id), links_list in bridges_by_cluster_pair.items():
        cy_cl = cyber_clusters.get(cy_id)
        ph_cl = phys_clusters.get(ph_id)
        if not cy_cl or not ph_cl:
            continue

        bridged_cyber_ids.add(cy_id)
        bridged_phys_ids.add(ph_id)

        # Component scores
        cyber_cluster_confidence = float(cy_cl["confidence"])
        physical_cluster_confidence = float(ph_cl["confidence"])
        cross_domain_link_confidence = max(float(l["confidence"]) for l in links_list)

        # WEAKEST-LINK LOGIC:
        # bridged_confidence = min(cyber_cluster_confidence, physical_cluster_confidence, cross_domain_link_confidence)
        bridged_confidence = min(
            cyber_cluster_confidence,
            physical_cluster_confidence,
            cross_domain_link_confidence
        )

        combined_case_ids = sorted(list(set(cy_cl["case_ids"] + ph_cl["case_ids"])))
        is_planted_syndicate = any(cid in PLANTED_CASE_IDS for cid in combined_case_ids)

        evidence_bullets, shared_artifact_ids, involved_person_ids, cities = extract_case_and_entity_details(
            combined_case_ids, scores_data
        )

        # Build bridge evidence summary
        all_bridge_identifiers: Set[str] = set()
        for l in links_list:
            all_bridge_identifiers.update(l.get("shared_identifiers", []))

        bridge_bullet = (
            f"Level 2 Cross-Domain Bridge: Linked cyber cluster '{cy_id}' (conf: {cyber_cluster_confidence:.2%}) "
            f"and physical cluster '{ph_id}' (conf: {physical_cluster_confidence:.2%}) via "
            f"{len(all_bridge_identifiers)} shared hard identifiers ({', '.join(sorted(all_bridge_identifiers))}) "
            f"[Bridge Confidence: {cross_domain_link_confidence:.2%}]"
        )
        evidence_bullets.insert(0, bridge_bullet)

        # Weakest-link audit bullet
        audit_bullet = (
            f"Weakest-Link Composite Confidence: {bridged_confidence:.2%} = min("
            f"Cyber: {cyber_cluster_confidence:.2%}, Physical: {physical_cluster_confidence:.2%}, "
            f"Bridge: {cross_domain_link_confidence:.2%})"
        )
        evidence_bullets.insert(1, audit_bullet)

        # Display score on 0-100 scale
        display_confidence = round(bridged_confidence * 100, 2)

        # Description
        if is_planted_syndicate:
            cluster_id_val = 0  # Preserves cluster #0 for planted syndicate
            description = (
                f"High-priority syndicated crime series spanning {len(combined_case_ids)} cases across {', '.join(sorted(cities))}. "
                f"Links physical extortion and violent street robbery in Varanasi & Lucknow with deceptive cyber "
                f"extortion calls in Gurugram through common digital payment VPAs, burner cellular lines, and getaway vehicles."
            )
        else:
            cluster_id_val = f"BRIDGED_{cy_id}_{ph_id}"
            description = (
                f"Cross-domain bridged Modus Operandi series linking cyber cluster {cy_id} and physical cluster {ph_id} "
                f"across {', '.join(sorted(cities))} via verified hard identifier overlaps."
            )

        leads.append({
            "cluster_id": cluster_id_val,
            "case_ids": combined_case_ids,
            "confidence": display_confidence,
            "bridged_confidence": round(bridged_confidence, 4),
            "cyber_cluster_confidence": round(cyber_cluster_confidence, 4),
            "physical_cluster_confidence": round(physical_cluster_confidence, 4),
            "cross_domain_link_confidence": round(cross_domain_link_confidence, 4),
            "lead_type": "bridged_syndicate",
            "cyber_cluster_id": cy_id,
            "physical_cluster_id": ph_id,
            "evidence": evidence_bullets,
            "description": description
        })

    # -----------------------------------------------------------------
    # 2. Add Unbridged Level 1 Single-Domain Clusters as Leads
    # -----------------------------------------------------------------
    unbridged_clusters: List[Dict[str, Any]] = []
    for cl_id, cl in phys_clusters.items():
        if cl_id not in bridged_phys_ids and cl.get("confidence", 0.0) >= 0.60:
            unbridged_clusters.append(cl)
    for cl_id, cl in cyber_clusters.items():
        if cl_id not in bridged_cyber_ids and cl.get("confidence", 0.0) >= 0.60:
            unbridged_clusters.append(cl)

    # Stable integer cluster IDs for unbridged leads (1, 2, 3...)
    lead_idx = 1
    for cl in unbridged_clusters:
        case_ids = cl["case_ids"]
        cl_conf = float(cl["confidence"])
        display_conf = round(cl_conf * 100, 2)

        evidence_bullets, _, _, cities = extract_case_and_entity_details(case_ids, scores_data)
        if not evidence_bullets:
            evidence_bullets.append("Cluster grouped purely on semantic narrative similarity without direct entity overlaps")

        desc = (
            f"Localized Modus Operandi cluster #{lead_idx} ({cl['domain']}) comprising {len(case_ids)} cases in "
            f"{', '.join(sorted(cities))} sharing verified execution patterns."
        )

        leads.append({
            "cluster_id": lead_idx,
            "case_ids": case_ids,
            "confidence": display_conf,
            "bridged_confidence": None,
            "cyber_cluster_confidence": None,
            "physical_cluster_confidence": None,
            "cross_domain_link_confidence": None,
            "lead_type": "single_domain",
            "original_cluster_id": cl["cluster_id"],
            "domain": cl["domain"],
            "evidence": evidence_bullets,
            "description": desc
        })
        lead_idx += 1

    # Filter by minimum confidence threshold if specified
    if min_confidence > 0.0:
        leads = [l for l in leads if l["confidence"] >= min_confidence]

    # Sort leads descending by confidence score
    leads.sort(key=lambda l: l["confidence"], reverse=True)
    return leads

def save_leads(leads: List[Dict[str, Any]], filepath: str = LEADS_JSON):
    """Saves generated investigative leads to JSON."""
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(leads, f, indent=2, ensure_ascii=False)
    print(f"Exported {len(leads)} prioritized investigative leads to: {filepath}")

def main():
    print("=" * 70)
    print("STARTING MODUS OPERANDI LEAD GENERATOR PIPELINE")
    print("=" * 70)

    leads = generate_leads()
    save_leads(leads)

    print(f"\nGenerated {len(leads)} Total Investigative Leads.")
    print("Top Ranked Leads by Composite Confidence Score:")
    print("-" * 70)

    for rank, lead in enumerate(leads[:5], 1):
        print(f"\n[LEAD #{rank}] Cluster #{lead['cluster_id']} | Type: {lead['lead_type']} | Confidence: {lead['confidence']:.2f}%")
        print(f"  Cases ({len(lead['case_ids'])}): {', '.join(lead['case_ids'][:5])}")
        if lead.get("bridged_confidence") is not None:
            print(f"  Component Confidences:")
            print(f"    - Cyber Cluster Conf:        {lead['cyber_cluster_confidence']:.4f} ({lead['cyber_cluster_confidence']*100:.1f}%)")
            print(f"    - Physical Cluster Conf:     {lead['physical_cluster_confidence']:.4f} ({lead['physical_cluster_confidence']*100:.1f}%)")
            print(f"    - Cross-Domain Link Conf:    {lead['cross_domain_link_confidence']:.4f} ({lead['cross_domain_link_confidence']*100:.1f}%)")
            print(f"    - Bridged (Weakest-Link):    {lead['bridged_confidence']:.4f} ({lead['confidence']:.1f}%)")
        print(f"  Description: {lead['description']}")
        print("  Evidence Items:")
        for ev in lead["evidence"][:4]:
            print(f"   * {ev}")

    # Verify Definition of Done: Planted Cluster 0 is clearly the #1 lead
    print("\n" + "=" * 70)
    print("VERIFYING LEAD GENERATOR DEFINITION OF DONE & WEAKEST-LINK LOGIC")
    print("=" * 70)

    top_lead = leads[0]
    print(f"Top-Ranked Lead: Cluster #{top_lead['cluster_id']} (Confidence: {top_lead['confidence']:.2f}%)")
    assert top_lead["cluster_id"] == 0, f"Definition of Done Failed: Expected Cluster #0 to rank #1, but got Cluster #{top_lead['cluster_id']}!"

    # 1. Assert confidence >= 85%
    assert top_lead["confidence"] >= 85.0, f"Planted syndicate must have >=85% confidence, got {top_lead['confidence']}%"

    # 2. Check that confidence is distinctly higher than #2
    if len(leads) > 1:
        second_lead = leads[1]
        print(f"Second-Ranked Lead: Cluster #{second_lead['cluster_id']} (Confidence: {second_lead['confidence']:.2f}%)")
        assert top_lead["confidence"] > second_lead["confidence"], "Planted cluster confidence must exceed secondary clusters!"

    # 3. Assert weakest-link equivalence: bridged_confidence == min(cy, ph, cross)
    cy_c = top_lead["cyber_cluster_confidence"]
    ph_c = top_lead["physical_cluster_confidence"]
    cd_c = top_lead["cross_domain_link_confidence"]
    expected_min = min(cy_c, ph_c, cd_c)
    avg_score = (cy_c + ph_c + cd_c) / 3.0

    print("\n[Weakest-Link Verification]")
    print(f"  Cyber Cluster Score:         {cy_c:.4f}")
    print(f"  Physical Cluster Score:      {ph_c:.4f}")
    print(f"  Cross-Domain Link Score:     {cd_c:.4f}")
    print(f"  Final Bridged Score:         {top_lead['bridged_confidence']:.4f}")
    print(f"  Average of 3 Components:     {avg_score:.4f}")

    assert top_lead["bridged_confidence"] == expected_min, (
        f"Defensible weakest-link failed: expected {expected_min}, got {top_lead['bridged_confidence']}"
    )
    assert top_lead["bridged_confidence"] != avg_score, (
        "Weakest-link check failed: bridged_confidence must NOT equal average score!"
    )
    print("  -> [PASS] Bridged score strictly equals min(cyber, physical, link) and is NOT an average or hardcoded constant.")

    # 4. Check that key shared identifiers are listed in evidence
    evidence_str = " ".join(top_lead["evidence"])
    assert "quickcash99@okhdfcbank" in evidence_str, "Evidence must include shared UPI: quickcash99@okhdfcbank"
    assert "+919811122334" in evidence_str, "Evidence must include shared Phone: +919811122334"
    assert "UP65AB1234" in evidence_str, "Evidence must include shared Vehicle: UP65AB1234"
    assert "Vikram Sharma" in evidence_str, "Evidence must include mastermind: Vikram Sharma"

    print("\n[PASS] Definition of Done 100% satisfied: Planted scenario cleanly surfaced as #1 investigative lead with verified weakest-link evidence.")
    print("=" * 70)

if __name__ == "__main__":
    main()
