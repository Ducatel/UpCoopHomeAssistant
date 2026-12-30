"""Tests for the Up.coop Home Assistant config flow."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers.selector import TextSelector, TextSelectorType

from custom_components.up_coop.api import UpCesuApiError, UpCesuAuthenticationError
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
async def test_validation_uses_isolated_session():
    """Credential validation must use a session with its own cookie jar."""
    flow = ConfigFlow()
    flow.hass = MagicMock()
    session = MagicMock()
    client = AsyncMock()

    with (
        patch(
            "custom_components.up_coop.config_flow.async_create_clientsession",
            return_value=session,
        ) as create_session,
        patch(
            "custom_components.up_coop.config_flow.UpCesuClient",
            return_value=client,
        ) as client_class,
    ):
        await flow._async_validate_input(
            {CONF_CODE_CESU: "test-code", CONF_PASSWORD: "test-password"}
        )

    create_session.assert_called_once_with(flow.hass)
    client_class.assert_called_once_with(
        "test-code", "test-password", session=session
    )
    client.async_fetch.assert_awaited_once()


def make_reauth_flow() -> tuple[ConfigFlow, MagicMock]:
    """Create a reauthentication flow linked to an existing config entry."""
    entry = MagicMock(spec=config_entries.ConfigEntry)
    entry.entry_id = "entry-1"
    entry.title = "Up.coop (test-code)"
    entry.data = {
        CONF_CODE_CESU: "test-code",
        CONF_PASSWORD: "old-password",
    }
    flow = ConfigFlow()
    flow.hass = MagicMock()
    flow.hass.config_entries.async_get_known_entry.return_value = entry
    flow.context = {
        "source": config_entries.SOURCE_REAUTH,
        "entry_id": entry.entry_id,
    }
    return flow, entry


@pytest.mark.asyncio
async def test_reauth_starts_with_password_only_confirmation():
    """The reauth flow must ask for a new password without changing the CESU code."""
    flow, entry = make_reauth_flow()

    result = await flow.async_step_reauth(entry.data)

    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "reauth_confirm"
    fields = {
        key.schema: validator for key, validator in result["data_schema"].schema.items()
    }
    assert set(fields) == {CONF_PASSWORD}
    assert isinstance(fields[CONF_PASSWORD], TextSelector)
    assert fields[CONF_PASSWORD].config["type"] == TextSelectorType.PASSWORD


@pytest.mark.asyncio
async def test_reauth_confirm_validates_and_updates_existing_entry():
    """A valid new password must be saved on the existing entry and reloaded."""
    flow, entry = make_reauth_flow()
    abort_result = {
        "type": FlowResultType.ABORT,
        "reason": "reauth_successful",
    }

    with (
        patch.object(flow, "_async_validate_input", new=AsyncMock()) as validate,
        patch.object(
            flow, "async_update_reload_and_abort", return_value=abort_result
        ) as update,
    ):
        result = await flow.async_step_reauth_confirm(
            {CONF_PASSWORD: "new-password"}
        )

    validate.assert_awaited_once_with(
        {CONF_CODE_CESU: "test-code", CONF_PASSWORD: "new-password"}
    )
    update.assert_called_once_with(
        entry, data_updates={CONF_PASSWORD: "new-password"}
    )
    assert result is abort_result


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("exception", "expected_error"),
    [
        (UpCesuAuthenticationError("bad credentials"), "invalid_auth"),
        (UpCesuApiError("portal unavailable"), "cannot_connect"),
        (RuntimeError("unexpected"), "unknown"),
    ],
)
async def test_reauth_confirm_keeps_form_on_validation_error(
    exception, expected_error
):
    """Failed validation must show an error without updating the entry."""
    flow, _ = make_reauth_flow()

    with (
        patch.object(
            flow, "_async_validate_input", new=AsyncMock(side_effect=exception)
        ),
        patch.object(flow, "async_update_reload_and_abort") as update,
    ):
        result = await flow.async_step_reauth_confirm(
            {CONF_PASSWORD: "new-password"}
        )

    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "reauth_confirm"
    assert result["errors"] == {"base": expected_error}
    update.assert_not_called()
