"""The sensor platform of the SmartDeye esphome stub: one permanently unavailable entity."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity



class Stub(SensorEntity):
    _attr_should_poll = False
    _attr_available = False
    _attr_unique_id = "ecco_smartdeye_stub_sensor_load_power"
    _attr_name = "SmartDeye Load Power"




async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    async_add_entities([Stub()])
