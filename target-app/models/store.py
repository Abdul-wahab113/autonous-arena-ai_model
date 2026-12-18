import asyncio
from collections import deque
from dataclasses import dataclass
from typing import Dict, List

@dataclass
class User:
    username: str
    password: str
    balance: float = 500.0

@dataclass
class EventItem:
    event_id: str
    title: str
    category: str
    description: str
    tags: List[str]
    base_price: float
    total_seats: int
    available_seats: int

@dataclass
class Booking:
    booking_id: str
    username: str
    event_id: str
    seat_count: int
    amount_paid: float
    status: str = "CONFIRMED"

class DataStore:
    def __init__(self):
        self.users: Dict[str, User] = {
            "alice": User(username="alice", password="password123", balance=100000.0),
            "bob": User(username="bob", password="password123", balance=100000.0),
        }
        self.inventory_lock = asyncio.Lock()
        self.active_sessions: Dict[str, Dict[str, str]] = {}
        self.events: Dict[str, EventItem] = {
            "evt-101": EventItem(
                event_id="evt-101",
                title="AI Systems Summit 2026",
                category="tech",
                description="Deep dive into distributed systems, autonomous agents, and ML infrastructure.",
                tags=["ai", "systems", "cloud"],
                base_price=100.0,
                total_seats=50,
                available_seats=50,
            ),
            "evt-102": EventItem(
                event_id="evt-102",
                title="CyberSec & Chaos Conf",
                category="security",
                description="Live adversarial simulations, zero-day defense, and kernel hardening.",
                tags=["security", "chaos", "devops"],
                base_price=150.0,
                total_seats=20,
                available_seats=20,
            ),
        }
        self.bookings: Dict[str, Booking] = {}
        self.cancelled = deque(maxlen=500)
        self.promo_discounts: Dict[str, float] = {
            "EARLYBIRD": 0.20,
            "STUDENT15": 0.15,
            "VIP10": 0.10,
        }

store = DataStore()

