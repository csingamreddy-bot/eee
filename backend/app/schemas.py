"""Pydantic v2 schemas for API requests, responses, and structured agent outputs."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


DataSourceType = Literal["real_api", "demo_mode"]


# ---------------------------------------------------------------------------
# Authentication & User Schemas
# ---------------------------------------------------------------------------


class UserPreferences(BaseModel):
    currency: str = "USD"
    pace: Literal["relaxed", "balanced", "packed"] = "balanced"
    vehicle_type: str = "midsize_suv"
    fuel_mpg: float = Field(default=28.0, ge=5.0, le=120.0)


class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=6, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: EmailStr
    full_name: str
    preferences: dict[str, Any]
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------------------------------------------------------------------------
# Geography, Places, Routes & Costs
# ---------------------------------------------------------------------------


class GeoPoint(BaseModel):
    lat: float = Field(ge=-90.0, le=90.0)
    lng: float = Field(ge=-180.0, le=180.0)
    label: str = ""
    formatted_address: str = ""


class PlaceRecommendation(BaseModel):
    id: str
    name: str
    category: str
    description: str
    location: GeoPoint
    rating: float = Field(default=4.5, ge=0.0, le=5.0)
    estimated_cost_usd: float = Field(default=25.0, ge=0.0)
    recommended_duration_hours: float = Field(default=2.0, ge=0.25, le=24.0)
    best_time_of_day: Literal["morning", "afternoon", "evening", "anytime"] = "anytime"
    tags: list[str] = Field(default_factory=list)
    data_source: DataSourceType = "demo_mode"


class StopItem(BaseModel):
    id: str
    day_number: int = Field(ge=1)
    order_index: int = Field(ge=1)
    name: str
    category: Literal[
        "scenic",
        "food",
        "culture",
        "adventure",
        "lodging",
        "landmark",
        "transit",
        "shopping",
    ] = "landmark"
    time_slot: str = "09:00 AM"
    duration_hours: float = Field(default=1.5, ge=0.25, le=24.0)
    description: str
    address: str = ""
    location: GeoPoint
    estimated_cost_usd: float = Field(default=0.0, ge=0.0)
    travel_notes: str = ""
    distance_from_prev_km: float = Field(default=0.0, ge=0.0)
    drive_time_from_prev_min: int = Field(default=0, ge=0)


class DayPlan(BaseModel):
    day_number: int = Field(ge=1)
    title: str
    summary: str
    overnight_city: str
    total_distance_km: float = Field(default=0.0, ge=0.0)
    total_drive_minutes: int = Field(default=0, ge=0)
    estimated_day_cost_usd: float = Field(default=0.0, ge=0.0)
    stops: list[StopItem] = Field(default_factory=list)


class RouteLeg(BaseModel):
    from_label: str
    to_label: str
    distance_km: float = Field(ge=0.0)
    duration_minutes: int = Field(ge=0)
    polyline_points: list[list[float]] = Field(default_factory=list)


class RouteSummary(BaseModel):
    origin: GeoPoint
    destination: GeoPoint
    total_distance_km: float = Field(ge=0.0)
    total_distance_miles: float = Field(ge=0.0)
    total_drive_hours: float = Field(ge=0.0)
    legs: list[RouteLeg] = Field(default_factory=list)
    polyline_points: list[list[float]] = Field(default_factory=list)
    route_notes: str = ""
    data_source: DataSourceType = "demo_mode"


class CostBreakdown(BaseModel):
    currency: str = "USD"
    budget_target_usd: float = Field(ge=0.0)
    total_estimated_usd: float = Field(ge=0.0)
    fuel_usd: float = Field(ge=0.0)
    lodging_usd: float = Field(ge=0.0)
    food_usd: float = Field(ge=0.0)
    activities_usd: float = Field(ge=0.0)
    contingency_usd: float = Field(ge=0.0)
    per_person_usd: float = Field(ge=0.0)
    within_budget: bool = True
    budget_delta_usd: float = 0.0
    assumptions: list[str] = Field(default_factory=list)


class AgentTraceStep(BaseModel):
    agent_name: str
    role: str
    status: Literal["completed", "fallback", "skipped"] = "completed"
    engine: Literal["google_adk", "maps_mcp", "google_maps_api", "demo_engine"]
    summary: str
    latency_ms: int = Field(default=0, ge=0)


# ---------------------------------------------------------------------------
# Trip Planning & Conversational Modification
# ---------------------------------------------------------------------------


class StructuredTripIntent(BaseModel):
    origin: str
    destination: str
    duration_days: int = Field(default=4, ge=1, le=21)
    budget_usd: float = Field(default=1500.0, ge=100.0, le=100000.0)
    travelers: int = Field(default=2, ge=1, le=20)
    travel_style: Literal["road_trip", "scenic", "foodie", "adventure", "cultural", "budget", "luxury"] = "road_trip"
    interests: list[str] = Field(default_factory=list)
    pace: Literal["relaxed", "balanced", "packed"] = "balanced"


class PlanTripRequest(BaseModel):
    prompt: str = Field(min_length=3, max_length=2000)
    origin_override: str | None = None
    destination_override: str | None = None
    duration_days_override: int | None = Field(default=None, ge=1, le=21)
    budget_usd_override: float | None = Field(default=None, ge=100.0, le=100000.0)
    travelers_override: int | None = Field(default=None, ge=1, le=20)
    interests_override: list[str] | None = None
    pace_override: Literal["relaxed", "balanced", "packed"] | None = None


class TripPlanResponse(BaseModel):
    title: str
    natural_query: str
    data_source: DataSourceType
    source_label: str
    warnings: list[str] = Field(default_factory=list)
    intent: StructuredTripIntent
    recommended_destinations: list[PlaceRecommendation] = Field(default_factory=list)
    days: list[DayPlan] = Field(default_factory=list)
    route: RouteSummary
    costs: CostBreakdown
    agent_trace: list[AgentTraceStep] = Field(default_factory=list)
    highlights: list[str] = Field(default_factory=list)


class ModifyItineraryRequest(BaseModel):
    instruction: str = Field(min_length=2, max_length=1500)
    current_plan: TripPlanResponse
    trip_id: str | None = None


class ModifyItineraryResponse(BaseModel):
    assistant_reply: str
    changes_applied: list[str] = Field(default_factory=list)
    updated_plan: TripPlanResponse
    data_source: DataSourceType


# ---------------------------------------------------------------------------
# Saved Trips CRUD
# ---------------------------------------------------------------------------


class SaveTripRequest(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    plan: TripPlanResponse
    status: Literal["planned", "active", "completed"] = "planned"


class UpdateTripRequest(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    status: Literal["planned", "active", "completed"] | None = None
    plan: TripPlanResponse | None = None
    change_summary: str | None = None


class TripMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    role: str
    content: str
    changes_summary: list[str]
    data_source: str
    created_at: datetime


class ItineraryVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    version_number: int
    summary: str
    itinerary_data: dict[str, Any]
    created_at: datetime


class SavedTripSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    natural_query: str
    origin: str
    destination: str
    duration_days: int
    budget_usd: float
    travelers: int
    travel_style: str
    interests: list[str]
    status: str
    data_source: str
    created_at: datetime
    updated_at: datetime


class SavedTripDetail(SavedTripSummary):
    itinerary_data: TripPlanResponse
    messages: list[TripMessageOut] = Field(default_factory=list)
    versions: list[ItineraryVersionOut] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Maps & System Health
# ---------------------------------------------------------------------------


class GeocodeRequest(BaseModel):
    query: str = Field(min_length=2, max_length=300)


class PlaceSearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=300)
    near_lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    near_lng: float | None = Field(default=None, ge=-180.0, le=180.0)
    limit: int = Field(default=6, ge=1, le=20)


class DirectionsRequest(BaseModel):
    waypoints: list[GeoPoint] = Field(min_length=2, max_length=25)


class SystemStatusResponse(BaseModel):
    status: str
    app_name: str
    mode: DataSourceType
    ai_engine: str
    maps_engine: str
    maps_mcp_mode: str
    database_dialect: str
    database_connected: bool
    gemini_configured: bool
    google_maps_configured: bool
