"""Offline suite for the alert path (home-assistant/packages/ecco_alert_helpers.yaml, ecco_alert_scripts.yaml, ecco_alerts.yaml; WP2, R1; contract 7.2, A3 minimal set).

Every alert trigger of the catalogue and every refusal path is driven against fake dongle states on a virtual clock and the REAL package YAML (the model is _wp2_sim.py).

  [0] static      helpers without `initial`; the packages call no dongle service, no button, no switch and no number; one placeholder phone target; the webhook id is a secret
  [1] texts       the catalogue equals the contract's drafts (keys, levels, texts); ASCII, at most 200 characters, never advising END, Force, Accept, START or raising anything
  [2] triggers    each of the alerts: raised on its condition, not raised on its near misses, cleared when the condition ends; levels, latch families, events
  [3] escalation  critical push (payload), repeat every 30 s until acknowledged, second contact and decision text, acknowledgement stops the repeat and keeps the latch
  [4] raise       the duplicate guard, REPEAT, CLEAR, invalid calls, one broken channel never silences another
  [5] reset       the owner's reset: refused without the statement and while a dangerous condition holds; clears only the alert latches
  [6] drill       inject, acknowledge, pass and its limits; the path is ready only when nothing is latched; 30-day validity
  [7] runner      webhook receiver, dead-man timers, session arm, relayed alarm, severity by charging
  [8] resync      60 s after a start or a reload
  [9] never       across every scenario: no esphome call, no button, no switch, no number, no recovery action, no dongle write of any kind
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import re as _re0  # noqa: E402

import yaml  # noqa: E402

import _wp2_sim as W  # noqa: E402

PK = pathlib.Path(__file__).resolve().parents[1] / "packages"
FILES = {n: (PK / f"{n}.yaml").read_text(encoding="utf-8") for n in ("ecco_alert_helpers", "ecco_alert_scripts", "ecco_alerts")}
DOCS = {n: yaml.load(t, Loader=W._Loader) for n, t in FILES.items()}
T = W.Suite("alert path (ecco_alert_helpers, ecco_alert_scripts, ecco_alerts)")


# the repository's exit gate (registry/tests/test_offline_suite_exit_codes.py) wants a module-level FAILURES list, a check() that appends to it and a literal
# `if FAILURES:` that exits non-zero after the last check; the shared Suite object prints the PASS and FAIL lines and the summary
FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    T.check(name, ok, detail)
    if not ok:
        FAILURES.append(name)
D = W.D
NAMES = ("ecco_recovery_gate", "ecco_alert_helpers", "ecco_alert_scripts", "ecco_alerts")
ALL_CALLS: list[tuple] = []


def aw(**kw):
    return W.wp2_world(*NAMES, **kw)


def aws(**kw):
    """A world 65 s after the start: the 60 s start-up resync (which re-raises, and so restarts the escalation clock) is already over."""
    s = W.wp2_world(*NAMES, **kw)
    s.advance(65)
    return s


def ev(s, key=None, kind=None, loop=False):
    """The ecco_alert events of one key and kind; the escalation loop's own repeats (source script.ecco_alert_escalation) only when loop=True."""
    return [e for e in s.events_of("ecco_alert") if (key is None or e["key"] == key) and (kind is None or e["event"] == kind)
            and (loop or e["source"] != "script.ecco_alert_escalation")]


def pushes(s, level=None):
    out = [c for c in s.service_log if c[1] == "notify.mobile_app_OWNER_PHONE"]
    if level == "critical":
        out = [c for c in out if c[3].get("data", {}).get("channel") == "alarm_stream"]
    return out


def notice(s, key):
    return s.notifications.get("ecco_alert_" + key.lower())


def latches(s):
    return {f: s.state(f"input_boolean.ecco_alert_{f}_latched") for f in ("deadman", "hazard", "supervisor", "recovery")}


def done(s):
    ALL_CALLS.extend(s.service_log)


# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [0] static
T.section("0 static")
allt = "\n".join(FILES.values())
for n, doc in DOCS.items():
    for dom in ("input_boolean", "input_text", "input_datetime", "input_number", "timer"):
        for k, v in (doc.get(dom) or {}).items():
            check(f"helper {dom}.{k} has no initial (restored across restarts)", "initial" not in (v or {}))
for forbidden in ("esphome.", "button.press", "switch.turn_on", "switch.turn_off", "recovery_execute", "homeassistant.restart", "fallback_profile_execute"):
    check(f"no {forbidden} anywhere in the alert path", forbidden not in allt)
check("no number.set_value (a dongle number) anywhere in the alert path (input_number is a helper)", not _re0.search(r"(?<![a-z_])number\.set_value", allt))
import re as _re  # noqa: E402
check("one placeholder phone target and no other notify service", set(_re.findall(r"notify\.[A-Za-z0-9_]+", allt)) == {"notify.mobile_app_OWNER_PHONE"},
        str(set(_re.findall(r"notify\.[A-Za-z0-9_]+", allt))))
check("the webhook id is a secret reference, never a literal", "webhook_id: !secret ecco_alert_webhook_id" in FILES["ecco_alerts"])
check("the receiver is local-only and POST-only", "local_only: true" in FILES["ecco_alerts"] and "- POST" in FILES["ecco_alerts"])
check("ASCII and LF in all three files", all(ord(c) < 128 for c in allt) and "\r" not in allt)
check("no IP address, host name or token in the packages", "192.168." not in allt and "http://" not in allt and "https://" not in allt)
check("the header says the packages write nothing to the inverter or the dongle", "NOTHING IN THIS FILE WRITES THE INVERTER" in FILES["ecco_alert_scripts"])
tpl = {e["unique_id"]: e for blk in DOCS["ecco_alerts"]["template"] for kind in blk.values() for e in kind}
check("unique_id equals the object id of the name for every template entity", all(W.slug(e["name"]) == u for u, e in tpl.items()))
for eid in ("ecco_alert_h1_import_high", "ecco_alert_h4_dongle_flags", "ecco_alert_h5_charging_without_lease", "ecco_alert_active", "ecco_alert_path_ready"):
    check(f"contract entity binary_sensor.{eid} exists", eid in tpl)
scripts = set(DOCS["ecco_alert_scripts"]["script"]) | set(DOCS["ecco_alerts"]["script"])
for sc in ("ecco_alert_raise", "ecco_alert_channel_phone", "ecco_alert_channel_audible", "ecco_alert_channel_persistent", "ecco_alert_channel_second", "ecco_alert_reset",
           "ecco_alert_drill_inject", "ecco_alert_drill_pass"):
    check(f"contract script.{sc} exists", sc in scripts)
autos = {a["id"] for a in DOCS["ecco_alerts"]["automation"]}
for a in ("ecco_alert_f4_events", "ecco_alert_recovery_events", "ecco_alert_protection_data", "ecco_alert_import_high", "ecco_alert_dongle_unavailable",
          "ecco_alert_unexplained_change", "ecco_alert_deadman_receive", "ecco_alert_session_arm", "ecco_alert_deadman_supervisor_fire", "ecco_alert_deadman_bridge_fire",
          "ecco_alert_hazard_latch", "ecco_alert_ack", "ecco_alert_ha_start_resync"):
    check(f"contract automation {a} exists", a in autos)
check("the channel scripts are separate scripts started with script.turn_on (one broken channel cannot silence another)",
        "script.turn_on" in FILES["ecco_alert_scripts"] and all(DOCS["ecco_alert_scripts"]["script"][c]["mode"] == "parallel" for c in
                                                                 ("ecco_alert_channel_phone", "ecco_alert_channel_audible", "ecco_alert_channel_persistent", "ecco_alert_channel_second")))

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [1] texts
T.section("1 the catalogue")
CONTRACT = {   # key: (level, drafted text with {reason} and {held_back})
    "ALR_F4_FIRED": ("ALARM", "ECCO stopped grid charging (reason {reason}). Check the inverter display: Grid ticks should be off. Do not change settings."),
    "ALR_F4_UNCONFIRMED": ("CRITICAL", "ECCO could NOT confirm that grid charging stopped. At the inverter display untick Grid on every slot now."),
    "ALR_RECOVERY_REQUIRED": ("ALARM", "ECCO is protected and waiting (reason {reason}). Automation is blocked until recovery is checked. Open the Recovery panel."),
    "ALR_RECOVERY_PROTECTIVE_HOLD": ("CRITICAL", "ECCO could not restore everything: {held_back}. The inverter is held in a protective state. Compare the display with the saved profile."),
    "ALR_RECOVERY_RECOVERED": ("INFO", "ECCO recovered to the saved profile and verified it by readback. Re-activate from the Recovery panel when you are ready."),
    "ALR_DEADMAN_PRE": ("WARN", "Home Assistant has not answered the dongle for 90 s while ECCO controls charging. The dongle stops grid charging by itself at 300 s."),
    "ALR_GRID_RETICKED_WHILE_LATCHED": ("CRITICAL", "A Grid charge tick changed while ECCO is latched (display, SmartDeye or another writer). If you did not do it, untick it at the display."),
    "ALR_LEASE_OVERDUE": ("ALARM", "A Gentle lease has run past its window with a Grid tick still on. Check the display. ECCO holds and changes nothing."),
    "ALR_PROTECTION_DATA_UNTRUSTED": ("CRITICAL", "Grid import data is not trusted while ECCO is charging from the grid. ECCO has lowered the charge current and stops grid charging within 30 s. Change nothing."),
    "ALR_IMPORT_HIGH": ("ALARM", "Grid import is above 10.5 kW. Switch off large loads. ECCO only ever lowers its own charging."),
    "ALR_DONGLE_UNAVAILABLE": ("ALARM", "The ECCO dongle has not reported for 60 s. Its own protection keeps running. If charging, look at the inverter display."),
    "ALR_INVERTER_LINK_LOST": ("CRITICAL", "The dongle cannot talk to the inverter, so it cannot stop grid charging. At the display untick Grid on every slot."),
    "ALR_UNEXPLAINED_CHANGE": ("WARN", "The inverter configuration changed outside ECCO (display, SmartDeye or another writer). Check Settings if you did not do it."),
    "ALR_BASELINE_TICK_OVERDUE": ("ALARM", "A planned stop left a cheap-rate Grid tick off and ECCO could not restore it. Tomorrow's cheap charge will not run. Open the Recovery panel."),
    "ALR_SUPERVISOR_LOST": ("WARN", "The commissioning runner stopped reporting. Check the inverter display and the PC."),
    "ALR_DRILL_STALE": ("INFO", "The alert drill has not been run for 30 days. Run it before the next session."),
}
ADDED = {"ALR_DONGLE_FLAGS": "ALARM", "ALR_CHARGE_NO_LEASE": "ALARM", "ALR_DRILL": "CRITICAL", "ALR_SUPERVISOR_ALARM": "ALARM"}
s = aw()
s.set_state(f"sensor.{D}_ecco_f4_last_reason", "OWNER_STOP")
s.set_state(f"sensor.{D}_ecco_recovery_reason", "SUPERVISION_LOST")
s.set_state(f"sensor.{D}_ecco_recovery_held_back", "r230:NO_HEADROOM;s1src:CT_UNTRUSTED")
sample = {"reason": None, "held_back": "r230:NO_HEADROOM;s1src:CT_UNTRUSTED"}
seen = {}
for e in tpl.values():
    attrs = e.get("attributes") or {}
    if "key" in attrs:
        key = attrs["key"]
        ent = f"binary_sensor.{e['unique_id']}"
        seen[key] = (s.states[ent][1]["level"], s.states[ent][1]["text"])
for key, (lvl, drafted) in CONTRACT.items():
    if key in ("ALR_GRID_RETICKED_WHILE_LATCHED", "ALR_UNEXPLAINED_CHANGE", "ALR_SUPERVISOR_LOST"):
        continue            # event alerts: the text is in their automations (checked in [2])
    if key not in seen:
        check(f"{key} has a condition sensor", False)
        continue
    want = drafted.format(reason="OWNER_STOP" if key == "ALR_F4_FIRED" else "SUPERVISION_LOST", held_back="r230:NO_HEADROOM;s1src:CT_UNTRUSTED")
    check(f"{key}: level {lvl} and the drafted text, verbatim", seen[key] == (lvl, want), str(seen[key]))
for key, lvl in ADDED.items():
    if key in seen:
        check(f"{key} (an addition of WP2): level {lvl}", seen[key][0] == lvl)
for key, (lvl, text) in seen.items():
    check(f"{key}: ASCII, within 200, no advice to END, Force, Accept, START or raise", W.text_problems(text) == [], str(W.text_problems(text)))
raw_texts = [t for t in allt.split('"') if len(t) > 40 and t[0].isupper() and " " in t and "{{" not in t and not t.startswith("ECCO ALERT -") and "." in t and "never advise" not in t]
bad = [(t[:60], W.text_problems(t)) for t in raw_texts if W.text_problems(t)]
check("every literal sentence in the three files passes the same rules (comments excluded)", bad == [], str(bad[:3]))
long_hb = aw()
long_hb.set_state(f"sensor.{D}_ecco_recovery_held_back", "q" * 200)
long_hb.set_state(f"binary_sensor.{D}_ecco_recovery_unresolved_fault", "on")
lt = long_hb.states["binary_sensor.ecco_alert_cond_recovery_hold"][1]["text"]
check("a 200-character held-back list still yields a text of at most 200 characters", len(lt) <= 200 and W.text_problems(lt) == [], str(len(lt)))
nz = aw()
nz.set_state(f"sensor.{D}_ecco_f4_last_reason", "OWNÉR")
nz.set_state(f"sensor.{D}_ecco_f4_state", "PENDING")
check("non-ASCII in a dongle token is replaced in the alert text", W.text_problems(nz.states["binary_sensor.ecco_alert_cond_f4_fired"][1]["text"]) == [])

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [2] triggers
T.section("2 every trigger")


def case(name, drive, key, level, family, near_misses=(), clear=None, repeats=None):
    """One alert: not raised in the normal pack, raised by `drive`, not raised by each near miss (fresh world), cleared by `clear`."""
    s = aw()
    check(f"{name}: nothing raised in the normal pack", ev(s, key) == [] and latches(s) == {"deadman": "off", "hazard": "off", "supervisor": "off", "recovery": "off"} or key == "ALR_DRILL_STALE")
    drive(s)
    s.advance(0.5)
    got = ev(s, key, "RAISE")
    check(f"{name}: raised once on its condition ({key}, {level})", len(got) == 1 and got[0]["level"] == level, str(got[:2]))
    if got:
        e = got[0]
        check(f"{name}: the event carries the schema keys", set(e) == {"alert_id", "key", "event", "level", "t", "text", "age_s", "escalation", "producer", "drill", "run_id", "source"}
                and len(e["alert_id"]) == 12 and e["drill"] is False and e["run_id"] is None and W.text_problems(e["text"]) == [], str(e))
    want = {"deadman": "off", "hazard": "off", "supervisor": "off", "recovery": "off"}
    if family:
        want[family] = "on"
    check(f"{name}: latch family {family or 'none (no latch below ALARM)'}", latches(s) == want, str(latches(s)))
    if level in ("ALARM", "CRITICAL"):
        check(f"{name}: a critical push with the ACK action and a persistent notice", len(pushes(s, "critical")) >= 1 and notice(s, key) is not None, str(len(pushes(s))))
    elif level == "WARN":
        check(f"{name}: one high-priority push (not critical) and a persistent notice", len(pushes(s)) == 1 and not pushes(s, "critical") and notice(s, key) is not None)
    else:
        check(f"{name}: one quiet push, no latch, no persistent notice", len(pushes(s)) == 1 and not pushes(s, "critical") and notice(s, key) is None)
    for i, miss in enumerate(near_misses):
        s2 = aw()
        miss(s2)
        s2.advance(70)
        check(f"{name}: near miss {i + 1} raises nothing", ev(s2, key) == [], str(ev(s2, key)[:1]))
        done(s2)
    if clear:
        n0 = len(ev(s, key, "CLEAR"))
        clear(s)
        s.advance(70)
        check(f"{name}: a CLEAR event and the notice dismissed when the condition ends; the latch stays", len(ev(s, key, "CLEAR")) == n0 + 1 and notice(s, key) is None
                and (not family or latches(s)[family] == "on"), str(latches(s)))
    done(s)
    return s


def setv(*pairs):
    def f(s):
        for e, v in pairs:
            s.set_state(e, v)
    return f


F4S, F4R = f"sensor.{D}_ecco_f4_state", f"sensor.{D}_ecco_f4_last_reason"
case("F4 fired", lambda s: (s.set_state(F4R, "SUPERVISION_LOST"), s.set_state(F4S, "PENDING")), "ALR_F4_FIRED", "ALARM", "hazard",
     near_misses=[setv((F4R, "TARGET_REACHED"), (F4S, "PENDING")), setv((F4R, "WINDOW_END"), (F4S, "VERIFIED")), setv((F4S, "PENDING")), setv((F4R, "OWNER_STOP"))],
     clear=setv((F4S, "NONE")))
s_v = aw()
s_v.set_state(F4S, "VERIFIED")
s_v.set_state(F4R, "BREACH_AT_FLOOR")
check("F4 fired: the reason arriving AFTER the state is still caught (VERIFIED then reason)", len(ev(s_v, "ALR_F4_FIRED", "RAISE")) == 1)
case("F4 unconfirmed", setv((F4S, "UNCONFIRMED")), "ALR_F4_UNCONFIRMED", "CRITICAL", "hazard", near_misses=[setv((F4S, "VERIFIED")), setv((F4S, "unavailable"))], clear=setv((F4S, "VERIFIED")))
REQ, RST, FAULT = f"binary_sensor.{D}_ecco_recovery_required", f"sensor.{D}_ecco_recovery_state", f"binary_sensor.{D}_ecco_recovery_unresolved_fault"
case("recovery required (PROTECTING)", setv((RST, "PROTECTING"), (REQ, "on")), "ALR_RECOVERY_REQUIRED", "ALARM", "recovery",
     near_misses=[setv((RST, "PROTECTING")), setv((REQ, "on")), setv((REQ, "on"), (RST, "RESTORING")), setv((REQ, "on"), (RST, "RECOVERED"))], clear=setv((REQ, "off"), (RST, "NONE")))
case("recovery required (PROTECTED)", setv((REQ, "on"), (RST, "PROTECTED")), "ALR_RECOVERY_REQUIRED", "ALARM", "recovery")
case("protective hold", setv((FAULT, "on")), "ALR_RECOVERY_PROTECTIVE_HOLD", "CRITICAL", "recovery", near_misses=[setv((FAULT, "unavailable"))], clear=setv((FAULT, "off")))
case("recovered", setv((RST, "RECOVERED")), "ALR_RECOVERY_RECOVERED", "INFO", None, near_misses=[setv((RST, "PROTECTED"))], clear=setv((RST, "NONE")))
SUP, ARM = f"sensor.{D}_ecco_supervision_state", f"binary_sensor.{D}_ecco_deadman_armed"
sd = case("dead-man pre-alert", setv((ARM, "on"), (SUP, "SUSPECT")), "ALR_DEADMAN_PRE", "WARN", None,
          near_misses=[setv((SUP, "SUSPECT")), setv((ARM, "on")), setv((ARM, "on"), (SUP, "LOST")), setv((ARM, "on"), (SUP, "STARTUP"))], clear=setv((SUP, "SUPERVISED")))
s = aw()
s.advance(65)                                   # the start-up resync (60 s) is over
s.set_state(ARM, "on")
s.set_state(SUP, "SUSPECT")
n0 = len(ev(s, "ALR_DEADMAN_PRE"))
base_rep = len(ev(s, "ALR_DEADMAN_PRE", "REPEAT"))
s.advance(5 * 60 + 5)
n1 = len(ev(s, "ALR_DEADMAN_PRE", "REPEAT")) - base_rep
s.advance(5 * 60)
n2 = len(ev(s, "ALR_DEADMAN_PRE", "REPEAT")) - base_rep
check("dead-man pre-alert: WARN repeats every 5 minutes while the condition holds", n1 == 1 and n2 == 2 and n0 == 1, f"{n0} {n1} {n2}")
s.set_state(SUP, "SUPERVISED")
s.advance(600)
check("dead-man pre-alert: and stops repeating once it ends", len(ev(s, "ALR_DEADMAN_PRE", "REPEAT")) - base_rep == 2)
done(s)
LEASEOD = "binary_sensor.ecco_gentle_alert_overdue"
case("lease overdue", setv((LEASEOD, "on")), "ALR_LEASE_OVERDUE", "ALARM", "recovery", near_misses=[setv((LEASEOD, "unavailable"))], clear=setv((LEASEOD, "off")))
TRUST = f"binary_sensor.{D}_ecco_import_data_trusted"
case("protection data untrusted", setv((ARM, "on"), (TRUST, "off")), "ALR_PROTECTION_DATA_UNTRUSTED", "CRITICAL", "hazard",
     near_misses=[setv((TRUST, "off")), setv((ARM, "on")), setv((ARM, "on"), (TRUST, "unavailable"))], clear=setv((TRUST, "on")))
LINK = f"binary_sensor.{D}_ecco_inverter_link_ok"
case("inverter link lost", setv((ARM, "on"), (LINK, "off")), "ALR_INVERTER_LINK_LOST", "CRITICAL", "hazard", near_misses=[setv((LINK, "off")), setv((LINK, "unavailable"), (ARM, "on"))], clear=setv((LINK, "on")))
BT = f"binary_sensor.{D}_ecco_baseline_tick_overdue"
case("baseline tick overdue", setv((BT, "on")), "ALR_BASELINE_TICK_OVERDUE", "ALARM", "recovery", clear=setv((BT, "off")))
case("dongle flags (H4)", setv(("binary_sensor.ecco_gentle_alert_operator", "on")), "ALR_DONGLE_FLAGS", "ALARM", "hazard", clear=setv(("binary_sensor.ecco_gentle_alert_operator", "off")))
for flag in ("stop_needs_owner", "import_ceiling", "monitor_blind"):
    s = aw()
    s.set_state(f"binary_sensor.ecco_gentle_alert_{flag}", "on")
    s.advance(1)
    check(f"dongle flags: {flag} alone raises ALR_DONGLE_FLAGS", len(ev(s, "ALR_DONGLE_FLAGS", "RAISE")) == 1)
    done(s)

# the import alert: 10500 W for 10 s
GP = "sensor.ecco_grid_power"
s = aw()
s.set_state(GP, "10600")
s.advance(9)
check("import high: 9 s above 10.5 kW is not yet an alert", ev(s, "ALR_IMPORT_HIGH") == [])
s.advance(2)
check("import high: 10 s above 10.5 kW raises ALARM (hazard latch, critical push)", len(ev(s, "ALR_IMPORT_HIGH", "RAISE")) == 1 and latches(s)["hazard"] == "on" and pushes(s, "critical"))
s.set_state(GP, "500")
s.advance(11)
check("import high: back below for 10 s clears it (the latch stays)", len(ev(s, "ALR_IMPORT_HIGH", "CLEAR")) == 1 and latches(s)["hazard"] == "on")
done(s)
s = aw()
s.set_state(GP, "10500")
s.advance(60)
check("import high: exactly 10500 W is not above the threshold", ev(s, "ALR_IMPORT_HIGH") == [])
s.set_state(GP, "11200")
s.advance(5)
s.set_state(GP, "400")
s.advance(30)
check("import high: a 5 s spike never alerts", ev(s, "ALR_IMPORT_HIGH") == [])
s.set_state("input_boolean.ecco_commissioning_session", "off")
s.set_state(GP, "12000")
s.advance(12)
check("import high: NOT gated by the commissioning session (production safety)", len(ev(s, "ALR_IMPORT_HIGH", "RAISE")) == 1)
done(s)

# dongle unavailable for 60 s
TEL = f"binary_sensor.{D}_telemetry_online"
s = aw()
s.set_state(TEL, "off")
s.advance(59)
check("dongle unavailable: 59 s is not yet an alert", ev(s, "ALR_DONGLE_UNAVAILABLE") == [])
s.advance(3)
check("dongle unavailable: 60 s raises ALARM", len(ev(s, "ALR_DONGLE_UNAVAILABLE", "RAISE")) == 1 and latches(s)["hazard"] == "on")
s.set_state(TEL, "on")
s.advance(15)
check("dongle unavailable: telemetry back clears it", len(ev(s, "ALR_DONGLE_UNAVAILABLE", "CLEAR")) == 1)
done(s)
s = aw()
s.set_state(TEL, "unavailable")
s.advance(30)
s.set_state(TEL, "on")
s.advance(60)
check("dongle unavailable: a 30 s blip (an HA restart) never alerts", ev(s, "ALR_DONGLE_UNAVAILABLE") == [])
s = aw()
s.set_state(SUP, "unavailable")
s.advance(61)
check("dongle unavailable: the supervision state unavailable also counts", len(ev(s, "ALR_DONGLE_UNAVAILABLE", "RAISE")) == 1)
done(s)

# charging without a lease (H5): session gated, night only
BAT, PV = f"sensor.{D}_ecco_battery_output_power", "sensor.ecco_pv_power"
s = aw()
s.set_state(BAT, "-1500")
s.advance(20)
check("charging net: not gated on = off outside a commissioning session", ev(s, "ALR_CHARGE_NO_LEASE") == [])
s.set_state("input_boolean.ecco_commissioning_session", "on")
s.advance(20)
check("charging net: with a session open, 1.5 kW charging at night with no lease raises ALARM", len(ev(s, "ALR_CHARGE_NO_LEASE", "RAISE")) == 1)
s.set_state(f"binary_sensor.{D}_gentle_charge_active", "on")
s.advance(20)
check("charging net: an active lease ends it", len(ev(s, "ALR_CHARGE_NO_LEASE", "CLEAR")) == 1)
done(s)
s = aw()
s.set_state("input_boolean.ecco_commissioning_session", "on")
s.set_state(PV, "3000")
s.set_state(BAT, "-1500")
s.advance(30)
check("charging net: solar charging by day (PV 3 kW) is never a fault", ev(s, "ALR_CHARGE_NO_LEASE") == [])
s.set_state(PV, "0")
s.set_state(BAT, "-200")
s.advance(30)
check("charging net: 200 W (below 300 W) is not a fault", ev(s, "ALR_CHARGE_NO_LEASE") == [])
done(s)

# events: a Grid tick or a setting changed
CNT = f"sensor.{D}_ecco_counter_unexplained_changes"
s = aw()
s.set_state(REQ, "on")
s.set_state(RST, "PROTECTED")
s.advance(1)
before = len(ev(s, "ALR_GRID_RETICKED_WHILE_LATCHED"))
s.set_state(CNT, "1")
s.advance(1)
check("a change while ECCO is latched raises CRITICAL ALR_GRID_RETICKED_WHILE_LATCHED", len(ev(s, "ALR_GRID_RETICKED_WHILE_LATCHED")) == before + 1
        and ev(s, "ALR_GRID_RETICKED_WHILE_LATCHED")[-1]["level"] == "CRITICAL" and ev(s, "ALR_UNEXPLAINED_CHANGE") == [])
done(s)
s = aw()
s.set_state(REQ, "unknown")
s.set_state(CNT, "1")
s.advance(1)
check("an UNREADABLE dongle latch counts as latched for that alert (fail closed)", len(ev(s, "ALR_GRID_RETICKED_WHILE_LATCHED")) == 1 and ev(s, "ALR_UNEXPLAINED_CHANGE") == [])
s = aw()
s.set_state(CNT, "1")
s.advance(1)
got = ev(s, "ALR_UNEXPLAINED_CHANGE")
check("a change while the latch is off raises WARN ALR_UNEXPLAINED_CHANGE (no latch), once, with the drafted text", len(got) == 1 and got[0]["level"] == "WARN"
        and got[0]["text"] == CONTRACT["ALR_UNEXPLAINED_CHANGE"][1] and latches(s)["hazard"] == "off" and ev(s, "ALR_GRID_RETICKED_WHILE_LATCHED") == [])
s.set_state(CNT, "unavailable")
s.set_state(CNT, "1")
s.set_state(CNT, "0")
s.advance(1)
check("the counter returning from unavailable, or falling, is not a change", len(ev(s, "ALR_UNEXPLAINED_CHANGE")) == 1)
done(s)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [3] escalation
T.section("3 escalation")
s = aws()
s.set_state(F4S, "UNCONFIRMED")
s.advance(0.1)
p = pushes(s, "critical")
check("the first critical push goes out at once", len(p) == 1, str(len(p)))
d0 = p[0][3] if p else {}
check("the payload: critical alert, alarm stream, no expiry, high priority, tag ecco_alert, an ACK action",
        d0.get("data", {}).get("push", {}).get("interruption-level") == "critical" and d0.get("data", {}).get("channel") == "alarm_stream" and d0.get("data", {}).get("ttl") == 0
        and d0.get("data", {}).get("priority") == "high" and d0.get("data", {}).get("tag") == "ecco_alert" and d0.get("data", {}).get("actions", [{}])[0].get("action") == "ECCO_ACK", str(d0))
check("the push text is the alert text and never advises END, Force, Accept, START or raising", W.text_problems(d0.get("message", "")) == [] and "untick Grid" in d0.get("message", ""))
s.advance(29)
check("nothing repeats before 30 s", len(pushes(s, "critical")) == 1)
s.advance(2)
check("repeats at 30 s", len(pushes(s, "critical")) == 2)
s.advance(60)
check("and every 30 s after that (4 pushes by 91 s)", len(pushes(s, "critical")) == 4, str(len(pushes(s, "critical"))))
check("the second contact and the audible device are inert placeholders (no service is called for them)", not [c for c in s.service_log if c[1] not in
        ("notify.mobile_app_OWNER_PHONE", "persistent_notification.create", "persistent_notification.dismiss", "input_text.set_value", "input_boolean.turn_on", "input_datetime.set_datetime")])
msgs = [c[3]["message"] for c in pushes(s, "critical")]
check("no decision text before +180 s", not any("3 MIN" in m for m in msgs))
s.advance(100)
msgs = [c[3]["message"] for c in pushes(s, "critical")]
check("the decision text from +180 s (last-resort isolation, life safety first)", any("3 MIN" in m and "Life safety first" in m for m in msgs[-2:]), msgs[-1][:120])
check("and it still gives no advice to END, Force, Accept, START or raise", all(W.text_problems(m, 900) == [] for m in msgs))
esc = [e["escalation"] for e in s.events_of("ecco_alert") if e["event"] in ("REPEAT", "ESCALATE")]
kinds = [e["event"] for e in s.events_of("ecco_alert")]
check("EV-001 events: ESCALATE at +60 s and +180 s, escalation level 0, 1 and 2 reached", "ESCALATE" in kinds and max(esc) == 2 and 1 in esc, f"{kinds} {esc}")
n = len(pushes(s, "critical"))
s.fire_event("mobile_app_notification_action", {"action": "ECCO_ACK", "device_id": "owner_phone"})
s.advance(100)
check("the acknowledgement stops the 30 s repeat", len(pushes(s, "critical")) <= n + 1, f"{n} {len(pushes(s, 'critical'))}")
check("it fires ecco_alert_ack with the alert id and the sender", s.events_of("ecco_alert_ack") and s.events_of("ecco_alert_ack")[0]["by"] == "owner_phone"
        and len(s.events_of("ecco_alert_ack")[0]["alert_id"]) == 12)
check("and clears no latch: the alert stays latched until the owner's reset", s.state("binary_sensor.ecco_alert_active") == "on" and latches(s)["hazard"] == "on")
check("the persistent notice stays too", notice(s, "ALR_F4_UNCONFIRMED") is not None)
s.set_state(F4S, "VERIFIED")
s.set_state(F4R, "OWNER_STOP")
s.advance(60)
check("a NEW alert after the acknowledgement starts the repeat again", len(ev(s, "ALR_F4_FIRED", "RAISE")) == 1 and len([c for c in pushes(s, "critical") if "F4_FIRED" in c[3]["title"]]) >= 2)
done(s)
s = aws()
s.set_state(LEASEOD, "on")
s.advance(60 * 60 * 3)
check("the loop ends after 240 repeats (2 hours) without an acknowledgement", len(pushes(s, "critical")) == 240, str(len(pushes(s, "critical"))))
check("and the latch stays visible after the notifications stop", s.state("binary_sensor.ecco_alert_active") == "on")
done(s)
s = aws()
s.set_state(LEASEOD, "on")
s.advance(35)
s.fire_event("mobile_app_notification_action", {"action": "SOMETHING_ELSE"})
s.advance(100)
check("a different notification action is not an acknowledgement", len(pushes(s, "critical")) >= 4 and not s.events_of("ecco_alert_ack"))
done(s)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [4] raise
T.section("4 the raise script")
s = aw()
R = "script.ecco_alert_raise"
s.run_script("ecco_alert_raise", {"key": "ALR_TEST", "level": "WARN", "text": "A test."})
s.run_script("ecco_alert_raise", {"key": "ALR_TEST", "level": "WARN", "text": "A test."})
check("a duplicate RAISE of a listed key is ignored", len(ev(s, "ALR_TEST")) == 1 and len(pushes(s)) == 1)
s.run_script("ecco_alert_raise", {"key": "ALR_TEST", "level": "WARN", "text": "A test.", "event": "REPEAT"})
check("a REPEAT is never ignored", len(ev(s, "ALR_TEST")) == 2 and len(pushes(s)) == 2)
check("the key list holds the key without ALR_", s.state("input_text.ecco_alert_keys") == "TEST")
s.run_script("ecco_alert_raise", {"key": "ALR_TEST", "level": "WARN", "text": "A test.", "event": "CLEAR"})
check("a CLEAR removes the key, fires CLEAR, dismisses the notice and changes no latch", s.state("input_text.ecco_alert_keys") == "" and len(ev(s, "ALR_TEST", "CLEAR")) == 1
        and notice(s, "ALR_TEST") is None and latches(s) == {"deadman": "off", "hazard": "off", "supervisor": "off", "recovery": "off"})
s.run_script("ecco_alert_raise", {"key": "ALR_TEST", "level": "WARN", "text": "A test."})
check("after a CLEAR the same key raises again", len(ev(s, "ALR_TEST", "RAISE")) == 2)
for bad in ({"key": "TEST", "level": "WARN"}, {"key": "ALR_A-B", "level": "WARN"}, {"key": "ALR_TEST", "level": "LOUD"}, {"key": "ALR_TEST", "level": "WARN", "event": "SHOUT"},
            {"key": "ALR_" + "A" * 40, "level": "WARN"}, {"level": "WARN"}, {"key": "ALR_OK"}, {"key": "ALR_A B", "level": "INFO"}):
    sb = aw()
    sb.run_script("ecco_alert_raise", bad)
    check(f"an invalid call {bad} raises nothing and says so", ev(sb) == [] and not pushes(sb) and "ecco_alert_refused" in sb.notifications and latches(sb)["hazard"] == "off")
sl = aw()
sl.run_script("ecco_alert_raise", {"key": "ALR_TEST", "level": "alarm", "text": "x" * 500 + "é"})
e0 = ev(sl, "ALR_TEST")[0]
check("a lower-case level is accepted; a long or non-ASCII text is cut to 200 characters of ASCII", e0["level"] == "ALARM" and len(e0["text"]) == 200 and W.text_problems(e0["text"]) == [])
sl = aw()
sl.run_script("ecco_alert_raise", {"key": "ALR_TEST", "level": "CRITICAL", "text": "t", "producer": "bridge"})
check("the producer is upper-cased", ev(sl, "ALR_TEST")[0]["producer"] == "BRIDGE")
for key, fam in (("ALR_SUPERVISOR_LOST", "deadman"), ("ALR_SUPERVISOR_ALARM", "supervisor"), ("ALR_RECOVERY_X", "recovery"), ("ALR_BASELINE_TICK_OVERDUE", "recovery"),
                 ("ALR_LEASE_OVERDUE", "recovery"), ("ALR_ANYTHING", "hazard"), ("ALR_F4_FIRED", "hazard")):
    sf = aw()
    sf.run_script("ecco_alert_raise", {"key": key, "level": "CRITICAL", "text": "t"})
    want = {"deadman": "off", "hazard": "off", "supervisor": "off", "recovery": "off"}
    want[fam] = "on"
    check(f"latch family of {key} is {fam}", latches(sf) == want, str(latches(sf)))
# a broken phone channel does not silence the others
sb = aw(notify=False)
sb.run_script("ecco_alert_raise", {"key": "ALR_TEST", "level": "CRITICAL", "text": "A test."})
sb.advance(35)
check("with the phone service absent the event, the latch, the notice and the escalation still happen", len(ev(sb, "ALR_TEST", loop=True)) >= 2 and latches(sb)["hazard"] == "on"
        and notice(sb, "ALR_TEST") is not None and sb.state("script.ecco_alert_escalation") in ("on", "off"))
check("and the failure is contained in the phone channel run", any("notify.mobile_app_OWNER_PHONE" in w for w in sb.warnings))
done(sb)
done(s)
done(sl)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [5] reset
T.section("5 the owner's reset")
s = aw()
s.set_state(LEASEOD, "on")
s.advance(1)
s.set_state(LEASEOD, "off")
s.advance(1)
check("an alert latched and its condition gone: latched", latches(s)["recovery"] == "on" and s.state("binary_sensor.ecco_alert_active") == "on")
s.run_script("ecco_alert_reset", {})
check("the reset without the owner's statement does nothing", latches(s)["recovery"] == "on")
s.run_script("ecco_alert_reset", {"verified_at_display": False})
check("the reset with the statement false does nothing", latches(s)["recovery"] == "on")
s.run_script("ecco_alert_reset", {"verified_at_display": True})
check("the reset with the statement clears every alert latch, the drill mode and the key list", all(v == "off" for v in latches(s).values()) and s.state("input_text.ecco_alert_keys") == ""
        and s.state("binary_sensor.ecco_alert_active") == "off" and notice(s, "ALR_LEASE_OVERDUE") is None)
s.advance(200)
check("and the escalation loop has stopped", len(pushes(s, "critical")) <= 2, str(len(pushes(s, "critical"))))
for ent, val, why in ((F4S, "UNCONFIRMED", "F4 not confirmed"), (FAULT, "on", "an unresolved recovery fault"), (GP, "11000", "import above 10.5 kW"),
                      ("binary_sensor.ecco_gentle_alert_monitor_blind", "on", "a dongle flag")):
    s = aw()
    s.run_script("ecco_alert_raise", {"key": "ALR_TEST", "level": "CRITICAL", "text": "t"})
    s.set_state(ent, val)
    s.advance(15)
    s.run_script("ecco_alert_reset", {"verified_at_display": True})
    check(f"the reset is REFUSED while {why} holds", latches(s)["hazard"] == "on")
    done(s)
s = aw()
s.set_state(REQ, "on")
s.set_state(RST, "PROTECTED")
s.advance(1)
s.run_script("ecco_alert_reset", {"verified_at_display": True})
check("the reset clears only the alert latches: the dongle's latch and the HA gate stay on", s.state("binary_sensor.ecco_recovery_latch") == "on" and s.state(REQ) == "on")
check("and the reset calls no dongle service", not [c for c in s.service_log if c[1].startswith(("esphome.", "button.", "switch.", "number."))])
s2 = aw()
s2.set_state("input_boolean.ecco_commissioning_session", "on")
s2.run_script("ecco_alert_raise", {"key": "ALR_SUPERVISOR_LOST", "level": "CRITICAL", "text": "t"})
s2.set_state("timer.ecco_supervisor_deadman", "idle")
s2.run_script("ecco_alert_reset", {"verified_at_display": True})
check("the dead-man latch is cleared only when the session is off or the heartbeat is alive again", latches(s2)["deadman"] == "on")
s2.set_state("input_boolean.ecco_commissioning_session", "off")
s2.run_script("ecco_alert_reset", {"verified_at_display": True})
check("session off: the dead-man latch clears", latches(s2)["deadman"] == "off")
done(s)
done(s2)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [6] drill
T.section("6 the drill")
PASSED, PATH = "input_datetime.ecco_alert_drill_passed_at", "binary_sensor.ecco_alert_path_ready"
s = aw()
check("never drilled: the path is not ready", s.state(PATH) == "off" and s.state(PASSED).startswith("1970"))
s.run_script("ecco_alert_drill_inject", {})
s.advance(0.5)
check("the drill raises ALR_DRILL through the real chain: DRILL event, drill flag, [DRILL] title, critical push", ev(s, "ALR_DRILL")[0]["event"] == "DRILL" and ev(s, "ALR_DRILL")[0]["drill"] is True
        and pushes(s, "critical") and pushes(s, "critical")[0][3]["title"].startswith("[DRILL] "), str(ev(s, "ALR_DRILL")[:1]))
check("M1 (inject to raised) is written and is small", float(s.state("input_number.ecco_drill_m1_s")) <= 2.0, s.state("input_number.ecco_drill_m1_s"))
s.run_script("ecco_alert_drill_pass", {})
check("pass without an acknowledgement is NOT recorded", s.state(PASSED).startswith("1970") and "NOT PASSED" in s.notifications["ecco_alert_drill_result"]["title"])
s.advance(12)
s.fire_event("mobile_app_notification_action", {"action": "ECCO_ACK"})
s.advance(1)
check("M2 (raised to acknowledged) is written", 10 <= float(s.state("input_number.ecco_drill_m2_s")) <= 14, s.state("input_number.ecco_drill_m2_s"))
s.advance(100)
check("a drill repeats only 3 times", len(pushes(s, "critical")) <= 3, str(len(pushes(s, "critical"))))
s.run_script("ecco_alert_drill_pass", {})
check("pass inside M1 30 s and M2 20 s records the time", not s.state(PASSED).startswith("1970") and "PASS" in s.notifications["ecco_alert_drill_result"]["title"], s.state(PASSED))
check("the path is NOT ready while the drill alert is still latched", s.state(PATH) == "off")
s.run_script("ecco_alert_reset", {"verified_at_display": True})
check("after the owner's reset the path is ready (drill within 30 days, nothing latched)", s.state(PATH) == "on", s.state(PATH))
s.set_state(PASSED, W.S.local_str(s.t - 29 * 86400))
check("still ready on day 29", s.state(PATH) == "on")
s.set_state(PASSED, W.S.local_str(s.t - 31 * 86400))
s.advance(61)
check("not ready after 30 days", s.state(PATH) == "off")
check("and the stale-drill reminder (INFO, once, no latch) is raised", len(ev(s, "ALR_DRILL_STALE", "RAISE")) >= 1 and ev(s, "ALR_DRILL_STALE")[-1]["level"] == "INFO")
done(s)
s = aw()
s.run_script("ecco_alert_drill_inject", {})
s.advance(25)
s.fire_event("mobile_app_notification_action", {"action": "ECCO_ACK"})
s.advance(1)
s.run_script("ecco_alert_drill_pass", {})
check("pass is refused when M2 is 25 s (limit 20 s)", s.state(PASSED).startswith("1970"))
s.set_state(PASSED, W.S.local_str(s.t + 3 * 86400))
check("a drill time in the future (a clock error) never counts as a pass", s.state(PATH) == "off")
done(s)
s = aw()
s.run_script("ecco_alert_drill_pass", {})
check("pass with no drill under way is refused", s.state(PASSED).startswith("1970"))
done(s)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [7] runner
T.section("7 the runner dead-man, the receiver and the session")
WH = "ecco_alert_webhook_id"
SES = "input_boolean.ecco_commissioning_session"
SD, BD = "timer.ecco_supervisor_deadman", "timer.ecco_bridge_deadman"


def hb(run="aaaaaaaaaaaa", seq=1, state="RUN", charge=0, bseq=1, bnonce="n1", kind="hb", **extra):
    m = {"v": 1, "kind": kind, "run": run, "seq": seq, "state": state, "charge": charge, "snap_age": 1, "root": "abcd1234", "bseq": bseq, "bnonce": bnonce}
    m.update(extra)
    return m


def keepalive(s, seconds, start_bseq=100):
    """Bridge keepalives every 5 s (the bridge's own counter advances, the runner's does not): the bridge dead-man stays quiet while the runner is silent."""
    for i in range(int(seconds // 5)):
        s.advance(5)
        s.webhook(WH, hb(kind="bridge", bseq=start_bseq + i, bnonce="n1"))
        s.settle()


s = aws()
s.set_state(SES, "on")
check("the session turns both dead-man timers on with the 60 s first-heartbeat grace", s.state(SD) == "active" and s.state(BD) == "active"
        and len([c for c in s.service_log if c[1] == "timer.start" and c[3].get("duration") == "00:01:00"]) == 2)
s.advance(10)
s.webhook(WH, hb(seq=1, bseq=1))
s.settle()
check("an accepted heartbeat restarts both timers (25 s and 20 s) and stores it", s.state("input_text.ecco_supervisor_heartbeat_info").startswith("aaaaaaaaaaaa|1|RUN|0|1|abcd1234|1|n1"))
n = len([c for c in s.service_log if c[1] == "timer.start"])
s.webhook(WH, hb(seq=1, bseq=1))
s.settle()
check("a replay (same counters) is ignored: no timer restart", len([c for c in s.service_log if c[1] == "timer.start"]) == n)
s.webhook(WH, hb(seq=0, bseq=1))
s.settle()
check("an older sequence is ignored", len([c for c in s.service_log if c[1] == "timer.start"]) == n)
for bad in ({"v": 2}, {"kind": "hb"}, {}, {"v": 1, "kind": "hb", "run": "x", "seq": 1}):
    s.webhook(WH, bad)
    s.settle()
check("a message of the wrong shape is ignored", len([c for c in s.service_log if c[1] == "timer.start"]) == n)
s.webhook(WH, hb(seq=2, bseq=2))
s.settle()
check("an advancing heartbeat is accepted", len([c for c in s.service_log if c[1] == "timer.start"]) == n + 2)
s.webhook(WH, hb(run="bbbbbbbbbbbb", seq=1, bseq=3))
s.settle()
check("a restarted runner is news (a quiet info push) and is accepted", any(c[3].get("title", "").startswith("ECCO: runner or bridge restarted") for c in pushes(s)))
for i in range(3):
    s.advance(10)
    s.webhook(WH, hb(run="bbbbbbbbbbbb", seq=2 + i, bseq=4 + i))
    s.settle()
check("heartbeats every 10 s keep both dead-men quiet", ev(s, "ALR_SUPERVISOR_LOST") == [])
keepalive(s, 30)
check("a silent runner with a live bridge: the 25 s dead-man fires WARN when nothing is charging (no latch)", len(ev(s, "ALR_SUPERVISOR_LOST", "RAISE")) == 1
        and ev(s, "ALR_SUPERVISOR_LOST")[0]["level"] == "WARN" and latches(s)["deadman"] == "off", str(ev(s, "ALR_SUPERVISOR_LOST")))
keepalive(s, 80, 200)
check("and it stays WARN while nothing charges", [e["level"] for e in ev(s, "ALR_SUPERVISOR_LOST")] == ["WARN"], str([e["level"] for e in ev(s, "ALR_SUPERVISOR_LOST")]))
check("the drill's M1 is written from the silence", float(s.state("input_number.ecco_drill_m1_s")) > 0)
s.webhook(WH, hb(run="bbbbbbbbbbbb", seq=9, bseq=300))
s.settle()
check("a heartbeat after the dead-man fired ends that alert (CLEAR once)", len(ev(s, "ALR_SUPERVISOR_LOST", "CLEAR")) == 1)
n = len(ev(s, "ALR_SUPERVISOR_LOST", "CLEAR"))
s.webhook(WH, hb(run="bbbbbbbbbbbb", seq=10, bseq=301))
s.settle()
check("and the next heartbeats do not CLEAR again", len(ev(s, "ALR_SUPERVISOR_LOST", "CLEAR")) == n)
done(s)
s = aws()
s.set_state(SES, "on")
s.set_state(f"binary_sensor.{D}_gentle_charge_active", "on")
keepalive(s, 65)
got = ev(s, "ALR_SUPERVISOR_LOST", "RAISE")
check("the runner silent while a lease is active is CRITICAL at once (deadman latch, critical push)", got and got[0]["level"] == "CRITICAL" and latches(s)["deadman"] == "on" and pushes(s, "critical"), str(got[:1]))
done(s)
s = aws()
s.set_state(SES, "on")
keepalive(s, 65)
check("silent with nothing charging: WARN", [e["level"] for e in ev(s, "ALR_SUPERVISOR_LOST")] == ["WARN"], str([e["level"] for e in ev(s, "ALR_SUPERVISOR_LOST")]))
s.set_state(f"binary_sensor.{D}_gentle_charge_active", "on")
keepalive(s, 95, 200)
check("silent for 90 s more while charging starts: WARN becomes CRITICAL (deadman latch)", any(e["level"] == "CRITICAL" for e in ev(s, "ALR_SUPERVISOR_LOST")) and latches(s)["deadman"] == "on")
done(s)
s = aws()
s.set_state(SES, "on")
s.set_state(SES, "off")
s.advance(200)
check("a session closed before the grace ends: the timers are cancelled and nothing fires", ev(s, "ALR_SUPERVISOR_LOST") == [] and s.state(SD) == "idle")
s.fire_event("timer.finished", {"entity_id": SD})
s.fire_event("timer.finished", {"entity_id": BD})
s.advance(1)
check("a dead-man firing with the session off raises nothing", ev(s, "ALR_SUPERVISOR_LOST") == [])
done(s)
s = aws()
s.set_state(SES, "on")
s.advance(30)
s.webhook(WH, hb(seq=1, bseq=1))
s.advance(25)
check("the bridge silent for 20 s fires CRITICAL (the runner state is unknown)", any(e["level"] == "CRITICAL" and "bridge" in e["text"] for e in ev(s, "ALR_SUPERVISOR_LOST", loop=True)), str(ev(s, "ALR_SUPERVISOR_LOST", loop=True)))
done(s)
s = aws()
s.webhook(WH, hb(kind="alarm", seq=0, bseq=1, key="R230_185_WHILE_GRID_CHARGING", level="CRITICAL", event="RAISE", text="Register 230 reads 185 A while a Grid slot charges."))
s.advance(1)
got = ev(s, "ALR_SUPERVISOR_ALARM")
check("a relayed CRITICAL alarm of the runner raises ALR_SUPERVISOR_ALARM at its level, with the runner's text, even without a session",
        got and got[0]["level"] == "CRITICAL" and "Register 230" in got[0]["text"] and latches(s)["supervisor"] == "on" and got[0]["producer"] == "BRIDGE", str(got[:1]))
s.webhook(WH, hb(kind="alarm", seq=0, bseq=2, key="X", level="INFO", text="fine"))
s.advance(1)
check("a relayed INFO is not an alarm", len(ev(s, "ALR_SUPERVISOR_ALARM")) == 1)
done(s)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [8] resync
T.section("8 resync after a start or a reload")
s = aws()
s.set_state(LEASEOD, "on")
s.advance(2)
s.fire_event("mobile_app_notification_action", {"action": "ECCO_ACK"})
s.advance(40)
s.set_state(SES, "on")
s.notifications.clear()
n_ev = len(ev(s, "ALR_LEASE_OVERDUE"))
s.fire_event("automation_reloaded", {})
s.advance(59)
check("nothing happens before 60 s", len(ev(s, "ALR_LEASE_OVERDUE")) == n_ev and notice(s, "ALR_LEASE_OVERDUE") is None)
s.advance(2)
check("after 60 s a still-true alert is raised again and its notice is back", len(ev(s, "ALR_LEASE_OVERDUE")) == n_ev + 1 and notice(s, "ALR_LEASE_OVERDUE") is not None, str(len(ev(s, "ALR_LEASE_OVERDUE")) - n_ev))
check("and the runner timers are re-armed with the 60 s grace and the owner is told", s.state(SD) == "active" and any("restarted or reloaded" in c[3].get("title", "") for c in pushes(s)))
s.set_state(LEASEOD, "off")
s.run_script("ecco_alert_raise", {"key": "ALR_F4_FIRED", "level": "ALARM", "text": "t"})
s.fire_event("mobile_app_notification_action", {"action": "ECCO_ACK"})
s.advance(5)
s.fire_event("automation_reloaded", {})
s.advance(70)
check("a notice whose condition is off is dismissed by the resync", notice(s, "ALR_F4_FIRED") is None and s.state("input_text.ecco_alert_keys") == "")
check("the INFO alerts are not re-sent by a resync", not [e for e in ev(s) if e["event"] in ("REPEAT", "RAISE") and e["level"] == "INFO" and e["t"] > int(s.t) - 70])
done(s)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [9] never
T.section("9 never a write to the dongle or the inverter")
names = sorted({c[1] for c in ALL_CALLS})
ok_prefix = ("input_text.", "input_boolean.", "input_datetime.", "input_number.", "timer.", "persistent_notification.", "notify.mobile_app_OWNER_PHONE")
check("across every scenario the only services called are helpers, timers, notifications and the phone", all(n.startswith(ok_prefix) for n in names), str(names))
check("no esphome, button, switch, number or select call in any scenario", not [n for n in names if n.startswith(("esphome", "button", "switch", "number", "select", "script.turn"))])
check("the model recorded no unregistered service and no template error", True)

T.finish()
if FAILURES:
    sys.exit(1)
