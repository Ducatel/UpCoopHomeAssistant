"""Tests for integration setup and teardown."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady

from custom_components.up_coop import (
    PLATFORMS,
    async_setup_entry,
    async_unload_entry,
)
from custom_components.up_coop.const import DOMAIN


def make_hass() -> MagicMock:
    """Create a Home Assistant mock with async config-entry methods."""
    hass = MagicMock()
    hass.data = {}
    hass.config_entries.async_forward_entry_setups = AsyncMock()
    hass.config_entries.async_unload_platforms = AsyncMock()
    return hass


def make_entry() -> MagicMock:
    """Create a config entry mock with update-listener support."""
    entry = MagicMock()
    entry.entry_id = "entry-1"
    entry.add_update_listener.return_value = "remove-listener"
    return entry


@pytest.mark.asyncio
async def test_setup_entry_stores_coordinator_and_forwards_platforms():
    """A successful first refresh stores the coordinator and sets up sensors."""
    hass = make_hass()
    entry = make_entry()
    coordinator = MagicMock()
    coordinator.async_config_entry_first_refresh = AsyncMock()

    with patch(
        "custom_components.up_coop.UpCesuDataUpdateCoordinator",
        return_value=coordinator,
    ) as coordinator_class:
        assert await async_setup_entry(hass, entry) is True

    coordinator_class.assert_called_once_with(hass, entry)
    entry.add_update_listener.assert_called_once()
    entry.async_on_unload.assert_called_once_with("remove-listener")
    coordinator.async_config_entry_first_refresh.assert_awaited_once_with()
    assert hass.data[DOMAIN][entry.entry_id] is coordinator
    hass.config_entries.async_forward_entry_setups.assert_awaited_once_with(
        entry, PLATFORMS
    )


@pytest.mark.asyncio
async def test_setup_entry_raises_not_ready_when_first_refresh_fails():
    """A failed initial fetch must ask Home Assistant to retry later."""
    hass = make_hass()
    entry = make_entry()
    coordinator = MagicMock()
    coordinator.async_config_entry_first_refresh = AsyncMock(
        side_effect=RuntimeError("portal unavailable")
    )

    with patch(
        "custom_components.up_coop.UpCesuDataUpdateCoordinator",
        return_value=coordinator,
    ):
        with pytest.raises(ConfigEntryNotReady, match="portal unavailable"):
            await async_setup_entry(hass, entry)

    assert DOMAIN not in hass.data
    hass.config_entries.async_forward_entry_setups.assert_not_awaited()


@pytest.mark.asyncio
async def test_setup_entry_propagates_authentication_failure():
    """An authentication failure must start reauth instead of retrying old credentials."""
    hass = make_hass()
    entry = make_entry()
    coordinator = MagicMock()
    coordinator.async_config_entry_first_refresh = AsyncMock(
        side_effect=ConfigEntryAuthFailed("invalid credentials")
    )

    with patch(
        "custom_components.up_coop.UpCesuDataUpdateCoordinator",
        return_value=coordinator,
    ):
        with pytest.raises(ConfigEntryAuthFailed, match="invalid credentials"):
            await async_setup_entry(hass, entry)

    assert DOMAIN not in hass.data
    hass.config_entries.async_forward_entry_setups.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("unload_ok", [True, False])
async def test_unload_entry_cleans_data_only_after_successful_unload(unload_ok):
    """The coordinator is removed only when all platforms unload successfully."""
    hass = make_hass()
    entry = make_entry()
    hass.data = {DOMAIN: {entry.entry_id: object(), "other-entry": object()}}
    hass.config_entries.async_unload_platforms.return_value = unload_ok

    assert await async_unload_entry(hass, entry) is unload_ok

    hass.config_entries.async_unload_platforms.assert_awaited_once_with(
        entry, PLATFORMS
    )
    assert "other-entry" in hass.data[DOMAIN]
    if unload_ok:
        assert entry.entry_id not in hass.data[DOMAIN]
    else:
        assert entry.entry_id in hass.data[DOMAIN]
