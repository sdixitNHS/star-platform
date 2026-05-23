import pandas as pd
import numpy as np
import json
import io
import pypdf
import docx
import os

# Field mappings required by ML Engine
COLUMN_MAPPINGS = {
    "Full Name": "Name",
    "Age Group": "What is your current age? Select one",
    "Annual Income": "What is your total approximate annual household income before taxes? Select one",
    "Number of Children": "How many children live in your household full-time? Select one",
    "Marital Status": "Which of the following best describes your current status? Select one",
    "Preferred State": "State"
}

# Controlled vocabularies for ML Model
VALID_AGE_GROUPS = ['Under 18', '18-24', '25-39', '40-54', '55-64', '65-74', '75 or older']
VALID_INCOMES = ['Under $40,000 per year', '$40,000 - $50,000 per year', '$50,001 - $65,001 per year', '$65,001-75,000 per year', '$75,001-$100,000 per year', '$100,001-$150,000 per year', '$150,001-$200,000 per year', '$200,001-$250,000 per year', '$250,001-$400,000 per year', 'More than $400,000 per year']
VALID_CHILDREN = ['None', 'None, but we\'re currently expecting', 'One', 'Two', 'Three', 'Four', 'Five or more']
VALID_STATES = ["FL", "TX", "CA", "NC", "CO", "PA", "OH", "AZ", "NV", "WV"]
VALID_MARITAL = ['Married (1st marriage) or 1st domestic partnership', 'Single, never married', 'Remarried or subsequent domestic partnership', 'Divorced', 'Widowed']

def sanitize_na(df):
    """
    Replace all pandas NA sentinels (pd.NA, pd.NaT, None) with np.nan
    so scikit-learn SimpleImputer never encounters pd.NA, which raises
    'TypeError: boolean value of NA is ambiguous'.
    """
    # Convert any pandas StringDtype / nullable-integer columns to plain object dtype
    # so np.nan can live there without triggering NA sentinel comparisons.
    for col in df.columns:
        if hasattr(df[col], 'dtype') and hasattr(df[col].dtype, 'numpy_dtype'):
            # Pandas extension array (StringDtype, Int64Dtype, etc.) → plain object
            df[col] = df[col].astype(object)
    # Replace every NA/None/NaT with float np.nan
    df = df.where(df.notna(), other=np.nan)
    return df


def standardize_dataframe(df):
    """Ensure dataframe has the correct column names for the ML model"""
    # Rename matching columns if they use the clean names
    rename_dict = {}
    for clean_name, messy_name in COLUMN_MAPPINGS.items():
        if clean_name in df.columns:
            rename_dict[clean_name] = messy_name

    df = df.rename(columns=rename_dict)

    # Ensure all required columns exist — use np.nan, NOT pd.NA
    for messy_name in COLUMN_MAPPINGS.values():
        if messy_name not in df.columns:
            df[messy_name] = np.nan

    # Sanitize: remove all pd.NA / pd.NaT sentinels sklearn can't handle
    df = sanitize_na(df)
    return df

def parse_csv(uploaded_file):
    """Parse bulk leads from a CSV file"""
    try:
        df = pd.read_csv(uploaded_file)
        df = standardize_dataframe(df)
        return df, None
    except Exception as e:
        return None, f"Error parsing CSV: {str(e)}"

def extract_text_from_file(uploaded_file, file_type):
    """Extract raw text from PDF or DOCX"""
    text = ""
    try:
        if file_type == "pdf":
            pdf_reader = pypdf.PdfReader(uploaded_file)
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
        elif file_type == "docx":
            doc = docx.Document(uploaded_file)
            for para in doc.paragraphs:
                text += para.text + "\n"
    except Exception as e:
        print(f"Extraction error: {e}")
    return text

def parse_unstructured_document(uploaded_file, file_type, api_key):
    """Parse bulk leads from PDF/DOCX using Gemini"""
    if not api_key or api_key == "YOUR_API_KEY_HERE":
        api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return None, "A valid Gemini API key is required to parse PDF/DOCX files."

    # Extract text
    raw_text = extract_text_from_file(uploaded_file, file_type)
    if not raw_text.strip():
        return None, "No text could be extracted from the document."

    prompt = f"""
You are a reliable data extraction API. I am giving you the raw text of a document containing information about multiple prospective home buyers (leads). 
Extract all leads found in the text and return them as a strict JSON array of objects.

Output FORMAT:
[
  {{
    "Full Name": "...",
    "Age Group": "...",
    "Annual Income": "...",
    "Number of Children": "...",
    "Marital Status": "...",
    "Preferred State": "..."
  }}
]

RULES FOR EXTRACTION:
For each person, you MUST map their attributes to EXACTLY one of the valid choices below. If unsure, pick the closest logical mapping. If data is entirely missing for a field, output null.

Valid Ages: {VALID_AGE_GROUPS}
Valid Incomes: {VALID_INCOMES}
Valid Children: {VALID_CHILDREN}
Valid Marital Status: {VALID_MARITAL}
Valid States: {VALID_STATES}

RAW DOCUMENT TEXT:
{raw_text[:25000]}

Remember: return ONLY standard, valid JSON array. Do not include markdown like ```json ... ```.
"""

    try:
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-2.5-flash')
        response = model.generate_content(prompt)
        
        raw_output = response.text.strip()
        if raw_output.startswith("```json"):
            raw_output = raw_output[7:]
        if raw_output.startswith("```"):
            raw_output = raw_output[3:]
        if raw_output.endswith("```"):
            raw_output = raw_output[:-3]
            
        data = json.loads(raw_output.strip())
        
        if not isinstance(data, list):
            return None, "Extracted data was not a list of records."
            
        # Convert to Pandas DataFrame
        df = pd.DataFrame(data)
        df = standardize_dataframe(df)
        return df, None
        
    except Exception as e:
        return None, f"Failed to extract structured data from document: {str(e)}"
