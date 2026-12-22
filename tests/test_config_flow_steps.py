"""Tests for the user-facing configuration flow steps."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.up_coop.api import UpCesuApiError, UpCesuAuthenticationError
from custom_components.up_coop.config_flow import ConfigFlow, UpCesuOptionsFlow
from custom_components.up_coop.const import CONF_CODE_CESU, CONF_PASSWORD


USER_INPUT = {CONF_CODE_CESU: "test-code", CONF_PASSWORD: "test-password"}


def make_flow(error: Exception | None = None) -> ConfigFlow:
    """Create a config flow with its Home Assistant side effects mocked."""
    flow = ConfigFlow()
    flow.hass = MagicMock()
    flow._async_validate_input = AsyncMock(side_effect=error)
    flow.async_set_unique_id = AsyncMock()
    flow._abort_if_unique_id_configured = MagicMock()
    flow.async_create_entry = MagicMock(return_value={"type": "create_entry"})
    flow.async_show_form = MagicMock(return_value={"type": "form"})
    return flow


@pytest.mark.asyncio
async def test_user_step_shows_initial_form():
    """The initial step displays the form without validating credentials."""
    flow = make_flow()

    assert await flow.async_step_user() == {"type": "form"}

    flow._async_validate_input.assert_not_awaited()
    assert flow.async_show_form.call_args.kwargs["step_id"] == "user"
    assert flow.async_show_form.call_args.kwargs["errors"] == {}


@pytest.mark.asyncio
async def test_user_step_creates_entry_after_successful_validation():
    """Valid credentials set the unique ID and create the config entry."""
    flow = make_flow()

    assert await flow.async_step_user(USER_INPUT) == {"type": "create_entry"}

    flow._async_validate_input.assert_awaited_once_with(USER_INPUT)
    flow.async_set_unique_id.assert_awaited_once_with("test-code")
    flow._abort_if_unique_id_configured.assert_called_once_with()
    flow.async_create_entry.assert_called_once_with(
        title="Up.coop (test-code)", data=USER_INPUT
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("error", "expected_error"),
    [
        (UpCesuAuthenticationError("bad credentials"), "invalid_auth"),
        (UpCesuApiError("portal unavailable"), "cannot_connect"),
        (RuntimeError("unexpected"), "unknown"),
    ],
)
async def test_user_step_reports_validation_errors(error, expected_error):
    """Each validation failure is mapped to its translated form error."""
    flow = make_flow(error)

    assert await flow.async_step_user(USER_INPUT) == {"type": "form"}

    assert flow.async_show_form.call_args.kwargs["errors"] == {
        "base": expected_error
    }
    flow.async_create_entry.assert_not_called()


@pytest.mark.asyncio
async def test_options_step_shows_initial_form():
    """The options step displays the current scan-interval schema."""
    flow = UpCesuOptionsFlow()
    flow.hass = MagicMock()
    flow.handler = "entry-1"
    entry = MagicMock()
    entry.options = {}
    flow.hass.config_entries.async_get_known_entry.return_value = entry
    flow.async_show_form = MagicMock(return_value={"type": "form"})

    assert await flow.async_step_init() == {"type": "form"}

    assert flow.async_show_form.call_args.kwargs["step_id"] == "init"
    assert flow.async_show_form.call_args.kwargs["errors"] == {}
