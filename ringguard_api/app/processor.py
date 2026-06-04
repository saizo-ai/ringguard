from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import alerts, config, media, openai_vision, twelvelabs


def process_event(record: dict[str, Any]) -> dict[str, Any]:
    started = time.perf_counter()
    event = record["event"]
    camera = str(event.get("camera") or "unknown")
    run_dir = config.ANALYSIS_DIR / f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{camera}-{record['id'][:8]}"
    frames_dir = run_dir / "frames"
    run_dir.mkdir(parents=True, exist_ok=True)

    entity_id = media.camera_entity(camera)
    if not entity_id:
        raise RuntimeError(f"No camera entity mapping for {camera}")

    attrs = media.latest_camera_attrs(config.HA_DB_PATH, entity_id)
    video_url = attrs.pop("video_url")
    if not video_url:
        raise RuntimeError(f"No video_url currently available for {entity_id}")

    video_path = run_dir / "clip.mp4"
    media.download_video(video_url, video_path)
    frames = media.extract_frames(video_path, frames_dir, config.FRAME_FPS, config.MAX_FRAMES)

    openai = openai_vision.analyze_frames(frames, config.OPENAI_MODEL)
    should_tl, tl_reason = twelvelabs.should_run(
        openai,
        config.TWELVELABS_LOW_CONFIDENCE,
        config.TWELVELABS_MEDIUM_SCORE_MIN,
        config.TWELVELABS_MEDIUM_SCORE_MAX,
    )
    tl_result = twelvelabs.analyze_video(video_path, config.TWELVELABS_MODEL) if should_tl else {
        "skipped": True,
        "reason": tl_reason,
        "model": config.TWELVELABS_MODEL,
    }

    call_needed, call_reason = alerts.should_call(openai, tl_result)
    call_result: dict[str, Any] = {"skipped": True, "reason": call_reason}
    if call_needed:
        state_path = config.EVENT_DIR / "call-state.json"
        if alerts.recently_called(camera, state_path):
            call_result = {"skipped": True, "reason": f"deduped for {camera}"}
        else:
            call_result = alerts.send_twilio_call(alerts.call_message(camera, openai, tl_result))
            alerts.mark_called(camera, state_path)

    result = {
        "event_record": record,
        "camera_state": attrs,
        "video_path": str(video_path),
        "frames": [str(p) for p in frames],
        "openai": openai,
        "twelvelabs": tl_result,
        "call": call_result,
        "timings_seconds": {"total": round(time.perf_counter() - started, 3)},
    }
    (run_dir / "analysis.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result
