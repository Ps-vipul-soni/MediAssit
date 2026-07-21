import os
from app.entities.entity_resolver import EntityResolver
from app.retrieval.hybrid_retriever import gather_hybrid_context
from app.retrieval.merge import merge_results, MergedContext
from app.graph.graph_query import GraphPath
from app.viz.pyvis_renderer import render_corroborated_graph

def test_render():
    q = "The schedule mentions the HPV vaccine. What specific strains of the virus does Gardasil 9 protect against?"
    print(f"Testing PyVis rendering for query: {q}")
    
    resolver = EntityResolver()
    
    print("Gathering hybrid context (this may take a moment due to API calls)...")
    raw_context = gather_hybrid_context(q, resolver)
    
    print(f"Raw graph paths retrieved: {len(raw_context.graph_paths)}")
    for p in raw_context.graph_paths:
        print(f" - {p.string_representation}")
        
    merged_context = merge_results(raw_context, resolver)
    
    print(f"Retrieved {len(merged_context.corroborated_graph_paths)} corroborated paths.")
    for p in merged_context.corroborated_graph_paths:
        print(f" - {p.string_representation}")
        
    output_html = "test_graph.html"
    if os.path.exists(output_html):
        os.remove(output_html)
        
    result_file = render_corroborated_graph(merged_context, output_file=output_html)
    
    print(f"Render complete: {result_file}")

if __name__ == "__main__":
    test_render()
