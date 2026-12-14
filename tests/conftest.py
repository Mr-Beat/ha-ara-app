"""Shared fixtures for ParaMeter tests."""

from __future__ import annotations

import pytest
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME

from custom_components.ha_parameter.const import CONF_AREA, CONF_TENANT_UNIT_ID
from custom_components.ha_parameter.models import (
    CategoryConsumption,
    MeterReading,
    ParaMeterData,
    UnitInfo,
)

MOCK_CONFIG_DATA = {
    CONF_USERNAME: "user@example.com",
    CONF_PASSWORD: "super-secret-password",
    CONF_TENANT_UNIT_ID: "unit-1234",
    CONF_AREA: 23,
}

MOCK_UNIT_INFO = UnitInfo(
    tenant_unit_id="unit-1234",
    area=23,
    unit_label="Musterstraße 1",
)

MOCK_PARAM_DATA = ParaMeterData(
    updated_at="2026-12-14T12:00:00+00:00",
    reading_date="2026-11-01T00:00:00",
    tenant_unit_id="unit-1234",
    real_estate_id="re-5678",
    area=23,
    unit_label="Musterstraße 1",
    address={"streets": [{"streetName": "Musterstraße", "houseNumber": "1"}]},
    categories={
        "heating": CategoryConsumption(
            cost_type="heating",
            consumption=0.5,
            consumption_kwh=500.0,
            last_month_consumption=0.2,
            last_month_consumption_kwh=200.0,
            average_consumption=350.0,
            calculated_date="2026-12-01T00:00:00",
        ),
        "coldwater": CategoryConsumption(
            cost_type="coldwater",
            consumption=1.25,
            consumption_kwh=0.0,
            last_month_consumption=1.1,
            last_month_consumption_kwh=0.0,
            average_consumption=None,
            calculated_date="2026-12-01T00:00:00",
        ),
    },
    meters={
        "100001": MeterReading(
            device_number="100001",
            cost_type="heating",
            device_type="HEATMETER",
            room="BATHROOM",
            room_name="BA",
            period_begin_value=10.0,
            period_end_value=10.5,
            begin_date="2026-11-01T00:00:00",
            end_date="2026-11-30T23:59:59",
            consumption=0.5,
            consumption_kwh=500.0,
            percent_share=100.0,
            last_month_end_value=10.0,
            last_month_consumption=0.2,
            last_month_consumption_kwh=200.0,
        ),
        "200002": MeterReading(
            device_number="200002",
            cost_type="coldwater",
            device_type="COLDWATERMETER",
            room="GARAGE",
            room_name="GA",
            period_begin_value=5.0,
            period_end_value=None,
            begin_date="2026-11-01T00:00:00",
            end_date="2026-11-15T23:59:59",
            consumption=0.0,
            consumption_kwh=0.0,
            percent_share=0.0,
            last_month_end_value=5.0,
            last_month_consumption=1.1,
            last_month_consumption_kwh=0.0,
        ),
    },
)


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Enable custom integrations for all tests."""
