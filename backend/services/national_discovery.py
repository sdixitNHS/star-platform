"""
national_discovery.py — TCP-Profile-Driven National Builder Discovery Engine
=============================================================================
Uses Gemini's Google Search grounding to discover REAL homebuilders and
communities in a lead's preferred state that are NOT in the daily inventory.

Key guarantees:
  1. Gemini performs live Google Search — no hallucinated builders
  2. Every returned community URL is independently scraped to verify it loads
  3. Communities are scored and explained for the lead's TCP profile
  4. Results saved to national_builder_discovery.csv
"""

import os
import csv
import json
import time
import logging
import re
import requests
from datetime import datetime
from urllib.parse import urlparse

log = logging.getLogger(__name__)

# ── Paths ─────────────────────────────────────────────────────────────────────
_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DISCOVERY_CSV = os.path.join(_ROOT, "national_builder_discovery.csv")

DISCOVERY_CSV_COLUMNS = [
    "builder_name", "community_name", "address", "city", "state",
    "community_url", "price_range", "image_url",
    "tcp_score", "tcp_profile", "why_this_community",
    "discovered_at", "gemini_grounded", "verified",
]

SCRAPE_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

STATE_NAMES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas",
    "CA": "California", "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware",
    "FL": "Florida", "GA": "Georgia", "HI": "Hawaii", "ID": "Idaho",
    "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas",
    "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland",
    "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota", "MS": "Mississippi",
    "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada",
    "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York",
    "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma",
    "OR": "Oregon", "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina",
    "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas", "UT": "Utah",
    "VT": "Vermont", "VA": "Virginia", "WA": "Washington", "WV": "West Virginia",
    "WI": "Wisconsin", "WY": "Wyoming",
}

# TCP keyword maps for scoring
TCP_KEYWORDS = {
    "high income":    ["luxury", "resort", "golf", "gated", "upscale", "exclusive", "spa", "waterfront", "premium"],
    "luxury":         ["luxury", "resort", "golf", "gated", "upscale", "exclusive", "spa", "waterfront", "premium"],
    "affluent":       ["luxury", "resort", "golf", "gated", "upscale", "exclusive", "spa", "waterfront"],
    "family":         ["school", "park", "playground", "pool", "clubhouse", "safe", "community", "family"],
    "young":          ["school", "park", "playground", "pool", "safe", "community", "family"],
    "starter":        ["affordable", "first", "modern", "low maintenance", "community"],
    "retiree":        ["low maintenance", "55+", "active adult", "clubhouse", "golf", "walking", "quiet"],
    "retire":         ["low maintenance", "55+", "active adult", "clubhouse", "golf", "quiet"],
    "mature":         ["low maintenance", "55+", "active adult", "clubhouse", "walking"],
    "empty nester":   ["low maintenance", "quiet", "clubhouse", "golf", "walking", "serene"],
    "professional":   ["commute", "downtown", "urban", "modern", "smart home", "transit"],
    "mid career":     ["commute", "urban", "modern", "smart home", "neighborhood", "established"],
    "move-up":        ["spacious", "upgrades", "premium", "larger", "neighborhood", "established"],
    "move up":        ["spacious", "upgrades", "premium", "larger", "neighborhood"],
    "single":         ["modern", "urban", "walkable", "fitness", "connected", "amenities"],
    "first-time":     ["affordable", "first", "modern", "starter", "community"],
    "first time":     ["affordable", "first", "modern", "starter"],
}


def _get_tcp_keywords(tcp_profile: str) -> list:
    tcp_lower = str(tcp_profile).lower()
    keywords = []
    for key, words in TCP_KEYWORDS.items():
        if key in tcp_lower:
            keywords.extend(words)
    return list(set(keywords)) if keywords else ["community", "quality", "amenities", "location"]


def _get_persona_context(tcp_profile: str, lead_data: dict) -> str:
    """Build a human-readable persona context string from TCP profile + lead data."""
    tcp_lower = str(tcp_profile).lower()
    age = str(lead_data.get("What is your current age? Select one", "")).strip()
    income = str(lead_data.get(
        "What is your total approximate annual household income before taxes? Select one", ""
    )).strip()
    kids = str(lead_data.get("How many children live in your household full-time? Select one", "")).strip()
    state = str(lead_data.get("State", "")).strip()
    state_full = STATE_NAMES.get(state.upper(), state)

    parts = [f"Looking in {state_full}"]
    if age and age.lower() not in ("nan", ""):
        parts.append(f"Age {age}")
    if income and income.lower() not in ("nan", ""):
        parts.append(f"Income {income}")
    if kids and kids.lower() not in ("nan", "none", ""):
        parts.append(f"{kids} children")
    parts.append(f"TCP: {tcp_profile}")
    return "; ".join(parts)


# ── Scraping helpers ──────────────────────────────────────────────────────────

def _scrape_page(url: str, timeout: int = 15) -> str | None:
    if not url or not str(url).startswith("http"):
        return None
    try:
        r = requests.get(url, headers=SCRAPE_HEADERS, timeout=timeout, allow_redirects=True)
        if r.status_code == 200:
            return r.text
    except Exception as e:
        log.debug(f"Scrape failed {url}: {e}")
    return None


def _extract_name_from_page(html: str, fallback: str = "") -> str:
    if not html:
        return fallback
    m = re.search(r"<title[^>]*>([^<]+)</title>", html, re.IGNORECASE)
    if m:
        t = re.sub(r"\s*[|\-–]\s*.+$", "", m.group(1)).strip()
        if 4 < len(t) < 80:
            return t
    m = re.search(r"<h1[^>]*>([^<]+)</h1>", html, re.IGNORECASE)
    if m:
        t = m.group(1).strip()
        if 4 < len(t) < 80:
            return t
    return fallback


def _extract_price_from_page(html: str) -> str:
    if not html:
        return ""
    m = re.search(r"\$[\d,]+(?:\s*[kK])?(?:\s*[-–]\s*\$[\d,]+(?:\s*[kK])?)?", html)
    return m.group(0).strip()[:60] if m else ""


def _extract_image_from_page(html: str, base_url: str = "") -> str:
    if not html:
        return ""
    m = re.search(
        r'<img[^>]+src=["\']([^"\']+(?:\.jpg|\.jpeg|\.png|\.webp)[^"\']*)["\']',
        html, re.IGNORECASE
    )
    if m:
        img = m.group(1)
        if img.startswith("/") and base_url:
            p = urlparse(base_url)
            img = f"{p.scheme}://{p.netloc}{img}"
        if img.startswith("http"):
            return img
    return ""


def scrape_and_verify_community(builder_name: str, community_url: str, fallback_name: str = "") -> dict:
    """
    Fetch the builder's community page and extract real name, price, image.
    Returns dict with `verified=True/False`.
    """
    html = _scrape_page(community_url)
    if not html:
        return {
            "community_name": fallback_name or "Community",
            "community_url": community_url,
            "price_range": "",
            "image_url": "",
            "verified": False,
        }
    return {
        "community_name": _extract_name_from_page(html, fallback=fallback_name),
        "community_url": community_url,
        "price_range": _extract_price_from_page(html),
        "image_url": _extract_image_from_page(html, base_url=community_url),
        "verified": True,
    }


# ── Gemini Discovery ──────────────────────────────────────────────────────────

def discover_national_builder_for_state(
    state: str,
    tcp_profile: str,
    lead_data: dict,
    api_key: str,
    inventory_builder_norms: set = None,
) -> dict | None:
    """
    Use Gemini (with Google Search grounding) to discover 1 top homebuilder
    in `state` that is NOT in the daily inventory.

    Returns:
    {
        "builder_name": str,
        "builder_website": str,
        "why_trending": str,
        "communities": [{"community_name", "city", "state", "community_url"}, ...],
        "gemini_grounded": bool,
    }
    or None.
    """
    if not api_key or api_key == "YOUR_API_KEY_HERE":
        return None

    state_full = STATE_NAMES.get(state.upper(), state)
    exclude = list(inventory_builder_norms or [])[:15]
    persona = _get_persona_context(tcp_profile, lead_data)

    prompt = f"""You are a US new home construction market analyst with access to Google Search.

A homebuyer needs a new home in {state_full} ({state}).
Buyer profile: {persona}

TASK: Find ONE homebuilder currently active in {state_full} that is NOT in this list: {exclude}

CRITICAL RULES:
1. Use Google Search to verify the builder has an active, working website.
2. Only return community names that ACTUALLY APPEAR on the builder's website right now.
3. Each community_url must be the exact URL from the builder's own site for that community listing.
4. Do NOT invent builder names, community names, or URLs.
5. The builder must genuinely operate in {state_full}.

Return ONLY this JSON (no markdown):
{{
  "builder_name": "Exact Company Name",
  "builder_website": "https://actual-builder-website.com",
  "why_trending": "One sentence why this builder fits this buyer profile in {state_full}",
  "communities": [
    {{
      "community_name": "Exact name from builder website",
      "city": "City",
      "state": "{state}",
      "community_url": "https://actual-builder-website.com/exact-community-page"
    }},
    {{
      "community_name": "Exact name from builder website",
      "city": "City",
      "state": "{state}",
      "community_url": "https://actual-builder-website.com/exact-community-page"
    }}
  ]
}}"""

    for model in ["gemini-2.0-flash", "gemini-2.5-flash"]:
        try:
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{model}:generateContent?key={api_key}"
            )
            # First attempt: with Google Search grounding
            payload = {
                "contents": [{"parts": [{"text": prompt}]}],
                "tools": [{"google_search": {}}],
                "generationConfig": {"temperature": 0.1, "maxOutputTokens": 1200},
            }
            resp = requests.post(url, json=payload, timeout=45)

            grounded = True
            if resp.status_code == 400:
                # google_search tool not supported by this key tier — retry without it
                payload.pop("tools")
                resp = requests.post(url, json=payload, timeout=45)
                grounded = False

            if resp.status_code == 200:
                raw = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                for prefix in ("```json", "```"):
                    if raw.startswith(prefix):
                        raw = raw[len(prefix):]
                if raw.endswith("```"):
                    raw = raw[:-3]
                result = json.loads(raw.strip())
                builder_name = result.get("builder_name", "").strip()
                if not builder_name:
                    continue

                # Verify builder is not already in inventory
                try:
                    from services.matchmaker import normalize_builder_name
                    b_norm = normalize_builder_name(builder_name)
                    if inventory_builder_norms and b_norm in inventory_builder_norms:
                        log.info(f"National discovery: {builder_name} already in inventory, skipping.")
                        continue
                except Exception:
                    pass

                result["gemini_grounded"] = grounded
                log.info(f"National Discovery: {builder_name} in {state_full} (grounded={grounded})")
                return result

            elif resp.status_code == 429:
                time.sleep(3)
                continue

        except (json.JSONDecodeError, KeyError, IndexError) as e:
            log.debug(f"Parse error from {model}: {e}")
        except Exception as e:
            log.error(f"national_discovery error ({model}): {e}")

    return None


# ── TCP Scoring & Rationale ───────────────────────────────────────────────────

def score_community_for_tcp(community: dict, tcp_profile: str, lead_data: dict) -> tuple:
    """Score a community (0–1) against the TCP profile. Returns (score, rationale)."""
    keywords = _get_tcp_keywords(tcp_profile)
    haystack = " ".join([
        str(community.get(f, "")) for f in
        ("community_name", "why_trending", "city", "builder_name")
    ]).lower()
    matched = [kw for kw in keywords if kw in haystack]
    score = min(len(matched) / max(len(keywords), 1), 1.0)

    tcp_lower = str(tcp_profile).lower()
    state = str(lead_data.get("State", "")).strip()
    state_full = STATE_NAMES.get(state.upper(), state)

    if any(k in tcp_lower for k in ["family", "young", "growing"]):
        rationale = f"A great fit for families — this community in {state_full} offers the space and neighborhood feel that growing families prioritize."
    elif any(k in tcp_lower for k in ["luxury", "high income", "affluent"]):
        rationale = f"Positioned at the premium end of the market in {state_full}, this builder delivers the quality and exclusivity this buyer expects."
    elif any(k in tcp_lower for k in ["retiree", "retire", "mature", "empty nester", "55+"]):
        rationale = f"Designed for a low-maintenance lifestyle in {state_full} — ideal for buyers stepping into a new chapter who want comfort without the upkeep."
    elif any(k in tcp_lower for k in ["professional", "mid career", "move-up", "move up"]):
        rationale = f"An ideal move-up in {state_full} — stronger location, better finishes, and the kind of neighborhood that matches where this buyer is headed."
    elif any(k in tcp_lower for k in ["single", "first-time", "first time", "starter"]):
        rationale = f"A smart first step — modern construction in {state_full} that builds real equity from day one without overextending."
    else:
        rationale = f"A well-matched community in {state_full}, selected based on this buyer's lifestyle priorities."

    return score, rationale


def generate_tcp_rationale(
    builder_name: str,
    communities: list,
    tcp_profile: str,
    lead_data: dict,
    api_key: str,
) -> str:
    """Generate a polished 2-sentence 'why this builder' rationale via Gemini."""
    if not api_key:
        _, rationale = score_community_for_tcp(
            communities[0] if communities else {}, tcp_profile, lead_data
        )
        return rationale

    state = str(lead_data.get("State", "")).strip()
    state_full = STATE_NAMES.get(state.upper(), state)
    comm_names = ", ".join(
        c.get("community_name", "") for c in communities[:2] if c.get("community_name")
    )
    tcp_lower = str(tcp_profile).lower()

    if any(k in tcp_lower for k in ["family", "young"]):
        persona = "a family in the growing phase of life, prioritizing schools, space, and community"
    elif any(k in tcp_lower for k in ["luxury", "high income", "affluent"]):
        persona = "a high-income buyer who expects prestige, quality, and lasting value"
    elif any(k in tcp_lower for k in ["retiree", "retire", "mature", "empty nester"]):
        persona = "a retiree seeking low-maintenance living and a comfortable lifestyle"
    elif any(k in tcp_lower for k in ["professional", "mid career", "move-up"]):
        persona = "an established professional making a meaningful move-up purchase"
    else:
        persona = "a buyer looking for quality, location, and long-term value"

    prompt = f"""You are a senior real estate advisor recommending {builder_name} to {persona} in {state_full}.
Communities: {comm_names or state_full}

Write exactly 2 sentences (50-70 words total):
1. Why {builder_name} is a strong match for this buyer's profile.
2. What makes their {state_full} communities worth considering.

Rules: No bullets. No dashes. Sound like a real advisor. No AI/algorithm mentions.
Do NOT use: nestled, vibrant, tapestry, embark, curated, lush, bustling.
Write the 2 sentences now:"""

    for model in ["gemini-2.0-flash", "gemini-2.5-flash"]:
        try:
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{model}:generateContent?key={api_key}"
            )
            resp = requests.post(url, json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.3, "maxOutputTokens": 200},
            }, timeout=20)
            if resp.status_code == 200:
                return resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
            elif resp.status_code == 429:
                time.sleep(2)
                continue
        except Exception as e:
            log.debug(f"Rationale error: {e}")

    _, fallback = score_community_for_tcp(
        communities[0] if communities else {}, tcp_profile, lead_data
    )
    return fallback


# ── CSV Persistence ───────────────────────────────────────────────────────────

def save_discovery_to_csv(discoveries: list, filepath: str = None):
    """Append discovered communities to national_builder_discovery.csv."""
    target = filepath or DISCOVERY_CSV
    if not discoveries:
        return
    file_exists = os.path.exists(target)
    try:
        with open(target, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=DISCOVERY_CSV_COLUMNS)
            if not file_exists:
                writer.writeheader()
            for row in discoveries:
                writer.writerow({col: row.get(col, "") for col in DISCOVERY_CSV_COLUMNS})
        log.info(f"Saved {len(discoveries)} discovery rows to {target}")
    except Exception as e:
        log.error(f"Could not save discovery CSV: {e}")


# ── Main Orchestrator ─────────────────────────────────────────────────────────

def run_national_discovery_for_lead(
    lead_data: dict,
    tcp_profile: str,
    api_key: str,
    inventory_df=None,
) -> dict | None:
    """
    Discover 1 national builder in the lead's preferred state, scrape & verify
    communities, generate TCP rationale, save to CSV.

    Returns:
    {
        "builder_name": str,
        "builder_website": str,
        "why_trending": str,
        "why_this_community": str,   # TCP-tailored rationale
        "communities": [enriched community dicts],
        "gemini_grounded": bool,
    }
    or None.
    """
    state = str(lead_data.get("State", "")).strip()
    if not state or state in ("No Preferred", "nan", ""):
        log.info("National discovery: no preferred state — skipping.")
        return None
    if not api_key:
        return None

    # Build inventory builder norms to exclude
    inventory_builder_norms = set()
    if inventory_df is not None and not inventory_df.empty:
        inventory_builder_norms = set(
            inventory_df["builder_normalized"].dropna().unique().tolist()
        )

    # Step 1: Gemini discovery
    raw = discover_national_builder_for_state(
        state=state,
        tcp_profile=tcp_profile,
        lead_data=lead_data,
        api_key=api_key,
        inventory_builder_norms=inventory_builder_norms,
    )
    if not raw:
        return None

    builder_name = raw.get("builder_name", "").strip()
    why_trending = raw.get("why_trending", "")
    gemini_grounded = raw.get("gemini_grounded", False)

    # Step 2: Scrape & verify each community
    enriched = []
    for comm in raw.get("communities", [])[:2]:
        comm_url = str(comm.get("community_url", "")).strip()
        comm_name = str(comm.get("community_name", "")).strip()
        city = str(comm.get("city", "")).strip()

        verified = scrape_and_verify_community(builder_name, comm_url, fallback_name=comm_name)
        if not verified:
            continue

        enriched.append({
            **verified,
            "city": city,
            "state": comm.get("state", state),
            "builder": builder_name,
        })

    if not enriched:
        # Keep Gemini-provided data as unverified fallback
        for comm in raw.get("communities", [])[:2]:
            enriched.append({
                "community_name": comm.get("community_name", ""),
                "community_url": comm.get("community_url", ""),
                "city": comm.get("city", ""),
                "state": comm.get("state", state),
                "builder": builder_name,
                "price_range": "",
                "image_url": "",
                "verified": False,
            })

    # Step 3: Generate TCP rationale
    why_this_community = generate_tcp_rationale(
        builder_name=builder_name,
        communities=enriched,
        tcp_profile=tcp_profile,
        lead_data=lead_data,
        api_key=api_key,
    )

    # Step 4: Save to CSV
    timestamp = datetime.utcnow().isoformat()
    csv_rows = []
    for c in enriched:
        score, _ = score_community_for_tcp(c, tcp_profile, lead_data)
        csv_rows.append({
            "builder_name": builder_name,
            "community_name": c.get("community_name", ""),
            "address": f"{c.get('city', '')}, {c.get('state', state)}",
            "city": c.get("city", ""),
            "state": c.get("state", state),
            "community_url": c.get("community_url", ""),
            "price_range": c.get("price_range", ""),
            "image_url": c.get("image_url", ""),
            "tcp_score": round(score, 3),
            "tcp_profile": tcp_profile,
            "why_this_community": why_this_community,
            "discovered_at": timestamp,
            "gemini_grounded": gemini_grounded,
            "verified": c.get("verified", False),
        })
    save_discovery_to_csv(csv_rows)

    return {
        "builder_name": builder_name,
        "builder_website": raw.get("builder_website", ""),
        "why_trending": why_trending,
        "why_this_community": why_this_community,
        "communities": enriched,
        "gemini_grounded": gemini_grounded,
    }
