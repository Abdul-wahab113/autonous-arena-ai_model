import asyncio
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient
from main import app
from models.store import store
from core.security import MAX_SESSIONS

client = TestClient(app)
account = {"username": "bob", "password": "password123"}


def login():
    return client.post("/auth/login", json=account).json()


def test_rotation_and_session_budget():
    for _ in range(MAX_SESSIONS + 1):
        session = login()
    new = client.post("/auth/refresh", json={"refresh_token": session["refresh_token"]})
    assert new.status_code == 200 and new.json()["refresh_token"] != session["refresh_token"]
    assert session["access_token"] not in store.active_sessions
    assert sum(s["username"] == "bob" for s in store.active_sessions.values()) <= MAX_SESSIONS


def test_literal_search():
    headers = {"Authorization": "Bearer " + login()["access_token"]}
    assert client.get("/events/search", headers=headers, params={"q": "["}).json()["count"] == 0


def test_receipt_and_refund():
    headers = {"Authorization": "Bearer " + login()["access_token"]}
    start = store.users["bob"].balance
    order = client.post("/bookings/reserve", headers=headers, json={
        "event_id": "evt-101", "seat_count": 1, "promo_codes": ["VIP10", "vip10"]}).json()["booking"]
    assert order["amount_paid"] == 90
    refund = client.post("/bookings/cancel", headers=headers, json={"booking_id": order["booking_id"]})
    assert refund.json()["balance"] == start


def test_inventory_consistency():
    async def check():
        headers = {"Authorization": "Bearer " + login()["access_token"]}
        event = store.events["evt-102"]
        initial = event.available_seats
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test",
                               headers=headers) as api:
            async def reserve():
                return await api.post("/bookings/reserve", json={"event_id": "evt-102", "seat_count": 1})
            orders = await asyncio.gather(reserve(), reserve())
            assert all(r.status_code == 200 for r in orders)
            assert event.available_seats == initial - 2
            for r in orders:
                await api.post("/bookings/cancel", json={"booking_id": r.json()["booking"]["booking_id"]})
            assert event.available_seats == initial
    asyncio.run(check())
