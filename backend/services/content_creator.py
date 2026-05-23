import requests
import random

# Large pool of residential Unsplash photos — randomly shuffled per email generation
_IMAGE_POOL = [
    "https://images.unsplash.com/photo-1600596542815-ffad4c1539a9?w=1200&q=80&auto=format&fit=crop",
    "https://images.unsplash.com/photo-1564013799919-ab600027ffc6?w=1200&q=80&auto=format&fit=crop",
    "https://images.unsplash.com/photo-1512917774080-9991f1c4c750?w=1200&q=80&auto=format&fit=crop",
    "https://images.unsplash.com/photo-1568605114967-8130f3a36994?w=1200&q=80&auto=format&fit=crop",
    "https://images.unsplash.com/photo-1583608205776-bfd35f0d9f83?w=1200&q=80&auto=format&fit=crop",
    "https://images.unsplash.com/photo-1523217582562-09d0def993a6?w=1200&q=80&auto=format&fit=crop",
    "https://images.unsplash.com/photo-1570129477492-45c003edd2be?w=1200&q=80&auto=format&fit=crop",
    "https://images.unsplash.com/photo-1605276374104-dee2a0ed3cd6?w=1200&q=80&auto=format&fit=crop",
    "https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=1200&q=80&auto=format&fit=crop",
    "https://images.unsplash.com/photo-1582268611958-ebfd161ef9cf?w=1200&q=80&auto=format&fit=crop",
    "https://images.unsplash.com/photo-1554995207-c18c203602cb?w=1200&q=80&auto=format&fit=crop",
    "https://images.unsplash.com/photo-1600047509807-ba8f99d2cdde?w=1200&q=80&auto=format&fit=crop",
    "https://images.unsplash.com/photo-1516455590571-18256e5bb9ff?w=1200&q=80&auto=format&fit=crop",
    "https://images.unsplash.com/photo-1600566753190-17f0baa2a6c3?w=1200&q=80&auto=format&fit=crop",
    "https://images.unsplash.com/photo-1580587771525-78b9dba3b914?w=1200&q=80&auto=format&fit=crop",
]
CARD_IMAGES = _IMAGE_POOL[:3]  # legacy alias


def _get_card_images(n=3):
    """Return n unique random images from the pool. Reshuffled each call."""
    pool = _IMAGE_POOL.copy()
    random.shuffle(pool)
    return pool[:n]



def _clean(v):
    """Strip dummy/placeholder values from API data."""
    if not v or not isinstance(v, str):
        return ""
    lo = v.strip().lower()
    if any(x in lo for x in ["no data", "unavailable", "n/a", "none", "not provided", "unknown", "not available"]):
        return ""
    return v.strip()


def _strip_dashes(text):
    """
    Post-process any email text to remove ALL dash-style separators that make
    the email look templated rather than human-written.

    Replacements:
      '---'  or  '---'  (horizontal rule lines)  -> removed entirely
      ' — '  (em-dash with spaces)               -> ', ' (comma-space, reads naturally)
    """
    import re
    if not isinstance(text, str):
        return text
    # Remove standalone separator lines like '---' or '----'
    text = re.sub(r'^\s*-{2,}\s*$', '', text, flags=re.MULTILINE)
    # Em-dash with surrounding spaces -> comma+space for natural flow
    text = text.replace(' \u2014 ', ', ')
    text = text.replace(' \u2013 ', ', ')  # en-dash with spaces
    text = text.replace(' - ', ', ')       # standard hyphen with spaces
    # Em-dash without spaces -> just remove it
    text = text.replace('\u2014', '')
    # Double hyphen with spaces -> comma+space
    text = text.replace(' -- ', ', ')
    # Double hyphen -> remove
    text = text.replace('--', '')
    # Clean up any double commas or comma+period that the above might create
    text = re.sub(r',\s*,', ',', text)
    text = re.sub(r',\s*\.', '.', text)
    # Collapse multiple blank lines left by removed separator lines
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def _build_why_this_community(c, is_primary):
    """
    Build a short 1–2 sentence 'Why This Community' blurb from enrichment data.
    Uses amenities, lifestyle tags, schools, walk score, commute time — zero
    extra API calls needed since this data is already on the community dict.
    """
    amenities   = [a for a in c.get("amenities", []) if a]
    tags        = [t for t in c.get("lifestyle_tags", []) if t]
    schools     = [s.get("name", "") for s in c.get("schools", []) if s.get("name")]
    commute     = _clean(c.get("commute_time", ""))
    walk        = _clean(c.get("walk_score", ""))
    hotspot     = _clean(c.get("local_hotspot", ""))
    name        = c.get("community_name", "This community")

    parts = []

    # Lifestyle hook
    if tags:
        tag_str = " & ".join(tags[:2])
        parts.append(f"Matched to your <strong>{tag_str}</strong> lifestyle")

    # Top amenities
    if len(amenities) >= 2:
        parts.append(f"featuring {amenities[0].lower()} and {amenities[1].lower()}")
    elif len(amenities) == 1:
        parts.append(f"featuring {amenities[0].lower()}")

    # School callout
    if schools:
        parts.append(f"with access to {schools[0]}")

    sentence1 = (", ".join(parts).capitalize() + ".") if parts else ""

    # Location / commute sentence
    sentence2_parts = []
    if commute:
        if commute[0].isdigit() or commute.startswith('~'):
            sentence2_parts.append(f"An easy {commute}")
        else:
            sentence2_parts.append(commute)
            
    if hotspot:
        sentence2_parts.append(f"Minutes from {hotspot}")
        
    if walk:
        sentence2_parts.append(walk)

    # Note: Using ". " to join since the elements themselves are usually complete phrases
    sentence2 = ". ".join(p[0].upper() + p[1:] for p in sentence2_parts) + "." if sentence2_parts else ""

    blurb = " ".join(filter(None, [sentence1, sentence2]))
    if not blurb:
        blurb = f"{name} was selected based on your profile as a strong lifestyle and location match."

    accent = "#8a6f50" if is_primary else "#6b5b4e"
    bg     = "rgba(184,146,74,0.08)" if is_primary else "rgba(184,146,74,0.04)"
    border = "#b8924a" if is_primary else "#c9b89a"

    return (
        f'<div style="background:{bg};border-left:3px solid {border};'
        f'padding:14px 18px;margin-bottom:16px;border-radius:0 4px 4px 0;">'
        f'<p style="margin:0 0 5px 0;color:{accent};font-size:10px;font-weight:700;'
        f'text-transform:uppercase;letter-spacing:1.2px;font-family:\'Inter\',-apple-system,BlinkMacSystemFont,\'Segoe UI\',sans-serif;">Why This Community</p>'
        f'<p style="margin:0;color:#2c2218;font-size:13px;line-height:1.65;font-family:\'Inter\',-apple-system,BlinkMacSystemFont,\'Segoe UI\',sans-serif;">{blurb}</p>'
        f'</div>'
    )


def generate_html_inventory_cards(communities_list):
    """
    Renders up to 3 community cards as HTML in an alternating flyer layout.
    Odd cards  (0, 2): image LEFT,  text RIGHT
    Even cards (1):    image RIGHT, text LEFT
    Matches the warm cream real-estate listing flyer aesthetic.
    """
    if not isinstance(communities_list, list) or not communities_list:
        return ""

    try:
        import re
        cards_html = ""
        card_images = _get_card_images(len(communities_list[:3]))

        TAN_LABEL  = "#c9b89a"      # address label background
        TAN_DARK   = "#8a6f50"      # address label text
        GOLD_LABEL = "#b8924a"      # primary "Best Match" accent
        BODY_TXT   = "#4a3f35"      # body copy color
        SERIF_FONT = "'Cormorant Garamond',Georgia,'Times New Roman',serif"
        SANS_FONT  = "'Inter',Helvetica,Arial,sans-serif"

        for idx, c in enumerate(communities_list[:3]):
            if not isinstance(c, dict):
                continue

            is_primary = (idx == 0)

            # ── Name cleanup ──────────────────────────────────────────────
            c_name_raw  = c.get("community_name", "Featured Community")
            c_name_clean = re.sub(
                r'(?i)(Area Communities|New 55 & Over Community|New 55\+|'
                r'Active Adult Community|New Home Community|Homes For Sale)',
                '', c_name_raw
            )
            c_name = " ".join(c_name_clean.split()).title().strip()
            c_city  = c.get("city", "Local")
            c_state = c.get("state", "")
            if c_name.lower().endswith(f" in {c_city.lower()}"):
                c_name = c_name[:-len(f" in {c_city}")].strip()

            c_price    = c.get("price", "")
            
            c_url_raw = c.get("url")
            if not c_url_raw or str(c_url_raw).strip().lower() in ('nan', 'none', ''):
                import urllib.parse
                sq = f"{c_name} {c_city} {c_state} {c.get('builder', '')} matching homes"
                c_url = "https://www.google.com/search?q=" + urllib.parse.quote(sq)
            else:
                c_url = str(c_url_raw)
                
            hero_image = card_images[idx]

            # ── Pull data ─────────────────────────────────────────────────
            amenities = c.get("amenities", [])[:4]
            schools   = c.get("schools", [])[:2]
            tags      = c.get("lifestyle_tags", [])[:4]
            ws        = _clean(c.get("walk_score", ""))
            ct        = _clean(c.get("commute_time", ""))
            hs        = _clean(c.get("local_hotspot", ""))
            
            if ws: ws = re.split(r' — | - | \| ', ws)[0].strip()
            if ct: ct = re.split(r' — | - | \| ', ct)[0].strip()
            if hs: hs = re.split(r' — | - | \| ', hs)[0].strip()

            raw_desc = c.get("builder_description", "")
            blurb = ""
            
            if raw_desc:
                b = re.split(r' \| | - | — ', raw_desc)[0].strip()
                if "Discover " in b:
                    b = b[b.index("Discover "):]
                elif "Welcome to " in b:
                    b = b[b.index("Welcome to "):]
                
                # Filter out junk sentences
                junk = ["online sales", "sales team", "ask your", "shop homes", "new condo", "new home for sale", "lots for sale"]
                sentences = [s.strip() for s in b.split('.') if s.strip() and len(s.split()) >= 4]
                
                clean_sentences = [
                    s for s in sentences 
                    if not any(j in s.lower() for j in junk)
                ]
                
                for s in clean_sentences:
                    if len(blurb) + len(s) < 250:
                        blurb += s + ". "
                    else:
                        break
                
                blurb = blurb.strip()
                
                if not blurb or len(blurb) < 30 or blurb[0].isdigit() or blurb.lower().startswith(c_name.lower()):
                    blurb = ""
            
            # If the scraped description yielded garbage, fall back to the AI-generated profile
            if not blurb:
                blurb = c.get("community_character", "").strip()
                if blurb and len(blurb) > 280:
                    last_period = blurb[:275].rfind('.')
                    blurb = blurb[:last_period+1] if last_period > 0 else blurb[:275] + "..."
            
            # Ultimate fallback to ensure the section never disappears
            if not blurb:
                blurb = f"Discover an exceptional lifestyle in {c_city}, offering a premier community experience and beautifully designed homes."
            # ── Address label (tan bar like the flyer) ────────────────────
            location_str = f"{c_name}, {c_city}" if c_city and c_city.lower() != "local" else c_name
            if c_state:
                location_str += f", {c_state}"

            label_bg   = GOLD_LABEL if is_primary else TAN_LABEL

            best_fit_header = (
                f'<p style="margin:0 0 10px 0;font-family:{SANS_FONT};font-size:11px;'
                f'font-weight:800;letter-spacing:1.5px;text-transform:uppercase;color:{GOLD_LABEL};">'
                f'TOP MATCH FOR YOUR PROFILE</p>'
            ) if is_primary else ""

            # ── Builder header (matching Streamlit UI) ────────────────────
            builder_name = c.get("builder", "")
            builder_header = ""
            if builder_name and str(builder_name).lower() not in ('', 'nan', 'none'):
                builder_header = (
                    f'<div style="margin-bottom:12px; border-bottom:1px solid #d4c9bc; padding-bottom:8px;">'
                    f'<span style="font-family:{SANS_FONT}; font-size:14px; font-weight:600; color:{BODY_TXT};">'
                    f'{builder_name}</span></div>'
                )

            address_label = (
                builder_header +
                best_fit_header +
                f'<table cellpadding="0" cellspacing="0" border="0" style="margin-bottom:12px;">'
                f'<tr><td style="background-color:{label_bg};padding:7px 16px;">'
                f'<span style="font-family:{SANS_FONT};font-size:13px;font-weight:700;'
                f'color:#000000;letter-spacing:0.3px;">{location_str}</span>'
                f'</td></tr></table>'
            )

            # ── Price ─────────────────────────────────────────────────────
            price_html = ""
            if c_price and str(c_price).lower() not in ["contact for pricing", "nan", ""]:
                price_html = (
                    f'<p style="margin:0 0 10px 0;font-family:{SANS_FONT};'
                    f'font-size:18px;font-weight:600;color:#2c2218;">{c_price}</p>'
                )

            # ── Why This Community / blurb ─────────────────────────────────
            blurb_html = ""
            if blurb:
                blurb_html = (
                    f'<p style="margin:0 0 4px 0;font-family:{SANS_FONT};font-size:11px;'
                    f'font-weight:700;text-transform:uppercase;letter-spacing:1px;color:{TAN_DARK};">'
                    f'Why This Community</p>'
                    f'<p style="margin:0 0 12px 0;font-family:{SANS_FONT};'
                    f'font-size:13px;line-height:1.6;color:{BODY_TXT};">{blurb}</p>'
                )

            # ── Lifestyle tags ────────────────────────────────────────────
            tags_html = ""
            for tag in tags:
                tags_html += (
                    f'<span style="display:inline-block;background:#ece8e1;'
                    f'color:#6b5b4e;font-size:10px;font-weight:600;letter-spacing:0.8px;'
                    f'text-transform:uppercase;padding:3px 9px;border-radius:3px;'
                    f'margin-right:5px;margin-bottom:5px;font-family:{SANS_FONT};">{tag}</span>'
                )
            if tags_html:
                tags_html = f'<div style="margin-bottom:12px;">{tags_html}</div>'

            # ── Commute / walkability pills ───────────────────────────────
            pills_html = ""
            if ct:
                pills_html += f'<span style="display:inline-block;background:#ece8e1;color:#6b5b4e;font-size:11px;padding:3px 9px;border-radius:3px;margin-right:5px;margin-bottom:5px;font-family:{SANS_FONT};">{ct}</span>'
            if ws:
                pills_html += f'<span style="display:inline-block;background:#ece8e1;color:#6b5b4e;font-size:11px;padding:3px 9px;border-radius:3px;margin-right:5px;margin-bottom:5px;font-family:{SANS_FONT};">{ws}</span>'
            if hs:
                pills_html += f'<span style="display:inline-block;background:#ece8e1;color:#6b5b4e;font-size:11px;padding:3px 9px;border-radius:3px;margin-right:5px;margin-bottom:5px;font-family:{SANS_FONT};">{hs}</span>'
            if pills_html:
                pills_html = f'<div style="margin-bottom:12px;">{pills_html}</div>'

            # ── Amenities (bullet list) ───────────────────────────────────
            am_html = ""
            for am in amenities:
                am_html += f'<div style="font-family:{SANS_FONT};font-size:12px;color:{BODY_TXT};margin-bottom:3px;">• {am}</div>'

            # ── Schools (compact) ─────────────────────────────────────────
            sch_html = ""
            for sch in schools:
                nm = sch.get("name", "")
                tp = sch.get("type", "")
                rt = sch.get("rating", "")
                if nm:
                    sch_html += (
                        f'<div style="font-family:{SANS_FONT};font-size:12px;color:{BODY_TXT};margin-bottom:3px;">'
                        f'{nm}'
                        + (f' <span style="color:#8a6f50;">({tp})</span>' if tp else '')
                        + (f' <span style="font-weight:700;color:#5c8a50;">{rt}</span>' if rt else '')
                        + '</div>'
                    )

            # ── View Community CTA ────────────────────────────────────────
            cta_html = (
                f'<div style="margin-top:16px;">'
                f'<a href="{c_url}" target="_blank" rel="noopener noreferrer" '
                f'style="display:inline-block;background-color:{GOLD_LABEL};color:#ffffff;'
                f'padding:10px 20px;border-radius:4px;font-family:{SANS_FONT};font-size:12px;'
                f'font-weight:700;text-transform:uppercase;letter-spacing:1px;text-decoration:none;">'
                f'View Community &rarr;</a></div>'
            )

            # ── Text content column (assembled) ──────────────────────────
            text_content = (
                address_label
                + blurb_html
                + tags_html
                + pills_html
                + (f'<div style="margin-bottom:10px;">{am_html}</div>' if am_html else "")
                + (f'<div style="margin-bottom:10px;">{sch_html}</div>' if sch_html else "")
                + price_html
                + cta_html
            )

            # ── Layout: alternate image L/R per flyer design ──────────────
            image_cell_style = "padding:0;" if not is_primary else "padding:20px 0 20px 20px;"
            if not is_primary and idx % 2 != 0:
                image_cell_style = "padding:0;" if not is_primary else "padding:20px 20px 20px 0;"
                
            image_cell = (
                f'<td width="48%" style="vertical-align:top;{image_cell_style}">'
                f'<a href="#" style="text-decoration:none;display:block;">'
                f'<img src="{hero_image}" alt="{c_name}" '
                f'style="width:100%;height:220px;object-fit:cover;display:block;" />'
                f'</a>'
                f'</td>'
            )
            
            text_pad_l = "20px 16px 20px 0" if not is_primary else "20px 20px 20px 0"
            text_pad_r = "20px 0 20px 16px" if not is_primary else "20px 0 20px 20px"
            
            text_cell_left  = f'<td width="48%" style="vertical-align:top;padding:{text_pad_l};">{text_content}</td>'
            text_cell_right = f'<td width="48%" style="vertical-align:top;padding:{text_pad_r};">{text_content}</td>'
            spacer = f'<td width="4%" style="padding:0;"></td>'

            if idx % 2 == 0:   # image LEFT, text RIGHT
                row_inner = image_cell + spacer + text_cell_left
            else:              # text LEFT, image RIGHT
                row_inner = text_cell_right + spacer + image_cell

            # Primary card looks like a distinct white flyer block, secondary are inline with background
            card_wrap_style = (
                f"background:#ffffff; border:1px solid #d4c9bc; border-top:4px solid {GOLD_LABEL}; box-shadow:0 2px 10px rgba(44,34,24,0.06);"
                if is_primary else "background:#faf8f5; border:1px solid #d4c9bc;"
            )
            divider = "" if is_primary else '<div style="height:1px;background:#d4c9bc;margin-top:12px;"></div>'

            card = f"""
                    <tr>
                        <td style="padding:0 40px 28px 40px;">
                            <table width="100%" cellpadding="0" cellspacing="0" border="0"
                                style="{card_wrap_style}">
                                <tr>{row_inner}</tr>
                            </table>
                            {divider}
                        </td>
                    </tr>
"""
            cards_html += card

        return cards_html
    except Exception as e:
        print(f"Error generating inventory cards HTML: {e}")
        import traceback; traceback.print_exc()
        return ""




def _call_gemini(prompt, api_key, model="gemini-2.5-flash"):
    """Call Gemini and return plain text, or None with a print of the failure reason."""
    import time
    time.sleep(2)  # Rate-limit protection for free tier
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    try:
        resp = requests.post(url, json=payload, timeout=45)
        print(f"DEBUG GEMINI: status={resp.status_code}")
        if resp.status_code == 200:
            result = resp.json()
            text = result["candidates"][0]["content"]["parts"][0]["text"]
            print(f"DEBUG GEMINI: OK Got {len(text)} chars")
            return text
        else:
            # Print the full error so we can see exactly what's going wrong
            print(f"DEBUG GEMINI: FAIL Non-200 response: {resp.text[:500]}")
            return None
    except Exception as e:
        print(f"DEBUG GEMINI: FAIL Exception: {e}")
        return None



def _build_market_builders_html(market_builders):
    """Render a compact 'Explore More Builders in Your State' section for the email."""
    if not market_builders or not isinstance(market_builders, list):
        return ""
    valid = [b for b in market_builders if isinstance(b, dict) and b.get("builder_name")]
    if not valid:
        return ""

    SANS  = "'Inter',Helvetica,Arial,sans-serif"
    SERIF = "'Cormorant Garamond',Georgia,'Times New Roman',serif"

    cards_html = ""
    for i, b in enumerate(valid[:4]):
        name      = str(b.get("builder_name", "")).strip().title()
        state     = str(b.get("state", "")).strip()
        website   = str(b.get("website", "")).strip()
        comms     = b.get("communities", [])
        comm_names = ", ".join(
            str(c.get("community_name", "")).strip().title()
            for c in comms[:2] if c.get("community_name")
        )
        comm_count = len(comms)

        website_link = ""
        if website and website.startswith("http"):
            website_link = (
                f'<a href="{website}" target="_blank" rel="noopener noreferrer" '
                f'style="font-family:{SANS};font-size:11px;color:#8a6f50;font-weight:700;text-decoration:none;">'
                f'Visit Website &rarr;</a>'
            )

        padR = "8px 4px 8px 0" if i % 2 == 0 else "8px 0 8px 4px"
        cards_html += (
            f'<td width="48%" style="vertical-align:top;padding:{padR};">'
            f'<div style="background:#faf8f5;border:1px solid #d4c9bc;border-left:3px solid #9a8c7e;'
            f'padding:14px 16px;border-radius:0 4px 4px 0;">'
            f'<p style="margin:0 0 3px 0;font-family:{SANS};font-size:13px;font-weight:700;color:#2c2218;">{name}</p>'
            f'<p style="margin:0 0 8px 0;font-family:{SANS};font-size:11px;color:#9a8c7e;">'
            f'{state}{(" &bull; " + str(comm_count) + (" community" if comm_count == 1 else " communities")) if comm_count else ""}'
            f'</p>'
            + (f'<p style="margin:0 0 10px 0;font-family:{SANS};font-size:12px;color:#4a3f35;font-style:italic;">{comm_names}</p>' if comm_names else "")
            + website_link
            + f'</div></td>'
        )
        # Close row and start new one every 2 cards
        if i % 2 == 1:
            cards_html += f'</tr><tr>'

    return (
        f'<tr><td style="padding:0 40px 28px 40px;">'
        f'<div style="border-top:1px solid #d4c9bc;padding-top:20px;">'
        f'<p style="margin:0 0 4px 0;font-family:{SANS};font-size:10px;font-weight:700;'
        f'letter-spacing:2.5px;text-transform:uppercase;color:#9a8c7e;">Also in This Market</p>'
        f'<p style="margin:0 0 16px 0;font-family:{SERIF};font-size:20px;font-weight:300;'
        f'font-style:italic;color:#5c4a35;">More Builders to Explore</p>'
        f'<table width="100%" cellpadding="0" cellspacing="0" border="0"><tr>'
        f'{cards_html}'
        f'</tr></table></div></td></tr>'
    )


def _build_html_email(lead_name, plain_text, communities_list, builder_name, tcp_profile="", market_builders=None):

    """Wrap plain-text email body in the HTML template with community cards."""
    try:
        from services.email_template import HTML_EMAIL_TEMPLATE
        def format_paragraph(p):
            p_stripped = p.strip()
            if not p_stripped:
                return ""
            
            lines = p_stripped.split("\n")
            is_bullet_list = False
            bullet_lines = []
            
            for line in lines:
                line_str = line.strip()
                if not line_str:
                    continue
                if line_str.startswith("•") or line_str.startswith("-") or line_str.startswith("*"):
                    is_bullet_list = True
                    bullet_lines.append(line_str.lstrip("•-*").strip())
                    
            if is_bullet_list and bullet_lines:
                list_html = ""
                for item in bullet_lines:
                    list_html += (
                        f"<div style='margin:0 0 4px 24px; text-align:left; color:#2c2218; "
                        f"font-family:Inter,Helvetica,Arial,sans-serif; font-size:15px; line-height:1.4;'>"
                        f"<span style='color:#b8924a; margin-right:8px; font-weight:bold; font-size:13px;'>✦</span>{item}</div>"
                    )
                return f"<div style='margin:4px 0 10px 0;'>{list_html}</div>"
            else:
                html_p = p_stripped.replace('\n', '<br>')
                return (
                    f"<p style='margin:0 0 14px 0; text-align:left; color:#2c2218; "
                    f"font-family:Inter,Helvetica,Arial,sans-serif; font-size:15px; line-height:1.5;'>{html_p}</p>"
                )

        html_body = "".join(format_paragraph(p) for p in plain_text.split("\n\n") if p.strip())
        first = communities_list[0] if communities_list else {}
        community_name = first.get("community_name", builder_name + " Homes")
        house_price    = first.get("price", "")
        cards_html     = generate_html_inventory_cards(communities_list)
        market_html    = _build_market_builders_html(market_builders)

        # Generate a fresh, randomized headline every time
        headers = _generate_email_headers(tcp_profile or "", lead_name, community_name)
        email_headline = headers.get("headline", "A Community Built for Your Life")
        hero_img = random.choice(_IMAGE_POOL)

        # Find & replace the hardcoded hero image URL in the template
        template_to_use = HTML_EMAIL_TEMPLATE
        import re as _re
        template_to_use = _re.sub(
            r'https://images\.unsplash\.com/[^"]+',
            hero_img,
            template_to_use,
            count=1
        )

        html = (template_to_use
            .replace("{customer_name}",      str(lead_name))
            .replace("{community_name}",     str(community_name))
            .replace("{house_price}",        str(house_price))
            .replace("{gemini_body_text}",   html_body)
            .replace("{inventory_cards_html}", cards_html)
            .replace("{market_builders_html}", market_html)
            .replace("{email_headline}",     str(email_headline)))
        return html
    except Exception as e:
        print(f"DEBUG HTML BUILDER: FAIL {e}")
        import traceback; traceback.print_exc()
        return None

def _get_persona_dna(tcp_profile):
    """
    Translate a TCP profile label into rich, human lifestyle persona data
    used to craft a deeply personalized email — WITHOUT exposing the label.

    Returns a dict with:
      - life_stage_description: how to describe this person naturally in prose
      - emotional_hook: the core emotional desire driving their search
      - framing: what to emphasize in the email (never mention $$ segment)
      - opening_hook: first-sentence hook that mirrors their life stage
      - urgency_line: a FOMO line tuned to their mindset
      - cta_phrase: call-to-action phrasing suited to this persona
      - tone_dna: detailed voice/tone instructions
    """
    import random
    tcp_lower = str(tcp_profile).lower()

    # ─── Segment: High Income / Luxury / Affluent ────────────────────────────
    if any(k in tcp_lower for k in ["high income", "luxury", "wealth", "affluent", "premium"]):
        return {
            "life_stage_description": "someone who has worked hard to get to this point and now deserves a home that matches everything they've built",
            "emotional_hook": "legacy, reward, and the feeling of arriving—living in a home that reflects true achievement",
            "framing": "Position this as a well-earned reward and smart long-term investment. Use language of exclusivity, curated selection, and lasting value. Never use words like affordable, budget, or deal.",
            "opening_hook": random.choice([
                "I rarely bring something to your attention unless it's truly exceptional — and this one stopped me the moment I saw it.",
                "There are moments when a property comes along that actually matches everything you've built, and I think I've found yours.",
                "I've been keeping an eye out for something at this level, and this community immediately made me think of you.",
                "When you've worked this hard, your home should finally say so. I think I've found the right place.",
                "I set this one aside specifically for you. It's the kind of find that doesn't come up often.",
            ]),
            "urgency_line": random.choice([
                "Opportunities at this level move quietly. A handful of homesites remain in this phase, and there's already serious interest from the right buyers.",
                "Properties like this one don't wait. I've seen communities at this caliber close out fast once the right buyers take notice — and that's already happening.",
                "The window to get in at this phase is shorter than it looks. I'd hate for you to hear about it a week too late.",
                "I'm seeing real momentum here from qualified buyers. Worth acting before the best options are gone.",
            ]),
            "cta_phrase": random.choice([
                "I'd be delighted to arrange a private, no-pressure walkthrough whenever suits you — just reply and I'll handle everything.",
                "If you'd like to take a closer look, I'll set up a personal showing around your schedule. Just reach out.",
                "Reply whenever it suits you and I'll put together an exclusive tour with all the details. No rush, no pressure.",
                "I'd love to walk you through it personally. Say the word and I'll arrange everything on my end.",
            ]),
            "tone_dna": "Warm but polished. Confident without being pushy. Think a trusted advisor who has done the research for you. Avoid corporate-speak. Write as someone who genuinely had this buyer in mind — phrases like I had you in mind when I saw this, This one stood out immediately, the kind of community that rarely surfaces."
        }

    # ─── Segment: Young Family / Growing Family / Upwardly Mobile ───────────
    elif any(k in tcp_lower for k in ["family", "young", "upwardly mobile", "growing", "first home", "starter"]):
        return {
            "life_stage_description": "someone in an exciting chapter, building a family, planting roots, and making one of life's most meaningful decisions",
            "emotional_hook": "stability, belonging, and giving your family the best possible start in a neighborhood where kids can thrive and futures are built",
            "framing": "Speak to milestones, room to grow, and the feeling of finally being settled. Emphasize schools, community feel, and the pride of homeownership. Be warm and encouraging.",
            "opening_hook": random.choice([
                "I came across a community this morning and immediately thought of your family — I think this could be the one.",
                "I've been looking for the right fit for your family's next chapter, and this neighborhood genuinely stopped me.",
                "When I saw this one, I could picture your family here. I wanted to make sure you heard about it first.",
                "Finding the right neighborhood for your family is everything, and I think I just found it.",
                "I don't reach out unless it's genuinely worth your time — this community made me pick up the phone.",
            ]),
            "urgency_line": random.choice([
                "Families are moving quickly on homes here, and the best homesites in this phase go first. Worth a look before they're gone.",
                "I'm seeing a lot of activity from growing families in this area right now. The window is tighter than it looks.",
                "With school enrollment seasons coming up, families have been locking in early. I'd hate for you to miss this one.",
                "This community is popular with buyers just like you, and inventory in this phase is genuinely limited.",
            ]),
            "cta_phrase": random.choice([
                "I'd love to bring you and your family through in person — it's the kind of place that speaks for itself.",
                "Just reply and I'll set up a walkthrough that works for everyone's schedule. Bring the family.",
                "Reach out whenever you're ready and I'll arrange a visit. I promise it's worth seeing in person.",
                "Drop me a reply and I'll put everything together — a tour, the floor plans, and answers to any questions.",
            ]),
            "tone_dna": "Warm, encouraging, and genuine. Like a knowledgeable friend who works in real estate. Write as someone who cares about this family's future, not just a transaction. Use phrases like I thought of you immediately, the kind of street where kids grow up knowing every neighbor, the kind of decision you'll look back on and feel proud of."
        }

    # ─── Segment: Retiree / Empty Nester / 55+ ──────────────────────────────
    elif any(k in tcp_lower for k in ["retiree", "retire", "mature", "empty nester", "55+", "senior", "downsizing"]):
        return {
            "life_stage_description": "someone stepping into a well-deserved new chapter, one that's entirely on their terms",
            "emotional_hook": "freedom, ease, and enjoying life without the burden of maintaining more than you need—a home that works for you, not the other way around",
            "framing": "Emphasize low maintenance, community lifestyle, nearby conveniences, and the joy of a fresh start. Speak to the liberation of this next phase. Never say senior living or retirement home.",
            "opening_hook": random.choice([
                "After everything you've built, I wanted to share a community I genuinely believe matches what this chapter deserves.",
                "I came across something this week that made me think of you immediately — and I think you'll understand why.",
                "I know you're looking for a home that works for you, not the other way around. I think I've found exactly that.",
                "I've been keeping an eye out for something that fits the kind of lifestyle you've earned, and this one is it.",
                "If you're ready for a home with zero maintenance headaches and a real sense of community, you need to see this one.",
            ]),
            "urgency_line": random.choice([
                "Homes in communities like this move quietly but quickly. I'd hate for you to hear about it a week too late.",
                "I've seen communities like this one fill up before word even fully spreads. Worth a look sooner rather than later.",
                "The best floor plans here tend to go first. There's genuine interest, and I'd love to get you in before your options narrow.",
                "This phase won't stay open indefinitely. When they're gone, they're gone — I'd love to get you in before that happens.",
            ]),
            "cta_phrase": random.choice([
                "I'd be delighted to take you through it personally. No pressure — just a chance to see what this next chapter could look like.",
                "Just reply whenever you're ready and I'll set up a visit on your schedule. Take your time — I'm here.",
                "Reach out and I'll arrange a private tour at your own pace. It's the kind of place best experienced in person.",
                "I'd love to walk you through it. Just send me a reply and we'll find a time that works perfectly for you.",
            ]),
            "tone_dna": "Gracious, respectful, and quietly optimistic. Write to someone you genuinely admire. Celebrate this season of life without being patronizing. Use phrases like your mornings are yours again, designed around your lifestyle, the kind of home that takes care of itself so you don't have to."
        }

    # ─── Segment: Mid-Career / Established Professional ─────────────────────
    elif any(k in tcp_lower for k in ["mid career", "professional", "established", "move-up", "move up", "second home"]):
        return {
            "life_stage_description": "someone who's worked their way up and is ready for a home that finally reflects where they are, not where they started",
            "emotional_hook": "the satisfaction of a meaningful upgrade — more space, a better location, a home that feels like it was made for them",
            "framing": "Focus on the move-up moment. This is a well-earned step forward. Emphasize quality, location advantages, commute improvements, and long-term value.",
            "opening_hook": random.choice([
                "I saved this one specifically for you — it's the kind of community that makes the upgrade feel obvious once you see it.",
                "This one crossed my desk this morning and I immediately thought it was worth sharing. It's the kind of step up that actually feels like one.",
                "When you're ready to make a move, you want it to genuinely mean something. I think this one delivers that.",
                "I've been looking for an upgrade that actually lives up to the word — and this neighborhood completely delivers.",
                "Something came up today that I think fits exactly where you are right now. I wanted to get it in front of you first.",
            ]),
            "urgency_line": random.choice([
                "Interest in this community has picked up significantly this month. I'd love to get you in before we move into the next price tier.",
                "Buyers in this market have been moving decisively lately — good communities at this level don't sit long.",
                "I've seen real activity here in the last few weeks. The best floor plans are already being reserved.",
                "With the market moving the way it is, the window to get in at current pricing is narrowing. Worth a look soon.",
            ]),
            "cta_phrase": random.choice([
                "I'd love to schedule a time to walk through it together. In person, it completely speaks for itself.",
                "Just reply and I'll pull together everything — floor plans, pricing, and a walkthrough on your schedule.",
                "Reach out whenever works and I'll set it up. It's the kind of upgrade that's best understood once you're standing in it.",
                "Drop me a reply and I'll take care of everything. I think you'll understand why I flagged this the moment you walk in.",
            ]),
            "tone_dna": "Confident and direct, with genuine warmth. Speak as a peer who's excited about this find. Use phrases like this one checks every box, it's exactly the kind of step forward you've been building toward, the location alone makes it worth a look."
        }

    # ─── Segment: Single / First-Time Buyer ──────────────────────────────────
    elif any(k in tcp_lower for k in ["single", "first time", "first-time", "bachelor", "bachelorette"]):
        return {
            "life_stage_description": "someone making a bold, exciting move, investing in themselves and building something entirely their own",
            "emotional_hook": "independence, smart investing, and the pride of owning something that's genuinely yours — a home that fits your lifestyle perfectly",
            "framing": "Celebrate the independence and smart thinking behind this decision. Emphasize modern design, location, commute convenience, and long-term equity. Be energetic and optimistic.",
            "opening_hook": random.choice([
                "I came across something that I think is genuinely perfect for where you are right now — and I wanted you to hear about it first.",
                "Buying your first place is a big move, and I found a spot that makes it a really smart one.",
                "I've been keeping an eye out for something that fits your lifestyle and your goals — this one is it.",
                "If you're ready to stop renting and own something you're actually proud of, you have to see this community.",
                "I don't send these out unless I genuinely think it's worth your attention. This one is.",
            ]),
            "urgency_line": random.choice([
                "Buyers in a similar position have been moving fast here. I wouldn't sit on this one too long.",
                "First-time buyers are locking in units in this community quickly — inventory at this price point moves fast.",
                "I've seen buyers miss out on communities just like this by waiting a week too long. Don't let that happen here.",
                "This community is drawing a lot of interest from buyers just like you. The window to get in on your terms is now.",
            ]),
            "cta_phrase": random.choice([
                "Drop me a reply whenever works. I can arrange a walkthrough around your schedule, no pressure.",
                "Just reply and I'll put together everything you need — pricing, floor plans, and a tour on your timeline.",
                "Reach out and I'll set it all up. I promise it's worth 30 minutes of your time.",
                "I'm here whenever you're ready. Just say the word and I'll get you in for a look.",
            ]),
            "tone_dna": "Upbeat, modern, and genuinely relatable. Like a knowledgeable friend giving their honest take. Use phrases like your future self will thank you, this one just makes sense, it ticks every box and then some, you'll wonder why you waited."
        }

    # ─── Segment: Default / Balanced Buyer ───────────────────────────────────
    else:
        return {
            "life_stage_description": "someone who knows what they want and is looking for a home that truly fits their life",
            "emotional_hook": "finding a place that feels right — a smart decision they'll be proud of for years to come",
            "framing": "Focus on smart value, quality construction, great location, and long-term stability. Be warm and knowledgeable.",
            "opening_hook": random.choice([
                "I've been going through new listings and one community stood out enough that I wanted to reach out directly.",
                "I don't usually send these unless something genuinely stands out — this one did.",
                "I was looking at inventory in your area today and one community stopped me cold. I immediately thought of you.",
                "Finding the right home is all about timing, and I think this one came up at exactly the right moment for you.",
                "Something just came across my desk that I think is worth your time. I wanted to make sure you heard about it first.",
            ]),
            "urgency_line": random.choice([
                "Inventory like this moves faster than most people expect. I'd love to get you in sooner rather than later.",
                "Good communities at this price point don't stay available long — worth taking a closer look while the best options are still open.",
                "There's been a lot of interest in this area lately, and availability can shift quickly. Now's a good time to look.",
                "I've seen communities like this one sell through phases quickly. I'd hate for you to miss the window.",
            ]),
            "cta_phrase": random.choice([
                "Just reply to this email and I'll take care of everything from here.",
                "Shoot me a reply and I'll send over the full details — floor plans, pricing, and current availability.",
                "I'm here whenever you're ready. Just reach out and we'll set up a time that works.",
                "If it sounds worth exploring, I'd love to walk you through it. Just let me know when works.",
            ]),
            "tone_dna": "Warm, genuine, and professional. Like a trusted advisor who has done the legwork for you. Use phrases like this one really stood out, I had you in mind when I saw this, it's the kind of place that just feels right the moment you walk in."
        }



def _generate_email_headers(tcp_profile, lead_name, community_name=""):
    """
    Generate catchy, RANDOMIZED email header hooks for a given TCP persona.
    Picks randomly from 4 variants per segment so each email looks unique.

    Returns dict with keys: headline, subject, identity, sensory, punchy.
    """
    tcp_lower = str(tcp_profile).lower()
    first_name = lead_name.split()[0] if lead_name else "there"

    # High Income / Luxury / Affluent
    if any(k in tcp_lower for k in ["high income", "luxury", "wealth", "affluent", "premium"]):
        identity_variants = [
            "A Setting Worthy of Your Ambition",
            "Where Success Finally Comes Home",
            "The Address You've Always Deserved",
            "Crafted for Those Who Never Settle",
        ]
        sensory_variants = [
            "Where Quiet Luxury Finally Feels Like Home",
            "Mornings Lighter. Evenings Richer. Life Better.",
            "Step Into a Space That Breathes With You",
            "The Feeling the Moment You Walk Through the Door",
        ]
        subject_variants = [
            f"{first_name}, a home that matches everything you've built",
            f"{first_name}, this one was made for where you are now",
            f"A private collection — curated for you, {first_name}",
            f"{first_name}, I set this one aside specifically for you",
        ]

    # Young Family / Growing Family / Upwardly Mobile
    elif any(k in tcp_lower for k in ["family", "young", "upwardly mobile", "growing", "first home", "starter"]):
        identity_variants = [
            "The Foundation Your Family Deserves",
            "Where Your Family's Next Chapter Begins",
            "Roots, Room to Grow, and Everything In Between",
            "Built for the Life You're Building Together",
        ]
        sensory_variants = [
            "Imagine Your Kids Growing Up Right Here",
            "Backyard Summers. School Walks. The Good Stuff.",
            "The Kind of Street Where Neighbors Become Friends",
            "Space to Dream. Room to Grow. All in One Place.",
        ]
        subject_variants = [
            f"{first_name}, I found the community your family has been waiting for",
            f"Something genuinely special just came up, {first_name}",
            f"{first_name}, picture your family here — I think you'll love it",
            f"This one stopped me, {first_name}. I immediately thought of you.",
        ]

    # Retiree / Empty Nester / 55+
    elif any(k in tcp_lower for k in ["retiree", "retire", "mature", "empty nester", "55+", "senior", "downsizing"]):
        identity_variants = [
            "You've Earned Every Square Foot",
            "Your Best Chapter Is Just Getting Started",
            "Less to Maintain. More to Enjoy. Finally.",
            "A Home That Works for You — Not the Other Way Around",
        ]
        sensory_variants = [
            "Morning Coffee. No Alarm. Pure Bliss.",
            "Designed Around Your Mornings, Evenings, and Everything In Between",
            "The Freedom You've Earned, in a Place You'll Love",
            "Quiet. Beautiful. Entirely Yours.",
        ]
        subject_variants = [
            f"{first_name}, a community designed around who you are now",
            f"Something I think you'll genuinely love, {first_name}",
            f"{first_name}, your next chapter has a stunning address",
            f"I saved this one for you, {first_name}",
        ]

    # Mid-Career / Move-Up Professional
    elif any(k in tcp_lower for k in ["mid career", "professional", "established", "move-up", "move up", "second home"]):
        identity_variants = [
            "A Home That Matches Where You're Headed",
            "The Upgrade You've Been Quietly Planning",
            "Ready for a Home That Finally Keeps Up With You?",
            "Every Detail Elevated. Every Morning Better.",
        ]
        sensory_variants = [
            "Step Inside the Life You've Been Building Toward",
            "The Commute Gets Shorter. The Life Gets Richer.",
            "Modern. Spacious. Exactly Where You Should Be.",
            "Walk In and Feel the Difference Immediately",
        ]
        subject_variants = [
            f"{first_name}, I saved this one specifically for you",
            f"An upgrade worth your attention, {first_name}",
            f"{first_name}, this one checks every box — and then some",
            f"The move you've been waiting for just opened up, {first_name}",
        ]

    # Single / First-Time Buyer
    elif any(k in tcp_lower for k in ["single", "first time", "first-time", "bachelor", "bachelorette"]):
        identity_variants = [
            "Your First Home. Your Best Investment.",
            "Own It. Own Everything That Comes With It.",
            "A Bold Move. A Smart One.",
            "The One That Started It All — On Your Terms",
        ]
        sensory_variants = [
            "A Place That's Entirely, Beautifully Yours",
            "Your Key. Your Rules. Your Home.",
            "Modern. Smart. Built Around You.",
            "Designed for the Life You're Already Living",
        ]
        subject_variants = [
            f"{first_name}, something genuinely perfect just came up",
            f"Your future self will thank you for this one, {first_name}",
            f"{first_name}, this is the one I'd pick if I were you",
            f"I found something worth your attention, {first_name}",
        ]

    # Default / Balanced Buyer
    else:
        identity_variants = [
            "A Setting Built Around Your Life",
            "The Community You Didn't Know You Were Looking For",
            "Smart Location. Beautiful Home. Right Now.",
            "Where Quality and Comfort Finally Meet",
        ]
        sensory_variants = [
            "Find Your Sanctuary in the Sun",
            "The Feeling of Home Before You Even Unpack",
            "The Kind of Place You Tell Everyone About",
            "Step In. Breathe. You're Already Home.",
        ]
        subject_variants = [
            f"{first_name}, a community I think you'll love",
            f"Something caught my eye — thought of you immediately, {first_name}",
            f"{first_name}, this one is worth a look",
            f"I set this one aside for you, {first_name}",
        ]

    # Random picks so every email looks different
    chosen_identity = random.choice(identity_variants)
    chosen_sensory  = random.choice(sensory_variants)
    chosen_subject  = random.choice(subject_variants)
    chosen_headline = random.choice([chosen_identity, chosen_sensory])

    return {
        "identity": chosen_identity,
        "sensory":  chosen_sensory,
        "punchy":   chosen_identity,
        "subject":  chosen_subject,
        "headline": chosen_headline,
    }


def generate_email(lead_name, matched_communities, tcp_profile, pred_community, builder, api_key, api_url, national_community=None, market_builders=None):

    """Generate a highly personalized email using Gemini, with graceful fallbacks.

    Optional `national_community` dict (from national_discovery engine):
    {
        'builder_name': str,
        'why_this_community': str,
        'communities': [{'community_name', 'city', 'state', 'community_url'}, ...]
    }
    When provided, a brief mention of this external builder is woven into the email.
    """

    # ── 0. Clean lead name ───────────────────────────────────────────────────
    if str(lead_name).lower() in ("nan", "none", ""):
        lead_name = ""

    # ── 1. Parse matched communities ─────────────────────────────────────────
    predicted_community = pred_community
    communities_list    = []
    builder_name        = builder

    if matched_communities and matched_communities != "NO_MATCH_FOUND":
        try:
            if isinstance(matched_communities, str):
                import math
                # Safely parse the stringified dictionary generated by bulk processing.
                # Inject 'nan' to prevent NameError when evaluating pandas-generated NaN strings.
                data = eval(matched_communities, {"nan": float('nan')})
                if isinstance(data, dict):
                    predicted_community = data.get("predicted_community", pred_community)
                    builder_name        = data.get("predicted_builder", builder)
                    communities_list    = data.get("available_communities", [])
                else:
                    communities_list = data
            else:
                communities_list = matched_communities
        except Exception as e:
            print(f"DEBUG EMAIL: Parse error: {e}")

    # ── 2. Resolve persona DNA (NO TCP label used in output) ─────────────────
    persona = _get_persona_dna(tcp_profile)

    # ── 3. No inventory → warm persona-tuned fallback ────────────────────────
    if not communities_list:
        # Use TCP-persona-specific opening and CTA so fallback emails feel personal too
        _fb_opening = persona['opening_hook'].replace(
            "I came across a community", f"I came across some strong options from {builder_name}"
        ).replace(
            "this community", f"{builder_name}"
        ).replace(
            "this one", f"{builder_name}"
        )
        _fb_cta = persona['cta_phrase']
        fallback_prompt = f"""You are a highly experienced real estate sales consultant writing a short, personal outreach email to {lead_name}.

Context about this buyer (use this to shape your tone — NEVER state these labels in the email):
- Life stage: {persona['life_stage_description']}
- What they care about most: {persona['emotional_hook']}
- Writing tone: {persona['tone_dna']}

You are recommending {builder_name} as a strong option but have no specific community details right now.

Write the email exactly like an experienced salesperson would — warm, direct, and conversational. NOT a formal corporate email.

Format:
Subject: [catchy, personal subject line]

Dear {lead_name},

Open with this line, then continue naturally:
"{_fb_opening}"

Write 2 short paragraphs (3-4 sentences each). Mention {builder_name}. Make the buyer feel like you understand them and have done the legwork for them.

Close with:
"{_fb_cta}"

Warmly,
Your Real Estate Team at New Home Star

Strict rules:
- No bullet points. No dashes as decorators. No square brackets.
- Do NOT use: nestled, vibrant, tapestry, embark, delve, bustling, lush, beacon, next chapter, journey.
- No mention of AI, algorithms, or buyer profiles.
- Keep total email body under 120 words.
- Short paragraphs. Natural, conversational tone.

Write the email now:"""
        if api_key:
            txt = _call_gemini(fallback_prompt, api_key)
            if txt:
                return txt, "AI Generated (Fallback)", None
        return "HOLD: No Inventory Available", "No match found", None

    primary = communities_list[0]
    community_name      = primary.get("community_name", builder_name + " Community")
    
    _raw_url = primary.get("url")
    if not _raw_url or str(_raw_url).strip().lower() in ("nan", "none", ""):
        import urllib.parse
        _sq = f"{community_name} {primary.get('state', '')} {builder_name} matching homes"
        community_url = "https://www.google.com/search?q=" + urllib.parse.quote(_sq)
    else:
        community_url = str(_raw_url)
        
    community_address   = primary.get("address", primary.get("state", "your preferred area"))
    community_price     = primary.get("price", "")
    amenities_list      = primary.get("amenities", [])
    amenities_str       = ", ".join(amenities_list)[:200]
    schools_list        = primary.get("schools", [])
    schools_str         = ", ".join(s.get("name","") for s in schools_list)[:200]
    walk_score          = _clean(primary.get("walk_score", ""))
    commute_time        = _clean(primary.get("commute_time", ""))
    local_hotspot       = _clean(primary.get("local_hotspot", ""))
    lifestyle_tags      = ", ".join(primary.get("lifestyle_tags", []))
    builder_desc        = primary.get("builder_description", "")
    community_character = primary.get("community_character", "")

    # Build "also consider" mention for ALL remaining communities (up to 2 more)
    also_lines = []
    for i, c in enumerate(communities_list[1:3], 2):
        nm      = c.get("community_name", "")
        st      = c.get("state", "")
        pr      = c.get("price", "")
        bldr    = c.get("builder", "")
        nm_desc = c.get("builder_description", "") or c.get("community_character", "")
        pr_str  = f" starting from {pr}" if pr and "contact" not in pr.lower() else ""
        desc_str = f" — {nm_desc[:120]}" if nm_desc else ""
        builder_str = f" by {bldr}" if bldr and bldr != builder_name else ""
        if nm:
            also_lines.append(f"{nm}{builder_str} in {st}{pr_str}{desc_str}")

    # ── 5. Build enrichment context for the prompt ────────────────────────────
    community_detail_parts = []
    if builder_desc:
        community_detail_parts.append(f"Builder's own words about this community: \"{builder_desc}\"")
    if community_character:
        community_detail_parts.append(f"Area character: {community_character}")
    if amenities_str:
        community_detail_parts.append(f"Nearby amenities: {amenities_str}")
    if schools_str:
        community_detail_parts.append(f"Schools: {schools_str}")
    if commute_time:
        community_detail_parts.append(f"Commute: {commute_time}")
    if walk_score:
        community_detail_parts.append(f"Walkability: {walk_score}")
    if local_hotspot:
        community_detail_parts.append(f"Nearby hotspot: {local_hotspot}")
    if community_price and "contact" not in community_price.lower():
        community_detail_parts.append(f"Homes starting from: {community_price}")
    if lifestyle_tags:
        community_detail_parts.append(f"Lifestyle vibe: {lifestyle_tags}")

    community_detail_block = "\n".join(f"  {p}" for p in community_detail_parts)

    also_block = ""
    if also_lines:
        also_block = (
            "\n\nOTHER COMMUNITIES TO BRIEFLY MENTION (weave naturally into a closing sentence, "
            "not as a list):\n" + "\n".join(f"  {a}" for a in also_lines)
        )

    # ── 6. Write the email prompt ─────────────────────────────────────────────
    # Use TCP-persona-specific openers/urgency/CTA so every run differs per profile
    _chosen_open    = persona['opening_hook']
    _chosen_urgency = persona['urgency_line']
    _chosen_cta     = persona['cta_phrase']


    # Build the also-mention sentence cleanly
    _also_sentence = ""
    if also_lines:
        _also_names = [a.split(" in ")[0].split(" by ")[0].strip() for a in also_lines]
        if len(_also_names) == 1:
            _also_sentence = f"I've also pulled up {_also_names[0]} as a strong alternative worth keeping on your radar."
        else:
            _also_sentence = f"I've also flagged {_also_names[0]} and {_also_names[1]} as solid alternatives in the same area."

    # ── Build national discovery paragraph instruction ────────────────────────
    _national_para_instruction = ""
    _national_link_html = ""
    if national_community and isinstance(national_community, dict):
        _nc_builder  = str(national_community.get("builder_name", "")).strip()
        _nc_why      = str(national_community.get("why_this_community", "")).strip()
        _nc_comms    = national_community.get("communities", [])
        _nc_comm     = _nc_comms[0] if _nc_comms else {}
        _nc_cname    = str(_nc_comm.get("community_name", "")).strip()
        _nc_city     = str(_nc_comm.get("city", "")).strip()
        _nc_url      = str(_nc_comm.get("community_url", "")).strip()

        if _nc_builder and _nc_cname:
            _nc_location = f"in {_nc_city}" if _nc_city else ""
            _national_para_instruction = (
                f"\nOptional Paragraph (National Market Option — include naturally if word count allows):\n"
                f"I also wanted to flag {_nc_builder} as an option worth knowing about. "
                f"They have an active community called {_nc_cname} {_nc_location} that may be worth a look alongside what we've already discussed. "
                f"Write 1-2 sentences mentioning this naturally, without making it sound like a separate section or list item. "
                f"Context on why it fits this buyer: {_nc_why[:200] if _nc_why else 'A strong market alternative.'}\n"
            )
            if _nc_url and _nc_url.startswith("http"):
                _national_link_html = (
                    f'<br><a href="{_nc_url}" target="_blank" rel="noopener noreferrer" '
                    f'style="font-size:13px;color:#64748b;">Also explore: {_nc_cname} by {_nc_builder} &rarr;</a>'
                )

    prompt = f"""You are a highly experienced real estate sales consultant writing a personal, conversational email to {lead_name}.

Your tone must sound exactly like a real person who has been selling homes for 15 years — warm, confident, specific, and naturally persuasive. NOT a corporate marketing email. NOT an AI-generated template.

Buyer context (shape your writing around this — NEVER quote or label this in the email):
- Life stage: {persona['life_stage_description']}
- What matters most to them: {persona['emotional_hook']}
- Writing tone to use: {persona['tone_dna']}

Community you are recommending:
  Name: {community_name}
  Builder: {builder_name}
  Location: {community_address}

Verified community data (only use what is provided — do NOT invent details):
{community_detail_block}

{f"Other communities to naturally mention (one sentence only, no list): {_also_sentence}" if _also_sentence else ""}

---
WRITING INSTRUCTIONS:

Subject line:
  Write one catchy, personal subject line. Make it feel like it came from a real person. Do NOT use: "Exciting", "Your Dream Home", "Don't Miss Out", "Act Now".
  Examples of good subject lines:
    - "[First name], I think you'll want to see this one"
    - "Found something in [area] that checks a lot of boxes"
    - "Quick note — something worth a look just opened up"

EMAIL STRUCTURE — follow this exactly, in this order:

SECTION 1 — PERSONA HOOK (1-2 lines):
Open with a sentence inspired by this hook (paraphrase naturally — do NOT copy word for word):
"{_chosen_open}"
Then add ONE more sentence that feels personal and specific: why you thought of THIS buyer for THIS community. Warm, direct, human. Maximum 2 sentences total.

SECTION 2 — COMMUNITY FACTS (bullet list, 3-5 bullets):
List only facts that are present in the verified data above. Do NOT invent, paraphrase vaguely, or pad. Format each bullet as a short, punchy fact:
• [Amenity or feature] — only if amenities data exists ({amenities_str})
• [School name and any rating] — only if schools data exists ({schools_str})
• [Commute time] — only if commute data exists ({commute_time})
• [Starting price] — only if price data exists and does not say "contact"
• [Walk score or local hotspot] — only if walkability or hotspot data exists ({walk_score}, {local_hotspot})
Skip any bullet whose data is missing. Never write a bullet with a placeholder or invented detail.

SECTION 3 — URGENCY + ALSO MENTION (1-2 lines):
{_also_sentence + " " if _also_sentence else ""}Write 1-2 sentences conveying urgency naturally — use this as your guide but paraphrase in your own voice: "{_chosen_urgency}"
Do not sound pushy. Sound like a trusted advisor giving honest advice.

{_national_para_instruction}
SECTION 4 — CLOSING CTA (1-2 lines):
Write a warm, confident closing call-to-action inspired by this guide (paraphrase naturally): "{_chosen_cta}"
Sound like a real person wrapping up a conversation, not a form letter.

Add this HTML link on its own line after the CTA:
<br><br><a href="{community_url}" target="_blank" rel="noopener noreferrer" style="font-weight:bold;color:#3182ce;">View {community_name} here &rarr;</a>
{_national_link_html}

Sign off (nothing after this):
Warmly,
Your Real Estate Team at New Home Star

---
HARD RULES — violating any of these is a failure:
1. Sections 1, 3, and 4 are prose — no bullet points. Section 2 is ONLY bullet points.
2. No dashes as separators or decoration outside the bullet list.
3. No square bracket placeholders.
4. BANNED WORDS: nestled, tapestry, embark, delve, vibrant, lush, bustling, beacon, curated, elevate, bespoke, seamlessly, your next chapter, picture-perfect, a world of, dream home, don't miss out.
5. No mention of AI, algorithms, TCP, profiles, or any internal label.
6. No phrases like "typical for [state] residential communities" or "as is common in [area]".
7. Do not say "attached below" if nothing is attached.
8. Do not mix up community names — {community_name} is the PRIMARY recommendation. Only briefly mention the national builder if instructed above.
9. Section 1 hook: maximum 2 sentences. Section 3 urgency: maximum 2 sentences. Section 4 CTA: maximum 2 sentences.
10. Total email body (excluding subject line and opt-out): 80 to 130 words.
11. The email must read like it was written by a real person who genuinely looked at this community and thought of this buyer.

Write the email now:"""

    # ── 7. Call Gemini ────────────────────────────────────────────────────────
    if api_key:
        plain_text = _call_gemini(prompt, api_key)
        if plain_text:
            plain_text = _strip_dashes(plain_text)
            html = _build_html_email(lead_name, plain_text, communities_list, builder_name, tcp_profile, market_builders)
            return plain_text, "AI Generated", html

    # ── 8. Local LLM fallback ─────────────────────────────────────────────────
    try:
        resp = requests.post(api_url, json={"model": "llama3", "prompt": prompt, "stream": False}, timeout=60)
        if resp.status_code == 200:
            plain_text = resp.json().get("response", "")
            if plain_text:
                plain_text = _strip_dashes(plain_text)
                html = _build_html_email(lead_name, plain_text, communities_list, builder_name, tcp_profile, market_builders)
                return plain_text, "Local LLM", html
    except Exception as e:
        print(f"DEBUG LOCAL LLM: FAIL {e}")

    # ── 9. Human persona-tuned template fallback ─────────────────────────────
    print("DEBUG EMAIL: WARNING Both APIs failed -- using human template fallback")

    am1 = amenities_list[0] if len(amenities_list) > 0 else ""
    am2 = amenities_list[1] if len(amenities_list) > 1 else ""
    school_name = schools_list[0].get("name", "") if schools_list else ""

    # ── Template fallback — salesperson voice, no AI dependencies ──────────────
    import re as _re

    # Clean builder description: strip nav junk like "1,148-2,258 Shop Homes..."
    clean_builder_desc = ""
    if builder_desc:
        clean_builder_desc = _re.split(r' \| | - | — ', builder_desc)[0].strip()
        if "Discover " in clean_builder_desc:
            clean_builder_desc = clean_builder_desc[clean_builder_desc.index("Discover "):]
        elif "Welcome to " in clean_builder_desc:
            clean_builder_desc = clean_builder_desc[clean_builder_desc.index("Welcome to "):]
        elif len(clean_builder_desc) < 30 or clean_builder_desc[0].isdigit():
            clean_builder_desc = ""

    # Use TCP-persona-specific copy so template fallback also varies by profile
    _t_open    = persona['opening_hook']
    _t_urgency = persona['urgency_line']
    _t_cta     = persona['cta_phrase']

    # Build the community detail paragraph naturally
    _detail_parts = []
    if am1 and am2:
        _detail_parts.append(f"There's {am1.lower()} and {am2.lower()} close by")
    elif am1:
        _detail_parts.append(f"You'll have easy access to {am1.lower()}")
    if commute_time:
        _detail_parts.append(f"you're looking at roughly {commute_time} to get downtown, which for a lot of families makes a real difference")
    if school_name:
        _detail_parts.append(f"the schools in this area — {school_name} — have a solid reputation")
    if local_hotspot:
        _detail_parts.append(f"{local_hotspot} is right nearby, which is the kind of thing that makes a neighborhood feel complete")

    _detail_sentence = (
        ". ".join(_detail_parts).capitalize() + "."
        if _detail_parts
        else f"{community_name} is a well-positioned community with a lot going for it in terms of location and lifestyle."
    )

    # Price mention
    _price_line = ""
    if community_price and "contact" not in community_price.lower():
        _price_line = f" Homes are priced from {community_price}."

    # Also-consider sentence
    _also_tmpl = ""
    if also_lines:
        _an = [a.split(" in ")[0].split(" by ")[0].strip() for a in also_lines]
        if len(_an) == 1:
            _also_tmpl = f"I've also pulled up {_an[0]} as a solid alternative worth keeping on your radar. "
        else:
            _also_tmpl = f"I've also flagged {_an[0]} and {_an[1]} as strong options in the same area — happy to share those details too. "

    # TCP-specific subject line from the same header generator used by the AI path
    _subj = _generate_email_headers(tcp_profile, lead_name, community_name).get("subject", f"{lead_name.split()[0] if lead_name else 'there'}, I think you'll want to see this one")

    # Build community fact bullets — only include lines where data exists
    _fact_bullets = []
    if am1 and am2:
        _fact_bullets.append(f"• {am1} and {am2}")
    elif am1:
        _fact_bullets.append(f"• {am1}")
    if school_name:
        _fact_bullets.append(f"• Schools: {school_name}")
    if commute_time:
        _fact_bullets.append(f"• Commute: {commute_time}")
    if community_price and "contact" not in community_price.lower():
        _fact_bullets.append(f"• Homes from {community_price}")
    if local_hotspot:
        _fact_bullets.append(f"• Near {local_hotspot}")
    _bullets_block = "\n".join(_fact_bullets) if _fact_bullets else f"• {community_name} in {community_address}"

    template_plain = _strip_dashes(f"""Subject: {_subj}

Dear {lead_name},

{_t_open}

{_bullets_block}

{_also_tmpl}{_t_urgency}

{_t_cta}

Warmly,
Your Real Estate Team at New Home Star""")

    html = _build_html_email(lead_name, template_plain, communities_list, builder_name, tcp_profile, market_builders)
    return template_plain, "Personalized Template", html




    if not communities_list:
        return {}

    ANTI_AI_WORDS = [
        "nestled", "tapestry", "delve", "bustling", "vibrant",
        "bespoke", "sanctuary", "lush", "embark", "curated", "thriving",
    ]

    # ── 1. Score each community against the lead interest ────────────────────
    interest_tokens = set(re.sub(r"[^a-z0-9 ]", " ", lead_interest.lower()).split())

    def _score(c: dict, bonus_builder_norm: str = "") -> float:
        score = 0.0
        text_sources = [
            c.get("community_character", ""),
            c.get("builder_description", ""),
            " ".join(c.get("amenities", [])),
            " ".join(c.get("lifestyle_tags", [])),
            c.get("city_state_famous_for", ""),
            c.get("neighborhood_character", ""),
        ]
        haystack = " ".join(text_sources).lower()
        for tok in interest_tokens:
            if len(tok) > 3 and tok in haystack:
                score += 1.0
        # Partner builder bonus: +20 percentage points expressed as raw score
        if bonus_builder_norm:
            from services.matchmaker import normalize_builder_name
            if normalize_builder_name(c.get("builder", "")) == bonus_builder_norm:
                score += 0.2 * max(len(interest_tokens), 1)
        return score

    from services.matchmaker import normalize_builder_name
    partner_norm = normalize_builder_name(partner_builder) if partner_builder else ""
    max_possible = float(max(len(interest_tokens), 1))

    scored = [
        (c, _score(c, partner_norm))
        for c in communities_list
    ]
    scored.sort(key=lambda x: x[1], reverse=True)

    best_c, best_score = scored[0]
    best_fit_pct = (best_score / max_possible) if max_possible > 0 else 0.0

    # If partner builder community scores ≥ 70%, force it to Best Fit
    if partner_norm and best_fit_pct < 0.70:
        for c, sc in scored:
            if normalize_builder_name(c.get("builder", "")) == partner_norm:
                partner_pct = (sc / max_possible) if max_possible > 0 else 0.0
                if partner_pct >= 0.70:
                    best_c, best_score = c, sc
                    break

    best_community = best_c.get("community_name", "Top Community")
    best_builder   = best_c.get("builder", "")

    # ── 2. Gather county-level signals from enriched data ────────────────────
    hotspot = _clean(best_c.get("local_hotspot", ""))
    famous  = best_c.get("city_state_famous_for", "")
    commute = _clean(best_c.get("commute_time", ""))
    amenity_signals = ", ".join(best_c.get("amenities", [])[:3])
    county_signals = "; ".join(filter(None, [hotspot, famous[:100] if famous else "", commute]))

    # ── 3. Group communities by builder for the prompt ────────────────────────
    builder_groups: dict[str, list] = {}
    for c, _ in scored:
        b = c.get("builder", "Unknown")
        builder_groups.setdefault(b, []).append(c)

    builders_summary_parts = []
    for b, comms in builder_groups.items():
        comm_names = ", ".join(c.get("community_name", "") for c in comms[:2])
        top_tags   = ", ".join(comms[0].get("lifestyle_tags", [])[:3])
        top_am     = ", ".join(comms[0].get("amenities", [])[:2])
        builders_summary_parts.append(
            f"Builder: {b}\n"
            f"  Communities: {comm_names}\n"
            f"  Lifestyle tags: {top_tags}\n"
            f"  Top amenities: {top_am}\n"
            f"  Commute: {_clean(comms[0].get('commute_time', ''))}"
        )
    builders_summary = "\n\n".join(builders_summary_parts)

    lead_state = best_c.get("state", "")

    # Rotate subject line archetype
    archetype = random.choice(["Aspirational", "Reward", "Advisor"])
    archetype_hint = {
        "Aspirational": "Start with 'Imagine mornings at...' or 'Picture yourself...'",
        "Reward":       "Start with 'The home you've earned...' or 'You've worked hard for this...'",
        "Advisor":      "Start with 'Our vetted shortlist for...' or 'After reviewing your criteria...'",
    }[archetype]

    # ── 4. Build the Gemini prompt ────────────────────────────────────────────
    prompt = f"""You are a Senior Real Estate Investment Advisor and Sales Strategist for NewHomeStar. 
Produce a structured Lifestyle Match Report for {lead_name}.

LEAD INTEREST: {lead_interest}
PREFERRED STATE: {lead_state}

COMMUNITIES BEING EVALUATED:
{builders_summary}

COUNTY-LEVEL DEMAND SIGNALS:
{county_signals or 'Use the amenity and community data above as proxy signals.'}

BEST FIT DETERMINED: {best_community} by {best_builder}

MANDATORY RULES:
1. GEOSPATIAL LOCK: Only reference communities in {lead_state or 'the listed state'}. Never suggest communities outside this state.
2. Do NOT repeat the community name in hero_statement or hero_why. Start hero_statement with a high-impact verb (e.g., 'Enjoy...', 'Step into...', 'Experience...', 'Access...').
3. ANTI-AI FILTER: You are FORBIDDEN from using: {', '.join(ANTI_AI_WORDS)}. Write like a sharp, human real estate advisor.
4. No hyphens used to stitch phrases together. Use commas instead.
5. Subject line archetype this time: {archetype}. {archetype_hint}
6. Comparison table must be objective. List real trade-offs for EVERY builder, even the Best Fit.
7. Consultant note must explicitly reference why {best_community} outperforms the others for this specific interest.

Return ONLY a raw JSON object. No markdown, no text before or after.

{{
  "subject_line": "...",
  "hero_statement": "...",
  "hero_why": "...",
  "best_fit_community": "{best_community}",
  "best_fit_builder": "{best_builder}",
  "market_shortlist": [
    {{
      "builder": "exact builder name",
      "communities": ["community name 1", "community name 2"],
      "summary": "1-sentence covering lifestyle perk AND value proposition for this lead's interest"
    }}
  ],
  "lifestyle_tradeoffs": [
    {{
      "builder": "exact builder name",
      "pro": "specific lifestyle advantage relevant to {lead_interest}",
      "consideration": "honest, objective trade-off — be specific, not generic"
    }}
  ],
  "consultant_note": "2-3 sentence expert closing. Explain WHY {best_community} wins for this lead's interest vs alternatives. Reference specific features, not just the name."
}}"""

    # ── 5. Call Gemini ────────────────────────────────────────────────────────
    _api_key = api_key or os.getenv("GEMINI_API_KEY")
    raw_report = None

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
                    "generationConfig": {"temperature": 0.4, "maxOutputTokens": 1200}
                }, timeout=45)
                if resp.status_code == 200:
                    raw = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                    if raw.startswith("```json"): raw = raw[7:]
                    if raw.startswith("```"):     raw = raw[3:]
                    if raw.endswith("```"):       raw = raw[:-3]
                    raw_report = json.loads(raw.strip())
                    break
                elif resp.status_code == 429:
                    continue
        except Exception as e:
            print(f"DEBUG LIFESTYLE_REPORT: Gemini failed ({e})")

    # ── 6. Local LLM fallback ────────────────────────────────────────────────
    if not raw_report and api_url:
        try:
            resp = requests.post(
                api_url,
                json={"model": "llama3", "prompt": prompt, "stream": False},
                timeout=90
            )
            if resp.status_code == 200:
                raw = resp.json().get("response", "").strip()
                if raw.startswith("```json"): raw = raw[7:]
                if raw.startswith("```"):     raw = raw[3:]
                if raw.endswith("```"):       raw = raw[:-3]
                raw_report = json.loads(raw.strip())
        except Exception as e:
            print(f"DEBUG LIFESTYLE_REPORT: Local LLM failed ({e})")

    # ── 7. Heuristic fallback ─────────────────────────────────────────────────
    if not raw_report:
        print("DEBUG LIFESTYLE_REPORT: Using heuristic fallback")
        subject_hooks = {
            "Aspirational": f"Imagine waking up every morning in {best_c.get('state', 'your new home')}",
            "Reward":       f"The home you've earned is waiting, {lead_name}",
            "Advisor":      f"Our vetted shortlist for {lead_interest}, {lead_name}",
        }
        hero_verbs = ["Experience", "Enjoy", "Access", "Step into", "Discover"]
        hero_verb = random.choice(hero_verbs)
        top_tag = (best_c.get("lifestyle_tags", ["premium living"]) or ["premium living"])[0].lower()
        top_am  = (best_c.get("amenities", []) or ["resort-style amenities"])[0].lower()

        shortlist = []
        tradeoff_list = []
        for b, comms in builder_groups.items():
            c0 = comms[0]
            comm_names = [c.get("community_name", "") for c in comms[:2]]
            top_t = (c0.get("lifestyle_tags", []) or ["great location"])[0]
            top_a = (c0.get("amenities", []) or ["community amenities"])[0]
            is_best = b == best_builder
            shortlist.append({
                "builder": b,
                "communities": comm_names,
                "summary": (
                    f"Provides {top_a.lower()} with strong {top_t.lower()} access, "
                    f"positioning it as our {'top pick' if is_best else 'solid alternative'} for {lead_interest}."
                )
            })
            tradeoff_list.append({
                "builder": b,
                "pro": f"Strong {top_t.lower()} lifestyle with {top_a.lower()} nearby.",
                "consideration": (
                    "Top-ranked for your interest with the lowest friction path to move-in."
                    if is_best
                    else f"Competitive offering, though {top_t.lower()} access varies by specific phase."
                ),
            })

        best_am1 = (best_c.get("amenities", []) or [""])[0]
        best_am2 = (best_c.get("amenities", ["", ""])[1:2] or [""])[0]

        raw_report = {
            "subject_line": subject_hooks[archetype],
            "hero_statement": f"{hero_verb} a {top_tag} lifestyle with {top_am} and a community built around {lead_interest.lower()}.",
            "hero_why": (
                f"After reviewing all available options in {lead_state or 'your preferred market'}, "
                f"this community stands out for its {best_am1.lower() or 'top-tier amenities'}"
                f"{' and ' + best_am2.lower() if best_am2 else ''}."
            ),
            "best_fit_community": best_community,
            "best_fit_builder":   best_builder,
            "market_shortlist":   shortlist,
            "lifestyle_tradeoffs": tradeoff_list,
            "consultant_note": (
                f"After evaluating every available community in {lead_state or 'this market'}, "
                f"{best_community} by {best_builder} emerged as the clearest match for your stated interest in {lead_interest}. "
                f"The combination of {best_am1.lower() or 'premium amenities'} and strong local demand signals "
                f"makes this the most aligned option in the current inventory."
            ),
        }

    # Attach metadata so the renderer has full context
    raw_report["lead_name"]     = lead_name
    raw_report["lead_interest"] = lead_interest
    raw_report["lead_state"]    = lead_state
    raw_report["archetype"]     = archetype
    return raw_report
