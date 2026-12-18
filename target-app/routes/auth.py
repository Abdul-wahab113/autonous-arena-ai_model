from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from models.store import store
from core.security import create_session

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    username: str
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


@router.post("/login")
async def login(req: LoginRequest):
    user = store.users.get(req.username)
    if not user or user.password != req.password:
        raise HTTPException(401, "Invalid credentials")
    return create_session(user.username)


@router.post("/refresh")
async def refresh_session(req: RefreshRequest):
    key = next((k for k, s in store.active_sessions.items()
                if s["refresh_token"] == req.refresh_token), None)
    if key is None:
        raise HTTPException(401, "Invalid refresh token")
    old = store.active_sessions.pop(key)
    return create_session(old["username"])
