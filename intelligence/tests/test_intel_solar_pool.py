#!/usr/bin/env python3
"""D6: the sun pool and the bought pool (intelligence/solar_pool.py). Synthetic days only (the fictional year 2030).

  [1] the opening stock and gaps count as bought; invalid readings break the chain
  [2] charging: sun only up to the sun left after the house, the rest bought; forced and unknown modes are bought in full
  [3] discharging: the house uses the sun first; the stocks never exceed the measured level
  [4] the origin rule's figure (bought between two times) and the sellable sun
  [5] properties over many random-looking days; nothing raises
"""

from __future__ import annotations

import math
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from intelligence import solar_pool as P  # noqa: E402

FAILURES: list[str] = []
UTC = timezone.utc
T0 = datetime(2030, 6, 12, 0, 0, tzinfo=UTC)
ETA = math.sqrt(0.85)
PP = P.PoolParams(30.0, ETA)


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def section(title: str) -> None:
    print(f"\n== {title}")


def smp(minutes, pv=0.0, house=500.0, grid=0.0, soc=50.0, forced=False):
    return P.PoolSample(T0 + timedelta(minutes=minutes), pv, house, grid, soc, forced)


def series(n, step_min=5, **kw):
    """n samples; the battery level follows the power balance so the measured level is consistent with the flows."""
    out = []
    soc = kw.pop("soc0", 50.0)
    net_kwh = (kw.get("pv", 0.0) + kw.get("grid", 0.0) - kw.get("house", 500.0)) / 1000.0 * step_min / 60.0
    for i in range(n):
        if i:                    # the flows of a sample are the mean powers of the interval BEFORE it, so the level at it already includes them
            soc = max(0.0, min(100.0, soc + (net_kwh * ETA if net_kwh > 0 else net_kwh / ETA) / 30.0 * 100.0))
        out.append(smp(i * step_min, soc=soc, **kw))
    return out


section("[1] the opening stock and gaps")
st = P.replay([smp(0, soc=50.0)], PP)
check("the opening stock is all bought", st.opened and st.sun_kwh == 0.0 and abs(st.bought_kwh - 15.0) < 1e-9)
check("nothing is sellable before any reading", P.sellable_sun_kwh(P.PoolState(), PP, 20.0) is None)
check("the opening stock has no sun to sell", P.sellable_sun_kwh(st, PP, 20.0) == 0.0)
st = P.replay([smp(0, soc=50.0), smp(5, soc=50.0), smp(60, soc=60.0)], PP)
check("a gap of an hour is reconciled from the level alone: the rise counts as bought", st.gaps == 1 and st.sun_kwh == 0.0
      and abs(st.bought_kwh - 18.0) < 1e-9, str(st))
bad = P.PoolSample(T0 + timedelta(minutes=10), float("nan"), 500.0, 0.0, 50.0)
st = P.replay([smp(0, soc=50.0), bad, smp(15, soc=50.0)], PP)
check("an invalid reading breaks the chain and the next good one is a gap", st.invalid_samples == 1 and st.gaps == 1)
check("a naive time, a negative power or a level over 100 is invalid", all(not x.valid() for x in (
    P.PoolSample(datetime(2030, 6, 12), 0.0, 0.0, 0.0, 50.0), P.PoolSample(T0, -1.0, 0.0, 0.0, 50.0), P.PoolSample(T0, 0.0, 0.0, 0.0, 101.0),
    P.PoolSample(T0, 0.0, 0.0, 0.0, None), P.PoolSample(T0, 0.0, 0.0, 1e9, 50.0))))
st = P.replay([smp(0, soc=50.0), smp(0, soc=60.0), smp(-5, soc=70.0)], PP)
check("a repeated or out-of-order sample adds nothing", st.total_kwh == 15.0 and st.gaps == 0)
check("bad parameters are refused", all(not x.valid() for x in (P.PoolParams(0, ETA), P.PoolParams(30, 1.2), P.PoolParams(30, ETA, max_gap_s=0))))

section("[2] charging")
sun_day = series(24, pv=6000.0, house=1000.0, grid=0.0, soc0=40.0)
st = P.replay(sun_day, PP)
check("pure sun charging fills the sun pool, with the efficiency", st.sun_kwh > 0 and st.bought_in_ac_kwh == 0.0
      and abs(st.sun_in_ac_kwh * ETA - st.sun_kwh) < 0.06, str(st))
night = series(24, pv=0.0, house=500.0, grid=8000.0, soc0=20.0)
st = P.replay(night, PP)
check("a night grid charge is all bought", st.sun_kwh == 0.0 and st.bought_in_ac_kwh > 5.0 and st.sun_in_ac_kwh == 0.0)
mixed = series(12, pv=2000.0, house=1000.0, grid=3000.0, soc0=30.0)
st = P.replay(mixed, PP)
charge = (2000.0 + 3000.0 - 1000.0) / 1000.0 * (11 * 5) / 60.0
check("sun and grid together: the sun counts only up to pv - house, the rest is bought",
      abs(st.sun_in_ac_kwh - 1.0 * (11 * 5) / 60.0) < 1e-6 and abs(st.bought_in_ac_kwh - 3.0 * (11 * 5) / 60.0) < 1e-6,
      f"{st.sun_in_ac_kwh} {st.bought_in_ac_kwh} {charge}")
forced = series(12, pv=4000.0, house=500.0, grid=0.0, soc0=30.0)
st_f = P.replay([P.PoolSample(s.t, s.pv_w, s.house_w, s.grid_w, s.soc_pct, True) for s in forced], PP)
st_u = P.replay([P.PoolSample(s.t, s.pv_w, s.house_w, s.grid_w, s.soc_pct, None) for s in forced], PP)
check("a forced mode (slot, free session, power cut) counts the whole charge as bought", st_f.sun_kwh == 0.0 and st_f.bought_in_ac_kwh > 2.0)
check("an unknown mode counts as bought too", st_u.sun_kwh == 0.0 and st_u.bought_in_ac_kwh == st_f.bought_in_ac_kwh)
check("the same flows in a known non-forced mode are sun", P.replay(forced, PP).sun_kwh > 0)

section("[3] discharging")
day = series(24, pv=6000.0, house=1000.0, soc0=40.0)
after_sun = P.replay(day, PP)
# the series' first sample carries the starting level with no flow, so it is dropped: every kept sample's level already includes its own interval
evening = series(13, pv=0.0, house=3000.0, soc0=day[-1].soc_pct)[1:]
evening = [P.PoolSample(s.t + timedelta(hours=1, minutes=55), s.pv_w, s.house_w, s.grid_w, s.soc_pct) for s in evening]
st = P.replay(day + evening, PP)
check("the house uses the sun pool first", st.sun_kwh < after_sun.sun_kwh - 1.0 and abs(st.bought_kwh - after_sun.bought_kwh) < 0.05, f"{after_sun.sun_kwh}->{st.sun_kwh}")
big = series(60, pv=0.0, house=6000.0, soc0=70.0)
st = P.replay([P.PoolSample(s.t, s.pv_w, s.house_w, s.grid_w, s.soc_pct) for s in big], PP)
check("the stocks never go negative and follow the measured level", st.sun_kwh >= 0 and st.bought_kwh >= 0
      and abs(st.total_kwh - big[-1].soc_pct / 100.0 * 30.0) < 0.2)
# the level falls with no matching flow: the gap comes out of the sun pool first
pre = P.replay(day, PP)
unexplained = P.PoolSample(day[-1].t + timedelta(minutes=5), 0.0, 500.0, 0.0, day[-1].soc_pct - 10.0)
st = P.step(pre, unexplained, PP)
check("an unexplained fall is taken from the sun pool first", st.sun_kwh < pre.sun_kwh - 1.0 and abs(st.total_kwh - unexplained.soc_pct / 100 * 30) < 0.1)
unexplained_up = P.PoolSample(day[-1].t + timedelta(minutes=5), 0.0, 500.0, 0.0, day[-1].soc_pct + 5.0)
st = P.step(pre, unexplained_up, PP)
check("an unexplained rise is bought", st.sun_kwh <= pre.sun_kwh and st.bought_kwh > pre.bought_kwh + 1.0)

section("[4] bought last night, and what may be sold")
night_samples = series(60, pv=0.0, house=400.0, grid=0.0, soc0=60.0)           # a quiet night, no grid charge
bn = P.bought_between(night_samples, PP, T0, T0 + timedelta(minutes=5 * 59))
check("a night with no grid charge buys nothing", bn == 0.0, str(bn))
charge_night = series(60, pv=0.0, house=400.0, grid=6000.0, soc0=30.0)
bn = P.bought_between(charge_night, PP, T0, T0 + timedelta(minutes=5 * 59))
check("a night with a grid charge reports the bought energy", bn is not None and bn > 8.0, str(bn))
holes = [s for i, s in enumerate(night_samples) if not 20 <= i < 40]
check("a record with a hole in it is unmeasured: None, which counts as bought", P.bought_between(holes, PP, T0, T0 + timedelta(minutes=5 * 59)) is None)
check("a record that does not reach the end of the span is unmeasured", P.bought_between(night_samples[:30], PP, T0, T0 + timedelta(minutes=5 * 59)) is None)
check("no samples, naive times and a reversed span are unmeasured", P.bought_between([], PP, T0, T0 + timedelta(hours=1)) is None
      and P.bought_between(night_samples, PP, datetime(2030, 1, 1), T0) is None and P.bought_between(night_samples, PP, T0 + timedelta(hours=1), T0) is None)
st = P.replay(sun_day, PP)
sell = P.sellable_sun_kwh(st, PP, 20.0)
check("the sellable sun is the sun pool as AC, never above the level over the reserve", sell is not None and 0 < sell <= round(st.sun_kwh * ETA, 3) + 1e-9)
check("a high reserve limits it", P.sellable_sun_kwh(st, PP, 99.0) < sell and P.sellable_sun_kwh(st, PP, 100.0) == 0.0)
check("a bad reserve gives no figure", P.sellable_sun_kwh(st, PP, float("nan")) is None and P.sellable_sun_kwh(st, PP, 120.0) is None)

section("[5] properties")
import random  # noqa: E402  (a local generator with a fixed seed: the test is deterministic)
rng = random.Random(25122026)
worst = 0.0
bad_cases = 0
for case in range(200):
    soc = rng.uniform(10, 90)
    samples = []
    for i in range(rng.randint(10, 60)):
        pv = rng.choice((0.0, 0.0, rng.uniform(0, 8000)))
        house = rng.uniform(100, 4000)
        grid = rng.choice((0.0, 0.0, rng.uniform(0, 6000), -rng.uniform(0, 3000)))
        net = (pv + grid - house) / 1000.0 * 5 / 60.0
        soc = max(0.0, min(100.0, soc + (net * ETA if net > 0 else net / ETA) / 30.0 * 100.0))
        samples.append(P.PoolSample(T0 + timedelta(minutes=5 * i), pv, house, grid, soc, rng.choice((False, False, True, None))))
    st = P.PoolState()
    for s in samples:
        st = P.step(st, s, PP)
        worst = max(worst, abs(st.total_kwh - s.soc_pct / 100.0 * 30.0))
        if st.sun_kwh < -1e-9 or st.bought_kwh < -1e-9 or st.total_kwh > 30.0 + 1e-6:
            bad_cases += 1
check("over 200 random days the two stocks are never negative and never exceed the battery", bad_cases == 0)
check("the stocks stay within 0.15 kWh of the measured level after every step", worst < 0.15, f"{worst:.3f}")
check("the sun share can never exceed the sun that was there (energy cannot be created)", all(
    P.replay(series(30, pv=pv, house=h, grid=g, soc0=40.0), PP).sun_in_ac_kwh <= max(0.0, (pv - h)) / 1000.0 * 29 * 5 / 60.0 + 1e-9
    for pv in (0.0, 1000.0, 5000.0) for h in (300.0, 2000.0) for g in (0.0, 4000.0)))
never = True
for junk in (None, 3, "x", P.PoolSample(None, 1, 1, 1, 1)):
    try:
        P.step(P.PoolState(), junk, PP)
    except Exception:  # noqa: BLE001
        never = False
check("junk samples never raise", never)
src = Path(P.__file__).read_text(encoding="utf-8")
check("no clock, file or network in the pool", all(w not in src for w in ("datetime.now", "time.time", "open(", "import os", "requests", "socket")))

print()
if FAILURES:
    print(f"{len(FAILURES)} FAILED: " + "; ".join(FAILURES))
    sys.exit(1)
print("ALL PASSED")
