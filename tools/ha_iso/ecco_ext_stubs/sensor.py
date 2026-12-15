"""Stub sensors (tariff rates and the two solar forecasts)."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import DOMAIN, SENSORS, SIGNAL


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    hub = hass.data[DOMAIN]
    async_add_entities([StubSensor(hub, k) for k, v in SENSORS.items() if v[0] == "sensor"])


class StubSensor(SensorEntity):
    _attr_should_poll = False

    def __init__(self, hub, key):
        self.hub = hub
        self.key = key
        _p, eid, name, unit, dclass, sclass = SENSORS[key]
        self.entity_id = eid
        self._attr_unique_id = f"{DOMAIN}_{key}"
        self._attr_name = name
        self._attr_native_unit_of_measurement = unit
        self._attr_device_class = dclass
        self._attr_state_class = sclass

    async def async_added_to_hass(self):
        self.async_on_remove(async_dispatcher_connect(self.hass, SIGNAL, self._upd))

    @callback
    def _upd(self):
        self.async_write_ha_state()

    @property
    def available(self):
        return self.key not in self.hub.unavailable

    @property
    def native_value(self):
        return None if self.key in self.hub.unknown else self.hub.values.get(self.key)

    @property
    def extra_state_attributes(self):
        return self.hub.attrs.get(self.key) or None
