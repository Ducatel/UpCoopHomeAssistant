"""Tests for the Up.coop Home Assistant config flow."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant import config_entries
from homeassistant.helpers.selector import TextSelector, TextSelectorType

from custom_components.up_coop.config_flow import ConfigFlow
from custom_components.up_coop.const import CONF_CODE_CESU, CONF_PASSWORD, DOMAIN


def test_config_flow_domain_and_password_selector():
    """The flow must be registered for the integration and mask passwords."""
    assert DOMAIN == "up_coop"
    assert config_entries.HANDLERS[DOMAIN] is ConfigFlow
    schema = ConfigFlow()._schema()
    fields = {key.schema: validator for key, validator in schema.schema.items()}

    assert fields[CONF_CODE_CESU] is str
    password_selector = fields[CONF_PASSWORD]
    assert isinstance(password_selector, TextSelector)
    assert password_selector.config["type"] == TextSelectorType.PASSWORD
    assert password_selector.serialize()["selector"]["text"]["type"] == "password"
    assert password_selector("secret") == "secret"


@pytest.mark.asyncio
async def test_validation_uses_home_assistant_session():
    """Credential validation must use Home Assistant's shared HTTP session."""
    flow = ConfigFlow()
    flow.hass = MagicMock()
    session = MagicMock()
    client = AsyncMock()

    with (
        patch(
            "custom_components.up_coop.config_flow.async_get_clientsession",
            return_value=session,
        ),
        patch(
            "custom_components.up_coop.config_flow.UpCesuClient",
            return_value=client,
        ) as client_class,
    ):
        await flow._async_validate_input(
            {CONF_CODE_CESU: "test-code", CONF_PASSWORD: "test-password"}
        )

    client_class.assert_called_once_with(
        "test-code", "test-password", session=session
    )
    client.async_fetch.assert_awaited_once()
