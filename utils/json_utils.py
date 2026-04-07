# =============================================================================
# utils/json_utils.py
# JSON serialization / deserialization helpers used across all modules
# =============================================================================

import json
from datetime import datetime


def build_accident_payload(
    helmet_id: str,
    lat: float,
    lon: float,
    impact: str,
    acceleration: float,
    accident: bool = True,
) -> str:
    """
    Construct a JSON string representing an accident (or status) event.

    Args:
        helmet_id    : Unique identifier of the helmet device.
        lat          : GPS latitude.
        lon          : GPS longitude.
        impact       : Impact severity label ('high' | 'medium' | 'low').
        acceleration : Raw accelerometer reading in m/s².
        accident     : True if this is an accident event.

    Returns:
        JSON-encoded string ready to publish over MQTT.
    """
    payload = {
        "helmet_id": helmet_id,
        "accident": accident,
        "lat": round(lat, 6),
        "lon": round(lon, 6),
        "impact": impact,
        "acceleration_ms2": round(acceleration, 3),
        "timestamp": datetime.utcnow().isoformat() + "Z",
    }
    return json.dumps(payload)


def build_status_payload(helmet_id: str, status: str, battery_pct: int) -> str:
    """
    Construct a heartbeat / status JSON payload.

    Args:
        helmet_id   : Device identifier.
        status      : 'online' | 'offline' | 'error'.
        battery_pct : Battery percentage (0-100).

    Returns:
        JSON-encoded string.
    """
    payload = {
        "helmet_id": helmet_id,
        "status": status,
        "battery_pct": battery_pct,
        "timestamp": datetime.utcnow().isoformat() + "Z",
    }
    return json.dumps(payload)


def parse_payload(raw: str | bytes) -> dict:
    """
    Safely parse a JSON string or bytes object into a Python dict.

    Args:
        raw : Raw MQTT message payload.

    Returns:
        Parsed dictionary, or empty dict on failure.
    """
    try:
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8")
        return json.loads(raw)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        print(f"[json_utils] Failed to parse payload: {exc}")
        return {}
