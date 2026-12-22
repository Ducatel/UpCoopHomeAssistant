"""Tests for API error handling and response parser edge cases."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock

import aiohttp
import pytest

from custom_components.up_coop.api import (
    UpCesuApiError,
    UpCesuClient,
    _parse_amount,
)


DASHBOARD_HTML = """
<html><body>
  <div class="balance-card">
    <span>Mon solde en e-CESU</span>
    <strong>1&nbsp;250,50&nbsp;€</strong>
  </div>
  <div class="balance-card">
    <span>Mon solde en chèques papier</span>
    <strong>75,25 €</strong>
  </div>
</body></html>
"""


def make_client() -> UpCesuClient:
    """Create a client with an existing session to avoid network access."""
    return UpCesuClient("test-code", "test-password", session=MagicMock())


@pytest.mark.asyncio
async def test_async_fetch_uses_supplied_session():
    """An injected Home Assistant session is used without being closed."""
    client = make_client()
    expected = {"e_cesu_balance": 1.0}
    client._async_fetch = AsyncMock(return_value=expected)

    assert await client.async_fetch() == expected
    client._async_fetch.assert_awaited_once_with(client._session)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "error",
    [
        aiohttp.ClientError("connection failed"),
        TimeoutError("timeout"),
        RuntimeError("unexpected"),
    ],
)
async def test_async_fetch_wraps_transport_and_unexpected_errors(error):
    """Transport failures are exposed as a safe integration API error."""
    client = make_client()
    client._async_fetch = AsyncMock(side_effect=error)

    with pytest.raises(UpCesuApiError, match="Error fetching Up CESU data"):
        await client.async_fetch()


@pytest.mark.asyncio
async def test_async_fetch_preserves_integration_api_errors():
    """Existing API errors are not wrapped in a second exception."""
    client = make_client()
    client._async_fetch = AsyncMock(side_effect=UpCesuApiError("portal error"))

    with pytest.raises(UpCesuApiError, match="portal error"):
        await client.async_fetch()


def test_login_form_requires_form_and_csrf_token():
    """Malformed login pages produce explicit parsing errors."""
    client = make_client()

    with pytest.raises(UpCesuApiError, match="login form not found"):
        client._parse_login_form("<html></html>")
    with pytest.raises(UpCesuApiError, match="CSRF token not found"):
        client._parse_login_form(
            '<form id="login_do"><input type="hidden" name="other" value="x"></form>'
        )


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        ("not-json", "invalid balance JSON"),
        ("[]", "unexpected balance response"),
        (json.dumps({"other": 1}), "balance fields not found"),
        (json.dumps({"jsonString": "not-json"}), "invalid balance JSON"),
    ],
)
def test_balance_json_rejects_invalid_responses(payload, message):
    """Invalid JSON shapes are rejected instead of being silently accepted."""
    with pytest.raises(UpCesuApiError, match=message):
        UpCesuClient._extract_balances_from_json(payload)


def test_balance_json_supports_nested_json_and_empty_amounts():
    """The portal's jsonString wrapper and empty balances are supported."""
    payload = json.dumps(
        {
            "jsonString": json.dumps(
                {"montantEcesu": 12, "montantCesuPapier": None}
            )
        }
    )

    result = UpCesuClient._extract_balances_from_json(payload)

    assert result["e_cesu_balance"] == 12.0
    assert result["paper_cesu_balance"] == 0.0


def test_balance_json_rejects_boolean_amounts():
    """Boolean values are not valid monetary amounts."""
    payload = json.dumps({"montantEcesu": True, "montantCesuPapier": 1})

    with pytest.raises(UpCesuApiError, match="invalid balance"):
        UpCesuClient._extract_balances_from_json(payload)


def test_extract_balances_from_html_fallback():
    """The HTML compatibility parser extracts both balance cards."""
    result = UpCesuClient._extract_balances(DASHBOARD_HTML)

    assert result["e_cesu_balance"] == 1250.50
    assert result["paper_cesu_balance"] == 75.25
    assert result["generated_at"]


def test_extract_balances_requires_balance_labels():
    """A dashboard without the expected labels is rejected explicitly."""
    with pytest.raises(UpCesuApiError, match="balance label not found"):
        UpCesuClient._extract_balances("<html></html>")


@pytest.mark.parametrize("value", ["€", "1.2.3"])
def test_parse_amount_rejects_invalid_values(value):
    """Empty and malformed numeric values raise an API error."""
    with pytest.raises(UpCesuApiError):
        _parse_amount(value)
