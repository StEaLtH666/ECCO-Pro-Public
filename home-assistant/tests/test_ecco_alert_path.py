"""Offline suite for the alert path (home-assistant/packages/ecco_alert_helpers.yaml, ecco_alert_scripts.yaml, ecco_alerts.yaml; WP2, R1; contract 7.2, A3 minimal set).

Every alert trigger of the catalogue and every refusal path is driven against fake dongle states on a virtual clock and the REAL package YAML (the model is _wp2_sim.py).

  [0] static      helpers without `initial`; the packages call no dongle service, no button, no switch and no number; one placeholder phone target; the webhook id is a secret
  [1] texts       the catalogue equals the contract's drafts (keys, levels, texts); ASCII, at most 200 characters, never advising END, Force, Accept, START or raising anything
  [2] triggers    each of the alerts: raised on its condition, not raised on its near misses, cleared when the condition ends; levels, latch families, events
  [3] escalation  critical push (payload), repeat every 30 s until acknowledged, second contact and decision text, acknowledgement stops the repeat and keeps the latch
  [4] raise       the duplicate guard, REPEAT, CLEAR, invalid calls, one broken channel never silences another
  [5] reset       the owner's reset: refused without the statement and while a dangerous condition holds; clears only the alert latches
  [6] drill       inject, acknowledge, pass and its limits; the path is ready only when nothing is latched; 30-day validity; a WARN from day 23 (ramp23)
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
ALL_MODEL_FAULTS: list[tuple] = []      # every unregistered service and every template error of the model, over every scenario closed with done(s)


SAVE = "homeassistant.save_persistent_states"      # H2-RS-01: the one service of the latch-persist automation (it writes Home Assistant's own state file)


def aw(**kw):
    s = W.wp2_world(*NAMES, **kw)
    s.services.setdefault(SAVE, True)
    return s


def aws(**kw):
    """A world 65 s after the start: the 60 s start-up resync (which re-raises, and so restarts the escalation clock) is already over."""
    s = W.wp2_world(*NAMES, **kw)
    s.services.setdefault(SAVE, True)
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
    # the placeholder phone target is left unregistered ON PURPOSE by the worlds that prove one broken channel never silences another (notify=False); every other unregistered service is a fault of the model
    ALL_MODEL_FAULTS.extend([("unregistered service", x) for x in s.unsupported_calls if x != "notify.mobile_app_OWNER_PHONE"] + [("template error", e) for e in s.template_errors])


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
# HF-C1 (25 Dec 2026): the helper comment used to say that only the raise script writes the alert text. Since 23 Dec 2026 there is a second writer, the recovery text refresh. The comment now names both and
# this keeps it true: input_text.ecco_alert_text is written by exactly those two and nobody else, in ANY package (the walker is also run on a synthetic third writer: a negative control).
def _text_writers(docs_by_file):
    found = []

    def walk(node, owner, fname):
        if isinstance(node, dict):
            if str(node.get("action", "")) == "input_text.set_value" and "input_text.ecco_alert_text" in str((node.get("target") or {}).get("entity_id")):
                found.append((fname, owner))
            for v in node.values():
                walk(v, owner, fname)
        elif isinstance(node, list):
            for v in node:
                walk(v, owner, fname)
    for fname, doc in docs_by_file.items():
        for kind in ("script", "automation"):
            items = (doc or {}).get(kind)
            if isinstance(items, dict):
                for nm, body in items.items():
                    walk(body, f"script.{nm}", fname)
            elif isinstance(items, list):
                for a in items:
                    walk(a, f"automation.{a.get('id')}", fname)
    return sorted(found)


_all_pk = {p_.name: yaml.load(p_.read_text(encoding="utf-8"), Loader=W._Loader) for p_ in sorted(PK.glob("*.yaml"))}
check("HF-C1: input_text.ecco_alert_text has exactly two writers in the whole package set: script.ecco_alert_raise and the automation ecco_alert_recovery_text_refresh",
      _text_writers(_all_pk) == [("ecco_alert_scripts.yaml", "script.ecco_alert_raise"), ("ecco_alerts.yaml", "automation.ecco_alert_recovery_text_refresh")], str(_text_writers(_all_pk)))
_third = {"x.yaml": {"automation": [{"id": "ecco_third_writer", "actions": [{"action": "input_text.set_value", "target": {"entity_id": "input_text.ecco_alert_text"}, "data": {"value": "x"}}]}]}}
check("HF-C1 negative control: a third writer is found by the same walk", _text_writers(_third) == [("x.yaml", "automation.ecco_third_writer")])
_hc = FILES["ecco_alert_helpers"]
check("HF-C1: the helper comment on the last alert's text names BOTH writers (the raise script and the recovery text refresh) and no longer says that only the raise script writes it",
      "script.ecco_alert_raise" in _hc and "ecco_alert_recovery_text_refresh" in _hc and "ONE more writer" in _hc and "Written only by" not in _hc and "only script.ecco_alert_raise" not in _hc)
tpl = {e["unique_id"]: e for blk in DOCS["ecco_alerts"]["template"] for kind in blk.values() for e in kind}
check("unique_id equals the object id of the name for every template entity", all(W.slug(e["name"]) == u for u, e in tpl.items()))
for eid in ("ecco_alert_h1_import_high", "ecco_alert_h1b_import_elevated", "ecco_alert_h4_dongle_flags", "ecco_alert_h5_charging_without_lease", "ecco_alert_active", "ecco_alert_path_ready"):
    check(f"contract entity binary_sensor.{eid} exists", eid in tpl)
scripts = set(DOCS["ecco_alert_scripts"]["script"]) | set(DOCS["ecco_alerts"]["script"])
for sc in ("ecco_alert_raise", "ecco_alert_channel_phone", "ecco_alert_channel_audible", "ecco_alert_channel_persistent", "ecco_alert_channel_second", "ecco_alert_reset",
           "ecco_alert_drill_inject", "ecco_alert_drill_pass"):
    check(f"contract script.{sc} exists", sc in scripts)
autos = {a["id"] for a in DOCS["ecco_alerts"]["automation"]}
for a in ("ecco_alert_f4_events", "ecco_alert_recovery_events", "ecco_alert_protection_data", "ecco_alert_import_high", "ecco_alert_import_elevated", "ecco_alert_dongle_unavailable",
          "ecco_alert_unexplained_change", "ecco_alert_deadman_receive", "ecco_alert_session_arm", "ecco_alert_deadman_supervisor_fire", "ecco_alert_deadman_bridge_fire",
          "ecco_alert_hazard_latch", "ecco_alert_ack", "ecco_alert_ha_start_resync"):
    check(f"contract automation {a} exists", a in autos)
# HA-025 (review of d61ffb4, found again by the part E integration, fixed in hafix round 3): registry/ecco_entity_contract.json described script.ecco_alert_reset as having "no fields", but the script has
# the required field verified_at_display (the owner's statement that the display was checked). FAILS on 419a49e for HA-025 and for nothing else: every script row of the contract is read against the
# package that defines it (a script with a declared field is never "no fields", "no fields" means none declared, every field a row names is declared by the script; the contract's own content hash is verified).
sys.path.insert(0, str(PK.parents[1] / "registry"))
import ecco_r1_contract as _C  # noqa: E402

_contract = _C.load_contract()
_pkg_scripts = {}
for _f in sorted(PK.glob("*.yaml")):
    for _k, _v in ((yaml.load(_f.read_text(encoding="utf-8"), Loader=W._Loader) or {}).get("script") or {}).items():
        _pkg_scripts[_k] = (_v or {}).get("fields") or {}
_rows = [r for r in _contract["ha_entities"] if r.get("type") == "script" and r["entity_id"].split(".", 1)[1] in _pkg_scripts]
_bad = []
for _r in _rows:
    _declared = set(_pkg_scripts[_r["entity_id"].split(".", 1)[1]])
    _vals = str(_r["values"])
    if _vals == "no fields":
        if _declared:
            _bad.append(f"{_r['id']} {_r['entity_id']} is described as having no fields but declares {sorted(_declared)}")
    elif _vals.startswith("fields: "):
        _named = {item.strip().split(" ")[0].strip() for item in _re0.sub(r"\([^)]*\)", "", _vals[len("fields: "):]).split(",")}
        if not _named <= _declared:
            _bad.append(f"{_r['id']} {_r['entity_id']} names {sorted(_named - _declared)} which the script does not declare")
    else:
        _bad.append(f"{_r['id']} {_r['entity_id']}: values {_vals!r} is neither 'no fields' nor 'fields: ...'")
check("HA-025: every script row of registry/ecco_entity_contract.json agrees with the package that defines it (script.ecco_alert_reset names its required field verified_at_display, not 'no fields')",
      len(_rows) >= 12 and not _bad and "verified_at_display" in next(r for r in _rows if r["id"] == "HA-025")["values"], str(_bad))
check("the channel scripts are separate scripts started with script.turn_on (one broken channel cannot silence another)",
        "script.turn_on" in FILES["ecco_alert_scripts"] and all(DOCS["ecco_alert_scripts"]["script"][c]["mode"] == "parallel" for c in
                                                                 ("ecco_alert_channel_phone", "ecco_alert_channel_audible", "ecco_alert_channel_persistent", "ecco_alert_channel_second")))

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [1] texts
T.section("1 the catalogue")
# the owner-decided text of the 11 kW import WARN (21 Dec 2026), written here and not read from the package: ASCII, at most 200 characters
IMPORT_HIGH_TEXT = "Grid import is above 11 kW. This is a warning only. If you can, switch off a large load."
CONTRACT = {   # key: (level, drafted text with {reason} and {held_back})
    "ALR_F4_FIRED": ("ALARM", "ECCO stopped grid charging (reason {reason}). Check the inverter display: Grid ticks should be off. Do not change settings."),
    "ALR_F4_UNCONFIRMED": ("CRITICAL", "ECCO could NOT confirm that grid charging stopped. At the inverter display untick Grid on every slot now."),
    "ALR_RECOVERY_REQUIRED": ("ALARM", "ECCO is protected and waiting (reason {reason}). Automation is blocked until recovery is checked. Open the Recovery panel."),
    "ALR_RECOVERY_PROTECTIVE_HOLD": ("CRITICAL", "ECCO could not restore everything: {held_back}. The inverter is held in a protective state. Compare the display with the saved profile."),
    "ALR_RECOVERY_RECOVERED": ("INFO", "ECCO recovered to the saved profile and verified it by readback. Re-activate from the Recovery panel when you are ready."),
    # reworded 14 Dec 2026 (owner decision J(52): never imply that the dongle's protection is guaranteed or that its failure is covered): "is set to stop" and the display check
    "ALR_DEADMAN_PRE": ("WARN", "Home Assistant has not answered the dongle for 90 s while ECCO controls charging. The dongle is set to stop grid charging by itself at 300 s. Check the inverter display."),
    "ALR_GRID_RETICKED_WHILE_LATCHED": ("CRITICAL", "A Grid charge tick changed while ECCO is latched (display, SmartDeye or another writer). If you did not do it, untick it at the display."),
    "ALR_LEASE_OVERDUE": ("ALARM", "A Gentle lease has run past its window with a Grid tick still on. Check the display. ECCO holds and changes nothing."),
    "ALR_PROTECTION_DATA_UNTRUSTED": ("CRITICAL", "Grid import data is not trusted while ECCO is charging from the grid. ECCO is lowering the charge current and is set to stop grid charging within 30 s. Change nothing. Check the inverter display."),
    # "ECCO only ever lowers its own charging" is not true of the integrated build: ECCO's own raises exist (Gentle plan, END, restore, Force; gated by T_cur) and the owner's TOU editor,
    # the Free Power START and the inverter's own time-of-use charging are not governed by the alert at all; the sentence says only what ECCO does where it can
    # 20 Dec 2026 (owner decision): the limit is the owner's 11 kW import line (it was 10.5 kW). 21 Dec 2026 (owner decision): the 11 kW rule is a WARNING, not an ALARM, with this text
    "ALR_IMPORT_HIGH": ("WARN", IMPORT_HIGH_TEXT),
    # the dongle may have FAILED: "its own protection keeps running" was a guarantee the alert cannot give at the moment the dongle has stopped reporting
    "ALR_DONGLE_UNAVAILABLE": ("ALARM", "The ECCO dongle has not reported for 60 s. If it is still powered its own protection continues; if it has failed nothing is stopping grid charging. If charging, look at the inverter display."),
    "ALR_INVERTER_LINK_LOST": ("CRITICAL", "The dongle cannot talk to the inverter, so it cannot stop grid charging. At the display untick Grid on every slot."),
    "ALR_UNEXPLAINED_CHANGE": ("WARN", "The inverter configuration changed outside ECCO (display, SmartDeye or another writer). Check Settings if you did not do it."),
    "ALR_BASELINE_TICK_OVERDUE": ("ALARM", "A planned stop left a cheap-rate Grid tick off and ECCO could not restore it. Tomorrow's cheap charge will not run. Open the Recovery panel."),
    "ALR_SUPERVISOR_LOST": ("WARN", "The commissioning runner stopped reporting. Check the inverter display and the PC."),
    "ALR_DRILL_STALE": ("INFO", "The alert drill has not been run for 30 days. Run it before the next session."),
}
ADDED = {"ALR_DONGLE_FLAGS": "ALARM", "ALR_CHARGE_NO_LEASE": "ALARM", "ALR_DRILL": "CRITICAL", "ALR_SUPERVISOR_ALARM": "ALARM", "ALR_READINESS_LOST": "WARN", "ALR_INVENTORY_EXPIRING": "WARN", "ALR_GENTLE_STOPPED": "WARN", "ALR_IMPORT_ELEVATED": "WARN", "ALR_DRILL_EXPIRING": "WARN",
         "ALR_DUMP_NOT_ENDED": "ALARM", "ALR_NIGHT_CHARGE_OFF": "ALARM"}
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
REQ = f"binary_sensor.{D}_ecco_recovery_required"
# HA-03: every emergency F4 sets the recovery latch (FW-003) and the alert belongs to that open episode, so the latch is part of the condition
case("F4 fired", lambda s: (s.set_state(REQ, "on"), s.set_state(F4R, "SUPERVISION_LOST"), s.set_state(F4S, "PENDING")), "ALR_F4_FIRED", "ALARM", "hazard",
     near_misses=[setv((REQ, "on"), (F4R, "TARGET_REACHED"), (F4S, "PENDING")), setv((REQ, "on"), (F4R, "WINDOW_END"), (F4S, "VERIFIED")), setv((REQ, "on"), (F4S, "PENDING")),
                  setv((REQ, "on"), (F4R, "OWNER_STOP")), setv((F4R, "OWNER_STOP"), (F4S, "VERIFIED")), setv((REQ, "unavailable"), (F4R, "OWNER_STOP"), (F4S, "VERIFIED"))],
     clear=setv((F4S, "NONE")))
s_v = aw()
s_v.set_state(REQ, "on")
s_v.set_state(F4S, "VERIFIED")
s_v.set_state(F4R, "BREACH_AT_FLOOR")
check("F4 fired: the reason arriving AFTER the state is still caught (VERIFIED then reason)", len(ev(s_v, "ALR_F4_FIRED", "RAISE")) == 1)
case("F4 unconfirmed", setv((F4S, "UNCONFIRMED")), "ALR_F4_UNCONFIRMED", "CRITICAL", "hazard", near_misses=[setv((F4S, "VERIFIED")), setv((F4S, "unavailable"))], clear=setv((F4S, "VERIFIED")))
RST, FAULT = f"sensor.{D}_ecco_recovery_state", f"binary_sensor.{D}_ecco_recovery_unresolved_fault"
case("recovery required (PROTECTING)", setv((RST, "PROTECTING"), (REQ, "on")), "ALR_RECOVERY_REQUIRED", "ALARM", "recovery",
     near_misses=[setv((RST, "PROTECTING")), setv((REQ, "on")), setv((REQ, "on"), (RST, "RESTORING")), setv((REQ, "on"), (RST, "RECOVERED"))], clear=setv((REQ, "off"), (RST, "NONE")))
case("recovery required (PROTECTED)", setv((REQ, "on"), (RST, "PROTECTED")), "ALR_RECOVERY_REQUIRED", "ALARM", "recovery")
# ramp23 (ha-fixes): a restore the owner asked for says so. The LEVEL stays ALARM (nothing is lowered, delayed or lost), every other reason keeps today's text word for word.
RRS = f"sensor.{D}_ecco_recovery_reason"
RREQ_COND = "binary_sensor.ecco_alert_cond_recovery_required"
OWNER_TEXT = ("ECCO is restoring your saved settings because you asked for a restore (reason OWNER_RESTORE). If you did NOT ask for one, look at the inverter display now. "
              "Open the Recovery panel.")


def old_text(reason: str) -> str:
    clean = _re0.sub(r"[^A-Za-z0-9_]", "?", reason)[:40]
    return f"ECCO is protected and waiting (reason {clean}). Automation is blocked until recovery is checked. Open the Recovery panel."


check("the owner-restore text is plain ASCII within 200 characters, tells the owner what happened and what to do, and advises no END, Force, Accept, START or raising", W.text_problems(OWNER_TEXT) == []
      and "you asked for a restore" in OWNER_TEXT and "look at the inverter display" in OWNER_TEXT, str(W.text_problems(OWNER_TEXT)))
def owner_world(state_, f4=None, reason="OWNER_RESTORE"):
    """The owner pressed Restore: the reason is showing, the required flag turns on, then the state (the order of the check below is the sensors' own, the raise needs all three)."""
    s_ = aws()                                           # 65 s after the start: the start-up resync (which re-raises and restarts the escalation clock) is over
    s_.set_state(RRS, reason)
    if f4 is not None:
        s_.set_state(F4S, f4)
    s_.set_state(REQ, "on")
    t0_ = s_.t
    s_.set_state(RST, state_)
    s_.advance(0.5)
    return s_, t0_


# PROTECTING with the reason OWNER_RESTORE and a readable F4 stop that is not pending: the owner's own restore, told as such
s, t_flip = owner_world("PROTECTING")
got = ev(s, "ALR_RECOVERY_REQUIRED", "RAISE")
check("owner restore (PROTECTING): ONE raise, still an ALARM, with the text that says the owner asked for it, at once (no delay)", len(got) == 1 and got[0]["level"] == "ALARM" and got[0]["text"] == OWNER_TEXT
      and got[0]["t"] - t_flip <= 2, str(got[:1]))
check("owner restore (PROTECTING): still a critical push (alarm stream) carrying the same text, a persistent notice and the recovery latch", len(pushes(s, "critical")) >= 1
      and OWNER_TEXT in str(pushes(s, "critical")[0][3]) and notice(s, "ALR_RECOVERY_REQUIRED") is not None and latches(s)["recovery"] == "on", str(latches(s)))
s.advance(65)
check("owner restore (PROTECTING): and it still repeats every 30 s until acknowledged (no loop is lost)", len(pushes(s, "critical")) >= 3, str(len(pushes(s, "critical"))))
done(s)
for f4_ in ("NONE", "VERIFIED", "IDLE"):
    s, _t = owner_world("PROTECTING", f4=f4_)
    got = ev(s, "ALR_RECOVERY_REQUIRED", "RAISE")
    check(f"owner restore (PROTECTING, F4 {f4_}): the owner text (a stale VERIFIED from an old stop is normal)", len(got) == 1 and got[0]["text"] == OWNER_TEXT, str(got[:1]))
    done(s)
# HF-1 of the review: PROTECTED with the reason OWNER_RESTORE is NEVER a running restore (the firmware keeps the reason when an emergency breaks into an owner restore and the episode ends as PROTECTED):
# today's text, word for word, which says automation is blocked
s, _t = owner_world("PROTECTED")
got = ev(s, "ALR_RECOVERY_REQUIRED", "RAISE")
check("owner restore reason with PROTECTED: still an ALARM and today's text word for word (automation is blocked), never 'you asked for'", len(got) == 1 and got[0]["level"] == "ALARM"
      and got[0]["text"] == old_text("OWNER_RESTORE") and "you asked for" not in got[0]["text"] and "Automation is blocked" in got[0]["text"], str(got[:1]))
done(s)
# a pending, unconfirmed or unreadable F4 stop means an emergency is in the picture: today's text even in PROTECTING
for f4_ in ("PENDING", "UNCONFIRMED", "unknown", "unavailable", ""):
    s, _t = owner_world("PROTECTING", f4=f4_)
    got = ev(s, "ALR_RECOVERY_REQUIRED", "RAISE")
    check(f"owner restore reason with PROTECTING and F4 {f4_!r}: today's text word for word, still an ALARM", len(got) == 1 and got[0]["level"] == "ALARM" and got[0]["text"] == old_text("OWNER_RESTORE")
          and "you asked for" not in got[0]["text"], str(got[:1]))
    done(s)
# HF-1 episode: owner restore, then an emergency breaks in (F4 pending), then the episode ends PROTECTED with the reason still OWNER_RESTORE: the running alarm never keeps the owner words
s, _t = owner_world("PROTECTING", f4="NONE")
check("owner restore then emergency: starts with the owner text", s.states[RREQ_COND][1]["text"] == OWNER_TEXT and s.state("input_text.ecco_alert_text") == OWNER_TEXT, str(s.states[RREQ_COND][1]))
s.advance(31)
s.set_state(F4S, "PENDING")
s.advance(0.5)
check("owner restore then emergency (F4 pending): the condition and the running alarm's text go back to today's text at once (no new raise, still ALARM)", s.states[RREQ_COND][1]["text"] == old_text("OWNER_RESTORE")
      and s.state("input_text.ecco_alert_text") == old_text("OWNER_RESTORE") and len(ev(s, "ALR_RECOVERY_REQUIRED", "RAISE")) == 1 and s.state("input_text.ecco_alert_level") == "ALARM", s.state("input_text.ecco_alert_text"))
n_before = len(pushes(s, "critical"))
s.advance(35)
s.set_state(RST, "PROTECTED")
s.set_state(F4S, "VERIFIED")
s.advance(35)
late = [str(c[3]) for c in pushes(s, "critical")[n_before:]]
check("owner restore then emergency then PROTECTED: every later critical push carries today's text and none says the owner asked for it", len(late) >= 2 and all(old_text("OWNER_RESTORE") in x and "you asked for" not in x for x in late),
      str(late[:1]))
check("owner restore then emergency: the escalation clock was not restarted by the rewrite (the alert age keeps counting, a second contact went out after 60 s)", s.state("input_text.ecco_alert_cause") == "ALR_RECOVERY_REQUIRED"
      and len([e for e in ev(s, "ALR_RECOVERY_REQUIRED", "RAISE")]) == 1 and any(e["event"] == "ESCALATE" for e in s.events_of("ecco_alert")), str(len(ev(s, "ALR_RECOVERY_REQUIRED", "RAISE"))))
done(s)
# the firmware's order (state, required flag, then reason): NO manual REPEAT. The raise reads the old reason; the 2nd and 3rd critical push of the loop carry the corrected text, in both directions
s = aws()
s.set_state(RRS, "SUPERVISION_LOST")                 # the previous episode's reason is still showing
s.set_state(RST, "PROTECTING")
s.set_state(REQ, "on")                                # the raise: old reason
s.advance(0.5)
s.set_state(RRS, "OWNER_RESTORE")                     # the reason arrives
s.advance(65)
cp = [str(c[3]) for c in pushes(s, "critical")]
check("firmware order, old reason then OWNER_RESTORE: the first critical push is the old text (harmless), the second and third carry the owner text, no manual repeat", len(cp) >= 3 and old_text("SUPERVISION_LOST") in cp[0]
      and OWNER_TEXT in cp[1] and OWNER_TEXT in cp[2], str([x[:60] for x in cp[:3]]))
check("firmware order: ONE raise only, the raise time unchanged by the rewrite, still an ALARM", len(ev(s, "ALR_RECOVERY_REQUIRED", "RAISE")) == 1 and s.state("input_text.ecco_alert_level") == "ALARM", str(len(ev(s, "ALR_RECOVERY_REQUIRED", "RAISE"))))
done(s)
# negative control: with the rewrite automation's trigger lost, the frozen copy of the raise-time text is repeated (the review's finding), so the check above really tests the rewrite
s = aws()
for _a in s.automations:
    if _a.id == "ecco_alert_recovery_text_refresh":
        _a.disabled.add("0")
s.set_state(RRS, "SUPERVISION_LOST")
s.set_state(RST, "PROTECTING")
s.set_state(REQ, "on")
s.advance(0.5)
s.set_state(RRS, "OWNER_RESTORE")
s.advance(65)
cp = [str(c[3]) for c in pushes(s, "critical")]
check("negative control: without the rewrite the second critical push still carries the old text", len(cp) >= 3 and old_text("SUPERVISION_LOST") in cp[1] and OWNER_TEXT not in cp[1], str([x[:60] for x in cp[:3]]))
done(s)
s = aws()
s.set_state(RRS, "OWNER_RESTORE")                     # a stale owner reason from the last episode, then a REAL emergency starts
s.set_state(RST, "PROTECTING")
s.set_state(REQ, "on")
s.advance(0.5)
s.set_state(RRS, "SAFETY_TRIP")                       # the real reason arrives
s.advance(65)
cp = [str(c[3]) for c in pushes(s, "critical")]
check("firmware order, stale OWNER_RESTORE then a real reason: the owner words are replaced by today's text for that reason in the next pushes", len(cp) >= 3 and OWNER_TEXT in cp[0]
      and old_text("SAFETY_TRIP") in cp[1] and old_text("SAFETY_TRIP") in cp[2], str([x[:60] for x in cp[:3]]))
done(s)
# the rewrite touches only the alarm of this key: another alarm the loop is repeating keeps its own text, an acknowledged one is not rung again
s = aws()
s.set_state(REQ, "on")
s.set_state(RST, "PROTECTING")
s.advance(0.5)
s.set_state(F4S, "UNCONFIRMED")                       # a CRITICAL F4 alert takes the loop
s.advance(0.5)
cause_before, text_before = s.state("input_text.ecco_alert_cause"), s.state("input_text.ecco_alert_text")
s.set_state(RRS, "OWNER_RESTORE")
s.advance(0.5)
check("a different alert owns the loop: the rewrite leaves its cause and text alone", cause_before == "ALR_F4_UNCONFIRMED" and s.state("input_text.ecco_alert_cause") == cause_before
      and s.state("input_text.ecco_alert_text") == text_before, f"{cause_before} {s.state('input_text.ecco_alert_cause')}")
done(s)
# ---------------------------------------------------------------------------------------------------------------------------------------------------------- ramp23 round 2 (HF-2-R1, HF-2-R2, HF-1-R1)
# The alarm's text is a PURE FUNCTION of the dongle's recovery state, recovery reason and F4 state, read from the dongle's own sensors and recomputed on every change of one of them while the
# dongle says the alarm's cause holds (required on, state PROTECTING or PROTECTED). The same state gives the same words whatever came before, in both directions, and in BOTH orders in which Home
# Assistant may serve a dongle change: the template sensors first (the model's own order) and the automations first (the other order; the gate of round 1, read from a template sensor, fails in both).
import copy as _copy  # noqa: E402


def stale_template_order(s_):
    """The other order Home Assistant may use: an automation sees the dongle's change BEFORE the template sensors have re-rendered (the model's default is the reverse)."""
    s_.listeners.remove(s_._on_change)

    def _automations_first(kind):
        if s_.dead:
            return
        if kind == "state":
            for a_ in list(s_.automations):
                a_.poll(kind)
            s_.refresh()
        else:
            s_.refresh()
            for a_ in list(s_.automations):
                a_.poll(kind)
    s_.listeners.append(_automations_first)
    return s_


def templates_first(s_):
    return s_


ORDERS = (("templates first", templates_first), ("automations first", stale_template_order))


def expected_recovery_text(state_, reason, f4):
    """The reference model of the text: the owner words only for PROTECTING with the reason OWNER_RESTORE and a readable F4 stop that is neither pending nor unconfirmed, else today's text."""
    owner = reason == "OWNER_RESTORE" and state_ == "PROTECTING" and f4 not in ("PENDING", "UNCONFIRMED", "unknown", "unavailable", "")
    return OWNER_TEXT if owner else old_text(reason)


def kind_of(txt_):
    return "owner" if "you asked for" in txt_ else ("old" if "Automation is blocked" in txt_ else "other")


def refresh_automation(s_):
    return [a_ for a_ in s_.automations if a_.id == "ecco_alert_recovery_text_refresh"][0]


def with_old_gate(s_):
    """MUTANT: the refresh gate read from the template sensor (the round 1 version) instead of the dongle's own sensors."""
    a_ = refresh_automation(s_)
    a_.cfg = _copy.deepcopy(a_.cfg)
    a_.cfg["conditions"] = [{"condition": "state", "entity_id": RREQ_COND, "state": "on"}, a_.cfg["conditions"][-1]]
    return s_


def without_raise_time_trigger(s_):
    """MUTANT: the refresh does not also run when the raise time changes (the round 1 version)."""
    a_ = refresh_automation(s_)
    a_.cfg = _copy.deepcopy(a_.cfg)
    a_.triggers = a_.cfg["triggers"]
    a_.triggers[0]["entity_id"] = [e_ for e_ in a_.triggers[0]["entity_id"] if e_ != "input_datetime.ecco_alert_raised_at"]
    return s_


def real_owner_restore(order, mutate=None):
    """The dongle's real sequence for an owner restore, in its publish order (state, required flag, reason): PROTECTING, then RESTORING seconds later, before the 30 s ring, no acknowledgement."""
    s_ = order(aws())
    if mutate:
        mutate(s_)
    s_.set_state(RRS, "SUPERVISION_LOST")               # the previous episode's reason is still showing
    s_.set_state(RST, "PROTECTING")
    s_.set_state(REQ, "on")                              # the raise: old reason
    s_.advance(0.5)
    s_.set_state(RRS, "OWNER_RESTORE")                   # the reason arrives
    s_.advance(5)
    s_.set_state(RST, "RESTORING")                       # the restore is running, well before the first repeat at +30 s
    s_.advance(65)
    return s_, [str(c[3]) for c in pushes(s_, "critical")]


for _oname, _order in ORDERS:
    s, cp = real_owner_restore(_order)
    check(f"HF-2-R1 real owner restore, {_oname}: PROTECTING then RESTORING before the 30 s ring, no acknowledgement: the second and third critical push carry the owner words, none says automation is blocked",
          len(cp) >= 3 and OWNER_TEXT in cp[1] and OWNER_TEXT in cp[2] and all("Automation is blocked" not in x for x in cp[1:]), str([x[:70] for x in cp[:3]]))
    check(f"HF-2-R1 real owner restore, {_oname}: ONE raise, still an ALARM, the alarm text stays the owner words after RESTORING, no latch lost",
          len(ev(s, "ALR_RECOVERY_REQUIRED", "RAISE")) == 1 and s.state("input_text.ecco_alert_level") == "ALARM" and s.state("input_text.ecco_alert_text") == OWNER_TEXT and latches(s)["recovery"] == "on",
          s.state("input_text.ecco_alert_text"))
    done(s)
# negative control: with the round 1 gate (read from the template sensor) the alarming words come back after RESTORING, in the order that serves the templates first too (the template sensors are
# re-rendered one after the other and an automation can be polled between two of them) and, even more plainly, with the automations first
for _oname, _order in ORDERS:
    _s, _cp = real_owner_restore(_order, with_old_gate)
    check(f"HF-2-R1 negative control ({_oname}): the round 1 gate (template sensor) puts the alarming words back after RESTORING (so the checks above really test the new gate)",
          len(_cp) >= 3 and "Automation is blocked" in _cp[1] and "Automation is blocked" in _cp[2] and OWNER_TEXT not in _cp[2], str([x[:70] for x in _cp[:3]]))
    done(_s)
# later in the same restore: RESTORING, then RECOVERED: nothing more is rewritten, no new raise, the loop is not restarted
for _oname, _order in ORDERS:
    s, _cp = real_owner_restore(_order)
    _n = len(pushes(s, "critical"))
    s.set_state(RST, "RECOVERED")
    s.advance(35)
    check(f"HF-2-R1 {_oname}: RESTORING then RECOVERED: the alarm text is not rewritten to the alarming words and no second raise happens",
          s.state("input_text.ecco_alert_text") == OWNER_TEXT and len(ev(s, "ALR_RECOVERY_REQUIRED", "RAISE")) == 1 and len(pushes(s, "critical")) >= _n, s.state("input_text.ecco_alert_text"))
    done(s)
# an emergency during the RESTORING phase ends the episode as PROTECTED: the key was cleared at RESTORING, PROTECTED raises again as today's text (automation blocked), never the owner words
for _oname, _order in ORDERS:
    s = _order(aws())
    s.set_state(RRS, "OWNER_RESTORE")
    s.set_state(F4S, "NONE")
    s.set_state(RST, "PROTECTING")
    s.set_state(REQ, "on")
    s.advance(5)
    s.set_state(RST, "RESTORING")
    s.advance(5)
    s.set_state(F4S, "PENDING")
    s.advance(5)
    s.set_state(RST, "PROTECTED")
    s.set_state(F4S, "VERIFIED")
    s.advance(65)
    _cp = [str(c[3]) for c in pushes(s, "critical")]
    check(f"owner restore, RESTORING, then an emergency and PROTECTED ({_oname}): the owner words are followed by today's text, raised again at once as an ALARM, every later push says automation is blocked",
          len(ev(s, "ALR_RECOVERY_REQUIRED", "RAISE")) == 2 and s.state("input_text.ecco_alert_level") == "ALARM" and len(_cp) >= 3 and kind_of(_cp[0]) == "owner" and all(kind_of(x) == "old" for x in _cp[1:]),
          str([kind_of(x) for x in _cp]))
    done(s)
# the PURE FUNCTION: whatever history led to a state, the running alarm's text (and the condition sensor's) is the reference model's text for it, in both orders, both directions
_grid = 0
_grid_bad = []
for _oname, _order in ORDERS:
    for _st in ("PROTECTING", "PROTECTED"):
        for _rs in ("OWNER_RESTORE", "SAFETY_TRIP"):
            for _f4 in ("NONE", "VERIFIED", "PENDING", "unavailable"):
                for _hist in (0, 1):
                    s = _order(aws())
                    if _hist == 0:          # the firmware's order: state, required flag, then the reason, then the F4 state, then the final state
                        s.set_state(RRS, "SUPERVISION_LOST")
                        s.set_state(F4S, "NONE")
                        s.set_state(RST, "PROTECTING")
                        s.set_state(REQ, "on")
                        s.advance(0.5)
                        s.set_state(RRS, _rs)
                        s.advance(0.5)
                        s.set_state(F4S, _f4)
                        s.advance(0.5)
                        s.set_state(RST, _st)
                        s.advance(0.5)
                    else:                   # a different road: raised in PROTECTED with a stale owner reason, the three values then change in the other order
                        s.set_state(RRS, "OWNER_RESTORE")
                        s.set_state(F4S, "VERIFIED")
                        s.set_state(RST, "PROTECTED")
                        s.set_state(REQ, "on")
                        s.advance(0.5)
                        s.set_state(RST, _st)
                        s.advance(0.5)
                        s.set_state(F4S, _f4)
                        s.advance(0.5)
                        s.set_state(RRS, _rs)
                        s.advance(0.5)
                    _grid += 1
                    _want = expected_recovery_text(_st, _rs, _f4)
                    if not (s.state("input_text.ecco_alert_text") == _want and s.states[RREQ_COND][1]["text"] == _want and s.state("input_text.ecco_alert_cause") == "ALR_RECOVERY_REQUIRED"
                            and s.state("input_text.ecco_alert_level") == "ALARM"):
                        _grid_bad.append((_oname, _st, _rs, _f4, _hist))
                    done(s)
check(f"the alarm text is a pure function of the dongle's state: {_grid} walks (2 orders x 2 states x 2 reasons x 4 F4 states x 2 histories) all end with the reference text, in the alarm and in the condition sensor, still an ALARM",
      _grid == 64 and not _grid_bad, str(_grid_bad[:3]))

# HF-2-R2: the reason arrives while the raise script is still running (the text was copied, the cause helper is not written yet): the refresh runs again when the raise time is written
def reason_arrives_during_the_raise(order, mutate=None):
    s_ = order(aws())
    if mutate:
        mutate(s_)
    s_.set_state(RRS, "SUPERVISION_LOST")
    s_.set_state(RST, "PROTECTING")
    _orig = s_.call
    _fired = []

    def _hooked(service, entity_ids, data):
        _orig(service, entity_ids, data)
        if service == "input_text.set_value" and entity_ids == ["input_text.ecco_alert_keys"] and "RECOVERY_REQUIRED" in str(data.get("value")) and not _fired:
            _fired.append(1)
            s_.set(RRS, "OWNER_RESTORE")                 # the dongle's reason lands between the raise's keys write and its cause write
    s_.call = _hooked
    s_.set_state(REQ, "on")
    s_.advance(65)
    return s_, _fired, [str(c[3]) for c in pushes(s_, "critical")]


for _oname, _order in ORDERS:
    s, _fired, cp = reason_arrives_during_the_raise(_order)
    check(f"HF-2-R2 the reason lands while the raise is running ({_oname}): the alarm text is the owner words and every critical push after the raise carries them (one raise, still an ALARM)",
          _fired == [1] and s.state("input_text.ecco_alert_cause") == "ALR_RECOVERY_REQUIRED" and s.state("input_text.ecco_alert_text") == OWNER_TEXT and len(cp) >= 3 and all(OWNER_TEXT in x for x in cp[1:])
          and len(ev(s, "ALR_RECOVERY_REQUIRED", "RAISE")) == 1 and s.state("input_text.ecco_alert_level") == "ALARM", str([x[:60] for x in cp[:3]]))
    done(s)
s, _fired, cp = reason_arrives_during_the_raise(templates_first, without_raise_time_trigger)
check("HF-2-R2 negative control: without the trigger on the raise time the frozen old text is repeated for the whole episode (so the check above really tests the new trigger)",
      _fired == [1] and len(cp) >= 3 and all("Automation is blocked" in x for x in cp) and s.state("input_text.ecco_alert_text") == old_text("SUPERVISION_LOST"), str([x[:60] for x in cp[:3]]))
done(s)

# HF-1-R1, STATED LIMIT pinned by a test: an emergency breaks into an owner restore while the record still reads PROTECTING. F4 PENDING: today's text. F4 VERIFIED (state still PROTECTING): the three values are
# those of a normal owner restore after an old stop, so the owner words come back for the few seconds until the episode ends as PROTECTED (then today's text again, automation blocked)
for _oname, _order in ORDERS:
    s = _order(aws())
    s.set_state(RRS, "OWNER_RESTORE")
    s.set_state(F4S, "NONE")
    s.set_state(RST, "PROTECTING")
    s.set_state(REQ, "on")
    s.advance(0.5)
    _seen = [kind_of(s.state("input_text.ecco_alert_text"))]
    s.advance(31)
    s.set_state(F4S, "PENDING")
    s.advance(0.5)
    _seen.append(kind_of(s.state("input_text.ecco_alert_text")))
    s.advance(5)
    s.set_state(F4S, "VERIFIED")
    s.advance(0.5)
    _seen.append(kind_of(s.state("input_text.ecco_alert_text")))
    _limit_text = s.state("input_text.ecco_alert_text")
    s.advance(5)
    s.set_state(RST, "PROTECTED")
    s.advance(0.5)
    _seen.append(kind_of(s.state("input_text.ecco_alert_text")))
    check(f"HF-1-R1 stated limit ({_oname}): owner words, then today's text while F4 is pending, the owner words again while F4 reads VERIFIED in PROTECTING, then today's text at PROTECTED",
          _seen == ["owner", "old", "owner", "old"] and "If you did NOT ask for one, look at the inverter display now" in _limit_text and s.state("input_text.ecco_alert_level") == "ALARM"
          and len(ev(s, "ALR_RECOVERY_REQUIRED", "RAISE")) == 1, str(_seen))
    done(s)

for reason in ("SUPERVISION_LOST", "SAFETY_TRIP", "OPERATOR_APPLY", "BOOT_OPEN_OBLIGATION", "PLAN_LOST", "OWNER_STOP", "GRID_LOSS", "PROTECTION_DATA_UNTRUSTED", "OWNER_END_KEEP", "BREACH_AT_FLOOR",
               "HA_HAZARD", "NONE", "unknown", "unavailable", "", "owner_restore", "OWNER_RESTORED", "XOWNER_RESTORE", "OWNER_RESTORE ", "OWNER RESTORE", "SUPERVISION_LOST_" * 9):
    s = aw()
    s.set_state(RRS, reason)
    s.set_state(REQ, "on")
    s.set_state(RST, "PROTECTING")
    s.advance(0.5)
    got = ev(s, "ALR_RECOVERY_REQUIRED", "RAISE")
    check(f"reason {reason[:24]!r}: the alarm keeps today's text word for word and stays an ALARM", len(got) == 1 and got[0]["level"] == "ALARM" and got[0]["text"] == old_text(reason)
          and "you asked for" not in got[0]["text"], str(got[:1]))
    done(s)
# the dongle publishes the state BEFORE the reason: the alarm is raised at once with whatever reason is read then, and the condition's text follows the reason a moment later
s = aw()
s.set_state(RRS, "SUPERVISION_LOST")                 # the previous episode's reason is still showing
s.set_state(REQ, "on")
t_flip = s.t
s.set_state(RST, "PROTECTING")
s.advance(0.5)
got = ev(s, "ALR_RECOVERY_REQUIRED", "RAISE")
check("state before reason: the alarm is raised at once as an ALARM with the old reason's text (wrong wording for a moment, harmless: nothing is delayed or lowered)", len(got) == 1 and got[0]["level"] == "ALARM"
      and got[0]["text"] == old_text("SUPERVISION_LOST") and got[0]["t"] - t_flip <= 2, str(got[:1]))
s.set_state(RRS, "OWNER_RESTORE")                    # the reason arrives
check("state before reason: when the reason arrives there is still ONE raise (duplicate guard), the condition now carries the owner-restore text and is still an ALARM",
      len(ev(s, "ALR_RECOVERY_REQUIRED", "RAISE")) == 1 and s.states[RREQ_COND][1]["text"] == OWNER_TEXT and s.states[RREQ_COND][1]["level"] == "ALARM", str(s.states[RREQ_COND][1]))
s.run_script("ecco_alert_from_condition", {"entity": RREQ_COND, "mode": "REPEAT"})
s.advance(0.5)
rep_ev = ev(s, "ALR_RECOVERY_REQUIRED", "REPEAT")
check("state before reason: the next repeat of the alert carries the corrected text, as an ALARM", rep_ev and rep_ev[-1]["text"] == OWNER_TEXT and rep_ev[-1]["level"] == "ALARM", str(rep_ev[-1:]))
s.set_state(RRS, "SAFETY_TRIP")                      # and a different reason replaces it again
check("the condition follows the reason back to today's text for any other reason", s.states[RREQ_COND][1]["text"] == old_text("SAFETY_TRIP") and s.states[RREQ_COND][1]["level"] == "ALARM", str(s.states[RREQ_COND][1]))
done(s)
# a stale OWNER_RESTORE while a REAL protective event starts in PROTECTED: still an ALARM, still raised at once, today's text word for word (HF-1: PROTECTED never gets the owner words)
s = aw()
s.set_state(RRS, "OWNER_RESTORE")
s.set_state(REQ, "on")
s.set_state(RST, "PROTECTED")
got = ev(s, "ALR_RECOVERY_REQUIRED", "RAISE")
check("a stale OWNER_RESTORE with a real event in PROTECTED: raised at once as an ALARM with today's text (automation blocked)", len(got) == 1 and got[0]["level"] == "ALARM"
      and got[0]["text"] == old_text("OWNER_RESTORE"), str(got[:1]))
done(s)
# a stale OWNER_RESTORE with PROTECTING (the reason arrives late): the owner text still tells an owner who did NOT ask to look at the display
s = aw()
s.set_state(RRS, "OWNER_RESTORE")
s.set_state(REQ, "on")
s.set_state(RST, "PROTECTING")
got = ev(s, "ALR_RECOVERY_REQUIRED", "RAISE")
check("a stale OWNER_RESTORE with PROTECTING: raised at once as an ALARM and the text tells an owner who did not ask to look at the inverter display now", len(got) == 1 and got[0]["level"] == "ALARM"
      and "If you did NOT ask for one, look at the inverter display now" in got[0]["text"], str(got[:1]))
done(s)
# the owner-restore wording belongs to the RECOVERY REQUIRED alarm only: the hold, F4 and recovered alerts are untouched by it
s = aw()
s.set_state(RRS, "OWNER_RESTORE")
s.set_state(FAULT, "on")
check("the protective-hold CRITICAL is not reworded by an OWNER_RESTORE reason", s.states["binary_sensor.ecco_alert_cond_recovery_hold"][1]["level"] == "CRITICAL"
      and "you asked" not in s.states["binary_sensor.ecco_alert_cond_recovery_hold"][1]["text"], str(s.states["binary_sensor.ecco_alert_cond_recovery_hold"][1]))
done(s)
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

# the 11 kW import rule: above 11000 W for 10 s (20 Dec 2026, owner decision: the owner's 11 kW line; until then 10500 W). OWNER DECISION 21 Dec 2026: it raises a WARN, not an ALARM
# (one high-priority push, the persistent notice, no alarm channel, no hazard latch, no repeat); the pin of section 12 holds the level against a silent change
GP = "sensor.ecco_grid_power"
H1, H1B = "binary_sensor.ecco_alert_h1_import_high", "binary_sensor.ecco_alert_h1b_import_elevated"
s = aws()
s.set_state(GP, "11200")
s.advance(9)
check("import high: 9 s above 11 kW is not yet an alert", ev(s, "ALR_IMPORT_HIGH") == [] and pushes(s) == [])
s.advance(2)
got = ev(s, "ALR_IMPORT_HIGH", "RAISE")
check("import high: 10 s above 11 kW raises exactly ONE WARN (level WARN, not ALARM) with the approved text, producer HA_ECCO, source the 11 kW sensor",
      len(got) == 1 and got[0]["level"] == "WARN" and got[0]["producer"] == "HA_ECCO" and got[0]["source"] == H1 and got[0]["text"] == IMPORT_HIGH_TEXT and W.text_problems(got[0]["text"]) == [], str(got[:1]))
p = pushes(s)
check("import high: ONE high-priority push (time-sensitive, tag ecco_alert_info, titled ECCO IMPORT_HIGH), NOT the alarm channel, not critical, no ACK action; the persistent notice is posted and the key is listed",
      len(p) == 1 and not pushes(s, "critical") and p[0][3]["data"].get("push", {}).get("interruption-level") == "time-sensitive" and p[0][3]["data"].get("tag") == "ecco_alert_info"
      and "channel" not in p[0][3]["data"] and "actions" not in p[0][3]["data"] and p[0][3]["title"] == "ECCO IMPORT_HIGH" and p[0][3]["message"] == IMPORT_HIGH_TEXT
      and notice(s, "ALR_IMPORT_HIGH") is not None and s.state("input_text.ecco_alert_keys").split(";") == ["IMPORT_HIGH"], str(p[:1]))
check("import high: no hazard latch (no latch of any family), the alert-active summary stays off, no escalation loop (no event from it), no alarm cause recorded",
      latches(s) == {"deadman": "off", "hazard": "off", "supervisor": "off", "recovery": "off"} and s.state("binary_sensor.ecco_alert_active") == "off"
      and len(ev(s, "ALR_IMPORT_HIGH", loop=True)) == 1 and s.state("input_text.ecco_alert_cause") == "" and s.state("input_text.ecco_alert_level") != "ALARM", str(latches(s)))
s.advance(600)                                                           # ten more minutes above 11 kW: the 5 minute marks pass twice
check("import high: no repeat while it holds (ten more minutes above 11 kW: no REPEAT event, no second push, nothing critical, no escalation event, still no latch)",
      ev(s, "ALR_IMPORT_HIGH", "REPEAT") == [] and len(ev(s, "ALR_IMPORT_HIGH", loop=True)) == 1 and len(pushes(s)) == 1 and not pushes(s, "critical") and latches(s)["hazard"] == "off"
      and s.state(H1) == "on", f"{len(ev(s, 'ALR_IMPORT_HIGH', loop=True))} {len(pushes(s))}")
s.set_state(GP, "500")
s.advance(11)
got = ev(s, "ALR_IMPORT_HIGH", "CLEAR")
check("import high: back below for 10 s clears it: ONE CLEAR event (level WARN), the notice dismissed, the key forgotten, still no latch",
      len(got) == 1 and got[0]["level"] == "WARN" and notice(s, "ALR_IMPORT_HIGH") is None and s.state("input_text.ecco_alert_keys") == "" and latches(s)["hazard"] == "off", str(got[:1]))
done(s)
s = aw()
s.set_state(GP, "11200")
s.advance(11)
check("import high: the same holds in the first minute after a start (10 s above 11 kW raises the WARN, no latch, no critical push)",
      len(ev(s, "ALR_IMPORT_HIGH", "RAISE")) == 1 and latches(s)["hazard"] == "off" and not pushes(s, "critical"))
done(s)
s = aw()
s.set_state(GP, "11000")
s.advance(60)
check("import high: exactly 11000 W is not above the threshold", ev(s, "ALR_IMPORT_HIGH") == [])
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
# the old 10.5 kW rule is gone: the owner's normal night charge (about 9 kW plus the house, peaks of 10.5 to 10.7 kW) never raises the 11 kW rule, however long a peak is held
s = aws()
s.set_state(GP, "10700")
s.advance(30 * 60)
check("import high: 10.7 kW held for 30 minutes (the inverter's night charge plus a house peak) never raises the 11 kW rule: no ALR_IMPORT_HIGH event, no latch, no critical push, the 11 kW sensor stays off",
      ev(s, "ALR_IMPORT_HIGH") == [] and latches(s) == {"deadman": "off", "hazard": "off", "supervisor": "off", "recovery": "off"} and not pushes(s, "critical") and s.state(H1) == "off", str(latches(s)))
done(s)

# the import WARN (ALR_IMPORT_ELEVATED): above 10500 W for a continuous two minutes; WARN level, high-priority push, no latch, no alarm channel, not session-gated
s = aws()
s.set_state("input_boolean.ecco_commissioning_session", "off")        # not session-gated
s.set_state(GP, "10600")
s.advance(100)
check("import elevated: 100 s above 10.5 kW raises nothing (no event, no push, no key, the sensor is off)", ev(s, "ALR_IMPORT_ELEVATED") == [] and not pushes(s) and s.state("input_text.ecco_alert_keys") == "" and s.state(H1B) == "off",
      f"{ev(s, 'ALR_IMPORT_ELEVATED')[:1]} {len(pushes(s))}")
s.advance(19)
check("import elevated: 119 s is still not yet an alert", ev(s, "ALR_IMPORT_ELEVATED") == [] and not pushes(s))
s.advance(3)
got = ev(s, "ALR_IMPORT_ELEVATED", "RAISE")
check("import elevated: 122 s above 10.5 kW raises exactly ONE WARN with the approved text", len(got) == 1 and got[0]["level"] == "WARN" and got[0]["producer"] == "HA_ECCO" and got[0]["source"] == H1B
      and got[0]["text"] == "Grid import has stayed above 10.5 kW for two minutes. This is inside ECCO's 11 kW limit. If you can, switch off a large load." and W.text_problems(got[0]["text"]) == [], str(got[:1]))
p = pushes(s)
check("import elevated: one high-priority push (time-sensitive, tag ecco_alert_info), NOT the alarm channel and not critical; the persistent notice is posted",
      len(p) == 1 and not pushes(s, "critical") and p[0][3]["data"].get("push", {}).get("interruption-level") == "time-sensitive" and p[0][3]["data"].get("tag") == "ecco_alert_info"
      and "channel" not in p[0][3]["data"] and p[0][3]["title"] == "ECCO IMPORT_ELEVATED" and notice(s, "ALR_IMPORT_ELEVATED") is not None, str(p[:1]))
check("import elevated: no latch, no 11 kW event, the alert-active summary stays off, the key is listed, the 11 kW sensor is off",
      latches(s) == {"deadman": "off", "hazard": "off", "supervisor": "off", "recovery": "off"} and ev(s, "ALR_IMPORT_HIGH") == [] and s.state("binary_sensor.ecco_alert_active") == "off"
      and s.state("input_text.ecco_alert_keys").split(";") == ["IMPORT_ELEVATED"] and s.state(H1) == "off" and s.state("input_text.ecco_alert_cause") == "", s.state("input_text.ecco_alert_keys"))
# the 5 minute repeat of every WARN: the repeat automation lists the new sensor, the WARN repeats at every 5 minute mark while it holds (the clock reads the minute marks 300, 600 ...)
rep = {a["id"]: a for a in DOCS["ecco_alerts"]["automation"]}["ecco_alert_warn_repeat"]
check("import elevated: the sensor needs a continuous two minutes (delay_on 2 min) and clears after 30 s (delay_off: not longer, a delayed template sensor is restored across a restart and its clear delay must run out before the 60 s start-up resync)",
      tpl["ecco_alert_h1b_import_elevated"].get("delay_on") == "00:02:00" and tpl["ecco_alert_h1b_import_elevated"].get("delay_off") == "00:00:30" and tpl["ecco_alert_h1_import_high"].get("delay_on") == "00:00:10")
check("import elevated: the WARN repeat automation names the sensor", "binary_sensor.ecco_alert_h1b_import_elevated" in str(rep["actions"]) and "binary_sensor.ecco_alert_cond_deadman_pre" in str(rep["actions"]))
base_r = len(ev(s, "ALR_IMPORT_ELEVATED", "REPEAT"))
base_p = len(pushes(s))
s.advance(130)                                                          # past t = 300 s
n1 = len(ev(s, "ALR_IMPORT_ELEVATED", "REPEAT")) - base_r
s.advance(300)                                                          # past t = 600 s
n2 = len(ev(s, "ALR_IMPORT_ELEVATED", "REPEAT")) - base_r
check("import elevated: repeats once at each 5 minute mark while the import stays above 10.5 kW (one push each, high priority, never critical)", n1 == 1 and n2 == 2 and len(pushes(s)) - base_p == 2 and not pushes(s, "critical"), f"{n1} {n2} {len(pushes(s)) - base_p}")
s.set_state(GP, "9800")
s.advance(29)
check("import elevated: back at 9.8 kW it does not clear for 30 s (so a reading that hovers around the line does not clear and raise at every dip)", len(ev(s, "ALR_IMPORT_ELEVATED", "CLEAR")) == 0 and notice(s, "ALR_IMPORT_ELEVATED") is not None)
s.advance(3)
check("import elevated: 30 s below the line clears it: a CLEAR event, the notice dismissed, the key forgotten, still no latch", len(ev(s, "ALR_IMPORT_ELEVATED", "CLEAR")) == 1 and notice(s, "ALR_IMPORT_ELEVATED") is None
      and s.state("input_text.ecco_alert_keys") == "" and latches(s)["hazard"] == "off")
n_rep = len(ev(s, "ALR_IMPORT_ELEVATED", "REPEAT"))
s.advance(620)
check("import elevated: and it stops repeating once it has cleared", len(ev(s, "ALR_IMPORT_ELEVATED", "REPEAT")) == n_rep)
done(s)
s = aws()
s.set_state(GP, "10500")
s.advance(600)
check("import elevated: exactly 10500 W is not above the threshold", ev(s, "ALR_IMPORT_ELEVATED") == [] and not pushes(s))
s.set_state(GP, "10600")
s.advance(100)
s.set_state(GP, "10400")
s.advance(2)
s.set_state(GP, "10600")
s.advance(100)
check("import elevated: a dip below the line restarts the two minutes (100 s + a 2 s dip + 100 s is not a continuous two minutes)", ev(s, "ALR_IMPORT_ELEVATED") == [] and s.state(H1B) == "off")
s.advance(30)
check("import elevated: and 130 s after the dip it raises", len(ev(s, "ALR_IMPORT_ELEVATED", "RAISE")) == 1)
done(s)
# the owner's real night (measured 20 Dec 2026): 9.8 kW with fridge, kettle and oven peaks of 10697, 10660, 10651, 10672 and 10521 W, each well under two minutes
s = aws()
for peak in (10697, 10660, 10651, 10672, 10521):
    s.set_state(GP, "9800")
    s.advance(45)
    s.set_state(GP, str(peak))
    s.advance(100)
s.set_state(GP, "9800")
s.advance(400)
check("the owner's real night (five peaks of 10.5 to 10.7 kW, each 100 s, between stretches at 9.8 kW): nothing at all (no event, no push, no key, no latch, both sensors off)",
      ev(s) == [] and not pushes(s) and s.state("input_text.ecco_alert_keys") == "" and latches(s) == {"deadman": "off", "hazard": "off", "supervisor": "off", "recovery": "off"}
      and s.state(H1) == "off" and s.state(H1B) == "off", f"{[(e['key'], e['event']) for e in ev(s)][:3]}")
done(s)
for bad_val in ("unavailable", "unknown", "", "none"):
    s = aws()
    s.set_state(GP, bad_val)
    s.advance(600)
    check(f"import: grid power reading {bad_val!r} raises nothing (it reads 0 W, as before)", ev(s, "ALR_IMPORT_ELEVATED") == [] and ev(s, "ALR_IMPORT_HIGH") == [] and not pushes(s) and s.state(H1) == "off" and s.state(H1B) == "off")
    done(s)
# the 10.5 kW WARN stays quiet while the 11 kW sensor is on: it is never raised on top of a running 11 kW WARN (both are WARNs since 21 Dec 2026; the 11 kW one already covers it and clears the 10.5 kW one 30 s later)
s = aws()
s.set_state(GP, "10600")
s.advance(100)                              # t = 165 s (the world starts at 65 s): the 10.5 kW WARN's two minutes would be complete at t = 185 s
s.set_state(GP, "11200")                    # the 11 kW sensor turns on at t = 175 s, before that: the 10.5 kW condition turns false and its count is dropped
s.advance(30)
check("import: a 10.6 kW stretch that becomes 11.2 kW raises the 11 kW WARN (no latch) and never the 10.5 kW WARN (its condition needs the 11 kW sensor off)",
      len(ev(s, "ALR_IMPORT_HIGH", "RAISE")) == 1 and ev(s, "ALR_IMPORT_ELEVATED") == [] and s.state(H1) == "on" and s.state(H1B) == "off" and latches(s)["hazard"] == "off", f"{[e['key'] for e in ev(s)]}")
done(s)
s = aws()
s.set_state(GP, "10600")
s.advance(125)                              # t = 190: the 10.5 kW WARN is raised
s.set_state(GP, "11200")                    # t = 190 s: the 11 kW sensor turns on at t = 200 s and the 10.5 kW WARN's 30 s clear delay then runs out at t = 230 s
s.advance(20)
check("import: the 11 kW WARN and an open 10.5 kW WARN: the 11 kW WARN is raised on its own", len(ev(s, "ALR_IMPORT_HIGH", "RAISE")) == 1 and len(ev(s, "ALR_IMPORT_ELEVATED", "RAISE")) == 1)
s.advance(70)
check("import: the open 10.5 kW WARN is cleared 30 s after the 11 kW sensor turns on (its notice is dismissed), the 11 kW WARN and its notice stay, and no latch was ever set",
      len(ev(s, "ALR_IMPORT_ELEVATED", "CLEAR")) == 1 and notice(s, "ALR_IMPORT_ELEVATED") is None and notice(s, "ALR_IMPORT_HIGH") is not None and latches(s)["hazard"] == "off" and not pushes(s, "critical"))
done(s)
s = aws()
s.set_state(GP, "10600")
s.advance(125)                              # t = 190: the 10.5 kW WARN raised
s.advance(95)                               # t = 285 s
s.set_state(GP, "11200")                    # the 11 kW sensor turns on at t = 295 s: the 10.5 kW WARN is still on (its 30 s clear delay is running until t = 325 s) when the 300 s mark repeats the WARNs
s.advance(25)
check("import: the 5 minute repeat does not repeat the 10.5 kW WARN on top of a running 11 kW WARN, and the 11 kW WARN has no repeat of its own",
      ev(s, "ALR_IMPORT_ELEVATED", "REPEAT") == [] and ev(s, "ALR_IMPORT_HIGH", "REPEAT") == [] and s.state(H1) == "on" and len(ev(s, "ALR_IMPORT_HIGH", "RAISE")) == 1,
      f"{s.state(H1)} {s.state(H1B)} {len(ev(s, 'ALR_IMPORT_ELEVATED', 'REPEAT'))}")
done(s)
s = aws()
s.set_state(GP, "11200")
s.advance(30)
s.set_state(GP, "10700")
s.advance(30)
check("import: after the 11 kW WARN the import at 10.7 kW does not raise the 10.5 kW WARN at once (the two minutes count from the 11 kW sensor's turning off)", ev(s, "ALR_IMPORT_ELEVATED") == [] and len(ev(s, "ALR_IMPORT_HIGH", "CLEAR")) == 1)
s.advance(100)
check("import: and a further two minutes at 10.7 kW raise it (a WARN; nothing was latched by either)", len(ev(s, "ALR_IMPORT_ELEVATED", "RAISE")) == 1 and latches(s)["hazard"] == "off")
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
        ("notify.mobile_app_OWNER_PHONE", "persistent_notification.create", "persistent_notification.dismiss", "input_text.set_value", "input_boolean.turn_on", "input_boolean.turn_off",
         "input_datetime.set_datetime", SAVE)])      # input_boolean.turn_off: the start-up resync clears the drill label (HA-01); SAVE: the latch-persist automation (H2-RS-01)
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
s.set_state(REQ, "on")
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
for ent, val, why in ((F4S, "UNCONFIRMED", "F4 not confirmed"), (FAULT, "on", "an unresolved recovery fault"), (GP, "11500", "import above 11 kW"),
                      ("binary_sensor.ecco_gentle_alert_monitor_blind", "on", "a dongle flag")):
    s = aw()
    s.run_script("ecco_alert_raise", {"key": "ALR_TEST", "level": "CRITICAL", "text": "t"})
    s.set_state(ent, val)
    s.advance(15)
    s.run_script("ecco_alert_reset", {"verified_at_display": True})
    check(f"the reset is REFUSED while {why} holds", latches(s)["hazard"] == "on")
    done(s)
# 20 Dec 2026: 10.8 kW is no longer a reason to refuse the reset (the 11 kW sensor is the one that blocks it); the 10.5 kW WARN does not block it either, and the reset clears its key and notice like the others
s = aws()
s.run_script("ecco_alert_raise", {"key": "ALR_TEST", "level": "CRITICAL", "text": "t"})
s.set_state(GP, "10800")
s.advance(130)
check("reset: with 10.8 kW the WARN is open (the 11 kW sensor is off) and a hazard latch is set", s.state(H1) == "off" and s.state(H1B) == "on" and notice(s, "ALR_IMPORT_ELEVATED") is not None and latches(s)["hazard"] == "on")
s.run_script("ecco_alert_reset", {"verified_at_display": True})
check("reset: an open import WARN does NOT block the reset: the latch is cleared, the key list is emptied and the WARN's notice is dismissed", latches(s)["hazard"] == "off" and s.state("input_text.ecco_alert_keys") == ""
      and notice(s, "ALR_IMPORT_ELEVATED") is None and s.state(H1B) == "on")
s.advance(310)
check("reset: the WARN still holds, so its own 5 minute repeat lists it again (an unlisted key comes back as a RAISE event, as for every key) and posts its notice (no latch is set again)", len(ev(s, "ALR_IMPORT_ELEVATED", "RAISE")) == 2 and "IMPORT_ELEVATED" in s.state("input_text.ecco_alert_keys").split(";")
      and notice(s, "ALR_IMPORT_ELEVATED") is not None and latches(s)["hazard"] == "off")
done(s)
# 21 Dec 2026: the 11 kW rule is a WARN and sets no latch of its own, but its sensor still blocks the reset (the gate is unchanged: the owner has not asked to loosen it); the latch of ANOTHER alert stays
s = aws()
s.run_script("ecco_alert_raise", {"key": "ALR_TEST", "level": "CRITICAL", "text": "t"})
s.set_state(GP, "11500")
s.advance(15)
check("reset: with 11.5 kW the 11 kW WARN is open and the only latch is the other alert's (the WARN sets none)", s.state(H1) == "on" and notice(s, "ALR_IMPORT_HIGH") is not None and latches(s)["hazard"] == "on" and len(ev(s, "ALR_IMPORT_HIGH", "RAISE")) == 1)
s.run_script("ecco_alert_reset", {"verified_at_display": True})
check("reset: while the 11 kW sensor is on the reset is still REFUSED and the other alert's latch stays (the old gate, unchanged by the WARN decision)", s.state(H1) == "on" and latches(s)["hazard"] == "on")
s.set_state(GP, "500")
s.advance(15)
s.run_script("ecco_alert_reset", {"verified_at_display": True})
check("reset: once the 11 kW sensor is off the same reset is accepted: the latch is cleared", s.state(H1) == "off" and latches(s)["hazard"] == "off" and s.state("input_text.ecco_alert_keys") == "")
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
DREC = "input_boolean.ecco_alert_drill_recorded"          # HA-02: the marker, not the date-and-time default, says whether a drill pass was ever recorded
s = aw()
check("never drilled: the path is not ready (whatever the date-and-time default reads)", s.state(PATH) == "off" and s.state(DREC) == "off")
s.run_script("ecco_alert_drill_inject", {})
s.advance(0.5)
check("the drill raises ALR_DRILL through the real chain: DRILL event, drill flag, [DRILL] title, critical push", ev(s, "ALR_DRILL")[0]["event"] == "DRILL" and ev(s, "ALR_DRILL")[0]["drill"] is True
        and pushes(s, "critical") and pushes(s, "critical")[0][3]["title"].startswith("[DRILL] "), str(ev(s, "ALR_DRILL")[:1]))
check("M1 (inject to raised) is written and is small", float(s.state("input_number.ecco_drill_m1_s")) <= 2.0, s.state("input_number.ecco_drill_m1_s"))
s.run_script("ecco_alert_drill_pass", {})
check("pass without an acknowledgement is NOT recorded", s.state(DREC) == "off" and "NOT PASSED" in s.notifications["ecco_alert_drill_result"]["title"])
s.advance(12)
s.fire_event("mobile_app_notification_action", {"action": "ECCO_ACK"})
s.advance(1)
check("M2 (raised to acknowledged) is written", 10 <= float(s.state("input_number.ecco_drill_m2_s")) <= 14, s.state("input_number.ecco_drill_m2_s"))
s.advance(100)
check("a drill repeats only 3 times", len(pushes(s, "critical")) <= 3, str(len(pushes(s, "critical"))))
s.run_script("ecco_alert_drill_pass", {})
check("pass inside M1 30 s and M2 20 s records the time and the marker", s.state(DREC) == "on" and s.state(PASSED) == W.S.local_str(s.t) and not s.state(PASSED).endswith(" 00:00:00")
      and "PASS" in s.notifications["ecco_alert_drill_result"]["title"], s.state(PASSED))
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

# ramp23 (ha-fixes): the drill record is valid for 30 days and unattended Gentle stops the moment it expires; from day 23 a WARN says so (the INFO reminder at day 30 is unchanged)
EXPC = "binary_sensor.ecco_alert_cond_drill_expiring"
for days, want in ((0, False), (10, False), (22, False), (22.9, False), (23, True), (24, True), (26.5, True), (29, True), (29.9, True), (30, False), (31, False), (60, False)):
    s = aws()
    s.set(DREC, "on")
    s.set_state(PASSED, W.S.local_str(s.t - days * 86400))
    s.advance(65)
    got = ev(s, "ALR_DRILL_EXPIRING", "RAISE")
    stale = ev(s, "ALR_DRILL_STALE", "RAISE")
    if want:
        check(f"drill {days} days old: ONE WARN (one high-priority push, a persistent notice, no latch), the path still ready, and it says the age, the 30 day limit and what to do",
              len(got) == 1 and got[0]["level"] == "WARN" and W.text_problems(got[0]["text"]) == [] and f"{int(days)} days old" in got[0]["text"] and "expires at 30 days" in got[0]["text"]
              and "Run the alert drill again" in got[0]["text"] and notice(s, "ALR_DRILL_EXPIRING") is not None and len(pushes(s)) == 1
              and not pushes(s, "critical") and latches(s) == {"deadman": "off", "hazard": "off", "supervisor": "off", "recovery": "off"} and s.state(PATH) == "on" and stale == [], str(got[:1]))
    else:
        check(f"drill {days} days old: no drill WARN" + (" (the INFO reminder takes over from day 30)" if days >= 30 else ""), got == [] and (len(stale) >= 1 if days >= 30 else stale == []), str((got[:1], stale[:1])))
    done(s)
for label, setup in (("a drill never recorded (the marker is off) however old the time reads", lambda s: (s.set(DREC, "off"), s.set_state(PASSED, W.S.local_str(s.t - 25 * 86400)))),
                     ("a drill time in the future (a clock error)", lambda s: (s.set(DREC, "on"), s.set_state(PASSED, W.S.local_str(s.t + 25 * 86400)))),
                     ("the drill time unreadable", lambda s: (s.set(DREC, "on"), s.set_state(PASSED, "unknown")))):
    s = aws()
    setup(s)
    s.advance(65)
    check(f"{label}: no drill WARN", ev(s, "ALR_DRILL_EXPIRING", "RAISE") == [], str(ev(s, "ALR_DRILL_EXPIRING", "RAISE")[:1]))
    done(s)
s = aws()
s.set(DREC, "on")
s.set_state(PASSED, W.S.local_str(s.t - 24 * 86400))
s.advance(65)
check("drill day 24: the WARN is listed, then running the drill again (a fresh record) clears it and dismisses its notice", len(ev(s, "ALR_DRILL_EXPIRING", "RAISE")) == 1 and notice(s, "ALR_DRILL_EXPIRING") is not None)
s.set_state(PASSED, W.S.local_str(s.t))
s.advance(65)
check("drill day 24 then a fresh drill: a CLEAR event, the notice is gone, the path is ready", len(ev(s, "ALR_DRILL_EXPIRING", "CLEAR")) == 1 and notice(s, "ALR_DRILL_EXPIRING") is None and s.state(PATH) == "on")
done(s)
s = aws()
s.set(DREC, "on")
s.set_state(PASSED, W.S.local_str(s.t - 29.5 * 86400))
s.advance(65)
check("drill day 29.5: the WARN is up and the INFO reminder is not", len(ev(s, "ALR_DRILL_EXPIRING", "RAISE")) == 1 and ev(s, "ALR_DRILL_STALE", "RAISE") == [])
s.advance(86400)                                   # the drill record passes day 30
check("and one day later the WARN clears and the INFO reminder is raised (its level is unchanged), the path is not ready", len(ev(s, "ALR_DRILL_EXPIRING", "CLEAR")) == 1 and len(ev(s, "ALR_DRILL_STALE", "RAISE")) >= 1
      and ev(s, "ALR_DRILL_STALE", "RAISE")[-1]["level"] == "INFO" and s.state(PATH) == "off", str((len(ev(s, "ALR_DRILL_EXPIRING", "CLEAR")), s.state(PATH))))
done(s)
s = aw()
s.run_script("ecco_alert_drill_inject", {})
s.advance(25)
s.fire_event("mobile_app_notification_action", {"action": "ECCO_ACK"})
s.advance(1)
s.run_script("ecco_alert_drill_pass", {})
check("pass is refused when M2 is 25 s (limit 20 s)", s.state(DREC) == "off")
s.set_state(PASSED, W.S.local_str(s.t + 3 * 86400))
check("a drill time in the future (a clock error) never counts as a pass", s.state(PATH) == "off")
done(s)
s = aw()
s.run_script("ecco_alert_drill_pass", {})
check("pass with no drill under way is refused", s.state(DREC) == "off")
done(s)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [7] runner
T.section("7 the runner dead-man, the receiver and the session")
# RN-01 (review RC d61ffb4): the receiver accepts EXACTLY the ecco_hb/1 and ecco_alert/1 bodies of contract 7.6 and 7.2 (the tables of INTERFACES.md section 1, agreed with the
# runner lane, whose own suite validates the bodies it emits against a copy of the same tables); the old A3 bridge envelope (v, kind, bseq, bnonce) and the old runner
# envelope (type, hb, line) are rejected. The bodies below are written here from the TABLES, not from the receiver.
WH = "ecco_alert_webhook_id"
SES = "input_boolean.ecco_commissioning_session"
SD, BD = "timer.ecco_supervisor_deadman", "timer.ecco_bridge_deadman"
HBINFO = "input_text.ecco_supervisor_heartbeat_info"
COMPACT = _re0.compile(r"^hb1\|r=[0-9a-f]{12}\|n=[0-9]+\|st=[A-Z_]{1,20}\|c=[10U]\|s=[KLSBE]\|a=[0-9]{0,6}\|v=[A-Za-z0-9.]{1,12}\|k=[0-9a-f]{8}\|p=[01]\|t=[0-9]{10}$")


def hb(s, run="aaaaaaaaaaaa", seq=1, state="RUNNING", charge="OFF", **over):
    m = {"schema": "ecco_hb/1", "run_id": run, "seq": seq, "t_wall": float(s.t), "producer": "SUPERVISOR", "state": state, "charge_state": charge, "source_health": "OK",
         "supervisor_health": "OK", "interval_s": 10.0, "version": "WP3.P04", "seal_root": "ab" * 32, "pinned": True}
    m.update(over)
    return m


def alarm(s, key="R230_185_WHILE_GRID_CHARGING", level="CRITICAL", event="RAISE", text="Register 230 reads 185 A while a Grid slot charges.", **over):
    m = {"schema": "ecco_alert/1", "alert_id": "0123456789ab", "key": key, "event": event, "level": level, "t": float(s.t), "text": text, "age_s": 0.0, "escalation": 0,
         "producer": "SUPERVISOR", "drill": False, "run_id": "aaaaaaaaaaaa"}
    m.update(over)
    return m


def compact_of(rec):
    """The compact line of contract 7.6 built independently from a heartbeat record (the receiver must store exactly this)."""
    age = rec.get("source_age_s")
    return "hb1|r=%s|n=%d|st=%s|c=%s|s=%s|a=%s|v=%s|k=%s|p=%d|t=%010d" % (rec["run_id"], rec["seq"], rec["state"], {"ON": "1", "OFF": "0", "UNKNOWN": "U"}[rec["charge_state"]],
        {"OK": "K", "LATE": "L", "STALE": "S", "BLIND": "B", "ERROR": "E"}[rec["source_health"]], "" if age is None else str(int(min(age, 999999))), rec["version"],
        rec["seal_root"][:8] if rec["seal_root"] else "00000000", 1 if rec["pinned"] else 0, int(rec["t_wall"]))


def timer_starts(s):
    return len([c for c in s.service_log if c[1] == "timer.start"])


def keepalive(s, seconds):
    """The bridge side stays alive while the runner is silent: a well-formed INFO alarm record is a sign of life (it restarts the bridge timer only)."""
    for i in range(int(seconds // 5)):
        s.advance(5)
        s.webhook(WH, alarm(s, key="KEEPALIVE", level="INFO", event="REPEAT", text="alive"))
        s.settle()


s = aws()
s.set_state(SES, "on")
check("the session turns both dead-man timers on with the 60 s first-heartbeat grace", s.state(SD) == "active" and s.state(BD) == "active"
        and len([c for c in s.service_log if c[1] == "timer.start" and c[3].get("duration") == "00:01:00"]) == 2)
s.advance(10)
r1 = hb(s, seq=1)
s.webhook(WH, r1)
s.settle()
check("an accepted heartbeat restarts both timers (25 s and 30 s) and stores the compact line of contract 7.6, derived from the record",
      s.state(HBINFO) == compact_of(r1) and COMPACT.match(s.state(HBINFO)) is not None and len(s.state(HBINFO)) <= 200
      and [c[3].get("duration") for c in s.service_log if c[1] == "timer.start"][-2:] == ["00:00:30", "00:00:25"], f"{s.state(HBINFO)} {[c[3] for c in s.service_log if c[1] == 'timer.start'][-2:]}")
check("and stamps the two receive times with Home Assistant's own clock", s.state("input_datetime.ecco_supervisor_heartbeat") == W.S.local_str(s.t) and s.state("input_datetime.ecco_bridge_heartbeat") == W.S.local_str(s.t))
n = timer_starts(s)
s.webhook(WH, hb(s, seq=1))
s.settle()
check("a replay (same run, same seq) is ignored: no timer restart", timer_starts(s) == n)
s.webhook(WH, hb(s, seq=0))
s.settle()
check("an older sequence is ignored", timer_starts(s) == n)
s.webhook(WH, hb(s, seq=2))
s.settle()
check("an advancing heartbeat is accepted", timer_starts(s) == n + 2 and s.state(HBINFO).split("|")[2] == "n=2", s.state(HBINFO))
s.webhook(WH, hb(s, run="bbbbbbbbbbbb", seq=1, t_wall=float(s.t - 3600)))
s.settle()
check("a heartbeat of a NEW run stamped an hour ago (a replay of an old run) is rejected", timer_starts(s) == n + 2 and s.state(HBINFO).split("|")[1] == "r=aaaaaaaaaaaa")
s.webhook(WH, hb(s, run="bbbbbbbbbbbb", seq=1))
s.settle()
check("a heartbeat of a new run stamped now is accepted and is news (a quiet info push)", timer_starts(s) == n + 4 and s.state(HBINFO).split("|")[1] == "r=bbbbbbbbbbbb"
      and any(c[3].get("title", "").startswith("ECCO: new runner run") for c in pushes(s)))
s.webhook(WH, hb(s, run="bbbbbbbbbbbb", seq=2, state="DONE"))
s.settle()
check("a record whose state is DONE starts the 120 s rest timer", [c[3].get("duration") for c in s.service_log if c[1] == "timer.start"][-1] == "00:02:00")
rec_opt = hb(s, run="bbbbbbbbbbbb", seq=3, source_age_s=4, hazards_live=0, session_active=True, evidence_head="01234567", seal_root=None, charge_state="UNKNOWN", source_health="LATE")
s.webhook(WH, rec_opt)
s.settle()
check("every optional key of the schema is accepted, a null seal root reads 00000000 and UNKNOWN charge reads U", s.state(HBINFO) == compact_of(rec_opt) and "|k=00000000|" in s.state(HBINFO) and "|c=U|" in s.state(HBINFO), s.state(HBINFO))
for i in range(3):
    s.advance(10)
    s.webhook(WH, hb(s, run="bbbbbbbbbbbb", seq=4 + i))
    s.settle()
check("heartbeats every 10 s keep both dead-men quiet", ev(s, "ALR_SUPERVISOR_LOST") == [] and ev(s, "ALR_BRIDGE_LOST") == [])
# every other body changes NOTHING at all
good = hb(s, run="bbbbbbbbbbbb", seq=20)
BAD = {"the old runner envelope (type, hb, line)": {"type": "ecco_hb", "hb": good, "line": compact_of(good)},
       "the A3 bridge envelope (v, kind, bseq, bnonce)": {"v": 1, "kind": "hb", "run": "bbbbbbbbbbbb", "seq": 20, "state": "RUN", "charge": 0, "snap_age": 1, "root": "abcd1234", "bseq": 5, "bnonce": "n1"},
       "an empty body": {}, "a body with the compact line added (unknown key)": dict(good, line=compact_of(good)), "an unknown extra key": dict(good, extra=1),
       "a wrong schema version": dict(good, schema="ecco_hb/2"), "a seq as text": dict(good, seq="20"), "a fractional seq": dict(good, seq=20.5), "a negative seq": dict(good, seq=-1),
       "a boolean seq": dict(good, seq=True), "a run id in upper case": dict(good, run_id="BBBBBBBBBBBB"), "a short run id": dict(good, run_id="bbbbbbbbbbb"),
       "a lower-case state": dict(good, state="running"), "a state of 21 characters": dict(good, state="A" * 21), "an unknown charge_state": dict(good, charge_state="on"),
       "an unknown source_health": dict(good, source_health="FINE"), "an unknown supervisor_health": dict(good, supervisor_health="X"), "interval 0": dict(good, interval_s=0),
       "interval as text": dict(good, interval_s="10"), "a 13 character version": dict(good, version="V" * 13), "a version with a dash": dict(good, version="WP3-P04"),
       "a short seal root": dict(good, seal_root="ab" * 31), "pinned as text": dict(good, pinned="yes"), "t_wall as text": dict(good, t_wall="now"), "an unknown producer": dict(good, producer="HUMAN"),
       "a negative source age": dict(good, source_age_s=-1), "hazards_live as text": dict(good, hazards_live="0"), "a short evidence head": dict(good, evidence_head="0123456")}
for k in ("schema", "run_id", "seq", "t_wall", "producer", "state", "charge_state", "source_health", "supervisor_health", "interval_s", "version", "seal_root", "pinned"):
    BAD[f"a body without {k}"] = {kk: v for kk, v in good.items() if kk != k}
ok_all = True
for name, body in BAD.items():
    n0, i0, e0 = timer_starts(s), s.state(HBINFO), len(s.events)
    s.webhook(WH, body)
    s.settle()
    same = timer_starts(s) == n0 and s.state(HBINFO) == i0 and len([e for e in s.events[e0:] if e[1] == "ecco_alert"]) == 0
    if not same:
        ok_all = False
        check(f"rejected: {name}", False)
check(f"{len(BAD)} bodies that are not the contract's heartbeat (wrong envelope, unknown key, wrong type, pattern or range, a missing required key) change nothing", ok_all)
# the alarm relay
s.webhook(WH, alarm(s))
s.advance(1)
got = ev(s, "ALR_SUPERVISOR_ALARM")
check("a relayed CRITICAL alarm of the runner raises ALR_SUPERVISOR_ALARM at its level, with the runner's text, even without a session",
        got and got[0]["level"] == "CRITICAL" and "Register 230" in got[0]["text"] and latches(s)["supervisor"] == "on" and got[0]["producer"] == "SUPERVISOR", str(got[:1]))
for name, body in (("an INFO", alarm(s, level="INFO")), ("a WARN", alarm(s, level="WARN")), ("a CLEAR", alarm(s, event="CLEAR")), ("a REPEAT", alarm(s, event="REPEAT")),
                   ("a drill", alarm(s, drill=True)), ("a DRILL event", alarm(s, event="DRILL", drill=True))):
    n_a = len(ev(s, "ALR_SUPERVISOR_ALARM"))
    n_t = timer_starts(s)
    s.webhook(WH, body)
    s.advance(1)
    check(f"{name} alarm record is a sign of life of the bridge only: nothing is raised and the supervisor timer is not restarted", len(ev(s, "ALR_SUPERVISOR_ALARM")) == n_a and timer_starts(s) == n_t + 1, f"{timer_starts(s) - n_t}")
BADA = {"an unknown key": dict(alarm(s), x=1), "no schema": {k: v for k, v in alarm(s).items() if k != "schema"}, "a wrong schema": dict(alarm(s), schema="ecco_alert/2"),
        "the old relay shape (type, producer, key, level, event, t, text)": {"type": "ecco_alert", "producer": "SUPERVISOR", "key": "ABORT", "level": "CRITICAL", "event": "RAISE", "t": 1.0, "text": "x"},
        "a bad alert id": dict(alarm(s), alert_id="xyz"), "text of 201 characters": dict(alarm(s), text="x" * 201), "non-ASCII text": dict(alarm(s), text="caf\u00e9"),
        "escalation 3": dict(alarm(s), escalation=3), "an unknown producer": dict(alarm(s), producer="HUMAN"), "a missing drill flag": {k: v for k, v in alarm(s).items() if k != "drill"},
        "a bad level": dict(alarm(s), level="LOUD"), "an empty key": dict(alarm(s), key=""), "a negative age": dict(alarm(s), age_s=-1)}
ok_all = True
for name, body in BADA.items():
    n_a, n_t, e0 = len(ev(s, "ALR_SUPERVISOR_ALARM")), timer_starts(s), len(s.events)
    s.webhook(WH, body)
    s.advance(1)
    if not (len(ev(s, "ALR_SUPERVISOR_ALARM")) == n_a and timer_starts(s) == n_t):
        ok_all = False
        check(f"alarm body rejected: {name}", False)
check(f"{len(BADA)} bodies that are not the contract's alarm record change nothing (not even the bridge timer)", ok_all)
done(s)

s = aws()
s.set_state(SES, "on")
s.advance(30)
s.webhook(WH, hb(s, seq=1))
keepalive(s, 30)
check("a silent runner with a live bridge: the 25 s dead-man fires WARN when nothing is charging (no latch)", len(ev(s, "ALR_SUPERVISOR_LOST", "RAISE")) == 1
        and ev(s, "ALR_SUPERVISOR_LOST")[0]["level"] == "WARN" and latches(s)["deadman"] == "off", str(ev(s, "ALR_SUPERVISOR_LOST")))
keepalive(s, 80)
check("and it stays WARN while nothing charges", [e["level"] for e in ev(s, "ALR_SUPERVISOR_LOST")] == ["WARN"], str([e["level"] for e in ev(s, "ALR_SUPERVISOR_LOST")]))
check("the drill's M1 is written from the silence", float(s.state("input_number.ecco_drill_m1_s")) > 0)
s.webhook(WH, hb(s, seq=9))
s.settle()
check("a heartbeat after the dead-man fired ends that alert (CLEAR once)", len(ev(s, "ALR_SUPERVISOR_LOST", "CLEAR")) == 1)
n = len(ev(s, "ALR_SUPERVISOR_LOST", "CLEAR"))
s.webhook(WH, hb(s, seq=10))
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
keepalive(s, 95)
check("silent for 90 s more while charging starts: WARN becomes CRITICAL (deadman latch)", any(e["level"] == "CRITICAL" for e in ev(s, "ALR_SUPERVISOR_LOST")) and latches(s)["deadman"] == "on")
done(s)
s = aws()
s.set_state(SES, "on")
s.set_state(SES, "off")
s.advance(200)
check("a session closed before the grace ends: the timers are cancelled and nothing fires", ev(s, "ALR_SUPERVISOR_LOST") == [] and ev(s, "ALR_BRIDGE_LOST") == [] and s.state(SD) == "idle")
s.fire_event("timer.finished", {"entity_id": SD})
s.fire_event("timer.finished", {"entity_id": BD})
s.advance(1)
check("a dead-man firing with the session off raises nothing", ev(s, "ALR_SUPERVISOR_LOST") == [] and ev(s, "ALR_BRIDGE_LOST") == [])
done(s)
s = aws()
s.set_state(SES, "on")
s.advance(30)
s.webhook(WH, hb(s, seq=1))
s.advance(35)
got = ev(s, "ALR_BRIDGE_LOST", "RAISE")
check("everything silent for 30 s fires the bridge dead-man as CRITICAL under its OWN key (the runner state is unknown)", got and got[0]["level"] == "CRITICAL" and "bridge" in got[0]["text"]
      and latches(s)["deadman"] == "on", str(ev(s, "ALR_BRIDGE_LOST", loop=True)))
# RN-X1: both dead-men expire together (the 60 s grace after a session start or a resync): the supervisor timer's WARN used to make the duplicate guard swallow the bridge CRITICAL
s = aws()
s.set_state(SES, "on")
s.advance(61)
check("RN-X1: both timers expire together after the 60 s grace: the supervisor WARN AND the bridge CRITICAL are both raised (no duplicate-guard swallow)",
      [e["level"] for e in ev(s, "ALR_SUPERVISOR_LOST", "RAISE")] == ["WARN"] and [e["level"] for e in ev(s, "ALR_BRIDGE_LOST", "RAISE")] == ["CRITICAL"], str((ev(s, "ALR_SUPERVISOR_LOST"), ev(s, "ALR_BRIDGE_LOST"))))
check("RN-X1: the CRITICAL has its latch, its critical push and its escalation loop (the runner's ANY_ALERT stop condition is on)", latches(s)["deadman"] == "on" and s.state("binary_sensor.ecco_alert_active") == "on"
      and any("BRIDGE_LOST" in c[3]["title"] for c in pushes(s, "critical")), str([c[3]["title"] for c in pushes(s, "critical")][:3]))
s.advance(100)
check("RN-X1: and it keeps repeating every 30 s until acknowledged", len([c for c in pushes(s, "critical") if "BRIDGE_LOST" in c[3]["title"]]) >= 3)
s.webhook(WH, hb(s, run="cccccccccccc", seq=1))
s.settle()
check("a heartbeat ends both lost alerts (the bridge one too); the latch stays for the owner's reset", len(ev(s, "ALR_BRIDGE_LOST", "CLEAR")) == 1 and len(ev(s, "ALR_SUPERVISOR_LOST", "CLEAR")) == 1 and latches(s)["deadman"] == "on")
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
n_push = len([c for c in pushes(s, "critical") if "LEASE_OVERDUE" in c[3]["title"]])
s.fire_event("automation_reloaded", {})
s.advance(59)
check("nothing happens before 60 s", len(ev(s, "ALR_LEASE_OVERDUE")) == n_ev and notice(s, "ALR_LEASE_OVERDUE") is None)
s.advance(2)
check("after 60 s a still-true alert is listed again and its notice is back", len(ev(s, "ALR_LEASE_OVERDUE")) == n_ev + 1 and notice(s, "ALR_LEASE_OVERDUE") is not None, str(len(ev(s, "ALR_LEASE_OVERDUE")) - n_ev))
check("HA-12: it had been ACKNOWLEDGED before the reload, so it does not ring again (no new critical push, no loop) and its key is listed again",
      len([c for c in pushes(s, "critical") if "LEASE_OVERDUE" in c[3]["title"]]) == n_push and "LEASE_OVERDUE" in s.state("input_text.ecco_alert_keys").split(";"),
      f"{n_push} {len(pushes(s, 'critical'))} {s.state('input_text.ecco_alert_keys')}")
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
# 20 Dec 2026: the import WARN behaves like the other keys across a reload or a restart (the resync lists the sensor)
s = aws()
s.set_state(GP, "10700")
s.advance(130)
n_rep = len(ev(s, "ALR_IMPORT_ELEVATED"))
n_push = len(pushes(s))
s.fire_event("automation_reloaded", {})
s.advance(59)
check("import elevated: nothing happens before 60 s after a reload", len(ev(s, "ALR_IMPORT_ELEVATED")) == n_rep)
s.advance(2)
check("import elevated: 60 s after a reload an open WARN is listed again (the resync empties the key list first, so it comes back as a RAISE event) with its notice and, like every key whose last alarm was acknowledged before the reload (HA-12), without a new push (never critical, no latch)", len(ev(s, "ALR_IMPORT_ELEVATED")) == n_rep + 1
      and "IMPORT_ELEVATED" in s.state("input_text.ecco_alert_keys").split(";") and notice(s, "ALR_IMPORT_ELEVATED") is not None and len(pushes(s)) == n_push and not pushes(s, "critical")
      and latches(s)["hazard"] == "off")
s.set_state(GP, "9800")
s.advance(70)
check("import elevated: and once the import is below the line again it clears as before (CLEAR, notice dismissed, key forgotten)", len(ev(s, "ALR_IMPORT_ELEVATED", "CLEAR")) == 1 and notice(s, "ALR_IMPORT_ELEVATED") is None
      and "IMPORT_ELEVATED" not in s.state("input_text.ecco_alert_keys").split(";"))
done(s)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [10] review RC
T.section("10 review of release candidate d61ffb4 (HA-01, HA-03, HA-08, HA-11, HA-12, the wording check)")
LAST = f"sensor.{D}_ecco_last_event"
M2 = "input_number.ecco_drill_m2_s"
DMODE = "input_boolean.ecco_alert_drill_mode"
ACK = lambda s_: s_.fire_event("mobile_app_notification_action", {"action": "ECCO_ACK", "device_id": "owner_phone"})  # noqa: E731

# --- HA-01: a real alert is never a drill, whatever state the drill helper was left in
s = aws()
s.run_script("ecco_alert_drill_inject", {})
s.advance(5)
ACK(s)
s.advance(1)
check("HA-01: the acknowledgement of the drill alert ends the drill label", s.state(DMODE) == "off", s.state(DMODE))
s.run_script("ecco_alert_drill_pass", {})
s.advance(3600)                                   # the owner forgot (or was refused) the reset: an hour later the dongle cannot confirm F4
s.set_state(F4S, "UNCONFIRMED")
s.advance(150)
real = [e for e in ev(s, "ALR_F4_UNCONFIRMED")]
check("HA-01: the exp_drill_mode_linger scenario: a real F4 UNCONFIRMED after a drill without a reset is NOT a drill (event RAISE, drill false)",
      real and real[0]["event"] == "RAISE" and real[0]["drill"] is False and all(e["drill"] is False for e in ev(s, "ALR_F4_UNCONFIRMED", loop=True)), str(real[:1]))
cp = [c for c in pushes(s, "critical") if "F4_UNCONFIRMED" in c[3]["title"]]
check("HA-01: its pushes carry no [DRILL] and do not stop after 3 (repeat every 30 s: at least 5 in 150 s)", len(cp) >= 5 and not any(c[3]["title"].startswith("[DRILL]") for c in cp), str([c[3]["title"] for c in cp][:3]))
done(s)
s = aws()
s.set_state(DMODE, "on")                          # the helper is left on by hand, by a refused reset or by a failed drill
s.set_state(F4S, "UNCONFIRMED")
s.advance(150)
cp = [c for c in pushes(s, "critical") if "F4_UNCONFIRMED" in c[3]["title"]]
check("HA-01: with the drill label forced on, a real CRITICAL is still sent as a real alert and still repeats until acknowledged", len(cp) >= 5 and not any("DRILL" in c[3]["title"] for c in cp)
      and ev(s, "ALR_F4_UNCONFIRMED")[0]["drill"] is False and ev(s, "ALR_F4_UNCONFIRMED")[0]["event"] == "RAISE")
n_m2 = s.state(M2)
ACK(s)
s.advance(1)
check("HA-01: acknowledging a real alert while the label is on writes no drill M2 and leaves the label alone", s.state(M2) == n_m2 and s.state(DMODE) == "on")
done(s)
s = aws()
s.run_script("ecco_alert_drill_inject", {})
s.advance(10 * 60)
check("HA-01: the drill label is still on 10 minutes after the drill alert (not yet acknowledged)", s.state(DMODE) == "on")
s.advance(5 * 60 + 5)
check("HA-01: and ends by itself 15 minutes after it was set", s.state(DMODE) == "off", s.state(DMODE))
s.set_state(DMODE, "on")
s.fire_event("automation_reloaded", {})
s.advance(61)
check("HA-01: a drill never survives a start or a reload of the automations", s.state(DMODE) == "off")
done(s)
s = aws()
s.run_script("ecco_alert_drill_inject", {})
s.advance(100)
check("HA-01: the drill alert itself is still a drill: [DRILL] titles, DRILL event, 3 repeats at most", ev(s, "ALR_DRILL")[0]["event"] == "DRILL" and 1 <= len(pushes(s, "critical")) <= 3
      and all(c[3]["title"].startswith("[DRILL] ") for c in pushes(s, "critical")), str(len(pushes(s, "critical"))))
done(s)

# --- HA-03: ALR_F4_FIRED belongs to an open episode and is never raised again for a stop that was resolved
s = aws()
s.set_state(REQ, "on")
s.set_state(F4R, "OWNER_STOP")
s.set_state(F4S, "VERIFIED")
s.advance(2)
ACK(s)
s.advance(2)
check("HA-03: the owner's F4 raises ALR_F4_FIRED once", len(ev(s, "ALR_F4_FIRED", "RAISE")) == 1)
s.set_state(REQ, "off")                           # re-activated: the latch is cleared; the firmware keeps F4 VERIFIED and the reason (exp_f4_sticky)
s.advance(2)
check("HA-03: the condition ends with the episode (CLEAR) although the firmware's F4 state and reason stay", len(ev(s, "ALR_F4_FIRED", "CLEAR")) == 1 and s.state(F4S) == "VERIFIED" and s.state(F4R) == "OWNER_STOP")
s.run_script("ecco_alert_reset", {"verified_at_display": True})
n_f4 = len(ev(s, "ALR_F4_FIRED"))
n_push = len(pushes(s, "critical"))
s.set_state(LAST, "EV/1;seq=77;up=900;k=GATE;r=R_RAISE_NO_HEADROOM;x=HOLD;d=ev1")
s.advance(5)
s.fire_event("automation_reloaded", {})
s.advance(70)
check("HA-03: an unrelated safety event and an automation reload after the reset do NOT raise ALR_F4_FIRED again", len(ev(s, "ALR_F4_FIRED")) == n_f4 and len(pushes(s, "critical")) == n_push
      and s.state("binary_sensor.ecco_alert_active") == "off", f"{n_f4} {len(ev(s, 'ALR_F4_FIRED'))} {len(pushes(s, 'critical')) - n_push}")
done(s)
s = aws()
s.set_state(REQ, "on")
s.set_state(F4R, "OWNER_STOP")
s.set_state(F4S, "VERIFIED")
s.advance(2)
ACK(s)
s.advance(2)
s.run_script("ecco_alert_reset", {"verified_at_display": True})          # the owner resets the alerts BEFORE re-activating: the latch is still on
n_f4 = len(ev(s, "ALR_F4_FIRED"))
s.set_state(LAST, "EV/1;seq=78;up=901;k=GATE;r=R_RAISE_NO_HEADROOM;x=HOLD;d=ev2")
s.advance(5)
check("HA-03: an unrelated safety event while the latch is still on does not raise ALR_F4_FIRED again either (an announcement, not a level)", len(ev(s, "ALR_F4_FIRED")) == n_f4)
s.set_state(F4S, "UNCONFIRMED")
s.set_state(LAST, "EV/1;seq=79;up=902;k=F4;r=X;x=UNCONFIRMED;d=ev3")
s.advance(5)
check("HA-03: but a safety event still looks again at F4 UNCONFIRMED (a missed edge cannot hide it)", len(ev(s, "ALR_F4_UNCONFIRMED", "RAISE")) >= 1)
done(s)

# --- HA-12: the resync keeps an acknowledgement, and still rings for an alert nobody acknowledged
s = aws()
s.set_state(LEASEOD, "on")
s.advance(2)
ACK(s)
s.advance(40)
n_push = len([c for c in pushes(s, "critical") if "LEASE_OVERDUE" in c[3]["title"]])
s.notifications.clear()
s.fire_event("automation_reloaded", {})
s.advance(70)
check("HA-12: an alert acknowledged before the reload (no session, nothing else happening) does not ring again: no new critical push, its key and its notice are back",
      len([c for c in pushes(s, "critical") if "LEASE_OVERDUE" in c[3]["title"]]) == n_push and "LEASE_OVERDUE" in s.state("input_text.ecco_alert_keys").split(";") and notice(s, "ALR_LEASE_OVERDUE") is not None,
      f"{n_push} {len(pushes(s, 'critical'))} {s.state('input_text.ecco_alert_keys')}")
done(s)
s = aws()
s.set_state(LEASEOD, "on")
s.advance(2)
n_push = len(pushes(s, "critical"))
s.fire_event("automation_reloaded", {})
s.advance(70)
check("HA-12: an alert that was NOT acknowledged before the reload rings again (a new critical push and the loop)", len(pushes(s, "critical")) > n_push + 1, f"{n_push} {len(pushes(s, 'critical'))}")
done(s)
s = aws()
s.set_state(LEASEOD, "on")
s.advance(2)
ACK(s)
s.advance(2)
s.set_state(BT, "on")                             # a NEW alert after the acknowledgement, then the reload: the acknowledgement is older than the last raise, so both ring again
s.advance(2)
n_push = len(pushes(s, "critical"))
s.fire_event("automation_reloaded", {})
s.advance(70)
check("HA-12: an acknowledgement older than the latest raise does not silence anything (both alerts ring again)", len(pushes(s, "critical")) > n_push + 1)
done(s)

# --- HA-11: the loop keeps repeating the highest level instruction
s = aws()
s.set_state(F4S, "UNCONFIRMED")
s.advance(40)
s.set_state(ARM, "on")
s.set_state(f"binary_sensor.{D}_telemetry_online", "off")
s.advance(70)
n_before = len(pushes(s, "critical"))
dongle = ev(s, "ALR_DONGLE_UNAVAILABLE", "RAISE")
check("HA-11: a milder ALARM (dongle unavailable) is raised while the CRITICAL (F4 not confirmed) is being repeated", len(dongle) == 1 and dongle[0]["level"] == "ALARM" and latches(s)["hazard"] == "on")
s.advance(125)
late = [c for c in pushes(s, "critical")][n_before:]
check("HA-11: the loop keeps repeating the CRITICAL instruction (untick Grid on every slot) every 30 s: the milder alert did not replace it", len(late) >= 4 and all("F4_UNCONFIRMED" in c[3]["title"] and "untick Grid" in c[3]["message"] for c in late), str([c[3]["title"] for c in late][:3]))
high = [c for c in pushes(s) if c[3].get("data", {}).get("channel") != "alarm_stream" and "DONGLE_UNAVAILABLE" in c[3].get("title", "")]
check("HA-11: the milder alert got its own single high-priority push and its persistent notice", len(high) == 1 and notice(s, "ALR_DONGLE_UNAVAILABLE") is not None, str(len(high)))
s.set_state(F4S, "VERIFIED")
s.advance(2)
s.run_script("ecco_alert_raise", {"key": "ALR_TEST_NEXT", "level": "ALARM", "text": "Next alert."})
s.advance(35)
check("HA-11: once the higher alert has ended the next ALARM takes the loop over as before", any("TEST_NEXT" in c[3]["title"] for c in pushes(s, "critical")[-2:]))
done(s)

# --- HA-31: a Gentle protective stop is told to the owner when it happens, not at the lease end
GSTOP, GACT = f"sensor.{D}_ecco_gentle_stop_state", f"binary_sensor.{D}_gentle_charge_active"
case("Gentle stopped (HA-31)", setv((GACT, "on"), (GSTOP, "SUSPENDED")), "ALR_GENTLE_STOPPED", "WARN", None,
     near_misses=[setv((GSTOP, "SUSPENDED")), setv((GACT, "on")), setv((GACT, "on"), (GSTOP, "PENDING")), setv((GACT, "on"), (GSTOP, "unavailable"))], clear=setv((GSTOP, "NONE")))

# a forgotten drill (its key stays listed until the owner's reset) never keeps a real ALARM out of the loop, and an acknowledged CRITICAL no longer protects its place
s = aws()
s.run_script("ecco_alert_drill_inject", {})
s.advance(40)
s.set_state(LEASEOD, "on")                        # a real ALARM while the drill alert (a CRITICAL) is still listed and unacknowledged
s.advance(65)
late = [c for c in pushes(s, "critical")][-3:]
check("HA-11: a real ALARM is not held back by a listed drill alert: its own loop starts (critical pushes of LEASE_OVERDUE, no [DRILL])", len(late) >= 2 and all("LEASE_OVERDUE" in c[3]["title"] and not c[3]["title"].startswith("[DRILL]") for c in late), str([c[3]["title"] for c in late]))
done(s)
s = aws()
s.set_state(F4S, "UNCONFIRMED")
s.advance(35)
ACK(s)
s.advance(2)
s.set_state(LEASEOD, "on")                        # the CRITICAL is acknowledged (its loop ended, its key stays listed): the ALARM gets its own loop
s.advance(65)
late = [c for c in pushes(s, "critical")][-3:]
check("HA-11: after the acknowledgement of the CRITICAL the next ALARM runs its own critical loop", len(late) >= 2 and all("LEASE_OVERDUE" in c[3]["title"] for c in late), str([c[3]["title"] for c in late]))
done(s)

# --- HA-08: unattended readiness must not lapse silently
RD, RB = "sensor.ecco_readiness_gentle", "sensor.ecco_readiness_gentle_blockers"
s = aws()
s.set(RD, "UNATTENDED_READY")
s.set(RB, "NONE")
s.set_state("input_boolean.ecco_gentle_unattended_allowed", "on")
s.advance(30)
check("HA-08: ready and allowed: no notice", ev(s, "ALR_READINESS_LOST") == [])
s.set_state(RD, "NOT_READY")
s.set_state(RB, "LEGACY_NOT_RETIRED")
s.advance(9 * 60)
check("HA-08: not ready for 9 minutes (a flicker or a restart in progress) is not yet a notice", ev(s, "ALR_READINESS_LOST") == [])
s.advance(70)
got = ev(s, "ALR_READINESS_LOST", "RAISE")
check("HA-08: not ready for 10 minutes while unattended Gentle is allowed raises ONE WARN (one high-priority push and a persistent notice that stays, naming the blockers; no latch, no loop)", len(got) == 1 and got[0]["level"] == "WARN"
      and "LEGACY_NOT_RETIRED" in got[0]["text"] and W.text_problems(got[0]["text"]) == [] and latches(s)["hazard"] == "off" and not pushes(s, "critical") and len(pushes(s)) == 1
      and notice(s, "ALR_READINESS_LOST") is not None, str(got[:1]))
s.set_state(RD, "UNATTENDED_READY")
s.set_state(RB, "NONE")
s.advance(40)
check("HA-08: and it clears when readiness returns (the notice is dismissed)", len(ev(s, "ALR_READINESS_LOST", "CLEAR")) == 1 and notice(s, "ALR_READINESS_LOST") is None)
done(s)
s = aws()
s.set(RD, "NOT_READY")
s.set(RB, "LEGACY_NOT_RETIRED")
s.advance(15 * 60)
check("HA-08: no notice while the owner has not allowed unattended Gentle (attended use is not a lapse)", ev(s, "ALR_READINESS_LOST") == [])
done(s)
INV = "sensor.ecco_legacy_inventory_status"
for st, age, want in (("OK", 22, False), ("OK", 23, True), ("OK", 29, True), ("STALE", 31, True), ("NOT_RUN", None, False), ("INCOMPLETE", 40, False), ("unavailable", None, False)):
    s = aws()
    s.set(INV, st, {} if age is None else {"age_days": age})
    s.advance(5)
    got = ev(s, "ALR_INVENTORY_EXPIRING", "RAISE")
    check(f"HA-08: inventory record {st} at {age} days: {'a WARN notice (push and persistent notice)' if want else 'no notice'}", (len(got) == 1 and got[0]["level"] == "WARN" and W.text_problems(got[0]["text"]) == []
      and notice(s, "ALR_INVENTORY_EXPIRING") is not None) if want else got == [], str(got[:1]))
    if want:
        check(f"HA-08: the {st} text says what to do ({'expired' if st == 'STALE' else str(age) + ' days'})", ("expired" in got[0]["text"]) if st == "STALE" else (f"{age} days" in got[0]["text"] and "expires at 30 days" in got[0]["text"]), got[0]["text"])
    done(s)

# --- the wording check against contract 7.2 (owner decisions E(19), J(52)): the longest plausible inputs of every templated text
s = aw()
HB200 = "r230:NO_HEADROOM;s1src:CT_UNTRUSTED;" * 6
long_in = {F4R: "REASON_" * 15, f"sensor.{D}_ecco_recovery_reason": "SUPERVISION_LOST_" * 9, f"sensor.{D}_ecco_recovery_held_back": HB200, RB: ",".join(
    ["AUTOMATION_DISABLED", "RECOVERY_LATCH", "DONGLE_UNAVAILABLE", "FIRMWARE_NOT_R1", "SUPERVISION_UNSTABLE", "URM_NOT_READY", "PROFILE_NOT_VALID", "LIVE_NOT_MATCH"])}
for e_, v_ in long_in.items():
    s.set_state(e_, v_)
s.set_state(REQ, "on")
s.set_state(F4S, "VERIFIED")
s.set_state(RST, "PROTECTED")
s.set_state(FAULT, "on")
s.set(INV, "OK", {"age_days": 29})
s.set_state("input_boolean.ecco_gentle_unattended_allowed", "on")
s.set(RD, "NOT_READY")
s.settle()
texts = {e["unique_id"]: (s.states[f"binary_sensor.{e['unique_id']}"][1].get("key"), s.states[f"binary_sensor.{e['unique_id']}"][1].get("text")) for e in tpl.values() if "key" in (e.get("attributes") or {})}
bad = {k: (len(t), W.text_problems(t)) for k, (key, t) in texts.items() if W.text_problems(t)}
check("every templated alert text, rendered with its longest plausible inputs (40-character cut reasons, a 200-character held-back list, eight blockers), is ASCII, at most 200 characters, and advises no END, Force, Accept, START or raise",
      len(texts) >= 17 and not bad, str(bad))
f4t = texts["ecco_alert_cond_f4_fired"][1]
rrt = texts["ecco_alert_cond_recovery_required"][1]
check("a very long reason is cut inside its slot, so the instruction at the end of the text always survives", f4t.endswith("Do not change settings.") and rrt.endswith("Open the Recovery panel.") and len(f4t) <= 200 and len(rrt) <= 200, f"{f4t} / {rrt}")
nz = aw()
nz.set_state(f"sensor.{D}_ecco_recovery_reason", "SUPERVISION_L\u00d6ST")
nz.set_state(f"sensor.{D}_ecco_recovery_held_back", "r230:\u00e9")
nz.set_state(REQ, "on")
nz.set_state(RST, "PROTECTED")
nz.set_state(FAULT, "on")
check("non-ASCII in a dongle token never reaches an alert text", all(W.text_problems(nz.states[f"binary_sensor.{n_}"][1]["text"]) == [] for n_ in ("ecco_alert_cond_recovery_required", "ecco_alert_cond_recovery_hold")))
by_key = {key: t for key, t in texts.values()}
check("ALR_DONGLE_UNAVAILABLE: says that a powered dongle keeps its own protection, that a failed one stops nothing, and what to look at", all(w in by_key["ALR_DONGLE_UNAVAILABLE"] for w in ("If it is still powered", "if it has failed nothing is stopping grid charging", "inverter display"))
      and "keeps running" not in by_key["ALR_DONGLE_UNAVAILABLE"] and len(by_key["ALR_DONGLE_UNAVAILABLE"]) <= 200)
check("ALR_DEADMAN_PRE: the dongle is SET to stop (no guarantee) and the display is to be checked", "is set to stop grid charging" in by_key["ALR_DEADMAN_PRE"] and "Check the inverter display" in by_key["ALR_DEADMAN_PRE"]
      and "stops grid charging by itself" not in by_key["ALR_DEADMAN_PRE"])
check("ALR_PROTECTION_DATA_UNTRUSTED: is lowering, is set to stop, Change nothing, and the display check", all(w in by_key["ALR_PROTECTION_DATA_UNTRUSTED"] for w in ("is lowering the charge current", "is set to stop grid charging within 30 s", "Change nothing", "Check the inverter display"))
      and "has lowered" not in by_key["ALR_PROTECTION_DATA_UNTRUSTED"])
check("ALR_IMPORT_HIGH (a WARN since 21 Dec 2026) says it is a warning only and offers one soft action; it makes no claim about what ECCO does with its own charging (the old sentence is gone)",
      by_key["ALR_IMPORT_HIGH"] == IMPORT_HIGH_TEXT and "only ever" not in by_key["ALR_IMPORT_HIGH"] and "lowers its own charging" not in by_key["ALR_IMPORT_HIGH"])
check("ALR_IMPORT_HIGH names the 11 kW limit; ALR_IMPORT_ELEVATED says two minutes, that it is inside ECCO's 11 kW limit, and offers one soft action",
      by_key["ALR_IMPORT_HIGH"].startswith("Grid import is above 11 kW.") and "10.5" not in by_key["ALR_IMPORT_HIGH"]
      and by_key["ALR_IMPORT_ELEVATED"] == "Grid import has stayed above 10.5 kW for two minutes. This is inside ECCO's 11 kW limit. If you can, switch off a large load.")
check("no alert text guarantees a protection: none says always, guaranteed, cannot fail or keeps running", not [k for k, t in by_key.items() if _re0.search(r"\b(always|guarantee[d]?|cannot fail|keeps running)\b", t, _re0.I)], str([k for k, t in by_key.items() if _re0.search(r"\b(always|guarantee[d]?|cannot fail|keeps running)\b", t, _re0.I)]))
done(nz)
done(s)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [11] round 3 (hafix)
T.section("11 hafix round 3 (H2-DM-01 of the isolated Home Assistant run: a second dead-man expiry inside the 90 s tail)")
# H2-DM-01 (MEASURED on a real Home Assistant 2026.12.2, traces `failed_single`): the runner dead-man automation was mode single and its run lasts 90 s when nothing is charging, so a runner
# that reported once, ended the first alert and fell silent again within those 90 s raised NO second WARN. FAILS on 419a49e (one RAISE, the second expiry dropped), passes with mode parallel.
dm = {a["id"]: a for a in DOCS["ecco_alerts"]["automation"]}["ecco_alert_deadman_supervisor_fire"]
check("H2-DM-01: the runner dead-man automation runs in parallel (mode parallel, max 5: two expiries are at least 25 s apart, so at most four runs overlap inside one 90 s tail)",
      dm.get("mode") == "parallel" and dm.get("max") == 5 and 4 <= dm.get("max") <= 10, str((dm.get("mode"), dm.get("max"))))
s = aws()
s.set_state(SES, "on")
s.advance(30)
s.webhook(WH, hb(s, seq=1))
keepalive(s, 30)                                                                   # the 25 s timer finishes: the first WARN and the first run's 90 s tail (the bridge stays alive)
check("H2-DM-01: the first expiry raises the WARN (nothing is charging)", [e["level"] for e in ev(s, "ALR_SUPERVISOR_LOST", "RAISE")] == ["WARN"], str(ev(s, "ALR_SUPERVISOR_LOST")))
s.webhook(WH, hb(s, seq=2))                                                        # the runner is back: the alert ends
s.settle()
check("H2-DM-01: a heartbeat ends it (CLEAR once)", len(ev(s, "ALR_SUPERVISOR_LOST", "CLEAR")) == 1)
keepalive(s, 30)                                                                   # silent again: the second expiry lands 30 s after the first, INSIDE its 90 s tail
check("H2-DM-01: a second expiry inside the first run's 90 s tail raises a SECOND WARN (it was dropped in mode single)",
      [e["level"] for e in ev(s, "ALR_SUPERVISOR_LOST", "RAISE")] == ["WARN", "WARN"] and not [w for w in s.warnings if "deadman_supervisor_fire" in w],
      f"{[e['level'] for e in ev(s, 'ALR_SUPERVISOR_LOST', 'RAISE')]} {[w for w in s.warnings if 'deadman_supervisor_fire' in w]}")
keepalive(s, 200)                                                                  # the bridge stays alive (its own 30 s dead-man is a different alert); the runner stays silent
check("H2-DM-01: with nothing charging no CRITICAL follows either tail", [e["level"] for e in ev(s, "ALR_SUPERVISOR_LOST", "RAISE")] == ["WARN", "WARN"] and latches(s)["deadman"] == "off",
      str([e["level"] for e in ev(s, "ALR_SUPERVISOR_LOST", "RAISE")]) + " " + str(latches(s)))
done(s)
# the tail still does its job when the second expiry has overlapped it: charging starts, the runner stays silent, the CRITICAL comes at the end of the tail
s = aws()
s.set_state(SES, "on")
s.advance(30)
s.webhook(WH, hb(s, seq=1))
keepalive(s, 30)
s.webhook(WH, hb(s, seq=2))
s.settle()
keepalive(s, 30)                                                                   # second WARN while the first tail runs
s.set_state(f"binary_sensor.{D}_gentle_charge_active", "on")
keepalive(s, 120)
check("H2-DM-01: a charge that starts while two tails overlap and a runner that stays silent end in a CRITICAL with its latch and critical push",
      any(e["level"] == "CRITICAL" for e in ev(s, "ALR_SUPERVISOR_LOST")) and latches(s)["deadman"] == "on" and pushes(s, "critical"), str([e["level"] for e in ev(s, "ALR_SUPERVISOR_LOST")]))
done(s)
# the bound: four expiries 25 s apart inside one tail are all raised, none dropped
s = aws()
s.set_state(SES, "on")
s.advance(30)
s.webhook(WH, hb(s, seq=1))
for i in range(4):
    s.advance(26)                                                                  # expiry number i + 1
    s.webhook(WH, hb(s, seq=2 + i))                                                # the runner reports again for a second
    s.settle()
check("H2-DM-01: four expiries 26 s apart (the fastest a flapping runner can produce) are all raised and each is ended by its heartbeat; none is dropped",
      len(ev(s, "ALR_SUPERVISOR_LOST", "RAISE")) == 4 and len(ev(s, "ALR_SUPERVISOR_LOST", "CLEAR")) == 4 and not [w for w in s.warnings if "deadman_supervisor_fire" in w],
      f"{len(ev(s, 'ALR_SUPERVISOR_LOST', 'RAISE'))} {len(ev(s, 'ALR_SUPERVISOR_LOST', 'CLEAR'))} {[w for w in s.warnings if 'deadman_supervisor_fire' in w]}")
done(s)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [12] pin
T.section("12 PIN: the 11 kW import alert is a WARN (owner decision of 21 Dec 2026)")
# Since 20 Dec 2026 the house runs this behaviour (put in by hand as a temporary override). These checks keep a later edit or deployment from silently putting the ALARM back. The level is fixed in the
# automation's own call of script.ecco_alert_raise: an automation reload applies it, whereas a static attribute of a template sensor is refreshed only by a Home Assistant restart (so the level
# could not be left to the sensor attribute through script.ecco_alert_from_condition). Everything that states the level or the text must agree with it.
import copy  # noqa: E402

PIN_WHY = "the 11 kW import alert is a WARN by owner decision of 21 Dec 2026; changing it needs the owner's decision"


def pin_facts(auto, h1, h1b, reg):
    """Every fact the pin holds, as {name: (ok, what was found)}; the same function is run on the package and on mutated copies of it (the negative controls)."""
    steps = auto.get("actions") or []
    call = steps[0] if len(steps) == 1 and isinstance(steps[0], dict) else {}
    data = call.get("data") or {}
    attrs = h1.get("attributes") or {}
    trig = [(t.get("id"), t.get("entity_id"), t.get("from"), t.get("to")) for t in (auto.get("triggers") or [])]
    thr1, thr1b = _re0.findall(r">\s*(\d+)", str(h1.get("state"))), _re0.findall(r">\s*(\d+)", str(h1b.get("state")))
    ev_expr = str(data.get("event"))
    return {
        "the automation calls script.ecco_alert_raise directly and not script.ecco_alert_from_condition (which would read the level from the sensor attribute)":
            (call.get("action") == "script.ecco_alert_raise" and "ecco_alert_from_condition" not in str(steps), str(steps)[:160]),
        "the call fixes the level WARN for the key ALR_IMPORT_HIGH": (data.get("level") == "WARN" and data.get("key") == "ALR_IMPORT_HIGH", f"key {data.get('key')} level {data.get('level')}"),
        "the call carries the approved text and the 11 kW sensor as its source, and raises or clears by the trigger id":
            (data.get("text") == IMPORT_HIGH_TEXT and data.get("source") == H1 and "'RAISE'" in ev_expr and "'CLEAR'" in ev_expr and "trigger.id == 'raise'" in ev_expr, str(data)[:200]),
        "the automation runs on the 11 kW sensor turning on (raise) and on to off (clear), queued, at most 5 runs":
            (trig == [("raise", H1, None, "on"), ("clear", H1, "on", "off")] and auto.get("mode") == "queued" and auto.get("max") == 5, f"{trig} {auto.get('mode')} {auto.get('max')}"),
        "the sensor attributes (read by the start-up resync and the dashboards) carry the same key, level and text as the call":
            (attrs.get("key") == "ALR_IMPORT_HIGH" and attrs.get("level") == "WARN" and attrs.get("text") == IMPORT_HIGH_TEXT, f"{attrs.get('key')} {attrs.get('level')}"),
        "the 11 kW sensor needs more than 11000 W for 10 s (threshold 11000, delay_on 00:00:10)": (thr1 == ["11000"] and h1.get("delay_on") == "00:00:10", f"{thr1} {h1.get('delay_on')}"),
        "the 10.5 kW WARN rule is unchanged (above 10500 W, delay_on 00:02:00, delay_off 00:00:30, level WARN)":
            (thr1b == ["10500"] and h1b.get("delay_on") == "00:02:00" and h1b.get("delay_off") == "00:00:30" and (h1b.get("attributes") or {}).get("level") == "WARN", f"{thr1b} {h1b.get('delay_on')} {h1b.get('delay_off')}"),
        "the registry contract (registry/ecco_entity_contract.json) lists ALR_IMPORT_HIGH at level WARN": (reg.get("level") == "WARN", str(reg.get("level"))),
    }


_imp_auto = {a["id"]: a for a in DOCS["ecco_alerts"]["automation"]}["ecco_alert_import_high"]
_imp_reg = {a["key"]: a for a in _contract["alerts"]}["ALR_IMPORT_HIGH"]
for _name, (_ok, _found) in pin_facts(_imp_auto, tpl["ecco_alert_h1_import_high"], tpl["ecco_alert_h1b_import_elevated"], _imp_reg).items():
    check(f"PIN: {_name} ({PIN_WHY})", _ok, f"{PIN_WHY}. Found: {_found}")


def _mutants():
    base = (_imp_auto, tpl["ecco_alert_h1_import_high"], tpl["ecco_alert_h1b_import_elevated"], _imp_reg)
    out = {}
    m = copy.deepcopy(base); m[0]["actions"][0]["data"]["level"] = "ALARM"; out["the automation raises ALARM"] = m
    m = copy.deepcopy(base); m[0]["actions"] = [{"action": "script.ecco_alert_from_condition", "data": {"entity": H1, "mode": "RAISE"}}]; out["the automation goes back to script.ecco_alert_from_condition"] = m
    m = copy.deepcopy(base); m[0]["actions"][0]["data"]["text"] = "Grid import is above 11 kW. Switch off large loads."; out["the automation text is changed"] = m
    m = copy.deepcopy(base); m[1]["state"] = str(m[1]["state"]).replace("11000", "11300"); out["the 11 kW threshold is moved"] = m
    m = copy.deepcopy(base); m[1]["delay_on"] = "00:00:20"; out["the 11 kW delay is changed"] = m
    m = copy.deepcopy(base); m[1]["attributes"]["level"] = "ALARM"; out["the sensor attribute says ALARM"] = m
    m = copy.deepcopy(base); m[2]["delay_on"] = "00:03:00"; out["the 10.5 kW delay is changed"] = m
    m = copy.deepcopy(base); m[3]["level"] = "ALARM"; out["the registry says ALARM"] = m
    return out


for _label, _m in _mutants().items():
    check(f"PIN negative control: the pin FAILS when {_label}", any(not ok for ok, _f in pin_facts(*_m).values()))

# behaviour: 11.2 kW for 12 s gives one WARN event, no hazard latch and no critical push
s = aws()
s.set_state(GP, "11200")
s.advance(12)
_e = ev(s, "ALR_IMPORT_HIGH")
check(f"PIN: 11.2 kW for 12 s gives exactly one event, a RAISE at level WARN, no hazard latch (no latch at all) and no critical push ({PIN_WHY})",
      len(_e) == 1 and _e[0]["event"] == "RAISE" and _e[0]["level"] == "WARN" and latches(s) == {"deadman": "off", "hazard": "off", "supervisor": "off", "recovery": "off"} and not pushes(s, "critical"),
      f"{PIN_WHY}. Found: {[(x['event'], x['level']) for x in _e]} {latches(s)} critical pushes {len(pushes(s, 'critical'))}")
done(s)
# the start-up resync reads the level from the sensor attribute: after an automation reload with the import still above 11 kW it lists the rule again as a WARN, never as an ALARM
s = aws()
s.set_state(GP, "11200")
s.advance(20)
_n0 = len(ev(s, "ALR_IMPORT_HIGH"))
s.fire_event("automation_reloaded", {})
s.advance(61)
_again = ev(s, "ALR_IMPORT_HIGH")[_n0:]
check(f"PIN: after an automation reload with 11.2 kW still on, the resync lists the rule again at level WARN, with the key listed, the notice back, no latch and no critical push ({PIN_WHY})",
      len(_again) >= 1 and all(x["level"] == "WARN" for x in _again) and "IMPORT_HIGH" in s.state("input_text.ecco_alert_keys").split(";") and notice(s, "ALR_IMPORT_HIGH") is not None
      and latches(s)["hazard"] == "off" and not pushes(s, "critical"), f"{PIN_WHY}. Found: {[(x['event'], x['level']) for x in _again]} {s.state('input_text.ecco_alert_keys')} {latches(s)}")
done(s)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [13] H2-RS-01
T.section("13 H2-RS-01: the alert latches survive a hard kill (written to disk when they change, turned on again from the dongle's state, never cleared)")
LATCH_HELPERS = [f"input_boolean.ecco_alert_{f}_latched" for f in ("deadman", "hazard", "supervisor", "recovery")]
PERM = "input_boolean.ecco_gentle_unattended_allowed"
PERMISSION_HELPERS = ["input_boolean.ecco_commissioning_session", PERM, "input_boolean.ecco_gentle_automation_enabled", "input_boolean.ecco_free_power_schedule_armed",
                      "input_boolean.ecco_dump_to_grid_schedule_armed"]
_pers = {a["id"]: a for a in DOCS["ecco_alerts"]["automation"]}.get("ecco_alert_latch_persist") or {}
_pt = _pers.get("triggers") or []
check("H2-RS-01: the persist automation exists, mode restart, and triggers on exactly the four latch helpers and the five owner permissions changing to on or to off (and on nothing else)",
      _pers.get("mode") == "restart" and len(_pt) == 1 and _pt[0].get("trigger") == "state" and list(_pt[0].get("entity_id") or []) == LATCH_HELPERS + PERMISSION_HELPERS
      and list(_pt[0].get("to") or []) == ["on", "off"], str(_pt))
_pa = _pers.get("actions") or []
check("H2-RS-01: its actions are a delay of one second and the state-file write with continue_on_error, and nothing else (it sets and clears no latch)",
      len(_pa) == 2 and _pa[0].get("delay") == "00:00:01" and _pa[1].get("action") == SAVE and _pa[1].get("continue_on_error") is True and "data" not in _pa[1] and "target" not in _pa[1], str(_pa))


def pw(**kw):
    """A started world 65 s after the start whose state-file write is recorded: (time, the four latches at that moment)."""
    s = aws(**kw)
    s.saves = []
    s.services[SAVE] = lambda ids, data, _s=s: _s.saves.append((_s.t, latches(_s), {PERM: _s.state(PERM)}))
    return s


EVENT_ALERT = {"key": "ALR_GRID_RETICKED_WHILE_LATCHED", "level": "CRITICAL", "text": "A test of an event alert with no condition sensor behind it.", "event": "REPEAT"}
s = pw()
check("H2-RS-01: a quiet world writes the state file never (nothing changes a latch)", s.saves == [])
s.run_script("ecco_alert_raise", dict(EVENT_ALERT))
t_raise = s.t
s.advance(0.5)
n_half = len(s.saves)
s.advance(1.0)
check("H2-RS-01: an event alert that sets a latch asks for the state-file write one second later, ONCE, and the latch is already on in the stored copy (not before the second is over)",
      n_half == 0 and len(s.saves) == 1 and s.saves[0][1]["hazard"] == "on" and 0.9 <= s.saves[0][0] - t_raise <= 1.6, f"{n_half} {s.saves} {t_raise}")
s.advance(100)
check("H2-RS-01: the escalation loop's own work (repeating pushes, text writes) triggers no further write", len(s.saves) == 1, str(len(s.saves)))
s.run_script("ecco_alert_reset", {"verified_at_display": True})
s.advance(3)
check("H2-RS-01: the owner's reset (several latches off in one action) gives ONE more write and every latch is already off in the stored copy, so a stale latch the owner reset cannot come back after a kill",
      len(s.saves) == 2 and s.saves[1][1] == {"deadman": "off", "hazard": "off", "supervisor": "off", "recovery": "off"}, str(s.saves))
done(s)
s = pw()
s.run_script("ecco_alert_raise", {"key": "ALR_F4_FIRED", "level": "ALARM", "text": "t"})
s.advance(0.3)
s.run_script("ecco_alert_raise", {"key": "ALR_LEASE_OVERDUE", "level": "ALARM", "text": "t", "event": "REPEAT"})        # a latch of ANOTHER family: a second change of state inside the second
s.advance(3)
check("H2-RS-01: two latch changes inside the second (hazard, then recovery) give ONE write (mode restart) that already holds both", len(s.saves) == 1 and s.saves[0][1]["hazard"] == "on" and s.saves[0][1]["recovery"] == "on", str(s.saves))
done(s)
# the owner's permissions are written the same way: a revoked unattended allowance must not come back ON after a hard kill
s = pw()
s.set_state(PERM, "on")
s.advance(2)
n_on = len(s.saves)
s.set_state(PERM, "off")
s.advance(2)
check("H2-RS-01: an owner permission turned ON and then OFF is written to disk each time, one second later, and the stored copy already holds OFF (a revoked unattended allowance cannot come back ON after a hard kill)",
      n_on == 1 and s.saves[0][2][PERM] == "on" and len(s.saves) == 2 and s.saves[1][2][PERM] == "off", str(s.saves))
done(s)
# a state-file write that does not exist (an older Home Assistant) or fails must change nothing else: the alert, its latch and its push all happen, and only the persist run is aborted
s = W.wp2_world(*NAMES)
s.services.pop(SAVE, None)                # the model registers the service by default since ramp25 round 3: take it away again for this case
s.advance(65)
s.run_script("ecco_alert_raise", dict(EVENT_ALERT))
s.advance(75)
check("H2-RS-01: without the state-file service the alert still latches and its critical push repeats; the only trace is the aborted persist run",
      latches(s)["hazard"] == "on" and len(pushes(s, "critical")) >= 3 and any("ServiceNotFound" in w for w in s.warnings), f"{latches(s)} {len(pushes(s, 'critical'))} {s.warnings[:3]}")
ALL_CALLS.extend(s.service_log)         # not done(s): this world leaves the state-file service unregistered ON PURPOSE, so its unregistered-service record is not a model fault
# the start-up resync turns the latch of a still-true, ACKNOWLEDGED alarm on again: after a hard kill the stored copy of the latch can be older than the alert
s = pw()
s.set_state(LEASEOD, "on")
s.advance(2)
ACK(s)
s.advance(40)
check("H2-RS-01: before the kill the latch of the recovery family is on (a lease-overdue alarm, acknowledged)", latches(s)["recovery"] == "on" and latches(s)["hazard"] == "off")
s.set_state("input_boolean.ecco_alert_recovery_latched", "off")       # what the old copy of the stored state says after a hard kill
n_push = len(pushes(s, "critical"))
s.notifications.clear()
s.fire_event("automation_reloaded", {})
s.advance(70)
check("H2-RS-01: after the resync the latch is ON again, from the dongle's state, with no new critical push and no new loop (the alarm had been acknowledged); only its own family is turned on",
      latches(s) == {"deadman": "off", "hazard": "off", "supervisor": "off", "recovery": "on"} and len(pushes(s, "critical")) == n_push and "LEASE_OVERDUE" in s.state("input_text.ecco_alert_keys").split(";"), f"{latches(s)} {n_push} {len(pushes(s, 'critical'))}")
check("H2-RS-01: and that change is written to disk too", s.saves and s.saves[-1][1]["recovery"] == "on", str(s.saves[-2:]))
done(s)
# the family follows the alert: a dongle-flag alarm (hazard family) acknowledged, its latch lost, comes back as the hazard latch only
s = pw()
s.set_state("binary_sensor.ecco_gentle_alert_operator", "on")
s.advance(2)
ACK(s)
s.advance(40)
s.set_state("input_boolean.ecco_alert_hazard_latched", "off")
s.fire_event("automation_reloaded", {})
s.advance(70)
check("H2-RS-01: a dongle-flag alarm (hazard family) whose latch was lost comes back as the hazard latch only", latches(s) == {"deadman": "off", "hazard": "on", "supervisor": "off", "recovery": "off"}, str(latches(s)))
done(s)
# NEVER cleared: a latch whose condition has gone (an event alert, or a level alert the dongle no longer reports) stays on through the resync, and so does one the dongle still holds
s = pw()
s.run_script("ecco_alert_raise", dict(EVENT_ALERT))
s.advance(2)
ACK(s)
s.advance(40)
s.set_state(LEASEOD, "on")
s.advance(2)
ACK(s)
s.advance(2)
s.set_state(LEASEOD, "off")
s.advance(2)
s.fire_event("automation_reloaded", {})
s.advance(70)
check("H2-RS-01: the resync never clears a latch: the event alert's hazard latch and the recovery latch of an alarm whose condition is gone both stay on until the owner's reset",
      latches(s)["hazard"] == "on" and latches(s)["recovery"] == "on", str(latches(s)))
check("H2-RS-01: no write after the resync asked for a latch to be off (every stored copy keeps the latches that were on)", all(sv[1]["hazard"] == "on" for sv in s.saves), str(s.saves))
done(s)
# a WARN or an INFO whose condition is on never gets a latch from the quiet path (it has none)
s = pw()
s.set_state(LEASEOD, "on")
s.advance(2)
ACK(s)
s.advance(40)
s.set_state("input_boolean.ecco_alert_recovery_latched", "off")
s.set_state(GP, "10700")
s.advance(130)
s.fire_event("automation_reloaded", {})
s.advance(70)
check("H2-RS-01: the latch is turned on only for an ALARM or CRITICAL: the 10.5 kW WARN that is open at the resync adds no latch of its own", latches(s)["hazard"] == "off" and latches(s)["recovery"] == "on", str(latches(s)))
done(s)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [14] D10
T.section("14 D10: phone alarms for a Dump to Grid that did not end, a dongle lost during a Dump, and tonight's cheap charge switched off")
DG_ACT, DG_OP, DG_SNAP = f"binary_sensor.{D}_dump_to_grid_active", f"binary_sensor.{D}_dump_to_grid_operation_in_progress", f"binary_sensor.{D}_dump_to_grid_snapshot_valid"
FP_ACT, FP_OP, FP_SNAP = f"binary_sensor.{D}_free_power_active", f"binary_sensor.{D}_free_power_operation_in_progress", f"binary_sensor.{D}_free_power_snapshot_valid"
DG_ENDS, TELE = f"sensor.{D}_dump_to_grid_ends_at", f"binary_sensor.{D}_telemetry_online"
# the owner-facing texts, written here and not read from the package: plain English, ASCII, at most 200 characters, no advice to END, Force, Accept, START or raise anything.
# 26 Dec 2026: the inverter words are the FINAL EMERGENCY WORDING, read from the owner's photographs of his own inverter (gear icon, SYSTEM MODE, System1 tab for the export page, System2 tab for the timer table), in the
# short form that fits a phone alarm; the vendor app is not named (the logger stick that served the app was retired, 14 Dec 2026) and no project option name (Allow Export, Essentials, Zero Export of register 244) is told as a screen word.
# Owner decision D-10 (26 Dec ~17:00 UTC, P95R2-1): the System1 texts say 'Normal setting, not export off' (they put the normal solar-export setting back; they are not an export-off switch), and the System2 texts name the Grid box
# (ticked or NOT ticked) and the SOC target (a percent figure, written 'SOC N percent' in a phone alarm) separately, never as one setting. d10_problems() below states those rules once, for every alarm text; the three package texts are read
# from the package itself and must pass it, and the old forms of the first draft must fail it (negative controls).
NE_TEXT = "Dump to Grid is 15 min past its end; stop failed. Inverter: gear icon, SYSTEM MODE, System1. Normal setting, not export off: Zero Export and Solar Export ticked, Limit to Load Only NOT ticked. OK."
DL_TEXT = "Dongle lost 5 min in Dump to Grid; sale may go on. Inverter: gear icon, SYSTEM MODE, System1. Normal setting, not export off: Zero Export and Solar Export ticked, Limit to Load Only NOT ticked. OK."
NC_TEXT = "A Grid box is still NOT ticked after a stop, so tonight's cheap charge may not run. Open the Recovery panel, then the inverter: gear icon, SYSTEM MODE, System2. Night charge row: Grid box ticked."
for _k, _x in (("ALR_DUMP_NOT_ENDED", NE_TEXT), ("ALR_DUMP_DONGLE_LOST", DL_TEXT), ("ALR_NIGHT_CHARGE_OFF", NC_TEXT)):
    check(f"D10: the text of {_k} is plain ASCII within 200 characters and advises no END, Force, Accept, START or raising", W.text_problems(_x) == [], str(W.text_problems(_x)))
check("D10: nothing here lowers or replaces an existing level: the 5 minute WARN ALR_DUMP_OVERDUE is not defined in this package (it stays in its own file) and the ALARM ALR_BASELINE_TICK_OVERDUE is still an ALARM",
      "ALR_DUMP_OVERDUE" not in FILES["ecco_alerts"].replace("ALR_DUMP_OVERDUE of ecco_session_outcome_alerts.yaml", "") and tpl["ecco_alert_cond_baseline_overdue"]["attributes"]["level"] == "ALARM")


def dump_not_ended_drive(late_s, active="on"):
    def f(s):
        s.set_state(DG_ENDS, W.S.local_str(s.t - late_s))
        s.set_state(DG_ACT, active)
    return f


case("Dump to Grid not ended (D10)", dump_not_ended_drive(960), "ALR_DUMP_NOT_ENDED", "ALARM", "hazard",
     near_misses=[dump_not_ended_drive(600), dump_not_ended_drive(960, "off"), dump_not_ended_drive(960, "unavailable"),
                  setv((DG_ENDS, "Inactive"), (DG_ACT, "on")), setv((DG_ENDS, "Active - end time unavailable"), (DG_ACT, "on")), setv((DG_ENDS, "unknown"), (DG_ACT, "on")),
                  setv((DG_ENDS, "2026-13-45 99:99:99"), (DG_ACT, "on"))],
     clear=setv((DG_ACT, "off")))
s = aw()
dump_not_ended_drive(800)(s)
s.advance(30)
check("D10: 800 s after the planned end (inside the 15 minutes) nothing is raised", ev(s, "ALR_DUMP_NOT_ENDED") == [])
s.advance(130)
check("D10: and the first minute after the 15 minutes (900 s) is passed it is raised", len(ev(s, "ALR_DUMP_NOT_ENDED", "RAISE")) == 1, str(ev(s, "ALR_DUMP_NOT_ENDED")[:1]))
done(s)
s = aw()
dump_not_ended_drive(960)(s)
s.advance(0.5)
check("D10: ALR_DUMP_NOT_ENDED carries the agreed text word for word and is an ALARM with a critical push", [e["text"] for e in ev(s, "ALR_DUMP_NOT_ENDED", "RAISE")] == [NE_TEXT]
      and any("DUMP_NOT_ENDED" in c[3].get("title", "") for c in pushes(s, "critical")), str([e["text"] for e in ev(s, "ALR_DUMP_NOT_ENDED")]))
s.advance(130)
dump_not_ended_drive(1200)(s)
s.run_script("ecco_alert_reset", {"verified_at_display": True})
s.advance(3)
check("D10: the owner's reset REFUSES while the Dump is still on more than 15 minutes after its planned end (nothing is cleared)", latches(s)["hazard"] == "on" and "DUMP_NOT_ENDED" in s.state("input_text.ecco_alert_keys").split(";"), f"{latches(s)} {s.state('input_text.ecco_alert_keys')}")
s.set_state(DG_ACT, "off")
s.advance(70)
s.run_script("ecco_alert_reset", {"verified_at_display": True})
s.advance(3)
check("D10: and accepts it once the Dump has ended: the latch is cleared and its notice dismissed", latches(s)["hazard"] == "off" and notice(s, "ALR_DUMP_NOT_ENDED") is None, f"{latches(s)}")
done(s)
# an acknowledged alarm whose condition is still on is listed again after a reload without ringing, and its latch comes back (H2-RS-01)
s = aws()
dump_not_ended_drive(960)(s)
s.advance(2)
ACK(s)
s.advance(40)
s.set_state("input_boolean.ecco_alert_hazard_latched", "off")
n_push = len(pushes(s, "critical"))
s.fire_event("automation_reloaded", {})
s.advance(70)
check("D10: a Dump that is still not ended is listed again by the start-up resync (key, notice, latch) without a new critical push when it had been acknowledged",
      "DUMP_NOT_ENDED" in s.state("input_text.ecco_alert_keys").split(";") and notice(s, "ALR_DUMP_NOT_ENDED") is not None and latches(s)["hazard"] == "on" and len(pushes(s, "critical")) == n_push, f"{latches(s)} {n_push} {len(pushes(s, 'critical'))}")
done(s)


def aw_at(t0, docs=None):
    """A world that starts at t0 (the model's local zone is UTC+1: START is 13:00 local). `docs` maps a package name to a (mutated) parsed document used instead of the file."""
    sim = W.Sim(t0=t0)
    sim.load(*[copy.deepcopy(docs[n]) if docs and n in docs else str(PK / f"{n}.yaml") for n in NAMES])
    for eid, val in W.NORMAL.items():
        sim.states.setdefault(eid, (val, {}))
    sim.services["notify.mobile_app_OWNER_PHONE"] = True
    sim.services.setdefault(SAVE, True)
    sim.start()
    sim.settle()
    return sim


# H2-RS-01 negative controls: the same three facts are measured on the package and on mutated copies of it; every mutant must lose at least one of them
def rs01_facts(docs=None):
    s = aw_at(W.START, docs)
    s.services.setdefault(SAVE, True)
    s.saves = []
    s.services[SAVE] = lambda ids, data, _s=s: _s.saves.append((_s.t, latches(_s), {PERM: _s.state(PERM)}))
    s.advance(65)
    out = {}
    s.set_state(LEASEOD, "on")
    s.advance(2)
    ACK(s)
    s.advance(40)
    s.set_state("input_boolean.ecco_alert_recovery_latched", "off")          # the old copy a hard kill leaves behind
    s.fire_event("automation_reloaded", {})
    s.advance(70)
    out["the resync turns the acknowledged alarm's latch on again"] = latches(s)["recovery"] == "on"
    s.saves.clear()
    s.run_script("ecco_alert_reset", {"verified_at_display": True})
    s.advance(3)
    out["the reset is written to disk with every latch off"] = bool(s.saves) and s.saves[-1][1] == {"deadman": "off", "hazard": "off", "supervisor": "off", "recovery": "off"}
    s.saves.clear()
    s.set_state(PERM, "on")
    s.advance(2)
    s.set_state(PERM, "off")
    s.advance(2)
    out["a revoked owner permission is written to disk with the value off"] = bool(s.saves) and s.saves[-1][2][PERM] == "off"
    s.saves.clear()
    s.run_script("ecco_alert_raise", {"key": "ALR_F4_FIRED", "level": "ALARM", "text": "t"})
    s.advance(0.3)
    s.run_script("ecco_alert_raise", {"key": "ALR_LEASE_OVERDUE", "level": "ALARM", "text": "t", "event": "REPEAT"})            # a second latch (recovery family) inside the same second
    s.advance(3)
    out["two changes inside the second give one write that already holds both latches"] = len(s.saves) == 1 and s.saves[0][1]["hazard"] == "on" and s.saves[0][1]["recovery"] == "on"
    return out


_rs_real = rs01_facts()
check("H2-RS-01: the three facts hold on the package (resync turns the latch on, the reset is written, one write per burst)", all(_rs_real.values()), str(_rs_real))


def _mut_scripts_no_quiet_latch():
    d = copy.deepcopy(DOCS["ecco_alert_scripts"])
    seq = d["script"]["ecco_alert_raise"]["sequence"]
    for step in seq:
        if isinstance(step, dict) and step.get("then") and any(isinstance(x, dict) and x.get("stop") == "quiet re-list" for x in step["then"]):
            step["then"] = [x for x in step["then"] if not (isinstance(x, dict) and "if" in x)]
    return {"ecco_alert_scripts": d}


def _mut_alerts(fn):
    d = copy.deepcopy(DOCS["ecco_alerts"])
    a = next(x for x in d["automation"] if x["id"] == "ecco_alert_latch_persist")
    fn(d, a)
    return {"ecco_alerts": d}


_RS_MUTANTS = {
    "the quiet re-list of the resync does not turn the latch on": _mut_scripts_no_quiet_latch(),
    "the persist automation reacts to a latch turning ON only (the reset is not written)": _mut_alerts(lambda d, a: a["triggers"][0].__setitem__("to", ["on"])),
    "the persist automation does not wait (every change is a write of its own)": _mut_alerts(lambda d, a: a["actions"].pop(0)),
    "the persist automation is gone": _mut_alerts(lambda d, a: d["automation"].remove(a)),
    "the persist automation names only the four latches (a revoked owner permission is not written)": _mut_alerts(lambda d, a: a["triggers"][0].__setitem__("entity_id", a["triggers"][0]["entity_id"][:4])),
}
for _label, _docs in _RS_MUTANTS.items():
    _f = rs01_facts(_docs)
    check(f"H2-RS-01 negative control: a fact is LOST when {_label} (lost: {[k for k, v in _f.items() if not v]})", not all(_f.values()))

# tonight's cheap charge: the dongle's baseline-tick-overdue flag still on from noon (10 minutes), after the ALARM that already rings for it
s = aws()                                   # 13:01 local, the 60 s start-up resync is over (it would list the baseline alarm a second time)
s.set_state(BT, "on")
s.advance(9 * 60)
n_first = len(ev(s, "ALR_BASELINE_TICK_OVERDUE", "RAISE"))
check("D10: the existing ALARM ALR_BASELINE_TICK_OVERDUE still rings at once and the night-charge alarm waits for 10 minutes", n_first == 1 and ev(s, "ALR_NIGHT_CHARGE_OFF") == [], f"{n_first} {ev(s, 'ALR_NIGHT_CHARGE_OFF')}")
s.advance(2 * 60)
got = ev(s, "ALR_NIGHT_CHARGE_OFF", "RAISE")
check("D10: after 10 minutes with the flag on in the afternoon ALR_NIGHT_CHARGE_OFF is raised ONCE as an ALARM with the agreed text, a critical push and the hazard latch",
      len(got) == 1 and got[0]["level"] == "ALARM" and got[0]["text"] == NC_TEXT and latches(s)["hazard"] == "on" and any("NIGHT_CHARGE_OFF" in c[3].get("title", "") for c in pushes(s, "critical")), str(got[:1]))
check("D10: the baseline alarm is unchanged: still one RAISE, level ALARM, its own text, recovery latch", len(ev(s, "ALR_BASELINE_TICK_OVERDUE", "RAISE")) == 1 and ev(s, "ALR_BASELINE_TICK_OVERDUE", "RAISE")[0]["level"] == "ALARM"
      and ev(s, "ALR_BASELINE_TICK_OVERDUE", "RAISE")[0]["text"] == CONTRACT["ALR_BASELINE_TICK_OVERDUE"][1] and latches(s)["recovery"] == "on")
s.set_state(BT, "off")
s.advance(70)
check("D10: it clears (CLEAR event, notice dismissed) when the dongle's flag goes off and the latch stays for the owner's reset", len(ev(s, "ALR_NIGHT_CHARGE_OFF", "CLEAR")) == 1 and notice(s, "ALR_NIGHT_CHARGE_OFF") is None and latches(s)["hazard"] == "on")
done(s)
s = aw_at(W.START - 6 * 3600)               # 07:00 local
s.advance(65)
s.set_state(BT, "on")
s.advance(30 * 60)
check("D10: in the morning (before noon) the flag alone raises only the existing baseline alarm: no night-charge alarm", ev(s, "ALR_NIGHT_CHARGE_OFF") == [] and len(ev(s, "ALR_BASELINE_TICK_OVERDUE", "RAISE")) == 1, str(ev(s, "ALR_NIGHT_CHARGE_OFF")[:1]))
s.advance(5 * 3600)                         # until 12:30 local: noon + 10 minutes has passed
check("D10: the same flag, still on, raises it ten minutes after noon", len(ev(s, "ALR_NIGHT_CHARGE_OFF", "RAISE")) == 1, str(ev(s, "ALR_NIGHT_CHARGE_OFF")[:2]))
done(s)
s = aw()
s.set_state(BT, "on")
s.advance(9 * 60)
s.set_state(BT, "off")
s.advance(30 * 60)
check("D10: a flag that goes off inside the 10 minutes raises no night-charge alarm", ev(s, "ALR_NIGHT_CHARGE_OFF") == [])
done(s)

# the dongle lost while Dump to Grid was reported on: ONE alarm after 5 minutes, in the cases of ecco_dongle_lost_alert.yaml
def dgl_world(**kw):
    s = aws(**kw)
    for e, v in ((DG_ACT, "on"), (DG_OP, "off"), (DG_SNAP, "off"), (FP_ACT, "off"), (FP_OP, "off"), (FP_SNAP, "off")):
        s.set_state(e, v)
    s.advance(5)
    return s


def drop(s, flags=(DG_ACT, DG_OP, DG_SNAP), tel="unavailable"):
    for e in flags:
        s.set_state(e, "unavailable")
    s.set_state(TELE, tel)


s = dgl_world()
drop(s)
s.advance(4 * 60 + 50)
check("D10: the dongle lost during a Dump raises nothing from this alarm before 5 minutes", ev(s, "ALR_DUMP_DONGLE_LOST") == [], str(ev(s, "ALR_DUMP_DONGLE_LOST")))
s.advance(30)
got = ev(s, "ALR_DUMP_DONGLE_LOST", "RAISE")
check("D10: after 5 minutes it raises ONE ALARM with the agreed text, a critical push, a notice and the hazard latch", len(got) == 1 and got[0]["level"] == "ALARM" and got[0]["text"] == DL_TEXT
      and any("DUMP_DONGLE_LOST" in c[3].get("title", "") for c in pushes(s, "critical")) and notice(s, "ALR_DUMP_DONGLE_LOST") is not None and latches(s)["hazard"] == "on", str(got[:1]))
check("D10: the generic dongle alarm after 60 s is unchanged (this one is in addition to it)", len(ev(s, "ALR_DONGLE_UNAVAILABLE", "RAISE")) == 1 and ev(s, "ALR_DONGLE_UNAVAILABLE", "RAISE")[0]["level"] == "ALARM")
s.advance(600)
check("D10: it is raised once, not again by the long loss", len(ev(s, "ALR_DUMP_DONGLE_LOST", "RAISE")) == 1)
for e in (TELE, DG_ACT, DG_OP, DG_SNAP):
    s.set_state(e, "on" if e in (TELE, DG_ACT) else "off")
s.advance(2)
check("D10: when the dongle is back it is CLEARED (event, notice dismissed) and the latch stays for the owner's reset", len(ev(s, "ALR_DUMP_DONGLE_LOST", "CLEAR")) == 1 and notice(s, "ALR_DUMP_DONGLE_LOST") is None and latches(s)["hazard"] == "on", str(latches(s)))
done(s)
s = dgl_world()
drop(s)
s.advance(120)
for e in (TELE, DG_ACT):
    s.set_state(e, "on")
for e in (DG_OP, DG_SNAP):
    s.set_state(e, "off")
s.advance(10 * 60)
check("D10: a loss that ends inside the 5 minutes raises nothing, and its return gives no CLEAR event (the key was never listed)", ev(s, "ALR_DUMP_DONGLE_LOST") == [], str(ev(s, "ALR_DUMP_DONGLE_LOST")))
done(s)
s = dgl_world()
drop(s)
s.advance(60)
for e in (DG_ACT, DG_OP, DG_SNAP):
    s.set_state(e, "off")                    # the dongle reports the lease over while its telemetry is still down
s.advance(10 * 60)
check("D10: a Dump reported over (all three flags readable and off) ends the wait: nothing is raised", ev(s, "ALR_DUMP_DONGLE_LOST") == [], str(ev(s, "ALR_DUMP_DONGLE_LOST")))
done(s)
s = dgl_world()
s.set_state(TELE, "off")                     # the dongle is alive but cannot read the inverter, a Dump flag still reads on
s.advance(5 * 60 + 10)
check("D10: telemetry off while a Dump flag reads on raises it after 5 minutes", len(ev(s, "ALR_DUMP_DONGLE_LOST", "RAISE")) == 1, str(ev(s, "ALR_DUMP_DONGLE_LOST")))
done(s)
# DEF-R4: only the telemetry flag goes unavailable (no Dump flag changes: they all keep their readings, a Dump flag still reads on): the telemetry_gone trigger alone starts the 5 minutes
s = dgl_world()
s.set_state(TELE, "unavailable")
s.advance(4 * 60 + 50)
check("D10: telemetry going unavailable ALONE while a Dump flag reads on raises nothing from this alarm before 5 minutes", ev(s, "ALR_DUMP_DONGLE_LOST") == [], str(ev(s, "ALR_DUMP_DONGLE_LOST")))
s.advance(30)
got = ev(s, "ALR_DUMP_DONGLE_LOST", "RAISE")
check("D10: and it raises ONE ALARM after 5 minutes (the telemetry_gone trigger)", len(got) == 1 and got[0]["level"] == "ALARM" and got[0]["text"] == DL_TEXT and latches(s)["hazard"] == "on", str(got[:1]))
done(s)


def _dgl_tele_alone(docs=None):
    """The same case on a copy of the packages: how many ALR_DUMP_DONGLE_LOST raises after 5 minutes of telemetry unavailable alone."""
    s = aw_at(W.START, docs)
    s.advance(65)
    for e, v in ((DG_ACT, "on"), (DG_OP, "off"), (DG_SNAP, "off"), (FP_ACT, "off"), (FP_OP, "off"), (FP_SNAP, "off")):
        s.set_state(e, v)
    s.advance(5)
    s.set_state(TELE, "unavailable")
    s.advance(5 * 60 + 10)
    n = len(ev(s, "ALR_DUMP_DONGLE_LOST", "RAISE"))
    done(s)
    return n


def _mut_no_telemetry_gone():
    d = copy.deepcopy(DOCS["ecco_alerts"])
    a = next(x for x in d["automation"] if x["id"] == "ecco_alert_dump_dongle_lost")
    before = len(a["triggers"])
    a["triggers"] = [x for x in a["triggers"] if x.get("id") != "telemetry_gone"]
    assert len(a["triggers"]) == before - 1
    return {"ecco_alerts": d}


_tele_real, _tele_mut = _dgl_tele_alone(), _dgl_tele_alone(_mut_no_telemetry_gone())
check("D10 negative control: the telemetry-alone case DISCRIMINATES (one raise on the package, none when the telemetry_gone trigger is removed)", _tele_real == 1 and _tele_mut == 0, f"{_tele_real} {_tele_mut}")
s = aws()
for e in (DG_ACT, DG_OP, DG_SNAP, FP_ACT, FP_OP, FP_SNAP):
    s.set_state(e, "off")
s.advance(5)
drop(s, flags=(DG_ACT, DG_OP, DG_SNAP, FP_ACT, FP_OP, FP_SNAP))
s.advance(10 * 60)
check("D10: a dongle lost with no Dump flag ever reading on (a change from off) raises nothing from this alarm", ev(s, "ALR_DUMP_DONGLE_LOST") == [], str(ev(s, "ALR_DUMP_DONGLE_LOST")))
done(s)
s = aws()
for e in (DG_ACT, DG_OP, DG_SNAP, FP_OP, FP_SNAP):
    s.set_state(e, "off")
s.set_state(FP_ACT, "on")
s.advance(5)
drop(s, flags=(FP_ACT, FP_OP, FP_SNAP, DG_ACT, DG_OP, DG_SNAP))
s.advance(10 * 60)
check("D10: a dongle lost during FREE POWER only (no Dump flag on) raises nothing from this alarm (the persistent notice of ecco_dongle_lost_alert.yaml covers it)", ev(s, "ALR_DUMP_DONGLE_LOST") == [], str(ev(s, "ALR_DUMP_DONGLE_LOST")))
done(s)
s = dgl_world()
dpk = {a["id"]: a for a in DOCS["ecco_alerts"]["automation"]}
check("D10: both new automations only ever call script.ecco_alert_raise (no control call of any kind)", all(act.get("action") == "script.ecco_alert_raise" for aid in ("ecco_alert_dump_dongle_lost", "ecco_alert_dump_dongle_lost_clear")
      for act in dpk[aid]["actions"] if "action" in act), "")
done(s)
check("D10: the owner's reset list dismisses the three new notices and the resync list names the two new condition sensors",
      all(f"            - {k}\n" in FILES["ecco_alert_scripts"] for k in ("ALR_DUMP_NOT_ENDED", "ALR_DUMP_DONGLE_LOST", "ALR_NIGHT_CHARGE_OFF"))
      and "- binary_sensor.ecco_alert_cond_dump_not_ended\n" in FILES["ecco_alerts"] and "- binary_sensor.ecco_alert_cond_night_charge_off\n" in FILES["ecco_alerts"])

# --- round 3 (26 Dec 2026, DEFECTS_FOUND item 3): the Free Power twin of the dongle-lost phone alarm. The words are the FINAL EMERGENCY WORDING of 26 Dec 2026 (the System2 tab: the night charge row has the Grid box ticked AND an SOC target
# of 100 percent, every other row has the Grid box NOT ticked AND an SOC target of 0 percent), the same facts as the persistent notice of ecco_dongle_lost_alert.yaml. Unticking the Grid box on the night charge row would also switch off tonight's cheap charge, so it is not advised.
FL_KEY = "ALR_FREE_POWER_DONGLE_LOST"
FL_TEXT = "Dongle lost in Free Power; grid charge may go on. Inverter: gear icon, SYSTEM MODE, System2. Night charge row: Grid box ticked, SOC 100 percent. Other rows: Grid box NOT ticked, SOC 0 percent. OK."
check("FPL: the text of ALR_FREE_POWER_DONGLE_LOST is plain ASCII within 200 characters, advises no END, Force, Accept, START or raising, names no vendor app and no project option, and carries the final inverter wording (D-10: says the grid charge may go on, gear icon, SYSTEM MODE, System2, the night charge row with the Grid box ticked and SOC 100 percent, the other rows with the Grid box NOT ticked and SOC 0 percent, and the action word OK)",
      W.text_problems(FL_TEXT) == [] and "app" not in FL_TEXT.lower().replace("happen", "").split() and not any(s in FL_TEXT for s in ("Allow Export", "Essentials", "time-of-use", "inverter display"))
      and all(s in FL_TEXT for s in ("gear icon, SYSTEM MODE, System2", "grid charge may go on", "Night charge row: Grid box ticked, SOC 100 percent.", "Other rows: Grid box NOT ticked, SOC 0 percent.", " OK.")) and len(FL_TEXT) <= 200, str(W.text_problems(FL_TEXT)))
check("D10 and FPL: the Dump texts and the night charge text carry the final inverter wording: System1 with Normal setting, not export off, Zero Export and Solar Export ticked and Limit to Load Only NOT ticked for a Dump, System2 with the Grid box for the night charge, and none names an export mode, an option of register 244 or the display words of the draft",
      all("gear icon, SYSTEM MODE, System1. Normal setting, not export off: Zero Export and Solar Export ticked, Limit to Load Only NOT ticked. OK." in t_ for t_ in (NE_TEXT, DL_TEXT)) and "System2" in NC_TEXT and "SYSTEM MODE" in NC_TEXT and "Night charge row: Grid box ticked." in NC_TEXT
      and not any(s in t_ for t_ in (NE_TEXT, DL_TEXT, NC_TEXT, FL_TEXT) for s in ("export mode", "Allow Export", "Essentials", "inverter display now", "vendor app")), "")


# D-10 (P95R2-1): the wording rules of the owner decision of 26 Dec ~17:00 UTC, stated once for every alarm text. kind: "dump" (the System1 page), "fp" (the System2 timer table, a Free Power loss) or "nc" (the System2 night charge row).
def d10_problems(kind, text):
    out = list(W.text_problems(text))
    if any(s in text for s in ("Grid ticked", "Grid at", "at 100 percent", "rows 0 percent", "Fix any")):
        out.append("the first draft's words: Grid ticked / Grid at / at 100 percent / rows 0 percent / Fix any")
    if "gear icon, SYSTEM MODE" not in text or (kind != "nc" and not text.rstrip().endswith(" OK.")):
        out.append("the way to the page or the OK is missing")
    if kind == "dump":
        if "System1." not in text or "Normal setting, not export off: Zero Export and Solar Export ticked, Limit to Load Only NOT ticked." not in text:
            out.append("System1 words: Normal setting, not export off, the normal ticks")
    if kind == "fp":
        if "System2." not in text or "Night charge row: Grid box ticked, SOC 100 percent." not in text or "Other rows: Grid box NOT ticked, SOC 0 percent." not in text or "grid charge may go on" not in text:
            out.append("System2 words: the Grid box and the SOC target named separately, per row kind")
    if kind == "nc":
        if "System2." not in text or "Night charge row: Grid box ticked." not in text or "Grid box is still NOT ticked" not in text:
            out.append("night charge words: Grid box")
    return out


_d10_auto = {x["id"]: x for x in DOCS["ecco_alerts"]["automation"]}
_D10_REAL = (("dump", tpl["ecco_alert_cond_dump_not_ended"]["attributes"]["text"]), ("dump", _d10_auto["ecco_alert_dump_dongle_lost"]["actions"][-1]["data"]["text"]),
             ("fp", _d10_auto["ecco_alert_free_power_dongle_lost"]["actions"][-1]["data"]["text"]), ("nc", tpl["ecco_alert_cond_night_charge_off"]["attributes"]["text"]))
check("D-10 (P95R2-1): the four texts the PACKAGE carries (read from ecco_alerts.yaml, not from this suite) pass the wording rules: at most 200 plain ASCII characters; Grid box and SOC target named separately; System1 says Normal setting, not export off",
      all(d10_problems(k_, x_) == [] for k_, x_ in _D10_REAL) and [len(x_) for k_, x_ in _D10_REAL] == [len(NE_TEXT), len(DL_TEXT), len(FL_TEXT), len(NC_TEXT)] and max(len(x_) for k_, x_ in _D10_REAL) <= 200,
      str([(k_, d10_problems(k_, x_), len(x_)) for k_, x_ in _D10_REAL]))
check("D-10 (P95R2-1): the lengths of the three owner-given phone alarms are 196, 196 and 197 characters",
      (len(NE_TEXT), len(FL_TEXT), len(DL_TEXT)) == (196, 196, 197), str((len(NE_TEXT), len(FL_TEXT), len(DL_TEXT))))
_D10_OLD = (
    ("fp", "Dongle lost in Free Power; grid charge may go on. Inverter now: gear icon, SYSTEM MODE, System2. Grid ticked at 100 percent on the night charge row only, other rows 0 percent. Fix any row, press OK."),
    ("dump", "Dump to Grid is 15 minutes past its end; its stop failed. Inverter now: gear icon, SYSTEM MODE, System1. Zero Export and Solar Export ticked, Limit to Load Only NOT ticked. Fix any box, press OK."),
    ("dump", "Dongle lost 5 minutes during Dump to Grid; the sale may go on. Inverter now: gear icon, SYSTEM MODE, System1. Zero Export and Solar Export ticked, Limit to Load Only NOT ticked. Fix any box, press OK."),
    ("nc", "A Grid charge tick is still off after a stop, so tonight's cheap charge may not run. Open the Recovery panel, then check the inverter: gear icon, SYSTEM MODE, System2, night charge row Grid ticked."),
    ("fp", FL_TEXT.replace("Night charge row: Grid box ticked, SOC 100 percent.", "Night charge row: Grid ticked at 100 percent.")),
    ("fp", FL_TEXT.replace("Other rows: Grid box NOT ticked, SOC 0 percent.", "Other rows 0 percent.")),
    ("fp", FL_TEXT.replace("Other rows: Grid box NOT ticked, SOC 0 percent. OK.", "Other rows: Grid box NOT ticked, SOC 0 percent.").replace("gear icon, SYSTEM MODE", "gear icon")),
    ("dump", NE_TEXT.replace("Normal setting, not export off: ", "")),
    ("dump", DL_TEXT.replace("not export off: ", "")),
    ("dump", NE_TEXT.replace(" OK.", " Fix any box, press OK.")),
    ("nc", NC_TEXT.replace("Grid box ticked.", "Grid ticked.")),
    ("nc", NC_TEXT.replace("A Grid box is still NOT ticked", "A Grid charge tick is still off")),
)
for _i, (_k, _x) in enumerate(_D10_OLD):
    check(f"D-10 negative control {_i}: the first-draft or damaged text of kind {_k} is refused by the wording rules ({_x[:50]}...)", d10_problems(_k, _x) != [], str(d10_problems(_k, _x)))

def fpl_world(docs=None, dump=False):
    s = aw_at(W.START, docs)
    s.advance(65)
    for e, v in ((FP_ACT, "off" if dump else "on"), (FP_OP, "off"), (FP_SNAP, "off"), (DG_ACT, "on" if dump else "off"), (DG_OP, "off"), (DG_SNAP, "off")):
        s.set_state(e, v)
    s.advance(5)
    return s


def fpl_facts(docs=None, stop_on_loss=False):
    """{fact: held} for the Free Power twin, on the package or on a mutated copy of it (docs). With stop_on_loss the run ends at the first lost fact (a mutant needs to lose only one)."""
    out, real = {}, docs is None

    def fin(s):
        if real:
            done(s)
    s = fpl_world(docs)
    drop(s, flags=(FP_ACT, FP_OP, FP_SNAP))
    s.advance(4 * 60 + 50)
    out["a dongle lost during Free Power raises nothing from this alarm before 5 minutes"] = ev(s, FL_KEY) == []
    s.advance(30)
    got = ev(s, FL_KEY, "RAISE")
    out["after 5 minutes ONE ALARM with the agreed text, a critical push naming it, a notice and the hazard latch"] = (len(got) == 1 and got[0]["level"] == "ALARM" and got[0]["text"] == FL_TEXT
        and any("FREE_POWER_DONGLE_LOST" in c[3].get("title", "") for c in pushes(s, "critical")) and notice(s, FL_KEY) is not None and latches(s)["hazard"] == "on")
    out["the generic dongle alarm after 60 s is unchanged and the Dump alarm does not ring for a Free Power loss"] = (len(ev(s, "ALR_DONGLE_UNAVAILABLE", "RAISE")) == 1 and ev(s, "ALR_DUMP_DONGLE_LOST") == [])
    s.advance(600)
    out["it is raised once, not again by the long loss"] = len(ev(s, FL_KEY, "RAISE")) == 1
    s.set_state(TELE, "off")                     # a telemetry change that is NOT a return
    s.advance(2)
    out["a telemetry change that is not a return (to off) clears nothing"] = ev(s, FL_KEY, "CLEAR") == [] and notice(s, FL_KEY) is not None
    for e in (TELE, FP_ACT):
        s.set_state(e, "on")
    for e in (FP_OP, FP_SNAP):
        s.set_state(e, "off")
    s.advance(2)
    out["when the dongle is back it is CLEARED (event, notice dismissed) and the hazard latch stays for the owner's reset"] = (len(ev(s, FL_KEY, "CLEAR")) == 1 and notice(s, FL_KEY) is None and latches(s)["hazard"] == "on")
    fin(s)
    if stop_on_loss and not all(out.values()):
        return out
    s = fpl_world(docs)
    drop(s, flags=(FP_ACT, FP_OP, FP_SNAP))
    s.advance(120)
    for e in (TELE, FP_ACT):
        s.set_state(e, "on")
    for e in (FP_OP, FP_SNAP):
        s.set_state(e, "off")
    s.advance(10 * 60)
    out["a loss that ends inside the 5 minutes raises nothing and its return gives no CLEAR (the key was never listed)"] = ev(s, FL_KEY) == []
    fin(s)
    if stop_on_loss and not all(out.values()):
        return out
    s = fpl_world(docs)
    drop(s, flags=(FP_ACT, FP_OP, FP_SNAP))
    s.advance(60)
    for e in (FP_ACT, FP_OP, FP_SNAP):
        s.set_state(e, "off")                    # the dongle reports the lease over while its telemetry is still down
    s.advance(10 * 60)
    out["a Free Power lease reported over (all three flags readable and off) ends the wait: nothing is raised"] = ev(s, FL_KEY) == []
    fin(s)
    if stop_on_loss and not all(out.values()):
        return out
    s = fpl_world(docs)
    s.set_state(TELE, "off")                     # the dongle is alive but cannot read the inverter, a Free Power flag still reads on
    s.advance(5 * 60 + 10)
    out["telemetry off while a Free Power flag reads on raises it after 5 minutes"] = len(ev(s, FL_KEY, "RAISE")) == 1
    fin(s)
    if stop_on_loss and not all(out.values()):
        return out
    s = fpl_world(docs)
    s.set_state(TELE, "unavailable")             # only the telemetry flag goes unavailable (the telemetry_gone trigger alone)
    s.advance(5 * 60 + 10)
    out["telemetry going unavailable ALONE while a Free Power flag reads on raises it after 5 minutes"] = len(ev(s, FL_KEY, "RAISE")) == 1
    fin(s)
    if stop_on_loss and not all(out.values()):
        return out
    s = aw_at(W.START, docs)
    s.advance(65)
    for e in (DG_ACT, DG_OP, DG_SNAP, FP_ACT, FP_OP, FP_SNAP):
        s.set_state(e, "off")
    s.advance(5)
    drop(s, flags=(DG_ACT, DG_OP, DG_SNAP, FP_ACT, FP_OP, FP_SNAP))
    s.advance(10 * 60)
    out["a dongle lost with no Free Power flag ever reading on (a change from off) raises nothing from this alarm"] = ev(s, FL_KEY) == []
    fin(s)
    if stop_on_loss and not all(out.values()):
        return out
    s = fpl_world(docs, dump=True)
    drop(s, flags=(DG_ACT, DG_OP, DG_SNAP, FP_ACT, FP_OP, FP_SNAP))
    s.advance(5 * 60 + 10)
    out["a dongle lost during a DUMP only raises the Dump alarm and not this one"] = ev(s, FL_KEY) == [] and len(ev(s, "ALR_DUMP_DONGLE_LOST", "RAISE")) == 1
    fin(s)
    if stop_on_loss and not all(out.values()):
        return out
    # DEF-R3V-3 (round 3 review): every loss case above starts with the ACTIVE flag on, so a trigger that watched only that flag lost no fact. The lease can be owed with the active flag off: a restore still
    # owed (snapshot_valid on) or an operation in progress (operation_in_progress on). The three flags then go unavailable together with the telemetry: ONE ALARM after 5 minutes.
    for lbl, on_flag in (("a restore still owed (only snapshot_valid on, active off)", FP_SNAP), ("an operation in progress (only operation_in_progress on, active off)", FP_OP)):
        s = aw_at(W.START, docs)
        s.advance(65)
        for e in (FP_ACT, FP_OP, FP_SNAP, DG_ACT, DG_OP, DG_SNAP):
            s.set_state(e, "on" if e == on_flag else "off")
        s.advance(5)
        drop(s, flags=(FP_ACT, FP_OP, FP_SNAP))
        s.advance(4 * 60 + 50)
        quiet = ev(s, FL_KEY) == []
        s.advance(30)
        out[f"a dongle lost while Free Power owes {lbl} raises nothing before 5 minutes and then ONE ALARM"] = quiet and len(ev(s, FL_KEY, "RAISE")) == 1
        fin(s)
        if stop_on_loss and not all(out.values()):
            return out
    # DEF-R3V-4 (round 3 review): the telemetry comes back for 5 s while the three flags are STILL unavailable and is lost again. Telemetry back with the lease flags still lost does not end the 5 minute wait
    # (n.lost == 0 is part of the end rule): ONE ALARM at 5 minutes, none before.
    s = fpl_world(docs)
    drop(s, flags=(FP_ACT, FP_OP, FP_SNAP))
    s.advance(120)
    s.set_state(TELE, "on")
    s.advance(5)
    s.set_state(TELE, "unavailable")
    s.advance(300 - 125 - 5)
    quiet = ev(s, FL_KEY) == []
    s.advance(20)
    out["a 5 second telemetry flap with the three flags still unavailable does not end the wait: nothing before 5 minutes, ONE ALARM at 5 minutes"] = quiet and len(ev(s, FL_KEY, "RAISE")) == 1
    fin(s)
    return out


_fpl_real = fpl_facts()
for _name, _ok in _fpl_real.items():
    check(f"FPL: {_name}", _ok)


def _fpl_mut(old, new):
    t = FILES["ecco_alerts"]
    i, j = t.index("  - id: ecco_alert_free_power_dongle_lost\n"), t.index("  # ---- WARN repeat: every 5 minutes while a WARN condition still holds")
    region = t[i:j]
    assert old in region, old
    d_ = yaml.load(t[:i] + region.replace(old, new) + t[j:], Loader=W._Loader)
    return {"ecco_alerts": d_}


def _fpl_mut_struct(fn):
    d_ = copy.deepcopy(DOCS["ecco_alerts"])
    fn(d_, {x["id"]: x for x in d_["automation"]})
    return {"ecco_alerts": d_}


_FPL_MUTANTS = {
    "the telemetry_gone trigger is removed": _fpl_mut_struct(lambda d_, a: a["ecco_alert_free_power_dongle_lost"].__setitem__("triggers", [x for x in a["ecco_alert_free_power_dongle_lost"]["triggers"] if x.get("id") != "telemetry_gone"])),
    "the flag_lost trigger watches only the active flag (a restore still owed or an operation in progress is not seen: DEF-R3V-3)": _fpl_mut_struct(lambda d_, a: a["ecco_alert_free_power_dongle_lost"]["triggers"][0].__setitem__("entity_id", ["binary_sensor.ecco_clock_dongle_free_power_active"])),
    "the wait ends when only the telemetry is back, the lease flags still lost (n.lost == 0 dropped: DEF-R3V-4)": _fpl_mut("(is_state('binary_sensor.ecco_clock_dongle_telemetry_online', 'on') and n.lost == 0) or n.off == 3", "is_state('binary_sensor.ecco_clock_dongle_telemetry_online', 'on') or n.off == 3"),
    "the wait is one minute (the alarm comes early)": _fpl_mut('timeout: "00:05:00"', 'timeout: "00:01:00"'),
    "the wait is ten minutes (the alarm comes late)": _fpl_mut('timeout: "00:05:00"', 'timeout: "00:10:00"'),
    "the Free Power flags are replaced by the Dump flags (a copy mistake)": _fpl_mut("binary_sensor.ecco_clock_dongle_free_power_", "binary_sensor.ecco_clock_dongle_dump_to_grid_"),
    "the level is a WARN": _fpl_mut("level: ALARM", "level: WARN"),
    "the text is the Dump text": _fpl_mut(FL_TEXT, DL_TEXT),
    "the text names the vendor app": _fpl_mut(FL_TEXT, FL_TEXT.replace("Inverter: gear icon, SYSTEM MODE, System2.", "Open the inverter app now.")),
    "the text names the System1 page for Free Power (the Dump page)": _fpl_mut(FL_TEXT, FL_TEXT.replace("System2", "System1")),
    "the text no longer says the other rows have the Grid box NOT ticked and SOC 0 percent": _fpl_mut(FL_TEXT, FL_TEXT.replace("Other rows: Grid box NOT ticked, SOC 0 percent.", "All rows as usual.")),
    "the text mixes the Grid box and the SOC target again (Grid ticked at 100 percent, the first draft: P95R2-1)": _fpl_mut(FL_TEXT, FL_TEXT.replace("Night charge row: Grid box ticked, SOC 100 percent.", "Night charge row: Grid ticked at 100 percent.")),
    "the text loses the action word OK (P95T-7: it reads as a description, not as what to fix)": _fpl_mut(FL_TEXT, FL_TEXT.replace(" OK.", "")),
    "the text loses the warning that the grid charge may go on (P95T-7)": _fpl_mut(FL_TEXT, FL_TEXT.replace("; grid charge may go on", "")),
    "a flag that was off counts as a loss (the from-state rule is removed)": _fpl_mut("{%- if trigger.id == 'flag_lost' -%}{{ was == 'on' }}", "{%- if trigger.id == 'flag_lost' -%}{{ true }}"),
    "the final re-check is removed (a return after the wait still alarms)": _fpl_mut_struct(lambda d_, a: a["ecco_alert_free_power_dongle_lost"]["actions"].pop(1)),
    "the clear automation is gone": _fpl_mut_struct(lambda d_, a: d_["automation"].remove(a["ecco_alert_free_power_dongle_lost_clear"])),
    "the clear automation fires on any telemetry change (not only on on)": _fpl_mut_struct(lambda d_, a: a["ecco_alert_free_power_dongle_lost_clear"]["triggers"][0].pop("to")),
    "the twin is gone": _fpl_mut_struct(lambda d_, a: (d_["automation"].remove(a["ecco_alert_free_power_dongle_lost"]), d_["automation"].remove(a["ecco_alert_free_power_dongle_lost_clear"]))),
}
for _label, _docs in _FPL_MUTANTS.items():
    _f = fpl_facts(_docs, stop_on_loss=True)
    check(f"FPL negative control: a fact is LOST when {_label} (lost: {[k for k, v in _f.items() if not v][:1]})", not all(_f.values()))
_fpa = {x["id"]: x for x in DOCS["ecco_alerts"]["automation"]}
check("FPL: both new automations only ever call script.ecco_alert_raise (no control call of any kind) and the owner's reset list dismisses the new notice",
      all(act.get("action") == "script.ecco_alert_raise" for aid in ("ecco_alert_free_power_dongle_lost", "ecco_alert_free_power_dongle_lost_clear") for act in _fpa[aid]["actions"] if "action" in act)
      and "            - ALR_FREE_POWER_DONGLE_LOST\n" in FILES["ecco_alert_scripts"])
check("FPL: the Dump alarm and its clear automation are untouched by the twin (same triggers, same text, same timeout)",
      _fpa["ecco_alert_dump_dongle_lost"]["actions"][0]["timeout"] == "00:05:00" and _fpa["ecco_alert_dump_dongle_lost"]["actions"][-1]["data"]["text"] == DL_TEXT and _fpa["ecco_alert_dump_dongle_lost"]["actions"][-1]["data"]["level"] == "ALARM"
      and len(_fpa["ecco_alert_dump_dongle_lost"]["triggers"]) == 3 and _fpa["ecco_alert_dump_dongle_lost_clear"]["actions"][0]["data"]["event"] == "CLEAR")

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [15] DEF-R3-RL
T.section("15 DEF-R3-RL: the readiness-lost WARN stays quiet in the normal day and night, and still warns for a real lapse (fail-safe)")
# The readiness reads NOT_READY with the one blocker PLAN_INVALID at every minute outside the charging window, and NOT_READY again in the middle of every unattended night (while the lease holds register 230 below
# normal the firmware live match and the recovery manager read off). Both are the normal day and the normal night. sensor.ecco_gentle_tonight (ecco_gentle_nightly.yaml, a package of another lane that is NOT
# loaded here: the sensor is modelled by writing its state) reads READY or IDLE then, and the dongle's lease flag reads on during the lease. The agreed line (INTERFACE.md section 2.5 of the gentle-ha lane, as
# corrected by its fixer) is pinned byte for byte, behaviour is driven over every case, and each clause is proven by a mutant that the facts must lose.
# DEF-R3V-1 and P95HA-1/2 (pull request 95, after the merge of the gentle-ha lane and the independent review): during a Free Power or Dump to Grid lease the REAL tonight sensor reads NOT_READY and lists more than
# LEASE_OPEN, because the firmware live match compares the registers the lease changes (the night suite, section 8.8 and on, reads the lists from the REAL tonight and readiness templates). A supervised day is
# not a lapse, so the line has ONE more quiet clause: a Free Power or Dump flag reads ON, the tonight sensor reads NOT_READY, the four Gentle flags (active, operation in progress, operator needed, snapshot valid) all read OFF (P95T-6: the word LEASE_OPEN
# also covers an unreadable Gentle flag and a Gentle restore still owed; P95R2-3: an unreadable active or operation-in-progress flag is not silenced either), and exactly ONE of the Free Power and Dump flags reads ON
# while the other reads OFF (P95R2-3, P95R2-4: both flags on, or an other flag that cannot be read, is not a supervised day), and EVERY listed blocker is a word of the allow list: LEASE_OPEN, URM_NOT_READY, LIVE_NOT_MATCH and START_TIME_PASSED for both kinds; for FREE POWER ONLY (the flag
# reads ON) also WINDOW_TOO_LONG, NO_HEADROOM, and PLAN_INVALID while sensor.ecco_gentle_plan_inputs starts with BAD;ORIGINAL_INVALID; or BAD;WINDOW_TOO_FAR; or BAD;WINDOW_ENDING; (P95T-1/2/3: the faults a real Free Power lease
# causes by itself; every other plan fault still warns). P95R2-2: the two words that hide NUMBERS are allowed only while those numbers read as numbers: NO_HEADROOM only while sensor.ecco_readiness_start_headroom and input_number.ecco_gentle_floor both read as numbers,
# PLAN_INVALID only while register 230 of the dongle reads as a number, register 210 reads from 60 to 400 A and the import ceiling from 3000 to 11000 W (P95R2B-2: exactly the ranges the plan inputs accept; the plan inputs test register 230 first, so an unreadable 230 or 210, or a later input, would read the lease's own code); the four inputs default to numbers below and a case
# turns one of them unreadable. Anything else (another word beside them, a recovery mode that is not FULL, no flag, an unreadable flag, a missing list, tonight ASKED, a missing sensor, PLAN_INVALID or NO_HEADROOM
# during a Dump) still warns. The hand-written cases below prove the logic of the clause on lists written here; the night suite proves, with REAL values (register 230 = round(power / 51), the import estimate = house load plus
# the charge, battery and solar power), that the lists are the ones the real templates give.
# DEF-R3V-2: the message names the blockers of the sensor the decision comes from (the tonight record while it reads NOT_READY or ASKED), else those of the readiness.
RL_TONIGHT, RL_LEASE, RL_ALLOWED = "sensor.ecco_gentle_tonight", f"binary_sensor.{D}_gentle_charge_active", "input_boolean.ecco_gentle_unattended_allowed"
RL_AGREED_STATE = ("{%- set tl = (state_attr('sensor.ecco_gentle_tonight', 'blockers') | string).split(',') -%}{%- set fp = is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'on') -%}"
                   "{%- set dg = is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'on') -%}"
                   "{%- set pi = states('sensor.ecco_gentle_plan_inputs') -%}"
                   "{%- set regs_ok = is_number(states('sensor.ecco_clock_dongle_ecco_grid_charge_current')) and (states('sensor.ecco_clock_dongle_ecco_battery_max_charge') | float(-1)) >= 60 and (states('sensor.ecco_clock_dongle_ecco_battery_max_charge') | float(-1)) <= 400 -%}"
                   "{%- set lim_ok = is_number(states('number.ecco_clock_dongle_gentle_charge_maximum_current')) and is_number(states('number.ecco_clock_dongle_gentle_charge_minimum_current')) and is_number(states('input_number.ecco_gentle_aim_buffer')) -%}"
                   "{%- set imp_ok = (states('input_number.ecco_gentle_import_ceiling') | float(-1)) >= 3000 and (states('input_number.ecco_gentle_import_ceiling') | float(-1)) <= 11000 -%}"
                   "{%- set room_ok = is_number(states('sensor.ecco_readiness_start_headroom')) and is_number(states('input_number.ecco_gentle_floor')) -%}"
                   "{%- set fp_plan = fp and (regs_ok and lim_ok and imp_ok and (pi.startswith('BAD;ORIGINAL_INVALID;') or pi.startswith('BAD;WINDOW_TOO_FAR;') or pi.startswith('BAD;WINDOW_ENDING;'))) -%}"
                   "{%- set okl = ['LEASE_OPEN', 'URM_NOT_READY', 'LIVE_NOT_MATCH', 'START_TIME_PASSED'] + (['WINDOW_TOO_LONG'] if fp else []) + (['NO_HEADROOM'] if (fp and room_ok) else []) + (['PLAN_INVALID'] if fp_plan else []) -%}"
                   "{%- set gentle_off = is_state('binary_sensor.ecco_clock_dongle_gentle_charge_active', 'off') and is_state('binary_sensor.ecco_clock_dongle_gentle_charge_operation_in_progress', 'off') and is_state('binary_sensor.ecco_clock_dongle_gentle_charge_operator_needed', 'off') and is_state('binary_sensor.ecco_clock_dongle_gentle_charge_snapshot_valid', 'off') -%}"
                   "{%- set one_lease = (fp and is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'off')) or (dg and is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off')) -%}"
                   "{%- set supervised = gentle_off and one_lease and states('sensor.ecco_gentle_tonight') == 'NOT_READY' and (tl | reject('in', okl) | list | length) == 0 -%}"
                   "{%- set busy_quiet = tl == ['NO_HEADROOM'] and room_ok and gentle_off and is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off') "
                   "and is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'off') and states('sensor.ecco_gentle_tonight') == 'NOT_READY' -%}"
                   "{{ is_state('input_boolean.ecco_gentle_unattended_allowed', 'on') and states('sensor.ecco_readiness_gentle') != 'UNATTENDED_READY' "
                   "and states('sensor.ecco_gentle_tonight') not in ['READY', 'IDLE'] and not is_state('binary_sensor.ecco_clock_dongle_gentle_charge_active', 'on') and not supervised and not busy_quiet }}")


def _rl_sensor(doc):
    hits = [x for x in doc["template"][0]["binary_sensor"] if x.get("name") == "ECCO Alert Cond Readiness Lost"]
    assert len(hits) == 1, len(hits)
    return hits[0]


check("DEF-R3-RL: the readiness-lost condition is exactly the agreed line (allowed, readiness not UNATTENDED_READY, tonight not READY or IDLE, lease flag not on, and neither the supervised Free Power or Dump day (a lease flag on, tonight NOT_READY, both Gentle flags off and every listed blocker in the allow list of its lease kind) nor a busy house (P95HA-L1, P95LO-1: NO_HEADROOM the only blocker, the headroom and the floor read, no lease flag on))",
      _rl_sensor(DOCS["ecco_alerts"])["state"] == RL_AGREED_STATE, str(_rl_sensor(DOCS["ecco_alerts"])["state"])[:300])
check("DEF-R3-RL: the sensor keeps its key ALR_READINESS_LOST, its level WARN (never lowered or raised), its 10 minute delay and its 30 s clear delay",
      _rl_sensor(DOCS["ecco_alerts"])["attributes"]["key"] == "ALR_READINESS_LOST" and _rl_sensor(DOCS["ecco_alerts"])["attributes"]["level"] == "WARN"
      and _rl_sensor(DOCS["ecco_alerts"])["delay_on"] == "00:10:00" and _rl_sensor(DOCS["ecco_alerts"])["delay_off"] == "00:00:30")


RL_LAST: dict = {}      # the `text` attribute of the condition sensor at the end of the last rl_events run (the raise script cuts the event text at 200 characters too, so the cut of the sensor is read here)


RL_PLAN_FP = "BAD;ORIGINAL_INVALID;the normal register 230 value is not a multiple of 5 A from 120 to 185 A"      # what the real plan inputs read while a Free Power lease holds register 230 at 59 A or 157 A
RL_NEED, RL_SNAP = f"binary_sensor.{D}_gentle_charge_operator_needed", f"binary_sensor.{D}_gentle_charge_snapshot_valid"
RL_OP = f"binary_sensor.{D}_gentle_charge_operation_in_progress"      # P95R2-3: the Gentle operation-in-progress flag (normally off; None: left ABSENT)
RL_PLAN_SENSOR = "sensor.ecco_gentle_plan_inputs"
# P95R2-2: the four inputs the quiet clause reads as numbers (register 230 and register 210 of the dongle, the start headroom of the readiness package and the Gentle floor helper)
RL_R230, RL_R210 = f"sensor.{D}_ecco_grid_charge_current", f"sensor.{D}_ecco_battery_max_charge"
RL_ROOM, RL_FLOOR = "sensor.ecco_readiness_start_headroom", "input_number.ecco_gentle_floor"
# P95R2B-1: the staged maximum current, the staged minimum current and the aim buffer (read as numbers beside the four inputs above; the request current is NOT read)
RL_SMAX, RL_SMIN, RL_BUF = f"number.{D}_gentle_charge_maximum_current", f"number.{D}_gentle_charge_minimum_current", "input_number.ecco_gentle_aim_buffer"
# P95R2B-2: the import ceiling helper (the plan inputs accept 3000 to 11000 W) and register 210 (60 to 400 A) must read inside those ranges
RL_CEIL = "input_number.ecco_gentle_import_ceiling"


def rl_events(tonight, lease, docs=None, allowed="on", rd="NOT_READY", rb="PLAN_INVALID", tb=None, fp=None, dump=None, pi=None, need="off", snap="off", gop="off", r230="59", r210="300", room="185", floor="120", smax="185", smin="120", buf="0", ceil="11000.0"):
    """Whole minutes of the model after the owner allowed unattended Gentle with the readiness not ready: the RAISE events of ALR_READINESS_LOST. A state of None is left ABSENT (the entity does not exist).
    tb: the `blockers` attribute of the tonight sensor (None: no attribute); fp, dump: the Free Power and Dump to Grid active flags (None: left at the normal off); pi: the state of sensor.ecco_gentle_plan_inputs
    (None: the model's normal OK plan); need, snap, gop: the Gentle operator-needed, snapshot and operation-in-progress flags (normally off; None: left ABSENT).
    lease: the Gentle active flag; "absent" removes it; fp, dump: "absent" removes the flag too (P95R2-3).
    smax, smin, buf (P95R2B-1): the staged maximum and minimum current of the dongle and the aim buffer helper, normally numbers (185 A, 120 A, 0 minutes); ceil (P95R2B-2): the import ceiling helper (11000 W).
    r230, r210, room, floor (P95R2-2): register 230 and register 210 of the dongle, the start headroom and the Gentle floor, normally numbers (59 A is what a 3 kW Free Power writes to register 230); "absent" removes the entity,
    any other text is written as the state."""
    s = aw_at(W.START, docs)
    s.advance(65)
    for e, v in ((RL_R230, r230), (RL_R210, r210), (RL_ROOM, room), (RL_FLOOR, floor), (RL_SMAX, smax), (RL_SMIN, smin), (RL_BUF, buf), (RL_CEIL, ceil)):
        if v == "absent":
            s.states.pop(e, None)
        else:
            s.set_state(e, v)
    if pi is not None:
        s.set_state(RL_PLAN_SENSOR, pi)
    for e, v in ((RL_NEED, need), (RL_SNAP, snap), (RL_OP, gop)):
        if v is not None:
            s.set_state(e, v)
    if tonight is not None:
        s.set_state(RL_TONIGHT, tonight, {} if tb is None else {"blockers": tb})
    if lease == "absent":
        s.states.pop(RL_LEASE, None)
    elif lease is not None:
        s.set_state(RL_LEASE, lease)
    for e, v in ((FP_ACT, fp), (DG_ACT, dump)):
        if v == "absent":
            s.states.pop(e, None)
        elif v is not None:
            s.set_state(e, v)
    s.set_state(RB, rb)
    s.set_state(RD, rd)
    s.set_state(RL_ALLOWED, allowed)
    s.advance(11 * 60 + 5)
    got = ev(s, "ALR_READINESS_LOST", "RAISE")
    RL_LAST["attr"] = str(s.states.get("binary_sensor.ecco_alert_cond_readiness_lost", ("", {}))[1].get("text", ""))
    if docs is None:
        done(s)
    return got


def rl_raises(tonight, lease, docs=None, allowed="on", rd="NOT_READY", rb="PLAN_INVALID", **kw):
    return len(rl_events(tonight, lease, docs, allowed, rd, rb, **kw))


# (name, tonight, lease, must it warn)
RL_CASES = (
    ("tonight READY outside the window (the normal evening), lease off", "READY", "off", False),
    ("tonight IDLE (no charging window within 12 hours), lease off", "IDLE", "off", False),
    ("tonight ASKED and the lease running (the middle of the normal night)", "ASKED", "on", False),
    ("tonight NOT_READY (a real lapse), lease off", "NOT_READY", "off", True),
    ("tonight ASKED but no lease running (a lapse after the lease of the night)", "ASKED", "off", True),
    ("tonight sensor unavailable (record unreadable), lease off", "unavailable", "off", True),
    ("tonight sensor unknown, lease off", "unknown", "off", True),
    ("tonight sensor missing (the package is not installed), lease off", None, "off", True),
    ("tonight NOT_READY and the lease flag missing", "NOT_READY", None, True),
    ("tonight ASKED and the lease flag unavailable (cannot tell)", "ASKED", "unavailable", True),
    ("tonight ASKED and the lease flag unknown (cannot tell)", "ASKED", "unknown", True),
    ("tonight NOT_READY while the lease is running (the dongle's own alarms are the real ones then)", "NOT_READY", "on", False),
)


# DEF-R3V-1, P95HA-1/2 and P95T-1/2/3: (name, what the model is told, must it warn). tb is the blockers attribute of the tonight sensor, fp and dump the Free Power and Dump to Grid flags, pi the plan inputs.
# The real lists below are what the REAL tonight and readiness templates give during a lease with REAL values (read in section 8.8 and on of test_ecco_gentle_unattended_night.py, where the night suite asserts them again:
# register 230 = round(power / 51) = 59 A at 3 kW and 157 A at 8 kW, the import estimate = house load plus the charge, the battery power and the solar power; 3 kW and 8 kW, midday and evening).
RL_FP_EVENING = "URM_NOT_READY,LIVE_NOT_MATCH,PLAN_INVALID,START_TIME_PASSED,LEASE_OPEN"                                      # 3 kW or 8 kW in the evening (the running charge is counted: no NO_HEADROOM)
RL_FP_MIDDAY_3KW = "URM_NOT_READY,LIVE_NOT_MATCH,PLAN_INVALID,WINDOW_TOO_LONG,START_TIME_PASSED,LEASE_OPEN"                    # 3 kW at 11:40 with the house table and solar over 100 W (start headroom 130 A, above the floor)
RL_FP_MIDDAY = "URM_NOT_READY,LIVE_NOT_MATCH,PLAN_INVALID,NO_HEADROOM,WINDOW_TOO_LONG,START_TIME_PASSED,LEASE_OPEN"            # 8 kW at 11:40 (start headroom 35 A: the import of Free Power itself)
RL_DUMP_EVENING = "URM_NOT_READY,LIVE_NOT_MATCH,LEASE_OPEN"
RL_DUMP_MIDDAY = "URM_NOT_READY,LIVE_NOT_MATCH"
# words that are a real lapse or a real fault and must warn even beside the lease words (for BOTH lease kinds)
RL_LAPSE_WORDS = ("AUTOMATION_DISABLED", "RECOVERY_LATCH", "DONGLE_UNAVAILABLE", "PROFILE_NOT_VALID", "RESTORE_MODE_NOT_FULL", "ALERT_DRILL_STALE", "DECISION_OPEN", "OVERRIDE_ACTIVE", "SUPERVISION_UNSTABLE",
                  "FIRMWARE_NOT_R1", "IMPORT_DATA_UNTRUSTED", "UNATTENDED_NOT_ALLOWED", "START_SCRIPT_UNAVAILABLE", "HA_START_UNKNOWN", "TIME_NOT_TRUSTED", "WINDOW_UNAVAILABLE", "TARGET_INVALID", "CLOCK_CHANGE",
                  "READINESS_UNREADABLE")
# words that a Dump must never get (they are allowed for Free Power only, and PLAN_INVALID only with a plan code the lease causes)
RL_DUMP_ONLY_WORDS = ("NO_HEADROOM", "PLAN_INVALID")
# plan inputs that are NOT a fault of the lease itself: PLAN_INVALID beside them must warn even while Free Power runs
RL_PLAN_OTHER = ("BAD;CONFIG_STALE;the dongle configuration is not online or not current", "BAD;REG210_INVALID;register 210 cannot be read as 60 to 400 A", "BAD;FLOOR_INVALID;the floor is not a multiple of 5 A",
                 "BAD;STAGED_LIMITS_UNREADABLE;the staged limits cannot be read", "BAD;REQUEST_INVALID;the request current is not a multiple of 5 A", "BAD;REQUEST_OUT_OF_RANGE;the request is outside the allowed range",
                 "BAD;IMPORT_INVALID;the import ceiling is not a number", "BAD;WINDOW_UNDERIVABLE;no grid-charge slot contains now", "BAD;TARGET_INVALID;the target SOC is not a number", "OK;tou;80;1795800000;1795803600;185;120;120;11000",
                 "unavailable", "unknown", " BAD;ORIGINAL_INVALID;x", "BAD;ORIGINAL_INVALID", "BAD;ORIGINAL_INVALID_X;x", "BAD;WINDOW_TOO_FAR", "BAD;WINDOW_ENDING", "bad;original_invalid;x", "")
RL_PLAN_LEASE = ("BAD;ORIGINAL_INVALID;the normal register 230 value is not a multiple of 5 A from 120 to 185 A", "BAD;WINDOW_TOO_FAR;the window end is more than 5 h 38 min ahead", "BAD;WINDOW_ENDING;the window ends in under 2 minutes")
RL_CASES_LEASE = (
    ("Free Power runs and tonight reads NOT_READY with LEASE_OPEN alone: a supervised day, no warning", dict(tonight="NOT_READY", lease="off", tb="LEASE_OPEN", fp="on"), False),
    ("the same while a Dump to Grid runs: no warning", dict(tonight="NOT_READY", lease="off", tb="LEASE_OPEN", dump="on"), False),
    ("Free Power runs and tonight lists what the real templates list in the evening (URM_NOT_READY, LIVE_NOT_MATCH, PLAN_INVALID, START_TIME_PASSED, LEASE_OPEN) with the plan inputs BAD;ORIGINAL_INVALID (register 230 = 59 A or 157 A): no warning", dict(tonight="NOT_READY", lease="off", tb=RL_FP_EVENING, fp="on", pi=RL_PLAN_FP), False),
    ("Free Power runs at 11:40 at 3 kW with the house table: the real list also holds WINDOW_TOO_LONG (the running slot is longer than 5 h 38 min): no warning", dict(tonight="NOT_READY", lease="off", tb=RL_FP_MIDDAY_3KW, fp="on", pi=RL_PLAN_FP), False),
    ("Free Power runs at 11:40 at 8 kW: the real list also holds NO_HEADROOM (the import of Free Power itself): no warning", dict(tonight="NOT_READY", lease="off", tb=RL_FP_MIDDAY, fp="on", pi=RL_PLAN_FP), False),
    ("Free Power runs and NO_HEADROOM is the only word beside the lease words (the plan inputs are fine): no warning", dict(tonight="NOT_READY", lease="off", tb="LIVE_NOT_MATCH,NO_HEADROOM,LEASE_OPEN", fp="on"), False),
    ("a Dump runs and tonight lists what the real templates list in the evening (URM_NOT_READY, LIVE_NOT_MATCH, LEASE_OPEN): no warning", dict(tonight="NOT_READY", lease="off", tb=RL_DUMP_EVENING, dump="on"), False),
    ("a Dump runs at 11:30 (no cheap window within 12 hours, so no LEASE_OPEN is listed): URM_NOT_READY and LIVE_NOT_MATCH alone: no warning", dict(tonight="NOT_READY", lease="off", tb=RL_DUMP_MIDDAY, dump="on"), False),
    ("a Dump runs and the list holds START_TIME_PASSED: no warning", dict(tonight="NOT_READY", lease="off", tb="LIVE_NOT_MATCH,START_TIME_PASSED", dump="on"), False),
    ("Free Power runs but a real lapse is listed after LEASE_OPEN: warns", dict(tonight="NOT_READY", lease="off", tb="LEASE_OPEN,AUTOMATION_DISABLED", fp="on"), True),
    ("Free Power runs and a real lapse is listed BEFORE LEASE_OPEN: warns", dict(tonight="NOT_READY", lease="off", tb="AUTOMATION_DISABLED,LEASE_OPEN", fp="on"), True),
    ("Free Power runs and the blocker is only part of a longer word (LEASE_OPEN_X): warns", dict(tonight="NOT_READY", lease="off", tb="LEASE_OPEN_X", fp="on"), True),
    ("Free Power runs and a word of the list has a space in front of it (not an exact word): warns", dict(tonight="NOT_READY", lease="off", tb="URM_NOT_READY, LIVE_NOT_MATCH,LEASE_OPEN", fp="on"), True),
    ("Free Power runs and the list ends with a comma (an empty word): warns", dict(tonight="NOT_READY", lease="off", tb="LEASE_OPEN,", fp="on"), True),
    ("Free Power runs and the list is empty: warns", dict(tonight="NOT_READY", lease="off", tb="", fp="on"), True),
    ("Free Power runs and the list reads NONE (a NOT_READY that lists nothing cannot be explained by the lease): warns", dict(tonight="NOT_READY", lease="off", tb="NONE", fp="on"), True),
    ("a Dump runs and WINDOW_TOO_LONG is listed (the Dump does not change the table, so the table is really wrong): warns", dict(tonight="NOT_READY", lease="off", tb="LIVE_NOT_MATCH,WINDOW_TOO_LONG", dump="on"), True),
    ("WINDOW_TOO_LONG with the Free Power flag OFF and the Dump flag OFF: warns", dict(tonight="NOT_READY", lease="off", tb="WINDOW_TOO_LONG,URM_NOT_READY"), True),
    ("the lease words alone but no Free Power or Dump flag reads on (a restore that does not finish, an unreadable flag): warns", dict(tonight="NOT_READY", lease="off", tb="LEASE_OPEN"), True),
    ("the real Free Power list but no flag reads on: warns", dict(tonight="NOT_READY", lease="off", tb=RL_FP_EVENING), True),
    ("the real Free Power list and both flags read off: warns", dict(tonight="NOT_READY", lease="off", tb=RL_FP_EVENING, fp="off", dump="off"), True),
    ("LEASE_OPEN alone and the Free Power flag cannot be read (cannot tell): warns", dict(tonight="NOT_READY", lease="off", tb="LEASE_OPEN", fp="unavailable"), True),
    ("LEASE_OPEN alone and the Free Power flag reads unknown (cannot tell): warns", dict(tonight="NOT_READY", lease="off", tb="LEASE_OPEN", fp="unknown"), True),
    ("LEASE_OPEN alone and the Dump flag cannot be read (cannot tell): warns", dict(tonight="NOT_READY", lease="off", tb="LEASE_OPEN", dump="unavailable"), True),
    ("LEASE_OPEN alone and the Dump flag reads unknown (cannot tell): warns", dict(tonight="NOT_READY", lease="off", tb="LEASE_OPEN", dump="unknown"), True),
    ("Free Power runs but the tonight sensor carries no blockers attribute: warns", dict(tonight="NOT_READY", lease="off", fp="on"), True),
    ("Free Power runs and the tonight sensor is missing (the package is not installed): warns", dict(tonight=None, lease="off", fp="on"), True),
    ("tonight reads ASKED with LEASE_OPEN alone and a Free Power flag on (the window was attempted, so this is not the supervised day): warns", dict(tonight="ASKED", lease="off", tb="LEASE_OPEN", fp="on"), True),
    ("tonight reads ASKED with the real Dump list and a Dump flag on: warns", dict(tonight="ASKED", lease="off", tb=RL_DUMP_EVENING, dump="on"), True),
    # the model keeps the attributes of a record that was written unavailable; the real core drops them: the line must warn either way
    ("Free Power runs and the tonight sensor is unavailable (record unreadable), even with a stale blockers attribute: warns", dict(tonight="unavailable", lease="off", tb="LEASE_OPEN", fp="on"), True),
    # P95T-6: what LEASE_OPEN also covers (an unreadable Gentle flag, a Gentle restore still owed): with a Free Power or Dump flag on these stay loud
    ("Free Power runs with the plain lease words but the Gentle operator-needed flag reads on: warns", dict(tonight="NOT_READY", lease="off", tb="LEASE_OPEN", fp="on", need="on"), True),
    ("Free Power runs with the plain lease words but the Gentle operator-needed flag cannot be read: warns", dict(tonight="NOT_READY", lease="off", tb="LEASE_OPEN", fp="on", need="unavailable"), True),
    ("Free Power runs with the plain lease words but the Gentle operator-needed flag reads unknown: warns", dict(tonight="NOT_READY", lease="off", tb="LEASE_OPEN", fp="on", need="unknown"), True),
    ("Free Power runs with the plain lease words but the Gentle operator-needed flag is missing: warns", dict(tonight="NOT_READY", lease="off", tb="LEASE_OPEN", fp="on", need=None), True),
    ("Free Power runs with the plain lease words but the Gentle snapshot flag reads on (a Gentle restore is still owed): warns", dict(tonight="NOT_READY", lease="off", tb="LEASE_OPEN", fp="on", snap="on"), True),
    ("Free Power runs with the plain lease words but the Gentle snapshot flag cannot be read: warns", dict(tonight="NOT_READY", lease="off", tb="LEASE_OPEN", fp="on", snap="unavailable"), True),
    ("Free Power runs with the plain lease words but the Gentle snapshot flag reads unknown: warns", dict(tonight="NOT_READY", lease="off", tb="LEASE_OPEN", fp="on", snap="unknown"), True),
    ("Free Power runs with the plain lease words but the Gentle snapshot flag is missing: warns", dict(tonight="NOT_READY", lease="off", tb="LEASE_OPEN", fp="on", snap=None), True),
    ("a Dump runs with the plain lease words but the Gentle operator-needed flag cannot be read: warns", dict(tonight="NOT_READY", lease="off", tb=RL_DUMP_EVENING, dump="on", need="unavailable"), True),
    ("a Dump runs with the plain lease words but the Gentle operator-needed flag reads on: warns", dict(tonight="NOT_READY", lease="off", tb=RL_DUMP_EVENING, dump="on", need="on"), True),
    ("a Dump runs with the plain lease words but the Gentle snapshot flag reads on (a Gentle restore is still owed): warns", dict(tonight="NOT_READY", lease="off", tb=RL_DUMP_EVENING, dump="on", snap="on"), True),
    ("a Dump runs with the plain lease words but the Gentle snapshot flag cannot be read: warns", dict(tonight="NOT_READY", lease="off", tb=RL_DUMP_EVENING, dump="on", snap="unavailable"), True),
    # P95T-1/2: PLAN_INVALID is allowed only beside a plan code the Free Power lease itself causes, NO_HEADROOM only while Free Power runs
    ("Free Power runs with the real list but the plan inputs read OK (PLAN_INVALID has another cause, for example the effective target): warns", dict(tonight="NOT_READY", lease="off", tb=RL_FP_EVENING, fp="on"), True),
    ("Free Power runs with the real list and a lease-caused plan code but the Free Power flag cannot be read: warns", dict(tonight="NOT_READY", lease="off", tb=RL_FP_EVENING, fp="unavailable", pi=RL_PLAN_FP), True),
    ("Free Power runs with the real list and a lease-caused plan code but the Free Power flag reads unknown: warns", dict(tonight="NOT_READY", lease="off", tb=RL_FP_EVENING, fp="unknown", pi=RL_PLAN_FP), True),
    ("a Dump runs with PLAN_INVALID and the plan inputs read BAD;ORIGINAL_INVALID (a Dump never gets PLAN_INVALID): warns", dict(tonight="NOT_READY", lease="off", tb=RL_DUMP_EVENING + ",PLAN_INVALID", dump="on", pi=RL_PLAN_FP), True),
    ("a Dump runs with NO_HEADROOM (a Dump never gets NO_HEADROOM): warns", dict(tonight="NOT_READY", lease="off", tb=RL_DUMP_EVENING + ",NO_HEADROOM", dump="on"), True),
    ("the real Free Power midday list with both lease flags off: warns", dict(tonight="NOT_READY", lease="off", tb=RL_FP_MIDDAY, fp="off", dump="off", pi=RL_PLAN_FP), True),
    ("PLAN_INVALID beside no lease flag at all and a lease-caused plan code: warns", dict(tonight="NOT_READY", lease="off", tb="PLAN_INVALID", pi=RL_PLAN_FP), True),
    ("NO_HEADROOM alone beside no lease flag (a busy house) and the headroom and the floor read as numbers: no warning (P95HA-L1, P95LO-1)", dict(tonight="NOT_READY", lease="off", tb="NO_HEADROOM"), False),
    ("Free Power runs and tonight reads ASKED with the real list and a lease-caused plan code (this is not the supervised day): warns", dict(tonight="ASKED", lease="off", tb=RL_FP_EVENING, fp="on", pi=RL_PLAN_FP), True),
) + tuple(
    (f"Free Power runs with PLAN_INVALID and the plan inputs read a lease-caused code ({_p[:24]}): no warning", dict(tonight="NOT_READY", lease="off", tb=RL_FP_EVENING, fp="on", pi=_p), False) for _p in RL_PLAN_LEASE
) + tuple(
    (f"Free Power runs with the real list but the plan inputs read {(_p or 'empty')[:30]!r} (not a fault the lease causes): warns", dict(tonight="NOT_READY", lease="off", tb=RL_FP_EVENING, fp="on", pi=_p), True) for _p in RL_PLAN_OTHER
) + tuple(
    (f"Free Power runs and the real list also holds {w}: warns", dict(tonight="NOT_READY", lease="off", tb=RL_FP_EVENING + "," + w, fp="on", pi=RL_PLAN_FP), True) for w in RL_LAPSE_WORDS
) + tuple(
    (f"a Dump runs and the real list also holds {w}: warns", dict(tonight="NOT_READY", lease="off", tb=RL_DUMP_EVENING + "," + w, dump="on"), True) for w in RL_LAPSE_WORDS + RL_DUMP_ONLY_WORDS
) + (
    # P95R2-2: the four inputs read as numbers on a real Free Power day (3 kW and 8 kW), so the day stays quiet; an input that cannot be read is never hidden by the lease words
    ("Free Power runs at 8 kW with the real midday list and all four inputs reading numbers (register 230 157 A, register 210 300 A, start headroom 35 A, floor 120 A): no warning", dict(tonight="NOT_READY", lease="off", tb=RL_FP_MIDDAY, fp="on", pi=RL_PLAN_FP, r230="157", room="35"), False),
    ("Free Power runs at 3 kW in the evening with all four inputs reading numbers (register 230 59 A): no warning", dict(tonight="NOT_READY", lease="off", tb=RL_FP_EVENING, fp="on", pi=RL_PLAN_FP, r230="59"), False),
) + tuple(
    (f"Free Power runs with the real list and a lease-caused plan code ({_p[4:20]}) but {_what} {_how}: warns", dict(tonight="NOT_READY", lease="off", tb=_tb, fp="on", pi=_p, **{_key: _val}), True)
    for _what, _key, _tb in (("register 230", "r230", RL_FP_EVENING), ("register 210", "r210", RL_FP_EVENING))
    for _how, _val in (("cannot be read", "unavailable"), ("reads unknown", "unknown"), ("is missing", "absent"), ("is not a number", "abc"))
    for _p in RL_PLAN_LEASE[:1]
) + tuple(
    (f"Free Power runs with the real list and the lease-caused plan code {_p[4:20]} but register 230 cannot be read: warns", dict(tonight="NOT_READY", lease="off", tb=RL_FP_EVENING, fp="on", pi=_p, r230="unavailable"), True)
    for _p in RL_PLAN_LEASE[1:]
) + tuple(
    (f"Free Power runs with NO_HEADROOM beside the lease words but {_what} {_how}: warns", dict(tonight="NOT_READY", lease="off", tb=RL_FP_MIDDAY, fp="on", pi=RL_PLAN_FP, **{_key: _val}), True)
    for _what, _key in (("the start headroom", "room"), ("the Gentle floor", "floor"))
    for _how, _val in (("cannot be read", "unavailable"), ("reads unknown", "unknown"), ("is missing", "absent"), ("is not a number", "abc"))
) + (
    ("Free Power runs and NO_HEADROOM is the only word beside the lease words (the plan inputs are fine) but the start headroom cannot be read: warns", dict(tonight="NOT_READY", lease="off", tb="LIVE_NOT_MATCH,NO_HEADROOM,LEASE_OPEN", fp="on", room="unavailable"), True),
    ("Free Power runs and NO_HEADROOM is the only word beside the lease words (the plan inputs are fine) but the Gentle floor cannot be read: warns", dict(tonight="NOT_READY", lease="off", tb="LIVE_NOT_MATCH,NO_HEADROOM,LEASE_OPEN", fp="on", floor="unavailable"), True),
    ("Free Power runs with the real midday list and the plan inputs read a lease-caused code, but the start headroom cannot be read while the registers read: warns", dict(tonight="NOT_READY", lease="off", tb=RL_FP_MIDDAY, fp="on", pi=RL_PLAN_FP, room="unavailable"), True),
) + (
    # P95R2-3 and P95R2-4: the supervised day needs the four Gentle flags OFF (active and operation in progress too) and exactly ONE lease flag ON with the other OFF
    ("Free Power runs (the real 3 kW evening list) with the four Gentle flags and the Dump flag all reading off: no warning", dict(tonight="NOT_READY", lease="off", tb=RL_FP_EVENING, fp="on", pi=RL_PLAN_FP, gop="off", need="off", snap="off", dump="off"), False),
    ("a Dump runs (the real evening list) with the four Gentle flags and the Free Power flag all reading off: no warning", dict(tonight="NOT_READY", lease="off", tb=RL_DUMP_EVENING, dump="on", gop="off", need="off", snap="off", fp="off"), False),
) + tuple(
    (f"{_kind} runs with the real list but the Gentle active flag {_how}: warns", dict(tonight="NOT_READY", lease=_val, tb=_tb, pi=RL_PLAN_FP, **{_flag: "on"}), True)
    for _kind, _flag, _tb in (("Free Power", "fp", RL_FP_EVENING), ("a Dump", "dump", RL_DUMP_EVENING))
    for _how, _val in (("cannot be read", "unavailable"), ("reads unknown", "unknown"), ("is missing", "absent"))
) + tuple(
    (f"{_kind} runs with the real list but the Gentle operation-in-progress flag {_how}: warns", dict(tonight="NOT_READY", lease="off", tb=_tb, pi=RL_PLAN_FP, gop=_val, **{_flag: "on"}), True)
    for _kind, _flag, _tb in (("Free Power", "fp", RL_FP_EVENING), ("a Dump", "dump", RL_DUMP_EVENING))
    for _how, _val in (("cannot be read", "unavailable"), ("reads unknown", "unknown"), ("is missing", None), ("reads on", "on"))
) + tuple(
    (f"{_kind} runs with the real list but the Gentle active flag reads on: no warning at all (a running Gentle charge is quiet on its own)", dict(tonight="NOT_READY", lease="on", tb=_tb, pi=RL_PLAN_FP, **{_flag: "on"}), False)
    for _kind, _flag, _tb in (("Free Power", "fp", RL_FP_EVENING), ("a Dump", "dump", RL_DUMP_EVENING))
) + tuple(
    (f"Free Power runs with the real list but the Dump flag {_how}: warns (the other lease flag must read off)", dict(tonight="NOT_READY", lease="off", tb=RL_FP_EVENING, fp="on", dump=_val, pi=RL_PLAN_FP), True)
    for _how, _val in (("cannot be read", "unavailable"), ("reads unknown", "unknown"), ("is missing", "absent"), ("reads on as well (both lease flags on)", "on"))
) + tuple(
    (f"a Dump runs with the real list but the Free Power flag {_how}: warns (the other lease flag must read off)", dict(tonight="NOT_READY", lease="off", tb=RL_DUMP_EVENING, dump="on", fp=_val), True)
    for _how, _val in (("cannot be read", "unavailable"), ("reads unknown", "unknown"), ("is missing", "absent"), ("reads on as well (both lease flags on)", "on"))
) + (
    ("both lease flags read on with the plain lease words (LEASE_OPEN alone): warns", dict(tonight="NOT_READY", lease="off", tb="LEASE_OPEN", fp="on", dump="on"), True),
) + tuple(
    # P95R2B-1: the staged maximum current, the staged minimum current and the aim buffer are read as numbers too (they sit behind BAD;ORIGINAL_INVALID in the plan inputs)
    (f"Free Power runs with the real list and a lease-caused plan code but {_what} {_how}: warns", dict(tonight="NOT_READY", lease="off", tb=RL_FP_EVENING, fp="on", pi=RL_PLAN_FP, **{_key: _val}), True)
    for _what, _key in (("the staged maximum current", "smax"), ("the staged minimum current", "smin"), ("the aim buffer", "buf"))
    for _how, _val in (("cannot be read", "unavailable"), ("reads unknown", "unknown"), ("is missing", "absent"), ("is not a number", "abc"))
) + (
    ("Free Power runs at 8 kW midday with the staged limits (185 and 120 A) and the aim buffer (0 minutes) reading numbers: no warning", dict(tonight="NOT_READY", lease="off", tb=RL_FP_MIDDAY, fp="on", pi=RL_PLAN_FP, r230="157", room="35", smax="185", smin="120", buf="0"), False),
    ("Free Power runs and PLAN_INVALID stands alone with a lease-caused plan code, the staged limits at 5 A and the aim buffer at 120 minutes (readable numbers): no warning", dict(tonight="NOT_READY", lease="off", tb="PLAN_INVALID,LEASE_OPEN", fp="on", pi=RL_PLAN_FP, smax="5", smin="5", buf="120"), False),
) + tuple(
    # P95R2B-2: register 210 must read from 60 to 400 A and the import ceiling from 3000 to 11000 W (the ranges the plan inputs accept): both edges of both ranges, inside and outside
    (f"Free Power runs with the real list and a lease-caused plan code but register 210 reads {_v} (outside the 60 to 400 A the plan inputs accept): warns", dict(tonight="NOT_READY", lease="off", tb=RL_FP_EVENING, fp="on", pi=RL_PLAN_FP, r210=_v), True)
    for _v in ("0", "59", "59.9", "401", "400.1", "-1", "1000")
) + tuple(
    (f"Free Power runs with the real list and a lease-caused plan code and register 210 reads {_v} (inside the 60 to 400 A the plan inputs accept): no warning", dict(tonight="NOT_READY", lease="off", tb=RL_FP_EVENING, fp="on", pi=RL_PLAN_FP, r210=_v), False)
    for _v in ("60", "60.0", "400", "400.0", "123", "300")
) + tuple(
    (f"Free Power runs with the real list and a lease-caused plan code but the import ceiling reads {_v} (outside the 3000 to 11000 W the plan inputs accept): warns", dict(tonight="NOT_READY", lease="off", tb=RL_FP_EVENING, fp="on", pi=RL_PLAN_FP, ceil=_v), True)
    for _v in ("0", "1", "2000", "2999", "2999.9", "11000.1", "11001", "12000", "1000000", "unavailable", "unknown", "abc", "absent")
) + tuple(
    (f"Free Power runs with the real list and a lease-caused plan code and the import ceiling reads {_v} (inside the 3000 to 11000 W the plan inputs accept): no warning", dict(tonight="NOT_READY", lease="off", tb=RL_FP_EVENING, fp="on", pi=RL_PLAN_FP, ceil=_v), False)
    for _v in ("3000", "3000.0", "11000", "11000.0", "5000", "8000")
) + (
    ("Free Power runs at 8 kW midday with the real list and the import ceiling at 3000 W (the low edge; NO_HEADROOM is listed and allowed): no warning", dict(tonight="NOT_READY", lease="off", tb=RL_FP_MIDDAY, fp="on", pi=RL_PLAN_FP, r230="157", room="0", ceil="3000"), False),
    ("Free Power runs at 8 kW midday with the real list and register 210 at 60 A (the low edge): no warning", dict(tonight="NOT_READY", lease="off", tb=RL_FP_MIDDAY, fp="on", pi=RL_PLAN_FP, r230="157", room="35", r210="60"), False),
)

# P95HA-L1 and P95LO-1 (fix round of pull request 95): a BUSY HOUSE. With no lease flag on, NO_HEADROOM as the ONLY word of the tonight record (the house import leaves less than the floor of start headroom, at any hour) is normal household demand and is quiet while the
# start headroom and the Gentle floor read as numbers and tonight reads NOT_READY, the four Gentle flags and BOTH lease flags read OFF. Anything else still warns: an unreadable headroom or floor, a second word of any kind, tonight ASKED or unreadable, a lease flag that is on, unreadable
# or missing, a Gentle flag that is not off, a word that is only part of NO_HEADROOM. Section 8.13 of test_ecco_gentle_unattended_night.py proves it with the real templates; the real lists there are the one-word list used here.
RL_BUSY = dict(tonight="NOT_READY", lease="off", tb="NO_HEADROOM")
RL_CASES_BUSY = (
    ("a busy house: NO_HEADROOM is the only word, the lease flags are not touched (they read their normal off), the headroom and the floor read as numbers: no warning", dict(RL_BUSY), False),
    ("a busy house with both lease flags explicitly OFF: no warning", dict(RL_BUSY, fp="off", dump="off"), False),
    ("a busy house with the start headroom at 0 A (a number, the lowest the import can leave): no warning", dict(RL_BUSY, room="0"), False),
    ("a busy house with the start headroom below zero (a number): no warning", dict(RL_BUSY, room="-20"), False),
    ("a busy house with the Gentle floor at 60 A: no warning", dict(RL_BUSY, floor="60"), False),
    ("a busy house with the Gentle floor at 185 A: no warning", dict(RL_BUSY, floor="185"), False),
) + tuple(
    (f"a busy house but the {_what} {_how}: warns", dict(RL_BUSY, **{_key: _val}), True)
    for _what, _key in (("start headroom", "room"), ("Gentle floor", "floor"))
    for _how, _val in (("cannot be read", "unavailable"), ("reads unknown", "unknown"), ("is missing", "absent"), ("is not a number", "abc"), ("is empty", ""))
) + tuple(
    (f"a busy house with {_w} listed beside NO_HEADROOM ({_o}): warns", dict(RL_BUSY, tb=_tb), True)
    for _w in RL_LAPSE_WORDS + ("PLAN_INVALID", "LEASE_OPEN", "LIVE_NOT_MATCH", "URM_NOT_READY", "START_TIME_PASSED", "WINDOW_TOO_LONG")
    for _o, _tb in (("after it", "NO_HEADROOM," + _w), ("before it", _w + ",NO_HEADROOM"))
) + tuple(
    (f"a busy house but the tonight list reads {_tb!r} (not exactly the one word NO_HEADROOM): warns", dict(RL_BUSY, tb=_tb), True)
    for _tb in ("NO_HEADROOM_X", "no_headroom", " NO_HEADROOM", "NO_HEADROOM ", "NO_HEADROOM,", ",NO_HEADROOM", "NO_HEADROOM,NO_HEADROOM", "NONE", "", "None", "NO HEADROOM")
) + (
    ("a busy house but tonight reads ASKED (this window was attempted: not the quiet case): warns", dict(RL_BUSY, tonight="ASKED"), True),
    ("a busy house but the tonight sensor is unavailable (a stale blockers attribute must not silence it): warns", dict(RL_BUSY, tonight="unavailable"), True),
    ("a busy house but the tonight sensor reads unknown (a stale blockers attribute must not silence it): warns", dict(RL_BUSY, tonight="unknown"), True),
    ("a busy house but the tonight sensor is missing: warns", dict(tonight=None, lease="off", tb="NO_HEADROOM"), True),
    ("a busy house but the tonight record has no blockers attribute: warns", dict(tonight="NOT_READY", lease="off"), True),
    ("a busy house and a Dump runs: warns (a Dump never gets NO_HEADROOM)", dict(RL_BUSY, dump="on"), True),
    ("a busy house and both lease flags read on: warns", dict(RL_BUSY, fp="on", dump="on"), True),
    ("a busy house and Free Power runs: no warning (the supervised clause allows NO_HEADROOM beside a readable headroom)", dict(RL_BUSY, fp="on"), False),
    ("a busy house but the Gentle operator-needed flag reads on: warns", dict(RL_BUSY, need="on"), True),
    ("a busy house but the Gentle snapshot flag reads on: warns", dict(RL_BUSY, snap="on"), True),
    ("a busy house but the Gentle operation-in-progress flag reads on: warns", dict(RL_BUSY, gop="on"), True),
    ("a busy house and the Gentle active flag cannot be read: warns", dict(tonight="NOT_READY", lease="unavailable", tb="NO_HEADROOM"), True),
    ("a busy house and the Gentle active flag reads unknown: warns", dict(tonight="NOT_READY", lease="unknown", tb="NO_HEADROOM"), True),
    ("a busy house and the Gentle active flag is missing: warns", dict(tonight="NOT_READY", lease="absent", tb="NO_HEADROOM"), True),
) + tuple(
    (f"a busy house but the Gentle {_what} flag {_how}: warns", dict(RL_BUSY, **{_key: _val}), True)
    for _what, _key in (("operator-needed", "need"), ("snapshot", "snap"), ("operation-in-progress", "gop"))
    for _how, _val in (("cannot be read", "unavailable"), ("reads unknown", "unknown"), ("is missing", None))
) + tuple(
    (f"a busy house but the {_what} flag {_how}: warns", dict(RL_BUSY, **{_key: _val}), True)
    for _what, _key in (("Free Power", "fp"), ("Dump to Grid", "dump"))
    for _how, _val in (("cannot be read", "unavailable"), ("reads unknown", "unknown"), ("is missing", "absent"))
)


# DEF-R3V-2: (name, what the model is told, check of the message text)
RL_BLOCKERS_ALL = "AUTOMATION_DISABLED,RECOVERY_LATCH,DONGLE_UNAVAILABLE,FIRMWARE_NOT_R1,SUPERVISION_UNSTABLE,URM_NOT_READY,PROFILE_NOT_VALID,LIVE_NOT_MATCH,MORE"
RL_CASES_TEXT = (
    ("the message names LEASE_OPEN from the tonight record, not the daytime PLAN_INVALID of the readiness", dict(tonight="NOT_READY", lease="off", tb="LEASE_OPEN", rb="PLAN_INVALID"), lambda x: "LEASE_OPEN" in x and "PLAN_INVALID" not in x),
    ("tonight reads ASKED (a lapse after the lease of the night) with a blocker that differs from the readiness one: the message names the tonight blocker", dict(tonight="ASKED", lease="off", tb="AUTOMATION_DISABLED", rb="PLAN_INVALID"), lambda x: "AUTOMATION_DISABLED" in x and "PLAN_INVALID" not in x),
    ("the message names a blocker that exists only in the tonight record (DECISION_OPEN)", dict(tonight="NOT_READY", lease="off", tb="DECISION_OPEN", rb="PLAN_INVALID"), lambda x: "DECISION_OPEN" in x and "PLAN_INVALID" not in x),
    ("the message names the real lapse of the tonight record (AUTOMATION_DISABLED) while the readiness says PLAN_INVALID", dict(tonight="NOT_READY", lease="off", tb="AUTOMATION_DISABLED", rb="PLAN_INVALID"), lambda x: "AUTOMATION_DISABLED" in x and "PLAN_INVALID" not in x),
    ("a missing tonight sensor falls back to the blockers of the readiness", dict(tonight=None, lease="off", rb="LEGACY_NOT_RETIRED"), lambda x: "LEGACY_NOT_RETIRED" in x and "None" not in x and "unknown" not in x),
    ("an unavailable tonight sensor falls back to the blockers of the readiness", dict(tonight="unavailable", lease="off", tb="unavailable", rb="LEGACY_NOT_RETIRED"), lambda x: "LEGACY_NOT_RETIRED" in x and "unavailable" not in x),
    ("a tonight record with no blockers attribute falls back to the blockers of the readiness", dict(tonight="NOT_READY", lease="off", rb="LEGACY_NOT_RETIRED"), lambda x: "LEGACY_NOT_RETIRED" in x and "None" not in x),
    ("a tonight record that lists nothing (NONE) falls back to the blockers of the readiness", dict(tonight="ASKED", lease="off", tb="NONE", rb="LEGACY_NOT_RETIRED"), lambda x: "LEGACY_NOT_RETIRED" in x and "NONE" not in x),
    ("a very long list of tonight blockers: the message stays plain ASCII within 200 characters, still starts with the sentence, and the sensor's own text attribute is already cut at 200 (the raise script would cut it too)", dict(tonight="NOT_READY", lease="off", tb=RL_BLOCKERS_ALL), lambda x: len(x) <= 200 and W.text_problems(x) == [] and x.startswith("Unattended Gentle charging is paused: AUTOMATION_DISABLED,") and 190 <= len(RL_LAST["attr"]) <= 200),
    ("odd characters in the blockers are replaced, never passed on", dict(tonight="NOT_READY", lease="off", tb="LEASE_OPEN;<b>x</b>"), lambda x: "<" not in x and ";" not in x and W.text_problems(x) == []),
)


RL_KILLS: dict = {}     # how often a fact has already caught a mutant: a mutant run tries the facts that caught most mutants first (a mutant needs to lose only one fact, so the answer is the same and the run is much shorter)


def _rl_items(docs):
    items = []
    for name, t, l, want in RL_CASES:
        items.append((name, lambda t=t, l=l, want=want: (rl_raises(t, l, docs) == 1) == want))
    for name, kw, want in RL_CASES_LEASE:
        items.append((name, lambda kw=kw, want=want: (rl_raises(docs=docs, **kw) == 1) == want))
    for name, kw, want in RL_CASES_BUSY:
        items.append((name, lambda kw=kw, want=want: (rl_raises(docs=docs, **kw) == 1) == want))
    for name, kw, okf in RL_CASES_TEXT:
        def _text_fact(kw=kw, okf=okf):
            got = rl_events(docs=docs, **kw)
            return len(got) == 1 and okf(got[0]["text"])
        items.append((name, _text_fact))
    items.append(("unattended Gentle not allowed: no warning in any case (attended use is not a lapse)", lambda: rl_raises("NOT_READY", "off", docs, allowed="off") == 0))
    items.append(("readiness UNATTENDED_READY: no warning", lambda: rl_raises("NOT_READY", "off", docs, rd="UNATTENDED_READY", rb="NONE") == 0))
    return items


def rl_facts(docs=None, stop_on_loss=False):
    """{fact: held}. With stop_on_loss the run ends at the first lost fact (a mutant needs to lose only one), trying the facts that caught the most mutants so far first."""
    items = _rl_items(docs)
    if stop_on_loss:
        items.sort(key=lambda it: -RL_KILLS.get(it[0], 0))
    out = {}
    for name, fn in items:
        out[name] = fn()
        if stop_on_loss and not out[name]:
            RL_KILLS[name] = RL_KILLS.get(name, 0) + 1
            return out
    return out


_rl_real = rl_facts()
for _name, _ok in _rl_real.items():
    check(f"DEF-R3-RL: {_name}", _ok)


def _mut_rl(old, new):
    d_ = copy.deepcopy(DOCS["ecco_alerts"])
    sen = _rl_sensor(d_)
    assert sen["state"].count(old) == 1, old
    sen["state"] = sen["state"].replace(old, new)
    return {"ecco_alerts": d_}


def _mut_rl_text(old, new):
    d_ = copy.deepcopy(DOCS["ecco_alerts"])
    sen = _rl_sensor(d_)
    assert sen["attributes"]["text"].count(old) == 1, old
    sen["attributes"]["text"] = sen["attributes"]["text"].replace(old, new)
    return {"ecco_alerts": d_}


RL_OLD_TEXT = ("{{ ('Unattended Gentle charging is paused: ' ~ (states('sensor.ecco_readiness_gentle_blockers') | regex_replace('[^A-Za-z0-9_,]', '?'))[:90]\n"
               "   ~ '. Until it clears the inverter charges on its own cheap-rate schedule. See the Gentle readiness on the Geek view.')[:200] }}")
_RL_TONIGHT_CL = " and states('sensor.ecco_gentle_tonight') not in ['READY', 'IDLE']"
_RL_LEASE_CL = " and not is_state('binary_sensor.ecco_clock_dongle_gentle_charge_active', 'on')"
_RL_MUTANTS = {
    "the tonight clause is missing (the first proposal: the normal evening warns)": _mut_rl(_RL_TONIGHT_CL, ""),
    "the lease clause is missing (the middle of every unattended night warns)": _mut_rl(_RL_LEASE_CL, ""),
    "READY is missing from the quiet list": _mut_rl("['READY', 'IDLE']", "['IDLE']"),
    "IDLE is missing from the quiet list": _mut_rl("['READY', 'IDLE']", "['READY']"),
    "the tonight clause is turned round (in instead of not in)": _mut_rl(" not in ['READY', 'IDLE']", " in ['READY', 'IDLE']"),
    "ASKED is added to the quiet list (a lapse after the lease is silent)": _mut_rl("['READY', 'IDLE']", "['READY', 'IDLE', 'ASKED']"),
    "NOT_READY is added to the quiet list (a real lapse is silent)": _mut_rl("['READY', 'IDLE']", "['READY', 'IDLE', 'NOT_READY']"),
    "unavailable is added to the quiet list (a missing sensor silences the warning: not fail-safe)": _mut_rl("['READY', 'IDLE']", "['READY', 'IDLE', 'unavailable', 'unknown']"),
    "the lease clause is turned round (the warning is quiet only while the lease is OFF)": _mut_rl("not is_state('binary_sensor.ecco_clock_dongle_gentle_charge_active', 'on')", "not is_state('binary_sensor.ecco_clock_dongle_gentle_charge_active', 'off')"),
    "the lease clause needs a readable flag (an unavailable flag silences the warning: not fail-safe)": _mut_rl("not is_state('binary_sensor.ecco_clock_dongle_gentle_charge_active', 'on')", "states('binary_sensor.ecco_clock_dongle_gentle_charge_active') == 'off'"),
    "the allowed clause is missing (attended use warns)": _mut_rl("is_state('input_boolean.ecco_gentle_unattended_allowed', 'on') and ", ""),
    # DEF-R3V-1 and P95HA-1/2/3: the quiet clause of the supervised Free Power or Dump day, one mutant for every part of it
    "the supervised-day clause is missing (every supervised Free Power or Dump past 10 minutes warns)": _mut_rl(" and not supervised", ""),
    "the allow list is not tested (any blockers are quiet while a lease flag is on)": _mut_rl("(tl | reject('in', okl) | list | length) == 0", "True"),
    "the allow list is a substring test (a real lapse listed with LEASE_OPEN is silent)": _mut_rl("(tl | reject('in', okl) | list | length) == 0", "'LEASE_OPEN' in (state_attr('sensor.ecco_gentle_tonight', 'blockers') | string)"),
    "the allow list is missing LEASE_OPEN": _mut_rl("['LEASE_OPEN', 'URM_NOT_READY', 'LIVE_NOT_MATCH', 'START_TIME_PASSED']", "['URM_NOT_READY', 'LIVE_NOT_MATCH', 'START_TIME_PASSED']"),
    "the allow list is missing URM_NOT_READY": _mut_rl("['LEASE_OPEN', 'URM_NOT_READY', 'LIVE_NOT_MATCH', 'START_TIME_PASSED']", "['LEASE_OPEN', 'LIVE_NOT_MATCH', 'START_TIME_PASSED']"),
    "the allow list is missing LIVE_NOT_MATCH": _mut_rl("['LEASE_OPEN', 'URM_NOT_READY', 'LIVE_NOT_MATCH', 'START_TIME_PASSED']", "['LEASE_OPEN', 'URM_NOT_READY', 'START_TIME_PASSED']"),
    "the allow list is missing START_TIME_PASSED": _mut_rl("['LEASE_OPEN', 'URM_NOT_READY', 'LIVE_NOT_MATCH', 'START_TIME_PASSED']", "['LEASE_OPEN', 'URM_NOT_READY', 'LIVE_NOT_MATCH']"),
    "WINDOW_TOO_LONG is not allowed while Free Power runs (the 11:30 supervised day warns)": _mut_rl("(['WINDOW_TOO_LONG'] if fp else [])", "[]"),
    "WINDOW_TOO_LONG is allowed during a Dump too (a table that is really wrong is silent)": _mut_rl("(['WINDOW_TOO_LONG'] if fp else [])", "['WINDOW_TOO_LONG']"),
    "the allow list also holds RESTORE_MODE_NOT_FULL (a recovery mode that is not FULL is silent)": _mut_rl("'START_TIME_PASSED']", "'START_TIME_PASSED', 'RESTORE_MODE_NOT_FULL']"),
    "the allow list also holds AUTOMATION_DISABLED (a switched-off automation is silent)": _mut_rl("'START_TIME_PASSED']", "'START_TIME_PASSED', 'AUTOMATION_DISABLED']"),
    "the allow list also holds DECISION_OPEN (an open owner decision is silent)": _mut_rl("'START_TIME_PASSED']", "'START_TIME_PASSED', 'DECISION_OPEN']"),
    "the allow list also holds PLAN_INVALID and NO_HEADROOM for every lease kind and every plan code": _mut_rl("'START_TIME_PASSED']", "'START_TIME_PASSED', 'PLAN_INVALID', 'NO_HEADROOM']"),
    # P95T-1/2/3: one mutant for every new part of the allow list, removed and (where it is limited to Free Power or to a plan code) allowed too widely
    "NO_HEADROOM is not allowed while Free Power runs (the 8 kW day warns)": _mut_rl("(['NO_HEADROOM'] if (fp and room_ok) else [])", "[]"),
    "NO_HEADROOM is allowed during a Dump too": _mut_rl("(['NO_HEADROOM'] if (fp and room_ok) else [])", "['NO_HEADROOM']"),
    # P95R2-2: the numbers the two words hide must read as numbers: one mutant for every input, one for each group left out, and one for a test that is weaker than is_number
    "NO_HEADROOM is allowed without reading the start headroom and the floor at all (an unreadable input is silent)": _mut_rl("(fp and room_ok)", "fp"),
    "NO_HEADROOM does not need the start headroom to read as a number (an unreadable import estimate or ceiling is silent)": _mut_rl("is_number(states('sensor.ecco_readiness_start_headroom')) and ", ""),
    "NO_HEADROOM does not need the Gentle floor to read as a number (an unreadable floor is silent)": _mut_rl(" and is_number(states('input_number.ecco_gentle_floor'))", ""),
    "the start headroom counts as readable when it is not unavailable (unknown or a word passes)": _mut_rl("is_number(states('sensor.ecco_readiness_start_headroom'))", "states('sensor.ecco_readiness_start_headroom') != 'unavailable'"),
    "the Gentle floor counts as readable when it is not unavailable (unknown or a word passes)": _mut_rl("is_number(states('input_number.ecco_gentle_floor'))", "states('input_number.ecco_gentle_floor') != 'unavailable'"),
    "PLAN_INVALID is allowed without reading register 230 and register 210 at all (an unreadable register is silent)": _mut_rl("(regs_ok and lim_ok and imp_ok and (", "(True and lim_ok and imp_ok and ("),
    "PLAN_INVALID does not need register 230 to read as a number (an unreadable register 230 is silent)": _mut_rl("is_number(states('sensor.ecco_clock_dongle_ecco_grid_charge_current')) and ", ""),
    "PLAN_INVALID does not need register 210 to read from 60 to 400 A at all (an unreadable or impossible register 210 is silent)": _mut_rl(" and (states('sensor.ecco_clock_dongle_ecco_battery_max_charge') | float(-1)) >= 60 and (states('sensor.ecco_clock_dongle_ecco_battery_max_charge') | float(-1)) <= 400", ""),
    # P95R2B-2: every edge of the two ranges, each side dropped and each edge moved by one, and an unreadable value that parses as a value inside the range
    "register 210 has no lower bound (a register 210 of 0 or 59 A is silent)": _mut_rl(" and (states('sensor.ecco_clock_dongle_ecco_battery_max_charge') | float(-1)) >= 60", ""),
    "register 210 has no upper bound (a register 210 above 400 A is silent)": _mut_rl(" and (states('sensor.ecco_clock_dongle_ecco_battery_max_charge') | float(-1)) <= 400", ""),
    "register 210 lower edge moved to 59 A": _mut_rl("(states('sensor.ecco_clock_dongle_ecco_battery_max_charge') | float(-1)) >= 60", "(states('sensor.ecco_clock_dongle_ecco_battery_max_charge') | float(-1)) >= 59"),
    "register 210 lower edge excludes 60 A": _mut_rl("(states('sensor.ecco_clock_dongle_ecco_battery_max_charge') | float(-1)) >= 60", "(states('sensor.ecco_clock_dongle_ecco_battery_max_charge') | float(-1)) > 60"),
    "register 210 upper edge moved to 401 A": _mut_rl("(states('sensor.ecco_clock_dongle_ecco_battery_max_charge') | float(-1)) <= 400", "(states('sensor.ecco_clock_dongle_ecco_battery_max_charge') | float(-1)) <= 401"),
    "register 210 upper edge excludes 400 A": _mut_rl("(states('sensor.ecco_clock_dongle_ecco_battery_max_charge') | float(-1)) <= 400", "(states('sensor.ecco_clock_dongle_ecco_battery_max_charge') | float(-1)) < 400"),
    "an unreadable register 210 reads as a value inside the range": _mut_rl("(states('sensor.ecco_clock_dongle_ecco_battery_max_charge') | float(-1)) >= 60", "(states('sensor.ecco_clock_dongle_ecco_battery_max_charge') | float(100)) >= 60"),
    "PLAN_INVALID does not need the import ceiling to read from 3000 to 11000 W at all (an unreadable or impossible ceiling is silent)": _mut_rl("regs_ok and lim_ok and imp_ok and (", "regs_ok and lim_ok and ("),
    "the import ceiling has no lower bound (a ceiling of 2000 W is silent)": _mut_rl("(states('input_number.ecco_gentle_import_ceiling') | float(-1)) >= 3000 and ", ""),
    "the import ceiling has no upper bound (a ceiling above 11000 W is silent)": _mut_rl(" and (states('input_number.ecco_gentle_import_ceiling') | float(-1)) <= 11000", ""),
    "the import ceiling lower edge moved to 2999 W": _mut_rl("(states('input_number.ecco_gentle_import_ceiling') | float(-1)) >= 3000", "(states('input_number.ecco_gentle_import_ceiling') | float(-1)) >= 2999"),
    "the import ceiling lower edge excludes 3000 W": _mut_rl("(states('input_number.ecco_gentle_import_ceiling') | float(-1)) >= 3000", "(states('input_number.ecco_gentle_import_ceiling') | float(-1)) > 3000"),
    "the import ceiling upper edge moved to 11001 W": _mut_rl("(states('input_number.ecco_gentle_import_ceiling') | float(-1)) <= 11000", "(states('input_number.ecco_gentle_import_ceiling') | float(-1)) <= 11001"),
    "the import ceiling upper edge excludes 11000 W": _mut_rl("(states('input_number.ecco_gentle_import_ceiling') | float(-1)) <= 11000", "(states('input_number.ecco_gentle_import_ceiling') | float(-1)) < 11000"),
    "an unreadable import ceiling reads as a value inside the range": _mut_rl("(states('input_number.ecco_gentle_import_ceiling') | float(-1)) >= 3000", "(states('input_number.ecco_gentle_import_ceiling') | float(5000)) >= 3000"),
    # P95R2B-1: one mutant for every added input, one for the group left out, and one for a test that is weaker than is_number
    "PLAN_INVALID is allowed without reading the staged limits and the aim buffer at all (an unreadable one is silent)": _mut_rl("regs_ok and lim_ok and imp_ok and (", "regs_ok and imp_ok and ("),
    "PLAN_INVALID does not need the staged maximum current to read as a number (an unreadable one is silent)": _mut_rl("is_number(states('number.ecco_clock_dongle_gentle_charge_maximum_current')) and ", ""),
    "PLAN_INVALID does not need the staged minimum current to read as a number (an unreadable one is silent)": _mut_rl("is_number(states('number.ecco_clock_dongle_gentle_charge_minimum_current')) and ", ""),
    "PLAN_INVALID does not need the aim buffer to read as a number (an unreadable one is silent)": _mut_rl(" and is_number(states('input_number.ecco_gentle_aim_buffer'))", ""),
    "the staged maximum current counts as readable when it is not unavailable (unknown or a word passes)": _mut_rl("is_number(states('number.ecco_clock_dongle_gentle_charge_maximum_current'))", "states('number.ecco_clock_dongle_gentle_charge_maximum_current') != 'unavailable'"),
    "the staged minimum current counts as readable when it is not unavailable (unknown or a word passes)": _mut_rl("is_number(states('number.ecco_clock_dongle_gentle_charge_minimum_current'))", "states('number.ecco_clock_dongle_gentle_charge_minimum_current') != 'unavailable'"),
    "the aim buffer counts as readable when it is not unavailable (unknown or a word passes)": _mut_rl("is_number(states('input_number.ecco_gentle_aim_buffer'))", "states('input_number.ecco_gentle_aim_buffer') != 'unavailable'"),
    "register 230 counts as readable when it is not unavailable (unknown or a word passes)": _mut_rl("is_number(states('sensor.ecco_clock_dongle_ecco_grid_charge_current'))", "states('sensor.ecco_clock_dongle_ecco_grid_charge_current') != 'unavailable'"),
    "PLAN_INVALID is not allowed while Free Power runs (every real Free Power day warns)": _mut_rl("(['PLAN_INVALID'] if fp_plan else [])", "[]"),
    "PLAN_INVALID is allowed during a Dump too (the plan code test is not tied to Free Power)": _mut_rl("{%- set fp_plan = fp and (", "{%- set fp_plan = ("),
    "PLAN_INVALID is allowed for any plan code while Free Power runs (the plan code is not read)": _mut_rl("(['PLAN_INVALID'] if fp_plan else [])", "(['PLAN_INVALID'] if fp else [])"),
    "the plan code BAD;ORIGINAL_INVALID is not allowed": _mut_rl("pi.startswith('BAD;ORIGINAL_INVALID;') or ", ""),
    "the plan code BAD;WINDOW_TOO_FAR is not allowed": _mut_rl("pi.startswith('BAD;WINDOW_TOO_FAR;') or ", ""),
    "the plan code BAD;WINDOW_ENDING is not allowed": _mut_rl(" or pi.startswith('BAD;WINDOW_ENDING;')", ""),
    "the plan code is a prefix test without the closing semicolon (a longer code name passes)": _mut_rl("pi.startswith('BAD;ORIGINAL_INVALID;')", "pi.startswith('BAD;ORIGINAL_INVALID')"),
    "an unreadable plan inputs sensor counts as a lease-caused plan code (not fail-safe)": _mut_rl("pi.startswith('BAD;ORIGINAL_INVALID;')", "(pi.startswith('BAD;ORIGINAL_INVALID;') or pi in ['unknown', 'unavailable'])"),
    "a plan code written in other letters counts as the lease code": _mut_rl("pi.startswith('BAD;ORIGINAL_INVALID;')", "pi.lower().startswith('bad;original_invalid;')"),
    # P95T-6: the two Gentle flags
    "the Gentle operator-needed flag is not required to read off": _mut_rl("is_state('binary_sensor.ecco_clock_dongle_gentle_charge_operator_needed', 'off') and ", ""),
    "the Gentle snapshot flag is not required to read off": _mut_rl(" and is_state('binary_sensor.ecco_clock_dongle_gentle_charge_snapshot_valid', 'off')", ""),
    "an unreadable Gentle operator-needed flag counts as off (not fail-safe)": _mut_rl("is_state('binary_sensor.ecco_clock_dongle_gentle_charge_operator_needed', 'off')", "not is_state('binary_sensor.ecco_clock_dongle_gentle_charge_operator_needed', 'on')"),
    "an unreadable Gentle snapshot flag counts as off (not fail-safe)": _mut_rl("is_state('binary_sensor.ecco_clock_dongle_gentle_charge_snapshot_valid', 'off')", "not is_state('binary_sensor.ecco_clock_dongle_gentle_charge_snapshot_valid', 'on')"),
    "the four Gentle flags are not read at all": _mut_rl("supervised = gentle_off and ", "supervised = "),
    "an empty list or a trailing comma counts as allowed": _mut_rl("(tl | reject('in', okl) | list | length) == 0", "(tl | reject('in', okl + ['']) | list | length) == 0"),
    "a missing blockers attribute counts as allowed (the word None is read as LEASE_OPEN)": _mut_rl("| string).split(',') -%}", "| string | replace('None', 'LEASE_OPEN')).split(',') -%}"),
    "the NONE word counts as allowed": _mut_rl("(tl | reject('in', okl) | list | length) == 0", "(tl | reject('in', okl + ['NONE']) | list | length) == 0"),
    "the supervised-day clause does not read the state of the tonight sensor (a stale blockers attribute of a record that turned unavailable would silence the warning)": _mut_rl("states('sensor.ecco_gentle_tonight') == 'NOT_READY' and (tl", "(tl"),
    "the supervised-day clause is also quiet when tonight reads ASKED": _mut_rl("states('sensor.ecco_gentle_tonight') == 'NOT_READY' and (tl", "states('sensor.ecco_gentle_tonight') in ['NOT_READY', 'ASKED'] and (tl"),
    "the supervised-day clause needs no Free Power or Dump flag (the lease words alone are silent for ever)": _mut_rl("gentle_off and one_lease and ", "gentle_off and "),
    "the supervised-day clause ignores the Dump flag (a supervised Dump day warns)": _mut_rl(" or (dg and is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off'))", ""),
    "the supervised-day clause ignores the Free Power flag (a supervised Free Power day warns)": _mut_rl("(fp and is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'off')) or ", ""),
    # P95R2-3 and P95R2-4: exactly ONE lease flag on and the other off; the active and operation-in-progress flags of the Gentle charge read off
    "both lease flags on count as one lease (Free Power and Dump together are silent)": _mut_rl("(fp and is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'off')) or (dg and is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off'))", "(fp or dg)"),
    "the Dump flag need not read off while Free Power runs (an unreadable or set Dump flag is silent)": _mut_rl("(fp and is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'off'))", "fp"),
    "the Free Power flag need not read off while a Dump runs (an unreadable or set Free Power flag is silent)": _mut_rl("(dg and is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off'))", "dg"),
    "an unreadable Dump flag counts as off while Free Power runs (not fail-safe)": _mut_rl("(fp and is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'off'))", "(fp and not is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'on'))"),
    "an unreadable Free Power flag counts as off while a Dump runs (not fail-safe)": _mut_rl("(dg and is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off'))", "(dg and not is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'on'))"),
    "the Gentle active flag is not required to read off (an unreadable active flag is silent)": _mut_rl("is_state('binary_sensor.ecco_clock_dongle_gentle_charge_active', 'off') and ", ""),
    "an unreadable Gentle active flag counts as off (not fail-safe)": _mut_rl("is_state('binary_sensor.ecco_clock_dongle_gentle_charge_active', 'off')", "not is_state('binary_sensor.ecco_clock_dongle_gentle_charge_active', 'on')"),
    "the Gentle operation-in-progress flag is not required to read off (an unreadable flag is silent)": _mut_rl("is_state('binary_sensor.ecco_clock_dongle_gentle_charge_operation_in_progress', 'off') and ", ""),
    "an unreadable Gentle operation-in-progress flag counts as off (not fail-safe)": _mut_rl("is_state('binary_sensor.ecco_clock_dongle_gentle_charge_operation_in_progress', 'off')", "not is_state('binary_sensor.ecco_clock_dongle_gentle_charge_operation_in_progress', 'on')"),
    "the supervised-day clause treats an unreadable Free Power flag as running (not fail-safe)": _mut_rl("{%- set fp = is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'on') -%}", "{%- set fp = states('binary_sensor.ecco_clock_dongle_free_power_active') != 'off' -%}"),
    "the supervised-day clause treats an unreadable Dump flag as running (not fail-safe)": _mut_rl("{%- set dg = is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'on') -%}", "{%- set dg = states('binary_sensor.ecco_clock_dongle_dump_to_grid_active') != 'off' -%}"),
    # P95HA-L1 and P95LO-1: the busy-house clause, one mutant for every part of it
    "the busy-house clause is missing (a busy house warns after 10 minutes)": _mut_rl(" and not busy_quiet", ""),
    "the busy-house clause does not need the start headroom and the floor to read as numbers (an unreadable import is silent)": _mut_rl("tl == ['NO_HEADROOM'] and room_ok and ", "tl == ['NO_HEADROOM'] and "),
    "the busy-house clause lets NO_HEADROOM stand beside other words (any list holding it is silent)": _mut_rl("tl == ['NO_HEADROOM'] and room_ok", "'NO_HEADROOM' in tl and room_ok"),
    "the busy-house clause is quiet for any list (the word is not tested at all)": _mut_rl("tl == ['NO_HEADROOM'] and room_ok", "room_ok"),
    "the busy-house clause does not need the four Gentle flags off (a restore owed or an unreadable Gentle flag is silent)": _mut_rl("room_ok and gentle_off and is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off') and is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'off') and states('sensor.ecco_gentle_tonight') == 'NOT_READY' -%}",
                                         "room_ok and is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off') and is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'off') and states('sensor.ecco_gentle_tonight') == 'NOT_READY' -%}"),
    "the busy-house clause does not need the Free Power flag to read off (an unreadable flag is silent)": _mut_rl("gentle_off and is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off') and is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'off') and states('sensor.ecco_gentle_tonight') == 'NOT_READY' -%}",
                                                                                                                  "gentle_off and is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'off') and states('sensor.ecco_gentle_tonight') == 'NOT_READY' -%}"),
    "the busy-house clause does not need the Dump flag to read off (an unreadable or set flag is silent)": _mut_rl("gentle_off and is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off') and is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'off') and states('sensor.ecco_gentle_tonight') == 'NOT_READY' -%}",
                                                                                                          "gentle_off and is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off') and states('sensor.ecco_gentle_tonight') == 'NOT_READY' -%}"),
    "the busy-house clause treats an unreadable Free Power flag as off (not fail-safe)": _mut_rl("gentle_off and is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off') and is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'off') and states('sensor.ecco_gentle_tonight') == 'NOT_READY' -%}",
                                                                                                "gentle_off and not is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'on') and is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'off') and states('sensor.ecco_gentle_tonight') == 'NOT_READY' -%}"),
    "the busy-house clause treats an unreadable Dump flag as off (not fail-safe)": _mut_rl("gentle_off and is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off') and is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'off') and states('sensor.ecco_gentle_tonight') == 'NOT_READY' -%}",
                                                                                          "gentle_off and is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off') and not is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'on') and states('sensor.ecco_gentle_tonight') == 'NOT_READY' -%}"),
    "the busy-house clause does not read the state of the tonight sensor (a stale blockers attribute of an unreadable record is silent)": _mut_rl("is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'off') and states('sensor.ecco_gentle_tonight') == 'NOT_READY' -%}",
                                                                                                                                              "is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'off') -%}"),
    "the busy-house clause is also quiet when tonight reads ASKED": _mut_rl("is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'off') and states('sensor.ecco_gentle_tonight') == 'NOT_READY' -%}",
                                                                           "is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'off') and states('sensor.ecco_gentle_tonight') in ['NOT_READY', 'ASKED'] -%}"),
    # DEF-R3V-2: the text
    "the message prints the blockers of the readiness again (the old source)": _mut_rl_text(DOCS["ecco_alerts"] and _rl_sensor(DOCS["ecco_alerts"])["attributes"]["text"], RL_OLD_TEXT),
    "the message has no fall-back (a missing or unavailable tonight sensor prints its own words)": _mut_rl_text("tb if (states('sensor.ecco_gentle_tonight') in ['NOT_READY', 'ASKED'] and tb not in ['', 'NONE', 'None', 'unavailable', 'unknown']) else states('sensor.ecco_readiness_gentle_blockers')", "tb"),
    "the message ignores the tonight blockers while tonight reads ASKED (P95HA-3: a lapse after the lease of the night is named by the readiness words)": _mut_rl_text("in ['NOT_READY', 'ASKED']", "in ['NOT_READY']"),
    "the message is not cut at 200 characters": _mut_rl_text("')[:200] }}", "') }}"),
}
for _label, _docs in _RL_MUTANTS.items():
    _f = rl_facts(_docs, stop_on_loss=True)
    check(f"DEF-R3-RL negative control: a fact is LOST when {_label} (lost: {[k for k, v in _f.items() if not v][:1]})", not all(_f.values()))

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [9] never
T.section("9 never a write to the dongle or the inverter")
names = sorted({c[1] for c in ALL_CALLS})
ok_prefix = ("input_text.", "input_boolean.", "input_datetime.", "input_number.", "timer.", "persistent_notification.", "notify.mobile_app_OWNER_PHONE", SAVE)
check("across every scenario the only services called are helpers, timers, notifications, the phone and (H2-RS-01) Home Assistant's own state-file write", all(n.startswith(ok_prefix) for n in names), str(names))
check("H2-RS-01: the state-file write is the only homeassistant. service of the three packages and it is called only by the latch-persist automation",
      _re0.findall(r"homeassistant\.[a-z_]+", "\n".join(_re0.sub(r"(?m)^\s*#.*$", "", t) for t in FILES.values())) == [SAVE], str(_re0.findall(r"homeassistant\.[a-z_]+", allt)))
check("no esphome, button, switch, number or select call in any scenario", not [n for n in names if n.startswith(("esphome", "button", "switch", "number", "select", "script.turn"))])
# (until 25 Dec 2026 this check was the constant True; it now reads what the model recorded in every scenario that was closed with done(s))
check("the model recorded no unregistered service and no template error in any scenario that was closed with done(s)", ALL_MODEL_FAULTS == [], str(ALL_MODEL_FAULTS[:4]))

T.finish()
if FAILURES:
    sys.exit(1)
