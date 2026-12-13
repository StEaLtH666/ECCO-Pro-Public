#!/usr/bin/env python3
"""Offline suite for home-assistant/packages/ecco_intent.yaml: the intent layer of WP6 (contract ids HA-120..HA-124, test T-020).

The package renders, in Jinja, the arithmetic that intelligence/intent.py states as a pure reference. This suite proves they are the
same thing, and that the reference follows the rules of the contract.

  [1] static        template sensors only: exactly the six entities (the five contract ids and the internal core), unique_id equal to
                    the object id, no helper, script, automation or service call, no `initial`, no dongle entity, plain ASCII,
                    every text a template cannot exceed 200 characters; the entity ids equal the contract's
  [2] reference     the rules, one scenario each: LIVE, LAST_GOOD at 3600 s and 3601 s, PAUSED / SELF_TEST_FAILED / STARTING / BLOCKED /
                    NO_ADVICE / unknown tokens, Prepare for power cut, reserve clamp, unreadable reserve, window and aim buffer, Dump
                    window and power, PV factor capped at 1.00
  [3] differential  the package rendered over fixed scenarios and over a seeded random grid (never fewer than 600) equals the reference:
                    the core dict, and every entity's availability, state and attributes
  [4] fail closed   garbage in any input never becomes a number, an unknown token reads STALE, a missing core reads STALE
  [5] neighbours    the entity ids the package reads are the contract's own (advisory_contract.ENTITY_IDS) and the packages that
                    define the others; the intent layer writes nothing; the site render (tools/ecco_site_render.py) renders it unchanged
  [6] mutation      in-memory mutants of the package are each caught by the differential check

Synthetic data only (fictional year 2030). No Home Assistant, no network, no hardware.
"""

from __future__ import annotations

import random
import re
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
from intelligence import advisory_contract as ac  # noqa: E402
from intelligence import intent as I  # noqa: E402
import _intent_sim as S  # noqa: E402

PKG = ROOT / "home-assistant" / "packages" / "ecco_intent.yaml"
PKG_TEXT = PKG.read_text(encoding="utf-8")
FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def section(title: str) -> None:
    print("")
    print(title)


NOW = datetime(2030, 1, 15, 0, 20, 0, tzinfo=timezone.utc)
NOW_TS = int(NOW.timestamp())


def iso(offset_s: float) -> str:
    return (NOW + timedelta(seconds=offset_s)).isoformat()


def base() -> dict:
    """The healthy picture at NOW: an OK cycle 2 minutes old, a Saving Session ahead, a PV item with a correction, nothing held."""
    ok = {"generated_at": iso(-120), "valid_until": iso(780), "status": "OK"}
    return {
        I.IN_STATUS: {"state": "OK", "attributes": {"generated_at": iso(-120), "valid_until": iso(780)}},
        I.IN_CHARGE: {"state": "82", "attributes": {**ok, "advice": {
            "binding_constraint": "DEMAND", "target_soc_pct": 82, "effective_reserve_pct": 40,
            "window": [iso(-3000), iso(18000)]}}},
        I.IN_EVENT: {"state": "2.4", "attributes": {**ok, "advice": {
            "event": {"start": iso(7200), "end": iso(10800)}, "export_advised": True, "export_kwh": 2.4, "export_kw_avg": 2.4}}},
        I.IN_PV: {"state": "14.2", "attributes": {**ok, "advice": {"ratio": 0.62, "source": "forecast_a", "n_pairs": 7,
                                                                  "label": "MEDIUM"}}},
        I.IN_HOLD: {"state": "clear", "attributes": {"held_by": ""}},
        I.IN_RESERVE: {"state": "40", "attributes": {}},
        I.IN_WINDOW_END: {"state": iso(18000), "attributes": {}},
        I.IN_AIM_BUFFER: {"state": "60", "attributes": {}},
        I.IN_DUMP_PROVEN: {"state": "3000", "attributes": {}},
    }


def with_(views: dict, **changes) -> dict:
    """A deep-ish copy with {entity_id: {"state":..} or None (remove)} applied; attribute dicts are merged one level."""
    out = {k: {"state": v["state"], "attributes": dict(v["attributes"])} for k, v in views.items()}
    for eid, ch in changes.items():
        eid = eid.replace("__", ".")
        if ch is None:
            out.pop(eid, None)
            continue
        cur = out.setdefault(eid, {"state": "unknown", "attributes": {}})
        if "state" in ch:
            cur["state"] = ch["state"]
        if "attributes" in ch:
            for k, v in ch["attributes"].items():
                if v is _DEL:
                    cur["attributes"].pop(k, None)
                else:
                    cur["attributes"][k] = v
    return out


_DEL = object()


def mod(eid: str, state=None, **attrs):
    d = {}
    if state is not None:
        d["state"] = state
    if attrs:
        d["attributes"] = attrs
    return {eid: d}


def view(base_views: dict, *edits: dict) -> dict:
    v = base_views
    for e in edits:
        for eid, ch in e.items():
            v = with_(v, **{eid: ch})
    return v


# --- [1] static ---------------------------------------------------------------------------------------------------------------------
section("[1] static: template sensors only, contract ids, no write, plain ASCII")
doc = yaml.safe_load(PKG_TEXT)
ents = doc["template"][0]["sensor"]
names = [e["name"] for e in ents]
eids = {f"sensor.{S.slug(e['name'])}" for e in ents}
want = set(I.OUT.values())
check("the package has only the template key", list(doc.keys()) == ["template"], str(list(doc.keys())))
check("exactly six template sensors: the five contract entities and the internal core", eids == want and len(ents) == 6, str(sorted(eids ^ want)))
check("the contract ids HA-120..HA-124 are exactly these",
      {I.OUT["target"], I.OUT["finish"], I.OUT["status"], I.OUT["dump"], I.OUT["pv"]} == {
          "sensor.ecco_intent_tonight_target_soc", "sensor.ecco_intent_tonight_latest_finish", "sensor.ecco_intent_tonight_status",
          "sensor.ecco_intent_dump_window", "sensor.ecco_intent_pv_dampening"})
check("unique_id equals the object id for every entity",
      all(e["unique_id"] == S.slug(e["name"]) for e in ents))
body_no_comments = "\n".join(l for l in PKG_TEXT.splitlines() if not l.lstrip().startswith("#"))
for banned in ("action:", "service:", "script:", "automation:", "input_boolean:", "input_number:", "input_select:", "input_text:",
               "initial:", "ecco_clock_dongle", "rest_command", "shell_command", "persistent_notification"):
    check(f"no `{banned}` in the package body", banned not in body_no_comments)
check("plain ASCII only", all(ord(c) < 128 for c in PKG_TEXT))
check("the INTENT_MAX_AGE_S of the reference is the contract's 3600 s and the template uses the same literal",
      I.INTENT_MAX_AGE_S == 3600 and PKG_TEXT.count("<= 3600") >= 1 and PKG_TEXT.count("> 3600") >= 1)
check("the status entity is always available (no availability template): a missing core reads STALE",
      "availability" not in next(e for e in ents if e["name"] == "ECCO Intent Tonight Status"))
check("the other four derived entities are unavailable, never zero, without a value",
      all("availability" in e for e in ents if e["name"] not in ("ECCO Intent Core", "ECCO Intent Tonight Status")))

# --- [2] the reference, one scenario per rule -----------------------------------------------------------------------------------------
section("[2] reference: the rules")
B = base()


def core(v, now=NOW_TS):
    return I.compute_core(v, now)


c = core(B)
check("LIVE: an OK item inside its validity is VALID at its own value, basis INTELLIGENCE_LIVE",
      c["status"] == "VALID" and c["target"] == 82.0 and c["basis"] == "INTELLIGENCE_LIVE" and c["clamped"] is False)
check("the intent is valid for 3600 s from the cycle, as a whole-second epoch", c["valid_until"] == NOW_TS - 120 + 3600 and c["gen"] == NOW_TS - 120)
check("the binding constraint of the advice is carried (DEMAND)", c["binding"] == "DEMAND")
ents_ok = I.compute_entities(B, NOW_TS)
check("HA-120 shows 82 with basis, valid_until, reserve_used and a plain summary",
      ents_ok[I.OUT["target"]]["state"] == 82.0 and ents_ok[I.OUT["target"]]["attributes"]["reserve_used"] == 40
      and ents_ok[I.OUT["target"]]["attributes"]["summary"].startswith("Intelligence suggests 82 % tonight (reserve 40, INTELLIGENCE_LIVE)"))
check("HA-121 is the window end minus the 60 minute aim buffer",
      ents_ok[I.OUT["finish"]]["state"] == (NOW + timedelta(seconds=18000 - 3600)).isoformat()
      and ents_ok[I.OUT["finish"]]["attributes"]["basis"] == "CONFIGURED_WINDOW")
check("HA-124 is the correction in use (0.62), HA-123 a window with a power", ents_ok[I.OUT["pv"]]["state"] == 0.62
      and ents_ok[I.OUT["dump"]]["state"].count(";") == 2)

stale_lg = lambda age, val=72, gen_override=None: view(B, mod(I.IN_STATUS, "STALE", **{"last_good": {
    "generated_at": gen_override or iso(-age), "values": {"charge_target": val, "pv_tomorrow": 14.0}}}), mod(
        I.IN_CHARGE, "unknown", status="WITHHELD"))
c = core(stale_lg(1000))
check("LAST_GOOD: STALE with a 1000 s old last_good target is VALID at that value, basis INTELLIGENCE_LAST_GOOD",
      c["status"] == "VALID" and c["target"] == 72.0 and c["basis"] == "INTELLIGENCE_LAST_GOOD")
check("LAST_GOOD at exactly 3600 s is still VALID", core(stale_lg(3600))["status"] == "VALID")
check("LAST_GOOD at 3601 s is STALE and has no number", core(stale_lg(3601))["status"] == "STALE" and core(stale_lg(3601))["target"] is None)
check("LAST_GOOD value out of range (120) is refused", core(stale_lg(100, 120))["status"] == "STALE")
check("LAST_GOOD with a generated_at without an offset is refused", core(stale_lg(100, gen_override="2030-01-15T00:10:00"))["status"] == "STALE")
for sysstat in ("PAUSED", "SELF_TEST_FAILED"):
    v = view(B, mod(I.IN_STATUS, sysstat, **{"last_good": {"generated_at": iso(-100), "values": {"charge_target": 72}}}),
             mod(I.IN_CHARGE, "unknown", status="WITHHELD"))
    check(f"{sysstat} never shows a number, even with a fresh last_good", core(v)["status"] == "STALE" and core(v)["target"] is None)
v = view(B, mod(I.IN_STATUS, "STARTING"), mod(I.IN_CHARGE, "unknown", status="WITHHELD"))
check("STARTING reads STARTING and has no number", core(v)["status"] == "STARTING" and core(v)["target"] is None)
v = view(B, mod(I.IN_STATUS, "BLOCKED"), mod(I.IN_CHARGE, "unknown", status="BLOCKED"))
check("a BLOCKED item reads BLOCKED and never falls back to an older number", core(v)["status"] == "BLOCKED" and core(v)["target"] is None)
v = view(B, mod(I.IN_STATUS, "NO_ADVICE"), mod(I.IN_CHARGE, "unknown", status="NO_ADVICE"))
check("NO_ADVICE reads NO_ADVICE", core(v)["status"] == "NO_ADVICE")
v = view(B, mod(I.IN_STATUS, "INSUFFICIENT_DATA"), mod(I.IN_CHARGE, "unknown", status="INSUFFICIENT_DATA"))
check("INSUFFICIENT_DATA reads NO_ADVICE", core(v)["status"] == "NO_ADVICE")
for tok in ("unknown", "unavailable", "WEIRD", ""):
    v = view(B, mod(I.IN_STATUS, tok))
    check(f"an unreadable or unknown Intelligence status {tok!r} reads STALE with no number", core(v)["status"] == "STALE" and core(v)["target"] is None)
v = view(B, mod(I.IN_CHARGE, valid_until=iso(-1)))
check("an item past its own validity is STALE (computed, expired), no number", core(v)["status"] == "STALE" and core(v)["target"] is None)
v = view(B, mod(I.IN_CHARGE, generated_at=iso(121)))
check("a generated_at more than 120 s in the future is refused (clock fault)", core(v)["target"] is None)
v = view(B, mod(I.IN_CHARGE, generated_at=iso(-3601), valid_until=iso(500)))
check("a live item older than 3600 s is refused (the intent's own bound)", core(v)["target"] is None)

v = view(B, mod(I.IN_HOLD, "held", held_by="skip_tonight,prepare_power_cut"))
c = core(v)
check("Prepare for power cut raises the intent to 100 percent, basis POWER_CUT_PREPARE, override shown",
      c["target"] == 100.0 and c["basis"] == "POWER_CUT_PREPARE" and c["status"] == "VALID" and "prepare_power_cut" in c["override"])
v = view(B, mod(I.IN_HOLD, "held", held_by="hold_battery"), mod(I.IN_STATUS, "BLOCKED"), mod(I.IN_CHARGE, "unknown", status="BLOCKED"))
check("Hold battery alone does not make a number and is shown as an override", core(v)["target"] is None and core(v)["override"] == "hold_battery")
v = view(B, mod(I.IN_HOLD, "clear", held_by="prepare_power_cut"))
check("an export-hold that does not read held is ignored whatever held_by says", core(v)["target"] == 82.0 and core(v)["override"] == "")

c = core(view(B, mod(I.IN_RESERVE, "90")))
check("the target is clamped UP to the effective reserve (82 -> 90), flagged", c["target"] == 90.0 and c["clamped"] is True)
c = core(view(B, mod(I.IN_RESERVE, "unknown")))
check("an unreadable reserve shows the target without the clamp and says so", c["target"] == 82.0 and c["reserve_used"] == "unknown")
c = core(view(B, mod(I.IN_RESERVE, "120")))
check("a reserve outside 0..100 is treated as unreadable", c["reserve_used"] == "unknown" and c["target"] == 82.0)

c = core(view(B, mod(I.IN_WINDOW_END, "unavailable")))
check("without the configured window the Intelligence window end is used (INTELLIGENCE_WINDOW)",
      c["finish_basis"] == "INTELLIGENCE_WINDOW" and c["finish"] == NOW_TS + 18000 - 3600)
c = core(view(B, mod(I.IN_AIM_BUFFER, "121")))
check("an aim buffer outside 0..120 gives no latest finish", c["finish"] is None)
c = core(view(B, mod(I.IN_AIM_BUFFER, "0")))
check("an aim buffer of 0 is a real value (finish = window end)", c["finish"] == c["window_end"])

d = core(B)["dump"]
check("Dump: an advised Saving Session gives start;end;power_w, the power from the advice rounded UP to 100 W and capped at the proven level",
      d["state"].endswith(";2400") or d["state"].endswith(";3000"), d["state"])
d = core(view(B, mod(I.IN_DUMP_PROVEN, "5000")))["dump"]
check("Dump: a higher proven level raises the cap (5000) and the advised 2400 W stays", d["power_w"] == 2400 and d["power_cap_w"] == 5000, str(d))
d = core(view(B, mod(I.IN_EVENT, "9.0", advice={"event": {"start": iso(7200), "end": iso(10800)}, "export_advised": True,
                                               "export_kwh": 9.0, "export_kw_avg": 9.0})))["dump"]
check("Dump: an advised power above the proven 3000 W is capped there", d["power_w"] == 3000)
d = core(view(B, mod(I.IN_EVENT, "2.4", advice={"event": {"start": iso(7200), "end": iso(10800)}, "export_advised": False,
                                               "export_kwh": 2.4})))["dump"]
check("Dump: export_advised false gives NONE", d["state"] == "NONE" and d["available"] is True)
d = core(view(B, mod(I.IN_STATUS, "unavailable")))["dump"]
check("Dump: unknown Intelligence status makes HA-123 unavailable (unknown is never NONE)", d["available"] is False)

p = core(B)["pv"]
check("PV: ratio 0.62 -> factor 0.62, basis FORECAST_CORRECTION_IN_USE", p["state"] == 0.62 and p["basis"] == "FORECAST_CORRECTION_IN_USE")
p = core(view(B, mod(I.IN_PV, "14", advice={"ratio": 1.3, "source": "forecast_a", "n_pairs": 7, "label": "HIGH"})))["pv"]
check("PV: a ratio above 1 is capped at 1.00 (the layer only dampens), the raw ratio shown", p["state"] == 1.0 and p["ratio"] == 1.3
      and p["basis"] == "NO_DAMPENING_NEEDED")
p = core(view(B, mod(I.IN_PV, "14", advice={"ratio": None, "source": "persistence"})))["pv"]
check("PV: no ratio (persistence) is unavailable", p["available"] is False and p["state"] is None)
p = core(view(B, mod(I.IN_PV, status="STALE")))["pv"]
check("PV: a stale item is unavailable", p["available"] is False)

# --- [3] differential: the package rendered over scenarios equals the reference ---------------------------------------------------------
section("[3] differential: the Jinja package equals the reference")
SIM = S.Sim(PKG)


def render_all(views: dict, now: int = NOW_TS):
    SIM.states = {k: {"state": v["state"], "attributes": dict(v["attributes"])} for k, v in views.items()}
    SIM.now_ts = float(now)
    return SIM.all()


def equal(a, b, tol=1e-9) -> bool:
    """Structural equality; numbers compare within `tol` (an int and a float of the same value are equal), a bool only equals a bool."""
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= tol
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(equal(a[k], b[k], tol) for k in a)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(equal(x, y, tol) for x, y in zip(a, b))
    return a == b


def diff_one(views: dict, now: int = NOW_TS):
    """None when the package equals the reference for this input; else a short description of the first difference."""
    ref_core = I.compute_core(views, now)
    ref_ent = I.compute_entities(views, now)
    v, out = render_all(views, now)
    if not equal(ref_core, v):
        keys = [k for k in ref_core if not (isinstance(v, dict) and equal(ref_core[k], v.get(k)))] if isinstance(v, dict) else ["core"]
        return f"core differs at {keys}: ref={ {k: ref_core[k] for k in keys} } sim={ {k: (v or {}).get(k) for k in keys} }"
    for eid, r in ref_ent.items():
        s = out[eid]
        if not equal(r["state"], s["state"]) or not equal(r["attributes"], s["attributes"]):
            return f"{eid}: ref={r} sim={s}"
    return None


FIXED = {
    "healthy": B,
    "stale last_good": stale_lg(1000),
    "stale last_good 3601": stale_lg(3601),
    "paused": view(B, mod(I.IN_STATUS, "PAUSED", last_good={"generated_at": iso(-100), "values": {"charge_target": 70}})),
    "power cut": view(B, mod(I.IN_HOLD, "held", held_by="prepare_power_cut")),
    "reserve 90": view(B, mod(I.IN_RESERVE, "90")),
    "no window": view(B, mod(I.IN_WINDOW_END, "unavailable")),
    "pv ratio 1.3": view(B, mod(I.IN_PV, "14", advice={"ratio": 1.3, "source": "s", "n_pairs": 3, "label": "LOW"})),
    "dump 5000": view(B, mod(I.IN_DUMP_PROVEN, "5000")),
    "generated_at 300 s ahead": view(B, mod(I.IN_CHARGE, generated_at=iso(300))),
    "last_good 300 s ahead": view(B, mod(I.IN_STATUS, "STALE", last_good={"generated_at": iso(300), "values": {"charge_target": 72}}),
                                  mod(I.IN_CHARGE, "unknown", status="WITHHELD")),
    "empty": {},
}
bad = {k: diff_one(v) for k, v in FIXED.items()}
for k, r in bad.items():
    check(f"fixed scenario '{k}': the package equals the reference", r is None, str(r))
check("no render error in the fixed scenarios", SIM.errors == [], str(SIM.errors[:2]))


def random_views(rng: random.Random) -> tuple[dict, int]:
    """One random picture. A family is chosen first so that every branch is reached often: live, last_good, other statuses, garbage."""
    v = base()
    fam = rng.choice(["live", "live", "live", "last_good", "last_good", "last_good", "status", "garbage"])
    now = NOW_TS + (0 if rng.random() < 0.7 else rng.choice([300, -300, 1800, 4000, 7000, 90000]))
    ci = v[I.IN_CHARGE]
    if fam in ("live", "garbage"):
        v[I.IN_STATUS]["state"] = rng.choice(["OK", "OK", "OK", "NO_ADVICE", "BLOCKED", "INSUFFICIENT_DATA"])
    elif fam == "last_good":
        v[I.IN_STATUS]["state"] = rng.choice(["STALE", "STALE", "STALE", "PAUSED", "SELF_TEST_FAILED"])
        ci["state"], ci["attributes"]["status"] = "unknown", "WITHHELD"
        age = rng.choice([10, 1000, 3599, 3600, 3601, 90000, -50, -500])
        # relative to `now`, so that a branch is hit whatever instant is rendered
        gen = (NOW + timedelta(seconds=now - NOW_TS - age)).isoformat()
        vals = rng.choice([{"charge_target": rng.choice([0, 5, 72, 100, 101, -1, "abc", None, "64.5"])}] * 4 + [{}, None])
        lg = rng.choice([{"generated_at": gen, "values": vals}] * 5 + [{"generated_at": rng.choice(["garbage", None, "2030-01-15T00:00:00"]),
                                                                       "values": vals}, {"generated_at": gen}, "oops", None])
        if lg is not None:
            v[I.IN_STATUS]["attributes"]["last_good"] = lg
    else:
        v[I.IN_STATUS]["state"] = rng.choice(["STARTING", "unknown", "unavailable", "WEIRD", " OK ", "OK"])
    if fam == "garbage":
        ci["state"] = rng.choice(["0", "100", "37.5", "101", "-1", "abc", "unknown", "unavailable", "nan", "inf", "", " 64 "])
        ci["attributes"]["status"] = rng.choice(["OK", "BLOCKED", "NO_ADVICE", "INSUFFICIENT_DATA", "WITHHELD", None, "ok"])
        ci["attributes"]["generated_at"] = rng.choice([iso(-120), iso(-4000), iso(60), iso(400), "x", None, "2030-01-15T00:18:00"])
        ci["attributes"]["valid_until"] = rng.choice([iso(780), iso(-5), iso(0), "x", None])
        ci["attributes"]["advice"] = rng.choice([{"binding_constraint": "RESERVE", "window": [iso(-1000), iso(9000)]},
                                                 {"binding_constraint": None}, {"window": "bad"}, {"window": [iso(0)]}, None, "oops"])
    elif fam == "live":
        ci["state"] = rng.choice(["82", "82", "30", "55", "100", "37.5"])
        ci["attributes"]["advice"] = rng.choice([{"binding_constraint": "RESERVE", "window": [iso(-1000), iso(rng.choice([9000, 18000]))]},
                                                 {"binding_constraint": "DEMAND"}, {}])
    # the owner's override: rare, so the other branches are not masked by a 100 percent target
    v[I.IN_HOLD]["state"] = rng.choice(["clear"] * 6 + ["held", "held", "unknown", "unavailable", "Held"])
    v[I.IN_HOLD]["attributes"]["held_by"] = rng.choice(["", "hold_battery", "hold_battery", "prepare_power_cut", "skip_tonight,prepare_power_cut",
                                                         " prepare_power_cut ,x", ["prepare_power_cut"], None, "skip_tonight"])
    v[I.IN_RESERVE]["state"] = rng.choice(["40", "40", "63", "90", "100", "0", "-1", "101", "unknown", "abc", "nan", "45", "50"])
    v[I.IN_WINDOW_END]["state"] = rng.choice([iso(18000), iso(18000), "unavailable", "2030-01-15T05:30:00", "x"])
    v[I.IN_AIM_BUFFER]["state"] = rng.choice(["60", "60", "0", "30", "120", "121", "-5", "abc", "unknown"])
    v[I.IN_DUMP_PROVEN]["state"] = rng.choice(["3000", "3000", "5000", "8000", "2000", "9000", "unknown"])
    ev = v[I.IN_EVENT]
    ev["attributes"]["status"] = rng.choice(["OK", "OK", "OK", "BLOCKED", "NO_ADVICE"])
    ev["attributes"]["valid_until"] = rng.choice([iso(780), iso(780), iso(-5)])
    ev["attributes"]["advice"] = rng.choice([
        {"event": {"start": iso(7200), "end": iso(10800)}, "export_advised": True, "export_kwh": rng.choice([0.0, 0.3, 2.4, 2.4, 9.0, -1, "abc", None]),
         "export_kw_avg": rng.choice([None, 0.0, 0.4, 2.4, 9.0])},
        {"event": {"start": iso(7200), "end": iso(10800)}, "export_advised": True, "export_kwh": 2.4, "export_kw_avg": 2.4},
        {"event": {"start": iso(-3000), "end": iso(600)}, "export_advised": True, "export_kwh": 1.2, "export_kw_avg": None},
        {"event": {"start": iso(-3000), "end": iso(-600)}, "export_advised": True, "export_kwh": 1.2},
        {"event": {"start": iso(7200), "end": iso(7200)}, "export_advised": True, "export_kwh": 1.2},
        {"event": {"start": "x", "end": "y"}, "export_advised": True, "export_kwh": 1.2},
        {"event": {"start": iso(7200), "end": iso(10800)}, "export_advised": False, "export_kwh": 2.4},
        {"event": {"start": iso(7200), "end": iso(10800)}, "export_advised": "true", "export_kwh": 2.4},
        {}, None])
    pv = v[I.IN_PV]
    pv["attributes"]["status"] = rng.choice(["OK", "OK", "OK", "BLOCKED", "STALE"])
    pv["attributes"]["advice"] = rng.choice([
        {"ratio": rng.choice([0.0, 0.62, 0.62, 0.999, 1.0, 1.3, 3.0, -0.2, None, "0.5", "abc"]), "source": rng.choice(["a", None, ""]),
         "n_pairs": rng.choice([0, 5, 7, None, "3", -2]), "label": rng.choice(["MEDIUM", None, "LOW"])}, {}, None])
    for k in list(v):
        if rng.random() < 0.03:
            v.pop(k)
    return v, now


rng = random.Random(20301215)
N = 900
fails = []
for i in range(N):
    views, now = random_views(rng)
    r = diff_one(views, now)
    if r is not None:
        fails.append((i, r))
check(f"{N} seeded random scenarios: the package equals the reference for every one", not fails, str(fails[:2]))
check("no render error in any scenario", SIM.errors == [], str(SIM.errors[:2]))
tally = {"VALID": 0, "STALE": 0, "BLOCKED": 0, "NO_ADVICE": 0, "STARTING": 0}
rng = random.Random(20301215)
dump_nonnone = pv_avail = clamped = cut = lastgood = 0
for i in range(N):
    views, now = random_views(rng)
    c = I.compute_core(views, now)
    tally[c["status"]] += 1
    dump_nonnone += c["dump"]["state"] != "NONE"
    pv_avail += c["pv"]["available"]
    clamped += bool(c["clamped"])
    cut += c["basis"] == "POWER_CUT_PREPARE"
    lastgood += c["basis"] == "INTELLIGENCE_LAST_GOOD"
check("the random grid reaches every status token and every branch (it is not vacuous)",
      all(n > 0 for n in tally.values()) and dump_nonnone > 0 and pv_avail > 0 and clamped > 0 and cut > 0 and lastgood > 0,
      f"{tally} dump={dump_nonnone} pv={pv_avail} clamped={clamped} cut={cut} lastgood={lastgood}")

# --- [4] fail closed ---------------------------------------------------------------------------------------------------------------
section("[4] fail closed")
SIM.states = {}
SIM.now_ts = float(NOW_TS)
v, out = SIM.all()
check("with no input at all: STALE, nothing numeric, HA-123 unavailable", out[I.OUT["status"]]["state"] == "STALE" and out[I.OUT["target"]]["state"] is None
      and out[I.OUT["finish"]]["state"] is None and out[I.OUT["dump"]]["state"] is None and out[I.OUT["pv"]]["state"] is None)
SIM.states = {"sensor.ecco_intent_core": {"state": "ok", "attributes": {"v": "garbage"}}}
out = {eid: SIM.entity(eid) for eid in SIM.entities if eid != "sensor.ecco_intent_core"}
check("an unreadable core reads STALE and every other entity unavailable", out[I.OUT["status"]]["state"] == "STALE"
      and all(out[e]["state"] is None for e in (I.OUT["target"], I.OUT["finish"], I.OUT["dump"], I.OUT["pv"])))
SIM.states = {"sensor.ecco_intent_core": {"state": "ok", "attributes": {"v": {"status": "VALID", "target": 150.0}}}}
check("a core that carries an out-of-range target is unavailable at HA-120", SIM.entity(I.OUT["target"])["state"] is None)
SIM.states = {"sensor.ecco_intent_core": {"state": "ok", "attributes": {"v": {"status": "NEW_TOKEN"}}}}
check("an unknown status token of the core reads STALE (most restrictive)", SIM.entity(I.OUT["status"])["state"] == "STALE")
check("no render error while failing closed", SIM.errors == [], str(SIM.errors[:2]))

# --- [5] neighbours ----------------------------------------------------------------------------------------------------------------
section("[5] neighbours: the ids it reads, nothing it writes, the site render")
need = {I.IN_STATUS: ac.ENTITY_IDS["status"], I.IN_CHARGE: ac.ENTITY_IDS["charge_target"], I.IN_EVENT: ac.ENTITY_IDS["export_event"],
        I.IN_PV: ac.ENTITY_IDS["pv_tomorrow"]}
check("the reference reads exactly the contract's advisory entity ids (ecco-intel-entities/1)", all(k == v for k, v in need.items()))
check("every entity the package reads is written in the package text exactly as the reference names it",
      all(e in PKG_TEXT for e in I.READS))
read_ids = sorted(set(re.findall(r"(?:sensor|input_number)\.[a-z0-9_]+", body_no_comments)) - eids)
check("the package reads only the reference's READS (nothing else, no dongle entity)", set(read_ids) == set(I.READS), str(set(read_ids) ^ set(I.READS)))
sys.path.insert(0, str(ROOT / "tools"))
import ecco_site_render as R  # noqa: E402
site = R.parse_site({"schema": R.SCHEMA, "device_slug": "test_dev"})
rendered, report = R.render_text("home-assistant/packages/ecco_intent.yaml", PKG_TEXT, site, ())
check("the site render (T-024) renders the package with a test slug without error and unchanged (it holds no dongle id)", rendered == PKG_TEXT)

# --- [6] mutation -------------------------------------------------------------------------------------------------------------------
section("[6] mutation: each mutant of the package is caught by the differential check")
mut_rng = random.Random(7)
MUT_VIEWS = [random_views(mut_rng) for _ in range(160)] + [(v, NOW_TS) for v in FIXED.values()]
MUTANTS = [
    ("last_good bound 3600 -> 7200", "(n - lgg) <= 3600", "(n - lgg) <= 7200"),
    ("live bound 3600 -> 7200", "(n - ns.gen) > 3600", "(n - ns.gen) > 7200"),
    ("clock ahead 120 -> 600", "(g - n) <= 120 -%}", "(g - n) <= 600 -%}"),
    ("power cut ignored", "{%- set cut = 'prepare_power_cut' in held -%}", "{%- set cut = false -%}"),
    ("no reserve clamp", "{%- if reserve is not none and t.v < reserve -%}", "{%- if false -%}"),
    ("PV factor not capped", "([1.0, ([0.0, ratio] | max)] | min) | round(2)", "ratio | round(2)"),
    ("PAUSED may use last_good", "{%- elif sys == 'STALE' -%}", "{%- elif sys in ['STALE', 'PAUSED'] -%}"),
    ("dump power not capped", "[cap, (((want / 100.0) - 0.000000001) | round(0, 'ceil')) * 100.0] | min", "(((want / 100.0) - 0.000000001) | round(0, 'ceil')) * 100.0"),
    ("aim buffer unchecked", "bf >= 0 and bf <= 120", "bf >= 0 and bf <= 1200"),
    ("unavailable status counts as NONE for the dump", "(sys | lower) not in ['unknown', 'unavailable', 'none', '']", "true"),
]
for label, old, new in MUTANTS:
    if PKG_TEXT.count(old) != 1:
        check(f"mutant applies exactly once: {label}", False, f"{PKG_TEXT.count(old)} occurrences")
        continue
    with tempfile.TemporaryDirectory() as td:          # TEMP is outside every git tree (the suite never writes into the repository)
        mp = Path(td) / "mutant.yaml"
        mp.write_text(PKG_TEXT.replace(old, new), encoding="utf-8")
        ms = S.Sim(mp)
    caught = False
    for views, now in MUT_VIEWS:
        ms.states = {k: {"state": x["state"], "attributes": dict(x["attributes"])} for k, x in views.items()}
        ms.now_ts = float(now)
        v, out = ms.all()
        ref = I.compute_core(views, now)
        if not equal(ref, v):
            caught = True
            break
    caught = caught or bool(ms.errors)
    check(f"mutant caught: {label}", caught)

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED:")
    for f in FAILURES:
        print(f"  - {f}")
    sys.exit(1)
print("all checks passed")
