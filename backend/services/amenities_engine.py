import os
import re
import json
import time
import requests
from dotenv import load_dotenv

load_dotenv(override=True)


# ─── Single entry point: replaces ALL external API calls ─────────────────────

def get_community_enrichment_data(builder, address, url, state, api_key, api_url):
    """
    Gets rich community intelligence via:
      1. Gemini REST API with Google Search grounding (if key valid)
      2. Local Ollama LLM (if running)
      3. Wikipedia API scraping (FREE, no key needed)
      4. Generic defaults (last resort)
    """

    def _sanitize_output(d):
        banned = ["construction", "floorplan", "floor plan", "sq ft", "square feet", "builder", "single-family", "single family", "appliance", "home feature", "energy", "move-in"]
        
        def _clean_list(items, default_fallback):
            if isinstance(items, str):
                items = [items]
            if not isinstance(items, list):
                return default_fallback
            cleaned = []
            for item in items:
                if not any(b in str(item).lower() for b in banned):
                    cleaned.append(item)
            return cleaned if cleaned else default_fallback

        if isinstance(d, dict):
            d["top_amenities"] = _clean_list(d.get("top_amenities", []), ["Local Parks & Trails", "Nearby Shopping", "Restaurants & Dining"])
            d["lifestyle_tags"] = _clean_list(d.get("lifestyle_tags", []), ["Suburban Living", "Established Area"])
        return d
    api_key = api_key or os.getenv("GEMINI_API_KEY")

    community_hint = _slug_from_url(url) or address.split(',')[0].strip()
    location_str = address if address else str(state)

    prompt = f"""You are a senior real estate locality analyst and new home community expert with deep knowledge of US neighborhoods, homebuilders, and regional real estate markets.

A homebuilder named "{builder}" has a community called "{community_hint}" in {location_str}.

YOUR TASK: Using Google Search, first look up the builder's own website and community page for "{community_hint}" by "{builder}". Then research the SURROUNDING AREA to produce a factual, location-specific profile. Do NOT describe features of the homes themselves. Focus entirely on what is NEARBY and what makes this location special.

Focus on:
1. The CHARACTER of this area (rural, suburban, urban fringe, resort-style, etc.) and its distinct identity
2. The GEOGRAPHIC CONTEXT (what metro area, proximity to major city, landmarks, rivers, forests)
3. REAL school district information (the actual district that serves this zip/area, with known ratings if available)
4. NEARBY AMENITIES — real parks, restaurants, grocery stores, fitness centers, trails, lakes, entertainment within 5–15 miles. Use REAL named places.
5. COMMUTE REALITY — honest description of commute to nearest employment center
6. What the CITY OR STATE IS CULTURALLY AND ECONOMICALLY FAMOUS FOR — e.g. tech hub, beach tourism, country music, BBQ culture, outdoor recreation, top-rated schools, NASA, etc.
7. The distinct NEIGHBORHOOD CHARACTER that differentiates this area from a generic suburb

IMPORTANT RULES:
- top_amenities MUST BE EXCLUSIVELY REAL PLACES (e.g., "Olentangy Trail System", "Kroger within 3 mi", "Scioto Audubon Park").
- ABSOLUTELY NEVER mention home features. Do NOT output "new construction", "single-family", "open floorplans", "move-in ready", or mentions of the builder anywhere in the amenities or tags.
- Use REAL place names, real district names, real geographic features you know about this area.
- If you are not certain about a specific number (like school rating), say "Highly rated" or "Well-regarded".
- Write commute_time as a natural sentence, e.g. "About 30 min drive to Orlando via FL-429".
- For local_hotspot, name a REAL known place near this area (state park, lake, landmark, restaurant district).
- The lifestyle_tags should reflect the geographic area (e.g., "Horse Country", "Lake Access", "Near Downtown"). DO NOT output "New Construction" or "New Homes".
- city_state_famous_for must be 1-2 punchy sentences describing what makes this city/metro/state iconic and desirable. Be specific — e.g. "Nashville is famous for its live music scene, booming healthcare industry, and consistent ranking as a top relocation destination." NOT generic like "a great place to live."
- neighborhood_character must be 2-3 sentences painting a vivid picture of the daily lifestyle feel — what it looks and feels like to live here. Be emotionally resonant and honest.

You MUST respond with ONLY a valid, raw JSON object — no markdown, no text before or after.

{{
    "official_community_name": "The real or inferred community/subdivision name. If unknown, use '{community_hint}'",
    "community_character": "Start the 'Why' section with a high-impact verb. Do not repeat the community name. (e.g., 'Enjoy direct waterfront access and a private dock just minutes from downtown.') Be specific to this geography.",
    "location_context": "Where it sits geographically — metro area, county, proximity to major landmarks or cities.",
    "city_state_famous_for": "1-2 punchy sentences: what is this city or state regionally/nationally famous for? (culture, economy, nature, education, lifestyle). Be specific and compelling.",
    "neighborhood_character": "2-3 vivid sentences describing what daily life feels like here — the vibe, the pace, the community personality. Paint a picture.",
    "top_amenities": ["Real nearby place or feature 1", "Real nearby place or feature 2", "Real nearby place or feature 3", "Real nearby place or feature 4"],
    "schools": [
        {{"name": "Real School District Name or known school", "type": "Elementary|Middle|High School|District", "rating": "Well-regarded|Highly rated|8/10 (if known with certainty)"}}
    ],
    "walk_score": "Honest walkability description, e.g. 'Car-Dependent — typical of {state} suburban communities'",
    "commute_time": "Honest commute sentence, e.g. '~28 min drive to downtown Orlando via US-441'",
    "local_hotspot": "ONE real named nearby attraction, state park, lake, restaurant district, or well-known place with approx distance",
    "lifestyle_tags": ["Location-based tag 1", "Location-based tag 2", "Location-based tag 3"],
    "official_builder_url": "If you find the official builder website URL for this specific community or home via Google Search, provide it here. Must be a valid http link, otherwise empty string."
}}"""

    default_fallback = {
        "official_community_name": community_hint or "Premium Community",
        "community_character": f"A growing residential area in {location_str} offering access to local parks, schools, and community amenities.",
        "location_context": f"Located in {state}.",
        "city_state_famous_for": f"{state} is known for its diverse communities, strong job market, and quality of life that continues to attract families and professionals.",
        "neighborhood_character": f"A welcoming suburban community with tree-lined streets, friendly neighbors, and a relaxed pace of life typical of the best {state} residential areas.",
        "top_amenities": ["Local Parks & Green Spaces", "Nearby Schools & Libraries", "Shopping & Dining Within 10 mi", "Community Recreation Areas"],
        "schools": [{"name": f"{state} Public School District", "type": "District", "rating": "Well-regarded"}],
        "walk_score": f"Car-Dependent — typical of {state} residential communities",
        "commute_time": "Commute varies by destination. Check Google Maps for your route.",
        "local_hotspot": "Local parks and recreation areas nearby",
        "lifestyle_tags": ["Suburban Living", "Family-Friendly", "Growing Community"],
        "official_builder_url": ""
    }

    if not api_key or api_key == "YOUR_API_KEY_HERE":
        print("DEBUG ENRICHMENT:  No valid Gemini API key — skipping to Wikipedia")
    else:
        # ── Attempt 1: Gemini REST API with Google Search grounding ─────────────
        try:
            time.sleep(2)
            for model_name in ["gemini-2.5-flash", "gemini-2.0-flash"]:
                url_api = (
                    f"https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{model_name}:generateContent?key={api_key}"
                )
                payload = {
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {
                        "temperature": 0.2,
                        "maxOutputTokens": 1024
                    },
                    "tools": [{"googleSearch": {}}]
                }
                resp = requests.post(url_api, json=payload, timeout=45)
                print(f"DEBUG ENRICHMENT: model={model_name} status={resp.status_code}")

                if resp.status_code == 200:
                    result = resp.json()
                    raw = result["candidates"][0]["content"]["parts"][0]["text"].strip()
                    print(f"DEBUG ENRICHMENT:  Got {len(raw)} chars from {model_name}")
                    if raw.startswith("```json"): raw = raw[7:]
                    if raw.startswith("```"): raw = raw[3:]
                    if raw.endswith("```"): raw = raw[:-3]
                    data = json.loads(raw.strip())
                    return _sanitize_output(data)
                elif resp.status_code == 429:
                    print(f"DEBUG ENRICHMENT:  Rate limit on {model_name} — falling back to next available model or Wikipedia")
                    continue
                else:
                    print(f"DEBUG ENRICHMENT:  {model_name} failed: {resp.text[:300]}")

        except json.JSONDecodeError as e:
            print(f"DEBUG ENRICHMENT:  JSON parse error: {e}")
        except Exception as e:
            err = str(e)
            print(f"DEBUG ENRICHMENT:  Exception: {err}")
            # Allow fallback to Wikipedia instead of hard-crashing on quota errors

    # ── Attempt 2: Local LLM fallback (Ollama) ────────────────────────────────
    if api_url:
        try:
            ollama_resp = requests.post(
                api_url,
                json={"model": "llama3", "prompt": prompt, "stream": False},
                timeout=60
            )
            if ollama_resp.status_code == 200:
                raw = ollama_resp.json().get("response", "").strip()
                if raw.startswith("```json"): raw = raw[7:]
                if raw.startswith("```"): raw = raw[3:]
                if raw.endswith("```"): raw = raw[:-3]
                data = json.loads(raw.strip())
                print("DEBUG ENRICHMENT:  Got data from local Ollama LLM")
                return _sanitize_output(data)
        except Exception as e:
            print(f"DEBUG ENRICHMENT:  Ollama fallback failed: {e}")

    # ── Attempt 3: Wikipedia scraping (FREE, no API key needed) ──────────────
    city = address.split(',')[0].strip() if address and ',' in address else address
    wiki_data = _scrape_wikipedia_community_data(city, state, community_hint, builder)
    if wiki_data:
        print(f"DEBUG ENRICHMENT:  Wikipedia data found for '{city}, {state}'")
        return wiki_data

    return _sanitize_output(default_fallback)


# ─── Builder Community Page Scraper ──────────────────────────────────────────

# Tags and text that are definitely boilerplate / navigation noise
_SCRAPE_BOILERPLATE_PHRASES = [
    "cookie", "privacy policy", "terms of use", "all rights reserved",
    "copyright", "skip to content", "menu", "navigation", "search",
    "subscribe", "sign up", "log in", "javascript", "loading",
    "click here", "read more", "learn more", "find out more",
    "social media", "facebook", "instagram", "twitter", "linkedin",
    "©", "404", "page not found",
]

_SCRAPE_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def scrape_builder_community_page(url):
    """
    Fetch the builder's own community page and extract a clean, human-readable
    description of the community (2–4 sentences).

    Returns a non-empty string if successful, empty string on any failure.
    This text is used as the 'builder_description' field in the community dict
    and injected into the email as the primary 'Why This Community' source.
    """
    if not url or str(url).strip() in ("", "nan", "None"):
        return ""

    try:
        import re as _re
        resp = requests.get(str(url), headers=_SCRAPE_HEADERS, timeout=12, allow_redirects=True)
        if resp.status_code != 200:
            print(f"DEBUG SCRAPE:  {url} → HTTP {resp.status_code}")
            return ""

        html = resp.text

        # ── Strip script / style / nav / footer / header tags entirely ────────
        for tag in ["script", "style", "nav", "footer", "header", "noscript",
                    "iframe", "aside", "form", "svg"]:
            html = _re.sub(
                rf"<{tag}[\s\S]*?</{tag}>", " ", html,
                flags=_re.IGNORECASE
            )

        # ── Remove all remaining HTML tags ─────────────────────────────────────
        text = _re.sub(r"<[^>]+>", " ", html)

        # ── Collapse whitespace ────────────────────────────────────────────────
        text = _re.sub(r"\s+", " ", text).strip()

        # ── Split into sentences and filter boilerplate ────────────────────────
        raw_sentences = _re.split(r"(?<=[.!?])\s+", text)
        good_sentences = []
        for s in raw_sentences:
            s = s.strip()
            if len(s) < 40 or len(s) > 400:
                continue
            s_lower = s.lower()
            if any(phrase in s_lower for phrase in _SCRAPE_BOILERPLATE_PHRASES):
                continue
            # Must contain at least one letter word (skip pure numbers/symbols)
            if not _re.search(r"[a-zA-Z]{4,}", s):
                continue
            good_sentences.append(s)

        if not good_sentences:
            print(f"DEBUG SCRAPE:  No usable sentences from {url}")
            return ""

        # ── Prefer sentences that mention community/neighborhood/home keywords ─
        priority_keywords = [
            "community", "neighborhood", "home", "homes", "convenient",
            "located", "minutes", "amenities", "school", "park", "access",
            "lifestyle", "resort", "peaceful", "vibrant", "thriving",
            "designed", "perfect", "ideal", "family", "living", "welcome"
        ]
        priority = [s for s in good_sentences
                    if any(kw in s.lower() for kw in priority_keywords)]
        chosen = priority[:3] if priority else good_sentences[:3]

        description = " ".join(chosen).strip()
        print(f"DEBUG SCRAPE:  Got {len(description)} chars from {url}")
        return description

    except Exception as e:
        print(f"DEBUG SCRAPE:  Exception for {url}: {e}")
        return ""





# ---------------------------------------------------------------------------
# Builder Homepage Scraper
# ---------------------------------------------------------------------------

BUILDER_WEBSITE_MAP = {
    # NHS partner / known inventory builders
    "maronda":              "https://www.marondahomes.com",
    "maronda homes":        "https://www.marondahomes.com",
    "hayden":               "https://www.haydenhomes.com",
    "hayden homes":         "https://www.haydenhomes.com",
    "smith douglas":        "https://www.smithdouglas.com",
    "smith douglas homes":  "https://www.smithdouglas.com",
    "creative homes":       "https://www.creativehomesamerica.com",
    "challenger homes":     "https://www.challengerhomes.com",
    "simplicity homes":     "https://www.simplicityhomes.com",
    "vantage homes":        "https://www.vantagehomescolorado.com",
    # Large national builders
    "lennar":               "https://www.lennar.com",
    "dr horton":            "https://www.drhorton.com",
    "d.r. horton":          "https://www.drhorton.com",
    "pulte":                "https://www.pultegroup.com",
    "pulte homes":          "https://www.pultegroup.com",
    "k. hovnanian":         "https://www.khov.com",
    "k hovnanian":          "https://www.khov.com",
    "meritage":             "https://www.meritagehomes.com",
    "meritage homes":       "https://www.meritagehomes.com",
    "mattamy":              "https://www.mattamyhomes.com",
    "mattamy homes":        "https://www.mattamyhomes.com",
    "david weekley":        "https://www.davidweekleyhomes.com",
    "david weekley homes":  "https://www.davidweekleyhomes.com",
    "taylor morrison":      "https://www.taylormorrison.com",
    "ashton woods":         "https://www.ashtonwoods.com",
    "toll brothers":        "https://www.tollbrothers.com",
    "kb home":              "https://www.kbhome.com",
    "kb homes":             "https://www.kbhome.com",
    "century communities":  "https://www.centurycommunities.com",
    "richmond american":    "https://www.richmondamerican.com",
    "beazer":               "https://www.beazer.com",
    "beazer homes":         "https://www.beazer.com",
    "stanley martin":       "https://www.stanleymartin.com",
    "shea homes":           "https://www.sheahomes.com",
    "tri pointe":           "https://www.tripointehomes.com",
    "tri pointe homes":     "https://www.tripointehomes.com",
    "newmark":              "https://www.newmarkhomes.com",
    "newmark homes":        "https://www.newmarkhomes.com",
    "centex":               "https://www.centex.com",
    "william lyon":         "https://www.lyonhomes.com",
}

_ABOUT_PATHS = ["/about", "/about-us", "/our-story", "/why-us", "/why-build-with-us", ""]

_BUILDER_BRAND_KEYWORDS = [
    "quality", "craftsmanship", "warranty", "experience", "commitment",
    "promise", "value", "energy", "trust", "award", "reputation",
    "years", "built", "guarantee", "homeowners", "tradition", "since",
    "founded", "certified", "excellence", "vision", "innovative", "standard",
    "leading", "top", "recognized", "communities", "neighborhoods", "decades",
]


def scrape_builder_homepage(builder_name):
    """
    Scrape the builder's own website (homepage + about page) to extract brand
    differentiators: quality claims, warranty, design philosophy, years of
    experience, and why-build-with-us statements.

    Returns a clean 2-3 sentence string, or empty string on failure.
    """
    import re as _re

    if not builder_name:
        return ""

    b_key = builder_name.lower().strip()
    base_url = BUILDER_WEBSITE_MAP.get(b_key, "")
    if not base_url:
        for key, url in BUILDER_WEBSITE_MAP.items():
            if key in b_key or b_key in key:
                base_url = url
                break
    if not base_url:
        print(f"DEBUG BUILDER_SCRAPE: no URL mapping for {builder_name!r}")
        return ""

    boilerplate = set(_SCRAPE_BOILERPLATE_PHRASES) | {
        "accept all", "sitemap", "get in touch", "contact us",
        "find a home", "search homes", "quick move", "floor plan",
        "sq. ft", "square feet", "register now", "schedule a tour",
        "request info", "all rights reserved",
    }

    collected, seen = [], set()

    for path in _ABOUT_PATHS:
        if len(collected) >= 3:
            break
        target = base_url.rstrip("/") + path
        try:
            resp = requests.get(target, headers=_SCRAPE_HEADERS, timeout=12, allow_redirects=True)
            if resp.status_code != 200:
                continue
            html = resp.text
            for tag in ["script", "style", "nav", "footer", "header",
                        "noscript", "iframe", "aside", "form", "svg"]:
                html = _re.sub(rf"<{tag}[\s\S]*?</{tag}>", " ", html, flags=_re.IGNORECASE)
            text = _re.sub(r"<[^>]+>", " ", html)
            text = _re.sub(r"\s+", " ", text).strip()

            for s in _re.split(r"(?<=[.!?])\s+", text):
                s = s.strip()
                if len(s) < 55 or len(s) > 350:
                    continue
                s_lower = s.lower()
                if any(p in s_lower for p in boilerplate):
                    continue
                if not _re.search(r"[a-zA-Z]{4,}", s):
                    continue
                if not any(kw in s_lower for kw in _BUILDER_BRAND_KEYWORDS):
                    continue
                dedup = s_lower[:60]
                if dedup in seen:
                    continue
                seen.add(dedup)
                collected.append(s)
                if len(collected) >= 3:
                    break
        except Exception as e:
            print(f"DEBUG BUILDER_SCRAPE: {target}: {e}")
            continue

    if not collected:
        print(f"DEBUG BUILDER_SCRAPE: no brand content for {builder_name!r}")
        return ""

    result = " ".join(collected)
    print(f"DEBUG BUILDER_SCRAPE: {builder_name} -> {len(result)} chars")
    return result


# ─── URL Slug Parser ──────────────────────────────────────────────────────────

_JUNK_SLUGS = {
    "homes", "communities", "new-homes", "new-homes-for-sale",
    "find-your-home", "search", "results", "index", "home",
    "available-homes", "quick-move-in", "inventory", "listings",
}
_JUNK_EXTENSIONS = (".html", ".htm", ".php", ".aspx", ".jsp")


def _slug_from_url(url):
    """Extract a human-readable community name hint from a URL slug.
    Walks path segments from right to left. Rejects .html pages and known junk slugs."""
    if not url:
        return ""
    try:
        from urllib.parse import urlparse
        path = urlparse(str(url)).path.rstrip("/")
        parts = [p for p in path.split("/") if p]
        for slug in reversed(parts):
            for ext in _JUNK_EXTENSIONS:
                if slug.lower().endswith(ext):
                    slug = slug[:-(len(ext))]
            slug_clean = slug.lower().replace("-", " ").strip()
            if slug_clean in _JUNK_SLUGS:
                continue
            if len(slug_clean) < 4:
                continue
            if any(c.isalpha() for c in slug_clean):
                return slug.replace("-", " ").title()
    except Exception:
        pass
    return ""


# ─── Wikipedia Scraper (free, no API key) ────────────────────────────────────

_STATE_NAMES = {
    "FL": "Florida", "TX": "Texas", "NC": "North Carolina", "OH": "Ohio",
    "PA": "Pennsylvania", "AZ": "Arizona", "CA": "California", "CO": "Colorado",
    "NV": "Nevada", "GA": "Georgia", "SC": "South Carolina", "TN": "Tennessee",
    "VA": "Virginia", "WA": "Washington", "OR": "Oregon", "ID": "Idaho",
    "UT": "Utah", "MN": "Minnesota", "WI": "Wisconsin", "WV": "West Virginia",
    "NM": "New Mexico", "IN": "Indiana", "KY": "Kentucky", "MO": "Missouri",
}

_MAJOR_CITIES = {
    "Florida": "Orlando", "Texas": "Dallas", "North Carolina": "Charlotte",
    "Ohio": "Columbus", "Pennsylvania": "Philadelphia", "Arizona": "Phoenix",
    "California": "Los Angeles", "Colorado": "Denver", "Georgia": "Atlanta",
    "South Carolina": "Charleston", "Tennessee": "Nashville",
    "Virginia": "Richmond", "Washington": "Seattle", "Oregon": "Portland",
}

# Wikipedia blocks the default Python/urllib User-Agent with 403 Forbidden
# Must provide a descriptive User-Agent per Wikipedia API etiquette
WIKI_HEADERS = {
    "User-Agent": "NHSApp/1.0 (Real Estate Marketing; contact@newhomestar.com) python-requests/2.31"
}


def _scrape_wikipedia_community_data(city, state, community_hint, builder):
    """
    Uses the free Wikipedia API to get rich, factual community descriptions.
    No API key required. Returns structured dict or None if not found.
    """
    # Skip if city looks like a state code
    if not city or str(city).strip().upper() in _STATE_NAMES:
        return None

    state_name = _STATE_NAMES.get(str(state).strip().upper(), str(state))
    search_queries = [f"{city}, {state_name}", f"{city} {state_name}", city]
    wiki_extract = ""
    wiki_title = ""
    search_url = "https://en.wikipedia.org/w/api.php"

    for query in search_queries:
        try:
            # Step 1: Search for the article
            search_resp = requests.get(search_url, headers=WIKI_HEADERS, params={
                "action": "query", "list": "search", "srsearch": query,
                "srlimit": 3, "format": "json", "utf8": 1
            }, timeout=8)
            if search_resp.status_code != 200:
                continue

            results = search_resp.json().get("query", {}).get("search", [])
            if not results:
                continue

            # Pick the most relevant result — prefer geography/community articles
            page_title = None
            for r in results:
                snippet = r.get("snippet", "").lower()
                if any(k in snippet for k in ["census", "community", "city", "town", "county",
                                               "unincorporated", state_name.lower()]):
                    page_title = r.get("title")
                    break
            if not page_title:
                page_title = results[0]["title"]

            # Step 2: Fetch the intro as plain text
            extract_resp = requests.get(search_url, headers=WIKI_HEADERS, params={
                "action": "query", "titles": page_title, "prop": "extracts",
                "exintro": True, "explaintext": True, "exsectionformat": "plain",
                "format": "json", "utf8": 1
            }, timeout=8)
            if extract_resp.status_code != 200:
                continue

            pages = extract_resp.json().get("query", {}).get("pages", {})
            for page in pages.values():
                extract = page.get("extract", "").strip()
                if extract and len(extract) > 100:
                    wiki_extract = extract
                    wiki_title = page.get("title", city)
                    print(f"DEBUG WIKI:  Found '{wiki_title}' ({len(wiki_extract)} chars)")
                    break
            if wiki_extract:
                break

        except Exception as e:
            print(f"DEBUG WIKI:  Failed for '{query}': {e}")
            continue

    if not wiki_extract:
        print(f"DEBUG WIKI:  No Wikipedia article found for '{city}, {state}'")
        return None

    # ── Parse the extract into structured fields ──────────────────────────────
    # Split into clean sentences
    raw_sentences = wiki_extract.replace("\n", " ").split(". ")
    sentences = [s.strip() for s in raw_sentences if len(s.strip()) > 20]

    # community_character: first 3 sentences of the article intro
    community_character = ". ".join(sentences[:3])
    if community_character and not community_character.endswith("."):
        community_character += "."

    # location_context: sentence mentioning county/metro/location
    geo_keywords = ["county", "metro", "located", "suburb", "miles from", "part of",
                    "northwest", "northeast", "southeast", "southwest", "situated"]
    location_sentences = [s for s in sentences if any(k in s.lower() for k in geo_keywords)]
    location_context = (location_sentences[0] + ".") if location_sentences else (sentences[0] + ".")

    # School district: look for explicit mention, else use city name
    school_district = f"{city} School District"
    for s in sentences:
        match = re.search(r"([A-Z][a-zA-Z\s]+(?:School|Unified|County)\s+(?:District|Schools))", s)
        if match:
            school_district = match.group(1).strip()
            break

    # Commute context
    nearest_hub = _MAJOR_CITIES.get(state_name, "the nearest city center")
    commute_time = f"30 to 45 min drive to {nearest_hub}, typical for {state_name} residential communities"
    for s in sentences:
        if any(k in s.lower() for k in ["interstate", "i-4", "i-75", "i-95", "turnpike", "expressway", "highway"]):
            commute_time = f"Highway corridor access to {nearest_hub}. Check Google Maps for your specific commute."
            break

    # Local hotspot: extract a named geographic feature from the text
    local_hotspot = f"{city} Area Parks & Recreation"
    landmark_pattern = re.compile(
        r"([A-Z][a-zA-Z\s]+(?:State Park|State Forest|Lake|River|Springs|Preserve|Bay|Beach|National Forest))"
    )
    for s in sentences:
        match = landmark_pattern.search(s)
        if match:
            local_hotspot = match.group(1).strip()
            break

    # Derive city_state_famous_for from Wikipedia extract
    famous_for = _derive_famous_for_from_text(wiki_extract, city, state_name)
    neighborhood_char = _derive_neighborhood_character(wiki_extract, city, state_name)

    return {
        "official_community_name": f"{city} Area Communities",
        "community_character": community_character,
        "location_context": location_context,
        "city_state_famous_for": famous_for,
        "neighborhood_character": neighborhood_char,
        "top_amenities": _derive_amenities_from_text(wiki_extract),
        "schools": [{"name": school_district, "type": "District", "rating": "Well-regarded"}],
        "walk_score": f"Car-Dependent — typical of {state_name} new home communities",
        "commute_time": commute_time,
        "local_hotspot": local_hotspot,
        "lifestyle_tags": _derive_tags_from_text(wiki_extract),
        "_source": "Wikipedia"
    }


def _derive_famous_for_from_text(text, city, state_name):
    """Derive a punchy 'city/state famous for' sentence from Wikipedia extract."""
    lo = text.lower()
    highlights = []
    if any(k in lo for k in ["music", "country music", "live music", "nashville"]):
        highlights.append("its world-class live music scene")
    if any(k in lo for k in ["tech", "technology", "silicon", "startup", "innovation"]):
        highlights.append("a booming tech and innovation economy")
    if any(k in lo for k in ["beach", "coastal", "gulf", "ocean", "surf"]):
        highlights.append("stunning coastal beaches and resort lifestyle")
    if any(k in lo for k in ["nasa", "space", "aerospace"]):
        highlights.append("NASA and the aerospace industry")
    if any(k in lo for k in ["university", "college", "research"]):
        highlights.append("top-ranked universities and research institutions")
    if any(k in lo for k in ["outdoor", "hiking", "mountain", "national park", "recreation"]):
        highlights.append("world-class outdoor recreation and national parks")
    if any(k in lo for k in ["healthcare", "medical", "hospital", "mayo"]):
        highlights.append("a nationally recognized healthcare sector")
    if any(k in lo for k in ["financial", "banking", "finance", "wall street"]):
        highlights.append("its status as a major financial hub")
    if any(k in lo for k in ["culinary", "food", "bbq", "cajun", "cuisine", "restaurant"]):
        highlights.append("a vibrant culinary and food culture")
    if any(k in lo for k in ["historic", "history", "civil war", "colonial", "heritage"]):
        highlights.append("its rich historical heritage and landmarks")
    if highlights:
        joined = " and ".join(highlights[:3])
        return f"{city}, {state_name} is known for {joined}, making it a compelling destination for families and professionals alike."
    return f"{state_name} is consistently ranked among the top states for quality of life, affordability, and economic opportunity, drawing thousands of new residents each year."


def _derive_neighborhood_character(text, city, state_name):
    """Derive a vivid neighborhood character description from Wikipedia extract."""
    lo = text.lower()
    vibes = []
    if any(k in lo for k in ["quiet", "peaceful", "serene", "rural", "countryside"]):
        vibes.append("peaceful and unhurried")
    elif any(k in lo for k in ["vibrant", "lively", "active", "bustling", "downtown"]):
        vibes.append("vibrant and energetic")
    else:
        vibes.append("comfortable and well-established")
    if any(k in lo for k in ["family", "families", "children", "school"]):
        vibes.append("deeply family-oriented")
    if any(k in lo for k in ["outdoor", "trail", "park", "nature", "recreation"]):
        vibes.append("where outdoor living is part of everyday life")
    desc = f"{city} has a {' and '.join(vibes[:2])} character. "
    if any(k in lo for k in ["suburb", "suburban", "growing", "development"]):
        desc += f"It's a well-connected suburb of a major metro area, offering the calm of residential living with city amenities just minutes away. "
    desc += f"Neighbors here tend to be long-term residents who value community, safety, and access to the best {state_name} has to offer."
    return desc


def _derive_tags_from_text(text):
    """Scan Wikipedia extract for keywords → authentic lifestyle tags based on location character."""
    lo = text.lower()
    tags = []
    for keywords, tag in [
        (["horse", "equestrian", "ranch", "farm"],             "Horse Country"),
        (["lake", "lakes", "lakefront", "waterfront"],         "Lake Access"),
        (["river", "springs", "wekiva", "creek", "stream"],    "Nature Corridor"),
        (["state park", "state forest", "preserve"],           "Near State Parks"),
        (["golf", "golf course", "country club"],              "Golf Community"),
        (["rural", "unincorporated", "countryside", "quiet"],  "Rural Retreat"),
        (["small-town", "small town", "historic"],             "Small-Town Charm"),
        (["orlando", "tampa", "metro area", "metropolitan"],   "Metro Access"),
        (["beach", "coastal", "gulf", "ocean"],                "Coastal Living"),
        (["family", "families", "great schools"],              "Family-Friendly"),
        (["mountain", "hiking", "elevation", "foothills"],     "Mountain Access"),
        (["downtown", "urban", "walkable", "transit"],         "Near Downtown"),
    ]:
        if any(kw in lo for kw in keywords):
            tags.append(tag)
    # Only add a generic tag if we couldn't derive anything meaningful
    if not tags:
        tags.append("Suburban Living")
    return tags[:5]


def _derive_amenities_from_text(text):
    """Generate location-based nearby amenities derived from the Wikipedia extract.
    Only includes real area features — no generic construction/home features."""
    lo = text.lower()
    amenities = []
    if any(k in lo for k in ["lake", "river", "springs", "waterfront", "bay"]):
        amenities.append("Water Recreation & Natural Areas")
    if any(k in lo for k in ["state park", "nature", "preserve", "forest"]):
        amenities.append("State Parks & Nature Preserves")
    if any(k in lo for k in ["trail", "hike", "bike", "cycling", "greenway"]):
        amenities.append("Trails & Outdoor Recreation")
    if any(k in lo for k in ["horse", "equestrian", "ranch"]):
        amenities.append("Equestrian & Ranch Activities")
    if any(k in lo for k in ["golf", "country club"]):
        amenities.append("Golf Courses Nearby")
    if any(k in lo for k in ["shopping", "mall", "retail", "plaza", "grocery"]):
        amenities.append("Shopping & Retail Centers")
    if any(k in lo for k in ["restaurant", "dining", "downtown", "eateries"]):
        amenities.append("Local Dining & Restaurants")
    if any(k in lo for k in ["school", "university", "college", "library"]):
        amenities.append("Schools & Educational Facilities")
    if any(k in lo for k in ["recreation center", "ymca", "fitness", "gym", "sports complex"]):
        amenities.append("Recreation & Fitness Centers")
    if any(k in lo for k in ["park", "playground", "community park"]):
        amenities.append("Community Parks & Playgrounds")
    # Ensure we always return something meaningful even if keywords don't match
    if not amenities:
        amenities = ["Local Parks & Open Spaces", "Nearby Schools", "Community Recreation"]
    return amenities[:5]
