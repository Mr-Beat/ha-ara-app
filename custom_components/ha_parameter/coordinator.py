"""DataUpdateCoordinator for the ParaMeter integration."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import ParaMeterApiClient, ParaMeterApiError, ParaMeterAuthError
from .const import CONF_AREA, CONF_TENANT_UNIT_ID, DEFAULT_SCAN_INTERVAL, DOMAIN
from .models import ParaMeterData

_LOGGER = logging.getLogger(__name__)


class ParaMeterDataUpdateCoordinator(DataUpdateCoordinator[ParaMeterData]):
    """Class to manage fetching ParaMeter data from the API."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.entry = entry
        session = async_get_clientsession(hass)
        self.client = ParaMeterApiClient(
            session=session,
            username=entry.data[CONF_USERNAME],
            password=entry.data[CONF_PASSWORD],
        )
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{entry.entry_id}",
            update_interval=DEFAULT_SCAN_INTERVAL,
        )

    async def _async_update_data(self) -> ParaMeterData:
        """Fetch typed data from ParaMeter API."""
        try:
            return await self.client.async_fetch_data(
                tenant_unit_id=self.entry.data.get(CONF_TENANT_UNIT_ID),
                area=self.entry.data.get(CONF_AREA),
            )
        except ParaMeterAuthError as err:
            raise ConfigEntryAuthFailed(f"Authentication failed: {err}") from err
        except ParaMeterApiError as err:
            raise UpdateFailed(f"Error communicating with ParaMeter API: {err}") from err
