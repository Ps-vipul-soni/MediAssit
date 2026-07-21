import os
import hashlib
from fastapi import APIRouter, UploadFile, File, HTTPException, status
from app.api.job_store import create_job, get_latest_job_for_doc, JobStatus, init_db

router = APIRouter()

UPLOAD_DIR = os.path.join("data", "uploads")

@router.on_event("startup")
def startup_event():
    init_db()
    os.makedirs(UPLOAD_DIR, exist_ok=True)

def generate_doc_id(file_contents: bytes) -> str:
    """Generate a deterministic ID based on file contents."""
    return hashlib.sha256(file_contents).hexdigest()[:16]

@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    """
    Accepts a PDF upload, generates a deterministic doc_id based on file contents,
    checks for duplicates, saves the file to disk, and registers a PENDING job.
    Does NOT start the heavy ingestion process.
    """
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
        
    contents = await file.read()
    
    # Calculate deterministic doc_id
    doc_id = generate_doc_id(contents)
    
    # Duplicate check via the job database (latest job for this doc)
    existing_job = get_latest_job_for_doc(doc_id)
    if existing_job:
        if existing_job["status"] == JobStatus.PROCESSING.value:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Document is currently processing.")
        elif existing_job["status"] == JobStatus.COMPLETED.value:
            return {
                "doc_id": doc_id,
                "job_id": existing_job["job_id"],
                "status": JobStatus.COMPLETED.value,
                "message": "Document already exists and was successfully processed."
            }
        # If FAILED or INCOMPLETE, we will overwrite the file and create a new PENDING job
        
    # Save the file to disk
    file_path = os.path.join(UPLOAD_DIR, f"{doc_id}.pdf")
    with open(file_path, "wb") as f:
        f.write(contents)
        
    # Register the new job
    job_id = create_job(doc_id=doc_id, filename=file.filename)
    
    return {
        "doc_id": doc_id,
        "job_id": job_id,
        "status": JobStatus.PENDING.value,
        "message": "File uploaded successfully. Ready for processing."
    }
