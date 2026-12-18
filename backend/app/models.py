"""SQLAlchemy ORM models for users, saved trips, versions, and chat history."""

from datetime import datetime, timezone
import uuid

from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    preferences: Mapped[dict] = mapped_column(
        JSON,
        default=lambda: {
            "currency": "USD",
            "pace": "balanced",
            "vehicle_type": "midsize_suv",
            "fuel_mpg": 28,
        },
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    trips: Mapped[list["Trip"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class Trip(Base):
    __tablename__ = "trips"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    natural_query: Mapped[str] = mapped_column(Text, nullable=False)
    origin: Mapped[str] = mapped_column(String(160), nullable=False)
    destination: Mapped[str] = mapped_column(String(160), nullable=False)
    duration_days: Mapped[int] = mapped_column(Integer, nullable=False)
    budget_usd: Mapped[float] = mapped_column(Float, nullable=False)
    travelers: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    travel_style: Mapped[str] = mapped_column(String(64), default="road_trip", nullable=False)
    interests: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="planned", nullable=False)
    data_source: Mapped[str] = mapped_column(String(32), default="demo_mode", nullable=False)
    itinerary_data: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="trips")
    messages: Mapped[list["TripMessage"]] = relationship(
        back_populates="trip",
        cascade="all, delete-orphan",
        order_by="TripMessage.created_at",
    )
    versions: Mapped[list["ItineraryVersion"]] = relationship(
        back_populates="trip",
        cascade="all, delete-orphan",
        order_by="ItineraryVersion.version_number.desc()",
    )


class TripMessage(Base):
    __tablename__ = "trip_messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    trip_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("trips.id", ondelete="CASCADE"), index=True, nullable=False
    )
    role: Mapped[str] = mapped_column(String(24), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    changes_summary: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    data_source: Mapped[str] = mapped_column(String(32), default="demo_mode", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    trip: Mapped["Trip"] = relationship(back_populates="messages")


class ItineraryVersion(Base):
    __tablename__ = "itinerary_versions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    trip_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("trips.id", ondelete="CASCADE"), index=True, nullable=False
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    summary: Mapped[str] = mapped_column(String(255), nullable=False)
    itinerary_data: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    trip: Mapped["Trip"] = relationship(back_populates="versions")
