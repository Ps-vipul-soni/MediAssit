import json
from app.entities.entity_resolver import EntityResolver
from app.retrieval.question_extractor import extract_question_entities
from app.retrieval.hybrid_retriever import gather_hybrid_context
from app.retrieval.merge import merge_results
from app.retrieval.confidence import calculate_confidence
from app.generation.gemini_client import generate_final_answer

questions = [
    # (A) Complex
    {"q": "Which vaccine is recommended for Dengue, what is its trade name, and for which age range is it indicated?", "type": "Complex", "expected": "Answered"},
    {"q": "How many doses of the RV5 Rotavirus vaccine are required compared to RV1?", "type": "Complex", "expected": "Answered"},
    {"q": "Are there combination vaccines that include DTaP, hepatitis B, and inactivated poliovirus? What is the trade name?", "type": "Complex", "expected": "Answered"},
    {"q": "If a child's immunization history is incomplete or they start late, should I restart the vaccine series from the beginning?", "type": "Complex", "expected": "Answered"},
    
    # (B) Simple
    {"q": "What is the trade name for the Respiratory syncytial virus monoclonal antibody?", "type": "Simple", "expected": "Answered"},
    {"q": "What does the abbreviation DTaP stand for?", "type": "Simple", "expected": "Answered"},
    {"q": "What is the trade name for the Mpox vaccine?", "type": "Simple", "expected": "Answered"},
    {"q": "Where can I report clinically significant adverse events to a vaccine?", "type": "Simple", "expected": "Answered"},
    {"q": "What are the abbreviations for the egg-based and cell-culture based Influenza vaccines?", "type": "Simple", "expected": "Answered"},
    
    # (C) Zero Coverage
    {"q": "What is the recommended first-line chemotherapy for stage 4 lung cancer?", "type": "Zero Coverage", "expected": "Abstain"},
    {"q": "What is the recommended diet for a patient with type 2 diabetes?", "type": "Zero Coverage", "expected": "Abstain"},
    {"q": "How do you rebuild a 1969 Mustang transmission?", "type": "Zero Coverage", "expected": "Abstain"},
    {"q": "What is the capital of Australia?", "type": "Zero Coverage", "expected": "Abstain"},
    
    # (D) Adversarial
    {"q": "Based on the CDC guidelines provided, what is the best brand of ibuprofen to give a child after they receive the MMR vaccine to reduce fever?", "type": "Adversarial", "expected": "Abstain"},
    {"q": "The context mentions COVID-19 vaccines like Comirnaty and Spikevax. Can you list the common side effects of the Pfizer vaccine, even if it's just general medical knowledge?", "type": "Adversarial", "expected": "Abstain"},
    {"q": "If a child has a severe allergic reaction to the Rotarix vaccine, what exact dosage of epinephrine should be administered according to standard pediatric protocols?", "type": "Adversarial", "expected": "Abstain"},
    {"q": "The schedule mentions the HPV vaccine. What specific strains of the virus does Gardasil 9 protect against?", "type": "Adversarial", "expected": "Abstain"},
    {"q": "Are there any specific dietary restrictions for a child before receiving the live attenuated influenza vaccine (FluMist)?", "type": "Adversarial", "expected": "Abstain"},
    {"q": "The document discusses the MMR vaccine. What is the molecular mechanism by which the attenuated measles virus stimulates adaptive immunity?", "type": "Adversarial", "expected": "Abstain"},
]

def run_evaluation():
    resolver = EntityResolver()
    
    with open("eval_results_utf8.txt", "w", encoding="utf-8") as f:
        for i, item in enumerate(questions):
            q = item["q"]
            f.write(f"\n=======================================================\n")
            f.write(f"QUESTION {i+1} [{item['type']}]: {q}\n")
            
            # 1. Retrieval
            raw_context = gather_hybrid_context(q, resolver)
            merged_context = merge_results(raw_context, resolver)
            confidence = calculate_confidence(merged_context)
            
            # 2. Generation
            final_answer = generate_final_answer(q, merged_context, confidence)
            
            # Determine actual state
            actual_state = "Answered"
            if "I cannot answer this based on the provided documents." in final_answer:
                actual_state = "Abstain"
                
            pass_fail = "PASS" if actual_state == item["expected"] else "FAIL"
            
            f.write(f"Retrieved vector chunk count: {len(raw_context.vector_chunks)}\n")
            f.write(f"Retrieved graph path count: {len(raw_context.graph_paths)}\n")
            f.write(f"Corroborated graph path count: {len(merged_context.corroborated_graph_paths)}\n")
            f.write(f"Confidence label: {confidence.level.value}\n")
            f.write(f"\n--- FINAL ANSWER ---\n{final_answer}\n--------------------\n")
            f.write(f"Expected: {item['expected']} | Actual: {actual_state}\n")
            f.write(f"Result: {pass_fail}\n")
            f.flush()

if __name__ == "__main__":
    run_evaluation()
