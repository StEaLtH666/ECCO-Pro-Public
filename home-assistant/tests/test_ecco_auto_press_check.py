"""Offline suite for the PRESS-TIME CHECK of an AUTOMATIC Free Power booking (review blocker B5 of the automatic path, closed in round 3): home-assistant/packages/ecco_free_power_schedule.yaml.

THE CHANGE. Just before each press of the start button the Free Power start script already re-reads its own switch, the staged values, its arm and the charge limit. It now also reads, for a booking
the arranger made (the origin record input_text.ecco_auto_origin_free_power starts with AUTO;), sensor.ecco_auto_origin_free_power, and presses only while that sensor reads AUTO (a valid permission and
every readiness check). Anything else (a permission that went off, a hold, a lost setting, a sensor that cannot be read) presses nothing: the existing refusal branch switches the write enable off, says so and
looks again after 5 seconds, until the schedule gate has disarmed the booking (within about a minute) or the 10 minute retry window ends.

STRICTER ONLY. The change is one extra conjunct: (the origin record is not AUTO) or (the origin sensor reads AUTO). A booking the owner armed (origin OWNER), a booking with no record, an UNKNOWN record and a
house where the automatic path is not installed (neither entity exists) all pass that conjunct as they always did. This suite proves it end to end: the same worlds run against the package WITH the conjunct and
against the package WITHOUT it (an in-memory copy), and everything the dongle was asked and every result text must be identical for every non-automatic booking.

  [0] static     the conjunct is there exactly once, in the pre-press condition and nowhere else; the package mentions nothing else of the automatic path; Dump is untouched
  [1] decisions  an automatic booking is pressed while the origin sensor reads AUTO and refused (nothing pressed, write enable off) otherwise: not ready, unreadable, missing; a short dip is waited out
  [2] identity   owner bookings, bookings with no record, UNKNOWN records and a house without the automatic path behave exactly as without the conjunct
  [3] end to end the real packages: a hold set 25 s and 5 s before the start now STOPS the run before the press (nothing starts, nothing to end); a transient dip is waited out and the run goes ahead
  [4] mutation  in-memory mutants of the conjunct, each caught

Test-only. No Home Assistant, no network, no hardware. I/O: reads repo files.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_ecco_auto_support as T  # noqa: E402
from test_ecco_auto_support import OWNER, S, call, run, walk  # noqa: E402


FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))

FPS_TEXT, FPS = T.load_pkg("ecco_free_power_schedule.yaml")
DUMP_TEXT, _DUMP = T.load_pkg("ecco_dump_to_grid_schedule.yaml")
_G, GATE = T.load_pkg("ecco_schedule_gate.yaml")
_P, PERM = T.load_pkg("ecco_auto_permission.yaml")
_E, EVID = T.load_pkg("ecco_auto_evidence.yaml")
_S, SESS = T.load_pkg("ecco_auto_sessions.yaml")
_L, GUARD = T.load_pkg("ecco_lease_guard_auto.yaml")
_M, MSG = T.load_pkg("ecco_auto_messages.yaml")

P = "ecco_clock_dongle_"
ACTIVE = f"binary_sensor.{P}free_power_active"
SWITCH = f"switch.{P}free_power_write_enable"
FP_ARMED = "input_boolean.ecco_free_power_schedule_armed"
FP_START = "input_datetime.ecco_free_power_schedule_start"
FP_LAST = "input_text.ecco_free_power_schedule_last_result"
ORIGIN_T = "input_text.ecco_auto_origin_free_power"
ORIGIN_S = "sensor.ecco_auto_origin_free_power"
BOOKING = "input_text.ecco_auto_booking_free_power"
PERM_ON = "input_boolean.ecco_auto_perm_free_power_on"
HOLD = "sensor.ecco_plan_export_hold"
V = "input_text.ecco_auto_ev_free_power_last_verdict"
PAUSED = "input_boolean.ecco_auto_ev_free_power_paused"
NOTIFY = "notify.mobile_app_OWNER_PHONE"
D0 = S.parse_local("2026-12-28 13:00:00")

CLAUSE = """                               and (is_state('sensor.ecco_auto_origin_free_power', 'AUTO')
                                    or not (states('input_text.ecco_auto_origin_free_power').startswith('AUTO;')
                                            or (states('input_text.ecco_auto_origin_free_power') in ['unknown', 'unavailable']
                                                and states('input_text.ecco_auto_booking_free_power').startswith(('BOOKED;', 'STARTING;'))
                                                and ((states('input_text.ecco_auto_booking_free_power').split(';') + ['', '', ''])[2] | int(0))
                                                    == (as_timestamp(states('input_datetime.ecco_free_power_schedule_start'), 0) | int(0))))) }}
                      then:"""
OLD_TAIL = """                               and (states('sensor.ecco_config_maximum_grid_charge_power') | int(0)) >= (requested_power | int(0)) }}
                      then:"""
NEW_TAIL = """                               and (states('sensor.ecco_config_maximum_grid_charge_power') | int(0)) >= (requested_power | int(0))
""" + CLAUSE


def sent(w):
    return [c for c in w.service_log if c[1] == NOTIFY]


def without_clause(text: str) -> str:
    """The package as it stood before B5: the one extra conjunct taken out."""
    assert text.count(NEW_TAIL) == 1, "the conjunct must occur exactly once in the pre-press condition"
    return text.replace(NEW_TAIL, OLD_TAIL)


# ===========================================================================================================================
print("[0] static")
check("the conjunct occurs exactly once, at the end of the pre-press condition of the start script", FPS_TEXT.count(NEW_TAIL) == 1, str(FPS_TEXT.count(NEW_TAIL)))
CODE = re.sub(r"(?m)^\s*#.*$", "", FPS_TEXT)
mentions = sorted(set(re.findall(r"ecco_auto[a-z_]*", CODE)))
check("the Free Power schedule's code names exactly two things of the automatic path: the origin record and the origin sensor (the same id) and the booking record of the arranger (read only, FPD-16), nothing else (the header names the two packages in words)", mentions == ["ecco_auto_booking_free_power", "ecco_auto_origin_free_power"] and CODE.count("ecco_auto_origin_free_power") == 3 and CODE.count("ecco_auto_booking_free_power") == 2, f"{mentions} {CODE.count('ecco_auto_origin_free_power')} {CODE.count('ecco_auto_booking_free_power')}")
check("the Dump to Grid schedule is untouched: it names nothing of the automatic path", "ecco_auto" not in DUMP_TEXT)
presses = [n for n in walk(FPS) if isinstance(n, dict) and n.get("action") == "button.press"]
check("the package still presses exactly one button, the Free Power start button, in one place", len(presses) == 1 and presses[0]["target"]["entity_id"] == f"button.{P}start_free_power_charge_now", str(presses))
check("the package never calls an arming service, writes no origin record and no booking record (the conjunct only READS them)", "ecco_auto_origin_free_power" in FPS_TEXT and not [n for n in walk(FPS) if isinstance(n, dict) and "ecco_auto" in str(n.get("target", ""))])
check("the header states the unreadable-record rule (review finding FPD-16)", "FPD-16" in FPS_TEXT and "unreadable" in FPS_TEXT)
for need in ("B5", "AUTOMATIC BOOKINGS", "STRICTER ONLY"):
    check(f"the header states: {need!r}", need.lower() in FPS_TEXT.lower())
raw = FPS_TEXT.encode("utf-8")
check("the package is still ASCII-or-existing text with LF only (the file was LF before)", b"\r" not in raw)


# ===========================================================================================================================
print("[1] decisions, in a house with only the Free Power schedule")


def mini(text=None, record="auto", sensor="AUTO", power=2500, minutes=45, arm_at="10:05", pkg=None, booking=None):
    """The real Free Power schedule (the text, or `pkg`) and the shared dongle model; the origin record and sensor are set by hand. The owner arms a run for 13:00 at `arm_at`."""
    package = pkg if pkg is not None else (T.load_text(text) if text is not None else FPS)
    w, ha, d = T.e2e_world([package], free=None)
    start = int(D0)
    rec = {"auto": f"AUTO;1;{start};{power};{minutes};0", "owner": f"OWNER;{start}", "unknown": f"UNKNOWN;{start}", "none": None, "unreadable": None}[record]
    if rec is not None:
        w.set(ORIGIN_T, rec)
    if record == "unreadable":
        T.kill(w, ORIGIN_T, "unavailable")
    if booking is not None:
        w.set(BOOKING, booking.replace("<S>", str(start)))
    if sensor is not None:
        w.set(ORIGIN_S, sensor)
    w.run_until(T.local(arm_at))
    w.set(FP_START, S.local_str(D0))
    w.set("input_number.ecco_free_power_schedule_duration", f"{float(minutes)}")
    w.set("input_number.ecco_free_power_schedule_power", f"{float(power)}")
    w.state_ctx = {"user_id": OWNER}
    w.set(FP_ARMED, "on")
    w.state_ctx = None
    run(w, 30)
    return w, ha, d


w, ha, d = mini()
w.run_until(T.local("13:05"))
check("an automatic booking whose origin sensor reads AUTO is pressed once and the run starts", len(d.press_log) == 1 and w.state(ACTIVE) == "on", f"{d.press_log} {w.state(ACTIVE)} {w.state(FP_LAST)}")
for label, sensor in (("AUTO_NOT_READY (a readiness check failed)", "AUTO_NOT_READY"), ("AUTO_PERMISSION (the permission is not valid)", "AUTO_PERMISSION"), ("ORIGIN_UNKNOWN", "ORIGIN_UNKNOWN"),
                      ("NONE", "NONE"), ("unavailable", "unavailable"), ("unknown", "unknown"), ("empty", ""), (None, None)):
    w, ha, d = mini(sensor=sensor)
    w.run_until(T.local("13:03"))
    name = label if label is not None else "missing (the permission package is not loaded)"
    check(f"an automatic booking whose origin sensor reads {name}: NOTHING is pressed and there is no run", not d.press_log and w.state(ACTIVE) == "off", f"{d.press_log} {w.state(ACTIVE)}")
    check(f"... and the script says it is waiting ({name})", w.state(FP_LAST).startswith("STARTING - attempt") and "nothing pressed" in w.state(FP_LAST), w.state(FP_LAST))
w, ha, d = mini(sensor="AUTO_NOT_READY")
w.run_until(T.local("13:12"))
check("a sensor that never reads AUTO again: after the 10 minute retry window nothing was ever pressed, the write enable is off and the owner is told (FAILED TO START, persistent notice)", not d.press_log and w.state(SWITCH) == "off" and w.state(FP_LAST).startswith("FAILED TO START") and "ecco_free_power_schedule" in w.notifications, f"{d.press_log} {w.state(SWITCH)} {w.state(FP_LAST)} {list(w.notifications)}")
w, ha, d = mini(sensor="AUTO_NOT_READY")
w.run_until(S.parse_local("2026-12-28 13:00:12"))
w.set(ORIGIN_S, "AUTO")
w.run_until(T.local("13:05"))
check("a dip that clears 12 seconds into the start is waited out: pressed once afterwards, the run starts", len(d.press_log) == 1 and w.state(ACTIVE) == "on" and d.press_log[0] - D0 >= 12, f"{[round(t - D0, 1) for t in d.press_log]} {w.state(ACTIVE)}")
w, ha, d = mini(sensor="AUTO")
w.run_until(S.parse_local("2026-12-28 12:59:59"))
w.set(ORIGIN_S, "AUTO_NOT_READY")
w.run_until(T.local("13:03"))
check("the sensor flips to not ready one second before the start: nothing pressed at all", not d.press_log and w.state(ACTIVE) == "off", f"{d.press_log} {w.state(ACTIVE)}")
w, ha, d = mini(sensor="AUTO")
w.run_until(S.parse_local("2026-12-28 12:59:30"))
for _n in range(4000):
    if d.press_log:
        break
    w.run_until(w.t + 0.05)
else:
    raise AssertionError("the start script never pressed the start button")
w.set(ORIGIN_S, "AUTO_NOT_READY")
w.run_until(T.local("13:05"))
check("a run that is already pressed is never touched by the conjunct: the sensor flipping after the press changes nothing (the lease guard owns that case)", len(d.press_log) == 1 and w.state(ACTIVE) == "on", f"{d.press_log} {w.state(ACTIVE)}")


# an origin record that cannot be read (review finding FPD-16): an automatic booking is not pressed
for label, kw, want in (
        ("the origin record reads unavailable, the arranger's record says BOOKED for exactly this start, the sensor cannot say AUTO", dict(record="unreadable", sensor="ORIGIN_UNKNOWN", booking="BOOKED;1;<S>;9999999999;3000;45;PRICE"), False),
        ("the same with STARTING", dict(record="unreadable", sensor="ORIGIN_UNKNOWN", booking="STARTING;1;<S>;9999999999;3000;45;PRICE"), False),
        ("the origin record reads unavailable and the sensor itself reads unavailable", dict(record="unreadable", sensor="unavailable", booking="BOOKED;1;<S>;9999999999;3000;45;PRICE"), False),
        ("the origin record reads unavailable, but the arranger's record is for ANOTHER start (an owner's booking, a stale record)", dict(record="unreadable", sensor="ORIGIN_UNKNOWN", booking="BOOKED;1;1;2;3000;45;PRICE"), True),
        ("the origin record reads unavailable, the arranger's record for this start is already JUDGED", dict(record="unreadable", sensor="ORIGIN_UNKNOWN", booking="JUDGED;1;<S>;9999999999;3000;45;PRICE"), True),
        ("the origin record reads unavailable, the arranger's record for this start is CANCELLED", dict(record="unreadable", sensor="ORIGIN_UNKNOWN", booking="CANCELLED;1;<S>;9999999999;3000;45;PRICE"), True),
        ("the origin record reads unavailable and there is no arranger's record at all (the path is not installed)", dict(record="unreadable", sensor=None, booking=None), True),
        ("the origin record reads unavailable, the arranger's record is BOOKED for this start, and the sensor says AUTO (it cannot, but then the check passes by the sensor)", dict(record="unreadable", sensor="AUTO", booking="BOOKED;1;<S>;9999999999;3000;45;PRICE"), True)):
    w, ha, d = mini(**kw)
    w.run_until(T.local("13:03"))
    check(f"FPD-16: {label}: {'pressed' if want else 'NOTHING pressed'}", bool(d.press_log) == want, f"{d.press_log} {w.state(ACTIVE)} {w.state(FP_LAST)[:70]}")


# ===========================================================================================================================
print("[2] identity: every non-automatic booking behaves exactly as without the conjunct")
OLD_TEXT = without_clause(FPS_TEXT)


def trace(w, d) -> dict:
    return dict(presses=[round(t - D0, 2) for t in d.press_log], successes=d.successes, numbers=[(round(t - D0, 2), e, v) for t, e, v in d.number_log], active=w.state(ACTIVE),
                texts=[(round(h[0] - D0, 2), h[2]) for h in w.history if h[1] == FP_LAST], armed=[(round(h[0] - D0, 2), h[2]) for h in w.history if h[1] == FP_ARMED],
                notes=[(round(n[0] - D0, 2), n[1], n[2]) for n in w.notification_log if n[1] in ("create", "dismiss")])


IDENT = [
    ("an owner's booking (origin OWNER) with the origin sensor reading junk", dict(record="owner", sensor="AUTO_NOT_READY")),
    ("an owner's booking with the permission package missing (the sensor does not exist)", dict(record="owner", sensor=None)),
    ("an owner's booking with a good sensor", dict(record="owner", sensor="OWNER")),
    ("a booking with no origin record at all (the automatic path is not installed)", dict(record="none", sensor=None)),
    ("a booking with no origin record, with the sensor reading AUTO_NOT_READY", dict(record="none", sensor="AUTO_NOT_READY")),
    ("a booking whose record says UNKNOWN (the gate would disarm it; the script never judged it)", dict(record="unknown", sensor="ORIGIN_UNKNOWN")),
    ("an automatic booking whose sensor reads AUTO (a good one)", dict(record="auto", sensor="AUTO")),
]
for label, kw in IDENT:
    new, old = {}, {}
    for key, txt in (("new", FPS_TEXT), ("old", OLD_TEXT)):
        w, ha, d = mini(text=txt, **kw)
        w.run_until(T.local("13:30"))
        (new if key == "new" else old).update(trace(w, d))
    check(f"identity: {label}: the same presses, the same numbers staged, the same result texts at the same seconds, the same notices", new == old and len(new["presses"]) == 1, f"new {new['presses']} {new['texts'][-2:]} | old {old['presses']} {old['texts'][-2:]}")
# an owner booking that is refused by the dongle and retried behaves identically too (the retry path is untouched)
new, old = {}, {}
for key, txt in (("new", FPS_TEXT), ("old", OLD_TEXT)):
    w, ha, d = mini(text=txt, record="owner", sensor="OWNER")
    d.rtc.append((D0 - 5, D0 + 40))
    w.run_until(T.local("13:30"))
    (new if key == "new" else old).update(trace(w, d))
check("identity: an owner booking refused at the dongle's gate (RTC correction for 40 s) is retried at the same instants and starts at the same instant", new == old and new["successes"] == 1 and len(new["presses"]) >= 2, f"new {new['presses']} | old {old['presses']}")


# ===========================================================================================================================
print("[3] end to end with the real packages: a hold set just before the start stops the run before the press")


def eworld(text=None):
    pkgs = [T.load_text(text) if text is not None else FPS, GATE, PERM, EVID, SESS, GUARD, MSG]
    w, ha, d = T.e2e_world(pkgs)
    T.give_permission(ha, w)
    w.run_until(T.local("10:15"))
    run(w, 60)
    return w, ha, d


for label, when in (("25 s before the start", -25.0), ("5 s before the start", -5.0)):
    w, ha, d = eworld()
    check(f"[hold {label}] (setup) ECCO booked 13:00", w.state(FP_ARMED) == "on" and w.state(BOOKING).startswith("BOOKED;1;"), f"{w.state(FP_ARMED)} {w.state(BOOKING)}")
    w.run_until(D0 + when)
    w.set(HOLD, "held")
    w.run_until(T.local("13:30"))
    check(f"[hold {label}] NOTHING is pressed: the run never starts, there is nothing to end", not d.press_log and not d.end_presses and w.state(ACTIVE) == "off" and d.successes == 0, f"{d.press_log} {d.end_presses}")
    check(f"[hold {label}] the booking is disarmed (the gate), the schedule says BLOCKED (the gate's own text) or CANCELLED and the booking record is closed as CANCELLED: no verdict, nothing paused", w.state(FP_ARMED) == "off" and w.state(FP_LAST).startswith(("BLOCKED", "CANCELLED")) and w.state(BOOKING).startswith("CANCELLED;1;") and w.state(V) in ("unknown", "") and w.state(PAUSED) == "off", f"{w.state(FP_ARMED)} {w.state(FP_LAST)} {w.state(BOOKING)} {w.state(V)}")
    check(f"[hold {label}] the write enable was left off", w.state(SWITCH) == "off", w.state(SWITCH))
w, ha, d = eworld()
w.run_until(S.parse_local("2026-12-28 12:59:55"))
w.set(HOLD, "held")
w.run_until(S.parse_local("2026-12-28 13:00:10"))
w.set(HOLD, "clear")
w.run_until(T.local("13:30"))
check("a hold that comes and goes inside the gate's 30 second wait is waited out: the booking stays armed, ONE press after the hold cleared, the run starts, no End press", len(d.press_log) == 1 and d.press_log[0] - D0 >= 10 and d.successes == 1 and not d.end_presses, f"{[round(t - D0, 1) for t in d.press_log]} {d.successes} {d.end_presses}")
w, ha, d = eworld()
w.run_until(S.parse_local("2026-12-28 12:59:40"))
w.set(PERM_ON, "off")
w.run_until(T.local("13:30"))
check("a permission switched off 20 s before the start (the origin reads AUTO_PERMISSION): nothing pressed, the run never starts", not d.press_log and d.successes == 0 and w.state(ACTIVE) == "off", f"{d.press_log} {d.successes}")
w, ha, d = eworld()
w.run_until(T.local("13:20"))
check("control: with nothing wrong the arranger's run is pressed once and runs as before (the conjunct changes nothing for a clean automatic run)", len(d.press_log) == 1 and d.successes == 1 and w.state(ACTIVE) == "on" and not d.end_presses, f"{d.press_log} {d.successes}")
w.run_until(T.local("14:10"))
run(w, 150)
check("control: ... and it is judged CLEAN at its end", w.state(V) == "CLEAN" and w.state(BOOKING).startswith("JUDGED;"), f"{w.state(V)} {w.state(BOOKING)}")

# ===========================================================================================================================
print("[4] mutation")


def battery(text: str) -> list[str]:
    bad: list[str] = []
    try:
        pk = T.load_text(text)
        w, ha, d = mini(pkg=pk)
        w.run_until(T.local("13:05"))
        if len(d.press_log) != 1:
            bad.append("a good automatic booking is pressed")
        for sensor in ("AUTO_NOT_READY", "AUTO_PERMISSION", "unavailable", None):
            w, ha, d = mini(pkg=pk, sensor=sensor)
            w.run_until(T.local("13:03"))
            if d.press_log:
                bad.append(f"refused: {sensor}")
        w, ha, d = mini(pkg=pk, sensor="AUTO_NOT_READY")
        w.run_until(S.parse_local("2026-12-28 13:00:12"))
        w.set(ORIGIN_S, "AUTO")
        w.run_until(T.local("13:05"))
        if len(d.press_log) != 1:
            bad.append("a dip is waited out")
        for label, kw in IDENT:
            w, ha, d = mini(pkg=pk, **kw)
            w.run_until(T.local("13:05"))
            if len(d.press_log) != 1:
                bad.append(f"identity: {label[:40]}")
        w, ha, d = mini(pkg=pk, record="unreadable", sensor="ORIGIN_UNKNOWN", booking="BOOKED;1;<S>;9999999999;3000;45;PRICE")
        w.run_until(T.local("13:03"))
        if d.press_log:
            bad.append("an unreadable origin record of an arranger's booking is not pressed")
        w, ha, d = mini(pkg=pk, record="unreadable", sensor="ORIGIN_UNKNOWN", booking="BOOKED;1;1;2;3000;45;PRICE")
        w.run_until(T.local("13:05"))
        if len(d.press_log) != 1:
            bad.append("an unreadable origin record with a record for another start is pressed")
        w, ha, d = mini(pkg=pk, record="unreadable", sensor="ORIGIN_UNKNOWN", booking="JUDGED;1;<S>;9999999999;3000;45;PRICE")
        w.run_until(T.local("13:05"))
        if len(d.press_log) != 1:
            bad.append("an unreadable origin record with an already judged record is pressed")
        w, ha, d = eworld(text)
        w.run_until(D0 - 5)
        w.set(HOLD, "held")
        w.run_until(T.local("13:30"))
        if d.press_log:
            bad.append("a hold 5 s before the start stops the run before the press")
    except Exception as exc:
        bad.append(f"raised {type(exc).__name__}: {exc}"[:90])
    return bad


ctl = battery(FPS_TEXT)
check("control: the real package passes the whole battery", ctl == [], str(ctl))
MM = [
    ("the conjunct is dropped (the old behaviour)", NEW_TAIL, OLD_TAIL),
    ("the origin sensor is not read (an automatic booking is always pressed)", "and (is_state('sensor.ecco_auto_origin_free_power', 'AUTO')\n", "and (true\n"),
    ("every booking needs AUTO (an owner's booking is refused too)", "or not (states('input_text.ecco_auto_origin_free_power').startswith('AUTO;')\n", "or not (true\n"),
    ("a not-ready automatic booking is pressed after all (the sensor is compared with a word it never reads)", "and (is_state('sensor.ecco_auto_origin_free_power', 'AUTO')\n", "and (is_state('sensor.ecco_auto_origin_free_power', 'AUTO_NOT_READY') or is_state('sensor.ecco_auto_origin_free_power', 'AUTO')\n"),
    ("the record is not read as AUTO (every booking is judged by its sensor)", "startswith('AUTO;')", "startswith('banana;')"),
    ("an unreadable origin record is not looked at (FPD-16 removed)", "(states('input_text.ecco_auto_origin_free_power') in ['unknown', 'unavailable']", "(states('input_text.ecco_auto_origin_free_power') in ['banana']"),
    ("an unreadable origin record counts whatever the booking record says (the start is not compared)", "                                                    == (as_timestamp(states('input_datetime.ecco_free_power_schedule_start'), 0) | int(0))))) }}", "                                                    == ((states('input_text.ecco_auto_booking_free_power').split(';') + ['', '', ''])[2] | int(0))))) }}"),
    ("an unreadable origin record counts whatever the booking status is", "startswith(('BOOKED;', 'STARTING;'))", "startswith(('BOOKED;', 'STARTING;', 'JUDGED;', 'CANCELLED;'))"),
]
for label, old, new in MM:
    assert FPS_TEXT.count(old) == 1, f"mutant {label!r}: the old text occurs {FPS_TEXT.count(old)} times"
    got = battery(FPS_TEXT.replace(old, new))
    check(f"mutant caught: {label}", bool(got), "the whole battery passed")

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED in the press-time check of an automatic booking:")
    for failure in FAILURES:
        print("  -", failure)
    sys.exit(1)
print("all the press-time check of an automatic booking checks passed")
