"""Button entities for Up CESU."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_CODE_CESU, DOMAIN
from .coordinator import UpCesuDataUpdateCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Up CESU button entities."""
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([UpCesuRefreshButton(coordinator, entry)])


class UpCesuRefreshButton(ButtonEntity):
    """Button that requests an immediate Up CESU data refresh."""

    _attr_name = "Forcer la mise à jour"
    _attr_translation_key = "refresh"
    _attr_has_entity_name = True
    _attr_icon = "mdi:refresh"

    def __init__(
        self,
        coordinator: UpCesuDataUpdateCoordinator,
        entry: ConfigEntry,
    ) -> None:
        """Initialize the refresh button."""
        self.coordinator = coordinator
        self._attr_unique_id = f"{entry.unique_id}_refresh"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.unique_id)},
            name=f"Up.coop {entry.data[CONF_CODE_CESU]}",
            manufacturer="Up Coop",
            model="Espace Bénéficiaire",
        )

    async def async_press(self) -> None:
        """Request a refresh without waiting for the next scheduled interval."""
        await self.coordinator.async_request_refresh()
