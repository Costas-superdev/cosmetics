"""
EU Cosmetic Regulation Rule Engine

A deterministic rule engine for checking ingredient compliance in EU cosmetic products
based on Regulation (EC) No 1223/2009.
"""

from regulation_engine.rule_engine import RegulationRuleEngine
from regulation_engine.models import (
    Question,
    Answer,
    RegulationEntry,
    ComplianceStatus
)

__version__ = "1.0.0"
__all__ = [
    "RegulationRuleEngine",
    "Question",
    "Answer",
    "RegulationEntry",
    "ComplianceStatus",
]


