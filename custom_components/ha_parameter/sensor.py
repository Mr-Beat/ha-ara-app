"""Sensor platform for the ParaMeter integration."""

from __future__ import annotations

from collections.abc import Callable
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
from .models import CategoryConsumption, MeterReading, ParaMeterData


@dataclass(frozen=True, kw_only=True)
class ParaMeterCategorySensorDescription(SensorEntityDescription):
    """Describes a ParaMeter category consumption sensor."""

    value_fn: Callable[[CategoryConsumption], float]


@dataclass(frozen=True, kw_only=True)
class ParaMeterMeterSensorDescription(SensorEntityDescription):
    """Describes a ParaMeter physical meter sensor."""

    cost_type: str


CATEGORY_DESCRIPTIONS: dict[str, ParaMeterCategorySensorDescription] = {
    "heating": ParaMeterCategorySensorDescription(
        key="heating",
        translation_key="heating_consumption",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL,
        icon="mdi:radiator",
        value_fn=lambda cat: cat.consumption_kwh,
    ),
    "warmwater": ParaMeterCategorySensorDescription(
        key="warmwater",
        translation_key="warmwater_consumption",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL,
        icon="mdi:water-thermometer",
        value_fn=lambda cat: cat.consumption_kwh,
    ),
    "coldwater": ParaMeterCategorySensorDescription(
        key="coldwater",
        translation_key="coldwater_consumption",
        device_class=SensorDeviceClass.WATER,
        native_unit_of_measurement=UnitOfVolume.CUBIC_METERS,
        state_class=SensorStateClass.TOTAL,
        icon="mdi:water",
        value_fn=lambda cat: cat.consumption,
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


def _build_meter_description(meter: MeterReading) -> ParaMeterMeterSensorDescription:
    """Build a declarative SensorEntityDescription for an individual meter."""
    raw_room = (meter.room or meter.room_name).upper()
    room_de = ROOM_TRANSLATIONS.get(raw_room, raw_room.title() if raw_room else "")
    type_label, icon = METER_TYPE_LABELS.get(meter.cost_type, ("Zähler", "mdi:counter"))

    if meter.device_type == "HEATMETER":
        device_class = SensorDeviceClass.ENERGY
        unit: str = UnitOfEnergy.MEGA_WATT_HOUR
    else:
        device_class = SensorDeviceClass.WATER
        unit = UnitOfVolume.CUBIC_METERS

    name = (
        f"{room_de} {type_label} ({meter.device_number})"
        if room_de
        else f"{type_label} ({meter.device_number})"
    )
    return ParaMeterMeterSensorDescription(
        key=meter.device_number,
        name=name,
        cost_type=meter.cost_type,
        device_class=device_class,
        native_unit_of_measurement=unit,
        state_class=SensorStateClass.TOTAL_INCREASING,
        icon=icon,
    )


def _build_device_info(data: ParaMeterData, group_key: str) -> DeviceInfo:
    """Build consistent DeviceInfo grouped by cost category."""
    group_label = DEVICE_GROUPS.get(group_key, group_key.title())
    info = DeviceInfo(
        identifiers={(DOMAIN, f"{data.tenant_unit_id}_{group_key}")},
        name=f"{group_label} – {data.unit_label}",
        manufacturer="ParaMeter",
        model="ParaMeter",
        entry_type=DeviceEntryType.SERVICE,
    )
    if group_key != "summary":
        info["via_device"] = (DOMAIN, f"{data.tenant_unit_id}_summary")
    return info


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ParaMeterConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up ParaMeter sensors from a config entry."""
    coordinator = entry.runtime_data
    data = coordinator.data

    entities: list[SensorEntity] = []

    for cat_key in data.categories:
        description = CATEGORY_DESCRIPTIONS.get(
            cat_key,
            ParaMeterCategorySensorDescription(
                key=cat_key,
                name=cat_key.title(),
                device_class=SensorDeviceClass.ENERGY,
                native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
                state_class=SensorStateClass.TOTAL,
                icon="mdi:gauge",
                value_fn=lambda cat: cat.consumption_kwh,
            ),
        )
        entities.append(ParaMeterCategorySensor(coordinator, description))

    for meter in data.meters.values():
        entities.append(ParaMeterMeterSensor(coordinator, meter))

    async_add_entities(entities)


class ParaMeterCategorySensor(CoordinatorEntity[ParaMeterDataUpdateCoordinator], SensorEntity):
    """Sensor representing monthly consumption for a cost category."""

    entity_description: ParaMeterCategorySensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: ParaMeterDataUpdateCoordinator,
        description: ParaMeterCategorySensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.data.tenant_unit_id}_category_{description.key}"

    @property
    def device_info(self) -> DeviceInfo:
        return _build_device_info(self.coordinator.data, "summary")

    @property
    def native_value(self) -> float | None:
        cat = self.coordinator.data.categories.get(self.entity_description.key)
        if cat is None:
            return None
        return self.entity_description.value_fn(cat)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        cat = data.categories.get(self.entity_description.key)
        if cat is None:
            return {"reading_date": data.reading_date}
        return {
            "reading_date": data.reading_date,
            "consumption_native": cat.consumption,
            "consumption_kwh": cat.consumption_kwh,
            "last_month_consumption": cat.last_month_consumption,
            "last_month_consumption_kwh": cat.last_month_consumption_kwh,
            "average_consumption": cat.average_consumption,
            "calculated_date": cat.calculated_date,
        }


class ParaMeterMeterSensor(CoordinatorEntity[ParaMeterDataUpdateCoordinator], SensorEntity):
    """Sensor representing an individual physical meter reading."""

    entity_description: ParaMeterMeterSensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: ParaMeterDataUpdateCoordinator,
        meter: MeterReading,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = _build_meter_description(meter)
        self._device_number = meter.device_number
        self._attr_unique_id = f"{coordinator.data.tenant_unit_id}_meter_{meter.device_number}"

        raw_room = (meter.room or meter.room_name).upper()
        room_de = ROOM_TRANSLATIONS.get(raw_room, raw_room.title() if raw_room else "")
        type_label, _ = METER_TYPE_LABELS.get(meter.cost_type, ("Zähler", "mdi:counter"))
        if room_de:
            self._attr_suggested_object_id = f"{room_de}_{type_label}_{meter.device_number}".lower()
        else:
            self._attr_suggested_object_id = f"{type_label}_{meter.device_number}".lower()

    @property
    def device_info(self) -> DeviceInfo:
        group_key = (
            self.entity_description.cost_type
            if self.entity_description.cost_type in DEVICE_GROUPS
            else "summary"
        )
        return _build_device_info(self.coordinator.data, group_key)

    @property
    def native_value(self) -> float | None:
        meter = self.coordinator.data.meters.get(self._device_number)
        if meter is None:
            return None
        return meter.current_value

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        meter = self.coordinator.data.meters.get(self._device_number)
        if meter is None:
            return {"device_number": self._device_number}
        return {
            "device_number": meter.device_number,
            "cost_type": meter.cost_type,
            "device_type": meter.device_type,
            "room": meter.room,
            "room_name": meter.room_name,
            "period_begin_value": meter.period_begin_value,
            "period_end_value": meter.period_end_value,
            "consumption": meter.consumption,
            "consumption_kwh": meter.consumption_kwh,
            "percent_share": meter.percent_share,
            "begin_date": meter.begin_date,
            "end_date": meter.end_date,
            "last_month_end_value": meter.last_month_end_value,
            "last_month_consumption": meter.last_month_consumption,
            "last_month_consumption_kwh": meter.last_month_consumption_kwh,
        }
