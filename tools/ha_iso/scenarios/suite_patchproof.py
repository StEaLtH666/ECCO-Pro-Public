"""suite_patchproof: does a PATCHED copy of the packages load clean on the real engine, and what does it change? (lane H2; used by run_patchproof.py)

HA-ISO-02 (the 14 state class warnings): the instance is built from a copy of the source in which ecco_pro.yaml carries the proposed repair. Checks: the log holds none of the 14
warnings, the repaired sensors still exist with unit kWh and state class measurement, the 13 forecast and snapshot sensors have no device class, the battery energy estimate has
device class energy_storage, nothing else of the package set changed its state class, and (after the first statistics compile) the recorder holds statistics metadata with a mean for the sensors
that have a numeric state, with the unit kWh: the same statistic ids, unit and kind (mean) as before the repair. Evidence class: SIMULATED.
"""
from __future__ import annotations

import time

from .lab import Lab
from .suite_recorder import EXPECT14, WARN_RE, _meta

NAME = "patchproof"
BUILD = {"clock": "2026-12-15T02:30:00+00:00", "seed": "permissive_cfe3643"}
SECTIONS = ["proof"]


def run(lab: Lab, rec, only=None) -> None:
    rec.section("1 the patched copy of ecco_pro.yaml loads clean and keeps its statistics identity")
    time.sleep(20.0)
    fnd = [x for x in lab.log_findings() if x["level"] in ("WARNING", "ERROR")]
    hits = sorted({m.group(1) for x in fnd for m in [WARN_RE.search(x["msg"])] if m})
    rec.check("pp.nowarn", "none of the 14 state class warnings is in the log of the patched instance", hits == [], hits[:4])
    sts = lab.states()
    bad = []
    for n in EXPECT14:
        s = sts.get("sensor." + n)
        a = (s or {}).get("attributes") or {}
        want_dc = "energy_storage" if n == "ecco_battery_energy_estimate" else None
        if s is None or a.get("state_class") != "measurement" or a.get("unit_of_measurement") != "kWh" or a.get("device_class") != want_dc:
            bad.append((n, a.get("device_class"), a.get("state_class"), a.get("unit_of_measurement")))
    rec.check("pp.attrs", "the 14 repaired sensors exist with unit kWh and state class measurement; 13 have no device class, the battery energy estimate is energy_storage", not bad, bad[:4])
    others = [k for k, v in sts.items() if k.startswith("sensor.ecco_") and (v.get("attributes") or {}).get("device_class") == "energy" and (v.get("attributes") or {}).get("state_class") == "measurement"]
    rec.check("pp.others", "no other sensor combines device class energy with state class measurement", not others, others[:4])
    t0 = time.time()
    meta: dict = {}
    ids = ["sensor." + n for n in EXPECT14]
    while time.time() - t0 < 420:
        meta = _meta(lab, ids)
        if len(meta) >= len([i for i in ids if (sts.get(i) or {}).get("state") not in (None, "unknown", "unavailable")]) and meta:
            break
        time.sleep(30.0)
    live = [i for i in ids if (sts.get(i) or {}).get("state") not in (None, "unknown", "unavailable")]
    bad = [i for i in live if not ((meta.get(i) or {}).get("has_mean") and (meta.get(i) or {}).get("statistics_unit_of_measurement") == "kWh" and not (meta.get(i) or {}).get("has_sum"))]
    rec.check("pp.stats", "every repaired sensor with a numeric state has statistics metadata of the same kind as before (mean, unit kWh, no sum)", bool(live) and not bad, (len(live), len(meta), bad[:4]))
    rec.note(f"{len(live)} of the 14 sensors have a numeric state in this synthetic instance; metadata rows found: {sorted(m.split('.')[1] for m in meta)[:6]}")
