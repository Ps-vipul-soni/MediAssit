import os
import fitz
from pydantic import BaseModel

class PageMetadata(BaseModel):
    filename: str
    page_number: int
    doc_id: str

class PageData(BaseModel):
    text: str
    metadata: PageMetadata

def load_pdf(filepath: str, doc_id: str) -> list[PageData]:
    """
    Loads a PDF and extracts text per page using PyMuPDF.
    Returns a list of strictly typed PageData objects.
    """
    filename = os.path.basename(filepath)
    pages = []
    
    # Open the PDF Document
    with fitz.open(filepath) as doc:
        for i, page in enumerate(doc):
            # Extract text in reading order
            # TODO (Phase 9): This basic extraction mangles tabular spatial relationships. 
            # Multi-column tables or grids will be flattened into sequential lines. 
            # Layout-aware extraction will be implemented in Phase 9.
            raw_text = page.get_text("text")
            
            metadata = PageMetadata(
                filename=filename,
                page_number=i + 1,
                doc_id=doc_id
            )
            
            page_data = PageData(text=raw_text, metadata=metadata)
            pages.append(page_data)
            
    return pages
