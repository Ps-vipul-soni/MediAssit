import sys
import os
import time
import hashlib

# Add root to python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.ingestion.pdf_loader import load_pdf
from app.ingestion.text_cleaner import clean_text
from app.ingestion.chunker import chunk_pages
from app.vector.embeddings import embed_chunks, embed_text
from app.vector.chroma_store import ChromaStore

def generate_doc_id(filepath: str) -> str:
    """Generate a deterministic doc_id by hashing file contents (matches upload.py approach)."""
    with open(filepath, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]

def process_file(filepath: str, store: ChromaStore):
    print(f"\n--- Processing: {os.path.basename(filepath)} ---")
    doc_id = generate_doc_id(filepath)
        
    print("Loading and cleaning PDF...")
    pages = load_pdf(filepath, doc_id)
    for page in pages:
        page.text = clean_text(page.text)
        
    print("Chunking...")
    chunks = chunk_pages(pages)
    print(f"Generated {len(chunks)} chunks.")
    
    print("Embedding chunks via Gemini...")
    embeddings = embed_chunks(chunks)
    
    print("Persisting to ChromaDB...")
    store.store_chunks(chunks, embeddings)
    
    print("Document successfully indexed!")

if __name__ == "__main__":
    uploads_dir = os.path.join("data", "uploads")
    
    print("=== PHASE 3: VECTOR INDEXING TEST ===")
    
    # 1. Initialize store and process all PDFs
    store = ChromaStore()
    
    for filename in os.listdir(uploads_dir):
        if filename.endswith(".pdf"):
            process_file(os.path.join(uploads_dir, filename), store)
            
    print("\n--- INGESTION COMPLETE ---")
    
    # 2. Simulate restart to prove persistence
    print("\nSimulating application restart...")
    del store
    time.sleep(1)
    
    print("Reloading ChromaStore from disk...")
    fresh_store = ChromaStore()
    count = fresh_store.collection.count()
    print(f"Verified {count} chunks reloaded without recomputing embeddings.")
    
    # 3. Test Similarity Query
    query = "What are the recommended treatments or clinical approaches?"
    print(f"\n--- SIMILARITY QUERY ---")
    print(f"Query: '{query}'")
    
    print("Embedding query...")
    query_emb = embed_text(query)
    
    print("Searching vector store...")
    results = fresh_store.query_similar(query_emb)
    
    for i in range(len(results['ids'][0])):
        print(f"\nResult {i+1}:")
        print(f"Distance (lower is closer): {results['distances'][0][i]}")
        print(f"Metadata: {results['metadatas'][0][i]}")
        content_preview = results['documents'][0][i][:250].encode('ascii', 'replace').decode('ascii')
        print(f"Content: {content_preview}...")
