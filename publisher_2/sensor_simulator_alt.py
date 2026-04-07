# =============================================================================
# publisher_2/sensor_simulator_alt.py
# Alternate sensor simulator for Helmet Device 2
# Uses slightly different randomization profile to represent a second rider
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


class SensorSimulatorAlt:
    """
    Alternate sensor simulator — identical interface to SensorSimulator
    but with a different riding-condition profile (highway vs city road).
    """

    def __init__(self, helmet_id: str):
        self.helmet_id = helmet_id
        # Start at a different region of the GPS bounds
        self._last_lat = random.uniform(GPS_LAT_MIN + 0.1, GPS_LAT_MAX - 0.1)
        self._last_lon = random.uniform(GPS_LON_MIN + 0.1, GPS_LON_MAX - 0.1)

    def read_acceleration(self, force_accident: bool = False) -> float:
        """Highway rider — generally smoother, fewer bumps (0.1 – 3.5 m/s²)."""
        if force_accident:
            return round(random.uniform(IMPACT_HIGH_THRESHOLD * 1.2, IMPACT_HIGH_THRESHOLD * 2.5), 3)
        return round(random.uniform(0.1, 3.5), 3)

    def detect_accident(self, force_accident: bool = False) -> tuple[bool, float, str]:
        accel = self.read_acceleration(force_accident)
        impact = classify_impact(accel)
        is_accident = impact in {"high", "medium"}
        return is_accident, accel, impact

    def generate_location(self) -> tuple[float, float]:
        # Faster drift — simulates highway speed
        self._last_lat += random.uniform(-0.002, 0.002)
        self._last_lon += random.uniform(-0.002, 0.002)
        self._last_lat = max(GPS_LAT_MIN, min(GPS_LAT_MAX, self._last_lat))
        self._last_lon = max(GPS_LON_MIN, min(GPS_LON_MAX, self._last_lon))
        return round(self._last_lat, 6), round(self._last_lon, 6)

    def read_battery(self) -> int:
        return random.randint(40, 95)   # Slightly different battery range
