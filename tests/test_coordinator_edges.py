"""Additional tests for unexpected coordinator failures."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
from homeassistant.helpers.update_coordinator import UpdateFailed

from custom_components.up_coop.const import CONF_CODE_CESU, CONF_PASSWORD
from custom_components.up_coop.coordinator import UpCesuDataUpdateCoordinator


@pytest.mark.asyncio
async def test_coordinator_wraps_unexpected_fetch_errors():
    """Unexpected client failures become UpdateFailed and increment failures."""
    entry = MagicMock()
    entry.data = {CONF_CODE_CESU: "test-code", CONF_PASSWORD: "test-password"}
    entry.options = {}
    coordinator = UpCesuDataUpdateCoordinator(MagicMock(), entry)
    coordinator.client.async_fetch = AsyncMock(side_effect=RuntimeError("boom"))

    with pytest.raises(UpdateFailed, match="boom"):
        await coordinator._async_update_data()

    assert coordinator.consecutive_failures == 1
