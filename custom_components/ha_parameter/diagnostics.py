"""Diagnostics support for ParaMeter."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant

from . import ParaMeterConfigEntry
from .const import CONF_TENANT_UNIT_ID

TO_REDACT = {
    CONF_USERNAME,
    CONF_PASSWORD,
    CONF_TENANT_UNIT_ID,
    "tenant_unit_id",
    "real_estate_id",
    "address",
    "unit_label",
    "device_number",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,
    entry: ParaMeterConfigEntry,
) -> dict[str, Any]:
    """Return diagnostics for a config entry with sensitive data redacted."""
    raw_data = asdict(entry.runtime_data.data) if entry.runtime_data.data is not None else {}
    return {
        "entry_data": async_redact_data(dict(entry.data), TO_REDACT),
        "coordinator_data": async_redact_data(raw_data, TO_REDACT),
    }
