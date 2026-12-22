"""Pytest fixtures, including the optional Home Assistant container."""

from __future__ import annotations

import os
import shutil
import subprocess
import time
from pathlib import Path

import pytest
import requests
from dotenv import load_dotenv


def _wait_for_ha(url: str, timeout: int = 120) -> None:
    """Wait until the Home Assistant API accepts HTTP requests."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            response = requests.get(f"{url}/api/", timeout=5)
            if response.status_code in (200, 401):
                return
        except requests.RequestException:
            # Home Assistant is still starting.
            pass
        time.sleep(2)
    raise TimeoutError(f"Home Assistant not ready after {timeout}s (url={url})")


@pytest.fixture(scope="session")
def ha_container():
    """Start Home Assistant with Docker Compose and yield its base URL.

    The test is opt-in through ``RUN_HA_CONTAINER_TESTS=1`` in the container
    integration test module. The configuration directory is bind-mounted so
    an existing Home Assistant configuration can be reused.
    """
    if shutil.which("docker") is None:
        pytest.skip("Docker is not installed")

    project_root = Path(__file__).resolve().parents[1]
    load_dotenv(dotenv_path=project_root / ".env")

    ha_port = os.getenv("HA_PORT", "8123")
    ha_config_path = Path(os.getenv("HA_CONFIG_PATH", "./ha-config"))
    if not ha_config_path.is_absolute():
        ha_config_path = project_root / ha_config_path
    ha_config_path.mkdir(parents=True, exist_ok=True)

    compose_file = project_root / "docker-compose.yml"
    subprocess.run(
        ["docker", "compose", "-f", str(compose_file), "up", "-d"],
        cwd=project_root,
        check=True,
    )
    base_url = f"http://localhost:{ha_port}"
    try:
        _wait_for_ha(base_url, timeout=600)
        yield base_url
    finally:
        subprocess.run(
            ["docker", "compose", "-f", str(compose_file), "down", "--volumes"],
            cwd=project_root,
            check=False,
        )
