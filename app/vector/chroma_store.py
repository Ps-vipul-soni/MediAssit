import chromadb
from typing import List, Dict, Any
from app.config.settings import settings
from app.ingestion.chunker import ChunkData

class ChromaStore:
    def __init__(self):
        # Initialize persistent client pulling path from settings
        self.client = chromadb.PersistentClient(path=settings.VECTOR_STORE_PATH)
        
        # Use a single global collection for cross-document querying
        self.collection = self.client.get_or_create_collection(
            name="medical_knowledge",
            metadata={"hnsw:space": "cosine"} # Standard distance metric for dense embeddings
        )
        
    def store_chunks(self, chunks: List[ChunkData], embeddings: List[List[float]]):
        """
        Persists chunks and their embeddings to disk.
        Uses upsert to ensure idempotency.
        """
        if not chunks or not embeddings:
            return
            
        assert len(chunks) == len(embeddings), "Mismatch between chunks and embeddings count."
        
        ids = []
        documents = []
        metadatas = []
        
        # Format data for ChromaDB
        for chunk in chunks:
            ids.append(chunk.metadata.chunk_id)
            documents.append(chunk.text)
            
            # Convert Pydantic metadata to a simple dict for Chroma
            metadatas.append(chunk.metadata.model_dump())
            
        # Upsert into Chroma (overwrites quietly if chunk_id already exists)
        self.collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas
        )

    def query_similar(self, query_embedding: List[float], top_k: int = None, where: dict = None) -> Dict[str, Any]:
        """
        Queries the persisted vector store for the most similar chunks.
        Accepts optional metadata filtering via 'where'.
        """
        if top_k is None:
            top_k = settings.CHROMA_TOP_K
            
        kwargs = {
            "query_embeddings": [query_embedding],
            "n_results": top_k
        }
        if where:
            kwargs["where"] = where
            
        results = self.collection.query(**kwargs)
        
        return results
