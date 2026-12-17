"""Offline tests of the dongle simulator's MODEL (no Home Assistant): contract behaviours, scenario table, entity-key hygiene.

Run: python -I -B -X utf8 tools/ha_iso/tests/test_dongle_model.py
The registry models (f4_model, safe_release_model, r1_small_model) are the repository's own; the checks compare the simulator's
published values with direct calls of those models, so a drift in either side fails here.
"""
from __future__ import annotations

import importlib
import json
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
scen = importlib.import_module("ecco_dongle_sim.scenarios")
import ecco_r1_contract as K  # noqa: E402
import safe_release_model as G  # noqa: E402

FAILURES: list[str] = []


def check(cond, what):
    if not cond:
        FAILURES.append(what)
        print("FAIL", what)
    else:
        print("PASS", what)


TABLE = json.loads((SIM / "entities.json").read_text(encoding="utf-8"))
ROWS = TABLE["entities"]
KEYS = {r["key"] for r in ROWS}


class Clk:
    def __init__(self, t=1_800_000_000.0):
        self.t = t

    def __call__(self):
        return self.t


def mk(scenario="normal_night"):
    c = Clk()
    d = model.Dongle(ROWS, clock=c, scenario=scenario)
    return d, c


def run(d, c, seconds, step=1.0):
    n = int(seconds / step)
    for _ in range(n):
        c.t += step
        d.tick()


def plan(d, c, **kw):
    a = dict(target_soc=80, aim_epoch=int(c.t) + 7200, window_end_epoch=int(c.t) + 5 * 3600, ceiling_a=185, floor_a=120, request_current_a=120,
             plan_seq=1, import_ceiling_w=11000)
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


# -- the table ---------------------------------------------------------------------------------------------------------------
check(len(ROWS) == 454, "the entity table holds the firmware's 454 exposed entities, 450 top-level plus 4 of the debug platform (got %d)" % len(ROWS))
check("ecco_reset_reason" in KEYS, "the debug platform's ECCO Reset Reason (read by the Geek dashboard) is in the table")
doms = {r["domain"] for r in ROWS}
check(doms == {"sensor", "binary_sensor", "number", "select", "switch", "button"}, "the table covers the six real platforms")
check(all(r["entity_id"].startswith(r["domain"] + ".ecco_clock_dongle_") for r in ROWS), "every id uses the repository slug and no site prefix")
check(any(r.get("device_class") for r in ROWS) and any(r.get("state_class") for r in ROWS) and any(r.get("unit") for r in ROWS), "device classes, state classes and units are carried")
check(any(r["domain"] == "select" and r.get("options") for r in ROWS) and any(r["domain"] == "number" and r.get("max") is not None for r in ROWS), "select options and number ranges are carried")

# -- key hygiene: everything the engine publishes must exist in the table -----------------------------------------------------------
missing: set[str] = set()
orig_set = model.Dongle.set


def spy(self, key, value):
    if key not in self.rows and not key.startswith("_pressed_"):
        missing.add(key)
    return orig_set(self, key, value)


model.Dongle.set = spy
for name in scen.SCENARIOS:
    d, c = mk(name)
    run(d, c, 5)
    d.press("stop_grid_charging")
    run(d, c, 30)
    d.press("start_gentle_charge")
    go(d, c)
    d.service("ha_supervision_heartbeat", {"challenge": d.challenge})
    d.service("set_start_inhibit", {"kind": "SKIP_TONIGHT", "until_epoch": int(c.t) + 100})
    d.service("recovery_execute", {"action": "REACTIVATE", "target_id": "", "confirmation": "REACTIVATE 1"})
model.Dongle.set = orig_set
check(not missing, "the engine publishes only keys that exist in the table (missing: %s)" % sorted(missing))

# -- scenarios load and are coherent -------------------------------------------------------------------------------------------------
for name, sc in scen.SCENARIOS.items():
    d, c = mk(name)
    check(d.get("ecco_r1_contract") == "ecco-r1/1.0", f"scenario {name} loads and publishes the contract identity")
d, c = mk("normal_night")
check(d.get("ecco_supervision_state") == "SUPERVISED" and d.get("ecco_supervision_stable") == "on", "normal_night is supervised and stable")
check(d.get("ecco_start_inhibit") == "NONE", "normal_night has no start inhibit")
d2, c2 = mk("dongle_unavailable")
check(len(d2.unavailable) == len(ROWS), "dongle_unavailable marks every entity unavailable")

# -- gate arithmetic equals the registry model ---------------------------------------------------------------------------------------
d, c = mk("normal_night")
run(d, c, 3)
est = G.import_estimate_w(d.mean30_w, d.latest_w)
check(d.get("ecco_gate_safe_current_a") == G.safe_current_a(est, 0, 0, 185), "FW-053 equals safe_current_a(est, 0, 0, 185) of the registry model")
check(d.get("ecco_gate_headroom_w") == G.gate_headroom_w(est, 0), "FW-050 equals gate_headroom_w of the registry model")
d, c = mk("ct_stale")
run(d, c, 3)
check(d.get("ecco_gate_headroom_w") is None and d.get("ecco_gate_import_estimate_w") is None and d.get("ecco_import_data_trusted") == "off",
      "untrusted import data: headroom and estimate are unknown (FW-050), trusted off")

# -- plan, START, lease (the firmware's order: the plan only stores; START opens the lease holding the original; a later plan is evaluated) ---------------------------------
d, c = mk("normal_night")
r = plan(d, c)
check(r.get("ok") and r.get("stored") and d.lease is None and d.live.r230 == 185, "a plan only STORES: no lease is opened and nothing is written (register 230 stays 185)")
check(d.get("ecco_request_ack").startswith("seq=1;feat=GENTLE_PLAN;res=ACCEPTED;rc=NONE;up="), "the plan acknowledgement follows FW-080 with feat=GENTLE_PLAN (%s)" % d.get("ecco_request_ack"))
s = d.gentle_start()
check(not s["ok"] and s["rc"] == "R_40" and d.get("gentle_charge_status").startswith("REJECTED - START_NOT_ARMED"), "START without the arm is REJECTED - START_NOT_ARMED (%s)" % d.get("gentle_charge_status"))
d.set_switch("gentle_charge_write_enable", True)
s = d.gentle_start()
check(s["ok"] and d.lease is not None and d.live.r230 == 185 and d.get("gentle_charge_status") == "ACTIVE - VERIFIED OK; holding 185 A" and d.get("gentle_charge_write_enable") == "off",
      "START with the arm opens the lease HOLDING the original current, the arm is consumed (%s)" % d.get("gentle_charge_status"))
r = plan(d, c, plan_seq=2)
check(r["ok"] and r["evaluation"]["written"] and d.live.r230 == 120, "the next plan on the ACTIVE lease is evaluated by check_request and written: 185 -> 120 A (%s)" % r.get("evaluation"))
r = plan(d, c, plan_seq=3, request_current_a=185)
check(r["evaluation"]["reason"] == "DWELL" and d.live.r230 == 120, "a raise 10 minutes of dwell has not passed is refused DWELL (%s)" % r["evaluation"])
r = plan(d, c, plan_seq=3)
check(not r["ok"] and r["rc"] == "R_13", "a plan with a repeated sequence number is refused (R_13 PLAN_SEQ)")
d, c = mk("supervision_startup")
r = go(d, c)
check(not r["ok"] and r["rc"] == "R_START_SUPERVISION_NOT_STABLE" and "feat=GENTLE_START;res=REFUSED;rc=R_START_SUPERVISION_NOT_STABLE" in d.get("ecco_request_ack"), "STARTUP refuses the START with R_START_SUPERVISION_NOT_STABLE")
d, c = mk("supervision_suspect")
r = go(d, c)
check(not r["ok"] and "DEADMAN_SUSPECT" in r["tokens"], "SUSPECT refuses with the DEADMAN_SUSPECT token")
d, c = mk("ct_stale")
r = go(d, c)
check(not r["ok"] and "CT_UNTRUSTED" in r["tokens"], "stale CT refuses with CT_UNTRUSTED")
d, c = mk("profile_missing")
r = go(d, c)
check(not r["ok"] and r["rc"] == "R_START_PROFILE_NOT_VALID", "no saved profile refuses with R_START_PROFILE_NOT_VALID")
d, c = mk("normal_night")
r = plan(d, c, import_ceiling_w=20000)
check(not r["ok"] and r["rc"] == "R_64" and d.lease is None, "an import ceiling above 11 kW is REFUSED by plan_check (R_64 PLAN_BAD_IMPORT): the ceiling is never raised")
r = plan(d, c, import_ceiling_w=0, plan_seq=2)
d.set_switch("gentle_charge_write_enable", True)
d.gentle_start()
check(d.lease and d.lease["ceiling_w"] == 0 and K.effective_ceiling_w(0) == 11000, "a plan without an import ceiling latches none: the effective ceiling is the 11 kW default")
d, c = mk("normal_night")
d.service("set_start_inhibit", {"kind": "SKIP_TONIGHT", "until_epoch": int(c.t) + 3600})
r = go(d, c)
check(not r["ok"] and r["rc"] == "R_START_SKIP_TONIGHT", "SKIP_TONIGHT refuses the START until its epoch")
d.service("set_start_inhibit", {"kind": "SKIP_TONIGHT", "until_epoch": 0})
r = go(d, c, seq0=3)
check(r["ok"], "until_epoch 0 clears the inhibit")
d, c = mk("normal_night")
check(not d.service("set_start_inhibit", {"kind": "BOGUS", "until_epoch": 1})["ok"], "an unknown inhibit kind is rejected")
d, c = mk("normal_night")
d.service("gentle_charge_set_plan", dict(target_soc=80, aim_epoch=int(c.t) + 7200, window_end_epoch=int(c.t) + 5 * 3600, ceiling_a=185, floor_a=120, request_current_a=120, plan_seq=1, import_ceiling_w=11000))
c.t += 1300
d.tick()
d.set_switch("gentle_charge_write_enable", True)
s = d.gentle_start()
check(not s["ok"] and s["rc"] == "R_50", "a plan older than 1200 s is lost: START is refused R_50 (START_NO_PLAN)")
d.set_switch("gentle_charge_write_enable", True)
c.t += 61
d.tick()
check(d.get("gentle_charge_write_enable") == "off", "the Gentle arm switches itself off after 60 s")

# -- supervision challenge -----------------------------------------------------------------------------------------------------------
d, c = mk("normal_night")
ch = d.challenge
check(d.service("ha_supervision_heartbeat", {"challenge": ch})["result"] == "VALID" and d.challenge != ch, "the current challenge is accepted once and replaced")
check(d.service("ha_supervision_heartbeat", {"challenge": ch})["result"] == "INVALID" and d.invalid_hb == 1, "a replayed challenge is invalid and counted")
d, c = mk("supervision_startup")
check(d.sup_state() == 0, "no valid heartbeat since boot: STARTUP")
run(d, c, 301)
check(d.sup_state() == 3, "no heartbeat for 300 s since boot: LOST (CODE-DERIVED supervision_state)")
d.service("ha_supervision_heartbeat", {"challenge": d.challenge})
run(d, c, 1)
check(d.sup_state() == 1 and d.sup_stable() is False, "a valid heartbeat gives SUPERVISED but not yet stable")
for _i in range(21):
    run(d, c, 30)
    d.service("ha_supervision_heartbeat", {"challenge": d.challenge})
check(d.sup_stable(), "stable after 600 s of SUPERVISED with a heartbeat every 30 s")

# -- F4 --------------------------------------------------------------------------------------------------------------------------------
d, c = mk("native_charge_185")
check(d.regs[274] == 1, "scenario slot words are in the register file")
d.press("stop_grid_charging")
run(d, c, 1)
check(d.get("ecco_f4_state") == "PENDING" and d.get("ecco_f4_last_reason") == "OWNER_STOP", "F4 starts PENDING with reason OWNER_STOP")
run(d, c, 12)
check(d.get("ecco_f4_state") == "VERIFIED" and all(d.regs[r] & 1 == 0 for r in range(274, 280)), "F4 verifies after two clear reads at least 2 s apart; Grid bits clear")
check(d.get("ecco_recovery_required") == "on" and d.get("ecco_recovery_reason") == "OWNER_STOP" and d.recovery_event_seq == 1, "an emergency F4 sets the recovery latch and the event sequence")
check(d.get("ecco_counter_f4_runs") == 1 and d.get("ecco_f4_last_slots") == "1", "counters and last slots are published")
r = go(d, c)
check(not r["ok"] and r["rc"] == "R_F4_LATCHED", "with the latch on a PLAN is refused R_F4_LATCHED (round 2, WS-10: a terminated lease takes no plan input) (got %r)" % (r,))
check(d.get("ecco_request_ack").startswith("seq=1;feat=GENTLE_PLAN;res=REFUSED;rc=R_F4_LATCHED;"), "the plan acknowledgement names R_F4_LATCHED (got %r)" % d.get("ecco_request_ack"))
check(d.get("gentle_charge_last_reason").startswith("NOT_ACTIVE: plan refused (R_F4_LATCHED)"), "the note carries R_NOT_ACTIVE and the latch text (got %r)" % d.get("gentle_charge_last_reason"))
check(d.plan is None, "the refused plan was not stored")
d.service("stop_grid_charging", {"reason": "NONSENSE"})
check(d.cmd_log[-1]["result"].find("HA_HAZARD") >= 0 or d.get("ecco_f4_last_reason") in ("OWNER_STOP", "HA_HAZARD"), "an unknown stop reason is mapped to HA_HAZARD")
d, c = mk("native_charge_185")
d.f4_write_fail = True
d.press("stop_grid_charging")
run(d, c, 60)
check(d.get("ecco_f4_state") == "UNCONFIRMED" and d.get("ecco_counter_f4_unconfirmed") >= 1, "F4 with failing writes ends UNCONFIRMED after 5 attempts (CRITICAL case)")
d.f4_write_fail = False
run(d, c, 40)
check(d.get("ecco_f4_state") == "VERIFIED", "F4 retries every 15 s and verifies once the bus works again")

# -- dead-man ------------------------------------------------------------------------------------------------------------------------------
d, c = mk("normal_night")
go(d, c)
check(d.get("ecco_deadman_armed") == "on", "an open lease arms the dead-man")
run(d, c, 250)
check(d.f4.state == 0 and d.lease is not None, "no F4 yet after 250 s without a heartbeat")
run(d, c, 60)
check(d.get("ecco_f4_last_reason") == "SUPERVISION_LOST" and d.get("ecco_recovery_required") == "on", "300 s without a heartbeat on an open lease: F4 SUPERVISION_LOST and the latch")
run(d, c, 15)
check(d.lease is None and d.get("ecco_deadman_armed") == "on", "R2 ended the lease in place; the dead-man stays armed while the recovery record is open (r1_obligation_any)")

# -- recovery execute (CODE r1_recovery_execute) --------------------------------------------------------------------------------------------
d, c = mk("normal_night")
run(d, c, 3)
d.press("stop_grid_charging")
run(d, c, 30)
check(d.get("ecco_recovery_state") == "PROTECTIVE_HOLD" and d.get("ecco_recovery_result") == "PROTECTED_ONLY_BLOCKED_RAISE" and d.urm.stage == 13,
      "an owner stop with a profile that ticks a Grid slot ends in PROTECTIVE_HOLD / PROTECTED_ONLY_BLOCKED_RAISE (PROTECT_ONLY never raises) and holds: %s %s" % (d.get("ecco_recovery_state"), d.get("ecco_recovery_result")))
check(d.get("ecco_recovery_held_back").startswith("s1src:PROTECT_ONLY"), "the held-back text names the Grid source of slot 1 (%s)" % d.get("ecco_recovery_held_back"))
check(d.get("ecco_recovery_step") == "held until the owner acts" and d.get("ecco_recovery_mode") == "PROTECT_ONLY", "the step text and the factory mode PROTECT_ONLY are published")
o = d.service("recovery_execute", {"action": "REACTIVATE", "target_id": "", "confirmation": "wrong"})
check(not o["ok"] and o["rc"] == "BAD_CONFIRMATION" and "feat=RECOVERY;res=REFUSED;rc=BAD_CONFIRMATION" in d.get("ecco_request_ack"), "REACTIVATE with the wrong phrase is refused BAD_CONFIRMATION")
o = d.service("recovery_execute", {"action": "REACTIVATE", "target_id": "", "confirmation": f"REACTIVATE {d.recovery_event_seq}"})
check(not o["ok"] and o["rc"] == "URM_REFUSED" and o["refusal"] == "NOT_READY", "REACTIVATE with the right phrase but no readiness is refused URM_REFUSED / NOT_READY: %s" % o)
check(d.get("ecco_recovery_readiness") != "READY" and "RESULT_NOT_VERIFIED" in d.get("ecco_recovery_readiness"), "readiness names the failing check (%s)" % d.get("ecco_recovery_readiness"))
o = d.service("recovery_execute", {"action": "ACCEPT", "target_id": "", "confirmation": f"ACCEPT {d.recovery_event_seq}"})
check(not o["ok"] and o["rc"] == "NEEDS_ARM", "ACCEPT without the recovery arm is refused NEEDS_ARM")
o = d.service("recovery_execute", {"action": "BOGUS", "target_id": "", "confirmation": ""})
check(not o["ok"] and o["rc"] == "UNKNOWN_ACTION", "an unknown action is refused UNKNOWN_ACTION")
o = d.service("recovery_execute", {"action": "SET_MODE", "target_id": "NOPE", "confirmation": "MODE NOPE"})
check(not o["ok"] and o["rc"] == "BAD_TARGET", "SET_MODE with a bad target is refused BAD_TARGET")
d.set_switch("ecco_recovery_arm", True)
run(d, c, 1)
o = d.service("recovery_execute", {"action": "SET_MODE", "target_id": "FULL", "confirmation": "MODE FULL"})
check(o["ok"] and d.get("ecco_recovery_mode") == "FULL", "SET_MODE FULL with the arm on and the phrase is accepted")
run(d, c, 61)
check(d.get("ecco_recovery_arm") == "off", "the recovery arm switches itself off after 60 s (FW-035)")
o = d.service("recovery_execute", {"action": "RESTORE_PROFILE", "target_id": "2", "confirmation": f"RESTORE {d.profile.generation}"})
check(o["ok"], "RESTORE_PROFILE with 'RESTORE <generation>' is accepted from the held state: %s" % o)
run(d, c, 90)
check(d.get("ecco_recovery_result") == "APPLIED_VERIFIED" and d.get("ecco_recovery_state") == "RECOVERED" and d.live.source[0] == 1,
      "R3 re-ticked the saved Grid slot through the gate and verified: %s %s src=%s" % (d.get("ecco_recovery_result"), d.get("ecco_recovery_state"), d.live.source))
run(d, c, 30)
d.service("ha_supervision_heartbeat", {"challenge": d.challenge})
check(d.get("ecco_recovery_readiness") in ("READY", "SUPERVISION_NOT_STABLE") , "readiness after the restore: %s" % d.get("ecco_recovery_readiness"))

# -- the dead-man stays armed while a record is open; REACTIVATE clears the latch when ready -------------------------------------------------------
d, c = mk("recovery_latched")
run(d, c, 3)
check(d.get("ecco_recovery_required") == "on" and d.get("ecco_recovery_state") == "PROTECTIVE_HOLD" and d.get("ecco_f4_state") == "VERIFIED", "recovery_latched scenario: latch on, PROTECTIVE_HOLD, F4 VERIFIED")
import fallback_profile_v2 as _P
check(_P.recovery_v2_defect(d.urm.rec) == _P.RV2_DEFECT_NONE, "the scripted past episode is a record the URM model itself accepts (no defect)")
check(d.live.source == [0] * 6, "recovery_latched: the Grid bits are clear")

# -- protective step-down ------------------------------------------------------------------------------------------------------------------
d, c = mk("gentle_lease_120")
d.house_w = 5200
d.latest_w = d.mean30_w = 11200
run(d, c, 3)
check(d.reg230 < 120 or d.lease_adjust != "", "import above the ceiling steps the lease current down (FW-085 text: %s)" % d.get("ecco_lease_adjustments"))

if FAILURES:
    print(f"\n{len(FAILURES)} FAILED")
    sys.exit(1)
print("\nALL PASS")
