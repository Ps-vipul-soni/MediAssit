import logging
from typing import List
from app.entities.extractor_engine import ExtractedRelation, ExtractedEntity
from app.entities.entity_resolver import EntityResolver

logger = logging.getLogger(__name__)

def process_relations(chunk_id: str, text: str, raw_relations: List[ExtractedRelation], raw_entities: List[ExtractedEntity], resolver: EntityResolver) -> List[ExtractedRelation]:
    """
    Validates relationships extracted by the shared LLM engine.
    1. Checks if the entities were actually extracted in the entity pass.
    2. Enforces the strict co-occurrence check (both raw names must exist in the raw text).
    3. Resolves the source and target names to their canonical forms for Neo4j.
    """
    valid_raw_names = {e.name for e in raw_entities}
    valid_relations = []
    text_lower = text.lower()
    
    for rel in raw_relations:
        # 1. Cross-validation
        if rel.source_entity_name not in valid_raw_names or rel.target_entity_name not in valid_raw_names:
            logger.warning(
                f"Extraction warning [chunk {chunk_id}]: Rejected relation "
                f"'{rel.source_entity_name}' -> {rel.relation_type.value} -> '{rel.target_entity_name}'. "
                f"Entity missing from valid list."
            )
            continue
            
        # 2. Co-occurrence Check (Guards against parametric memory hallucination)
        if rel.source_entity_name.lower() not in text_lower or rel.target_entity_name.lower() not in text_lower:
            logger.warning(
                f"Co-occurrence verification failed [chunk {chunk_id}]: Dropped edge "
                f"'{rel.source_entity_name}' -> '{rel.target_entity_name}'. Entities not found in raw text."
            )
            continue
            
        # 3. Canonicalize for Neo4j
        rel.source_entity_name = resolver.resolve(rel.source_entity_name)
        rel.target_entity_name = resolver.resolve(rel.target_entity_name)
        
        valid_relations.append(rel)
        
    return valid_relations
