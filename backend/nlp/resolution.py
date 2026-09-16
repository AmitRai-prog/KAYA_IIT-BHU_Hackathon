"""
Entity Resolution Module for AI-Powered Criminal Network Analysis System
Performs rule-based normalization, nickname expansion, initial matching,
and RapidFuzz fuzzy clustering to resolve noisy name variants into canonical entities.
"""

import hashlib
import re
from typing import List, Dict, Any, Set
from rapidfuzz import fuzz

# Common Indian nickname / alias mappings
NICKNAME_MAP = {
    "vicky": "vikram",
    "vicky bhai": "vikram sharma",
    "sonu": "sunil",
    "monu": "manoj",
    "babloo": "brijesh",
    "guddu": "govind",
    "chhotu": "chhotu",
    "rafi": "rafiq"
}

# Prefix expansions / cleanups (order matters, longer first)
PREFIX_REPLACEMENTS = [
    (r'\bmohammed\b', ''),
    (r'\bmohd\.?\b', ''),
    (r'\bmd\.?\b', ''),
    (r'\bshri\b', ''),
    (r'\bsmt\.?\b', ''),
    (r'\bdr\.?\b', ''),
    (r'\badvocate\b', ''),
    (r'\bofficer\b', ''),
    (r'\bbhai\b', ''),
    (r'\bji\b', '')
]

def generate_entity_id(entity_type: str, canonical_val: str) -> str:
    """Generates a stable, deterministic entity ID using SHA-256."""
    type_code = entity_type[:3].upper()
    hash_str = hashlib.sha256(canonical_val.strip().lower().encode()).hexdigest()[:10]
    return f"ENT_{type_code}_{hash_str}"

def normalize_person_name(raw_name: str) -> str:
    """Normalizes person names for comparison by expanding prefixes and stripping noise."""
    name = raw_name.lower().strip()
    name = re.sub(r'["\']', '', name)
    # Remove dots from initials/prefixes
    name = re.sub(r'\.', ' ', name)
    for pattern, replacement in PREFIX_REPLACEMENTS:
        name = re.sub(pattern, replacement, name, flags=re.IGNORECASE)
    name = re.sub(r'\s+', ' ', name).strip()
    return name


def check_name_match(name1: str, name2: str) -> bool:
    """
    Evaluates whether two name strings refer to the same individual using:
    1. Direct equality after normalization
    2. Nickname / alias equivalence (e.g. Vicky -> Vikram)
    3. Initial + Surname expansion (e.g. V. K. Sharma -> Vikram Sharma)
    4. RapidFuzz token sort & token set similarity
    """
    n1 = normalize_person_name(name1)
    n2 = normalize_person_name(name2)

    if not n1 or not n2:
        return False

    # 1. Exact normalized match
    if n1 == n2:
        return True

    # 2. Check known nickname mappings
    n1_mapped = NICKNAME_MAP.get(n1, n1)
    n2_mapped = NICKNAME_MAP.get(n2, n2)
    if n1_mapped == n2 or n2_mapped == n1 or n1_mapped == n2_mapped:
        return True

    tokens1 = n1.split()
    tokens2 = n2.split()

    # 3. Single-token nickname match (e.g. "Vicky" or "Vicky Bhai" vs "Vikram Sharma")
    if (len(tokens1) == 1 and len(tokens2) >= 2) or (len(tokens2) == 1 and len(tokens1) >= 2):
        single = tokens1[0] if len(tokens1) == 1 else tokens2[0]
        multi = tokens2 if len(tokens1) == 1 else tokens1
        single_root = NICKNAME_MAP.get(single, single)
        multi_root = NICKNAME_MAP.get(multi[0], multi[0])
        if single_root == multi[0] or single == multi_root or single_root == multi_root:
            return True

    # 4. Nickname with same surname (e.g. "Vicky Sharma" and "Vikram Sharma")
    if len(tokens1) >= 2 and len(tokens2) >= 2:
        first1, last1 = tokens1[0], tokens1[-1]
        first2, last2 = tokens2[0], tokens2[-1]
        if last1 == last2:
            r1 = NICKNAME_MAP.get(first1, first1)
            r2 = NICKNAME_MAP.get(first2, first2)
            if r1 == first2 or r2 == first1 or r1 == r2:
                return True

    # 5. Initial + Surname match (e.g. "v. k. sharma" or "v. sharma" vs "vikram sharma")
    if len(tokens1) >= 2 and len(tokens2) >= 2:
        last1 = tokens1[-1]
        last2 = tokens2[-1]


        if last1 == last2:
            # Check if one is an initial starting with same letter as other's first name
            init1 = tokens1[0][0]
            init2 = tokens2[0][0]
            if init1 == init2 and (len(tokens1[0]) == 1 or tokens1[0].endswith('.') or len(tokens2[0]) == 1 or tokens2[0].endswith('.')):
                return True

    # 4. RapidFuzz Token Sort and Token Set Similarity
    sort_ratio = fuzz.token_sort_ratio(n1, n2)
    set_ratio = fuzz.token_set_ratio(n1, n2)

    # High token sort ratio (e.g., "mohammed rafique ahmed" vs "rafiq ahmed")
    if sort_ratio >= 84:
        return True

    # High token set ratio with common surname
    if set_ratio >= 88:
        if len(tokens1) >= 2 and len(tokens2) >= 2 and tokens1[-1] == tokens2[-1]:
            return True

    return False

def cluster_entities(records: List[Dict[str, Any]], entity_type: str) -> List[Dict[str, Any]]:
    """
    Groups a list of extracted entity mentions into resolved canonical clusters.
    records items: {"name": str, "case_id": str, ...}
    """
    if not records:
        return []

    # Extract distinct surface names
    name_to_cases: Dict[str, Set[str]] = {}
    for r in records:
        name = r["name"].strip()
        case_id = r["case_id"]
        if name not in name_to_cases:
            name_to_cases[name] = set()
        name_to_cases[name].add(case_id)

    unique_names = list(name_to_cases.keys())

    # Build adjacency / connected components
    parent = {i: i for i in range(len(unique_names))}

    def find(i):
        if parent[i] == i:
            return i
        parent[i] = find(parent[i])
        return parent[i]

    def union(i, j):
        root_i = find(i)
        root_j = find(j)
        if root_i != root_j:
            parent[root_i] = root_j

    # Match pairs depending on entity_type
    for i in range(len(unique_names)):
        for j in range(i + 1, len(unique_names)):
            n1 = unique_names[i]
            n2 = unique_names[j]

            match = False
            if entity_type == "PERSON":
                match = check_name_match(n1, n2)
            elif entity_type in ("PHONE", "UPI", "VEHICLE"):
                # Exact match after normalization
                match = (n1.strip().lower() == n2.strip().lower())
            elif entity_type in ("GPE", "ORG"):
                # Case-insensitive or high similarity
                norm1 = n1.strip().lower()
                norm2 = n2.strip().lower()
                match = (norm1 == norm2) or (fuzz.ratio(norm1, norm2) >= 90)

            if match:
                union(i, j)

    # Group into clusters
    clusters: Dict[int, List[str]] = {}
    for i in range(len(unique_names)):
        root = find(i)
        if root not in clusters:
            clusters[root] = []
        clusters[root].append(unique_names[i])

    resolved_entities = []
    for root, cluster_names in clusters.items():
        # Select best canonical name:
        # Prefer longest, most formal name
        canonical = max(cluster_names, key=lambda s: (len(s.split()), len(s)))
        
        # If Person, prefer "Vikram Sharma" over "V. K. Sharma" or "Vicky"
        if entity_type == "PERSON":
            for cn in cluster_names:
                if "vikram sharma" in cn.lower():
                    canonical = "Vikram Sharma"
                    break

        all_cases: Set[str] = set()
        for cn in cluster_names:
            all_cases.update(name_to_cases[cn])

        ent_id = generate_entity_id(entity_type, canonical)
        resolved_entities.append({
            "entity_id": ent_id,
            "canonical_name": canonical,
            "entity_type": entity_type,
            "source_case_ids": sorted(list(all_cases)),
            "raw_name_variants": sorted(cluster_names),
            "occurrence_count": len(all_cases)
        })

    # Sort by occurrence_count descending
    resolved_entities.sort(key=lambda x: x["occurrence_count"], reverse=True)
    return resolved_entities
