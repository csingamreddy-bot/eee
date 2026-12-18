"""Saved trip CRUD, chat history, and version restoration endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth import get_current_user
from app.database import get_db
from app.models import ItineraryVersion, Trip, TripMessage, User
from app.schemas import (
    SavedTripDetail,
    SavedTripSummary,
    SaveTripRequest,
    TripPlanResponse,
    UpdateTripRequest,
)

router = APIRouter(prefix="/api/trips", tags=["Saved Trips"])


async def _get_owned_trip(
    trip_id: str, user_id: str, db: AsyncSession, load_relations: bool = False
) -> Trip:
    stmt = select(Trip).where(Trip.id == trip_id, Trip.user_id == user_id)
    if load_relations:
        stmt = stmt.options(selectinload(Trip.messages), selectinload(Trip.versions))
    result = await db.execute(stmt)
    trip = result.scalar_one_or_none()
    if trip is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip not found.")
    return trip


@router.get("", response_model=list[SavedTripSummary])
async def list_trips(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[SavedTripSummary]:
    """List all saved trips belonging to the authenticated user."""
    result = await db.execute(
        select(Trip)
        .where(Trip.user_id == current_user.id)
        .order_by(Trip.updated_at.desc())
    )
    trips = result.scalars().all()
    return [SavedTripSummary.model_validate(t) for t in trips]


@router.post("", response_model=SavedTripDetail, status_code=status.HTTP_201_CREATED)
async def save_trip(
    payload: SaveTripRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SavedTripDetail:
    """Save a generated itinerary to the user's account."""
    plan = payload.plan
    trip = Trip(
        user_id=current_user.id,
        title=payload.title.strip(),
        natural_query=plan.natural_query,
        origin=plan.intent.origin,
        destination=plan.intent.destination,
        duration_days=plan.intent.duration_days,
        budget_usd=plan.intent.budget_usd,
        travelers=plan.intent.travelers,
        travel_style=plan.intent.travel_style,
        interests=plan.intent.interests,
        status=payload.status,
        data_source=plan.data_source,
        itinerary_data=plan.model_dump(),
    )
    db.add(trip)
    await db.flush()

    db.add(
        ItineraryVersion(
            trip_id=trip.id,
            version_number=1,
            summary="Initial saved itinerary",
            itinerary_data=plan.model_dump(),
        )
    )
    db.add(
        TripMessage(
            trip_id=trip.id,
            role="assistant",
            content=f"Saved '{trip.title}'. You can continue modifying this trip anytime via AI chat.",
            changes_summary=[],
            data_source=plan.data_source,
        )
    )
    await db.commit()

    loaded = await _get_owned_trip(trip.id, current_user.id, db, load_relations=True)
    return SavedTripDetail.model_validate(loaded)


@router.get("/{trip_id}", response_model=SavedTripDetail)
async def get_trip(
    trip_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SavedTripDetail:
    """Retrieve a saved trip with its conversation history and versions."""
    trip = await _get_owned_trip(trip_id, current_user.id, db, load_relations=True)
    return SavedTripDetail.model_validate(trip)


@router.patch("/{trip_id}", response_model=SavedTripDetail)
async def update_trip(
    trip_id: str,
    payload: UpdateTripRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SavedTripDetail:
    """Update trip title, status, or full itinerary plan."""
    trip = await _get_owned_trip(trip_id, current_user.id, db, load_relations=True)

    if payload.title is not None:
        trip.title = payload.title.strip()
    if payload.status is not None:
        trip.status = payload.status
    if payload.plan is not None:
        plan = payload.plan
        trip.itinerary_data = plan.model_dump()
        trip.origin = plan.intent.origin
        trip.destination = plan.intent.destination
        trip.duration_days = plan.intent.duration_days
        trip.budget_usd = plan.intent.budget_usd
        trip.travelers = plan.intent.travelers
        trip.travel_style = plan.intent.travel_style
        trip.interests = plan.intent.interests
        trip.data_source = plan.data_source

        max_ver = await db.execute(
            select(func.max(ItineraryVersion.version_number)).where(
                ItineraryVersion.trip_id == trip.id
            )
        )
        next_ver = (max_ver.scalar() or 0) + 1
        db.add(
            ItineraryVersion(
                trip_id=trip.id,
                version_number=next_ver,
                summary=payload.change_summary or "Manual itinerary update",
                itinerary_data=plan.model_dump(),
            )
        )

    await db.commit()
    loaded = await _get_owned_trip(trip.id, current_user.id, db, load_relations=True)
    return SavedTripDetail.model_validate(loaded)


@router.post("/{trip_id}/restore/{version_number}", response_model=SavedTripDetail)
async def restore_version(
    trip_id: str,
    version_number: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SavedTripDetail:
    """Restore a saved trip to an earlier itinerary version."""
    trip = await _get_owned_trip(trip_id, current_user.id, db)
    ver_res = await db.execute(
        select(ItineraryVersion).where(
            ItineraryVersion.trip_id == trip.id,
            ItineraryVersion.version_number == version_number,
        )
    )
    version = ver_res.scalar_one_or_none()
    if version is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Version {version_number} not found.",
        )

    restored_plan = TripPlanResponse.model_validate(version.itinerary_data)
    trip.itinerary_data = restored_plan.model_dump()
    trip.duration_days = restored_plan.intent.duration_days
    trip.budget_usd = restored_plan.intent.budget_usd

    max_ver = await db.execute(
        select(func.max(ItineraryVersion.version_number)).where(
            ItineraryVersion.trip_id == trip.id
        )
    )
    next_ver = (max_ver.scalar() or 0) + 1
    db.add(
        ItineraryVersion(
            trip_id=trip.id,
            version_number=next_ver,
            summary=f"Restored from v{version_number}",
            itinerary_data=restored_plan.model_dump(),
        )
    )
    db.add(
        TripMessage(
            trip_id=trip.id,
            role="system",
            content=f"Restored itinerary to version {version_number}.",
            changes_summary=[f"Restored snapshot v{version_number}"],
            data_source=restored_plan.data_source,
        )
    )
    await db.commit()

    loaded = await _get_owned_trip(trip.id, current_user.id, db, load_relations=True)
    return SavedTripDetail.model_validate(loaded)


@router.delete("/{trip_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_trip(
    trip_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Delete a saved trip permanently."""
    trip = await _get_owned_trip(trip_id, current_user.id, db)
    await db.delete(trip)
    await db.commit()
