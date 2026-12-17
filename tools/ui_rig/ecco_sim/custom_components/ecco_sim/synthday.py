"""The deterministic synthetic winter day of the isolated Home Assistant rig. SYNTHETIC DATA, NOT A LIVE SYSTEM.

A port of browser/synthday.cjs of the render rig (itself a port of simDay() of the 14 Dec offline demo): the same mulberry32 generator, the same day seeds and
the same per-day overrides, so the history this integration seeds equals the figures of the static renders. Pure Python, no Home Assistant, no clock: the
instant is always an argument. The golden anchor values in data/scenarios.json (written by the Node side) are checked against this port by the tests.
"""
from __future__ import annotations

import math

DAY = 86400000
STEP = 300000
HOUR = 3600000
CAP_KWH = 15.0
D12 = 1797033600000            # 12 Dec 2026 00:00 UTC (London time equals UTC in December)
D13 = D12 + DAY
M32 = 0xFFFFFFFF

DEFAULT_DAYS = {
    D13: dict(soc0=22, cloud=0.5, pts=[dict(h=2.17, hw=0.7, ramp=0.8, pv=0, house=1400)]),      # Sun 13 Dec 02:10, Gentle running
    D12: dict(soc0=22, cloud=0.88, pts=[dict(h=12.0, hw=0.3, ramp=0.7, pv=850, house=1400)]),   # Sat 12 Dec 12:00
}


def midnight_utc(ms: int) -> int:
    return (ms // DAY) * DAY


def rng(seed: int):
    a = [seed & M32]

    def r() -> float:
        a[0] = (a[0] + 0x6D2B79F5) & M32
        t = a[0]
        t = ((t ^ (t >> 15)) * (t | 1)) & M32
        t = (t ^ ((t + (((t ^ (t >> 7)) * (t | 61)) & M32)) & M32)) & M32
        return ((t ^ (t >> 14)) & M32) / 4294967296.0

    return r


def sim_day(start_ms: int, days: dict | None = None) -> list[dict]:
    """288 five-minute rows: t, h, pv, house, bat, grid (W; battery positive = charging, grid positive = import) and soc (%)."""
    table = DEFAULT_DAYS if days is None else days
    p = table.get(start_ms, {})
    r = rng(int(start_ms // DAY) * 7919 + 13)
    cloud = p['cloud'] if 'cloud' in p else 0.35 + 0.6 * r()
    peak, length = 1.0, 7.4
    soc = p['soc0'] if 'soc0' in p else 22 + 8 * r()
    target = p.get('target', 80)
    rows = []
    for i in range(288):
        h = i / 12.0
        t = start_ms + i * STEP
        x = (h - 12.1) / (length / 2)
        pv = peak * cloud * math.pow(math.cos(math.pi / 2 * x), 1.4) * (0.9 + 0.2 * r()) if abs(x) < 1 else 0.0
        house = 0.4 + 0.1 * r()
        house += 0.6 if (6.5 < h < 9) else 0
        house += 0.4 if (11 < h < 13.5) else 0
        house += (1.0 + 0.5 * r()) if (17 < h < 22.5) else 0
        if r() < 0.05:
            house += 1.6 + 1.2 * r()
        house *= p.get('houseK', 1)
        for a in p.get('pts', []):
            d = abs(h - a['h'])
            w = 1 if d <= a['hw'] else max(0.0, 1 - (d - a['hw']) / a['ramp'])
            if w > 0:
                if 'pv' in a:
                    pv = pv * (1 - w) + (a['pv'] / 1000.0) * w
                if 'house' in a:
                    house = house * (1 - w) + (a['house'] / 1000.0) * w
        bat = 0.0
        night = 0.5 <= h < 4.5
        if night and soc < target:
            bat = p.get('gentleKw', 3.0)
        elif pv > house:
            bat = min(pv - house, 5) if soc < 100 else 0
        elif h >= 6 and soc > 10:
            bat = -min(house - pv, 5)
        soc = max(0.0, min(100.0, soc + (bat * (STEP / 3600000.0)) / CAP_KWH * 100))
        rows.append(dict(t=t, h=h, pv=pv * 1000, house=house * 1000, bat=bat * 1000, grid=(house + bat - pv) * 1000, soc=soc))
    return rows


_FLOW = dict(
    solar=lambda r: r['pv'], house=lambda r: r['house'], imp=lambda r: max(r['grid'], 0), exp=lambda r: max(-r['grid'], 0),
    charge=lambda r: max(r['bat'], 0), discharge=lambda r: max(-r['bat'], 0),
)
FLOW_ALIASES = {'import': 'imp', 'export': 'exp'}


def kwh_of(rows: list[dict], key: str, up_to_ms: int) -> float:
    f = _FLOW[FLOW_ALIASES.get(key, key)]
    s = 0.0
    for r in rows:
        if r['t'] > up_to_ms:
            break
        s += f(r) * (STEP / 3600000.0) / 1000
    return s


def row_at(rows: list[dict], ms: int) -> dict:
    last = rows[0]
    for r in rows:
        if r['t'] <= ms:
            last = r
        else:
            break
    return last


class World:
    """A cache of simulated days keyed by midnight, so history and statistics of one run agree."""

    def __init__(self, days: dict | None = None):
        self.days = DEFAULT_DAYS if days is None else days
        self._cache: dict[int, list[dict]] = {}

    def day(self, ms: int) -> list[dict]:
        k = midnight_utc(ms)
        if k not in self._cache:
            self._cache[k] = sim_day(k, self.days)
        return self._cache[k]
