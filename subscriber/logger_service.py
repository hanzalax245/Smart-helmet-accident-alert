# =============================================================================
# subscriber/logger_service.py
# Persistent event logger — writes all events to logs/events.log
# Also emits structured console output for easy monitoring
# =============================================================================

import sys
import os
import json
import logging
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from config.config import LOG_FILE

logger = logging.getLogger("Subscriber.LoggerService")


class LoggerService:
    """
    Appends every helmet event to a JSON-lines log file.

    Each line is a self-contained JSON object so the file can be
    parsed with standard tools (jq, pandas, etc.) for analytics.
    """

    def __init__(self):
        os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
        self._log_path = LOG_FILE
        logger.info(f"[LoggerService] Event log: {os.path.abspath(self._log_path)}")

    # ─── Public API ───────────────────────────────────────────────────────────

    def log_event(self, data: dict):
        """
        Write one event record to the log file.

        Args:
            data : Payload dict — may include an internal '_fp' key set by
                   the decision engine to flag false positives.
        """
        record = self._build_record(data)
        self._write(record)
        self._print_summary(record)

    # ─── Internal Helpers ─────────────────────────────────────────────────────

    @staticmethod
    def _build_record(data: dict) -> dict:
        """Augment the raw payload with logging metadata."""
        return {
            "logged_at": datetime.utcnow().isoformat() + "Z",
            "event_type": "false_positive" if data.get("_fp") else (
                "accident" if data.get("accident") else "location_update"
            ),
            **{k: v for k, v in data.items() if k != "_fp"},   # strip internal key
        }

    def _write(self, record: dict):
        """Append a JSON line to the log file."""
        try:
            with open(self._log_path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(record) + "\n")
            logger.debug(f"[Logger] Event saved → {self._log_path}")
        except OSError as exc:
            logger.error(f"[Logger] Failed to write log: {exc}")

    @staticmethod
    def _print_summary(record: dict):
        """Emit a clean one-liner to stdout for real-time monitoring."""
        event_type = record.get("event_type", "unknown")
        helmet_id  = record.get("helmet_id", "?")
        timestamp  = record.get("timestamp", "?")

        if event_type == "accident":
            impact = str(record.get("impact", "")).upper()
            lat    = record.get("lat")
            lon    = record.get("lon")
            print(
                f"[Logger] 📋 ACCIDENT | {helmet_id} | {impact} | "
                f"({lat},{lon}) | {timestamp}"
            )
        elif event_type == "false_positive":
            print(f"[Logger] 📋 FALSE_POS | {helmet_id} | {timestamp}")
        else:
            print(f"[Logger] 📋 LOCATION  | {helmet_id} | {timestamp}")
