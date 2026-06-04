from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class RingEvent(BaseModel):
    source: str = "home_assistant"
    camera: str | None = None
    event_type: str | None = None
    entity_id: str | None = None
    timestamp: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
