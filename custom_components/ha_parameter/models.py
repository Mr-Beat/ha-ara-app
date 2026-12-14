"""Typed domain models for the ParaMeter integration."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class UnitInfo:
    """Represents an authenticated tenant unit."""

    tenant_unit_id: str
    area: int
    unit_label: str


@dataclass(frozen=True, slots=True)
class CategoryConsumption:
    """Monthly consumption summary for a cost category."""

    cost_type: str
    consumption: float
    consumption_kwh: float
    last_month_consumption: float
    last_month_consumption_kwh: float
    average_consumption: float | None = None
    calculated_date: str | None = None


@dataclass(frozen=True, slots=True)
class MeterReading:
    """Reading and metadata for an individual physical meter."""

    device_number: str
    cost_type: str
    device_type: str
    room: str
    room_name: str
    period_begin_value: float | None = None
    period_end_value: float | None = None
    begin_date: str | None = None
    end_date: str | None = None
    consumption: float = 0.0
    consumption_kwh: float = 0.0
    percent_share: float = 0.0
    last_month_end_value: float | None = None
    last_month_consumption: float | None = None
    last_month_consumption_kwh: float | None = None

    @property
    def current_value(self) -> float | None:
        """Return period_end_value, falling back to period_begin_value if replaced."""
        if self.period_end_value is not None:
            return self.period_end_value
        return self.period_begin_value


@dataclass(frozen=True, slots=True)
class ParaMeterData:
    """Top-level coordinator payload returned by the API client."""

    updated_at: str
    reading_date: str
    tenant_unit_id: str
    real_estate_id: str
    area: int
    unit_label: str
    address: dict[str, Any] = field(default_factory=dict)
    categories: dict[str, CategoryConsumption] = field(default_factory=dict)
    meters: dict[str, MeterReading] = field(default_factory=dict)
