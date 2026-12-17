"""The binary_sensor platform of the SmartDeye esphome stub: one permanently unavailable entity."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.components.binary_sensor import BinarySensorDeviceClass


class Stub(BinarySensorEntity):
    _attr_should_poll = False
    _attr_available = False
    _attr_unique_id = "ecco_smartdeye_stub_binary_status"
    _attr_name = "SmartDeye Status"
    _attr_device_class = "connectivity"



async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    async_add_entities([Stub()])
