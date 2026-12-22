"""Tests for sensor behavior when coordinator data is incomplete."""

from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest

from custom_components.up_coop.const import CONF_CODE_CESU, CONF_PASSWORD, DOMAIN
from custom_components.up_coop.sensor import (
    DESCRIPTIONS,
    UpCesuLastUpdateSensor,
    UpCesuSensor,
    async_setup_entry,
)


def make_entry() -> MagicMock:
    """Create the config-entry data needed by sensor entities."""
    entry = MagicMock()
    entry.entry_id = "entry-1"
    entry.unique_id = "unique-1"
    entry.data = {CONF_CODE_CESU: "test-code", CONF_PASSWORD: "test-password"}
    return entry


def make_balance_sensor(data):
    """Create a balance sensor backed by a mock coordinator."""
    coordinator = MagicMock()
    coordinator.data = data
    return UpCesuSensor(coordinator, make_entry(), DESCRIPTIONS[0]), coordinator


@pytest.mark.asyncio
async def test_sensor_setup_returns_when_coordinator_is_missing():
    """A missing coordinator must not create entities or raise an error."""
    hass = MagicMock()
    hass.data = {DOMAIN: {}}
    add_entities = MagicMock()

    await async_setup_entry(hass, make_entry(), add_entities)

    add_entities.assert_not_called()


def test_balance_sensor_handles_unknown_keys_and_missing_data():
    """Unknown keys and malformed coordinator data make values unavailable."""
    sensor, coordinator = make_balance_sensor({})
    sensor._attr_key = "unknown"
    assert sensor.native_value is None

    coordinator.data = None
    sensor._attr_key = "e_cesu_balance"
    assert sensor.native_value is None
    assert sensor.extra_state_attributes is None


def test_last_update_sensor_handles_datetime_and_invalid_values():
    """Timestamp parsing handles datetime objects and malformed raw values."""
    coordinator = MagicMock()
    coordinator.consecutive_failures = 0
    timestamp = datetime(2024, 1, 1, tzinfo=timezone.utc)
    coordinator.data = {"last_update": timestamp}
    sensor = UpCesuLastUpdateSensor(coordinator, make_entry())

    assert sensor.native_value == timestamp

    coordinator.data = {"last_update": 123}
    assert sensor.native_value is None

    coordinator.data = {"last_update": "not-a-date"}
    assert sensor.native_value is None
