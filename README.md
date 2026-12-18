# Google Maps AI — Intelligent Agent-Based Travel Planning and Road Trip Recommendation System

**Google Maps AI** is a full-stack, agent-powered travel planning and road-trip intelligence platform built with **Python**, **Google ADK**, **Google Maps MCP**, **Google Maps Platform APIs**, **FastAPI**, **Pydantic**, **PostgreSQL**, **Next.js**, **React.js**, and **Tailwind CSS**.

It lets travelers describe trips in natural language, orchestrates specialized AI agents to extract intent and discover corridor stops, generates personalized day-wise itineraries with itemized road-trip cost & distance analytics, plots interactive routes on a map, supports live conversational itinerary editing, and persists user accounts, saved trips, chat logs, and itinerary version history.

---

## Key Features

- **Natural Language Travel Planning**: Enter free-form trip prompts (origin, destination, duration, budget, travelers, interests, pace) with optional structured parameter overrides.
- **Multi-Agent Architecture (Google ADK + Maps MCP)**:
  - `IntentParserAgent` — extracts structured trip constraints from natural language.
  - `DestinationRecommenderAgent` — discovers corridor hubs and POIs via **Google Maps Places API / Google Maps MCP** (`https://mapstools.googleapis.com/mcp` or `@modelcontextprotocol/server-google-maps`).
  - `ItineraryArchitectAgent` — builds balanced day-by-day schedules with coordinates, categories, durations, and costs.
  - `RouteAndBudgetAgent` — computes multi-waypoint driving routes, leg distances, drive times, and fuel/lodging/dining/activity budgets.
  - `ItineraryModifierAgent` — applies conversational edits (*"Reduce budget by 20%"*, *"Add a coffee stop on day 2"*, *"Extend by 1 day"*, *"Make day 2 more adventurous"*).
- **Interactive Maps (Dual-Mode)**:
  - **Live Mode**: Renders native **Google Maps JavaScript API** (`NEXT_PUBLIC_GOOGLE_MAPS_API_KEY`) backed by **Google Routes API v2**, **Places API**, and **Geocoding API**.
  - **Demo Mode**: Renders an interactive **Leaflet + OpenStreetMap / CARTO** map with dark/street layer toggle, day-color-coded markers, route polylines, click-to-focus popups, and Haversine-scaled route/cost estimation—clearly labeled as `Demo Mode` with zero fake claims.
- **Authentication & Saved Trip Management**:
  - JWT authentication + bcrypt password hashing (`Register`, `Sign In`, and 1-click `Demo Explorer` login).
  - Full CRUD for saved trips, status tracking (`planned`, `active`, `completed`), conversational edit persistence, JSON export, and **itinerary version snapshots with 1-click restore**.

---

## System Architecture

```mermaid
flowchart LR
  U["User Browser (Next.js + React + Map)"] -->|REST + JWT| API["FastAPI Backend"]
  API --> AUTH["JWT Auth & Saved Trips"]
  API --> ADK["Google ADK Agent Orchestrator"]
  ADK -->|Live Keys Set| GEM["Gemini + ADK LlmAgent"]
  ADK -->|Maps MCP / APIs| GMAPS["Google Maps MCP & Routes/Places APIs"]
  ADK -->|No Keys / Fallback| DEMO["Deterministic Demo Engine & Catalog"]
  AUTH --> DB[("PostgreSQL / SQLite Async")]
```

---

## Project Structure

```text
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI entrypoint, CORS, /api/health
│   │   ├── config.py                # Pydantic BaseSettings & Demo/Live flags
│   │   ├── database.py              # Async SQLAlchemy engine (PostgreSQL + SQLite)
│   │   ├── models.py                # User, Trip, TripMessage, ItineraryVersion ORM
│   │   ├── schemas.py               # Pydantic v2 request/response contracts
│   │   ├── auth.py                  # JWT + bcrypt authentication utilities
│   │   ├── routers/
│   │   │   ├── auth.py              # /api/auth/*
│   │   │   ├── planner.py           # /api/planner/generate & /modify
│   │   │   ├── maps.py              # /api/maps/geocode, /places, /directions
│   │   │   └── trips.py             # /api/trips/* CRUD & version restore
│   │   └── services/
│   │       ├── adk_agents.py        # Google ADK multi-agent & Demo orchestrator
│   │       ├── maps_service.py      # Google Maps APIs + Google Maps MCP client
│   │       ├── cost_calculator.py   # Distance, drive-time & budget breakdown
│   │       └── demo_catalog.py      # Curated Demo cities, POIs & corridors
│   ├── tests/test_api.py            # Pytest async end-to-end test suite
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── app/                     # Next.js App Router pages & layout
│   │   ├── components/              # Navbar, HeroPlannerBar, InteractiveMap,
│   │   │                            # ItineraryWorkspace, ConversationalEditor,
│   │   │                            # AuthModal, SavedTripsDrawer
│   │   ├── lib/api.ts               # Typed REST client
│   │   └── types/travel.ts          # TypeScript interfaces
│   ├── package.json
│   └── .env.example
└── docker-compose.yml               # PostgreSQL 16 + FastAPI + Next.js
```

---

## Setup & Running Locally

### 1. Backend Setup (Python 3.12 + FastAPI)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

- **Demo Mode (Zero API Keys Required)**: Leave `GOOGLE_API_KEY` and `GOOGLE_MAPS_API_KEY` empty in `backend/.env`. The system runs in transparent **Demo Mode** using SQLite by default.
- **PostgreSQL Mode**: Start PostgreSQL (or use `docker compose up -d postgres`) and set:
  ```env
  DATABASE_URL="postgresql+asyncpg://postgres:postgres@localhost:5432/google_maps_ai"
  ```
- **Live Google ADK + Google Maps Mode**: Add your keys to `backend/.env`:
  ```env
  GOOGLE_API_KEY="your-gemini-api-key"
  GOOGLE_MAPS_API_KEY="your-google-maps-platform-key"
  MAPS_MCP_MODE="auto"   # uses remote https://mapstools.googleapis.com/mcp or stdio npx server
  DEMO_MODE="auto"
  ```

Start the FastAPI server:

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Interactive API docs will be available at `http://127.0.0.1:8000/docs`.

---

### 2. Frontend Setup (Next.js + React)

```powershell
cd frontend
npm install
copy .env.example .env.local
npm run dev
```

*(Optional)* To render the live Google Maps JavaScript SDK instead of the Leaflet/OSM Demo map, set `NEXT_PUBLIC_GOOGLE_MAPS_API_KEY` in `frontend/.env.local`.

Open `http://localhost:3000` in your browser.

---

### 3. Docker Compose (PostgreSQL + Backend + Frontend)

```bash
docker compose up --build
```

---

## Running Automated Tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

Frontend typecheck & production build:

```powershell
cd frontend
npm run build
```

---

## API Overview

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Runtime diagnostics (Demo vs Live mode, DB, ADK, MCP) |
| `POST` | `/api/auth/register` | Create user account (returns JWT) |
| `POST` | `/api/auth/login` | Sign in with email & password |
| `POST` | `/api/auth/demo-login` | One-click Demo Explorer account with sample trip |
| `POST` | `/api/planner/generate` | Multi-agent natural language trip & route generator |
| `POST` | `/api/planner/modify` | Conversational AI itinerary editor + auto-versioning |
| `POST` | `/api/maps/geocode` | Geocode place names (Live Maps or Demo) |
| `POST` | `/api/maps/places` | Search POIs near coordinates |
| `POST` | `/api/maps/directions` | Multi-waypoint driving route & polyline |
| `GET/POST` | `/api/trips` | List or save itineraries |
| `GET/PATCH/DELETE` | `/api/trips/{trip_id}` | Manage saved trip details, status & versions |
| `POST` | `/api/trips/{trip_id}/restore/{version}` | Restore an earlier itinerary snapshot |
