"""Constants for the Pstryk Live Consumption integration."""

from datetime import timedelta

DOMAIN = "pstryk_live"

API_BASE = "https://api.pstryk.pl"
UNIFIED_METRICS_PATH = "/integrations/meter-data/unified-metrics/"

CONF_API_TOKEN = "api_token"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_SCAN_INTERVAL = 60  # seconds
MIN_SCAN_INTERVAL = 30

# How far back to ask for minute frames (minute data can lag a few minutes).
MINUTE_LOOKBACK = timedelta(minutes=15)
# Daily totals (kWh / cost today) change slowly; refresh them less often.
DAILY_REFRESH = timedelta(minutes=5)

# The API documents both spellings for the meter values block.
METER_VALUES_KEYS = ("meterValues", "meter_values")
IMPORT_KEY = "energy_active_import_register"
EXPORT_KEY = "energy_active_export_register"
BALANCE_KEY = "energy_balance"
