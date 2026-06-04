from __future__ import annotations

import json
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import FastAPI

from . import config
from .analyzer import analyze_event
from .events import read_recent_events
from .models import RingEvent


app = FastAPI(title="RingGuard API")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/events/ring")
def receive_ring_event(event: RingEvent) -> dict[str, Any]:
    event_id = str(uuid4())
    received_at = datetime.now(timezone.utc).isoformat()
    event_data = event.model_dump()

    analysis = analyze_event(event_data)
    record = {
        "id": event_id,
        "received_at": received_at,
        "event": event_data,
        "analysis": analysis.__dict__,
    }

    config.EVENT_DIR.mkdir(parents=True, exist_ok=True)
    with config.EVENT_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=True) + "\n")
    with config.EVENT_QUEUE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=True) + "\n")

    return record


@app.get("/events/recent")
def recent_events(limit: int = 20) -> dict[str, Any]:
    safe_limit = max(1, min(limit, 100))
    return {
        "count": safe_limit,
        "events": read_recent_events(config.EVENT_LOG, safe_limit),
    }
