# =============================================================================
# control_hub/mqtt_client.py
# Managed MQTT subscriber client for the Control Hub
# Handles connection, subscription, reconnection, and message dispatching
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
    QOS_ACCIDENT, QOS_LOCATION, QOS_STATUS,
    MAX_MQTT_RETRIES, MQTT_RETRY_BACKOFF, LOG_FILE,
)
from utils.json_utils import parse_payload

logger = logging.getLogger("ControlHub.MQTTClient")


class HubMQTTClient:
    """
    MQTT client wrapper for the Control Hub.

    Subscribes to all helmet topics and routes incoming messages to
    registered handler callbacks.

    Usage:
        client = HubMQTTClient()
        client.register_handler("helmet/accident", my_callback)
        client.start()
    """

    def __init__(self):
        self._handlers: dict[str, list] = {}   # topic → [callback, ...]
        self._connected = False
        self._running = True

        self.client = mqtt.Client(client_id="control-hub-subscriber", protocol=mqtt.MQTTv5)
        self.client.on_connect    = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message    = self._on_message

        if MQTT_USERNAME:
            self.client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)

    # ─── Handler Registration ─────────────────────────────────────────────────

    def register_handler(self, topic: str, callback):
        """
        Register a callback for a specific MQTT topic.

        Args:
            topic    : The MQTT topic string (exact or wildcard).
            callback : Function with signature fn(topic: str, data: dict).
        """
        self._handlers.setdefault(topic, []).append(callback)
        logger.debug(f"Handler registered for topic: {topic}")

    # ─── MQTT Callbacks ───────────────────────────────────────────────────────

    def _on_connect(self, client, userdata, flags, rc, properties=None):
        if rc == 0:
            self._connected = True
            logger.info(f"[ControlHub] Connected to broker {MQTT_BROKER}:{MQTT_PORT}")
            # Subscribe to all helmet topics
            client.subscribe(TOPIC_ACCIDENT, qos=QOS_ACCIDENT)
            client.subscribe(TOPIC_LOCATION, qos=QOS_LOCATION)
            client.subscribe(TOPIC_STATUS,   qos=QOS_STATUS)
            logger.info("[ControlHub] Subscribed to: helmet/accident, helmet/location, helmet/status")
        else:
            logger.error(f"[ControlHub] MQTT connect failed — RC: {rc}")

    def _on_disconnect(self, client, userdata, rc, properties=None):
        self._connected = False
        logger.warning(f"[ControlHub] Disconnected (RC={rc}). Will attempt reconnect…")
        # Reconnection is handled in start() loop

    def _on_message(self, client, userdata, message):
        """
        Deserialize the incoming payload and dispatch to topic handlers.
        """
        topic = message.topic
        data = parse_payload(message.payload)

        if not data:
            logger.warning(f"[ControlHub] Empty or malformed payload on {topic}")
            return

        logger.debug(f"[ControlHub] Message on {topic}: {data}")

        # Dispatch to every handler registered for this topic
        for registered_topic, callbacks in self._handlers.items():
            # Simple wildcard: '#' matches everything, '+' matches one level
            if self._topic_matches(registered_topic, topic):
                for cb in callbacks:
                    try:
                        cb(topic, data)
                    except Exception as exc:
                        logger.error(f"[ControlHub] Handler error for {topic}: {exc}")

    @staticmethod
    def _topic_matches(pattern: str, topic: str) -> bool:
        """Minimal MQTT topic pattern matcher (supports # and +)."""
        if pattern == "#":
            return True
        p_parts = pattern.split("/")
        t_parts = topic.split("/")
        if len(p_parts) != len(t_parts) and p_parts[-1] != "#":
            return False
        for p, t in zip(p_parts, t_parts):
            if p == "#":
                return True
            if p != "+" and p != t:
                return False
        return True

    # ─── Connection Management ────────────────────────────────────────────────

    def connect(self) -> bool:
        """Connect with retry/backoff. Returns True on success."""
        for attempt in range(1, MAX_MQTT_RETRIES + 1):
            try:
                logger.info(f"[ControlHub] Connect attempt {attempt}/{MAX_MQTT_RETRIES}…")
                self.client.connect(MQTT_BROKER, MQTT_PORT, MQTT_KEEPALIVE)
                self.client.loop_start()
                time.sleep(2)
                if self._connected:
                    return True
            except Exception as exc:
                wait = MQTT_RETRY_BACKOFF * attempt
                logger.error(f"[ControlHub] Connect error: {exc} — retry in {wait}s")
                time.sleep(wait)
        return False

    def start(self):
        """
        Connect and block, re-connecting if the broker drops.
        Call this from a dedicated thread.
        """
        if not self.connect():
            logger.critical("[ControlHub] Cannot connect to broker. Giving up.")
            return

        # Keep the loop alive; reconnect if broker goes away
        while self._running:
            if not self._connected:
                logger.info("[ControlHub] Attempting reconnection…")
                try:
                    self.client.reconnect()
                    time.sleep(3)
                except Exception as exc:
                    logger.error(f"[ControlHub] Reconnect failed: {exc}")
                    time.sleep(MQTT_RETRY_BACKOFF * 2)
            time.sleep(1)

    def stop(self):
        """Graceful shutdown."""
        self._running = False
        self.client.loop_stop()
        self.client.disconnect()
        logger.info("[ControlHub] MQTT client stopped.")
