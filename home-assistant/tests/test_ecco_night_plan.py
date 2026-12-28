#!/usr/bin/env python3
"""Offline suite for home-assistant/packages/ecco_night_plan.yaml: the READ-ONLY fan-out of the one energy plan record.

The package is run with the repository's model of Home Assistant's state-based template entities (_time_trust_sim.TrustWorld) over the
REAL package text. The record it reads is built by the REAL reference (intelligence/night_plan.py), so a drift between the reference
and the package's own re-check shows here. MODELLED as recalled, never verified on a real instance.

  [1] structure: the entities, no write of any kind, no Intelligence contract id, no dongle entity
  [2] a valid record fans out unchanged: PROPOSED, REFILL_FULL and NO_PLAN, every number equal to the reference
  [3] fail closed: a forged, damaged, stale, future-dated or wrongly typed record publishes no number
  [4] the package agrees with the reference's own validity check over a sweep
  [5] the source missing, restart and reload, and mutants
No file is written. No network. No Home Assistant.
"""
from __future__ import annotations

import itertools
import json
import math
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO))
import _time_trust_sim as T  # noqa: E402
from intelligence import night_plan as NP  # noqa: E402

PKG = REPO / "home-assistant" / "packages" / "ecco_night_plan.yaml"
FAILURES: list[str] = []
ZONE = ZoneInfo("Europe/London")
START = "2030-06-11 21:00:00"
NOW = datetime.fromisoformat(START).replace(tzinfo=ZONE).astimezone(timezone.utc)
SRC = "sensor.ecco_energy_plan_record"
ETA = math.sqrt(0.85)


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def _finite(v) -> bool:
    try:
        f = float(v)
        return f == f and f not in (float("inf"), float("-inf"))
    except (TypeError, ValueError):
        return False


class World(T.TrustWorld):
    def _install_env(self) -> None:
        super()._install_env()
        env = self.w.env
        env.globals.update(is_number=_finite, timedelta=timedelta)
        env.filters.update(is_number=_finite, regex_match=lambda v, find="", ignorecase=False: re.match(find, str(v), re.I if ignorecase else 0) is not None)
        env.tests.update(number=lambda v: isinstance(v, (int, float)) and not isinstance(v, bool))


TEXT = PKG.read_text(encoding="utf-8")
DOC = yaml.safe_load(TEXT)
ENTS = {e["unique_id"]: (kind, e) for b in DOC["template"] for kind, items in b.items() for e in items}
STATE_TEXT = yaml.safe_dump({"template": DOC["template"]}, sort_keys=False, allow_unicode=True, width=10 ** 9)
ID = {k: f"sensor.{k}" for k in ("ecco_night_plan_core", "ecco_night_plan_status", "ecco_night_plan_target", "ecco_night_plan_morning_level",
                                  "ecco_night_plan_headroom", "ecco_night_plan_expected_surplus", "ecco_night_plan_confidence", "ecco_night_plan_summary")}
BIN = "binary_sensor.ecco_night_plan_usable"


def inp(**kw) -> NP.NightPlanInputs:
    base = dict(now=NOW, data_asof=NOW - timedelta(seconds=120), advice_target_pct=45.0, advice_status="OK", slot_target_pct=100.0,
                effective_reserve_pct=20.0, margin_pct=5.0, capacity_kwh=30.0, eta_one_way=ETA, morning_level_pct=40.0, use_until_window_end_kwh=1.5,
                pv_tomorrow_p10_kwh=22.0, pv_tomorrow_p50_kwh=30.0, trust_label="HIGH", genuine_surplus_kwh=8.0, room_kwh=10.0, waste_kwh=4.0,
                dump_would_run=True, dump_amount_kwh=2.5, dump_stop_level_pct=55.0, export_value="ONLY_WITH_WASTED_SUN", free_status="NONE_AHEAD")
    base.update(kw)
    return NP.NightPlanInputs(**base)


def world(plan, source=True) -> World:
    w = World(STATE_TEXT, start=START)
    if source:
        w.put(SRC, plan.get("status", "x") if isinstance(plan, dict) else "x", {"plan": plan})
    w.force()
    return w


def num(w, eid):
    s = w.state(eid)
    return float(s) if _finite(s) else None


def avail(w, eid) -> bool:
    return w.state(eid) not in ("unavailable", "unknown", "None")


def core(w):
    v = w.attr(ID["ecco_night_plan_core"], "v")
    return v if isinstance(v, dict) else {}


print("[1] structure")
expected = {"ecco_night_plan_core": ("sensor", "ECCO Night Plan Core", None), "ecco_night_plan_status": ("sensor", "ECCO Night Plan Status", None),
            "ecco_night_plan_target": ("sensor", "ECCO Night Plan Target", "%"), "ecco_night_plan_morning_level": ("sensor", "ECCO Night Plan Morning Level", "%"),
            "ecco_night_plan_headroom": ("sensor", "ECCO Night Plan Headroom", "kWh"), "ecco_night_plan_expected_surplus": ("sensor", "ECCO Night Plan Expected Surplus", "kWh"),
            "ecco_night_plan_confidence": ("sensor", "ECCO Night Plan Confidence", None), "ecco_night_plan_summary": ("sensor", "ECCO Night Plan Summary", None),
            "ecco_night_plan_usable": ("binary_sensor", "ECCO Night Plan Usable", None)}
check("exactly the nine entities, by unique id", sorted(ENTS) == sorted(expected), str(sorted(set(ENTS) ^ set(expected))))
check("each keeps its platform, name and unit", all(ENTS[u][0] == k and ENTS[u][1]["name"] == n and ENTS[u][1].get("unit_of_measurement") == unit for u, (k, n, unit) in expected.items()))
check("the entity id is the slug of each name", all(T.slug(ENTS[u][1]["name"]) == u for u in ENTS))
check("the package holds a template block and nothing else (no helper, script, automation, scene)", set(DOC) == {"template"})
code_text = "\n".join(l for l in TEXT.splitlines() if not l.lstrip().startswith("#"))
check("no write of any kind: no action, service or device entity", not re.search(r"\b(?:action|actions|service)\s*:", code_text) and "esphome" not in code_text.lower()
      and "modbus" not in code_text.lower() and "ecco_clock_dongle" not in code_text and "input_" not in code_text)
check("no Intelligence contract entity id (the plan record is the only source)", ("ecco_" "intel") not in TEXT)
check("the only entity read from outside the package is the plan record", set(re.findall(r"(?:sensor|binary_sensor|input_[a-z]+|event|switch)\.[a-z0-9_]+", code_text)) - {SRC}
      <= {f"sensor.{u}" for u in expected} | {f"binary_sensor.{u}" for u in expected}, str(sorted(set(re.findall(r"(?:sensor|binary_sensor)\.[a-z0-9_]+", code_text)) - {SRC})[:5]))

print("")
print("[2] a valid record fans out unchanged")
plan = NP.build_plan(inp())
w = world(plan)
c = core(w)
check("PROPOSED: status, target, morning level, headroom, surplus, confidence equal the reference",
      w.state(ID["ecco_night_plan_status"]) == "PROPOSED" and num(w, ID["ecco_night_plan_target"]) == plan["night_charge"]["plan_target_pct"]
      and num(w, ID["ecco_night_plan_morning_level"]) == plan["night_charge"]["morning_level_pct"] and num(w, ID["ecco_night_plan_headroom"]) == plan["headroom"]["wanted_kwh"]
      and num(w, ID["ecco_night_plan_expected_surplus"]) == plan["surplus"]["genuine_kwh"] and w.state(ID["ecco_night_plan_confidence"]) == "HIGH"
      and w.state(BIN) == "on" and not w.errors, f"{w.state(ID['ecco_night_plan_status'])} {w.errors[:2]} {c.get('summary')}")
check("the plan target is below the slot's own target and the summary is the first plain reason", num(w, ID["ecco_night_plan_target"]) < 100.0
      and w.state(ID["ecco_night_plan_summary"]) == plan["reasons"][0][:250])
check("the summary carries the reasons, the data age, the dump and free-session advice, the sun and the tariff word, and says advice only",
      w.attr(ID["ecco_night_plan_summary"], "reasons") == plan["reasons"] and w.attr(ID["ecco_night_plan_summary"], "data_age_s") == 120.0
      and w.attr(ID["ecco_night_plan_summary"], "dump")["would_run"] is True and w.attr(ID["ecco_night_plan_summary"], "solar")["confidence"] == "HIGH"
      and w.attr(ID["ecco_night_plan_summary"], "export_value") == "ONLY_WITH_WASTED_SUN" and w.attr(ID["ecco_night_plan_summary"], "advice_only") is True)
refill = NP.build_plan(inp(trust_label="NOT_HIGH"))
w = world(refill)
check("REFILL_FULL: the target is the slot's own target, nothing is lowered, usable, confidence MEDIUM, no headroom, no Dump",
      w.state(ID["ecco_night_plan_status"]) == "REFILL_FULL" and num(w, ID["ecco_night_plan_target"]) == 100.0 and w.state(BIN) == "on"
      and w.state(ID["ecco_night_plan_confidence"]) == "MEDIUM" and num(w, ID["ecco_night_plan_headroom"]) == 0.0 and w.attr(ID["ecco_night_plan_summary"], "dump")["would_run"] is False)
noplan = NP.build_plan(inp(slot_target_pct=None, advice_status=None, advice_target_pct=None, morning_level_pct=None))
w = world(noplan)
check("NO_PLAN: no number, not usable, confidence LOW", w.state(ID["ecco_night_plan_status"]) == "NO_PLAN" and not avail(w, ID["ecco_night_plan_target"])
      and w.state(BIN) == "off" and w.state(ID["ecco_night_plan_confidence"]) == "LOW" and not w.errors)
low_slot = NP.build_plan(inp(slot_target_pct=60.0))
w = world(low_slot)
check("a slot target of 60 caps the plan at 60", num(w, ID["ecco_night_plan_target"]) <= 60.0 and w.state(ID["ecco_night_plan_status"]) in ("PROPOSED", "REFILL_FULL"))

print("")
print("[3] fail closed")
def forged(**over):
    p = json.loads(json.dumps(plan))
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(p.get(k), dict):
            p[k].update(v)
        else:
            p[k] = v
    return p

bad_cases = {
    "target above the slot's": forged(night_charge={"plan_target_pct": 101.0}), "applies_nothing false": forged(applies_nothing=False),
    "applies_nothing missing": {k: v for k, v in plan.items() if k != "applies_nothing"}, "applies_nothing a string": forged(applies_nothing="true"),
    "wrong schema": forged(schema="ecco-night-plan/2"), "unknown status": forged(status="GO"),
    "PROPOSED at medium confidence": forged(confidence="MEDIUM"), "PROPOSED with a NOT_HIGH sun": forged(solar={"confidence": "NOT_HIGH"}),
    "PROPOSED equal to the slot": forged(night_charge={"plan_target_pct": 100.0}),
    "REFILL_FULL below the slot": {**refill, "night_charge": {**refill["night_charge"], "plan_target_pct": 80.0}},
    "a Dump under REFILL_FULL": {**refill, "dump": {**refill["dump"], "would_run": True}},
    "target is NaN": forged(night_charge={"plan_target_pct": float("nan")}), "target is text": forged(night_charge={"plan_target_pct": "forty"}),
    "target is negative": forged(night_charge={"plan_target_pct": -5.0}), "slot target 0": forged(night_charge={"slot_target_pct": 0.0}),
    "generated_at unparseable": forged(generated_at="yesterday"), "valid_until missing": {k: v for k, v in plan.items() if k != "valid_until"},
    "night_charge missing": {k: v for k, v in plan.items() if k != "night_charge"}, "dump missing": {k: v for k, v in plan.items() if k != "dump"},
    "NO_PLAN carrying a number": {**noplan, "night_charge": {**noplan["night_charge"], "plan_target_pct": 50.0}},
    "future dated by an hour": forged(generated_at=(NOW + timedelta(hours=1)).isoformat(), valid_until=(NOW + timedelta(hours=2)).isoformat()),
    # review SC-8: the validity must be one slot cycle after the record's own time, whatever the dates say
    "made 3 hours ago with a valid_until in the future": forged(generated_at=(NOW - timedelta(hours=3)).isoformat(), valid_until=(NOW + timedelta(hours=1)).isoformat()),
    "valid for two hours (the schema promises 30 minutes)": forged(valid_until=(NOW + timedelta(hours=2)).isoformat()),
    "valid_until one second over the span": forged(valid_until=(NOW + timedelta(seconds=1831)).isoformat()),
    "valid_until before generated_at": forged(valid_until=(NOW - timedelta(minutes=5)).isoformat()),
}
edge = world(forged(valid_until=(NOW + timedelta(seconds=1830)).isoformat()))
check("a validity of exactly 1830 s (the 30-minute promise plus the 30 s tolerance) is still read", edge.state(ID["ecco_night_plan_status"]) == "PROPOSED" and avail(edge, ID["ecco_night_plan_target"]))
born_stale = NP.build_plan(inp(data_asof=NOW - timedelta(seconds=3000)))
wb = world(born_stale)
check("a record made from 50-minute-old data has a valid_until that is not before its own time, and the package does not call it invalid",
      datetime.fromisoformat(born_stale["valid_until"]) >= datetime.fromisoformat(born_stale["generated_at"]) and wb.state(ID["ecco_night_plan_status"]) in ("REFILL_FULL", "STALE"),
      wb.state(ID["ecco_night_plan_status"]))
wb.advance(60)
check("and it reads STALE a minute later (it was valid for no time at all)", wb.state(ID["ecco_night_plan_status"]) == "STALE" and not avail(wb, ID["ecco_night_plan_target"]))
for name, rec in bad_cases.items():
    w = world(rec)
    check(f"INVALID: {name}", w.state(ID["ecco_night_plan_status"]) == "INVALID" and not avail(w, ID["ecco_night_plan_target"]) and not avail(w, ID["ecco_night_plan_headroom"])
          and not avail(w, ID["ecco_night_plan_expected_surplus"]) and not avail(w, ID["ecco_night_plan_morning_level"]) and w.state(BIN) == "off"
          and w.state(ID["ecco_night_plan_confidence"]) == "LOW" and not w.errors, f"{w.state(ID['ecco_night_plan_status'])} {w.state(ID['ecco_night_plan_target'])} {w.errors[:1]}")
for name, rec in (("a string", "plan"), ("a number", 7), ("a list", [1, 2]), ("an empty mapping", {})):
    w = world(rec)
    check(f"a record that is {name} reads NO_PLAN or INVALID, publishes nothing and raises nothing", w.state(ID["ecco_night_plan_status"]) in ("NO_PLAN", "INVALID")
          and not avail(w, ID["ecco_night_plan_target"]) and not w.errors, f"{w.state(ID['ecco_night_plan_status'])} {w.errors[:1]}")
w = world(plan)
w.advance(1800 + 60 + 120)
check("a record past its valid_until reads STALE and publishes no number (the clock moved 33 minutes)", w.state(ID["ecco_night_plan_status"]) == "STALE"
      and not avail(w, ID["ecco_night_plan_target"]) and w.state(BIN) == "off" and w.state(ID["ecco_night_plan_confidence"]) == "LOW", w.state(ID["ecco_night_plan_status"]))
w = world(plan)
w.advance(600)
check("a record inside its validity is still read after ten minutes", w.state(ID["ecco_night_plan_status"]) == "PROPOSED")
w = world(plan)
w.put(SRC, "PROPOSED", {"plan": forged(night_charge={"plan_target_pct": 101.0})})
w.force()
check("a record replaced by a forged one stops publishing at once", w.state(ID["ecco_night_plan_status"]) == "INVALID" and not avail(w, ID["ecco_night_plan_target"]))
w.put(SRC, "PROPOSED", {"plan": plan})
w.force()
check("and a valid one restores the numbers", w.state(ID["ecco_night_plan_status"]) == "PROPOSED" and avail(w, ID["ecco_night_plan_target"]))

print("")
print("[4] the package agrees with the reference's own validity check over a sweep")
n = 0
disagree = []
for slot, adv, mor, gs, trust, age_s in itertools.product((100.0, 80.0), (10.0, 45.0, 90.0), (20.0, 60.0), (0.0, 4.0, 40.0), ("HIGH", "NOT_HIGH"), (60, 3000)):
    rec = NP.build_plan(inp(slot_target_pct=slot, advice_target_pct=adv, morning_level_pct=mor, genuine_surplus_kwh=gs, trust_label=trust, data_asof=NOW - timedelta(seconds=age_s)))
    w = world(rec)
    n += 1
    status = w.state(ID["ecco_night_plan_status"])
    want = rec["status"] if NP.valid_plan(rec) else "INVALID"
    stale = datetime.fromisoformat(rec["valid_until"]) < NOW if rec.get("valid_until") else False
    want = "STALE" if (want != "INVALID" and stale) else want
    tgt = num(w, ID["ecco_night_plan_target"])
    if status != want:
        disagree.append((slot, adv, mor, gs, trust, age_s, status, want))
    elif status in ("PROPOSED", "REFILL_FULL") and tgt != rec["night_charge"]["plan_target_pct"]:
        disagree.append(("target", slot, adv, tgt, rec["night_charge"]["plan_target_pct"]))
    elif status in ("STALE", "INVALID", "NO_PLAN") and tgt is not None:
        disagree.append(("number published", status))
check(f"over {n} plans the package status and target equal the reference (a stale one reads STALE, the rest as built)", not disagree, str(disagree[:3]))

print("")
print("[5] the source missing, a reload, and mutants")
w = world(None, source=False)
check("with no source entity at all: NO_PLAN, no number, no error", w.state(ID["ecco_night_plan_status"]) == "NO_PLAN" and not avail(w, ID["ecco_night_plan_target"]) and not w.errors and w.state(BIN) == "off")
w = world(plan)
w.put(SRC, "PROPOSED", {"plan": plan})
w.force()
check("a template reload renders at once from the existing source (no wait for a tick)", w.state(ID["ecco_night_plan_status"]) == "PROPOSED")


def mutated(old: str, new: str) -> str:
    assert STATE_TEXT.count(old) >= 1, old
    return STATE_TEXT.replace(old, new)


def run_text(text: str, rec) -> World:
    w = World(text, start=START)
    w.put(SRC, "x", {"plan": rec})
    w.force()
    return w


m = run_text(mutated("and pl < sl and p.get('confidence')", "and p.get('confidence')"), bad_cases["PROPOSED equal to the slot"])
check("mutant: dropping the 'a proposed plan is BELOW the slot's target' rule is caught", m.state(ID["ecco_night_plan_status"]) != "INVALID"
      and world(bad_cases["PROPOSED equal to the slot"]).state(ID["ecco_night_plan_status"]) == "INVALID")
m = run_text(mutated("p.get('applies_nothing') is sameas true and ", ""), bad_cases["applies_nothing false"])
check("mutant: dropping the applies_nothing check is caught", m.state(ID["ecco_night_plan_status"]) != "INVALID" and world(bad_cases["applies_nothing false"]).state(ID["ecco_night_plan_status"]) == "INVALID")
m = run_text(mutated("elif n > ut", "elif n > ut + 10 ** 9"), plan)
w = world(plan)
w.advance(4000)
m.advance(4000)
check("mutant: dropping the stale rule is caught", m.state(ID["ecco_night_plan_status"]) != "STALE" and w.state(ID["ecco_night_plan_status"]) == "STALE")
m = run_text(mutated(" and ut - gt >= 0 and ut - gt <= 1830", ""), bad_cases["made 3 hours ago with a valid_until in the future"])
check("mutant: dropping the validity-span rule lets a long-ago record with a far-future valid_until be read, and the real package refuses it",
      m.state(ID["ecco_night_plan_status"]) in ("PROPOSED", "REFILL_FULL") and world(bad_cases["made 3 hours ago with a valid_until in the future"]).state(ID["ecco_night_plan_status"]) == "INVALID")
m = run_text(mutated("and p.get('confidence') == 'HIGH' and so.get('confidence') == 'HIGH'", ""), bad_cases["PROPOSED at medium confidence"])
check("mutant: dropping the HIGH requirement for PROPOSED is caught", m.state(ID["ecco_night_plan_status"]) != "INVALID" and world(bad_cases["PROPOSED at medium confidence"]).state(ID["ecco_night_plan_status"]) == "INVALID")

print()
if FAILURES:
    print(f"{len(FAILURES)} FAILED: " + "; ".join(FAILURES))
    sys.exit(1)
print("ALL PASSED")
