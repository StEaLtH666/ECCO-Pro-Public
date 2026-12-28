"""Offline suite for the automatic path evidence package (home-assistant/packages/ecco_auto_evidence.yaml): work item A2, gates G02 and G24.

The package keeps the RUN RECORD and the EVIDENCE STATE of Free Power and Dump to Grid, tied to the dongle's firmware, the proven power and (Dump) the export figure. It only records and
reports. This suite runs the REAL package YAML on the FPS1 interpreter (_ha_script_sim.py, unchanged; test_ecco_auto_support.py adds nothing to it):

  [0] static     shape, the only services, the only helpers written, no `initial`, ASCII / LF, every dongle entity read exists in the firmware, the site render
  [1] fresh      a fresh install reads NONE for both functions, power 0, in plain words; earlier runs do not count (nothing is seeded)
  [2] raise      only the owner's own user can raise the record; every other caller, every missing field and every unreadable input is refused with the record unchanged
  [3] ties       the proof is tied to the firmware (a flash makes it STALE_FIRMWARE), the power (the proven power sensor) and the Dump export figure (higher or lower makes it FIGURE_CHANGED);
                 nothing is written when the live reading comes back; a restored backup on other firmware is stale
  [4] runs       clean days count once per calendar day and only for a usable record within the proven power; a run that is not clean resets them and pauses; only the owner clears a pause;
                 a restart, a reload and the clock never clear it; the record can be lowered to NONE by anyone but never raised by an automation
  [5] mutation   in-memory mutants of the package, each caught

Test-only. No Home Assistant, no network, no hardware. I/O: reads repo files.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_ecco_auto_support as T  # noqa: E402
from test_ecco_auto_support import ROOT, OWNER, OTHER, S, call, new_world, run, seed_dongle, walk  # noqa: E402


FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))

import ecco_site_render as render  # noqa: E402

PKG_REL = "home-assistant/packages/ecco_auto_evidence.yaml"
TEXT, PKG = T.load_pkg("ecco_auto_evidence.yaml")
RAW = (ROOT / PKG_REL).read_bytes()
FW_TEXT = (ROOT / "firmware" / "ecco_clock_dongle_stage3_4_free_power.yaml").read_text(encoding="utf-8")

EV = {"free_power": "sensor.ecco_auto_evidence_free_power", "dump": "sensor.ecco_auto_evidence_dump"}
PW = {"free_power": "sensor.ecco_auto_evidence_power_free_power", "dump": "sensor.ecco_auto_evidence_power_dump"}
NOTE = {"free_power": "sensor.ecco_auto_evidence_note_free_power", "dump": "sensor.ecco_auto_evidence_note_dump"}
RESULT = "input_text.ecco_auto_ev_result"
OWNER_ID = "input_text.ecco_auto_owner_user_id"
BUILD = "sensor.ecco_clock_dongle_ecco_build_identity"
MAXEXP = "number.ecco_clock_dongle_dump_to_grid_max_grid_export"
BUILD_A = "ecco-r1 build A; profile deye-8k; ESPHome 2026.8.2; config 0x1111aaaa"
BUILD_B = "ecco-r1 build B; profile deye-8k; ESPHome 2026.8.2; config 0x2222bbbb"


def lvl(fn):
    return f"input_text.ecco_auto_ev_{fn}_level"


def days(fn):
    return f"input_number.ecco_auto_ev_{fn}_clean_days"


def paused(fn):
    return f"input_boolean.ecco_auto_ev_{fn}_paused"


def world(pkg: dict | None = None, owner: str | None = OWNER, build: str = BUILD_A, export: str = "3000.0"):
    w, ha = new_world([pkg if pkg is not None else PKG])
    seed_dongle(w, build, export)
    if owner is not None:
        w.set(OWNER_ID, owner)
    ha.start()
    return w, ha


def proof(ha, w, fn="free_power", level="SUPERVISED", power=3000, user=OWNER, confirm=True, **extra):
    return call(ha, w, "ecco_auto_ev_record_proof", user=user, function=fn, level=level, power_w=power, confirm=confirm, **extra)


def run_rec(ha, w, fn="free_power", origin="OWNER", verdict="CLEAN", power=3000):
    return call(ha, w, "ecco_auto_ev_record_run", user=None, function=fn, origin=origin, verdict=verdict, power_w=power)


def next_day(w):
    run(w, 24 * 3600)


# ===========================================================================================================================
print("[0] static")
check("top-level keys are exactly the helpers, the template sensors and the scripts", set(PKG) == {"input_text", "input_number", "input_boolean", "input_datetime", "template", "script"}, str(sorted(PKG)))
SERVICES = sorted({n["action"] for n in walk(PKG) if isinstance(n, dict) and "action" in n})
check("the only services are the helper writes (text, number, datetime, boolean on and off)",
      SERVICES == ["input_boolean.turn_off", "input_boolean.turn_on", "input_datetime.set_datetime", "input_number.set_value", "input_text.set_value"], str(SERVICES))
targets = sorted({n["target"]["entity_id"] for n in walk(PKG) if isinstance(n, dict) and "action" in n and "target" in n})
check("every service writes only this package's own helpers (input_*.ecco_auto_ev_ ...)", all(re.fullmatch(r"input_(text|number|datetime|boolean)\.ecco_auto_ev_[a-z_{} ]+", t) for t in targets), str(targets))
low = re.sub(r"(?m)^\s*#.*$", "", TEXT).lower()
bad = [t for t in ("button.press", "switch.", "select.select_option", "esphome.", "script.turn_on", "script.ecco_", "homeassistant.", "persistent_notification", "start_free_power", "start_dump", "schedule_armed") if t in low]
if re.search(r"(?<![a-z_])number\.set_value", low):
    bad.append("number.set_value on a dongle number")
check("no button, dongle number, switch, ESPHome call, script call, notification or schedule helper anywhere outside comments", not bad, str(bad))
check("no helper carries `initial` (a fresh install reads NONE; nothing is seeded)", not any(isinstance(n, dict) and "initial" in n for n in walk(PKG)))
check("ASCII only, LF only, no tab, no IP address", all(b < 128 for b in RAW) and b"\r" not in RAW and b"\t" not in RAW and not re.search(rb"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", RAW))
for need in ("NOT INSTALLED, NOT LIVE-PROVEN", "earlier runs", "DO NOT COUNT", "NONE", "context.user_id", "RECALLED", "known limit", "never presses a button"):
    check(f"the header states: {need!r}", need.lower() in TEXT.lower())
for name in ("ECCO Build Identity", "Dump to Grid Max Grid Export"):
    check(f"the dongle entity '{name}' exists as an entity name of the firmware", re.search(r'name: "' + re.escape(name) + '"', FW_TEXT) is not None)
check("the proof scripts read the build identity of the dongle, not a typed value (no field named firmware)", "firmware:" not in {k for sc in PKG["script"].values() for k in sc.get("fields", {})})
try:
    rendered, counts = render.render_text(PKG_REL, TEXT, render.parse_site({"schema": "ecco-site/1", "device_slug": "site_dongle"}), render.firmware_actions(ROOT))
    check("the site renderer accepts the package and renames every dongle entity (T-024)", "ecco_clock_dongle" not in rendered and counts.get("entity", 0) >= 2, str(counts))
except render.RenderError as exc:
    check("the site renderer accepts the package (T-024)", False, str(exc))
check("the three scripts exist", set(PKG["script"]) == {"ecco_auto_ev_record_proof", "ecco_auto_ev_record_run", "ecco_auto_ev_clear_pause"})

# ===========================================================================================================================
print("[1] a fresh install")
w, ha = world(owner=None)
for fn in EV:
    check(f"{fn}: reads NONE on a fresh install, power 0, and says in words that earlier runs do not count", w.state(EV[fn]) == "NONE" and w.state(PW[fn]) == "0" and "do not count" in w.state(NOTE[fn]), f"{w.state(EV[fn])} {w.state(PW[fn])} {w.state(NOTE[fn])}")
w2, ha2 = world(owner=None)
w2.set(EV["dump"], "SUPERVISED")  # a stray write to the sensor does not change a template sensor: it is rendered from the helpers
check("a template sensor cannot be seeded by writing its state", w2.state(EV["dump"]) == "NONE")
for junk in ("", "unknown", "unavailable", "BANANA", "supervised", "left_alone", "LEFT ALONE"):
    w3, ha3 = world()
    w3.set(lvl("free_power"), junk)
    w3.set("input_number.ecco_auto_ev_free_power_power_w", "3000.0")
    w3.set("input_text.ecco_auto_ev_free_power_firmware", BUILD_A)
    check(f"a level of {junk!r} is NONE, never proven", w3.state(EV["free_power"]) == "NONE", w3.state(EV["free_power"]))

# ===========================================================================================================================
print("[2] raising the record")
for fn in ("free_power", "dump"):
    w, ha = world()
    proof(ha, w, fn, power=3000)
    ok = (w.state(EV[fn]) == "SUPERVISED" and w.state(PW[fn]) == "3000" and w.state(f"input_text.ecco_auto_ev_{fn}_firmware") == BUILD_A
          and w.state(days(fn)) == "0.0" and w.state(RESULT).startswith("OK"))
    check(f"{fn}: the owner's own call raises NONE to SUPERVISED, reads the firmware from the live sensor, keeps the power", ok, f"{w.state(EV[fn])} {w.state(PW[fn])} {w.state(RESULT)}")
w, ha = world()
proof(ha, w, "dump", power=2500)
check("dump: the export figure is read from the dongle (3000 W), not typed", w.state("input_number.ecco_auto_ev_dump_export_w") == "3000.0", w.state("input_number.ecco_auto_ev_dump_export_w"))
refusals = [
    ("an automation (no user in the context)", dict(user=None), "NOT_OWNER"),
    ("another user (the tool account)", dict(user=OTHER), "NOT_OWNER"),
    ("an empty user", dict(user=""), "NOT_OWNER"),
    ("no confirm", dict(confirm=False), "CONFIRM_NEEDED"),
    ("confirm as the text no", dict(confirm="no"), "CONFIRM_NEEDED"),
    ("a power of 0", dict(power=0), "POWER_INVALID"),
    ("a negative power", dict(power=-500), "POWER_INVALID"),
    ("a power that is not a number", dict(power="lots"), "POWER_INVALID"),
    ("a power above any inverter (40000)", dict(power=40000), "POWER_INVALID"),
    ("an unknown level", dict(level="SUPER"), "BAD_LEVEL"),
    ("an empty level", dict(level=""), "BAD_LEVEL"),
    ("an unknown function", dict(fn="gentle"), "BAD_FUNCTION"),
]
for label, kw, code in refusals:
    for fn in ("free_power", "dump"):
        w, ha = world()
        kw2 = dict(kw)
        if "fn" not in kw2:
            kw2["fn"] = fn
        proof(ha, w, **kw2)
        check(f"{fn if 'fn' not in kw else 'gentle'}: {label} is refused as {code} and nothing is written",
              w.state(RESULT).startswith(f"REFUSED {code}") and w.state(lvl(fn)) in ("unknown", "") and w.state(EV[fn]) == "NONE", w.state(RESULT))
w, ha = world(owner=None)
proof(ha, w)
check("with no owner id set, even a call that carries a user is refused (fail closed)", w.state(RESULT).startswith("REFUSED NOT_OWNER") and w.state(EV["free_power"]) == "NONE", w.state(RESULT))
w, ha = world(owner="unknown")
proof(ha, w, user="unknown")
check("an owner id of 'unknown' is not an owner", w.state(RESULT).startswith("REFUSED NOT_OWNER"), w.state(RESULT))
w, ha = world(owner="")
proof(ha, w, user="")
check("an empty owner id with an empty caller is not an owner either", w.state(RESULT).startswith("REFUSED NOT_OWNER") and w.state(EV["free_power"]) == "NONE", w.state(RESULT))
for what, setter in (("the build identity is unavailable", lambda w: w.set(BUILD, "unavailable")), ("the build identity is empty", lambda w: w.set(BUILD, "")),
                     ("the build identity is unknown", lambda w: w.set(BUILD, "unknown"))):
    w, ha = world()
    setter(w)
    proof(ha, w)
    check(f"{what}: refused as BUILD_IDENTITY_UNREADABLE", w.state(RESULT).startswith("REFUSED BUILD_IDENTITY_UNREADABLE") and w.state(EV["free_power"]) == "NONE", w.state(RESULT))
for what, val in (("0 (not configured)", "0.0"), ("unavailable", "unavailable"), ("junk", "banana")):
    w, ha = world(export=val)
    proof(ha, w, "dump")
    check(f"dump: an export limit that is {what} is refused as EXPORT_FIGURE_UNREADABLE", w.state(RESULT).startswith("REFUSED EXPORT_FIGURE_UNREADABLE") and w.state(EV["dump"]) == "NONE", w.state(RESULT))
w, ha = world(export="unavailable")
proof(ha, w, "free_power")
check("free_power: it does not need the export limit", w.state(EV["free_power"]) == "SUPERVISED", w.state(RESULT))
# every caller x every function: only the owner ever raises
raised = []
for user in (None, "", "x", OTHER, "OWNER-USER-0001", OWNER + "x", OWNER):
    for fn in ("free_power", "dump"):
        w, ha = world()
        proof(ha, w, fn, user=user)
        if w.state(EV[fn]) != "NONE":
            raised.append((user, fn))
check("over every caller and both functions, only the exact owner id ever raises the record", raised == [(OWNER, "free_power"), (OWNER, "dump")], str(raised))
# lowering is open to anyone
w, ha = world()
proof(ha, w)
proof(ha, w, level="NONE", user=None, confirm=False, power=0)
check("an automation can always lower the record to NONE (no confirm, no user)", w.state(EV["free_power"]) == "NONE" and w.state(PW["free_power"]) == "0" and w.state(days("free_power")) == "0.0", w.state(EV["free_power"]))
# LEFT_ALONE needs a supervised proof first, on this firmware, and enough clean days
w, ha = world()
proof(ha, w, level="LEFT_ALONE")
check("LEFT_ALONE straight from NONE is refused (NO_SUPERVISED_PROOF)", w.state(RESULT).startswith("REFUSED NO_SUPERVISED_PROOF") and w.state(EV["free_power"]) == "NONE", w.state(RESULT))
proof(ha, w)
proof(ha, w, level="LEFT_ALONE")
check("LEFT_ALONE with no clean days is refused (NOT_ENOUGH_CLEAN_DAYS)", w.state(RESULT).startswith("REFUSED NOT_ENOUGH_CLEAN_DAYS") and w.state(EV["free_power"]) == "SUPERVISED", w.state(RESULT))

# ===========================================================================================================================
print("[3] the proof is tied to the firmware, the power and the export figure")
for fn in ("free_power", "dump"):
    w, ha = world()
    proof(ha, w, fn)
    n_before = len(w.history)
    w.set(BUILD, BUILD_B)
    check(f"{fn}: a flash (a new build identity) makes the proof STALE_FIRMWARE and the proven power 0", w.state(EV[fn]) == "STALE_FIRMWARE" and w.state(PW[fn]) == "0" and "software changed" in w.state(NOTE[fn]), w.state(EV[fn]))
    w.set(BUILD, "unavailable")
    check(f"{fn}: an unreadable build identity is UNREADABLE (never proven)", w.state(EV[fn]) == "UNREADABLE" and w.state(PW[fn]) == "0", w.state(EV[fn]))
    w.set(BUILD, BUILD_A)
    check(f"{fn}: the same build returns, the proof reads again (nothing was written meanwhile)", w.state(EV[fn]) == "SUPERVISED" and w.state(PW[fn]) == "3000", w.state(EV[fn]))
    wrote = [h for h in w.history[n_before:] if h[1].startswith(("input_text.ecco_auto_ev", "input_number.ecco_auto_ev", "input_boolean.ecco_auto_ev"))]
    check(f"{fn}: no helper was written while the readings came and went", not wrote, str(wrote[:3]))
for label, val in (("higher", "3100.0"), ("lower", "2500.0"), ("a different step", "3010.0")):
    w, ha = world()
    proof(ha, w, "dump")
    w.set(MAXEXP, val)
    check(f"dump: an export limit {label} than the proof's (3000 W) is FIGURE_CHANGED", w.state(EV["dump"]) == "FIGURE_CHANGED" and w.state(PW["dump"]) == "0", w.state(EV["dump"]))
    check(f"free_power: the same change does not touch the Free Power proof", w.state(EV["free_power"]) == "NONE")
for val in ("unavailable", "unknown", "0.0", "-1", "banana"):
    w, ha = world()
    proof(ha, w, "dump")
    w.set(MAXEXP, val)
    check(f"dump: an export limit reading {val!r} is UNREADABLE", w.state(EV["dump"]) == "UNREADABLE", w.state(EV["dump"]))
w, ha = world()
proof(ha, w)
proof(ha, w, "dump")
w.set("input_number.ecco_auto_ev_free_power_power_w", "0.0")
check("a proof with a recorded power of 0 is UNREADABLE, not proven", w.state(EV["free_power"]) == "UNREADABLE", w.state(EV["free_power"]))
# a restored backup: the helpers come back, the dongle runs other firmware
saved = {e: v for e, v in w.states.items() if e.startswith(("input_text.ecco_auto", "input_number.ecco_auto", "input_boolean.ecco_auto"))}
w5, ha5 = new_world([PKG])
seed_dongle(w5, BUILD_B, "3000.0")
for e, (v, a) in saved.items():
    w5.set(e, v)
ha5.start()
check("a backup restored on other firmware is STALE_FIRMWARE, not proven", w5.state(EV["dump"]) == "STALE_FIRMWARE" and w5.state(PW["dump"]) == "0", w5.state(EV["dump"]))
# a new supervised proof on the new firmware replaces the record and resets the clean days
w6, ha6 = world()
proof(ha6, w6)
run_rec(ha6, w6)
check("a clean run on a usable record counts one clean day", w6.state(days("free_power")) == "1.0", w6.state(days("free_power")))
w6.set(BUILD, BUILD_B)
proof(ha6, w6, power=2000)
check("a new supervised proof on new firmware replaces the record: new build, new power, clean days back to 0", w6.state(EV["free_power"]) == "SUPERVISED" and w6.state(PW["free_power"]) == "2000" and w6.state(days("free_power")) == "0.0"
      and w6.state("input_text.ecco_auto_ev_free_power_firmware") == BUILD_B, f"{w6.state(EV['free_power'])} {w6.state(PW['free_power'])}")

# ===========================================================================================================================
print("[4] runs, clean days, pause")
w, ha = world()
run_rec(ha, w)
check("a clean run with nothing proven is recorded but counts nothing", w.state("input_text.ecco_auto_ev_free_power_last_verdict") == "CLEAN" and w.state(days("free_power")) == "unknown" or w.state(days("free_power")) in ("0.0", "unknown"), w.state(days("free_power")))
proof(ha, w)
for i in range(3):
    run_rec(ha, w)
check("three clean runs on the same day count ONE clean day", w.state(days("free_power")) == "1.0", w.state(days("free_power")))
next_day(w)
run_rec(ha, w)
next_day(w)
run_rec(ha, w)
check("a clean run on each of two more days counts 3", w.state(days("free_power")) == "3.0", w.state(days("free_power")))
run_rec(ha, w, power=3100)
next_day(w)
run_rec(ha, w, power=3100)
check("a clean run above the proven power counts nothing", w.state(days("free_power")) == "3.0", w.state(days("free_power")))
for label, kw in (("an unknown origin", dict(origin="ROBOT")), ("an unknown verdict", dict(verdict="FINE")), ("a power of 0", dict(power=0)), ("an unknown function", dict(fn="gentle"))):
    w9, ha9 = world()
    proof(ha9, w9)
    run_rec(ha9, w9, **kw)
    check(f"a run record with {label} is refused and nothing is written", w9.state(RESULT).startswith("REFUSED") and w9.state("input_text.ecco_auto_ev_free_power_last_verdict") in ("unknown", ""), w9.state(RESULT))
# LEFT_ALONE after enough days (2 for Free Power, 3 for Dump)
for fn, need in (("free_power", 2), ("dump", 3)):
    w, ha = world()
    proof(ha, w, fn)
    for i in range(need - 1):
        run_rec(ha, w, fn)
        next_day(w)
    proof(ha, w, fn, level="LEFT_ALONE")
    short = w.state(RESULT).startswith("REFUSED NOT_ENOUGH_CLEAN_DAYS")
    run_rec(ha, w, fn)
    proof(ha, w, fn, level="LEFT_ALONE")
    check(f"{fn}: LEFT_ALONE needs {need} clean days: refused at {need - 1}, raised at {need}", short and w.state(EV[fn]) == "LEFT_ALONE" and w.state(PW[fn]) == "3000", f"{short} {w.state(EV[fn])} {w.state(RESULT)}")
    w.set(BUILD, BUILD_B)
    proof(ha, w, fn, level="LEFT_ALONE")
    check(f"{fn}: LEFT_ALONE on other firmware is refused (the proof is not on this build)", w.state(RESULT).startswith("REFUSED PROOF_NOT_ON_THIS_FIRMWARE"), w.state(RESULT))
# pause
for org, level_first, expect_pause in (("AUTO", "SUPERVISED", True), ("OWNER", "SUPERVISED", False), ("OWNER", "LEFT_ALONE", True), ("AUTO", "NONE", True)):
    w, ha = world()
    if level_first != "NONE":
        proof(ha, w)
        if level_first == "LEFT_ALONE":
            run_rec(ha, w)
            next_day(w)
            run_rec(ha, w)
            proof(ha, w, level="LEFT_ALONE")
    run_rec(ha, w, origin=org, verdict="NOT_CLEAN")
    is_p = w.state(paused("free_power")) == "on"
    check(f"a not clean run ({org}, proof {level_first}) {'pauses' if expect_pause else 'does not pause'} and resets the clean days",
          is_p == expect_pause and w.state(days("free_power")) in ("0.0", "unknown"), f"paused={w.state(paused('free_power'))} days={w.state(days('free_power'))}")
    if expect_pause and level_first != "NONE":
        check("a paused function reads PAUSED, proven power 0, and says only the owner can clear it", w.state(EV["free_power"]) == "PAUSED" and w.state(PW["free_power"]) == "0" and "owner" in w.state(NOTE["free_power"]), w.state(EV["free_power"]))
w, ha = world()
proof(ha, w)
run_rec(ha, w, origin="AUTO", verdict="NOT_CLEAN")
for user in (None, OTHER, ""):
    call(ha, w, "ecco_auto_ev_clear_pause", user=user, function="free_power", confirm=True)
    check(f"clearing a pause by {user!r} is refused", w.state(RESULT).startswith("REFUSED NOT_OWNER") and w.state(paused("free_power")) == "on", w.state(RESULT))
call(ha, w, "ecco_auto_ev_clear_pause", user=OWNER, function="free_power", confirm=False)
check("the owner without confirm is refused", w.state(RESULT).startswith("REFUSED CONFIRM_NEEDED") and w.state(paused("free_power")) == "on")
run(w, 7 * 24 * 3600)
check("time alone never clears a pause (7 days)", w.state(paused("free_power")) == "on")
saved = {e: v for e, v in w.states.items() if e.startswith(("input_text.ecco_auto", "input_number.ecco_auto", "input_boolean.ecco_auto", "input_datetime.ecco_auto"))}
w7, ha7 = new_world([PKG])
seed_dongle(w7, BUILD_A, "3000.0")
for e, (v, a) in saved.items():
    w7.set(e, v)
ha7.start()
check("a restart with the helpers restored keeps the pause", w7.state(EV["free_power"]) == "PAUSED")
call(ha7, w7, "ecco_auto_ev_clear_pause", user=OWNER, function="free_power", confirm=True)
check("the owner clears it: the record reads SUPERVISED again, with the clean days still 0", w7.state(paused("free_power")) == "off" and w7.state(EV["free_power"]) == "SUPERVISED" and w7.state(days("free_power")) == "0.0", w7.state(EV["free_power"]))
# a record_run never raises
w, ha = world()
for i in range(5):
    run_rec(ha, w)
    next_day(w)
check("recording runs never raises the proof (NONE stays NONE)", w.state(EV["free_power"]) == "NONE" and w.state(lvl("free_power")) in ("unknown", ""))
w, ha = world()
proof(ha, w)
for i in range(4):
    run_rec(ha, w)
    next_day(w)
check("recording clean runs never raises SUPERVISED to LEFT_ALONE", w.state(EV["free_power"]) == "SUPERVISED" and w.state(lvl("free_power")) == "SUPERVISED")
# a clean day counts by the local calendar day
w, ha = world()
proof(ha, w)
w.t = S.parse_local("2026-12-28 23:50:00")
run_rec(ha, w)
run(w, 15 * 60)
run_rec(ha, w)
check("two clean runs either side of midnight are two different days", w.state(days("free_power")) == "2.0", w.state(days("free_power")))

# ===========================================================================================================================
print("[5] mutation")


def battery(pk: dict) -> list[str]:
    """A compact battery of the rules above, returning the names of the rules that fail on this package."""
    bad: list[str] = []
    try:
        for user, want in ((None, "NONE"), (OTHER, "NONE"), (OWNER, "SUPERVISED")):
            w, ha = world(pk)
            proof(ha, w, user=user)
            if w.state(EV["free_power"]) != want:
                bad.append(f"owner rule ({user})")
        w, ha = world(pk, owner="")
        proof(ha, w, user="")
        if w.state(EV["free_power"]) != "NONE":
            bad.append("empty owner and empty caller")
        w, ha = world(pk)
        proof(ha, w, confirm=False)
        if w.state(EV["free_power"]) != "NONE":
            bad.append("confirm rule")
        w, ha = world(pk)
        proof(ha, w, "dump")
        w.set(BUILD, BUILD_B)
        if w.state(EV["dump"]) != "STALE_FIRMWARE":
            bad.append("firmware tie")
        w, ha = world(pk)
        proof(ha, w, "dump")
        w.set(MAXEXP, "2500.0")
        if w.state(EV["dump"]) != "FIGURE_CHANGED":
            bad.append("figure tie (lower)")
        w, ha = world(pk)
        proof(ha, w, "dump")
        w.set(MAXEXP, "3100.0")
        if w.state(EV["dump"]) != "FIGURE_CHANGED":
            bad.append("figure tie (higher)")
        w, ha = world(pk)
        w.set(BUILD, "unavailable")
        proof(ha, w)
        if w.state(EV["free_power"]) != "NONE":
            bad.append("identity unreadable refusal")
        w, ha = world(pk)
        proof(ha, w, power=0)
        if w.state(EV["free_power"]) != "NONE":
            bad.append("power must be above 0")
        w, ha = world(pk)
        proof(ha, w)
        run_rec(ha, w)
        run_rec(ha, w)
        if w.state(days("free_power")) != "1.0":
            bad.append("one clean day per calendar day")
        w, ha = world(pk)
        proof(ha, w)
        run_rec(ha, w, power=3100)
        if w.state(days("free_power")) not in ("0.0", "unknown"):
            bad.append("clean days only within proven power")
        w, ha = world(pk)
        proof(ha, w)
        run_rec(ha, w, origin="AUTO", verdict="NOT_CLEAN")
        if w.state(EV["free_power"]) != "PAUSED":
            bad.append("pause on not clean")
        call(ha, w, "ecco_auto_ev_clear_pause", user=None, function="free_power", confirm=True)
        if w.state(paused("free_power")) != "on":
            bad.append("only the owner clears a pause")
        w, ha = world(pk)
        proof(ha, w)
        proof(ha, w, level="LEFT_ALONE")
        if w.state(EV["free_power"]) != "SUPERVISED":
            bad.append("clean days needed for LEFT_ALONE")
        w, ha = world(pk)
        proof(ha, w)
        proof(ha, w, level="NONE", user=None, confirm=False, power=0)
        if w.state(EV["free_power"]) != "NONE":
            bad.append("lowering is always allowed")
        w, ha = world(pk)
        w.set(lvl("free_power"), "BANANA")
        w.set("input_number.ecco_auto_ev_free_power_power_w", "3000.0")
        w.set("input_text.ecco_auto_ev_free_power_firmware", BUILD_A)
        if w.state(EV["free_power"]) != "NONE":
            bad.append("junk level is NONE")
    except Exception as exc:  # a mutant that breaks the YAML or the interpreter is a caught mutant
        bad.append(f"raised {type(exc).__name__}")
    return bad


check("control: the unmutated package passes the whole battery", battery(PKG) == [], str(battery(PKG)))
MUT = [
    ("the owner check always passes", "owner_ok: \"{{ owner not in ['', 'unknown', 'unavailable'] and caller != '' and caller == owner }}\"\n          live_fw:", "owner_ok: \"{{ true }}\"\n          live_fw:"),
    ("an empty caller counts as the owner when no owner is set", "owner_ok: \"{{ owner not in ['', 'unknown', 'unavailable'] and caller != '' and caller == owner }}\"\n          live_fw:", "owner_ok: \"{{ caller == owner }}\"\n          live_fw:"),
    ("no confirm needed", "{%- elif not ok_confirm -%}CONFIRM_NEEDED\n            {%- elif not live_fw_ok -%}", "{%- elif not live_fw_ok -%}"),
    ("the firmware tie is removed (Dump)", "{%- elif live != fw -%}STALE_FIRMWARE\n          {%- elif cur != fig -%}FIGURE_CHANGED", "{%- elif cur != fig -%}FIGURE_CHANGED"),
    ("the figure tie only catches a higher limit", "{%- elif cur != fig -%}FIGURE_CHANGED", "{%- elif cur > fig -%}FIGURE_CHANGED"),
    ("an unreadable identity is accepted when raising", "{%- elif not live_fw_ok -%}BUILD_IDENTITY_UNREADABLE\n            {%- elif fn == 'dump'", "{%- elif fn == 'dump'"),
    ("a power of 0 is accepted", "{%- elif lvl == 'SUPERVISED' and not (pw > 0 and pw <= 30000) -%}POWER_INVALID", "{%- elif lvl == 'SUPERVISED' and not (pw <= 30000) -%}POWER_INVALID"),
    ("every clean run counts, not one a day", "and last_day != today and days < 99 }}", "and days < 99 }}"),
    ("a clean run above the proven power counts", "and pw <= proven_w and last_day", "and last_day"),
    ("a not clean run does not pause", "pauses: \"{{ vd == 'NOT_CLEAN' and (org == 'AUTO' or lvl == 'LEFT_ALONE') }}\"", "pauses: \"{{ false }}\""),
    ("anyone clears a pause", "{%- elif not owner_ok -%}NOT_OWNER\n            {%- elif not ok_confirm -%}CONFIRM_NEEDED\n            {%- endif -%}\n      - choose:\n          - conditions:\n              - condition: template\n                value_template: \"{{ refusal | trim != '' }}\"\n            sequence:\n              - action: input_text.set_value\n                target:\n                  entity_id: input_text.ecco_auto_ev_result\n                data:\n                  value: \"REFUSED {{ refusal | trim }} - the pause was not cleared\"",
     "{%- elif not ok_confirm -%}CONFIRM_NEEDED\n            {%- endif -%}\n      - choose:\n          - conditions:\n              - condition: template\n                value_template: \"{{ refusal | trim != '' }}\"\n            sequence:\n              - action: input_text.set_value\n                target:\n                  entity_id: input_text.ecco_auto_ev_result\n                data:\n                  value: \"REFUSED {{ refusal | trim }} - the pause was not cleared\""),
    ("LEFT_ALONE needs no clean days", "{%- elif lvl == 'LEFT_ALONE' and days < need_days -%}NOT_ENOUGH_CLEAN_DAYS\n", ""),
    ("a junk level counts as proven", "{%- if lvl not in ['SUPERVISED', 'LEFT_ALONE'] -%}NONE\n          {%- elif not is_state('input_boolean.ecco_auto_ev_free_power_paused', 'off') -%}PAUSED", "{%- if lvl in ['', 'unknown'] -%}NONE\n          {%- elif not is_state('input_boolean.ecco_auto_ev_free_power_paused', 'off') -%}PAUSED"),
    ("lowering to NONE needs the owner", "{%- elif lvl == 'NONE' -%}\n            {%- elif not owner_ok -%}NOT_OWNER", "{%- elif not owner_ok -%}NOT_OWNER"),
]
for label, pk in T.mutants(TEXT, MUT):
    got = battery(pk)
    check(f"mutant caught: {label}", bool(got), "the whole battery passed")

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED in the automatic path evidence:")
    for failure in FAILURES:
        print("  -", failure)
    sys.exit(1)
print("all the automatic path evidence checks passed")
