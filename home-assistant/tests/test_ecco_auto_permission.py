"""Offline suite for the standing permission package (home-assistant/packages/ecco_auto_permission.yaml) and its wiring into the schedule gate: work item A7, rule A10-P, gates G01, G23 and G25.

The package can only turn things off. It holds the owner's standing permission for Free Power (give by two taps, off, resume, expiry, ledger, restart rule) and the ORIGIN record of every armed booking. Automatic Dump
to Grid is parked. This suite runs the REAL package YAMLs on the FPS1 interpreter (_ha_script_sim.py, unchanged; test_ecco_auto_support.py adds a state-trigger user context and `not_from`, in this process only):

  [0] static     shape, the only services, who may write what, no `initial`, ASCII / LF, the Dump parked, the header, the site render
  [1] propose    owner only; every limit refused when missing, not a number, out of range or contradictory; evidence must be LEFT_ALONE; the power never above the proven power; Dump parked
  [2] give       a second tap within 2 minutes, exactly the proposal; stale, missing, other function, other user; the switch goes on last
  [3] states     VALID, EXPIRED, USED_UP, INVALID (clock back, missing field), SUSPENDED (restart, missing boot marker, evidence lost); nothing renews a permission; a restored backup; resume marks the day used
  [4] off        anyone; an AUTOMATIC booking is disarmed, an OWNER booking is never touched; the Dump side is parked
  [5] origin     OWNER when a signed-in user arms; UNKNOWN with no user; AUTO only with the exact record, a valid permission and READY; the real schedule gate disarms the rest; the Home Assistant start disarms an AUTO booking
  [6] mutation   in-memory mutants, each caught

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

PKG_REL = "home-assistant/packages/ecco_auto_permission.yaml"
TEXT, PKG = T.load_pkg("ecco_auto_permission.yaml")
_E, EVID = T.load_pkg("ecco_auto_evidence.yaml")
GATE_TEXT, GATE = T.load_pkg("ecco_schedule_gate.yaml")
RAW = (ROOT / PKG_REL).read_bytes()

PERM = "sensor.ecco_auto_permission_free_power"
PERM_D = "sensor.ecco_auto_permission_dump"
NOTE = "sensor.ecco_auto_permission_note_free_power"
ORIGIN = "sensor.ecco_auto_origin_free_power"
ORIGIN_D = "sensor.ecco_auto_origin_dump"
READY = "sensor.ecco_auto_ready_free_power"
RESULT = "input_text.ecco_auto_perm_result"
LEDGER = "input_text.ecco_auto_perm_free_power_ledger"
ON = "input_boolean.ecco_auto_perm_free_power_on"
ORG_T = "input_text.ecco_auto_origin_free_power"
OWNER_ID = "input_text.ecco_auto_owner_user_id"
BUILD = "sensor.ecco_clock_dongle_ecco_build_identity"
BUILD_A = "ecco-r1 build A; profile deye-8k; ESPHome 2026.8.2; config 0x1111aaaa"
BUILD_B = "ecco-r1 build B; profile deye-8k; ESPHome 2026.8.2; config 0x2222bbbb"
FP_ARMED = "input_boolean.ecco_free_power_schedule_armed"
D_ARMED = "input_boolean.ecco_dump_to_grid_schedule_armed"
FP_START = "input_datetime.ecco_free_power_schedule_start"
FP_DUR = "input_number.ecco_free_power_schedule_duration"
FP_POW = "input_number.ecco_free_power_schedule_power"
FP_LAST = "input_text.ecco_free_power_schedule_last_result"
G_FP = "sensor.ecco_schedule_gate_free_power"
LATCH = "binary_sensor.ecco_recovery_latch"
P = "ecco_clock_dongle_"
GENTLE = [f"binary_sensor.{P}gentle_charge_{x}" for x in ("active", "snapshot_valid", "operation_in_progress", "operator_needed")]
DUMP_FL = [f"binary_sensor.{P}dump_to_grid_{x}" for x in ("active", "snapshot_valid", "operation_in_progress")]
FP_FL = [f"binary_sensor.{P}free_power_{x}" for x in ("active", "snapshot_valid", "operation_in_progress")]
PROPOSAL = dict(function="free_power", valid_hours=24, from_hhmm="09:00", to_hhmm="17:00", power_w=3000, minutes=60, runs_per_day=1, energy_wh=3000, lead_min=60)


def set_evidence(w, fn="free_power", lvl="LEFT_ALONE", power="3000.0", fw=BUILD_A):
    w.set(f"input_text.ecco_auto_ev_{fn}_level", lvl)
    w.set(f"input_text.ecco_auto_ev_{fn}_firmware", fw)
    w.set(f"input_number.ecco_auto_ev_{fn}_power_w", power)
    w.set(f"input_boolean.ecco_auto_ev_{fn}_paused", "off")


def world(pk=None, gate=None, owner=OWNER, ready="READY", start="2026-12-28 10:00:00", with_gate=True, evidence=True, restore: dict | None = None):
    pkgs = [pk if pk is not None else PKG, EVID] + ([gate if gate is not None else GATE] if with_gate else [])
    w, ha = new_world(pkgs, start=start)
    w.set("sensor.ecco_auto_boot_probe", "up")                 # Home Assistant creates the marker afresh at every start: its last_changed is the start of this run
    seed_dongle(w, BUILD_A, "3000.0")
    if restore:
        for e, (v, a) in restore.items():
            w.set(e, v, a)
    if owner is not None:
        w.set(OWNER_ID, owner)
    if evidence:
        set_evidence(w)
    w.set(READY, ready)
    w.set(LATCH, "off")
    for e in GENTLE + DUMP_FL + FP_FL:
        w.set(e, "off")
    w.set("input_number.ecco_dump_supervised_proven_w", "3000.0")
    w.set("input_number.ecco_dump_to_grid_schedule_power", "2000.0")
    w.set("number.ecco_clock_dongle_dump_to_grid_power_ceiling", "3000.0")
    defaults = {FP_ARMED: "off", D_ARMED: "off", FP_START: S.local_str(w.t + 4 * 3600), "input_datetime.ecco_dump_to_grid_schedule_start": S.local_str(w.t + 8 * 3600),
                FP_DUR: "30.0", FP_POW: "3000.0", FP_LAST: "", "input_text.ecco_dump_to_grid_schedule_last_result": ""}
    for e, v in defaults.items():
        if not (restore and e in restore):
            w.set(e, v)
    ha.start()
    run(w, 120)
    return w, ha


def propose(ha, w, user=OWNER, **kw):
    f = dict(PROPOSAL)
    f.update(kw)
    return call(ha, w, "ecco_auto_perm_propose", user=user, **f)


def give(ha, w, user=OWNER, fn="free_power"):
    return call(ha, w, "ecco_auto_perm_give", user=user, function=fn)


def given(**kw):
    w, ha = world(**kw)
    propose(ha, w)
    give(ha, w)
    run(w, 90)
    return w, ha


def off(ha, w, user=None, fn="free_power"):
    return call(ha, w, "ecco_auto_perm_off", user=user, function=fn)


def resume(ha, w, user=OWNER, confirm=True, fn="free_power"):
    return call(ha, w, "ecco_auto_perm_resume", user=user, function=fn, confirm=confirm)


def snapshot(w):
    return {e: (v, a) for e, (v, a) in w.states.items() if e.startswith("input_")}


def auto_booking(w, ha, number=1, ready="READY"):
    start = int(S.parse_local(w.state(FP_START)))
    w.set(ORG_T, f"AUTO;{number};{start};{int(float(w.state(FP_POW)))};{int(float(w.state(FP_DUR)))};0")
    w.set(READY, ready)
    w.set(FP_ARMED, "on")
    run(w, 5)



# ===========================================================================================================================
print("[0] static")
check("top-level keys are exactly the helpers, the template sensors, the scripts and the automations", set(PKG) == {"input_boolean", "input_datetime", "input_number", "input_text", "template", "script", "automation"}, str(sorted(PKG)))
SERVICES = sorted({n["action"] for n in walk(PKG) if isinstance(n, dict) and "action" in n})
check("the only services are helper writes and the script call of the arranger-free package (none)", SERVICES == ["input_boolean.turn_off", "input_boolean.turn_on", "input_datetime.set_datetime", "input_number.set_value", "input_text.set_value"], str(SERVICES))
on_targets = [n["target"]["entity_id"] for n in walk(PKG) if isinstance(n, dict) and n.get("action") == "input_boolean.turn_on"]
check("the only turn_on is the permission's own switch, in the give script (this package CAN ONLY TURN THINGS OFF on a schedule)", on_targets == ["input_boolean.ecco_auto_perm_free_power_on"], str(on_targets))
off_targets = sorted({n["target"]["entity_id"] for n in walk(PKG) if isinstance(n, dict) and n.get("action") == "input_boolean.turn_off"})
check("the turn_offs are the permission switches and the two armed helpers", off_targets == sorted(["input_boolean.ecco_auto_perm_free_power_on", "input_boolean.ecco_auto_perm_dump_on", FP_ARMED, D_ARMED]), str(off_targets))
low = re.sub(r"(?m)^\s*#.*$", "", TEXT).lower()
bad = [t for t in ("button.press", "switch.", "select.select_option", "esphome.", "script.turn_on", "script.ecco_", "homeassistant.", "persistent_notification", "notify.", "start_free_power", "start_dump") if t in low]
if re.search(r"(?<![a-z_])number\.set_value", low):
    bad.append("number.set_value on a dongle number")
check("no button, dongle number, switch, ESPHome call, script call, notification or notify outside comments", not bad, str(bad))
until_writers = sorted({sid for sid, sc in PKG["script"].items() for n in walk(sc) if isinstance(n, dict) and n.get("action") == "input_datetime.set_datetime" and str(n.get("target", {}).get("entity_id", "")).endswith("_until")})
check("only the give script ever writes `until` (nothing renews or extends a permission)", until_writers == ["ecco_auto_perm_give"], str(until_writers))
res_writers = sorted({sid for sid, sc in PKG["script"].items() for n in walk(sc) if isinstance(n, dict) and n.get("action") == "input_datetime.set_datetime" and str(n.get("target", {}).get("entity_id", "")).endswith("_resumed_at")})
check("only the give and the resume script write `resumed at` (both need the owner's own user)", res_writers == ["ecco_auto_perm_give", "ecco_auto_perm_resume"], str(res_writers))
for sid in ("ecco_auto_perm_propose", "ecco_auto_perm_give", "ecco_auto_perm_resume"):
    check(f"{sid} refuses a caller that is not the owner's own user", "NOT_OWNER" in str(PKG["script"][sid]) and "context.user_id" in str(PKG["script"][sid]))
for sid in ("ecco_auto_perm_propose", "ecco_auto_perm_give", "ecco_auto_perm_resume"):
    check(f"{sid} parks Dump to Grid (DUMP_PARKED)", "DUMP_PARKED" in str(PKG["script"][sid]))
check("no helper carries `initial` (a fresh install reads OFF)", not any(isinstance(n, dict) and "initial" in n for n in walk(PKG)))
check("ASCII only, LF only, no tab, no IP address", all(b < 128 for b in RAW) and b"\r" not in RAW and b"\t" not in RAW and not re.search(rb"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", RAW))
for need in ("NOT INSTALLED, NOT LIVE-PROVEN", "CAN ONLY TURN THINGS OFF", "A10-P", "THE RESTART RULE", "boot marker", "second tap", "never renews", "KNOWN LIMIT", "RECALLED", "known limit", "parked"):
    check(f"the header states: {need!r}", need.lower() in TEXT.lower())
try:
    rendered, counts = render.render_text(PKG_REL, TEXT, render.parse_site({"schema": "ecco-site/1", "device_slug": "site_dongle"}), render.firmware_actions(ROOT))
    check("the site renderer accepts the package (T-024)", True)
except render.RenderError as exc:
    check("the site renderer accepts the package (T-024)", False, str(exc))
for need in ("ORIGIN_UNKNOWN", "AUTO_PERMISSION", "AUTO_NOT_READY", "ecco_auto_permission.yaml"):
    check(f"the schedule gate states: {need!r}", need in GATE_TEXT)

# ===========================================================================================================================
print("[1] fresh install and the proposal")
w, ha = world(evidence=False)
check("a fresh install: both permissions OFF, the notes in words", w.state(PERM) == "OFF" and w.state(PERM_D) == "OFF" and "No standing permission" in w.state(NOTE), f"{w.state(PERM)} {w.state(PERM_D)}")
check("a fresh install: the origin of a schedule that is not armed is NONE", w.state(ORIGIN) == "NONE" and w.state(ORIGIN_D) == "NONE")
w, ha = world()
propose(ha, w)
check("the owner's proposal is stored and shows every limit in words", w.state(RESULT).startswith("PROPOSED") and all(x in w.state(RESULT) for x in ("24 hours", "09:00", "17:00", "3000 W", "60 min", "1 run", "3000 Wh", "60 min ahead", "never renews")), w.state(RESULT))
check("a proposal gives nothing: the permission is still OFF", w.state(PERM) == "OFF" and w.state(ON) == "off")
REFUSE = [
    ("an automation", dict(user=None), "NOT_OWNER"), ("another user", dict(user=OTHER), "NOT_OWNER"),
    ("Dump to Grid (parked)", dict(function="dump"), "DUMP_PARKED"), ("an unknown function", dict(function="gentle"), "BAD_FUNCTION"),
    ("0 valid hours", dict(valid_hours=0), "VALID_HOURS_INVALID"), ("721 valid hours (more than 30 days)", dict(valid_hours=721), "VALID_HOURS_INVALID"),
    ("valid hours that are not a number", dict(valid_hours="a week"), "VALID_HOURS_INVALID"),
    ("hours from = to", dict(from_hhmm="09:00", to_hhmm="09:00"), "HOURS_INVALID"), ("hours that are not a time", dict(from_hhmm="9am"), "HOURS_INVALID"),
    ("hours 24:00", dict(to_hhmm="24:00"), "HOURS_INVALID"), ("hours 12:60", dict(to_hhmm="12:60"), "HOURS_INVALID"), ("empty hours", dict(from_hhmm=""), "HOURS_INVALID"),
    ("a power above the proven power", dict(power_w=3010), "POWER_ABOVE_PROVEN"), ("a power of 0", dict(power_w=0), "POWER_ABOVE_PROVEN"),
    ("a negative power", dict(power_w=-5), "POWER_ABOVE_PROVEN"), ("a power that is not a number", dict(power_w="max"), "POWER_ABOVE_PROVEN"),
    ("a run of 14 minutes", dict(minutes=14), "MINUTES_INVALID"), ("a run of 241 minutes", dict(minutes=241), "MINUTES_INVALID"),
    ("0 runs a day", dict(runs_per_day=0), "RUNS_INVALID"), ("4 runs a day", dict(runs_per_day=4), "RUNS_INVALID"),
    ("energy too small for one 15 minute run", dict(energy_wh=700), "ENERGY_INVALID"), ("energy above the cap", dict(energy_wh=400001), "ENERGY_INVALID"),
    ("a lead of 29 minutes", dict(lead_min=29), "LEAD_INVALID"), ("a lead of 1441 minutes", dict(lead_min=1441), "LEAD_INVALID"),
]
for label, kw, code in REFUSE:
    w, ha = world()
    propose(ha, w, **kw)
    check(f"{label} is refused as {code} and nothing is stored", w.state(RESULT).startswith(f"REFUSED {code}") and w.state("input_text.ecco_auto_perm_free_power_pending") == "", w.state(RESULT))
for lvl in ("SUPERVISED", "NONE", "unknown"):
    w, ha = world()
    set_evidence(w, lvl=lvl)
    propose(ha, w)
    check(f"evidence {lvl} is refused as EVIDENCE_TOO_LOW", w.state(RESULT).startswith("REFUSED EVIDENCE_TOO_LOW"), w.state(RESULT))
w, ha = world(owner=None)
propose(ha, w)
check("with no owner id set, even a call that carries a user is refused", w.state(RESULT).startswith("REFUSED NOT_OWNER"), w.state(RESULT))
w, ha = world()
w.set("input_number.ecco_auto_ev_free_power_power_w", "2500.0")
propose(ha, w, power_w=2600)
check("the power limit is the PROVEN power of the evidence record read live (here 2500 W), not a figure in the code", w.state(RESULT).startswith("REFUSED POWER_ABOVE_PROVEN"), w.state(RESULT))
propose(ha, w, power_w=2500, energy_wh=2500)
check("and 2500 W is accepted when it equals the proven power", w.state(RESULT).startswith("PROPOSED"), w.state(RESULT))

# ===========================================================================================================================
print("[2] the second tap")
w, ha = world()
give(ha, w)
check("a give with no proposal is refused (NO_PROPOSAL)", w.state(RESULT).startswith("REFUSED NO_PROPOSAL") and w.state(PERM) == "OFF", w.state(RESULT))
propose(ha, w)
run(w, 125)
give(ha, w)
check("a proposal older than 2 minutes is refused (PROPOSAL_STALE)", w.state(RESULT).startswith("REFUSED PROPOSAL_STALE") and w.state(PERM) == "OFF", w.state(RESULT))
w, ha = world()
propose(ha, w)
for user in (None, OTHER, ""):
    give(ha, w, user=user)
    check(f"a give by {user!r} is refused as NOT_OWNER", w.state(RESULT).startswith("REFUSED NOT_OWNER") and w.state(PERM) == "OFF", w.state(RESULT))
give(ha, w, fn="dump")
check("a Dump give is refused as DUMP_PARKED (also with a valid Free Power proposal waiting: nothing is given for either function)", w.state(RESULT).startswith("REFUSED DUMP_PARKED") and w.state(PERM_D) == "OFF" and w.state(PERM) == "OFF", w.state(RESULT))
propose(ha, w)
set_evidence(w, lvl="SUPERVISED")
give(ha, w)
check("a give is refused when the evidence has fallen below LEFT_ALONE since the proposal", w.state(RESULT).startswith("REFUSED EVIDENCE_TOO_LOW") and w.state(PERM) == "OFF", w.state(RESULT))
set_evidence(w)
propose(ha, w)
w.set("input_number.ecco_auto_ev_free_power_power_w", "2000.0")
give(ha, w)
check("a give is refused when the proven power fell below the proposal's power", w.state(RESULT).startswith("REFUSED POWER_ABOVE_PROVEN") and w.state(PERM) == "OFF", w.state(RESULT))
w, ha = world()
propose(ha, w)
give(ha, w)
run(w, 90)
check("the owner's second tap gives exactly the proposal: VALID, number 1, the limits stored, the proposal cleared, the ledger says who",
      w.state(PERM) == "VALID" and w.state("input_number.ecco_auto_perm_free_power_number") == "1.0" and w.state("input_number.ecco_auto_perm_free_power_power_w") == "3000.0"
      and w.state("input_number.ecco_auto_perm_free_power_minutes") == "60.0" and w.state("input_number.ecco_auto_perm_free_power_from_min") == "540.0" and w.state("input_number.ecco_auto_perm_free_power_to_min") == "1020.0"
      and w.state("input_number.ecco_auto_perm_free_power_lead_min") == "60.0" and w.state("input_text.ecco_auto_perm_free_power_pending") == "" and "GIVEN #1" in w.state(LEDGER), f"{w.state(PERM)} {w.state(RESULT)}")
check("the permission ends 24 hours after it was given", S.parse_local(w.state("input_datetime.ecco_auto_perm_free_power_until")) - S.parse_local(w.state("input_datetime.ecco_auto_perm_free_power_given_at")) == 24 * 3600)
check("a second give of the same proposal is refused (the proposal was used)", (give(ha, w), w.state(RESULT))[1].startswith("REFUSED NO_PROPOSAL"))
hist = [(i, e, v) for i, (t, e, v) in enumerate(w.history) if e.startswith(("input_boolean.ecco_auto_perm_free_power_on", "input_datetime.ecco_auto_perm_free_power_resumed_at", "input_number.ecco_auto_perm_free_power_power_w"))]
on_i = max(i for i, e, v in hist if e == ON and v == "on")
check("in the write order the switch goes on after the limits and the resumed-at time", all(i < on_i for i, e, v in hist if e != ON))

# ===========================================================================================================================
print("[3] the states")
w, ha = given()
check("VALID with the note in words", w.state(PERM) == "VALID" and "may arrange one Free Power run" in w.state(NOTE), w.state(PERM))
run(w, 24 * 3600 - 200)
check("still VALID just before it ends", w.state(PERM) == "VALID", w.state(PERM))
run(w, 400)
check("EXPIRED after it ends, and the note says only the owner can give a new one", w.state(PERM) == "EXPIRED" and "run out" in w.state(NOTE), w.state(PERM))
run(w, 40 * 24 * 3600)
check("nothing renews it: 40 days later it is still EXPIRED and `until` is unchanged", w.state(PERM) == "EXPIRED" and S.parse_local(w.state("input_datetime.ecco_auto_perm_free_power_until")) < w.t - 39 * 24 * 3600)
w, ha = given()
call(ha, w, "ecco_auto_perm_count_run", user=None, function="free_power", energy_wh=3000)
check("a counted run uses up the runs and the energy of the day (USED_UP)", w.state(PERM) == "USED_UP", w.state(PERM))
run(w, 16 * 3600)
check("USED_UP is of the day only: the next calendar day it is VALID again", w.state(PERM) == "VALID", w.state(PERM))
w, ha = given()
w.set("input_number.ecco_auto_perm_free_power_energy_wh", "6000.0")
w.set("input_number.ecco_auto_perm_free_power_runs_per_day", "3.0")
call(ha, w, "ecco_auto_perm_count_run", user=None, function="free_power", energy_wh=3000)
call(ha, w, "ecco_auto_perm_count_run", user=None, function="free_power", energy_wh=3000)
check("the energy limit alone can use the day up (2 of 3 runs, 6000 of 6000 Wh)", w.state(PERM) == "USED_UP", w.state(PERM))
# INVALID: a missing field, the clock going back
for ent, val in (("input_number.ecco_auto_perm_free_power_power_w", "0.0"), ("input_number.ecco_auto_perm_free_power_minutes", "0.0"), ("input_number.ecco_auto_perm_free_power_runs_per_day", "0.0"),
                 ("input_number.ecco_auto_perm_free_power_energy_wh", "0.0"), ("input_datetime.ecco_auto_perm_free_power_until", "unknown"), ("input_datetime.ecco_auto_perm_free_power_given_at", "unavailable"),
                 ("input_datetime.ecco_auto_perm_free_power_resumed_at", "banana")):
    w, ha = given()
    w.set(ent, val)
    check(f"{ent.split('.')[1]} = {val}: INVALID, never VALID", w.state(PERM) == "INVALID", w.state(PERM))
w, ha = given()
w.clock_offset = -3 * 3600.0
check("a clock that reads EARLIER than the moment of the give is INVALID (a clock that went backwards must not stretch a permission)", w.state(PERM) == "INVALID", w.state(PERM))
w.clock_offset = 0.0
check("and the clock back to normal reads VALID again", w.state(PERM) == "VALID", w.state(PERM))
w, ha = given()
w.clock_offset = 7 * 24 * 3600.0
check("a clock that jumps FORWARD past the end reads EXPIRED (never longer)", w.state(PERM) == "EXPIRED", w.state(PERM))
# SUSPENDED: boot marker, evidence
w, ha = given()
del w.states["sensor.ecco_auto_boot_probe"]
check("a missing boot marker entity is SUSPENDED (never VALID)", w.state(PERM) == "SUSPENDED", w.state(PERM))
w, ha = given()
w.set(BUILD, BUILD_B)
check("a flash of the dongle (evidence STALE_FIRMWARE) suspends the permission", w.state(PERM) == "SUSPENDED", w.state(PERM))
w.set(BUILD, BUILD_A)
check("and the same firmware coming back reads VALID again (the owner's resume is only needed after a restart)", w.state(PERM) == "VALID", w.state(PERM))
w, ha = given()
w.set("input_boolean.ecco_auto_ev_free_power_paused", "on")
check("a paused function (a run that was not clean) suspends the permission", w.state(PERM) == "SUSPENDED", w.state(PERM))
w, ha = given()
set_evidence(w, lvl="SUPERVISED")
check("evidence below LEFT_ALONE suspends it", w.state(PERM) == "SUSPENDED", w.state(PERM))
# the restart rule
w, ha = given()
saved = snapshot(w)
run(w, 3 * 3600)
w2, ha2 = world(restore=saved, start=S.local_str(w.t), evidence=False)
check("after a restart the same helpers come back and the permission reads SUSPENDED (the marker rule, and the start automation as a second layer; the marker alone is proven by the template reload checks)", w2.state(ON) == "on" and w2.state(PERM) == "SUSPENDED", f"{w2.state(ON)} {w2.state(PERM)}")
check("the note says Home Assistant restarted and only the owner can resume it", "restarted" in w2.state(NOTE) and "Only you can resume" in w2.state(NOTE), w2.state(NOTE))
set_evidence(w2)
resume(ha2, w2, user=None)
check("an automation cannot resume it", w2.state(RESULT).startswith("REFUSED NOT_OWNER") and w2.state(PERM) == "SUSPENDED", w2.state(RESULT))
resume(ha2, w2, user=OTHER)
check("another user cannot resume it", w2.state(RESULT).startswith("REFUSED NOT_OWNER") and w2.state(PERM) == "SUSPENDED", w2.state(RESULT))
resume(ha2, w2, confirm=False)
check("the owner without confirm is refused", w2.state(RESULT).startswith("REFUSED CONFIRM_NEEDED") and w2.state(PERM) == "SUSPENDED", w2.state(RESULT))
resume(ha2, w2)
check("the owner's resume: the permission is back but the WHOLE DAY is used (no automatic run follows a resume on the same day)", w2.state(PERM) == "USED_UP" and "RESUMED" in w2.state(LEDGER), f"{w2.state(PERM)} {w2.state(RESULT)}")
run(w2, 16 * 3600)
check("the next day it is VALID again, without anything extending it", w2.state(PERM) == "VALID", w2.state(PERM))
w3, ha3 = world(restore=snapshot(given()[0]), start="2026-12-28 12:00:00")
w3.set(ON, "off")
resume(ha3, w3)
check("a resume of a permission that is OFF is refused (PERMISSION_IS_OFF)", w3.state(RESULT).startswith("REFUSED PERMISSION_IS_OFF"), w3.state(RESULT))
w4, ha4 = given()
run(w4, 25 * 3600)
resume(ha4, w4)
check("a resume of an expired permission is refused (EXPIRED_OR_INVALID): a resume never extends", w4.state(RESULT).startswith("REFUSED EXPIRED_OR_INVALID") and w4.state(PERM) == "EXPIRED", w4.state(RESULT))
w5, ha5 = world(restore=snapshot(given()[0]), start="2026-12-28 12:00:00")
set_evidence(w5, lvl="SUPERVISED")
resume(ha5, w5)
check("a resume with the evidence below LEFT_ALONE is refused", w5.state(RESULT).startswith("REFUSED EVIDENCE_TOO_LOW"), w5.state(RESULT))
# a reload of the templates creates the marker afresh (its last_changed moves): the permission is suspended again
w, ha = given()
w.states.pop("sensor.ecco_auto_boot_probe")
w.set("sensor.ecco_auto_boot_probe", "up")
check("a template reload (the marker is created afresh) suspends the permission until the owner resumes it", w.state(PERM) == "SUSPENDED", w.state(PERM))
# the second layer of the restart rule (review finding FPD-6): a host that boots with its clock BEHIND
w, ha = given()
saved = snapshot(w)
w2, ha2 = world(restore=saved, start="2026-12-28 09:00:00", evidence=True)
check("a host that boots with its clock behind (09:00, the give was at 10:00): INVALID while the clock is wrong", w2.state(PERM) == "INVALID", w2.state(PERM))
run(w2, 4 * 3600)
check("and when the clock has caught up past the old resumed-at time it does NOT turn VALID by itself: it reads SUSPENDED until the owner resumes it", w2.state(PERM) == "SUSPENDED", w2.state(PERM))
resume(ha2, w2)
check("the owner's resume makes it usable again (USED_UP for the day, VALID the next)", w2.state(PERM) == "USED_UP", w2.state(PERM))
w, ha = given()
w.states.pop("sensor.ecco_auto_boot_probe")
w.set("sensor.ecco_auto_boot_probe", "up")
check("the marker rule alone (no start event: a template reload or a restored backup) still suspends it", w.state(PERM) == "SUSPENDED", w.state(PERM))
auto_res = [(a["id"], n["data"]["timestamp"]) for a in PKG["automation"] for n in walk(a) if isinstance(n, dict) and n.get("action") == "input_datetime.set_datetime" and str(n.get("target", {}).get("entity_id", "")).endswith("_resumed_at")]
check("the only automation that writes a resumed-at time is the Home Assistant start one, and it writes one minute BEFORE the given-at time, never later", sorted({i for i, _t in auto_res}) == ["ecco_auto_perm_start_disarm"] and auto_res and all("- 60" in str(ts) and "+" not in str(ts) for _i, ts in auto_res), str(auto_res))

# the two dated counters (review finding FPD-3): a run is counted on the day it STARTS
w, ha = given()
call(ha, w, "ecco_auto_perm_count_run", user=None, function="free_power", energy_wh=3000, day="2026-12-29")
check("a run counted for TOMORROW leaves today VALID", w.state(PERM) == "VALID" and w.state("input_text.ecco_auto_perm_free_power_last_day") == "2026-12-29", f"{w.state(PERM)} {w.state('input_text.ecco_auto_perm_free_power_last_day')}")
run(w, 16 * 3600)
check("and uses up tomorrow when tomorrow comes (the counter that carries the date is the one read)", w.state(PERM) == "USED_UP", w.state(PERM))
w, ha = given()
call(ha, w, "ecco_auto_perm_count_run", user=None, function="free_power", energy_wh=3000)
call(ha, w, "ecco_auto_perm_count_run", user=None, function="free_power", energy_wh=3000, day="2026-12-29")
check("today and tomorrow are kept in their own counters", w.state("input_text.ecco_auto_perm_free_power_last_day") == "2026-12-28" and w.state("input_text.ecco_auto_perm_free_power_next_day") == "2026-12-29" and w.state(PERM) == "USED_UP"
      and w.state("input_number.ecco_auto_perm_free_power_runs_next") == "1.0" and w.state("input_number.ecco_auto_perm_free_power_energy_next_wh") == "3000.0", f"{w.state('input_text.ecco_auto_perm_free_power_last_day')} {w.state('input_text.ecco_auto_perm_free_power_next_day')}")
run(w, 16 * 3600)
check("after midnight the second counter carries the new today: USED_UP, and the old day is stale", w.state(PERM) == "USED_UP", w.state(PERM))
call(ha, w, "ecco_auto_perm_count_run", user=None, function="free_power", energy_wh=3000, day="2026-12-30")
check("a run counted for the NEW tomorrow reuses the counter whose date is in the past (it starts at 1 run, not 2)", w.state("input_text.ecco_auto_perm_free_power_last_day") == "2026-12-30" and w.state("input_number.ecco_auto_perm_free_power_runs_today") == "1.0", f"{w.state('input_text.ecco_auto_perm_free_power_last_day')} {w.state('input_number.ecco_auto_perm_free_power_runs_today')}")
w, ha = given()
call(ha, w, "ecco_auto_perm_count_run", user=None, function="free_power", energy_wh=3000)
call(ha, w, "ecco_auto_perm_count_run", user=None, function="free_power", energy_wh=3000, day="2026-12-29")
call(ha, w, "ecco_auto_perm_count_run", user=None, function="free_power", energy_wh=3000, day="2026-12-30")
check("a day that fits in neither counter (nothing offers one) over-counts a known day instead of forgetting it: never fewer runs counted", w.state("input_number.ecco_auto_perm_free_power_runs_today") == "2.0" and w.state("input_text.ecco_auto_perm_free_power_last_day") == "2026-12-28" and w.state("input_number.ecco_auto_perm_free_power_runs_next") == "1.0", f"{w.state('input_number.ecco_auto_perm_free_power_runs_today')} {w.state('input_text.ecco_auto_perm_free_power_last_day')}")
w, ha = given()
call(ha, w, "ecco_auto_perm_count_run", user=None, function="free_power", energy_wh=3000, day="2026-12-29")
saved = snapshot(w)
w2, ha2 = world(restore=saved, start=S.local_str(w.t + 600), evidence=True)
resume(ha2, w2)
check("a resume uses up TODAY in the other counter and keeps the run already counted for tomorrow", w2.state(PERM) == "USED_UP" and w2.state("input_text.ecco_auto_perm_free_power_last_day") == "2026-12-29" and w2.state("input_text.ecco_auto_perm_free_power_next_day") == "2026-12-28" and w2.state("input_number.ecco_auto_perm_free_power_runs_today") == "1.0", f"{w2.state(PERM)} {w2.state('input_text.ecco_auto_perm_free_power_last_day')} {w2.state('input_text.ecco_auto_perm_free_power_next_day')}")
w, ha = given()
call(ha, w, "ecco_auto_perm_count_run", user=None, function="free_power", energy_wh=3000)
saved = snapshot(w)
w2, ha2 = world(restore=saved, start=S.local_str(w.t + 600), evidence=True)
resume(ha2, w2)
check("a resume on a day that already has a run counted keeps that run and the energy (the day was used up anyway)", w2.state(PERM) == "USED_UP" and w2.state("input_number.ecco_auto_perm_free_power_energy_today_wh") == "3000.0" and w2.state("input_number.ecco_auto_perm_free_power_runs_today") == "1.0", f"{w2.state(PERM)} {w2.state('input_number.ecco_auto_perm_free_power_energy_today_wh')}")
w, ha = given()
saved = snapshot(w)
saved["input_text.ecco_auto_perm_free_power_last_day"] = ("2026-12-29", {})
saved["input_text.ecco_auto_perm_free_power_next_day"] = ("2026-12-30", {})
w2, ha2 = world(restore=saved, start=S.local_str(w.t + 600), evidence=True)
resume(ha2, w2)
check("a resume when neither counter can carry today (cannot happen: nothing writes a day beyond tomorrow) is REFUSED, never guessed", w2.state(RESULT).startswith("REFUSED COUNTERS_CONFUSED") and w2.state(PERM) == "SUSPENDED", f"{w2.state(RESULT)} {w2.state(PERM)}")
w, ha = given()
call(ha, w, "ecco_auto_perm_count_run", user=None, function="free_power", energy_wh=3000, day="banana")
check("a day that is not a date is counted on today (never dropped)", w.state(PERM) == "USED_UP", w.state(PERM))

# Off while an automatic run is going on says ENDING (review finding FPD-1)
w, ha = given()
w.set("input_text.ecco_auto_booking_free_power", "STARTED;1;100;200;3000;60;PRICE")
w.set(f"binary_sensor.{P}free_power_active", "on")
off(ha, w)
check("Off while an automatic run is going on answers ENDING, not a plain OK, and says the end is not finished until the settings are restored", w.state(RESULT).startswith("ENDING") and "restored" in w.state(RESULT), w.state(RESULT))
w, ha = given()
w.set("input_text.ecco_auto_booking_free_power", "STARTED;1;100;200;3000;60;PRICE")
off(ha, w)
check("with the lease off (the run is over) the answer is the plain OK", w.state(RESULT).startswith("OK - the Free Power permission is OFF"), w.state(RESULT))
w, ha = given()
off(ha, w)
check("with no booking at all it is the plain OK too", w.state(RESULT).startswith("OK - the Free Power permission is OFF"), w.state(RESULT))
# RSF8-2 (round 13): a lease flag that cannot be read (a link blip) is no reason for the plain OK while ECCO has not proved that a run of its own is going on
for flag in ("unavailable", "unknown"):
    for booking, want in (("BOOKED;1;100;200;3000;60;PRICE", "CHECKING"), ("CANCELLED;1;100;200;3000;60;PRICE", "CHECKING"), ("", "CHECKING"), ("STARTED;1;100;200;3000;60;PRICE", "ENDING")):
        w, ha = given()
        if booking:
            w.set("input_text.ecco_auto_booking_free_power", booking)
        w.set(f"binary_sensor.{P}free_power_active", flag)
        off(ha, w)
        ans = w.state(RESULT)
        check(f"with the lease flag reading {flag} and the booking {booking[:9] or 'empty'!r} the answer starts with {want} and never with the plain OK" + (" and says that ECCO cannot read just now whether a run is going on, will not end a run it has not proved is its own and names END FREE POWER - RESTORE NOW (255 characters at most)" if want == "CHECKING" else ""),
              ans.startswith(want) and not ans.startswith("OK -") and (want != "CHECKING" or ("cannot read just now whether a run is going on" in ans and "will not end it" in ans and "END FREE POWER - RESTORE NOW" in ans and len(ans) <= 255)), ans)

# Dump is parked
w, ha = given()
check("Dump to Grid stays OFF and parked, in words", w.state(PERM_D) == "OFF" and "parked" in w.state("sensor.ecco_auto_permission_note_dump"))

# ===========================================================================================================================
print("[4] off")
w, ha = given()
auto_booking(w, ha)
off(ha, w, user=None)
check("anyone (an automation) can turn it off: the permission is OFF and an AUTO booking is disarmed", w.state(PERM) == "OFF" and w.state(FP_ARMED) == "off" and "OFF by system" in w.state(LEDGER), f"{w.state(PERM)} {w.state(FP_ARMED)}")
w, ha = given()
w.state_ctx = {"user_id": OWNER}
w.set(FP_ARMED, "on")
w.state_ctx = None
run(w, 5)
check("setup: an owner booking is recorded OWNER", w.state(ORG_T).startswith("OWNER;"), w.state(ORG_T))
off(ha, w, user=OTHER)
check("an OFF never touches a booking the owner armed", w.state(PERM) == "OFF" and w.state(FP_ARMED) == "on", f"{w.state(PERM)} {w.state(FP_ARMED)}")
w, ha = given(with_gate=False)
w.set(D_ARMED, "on")
run(w, 5)
w.set("input_text.ecco_auto_origin_dump", "AUTO;1;1;1;1;0")
off(ha, w, fn="dump")
check("the Dump side: an AUTO Dump booking is disarmed by Off too", w.state(D_ARMED) == "off" and w.state(RESULT).startswith("OK"), w.state(RESULT))
off(ha, w, fn="gentle")
check("an unknown function is refused", w.state(RESULT).startswith("REFUSED BAD_FUNCTION"))
w, ha = given()
off(ha, w, user=OTHER)
check("after Off the permission cannot come back by itself: 10 days on it is still OFF", (run(w, 10 * 24 * 3600), w.state(PERM))[1] == "OFF")

# ===========================================================================================================================
print("[5] the origin record and the schedule gate")
w, ha = given()
w.state_ctx = {"user_id": OWNER}
w.set(FP_ARMED, "on")
w.state_ctx = None
run(w, 5)
check("a signed-in user arms: the origin is OWNER;<start> and the sensor reads OWNER", w.state(ORG_T) == f"OWNER;{int(S.parse_local(w.state(FP_START)))}" and w.state(ORIGIN) == "OWNER", f"{w.state(ORG_T)} {w.state(ORIGIN)}")
run(w, 200)
check("an OWNER booking passes the schedule gate and stays armed", w.state(G_FP) == "CLEAR" and w.state(FP_ARMED) == "on", f"{w.state(G_FP)} {w.state(FP_ARMED)}")
w.set(FP_START, S.local_str(S.parse_local(w.state(FP_START)) + 600))
check("the owner moving the start after arming breaks the match: ORIGIN_UNKNOWN", w.state(ORIGIN) == "ORIGIN_UNKNOWN", w.state(ORIGIN))
w, ha = given()
w.state_ctx = {"user_id": OWNER}
w.set(FP_ARMED, "on")
w.state_ctx = None
run(w, 5)
w.set(FP_ARMED, "off")
run(w, 5)
check("a booking that is no longer armed keeps no origin record (a cancel, a gate disarm or a start clears it)", w.state(ORG_T) == "", w.state(ORG_T))
w.set(FP_ARMED, "on")
run(w, 5)
check("so an automation that re-arms the same start after the owner cancelled is UNKNOWN, not OWNER", w.state(ORG_T).startswith("UNKNOWN;") and w.state(ORIGIN) == "ORIGIN_UNKNOWN", f"{w.state(ORG_T)} {w.state(ORIGIN)}")
w, ha = given()
st = int(S.parse_local(w.state(FP_START)))
w.set(ORG_T, f"OWNER;{st}")
w.set(FP_ARMED, "on")
run(w, 5)
check("an armed helper that comes back with no user (a restore at a Home Assistant start) keeps an OWNER record with the same start", w.state(ORG_T) == f"OWNER;{st}" and w.state(ORIGIN) == "OWNER", f"{w.state(ORG_T)} {w.state(ORIGIN)}")
w.set(FP_ARMED, "off")
run(w, 5)
w.set(ORG_T, f"OWNER;{st + 300}")
w.set(FP_ARMED, "on")
run(w, 5)
check("but an OWNER record for another start is not kept: UNKNOWN", w.state(ORG_T).startswith("UNKNOWN;") and w.state(ORIGIN) == "ORIGIN_UNKNOWN", f"{w.state(ORG_T)} {w.state(ORIGIN)}")
w, ha = given()
w.set(FP_ARMED, "on")                      # no user: an automation, a script with no caller
run(w, 5)
check("an arming with no user and no AUTO record is UNKNOWN", w.state(ORG_T).startswith("UNKNOWN;") and w.state(ORIGIN) == "ORIGIN_UNKNOWN", f"{w.state(ORG_T)} {w.state(ORIGIN)}")
run(w, 120)
check("the real schedule gate disarms it with the reason ORIGIN_UNKNOWN in words", w.state(FP_ARMED) == "off" and "ORIGIN_UNKNOWN" in w.state(FP_LAST) and "who booked" in w.state(FP_LAST), f"{w.state(FP_ARMED)} {w.state(FP_LAST)}")
w, ha = world(evidence=False)
w.set(FP_ARMED, "on")
run(w, 120)
check("with the evidence missing the gate still disarms an unrecorded booking", w.state(FP_ARMED) == "off")


w, ha = given()
auto_booking(w, ha)
check("an arming with no user but the exact AUTO record (written first) keeps the AUTO origin: AUTO", w.state(ORIGIN) == "AUTO" and w.state(ORG_T).startswith("AUTO;"), f"{w.state(ORIGIN)} {w.state(ORG_T)}")
run(w, 200)
check("an AUTO booking under a valid permission and READY passes the gate", w.state(G_FP) == "CLEAR" and w.state(FP_ARMED) == "on", f"{w.state(G_FP)} {w.state(FP_ARMED)}")
w.set(READY, "START_GATE_BLOCKED")
check("readiness lost: AUTO_NOT_READY", w.state(ORIGIN) == "AUTO_NOT_READY", w.state(ORIGIN))
run(w, 120)
check("the gate disarms it (AUTO_NOT_READY in words)", w.state(FP_ARMED) == "off" and "AUTO_NOT_READY" in w.state(FP_LAST), f"{w.state(FP_ARMED)} {w.state(FP_LAST)}")
w, ha = given()
auto_booking(w, ha)
off_ok = True
call(ha, w, "ecco_auto_perm_count_run", user=None, function="free_power", energy_wh=3000)
check("a permission that reads USED_UP because of the very run that was booked still reads AUTO (the limits were enforced at the booking)", w.state(PERM) == "USED_UP" and w.state(ORIGIN) == "AUTO", f"{w.state(PERM)} {w.state(ORIGIN)}")
w.set(ON, "off")
check("the permission turned off under an AUTO booking: AUTO_PERMISSION", w.state(ORIGIN) == "AUTO_PERMISSION", w.state(ORIGIN))
run(w, 120)
check("the gate disarms it", w.state(FP_ARMED) == "off" and "AUTO_PERMISSION" in w.state(FP_LAST), f"{w.state(FP_ARMED)} {w.state(FP_LAST)}")
w, ha = given()
auto_booking(w, ha, number=7)
check("an AUTO record of another permission number does not match: ORIGIN_UNKNOWN", w.state(ORIGIN) == "ORIGIN_UNKNOWN", w.state(ORIGIN))
w, ha = given()
w.set(ORG_T, f"AUTO;1;{int(S.parse_local(w.state(FP_START)))};2500;30;0")
w.set(FP_ARMED, "on")
run(w, 5)
check("an arming with an AUTO record that differs in the power: the recording automation does not keep it (UNKNOWN is recorded)", w.state(ORIGIN) == "ORIGIN_UNKNOWN" and w.state(ORG_T).startswith("UNKNOWN;"), f"{w.state(ORIGIN)} {w.state(ORG_T)}")
for label, rec in (("power", "AUTO;1;{st};2500;30;0"), ("minutes", "AUTO;1;{st};3000;45;0"), ("start", "AUTO;1;{st2};3000;30;0"), ("number", "AUTO;9;{st};3000;30;0")):
    w, ha = given()
    w.set(FP_ARMED, "on")
    run(w, 5)
    st = int(S.parse_local(w.state(FP_START)))
    w.set(ORG_T, rec.format(st=st, st2=st + 300))
    check(f"the origin SENSOR on its own: an AUTO record that differs in the {label} reads ORIGIN_UNKNOWN", w.state(ORIGIN) == "ORIGIN_UNKNOWN", w.state(ORIGIN))
w, ha = given()
w.set(FP_ARMED, "on")
run(w, 5)
st = int(S.parse_local(w.state(FP_START)))
w.set(ORG_T, f"AUTO;1;{st};3000;30;0")
w.set(READY, "READY")
check("and the exact record reads AUTO (power 3000 as booked, 30 minutes as booked)", w.state(ORIGIN) == "AUTO", w.state(ORIGIN))
for junk in ("", "AUTO", "AUTO;1;2", "OWNER", "OWNER;abc", "banana;1;2;3;4;5", "AUTO;1;1;1;1;1;1"):
    w, ha = given()
    w.set(FP_ARMED, "on")
    w.set(ORG_T, junk)
    check(f"a junk origin record {junk!r} is ORIGIN_UNKNOWN", w.state(ORIGIN) == "ORIGIN_UNKNOWN", w.state(ORIGIN))
# restart: the saved OWNER record with the same start counts; an AUTO booking is disarmed at the start
w, ha = given()
w.state_ctx = {"user_id": OWNER}
w.set(FP_ARMED, "on")
w.state_ctx = None
run(w, 5)
saved = snapshot(w)
w2, ha2 = world(restore=saved, start=S.local_str(w.t + 1800), evidence=True)
check("a restart restores the armed helper and its OWNER record together: the origin still reads OWNER", w2.state(FP_ARMED) == "on" and w2.state(ORIGIN) == "OWNER", f"{w2.state(FP_ARMED)} {w2.state(ORIGIN)}")
check("and the gate leaves the owner's booking alone", w2.state(FP_ARMED) == "on" and w2.state(G_FP) == "CLEAR", w2.state(G_FP))
w, ha = given()
auto_booking(w, ha)
saved = snapshot(w)
w2, ha2 = world(restore=saved, start=S.local_str(w.t + 1800), evidence=True)
check("a restart with an AUTO booking in place: the booking is DISARMED at the start and the permission reads SUSPENDED", w2.state(FP_ARMED) == "off" and w2.state(PERM) == "SUSPENDED" and "DISARMED" in w2.state(RESULT), f"{w2.state(FP_ARMED)} {w2.state(PERM)} {w2.state(RESULT)}")
w, ha = given(with_gate=False)
w.set(D_ARMED, "on")
run(w, 5)
check("the Dump side: a booking with no user is UNKNOWN too", w.state("input_text.ecco_auto_origin_dump").startswith("UNKNOWN;") and w.state(ORIGIN_D) == "ORIGIN_UNKNOWN", f"{w.state('input_text.ecco_auto_origin_dump')} {w.state(ORIGIN_D)}")
w, ha = given(with_gate=False)
w.set(D_ARMED, "on")
run(w, 5)
w.set("input_text.ecco_auto_origin_dump", "AUTO;1;1;1;1;0")
check("a Dump booking that claims to be AUTO reads AUTO_PERMISSION (parked)", w.state(ORIGIN_D) == "AUTO_PERMISSION", w.state(ORIGIN_D))

# ===========================================================================================================================
print("[6] mutation")


def battery(pk: dict, gate: dict | None = None) -> list[str]:
    bad: list[str] = []
    try:
        w, ha = world(pk, gate)
        propose(ha, w, user=None)
        if w.state("input_text.ecco_auto_perm_free_power_pending") != "":
            bad.append("propose needs the owner")
        propose(ha, w, power_w=3500)
        if w.state("input_text.ecco_auto_perm_free_power_pending") != "":
            bad.append("power within proven")
        propose(ha, w, function="dump")
        if w.state("input_text.ecco_auto_perm_dump_pending") != "":
            bad.append("dump parked (propose)")
        propose(ha, w, valid_hours=900)
        if w.state("input_text.ecco_auto_perm_free_power_pending") != "":
            bad.append("valid hours cap")
        propose(ha, w, minutes=500)
        if w.state("input_text.ecco_auto_perm_free_power_pending") != "":
            bad.append("minutes cap")
        propose(ha, w, lead_min=5)
        if w.state("input_text.ecco_auto_perm_free_power_pending") != "":
            bad.append("lead floor")
        w, ha = world(pk, gate)
        propose(ha, w)
        w.set("input_number.ecco_auto_ev_free_power_power_w", "2000.0")
        give(ha, w)
        if w.state(PERM) != "OFF":
            bad.append("power within proven at the give")
        w, ha = world(pk, gate)
        propose(ha, w)
        give(ha, w, user=OTHER)
        if w.state(PERM) != "OFF":
            bad.append("give needs the owner")
        run(w, 130)
        give(ha, w)
        if w.state(PERM) != "OFF":
            bad.append("proposal staleness")
        w, ha = world(pk, gate)
        set_evidence(w, lvl="SUPERVISED")
        propose(ha, w)
        if w.state("input_text.ecco_auto_perm_free_power_pending") != "":
            bad.append("evidence needed")
        w, ha = world(pk, gate)
        propose(ha, w)
        give(ha, w, fn="dump")
        if w.state(PERM_D) != "OFF" or w.state(PERM) != "OFF":
            bad.append("dump parked (give)")
        w, ha = given(pk=pk, gate=gate)
        if w.state(PERM) != "VALID":
            bad.append("control give")
        run(w, 25 * 3600)
        if w.state(PERM) != "EXPIRED":
            bad.append("expiry")
        w, ha = given(pk=pk, gate=gate)
        w.clock_offset = -3 * 3600.0
        if w.state(PERM) == "VALID":
            bad.append("clock back")
        w, ha = given(pk=pk, gate=gate)
        saved = snapshot(w)
        run(w, 600)
        w2, ha2 = world(pk, gate, restore=saved, start=S.local_str(w.t), evidence=True)
        if w2.state(PERM) == "VALID":
            bad.append("restart rule")
        resume(ha2, w2, user=OTHER)
        if "resumed" in w2.state(RESULT).lower() and w2.state(RESULT).startswith("OK"):
            bad.append("resume needs the owner")
        resume(ha2, w2)
        if w2.state(PERM) == "VALID":
            bad.append("resume marks the day used")
        w, ha = given(pk=pk, gate=gate)
        call(ha, w, "ecco_auto_perm_count_run", user=None, function="free_power", energy_wh=3000)
        if w.state(PERM) != "USED_UP":
            bad.append("daily limits")
        w, ha = given(pk=pk, gate=gate)
        w.states.pop("sensor.ecco_auto_boot_probe")
        w.set("sensor.ecco_auto_boot_probe", "up")
        if w.state(PERM) == "VALID":
            bad.append("the marker rule alone (a template reload)")
        w, ha = given(pk=pk, gate=gate)
        saved = snapshot(w)
        w2, ha2 = world(pk, gate, restore=saved, start="2026-12-28 09:00:00", evidence=True)
        run(w2, 4 * 3600)
        if w2.state(PERM) == "VALID":
            bad.append("a host that boots with its clock behind must not turn valid by itself")
        w, ha = given(pk=pk, gate=gate)
        call(ha, w, "ecco_auto_perm_count_run", user=None, function="free_power", energy_wh=3000, day="2026-12-29")
        if w.state(PERM) != "VALID":
            bad.append("a run counted for tomorrow leaves today alone")
        run(w, 16 * 3600)
        if w.state(PERM) != "USED_UP":
            bad.append("a run counted for tomorrow uses up tomorrow")
        w, ha = given(pk=pk, gate=gate)
        w.set("input_number.ecco_auto_perm_free_power_runs_per_day", "3.0")
        call(ha, w, "ecco_auto_perm_count_run", user=None, function="free_power", energy_wh=1000)
        call(ha, w, "ecco_auto_perm_count_run", user=None, function="free_power", energy_wh=1000, day="2026-12-29")
        call(ha, w, "ecco_auto_perm_count_run", user=None, function="free_power", energy_wh=1000, day="2026-12-29")
        if w.state("input_text.ecco_auto_perm_free_power_next_day") != "2026-12-29" or w.state("input_number.ecco_auto_perm_free_power_runs_next") != "2.0" or w.state(PERM) != "VALID":
            bad.append("both days are kept in their own counters, a second run for tomorrow is added to tomorrow's counter")
        w.set("input_number.ecco_auto_perm_free_power_runs_per_day", "2.0")
        run(w, 16 * 3600)
        if w.state(PERM) != "USED_UP":
            bad.append("both days: the second counter carries the new today (read for the runs alone)")
        w, ha = given(pk=pk, gate=gate)
        set_evidence(w, lvl="SUPERVISED")
        if w.state(PERM) == "VALID":
            bad.append("evidence tie")
        w, ha = given(pk=pk, gate=gate)
        auto_booking(w, ha)
        off(ha, w)
        if w.state(FP_ARMED) != "off":
            bad.append("off disarms auto")
        w, ha = given(pk=pk, gate=gate)
        w.state_ctx = {"user_id": OWNER}
        w.set(FP_ARMED, "on")
        w.state_ctx = None
        run(w, 5)
        off(ha, w)
        if w.state(FP_ARMED) != "on":
            bad.append("off leaves owner booking")
        if w.state(ORIGIN) != "OWNER":
            bad.append("owner origin")
        w, ha = given(pk=pk, gate=gate)
        w.set(FP_ARMED, "on")
        run(w, 5)
        if w.state(ORIGIN) == "OWNER" or w.state(ORIGIN) == "AUTO":
            bad.append("no user is not owner")
        run(w, 120)
        if w.state(FP_ARMED) != "off":
            bad.append("gate disarms unknown origin")
        w, ha = given(pk=pk, gate=gate)
        w.state_ctx = {"user_id": OWNER}
        w.set(FP_ARMED, "on")
        w.state_ctx = None
        run(w, 5)
        w.set(FP_ARMED, "off")
        run(w, 5)
        if w.state(ORG_T) != "":
            bad.append("a cancel clears the origin")
        w.set(FP_ARMED, "on")
        run(w, 5)
        if w.state(ORIGIN) in ("OWNER", "AUTO"):
            bad.append("no re-arm under an old OWNER record")
        w, ha = given(pk=pk, gate=gate)
        st = int(S.parse_local(w.state(FP_START)))
        w.set(ORG_T, f"OWNER;{st + 300}")
        w.set(FP_ARMED, "on")
        run(w, 5)
        if w.state(ORIGIN) in ("OWNER", "AUTO"):
            bad.append("an OWNER record is kept only for the same start")
        w, ha = given(pk=pk, gate=gate)
        st = int(S.parse_local(w.state(FP_START)))
        w.set(ORG_T, f"OWNER;{st}")
        w.set(FP_ARMED, "on")
        run(w, 5)
        if w.state(ORIGIN) != "OWNER":
            bad.append("a restore keeps an OWNER record for the same start")
        w, ha = given(pk=pk, gate=gate)
        auto_booking(w, ha)
        if w.state(ORIGIN) != "AUTO":
            bad.append("auto origin")
        w.set(ON, "off")
        if w.state(ORIGIN) == "AUTO":
            bad.append("auto needs the permission")
        w, ha = given(pk=pk, gate=gate)
        auto_booking(w, ha, ready="NOT_READY")
        w.set(READY, "NOT_READY")
        if w.state(ORIGIN) == "AUTO":
            bad.append("auto needs readiness")
        w, ha = given(pk=pk, gate=gate)
        auto_booking(w, ha)
        saved = snapshot(w)
        w2, ha2 = world(pk, gate, restore=saved, start=S.local_str(w.t + 1800), evidence=True, with_gate=False)
        if w2.state(FP_ARMED) != "off":
            bad.append("start disarms auto")
        for rec in ("AUTO;1;{st};2500;30;0", "AUTO;1;{st};3000;45;0", "AUTO;1;{st2};3000;30;0", "AUTO;9;{st};3000;30;0"):
            w, ha = given(pk=pk, gate=gate)
            w.set(FP_ARMED, "on")
            run(w, 5)
            st = int(S.parse_local(w.state(FP_START)))
            w.set(ORG_T, rec.format(st=st, st2=st + 300))
            if w.state(ORIGIN) in ("AUTO", "OWNER"):
                bad.append("auto record must match every field: " + rec[:12])
    except Exception as exc:
        bad.append(f"raised {type(exc).__name__}: {exc}"[:90])
    return bad


ctl = battery(PKG)
check("control: the unmutated packages pass the whole battery", ctl == [], str(ctl))
PM = [
    ("the restart rule is removed", "          {%- elif res <= boot or res < given -%}SUSPENDED\n          {%- elif not is_state('sensor.ecco_auto_evidence_free_power', 'LEFT_ALONE') -%}SUSPENDED", "          {%- elif not is_state('sensor.ecco_auto_evidence_free_power', 'LEFT_ALONE') -%}SUSPENDED"),
    ("the evidence tie is removed", "          {%- elif not is_state('sensor.ecco_auto_evidence_free_power', 'LEFT_ALONE') -%}SUSPENDED\n          {%- elif runs >= rpd or wh >= en -%}USED_UP\n          {%- else -%}VALID{%- endif -%}\n\n      - name: ECCO Auto Permission Dump", "          {%- elif runs >= rpd or wh >= en -%}USED_UP\n          {%- else -%}VALID{%- endif -%}\n\n      - name: ECCO Auto Permission Dump"),
    ("a permission never expires", "          {%- elif until <= nowt -%}EXPIRED\n          {%- elif res <= boot or res < given -%}SUSPENDED\n          {%- elif not is_state('sensor.ecco_auto_evidence_free_power', 'LEFT_ALONE') -%}SUSPENDED", "          {%- elif res <= boot or res < given -%}SUSPENDED\n          {%- elif not is_state('sensor.ecco_auto_evidence_free_power', 'LEFT_ALONE') -%}SUSPENDED"),
    ("a clock that went back is accepted", "          {%- elif given > nowt or res > nowt -%}INVALID\n          {%- elif until <= nowt -%}EXPIRED\n          {%- elif res <= boot or res < given -%}SUSPENDED\n          {%- elif not is_state('sensor.ecco_auto_evidence_free_power', 'LEFT_ALONE') -%}SUSPENDED", "          {%- elif until <= nowt -%}EXPIRED\n          {%- elif res <= boot or res < given -%}SUSPENDED\n          {%- elif not is_state('sensor.ecco_auto_evidence_free_power', 'LEFT_ALONE') -%}SUSPENDED"),
    ("the daily limit is not read", "          {%- elif not is_state('sensor.ecco_auto_evidence_free_power', 'LEFT_ALONE') -%}SUSPENDED\n          {%- elif runs >= rpd or wh >= en -%}USED_UP\n          {%- else -%}VALID{%- endif -%}\n\n      - name: ECCO Auto Permission Dump", "          {%- elif not is_state('sensor.ecco_auto_evidence_free_power', 'LEFT_ALONE') -%}SUSPENDED\n          {%- else -%}VALID{%- endif -%}\n\n      - name: ECCO Auto Permission Dump"),
    ("the proposal never goes stale", "{%- elif pend_at <= 0 or nowt - pend_at > 120 or nowt < pend_at -%}PROPOSAL_STALE", "{%- elif pend_at <= 0 -%}PROPOSAL_STALE"),
    ("a power above the proven power is accepted at the give", "{%- elif not (pw > 0 and pw <= proven) -%}POWER_ABOVE_PROVEN\n            {%- elif not (vh >= 1 and vh <= 720 and f_min >= 0", "{%- elif not (pw > 0) -%}POWER_ABOVE_PROVEN\n            {%- elif not (vh >= 1 and vh <= 720 and f_min >= 0"),
    ("a power above the proven power is accepted at the proposal", "{%- elif not (pw > 0 and pw <= proven) -%}POWER_ABOVE_PROVEN\n            {%- elif not (mins >= 15 and mins <= 240) -%}MINUTES_INVALID", "{%- elif not (pw > 0) -%}POWER_ABOVE_PROVEN\n            {%- elif not (mins >= 15 and mins <= 240) -%}MINUTES_INVALID"),
    ("Off also disarms an OWNER booking", "                      - condition: template\n                        value_template: \"{{ states('input_text.ecco_auto_origin_free_power').startswith('AUTO;') }}\"\n                    sequence:\n                      - action: input_boolean.turn_off\n                        target:\n                          entity_id: input_boolean.ecco_free_power_schedule_armed\n              - action: input_text.set_value\n                target:\n                  entity_id: input_text.ecco_auto_perm_free_power_ledger", "                    sequence:\n                      - action: input_boolean.turn_off\n                        target:\n                          entity_id: input_boolean.ecco_free_power_schedule_armed\n              - action: input_text.set_value\n                target:\n                  entity_id: input_text.ecco_auto_perm_free_power_ledger"),
    ("the resume does not mark the day used", "                  - action: input_number.set_value\n                    target:\n                      entity_id: input_number.ecco_auto_perm_free_power_runs_today\n                    data:\n                      value: \"{{ rpd }}\"\n", "                  - action: input_number.set_value\n                    target:\n                      entity_id: input_number.ecco_auto_perm_free_power_runs_today\n                    data:\n                      value: 0\n"),
    ("the boot marker comparison is removed (the second layer alone is left)", "{%- elif res <= boot or res < given -%}SUSPENDED\n          {%- elif not is_state('sensor.ecco_auto_evidence_free_power', 'LEFT_ALONE') -%}SUSPENDED\n          {%- elif runs >= rpd or wh >= en -%}USED_UP\n          {%- else -%}VALID{%- endif -%}\n\n      - name: ECCO Auto Permission Dump", "{%- elif res < given -%}SUSPENDED\n          {%- elif not is_state('sensor.ecco_auto_evidence_free_power', 'LEFT_ALONE') -%}SUSPENDED\n          {%- elif runs >= rpd or wh >= en -%}USED_UP\n          {%- else -%}VALID{%- endif -%}\n\n      - name: ECCO Auto Permission Dump"),
    ("the second layer of the restart rule is removed (the start automation no longer writes resumed-at)", "                data:\n                  timestamp: \"{{ fp_given - 60 }}\"", "                data:\n                  timestamp: \"{{ fp_given + 60 }}\""),
    ("a counted day is not kept per date (the second counter is never used)", "{%- elif d2 == d -%}2\n            {%- elif d1 in ['', 'unknown', 'unavailable'] or d1 < today -%}1", "{%- elif d1 in ['', 'unknown', 'unavailable'] or d1 < today -%}1"),
    ("today's runs ignore the counter that carries today", "(states('input_number.ecco_auto_perm_free_power_runs_next') | float(0)) if d2 == today else 0)", "0 if d2 == today else 0)"),
    ("anyone can resume", "          refusal: >-\n            {%- if fn not in ['free_power', 'dump'] -%}BAD_FUNCTION\n            {%- elif fn == 'dump' -%}DUMP_PARKED\n            {%- elif not owner_ok -%}NOT_OWNER\n            {%- elif not ok_confirm -%}CONFIRM_NEEDED", "          refusal: >-\n            {%- if fn not in ['free_power', 'dump'] -%}BAD_FUNCTION\n            {%- elif fn == 'dump' -%}DUMP_PARKED\n            {%- elif not ok_confirm -%}CONFIRM_NEEDED"),
    ("AUTO needs no valid permission", "            {%- if states('sensor.ecco_auto_permission_free_power') not in ['VALID', 'USED_UP'] -%}AUTO_PERMISSION\n            {%- elif not is_state('sensor.ecco_auto_ready_free_power', 'READY') -%}AUTO_NOT_READY\n            {%- else -%}AUTO{%- endif -%}", "            {%- if not is_state('sensor.ecco_auto_ready_free_power', 'READY') -%}AUTO_NOT_READY\n            {%- else -%}AUTO{%- endif -%}"),
    ("AUTO needs no readiness", "            {%- elif not is_state('sensor.ecco_auto_ready_free_power', 'READY') -%}AUTO_NOT_READY\n            {%- else -%}AUTO{%- endif -%}", "            {%- else -%}AUTO{%- endif -%}"),
    ("an AUTO record need not match the power", "p[2] | int(0) == start and p[3] | int(0) == pw and p[4] | int(0) == mins -%}", "p[2] | int(0) == start and p[4] | int(0) == mins -%}"),
    ("an arming with no user is recorded OWNER", "value: \"{{ ('OWNER;' ~ fp_start) if (uid != '' or fp_owner_same) else ('UNKNOWN;' ~ fp_start) }}\"", "value: \"{{ ('OWNER;' ~ fp_start) }}\""),
    ("a cancel does not clear the origin", "          - conditions:\n              - condition: trigger\n                id: fp_off\n", "          - conditions:\n              - condition: template\n                value_template: \"{{ false }}\"\n"),
    ("an OWNER record is kept for any start", "fp_owner_same: \"{{ fp_p[0] == 'OWNER' and fp_p | length == 2 and (fp_p[1] | int(0)) == fp_start }}\"", "fp_owner_same: \"{{ fp_p[0] == 'OWNER' }}\""),
    ("an OWNER record is never kept", "(uid != '' or fp_owner_same)", "(uid != '')"),
    ("the Home Assistant start leaves an AUTO booking armed", "                value_template: \"{{ states('input_text.ecco_auto_origin_free_power').startswith('AUTO;') }}\"\n            sequence:\n              - action: input_boolean.turn_off", "                value_template: \"{{ false }}\"\n            sequence:\n              - action: input_boolean.turn_off"),
]
for label, pk in T.mutants(TEXT, PM):
    got = battery(pk)
    check(f"mutant caught: {label}", bool(got), "the whole battery passed")
# the Dump give mutants: remove the parking from give and from propose
for label, edit in (("Dump give is allowed", ("            {%- elif fn == 'dump' -%}DUMP_PARKED\n            {%- elif not owner_ok -%}NOT_OWNER\n            {%- elif pend | length != 9", "            {%- elif not owner_ok -%}NOT_OWNER\n            {%- elif pend | length != 9")),
                    ("Dump propose is allowed", ("            {%- elif fn == 'dump' -%}DUMP_PARKED\n            {%- elif not owner_ok -%}NOT_OWNER\n            {%- elif not is_state('sensor.ecco_auto_evidence_free_power', 'LEFT_ALONE') -%}EVIDENCE_TOO_LOW", "            {%- elif not owner_ok -%}NOT_OWNER\n            {%- elif not is_state('sensor.ecco_auto_evidence_free_power', 'LEFT_ALONE') -%}EVIDENCE_TOO_LOW"))):
    for lbl, pk in T.mutants(TEXT, [(label, edit[0], edit[1])]):
        got = battery(pk)
        check(f"mutant caught: {label}", bool(got), "the whole battery passed")
GM = [
    ("the gate ignores an unknown origin (Free Power)", "          {%- elif is_state('input_boolean.ecco_free_power_schedule_armed', 'on') and not (states('sensor.ecco_auto_origin_free_power') in ['OWNER', 'AUTO']) -%}\n            {{ states('sensor.ecco_auto_origin_free_power') if states('sensor.ecco_auto_origin_free_power') in ['AUTO_PERMISSION', 'AUTO_NOT_READY'] else 'ORIGIN_UNKNOWN' }}\n", ""),
]
for label, gk in T.mutants(GATE_TEXT, GM):
    got = battery(PKG, gk)
    check(f"gate mutant caught: {label}", bool(got), "the whole battery passed")

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED in the standing permission:")
    for failure in FAILURES:
        print("  -", failure)
    sys.exit(1)
print("all the standing permission checks passed")
