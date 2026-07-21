import os
import json
import logging
from typing import Dict, List
from app.entities.extractor_engine import ExtractedEntity

logger = logging.getLogger(__name__)

class EntityResolver:
    def __init__(self, synonyms_path: str = None):
        if synonyms_path is None:
            # Default to app/config/synonyms.json
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            synonyms_path = os.path.join(base_dir, "config", "synonyms.json")
            
        self.synonyms: Dict[str, str] = {}
        self._load_synonyms(synonyms_path)

    def _load_synonyms(self, filepath: str):
        try:
            if os.path.exists(filepath):
                with open(filepath, 'r', encoding='utf-8') as f:
                    self.synonyms = json.load(f)
                logger.info(f"Loaded {len(self.synonyms)} synonyms from {filepath}")
            else:
                logger.warning(f"Synonym file not found at {filepath}. Starting with empty map.")
        except Exception as e:
            logger.error(f"Failed to load synonyms from {filepath}: {e}")
            
    def get_synonyms_for_canonical(self, canonical_name: str) -> List[str]:
        """
        Returns a list of all known raw synonyms that map to the given canonical name.
        """
        raws = [raw for raw, canonical in self.synonyms.items() if canonical == canonical_name]
        return raws

    def resolve(self, raw_name: str) -> str:
        """
        Applies case-folding and fixed synonym mapping to produce a canonical name.
        """
        if not raw_name:
            return ""
            
        # 1. Case-folding and whitespace normalization
        canonical = raw_name.lower().strip()
        
        # 2. Fixed synonym map lookup (exact match)
        if canonical in self.synonyms:
            return self.synonyms[canonical]
            
        return canonical
        
    def resolve_entity(self, entity: ExtractedEntity) -> ExtractedEntity:
        """
        Returns a new ExtractedEntity object with the resolved canonical name.
        """
        resolved_name = self.resolve(entity.name)
        return ExtractedEntity(name=resolved_name, label=entity.label)
