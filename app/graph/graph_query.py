import logging
from typing import List, Dict, Any, Set
from pydantic import BaseModel, Field
from app.graph.neo4j_client import neo4j_client
from app.config.settings import settings
from app.entities.extractor_engine import ExtractedEntity

logger = logging.getLogger(__name__)

class GraphPath(BaseModel):
    string_representation: str = Field(description="A human-readable string representation of the graph path.")
    source_doc_ids: Set[str] = Field(default_factory=set, description="All document IDs that contributed to this path.")
    source_pages: Set[int] = Field(default_factory=set, description="All page numbers where components of this path were seen.")
    nodes: List[str] = Field(description="List of canonical node names involved in this path.")

def fetch_paths_for_entities(seed_entities: List[ExtractedEntity]) -> List[GraphPath]:
    """
    Traverses the Neo4j graph starting from the canonical names of the provided seed entities.
    Searches up to GRAPH_TRAVERSAL_DEPTH hops away.
    Returns a deduplicated list of GraphPath objects with aggregated metadata.
    """
    if not seed_entities:
        return []
        
    depth = settings.GRAPH_TRAVERSAL_DEPTH
    all_paths = []
    
    # We want to avoid duplicate paths (e.g., A->B and B<-A are the same path structurally)
    seen_string_reps = set()
    
    for entity in seed_entities:
        query = f"""
        MATCH path = (startNode {{canonical_name: $canonical_name}})-[*1..{depth}]-(endNode)
        RETURN nodes(path) AS path_nodes, relationships(path) AS path_rels
        """
        
        try:
            records = neo4j_client.execute_query(query, {"canonical_name": entity.name})
            
            for record in records:
                nodes = record["path_nodes"]
                rels = record["path_rels"]
                
                # Build human-readable string representation
                string_rep_parts = []
                for i, node in enumerate(nodes):
                    label = list(node.labels)[0] if node.labels else "Unknown"
                    string_rep_parts.append(f"({node.get('canonical_name')}:{label})")
                    
                    if i < len(rels):
                        rel = rels[i]
                        string_rep_parts.append(f"-[{rel.type}]-")
                        
                string_rep = "".join(string_rep_parts)
                
                # Check for uniqueness
                if string_rep in seen_string_reps:
                    continue
                seen_string_reps.add(string_rep)
                
                # Aggregate metadata
                doc_ids = set()
                pages = set()
                node_names = []
                
                for node in nodes:
                    node_names.append(node.get("canonical_name"))
                    if node.get("source_doc_ids"):
                        doc_ids.update(node.get("source_doc_ids"))
                    if node.get("first_seen_page"):
                        pages.add(node.get("first_seen_page"))
                        
                for rel in rels:
                    if rel.get("source_doc_ids"):
                        doc_ids.update(rel.get("source_doc_ids"))
                        
                path_obj = GraphPath(
                    string_representation=string_rep,
                    source_doc_ids=doc_ids,
                    source_pages=pages,
                    nodes=node_names
                )
                all_paths.append(path_obj)
                
        except Exception as e:
            logger.error(f"Graph traversal failed for entity '{entity.name}': {e}")
            
    return all_paths
