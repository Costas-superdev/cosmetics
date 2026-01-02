# EU Cosmetic Regulation Rule Engine - Pipeline Documentation

## Overview

This document describes the complete pipeline for building a rule engine that answers questions about ingredient usage in EU cosmetic products based on Regulation (EC) No 1223/2009.

## Pipeline Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    REGULATION TEXT (EUR-Lex)                    │
│         https://eur-lex.europa.eu/eli/reg/2009/1223             │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│  STEP 1: EXTRACTION (extract_regulation.py)                     │
│  ────────────────────────────────────────────────────────────   │
│  • Fetch HTML from EUR-Lex                                      │
│  • Parse HTML tables using BeautifulSoup                        │
│  • Use AI (GPT-4o) to extract structured data from tables       │
│  • Output: JSON files with Annex II & III data                  │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│  STEP 2: STRUCTURED RULES (JSON Files)                          │
│  ────────────────────────────────────────────────────────────   │
│  Annex II (Prohibited):                                         │
│    • Reference number                                           │
│    • Chemical name/INN                                          │
│    • CAS number                                                 │
│    • EC number                                                  │
│                                                                 │
│  Annex III (Restricted):                                        │
│    • Reference number                                           │
│    • Chemical name/INN                                          │
│    • Common name                                                │
│    • CAS/EC numbers                                             │
│    • Product type restrictions                                  │
│    • Maximum concentration limits                               │
│    • Body parts restrictions                                    │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│  STEP 3: RULE ENGINE (answer_questions.py)                      │
│  ────────────────────────────────────────────────────────────   │
│  1. Question Parser (AI-powered)                                │
│     • Extract: ingredient, percentage, product_type             │
│     • Uses: OpenAI GPT-4o-mini with JSON schema                 │
│                                                                 │
│  2. Rule Matching Engine                                        │
│     a) Check Annex II (Prohibited)                              │
│        → If found: NOT ALLOWED                                  │
│     b) Check Annex III (Restricted)                             │
│        → If found: Check conditions                             │
│                                                                 │
│  3. Compliance Checker                                          │
│     • Percentage validation                                     │
│     • Product type matching                                     │
│     • Body parts restrictions                                   │
│                                                                 │
│  4. Answer Generator                                            │
│     • Status: allowed/prohibited/restricted                     │
│     • Conditions and explanations                               │
│     • Source references (Annex + Reference number)              │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│  STEP 4: OUTPUT                                                 │
│  ────────────────────────────────────────────────────────────   │
│  Deterministic answer with:                                     │
│  • Allowed/Prohibited status                                    │
│  • Conditions and restrictions                                  │
│  • Compliance details                                           │
│  • Source references (Annex II/III + Reference number)          │
│  • Regulation URL                                               │
└─────────────────────────────────────────────────────────────────┘
```

## Detailed Pipeline Steps

### Step 1: Regulation Extraction (`extract_regulation.py`)

**Input:** EUR-Lex regulation webpage (HTML)

**Process:**
1. Fetch HTML content from EUR-Lex
2. Parse HTML using BeautifulSoup to find annex tables
3. Extract table headers and data rows
4. Use AI (GPT-4o) to structure the data:
   - Chunk processing (50 rows at a time)
   - JSON schema enforcement for consistent structure
   - Handles complex table formats with multiple header rows

**AI Usage:**
- **Model:** GPT-4o (for accurate extraction)
- **Purpose:** Convert unstructured HTML tables → structured JSON
- **Why AI:** Tables have complex structures, merged cells, and inconsistent formatting

**Output:**
- `regulations/annex_ii_tables.json` - Prohibited substances
- `regulations/annex_iii_tables.json` - Restricted substances with conditions

**Example Output Structure:**
```json
{
  "url": "https://eur-lex.europa.eu/eli/reg/2009/1223#anx_III",
  "annex_iii": [
    {
      "Reference number": "2a",
      "Chemical name/INN": "Thioglycolic acid and its salts",
      "Name of Common Ingredients Glossary": "Thioglycolic acid",
      "CAS number": "68-11-1",
      "EC number": "200-677-4",
      "Producttype": "Hair waving or straightening products",
      "body parts": "(a)  Hair waving or straightening products",
      "Maximum concentration use preparation": "(a)(i)  8 %(ii)  11 %"
    }
  ]
}
```

### Step 2: Rule Engine (`answer_questions.py`)

#### 2.1 Question Parsing (AI-Powered)

**Input:** Natural language question
```
"For Thioglycolic acid, used at 10% in hair waving or straightening products in the EU, what does the regulation say?"
```

**AI Usage:**
- **Model:** GPT-4o-mini (cheapest, sufficient for parsing)
- **Purpose:** Extract structured data from natural language
- **Output Schema:**
  ```json
  {
    "ingredient": "Thioglycolic acid",
    "percentage": 10.0,
    "product_type": "hair waving or straightening products"
  }
  ```

**Why AI:** Handles variations in question format, typos, and different phrasings.

#### 2.2 Rule Matching

**Algorithm:**
1. **Normalize names:** Convert to lowercase, extract keywords
2. **Fuzzy matching:** Use similarity scores (SequenceMatcher)
3. **Multi-field search:** Check both chemical names and common names
4. **Product type matching:** Compare requested vs. allowed product types

**Matching Logic:**
```python
# Exact match
if "thioglycolic acid" in "thioglycolic acid and its salts":
    match = True

# Similarity match (threshold: 0.8)
if similarity("thioglycolic", "thioglycolic") > 0.8:
    match = True

# Keyword matching
if all_keywords_present(["thioglycolic"], chemical_name):
    match = True
```

#### 2.3 Compliance Checking

**Annex II Check (Prohibited):**
- If ingredient found → **NOT ALLOWED** (regardless of percentage/product type)

**Annex III Check (Restricted):**
- If ingredient found → Check conditions:
  1. **Percentage compliance:**
     - Parse concentration string: "(a)(i) 8 %(ii) 11 %"
     - Extract: [8.0, 11.0]
     - Check: `requested_percentage <= max_allowed`
  
  2. **Product type compliance:**
     - Match requested product type with allowed types
     - Use similarity matching (threshold: 0.6)
  
  3. **Body parts compliance:**
     - Check if body parts restrictions apply

**Decision Tree:**
```
Is ingredient in Annex II?
  YES → PROHIBITED (not allowed)
  NO  → Is ingredient in Annex III?
          YES → Check percentage & product type
                  Both OK → ALLOWED (with conditions)
                  Either fails → NOT ALLOWED (explain why)
          NO  → NOT LISTED (may be used, subject to general safety)
```

### Step 3: Answer Generation

**Output Structure:**
```python
{
    'status': 'restricted_allowed',  # or 'prohibited', 'restricted_not_allowed', 'not_found'
    'allowed': True,                  # Boolean
    'ingredient': 'Thioglycolic acid',
    'percentage': 10.0,
    'product_type': 'hair waving or straightening products',
    'reason': 'The ingredient is RESTRICTED but ALLOWED under the specified conditions.',
    'conditions': 'Product type: Hair waving or straightening products; Maximum concentration: (a)(i) 8 %(ii) 11 %',
    'compliance_details': {
        'percentage_check': 'Requested 10.0% is within allowed range: 8.0% to 11.0%',
        'product_type_check': 'Product type matches: Hair waving or straightening products'
    },
    'sources': [
        {
            'annex': 'Annex III',
            'reference_number': '2a',
            'chemical_name': 'Thioglycolic acid and its salts',
            'max_concentration': '(a)(i)  8 %(ii)  11 %',
            'product_type': 'Hair waving or straightening products'
        }
    ],
    'regulation_url': 'https://eur-lex.europa.eu/eli/reg/2009/1223#anx_III'
}
```

## AI Usage Summary

### Where AI is Used:

1. **Regulation Extraction** (`extract_regulation.py`)
   - **Model:** GPT-4o
   - **Purpose:** Extract structured data from HTML tables
   - **Why:** Complex table structures, inconsistent formatting
   - **Output:** Structured JSON with all regulation data

2. **Question Parsing** (`answer_questions.py`)
   - **Model:** GPT-4o-mini (default)
   - **Purpose:** Parse natural language questions
   - **Why:** Handle variations in question format
   - **Output:** Structured extraction (ingredient, percentage, product_type)

### Where AI is NOT Used:

- **Rule matching:** Deterministic string matching and similarity algorithms
- **Compliance checking:** Mathematical comparisons (percentage ≤ max)
- **Answer generation:** Template-based with deterministic logic

**Rationale:** Keep the rule engine deterministic and verifiable. AI is only used for:
- Initial data extraction (one-time process)
- Question parsing (input normalization)

## Rule Engine Design Principles

1. **Deterministic:** Same input → same output (except for AI parsing, which is consistent)
2. **Traceable:** Every answer includes source references (Annex + Reference number)
3. **Explainable:** Clear reasons for allowed/prohibited decisions
4. **Verifiable:** Can manually check against regulation source

## Testing Strategy

See `test_rule_engine.py` for comprehensive test cases covering:
- Prohibited substances (Annex II)
- Restricted substances - allowed cases
- Restricted substances - not allowed cases
- Edge cases (missing data, variations in naming)


