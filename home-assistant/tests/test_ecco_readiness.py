"""Offline suite for the Gentle readiness package (home-assistant/packages/ecco_readiness.yaml; WP2, R1; contract 7.3 and 7.4).

  [0] static      read-only package: no automation, no script, no service call; two owner helpers without `initial`; the entity ids of HA-003..HA-009; ASCII, LF
  [1] stage       LEGACY_WRITERS_RETIRED stages 0 to 3 from the WP4 inputs, the owner's statement and the unexplained-change time; unreadable inputs read as 0
  [2] tokens      each of the sixteen readiness tokens fails alone on exactly its condition, and an unreadable input fails its token (fixed order)
  [3] states      NOT_READY / ATTENDED_READY / UNATTENDED_READY and which list the blockers sensor shows
  [4] firmware    the identity token: major equal and minor at least the expected one
  [5] never       readiness never reads the deprecated arm or acknowledgement
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import yaml  # noqa: E402

import _wp2_sim as W  # noqa: E402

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
         "UNATTENDED_NOT_ALLOWED", "ALERT_DRILL_STALE"]

# the packages the readiness reads: the gate (latch, stamp) and the alert path (path ready), plus the readiness package itself
NAMES = ("ecco_recovery_gate", "ecco_alert_helpers", "ecco_alert_scripts", "ecco_alerts", "ecco_readiness")


def ready_world(session=True, stage=1, unattended=False, drill=True, **kw):
    """A world in which an attended start is READY (every owner switch on, stage 1) unless a keyword says otherwise."""
    s = W.wp2_world(*NAMES, **kw)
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
s2.set_state("input_datetime.ecco_unexplained_change_last", W.S.local_str(s2.t + 7200))
check("a stamp in the future (a clock error) is not quiet", s2.state(STAGE) == "0")
s2.set_state("input_datetime.ecco_unexplained_change_last", "unavailable")
check("an unavailable stamp is not quiet", s2.state(STAGE) == "0")
s2.set_state("input_datetime.ecco_unexplained_change_last", "unknown")
check("a never-set stamp (unknown) counts as quiet", s2.state(STAGE) == "1")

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
    "NO_HEADROOM": [(f"sensor.{D}_ecco_gate_safe_current_a", "115"), (f"sensor.{D}_ecco_gate_safe_current_a", "0"), (f"sensor.{D}_ecco_gate_safe_current_a", "unavailable"),
                    ("input_number.ecco_gentle_floor", "unavailable")],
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
s = ready_world(session=False, stage=2, unattended=True)
s.set_state("sensor.ecco_gentle_effective_target_soc", "unavailable")
check("with the session off and unattended allowed the blockers sensor shows the unattended list", s.state(BLK) == "PLAN_INVALID", s.state(BLK))
check("the attributes carry both lists", s.states[READY][1]["attended_blockers"].split(",")[-1] == "OWNER_NOT_PRESENT" and s.states[READY][1]["unattended_blockers"] == "PLAN_INVALID", str(s.states[READY][1]))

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

T.finish()
if FAILURES:
    sys.exit(1)
