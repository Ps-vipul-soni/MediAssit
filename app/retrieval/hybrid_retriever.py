import logging
from typing import List, Dict, Any
from pydantic import BaseModel

from app.vector.embeddings import embed_text
from app.vector.chroma_store import ChromaStore
from app.config.settings import settings
from app.entities.entity_resolver import EntityResolver
from app.retrieval.question_extractor import extract_question_entities
from app.graph.graph_query import fetch_paths_for_entities, GraphPath

logger = logging.getLogger(__name__)

class HybridRetrievalRawResult(BaseModel):
    vector_chunks: List[Dict[str, Any]]
    graph_paths: List[GraphPath]
    zero_entities_extracted: bool

def gather_hybrid_context(question: str, resolver: EntityResolver) -> HybridRetrievalRawResult:
    """
    Orchestrates parallel/independent retrieval from both Vector and Graph DBs.
    Returns the raw, unfiltered data container to be passed to merge.py.
    """
    logger.info(f"Starting hybrid retrieval for question: '{question}'")
    
    # === PATH 1: VECTOR RETRIEVAL ===
    logger.info("Executing Vector Retrieval pass...")
    vector_store = ChromaStore()
    
    try:
        # embed_text takes a single string and returns a list[float]
        query_emb = embed_text(question)
        if query_emb:
            from app.api.job_store import get_completed_doc_ids
            completed_docs = get_completed_doc_ids()
            
            # If no documents are fully processed yet, skip vector retrieval entirely
            if not completed_docs:
                logger.warning("No COMPLETED documents found in job store. Skipping vector retrieval.")
                vector_results = None
            else:
                # Use Chroma's $in operator to only query chunks from successfully processed docs
                where_filter = {"doc_id": {"$in": completed_docs}}
                vector_results = vector_store.query_similar(query_emb, top_k=5, where=where_filter) 
            
            # Reformat the raw dict from Chroma into a cleaner list of dicts for merge.py
            vector_chunks = []
            if vector_results and vector_results['ids'] and len(vector_results['ids']) > 0:
                for i in range(len(vector_results['ids'][0])):
                    chunk_id = vector_results['ids'][0][i]
                    text = vector_results['documents'][0][i]
                    meta = vector_results['metadatas'][0][i]
                    # Chroma returns distances if requested, usually defaults to True for query()
                    distance = vector_results['distances'][0][i] if 'distances' in vector_results and vector_results['distances'] else 1.0
                    vector_chunks.append({
                        "chunk_id": chunk_id,
                        "text": text,
                        "metadata": meta,
                        "distance": distance
                    })
        else:
            vector_chunks = []
            logger.warning("Failed to generate embedding for question.")
    except Exception as e:
        logger.error(f"Vector retrieval failed: {e}")
        vector_chunks = []
        
    # === PATH 2: GRAPH RETRIEVAL ===
    logger.info("Executing Graph Retrieval pass...")
    try:
        canonical_entities, zero_entities_flag = extract_question_entities(question, resolver)
        graph_paths = fetch_paths_for_entities(canonical_entities)
    except Exception as e:
        logger.error(f"Graph retrieval failed: {e}")
        graph_paths = []
        zero_entities_flag = True
        
    logger.info(f"Retrieval complete. Found {len(vector_chunks)} vector chunks and {len(graph_paths)} graph paths.")
    
    return HybridRetrievalRawResult(
        vector_chunks=vector_chunks,
        graph_paths=graph_paths,
        zero_entities_extracted=zero_entities_flag
    )
