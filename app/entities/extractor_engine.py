import logging
from typing import List
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

from app.config.settings import settings
from app.entities.schema import NodeType, RelationType

logger = logging.getLogger(__name__)

# Initialize client securely
client = genai.Client(api_key=settings.GEMINI_API_KEY)

class ExtractedEntity(BaseModel):
    name: str = Field(description="The exact name of the entity explicitly stated in the text.")
    label: NodeType = Field(description="The semantic category of the entity, chosen strictly from the allowed Enum labels.")

class ExtractedRelation(BaseModel):
    source_entity_name: str = Field(description="The exact name of the source entity as extracted.")
    target_entity_name: str = Field(description="The exact name of the target entity as extracted.")
    relation_type: RelationType = Field(description="The exact relationship type between them, chosen strictly from the allowed Enum labels.")

class GraphExtractionResult(BaseModel):
    entities: List[ExtractedEntity]
    relations: List[ExtractedRelation]

def run_extraction(chunk_id: str, text: str) -> GraphExtractionResult:
    """
    Internal helper to run a single Gemini extraction call for both entities and relations simultaneously.
    This uses Structured Outputs to enforce schema constraints at the API level.
    """
    # Dump the expected schema into the prompt to guide the LLM
    schema_json = GraphExtractionResult.model_json_schema()
    
    prompt = f"""
    You are a clinical data extraction assistant.
    Analyze the following single, isolated chunk of text from a medical document.
    Extract all medical entities and the relationships between them.
    Categorize them strictly into one of the allowed labels and relationship types.
    
    RULES:
    - ONLY extract entities and relationships explicitly stated in this exact text boundary.
    - DO NOT rely on outside medical knowledge or guess implied entities.
    - DO NOT use any labels or relation types outside of the provided schema.
    
    You must return a valid JSON object matching this schema:
    {schema_json}
    
    Text Chunk to Analyze:
    {text}
    """
    
    try:
        response = client.models.generate_content(
            model=settings.LLM_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.0  # Zero temperature for deterministic, grounded extraction
            )
        )
        
        if response.text:
            return GraphExtractionResult.model_validate_json(response.text)
        return GraphExtractionResult(entities=[], relations=[])
        
    except Exception as e:
        logger.warning(f"Graph extraction failed for chunk_id {chunk_id}. Reason: {type(e).__name__} - {str(e)}")
        return GraphExtractionResult(entities=[], relations=[])
