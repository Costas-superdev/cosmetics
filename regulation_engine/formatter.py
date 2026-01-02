"""
Answer formatter for human-readable output.
"""

from regulation_engine.models import Answer


class AnswerFormatter:
    """Formats answers for human-readable display."""
    
    @staticmethod
    def format(answer: Answer) -> str:
        """Format answer as human-readable string.
        
        Args:
            answer: Answer object to format
            
        Returns:
            Formatted string
        """
        lines = []
        lines.append("=" * 80)
        lines.append(f"Question about: {answer.question.ingredient}")
        if answer.question.percentage:
            lines.append(f"Percentage: {answer.question.percentage}%")
        if answer.question.product_type:
            lines.append(f"Product Type: {answer.question.product_type}")
        lines.append("=" * 80)
        lines.append("")
        lines.append(f"STATUS: {answer.status.value.upper().replace('_', ' ')}")
        lines.append(f"ALLOWED: {'YES' if answer.allowed else 'NO'}")
        lines.append("")
        lines.append(f"REASON:")
        lines.append(f"  {answer.reason}")
        lines.append("")
        lines.append(f"CONDITIONS:")
        lines.append(f"  {answer.conditions}")
        lines.append("")
        
        if answer.compliance_details:
            lines.append("COMPLIANCE DETAILS:")
            for key, value in answer.compliance_details.items():
                lines.append(f"  {key}: {value}")
            lines.append("")
        
        if answer.sources:
            lines.append("SOURCES:")
            for i, source in enumerate(answer.sources, 1):
                lines.append(f"  Source {i}:")
                lines.append(f"    Annex: {source.annex}")
                lines.append(f"    Reference Number: {source.reference_number}")
                if source.chemical_name:
                    lines.append(f"    Chemical Name: {source.chemical_name}")
                if source.common_name:
                    lines.append(f"    Common Name: {source.common_name}")
                if source.max_concentration:
                    lines.append(f"    Maximum Concentration: {source.max_concentration}")
                if source.product_type:
                    lines.append(f"    Product Type: {source.product_type}")
                if source.cas_number:
                    lines.append(f"    CAS Number: {source.cas_number}")
                if source.ec_number:
                    lines.append(f"    EC Number: {source.ec_number}")
            lines.append("")
        
        if answer.regulation_url:
            lines.append(f"REGULATION URL: {answer.regulation_url}")
            lines.append("")
        
        if answer.note:
            lines.append(f"NOTE: {answer.note}")
            lines.append("")
        
        return "\n".join(lines)

