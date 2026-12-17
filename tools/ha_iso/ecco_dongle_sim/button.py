"""Buttons: a press goes to the model; every press is recorded in the command log."""
from __future__ import annotations

from homeassistant.components.button import ButtonEntity

from .const import DOMAIN
from .entity import SimEntity


async def async_setup_entry(hass, entry, async_add_entities):
    hub = hass.data[DOMAIN]["hub"]
    async_add_entities([SimButton(hub, r) for r in hub.rows if r["domain"] == "button"])


class SimButton(SimEntity, ButtonEntity):
    async def async_press(self) -> None:
        self.hub.model.press(self.key)
