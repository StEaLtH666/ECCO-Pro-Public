"""The sun pool and the bought pool (work item D6; a RECORD for advice, never applied).

The owner's rule: never buy electricity at the cheap rate to sell it dearer. A battery holds mixed energy with no label, so only
bookkeeping is possible, and the bookkeeping must always err towards "bought". This module keeps two stocks, in kWh stored in the
battery:

  sun    energy that came from the roof and was never bought
  bought energy that came from the grid (night charge, a day slot, a free session, a power-cut charge) or whose origin is unknown

Rules (the review of 23 Dec, point M6, closed here):
  (a) A charge counts as sun only up to the sun left after the house at that moment (pv - house); the rest of the charge is bought.
  (b) Grid energy into the battery is worked out from the 5-minute record by a power balance: charge = pv + grid - house, where grid is
      positive when importing. That is the figure the origin rule (bought last night) reads.
  (c) The two stocks never add up to more than the measured battery level. After every interval they are reconciled with the measured
      level: an unexplained rise counts as bought; an unexplained fall is taken from the SUN pool first.
  (d) A charge in a grid-charge slot, a Free Power session or a power-cut mode counts as bought in full (forced_bought True). When the
      mode is unknown (None) the charge counts as bought too.
  (e) The house uses the sun pool first (so what is left is the more suspect energy) and the opening stock, any gap in the record and
      any invalid reading count as bought.

Pure: no clock, no file, no network. The caller supplies the samples (the solar_5min record of solar_record.py).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from typing import Iterable, Sequence

POOL_VERSION = "intel-solar-pool-0.1.0"
MAX_SAMPLE_GAP_S = 900.0        # PROPOSED: a gap longer than three 5-minute buckets is reconciled from the battery level alone
TOLERANCE_KWH = 0.05            # PROPOSED: the stocks are reconciled with the measured level when they differ by more than this
MAX_POWER_W = 100000.0


def _num(v: object) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _aware(t: object) -> bool:
    return isinstance(t, datetime) and t.tzinfo is not None and t.tzinfo.utcoffset(t) is not None


@dataclass(frozen=True)
class PoolParams:
    capacity_kwh: float
    eta_one_way: float
    max_gap_s: float = MAX_SAMPLE_GAP_S
    tolerance_kwh: float = TOLERANCE_KWH

    def valid(self) -> bool:
        return (_num(self.capacity_kwh) and self.capacity_kwh > 0 and _num(self.eta_one_way) and 0 < self.eta_one_way <= 1
                and _num(self.max_gap_s) and self.max_gap_s > 0 and _num(self.tolerance_kwh) and self.tolerance_kwh >= 0)


@dataclass(frozen=True)
class PoolSample:
    t: datetime
    pv_w: float | None
    house_w: float | None
    grid_w: float | None                   # positive = importing, negative = exporting
    soc_pct: float | None
    forced_bought: bool | None = None      # True when the charge source is the grid by design (slot, free session, power cut); None = unknown

    def valid(self) -> bool:
        return (_aware(self.t) and all(_num(x) and -MAX_POWER_W <= x <= MAX_POWER_W for x in (self.pv_w, self.house_w, self.grid_w))
                and self.pv_w >= 0 and self.house_w >= 0 and _num(self.soc_pct) and 0.0 <= self.soc_pct <= 100.0)


@dataclass(frozen=True)
class PoolState:
    t: datetime | None = None              # time of the last accepted sample (None before the first, and after an invalid one)
    soc_pct: float | None = None
    sun_kwh: float = 0.0                   # stored kWh of solar origin
    bought_kwh: float = 0.0                # stored kWh of bought or unknown origin
    opened: bool = False                   # the opening stock was taken from the first reading
    gaps: int = 0                          # intervals reconciled from the level alone (a gap, or after an invalid reading)
    invalid_samples: int = 0
    bought_in_ac_kwh: float = 0.0          # cumulative AC energy charged that counted as bought since the state began
    sun_in_ac_kwh: float = 0.0

    @property
    def total_kwh(self) -> float:
        return self.sun_kwh + self.bought_kwh


def _reconcile(sun: float, bought: float, measured: float, tol: float) -> tuple[float, float]:
    diff = measured - (sun + bought)
    if diff > tol:
        bought += diff                      # (c) an unexplained rise is bought
    elif diff < -tol:
        take = min(sun, -diff)              # an unexplained fall comes out of the sun pool first
        sun -= take
        bought = max(0.0, bought - (-diff - take))
    return max(0.0, sun), max(0.0, bought)


def step(state: PoolState, s: PoolSample, p: PoolParams) -> PoolState:
    """Fold one sample into the stocks. Never raises: an unusable sample only counts and breaks the chain (the next good one is a gap)."""
    if not p.valid():
        raise ValueError("pool parameters are not usable")
    if not isinstance(s, PoolSample) or not s.valid():
        return replace(state, t=None, invalid_samples=state.invalid_samples + 1)
    measured = s.soc_pct / 100.0 * p.capacity_kwh
    if state.t is None or state.soc_pct is None:
        if not state.opened:
            return replace(state, t=s.t, soc_pct=s.soc_pct, sun_kwh=0.0, bought_kwh=measured, opened=True)       # (e) the opening stock is bought
        # the chain was broken: reconcile from the level alone, counting the interval as a gap
        sun, bought = _reconcile(state.sun_kwh, state.bought_kwh, measured, p.tolerance_kwh)
        return replace(state, t=s.t, soc_pct=s.soc_pct, sun_kwh=sun, bought_kwh=bought, gaps=state.gaps + 1)
    dt = (s.t - state.t).total_seconds()
    if dt <= 0:
        return state                                                                                      # a repeat or an out-of-order sample adds nothing
    if dt > p.max_gap_s:
        sun, bought = _reconcile(state.sun_kwh, state.bought_kwh, measured, p.tolerance_kwh)
        return replace(state, t=s.t, soc_pct=s.soc_pct, sun_kwh=sun, bought_kwh=bought, gaps=state.gaps + 1)
    hours = dt / 3600.0
    net_ac = (s.pv_w + s.grid_w - s.house_w) / 1000.0 * hours               # (b) positive = charging the battery
    sun, bought = state.sun_kwh, state.bought_kwh
    sun_in = bought_in = 0.0
    if net_ac > 0:
        sun_ac = 0.0 if s.forced_bought is not False else min(net_ac, max(0.0, (s.pv_w - s.house_w) / 1000.0 * hours))     # (a), (d)
        bought_ac = net_ac - sun_ac
        sun += sun_ac * p.eta_one_way
        bought += bought_ac * p.eta_one_way
        sun_in, bought_in = sun_ac, bought_ac
    elif net_ac < 0:
        draw = -net_ac / p.eta_one_way                                      # stored kWh leaving the battery
        take = min(sun, draw)                                               # the house uses the sun pool first
        sun -= take
        bought = max(0.0, bought - (draw - take))
    sun, bought = _reconcile(sun, bought, measured, p.tolerance_kwh)
    return replace(state, t=s.t, soc_pct=s.soc_pct, sun_kwh=sun, bought_kwh=bought, bought_in_ac_kwh=state.bought_in_ac_kwh + bought_in,
                   sun_in_ac_kwh=state.sun_in_ac_kwh + sun_in)


def replay(samples: Iterable[PoolSample], p: PoolParams, state: PoolState | None = None) -> PoolState:
    """Fold a series of samples, in the order given, into a state (from `state`, or from nothing)."""
    st = state if state is not None else PoolState()
    for s in samples:
        st = step(st, s, p)
    return st


def sellable_sun_kwh(state: PoolState, p: PoolParams, reserve_pct: float) -> float | None:
    """AC kWh of solar-origin energy that may be sold: the sun pool as AC, never more than what lies above the reserve. None when the
    stocks are unknown (no opening reading), so no Dump can rest on it."""
    if not state.opened or state.soc_pct is None or not p.valid() or not _num(reserve_pct) or not 0.0 <= reserve_pct <= 100.0:
        return None
    above = max(0.0, state.total_kwh - reserve_pct / 100.0 * p.capacity_kwh)
    return round(max(0.0, min(state.sun_kwh, above)) * p.eta_one_way, 3)


def bought_between(samples: Sequence[PoolSample], p: PoolParams, start: datetime, end: datetime) -> float | None:
    """AC kWh that counted as bought charge in [start, end): the origin rule's 'bought last night'. None when the record does not
    cover the span (a gap, an invalid reading, or no sample near either end), because an unmeasured night counts as bought."""
    if not (_aware(start) and _aware(end)) or not end > start or not p.valid():
        return None
    inside = [s for s in samples if isinstance(s, PoolSample) and s.valid() and start <= s.t <= end]
    if len(inside) < 2:
        return None
    inside.sort(key=lambda s: s.t)
    if (inside[0].t - start).total_seconds() > p.max_gap_s or (end - inside[-1].t).total_seconds() > p.max_gap_s:
        return None
    st0 = step(PoolState(), inside[0], p)
    st = st0
    for s in inside[1:]:
        if (s.t - st.t).total_seconds() > p.max_gap_s:
            return None
        st = step(st, s, p)
        if st.gaps:
            return None
    return round(st.bought_in_ac_kwh, 3)
