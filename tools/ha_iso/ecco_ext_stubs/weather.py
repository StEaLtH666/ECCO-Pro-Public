"""Stub weather entity weather.forecast_home (a fixed synthetic condition; no forecast service data beyond a flat hourly list)."""
from __future__ import annotations

from datetime import timedelta

from homeassistant.components.weather import Forecast, WeatherEntity, WeatherEntityFeature
from homeassistant.const import UnitOfTemperature
from homeassistant.util import dt as dt_util

from .const import DOMAIN, WEATHER_ID


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    async_add_entities([StubWeather(hass.data[DOMAIN])])


class StubWeather(WeatherEntity):
    _attr_should_poll = False
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_supported_features = WeatherEntityFeature.FORECAST_HOURLY | WeatherEntityFeature.FORECAST_DAILY

    def __init__(self, hub):
        self.hub = hub
        self.entity_id = WEATHER_ID
        self._attr_unique_id = f"{DOMAIN}_weather"
        self._attr_name = "Forecast Home (simulated)"

    @property
    def condition(self):
        return self.hub.weather["condition"]

    @property
    def native_temperature(self):
        return self.hub.weather["temperature"]

    async def async_forecast_hourly(self) -> list[Forecast] | None:
        t0 = dt_util.now().replace(minute=0, second=0, microsecond=0)
        return [{"datetime": (t0 + timedelta(hours=i)).isoformat(), "condition": self.hub.weather["condition"], "native_temperature": self.hub.weather["temperature"]} for i in range(24)]

    async def async_forecast_daily(self) -> list[Forecast] | None:
        t0 = dt_util.start_of_local_day()
        return [{"datetime": (t0 + timedelta(days=i)).isoformat(), "condition": self.hub.weather["condition"], "native_temperature": self.hub.weather["temperature"] + 2, "native_templow": self.hub.weather["temperature"] - 2} for i in range(5)]
