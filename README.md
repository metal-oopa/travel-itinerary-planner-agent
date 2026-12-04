# VoyageGraph — Agentic AI Travel Planner

VoyageGraph is an end-to-end agentic AI travel planning workspace built with **LangGraph + FastAPI** (Python) and **Next.js (App Router, TypeScript, Tailwind CSS)**, designed to run on free-tier APIs and hosting.

See [PLAN.md](./PLAN.md) for the full architecture, data strategy, and phased implementation roadmap.

---

## Repository Structure

```text
travel-planner-agent/
├── PLAN.md              # Architecture & phased roadmap
├── render.yaml          # Render free web service manifest
├── backend/             # FastAPI + LangGraph server
│   ├── Dockerfile
│   ├── pyproject.toml
│   ├── .env.example
│   ├── app/
│   │   ├── main.py      # FastAPI lifespan, JWT auth & SSE endpoints
│   │   ├── auth.py      # JWT & password hashing helpers
│   │   ├── config.py    # Pydantic settings
│   │   ├── llm.py       # Gemini primary + Groq fallback factory
│   │   ├── graph/       # TripState, StateGraph builder & nodes
│   │   └── tools/       # Open-Meteo, search, deep links, FX, routing
│   └── tests/
└── frontend/            # Next.js interactive workspace
    ├── package.json
    ├── vercel.json
    ├── .env.example
    └── src/
        ├── app/
        ├── types/
        ├── hooks/
        └── components/
```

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

Run backend tests:

```powershell
pytest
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

---

## Free-Tier Stack Highlights

* **LLMs:** Google Gemini API (`gemini-2.5-flash`) with Groq (`llama-3.3-70b-versatile`) fallback
* **Weather & Geocoding:** Open-Meteo Forecast & Archive APIs (no key required)
* **Currency FX:** Frankfurter API (no key required)
* **Search & Links:** Tavily (optional free tier) with DuckDuckGo (`ddgs`) fallback + deterministic Google Flights, Booking.com, Airbnb, and Rome2Rio deep links
* **Persistence:** SQLite (`AsyncSqliteSaver`) locally, Neon PostgreSQL in production
