from __future__ import annotations

import base64
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from .jsonutil import load_json_object


PROMPT = """These images are sampled from a Ring camera video at one frame per second.

Without assuming anything about the household, family, normal routines, neighborhood, or camera placement, assess how suspicious the visible motion appears.

Use only what is visible in the images. Be conservative about uncertainty.

Return only JSON with this schema:
{
  "suspicion_score": 0,
  "confidence": 0,
  "summary": "",
  "visible_motion": "",
  "suspicion_reason": "",
  "why_suspicious_or_not": "",
  "uncertainties": [],
  "should_text": false
}

Use suspicion_score from 0 to 100, where 0 means clearly ordinary/benign or no meaningful motion, 50 means ambiguous, and 100 means clearly suspicious from visual evidence alone.
Use confidence from 0 to 100.
Make suspicion_reason one concise sentence suitable for a voice alert; include the main visual reason for the score, not household assumptions.
"""


def analyze_frames(frames: list[Path], model: str) -> dict[str, Any]:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return {"skipped": True, "reason": "OPENAI_API_KEY is not set", "model": model}

    content: list[dict[str, Any]] = [{"type": "input_text", "text": PROMPT}]
    for i, frame in enumerate(frames, 1):
        encoded = base64.b64encode(frame.read_bytes()).decode("ascii")
        content.append({"type": "input_text", "text": f"Frame {i}"})
        content.append({"type": "input_image", "image_url": f"data:image/jpeg;base64,{encoded}"})

    request = urllib.request.Request(
        "https://api.openai.com/v1/responses",
        data=json.dumps(
            {
                "model": model,
                "input": [{"role": "user", "content": content}],
                "max_output_tokens": 700,
            }
        ).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            response_data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"OpenAI API error {exc.code}: {body}") from exc

    output_text = extract_output_text(response_data)
    return {
        "skipped": False,
        "model": model,
        "elapsed_seconds": round(time.perf_counter() - started, 3),
        "output_text": output_text,
        "parsed_output": load_json_object(output_text),
    }


def extract_output_text(response: dict[str, Any]) -> str:
    texts: list[str] = []
    for item in response.get("output", []):
        for content in item.get("content", []):
            if content.get("type") in {"output_text", "text"} and "text" in content:
                texts.append(content["text"])
    return "\n".join(texts).strip()
