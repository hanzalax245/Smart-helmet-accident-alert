# =============================================================================
# subscriber/mqtt_listener.py
# Standalone MQTT listener — can run independently of the Control Hub
# Useful for debugging raw MQTT traffic or feeding a separate analytics pipeline
# =============================================================================

import sys
import os
import time
import logging

import paho.mqtt.client as mqtt

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from config.config import (
    MQTT_BROKER, MQTT_PORT, MQTT_USERNAME, MQTT_PASSWORD, MQTT_KEEPALIVE,
    TOPIC_ACCIDENT, TOPIC_LOCATION, TOPIC_STATUS,
    MAX_MQTT_RETRIES, MQTT_RETRY_BACKOFF, LOG_FILE,
)
from utils.json_utils import parse_payload

os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger("Subscriber.MQTTListener")


class MQTTListener:
    """
    Lightweight standalone listener that prints every incoming MQTT message.
    Use this for:
      - Debugging raw payloads from helmet devices.
      - Verifying QoS delivery.
      - Feeding a secondary analytics consumer.
    """

    def __init__(self):
        self.client = mqtt.Client(client_id="standalone-listener", protocol=mqtt.MQTTv5)
        self._connected = False

        self.client.on_connect    = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message    = self._on_message

        if MQTT_USERNAME:
            self.client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)

    # ─── MQTT Callbacks ───────────────────────────────────────────────────────

    def _on_connect(self, client, userdata, flags, rc, properties=None):
        if rc == 0:
            self._connected = True
            logger.info("[Listener] Connected to broker.")
            client.subscribe(TOPIC_ACCIDENT, qos=2)
            client.subscribe(TOPIC_LOCATION, qos=1)
            client.subscribe(TOPIC_STATUS,   qos=0)
            logger.info("[Listener] Subscribed to all helmet topics.")
        else:
            logger.error(f"[Listener] Connect failed RC={rc}")

    def _on_disconnect(self, client, userdata, rc, properties=None):
        self._connected = False
        logger.warning(f"[Listener] Disconnected RC={rc}")

    def _on_message(self, client, userdata, message):
        data = parse_payload(message.payload)
        topic = message.topic
        helmet = data.get("helmet_id", "?")

        if topic == TOPIC_ACCIDENT and data.get("accident"):
            logger.warning(
                f"[Listener] 💥 ACCIDENT on {topic} | "
                f"Helmet={helmet} | Impact={data.get('impact')} | "
                f"({data.get('lat')},{data.get('lon')})"
            )
        elif topic == TOPIC_STATUS:
            logger.info(
                f"[Listener] 💚 STATUS   | Helmet={helmet} | "
                f"{data.get('status')} | Battery={data.get('battery_pct')}%"
            )
        else:
            logger.debug(
                f"[Listener] 📍 LOCATION | Helmet={helmet} | "
                f"({data.get('lat')},{data.get('lon')})"
            )

    # ─── Start ────────────────────────────────────────────────────────────────

    def start(self):
        """Connect and block indefinitely, reconnecting if needed."""
        for attempt in range(1, MAX_MQTT_RETRIES + 1):
            try:
                self.client.connect(MQTT_BROKER, MQTT_PORT, MQTT_KEEPALIVE)
                self.client.loop_forever()   # Blocking — handles reconnects internally
                break
            except Exception as exc:
                wait = MQTT_RETRY_BACKOFF * attempt
                logger.error(f"[Listener] Error: {exc} — retry in {wait}s")
                time.sleep(wait)


if __name__ == "__main__":
    listener = MQTTListener()
    listener.start()
