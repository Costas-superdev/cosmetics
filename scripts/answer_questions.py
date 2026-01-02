#!/usr/bin/env python3
"""
CLI script for answering questions about ingredient compliance.
"""

import sys
import re
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from regulation_engine import RegulationRuleEngine
from regulation_engine.config import Config
from regulation_engine.formatter import AnswerFormatter


def main():
    """Main CLI function."""
    config = Config.from_env()
    engine = RegulationRuleEngine(config)
    formatter = AnswerFormatter()
    
    # Process questions from file or command line
    if len(sys.argv) > 1:
        # Single question from command line
        question = sys.argv[1]
        answer = engine.answer_question(question)
        print(formatter.format(answer))
    else:
        # Process questions from file
        questions_file = Path(__file__).parent.parent / 'sample_questions.txt'
        try:
            with open(questions_file, 'r', encoding='utf-8') as f:
                questions = [
                    line.strip() 
                    for line in f 
                    if line.strip() and not line.strip().startswith('#')
                ]
            
            print(f"Processing {len(questions)} questions...\n")
            
            for i, question in enumerate(questions, 1):
                # Extract question number if present
                question_text = re.sub(r'^\d+\.\s*', '', question)
                
                print(f"\n{'='*80}")
                print(f"QUESTION {i}: {question_text}")
                print('='*80)
                
                answer = engine.answer_question(question_text)
                print(formatter.format(answer))
                print("\n")
        
        except FileNotFoundError:
            print(f"Error: {questions_file} not found")
            print("Usage: python answer_questions.py [question]")
            sys.exit(1)


if __name__ == '__main__':
    main()


