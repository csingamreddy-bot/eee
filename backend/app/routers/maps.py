"""Direct Google Maps Platform & Demo geospatial utility endpoints."""

from fastapi import APIRouter

from app.schemas import (
    DirectionsRequest,
    GeocodeRequest,
    GeoPoint,
    PlaceRecommendation,
    PlaceSearchRequest,
    RouteSummary,
)
from app.services.maps_service import MapsService

router = APIRouter(prefix="/api/maps", tags=["Maps & Geospatial"])


@router.post("/geocode")
async def geocode_address(payload: GeocodeRequest) -> dict:
    """Geocode a place name or address."""
    maps = MapsService()
    point, source, warning = await maps.geocode(payload.query)
    return {
        "location": point.model_dump(),
        "data_source": source,
        "warning": warning,
    }


@router.post("/places")
async def search_places(payload: PlaceSearchRequest) -> dict:
    """Search for points of interest near optional coordinates."""
    maps = MapsService()
    near = (
        GeoPoint(lat=payload.near_lat, lng=payload.near_lng)
        if payload.near_lat is not None and payload.near_lng is not None
        else None
    )
    places, source, warning = await maps.search_places(
        query=payload.query,
        near=near,
        limit=payload.limit,
    )
    return {
        "places": [p.model_dump() for p in places],
        "data_source": source,
        "warning": warning,
    }


@router.post("/directions")
async def compute_directions(payload: DirectionsRequest) -> dict:
    """Compute road trip route, legs, distance, and polyline across waypoints."""
    maps = MapsService()
    route, warning = await maps.compute_route(payload.waypoints)
    return {
        "route": route.model_dump(),
        "data_source": route.data_source,
        "warning": warning,
    }
