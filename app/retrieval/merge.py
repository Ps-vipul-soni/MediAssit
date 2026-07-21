import logging
from typing import List, Dict, Any
from pydantic import BaseModel, Field

from app.retrieval.hybrid_retriever import HybridRetrievalRawResult
from app.graph.graph_query import GraphPath
from app.entities.entity_resolver import EntityResolver

logger = logging.getLogger(__name__)

class DroppedPath(BaseModel):
    path: GraphPath
    reason: str

class MergedContext(BaseModel):
    vector_chunks: List[Dict[str, Any]]
    corroborated_graph_paths: List[GraphPath]
    dropped_paths: List[DroppedPath]
    abstention_trigger: bool = Field(description="If True, indicates absolute lack of coverage (no vector hits, no valid graph paths).")

def merge_results(raw_result: HybridRetrievalRawResult, resolver: EntityResolver) -> MergedContext:
    """
    Applies the vector-corroboration rule to the raw hybrid retrieval results.
    Returns the merged context, or triggers the abstention signal if coverage is zero.
    """
    # 0. Pre-filter vector chunks by distance threshold to drop completely irrelevant hits
    from app.config.settings import settings
    valid_vector_chunks = []
    for chunk in raw_result.vector_chunks:
        dist = chunk.get("distance", 999.0)
        if dist < settings.VECTOR_CONFIDENCE_THRESHOLD:
            valid_vector_chunks.append(chunk)
            
    vector_chunks = valid_vector_chunks
    graph_paths = raw_result.graph_paths
    
    corroborated_paths = []
    dropped_paths = []
    
    # 1. Edge Case: No vector hits at all (or all hits were too weak to pass the threshold)
    if not vector_chunks:
        logger.warning("Vector search returned 0 chunks. Dropping all graph paths due to lack of corroboration base.")
        for path in graph_paths:
            dropped_paths.append(DroppedPath(path=path, reason="No vector chunks retrieved for corroboration"))
    else:
        # 2. Corroboration Logic
        # Combine all vector chunk texts into one massive lowercase string for fast substring searching
        combined_vector_text = " ".join([chunk["text"].lower() for chunk in vector_chunks])
        
        for path in graph_paths:
            is_corroborated = False
            missing_nodes = []
            
            for canonical_node in path.nodes:
                # Get the canonical name and any known raw synonyms for a robust string check
                search_terms = [canonical_node.lower()]
                search_terms.extend([syn.lower() for syn in resolver.get_synonyms_for_canonical(canonical_node)])
                
                # Check if ANY of the search terms exist in the combined vector text
                node_found = any(term in combined_vector_text for term in search_terms)
                
                if node_found:
                    is_corroborated = True
                    break # Only one node in the path needs to be corroborated to keep the path
                else:
                    missing_nodes.append(canonical_node)
                    
            if is_corroborated:
                corroborated_paths.append(path)
            else:
                reason = f"No vector corroboration for nodes: [{', '.join(missing_nodes)}]"
                dropped_paths.append(DroppedPath(path=path, reason=reason))
                logger.debug(f"Dropped path: {path.string_representation} | Reason: {reason}")
                
    # 3. Abstention Trigger Logic
    # Triggered ONLY if we have absolutely nothing usable from either modality
    abstention_trigger = False
    if len(vector_chunks) == 0 and len(corroborated_paths) == 0:
        abstention_trigger = True
        
    if abstention_trigger:
        logger.warning("ABSTENTION TRIGGERED: No supporting evidence found in graph or vector stores.")
        
    return MergedContext(
        vector_chunks=vector_chunks,
        corroborated_graph_paths=corroborated_paths,
        dropped_paths=dropped_paths,
        abstention_trigger=abstention_trigger
    )
