"""
STAR Platform — FastAPI Backend
Thin API wrapper around the existing Python logic services.
"""
import os
import io
import json
import tempfile
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Request, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from dotenv import load_dotenv

load_dotenv()

# ── AI Keys ──────────────────────────────────────────────────
GEMINI_API_KEY    = os.getenv("GEMINI_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

# ── Service imports ───────────────────────────────────────────
from services.ml_engine     import train_model, predict_leads
from services.matchmaker    import (
    load_inventory, match_communities, get_available_states,
    match_builders_for_tcp, get_trending_builders_in_state,
    generate_builder_match_story, find_market_analysis_builders,
    load_market_analysis_inventory, get_market_summary,
)
from services.content_creator   import generate_email
from services.email_sender       import send_html_email
from services.data_ingestion     import parse_csv, parse_unstructured_document
from services.national_discovery import run_national_discovery_for_lead
from services.refresh_scheduler  import (
    start_scheduler, trigger_refresh, load_state, get_inventory_count,
    REFRESH_INTERVAL_HOURS,
)

# ── App setup ─────────────────────────────────────────────────
app = FastAPI(title="STAR Platform API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # tighten to your Vercel domain before going public
    allow_methods=["*"],
    allow_headers=["*"],
)

# Starlette's ServerErrorMiddleware (outermost) generates 500s without going
# through CORSMiddleware's send wrapper, so the browser sees no CORS headers
# and throws TypeError: Failed to fetch.  Registering a handler here keeps the
# response inside ExceptionMiddleware (which is inside CORSMiddleware), so CORS
# headers are always present.
@app.exception_handler(Exception)
async def _unhandled(request: Request, exc: Exception):
    # Explicitly include CORS headers because Starlette's ServerErrorMiddleware
    # can intercept unhandled exceptions before CORSMiddleware wraps the send.
    origin = request.headers.get("origin")
    headers = {"Access-Control-Allow-Origin": origin or "*"} if origin else {}
    return JSONResponse(status_code=500, content={"detail": str(exc)}, headers=headers)

# ── Startup: boot background scheduler ───────────────────────
@app.on_event("startup")
def _startup():
    start_scheduler()

# ─────────────────────────────────────────────────────────────
# Health
# ─────────────────────────────────────────────────────────────

@app.get("/api/health")
def health():
    return {"status": "ok", "inventory_count": get_inventory_count()}


# ─────────────────────────────────────────────────────────────
# Inventory
# ─────────────────────────────────────────────────────────────

@app.get("/api/inventory/status")
def inventory_status():
    state = load_state()
    return {
        "count":        get_inventory_count(),
        "last_run":     state.get("last_run"),
        "last_mode":    state.get("last_mode"),
        "running":      state.get("running", False),
        "last_error":   state.get("last_error"),
        "interval_hrs": REFRESH_INTERVAL_HOURS,
    }

@app.post("/api/inventory/refresh")
def inventory_refresh(mode: str = Form("quick")):
    ok = trigger_refresh(mode)
    if not ok:
        raise HTTPException(409, "A refresh is already running")
    return {"started": True, "mode": mode}


# ─────────────────────────────────────────────────────────────
# Leads — upload + predict
# ─────────────────────────────────────────────────────────────

@app.post("/api/leads/upload")
async def leads_upload(file: UploadFile = File(...)):
    """Accept CSV, PDF, or DOCX. Returns parsed lead rows as JSON."""
    ext = Path(file.filename).suffix.lower().lstrip(".")
    content = await file.read()

    if ext == "csv":
        import pandas as pd
        df, err = parse_csv(io.BytesIO(content))
        if err or df is None:
            raise HTTPException(422, err or "Failed to parse CSV")
        return {"rows": df.to_dict(orient="records"), "columns": list(df.columns)}

    elif ext in ("pdf", "docx"):
        # parse_unstructured_document expects a file-like with a .name attribute
        with tempfile.NamedTemporaryFile(suffix=f".{ext}", delete=False) as tmp:
            tmp.write(content)
            tmp_path = tmp.name
        try:
            class _FakeSt:
                name = file.filename
                def read(self): return content
            result = parse_unstructured_document(_FakeSt(), ext, ANTHROPIC_API_KEY)
            return {"parsed": result}
        finally:
            os.unlink(tmp_path)

    raise HTTPException(400, f"Unsupported file type: {ext}")


@app.post("/api/leads/predict")
async def leads_predict(file: UploadFile = File(...)):
    """Train model + predict on uploaded CSV in one shot."""
    import pandas as pd
    content = await file.read()
    df, err = parse_csv(io.BytesIO(content))
    if err or df is None:
        raise HTTPException(422, err or "Failed to parse CSV")

    result = train_model()
    if result is None:
        raise HTTPException(500, "Training data CSV not found on server")
    model, preprocessor, encoder, feature_cols, target_cols, numeric_features, categorical_features, known_tcp_classes = result

    missing = [c for c in feature_cols if c not in df.columns]
    if missing:
        raise HTTPException(
            422,
            f"Uploaded file is missing required columns: {missing}. "
            "Please use the same column format as the STAR training data.",
        )

    pred_df = predict_leads(model, df, preprocessor, encoder, feature_cols, target_cols, numeric_features, categorical_features, known_tcp_classes)

    # Rename the messy TCP column to the canonical key the frontend uses
    tcp_raw_col = next((c for c in pred_df.columns if 'tcp categorization question' in c.lower()), None)
    if tcp_raw_col:
        pred_df = pred_df.rename(columns={tcp_raw_col: 'TCP Categorization'})
    elif 'tcp_profile' in pred_df.columns:
        pred_df = pred_df.rename(columns={'tcp_profile': 'TCP Categorization'})

    # Merge back identity fields from the original upload so the matching
    # pipeline has Name / State / TCP Categorization it needs to call the
    # downstream APIs.
    for col in ('Name', 'State'):
        if col in df.columns:
            pred_df.insert(0, col, df[col].values[:len(pred_df)])

    # Replace NaN with empty string so the dict is JSON-serialisable.
    pred_df = pred_df.fillna("")

    return {
        "predictions":      pred_df.to_dict(orient="records"),
        "columns":          list(pred_df.columns),
        "states":           get_available_states(load_inventory()),
        "tcp_classes":      known_tcp_classes,
    }


# ─────────────────────────────────────────────────────────────
# Match — communities + builders
# ─────────────────────────────────────────────────────────────

@app.post("/api/match/communities")
async def match_communities_route(body: dict):
    """
    body: { lead: {...}, top_n: 3 }
    Returns matched community dicts.
    """
    import pandas as pd
    lead_row = body.get("lead", {})
    inventory_df = load_inventory()
    pred_df = pd.DataFrame([lead_row])

    results = match_communities(pred_df, inventory_df, api_key=GEMINI_API_KEY)
    return {"communities": results}


@app.post("/api/match/builders")
async def match_builders_route(body: dict):
    """
    body: { lead: {...}, state: "TX" }
    Returns builder comparison list + trending builders.
    """
    import pandas as pd
    lead_row  = body.get("lead", {})
    state     = body.get("state", "")
    inventory = load_inventory()
    pred_df   = pd.DataFrame([lead_row])

    builders  = match_builders_for_tcp(pred_df.iloc[0], inventory, api_key=GEMINI_API_KEY)
    trending  = get_trending_builders_in_state(state, lead_row.get("interest", ""), api_key=GEMINI_API_KEY)

    return {"builders": builders, "trending": trending}


@app.post("/api/match/story")
async def match_story_route(body: dict):
    """
    body: { lead: {...}, builder_rec: {...} }
    Returns AI-generated builder match story (Anthropic Sonnet).
    """
    import pandas as pd
    lead_row    = body.get("lead", {})
    builder_rec = body.get("builder_rec", {})
    pred_df     = pd.DataFrame([lead_row])

    story = generate_builder_match_story(pred_df.iloc[0], builder_rec, api_key=GEMINI_API_KEY)
    return {"story": story}


# ─────────────────────────────────────────────────────────────
# Outreach — email generation + send
# ─────────────────────────────────────────────────────────────

@app.post("/api/outreach/email")
async def outreach_email(body: dict):
    """
    body: { lead_name, matched_communities, tcp_profile, pred_community, builder, national_community? }
    Returns { subject, html }
    """
    result = generate_email(
        lead_name           = body["lead_name"],
        matched_communities = body["matched_communities"],
        tcp_profile         = body.get("tcp_profile", ""),
        pred_community      = body.get("pred_community", ""),
        builder             = body.get("builder", ""),
        api_key             = GEMINI_API_KEY,
        api_url             = None,
        national_community  = body.get("national_community"),
        market_builders     = body.get("market_builders"),
    )
    # generate_email returns (plain_text, status_label, html_or_None)
    if isinstance(result, tuple) and len(result) == 3:
        _, _, html = result
    else:
        html = result
    return {"html": html or ""}


@app.post("/api/outreach/send")
async def outreach_send(body: dict):
    """
    body: { to_email, subject, html }
    """
    ok = send_html_email(body["to_email"], body["subject"], body["html"])
    return {"sent": bool(ok)}


# ─────────────────────────────────────────────────────────────
# National Discovery
# ─────────────────────────────────────────────────────────────

@app.post("/api/discovery/national")
async def discovery_national(body: dict):
    """
    body: { lead: {...} }
    Triggers Gemini-grounded national discovery. Can take 30-90s.
    """
    import pandas as pd
    lead_row = body.get("lead", {})
    pred_df  = pd.DataFrame([lead_row])

    results = run_national_discovery_for_lead(pred_df.iloc[0], api_key=GEMINI_API_KEY)
    return {"discoveries": results if isinstance(results, list) else [results]}


# ─────────────────────────────────────────────────────────────
# Market Analysis
# ─────────────────────────────────────────────────────────────

@app.post("/api/market/analysis")
async def market_analysis(body: dict):
    """
    body: { state, tcp_profile }
    """
    state       = body.get("state", "")
    tcp_profile = body.get("tcp_profile", "")
    builders = find_market_analysis_builders(
        state_code  = state,
        tcp_profile = tcp_profile,
    )
    summary = get_market_summary(state)
    return {"builders": builders, "summary": summary}
