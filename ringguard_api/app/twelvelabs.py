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


PROMPT = """This is a short Ring camera video.

Without assuming anything about the household, family, normal routines, neighborhood, or camera placement, assess how suspicious the visible motion appears.

Use only what is visible or audible in the video. Be conservative about uncertainty.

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
"""


def should_run(openai_result: dict[str, Any], low_confidence: int, medium_min: int, medium_max: int) -> tuple[bool, str]:
    parsed = openai_result.get("parsed_output")
    if not isinstance(parsed, dict):
        return True, "OpenAI output was not parseable JSON"
    confidence = number(parsed.get("confidence"))
    score = number(parsed.get("suspicion_score"))
    if confidence < low_confidence:
        return True, f"OpenAI confidence {confidence:g} < {low_confidence}"
    if medium_min <= score <= medium_max:
        return True, f"OpenAI suspicion score {score:g} is in medium range {medium_min}-{medium_max}"
    return False, f"OpenAI confidence {confidence:g}, score {score:g} did not meet fallback thresholds"


def analyze_video(video_path: Path, model: str) -> dict[str, Any]:
    api_key = os.environ.get("TWELVELABS_API_KEY")
    if not api_key:
        return {"skipped": True, "reason": "TWELVELABS_API_KEY is not set", "model": model}

    encoded_video = base64.b64encode(video_path.read_bytes()).decode("ascii")
    payload = {
        "model_name": model,
        "video": {"type": "base64_string", "base64_string": encoded_video},
        "prompt_v2": {"input_text": PROMPT},
        "stream": False,
        "temperature": 0.2,
        "max_tokens": 1024,
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "type": "object",
                "properties": {
                    "suspicion_score": {"type": "integer"},
                    "confidence": {"type": "integer"},
                    "summary": {"type": "string"},
                    "visible_motion": {"type": "string"},
                    "suspicion_reason": {"type": "string"},
                    "why_suspicious_or_not": {"type": "string"},
                    "uncertainties": {"type": "array", "items": {"type": "string"}},
                    "should_text": {"type": "boolean"},
                },
            },
        },
    }
    request = urllib.request.Request(
        "https://api.twelvelabs.io/v1.3/analyze",
        data=json.dumps(payload).encode("utf-8"),
        headers={"x-api-key": api_key, "Content-Type": "application/json"},
        method="POST",
    )
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            response_data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"TwelveLabs API error {exc.code}: {body}") from exc

    output_text = str(response_data.get("data") or response_data.get("text") or "")
    return {
        "skipped": False,
        "model": model,
        "elapsed_seconds": round(time.perf_counter() - started, 3),
        "output_text": output_text,
        "parsed_output": load_json_object(output_text),
    }


def number(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0
