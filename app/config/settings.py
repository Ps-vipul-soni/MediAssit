import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Chunking
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 100
    
    # Retrieval
    CHROMA_TOP_K: int = 8
    
    # Paths
    VECTOR_STORE_PATH: str = os.path.join("data", "vector_store")
    
    # Models
    LLM_MODEL: str = "gemini-3.1-flash-lite"
    EMBEDDING_MODEL: str = "gemini-embedding-2"
    EMBEDDING_DIMENSION: int = 3072
    EMBEDDING_BATCH_SIZE: int = 10
    EMBEDDING_RATE_LIMIT_SLEEP: int = 5
    EMBEDDING_RETRY_BACKOFF: int = 10
    
    # Vector Retrieval Settings
    # Maximum L2 distance for a vector chunk to be considered a 'strong' semantic match.
    # Lower is stricter. 0.45 is a tight bound for Gemini embeddings.
    VECTOR_CONFIDENCE_THRESHOLD: float = 0.45
    
    # Neo4j Settings
    NEO4J_URI: str
    NEO4J_USERNAME: str
    NEO4J_PASSWORD: str
    GRAPH_TRAVERSAL_DEPTH: int = 2
    
    # Gemini Settings
    GEMINI_API_KEY: str
    
    class Config:
        env_file = ".env"

settings = Settings()
