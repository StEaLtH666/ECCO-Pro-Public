"""The button platform of the SmartDeye esphome stub: one permanently unavailable entity."""
from __future__ import annotations

from homeassistant.components.button import ButtonEntity



class Stub(ButtonEntity):
    _attr_should_poll = False
    _attr_available = False
    _attr_unique_id = "ecco_smartdeye_stub_button_write"
    _attr_name = "SmartDeye Write Now"


    async def async_press(self) -> None:
        return None


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    async_add_entities([Stub()])
