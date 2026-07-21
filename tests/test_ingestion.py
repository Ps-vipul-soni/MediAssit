import sys
import os
import hashlib

# Add root to python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.ingestion.pdf_loader import load_pdf
from app.ingestion.text_cleaner import clean_text
from app.ingestion.chunker import chunk_pages

def generate_doc_id(filepath: str) -> str:
    """Generate a deterministic doc_id by hashing the file contents (matches upload.py approach)."""
    with open(filepath, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]

def test_pipeline(filepath: str):
    print(f"\n--- Testing Pipeline on: {os.path.basename(filepath)} ---")
    
    # 1. Generate doc_id
    print("Generating doc_id via content hashing...")
    doc_id = generate_doc_id(filepath)
    print(f"Generated doc_id: {doc_id}")
        
    # 2. PDF Loader
    print("Loading PDF...")
    pages = load_pdf(filepath, doc_id)
    print(f"Extracted {len(pages)} pages.")
    
    # 3. Text Cleaner
    print("Cleaning text...")
    for page in pages:
        page.text = clean_text(page.text)
        
    # 4. Chunker
    print("Chunking pages...")
    chunks = chunk_pages(pages)
    print(f"Generated {len(chunks)} overlapping chunks.")
    
    # Show sample output
    if chunks:
        print("\n--- SAMPLE CHUNK (First) ---")
        print(f"Metadata: {chunks[0].metadata.model_dump()}")
        print(f"Content:\n{chunks[0].text[:300]}...")
        
        mid_idx = len(chunks) // 2
        print(f"\n--- SAMPLE CHUNK (Middle - Checking for Table Mangling) ---")
        print(f"Metadata: {chunks[mid_idx].metadata.model_dump()}")
        print(f"Content:\n{chunks[mid_idx].text[:500]}\n...")

if __name__ == "__main__":
    pdf_path = os.path.join("data", "uploads", "File-1.pdf")
    
    print("RUNNING INGESTION PIPELINE TEST:")
    test_pipeline(pdf_path)

