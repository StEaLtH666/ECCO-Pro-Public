"""Sensors (ESPHome sensor and text_sensor platforms both become sensor entities in Home Assistant)."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity

from .const import DOMAIN
from .entity import SimEntity


async def async_setup_entry(hass, entry, async_add_entities):
    hub = hass.data[DOMAIN]["hub"]
    async_add_entities([SimSensor(hub, r) for r in hub.rows if r["domain"] == "sensor"])


class SimSensor(SimEntity, SensorEntity):
    def __init__(self, hub, row):
        super().__init__(hub, row)
        if row["fw_platform"] == "sensor":
            if row.get("unit"):
                self._attr_native_unit_of_measurement = row["unit"]
            if row.get("device_class"):
                self._attr_device_class = row["device_class"]
            if row.get("state_class"):
                self._attr_state_class = row["state_class"]
            if row.get("accuracy") is not None:
                self._attr_suggested_display_precision = int(row["accuracy"])

    @property
    def native_value(self):
        v = self._val()
        if v == "" and self.row["fw_platform"] == "text_sensor":
            return ""
        return v
