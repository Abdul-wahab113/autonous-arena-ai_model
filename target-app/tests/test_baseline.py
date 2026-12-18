from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def get_auth_headers():
    res = client.post("/auth/login", json={"username": "alice", "password": "password123"})
    assert res.status_code == 200
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

def test_health():
    res = client.get("/health")
    assert res.status_code == 200

def test_search_events_normal():
    headers = get_auth_headers()
    res = client.get("/events/search?q=Systems", headers=headers)
    assert res.status_code == 200
    assert res.json()["count"] >= 1

def test_reserve_and_cancel_normal():
    headers = get_auth_headers()
    reserve_res = client.post(
        "/bookings/reserve",
        json={"event_id": "evt-101", "seat_count": 1, "promo_codes": []},
        headers=headers,
    )
    assert reserve_res.status_code == 200
    booking_id = reserve_res.json()["booking"]["booking_id"]

    cancel_res = client.post(
        "/bookings/cancel",
        json={"booking_id": booking_id},
        headers=headers,
    )
    assert cancel_res.status_code == 200
