import sqlite3
import os
import uuid
import logging

logger = logging.getLogger(__name__)

DB_PATH = os.path.join("data", "history.db")

def init_history_db():
    """Initialize the SQLite history database."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS history (
                query_id TEXT PRIMARY KEY,
                question TEXT,
                answer TEXT,
                confidence TEXT,
                graph_url TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

def add_history(question: str, answer: str, confidence: str, graph_url: str = None) -> str:
    """Adds a Q&A interaction to history and returns the generated query_id."""
    query_id = str(uuid.uuid4())
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            INSERT INTO history (query_id, question, answer, confidence, graph_url, timestamp)
            VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, (query_id, question, answer, confidence, graph_url))
    return query_id

def update_history_graph_url(query_id: str, graph_url: str):
    """Updates the graph_url for an existing history interaction."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            UPDATE history SET graph_url = ? WHERE query_id = ?
        """, (graph_url, query_id))

def get_all_history() -> list[dict]:
    """Retrieves all history interactions, ordered by oldest first."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute("SELECT * FROM history ORDER BY timestamp ASC")
        return [dict(row) for row in cur.fetchall()]
