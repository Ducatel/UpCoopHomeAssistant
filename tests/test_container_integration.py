"""Optional end-to-end tests for the Home Assistant Docker container.

Set ``RUN_HA_CONTAINER_TESTS=1`` to start the container. The sensor test also
requires ``HA_LOGIN`` and ``HA_PASSWORD`` for a Home Assistant account and an
existing Up CESU config entry in the bind-mounted configuration directory.
Up CESU credentials remain in ``LOGIN`` and ``PASSWORD`` for the API tests.
"""

from __future__ import annotations

import os
import time

import pytest
import requests
from dotenv import load_dotenv

load_dotenv()

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_HA_CONTAINER_TESTS", "0") != "1",
    reason="Set RUN_HA_CONTAINER_TESTS=1 to run Docker container tests",
)


def _get_long_lived_token(base_url: str, username: str, password: str) -> str:
    """Authenticate through Home Assistant's documented login-flow API."""
    client_id = f"{base_url}/"
    flow = requests.post(
        f"{base_url}/auth/login_flow",
        json={
            "client_id": client_id,
            "handler": ["homeassistant", None],
            "redirect_uri": client_id,
        },
        timeout=10,
    )
    flow.raise_for_status()
    flow_id = flow.json()["flow_id"]

    login = requests.post(
        f"{base_url}/auth/login_flow/{flow_id}",
        json={"username": username, "password": password, "client_id": client_id},
        timeout=10,
    )
    login.raise_for_status()
    login_result = login.json()
    if login_result.get("type") != "create_entry":
        raise RuntimeError("Home Assistant login failed")

    token = requests.post(
        f"{base_url}/auth/token",
        data={
            "grant_type": "authorization_code",
            "code": login_result["result"],
            "client_id": client_id,
        },
        timeout=10,
    )
    token.raise_for_status()
    return token.json()["access_token"]


def test_homeassistant_container_is_ready(ha_container):
    """The Compose stack must expose the Home Assistant API."""
    response = requests.get(f"{ha_container}/api/", timeout=10)
    assert response.status_code in (200, 401)


@pytest.mark.skipif(
    not os.getenv("HA_LOGIN") or not os.getenv("HA_PASSWORD"),
    reason="Set HA_LOGIN and HA_PASSWORD to verify Up CESU sensors",
)
def test_up_cesu_integration_exposes_sensors(ha_container):
    """Verify that the mounted integration creates its two balance sensors."""
    token = _get_long_lived_token(
        ha_container,
        os.environ["HA_LOGIN"],
        os.environ["HA_PASSWORD"],
    )
    headers = {"Authorization": f"Bearer {token}"}
    deadline = time.time() + 120
    up_cesu_entities = []

    while time.time() < deadline:
        response = requests.get(f"{ha_container}/api/states", headers=headers, timeout=10)
        response.raise_for_status()
        up_cesu_entities = [
            entity
            for entity in response.json()
            if entity["entity_id"].startswith("sensor.up_cesu_")
        ]
        if len(up_cesu_entities) >= 2:
            break
        time.sleep(5)

    assert len(up_cesu_entities) >= 2, (
        "Expected both Up CESU sensors; check the config entry in ha-config"
    )
    for entity in up_cesu_entities:
        assert entity["state"] not in ("unknown", "unavailable", "")
