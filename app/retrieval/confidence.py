import logging
from enum import Enum
from pydantic import BaseModel
from app.retrieval.merge import MergedContext
from app.config.settings import settings

logger = logging.getLogger(__name__)

class ConfidenceLevel(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    UNKNOWN = "UNKNOWN"

class ConfidenceScore(BaseModel):
    level: ConfidenceLevel
    reasoning: str

def calculate_confidence(merged_context: MergedContext) -> ConfidenceScore:
    """
    Calculates a defensible High/Medium/Low confidence label based on:
    1. Strong vector hit (distance < threshold)
    2. Presence of vector-corroborated graph paths
    3. Multi-document agreement
    """
    if merged_context.abstention_trigger:
        logger.info("Abstention trigger active. Bypassing confidence calculation.")
        return ConfidenceScore(level=ConfidenceLevel.UNKNOWN, reasoning="Abstention triggered due to zero coverage.")

    points = 0
    reasoning_parts = []

    # 1. Strong Vector Hit
    if merged_context.vector_chunks:
        # Chroma returns chunks sorted by distance (lowest first)
        top_distance = merged_context.vector_chunks[0].get("distance", 999.0)
        if top_distance < settings.VECTOR_CONFIDENCE_THRESHOLD:
            points += 1
            reasoning_parts.append(f"Strong vector hit (distance {top_distance:.2f} < {settings.VECTOR_CONFIDENCE_THRESHOLD})")
        else:
            reasoning_parts.append(f"Weak vector hit (distance {top_distance:.2f} >= {settings.VECTOR_CONFIDENCE_THRESHOLD})")
    else:
        reasoning_parts.append("No vector chunks retrieved")

    # 2. Graph Corroboration
    if merged_context.corroborated_graph_paths:
        points += 1
        reasoning_parts.append(f"Found {len(merged_context.corroborated_graph_paths)} vector-corroborated graph paths")
    else:
        reasoning_parts.append("No corroborated graph paths")

    # 3. Multi-Document Agreement
    unique_docs = set()
    for chunk in merged_context.vector_chunks:
        doc_id = chunk["metadata"].get("doc_id")
        if doc_id:
            unique_docs.add(doc_id)
            
    for path in merged_context.corroborated_graph_paths:
        unique_docs.update(path.source_doc_ids)

    if len(unique_docs) > 1:
        points += 1
        reasoning_parts.append(f"Supported by multiple independent documents ({len(unique_docs)})")
    else:
        reasoning_parts.append("Supported by a single document")

    # Determine Label
    if points == 3:
        level = ConfidenceLevel.HIGH
    elif points == 2:
        level = ConfidenceLevel.MEDIUM
    else:
        level = ConfidenceLevel.LOW

    final_reasoning = " | ".join(reasoning_parts)
    logger.info(f"Confidence calculated as {level.value} ({points}/3 points): {final_reasoning}")
    
    return ConfidenceScore(level=level, reasoning=final_reasoning)
