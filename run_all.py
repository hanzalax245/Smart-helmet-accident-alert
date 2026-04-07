# =============================================================================
# run_all.py
# Master launcher — starts all modules in parallel using threads
# Run this file to bring up the entire Smart Helmet Alert System at once
#
# Usage:
#   python run_all.py
#   python run_all.py --demo    # Forces accident after 5 cycles for quick demo
# =============================================================================

import sys
import os
import time
import logging
import threading
import argparse

# ─── Ensure project root is on the path ──────────────────────────────────────
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
os.chdir(ROOT)   # So relative log paths resolve correctly

from config.config import LOG_FILE

# ─── Logging (must configure before importing other modules) ──────────────────
os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger("RunAll")

# ─── Module imports ───────────────────────────────────────────────────────────
from control_hub.controller          import Controller
from publisher_1.helmet_device       import HelmetDevice
from publisher_2.helmet_device_alt   import HelmetDeviceAlt


# ─── Thread targets ───────────────────────────────────────────────────────────

def run_control_hub(ctrl: Controller):
    """Start the control hub subscriber. Blocks until stopped."""
    try:
        thread = ctrl.start()
        thread.join()
    except Exception as exc:
        logger.error(f"[RunAll] Control Hub error: {exc}")


def run_helmet_1(device: HelmetDevice):
    """Start Helmet Device 1 publisher loop."""
    try:
        device.run()
    except Exception as exc:
        logger.error(f"[RunAll] Helmet 1 error: {exc}")


def run_helmet_2(device: HelmetDeviceAlt):
    """Start Helmet Device 2 publisher loop."""
    try:
        device.run()
    except Exception as exc:
        logger.error(f"[RunAll] Helmet 2 error: {exc}")


# ─── Main ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Smart Helmet Alert System")
    parser.add_argument(
        "--demo", action="store_true",
        help="Force simulated accident after 5 cycles for quick demonstration"
    )
    args = parser.parse_args()

    accident_cycle = 5 if args.demo else 8

    print("\n" + "=" * 65)
    print("  🪖  SMART HELMET ACCIDENT ALERT SYSTEM — STARTING UP")
    print("=" * 65)
    print(f"  Mode        : {'DEMO (accident forced at cycle ' + str(accident_cycle) + ')' if args.demo else 'Normal'}")
    print(f"  Log file    : {os.path.abspath(LOG_FILE)}")
    print(f"  Helmet IDs  : HELMET-001, HELMET-002")
    print("=" * 65 + "\n")

    # ── Instantiate modules ───────────────────────────────────────────────────
    ctrl     = Controller()
    helmet1  = HelmetDevice(force_accident_after=accident_cycle)
    helmet2  = HelmetDeviceAlt(force_accident_after=accident_cycle + 4)

    # ── Launch threads ────────────────────────────────────────────────────────
    threads = [
        threading.Thread(target=run_control_hub, args=(ctrl,),    name="ControlHub",  daemon=True),
        threading.Thread(target=run_helmet_1,    args=(helmet1,),  name="Helmet-001",  daemon=True),
        threading.Thread(target=run_helmet_2,    args=(helmet2,),  name="Helmet-002",  daemon=True),
    ]

    logger.info("[RunAll] Launching all components…")

    # Start Control Hub first so it's subscribed before publishers connect
    threads[0].start()
    time.sleep(3)   # Allow hub to connect and subscribe

    for t in threads[1:]:
        t.start()
        time.sleep(1)   # Stagger publishers slightly

    logger.info("[RunAll] All components running. Press Ctrl+C to stop.")

    # ── Keep main thread alive ────────────────────────────────────────────────
    try:
        while True:
            alive = [t.name for t in threads if t.is_alive()]
            logger.debug(f"[RunAll] Active threads: {alive}")
            time.sleep(5)
    except KeyboardInterrupt:
        print("\n[RunAll] 🛑 Shutdown signal received…")
        helmet1.stop()
        helmet2.stop()
        ctrl.stop()
        time.sleep(2)
        print("[RunAll] System stopped cleanly. Goodbye.")


if __name__ == "__main__":
    main()
