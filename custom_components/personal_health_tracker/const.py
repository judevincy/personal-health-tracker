"""Constants for Personal Health Tracker."""
DOMAIN = "personal_health_tracker"
VERSION = "0.1.1"

CONF_PEOPLE = "people"            # list of {"name", "devices": [device_id, ...]} in the person's order
CONF_CONSENT = "consent"          # {"by": "..."} who agreed
CONF_NOTICE_ACCEPTED = "notice_accepted"
CONF_EXCLUDED = "excluded_entities"  # sensors the user chose not to use
CONF_MIRROR = "mirror_sensors"      # also create one copy sensor per metric (off by default)

MEDICAL_NOTICE = (
    "This integration shows data your phones collect. It is not a medical device and gives no "
    "diagnosis or medical advice. In an emergency call your local emergency number."
)
