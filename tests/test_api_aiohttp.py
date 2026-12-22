"""Tests for the aiohttp based Up CESU client."""

from __future__ import annotations

from contextlib import asynccontextmanager
import json

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

from custom_components.up_cesu.api import (
    UpCesuApiError,
    UpCesuAuthenticationError,
    UpCesuClient,
    _parse_amount,
)


LOGIN_HTML = """
<html><body>
  <form id="login_do" name="login_do" action="/beneficiaire/login.do" method="POST">
    <input type="hidden" name="csrfToken" value="test-csrf" />
    <input type="hidden" name="navigateur" value="" />
    <input type="hidden" name="version" value="" />
    <input type="text" name="sCodeCesu" />
    <input type="password" name="motpasse" />
  </form>
</body></html>
"""

LOGIN_ERROR_HTML = """
<html><body>
  <form id="login_do" action="/beneficiaire/login.do" method="POST">
    <input type="hidden" name="csrfToken" value="new-csrf" />
    <div class="errorMessage">Code CESU ou mot de passe invalide</div>
  </form>
</body></html>
"""

DASHBOARD_HTML = """
<html><body>
  <h1>Tableau de bord</h1>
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


@asynccontextmanager
async def running_server(app: web.Application):
    """Run an aiohttp test server for the duration of a test."""
    server = TestServer(app)
    await server.start_server()
    try:
        yield server
    finally:
        await server.close()


def server_url(server: TestServer, path: str) -> str:
    """Use a hostname so aiohttp's safe cookie jar accepts test cookies."""
    return str(server.make_url(path)).replace("127.0.0.1", "localhost")


def make_login_app(login_handler, dashboard_handler=None) -> web.Application:
    """Create the portal routes used by the client tests."""
    app = web.Application()

    async def login_page(request: web.Request) -> web.Response:
        return web.Response(
            text=LOGIN_HTML,
            headers={"Set-Cookie": "JSESSIONID=test-session; Path=/beneficiaire; HttpOnly"},
        )

    app.router.add_get("/beneficiaire/", login_page)
    app.router.add_post("/beneficiaire/login.do", login_handler)
    if dashboard_handler is not None:
        app.router.add_get("/beneficiaire/tableauDeBord.do", dashboard_handler)
    return app


@pytest.mark.asyncio
async def test_fetch_handles_csrf_cookies_redirect_and_balances():
    """The client must reproduce the portal's HTTP login flow."""
    seen = {}

    async def login(request: web.Request) -> web.Response:
        seen["form"] = await request.post()
        seen["login_cookie"] = request.cookies.get("JSESSIONID")
        raise web.HTTPFound("/beneficiaire/tableauDeBord.do")

    async def dashboard(request: web.Request) -> web.Response:
        seen["dashboard_cookie"] = request.cookies.get("JSESSIONID")
        return web.Response(text=DASHBOARD_HTML)

    async def balances(request: web.Request) -> web.Response:
        seen["balances_cookie"] = request.cookies.get("JSESSIONID")
        # The portal's JSON plugin can double-encode this response.
        return web.json_response(
            json.dumps(
                {
                    "montantEcesu": "1 250,50 €",
                    "montantCesuPapier": "75,25 €",
                }
            )
        )

    app = make_login_app(login, dashboard)
    app.router.add_get("/beneficiaire/dashboardSolde", balances)
    async with running_server(app) as server:
        client = UpCesuClient(
            "test-code",
            "test-password",
            base_url=server_url(server, "/beneficiaire/"),
        )
        result = await client.async_fetch()

    assert result["e_cesu_balance"] == 1250.50
    assert result["paper_cesu_balance"] == 75.25
    assert result["generated_at"]
    assert seen["form"]["csrfToken"] == "test-csrf"
    assert seen["form"]["sCodeCesu"] == "test-code"
    assert seen["form"]["motpasse"] == "test-password"
    assert seen["form"]["navigateur"] == "aiohttp"
    assert seen["login_cookie"] == "test-session"
    assert seen["dashboard_cookie"] == "test-session"
    assert seen["balances_cookie"] == "test-session"


@pytest.mark.asyncio
async def test_fetch_raises_authentication_error_when_login_form_returns():
    """A 200 response containing the login form is an authentication failure."""

    async def login(request: web.Request) -> web.Response:
        return web.Response(text=LOGIN_ERROR_HTML)

    app = make_login_app(login)
    async with running_server(app) as server:
        client = UpCesuClient(
            "bad-code",
            "bad-password",
            base_url=server_url(server, "/beneficiaire/"),
        )
        with pytest.raises(UpCesuAuthenticationError):
            await client.async_fetch()


@pytest.mark.asyncio
async def test_fetch_reports_cloudflare_challenge():
    """A challenge page must not be parsed as a login form."""

    async def challenge(request: web.Request) -> web.Response:
        return web.Response(text="<html>Just a moment... cf-challenge</html>")

    app = web.Application()
    app.router.add_get("/beneficiaire/", challenge)
    async with running_server(app) as server:
        client = UpCesuClient(
            "test-code",
            "test-password",
            base_url=server_url(server, "/beneficiaire/"),
        )
        with pytest.raises(UpCesuApiError, match="Cloudflare"):
            await client.async_fetch()


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("150,50 €", 150.50),
        ("1&nbsp;250,50&nbsp;€", 1250.50),
        ("1 250,50 €", 1250.50),
        ("1,250.50 €", 1250.50),
        ("1.250,50 €", 1250.50),
        ("0,00 €", 0.0),
    ],
)
def test_parse_amount(value: str, expected: float):
    """French and international amount formats are accepted."""
    assert _parse_amount(value) == expected
