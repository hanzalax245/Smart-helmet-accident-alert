# =============================================================================
# control_hub/controller.py
# Central Controller — wires the MQTT client, decision engine, and services
# This is the main entry point for the server-side of the system
# =============================================================================

import sys
import os
import logging
import threading

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from config.config import LOG_FILE, TOPIC_ACCIDENT, TOPIC_LOCATION, TOPIC_STATUS
from control_hub.mqtt_client    import HubMQTTClient
from control_hub.decision_engine import DecisionEngine
from subscriber.alert_service   import AlertService
from subscriber.logger_service  import LoggerService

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
logger = logging.getLogger("ControlHub.Controller")


class Controller:
    """
    Top-level orchestrator for the Control Hub.

    Wires together:
      ┌─────────────────────────────────────────────────┐
      │ HubMQTTClient ──► DecisionEngine ──► AlertService│
      │                            └──────► LoggerService│
      └─────────────────────────────────────────────────┘
    """

    def __init__(self):
        self.mqtt_client     = HubMQTTClient()
        self.decision_engine = DecisionEngine()
        self.alert_service   = AlertService()
        self.logger_service  = LoggerService()

        self._setup_hooks()
        self._register_mqtt_handlers()

    # ─── Hook Wiring ──────────────────────────────────────────────────────────

    def _setup_hooks(self):
        """
        Register alert + logging hooks with the decision engine.
        The engine calls these when it makes a decision.
        """
        # Alert hook — fires only for confirmed, non-false-positive accidents
        self.decision_engine.add_alert_hook(self.alert_service.handle_accident)

        # Log hook — fires for every event (accidents, FPs, location updates)
        self.decision_engine.add_log_hook(self.logger_service.log_event)

        logger.info("[Controller] Alert and log hooks registered.")

    # ─── MQTT Topic Routing ───────────────────────────────────────────────────

    def _register_mqtt_handlers(self):
        """
        Map MQTT topics to decision-engine processor methods.
        """
        self.mqtt_client.register_handler(TOPIC_ACCIDENT, self.decision_engine.process_accident)
        self.mqtt_client.register_handler(TOPIC_LOCATION, self.decision_engine.process_location)
        self.mqtt_client.register_handler(TOPIC_STATUS,   self.decision_engine.process_status)

        logger.info("[Controller] MQTT handlers registered for all topics.")

    # ─── Start / Stop ─────────────────────────────────────────────────────────

    def start(self):
        """
        Start the MQTT listener in a background thread so the caller's
        thread is not blocked.
        """
        logger.info("[Controller] Starting Control Hub…")
        thread = threading.Thread(target=self.mqtt_client.start, name="MQTTListener", daemon=True)
        thread.start()
        logger.info("[Controller] Control Hub is running. Listening for helmet events…")
        return thread

    def stop(self):
        """Graceful shutdown of the MQTT client."""
        logger.info("[Controller] Shutting down Control Hub…")
        self.mqtt_client.stop()


# ─── Standalone entry point ───────────────────────────────────────────────────
if __name__ == "__main__":
    import time
    ctrl = Controller()
    ctrl.start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        ctrl.stop()
        logger.info("[Controller] Shutdown complete.")
