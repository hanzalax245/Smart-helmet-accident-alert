# =============================================================================
# utils/validation.py
# Payload validation and false-positive filtering logic
# =============================================================================

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from config.config import (
    IMPACT_HIGH_THRESHOLD,
    IMPACT_MEDIUM_THRESHOLD,
    IMPACT_LOW_THRESHOLD,
)


# ─── Required keys every accident payload must carry ─────────────────────────
REQUIRED_KEYS = {"helmet_id", "accident", "lat", "lon", "impact", "timestamp"}


def validate_payload(data: dict) -> tuple[bool, str]:
    """
    Check that a parsed MQTT payload contains all required fields and
    that the values are within sensible ranges.

    Args:
        data : Parsed JSON dictionary from the MQTT message.

    Returns:
        (is_valid, reason) — reason is an empty string when valid.
    """
    # ── Check all mandatory fields are present ────────────────────────────────
    missing = REQUIRED_KEYS - data.keys()
    if missing:
        return False, f"Missing fields: {missing}"

    # ── Validate GPS coordinates ──────────────────────────────────────────────
    lat = data.get("lat")
    lon = data.get("lon")
    if not (-90 <= lat <= 90):
        return False, f"Latitude out of range: {lat}"
    if not (-180 <= lon <= 180):
        return False, f"Longitude out of range: {lon}"

    # ── Validate impact label ─────────────────────────────────────────────────
    if data.get("impact") not in {"high", "medium", "low"}:
        return False, f"Unknown impact level: {data.get('impact')}"

    return True, ""


def classify_impact(acceleration_ms2: float) -> str:
    """
    Map a raw accelerometer reading to a human-readable impact severity.

    Args:
        acceleration_ms2 : Magnitude of acceleration in m/s².

    Returns:
        'high' | 'medium' | 'low' | 'none'
    """
    if acceleration_ms2 >= IMPACT_HIGH_THRESHOLD:
        return "high"
    elif acceleration_ms2 >= IMPACT_MEDIUM_THRESHOLD:
        return "medium"
    elif acceleration_ms2 >= IMPACT_LOW_THRESHOLD:
        return "low"
    return "none"


def is_false_positive(data: dict) -> bool:
    """
    Apply a simple heuristic to filter out obvious false positives.

    Rules:
      - If impact is 'low'  → likely false positive (pothole, speed-bump).
      - If accident flag is False → not an accident.
      - If acceleration_ms2 key is present and < LOW_THRESHOLD → false positive.

    Args:
        data : Parsed accident payload dict.

    Returns:
        True if this event should be discarded as a false positive.
    """
    if not data.get("accident", False):
        return True  # Not flagged as accident

    impact = data.get("impact", "none")
    if impact == "none":
        return True

    # Use raw acceleration when available for a stricter check
    accel = data.get("acceleration_ms2", None)
    if accel is not None and accel < IMPACT_LOW_THRESHOLD:
        return True  # Below minimum threshold — discard

    # 'low' impact events require manual confirmation; treat as false positive
    # for automated SMS dispatch (the logger still records them)
    if impact == "low":
        return True

    return False
