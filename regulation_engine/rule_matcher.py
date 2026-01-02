"""
Rule matching engine for finding ingredients in regulation data.
"""

from typing import List
from difflib import SequenceMatcher

from regulation_engine.models import RegulationEntry, Question


class RuleMatcher:
    """Matches questions against regulation entries."""
    
    SIMILARITY_THRESHOLD = 0.8
    KEYWORD_SIMILARITY_THRESHOLD = 0.6
    
    @staticmethod
    def normalize_name(name: str) -> str:
        """Normalize ingredient name for comparison."""
        return name.lower().strip()
    
    @staticmethod
    def similarity(str1: str, str2: str) -> float:
        """Calculate similarity between two strings."""
        return SequenceMatcher(None, str1.lower(), str2.lower()).ratio()
    
    @staticmethod
    def extract_keywords(name: str) -> List[str]:
        """Extract important keywords from ingredient name."""
        normalized = RuleMatcher.normalize_name(name)
        # Extract words longer than 3 chars, excluding common words
        keywords = [
            w for w in normalized.split() 
            if len(w) > 3 and w not in ['acid', 'salts', 'and', 'its', 'the', 'esters']
        ]
        # If no keywords, use all words longer than 2 chars
        if not keywords:
            keywords = [w for w in normalized.split() if len(w) > 2]
        return keywords
    
    def match_ingredient(self, question: Question, entry: RegulationEntry) -> bool:
        """Check if question ingredient matches regulation entry.
        
        Args:
            question: Parsed question
            entry: Regulation entry to match against
            
        Returns:
            True if ingredient matches
        """
        ingredient = question.ingredient
        normalized_ingredient = self.normalize_name(ingredient)
        
        # Check chemical name
        normalized_chemical = self.normalize_name(entry.chemical_name)
        if self._matches(normalized_ingredient, normalized_chemical):
            return True
        
        # Check common name (for Annex III)
        if entry.common_name:
            normalized_common = self.normalize_name(entry.common_name)
            if self._matches(normalized_ingredient, normalized_common):
                return True
        
        return False
    
    def _matches(self, query: str, target: str) -> bool:
        """Check if query matches target using multiple strategies."""
        # Exact or substring match
        if query in target or target in query:
            return True
        
        # Similarity match
        if self.similarity(query, target) > self.SIMILARITY_THRESHOLD:
            return True
        
        # Keyword matching
        keywords = self.extract_keywords(query)
        if keywords:
            target_words = [w for w in target.split() if len(w) > 2]
            if all(
                any(keyword in word or word in keyword 
                    for word in target_words)
                for keyword in keywords
            ):
                # Additional check: at least one keyword should match well
                best_match = max(
                    (self.similarity(keyword, word) 
                     for keyword in keywords 
                     for word in target_words),
                    default=0
                )
                if best_match > self.KEYWORD_SIMILARITY_THRESHOLD:
                    return True
        
        return False
    
    def match_product_type(self, question: Question, entry: RegulationEntry) -> bool:
        """Check if product type matches.
        
        Args:
            question: Parsed question
            entry: Regulation entry to match against
            
        Returns:
            True if product type matches or no restriction exists
        """
        if not question.product_type:
            return True  # No product type specified in question
        
        if not entry.product_type:
            return True  # No product type restriction in regulation
        
        normalized_requested = self.normalize_name(question.product_type)
        normalized_entry = self.normalize_name(entry.product_type)
        
        # Check if one contains the other or similarity is high
        return (
            normalized_requested in normalized_entry or
            normalized_entry in normalized_requested or
            self.similarity(question.product_type, entry.product_type) > 0.6
        )
    
    def find_in_annex_ii(self, question: Question, entries: List[RegulationEntry]) -> List[RegulationEntry]:
        """Find matching entries in Annex II (prohibited substances).
        
        Args:
            question: Parsed question
            entries: List of Annex II entries
            
        Returns:
            List of matching entries
        """
        matches = []
        for entry in entries:
            if self.match_ingredient(question, entry):
                matches.append(entry)
        return matches
    
    def find_in_annex_iii(self, question: Question, entries: List[RegulationEntry]) -> List[RegulationEntry]:
        """Find matching entries in Annex III (restricted substances).
        
        Args:
            question: Parsed question
            entries: List of Annex III entries
            
        Returns:
            List of matching entries
        """
        matches = []
        for entry in entries:
            if self.match_ingredient(question, entry):
                # Also check product type if specified
                if self.match_product_type(question, entry):
                    matches.append(entry)
                elif not entry.product_type:
                    # No product type restriction, so match
                    matches.append(entry)
        return matches


