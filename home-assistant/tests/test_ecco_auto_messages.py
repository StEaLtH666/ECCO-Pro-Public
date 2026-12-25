"""Offline suite for the owner's messages of the automatic path (home-assistant/packages/ecco_auto_messages.yaml): work item A9, the phone part.

The package only WATCHES and TELLS, on its OWN channel (not the alert channel), and writes the verdict of an automatic run into the evidence record. This suite runs the REAL package YAMLs on the FPS1
interpreter (_ha_script_sim.py, unchanged):

  [0] static     the only services, no alert script, no alarm stream, its own tag family and Android channel, ASCII / LF, the site render, the header
  [1] message    the message script: at most 200 characters, its own channel and tag, a failing phone service stays inside it
  [2] triggers   BOOKED, ABORTED and ENDED results are told, nothing else is; the morning report at 07:30 only while a permission exists and says what happened
  [3] verdict    a lease that ends inside the booked window is judged CLEAN or NOT CLEAN by the rules of the header, recorded in the evidence record, and told; the owner's own Off records nothing;
                 an owner's run, a stale booking and a missing reading are never counted clean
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
from test_ecco_auto_support import ROOT, OWNER, S, check, call, new_world, run, walk  # noqa: E402

import ecco_site_render as render  # noqa: E402

MSG_REL = "home-assistant/packages/ecco_auto_messages.yaml"
MSG_TEXT, MSG = T.load_pkg("ecco_auto_messages.yaml")
_P, PERM = T.load_pkg("ecco_auto_permission.yaml")
_E, EVID = T.load_pkg("ecco_auto_evidence.yaml")
_S, SESS = T.load_pkg("ecco_auto_sessions.yaml")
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


def world(msg=None, perm_on=True, start=START):
    w, ha = new_world([PERM, EVID, sess_quiet(), msg if msg is not None else MSG], start=start)
    w.set("sensor.ecco_auto_boot_probe", "up")
    w.set(BUILD, BUILD_A)
    w.set("input_text.ecco_auto_ev_free_power_level", "LEFT_ALONE")
    w.set("input_text.ecco_auto_ev_free_power_firmware", BUILD_A)
    w.set("input_number.ecco_auto_ev_free_power_power_w", "3000.0")
    w.set(LATCH, "off")
    for e, v in ((ACTIVE, "off"), (STATUS, "IDLE"), (SNAP, "off"), (OPF, "off")):
        w.set(e, v)
    w.set(BOOKING, f"BOOKED;1;{int(B_START)};{int(B_END)};3000;60;PRICE")
    w.set(RESULT, "")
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
for need in ("NOT INSTALLED, NOT LIVE-PROVEN", "ITS OWN CHANNEL, NOT THE ALERT CHANNEL", "THE VERDICT", "A missing reading is never clean", "RESTORED OK"):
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
lease(w, booking=f"BOOKED;1;{int(B_START) - 86400};{int(B_END) - 86400};3000;60;PRICE")
check("a stale booking record from yesterday is never matched", w.state(V) in ("unknown", "") and not sent(w))
w, ha = world()
w.set("input_text.ecco_auto_ev_free_power_level", "NONE")
lease(w)
check("with no usable evidence the verdict is still recorded and told, but no clean day is counted", w.state(V) == "CLEAN" and w.state(DAYS) in ("0.0", "unknown"), f"{w.state(V)} {w.state(DAYS)}")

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

# ===========================================================================================================================
print("[5] mutation")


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
    ("the restore need not be confirmed", "          clean: \"{{ restored and latch_off and flags_clear and on_time }}\"", "          clean: \"{{ latch_off and flags_clear and on_time }}\""),
    ("the latch need not be off", "          clean: \"{{ restored and latch_off and flags_clear and on_time }}\"", "          clean: \"{{ restored and flags_clear and on_time }}\""),
    ("a held snapshot or operation is accepted", "          clean: \"{{ restored and latch_off and flags_clear and on_time }}\"", "          clean: \"{{ restored and latch_off and on_time }}\""),
    ("the end time need not match", "          clean: \"{{ restored and latch_off and flags_clear and on_time }}\"", "          clean: \"{{ restored and latch_off and flags_clear }}\""),
    ("the owner's own Off is recorded too", "        value_template: \"{{ mine and not owner_off }}\"", "        value_template: \"{{ mine }}\""),
    ("an owner's run is judged too", "          mine: \"{{ b | length == 7 and b[0] == 'BOOKED' and b_start > 0 and nowt >= b_start - 120 and nowt <= b_end + 900 }}\"", "          mine: \"{{ true }}\""),
    ("every result is told", "          {{ trigger.to_state.state.startswith('BOOKED') or trigger.to_state.state.startswith('ABORTED') or trigger.to_state.state.startswith('ENDED') }}", "          {{ true }}"),
    ("the report goes out while OFF", " and not is_state('sensor.ecco_auto_permission_free_power', 'OFF') }}\"", " }}\""),
    ("a failing phone stops the script", "      - action: notify.mobile_app_OWNER_PHONE\n        continue_on_error: true\n", "      - action: notify.mobile_app_OWNER_PHONE\n"),
    ("the text is not cut", "          body: \"{{ (text | default('') | string)[:200] }}\"", "          body: \"{{ (text | default('') | string) }}\""),
]
for label, mm in T.mutants(MSG_TEXT, MM):
    got = battery(mm)
    check(f"mutant caught: {label}", bool(got), "the whole battery passed")

T.finish("the automatic path messages")
