"""
Answer generator for creating structured answers from rule engine results.
"""

from typing import List

from regulation_engine.models import (
    Answer,
    Question,
    RegulationEntry,
    ComplianceStatus,
    ComplianceCheck,
    Source
)


class AnswerGenerator:
    """Generates structured answers from rule engine results."""
    
    def generate_prohibited_answer(
        self,
        question: Question,
        entries: List[RegulationEntry]
    ) -> Answer:
        """Generate answer for prohibited substances (Annex II).
        
        Args:
            question: Parsed question
            entries: Matching Annex II entries
            
        Returns:
            Answer object
        """
        sources = [self._entry_to_source(entry) for entry in entries]
        
        return Answer(
            status=ComplianceStatus.PROHIBITED,
            allowed=False,
            question=question,
            reason=f'The ingredient "{question.ingredient}" is PROHIBITED in cosmetic products in the EU.',
            conditions='This ingredient cannot be used in any cosmetic product, regardless of concentration or product type.',
            sources=sources
        )
    
    def generate_restricted_allowed_answer(
        self,
        question: Question,
        entry: RegulationEntry,
        compliance: ComplianceCheck
    ) -> Answer:
        """Generate answer for restricted substances that are allowed.
        
        Args:
            question: Parsed question
            entry: Matching Annex III entry
            compliance: Compliance check results
            
        Returns:
            Answer object
        """
        conditions = []
        if entry.product_type:
            conditions.append(f"Product type: {entry.product_type}")
        if entry.max_concentration:
            conditions.append(f"Maximum concentration: {entry.max_concentration}")
        if entry.body_parts:
            conditions.append(f"Body parts: {entry.body_parts}")
        
        compliance_details = {
            'percentage_check': compliance.percentage_explanation,
            'product_type_check': compliance.product_type_explanation
        }
        
        source = self._entry_to_source(entry)
        
        return Answer(
            status=ComplianceStatus.RESTRICTED_ALLOWED,
            allowed=True,
            question=question,
            reason=f'The ingredient "{question.ingredient}" is RESTRICTED but ALLOWED under the specified conditions.',
            conditions='; '.join(conditions) if conditions else 'See regulation entry for specific conditions.',
            compliance_details=compliance_details,
            sources=[source]
        )
    
    def generate_restricted_not_allowed_answer(
        self,
        question: Question,
        entry: RegulationEntry,
        compliance: ComplianceCheck
    ) -> Answer:
        """Generate answer for restricted substances that are not allowed.
        
        Args:
            question: Parsed question
            entry: Matching Annex III entry
            compliance: Compliance check results
            
        Returns:
            Answer object
        """
        reasons = []
        if not compliance.percentage_compliant:
            reasons.append(compliance.percentage_explanation)
        if not compliance.product_type_compliant:
            reasons.append(compliance.product_type_explanation)
        
        source = self._entry_to_source(entry)
        
        return Answer(
            status=ComplianceStatus.RESTRICTED_NOT_ALLOWED,
            allowed=False,
            question=question,
            reason=f'The ingredient "{question.ingredient}" is RESTRICTED and the specified use does NOT comply with the regulation.',
            conditions='; '.join(reasons) if reasons else 'Use does not comply with restrictions in Annex III',
            sources=[source]
        )
    
    def generate_not_found_answer(self, question: Question) -> Answer:
        """Generate answer for ingredients not found in regulation.
        
        Args:
            question: Parsed question
            
        Returns:
            Answer object
        """
        return Answer(
            status=ComplianceStatus.NOT_FOUND,
            allowed=True,
            question=question,
            reason=f'The ingredient "{question.ingredient}" was not found in Annex II (prohibited) or Annex III (restricted) of Regulation (EC) No 1223/2009.',
            conditions='Since the ingredient is not listed in Annex II or Annex III, it may be used in cosmetic products subject to general safety requirements.',
            note='This does not mean the ingredient is automatically safe - general safety requirements still apply.'
        )
    
    def generate_error_answer(self, question: Question, error_message: str) -> Answer:
        """Generate error answer.
        
        Args:
            question: Parsed question (may be incomplete)
            error_message: Error description
            
        Returns:
            Answer object
        """
        return Answer(
            status=ComplianceStatus.ERROR,
            allowed=False,
            question=question,
            reason=f'Error processing question: {error_message}',
            conditions=''
        )
    
    def _entry_to_source(self, entry: RegulationEntry) -> Source:
        """Convert regulation entry to source object.
        
        Args:
            entry: Regulation entry
            
        Returns:
            Source object
        """
        return Source(
            annex=entry.annex,
            reference_number=entry.reference_number,
            chemical_name=entry.chemical_name,
            common_name=entry.common_name,
            cas_number=entry.cas_number,
            ec_number=entry.ec_number,
            max_concentration=entry.max_concentration,
            product_type=entry.product_type,
            body_parts=entry.body_parts
        )


