from secrets import token_urlsafe
from fastapi import Header, HTTPException
from models.store import store

MAX_SESSIONS = 8


def create_session(username: str) -> dict:
    # Session operations run on the single ASGI event loop without yielding.
    tokens = [k for k, item in store.active_sessions.items() if item["username"] == username]
    if len(tokens) >= MAX_SESSIONS:
        del store.active_sessions[tokens[0]]
    session = {"access_token": token_urlsafe(32), "refresh_token": token_urlsafe(32),
               "username": username}
    store.active_sessions[session["access_token"]] = session
    return session


async def get_current_user(authorization: str = Header(default="")) -> str:
    if authorization.startswith("Bearer "):
        session = store.active_sessions.get(authorization[7:].strip())
        if session:
            return session["username"]
    raise HTTPException(401, "Invalid or expired access token")
