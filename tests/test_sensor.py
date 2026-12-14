"""Sensor and device registry tests for ParaMeter."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ha_parameter.const import DOMAIN

from .conftest import MOCK_CONFIG_DATA, MOCK_PARAM_DATA


async def test_sensors_and_devices(hass: HomeAssistant) -> None:
    """Test sensor creation, values, unique_ids, state_class, and unload."""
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

    ent_reg = er.async_get(hass)
    dev_reg = dr.async_get(hass)

    # Check meter sensor with period_end_value and TOTAL_INCREASING
    state_heat = hass.states.get("sensor.bad_heizung_100001")
    assert state_heat is not None
    assert state_heat.state == "10.5"
    assert state_heat.attributes["unit_of_measurement"] == "MWh"
    assert state_heat.attributes["state_class"] == "total_increasing"

    ent_heat = ent_reg.async_get("sensor.bad_heizung_100001")
    assert ent_heat is not None
    assert ent_heat.unique_id == "unit-1234_meter_100001"

    # Check fallback to period_begin_value when period_end_value is None
    state_garden = hass.states.get("sensor.garten_kaltwasser_200002")
    assert state_garden is not None
    assert state_garden.state == "5.0"
    assert state_garden.attributes["unit_of_measurement"] == "m³"

    # Check device grouping and via_device linkage
    summary_dev = dev_reg.async_get_device(identifiers={(DOMAIN, "unit-1234_summary")})
    heating_dev = dev_reg.async_get_device(identifiers={(DOMAIN, "unit-1234_heating")})
    assert summary_dev is not None
    assert heating_dev is not None
    assert heating_dev.via_device_id == summary_dev.id

    assert await hass.config_entries.async_unload(entry.entry_id)
