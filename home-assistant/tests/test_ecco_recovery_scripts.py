"""Offline suite for the four R1 recovery scripts (home-assistant/packages/the profile actions package; WP2; contract HA-013..HA-016).

  [0] static    the scripts exist, are operator-only (no automation, schedule, blueprint, other script, dashboard-less package or helper calls them), call only the dongle's
                recovery action (and the dongle's own recovery arm), carry no field except the mode, and the old three wrappers are unchanged
  [1] restore   RESTORE_PROFILE 'RESTORE <generation>' only when the saved profile reads VALID and the generation is a number
  [2] reactivate REACTIVATE 'REACTIVATE <event_seq>' only when the dongle's own readiness is on; a whole-number event number such as 1.0 or 7.0 is sent as 1 or 7, and
                anything else (1.5, nan, inf, -1, unknown, empty ...) is refused with a visible notice and nothing is sent (ramp23, ha-fixes)
  [3] accept    arms, waits up to 10 s, then ACCEPT 'ACCEPT <event_seq>'; never without a latch; an arm that never reads on is turned off and nothing is called; the same event
                number rule as re-activate, and an unreadable number refuses BEFORE the arm is touched
  [4] mode      SET_MODE 'MODE <mode>' for PROTECT_ONLY and FULL only
"""
from __future__ import annotations

import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import yaml  # noqa: E402

import _wp2_sim as W  # noqa: E402

PKGS = pathlib.Path(__file__).resolve().parents[1] / "packages"
FILE = PKGS / "ecco_fall" "back_profile_actions.yaml"
TEXT = FILE.read_text(encoding="utf-8")
DOC = yaml.load(TEXT, Loader=W._Loader)
T = W.Suite("recovery scripts (ecco_fall" "back_profile_actions.yaml)")


# the repository's exit gate (registry/tests/test_offline_suite_exit_codes.py) wants a module-level FAILURES list, a check() that appends to it and a literal
# `if FAILURES:` that exits non-zero after the last check; the shared Suite object prints the PASS and FAIL lines and the summary
FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    T.check(name, ok, detail)
    if not ok:
        FAILURES.append(name)
D = W.D
NEW = ("ecco_recovery_restore_profile", "ecco_recovery_reactivate", "ecco_recovery_accept", "ecco_recovery_set_mode")
EXE = "esphome.ecco_clock_dongle_recovery_execute"


def world(**kw):
    s = W.wp2_world("ecco_fall" "back_profile_actions", **kw)
    s.calls_made = []
    # the ESPHome service layer coerces every argument to the declared type (cv.string), so the model compares the target id as text
    s.services[EXE] = lambda ents, data: s.calls_made.append({k: str(v) for k, v in data.items()})
    s.services["switch.turn_on"] = lambda ents, data: s.set(ents[0], "on")        # the arm follows its switch (the firmware would too)
    s.services["switch.turn_off"] = lambda ents, data: s.set(ents[0], "off")
    return s


# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [0] static
T.section("0 static")
check("the file is the old three wrappers plus the reset helper plus the four recovery scripts", sorted(DOC["script"]) == sorted(
    ["ecco_fall" "back_profile_save", "ecco_fall" "back_profile_replace_corrupt", "ecco_fall" "back_profile_invalidate", "ecco_fall" "back_reset_high_water", *NEW]), str(sorted(DOC["script"])))
check("the four new scripts are single-run (mode single)", all(DOC["script"][n]["mode"] == "single" for n in NEW))
check("only set_mode has a field, and it is the mode", [n for n in NEW if DOC["script"][n].get("fields")] == ["ecco_recovery_set_mode"] and list(DOC["script"]["ecco_recovery_set_mode"]["fields"]) == ["mode"])
body = {n: yaml.dump(DOC["script"][n]) for n in NEW}
for n in NEW:
    services = sorted(set(re.findall(r"action: ([a-z_.]+)", body[n].replace("- action", "action"))))
    # CHANGED DELIBERATELY (ramp23, ha-fixes): re-activate and accept also create or dismiss ONE persistent notice about an unreadable event number (nothing else is added)
    allowed = {EXE, "switch.turn_on", "switch.turn_off", "persistent_notification.create", "persistent_notification.dismiss"}
    check(f"{n} calls only the recovery action, the recovery arm and the event-number notice", set(services) <= allowed and EXE in services, str(services))
check("only re-activate and accept touch the event-number notice, and only with create and dismiss", all(
    ("persistent_notification" in body[n]) == (n in ("ecco_recovery_reactivate", "ecco_recovery_accept")) for n in NEW))
check("no script writes an inverter register, a number, a button or the profile (no fallback_profile_execute in the new scripts)", all(
    "fallback_profile_execute" not in b and "button." not in b and "number." not in b.replace("input_number", "") for b in body.values()))
# the whole-number rule is written once per script and is strict: digits, optional .0, at most ten digits, nothing above the 32-bit counter, no loosening anywhere
STRICT = "regex_match('^(0|[1-9][0-9]{0,9})([.]0+)?$')"
check("re-activate and accept both carry the strict whole-number rule and the 4294967295 bound, and restore does not use it",
      TEXT.count(STRICT) == 2 and TEXT.count("n <= 4294967295") == 2
      and all(TEXT.index("ecco_recovery_reactivate:\n") < m.start() < TEXT.index("ecco_recovery_set_mode:\n") for m in re.finditer(re.escape(STRICT), TEXT)))
check("the readiness and latch checks still come BEFORE the event number check in both scripts (a refusal by readiness stays silent as before)", all(
    TEXT.index(f"{h}") < TEXT.index("value_template: \"{{ not ((seq | string)", TEXT.index(f"{h}")) for h in ("ecco_recovery_reactivate:\n", "ecco_recovery_accept:\n")))
check("the header states: never called from an automation, none re-ticks, none raises", "NEVER called from an automation" in TEXT and "none re-ticks a source and none raises" in TEXT)
refs = []
for p in sorted(PKGS.glob("*.yaml")):
    if p == FILE:
        continue
    t = p.read_text(encoding="utf-8")
    refs += [p.name for n in NEW if n in t]
check("no other package mentions any of the four scripts (operator-only: not an automation, schedule or another script)", refs == [], str(refs))
check("no automation in this file", "automation" not in DOC)
check("ASCII and LF", all(ord(c) < 128 for c in TEXT) and "\r" not in TEXT)
check("no real prefix, token or address", "http" not in TEXT and "192.168." not in TEXT)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [1] restore
T.section("1 restore profile")
s = world()
s.run_script("ecco_recovery_restore_profile", {}, wait=4)
check("a VALID profile with generation 12: ONE call RESTORE_PROFILE with 'RESTORE 12'", s.calls_made == [{"action": "RESTORE_PROFILE", "target_id": "12", "confirmation": "RESTORE 12"}], str(s.calls_made))
for state in ("INVALIDATED", "NOT_CAPTURED", "CORRUPT", "PROFILE_STALE", "unknown", "unavailable", ""):
    s = world()
    s.set(f"sensor.{D}_ecco_fall" f"back_profile_state", state)
    s.run_script("ecco_recovery_restore_profile", {}, wait=4)
    check(f"profile state {state!r}: refused, no call", s.calls_made == [])
for summ in ("unknown", "unavailable", "", "id=ab;hw=3", "g=;id=ab", "g=abc;id=1", "g=-1", "g=12.5"):
    s = world()
    s.set(f"sensor.{D}_ecco_fall" f"back_profile_summary", summ)
    s.run_script("ecco_recovery_restore_profile", {}, wait=4)
    check(f"summary {summ!r}: refused, no call", s.calls_made == [])
s = world()
s.set(f"sensor.{D}_ecco_fall" f"back_profile_summary", "v=2;n230=185;sv=3;g=40;id=ff;hw=40;newkey=x")
s.run_script("ecco_recovery_restore_profile", {}, wait=4)
check("the generation is read from the right key among appended ones (g= not hw=)", s.calls_made and s.calls_made[0]["target_id"] == "40", str(s.calls_made))

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [2] reactivate
T.section("2 re-activate")
s = world()
s.set(f"binary_sensor.{D}_ecco_recovery_ready", "on")
s.run_script("ecco_recovery_reactivate", {}, wait=4)
check("ready and event_seq 7: ONE call REACTIVATE with 'REACTIVATE 7'", s.calls_made == [{"action": "REACTIVATE", "target_id": "7", "confirmation": "REACTIVATE 7"}], str(s.calls_made))
for rd in ("off", "unavailable", "unknown"):
    s = world()
    s.set(f"binary_sensor.{D}_ecco_recovery_ready", rd)
    s.run_script("ecco_recovery_reactivate", {}, wait=4)
    check(f"readiness {rd}: refused in Home Assistant, no call", s.calls_made == [])
for seq in ("unknown", "unavailable", "", "x"):
    s = world()
    s.set(f"binary_sensor.{D}_ecco_recovery_ready", "on")
    s.set(f"sensor.{D}_ecco_recovery_event_seq", seq)
    s.run_script("ecco_recovery_reactivate", {}, wait=4)
    check(f"event_seq {seq!r}: refused, no call", s.calls_made == [])

NOTICE = "ecco_recovery_event_number"
# a whole-number event number is sent as plain digits: the value read, and what must be sent (None = refused, nothing sent, a notice is created)
SEQ_CASES = [("7", "7"), ("1.0", "1"), ("7.0", "7"), ("7.00", "7"), ("0", "0"), ("0.0", "0"), ("12", "12"), ("1000000", "1000000"), ("4294967295", "4294967295"), ("4294967295.0", "4294967295"),
             ("1.5", None), ("7.5", None), ("0.5", None), ("1.0.0", None), ("7.", None), (".5", None), ("nan", None), ("inf", None), ("-inf", None), ("infinity", None), ("NaN", None),
             ("-1", None), ("-1.0", None), ("+7", None), ("007", None), ("00", None), ("1e3", None), ("1E3", None), ("1_0", None), ("0x10", None), ("1,0", None), ("7 ", None), (" 7", None),
             ("4294967296", None), ("4294967296.0", None), ("99999999999999999999", None), ("1" * 400, None), ("unknown", None), ("unavailable", None), ("", None), ("x", None), ("None", None),
             ("true", None), ("1.0abc", None), ("7; DROP", None), ("7\n8", None)]
for val, want in SEQ_CASES:
    s = world()
    s.set(f"binary_sensor.{D}_ecco_recovery_ready", "on")
    s.set(f"sensor.{D}_ecco_recovery_event_seq", val)
    s.run_script("ecco_recovery_reactivate", {}, wait=4)
    label = f"event_seq {val[:12]!r}" + ("..." if len(val) > 12 else "")
    if want is not None:
        check(f"{label}: ONE call REACTIVATE with the whole number {want}, sent as plain digits, no notice", s.calls_made == [{"action": "REACTIVATE", "target_id": want, "confirmation": f"REACTIVATE {want}"}]
              and NOTICE not in s.notifications, str(s.calls_made))
    else:
        check(f"{label}: refused, nothing is sent, and a visible notice says so", s.calls_made == [] and NOTICE in s.notifications and "not a whole number" in s.notifications[NOTICE]["message"], str(s.calls_made))
    check(f"{label}: no template error", s.template_errors == [], str(s.template_errors))
s = world()
s.set(f"binary_sensor.{D}_ecco_recovery_ready", "on")
s.set(f"sensor.{D}_ecco_recovery_event_seq", "1.5")
s.run_script("ecco_recovery_reactivate", {}, wait=4)
s.set(f"sensor.{D}_ecco_recovery_event_seq", "1.0")
s.run_script("ecco_recovery_reactivate", {}, wait=4)
check("a later press that reads a whole number sends it and dismisses the old notice", s.calls_made == [{"action": "REACTIVATE", "target_id": "1", "confirmation": "REACTIVATE 1"}] and NOTICE not in s.notifications, str(s.calls_made))
s = world()
s.set(f"sensor.{D}_ecco_recovery_event_seq", "1.5")
s.run_script("ecco_recovery_reactivate", {}, wait=4)
check("readiness off AND a bad number: still refused silently as before (no call), the readiness check stays first", s.calls_made == [])
s = world()
s.set(f"binary_sensor.{D}_ecco_recovery_ready", "on")
s.set(f"sensor.{D}_ecco_recovery_event_seq", "1.0")
s.run_script("ecco_recovery_reactivate", {}, wait=4)
check("event_seq 1.0 reaches the dongle as text 1 (the service layer's cv.string sees the same characters as the confirmation)", s.service_log and s.service_log[-1][3]["target_id"] in ("1", 1) and s.service_log[-1][3]["confirmation"] == "REACTIVATE 1", str(s.service_log[-1:]))

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [3] accept
T.section("3 accept")
s = world()
s.set(f"binary_sensor.{D}_ecco_recovery_required", "on")
s.run_script("ecco_recovery_accept", {}, wait=5)
check("latched: the arm is turned on and ONE call ACCEPT with 'ACCEPT 7' is made", s.calls_made == [{"action": "ACCEPT", "target_id": "7", "confirmation": "ACCEPT 7"}]
        and any(c[1] == "switch.turn_on" for c in s.service_log), str(s.calls_made))
s = world()
s.run_script("ecco_recovery_accept", {}, wait=5)
check("with the latch OFF: refused before the arm is touched", s.calls_made == [] and not [c for c in s.service_log if c[1].startswith("switch.")])
s = world()
s.set(f"binary_sensor.{D}_ecco_recovery_required", "unavailable")
s.run_script("ecco_recovery_accept", {}, wait=5)
check("with an UNREADABLE latch the accept is still possible (an unreadable latch counts as latched) and calls with the sequence", len(s.calls_made) == 1)
s = world()
s.set(f"binary_sensor.{D}_ecco_recovery_required", "on")
s.services["switch.turn_on"] = lambda ents, data: None           # the arm never reads on
s.run_script("ecco_recovery_accept", {}, wait=15)
check("an arm that never reads on: after 10 s it is turned off again and NOTHING is called", s.calls_made == [] and [c[1] for c in s.service_log if c[1].startswith("switch.")] == ["switch.turn_on", "switch.turn_off"],
        str([c[1] for c in s.service_log]))
s = world()
s.set(f"binary_sensor.{D}_ecco_recovery_required", "on")
s.set(f"sensor.{D}_ecco_recovery_event_seq", "unknown")
s.run_script("ecco_recovery_accept", {}, wait=5)
check("an unreadable event_seq: refused, the arm is not touched", s.calls_made == [] and not [c for c in s.service_log if c[1].startswith("switch.")])

for val, want in SEQ_CASES:
    s = world()
    s.set(f"binary_sensor.{D}_ecco_recovery_required", "on")
    s.set(f"sensor.{D}_ecco_recovery_event_seq", val)
    s.run_script("ecco_recovery_accept", {}, wait=5)
    label = f"accept, event_seq {val[:12]!r}" + ("..." if len(val) > 12 else "")
    if want is not None:
        check(f"{label}: arm on, ONE call ACCEPT with the whole number {want}", s.calls_made == [{"action": "ACCEPT", "target_id": want, "confirmation": f"ACCEPT {want}"}]
              and NOTICE not in s.notifications and any(c[1] == "switch.turn_on" for c in s.service_log), str(s.calls_made))
    else:
        check(f"{label}: refused BEFORE the arm is touched, a visible notice says so", s.calls_made == [] and not [c for c in s.service_log if c[1].startswith("switch.")]
              and NOTICE in s.notifications and "not a whole number" in s.notifications[NOTICE]["message"], str(s.calls_made))
    check(f"{label}: no template error", s.template_errors == [], str(s.template_errors))
s = world()
s.set(f"binary_sensor.{D}_ecco_recovery_required", "on")
s.set(f"sensor.{D}_ecco_recovery_event_seq", "1.0")
s.services["switch.turn_on"] = lambda ents, data: None           # the arm never reads on: the whole number was still read and sent as 1 only when the arm reads on
s.run_script("ecco_recovery_accept", {}, wait=15)
check("event_seq 1.0 with an arm that never reads on: turned off again and NOTHING is called", s.calls_made == [] and [c[1] for c in s.service_log if c[1].startswith("switch.")] == ["switch.turn_on", "switch.turn_off"])

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [4] mode
T.section("4 set mode")
for mode in ("PROTECT_ONLY", "FULL"):
    s = world()
    s.run_script("ecco_recovery_set_mode", {"mode": mode}, wait=5)
    check(f"{mode}: arm then ONE SET_MODE call with 'MODE {mode}'", s.calls_made == [{"action": "SET_MODE", "target_id": mode, "confirmation": f"MODE {mode}"}], str(s.calls_made))
for mode in ("", "full", "FULLY", "PROTECT", "x; FULL", None):
    s = world()
    s.run_script("ecco_recovery_set_mode", {} if mode is None else {"mode": mode}, wait=5)
    check(f"mode {mode!r}: refused before the arm is touched", s.calls_made == [] and not [c for c in s.service_log if c[1].startswith("switch.")])
s = world()
s.services["switch.turn_on"] = lambda ents, data: None
s.run_script("ecco_recovery_set_mode", {"mode": "FULL"}, wait=15)
check("an arm that never reads on: turned off, nothing called", s.calls_made == [] and [c[1] for c in s.service_log if c[1].startswith("switch.")] == ["switch.turn_on", "switch.turn_off"])
check("no template error and no unregistered service in any run", s.template_errors == [] and s.unsupported_calls == [])

T.finish()
if FAILURES:
    sys.exit(1)
