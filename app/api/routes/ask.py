import os
import logging
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from app.entities.entity_resolver import EntityResolver
from app.retrieval.hybrid_retriever import gather_hybrid_context
from app.generation.gemini_client import generate_final_answer
from app.viz.pyvis_renderer import render_corroborated_graph
from app.api.history_store import add_history, init_history_db, update_history_graph_url

router = APIRouter()
logger = logging.getLogger(__name__)

GRAPH_DIR = os.path.join("data", "graphs")

@router.on_event("startup")
def startup_event():
    init_history_db()
    os.makedirs(GRAPH_DIR, exist_ok=True)

class AskRequest(BaseModel):
    question: str

class AskResponse(BaseModel):
    query_id: str
    answer: str
    confidence: str
    graph_url: Optional[str] = None
    vector_chunks_used: int
    graph_paths_used: int

@router.post("/ask", response_model=AskResponse)
async def ask_question(request: AskRequest):
    """
    Processes a user question through the complete RAG pipeline.
    1. Extracts entities & vectors (Phase 5)
    2. Generates grounded answer + confidence (Phase 6)
    3. Renders subgraph (Phase 7)
    4. Saves to session history.
    """
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
        
    logger.info(f"Received question: {question}")
    
    # 1. Retrieval
    resolver = EntityResolver()
    raw_results = gather_hybrid_context(question, resolver)
    
    from app.retrieval.merge import merge_results
    merged_context = merge_results(raw_results, resolver)
    
    from app.retrieval.confidence import calculate_confidence
    confidence_obj = calculate_confidence(merged_context)
    confidence_str = confidence_obj.level.value if confidence_obj else "NONE"
    
    # 2. Generation (Includes Abstention Logic inside generate_final_answer)
    answer_text = generate_final_answer(question, merged_context, confidence_obj)
    
    # 3. History Storage (done first so we can use the same query_id for the graph file)
    graph_url = None
    query_id = add_history(
        question=question, 
        answer=answer_text, 
        confidence=confidence_str, 
        graph_url=graph_url
    )
    
    # 4. Visualization (Render graph if paths exist, using the same query_id)
    if merged_context.corroborated_graph_paths:
        output_file = os.path.join(GRAPH_DIR, f"{query_id}.html")
        rendered_path = render_corroborated_graph(merged_context, output_file)
        if rendered_path:
            graph_url = f"/api/graph/{query_id}"
            update_history_graph_url(query_id, graph_url)
    
    return AskResponse(
        query_id=query_id,
        answer=answer_text,
        confidence=confidence_str,
        graph_url=graph_url,
        vector_chunks_used=len(merged_context.vector_chunks),
        graph_paths_used=len(merged_context.corroborated_graph_paths)
    )

