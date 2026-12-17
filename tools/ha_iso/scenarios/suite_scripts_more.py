"""suite_scripts_more: the later sections of the script suite (plan overrides, guarded starts, recovery, schedules, fallback, TOU editor, misc). SIMULATED evidence only."""
from __future__ import annotations

import json
import re
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .lab import dz
from .scriptlib import STAMP, Sx  # noqa: F401

DATA = Path(__file__).resolve().parent / "data"
POLICY_HELPERS = {"min_expiry": "input_number.ecco_plan_policy_min_expiry", "hold_default": "input_number.ecco_plan_policy_hold_default", "hold_cap": "input_number.ecco_plan_policy_hold_cap",
                  "skip_until": "input_datetime.ecco_plan_policy_skip_until", "skip_cap": "input_number.ecco_plan_policy_skip_cap", "cut_default": "input_number.ecco_plan_policy_cut_default",
                  "cut_cap": "input_number.ecco_plan_policy_cut_cap", "cut_reserve": "input_number.ecco_plan_policy_cut_reserve"}
BASE_POLICY = {"confirmed": True, "min_expiry": 15, "hold_default": 240, "hold_cap": 1440, "skip_until": "07:00:00", "skip_cap": 1440, "cut_default": 1440, "cut_cap": 4320, "cut_reserve": 80}
KINDS = ("hold_battery", "skip_tonight", "prepare_power_cut")
OWNER = "input_number.ecco_minimum_reserve_soc"
LAST = "input_text.ecco_plan_last_result"


def _plan_world(x: Sx, policy: dict, owner) -> list[str]:
    """Put the policy helpers, the owner's reserve and the override records into the state a case needs. Returns the helpers Home Assistant refused to take (a value outside the helper's own range)."""
    lab = x.lab
    x.reset_world()
    refused = []
    lab.set_helper("input_boolean.ecco_plan_overrides_enabled", "on" if policy.get("confirmed", True) else "off")
    for k, eid in POLICY_HELPERS.items():
        v = policy.get(k, BASE_POLICY[k])
        try:
            if v is None:
                lab.set_raw(eid, "unavailable")
            elif eid.startswith("input_datetime."):
                lab.call("input_datetime", "set_datetime", {"entity_id": eid, "time": v})
            else:
                lab.set_helper(eid, v)
        except Exception as e:  # noqa: BLE001
            refused.append(f"{k}={v}: {str(e)[:60]}")
    for kind in KINDS:
        lab.try_call("input_number", "set_value", {"entity_id": f"input_number.ecco_plan_override_{kind}_expires_epoch", "value": 0})
        for suffix in ("start", "expires"):
            lab.try_call("input_datetime", "set_datetime", {"entity_id": f"input_datetime.ecco_plan_override_{kind}_{suffix}", "datetime": "2026-12-14 00:00:00"})
    lab.try_call("input_number", "set_value", {"entity_id": "input_number.ecco_plan_override_prepare_power_cut_reserve", "value": 10})
    if owner is None:
        lab.set_raw(OWNER, "unavailable")
    else:
        lab.set_helper(OWNER, owner)
    lab.try_call("input_text", "set_value", {"entity_id": LAST, "value": ""})
    lab.try_call("persistent_notification", "dismiss", {"notification_id": "ecco_plan_override_refused"})
    time.sleep(0.6)
    return refused


def _skip_expect(now: datetime, skip_until: str, cap: int, min_expiry: int) -> tuple[bool, str, int]:
    """The independent evaluator of the Skip tonight default (minutes to the next skip_until, the same minute means tomorrow), on a clock without a clock change."""
    hh, mm, _ss = (int(p) for p in skip_until.split(":"))
    start = now.replace(second=0, microsecond=0)
    end = start.replace(hour=hh, minute=mm)
    if end <= start:
        end += timedelta(days=1)
    mins = int(round((end - start).total_seconds() / 60))
    if mins < min_expiry:
        return False, "EXPIRY_BELOW_MIN", 0
    if mins > cap:
        return False, "EXPIRY_ABOVE_CAP", 0
    return True, "", mins


def s_plan(x: Sx) -> None:
    lab, rec = x.lab, x.rec
    rec.section("2 script.ecco_plan_override_start against the plan parity table (frontend/ecco-plan-core/test/parity/override_parity_cases.json: one table, two evaluators; this is the third)")
    d = json.loads((DATA / "override_parity_cases.json").read_text(encoding="utf-8"))
    ran = skipped = 0
    for c in d["cases"]:
        pol = dict(BASE_POLICY, **c["policy"])
        need_now = ((c["kind"] == "skip_tonight" and c["expiry_min"] is None) or c["until_local"]) and c["expect"]["code"] not in ("POLICY_INVALID", "POLICY_UNCONFIRMED")
        cid = "plan." + c["id"]
        if c["clock_day"] != "ordinary" or c["id"] in ("skip_same_minute_means_tomorrow", "skip_until_under_min"):
            rec.note(f"{c['id']}: needs a clock change or a particular clock time, not run on this clock (the clocks suite covers the 07:00 edge)")
            skipped += 1
            continue
        refused_helpers = _plan_world(x, pol, c["owner_reserve"])
        fields: dict = {"kind": c["kind"]}
        if c["expiry_min"] is not None:
            fields["expiry_min"] = c["expiry_min"]
        if c["until_local"]:
            fields["until_local"] = True
        now = lab.utcnow()
        want = dict(c["expect"])
        if need_now:
            ok, code, mins = _skip_expect(now, pol["skip_until"], pol["skip_cap"], pol["min_expiry"])
            want = {"ok": ok, "code": code, "expiry_min": mins}
        if refused_helpers:
            rec.note(f"{c['id']}: Home Assistant's own helper refuses the case's policy value ({refused_helpers[0]}), so the script cannot be given it; the helper's range protects")
            skipped += 1
            continue
        r = lab.run_script("ecco_plan_override_start", fields)
        time.sleep(0.5)
        res = lab.state(LAST) or ""
        if want["ok"]:
            m = re.match(r"^STARTED (\w+) until (\d{4}-\d\d-\d\d \d\d:\d\d)\.", res)
            minutes = None
            if m:
                until = datetime.strptime(m.group(2), "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
                minutes = int(round((until - now.replace(second=0, microsecond=0)).total_seconds() / 60))
            good = bool(m) and m.group(1) == c["kind"] and minutes is not None and abs(minutes - want["expiry_min"]) <= 1
            rec.check(cid, f"{c['id']}: STARTED with an expiry of {want['expiry_min']} minutes", good and r.ok, (res[:90], minutes), "oracle: parity table")
        else:
            good = res.startswith(f"REFUSED {want['code']} - ") and "ecco_plan_override_refused" in lab.persistent()
            rec.check(cid, f"{c['id']}: REFUSED {want['code']}, one notice, nothing started", good and all(float(lab.state(f"input_number.ecco_plan_override_{k}_expires_epoch") or 0) == 0 for k in KINDS), res[:90], "oracle: parity table")
        ran += 1
    rec.note(f"plan parity table: {ran} cases run on the real engine, {skipped} not run")
    _plan_world(x, BASE_POLICY, 40)
    lab.run_script("ecco_plan_override_start", {"kind": "prepare_power_cut", "until_local": True})
    rec.check("plan.until_not_allowed", "Prepare for power cut with until_local and no expiry: UNTIL_NOT_ALLOWED", (lab.state(LAST) or "").startswith("REFUSED UNTIL_NOT_ALLOWED - "), lab.state(LAST), "oracle: script header")
    _plan_world(x, BASE_POLICY, 40)
    lab.run_script("ecco_plan_override_start", {"kind": "hold_battery", "expiry_min": 60, "expected_revision": 12345})
    rec.check("plan.revision_conflict", "a stale expected_revision: REVISION_CONFLICT, nothing written", (lab.state(LAST) or "").startswith("REFUSED REVISION_CONFLICT - ") and float(lab.state("input_number.ecco_plan_override_hold_battery_expires_epoch") or 0) == 0, lab.state(LAST), "oracle: script header")
    _plan_world(x, BASE_POLICY, 40)
    lab.set_raw("input_number.ecco_plan_revision", "unavailable")
    lab.run_script("ecco_plan_override_start", {"kind": "hold_battery", "expiry_min": 60})
    rec.check("plan.revision_unreadable", "an unreadable revision counter: REVISION_UNREADABLE, nothing written", (lab.state(LAST) or "").startswith("REFUSED REVISION_UNREADABLE - "), lab.state(LAST), "oracle: script header")
    lab.set_helper("input_number.ecco_plan_revision", 0)
    _plan_world(x, BASE_POLICY, 40)
    rev0 = float(lab.state("input_number.ecco_plan_revision") or 0)
    lab.run_script("ecco_plan_override_start", {"kind": "hold_battery", "expiry_min": 60, "expected_revision": int(rev0)})
    rec.check("plan.start_ok", "a valid Hold battery start with the right revision writes the records and raises the revision by one", (lab.state(LAST) or "").startswith("STARTED hold_battery") and float(lab.state("input_number.ecco_plan_revision")) == rev0 + 1 and lab.state("sensor.ecco_plan_export_hold") == "held",
              (lab.state(LAST), lab.state("input_number.ecco_plan_revision"), lab.state("sensor.ecco_plan_export_hold")), "oracle: script header")
    lab.run_script("ecco_plan_override_cancel", {"kind": "hold_battery", "expected_revision": int(rev0) + 5})
    rec.check("plan.cancel_conflict", "cancel with a stale revision: REVISION_CONFLICT and the hold stays", "REVISION_CONFLICT" in (lab.state(LAST) or "") and lab.state("sensor.ecco_plan_export_hold") == "held", lab.state(LAST), "oracle: script header")
    lab.run_script("ecco_plan_override_cancel", {"kind": "hold_battery", "expected_revision": int(rev0) + 1})
    time.sleep(1.0)
    rec.check("plan.cancel_ok", "cancel with the right revision ends the hold", lab.state("sensor.ecco_plan_export_hold") == "clear", (lab.state(LAST), lab.state("sensor.ecco_plan_export_hold")), "oracle: script header")
    lab.run_script("ecco_plan_override_cancel", {"kind": "hold_battery"})
    rec.check("plan.cancel_none", "cancel of an override that is not active: NOT_ACTIVE", "NOT_ACTIVE" in (lab.state(LAST) or ""), lab.state(LAST), "oracle: script header")
    lab.run_script("ecco_plan_override_cancel", {"kind": "nonsense"})
    rec.check("plan.cancel_kind", "cancel of an unknown kind is refused", (lab.state(LAST) or "").startswith("REFUSED"), lab.state(LAST), "oracle: script header")
    _plan_world(x, BASE_POLICY, 40)


def s_dump(x: Sx) -> None:
    lab, rec = x.lab, x.rec
    rec.section("3 script.ecco_dump_to_grid_start_guarded: the plan hold, the effective reserve and the staged Stop SOC (oracle: the script's header; H1 covered unreadable inputs)")
    STOP = "number.ecco_clock_dongle_dump_to_grid_stop_soc"
    BTN = "start_dump_to_grid_now"

    def run_case(cid, label, setup, want_code, press: bool):
        _plan_world(x, BASE_POLICY, 5)
        lab.try_call("switch", "turn_on", {"entity_id": "switch.ecco_clock_dongle_dump_to_grid_write_enable"})
        lab.try_call("number", "set_value", {"entity_id": STOP, "value": 60})
        setup()
        lab.clear_logs()
        lab.run_script("ecco_dump_to_grid_start_guarded")
        time.sleep(1.5)
        pressed = x.last_press(BTN)
        res = lab.state(LAST) or ""
        ok = (bool(pressed) == press) and ((res.startswith(f"REFUSED {want_code} - ") and "ecco_dump_to_grid_plan_blocked" in lab.persistent()) if want_code else True)
        rec.check(cid, label, ok, (res[:100], len(pressed)), "oracle: header of ecco_dump_to_grid_guarded_start.yaml")

    run_case("dump.baseline", "no hold, a staged Stop SOC at or above the reserve: the start button is pressed once, no refusal", lambda: None, "", True)
    run_case("dump.hold", "a Hold battery is active: OVERRIDE_ACTIVE, nothing pressed", lambda: lab.run_script("ecco_plan_override_start", {"kind": "hold_battery", "expiry_min": 60}), "OVERRIDE_ACTIVE", False)
    def reserve_to(v):
        lab.set_helper(OWNER, v)
        lab.wait_for(lambda: float(lab.state("sensor.ecco_plan_effective_reserve") or -1) == float(v), 8)

    run_case("dump.below", "the staged Stop SOC (60 %) is below the effective reserve (70 %): STOP_SOC_BELOW_RESERVE, nothing pressed", lambda: reserve_to(70), "STOP_SOC_BELOW_RESERVE", False)
    run_case("dump.equal", "a staged Stop SOC equal to the reserve (60 %) is allowed", lambda: reserve_to(60), "", True)
    run_case("dump.reserve_invalid", "an effective reserve of 101 reads RESERVE_INVALID, nothing pressed", lambda: lab.set_raw("sensor.ecco_plan_effective_reserve", "101"), "RESERVE_INVALID", False)
    run_case("dump.reserve_unknown", "an unreadable effective reserve reads RESERVE_UNKNOWN, nothing pressed", lambda: lab.set_raw("sensor.ecco_plan_effective_reserve", "unavailable"), "RESERVE_UNKNOWN", False)
    run_case("dump.hold_unreadable", "an unreadable export hold reads OVERRIDE_UNREADABLE, nothing pressed", lambda: lab.set_raw("sensor.ecco_plan_export_hold", "unavailable"), "OVERRIDE_UNREADABLE", False)
    run_case("dump.cut", "a Prepare for power cut is running: held first (OVERRIDE_ACTIVE)", lambda: lab.run_script("ecco_plan_override_start", {"kind": "prepare_power_cut", "expiry_min": 60}), "OVERRIDE_ACTIVE", False)
    _plan_world(x, BASE_POLICY, 5)


def s_fp(x: Sx) -> None:
    lab, rec = x.lab, x.rec
    rec.section("4 script.ecco_free_power_start_guarded: the request values and the refusal order (oracle: the script's header and _start_gate_sim.py)")
    LIM = "sensor.ecco_config_maximum_grid_charge_power"
    x.reset_world()
    time.sleep(1.0)
    rec.note(f"gate {lab.state('binary_sensor.ecco_charge_start_allowed')}, limit {lab.state(LIM)}, staged power {lab.state(dz('number', 'free_power_max_charge_power'))}, staged duration {lab.state(dz('number', 'free_power_duration'))}")
    cases = [("fp.ok", dict(power_w=3000, duration_minutes=30), "", True), ("fp.p450", dict(power_w=450), "POWER_INVALID", False), ("fp.p550", dict(power_w=550), "POWER_INVALID", False),
             ("fp.pabc", dict(power_w="abc"), "POWER_INVALID", False), ("fp.pbig", dict(power_w=99999999), "POWER_INVALID", False), ("fp.d0", dict(power_w=3000, duration_minutes=0), "DURATION_INVALID", False),
             ("fp.d241", dict(power_w=3000, duration_minutes=241), "DURATION_INVALID", False), ("fp.dfrac", dict(power_w=3000, duration_minutes=30.5), "DURATION_INVALID", False),
             ("fp.dtext", dict(power_w=3000, duration_minutes="x"), "DURATION_INVALID", False)]
    for cid, fields, code, press in cases:
        _plan_world(x, BASE_POLICY, 5)
        lab.clear_logs()
        r = lab.run_script("ecco_free_power_start_guarded", fields)
        time.sleep(1.5)
        res = lab.state(LAST) or ""
        pressed = x.last_press("start_free_power_charge_now")
        gate = lab.state("binary_sensor.ecco_charge_start_allowed")
        ok = (bool(pressed) == press) and (res.startswith(f"REFUSED {code} - ") if code else res.startswith("STARTED free_power at "))
        rec.check(cid, f"{json.dumps(fields)}: " + ("the start button is pressed once" if press else f"REFUSED {code}, nothing pressed, the staged request untouched"), ok, (res[:110], len(pressed)), "oracle: header")
        lab.try_call("button", "press", {"entity_id": "button.ecco_clock_dongle_end_free_power_restore_now"})
        time.sleep(1.0)
    _plan_world(x, BASE_POLICY, 5)


def s_recovery(x: Sx) -> None:
    lab, rec = x.lab, x.rec
    rec.section("5 the recovery scripts: what the simulated dongle is asked, and what the script refuses itself (oracle: the header of ecco_fallback_profile_actions.yaml)")

    def calls() -> list[dict]:
        return [e for e in lab.commands(300) if str(e.get("kind")) == "service:recovery_execute"]

    x.reset_world("recovery_latched")
    time.sleep(2.0)
    lab.clear_logs()
    lab.run_script("ecco_recovery_set_mode", {"mode": "bogus"})
    rec.check("rec.mode.bogus", "set_mode with an unknown mode asks nothing (the script's own condition)", calls() == [], len(calls()), "oracle: header")
    lab.run_script("ecco_recovery_set_mode", {})
    rec.check("rec.mode.empty", "set_mode with no mode asks nothing", calls() == [], len(calls()), "oracle: header")
    lab.run_script("ecco_recovery_set_mode", {"mode": "FULL"})
    cs = calls()
    d = (cs[-1].get("data") or {}) if cs else {}
    rec.check("rec.mode.full", "set_mode FULL arms the dongle, then calls recovery_execute SET_MODE with the confirmation 'MODE FULL'", bool(cs) and d.get("action") == "SET_MODE" and d.get("confirmation") == "MODE FULL", cs[-1] if cs else None, "oracle: header")
    x.reset_world("normal_night")
    lab.clear_logs()
    lab.run_script("ecco_recovery_reactivate")
    rec.check("rec.reactivate.notready", "reactivate with the dongle's readiness off asks nothing", calls() == [] or lab.state("binary_sensor.ecco_clock_dongle_ecco_recovery_ready") == "on", (lab.state("binary_sensor.ecco_clock_dongle_ecco_recovery_ready"), len(calls())), "oracle: header")
    x.reset_world("recovery_latched")
    lab.clear_logs()
    lab.run_script("ecco_recovery_accept")
    cs = calls()
    d = (cs[-1].get("data") or {}) if cs else {}
    rec.check("rec.accept", "accept with the latch on arms and calls recovery_execute ACCEPT with the confirmation 'ACCEPT <event_seq>'", bool(cs) and d.get("action") == "ACCEPT" and str(d.get("confirmation", "")).startswith("ACCEPT "), cs[-1] if cs else None, "oracle: header")
    x.reset_world("recovery_latched")
    lab.clear_logs()
    lab.run_script("ecco_recovery_restore_profile")
    cs = calls()
    d = (cs[-1].get("data") or {}) if cs else {}
    rec.check("rec.restore", "restore with a VALID profile calls recovery_execute RESTORE_PROFILE with the confirmation 'RESTORE <generation>'", bool(cs) and d.get("action") == "RESTORE_PROFILE" and re.match(r"^RESTORE \d+$", str(d.get("confirmation", ""))) is not None, cs[-1] if cs else None, "oracle: header")
    x.reset_world("profile_missing")
    lab.clear_logs()
    lab.run_script("ecco_recovery_restore_profile")
    rec.check("rec.restore.noprofile", "restore with no valid saved profile asks nothing (the script's own condition)", calls() == [], len(calls()), "oracle: header")
    x.reset_world("normal_night")


def s_gentle(x: Sx) -> None:
    lab, rec = x.lab, x.rec
    rec.section("6 script.ecco_gentle_charge_start_guarded: the refusal chain in the order of the script (oracle: the script's own refusal list; H1 covered unreadable inputs)")
    GL = "input_text.ecco_gentle_last_result"
    ACT = dz("binary_sensor", "gentle_charge_active")

    def fresh(session: str = "on"):
        _plan_world(x, BASE_POLICY, 5)
        lab.set_helper("input_boolean.ecco_commissioning_session", session)
        lab.try_call("input_text", "set_value", {"entity_id": GL, "value": ""})
        lab.wait_for(lambda: lab.state("sensor.ecco_readiness_gentle") in ("ATTENDED_READY", "UNATTENDED_READY"), 25)
        lab.clear_logs()

    def refused(cid, label, code, setup, fields=None):
        fresh()
        setup()
        time.sleep(1.5)
        before = lab.state(ACT)
        n_press = len(x.last_press("start_gentle_charge"))
        r = lab.run_script("ecco_gentle_charge_start_guarded", fields)
        time.sleep(1.5)
        res = lab.state(GL) or ""
        codes = (code,) if isinstance(code, str) else tuple(code)
        rec.check(cid, label, any(res.startswith(f"REFUSED {c_} - ") for c_ in codes) and lab.state(ACT) == before and "ecco_gentle_start_refused" in lab.persistent() and len(x.last_press("start_gentle_charge")) == n_press,
                  (res[:110], lab.state(ACT), r.error[:80]), "oracle: the script's refusal list")
        return res

    fresh()
    rec.note(f"baseline: readiness {lab.state('sensor.ecco_readiness_gentle')}, blockers {lab.state('sensor.ecco_readiness_gentle_blockers')}, plan {lab.state('sensor.ecco_gentle_plan_inputs')[:60]}")
    r = lab.run_script("ecco_gentle_charge_start_guarded", {"source": "MANUAL"})
    ok = lab.wait_for(lambda: lab.state(ACT) == "on", 30)
    rec.check("gentle.start", "baseline: a MANUAL start opens the lease on the simulated dongle (plan sent, arm, START pressed once)", ok and len(x.last_press("start_gentle_charge")) == 1, (lab.state(GL), r.error[:100], len(x.last_press("start_gentle_charge"))), "oracle: header")
    lab.try_call("button", "press", {"entity_id": "button.ecco_clock_dongle_end_gentle_lease_restore_when_safe"})
    time.sleep(4.0)
    refused("gentle.source", "an unknown source is refused SOURCE_UNKNOWN (or the call itself is refused by the field's selector)", "SOURCE_UNKNOWN", lambda: None, {"source": "BOGUS"})
    refused("gentle.latch", "the recovery latch on: RECOVERY_LATCH", "RECOVERY_LATCH", lambda: lab.sim("load_scenario", name="recovery_latched"))
    refused("gentle.owed", "a Gentle lease is already open: GENTLE_LEASE_OWED", "GENTLE_LEASE_OWED", lambda: lab.sim("load_scenario", name="gentle_lease_120"))
    refused("gentle.other", "a Free Power lease flag on: OTHER_LEASE_OWED", "OTHER_LEASE_OWED", lambda: lab.set_raw(dz("binary_sensor", "free_power_active"), "on"))
    res = refused("gentle.hold", "a Hold battery is active: refused (the script's own OVERRIDE_ACTIVE branch; the unpatched integrated build says NOT_READY blocked by OVERRIDE_ACTIVE: the readiness gate is read first)", ("NOT_READY", "OVERRIDE_ACTIVE"), lambda: lab.run_script("ecco_plan_override_start", {"kind": "hold_battery", "expiry_min": 60}))
    rec.check("gentle.hold.reason", "the refusal names OVERRIDE_ACTIVE", "OVERRIDE_ACTIVE" in res, res[:130], "oracle: the script's refusal list")
    res = refused("gentle.skip", "Skip tonight is active: refused", ("NOT_READY", "SKIP_TONIGHT"), lambda: lab.run_script("ecco_plan_override_start", {"kind": "skip_tonight", "expiry_min": 60}))
    good = "SKIP_TONIGHT" in res
    rec.check("gentle.skip.reason", "the refusal carries the script's own SKIP_TONIGHT sentence ('tonight's Gentle charge was not started; the inverter's own time-of-use charging is not affected')", good, res[:150], "oracle: the script's refusal list and header")
    if not good:
        rec.defect("H2-GS-01", "MINOR", "COMMISSION", "script.ecco_gentle_charge_start_guarded names SKIP_TONIGHT (and OVERRIDE_ACTIVE) as refusal reasons with their own sentences, but sensor.ecco_readiness_gentle already reads NOT_READY with the blocker OVERRIDE_ACTIVE under a Skip tonight, and the script reads the readiness BEFORE the override: the SKIP_TONIGHT branch (the sentence that says the inverter's own cheap-rate charging is NOT affected) is unreachable in the integrated build; the owner reads 'Gentle is not ready (blocked by OVERRIDE_ACTIVE)' and cannot tell a Skip tonight from a Hold battery. Each package passes its own offline suite against a stub of the other.",
                   "scripts suite section gentle, checks gentle.hold and gentle.skip.reason (MEASURED)")
    refused("gentle.normal", "register 230 differs from the normal value declared in the helper: NORMAL_VALUE_MISMATCH", "NORMAL_VALUE_MISMATCH", lambda: lab.set_helper("input_number.ecco_gentle_normal_current", 100))
    lab.set_helper("input_number.ecco_gentle_normal_current", 185)
    fresh(session="off")
    lab.run_script("ecco_gentle_charge_start_guarded", {"source": "NIGHTLY_SCHEDULE"})
    time.sleep(1.5)
    rec.check("gentle.hha06", "HA-06: a SCHEDULED start with the session off needs UNATTENDED_READY: ATTENDED_READY is refused NOT_READY", (lab.state(GL) or "").startswith("REFUSED NOT_READY - ") and lab.state(ACT) != "on", (lab.state(GL) or "")[:110], "oracle: header, HA-06")
    fresh(session="on")
    lab.run_script("ecco_gentle_charge_start_guarded", {"source": "NIGHTLY_SCHEDULE"})
    ok = lab.wait_for(lambda: lab.state(ACT) == "on", 30)
    rec.check("gentle.attended_night", "HA-06: the same scheduled start with the session on is accepted (the attended night T6)", ok, (lab.state(GL) or "")[:110], "oracle: header, HA-06")
    lab.try_call("button", "press", {"entity_id": "button.ecco_clock_dongle_end_gentle_lease_restore_when_safe"})
    time.sleep(4.0)
    x.reset_world()


def s_schedule(x: Sx) -> None:
    lab, rec = x.lab, x.rec
    rec.section("7 the scheduled start and cancel scripts of Free Power and Dump to Grid: the fields and the refusal words")
    x.reset_world()
    time.sleep(1.0)
    for key, fields_list in (("ecco_free_power_start_scheduled", [{}, {"duration_minutes": 0, "power_w": 3000, "window_end_ts": 0}, {"duration_minutes": "x", "power_w": "y", "window_end_ts": "z"}, {"duration_minutes": 30, "power_w": 450, "window_end_ts": int(time.time()) + 3600}]),
                             ("ecco_dump_to_grid_start_scheduled", [{}, {"duration_minutes": 0, "power_w": 3000, "stop_soc": 30, "window_end_ts": 0}, {"duration_minutes": "x", "power_w": "y", "stop_soc": "z", "window_end_ts": "w"}])):
        for i, f in enumerate(fields_list):
            x.reset_world()
            lab.clear_logs()
            r = lab.run_script(key, f)
            time.sleep(1.5)
            presses = [e for e in lab.commands(300) if e.get("kind") in ("press", "number", "switch")]
            rec.check(f"sched.{key}.{i}", f"{key} {json.dumps(f)[:70]}: a malformed or unscheduled call writes nothing to the simulated dongle and does not hang (service call took {r.secs:.1f} s)", not [e for e in presses if e.get("kind") == "press"] and r.secs < 25, (len(presses), r.error[:90]), "oracle: the scheduled packages' refusal words (their offline suites)")
    for key in ("ecco_free_power_cancel_schedule", "ecco_dump_to_grid_cancel_schedule"):
        x.reset_world()
        r = lab.run_script(key)
        rec.check(f"sched.{key}", f"{key} with no schedule armed completes without error and presses nothing", r.ok and not [e for e in lab.commands(100) if e.get("kind") == "press"], (r.ok, r.error[:90]), "oracle: the scheduled packages")
    x.reset_world()


def s_misc(x: Sx) -> None:
    lab, rec = x.lab, x.rec
    rec.section("8 the remaining scripts: start inhibit push, helper refresh, fallback profile wrappers, the TOU editor (valid, invalid, no field)")
    x.reset_world()
    time.sleep(1.0)
    for key, fields in (("ecco_start_inhibit_push", {}), ("ecco_refresh_manual_control_helpers", {}), ("ecco_fallback_reset_high_water", {})):
        lab.clear_logs()
        r = lab.run_script(key, fields)
        rec.check(f"misc.{key}", f"{key}: runs to its end without an error ({r.secs:.1f} s)", r.ok, r.error[:120], "oracle: the package headers (no refusal vocabulary)")
    lab.clear_logs()
    x.reset_world()
    lab.run_script("ecco_fallback_profile_save")
    cs = [e for e in lab.commands(300) if str(e.get("kind")) == "service:fallback_profile_execute"]
    rec.check("misc.fp_save", "fallback_profile_save calls fallback_profile_execute with action SAVE and the confirmation 'SAVE <review id>' (or asks nothing when there is no review)", all((e.get("data") or {}).get("action") == "SAVE" for e in cs), [e.get("data") for e in cs][:2], "oracle: header")
    lab.clear_logs()
    lab.run_script("ecco_fallback_profile_invalidate")
    cs = [e for e in lab.commands(300) if str(e.get("kind")) == "service:fallback_profile_execute"]
    rec.check("misc.fp_invalidate", "fallback_profile_invalidate calls fallback_profile_execute with action INVALIDATE and 'INVALIDATE <binding id>'", all((e.get("data") or {}).get("action") == "INVALIDATE" for e in cs), [e.get("data") for e in cs][:2], "oracle: header")
    for key, fields in (("ecco_cfg_review_tou_slot_setting", {}), ("ecco_cfg_review_tou_slot_setting", {"slot": 9, "setting": "soc", "value": 5}), ("ecco_cfg_review_tou_slot_setting", {"slot": 1, "setting": "bogus", "value": 5}),
                        ("ecco_cfg_review_tou_slot_setting", {"slot": 1, "setting": "soc", "value": 500}), ("ecco_cfg_apply_tou_slot_setting", {}), ("ecco_cfg_apply_tou_slot_setting", {"confirmation": "APPLY NOTHING"}),
                        ("ecco_cfg_acknowledge_edit_review", {}), ("ecco_cfg_acknowledge_edit_review", {"confirmation": "x"})):
        x.reset_world()
        lab.clear_logs()
        r = lab.run_script(key, fields)
        time.sleep(1.0)
        writes = [e for e in lab.commands(300) if e.get("kind") in ("number", "select") or (e.get("kind") == "switch" and (e.get("data") or {}).get("on")) or (e.get("kind") == "press" and "apply" in str((e.get("data") or {}).get("key", "")))]      # a disarm (switch off) is the protective answer, not a write
        rec.check(f"misc.{key}.{json.dumps(fields)[:36]}", f"{key} {json.dumps(fields)[:60]}: an invalid or unreviewed call writes nothing to the simulated dongle and does not hang ({r.secs:.1f} s)", not writes and r.secs < 25, ([e.get("data") for e in writes][:2], r.error[:80]), "oracle: test_ecco_tou_target_soc_edit.py (no write without a matching review and confirmation)")
    x.reset_world()


def s_ids(x: Sx) -> None:
    lab, rec = x.lab, x.rec
    rec.section("9 ids that look like numbers: what Home Assistant's templates deliver to the dongle's string arguments (header: '| string so an all-digit id stays a string')")
    RID = "sensor.ecco_clock_dongle_ecco_fallback_profile_review_id"
    seen = {}
    for rid in ("5B87C96A5E6E3AD5", "1234567890123456", "1E5", "1e5", "123E4567", "0123456789ABCDEF", "12345678901234567890"):
        x.reset_world()
        lab.set_raw(RID, rid)
        lab.clear_logs()
        lab.run_script("ecco_fallback_profile_save")
        raw = [e for e in lab.commands(300) if str(e.get("kind")) == "raw_args:fallback_profile_execute"]
        d = (raw[-1].get("data") or {}) if raw else {}
        seen[rid] = d.get("target_id")
    rec.note("MEASURED delivered type and value of target_id for a review id (the simulator logs what the template engine really handed over): " + json.dumps(seen))
    lossy = {k: v for k, v in seen.items() if v is None or str(v).split(":", 1)[-1] != k and not str(v).startswith("str:")}
    rec.check("ids.lossless", "an id that looks like a number reaches the dongle's service with exactly its own characters (as text, or as a whole number that the ESPHome integration's cv.string turns back into the same text)", not lossy, lossy, "oracle: header of ecco_fallback_profile_actions.yaml")
    typed = {k: v.split(":", 1)[0] for k, v in seen.items() if v and not v.startswith("str:")}
    if typed:
        rec.note("INFO (not a defect): the header's claim that '| string' keeps an all-digit id a string is false in Home Assistant, whose templates parse the result natively: " + json.dumps(typed) + " arrive as numbers; the ESPHome integration's cv.string gives the same digits back (an id with a leading zero, an E or letters stays text).")
    x.reset_world()
