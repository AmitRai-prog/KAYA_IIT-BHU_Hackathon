import os
import sys
from dotenv import load_dotenv
from neo4j import GraphDatabase

def main():
    load_dotenv()
    uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    user = os.getenv("NEO4J_USER", "neo4j")
    password = os.getenv("NEO4J_PASSWORD", "hackathon_secret_pass")

    print(f"Connecting to Neo4j at {uri} as {user}...")
    try:
        driver = GraphDatabase.driver(uri, auth=(user, password))
        with driver.session() as session:
            result = session.run("RETURN 1 AS result")
            record = result.single()
            val = record["result"]
            print(f"SUCCESS: Successfully connected to Neo4j and executed 'RETURN 1'. Result = {val}")
        driver.close()
        return 0
    except Exception as e:
        print(f"FAILED: Connection failed: {e}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
