"""Constants for Personal Health Tracker."""
DOMAIN = "personal_health_tracker"
VERSION = "0.1.0"

CONF_PEOPLE = "people"            # list of {"name", "devices": [device_id, ...]} in the person's order
CONF_CONSENT = "consent"          # {"by": "...", "people": [names]} who agreed
CONF_HISTORY_DAYS = "history_days"
CONF_NOTICE_ACCEPTED = "notice_accepted"
CONF_EXCLUDED = "excluded_entities"  # sensors the user chose not to use
CONF_MIRROR = "mirror_sensors"      # also create one copy sensor per metric (off by default)

HISTORY_CHOICES = {"none": 0, "7": 7, "30": 30, "90": 90, "365": 365, "all": -1}

MEDICAL_NOTICE = (
    "This integration shows data your phones collect. It is not a medical device and gives no "
    "diagnosis or medical advice. Alerts are reminders only. In an emergency call your local "
    "emergency number."
)
