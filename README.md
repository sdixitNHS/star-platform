# STAR Platform

An AI-powered lead matching and outreach platform for real estate. It parses lead files, scores them with an ML model, matches leads to communities and builders using Google Gemini, and generates personalized outreach emails.

## Tech Stack

- **Backend:** Python, FastAPI, scikit-learn, Google Gemini, Anthropic Claude
- **Frontend:** Next.js 16, React 19, TypeScript, Tailwind CSS, shadcn/ui

---

## Prerequisites

- Python 3.10+
- Node.js 18+
- A Google Gemini API key — [get one here](https://aistudio.google.com/app/apikey)
- An Anthropic API key — [get one here](https://console.anthropic.com/)
- (Optional) Gmail account with an [App Password](https://support.google.com/accounts/answer/185833) for sending emails

---

## Local Setup

### 1. Clone the repository

```bash
git clone <repo-url>
cd star-platform
```

---

### 2. Backend

```bash
cd backend
```

**Create and activate a virtual environment:**

```bash
# Windows (PowerShell)
python -m venv .venv
.\.venv\Scripts\activate

# macOS / Linux
python -m venv .venv
source .venv/bin/activate
```

**Install dependencies:**

```bash
pip install -r requirements.txt
```

**Set up environment variables:**

```bash
# Windows
copy .env.example .env

# macOS / Linux
cp .env.example .env
```

Open `.env` and fill in your keys:

```env
GEMINI_API_KEY="your-gemini-api-key"
ANTHROPIC_API_KEY="your-anthropic-api-key"
SMTP_EMAIL="your-email@gmail.com"
SMTP_PASSWORD="your-gmail-app-password"
```

**Start the backend server:**

```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

The API will be available at `http://localhost:8000`.
Interactive API docs: `http://localhost:8000/docs`

---

### 3. Frontend

Open a new terminal window:

```bash
cd frontend
npm install
npm run dev
```

The app will be available at `http://localhost:3000`.

> The frontend is pre-configured to call the backend at `http://localhost:8000`, so no additional environment setup is needed for local development.

---

## Project Structure

```
star-platform/
├── backend/
│   ├── main.py               # FastAPI entry point and API routes
│   ├── requirements.txt
│   ├── .env.example          # Environment variable template
│   ├── data/                 # CSV inventory and market data
│   └── services/             # Business logic modules
│       ├── ml_engine.py      # ML lead scoring (RandomForest)
│       ├── matchmaker.py     # Community/builder matching
│       ├── content_creator.py# AI email generation
│       ├── email_sender.py   # SMTP outreach
│       ├── data_ingestion.py # CSV/PDF/DOCX parsing
│       ├── amenities_engine.py
│       ├── national_discovery.py
│       └── refresh_scheduler.py
└── frontend/
    ├── app/                  # Next.js App Router pages
    │   ├── page.tsx          # Home / lead matching workflow
    │   ├── leads/page.tsx    # Lead upload and prediction
    │   ├── match/page.tsx    # Community/builder matching
    │   ├── outreach/page.tsx # Email generation and sending
    │   └── discovery/page.tsx
    ├── components/           # React UI components
    └── lib/
        └── api.ts            # Frontend API client
```

---

## API Overview

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Health check |
| POST | `/api/leads/upload` | Upload and parse lead file |
| POST | `/api/leads/predict` | Score leads with ML model |
| POST | `/api/match/communities` | Match lead to communities |
| POST | `/api/match/builders` | Match lead to builders |
| POST | `/api/match/story` | Generate AI match narrative |
| POST | `/api/outreach/email` | Generate personalized email |
| POST | `/api/outreach/send` | Send email via SMTP |
| POST | `/api/discovery/national` | Run national market discovery |
| GET | `/api/inventory/status` | Inventory state |
| POST | `/api/inventory/refresh` | Trigger inventory refresh |

---

## Workflow

The platform follows a 4-phase pipeline:

1. **Upload** — Import lead data from CSV, PDF, or DOCX
2. **Predict** — ML model assigns TCP lifestyle profile scores to each lead
3. **Match** — Gemini AI finds the best matching communities and builders
4. **Outreach** — AI generates personalized emails and sends them via SMTP

---

## Common Issues

**PowerShell path errors when activating venv:**
Use Windows-style paths. Do not use `/c:/Users/...` — that is Git Bash syntax.
```powershell
# Correct
.\.venv\Scripts\activate
```

**`ModuleNotFoundError` on startup:**
Make sure your virtual environment is activated before running `uvicorn`.

**CORS errors in the browser:**
Ensure the backend is running on port `8000` before starting the frontend.
