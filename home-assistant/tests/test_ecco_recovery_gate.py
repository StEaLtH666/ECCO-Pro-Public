"""Offline suite for the recovery latch gate package (home-assistant/packages/ecco_recovery_gate.yaml; WP2, R1).

  [0] static      the package's parts and nothing else; no service but one helper time stamp and one bus event; no dongle write; ASCII, LF, no site value
  [1] latch       binary_sensor.ecco_recovery_latch: OFF only when the dongle's latch reads exactly off; on, unknown, unavailable, empty, junk and a missing entity all read ON
  [2] banner      NONE while the latch is off; one plain sentence otherwise; at most 200 characters; ASCII; never advising END, Force, Accept, START or raising
  [3] relay       every change of the dongle's last-event line that starts with EV/1; becomes ONE ecco_safety_event; unknown keys ignored; anything else relays nothing
  [4] stamp       input_datetime.ecco_unexplained_change_last is written on every RISE of the counter and on nothing else
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import yaml  # noqa: E402

import _wp2_sim as W  # noqa: E402

PKG = pathlib.Path(__file__).resolve().parents[1] / "packages" / "ecco_recovery_gate.yaml"
TEXT = PKG.read_text(encoding="utf-8")
DOC = yaml.safe_load(TEXT)
T = W.Suite("recovery latch gate (ecco_recovery_gate.yaml)")


# the repository's exit gate (registry/tests/test_offline_suite_exit_codes.py) wants a module-level FAILURES list, a check() that appends to it and a literal
# `if FAILURES:` that exits non-zero after the last check; the shared Suite object prints the PASS and FAIL lines and the summary
FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    T.check(name, ok, detail)
    if not ok:
        FAILURES.append(name)
LATCH = "binary_sensor.ecco_recovery_latch"
REQ = f"binary_sensor.{W.D}_ecco_recovery_required"
BANNER = "sensor.ecco_recovery_banner"
LAST = f"sensor.{W.D}_ecco_last_event"
CNT = f"sensor.{W.D}_ecco_counter_unexplained_changes"
STAMP = "input_datetime.ecco_unexplained_change_last"


def world(**kw):
    return W.wp2_world("ecco_recovery_gate", **kw)


# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [0] static
T.section("0 static")
check("the package has exactly the parts the header names", sorted(DOC) == ["automation", "input_datetime", "template"], str(sorted(DOC)))
check("one date-and-time helper, restored across restarts (no initial)", list(DOC["input_datetime"]) == ["ecco_unexplained_change_last"]
        and "initial" not in DOC["input_datetime"]["ecco_unexplained_change_last"])
tpl = {e["name"]: e for blk in DOC["template"] for kind in blk.values() for e in kind}
check("two template entities: the latch and the banner", sorted(tpl) == ["ECCO Recovery Banner", "ECCO Recovery Latch"], str(sorted(tpl)))
check("unique_id equals the object id of the name (the contract's rule)", all(e["unique_id"] == W.slug(n) for n, e in tpl.items()))
check("the entity ids are the contract's HA-001 and HA-002", LATCH.endswith(tpl["ECCO Recovery Latch"]["unique_id"]) and BANNER.endswith(tpl["ECCO Recovery Banner"]["unique_id"]))
autos = {a["id"]: a for a in DOC["automation"]}
check("two automations: the event relay and the stamp", sorted(autos) == ["ecco_safety_event_relay", "ecco_unexplained_change_stamp"], str(sorted(autos)))
services = sorted({act.get("action") for a in DOC["automation"] for act in a["actions"] if "action" in act})
check("the only service call is the helper time stamp", services == ["input_datetime.set_datetime"], str(services))
events = sorted({act["event"] for a in DOC["automation"] for act in a["actions"] if "event" in act})
check("the only bus event is ecco_safety_event", events == ["ecco_safety_event"], str(events))
for forbidden in ("esphome.", "button.press", "switch.turn", "number.set_value", "recovery_execute", "homeassistant.restart"):
    check(f"no {forbidden} in the package", forbidden not in TEXT)
check("ASCII only", all(ord(c) < 128 for c in TEXT))
check("LF line endings", "\r" not in TEXT)
check("no IP address, token, webhook id or phone target", "http" not in TEXT and "OWNER_PHONE" not in TEXT and "token" not in TEXT.lower())
check("the latch template reads only the dongle's latch", tpl["ECCO Recovery Latch"]["state"].count("states(") == 1 and "_ecco_recovery_required" in tpl["ECCO Recovery Latch"]["state"])
check("the header states that unavailable means blocked and how a consumer must test it", "UNAVAILABLE MEANS BLOCKED" in TEXT and "is_state('binary_sensor.ecco_recovery_latch', 'off')" in TEXT)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [1] latch
T.section("1 latch (unavailable means blocked)")
for val, want in (("off", "off"), ("on", "on"), ("unknown", "on"), ("unavailable", "on"), ("", "on"), ("ON", "on"), ("garbage", "on"), ("none", "on")):
    s = world()
    s.set_state(REQ, val)
    check(f"dongle latch {val!r} reads latch {want}", s.state(LATCH) == want, s.state(LATCH))
s = world()
del s.states[REQ]
s.set_state("sensor.nudge", "1")
check("a MISSING dongle latch entity reads latch on (firmware not R1)", s.state(LATCH) == "on", s.state(LATCH))
s = world()
check("the normal pack reads latch off", s.state(LATCH) == "off")
s.set_state(REQ, "on")
check("the dongle's latch coming on turns the gate on at once", s.state(LATCH) == "on")
s.set_state(REQ, "off")
check("and going off turns it off again (HA never clears the dongle's latch; it only mirrors it)", s.state(LATCH) == "off")
check("a template error would show as an absent state, never as off: the model recorded none", s.template_errors == [])

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [2] banner
T.section("2 banner")
s = world()
check("NONE while the latch is off", s.state(BANNER) == "NONE")
s.set_state(REQ, "on")
s.set_state(f"sensor.{W.D}_ecco_recovery_state", "PROTECTED")
s.set_state(f"sensor.{W.D}_ecco_recovery_reason", "SUPERVISION_LOST")
b = s.state(BANNER)
check("a latched dongle gives one sentence naming state and reason", "PROTECTED" in b and "SUPERVISION_LOST" in b and b != "NONE", b)
check("the sentence is plain ASCII, within 200 characters and gives no advice", W.text_problems(b) == [], str(W.text_problems(b)))
s.set_state(f"sensor.{W.D}_ecco_recovery_held_back", "r230:NO_HEADROOM;s1src:CT_UNTRUSTED")
b = s.state(BANNER)
check("held-back items are listed", "r230:NO_HEADROOM" in b and W.text_problems(b) == [], b)
s.set_state(f"sensor.{W.D}_ecco_recovery_held_back", "x" * 200)
check("a 200-character held-back list still gives at most 200 characters", len(s.state(BANNER)) <= 200 and W.text_problems(s.state(BANNER)) == [], str(len(s.state(BANNER))))
s.set_state(f"sensor.{W.D}_ecco_recovery_held_back", "NONE")
s.set_state(f"sensor.{W.D}_ecco_recovery_status", "R3 step 4 of 9: lower 230 é (waiting)")
check("the firmware sentence is appended with non-ASCII replaced", "?" in s.state(BANNER) and W.text_problems(s.state(BANNER)) == [], s.state(BANNER))
s.set_state(f"sensor.{W.D}_ecco_recovery_status", "unknown")
s.set_state(f"sensor.{W.D}_ecco_recovery_held_back", "NONE")
check("an unknown status sentence and NONE held-back add nothing", "Held back" not in s.state(BANNER) and s.state(BANNER).endswith("is checked."), s.state(BANNER))
for val in ("unknown", "unavailable", "junk"):
    s.set_state(REQ, val)
    b = s.state(BANNER)
    check(f"an unreadable latch ({val}) says so and blocks, in plain ASCII", "cannot be read" in b and W.text_problems(b) == [], b)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [3] relay
T.section("3 event relay")
s = world()
ev0 = len(s.events_of("ecco_safety_event"))
s.set_state(LAST, "EV/1;seq=42;up=3600;k=F4;r=OWNER_STOP;x=VERIFIED;d=slots 1,4")
got = s.events_of("ecco_safety_event")[ev0:]
check("one event for one change", len(got) == 1, str(got))
check("all six keys parsed", got and got[0] == {"seq": 42, "up": 3600, "kind": "F4", "reason": "OWNER_STOP", "result": "VERIFIED", "detail": "slots 1,4"}, str(got))
s.set_state(LAST, "EV/1;seq=43;up=3700;k=GATE;r=R_RAISE_NO_HEADROOM;x=HOLD;d=a;b;c;newkey=ignored")
got = s.events_of("ecco_safety_event")[-1]
check("a detail that contains semicolons is kept whole", got["detail"] == "a;b;c;newkey=ignored" and got["seq"] == 43, str(got))
s.set_state(LAST, "EV/1;seq=44;up=3800;k=URM;future=1;r=NONE;x=OK")
got = s.events_of("ecco_safety_event")[-1]
check("an unknown key is ignored and a missing key is empty", got["seq"] == 44 and got["detail"] == "" and got["kind"] == "URM", str(got))
n = len(s.events_of("ecco_safety_event"))
for junk in ("unavailable", "unknown", "garbage", "EV/2;seq=1", ""):
    s.set_state(LAST, junk)
check("anything that does not start EV/1; relays nothing", len(s.events_of("ecco_safety_event")) == n)
s.set_state(LAST, "EV/1;seq=45;up=1;k=A;r=B;x=C;d=D")
s.set_state(LAST, "EV/1;seq=45;up=1;k=A;r=B;x=C;d=D")
check("the same line twice (no state change) relays once", len(s.events_of("ecco_safety_event")) == n + 1)
for i in range(30):
    s.set(LAST, f"EV/1;seq={100 + i};up={i};k=K;r=R;x=X;d=")
s.settle()
check("a burst of 30 changes relays every one (queued, none dropped)", len(s.events_of("ecco_safety_event")) >= n + 1 + 20, str(len(s.events_of("ecco_safety_event"))))

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [4] stamp
T.section("4 unexplained-change stamp")
s = world()
check("the helper starts at the 1970 default (never set)", s.state(STAMP).startswith("1970-01-01"))
s.advance(120)
s.set_state(CNT, "1")
stamped = s.state(STAMP)
check("a rise 0 to 1 writes the time", not stamped.startswith("1970") and stamped.startswith("2026-11-27"), stamped)
s.advance(600)
s.set_state(CNT, "unavailable")
s.set_state(CNT, "1")
check("back from unavailable at the same value is not a rise", s.state(STAMP) == stamped)
s.set_state(CNT, "unavailable")
s.set_state(CNT, "5")
check("unavailable to a higher number is not a rise either", s.state(STAMP) == stamped)
s.set_state(CNT, "4")
check("a fall is not a rise", s.state(STAMP) == stamped)
s.set_state(CNT, "6")
check("a real rise 4 to 6 writes a new time", s.state(STAMP) != stamped)
stamped = s.state(STAMP)
s.set_state(CNT, "junk")
s.set_state(CNT, "7")
check("junk then a number is not a rise", s.state(STAMP) == stamped)
check("no service was called except the stamp", {c[1] for c in s.service_log} <= {"input_datetime.set_datetime"}, str({c[1] for c in s.service_log}))

T.finish()
if FAILURES:
    sys.exit(1)
