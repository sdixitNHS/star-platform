"""
external_apis.py — Simplified

Since community intelligence now comes from Gemini with Google Search grounding,
this module only provides:
  - geocode_address()  → lat/lng for a community address (uses Google Maps Geocoding API)
  - Haversine commute estimate (no Distance Matrix required)

APIs NO LONGER NEEDED: WalkScore, Yelp, Google Distance Matrix.
"""

import os
import math
import requests
import urllib.parse
from dotenv import load_dotenv

load_dotenv(override=True)


def _haversine_miles(lat1, lng1, lat2, lng2):
    """Straight-line distance between two lat/lng points in miles."""
    R = 3958.8
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2
    return 2 * R * math.asin(math.sqrt(a))


def geocode_address(address, url=""):
    """
    Convert an address (or URL-enhanced community name) to lat/lng.
    Returns ({"lat": ..., "lng": ...}, None) on success, (None, error_str) on failure.
    """
    api_key = os.getenv("GOOGLE_MAPS_API_KEY")
    if not api_key:
        print("DEBUG GEOCODE: No GOOGLE_MAPS_API_KEY set")
        return None, "Missing GOOGLE_MAPS_API_KEY"

    # Try to build a more specific address from the URL slug
    query = _url_enhanced_address(address, url)

    geo_url = f"https://maps.googleapis.com/maps/api/geocode/json?address={urllib.parse.quote(query)}&key={api_key}"
    try:
        data = requests.get(geo_url, timeout=5).json()
        if data.get("status") == "OK" and data.get("results"):
            loc = data["results"][0]["geometry"]["location"]
            print(f"DEBUG GEOCODE: {query} -> {loc}")
            return loc, None
        else:
            # Fallback: try raw address
            if query != address:
                geo_url2 = f"https://maps.googleapis.com/maps/api/geocode/json?address={urllib.parse.quote(address)}&key={api_key}"
                data2 = requests.get(geo_url2, timeout=5).json()
                if data2.get("status") == "OK" and data2.get("results"):
                    loc = data2["results"][0]["geometry"]["location"]
                    print(f"DEBUG GEOCODE: Fallback raw address -> {loc}")
                    return loc, None
            print(f"DEBUG GEOCODE: status={data.get('status')} for '{query}'")
            return None, data.get("status", "UNKNOWN_ERROR")
    except Exception as e:
        print(f"DEBUG GEOCODE: Exception: {e}")
        return None, str(e)


def _url_enhanced_address(address, url):
    """Build a more specific geocodable address using the URL community slug."""
    if url:
        try:
            path = urllib.parse.urlparse(str(url)).path.rstrip("/")
            slug = path.split("/")[-1]
            if slug and len(slug) > 3 and slug not in ["homes", "communities", "new-homes"]:
                community_hint = slug.replace("-", " ").title()
                combined = f"{community_hint}, {address}"
                return combined
        except Exception:
            pass
    return address


# ── fetch_all_external_data kept as a no-op stub so old imports don't break ──
def fetch_all_external_data(address, url=""):
    """
    Deprecated stub — community data now comes from Gemini in amenities_engine.py.
    Returns empty dict so any legacy callers don't crash.
    """
    print("DEBUG EXTERNAL: fetch_all_external_data() is a no-op stub — data comes from Gemini now")
    return {}
