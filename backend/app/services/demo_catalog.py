"""Curated geographic dataset and deterministic fallback POIs for Demo Mode.

All data returned by this module is explicitly tagged `data_source="demo_mode"`
so users and API consumers always know when results come from the local
demo catalog rather than live Google Maps / Google ADK APIs.
"""

from dataclasses import dataclass

from app.schemas import GeoPoint, PlaceRecommendation


@dataclass(frozen=True)
class CityRecord:
    name: str
    lat: float
    lng: float
    formatted_address: str
    region: str


KNOWN_CITIES: dict[str, CityRecord] = {
    "san francisco": CityRecord("San Francisco", 37.7749, -122.4194, "San Francisco, CA, USA", "california"),
    "monterey": CityRecord("Monterey", 36.6002, -121.8947, "Monterey, CA, USA", "california"),
    "carmel": CityRecord("Carmel-by-the-Sea", 36.5552, -121.9233, "Carmel-by-the-Sea, CA, USA", "california"),
    "big sur": CityRecord("Big Sur", 36.2704, -121.8081, "Big Sur, CA, USA", "california"),
    "san luis obispo": CityRecord("San Luis Obispo", 35.2828, -120.6596, "San Luis Obispo, CA, USA", "california"),
    "santa barbara": CityRecord("Santa Barbara", 34.4208, -120.6982, "Santa Barbara, CA, USA", "california"),
    "los angeles": CityRecord("Los Angeles", 34.0522, -118.2437, "Los Angeles, CA, USA", "california"),
    "san diego": CityRecord("San Diego", 32.7157, -117.1611, "San Diego, CA, USA", "california"),
    "yosemite": CityRecord("Yosemite Valley", 37.7456, -119.5936, "Yosemite National Park, CA, USA", "california"),
    "las vegas": CityRecord("Las Vegas", 36.1699, -115.1398, "Las Vegas, NV, USA", "southwest"),
    "grand canyon": CityRecord("Grand Canyon Village", 36.0544, -112.1401, "Grand Canyon National Park, AZ, USA", "southwest"),
    "sedona": CityRecord("Sedona", 34.8697, -111.7610, "Sedona, AZ, USA", "southwest"),
    "page": CityRecord("Page / Antelope Canyon", 36.9147, -111.4558, "Page, AZ, USA", "southwest"),
    "zion": CityRecord("Zion National Park", 37.2982, -113.0263, "Springdale, UT, USA", "southwest"),
    "bryce canyon": CityRecord("Bryce Canyon", 37.5930, -112.1871, "Bryce Canyon National Park, UT, USA", "southwest"),
    "moab": CityRecord("Moab", 38.5733, -109.5498, "Moab, UT, USA", "southwest"),
    "denver": CityRecord("Denver", 39.7392, -104.9903, "Denver, CO, USA", "rockies"),
    "aspen": CityRecord("Aspen", 39.1911, -106.8175, "Aspen, CO, USA", "rockies"),
    "seattle": CityRecord("Seattle", 47.6062, -122.3321, "Seattle, WA, USA", "pnw"),
    "portland": CityRecord("Portland", 45.5152, -122.6784, "Portland, OR, USA", "pnw"),
    "vancouver": CityRecord("Vancouver", 49.2827, -123.1207, "Vancouver, BC, Canada", "pnw"),
    "banff": CityRecord("Banff", 51.1784, -115.5708, "Banff, AB, Canada", "rockies"),
    "new york": CityRecord("New York City", 40.7128, -74.0060, "New York, NY, USA", "northeast"),
    "boston": CityRecord("Boston", 42.3601, -71.0589, "Boston, MA, USA", "northeast"),
    "burlington": CityRecord("Burlington", 44.4759, -73.2121, "Burlington, VT, USA", "northeast"),
    "stowe": CityRecord("Stowe", 44.4654, -72.6874, "Stowe, VT, USA", "northeast"),
    "bar harbor": CityRecord("Bar Harbor / Acadia", 44.3876, -68.2039, "Bar Harbor, ME, USA", "northeast"),
    "miami": CityRecord("Miami", 25.7617, -80.1918, "Miami, FL, USA", "florida"),
    "key west": CityRecord("Key West", 24.5551, -81.7800, "Key West, FL, USA", "florida"),
    "austin": CityRecord("Austin", 30.2672, -97.7431, "Austin, TX, USA", "texas"),
    "santa fe": CityRecord("Santa Fe", 35.6870, -105.9378, "Santa Fe, NM, USA", "southwest"),
    "chicago": CityRecord("Chicago", 41.8781, -87.6298, "Chicago, IL, USA", "midwest"),
    "delhi": CityRecord("New Delhi", 28.6139, 77.2090, "New Delhi, Delhi, India", "india_north"),
    "new delhi": CityRecord("New Delhi", 28.6139, 77.2090, "New Delhi, Delhi, India", "india_north"),
    "agra": CityRecord("Agra", 27.1767, 78.0081, "Agra, Uttar Pradesh, India", "india_north"),
    "jaipur": CityRecord("Jaipur", 26.9124, 75.7873, "Jaipur, Rajasthan, India", "india_north"),
    "udaipur": CityRecord("Udaipur", 24.5854, 73.7125, "Udaipur, Rajasthan, India", "india_north"),
    "shimla": CityRecord("Shimla", 31.1048, 77.1734, "Shimla, Himachal Pradesh, India", "india_north"),
    "manali": CityRecord("Manali", 32.2432, 77.1892, "Manali, Himachal Pradesh, India", "india_north"),
    "mumbai": CityRecord("Mumbai", 19.0760, 72.8777, "Mumbai, Maharashtra, India", "india_west"),
    "pune": CityRecord("Pune", 18.5204, 73.8567, "Pune, Maharashtra, India", "india_west"),
    "goa": CityRecord("Goa (Panaji)", 15.4909, 73.8278, "Panaji, Goa, India", "india_west"),
    "bengaluru": CityRecord("Bengaluru", 12.9716, 77.5946, "Bengaluru, Karnataka, India", "india_south"),
    "mysuru": CityRecord("Mysuru", 12.2958, 76.6394, "Mysuru, Karnataka, India", "india_south"),
    "kochi": CityRecord("Kochi", 9.9312, 76.2673, "Kochi, Kerala, India", "india_south"),
    "munnar": CityRecord("Munnar", 10.0889, 77.0595, "Munnar, Kerala, India", "india_south"),
    "tokyo": CityRecord("Tokyo", 35.6762, 139.6503, "Tokyo, Japan", "japan"),
    "hakone": CityRecord("Hakone", 35.2324, 139.1069, "Hakone, Kanagawa, Japan", "japan"),
    "kyoto": CityRecord("Kyoto", 35.0116, 135.7681, "Kyoto, Japan", "japan"),
    "osaka": CityRecord("Osaka", 34.6937, 135.5023, "Osaka, Japan", "japan"),
    "paris": CityRecord("Paris", 48.8566, 2.3522, "Paris, France", "europe"),
    "lyon": CityRecord("Lyon", 45.7640, 4.8357, "Lyon, France", "europe"),
    "nice": CityRecord("Nice", 43.7102, 7.2620, "Nice, France", "europe"),
    "zurich": CityRecord("Zurich", 47.3769, 8.5417, "Zurich, Switzerland", "europe"),
    "lucerne": CityRecord("Lucerne", 47.0502, 8.3093, "Lucerne, Switzerland", "europe"),
    "interlaken": CityRecord("Interlaken", 46.6863, 7.8632, "Interlaken, Switzerland", "europe"),
    "milan": CityRecord("Milan", 45.4642, 9.1900, "Milan, Italy", "europe"),
    "florence": CityRecord("Florence", 43.7696, 11.2558, "Florence, Italy", "europe"),
    "rome": CityRecord("Rome", 41.9028, 12.4964, "Rome, Italy", "europe"),
    "london": CityRecord("London", 51.5072, -0.1276, "London, UK", "europe"),
    "edinburgh": CityRecord("Edinburgh", 55.9533, -3.1883, "Edinburgh, Scotland, UK", "europe"),
    "sydney": CityRecord("Sydney", -33.8688, 151.2093, "Sydney, NSW, Australia", "australia"),
    "melbourne": CityRecord("Melbourne", -37.8136, 144.9631, "Melbourne, VIC, Australia", "australia"),
}


# Curated scenic/cultural/food POIs keyed by city slug
CITY_POIS: dict[str, list[dict]] = {
    "san francisco": [
        {
            "name": "Golden Gate Bridge & Battery Spencer",
            "category": "scenic",
            "description": "Iconic Art Deco suspension bridge viewpoint overlooking the San Francisco Bay and Marin Headlands.",
            "lat": 37.8270,
            "lng": -122.4816,
            "cost": 0.0,
            "hours": 1.5,
            "time": "morning",
            "tags": ["photography", "scenic", "landmark"],
        },
        {
            "name": "Ferry Building Marketplace",
            "category": "food",
            "description": "Waterfront artisanal food hall featuring local seafood, sourdough bakeries, and Bay views.",
            "lat": 37.7955,
            "lng": -122.3937,
            "cost": 35.0,
            "hours": 1.5,
            "time": "afternoon",
            "tags": ["food", "seafood", "culture"],
        },
        {
            "name": "Lands End & Sutro Baths Trail",
            "category": "adventure",
            "description": "Coastal bluff hiking trail passing historic oceanfront ruins and Pacific cliff overlooks.",
            "lat": 37.7804,
            "lng": -122.5137,
            "cost": 0.0,
            "hours": 2.0,
            "time": "afternoon",
            "tags": ["hiking", "nature", "photography"],
        },
    ],
    "monterey": [
        {
            "name": "17-Mile Drive & Lone Cypress",
            "category": "scenic",
            "description": "Dramatic coastal toll road through Pebble Beach with cypress groves and rugged surf overlooks.",
            "lat": 36.5686,
            "lng": -121.9656,
            "cost": 12.0,
            "hours": 2.0,
            "time": "morning",
            "tags": ["scenic", "photography", "road_trip"],
        },
        {
            "name": "Old Fisherman's Wharf Seafood Lunch",
            "category": "food",
            "description": "Classic Monterey Bay clam chowder and fresh Pacific seafood right above the harbor.",
            "lat": 36.6033,
            "lng": -121.8936,
            "cost": 42.0,
            "hours": 1.5,
            "time": "afternoon",
            "tags": ["food", "seafood"],
        },
        {
            "name": "Point Lobos State Natural Reserve",
            "category": "adventure",
            "description": "Emerald coves, sea lions, and cypress-lined coastal trails at the crown jewel of the state parks.",
            "lat": 36.5177,
            "lng": -121.9447,
            "cost": 10.0,
            "hours": 2.5,
            "time": "afternoon",
            "tags": ["hiking", "nature", "wildlife"],
        },
    ],
    "big sur": [
        {
            "name": "Bixby Creek Bridge Overlook",
            "category": "scenic",
            "description": "One of the most photographed concrete arch bridges in the world perched 260 feet above the Pacific.",
            "lat": 36.3714,
            "lng": -121.9017,
            "cost": 0.0,
            "hours": 1.0,
            "time": "morning",
            "tags": ["photography", "scenic", "landmark"],
        },
        {
            "name": "McWay Falls & Julia Pfeiffer Burns Park",
            "category": "scenic",
            "description": "80-foot tidefall dropping straight onto a turquoise cove along Highway 1.",
            "lat": 36.1583,
            "lng": -121.6716,
            "cost": 10.0,
            "hours": 1.5,
            "time": "afternoon",
            "tags": ["scenic", "nature", "photography"],
        },
        {
            "name": "Nepenthe Cliffside Terrace",
            "category": "food",
            "description": "Historic Big Sur dining terrace suspended 800 feet above the ocean coastline.",
            "lat": 36.2216,
            "lng": -121.7568,
            "cost": 48.0,
            "hours": 1.5,
            "time": "evening",
            "tags": ["food", "scenic", "sunset"],
        },
    ],
    "santa barbara": [
        {
            "name": "Stearns Wharf & West Beach",
            "category": "landmark",
            "description": "Historic wooden pier with oceanfront seafood grills and palm-lined coastal boardwalk.",
            "lat": 34.4106,
            "lng": -119.6857,
            "cost": 30.0,
            "hours": 1.5,
            "time": "afternoon",
            "tags": ["scenic", "food", "coastal"],
        },
        {
            "name": "Old Mission Santa Barbara",
            "category": "culture",
            "description": "18th-century Spanish mission with rose gardens and panoramic Santa Ynez mountain backdrops.",
            "lat": 34.4384,
            "lng": -119.7136,
            "cost": 17.0,
            "hours": 1.5,
            "time": "morning",
            "tags": ["culture", "history", "architecture"],
        },
    ],
    "los angeles": [
        {
            "name": "Griffith Observatory Sunset",
            "category": "scenic",
            "description": "Art Deco astronomical observatory offering sweeping views of the Hollywood Sign and LA basin.",
            "lat": 34.1184,
            "lng": -118.3004,
            "cost": 0.0,
            "hours": 2.0,
            "time": "evening",
            "tags": ["scenic", "photography", "landmark"],
        },
        {
            "name": "Grand Central Market",
            "category": "food",
            "description": "Bustling downtown food hall showcasing tacos, ramen, artisanal coffee, and California produce.",
            "lat": 34.0507,
            "lng": -118.2489,
            "cost": 32.0,
            "hours": 1.5,
            "time": "afternoon",
            "tags": ["food", "culture"],
        },
    ],
    "san diego": [
        {
            "name": "La Jolla Cove & Sea Caves",
            "category": "scenic",
            "description": "Protected marine reserve famed for kayaking, snorkeling, and coastal sea lion bluffs.",
            "lat": 32.8505,
            "lng": -117.2726,
            "cost": 25.0,
            "hours": 2.5,
            "time": "morning",
            "tags": ["nature", "adventure", "photography"],
        },
        {
            "name": "Balboa Park Museums & Botanical Gardens",
            "category": "culture",
            "description": "Spanish-Renaissance cultural campus spanning lush gardens, architecture, and museums.",
            "lat": 32.7341,
            "lng": -117.1446,
            "cost": 24.0,
            "hours": 2.5,
            "time": "afternoon",
            "tags": ["culture", "architecture", "museums"],
        },
        {
            "name": "Liberty Public Market & Point Loma Sunset",
            "category": "food",
            "description": "Artisanal culinary hall followed by sunset views from Cabrillo National Monument.",
            "lat": 32.7418,
            "lng": -117.2111,
            "cost": 38.0,
            "hours": 2.0,
            "time": "evening",
            "tags": ["food", "sunset", "scenic"],
        },
    ],
    "las vegas": [
        {
            "name": "Red Rock Canyon Scenic Loop",
            "category": "scenic",
            "description": "13-mile one-way desert drive through towering Aztec sandstone formations.",
            "lat": 36.1358,
            "lng": -115.4272,
            "cost": 20.0,
            "hours": 2.5,
            "time": "morning",
            "tags": ["scenic", "nature", "photography"],
        },
        {
            "name": "Fremont Street & Arts District Eats",
            "category": "food",
            "description": "Independent roasters, craft eateries, and neon heritage off the main boulevard.",
            "lat": 36.1707,
            "lng": -115.1439,
            "cost": 45.0,
            "hours": 2.0,
            "time": "evening",
            "tags": ["food", "culture"],
        },
    ],
    "grand canyon": [
        {
            "name": "Mather Point & Rim Trail",
            "category": "scenic",
            "description": "Accessible paved canyon-edge trail connecting dramatic South Rim amphitheater vistas.",
            "lat": 36.0619,
            "lng": -112.1076,
            "cost": 35.0,
            "hours": 3.0,
            "time": "morning",
            "tags": ["scenic", "hiking", "photography"],
        },
        {
            "name": "Desert View Watchtower",
            "category": "landmark",
            "description": "Mary Colter stone tower framing panoramic views of the Colorado River bend.",
            "lat": 36.0442,
            "lng": -111.8261,
            "cost": 0.0,
            "hours": 1.5,
            "time": "afternoon",
            "tags": ["architecture", "scenic", "history"],
        },
    ],
    "sedona": [
        {
            "name": "Cathedral Rock & Red Rock Crossing",
            "category": "adventure",
            "description": "Iconic red-sandstone spire reflection along Oak Creek and sandstone slickrock scramble.",
            "lat": 34.8256,
            "lng": -111.7931,
            "cost": 15.0,
            "hours": 2.5,
            "time": "morning",
            "tags": ["hiking", "photography", "nature"],
        },
        {
            "name": "Tlaquepaque Arts & Shopping Village",
            "category": "culture",
            "description": "Cobblestone courtyard galleries, Southwestern cuisine, and shaded sycamore plazas.",
            "lat": 34.8635,
            "lng": -111.7623,
            "cost": 40.0,
            "hours": 2.0,
            "time": "afternoon",
            "tags": ["culture", "food", "art"],
        },
    ],
    "delhi": [
        {
            "name": "Humayun's Tomb & Sundar Nursery",
            "category": "culture",
            "description": "UNESCO Mughal garden-tomb masterpiece paired with adjacent heritage botanical gardens.",
            "lat": 28.5933,
            "lng": 77.2507,
            "cost": 12.0,
            "hours": 2.5,
            "time": "morning",
            "tags": ["culture", "history", "architecture"],
        },
        {
            "name": "Chandni Chowk Culinary Heritage Walk",
            "category": "food",
            "description": "Guided street-food circuit featuring parathas, chaat, jalebi, and spice bazaars.",
            "lat": 28.6506,
            "lng": 77.2303,
            "cost": 18.0,
            "hours": 2.0,
            "time": "afternoon",
            "tags": ["food", "culture"],
        },
    ],
    "agra": [
        {
            "name": "Taj Mahal Sunrise Visit",
            "category": "landmark",
            "description": "Early-morning entry to the ivory-white marble mausoleum along the Yamuna River.",
            "lat": 27.1751,
            "lng": 78.0421,
            "cost": 18.0,
            "hours": 3.0,
            "time": "morning",
            "tags": ["landmark", "history", "photography"],
        },
        {
            "name": "Agra Fort & Mehtab Bagh Sunset",
            "category": "culture",
            "description": "Red-sandstone imperial fortress followed by across-the-river sunset silhouette views.",
            "lat": 27.1795,
            "lng": 78.0211,
            "cost": 14.0,
            "hours": 2.5,
            "time": "evening",
            "tags": ["history", "architecture", "sunset"],
        },
    ],
    "jaipur": [
        {
            "name": "Amber Fort & Maota Lake",
            "category": "culture",
            "description": "Hilltop Rajput palace complex featuring mirrored halls and sweeping Aravalli ramparts.",
            "lat": 26.9855,
            "lng": 75.8513,
            "cost": 15.0,
            "hours": 2.5,
            "time": "morning",
            "tags": ["history", "culture", "architecture"],
        },
        {
            "name": "Hawa Mahal & Pink City Bazaar",
            "category": "landmark",
            "description": "Five-story honeycomb sandstone facade surrounded by traditional textile and craft lanes.",
            "lat": 26.9239,
            "lng": 75.8267,
            "cost": 20.0,
            "hours": 2.0,
            "time": "afternoon",
            "tags": ["architecture", "shopping", "photography"],
        },
    ],
    "tokyo": [
        {
            "name": "Senso-ji Temple & Nakamise Street",
            "category": "culture",
            "description": "Tokyo's oldest Buddhist temple approached through a lantern-lit traditional craft market.",
            "lat": 35.7148,
            "lng": 139.7967,
            "cost": 15.0,
            "hours": 2.0,
            "time": "morning",
            "tags": ["culture", "history"],
        },
        {
            "name": "Tsukiji Outer Market Tasting",
            "category": "food",
            "description": "Fresh sushi counters, tamagoyaki stalls, and matcha desserts in central Tokyo.",
            "lat": 35.6655,
            "lng": 139.7707,
            "cost": 35.0,
            "hours": 1.5,
            "time": "afternoon",
            "tags": ["food", "seafood"],
        },
    ],
    "kyoto": [
        {
            "name": "Fushimi Inari Taisha Dawn Walk",
            "category": "culture",
            "description": "Thousands of vermilion torii gates winding up forested Mount Inari.",
            "lat": 34.9671,
            "lng": 135.7727,
            "cost": 0.0,
            "hours": 2.5,
            "time": "morning",
            "tags": ["culture", "hiking", "photography"],
        },
        {
            "name": "Arashiyama Bamboo Grove & Nishiki Market",
            "category": "scenic",
            "description": "Towering bamboo pathways paired with Kyoto's centuries-old culinary arcade.",
            "lat": 35.0168,
            "lng": 135.6713,
            "cost": 30.0,
            "hours": 3.0,
            "time": "afternoon",
            "tags": ["scenic", "food", "culture"],
        },
    ],
    "burlington": [
        {
            "name": "Lake Champlain Waterfront & Church Street",
            "category": "scenic",
            "description": "Adirondack mountain sunset views across Lake Champlain and pedestrian brick marketplace.",
            "lat": 44.4779,
            "lng": -73.2206,
            "cost": 28.0,
            "hours": 2.0,
            "time": "afternoon",
            "tags": ["scenic", "food", "foliage"],
        }
    ],
    "stowe": [
        {
            "name": "Smugglers' Notch Scenic Pass (Route 108)",
            "category": "scenic",
            "description": "Winding alpine corridor lined with 1,000-foot cliffs and vibrant autumn maple canopies.",
            "lat": 44.5553,
            "lng": -72.7927,
            "cost": 0.0,
            "hours": 2.0,
            "time": "morning",
            "tags": ["scenic", "foliage", "road_trip"],
        },
        {
            "name": "Stowe Cider & Farm-to-Table Tasting",
            "category": "food",
            "description": "Vermont artisan cider flights, sharp cheddar pairings, and Green Mountain views.",
            "lat": 44.4728,
            "lng": -72.6951,
            "cost": 36.0,
            "hours": 1.5,
            "time": "evening",
            "tags": ["food", "culture"],
        },
    ],
}


CORRIDOR_INTERMEDIATES: dict[tuple[str, str], list[str]] = {
    ("san francisco", "san diego"): ["monterey", "big sur", "santa barbara", "los angeles"],
    ("san francisco", "los angeles"): ["monterey", "big sur", "santa barbara"],
    ("las vegas", "grand canyon"): ["sedona", "page"],
    ("las vegas", "zion"): ["bryce canyon", "page", "grand canyon"],
    ("delhi", "jaipur"): ["agra"],
    ("new delhi", "jaipur"): ["agra"],
    ("delhi", "agra"): ["jaipur"],
    ("new delhi", "agra"): ["jaipur"],
    ("tokyo", "kyoto"): ["hakone", "osaka"],
    ("burlington", "bar harbor"): ["stowe"],
    ("zurich", "milan"): ["lucerne", "interlaken"],
    ("paris", "nice"): ["lyon"],
    ("mumbai", "goa"): ["pune"],
    ("bengaluru", "kochi"): ["mysuru", "munnar"],
}


def find_city_record(query: str) -> CityRecord | None:
    """Match a city string against known cities case-insensitively."""
    normalized = query.strip().lower()
    if not normalized:
        return None
    if normalized in KNOWN_CITIES:
        return KNOWN_CITIES[normalized]
    for slug, rec in KNOWN_CITIES.items():
        if slug in normalized or rec.name.lower() in normalized:
            return rec
    return None


def deterministic_geo_fallback(query: str) -> GeoPoint:
    """Generate a reproducible fallback coordinate when city is outside curated list."""
    cleaned = query.strip() or "Custom Destination"
    seed = sum((idx + 1) * ord(ch) for idx, ch in enumerate(cleaned.lower()))
    # Keep fallback coordinates on temperate habitable latitudes/longitudes
    lat = 25.0 + (seed % 2300) / 100.0
    lng = -118.0 + ((seed * 7) % 18000) / 100.0
    return GeoPoint(
        lat=round(lat, 4),
        lng=round(lng, 4),
        label=cleaned.title(),
        formatted_address=f"{cleaned.title()} (Demo Coordinate Estimate)",
    )


def resolve_city_geopoint(query: str) -> GeoPoint:
    """Resolve a city name from curated demo cities or deterministic fallback."""
    rec = find_city_record(query)
    if rec:
        return GeoPoint(
            lat=rec.lat,
            lng=rec.lng,
            label=rec.name,
            formatted_address=rec.formatted_address,
        )
    return deterministic_geo_fallback(query)


def get_corridor_cities(origin: str, destination: str, duration_days: int) -> list[str]:
    """Select intermediate stops along a corridor or interpolate along direct route."""
    o_key = origin.strip().lower()
    d_key = destination.strip().lower()

    for (k1, k2), mids in CORRIDOR_INTERMEDIATES.items():
        if (k1 in o_key and k2 in d_key) or (k2 in o_key and k1 in d_key):
            ordered = mids if k1 in o_key else list(reversed(mids))
            max_mids = max(0, min(len(ordered), duration_days - 1))
            return [origin] + [KNOWN_CITIES[m].name for m in ordered[:max_mids]] + [destination]

    # Check if origin and destination share a region in KNOWN_CITIES
    o_rec = find_city_record(origin)
    d_rec = find_city_record(destination)
    if o_rec and d_rec and o_rec.region == d_rec.region and duration_days >= 3:
        region_candidates = [
            rec.name
            for rec in KNOWN_CITIES.values()
            if rec.region == o_rec.region
            and rec.name.lower() not in {o_rec.name.lower(), d_rec.name.lower()}
        ]
        if region_candidates:
            mids_count = min(len(region_candidates), max(1, duration_days - 2))
            return [o_rec.name] + region_candidates[:mids_count] + [d_rec.name]

    if o_rec and d_rec and o_rec.name == d_rec.name:
        return [o_rec.name]
    return [origin, destination]


def get_demo_places_for_city(city_name: str, interests: list[str] | None = None) -> list[PlaceRecommendation]:
    """Return curated or synthesized PlaceRecommendations for a city in Demo Mode."""
    norm = city_name.strip().lower()
    matched_slug = None
    for slug in CITY_POIS:
        if slug in norm or norm in slug:
            matched_slug = slug
            break

    base_point = resolve_city_geopoint(city_name)
    results: list[PlaceRecommendation] = []

    if matched_slug:
        for idx, item in enumerate(CITY_POIS[matched_slug]):
            results.append(
                PlaceRecommendation(
                    id=f"demo-{matched_slug.replace(' ', '-')}-{idx + 1}",
                    name=item["name"],
                    category=item["category"],
                    description=item["description"],
                    location=GeoPoint(
                        lat=item["lat"],
                        lng=item["lng"],
                        label=item["name"],
                        formatted_address=f"{item['name']}, {base_point.label}",
                    ),
                    rating=4.7,
                    estimated_cost_usd=item["cost"],
                    recommended_duration_hours=item["hours"],
                    best_time_of_day=item["time"],
                    tags=item["tags"],
                    data_source="demo_mode",
                )
            )
    else:
        # Synthesize realistic city-centered stops with slight geographic offsets
        templates = [
            (
                f"{base_point.label} Historic & Cultural Quarter",
                "culture",
                f"Walkable historic district, local architecture, and heritage landmarks in {base_point.label}.",
                0.012,
                -0.014,
                18.0,
                2.0,
                "morning",
                ["culture", "history"],
            ),
            (
                f"{base_point.label} Scenic Overlook & Park",
                "scenic",
                f"Panoramic viewpoint and nature trail showcasing the landscape around {base_point.label}.",
                -0.018,
                0.021,
                0.0,
                2.0,
                "afternoon",
                ["scenic", "nature", "photography"],
            ),
            (
                f"{base_point.label} Local Culinary Market",
                "food",
                f"Regional tasting menu and neighborhood dining favorites in {base_point.label}.",
                0.008,
                0.015,
                36.0,
                1.5,
                "evening",
                ["food", "local"],
            ),
        ]
        for idx, (name, cat, desc, dlat, dlng, cost, hrs, tod, tags) in enumerate(templates):
            results.append(
                PlaceRecommendation(
                    id=f"demo-{base_point.label.lower().replace(' ', '-')}-{idx + 1}",
                    name=name,
                    category=cat,
                    description=desc,
                    location=GeoPoint(
                        lat=round(base_point.lat + dlat, 5),
                        lng=round(base_point.lng + dlng, 5),
                        label=name,
                        formatted_address=f"{base_point.formatted_address}",
                    ),
                    rating=4.6,
                    estimated_cost_usd=cost,
                    recommended_duration_hours=hrs,
                    best_time_of_day=tod,
                    tags=tags,
                    data_source="demo_mode",
                )
            )

    if interests:
        interest_set = {i.lower() for i in interests}
        results.sort(
            key=lambda p: (
                -len(interest_set.intersection({t.lower() for t in p.tags} | {p.category.lower()})),
                -p.rating,
            )
        )
    return results
