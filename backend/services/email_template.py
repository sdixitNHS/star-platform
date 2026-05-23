"""
Email Template for real estate marketing outreach.
Redesigned to match the warm cream linen, elegant serif flyer aesthetic.
"""

# ── Main Email Wrapper ─────────────────────────────────────────────────────────
HTML_EMAIL_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>New Properties Available</title>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,300;0,400;0,500;1,300;1,400&family=Inter:wght@300;400;500;600&display=swap');
    </style>
</head>
<body style="margin:0;padding:0;background-color:#ece8e1;font-family:'Inter',Helvetica,Arial,sans-serif;">

<table width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:#ece8e1;">
  <tr>
    <td align="center" style="padding:40px 20px;">

      <!-- Main Container -->
      <table width="620" cellpadding="0" cellspacing="0" border="0" style="max-width:620px;background-color:#ffffff;border:none;border-radius:4px;">

        <!-- ── HEADER ───────────────────────────────────────────────────── -->
        <tr>
          <td align="center" style="padding:40px 40px 24px 40px;background-color:#faf8f5;border-bottom:1px solid #d4c9bc;">
            <!-- ── LOGO ─────────────────────────────────────────────────────── -->
            <div style="margin-bottom:20px; text-align:center;">
              <img src="https://newhomestar.com/hubfs/New_Home_Star_Logo_Black_RGB.png" alt="New Home Star" width="200" style="max-width:200px;height:auto;display:inline-block;border:0;" />
            </div>
            <p style="margin:0 0 6px 0;font-family:'Inter',Helvetica,sans-serif;font-size:11px;font-weight:700;letter-spacing:3px;text-transform:uppercase;color:#8a6f50;">New Properties</p>
            <h1 style="margin:0;font-family:'Cormorant Garamond',Georgia,'Times New Roman',serif;font-size:43px;font-weight:300;font-style:italic;color:#2c2218;line-height:1.1;letter-spacing:-0.5px;">{email_headline}</h1>
          </td>
        </tr>

        <!-- ── DIVIDER LINE ─────────────────────────────────────────────── -->
        <tr>
          <td style="padding:0 40px;">
            <div style="height:3px;background:linear-gradient(90deg,#b8924a,#d4c9bc);"></div>
          </td>
        </tr>

        <!-- ── EMAIL BODY TEXT ──────────────────────────────────────────── -->
        <tr>
          <td style="padding:32px 40px 32px 40px;font-family:'Inter',Helvetica,Arial,sans-serif;font-size:15px;line-height:1.5;color:#2c2218;background-color:#ffffff;">
            {gemini_body_text}
          </td>
        </tr>

        <!-- ── SECTION LABEL ────────────────────────────────────────────── -->
        <tr>
          <td style="padding:0 40px 16px 40px;background-color:#faf8f5;border-top:1px solid #d4c9bc;">
            <p style="margin:16px 0 0 0;font-family:'Inter',Helvetica,sans-serif;font-size:10px;font-weight:700;letter-spacing:2.5px;text-transform:uppercase;color:#8a6f50;">Curated Communities For You</p>
          </td>
        </tr>

        <!-- ── INVENTORY CARDS ──────────────────────────────────────────── -->
        {inventory_cards_html}

        <!-- ── EXPLORE MORE BUILDERS ───────────────────────────────────── -->
        {market_builders_html}

        <!-- ── CTA FOOTER ───────────────────────────────────────────────── -->
        <tr>
          <td style="background-color:#ddd5c8;padding:36px 40px;">
            <table width="100%" cellpadding="0" cellspacing="0" border="0">
              <tr>
                <td style="vertical-align:middle;">
                  <p style="margin:0 0 4px 0;font-family:'Inter',Helvetica,sans-serif;font-size:14px;font-weight:700;letter-spacing:2px;text-transform:uppercase;color:#2c2218;">See something you like?</p>
                  <p style="margin:0 0 12px 0;font-family:'Cormorant Garamond',Georgia,serif;font-size:26px;font-weight:300;font-style:italic;color:#5c4a35;">contact us today!</p>
                  <p style="margin:0;font-family:'Inter',Helvetica,Arial,sans-serif;font-size:13px;color:#6b5b4e;">Reply to this email or visit our website to schedule a private tour.</p>
                </td>
                <td width="110" style="vertical-align:middle;text-align:right;">
                  <div style="width:90px;height:90px;border-radius:50%;background:linear-gradient(135deg,#c9b89a 0%,#a89070 100%);display:inline-block;margin-left:auto;overflow:hidden;border:3px solid #b8a88a;">
                    <img src="https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?w=200&q=80&auto=format&fit=crop&crop=face" alt="Your Agent" style="width:90px;height:90px;object-fit:cover;border-radius:50%;display:block;" />
                  </div>
                  <p style="margin:6px 0 0 0;font-family:'Cormorant Garamond',Georgia,serif;font-size:14px;font-style:italic;color:#5c4a35;text-align:center;">Your Advisor</p>
                </td>
              </tr>
            </table>
          </td>
        </tr>

        <!-- ── SOCIAL MEDIA ICONS ───────────────────────────────────────── -->
        <tr>
          <td style="padding:24px 40px 8px 40px;text-align:center;border-top:1px solid #d4c9bc;">
            <table cellpadding="0" cellspacing="0" border="0" style="margin:0 auto;">
              <tr>
                <td style="padding:0 10px;">
                  <a href="https://www.facebook.com/NewHomeStar/?utm_medium=email&_hsenc=p2ANqtz-8Bufe4u8Up-kQameWKouzbqDpV-ytjVV-LjIwdYsGAf37L6r9PeAiaPtocLeVfwsMVFKJjJzERGUEn4T0SYSXoyk8_Bw&_hsmi=419270576&utm_content=419270576&utm_source=hs_email#" target="_blank" style="display:inline-block;">
                    <img src="https://img.icons8.com/ios-filled/50/2c2218/facebook-new.png" alt="Facebook" width="28" height="28" style="display:block;border:0;" />
                  </a>
                </td>
                <td style="padding:0 10px;">
                  <a href="https://www.linkedin.com/company/new-home-star/posts/?feedView=all" target="_blank" style="display:inline-block;">
                    <img src="https://img.icons8.com/ios-filled/50/2c2218/linkedin.png" alt="LinkedIn" width="28" height="28" style="display:block;border:0;" />
                  </a>
                </td>
                <td style="padding:0 10px;">
                  <a href="https://x.com/newhomestar?utm_medium=email&_hsenc=p2ANqtz-_P_lMRc2vevQZoRFcDtGgheK7USkayPAlEIlY0-3C61bExwLfJ1C2KPL0ms5r0yVjsjwVK42-XXpHAv536LA_WX-EVrA&_hsmi=419270576&utm_content=419270576&utm_source=hs_email" target="_blank" style="display:inline-block;">
                    <img src="https://img.icons8.com/ios-filled/50/2c2218/twitterx--v1.png" alt="X" width="28" height="28" style="display:block;border:0;" />
                  </a>
                </td>
                <td style="padding:0 10px;">
                  <a href="https://www.instagram.com/newhomestar?utm_medium=email&_hsenc=p2ANqtz-82DMnBwKj11KGPmNXW9VaOep_YSJbzRiHD3S9-WZe7f_3eciaFVwL-6yxonEKT9_py_KD68oAkoUrphECSd17OmbmhkA&_hsmi=419270576&utm_content=419270576&utm_source=hs_email" target="_blank" style="display:inline-block;">
                    <img src="https://img.icons8.com/ios-filled/50/2c2218/instagram-new.png" alt="Instagram" width="28" height="28" style="display:block;border:0;" />
                  </a>
                </td>
              </tr>
            </table>
          </td>
        </tr>

        <!-- ── LEGAL FOOTER ─────────────────────────────────────────────── -->
        <tr>
          <td style="padding:16px 40px 24px 40px;text-align:center;">
            <p style="margin:0;font-family:'Inter',Helvetica,Arial,sans-serif;font-size:11px;color:#9a8c7e;line-height:1.6;">
              New Home Star &nbsp;|&nbsp; 205 N Michigan Ave, Ste 810, Chicago, IL 60611<br>
              <a href="#" style="color:#9a8c7e;text-decoration:underline;">Unsubscribe</a> &nbsp;|&nbsp; To opt out, reply with UNSUBSCRIBE
            </p>
          </td>
        </tr>

      </table>
    </td>
  </tr>
</table>
</body>
</html>"""


# ── Individual Property Listing Card ──────────────────────────────────────────
# Note: idx is injected by the generator (0=left-image, 1=right-image, 2=left-image…)
HTML_INVENTORY_CARD_TEMPLATE = ""
