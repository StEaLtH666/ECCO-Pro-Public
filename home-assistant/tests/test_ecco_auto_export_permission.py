"""Offline suite for the export permission record (home-assistant/packages/ecco_export_permission.yaml) and its wiring into the schedule gate: work item A3, gate G10.

The record holds the export figure the OWNER confirmed from his network paperwork and compares it with the dongle's maximum grid export and power ceiling; the schedule gate refuses a Dump
to Grid start unless it reads CONFIRMED. No figure is hard-coded anywhere. This suite runs the REAL package YAMLs on the FPS1 interpreter (_ha_script_sim.py, unchanged):

  [0] static     shape, the only services, the only helpers written, no `initial`, ASCII / LF, every dongle entity read exists in the firmware, the site render, the gate header
  [1] state      the state sensor against an independent model over a grid of ticks, figures, stamps, limits and ceilings (every field missing, not a number, stale or contradictory)
  [2] confirm    only the owner's own call confirms; typed twice; basis; letter date; dongle numbers read and at or below the figure; every refusal changes nothing
  [3] untick     a changed dongle limit clears the tick for good; a reboot (change from unavailable) does not; a restored backup on a changed dongle reads MISMATCH
  [4] gate       the schedule gate refuses a Dump start for NOT_CONFIRMED, MISMATCH and every unreadable state (the real gate package), and the older Dump reasons keep their order
  [5] end to end the REAL Dump to Grid schedule package and the model of the dongle's start gate: unconfirmed = disarmed and nothing pressed; confirmed = the run presses; a limit raised after
                 arming disarms; the Free Power gate is untouched
  [6] mutation   in-memory mutants of both packages, each caught

Test-only. No Home Assistant, no network, no hardware. I/O: reads repo files.
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_ecco_auto_support as T  # noqa: E402
from test_ecco_auto_support import ROOT, OWNER, OTHER, S, call, new_world, run, walk  # noqa: E402


FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))

import _ha_dump_sim as D  # noqa: E402
import ecco_site_render as render  # noqa: E402

PKG_REL = "home-assistant/packages/ecco_export_permission.yaml"
TEXT, PKG = T.load_pkg("ecco_export_permission.yaml")
GATE_TEXT, GATE = T.load_pkg("ecco_schedule_gate.yaml")
_EVT, EVID = T.load_pkg("ecco_auto_evidence.yaml")
DUMP_TEXT, DUMP = T.load_pkg("ecco_dump_to_grid_schedule.yaml")
RAW = (ROOT / PKG_REL).read_bytes()
FW_TEXT = (ROOT / "firmware" / "ecco_clock_dongle_stage3_4_free_power.yaml").read_text(encoding="utf-8")

STATE = "sensor.ecco_export_permission_state"
NOTE = "sensor.ecco_export_permission_note"
RESULT = "input_text.ecco_export_permission_result"
TICK = "input_boolean.ecco_export_permission_ticked"
FIG = "input_number.ecco_export_permission_figure_w"
FIG_S = "input_number.ecco_export_permission_figure_stamp_w"
LIM_S = "input_number.ecco_export_permission_limit_stamp_w"
CEIL_S = "input_number.ecco_export_permission_ceiling_stamp_w"
BASIS = "input_text.ecco_export_permission_basis"
LDATE = "input_text.ecco_export_permission_letter_date"
OWNER_ID = "input_text.ecco_auto_owner_user_id"
P = "ecco_clock_dongle_"
MAXEXP = f"number.{P}dump_to_grid_max_grid_export"
CEIL = f"number.{P}dump_to_grid_power_ceiling"
LATCH = "binary_sensor.ecco_recovery_latch"
G_D = "sensor.ecco_schedule_gate_dump"
G_FP = "sensor.ecco_schedule_gate_free_power"
D_ARMED = "input_boolean.ecco_dump_to_grid_schedule_armed"
FP_ARMED = "input_boolean.ecco_free_power_schedule_armed"
D_LAST = "input_text.ecco_dump_to_grid_schedule_last_result"
PROVEN = "input_number.ecco_dump_supervised_proven_w"
D_POWER = "input_number.ecco_dump_to_grid_schedule_power"
GENTLE = [f"binary_sensor.{P}gentle_charge_{x}" for x in ("active", "snapshot_valid", "operation_in_progress", "operator_needed")]
DUMP_FL = [f"binary_sensor.{P}dump_to_grid_{x}" for x in ("active", "snapshot_valid", "operation_in_progress")]
FP_FL = [f"binary_sensor.{P}free_power_{x}" for x in ("active", "snapshot_valid", "operation_in_progress")]

NEW_REASONS = ("EXPORT_NOT_CONFIRMED", "EXPORT_MISMATCH", "EXPORT_UNREADABLE")


def world(extra=(), owner=OWNER, m="2500.0", c="2500.0", start="2026-12-28 10:00:00"):
    w, ha = new_world([PKG, EVID, GATE, *extra], start=start)
    w.set(MAXEXP, m)
    w.set(CEIL, c)
    if owner is not None:
        w.set(OWNER_ID, owner)
    w.set(LATCH, "off")
    for e in GENTLE + DUMP_FL + FP_FL:
        w.set(e, "off")
    w.set(PROVEN, "3000.0")
    w.set(D_POWER, "2000.0")
    w.set(D_ARMED, "off")
    w.set(FP_ARMED, "off")
    w.set("input_datetime.ecco_free_power_schedule_start", S.local_str(w.t + 8 * 3600))
    w.set("input_datetime.ecco_dump_to_grid_schedule_start", S.local_str(w.t + 8 * 3600))
    w.set(D_LAST, "")
    w.set("input_text.ecco_free_power_schedule_last_result", "")
    w.set("sensor.ecco_auto_origin_free_power", "OWNER")       # the origin record belongs to ecco_auto_permission.yaml (work item A7); a gate that reads it finds an owner booking here
    w.set("sensor.ecco_auto_origin_dump", "OWNER")
    ha.start()
    return w, ha


def confirm(ha, w, user=OWNER, **kw):
    fields = dict(figure_w=3000, figure_again_w=3000, basis="G99 letter from the network operator", letter_date="2026-12-01", confirm=True)
    fields.update(kw)
    return call(ha, w, "ecco_export_permission_confirm", user=user, **fields)


# ===========================================================================================================================
print("[0] static")
check("top-level keys are exactly the helpers, the template sensors, the scripts and the automation", set(PKG) == {"input_number", "input_text", "input_boolean", "input_datetime", "template", "script", "automation"}, str(sorted(PKG)))
SERVICES = sorted({n["action"] for n in walk(PKG) if isinstance(n, dict) and "action" in n})
check("the only services are helper writes", SERVICES == ["input_boolean.turn_off", "input_boolean.turn_on", "input_datetime.set_datetime", "input_number.set_value", "input_text.set_value"], str(SERVICES))
targets = sorted({n["target"]["entity_id"] for n in walk(PKG) if isinstance(n, dict) and "action" in n and "target" in n})
check("every service writes only this package's own helpers", all(re.fullmatch(r"input_(text|number|datetime|boolean)\.ecco_export_permission_[a-z_]+", t) for t in targets), str(targets))
on_calls = [n["target"]["entity_id"] for n in walk(PKG) if isinstance(n, dict) and n.get("action") == "input_boolean.turn_on"]
check("the only turn_on is the tick, written last, by the confirm script", on_calls == [TICK] and "turn_on" not in str(PKG["automation"]), str(on_calls))
low = re.sub(r"(?m)^\s*#.*$", "", TEXT).lower()
bad = [t for t in ("button.press", "switch.", "select.select_option", "esphome.", "script.turn_on", "script.ecco_", "homeassistant.", "persistent_notification", "start_dump", "schedule_armed", "dump_to_grid_schedule") if t in low]
if re.search(r"(?<![a-z_])number\.set_value", low):
    bad.append("number.set_value on a dongle number")
check("no button, dongle number write, switch, ESPHome call, script call or schedule helper outside comments", not bad, str(bad))
check("no helper carries `initial` and no figure is hard-coded (no 3000, 3680, 8000, 2900 in the code)", not any(isinstance(n, dict) and "initial" in n for n in walk(PKG))
      and not re.findall(r"\b(3000|3680|3700|8000|2900|2500)\b", re.sub(r"(?m)^\s*#.*$", "", TEXT)))
check("ASCII only, LF only, no tab, no IP address", all(b < 128 for b in RAW) and b"\r" not in RAW and b"\t" not in RAW and not re.search(rb"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", RAW))
for need in ("NOT INSTALLED, NOT LIVE-PROVEN", "network paperwork", "NO figure in this file", "typed TWICE", "context.user_id", "RECALLED", "known limit", "fails closed", "NOT BUILT HERE"):
    check(f"the header states: {need!r}", need.lower() in TEXT.lower())
for name in ("Dump to Grid Max Grid Export", "Dump to Grid Power Ceiling"):
    check(f"the dongle entity '{name}' exists as an entity name of the firmware", re.search(r'name: "' + re.escape(name) + '"', FW_TEXT) is not None)
try:
    rendered, counts = render.render_text(PKG_REL, TEXT, render.parse_site({"schema": "ecco-site/1", "device_slug": "site_dongle"}), render.firmware_actions(ROOT))
    check("the site renderer accepts the package and renames every dongle entity (T-024)", "ecco_clock_dongle" not in rendered and counts.get("entity", 0) >= 2, str(counts))
except render.RenderError as exc:
    check("the site renderer accepts the package (T-024)", False, str(exc))
for need in ("EXPORT_NOT_CONFIRMED", "EXPORT_MISMATCH", "EXPORT_UNREADABLE", "fail closed", "ecco_export_permission.yaml"):
    check(f"the schedule gate header and code state: {need!r}", need in GATE_TEXT)
gate_dump = next(s for b in GATE["template"] for s in b["sensor"] if s["unique_id"] == "ecco_schedule_gate_dump")["state"]
order = [gate_dump.index(r) for r in ("RECOVERY_LATCH", "OTHER_LEASE", "POWER_CAP_UNREADABLE", "POWER_UNREADABLE", "POWER_ABOVE_CAP", "EXPORT_NOT_CONFIRMED", "EXPORT_MISMATCH", "EXPORT_UNREADABLE", "CLEAR")]
check("the Dump gate keeps its older reasons first and in their order; the export reasons come after them, then CLEAR", order == sorted(order), str(order))
gate_fp = next(s for b in GATE["template"] for s in b["sensor"] if s["unique_id"] == "ecco_schedule_gate_free_power")["state"]
check("the Free Power gate does not read the export permission at all", "export_permission" not in gate_fp)

# ===========================================================================================================================
print("[1] the state sensor against a model")


def num(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def model_state(tick, f, fs, l0, c0, basis, when, m, c):
    ff = num(f) or 0.0
    if tick != "on" or not (ff > 0) or basis.strip() in ("", "unknown", "unavailable") or when.strip() in ("", "unknown", "unavailable"):
        return "NOT_CONFIRMED"
    mm = num(m)
    cc = num(c)
    mm = mm if mm is not None else -1.0
    cc = cc if cc is not None else -1.0
    if not (mm > 0) or not (cc > 0):
        return "UNREADABLE"
    if ff != (num(fs) or 0.0) or mm != (num(l0) or 0.0) or cc != (num(c0) or 0.0) or mm > ff or cc > ff:
        return "MISMATCH"
    return "CONFIRMED"


def put(w, tick="on", f="3000.0", fs="3000.0", l0="2500.0", c0="2500.0", basis="G99 letter", when="2026-12-01", m="2500.0", c="2500.0"):
    w.set(TICK, tick)
    w.set(FIG, f)
    w.set(FIG_S, fs)
    w.set(LIM_S, l0)
    w.set(CEIL_S, c0)
    w.set(BASIS, basis)
    w.set(LDATE, when)
    w.set(MAXEXP, m)
    w.set(CEIL, c)


w, ha = world()
bad_row = None
n = 0
for tick in ("on", "off", "unknown"):
    for f in ("3000.0", "0.0", "unknown", "banana", "-5", "nan"):
        for fs in ("3000.0", "2900.0", "unknown"):
            for basis in ("G99 letter", "", "unknown", "unavailable", "   "):
                for when in ("2026-12-01", "", "unknown"):
                    for m in ("2500.0", "3000.0", "3100.0", "0.0", "unknown", "unavailable", "banana", "-1", "2400.0"):
                        for c in ("2500.0", "3000.0", "3100.0", "0.0", "unavailable"):
                            put(w, tick, f, fs, "2500.0", "2500.0", basis, when, m, c)
                            n += 1
                            exp = model_state(tick, f, fs, "2500.0", "2500.0", basis, when, m, c)
                            got = w.state(STATE)
                            if got != exp and bad_row is None:
                                bad_row = f"tick={tick} f={f} fs={fs} basis={basis!r} when={when!r} m={m} c={c}: model {exp}, package {got}"
check(f"the state sensor against the model over {n} combinations (tick, figure, its stamp, basis, letter date, export limit, ceiling)", bad_row is None, bad_row or "")
for l0, c0 in (("2500.0", "2500.0"), ("2400.0", "2500.0"), ("2500.0", "2400.0"), ("unknown", "2500.0"), ("0.0", "0.0")):
    put(w, l0=l0, c0=c0)
    exp = model_state("on", "3000.0", "3000.0", l0, c0, "G99 letter", "2026-12-01", "2500.0", "2500.0")
    check(f"stamps of {l0}/{c0}: {exp}", w.state(STATE) == exp, w.state(STATE))
put(w)
check("the figure helper edited after the tick (the stamp no longer equals it) is MISMATCH", (w.set(FIG, "9000.0"), w.state(STATE))[1] == "MISMATCH")
put(w)
check("the dongle export limit above the figure is MISMATCH, never CONFIRMED", (w.set(MAXEXP, "3500.0"), w.set(LIM_S, "3500.0"), w.state(STATE))[2] == "MISMATCH")
put(w)
check("the power ceiling above the figure is MISMATCH even with a matching stamp", (w.set(CEIL, "3600.0"), w.set(CEIL_S, "3600.0"), w.state(STATE))[2] == "MISMATCH")
put(w, f="2000.0", fs="2000.0", l0="2000.0", c0="2000.0", m="2000.0", c="2000.0")
check("a lower confirmed figure works the same way (nothing is tied to any particular watts)", w.state(STATE) == "CONFIRMED", w.state(STATE))
put(w)
check("CONFIRMED says so in words", w.state(STATE) == "CONFIRMED" and "confirmed at 3000 W" in w.state(NOTE))
put(w, tick="off")
check("not confirmed says so in words", "will not start" in w.state(NOTE))
put(w, m="unavailable")
check("an unreadable limit says so in words", "cannot be read" in w.state(NOTE))
w2, ha2 = world()
check("a fresh install is NOT_CONFIRMED", w2.state(STATE) == "NOT_CONFIRMED", w2.state(STATE))

# ===========================================================================================================================
print("[2] the confirm script")
w, ha = world()
confirm(ha, w)
check("the owner's own call confirms: CONFIRMED, the figure, both stamps read from the dongle, the basis and the date", w.state(STATE) == "CONFIRMED" and w.state(FIG) == "3000.0" and w.state(FIG_S) == "3000.0"
      and w.state(LIM_S) == "2500.0" and w.state(CEIL_S) == "2500.0" and "G99" in w.state(BASIS) and w.state(LDATE) == "2026-12-01" and w.state(RESULT).startswith("OK"), f"{w.state(STATE)} {w.state(RESULT)}")
REFUSALS = [
    ("an automation (no user)", dict(user=None), "NOT_OWNER"),
    ("another user", dict(user=OTHER), "NOT_OWNER"),
    ("an empty user", dict(user=""), "NOT_OWNER"),
    ("no confirm", dict(confirm=False), "CONFIRM_NEEDED"),
    ("a figure of 999 W", dict(figure_w=999, figure_again_w=999), "FIGURE_OUT_OF_RANGE"),
    ("a figure of 0", dict(figure_w=0, figure_again_w=0), "FIGURE_OUT_OF_RANGE"),
    ("a figure that is not a number", dict(figure_w="lots", figure_again_w="lots"), "FIGURE_OUT_OF_RANGE"),
    ("a figure of 30001 W", dict(figure_w=30001, figure_again_w=30001), "FIGURE_OUT_OF_RANGE"),
    ("a negative figure", dict(figure_w=-3000, figure_again_w=-3000), "FIGURE_OUT_OF_RANGE"),
    ("a figure typed differently the second time", dict(figure_again_w=3680), "FIGURES_DIFFER"),
    ("no second figure", dict(figure_again_w=0), "FIGURES_DIFFER"),
    ("an empty basis", dict(basis=""), "BASIS_MISSING"),
    ("a basis of four characters", dict(basis="abcd"), "BASIS_MISSING"),
    ("a letter date that is not a date", dict(letter_date="soon"), "LETTER_DATE_INVALID"),
    ("a letter date in the wrong form", dict(letter_date="1/12/2026"), "LETTER_DATE_INVALID"),
    ("a letter date in the future", dict(letter_date="2027-01-01"), "LETTER_DATE_INVALID"),
    ("an empty letter date", dict(letter_date=""), "LETTER_DATE_INVALID"),
]
for label, kw, code in REFUSALS:
    w, ha = world()
    confirm(ha, w, **kw)
    check(f"{label} is refused as {code} and nothing is written", w.state(RESULT).startswith(f"REFUSED {code}") and w.state(STATE) == "NOT_CONFIRMED" and w.state(TICK) == "off" and w.state(FIG) == "0.0", w.state(RESULT))
for label, kw, code in (("the dongle export limit unreadable", dict(m="unavailable"), "DONGLE_EXPORT_LIMIT_UNREADABLE"), ("the dongle export limit 0 (not configured)", dict(m="0.0"), "DONGLE_EXPORT_LIMIT_UNREADABLE"),
                        ("the dongle power ceiling unreadable", dict(c="unknown"), "DONGLE_CEILING_UNREADABLE"), ("the dongle export limit above the figure (the 8000 W placeholder)", dict(m="8000.0"), "DONGLE_EXPORT_LIMIT_ABOVE_FIGURE"),
                        ("the dongle power ceiling above the figure", dict(c="3100.0"), "DONGLE_CEILING_ABOVE_FIGURE")):
    w, ha = world(**kw)
    confirm(ha, w)
    check(f"{label} is refused as {code}", w.state(RESULT).startswith(f"REFUSED {code}") and w.state(STATE) == "NOT_CONFIRMED", w.state(RESULT))
w, ha = world(owner=None)
confirm(ha, w)
check("with no owner id set, even a call that carries a user is refused (fail closed)", w.state(RESULT).startswith("REFUSED NOT_OWNER") and w.state(STATE) == "NOT_CONFIRMED", w.state(RESULT))
w, ha = world()
confirm(ha, w)
confirm(ha, w, figure_w=2000, figure_again_w=2000)
check("a refused re-confirm (the dongle numbers above the new figure) leaves the old confirmation as it was", w.state(RESULT).startswith("REFUSED DONGLE_EXPORT_LIMIT_ABOVE_FIGURE") and w.state(STATE) == "CONFIRMED" and w.state(FIG) == "3000.0", w.state(RESULT))
w, ha = world()
confirm(ha, w)
call(ha, w, "ecco_export_permission_clear", user=None)
check("anyone can clear the tick (taking a permission away is always allowed)", w.state(STATE) == "NOT_CONFIRMED" and w.state(RESULT).startswith("CLEARED"), w.state(STATE))
# the tick goes on last: a state read between the writes is never CONFIRMED with a half-written record
w, ha = world()
confirm(ha, w)
hist = [(t, e, v) for t, e, v in w.history if e in (TICK, FIG, FIG_S, LIM_S, CEIL_S, BASIS, LDATE)]
tick_on_at = max(i for i, h in enumerate(hist) if h[1] == TICK and h[2] == "on")
check("in the write order, the tick is turned on after the figure, both stamps, the basis and the date", all(h[1] != TICK for h in hist[tick_on_at + 1:]) and {h[1] for h in hist[:tick_on_at]} >= {FIG, FIG_S, LIM_S, CEIL_S, BASIS, LDATE})

# ===========================================================================================================================
print("[3] the untick automation")
w, ha = world()
confirm(ha, w)
w.set(MAXEXP, "unavailable")
run(w, 5)
check("the dongle going unavailable does not clear the tick (a reboot) but the state reads UNREADABLE", w.state(TICK) == "on" and w.state(STATE) == "UNREADABLE", f"{w.state(TICK)} {w.state(STATE)}")
w.set(MAXEXP, "2500.0")
run(w, 5)
check("and it reads CONFIRMED again when the same number returns (a change from unavailable does nothing)", w.state(TICK) == "on" and w.state(STATE) == "CONFIRMED", f"{w.state(TICK)} {w.state(STATE)}")
for ent, val in ((MAXEXP, "2400.0"), (MAXEXP, "2600.0"), (CEIL, "2400.0"), (CEIL, "2600.0")):
    w, ha = world()
    confirm(ha, w)
    w.set(ent, val)
    run(w, 5)
    check(f"a change of {ent.split('.')[1][len(P):]} to {val} clears the tick for good", w.state(TICK) == "off" and w.state(RESULT).startswith("CLEARED"), f"{w.state(TICK)} {w.state(RESULT)}")
    w.set(ent, "2500.0")
    run(w, 5)
    check("even when the number goes back, the tick stays off until the owner confirms again", w.state(TICK) == "off" and w.state(STATE) == "NOT_CONFIRMED", w.state(STATE))
w, ha = world()
w.set(MAXEXP, "2400.0")
run(w, 5)
check("a change with no tick on does nothing", w.state(TICK) == "off" and w.state(RESULT) in ("", "unknown"), w.state(RESULT))
w, ha = world()
confirm(ha, w)
saved = {e: v for e, v in w.states.items() if e.startswith(("input_number.ecco_export", "input_text.ecco_export", "input_boolean.ecco_export", "input_datetime.ecco_export", "input_text.ecco_auto"))}
w5, ha5 = new_world([PKG, EVID, GATE])
for e, (v, a) in saved.items():
    w5.set(e, v)
w5.set(MAXEXP, "2700.0")
w5.set(CEIL, "2500.0")
ha5.start()
check("a backup restored while the dongle holds another export limit reads MISMATCH, never CONFIRMED", w5.state(STATE) == "MISMATCH", w5.state(STATE))

# ===========================================================================================================================
print("[4] the schedule gate")


def gate_world(state_kw=None, m="2500.0", c="2500.0", power="2000.0"):
    w, ha = world(m=m, c=c)
    w.set(D_POWER, power)
    if state_kw is not None:
        put(w, **state_kw)
    return w, ha


w, ha = gate_world(None)
check("with no export permission the Dump gate reads EXPORT_NOT_CONFIRMED", w.state(G_D) == "EXPORT_NOT_CONFIRMED", w.state(G_D))
check("and the Free Power gate is CLEAR (the export permission is not its business)", w.state(G_FP) == "CLEAR", w.state(G_FP))
for kw, want in (({}, "CLEAR"), ({"tick": "off"}, "EXPORT_NOT_CONFIRMED"), ({"basis": ""}, "EXPORT_NOT_CONFIRMED"), ({"f": "9000.0"}, "EXPORT_MISMATCH"), ({"m": "2400.0"}, "EXPORT_MISMATCH"),
                 ({"m": "unavailable"}, "POWER_CAP_UNREADABLE"), ({"c": "0.0"}, "POWER_CAP_UNREADABLE"), ({"when": ""}, "EXPORT_NOT_CONFIRMED")):   # an unreadable dongle number is caught first by the older cap reason
    w, ha = gate_world(kw)
    check(f"permission state {w.state(STATE)} ({kw or 'confirmed'}): the Dump gate reads {want}", w.state(G_D) == want, w.state(G_D))
# the older reasons come first
w, ha = gate_world({})
w.set(LATCH, "on")
check("a set latch still reads RECOVERY_LATCH first", w.state(G_D) == "RECOVERY_LATCH")
w.set(LATCH, "off")
w.set(FP_FL[0], "on")
check("another lease still reads OTHER_LEASE first", w.state(G_D) == "OTHER_LEASE")
w.set(FP_FL[0], "off")
w.set(D_POWER, "9000.0")
check("a power above the cap still reads POWER_ABOVE_CAP before the export reasons", w.state(G_D) == "POWER_ABOVE_CAP", w.state(G_D))
w.set(D_POWER, "2000.0")
w.set(MAXEXP, "unavailable")
check("an unreadable export limit reads POWER_CAP_UNREADABLE (older reason) first", w.state(G_D) == "POWER_CAP_UNREADABLE", w.state(G_D))
# a missing record entity (package not installed) is never CLEAR
w0, ha0 = new_world([GATE])
w0.set(LATCH, "off")
w0.set(CEIL, "2500.0")
w0.set(MAXEXP, "2500.0")
w0.set(PROVEN, "3000.0")
w0.set(D_POWER, "2000.0")
for e in GENTLE + DUMP_FL + FP_FL:
    w0.set(e, "off")
check("without the export permission package the Dump gate fails closed (EXPORT_UNREADABLE), it is never CLEAR", w0.state(G_D) == "EXPORT_UNREADABLE", w0.state(G_D))
# the enforcement disarms an armed Dump with a plain reason
for kw, code in (({"tick": "off"}, "EXPORT_NOT_CONFIRMED"), ({"f": "9000.0"}, "EXPORT_MISMATCH")):
    w, ha = gate_world(kw)
    w.set(D_ARMED, "on")
    run(w, 10)
    check(f"arming a Dump with {code} is disarmed within seconds, with the reason in the result text", w.state(D_ARMED) == "off" and code in w.state(D_LAST), f"{w.state(D_ARMED)} {w.state(D_LAST)}")
w, ha = gate_world({})
w.set(D_ARMED, "on")
run(w, 10)
check("arming a Dump with a CONFIRMED permission stays armed", w.state(D_ARMED) == "on", w.state(D_LAST))
w.set(CEIL, "2600.0")
run(w, 120)
check("a dongle number changed after arming disarms it within two minutes (state MISMATCH, the gate cadence)", w.state(D_ARMED) == "off" and "EXPORT_" in w.state(D_LAST), f"{w.state(D_ARMED)} {w.state(D_LAST)}")

# ===========================================================================================================================
print("[5] end to end with the real Dump to Grid schedule")
START_RUN = "2026-12-28 18:00:00"


class RunD:
    """The real Dump schedule package, the gate, the export permission and the model of the dongle's Dump start gate, armed 9 minutes before the start."""

    def __init__(self, confirmed=True, start=START_RUN, m="2500.0", c="2500.0", power=2000):
        self.w = S.World(S.parse_local("2026-12-28 17:50:00"))
        T.install_filters(self.w)
        D.add_ha_filters(self.w)
        pk = [T.sim_copy(DUMP), T.sim_copy(PKG), T.sim_copy(EVID), T.sim_copy(GATE), T.STUB_ALERT]
        self.ha = S.HA(self.w, pk)
        self.d = D.DumpDongle(self.w, phase=0.0, handle_delays=(0.117,), offline_raises=True)
        w = self.w
        w.set(OWNER_ID, OWNER)
        w.set(MAXEXP, m)
        w.set(CEIL, c)
        w.set(PROVEN, "3000.0")
        w.set(LATCH, "off")
        for e in GENTLE:
            w.set(e, "off")
        w.set("input_datetime.ecco_dump_to_grid_schedule_start", start)
        w.set("input_number.ecco_dump_to_grid_schedule_duration", "60.0")
        w.set("input_number.ecco_dump_to_grid_schedule_power", f"{float(power)}")
        w.set("input_number.ecco_dump_to_grid_schedule_stop_soc", "40.0")
        w.set(D_ARMED, "off")
        w.set(D_LAST, "")
        w.set(FP_ARMED, "off")
        w.set("sensor.ecco_plan_export_hold", "clear")
        w.set("sensor.ecco_plan_effective_reserve", "20")
        w.set("sensor.ecco_auto_origin_dump", "OWNER")
        w.set("sensor.ecco_auto_origin_free_power", "OWNER")
        self.start_ts = S.parse_local(start)
        self.ha.start()
        if confirmed:
            self.ha.start_script("ecco_export_permission_confirm", dict(figure_w=3000, figure_again_w=3000, basis="G99 letter from the network operator", letter_date="2026-12-01", confirm=True, context={"user_id": OWNER}))
            w.run_until(w.t + 30)
        w.run_until(S.parse_local("2026-12-28 17:51:00"))
        w.set(D_ARMED, "on")

    def until(self, secs_after_start: float):
        self.w.run_until(self.start_ts + secs_after_start)
        return self

    def passed(self):
        return sum(1 for _, o in self.d.presses if o == "PASSED")


r = RunD(confirmed=False).until(30)
check("e2e: an unconfirmed export permission disarms the real Dump schedule and nothing is pressed", r.w.state(D_ARMED) == "off" and "EXPORT_NOT_CONFIRMED" in r.w.state(D_LAST) and not r.d.presses, f"{r.w.state(D_ARMED)} {r.w.state(D_LAST)} {r.d.presses}")
r = RunD(confirmed=True).until(30)
check("e2e (control): a confirmed permission lets the same schedule start: one press, accepted by the dongle's gate", r.w.state(D_ARMED) in ("off", "on") and r.passed() == 1, f"{r.d.presses} {r.w.state(D_LAST)}")
r = RunD(confirmed=True)
r.w.run_until(S.parse_local("2026-12-28 17:56:00"))
r.w.set(MAXEXP, "2600.0")
r.until(30)
check("e2e: the dongle's export limit changed before the start: the schedule is disarmed and nothing is pressed", r.w.state(D_ARMED) == "off" and not r.d.presses, f"{r.w.state(D_ARMED)} {r.w.state(D_LAST)} {r.d.presses}")

# ===========================================================================================================================
print("[6] mutation")


def battery(pk: dict, gate: dict | None = None) -> list[str]:
    bad: list[str] = []
    g = gate if gate is not None else GATE
    try:
        def wd(**kw):
            w, ha = new_world([pk, EVID, g], start="2026-12-28 10:00:00")
            w.set(MAXEXP, kw.get("m", "2500.0"))
            w.set(CEIL, kw.get("c", "2500.0"))
            w.set(OWNER_ID, OWNER)
            w.set(LATCH, "off")
            for e in GENTLE + DUMP_FL + FP_FL:
                w.set(e, "off")
            w.set(PROVEN, "3000.0")
            w.set(D_POWER, "2000.0")
            w.set(D_ARMED, "off")
            w.set(FP_ARMED, "off")
            w.set("sensor.ecco_auto_origin_dump", "OWNER")
            w.set("sensor.ecco_auto_origin_free_power", "OWNER")
            w.set("input_datetime.ecco_free_power_schedule_start", S.local_str(w.t + 8 * 3600))
            w.set("input_datetime.ecco_dump_to_grid_schedule_start", S.local_str(w.t + 8 * 3600))
            ha.start()
            return w, ha
        w, ha = wd()
        confirm(ha, w)
        if w.state(STATE) != "CONFIRMED":
            bad.append("control confirm")
        for user, label in ((None, "no user"), (OTHER, "other user")):
            w, ha = wd()
            confirm(ha, w, user=user)
            if w.state(STATE) != "NOT_CONFIRMED":
                bad.append(f"owner rule ({label})")
        w, ha = wd()
        confirm(ha, w, figure_again_w=3100)
        if w.state(STATE) != "NOT_CONFIRMED":
            bad.append("typed twice")
        w, ha = wd(m="3500.0")
        confirm(ha, w)
        if w.state(STATE) != "NOT_CONFIRMED":
            bad.append("export limit above figure refused")
        w, ha = wd(c="3500.0")
        confirm(ha, w)
        if w.state(STATE) != "NOT_CONFIRMED":
            bad.append("ceiling above figure refused")
        w, ha = wd()
        confirm(ha, w, letter_date="2027-06-01")
        if w.state(STATE) != "NOT_CONFIRMED":
            bad.append("letter date not in the future")
        w, ha = wd()
        confirm(ha, w, basis="")
        if w.state(STATE) != "NOT_CONFIRMED" or not w.state(RESULT).startswith("REFUSED BASIS_MISSING"):
            bad.append("basis needed")
        w, ha = wd()
        confirm(ha, w, confirm=False)
        if w.state(STATE) != "NOT_CONFIRMED":
            bad.append("confirm needed")
        w, ha = wd()
        confirm(ha, w)
        w.set(MAXEXP, "2600.0")
        if w.state(STATE) != "MISMATCH":
            bad.append("limit stamp compared")
        w, ha = wd()
        confirm(ha, w)
        w.set(CEIL, "2400.0")
        if w.state(STATE) != "MISMATCH":
            bad.append("ceiling stamp compared")
        w, ha = wd()
        confirm(ha, w)
        w.set(FIG, "4000.0")
        if w.state(STATE) != "MISMATCH":
            bad.append("figure stamp compared")
        w, ha = wd()
        confirm(ha, w)
        w.set(MAXEXP, "unavailable")
        if w.state(STATE) != "UNREADABLE":
            bad.append("unreadable limit")
        w, ha = wd()
        confirm(ha, w)
        w.set(CEIL, "2400.0")
        run(w, 5)
        if w.state(TICK) != "off":
            bad.append("untick on a changed ceiling")
        w, ha = wd()
        confirm(ha, w)
        w.set(MAXEXP, "unknown")
        run(w, 5)
        w.set(MAXEXP, "2700.0")
        run(w, 5)
        if w.state(TICK) != "on":
            bad.append("no untick on a change from unavailable")
        w, ha = wd()
        w.set(D_ARMED, "on")
        run(w, 10)
        if w.state(D_ARMED) != "off":
            bad.append("gate disarms without permission")
        w, ha = wd()
        confirm(ha, w)
        w.set(D_ARMED, "on")
        run(w, 10)
        if w.state(D_ARMED) != "on":
            bad.append("gate lets a confirmed permission through")
    except Exception as exc:
        bad.append(f"raised {type(exc).__name__}")
    return bad


check("control: the unmutated packages pass the whole battery", battery(PKG) == [], str(battery(PKG)))
PM = [
    ("the owner check always passes", "owner_ok: \"{{ owner not in ['', 'unknown', 'unavailable'] and caller != '' and caller == owner }}\"", "owner_ok: \"{{ true }}\""),
    ("figures need not agree", "{%- elif f1 != f2 -%}FIGURES_DIFFER\n", ""),
    ("the export limit above the figure is accepted", "{%- elif m > f1 -%}DONGLE_EXPORT_LIMIT_ABOVE_FIGURE\n", ""),
    ("the ceiling above the figure is accepted", "{%- elif c > f1 -%}DONGLE_CEILING_ABOVE_FIGURE\n", ""),
    ("a future letter date is accepted", "{%- elif not (ldate_ts > 0) or ldate_ts > as_timestamp(now()) -%}LETTER_DATE_INVALID", "{%- elif not (ldate_ts > 0) -%}LETTER_DATE_INVALID"),
    ("the basis is not needed", "{%- elif why | length < 5 -%}BASIS_MISSING\n", ""),
    ("no confirm needed", "{%- elif not ok_confirm -%}CONFIRM_NEEDED\n            {%- elif not (f1 >= 1000", "{%- elif not (f1 >= 1000"),
    ("the limit stamp is not compared", "or m != l0 or c != c0 or m > f or c > f", "or c != c0 or m > f or c > f"),
    ("the ceiling stamp is not compared", "or m != l0 or c != c0 or m > f or c > f", "or m != l0 or m > f or c > f"),
    ("the figure stamp is not compared", "{%- elif f != fs or m != l0", "{%- elif m != l0"),
    ("an unreadable limit reads CONFIRMED", "{%- elif not (m > 0) or not (c > 0) -%}UNREADABLE", "{%- elif false -%}UNREADABLE"),
    ("a change does not clear the tick", "    actions:\n      - action: input_boolean.turn_off\n        target:\n          entity_id: input_boolean.ecco_export_permission_ticked\n      - action: input_text.set_value\n        target:\n          entity_id: input_text.ecco_export_permission_result\n        data:\n          value: \"CLEARED - the dongle's",
     "    actions:\n      - action: input_text.set_value\n        target:\n          entity_id: input_text.ecco_export_permission_result\n        data:\n          value: \"CLEARED - the dongle's"),
    ("a change from unavailable clears the tick", "        not_from:\n          - unknown\n          - unavailable\n", ""),
]
for label, pk in T.mutants(TEXT, PM):
    got = battery(pk)
    check(f"mutant caught: {label}", bool(got), "the whole battery passed")
GM = [
    ("the gate ignores NOT_CONFIRMED", "          {%- elif is_state('sensor.ecco_export_permission_state', 'NOT_CONFIRMED') -%}EXPORT_NOT_CONFIRMED\n", ""),
    ("the gate ignores MISMATCH", "          {%- elif is_state('sensor.ecco_export_permission_state', 'MISMATCH') -%}EXPORT_MISMATCH\n", ""),
    ("the gate lets an unreadable state through", "          {%- elif not is_state('sensor.ecco_export_permission_state', 'CONFIRMED') -%}EXPORT_UNREADABLE\n", ""),
    ("the gate reads the export state before the older reasons", "          {%- elif cap <= 0 -%}POWER_CAP_UNREADABLE\n", "          {%- elif is_state('sensor.ecco_export_permission_state', 'NOT_CONFIRMED') -%}EXPORT_NOT_CONFIRMED\n          {%- elif cap <= 0 -%}POWER_CAP_UNREADABLE\n"),
]


def gate_battery(gk: dict) -> list[str]:
    bad: list[str] = []
    try:
        def gw(with_package=True):
            w, ha = new_world([PKG, EVID, gk] if with_package else [gk])
            for e in GENTLE + DUMP_FL + FP_FL:
                w.set(e, "off")
            w.set(LATCH, "off")
            w.set(MAXEXP, "2500.0")
            w.set(CEIL, "2500.0")
            w.set(PROVEN, "3000.0")
            w.set(D_POWER, "2000.0")
            ha.start()
            return w
        w = gw()
        put(w)
        if w.state(G_D) != "CLEAR":
            bad.append("confirmed is CLEAR")
        put(w, tick="off")
        if w.state(G_D) != "EXPORT_NOT_CONFIRMED":
            bad.append("NOT_CONFIRMED refuses")
        put(w, f="9000.0")
        if w.state(G_D) != "EXPORT_MISMATCH":
            bad.append("MISMATCH refuses")
        if gw(False).state(G_D) != "EXPORT_UNREADABLE":
            bad.append("a missing record refuses")
        w = gw()
        put(w, tick="off")
        w.set(D_POWER, "9000.0")
        if w.state(G_D) != "POWER_ABOVE_CAP":
            bad.append("older reasons first")
    except Exception as exc:
        bad.append(f"raised {type(exc).__name__}")
    return bad


check("control: the unmutated gate passes its battery", gate_battery(GATE) == [], str(gate_battery(GATE)))
for label, gk in T.mutants(GATE_TEXT, GM):
    got = gate_battery(gk)
    check(f"gate mutant caught: {label}", bool(got), "the battery passed")

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED in the export permission:")
    for failure in FAILURES:
        print("  -", failure)
    sys.exit(1)
print("all the export permission checks passed")
