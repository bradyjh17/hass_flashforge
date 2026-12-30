"""Constants for the Flashforge integration."""

DOMAIN = "flashforge"
DEFAULT_NAME = "FlashForge"

CONF_SERIAL_NUMBER = "serial_number"

# MachineStatus reported by the printer.
STATUS_PRINTING = "BUILDING_FROM_SD"
STATUS_PAUSED = "PAUSED"
STATUS_READY = "READY"

# Polling interval in seconds, configurable in the options. The printer
# firmware stops accepting connections after too many requests.
DEFAULT_SCAN_INTERVAL = 60
MIN_SCAN_INTERVAL = 30
MAX_SCAN_INTERVAL = 600
# Upper limit for one update attempt, so a hanging printer can't stall updates.
UPDATE_TIMEOUT = 20
MAX_FAILED_UPDATES = 3
# Seconds the last values are kept when the printer doesn't answer.
HOLD_LAST_VALUES = 90
# Seconds until the printer is asked again after a first failed update, when the
# last values are too old to keep (long polling interval).
RETRY_INTERVAL = 30
