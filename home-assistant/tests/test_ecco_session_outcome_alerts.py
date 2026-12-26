"""Offline suite for the session outcome alerts (home-assistant/packages/ecco_session_outcome_alerts.yaml; ramp23, ha-fixes).

The package tells the owner on the phone when a SCHEDULED Free Power or Dump to Grid run failed, was missed, was blocked, is running, ended (early or as planned), is stuck past its
end time, or still owes a restore. It is read-only: its only service is script.ecco_alert_raise. The model is _wp2_sim.py, with the real alert helpers and alert scripts.

  [0] static      the only service is script.ecco_alert_raise; no helper, no control call; levels INFO and WARN only; eight valid keys; the reset list has them; every dongle entity exists in the firmware
  [1] results     every last-result kind for both features: FAILED (a clear refusal; an unconfirmed outcome is never told as did NOT start), MISSED, UNCONFIRMED, BLOCKED (and the blocked texts that
                  are NOT told), STARTED, a new run clearing the old notice
  [2] ends        a scheduled run that ends as planned or early IN THE FIRMWARE'S ORDER (active flag, snapshot flag, then the status), put back confirmed or NOT confirmed (closed in place, accepted,
                  no status), banned words never quoted, a run that is not this schedule's, the stuck restore (a status that says so, whatever the active flag says), the verified restore with only
                  a clean-up pending, and the overdue condition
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
               owed="ALR_FREE_POWER_RESTORE_OWED", late="ALR_FREE_POWER_OVERDUE", other=f"binary_sensor.{D}_dump_to_grid_active", status=f"sensor.{D}_free_power_status",
               stuck=["RESTORING - confirming live inverter state before writing", "RESTORE BLOCKED - live inverter state matches neither the saved snapshot nor the intended values",
                      "RESTORE VERIFY FAILED - snapshot retained for retry", "RESTORE WRITE FAILED - snapshot retained; will retry automatically", "END DEFERRED - another inverter write is active",
                      "END BLOCKED - RECOVERY BLOCKED: durable recovery marker exists but its snapshot data cannot be trusted", "OPERATOR DECISION REQUIRED - automatic recovery is blocked; Review Live State before retrying",
                      "RECOVERY REQUIRED - saved snapshot found", "RECOVERY BLOCKED - durable recovery state UNKNOWN (marker could not be read from NVS at boot)", "ACTIVATION VERIFY FAILED - restoring saved snapshot",
                      # HF-4-R1 (round 2): what one refused, failed or rejected button press leaves while the snapshot is still held (real firmware texts)
                      "FORCE RESTORE FAILED - confirm-time read failed; zero writes issued", "FORCE RESTORE REFUSED - LIVE STATE CHANGED SINCE REVIEW - review again",
                      "FORCE RESTORE ORIGINAL FAILED - durable recovery obligation retained; Review Live State again before retrying", "FORCE RESTORE - fingerprint confirmed, writing original values",
                      "ACCEPT REFUSED - LIVE STATE CHANGED SINCE REVIEW - review again", "ACCEPT REFUSED - Phase C durable commit failed; recovery obligation retained for a safe retry",
                      "REJECTED - saved snapshot pending restore/recovery", "REJECTED - RECOVERY BLOCKED: durable recovery marker exists but its snapshot data cannot be trusted; deliberate recovery required"],
               pressed=["FORCE RESTORE REFUSED - LIVE STATE CHANGED SINCE REVIEW - review again", "ACCEPT REFUSED - LIVE STATE CHANGED SINCE REVIEW - review again", "REJECTED - saved snapshot pending restore/recovery",
                        "REJECTED - Free Power already active"],       # HF-4-R2 (round 3): a Start pressed while the lease is active
               already="REJECTED - Free Power already active",
               # DEF-R2 (round 4): other real firmware refusals a press can leave while the snapshot is held (Start gate texts; none of them is one of the three that START a notice)
               refused=["REJECTED - another inverter write is active", "REJECTED - RTC correction currently active", "REJECTED - arm Free Power Write Enable first",
                        "REJECTED - Dump to Grid override/recovery owns inverter settings"],
               verified=["RESTORED OK - original inverter settings verified; durable recovery-marker clear pending, will retry", "RECOVERY RESOLVED - durable recovery-marker clear still pending; will retry",
                         "RECOVERY OBLIGATION RESOLVED - durable clear pending (will retry automatically)", "Retrying durable recovery-marker clear (recovery obligation already resolved)...",
                         # HF-4-R1: an operator put-back or accept that SUCCEEDED is never an owed restore
                         "FORCE RESTORE ORIGINAL SUCCESS - hardware restored and verified; durable recovery-marker clear pending, will retry",
                         "FORCE RESTORE ORIGINAL SUCCESS - hardware restored and verified, but ECCO could not durably record it; obligation retained for a safe retry",
                         "ACCEPT CURRENT STATE SUCCESS - accepted; durable recovery-marker clear pending, will retry"]),
    "dump": dict(label="Dump to Grid", slug="dump_to_grid", res="input_text.ecco_dump_to_grid_schedule_last_result", start="input_datetime.ecco_dump_to_grid_schedule_start",
                 dur="input_number.ecco_dump_to_grid_schedule_duration", ends=f"sensor.{D}_dump_to_grid_ends_at", why=f"sensor.{D}_dump_to_grid_last_end_reason",
                 active=f"binary_sensor.{D}_dump_to_grid_active", snap=f"binary_sensor.{D}_dump_to_grid_snapshot_valid", run="ALR_DUMP_RUN", end="ALR_DUMP_END",
                 owed="ALR_DUMP_RESTORE_OWED", late="ALR_DUMP_OVERDUE", other=f"binary_sensor.{D}_free_power_active", status=f"sensor.{D}_dump_to_grid_status",
                 stuck=["RESTORE DEFERRED - outstanding Dump to Grid snapshot found at boot; waiting", "RESTORING - writing back original inverter settings", "END DEFERRED - previous restore attempt failed; waiting out retry backoff",
                        "OPERATOR DECISION REQUIRED - use Force Restore Original or Accept Current State", "RECOVERY BLOCKED - Dump to Grid recovery obligation still OUTSTANDING; use Review Live State",
                        # HF-4-R1 (round 2): what one refused, failed or rejected button press leaves while the snapshot is still held (real firmware texts)
                        "ACCEPT FAILED - durable clear commit failed; obligation retained, try again", "ACCEPT REFUSED - confirm read failure; zero writes issued",
                        "REJECTED - saved snapshot pending restore/recovery", "REJECTED - RECOVERY BLOCKED: durable recovery marker exists but its snapshot data cannot be trusted; deliberate recovery required",
                        "REJECTED - arm Dump to Grid Recovery Arm first",       # HF-4-R2: Force Restore Original or Accept pressed without the recovery arm
                        "START FAILED - verify mismatch or write error; snapshot retained - press End & Restore Now",
                        "START FAILED - export was enabled but ECCO could not durably record the lease; restoring original settings automatically"],
                 pressed=["ACCEPT FAILED - durable clear commit failed; obligation retained, try again", "REJECTED - saved snapshot pending restore/recovery",
                          "REJECTED - arm Dump to Grid Recovery Arm first",
                          "START FAILED - verify mismatch or write error; snapshot retained - press End & Restore Now",
                          "REJECTED - Dump to Grid already active"],       # HF-4-R2 (round 3): a Start pressed while the lease is active
                 already="REJECTED - Dump to Grid already active",
                 # DEF-R2 (round 4): the refusals of a Force Restore or an Accept pressed when no operator decision is required or while a restore is in progress, and other Start gate texts
                 refused=["REJECTED - Force Restore is only available while an operator decision is required", "REJECTED - Accept Current State is only available while an operator decision is required",
                          "REJECTED - a Dump to Grid restore is in progress; wait for it to finish", "REJECTED - another inverter write is active", "REJECTED - arm Dump to Grid Write Enable first"],
                 verified=["RESTORE VERIFIED - durable clear pending; will retry automatically", "RESTORE VERIFIED - durable clear still pending; will retry automatically",
                           "RECOVERY RESOLVED OK - durable recovery marker cleared (restore was already verified)"]),
}
# a status that is NOT a stuck restore: a normal run, a boot, a lease closed in place, an unreadable status, one the package has never seen
CALM = ["ACTIVE - VERIFIED OK, HOLDING - 3000 W", "STARTING - taking fresh inverter snapshot", "Inactive", "", "unknown", "unavailable", "something the package has never seen",
        "ENDED IN PLACE by the recovery manager - the lease is closed", "RESTORED OK - original inverter settings verified"]
# what the dongle says (in its own words) when the settings WERE put back, and when they were NOT put back or it cannot say
PUT_BACK = {"fp": ["RESTORED OK - original inverter settings verified", "RESTORED OK - durable recovery marker cleared",
                   "FORCE RESTORE ORIGINAL SUCCESS - original inverter settings verified, durable recovery marker cleared", "RECOVERY RESOLVED OK - durable recovery marker cleared (restore was already verified)"],
            "dump": ["RESTORED OK - original inverter settings verified", "RESTORE VERIFIED - durable clear pending; will retry automatically",
                     "RECOVERY RESOLVED OK - durable recovery marker cleared (restore was already verified)"]}
NOT_PUT_BACK = {"fp": ["ENDED IN PLACE by the recovery manager - the Free Power lease is closed and nothing was raised; the inverter values are kept until the saved profile is restored",
                       "ACCEPT CURRENT STATE SUCCESS - current live configuration accepted, durable recovery marker cleared", "RECOVERY RESOLVED OK - durable recovery marker cleared",
                       "RESTORED OK - original inverter settings verified, but ECCO could not durably record it; snapshot RETAINED, a retry will safely redo the restore", "ACTIVE - VERIFIED OK, HOLDING - 3000 W"],
                  "dump": ["ENDED IN PLACE by the recovery manager - the Dump to Grid lease is closed and nothing was raised; the inverter values are kept until the saved profile is restored",
                           "ACCEPT REFUSED - confirm read failure; zero writes issued", "RECOVERY RESOLVED OK - durable recovery marker cleared", "ACTIVE - VERIFIED OK, HOLDING - 3000 W"]}
ALL_CALLS: list[tuple] = []


def world(pkg: dict | None = None):
    """The real alert helpers and scripts, the package under test (a dict, so that a loosened copy can be loaded) and the entities the schedule packages and the dongle publish."""
    pack = dict(W.NORMAL)
    for f in FEATURES.values():
        pack.update({f["res"]: "", f["dur"]: "60", f["ends"]: "Inactive", f["why"]: "IDLE", f["active"]: "off", f["snap"]: "off", f["status"]: "Inactive"})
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
for need in ("READ-ONLY", "ONLY service it calls is script.ecco_alert_raise", "RUN RESULT", "RUN END", "RESTORE OWED", "STUCK", "no ALARM or CRITICAL", "LIMITS (stated, not hidden)", "on, unavailable,\n# off"):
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
        ("FAILED TO START - authorised window ends 22:40; not started (IDLE)", "WARN", "did NOT start"),
        # the schedule packages' own texts for an outcome that is not known (owner decision of 20 Nov 2026): never told as did NOT start (HF-5 of the review)
        ("FAILED TO START - no answer from the dongle to attempt 2; outcome unconfirmed, not retried (last status: IDLE)", "WARN", "could not confirm that the scheduled run started"),
        (f"FAILED TO START - retries ended at 22:09: IDLE; {lab} is active now, but this run did not confirm that it started it", "WARN", "could not confirm that the scheduled run started"),
        ("FAILED TO START - STOPPED (start transaction began on attempt 2; not retried)", "WARN", "could not confirm that the scheduled run started"),
        ("MISSED - not started after a Home Assistant restart", "WARN", "was missed around a Home Assistant restart and was NOT started"),
        ("MISSED - scheduled window already expired", "WARN", "was missed around a Home Assistant restart and was NOT started"),
        ("MISSED - not started: the Home Assistant start time was unknown, so ECCO could not tell whether the start fell before it (failed closed)", "WARN", "was missed around a Home Assistant restart and was NOT started"),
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
            if "did NOT start" in got[0]["text"] and "did NOT start" not in word:
                return f"{fk} {text[:50]!r}: an outcome that is not known was told as did NOT start: {got[0]['text']!r}"
            if texts_ok(s, f["run"]):
                return texts_ok(s, f["run"])
            if level == "WARN" and (len(pushes(s)) != 1 or pushes(s, "critical") or notice(s, f["run"]) is None):
                return f"{fk} {text[:40]!r}: a WARN is one high-priority push and a notice: {len(pushes(s))} pushes"
            if latches(s) != {"deadman": "off", "hazard": "off", "supervisor": "off", "recovery": "off"}:
                return f"{fk} {text[:40]!r}: a latch was set {latches(s)}"
            done(s)


@scenario("a clear refusal is told as did NOT start only while the feature's active flag reads off; with the flag on, unknown or unavailable it is told as could not confirm (it may be running)")
def _s1b(pkg):
    for fk, f in FEATURES.items():
        for act, unconf in (("off", False), ("on", True), ("unknown", True), ("unavailable", True)):
            s = world(pkg)
            s.set_state(f["active"], act)
            s.set_state(f["res"], "FAILED TO START - IDLE (attempt 3; nothing written)")
            s.advance(1)
            got = [e for e in ev(s, f["run"]) if e["event"] != "CLEAR"]
            if len(got) != 1 or got[0]["level"] != "WARN" or f["label"] not in got[0]["text"]:
                return f"{fk} flag {act}: {got}"
            if unconf and ("did NOT start" in got[0]["text"] or "could not confirm that the scheduled run started" not in got[0]["text"] or "may be running" not in got[0]["text"]):
                return f"{fk} flag {act}: told as a clear refusal: {got[0]['text']!r}"
            if not unconf and "did NOT start" not in got[0]["text"]:
                return f"{fk} flag {act}: not told as a refusal: {got[0]['text']!r}"
            if texts_ok(s, f["run"]):
                return texts_ok(s, f["run"])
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
    s.set(f["status"], "ACTIVE - VERIFIED OK, HOLDING - 3000 W")
    s.set_state(f["active"], "on")
    s.advance(1)
    return s, f, t0 - started_min_ago * 60 + duration * 60


def flags_off(s, fk):
    """The firmware's order at the end of a lease: Free Power clears its active flag when the restore is verified, a moment before its snapshot flag; Dump to Grid clears both together. The status
    text is published AFTER the flags, which is why the callers set it afterwards."""
    f = FEATURES[fk]
    s.set_state(f["active"], "off")
    if fk == "fp":
        s.advance(0.3)
    s.set_state(f["snap"], "off")
    s.advance(0.3)


def end_run(s, fk, status, after=1.0, planned_wait=None):
    """Run the end of a scheduled lease in the firmware's order: the dongle restores (active still on), the flags clear, then the status arrives `after` seconds later."""
    f = FEATURES[fk]
    s.set_state(f["status"], "RESTORING - writing back original inverter settings")
    s.advance(15)
    flags_off(s, fk)
    s.advance(after)
    if status is not None:
        s.set_state(f["status"], status)
    s.advance(90)


@scenario("a scheduled run that ends as planned and is restored (flags, then the status, in the firmware's order) tells ONE quiet INFO: finished as planned, settings put back; and nothing else")
def _s5(pkg):
    for fk in FEATURES:
        s, f, planned = running(fk, pkg)
        s.advance(planned - s.t)
        end_run(s, fk, "RESTORED OK - original inverter settings verified")
        got = ev(s, f["end"])
        if len(got) != 1 or got[0]["level"] != "INFO" or "finished as planned" not in got[0]["text"] or "put back" not in got[0]["text"] or f["label"] not in got[0]["text"] or "EARLY" in got[0]["text"]:
            return f"{fk}: {got}"
        if texts_ok(s, f["end"]) or pushes(s, "critical") or ev(s, f["owed"]) or ev(s, f["late"]):
            return f"{fk}: extra alerts {texts_ok(s, f['end'])}"
        done(s)


@scenario("a scheduled run that ends EARLY and is restored tells ONE INFO with both times, what the dongle says in plain lower case, and the settings put back")
def _s6(pkg):
    for fk in FEATURES:
        s, f, planned = running(fk, pkg, started_min_ago=10, duration=60)
        s.set(f["why"], "STOP SOC REACHED")
        end_run(s, fk, "RESTORED OK - original inverter settings verified")
        got = ev(s, f["end"])
        quote = "Dongle says: stop soc reached" if fk == "dump" else "Dongle says: restored ok - original inverter settings verified"
        if len(got) != 1 or got[0]["level"] != "INFO" or "ended EARLY" not in got[0]["text"] or "instead of" not in got[0]["text"] or "put back" not in got[0]["text"] \
                or quote not in got[0]["text"] or W.text_problems(got[0]["text"]):
            return f"{fk}: {got}"
        done(s)


@scenario("the dongle's words are never quoted when they carry an advice word (force, accept, start, raise): the INFO is told without the quote")
def _s6b(pkg):
    for fk in FEATURES:
        s, f, planned = running(fk, pkg, started_min_ago=10, duration=60)
        if fk == "dump":
            s.set(f["why"], "STARTED BY FORCE, ACCEPT OR START")
            status = "RESTORED OK - original inverter settings verified"
        else:
            status = "FORCE RESTORE ORIGINAL SUCCESS - original inverter settings verified, durable recovery marker cleared"
        end_run(s, fk, status)
        got = ev(s, f["end"])
        if len(got) != 1 or got[0]["level"] != "INFO" or "ended EARLY" not in got[0]["text"] or "put back" not in got[0]["text"] or "Dongle says" in got[0]["text"] or W.text_problems(got[0]["text"]):
            return f"{fk}: {got}"
        done(s)


@scenario("every status that CONFIRMS the settings were put back tells the INFO, also when the status arrives up to 25 seconds after the flags (the dongle publishes the status after the flags)")
def _s6c(pkg):
    for fk in FEATURES:
        for status in PUT_BACK[fk]:
            for after in (0.5, 25.0):
                s, f, planned = running(fk, pkg)
                s.advance(planned - s.t)
                end_run(s, fk, status, after=after)
                got = ev(s, f["end"])
                if len(got) != 1 or got[0]["level"] != "INFO" or "put back" not in got[0]["text"] or "could not confirm" in got[0]["text"] or texts_ok(s, f["end"]):
                    return f"{fk} {status[:50]!r} after {after}: {got}"
                done(s)


@scenario("HF-3: a lease that ends WITHOUT a put-back (closed in place, accepted, a note that does not say, a retained snapshot, no status within 30 seconds) tells ONE WARN: could not confirm, never 'were put back'")
def _s6d(pkg):
    for fk in FEATURES:
        for status in NOT_PUT_BACK[fk] + [None]:
            for early in (False, True):
                s, f, planned = running(fk, pkg, started_min_ago=10 if early else 30, duration=60)
                if not early:
                    s.advance(planned - s.t)
                n_push = len(pushes(s))                    # the run's own 'running as planned' INFO was told at its start
                end_run(s, fk, status, after=1.0)
                got = ev(s, f["end"])
                label = f"{fk} {str(status)[:50]!r} early={early}"
                if len(got) != 1 or got[0]["level"] != "WARN" or "could not confirm that your inverter settings were put back" not in got[0]["text"] or f["label"] not in got[0]["text"]:
                    return f"{label}: {got}"
                if "Your inverter settings were put back" in got[0]["text"] or "Dongle says" in got[0]["text"] or texts_ok(s, f["end"]):
                    return f"{label}: claims a restore or quotes the dongle: {got[0]['text']!r}"
                if len(pushes(s)) - n_push != 1 or pushes(s, "critical") or notice(s, f["end"]) is None or latches(s) != {"deadman": "off", "hazard": "off", "supervisor": "off", "recovery": "off"}:
                    return f"{label}: a WARN is one high-priority push and a notice, no latch ({len(pushes(s))} pushes, critical {len(pushes(s, 'critical'))}, notice {notice(s, f['end']) is not None}, {latches(s)})"
                done(s)


@scenario("a status that arrives more than 30 seconds after the flags is too late: the WARN (could not confirm) is told, never the claim")
def _s6e(pkg):
    for fk in FEATURES:
        s, f, planned = running(fk, pkg)
        s.advance(planned - s.t)
        end_run(s, fk, "RESTORED OK - original inverter settings verified", after=45.0)
        got = ev(s, f["end"])
        if len(got) != 1 or got[0]["level"] != "WARN":
            return f"{fk}: {got}"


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


def owed_world(fk, pkg, status, active="on", snap="on", minutes=11):
    """A lease whose restore is asked for: the snapshot is held and the dongle's status says what it is doing; `minutes` later."""
    f = FEATURES[fk]
    s, f, planned = running(fk, pkg)
    s.advance(planned - s.t)
    s.set_state(f["status"], status)
    s.set_state(f["active"], active)
    s.set_state(f["snap"], snap)
    s.advance(minutes * 60)
    return s, f


@scenario("HF-4: a restore that is stuck (the status says so, the lease still ON as the firmware keeps it) tells the WARN after 10 minutes, re-posts it every 30 minutes and clears it when the restore is done; no end message")
def _s8(pkg):
    for fk in FEATURES:
        s, f, planned = running(fk, pkg)
        s.advance(planned - s.t)
        t_end = s.t
        s.set_state(f["status"], FEATURES[fk]["stuck"][0 if fk == "dump" else 4])      # the restore is deferred and the lease stays ON until it is verified
        s.advance(6 * 60)
        if ev(s, f["owed"]) or ev(s, f["end"]):
            return f"{fk}: told before 10 minutes ({s.t - t_end} s)"
        s.advance(5 * 60)
        got = ev(s, f["owed"], "RAISE")
        if len(got) != 1 or got[0]["level"] != "WARN" or "not finished putting your inverter settings back" not in got[0]["text"] or "for at least 10 minutes" not in got[0]["text"] \
                or "should be over" not in got[0]["text"] or notice(s, f["owed"]) is None or len(pushes(s, "critical")):
            return f"{fk}: {got} {len(pushes(s))}"
        if texts_ok(s, f["owed"]):
            return texts_ok(s, f["owed"])
        s.advance(31 * 60)
        if len(ev(s, f["owed"], "REPEAT")) < 1:
            return f"{fk}: no 30 minute repeat"
        rep_text = ev(s, f["owed"], "REPEAT")[-1]["text"]
        if "for at least 10 minutes" not in rep_text or "10 minutes so far" in rep_text:
            return f"{fk}: the repeat says {rep_text!r}"
        s.set_state(f["status"], "RESTORING - writing back original inverter settings")
        flags_off(s, fk)
        s.set_state(f["status"], "RESTORED OK - original inverter settings verified")
        s.advance(2 * 60)
        if len(ev(s, f["owed"], "CLEAR")) != 1 or notice(s, f["owed"]) is not None:
            return f"{fk}: not cleared ({len(ev(s, f['owed'], 'CLEAR'))})"
        if ev(s, f["end"]):
            return f"{fk}: an end message after a late restore"
        if latches(s) != {"deadman": "off", "hazard": "off", "supervisor": "off", "recovery": "off"}:
            return f"{fk}: a latch {latches(s)}"
        done(s)


@scenario("HF-4: every status that says the restore is stuck raises the WARN after 10 minutes with the lease ON and also with it OFF (whatever the active flag says), and only with the snapshot held")
def _s8b(pkg):
    for fk in FEATURES:
        for status in FEATURES[fk]["stuck"]:
            for active in ("on", "off"):
                s, f = owed_world(fk, pkg, status, active=active)
                if len(ev(s, f["owed"], "RAISE")) != 1 or texts_ok(s, f["owed"]):
                    return f"{fk} {status[:40]!r} active={active}: {ev(s, f['owed'])[:1]}"
                done(s)
            s, f = owed_world(fk, pkg, status, snap="off", minutes=40)
            if ev(s, f["owed"]):
                return f"{fk} {status[:40]!r}: raised without a snapshot"


@scenario("HF-4-R1: a restore that is owed stays told after one refused, failed or rejected button press (the notice is not cleared, not raised twice) and clears only when the restore is done")
def _s8d(pkg):
    for fk in FEATURES:
        for pressed in FEATURES[fk]["pressed"]:
            s, f = owed_world(fk, pkg, FEATURES[fk]["stuck"][0 if fk == "dump" else 4], active="on")
            if len(ev(s, f["owed"], "RAISE")) != 1:
                return f"{fk}: not raised before the press ({len(ev(s, f['owed'], 'RAISE'))})"
            s.set_state(f["status"], pressed)                       # the owner pressed a button and the dongle refused, failed or rejected it: the snapshot is still held
            s.advance(5 * 60)
            if ev(s, f["owed"], "CLEAR") or notice(s, f["owed"]) is None or len(ev(s, f["owed"], "RAISE")) != 1:
                return f"{fk} {pressed[:40]!r}: cleared or raised again (clear {len(ev(s, f['owed'], 'CLEAR'))}, raise {len(ev(s, f['owed'], 'RAISE'))})"
            s.set_state(f["status"], "RESTORED OK - original inverter settings verified")
            flags_off(s, fk)
            s.advance(2 * 60)
            if len(ev(s, f["owed"], "CLEAR")) != 1 or notice(s, f["owed"]) is not None:
                return f"{fk} {pressed[:40]!r}: not cleared when the restore was done"
            done(s)


@scenario("HF-4-R2 (round 3): a Start pressed while the lease is active (status REJECTED - ... already active, never rewritten in a lockout) keeps a notice that STANDS: not cleared, not raised twice, still re-posted every 30 minutes, cleared when the restore is done")
def _s8e(pkg):
    for fk in FEATURES:
        s, f = owed_world(fk, pkg, FEATURES[fk]["stuck"][0 if fk == "dump" else 4], active="on")
        if len(ev(s, f["owed"], "RAISE")) != 1:
            return f"{fk}: not raised before the press ({len(ev(s, f['owed'], 'RAISE'))})"
        s.set_state(f["status"], FEATURES[fk]["already"])
        s.advance(65 * 60)
        if ev(s, f["owed"], "CLEAR") or notice(s, f["owed"]) is None or len(ev(s, f["owed"], "RAISE")) != 1:
            return f"{fk}: cleared or raised again (clear {len(ev(s, f['owed'], 'CLEAR'))}, raise {len(ev(s, f['owed'], 'RAISE'))})"
        if len(ev(s, f["owed"], "REPEAT")) < 2:
            return f"{fk}: the 30 minute repeat stopped after the press ({len(ev(s, f['owed'], 'REPEAT'))})"
        if texts_ok(s, f["owed"]):
            return texts_ok(s, f["owed"])
        s.set_state(f["status"], "RESTORED OK - original inverter settings verified")
        flags_off(s, fk)
        s.advance(2 * 60)
        if len(ev(s, f["owed"], "CLEAR")) != 1 or notice(s, f["owed"]) is not None:
            return f"{fk}: not cleared when the restore was done"
        done(s)


@scenario("HF-4-R2 (round 3): the same text NEVER starts a notice: a Start pressed in a healthy run, or the text read while no notice stands, says nothing in 40 minutes (with the lease on or off), and a standing notice does not outlive the snapshot")
def _s8f(pkg):
    for fk in FEATURES:
        for active in ("on", "off"):
            s, f = owed_world(fk, pkg, FEATURES[fk]["already"], active=active, minutes=40)
            if ev(s, f["owed"]) or notice(s, f["owed"]) is not None:
                return f"{fk} active={active}: told from the already-active text alone ({ev(s, f['owed'])[:1]})"
            done(s)
        s, f = owed_world(fk, pkg, FEATURES[fk]["stuck"][0 if fk == "dump" else 4], active="on")
        s.set_state(f["status"], FEATURES[fk]["already"])
        s.advance(10 * 60)
        s.set_state(f["snap"], "off")                       # the snapshot is gone (the restore was done by the dongle without a final status): the sticky rule needs the snapshot
        s.advance(2 * 60)
        if len(ev(s, f["owed"], "CLEAR")) != 1 or notice(s, f["owed"]) is not None:
            return f"{fk}: a standing notice outlived the snapshot (clear {len(ev(s, f['owed'], 'CLEAR'))})"
        done(s)


@scenario("HF-4-R3 (DEF-R2): ANY status that starts with REJECTED (the real refusals of a Force Restore, an Accept or a Start) keeps a notice that STANDS: not cleared, not raised twice, re-posted every 30 minutes, cleared when the restore is done or the snapshot is gone")
def _s8h(pkg):
    for fk in FEATURES:
        for refused in FEATURES[fk]["refused"]:
            s, f = owed_world(fk, pkg, FEATURES[fk]["stuck"][0 if fk == "dump" else 4], active="on")
            if len(ev(s, f["owed"], "RAISE")) != 1:
                return f"{fk}: not raised before the press ({len(ev(s, f['owed'], 'RAISE'))})"
            s.set_state(f["status"], refused)
            s.advance(65 * 60)
            if ev(s, f["owed"], "CLEAR") or notice(s, f["owed"]) is None or len(ev(s, f["owed"], "RAISE")) != 1:
                return f"{fk} {refused[:50]!r}: cleared or raised again (clear {len(ev(s, f['owed'], 'CLEAR'))}, raise {len(ev(s, f['owed'], 'RAISE'))})"
            if len(ev(s, f["owed"], "REPEAT")) < 2:
                return f"{fk} {refused[:50]!r}: the 30 minute repeat stopped after the press ({len(ev(s, f['owed'], 'REPEAT'))})"
            if texts_ok(s, f["owed"]):
                return texts_ok(s, f["owed"])
            s.set_state(f["status"], "RESTORED OK - original inverter settings verified")
            flags_off(s, fk)
            s.advance(2 * 60)
            if len(ev(s, f["owed"], "CLEAR")) != 1 or notice(s, f["owed"]) is not None:
                return f"{fk} {refused[:50]!r}: not cleared when the restore was done"
            done(s)
            s, f = owed_world(fk, pkg, FEATURES[fk]["stuck"][0 if fk == "dump" else 4], active="on")
            s.set_state(f["status"], refused)
            s.advance(10 * 60)
            s.set_state(f["snap"], "off")                       # the snapshot is gone: the sticky rule needs the snapshot
            s.advance(2 * 60)
            if len(ev(s, f["owed"], "CLEAR")) != 1 or notice(s, f["owed"]) is not None:
                return f"{fk} {refused[:50]!r}: a standing notice outlived the snapshot"
            done(s)


@scenario("HF-4-R3 (DEF-R2): those refusals NEVER start a notice by themselves (with the lease on or off, 40 minutes), and 'REJECTED' alone is not a stuck restore")
def _s8i(pkg):
    for fk in FEATURES:
        for refused in FEATURES[fk]["refused"] + ["REJECTED - plausible live battery voltage required"]:
            for active in ("on", "off"):
                s, f = owed_world(fk, pkg, refused, active=active, minutes=40)
                if ev(s, f["owed"]) or notice(s, f["owed"]) is not None:
                    return f"{fk} active={active}: told from {refused[:50]!r} alone ({ev(s, f['owed'])[:1]})"
                done(s)


@scenario("HF-4-R3 (DEF-R3): a link drop (the snapshot flag and/or the status unavailable or unknown) keeps a notice that STANDS, whatever the length: nothing cleared, nothing raised twice; when the link is back the usual rules decide")
def _s8j(pkg):
    for fk in FEATURES:
        stuck = FEATURES[fk]["stuck"][0 if fk == "dump" else 4]
        for kind in ("unavailable", "unknown"):
            for mode in ("both", "snapshot", "status"):
                for secs in ((45, 25 * 60) if kind == "unavailable" and mode == "both" else (25 * 60,)):
                    s, f = owed_world(fk, pkg, stuck, active="on")
                    if len(ev(s, f["owed"], "RAISE")) != 1:
                        return f"{fk}: not raised before the drop ({len(ev(s, f['owed'], 'RAISE'))})"
                    if mode in ("both", "snapshot"):
                        s.set_state(f["snap"], kind)
                    if mode in ("both", "status"):
                        s.set_state(f["status"], kind)
                    if mode == "both":
                        s.set_state(f["active"], kind)
                    s.advance(secs)
                    tag = f"{fk} {kind} {mode} {secs}s"
                    if ev(s, f["owed"], "CLEAR") or notice(s, f["owed"]) is None or len(ev(s, f["owed"], "RAISE")) != 1:
                        return f"{tag}: cleared or raised again during the drop (clear {len(ev(s, f['owed'], 'CLEAR'))}, raise {len(ev(s, f['owed'], 'RAISE'))})"
                    # the link is back: after a refused Start the firmware does not rewrite the status, so the refusal text is what the dongle shows again
                    s.set_state(f["active"], "on")
                    s.set_state(f["snap"], "on")
                    s.set_state(f["status"], FEATURES[fk]["already"])
                    s.advance(65 * 60)
                    if ev(s, f["owed"], "CLEAR") or notice(s, f["owed"]) is None or len(ev(s, f["owed"], "RAISE")) != 1 or len(ev(s, f["owed"], "REPEAT")) < 2:
                        return f"{tag}: the notice did not survive the drop and the return (clear {len(ev(s, f['owed'], 'CLEAR'))}, raise {len(ev(s, f['owed'], 'RAISE'))}, repeat {len(ev(s, f['owed'], 'REPEAT'))})"
                    if texts_ok(s, f["owed"]):
                        return texts_ok(s, f["owed"])
                    s.set_state(f["status"], "RESTORED OK - original inverter settings verified")
                    flags_off(s, fk)
                    s.advance(2 * 60)
                    if len(ev(s, f["owed"], "CLEAR")) != 1 or notice(s, f["owed"]) is not None:
                        return f"{tag}: not cleared when the restore was done"
                    done(s)
        # when the link is back and the snapshot is gone, or the status is calm, the standing notice goes
        s, f = owed_world(fk, pkg, stuck, active="on")
        s.set_state(f["snap"], "unavailable")
        s.set_state(f["status"], "unavailable")
        s.advance(10 * 60)
        s.set_state(f["snap"], "off")
        s.set_state(f["status"], "Inactive")
        s.advance(2 * 60)
        if len(ev(s, f["owed"], "CLEAR")) != 1 or notice(s, f["owed"]) is not None:
            return f"{fk}: a standing notice outlived the drop although the snapshot was gone when the link came back"
        done(s)
        s, f = owed_world(fk, pkg, stuck, active="on")
        s.set_state(f["snap"], "unavailable")
        s.set_state(f["status"], "unavailable")
        s.advance(10 * 60)
        s.set_state(f["snap"], "on")
        s.set_state(f["status"], "ACTIVE - VERIFIED OK, HOLDING - 3000 W")
        s.advance(2 * 60)
        if len(ev(s, f["owed"], "CLEAR")) != 1 or notice(s, f["owed"]) is not None:
            return f"{fk}: a standing notice outlived the drop although the status was calm when the link came back"
        done(s)
        # a drop with NO notice standing never starts one (the unreadable flag or status alone is not an owed restore)
        for kind in ("unavailable", "unknown"):
            s = world(pkg)
            s.set_state(f["snap"], kind)
            s.set_state(f["status"], kind)
            s.advance(40 * 60)
            if ev(s, f["owed"]) or notice(s, f["owed"]) is not None:
                return f"{fk}: a drop alone ({kind}) started a notice"
            done(s)


@scenario("HF-4-R2 (round 3), STATED LIMIT pinned: a Start pressed inside the first 10 minutes of a stuck restore (before the notice stands) replaces the stuck status and nothing is told until a stuck status is read again")
def _s8g(pkg):
    for fk in FEATURES:
        s, f = owed_world(fk, pkg, FEATURES[fk]["stuck"][0 if fk == "dump" else 4], active="on", minutes=5)
        s.set_state(f["status"], FEATURES[fk]["already"])
        s.advance(40 * 60)
        if ev(s, f["owed"]):
            return f"{fk}: told after an early press ({ev(s, f['owed'])[:1]}): the stated limit changed, update the header and this pin"
        s.set_state(f["status"], FEATURES[fk]["stuck"][0 if fk == "dump" else 4])      # a stuck status is read again: the count starts and the notice stands after 10 minutes
        s.advance(11 * 60)
        if len(ev(s, f["owed"], "RAISE")) != 1:
            return f"{fk}: not told once a stuck status was read again ({len(ev(s, f['owed'], 'RAISE'))})"
        done(s)


@scenario("HF-4: a restore that is VERIFIED with only the dongle's record clean-up pending raises nothing, with the active flag on or off (Free Power turns it off when the restore is verified); no end message either")
def _s8c(pkg):
    for fk in FEATURES:
        for status in FEATURES[fk]["verified"]:
            for active in ("on", "off"):
                s, f = owed_world(fk, pkg, status, active=active, minutes=40)
                if ev(s, f["owed"]) or (active == "off" and ev(s, f["end"])):
                    return f"{fk} {status[:50]!r} active={active}: {(ev(s, f['owed']) or ev(s, f['end']))[:1]}"
                done(s)
        # the firmware's own order for Free Power: active off first (restore verified), snapshot still held for a clean-up that keeps failing
        s, f, planned = running(fk, pkg)
        s.advance(planned - s.t)
        s.set_state(f["active"], "off")
        s.advance(0.3)
        s.set_state(f["status"], FEATURES[fk]["verified"][0])
        s.advance(40 * 60)
        if ev(s, f["owed"]) or ev(s, f["end"]):
            return f"{fk}: a verified restore with a pending clean-up was told ({(ev(s, f['owed']) or ev(s, f['end']))[:1]})"


@scenario("restore owed never rises on a flag or status that cannot be read, on a calm status, while no snapshot is held, or from a flicker")
def _s9(pkg):
    for fk in FEATURES:
        for snap in ("unknown", "unavailable", "off"):
            for status in FEATURES[fk]["stuck"][:3]:
                s = world(pkg)
                s.set_state(FEATURES[fk]["status"], status)
                s.set_state(FEATURES[fk]["snap"], snap)
                s.advance(40 * 60)
                if ev(s, FEATURES[fk]["owed"]):
                    return f"{fk}: raised for snapshot={snap} status={status[:30]!r}"
        for status in CALM:
            for act in ("on", "off", "unknown"):
                s = world(pkg)
                s.set_state(FEATURES[fk]["status"], status)
                s.set_state(FEATURES[fk]["active"], act)
                s.set_state(FEATURES[fk]["snap"], "on")
                s.advance(40 * 60)
                if ev(s, FEATURES[fk]["owed"]):
                    return f"{fk}: raised for the calm status {status[:30]!r} active={act}"
        s = world(pkg)
        s.set_state(FEATURES[fk]["status"], FEATURES[fk]["stuck"][0])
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
    ("restore owed on an unreadable snapshot flag", "is_state('binary_sensor.ecco_clock_dongle_free_power_snapshot_valid', 'on') and (held or st.startswith(", "not is_state('binary_sensor.ecco_clock_dongle_free_power_snapshot_valid', 'off') and (held or st.startswith("),
    ("restore owed needs the lease OFF again (the old rule: a stuck restore keeps the lease ON and is never told)", "is_state('binary_sensor.ecco_clock_dongle_free_power_snapshot_valid', 'on') and (held or st.startswith(",
     "is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off') and is_state('binary_sensor.ecco_clock_dongle_free_power_snapshot_valid', 'on') and (held or st.startswith("),
    ("the Dump restore owed needs the lease OFF again", "is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_snapshot_valid', 'on') and (held or st.startswith(",
     "is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'off') and is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_snapshot_valid', 'on') and (held or st.startswith("),
    ("a deferred end is no longer a stuck restore", "'RESTORE DEFERRED', 'END DEFERRED', ", "'RESTORE DEFERRED', "),
    ("a refused, failed or rejected press is no longer an owed restore (the round 2 prefixes dropped)", "'RECOVERY BLOCKED', 'FORCE RESTORE', 'ACCEPT REFUSED', 'ACCEPT FAILED', 'START FAILED', 'REJECTED - SAVED SNAPSHOT PENDING', 'REJECTED - RECOVERY BLOCKED')))) }}",
     "'RECOVERY BLOCKED')))) }}"),
    ("the Dump arm-first refusal is no longer an owed restore (HF-4-R2: the text dropped from the Dump list)", "'REJECTED - RECOVERY BLOCKED', 'REJECTED - ARM DUMP TO GRID RECOVERY ARM FIRST'))", "'REJECTED - RECOVERY BLOCKED'))"),
    ("a Free Power Start pressed while active clears a standing notice (the HF-4-R2 sticky rule dropped)", "(held or st.startswith(('RESTORING', 'RESTORE BLOCKED', 'RESTORE VERIFY', 'RESTORE WRITE', 'RESTORE DEFERRED', 'END DEFERRED', 'END BLOCKED', 'ACTIVATION VERIFY', 'ACTIVATION WRITE', 'OPERATOR DECISION REQUIRED', 'RECOVERY REQUIRED', 'RECOVERY BLOCKED', 'FORCE RESTORE', 'ACCEPT REFUSED', 'ACCEPT FAILED', 'START FAILED', 'REJECTED - SAVED SNAPSHOT PENDING', 'REJECTED - RECOVERY BLOCKED')))",
     "(st.startswith(('RESTORING', 'RESTORE BLOCKED', 'RESTORE VERIFY', 'RESTORE WRITE', 'RESTORE DEFERRED', 'END DEFERRED', 'END BLOCKED', 'ACTIVATION VERIFY', 'ACTIVATION WRITE', 'OPERATOR DECISION REQUIRED', 'RECOVERY REQUIRED', 'RECOVERY BLOCKED', 'FORCE RESTORE', 'ACCEPT REFUSED', 'ACCEPT FAILED', 'START FAILED', 'REJECTED - SAVED SNAPSHOT PENDING', 'REJECTED - RECOVERY BLOCKED')))"),
    ("a Dump Start pressed while active clears a standing notice (the HF-4-R2 sticky rule dropped)", "{%- set held = standing and st.startswith('REJECTED') -%}\n          {%- set blind = standing and (states('binary_sensor.ecco_clock_dongle_dump_to_grid_snapshot_valid')",
     "{%- set held = false -%}\n          {%- set blind = standing and (states('binary_sensor.ecco_clock_dongle_dump_to_grid_snapshot_valid')"),
    ("a REJECTED text starts a Free Power notice by itself (the standing-notice condition dropped from the held rule)", "{%- set standing = is_state('binary_sensor.ecco_session_outcome_free_power_restore_owed', 'on') -%}\n          {%- set held = standing and st.startswith('REJECTED') -%}", "{%- set standing = is_state('binary_sensor.ecco_session_outcome_free_power_restore_owed', 'on') -%}\n          {%- set held = st.startswith('REJECTED') -%}"),
    ("a REJECTED text starts a Dump notice by itself (the standing-notice condition dropped from the held rule)", "{%- set standing = is_state('binary_sensor.ecco_session_outcome_dump_restore_owed', 'on') -%}\n          {%- set held = standing and st.startswith('REJECTED') -%}", "{%- set standing = is_state('binary_sensor.ecco_session_outcome_dump_restore_owed', 'on') -%}\n          {%- set held = st.startswith('REJECTED') -%}"),
    ("other refusals clear a standing Free Power notice (the held rule narrowed back to the already-active text)", "{%- set held = standing and st.startswith('REJECTED') -%}", "{%- set held = standing and st.startswith('REJECTED - FREE POWER ALREADY ACTIVE') -%}"),
    ("other refusals clear a standing Dump notice (the held rule narrowed back to the already-active text)", "{%- set held = standing and st.startswith('REJECTED') -%}\n          {%- set blind = standing and (states('binary_sensor.ecco_clock_dongle_dump_to_grid_snapshot_valid')", "{%- set held = standing and st.startswith('REJECTED - DUMP TO GRID ALREADY ACTIVE') -%}\n          {%- set blind = standing and (states('binary_sensor.ecco_clock_dongle_dump_to_grid_snapshot_valid')"),
    ("a link drop clears a standing Free Power notice (the blind rule dropped)", "{%- set blind = standing and (states('binary_sensor.ecco_clock_dongle_free_power_snapshot_valid') in ['unavailable', 'unknown'] or st in ['UNAVAILABLE', 'UNKNOWN']) -%}", "{%- set blind = false -%}"),
    ("a link drop clears a standing Dump notice (the blind rule dropped)", "{%- set blind = standing and (states('binary_sensor.ecco_clock_dongle_dump_to_grid_snapshot_valid') in ['unavailable', 'unknown'] or st in ['UNAVAILABLE', 'UNKNOWN']) -%}", "{%- set blind = false -%}"),
    ("a link drop of the snapshot flag alone clears a standing Free Power notice (only the status is watched)", "standing and (states('binary_sensor.ecco_clock_dongle_free_power_snapshot_valid') in ['unavailable', 'unknown'] or st in", "standing and (false or st in"),
    ("a link drop of the status alone clears a standing Dump notice (only the snapshot flag is watched)", "in ['unavailable', 'unknown'] or st in ['UNAVAILABLE', 'UNKNOWN']) -%}\n          {{ blind or (is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_snapshot_valid'", "in ['unavailable', 'unknown'] or false) -%}\n          {{ blind or (is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_snapshot_valid'"),
    ("a link drop alone starts a Free Power notice (the standing-notice condition dropped from the blind rule)", "{%- set blind = standing and (states('binary_sensor.ecco_clock_dongle_free_power_snapshot_valid')", "{%- set blind = (states('binary_sensor.ecco_clock_dongle_free_power_snapshot_valid')"),
    ("a link drop alone starts a Dump notice (the standing-notice condition dropped from the blind rule)", "{%- set blind = standing and (states('binary_sensor.ecco_clock_dongle_dump_to_grid_snapshot_valid')", "{%- set blind = (states('binary_sensor.ecco_clock_dongle_dump_to_grid_snapshot_valid')"),
    ("a standing notice outlives its snapshot (the snapshot condition dropped for the sticky text)", "{{ blind or (is_state('binary_sensor.ecco_clock_dongle_free_power_snapshot_valid', 'on') and (held or", "{{ blind or ((held or is_state('binary_sensor.ecco_clock_dongle_free_power_snapshot_valid', 'on')) and (held or"),
    ("a FORCE RESTORE that succeeded is told as an owed restore (the SUCCESS exclusion dropped)", "          {%- set st = '' if (st.startswith('FORCE RESTORE') and 'SUCCESS' in st) else st -%}\n          {%- set standing = is_state('binary_sensor.ecco_session_outcome_free_power_restore_owed', 'on') -%}\n          {%- set held = standing and st.startswith('REJECTED') -%}",
     "          {%- set standing = is_state('binary_sensor.ecco_session_outcome_free_power_restore_owed', 'on') -%}\n          {%- set held = standing and st.startswith('REJECTED') -%}"),
    ("a verified restore with a clean-up pending is told as owed (RESTORE alone as a prefix)", "('RESTORING', 'RESTORE BLOCKED'", "('RESTORE', 'RESTORING', 'RESTORE BLOCKED'"),
    ("the unconfirmed FAILED is told as did NOT start", "{%- if kind == 'FAILED' and unconf -%}Scheduled Free Power may be running", "{%- if false -%}Scheduled Free Power may be running"),
    ("the Dump unconfirmed FAILED is told as did NOT start", "{%- if kind == 'FAILED' and unconf -%}Scheduled Dump to Grid may be running", "{%- if false -%}Scheduled Dump to Grid may be running"),
    ("a FAILED while the feature may be active is told as did NOT start (the flag clause dropped)", "\n                                              or not is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off')) }}", ") }}"),
    ("a FAILED with an unconfirmed text is told as did NOT start (the text clauses dropped)", "('unconfirmed' in low or 'did not confirm' in low or 'active now' in low or 'transaction began' in low\n                                              or not is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'off'))",
     "(not is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'off'))"),
    ("the Free Power end is told as put back without any confirmation", "                    value_template: *fp_put_back\n", "                    value_template: \"{{ true }}\"\n"),
    ("the Dump end is told as put back without any confirmation", "                    value_template: *dump_put_back\n", "                    value_template: \"{{ true }}\"\n"),
    ("the Free Power end does not wait for the status", "            timeout: \"00:00:30\"\n            continue_on_timeout: true\n          - choose:", "            timeout: \"00:00:00\"\n            continue_on_timeout: true\n          - choose:"),
    ("an operator restore success is no longer a confirmation", "'RESTORE VERIFIED', 'FORCE RESTORE ORIGINAL SUCCESS')) and 'COULD NOT' not in st) or 'RESTORE WAS ALREADY VERIFIED' in st }}\n            timeout: \"00:00:30\"", "'RESTORE VERIFIED')) and 'COULD NOT' not in st) or 'RESTORE WAS ALREADY VERIFIED' in st }}\n            timeout: \"00:00:30\""),
    ("a retained snapshot (could not record) is told as put back", " and 'COULD NOT' not in st) or 'RESTORE WAS ALREADY VERIFIED' in st }}\n            timeout: \"00:00:30\"", ") or 'RESTORE WAS ALREADY VERIFIED' in st }}\n            timeout: \"00:00:30\""),
    ("the Free Power quote is no longer cleaned of advice words", "{%- for bad in ['force', 'accept', 'rais', 'increas', 'start'] -%}{%- if bad in ns.q -%}", "{%- for bad in [] -%}{%- if bad in ns.q -%}"),
    ("the Dump quote is no longer cleaned of advice words", "last_end_reason') | regex_replace('[^ -~]', '?') | lower -%}\n                        {%- set ns = namespace(q=raw[:60]) -%}\n                        {%- for bad in ['force', 'accept', 'rais', 'increas', 'start'] -%}",
     "last_end_reason') | regex_replace('[^ -~]', '?') | lower -%}\n                        {%- set ns = namespace(q=raw[:60]) -%}\n                        {%- for bad in [] -%}"),
    ("a missed run is blamed on Home Assistant not running again", "was missed around a Home Assistant restart and was NOT started. Nothing was changed. Arm a new run if you still want it.\n                    {%- elif kind == 'UNCONFIRMED' -%}Free Power", "was missed and NOT started (Home Assistant was not running at the time). Nothing was changed. Arm a new run if you still want it.\n                    {%- elif kind == 'UNCONFIRMED' -%}Free Power"),
    ("stuck lease with no five minute margin", "(as_timestamp(now()) - as_timestamp(ea, 0)) > 300 }}\n        attributes:\n          key: ALR_FREE_POWER_OVERDUE", "(as_timestamp(now()) - as_timestamp(ea, 0)) > 0 }}\n        attributes:\n          key: ALR_FREE_POWER_OVERDUE"),
    ("an end message although the snapshot is still held", "      - if:\n          - condition: template\n            value_template: \"{{ is_state('binary_sensor.ecco_clock_dongle_free_power_snapshot_valid', 'off') }}\"\n        then:", "      - if:\n          - condition: template\n            value_template: \"{{ true }}\"\n        then:"),
    ("an end message for a run this schedule did not start", "          ours: >-\n            {{ res.startswith('STARTED') and (start_ts | float(0)) > 0 and (dur_min | float(0)) > 0\n               and (ended_at | float(0)) >= (start_ts | float(0)) and (ended_at | float(0)) <= (planned_end | float(0)) + 600 }}\n      - condition: template\n        value_template: \"{{ ours }}\"\n      - wait_template: \"{{ is_state('binary_sensor.ecco_clock_dongle_free_power_snapshot_valid'",
     "          ours: \"{{ true }}\"\n      - condition: template\n        value_template: \"{{ ours }}\"\n      - wait_template: \"{{ is_state('binary_sensor.ecco_clock_dongle_free_power_snapshot_valid'"),
    ("an early end told as planned (the early margin widened to a day)", "(planned_end | float(0)) - 120 -%}\n                        {{ ('Free Power ended EARLY", "(planned_end | float(0)) - 86400 -%}\n                        {{ ('Free Power ended EARLY"),
    ("a new run no longer clears the old notice", "{{ kind == 'NEW' and not same_as_before }}", "{{ false }}"),
    ("every retry text of one run clears again (the same-kind skip dropped for a new run)", "{{ kind == 'NEW' and not same_as_before }}", "{{ kind == 'NEW' }}"),
    ("the 30 minute repeat is lost", "      - trigger: time_pattern\n        minutes: \"/30\"\n        id: repeat\n", ""),
    ("the dongle's words are quoted in capitals (a banned advice word can reach the phone)", "last_end_reason') | regex_replace('[^ -~]', '?') | lower -%}", "last_end_reason') | regex_replace('[^ -~]', '?') -%}"),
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
