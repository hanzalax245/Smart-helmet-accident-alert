# =============================================================================
# subscriber/sms_service.py
# SMS Alert Service — simulates (or calls real API) SMS dispatch
# Replace the _send_via_api() method body with your actual provider SDK
# =============================================================================

import sys
import os
import logging
import json
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from config.config import (
    SMS_API_KEY, SMS_API_SID,
    SMS_FROM_NUMBER, SMS_EMERGENCY_CONTACT,
    SMS_SERVICE_URL,
)

logger = logging.getLogger("Subscriber.SMSService")


class SMSService:
    """
    Responsible for sending emergency SMS alerts to the rider's
    emergency contact when an accident is confirmed.

    In simulation mode (SIMULATION=True) it only prints the SMS.
    In production mode set SIMULATION=False and implement _send_via_api().
    """

    SIMULATION = True   # ← Flip to False and fill in _send_via_api() for real SMS

    def __init__(self):
        if self.SIMULATION:
            logger.info("[SMSService] Running in SIMULATION mode — no real SMS will be sent.")
        else:
            logger.info(f"[SMSService] Production mode. Alerts → {SMS_EMERGENCY_CONTACT}")

    # ─── Public API ───────────────────────────────────────────────────────────

    def send_accident_alert(self, data: dict) -> bool:
        """
        Compose and send an SMS for a confirmed accident event.

        Args:
            data : Validated accident payload dict.

        Returns:
            True if dispatch succeeded (or simulated), False on error.
        """
        message = self._compose_message(data)

        if self.SIMULATION:
            return self._send_simulated(message, data)
        else:
            return self._send_via_api(message)

    # ─── Message Composition ─────────────────────────────────────────────────

    @staticmethod
    def _compose_message(data: dict) -> str:
        """
        Build a human-readable SMS string from the accident payload.

        Args:
            data : Accident payload dictionary.

        Returns:
            Formatted SMS text (≤160 chars for single-part SMS).
        """
        maps_url = (
            f"https://maps.google.com/?q={data.get('lat')},{data.get('lon')}"
        )
        msg = (
            f"🚨 ACCIDENT ALERT 🚨\n"
            f"Helmet: {data.get('helmet_id')}\n"
            f"Impact: {str(data.get('impact', '')).upper()}\n"
            f"Time: {data.get('timestamp')}\n"
            f"Location: {maps_url}"
        )
        return msg

    # ─── Simulation ───────────────────────────────────────────────────────────

    @staticmethod
    def _send_simulated(message: str, data: dict) -> bool:
        """Print the SMS to console/log instead of sending it."""
        print("\n" + "=" * 60)
        print(f"[SMS] 📱 SIMULATED SMS TO: {SMS_EMERGENCY_CONTACT}")
        print("-" * 60)
        print(message)
        print("=" * 60 + "\n")
        logger.info(
            f"[SMS] Sent successfully (simulated) to {SMS_EMERGENCY_CONTACT} "
            f"for helmet {data.get('helmet_id')}"
        )
        return True

    # ─── Production (replace with real Twilio / AWS SNS / etc.) ──────────────

    def _send_via_api(self, message: str) -> bool:
        """
        Send an SMS via the configured API provider.

        Replace this method body with your actual SDK call.
        Example (Twilio):
            from twilio.rest import Client
            client = Client(SMS_API_SID, SMS_API_KEY)
            client.messages.create(
                body=message,
                from_=SMS_FROM_NUMBER,
                to=SMS_EMERGENCY_CONTACT,
            )
        """
        try:
            # ── PLACEHOLDER: insert real API call here ────────────────────────
            logger.info(f"[SMS] Calling SMS API: {SMS_SERVICE_URL}")
            # Simulated network call — replace with requests.post() or SDK
            logger.info(f"[SMS] Sent successfully to {SMS_EMERGENCY_CONTACT}")
            return True
        except Exception as exc:
            logger.error(f"[SMS] Failed to send SMS: {exc}")
            return False
