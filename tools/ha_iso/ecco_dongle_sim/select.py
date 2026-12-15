"""Selects."""
from __future__ import annotations

from homeassistant.components.select import SelectEntity

from .const import DOMAIN
from .entity import SimEntity


async def async_setup_entry(hass, entry, async_add_entities):
    hub = hass.data[DOMAIN]["hub"]
    async_add_entities([SimSelect(hub, r) for r in hub.rows if r["domain"] == "select"])


class SimSelect(SimEntity, SelectEntity):
    def __init__(self, hub, row):
        super().__init__(hub, row)
        self._attr_options = list(row.get("options") or [])

    @property
    def current_option(self):
        return self._val()

    async def async_select_option(self, option: str) -> None:
        self.hub.model.select_option(self.key, option)
