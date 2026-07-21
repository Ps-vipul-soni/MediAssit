import sys
import os
import unittest

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.retrieval.hybrid_retriever import HybridRetrievalRawResult
from app.graph.graph_query import GraphPath
from app.retrieval.merge import merge_results, MergedContext
from app.retrieval.confidence import calculate_confidence, ConfidenceLevel
from app.entities.entity_resolver import EntityResolver

class TestRetrievalPipeline(unittest.TestCase):
    
    def setUp(self):
        # Initialize an entity resolver with known mock synonym mapping
        self.resolver = EntityResolver()
        self.resolver.synonyms["mi"] = "myocardial infarction"
        self.resolver.synonyms["heart attack"] = "myocardial infarction"
        
    def test_case_1_no_vector_corroboration(self):
        """A graph path with no vector corroboration is correctly dropped by merge.py"""
        mock_path = GraphPath(
            string_representation="(aspirin)-[TREATED_BY]-(headache)",
            nodes=["aspirin", "headache"]
        )
        
        raw_result = HybridRetrievalRawResult(
            vector_chunks=[{
                "chunk_id": "c1",
                "text": "The patient took ibuprofen for their fever.", 
                "metadata": {},
                "distance": 0.1
            }],
            graph_paths=[mock_path],
            zero_entities_extracted=False
        )
        
        merged = merge_results(raw_result, self.resolver)
        
        # Path should be dropped
        self.assertEqual(len(merged.corroborated_graph_paths), 0)
        self.assertEqual(len(merged.dropped_paths), 1)
        self.assertFalse(merged.abstention_trigger) 

    def test_case_2_abstention_trigger(self):
        """A no-coverage question (no vector hits and no graph hits) correctly signals the abstention trigger state"""
        raw_result = HybridRetrievalRawResult(
            vector_chunks=[],
            graph_paths=[],
            zero_entities_extracted=True
        )
        
        merged = merge_results(raw_result, self.resolver)
        self.assertTrue(merged.abstention_trigger)
        
        conf = calculate_confidence(merged)
        self.assertEqual(conf.level, ConfidenceLevel.UNKNOWN)

    def test_case_3_multi_doc_agreement(self):
        """Multi-document agreement increases the confidence level as expected"""
        # Single doc scenario
        merged_single = MergedContext(
            vector_chunks=[{"metadata": {"doc_id": "doc1"}, "distance": 0.1, "text": ""}], # Strong vector
            corroborated_graph_paths=[GraphPath(string_representation="", nodes=[], source_doc_ids={"doc1"})], # Graph exists
            dropped_paths=[],
            abstention_trigger=False
        )
        conf_single = calculate_confidence(merged_single)
        self.assertEqual(conf_single.level, ConfidenceLevel.MEDIUM) # 2 points (Strong vector + graph, but only 1 doc)
        
        # Multi doc scenario
        merged_multi = MergedContext(
            vector_chunks=[{"metadata": {"doc_id": "doc1"}, "distance": 0.1, "text": ""}],
            corroborated_graph_paths=[GraphPath(string_representation="", nodes=[], source_doc_ids={"doc1", "doc2"})],
            dropped_paths=[],
            abstention_trigger=False
        )
        conf_multi = calculate_confidence(merged_multi)
        self.assertEqual(conf_multi.level, ConfidenceLevel.HIGH) # 3 points

    def test_case_4_synonym_corroboration(self):
        """Synonym-based vector corroboration preserves a valid graph path when chunk contains a known synonym"""
        mock_path = GraphPath(
            string_representation="(patient)-[HAS_CONDITION]-(myocardial infarction)",
            nodes=["myocardial infarction"] # Canonical name
        )
        
        raw_result = HybridRetrievalRawResult(
            vector_chunks=[{
                "chunk_id": "c1",
                "text": "The patient suffered an MI yesterday.", # Contains 'MI', not 'myocardial infarction'
                "metadata": {},
                "distance": 0.1
            }],
            graph_paths=[mock_path],
            zero_entities_extracted=False
        )
        
        merged = merge_results(raw_result, self.resolver)
        
        # Should be kept because 'MI' resolves to 'myocardial infarction' via the inverted synonym map
        self.assertEqual(len(merged.corroborated_graph_paths), 1)
        self.assertEqual(len(merged.dropped_paths), 0)

if __name__ == '__main__':
    unittest.main(verbosity=2)
