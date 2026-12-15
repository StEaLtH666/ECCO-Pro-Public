"""Binary sensors."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity

from .const import DOMAIN
from .entity import SimEntity


async def async_setup_entry(hass, entry, async_add_entities):
    hub = hass.data[DOMAIN]["hub"]
    async_add_entities([SimBinary(hub, r) for r in hub.rows if r["domain"] == "binary_sensor"])


class SimBinary(SimEntity, BinarySensorEntity):
    def __init__(self, hub, row):
        super().__init__(hub, row)
        if row.get("device_class"):
            self._attr_device_class = row["device_class"]

    @property
    def is_on(self):
        v = self._val()
        return None if v is None else v == "on"
