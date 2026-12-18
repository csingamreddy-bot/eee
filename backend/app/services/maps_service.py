"""Google Maps Platform & Maps MCP integration with honest Demo Mode fallback."""

import logging
from typing import Any

import httpx

from app.config import Settings, get_settings
from app.schemas import GeoPoint, PlaceRecommendation, RouteLeg, RouteSummary
from app.services.cost_calculator import estimate_drive_minutes, estimate_road_km
from app.services.demo_catalog import get_demo_places_for_city, resolve_city_geopoint

logger = logging.getLogger(__name__)


def decode_google_polyline(encoded: str) -> list[list[float]]:
    """Decode an encoded Google Maps polyline string into [[lat, lng], ...] coordinates."""
    points: list[list[float]] = []
    index = 0
    lat = 0
    lng = 0
    length = len(encoded)

    while index < length:
        for is_lng in (False, True):
            shift = 0
            result = 0
            while index < length:
                b = ord(encoded[index]) - 63
                index += 1
                result |= (b & 0x1F) << shift
                shift += 5
                if b < 0x20:
                    break
            delta = ~(result >> 1) if (result & 1) else (result >> 1)
            if is_lng:
                lng += delta
            else:
                lat += delta
        points.append([round(lat / 1e5, 6), round(lng / 1e5, 6)])
    return points


def _interpolate_polyline(p1: GeoPoint, p2: GeoPoint, segments: int = 8) -> list[list[float]]:
    """Generate smooth intermediate coordinates between two points for Demo Mode maps."""
    coords: list[list[float]] = []
    for i in range(segments + 1):
        t = i / segments
        # Add subtle deterministic road curvature so routes look realistic instead of rigid lines
        curve = 0.0
        if 0 < i < segments:
            curve = (0.045 if (i % 2 == 0) else -0.025) * (1 - abs(2 * t - 1)) * abs(p2.lat - p1.lat + p2.lng - p1.lng) * 0.12
        lat = p1.lat + (p2.lat - p1.lat) * t + curve
        lng = p1.lng + (p2.lng - p1.lng) * t - curve * 0.6
        coords.append([round(lat, 5), round(lng, 5)])
    return coords


class MapsService:
    """Facade over Google Maps Platform APIs and deterministic Demo geo-services."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()

    @property
    def is_live(self) -> bool:
        return self.settings.maps_live_enabled

    async def geocode(self, query: str) -> tuple[GeoPoint, str, str | None]:
        """Geocode a city or address. Returns (GeoPoint, data_source, warning)."""
        if not self.is_live:
            return resolve_city_geopoint(query), "demo_mode", None

        url = "https://maps.googleapis.com/maps/api/geocode/json"
        params = {"address": query, "key": self.settings.effective_maps_key}
        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                resp = await client.get(url, params=params)
                resp.raise_for_status()
                payload = resp.json()
            if payload.get("status") == "OK" and payload.get("results"):
                first = payload["results"][0]
                loc = first["geometry"]["location"]
                return (
                    GeoPoint(
                        lat=float(loc["lat"]),
                        lng=float(loc["lng"]),
                        label=query.strip(),
                        formatted_address=first.get("formatted_address", query),
                    ),
                    "real_api",
                    None,
                )
            warn = f"Google Geocoding returned status={payload.get('status')} for '{query}'. Used Demo fallback."
            logger.warning(warn)
            return resolve_city_geopoint(query), "demo_mode", warn
        except Exception as exc:
            warn = f"Google Geocoding request failed ({exc}). Used Demo fallback."
            logger.warning(warn)
            return resolve_city_geopoint(query), "demo_mode", warn

    async def search_places(
        self,
        query: str,
        near: GeoPoint | None = None,
        interests: list[str] | None = None,
        limit: int = 6,
    ) -> tuple[list[PlaceRecommendation], str, str | None]:
        """Search places via Google Places Text Search API or Demo catalog."""
        if not self.is_live:
            places = get_demo_places_for_city(query, interests=interests)[:limit]
            return places, "demo_mode", None

        url = "https://places.googleapis.com/v1/places:searchText"
        headers = {
            "Content-Type": "application/json",
            "X-Goog-Api-Key": self.settings.effective_maps_key,
            "X-Goog-FieldMask": (
                "places.id,places.displayName,places.formattedAddress,"
                "places.location,places.rating,places.types,places.editorialSummary"
            ),
        }
        body: dict[str, Any] = {
            "textQuery": query,
            "maxResultCount": min(limit, 10),
        }
        if near is not None:
            body["locationBias"] = {
                "circle": {
                    "center": {"latitude": near.lat, "longitude": near.lng},
                    "radius": 35000.0,
                }
            }

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(url, headers=headers, json=body)
                resp.raise_for_status()
                payload = resp.json()

            raw_places = payload.get("places", [])
            if not raw_places:
                warn = f"Google Places returned 0 results for '{query}'. Used Demo fallback."
                return get_demo_places_for_city(query, interests=interests)[:limit], "demo_mode", warn

            results: list[PlaceRecommendation] = []
            for p in raw_places:
                loc = p.get("location", {})
                name = p.get("displayName", {}).get("text", "Point of Interest")
                types = p.get("types", [])
                category = self._map_google_type_to_category(types)
                summary = (
                    p.get("editorialSummary", {}).get("text")
                    or f"Recommended stop in {p.get('formattedAddress', query)}."
                )
                results.append(
                    PlaceRecommendation(
                        id=p.get("id", name.lower().replace(" ", "-")),
                        name=name,
                        category=category,
                        description=summary,
                        location=GeoPoint(
                            lat=float(loc.get("latitude", 0.0)),
                            lng=float(loc.get("longitude", 0.0)),
                            label=name,
                            formatted_address=p.get("formattedAddress", ""),
                        ),
                        rating=float(p.get("rating", 4.5)),
                        estimated_cost_usd=25.0 if category != "scenic" else 0.0,
                        recommended_duration_hours=1.5,
                        best_time_of_day="afternoon",
                        tags=[t.replace("_", " ") for t in types[:4]],
                        data_source="real_api",
                    )
                )
            return results[:limit], "real_api", None
        except Exception as exc:
            warn = f"Google Places API failed ({exc}). Used Demo fallback."
            logger.warning(warn)
            return get_demo_places_for_city(query, interests=interests)[:limit], "demo_mode", warn

    async def compute_route(
        self,
        waypoints: list[GeoPoint],
    ) -> tuple[RouteSummary, str | None]:
        """Compute driving route, legs, distance, duration, and polyline across waypoints."""
        if len(waypoints) < 2:
            origin = waypoints[0] if waypoints else GeoPoint(lat=0.0, lng=0.0, label="Origin")
            return (
                RouteSummary(
                    origin=origin,
                    destination=origin,
                    total_distance_km=0.0,
                    total_distance_miles=0.0,
                    total_drive_hours=0.0,
                    legs=[],
                    polyline_points=[[origin.lat, origin.lng]],
                    route_notes="Single-location itinerary.",
                    data_source="demo_mode",
                ),
                None,
            )

        if self.is_live:
            live_route, warn = await self._compute_live_routes_api(waypoints)
            if live_route is not None:
                return live_route, warn
            return self._compute_demo_route(waypoints), warn

        return self._compute_demo_route(waypoints), None

    async def _compute_live_routes_api(
        self,
        waypoints: list[GeoPoint],
    ) -> tuple[RouteSummary | None, str | None]:
        """Call Google Maps Routes API v2 computeRoutes endpoint."""
        url = "https://routes.googleapis.com/directions/v2:computeRoutes"
        headers = {
            "Content-Type": "application/json",
            "X-Goog-Api-Key": self.settings.effective_maps_key,
            "X-Goog-FieldMask": (
                "routes.duration,routes.distanceMeters,"
                "routes.polyline.encodedPolyline,"
                "routes.legs.distanceMeters,routes.legs.duration"
            ),
        }

        def _wp(pt: GeoPoint) -> dict:
            return {"location": {"latLng": {"latitude": pt.lat, "longitude": pt.lng}}}

        body: dict[str, Any] = {
            "origin": _wp(waypoints[0]),
            "destination": _wp(waypoints[-1]),
            "travelMode": "DRIVE",
            "routingPreference": "TRAFFIC_AWARE",
        }
        if len(waypoints) > 2:
            body["intermediates"] = [_wp(pt) for pt in waypoints[1:-1]]

        try:
            async with httpx.AsyncClient(timeout=18.0) as client:
                resp = await client.post(url, headers=headers, json=body)
                resp.raise_for_status()
                payload = resp.json()

            routes = payload.get("routes", [])
            if not routes:
                return None, "Google Routes API returned no route. Used Demo route estimator."

            route = routes[0]
            total_meters = float(route.get("distanceMeters", 0))
            total_seconds = self._parse_duration_seconds(route.get("duration", "0s"))
            encoded = route.get("polyline", {}).get("encodedPolyline", "")
            polyline_pts = decode_google_polyline(encoded) if encoded else [[p.lat, p.lng] for p in waypoints]

            raw_legs = route.get("legs", [])
            legs: list[RouteLeg] = []
            for idx in range(len(waypoints) - 1):
                leg_data = raw_legs[idx] if idx < len(raw_legs) else {}
                leg_km = round(float(leg_data.get("distanceMeters", 0)) / 1000.0, 2)
                leg_min = max(1, int(round(self._parse_duration_seconds(leg_data.get("duration", "0s")) / 60)))
                legs.append(
                    RouteLeg(
                        from_label=waypoints[idx].label or f"Stop {idx + 1}",
                        to_label=waypoints[idx + 1].label or f"Stop {idx + 2}",
                        distance_km=leg_km,
                        duration_minutes=leg_min,
                        polyline_points=[[waypoints[idx].lat, waypoints[idx].lng], [waypoints[idx + 1].lat, waypoints[idx + 1].lng]],
                    )
                )

            total_km = round(total_meters / 1000.0, 2)
            return (
                RouteSummary(
                    origin=waypoints[0],
                    destination=waypoints[-1],
                    total_distance_km=total_km,
                    total_distance_miles=round(total_km * 0.621371, 2),
                    total_drive_hours=round(total_seconds / 3600.0, 2),
                    legs=legs,
                    polyline_points=polyline_pts,
                    route_notes="Computed live via Google Maps Routes API v2.",
                    data_source="real_api",
                ),
                None,
            )
        except Exception as exc:
            warn = f"Google Routes API failed ({exc}). Used Demo route estimator."
            logger.warning(warn)
            return None, warn

    def _compute_demo_route(self, waypoints: list[GeoPoint]) -> RouteSummary:
        """Compute realistic Haversine-scaled road route for Demo Mode."""
        legs: list[RouteLeg] = []
        full_polyline: list[list[float]] = []
        total_km = 0.0
        total_min = 0

        for idx in range(len(waypoints) - 1):
            p1, p2 = waypoints[idx], waypoints[idx + 1]
            dist_km = estimate_road_km(p1, p2)
            dur_min = estimate_drive_minutes(dist_km)
            seg_poly = _interpolate_polyline(p1, p2, segments=6)
            if full_polyline and seg_poly:
                full_polyline.extend(seg_poly[1:])
            else:
                full_polyline.extend(seg_poly)

            total_km += dist_km
            total_min += dur_min
            legs.append(
                RouteLeg(
                    from_label=p1.label or f"Stop {idx + 1}",
                    to_label=p2.label or f"Stop {idx + 2}",
                    distance_km=round(dist_km, 2),
                    duration_minutes=dur_min,
                    polyline_points=seg_poly,
                )
            )

        total_km = round(total_km, 2)
        return RouteSummary(
            origin=waypoints[0],
            destination=waypoints[-1],
            total_distance_km=total_km,
            total_distance_miles=round(total_km * 0.621371, 2),
            total_drive_hours=round(total_min / 60.0, 2),
            legs=legs,
            polyline_points=full_polyline,
            route_notes="Demo Mode route calculated via Haversine road-curvature estimator (1.24x winding factor).",
            data_source="demo_mode",
        )

    @staticmethod
    def _parse_duration_seconds(duration_str: str) -> int:
        if isinstance(duration_str, str) and duration_str.endswith("s"):
            try:
                return int(float(duration_str[:-1]))
            except ValueError:
                return 0
        return 0

    @staticmethod
    def _map_google_type_to_category(types: list[str]) -> str:
        tset = set(types)
        if tset & {"restaurant", "cafe", "bakery", "bar", "food"}:
            return "food"
        if tset & {"museum", "art_gallery", "church", "hindu_temple", "historical_landmark"}:
            return "culture"
        if tset & {"national_park", "park", "hiking_area", "beach", "campground"}:
            return "adventure"
        if tset & {"lodging", "hotel", "resort_hotel"}:
            return "lodging"
        if tset & {"natural_feature", "scenic_spot", "tourist_attraction"}:
            return "scenic"
        return "landmark"


def build_maps_mcp_toolset(settings: Settings | None = None) -> Any | None:
    """Create a Google ADK MCPToolset connected to Google Maps MCP when configured.

    Supports:
    - Remote Google Maps Grounding Lite MCP (`https://mapstools.googleapis.com/mcp`)
    - Local stdio MCP server (`npx -y @modelcontextprotocol/server-google-maps`)
    Returns None gracefully if Maps key is absent or MCP dependencies are unavailable.
    """
    cfg = settings or get_settings()
    if not cfg.maps_live_enabled or cfg.maps_mcp_mode == "disabled":
        return None

    try:
        from google.adk.tools.mcp_tool.mcp_toolset import MCPToolset
    except Exception as exc:
        logger.info("Google ADK MCPToolset not available: %s", exc)
        return None

    mode = cfg.maps_mcp_mode
    if mode in ("auto", "remote"):
        try:
            from google.adk.tools.mcp_tool.mcp_session_manager import (
                StreamableHTTPConnectionParams,
            )

            return MCPToolset(
                connection_params=StreamableHTTPConnectionParams(
                    url=cfg.maps_mcp_remote_url,
                    headers={"X-Goog-Api-Key": cfg.effective_maps_key},
                )
            )
        except Exception as exc:
            logger.info("Remote Maps MCP setup skipped (%s); trying stdio fallback.", exc)
            if mode == "remote":
                return None

    if mode in ("auto", "stdio"):
        try:
            from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
            from mcp import StdioServerParameters

            return MCPToolset(
                connection_params=StdioConnectionParams(
                    server_params=StdioServerParameters(
                        command="npx.cmd",
                        args=["-y", "@modelcontextprotocol/server-google-maps"],
                        env={"GOOGLE_MAPS_API_KEY": cfg.effective_maps_key},
                    ),
                    timeout=15.0,
                )
            )
        except Exception as exc:
            logger.info("Stdio Maps MCP setup skipped: %s", exc)

    return None
