"""Config flow tests for ParaMeter."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ha_parameter.api import ParaMeterApiError, ParaMeterAuthError
from custom_components.ha_parameter.const import CONF_TENANT_UNIT_ID, DOMAIN
from custom_components.ha_parameter.models import UnitInfo

from .conftest import MOCK_CONFIG_DATA, MOCK_PARAM_DATA, MOCK_UNIT_INFO


async def test_user_flow_success(hass: HomeAssistant) -> None:
    """Test successful user config flow."""
    with (
        patch(
            "custom_components.ha_parameter.config_flow.ParaMeterApiClient.async_authenticate_unit",
            new=AsyncMock(return_value=MOCK_UNIT_INFO),
        ),
        patch(
            "custom_components.ha_parameter.api.ParaMeterApiClient.async_fetch_data",
            new=AsyncMock(return_value=MOCK_PARAM_DATA),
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


async def test_user_flow_already_configured(hass: HomeAssistant) -> None:
    """Test user flow aborts when unit is already configured."""
    entry = MockConfigEntry(domain=DOMAIN, version=2, data=MOCK_CONFIG_DATA, unique_id="unit-1234")
    entry.add_to_hass(hass)

    with patch(
        "custom_components.ha_parameter.config_flow.ParaMeterApiClient.async_authenticate_unit",
        new=AsyncMock(return_value=MOCK_UNIT_INFO),
    ):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_USERNAME: "user@example.com", CONF_PASSWORD: "secret"},
        )
        assert result["type"] is FlowResultType.ABORT
        assert result["reason"] == "already_configured"


async def test_user_flow_invalid_auth(hass: HomeAssistant) -> None:
    """Test user flow with invalid credentials."""
    with patch(
        "custom_components.ha_parameter.config_flow.ParaMeterApiClient.async_authenticate_unit",
        new=AsyncMock(side_effect=ParaMeterAuthError("Invalid credentials")),
    ):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_USERNAME: "user@example.com", CONF_PASSWORD: "wrong"},
        )
        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": "invalid_auth"}


async def test_user_flow_cannot_connect(hass: HomeAssistant) -> None:
    """Test user flow when API cannot be reached."""
    with patch(
        "custom_components.ha_parameter.config_flow.ParaMeterApiClient.async_authenticate_unit",
        new=AsyncMock(side_effect=ParaMeterApiError("Timeout")),
    ):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_USERNAME: "user@example.com", CONF_PASSWORD: "secret"},
        )
        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": "cannot_connect"}


async def test_reauth_flow_success(hass: HomeAssistant) -> None:
    """Test reauth flow updates credentials and reloads entry."""
    entry = MockConfigEntry(domain=DOMAIN, version=2, data=MOCK_CONFIG_DATA, unique_id="unit-1234")
    entry.add_to_hass(hass)

    with (
        patch(
            "custom_components.ha_parameter.config_flow.ParaMeterApiClient.async_authenticate_unit",
            new=AsyncMock(return_value=MOCK_UNIT_INFO),
        ),
        patch(
            "custom_components.ha_parameter.api.ParaMeterApiClient.async_fetch_data",
            new=AsyncMock(return_value=MOCK_PARAM_DATA),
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


async def test_reauth_flow_wrong_account(hass: HomeAssistant) -> None:
    """Test reauth flow aborts when a different tenant unit is returned."""
    entry = MockConfigEntry(domain=DOMAIN, version=2, data=MOCK_CONFIG_DATA, unique_id="unit-1234")
    entry.add_to_hass(hass)

    other_unit = UnitInfo(tenant_unit_id="unit-9999", area=99, unit_label="Andere Straße 2")
    with patch(
        "custom_components.ha_parameter.config_flow.ParaMeterApiClient.async_authenticate_unit",
        new=AsyncMock(return_value=other_unit),
    ):
        result = await entry.start_reauth_flow(hass)
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_USERNAME: "other@example.com", CONF_PASSWORD: "secret"},
        )
        assert result["type"] is FlowResultType.ABORT
        assert result["reason"] == "wrong_account"


async def test_reconfigure_flow_success(hass: HomeAssistant) -> None:
    """Test reconfigure flow updates credentials cleanly."""
    entry = MockConfigEntry(domain=DOMAIN, version=2, data=MOCK_CONFIG_DATA, unique_id="unit-1234")
    entry.add_to_hass(hass)

    with (
        patch(
            "custom_components.ha_parameter.config_flow.ParaMeterApiClient.async_authenticate_unit",
            new=AsyncMock(return_value=MOCK_UNIT_INFO),
        ),
        patch(
            "custom_components.ha_parameter.api.ParaMeterApiClient.async_fetch_data",
            new=AsyncMock(return_value=MOCK_PARAM_DATA),
        ),
    ):
        result = await entry.start_reconfigure_flow(hass)
        assert result["type"] is FlowResultType.FORM
        assert result["step_id"] == "reconfigure"

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_USERNAME: "user@example.com", CONF_PASSWORD: "updated-password"},
        )
        assert result["type"] is FlowResultType.ABORT
        assert result["reason"] == "reconfigure_successful"
        assert entry.data[CONF_PASSWORD] == "updated-password"
