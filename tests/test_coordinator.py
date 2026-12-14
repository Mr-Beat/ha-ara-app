"""Coordinator and API parsing tests for ParaMeter."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ha_parameter.api import (
    ParaMeterApiError,
    ParaMeterAuthError,
    parse_eed_response,
)
from custom_components.ha_parameter.const import DOMAIN

from .conftest import MOCK_CONFIG_DATA


async def test_coordinator_auth_error_triggers_reauth(hass: HomeAssistant) -> None:
    """Test auth errors put the config entry into SETUP_ERROR."""
    entry = MockConfigEntry(domain=DOMAIN, version=2, data=MOCK_CONFIG_DATA, unique_id="unit-auth")
    entry.add_to_hass(hass)

    with patch(
        "custom_components.ha_parameter.api.ParaMeterApiClient.async_fetch_data",
        new=AsyncMock(side_effect=ParaMeterAuthError("Unauthorized")),
    ):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.SETUP_ERROR


async def test_coordinator_api_error_triggers_retry(hass: HomeAssistant) -> None:
    """Test transient API errors put the config entry into SETUP_RETRY."""
    entry = MockConfigEntry(domain=DOMAIN, version=2, data=MOCK_CONFIG_DATA, unique_id="unit-net")
    entry.add_to_hass(hass)

    with patch(
        "custom_components.ha_parameter.api.ParaMeterApiClient.async_fetch_data",
        new=AsyncMock(side_effect=ParaMeterApiError("Timeout")),
    ):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.SETUP_RETRY


def test_parse_eed_response_empty() -> None:
    """Test parse_eed_response handles empty responses cleanly."""
    parsed = parse_eed_response(
        [],
        reading_date="2026-12-01T00:00:00",
        tenant_unit_id="unit-1",
        real_estate_id="re-1",
        area=1,
        real_estate={},
    )
    assert parsed.categories == {}
    assert parsed.meters == {}
    assert parsed.unit_label == "unit-1"


def test_parse_eed_response_valid() -> None:
    """Test parse_eed_response parses categories and meters into typed models."""
    raw = [
        {
            "costType": "HEATING",
            "averageConsumption": 300.5,
            "currentConsumptionPeriod": {
                "calculatedDate": "2026-12-01T00:00:00",
                "deviceConsumptionSummaries": [{"consumption": 0.4, "consumptionAsKwh": 400.0}],
                "deviceConsumptions": [
                    {
                        "deviceNumber": "99999",
                        "deviceType": "HEATMETER",
                        "roomType": "BATHROOM",
                        "roomName": "BA",
                        "periodBeginValue": 1.0,
                        "periodEndValue": 1.4,
                        "percentShare": 100.0,
                        "energyBaseCalculation": {
                            "consumptionKwhFormula": {
                                "consumption": 0.4,
                                "consumptionAsKwh": 400.0,
                            },
                        },
                    }
                ],
            },
            "lastMonthConsumptionPeriod": {},
        }
    ]
    parsed = parse_eed_response(
        raw,
        reading_date="2026-11-01T00:00:00",
        tenant_unit_id="unit-1",
        real_estate_id="re-1",
        area=23,
        real_estate={"address": {"streets": [{"streetName": "Testweg", "houseNumber": "5"}]}},
    )
    assert parsed.unit_label == "Testweg 5"
    assert parsed.categories["heating"].consumption_kwh == 400.0
    assert parsed.meters["99999"].current_value == 1.4
