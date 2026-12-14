"""Diagnostics tests for ParaMeter."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ha_parameter.const import CONF_TENANT_UNIT_ID, DOMAIN
from custom_components.ha_parameter.diagnostics import async_get_config_entry_diagnostics

from .conftest import MOCK_CONFIG_DATA, MOCK_PARAM_DATA


async def test_diagnostics_redaction(hass: HomeAssistant) -> None:
    """Test all sensitive fields are redacted in diagnostics output."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=2,
        title="ParaMeter (Musterstraße 1)",
        data=MOCK_CONFIG_DATA,
        unique_id="unit-1234",
    )
    entry.add_to_hass(hass)

    with patch(
        "custom_components.ha_parameter.api.ParaMeterApiClient.async_fetch_data",
        new=AsyncMock(return_value=MOCK_PARAM_DATA),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["entry_data"][CONF_USERNAME] == "**REDACTED**"
    assert diag["entry_data"][CONF_PASSWORD] == "**REDACTED**"
    assert diag["entry_data"][CONF_TENANT_UNIT_ID] == "**REDACTED**"
    assert diag["coordinator_data"]["tenant_unit_id"] == "**REDACTED**"
    assert diag["coordinator_data"]["real_estate_id"] == "**REDACTED**"
    assert diag["coordinator_data"]["address"] == "**REDACTED**"
    assert diag["coordinator_data"]["unit_label"] == "**REDACTED**"
