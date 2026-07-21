import os
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

router = APIRouter()

GRAPH_DIR = os.path.join("data", "graphs")

@router.get("/graph/{query_id}")
async def get_graph(query_id: str):
    """
    Serves the static PyVis HTML graph generated during a specific query.
    Used by Streamlit to iframe the graph.
    """
    # Simple sanitization to prevent directory traversal
    safe_query_id = os.path.basename(query_id)
    file_path = os.path.join(GRAPH_DIR, f"{safe_query_id}.html")
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Graph not found for this query.")
        
    return FileResponse(file_path, media_type="text/html")
