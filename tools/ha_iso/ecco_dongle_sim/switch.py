"""Switches (write-enable arms, recovery arm)."""
from __future__ import annotations

from homeassistant.components.switch import SwitchEntity

from .const import DOMAIN
from .entity import SimEntity


async def async_setup_entry(hass, entry, async_add_entities):
    hub = hass.data[DOMAIN]["hub"]
    async_add_entities([SimSwitch(hub, r) for r in hub.rows if r["domain"] == "switch"])


class SimSwitch(SimEntity, SwitchEntity):
    @property
    def is_on(self):
        v = self._val()
        return None if v is None else v == "on"

    async def async_turn_on(self, **kwargs) -> None:
        self.hub.model.set_switch(self.key, True)

    async def async_turn_off(self, **kwargs) -> None:
        self.hub.model.set_switch(self.key, False)
