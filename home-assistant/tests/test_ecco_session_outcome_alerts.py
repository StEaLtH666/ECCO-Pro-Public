"""Offline suite for the session outcome alerts (home-assistant/packages/ecco_session_outcome_alerts.yaml; ramp23, ha-fixes).

The package tells the owner on the phone when a SCHEDULED Free Power or Dump to Grid run failed, was missed, was blocked, is running, ended (early or as planned), is stuck past its
end time, or still owes a restore. It is read-only: its only service is script.ecco_alert_raise. The model is _wp2_sim.py, with the real alert helpers and alert scripts.

  [0] static      the only service is script.ecco_alert_raise; no helper, no control call; levels INFO and WARN only; eight valid keys; the reset list has them; every dongle entity exists in the firmware
  [1] results     every last-result kind for both features: FAILED, MISSED, UNCONFIRMED, BLOCKED (and the blocked texts that are NOT told), STARTED, a new run clearing the old notice
  [2] ends        a scheduled run that ends as planned, ends early, never restores, is not this schedule's, and the stuck and restore-owed conditions
  [3] never       across every scenario: no control call of any kind, no ALARM or CRITICAL, no latch, no critical push, no unregistered service
  [4] mutation    loosened variants of the package are caught
"""
from __future__ import annotations

import copy
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "tools"))
import yaml  # noqa: E402

import _wp2_sim as W  # noqa: E402

PKGS = HERE.parents[0] / "packages"
ROOT = HERE.parents[1]
PKG_PATH = PKGS / "ecco_session_outcome_alerts.yaml"
PKG_TEXT = PKG_PATH.read_text(encoding="utf-8")
PKG_RAW = PKG_PATH.read_bytes()
SCRIPTS_TEXT = (PKGS / "ecco_alert_scripts.yaml").read_text(encoding="utf-8")
D = W.D
T = W.Suite("session outcome alerts (ecco_session_outcome_alerts.yaml)")

# the repository's exit gate (registry/tests/test_offline_suite_exit_codes.py) wants a module-level FAILURES list, a check() that appends to it and a literal
# `if FAILURES:` that exits non-zero after the last check; the shared Suite object prints the PASS and FAIL lines and the summary
FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    T.check(name, ok, detail)
    if not ok:
        FAILURES.append(name)


PKG = yaml.load(PKG_TEXT, Loader=W._Loader)
NAMES = ("ecco_recovery_gate", "ecco_alert_helpers", "ecco_alert_scripts")
KEYS = ["ALR_FREE_POWER_RUN", "ALR_FREE_POWER_END", "ALR_FREE_POWER_RESTORE_OWED", "ALR_FREE_POWER_OVERDUE", "ALR_DUMP_RUN", "ALR_DUMP_END", "ALR_DUMP_RESTORE_OWED", "ALR_DUMP_OVERDUE"]

FEATURES = {
    "fp": dict(label="Free Power", slug="free_power", res="input_text.ecco_free_power_schedule_last_result", start="input_datetime.ecco_free_power_schedule_start",
               dur="input_number.ecco_free_power_schedule_duration", ends=f"sensor.{D}_free_power_ends_at", why=f"sensor.{D}_free_power_status",
               active=f"binary_sensor.{D}_free_power_active", snap=f"binary_sensor.{D}_free_power_snapshot_valid", run="ALR_FREE_POWER_RUN", end="ALR_FREE_POWER_END",
               owed="ALR_FREE_POWER_RESTORE_OWED", late="ALR_FREE_POWER_OVERDUE", other=f"binary_sensor.{D}_dump_to_grid_active"),
    "dump": dict(label="Dump to Grid", slug="dump_to_grid", res="input_text.ecco_dump_to_grid_schedule_last_result", start="input_datetime.ecco_dump_to_grid_schedule_start",
                 dur="input_number.ecco_dump_to_grid_schedule_duration", ends=f"sensor.{D}_dump_to_grid_ends_at", why=f"sensor.{D}_dump_to_grid_last_end_reason",
                 active=f"binary_sensor.{D}_dump_to_grid_active", snap=f"binary_sensor.{D}_dump_to_grid_snapshot_valid", run="ALR_DUMP_RUN", end="ALR_DUMP_END",
                 owed="ALR_DUMP_RESTORE_OWED", late="ALR_DUMP_OVERDUE", other=f"binary_sensor.{D}_free_power_active"),
}
ALL_CALLS: list[tuple] = []


def world(pkg: dict | None = None):
    """The real alert helpers and scripts, the package under test (a dict, so that a loosened copy can be loaded) and the entities the schedule packages and the dongle publish."""
    pack = dict(W.NORMAL)
    for f in FEATURES.values():
        pack.update({f["res"]: "", f["dur"]: "60", f["ends"]: "Inactive", f["why"]: "IDLE", f["active"]: "off", f["snap"]: "off"})
        pack[f["start"]] = W.S.local_str(W.START - 86400)
    sim = W.Sim()
    sim.load(*[str(PKGS / f"{n}.yaml") for n in NAMES])
    sim.load(copy.deepcopy(pkg if pkg is not None else PKG))
    for eid, val in pack.items():
        sim.states.setdefault(eid, (val, {}))
    sim.services["notify.mobile_app_OWNER_PHONE"] = True
    sim.start()
    sim.settle()
    return sim


def ev(s, key=None, kind=None):
    return [e for e in s.events_of("ecco_alert") if (key is None or e["key"] == key) and (kind is None or e["event"] == kind) and e["source"] != "script.ecco_alert_escalation"]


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
code = re.sub(r"(?m)^\s*#.*$", "", PKG_TEXT)
check("the package defines only template entities and automations (no helper, no script, no switch, no number, no recorder)", set(PKG) == {"template", "automation"}, str(sorted(PKG)))
services = sorted(set(re.findall(r"action: ([a-z_]+\.[a-z_]+)", code)))
check("the ONLY service the package calls is script.ecco_alert_raise", services == ["script.ecco_alert_raise"], str(services))
low = code.lower()
hits = [t for t in ("esphome", "button.", "switch.", "number.", "select.", "input_text.set_value", "input_boolean.turn", "input_number.set", "persistent_notification", "climate.", "modbus", "mqtt.",
                    "notify.", "script.turn_on", "restore_now", "end_gentle", "force_restore") if t in low.replace("input_number.ecco_", "").replace("number.ecco_clock_dongle", "")]
check("no control call, no helper write, no notice of its own and no dongle action anywhere outside comments", not hits, str(hits))
levels = sorted(set(re.findall(r"level: ([A-Z]+)", code)))
check("every alert of the package is an INFO or a WARN (no ALARM, no CRITICAL: nothing here can wake the owner like an alarm)", levels == ["INFO", "WARN"], str(levels))
found = sorted(set(re.findall(r"ALR_[A-Z0-9_]+", code)))
check("eight alert keys, each a valid key (ALR_ then upper case letters, digits and underscores, at most 40)", found == sorted(KEYS) and all(len(k) <= 40 and re.fullmatch(r"ALR_[A-Z0-9_]+", k) for k in found), str(found))
reset_block = SCRIPTS_TEXT[SCRIPTS_TEXT.index("      - repeat:\n          for_each:\n            - ALR_F4_FIRED"):]
check("the owner's reset list in ecco_alert_scripts.yaml names all eight keys and ALR_DRILL_EXPIRING (so the reset dismisses their notices)", all(f"- {k}\n" in reset_block for k in KEYS + ["ALR_DRILL_EXPIRING"]))
tpl = {e["unique_id"]: e for blk in PKG["template"] for kind in blk.values() for e in kind}
check("unique_id equals the object id of the name for every template entity, four entities", len(tpl) == 4 and all(W.slug(e["name"]) == u for u, e in tpl.items()), str(sorted(tpl)))
check("every condition sensor carries a key, a level WARN and a text of at most 200 characters (checked rendered below)", all(e["attributes"]["level"] == "WARN" and e["attributes"]["key"] in KEYS for e in tpl.values()))
check("ASCII only, LF only, no tab, no IP address, no URL", all(b < 128 for b in PKG_RAW) and b"\r" not in PKG_RAW and b"\t" not in PKG_RAW and "http" not in PKG_TEXT
      and not re.search(rb"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", PKG_RAW))
for need in ("READ-ONLY", "ONLY service it calls is script.ecco_alert_raise", "RUN RESULT", "RUN END", "RESTORE OWED", "STUCK", "no ALARM or CRITICAL"):
    check(f"the header states: {need!r}", need in PKG_TEXT)
FW = (ROOT / "firmware" / "ecco_clock_dongle_stage3_4_free_power.yaml").read_text(encoding="utf-8")
fw_names = {W.slug(n) for n in re.findall(r'(?m)^\s+name: "([^"]+)"', FW)}
ents = sorted(set(re.findall(r"\b(?:sensor|binary_sensor)\.ecco_clock_dongle_([a-z0-9_]+)", PKG_TEXT)))
check("every dongle entity the package reads exists in the firmware under that name", ents and all(e in fw_names for e in ents), str([e for e in ents if e not in fw_names]))
try:
    sys.path.insert(0, str(ROOT / "tools"))
    import ecco_site_render as render  # noqa: E402
    rendered, counts = render.render_text("home-assistant/packages/ecco_session_outcome_alerts.yaml", PKG_TEXT, render.parse_site({"schema": "ecco-site/1", "device_slug": "site_dongle"}), render.firmware_actions(ROOT))
    check("the site renderer accepts the package and renames every dongle entity", "ecco_clock_dongle" not in rendered and counts.get("entity", 0) >= 8, str(counts))
except Exception as exc:  # noqa: BLE001
    check("the site renderer accepts the package", False, f"{type(exc).__name__}: {exc}")

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- scenarios
SCEN: list[tuple[str, object]] = []


def scenario(name: str):
    def deco(fn):
        SCEN.append((name, fn))
        return fn
    return deco


def texts_ok(s, key) -> str | None:
    for e in ev(s, key):
        if W.text_problems(e["text"]) or e["level"] not in ("INFO", "WARN"):
            return f"{key}: {e['level']} {e['text']!r} {W.text_problems(e['text'])}"
    return None


# ---- [1] the schedule's last result ------------------------------------------------------------------------------------------------------------------------------------------
def results_for(fk):
    f = FEATURES[fk]
    lab = f["label"]
    gate = f"BLOCKED - the ECCO recovery latch is set or cannot be read; scheduled {lab} was disarmed and nothing started (reason RECOVERY_LATCH)"
    return [
        ("FAILED TO START - retries ended at 22:09: Modbus bus busy", "WARN", f"did NOT start"),
        ("FAILED TO START - IDLE (attempt 3; nothing written)", "WARN", "did NOT start"),
        ("MISSED - not started after a Home Assistant restart", "WARN", "was missed and NOT started"),
        ("MISSED - scheduled window already expired", "WARN", "was missed and NOT started"),
        ("MISSED - not started: the Home Assistant start time was unknown, so ECCO could not tell whether the start fell before it (failed closed)", "WARN", "was missed and NOT started"),
        (f"UNCONFIRMED - {lab} is active after a Home Assistant restart, but this schedule did not confirm that it started it", "WARN", "did not confirm that this run started it"),
        ("BLOCKED - the effective reserve (60%) leaves no room under the 90% Stop SOC limit; nothing started (reason RESERVE_TOO_HIGH)", "WARN", "was blocked and nothing started (reason RESERVE_TOO_HIGH)"),
        ("BLOCKED - plan override while this run was waiting (reason HOLD_ACTIVE;x)", "WARN", "(reason HOLD_ACTIVE?x)"),
        ("BLOCKED - no reason code in this one", "WARN", "was blocked and nothing started."),
        ("STARTED OK - running", "INFO", "is running as planned"),
        # not told: the owner's own actions, a refusal that asked nothing of the dongle, and a gate disarm that ALR_SCHEDULE_DISARMED already told
        (f"BLOCKED - {lab} already active", None, None),
        (gate, None, None),
        (f"BLOCKED - the scheduled export power cap cannot be read (the proven level or the dongle's power ceiling); disarmed, nothing started (reason POWER_CAP_UNREADABLE)", None, None),
        (f"CANCELLED - scheduled {lab} cancelled before it started", None, None),
        ("CANCELLED - scheduled event disarmed", None, None),
        ("REJECTED - scheduled start must be in the future", None, None),
        ("REJECTED - the start time is a skipped, repeated or unreadable local time (clock change); pick another time", None, None),
        ("SOMETHING NEW - a text this package does not know", None, None),
    ]


@scenario("every last-result kind, both features: told once at the right level with a plain text, or not told at all; never above WARN")
def _s1(pkg):
    for fk, f in FEATURES.items():
        for text, level, word in results_for(fk):
            s = world(pkg)
            s.set_state(f["res"], text)
            s.advance(1)
            got = [e for e in ev(s, f["run"]) if e["event"] != "CLEAR"]
            if level is None:
                if got:
                    return f"{fk} {text[:50]!r}: told {got[0]['level']} {got[0]['text']!r}"
                continue
            if len(got) != 1 or got[0]["level"] != level or word not in got[0]["text"] or (f["label"] not in got[0]["text"]):
                return f"{fk} {text[:50]!r}: {got}"
            if texts_ok(s, f["run"]):
                return texts_ok(s, f["run"])
            if level == "WARN" and (len(pushes(s)) != 1 or pushes(s, "critical") or notice(s, f["run"]) is None):
                return f"{fk} {text[:40]!r}: a WARN is one high-priority push and a notice: {len(pushes(s))} pushes"
            if latches(s) != {"deadman": "off", "hazard": "off", "supervisor": "off", "recovery": "off"}:
                return f"{fk} {text[:40]!r}: a latch was set {latches(s)}"
            done(s)


@scenario("the first result after a restart (from unknown or unavailable) is never told; from an empty result it is")
def _s2(pkg):
    for fk, f in FEATURES.items():
        for before in ("unknown", "unavailable"):
            s = world(pkg)
            s.set_state(f["res"], before)
            s.set_state(f["res"], "FAILED TO START - after a restart")
            s.advance(1)
            if ev(s, f["run"]):
                return f"{fk}: told from {before}"
        s = world(pkg)
        s.set_state(f["res"], "FAILED TO START - first one")
        s.advance(1)
        if len(ev(s, f["run"])) != 1:
            return f"{fk}: not told from an empty result"


@scenario("a rewrite of the same kind (FAILED after FAILED, STARTED after STARTED) is told once; a different kind after it is told again")
def _s3(pkg):
    for fk, f in FEATURES.items():
        s = world(pkg)
        s.set_state(f["res"], "FAILED TO START - first text")
        s.advance(1)
        s.set_state(f["res"], f"FAILED TO START - {f['label']} is active now, but this run did not confirm that it started it")
        s.advance(1)
        if len(ev(s, f["run"])) != 1:
            return f"{fk}: FAILED then FAILED told {len(ev(s, f['run']))} times"
        s.set_state(f["res"], "ARMED - waiting for 22:00")
        s.advance(1)
        s.set_state(f["res"], "STARTED OK - running")
        s.advance(1)
        s.set_state(f["res"], "STARTED OK - running (Home Assistant restarted during the session)")
        s.advance(1)
        got = [e for e in ev(s, f["run"]) if e["event"] != "CLEAR"]
        if [e["level"] for e in got] != ["WARN", "INFO"]:
            return f"{fk}: levels {[e['level'] for e in got]}"


@scenario("a new run (ARMED or STARTING) clears the old failure: a CLEAR event, the notice is dismissed")
def _s4(pkg):
    for fk, f in FEATURES.items():
        for new in ("ARMED - waiting for 22:00", "STARTING - attempt 1"):
            s = world(pkg)
            s.set_state(f["res"], "FAILED TO START - first text")
            s.advance(1)
            if notice(s, f["run"]) is None:
                return f"{fk}: no notice before"
            s.set_state(f["res"], new)
            s.advance(1)
            if len(ev(s, f["run"], "CLEAR")) != 1 or notice(s, f["run"]) is not None:
                return f"{fk} {new!r}: clear {len(ev(s, f['run'], 'CLEAR'))} notice {notice(s, f['run'])}"


@scenario("the retry texts of ONE run (STARTING again and again) clear the old notice once, not at every retry")
def _s4b(pkg):
    for fk, f in FEATURES.items():
        s = world(pkg)
        s.set_state(f["res"], "FAILED TO START - first text")
        s.advance(1)
        for i in range(1, 6):
            s.set_state(f["res"], f"STARTING - attempt {i} refused at the start gate (REJECTED - Modbus bus busy with another transaction); nothing written; retrying until 22:10")
            s.advance(1)
        if len(ev(s, f["run"], "CLEAR")) != 1:
            return f"{fk}: {len(ev(s, f['run'], 'CLEAR'))} clears for one run's retries"


# ---- [2] the lease ends ---------------------------------------------------------------------------------------------------------------------------------------------------------
def running(fk, pkg, started_min_ago=30, duration=60, result="STARTED OK - running"):
    """A scheduled run that started started_min_ago minutes ago: active on, snapshot on, the dongle's end time at the planned end."""
    f = FEATURES[fk]
    s = world(pkg)
    t0 = s.t
    s.set(f["start"], W.S.local_str(t0 - started_min_ago * 60))
    s.set(f["dur"], str(duration))
    s.set(f["res"], result)
    s.set(f["snap"], "on")
    s.set(f["ends"], W.S.local_str(t0 - started_min_ago * 60 + duration * 60))
    s.set_state(f["active"], "on")
    s.advance(1)
    return s, f, t0 - started_min_ago * 60 + duration * 60


@scenario("a scheduled run that ends as planned and is restored tells ONE quiet INFO: finished as planned, settings put back; and nothing else")
def _s5(pkg):
    for fk in FEATURES:
        s, f, planned = running(fk, pkg)
        s.advance(planned - s.t)
        s.set_state(f["active"], "off")
        s.advance(40)
        s.set_state(f["snap"], "off")
        s.advance(60)
        got = ev(s, f["end"])
        if len(got) != 1 or got[0]["level"] != "INFO" or "finished as planned" not in got[0]["text"] or "put back" not in got[0]["text"] or f["label"] not in got[0]["text"] or "EARLY" in got[0]["text"]:
            return f"{fk}: {got}"
        if texts_ok(s, f["end"]) or pushes(s, "critical") or ev(s, f["owed"]) or ev(s, f["late"]):
            return f"{fk}: extra alerts {texts_ok(s, f['end'])}"
        done(s)


@scenario("a scheduled run that ends EARLY and is restored tells ONE INFO with both times and what the dongle says, in plain lower case")
def _s6(pkg):
    for fk in FEATURES:
        s, f, planned = running(fk, pkg, started_min_ago=10, duration=60)
        s.set(f["why"], "STOP SOC REACHED")
        s.set_state(f["active"], "off")
        s.advance(30)
        s.set_state(f["snap"], "off")
        s.advance(60)
        got = ev(s, f["end"])
        if len(got) != 1 or got[0]["level"] != "INFO" or "ended EARLY" not in got[0]["text"] or "instead of" not in got[0]["text"] or "put back" not in got[0]["text"] \
                or "Dongle says: stop soc reached" not in got[0]["text"] or W.text_problems(got[0]["text"]):
            return f"{fk}: {got}"
        done(s)


@scenario("a run the schedule did not start (cancelled, failed, empty, owner-started, window not current) tells no end message")
def _s7(pkg):
    for fk in FEATURES:
        for res in ("CANCELLED - scheduled event disarmed", "FAILED TO START - x", "", "BLOCKED - already active", "ARMED - waiting for 22:00", "unknown"):
            s, f, planned = running(fk, pkg, result=res or "x")
            s.set(f["res"], res)
            s.advance(planned - s.t - 600)
            s.set_state(f["active"], "off")
            s.advance(60)
            s.set_state(f["snap"], "off")
            s.advance(60)
            if ev(s, f["end"]):
                return f"{fk} result {res!r}: told {ev(s, f['end'])[0]['text']!r}"
        # started far in the future or a run that ended an hour after its planned end (not this schedule's window any more)
        s, f, planned = running(fk, pkg, started_min_ago=5, duration=10)
        s.advance(3600)
        s.set_state(f["active"], "off")
        s.advance(40)
        s.set_state(f["snap"], "off")
        s.advance(60)
        if ev(s, f["end"]):
            return f"{fk}: told for a window that ended an hour ago"
        s, f, planned = running(fk, pkg)
        s.set(f["start"], W.S.local_str(s.t + 3600))
        s.set_state(f["active"], "off")
        s.advance(40)
        s.set_state(f["snap"], "off")
        s.advance(60)
        if ev(s, f["end"]):
            return f"{fk}: told for a run whose start is still in the future"


@scenario("a lease that ended but whose settings are NOT put back: no end message, the restore-owed WARN after 10 minutes, re-posted every 30 minutes, cleared when the snapshot is gone")
def _s8(pkg):
    for fk in FEATURES:
        s, f, planned = running(fk, pkg)
        s.advance(planned - s.t)
        t_end = s.t
        s.set_state(f["active"], "off")
        s.advance(6 * 60)
        if ev(s, f["end"]):
            return f"{fk}: an end message although the snapshot is still held"
        if ev(s, f["owed"]):
            return f"{fk}: restore owed before 10 minutes ({s.t - t_end} s)"
        s.advance(5 * 60)
        got = ev(s, f["owed"], "RAISE")
        if len(got) != 1 or got[0]["level"] != "WARN" or "not finished putting your inverter settings back" not in got[0]["text"] or notice(s, f["owed"]) is None or len(pushes(s, "critical")):
            return f"{fk}: {got} {len(pushes(s))}"
        if texts_ok(s, f["owed"]):
            return texts_ok(s, f["owed"])
        s.advance(31 * 60)
        if len(ev(s, f["owed"], "REPEAT")) < 1:
            return f"{fk}: no 30 minute repeat"
        s.set_state(f["snap"], "off")
        s.advance(2 * 60)
        if len(ev(s, f["owed"], "CLEAR")) != 1 or notice(s, f["owed"]) is not None:
            return f"{fk}: not cleared ({len(ev(s, f['owed'], 'CLEAR'))})"
        if ev(s, f["end"]):
            return f"{fk}: an end message after a late restore"
        if latches(s) != {"deadman": "off", "hazard": "off", "supervisor": "off", "recovery": "off"}:
            return f"{fk}: a latch {latches(s)}"
        done(s)


@scenario("restore owed never rises on a flag that cannot be read, while the lease is still on, or when no snapshot is held")
def _s9(pkg):
    for fk in FEATURES:
        for act, snap in (("off", "unknown"), ("off", "unavailable"), ("off", "off"), ("on", "on"), ("unknown", "on"), ("unavailable", "on")):
            s = world(pkg)
            s.set(FEATURES[fk]["active"], act)
            s.set_state(FEATURES[fk]["snap"], snap)
            s.advance(40 * 60)
            if ev(s, FEATURES[fk]["owed"]):
                return f"{fk}: raised for active={act} snapshot={snap}"
        s = world(pkg)
        s.set_state(FEATURES[fk]["snap"], "on")
        s.advance(9 * 60)
        s.set_state(FEATURES[fk]["snap"], "off")
        s.advance(5 * 60)
        s.set_state(FEATURES[fk]["snap"], "on")
        s.advance(9 * 60)
        if ev(s, FEATURES[fk]["owed"]):
            return f"{fk}: a flicker restarts the 10 minutes and must not accumulate"


@scenario("a lease still on more than 5 minutes after the dongle's own end time tells a WARN; clears when it ends; never on a text that is not a time")
def _s10(pkg):
    for fk in FEATURES:
        f = FEATURES[fk]
        s = world(pkg)
        s.set(f["snap"], "on")
        s.set(f["ends"], W.S.local_str(s.t - 3 * 60))
        s.set_state(f["active"], "on")
        s.advance(60)
        if ev(s, f["late"]):
            return f"{fk}: raised 4 minutes after the end time (the margin is 5): {ev(s, f['late'])[:1]}"
        s.advance(3 * 60)
        got = ev(s, f["late"], "RAISE")
        if len(got) != 1 or got[0]["level"] != "WARN" or "minutes after its planned end" not in got[0]["text"] or notice(s, f["late"]) is None or texts_ok(s, f["late"]):
            return f"{fk}: {got}"
        s.set_state(f["active"], "off")
        s.advance(2 * 60)
        if len(ev(s, f["late"], "CLEAR")) != 1 or notice(s, f["late"]) is not None:
            return f"{fk}: not cleared"
        for txt in ("Inactive", "Active - end time unavailable", "unknown", "unavailable", "", "2026-13-45 99:99:99", "soon", "1795780800"):
            s = world(pkg)
            s.set(f["snap"], "on")
            s.set(f["ends"], txt)
            s.set_state(f["active"], "on")
            s.advance(30 * 60)
            if ev(s, f["late"]):
                return f"{fk}: raised for the end time {txt!r}"
        s = world(pkg)
        s.set(f["snap"], "on")
        s.set(f["ends"], W.S.local_str(s.t + 600))
        s.set_state(f["active"], "on")
        s.advance(5 * 60)
        if ev(s, f["late"]):
            return f"{fk}: raised before the end time"
        done(s)


@scenario("every alert text the package can produce is plain ASCII within 200 characters and never advises END, Force, Accept, START or raising")
def _s11(pkg):
    for fk, f in FEATURES.items():
        s = world(pkg)
        for text, _lvl, _w in results_for(fk):
            s.set_state(f["res"], text)
            s.advance(1)
            s.set_state(f["res"], "ARMED - x")
            s.advance(1)
        for ent in ("free_power_restore_owed", "free_power_overdue", "dump_restore_owed", "dump_overdue"):
            attrs = s.states.get(f"binary_sensor.ecco_session_outcome_{ent}", ("", {}))[1]
            if attrs and W.text_problems(attrs.get("text", "")):
                return f"{ent}: {W.text_problems(attrs.get('text', ''))}"
        bad = [e for e in s.events_of("ecco_alert") if e["key"] in KEYS and W.text_problems(e["text"])]
        if bad:
            return f"{bad[0]['key']}: {bad[0]['text']!r} {W.text_problems(bad[0]['text'])}"
    return None


# ---------------------------------------------------------------------------------------------------------------------------------------------------------- run
T.section("1 results and 2 ends: the battery on the real package")
for name, fn in SCEN:
    try:
        err = fn(PKG)
    except Exception as exc:  # noqa: BLE001
        import traceback
        err = f"{type(exc).__name__}: {exc} {traceback.format_exc()[-300:]}"
    check(name, err is None, err or "")

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [3] never
T.section("3 never")
SVC = sorted({c[1] for c in ALL_CALLS})
check("across every scenario no esphome, button, switch, number, select, climate or modbus call was made, by this package or by anything it triggered",
      not [x for x in SVC if x.startswith(("esphome.", "button.", "switch.", "number.", "select.", "climate.", "modbus", "mqtt."))], str(SVC))
check("the only services the whole chain used are the alert path's own (phone push, persistent notice, its own helpers, its channel scripts)",
      set(SVC) <= {"notify.mobile_app_OWNER_PHONE", "persistent_notification.create", "persistent_notification.dismiss", "input_text.set_value", "input_boolean.turn_on", "input_boolean.turn_off",
                   "input_datetime.set_datetime", "input_number.set_value", "script.turn_on", "script.ecco_alert_raise", "timer.start", "timer.cancel", "timer.finish"}, str(SVC))
s = world()
for fk, f in FEATURES.items():
    s.set_state(f["res"], "FAILED TO START - x")
s.advance(60)
check("no ALARM or CRITICAL alert, no latch and no critical push from any outcome", all(e["level"] in ("INFO", "WARN") for e in s.events_of("ecco_alert") if e["key"] in KEYS) and latches(s) == {"deadman": "off", "hazard": "off", "supervisor": "off", "recovery": "off"}
      and not pushes(s, "critical"), str(latches(s)))
check("the model recorded no unregistered service and no template error", s.unsupported_calls == [] and s.template_errors == [], str((s.unsupported_calls, s.template_errors[:2])))

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [4] mutation
T.section("4 mutation")
MUTANTS = [
    ("a result is told as an ALARM", "level: WARN\n                  event: REPEAT\n                  source: automation.ecco_session_outcome_fp_result", "level: ALARM\n                  event: REPEAT\n                  source: automation.ecco_session_outcome_fp_result"),
    ("the Dump result is told as a CRITICAL", "level: INFO\n                  event: REPEAT\n                  source: automation.ecco_session_outcome_dump_result", "level: CRITICAL\n                  event: REPEAT\n                  source: automation.ecco_session_outcome_dump_result"),
    ("a refusal that asked nothing of the dongle is told (the already-active exclusion dropped)", "and 'already active' not in res and 'disarmed' not in res -%}BLOCKED", "and 'disarmed' not in res -%}BLOCKED"),
    ("a gate disarm is told twice (the disarmed exclusion dropped)", "and 'already active' not in res and 'disarmed' not in res -%}BLOCKED", "and 'already active' not in res -%}BLOCKED"),
    ("a restart restoring the helper is told (not_from dropped)", "        not_from:\n          - unknown\n          - unavailable\n    conditions:", "    conditions:"),
    ("a rewrite of the same kind is told again", "same_as_before: \"{{ trigger.from_state is not none and ((trigger.from_state.state | string).split(' ')[0] == res.split(' ')[0]) }}\"", "same_as_before: \"{{ false }}\""),
    ("restore owed after one minute", "delay_on: \"00:10:00\"", "delay_on: \"00:01:00\""),
    ("restore owed on an unreadable snapshot flag", "is_state('binary_sensor.ecco_clock_dongle_free_power_snapshot_valid', 'on') }}\n        attributes:", "not is_state('binary_sensor.ecco_clock_dongle_free_power_snapshot_valid', 'off') }}\n        attributes:"),
    ("stuck lease with no five minute margin", "(as_timestamp(now()) - as_timestamp(ea, 0)) > 300 }}\n        attributes:\n          key: ALR_FREE_POWER_OVERDUE", "(as_timestamp(now()) - as_timestamp(ea, 0)) > 0 }}\n        attributes:\n          key: ALR_FREE_POWER_OVERDUE"),
    ("an end message although the settings were not put back", "      - if:\n          - condition: template\n            value_template: \"{{ is_state('binary_sensor.ecco_clock_dongle_free_power_snapshot_valid', 'off') }}\"\n        then:", "      - if:\n          - condition: template\n            value_template: \"{{ true }}\"\n        then:"),
    ("an end message for a run this schedule did not start", "          ours: >-\n            {{ res.startswith('STARTED') and (start_ts | float(0)) > 0 and (dur_min | float(0)) > 0\n               and (ended_at | float(0)) >= (start_ts | float(0)) and (ended_at | float(0)) <= (planned_end | float(0)) + 600 }}\n      - condition: template\n        value_template: \"{{ ours }}\"\n      - wait_template: \"{{ is_state('binary_sensor.ecco_clock_dongle_free_power_snapshot_valid'",
     "          ours: \"{{ true }}\"\n      - condition: template\n        value_template: \"{{ ours }}\"\n      - wait_template: \"{{ is_state('binary_sensor.ecco_clock_dongle_free_power_snapshot_valid'"),
    ("an early end told as planned (the early margin widened to a day)", "(planned_end | float(0)) - 120 -%}\n                {{ ('Free Power ended EARLY", "(planned_end | float(0)) - 86400 -%}\n                {{ ('Free Power ended EARLY"),
    ("a new run no longer clears the old notice", "{{ kind == 'NEW' and not same_as_before }}", "{{ false }}"),
    ("every retry text of one run clears again (the same-kind skip dropped for a new run)", "{{ kind == 'NEW' and not same_as_before }}", "{{ kind == 'NEW' }}"),
    ("the 30 minute repeat is lost", "      - trigger: time_pattern\n        minutes: \"/30\"\n        id: repeat\n", ""),
    ("the dongle's words are quoted in capitals (a banned advice word can reach the phone)", "| regex_replace('[^ -~]', '?') | lower -%}\n                {%- if (ended_at | float(0)) < (planned_end | float(0)) - 120 -%}\n                {{ ('Dump", "| regex_replace('[^ -~]', '?') -%}\n                {%- if (ended_at | float(0)) < (planned_end | float(0)) - 120 -%}\n                {{ ('Dump"),
    ("a text mentions START (advice word)", "Scheduled Free Power did NOT start. Look", "Scheduled Free Power did NOT start. Press START or look"),
]
killed, survivors = 0, []
for label, old, new in MUTANTS:
    if PKG_TEXT.count(old) < 1:
        FAILURES.append(f"mutant pattern missing: {label}")
        print(f"  FAIL  mutant pattern missing: {label}")
        continue
    try:
        mpk = yaml.load(PKG_TEXT.replace(old, new, 1), Loader=W._Loader)
    except Exception:  # noqa: BLE001
        killed += 1
        print(f"  PASS  mutant caught (does not even load): {label}")
        continue
    found = None
    for name, fn in SCEN:
        try:
            err = fn(mpk)
        except Exception as exc:  # noqa: BLE001
            err = f"{type(exc).__name__}: {str(exc)[:100]}"
        if err:
            found = f"{name[:60]}: {str(err)[:100]}"
            break
    if found:
        killed += 1
        print(f"  PASS  mutant caught: {label} ({found})")
    else:
        survivors.append(label)
        FAILURES.append(f"mutant survived: {label}")
        print(f"  FAIL  mutant survived: {label}")
check(f"{len(MUTANTS)} mutants (levels, exclusions, margins, the repeat, the clear, the end rules, the wording): all caught", killed == len(MUTANTS), f"{killed}/{len(MUTANTS)} {survivors[:3]}")
check("a harmless rewrite (a comment) survives the battery", all(fn(yaml.load(PKG_TEXT.replace("# WHY. The owner arms", "# WHY, restated. The owner arms"), Loader=W._Loader)) is None for _n, fn in SCEN[:3]))

T.finish()
if FAILURES:
    sys.exit(1)
