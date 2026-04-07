# =============================================================================
# config/config.py
# Central configuration file for Smart Helmet Accident Alert System
# All sensitive values use placeholders — replace before deploying
# =============================================================================

# ─── MQTT Broker Settings ────────────────────────────────────────────────────
MQTT_BROKER = "YOUR_BROKER_HERE"          # e.g. "broker.hivemq.com" or local IP
MQTT_PORT = 1883                           # Default MQTT port (use 8883 for TLS)
MQTT_USERNAME = "YOUR_USERNAME_HERE"       # Leave empty string if no auth
MQTT_PASSWORD = "YOUR_PASSWORD_HERE"       # Leave empty string if no auth
MQTT_KEEPALIVE = 60                        # Seconds between PING packets

# ─── MQTT Topics ─────────────────────────────────────────────────────────────
TOPIC_ACCIDENT  = "helmet/accident"        # Accident event topic
TOPIC_LOCATION  = "helmet/location"        # GPS location updates
TOPIC_STATUS    = "helmet/status"          # Helmet heartbeat / health

# ─── QoS Levels ──────────────────────────────────────────────────────────────
QOS_ACCIDENT = 2   # Exactly-once delivery for critical accident messages
QOS_LOCATION = 1   # At-least-once for location updates
QOS_STATUS   = 0   # Fire-and-forget for heartbeats

# ─── SMS / Alert Service ─────────────────────────────────────────────────────
SMS_API_KEY        = "YOUR_SMS_API_KEY_HERE"     # e.g. Twilio Auth Token
SMS_API_SID        = "YOUR_SMS_API_SID_HERE"     # e.g. Twilio Account SID
SMS_FROM_NUMBER    = "+10000000000"               # Sender phone number
SMS_EMERGENCY_CONTACT = "+91XXXXXXXXXX"           # Recipient (next-of-kin / EMS)
SMS_SERVICE_URL    = "https://api.twilio.com/2010-04-01/Accounts/{SID}/Messages.json"

# ─── Accident Detection Thresholds ───────────────────────────────────────────
IMPACT_HIGH_THRESHOLD   = 15.0   # m/s² — above this → HIGH impact
IMPACT_MEDIUM_THRESHOLD = 8.0    # m/s² — above this → MEDIUM impact
IMPACT_LOW_THRESHOLD    = 4.0    # m/s² — above this → LOW  impact (may be false positive)

# ─── Confirmation & Retry Settings ───────────────────────────────────────────
ACCIDENT_CONFIRMATION_DELAY = 10  # seconds — window for rider to cancel alert
MAX_MQTT_RETRIES            = 5   # number of reconnection attempts
MQTT_RETRY_BACKOFF          = 2   # seconds between retries (exponential × attempt)
PUBLISH_INTERVAL            = 2   # seconds between simulated sensor reads

# ─── Logging ─────────────────────────────────────────────────────────────────
LOG_FILE    = "logs/events.log"   # Path relative to project root
LOG_LEVEL   = "DEBUG"             # DEBUG | INFO | WARNING | ERROR

# ─── GPS Simulation Bounds (Delhi, India — change as needed) ─────────────────
GPS_LAT_MIN = 28.40
GPS_LAT_MAX = 28.88
GPS_LON_MIN = 76.84
GPS_LON_MAX = 77.35

# ─── Device Identifiers ──────────────────────────────────────────────────────
HELMET_ID_1 = "HELMET-001"
HELMET_ID_2 = "HELMET-002"
