"""Deterministic distance, driving duration, and travel cost estimator."""

import math

from app.schemas import CostBreakdown, DayPlan, GeoPoint, StructuredTripIntent


def haversine_km(p1: GeoPoint, p2: GeoPoint) -> float:
    """Compute great-circle distance in kilometers between two coordinates."""
    r = 6371.0
    lat1, lon1 = math.radians(p1.lat), math.radians(p1.lng)
    lat2, lon2 = math.radians(p2.lat), math.radians(p2.lng)
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return r * c


def estimate_road_km(p1: GeoPoint, p2: GeoPoint, road_factor: float = 1.24) -> float:
    """Approximate driving distance from straight-line distance when live Routes API is unavailable."""
    straight = haversine_km(p1, p2)
    if straight < 0.5:
        return round(straight, 2)
    return round(straight * road_factor, 2)


def estimate_drive_minutes(distance_km: float, avg_speed_kmh: float = 72.0) -> int:
    """Estimate driving duration in minutes for inter-city and local legs."""
    if distance_km <= 0.1:
        return 0
    # Urban / short hops move slower than highway legs
    effective_speed = 38.0 if distance_km < 25.0 else (58.0 if distance_km < 90.0 else avg_speed_kmh)
    return max(5, int(round((distance_km / effective_speed) * 60)))


def calculate_trip_costs(
    intent: StructuredTripIntent,
    days: list[DayPlan],
    total_distance_km: float,
    fuel_mpg: float = 28.0,
    fuel_price_per_gallon_usd: float = 3.85,
) -> CostBreakdown:
    """Compute transparent itemized road trip cost breakdown."""
    total_miles = total_distance_km * 0.621371
    gallons_needed = total_miles / max(fuel_mpg, 10.0)
    fuel_usd = round(gallons_needed * fuel_price_per_gallon_usd, 2)

    # Sum explicit stop costs (activities, dining, lodging overrides)
    activity_sum = 0.0
    food_stop_sum = 0.0
    lodging_stop_sum = 0.0

    for day in days:
        for stop in day.stops:
            if stop.category == "lodging":
                lodging_stop_sum += stop.estimated_cost_usd
            elif stop.category == "food":
                food_stop_sum += stop.estimated_cost_usd
            else:
                activity_sum += stop.estimated_cost_usd

    nights = max(0, intent.duration_days - 1)
    # Tier lodging & daily food baseline based on travel style and budget per day
    budget_per_day = intent.budget_usd / max(1, intent.duration_days)
    if intent.travel_style == "luxury" or budget_per_day > 550:
        nightly_rate = 240.0
        meal_per_person_day = 85.0
    elif intent.travel_style == "budget" or budget_per_day < 180:
        nightly_rate = 95.0
        meal_per_person_day = 38.0
    else:
        nightly_rate = 155.0
        meal_per_person_day = 55.0

    rooms_needed = max(1, math.ceil(intent.travelers / 2))
    baseline_lodging = round(nights * nightly_rate * rooms_needed, 2)
    lodging_usd = round(max(lodging_stop_sum, baseline_lodging), 2)

    baseline_food = round(intent.duration_days * intent.travelers * meal_per_person_day, 2)
    food_usd = round(max(food_stop_sum, baseline_food), 2)

    activities_usd = round(activity_sum, 2)
    subtotal = fuel_usd + lodging_usd + food_usd + activities_usd
    contingency_usd = round(subtotal * 0.08, 2)
    total_estimated = round(subtotal + contingency_usd, 2)
    per_person = round(total_estimated / max(1, intent.travelers), 2)
    delta = round(intent.budget_usd - total_estimated, 2)

    assumptions = [
        f"Fuel calculated at {fuel_mpg:.0f} MPG and ${fuel_price_per_gallon_usd:.2f}/gal over {total_miles:.0f} mi.",
        f"Lodging estimated for {nights} night(s) across {rooms_needed} room(s).",
        f"Dining budgeted for {intent.travelers} traveler(s) over {intent.duration_days} day(s).",
        "Includes 8% contingency buffer for parking, tolls, and park passes.",
    ]

    return CostBreakdown(
        currency="USD",
        budget_target_usd=round(intent.budget_usd, 2),
        total_estimated_usd=total_estimated,
        fuel_usd=fuel_usd,
        lodging_usd=lodging_usd,
        food_usd=food_usd,
        activities_usd=activities_usd,
        contingency_usd=contingency_usd,
        per_person_usd=per_person,
        within_budget=total_estimated <= intent.budget_usd,
        budget_delta_usd=delta,
        assumptions=assumptions,
    )
