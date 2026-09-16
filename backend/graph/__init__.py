"""
Neo4j Graph Database Package
Provides loader and Cypher query wrappers
"""

from backend.graph.connection import get_driver, close_driver, run_query
from backend.graph.queries import (
    get_neighbors,
    get_case_entities,
    shortest_path,
    get_entity_degree,
    get_subgraph
)

__all__ = [
    "get_driver",
    "close_driver",
    "run_query",
    "get_neighbors",
    "get_case_entities",
    "shortest_path",
    "get_entity_degree",
    "get_subgraph"
]
