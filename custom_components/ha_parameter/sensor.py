"""Sensor platform for the ParaMeter integration."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfEnergy, UnitOfVolume
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import ParaMeterConfigEntry
from .const import DOMAIN
from .coordinator import ParaMeterDataUpdateCoordinator


@dataclass(frozen=True, kw_only=True)
class ParaMeterCategorySensorDescription(SensorEntityDescription):
    """Describes a ParaMeter category consumption sensor."""

    value_field: str


CATEGORY_DESCRIPTIONS: dict[str, ParaMeterCategorySensorDescription] = {
    "heating": ParaMeterCategorySensorDescription(
        key="heating",
        translation_key="heating_consumption",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL,
        icon="mdi:radiator",
        value_field="consumption_kwh",
    ),
    "warmwater": ParaMeterCategorySensorDescription(
        key="warmwater",
        translation_key="warmwater_consumption",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL,
        icon="mdi:water-thermometer",
        value_field="consumption_kwh",
    ),
    "coldwater": ParaMeterCategorySensorDescription(
        key="coldwater",
        translation_key="coldwater_consumption",
        device_class=SensorDeviceClass.WATER,
        native_unit_of_measurement=UnitOfVolume.CUBIC_METERS,
        state_class=SensorStateClass.TOTAL,
        icon="mdi:water",
        value_field="consumption",
    ),
}

DEVICE_GROUPS: dict[str, str] = {
    "summary": "Verbrauch (Gesamt)",
    "heating": "Heizung",
    "warmwater": "Warmwasser",
    "coldwater": "Kaltwasser",
}

METER_TYPE_LABELS: dict[str, tuple[str, str]] = {
    "heating": ("Heizung", "mdi:radiator"),
    "warmwater": ("Warmwasser", "mdi:water-thermometer"),
    "coldwater": ("Kaltwasser", "mdi:water"),
}

ROOM_TRANSLATIONS: dict[str, str] = {
    "BATHROOM": "Bad",
    "WC": "WC",
    "WASHHOUSE": "Waschküche",
    "GARAGE": "Garten",
    "GA": "Garten",
    "KITCHEN": "Küche",
    "LIVINGROOM": "Wohnzimmer",
    "BEDROOM": "Schlafzimmer",
    "HALLWAY": "Flur",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ParaMeterConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up ParaMeter sensors from a config entry."""
    coordinator = entry.runtime_data
    data = coordinator.data or {}

    entities: list[SensorEntity] = []

    for cat_key in data.get("categories", {}):
        description = CATEGORY_DESCRIPTIONS.get(
            cat_key,
            ParaMeterCategorySensorDescription(
                key=cat_key,
                name=cat_key.title(),
                device_class=SensorDeviceClass.ENERGY,
                native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
                state_class=SensorStateClass.TOTAL,
                icon="mdi:gauge",
                value_field="consumption_kwh",
            ),
        )
        entities.append(ParaMeterCategorySensor(coordinator, entry, description))

    for device_number in data.get("meters", {}):
        entities.append(ParaMeterMeterSensor(coordinator, entry, device_number))

    async_add_entities(entities)


def _build_device_info(
    entry: ParaMeterConfigEntry,
    data: dict[str, Any],
    group_key: str,
) -> DeviceInfo:
    unit_id = str(data.get("tenant_unit_id", entry.entry_id))
    unit_label = str(data.get("unit_label", "Unit"))
    group_label = DEVICE_GROUPS.get(group_key, group_key.title())
    return DeviceInfo(
        identifiers={(DOMAIN, f"{unit_id}_{group_key}")},
        name=f"{group_label} – {unit_label}",
        manufacturer="ParaMeter",
        model="ParaMeter",
        entry_type=DeviceEntryType.SERVICE,
    )


class ParaMeterCategorySensor(CoordinatorEntity[ParaMeterDataUpdateCoordinator], SensorEntity):
    """Sensor representing monthly consumption for a category."""

    entity_description: ParaMeterCategorySensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: ParaMeterDataUpdateCoordinator,
        entry: ParaMeterConfigEntry,
        description: ParaMeterCategorySensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._entry = entry
        self._category_key = description.key
        self._attr_unique_id = f"{entry.entry_id}_cat_{description.key}"

    @property
    def device_info(self) -> DeviceInfo:
        return _build_device_info(self._entry, self.coordinator.data or {}, "summary")

    @property
    def native_value(self) -> float | None:
        cat: dict[str, Any] | None = (
            (self.coordinator.data or {}).get("categories", {}).get(self._category_key)
        )
        if not cat:
            return None
        val = cat.get(self.entity_description.value_field)
        return float(val) if isinstance(val, (int, float)) else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data or {}
        cat: dict[str, Any] = data.get("categories", {}).get(self._category_key, {})
        return {
            "reading_date": data.get("reading_date"),
            "consumption_native": cat.get("consumption"),
            "consumption_kwh": cat.get("consumption_kwh"),
            "last_month_consumption": cat.get("last_month_consumption"),
            "last_month_consumption_kwh": cat.get("last_month_consumption_kwh"),
            "average_consumption": cat.get("average_consumption"),
            "calculated_date": cat.get("calculated_date"),
        }


class ParaMeterMeterSensor(CoordinatorEntity[ParaMeterDataUpdateCoordinator], SensorEntity):
    """Sensor representing an individual physical meter reading."""

    _attr_has_entity_name = True
    _attr_state_class = SensorStateClass.TOTAL

    def __init__(
        self,
        coordinator: ParaMeterDataUpdateCoordinator,
        entry: ParaMeterConfigEntry,
        device_number: str,
    ) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._device_number = device_number

        meter: dict[str, Any] = (coordinator.data or {}).get("meters", {}).get(device_number, {})
        cost_type = str(meter.get("cost_type", "coldwater"))
        self._cost_type = cost_type
        device_type = str(meter.get("device_type", ""))
        raw_room = str(meter.get("room") or meter.get("room_name") or "").upper()
        room_de = ROOM_TRANSLATIONS.get(raw_room, raw_room.title() if raw_room else "")

        if device_type == "HEATMETER":
            self._attr_device_class = SensorDeviceClass.ENERGY
            self._attr_native_unit_of_measurement = UnitOfEnergy.MEGA_WATT_HOUR
        else:
            self._attr_device_class = SensorDeviceClass.WATER
            self._attr_native_unit_of_measurement = UnitOfVolume.CUBIC_METERS

        type_label, icon = METER_TYPE_LABELS.get(cost_type, ("Zähler", "mdi:counter"))
        self._attr_icon = icon
        if room_de:
            self._attr_name = f"{room_de} {type_label} ({device_number})"
            self._attr_suggested_object_id = f"{room_de}_{type_label}_{device_number}".lower()
        else:
            self._attr_name = f"{type_label} ({device_number})"
            self._attr_suggested_object_id = f"{type_label}_{device_number}".lower()
        self._attr_unique_id = f"{entry.entry_id}_meter_{device_number}"

    @property
    def device_info(self) -> DeviceInfo:
        group_key = self._cost_type if self._cost_type in DEVICE_GROUPS else "summary"
        return _build_device_info(self._entry, self.coordinator.data or {}, group_key)

    @property
    def native_value(self) -> float | None:
        meter: dict[str, Any] | None = (
            (self.coordinator.data or {}).get("meters", {}).get(self._device_number)
        )
        if not meter:
            return None
        val = meter.get("period_end_value")
        if val is None:
            val = meter.get("period_begin_value")
        return float(val) if isinstance(val, (int, float)) else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        meter: dict[str, Any] = (
            (self.coordinator.data or {}).get("meters", {}).get(self._device_number, {})
        )
        return {
            "device_number": self._device_number,
            "cost_type": meter.get("cost_type"),
            "device_type": meter.get("device_type"),
            "room": meter.get("room"),
            "room_name": meter.get("room_name"),
            "period_begin_value": meter.get("period_begin_value"),
            "period_end_value": meter.get("period_end_value"),
            "consumption": meter.get("consumption"),
            "consumption_kwh": meter.get("consumption_kwh"),
            "percent_share": meter.get("percent_share"),
            "begin_date": meter.get("begin_date"),
            "end_date": meter.get("end_date"),
            "last_month_end_value": meter.get("last_month_end_value"),
            "last_month_consumption": meter.get("last_month_consumption"),
            "last_month_consumption_kwh": meter.get("last_month_consumption_kwh"),
        }
