"""Data update coordinator for Up CESU.

This module provides the UpCesuDataUpdateCoordinator class, which manages
periodic data updates from the Up CESU website and caches the results for
all sensor entities to use.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import UpCesuApiError, UpCesuAuthenticationError, UpCesuClient
from .const import (
    CONF_CODE_CESU,
    CONF_PASSWORD,
    CONF_SCAN_INTERVAL_HOURS,
    DEFAULT_SCAN_INTERVAL_HOURS,
    DOMAIN,
    MAX_SCAN_INTERVAL_HOURS,
    MIN_SCAN_INTERVAL_HOURS,
)

# Logger for coordinator operations
_LOGGER = logging.getLogger(__name__)


class UpCesuDataUpdateCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinator for fetching and caching Up CESU data.

    This class extends Home Assistant's DataUpdateCoordinator to:
    - Periodically fetch data from the Up CESU website.
    - Cache the data for all sensor entities to use.
    - Handle errors (e.g., authentication failures, timeouts).

    Attributes:
        client: UpCesuClient instance for fetching data.
    """

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry
    ) -> None:
        """Initialize the coordinator.

        Args:
            hass: Home Assistant core instance.
            entry: Configuration entry for this integration.
        """
        entry_options = getattr(entry, "options", {})
        options = entry_options if isinstance(entry_options, Mapping) else {}
        scan_interval_hours = options.get(
            CONF_SCAN_INTERVAL_HOURS, DEFAULT_SCAN_INTERVAL_HOURS
        )
        try:
            scan_interval_hours = int(scan_interval_hours)
        except (TypeError, ValueError):
            scan_interval_hours = DEFAULT_SCAN_INTERVAL_HOURS
        scan_interval_hours = max(
            MIN_SCAN_INTERVAL_HOURS,
            min(MAX_SCAN_INTERVAL_HOURS, scan_interval_hours),
        )

        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(hours=scan_interval_hours),
            always_update=False,
        )
        # Initialize the API client with user credentials
        self.client = UpCesuClient(
            entry.data[CONF_CODE_CESU],
            entry.data[CONF_PASSWORD],
        )
        # Number of consecutive failed refreshes, exposed by the health sensor.
        self.consecutive_failures = 0

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch and return the latest data from Up CESU website.

        This method is called automatically by the coordinator at the configured
        update interval (default: every 24 hours).

        Returns:
            dict: Data containing e-CESU and paper CESU balances.

        Raises:
            ConfigEntryAuthFailed: If authentication fails (triggers re-authentication flow).
            UpdateFailed: If there is an API error or other issue.
        """
        _LOGGER.debug("Starting _async_update_data for coordinator")
        try:
            data = await self.client.async_fetch()
            self.consecutive_failures = 0
            _LOGGER.debug("Data fetched successfully: %s", data)
            return data
        except UpCesuAuthenticationError as err:
            self.consecutive_failures += 1
            _LOGGER.error("Authentication failed in coordinator: %s", err)
            # Raise ConfigEntryAuthFailed to trigger Home Assistant's re-authentication flow
            raise ConfigEntryAuthFailed from err
        except UpCesuApiError as err:
            self.consecutive_failures += 1
            _LOGGER.error("API error in coordinator: %s", err)
            raise UpdateFailed(str(err)) from err
        except Exception as err:
            self.consecutive_failures += 1
            _LOGGER.error("Unexpected error in coordinator: %s", err)
            raise UpdateFailed(str(err)) from err
