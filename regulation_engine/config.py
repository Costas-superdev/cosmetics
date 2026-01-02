"""
Configuration management for the regulation rule engine.
"""

import os
from typing import Optional
from dataclasses import dataclass


@dataclass
class Config:
    """Configuration for the rule engine."""
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4o-mini"
    annex_ii_path: str = "regulations/annex_ii_tables.json"
    annex_iii_path: str = "regulations/annex_iii_tables.json"

    @classmethod
    def from_env(cls) -> "Config":
        """Create configuration from environment variables."""
        return cls(
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            annex_ii_path=os.getenv("ANNEX_II_PATH", "regulations/annex_ii_tables.json"),
            annex_iii_path=os.getenv("ANNEX_III_PATH", "regulations/annex_iii_tables.json"),
        )
    
    def get_openai_api_key(self) -> str:
        """Get OpenAI API key, prompting if not set."""
        if self.openai_api_key:
            return self.openai_api_key
        
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key:
            return api_key
        
        # Prompt user if not set
        api_key = input("Enter your OpenAI API key: ")
        if not api_key:
            raise ValueError("OpenAI API key is required")
        
        return api_key


