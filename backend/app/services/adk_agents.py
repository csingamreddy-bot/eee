"""Google ADK multi-agent travel planning & conversational editing engine.

Uses `google.adk` (`LlmAgent`, `Runner`, `InMemorySessionService`) + Google Maps
MCP / APIs when `GOOGLE_API_KEY` is configured, and falls back transparently to
the deterministic multi-agent Demo Engine when API keys are unavailable.
"""

from copy import deepcopy
import json
import logging
import os
import re
import time
from typing import Any

from app.config import Settings, get_settings
from app.schemas import (
    AgentTraceStep,
    DayPlan,
    GeoPoint,
    ModifyItineraryRequest,
    ModifyItineraryResponse,
    PlaceRecommendation,
    PlanTripRequest,
    StopItem,
    StructuredTripIntent,
    TripPlanResponse,
)
from app.services.cost_calculator import (
    calculate_trip_costs,
    estimate_drive_minutes,
    estimate_road_km,
)
from app.services.demo_catalog import get_corridor_cities
from app.services.maps_service import MapsService, build_maps_mcp_toolset

logger = logging.getLogger(__name__)

KNOWN_INTEREST_KEYWORDS: dict[str, list[str]] = {
    "scenic": ["scenic", "view", "coast", "coastal", "bridge", "waterfall", "overlook", "foliage", "nature"],
    "food": ["food", "foodie", "seafood", "culinary", "dining", "restaurant", "street food", "coffee", "wine"],
    "adventure": ["adventure", "hiking", "hike", "trail", "kayak", "national park", "outdoors", "camping"],
    "culture": ["culture", "cultural", "history", "historic", "museum", "temple", "architecture", "art"],
    "photography": ["photo", "photography", "sunset", "sunrise", "instagram"],
    "relaxation": ["relax", "relaxed", "beach", "spa", "slow"],
}


def _extract_json_block(text: str) -> dict[str, Any] | None:
    """Extract a JSON object from LLM text (raw or fenced ```json blocks)."""
    if not text:
        return None
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    candidate = fenced.group(1) if fenced else text.strip()
    start = candidate.find("{")
    end = candidate.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    try:
        return json.loads(candidate[start : end + 1])
    except json.JSONDecodeError:
        return None


def parse_natural_language_intent(req: PlanTripRequest) -> StructuredTripIntent:
    """Parse free-form travel requests into structured intent parameters."""
    prompt = req.prompt.strip()
    lower = prompt.lower()

    # Duration extraction: "5-day", "5 days", "weekend", "week"
    duration_days = 4
    day_match = re.search(r"(\d{1,2})\s*[-\s]?(?:day|days|night|nights)\b", lower)
    if day_match:
        duration_days = max(1, min(21, int(day_match.group(1))))
    elif "weekend" in lower:
        duration_days = 3
    elif "week" in lower:
        duration_days = 7

    # Budget extraction: "$1,800", "1800 usd", "budget of 2500"
    budget_usd = 1600.0
    budget_match = re.search(
        r"(?:\$\s*([\d,]+(?:\.\d+)?))|(?:([\d,]+(?:\.\d+)?)\s*(?:usd|dollars))|(?:budget\s*(?:of|under|around)?\s*\$?\s*([\d,]+))",
        lower,
    )
    if budget_match:
        raw_num = next((g for g in budget_match.groups() if g), None)
        if raw_num:
            try:
                budget_usd = max(150.0, min(100000.0, float(raw_num.replace(",", ""))))
            except ValueError:
                pass
    elif "luxury" in lower or "5-star" in lower:
        budget_usd = 4200.0
    elif "cheap" in lower or "shoestring" in lower or "budget" in lower:
        budget_usd = max(450.0, duration_days * 175.0)
    else:
        budget_usd = max(600.0, duration_days * 350.0)

    # Travelers
    travelers = 2
    if "solo" in lower or "by myself" in lower:
        travelers = 1
    else:
        trav_match = re.search(r"(\d{1,2})\s*(?:people|persons|travelers|friends|adults|guests)", lower)
        if trav_match:
            travelers = max(1, min(20, int(trav_match.group(1))))
        elif "family" in lower:
            travelers = 4

    # Pace & style
    pace: str = "balanced"
    if any(w in lower for w in ("relaxed", "slow", "chill", "easy")):
        pace = "relaxed"
    elif any(w in lower for w in ("packed", "fast", "intense", "everything")):
        pace = "packed"

    travel_style: str = "road_trip"
    if "luxury" in lower:
        travel_style = "luxury"
    elif "budget" in lower or "cheap" in lower:
        travel_style = "budget"
    elif "food" in lower or "culinary" in lower or "seafood" in lower:
        travel_style = "foodie"
    elif "adventure" in lower or "hik" in lower:
        travel_style = "adventure"
    elif "cultur" in lower or "histor" in lower or "heritage" in lower:
        travel_style = "cultural"
    elif "scenic" in lower or "coast" in lower or "foliage" in lower:
        travel_style = "scenic"

    # Interests
    interests: list[str] = []
    for interest_name, keywords in KNOWN_INTEREST_KEYWORDS.items():
        if any(kw in lower for kw in keywords):
            interests.append(interest_name)
    if not interests:
        interests = ["scenic", "food", "culture"]

    # Origin & Destination extraction
    origin = "San Francisco"
    destination = "San Diego"

    from_to = re.search(
        r"\bfrom\s+([A-Za-z][A-Za-z\s\.\-]{1,35}?)\s+(?:to|->|towards)\s+([A-Za-z][A-Za-z\s\.\-]{1,35}?)(?=\s+(?:on|with|for|under|around|in|via|during|\d|$)|[,\.]|$)",
        prompt,
        re.IGNORECASE,
    )
    arrow_pair = re.search(
        r"([A-Za-z][A-Za-z\s\.\-]{1,32}?)\s*(?:->|to)\s*([A-Za-z][A-Za-z\s\.\-]{1,32}?)(?=\s+(?:road|trip|on|with|for|under|in|\d|$)|[,\.]|$)",
        prompt,
        re.IGNORECASE,
    )
    in_city = re.search(
        r"\b(?:in|around|exploring|visit(?:ing)?)\s+([A-Za-z][A-Za-z\s\.\-]{2,32}?)(?=\s+(?:on|with|for|under|around|\d|$)|[,\.]|$)",
        prompt,
        re.IGNORECASE,
    )

    if from_to:
        origin = from_to.group(1).strip(" ,.")
        destination = from_to.group(2).strip(" ,.")
    elif arrow_pair and not arrow_pair.group(1).lower().startswith(("plan", "build", "create", "want", "looking")):
        origin = arrow_pair.group(1).strip(" ,.")
        destination = arrow_pair.group(2).strip(" ,.")
    elif in_city:
        candidate = in_city.group(1).strip(" ,.")
        if "golden triangle" in lower:
            origin = "New Delhi"
            destination = "Jaipur"
        else:
            origin = candidate
            destination = candidate
    elif "golden triangle" in lower:
        origin = "New Delhi"
        destination = "Jaipur"
    elif "pacific coast" in lower or "highway 1" in lower:
        origin = "San Francisco"
        destination = "San Diego"
    elif "grand canyon" in lower:
        origin = "Las Vegas"
        destination = "Grand Canyon"

    # Apply explicit structured UI overrides when provided
    if req.origin_override and req.origin_override.strip():
        origin = req.origin_override.strip()
    if req.destination_override and req.destination_override.strip():
        destination = req.destination_override.strip()
    if req.duration_days_override:
        duration_days = req.duration_days_override
    if req.budget_usd_override:
        budget_usd = req.budget_usd_override
    if req.travelers_override:
        travelers = req.travelers_override
    if req.interests_override:
        interests = req.interests_override
    if req.pace_override:
        pace = req.pace_override

    return StructuredTripIntent(
        origin=origin,
        destination=destination,
        duration_days=duration_days,
        budget_usd=round(budget_usd, 2),
        travelers=travelers,
        travel_style=travel_style,  # type: ignore[arg-type]
        interests=interests,
        pace=pace,  # type: ignore[arg-type]
    )


class TravelAgentOrchestrator:
    """Coordinates Google ADK agents (live mode) and deterministic Demo agents."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()
        self.maps = MapsService(self.settings)

    @property
    def ai_live_enabled(self) -> bool:
        return self.settings.ai_live_enabled

    async def plan_trip(self, req: PlanTripRequest, fuel_mpg: float = 28.0) -> TripPlanResponse:
        """Generate a complete itinerary, route, cost breakdown, and agent trace."""
        warnings: list[str] = []
        trace: list[AgentTraceStep] = []

        # Step 1: Intent Parsing (ADK if live, else deterministic NLP parser)
        t0 = time.perf_counter()
        intent = parse_natural_language_intent(req)
        if self.ai_live_enabled:
            adk_intent, adk_warn = await self._run_adk_intent_agent(req)
            if adk_intent is not None:
                # Re-apply explicit overrides on top of ADK output
                if req.origin_override:
                    adk_intent.origin = req.origin_override.strip()
                if req.destination_override:
                    adk_intent.destination = req.destination_override.strip()
                if req.duration_days_override:
                    adk_intent.duration_days = req.duration_days_override
                if req.budget_usd_override:
                    adk_intent.budget_usd = req.budget_usd_override
                if req.travelers_override:
                    adk_intent.travelers = req.travelers_override
                if req.interests_override:
                    adk_intent.interests = req.interests_override
                if req.pace_override:
                    adk_intent.pace = req.pace_override
                intent = adk_intent
                trace.append(
                    AgentTraceStep(
                        agent_name="IntentParserAgent",
                        role="Natural Language Travel Intent Extractor",
                        status="completed",
                        engine="google_adk",
                        summary=f"Extracted {intent.duration_days}-day {intent.travel_style} from {intent.origin} to {intent.destination} (${intent.budget_usd:,.0f}).",
                        latency_ms=int((time.perf_counter() - t0) * 1000),
                    )
                )
            else:
                if adk_warn:
                    warnings.append(adk_warn)
                trace.append(
                    AgentTraceStep(
                        agent_name="IntentParserAgent",
                        role="Natural Language Travel Intent Extractor",
                        status="fallback",
                        engine="demo_engine",
                        summary=f"Fallback NLP parsed {intent.origin} -> {intent.destination} ({intent.duration_days} days).",
                        latency_ms=int((time.perf_counter() - t0) * 1000),
                    )
                )
        else:
            trace.append(
                AgentTraceStep(
                    agent_name="IntentParserAgent",
                    role="Natural Language Travel Intent Extractor",
                    status="completed",
                    engine="demo_engine",
                    summary=f"Parsed {intent.duration_days}-day trip from {intent.origin} to {intent.destination} (${intent.budget_usd:,.0f}, interests: {', '.join(intent.interests)}).",
                    latency_ms=int((time.perf_counter() - t0) * 1000),
                )
            )

        # Step 2: Geo-discovery & Destination Recommendations via Maps / Maps MCP
        t1 = time.perf_counter()
        corridor_cities = get_corridor_cities(intent.origin, intent.destination, intent.duration_days)
        city_points: list[GeoPoint] = []
        recommendations: list[PlaceRecommendation] = []
        city_places_map: dict[str, list[PlaceRecommendation]] = {}
        maps_source_used = "demo_mode"

        for city in corridor_cities:
            pt, geo_src, geo_warn = await self.maps.geocode(city)
            if geo_warn:
                warnings.append(geo_warn)
            if geo_src == "real_api":
                maps_source_used = "real_api"
            city_points.append(pt)

            query_str = f"top {' '.join(intent.interests[:2])} attractions in {city}" if self.maps.is_live else city
            places, p_src, p_warn = await self.maps.search_places(
                query=query_str,
                near=pt,
                interests=intent.interests,
                limit=4,
            )
            if p_warn:
                warnings.append(p_warn)
            if p_src == "real_api":
                maps_source_used = "real_api"
            city_places_map[city] = places
            recommendations.extend(places[:2])

        maps_engine = "google_maps_api" if maps_source_used == "real_api" else "demo_engine"
        trace.append(
            AgentTraceStep(
                agent_name="DestinationRecommenderAgent",
                role="Corridor & POI Geo-Discovery",
                status="completed",
                engine=maps_engine,
                summary=f"Mapped {len(corridor_cities)} corridor hubs and discovered {len(recommendations)} recommended destinations.",
                latency_ms=int((time.perf_counter() - t1) * 1000),
            )
        )

        # Step 3: Day-Wise Itinerary Synthesis (ADK Agent with Maps MCP/tools or Demo Architect)
        t2 = time.perf_counter()
        days: list[DayPlan] | None = None
        highlights: list[str] = []

        if self.ai_live_enabled:
            adk_days, adk_highlights, plan_warn = await self._run_adk_itinerary_agent(
                intent=intent,
                corridor_cities=corridor_cities,
                city_places_map=city_places_map,
            )
            if adk_days:
                days = adk_days
                highlights = adk_highlights
                trace.append(
                    AgentTraceStep(
                        agent_name="ItineraryArchitectAgent",
                        role="Day-Wise Schedule & Experience Planner",
                        status="completed",
                        engine="google_adk",
                        summary=f"Synthesized {len(days)}-day personalized itinerary via Google ADK + Maps tools.",
                        latency_ms=int((time.perf_counter() - t2) * 1000),
                    )
                )
            elif plan_warn:
                warnings.append(plan_warn)

        if not days:
            days, highlights = self._build_demo_day_plans(
                intent=intent,
                corridor_cities=corridor_cities,
                city_places_map=city_places_map,
            )
            trace.append(
                AgentTraceStep(
                    agent_name="ItineraryArchitectAgent",
                    role="Day-Wise Schedule & Experience Planner",
                    status="fallback" if self.ai_live_enabled else "completed",
                    engine="demo_engine",
                    summary=f"Constructed {len(days)}-day balanced itinerary across {', '.join(corridor_cities)}.",
                    latency_ms=int((time.perf_counter() - t2) * 1000),
                )
            )

        # Step 4: Route Optimization & Cost Breakdown
        t3 = time.perf_counter()
        all_waypoints: list[GeoPoint] = []
        for day in days:
            for stop in day.stops:
                all_waypoints.append(stop.location)
        if not all_waypoints:
            all_waypoints = city_points

        route, route_warn = await self.maps.compute_route(all_waypoints)
        if route_warn:
            warnings.append(route_warn)

        # Annotate per-stop and per-day distance/drive times consistently
        self._annotate_day_metrics(days)
        costs = calculate_trip_costs(
            intent=intent,
            days=days,
            total_distance_km=route.total_distance_km,
            fuel_mpg=fuel_mpg,
        )

        trace.append(
            AgentTraceStep(
                agent_name="RouteAndBudgetAgent",
                role="Distance, Drive-Time & Budget Optimizer",
                status="completed",
                engine="google_maps_api" if route.data_source == "real_api" else "demo_engine",
                summary=f"Computed {route.total_distance_km:.0f} km ({route.total_drive_hours:.1f} hrs) route and ${costs.total_estimated_usd:,.0f} cost estimate.",
                latency_ms=int((time.perf_counter() - t3) * 1000),
            )
        )

        is_any_real = self.ai_live_enabled or maps_source_used == "real_api" or route.data_source == "real_api"
        data_source = "real_api" if (self.ai_live_enabled and maps_source_used == "real_api") else "demo_mode"
        if data_source == "real_api":
            source_label = "Live Google ADK + Google Maps Platform"
        elif is_any_real:
            source_label = "Hybrid Mode (Partial Live API + Demo Fallback)"
        else:
            source_label = "Demo Mode (Curated Dataset & Deterministic Agents — Configure API Keys for Live Mode)"

        title = (
            f"{intent.duration_days}-Day {intent.origin} to {intent.destination} Road Trip"
            if intent.origin.lower() != intent.destination.lower()
            else f"{intent.duration_days}-Day {intent.destination} Explorer"
        )

        # Deduplicate warnings while preserving order
        unique_warnings = list(dict.fromkeys(warnings))

        return TripPlanResponse(
            title=title,
            natural_query=req.prompt,
            data_source=data_source,
            source_label=source_label,
            warnings=unique_warnings,
            intent=intent,
            recommended_destinations=recommendations[:8],
            days=days,
            route=route,
            costs=costs,
            agent_trace=trace,
            highlights=highlights,
        )

    async def modify_itinerary(self, req: ModifyItineraryRequest, fuel_mpg: float = 28.0) -> ModifyItineraryResponse:
        """Modify an existing itinerary via conversational AI (ADK live or Demo modifier)."""
        if self.ai_live_enabled:
            live_resp = await self._run_adk_modifier_agent(req, fuel_mpg=fuel_mpg)
            if live_resp is not None:
                return live_resp

        return await self._modify_itinerary_demo(req, fuel_mpg=fuel_mpg)

    # -----------------------------------------------------------------------
    # Real Google ADK Agent Runners
    # -----------------------------------------------------------------------

    async def _invoke_adk_agent(
        self,
        agent_name: str,
        instruction: str,
        prompt: str,
        tools: list[Any] | None = None,
    ) -> tuple[str | None, str | None]:
        """Run a Google ADK LlmAgent cleanly and return (response_text, warning)."""
        try:
            from google.adk.agents.llm_agent import LlmAgent
            from google.adk.runners import Runner
            from google.adk.sessions import InMemorySessionService
            from google.genai import types
        except Exception as exc:
            return None, f"Google ADK runtime unavailable ({exc}). Using Demo Engine."

        os.environ.setdefault("GOOGLE_API_KEY", self.settings.effective_gemini_key)

        try:
            agent = LlmAgent(
                model=self.settings.gemini_model,
                name=agent_name,
                instruction=instruction,
                tools=tools or [],
            )
            session_service = InMemorySessionService()
            app_name = "google_maps_ai"
            user_id = "planner_user"
            session_id = f"sess_{agent_name}_{int(time.time() * 1000)}"
            await session_service.create_session(app_name=app_name, user_id=user_id, session_id=session_id)

            runner = Runner(agent=agent, app_name=app_name, session_service=session_service)
            content = types.Content(role="user", parts=[types.Part(text=prompt)])

            chunks: list[str] = []
            async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
                if getattr(event, "content", None) and getattr(event.content, "parts", None):
                    for part in event.content.parts:
                        if getattr(part, "text", None):
                            chunks.append(part.text)
            final_text = "\n".join(chunks).strip()
            if not final_text:
                return None, f"ADK agent '{agent_name}' returned empty output. Used Demo fallback."
            return final_text, None
        except Exception as exc:
            logger.warning("ADK agent '%s' failed: %s", agent_name, exc)
            return None, f"ADK agent '{agent_name}' failed ({exc}). Used Demo fallback."

    async def _run_adk_intent_agent(
        self, req: PlanTripRequest
    ) -> tuple[StructuredTripIntent | None, str | None]:
        instruction = (
            "You are the IntentParserAgent for Google Maps AI. "
            "Parse the user's travel request and respond ONLY with a JSON object matching: "
            '{"origin": str, "destination": str, "duration_days": int (1-21), '
            '"budget_usd": number, "travelers": int, '
            '"travel_style": "road_trip"|"scenic"|"foodie"|"adventure"|"cultural"|"budget"|"luxury", '
            '"interests": [str], "pace": "relaxed"|"balanced"|"packed"}.'
        )
        text, warn = await self._invoke_adk_agent("intent_parser_agent", instruction, req.prompt)
        if not text:
            return None, warn
        data = _extract_json_block(text)
        if not data:
            return None, "ADK IntentParserAgent did not return valid JSON. Used Demo NLP fallback."
        try:
            return StructuredTripIntent.model_validate(data), None
        except Exception as exc:
            return None, f"ADK intent validation error ({exc}). Used Demo NLP fallback."

    async def _run_adk_itinerary_agent(
        self,
        intent: StructuredTripIntent,
        corridor_cities: list[str],
        city_places_map: dict[str, list[PlaceRecommendation]],
    ) -> tuple[list[DayPlan] | None, list[str], str | None]:
        tools: list[Any] = []
        mcp_toolset = build_maps_mcp_toolset(self.settings)
        if mcp_toolset is not None:
            tools.append(mcp_toolset)

        # Also provide lightweight JSON context of discovered POIs with exact coordinates
        places_context = {
            city: [
                {
                    "name": p.name,
                    "category": p.category,
                    "lat": p.location.lat,
                    "lng": p.location.lng,
                    "description": p.description,
                    "estimated_cost_usd": p.estimated_cost_usd,
                    "hours": p.recommended_duration_hours,
                }
                for p in plist
            ]
            for city, plist in city_places_map.items()
        }

        instruction = (
            "You are the ItineraryArchitectAgent for Google Maps AI. "
            "Build a realistic, geographically ordered day-wise road trip itinerary. "
            "Respond ONLY with JSON matching: "
            '{"highlights": [str], "days": [{"day_number": int, "title": str, "summary": str, '
            '"overnight_city": str, "stops": [{"name": str, "category": "scenic"|"food"|"culture"|"adventure"|"lodging"|"landmark"|"transit"|"shopping", '
            '"time_slot": str, "duration_hours": number, "description": str, "address": str, '
            '"lat": number, "lng": number, "estimated_cost_usd": number, "travel_notes": str}]}]}. '
            "Use accurate lat/lng coordinates from the provided places or Maps MCP tools."
        )
        prompt = (
            f"Intent: {intent.model_dump_json()}\n"
            f"Corridor Hubs: {corridor_cities}\n"
            f"Discovered Places: {json.dumps(places_context)}"
        )
        text, warn = await self._invoke_adk_agent("itinerary_architect_agent", instruction, prompt, tools=tools)
        if not text:
            return None, [], warn

        data = _extract_json_block(text)
        if not data or "days" not in data:
            return None, [], "ADK ItineraryArchitectAgent returned unparseable output. Used Demo builder."

        try:
            built_days: list[DayPlan] = []
            for d_idx, raw_day in enumerate(data["days"], start=1):
                stops: list[StopItem] = []
                for s_idx, raw_stop in enumerate(raw_day.get("stops", []), start=1):
                    lat = float(raw_stop.get("lat", 0.0))
                    lng = float(raw_stop.get("lng", 0.0))
                    stops.append(
                        StopItem(
                            id=f"d{d_idx}-s{s_idx}",
                            day_number=d_idx,
                            order_index=s_idx,
                            name=str(raw_stop.get("name", f"Stop {s_idx}")),
                            category=raw_stop.get("category", "landmark"),
                            time_slot=str(raw_stop.get("time_slot", "10:00 AM")),
                            duration_hours=float(raw_stop.get("duration_hours", 1.5)),
                            description=str(raw_stop.get("description", "")),
                            address=str(raw_stop.get("address", "")),
                            location=GeoPoint(
                                lat=lat,
                                lng=lng,
                                label=str(raw_stop.get("name", "")),
                                formatted_address=str(raw_stop.get("address", "")),
                            ),
                            estimated_cost_usd=float(raw_stop.get("estimated_cost_usd", 0.0)),
                            travel_notes=str(raw_stop.get("travel_notes", "")),
                        )
                    )
                built_days.append(
                    DayPlan(
                        day_number=d_idx,
                        title=str(raw_day.get("title", f"Day {d_idx}")),
                        summary=str(raw_day.get("summary", "")),
                        overnight_city=str(raw_day.get("overnight_city", intent.destination)),
                        stops=stops,
                    )
                )
            highlights = [str(h) for h in data.get("highlights", [])][:5]
            return built_days, highlights, None
        except Exception as exc:
            return None, [], f"Failed to validate ADK itinerary ({exc}). Used Demo builder."

    async def _run_adk_modifier_agent(
        self, req: ModifyItineraryRequest, fuel_mpg: float
    ) -> ModifyItineraryResponse | None:
        tools: list[Any] = []
        mcp_toolset = build_maps_mcp_toolset(self.settings)
        if mcp_toolset is not None:
            tools.append(mcp_toolset)

        instruction = (
            "You are the ItineraryModifierAgent for Google Maps AI. "
            "Update the provided trip itinerary according to the user's conversational instruction. "
            "Preserve valid coordinates and structure. Respond ONLY with JSON: "
            '{"assistant_reply": str, "changes_applied": [str], "days": [...same schema as current_plan.days...]}.'
        )
        prompt = (
            f"User Instruction: {req.instruction}\n"
            f"Current Intent: {req.current_plan.intent.model_dump_json()}\n"
            f"Current Days: {json.dumps([d.model_dump() for d in req.current_plan.days])}"
        )
        text, _ = await self._invoke_adk_agent("itinerary_modifier_agent", instruction, prompt, tools=tools)
        if not text:
            return None
        data = _extract_json_block(text)
        if not data or "days" not in data:
            return None
        try:
            updated_plan = req.current_plan.model_copy(deep=True)
            updated_days = [DayPlan.model_validate(d) for d in data["days"]]
            self._annotate_day_metrics(updated_days)
            updated_plan.days = updated_days
            waypoints = [s.location for d in updated_days for s in d.stops]
            route, _ = await self.maps.compute_route(waypoints)
            updated_plan.route = route
            updated_plan.costs = calculate_trip_costs(
                intent=updated_plan.intent,
                days=updated_days,
                total_distance_km=route.total_distance_km,
                fuel_mpg=fuel_mpg,
            )
            return ModifyItineraryResponse(
                assistant_reply=str(data.get("assistant_reply", "Updated your itinerary.")),
                changes_applied=[str(c) for c in data.get("changes_applied", [])],
                updated_plan=updated_plan,
                data_source="real_api",
            )
        except Exception as exc:
            logger.warning("ADK modifier validation failed: %s", exc)
            return None

    # -----------------------------------------------------------------------
    # Deterministic Demo Mode Builders & Modifiers
    # -----------------------------------------------------------------------

    def _build_demo_day_plans(
        self,
        intent: StructuredTripIntent,
        corridor_cities: list[str],
        city_places_map: dict[str, list[PlaceRecommendation]],
    ) -> tuple[list[DayPlan], list[str]]:
        """Build balanced day-by-day plans from corridor cities and discovered POIs."""
        days: list[DayPlan] = []
        time_slots = ["09:00 AM", "12:30 PM", "03:30 PM", "06:30 PM"]
        stops_per_day = 2 if intent.pace == "relaxed" else (4 if intent.pace == "packed" else 3)

        num_cities = max(1, len(corridor_cities))
        for day_idx in range(1, intent.duration_days + 1):
            # Map day_idx smoothly across corridor_cities
            city_pos = min(
                num_cities - 1,
                int((day_idx - 1) * num_cities / max(1, intent.duration_days)),
            )
            city = corridor_cities[city_pos]
            next_city = corridor_cities[min(num_cities - 1, city_pos + 1)]
            pool = list(city_places_map.get(city, []))

            # Rotate pool if the trip stays multiple days in the same city
            if pool and day_idx > 1:
                shift = (day_idx - 1) % len(pool)
                pool = pool[shift:] + pool[:shift]

            selected = pool[:stops_per_day]
            day_stops: list[StopItem] = []

            for s_idx, place in enumerate(selected, start=1):
                slot = time_slots[(s_idx - 1) % len(time_slots)]
                day_stops.append(
                    StopItem(
                        id=f"d{day_idx}-s{s_idx}",
                        day_number=day_idx,
                        order_index=s_idx,
                        name=place.name,
                        category=place.category if place.category in {
                            "scenic", "food", "culture", "adventure", "lodging", "landmark", "transit", "shopping"
                        } else "landmark",  # type: ignore[arg-type]
                        time_slot=slot,
                        duration_hours=place.recommended_duration_hours,
                        description=place.description,
                        address=place.location.formatted_address,
                        location=place.location,
                        estimated_cost_usd=place.estimated_cost_usd,
                        travel_notes=f"Best experienced in the {place.best_time_of_day}.",
                    )
                )

            if day_idx == 1:
                day_title = f"Departure & Exploring {city}"
            elif day_idx == intent.duration_days:
                day_title = f"Final Highlights in {city}"
            elif city != next_city:
                day_title = f"Scenic Corridor: {city} toward {next_city}"
            else:
                day_title = f"Deep Dive into {city}"

            days.append(
                DayPlan(
                    day_number=day_idx,
                    title=day_title,
                    summary=f"Curated {', '.join(intent.interests[:2])} stops in and around {city} paced for a {intent.pace} schedule.",
                    overnight_city=next_city if (day_idx < intent.duration_days and city != next_city) else city,
                    stops=day_stops,
                )
            )

        highlights = [
            f"Route spans {len(corridor_cities)} key hub(s): {' → '.join(corridor_cities)}.",
            f"Tailored for {', '.join(intent.interests)} with a {intent.pace} daily cadence.",
            f"Budget target of ${intent.budget_usd:,.0f} across {intent.travelers} traveler(s).",
        ]
        return days, highlights

    async def _modify_itinerary_demo(
        self, req: ModifyItineraryRequest, fuel_mpg: float
    ) -> ModifyItineraryResponse:
        """Apply genuine, rule-driven itinerary mutations in Demo Mode."""
        instruction = req.instruction.strip()
        lower = instruction.lower()
        updated = deepcopy(req.current_plan)
        changes: list[str] = []

        # 1. Budget reduction / cheaper request
        pct_match = re.search(r"(\d{1,2})\s*%", lower)
        if any(kw in lower for kw in ("cheaper", "cut cost", "reduce budget", "lower budget", "save money", "budget")):
            factor = (1.0 - int(pct_match.group(1)) / 100.0) if pct_match else 0.78
            factor = max(0.5, min(0.95, factor))
            updated.intent.budget_usd = round(updated.intent.budget_usd * factor, 2)
            updated.intent.travel_style = "budget"
            for day in updated.days:
                for stop in day.stops:
                    if stop.estimated_cost_usd > 0:
                        stop.estimated_cost_usd = round(stop.estimated_cost_usd * factor, 2)
            changes.append(
                f"Adjusted travel style to budget and scaled discretionary stop & target costs by {int((1 - factor) * 100)}%."
            )

        # 2. Extend or shorten trip duration
        add_day_match = re.search(r"(?:add|extend)\s+(?:by\s+)?(\d)\s+day", lower)
        if add_day_match or "add another day" in lower or "extend the trip" in lower:
            extra = int(add_day_match.group(1)) if add_day_match else 1
            last_day = updated.days[-1]
            anchor_city = last_day.overnight_city or updated.intent.destination
            extra_places, _, _ = await self.maps.search_places(anchor_city, interests=updated.intent.interests, limit=3)
            for idx in range(extra):
                new_num = len(updated.days) + 1
                stops = [
                    StopItem(
                        id=f"d{new_num}-s{s_idx}",
                        day_number=new_num,
                        order_index=s_idx,
                        name=p.name,
                        category=p.category if p.category in {
                            "scenic", "food", "culture", "adventure", "lodging", "landmark", "transit", "shopping"
                        } else "landmark",  # type: ignore[arg-type]
                        time_slot=["09:30 AM", "01:00 PM", "04:30 PM"][(s_idx - 1) % 3],
                        duration_hours=p.recommended_duration_hours,
                        description=p.description,
                        address=p.location.formatted_address,
                        location=p.location,
                        estimated_cost_usd=p.estimated_cost_usd,
                        travel_notes="Added via conversational extension.",
                    )
                    for s_idx, p in enumerate(extra_places[:2], start=1)
                ]
                updated.days.append(
                    DayPlan(
                        day_number=new_num,
                        title=f"Extended Exploration in {anchor_city}",
                        summary=f"Bonus day added in {anchor_city} based on your request.",
                        overnight_city=anchor_city,
                        stops=stops,
                    )
                )
            updated.intent.duration_days = len(updated.days)
            changes.append(f"Extended itinerary by {extra} day(s) around {anchor_city}.")

        # 3. Remove specific day or stop
        remove_day_match = re.search(r"(?:remove|skip|delete)\s+day\s+(\d{1,2})", lower)
        if remove_day_match and len(updated.days) > 1:
            target_day = int(remove_day_match.group(1))
            before_len = len(updated.days)
            updated.days = [d for d in updated.days if d.day_number != target_day]
            if len(updated.days) < before_len:
                for idx, d in enumerate(updated.days, start=1):
                    d.day_number = idx
                    for s in d.stops:
                        s.day_number = idx
                updated.intent.duration_days = len(updated.days)
                changes.append(f"Removed Day {target_day} and renumbered remaining {len(updated.days)} day(s).")

        # 4. Target day stop addition / replacement
        target_day_num = 1
        day_ref = re.search(r"day\s+(\d{1,2})", lower)
        if day_ref:
            target_day_num = max(1, min(len(updated.days), int(day_ref.group(1))))

        add_stop_match = re.search(r"(?:add|include)\s+(?:a\s+)?(.+?)(?:\s+on\s+day\s+\d+|\s+near\s+|\s+in\s+|$)", lower)
        if any(w in lower for w in ("add ", "include ")) and not add_day_match and "another day" not in lower:
            topic = add_stop_match.group(1).strip(" .") if add_stop_match else "scenic coffee stop"
            target_day_obj = updated.days[target_day_num - 1]
            city_anchor = target_day_obj.overnight_city or updated.intent.destination
            pt, _, _ = await self.maps.geocode(city_anchor)
            cat = "food" if any(w in topic for w in ("coffee", "food", "dinner", "lunch", "seafood", "cafe")) else (
                "adventure" if any(w in topic for w in ("hike", "trail", "kayak", "park")) else (
                    "culture" if any(w in topic for w in ("museum", "temple", "historic", "art")) else "scenic"
                )
            )
            new_order = len(target_day_obj.stops) + 1
            offset = 0.011 * new_order
            new_stop = StopItem(
                id=f"d{target_day_num}-s{new_order}",
                day_number=target_day_num,
                order_index=new_order,
                name=f"{topic.title()} ({city_anchor})",
                category=cat,  # type: ignore[arg-type]
                time_slot="04:30 PM",
                duration_hours=1.5,
                description=f"Custom {topic} stop added in {city_anchor} per your conversational request.",
                address=f"{city_anchor} Area",
                location=GeoPoint(
                    lat=round(pt.lat + offset, 5),
                    lng=round(pt.lng - offset * 0.8, 5),
                    label=topic.title(),
                    formatted_address=pt.formatted_address,
                ),
                estimated_cost_usd=22.0 if cat == "food" else 10.0,
                travel_notes="Added interactively via AI chat.",
            )
            target_day_obj.stops.append(new_stop)
            changes.append(f"Added '{new_stop.name}' to Day {target_day_num}.")

        # 5. Swap vibe/interest (adventurous, relaxed, foodie, cultural)
        if any(w in lower for w in ("adventur", "hike", "outdoor", "foodie", "food", "cultur", "relax", "slower")):
            if "relax" in lower or "slower" in lower:
                updated.intent.pace = "relaxed"
                for d in updated.days:
                    if len(d.stops) > 2:
                        d.stops = d.stops[:2]
                changes.append("Switched pace to relaxed (trimmed to 2 unhurried stops per day).")
            elif "adventur" in lower or "hike" in lower:
                if "adventure" not in updated.intent.interests:
                    updated.intent.interests.insert(0, "adventure")
                target_day_obj = updated.days[target_day_num - 1]
                pt, _, _ = await self.maps.geocode(target_day_obj.overnight_city)
                if target_day_obj.stops:
                    replaced = target_day_obj.stops[-1]
                    old_name = replaced.name
                    replaced.name = f"{target_day_obj.overnight_city} Ridge Trail & Overlook"
                    replaced.category = "adventure"
                    replaced.description = f"Active outdoor trail and scenic ridge hike near {target_day_obj.overnight_city}."
                    replaced.estimated_cost_usd = 10.0
                    replaced.location = GeoPoint(
                        lat=round(pt.lat + 0.019, 5),
                        lng=round(pt.lng + 0.014, 5),
                        label=replaced.name,
                        formatted_address=pt.formatted_address,
                    )
                    changes.append(f"Replaced '{old_name}' on Day {target_day_num} with outdoor adventure '{replaced.name}'.")
            elif "food" in lower:
                if "food" not in updated.intent.interests:
                    updated.intent.interests.insert(0, "food")
                target_day_obj = updated.days[target_day_num - 1]
                if target_day_obj.stops:
                    target_day_obj.stops[-1].category = "food"
                    target_day_obj.stops[-1].name = f"{target_day_obj.overnight_city} Chef's Tasting & Local Market"
                    target_day_obj.stops[-1].description = f"Curated culinary tasting experience in {target_day_obj.overnight_city}."
                    target_day_obj.stops[-1].estimated_cost_usd = 45.0
                    changes.append(f"Tailored Day {target_day_num} toward culinary exploration.")

        # 6. Remove stop by keyword
        remove_kw = re.search(r"(?:remove|skip|drop)\s+(?:the\s+)?([a-zA-Z0-9\s]{3,35})", lower)
        if remove_kw and not remove_day_match:
            target_phrase = remove_kw.group(1).strip()
            removed_names: list[str] = []
            for d in updated.days:
                kept = []
                for s in d.stops:
                    if target_phrase in s.name.lower() or target_phrase in s.category.lower():
                        removed_names.append(s.name)
                    else:
                        kept.append(s)
                if len(kept) != len(d.stops) and kept:
                    for idx, s in enumerate(kept, start=1):
                        s.order_index = idx
                    d.stops = kept
            if removed_names:
                changes.append(f"Removed stop(s): {', '.join(removed_names)}.")

        if not changes:
            # Helpful fallback adjustment that updates notes on target day cleanly
            target_day_obj = updated.days[target_day_num - 1]
            target_day_obj.summary = f"{target_day_obj.summary} (Customized note: {instruction})"
            changes.append(f"Refined Day {target_day_num} guidance to reflect: '{instruction}'.")

        # Recompute distances, route polyline, and costs
        self._annotate_day_metrics(updated.days)
        waypoints = [s.location for d in updated.days for s in d.stops]
        route, _ = await self.maps.compute_route(waypoints)
        updated.route = route
        updated.costs = calculate_trip_costs(
            intent=updated.intent,
            days=updated.days,
            total_distance_km=route.total_distance_km,
            fuel_mpg=fuel_mpg,
        )

        reply = "I've updated your itinerary. " + " ".join(changes)
        return ModifyItineraryResponse(
            assistant_reply=reply,
            changes_applied=changes,
            updated_plan=updated,
            data_source="demo_mode",
        )

    @staticmethod
    def _annotate_day_metrics(days: list[DayPlan]) -> None:
        """Compute per-stop and per-day distances, drive durations, and costs."""
        prev_point: GeoPoint | None = None
        for day in days:
            day_dist = 0.0
            day_min = 0
            day_cost = 0.0
            for idx, stop in enumerate(day.stops, start=1):
                stop.day_number = day.day_number
                stop.order_index = idx
                if prev_point is not None:
                    d_km = estimate_road_km(prev_point, stop.location)
                    d_min = estimate_drive_minutes(d_km)
                    stop.distance_from_prev_km = d_km
                    stop.drive_time_from_prev_min = d_min
                    day_dist += d_km
                    day_min += d_min
                else:
                    stop.distance_from_prev_km = 0.0
                    stop.drive_time_from_prev_min = 0
                day_cost += stop.estimated_cost_usd
                prev_point = stop.location

            day.total_distance_km = round(day_dist, 2)
            day.total_drive_minutes = day_min
            day.estimated_day_cost_usd = round(day_cost, 2)
