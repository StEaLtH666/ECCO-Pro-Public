"""Offline test of the simulated dongle's model of the supply limit's LIVE CAP (supply limit change, 21 Dec 2026): no Home Assistant.

The simulator models the FACTORY supply limit (63 A = an import cap of 11,000 W) and carries the cap as one attribute (supply_cap_w) so that a scenario can model another setting. This suite pins what the
simulator does with it, and that the factory behaviour is unchanged. The firmware's own proof is registry/tests/test_supply_limit.py (the real YAML text in a host mock) and the runtime harness.

  SC-1  the factory cap is 11,000 W; with nothing open the latched-ceiling fact is 0 (the 11,000 W default), exactly as before the supply limit existed
  SC-2  a cap BELOW 11,000 W bounds every gate: the fact is the cap itself (never 0), also with nothing open (decided in the firmware: ceiling_fact_w)
  SC-3  a raised cap (19,000 W) does NOT raise the default: nothing open is still 0, a lease that latched the default is still 11,000 W (Option Y); only a lease that latched higher keeps it
  SC-4  a reduction of the cap lowers the ceiling in force of an open lease at once (the fact is min(latch, cap)); a lease opened under a lower cap latches the cap
  SC-5  the fact is never above the compile-time hard ENVELOPE (19,000 W) whatever is latched

Run: python -I -B -X utf8 tools/ha_iso/tests/test_dongle_supply_cap.py   (ECCO_SIM_REGISTRY: another source's registry/; ECCO_SIM_DIR: another simulator folder)
"""
from __future__ import annotations

import importlib
import json
import os
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIM = Path(os.environ["ECCO_SIM_DIR"]) if os.environ.get("ECCO_SIM_DIR") else HERE.parent / "ecco_dongle_sim"
REPO = HERE.parents[2]
REG = Path(os.environ["ECCO_SIM_REGISTRY"]) if os.environ.get("ECCO_SIM_REGISTRY") else REPO / "registry"
sys.path.insert(0, str(REG))
pkg = types.ModuleType("ecco_dongle_sim")
pkg.__path__ = [str(SIM)]
sys.modules["ecco_dongle_sim"] = pkg
model = importlib.import_module("ecco_dongle_sim.model")
from ecco_dongle_sim._models import K  # noqa: E402

FAILURES: list[str] = []
ROWS = json.loads((SIM / "entities.json").read_text(encoding="utf-8"))["entities"]
MID = 1_799_971_200.0           # 2027-01-15 00:00:00 UTC
T_0300 = MID + 3 * 3600


def check(label, what, fn):
    try:
        ok = bool(fn())
        err = ""
    except Exception as e:  # noqa: BLE001
        ok, err = False, f" [raised {type(e).__name__}: {str(e)[:80]}]"
    if not ok:
        FAILURES.append(f"{label} {what}")
    print(("PASS" if ok else "FAIL"), label, what + err)


class Clk:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


def mk(cap=None, lease=False):
    c = Clk(T_0300)
    d = model.Dongle(ROWS, clock=c, scenario="normal_night")
    if cap is not None:
        d.supply_cap_w = cap
    for i in range(130):
        c.t += 1
        d.tick()
        if i % 20 == 0:
            d.heartbeat(d.challenge)
    if lease:
        d._apply_flag("lease", {"request_a": 120, "target_soc": 80, "window_h": 5})
    return d, c


d, c = mk()
check("SC-1", "the simulator's cap is the factory 63 A cap of 11,000 W", lambda: d.supply_cap_w == 11000 == K.supply_cap_w(63) == K.kImportCeilingDefaultW)
check("SC-1", "nothing open at the factory cap: the latched-ceiling fact is 0 (the 11,000 W default)", lambda: d.lease is None and d.latched_ceiling_w() == 0)
d, c = mk(lease=True)
check("SC-1", "a scripted lease at the factory cap latches 11,000 W and the fact is 11,000 W (never 0 while a lease is open)", lambda: d.lease and d.lease["ceiling_w"] == 11000 and d.latched_ceiling_w() == 11000)

for cap in (10000, 6000, 3000):
    d, c = mk(cap=cap)
    check("SC-2", f"a cap of {cap} W with nothing open: the fact is the cap itself (every gate is bounded, not only Gentle)", lambda: d.latched_ceiling_w() == cap == K.ceiling_fact_w(False, 0, cap))
    d, c = mk(cap=cap, lease=True)
    check("SC-2", f"a lease opened under a cap of {cap} W latches the cap, not the 11,000 W default", lambda: d.lease["ceiling_w"] == cap and d.latched_ceiling_w() == cap)

d, c = mk(cap=19000)
check("SC-3", "a raised cap (19,000 W) with nothing open: the fact is still 0, the default operating ceiling stays 11,000 W", lambda: d.latched_ceiling_w() == 0 and K.effective_ceiling_w(d.latched_ceiling_w()) == 11000)
d, c = mk(cap=19000, lease=True)
check("SC-3", "a lease that latched the default under a raised cap stays at 11,000 W (the setting alone never raises a gate)", lambda: d.lease["ceiling_w"] == 11000 and d.latched_ceiling_w() == 11000)
d.lease["ceiling_w"] = 15000
check("SC-3", "a lease that latched 15,000 W under the raised cap keeps it: the fact is 15,000 W and the gate sees 15,000 W", lambda: d.latched_ceiling_w() == 15000 and K.effective_ceiling_w(d.latched_ceiling_w()) == 15000)
d.set_supply_cap_w(11000)
check("SC-4", "the cap is reduced to the factory value during that lease: the latch and the fact are 11,000 W at once", lambda: d.lease["ceiling_w"] == 11000 and d.latched_ceiling_w() == 11000)
d.set_supply_cap_w(6000)
check("SC-4", "... and reduced further to 6,000 W: 6,000 W", lambda: d.lease["ceiling_w"] == 6000 and d.latched_ceiling_w() == 6000)
d.set_supply_cap_w(19000)
check("SC-4", "... a later RAISE of the cap never lifts the latch back (the glue only ever lowers it): still 6,000 W", lambda: d.lease["ceiling_w"] == 6000 and d.latched_ceiling_w() == 6000)
d.lease["ceiling_w"] = 40000
check("SC-5", "a latch above the envelope is the 19,000 W envelope at most", lambda: d.latched_ceiling_w() == 19000)
d.set_supply_cap_w(100000)
check("SC-5", "a corrupt cap above the envelope is the envelope: the fact never exceeds 19,000 W", lambda: d.latched_ceiling_w() == 19000)
d.set_supply_cap_w(0)
check("SC-5", "a corrupt cap of 0 is the 3,000 W plan minimum, never 0 and never 'no limit'", lambda: d.latched_ceiling_w() == 3000)

print()
print("FAILED %d" % len(FAILURES) if FAILURES else "ALL PASS")
for f_ in FAILURES[:60]:
    print("  -", f_[:160])
if FAILURES:
    sys.exit(1)
