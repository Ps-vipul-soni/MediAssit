import hashlib
from typing import List
from pydantic import BaseModel
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config.settings import settings
from app.ingestion.pdf_loader import PageData

class ChunkMetadata(BaseModel):
    filename: str
    page_number: int
    section_title: str
    doc_id: str
    chunk_id: str

class ChunkData(BaseModel):
    text: str
    metadata: ChunkMetadata

def _extract_section_title(text: str) -> str:
    """
    Heuristic to guess section title from the first line of the chunk.
    If the first line is short and uppercase/titlecase, we assume it's a header.
    """
    lines = text.strip().split('\n')
    if not lines:
        return "General"
    
    first_line = lines[0].strip()
    # If the first line is under 10 words and stands out visually
    if len(first_line.split()) < 10 and (first_line.isupper() or first_line.istitle()):
        return first_line
    return "General"

def chunk_pages(pages: List[PageData]) -> List[ChunkData]:
    """
    Splits pages into overlapping chunks using character-based splitting 
    to preserve sentence boundaries, pulling limits from settings.
    """
    # Using 4 chars ≈ 1 token as a standard proxy for LLM token limits
    char_chunk_size = settings.CHUNK_SIZE * 4
    char_overlap = settings.CHUNK_OVERLAP * 4
    
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=char_chunk_size,
        chunk_overlap=char_overlap,
        separators=["\n\n", "\n", ".", " ", ""]
    )
    
    chunks = []
    chunk_index = 0
    
    for page in pages:
        text_chunks = splitter.split_text(page.text)
        
        for text_chunk in text_chunks:
            # Generate deterministic chunk ID
            chunk_hash = hashlib.sha256(f"{page.metadata.doc_id}_{chunk_index}".encode()).hexdigest()[:12]
            
            section_title = _extract_section_title(text_chunk)
            
            metadata = ChunkMetadata(
                filename=page.metadata.filename,
                page_number=page.metadata.page_number,
                section_title=section_title,
                doc_id=page.metadata.doc_id,
                chunk_id=chunk_hash
            )
            
            chunks.append(ChunkData(text=text_chunk, metadata=metadata))
            chunk_index += 1
            
    return chunks
