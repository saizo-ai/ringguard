from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


def camera_entity(camera: str | None) -> str | None:
    if not camera:
        return None
    return camera_entity_map().get(camera)


def camera_entity_map() -> dict[str, str]:
    raw_map = os.environ.get("RINGGUARD_CAMERA_ENTITY_MAP", "{}")
    try:
        value = json.loads(raw_map)
    except json.JSONDecodeError as exc:
        raise RuntimeError("RINGGUARD_CAMERA_ENTITY_MAP must be valid JSON") from exc
    if not isinstance(value, dict):
        raise RuntimeError("RINGGUARD_CAMERA_ENTITY_MAP must be a JSON object")
    return {str(k): str(v) for k, v in value.items()}


def latest_camera_attrs(db_path: Path, entity_id: str) -> dict[str, Any]:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    row = conn.execute(
        """
        select s.state, sa.shared_attrs, s.last_updated_ts
        from states s
        join states_meta sm on sm.metadata_id=s.metadata_id
        join state_attributes sa on sa.attributes_id=s.attributes_id
        where sm.entity_id = ?
        order by s.last_updated_ts desc
        limit 1
        """,
        (entity_id,),
    ).fetchone()
    if row is None:
        raise RuntimeError(f"No Home Assistant state found for {entity_id}")
    attrs = json.loads(row["shared_attrs"])
    return {
        "entity_id": entity_id,
        "state": row["state"],
        "last_updated_ts": row["last_updated_ts"],
        "video_url": attrs.get("video_url"),
        "last_video_id": attrs.get("last_video_id"),
        "friendly_name": attrs.get("friendly_name"),
    }


def download_video(video_url: str, output_path: Path) -> None:
    request = urllib.request.Request(video_url, headers={"User-Agent": "RingGuard/0.1"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            with output_path.open("wb") as f:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    f.write(chunk)
    except urllib.error.HTTPError as exc:
        if exc.code in {403, 404}:
            raise RuntimeError(
                f"Ring video URL returned HTTP {exc.code}. The signed URL likely expired."
            ) from exc
        raise


def extract_frames(video_path: Path, frames_dir: Path, fps: float, max_frames: int) -> list[Path]:
    frames_dir.mkdir(parents=True, exist_ok=True)
    raw_pattern = frames_dir / "frame_%03d.jpg"
    command = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(video_path),
        "-vf",
        f"fps={fps},scale='min(768,iw)':-2",
        "-q:v",
        "3",
        str(raw_pattern),
    ]
    subprocess.run(command, check=True)
    frames = sorted(frames_dir.glob("frame_*.jpg"))
    if len(frames) <= max_frames:
        return frames

    keep_indexes = {
        round(i * (len(frames) - 1) / (max_frames - 1)) for i in range(max_frames)
    }
    selected = []
    for index, frame in enumerate(frames):
        if index in keep_indexes:
            selected.append(frame)
        else:
            frame.unlink()
    return selected
