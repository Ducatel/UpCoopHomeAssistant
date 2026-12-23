"""Tests for the Up CESU refresh button."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
from homeassistant.config_entries import ConfigEntry

from custom_components.up_coop.button import UpCesuRefreshButton, async_setup_entry
from custom_components.up_coop.const import CONF_CODE_CESU, CONF_PASSWORD, DOMAIN
from custom_components.up_coop.coordinator import UpCesuDataUpdateCoordinator


def make_entry() -> MagicMock:
    """Create a config entry with the data needed by the button."""
    entry = MagicMock(spec=ConfigEntry)
    entry.entry_id = "test_entry"
    entry.unique_id = "test_unique_id"
    entry.data = {
        CONF_CODE_CESU: "test-code",
        CONF_PASSWORD: "test-password",
    }
    return entry


@pytest.mark.asyncio
async def test_refresh_button_requests_coordinator_refresh():
    """Pressing the button must request a coordinator refresh."""
    coordinator = MagicMock(spec=UpCesuDataUpdateCoordinator)
    coordinator.async_request_refresh = AsyncMock()
    entry = make_entry()

    button = UpCesuRefreshButton(coordinator, entry)
    await button.async_press()

    coordinator.async_request_refresh.assert_awaited_once_with()
    assert button.unique_id == "test_unique_id_refresh"
    assert button.name == "Forcer la mise à jour"
    assert button.device_info["identifiers"] == {(DOMAIN, entry.unique_id)}
    assert button.device_info["name"] == "Up.coop test-code"


@pytest.mark.asyncio
async def test_button_setup_adds_refresh_button():
    """The button platform creates one refresh button for the config entry."""
    entry = make_entry()
    coordinator = MagicMock(spec=UpCesuDataUpdateCoordinator)
    hass = MagicMock()
    hass.data = {DOMAIN: {entry.entry_id: coordinator}}
    async_add_entities = MagicMock()

    await async_setup_entry(hass, entry, async_add_entities)

    entities = async_add_entities.call_args[0][0]
    assert len(entities) == 1
    assert isinstance(entities[0], UpCesuRefreshButton)
    assert entities[0].coordinator is coordinator
