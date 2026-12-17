"""Numbers: writes go to the model (the Home Assistant number entity enforces min/max/step like the ESPHome one does)."""
from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode

from .const import DOMAIN
from .entity import SimEntity


async def async_setup_entry(hass, entry, async_add_entities):
    hub = hass.data[DOMAIN]["hub"]
    async_add_entities([SimNumber(hub, r) for r in hub.rows if r["domain"] == "number"])


class SimNumber(SimEntity, NumberEntity):
    def __init__(self, hub, row):
        super().__init__(hub, row)
        self._attr_native_min_value = row["min"] if row.get("min") is not None else -1e9
        self._attr_native_max_value = row["max"] if row.get("max") is not None else 1e9
        self._attr_native_step = row["step"] if row.get("step") else 1.0
        self._attr_mode = {"slider": NumberMode.SLIDER, "box": NumberMode.BOX}.get(row.get("mode"), NumberMode.AUTO)
        if row.get("unit"):
            self._attr_native_unit_of_measurement = row["unit"]
        if row.get("device_class"):
            self._attr_device_class = row["device_class"]

    @property
    def native_value(self):
        return self._val()

    async def async_set_native_value(self, value: float) -> None:
        self.hub.model.set_number(self.key, value)
