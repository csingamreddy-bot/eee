"""End-to-end backend tests covering auth, AI planning, conversational edits, maps, and saved trips."""

import os
import tempfile

import httpx
import pytest
import pytest_asyncio

# Isolate test database before importing app modules
_TEST_DB_FD, _TEST_DB_PATH = tempfile.mkstemp(suffix=".db")
os.close(_TEST_DB_FD)
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_TEST_DB_PATH}"
os.environ["DEMO_MODE"] = "true"

from app.config import get_settings  # noqa: E402

get_settings.cache_clear()

from app.database import init_db  # noqa: E402
from app.main import app  # noqa: E402


@pytest_asyncio.fixture(scope="module", autouse=True)
async def setup_database():
    await init_db()
    yield
    if os.path.exists(_TEST_DB_PATH):
        try:
            os.remove(_TEST_DB_PATH)
        except OSError:
            pass


@pytest.mark.asyncio
async def test_health_and_demo_mode_reporting():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.get("/api/health")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "ok"
        assert data["mode"] == "demo_mode"
        assert data["database_connected"] is True


@pytest.mark.asyncio
async def test_natural_language_plan_and_conversational_modify():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        plan_res = await client.post(
            "/api/planner/generate",
            json={
                "prompt": "5-day Pacific Coast road trip from San Francisco to San Diego on a $1800 budget for photography & seafood"
            },
        )
        assert plan_res.status_code == 200
        plan = plan_res.json()
        assert plan["data_source"] == "demo_mode"
        assert plan["intent"]["duration_days"] == 5
        assert plan["intent"]["origin"].lower() == "san francisco"
        assert plan["intent"]["destination"].lower() == "san diego"
        assert len(plan["days"]) == 5
        assert plan["route"]["total_distance_km"] > 100
        assert plan["costs"]["total_estimated_usd"] > 0
        assert len(plan["agent_trace"]) == 4

        # Conversational edit: cut budget and add a stop
        mod_res = await client.post(
            "/api/planner/modify",
            json={
                "instruction": "Reduce total budget by 20% and add a sunset espresso stop on day 2",
                "current_plan": plan,
            },
        )
        assert mod_res.status_code == 200
        mod_data = mod_res.json()
        assert len(mod_data["changes_applied"]) >= 1
        assert mod_data["updated_plan"]["intent"]["budget_usd"] < plan["intent"]["budget_usd"]
        day2_stops = mod_data["updated_plan"]["days"][1]["stops"]
        assert any("espresso" in s["name"].lower() for s in day2_stops)


@pytest.mark.asyncio
async def test_auth_and_saved_trips_lifecycle():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        # Register user
        reg = await client.post(
            "/api/auth/register",
            json={
                "email": "tester@mapsai.dev",
                "full_name": "Test Engineer",
                "password": "securepassword123",
            },
        )
        assert reg.status_code == 201
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Generate a plan
        gen = await client.post(
            "/api/planner/generate",
            json={"prompt": "3-day Golden Triangle tour from New Delhi to Jaipur"},
            headers=headers,
        )
        assert gen.status_code == 200
        plan = gen.json()

        # Save trip
        save = await client.post(
            "/api/trips",
            json={"title": "Golden Triangle Test", "plan": plan},
            headers=headers,
        )
        assert save.status_code == 201
        trip_id = save.json()["id"]
        assert len(save.json()["versions"]) == 1

        # Modify linked saved trip -> creates version 2 & chat messages
        mod = await client.post(
            "/api/planner/modify",
            json={
                "instruction": "Extend the trip by 1 day",
                "current_plan": plan,
                "trip_id": trip_id,
            },
            headers=headers,
        )
        assert mod.status_code == 200
        assert len(mod.json()["updated_plan"]["days"]) == 4

        # Fetch saved trip detail
        detail = await client.get(f"/api/trips/{trip_id}", headers=headers)
        assert detail.status_code == 200
        detail_json = detail.json()
        assert detail_json["duration_days"] == 4
        assert len(detail_json["versions"]) == 2
        assert len(detail_json["messages"]) >= 3

        # Restore version 1
        restore = await client.post(f"/api/trips/{trip_id}/restore/1", headers=headers)
        assert restore.status_code == 200
        assert restore.json()["duration_days"] == 3

        # Delete trip
        deleted = await client.delete(f"/api/trips/{trip_id}", headers=headers)
        assert deleted.status_code == 204


@pytest.mark.asyncio
async def test_maps_endpoints_in_demo_mode():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        geo = await client.post("/api/maps/geocode", json={"query": "Monterey"})
        assert geo.status_code == 200
        assert geo.json()["data_source"] == "demo_mode"
        assert abs(geo.json()["location"]["lat"] - 36.6) < 0.2

        places = await client.post("/api/maps/places", json={"query": "Big Sur", "limit": 3})
        assert places.status_code == 200
        assert len(places.json()["places"]) >= 1


@pytest.mark.asyncio
async def test_demo_login_and_auth_guards():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        # Unauthenticated trips access is rejected
        unauth = await client.get("/api/trips")
        assert unauth.status_code == 401

        # Invalid login fails cleanly
        bad_login = await client.post(
            "/api/auth/login",
            json={"email": "nonexistent@mapsai.dev", "password": "wrongpassword"},
        )
        assert bad_login.status_code == 401

        # Demo login creates/returns Demo Explorer with seeded trip
        demo = await client.post("/api/auth/demo-login")
        assert demo.status_code == 200
        token = demo.json()["access_token"]
        trips_res = await client.get(
            "/api/trips",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert trips_res.status_code == 200
        assert len(trips_res.json()) >= 1

