import sqlite3
import os
import uuid
import logging
from enum import Enum

logger = logging.getLogger(__name__)

DB_PATH = os.path.join("data", "jobs.db")

class JobStatus(str, Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    INCOMPLETE = "INCOMPLETE"  # For jobs that hit unrecoverable API limits, keeping partial data invisible

def init_db():
    """Initialize the SQLite jobs database."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                job_id TEXT PRIMARY KEY,
                doc_id TEXT,
                filename TEXT,
                status TEXT,
                error_message TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
def create_job(doc_id: str, filename: str) -> str:
    """Creates a new PENDING job and returns its unique job_id."""
    job_id = str(uuid.uuid4())
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            INSERT INTO jobs (job_id, doc_id, filename, status, updated_at)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, (job_id, doc_id, filename, JobStatus.PENDING.value))
    return job_id

def update_job_status(job_id: str, status: JobStatus, error_message: str = None):
    """Updates an existing job's status."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            UPDATE jobs SET
                status = ?,
                error_message = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE job_id = ?
        """, (status.value, error_message, job_id))

def get_job(job_id: str) -> dict:
    """Retrieve a job by job_id."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute("SELECT * FROM jobs WHERE job_id = ?", (job_id,))
        row = cur.fetchone()
        if row:
            return dict(row)
        return None

def get_latest_job_for_doc(doc_id: str) -> dict:
    """Retrieve the most recent job for a specific doc_id."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute("SELECT * FROM jobs WHERE doc_id = ? ORDER BY updated_at DESC LIMIT 1", (doc_id,))
        row = cur.fetchone()
        if row:
            return dict(row)
        return None

def get_completed_doc_ids() -> list[str]:
    """Retrieve a list of doc_ids that successfully completed processing."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute("SELECT DISTINCT doc_id FROM jobs WHERE status = ?", (JobStatus.COMPLETED.value,))
        return [row[0] for row in cur.fetchall()]
