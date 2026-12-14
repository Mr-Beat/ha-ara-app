"""Config flow for the ParaMeter integration."""

from __future__ import annotations

from collections.abc import Mapping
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

    async def _async_validate_and_get_unit(
        self, username: str, password: str
    ) -> tuple[dict[str, Any], str]:
        """Validate credentials and return unit data + address label."""
        session = async_get_clientsession(self.hass)
        client = ParaMeterApiClient(session=session, username=username, password=password)
        units = await client.async_get_units()
        if not units:
            raise ParaMeterApiError("no_units")

        unit = units[0]
        tenant_unit_id: str = unit["tenantUnitId"]
        area: int = unit["area"]

        unit_label = ""
        try:
            token = await client.async_get_access_token()
            unit_label = await client.async_get_unit_label(token, tenant_unit_id, area)
        except ParaMeterApiError:
            pass

        data: dict[str, Any] = {
            CONF_USERNAME: username,
            CONF_PASSWORD: password,
            CONF_TENANT_UNIT_ID: tenant_unit_id,
            CONF_AREA: area,
        }
        return data, unit_label

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            try:
                data, unit_label = await self._async_validate_and_get_unit(
                    user_input[CONF_USERNAME],
                    user_input[CONF_PASSWORD],
                )
            except ParaMeterAuthError:
                errors["base"] = "invalid_auth"
            except ParaMeterApiError as err:
                errors["base"] = "no_units" if str(err) == "no_units" else "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected exception during ParaMeter login")
                errors["base"] = "unknown"
            else:
                await self.async_set_unique_id(data[CONF_TENANT_UNIT_ID])
                self._abort_if_unique_id_configured()

                label = unit_label or user_input[CONF_USERNAME]
                return self.async_create_entry(title=f"ParaMeter ({label})", data=data)

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Handle reauthentication when credentials expire or change."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm reauthentication with updated credentials."""
        errors: dict[str, str] = {}
        reauth_entry = self._get_reauth_entry()

        if user_input is not None:
            try:
                data, _ = await self._async_validate_and_get_unit(
                    user_input[CONF_USERNAME],
                    user_input[CONF_PASSWORD],
                )
            except ParaMeterAuthError:
                errors["base"] = "invalid_auth"
            except ParaMeterApiError as err:
                errors["base"] = "no_units" if str(err) == "no_units" else "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected exception during ParaMeter reauth")
                errors["base"] = "unknown"
            else:
                return self.async_update_reload_and_abort(reauth_entry, data=data)

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_USERNAME,
                        default=reauth_entry.data.get(CONF_USERNAME, ""),
                    ): str,
                    vol.Required(CONF_PASSWORD): str,
                }
            ),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle reconfiguration of credentials from the UI."""
        errors: dict[str, str] = {}
        reconfigure_entry = self._get_reconfigure_entry()

        if user_input is not None:
            try:
                data, _ = await self._async_validate_and_get_unit(
                    user_input[CONF_USERNAME],
                    user_input[CONF_PASSWORD],
                )
            except ParaMeterAuthError:
                errors["base"] = "invalid_auth"
            except ParaMeterApiError as err:
                errors["base"] = "no_units" if str(err) == "no_units" else "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected exception during ParaMeter reconfigure")
                errors["base"] = "unknown"
            else:
                return self.async_update_reload_and_abort(reconfigure_entry, data=data)

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_USERNAME,
                        default=reconfigure_entry.data.get(CONF_USERNAME, ""),
                    ): str,
                    vol.Required(CONF_PASSWORD): str,
                }
            ),
            errors=errors,
        )
