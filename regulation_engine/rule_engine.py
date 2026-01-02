"""
Main rule engine for EU cosmetic regulation compliance checking.
"""

import json
from typing import List

from regulation_engine.models import (
    Question,
    Answer,
    RegulationEntry,
    ComplianceStatus
)
from regulation_engine.config import Config
from regulation_engine.question_parser import QuestionParser
from regulation_engine.rule_matcher import RuleMatcher
from regulation_engine.compliance_checker import ComplianceChecker
from regulation_engine.answer_generator import AnswerGenerator


class RegulationRuleEngine:
    """Main rule engine for checking ingredient compliance."""
    
    def __init__(self, config: Config):
        """Initialize the rule engine.
        
        Args:
            config: Configuration object
        """
        self.config = config
        self.question_parser = QuestionParser(config)
        self.rule_matcher = RuleMatcher()
        self.compliance_checker = ComplianceChecker()
        self.answer_generator = AnswerGenerator()
        
        # Load regulation data
        self.annex_ii_entries = self._load_annex_ii()
        self.annex_iii_entries = self._load_annex_iii()
    
    def _load_annex_ii(self) -> List[RegulationEntry]:
        """Load Annex II data from JSON file.
        
        Returns:
            List of RegulationEntry objects
        """
        with open(self.config.annex_ii_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return [
                RegulationEntry.from_annex_ii_dict(entry)
                for entry in data.get('annex_ii', [])
            ]
    
    def _load_annex_iii(self) -> List[RegulationEntry]:
        """Load Annex III data from JSON file.

        Returns:
            List of RegulationEntry objects (flattened from conditions)
        """
        with open(self.config.annex_iii_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            entries = []
            for entry in data.get('annex_iii', []):
                # from_annex_iii_dict now returns a list of entries (one per condition)
                entries.extend(RegulationEntry.from_annex_iii_dict(entry))
            return entries
    
    def answer_question(self, question_text: str) -> Answer:
        """Answer a question about ingredient usage.
        
        Args:
            question_text: Natural language question
            
        Returns:
            Answer object with compliance status and details
        """
        try:
            # Parse question
            question = self.question_parser.parse(question_text)
        except ValueError as e:
            # Return error answer if parsing fails
            return self.answer_generator.generate_error_answer(
                Question(ingredient="", percentage=None, product_type=None),
                str(e)
            )
        
        # Check Annex II (prohibited substances) first
        annex_ii_matches = self.rule_matcher.find_in_annex_ii(question, self.annex_ii_entries)
        if annex_ii_matches:
            return self.answer_generator.generate_prohibited_answer(question, annex_ii_matches)
        
        # Check Annex III (restricted substances)
        annex_iii_matches = self.rule_matcher.find_in_annex_iii(question, self.annex_iii_entries)
        
        if not annex_iii_matches:
            return self.answer_generator.generate_not_found_answer(question)
        
        # Check compliance for each match
        compliant_entries = []
        non_compliant_entries = []
        
        for entry in annex_iii_matches:
            compliance = self.compliance_checker.check(question, entry)
            
            if compliance.percentage_compliant and compliance.product_type_compliant:
                compliant_entries.append((entry, compliance))
            else:
                non_compliant_entries.append((entry, compliance))
        
        # Generate answer based on compliance
        if compliant_entries:
            entry, compliance = compliant_entries[0]
            return self.answer_generator.generate_restricted_allowed_answer(
                question, entry, compliance
            )
        else:
            entry, compliance = non_compliant_entries[0] if non_compliant_entries else (annex_iii_matches[0], None)
            if compliance is None:
                # Create default compliance check
                compliance = self.compliance_checker.check(question, entry)
            return self.answer_generator.generate_restricted_not_allowed_answer(
                question, entry, compliance
            )


