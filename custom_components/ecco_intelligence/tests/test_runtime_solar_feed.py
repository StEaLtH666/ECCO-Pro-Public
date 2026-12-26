#!/usr/bin/env python3
"""runtime/solar_feed.py (D2): a 5-minute solar sample from the signals the site file already maps. Pure; used only by runtime/solar_coord.py. SYNTHETIC values only.

  * only the signals that are already mapped are read, with the unit and sign rules of the integration; an unreadable signal is left out, never zero
  * a bad reading never raises and no held-back flag is ever guessed
  * only runtime/solar_coord.py imports it (the coordination, behind its switch), and the switch is OFF
"""

from __future__ import annotations

import sys
from pathlib import Path
from types import MappingProxyType

TESTS = Path(__file__).resolve().parent
REPO = TESTS.parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(1, str(TESTS))

import _harness as H  # noqa: E402,F401

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


from custom_components.ecco_intelligence.runtime import solar_feed as F  # noqa: E402
from custom_components.ecco_intelligence.runtime import sources as src  # noqa: E402

SPEC = {"pv.power": {"entity": "sensor.test_pv", "sign": 1}, "house.power": {"entity": "sensor.test_house", "sign": 1},
        "grid.power": {"entity": "sensor.test_grid", "sign": -1}, "battery.soc": {"entity": "sensor.test_soc"}}
EMAP = src.EntityMap(signals=MappingProxyType({k: MappingProxyType(v) for k, v in SPEC.items()}), readings=MappingProxyType({}),
                     pv_forecast_sources=MappingProxyType({}), present=True)


def view(state, unit=None):
    return {"state": state, "attributes": {"unit_of_measurement": unit} if unit else {}}


STATES = {"sensor.test_pv": view("4.2", "kW"), "sensor.test_house": view("850", "W"), "sensor.test_grid": view("-300", "W"), "sensor.test_soc": view("63.5", "%")}

print("== the sample")
s = F.sample_from_states(EMAP, STATES)
check("each mapped signal is read in the record's units, and the site's grid sign is applied", s == {"pv_w": 4200.0, "house_w": 850.0, "grid_w": 300.0, "soc_pct": 63.5}, str(s))
check("an unavailable or non-numeric signal is left out, never zero", F.sample_from_states(EMAP, {**STATES, "sensor.test_house": view("unavailable"), "sensor.test_soc": view("x")})
      == {"pv_w": 4200.0, "grid_w": 300.0})
check("an unsupported unit is left out", "pv_w" not in F.sample_from_states(EMAP, {**STATES, "sensor.test_pv": view("4.2", "MW")}))
check("a negative solar power is a bad reading, left out", "pv_w" not in F.sample_from_states(EMAP, {**STATES, "sensor.test_pv": view("-5", "W")}))
check("an entity that is missing from the states is left out", F.sample_from_states(EMAP, {"sensor.test_pv": view("100", "W")}) == {"pv_w": 100.0})
check("no held-back flag is ever guessed", all("held_back" not in F.sample_from_states(EMAP, STATES) for _ in (0,)))
check("a map with no signals, or none present, gives nothing", F.sample_from_states(src.EMPTY_MAP, STATES) == {})
check("garbage never raises", all(F.sample_from_states(m, st) == {} or isinstance(F.sample_from_states(m, st), dict) for m, st in (
    (None, STATES), (EMAP, None), (EMAP, {}), (EMAP, "x"), (object(), STATES))))
print("== the switch and the wiring")
check("the switch is OFF", F.SOLAR_RECORD_ENABLED is False)
import ast  # noqa: E402
integration = [p for p in (REPO / "custom_components" / "ecco_intelligence").rglob("*.py") if "tests" not in p.parts and p.name != "solar_feed.py"]


def imports_feed(path: Path) -> bool:
    for n in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(n, ast.ImportFrom) and ((n.module or "").split(".")[-1] == "solar_feed" or any(a.name == "solar_feed" for a in n.names)):
            return True
        if isinstance(n, ast.Import) and any(a.name.split(".")[-1] == "solar_feed" for a in n.names):
            return True
    return False


check("only solar_coord.py imports the feed", sorted(p.name for p in integration if imports_feed(p)) == ["solar_coord.py"])
print("== the sample fits the notebook")
from datetime import datetime, timezone  # noqa: E402
from intelligence import solar_record as sr  # noqa: E402
import sqlite3  # noqa: E402
db = sqlite3.connect(":memory:")
key = sr.record_sample(db, datetime(2030, 6, 12, 10, 3, tzinfo=timezone.utc), **s)
rows = sr.five_min_rows(db, datetime(2030, 6, 12, 10, 0, tzinfo=timezone.utc), datetime(2030, 6, 12, 10, 5, tzinfo=timezone.utc))
check("the sample is accepted by the record as it is", key == "2030-06-12T10:00:00Z" and rows[0]["pv_w"] == 4200.0 and rows[0]["soc_pct"] == 63.5 and rows[0]["held_known"] == 0)

print()
if FAILURES:
    print(f"{len(FAILURES)} FAILED: " + "; ".join(FAILURES))
    sys.exit(1)
print("ALL PASSED")
