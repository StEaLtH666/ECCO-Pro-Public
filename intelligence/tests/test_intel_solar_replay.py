#!/usr/bin/env python3
"""The replay of the would-have-dumped log over whole runs of SYNTHETIC days (intelligence/solar_replay.py): the machinery of D13, D3 and D4 end to end.
Real stored days do not exist yet; nothing here says anything about the real house.

  [1] the synthetic days: deterministic, seasonal, an oracle option
  [2] winter: the model keeps the energy every day, and nothing runs
  [3] a whole year with the strict test judging each day: nothing runs untrusted, HIGH is not reached before 60 days of the leaf season exist
  [4] with no forecast error and the sun trusted, a graded go is never wrong, and every run passes an independent with/without check
  [5] the numbers of the year (printed for the report)
"""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from intelligence import solar_replay as R  # noqa: E402
from intelligence import solar_trust as ST  # noqa: E402
from intelligence import would_dump as wd  # noqa: E402

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def section(title: str) -> None:
    print(f"\n== {title}")


section("[1] the synthetic days")
a = R.synthetic_days(date(2030, 1, 1), 365, 7)
b = R.synthetic_days(date(2030, 1, 1), 365, 7)
c = R.synthetic_days(date(2030, 1, 1), 365, 8)
check("365 days, deterministic for a seed, different for another", len(a) == 365 and a == b and a != c)
dec = [sum(d.pv_actual) for d in a if d.day.month == 12]
jun = [sum(d.pv_actual) for d in a if d.day.month == 6]
check("the sun is seasonal: June makes far more than December", sum(jun) / len(jun) > 4.0 * sum(dec) / len(dec), f"{sum(jun) / len(jun):.1f} vs {sum(dec) / len(dec):.1f}")
check("a December day makes at most about the array's December clear-day figure, a small fraction of a summer day", max(dec) < 12.0, f"{max(dec):.1f}")
check("no sun at night, none negative, 24 hours each", all(len(d.pv_actual) == 24 and min(d.pv_actual) >= 0.0 and d.pv_actual[0] == 0.0 and d.pv_actual[23] == 0.0 for d in a))
check("the house uses more in winter than in summer", sum(sum(d.load_actual) for d in a if d.day.month == 1) / 31 > sum(sum(d.load_actual) for d in a if d.day.month == 7) / 31)
o = R.synthetic_days(date(2030, 6, 1), 30, 3, oracle=True)
check("the oracle option makes the forecast exactly what happened", all(d.pv_forecast == d.pv_actual and d.load_forecast == d.load_actual for d in o))
for args in ((date(2030, 1, 1), 0, 1), (date(2030, 1, 1), 900, 1), (date(2030, 1, 1), 5, "x")):
    try:
        R.synthetic_days(*args)
        ok = False
    except ValueError:
        ok = True
    check(f"synthetic_days{args[1:]} is refused", ok)

section("[2] winter: keep the energy")
winter = R.synthetic_days(date(2030, 11, 15), 100, 11)
rw = R.replay(winter)
sw = R.summarise(rw)
check("no run in winter", sw["runs"] == 0, str(sw))
check("the model alone also says no on every winter day (no sun to refill the room)", sw["model_go"] == 0, str(sw))
check("every winter day is a correct no, a missed benefit, or no signal; none is a wrong go", all(r["grade"] in (wd.G_CORRECT_NO, wd.G_MISSED_BENEFIT, wd.G_NO_SIGNAL) for r in rw)
      and sw["wrong_go"] == 0)
check("no sun was wasted on a winter day (a small array and a house that uses it)", sum(r["wasted_kwh"] for r in rw) < 5.0, f"{sum(r['wasted_kwh'] for r in rw):.1f}")
check("the sun is never HIGH in winter", sw["high_days"] == 0)

section("[3] a whole year, the strict test judging each day")
year = R.synthetic_days(date(2030, 1, 1), 365, 21)
ry = R.replay(year)
sy = R.summarise(ry)
check("nothing runs on a day the sun is not HIGH", all(not r["run"] for r in ry if r["trust"] != ST.HIGH))
check("every run was also the model's own go (a run is never an extra)", all(r["model_run"] for r in ry if r["run"]))
check("HIGH is not reached before the 60th day of the leaf season (14 July) at the earliest", sy["first_high"] is None or sy["first_high"] >= "2030-07-14", str(sy["first_high"]))
check("no run at all before HIGH", all(r["day"] >= (sy["first_high"] or "9999") for r in ry if r["run"]))
check("no run from November to March", all(not r["run"] for r in ry if r["day"][5:7] in ("11", "12", "01", "02", "03")))
check("every grade is one of the known grades", all(r["grade"] in wd.GRADES for r in ry))
check("a graded wrong go is recorded as wrong_go", all((r["grade"] == wd.G_WRONG_GO) == r["wrong_go"] for r in ry))
check("the replay is deterministic", R.replay(year) == ry)
no_bat = R.replay(R.synthetic_days(date(2030, 6, 1), 30, 5), R.ReplayParams(export_kw=8.0))
check("with a large permitted export the model never says go (nothing is ever wasted, so there is nothing to save)", R.summarise(no_bat)["model_go"] == 0)

section("[4] no forecast error, the sun trusted")
orc = R.synthetic_days(date(2030, 5, 1), 150, 31, oracle=True)
for exp_kw in (1.5, 2.5, 3.5):
    ro = R.replay(orc, R.ReplayParams(export_kw=exp_kw), force_trust=True)
    so = R.summarise(ro)
    check(f"permitted export {exp_kw} kW: a graded go is never wrong when the forecast is exact ({so['model_go']} go decisions)", so["wrong_go"] == 0, str(so))
    check(f"permitted export {exp_kw} kW: every run is a model go too, and an untrusted replay of the same days never runs",
          all(r["model_run"] for r in ro if r["run"]) and R.summarise(R.replay(orc, R.ReplayParams(export_kw=exp_kw), force_trust=False))["runs"] == 0)
ro = R.replay(orc, R.ReplayParams(export_kw=1.5), force_trust=True)
check("a smaller permitted export finds more days worth a sale than a larger one", R.summarise(ro)["model_go"] >= R.summarise(R.replay(orc, R.ReplayParams(export_kw=3.5), force_trust=True))["model_go"])
noisy = R.synthetic_days(date(2030, 5, 1), 150, 31)
rn = R.replay(noisy, R.ReplayParams(export_kw=1.5), force_trust=True)
check("with a noisy forecast every grade is still one of the known grades and a run is still a model go", all(r["grade"] in wd.GRADES for r in rn) and all(r["model_run"] for r in rn if r["run"]))

section("[5] the numbers (printed, not asserted beyond the invariants above)")
print("  INFO  winter 100 days:", sw)
print("  INFO  year (strict test judging):", sy)
for exp_kw in (1.5, 2.5, 3.5):
    print(f"  INFO  oracle forecast, sun trusted, export {exp_kw} kW:", R.summarise(R.replay(orc, R.ReplayParams(export_kw=exp_kw), force_trust=True)))
print("  INFO  noisy forecast, sun trusted, export 1.5 kW:", R.summarise(rn))

print()
if FAILURES:
    print(f"{len(FAILURES)} FAILED: " + "; ".join(FAILURES))
    sys.exit(1)
print("ALL PASSED")
