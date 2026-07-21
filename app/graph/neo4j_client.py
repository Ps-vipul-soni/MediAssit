from neo4j import GraphDatabase
from app.config.settings import settings

class Neo4jClient:
    def __init__(self, uri, user, password):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        if self.driver is not None:
            self.driver.close()

    def execute_query(self, query: str, parameters: dict = None):
        """
        Executes a Cypher query (read or write) and returns the records.
        """
        parameters = parameters or {}
        with self.driver.session() as session:
            result = session.run(query, parameters)
            # Fetch all records into memory before the session closes
            return [record for record in result]

# Expose a singleton instance initialized with the environment config
neo4j_client = Neo4jClient(
    settings.NEO4J_URI, 
    settings.NEO4J_USERNAME, 
    settings.NEO4J_PASSWORD
)
