# VoyageGraph, An Agentic AI Travel Planner

VoyageGraph is an end-to-end agentic AI travel planning workspace built with **LangGraph + FastAPI** (Python) and **Next.js (App Router, TypeScript, Tailwind CSS)**, designed to run on free-tier APIs and hosting.

Give it a natural-language prompt (or fill in the quick setup form), and VoyageGraph plans a **multi-stop, weather-aware, budget-verified itinerary** complete with inter-city transport options, hotel and rental availability links, date- and closure-aware attractions, an interactive map, packing list, and conversational follow-up edits.

See [PLAN.md](./PLAN.md) for the full architectural blueprint and design rationale.

---

## What It Does

* **Turns rough ideas into complete trips:** Supports both single-city and ordered multi-stop trips with general traveler counts, budgets, currencies, and preferences.
* **Asks before guessing:** Uses human-in-the-loop (HITL) interrupts to ask for missing baseline details (`origin`, `destinations`, `dates`, `travelers`, `budget`) and to let you confirm or adjust the proposed night split across multi-stop trips.
* **Checks weather for your exact dates:** Pulls live Open-Meteo forecasts (up to 16 days out) or historical climate data (beyond 16 days). If severe rain, storms, high wind, or extreme heat are detected, it pauses and offers cleaner alternative date windows—or lets you keep your dates and automatically prioritizes indoor backups and rain gear.
* **Finds multi-modal transport & stays:** Compares flights, trains, and buses across every inter-city leg (with deterministic Google Flights and Rome2Rio links, plus live SerpApi flight data when configured) and generates per-stop hotel/Airbnb availability links (upgraded with live SerpApi Google Hotels rates when configured).
* **Builds & validates day-by-day plans:** Curates date-, weekday-, and season-aware POIs, organizes them into `Morning` / `Afternoon` / `Evening` blocks with coordinates synced to a Leaflet map, normalizes costs into your budget currency via Frankfurter FX rates, and validates weekday closures, excessive intra-city travel (`>45 km`), missing coordinates, and budget overruns (`>15%`).
* **Refines without starting over:** Ask follow-up edits like *"Swap Day 2 afternoon for a street food market"* or *"Prefer train instead of flight"* and the router dispatches only the relevant specialist node while keeping persisted trip history in SQLite or PostgreSQL.
* **Multi-user & quota-friendly:** Includes JWT authentication, per-user saved trip isolation, configurable daily caps, and optional **Bring Your Own Key (BYOK)** headers (`X-Gemini-Key`, `X-SerpApi-Key`, `X-Tavily-Key`) that bypass server-key quotas.

---

## How It Works

VoyageGraph runs a compiled **LangGraph `StateGraph`** streamed to the Next.js frontend over **Server-Sent Events (SSE)**.

```mermaid
flowchart TD
    Start(["User Prompt / Form"]) --> Router["Router (New Trip vs Refinement)"]
    Router -->|"New Trip"| Intake["Intake & Clarification Interrupt"]
    Router -->|"Follow-Up"| Intake
    Router -->|"Change Dates"| Weather["Weather & Geocoding Check"]
    Router -->|"Change Transport"| Transport["Transport Agent"]
    Router -->|"Change Stays"| Stays["Stays Agent"]
    Router -->|"Edit Schedule"| Itinerary["Itinerary & Budget Synthesizer"]

    Intake --> Weather
    Weather -->|"Bad Weather: Switch Dates"| Weather
    Weather -->|"OK or Keep Dates"| FanOut["Parallel Fan-Out"]

    FanOut --> Transport
    FanOut --> Stays
    FanOut --> Attractions["Attractions Agent"]
    FanOut --> Logistics["Logistics & Packing Agent"]

    Transport --> Itinerary
    Stays --> Itinerary
    Attractions --> Itinerary
    Logistics --> Itinerary

    Itinerary --> Validator["Validator Critic (max 2 attempts)"]
    Validator -->|"Fixable Conflict"| Itinerary
    Validator -->|"Verified or Warnings"| Done(["Streamed Workspace State"])
```

1. **Intake & Clarification:** Extracts stated requirements with Gemini (falling back to Groq), merges explicit form overrides, proposes a balanced night split for multi-stop trips, and pauses via `interrupt()` if required fields are missing or a multi-stop split needs confirmation.
2. **Weather Check & Pivot:** Resolves coordinates, timezone, and local currency via Open-Meteo Geocoding, checks forecast or historical climate data, and fetches live FX rates from Frankfurter. If any stop hits severe weather thresholds, it scans nearby date offsets (`+7`, `+14`, `-7`, `-14` days) and pauses with a weather advisory card.
3. **Parallel Specialist Fan-Out:** Runs four specialists concurrently—each capped at at most one structured LLM call after deterministic Python data prep—for **Transport**, **Stays**, **Attractions**, and **Logistics**.
4. **Synthesis & Validation Loop:** Combines everything into a day-by-day schedule and FX-normalized `BudgetBreakdown`. The validator checks weekday closures, daily Haversine travel distance, coordinates, and budget overrun. If issues are found and attempts `< 2`, it loops back to `itinerary` to repair; otherwise it emits the best-effort plan with `validation_warnings`.
5. **Checkpointing & Reload:** State is persisted by `thread_id` in SQLite locally (`AsyncSqliteSaver`) or Neon PostgreSQL in production (`AsyncPostgresSaver`), so refreshing the page restores the latest plan and any pending interrupt.

---

## What's Built

All four phases from [PLAN.md](./PLAN.md) are implemented with unit and graph-flow tests passing (mocked/offline):

### Backend (`backend/` — FastAPI + LangGraph)
* **Auth, Ownership & Quotas:** JWT registration/login (`/api/auth/*`), per-user `trip_threads` ownership isolation, daily quota enforcement (`usage_logs`), optional BYOK headers that bypass daily caps, and pending interrupt restoration on `GET /api/trips/{thread_id}`.
* **SSE Streaming & Persistence:** Node-level SSE streaming (`/api/trips/start`, `/api/trips/{thread_id}/resume`, `/api/trips/{thread_id}/message`) backed by `AsyncSqliteSaver` locally and `AsyncPostgresSaver` when `DATABASE_URL` is set.
* **Agent Nodes (`app/graph/nodes/`):** `router.py`, `intake.py`, `weather.py`, `transport.py`, `stays.py`, `attractions.py`, `logistics.py`, `itinerary.py`, and `validator.py`.
* **Tools (`app/tools/`):** `search.py` (Tavily + DuckDuckGo + Jina Reader), `open_meteo.py`, `flights_transit.py`, `accommodations.py`, `places_routing.py` (Haversine + 5s best-effort Overpass/OSRM + optional Geoapify), and `finance_info.py` (Frankfurter FX + logistics search).

### Frontend (`frontend/` — Next.js 15 + TypeScript + Tailwind CSS v4)
* Split workspace (`src/app/page.tsx`) with saved trips list, `TripSetupForm`, `AgentProgress` pipeline bar, and persistent `RefinementBar`.
* `AuthModal` (sign in/register + optional local BYOK keys) and `InterruptCard` (clarification inputs, multi-stop night-split editor, and bad-weather alternative date-window selector).
* `ItineraryView` synced with client-only `TripMap` (Leaflet markers + route polyline), `TransportPanel` (`Live Search` / `Estimated + Link` badges + mode filters), `StaysPanel` (availability badges + stay filters), `WeatherPanel`, and `LogisticsKit` (budget breakdown, FX converter, practicalities, and checkable packing checklist).

### Verification Status
* **Backend tests (`pytest -v`):** `25 passed, 1 skipped` (`test_intake_interrupt_and_resume` in `backend/tests/test_intake.py` is currently skipped with `reason="later"`).
* **Backend lint (`ruff check app tests --select F,W`):** Passing.
* **Frontend (`npx tsc --noEmit` & `npm run build`):** Passing with zero errors.

---

## Repository Structure

```text
travel-planner-agent/
├── PLAN.md              # Architecture & phased roadmap
├── AGENTS.md            # Repository coding & commit guidelines
├── render.yaml          # Render free web service manifest
├── backend/             # FastAPI + LangGraph server
│   ├── Dockerfile       # Supports HF Spaces (7860) and Render ($PORT)
│   ├── pyproject.toml
│   ├── .env.example
│   ├── app/
│   │   ├── main.py      # FastAPI lifespan, JWT auth, quota & SSE endpoints
│   │   ├── auth.py      # JWT & password hashing helpers
│   │   ├── config.py    # Pydantic settings
│   │   ├── llm.py       # Gemini primary + Groq fallback factory
│   │   ├── graph/       # TripState, StateGraph builder & 9 nodes
│   │   └── tools/       # Open-Meteo, search, deep links, FX, routing
│   └── tests/           # Auth, weather, deep links, validator, router, flow tests
└── frontend/            # Next.js interactive workspace
    ├── package.json
    ├── vercel.json
    ├── .env.example
    └── src/
        ├── app/         # layout.tsx, page.tsx, globals.css
        ├── types/       # trip.ts
        ├── hooks/       # useTripAgent.ts (SSE + auth + BYOK)
        └── components/  # AuthModal, TripSetupForm, InterruptCard, TripMap, panels
```

---

## API Endpoints

| Method | Path | Purpose |
| :--- | :--- | :--- |
| `GET` | `/health` | Health probe and configured provider flags (useful for keep-warm pings) |
| `POST` | `/api/auth/register` | Create user account and return Bearer JWT |
| `POST` | `/api/auth/login` | Verify credentials and return Bearer JWT |
| `GET` | `/api/auth/me` | Return current authenticated user |
| `GET` | `/api/trips` | List saved trips owned by the authenticated user |
| `POST` | `/api/trips/start` | Create a trip thread and stream LangGraph updates via SSE |
| `POST` | `/api/trips/{thread_id}/resume` | Resume a paused clarification or weather interrupt via SSE |
| `POST` | `/api/trips/{thread_id}/message` | Send a follow-up refinement prompt and stream updated state |
| `GET` | `/api/trips/{thread_id}` | Fetch persisted `TripState` and any pending interrupt |

---

## Local Development

### 1. Backend (`backend/`)

Requires **Python 3.11+** (and optionally [`uv`](https://docs.astral.sh/uv/)).

```powershell
cd backend
cp .env.example .env
# Add at least GEMINI_API_KEY or GROQ_API_KEY in .env for LLM features

uv venv
.venv\Scripts\Activate.ps1
uv pip install -e ".[dev]"

uvicorn app.main:app --reload --port 8000
```

Run backend tests and lint checks:

```powershell
pytest -v
ruff check app tests --select F,W
```

### 2. Frontend (`frontend/`)

Requires **Node.js 20+**.

```powershell
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

Type-check and build:

```powershell
npx tsc --noEmit
npm run build
```

---

## Free-Tier Stack

* **LLMs:** Google Gemini API (`gemini-2.5-flash`) with Groq (`llama-3.3-70b-versatile`) fallback
* **Weather & Geocoding:** Open-Meteo Forecast & Archive APIs (no key required)
* **Currency FX:** Frankfurter API (no key required)
* **Search & Links:** Tavily (optional free tier) with DuckDuckGo (`ddgs`) fallback + deterministic Google Flights, Booking.com, Airbnb, and Rome2Rio deep links
* **Hosting manifests:**
  * **Frontend:** `frontend/vercel.json` (Vercel Hobby)
  * **Backend:** `backend/Dockerfile` (Hugging Face Spaces Docker on port `7860` or Render using `$PORT`) and `render.yaml`
  * **Database:** Local SQLite (`backend/data/checkpoints.db`, gitignored) or Neon serverless PostgreSQL via `DATABASE_URL`
