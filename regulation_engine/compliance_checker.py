"""
Compliance checking for percentage and product type restrictions.
"""

import re
from typing import Tuple, Optional

from regulation_engine.models import RegulationEntry, Question, ComplianceCheck


class ComplianceChecker:
    """Checks compliance with regulation restrictions."""
    
    def check(self, question: Question, entry: RegulationEntry) -> ComplianceCheck:
        """Check if question complies with regulation entry restrictions.
        
        Args:
            question: Parsed question
            entry: Regulation entry with restrictions
            
        Returns:
            ComplianceCheck with results
        """
        percentage_compliant, percentage_explanation = self._check_percentage(
            question.percentage, entry.max_concentration
        )
        
        product_type_compliant, product_type_explanation = self._check_product_type(
            question, entry
        )
        
        return ComplianceCheck(
            percentage_compliant=percentage_compliant,
            product_type_compliant=product_type_compliant,
            percentage_explanation=percentage_explanation,
            product_type_explanation=product_type_explanation
        )
    
    def _check_percentage(self, requested: Optional[float], allowed_str: str) -> Tuple[bool, str]:
        """Check if requested percentage complies with allowed concentrations.
        
        Args:
            requested: Requested percentage (None if not specified)
            allowed_str: Allowed concentration string from regulation
            
        Returns:
            Tuple of (is_compliant, explanation)
        """
        if requested is None:
            return (True, "No percentage specified in question")
        
        if not allowed_str or allowed_str.strip() == '':
            return (True, "No specific concentration limit specified in this entry")
        
        allowed_percentages = self._parse_percentages(allowed_str)
        
        if not allowed_percentages:
            return (True, "Could not parse concentration limits from regulation")
        
        max_allowed = max(allowed_percentages)
        min_allowed = min(allowed_percentages)
        
        if requested <= max_allowed:
            if len(allowed_percentages) > 1:
                return (
                    True,
                    f"Requested {requested}% is within allowed range: {min_allowed}% to {max_allowed}%"
                )
            else:
                return (
                    True,
                    f"Requested {requested}% is within allowed limit: {max_allowed}%"
                )
        else:
            if len(allowed_percentages) > 1:
                return (
                    False,
                    f"Requested {requested}% exceeds maximum allowed {max_allowed}% (allowed range: {min_allowed}% to {max_allowed}%)"
                )
            else:
                return (
                    False,
                    f"Requested {requested}% exceeds maximum allowed {max_allowed}%"
                )
    
    def _check_product_type(self, question: Question, entry: RegulationEntry) -> Tuple[bool, str]:
        """Check if product type matches.
        
        Args:
            question: Parsed question
            entry: Regulation entry
            
        Returns:
            Tuple of (is_compliant, explanation)
        """
        if not question.product_type:
            return (True, "No product type specified in question")
        
        if not entry.product_type:
            return (True, "No product type restriction in regulation")
        
        # Product type matching is done in RuleMatcher, so if we get here, it should match
        return (True, f"Product type matches: {entry.product_type}")
    
    def _parse_percentages(self, concentration_str: str) -> list[float]:
        """Parse percentage values from concentration string.
        
        Handles formats like "8 %", "5 %", "(a) 8 % (ii) 11 %", "6 % (as NH3)", etc.
        
        Args:
            concentration_str: Concentration string from regulation
            
        Returns:
            List of percentage values as floats
        """
        percentages = []
        # Remove common suffixes
        concentration_str = re.sub(r'\(as\s+[^)]+\)', '', concentration_str, flags=re.IGNORECASE)
        concentration_str = re.sub(r'of\s+H2O2.*', '', concentration_str, flags=re.IGNORECASE)
        concentration_str = re.sub(r'volumes.*', '', concentration_str, flags=re.IGNORECASE)
        
        # Find all percentage values (handles both comma and dot as decimal separator)
        matches = re.findall(r'([\d,]+)\s*%', concentration_str)
        for match in matches:
            # Replace comma with dot for European format
            value = float(match.replace(',', '.'))
            percentages.append(value)
        
        return percentages

