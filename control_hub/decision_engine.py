# =============================================================================
# control_hub/decision_engine.py
# Validates incoming accident events and decides which actions to take
# Sits between the MQTT client and the alert/logging services
# =============================================================================

import sys
import os
import logging
from typing import Callable

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from utils.validation import validate_payload, is_false_positive

logger = logging.getLogger("ControlHub.DecisionEngine")


class DecisionEngine:
    """
    Evaluates validated MQTT payloads and dispatches to registered action hooks.

    Separation of concerns:
      - Validation  : Is the payload structurally correct?
      - FP Filtering: Is this a genuine accident or sensor noise?
      - Dispatch    : Call the registered alert / log hooks.

    External services (SMS, logger) register themselves via `add_alert_hook`
    and `add_log_hook` — the engine never imports them directly.
    """

    def __init__(self):
        self._alert_hooks: list[Callable[[dict], None]] = []
        self._log_hooks:   list[Callable[[dict], None]] = []

    # ─── Hook Registration ────────────────────────────────────────────────────

    def add_alert_hook(self, fn: Callable[[dict], None]):
        """
        Register a function to be called when a genuine accident is confirmed.
        Signature: fn(payload_dict) → None
        """
        self._alert_hooks.append(fn)
        logger.debug(f"Alert hook registered: {fn.__name__}")

    def add_log_hook(self, fn: Callable[[dict], None]):
        """
        Register a function called for ALL events (alerts AND false positives).
        Signature: fn(payload_dict) → None
        """
        self._log_hooks.append(fn)
        logger.debug(f"Log hook registered: {fn.__name__}")

    # ─── Core Decision Logic ──────────────────────────────────────────────────

    def process_accident(self, topic: str, data: dict):
        """
        Entry point called by the MQTT client for every helmet/accident message.

        Steps:
          1. Validate payload schema.
          2. Check for false positive.
          3. If genuine → trigger alert hooks.
          4. Always → trigger log hooks.

        Args:
            topic : MQTT topic the message arrived on.
            data  : Parsed JSON dictionary from the helmet.
        """
        logger.info(f"[DecisionEngine] Processing accident from {data.get('helmet_id', 'UNKNOWN')}")

        # ── Step 1: Schema validation ─────────────────────────────────────────
        is_valid, reason = validate_payload(data)
        if not is_valid:
            logger.warning(f"[DecisionEngine] Invalid payload — {reason}. Dropping.")
            return

        # ── Step 2: False-positive filter ─────────────────────────────────────
        if is_false_positive(data):
            logger.info(
                f"[DecisionEngine] False positive filtered for {data.get('helmet_id')} "
                f"(impact={data.get('impact')}). Logging only."
            )
            # Log but do NOT alert
            self._run_hooks(self._log_hooks, {**data, "_fp": True})
            return

        # ── Step 3: Genuine accident — dispatch all hooks ─────────────────────
        logger.warning(
            f"[DecisionEngine] ✅ GENUINE ACCIDENT CONFIRMED — "
            f"Helmet: {data.get('helmet_id')} | Impact: {data.get('impact').upper()} | "
            f"Location: ({data.get('lat')}, {data.get('lon')})"
        )
        self._run_hooks(self._alert_hooks, data)
        self._run_hooks(self._log_hooks,   data)

    def process_location(self, topic: str, data: dict):
        """Handle helmet/location messages — log only, no alert."""
        logger.debug(
            f"[DecisionEngine] Location update from {data.get('helmet_id')}: "
            f"({data.get('lat')}, {data.get('lon')})"
        )
        self._run_hooks(self._log_hooks, data)

    def process_status(self, topic: str, data: dict):
        """Handle helmet/status heartbeat messages."""
        logger.info(
            f"[DecisionEngine] Status from {data.get('helmet_id')}: "
            f"{data.get('status')} | Battery: {data.get('battery_pct')}%"
        )

    # ─── Internal Dispatcher ──────────────────────────────────────────────────

    @staticmethod
    def _run_hooks(hooks: list, data: dict):
        """Invoke each hook safely, catching and logging any exceptions."""
        for hook in hooks:
            try:
                hook(data)
            except Exception as exc:
                logger.error(f"[DecisionEngine] Hook {hook.__name__} raised: {exc}")
