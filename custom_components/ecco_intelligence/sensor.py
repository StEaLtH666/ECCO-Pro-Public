"""The SHADOW sensors (read-only displays). Every state and attribute comes from advisory_contract.to_entity_payloads via
the coordinator; the entity id, unique_id and units are the contract's. No services, no RestoreEntity, no state class
(nothing here is a long-term statistic).

Recorder: every class keeps the contract's UNRECORDED_ATTRIBUTES and the timestamp-only attributes
(const.TIMESTAMP_ONLY_ATTRIBUTES: generated_at, valid_until, next_run_at) out of Home Assistant's recorder. That changes
only what the recorder stores, never the published state or attributes (A17)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant, callback

from intelligence.advisory_contract import ITEM_UNITS, UNRECORDED_ATTRIBUTES, DataQuality, SystemStatus

from .const import TIMESTAMP_ONLY_ATTRIBUTES
from .entity_base import EccoIntelEntity, device_info

RUNTIME_UNRECORDED_ATTRIBUTES = frozenset(UNRECORDED_ATTRIBUTES | TIMESTAMP_ONLY_ATTRIBUTES)
PLAN_LISTENER_KEY = "energy_plan_record"           # the coordinator's listener key of the plan source sensor (coordinator.PLAN_LISTENER_KEY)

VALUE_KEYS = ("charge_target", "overnight_demand", "export_event", "dump_to_grid", "predicted_day_load", "pv_tomorrow",
              "predicted_morning_soc")


async def async_setup_entry(hass: HomeAssistant, entry: Any, async_add_entities: Any) -> None:
    coordinator = entry.runtime_data
    entities: list[SensorEntity] = [EccoIntelStatusSensor(coordinator)]
    entities += [EccoIntelValueSensor(coordinator, k) for k in VALUE_KEYS]
    entities += [EccoIntelAccuracySensor(coordinator), EccoIntelDataQualitySensor(coordinator)]
    if getattr(coordinator, "plan_entity_enabled", False):   # only with the plan switch on (default OFF): the one read-only source of the plan package
        entities.append(EccoEnergyPlanRecordSensor(coordinator))
    async_add_entities(entities)


class EccoIntelStatusSensor(EccoIntelEntity, SensorEntity):
    _unrecorded_attributes = RUNTIME_UNRECORDED_ATTRIBUTES
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = list(SystemStatus.ALL)

    def __init__(self, coordinator: Any) -> None:
        self._setup(coordinator, "status")

    @property
    def native_value(self) -> Any:
        return self._state()


class EccoIntelValueSensor(EccoIntelEntity, SensorEntity):
    """An advice item or forecast: a number only when the contract allows one (status OK and within its validity)."""
    _unrecorded_attributes = RUNTIME_UNRECORDED_ATTRIBUTES

    def __init__(self, coordinator: Any, key: str) -> None:
        self._setup(coordinator, key)
        self._attr_native_unit_of_measurement = ITEM_UNITS[key]

    @property
    def native_value(self) -> Any:
        return self._state()


class EccoIntelAccuracySensor(EccoIntelEntity, SensorEntity):
    _unrecorded_attributes = RUNTIME_UNRECORDED_ATTRIBUTES
    _attr_native_unit_of_measurement = "kWh"

    def __init__(self, coordinator: Any) -> None:
        self._setup(coordinator, "accuracy")

    @property
    def native_value(self) -> Any:
        return self._state()


class EccoIntelDataQualitySensor(EccoIntelEntity, SensorEntity):
    _unrecorded_attributes = RUNTIME_UNRECORDED_ATTRIBUTES
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = list(DataQuality.ALL)

    def __init__(self, coordinator: Any) -> None:
        self._setup(coordinator, "data_quality")

    @property
    def native_value(self) -> Any:
        return self._state()


class EccoEnergyPlanRecordSensor(SensorEntity):
    """The plan source (runtime/plan_link.SOURCE_ENTITY): a plain read-only sensor, NOT a contract entity (no contract key, no envelope). Its state is the
    plan's status (NO_PLAN, REFILL_FULL, PROPOSED, INVALID) and its attribute `plan` the record of intelligence/night_plan.py, which the read-only package
    home-assistant/packages/ecco_night_plan.yaml fans out and re-checks. It exists only while the plan switch is on, and applies nothing."""
    _attr_should_poll = False
    _attr_has_entity_name = False
    _unrecorded_attributes = frozenset({"plan"})          # the record is live display data: the recorder keeps the state only

    def __init__(self, coordinator: Any) -> None:
        self.coordinator = coordinator
        self.entity_id = "sensor.ecco_energy_plan_record"
        self._attr_unique_id = "ecco_energy_plan_record"
        self._attr_name = "ECCO Energy Plan Record"
        self._attr_device_info = device_info()

    @property
    def native_value(self) -> Any:
        return self.coordinator.plan_payload_now[0]

    @property
    def extra_state_attributes(self) -> dict:
        return dict(self.coordinator.plan_payload_now[1])

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self.coordinator.async_add_listener(self._handle_update, PLAN_LISTENER_KEY))

    @callback
    def _handle_update(self) -> None:
        self.async_write_ha_state()
