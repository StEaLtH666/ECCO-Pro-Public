"""Stub event entities: the Octopus next-day rates (the `rates` attribute is what the packages read)."""
from __future__ import annotations

from homeassistant.components.event import EventEntity
from homeassistant.core import callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import DOMAIN, EVENTS, SIGNAL


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    hub = hass.data[DOMAIN]
    async_add_entities([StubRates(hub, k, eid) for k, eid in EVENTS.items()])


class StubRates(EventEntity):
    _attr_should_poll = False
    _attr_event_types = ["all_rates_updated"]

    def __init__(self, hub, key, eid):
        self.hub = hub
        self.key = key
        self.entity_id = eid
        self._attr_unique_id = f"{DOMAIN}_{key}"
        self._attr_name = eid.split(".", 1)[1].replace("_", " ")
        self._sent = None

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(async_dispatcher_connect(self.hass, SIGNAL, self._upd))
        self._fire()

    def _fire(self):
        rates = self.hub.event_rates.get(self.key, [])
        sig = (len(rates), rates[0]["start"] if rates else None, rates[0]["value_inc_vat"] if rates else None)
        if sig != self._sent:
            self._sent = sig
            prices = [r["value_inc_vat"] for r in rates]
            # the integration's event also carries the day's range and the tariff code (the ECCO tariff layer compares the code of two days)
            self._trigger_event("all_rates_updated", {"rates": rates, "min_rate": min(prices) if prices else None, "max_rate": max(prices) if prices else None,
                                                      "tariff_code": "E-1R-STUB-A"})

    @callback
    def _upd(self):
        self._fire()
        self.async_write_ha_state()

    @property
    def available(self):
        return self.key not in self.hub.unavailable
