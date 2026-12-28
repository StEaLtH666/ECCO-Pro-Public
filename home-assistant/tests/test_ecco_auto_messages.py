"""Offline suite for the owner's messages of the automatic path (home-assistant/packages/ecco_auto_messages.yaml): work item A9, the phone part.

The package only WATCHES and TELLS, on its OWN channel (not the alert channel), and writes the verdict of an automatic run into the evidence record. This suite runs the REAL package YAMLs on the FPS1
interpreter (_ha_script_sim.py, unchanged):

  [0] static     the only services, no alert script, no alarm stream, its own tag family and Android channel, ASCII / LF, the site render, the header
  [1] message    the message script: at most 200 characters, its own channel and tag, a failing phone service stays inside it
  [2] triggers   BOOKED, ABORTED and ENDED results are told, nothing else is; the morning report at 07:30 only while a permission exists and says what happened
  [3] verdict    a lease that ends inside the booked window is judged CLEAN or NOT CLEAN by the rules of the header, recorded in the evidence record, and told; the owner's own Off records nothing;
                 an owner's run, a stale booking and a missing reading are never counted clean; the deadline never reads the shared schedule text (review finding FPD-10)
  [3c] the capture a booking disarmed at or after its start with nothing pressed is closed from the outcome the schedule recorded THEN (ecco_auto_sessions.yaml), end to end too
  [4] end to end the real Free Power schedule, gate, permission, arranger, guard and these messages together: booked and told, a clean run counted, a hold mid-run ends it, is NOT clean, pauses the
                 function, tells the owner, and the permission is suspended the next morning
  [5] mutation   in-memory mutants, each caught

Test-only. No Home Assistant, no network, no hardware. I/O: reads repo files.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_ecco_auto_support as T  # noqa: E402
from test_ecco_auto_support import ROOT, OWNER, S, call, new_world, run, walk  # noqa: E402


FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))

import ecco_site_render as render  # noqa: E402

MSG_REL = "home-assistant/packages/ecco_auto_messages.yaml"
MSG_TEXT, MSG = T.load_pkg("ecco_auto_messages.yaml")
_P, PERM = T.load_pkg("ecco_auto_permission.yaml")
_E, EVID = T.load_pkg("ecco_auto_evidence.yaml")
SESS_TEXT, SESS = T.load_pkg("ecco_auto_sessions.yaml")
_G, GUARD = T.load_pkg("ecco_lease_guard_auto.yaml")
_A, GATE = T.load_pkg("ecco_schedule_gate.yaml")
_F, FPS = T.load_pkg("ecco_free_power_schedule.yaml")

P = "ecco_clock_dongle_"
BUILD = f"sensor.{P}ecco_build_identity"
BUILD_A = "ecco-r1 build A; profile deye-8k; ESPHome 2026.8.2; config 0x1111aaaa"
ACTIVE = f"binary_sensor.{P}free_power_active"
STATUS = f"sensor.{P}free_power_status"
SNAP = f"binary_sensor.{P}free_power_snapshot_valid"
OPF = f"binary_sensor.{P}free_power_operation_in_progress"
LATCH = "binary_sensor.ecco_recovery_latch"
BOOKING = "input_text.ecco_auto_booking_free_power"
RESULT = "input_text.ecco_auto_sessions_result"
LAST = "input_text.ecco_auto_message_last"
NOTIFY = "notify.mobile_app_OWNER_PHONE"
V = "input_text.ecco_auto_ev_free_power_last_verdict"
DAYS = "input_number.ecco_auto_ev_free_power_clean_days"
PAUSED = "input_boolean.ecco_auto_ev_free_power_paused"
START = "2026-12-28 10:00:00"
B_START = S.parse_local("2026-12-28 10:30:00")
B_END = B_START + 3600


def sess_quiet():
    import copy
    out = copy.deepcopy(SESS)
    out["automation"] = []
    return out


def sess_capture():
    import copy
    out = copy.deepcopy(SESS)
    out["automation"] = [a for a in out["automation"] if a["id"] == "ecco_auto_booking_attempt_closed"]
    return out


def world(msg=None, perm_on=True, start=START, sess=None):
    w, ha = new_world([PERM, EVID, sess if sess is not None else sess_quiet(), msg if msg is not None else MSG], start=start)
    w.set("sensor.ecco_auto_boot_probe", "up")
    w.set(BUILD, BUILD_A)
    w.set("input_text.ecco_auto_ev_free_power_level", "LEFT_ALONE")
    w.set("input_text.ecco_auto_ev_free_power_firmware", BUILD_A)
    w.set("input_number.ecco_auto_ev_free_power_power_w", "3000.0")
    w.set(LATCH, "off")
    for e, v in ((ACTIVE, "off"), (STATUS, "IDLE"), (SNAP, "off"), (OPF, "off")):
        w.set(e, v)
    w.set(BOOKING, f"STARTED;1;{int(B_START)};{int(B_END)};3000;60;PRICE")
    w.set(RESULT, "")
    w.set("input_text.ecco_free_power_schedule_last_result", "STARTED OK - 3000W for 60 min")
    ha.start()
    run(w, 120)
    if perm_on:
        w.set("input_boolean.ecco_auto_perm_free_power_on", "on")
        w.set("input_datetime.ecco_auto_perm_free_power_until", S.local_str(w.t + 86400))
        w.set("input_datetime.ecco_auto_perm_free_power_given_at", S.local_str(w.t - 60))
        w.set("input_datetime.ecco_auto_perm_free_power_resumed_at", S.local_str(w.t - 30))
        for e, v in (("power_w", "3000.0"), ("minutes", "60.0"), ("runs_per_day", "1.0"), ("energy_wh", "3000.0")):
            w.set(f"input_number.ecco_auto_perm_free_power_{e}", v)
    w.service_handlers[NOTIFY] = lambda e, data: None
    return w, ha


def sent(w):
    return [c for c in w.service_log if c[1] == NOTIFY]


# ===========================================================================================================================
print("[0] static")
SVC = sorted({n["action"] for n in walk(MSG) if isinstance(n, dict) and "action" in n})
check("the only services are the notify target, the helper write, the message and report scripts and the evidence run record",
      SVC == sorted(["input_text.set_value", NOTIFY, "script.ecco_auto_message", "script.ecco_auto_morning_report", "script.ecco_auto_ev_record_run"]), str(SVC))
code = re.sub(r"(?m)^\s*#.*$", "", MSG_TEXT)
check("it never calls the alert script, the alarm stream, a critical or time-sensitive level, a latch or an acknowledge action", not [t for t in ("ecco_alert_raise", "alarm_stream", "critical", "time-sensitive", "ECCO_ACK", "latched", "interruption-level", "priority: high") if t.lower() in code.lower()])
check("it presses, arms, ends and starts nothing: no button, no switch, no turn_on, no turn_off, no number write, no schedule helper", not [t for t in ("button.", "switch.", "turn_on", "turn_off", "input_number.set_value", "schedule_armed", "esphome") if t in code])
check("its tag family is ecco_auto_ and its Android channel is ecco_auto, at default importance", 'tag: "ecco_auto_{{ k | lower }}"' in code and "channel: ecco_auto" in code and "importance: default" in code)
check("the phone call cannot stop anything: continue_on_error", "continue_on_error: true" in code)
check("ASCII only, LF only, no tab, no IP address", all(b < 128 for b in MSG_TEXT.encode()) and "\r" not in MSG_TEXT and "\t" not in MSG_TEXT and not re.search(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", MSG_TEXT))
for need in ("NOT INSTALLED, NOT LIVE-PROVEN", "ITS OWN CHANNEL, NOT THE ALERT CHANNEL", "THE VERDICT", "A missing reading is never clean", "RESTORED OK", "EXACTLY ONE verdict", "JUDGED", "CANCELLED before its start"):
    check(f"the header states: {need!r}", need.lower() in MSG_TEXT.lower())
try:
    render.render_text(MSG_REL, MSG_TEXT, render.parse_site({"schema": "ecco-site/1", "device_slug": "site_dongle"}), render.firmware_actions(ROOT))
    check("the site renderer accepts the package (T-024)", True)
except render.RenderError as exc:
    check("the site renderer accepts the package (T-024)", False, str(exc))
check("no helper carries `initial`", not any(isinstance(n, dict) and "initial" in n for n in walk(MSG)))

# ===========================================================================================================================
print("[1] the message script")
w, ha = world()
call(ha, w, "ecco_auto_message", user=None, title="ECCO automatic Free Power", text="x" * 400, kind="booked")
m = sent(w)
check("one phone message: the text is cut at 200 characters, the tag is ecco_auto_booked, the channel is ecco_auto, the importance default", len(m) == 1 and len(m[0][3]["message"]) == 200 and m[0][3]["data"]["channel"] == "ecco_auto" and m[0][3]["data"]["importance"] == "default", str(m)[:200])
check("the last message is kept in words in a helper (at most 250 characters)", w.state(LAST).startswith("BOOKED: ") and len(w.state(LAST)) <= 250, w.state(LAST))
w, ha = world()
w.fail_services[NOTIFY] = 1
call(ha, w, "ecco_auto_message", user=None, title="t", text="hello", kind="ended")
check("a failing phone service stays inside the message script: the record of the message is still written and the run continues", w.state(LAST).startswith("ENDED: hello") and any("raised" in x for x in w.warnings), str(w.warnings[:2]))
call(ha, w, "ecco_auto_message", user=None, title="t", text="second", kind="ended")
check("and the next message goes out normally", len(sent(w)) >= 1 and w.state(LAST).startswith("ENDED: second"))

# ===========================================================================================================================
print("[2] what is told")
for text, told in (("BOOKED - Free Power 3000 W for 60 min at 2026-12-28 13:00 (a free price); it was armed by ECCO under permission #1", True),
                   ("ABORTED PERMISSION_NOT_VALID before the arm - nothing was armed", True),
                   ("ENDED by the lease guard - a Hold battery, Skip tonight or Prepare for power cut was set; ECCO pressed End & Restore Now once", True),
                   ("NO BOOKING - NO_PLAN_NO_WINDOW", False), ("NO DUMP - CONFIDENCE_NOT_HIGH (automatic Dump to Grid is parked)", False), ("OK - one test period is set", False),
                   ("REFUSED NOT_OWNER - no test period was set", False), ("DUMP_PARKED - a would-have-dumped line was logged; nothing was armed", False)):
    w, ha = world()
    w.set(RESULT, text)
    run(w, 30)
    check(f"{text[:44]!r}: {'told to the owner' if told else 'not told'}", (len(sent(w)) == 1) == told, str(len(sent(w))))
w, ha = world()
w.set(RESULT, "BOOKED - Free Power 3000 W for 60 min at 2026-12-28 13:00 (a free price); it was armed by ECCO under permission #1")
run(w, 30)
msg = sent(w)[0][3]["message"]
check("the BOOKED message says who armed it (ECCO under the permission), what, when, and how to cancel", "armed by ECCO" in msg and "permission #1" in msg and "13:00" in msg and "Off" in msg, msg)
w, ha = world()
w.states.pop(RESULT)
w.set(RESULT, "BOOKED - first")
w.set(RESULT, "BOOKED - first")
run(w, 30)
check("the same text written twice is one change, so one message", len(sent(w)) == 1, str(len(sent(w))))
# the morning report
w, ha = world(start="2026-12-28 07:25:00")
run(w, 6 * 60)
rep = [c for c in sent(w) if "morning" in c[3]["title"].lower()]
check("the morning report goes out once at 07:30 while a permission exists, in plain English", len(rep) == 1 and "Free Power" in rep[0][3]["message"] and "Dump to Grid automation is parked" in rep[0][3]["message"] and "Proof:" in rep[0][3]["message"] and len(rep[0][3]["message"]) <= 200, str([c[3]["message"] for c in rep]))
w, ha = world(start="2026-12-28 07:25:00", perm_on=False)
run(w, 6 * 60)
check("and nothing at all while the permission is OFF (no noise for a feature nobody switched on)", not [c for c in sent(w) if "morning" in c[3]["title"].lower()])
w, ha = world(start="2026-12-28 09:25:00")
run(w, 6 * 60)
check("and nothing at another time of day", not [c for c in sent(w) if "morning" in c[3]["title"].lower()])
w, ha = world(start="2026-12-28 07:25:00")
w.set("input_text.ecco_auto_ev_free_power_last_verdict", "NOT_CLEAN")
w.set("input_text.ecco_auto_ev_free_power_last_origin", "AUTO")
w.set("input_datetime.ecco_auto_ev_free_power_last_run", "2026-12-27 13:55:00")
run(w, 6 * 60)
rep = [c for c in sent(w) if "morning" in c[3]["title"].lower()]
check("the report says how the last run went (not clean, automatic, when)", rep and "not clean" in rep[0][3]["message"] and "auto" in rep[0][3]["message"], str([c[3]["message"] for c in rep]))

# ===========================================================================================================================
print("[3] the verdict of an automatic run")


def lease(w, status="RESTORED OK - original inverter settings verified", end_at=B_END, latch="off", snap="off", op="off", booking=None, perm="on"):
    w.run_until(B_START + 5)
    w.set(ACTIVE, "on")
    w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
    if booking is not None:
        w.set(BOOKING, booking)
    w.run_until(end_at)
    w.set(LATCH, latch)
    w.set(SNAP, snap)
    w.set(OPF, op)
    if perm == "off":
        w.set("input_boolean.ecco_auto_perm_free_power_on", "off")
    w.set(STATUS, status)
    w.set(ACTIVE, "off")
    run(w, 90)


w, ha = world()
lease(w)
check("a clean run (status RESTORED OK, latch off, no flag left, ended on time): CLEAN is recorded, one clean day counted, the owner told", w.state(V) == "CLEAN" and w.state(DAYS) == "1.0" and w.state(PAUSED) == "off" and any("finished cleanly" in c[3]["message"] for c in sent(w)), f"{w.state(V)} {w.state(DAYS)} {[c[3]['message'] for c in sent(w)]}")
for label, kw in (("the settings were not confirmed put back (the status says something else)", dict(status="RESTORING - verifying")),
                  ("the recovery latch is set", dict(latch="on")),
                  ("a snapshot is still held", dict(snap="on")),
                  ("an operation is still in progress", dict(op="on")),
                  ("the run ended 10 minutes early", dict(end_at=B_END - 600)),
                  ("the run ended 10 minutes late", dict(end_at=B_END + 600)),
                  ("the latch cannot be read", dict(latch="unavailable")),
                  ("the status cannot be read", dict(status="unavailable"))):
    w, ha = world()
    lease(w, **kw)
    check(f"{label}: NOT_CLEAN, the function is PAUSED and the owner is told", w.state(V) == "NOT_CLEAN" and w.state(PAUSED) == "on" and w.state(DAYS) == "0.0" and any("NOT clean" in c[3]["message"] for c in sent(w)), f"{w.state(V)} {w.state(PAUSED)} {[c[3]['message'][:60] for c in sent(w)]}")
w, ha = world()
lease(w, perm="off")
check("the owner switched the permission OFF during the run: his own act, nothing is recorded", w.state(V) in ("unknown", "") and w.state(PAUSED) == "off" and not sent(w), f"{w.state(V)} {sent(w)}")
w, ha = world()
lease(w, booking="")
check("a lease with no booking record (an owner's run) is never judged or counted", w.state(V) in ("unknown", "") and not sent(w))
w, ha = world()
lease(w, booking=f"STARTED;1;{int(B_START) - 86400};{int(B_END) - 86400};3000;60;PRICE")
check("a stale booking record from yesterday is never matched to today's lease: it is judged once on its own at the first deadline tick (NOT_CLEAN: nothing can show it was clean) and closed",
      w.state(V) == "NOT_CLEAN" and w.state(BOOKING).startswith("JUDGED;") and len([c for c in sent(w) if "NOT clean" in c[3]["message"]]) == 1 and not [c for c in sent(w) if "finished cleanly" in c[3]["message"]], f"{w.state(V)} {w.state(BOOKING)} {[c[3]['message'][:40] for c in sent(w)]}")
w, ha = world()
w.set("input_text.ecco_auto_ev_free_power_level", "NONE")
lease(w)
check("with no usable evidence the verdict is still recorded and told, but no clean day is counted", w.state(V) == "CLEAN" and w.state(DAYS) in ("0.0", "unknown"), f"{w.state(V)} {w.state(DAYS)}")
w, ha = world()
lease(w)
check("a judged run closes its booking: the record says JUDGED (so the arranger may book again)", w.state(BOOKING).startswith("JUDGED;1;"), w.state(BOOKING))
n_before = len(sent(w))
run(w, 3 * 3600)
check("EXACTLY ONE verdict: two hours of minute ticks later nothing is judged, recorded or told again", w.state(V) == "CLEAN" and w.state(DAYS) == "1.0" and len(sent(w)) == n_before, f"{w.state(DAYS)} {len(sent(w))} {n_before}")
w, ha = world()
w.set(BOOKING, f"BOOKED;1;{int(B_START)};{int(B_END)};3000;60;PRICE")
lease(w)
check("a booking the guard never marked STARTED is not judged at the lease edge (an owner's run near it must not be taken for it) ...", w.state(V) in ("unknown", "") and w.state(BOOKING).startswith("BOOKED;"), f"{w.state(V)} {w.state(BOOKING)}")
run(w, 20 * 60)
check("... but it is judged at its deadline (15 minutes after the booked end): the lease ended on time and was restored, so CLEAN, and closed", w.state(V) == "CLEAN" and w.state(BOOKING).startswith("JUDGED;"), f"{w.state(V)} {w.state(BOOKING)}")

# the deadline path (review finding FPD-4a): a start that failed or was refused has no lease end
def dworld(status="BOOKED", result="FAILED TO START - REJECTED - Free Power already active (attempt 1; nothing written)", st=None):
    w, ha = world()
    w.set(BOOKING, f"{status};1;{int(B_START)};{int(B_END)};3000;60;PRICE")
    w.set("input_text.ecco_free_power_schedule_last_result", result)
    if st:
        w.set(STATUS, st)
    return w, ha


w, ha = dworld()
w.run_until(B_END + 10 * 60)
run(w, 60)
check("a start that failed: before its deadline (10 minutes after the booked end) nothing is recorded yet", w.state(V) in ("unknown", "") and w.state(BOOKING).startswith("BOOKED;"), f"{w.state(V)} {w.state(BOOKING)}")
w.run_until(B_END + 16 * 60)
run(w, 60)
check("a start that failed (FAILED TO START, no lease ever): at the deadline it is NOT_CLEAN, the function is PAUSED, the owner is told, the booking is closed", w.state(V) == "NOT_CLEAN" and w.state(PAUSED) == "on" and w.state(BOOKING).startswith("JUDGED;") and any("NOT clean" in c[3]["message"] for c in sent(w)), f"{w.state(V)} {w.state(PAUSED)} {w.state(BOOKING)} {[c[3]['message'][:50] for c in sent(w)]}")
w, ha = dworld(result="FAILED TO START - no answer from the dongle to attempt 1; outcome unconfirmed, not retried", st="RESTORED OK - original inverter settings verified")
w.run_until(B_END + 16 * 60)
run(w, 60)
check("an outcome that was never confirmed, with yesterday's RESTORED OK still in the status: NOT_CLEAN (a stale status is not proof)", w.state(V) == "NOT_CLEAN" and w.state(PAUSED) == "on", f"{w.state(V)} {w.state(PAUSED)}")
for label, kw in (("a booking that was CANCELLED (before its start, or closed by the capture of its outcome)", dict(status="CANCELLED")),):
    w, ha = dworld(**kw)
    w.run_until(B_END + 30 * 60)
    run(w, 60)
    check(f"{label}: no verdict, nothing recorded, no function paused, no message", w.state(V) in ("unknown", "") and w.state(PAUSED) == "off" and not sent(w), f"{w.state(V)} {w.state(PAUSED)} {len(sent(w))}")
# review finding FPD-10: the shared schedule text is never read at the deadline. A booking that is still BOOKED then had no outcome captured (it was not stopped before the press) and is judged
# whatever the text says NOW: the owner's own later arm-and-cancel writes CANCELLED into the same text and used to excuse a failed automatic start.
for label, res in (("BLOCKED", "BLOCKED - the ECCO recovery latch is set or cannot be read; scheduled Free Power was disarmed and nothing started (reason RECOVERY_LATCH)"),
                   ("CANCELLED (the owner's own later booking, armed and cancelled)", "CANCELLED - scheduled event disarmed"),
                   ("MISSED", "MISSED - not started after a Home Assistant restart")):
    w, ha = dworld(result=res)
    w.run_until(B_END + 16 * 60)
    run(w, 60)
    check(f"FPD-10: a booking still BOOKED at its deadline while the shared text reads {label} is judged NOT_CLEAN, the function paused, the owner told, the booking closed",
          w.state(V) == "NOT_CLEAN" and w.state(PAUSED) == "on" and w.state(BOOKING).startswith("JUDGED;") and any("NOT clean" in c[3]["message"] for c in sent(w)), f"{w.state(V)} {w.state(PAUSED)} {w.state(BOOKING)}")
w, ha = dworld(status="STARTING")
w.run_until(B_END + 16 * 60)
run(w, 60)
check("a booking still STARTING at its deadline (the press was seen and no lease ever came) is judged NOT_CLEAN too", w.state(V) == "NOT_CLEAN" and w.state(PAUSED) == "on" and w.state(BOOKING).startswith("JUDGED;"), f"{w.state(V)} {w.state(PAUSED)} {w.state(BOOKING)}")
w, ha = dworld()
w.set("input_boolean.ecco_auto_perm_free_power_on", "off")
w.run_until(B_END + 16 * 60)
run(w, 60)
check("a permission the owner switched OFF: his own act, nothing recorded, the booking is closed", w.state(V) in ("unknown", "") and w.state(PAUSED) == "off" and w.state(BOOKING).startswith("JUDGED;"), f"{w.state(V)} {w.state(BOOKING)}")
w, ha = dworld(status="STARTED", result="STARTED OK - 3000W for 60 min")
w.run_until(B_START + 5)
w.set(ACTIVE, "on")
w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
w.run_until(B_END + 16 * 60)
run(w, 60)
check("a lease that is STILL ON 15 minutes after the booked end (its end was never seen): NOT_CLEAN, paused, told", w.state(V) == "NOT_CLEAN" and w.state(PAUSED) == "on" and any("still says the run is active" in c[3]["message"] for c in sent(w)), f"{w.state(V)} {w.state(PAUSED)} {[c[3]['message'][:90] for c in sent(w)]}")

# a link drop at the end of the run (review finding FPD-4b): the lease reads unavailable and then OFF; Home Assistant never sees on -> off
def lease_blip(back_after, **kw):
    w, ha = world()
    w.run_until(B_START + 5)
    w.set(ACTIVE, "on")
    w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
    w.run_until(B_END - 30)
    w.set(ACTIVE, "unavailable")
    w.run_until(B_END)
    w.set(STATUS, "RESTORED OK - original inverter settings verified")
    w.run_until(B_END + back_after)
    w.set(ACTIVE, "off")
    run(w, 90)
    return w, ha


w, ha = lease_blip(40)
check("a link drop at the very end (on -> unavailable -> off, back 40 s after the booked end): the run is still judged, CLEAN", w.state(V) == "CLEAN" and w.state(BOOKING).startswith("JUDGED;") and any("finished cleanly" in c[3]["message"] for c in sent(w)), f"{w.state(V)} {w.state(BOOKING)}")
w, ha = lease_blip(600)
check("a link that comes back 10 minutes late: the end time cannot be shown to be on time, so NOT_CLEAN (a missing reading is never clean)", w.state(V) == "NOT_CLEAN" and w.state(PAUSED) == "on", f"{w.state(V)} {w.state(PAUSED)}")
w, ha = world()
w.set(ACTIVE, "unknown")
w.set(ACTIVE, "off")
run(w, 120)
check("a flag that reads unknown and then off before the booked window (a Home Assistant start) judges nothing", w.state(V) in ("unknown", "") and w.state(BOOKING).startswith("STARTED;") and not sent(w), f"{w.state(V)} {w.state(BOOKING)}")

# ===========================================================================================================================
print("[3c] the outcome of a start that was stopped before the press is captured when its booking is disarmed (review finding FPD-10)")
FP_ARMED = "input_boolean.ecco_free_power_schedule_armed"
FP_START = "input_datetime.ecco_free_power_schedule_start"
FP_LAST = "input_text.ecco_free_power_schedule_last_result"
SCRIPT = "script.ecco_free_power_start_scheduled"
RES_BLOCKED = "BLOCKED - the ECCO recovery latch is set or cannot be read; scheduled Free Power was disarmed and nothing started (reason RECOVERY_LATCH)"
RES_CANCELLED = "CANCELLED - scheduled Free Power cancelled before it started"
RES_MISSED = "MISSED - not started after a Home Assistant restart"
RES_FAILED = "FAILED TO START - REJECTED - Free Power already active (attempt 1; nothing written)"


def cworld(sess=None, status="BOOKED", fp_start=None, script="off", start_after=5.0):
    w, ha = world(sess=sess if sess is not None else sess_capture())
    w.set(BOOKING, f"{status};1;{int(B_START)};{int(B_END)};3000;60;PRICE")
    w.set(FP_START, S.local_str(B_START if fp_start is None else fp_start))
    w.set(FP_ARMED, "on")
    w.set(SCRIPT, script)
    w.run_until(B_START + start_after)
    return w, ha


def disarm(w, result=None, settle=10.0):
    if result is not None:
        w.set(FP_LAST, result)
    w.set(FP_ARMED, "off")
    run(w, settle)


CASES = [
    ("BLOCKED (the gate stopped it before the press)", RES_BLOCKED, "CANCELLED"),
    ("CANCELLED (the owner stopped it before the press)", RES_CANCELLED, "CANCELLED"),
    ("MISSED (it fell before a Home Assistant start)", RES_MISSED, "CANCELLED"),
    ("FAILED (the start failed: the dongle offline for the whole retry window)", RES_FAILED, "BOOKED"),
    ("ARMED (nobody wrote an outcome)", "ARMED - 2026-12-28 10:30:00 - 60 min - 3000W", "BOOKED"),
    ("STARTING (the script was still working)", "STARTING - attempt 3 waiting: dongle offline", "BOOKED"),
    ("empty", "", "BOOKED"),
]
for label, res, want in CASES:
    w, ha = cworld()
    disarm(w, res)
    check(f"disarmed at the start, the schedule's outcome is {label}: the booking record says {want}", w.state(BOOKING).startswith(want + ";1;"), w.state(BOOKING))
w, ha = cworld(fp_start=B_START + 900)
disarm(w, RES_CANCELLED)
check("an owner's own booking (another start) armed and cancelled after the automatic one: NOT taken for it, whatever the shared text says", w.state(BOOKING).startswith("BOOKED;1;"), w.state(BOOKING))
for st in ("STARTING", "STARTED", "JUDGED", "CANCELLED"):
    w, ha = cworld(status=st)
    disarm(w, RES_CANCELLED)
    check(f"a booking that already says {st} is never rewritten by the capture", w.state(BOOKING).startswith(st + ";1;"), w.state(BOOKING))
w, ha = cworld(start_after=-20.0)
disarm(w, RES_CANCELLED)
check("a disarm BEFORE the start is not this automation's (the cancel automation of the arranger writes CANCELLED then)", w.state(BOOKING).startswith("BOOKED;1;"), w.state(BOOKING))
w, ha = cworld(script="on")
w.set(FP_ARMED, "off")
run(w, 20)
check("the start script is still running when the helper turns off: nothing is read yet", w.state(BOOKING).startswith("BOOKED;1;"), w.state(BOOKING))
w.set(FP_LAST, RES_CANCELLED)
w.set(SCRIPT, "off")
run(w, 10)
check("... the capture waits for the script to finish and reads the outcome it wrote: CANCELLED", w.state(BOOKING).startswith("CANCELLED;1;"), w.state(BOOKING))
for new_rec, label in ((f"STARTING;1;{int(B_START)};{int(B_END)};3000;60;PRICE", "the press was seen (STARTING)"), (f"BOOKED;2;{int(B_START) + 3600};{int(B_END) + 3600};3000;60;PRICE", "another booking was written")):
    w, ha = cworld(script="on")
    w.set(FP_ARMED, "off")
    run(w, 20)
    w.set(BOOKING, new_rec)
    w.set(FP_LAST, RES_CANCELLED)
    w.set(SCRIPT, "off")
    run(w, 10)
    check(f"while the capture waited for the script, {label}: the new record is left exactly as it is", w.state(BOOKING) == new_rec, w.state(BOOKING))
w, ha = cworld(script="on")
w.set(FP_LAST, "STARTING - attempt 1 waiting")
w.set(FP_ARMED, "off")
run(w, 13 * 60)
check("a start script that never finishes: after 12 minutes the capture reads what is there (not an excuse) and the booking stays BOOKED", w.state(BOOKING).startswith("BOOKED;1;"), w.state(BOOKING))
w, ha = cworld()
disarm(w, RES_CANCELLED)
w.set(FP_START, S.local_str(B_START + 3 * 3600))
w.set(FP_LAST, RES_CANCELLED)
w.set(FP_ARMED, "on")
w.set(FP_ARMED, "off")
run(w, 10)
check("the capture is done once: the owner's later arm and cancel finds the record CANCELLED and rewrites nothing", w.state(BOOKING).startswith("CANCELLED;1;"), w.state(BOOKING))
# the verdict at the deadline: the captured outcome decides, the shared text never does
w, ha = cworld()
disarm(w, RES_CANCELLED)
w.set(FP_LAST, RES_FAILED)
w.run_until(B_END + 16 * 60)
run(w, 60)
check("a start the owner stopped before the press (captured as CANCELLED) is not judged even when the shared text later reads FAILED", w.state(V) in ("unknown", "") and w.state(PAUSED) == "off" and w.state(BOOKING).startswith("CANCELLED;"), f"{w.state(V)} {w.state(PAUSED)} {w.state(BOOKING)}")
w, ha = cworld()
disarm(w, RES_FAILED)
w.set(FP_START, S.local_str(B_START + 3 * 3600))
w.set(FP_LAST, "CANCELLED - scheduled event disarmed")
w.set(FP_ARMED, "on")
w.set(FP_ARMED, "off")
w.run_until(B_END + 16 * 60)
run(w, 60)
check("THE REVIEW'S CASE: the automatic start FAILED, then the owner armed and cancelled his own run (the shared text reads CANCELLED): the failed automatic run is judged NOT_CLEAN, paused, told", w.state(V) == "NOT_CLEAN" and w.state(PAUSED) == "on" and any("NOT clean" in c[3]["message"] for c in sent(w)), f"{w.state(V)} {w.state(PAUSED)} {w.state(BOOKING)}")


def battery_cap(sess: dict) -> list[str]:
    bad: list[str] = []
    try:
        for label, res, want in CASES:
            w, ha = cworld(sess=sess)
            disarm(w, res)
            if not w.state(BOOKING).startswith(want + ";1;"):
                bad.append(f"outcome {label[:20]}")
        w, ha = cworld(sess=sess, fp_start=B_START + 900)
        disarm(w, RES_CANCELLED)
        if not w.state(BOOKING).startswith("BOOKED;1;"):
            bad.append("another start is not taken for it")
        for st in ("STARTING", "STARTED", "JUDGED"):
            w, ha = cworld(sess=sess, status=st)
            disarm(w, RES_CANCELLED)
            if not w.state(BOOKING).startswith(st + ";1;"):
                bad.append(f"{st} is never rewritten")
        w, ha = cworld(sess=sess, start_after=-20.0)
        disarm(w, RES_CANCELLED)
        if not w.state(BOOKING).startswith("BOOKED;1;"):
            bad.append("a disarm before the start is not the capture's")
        for new_rec, label in ((f"STARTING;1;{int(B_START)};{int(B_END)};3000;60;PRICE", "moved on"), (f"BOOKED;2;{int(B_START) + 3600};{int(B_END) + 3600};3000;60;PRICE", "another booking")):
            w, ha = cworld(sess=sess, script="on")
            w.set(FP_ARMED, "off")
            run(w, 20)
            w.set(BOOKING, new_rec)
            w.set(FP_LAST, RES_CANCELLED)
            w.set(SCRIPT, "off")
            run(w, 10)
            if w.state(BOOKING) != new_rec:
                bad.append(f"a record that {label} during the wait is not rewritten")
        w, ha = cworld(sess=sess, script="on")
        w.set(FP_ARMED, "off")
        run(w, 20)
        if not w.state(BOOKING).startswith("BOOKED;1;"):
            bad.append("nothing is read while the script runs")
        w.set(FP_LAST, RES_CANCELLED)
        w.set(SCRIPT, "off")
        run(w, 10)
        if not w.state(BOOKING).startswith("CANCELLED;1;"):
            bad.append("the capture waits for the script")
        w, ha = cworld(sess=sess, script="on")
        w.set(FP_LAST, "STARTING - attempt 1 waiting")
        w.set(FP_ARMED, "off")
        run(w, 13 * 60)
        if not w.state(BOOKING).startswith("BOOKED;1;"):
            bad.append("a script that never finishes is no excuse")
    except Exception as exc:
        bad.append(f"raised {type(exc).__name__}: {exc}"[:90])
    return bad


ctl = battery_cap(sess_capture())
check("control: the unmutated capture passes its battery", ctl == [], str(ctl))
CAP_AUTO = {a["id"]: a for a in SESS["automation"]}["ecco_auto_booking_attempt_closed"]
check("the capture writes only the booking record and reads the shared text; it presses, arms and starts nothing", all(n["action"] == "input_text.set_value" and n["target"]["entity_id"] == BOOKING for n in walk(CAP_AUTO["actions"]) if isinstance(n, dict) and "action" in n), "")
SM = [
    ("the capture does not wait for the start script", "      - wait_template: \"{{ not is_state('script.ecco_free_power_start_scheduled', 'on') }}\"\n        timeout: \"00:12:00\"\n        continue_on_timeout: true\n", ""),
    ("an owner's later booking is taken for the automatic one (the schedule's start need not match)", "               and (as_timestamp(states('input_datetime.ecco_free_power_schedule_start'), 0) | int(0)) == b_start }}\n      - condition: template\n        value_template: \"{{ mine }}\"\n      # the schedule's own start script", "               }}\n      - condition: template\n        value_template: \"{{ mine }}\"\n      # the schedule's own start script"),
    ("a disarm before the start is read too", " and b_start > 0 and as_timestamp(now()) >= b_start\n               and (as_timestamp(states('input_datetime.ecco_free_power_schedule_start'), 0) | int(0)) == b_start }}\n      - condition: template\n        value_template: \"{{ mine }}\"\n      # the schedule's own start script", " and b_start > 0\n               and (as_timestamp(states('input_datetime.ecco_free_power_schedule_start'), 0) | int(0)) == b_start }}\n      - condition: template\n        value_template: \"{{ mine }}\"\n      # the schedule's own start script"),
    ("a booking that changed while the capture waited is rewritten (the start is not compared again)", "{{ b2 | length == 7 and b2[0] == 'BOOKED' and (b2[2] | int(0)) == b_start and stopped }}", "{{ b2 | length == 7 and b2[0] == 'BOOKED' and stopped }}"),
    ("a booking that moved on while the capture waited is rewritten (the status is not read again)", "{{ b2 | length == 7 and b2[0] == 'BOOKED' and (b2[2] | int(0)) == b_start and stopped }}", "{{ b2 | length == 7 and (b2[2] | int(0)) == b_start and stopped }}"),
    ("the record is rewritten whatever the outcome (a failure is excused)", "{{ b2 | length == 7 and b2[0] == 'BOOKED' and (b2[2] | int(0)) == b_start and stopped }}", "{{ b2 | length == 7 and b2[0] == 'BOOKED' and (b2[2] | int(0)) == b_start }}"),
    ("a failed start counts as stopped", "stopped: \"{{ r.startswith('BLOCKED') or r.startswith('CANCELLED') or r.startswith('MISSED') }}\"", "stopped: \"{{ r.startswith('BLOCKED') or r.startswith('CANCELLED') or r.startswith('MISSED') or r.startswith('FAILED') }}\""),
    ("a MISSED start is not excused", "stopped: \"{{ r.startswith('BLOCKED') or r.startswith('CANCELLED') or r.startswith('MISSED') }}\"", "stopped: \"{{ r.startswith('BLOCKED') or r.startswith('CANCELLED') }}\""),
    ("a BLOCKED start is not excused", "stopped: \"{{ r.startswith('BLOCKED') or r.startswith('CANCELLED') or r.startswith('MISSED') }}\"", "stopped: \"{{ r.startswith('CANCELLED') or r.startswith('MISSED') }}\""),
    ("a CANCELLED start is not excused", "stopped: \"{{ r.startswith('BLOCKED') or r.startswith('CANCELLED') or r.startswith('MISSED') }}\"", "stopped: \"{{ r.startswith('BLOCKED') or r.startswith('MISSED') }}\""),
    ("the capture never fires", "        from: \"on\"\n        to: \"off\"\n        id: disarmed\n    actions:\n      - variables:\n          b: \"{{ states('input_text.ecco_auto_booking_free_power').split(';') }}\"\n          b_start: \"{{ b[2] | int(0) if b | length == 7 else 0 }}\"\n          mine: >-\n            {{ b | length == 7 and b[0] == 'BOOKED' and b_start > 0 and as_timestamp(now()) >= b_start", "        from: \"on\"\n        to: \"banana\"\n        id: disarmed\n    actions:\n      - variables:\n          b: \"{{ states('input_text.ecco_auto_booking_free_power').split(';') }}\"\n          b_start: \"{{ b[2] | int(0) if b | length == 7 else 0 }}\"\n          mine: >-\n            {{ b | length == 7 and b[0] == 'BOOKED' and b_start > 0 and as_timestamp(now()) >= b_start"),
]
import copy as _copy
for label, pk in T.mutants(SESS_TEXT, SM):
    s2 = _copy.deepcopy(pk)
    s2["automation"] = [a for a in s2["automation"] if a["id"] == "ecco_auto_booking_attempt_closed"]
    got = battery_cap(s2)
    check(f"capture mutant caught: {label}", bool(got), "the whole battery passed")

# ===========================================================================================================================
print("[4] end to end")
FP_ARMED = "input_boolean.ecco_free_power_schedule_armed"
HOLD = "sensor.ecco_plan_export_hold"


def ew():
    w, ha, d = T.e2e_world([FPS, GATE, PERM, EVID, SESS, GUARD, MSG])
    T.give_permission(ha, w)
    return w, ha, d


w, ha, d = ew()
w.run_until(T.local("10:15"))
run(w, 60)
check("e2e: the arranger booked the 13:00 run and the owner was told who armed it, on the ecco_auto channel only (nothing went through the alert script)",
      w.state(FP_ARMED) == "on" and any("armed by ECCO" in c[3]["message"] for c in sent(w)) and all(c[3]["data"]["channel"] == "ecco_auto" for c in sent(w)) and w.state("input_text.stub_alerts") == "", str([c[3]["message"][:60] for c in sent(w)]))
w.run_until(T.local("14:05"))
run(w, 150)
check("e2e: the run ran 13:00 to 14:00 and ended with RESTORED OK: the watcher recorded CLEAN, counted the clean day and told the owner", w.state(ACTIVE) == "off" and w.state(V) == "CLEAN" and w.state(DAYS) == "1.0" and any("finished cleanly" in c[3]["message"] for c in sent(w)), f"{w.state(ACTIVE)} {w.state(V)} {w.state(DAYS)} {[c[3]['message'][:50] for c in sent(w)]}")
check("e2e: nothing pressed the End button on a clean run", not d.end_presses)
check("e2e: the booking record went BOOKED -> STARTED -> JUDGED and the arranger may book again", w.state(BOOKING).startswith("JUDGED;"), w.state(BOOKING))
w, ha, d = ew()
w.run_until(T.local("13:20"))
w.set(HOLD, "held")
run(w, 240)
check("e2e: a hold mid-run: the guard ends the run once, the run is NOT clean (it ended early), automation for Free Power is PAUSED, and the owner is told", len(d.end_presses) == 1 and w.state(V) == "NOT_CLEAN" and w.state(PAUSED) == "on" and any("NOT clean" in c[3]["message"] for c in sent(w)), f"{d.end_presses} {w.state(V)} {w.state(PAUSED)}")
w.set(HOLD, "clear")
w.run_until(T.local("09:40", "2026-12-29"))
check("e2e: the next morning a paused function books nothing: the permission reads SUSPENDED and the schedule stays unarmed", w.state("sensor.ecco_auto_permission_free_power") == "SUSPENDED" and w.state(FP_ARMED) == "off", w.state("sensor.ecco_auto_permission_free_power"))
w, ha, d = ew()
w.run_until(T.local("13:20"))
call(ha, w, "ecco_auto_perm_off", user=None, function="free_power")
run(w, 240)
check("e2e: the owner's Off mid-run: the guard ends the run, the run is the owner's own act so nothing is recorded as a failure, and the function is not paused", len(d.end_presses) == 1 and w.state(PAUSED) == "off" and w.state(V) in ("unknown", ""), f"{d.end_presses} {w.state(PAUSED)} {w.state(V)}")

# THE REVIEW'S CASE (FPD-2): ECCO books 13:00, the owner taps Off, the owner books his own run at the same time: nothing of it is judged as an automatic run
w, ha, d = ew()
w.run_until(T.local("10:15"))
run(w, 60)
call(ha, w, "ecco_auto_perm_off", user=None, function="free_power")
run(w, 30)
w.set("input_datetime.ecco_free_power_schedule_start", S.local_str(T.local("13:00")))
w.set("input_number.ecco_free_power_schedule_duration", "40.0")
w.set("input_number.ecco_free_power_schedule_power", "2500.0")
w.state_ctx = {"user_id": OWNER}
w.set(FP_ARMED, "on")
w.state_ctx = None
run(w, 120)
w.run_until(T.local("14:10"))
run(w, 240)
check("e2e: Off, then the owner's own run at the same time: it ran (13:00-13:40), nothing was pressed, NO automatic verdict was written (no NOT_CLEAN, nothing paused, no verdict message) and the booking stays CANCELLED",
      not d.end_presses and w.state(V) in ("unknown", "") and w.state(PAUSED) == "off" and w.state(BOOKING).startswith("CANCELLED;") and not [c for c in sent(w) if "automatic Free Power run" in c[3]["message"]] and any(h[1] == ACTIVE and h[2] == "on" for h in w.history),
      f"{d.end_presses} {w.state(V)} {w.state(PAUSED)} {w.state(BOOKING)} {[c[3]['message'][:50] for c in sent(w)]}")

# FPD-10 end to end (1): the gate stops the start before the press, at the start time: the outcome is captured when the booking is disarmed, nothing is judged
w, ha, d = ew()
w.run_until(S.parse_local("2026-12-28 12:59:50"))
d.set_offline(w.t + 0.5, T.local("13:05"))
w.run_until(T.local("13:03"))
check("e2e FPD-10: the dongle link is down at 13:00, the gate disarms the booking before any press (nothing pressed), the schedule's own result says BLOCKED (the gate's text, which ends the start loop) or CANCELLED and the booking is closed as CANCELLED",
      not d.press_log and w.state(FP_ARMED) == "off" and w.state("input_text.ecco_free_power_schedule_last_result").startswith(("BLOCKED", "CANCELLED")) and w.state(BOOKING).startswith("CANCELLED;1;"), f"{d.press_log} {w.state(FP_ARMED)} {w.state('input_text.ecco_free_power_schedule_last_result')} {w.state(BOOKING)}")
w.run_until(T.local("14:20"))
check("e2e FPD-10: and at the deadline nothing is judged: no verdict, nothing paused, no verdict message", w.state(V) in ("unknown", "") and w.state(PAUSED) == "off" and not [c for c in sent(w) if "automatic Free Power run" in c[3]["message"]] and w.state(BOOKING).startswith("CANCELLED;1;"), f"{w.state(V)} {w.state(PAUSED)} {w.state(BOOKING)}")
# FPD-10 end to end (2): THE REVIEW'S CASE. The automatic start is refused by the dongle (FAILED), then the owner arms and cancels his own run: the shared text reads CANCELLED
w, ha, d = ew()
d.flags["snapshot"] = True                                   # the dongle refuses the start at its gate: "saved snapshot pending" (nothing written)
w.run_until(T.local("13:20"))
check("e2e FPD-10 (setup): the automatic start was pressed once, refused by the dongle, the schedule says FAILED TO START and the booking is BOOKED again (the press mark was reverted: no lease ever came)",
      len(d.press_log) == 1 and not d.successes and w.state("input_text.ecco_free_power_schedule_last_result").startswith("FAILED TO START") and w.state(BOOKING).startswith("BOOKED;1;"), f"{d.press_log} {w.state('input_text.ecco_free_power_schedule_last_result')} {w.state(BOOKING)}")
w.run_until(T.local("13:30"))
w.set("input_datetime.ecco_free_power_schedule_start", S.local_str(T.local("13:45")))
w.set("input_number.ecco_free_power_schedule_duration", "30.0")
w.set("input_number.ecco_free_power_schedule_power", "2500.0")
w.state_ctx = {"user_id": OWNER}
w.set(FP_ARMED, "on")
w.state_ctx = None
run(w, 60)
check("e2e FPD-10 (setup): the owner armed his own run for 13:45", w.state(FP_ARMED) == "on" and w.state("input_text.ecco_auto_origin_free_power").startswith("OWNER;"), f"{w.state(FP_ARMED)} {w.state('input_text.ecco_auto_origin_free_power')}")
w.run_until(T.local("13:40"))
call(ha, w, "ecco_free_power_cancel_schedule", user=OWNER, settle=30.0)
check("e2e FPD-10 (setup): the owner cancelled it: the shared schedule text now reads CANCELLED", w.state("input_text.ecco_free_power_schedule_last_result").startswith("CANCELLED") and w.state(FP_ARMED) == "off", w.state("input_text.ecco_free_power_schedule_last_result"))
w.run_until(T.local("14:20"))
check("e2e FPD-10: the FAILED automatic start is still judged at its deadline: NOT_CLEAN, the function PAUSED and the owner told (the old judge read CANCELLED and closed it with nothing)",
      w.state(V) == "NOT_CLEAN" and w.state(PAUSED) == "on" and w.state(BOOKING).startswith("JUDGED;") and any("NOT clean" in c[3]["message"] for c in sent(w)), f"{w.state(V)} {w.state(PAUSED)} {w.state(BOOKING)} {[c[3]['message'][:50] for c in sent(w)]}")
check("e2e FPD-10: the owner's own run was never pressed or touched", len(d.press_log) == 1 and not d.end_presses, f"{d.press_log} {d.end_presses}")

# ===========================================================================================================================
print("[5] mutation")


def dworld_m(msg, status="BOOKED", result="FAILED TO START - REJECTED - Free Power already active (attempt 1; nothing written)"):
    w, ha = world(msg)
    w.set(BOOKING, f"{status};1;{int(B_START)};{int(B_END)};3000;60;PRICE")
    w.set("input_text.ecco_free_power_schedule_last_result", result)
    return w, ha


def lease_blip_m(msg):
    w, ha = world(msg)
    w.run_until(B_START + 5)
    w.set(ACTIVE, "on")
    w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
    w.run_until(B_END - 30)
    w.set(ACTIVE, "unavailable")
    w.run_until(B_END)
    w.set(STATUS, "RESTORED OK - original inverter settings verified")
    w.run_until(B_END + 40)
    w.set(ACTIVE, "off")
    run(w, 90)
    return w, ha


def battery(msg: dict) -> list[str]:
    bad: list[str] = []
    try:
        w, ha = world(msg)
        lease(w)
        if w.state(V) != "CLEAN" or w.state(DAYS) != "1.0":
            bad.append("control clean run")
        for label, kw in (("restore not confirmed", dict(status="RESTORING - verifying")), ("latch", dict(latch="on")), ("snapshot", dict(snap="on")), ("operation", dict(op="on")), ("early", dict(end_at=B_END - 600)), ("late", dict(end_at=B_END + 600))):
            w, ha = world(msg)
            lease(w, **kw)
            if w.state(V) != "NOT_CLEAN":
                bad.append(f"not clean: {label}")
        w, ha = world(msg)
        lease(w)
        run(w, 3 * 3600)
        if w.state(DAYS) != "1.0" or not w.state(BOOKING).startswith("JUDGED;"):
            bad.append("exactly one verdict and the booking is closed")
        w, ha = dworld_m(msg)
        w.run_until(B_END + 16 * 60)
        run(w, 60)
        if w.state(V) != "NOT_CLEAN":
            bad.append("a failed start is judged at its deadline")
        w, ha = dworld_m(msg, status="STARTING")
        w.run_until(B_END + 16 * 60)
        run(w, 60)
        if w.state(V) != "NOT_CLEAN":
            bad.append("a booking still STARTING at its deadline is judged")
        w, ha = dworld_m(msg, status="CANCELLED")
        w.run_until(B_END + 30 * 60)
        run(w, 60)
        if w.state(V) not in ("unknown", "") or w.state(PAUSED) != "off":
            bad.append("a cancelled booking is exempt")
        for res in ("BLOCKED - the ECCO recovery latch is set; scheduled Free Power was disarmed and nothing started (reason RECOVERY_LATCH)", "CANCELLED - scheduled event disarmed"):
            w, ha = dworld_m(msg, result=res)
            w.run_until(B_END + 16 * 60)
            run(w, 60)
            if w.state(V) != "NOT_CLEAN":
                bad.append("the shared schedule text never excuses a failed start at the deadline")
        w, ha = lease_blip_m(msg)
        if w.state(V) != "CLEAN":
            bad.append("a link drop at the end is still judged")
        w, ha = world(msg)
        w.set(ACTIVE, "on")
        w.run_until(B_START + 5)
        w.set(ACTIVE, "off")
        w.set(BOOKING, f"BOOKED;1;{int(B_START)};{int(B_END)};3000;60;PRICE")
        run(w, 5 * 60)
        if w.state(V) not in ("unknown", ""):
            bad.append("a booking nobody marked STARTED is not judged at a lease edge")
        w, ha = world(msg)
        w.set(ACTIVE, "unknown")
        w.set(ACTIVE, "off")
        run(w, 120)
        if w.state(V) not in ("unknown", ""):
            bad.append("a flag that reads off before the booked window judges nothing")
        w, ha = world(msg)
        lease(w, perm="off")
        if w.state(V) not in ("unknown", ""):
            bad.append("owner's off records nothing")
        w, ha = world(msg)
        lease(w, booking="")
        if w.state(V) not in ("unknown", "") or sent(w):
            bad.append("an owner's run is not judged or told")
        w, ha = world(msg)
        w.set(RESULT, "NO BOOKING - NO_PLAN_NO_WINDOW")
        run(w, 30)
        if sent(w):
            bad.append("only booked, aborted and ended are told")
        w, ha = world(msg)
        w.set(RESULT, "BOOKED - Free Power 3000 W for 60 min at 2026-12-28 13:00 (a free price); it was armed by ECCO under permission #1")
        run(w, 30)
        if len(sent(w)) != 1:
            bad.append("booked is told")
        w, ha = world(msg, perm_on=False, start="2026-12-28 07:28:30")
        run(w, 4 * 60)
        if sent(w):
            bad.append("no report while OFF")
        w, ha = world(msg)
        w.fail_services[NOTIFY] = 1
        call(ha, w, "ecco_auto_message", user=None, title="t", text="hello", kind="ended")
        if not w.state(LAST).startswith("ENDED: hello"):
            bad.append("a failing phone stays inside the message script")
        w, ha = world(msg)
        call(ha, w, "ecco_auto_message", user=None, title="t", text="y" * 400, kind="booked")
        if not sent(w) or len(sent(w)[0][3]["message"]) > 200:
            bad.append("200 characters")
    except Exception as exc:
        bad.append(f"raised {type(exc).__name__}: {exc}"[:90])
    return bad


ctl = battery(MSG)
check("control: the unmutated package passes the whole battery", ctl == [], str(ctl))
MM = [
    ("the restore need not be confirmed", "          clean: \"{{ restored and latch_off and flags_clear and on_time and lease_is_off }}\"", "          clean: \"{{ latch_off and flags_clear and on_time and lease_is_off }}\""),
    ("the latch need not be off", "          clean: \"{{ restored and latch_off and flags_clear and on_time and lease_is_off }}\"", "          clean: \"{{ restored and flags_clear and on_time and lease_is_off }}\""),
    ("a held snapshot or operation is accepted", "          clean: \"{{ restored and latch_off and flags_clear and on_time and lease_is_off }}\"", "          clean: \"{{ restored and latch_off and on_time and lease_is_off }}\""),
    ("the end time need not match", "          clean: \"{{ restored and latch_off and flags_clear and on_time and lease_is_off }}\"", "          clean: \"{{ restored and latch_off and flags_clear and lease_is_off }}\""),
    ("the owner's own Off is recorded too", "                value_template: \"{{ owner_off }}\"", "                value_template: \"{{ false }}\""),
    ("the shared schedule text excuses a failed start again (the owner's later arm and cancel writes CANCELLED)", "                value_template: \"{{ owner_off }}\"", "                value_template: \"{{ owner_off or (trigger.id == 'deadline' and b_status == 'BOOKED' and states('input_text.ecco_free_power_schedule_last_result').startswith('CANCELLED')) }}\""),
    ("a cancelled or already judged booking is judged at the deadline", "trigger.id == 'deadline' and b_status in ['BOOKED', 'STARTING', 'STARTED'] and nowt > b_end + 900", "trigger.id == 'deadline' and nowt > b_end + 900"),
    ("a booking that is still STARTING is not judged at the deadline", "trigger.id == 'deadline' and b_status in ['BOOKED', 'STARTING', 'STARTED'] and nowt > b_end + 900", "trigger.id == 'deadline' and b_status in ['BOOKED', 'STARTED'] and nowt > b_end + 900"),
    ("a booking nobody marked STARTED is judged at a lease edge", "trigger.id != 'deadline' and b_status == 'STARTED' and nowt >= b_start - 120", "trigger.id != 'deadline' and b_status in ['BOOKED', 'STARTED'] and nowt >= b_start - 120"),
    ("a lease edge outside the booked window is judged", " and nowt >= b_start - 120 and nowt <= b_end + 900)) }}", ")) }}"),
    ("the link-drop trigger never fires", "          - unavailable\n        to: \"off\"\n        id: lease_back", "          - unavailable\n        to: \"banana\"\n        id: lease_back"),
    ("the lease-end trigger needs a previous state that never occurs (a `from` the shared interpreter would ignore)", "        from: \"on\"\n        to: \"off\"\n        id: lease_off", "        from: \"banana\"\n        to: \"off\"\n        id: lease_off"),
    ("a `from` of unknown or unavailable is not needed (the link-drop trigger fires from on too)", "        from:\n          - unknown\n          - unavailable\n        to: \"off\"\n        id: lease_back", "        from:\n          - banana\n        to: \"off\"\n        id: lease_back"),
    ("there is no deadline", "        id: deadline\n        minutes: \"/1\"", "        id: deadline\n        minutes: \"/9999\""),
    ("a judged booking is not closed", "      # the booking is closed: exactly one verdict per run\n      - action: input_text.set_value\n        target:\n          entity_id: input_text.ecco_auto_booking_free_power\n        data:\n          value: \"{{ 'JUDGED;' ~ (b[1:] | join(';')) }}\"\n", ""),

    ("every result is told", "          {{ trigger.to_state.state.startswith('BOOKED') or trigger.to_state.state.startswith('ABORTED') or trigger.to_state.state.startswith('ENDED') }}", "          {{ true }}"),
    ("the report goes out while OFF", " and not is_state('sensor.ecco_auto_permission_free_power', 'OFF') }}\"", " }}\""),
    ("a failing phone stops the script", "      - action: notify.mobile_app_OWNER_PHONE\n        continue_on_error: true\n", "      - action: notify.mobile_app_OWNER_PHONE\n"),
    ("the text is not cut", "          body: \"{{ (text | default('') | string)[:200] }}\"", "          body: \"{{ (text | default('') | string) }}\""),
]
for label, mm in T.mutants(MSG_TEXT, MM):
    got = battery(mm)
    check(f"mutant caught: {label}", bool(got), "the whole battery passed")

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED in the automatic path messages:")
    for failure in FAILURES:
        print("  -", failure)
    sys.exit(1)
print("all the automatic path messages checks passed")
