import os
import re
import collections
import pandas as pd
from services.helpers import clean_column_names, normalize_builder_name, extract_community_from_url, extract_location_from_url

# ── Community rotation cache ──────────────────────────────────────────────────
# Tracks recently recommended community names per (state, builder) pair so each
# run surfaces different names from the same state inventory pool.
# Key  : "STATE:builder_norm"  (e.g. "AZ:maronda")
# Value: deque of lowercase community names shown recently (auto-evicts oldest)
_ROTATION_CACHE_SIZE = 15
_rotation_cache: dict = {}


def _pick_fresh_communities(df: pd.DataFrame, cache_key: str, n: int = 3) -> pd.DataFrame:
    """
    Return up to n rows from df, preferring communities NOT seen recently for
    this cache_key. Adds selected names to the rotation cache.
    When the full pool has been cycled through, the cache resets automatically.
    df must already be filtered to the correct state — no national supplement added.
    """
    cache = _rotation_cache.setdefault(
        cache_key, collections.deque(maxlen=_ROTATION_CACHE_SIZE)
    )
    unique_df = df.drop_duplicates(subset=['name']).reset_index(drop=True)
    if unique_df.empty:
        return unique_df

    shown = set(cache)
    fresh = unique_df[~unique_df['name'].str.lower().str.strip().isin(shown)]

    # Cycled through everything → reset and use full pool
    if fresh.empty:
        cache.clear()
        fresh = unique_df

    n_pick = min(n, len(fresh))
    selected = fresh.sample(n=n_pick, random_state=None)

    for name in selected['name'].str.lower().str.strip():
        cache.append(name)

    return selected

# Patterns that indicate the 'name' field is a URL path, floor plan, or individual home listing —
# NOT an actual community name. Applied AFTER _extract_community_name runs.
_NAME_JUNK_PATTERNS = (
    # URL/tech artifacts
    ".html", ".htm", ".php", ".aspx",
    "new-homes-for-sale", "find-your-home", "available-homes",
    "quick-move-in", "/homes", "search-results",
    "floorplans", "360-tours", "photo-gallery", "design-center",
    "new-home-store",
    # Individual home / floor plan rows (not communities)
    "quick move in", "quick move-in",
    "model home", "model home design",
    "area communities",
    "at nolte farms by",
    "ronan model",
)

def _is_junk_name(name_str):
    """Returns True if the inventory 'name' field looks like a URL path or individual home listing."""
    if not name_str or len(str(name_str).strip()) < 4:
        return True
    lo = str(name_str).lower().strip()
    return any(pat in lo for pat in _NAME_JUNK_PATTERNS)

# Matches verbose community header rows used by Toll Brothers:
# "New Home Community Rivington by Toll Brothers in Danbury, CT"
# "New Condo Community Rivington Landing in Danbury, CT"
# "55+ Community Regency at Kensico Ridge in Westchester County, NY"
# "New 55 & Over Community Regency at Pearl River in Pearl River, NY"
_TB_COMMUNITY_RE = re.compile(
    r'^(?:new\s+)?(?:home\s+|condo\s+|townhomes?\s+|55\s*(?:\+|&\s*over)\s+)?'
    r'community\s+(.+?)\s+(?:by\s+toll\s+brothers\s+)?in\s+',
    re.IGNORECASE,
)
_TB_BUILDER_SUFFIX_RE = re.compile(r'\s+by\s+toll\s+brothers\s*$', re.IGNORECASE)

def _extract_community_name(raw: str) -> str:
    """
    Extract the real community name from verbose builder formats before junk filtering.
    Toll Brothers header: 'New Home Community Rivington by Toll Brothers in Danbury, CT'
                        → 'Rivington'
    Simple names (Maronda, Challenger, etc.) are returned unchanged.
    """
    s = str(raw).strip()
    m = _TB_COMMUNITY_RE.match(s)
    if m:
        name = m.group(1).strip()
        name = _TB_BUILDER_SUFFIX_RE.sub('', name).strip()
        return name if len(name) >= 3 else s
    return s

# The primary builder — always recommended as Top Builder
PRIMARY_BUILDER = "Maronda Homes"
PRIMARY_BUILDER_NORMALIZED = "maronda"

# All NHS partner builders — only these appear in matchmaking/email recommendations
PARTNER_BUILDER_NAMES = [
    "Maronda Homes", "Challenger Homes", "Hayden Homes", "Toll Brothers",
    "Simplicity Homes", "Garman Builders", "Creative Homes", "Vantage Homes",
    "National Builder Group",
]
_PARTNER_BUILDER_NORMS = frozenset(normalize_builder_name(b) for b in PARTNER_BUILDER_NAMES)

# Map of known builder domain keywords to their normalized name
BUILDER_DOMAIN_MAP = {
    "marondahomes.com": "maronda",
    "maronda.com": "maronda",
    "hayden": "hayden",
    "smmhome": "smith douglas",
    "smithdouglas": "smith douglas",
    "lennar": "lennar",
    "drhorton": "dr horton",
    "pulte": "pulte",
    "khov": "k. hovnanian",
    "meritage": "meritage",
    "mattamy": "mattamy",
    "davidweekley": "david weekley",
    "taylormorrison": "taylor morrison",
    "astonwoods": "aston woods",
    "ashtonwoods": "ashton woods",
    "newmark": "newmark",
    "calatlantic": "calatlantic",
    "sienahomes": "siena homes",
}

# Map full state names to 2-letter codes
STATE_NAME_TO_CODE = {
    "alabama": "AL", "alaska": "AK", "arizona": "AZ", "arkansas": "AR",
    "california": "CA", "colorado": "CO", "connecticut": "CT", "delaware": "DE",
    "florida": "FL", "georgia": "GA", "hawaii": "HI", "idaho": "ID",
    "illinois": "IL", "indiana": "IN", "iowa": "IA", "kansas": "KS",
    "kentucky": "KY", "louisiana": "LA", "maine": "ME", "maryland": "MD",
    "massachusetts": "MA", "michigan": "MI", "minnesota": "MN", "mississippi": "MS",
    "missouri": "MO", "montana": "MT", "nebraska": "NE", "nevada": "NV",
    "new hampshire": "NH", "new jersey": "NJ", "new mexico": "NM", "new york": "NY",
    "north carolina": "NC", "north dakota": "ND", "ohio": "OH", "oklahoma": "OK",
    "oregon": "OR", "pennsylvania": "PA", "rhode island": "RI", "south carolina": "SC",
    "south dakota": "SD", "tennessee": "TN", "texas": "TX", "utah": "UT",
    "vermont": "VT", "virginia": "VA", "washington": "WA", "west virginia": "WV",
    "wisconsin": "WI", "wyoming": "WY",
    # Handle common typos in the data
    "utha": "UT",
}

# Reverse map: 2-letter codes → full lowercase name (for matching lead state codes to CSV full names)
STATE_CODE_TO_NAME = {v: k for k, v in STATE_NAME_TO_CODE.items()}

def detect_builder_from_url(url):
    """Check the inventory row URL to definitively identify the builder.
    Returns normalized builder name if detected, else empty string."""
    if not url or pd.isna(url):
        return ""
    url_lower = str(url).lower()
    for domain_keyword, builder_name in BUILDER_DOMAIN_MAP.items():
        if domain_keyword in url_lower:
            return builder_name
    return ""

def load_inventory():
    """Load and preprocess Daily_Inventory.csv — Maronda Homes focused inventory."""
    try:
        inv_df = pd.read_csv("data/Daily_Inventory.csv")
        inv_df = clean_column_names(inv_df)

        # --- Column Mapping for Daily_Inventory.csv schema ---
        # Expected columns: builder_name, record_type, status, community_names,
        #                    city, state, image_url, community_url, section
        cols_lower = {c.lower().strip(): c for c in inv_df.columns}
        rename_map = {}

        # Community name: prefer community_names, then community_name, then community
        if 'community_names' in cols_lower:
            rename_map[cols_lower['community_names']] = 'name'
        elif 'community_name' in cols_lower:
            rename_map[cols_lower['community_name']] = 'name'
        elif 'community' in cols_lower:
            rename_map[cols_lower['community']] = 'name'

        # Builder: prefer builder_name, then builder
        if 'builder_name' in cols_lower:
            rename_map[cols_lower['builder_name']] = 'builder'

        # URL: prefer community_url, then url
        if 'community_url' in cols_lower:
            rename_map[cols_lower['community_url']] = 'url'

        if rename_map:
            inv_df = inv_df.rename(columns=rename_map)

        # Add empty url column if not present
        if 'url' not in inv_df.columns:
            inv_df['url'] = ''

        # --- Filter: keep community + available_home records (exclude sold) ---
        active_statuses = ['for sale', 'coming soon', 'under contract']
        if 'status' in inv_df.columns:
            inv_df = inv_df[
                inv_df['status'].str.lower().str.strip().isin(active_statuses) |
                inv_df['status'].isna()
            ].copy()

        # --- State normalization: Daily_Inventory uses full state names → 2-letter codes ---
        def normalize_state(val):
            if pd.isna(val) or str(val).strip() == '':
                return ''
            v = str(val).strip()
            # Already a 2-letter code
            if len(v) == 2 and v.isalpha():
                return v.upper()
            # Full name → code
            return STATE_NAME_TO_CODE.get(v.lower(), '')

        inv_df['state'] = inv_df['state'].apply(normalize_state)
        # Drop rows where state couldn't be resolved
        inv_df = inv_df[inv_df['state'] != ''].reset_index(drop=True)

        # --- Builder normalization ---
        inv_df['builder_normalized'] = inv_df['builder'].apply(normalize_builder_name)

        # --- Keep only NHS partner builders ---
        inv_df = inv_df[inv_df['builder_normalized'].isin(_PARTNER_BUILDER_NORMS)].reset_index(drop=True)

        # --- Normalize verbose community names (e.g. Toll Brothers header rows) ---
        # Must run before junk filter so extracted names are evaluated, not the raw verbose strings.
        inv_df['name'] = inv_df['name'].apply(_extract_community_name)

        # --- Filter junk names ---
        inv_df = inv_df[~inv_df['name'].apply(_is_junk_name)].reset_index(drop=True)

        print(f"DEBUG: Loaded {len(inv_df)} active records from Daily_Inventory.csv")
        print(f"DEBUG: Builders: {sorted(inv_df['builder'].dropna().unique())}")
        print(f"DEBUG: States (normalized): {sorted(inv_df['state'].unique())}")

        return inv_df
    except FileNotFoundError:
        print("ERROR:", "Inventory file 'data/Daily_Inventory.csv' not found.")
        return None


def get_available_states(inventory_df):
    """Return sorted list of 2-letter state codes that have communities in the inventory."""
    if inventory_df is None or inventory_df.empty:
        return []
    return sorted(inventory_df['state'].dropna().unique().tolist())

from services.amenities_engine import get_community_enrichment_data, scrape_builder_community_page

def match_communities(pred_df, inventory_df, api_key=None, api_url=None):
    """Get communities from inventory matching the ML-predicted builder, filtered by State.

    Priority order:
    1. ML-predicted builder communities in the lead's preferred state
    2. ML-predicted builder communities nationally (if no state match)
    3. Any builder in the lead's preferred state (fallback)
    4. All national inventory (last resort)
    """
    if inventory_df is None:
        return ["NO_MATCH_FOUND"] * len(pred_df)

    matched_list = []

    for idx, row in pred_df.iterrows():
        pred_community = str(row.get('Community', ''))
        lead_state = str(row.get('State', ''))
        if lead_state == "No Preferred":
            lead_state = ""

        # Get the ML-predicted builder and normalize it for matching
        predicted_builder_raw = str(row.get('Builder_Choice_1', row.get('Builder Name', ''))).strip()
        predicted_builder_norm = normalize_builder_name(predicted_builder_raw)

        builder_homes = pd.DataFrame()
        final_builder = predicted_builder_raw or "Available Builders"
        is_national_fallback = False
        is_state_fallback = False

        # ---- PRIORITY 1: Predicted builder in lead's state ----
        if predicted_builder_norm and lead_state:
            match_in_state = inventory_df[
                (inventory_df['state'] == lead_state) &
                (inventory_df['builder_normalized'] == predicted_builder_norm)
            ]
            if not match_in_state.empty:
                builder_homes = match_in_state.copy()

        # ---- PRIORITY 2: Any builder in lead's state ----
        if builder_homes.empty and lead_state:
            state_homes = inventory_df[inventory_df['state'] == lead_state]
            if not state_homes.empty:
                builder_homes = state_homes.copy()
                unique_builders = builder_homes['builder'].dropna().unique()
                final_builder = ', '.join(unique_builders) if len(unique_builders) > 0 else "Available Builders"
                is_national_fallback = False
                is_state_fallback = True

        # ---- PRIORITY 3: Predicted builder nationally (if no preferred state or state is empty) ----
        if builder_homes.empty and predicted_builder_norm:
            match_national = inventory_df[
                inventory_df['builder_normalized'] == predicted_builder_norm
            ]
            if not match_national.empty:
                builder_homes = match_national.copy()
                is_national_fallback = True

        # ---- PRIORITY 4: All national inventory (absolute fallback) ----
        if builder_homes.empty:
            builder_homes = inventory_df.copy()
            final_builder = "National Inventory"
            is_national_fallback = True

        communities = []
        actual_builders = set()

        if len(builder_homes) > 0:
            # Rotation cache ensures different community names surface each run,
            # cycling through the full state pool before repeating any name.
            rotation_key = f"{lead_state}:{predicted_builder_norm or 'any'}"
            selected_homes = _pick_fresh_communities(builder_homes, rotation_key, n=9)
            seen_names = set()

            for _, home in selected_homes.iterrows():
                if len(communities) >= 3:
                    break  # We have our 3 communities

                home_url = str(home.get('url', ''))

                # Use builder directly from the row
                if home_url and home_url not in ('', 'nan'):
                    url_detected_builder = detect_builder_from_url(home_url)
                    home_builder = (url_detected_builder.title() + ' Homes') if url_detected_builder else str(home.get('builder', final_builder))
                else:
                    home_builder = str(home.get('builder', final_builder))

                if home_builder and home_builder != "Available Builders" and home_builder != "National Inventory":
                    actual_builders.add(home_builder)

                home_name = str(home.get('name', ''))
                home_state = str(home.get('state', lead_state) or lead_state or 'FL')

                # Include city if available
                home_city = str(home.get('city', '')) if 'city' in home.index else ''

                # Deduplicate on community name
                dedup_key = home_name.lower().strip()
                if dedup_key in seen_names or not dedup_key:
                    continue
                seen_names.add(dedup_key)

                try:
                    if home_city and home_city not in ('', 'nan'):
                        address = f"{home_name}, {home_city}, {home_state}"
                    elif home_name and not _is_junk_name(home_name):
                        address = f"{home_name}, {home_state}"
                    else:
                        address = home_state

                    price = home.get('price', 'Contact for pricing')
                    beds = home.get('beds', 'Contact for details')

                    # Call Gemini for full JSON enrichment
                    enrichment_data = get_community_enrichment_data(
                        builder=home_builder,
                        address=address,
                        url=home_url,
                        state=home.get('state', lead_state),
                        api_key=api_key,
                        api_url=api_url
                    )

                    official_name = enrichment_data.get('official_community_name', home_name or 'Premium Community')

                    # ── AI Community URL Discovery ───────────────────────
                    ai_url = enrichment_data.get('official_builder_url', '')
                    if ai_url and str(ai_url).startswith('http'):
                        final_home_url = str(ai_url).strip()
                    else:
                        final_home_url = home_url

                    # Use image_url from the CSV if available
                    home_image = str(home.get('image_url', '')) if 'image_url' in home.index else ''

                    # Scrape the builder's own community page for real marketing copy
                    builder_description = scrape_builder_community_page(final_home_url)

                    communities.append({
                        'community_name': str(official_name).title(),
                        'address': address,
                        'state': home_state,
                        'builder': home_builder,
                        'url': final_home_url,
                        'image_url': home_image if home_image not in ('', 'nan') else '',
                        'price': str(price) if pd.notna(price) else 'Contact for pricing',
                        'beds': str(beds) if pd.notna(beds) else 'Contact for details',
                        'amenities': enrichment_data.get('top_amenities', []),
                        'schools': enrichment_data.get('schools', []),
                        'walk_score': enrichment_data.get('walk_score', ''),
                        'commute_time': enrichment_data.get('commute_time', ''),
                        'local_hotspot': enrichment_data.get('local_hotspot', ''),
                        'lifestyle_tags': enrichment_data.get('lifestyle_tags', []),
                        'community_character': enrichment_data.get('community_character', ''),
                        'builder_description': builder_description,
                    })
                except Exception as _community_err:
                    print(f"DEBUG MATCH: skipping community '{home_name}' due to error: {_community_err}")

        if communities:
            result = {
                'predicted_community': pred_community,
                'predicted_builder': PRIMARY_BUILDER,  # Always Maronda as the predicted builder label
                'actual_predicted_builder_norm': predicted_builder_norm if predicted_builder_norm else PRIMARY_BUILDER,
                'available_communities': communities,
                'total_found': len(communities),
                'national_fallback': is_national_fallback,
                'state_fallback': is_state_fallback,
                'actual_builders': list(actual_builders)
            }
            matched_list.append(str(result))
        else:
            matched_list.append("NO_MATCH_FOUND")

    return matched_list



def get_trending_builders_in_state(state: str, lead_interest: str = "", api_key: str = None, api_url: str = None) -> list:
    """
    Use Gemini to discover 2–3 new home builders currently trending in the given state
    that may NOT be present in the daily inventory file.

    Returns a list of dicts:
    [{"builder_name": str, "communities": [str], "why_trending": str}, ...]
    """
    import json, time, requests, os

    if not state or state in ('', 'No Preferred'):
        return []

    state_full = STATE_CODE_TO_NAME.get(state.upper(), state)
    interest_hint = f" for buyers interested in {lead_interest}" if lead_interest else ""

    prompt = f"""You are a senior new construction real estate market analyst with deep knowledge of US homebuilder activity.

Which 3 new home builders are currently MOST active and trending in {state_full} ({state}){interest_hint}?
Focus specifically on builders opening new communities, launching new phases, or seeing high buyer traffic in {state} right now.
Do NOT include Maronda Homes in your list — focus on other builders.

For each builder provide:
- Their exact company name as it appears publicly
- 1-2 of their currently active or recently launched community names in {state}
- One clear, specific sentence on why they are trending in this state right now (reference something concrete: price point, school district, location, amenity)

Return ONLY a raw JSON array. No markdown, no extra text.

[
  {{
    "builder_name": "...",
    "communities": ["community name 1", "community name 2"],
    "why_trending": "..."
  }}
]"""

    _api_key = api_key or os.getenv("GEMINI_API_KEY")

    if _api_key and _api_key != "YOUR_API_KEY_HERE":
        try:
            time.sleep(1)
            for model in ["gemini-2.0-flash", "gemini-2.5-flash"]:
                url = (
                    f"https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{model}:generateContent?key={_api_key}"
                )
                resp = requests.post(url, json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": 0.3, "maxOutputTokens": 600}
                }, timeout=30)
                if resp.status_code == 200:
                    raw = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                    if raw.startswith("```json"): raw = raw[7:]
                    if raw.startswith("```"):     raw = raw[3:]
                    if raw.endswith("```"):       raw = raw[:-3]
                    result = json.loads(raw.strip())
                    if isinstance(result, list):
                        return result[:3]
                    break
                elif resp.status_code == 429:
                    continue
        except Exception as e:
            print(f"DEBUG TRENDING_BUILDERS: Gemini failed ({e})")

    # Local LLM fallback
    if api_url:
        try:
            resp = requests.post(
                api_url,
                json={"model": "llama3", "prompt": prompt, "stream": False},
                timeout=60
            )
            if resp.status_code == 200:
                raw = resp.json().get("response", "").strip()
                if raw.startswith("```json"): raw = raw[7:]
                if raw.startswith("```"):     raw = raw[3:]
                if raw.endswith("```"):       raw = raw[:-3]
                result = json.loads(raw.strip())
                if isinstance(result, list):
                    return result[:3]
        except Exception as e:
            print(f"DEBUG TRENDING_BUILDERS: Local LLM failed ({e})")

    # Static fallback — well-known builders active nationally
    print("DEBUG TRENDING_BUILDERS: Using static fallback")
    static = {
        "FL": [
            {"builder_name": "Toll Brothers", "communities": ["Azure at Hacienda Lakes", "Esplanade by the Islands"], "why_trending": "Strong luxury demand in Southwest FL with resort-style amenities and golf communities driving high interest."},
            {"builder_name": "D.R. Horton",   "communities": ["Preserve at Bannon Lakes", "Heron Preserve"],         "why_trending": "Most volume builder in FL, consistently launching affordable phase releases in high-growth suburbs."},
            {"builder_name": "Pulte Homes",    "communities": ["Waterbrooke", "Bridgewater"],                         "why_trending": "Active in Central FL corridors popular with families relocating from Northeast states."},
        ],
        "TX": [
            {"builder_name": "David Weekley Homes", "communities": ["Elyson", "Harvest"],                           "why_trending": "Premium finishes at mid-market price points, very active in Houston and DFW master-planned communities."},
            {"builder_name": "Taylor Morrison",     "communities": ["Meridiana", "Sienna"],                         "why_trending": "Leading energy-efficient home programs and high demand in Austin-Round Rock expansion corridor."},
            {"builder_name": "Perry Homes",         "communities": ["Sweetwater", "Elyson"],                        "why_trending": "Texas-native builder with strong brand trust and fast delivery times in suburban Houston."},
        ],
    }
    return static.get(state.upper(), [
        {"builder_name": "Toll Brothers",   "communities": ["Contact local office"], "why_trending": "National luxury builder with active new phases in major metro markets."},
        {"builder_name": "D.R. Horton",     "communities": ["Contact local office"], "why_trending": "America's largest homebuilder with consistent new community openings across all states."},
        {"builder_name": "Lennar Homes",    "communities": ["Contact local office"], "why_trending": "Strong volume builder launching communities with included smart home packages."},
    ])


# ─────────────────────────────────────────────────────────────────────────────
# TCP-Profile-Driven Multi-Builder Recommendation Engine
# ─────────────────────────────────────────────────────────────────────────────

def match_builders_for_tcp(pred_row, inventory_df, api_key=None, api_url=None):
    """
    Given a single predicted lead row (with Builder_Choice_1/2/3 columns),
    find 2 communities per builder and enrich them via Gemini.

    3-TIER BUILDER STRUCTURE:
      Tier 1 (Anchor)  — Primary NHS client builder (e.g., Maronda Homes)
      Tier 2 (Partner) — Secondary NHS partner builders in inventory (e.g., Hayden, Creative)
      Tier 3 (Context) — 1 external market competitor NOT in inventory (e.g., Lennar, Pulte)
                          sourced via Gemini trending-builder discovery.
                          Flagged with is_external_competitor=True for distinct UI rendering.

    Returns a structured dict:
    {
        "mode": "builder_comparison" | "community_comparison",
        "builders": [
            {
                "builder_name": str,
                "rank": int,
                "tier": 1 | 2 | 3,
                "is_external_competitor": bool,
                "communities": [ community_dict, community_dict ]
            }, ...
        ],
        "best_fit": {
            "builder": str,
            "community_name": str,
            "reason": str
        }
    }
    """
    from services.amenities_engine import get_community_enrichment_data, scrape_builder_community_page

    if inventory_df is None or inventory_df.empty:
        return {"mode": "builder_comparison", "builders": [], "best_fit": {}}

    lead_state = str(pred_row.get('State', '')).strip()
    if lead_state in ('', 'No Preferred', 'nan'):
        lead_state = ''

    # ── Extract top-3 builder choices from ML prediction ─────────────────────
    builder_choices = []
    for i in range(1, 4):
        b = str(pred_row.get(f'Builder_Choice_{i}', '')).strip()
        if b and b.lower() not in ('n/a', 'nan', ''):
            builder_choices.append(b)

    # Fallback: use Builder Name if choices empty
    if not builder_choices:
        fallback = str(pred_row.get('Builder Name', '')).strip()
        if fallback and fallback.lower() not in ('n/a', 'nan', ''):
            builder_choices = [fallback]

    # ── Build state + national pools ─────────────────────────────────────────
    state_pool  = inventory_df[inventory_df['state'] == lead_state].copy() if lead_state else pd.DataFrame()
    nation_pool = inventory_df.copy()
    has_state_pref = bool(lead_state)  # True if the lead specified a preferred state

    def _get_pool_strict(b_norm):
        """Return ONLY state pool for builder when state is preferred.
        If the builder has no inventory in that state → return empty DF (skip this builder).
        If no state preference → return national pool."""
        if has_state_pref and not state_pool.empty:
            sp = state_pool[state_pool['builder_normalized'] == b_norm]
            return sp  # may be empty — caller decides whether to skip
        # No state preference → allow full national search
        return nation_pool[nation_pool['builder_normalized'] == b_norm]

    def _get_pool_national(b_norm):
        """National fallback pool for a specific builder."""
        return nation_pool[nation_pool['builder_normalized'] == b_norm]

    # ── Collect 2 communities per builder (strict state-first) ───────────────
    builders_data = []
    used_community_names = set()
    skipped_no_state_inv = []  # builders with ML rank but no state inventory

    for rank, raw_name in enumerate(builder_choices, 1):
        b_norm = normalize_builder_name(raw_name)
        pool   = _get_pool_strict(b_norm)
        clean  = pool[~pool['name'].apply(_is_junk_name)].drop_duplicates(subset=['name'])

        # If this builder has no inventory in the preferred state → skip entirely.
        # The state-fill block below will fill the slots with builders that DO
        # have TX (or whatever state) inventory. We no longer force out-of-state
        # communities just because the ML model predicted that builder.
        if clean.empty:
            if has_state_pref:
                skipped_no_state_inv.append((rank, raw_name))
                continue   # ← always skip; no national override
            # No state preference → truly no inventory anywhere for this builder
            continue

        # Rotation cache picks at most 2 communities, preferring ones not shown
        # recently so each run surfaces different names from the same state pool.
        rotation_key = f"{lead_state}:{b_norm}"
        chosen = _pick_fresh_communities(clean, rotation_key, n=2)
        communities = []

        for _, home in chosen.iterrows():
            home_url     = str(home.get('url',  '') or '')
            home_builder = str(home.get('builder', raw_name))
            home_name    = str(home.get('name',  ''))
            home_state   = str(home.get('state', lead_state or ''))
            home_city    = str(home.get('city',  '')) if 'city' in home.index else ''

            # Skip globally duplicate community names
            dedup_key = home_name.lower().strip()
            if dedup_key in used_community_names:
                continue
            used_community_names.add(dedup_key)

            address = (
                f"{home_name}, {home_city}, {home_state}"
                if home_city and home_city not in ('', 'nan')
                else f"{home_name}, {home_state}"
            )

            enrichment = get_community_enrichment_data(
                builder=home_builder, address=address, url=home_url,
                state=home_state, api_key=api_key, api_url=api_url
            )

            official_name = enrichment.get('official_community_name', home_name or 'Premium Community')

            ai_url = enrichment.get('official_builder_url', '')
            if ai_url and str(ai_url).startswith('http'):
                final_home_url = str(ai_url).strip()
            else:
                final_home_url = home_url

            home_image    = str(home.get('image_url', '')) if 'image_url' in home.index else ''
            builder_desc  = scrape_builder_community_page(final_home_url)
            price_raw     = home.get('price', None)
            beds_raw      = home.get('beds',  None)

            communities.append({
                'community_name':      str(official_name).title(),
                'address':             address,
                'state':               home_state,
                'builder':             home_builder,
                'url':                 final_home_url,
                'image_url':           home_image if home_image not in ('', 'nan') else '',
                'price':               str(price_raw) if price_raw is not None and pd.notna(price_raw) else 'Contact for pricing',
                'beds':                str(beds_raw)  if beds_raw  is not None and pd.notna(beds_raw)  else 'Contact for details',
                'amenities':           enrichment.get('top_amenities',       []),
                'schools':             enrichment.get('schools',              []),
                'walk_score':          enrichment.get('walk_score',           ''),
                'commute_time':        enrichment.get('commute_time',         ''),
                'local_hotspot':       enrichment.get('local_hotspot',        ''),
                'lifestyle_tags':      enrichment.get('lifestyle_tags',       []),
                'community_character': enrichment.get('community_character',  ''),
                'city_state_famous_for': enrichment.get('city_state_famous_for', ''),
                'neighborhood_character': enrichment.get('neighborhood_character', ''),
                'builder_description': builder_desc,
            })

        if communities:
            builders_data.append({
                'builder_name': home_builder,
                'rank':         rank,
                'communities':  communities,
            })

        if len(builders_data) >= 3:
            break

    # ── State-preferred fill: ensure we always show 2-3 builders from the preferred state ──
    # This runs whenever we have fewer than 2 builders (not just when we have 0).
    # It fills remaining slots with the highest-inventory builders from the preferred state.
    already_used_norms = {
        normalize_builder_name(b['communities'][0]['builder'])
        for b in builders_data
        if b.get('communities')
    }
    if has_state_pref and len(builders_data) < 3 and not state_pool.empty:
        # Get builders ranked by inventory depth in this state (most communities first)
        fallback_builders = [
            b for b in state_pool['builder_normalized'].value_counts().index.tolist()
            if b not in already_used_norms
        ]

        fill_rank = len(builders_data) + 1  # rank continues after ML-sourced builders

        for b_norm in fallback_builders:
            if len(builders_data) >= 3:
                break

            clean = state_pool[state_pool['builder_normalized'] == b_norm]
            clean = clean[~clean['name'].apply(_is_junk_name)].drop_duplicates(subset=['name'])

            if clean.empty:
                continue

            rotation_key = f"{lead_state}:{b_norm}"
            chosen = _pick_fresh_communities(clean, rotation_key, n=2)
            communities = []

            for _, home in chosen.iterrows():
                home_url     = str(home.get('url',  '') or '')
                home_builder = str(home.get('builder', b_norm.title()))
                home_name    = str(home.get('name',  ''))
                home_state   = str(home.get('state', ''))
                home_city    = str(home.get('city',  '')) if 'city' in home.index else ''

                dedup_key = home_name.lower().strip()
                if dedup_key in used_community_names:
                    continue
                used_community_names.add(dedup_key)

                address = (
                    f"{home_name}, {home_city}, {home_state}"
                    if home_city and home_city not in ('', 'nan')
                    else f"{home_name}, {home_state}"
                )

                enrichment = get_community_enrichment_data(
                    builder=home_builder, address=address, url=home_url,
                    state=home_state, api_key=api_key, api_url=api_url
                )

                official_name = enrichment.get('official_community_name', home_name or 'Premium Community')

                ai_url = enrichment.get('official_builder_url', '')
                if ai_url and str(ai_url).startswith('http'):
                    final_home_url = str(ai_url).strip()
                else:
                    final_home_url = home_url

                home_image    = str(home.get('image_url', '')) if 'image_url' in home.index else ''
                builder_desc  = scrape_builder_community_page(final_home_url)
                price_raw     = home.get('price', None)
                beds_raw      = home.get('beds',  None)

                communities.append({
                    'community_name':         str(official_name).title(),
                    'address':                address,
                    'state':                  home_state,
                    'builder':                home_builder,
                    'url':                    final_home_url,
                    'image_url':              home_image if home_image not in ('', 'nan') else '',
                    'price':                  str(price_raw) if price_raw is not None and pd.notna(price_raw) else 'Contact for pricing',
                    'beds':                   str(beds_raw)  if beds_raw  is not None and pd.notna(beds_raw)  else 'Contact for details',
                    'amenities':              enrichment.get('top_amenities',        []),
                    'schools':                enrichment.get('schools',               []),
                    'walk_score':             enrichment.get('walk_score',            ''),
                    'commute_time':           enrichment.get('commute_time',          ''),
                    'local_hotspot':          enrichment.get('local_hotspot',         ''),
                    'lifestyle_tags':         enrichment.get('lifestyle_tags',        []),
                    'community_character':    enrichment.get('community_character',   ''),
                    'city_state_famous_for':  enrichment.get('city_state_famous_for', ''),
                    'neighborhood_character': enrichment.get('neighborhood_character',''),
                    'builder_description':    builder_desc,
                    '_national_fallback':     True,  # flag so UI can note this
                })

            if communities:
                builders_data.append({
                    'builder_name': home_builder,
                    'rank':         fill_rank,
                    'communities':  communities,
                })
                fill_rank += 1

    # ── Assign tiers to inventory-sourced builders ────────────────────────────
    # Tier 1 = ML model's TOP predicted builder (Builder_Choice_1 = builder_choices[0])
    # Tier 2 = All other NHS partner inventory builders (ML rank 2, 3, etc.)
    top_ml_norm = normalize_builder_name(builder_choices[0]) if builder_choices else ""

    for b in builders_data:
        b_norm = normalize_builder_name(b.get('builder_name', ''))
        if b_norm == top_ml_norm:
            b['tier'] = 1
        else:
            b['tier'] = 2
        b['is_external_competitor'] = False

    # ── Scrape builder homepages for Sales Agent Briefing context ─────────────
    from services.amenities_engine import scrape_builder_homepage as _scrape_hp
    for _b in builders_data:
        if 'builder_website_summary' not in _b:
            _b['builder_website_summary'] = _scrape_hp(_b.get('builder_name', ''))

    # ── Determine mode ────────────────────────────────────────────────────────
    if len(builders_data) == 0:
        return {"mode": "builder_comparison", "builders": [], "best_fit": {}}
    elif len(builders_data) == 1:
        mode = "community_comparison"   # Single builder — compare communities within it
    else:
        mode = "builder_comparison"     # 2-3 NHS partner builders

    print(f"DEBUG match_builders_for_tcp: lead_state={lead_state!r}, "
          f"ML_choices={builder_choices}, "
          f"builders_found={[b['builder_name'] for b in builders_data]}, "
          f"tiers={[b.get('tier') for b in builders_data]}, "
          f"mode={mode}")

    # ── Auto-select Best Fit via Gemini ───────────────────────────────────────
    best_fit = _select_best_fit(builders_data, pred_row, api_key)

    return {
        "mode":             mode,
        "builders":         builders_data,
        "best_fit":         best_fit,
        "skipped_builders": skipped_no_state_inv,
        "lead_state":       lead_state,
    }



def _select_best_fit(builders_data, pred_row, api_key):
    """
    Ask Gemini (or fall back to rank-1 heuristic) to pick the best-fit
    community + builder given the lead's TCP profile and community data.

    Returns:
    {
        "builder": str,
        "community_name": str,
        "reason": str   # 1-sentence advisor rationale
    }
    """
    import requests, json, os, time

    # ── Build a compact summary for Gemini ───────────────────────────────────
    tcp_profile = str(pred_row.get(
        [c for c in pred_row.index if 'tcp categorization' in str(c).lower()][0]
        if any('tcp categorization' in str(c).lower() for c in pred_row.index)
        else 'TCP', ''
    ))
    age    = str(pred_row.get('What is your current age? Select one', ''))
    income = str(pred_row.get('What is your total approximate annual household income before taxes? Select one', ''))
    kids   = str(pred_row.get('How many children live in your household full-time? Select one', ''))

    options_summary = []
    for b in builders_data:
        for c in b['communities']:
            options_summary.append(
                f"Builder: {b['builder_name']} | Community: {c['community_name']} | "
                f"Amenities: {', '.join(c['amenities'][:3])} | "
                f"Schools: {', '.join(s.get('name','') for s in c['schools'][:2])} | "
                f"City known for: {c.get('city_state_famous_for','')[:80]}"
            )

    prompt = f"""You are a senior new home sales advisor. Based on the lead profile and the available community options, select the SINGLE BEST FIT community and builder.

LEAD PROFILE:
- TCP Category: {tcp_profile}
- Age Group: {age}
- Income: {income}
- Children: {kids}

OPTIONS (Builder | Community | Key Features):
{chr(10).join(f'{i+1}. {o}' for i, o in enumerate(options_summary))}

Return ONLY a JSON object with no markdown:
{{
  "best_builder": "exact builder name from the options",
  "best_community": "exact community name from the options",
  "reason": "One clear sentence explaining why this is the best match for this lead's profile and lifestyle priorities."
}}"""

    _api_key = api_key or os.getenv("GEMINI_API_KEY")
    if _api_key and _api_key != "YOUR_API_KEY_HERE":
        try:
            time.sleep(1)
            for model in ["gemini-2.0-flash", "gemini-2.5-flash"]:
                url_api = (
                    f"https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{model}:generateContent?key={_api_key}"
                )
                resp = requests.post(url_api, json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": 0.1, "maxOutputTokens": 300}
                }, timeout=30)
                if resp.status_code == 200:
                    raw = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                    if raw.startswith("```json"): raw = raw[7:]
                    if raw.startswith("```"):     raw = raw[3:]
                    if raw.endswith("```"):       raw = raw[:-3]
                    result = json.loads(raw.strip())
                    return {
                        "builder":        result.get("best_builder", ""),
                        "community_name": result.get("best_community", ""),
                        "reason":         result.get("reason", ""),
                    }
                elif resp.status_code == 429:
                    continue
        except Exception as e:
            print(f"DEBUG BEST_FIT: Gemini failed ({e}), using rank-1 heuristic")

    # ── Heuristic fallback: pick rank-1 builder, first community ─────────────
    if builders_data:
        b   = builders_data[0]
        c   = b['communities'][0] if b['communities'] else {}
        return {
            "builder":        b.get('builder_name', ''),
            "community_name": c.get('community_name', ''),
            "reason":         f"{b.get('builder_name','')} is the top-ranked builder match based on your profile.",
        }
    return {}



# ─────────────────────────────────────────────────────────────────────────────
# Market Analysis: Non-Partner Builders from Inventory
# ─────────────────────────────────────────────────────────────────────────────

_NHS_PARTNER_NORMS = {
    normalize_builder_name(b) for b in PARTNER_BUILDER_NAMES
}





# ─────────────────────────────────────────────────────────────────────────────
# Market Analysis: Builders from Market_analysis_inventory.csv
# ─────────────────────────────────────────────────────────────────────────────

_MA_INVENTORY_PATH = os.path.join(
    os.path.dirname(__file__), "..", "data", "Market_analysis_inventory.csv"
)

# Patterns that indicate a junk builder name in the market analysis CSV
_MA_JUNK_BUILDER_PATTERNS = (
    "http", "www.", ".com", "pressrelease", "homesteads",
    "belt rd", "jacksonville home builders", "americanbuilders",
    "bycarrier", "new home builders",
)


def _is_junk_builder_name(name: str) -> bool:
    lo = str(name).strip().lower()
    if len(lo) < 4 or len(lo) > 60:
        return True
    if lo[0].isdigit():
        return True
    return any(pat in lo for pat in _MA_JUNK_BUILDER_PATTERNS)


def load_market_analysis_inventory():
    """Load Market_analysis_inventory.csv, returning a cleaned DataFrame.

    NOTE: All confidence levels are returned here. The caller (find_market_analysis_builders)
    applies a state-aware confidence preference so that state-specific data is never lost
    just because it happens to be marked 'medium' confidence.
    """
    path = os.path.abspath(_MA_INVENTORY_PATH)
    if not os.path.exists(path):
        return pd.DataFrame()
    try:
        df = pd.read_csv(path, encoding="utf-8")
        # Normalise column names to lowercase/strip
        df.columns = [c.strip().lower() for c in df.columns]
        # Drop rows with no builder or community name
        df = df.dropna(subset=["builder_name", "community_name"])
        df = df[df["builder_name"].str.strip() != ""]
        df = df[df["community_name"].str.strip() != ""]
        # Filter out junk builder entries
        df = df[~df["builder_name"].apply(_is_junk_builder_name)]
        # Add normalised builder column — keep ALL confidence levels so the
        # state filter in find_market_analysis_builders has the full picture.
        df["builder_norm"] = df["builder_name"].apply(normalize_builder_name)
        return df.reset_index(drop=True)
    except Exception as e:
        print(f"[MA_INVENTORY] load error: {e}")
        return pd.DataFrame()


def get_market_summary(state_code: str = "") -> dict:
    """
    Returns competitive density stats for the given state from Market_analysis_inventory.csv.
    Excludes NHS partner builders.
    Returns builder_count, community_count, top_cities (list of {city, count}).
    """
    df = load_market_analysis_inventory()
    if df.empty:
        return {"builder_count": 0, "community_count": 0, "top_cities": [], "state": ""}

    # Resolve 2-letter code → full state name; also accept full names directly
    full_state_name = ""
    if state_code and str(state_code).strip() not in ("", "No Preferred", "nan"):
        candidate = STATE_CODE_TO_NAME.get(state_code.strip().upper(), "")
        full_state_name = candidate.title() if candidate else state_code.strip().title()

    if full_state_name:
        state_pool = df[df["state"].str.strip().str.lower() == full_state_name.lower()].copy()
        if not state_pool.empty:
            df = state_pool

    df = df[~df["builder_norm"].isin(_NHS_PARTNER_NORMS)]
    df = df.drop_duplicates(subset=["community_name", "builder_name"])

    builder_count  = int(df["builder_name"].nunique())
    community_count = int(len(df))

    top_cities = []
    if "city" in df.columns:
        city_counts = (
            df.dropna(subset=["city"])
            .groupby("city")["builder_name"]
            .nunique()
            .sort_values(ascending=False)
        )
        for city, count in city_counts.head(3).items():
            c = str(city).strip().title()
            if c and c.lower() not in ("nan", "none", ""):
                top_cities.append({"city": c, "count": int(count)})

    return {
        "builder_count":  builder_count,
        "community_count": community_count,
        "top_cities":     top_cities,
        "state":          full_state_name or "National",
    }


# ── TCP profile → builder keyword affinity map ───────────────────────────────
# Used to score Market Analysis builders by TCP fit without an LLM call.
_TCP_AFFINITY = {
    # Economic tier keywords
    "highly affluent":    {"pos": ["luxury", "premium", "toll", "shea", "luxury homes", "custom", "estate", "executive"], "neg": ["affordable", "value", "starter"]},
    "upwardly mobile":    {"pos": ["family", "community", "century", "pulte", "dream", "mi homes", "smith", "lennar", "meritage", "taylor"], "neg": []},
    "stable but stagnant":{"pos": ["value", "affordable", "dsld", "adams", "simplicity", "budget"], "neg": ["luxury", "premium", "estate"]},
    "limited capacity":   {"pos": ["affordable", "value", "starter", "first", "dsld", "adams", "simple"], "neg": ["luxury", "estate", "premium", "custom"]},
    # Lifestage keywords
    "young family":       {"pos": ["school", "family", "community", "park", "young", "growing"], "neg": []},
    "mature family":      {"pos": ["family", "spacious", "established", "community"], "neg": []},
    "future family":      {"pos": ["starter", "first", "young", "couple", "townhome", "entry"], "neg": []},
    "early empty nester": {"pos": ["55+", "active adult", "resort", "low maintenance", "golf", "retire", "senior"], "neg": ["school", "playground"]},
    "lifestyle retiree":  {"pos": ["55+", "active adult", "resort", "golf", "retire", "senior", "luxury"], "neg": []},
    "traditional retiree":{"pos": ["55+", "quiet", "community", "retire", "senior", "peaceful"], "neg": []},
    "single retiree":     {"pos": ["55+", "resort", "retire", "low maintenance", "active"], "neg": []},
    "young and fun":      {"pos": ["townhome", "urban", "modern", "young", "first", "starter", "couple"], "neg": []},
    "independent single": {"pos": ["townhome", "condo", "urban", "first", "starter", "single"], "neg": []},
    "independent couple": {"pos": ["community", "townhome", "modern", "couple"], "neg": []},
    "blended family":     {"pos": ["family", "spacious", "flexible", "community", "school"], "neg": []},
    "multigenerational":  {"pos": ["multigenerational", "in-law", "spacious", "multi", "flexible", "suite"], "neg": []},
}


def _score_builder_for_tcp(builder_name: str, evidence: str, tcp_profile: str) -> int:
    """
    Score a builder row 0-100 based on how well the builder name and evidence
    summary match the TCP profile keywords. Higher = better match.
    """
    if not tcp_profile:
        return 50  # neutral when no TCP known

    tcp_lo = tcp_profile.lower()
    haystack = (builder_name + " " + evidence).lower()
    score = 50  # baseline

    for keyword, rules in _TCP_AFFINITY.items():
        if keyword in tcp_lo:
            for pos_kw in rules["pos"]:
                if pos_kw in haystack:
                    score += 15
            for neg_kw in rules["neg"]:
                if neg_kw in haystack:
                    score -= 10

    return max(0, min(100, score))


def _tcp_match_rationale(builder_name: str, tcp_profile: str, communities_count: int) -> str:
    """
    Generate a short 1-2 sentence rationale for WHY this builder is recommended
    for the given TCP profile. Purely heuristic — no API call needed.
    """
    if not tcp_profile:
        return (
            f"{builder_name} has {communities_count} active communities in this market "
            f"and is included for competitive awareness."
        )

    tcp_lo = tcp_profile.lower()

    # Economic tier
    if "highly affluent" in tcp_lo:
        econ = "premium-tier buyer with high disposable income"
        fit  = "is aligned with elevated design standards and premium community positioning"
    elif "upwardly mobile" in tcp_lo:
        econ = "upwardly mobile buyer seeking quality and value"
        fit  = "balances community amenities with attainable pricing — a strong fit"
    elif "stable but stagnant" in tcp_lo:
        econ = "value-conscious buyer with stable but fixed income"
        fit  = "offers dependable construction and straightforward pricing"
    elif "limited capacity" in tcp_lo:
        econ = "budget-aware first-time or entry-level buyer"
        fit  = "provides accessible entry points and flexible financing options"
    else:
        econ = "prospective buyer"
        fit  = "offers relevant inventory in this market"

    # Lifestage
    if any(k in tcp_lo for k in ("young family", "mature family", "blended family", "multigenerational")):
        life = "family-oriented communities with schools and spacious floor plans"
    elif any(k in tcp_lo for k in ("early empty nester", "lifestyle retiree", "traditional retiree", "single retiree")):
        life = "low-maintenance 55+ communities and active-adult lifestyle amenities"
    elif any(k in tcp_lo for k in ("young and fun", "independent single", "independent couple", "future family")):
        life = "modern townhomes and starter communities suited to early-stage buyers"
    else:
        life = "communities aligned to this buyer's lifestyle priorities"

    return (
        f"Recommended for a {econ}: {builder_name} {fit}. "
        f"With {communities_count} active {'communities' if communities_count != 1 else 'community'} in this market, "
        f"they offer {life} — competitive context your agent should be aware of."
    )


def find_market_analysis_builders(
    state_code: str = "",
    max_builders: int = 2,
    excluded_builder_norms: set = None,
    tcp_profile: str = "",
):
    """
    Find builders and their communities from Market_analysis_inventory.csv,
    ranked by TCP-profile fit then by community count.

    state_code  : 2-letter state code (e.g. "IN") or "" for all states.
    tcp_profile : Lead's predicted TCP category (e.g. "Upwardly Mobile Young Family").
    Returns list of dicts:
    [
        {
            "builder_name": str,
            "website": str,
            "state": str,
            "evidence": str,
            "tcp_match_score": int,          # 0-100
            "tcp_match_rationale": str,      # why recommended for this TCP
            "communities": [
                {
                    "community_name": str,
                    "city": str,
                    "state": str,
                    "url": str,
                    "website": str,
                }
            ],
        }
    ]
    """
    df = load_market_analysis_inventory()
    if df.empty:
        return []

    excluded = set(excluded_builder_norms or []) | _NHS_PARTNER_NORMS

    # Convert 2-letter state code → full state name used in this CSV
    full_state_name = ""
    if state_code and state_code not in ("", "No Preferred", "nan"):
        full_state_name = STATE_CODE_TO_NAME.get(state_code.upper(), "").title()

    # ── Step 1: Filter by state ───────────────────────────────────────────────
    using_national_fallback = False
    if full_state_name:
        state_pool = df[df["state"].str.strip().str.lower() == full_state_name.lower()].copy()
        if state_pool.empty:
            # No data at all for this state → fall back to national
            state_pool = df.copy()
            using_national_fallback = True
    else:
        state_pool = df.copy()
        using_national_fallback = True

    # ── Step 2: State-aware confidence preference ─────────────────────────────
    # Within the already-state-filtered pool, prefer "high" confidence rows.
    # But if that would leave fewer than 2 unique builders, keep all confidence
    # levels so we don't discard valid state data (e.g. FL rows = "medium").
    if "confidence" in state_pool.columns and not using_national_fallback:
        high_in_state = state_pool[state_pool["confidence"].str.lower() == "high"]
        if high_in_state["builder_norm"].nunique() >= 2:
            pool = high_in_state.copy()
        else:
            pool = state_pool.copy()  # keep all confidence levels for this state
    else:
        pool = state_pool.copy()

    # Exclude NHS partners
    pool = pool[~pool["builder_norm"].isin(excluded)]
    pool = pool.drop_duplicates(subset=["community_name", "builder_name"])

    if pool.empty:
        return []


    # ── Score each unique builder by TCP affinity ─────────────────────────────
    builder_scores = {}  # b_norm → (tcp_score, community_count, first_evidence, first_name)
    builder_counts = pool["builder_norm"].value_counts()

    for b_norm, count in builder_counts.items():
        b_pool    = pool[pool["builder_norm"] == b_norm]
        first_row = b_pool.iloc[0]
        b_name    = str(first_row.get("builder_name", "")).strip()
        evidence  = str(first_row.get("evidence_summary", "")).strip()
        tcp_score = _score_builder_for_tcp(b_name, evidence, tcp_profile)
        builder_scores[b_norm] = (tcp_score, int(count), evidence, b_name, first_row)

    # Sort: TCP score (desc) + small random jitter so similarly-scored builders
    # rotate across runs, giving different recommendations each time.
    import random as _rnd
    sorted_builders = sorted(
        builder_scores.items(),
        key=lambda x: (x[1][0] + _rnd.uniform(-4, 4), x[1][1]),
        reverse=True,
    )

    results = []
    for b_norm, (tcp_score, count, evidence, b_display_name, first_row) in sorted_builders:
        if len(results) >= max_builders:
            break

        # Use random sample (not head) so different communities surface each run
        b_pool_all = pool[pool["builder_norm"] == b_norm]
        b_pool = b_pool_all.sample(n=min(3, len(b_pool_all)), random_state=None)

        communities = []
        for _, row in b_pool.iterrows():
            comm_name = str(row.get("community_name", "")).strip().title()
            city      = str(row.get("city", "")).strip().title()
            state     = str(row.get("state", full_state_name)).strip()
            url       = str(row.get("community_url", "")).strip()
            if url.lower() in ("nan", "none", ""):
                url = ""

            communities.append({
                "community_name": comm_name,
                "city":           city if city not in ("Nan", "") else "",
                "state":          state,
                "url":            url,
                "website":        str(first_row.get("website", "")).strip(),
            })

        rationale = _tcp_match_rationale(
            b_display_name.title(),
            tcp_profile,
            len(communities),
        )

        results.append({
            "builder_name":       str(first_row.get("builder_name", "")).strip().title(),
            "website":            str(first_row.get("website", "")).strip(),
            "state":              full_state_name or "National",
            "evidence":           evidence,
            "tcp_match_score":    tcp_score,
            "tcp_match_rationale": rationale,
            "communities":        communities,
        })

    return results


# ?????????????????????????????????????????????????????????????????????????????
# Builder Match Story Generator (Sales Agent Advisory Panel)
# ?????????????????????????????????????????????????????????????????????????????

def generate_builder_match_story(pred_row, builder_rec, api_key=None, api_url=None):
    """
    Generate a per-builder Builder Match Story for the sales agent briefing.

    For EACH builder in builder_rec["builders"], explains:
    - Why this builder was selected/recommended for this TCP profile
    - Why these specific communities match this buyer's needs

    Returns list[dict] -- one entry per builder:
    [
        {
            "builder_name": str,
            "tier": int,
            "tier_label": str,
            "is_external_competitor": bool,
            "community_names": [str, ...],
            "bullets": [{"icon": str, "label": str, "text": str}, ...]
        },
        ...
    ]
    Or [] on failure.
    """
    import requests, json, os, time

    best_fit          = builder_rec.get("best_fit", {})
    builders          = builder_rec.get("builders", [])
    best_builder_name = best_fit.get("builder", "")
    best_community    = best_fit.get("community_name", "")
    best_reason       = best_fit.get("reason", "")

    if not builders:
        return []

    # -- Extract buyer profile fields --
    tcp_profile = ""
    for col in pred_row.index if hasattr(pred_row, "index") else pred_row.keys():
        if "tcp categorization" in str(col).lower():
            tcp_profile = str(pred_row.get(col, "")).strip()
            break

    age     = str(pred_row.get("What is your current age? Select one", "")).strip()
    income  = str(pred_row.get(
        "What is your total approximate annual household income before taxes? Select one", ""
    )).strip()
    kids    = str(pred_row.get("How many children live in your household full-time? Select one", "")).strip()
    marital = str(pred_row.get(
        "Which of the following best describes your current status? Select one", ""
    )).strip()
    state   = str(pred_row.get("State", "")).strip()

    # -- Build per-builder context for the prompt --
    builders_context_parts = []
    for b in builders:
        b_name   = b.get("builder_name", "").strip()
        b_tier   = b.get("tier", 2)
        b_is_ext = b.get("is_external_competitor", False)
        b_comms  = b.get("communities", [])
        tier_label = "ML Top Pick" if b_tier == 1 else ("NHS Partner" if b_tier == 2 else "Market Context")

        comm_lines = []
        for c in b_comms[:2]:
            comm_name = c.get("community_name", "")
            amenities = ", ".join(str(a) for a in c.get("amenities", [])[:4] if a)
            schools   = ", ".join(s.get("name", "") for s in c.get("schools", [])[:2] if s.get("name"))
            lifestyle = ", ".join(c.get("lifestyle_tags", [])[:3])
            city_fame = (c.get("city_state_famous_for", "") or "")[:80]
            nbhd      = (c.get("neighborhood_character", "") or "")[:80]
            comm_lines.append(
                f"  - {comm_name}: amenities=[{amenities}], schools=[{schools}], "
                f"lifestyle=[{lifestyle}], area=[{city_fame}], vibe=[{nbhd}]"
            )

        b_web    = b.get("builder_website_summary", "").strip()
        ext_note = " [External - NOT an NHS inventory builder, included for market context]" if b_is_ext else ""
        web_note = (f"\n  Builder brand insight: {b_web[:220]}") if b_web else ""
        builders_context_parts.append(
            f"BUILDER: {b_name} | Tier {b_tier} ({tier_label}){ext_note}{web_note}\n"
            + ("\n".join(comm_lines) if comm_lines else "  - No communities listed")
        )

    builders_context = "\n\n".join(builders_context_parts)

    # Derive a clean state label for the prompt
    prompt_state = state if state and state.lower() not in ("no preferred", "nan", "") else "any available market (no state preference set)"

    prompt = f"""You are a senior new home sales strategist at NewHomeStar.
Write a "Builder Match Strategy" panel that a sales agent will use as a briefing BEFORE calling this buyer.
Each builder section must give the agent a concrete, actionable reason WHY that builder was recommended for this specific TCP.

BUYER PROFILE:
- TCP Category: {tcp_profile}
- Age Group: {age}
- Annual Income: {income}
- Children in Household: {kids}
- Marital Status: {marital}
- Preferred State: {prompt_state}
- AI Best Fit Pick: {best_builder_name} at {best_community}
- Selection Reason: {best_reason}

BUILDERS RECOMMENDED (explain EACH one ? do not skip any):
{builders_context}

INSTRUCTIONS:
For EACH builder in the list above, write exactly 2 bullets:

Bullet 1 ? "Why Selected for This TCP":
  - For Tier 1 (ML Top Pick): Explain why the ML engine ranked this builder #1 for this specific TCP category.
    Reference the buyer's life stage, income bracket, and household situation concretely.
    Give the agent a sentence they can say to the buyer: "Our data shows that buyers in your profile..."
  - For Tier 2 (NHS Partner): Tell the agent WHEN to introduce this builder and WHY it's relevant.
    What does this builder offer that the Tier 1 doesn't? When should the agent pivot to it?
  - For Tier 3 (Market Context / External): Explain what competitive insight this builder gives the agent.
    What is this buyer likely comparing against, and how should the agent respond to it?

Bullet 2 ? "Community Match":
  - Explain WHY the listed communities specifically match this buyer's lifestyle needs.
  - Reference real data from above: actual amenities, school names/ratings, lifestyle tags, area characteristics.
  - Tie each community feature back to a specific buyer need (TCP category, income, family stage).
  - If community names contain "Area Communities" ? use just the base name (e.g. "Coastal Communities").

CRITICAL RULES:
- Every sentence must be specific to THIS buyer's data. Zero generic filler.
- Do NOT mention "No Preferred" ? if state is unknown, say "any available market" or omit state.
- Do NOT truncate sentences. Every sentence must be grammatically complete.
- Professional, advisor-grade tone. 50-80 words per bullet.

Return ONLY a raw JSON array ? no markdown, no code fences, no extra text:
[
  {{
    "builder_name": "exact name from above",
    "tier": 1,
    "tier_label": "ML Top Pick",
    "is_external_competitor": false,
    "community_names": ["Clean Community Name 1", "Clean Community Name 2"],
    "bullets": [
      {{"icon": "\ud83c\udfaf", "label": "Why Selected for This TCP", "text": "2-3 complete, specific sentences."}},
      {{"icon": "\ud83c\udfd8", "label": "Community Match", "text": "2-3 complete, specific sentences."}}
    ]
  }}
]"""

    _api_key = api_key or os.getenv("GEMINI_API_KEY")

    # -- Gemini REST API --
    if _api_key and _api_key != "YOUR_API_KEY_HERE":
        try:
            time.sleep(1)
            for model in ["gemini-2.0-flash", "gemini-2.5-flash"]:
                url_api = (
                    f"https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{model}:generateContent?key={_api_key}"
                )
                resp = requests.post(url_api, json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": 0.3, "maxOutputTokens": 1800}
                }, timeout=45)
                if resp.status_code == 200:
                    raw = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                    if raw.startswith("```json"): raw = raw[7:]
                    if raw.startswith("```"):     raw = raw[3:]
                    if raw.endswith("```"):       raw = raw[:-3]
                    result = json.loads(raw.strip())
                    if isinstance(result, list) and result:
                        print(f"DEBUG MATCH_STORY: Generated {len(result)} builder sections via {model}")
                        return result
                elif resp.status_code == 429:
                    continue
        except Exception as e:
            print(f"DEBUG MATCH_STORY: Gemini failed ({e}), using heuristic fallback")

    # -- Local LLM fallback --
    if api_url:
        try:
            resp = requests.post(
                api_url,
                json={"model": "llama3", "prompt": prompt, "stream": False},
                timeout=60
            )
            if resp.status_code == 200:
                raw = resp.json().get("response", "").strip()
                if raw.startswith("```json"): raw = raw[7:]
                if raw.startswith("```"):     raw = raw[3:]
                if raw.endswith("```"):       raw = raw[:-3]
                result = json.loads(raw.strip())
                if isinstance(result, list) and result:
                    return result
        except Exception as e:
            print(f"DEBUG MATCH_STORY: Local LLM failed ({e})")

    # -- Heuristic fallback (no API) -- generate per-builder sections --
    print("DEBUG MATCH_STORY: Using heuristic fallback")
    tcp_lower   = tcp_profile.lower()
    state_label = state if state and state.lower() not in ("no preferred", "nan", "") else "any available market"
    result_sections = []

    for b in builders:
        b_name   = b.get("builder_name", "Builder")
        b_tier   = b.get("tier", 2)
        b_is_ext = b.get("is_external_competitor", False)
        b_comms  = b.get("communities", [])
        tier_label = "ML Top Pick" if b_tier == 1 else ("NHS Partner" if b_tier == 2 else "Market Context")

        comm_names  = [c.get("community_name", "") for c in b_comms[:2] if c.get("community_name")]
        top_comm    = b_comms[0] if b_comms else {}
        amenities   = top_comm.get("amenities", [])
        schools     = top_comm.get("schools", [])
        lifestyle   = top_comm.get("lifestyle_tags", [])
        city_fame   = (top_comm.get("city_state_famous_for", "") or "")
        nbhd        = (top_comm.get("neighborhood_character", "") or "")
        commute     = top_comm.get("commute_time", "")
        top_amenity = amenities[0] if amenities else "community amenities"
        extra_am    = ", ".join(amenities[1:3]) if len(amenities) > 1 else ""
        school_name = schools[0].get("name", "the local school district") if schools else "the local school district"
        school_rt   = schools[0].get("rating", "") if schools else ""
        school_ctx  = f" (rated {school_rt})" if school_rt else ""
        top_tag     = lifestyle[0] if lifestyle else "suburban living"

        # Why Selected text
        # Build a readable state reference for copy
        state_ref = f"in {state_label}" if state_label and state_label != "any available market" else "across their preferred markets"
        market_ref = state_label if state_label and state_label != "any available market" else "the market"

        if b_is_ext:
            why_text = (
                f"{b_name} is included as a Tier 3 market-context builder so the agent can "
                f"speak intelligently to what this buyer is likely comparing against. "
                f"A '{tcp_profile}' buyer at {income} has choices -- knowing {b_name}'s "
                f"positioning {state_ref} lets the agent address comparisons before the buyer raises them."
            )
        elif b_tier == 1:
            if any(k in tcp_lower for k in ("empty nester", "empty", "nester")):
                why_text = (
                    f"{b_name} is the ML engine's #1 pick for '{tcp_profile}' buyers. "
                    f"At 55-64 with {income} household income, this buyer is transitioning away from "
                    f"family-stage needs -- they're downsizing on maintenance, not on quality. "
                    f"{b_name}'s communities {state_ref} are positioned for exactly this life stage: "
                    f"resort-style amenities, lower upkeep, and an active adult lifestyle fit."
                )
            elif any(k in tcp_lower for k in ("retiree", "mature", "55+")):
                why_text = (
                    f"{b_name} ranked #1 for the '{tcp_profile}' TCP segment. "
                    f"With {income} income and a {age} life stage, this buyer's top criteria are "
                    f"lock-and-leave convenience, proximity to amenities, and community quality. "
                    f"{b_name} delivers all three {state_ref} -- the ML model flagged it based on "
                    f"strong historical conversion in this segment."
                )
            elif any(k in tcp_lower for k in ("family", "young", "growing")):
                why_text = (
                    f"{b_name} is the ML engine's top prediction for '{tcp_profile}' buyers. "
                    f"With {kids} children in the household ({marital}), this buyer's decision "
                    f"hinges on school quality, safe neighborhoods, and room to grow. "
                    f"The model identified a strong pattern match between this buyer's family "
                    f"demographics and {b_name}'s community profile {state_ref}."
                )
            elif any(k in tcp_lower for k in ("luxury", "affluent", "high income", "high-income")):
                why_text = (
                    f"{b_name} is the #1 ML prediction for '{tcp_profile}'. "
                    f"At {income}, this buyer is selecting -- not shopping -- and expects an address, "
                    f"amenity set, and builder reputation that reflects their income tier. "
                    f"The ML model matched this buyer's {age} age group and income bracket directly "
                    f"to {b_name}'s premium community conversions {state_ref}."
                )
            elif any(k in tcp_lower for k in ("first", "single", "starter")):
                why_text = (
                    f"{b_name} ranked #1 for this '{tcp_profile}' buyer entering the market. "
                    f"At {age} with {income} income, they need a builder who simplifies new construction "
                    f"and offers strong value. The ML model matched this profile to {b_name}'s "
                    f"first-buyer community history {state_ref} -- a clear, low-friction entry point."
                )
            else:
                why_text = (
                    f"{b_name} was ranked #1 by the ML engine for TCP category '{tcp_profile}'. "
                    f"The model matched this buyer's {age} age group, {income} income, and "
                    f"household profile ({kids} children, {marital}) to {b_name}'s strongest "
                    f"conversion communities {state_ref}. This is a buyer with clear intent and "
                    f"the financial profile to act."
                )
        else:
            why_text = (
                f"{b_name} is a Tier 2 NHS partner builder with active inventory {state_ref}. "
                f"Lead with {b_name} if the buyer wants to compare before committing, asks about "
                f"pricing alternatives, or if a specific community location within {market_ref} "
                f"matters more than the builder brand. Their profile overlaps significantly with "
                f"what a '{tcp_profile}' buyer is looking for."
            )

        # Append 1 sentence from builder's own website if available
        b_web_sum = b.get("builder_website_summary", "").strip()
        if b_web_sum:
            # Take the first complete sentence from the scraped homepage content
            import re as _re_web
            web_sentences = _re_web.split(r"(?<=[.!?])\s+", b_web_sum)
            first_web_sent = next((s.strip() for s in web_sentences if len(s.strip()) > 40), "")
            if first_web_sent:
                why_text = why_text.rstrip() + " " + first_web_sent

                # Community Match text ? use cleaned display names (strip junk suffixes)
        def _clean_name(n):
            for suf in (" area communities", " area community"):
                if n.lower().endswith(suf):
                    return n[:len(n)-len(suf)].strip()
            return n

        clean_comm_names = [_clean_name(n) for n in comm_names if n]
        if comm_names:
            comm_str = " and ".join(clean_comm_names[:2]) if clean_comm_names else " and ".join(comm_names[:2])
            comm_text = f"{comm_str} {'was' if len(comm_names) == 1 else 'were'} selected because "
            if amenities:
                comm_text += (
                    f"the presence of {top_amenity}"
                    + (f" and {extra_am}" if extra_am else "")
                    + f" directly supports the '{top_tag}' lifestyle this TCP values. "
                )
            else:
                comm_text += f"they represent the strongest active inventory {state_ref}. "
            if schools:
                comm_text += f"{school_name}{school_ctx} serves the area -- a key factor for this household profile. "
            if city_fame:
                # Use first complete sentence only so we never cut mid-phrase
                first_sentence = city_fame.split(".")[0].strip()
                if first_sentence and len(first_sentence) > 10:
                    comm_text += first_sentence + "."
            elif nbhd:
                first_sentence = nbhd.split(".")[0].strip()
                if first_sentence and len(first_sentence) > 10:
                    comm_text += first_sentence + "."
            elif commute:
                comm_text += f"Commute access: {commute}."
        else:
            comm_text = (
                f"Communities from {b_name} were selected based on active {state_label} inventory "
                f"that best fits the '{tcp_profile}' profile and the {income} budget range."
            )

        result_sections.append({
            "builder_name": b_name,
            "tier": b_tier,
            "tier_label": tier_label,
            "is_external_competitor": b_is_ext,
            "community_names": comm_names,
            "bullets": [
                {"icon": "", "label": "Why Selected for This TCP", "text": why_text.strip()},
                {"icon": "", "label": "Community Match",           "text": comm_text.strip()},
            ]
        })

    return result_sections

