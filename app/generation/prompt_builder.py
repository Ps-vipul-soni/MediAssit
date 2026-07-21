import logging
from app.retrieval.merge import MergedContext
from app.retrieval.confidence import ConfidenceScore

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a strictly constrained Medical Knowledge AI answering questions for healthcare professionals.
You must formulate your answer using ONLY the data within the <CONTEXT> block provided below. 
You are strictly forbidden from incorporating any outside medical knowledge or assumptions. 
Omit any information, details, or claims that cannot be directly supported by the supplied context.
Focus purely on answering the question accurately and concisely based on the text.
Do not generate citations or references; they will be attached automatically by the system.
If the provided context does not contain enough information to answer the question, your output must be exactly the single word: [ABSTAIN].
"""

def format_context_block(merged_context: MergedContext) -> str:
    """
    Formats the vector chunks into a clean XML-like text block for the LLM to read.
    """
    context_parts = []
    
    # Format Vector Chunks
    if merged_context.vector_chunks:
        context_parts.append("<VECTOR_CHUNKS>")
        for i, chunk in enumerate(merged_context.vector_chunks):
            text = chunk.get("text", "").strip()
            if text:
                context_parts.append(f"--- Chunk {i+1} ---\n{text}")
        context_parts.append("</VECTOR_CHUNKS>")
        
    return "\n\n".join(context_parts)

def build_prompt(question: str, merged_context: MergedContext) -> str:
    """
    Builds the final prompt string to send to the LLM.
    """
    context_str = format_context_block(merged_context)
    
    prompt = f"""{SYSTEM_PROMPT}

<CONTEXT>
{context_str}
</CONTEXT>

<QUESTION>
{question}
</QUESTION>

Answer:"""
    return prompt

def generate_citation_footer(merged_context: MergedContext, confidence: ConfidenceScore) -> str:
    """
    Deterministically generates the citation and confidence footer to append to the LLM's answer.
    """
    footer_parts = ["\n\n---\n**System Metadata & Citations**"]
    
    # 1. Confidence Label
    footer_parts.append(f"**Confidence:** {confidence.level.value} ({confidence.reasoning})")
    
    # 2. Graph Paths
    if merged_context.corroborated_graph_paths:
        footer_parts.append("\n**Corroborated Logical Paths:**")
        for path in merged_context.corroborated_graph_paths:
            footer_parts.append(f"- {path.string_representation}")
            
    # 3. Source Documents
    unique_docs = set()
    for chunk in merged_context.vector_chunks:
        doc_id = chunk.get("metadata", {}).get("doc_id")
        if doc_id:
            unique_docs.add(doc_id)
            
    if unique_docs:
        footer_parts.append("\n**Source Documents Consulted:**")
        for doc in sorted(unique_docs):
            footer_parts.append(f"- {doc}")
            
    return "\n".join(footer_parts)
