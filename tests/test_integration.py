"""Tests for the ParaMeter integration."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ha_parameter.api import (
    ParaMeterApiError,
    ParaMeterAuthError,
    _parse_eed_response,
)
from custom_components.ha_parameter.const import CONF_AREA, CONF_TENANT_UNIT_ID, DOMAIN
from custom_components.ha_parameter.diagnostics import async_get_config_entry_diagnostics

MOCK_CONFIG_DATA = {
    CONF_USERNAME: "user@example.com",
    CONF_PASSWORD: "super-secret-password",
    CONF_TENANT_UNIT_ID: "unit-1234",
    CONF_AREA: 23,
}

MOCK_FETCH_DATA = {
    "updated_at": "2026-12-14T12:00:00+00:00",
    "reading_date": "2026-11-01T00:00:00",
    "tenant_unit_id": "unit-1234",
    "real_estate_id": "re-5678",
    "area": 23,
    "unit_label": "Musterstraße 1",
    "address": {"streets": [{"streetName": "Musterstraße", "houseNumber": "1"}]},
    "categories": {
        "heating": {
            "consumption": 0.5,
            "consumption_kwh": 500.0,
            "last_month_consumption": 0.2,
            "last_month_consumption_kwh": 200.0,
            "average_consumption": 350.0,
            "calculated_date": "2026-12-01T00:00:00",
        },
        "coldwater": {
            "consumption": 1.25,
            "consumption_kwh": 0.0,
            "last_month_consumption": 1.1,
            "last_month_consumption_kwh": 0.0,
            "average_consumption": None,
            "calculated_date": "2026-12-01T00:00:00",
        },
    },
    "meters": {
        "100001": {
            "cost_type": "heating",
            "device_type": "HEATMETER",
            "room": "BATHROOM",
            "room_name": "BA",
            "period_begin_value": 10.0,
            "period_end_value": 10.5,
            "begin_date": "2026-11-01T00:00:00",
            "end_date": "2026-11-30T23:59:59",
            "consumption": 0.5,
            "consumption_kwh": 500.0,
            "percent_share": 100.0,
            "last_month_end_value": 10.0,
            "last_month_consumption": 0.2,
            "last_month_consumption_kwh": 200.0,
        },
        "200002": {
            "cost_type": "coldwater",
            "device_type": "COLDWATERMETER",
            "room": "GARAGE",
            "room_name": "GA",
            "period_begin_value": 5.0,
            "period_end_value": None,
            "begin_date": "2026-11-01T00:00:00",
            "end_date": "2026-11-15T23:59:59",
            "consumption": 0.0,
            "consumption_kwh": 0.0,
            "percent_share": 0.0,
            "last_month_end_value": 5.0,
            "last_month_consumption": 1.1,
            "last_month_consumption_kwh": 0.0,
        },
    },
}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Enable custom integrations for all tests."""


async def test_config_flow_success(hass: HomeAssistant) -> None:
    """Test successful user config flow."""
    with (
        patch(
            "custom_components.ha_parameter.config_flow.ParaMeterApiClient.async_get_units",
            new=AsyncMock(return_value=[{"tenantUnitId": "unit-1234", "area": 23}]),
        ),
        patch(
            "custom_components.ha_parameter.config_flow.ParaMeterApiClient.async_get_access_token",
            new=AsyncMock(return_value="fake-token"),
        ),
        patch(
            "custom_components.ha_parameter.config_flow.ParaMeterApiClient.async_get_unit_label",
            new=AsyncMock(return_value="Musterstraße 1"),
        ),
        patch(
            "custom_components.ha_parameter.api.ParaMeterApiClient.async_fetch_data",
            new=AsyncMock(return_value=MOCK_FETCH_DATA),
        ),
    ):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
        assert result["type"] is FlowResultType.FORM

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_USERNAME: "user@example.com", CONF_PASSWORD: "secret"},
        )
        assert result["type"] is FlowResultType.CREATE_ENTRY
        assert result["title"] == "ParaMeter (Musterstraße 1)"
        assert result["data"][CONF_TENANT_UNIT_ID] == "unit-1234"


async def test_config_flow_already_configured(hass: HomeAssistant) -> None:
    """Test config flow aborts when unit is already configured."""
    entry = MockConfigEntry(domain=DOMAIN, data=MOCK_CONFIG_DATA, unique_id="unit-1234")
    entry.add_to_hass(hass)

    with (
        patch(
            "custom_components.ha_parameter.config_flow.ParaMeterApiClient.async_get_units",
            new=AsyncMock(return_value=[{"tenantUnitId": "unit-1234", "area": 23}]),
        ),
        patch(
            "custom_components.ha_parameter.config_flow.ParaMeterApiClient.async_get_access_token",
            new=AsyncMock(return_value="fake-token"),
        ),
        patch(
            "custom_components.ha_parameter.config_flow.ParaMeterApiClient.async_get_unit_label",
            new=AsyncMock(return_value="Musterstraße 1"),
        ),
    ):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_USERNAME: "user@example.com", CONF_PASSWORD: "secret"},
        )
        assert result["type"] is FlowResultType.ABORT
        assert result["reason"] == "already_configured"


async def test_config_flow_invalid_auth(hass: HomeAssistant) -> None:
    """Test config flow with invalid credentials."""
    with patch(
        "custom_components.ha_parameter.config_flow.ParaMeterApiClient.async_get_units",
        new=AsyncMock(side_effect=ParaMeterAuthError("Invalid credentials")),
    ):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_USERNAME: "user@example.com", CONF_PASSWORD: "wrong"},
        )
        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": "invalid_auth"}


async def test_config_flow_cannot_connect(hass: HomeAssistant) -> None:
    """Test config flow when API cannot be reached."""
    with patch(
        "custom_components.ha_parameter.config_flow.ParaMeterApiClient.async_get_units",
        new=AsyncMock(side_effect=ParaMeterApiError("Timeout")),
    ):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_USERNAME: "user@example.com", CONF_PASSWORD: "secret"},
        )
        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": "cannot_connect"}


async def test_reauth_flow(hass: HomeAssistant) -> None:
    """Test reauth flow updates credentials and reloads entry."""
    entry = MockConfigEntry(domain=DOMAIN, data=MOCK_CONFIG_DATA, unique_id="unit-1234")
    entry.add_to_hass(hass)

    with (
        patch(
            "custom_components.ha_parameter.config_flow.ParaMeterApiClient.async_get_units",
            new=AsyncMock(return_value=[{"tenantUnitId": "unit-1234", "area": 23}]),
        ),
        patch(
            "custom_components.ha_parameter.config_flow.ParaMeterApiClient.async_get_access_token",
            new=AsyncMock(return_value="fake-token"),
        ),
        patch(
            "custom_components.ha_parameter.config_flow.ParaMeterApiClient.async_get_unit_label",
            new=AsyncMock(return_value="Musterstraße 1"),
        ),
        patch(
            "custom_components.ha_parameter.api.ParaMeterApiClient.async_fetch_data",
            new=AsyncMock(return_value=MOCK_FETCH_DATA),
        ),
    ):
        result = await entry.start_reauth_flow(hass)
        assert result["type"] is FlowResultType.FORM
        assert result["step_id"] == "reauth_confirm"

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_USERNAME: "user@example.com", CONF_PASSWORD: "new-password"},
        )
        assert result["type"] is FlowResultType.ABORT
        assert result["reason"] == "reauth_successful"
        assert entry.data[CONF_PASSWORD] == "new-password"


async def test_coordinator_auth_and_api_errors(hass: HomeAssistant) -> None:
    """Test coordinator maps auth and API errors properly."""
    entry_auth = MockConfigEntry(domain=DOMAIN, data=MOCK_CONFIG_DATA, unique_id="unit-auth")
    entry_auth.add_to_hass(hass)

    with patch(
        "custom_components.ha_parameter.api.ParaMeterApiClient.async_fetch_data",
        new=AsyncMock(side_effect=ParaMeterAuthError("Unauthorized")),
    ):
        await hass.config_entries.async_setup(entry_auth.entry_id)
        await hass.async_block_till_done()
    assert entry_auth.state is ConfigEntryState.SETUP_ERROR

    entry_net = MockConfigEntry(domain=DOMAIN, data=MOCK_CONFIG_DATA, unique_id="unit-net")
    entry_net.add_to_hass(hass)

    with patch(
        "custom_components.ha_parameter.api.ParaMeterApiClient.async_fetch_data",
        new=AsyncMock(side_effect=ParaMeterApiError("Timeout")),
    ):
        await hass.config_entries.async_setup(entry_net.entry_id)
        await hass.async_block_till_done()
    assert entry_net.state is ConfigEntryState.SETUP_RETRY


async def test_sensors_and_diagnostics(hass: HomeAssistant) -> None:
    """Test sensor creation, values, fallback, and diagnostics redaction."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="ParaMeter (Musterstraße 1)",
        data=MOCK_CONFIG_DATA,
        unique_id="unit-1234",
    )
    entry.add_to_hass(hass)

    with patch(
        "custom_components.ha_parameter.api.ParaMeterApiClient.async_fetch_data",
        new=AsyncMock(return_value=MOCK_FETCH_DATA),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    state_heat = hass.states.get("sensor.bad_heizung_100001")
    assert state_heat is not None
    assert state_heat.state == "10.5"
    assert state_heat.attributes["unit_of_measurement"] == "MWh"

    state_garden = hass.states.get("sensor.garten_kaltwasser_200002")
    assert state_garden is not None
    assert state_garden.state == "5.0"
    assert state_garden.attributes["unit_of_measurement"] == "m³"

    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert diag["entry_data"][CONF_USERNAME] == "**REDACTED**"
    assert diag["entry_data"][CONF_PASSWORD] == "**REDACTED**"
    assert diag["entry_data"][CONF_TENANT_UNIT_ID] == "**REDACTED**"
    assert diag["coordinator_data"]["address"] == "**REDACTED**"

    assert await hass.config_entries.async_unload(entry.entry_id)


def test_parse_eed_response_empty() -> None:
    """Test _parse_eed_response handles empty API responses cleanly."""
    parsed = _parse_eed_response(
        [],
        reading_date="2026-12-01T00:00:00",
        tenant_unit_id="unit-1",
        real_estate_id="re-1",
        area=1,
        real_estate={},
    )
    assert parsed["categories"] == {}
    assert parsed["meters"] == {}
    assert parsed["unit_label"] == "unit-1"
