from fastapi import APIRouter, Depends, Query
from models.store import store
from core.security import get_current_user

router = APIRouter(prefix="/events", tags=["events"])


@router.get("/search")
async def search_events(q: str = Query("", max_length=160), tag: str | None = None,
                        _: str = Depends(get_current_user)):
    results = []
    for evt in store.events.values():
        if tag and tag not in evt.tags:
            continue
        text = f"{evt.title} {evt.description} {' '.join(evt.tags)}"
        if q.casefold() in text.casefold():
            results.append(evt)
    return {"count": len(results), "events": results}
