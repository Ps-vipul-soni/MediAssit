import logging
from typing import List
from app.entities.extractor_engine import ExtractedEntity

logger = logging.getLogger(__name__)

def process_entities(chunk_id: str, raw_entities: List[ExtractedEntity]) -> List[ExtractedEntity]:
    """
    Validates and processes entities extracted by the shared LLM engine.
    Filters out any malformed data without coercing it.
    """
    valid_entities = []
    
    for entity in raw_entities:
        if not entity.name or not entity.name.strip():
            logger.warning(f"Extraction warning [chunk {chunk_id}]: Ignored entity with empty name.")
            continue
            
        valid_entities.append(entity)
        
    return valid_entities
