"""
Inventory refresh scheduler for the NHS App.

Two refresh modes:
  quick  — runs scrape_builders.py (targeted builders, ~10-30 min)
  full   — converts Market_analysis_scraper.ipynb to a script and runs it
           (exhaustive 50-state discovery via DuckDuckGo + Gemini, several hours)
           then merges builder_communities2.csv into Daily_Inventory.csv

State is persisted to inventory_refresh_state.json so it survives
Streamlit page rerenders. All refresh jobs run as daemon threads so they
never block the UI.
"""

import os
import csv
import json
import sys
import subprocess
import threading
from datetime import datetime, timedelta

# ── Paths ──────────────────────────────────────────────────────────────────────
_HERE = os.path.dirname(__file__)                      # services/
_ROOT = os.path.abspath(os.path.join(_HERE, ".."))     # backend/

STATE_FILE      = os.path.join(_ROOT, "inventory_refresh_state.json")
INVENTORY_CSV   = os.path.join(_ROOT, "data", "Daily_Inventory.csv")
SCRAPER_SCRIPT  = os.path.join(_ROOT, "scrape_builders.py")
NOTEBOOK_FILE   = os.path.join(_ROOT, "Market_analysis_scraper.ipynb")
NOTEBOOK_SCRIPT = os.path.join(_ROOT, "_market_scraper_converted.py")
SCRAPER_OUTPUT  = os.path.join(_ROOT, "builder_communities2.csv")

# ── Config ─────────────────────────────────────────────────────────────────────
REFRESH_INTERVAL_HOURS = 24   # auto-trigger after this many hours of inactivity

# Daily_Inventory.csv column layout
_CSV_COLUMNS = [
    "builder_name", "record_type", "status",
    "community_names", "city", "state",
    "image_url", "community_url", "section",
]

_lock = threading.Lock()
_active_thread = None


# ── State file ─────────────────────────────────────────────────────────────────

def _default_state():
    return {
        "last_run_iso": None,
        "next_run_iso": None,
        "is_running": False,
        "pid": None,
        "records_added_last_run": 0,
        "last_error": "",
        "run_count": 0,
        "mode": "quick",
        "log_tail": "",
    }


def load_state():
    if not os.path.exists(STATE_FILE):
        return _default_state()
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        base = _default_state()
        base.update(data)
        return base
    except Exception:
        return _default_state()


def _save_state(state):
    try:
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2)
    except Exception:
        pass


# ── Inventory helpers ──────────────────────────────────────────────────────────

def get_inventory_count():
    """Return number of data rows in Daily_Inventory.csv."""
    try:
        with open(INVENTORY_CSV, "r", encoding="utf-8") as f:
            return max(0, sum(1 for _ in f) - 1)
    except Exception:
        return 0


def _existing_community_urls():
    """Load already-present community_url values (lowercased) to avoid duplicates."""
    urls = set()
    if not os.path.exists(INVENTORY_CSV):
        return urls
    try:
        with open(INVENTORY_CSV, "r", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                u = (row.get("community_url") or "").strip()
                if u:
                    urls.add(u.lower())
    except Exception:
        pass
    return urls


def _merge_scraper_output():
    """
    Read builder_communities2.csv (notebook output) and append any records
    not already in Daily_Inventory.csv, mapping columns to the right schema.
    Returns count of rows added.
    """
    if not os.path.exists(SCRAPER_OUTPUT):
        return 0

    existing_urls = _existing_community_urls()
    rows_to_add = []

    try:
        with open(SCRAPER_OUTPUT, "r", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                name = (row.get("community_name") or "").strip()
                url  = (row.get("community_url")  or "").strip()
                if not name:
                    continue
                if url and url.lower() in existing_urls:
                    continue
                rows_to_add.append({
                    "builder_name":   (row.get("builder_name") or "").strip(),
                    "record_type":    "community",
                    "status":         "For Sale",
                    "community_names": name,
                    "city":           (row.get("city")  or "").strip(),
                    "state":          (row.get("state") or "").strip(),
                    "image_url":      "",
                    "community_url":  url,
                    "section":        "",
                })
                if url:
                    existing_urls.add(url.lower())
    except Exception as e:
        print(f"[MERGE] Error reading scraper output: {e}")
        return 0

    if not rows_to_add:
        return 0

    file_exists = os.path.exists(INVENTORY_CSV)
    try:
        with open(INVENTORY_CSV, "a", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=_CSV_COLUMNS)
            if not file_exists:
                writer.writeheader()
            writer.writerows(rows_to_add)
    except Exception as e:
        print(f"[MERGE] Error appending to inventory: {e}")
        return 0

    print(f"[MERGE] Added {len(rows_to_add)} new records from scraper output")
    return len(rows_to_add)


# ── Refresh runners ────────────────────────────────────────────────────────────

def _stream_proc(proc, lines_buf, max_lines=60):
    """Read proc stdout line by line, keeping last max_lines."""
    for line in proc.stdout:
        lines_buf.append(line.rstrip())
        if len(lines_buf) > max_lines:
            lines_buf.pop(0)
    proc.wait()


def _run_quick(api_key, states, state):
    """Run scrape_builders.py in a subprocess."""
    env = os.environ.copy()
    if api_key:
        env["GEMINI_API_KEY"] = api_key

    cmd = [sys.executable, SCRAPER_SCRIPT]
    if states:
        for s in states:
            cmd += ["--state", s]

    proc = subprocess.Popen(
        cmd, env=env, cwd=_ROOT,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    state["pid"] = proc.pid
    _save_state(state)

    lines = []
    _stream_proc(proc, lines)
    state["log_tail"] = "\n".join(lines[-20:])

    if proc.returncode not in (0, None):
        state["last_error"] = f"scrape_builders.py exited with code {proc.returncode}"


def _run_full(api_key, state):
    """Convert notebook → Python script (if stale), run it, then merge output."""
    env = os.environ.copy()
    if api_key:
        env["GEMINI_API_KEY"] = api_key

    # Convert notebook to .py if needed
    need_convert = (
        not os.path.exists(NOTEBOOK_SCRIPT)
        or not os.path.exists(NOTEBOOK_FILE)
        or os.path.getmtime(NOTEBOOK_FILE) > os.path.getmtime(NOTEBOOK_SCRIPT)
    )
    if need_convert:
        if not os.path.exists(NOTEBOOK_FILE):
            state["last_error"] = "Market_analysis_scraper.ipynb not found"
            return
        conv = subprocess.run(
            [sys.executable, "-m", "nbconvert", "--to", "script",
             NOTEBOOK_FILE, "--output", "_market_scraper_converted"],
            cwd=_ROOT, capture_output=True, text=True,
        )
        if conv.returncode != 0:
            state["last_error"] = f"nbconvert failed: {conv.stderr[:300]}"
            return

    proc = subprocess.Popen(
        [sys.executable, NOTEBOOK_SCRIPT],
        env=env, cwd=_ROOT,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    state["pid"] = proc.pid
    _save_state(state)

    lines = []
    _stream_proc(proc, lines, max_lines=100)
    state["log_tail"] = "\n".join(lines[-20:])

    if proc.returncode not in (0, None):
        state["last_error"] = f"Full scraper exited with code {proc.returncode}"
        return

    _merge_scraper_output()


def _thread_fn(api_key, mode, states):
    global _active_thread

    state = load_state()
    state.update({"is_running": True, "last_error": "", "pid": None, "mode": mode})
    _save_state(state)

    before = get_inventory_count()
    try:
        if mode == "full":
            _run_full(api_key, state)
        else:
            _run_quick(api_key, states, state)
    except Exception as e:
        state["last_error"] = str(e)
    finally:
        after = get_inventory_count()
        now   = datetime.now()
        state.update({
            "is_running":             False,
            "pid":                    None,
            "last_run_iso":           now.isoformat(),
            "next_run_iso":           (now + timedelta(hours=REFRESH_INTERVAL_HOURS)).isoformat(),
            "records_added_last_run": max(0, after - before),
            "run_count":              state.get("run_count", 0) + 1,
        })
        _save_state(state)
        _active_thread = None


# ── Public API ─────────────────────────────────────────────────────────────────

def is_refresh_due():
    """True if enough time has passed since the last completed refresh."""
    state = load_state()
    if state.get("is_running"):
        return False
    last = state.get("last_run_iso")
    if not last:
        return True
    try:
        return datetime.now() >= datetime.fromisoformat(last) + timedelta(hours=REFRESH_INTERVAL_HOURS)
    except Exception:
        return True


def trigger_refresh(api_key="", mode="quick", states=None):
    """
    Start a background inventory refresh.

    mode='quick' — scrape_builders.py (targeted, 10-30 min)
    mode='full'  — notebook pipeline, all 50 states (several hours)
    states       — optional list of 2-letter state codes to limit quick mode

    Returns True if the job was started, False if one is already running.
    """
    global _active_thread
    with _lock:
        if load_state().get("is_running"):
            return False
        t = threading.Thread(
            target=_thread_fn,
            args=(api_key or "", mode, states),
            daemon=True,
            name="nhs-inventory-refresh",
        )
        _active_thread = t
        t.start()
        return True


def start_scheduler(api_key=""):
    """
    Call once at app startup. Auto-triggers a quick refresh if the last
    refresh was more than REFRESH_INTERVAL_HOURS ago.
    """
    if is_refresh_due():
        trigger_refresh(api_key, mode="quick")
