# =============================================================================
# publisher_1/sensor_simulator.py
# Simulates accelerometer + GPS hardware for Helmet Device 1
# In production replace these functions with real sensor SDK calls
# =============================================================================

import random
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from config.config import (
    GPS_LAT_MIN, GPS_LAT_MAX,
    GPS_LON_MIN, GPS_LON_MAX,
    IMPACT_HIGH_THRESHOLD,
)
from utils.validation import classify_impact


class SensorSimulator:
    """
    Simulates an MPU-6050 accelerometer and a GPS module.

    In normal riding conditions, acceleration stays in the 0–3 m/s² range.
    When force_accident=True is passed, a spike above the HIGH threshold
    is generated to emulate a crash.
    """

    def __init__(self, helmet_id: str):
        self.helmet_id = helmet_id
        self._last_lat = random.uniform(GPS_LAT_MIN, GPS_LAT_MAX)
        self._last_lon = random.uniform(GPS_LON_MIN, GPS_LON_MAX)

    # ─── Accelerometer ────────────────────────────────────────────────────────

    def read_acceleration(self, force_accident: bool = False) -> float:
        """
        Return a simulated acceleration magnitude in m/s².

        Args:
            force_accident : If True, generate a crash-level spike.

        Returns:
            Acceleration float (m/s²).
        """
        if force_accident:
            # Simulate a crash: spike well above HIGH threshold
            return round(random.uniform(IMPACT_HIGH_THRESHOLD, IMPACT_HIGH_THRESHOLD * 2), 3)
        else:
            # Normal riding — occasional bumps up to ~5 m/s²
            return round(random.uniform(0.1, 5.0), 3)

    def detect_accident(self, force_accident: bool = False) -> tuple[bool, float, str]:
        """
        Decide whether sensor data constitutes an accident.

        Args:
            force_accident : Bypass randomness and force a HIGH-impact event.

        Returns:
            (is_accident, acceleration, impact_label)
        """
        accel = self.read_acceleration(force_accident)
        impact = classify_impact(accel)
        is_accident = impact in {"high", "medium"}
        return is_accident, accel, impact

    # ─── GPS ──────────────────────────────────────────────────────────────────

    def generate_location(self) -> tuple[float, float]:
        """
        Return a simulated GPS coordinate pair.
        Small drift applied each call to mimic movement.

        Returns:
            (latitude, longitude)
        """
        # Apply a tiny random walk to simulate the helmet moving
        self._last_lat += random.uniform(-0.001, 0.001)
        self._last_lon += random.uniform(-0.001, 0.001)

        # Clamp to configured bounds
        self._last_lat = max(GPS_LAT_MIN, min(GPS_LAT_MAX, self._last_lat))
        self._last_lon = max(GPS_LON_MIN, min(GPS_LON_MAX, self._last_lon))

        return round(self._last_lat, 6), round(self._last_lon, 6)

    # ─── Battery ──────────────────────────────────────────────────────────────

    def read_battery(self) -> int:
        """Simulate battery percentage (slowly draining)."""
        return random.randint(60, 100)
