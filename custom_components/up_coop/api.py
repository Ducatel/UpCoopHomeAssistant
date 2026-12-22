"""HTTP client for the Up CESU website.

The Up CESU beneficiary portal uses a traditional HTML login form.  This
module implements that flow with :mod:`aiohttp` instead of automating a
browser.  Cookies and the CSRF token are handled by the HTTP session and the
login form respectively.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
from datetime import datetime, timezone
from html import unescape
from typing import Any
from urllib.parse import urljoin

import aiohttp
from bs4 import BeautifulSoup
from bs4.element import Tag

from .const import BASE_URL, REQUEST_TIMEOUT

_LOGGER = logging.getLogger(__name__)

_DEFAULT_LOGIN_PATH = "/beneficiaire/login.do"
_DASHBOARD_SOLDE_PATH = "/beneficiaire/dashboardSolde"
_BALANCE_LABELS = {
    "e_cesu_balance": "Mon solde en e-CESU",
    "paper_cesu_balance": "Mon solde en chèques papier",
}
_CLOUDFLARE_MARKERS = (
    "cf-challenge",
    "cf-browser-verification",
    "checking your browser",
    "just a moment...",
    "attention required! | cloudflare",
)


class UpCesuApiError(Exception):
    """Base exception for Up CESU API errors."""


class UpCesuAuthenticationError(UpCesuApiError):
    """Exception raised when Up CESU credentials are rejected."""


class UpCesuClient:
    """Retrieve e-CESU and paper CESU balances over HTTP.

    Args:
        code_cesu: User code CESU for authentication.
        password: User password for authentication.
        session: Optional existing ``aiohttp.ClientSession``.  When supplied,
            the caller keeps ownership of the session.  Otherwise a session is
            created and closed for each fetch.
        base_url: Up CESU beneficiary portal URL.  This is primarily useful
            for tests with a local HTTP server.
    """

    def __init__(
        self,
        code_cesu: str,
        password: str,
        session: aiohttp.ClientSession | None = None,
        base_url: str = BASE_URL,
    ) -> None:
        """Initialize the HTTP client."""
        self._code_cesu = code_cesu
        self._password = password
        self._session = session
        self._base_url = base_url
        self._timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)

    async def async_fetch(self) -> dict[str, Any]:
        """Fetch and parse the current balances.

        Returns:
            A dictionary containing ``e_cesu_balance``,
            ``paper_cesu_balance`` and ``generated_at``.

        Raises:
            UpCesuAuthenticationError: If the portal rejects the credentials.
            UpCesuApiError: If the portal cannot be reached or its response
                cannot be parsed.
        """
        try:
            if self._session is not None:
                return await self._async_fetch(self._session)

            async with aiohttp.ClientSession(timeout=self._timeout) as session:
                return await self._async_fetch(session)
        except UpCesuApiError:
            raise
        except (asyncio.TimeoutError, aiohttp.ClientError) as err:
            raise UpCesuApiError(f"Error fetching Up CESU data: {err}") from err
        except Exception as err:
            # Do not include the response body or credentials in errors: the
            # portal pages can contain personal information.
            raise UpCesuApiError(f"Error fetching Up CESU data: {err}") from err

    async def _async_fetch(self, session: aiohttp.ClientSession) -> dict[str, Any]:
        """Perform the login and balance extraction with an open session."""
        _LOGGER.debug("Fetching Up CESU balances over HTTP")

        async with session.get(self._base_url, timeout=self._timeout) as response:
            response.raise_for_status()
            login_html = await response.text()

        if _is_cloudflare_challenge(login_html):
            raise UpCesuApiError(
                "Up CESU returned a Cloudflare challenge; direct HTTP access is blocked"
            )

        login_url, form_data = self._parse_login_form(login_html)
        form_data["sCodeCesu"] = self._code_cesu
        form_data["motpasse"] = self._password

        async with session.post(
            login_url,
            data=form_data,
            headers={"Referer": self._base_url},
            timeout=self._timeout,
        ) as response:
            if response.status == 401:
                raise UpCesuAuthenticationError("Invalid code CESU or password")
            response.raise_for_status()
            dashboard_html = await response.text()
            final_url = str(response.url)

        if _is_cloudflare_challenge(dashboard_html):
            raise UpCesuApiError(
                "Up CESU returned a Cloudflare challenge after login"
            )

        # Invalid credentials are normally returned as a 200 response containing
        # the login form again.  Do not mistake that page for a changed dashboard.
        if _is_login_page(dashboard_html) or final_url.endswith(_DEFAULT_LOGIN_PATH):
            raise UpCesuAuthenticationError("Invalid code CESU or password")

        return await self._async_fetch_balances(session, dashboard_html)

    async def _async_fetch_balances(
        self, session: aiohttp.ClientSession, dashboard_html: str
    ) -> dict[str, Any]:
        """Fetch the JSON balances populated by the dashboard JavaScript."""
        balances_url = urljoin(self._base_url, _DASHBOARD_SOLDE_PATH)
        async with session.get(
            balances_url,
            headers={"Accept": "application/json"},
            timeout=self._timeout,
        ) as response:
            # Older versions of the portal may not expose this endpoint.  Keep
            # the HTML parser as a compatibility fallback for those versions.
            if response.status == 404:
                return self._extract_balances(dashboard_html)
            if response.status == 401:
                raise UpCesuAuthenticationError("Invalid code CESU or password")
            response.raise_for_status()
            payload = await response.text()

        if _is_login_page(payload):
            raise UpCesuAuthenticationError("Invalid code CESU or password")
        return self._extract_balances_from_json(payload)

    def _parse_login_form(self, html: str) -> tuple[str, dict[str, str]]:
        """Extract the login URL and hidden fields from the portal form."""
        soup = BeautifulSoup(html, "html.parser")
        form = soup.find("form", id="login_do") or soup.find("form", attrs={"name": "login_do"})
        if form is None:
            raise UpCesuApiError("Up CESU login form not found")

        action = form.get("action") or _DEFAULT_LOGIN_PATH
        login_url = urljoin(self._base_url, action)
        form_data: dict[str, str] = {}

        for field in form.find_all("input"):
            name = field.get("name")
            if not name or (field.get("type") or "").lower() != "hidden":
                continue
            form_data[str(name)] = str(field.get("value") or "")

        if not form_data.get("csrfToken"):
            raise UpCesuApiError("Up CESU CSRF token not found")

        # These fields are populated by JavaScript in a browser.  Supplying
        # transparent client values keeps the form compatible with the portal.
        if not form_data.get("navigateur"):
            form_data["navigateur"] = "aiohttp"
        if not form_data.get("version"):
            form_data["version"] = aiohttp.__version__

        return login_url, form_data

    @classmethod
    def _extract_balances_from_json(cls, payload: str) -> dict[str, Any]:
        """Parse the dashboard JSON, including its double-encoded variant."""
        try:
            data = json.loads(payload)
            for _ in range(2):
                if isinstance(data, str):
                    data = json.loads(data)
                elif (
                    isinstance(data, dict)
                    and isinstance(data.get("jsonString"), str)
                ):
                    data = json.loads(data["jsonString"])
                else:
                    break
        except (json.JSONDecodeError, TypeError) as err:
            raise UpCesuApiError("Up CESU returned invalid balance JSON") from err

        if not isinstance(data, dict):
            raise UpCesuApiError("Up CESU returned an unexpected balance response")
        if not any(key in data for key in ("montantEcesu", "montantCesuPapier")):
            raise UpCesuApiError("Up CESU balance fields not found")

        balances = {
            "e_cesu_balance": _json_amount(data.get("montantEcesu")),
            "paper_cesu_balance": _json_amount(data.get("montantCesuPapier")),
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }
        return balances

    @classmethod
    def _extract_balances(cls, html: str) -> dict[str, Any]:
        """Extract both monetary balances from a dashboard HTML document."""
        soup = BeautifulSoup(html, "html.parser")
        labels = tuple(_BALANCE_LABELS.values())
        balances = {
            key: cls._extract_balance(soup, label, labels)
            for key, label in _BALANCE_LABELS.items()
        }
        balances["generated_at"] = datetime.now(timezone.utc).isoformat()
        return balances

    @staticmethod
    def _extract_balance(soup: BeautifulSoup, label: str, labels: tuple[str, ...]) -> float:
        """Find the ``strong`` value associated with a balance label."""
        label_node = soup.find(
            string=re.compile(rf"^\s*{re.escape(label)}\s*$", re.IGNORECASE)
        )
        if label_node is None:
            label_node = soup.find(string=re.compile(re.escape(label), re.IGNORECASE))
        if label_node is None or label_node.parent is None:
            raise UpCesuApiError(f"Up CESU balance label not found: {label}")

        # The label and its value can be nested a few levels deep.  Ascend only
        # while the parent contains this single balance, avoiding the other
        # balance's value when both cards share a common ancestor.
        container = label_node.parent
        while isinstance(container.parent, Tag):
            parent = container.parent
            parent_text = parent.get_text(" ", strip=True).casefold()
            if sum(item.casefold() in parent_text for item in labels) > 1:
                break
            container = parent

        strong = container.find("strong")
        if strong is None and isinstance(container, Tag) and container.name == "strong":
            strong = container
        if strong is None:
            parent = container.parent
            while isinstance(parent, Tag):
                strong = parent.find("strong")
                if strong is not None:
                    break
                parent = parent.parent
        if strong is None:
            raise UpCesuApiError(f"Up CESU balance value not found: {label}")

        return _parse_amount(strong.get_text(" ", strip=True))


def _is_cloudflare_challenge(html: str) -> bool:
    """Return whether a response is a Cloudflare challenge page."""
    lowered = html.casefold()
    return any(marker in lowered for marker in _CLOUDFLARE_MARKERS)


def _is_login_page(html: str) -> bool:
    """Return whether an HTML document still contains the login form."""
    soup = BeautifulSoup(html, "html.parser")
    return soup.find("form", id="login_do") is not None


def _json_amount(value: Any) -> float:
    """Convert a JSON number or formatted string to a float."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return 0.0
    if isinstance(value, bool):
        raise UpCesuApiError("Up CESU returned an invalid balance")
    if isinstance(value, (int, float)):
        return float(value)
    return _parse_amount(str(value))


def _parse_amount(value: str) -> float:
    """Parse French and international monetary representations."""
    cleaned = unescape(value).replace("\xa0", " ").replace("\u202f", " ")
    cleaned = re.sub(r"[^0-9,.-]", "", cleaned)
    if not cleaned:
        raise UpCesuApiError("Up CESU returned an empty balance")

    # Support both 1 250,50 and 1,250.50 as well as 1.250,50.
    if "," in cleaned and "." in cleaned:
        if cleaned.rfind(",") > cleaned.rfind("."):
            cleaned = cleaned.replace(".", "").replace(",", ".")
        else:
            cleaned = cleaned.replace(",", "")
    elif "," in cleaned:
        cleaned = cleaned.replace(",", ".")

    try:
        return float(cleaned)
    except ValueError as err:
        raise UpCesuApiError("Invalid Up CESU balance format") from err
