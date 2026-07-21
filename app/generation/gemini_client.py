import logging
from google import genai
from app.config.settings import settings
from app.retrieval.merge import MergedContext
from app.retrieval.confidence import ConfidenceScore, ConfidenceLevel
from app.generation.prompt_builder import build_prompt, generate_citation_footer

logger = logging.getLogger(__name__)

# Initialize the Gemini client securely
client = genai.Client(api_key=settings.GEMINI_API_KEY)

ABSTENTION_MESSAGE = "I cannot answer this based on the provided documents."

def generate_final_answer(question: str, merged_context: MergedContext, confidence: ConfidenceScore) -> str:
    """
    Executes the hard abstention gate, calls Gemini for grounded generation,
    and deterministically appends citations and confidence labels.
    """
    # 1. THE HARD GATE (Primary Safety Check)
    if merged_context.abstention_trigger:
        logger.info("Hard gate triggered. Bypassing LLM generation.")
        return f"{ABSTENTION_MESSAGE}\n\n---\n**System Metadata & Citations**\n**Confidence:** UNKNOWN (Zero coverage)"
        
    # 2. BUILD PROMPT
    prompt = build_prompt(question, merged_context)
    
    # 3. CALL GEMINI
    logger.info("Calling Gemini API for grounded generation...")
    import time
    
    retries = 0
    llm_text = ""
    while retries < 5:
        try:
            response = client.models.generate_content(
                model="gemini-3.1-flash-lite", # The standard model for this project's infrastructure
                contents=prompt,
            )
            llm_text = response.text.strip()
            time.sleep(2) # Prevent rate limiting
            break
        except Exception as e:
            if "429" in str(e) or "quota" in str(e).lower() or "503" in str(e):
                logger.warning(f"Rate limited or unavailable, sleeping 65s. {e}")
                time.sleep(65)
                retries += 1
            else:
                logger.error(f"Gemini API call failed during generation: {e}")
                return f"System Error: Generation Failed. {e}\n\n---\n**Confidence:** UNKNOWN (API Error)"
                
    if not llm_text:
        return f"System Error: Generation Failed after retries.\n\n---\n**Confidence:** UNKNOWN (API Error)"
        
    # 4. SECONDARY ABSTENTION CHECK (The LLM read the context and found it insufficient)
    if "[ABSTAIN]" in llm_text:
        logger.info("LLM secondary abstention triggered. The retrieved chunks did not contain the answer.")
        llm_text = ABSTENTION_MESSAGE
        confidence = ConfidenceScore(level=ConfidenceLevel.UNKNOWN, reasoning="LLM found retrieved context insufficient")
        
    # 5. DETERMINISTIC ASSEMBLY
    citation_footer = generate_citation_footer(merged_context, confidence)
    final_output = f"{llm_text}\n{citation_footer}"
    
    return final_output
