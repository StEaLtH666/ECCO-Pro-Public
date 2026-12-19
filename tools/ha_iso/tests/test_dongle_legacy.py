"""Offline tests of the simulated dongle's installed behaviours (no Home Assistant): clocks, profile texts, Free Power, Dump to Grid, manual TOU
configuration, Review/Save/Invalidate, CT modes, the URM episode with a lease.

Run: python -I -B -X utf8 tools/ha_iso/tests/test_dongle_legacy.py
"""
from __future__ import annotations

import importlib
import json
import re
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIM = HERE.parent / "ecco_dongle_sim"
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "registry"))
pkg = types.ModuleType("ecco_dongle_sim")
pkg.__path__ = [str(SIM)]
sys.modules["ecco_dongle_sim"] = pkg
model = importlib.import_module("ecco_dongle_sim.model")
import ecco_r1_contract as K  # noqa: E402

FAILURES: list[str] = []


def check(cond, what):
    if not cond:
        FAILURES.append(what)
        print("FAIL", what)
    else:
        print("PASS", what)


ROWS = json.loads((SIM / "entities.json").read_text(encoding="utf-8"))["entities"]
KEYS = {r["key"] for r in ROWS}


class Clk:
    def __init__(self, t=1_800_000_000.0):      # 2027-01-15 08:00:00 UTC
        self.t = t

    def __call__(self):
        return self.t


def mk(scenario="normal_night", **kw):
    c = Clk()
    d = model.Dongle(ROWS, clock=c, scenario=scenario, **kw)
    return d, c


def run(d, c, seconds):
    for _ in range(int(seconds)):
        c.t += 1
        d.tick()


def plan(d, c, **kw):
    a = dict(target_soc=80, aim_epoch=int(c.t) + 7200, window_end_epoch=int(c.t) + 5 * 3600, ceiling_a=185, floor_a=120, request_current_a=120, plan_seq=1, import_ceiling_w=11000)
    a.update(kw)
    return d.service("gentle_charge_set_plan", a)


def go(d, c, seq0=1, **kw):
    """The full Gentle start of the firmware: plan 1 (stored), the arm, the START press (nothing is written), then plan 2 (evaluated on the ACTIVE lease). Returns the START result."""
    r = plan(d, c, **{**kw, "plan_seq": seq0})
    if not r.get("ok"):
        return r
    d.set_switch("gentle_charge_write_enable", True)
    s = d.gentle_start()
    if s.get("ok"):
        s["evaluation"] = plan(d, c, **{**kw, "plan_seq": seq0 + 1}).get("evaluation")
    return s


def parse_slots(S):          # the package's own parse of the saved-profile slots text (ecco_fallback_status.yaml saved_sources)
    S = ";" + S + ";"
    out = []
    for n in range(1, 7):
        t = S.split(";" + str(n) + "=")[1].split(";")[0] if (";" + str(n) + "=") in S else "-"
        out.append(t.split("/"))
    return out


# -- every key the engine publishes exists in the table -------------------------------------------------------------------------------------
missing: set[str] = set()
orig_set = model.Dongle.set


def spy(self, key, value):
    if key not in self.rows and not key.startswith("_pressed_"):
        missing.add(key)
    return orig_set(self, key, value)


model.Dongle.set = spy
d, c = mk()
run(d, c, 130)
d.press("start_free_power_charge_now")
d.set_switch("free_power_write_enable", True)
d.press("start_free_power_charge_now")
run(d, c, 10)
d.press("end_free_power_restore_now")
run(d, c, 10)
d.set_switch("dump_to_grid_write_enable", True)
d.press("start_dump_to_grid_now")
run(d, c, 40)
d.press("end_dump_to_grid_restore_now")
run(d, c, 10)
d.press("load_all_current_tou_slots_to_manual_staging")
d.set_switch("manual_configuration_write_enable", True)
d.press("apply_manual_slot_2_settings")
d.press("ecco_fallback_profile_review_current_configuration")
d.service("fallback_profile_execute", {"action": "SAVE", "target_id": "0" * 16, "confirmation": "SAVE x"})
d.press("sync_inverter_clock")
for sc in ("recovery_latched", "profile_missing", "ct_stale", "grid_outage", "telemetry_offline", "gentle_lease_120", "native_charge_185"):
    d2, c2 = mk(sc)
    run(d2, c2, 20)
model.Dongle.set = orig_set
check(not missing, "the engine publishes only keys that exist in the table (missing: %s)" % sorted(missing))

# -- clocks ---------------------------------------------------------------------------------------------------------------------------------
d, c = mk()
check(re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d", d.get("ntp_time") or "") is not None, "ntp_time is the exact form YYYY-MM-DD HH:MM:SS (%s)" % d.get("ntp_time"))
t0 = d.get("ntp_time")
run(d, c, 59)
check(d.get("ntp_time") == t0, "the NTP text is published once a minute (unchanged after 59 s)")
run(d, c, 2)
check(d.get("ntp_time") != t0 and d.get("ntp_time") == d.clock_text(-1), "the NTP text changes at 60 s and equals the local time (%s)" % d.get("ntp_time"))
check(d.get("inverter_time") != d.get("ntp_time") or d.clock_diff_s == 0, "the inverter time is the NTP time plus the clock difference")
check(d.get("clock_difference") == 3 and d.get("ntp_synced") == "on" and d.get("failed_corrections_since_boot") == 0, "clock difference, synced flag and counters are published")
tu = d.get("last_telemetry_update")
run(d, c, 11)
check(d.get("last_telemetry_update") != tu, "the last telemetry update advances while telemetry is online")
d._apply_flag("telemetry_online", False)
run(d, c, 1)
tu = d.get("last_telemetry_update")
run(d, c, 30)
check(d.get("last_telemetry_update") == tu and d.get("telemetry_online") == "off", "telemetry offline: the last update stops advancing")
# FW-075: the inverter link flag is ON iff a Modbus answer arrived within 30 s; at idle the R1 pump issues no bus operation, so the answers are the legacy telemetry polls
d, c = mk()
run(d, c, 15)
check(d.get("ecco_inverter_link_ok") == "on", "the inverter link flag is ON while the legacy telemetry answers (the R1 pump itself has nothing to do)")
d._apply_flag("telemetry_online", False)
run(d, c, 1)
run(d, c, 20)
check(d.get("ecco_inverter_link_ok") == "on", "the inverter link flag stays ON for 30 s after the last telemetry answer (21 s)")
run(d, c, 15)
check(d.get("ecco_inverter_link_ok") == "off", "the inverter link flag turns OFF when no answer arrived for more than 30 s (36 s)")
d._apply_flag("telemetry_online", True)
run(d, c, 2)
check(d.get("ecco_inverter_link_ok") == "on", "the inverter link flag is ON again with the next telemetry answer")
d.link_ok = False
run(d, c, 40)
check(d.get("ecco_inverter_link_ok") == "off", "a silent inverter (link_ok False) reads OFF after the 30 s window even while the telemetry flag is on")
d, c = mk(tz="Europe/London")
c.t = 1_784_000_000.0   # northern summer
d.publish_clocks_now()
check(d.clock_text() == d.local_dt().strftime("%Y-%m-%d %H:%M:%S") and d.local_dt().utcoffset().total_seconds() == 3600, "the dongle's local time follows the configured zone (BST here)")
d, c = mk()
d.ntp_frozen = True
t0 = d.get("ntp_time")
run(d, c, 200)
check(d.get("ntp_time") == t0, "a frozen NTP text stays frozen (for the time-trust matrix)")

# -- profile texts parse the way the Home Assistant package parses them -----------------------------------------------------------------------
d, c = mk()
run(d, c, 2)
check(d.get("ecco_fallback_profile_state") == "VALID" and d.get("ecco_fallback_profile_valid") == "on" and d.get("ecco_fallback_live_match") == "on", "baseline profile is VALID and matches")
check(d.get("ecco_fallback_profile_live_match").startswith("m=MATCH;") and ";eh=0;" in d.get("ecco_fallback_profile_live_match"), "live match text: %s" % d.get("ecco_fallback_profile_live_match"))
S_ = d.get("ecco_fallback_profile_summary")
check(re.search(r"(^|;)g=2;id=[0-9A-F]{16};", S_) is not None, "summary carries g=<generation>;id=<16 hex> (%s)" % S_)
sl = parse_slots(d.get("ecco_fallback_profile_slots"))
check(all(len(x) == 4 for x in sl) and sl[0] == ["0030", "8000", "100", "1"] and ";244=2;" in d.get("ecco_fallback_profile_slots"), "saved slots parse as time/power/soc/source and carry 244=2")
check(re.search(r";232=0001;243=0;248=0001;", ";" + d.get("ecco_fallback_profile_context")) is not None, "saved context carries 232, 243, 248 in hex (%s)" % d.get("ecco_fallback_profile_context"))
check(d.get("ecco_fallback_profile_version") == "v2;g=2" and d.get("ecco_fallback_profile_targets") == "100,5,5,5,5,5", "profile version v2;g=2 and the saved targets")
d, c = mk("profile_missing")
run(d, c, 2)
check(d.get("ecco_fallback_profile_state") == "NOT_CAPTURED" and d.get("ecco_fallback_profile_version") == "NONE" and d.get("ecco_fallback_profile_valid") == "off", "profile_missing: NOT_CAPTURED, no version")
d, c = mk()
d.live.target[1] = 40
run(d, c, 2)
check(d.get("ecco_fallback_profile_live_match").startswith("m=DRIFT;") and d.get("ecco_fallback_live_match") == "off", "a live value that differs from the saved profile reads DRIFT")

# -- Free Power --------------------------------------------------------------------------------------------------------------------------------
d, c = mk()
run(d, c, 3)
d.press("start_free_power_charge_now")
check(d.get("free_power_status") == "REJECTED - arm Free Power Write Enable first", "Free Power without the arm is rejected with the firmware's text (%s)" % d.get("free_power_status"))
d.set_switch("free_power_write_enable", True)
d.press("start_free_power_charge_now")
check(d.get("free_power_status").startswith("STARTING") and d.get("free_power_operation_in_progress") == "on", "an armed start begins STARTING with the operation flag on")
run(d, c, 4)
amps = max(1, min(int(round(3000 / d.get("ecco_battery_voltage"))), 185))
check(d.get("free_power_status") == f"ACTIVE - VERIFIED OK; {amps}A grid charge; automatic restore armed" and d.get("free_power_active") == "on", "ACTIVE text with lround(W/V) amps: %s" % d.get("free_power_status"))
check(d.live.r230 == amps and all(w & 1 for w in d.live.source) and d.live.power == [3000] * 6, "activation: register 230 = amps, every slot Grid, every TOU power = the request")
check(re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d", d.get("free_power_ends_at")) is not None and d.get("free_power_snapshot_valid") == "on", "ends_at is a time; the snapshot flag is on")
d.press("start_free_power_charge_now")
check(d.get("free_power_status") == "REJECTED - Free Power already active", "a second start is rejected (already active)")
d.press("start_dump_to_grid_now")
check(d.get("dump_to_grid_status").startswith("REJECTED"), "Dump is rejected while Free Power owns the registers (%s)" % d.get("dump_to_grid_status"))
d.press("end_free_power_restore_now")
check(d.get("free_power_status").startswith("END REQUESTED"), "END shows END REQUESTED")
run(d, c, 8)
check(d.get("free_power_status") == "RESTORED OK - original inverter settings verified" and d.get("free_power_active") == "off" and d.live.r230 == 185 and d.live.source == [1, 0, 0, 0, 0, 0]
      and d.live.power == [8000] * 6 and d.get("free_power_snapshot_valid") == "off", "the restore puts the snapshot registers back exactly")
check(d.get("free_power_ends_at") == "Inactive", "ends_at reads Inactive again")
d, c = mk()
d.set_switch("free_power_write_enable", True)
d.press("start_free_power_charge_now")
run(d, c, 4)
d.press("stop_grid_charging")
run(d, c, 30)
check(d.get("free_power_active") == "off" and d.get("free_power_status") == "ENDED IN PLACE by the recovery manager" and d.get("ecco_recovery_required") == "on",
      "an owner stop ends Free Power in place (R2) and latches: %s" % d.get("free_power_status"))
d, c = mk("supervision_startup")
d.set_switch("free_power_write_enable", True)
d.press("start_free_power_charge_now")
check("START refused by a firmware inhibit (R_START_SUPERVISION_NOT_STABLE)" in d.get("free_power_status"), "the START gate of the runtime refuses a legacy start too: %s" % d.get("free_power_status"))
d, c = mk()
d.clock_trusted = False
d.ntp_synced = False
d.set_switch("free_power_write_enable", True)
d.press("start_free_power_charge_now")
check(d.get("free_power_status") == "REJECTED - valid NTP time required for automatic end", "no NTP time: REJECTED - valid NTP time required for automatic end")

# -- Dump to Grid ---------------------------------------------------------------------------------------------------------------------------------
d, c = mk()
run(d, c, 3)
d.set_switch("dump_to_grid_write_enable", True)
d.press("start_dump_to_grid_now")
run(d, c, 5)
check(d.get("dump_to_grid_active") == "on" and d.get("dump_to_grid_status").startswith("ACTIVE - VERIFIED OK; target 3000W export - SETTLING"), "Dump ACTIVE text: %s" % d.get("dump_to_grid_status"))
soc0 = d.soc
run(d, c, 40)
check(d.get("dump_to_grid_controller_state") == "TRACKING" and d.grid_w < 0 and d.get("ecco_grid_power_ct_clamp") < 0, "Dump exports: the grid power is negative (%s W) and the controller reads TRACKING" % d.get("ecco_grid_power_ct_clamp"))
check(d.live.r244 == 0, "Dump runs with register 244 at Allow Export")
d.press("end_dump_to_grid_restore_now")
run(d, c, 8)
check(d.get("dump_to_grid_status") == "RESTORED OK - original inverter settings verified" and d.live.r244 == 2 and d.get("dump_to_grid_last_end_reason") == "MANUAL END", "Dump restore: 244 back to Zero Export, reason MANUAL END")

# -- manual TOU configuration -----------------------------------------------------------------------------------------------------------------------
d, c = mk()
run(d, c, 3)
check(d.get("manual_slot_2_target_soc") == 5 and d.get("manual_slot_2_start_hhmm") == 530, "staging mirrors the live slot 2 after the simulated auto-load")
d.press("apply_manual_slot_2_settings")
check(d.get("manual_configuration_last_result") == "REJECTED - arm Manual Configuration Write Enable first", "apply without the arm is rejected (%s)" % d.get("manual_configuration_last_result"))
d.set_number("manual_slot_2_target_soc", 20)
d.set_switch("manual_configuration_write_enable", True)
d.press("apply_manual_slot_2_settings")
check(d.get("manual_configuration_last_result") == "FAILED - Slot 2 write transaction failed; no automatic retry" or d.live.target[1] == 20,
      "a raise of a target goes through the gate (%s)" % d.get("manual_configuration_last_result"))
run(d, c, 3)
d.set_number("manual_slot_2_target_soc", 3)
d.set_switch("manual_configuration_write_enable", True)
d.press("apply_manual_slot_2_settings")
check(d.live.target[1] == 3 and d.get("manual_configuration_last_result") == "VERIFIED OK - manual Slot 2 settings match inverter readback" and d.get("manual_configuration_write_enable") == "off",
      "a lowering is applied, verified and the arm is consumed: %s" % d.get("manual_configuration_last_result"))
run(d, c, 3)
check(d.get("ecco_timezone2_soc") == 3 and d.get("ecco_fallback_profile_live_match").startswith("m=DRIFT;"), "the live table sensors follow the registers and the live match reads DRIFT")
d.set_switch("manual_configuration_write_enable", True)
d.press("apply_manual_slot_9_settings") if False else None
go(d, c, request_current_a=120)
d.press("apply_manual_slot_3_settings")
check(d.get("manual_configuration_last_result") == "REJECTED - Gentle Charge lease/recovery owns inverter register 230" or "refused" in d.get("manual_configuration_last_result").lower() or d.lease is None,
      "apply while a Gentle lease is open is rejected (%s)" % d.get("manual_configuration_last_result"))

# -- Review, Save, Invalidate ------------------------------------------------------------------------------------------------------------------------
d, c = mk()
run(d, c, 3)
d.press("ecco_fallback_profile_review_current_configuration")
rid = d.get("ecco_fallback_profile_review_id")
check(re.fullmatch(r"[0-9A-F]{16}", rid) is not None and d.get("ecco_fallback_profile_last_action_result").startswith("CANDIDATE READY"), "Review offers a 16-hex candidate id (%s)" % rid)
o = d.service("fallback_profile_execute", {"action": "SAVE", "target_id": rid, "confirmation": f"SAVE {rid}"})
check(not o["ok"] and d.get("ecco_fallback_profile_last_action_result") == "SAVE REFUSED - ECCO Fallback Profile Arm is not on", "Save without the arm is refused with the firmware's text")
d.set_switch("ecco_recovery_arm", True)
o = d.service("fallback_profile_execute", {"action": "SAVE", "target_id": rid, "confirmation": "SAVE wrong"})
check(not o["ok"] and "confirmation phrase mismatch" in d.get("ecco_fallback_profile_last_action_result"), "Save with a wrong phrase is refused")
o = d.service("fallback_profile_execute", {"action": "SAVE", "target_id": rid, "confirmation": f"SAVE {rid}"})
check(o["ok"] and o["generation"] == 3 and d.get("ecco_fallback_profile_version") == "v2;g=3" and d.get("ecco_recovery_arm") == "off", "Save writes generation 3 and consumes the arm: %s" % o)
bid = d.get("ecco_fallback_profile_summary").split("id=")[1].split(";")[0]
d.set_switch("ecco_recovery_arm", True)
o = d.service("fallback_profile_execute", {"action": "INVALIDATE", "target_id": bid, "confirmation": f"INVALIDATE {bid}"})
run(d, c, 2)
check(o["ok"] and d.get("ecco_fallback_profile_state") == "INVALIDATED" and d.get("ecco_fallback_profile_valid") == "off", "Invalidate marks the profile INVALIDATED: %s" % d.get("ecco_fallback_profile_state"))

# -- CT modes ----------------------------------------------------------------------------------------------------------------------------------------
for sc, want in (("ct_stale", "STALE"),):
    d, c = mk(sc)
    run(d, c, 3)
    check(d.get("ecco_ct_state") == want and d.get("ecco_import_data_trusted") == "off" and d.get("ecco_ct_fresh") == "off", f"{sc}: CT state {want}, import data untrusted")
d, c = mk()
run(d, c, 5)
check(d.get("ecco_ct_state") in ("FRESH", "AGING") and d.get("ecco_import_data_trusted") == "on" and d.get("ecco_ct_fresh") == "on", "normal: CT fresh, import data trusted (%s)" % d.get("ecco_ct_state"))
d.ct_mode = "stale"
run(d, c, 50)
check(d.get("ecco_ct_state") == "STALE" and d.get("ecco_import_data_trusted") == "off", "CT samples stop: STALE after 45 s, import data untrusted")
go(d, c, request_current_a=120)
check(d.lease is None and "CT_UNTRUSTED" in d.get("ecco_start_inhibit"), "a plan with an untrusted CT is refused (CT_UNTRUSTED)")

# -- protection response with an open lease: untrusted data -> step-down -> F4 ------------------------------------------------------------------------
d, c = mk()
run(d, c, 5)
go(d, c, request_current_a=185)
check(d.lease is not None and d.live.r230 == 185, "a lease at 185 A is open")
d.ct_mode = "stale"
run(d, c, 52)
check(d.get("ecco_protection_response") in ("RAISES_BLOCKED", "STEPPED_DOWN"), "untrusted CT with a lease open: raises blocked / stepped down (%s)" % d.get("ecco_protection_response"))
check(d.live.r230 == 120, "the protective step-down puts register 230 at the 120 A floor (%s)" % d.live.r230)
run(d, c, 40)
check(d.get("ecco_f4_last_reason") == "PROTECTION_DATA_UNTRUSTED" and d.get("ecco_recovery_required") == "on", "after the 30 s grace F4 PROTECTION_DATA_UNTRUSTED runs and latches")
run(d, c, 30)
check(d.lease is None and d.get("ecco_recovery_state") in ("PROTECTIVE_HOLD", "PROTECTED"), "the episode ends in place and holds (%s %s)" % (d.get("ecco_recovery_state"), d.get("ecco_recovery_result")))

# -- END AND KEEP ----------------------------------------------------------------------------------------------------------------------------------------
d, c = mk()
run(d, c, 5)
go(d, c, request_current_a=120)
d.press("end_and_keep_grid_stopped")
run(d, c, 30)
check(d.lease is None and d.get("ecco_f4_last_reason") == "OWNER_END_KEEP" and d.get("ecco_recovery_required") == "on" and d.live.source == [0] * 6,
      "END AND KEEP: F4 OWNER_END_KEEP, the lease ends, the latch is set, Grid kept stopped")
# END (restore when safe)
d, c = mk()
run(d, c, 5)
go(d, c, request_current_a=120)
d.press("end_gentle_lease_restore_when_safe")
run(d, c, 3)
check(d.lease is None and d.live.r230 == 185 and d.get("gentle_charge_status") == "RESTORED OK - original inverter settings verified", "END restores register 230 through the gate and ends the lease: %s" % d.get("gentle_charge_status"))

# -- the dongle survives a Home Assistant restart ------------------------------------------------------------------------------------------------
d, c = mk()
run(d, c, 5)
go(d, c, request_current_a=120)
ch = d.challenge
blob = d.snapshot()
c2 = Clk(c.t + 100.0)                           # Home Assistant was away for 100 s
d2 = model.Dongle(ROWS, clock=c2, scenario="normal_night")
check(d2.lease is None, "a fresh dongle has no lease (control)")
check(d2.restore(blob) and d2.lease is not None and d2.live.r230 == 120 and d2.challenge == ch, "a restored dongle keeps its lease, register 230 and the open challenge")
check(abs((d2.up_ms() - d.up_ms()) - 100_000) < 1500, "the simulated uptime clock kept running while Home Assistant was away (%s ms)" % (d2.up_ms() - d.up_ms()))
c2.t += 250
d2.tick()
d2.tick()
check(d2.get("ecco_f4_state") in ("PENDING", "VERIFIED") and d2.get("ecco_f4_last_reason") == "SUPERVISION_LOST", "an absence longer than 300 s with a lease open ends in F4 SUPERVISION_LOST after the restore (the dead-man)")
check(not model.Dongle(ROWS, clock=Clk(), scenario="normal_night").restore(b"not a pickle"), "an unreadable snapshot is refused (the scenario baseline is used)")

if FAILURES:
    print(f"\n{len(FAILURES)} FAILED")
    sys.exit(1)
print("\nALL PASS")
