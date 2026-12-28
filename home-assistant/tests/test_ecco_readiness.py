"""Offline suite for the Gentle readiness package (home-assistant/packages/ecco_readiness.yaml; WP2, R1; contract 7.3 and 7.4).

  [0] static      read-only package: no automation, no script, no service call; two owner helpers without `initial`; the entity ids of HA-003..HA-009; ASCII, LF
  [1] stage       LEGACY_WRITERS_RETIRED stages 0 to 3 from the WP4 inputs, the owner's statement and the unexplained-change time; unreadable inputs read as 0
  [2] tokens      each of the sixteen readiness tokens fails alone on exactly its condition, and an unreadable input fails its token (fixed order); ramp25 R3: RESTORE_MODE_NOT_FULL, the
                  seventeenth, fails the UNATTENDED list only (the dongle's restore mode must read FULL), with an in-memory mutation battery
  [3] states      NOT_READY / ATTENDED_READY / UNATTENDED_READY and which list the blockers sensor shows
  [4] firmware    the identity token: major equal and minor at least the expected one
  [5] never       readiness never reads the deprecated arm or acknowledgement
  [6] fresh       HA-02: a fresh install is right under BOTH defaults of a never-written date-and-time helper (today 00:00:00 as recalled for Home Assistant, 1970 as the older
                  model); the unexplained-change stamp automation, its recorded marker, the value-based rise (HA-17), the 7 day clock
  [7] headroom    HA-05: the start headroom counts the running native charge (constants pinned to the firmware header, arithmetic pinned to the Python model of the gate)
  [8] explain     HA-09: the cause of a low legacy stage and the way out are said in plain words, and the TOU editor is named
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import yaml  # noqa: E402

import _wp2_sim as W  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "registry"))
import safe_release_model as M  # noqa: E402  (the executable specification of the firmware gate)

PKG = pathlib.Path(__file__).resolve().parents[1] / "packages" / "ecco_readiness.yaml"
TEXT = PKG.read_text(encoding="utf-8")
DOC = yaml.safe_load(TEXT)
T = W.Suite("Gentle readiness and legacy-writer stage (ecco_readiness.yaml)")


# the repository's exit gate (registry/tests/test_offline_suite_exit_codes.py) wants a module-level FAILURES list, a check() that appends to it and a literal
# `if FAILURES:` that exits non-zero after the last check; the shared Suite object prints the PASS and FAIL lines and the summary
FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    T.check(name, ok, detail)
    if not ok:
        FAILURES.append(name)
D = W.D
READY = "sensor.ecco_readiness_gentle"
BLK = "sensor.ecco_readiness_gentle_blockers"
STAGE = "sensor.ecco_readiness_legacy_stage"
RET = "binary_sensor.ecco_readiness_legacy_writers_retired"
ORDER = ["AUTOMATION_DISABLED", "RECOVERY_LATCH", "DONGLE_UNAVAILABLE", "FIRMWARE_NOT_R1", "SUPERVISION_UNSTABLE", "URM_NOT_READY", "PROFILE_NOT_VALID",
         "LIVE_NOT_MATCH", "IMPORT_DATA_UNTRUSTED", "OVERRIDE_ACTIVE", "PLAN_INVALID", "NO_HEADROOM", "LEGACY_NOT_RETIRED", "OWNER_NOT_PRESENT",
         "UNATTENDED_NOT_ALLOWED", "ALERT_DRILL_STALE", "RESTORE_MODE_NOT_FULL"]
RM = f"sensor.{D}_ecco_recovery_mode"

# the packages the readiness reads: the gate (latch, stamp) and the alert path (path ready), plus the readiness package itself
NAMES = ("ecco_recovery_gate", "ecco_alert_helpers", "ecco_alert_scripts", "ecco_alerts", "ecco_readiness")


def readiness_world(text, datetime_default=None):
    """The same world as W.wp2_world(*NAMES) with the readiness package taken from `text` (a mutant of it) instead of the file."""
    sim = W.Sim(datetime_default=datetime_default)
    sim.load(*[str(PKG.parent / f"{n}.yaml") for n in NAMES if n != "ecco_readiness"])
    sim.load(yaml.load(text, Loader=W._Loader))
    for eid, val in W.NORMAL.items():
        sim.states.setdefault(eid, (val, {}))
    sim.services["notify.mobile_app_OWNER_PHONE"] = True
    sim.start()
    sim.settle()
    return sim


def ready_world(session=True, stage=1, unattended=False, drill=True, text=None, **kw):
    """A world in which an attended start is READY (every owner switch on, stage 1) unless a keyword says otherwise. `text`: a mutant of the readiness package.
    ramp25 R3: the dongle's restore mode reads FULL (the unattended list needs it; the shared state pack of _wp2_sim.py does not carry it)."""
    s = W.wp2_world(*NAMES, **kw) if text is None else readiness_world(text, kw.get("datetime_default"))
    s.set(RM, "FULL")
    s.set("input_boolean.ecco_gentle_automation_enabled", "on")
    s.set("input_boolean.ecco_commissioning_session", "on" if session else "off")
    s.set("input_boolean.ecco_gentle_unattended_allowed", "on" if unattended else "off")
    if stage >= 2:
        s.set("binary_sensor.ecco_legacy_smartdeye_silent_24h", "on")
        s.set("input_boolean.ecco_legacy_smartdeye_disconnected", "on")
    if stage >= 3:
        s.set("binary_sensor.ecco_legacy_integration_absent", "on")
    if drill:
        s.set("input_datetime.ecco_alert_drill_passed_at", W.S.local_str(s.t - 86400))
        s.set("input_boolean.ecco_alert_drill_recorded", "on")        # HA-02: a drill counts only with its recorded marker
    s.settle()
    return s


# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [0] static
T.section("0 static")
check("only helpers and template entities: no automation, no script, no service call", sorted(DOC) == ["input_boolean", "template"], str(sorted(DOC)))
check("the two owner switches are HA-008 and HA-009, with NO initial value", sorted(DOC["input_boolean"]) == ["ecco_gentle_automation_enabled", "ecco_gentle_unattended_allowed"]
        and all("initial" not in v for v in DOC["input_boolean"].values()))
tpl = {e["unique_id"]: e for blk in DOC["template"] for kind in blk.values() for e in kind}
check("the contract's entity ids exist", {"ecco_readiness_legacy_stage", "ecco_readiness_legacy_writers_retired", "ecco_readiness_gentle", "ecco_readiness_gentle_blockers",
                                              "ecco_readiness_urm"} <= set(tpl), str(sorted(tpl)))
check("unique_id equals the object id of the name", all(W.slug(e["name"]) == u for u, e in tpl.items()))
check("no service call, no esphome, no button", "action:" not in TEXT and "esphome." not in TEXT and "button." not in TEXT.replace("binary_sensor.", ""))
check("ASCII and LF", all(ord(c) < 128 for c in TEXT) and "\r" not in TEXT)
check("the deprecated arm and acknowledgement are never read", "ecco_gentle_arm" not in TEXT.replace("# ", "").split("input_boolean:")[1]
        and "legacy_writer_ack" not in TEXT.split("input_boolean:")[1])

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [1] stage
T.section("1 LEGACY_WRITERS_RETIRED stage")
s = W.wp2_world(*NAMES)
check("never set unexplained-change time and the writers disabled = stage 1", s.state(STAGE) == "1", s.state(STAGE))
check("stage 1 turns the retired sensor on", s.state(RET) == "on")
s.set_state("binary_sensor.ecco_legacy_writers_disabled", "off")
check("writers not disabled = stage 0", s.state(STAGE) == "0" and s.state(RET) == "off")
for bad in ("unavailable", "unknown"):
    s.set_state("binary_sensor.ecco_legacy_writers_disabled", bad)
    check(f"an unreadable writers-disabled input ({bad}) = stage 0", s.state(STAGE) == "0")
s.set_state("binary_sensor.ecco_legacy_writers_disabled", "on")
s.set_state(f"sensor.{D}_ecco_counter_unexplained_changes", "unavailable")
check("an unreadable counter = stage 0", s.state(STAGE) == "0")
s.set_state(f"sensor.{D}_ecco_counter_unexplained_changes", "0")
check("the counter back = stage 1", s.state(STAGE) == "1")
s.set_state(f"sensor.{D}_ecco_counter_unexplained_changes", "1")
check("an unexplained change just now drops the stage to 0 at once", s.state(STAGE) == "0", s.state(STAGE))
s.advance(6 * 86400)
check("quiet for 6 days is not enough", s.state(STAGE) == "0")
s.advance(86400 + 120)
check("quiet for 7 days restores stage 1", s.state(STAGE) == "1", s.state(STAGE))
s.set_state("input_boolean.ecco_legacy_smartdeye_disconnected", "on")
check("the owner's statement alone (silent not on) is not stage 2", s.state(STAGE) == "1")
s.set_state("binary_sensor.ecco_legacy_smartdeye_silent_24h", "on")
check("statement plus 24 h silence = stage 2", s.state(STAGE) == "2")
s.set_state("input_boolean.ecco_legacy_smartdeye_disconnected", "off")
check("without the owner's statement silence is not enough", s.state(STAGE) == "1")
s.set_state("input_boolean.ecco_legacy_smartdeye_disconnected", "on")
s.set_state("binary_sensor.ecco_legacy_integration_absent", "on")
check("stage 2 plus no legacy integration = stage 3", s.state(STAGE) == "3")
s.set_state("binary_sensor.ecco_legacy_integration_absent", "unavailable")
check("an unreadable stage-3 input falls back to stage 2", s.state(STAGE) == "2")
s.set_state("binary_sensor.ecco_legacy_integration_absent", "on")
s.set_state(f"sensor.{D}_ecco_counter_unexplained_changes", "2")
check("a change at stage 3 drops all the way to 0", s.state(STAGE) == "0")
s2 = W.wp2_world(*NAMES)
# HA-02: the stamp is a time only while the recorded marker is on (the stamp automation writes both); changed deliberately from the old reading of the stamp alone
s2.set_state("input_boolean.ecco_unexplained_change_recorded", "on")
s2.set_state("input_datetime.ecco_unexplained_change_last", W.S.local_str(s2.t + 7200))
check("a stamp in the future (a clock error) is not quiet", s2.state(STAGE) == "0")
s2.set_state("input_datetime.ecco_unexplained_change_last", "unavailable")
check("an unavailable stamp is not quiet", s2.state(STAGE) == "0")
s2.set_state("input_datetime.ecco_unexplained_change_last", "unknown")
check("a recorded change with an unreadable (unknown) stamp is not quiet", s2.state(STAGE) == "0")
s2.set_state("input_boolean.ecco_unexplained_change_recorded", "off")
check("never recorded (the marker is off) counts as quiet, whatever the stamp reads", s2.state(STAGE) == "1")
for bad in ("unavailable", "unknown"):
    s2.set_state("input_boolean.ecco_unexplained_change_recorded", bad)
    check(f"an unreadable marker ({bad}) is not quiet (fail closed)", s2.state(STAGE) == "0")

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [2] tokens
T.section("2 each token fails alone")
base = ready_world()
check("the prepared world is ATTENDED_READY with no blocker", base.state(READY) == "ATTENDED_READY" and base.state(BLK) == "NONE", f"{base.state(READY)} {base.state(BLK)}")
BREAKS = {
    "AUTOMATION_DISABLED": [("input_boolean.ecco_gentle_automation_enabled", "off"), ("input_boolean.ecco_gentle_automation_enabled", "unavailable")],
    "RECOVERY_LATCH": [(f"binary_sensor.{D}_ecco_recovery_required", "on"), (f"binary_sensor.{D}_ecco_recovery_required", "unavailable"), (f"binary_sensor.{D}_ecco_recovery_required", "unknown")],
    "DONGLE_UNAVAILABLE": [(f"binary_sensor.{D}_telemetry_online", "off"), (f"binary_sensor.{D}_configuration_online", "off"), (f"sensor.{D}_ecco_r1_contract", "unavailable")],
    "FIRMWARE_NOT_R1": [(f"sensor.{D}_ecco_r1_contract", "ecco-r1/0.9"), (f"sensor.{D}_ecco_r1_contract", "ecco-r1/2.0"), (f"sensor.{D}_ecco_r1_contract", "junk"), (f"sensor.{D}_ecco_r1_contract", "ecco-r1/1")],
    "SUPERVISION_UNSTABLE": [(f"sensor.{D}_ecco_supervision_supervised_s", "599"), (f"sensor.{D}_ecco_supervision_supervised_s", "0"), (f"sensor.{D}_ecco_supervision_supervised_s", "unavailable")],
    "URM_NOT_READY": [(f"binary_sensor.{D}_ecco_urm_ready", "off"), (f"binary_sensor.{D}_ecco_urm_ready", "unavailable")],
    # the readiness reads the two mirrors of the fallback status package (an unreadable mirror reads off there; here the mirror itself is set unreadable)
    "PROFILE_NOT_VALID": [("binary_sensor.ecco_readiness_profile_valid", "off"), ("binary_sensor.ecco_readiness_profile_valid", "unknown")],
    "LIVE_NOT_MATCH": [("binary_sensor.ecco_readiness_live_match", "off"), ("binary_sensor.ecco_readiness_live_match", "unavailable")],
    "IMPORT_DATA_UNTRUSTED": [(f"binary_sensor.{D}_ecco_import_data_trusted", "off"), (f"binary_sensor.{D}_ecco_import_data_trusted", "unavailable")],
    "OVERRIDE_ACTIVE": [("sensor.ecco_plan_export_hold", "held"), ("sensor.ecco_plan_export_hold", "unknown"), ("sensor.ecco_plan_export_hold", "unavailable")],
    "PLAN_INVALID": [("sensor.ecco_gentle_plan_inputs", "BAD;WINDOW_UNDERIVABLE;no window"), ("sensor.ecco_gentle_plan_inputs", "OK;tou;80;1;2;185;120;120"),
                     ("sensor.ecco_gentle_effective_target_soc", "unavailable"), ("sensor.ecco_gentle_effective_target_soc", "unknown")],
    # HA-05: the token reads sensor.ecco_readiness_start_headroom (the arithmetic of the gate with the live charge counted), not the firmware's from-zero i_safe
    "NO_HEADROOM": [(f"sensor.{D}_ecco_gate_import_estimate_w", "10300"), (f"sensor.{D}_ecco_gate_import_estimate_w", "unavailable"), (f"sensor.{D}_ecco_gate_import_estimate_w", "unknown"),
                    ("input_number.ecco_gentle_import_ceiling", "unavailable"), ("input_number.ecco_gentle_floor", "unavailable")],
    "LEGACY_NOT_RETIRED": [("binary_sensor.ecco_legacy_writers_disabled", "off")],
    "OWNER_NOT_PRESENT": [("input_boolean.ecco_commissioning_session", "off")],
}
for tok, cases in BREAKS.items():
    for ent, val in cases:
        s = ready_world()
        s.set_state(ent, val)
        # an unattended-capable system would be ready without the session; here the unattended switch is off, so the attended list is shown
        lst = s.state(BLK).split(",")
        expect = [tok] if tok != "DONGLE_UNAVAILABLE" or not ent.endswith("r1_contract") else ["DONGLE_UNAVAILABLE", "FIRMWARE_NOT_R1"]
        check(f"{tok}: {ent.split('.')[-1]} = {val}", s.state(READY) == "NOT_READY" and lst == expect, f"{s.state(READY)} {lst}")
s = ready_world()
s.set_state("input_boolean.ecco_gentle_automation_enabled", "off")
s.set_state(f"binary_sensor.{D}_ecco_recovery_required", "on")
s.set_state("input_boolean.ecco_commissioning_session", "off")
fixed = s.state(BLK).split(",")
check("several failures list in the contract's fixed order", fixed == [t for t in ORDER if t in fixed] and fixed[:2] == ["AUTOMATION_DISABLED", "RECOVERY_LATCH"] and fixed[-1] == "OWNER_NOT_PRESENT", str(fixed))
# the unattended-only tokens
for tok, ent, val in (("UNATTENDED_NOT_ALLOWED", "input_boolean.ecco_gentle_unattended_allowed", "off"), ("ALERT_DRILL_STALE", "input_datetime.ecco_alert_drill_passed_at", "1970-01-01 00:00:00")):
    s = ready_world(session=False, stage=2, unattended=True)
    check(f"{tok}: the unattended world is ready first", s.state(READY) == "UNATTENDED_READY", f"{s.state(READY)} {s.state(BLK)}")
    s.set_state(ent, val)
    check(f"{tok}: fails the unattended mode (named in the attribute; the sensor shows the attended list)", s.state(READY) == "NOT_READY"
            and tok in s.states[READY][1]["unattended_blockers"].split(","), f"{s.state(READY)} {s.states[READY][1]}")
# ramp25 R3: RESTORE_MODE_NOT_FULL, the unattended list only, listed last. FULL is the one value that passes; anything else, an unreadable mode included, fails (fail closed).
s = ready_world(session=False, stage=2, unattended=True)
check("RESTORE_MODE_NOT_FULL: with the restore mode FULL the unattended night is UNATTENDED_READY and nothing is listed", s.state(READY) == "UNATTENDED_READY" and s.states[READY][1]["unattended_blockers"] == "NONE", str(s.states[READY][1]))
for val in ("PROTECT_ONLY", "unavailable", "unknown", "", "full", "junk"):
    s = ready_world(session=False, stage=2, unattended=True)
    s.set_state(RM, val)
    ub = s.states[READY][1]["unattended_blockers"].split(",")
    check(f"RESTORE_MODE_NOT_FULL: the restore mode {val!r} makes the unattended night NOT_READY with that token alone, and the blockers sensor shows it",
          s.state(READY) == "NOT_READY" and ub == ["RESTORE_MODE_NOT_FULL"] and s.state(BLK) == "RESTORE_MODE_NOT_FULL", f"{s.state(READY)} {ub} {s.state(BLK)}")
s = ready_world(session=False, stage=2, unattended=True)
s.set_state("input_datetime.ecco_alert_drill_passed_at", "1970-01-01 00:00:00")
s.set_state(RM, "PROTECT_ONLY")
check("RESTORE_MODE_NOT_FULL: it is the LAST token of the unattended list (after ALERT_DRILL_STALE) and is never in the attended list",
      s.states[READY][1]["unattended_blockers"].split(",") == ["ALERT_DRILL_STALE", "RESTORE_MODE_NOT_FULL"] and "RESTORE_MODE_NOT_FULL" not in s.states[READY][1]["attended_blockers"].split(","), str(s.states[READY][1]))
for val in ("PROTECT_ONLY", "unavailable"):
    s = ready_world(session=True, stage=1)
    s.set_state(RM, val)
    check(f"RESTORE_MODE_NOT_FULL: an ATTENDED night is exactly as before with the restore mode {val!r}: ATTENDED_READY, no blocker, the token is not in the attended list",
          s.state(READY) == "ATTENDED_READY" and s.state(BLK) == "NONE" and "RESTORE_MODE_NOT_FULL" not in s.states[READY][1]["attended_blockers"].split(","), f"{s.state(READY)} {s.states[READY][1]}")
    s = ready_world(session=True, stage=2, unattended=True)
    s.set_state(RM, val)
    check(f"RESTORE_MODE_NOT_FULL: with the session on and unattended allowed the night is ATTENDED_READY (never UNATTENDED_READY) while the restore mode reads {val!r}; the attended list is empty",
          s.state(READY) == "ATTENDED_READY" and s.states[READY][1]["attended_blockers"] == "NONE" and s.states[READY][1]["unattended_blockers"] == "RESTORE_MODE_NOT_FULL", f"{s.state(READY)} {s.states[READY][1]}")
s = ready_world(session=False, stage=2, unattended=True)
s.set_state("sensor.ecco_gentle_effective_target_soc", "unavailable")
check("with the session off and unattended allowed the blockers sensor shows the unattended list", s.state(BLK) == "PLAN_INVALID", s.state(BLK))
# an evaluation that holds only the fifteen older facts (the new one missing) is incomplete: NOT_READY, READINESS_UNREADABLE (fail closed)
s15 = ready_world(session=True)
s15.entities = [e for e in s15.entities if e.unique_id != "ecco_readiness_gentle_core"]
s15.states.pop("sensor.ecco_readiness_gentle_core")
s15.set_state("sensor.ecco_readiness_gentle_core", "OK", {"fails": {k: False for k in ORDER if k not in ("LEGACY_NOT_RETIRED", "RESTORE_MODE_NOT_FULL")}})
check("RESTORE_MODE_NOT_FULL: an evaluation with only the fifteen older facts reads NOT_READY with READINESS_UNREADABLE (the new fact is part of a complete evaluation)", s15.state(READY) == "NOT_READY" and s15.state(BLK) == "READINESS_UNREADABLE", f"{s15.state(READY)} {s15.state(BLK)}")
check("the attributes carry both lists", s.states[READY][1]["attended_blockers"].split(",")[-1] == "OWNER_NOT_PRESENT" and s.states[READY][1]["unattended_blockers"] == "PLAN_INVALID", str(s.states[READY][1]))

# ramp25 R3: single changes of the new token, each caught by the scenario written for it (the readiness package is taken from memory, never written)
T.section("2b mutation: RESTORE_MODE_NOT_FULL")


def scn_restore(text: str) -> list[str]:
    """Two worlds: the unattended night (FULL, then PROTECT_ONLY, then unreadable) and the attended night (the same restore mode, then an evaluation without the new fact)."""
    out = []
    s = ready_world(session=False, stage=2, unattended=True, text=text)
    if s.state(READY) != "UNATTENDED_READY":
        out.append("not ready with FULL")
    for val in ("PROTECT_ONLY", "unavailable"):
        s.set_state(RM, val)
        if not (s.state(READY) == "NOT_READY" and s.states[READY][1]["unattended_blockers"].split(",") == ["RESTORE_MODE_NOT_FULL"]):
            out.append(f"restore mode {val}: {s.state(READY)} {s.states[READY][1]['unattended_blockers']}")
    s = ready_world(session=True, stage=1, text=text)
    s.set_state(RM, "PROTECT_ONLY")
    if not (s.state(READY) == "ATTENDED_READY" and s.state(BLK) == "NONE" and "RESTORE_MODE_NOT_FULL" not in s.states[READY][1]["attended_blockers"].split(",")):
        out.append(f"the attended night changed: {s.state(READY)} {s.state(BLK)}")
    s.entities = [e for e in s.entities if e.unique_id != "ecco_readiness_gentle_core"]
    s.states.pop("sensor.ecco_readiness_gentle_core")
    s.set_state("sensor.ecco_readiness_gentle_core", "OK", {"fails": {k: False for k in ORDER if k not in ("LEGACY_NOT_RETIRED", "RESTORE_MODE_NOT_FULL")}})
    if not (s.state(READY) == "NOT_READY" and s.state(BLK) == "READINESS_UNREADABLE"):
        out.append(f"an incomplete evaluation is accepted: {s.state(READY)} {s.state(BLK)}")
    return out


def run_mutant(label: str, old: str, new: str, count: int = 1) -> None:
    assert TEXT.count(old) == count, f"mutant {label}: the old text occurs {TEXT.count(old)} times"
    problems = scn_restore(TEXT.replace(old, new))
    check(f"2b mutant caught: {label}", bool(problems), "the scenario still passed with the mutant" if not problems else "")


check("2b the scenario passes on the real package (so a caught mutant is the mutant's doing)", scn_restore(TEXT) == [], str(scn_restore(TEXT)))
run_mutant("the new fact never fails", "states('sensor.ecco_clock_dongle_ecco_recovery_mode') != 'FULL'", "false")
run_mutant("an unreadable restore mode passes (only PROTECT_ONLY fails)", "states('sensor.ecco_clock_dongle_ecco_recovery_mode') != 'FULL'", "states('sensor.ecco_clock_dongle_ecco_recovery_mode') == 'PROTECT_ONLY'")
run_mutant("the token is also in the ATTENDED list", "'LEGACY_NOT_RETIRED', 'OWNER_NOT_PRESENT'] -%}", "'LEGACY_NOT_RETIRED', 'OWNER_NOT_PRESENT', 'RESTORE_MODE_NOT_FULL'] -%}")
run_mutant("the token is listed but not counted (the state stays UNATTENDED_READY)", "            {%- if f['RESTORE_MODE_NOT_FULL'] != false -%}{%- set ns.u = ns.u + 1 -%}{%- endif -%}\n", "")
run_mutant("the token is counted but not listed", "'ALERT_DRILL_STALE', 'RESTORE_MODE_NOT_FULL'] -%}", "'ALERT_DRILL_STALE'] -%}")
run_mutant("an evaluation without the new fact is accepted (the length guard is back to 15)", "(f | length) < 16", "(f | length) < 15", 3)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [3] states
T.section("3 the three states")
s = ready_world(session=True, stage=1)
check("attended at stage 1 is ATTENDED_READY", s.state(READY) == "ATTENDED_READY")
s = ready_world(session=False, stage=1)
check("no session at stage 1 is NOT_READY (OWNER_NOT_PRESENT)", s.state(READY) == "NOT_READY" and s.state(BLK) == "OWNER_NOT_PRESENT", f"{s.state(READY)} {s.state(BLK)}")
s = ready_world(session=False, stage=2, unattended=True)
check("no session, stage 2, unattended allowed, drill fresh is UNATTENDED_READY", s.state(READY) == "UNATTENDED_READY")
s = ready_world(session=False, stage=1, unattended=True)
check("unattended allowed at stage 1 is NOT_READY (the legacy stage is too low)", s.state(READY) == "NOT_READY", s.state(READY))
s = ready_world(session=True, stage=2, unattended=True)
check("both modes satisfied reads UNATTENDED_READY (the stronger)", s.state(READY) == "UNATTENDED_READY")
s = ready_world(session=True, stage=1, unattended=True)
check("session on, stage 1, unattended allowed but the legacy stage too low: ATTENDED_READY", s.state(READY) == "ATTENDED_READY" and s.state(BLK) == "NONE")
s = ready_world(session=True)
s.entities = [e for e in s.entities if e.unique_id != "ecco_readiness_gentle_core"]      # the evaluation sensor is gone (a template error or an unloaded package)
s.states.pop("sensor.ecco_readiness_gentle_core")
s.set_state("sensor.nudge", "1")
check("an unreadable evaluation reads NOT_READY with READINESS_UNREADABLE", s.state(READY) == "NOT_READY" and s.state(BLK) == "READINESS_UNREADABLE", f"{s.state(READY)} {s.state(BLK)}")
check("HA-007 mirrors the dongle's URM readiness with unavailable = off", s.state("binary_sensor.ecco_readiness_urm") == "on")
s.set_state(f"binary_sensor.{D}_ecco_urm_ready", "unavailable")
check("HA-007 off while the dongle's flag is unavailable", s.state("binary_sensor.ecco_readiness_urm") == "off")
long_s = W.wp2_world(*NAMES, pack={})
for k in list(long_s.states):
    if k.startswith(("binary_sensor.ecco_clock", "sensor.ecco_clock")):
        long_s.set(k, "unavailable")
long_s.settle()
check("with everything unavailable the blockers state fits the 255-character limit", len(long_s.state(BLK)) <= 255, str(len(long_s.state(BLK))))
check("and names the standing tokens in order", long_s.state(BLK).split(",")[0] == "AUTOMATION_DISABLED")
s = W.wp2_world(*NAMES, pack={})
s.set_state("input_boolean.ecco_gentle_unattended_allowed", "on")
check("the unattended list, when every token fails, is cut at a token boundary and ends in MORE", len(s.state(BLK)) <= 255 and (s.state(BLK).endswith(",MORE") or len(s.state(BLK)) < 250), s.state(BLK))
check("no template error anywhere", s.template_errors == [] and base.template_errors == [], str(s.template_errors[:2]))

# HA-23 (review RC d61ffb4): an unreadable legacy stage must read as stage 0 in the readiness (mutant MR1 changed the fallback int(0) to int(3) and the suite stayed green)
for bad_stage in ("unknown", "unavailable", "", "junk"):
    s = ready_world()
    s.entities = [e for e in s.entities if e.unique_id != "ecco_readiness_legacy_stage"]      # the stage sensor itself is gone (an unloaded package or a template error)
    s.states.pop(STAGE, None)
    s.set_state(STAGE, bad_stage)
    check(f"HA-23: a legacy stage that reads {bad_stage!r} is LEGACY_NOT_RETIRED, never ready", s.state(READY) == "NOT_READY" and "LEGACY_NOT_RETIRED" in s.state(BLK).split(","), f"{s.state(READY)} {s.state(BLK)}")
    u = ready_world(session=False, stage=2, unattended=True)
    u.entities = [e for e in u.entities if e.unique_id != "ecco_readiness_legacy_stage"]
    u.states.pop(STAGE, None)
    u.set_state(STAGE, bad_stage)
    check(f"HA-23: and an unattended start is not ready either ({bad_stage!r})", u.state(READY) != "UNATTENDED_READY" and "LEGACY_NOT_RETIRED" in u.states[READY][1]["unattended_blockers"].split(","), str(u.states[READY][1]))

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [4] firmware
T.section("4 firmware identity")
for v, ok in (("ecco-r1/1.0", True), ("ecco-r1/1.7", True), ("ecco-r1/1.0.3", True), ("ecco-r1/2.0", False), ("ecco-r1/0.9", False), ("ecco-r2/1.0", False), ("1.0", False), ("", False)):
    s = ready_world()
    s.set_state(f"sensor.{D}_ecco_r1_contract", v)
    got = "FIRMWARE_NOT_R1" not in s.state(BLK).split(",")
    check(f"contract text {v!r} is {'accepted' if ok else 'refused'}", got == ok, s.state(BLK))

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [5] never
T.section("5 the deprecated helpers are not read")
s = ready_world()
s.states["input_boolean.ecco_gentle_arm"] = ("off", {})
s.states["input_boolean.ecco_gentle_legacy_writer_ack"] = ("off", {})
s.set_state("sensor.nudge", "1")
check("with the arm and the acknowledgement OFF the readiness is unchanged", s.state(READY) == "ATTENDED_READY")
s.set_state("input_boolean.ecco_gentle_arm", "on")
s.set_state("input_boolean.ecco_gentle_legacy_writer_ack", "on")
s.set_state(f"binary_sensor.{D}_ecco_urm_ready", "off")
check("and with both ON a failing token still fails (they grant nothing)", s.state(READY) == "NOT_READY" and s.state(BLK) == "URM_NOT_READY")

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [6] fresh
T.section("6 a fresh install under both defaults of a never-written date-and-time helper (HA-02)")
GATE_NAMES = ("ecco_recovery_gate", "ecco_alert_helpers", "ecco_alert_scripts", "ecco_alerts", "ecco_readiness")
for dd in ("today", "1970"):
    s = W.wp2_world(*GATE_NAMES, datetime_default=dd)
    stamp = s.state("input_datetime.ecco_unexplained_change_last")
    check(f"[{dd}] the model reads the default it claims ({stamp})", stamp.startswith("1970-01-01") if dd == "1970" else (stamp.endswith(" 00:00:00") and stamp.startswith(W.S.local_str(s.t)[:10])))
    check(f"[{dd}] nothing was ever recorded: legacy stage 1 at once (contract 7.3 'or never set'), not a hidden 7 day lockout", s.state(STAGE) == "1", s.state(STAGE))
    check(f"[{dd}] the alert path is NOT ready on a fresh install (no drill ever ran) and the drill is stale", s.state("binary_sensor.ecco_alert_path_ready") == "off"
          and s.state("binary_sensor.ecco_alert_cond_drill_stale") == "on")
    u = ready_world(session=False, stage=2, unattended=True, drill=False, datetime_default=dd)
    check(f"[{dd}] a fresh install with no drill is never UNATTENDED_READY: ALERT_DRILL_STALE", u.state(READY) != "UNATTENDED_READY"
          and "ALERT_DRILL_STALE" in u.states[READY][1]["unattended_blockers"].split(","), str(u.states[READY][1]))
    u = ready_world(session=False, stage=2, unattended=True, drill=True, datetime_default=dd)
    check(f"[{dd}] with a recorded drill the same world is UNATTENDED_READY", u.state(READY) == "UNATTENDED_READY", f"{u.state(READY)} {u.state(BLK)}")
    # the stamp automation: a rise stamps a REAL time and the marker, the stage drops to 0 for 7 days and comes back
    s.set_state(f"sensor.{D}_ecco_counter_unexplained_changes", "0")
    check(f"[{dd}] a first read of 0 is no rise: nothing recorded, stage still 1", s.state("input_boolean.ecco_unexplained_change_recorded") == "off" and s.state(STAGE) == "1")
    s.set_state(f"sensor.{D}_ecco_counter_unexplained_changes", "1")
    st = s.state("input_datetime.ecco_unexplained_change_last")
    check(f"[{dd}] a rise stamps a real time and turns the marker on", s.state("input_boolean.ecco_unexplained_change_recorded") == "on" and st == W.S.local_str(s.t), st)
    check(f"[{dd}] the stage is 0 for 7 days after it", s.state(STAGE) == "0")
    s.advance(6 * 86400 + 3600)
    check(f"[{dd}] still 0 after 6 days", s.state(STAGE) == "0")
    s.advance(86400)
    check(f"[{dd}] back to 1 after 7 days", s.state(STAGE) == "1", s.state(STAGE))
    # HA-17: a rise that arrives from unavailable (Home Assistant or the dongle was away) is a rise of the VALUE
    s.set_state(f"sensor.{D}_ecco_counter_unexplained_changes", "unavailable")
    check(f"[{dd}] an unreadable counter is stage 0", s.state(STAGE) == "0")
    s.set_state(f"sensor.{D}_ecco_counter_unexplained_changes", "4")
    check(f"[{dd}] HA-17: a counter that returns HIGHER than the value last seen is stamped now", s.state("input_datetime.ecco_unexplained_change_last") == W.S.local_str(s.t)
          and s.state(STAGE) == "0", s.state("input_datetime.ecco_unexplained_change_last"))
    s.advance(8 * 86400)
    s.set_state(f"sensor.{D}_ecco_counter_unexplained_changes", "unavailable")
    s.set_state(f"sensor.{D}_ecco_counter_unexplained_changes", "4")
    check(f"[{dd}] a counter that returns at the SAME value is no rise (stage 1 again)", s.state(STAGE) == "1", s.state(STAGE))
    s.set_state(f"sensor.{D}_ecco_counter_unexplained_changes", "2")
    check(f"[{dd}] a fall (a firmware reinstall) is no rise", s.state(STAGE) == "1" and s.state("input_number.ecco_unexplained_counter_seen") == "2.0")
    check(f"[{dd}] no template error", s.template_errors == [], str(s.template_errors[:2]))
# the stamp is never exactly 00:00:00 (the time a never-written helper is recalled to read): a change at local midnight is bumped by one second
s = W.wp2_world(*GATE_NAMES)
s.advance(12 * 3600 + 3600 - 0)          # START is 12:00 UTC = 13:00 local; advance to the next local midnight
s.advance(((24 * 3600) - (s.t - W.START + 13 * 3600) % (24 * 3600)) % (24 * 3600))
s.set_state(f"sensor.{D}_ecco_counter_unexplained_changes", "1")
check("a change at exactly 00:00:00 local is stamped 00:00:01 (never the default's time of day)", s.state("input_datetime.ecco_unexplained_change_last").endswith("00:00:01"), s.state("input_datetime.ecco_unexplained_change_last"))

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [7] headroom
T.section("7 the start headroom counts the running native charge (HA-05)")
HDR = (ROOT / "firmware" / "include" / "ecco_r1_contract.h").read_text(encoding="utf-8")
import re as _re  # noqa: E402
def hdr(name):
    m = _re.search(r"constexpr int32_t " + name + r" = (\d+);", HDR)
    return int(m.group(1)) if m else None
# supply limit change (21 Dec 2026): the header's kImportCeilingMaxW is now the compile-time hard ENVELOPE (19000 W), not the limit in force. At the factory 63 A the limit in force and the default
# operating ceiling are 11000 W (kImportCeilingDefaultW), which is what this HA copy mirrors; nothing in Home Assistant changes at 63 A (the follow-up at the supply upgrade is separate).
check("the HA copy follows the firmware's default operating ceiling (11000 W) and the header keeps the envelope above it (19000 W)", hdr("kImportCeilingDefaultW") == 11000 and hdr("kImportCeilingMaxW") == 19000)
check("the constants of the HA copy are the firmware header's (53.5 W per A, plateau 8985 W, margin 500 W, default ceiling 11000 W)",
      (hdr("kChargerMilliWPerA"), hdr("kChargerPlateauW"), hdr("kGateMarginW"), hdr("kImportCeilingDefaultW")) == (53500, 8985, 500, 11000)
      and all(t in TEXT for t in ("* 53500 + 999) // 1000", "8985", "+ 500) <= ceiling", "[11000,")), str((hdr("kChargerMilliWPerA"), hdr("kChargerPlateauW"), hdr("kGateMarginW"))))
HEAD = "sensor.ecco_readiness_start_headroom"


def hw(est, r230=185, bp=0.0, pv=0.0, in_slot=True, ceil=11000):
    s = ready_world()
    s.set(f"sensor.{D}_ecco_gate_import_estimate_w", str(est))
    s.set(f"sensor.{D}_ecco_grid_charge_current", str(r230))
    s.set(f"sensor.{D}_ecco_battery_output_power", str(bp))
    s.set("sensor.ecco_pv_power", str(pv))
    s.set("input_number.ecco_gentle_import_ceiling", str(ceil))
    s.set("sensor.ecco_nightly_window_core", "OK;1;1795800000;1795820000;100;" + ("1" if in_slot else "0") + ";0")
    s.settle()
    return s
bad = []
for est in range(-2000, 11251, 250):
    for live in (0, 60, 120, 150, 185):
        s = hw(est, r230=live if live else 185, bp=-(M.charger_ac_w(live) + 1000) if live else 0.0)
        want = M.safe_current_a(est, 0, live, 185)
        if s.state(HEAD) != str(want):
            bad.append((est, live, s.state(HEAD), want))
check("the sensor equals safe_current_a of the Python model of the gate for 59 import estimates x 5 live charge currents (live counted when charging is measured)", bad == [], str(bad[:4]))
# the owner's lower ceiling is honoured and 11000 is never exceeded
bad = []
for est in (0, 3000, 6000, 8500, 9800):
    for ceil in (4000, 9000, 11000):
        s = hw(est, r230=0 + 185, bp=0.0, ceil=ceil)
        want = M.safe_current_a(est, ceil, 0, 185)
        if s.state(HEAD) != str(want):
            bad.append((est, ceil, s.state(HEAD), want))
check("the owner's ceiling below 11000 W narrows the headroom exactly as the gate would (latched ceiling = the owner's)", bad == [], str(bad[:3]))
s = hw(500, ceil=999999)
check("a ceiling above 11000 W is cut at 11000 W (the owner's 11 kW is never raised)", s.state(HEAD) == str(M.safe_current_a(500, 0, 0, 185)))
# the review's scenario: slot 1 charges at 185 A (about 8985 W) with a 500 W house, the next CT sample is in the estimate
s = hw(9485, r230=185, bp=-8200)
check("native charge 8985 W plus a 500 W house: the firmware's from-zero i_safe is 15 A (would fail the 120 A floor) but the live-aware headroom is 185 A",
      M.safe_current_a(9485, 0, 0, 185) == 15 and s.state(HEAD) == "185" and s.state(READY) == "ATTENDED_READY", f"{s.state(HEAD)} {s.state(READY)} {s.state(BLK)}")
s = hw(10485, r230=185, bp=-8200)
check("native charge plus a 1.5 kW house (the firmware's from-zero value is 0): the headroom is far above the 120 A floor, ATTENDED_READY", M.safe_current_a(10485, 0, 0, 185) == 0
      and int(s.state(HEAD)) >= 150 and s.state(READY) == "ATTENDED_READY", f"{s.state(HEAD)} {s.state(READY)}")
s = hw(12800, r230=185, bp=-8200)
check("import already above the ceiling (a 3.8 kW house plus the charge): the headroom is still counted from the house load (115 A, below the 120 A floor)",
      s.state(HEAD) == "115" and "NO_HEADROOM" in s.state(BLK).split(","), f"{s.state(HEAD)} {s.state(BLK)}")
s = hw(10500, r230=185, bp=0.0)
check("no charge measured (battery 0 W): nothing is subtracted, a 10.5 kW house leaves no headroom: NO_HEADROOM", s.state(HEAD) == "0" and "NO_HEADROOM" in s.state(BLK).split(","))
s = hw(9000, r230=185, bp=-4000, pv=3000)
check("solar charging (PV 3000 W) is not grid import and is never subtracted", s.state(HEAD) == str(M.safe_current_a(9000, 0, 0, 185)) and s.states[HEAD][1]["basis"] == "NO_LIVE_CHARGE", f"{s.state(HEAD)} {s.states[HEAD][1]}")
s = hw(9485, r230=185, bp=-2000)
check("the subtraction is bounded by the measured charge power over 0.95 (2105 W, not the 8985 W the register allows): 55 A", s.state(HEAD) == "55", s.state(HEAD))
s = hw(9485, r230=185, bp=-8200, in_slot=False)
check("outside a Grid slot nothing is subtracted (the charge is not an ECCO or native grid charge)", s.state(HEAD) == str(M.safe_current_a(9485, 0, 0, 185)))
s = hw(9485, r230=185, bp=-8200)
s.set_state("sensor.ecco_nightly_window_core", "BAD;TOU_UNREADABLE;x")
check("an unreadable window rule subtracts nothing (conservative)", s.state(HEAD) == str(M.safe_current_a(9485, 0, 0, 185)))
s = hw(9485, r230=185, bp=-8200)
s.set_state(f"sensor.{D}_ecco_gate_import_estimate_w", "unavailable")
check("an unreadable import estimate makes the headroom unavailable and the token fails", s.state(HEAD) == "unavailable" and "NO_HEADROOM" in s.state(BLK).split(","))
s = hw(9485, r230=185, bp=-8200)
check("the firmware's own gate_safe_current_a is no longer read by the readiness (the HA copy replaces it, INTERFACES.md section 2)", "gate_safe_current_a" not in TEXT.replace("(FW-053)", ""))

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [8] explain
T.section("8 the cause and the way out of a low legacy stage (HA-09)")
s = W.wp2_world(*GATE_NAMES)
st = s.states[STAGE][1]["explain"]
check("a fresh install: no change recorded, nothing to wait for", "none ever recorded" in st and st.isascii(), st)
s.set_state(f"sensor.{D}_ecco_counter_unexplained_changes", "1")
ex = s.states[STAGE][1]["explain"]
when = W.S.local_str(s.t)[:16]
back = W.S.local_str(s.t + 7 * 86400)[:16]
check("after a change the legacy status names the time of the change, the time the 7 days end and the ECCO TOU editor", when in ex and back in ex and "ECCO TOU editor" in ex
      and "inverter display" in ex and len(ex) <= 400 and ex.isascii(), ex)
base = ready_world(datetime_default="today")
base.set_state(f"sensor.{D}_ecco_counter_unexplained_changes", "1")
check("the blockers sensor carries the same explanation while LEGACY_NOT_RETIRED is listed", "LEGACY_NOT_RETIRED" in base.state(BLK).split(",") and "ECCO TOU editor" in base.states[BLK][1]["explain"], str(base.states[BLK][1]))
ok = ready_world()
check("and an empty one when it is not listed", ok.states[BLK][1]["explain"] == "")

T.finish()
if FAILURES:
    sys.exit(1)
