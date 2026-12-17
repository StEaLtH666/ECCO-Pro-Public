"""suite_scripts: SERVICE CALLS through the real script integration (lane H2, item 1).

Every script of the packages is called with valid and with invalid inputs through Home Assistant's own script service (a blocking call: it returns when the
run has ended) on a loaded instance with the simulated dongle, and what really happened is read back: the result text helper, the helpers written, the
persistent notice, and (for the guarded starts and the recovery scripts) what the SIMULATED dongle was asked to do. Each outcome is compared with the
OFFLINE Python model of the same script (home-assistant/tests/_*_sim.py and its test suite): the case tables below are copied from those suites, with the
source named in the check. A disagreement is a DEFECT either in the model or in the package.

Sections (--only): reserve, plan, fp, dump, gentle, recovery, schedule, fallback, tou, misc, inventory (the static list of scripts against the packages).
Evidence class of everything: SIMULATED.
"""
from __future__ import annotations

import json
import re
import time

from .lab import Lab, dz
from .scriptlib import Sx, STAMP

NAME = "scripts"
BUILD = {"clock": "2026-12-15T02:30:00+00:00", "seed": "permissive_cfe3643"}
SECTIONS = ["inventory", "reserve", "plan", "fp", "dump", "gentle", "recovery", "schedule", "misc", "ids", "fallback", "fpreduce", "editor"]

HELPER, PLAN_EFF = "input_number.ecco_minimum_reserve_soc", "sensor.ecco_plan_effective_reserve"
RESULT, FLAG, NOTE = "input_text.ecco_reserve_set_result", "input_boolean.ecco_defaults_initialized", "ecco_reserve_set_refused"
CUT_R, CUT_E, CUT_D = ("input_number.ecco_plan_override_prepare_power_cut_reserve", "input_number.ecco_plan_override_prepare_power_cut_expires_epoch",
                       "input_datetime.ecco_plan_override_prepare_power_cut_expires")


def s_inventory(x: Sx) -> None:
    """Every script the packages declare exists in the real instance as an entity of the same key, with the declared mode and fields (the model checks this statically; here Home Assistant answers)."""
    x.rec.section("0 the scripts of the packages exist in the real script integration, with their modes and fields")
    import yaml

    pk = x.lab.cfg / "packages"

    class L(yaml.SafeLoader):
        pass

    for tag in ("!secret", "!include", "!env_var", "!input"):
        L.add_constructor(tag, lambda l, n: "<%s>" % n.value)
    declared = {}
    for f in sorted(pk.glob("*.yaml")):
        d = yaml.load(f.read_text(encoding="utf-8"), Loader=L) or {}
        for k, v in (d.get("script") or {}).items():
            declared[k] = (f.name, (v or {}).get("mode", "single"), sorted(((v or {}).get("fields") or {}).keys()))
    sts = x.lab.states()
    missing = [k for k in declared if f"script.{k}" not in sts]
    x.rec.check("inv.all", f"all {len(declared)} scripts of the packages are script entities of the running instance", not missing, missing)
    bad_mode = [k for k, (_f, mode, _fl) in declared.items() if f"script.{k}" in sts and (sts[f"script.{k}"]["attributes"].get("mode") or "single") != mode]
    x.rec.check("inv.mode", "each entity's mode is the declared mode", not bad_mode, bad_mode)
    services = x.lab.ha.ws({"type": "get_services"}).get("result", {}).get("script", {})
    nofields = [k for k, (_f, _m, fl) in declared.items() if k in services and sorted((services[k].get("fields") or {}).keys()) != fl]
    x.rec.check("inv.fields", "each script service carries exactly its declared fields", not nofields, nofields)
    x.rec.note(f"{len(declared)} scripts declared: " + ", ".join(sorted(declared)))


# ---------------------------------------------------------------------------------------------------------------------------------------
def _reserve_world(x: Sx, owner: int, cut: int | None, flag: str = "on") -> None:
    lab = x.lab
    x.reset_world()
    lab.set_helper(FLAG, flag)
    lab.set_helper(HELPER, owner)
    lab.try_call("input_text", "set_value", {"entity_id": RESULT, "value": ""})
    lab.try_call("persistent_notification", "dismiss", {"notification_id": NOTE})
    if cut:
        exp = lab.utcnow().replace(microsecond=0)
        epoch = exp.timestamp() + 7200
        lab.set_helper(CUT_R, cut)
        lab.set_helper(CUT_E, epoch)
        local = lab.tpl("{{ (now() + timedelta(minutes=120)).strftime('%Y-%m-%d %H:%M:%S') }}")
        lab.set_helper(CUT_D, local)
    else:
        lab.set_helper(CUT_R, 10)
        lab.set_helper(CUT_E, 0)
        lab.set_helper(CUT_D, "2026-12-14 00:00:00")
    lab.wait_for(lambda: float(lab.state(PLAN_EFF) or -1) == float(max(owner, cut or 0)), 8)


def _judge(x: Sx, cid: str, label: str, res: str, kind: str, after: float, notified: bool, extra: str = "", before: float = 5.0) -> None:
    lab = x.lab
    pat = {"OK": rf"^OK {STAMP} - your reserve is now \d+ percent \(it was \d+\)\. ", "NOCHANGE": rf"^OK {STAMP} - NO CHANGE: your reserve already is \d+ percent; nothing was written$"}.get(kind, rf"^REFUSED (?:{kind}) {STAMP} - ")
    got_after = float(lab.state(HELPER) or -99)
    wrote = abs(got_after - before) > 1e-9
    want_write = kind == "OK"
    problems = []
    if not re.match(pat, res) or len(res) > 255 or (kind == "OK" and not res.endswith("Nothing was written to the inverter or the dongle.")):
        problems.append(f"result {res!r}")
    if abs(got_after - after) > 1e-9:
        problems.append(f"the helper reads {got_after}, wanted {after}")
    if (NOTE in lab.persistent()) != notified:
        problems.append(f"notice present {NOTE in lab.persistent()}, wanted {notified}")
    if wrote != want_write and not (kind == "OK" and abs(after - before) < 1e-9):
        problems.append(f"helper changed {wrote}, wanted {want_write}")
    if extra and extra not in res:
        problems.append(f"result lacks {extra!r}")
    if kind == "OK" and "lower" in res.lower():
        problems.append("an OK text says lower")
    x.rec.check(cid, label, not problems, problems or res[:120], "oracle: test_ecco_reserve_control.py")


def s_reserve(x: Sx) -> None:
    lab, rec = x.lab, x.rec
    rec.section("1 script.ecco_reserve_set against test_ecco_reserve_control.py (tables sc_table, sc_values, sc_unreadable)")
    cases = [
        ("a raise needs no confirm", 5, None, dict(value=10), "OK", 10, False, "The plan reserve is now 10 percent."),
        ("a raise with confirm false", 5, None, dict(value=6, confirm=False), "OK", 6, False, ""),
        ("a raise to the maximum", 5, None, dict(value=80), "OK", 80, False, "The plan reserve is now 80 percent."),
        ("the same value is NO CHANGE and writes nothing", 5, None, dict(value=5), "NOCHANGE", 5, False, ""),
        ("lowering to 0 asks to confirm", 5, None, dict(value=0), "CONFIRM_NEEDED", 5, False, "nothing was written"),
        ("a lowering asks to confirm", 5, None, dict(value=3), "CONFIRM_NEEDED", 5, False, "call again with confirm true"),
        ("a lowering with confirm false asks", 5, None, dict(value=3, confirm=False), "CONFIRM_NEEDED", 5, False, ""),
        ("a lowering with confirm true is written", 5, None, dict(value=3, confirm=True), "OK", 3, False, "(it was 5)"),
        ("lowering to 0 with confirm", 5, None, dict(value=0, confirm=True), "OK", 0, False, "The plan reserve is now 0 percent."),
        ("lowering by one from the maximum asks", 80, None, dict(value=79), "CONFIRM_NEEDED", 80, False, "your reserve 80 -> 79 is a lowering"),
        ("lowering from the maximum with confirm", 80, None, dict(value=40, confirm=True), "OK", 40, False, "(it was 80)"),
        ("raising from zero by one", 0, None, dict(value=1), "OK", 1, False, ""),
        ("zero over zero is NO CHANGE", 0, None, dict(value=0), "NOCHANGE", 0, False, ""),
        ("a power cut reserve: raising the owner's value below it asks", 5, 80, dict(value=20), "CONFIRM_NEEDED", 5, False,
         "your reserve 5 -> 20 is below the effective reserve 80: nothing was written; call again with confirm true to set your own reserve to 20 (the plan keeps 80 until the power-cut reserve ends)"),
        ("a power cut reserve: the same raise with confirm is written; the OK text says the plan keeps 80", 5, 80, dict(value=20, confirm=True), "OK", 20, False,
         "The plan keeps using 80 percent until the Prepare for power cut reserve ends: your reserve 5 -> 20 does not change that."),
        ("a power cut reserve: a raise to one below its value still asks", 40, 80, dict(value=79), "CONFIRM_NEEDED", 40, False, "your reserve 40 -> 79 is below the effective reserve 80"),
        ("a power cut reserve: lowering without confirm asks and says what the plan keeps", 40, 80, dict(value=20), "CONFIRM_NEEDED", 40, False,
         "your reserve 40 -> 20 is a lowering; the plan keeps 80 until the power-cut reserve ends; nothing was written; call again with confirm true to lower it"),
        ("a power cut reserve: lowering with confirm is allowed and does not lower the plan reserve", 40, 80, dict(value=20, confirm=True), "OK", 20, False,
         "The plan keeps using 80 percent until the Prepare for power cut reserve ends: your reserve 40 -> 20 does not change that."),
        ("a power cut reserve of 100: the same raise asks, with the longest text", 5, 100, dict(value=20), "CONFIRM_NEEDED", 5, False, "(the plan keeps 100 until the power-cut reserve ends)"),
        ("a power cut reserve: the same value as the owner's is NO CHANGE", 5, 80, dict(value=5), "NOCHANGE", 5, False, ""),
        ("a power cut reserve: raising to its own value needs no confirm", 5, 80, dict(value=80), "OK", 80, False, "The plan reserve is now 80 percent."),
        ("a power cut reserve below the owner's own does not count", 50, 40, dict(value=45), "CONFIRM_NEEDED", 50, False, "your reserve 50 -> 45 is a lowering; nothing was written"),
    ]
    for i, (label, owner, cut, fields, kind, after, notified, phrase) in enumerate(cases):
        _reserve_world(x, owner, cut)
        r = lab.run_script("ecco_reserve_set", fields)
        time.sleep(0.4)
        _judge(x, f"res.table{i + 1:02d}", label + ("" if r.ok else f" [service call refused: {r.error[:80]}]"), lab.state(RESULT) or "", kind, after, notified, phrase, before=owner)
    refused = [(None, "NOT_A_NUMBER"), ("", "NOT_A_NUMBER"), (" ", "NOT_A_NUMBER"), ("abc", "NOT_A_NUMBER"), ("7x", "NOT_A_NUMBER"), ("nan", "NOT_A_NUMBER"), (True, "NOT_A_NUMBER"), (False, "NOT_A_NUMBER"),
               ([], "NOT_A_NUMBER"), ([7], "NOT_A_NUMBER"), ({}, "NOT_A_NUMBER"), ("inf", "OUT_OF_RANGE"), (-1, "OUT_OF_RANGE"), ("-1", "OUT_OF_RANGE"), (81, "OUT_OF_RANGE"), ("81", "OUT_OF_RANGE"), (100, "OUT_OF_RANGE"),
               (1000, "OUT_OF_RANGE"), (80.5, "OUT_OF_RANGE"), (-0.5, "OUT_OF_RANGE"), (5.5, "NOT_WHOLE"), ("5.5", "NOT_WHOLE"), (0.5, "NOT_WHOLE"), (79.9, "NOT_WHOLE"), (6.0000001, "NOT_WHOLE")]
    bad = []
    for v, code in refused:
        _reserve_world(x, 5, None)
        lab.run_script("ecco_reserve_set", {"value": v, "confirm": True})
        res = lab.state(RESULT) or ""
        ok = bool(re.match(rf"^REFUSED {code} {STAMP} - ", res)) and abs(float(lab.state(HELPER)) - 5) < 1e-9 and NOTE in lab.persistent()
        if not ok:
            bad.append((v, res[:70]))
    rec.check("res.values.refused", f"{len(refused)} refused values (not a number, out of range, not whole) write nothing and raise the notice", not bad, bad, "oracle: sc_values")
    _reserve_world(x, 5, None)
    lab.run_script("ecco_reserve_set", {})
    rec.check("res.values.missing", "no value field at all: NOT_A_NUMBER", bool(re.match(rf"^REFUSED NOT_A_NUMBER {STAMP} - ", lab.state(RESULT) or "")), lab.state(RESULT))
    bad = []
    for v, want in [("7", 7), (7.0, 7), (" 8 ", 8), ("1e1", 10), ("+9", 9), (80, 80), ("80", 80), (6, 6)]:
        _reserve_world(x, 5, None)
        lab.run_script("ecco_reserve_set", {"value": v})
        res = lab.state(RESULT) or ""
        if not (res.startswith("OK ") and abs(float(lab.state(HELPER)) - want) < 1e-9):
            bad.append((v, res[:60], lab.state(HELPER)))
    rec.check("res.values.accepted", "accepted spellings of a raise (7, 7.0, ' 8 ', 1e1, +9, 80, '80', 6) are written as the number", not bad, bad, "oracle: sc_values")
    bad = []
    for cflag, kind, after in [(True, "OK", 3), (False, "CONFIRM_NEEDED", 5), (None, "CONFIRM_NEEDED", 5), ("true", "CONFIRM_NEEDED", 5), ("True", "CONFIRM_NEEDED", 5), (1, "CONFIRM_NEEDED", 5),
                               ("yes", "CONFIRM_NEEDED", 5), ("on", "CONFIRM_NEEDED", 5), ([], "CONFIRM_NEEDED", 5), ({}, "CONFIRM_NEEDED", 5), ("", "CONFIRM_NEEDED", 5), ("MISSING", "CONFIRM_NEEDED", 5)]:
        _reserve_world(x, 5, None)
        fields = {"value": 3} if cflag == "MISSING" else {"value": 3, "confirm": cflag}
        lab.run_script("ecco_reserve_set", fields)
        res = lab.state(RESULT) or ""
        ok = (res.startswith("OK ") if kind == "OK" else res.startswith("REFUSED CONFIRM_NEEDED")) and abs(float(lab.state(HELPER)) - after) < 1e-9
        if not ok:
            bad.append((cflag, res[:60], lab.state(HELPER)))
    rec.check("res.values.confirm", "only the boolean true confirms a lowering (the text true, True, 1, yes, on, empty, a list, a mapping and a missing field do not)", not bad, bad, "oracle: sc_values")
    bad = []
    for junk in (None, "unavailable", "unknown", "", "abc", "nan", "inf", "-1", "101"):
        _reserve_world(x, 5, None)
        lab.set_raw(HELPER, "unavailable" if junk is None else junk)
        lab.run_script("ecco_reserve_set", {"value": 10, "confirm": True})
        res = lab.state(RESULT) or ""
        if not (re.match(rf"^REFUSED HELPER_UNREADABLE {STAMP} - ", res) and NOTE in lab.persistent()):
            bad.append((junk, res[:60]))
    rec.check("res.helper.unreadable", "the reserve helper reading unavailable, unknown, empty, text, nan, inf, -1 or 101: HELPER_UNREADABLE, nothing written, one notice", not bad, bad, "oracle: sc_unreadable")
    bad = []
    for junk in ("unavailable", "unknown", "", "abc", "nan", "inf", "-1", "101"):
        _reserve_world(x, 5, None)
        lab.set_raw(PLAN_EFF, junk)
        lab.run_script("ecco_reserve_set", {"value": 3, "confirm": True})
        res = lab.state(RESULT) or ""
        if not (re.match(rf"^REFUSED RESERVE_UNREADABLE {STAMP} - ", res) and abs(float(lab.state(HELPER)) - 5) < 1e-9):
            bad.append(("lowering", junk, res[:60]))
        _reserve_world(x, 5, None)
        lab.set_raw(PLAN_EFF, junk)
        lab.run_script("ecco_reserve_set", {"value": 10})
        res = lab.state(RESULT) or ""
        if not (res.startswith("OK ") and abs(float(lab.state(HELPER)) - 10) < 1e-9):          # the text may say the plan reserve is now readable again: the helper write re-renders the template, so a raw lever cannot hold through it
            bad.append(("raise", junk, res[:90]))
        _reserve_world(x, 5, None)
        lab.set_raw(PLAN_EFF, junk)
        lab.run_script("ecco_reserve_set", {"value": 5})
        if "NO CHANGE" not in (lab.state(RESULT) or ""):
            bad.append(("same", junk, (lab.state(RESULT) or "")[:60]))
    rec.check("res.plan.unreadable", "the plan reserve unreadable: a lowering is refused (RESERVE_UNREADABLE, confirm or not), a raise is written (the sentence about an unreadable plan reserve cannot be held: the helper write re-renders the sensor), the same value is NO CHANGE", not bad, bad, "oracle: sc_unreadable")
    for flag in ("off", "unknown", "unavailable"):
        _reserve_world(x, 5, None, flag=flag if flag == "off" else "on")
        if flag != "off":
            lab.set_raw(FLAG, flag)
        lab.run_script("ecco_reserve_set", {"value": 10})
        res = lab.state(RESULT) or ""
        rec.check(f"res.flag.{flag}", f"the first-run flag {flag}: DEFAULTS_PENDING, nothing written", bool(re.match(rf"^REFUSED DEFAULTS_PENDING {STAMP} - ", res)) and abs(float(lab.state(HELPER)) - 5) < 1e-9, res[:80], "oracle: header, DEFAULTS_PENDING")
    # the helper's own range: a narrowed helper refuses what it would refuse itself
    _reserve_world(x, 5, None)
    x.reset_world()


def run(lab: Lab, rec, only: list[str] | None = None) -> None:
    from . import suite_scripts_more as more
    from . import suite_scripts_r2 as r2

    x = Sx(lab, rec)
    for name in (only or SECTIONS):
        fn = globals().get("s_" + name) or getattr(more, "s_" + name, None) or getattr(r2, "s_" + name, None)
        if fn is None:
            rec.note(f"section {name} is not built yet")
            continue
        fn(x)
