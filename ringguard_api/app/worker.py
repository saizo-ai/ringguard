from __future__ import annotations

import json
import time
from pathlib import Path

from . import config
from .processor import process_event


def main() -> int:
    config.EVENT_DIR.mkdir(parents=True, exist_ok=True)
    processed_path = config.EVENT_DIR / "processed-worker-ids.txt"
    processed = set(processed_path.read_text(encoding="utf-8").splitlines()) if processed_path.exists() else set()
    print("RingGuard worker started", flush=True)

    while True:
        for record in read_queue(config.EVENT_QUEUE):
            event_id = record.get("id")
            if not event_id or event_id in processed:
                continue
            age = time.time() - iso_to_ts(record["received_at"])
            if age < config.PROCESSING_DELAY_SECONDS:
                continue
            try:
                print(f"processing event {event_id} camera={record['event'].get('camera')}", flush=True)
                process_event(record)
                processed.add(event_id)
                append_line(processed_path, event_id)
            except Exception as exc:
                print(f"event {event_id} failed: {exc}", flush=True)
        time.sleep(5)


def read_queue(path: Path) -> list[dict]:
    if not path.exists():
        return []
    records = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            records.append(json.loads(line))
    return records


def append_line(path: Path, text: str) -> None:
    with path.open("a", encoding="utf-8") as f:
        f.write(text + "\n")


def iso_to_ts(value: str) -> float:
    from datetime import datetime

    return datetime.fromisoformat(value).timestamp()


if __name__ == "__main__":
    raise SystemExit(main())
