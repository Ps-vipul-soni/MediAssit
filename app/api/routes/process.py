import os
import logging
from fastapi import APIRouter, BackgroundTasks, HTTPException, status
from pydantic import BaseModel
from app.api.job_store import get_job, update_job_status, JobStatus
from app.ingestion.pdf_loader import load_pdf
from app.ingestion.text_cleaner import clean_text
from app.ingestion.chunker import chunk_pages
from app.vector.chroma_store import ChromaStore
from app.config.settings import settings

router = APIRouter()
logger = logging.getLogger(__name__)

class ProcessRequest(BaseModel):
    job_id: str

def run_ingestion_pipeline(job_id: str, doc_id: str):
    """
    The background task that executes the entire heavy ingestion pipeline.
    Updates the SQLite job store upon completion or failure.
    """
    try:
        update_job_status(job_id, JobStatus.PROCESSING)
        
        file_path = os.path.join("data", "uploads", f"{doc_id}.pdf")
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PDF file for doc_id {doc_id} not found.")
            
        logger.info(f"Job {job_id}: Starting processing for {doc_id}...")
        
        # 1. Process PDF (Text extraction & chunking)
        pages = load_pdf(file_path, doc_id)
        
        # Clean text
        for page in pages:
            page.text = clean_text(page.text)
            
        chunks = chunk_pages(pages)
        
        if not chunks:
            raise ValueError("No text could be extracted from the PDF.")
            
        # 2. Vector Store Ingestion (Phase 2)
        vector_store = ChromaStore()
        
        # We need to embed the chunks first
        from app.vector.embeddings import embed_chunks
        embeddings = embed_chunks(chunks)
        
        vector_store.store_chunks(chunks, embeddings)
        
        # 3. Graph Store Ingestion (Phase 3 & 4)
        from app.entities.extractor_engine import run_extraction
        from app.entities.entity_extractor import process_entities
        from app.entities.relation_extractor import process_relations
        from app.entities.entity_resolver import EntityResolver
        from app.graph.graph_builder import build_graph
        import time
        
        resolver = EntityResolver()
        
        for chunk in chunks:
            # Respect rate limit
            time.sleep(settings.EMBEDDING_RATE_LIMIT_SLEEP)
            
            result = run_extraction(chunk.metadata.chunk_id, chunk.text)
            valid_entities = process_entities(chunk.metadata.chunk_id, result.entities)
            canonical_entities = [resolver.resolve_entity(e) for e in valid_entities]
            valid_relations = process_relations(chunk.metadata.chunk_id, chunk.text, result.relations, valid_entities, resolver)
            
            build_graph(chunk.metadata.chunk_id, doc_id, chunk.metadata.page_number, chunk.text, canonical_entities, valid_relations)
        
        # Success!
        update_job_status(job_id, JobStatus.COMPLETED)
        logger.info(f"Job {job_id}: Processing complete.")
        
    except Exception as e:
        logger.exception(f"Job {job_id} failed:")
        # Mark as INCOMPLETE so the retrieval pipeline ignores any partial chunks
        update_job_status(job_id, JobStatus.INCOMPLETE, error_message=str(e))

@router.post("/process")
async def process_document(request: ProcessRequest, background_tasks: BackgroundTasks):
    """
    Triggers the background ingestion pipeline for a given job_id.
    Validates state to ensure idempotency.
    """
    job = get_job(request.job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
        
    current_status = job["status"]
    
    if current_status == JobStatus.PROCESSING.value:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Job is already processing.")
        
    if current_status == JobStatus.COMPLETED.value:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Job has already completed successfully.")
        
    # If PENDING, FAILED, or INCOMPLETE, we can start (or retry) the job
    background_tasks.add_task(run_ingestion_pipeline, request.job_id, job["doc_id"])
    
    return {
        "job_id": request.job_id,
        "doc_id": job["doc_id"],
        "status": JobStatus.PROCESSING.value,
        "message": "Processing started in the background."
    }

@router.get("/status/{job_id}")
async def get_processing_status(job_id: str):
    """
    Pollable endpoint for the UI to track job progress.
    """
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
        
    return {
        "job_id": job["job_id"],
        "doc_id": job["doc_id"],
        "filename": job["filename"],
        "status": job["status"],
        "error_message": job["error_message"],
        "updated_at": job["updated_at"]
    }
