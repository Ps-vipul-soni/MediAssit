import re

def clean_text(text: str) -> str:
    """
    Cleans raw PDF text by fixing hyphenation and normalizing whitespace,
    while strictly avoiding the removal of medical syntax or numbers.
    """
    if not text:
        return ""
        
    # 1. Fix broken hyphenation across line breaks (e.g., "medi-\ncation" -> "medication")
    text = re.sub(r'(\w+)-\n(\w+)', r'\1\2', text)
    
    # 2. Normalize whitespace (Collapse 3+ newlines into 2 newlines for standard paragraph breaks)
    text = re.sub(r'\n{3,}', '\n\n', text)
    
    # 3. Strip leading/trailing whitespace
    text = text.strip()
    
    # Deliberately NOT removing numbers or punctuation to preserve dosages and codes
    
    return text
