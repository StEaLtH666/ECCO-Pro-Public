"""Live self-test of the dongle simulator against a RUNNING isolated instance built with --sim (real Home Assistant, simulated dongle).

selftest(ha, table_path) -> list of (ok, text). Evidence class: SIMULATED. Sets the instance's scenario back to normal_night at the end.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from .client import HaError


def selftest(ha, table_path: str, fast: bool = False) -> list[tuple[bool, str]]:
    res: list[tuple[bool, str]] = []

    def ok(cond, text):
        res.append((bool(cond), text))
        print(("PASS " if cond else "FAIL ") + text)

    table = json.loads(Path(table_path).read_text(encoding="utf-8"))["entities"]
    reg = {r["entity_id"]: r for r in ha.entity_registry()}
    states = {s["entity_id"]: s for s in ha.states()}
    miss = [r["entity_id"] for r in table if r["entity_id"] not in reg]
    ok(not miss, f"every one of the {len(table)} dongle entities has a registry entry with its exact entity id (missing {miss[:3]})")
    ok(all(reg[r["entity_id"]].get("platform") == "ecco_dongle_sim" for r in table if r["entity_id"] in reg), "the registry entries belong to the simulator platform")
    dis = [r["entity_id"] for r in table if r.get("disabled")]
    nostate = [r["entity_id"] for r in table if not r.get("disabled") and r["entity_id"] not in states]
    ok(not nostate, f"every enabled dongle entity has a state ({len(nostate)} without: {nostate[:3]}); {len(dis)} are disabled by default as in the firmware")
    devs = [d for d in ha.device_registry() if any(i[0] == "ecco_dongle_sim" for i in d.get("identifiers", []))]
    ok(len(devs) == 1 and devs[0].get("name") == "ECCO Clock Dongle", "one device named ECCO Clock Dongle holds the entities")
    # classes carried through to Home Assistant
    probe = {"sensor.ecco_clock_dongle_ecco_battery_soc": "battery", "sensor.ecco_clock_dongle_ecco_pv_power": "power"}
    for eid, dc in probe.items():
        a = (states.get(eid) or {}).get("attributes", {})
        ok(a.get("device_class") == dc and a.get("unit_of_measurement"), f"{eid} carries device class {dc} and a unit ({a.get('unit_of_measurement')})")
    # services
    desc = ha.call("ecco_dongle_sim", "describe", {}, response=True)
    ok(desc["service_response"]["entities"] == len(table) and len(desc["service_response"]["scenarios"]) >= 10, "describe lists the scenarios and the entity count")
    pb = desc["service_response"].get("port_basis") or {}
    ok(bool(pb.get("commit")) and bool(desc["service_response"].get("entities_source")), "describe names the port basis commit (%s) and where the entity list came from (%s)" % (str(pb.get("commit"))[:8], (desc["service_response"].get("entities_source") or {}).get("from")))
    ha.call("ecco_dongle_sim", "load_scenario", {"name": "normal_night"})
    ha.call("ecco_dongle_sim", "clear_logs", {})
    try:
        ha.call("esphome", "ecco_clock_dongle_set_start_inhibit", {"kind": "SKIP_TONIGHT", "until_epoch": 0, "extra": 1})
        ok(False, "an extra argument to an API action is rejected like the real ESPHome integration")
    except HaError as e:
        ok("extra" in str(e) or "400" in str(e), "an extra argument to an API action is rejected like the real ESPHome integration")
    try:
        ha.call("esphome", "ecco_clock_dongle_set_start_inhibit", {"kind": "SKIP_TONIGHT"})
        ok(False, "a missing argument to an API action is rejected")
    except HaError:
        ok(True, "a missing argument to an API action is rejected")
    try:
        ha.call("esphome", "ecco_clock_dongle_set_start_inhibit", {"kind": "SKIP_TONIGHT", "until_epoch": "12.5"})
        ok(False, "a non-integer string for an int argument is rejected")
    except HaError:
        ok(True, "a non-integer string for an int argument is rejected")
    # F4 through the real button entity
    ha.call("button", "press", {"entity_id": "button.ecco_clock_dongle_stop_grid_charging"})
    t0 = time.time()
    while time.time() - t0 < 25:
        s = ha.state("sensor.ecco_clock_dongle_ecco_f4_state")
        if s and s["state"] == "VERIFIED":
            break
        time.sleep(1)
    ok(s and s["state"] == "VERIFIED", "STOP GRID CHARGING (button entity) drives F4 to VERIFIED in %.0f s" % (time.time() - t0))
    ok(ha.state("binary_sensor.ecco_clock_dongle_ecco_recovery_required")["state"] == "on", "the recovery latch entity is on after the emergency stop")
    log = ha.call("ecco_dongle_sim", "command_log", {"last": 20}, response=True)["service_response"]["log"]
    ok(any(x["kind"] == "press" and x["label"] == "DOCUMENTED" for x in log), "the command log records the press with its label")
    # unavailable / unknown / stale conditions
    ha.call("ecco_dongle_sim", "load_scenario", {"name": "normal_night"})
    time.sleep(2)
    eid = "sensor.ecco_clock_dongle_ecco_battery_soc"
    for cond, want in (("unavailable", "unavailable"), ("unknown", "unknown"), ("ok", None)):
        ha.call("ecco_dongle_sim", "set_condition", {"keys": [eid], "condition": cond})
        time.sleep(1.5)
        st = ha.state(eid)["state"]
        ok((st == want) if want else (st not in ("unavailable", "unknown")), f"condition {cond} on {eid} reads {st}")
    ha.call("ecco_dongle_sim", "set_condition", {"keys": [eid], "condition": "stale", "stale_age_s": 7200})
    time.sleep(1.5)
    age = ha.template("{{ (now() - states.sensor.ecco_clock_dongle_ecco_battery_soc.last_updated).total_seconds() | int }}")
    ok(int(age) >= 7000, f"a stale entity keeps an old last_updated ({age} s)")
    ha.call("ecco_dongle_sim", "set_condition", {"keys": [eid], "condition": "ok"})
    # notify capture
    ha.call("notify", "mobile_app_owner_phone", {"message": "selftest", "title": "T", "data": {"ttl": 0}})
    n = ha.call("ecco_dongle_sim", "notify_log", {"last": 5}, response=True)["service_response"]["calls"]
    ok(n and n[-1]["message"] == "selftest" and n[-1]["data"] == {"ttl": 0}, "the notify capture records the call with its data")
    ha.call("ecco_dongle_sim", "load_scenario", {"name": "normal_night"})
    return res


def _wait(ha, cond, timeout: float, step: float = 1.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        v = cond()
        if v:
            return v
        time.sleep(step)
    return cond()


def selftest_deep(ha) -> list[tuple[bool, str]]:
    """The second live self-test: what the installed packages and the dashboards see of the simulator's behaviours, through REAL entities and services of a running
    instance (SIMULATED engine and dongle). Starts from the scenario normal_night, leaves the instance in it. Takes about 3 minutes."""
    res: list[tuple[bool, str]] = []

    def ok(cond, text):
        res.append((bool(cond), text))
        print(("PASS " if cond else "FAIL ") + text)

    def st(eid):
        s = ha.state(eid)
        return s["state"] if s else None

    ha.call("ecco_dongle_sim", "load_scenario", {"name": "normal_night"})
    ha.call("ecco_dongle_sim", "publish_clocks", {})
    time.sleep(12)
    ha.call("ecco_dongle_sim", "publish_clocks", {})
    got = _wait(ha, lambda: st("sensor.ecco_time_trust") == "TRUSTED", 40)
    ok(got, "the package's own time-trust rule reads TRUSTED from the simulator's clock texts (%s)" % st("sensor.ecco_time_trust"))
    ok(st("binary_sensor.ecco_time_trusted_for_leases") == "on" and st("binary_sensor.ecco_time_trusted_for_ha_schedules") == "on", "the lease and schedule time gates are ON")
    ok(st("sensor.ecco_fallback_status") == "Ready" and st("sensor.ecco_fallback_status_code") == "match", "the fallback status package parses the simulator's profile texts: Ready / match (%s / %s)" % (st("sensor.ecco_fallback_status"), st("sensor.ecco_fallback_status_code")))
    ok(st("binary_sensor.ecco_charge_start_allowed") == "on", "binary_sensor.ecco_charge_start_allowed reads ON on the healthy baseline (the gate has a permissive state to test)")
    ok(st("sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_rate") not in (None, "unavailable", "unknown") and st("sensor.solcast_pv_forecast_forecast_today") not in (None, "unavailable"),
       "the external-input stubs provide the tariff and forecast entities the packages read")
    # Free Power through the real entities
    ha.call("switch", "turn_on", {"entity_id": "switch.ecco_clock_dongle_free_power_write_enable"})
    ha.call("button", "press", {"entity_id": "button.ecco_clock_dongle_start_free_power_charge_now"})
    got = _wait(ha, lambda: (st("sensor.ecco_clock_dongle_free_power_status") or "").startswith("ACTIVE - VERIFIED OK"), 20)
    ok(got and st("binary_sensor.ecco_clock_dongle_free_power_active") == "on", "Free Power start through the button entity reaches ACTIVE - VERIFIED OK (%s)" % st("sensor.ecco_clock_dongle_free_power_status"))
    got = _wait(ha, lambda: st("sensor.ecco_charge_control_state") == "RUNNING", 20)
    ok(got and st("sensor.ecco_control_owner") != "NONE", "the control-state package reads the active Free Power lease as RUNNING (%s, owner %s)" % (st("sensor.ecco_charge_control_state"), st("sensor.ecco_control_owner")))
    ha.call("button", "press", {"entity_id": "button.ecco_clock_dongle_end_free_power_restore_now"})
    got = _wait(ha, lambda: (st("sensor.ecco_clock_dongle_free_power_status") or "").startswith("RESTORED OK"), 25)
    ok(got and st("binary_sensor.ecco_clock_dongle_free_power_active") == "off", "Free Power END restores and the active flag drops (%s)" % st("sensor.ecco_clock_dongle_free_power_status"))
    # the Gentle guarded start script of the package end to end (needs the permissive owner profile: profiles.py)
    if st("sensor.ecco_readiness_gentle") in ("ATTENDED_READY", "UNATTENDED_READY"):
        try:
            ha.call("script", "ecco_gentle_charge_start_guarded", {"source": "MANUAL"})
        except Exception as e:  # noqa: BLE001
            print("note: the guarded Gentle script call ended with", type(e).__name__)
        got = _wait(ha, lambda: st("binary_sensor.ecco_clock_dongle_gentle_charge_active") == "on", 60)
        ok(got and st("sensor.ecco_clock_dongle_ecco_deadman_remaining_s") not in (None, "unknown"), "script.ecco_gentle_charge_start_guarded opens a lease on the simulated dongle through the plan hand-over and the START press (dead-man armed: %s s)" % st("sensor.ecco_clock_dongle_ecco_deadman_remaining_s"))
        ha.call("button", "press", {"entity_id": "button.ecco_clock_dongle_end_gentle_lease_restore_when_safe"})
        got = _wait(ha, lambda: st("binary_sensor.ecco_clock_dongle_gentle_charge_active") == "off", 40)
        ok(got, "END (restore when safe) ends the Gentle lease through the gate (status: %s)" % st("sensor.ecco_clock_dongle_gentle_charge_status"))
        ha.call("ecco_dongle_sim", "load_scenario", {"name": "normal_night"})
        time.sleep(4)
    else:
        print("note: the Gentle guarded script was not exercised (readiness %s: apply `profile` first)" % st("sensor.ecco_readiness_gentle"))
    # an owner stop and the recovery family
    ha.call("button", "press", {"entity_id": "button.ecco_clock_dongle_stop_grid_charging"})
    got = _wait(ha, lambda: st("sensor.ecco_clock_dongle_ecco_recovery_step") == "held until the owner acts", 40)
    ok(got and st("sensor.ecco_clock_dongle_ecco_f4_state") == "VERIFIED" and st("binary_sensor.ecco_recovery_latch") == "on",
       "STOP GRID CHARGING: F4 VERIFIED, the URM holds, the package latch reads ON (%s)" % st("sensor.ecco_clock_dongle_ecco_recovery_result"))
    ok(st("binary_sensor.ecco_charge_start_allowed") == "off", "binary_sensor.ecco_charge_start_allowed closes while the latch is set / leases are owed")
    try:
        ha.call("esphome", "ecco_clock_dongle_recovery_execute", {"action": "REACTIVATE", "target_id": "x", "confirmation": "nope"})
    except Exception:  # noqa: BLE001
        pass
    ack = st("sensor.ecco_clock_dongle_ecco_request_ack") or ""
    ok("feat=RECOVERY;res=REFUSED;rc=BAD_CONFIRMATION" in ack, "a refused recovery action is published in the request acknowledgement (%s)" % ack)
    ha.call("ecco_dongle_sim", "load_scenario", {"name": "normal_night"})
    time.sleep(3)
    ok(st("sensor.ecco_clock_dongle_ecco_recovery_state") == "NONE", "load_scenario resets the whole machine")
    return res
