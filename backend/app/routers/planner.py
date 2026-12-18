"""AI travel planning and conversational itinerary modification endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_optional_user
from app.database import get_db
from app.models import ItineraryVersion, Trip, TripMessage, User
from app.schemas import (
    ModifyItineraryRequest,
    ModifyItineraryResponse,
    PlanTripRequest,
    TripPlanResponse,
)
from app.services.adk_agents import TravelAgentOrchestrator

router = APIRouter(prefix="/api/planner", tags=["AI Travel Planner"])


@router.post("/generate", response_model=TripPlanResponse)
async def generate_trip_plan(
    payload: PlanTripRequest,
    current_user: User | None = Depends(get_optional_user),
) -> TripPlanResponse:
    """Generate a personalized day-wise itinerary, route, and cost estimate from natural language."""
    fuel_mpg = 28.0
    if current_user and isinstance(current_user.preferences, dict):
        fuel_mpg = float(current_user.preferences.get("fuel_mpg", 28.0))

    orchestrator = TravelAgentOrchestrator()
    return await orchestrator.plan_trip(payload, fuel_mpg=fuel_mpg)


@router.post("/modify", response_model=ModifyItineraryResponse)
async def modify_itinerary(
    payload: ModifyItineraryRequest,
    current_user: User | None = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
) -> ModifyItineraryResponse:
    """Modify an active itinerary conversationally and persist changes if linked to a saved trip."""
    fuel_mpg = 28.0
    if current_user and isinstance(current_user.preferences, dict):
        fuel_mpg = float(current_user.preferences.get("fuel_mpg", 28.0))

    orchestrator = TravelAgentOrchestrator()
    result = await orchestrator.modify_itinerary(payload, fuel_mpg=fuel_mpg)

    # Persist conversational edit + version snapshot when user owns the referenced saved trip
    if payload.trip_id and current_user is not None:
        trip_res = await db.execute(
            select(Trip).where(Trip.id == payload.trip_id, Trip.user_id == current_user.id)
        )
        trip = trip_res.scalar_one_or_none()
        if trip is not None:
            trip.itinerary_data = result.updated_plan.model_dump()
            trip.duration_days = result.updated_plan.intent.duration_days
            trip.budget_usd = result.updated_plan.intent.budget_usd
            trip.data_source = result.updated_plan.data_source

            max_ver_res = await db.execute(
                select(func.max(ItineraryVersion.version_number)).where(
                    ItineraryVersion.trip_id == trip.id
                )
            )
            next_version = (max_ver_res.scalar() or 0) + 1

            db.add(
                TripMessage(
                    trip_id=trip.id,
                    role="user",
                    content=payload.instruction,
                    changes_summary=[],
                    data_source=result.data_source,
                )
            )
            db.add(
                TripMessage(
                    trip_id=trip.id,
                    role="assistant",
                    content=result.assistant_reply,
                    changes_summary=result.changes_applied,
                    data_source=result.data_source,
                )
            )
            db.add(
                ItineraryVersion(
                    trip_id=trip.id,
                    version_number=next_version,
                    summary="; ".join(result.changes_applied)[:240] or "Conversational update",
                    itinerary_data=result.updated_plan.model_dump(),
                )
            )
            await db.commit()

    return result
