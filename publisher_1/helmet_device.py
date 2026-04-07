# =============================================================================
# publisher_1/helmet_device.py
# Helmet Device 1 — MQTT Publisher
# Reads sensors, detects accidents, and publishes structured JSON payloads
# =============================================================================

import sys
import os
import time
import logging
import threading

import paho.mqtt.client as mqtt

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from config.config import (
    MQTT_BROKER, MQTT_PORT, MQTT_USERNAME, MQTT_PASSWORD, MQTT_KEEPALIVE,
    TOPIC_ACCIDENT, TOPIC_LOCATION, TOPIC_STATUS,
    QOS_ACCIDENT, QOS_LOCATION, QOS_STATUS,
    PUBLISH_INTERVAL, MAX_MQTT_RETRIES, MQTT_RETRY_BACKOFF,
    ACCIDENT_CONFIRMATION_DELAY, HELMET_ID_1, LOG_FILE,
)
from publisher_1.sensor_simulator import SensorSimulator
from utils.json_utils import build_accident_payload, build_status_payload

# ─── Logging setup ────────────────────────────────────────────────────────────
os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger("HelmetDevice1")


class HelmetDevice:
    """
    Represents the embedded software running on Smart Helmet #1.

    Responsibilities:
      - Connect to the MQTT broker with retry logic.
      - Continuously read simulated sensor data.
      - Publish accident payloads with a confirmation window.
      - Send periodic heartbeats on helmet/status.
    """

    def __init__(self, force_accident_after: int = 8):
        """
        Args:
            force_accident_after : Number of normal cycles before forcing
                                   a simulated accident (for demo purposes).
        """
        self.helmet_id = HELMET_ID_1
        self.sensor = SensorSimulator(self.helmet_id)
        self.client = mqtt.Client(client_id=self.helmet_id, protocol=mqtt.MQTTv5)
        self._connected = False
        self._running = True
        self._cancel_alert = False          # Set True within confirmation window
        self._cycle_count = 0
        self._force_accident_after = force_accident_after

        # Wire up MQTT callbacks
        self.client.on_connect    = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_publish    = self._on_publish

        # Credentials (empty strings if broker has no auth)
        if MQTT_USERNAME:
            self.client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)

    # ─── MQTT Callbacks ───────────────────────────────────────────────────────

    def _on_connect(self, client, userdata, flags, rc, properties=None):
        if rc == 0:
            self._connected = True
            logger.info(f"[{self.helmet_id}] Connected to MQTT broker at {MQTT_BROKER}:{MQTT_PORT}")
            # Publish initial status
            self._publish_status("online")
        else:
            logger.error(f"[{self.helmet_id}] Connection failed — RC: {rc}")

    def _on_disconnect(self, client, userdata, rc, properties=None):
        self._connected = False
        logger.warning(f"[{self.helmet_id}] Disconnected from broker (RC={rc})")

    def _on_publish(self, client, userdata, mid):
        logger.debug(f"[{self.helmet_id}] Message ID {mid} acknowledged by broker")

    # ─── Connection with Retry ────────────────────────────────────────────────

    def connect(self):
        """
        Attempt to connect to the MQTT broker.
        Retries up to MAX_MQTT_RETRIES times with exponential backoff.
        """
        for attempt in range(1, MAX_MQTT_RETRIES + 1):
            try:
                logger.info(f"[{self.helmet_id}] Connecting to broker (attempt {attempt}/{MAX_MQTT_RETRIES})...")
                self.client.connect(MQTT_BROKER, MQTT_PORT, MQTT_KEEPALIVE)
                self.client.loop_start()        # Background network thread
                time.sleep(2)                   # Allow time for on_connect callback
                if self._connected:
                    return True
            except Exception as exc:
                wait = MQTT_RETRY_BACKOFF * attempt
                logger.error(f"[{self.helmet_id}] Connection error: {exc} — retrying in {wait}s")
                time.sleep(wait)

        logger.critical(f"[{self.helmet_id}] All connection attempts failed. Exiting.")
        return False

    # ─── Publishing Helpers ───────────────────────────────────────────────────

    def _publish_accident(self, lat: float, lon: float, impact: str, accel: float):
        """
        Build and publish an accident payload to TOPIC_ACCIDENT.
        """
        payload = build_accident_payload(self.helmet_id, lat, lon, impact, accel)
        result = self.client.publish(TOPIC_ACCIDENT, payload, qos=QOS_ACCIDENT)
        if result.rc == mqtt.MQTT_ERR_SUCCESS:
            logger.info(f"[MQTT] Accident message published → topic: {TOPIC_ACCIDENT}")
        else:
            logger.error(f"[MQTT] Publish failed — RC: {result.rc}")

    def _publish_location(self, lat: float, lon: float):
        """Publish a lightweight location update."""
        payload = build_accident_payload(
            self.helmet_id, lat, lon, "none", 0.0, accident=False
        )
        self.client.publish(TOPIC_LOCATION, payload, qos=QOS_LOCATION)

    def _publish_status(self, status: str):
        """Publish a heartbeat / status message."""
        battery = self.sensor.read_battery()
        payload = build_status_payload(self.helmet_id, status, battery)
        self.client.publish(TOPIC_STATUS, payload, qos=QOS_STATUS)
        logger.debug(f"[{self.helmet_id}] Status published: {status} | Battery: {battery}%")

    # ─── Accident Confirmation Window ─────────────────────────────────────────

    def _confirmation_window(self) -> bool:
        """
        Wait ACCIDENT_CONFIRMATION_DELAY seconds.
        During this window a rider can press a button to cancel the alert.

        In simulation the cancel is triggered automatically on odd cycles
        to demonstrate the cancellation flow.

        Returns:
            True  → proceed with alert dispatch
            False → alert cancelled
        """
        self._cancel_alert = False
        logger.warning(
            f"[{self.helmet_id}] ⚠ ACCIDENT DETECTED — "
            f"sending alert in {ACCIDENT_CONFIRMATION_DELAY}s. "
            f"Cancel within window if false alarm."
        )

        # Simulate a rider pressing the cancel button on even demo cycles
        if self._cycle_count % 6 == 0:
            def _simulate_cancel():
                time.sleep(3)   # Rider responds after 3 seconds
                self._cancel_alert = True
                logger.info(f"[{self.helmet_id}] 🛑 Alert CANCELLED by rider within window.")
            threading.Thread(target=_simulate_cancel, daemon=True).start()

        for remaining in range(ACCIDENT_CONFIRMATION_DELAY, 0, -1):
            if self._cancel_alert:
                return False
            logger.info(f"[{self.helmet_id}] Alert dispatching in {remaining}s…")
            time.sleep(1)

        return not self._cancel_alert

    # ─── Main Sensor Loop ─────────────────────────────────────────────────────

    def run(self):
        """
        Main loop: read sensors every PUBLISH_INTERVAL seconds,
        detect accidents, and publish appropriate MQTT messages.
        """
        if not self.connect():
            return

        logger.info(f"[{self.helmet_id}] Sensor loop started. Publishing every {PUBLISH_INTERVAL}s.")

        try:
            while self._running:
                self._cycle_count += 1

                # Force a simulated accident after N normal cycles (demo)
                force = (self._cycle_count == self._force_accident_after)

                # ── Read sensors ──────────────────────────────────────────────
                is_accident, accel, impact = self.sensor.detect_accident(force_accident=force)
                lat, lon = self.sensor.generate_location()

                logger.debug(
                    f"[{self.helmet_id}] Cycle {self._cycle_count} — "
                    f"accel={accel} m/s², impact={impact}, accident={is_accident}"
                )

                if is_accident:
                    logger.warning(f"[{self.helmet_id}] 💥 Accident detected! Impact: {impact.upper()}")

                    # ── Confirmation window (cancel option) ───────────────────
                    proceed = self._confirmation_window()

                    if proceed:
                        self._publish_accident(lat, lon, impact, accel)
                    else:
                        logger.info(f"[{self.helmet_id}] Alert suppressed — false alarm confirmed by rider.")
                else:
                    # ── Normal operation — just send location heartbeat ───────
                    self._publish_location(lat, lon)

                # ── Heartbeat every 5 cycles ──────────────────────────────────
                if self._cycle_count % 5 == 0:
                    self._publish_status("online")

                time.sleep(PUBLISH_INTERVAL)

        except KeyboardInterrupt:
            logger.info(f"[{self.helmet_id}] Shutting down…")
        finally:
            self._publish_status("offline")
            self.client.loop_stop()
            self.client.disconnect()
            logger.info(f"[{self.helmet_id}] Disconnected cleanly.")

    def stop(self):
        """Signal the run loop to terminate gracefully."""
        self._running = False


# ─── Entry point (run this file directly for standalone testing) ──────────────
if __name__ == "__main__":
    device = HelmetDevice(force_accident_after=5)
    device.run()
