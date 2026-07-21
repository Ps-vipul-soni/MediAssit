import re
import logging
from typing import List, Dict, Any, Tuple
from pyvis.network import Network
from app.retrieval.merge import MergedContext
from app.graph.graph_query import GraphPath

logger = logging.getLogger(__name__)

# Node color palette based on medical ontology types
NODE_COLORS = {
    "Medicine": "#4da6ff",    # Blue
    "Disease": "#ff4d4d",     # Red
    "Symptom": "#ffcc00",     # Yellow
    "Anatomy": "#cc99ff",     # Purple
    "Vaccine": "#00cc99",     # Teal
    "Pathogen": "#ff6600",    # Orange
    "Default": "#97c2fc"      # Light Blue (PyVis default)
}

def parse_graph_path(string_rep: str) -> Tuple[List[Tuple[str, str]], List[str]]:
    """
    Parses the GraphPath string_representation into nodes and edges.
    Example input: (NodeA:Medicine)-[TREATS]-(NodeB:Disease)
    Returns: 
        nodes: [("NodeA", "Medicine"), ("NodeB", "Disease")]
        edges: ["TREATS"]
    """
    # Regex for (canonical_name:Label)
    node_pattern = r"\(([^:]+):([^)]+)\)"
    # Regex for -[REL_TYPE]-
    edge_pattern = r"-\[([^]]+)\]-"
    
    nodes = re.findall(node_pattern, string_rep)
    edges = re.findall(edge_pattern, string_rep)
    
    return nodes, edges

def render_corroborated_graph(merged_context: MergedContext, output_file: str = "output_graph.html") -> str | None:
    """
    Renders a PyVis network graph using ONLY the corroborated graph paths.
    Does not re-query Neo4j and strictly displays evidence used by the LLM.
    Returns the path to the saved HTML file, or None if no paths exist.
    """
    paths = merged_context.corroborated_graph_paths
    
    if not paths:
        logger.warning("No corroborated paths found. Returning None to signal UI omission.")
        return None

    # Initialize PyVis Network
    net = Network(height="600px", width="100%", bgcolor="#ffffff", font_color="#333333", directed=False)
    
    added_nodes = set()
    added_edges = set()
    
    for path in paths:
        nodes, edges = parse_graph_path(path.string_representation)
        
        # Format metadata for hover tooltips
        doc_str = ", ".join([d[:8] + "..." for d in path.source_doc_ids]) if path.source_doc_ids else "N/A"
        page_str = ", ".join([str(p) for p in path.source_pages]) if path.source_pages else "N/A"
        
        # Add Nodes
        for name, label in nodes:
            if name not in added_nodes:
                color = NODE_COLORS.get(label, NODE_COLORS["Default"])
                hover_title = f"Name: {name}\nType: {label}\nDocs: {doc_str}\nPages: {page_str}"
                
                net.add_node(
                    name,
                    label=name,
                    title=hover_title,
                    color=color,
                    size=25,
                    font={"size": 14, "face": "arial"}
                )
                added_nodes.add(name)
                
        # Add Edges
        # Ensure we have the correct number of edges to connect the nodes sequentially
        for i in range(len(edges)):
            if i + 1 < len(nodes):
                source_name = nodes[i][0]
                target_name = nodes[i+1][0]
                edge_label = edges[i]
                
                # Create a unique edge signature to prevent duplicates
                edge_sig = f"{source_name}-{edge_label}-{target_name}"
                reverse_sig = f"{target_name}-{edge_label}-{source_name}"
                
                if edge_sig not in added_edges and reverse_sig not in added_edges:
                    hover_title = f"Relationship: {edge_label}\nDocs: {doc_str}\nPages: {page_str}"
                    net.add_edge(
                        source_name,
                        target_name,
                        label=edge_label,
                        title=hover_title,
                        color="#666666",
                        width=2
                    )
                    added_edges.add(edge_sig)
                    
    # Disable active physics after stabilization so the graph doesn't wobble forever
    net.set_options("""
    var options = {
      "physics": {
        "barnesHut": {
          "gravitationalConstant": -2000,
          "centralGravity": 0.3,
          "springLength": 95,
          "springConstant": 0.04,
          "damping": 0.09,
          "avoidOverlap": 0.1
        },
        "minVelocity": 0.75,
        "solver": "barnesHut"
      }
    }
    """)
    
    net.save_graph(output_file)
    logger.info(f"Graph rendered successfully to {output_file}")
    
    return output_file
