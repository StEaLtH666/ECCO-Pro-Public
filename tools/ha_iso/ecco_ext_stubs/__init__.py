"""ecco_ext_stubs: SIMULATED external inputs for the isolated Home Assistant instances (lane H1, 14 Dec 2026).

The packages read a tariff (Octopus Energy rates and next-day rate events), two solar forecasts (Forecast.Solar and Solcast) and a weather entity that
belong to integrations the isolated instance does not run (they would reach the internet). This stub provides entities with the SAME ids, units and
attributes the packages read, filled from a named profile, and control services:

  ecco_ext_stubs.set_profile {name}                       winter_night | winter_day | no_forecast | tariff_unavailable | all_unavailable
  ecco_ext_stubs.set {key, state, attributes, condition}  one entity (condition: unavailable | unknown | ok)
  ecco_ext_stubs.describe                                 keys, ids and profile names

EVERY value is SYNTHETIC. The tariff shape (cheap 00:30-05:30, peak 16:00-19:00) is a plausible example, not a site rate.
"""
from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse, callback
from homeassistant.helpers import discovery
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util

from .const import DOMAIN, EVENTS, SENSORS, SIGNAL

_LOGGER = logging.getLogger(__name__)

CHEAP, STANDARD, PEAK, EXPORT = 0.075, 0.28, 0.35, 0.15


def _rate_at(local_hour_frac: float) -> float:
    if 0.5 <= local_hour_frac < 5.5:
        return CHEAP
    if 16.0 <= local_hour_frac < 19.0:
        return PEAK
    return STANDARD


def rates_for_day(day_start) -> list:
    """48 half-hour slots from `day_start` (local midnight): the Octopus event's `rates` attribute (start, end, value_inc_vat)."""
    out = []
    for i in range(48):
        s = day_start + timedelta(minutes=30 * i)
        e = s + timedelta(minutes=30)
        out.append({"start": s.isoformat(), "end": e.isoformat(), "value_inc_vat": _rate_at(i / 2.0), "is_capped": False})
    return out


class Hub:
    def __init__(self, hass: HomeAssistant):
        self.hass = hass
        self.values: dict = {}
        self.attrs: dict = {}
        self.unavailable: set = set()
        self.unknown: set = set()
        self.profile = "winter_night"
        self.event_rates: dict = {"imp_rates": [], "exp_rates": [], "imp_day": []}
        self.weather: dict = {"condition": "cloudy", "temperature": 6.0}
        self.rebuild()

    def clock_values(self) -> dict:
        now = dt_util.now()
        h = now.hour + now.minute / 60.0
        cur = _rate_at(h)
        # the end of the current rate band is the next change of the schedule
        def next_change(t):
            for off in range(1, 49):
                nt = (t.replace(minute=0 if t.minute < 30 else 30, second=0, microsecond=0) + timedelta(minutes=30 * off))
                if _rate_at(nt.hour + nt.minute / 60.0) != _rate_at(h):
                    return nt
            return t + timedelta(hours=24)
        ch = next_change(now)
        nxt = _rate_at(ch.hour + ch.minute / 60.0)
        return {"cur": cur, "next": nxt, "start": ch.isoformat(), "end": (ch + timedelta(minutes=30)).isoformat()}

    def rebuild(self) -> None:
        p = self.profile
        c = self.clock_values()
        day = dt_util.start_of_local_day()
        tariff = p not in ("tariff_unavailable", "all_unavailable")
        fc = p not in ("no_forecast", "all_unavailable")
        winter_day = p == "winter_day"
        self.values.update(imp_cur=c["cur"], imp_next=c["next"], exp_cur=EXPORT, exp_next=EXPORT)
        self.attrs["imp_cur"] = {"current_day_min_rate": CHEAP, "current_day_max_rate": PEAK, "is_off_peak": c["cur"] == CHEAP}
        self.attrs["imp_next"] = {"start": c["start"], "end": c["end"]}
        self.attrs["exp_cur"] = {"current_day_min_rate": EXPORT, "current_day_max_rate": EXPORT}
        self.attrs["exp_next"] = {"start": c["start"], "end": c["end"]}
        self.values.update(fs_today=2.8, fs_remaining=1.8 if winter_day else 0.0, fs_tomorrow=3.4, fs_now=650 if winter_day else 0, fs_hour=0.3 if winter_day else 0.0,
                           fs_next_hour=0.3 if winter_day else 0.0, sc_today=2.6, sc_remaining=1.6 if winter_day else 0.0, sc_tomorrow=3.1,
                           sc_polled=dt_util.utcnow().replace(microsecond=0))
        self.event_rates["imp_rates"] = rates_for_day(day + timedelta(days=1))
        self.event_rates["exp_rates"] = [{**r, "value_inc_vat": EXPORT} for r in self.event_rates["imp_rates"]]
        self.event_rates["imp_day"] = rates_for_day(day)
        self.unavailable = set()
        if not tariff:
            self.unavailable |= {"imp_cur", "imp_next", "exp_cur", "exp_next", "imp_rates", "exp_rates", "imp_day"}
        if not fc:
            self.unavailable |= {k for k in SENSORS if k.startswith(("fs_", "sc_"))}
        self.unknown = set()


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    conf = dict(config.get(DOMAIN) or {})
    hub = Hub(hass)
    hub.profile = conf.get("profile", "winter_night")
    hub.rebuild()
    hass.data[DOMAIN] = hub

    @callback
    def _refresh(_now=None) -> None:
        keep_unavail, keep_unknown = set(hub.unavailable), set(hub.unknown)
        c = hub.clock_values()
        if "imp_cur" not in hub.attrs or hub.profile not in ("tariff_unavailable", "all_unavailable"):
            hub.values["imp_cur"], hub.values["imp_next"] = c["cur"], c["next"]
            hub.attrs["imp_cur"]["is_off_peak"] = c["cur"] == CHEAP
            hub.attrs["imp_next"] = {"start": c["start"], "end": c["end"]}
            hub.attrs["exp_next"] = {"start": c["start"], "end": c["end"]}
        hub.unavailable, hub.unknown = keep_unavail, keep_unknown
        async_dispatcher_send(hass, SIGNAL)

    async def s_set_profile(call: ServiceCall):
        name = call.data.get("name", "winter_night")
        if name not in ("winter_night", "winter_day", "no_forecast", "tariff_unavailable", "all_unavailable"):
            raise ValueError(f"unknown profile {name}")
        hub.profile = name
        hub.rebuild()
        async_dispatcher_send(hass, SIGNAL)
        return {"profile": name}

    async def s_set(call: ServiceCall):
        key = call.data["key"]
        if key not in set(SENSORS) | set(EVENTS):
            raise ValueError(f"unknown key {key}")
        cond = call.data.get("condition", "ok")
        hub.unavailable.discard(key)
        hub.unknown.discard(key)
        if cond == "unavailable":
            hub.unavailable.add(key)
        elif cond == "unknown":
            hub.unknown.add(key)
        if "state" in call.data:
            hub.values[key] = call.data["state"]
        if "attributes" in call.data:
            hub.attrs[key] = dict(call.data["attributes"])
        if "rates" in call.data and key in EVENTS:
            hub.event_rates[key] = list(call.data["rates"])
        async_dispatcher_send(hass, SIGNAL)
        return {"ok": True}

    async def s_describe(call: ServiceCall):
        return {"profile": hub.profile, "sensors": {k: v[1] for k, v in SENSORS.items()}, "events": dict(EVENTS),
                "weather": "weather.forecast_home", "profiles": ["winter_night", "winter_day", "no_forecast", "tariff_unavailable", "all_unavailable"]}

    for nm, fn in (("set_profile", s_set_profile), ("set", s_set), ("describe", s_describe)):
        hass.services.async_register(DOMAIN, nm, fn, supports_response=SupportsResponse.OPTIONAL)

    for platform in ("sensor", "event", "weather"):
        hass.async_create_task(discovery.async_load_platform(hass, platform, DOMAIN, {}, config))
    async_track_time_interval(hass, _refresh, timedelta(minutes=1))
    return True
