from fastapi import APIRouter
from app.api.history_store import get_all_history
from typing import List, Optional
from pydantic import BaseModel

router = APIRouter()

class HistoryItem(BaseModel):
    query_id: str
    question: str
    answer: str
    confidence: str
    graph_url: Optional[str]
    timestamp: str

@router.get("/history", response_model=List[HistoryItem])
async def get_history():
    """
    Retrieves all past Q&A interactions for the current session.
    """
    rows = get_all_history()
    
    history_items = []
    for row in rows:
        history_items.append(HistoryItem(
            query_id=row["query_id"],
            question=row["question"],
            answer=row["answer"],
            confidence=row["confidence"],
            graph_url=row["graph_url"],
            timestamp=row["timestamp"]
        ))
        
    return history_items
