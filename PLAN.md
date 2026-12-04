# VoyageGraph — Versatile Agentic AI Travel Planner Plan

**Target Repository Directory:** `C:\Users\Tsukuyomi\Dev\Projects\travel-planner-agent`  
**Status:** Architecture & Execution Plan (Ready for Implementation — No Code Executed Yet)

---

## 1. Goal & Locked Architectural Decisions

VoyageGraph is a versatile, end-to-end agentic AI travel planning system built with **LangGraph (Python + FastAPI)** and a **Next.js (App Router, TypeScript, Tailwind CSS)** interactive workspace, designed to run on **free resources and freely available servers**.

### Locked Decisions
* **Target Mode & User Isolation:** **Portfolio / Demo Mode with Basic JWT Auth**
  * Lightweight username/email + password authentication backed by `users` and `trip_threads` ownership tables in the database (SQLite locally, Neon PostgreSQL in production). Every `/api/trips/*` endpoint verifies that `thread_id` belongs to the authenticated user so plans are private and recoverable across browsers.
  * Uses server `.env` keys by default with a configurable per-user daily cap (e.g., **5 new trips / 20 refinements per user/day**), while users supplying their own **BYOK API keys** (`X-Gemini-Key`, `X-SerpApi-Key`, `X-Tavily-Key`) bypass the server-key quota.
* **Data Strategy:** **Hybrid Free Strategy**
  * Works out of the box with **Tavily** (free tier primary web research) + **DuckDuckGo (`ddgs`)** fallback + **Jina Reader (`r.jina.ai`)** + **Open-Meteo** (Weather & Geocoding) + **Haversine** distance backbone + **Frankfurter API** + **deterministic pre-filled deep links** limited to portals that reliably accept city/date/guest params (**Google Flights, Booking.com, Airbnb, Rome2Rio**). Operator-specific rail/bus links (e.g., Trainline, FlixBus, IRCTC) are surfaced only when discovered via live search.
  * **Best-Effort OSM & Optional Routing Key:** Public **Overpass** and **OSRM** are treated as best-effort with strict **5s timeouts** (falling back to Open-Meteo Geocoding + Haversine + Tavily/DDG); an optional free-tier **Geoapify or OpenRouteService (ORS)** key can be configured for reliable POIs and routing.
  * Automatically upgrades to structured live **Google Flights** and **Google Hotels** inventory, pricing, availability status, and outbound booking partner URLs when a free **SerpApi** key (250 searches/month) is provided.
* **Web Search Tooling:** **Tavily** (`tavily-python`) as primary search provider, with automatic fallback to zero-key **DuckDuckGo (`ddgs`)** when `TAVILY_API_KEY` is omitted or rate-limited.
* **Primary LLM Provider & Rate-Limit Guard:** **Google Gemini API** (Google AI Studio free tier via `langchain-google-genai`, default `gemini-2.5-flash`), with **Groq** (`langchain-groq`, default `llama-3.3-70b-versatile`) as fallback. Parallel specialist nodes are capped at **at most 1 structured LLM call** each (after deterministic Python data prep) with retry-with-backoff + automatic Groq fallback.
* **Trip Scope (Multi-Stop + General Travelers):** Supports **single-destination and ordered multi-stop trips** (`TripStop[]` + `TransportLeg[]`) with general traveler headcount (`travelers_count`) and preferences (no specialized child/kid-age accommodation logic in v1).
* **Deployment Architecture:** Decoupled **Next.js Frontend (Vercel Hobby)** + **FastAPI/LangGraph Backend (Hugging Face Spaces Docker or Render Free)** + **Neon PostgreSQL (`AsyncPostgresSaver` + Auth/Ownership tables)** in production / **SQLite (`AsyncSqliteSaver`)** locally.

---

## 2. Free-Tier Stack & Data Resource Matrix

| Capability | Primary Free Source | Fallback / Upgrade | Key Required? |
| :--- | :--- | :--- | :--- |
| **LLM Reasoning & Structured Output** | **Google Gemini API** (`gemini-2.5-flash`) | **Groq** (`llama-3.3-70b-versatile`) | Free AI Studio / Groq key |
| **Web Research (Trains, Buses, Events, Rules, Hours)** | **Tavily** (free monthly tier) | **DuckDuckGo (`ddgs`)** + **Jina Reader** (`https://r.jina.ai/...`) | Tavily free key (DDG needs none) |
| **Weather (Exact Trip Dates & Alternate Windows)** | **Open-Meteo Forecast** (`api.open-meteo.com/v1/forecast`, up to 16 days) & **Archive** (`archive-api.open-meteo.com/v1/archive`, >16 days out) | — | **None** |
| **Geocoding, POIs & Routing** | **Open-Meteo Geocoding** + **Haversine** distance backbone | Best-effort **Overpass/OSRM** (5s timeout) or optional **Geoapify/ORS** key | **None** (optional Geoapify/ORS) |
| **Flights** | **Pre-filled Deep Links** (Google Flights) + **Tavily/DDG** route & fare research | **SerpApi** `engine=google_flights` + booking options (250/mo free) | Optional free SerpApi key |
| **Trains & Buses** | **Tavily/DDG** operator/schedule/fare search + **Rome2Rio** deep link + discovered operator links | — | Uses Tavily/DDG |
| **Stays (Hotels & Airbnb/Rentals) + Availability** | **Pre-filled Availability Links** (Booking.com / Airbnb with `checkin`, `checkout`, `adults`) + **Tavily/DDG** | **SerpApi** `engine=google_hotels` (live availability, nightly/total rates, booking URLs) | Optional free SerpApi key |
| **Currency & Live FX** | **Frankfurter API** (`https://api.frankfurter.dev/v1/latest`) | — | **None** |
| **Auth & Thread Ownership** | **JWT + Password Hash** (`users` & `trip_threads` in SQLite locally) | **Neon** PostgreSQL in production | Free Neon account (prod only) |
| **Frontend Hosting** | **Vercel** (Hobby free tier) | Cloudflare Pages | Free account |
| **Backend Hosting** | **Hugging Face Spaces** (Docker SDK, 16GB RAM free) or **Render** (free web service) | Koyeb free tier | Free account |
| **Graph Checkpointer Database** | **SQLite** (`data/checkpoints.db`) locally | **Neon** (free serverless PostgreSQL) in production | Free Neon account (prod only) |

> [!NOTE]
> **Why Amadeus is not used:** Amadeus permanently shut down its Self-Service developer portal and disabled all self-service keys on July 17, 2026. The Hybrid strategy above gives real, verifiable, up-to-date travel plans and bookable URLs without paid GDS contracts.

---

## 3. Target Repository Layout

```text
C:\Users\Tsukuyomi\Dev\Projects\travel-planner-agent\
├── PLAN.md                         # This blueprint
├── README.md                       # Local dev & free hosting setup instructions
├── render.yaml                     # Render free web service deployment manifest
├── backend/
│   ├── Dockerfile                  # Supports HF Spaces (port 7860) and Render ($PORT)
│   ├── pyproject.toml              # uv / pip dependencies
│   ├── .env.example
│   ├── data/                       # Local SQLite checkpoint database (gitignored)
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI app, lifespan checkpointer, auth & SSE endpoints
│   │   ├── auth.py                 # JWT auth, password hashing, users & trip_threads ownership
│   │   ├── config.py               # Pydantic settings & feature flags
│   │   ├── llm.py                  # Gemini primary + Groq fallback factory (with retry/backoff)
│   │   ├── graph/
│   │   │   ├── __init__.py
│   │   │   ├── state.py            # TripState, Pydantic domain models, reducers
│   │   │   ├── builder.py          # Compiled StateGraph wiring & conditional edges
│   │   │   └── nodes/
│   │   │       ├── __init__.py
│   │   │       ├── router.py       # Distinguishes new trip vs follow-up refinement
│   │   │       ├── intake.py       # Extracts requirements + clarification interrupt()
│   │   │       ├── weather.py      # Open-Meteo check + bad-weather date-pivot interrupt()
│   │   │       ├── transport.py    # Flights, trains, buses + booking links
│   │   │       ├── stays.py        # Hotels & Airbnb availability + booking links
│   │   │       ├── attractions.py  # Date/time/season-aware POIs & events
│   │   │       ├── logistics.py    # Visa, currency, SIM, transit, safety, packing
│   │   │       ├── itinerary.py    # Geo-clustered schedule, indoor backups, budget
│   │   │       └── validator.py    # Conflict & budget verification critic loop
│   │   └── tools/
│   │       ├── __init__.py
│   │       ├── search.py           # Tavily primary + DuckDuckGo fallback + Jina Reader
│   │       ├── open_meteo.py       # Geocoding, 16-day forecast, historical climate, date-shift scan
│   │       ├── flights_transit.py  # SerpApi Google Flights + train/bus search + deep links
│   │       ├── accommodations.py   # SerpApi Google Hotels + Airbnb/Booking availability links
│   │       ├── places_routing.py   # OSM Nominatim/Overpass + OSRM travel time + Haversine
│   │       └── finance_info.py     # Frankfurter FX rates + country logistics helpers
│   └── tests/
│       ├── test_weather.py
│       ├── test_deep_links.py
│       ├── test_validator.py
│       └── test_graph_flow.py
└── frontend/
    ├── package.json
    ├── .env.example
    ├── next.config.ts
    ├── vercel.json
    └── src/
        ├── app/
        │   ├── layout.tsx
        │   ├── page.tsx            # Split interactive trip workspace
        │   └── globals.css
        ├── types/
        │   └── trip.ts             # Mirrors backend TripState, interrupts & SSE events
        ├── hooks/
        │   └── useTripAgent.ts     # SSE reader, thread persistence, interrupt resume
        └── components/
            ├── AuthModal.tsx       # Lightweight login/register & optional BYOK settings
            ├── TripSetupForm.tsx   # Conversational prompt + structured quick inputs
            ├── AgentProgress.tsx   # Live LangGraph node pipeline indicator
            ├── InterruptCard.tsx   # Clarification questions OR Bad-Weather Date Pivot card
            ├── WeatherPanel.tsx    # Daily forecast/climate & risk advisories
            ├── TransportPanel.tsx  # Flights / Trains / Buses tabs + booking links
            ├── StaysPanel.tsx      # Hotels & Airbnb cards + availability & booking links
            ├── ItineraryView.tsx   # Day-by-day timeline + rainy-day backups + map sync
            ├── TripMap.tsx         # Client-only React-Leaflet + OpenStreetMap map
            ├── LogisticsKit.tsx    # Budget breakdown, FX converter, visa, packing list
            └── RefinementBar.tsx   # Persistent follow-up edit prompt bar
```

---

## 4. LangGraph Agentic Architecture

### 4.1 Graph Topology

```mermaid
flowchart TD
    Start(["User Input"]) --> Router["Entry & Refinement Router"]
    Router -->|"New Trip"| Intake["Intake & Requirements Analyzer"]
    Router -->|"Follow-Up Request"| RefineDispatch["Targeted Specialist Dispatch"]

    Intake -->|"Missing Dates, People, Origin, or Budget"| Clarify["HITL interrupt: Ask Missing Info"]
    Clarify --> Intake
    Intake -->|"Requirements Complete"| Weather["Geocode & Exact-Date Weather Check"]

    Weather -->|"Bad Weather & Decision Pending"| WeatherPivot["HITL interrupt: Suggest Better Dates"]
    WeatherPivot -->|"User Switches Dates"| Weather
    WeatherPivot -->|"User Insists on Original Dates"| FanOut["Parallel Specialist Fan-Out"]
    Weather -->|"Weather Acceptable"| FanOut

    FanOut --> Transport["Transport Agent: Flights, Trains, Buses"]
    FanOut --> Stays["Stays Agent: Hotels & Airbnb Availability"]
    FanOut --> Attractions["Attractions Agent: Date, Time & Season Aware"]
    FanOut --> Logistics["Logistics Agent: Visa, FX, Transit, Packing"]

    Transport --> Builder["Itinerary & Budget Synthesizer"]
    Stays --> Builder
    Attractions --> Builder
    Logistics --> Builder

    Builder --> Validator["Validator Critic: Hours, Transit, Budget"]
    Validator -->|"Fixable Conflict & Attempts < 2"| Builder
    Validator -->|"Verified or Attempts >= 2 (+ Warnings)"| Complete(["Emit Complete Trip Plan"])

    RefineDispatch -->|"Edit Schedule"| Builder
    RefineDispatch -->|"Change Transport"| Transport
    RefineDispatch -->|"Change Stays"| Stays
    RefineDispatch -->|"Change Dates"| Weather
    RefineDispatch -->|"Change Stops / Nights"| Intake
```

---

### 4.2 Core State Schema (`backend/app/graph/state.py`)

`TripState` stores structured domain objects alongside `messages` (`Annotated[list[AnyMessage], add_messages]`):

* **`preferences` (`TripPreferences`):**
  * `origin`, `destinations: list[str]` (ordered stops; 1 for single-city, 2+ for multi-stop), `round_trip: bool`
  * `start_date`, `end_date` (`YYYY-MM-DD`), `duration_days`, `dates_flexible: bool`
  * `travelers_count: int`
  * `budget_amount: float`, `budget_currency: str` (e.g., `"USD"`, `"INR"`, `"EUR"`), `budget_tier: Literal["budget", "mid-range", "luxury"]`
  * `transport_preferences: list[Literal["flight", "train", "bus", "any"]]`
  * `stay_preferences: list[Literal["hotel", "airbnb", "hostel", "any"]]`
  * `interests: list[str]`, `pace: Literal["relaxed", "balanced", "packed"]`
  * `nationality: str | None` (optional for tailored visa advice), `dietary_notes: str | None`, `mobility_notes: str | None`, `custom_requirements: list[str]`
* **`origin_geo` (`GeoPoint`):** `city`, `lat`, `lon`, `country`, `currency`, `timezone`.
* **`stops` (`list[TripStop]`):** Ordered per-city stop metadata (immutable after `weather_node` so parallel fan-out nodes never write concurrently to `stops`):
  * `stop_index: int`, `city: str`, `arrival_date: str`, `departure_date: str`, `nights: int`
  * `geo` (`DestinationGeo`: `lat`, `lon`, `country`, `currency`, `timezone`)
  * `weather` (`WeatherAssessment`: `source`, `severity`, `summary`, `days: list[WeatherDay]`)
* **`fx_rates` (`dict[str, float]`):** Live Frankfurter exchange rates from each stop/source currency to `budget_currency` (fetched before `FanOut` so all specialists normalize costs consistently).
* **`stays_by_stop` (`dict[int, list[StayOption]]`):** Keyed by `stop_index` (`stay_type`, `name`, `neighborhood`, `availability_status`, `nightly_rate`, `total_estimated_cost`, `currency`, `rating`, `amenities`, `booking_url`, `lat`, `lon`, `why_recommended`).
* **`attractions_by_stop` (`dict[int, list[AttractionCandidate]]`):** Keyed by `stop_index` (`name`, `category`, `lat`, `lon`, `indoor`, `best_time_of_day`, `closed_weekdays`, `seasonal_note`, `estimated_cost`, `booking_needed`).
* **`logistics_by_stop` (`dict[int, StopLogistics]`):** Keyed by `stop_index` (local transit, local events during stop dates, country/city tips).
* **`weather_overview` (`WeatherOverview`):**
  * `overall_severity: Literal["good", "moderate_caution", "bad"]`
  * `alternative_windows: list[AlternativeDateWindow]` (whole-trip shifted `start_date`, `end_date`, `score`, `weather_summary`)
  * `weather_decision: Literal["pending", "rescheduled", "approved_anyway"]`
* **`transport_legs` (`list[TransportLeg]`):** Inter-city legs (`origin -> stop 1 -> stop 2 -> ... -> return`):
  * `leg_index: int`, `from_city: str`, `to_city: str`, `departure_date: str`, `distance_km: float`
  * `options: list[TransportOption]` (`mode`, `operator`, `route_summary`, `departure_time`, `arrival_time`, `duration`, `stops`, `estimated_price`, `currency`, `data_source`, `booking_url`, `notes`)
* **`itinerary` (`list[DayPlan]`):** `day_number`, `date`, `weekday`, `stop_city`, `theme`, `weather_note`, `stops: list[ActivityStop]` (time_slot, title, category, description, lat, lon, transit_from_prev, estimated_cost, indoor, indoor_backup_alternative, booking_url).
* **`budget` (`BudgetBreakdown`):** `currency`, `transport_total`, `stays_total`, `food_total`, `activities_total`, `local_transit_and_misc`, `grand_total`, `within_budget: bool`, `budget_notes`.
* **`trip_logistics` (`TripLogisticsBrief`):** `fx_notes: list[str]`, `visa_entry_summary`, `sim_connectivity`, `power_plugs`, `tipping_and_etiquette`, `safety_and_emergency`, `packing_checklist: list[PackingItem]`.
* **`validation_issues: list[str]`**, **`validation_warnings: list[str]`**, **`validation_attempts: int`**, **`active_refinement_target: str | None`**, **`refinement_instruction: str | None`**.

---

### 4.3 Node Specifications (`backend/app/graph/nodes/`)

#### 1. `intake.py` — Requirements Discovery & Clarification
* Uses Gemini (`with_structured_output`) to parse all stated requirements from the initial prompt and conversation history, including ordered `destinations` and `round_trip`.
* Checks required baseline fields (`origin`, `destinations`, `start_date`/`end_date` or duration, `travelers_count`, `budget_amount` or explicit budget tier).
* For multi-stop trips where the user gives a total duration/date range without specifying nights per city, **auto-proposes a sensible night split** across `destinations` (e.g., 10 days -> Tokyo 4n, Kyoto 4n, Osaka 2n) and includes it in the clarification/confirmation gate so the user can accept or adjust before downstream nodes run.
* Also captures any implicit/extra user requests (e.g., *"vegetarian food only"*, *"avoid overnight buses"*, *"working remotely during mornings"*, *"need visa advice for Indian passport"*).
* If critical fields are missing, ambiguous, or a proposed multi-stop night split needs confirmation, invokes:
  ```python
  answers = interrupt({
      "type": "clarification",
      "missing_fields": missing_fields,
      "proposed_stops": proposed_stops,
      "questions": questions,
      "extracted_so_far": partial_prefs.model_dump(),
  })
  ```
* On `Command(resume=answers)`, merges the user's answers, materializes the initial `stops: list[TripStop]` with `arrival_date`/`departure_date`/`nights`, and proceeds without re-asking already answered fields.

#### 2. `weather.py` — Exact-Date Weather Check & Bad-Weather Pivot
* Resolves coordinates and timezones for `origin` and every `TripStop` via Open-Meteo Geocoding (`https://geocoding-api.open-meteo.com/v1/search`).
* Queries **Open-Meteo** for each `TripStop` across its `arrival_date`..`departure_date`:
  * Within 16 days from today: `https://api.open-meteo.com/v1/forecast`.
  * Beyond 16 days: `https://archive-api.open-meteo.com/v1/archive` across the same calendar window in the past 3 years to compute realistic daily averages and precipitation probability.
* Classifies each stop's weather as `"bad"` when thresholds trigger (e.g., >40% of stop days have heavy precipitation `>= 10 mm`, storm/thunder/snow codes, extreme heat `>= 39°C`, or severe wind gusts).
* **Bad-Weather Branch:**
  * If any stop has `severity == "bad"` and `weather_decision == "pending"`:
    * Scans nearby **whole-trip windows** (`+7`, `+14`, `-7`, `-14` days, or better adjacent seasonal weeks via archive API) to find up to **3 cleaner alternative date ranges** of the same total trip duration.
    * Pauses with:
      ```python
      decision = interrupt({
          "type": "weather_advisory",
          "severity": overview.overall_severity,
          "summary": summary,
          "stops": [s.weather.model_dump() for s in stops],
          "suggested_dates": [w.model_dump() for w in overview.alternative_windows],
          "message": "Rough weather is expected for part of your selected dates. Would you like to switch to a clearer window or continue with your original dates?"
      })
      ```
    * **If resumed with `{"action": "switch_dates", "start_date": ..., "end_date": ...}`:** shifts all `TripStop` dates proportionally, sets `weather_decision = "rescheduled"`, and loops back to `weather_node` to fetch the fresh forecast for the newly chosen dates.
    * **If resumed with `{"action": "proceed_anyway"}`:** sets `weather_decision = "approved_anyway"` and proceeds into the parallel specialist fan-out with weather-risk flags enabled so downstream nodes prioritize indoor alternatives and weather gear.
* Before releasing to `FanOut`, fetches **Frankfurter FX rates** for all stop currencies into `fx_rates` so every specialist node normalizes prices into `budget_currency`.

#### 3. `transport.py` — Multi-Modal, Multi-Leg Transport (Flights, Trains, Buses)
* Builds ordered `TransportLeg` pairs (`origin -> stop 1 -> stop 2 -> ... -> origin` if `round_trip`) and computes `distance_km` via Haversine.
* **Rate-limit discipline:** Runs all API/search lookups deterministically in Python first, then makes **at most 1 structured LLM call** (with retry-with-backoff + Groq fallback) to normalize options across legs.
* Evaluates feasible modes against `preferences.transport_preferences`:
  * **Flights:**
    * If `SERPAPI_API_KEY` is configured: queries `https://serpapi.com/search.json?engine=google_flights` for real schedules, airlines, durations, layovers, prices, and chains `booking_token` / `departure_token` into SerpApi's booking options where available to extract direct booking links.
    * Runs **Tavily** (fallback `ddgs`) to summarize direct/connecting airlines and typical pricing, and builds deterministic pre-filled **Google Flights** deep links with exact origin, destination, dates, and passenger count.
  * **Trains & Buses:**
    * For overland-feasible legs (e.g., `< 1,500 km` or same continent/country, or explicitly requested), queries **Tavily** (fallback `ddgs`) + **Jina Reader** for active rail and coach operators, journey durations, stations, and ticket prices.
    * Generates deterministic **Rome2Rio** deep links for every leg, and surfaces specific rail/bus operator links (e.g., Trainline, FlixBus, Amtrak, Eurostar, IRCTC) only when discovered in live search results.

#### 4. `stays.py` — Per-Stop Hotels & Airbnb Availability + Booking Links
* Allocates a realistic nightly accommodation target per `TripStop` from the overall budget (`budget_amount * 0.35 / total_nights`, adjusted by `budget_tier`).
* **Rate-limit discipline:** Deterministic API/search prep in Python + **at most 1 structured LLM call** across stops.
* **Hotels:**
  * If `SERPAPI_API_KEY` is configured: queries `engine=google_hotels` per stop with `arrival_date`, `departure_date`, and `adults=travelers_count`, returning properties actually available on those dates with nightly rates, total stay cost, star rating, coordinates, and direct partner booking links.
* **Airbnb & Vacation Rentals + Zero-Key Baseline:**
  * Runs **Tavily** (fallback `ddgs`) for top well-located neighborhoods and verified stay areas matching the trip style.
  * Generates exact pre-filled availability search URLs for **Booking.com** (`checkin`, `checkout`, `group_adults`) and **Airbnb** (`checkin`, `checkout`, `adults`) per `TripStop`.

#### 5. `attractions.py` — Date- & Time-Aware Spot & Event Curation
* For each `TripStop`, fetches candidate POIs and coordinates using **best-effort Overpass (5s timeout)** (or optional **Geoapify** key) combined with **Open-Meteo Geocoding** + **Tavily/DDG** fallback so timeouts never stall the pipeline.
* Uses **Tavily** (fallback `ddgs`) specifically parameterized with each stop city + exact `arrival_date`..`departure_date` to discover:
  * **Day-of-week closures** (e.g., national museums closed Mondays/Tuesdays).
  * **Seasonal closures or peak timings** (e.g., cherry blossom / holiday crowds, winter early closing hours, festival hours).
  * **Live festivals, concerts, markets, or public holidays** occurring during the stop window.
* **Rate-limit discipline:** **At most 1 structured LLM call** to curate and annotate each spot with `indoor: bool`, `best_time_of_day` (aligned with Open-Meteo `sunrise`/`sunset`), and coordinates.

#### 6. `logistics.py` — Complete Trip Kit
* **Currency & FX:** Calls **Frankfurter API** (`https://api.frankfurter.dev/v1/latest`) to get live exchange rates from `budget_currency` to each stop's `dest_currency`.
* **Entry & Practicalities:** Researches visa/eTA/passport requirements (tailored if nationality was provided), airport/station transfers, local metro/bus passes, eSIM/SIM tips, plug voltage/adapter type, tipping norms, water safety, and emergency numbers via Tavily/DDG (**at most 1 structured LLM call**).
* **Weather-Aware Packing Checklist:** Generates categorized items (`Documents`, `Clothing`, `Weather Gear`, `Tech & Health`) dynamically adjusted across all stops' forecasts.

#### 7. `itinerary.py` & `validator.py` — Synthesis & Verification Loop
* **Synthesizer (`itinerary.py`):**
  * Clusters attractions geographically per `TripStop` (1–2 adjacent districts per day) and schedules inter-city transit days cleanly on `departure_date`/`arrival_date`.
  * Schedules `Morning`, `Afternoon`, and `Evening` blocks aligned to weekday opening schedules and sunrise/sunset times.
  * If `weather.severity != "good"`, automatically assigns concrete `indoor_backup_alternative` options to outdoor stops on rainy/stormy days.
  * Computes `BudgetBreakdown` in the user's currency using live FX rates.
  * **Refinement Preservation:** When `refinement_instruction` is present, modifies only the targeted day(s)/stop(s) and preserves unaffected days and user customizations.
* **Validator (`validator.py`):**
  * Runs deterministic + LLM verification checks (using **Haversine** backbone + best-effort **OSRM / ORS** with 5s timeout):
    1. Does any scheduled activity fall on one of its `closed_weekdays` for that day's actual weekday?
    2. Does inter-stop travel distance per day exceed reasonable limits (e.g., > 45 km intra-city zigzagging)?
    3. Does `grand_total` exceed `budget_amount` by > 15% without flagging budget trade-offs?
    4. Are all days from `start_date` through `end_date` covered across all `TripStop`s, with coordinates populated for the map?
  * If issues are found and `validation_attempts < 2`, routes back to `itinerary.py` with specific repair directives.
  * If `validation_attempts >= 2` and soft conflicts remain, emits the **best-effort plan** with a populated `validation_warnings` list surfaced as a clear banner in the UI.

#### 8. `router.py` — Conversational Follow-Up Refinement
* Inspects follow-up messages on an existing `thread_id` (after an itinerary already exists), sets `refinement_instruction`, and dispatches minimally:
  * Routes `"add/remove/reorder stops or change night split"` -> `intake_node` -> `weather_node` -> `FanOut`
  * Routes `"change dates"` -> `weather_node`
  * Routes `"change flights / prefer train or bus"` -> `transport_node` -> `itinerary`
  * Routes `"change hotel / cheaper airbnb / different area"` -> `stays_node` -> `itinerary`
  * Routes `"swap Day 2 / add food spots / slower pace / add day trip"` -> directly to `itinerary` (preserving approved transport/stays and unaffected days)
  * Routes general trip Q&A (e.g., *"What outlet adapter do I need?"*) -> lightweight answer using existing `TripState` + Tavily if needed.

---

## 5. FastAPI Streaming, Auth & Checkpointing Server (`backend/app/main.py`)

* **Checkpointer & Auth Tables Initialization (in FastAPI `lifespan`):**
  * If `DATABASE_URL` is set (Neon PostgreSQL): creates `AsyncConnectionPool(conninfo=settings.database_url, min_size=1, max_size=10, kwargs={"autocommit": True, "row_factory": dict_row, "prepare_threshold": 0})`, initializes `AsyncPostgresSaver(pool)` with `await checkpointer.setup()`, and ensures `users` + `trip_threads` tables exist.
  * Otherwise (local development): initializes `AsyncSqliteSaver.from_conn_string(settings.sqlite_path)` and local `users` + `trip_threads` tables.
  * Compiles the `StateGraph` once during startup.
* **Auth, Rate-Limiting & Ownership Endpoints (`backend/app/auth.py`):**
  * `POST /api/auth/register`: Creates user (hashed password), returns Bearer JWT access token.
  * `POST /api/auth/login`: Verifies credentials, returns Bearer JWT access token.
  * `GET /api/auth/me`: Returns current authenticated user profile.
  * Every `/api/trips/*` route requires `Authorization: Bearer <token>` and verifies `trip_threads.user_id == current_user.id` (returning `403`/`404` otherwise).
  * **Rate-Limiting & BYOK:** Enforces a configurable daily cap (e.g., 5 new trips / 20 refinements per user/day) when using server `.env` keys; users supplying their own BYOK headers (`X-Gemini-Key`, `X-SerpApi-Key`, `X-Tavily-Key`) bypass the server-key quota. Optional BYOK keys are used per-request and never persisted.
* **Trip & SSE Endpoints:**
  * `GET /health`: Lightweight health probe (`{"status": "ok", "llm_configured": ..., "serpapi_enabled": ..., "tavily_enabled": ...}`) suitable for Render keep-warm pings.
  * `GET /api/trips`: Lists all `thread_id`s owned by `current_user` (title, destination summary, dates, updated_at).
  * `POST /api/trips/start`: Accepts `thread_id`, natural language `prompt`, and optional pre-filled `TripPreferences` overrides. Records ownership in `trip_threads` and streams **node-level updates and human-readable custom progress events** (`node_started`, `progress`, `node_completed`, `state_update`, `interrupt`, `done`, `error`) via SSE (no raw LLM token streaming).
  * `POST /api/trips/{thread_id}/resume`: Accepts `resume_payload` (`clarification` answers/night-split confirmation or `weather_advisory` decision), resumes via `Command(resume=resume_payload)`, and streams SSE updates.
  * `POST /api/trips/{thread_id}/message`: Sends a follow-up refinement prompt on the persisted `thread_id` and streams updated state via SSE.
  * `GET /api/trips/{thread_id}`: Returns the latest checkpointed `TripState` and any pending interrupt via `await graph.aget_state(config)` so page refreshes never lose progress.

---

## 6. Next.js Interactive Workspace (`frontend/`)

* **Visual Direction:** Clean editorial-utility travel studio (warm alabaster/slate-stone surfaces, deep oceanic teal primary, warm amber advisory accents — intentionally avoiding default Tailwind indigo/gray clichés).
* **Layout (Responsive Split Workspace):**
  * **Left Rail / Collapsible Drawer:** Authenticated user badge + Saved trips list (fetched from `GET /api/trips` scoped to the signed-in user) + New Trip Setup Form (freeform prompt + optional structured chips for Origin, Ordered Stops, Dates, Travelers, Budget, Preferred Modes) + `AuthModal` (login/register + optional BYOK keys).
  * **Top Pipeline Bar (`AgentProgress.tsx`):** Shows live node execution progress (`Requirements` -> `Weather` -> `Transport / Stays / Spots / Logistics` -> `Itinerary & Validation`) plus human-readable custom progress messages, streamed via `fetch()` + `ReadableStream` with `Authorization: Bearer <token>`. Also fires a non-blocking `GET /health` wake-up ping on load with a *"Waking up server..."* indicator to handle Render/HF free-tier cold starts gracefully.
  * **Inline Interrupt Gate (`InterruptCard.tsx`):**
    * *Clarification Gate:* Dynamically renders targeted inputs for whatever the agent needs before continuing.
    * *Bad-Weather Advisory Gate:* Displays forecast/climate warning banner, daily rain/temp strip, clickable alternative date window pills (**"Switch to Suggested Dates"**), and **"Keep My Dates & Plan Anyway"** button.
  * **Main Workspace Tabs:**
    1. **Itinerary & Map (`ItineraryView.tsx` + `TripMap.tsx`):** Day selector tabs, time-slotted stop cards, transit estimates, indoor backup indicators on weather-risk days, synced with a dynamic client-only **React-Leaflet + OpenStreetMap** pin map.
    2. **Flights, Trains & Buses (`TransportPanel.tsx`):** Mode filter tabs (`All | Flights | Trains | Buses`), fare/duration comparisons, data-source badges (`Live Search` vs `Estimated + Link`), and direct booking CTA buttons.
    3. **Stays & Availability (`StaysPanel.tsx`):** Filterable `Hotels` / `Airbnb & Rentals` cards showing availability status badges, nightly + total cost, neighborhood rationale, and direct booking links.
    4. **Weather, Budget & Trip Kit (`WeatherPanel.tsx` + `LogisticsKit.tsx`):** Daily weather strip, live FX rate & interactive budget category breakdown, visa/SIM/transit/safety accordion, and checkable packing checklist.
  * **Bottom Refinement Bar (`RefinementBar.tsx`):** Persistent natural-language bar for tweaking any day, stay, or transport choice without rebuilding from scratch.

---

## 7. Phased Implementation Roadmap (Strictly Phase-by-Phase)

1. **Phase 1 — Foundation, Auth & Multi-Stop Weather Pivot Loop:**
   * Scaffold `backend/` and `frontend/`, configure `Settings`, Gemini + Groq LLM factory (with retry/backoff), SQLite/Postgres checkpointer + `users`/`trip_threads` JWT auth, `TripStop[]`/`TransportLeg[]` state schema, `intake_node` (with night-split proposal), `weather_node` (Open-Meteo forecast + archive + whole-trip bad-weather `interrupt()`), FastAPI SSE endpoint, and Next.js AuthModal + Setup + InterruptCard UI. Verify Phase 1 E2E before Phase 2.
2. **Phase 2 — Hybrid Multi-Leg Transport & Per-Stop Stay Finders:**
   * Implement `search.py` (Tavily + DDG + Jina Reader), `flights_transit.py` (SerpApi Google Flights + rail/bus search + Google Flights/Rome2Rio deep links), `accommodations.py` (SerpApi Google Hotels + Booking/Airbnb availability links per stop), plus `TransportPanel` and `StaysPanel`. Verify Phase 2 E2E before Phase 3.
3. **Phase 3 — Date/Time-Aware Attractions, Complete Logistics & Interactive Map:**
   * Implement `places_routing.py` (Open-Meteo Geocoding + Haversine backbone + 5s best-effort Overpass/OSRM + optional Geoapify/ORS), `finance_info.py` (Frankfurter FX), `attractions_node`, `logistics_node`, `itinerary_node`, `validator_node` (with `validation_warnings` fallback), plus `ItineraryView`, `TripMap` (Leaflet), and `LogisticsKit`. Verify Phase 3 E2E before Phase 4.
4. **Phase 4 — Conversational Refinement, Verification & Free Hosting Setup:**
   * Wire `router_node` for partial follow-up edits (`refinement_instruction` preserving unaffected days), complete `RefinementBar` and user-scoped saved-trip reload, run full `pytest` + `next build` + manual E2E checks, and verify `Dockerfile`, `render.yaml`, and `vercel.json`.

---

## 8. Verification Plan

### Automated Tests (`backend/tests/` & `frontend/`)
* **`test_auth.py`:** Verifies register/login JWT issuance, cross-user `thread_id` isolation (`403`/`404` when User B accesses User A's trip), and `GET /api/trips` scoping.
* **`test_weather.py`:** Mocked Open-Meteo responses verifying forecast (<16 days) vs historical archive (>16 days) selection, multi-stop bad-weather threshold triggers, and whole-trip alternative date-window generation.
* **`test_deep_links.py`:** Deterministic URL builder tests verifying exact dates, city/airport params, and passenger counts in Google Flights, Booking.com, Airbnb, and Rome2Rio URLs.
* **`test_validator.py`:** Verifies weekday closure detection, excessive daily transit distance detection (Haversine backbone), budget overrun flagging, max-2-retry termination, and `validation_warnings` emission.
* **`test_graph_flow.py`:** End-to-end `StateGraph` tests with mocked LLM/tools covering:
  * Multi-stop `intake` night-split clarification `interrupt()` -> `Command(resume=...)`
  * Bad-weather `interrupt()` -> `"switch_dates"` re-evaluation path
  * Bad-weather `interrupt()` -> `"proceed_anyway"` insistence path (verifies indoor backups & packing gear added)
  * Follow-up refinement routing on persisted `thread_id` preserving unaffected days
* **Frontend Checks:** `npx tsc --noEmit` and `npm run build` inside `frontend/` ensuring zero TypeScript or Next.js SSR errors (including Leaflet dynamic client loading).

### Manual End-to-End Verification Scenarios
1. **Incomplete Request Flow:** Submit *"5 days in Rome for 2 people"* -> verify clarification interrupt prompts for origin, dates, and budget -> resume cleanly.
2. **Bad Weather & User Insistence Flow:** Request a destination/date window with heavy rain -> verify alternative dates suggestion appears -> test switching dates once, and test insisting on original dates once to verify indoor backup stops & rain gear appear.
3. **Multi-Modal Transport & Stays Availability Flow:** Verify overland routes show Train + Bus + Flight options and hotels/Airbnb cards show availability status + working pre-filled booking links.
4. **Date/Time-Aware Attractions & Map Sync:** Confirm stops respect weekday closures/sunset times and clicking Day 1 / Day 2 updates Leaflet pins cleanly.
5. **Reload & Follow-Up Refinement:** Refresh the browser to confirm checkpoint restoration, then request *"Swap Day 2 afternoon for a street food market"* and verify only the affected plan updates.
