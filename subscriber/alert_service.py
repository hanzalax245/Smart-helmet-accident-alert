# =============================================================================
# subscriber/alert_service.py
# Alert orchestrator — receives confirmed accidents and fans out to all
# configured notification channels (SMS, push notifications, webhooks, etc.)
# =============================================================================

import sys
import os
import logging
import threading

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from subscriber.sms_service import SMSService

logger = logging.getLogger("Subscriber.AlertService")


class AlertService:
    """
    Fan-out dispatcher for confirmed accident alerts.

    Each notification channel (SMS, email, push, webhook) is dispatched
    in a separate daemon thread so one slow channel cannot block another.

    To add a new channel:
        1. Import the new service class.
        2. Instantiate it in __init__.
        3. Add a `threading.Thread(target=service.method, ...)` in handle_accident.
    """

    def __init__(self):
        self.sms_service = SMSService()
        logger.info("[AlertService] Initialized. SMS channel ready.")

    # ─── Public API ───────────────────────────────────────────────────────────

    def handle_accident(self, data: dict):
        """
        Called by the decision engine when a genuine accident is confirmed.
        Fans out to all notification channels concurrently.

        Args:
            data : Validated accident payload dictionary.
        """
        helmet_id = data.get("helmet_id", "UNKNOWN")
        impact    = str(data.get("impact", "")).upper()
        lat       = data.get("lat")
        lon       = data.get("lon")

        logger.warning(
            f"[AlertService] 🚨 ACCIDENT CONFIRMED — "
            f"Helmet={helmet_id} | Impact={impact} | ({lat},{lon})"
        )
        print(f"\n{'=' * 60}")
        print(f"[Server] ✅ Alert received for {helmet_id} — Impact: {impact}")
        print(f"{'=' * 60}\n")

        # ── Dispatch SMS in background thread ─────────────────────────────────
        sms_thread = threading.Thread(
            target=self._dispatch_sms,
            args=(data,),
            name=f"SMS-{helmet_id}",
            daemon=True,
        )
        sms_thread.start()

        # ── Future channels (email, push, webhook) go here ────────────────────
        # email_thread = threading.Thread(target=self._dispatch_email, args=(data,), daemon=True)
        # email_thread.start()

    # ─── Channel Dispatchers ──────────────────────────────────────────────────

    def _dispatch_sms(self, data: dict):
        """Send SMS via the SMS service and log the outcome."""
        success = self.sms_service.send_accident_alert(data)
        if success:
            logger.info(f"[AlertService] SMS dispatched for {data.get('helmet_id')}")
        else:
            logger.error(f"[AlertService] SMS failed for {data.get('helmet_id')}")

    # Placeholder for additional channels
    # def _dispatch_email(self, data: dict): ...
    # def _dispatch_push(self, data: dict): ...
    # def _dispatch_webhook(self, data: dict): ...
