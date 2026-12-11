"""Sensors for Pstryk live consumption."""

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
from homeassistant.const import EntityCategory, UnitOfEnergy, UnitOfPower
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from . import PstrykConfigEntry
from .const import DOMAIN
from .coordinator import PstrykCoordinator, PstrykData

COST_KEYS = ("energy_import_cost", "total_cost", "energy_active_import_register_cost")


def _cost_today(d: PstrykData) -> float | None:
    for key in COST_KEYS:
        if d.cost_today.get(key) is not None:
            return float(d.cost_today[key])
    return None


@dataclass(frozen=True, kw_only=True)
class PstrykSensorDescription(SensorEntityDescription):
    value_fn: Callable[[PstrykData], Any]
    attrs_fn: Callable[[PstrykData], dict[str, Any]] | None = None


def _minute_attrs(d: PstrykData) -> dict[str, Any]:
    return {
        "minute_start": d.minute_start.isoformat() if d.minute_start else None,
        "minute_end": d.minute_end.isoformat() if d.minute_end else None,
        "live_minute": d.live_minute or None,
    }


SENSORS: tuple[PstrykSensorDescription, ...] = (
    PstrykSensorDescription(
        key="import_power",
        translation_key="import_power",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        value_fn=lambda d: d.import_power,
        attrs_fn=_minute_attrs,
    ),
    PstrykSensorDescription(
        key="export_power",
        translation_key="export_power",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        value_fn=lambda d: d.export_power,
        attrs_fn=_minute_attrs,
    ),
    PstrykSensorDescription(
        key="net_power",
        translation_key="net_power",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        value_fn=lambda d: d.net_power,
        attrs_fn=_minute_attrs,
    ),
    PstrykSensorDescription(
        key="import_today",
        translation_key="import_today",
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=3,
        value_fn=lambda d: d.import_today,
    ),
    PstrykSensorDescription(
        key="export_today",
        translation_key="export_today",
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=3,
        value_fn=lambda d: d.export_today,
    ),
    PstrykSensorDescription(
        key="cost_today",
        translation_key="cost_today",
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        native_unit_of_measurement="PLN",
        suggested_display_precision=2,
        value_fn=_cost_today,
        attrs_fn=lambda d: dict(d.cost_today),
    ),
    PstrykSensorDescription(
        key="last_reading",
        translation_key="last_reading",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.minute_end,
        attrs_fn=lambda d: {"latest": d.latest or None},
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PstrykConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(PstrykSensor(coordinator, desc) for desc in SENSORS)


class PstrykSensor(CoordinatorEntity[PstrykCoordinator], SensorEntity):
    _attr_has_entity_name = True
    entity_description: PstrykSensorDescription

    def __init__(
        self, coordinator: PstrykCoordinator, description: PstrykSensorDescription
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        entry_id = coordinator.config_entry.entry_id
        self._attr_unique_id = f"{entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name="Pstryk meter",
            manufacturer="Pstryk",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def last_reset(self):
        # "Today" totals reset at local midnight.
        if self.entity_description.state_class == SensorStateClass.TOTAL:
            return dt_util.start_of_local_day()
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.attrs_fn is None:
            return None
        return self.entity_description.attrs_fn(self.coordinator.data)
