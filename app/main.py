import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import upload, process, ask, graph, history

app = FastAPI(
    title="MediAssist AI - Hybrid Graph RAG",
    description="FastAPI backend for medical knowledge retrieval and generation.",
    version="1.0.0"
)

# Enable CORS for local development (Streamlit runs on a different port)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register all routers
app.include_router(upload.router, prefix="/api", tags=["Upload"])
app.include_router(process.router, prefix="/api", tags=["Process"])
app.include_router(ask.router, prefix="/api", tags=["Ask"])
app.include_router(graph.router, prefix="/api", tags=["Graph"])
app.include_router(history.router, prefix="/api", tags=["History"])

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.get("/api/stats")
def get_stats():
    from app.api.job_store import get_completed_doc_ids
    from app.graph.neo4j_client import neo4j_client
    
    docs = get_completed_doc_ids()
    
    node_count = 0
    rel_count = 0
    try:
        node_res = neo4j_client.execute_query("MATCH (n) RETURN count(n) AS c")
        if node_res:
            node_count = node_res[0]["c"]
            
        rel_res = neo4j_client.execute_query("MATCH ()-[r]->() RETURN count(r) AS c")
        if rel_res:
            rel_count = rel_res[0]["c"]
    except Exception:
        pass
        
    return {
        "completed_documents": len(docs),
        "graph_nodes": node_count,
        "graph_relations": rel_count
    }
