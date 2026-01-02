"""
Data models for the regulation rule engine.
"""

from dataclasses import dataclass
from typing import Optional, List, Dict, Any
from enum import Enum


class ComplianceStatus(str, Enum):
    """Status of ingredient compliance."""
    PROHIBITED = "prohibited"
    RESTRICTED_ALLOWED = "restricted_allowed"
    RESTRICTED_NOT_ALLOWED = "restricted_not_allowed"
    NOT_FOUND = "not_found"
    ERROR = "error"


@dataclass
class Question:
    """Parsed question about ingredient usage."""
    ingredient: str
    percentage: Optional[float] = None
    product_type: Optional[str] = None
    
    def __post_init__(self):
        """Validate question data."""
        if not self.ingredient or not self.ingredient.strip():
            raise ValueError("Ingredient name is required")


@dataclass
class RegulationEntry:
    """A single entry from Annex II or Annex III."""
    reference_number: str
    chemical_name: str
    cas_number: str = ""
    ec_number: str = ""
    common_name: str = ""
    product_type: str = ""
    body_parts: str = ""
    max_concentration: str = ""
    annex: str = ""  # "II" or "III"
    
    @classmethod
    def from_annex_ii_dict(cls, data: Dict[str, Any]) -> "RegulationEntry":
        """Create from Annex II JSON entry."""
        return cls(
            reference_number=data.get("Reference number", ""),
            chemical_name=data.get("Chemical name/INN", ""),
            cas_number=data.get("CAS number", ""),
            ec_number=data.get("EC number", ""),
            annex="II"
        )
    
    @classmethod
    def from_annex_iii_dict(cls, data: Dict[str, Any]) -> List["RegulationEntry"]:
        """Create from Annex III JSON entry.

        Returns a list of RegulationEntry objects, one for each condition of use.
        """
        entries = []
        base_data = {
            "reference_number": data.get("Reference number", ""),
            "chemical_name": data.get("Chemical name/INN", ""),
            "cas_number": data.get("CAS number", ""),
            "ec_number": data.get("EC number", ""),
            "common_name": data.get("Name of Common Ingredients Glossary", ""),
            "annex": "III"
        }

        # Handle new nested structure with "Conditions of use and warnings"
        conditions = data.get("Conditions of use and warnings", [])
        if conditions:
            for condition in conditions:
                entries.append(cls(
                    **base_data,
                    product_type=condition.get("Product type, body parts", ""),
                    body_parts="",  # Already included in product_type
                    max_concentration=condition.get("Maximum concentration in ready for use preparation", "")
                ))
        else:
            # Fallback for old flat structure (if any)
            entries.append(cls(
                **base_data,
                product_type=data.get("Producttype", ""),
                body_parts=data.get("body parts", ""),
                max_concentration=data.get("Maximum concentration use preparation", "")
            ))

        return entries


@dataclass
class ComplianceCheck:
    """Result of compliance checking."""
    percentage_compliant: bool
    product_type_compliant: bool
    percentage_explanation: str = ""
    product_type_explanation: str = ""


@dataclass
class Source:
    """Source reference for an answer."""
    annex: str
    reference_number: str
    chemical_name: str
    common_name: str = ""
    cas_number: str = ""
    ec_number: str = ""
    max_concentration: str = ""
    product_type: str = ""
    body_parts: str = ""
    
    @property
    def regulation_url(self) -> str:
        """Get the regulation URL for this source."""
        annex_id = "anx_II" if self.annex == "II" else "anx_III"
        return f"https://eur-lex.europa.eu/eli/reg/2009/1223#{annex_id}"


@dataclass
class Answer:
    """Complete answer to a question."""
    status: ComplianceStatus
    allowed: bool
    question: Question
    reason: str
    conditions: str
    compliance_details: Optional[Dict[str, str]] = None
    sources: List[Source] = None
    note: Optional[str] = None
    
    def __post_init__(self):
        """Initialize default values."""
        if self.sources is None:
            self.sources = []
        if self.compliance_details is None:
            self.compliance_details = {}
    
    @property
    def regulation_url(self) -> Optional[str]:
        """Get regulation URL from first source if available."""
        if self.sources:
            return self.sources[0].regulation_url
        return None


