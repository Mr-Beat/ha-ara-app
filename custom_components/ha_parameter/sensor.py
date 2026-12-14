"""Sensor platform for the ParaMeter integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfEnergy, UnitOfVolume
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import ParaMeterDataUpdateCoordinator

CATEGORY_META: dict[str, tuple[str, SensorDeviceClass, str, str, str]] = {
    "heating": (
        "Heizung Verbrauch",
        SensorDeviceClass.ENERGY,
        UnitOfEnergy.KILO_WATT_HOUR,
        "consumption_kwh",
        "mdi:radiator",
    ),
    "warmwater": (
        "Warmwasser Verbrauch",
        SensorDeviceClass.ENERGY,
        UnitOfEnergy.KILO_WATT_HOUR,
        "consumption_kwh",
        "mdi:water-thermometer",
    ),
    "coldwater": (
        "Kaltwasser Verbrauch",
        SensorDeviceClass.WATER,
        UnitOfVolume.CUBIC_METERS,
        "consumption",
        "mdi:water",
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
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up ParaMeter sensors from a config entry."""
    coordinator: ParaMeterDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    data = coordinator.data or {}

    entities: list[SensorEntity] = []

    for cat_key in data.get("categories", {}):
        entities.append(ParaMeterCategorySensor(coordinator, entry, cat_key))

    for device_number in data.get("meters", {}):
        entities.append(ParaMeterMeterSensor(coordinator, entry, device_number))

    async_add_entities(entities)


def _build_device_info(entry: ConfigEntry, data: dict[str, Any], group_key: str) -> DeviceInfo:
    unit_id = data.get("tenant_unit_id", entry.entry_id)
    unit_label = data.get("unit_label", "Unit")
    group_label = DEVICE_GROUPS.get(group_key, group_key.title())
    return DeviceInfo(
        identifiers={(DOMAIN, f"{unit_id}_{group_key}")},
        name=f"{group_label} – {unit_label}",
        manufacturer="ParaMeter",
        model="ParaMeter",
        entry_type=DeviceEntryType.SERVICE,
    )


class ParaMeterCategorySensor(CoordinatorEntity[ParaMeterDataUpdateCoordinator], SensorEntity):
    """Sensor representing monthly consumption for a category (heating, warmwater, coldwater)."""

    _attr_has_entity_name = True
    _attr_state_class = SensorStateClass.TOTAL

    def __init__(
        self,
        coordinator: ParaMeterDataUpdateCoordinator,
        entry: ConfigEntry,
        category_key: str,
    ) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._category_key = category_key

        label, device_class, unit, value_field, icon = CATEGORY_META.get(
            category_key,
            (
                category_key.title(),
                SensorDeviceClass.ENERGY,
                UnitOfEnergy.KILO_WATT_HOUR,
                "consumption_kwh",
                "mdi:gauge",
            ),
        )
        self._value_field = value_field
        self._attr_name = label
        self._attr_device_class = device_class
        self._attr_native_unit_of_measurement = unit
        self._attr_icon = icon
        self._attr_unique_id = f"{entry.entry_id}_cat_{category_key}"

    @property
    def device_info(self) -> DeviceInfo:
        return _build_device_info(self._entry, self.coordinator.data or {}, "summary")

    @property
    def native_value(self) -> float | None:
        cat = (self.coordinator.data or {}).get("categories", {}).get(self._category_key)
        if not cat:
            return None
        return cat.get(self._value_field)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data or {}
        cat = data.get("categories", {}).get(self._category_key, {})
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
        entry: ConfigEntry,
        device_number: str,
    ) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._device_number = device_number

        meter = (coordinator.data or {}).get("meters", {}).get(device_number, {})
        cost_type = meter.get("cost_type", "coldwater")
        self._cost_type = cost_type
        device_type = meter.get("device_type", "")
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
        meter = (self.coordinator.data or {}).get("meters", {}).get(self._device_number)
        if not meter:
            return None
        val = meter.get("period_end_value")
        if val is None:
            val = meter.get("period_begin_value")
        return val

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        meter = (self.coordinator.data or {}).get("meters", {}).get(self._device_number, {})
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
