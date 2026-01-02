#!/usr/bin/env python3
import requests
from bs4 import BeautifulSoup
import json
import os
from openai import OpenAI
import time

base_url = "https://eur-lex.europa.eu/eli/reg/2009/1223"
CHUNK_SIZE = 50
MAX_ROWS = 100

# Get OpenAI API key
api_key = os.getenv('OPENAI_API_KEY')
if not api_key:
    api_key = input("Enter your OpenAI API key: ")

client = OpenAI(api_key=api_key)

# Fetch the page
response = requests.get(base_url, headers={'User-Agent': 'Mozilla/5.0'})
soup = BeautifulSoup(response.text, 'html.parser')

def extract_annex(annex_id, annex_name, column_mapping, json_schema_config):
    """Extract data from an annex section."""
    print(f"\n=== Extracting {annex_name} ===")
    
    annex = soup.find(id=annex_id) or soup.find('a', {'name': annex_id})
    if not annex:
        for elem in soup.find_all(['h2', 'h3', 'h4', 'div', 'p']):
            if annex_name in elem.get_text():
                annex = elem
                break
    
    all_data = []
    
    if annex:
        parent = annex.find_parent() if annex.name in ['a', 'span'] else annex
        tables = parent.find_all_next('table', limit=20) if parent else []
        
        for table_idx, table in enumerate(tables):
            rows = table.find_all('tr')
            if len(rows) < 3:
                continue
            
            parsed_rows = []
            for row in rows:
                cells = [cell.get_text(strip=True) for cell in row.find_all(['td', 'th'])]
                if cells:
                    parsed_rows.append(cells)
            
            header_rows = parsed_rows[:3]
            data_rows = parsed_rows[3:]
            data_rows = data_rows[:MAX_ROWS]
            
            if len(header_rows) >= 3:
                third_row = [cell.lower() for cell in header_rows[2]]
                first_row = [cell.lower() for cell in header_rows[0]]
                second_row = [cell.lower() for cell in header_rows[1]]
                
                # Find column indices - try third row first (letters), then check other rows for column names
                col_indices = {}
                for col_name, col_letter in column_mapping.items():
                    idx = -1
                    # Try to find by letter in third row
                    if col_letter in third_row:
                        idx = third_row.index(col_letter)
                    # If not found, try to find by column name in header rows
                    elif col_name.lower() in first_row:
                        idx = first_row.index(col_name.lower())
                    elif col_name.lower() in second_row:
                        idx = second_row.index(col_name.lower())
                    # Try partial matches for Producttype
                    elif "producttype" in col_name.lower():
                        for i, cell in enumerate(first_row + second_row):
                            if "product" in cell or "type" in cell:
                                idx = i % len(first_row)  # Get index in original row
                                break
                    col_indices[col_name] = idx
                
                # Check if most required columns found (allow some flexibility)
                required_cols = len([idx for idx in col_indices.values() if idx >= 0])
                if required_cols >= len(column_mapping) * 0.7:  # At least 70% of columns found
                    table_data = {
                        "headers": {
                            "row1": header_rows[0],
                            "row2": header_rows[1],
                            "row3": header_rows[2]
                        },
                        "data_rows": []
                    }
                    
                    total_chunks = (len(data_rows) + CHUNK_SIZE - 1) // CHUNK_SIZE
                    print(f"Processing table {table_idx + 1}, {len(data_rows)} rows in {total_chunks} chunks...")
                    
                    for chunk_idx in range(0, len(data_rows), CHUNK_SIZE):
                        chunk_rows = data_rows[chunk_idx:chunk_idx + CHUNK_SIZE]
                        table_data["data_rows"] = chunk_rows
                        
                        # Build column description and prompt based on annex type
                        if annex_name == "Annex III":
                            prompt = f"""Extract table data from Annex III of Regulation (EC) No 1223/2009.

IMPORTANT: Annex III substances often have MULTIPLE ROWS for different conditions of use.
- KEEP the full Reference number exactly as shown (including letters like "2a", "2b", "3", etc.)
- Group rows that have the SAME Chemical name AND Reference number
- For each unique substance (same reference + same chemical name), create ONE entry with an array of "Conditions of use and warnings"
- Each condition should include: Product type/body parts, Maximum concentration, and Other

Table structure:
- Column a: Reference number (PRESERVE EXACTLY including any letters)
- Column b: Chemical name/INN
- Column c: Name of Common Ingredients Glossary
- Column d: CAS number
- Column e: EC number
- Column f: Product type, body parts (may span multiple rows for same substance)
- Column g: Maximum concentration in ready for use preparation (may span multiple rows)
- Column h: Other (may span multiple rows)

Table data (JSON):
{json.dumps(table_data, indent=2, ensure_ascii=False)}

Group rows ONLY if they have the exact same Reference number AND Chemical name. Preserve reference numbers exactly as they appear."""
                        else:
                            col_desc = {k: f"{v} (index {col_indices[k]})" for k, v in column_mapping.items()}
                            prompt = f"""Extract table data from {annex_name} of Regulation (EC) No 1223/2009.

Column mapping:
{json.dumps(col_desc, indent=2)}

Table data (JSON):
{json.dumps(table_data, indent=2, ensure_ascii=False)}

Extract all data rows from the table."""

                        try:
                            response = client.chat.completions.create(
                                model="gpt-4o",
                                messages=[
                                    {"role": "system", "content": "You are a JSON extraction expert. Extract table data according to the provided schema."},
                                    {"role": "user", "content": prompt}
                                ],
                                response_format={
                                    "type": "json_schema",
                                    "json_schema": json_schema_config
                                },
                                temperature=0
                            )
                            
                            result = json.loads(response.choices[0].message.content)
                            chunk_data = result.get("data", [])
                            all_data.extend(chunk_data)
                            
                            print(f"  Chunk {chunk_idx // CHUNK_SIZE + 1}/{total_chunks}: {len(chunk_data)} entries (Total: {len(all_data)})")
                            
                            if len(all_data) >= MAX_ROWS:
                                all_data = all_data[:MAX_ROWS]
                                break
                            
                            time.sleep(0.5)
                            
                        except Exception as e:
                            print(f"  Error processing chunk {chunk_idx // CHUNK_SIZE + 1}: {e}")
                            continue
                    
                    if len(all_data) >= MAX_ROWS:
                        break
    
    return all_data

# Annex II schema
annex_ii_schema = {
    "name": "annex_ii_extraction",
    "strict": True,
    "schema": {
        "type": "object",
        "properties": {
            "data": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "Reference number": {"type": "string"},
                        "Chemical name/INN": {"type": "string"},
                        "CAS number": {"type": "string"},
                        "EC number": {"type": "string"}
                    },
                    "required": ["Reference number", "Chemical name/INN", "CAS number", "EC number"],
                    "additionalProperties": False
                }
            }
        },
        "required": ["data"],
        "additionalProperties": False
    }
}

# Annex III schema - allows arrays for conditions that can have multiple rows
annex_iii_schema = {
    "name": "annex_iii_extraction",
    "strict": True,
    "schema": {
        "type": "object",
        "properties": {
            "data": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "Reference number": {"type": "string"},
                        "Chemical name/INN": {"type": "string"},
                        "Name of Common Ingredients Glossary": {"type": "string"},
                        "CAS number": {"type": "string"},
                        "EC number": {"type": "string"},
                        "Conditions of use and warnings": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "Product type, body parts": {"type": "string"},
                                    "Maximum concentration in ready for use preparation": {"type": "string"},
                                    "Other": {"type": "string"}
                                },
                                "required": ["Product type, body parts", "Maximum concentration in ready for use preparation", "Other"],
                                "additionalProperties": False
                            }
                        }
                    },
                    "required": ["Reference number", "Chemical name/INN", "Name of Common Ingredients Glossary",
                                "CAS number", "EC number", "Conditions of use and warnings"],
                    "additionalProperties": False
                }
            }
        },
        "required": ["data"],
        "additionalProperties": False
    }
}

# Extract Annex II
annex_ii_mapping = {
    "Reference number": "a",
    "Chemical name/INN": "b",
    "CAS number": "c",
    "EC number": "d"
}
annex_ii_data = extract_annex("anx_II", "Annex II", annex_ii_mapping, annex_ii_schema)

# Extract Annex III
# Columns: a=Reference number, b=Chemical name/INN, c=Name of Common Ingredients Glossary,
# d=CAS number, e=EC number, f=Product type/body parts, g=Maximum concentration, h=Other
# Note: Annex III has multiple rows per substance for different conditions
annex_iii_mapping = {
    "Reference number": "a",
    "Chemical name/INN": "b",
    "Name of Common Ingredients Glossary": "c",
    "CAS number": "d",
    "EC number": "e",
    "Product type, body parts": "f",
    "Maximum concentration": "g",
    "Other": "h"
}
annex_iii_data = extract_annex("anx_III", "Annex III", annex_iii_mapping, annex_iii_schema)

# Save to files
os.makedirs('regulations', exist_ok=True)

with open('regulations/annex_ii_tables.json', 'w', encoding='utf-8') as f:
    json.dump({"url": f"{base_url}#anx_II", "annex_ii": annex_ii_data}, f, indent=2, ensure_ascii=False)

with open('regulations/annex_iii_tables.json', 'w', encoding='utf-8') as f:
    json.dump({"url": f"{base_url}#anx_III", "annex_iii": annex_iii_data}, f, indent=2, ensure_ascii=False)

print(f"\n=== Summary ===")
print(f"Annex II: {len(annex_ii_data)} entries saved to regulations/annex_ii_tables.json")
print(f"Annex III: {len(annex_iii_data)} entries saved to regulations/annex_iii_tables.json")
