"""Config flow for the ParaMeter integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import ParaMeterApiClient, ParaMeterApiError, ParaMeterAuthError
from .const import CONF_AREA, CONF_TENANT_UNIT_ID, DOMAIN

_LOGGER = logging.getLogger(__name__)

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_USERNAME): str,
        vol.Required(CONF_PASSWORD): str,
    }
)


class ParaMeterConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for ParaMeter."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            session = async_get_clientsession(self.hass)
            client = ParaMeterApiClient(
                session=session,
                username=user_input[CONF_USERNAME],
                password=user_input[CONF_PASSWORD],
            )
            try:
                units = await client.async_get_units()
            except ParaMeterAuthError:
                errors["base"] = "invalid_auth"
            except ParaMeterApiError:
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected exception during ParaMeter login")
                errors["base"] = "unknown"
            else:
                if not units:
                    errors["base"] = "no_units"
                else:
                    unit = units[0]
                    tenant_unit_id = unit["tenantUnitId"]
                    area = unit["area"]

                    await self.async_set_unique_id(tenant_unit_id)
                    self._abort_if_unique_id_configured()

                    unit_label = ""
                    try:
                        token = await client.async_get_access_token()
                        unit_label = await client.async_get_unit_label(token, tenant_unit_id, area)
                    except ParaMeterApiError:
                        pass

                    data = {
                        CONF_USERNAME: user_input[CONF_USERNAME],
                        CONF_PASSWORD: user_input[CONF_PASSWORD],
                        CONF_TENANT_UNIT_ID: tenant_unit_id,
                        CONF_AREA: area,
                    }
                    label = unit_label or user_input[CONF_USERNAME]
                    title = f"ParaMeter ({label})"
                    return self.async_create_entry(title=title, data=data)

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
        )
