from __future__ import annotations

import os
from pathlib import Path


DATA_DIR = Path(os.environ.get("RINGGUARD_DATA_DIR", "/data"))
EVENT_DIR = Path(os.environ.get("RINGGUARD_EVENT_DIR", str(DATA_DIR / "events")))
EVENT_LOG = EVENT_DIR / "events.jsonl"
EVENT_QUEUE = EVENT_DIR / "queue.jsonl"
ANALYSIS_DIR = DATA_DIR / "analysis-runs"
HA_DB_PATH = Path(os.environ.get("RINGGUARD_HA_DB_PATH", "/ha-config/home-assistant_v2.db"))

OPENAI_MODEL = os.environ.get("RINGGUARD_VISION_MODEL", "gpt-5.4-mini")
TWELVELABS_MODEL = os.environ.get("RINGGUARD_TWELVELABS_MODEL", "pegasus1.5")

PROCESSING_DELAY_SECONDS = int(os.environ.get("RINGGUARD_PROCESSING_DELAY_SECONDS", "20"))
MAX_FRAMES = int(os.environ.get("RINGGUARD_MAX_FRAMES", "24"))
FRAME_FPS = float(os.environ.get("RINGGUARD_FRAME_FPS", "1"))

TWELVELABS_LOW_CONFIDENCE = int(os.environ.get("RINGGUARD_TWELVELABS_LOW_CONFIDENCE", "70"))
TWELVELABS_MEDIUM_SCORE_MIN = int(os.environ.get("RINGGUARD_TWELVELABS_MEDIUM_SCORE_MIN", "35"))
TWELVELABS_MEDIUM_SCORE_MAX = int(os.environ.get("RINGGUARD_TWELVELABS_MEDIUM_SCORE_MAX", "75"))

CALL_HIGH_SCORE = int(os.environ.get("RINGGUARD_CALL_HIGH_SCORE", "80"))
CALL_AMBIGUOUS_SCORE = int(os.environ.get("RINGGUARD_CALL_AMBIGUOUS_SCORE", "65"))
CALL_ALWAYS = os.environ.get("RINGGUARD_CALL_ALWAYS", "false").lower() in {"1", "true", "yes"}
CALL_DEDUPE_SECONDS = int(os.environ.get("RINGGUARD_CALL_DEDUPE_SECONDS", "600"))
CALL_DRY_RUN = os.environ.get("RINGGUARD_CALL_DRY_RUN", "true").lower() in {"1", "true", "yes"}

TWILIO_VOICE = os.environ.get("TWILIO_TTS_VOICE", "Google.en-US-Chirp3-HD-Aoede")
TWILIO_LANGUAGE = os.environ.get("TWILIO_TTS_LANGUAGE", "en-US")
TWILIO_CALL_PAUSE_SECONDS = int(os.environ.get("TWILIO_CALL_PAUSE_SECONDS", "1"))
