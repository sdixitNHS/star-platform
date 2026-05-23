import pandas as pd
import re

def clean_column_names(df):
    """Remove \xa0 and extra whitespace from column names"""
    df.columns = [re.sub(r'\s+', ' ', col.replace('\xa0', ' ')).strip() for col in df.columns]
    return df

def normalize_builder_name(name):
    """Normalize builder names for better matching"""
    if pd.isna(name):
        return ""
    name = str(name).lower().strip()
    for suffix in [' homes', ' builders', ' homes ', ' builders ']:
        name = name.replace(suffix, '')
    return name.strip()

def extract_community_from_url(url):
    """Extract community name from URL"""
    if pd.isna(url):
        return None
    parts = str(url).split('/')
    for i, part in enumerate(parts):
        if part in ['homes', 'communities'] and i+1 < len(parts):
            community = parts[i+1].replace('-', ' ').title()
            return community
    return None

def extract_location_from_url(url):
    """Extract city/region from URL for Maronda and other builders"""
    if pd.isna(url):
        return None
    try:
        parts = str(url).split('/')
        # For Maronda: /pa/pittsburgh/new-homes...
        if 'marondahomes.com' in str(url):
            # Find state code and city
            for i, part in enumerate(parts):
                if len(part) == 2 and part.isalpha():  # State code like 'pa', 'ga'
                    if i+1 < len(parts) and parts[i+1] not in ['new-homes', 'new-homes-for-sale']:
                        city = parts[i+1].replace('-', ' ').title()
                        state = part.upper()
                        return f"{city}, {state}"
        # For Toll Brothers and others: extract from URL path
        for i, part in enumerate(parts):
            if part in ['homes', 'com'] and i+2 < len(parts):
                location = parts[i+2].replace('-', ' ').title()
                return location
    except:
        pass
    return None

def get_state_from_division(division):
    """Extract state from division string"""
    if pd.isna(division):
        return ""
    division = str(division).lower()
    state_map = {
        'columbus': 'OH', 'orlando': 'FL', 'jacksonville': 'FL', 
        'tampa': 'FL', 'raleigh': 'NC', 'charlotte': 'NC',
        'denver': 'CO', 'austin': 'TX', 'dallas': 'TX',
        'phoenix': 'AZ', 'las vegas': 'NV', 'sacramento': 'CA',
        'west virginia': 'WV', 'wv': 'WV'
    }
    for key, value in state_map.items():
        if key in division:
            return value
    return ""
