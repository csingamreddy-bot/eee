"""FastAPI application entrypoint for Google Maps AI."""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import check_db_health, init_db
from app.routers import auth, maps, planner, trips
from app.schemas import SystemStatusResponse

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    description="Intelligent Agent-Based Travel Planning & Road Trip Recommendation System powered by Google ADK, Google Maps MCP, and Google Maps APIs.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(planner.router)
app.include_router(maps.router)
app.include_router(trips.router)


@app.get("/api/health", response_model=SystemStatusResponse, tags=["System"])
async def health_check() -> SystemStatusResponse:
    """Return runtime status, active AI/Maps engines, and database health."""
    db_ok = await check_db_health()
    ai_live = settings.ai_live_enabled
    maps_live = settings.maps_live_enabled
    mode = "real_api" if (ai_live and maps_live) else "demo_mode"

    return SystemStatusResponse(
        status="ok" if db_ok else "degraded",
        app_name=settings.app_name,
        mode=mode,
        ai_engine=f"Google ADK ({settings.gemini_model})" if ai_live else "Demo Multi-Agent Engine",
        maps_engine="Google Maps Platform (Routes + Places + Geocoding)" if maps_live else "Demo Geospatial Engine",
        maps_mcp_mode=settings.maps_mcp_mode if maps_live else "demo_fallback",
        database_dialect=settings.database_dialect,
        database_connected=db_ok,
        gemini_configured=bool(settings.effective_gemini_key),
        google_maps_configured=bool(settings.effective_maps_key),
    )
