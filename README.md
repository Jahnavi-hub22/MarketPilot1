# MarketPilot — Autonomous AI Market Intelligence & Investigation Platform

> **Beyond Market Monitoring. Into Market Intelligence.**
> *It Watches. It Detects. It Investigates. It Connects the Evidence. It Explains.*

MarketPilot is an autonomous, multi-agent AI market intelligence platform built for **Indian Financial Markets (NSE & BSE)**, serving students, retail investors, independent researchers, and business analysts.

---

## Core Architecture

```text
marketpilot/
├── database/
│   └── supabase_schema.sql      # PostgreSQL schema + Supabase Auth foreign keys + RLS policies
├── backend/
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py              # FastAPI application entrypoint
│   │   ├── config.py            # Environment & runtime data-mode settings
│   │   ├── db.py                # SQLite persistence layer (with Supabase-ready schema)
│   │   ├── auth.py              # Supabase Auth + local demo JWT fallback
│   │   ├── data/                # Curated NSE/BSE universe, documented scenarios & knowledge base
│   │   ├── providers/           # Modular Market (yfinance/replay), News (RSS/archive), RBI & Cyber (CERT-In/SEBI)
│   │   ├── engine/              # Statistical Anomaly Detection (Z-score, Volatility Ratio, Isolation Forest) & Watchtower
│   │   ├── agents/              # 7-Agent LangGraph orchestration pipeline + configurable LLM client
│   │   └── routers/             # REST APIs for market, watchtower, investigations, intelligence, assistant, portfolio, watchlists, settings
│   └── tests/                   # Pytest unit & integration workflow tests
└── frontend/
    └── src/                     # React + TypeScript + Tailwind CSS + Recharts + Lucide terminal UI (11 views)
```

---

## Key Features Implemented

1. **Market Intelligence Dashboard (`Overview` & `Market Intelligence`)**
   - NIFTY 50 & S&P BSE SENSEX benchmark cards with historical sparklines, market breadth, and 12 tracked NSE/BSE equities.
   - Interactive price + volume vs 20-day rolling baseline charts highlighting statistical anomalies.
   - Explicit provenance badges (`HISTORICAL REPLAY / DEMO` vs `LIVE / DELAYED FEED`), source names, and retrieval timestamps.
2. **Autonomous Market Watchtower**
   - Genuine Python statistical anomaly detection (`pandas`, `numpy`, `scikit-learn`):
     - Volume Z-Score vs 20-day rolling baseline
     - Price Return Z-Score vs 20-day baseline
     - Volatility Expansion Ratio (5-day vs 20-day annualized realized volatility)
     - Multivariate `IsolationForest` outlier detection on `[return_pct, volume_ratio, intraday_range_pct]`
   - Configurable thresholds per watchlist symbol and global defaults, Alert Centre with severity levels, and automatic investigation triggering.
3. **7-Agent LangGraph AI Investigation Engine**
   - **Agent 1:** Market Intelligence Agent (baselines & sector peers)
   - **Agent 2:** News Intelligence Agent (news classification, sentiment, source tiering)
   - **Agent 3:** Economic Intelligence Agent (RBI repo rate, CPI, GDP, USD/INR impact)
   - **Agent 4:** Cybersecurity Intelligence Agent (CERT-In, SEBI advisories, corporate disclosures, source credibility)
   - **Agent 5:** Business Intelligence Agent (profiles, revenue segments, operational risks)
   - **Agent 6:** Anomaly Detection Agent (statistical scoring & prioritization)
   - **Agent 7:** Chief Intelligence / Orchestrator Agent (`langgraph` `StateGraph` synthesis, conflict checks, verified facts vs AI hypotheses, alternative explanations, uncertainties, and beginner-friendly summaries)
4. **Cybersecurity Intelligence Centre & Business Intelligence Centre**
   - Public CERT-In / SEBI / I4C advisories, phishing & scam awareness, and confirmed corporate disclosures (e.g., Infosys McCamish Systems) separated from unverified social rumours.
5. **Grounded Conversational AI Assistant**
   - Answers questions using live/demo platform data, investigations, sector metrics, and cyber disclosures without fabricating prices or giving buy/sell advice.
6. **Hypothetical Portfolio Risk Awareness**
   - Tracks allocation weights, Herfindahl-Hirschman Index (HHI), sector exposure, historical curve, and annualized volatility without trade execution or return promises.
7. **Authentication, Watchlists & Settings**
   - Built-in demo credentials (`analyst@marketpilot.in` / `MarketPilot@2026`), new account registration, Supabase Auth + RLS SQL schema, and live/demo mode toggle.

---

## Setup & Running Locally

### 1. Environment Variables
Copy `.env.example` to `.env` at the project root (or `backend/.env`):
- **Zero-key Demo Mode works immediately** with `MARKETPILOT_DATA_MODE=demo`.
- Optional upgrades:
  - Set `GEMINI_API_KEY` (and `LLM_PROVIDER=gemini`) for Gemini-powered narrative synthesis & assistant responses.
  - Set `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, and `SUPABASE_JWT_SECRET`, and execute `database/supabase_schema.sql` in your Supabase SQL Editor for cloud PostgreSQL + RLS authentication.

### 2. Start the Backend (FastAPI)
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
API docs will be available at `http://localhost:8000/docs`.

### 3. Start the Frontend (React + Vite)
```powershell
cd frontend
npm.cmd run dev
```
Open `http://localhost:5173`.

### 4. Activate Demo Scenario Workflow
- Click **"Run Demo Anomaly Workflow"** in the top header (or pick any of the 3 documented historical replay scenarios on **Overview** or **Market Watchtower**).
- To test Live/Delayed Yahoo Finance (`^NSEI`, `^BSESN`, `.NS`) and Indian RSS feeds, switch to **Live / Delayed Feeds** on the **Settings** page (requires internet access; automatically falls back to clearly-labelled historical replay if an external feed is unreachable).

---

## API Endpoints Summary

| Domain | Endpoints |
| :--- | :--- |
| Health & Settings | `GET /api/health`, `GET /api/settings/status`, `PUT /api/settings/data-mode` |
| Auth | `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`, `POST /api/auth/logout` |
| Market | `GET /api/market/overview`, `GET /api/market/indices/{index_key}/history`, `GET /api/market/stocks/{symbol}/history`, `GET /api/market/scenarios` |
| Watchtower | `POST /api/watchtower/scan`, `POST /api/watchtower/demo-scenario/{scenario_id}`, `GET /api/watchtower/alerts`, `PATCH /api/watchtower/alerts/{id}/status`, `GET/PUT /api/watchtower/thresholds` |
| Investigations | `GET /api/investigations`, `GET /api/investigations/{id}`, `POST /api/investigations/run` |
| Intelligence | `GET /api/intelligence/news`, `GET /api/intelligence/economic`, `GET /api/intelligence/cyber`, `GET /api/intelligence/business`, `GET /api/intelligence/business/{symbol}` |
| Assistant | `POST /api/assistant/query` |
| Portfolio & Watchlists | `GET /api/portfolio`, `POST /api/portfolio/holdings`, `DELETE /api/portfolio/holdings/{symbol}`, `GET/POST /api/watchlists`, `DELETE /api/watchlists/{symbol}` |

---

## Running Tests
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```
Frontend type-check & build:
```powershell
cd frontend
npm.cmd run build
```

---

## Current Scope & Limitations
- **Educational & Analytical Platform:** MarketPilot does not execute trades, place orders, or issue personalized buy/sell recommendations.
- **External Services:** Live NSE/BSE quotes rely on Yahoo Finance delayed tickers (`.NS`) and public RSS feeds; when offline or rate-limited, MarketPilot transparently labels data as `HISTORICAL REPLAY / DEMO`.
- **Database Sync:** When Supabase environment variables are not provided, data persists locally in SQLite (`backend/marketpilot_local.db`) with matching relational structure. Production deployments should supply Supabase credentials and run `database/supabase_schema.sql`.
