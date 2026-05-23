"""
One-shot script to fix src.* imports and st.* references in the services/ folder.
Run once: python patch_services.py
"""
import re, os

SERVICES = os.path.join(os.path.dirname(__file__), "services")

REPLACEMENTS = [
    # import fixes
    (r'from src\.utils\.helpers import',          'from services.helpers import'),
    (r'from src\.logic\.amenities_engine import', 'from services.amenities_engine import'),
    (r'from src\.logic\.matchmaker import',       'from services.matchmaker import'),
    (r'from src\.logic\.content_creator import',  'from services.content_creator import'),
    (r'from src\.ui\.email_template import',      'from services.email_template import'),
    (r'import streamlit as st\n?',                ''),
    # Streamlit calls → safe no-ops
    (r'st\.error\((.+?)\)',                       r'print("ERROR:", \1)'),
    (r'st\.warning\((.+?)\)',                     r'print("WARN:", \1)'),
    (r'st\.spinner\((.+?)\)',                     r'open("/dev/null")'),  # context manager stub; rare
    # CSV paths — point to data/ sub-dir (backend is CWD when uvicorn runs)
    (r'"TCP_Final_Master_2025\.csv"',             '"data/TCP_Final_Master_2025.csv"'),
    (r"'TCP_Final_Master_2025\.csv'",             "'data/TCP_Final_Master_2025.csv'"),
    (r'"Daily_Inventory\.csv"',                   '"data/Daily_Inventory.csv"'),
    (r"'Daily_Inventory\.csv'",                   "'data/Daily_Inventory.csv'"),
]

for fname in os.listdir(SERVICES):
    if not fname.endswith(".py"):
        continue
    path = os.path.join(SERVICES, fname)
    text = open(path).read()
    original = text
    for pattern, repl in REPLACEMENTS:
        text = re.sub(pattern, repl, text)
    if text != original:
        open(path, "w").write(text)
        print(f"Patched {fname}")
    else:
        print(f"No changes: {fname}")

print("Done.")
