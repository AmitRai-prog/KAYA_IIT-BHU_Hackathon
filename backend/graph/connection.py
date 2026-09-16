"""
Neo4j Database Connection and Query Execution Helper
AI-Powered Criminal Network Analysis System
"""

import os
from typing import Any, Dict, List, Optional
from dotenv import load_dotenv
from neo4j import GraphDatabase, Driver, Record
from neo4j.graph import Node, Relationship, Path

load_dotenv()

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "hackathon_secret_pass")

_driver_instance: Optional[Driver] = None

def get_driver() -> Driver:
    """Returns a singleton Neo4j driver instance."""
    global _driver_instance
    if _driver_instance is None:
        _driver_instance = GraphDatabase.driver(
            NEO4J_URI,
            auth=(NEO4J_USER, NEO4J_PASSWORD),
            max_connection_lifetime=3600,
            max_connection_pool_size=50
        )
    return _driver_instance

def close_driver():
    """Closes the Neo4j driver connection pool."""
    global _driver_instance
    if _driver_instance is not None:
        _driver_instance.close()
        _driver_instance = None

def serialize_neo4j_val(val: Any) -> Any:
    """Recursively converts Neo4j data structures into standard JSON-serializable Python types."""
    if isinstance(val, Node):
        return {
            "id": val.element_id,
            "labels": list(val.labels),
            "properties": {k: serialize_neo4j_val(v) for k, v in val.items()}
        }
    elif isinstance(val, Relationship):
        return {
            "id": val.element_id,
            "type": val.type,
            "start_node_id": val.start_node.element_id,
            "end_node_id": val.end_node.element_id,
            "properties": {k: serialize_neo4j_val(v) for k, v in val.items()}
        }
    elif isinstance(val, Path):
        return {
            "nodes": [serialize_neo4j_val(n) for n in val.nodes],
            "relationships": [serialize_neo4j_val(r) for r in val.relationships]
        }
    elif isinstance(val, Record):
        return {k: serialize_neo4j_val(v) for k, v in val.items()}
    elif isinstance(val, dict):
        return {k: serialize_neo4j_val(v) for k, v in val.items()}
    elif isinstance(val, (list, tuple, set)):
        return [serialize_neo4j_val(x) for x in val]
    return val

def run_query(cypher: str, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """
    Executes a parameterized Cypher query and returns a list of Python dictionaries.
    Ensures safe session lifecycle and serializes all Neo4j types.
    """
    driver = get_driver()
    params = params or {}
    with driver.session() as session:
        result = session.run(cypher, params)
        return [serialize_neo4j_val(dict(record)) for record in result]

def run_write_query(cypher: str, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """Executes a write transaction query."""
    driver = get_driver()
    params = params or {}
    with driver.session() as session:
        def _tx(tx):
            res = tx.run(cypher, params)
            return [serialize_neo4j_val(dict(record)) for record in res]
        return session.execute_write(_tx)

