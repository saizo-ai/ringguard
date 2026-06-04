from __future__ import annotations

import base64
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import config


def should_call(openai: dict[str, Any], twelvelabs: dict[str, Any] | None) -> tuple[bool, str]:
    if config.CALL_ALWAYS:
        return True, "RINGGUARD_CALL_ALWAYS=true"
    parsed = [p for p in [openai.get("parsed_output"), (twelvelabs or {}).get("parsed_output")] if isinstance(p, dict)]
    if any(p.get("should_text") is True for p in parsed):
        return True, "A model explicitly set should_text=true"
    max_score = max([score(p) for p in parsed] or [0])
    min_conf = min([confidence(p) for p in parsed] or [100])
    if max_score >= config.CALL_HIGH_SCORE:
        return True, f"max suspicion score {max_score:g} >= {config.CALL_HIGH_SCORE}"
    if max_score >= config.CALL_AMBIGUOUS_SCORE and min_conf < config.TWELVELABS_LOW_CONFIDENCE:
        return True, f"ambiguous high score {max_score:g} with confidence {min_conf:g}"
    return False, f"max suspicion score {max_score:g} did not meet call thresholds"


def call_message(camera: str, openai: dict[str, Any], twelvelabs: dict[str, Any] | None) -> str:
    openai_parsed = openai.get("parsed_output") if isinstance(openai.get("parsed_output"), dict) else {}
    tl_parsed = (twelvelabs or {}).get("parsed_output") if isinstance((twelvelabs or {}).get("parsed_output"), dict) else {}
    reason = openai_parsed.get("suspicion_reason") or tl_parsed.get("suspicion_reason") or "No reason returned."
    return (
        f"RingGuard alert for {camera}. "
        f"OpenAI score {score(openai_parsed):g}, confidence {confidence(openai_parsed):g}. "
        f"TwelveLabs score {score(tl_parsed):g}, confidence {confidence(tl_parsed):g}. "
        f"Reason: {reason}"
    )


def send_twilio_call(message: str) -> dict[str, Any]:
    if config.CALL_DRY_RUN:
        return {"skipped": True, "reason": "RINGGUARD_CALL_DRY_RUN=true", "message": message}

    account_sid = required_env("TWILIO_ACCOUNT_SID")
    auth_token = required_env("TWILIO_AUTH_TOKEN")
    from_number = required_env("TWILIO_FROM_NUMBER")
    to_number = required_env("ALERT_TO_NUMBER")
    twiml = (
        f"<Response><Pause length=\"{config.TWILIO_CALL_PAUSE_SECONDS}\" />"
        f"<Say voice=\"{xml_escape(config.TWILIO_VOICE)}\" language=\"{xml_escape(config.TWILIO_LANGUAGE)}\">"
        f"{xml_escape(message)}</Say></Response>"
    )
    body = urllib.parse.urlencode(
        {"To": to_number, "From": from_number, "Twiml": twiml, "MachineDetection": "Enable"}
    ).encode("utf-8")
    auth = base64.b64encode(f"{account_sid}:{auth_token}".encode("utf-8")).decode("ascii")
    request = urllib.request.Request(
        f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Calls.json",
        data=body,
        headers={"Authorization": f"Basic {auth}", "Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body_text = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Twilio call failed with HTTP {exc.code}: {body_text}") from exc
    return {k: data.get(k) for k in ["sid", "status", "direction", "from", "to"]}


def recently_called(camera: str, state_path: Path) -> bool:
    if not state_path.exists():
        return False
    state = json.loads(state_path.read_text(encoding="utf-8"))
    last_called = state.get(camera)
    if not last_called:
        return False
    age = datetime.now(timezone.utc).timestamp() - float(last_called)
    return age < config.CALL_DEDUPE_SECONDS


def mark_called(camera: str, state_path: Path) -> None:
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}
    state[camera] = datetime.now(timezone.utc).timestamp()
    state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")


def score(parsed: dict[str, Any]) -> float:
    return float(parsed.get("suspicion_score") or 0)


def confidence(parsed: dict[str, Any]) -> float:
    return float(parsed.get("confidence") or 0)


def required_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def xml_escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )
