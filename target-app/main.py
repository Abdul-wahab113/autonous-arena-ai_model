import asyncio
import json
import logging
import os
import time
import traceback
import uuid
from core.release import read_release
from contextlib import asynccontextmanager

import psutil
import redis.asyncio as redis
from redis.exceptions import RedisError
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from core.timing import provider_seconds
from routes import auth, events, bookings
from models.store import store

log = logging.getLogger(__name__)
process = psutil.Process()
SCENARIOS = {"search": "/events/search", "session": "/auth/refresh",
             "inventory": "/bookings/reserve", "refund": "/bookings/cancel"}
scenario = os.getenv("QA_SCENARIO", "off")
INSTANCE = uuid.uuid4().hex
RELEASE_KEY = "arena:release:" + INSTANCE


@asynccontextmanager
async def lifespan(app):
    url = os.getenv("REDIS_URL")
    app.state.bus = redis.from_url(url, socket_connect_timeout=0.3, socket_timeout=0.3) if url else None
    try:
        yield
    finally:
        if app.state.bus:
            await app.state.bus.aclose()


app = FastAPI(title="TicketVault API", version="1.1.0", lifespan=lifespan)


@app.middleware("http")
async def telemetry_middleware(request: Request, call_next):
    path = request.url.path
    if path == "/health":
        return await call_next(request)
    start = time.perf_counter()
    before = process.memory_info().rss
    size = len(await request.body()) + len(request.scope.get("query_string", b""))
    case = request.headers.get("x-arena-case")
    demo = path == SCENARIOS.get(case) and scenario in {"auto", case}
    seed = request.headers.get("x-arena-seed", "")
    bus = getattr(app.state, "bus", None)
    release = None
    trace = None
    try:
        if demo:
            if bus:
                try:
                    release = read_release(await bus.get(RELEASE_KEY))
                except (RedisError, OSError):
                    log.warning("Using built-in timing implementation")
            seconds = 7 / release["divisor"] if release else provider_seconds(7)
            await asyncio.sleep(min(0.7, max(0, seconds)))
        response = await call_next(request)
        if release:
            response.headers["x-arena-release"] = release["issue"]
    except Exception as exc:
        trace = "".join(traceback.format_tb(exc.__traceback__, limit=-6)) + type(exc).__name__
        response = JSONResponse({"detail": "Internal Server Error"}, status_code=500)

    event = {
        "timestamp": time.time(), "method": request.method, "endpoint": path,
        "status_code": response.status_code, "latency_ms": round((time.perf_counter()-start)*1000, 3),
        "payload_bytes": size, "active_sessions": len(store.active_sessions),
        "memory_delta_mb": round((process.memory_info().rss-before) / 1048576, 4),
        "error_trace": trace, "scenario": case if demo else None,
        "seed": int(seed) if demo and seed.isascii() and seed.isdecimal() and len(seed) <= 10 else None,
        "release": release["issue"] if release else None,
        "source": "baseline" if request.headers.get("x-arena-source") == "baseline" else "request",
    }
    if bus:
        try:
            await bus.publish("telemetry_stream", json.dumps(event))
        except (RedisError, OSError):
            log.warning("Telemetry temporarily unavailable")
    return response


app.include_router(auth.router)
app.include_router(events.router)
app.include_router(bookings.router)


@app.get("/health")
async def health_check():
    bus = getattr(app.state, "bus", None)
    release = None
    if bus:
        try:
            release = read_release(await bus.get(RELEASE_KEY))
        except (RedisError, OSError):
            pass
    return {"status": "ok", "active_sessions": len(store.active_sessions), "instance": INSTANCE,
            "release": release["issue"] if release else None}
