"""
Question parser using OpenAI to extract structured data from natural language.
"""

import json
from typing import Dict, Optional
from openai import OpenAI

from regulation_engine.models import Question
from regulation_engine.config import Config


class QuestionParser:
    """Parser for natural language questions about ingredient usage."""
    
    def __init__(self, config: Config):
        """Initialize the question parser.
        
        Args:
            config: Configuration object with OpenAI settings
        """
        api_key = config.get_openai_api_key()
        self.client = OpenAI(api_key=api_key)
        self.model = config.openai_model
    
    def parse(self, question_text: str) -> Question:
        """Parse a natural language question into structured data.
        
        Args:
            question_text: Natural language question
            
        Returns:
            Parsed Question object
            
        Raises:
            ValueError: If parsing fails or required fields are missing
        """
        parse_schema = {
            "name": "question_parser",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": {
                    "ingredient": {
                        "type": "string",
                        "description": "The name of the cosmetic ingredient mentioned in the question"
                    },
                    "percentage": {
                        "type": ["number", "null"],
                        "description": "The percentage concentration mentioned in the question, or null if 'any percentage' or not specified"
                    },
                    "product_type": {
                        "type": ["string", "null"],
                        "description": "The type of cosmetic product mentioned in the question, or null if not specified"
                    }
                },
                "required": ["ingredient", "percentage", "product_type"],
                "additionalProperties": False
            }
        }
        
        prompt = f"""Extract the following information from this question about EU cosmetic regulation:

Question: "{question_text}"

Extract:
1. ingredient: The name of the cosmetic ingredient (e.g., "Thioglycolic acid", "Ammonia", "Hydrogen peroxide")
2. percentage: The percentage concentration as a number (e.g., 10, 5.5, 0.2), or null if the question says "any percentage" or doesn't specify a percentage
3. product_type: The type of cosmetic product (e.g., "hair waving or straightening products", "hair products", "nail polish"), or null if not specified

Important:
- Extract the exact ingredient name as mentioned, including any salts, esters, or derivatives mentioned
- If percentage is mentioned, extract it as a number (handle both decimal formats)
- If the question says "any percentage" or doesn't mention a specific percentage, set percentage to null
- Extract the product type exactly as mentioned in the question
- If product type is not mentioned, set it to null"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert at extracting structured information from questions about cosmetic regulations. Extract ingredient name, percentage, and product type accurately."
                    },
                    {"role": "user", "content": prompt}
                ],
                response_format={
                    "type": "json_schema",
                    "json_schema": parse_schema
                },
                temperature=0
            )
            
            result = json.loads(response.choices[0].message.content)
            
            # Convert percentage to float if it's a number
            percentage = result.get('percentage')
            if percentage is not None:
                percentage = float(percentage)
            
            return Question(
                ingredient=result.get('ingredient', '').strip(),
                percentage=percentage,
                product_type=result.get('product_type', '').strip() if result.get('product_type') else None
            )
        
        except Exception as e:
            raise ValueError(f"Failed to parse question: {e}") from e


