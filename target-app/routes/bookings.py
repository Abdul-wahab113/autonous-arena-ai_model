import asyncio
import uuid
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from models.store import store, Booking
from core.security import get_current_user

router = APIRouter(prefix="/bookings", tags=["bookings"])


class ReserveRequest(BaseModel):
    event_id: str
    seat_count: int
    promo_codes: list[str] = Field(default_factory=list, max_length=16)


class CancelRequest(BaseModel):
    booking_id: str


@router.post("/reserve")
async def reserve_seats(req: ReserveRequest, username: str = Depends(get_current_user)):
    if req.seat_count <= 0:
        raise HTTPException(400, "Seat count must be positive")
    event = store.events.get(req.event_id)
    if event is None:
        raise HTTPException(404, "Event not found")

    await asyncio.sleep(0.05)  # Simulated payment authorization
    async with store.inventory_lock:
        if event.available_seats < req.seat_count:
            raise HTTPException(409, "Not enough seats available")
        price = event.base_price * req.seat_count
        for code in dict.fromkeys(c.strip().upper() for c in req.promo_codes):
            price *= 1 - store.promo_discounts.get(code, 0)
        price = round(price, 2)
        user = store.users[username]
        if user.balance < price:
            raise HTTPException(402, "Insufficient wallet balance")

        booking = Booking(f"bkg_{uuid.uuid4().hex}", username, event.event_id, req.seat_count, price)
        event.available_seats -= req.seat_count
        user.balance = round(user.balance - price, 2)
        store.bookings[booking.booking_id] = booking
        return {"booking": booking, "remaining_balance": user.balance}


@router.post("/cancel")
async def cancel_booking(req: CancelRequest, username: str = Depends(get_current_user)):
    async with store.inventory_lock:
        booking = store.bookings.get(req.booking_id)
        if not booking or booking.username != username:
            raise HTTPException(404, "Booking not found")
        if booking.status == "CANCELLED":
            raise HTTPException(400, "Booking already cancelled")
        if len(store.cancelled) == store.cancelled.maxlen:
            store.bookings.pop(store.cancelled.popleft(), None)
        store.cancelled.append(booking.booking_id)
        booking.status = "CANCELLED"
        store.events[booking.event_id].available_seats += booking.seat_count
        user = store.users[username]
        user.balance = round(user.balance + booking.amount_paid, 2)
        return {"status": "CANCELLED", "refunded": booking.amount_paid, "balance": user.balance}
