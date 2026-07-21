import logging
from typing import List, Tuple
from app.entities.extractor_engine import run_extraction, ExtractedEntity
from app.entities.entity_extractor import process_entities
from app.entities.entity_resolver import EntityResolver

logger = logging.getLogger(__name__)

def extract_question_entities(question: str, resolver: EntityResolver) -> Tuple[List[ExtractedEntity], bool]:
    """
    Extracts and canonicalizes medical entities from a user's question.
    Returns a tuple of (canonical_entities, zero_entities_extracted_flag).
    """
    logger.info("Extracting graph seed entities from question...")
    
    # 1. Run extraction engine (using "question" as a mock chunk_id)
    result = run_extraction(chunk_id="question", text=question)
    
    # 2. Validate basic entity structure
    valid_entities = process_entities("question", result.entities)
    
    # 3. Canonicalize against the synonym map
    canonical_entities = [resolver.resolve_entity(e) for e in valid_entities]
    
    zero_entities_extracted = len(canonical_entities) == 0
    
    if zero_entities_extracted:
        logger.info("No medical schema entities found in question. Zero graph seeds.")
    else:
        seed_names = [e.name for e in canonical_entities]
        logger.info(f"Question resolved to {len(canonical_entities)} graph seeds: {seed_names}")
        
    return canonical_entities, zero_entities_extracted
