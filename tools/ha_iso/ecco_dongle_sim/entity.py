"""Shared base of every simulated entity: a real Home Assistant entity of the real platform, backed by the Dongle model."""
from __future__ import annotations

import time

from homeassistant.const import EntityCategory
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import Entity

from .const import DOMAIN, SIGNAL, SLUG


class SimEntity(Entity):
    _attr_should_poll = False
    _attr_has_entity_name = True

    def __init__(self, hub, row: dict):
        self.hub = hub
        self.row = row
        self.key = row["key"]
        self._attr_unique_id = f"{DOMAIN}_{self.key}"
        self._attr_name = row["name"]
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, SLUG)}, name=hub.device_name, manufacturer="ECCO (simulated)",
                                            model="ECCO Clock Dongle (simulated)", sw_version="sim-0.1")
        ec = row.get("entity_category")
        if ec in ("diagnostic", "config"):
            self._attr_entity_category = EntityCategory(ec)
        if row.get("icon"):
            self._attr_icon = row["icon"]
        if row.get("disabled"):
            self._attr_entity_registry_enabled_default = False
        self._stale_done = False

    @property
    def available(self) -> bool:
        return self.hub.model.is_available(self.key)

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(async_dispatcher_connect(self.hass, SIGNAL, self._dirty))

    @callback
    def _dirty(self, keys) -> None:
        if self.key not in keys or self.hass is None or self.entity_id is None:
            return
        age = self.hub.model.stale.get(self.key)
        if age is not None:
            # STALE: the state is held and written once with an old timestamp; no later write until the condition is cleared
            if not self._stale_done:
                cur = self.hass.states.get(self.entity_id)
                if cur is not None:
                    # remove then set with an old timestamp: last_changed AND last_updated both become old (a plain re-set of an identical
                    # state is a no-op). Listeners see one state-removed event; the matrix reads the settled result.
                    attrs = dict(cur.attributes)
                    self.hass.states.async_remove(self.entity_id)
                    self.hass.states.async_set(self.entity_id, cur.state, attrs, timestamp=time.time() - age)
                self._stale_done = True
            return
        self._stale_done = False
        self.async_write_ha_state()

    def _val(self):
        if self.key in self.hub.model.unknown:
            return None
        return self.hub.model.get(self.key)
