# =============================================================================
# publisher_2/helmet_device_alt.py
# Helmet Device 2 — MQTT Publisher (alternate / second rider)
# Identical architecture to helmet_device.py; different device ID + simulator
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
    ACCIDENT_CONFIRMATION_DELAY, HELMET_ID_2, LOG_FILE,
)
from publisher_2.sensor_simulator_alt import SensorSimulatorAlt
from utils.json_utils import build_accident_payload, build_status_payload

os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger("HelmetDevice2")


class HelmetDeviceAlt:
    """
    Alternate helmet publisher representing Rider 2.
    Subscribes to the same broker/topics as HelmetDevice (publisher_1)
    to demonstrate multi-publisher support.
    """

    def __init__(self, force_accident_after: int = 12):
        self.helmet_id = HELMET_ID_2
        self.sensor = SensorSimulatorAlt(self.helmet_id)
        self.client = mqtt.Client(client_id=self.helmet_id, protocol=mqtt.MQTTv5)
        self._connected = False
        self._running = True
        self._cancel_alert = False
        self._cycle_count = 0
        self._force_accident_after = force_accident_after

        self.client.on_connect    = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_publish    = self._on_publish

        if MQTT_USERNAME:
            self.client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)

    def _on_connect(self, client, userdata, flags, rc, properties=None):
        if rc == 0:
            self._connected = True
            logger.info(f"[{self.helmet_id}] Connected to broker at {MQTT_BROKER}:{MQTT_PORT}")
            self._publish_status("online")
        else:
            logger.error(f"[{self.helmet_id}] Connection failed — RC: {rc}")

    def _on_disconnect(self, client, userdata, rc, properties=None):
        self._connected = False
        logger.warning(f"[{self.helmet_id}] Disconnected (RC={rc})")

    def _on_publish(self, client, userdata, mid):
        logger.debug(f"[{self.helmet_id}] Message ID {mid} ack'd")

    def connect(self) -> bool:
        for attempt in range(1, MAX_MQTT_RETRIES + 1):
            try:
                logger.info(f"[{self.helmet_id}] Connecting (attempt {attempt}/{MAX_MQTT_RETRIES})…")
                self.client.connect(MQTT_BROKER, MQTT_PORT, MQTT_KEEPALIVE)
                self.client.loop_start()
                time.sleep(2)
                if self._connected:
                    return True
            except Exception as exc:
                wait = MQTT_RETRY_BACKOFF * attempt
                logger.error(f"[{self.helmet_id}] Error: {exc} — retrying in {wait}s")
                time.sleep(wait)
        logger.critical(f"[{self.helmet_id}] All attempts failed.")
        return False

    def _publish_accident(self, lat, lon, impact, accel):
        payload = build_accident_payload(self.helmet_id, lat, lon, impact, accel)
        result = self.client.publish(TOPIC_ACCIDENT, payload, qos=QOS_ACCIDENT)
        if result.rc == mqtt.MQTT_ERR_SUCCESS:
            logger.info(f"[MQTT] [{self.helmet_id}] Accident published → {TOPIC_ACCIDENT}")

    def _publish_location(self, lat, lon):
        payload = build_accident_payload(self.helmet_id, lat, lon, "none", 0.0, accident=False)
        self.client.publish(TOPIC_LOCATION, payload, qos=QOS_LOCATION)

    def _publish_status(self, status):
        battery = self.sensor.read_battery()
        payload = build_status_payload(self.helmet_id, status, battery)
        self.client.publish(TOPIC_STATUS, payload, qos=QOS_STATUS)
        logger.debug(f"[{self.helmet_id}] Status: {status} | Battery: {battery}%")

    def _confirmation_window(self) -> bool:
        self._cancel_alert = False
        logger.warning(
            f"[{self.helmet_id}] ⚠ ACCIDENT DETECTED — "
            f"Alerting in {ACCIDENT_CONFIRMATION_DELAY}s. Cancel if false alarm."
        )
        for remaining in range(ACCIDENT_CONFIRMATION_DELAY, 0, -1):
            if self._cancel_alert:
                return False
            logger.info(f"[{self.helmet_id}] Alert in {remaining}s…")
            time.sleep(1)
        return not self._cancel_alert

    def run(self):
        if not self.connect():
            return
        logger.info(f"[{self.helmet_id}] Loop started.")
        try:
            while self._running:
                self._cycle_count += 1
                force = (self._cycle_count == self._force_accident_after)
                is_accident, accel, impact = self.sensor.detect_accident(force_accident=force)
                lat, lon = self.sensor.generate_location()

                logger.debug(
                    f"[{self.helmet_id}] Cycle {self._cycle_count} "
                    f"accel={accel} impact={impact}"
                )

                if is_accident:
                    logger.warning(f"[{self.helmet_id}] 💥 Accident! Impact={impact.upper()}")
                    if self._confirmation_window():
                        self._publish_accident(lat, lon, impact, accel)
                else:
                    self._publish_location(lat, lon)

                if self._cycle_count % 5 == 0:
                    self._publish_status("online")

                time.sleep(PUBLISH_INTERVAL)
        except KeyboardInterrupt:
            logger.info(f"[{self.helmet_id}] Interrupted.")
        finally:
            self._publish_status("offline")
            self.client.loop_stop()
            self.client.disconnect()

    def stop(self):
        self._running = False


if __name__ == "__main__":
    device = HelmetDeviceAlt(force_accident_after=6)
    device.run()
