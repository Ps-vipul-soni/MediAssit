import sys
import os
import time
import hashlib

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.ingestion.pdf_loader import load_pdf
from app.ingestion.text_cleaner import clean_text
from app.ingestion.chunker import chunk_pages
from app.entities.extractor_engine import run_extraction
from app.entities.entity_extractor import process_entities
from app.entities.relation_extractor import process_relations
from app.entities.entity_resolver import EntityResolver
from app.graph.graph_builder import build_graph

def generate_doc_id(filepath: str) -> str:
    """Generate a deterministic doc_id by hashing file contents (matches upload.py approach)."""
    with open(filepath, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]

def test_extraction_pipeline():
    print("=== PHASE 4: ENTITY & GRAPH EXTRACTION TEST ===")
    
    # 1. Load sample file
    filepath = os.path.join("data", "uploads", "File-1.pdf")
    if not os.path.exists(filepath):
        print(f"Test file not found: {filepath}")
        return
        
    doc_id = generate_doc_id(filepath)
    print(f"Loading {filepath}...")
    pages = load_pdf(filepath, doc_id)
    
    for page in pages:
        page.text = clean_text(page.text)
        
    # Chunking
    chunks = chunk_pages(pages)
    
    # Take a small subset for testing so we don't blow the API quota or wait 30 mins
    # We will process just the first 3 chunks.
    test_chunks = chunks[:3]
    print(f"\nRunning extraction on {len(test_chunks)} sample chunks...")
    
    resolver = EntityResolver()
    
    total_entities = 0
    total_relations = 0
    
    for chunk in test_chunks:
        print(f"\n-- Processing Chunk {chunk.metadata.chunk_id} --")
        
        # 2. Extract
        result = run_extraction(chunk.metadata.chunk_id, chunk.text)
        
        # 3. Process & Validate Entities
        valid_entities = process_entities(chunk.metadata.chunk_id, result.entities)
        
        # Resolve entities to canonical names (keep a copy of the canonicalized entities for graph builder)
        canonical_entities = [resolver.resolve_entity(e) for e in valid_entities]
        
        print(f"Extracted {len(canonical_entities)} valid canonical entities:")
        for e in canonical_entities:
            print(f"  - [{e.label.value}] {e.name}")
            
        # 4. Process & Validate Relations (Co-occurrence + Canonicalization)
        valid_relations = process_relations(chunk.metadata.chunk_id, chunk.text, result.relations, valid_entities, resolver)
        
        print(f"Extracted {len(valid_relations)} valid canonical relations:")
        for r in valid_relations:
            print(f"  - {r.source_entity_name} -> [{r.relation_type.value}] -> {r.target_entity_name}")
            
        # 5. Build Graph
        print("Writing to Neo4j...")
        build_graph(chunk.metadata.chunk_id, doc_id, chunk.metadata.page_number, chunk.text, canonical_entities, valid_relations)
        
        total_entities += len(canonical_entities)
        total_relations += len(valid_relations)
        
        # Respect free-tier rate limit (15 RPM)
        time.sleep(5)
        
    print(f"\n--- EXTRACTION COMPLETE ---")
    print(f"Total Canonical Entities: {total_entities}")
    print(f"Total Canonical Relations: {total_relations}")
    print("Check Neo4j Aura to verify the graph structure!")

if __name__ == "__main__":
    test_extraction_pipeline()
