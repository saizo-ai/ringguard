from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def read_recent_events(event_log: Path, limit: int = 20) -> list[dict[str, Any]]:
    if not event_log.exists():
        return []

    lines = event_log.read_text(encoding="utf-8").splitlines()
    records: list[dict[str, Any]] = []
    for line in lines[-limit:]:
        if not line.strip():
            continue
        records.append(json.loads(line))
    return records
