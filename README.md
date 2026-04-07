# 🪖 Smart Helmet Accident Alert System

A production-level IoT system using MQTT + Python that detects motorcycle accidents
via simulated sensors and dispatches emergency SMS alerts to a configured contact.

---

## 📁 Project Structure

```
smart-helmet-system/
│
├── config/
│   └── config.py               # All configuration & placeholders
│
├── control_hub/
│   ├── controller.py           # Top-level orchestrator
│   ├── decision_engine.py      # Validation + false-positive filtering
│   └── mqtt_client.py          # Managed MQTT subscriber with reconnect
│
├── publisher_1/
│   ├── helmet_device.py        # Helmet Device 1 (MQTT publisher)
│   └── sensor_simulator.py     # Simulated accelerometer + GPS (Rider 1)
│
├── publisher_2/
│   ├── helmet_device_alt.py    # Helmet Device 2 (MQTT publisher)
│   └── sensor_simulator_alt.py # Simulated accelerometer + GPS (Rider 2)
│
├── subscriber/
│   ├── alert_service.py        # Fan-out alert dispatcher
│   ├── sms_service.py          # SMS sender (simulated / real Twilio)
│   ├── logger_service.py       # JSON-lines event logger
│   └── mqtt_listener.py        # Standalone debug listener
│
├── utils/
│   ├── json_utils.py           # Payload builders & parser
│   └── validation.py           # Schema check + false-positive logic
│
├── logs/                       # Auto-created at runtime
│   └── events.log
│
├── run_all.py                  # Master launcher (all modules in parallel)
└── requirements.txt
```

---

## ⚙️ Prerequisites

- Python 3.10+
- An MQTT broker reachable from your machine. Options:
  - **Local (recommended for testing):** Install [Mosquitto](https://mosquitto.org/download/) and run `mosquitto -v`
  - **Cloud:** HiveMQ Cloud free tier, EMQX Cloud, or any public broker

---

## 🚀 Quick Start

### 1. Clone / extract the project
```bash
cd smart-helmet-system
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Start a local MQTT broker (if you don't have one)
```bash
# macOS
brew install mosquitto && mosquitto -v

# Ubuntu / Debian
sudo apt install mosquitto mosquitto-clients && mosquitto -v

# Windows — download installer from https://mosquitto.org/download/
```

### 4. Configure the system
Open `config/config.py` and set:
```python
MQTT_BROKER = "localhost"        # or your broker IP / cloud URL
MQTT_USERNAME = ""               # leave empty if no auth
MQTT_PASSWORD = ""               # leave empty if no auth
SMS_EMERGENCY_CONTACT = "+91XXXXXXXXXX"   # your phone number
```

### 5. Run the full system
```bash
# Normal mode
python run_all.py

# Demo mode — forces a simulated accident after 5 sensor cycles
python run_all.py --demo
```

### 6. Run modules individually (for development)
```bash
# Terminal 1 — Control Hub (subscriber)
python -m control_hub.controller

# Terminal 2 — Helmet Device 1 (publisher)
python -m publisher_1.helmet_device

# Terminal 3 — Helmet Device 2 (publisher)
python -m publisher_2.helmet_device_alt

# Terminal 4 — Standalone debug listener (optional)
python -m subscriber.mqtt_listener
```

---

## 📡 MQTT Topic Reference

| Topic             | QoS | Direction        | Description                        |
|-------------------|-----|------------------|------------------------------------|
| `helmet/accident` | 2   | Helmet → Hub     | Crash event with GPS + impact data |
| `helmet/location` | 1   | Helmet → Hub     | Periodic GPS heartbeat             |
| `helmet/status`   | 0   | Helmet → Hub     | Battery + connectivity heartbeat   |

### Accident payload format
```json
{
  "helmet_id": "HELMET-001",
  "accident": true,
  "lat": 28.623456,
  "lon": 77.123456,
  "impact": "high",
  "acceleration_ms2": 17.342,
  "timestamp": "2024-11-15T10:23:45.123456Z"
}
```

---

## 🔁 System Flow

```
Helmet Sensor Loop
      │
      ▼
detect_accident()  ──→  [False positive?] ──→  publish location only
      │
      ▼ (accident detected)
Confirmation Window (10s)
      │
      ├──→ [Rider cancels] ──→  alert suppressed
      │
      ▼ (no cancellation)
publish → helmet/accident
      │
      ▼
Control Hub receives message
      │
      ├──→ validate_payload()
      ├──→ is_false_positive()
      │
      ├──→ [FP] ──→ LoggerService only
      │
      ▼ (genuine accident)
AlertService.handle_accident()
      ├──→ SMSService  (background thread)
      └──→ LoggerService
```

---

## 🧪 Expected Console Output

```
============================================================
  🪖  SMART HELMET ACCIDENT ALERT SYSTEM — STARTING UP
============================================================
  Mode        : DEMO (accident forced at cycle 5)
  Log file    : /path/to/logs/events.log
============================================================

2024-11-15 10:23:40 [INFO] [ControlHub] Connected to broker localhost:1883
2024-11-15 10:23:40 [INFO] [ControlHub] Subscribed to: helmet/accident, helmet/location, helmet/status
2024-11-15 10:23:41 [INFO] [HELMET-001] Connected to MQTT broker at localhost:1883
2024-11-15 10:23:42 [INFO] [HELMET-002] Connected to broker at localhost:1883

2024-11-15 10:23:51 [WARNING] [HELMET-001] 💥 Accident detected! Impact: HIGH
2024-11-15 10:23:51 [WARNING] [HELMET-001] ⚠ ACCIDENT DETECTED — sending alert in 10s.
2024-11-15 10:23:52 [INFO]    [HELMET-001] Alert dispatching in 9s…
...
2024-11-15 10:24:01 [INFO]    [MQTT] Accident message published → topic: helmet/accident

2024-11-15 10:24:01 [WARNING] [DecisionEngine] ✅ GENUINE ACCIDENT CONFIRMED — Helmet: HELMET-001 | Impact: HIGH

============================================================
[Server] ✅ Alert received for HELMET-001 — Impact: HIGH
============================================================

============================================================
[SMS] 📱 SIMULATED SMS TO: +91XXXXXXXXXX
------------------------------------------------------------
🚨 ACCIDENT ALERT 🚨
Helmet: HELMET-001
Impact: HIGH
Time: 2024-11-15T10:24:01Z
Location: https://maps.google.com/?q=28.623456,77.123456
============================================================

[Logger] 📋 ACCIDENT | HELMET-001 | HIGH | (28.623456,77.123456) | 2024-11-15T10:24:01Z
```

---

## 🔧 Advanced Features

| Feature                        | Location                                  |
|--------------------------------|-------------------------------------------|
| Accident confirmation (10s)    | `publisher_1/helmet_device.py`            |
| False-positive filtering       | `utils/validation.py` → `is_false_positive()` |
| MQTT retry + reconnect         | `control_hub/mqtt_client.py` + both publishers |
| Multi-publisher support        | `publisher_1/` + `publisher_2/`           |
| Threading (parallel dispatch)  | `subscriber/alert_service.py`             |
| File + console logging         | `subscriber/logger_service.py`            |
| Config-driven architecture     | `config/config.py`                        |

---

## 🔐 Production Checklist

- [ ] Replace `MQTT_BROKER` with your broker URL
- [ ] Set `MQTT_USERNAME` / `MQTT_PASSWORD`
- [ ] Set `SMS_API_KEY`, `SMS_API_SID`, `SMS_EMERGENCY_CONTACT`
- [ ] Set `SMSService.SIMULATION = False` in `subscriber/sms_service.py`
- [ ] Implement `_send_via_api()` with your Twilio / AWS SNS SDK call
- [ ] Replace `SensorSimulator` with real MPU-6050 + GPS SDK calls
- [ ] Enable MQTT TLS: change port to 8883 and configure `tls_set()`
- [ ] Add authentication to MQTT broker

---

## 📄 License
MIT — free to use and modify for personal or commercial projects.
