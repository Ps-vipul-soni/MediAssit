import sys
import os

# Add the root directory to the python path so we can import from app
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.vector.embeddings import embed_text
from app.graph.neo4j_client import neo4j_client
from google import genai
from app.config.settings import settings

def test_gemini():
    print("--- Testing Gemini Embeddings ---")
    try:
        vector = embed_text("Test medical embedding")
        print(f"SUCCESS: Generated vector of length {len(vector)}")
    except Exception as e:
        print(f"FAILED: Gemini Embedding error: {e}")

    print("\n--- Testing Gemini Generation ---")
    try:
        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        response = client.models.generate_content(
            model=settings.LLM_MODEL,
            contents="Say exactly 'Hello MediAssist'"
        )
        print(f"SUCCESS: Gemini responded: '{response.text.strip()}'")
    except Exception as e:
        print(f"FAILED: Gemini Generation error: {e}")

def test_neo4j():
    print("\n--- Testing Neo4j Aura Connectivity ---")
    try:
        # Write
        print("Writing TestNode...")
        neo4j_client.execute_query("CREATE (n:TestNode {name: 'connectivity_test'})")
        
        # Read
        print("Reading TestNode...")
        records = neo4j_client.execute_query("MATCH (n:TestNode {name: 'connectivity_test'}) RETURN n.name AS name")
        if not records:
            print("FAILED: Could not read the node back.")
            return
        print(f"SUCCESS: Read back node with name: {records[0]['name']}")
        
        # Delete
        print("Deleting TestNode...")
        neo4j_client.execute_query("MATCH (n:TestNode {name: 'connectivity_test'}) DELETE n")
        
        # Confirm Delete
        records_after = neo4j_client.execute_query("MATCH (n:TestNode {name: 'connectivity_test'}) RETURN n")
        if len(records_after) == 0:
            print("SUCCESS: Node successfully deleted.")
        else:
            print("FAILED: Node still exists after deletion.")
            
    except Exception as e:
        print(f"FAILED: Neo4j error: {e}")
    finally:
        neo4j_client.close()

if __name__ == "__main__":
    print("Starting Connectivity Tests...\n")
    test_gemini()
    test_neo4j()
    print("\nTests complete.")
