"""A 5-minute solar sample from the signals the site file already maps (work item D2; NOT WIRED, pure).

No new mapping and no new entity is read: the sample uses exactly the signals the integration already reads every cycle (solar power, house power,
grid power and battery level) through the same unit and sign rules (sources.numeric_value and the entity map's sign). Nothing is written here; the
coordinator (when an owner-approved wiring change exists) would pass the sample to RuntimeStateStore.record_solar_sample. SOLAR_RECORD_ENABLED is the
single switch that wiring must read; it is False and is changed only by an explicit, reviewed edit.

An unreadable signal is left out of the sample (never zero). The `held_back` flag (solar throttled by the inverter) has NO source yet: it is never
guessed from the power figures, so the strict test's H7 stays unproven until a real signal exists.
"""

from __future__ import annotations

from typing import Mapping

from . import sources

SOLAR_RECORD_ENABLED = False

# the record's column -> the signal that feeds it
FIELDS = (("pv_w", "pv.power"), ("house_w", "house.power"), ("grid_w", "grid.power"), ("soc_pct", "battery.soc"))


def sample_from_states(entity_map, states: Mapping[str, Mapping]) -> dict:
    """{pv_w, house_w, grid_w, soc_pct}: only the readable ones, in the record's units and signs (a power in watts with the site's sign applied; a
    battery level in percent). `states` is the coordinator's {entity id: state view} for the entities the map names. Never raises."""
    out: dict = {}
    try:
        signals = entity_map.signals if getattr(entity_map, "present", True) else {}
        for col, key in FIELDS:
            spec = signals.get(key)
            if spec is None:
                continue
            x, _note = sources.numeric_value(states.get(spec["entity"]), sources.SIGNAL_UNITS[key])
            if x is None:
                continue
            if key in sources.POWER_SIGNALS:
                x = x * spec.get("sign", 1)
            if col == "pv_w" and x < 0:
                continue                                       # a solar power below zero is a bad reading, not a figure
            out[col] = float(x)
    except Exception:  # noqa: BLE001 - a sample that cannot be built is no sample
        return {}
    return out
