"""Authentication and user preferences endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import create_access_token, get_current_user, hash_password, verify_password
from app.database import get_db
from app.models import ItineraryVersion, Trip, TripMessage, User
from app.schemas import (
    LoginRequest,
    PlanTripRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
    UserPreferences,
)
from app.services.adk_agents import TravelAgentOrchestrator

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    """Register a new user account."""
    existing = await db.execute(select(User).where(User.email == payload.email.lower()))
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    token = create_access_token(user.id, user.email)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    """Authenticate with email and password."""
    result = await db.execute(select(User).where(User.email == payload.email.lower()))
    user = result.scalar_one_or_none()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token = create_access_token(user.id, user.email)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/demo-login", response_model=TokenResponse)
async def demo_login(db: AsyncSession = Depends(get_db)) -> TokenResponse:
    """Sign into the pre-configured Demo Explorer account with sample trips."""
    demo_email = "demo@mapsai.dev"
    result = await db.execute(select(User).where(User.email == demo_email))
    user = result.scalar_one_or_none()

    if user is None:
        user = User(
            email=demo_email,
            full_name="Demo Explorer",
            password_hash=hash_password("DemoMapsAI2026!"),
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)

        # Seed one authentic demo saved trip using the planner engine
        orchestrator = TravelAgentOrchestrator()
        plan = await orchestrator.plan_trip(
            PlanTripRequest(
                prompt="4-day coastal road trip from San Francisco to Santa Barbara with scenic viewpoints and seafood on a $1600 budget"
            )
        )
        trip = Trip(
            user_id=user.id,
            title=plan.title,
            natural_query=plan.natural_query,
            origin=plan.intent.origin,
            destination=plan.intent.destination,
            duration_days=plan.intent.duration_days,
            budget_usd=plan.intent.budget_usd,
            travelers=plan.intent.travelers,
            travel_style=plan.intent.travel_style,
            interests=plan.intent.interests,
            status="planned",
            data_source=plan.data_source,
            itinerary_data=plan.model_dump(),
        )
        db.add(trip)
        await db.flush()
        db.add(
            ItineraryVersion(
                trip_id=trip.id,
                version_number=1,
                summary="Initial generated itinerary",
                itinerary_data=plan.model_dump(),
            )
        )
        db.add(
            TripMessage(
                trip_id=trip.id,
                role="assistant",
                content="Welcome! Your Pacific Coast itinerary is ready. Ask me to adjust days, budget, or add scenic stops.",
                changes_summary=[],
                data_source=plan.data_source,
            )
        )
        await db.commit()

    token = create_access_token(user.id, user.email)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
async def get_me(current_user: User = Depends(get_current_user)) -> UserOut:
    """Return the currently authenticated user's profile."""
    return UserOut.model_validate(current_user)


@router.patch("/preferences", response_model=UserOut)
async def update_preferences(
    prefs: UserPreferences,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserOut:
    """Update travel and vehicle fuel preferences."""
    current_user.preferences = prefs.model_dump()
    await db.commit()
    await db.refresh(current_user)
    return UserOut.model_validate(current_user)
