from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class AnalysisResult:
    status: str
    summary: str
    labels: list[str]


def analyze_event(event: dict[str, Any]) -> AnalysisResult:
    """Placeholder for Ring camera event analysis.

    Home Assistant can pass event metadata immediately. Video or snapshot
    analysis can be added here once the Ring integration exposes the relevant
    entity IDs and recording URLs for your cameras.
    """
    event_type = str(event.get("event_type") or event.get("type") or "unknown")
    camera = str(event.get("camera") or event.get("entity_id") or "unknown camera")

    labels = []
    if event_type:
        labels.append(event_type)
    if "person" in event_type.lower():
        labels.append("person")
    if "motion" in event_type.lower():
        labels.append("motion")
    labels = list(dict.fromkeys(labels))

    return AnalysisResult(
        status="received",
        summary=f"Received {event_type} event from {camera}.",
        labels=labels,
    )
