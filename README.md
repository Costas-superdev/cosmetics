# EU Cosmetic Regulation Rule Engine

A deterministic rule engine for checking ingredient compliance in EU cosmetic products based on Regulation (EC) No 1223/2009.

## Overview

This system answers questions like:
> "For this ingredient, used at this percentage in this type of cosmetic product in the EU, what does the regulation say?"

The answer is **deterministic** and includes:
- Whether the use is **allowed** or **prohibited**
- **Conditions** and restrictions
- **Compliance details** (percentage and product type checks)
- **Source references** (Annex II/III + Reference number)
- **Regulation URL** for verification

## Architecture

The system follows a professional modular architecture:

```
regulation_engine/          # Core package
├── models.py              # Data models
├── config.py              # Configuration
├── question_parser.py     # AI-powered parsing
├── rule_matcher.py        # Rule matching
├── compliance_checker.py  # Compliance validation
├── answer_generator.py    # Answer generation
├── rule_engine.py         # Main orchestrator
└── formatter.py           # Output formatting

scripts/                   # CLI scripts
└── answer_questions.py   # Main CLI

tests/                     # Test suite
└── test_rule_engine.py   # Test cases
```

**Pipeline:**
1. **Extraction** (`extract_regulation.py`): Extract structured rules from EUR-Lex
2. **Rule Engine** (`regulation_engine/`): Match questions and check compliance
3. **Answer Generation**: Provide deterministic answers with sources

See [PIPELINE.md](PIPELINE.md) for pipeline overview.

## Quick Start

### Installation

```bash
pip install -r requirements.txt
```

### Extract Regulation Data

```bash
python3 extract_regulation.py
```

This extracts structured data from EUR-Lex and outputs JSON files:
- `regulations/annex_ii_tables.json` - Prohibited substances
- `regulations/annex_iii_tables.json` - Restricted substances

### Answer Questions About Ingredients

**Single Question:**
```bash
python3 scripts/answer_questions.py "For Thioglycolic acid, used at 10% in hair waving or straightening products in the EU, what does the regulation say?"
```

**Process All Questions from File:**
```bash
python3 scripts/answer_questions.py
```
This will process all questions from `sample_questions.txt`.

### Run Tests

```bash
python3 -m pytest tests/
# Or run directly:
python3 tests/test_rule_engine.py
```

**Question Format:**
- "For [ingredient], used at [percentage]% in [product type] in the EU, what does the regulation say?"
- "For [ingredient], used at any percentage in [product type] in the EU, what does the regulation say?"

**Answer Includes:**
- Whether the use is allowed or prohibited
- Conditions and restrictions
- Compliance details (percentage and product type checks)
- Sources with reference numbers from Annex II or Annex III
- Regulation URL

**OpenAI Model Configuration:**

The question parser uses OpenAI for robust parsing. You can configure the model to save costs:

- **Default**: `gpt-4o-mini` (cheapest, recommended for parsing)
- **Options**: 
  - `gpt-4o-mini` - Cheapest option, sufficient for parsing (~$0.15/$0.60 per 1M tokens)
  - `gpt-4o` - More capable but expensive (~$2.50/$10 per 1M tokens)
  - `gpt-3.5-turbo` - Very cheap but may have lower accuracy (~$0.50/$1.50 per 1M tokens)

**Set model via environment variable:**
```bash
export OPENAI_MODEL=gpt-4o-mini  # Recommended for cost savings
```

Or pass it when initializing:
```python
checker = RegulationChecker(
    'regulations/annex_ii_tables.json',
    'regulations/annex_iii_tables.json',
    openai_model='gpt-4o-mini'  # Use cheapest model
)
```

**Note**: OpenAI API key is **required**. The system uses OpenAI for question parsing and will prompt you if not set.

## Documentation

- **[PIPELINE.md](PIPELINE.md)**: Pipeline overview and AI usage
- **[EXAMPLES.md](EXAMPLES.md)**: Example questions and answers

## How It Works

### Step 1: Extract Regulation Data

```bash
python3 extract_regulation.py
```

This extracts structured data from EUR-Lex:
- **Annex II**: Prohibited substances (not allowed at any concentration)
- **Annex III**: Restricted substances (allowed with conditions)

**AI Usage:** GPT-4o extracts structured data from HTML tables

### Step 2: Ask Questions

```bash
python3 scripts/answer_questions.py "For Thioglycolic acid, used at 10% in hair waving products..."
```

**AI Usage:** GPT-4o-mini parses natural language questions

**Rule Engine:** Deterministic matching and compliance checking

### Step 3: Get Deterministic Answers

Answers include:
- ✅ **Status**: prohibited / restricted_allowed / restricted_not_allowed / not_found
- ✅ **Allowed**: true/false
- ✅ **Reason**: Clear explanation
- ✅ **Conditions**: Specific restrictions
- ✅ **Sources**: Annex + Reference number for verification



