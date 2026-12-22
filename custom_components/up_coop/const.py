"""Constants for the Up CESU integration.

This module defines constants used across the Up.coop Home Assistant integration,
including configuration keys and update intervals.
"""

from datetime import timedelta

# Domain name for this integration (used in entity IDs, service names, etc.)
DOMAIN = "up_coop"

# Configuration entry keys
CONF_CODE_CESU = "code_cesu"  # User code CESU for Up authentication
CONF_PASSWORD = "password"    # User password for Up authentication

# Scan interval options (expressed in hours)
CONF_SCAN_INTERVAL_HOURS = "scan_interval_hours"
DEFAULT_SCAN_INTERVAL_HOURS = 24
MIN_SCAN_INTERVAL_HOURS = 1
MAX_SCAN_INTERVAL_HOURS = 168

# Default refresh interval, kept for compatibility with existing callers
UPDATE_INTERVAL = timedelta(hours=DEFAULT_SCAN_INTERVAL_HOURS)

# Base URL for the Up CESU website
BASE_URL = "https://monespace-cheque-domicile.up.coop/beneficiaire/"

# Timeout for HTTP requests (in seconds)
REQUEST_TIMEOUT = 30
