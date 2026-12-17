"""Offline tests of the simulated dongle's port of firmware lane round 2 (FW2, commit 4b9952c, merged in dev/v1-rc 419a49e): no Home Assistant.

Golden vectors are the ones the firmware lane recorded in FIXES_fw2.md (host harness s_fw2_fp_reduce, s_fw2_gentle_start, s_fw2_editor_guard); the simulator is a PORT of
firmware/include/ecco_r1_runtime.h, so every check here compares the port with a number or a text the firmware lane measured on the real C++:

  * the Free Power START reduces the power to the import headroom (owner direction 5): FW2 numbers (as asked up to a house import of 2,500 W at 8,000 W, 7,900 W (154 A) at 2,501 W, 1,500 W (29 A)
    at 9,000 W, 1,000 W (20 A, the floor, inclusive) at 9,500 W, refused at 9,501 W) CHANGED DELIBERATELY in round 4 (FW4-04 / FW4-05, ported by lane SIMPORT, 15 Dec 2026): the overlay adds the LARGER of the slot
    power and the AC draw of the current, a reduced grant keeps 1,000 W more room; the vectors below are the ones of FIXES_fw4.md / CONTRACT_TEXT_PATCH_fw4.md section 2 (battery 51.2 V, 8000 W asked): as asked up to
    2,154 W (156 A), 7,000 W (137 A) at 2,155 W, 4,300 W (84 A) at 5,000 W, 1,400 W (27 A) at 8,000 W, 1,000 W (20 A, the floor, inclusive) at 8,430 W, refused at 8,431 W
  * the TOU editor is guarded like a guarded start (WS-02, owner direction 6): a Grid tick or a target raise on a running slot needs the house import at most 1,515 W at 185 A
  * the Gentle START counts the native charge that already runs (HA-05): house 1.2 kW + the native 185 A charge accepted (165 A), house 3.5 kW accepted at the minimum 120 A, nothing
    charging 4,080 W accepted and 4,081 W refused
  * a plan hand-over under the recovery latch is refused (WS-10): res=REFUSED rc=R_F4_LATCHED, the plan is not stored

Run: python -I -B -X utf8 tools/ha_iso/tests/test_dongle_fw2.py   (set ECCO_SIM_REGISTRY to the registry/ folder of an exported commit tree to test against another source's models)
"""
from __future__ import annotations

import importlib
import json
import os
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIM = HERE.parent / "ecco_dongle_sim"
REPO = HERE.parents[2]
REG = Path(os.environ["ECCO_SIM_REGISTRY"]) if os.environ.get("ECCO_SIM_REGISTRY") else REPO / "registry"
sys.path.insert(0, str(REG))
pkg = types.ModuleType("ecco_dongle_sim")
pkg.__path__ = [str(SIM)]
sys.modules["ecco_dongle_sim"] = pkg
model = importlib.import_module("ecco_dongle_sim.model")
r1m = importlib.import_module("ecco_dongle_sim.r1")
from ecco_dongle_sim._models import F, G, K, S, U  # noqa: E402

FAILURES: list[str] = []
ROWS = json.loads((SIM / "entities.json").read_text(encoding="utf-8"))["entities"]
T_0300 = 1_799_982_000.0        # 2027-01-15 03:00:00 UTC: slot 1 (00:30-05:30, Grid) runs, slot 2 (05:30-10:00) does not
T_0800 = 1_800_000_000.0        # 08:00:00 UTC: slot 2 runs


def check(cond, what):
    if not cond:
        FAILURES.append(what)
        print("FAIL", what)
    else:
        print("PASS", what)


class Clk:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


def mk(t=T_0300, scenario="normal_night"):
    c = Clk(t)
    d = model.Dongle(ROWS, clock=c, scenario=scenario)
    run(d, c, 130)
    return d, c


def run(d, c, seconds, heartbeats=True):
    for i in range(int(seconds)):
        c.t += 1
        d.tick()
        if heartbeats and i % 20 == 0:
            d.heartbeat(d.challenge)


def est(d, w):
    d.latest_w = w
    d.mean30_w = w


# -- the Free Power START REDUCES the power to the headroom (owner direction 5) ---------------------------------------------------------------------
d, c = mk()
# changed deliberately (FW4-04 / FW4-05): the FW2 vectors were (2500, 8000, 156, False), (2501, 7900, 154, True), (9000, 1500, 29, True), (9500, 1000, 20, True), (9501, 0, 0, False)
# changed deliberately again (FW5-05, part G review VC-05): EVERY grant keeps the room of a reduced grant (the margin and the 1,000 W allowance), so 8000 W as asked fits only up to 1154 W of house import (it was 2154 W with 500 W of room)
vec = [(1154, 8000, 156, False), (1155, 7900, 154, True), (2154, 7000, 137, True), (2155, 7000, 137, True), (5000, 4300, 84, True), (8000, 1400, 27, True), (8430, 1000, 20, True), (8431, 0, 0, False)]
for e, w, a, red in vec:
    est(d, e)
    p = d.fp_start_plan(8000.0, 51.2)
    check((p["watts"], p["amps"], p["reduced"]) == (w, a, red) and p["requested_w"] == 8000,
          "FP plan: house import %d W, request 8000 W at 51.2 V -> %d W, %d A, reduced=%s (got %r)" % (e, w, a, red, p))
est(d, 2500)
check(d.fp_start_plan(float("nan"), 51.2)["watts"] == 0 and d.fp_start_plan(-5, 51.2)["watts"] == 0 and d.fp_start_plan(70000, 51.2)["watts"] == 0, "FP plan: NaN, negative and oversize requests grant nothing")
est(d, 9000)
check(d.fp_start_plan(900.0, 51.2)["watts"] == 0 or d.fp_start_plan(900.0, 51.2)["watts"] == 900,
      "FP plan: a request below the 1,000 W floor is never raised (granted at most as asked)")
for e in (0, 2500, 5000, 6000, 8430, 8431, 9000, 9500, 9501, 12000):                       # the property sweep of the firmware lane, coarse
    est(d, e)
    for req in (1000, 1500, 3000, 8000):
        p = d.fp_start_plan(float(req), 51.2)
        extra = 1000                                                                          # FW4-04 / FW5-05: EVERY grant keeps 1,000 W more room above the margin
        if p["watts"]:
            ok = (p["watts"] <= req and p["watts"] >= 1000 and (p["watts"] % 100 == 0 or p["watts"] == req)
                  and e + max(p["watts"], K.charger_ac_w(p["amps"])) + K.kGateMarginW + extra <= K.effective_ceiling_w(0))                  # FW4-05: the LARGER of the slot power and the AC draw
        else:
            ok = req < 1000 or e + max(1000, K.charger_ac_w(r1m.fp_start_amps(1000.0, 51.2))) + K.kGateMarginW + 1000 > K.effective_ceiling_w(0) or req == 0
        if not ok:
            check(False, "FP plan property: house %d W, request %d W -> %r" % (e, req, p))
check(True, "FP plan property sweep done (never above the request, never below 1,000 W, est + overlay + 500 W + 1,000 W never above 11,000 W)")

# through the START press and the status text
dd, cc = mk()
dd._apply_flag("house_w", 2501)
run(dd, cc, 40)
dd.set_number("free_power_max_charge_power", 8000)
dd.set_switch("free_power_write_enable", True)
dd.press("start_free_power_charge_now")
ev = dd.last_event_text
run(dd, cc, 8)
st = dd.get("free_power_status")
check(dd.fp_active and "REDUCED to" in st and "(requested 8000W) for import headroom" in st, "FP START at a 2.5 kW house with 8 kW asked: ACTIVE and REDUCED (got %r)" % st)
check(dd.live.power == [int(dd.fp_granted_w)] * 6 and dd.fp_granted_w < 8000 and dd.fp_granted_w % 100 == 0, "the six slot powers follow the granted power (%r, granted %r)" % (dd.live.power, dd.fp_granted_w))
check("k=START;r=FREE_POWER_REDUCED;x=REDUCED;d=Free Power START reduced to " in ev and "W of the 8000 W asked: no import room for more; 1500 W kept for a load rise" in ev, "the reduction is logged as an event when the START is accepted (got %r)" % ev)
dd2, cc2 = mk()
dd2._apply_flag("house_w", 450)
run(dd2, cc2, 40)
dd2.set_number("free_power_max_charge_power", 3000)
dd2.set_switch("free_power_write_enable", True)
dd2.press("start_free_power_charge_now")
run(dd2, cc2, 8)
check(dd2.fp_active and "REDUCED" not in dd2.get("free_power_status") and dd2.fp_granted_w == 3000, "FP START at a 450 W house with 3 kW asked: ACTIVE, not reduced (got %r)" % dd2.get("free_power_status"))
dd3, cc3 = mk()
dd3._apply_flag("house_w", 9800)
run(dd3, cc3, 40)
dd3.set_switch("free_power_write_enable", True)
dd3.press("start_free_power_charge_now")
check(dd3.get("free_power_status").startswith("REJECTED - START refused by a firmware inhibit (R_START_NO_HEADROOM)") and dd3.fp_granted_w == 0,
      "FP START at a 9.8 kW house with 3 kW asked: below the 1,000 W floor, refused R_START_NO_HEADROOM (got %r)" % dd3.get("free_power_status"))

# -- the Gentle START counts the native charge (HA-05, firmware half) -------------------------------------------------------------------------------
d, c = mk()
check(d.slot_table_ok() and d.grid_slot_target >= 0, "at 03:00 the Grid slot 1 runs and the table is usable")
for house, want in ((1200, 165), (3500, 120), (12900, 0)):
    est(d, house + K.charger_ac_w(185))
    got = d.gentle_start_safe_a(185, -8200.0, 0.0, 0)
    check(got == want, "Gentle START: house %d W + the native 185 A charge (8200 W measured) -> i_safe %d A (got %d)" % (house, want, got))
check(d.native_charge_w(185, -8200.0, 0.0) == 8632 and d.native_charge_w(185, -20000.0, 0.0) == K.charger_ac_w(185),
      "the counted charge is 8200 W / 0.95 = 8632 W, bounded by the charger's AC power (8985 W)")
for what, args in (("battery below the 300 W noise floor", (185, -300.0, 0.0)), ("PV at 100 W", (185, -8200.0, 100.0)), ("battery NaN", (185, float("nan"), 0.0)),
                   ("PV NaN", (185, -8200.0, float("nan"))), ("register 230 unknown (0)", (0, -8200.0, 0.0)), ("register 230 above 185", (190, -8200.0, 0.0)), ("no battery state", (185, None, 0.0))):
    check(d.native_charge_w(*args) == 0, "no native charge is counted: %s" % what)
est(d, 4080)
check(d.gentle_start_safe_a(185, 0.0, 0.0, 0) == 120, "nothing charging: 4,080 W accepted at the minimum 120 A")
est(d, 4081)
check(d.gentle_start_safe_a(185, 0.0, 0.0, 0) == 0, "nothing charging: 4,081 W refused (a0a55b7 accepted up to 10,232 W)")
check(r1m.R1Mixin.start_floor_a(0) == 120 and r1m.R1Mixin.start_floor_a(float("nan")) == 120 and r1m.R1Mixin.start_floor_a(3) == 5 and r1m.R1Mixin.start_floor_a(200) == 185 and r1m.R1Mixin.start_floor_a(100) == 100,
      "the lease's own minimum current: default 120 A, never below 5 A, never above 185 A")
dn, cn = mk(T_0800)
est(dn, 1200 + K.charger_ac_w(185))
check(dn.native_charge_w(185, -8200.0, 0.0) == 0, "at 08:00 no Grid slot runs: no native charge is counted")

# -- the START press itself: the plan, the arm, the native charge counted --------------------------------------------------------------------------
def plan_msg(dg, cg, seq, **kw):
    now = int(cg.t)
    base = dict(target_soc=80, aim_epoch=now + 5400, window_end_epoch=now + 9000, ceiling_a=185, floor_a=120, request_current_a=120, plan_seq=seq, import_ceiling_w=11000)
    base.update(kw)
    return dg.service("gentle_charge_set_plan", base)


dg, cg = mk(scenario="native_charge_185")
run(dg, cg, 10)
p1 = plan_msg(dg, cg, 1)
check(p1.get("ok"), "the plan is stored (got %r)" % (p1,))
dg.set_switch("gentle_charge_write_enable", True)
r = dg.gentle_start()
check(r.get("ok") or r.get("rc") in ("R_START_NO_HEADROOM", "R_START_CT_UNTRUSTED", "R_START_SUPERVISION_NOT_STABLE"),
      "the START with the native 185 A charge running reaches the headroom test (got %r)" % (r,))

# -- WS-10: a plan hand-over under the latch is refused -------------------------------------------------------------------------------------------
dl, cl = mk(scenario="native_charge_185")
dl.press("stop_grid_charging")
run(dl, cl, 30)
check(U.urm_latch(dl.urm), "the latch is set")
pr = plan_msg(dl, cl, 7)
check(not pr.get("ok") and pr.get("rc") == "R_F4_LATCHED" and dl.plan is None, "a plan under the latch is refused R_F4_LATCHED and not stored (got %r)" % (pr,))
check(dl.get("ecco_request_ack").startswith("seq=7;feat=GENTLE_PLAN;res=REFUSED;rc=R_F4_LATCHED;"), "the acknowledgement says so (got %r)" % dl.get("ecco_request_ack"))
check(dl.get("gentle_charge_last_reason").startswith("NOT_ACTIVE: plan refused (R_F4_LATCHED): the recovery latch is set"), "the note (got %r)" % dl.get("gentle_charge_last_reason"))
bad = plan_msg(dl, cl, -1)
check(not bad.get("ok") and bad.get("rc") != "R_F4_LATCHED", "an invalid plan keeps its own reason before the latch is looked at (got %r)" % (bad,))

# -- WS-02: the TOU editor is guarded like a guarded start --------------------------------------------------------------------------------------------
def stage(dd, n, **kv):
    dd.press("load_all_current_tou_slots_to_manual_staging")
    for k, v in kv.items():
        if k == "src":
            dd.select_option(f"manual_slot_{n}_charge_source", v)
        else:
            dd.set_number(f"manual_slot_{n}_{k}", v)


def apply(dd, n):
    dd.set_switch("manual_configuration_write_enable", True)
    dd.press(f"apply_manual_slot_{n}_settings")
    return dd.get("manual_configuration_last_result")


HOLD_START = "REJECTED - raises grid charging on a running slot ("   # part F, ED-01: the text of ecco_r1::r1_editor_hold_text (at most 119 characters; it was "REJECTED - this would start or raise grid charging on a running slot (")
# slot 1 runs (03:00) with the Grid bit; a lowering and an edit that leaves the charge as it is are free
d, c = mk()
est(d, 3000)
stage(d, 1, target_soc=50)
txt = apply(d, 1)
check(txt.startswith("VERIFIED OK") and d.live.target[0] == 50, "a lowering of the running Grid slot's target is free (got %r)" % txt)
run(d, c, 3)                                                                           # the simulated write transaction lasts 2 s
# a raise of the target on the running Grid slot at a 4 kW house import: refused, nothing written
stage(d, 1, target_soc=80)
est(d, 4000)
before = list(d.live.target)
txt = apply(d, 1)
check(txt.startswith(HOLD_START) and "no import headroom" in txt and d.live.target == before and len(txt) <= 119 and txt.isascii(),   # ED-01: at most 119 (the editor keeps 120); was <= 200
      "a target raise on the running Grid slot at 4,000 W is refused with the guard's text, nothing written (got %r)" % txt)
check(d.get("manual_configuration_write_enable") == "off", "the arm is spent by the refusal")
# the gate boundary of the firmware lane: at most 1,515 W at 185 A
for e, ok in ((1515, True), (1516, False)):
    d, c = mk()
    stage(d, 1, target_soc=60)
    apply(d, 1)
    run(d, c, 3)
    est(d, e)
    stage(d, 1, target_soc=80)
    est(d, e)
    txt = apply(d, 1)
    check((txt.startswith("VERIFIED OK")) == ok, "a target raise on the running Grid slot at %d W and 185 A: %s (got %r)" % (e, "allowed" if ok else "refused", txt))
    if ok:
        check(G.watch_active(d.watch, d.up_ms()), "an allowed raise starts the 10 minute post-raise watch")
# a slot that does not run is free: slot 2 at 03:00, a Grid tick on it
d, c = mk()
est(d, 6000)
stage(d, 2, src="Grid", soc=100)
txt = apply(d, 2)
check(txt.startswith("VERIFIED OK"), "ticking Grid on slot 2 while it does not run is free even at a 6 kW house (got %r)" % txt)
# the 300 s margin: slot 2 starts at 05:30; at 05:25:30 it starts within 5 minutes -> guarded; at 05:24:30 it is free
for sec_before, guarded in ((270, True), (300, True), (301, False), (330, False)):          # the margin is inclusive: 300 s live, 301 s free (FIXES_fw2.md)
    d, c = mk(T_0300 + 9000 - sec_before - 130)                  # the 130 s of the start-up run end at 05:30:00 minus sec_before
    d.clock_diff_s = 0                                           # round 4 (FW4-10): the slot model is also looked at from the inverter's own clock when it was read at most 90 s ago; the default scenario's inverter
    d.publish_clocks_now()                                       # runs 3 s ahead, which would make 301 s read 298 s there. This section pins the NTP-only margin: the inverter agrees (the union is tested in test_dongle_fw4.py)
    est(d, 6000)
    stage(d, 2, src="Grid", soc=100)
    est(d, 6000)
    txt = apply(d, 2)
    check(txt.startswith(HOLD_START) == guarded, "slot 2 starts in %d s: the Grid tick is %s at a 6 kW house (got %r)" % (sec_before, "guarded and refused" if guarded else "free", txt[:90]))
# fail closed: an untrusted clock makes every slot live, so a Grid tick on slot 2 (which does not run at 03:00) is guarded
d, c = mk()
est(d, 6000)
stage(d, 2, src="Grid", soc=100)
d.clock_trusted = False
est(d, 6000)
check(d.live_slot_mask(d.slot_table_ok(), 0, 0, d.live.times) == 0x3F, "an untrusted clock counts every slot as running (mask 0x3F)")
txt = apply(d, 2)
check(txt.startswith(HOLD_START) and d.live.source[1] & 1 == 0, "with an untrusted clock the same Grid tick on slot 2 is refused and nothing is written (got %r)" % txt)
# the latch refusal keeps its own text, in front of the guard
d, c = mk()
d.press("stop_grid_charging")
run(d, c, 30)
stage(d, 1, target_soc=40)
txt = apply(d, 1)
check(txt == r1m.R1Mixin.MANUAL_BLOCKED_TEXT if hasattr(r1m.R1Mixin, "MANUAL_BLOCKED_TEXT") else txt.startswith("REJECTED - recovery is open"), "under the latch the editor says why (got %r)" % txt)   # FW6-05 changed the start of the sentence on purpose (it names the causes and the way in 119 characters)
d, c = mk()
check(d.grid_charge_live() is True, "grid_charge_live (the register 244 guard, not modelled as an apply by the simulator): a Grid slot runs at 03:00")
d.live.r232 = 0
check(d.grid_charge_live() is False, "... not when register 232 bit 0 (the global grid charge enable) is off")
dn, cn = mk(T_0800)
check(dn.grid_charge_live() is False, "... not at 08:00, when no Grid slot runs or starts within 5 minutes")
dn.clock_trusted = False
check(dn.grid_charge_live() is True, "... and FAIL CLOSED: an untrusted clock counts any Grid slot as live")

# -- ecco_fallback_save.h G7 (lane H2 round 2): the SAVE phrase carries REPLACE CORRUPT exactly when the stored profile is CORRUPT ----------------------------------------
def review_arm(dd, cc):
    dd.press("ecco_fallback_profile_review_current_configuration")
    dd.set_switch("ecco_recovery_arm", True)
    return dd.get("ecco_fallback_profile_review_id")


def save(dd, rid, phrase):
    return dd.service("fallback_profile_execute", {"action": "SAVE", "target_id": rid, "confirmation": phrase})


d, c = mk()
rid = review_arm(d, c)
o = save(d, rid, f"SAVE {rid} REPLACE CORRUPT")
check(not o["ok"] and f"(expected 'SAVE {rid}')" in d.get("ecco_fallback_profile_last_action_result"), "a VALID profile: the REPLACE CORRUPT phrase is refused, the plain phrase is expected (got %r)" % d.get("ecco_fallback_profile_last_action_result"))
dco, cco = mk()
dco._apply_flag("profile_state", "CORRUPT")
run(dco, cco, 3)
check(dco.get("ecco_fallback_profile_state") == "CORRUPT" and dco.get("ecco_fallback_profile_valid") == "off", "the profile_state flag makes the stored profile CORRUPT (got %r)" % dco.get("ecco_fallback_profile_state"))
rid = review_arm(dco, cco)
o = save(dco, rid, f"SAVE {rid}")
check(not o["ok"] and f"(expected 'SAVE {rid} REPLACE CORRUPT')" in dco.get("ecco_fallback_profile_last_action_result"), "a CORRUPT profile: the plain phrase is refused and the REPLACE CORRUPT phrase is expected (got %r)" % dco.get("ecco_fallback_profile_last_action_result"))
o = save(dco, rid, f"SAVE {rid} REPLACE CORRUPT")
run(dco, cco, 3)
check(o["ok"] and dco.get("ecco_fallback_profile_state") == "VALID" and dco.get("ecco_fallback_profile_valid") == "on", "the REPLACE CORRUPT phrase replaces the damaged profile (got %r)" % dco.get("ecco_fallback_profile_last_action_result"))

# -- two simulator corrections found by the first real run of the TOU editor flow (lane H2 round 2): the text of the register 244 snapshot sensor and the write attempt counter ----------------
d, c = mk()
check(d.get("reg244_original_snapshot") == "\u2014", "the register 244 original snapshot sensor reads the firmware's em dash (U+2014), as the editor package compares it (H1 had an ASCII hyphen: every editor review was refused 'a recovery or containment state is open') (got %r)" % d.get("reg244_original_snapshot"))
n0 = d.get("manual_configuration_write_attempts_since_boot")
stage(d, 3, target_soc=20)
txt = apply(d, 3)
run(d, c, 3)
check(txt.startswith("VERIFIED OK") and d.get("manual_configuration_write_attempts_since_boot") == (n0 or 0) + 1, "an admitted apply counts ONE write attempt (the editor package expects +1) (got %r -> %r)" % (n0, d.get("manual_configuration_write_attempts_since_boot")))
n1 = d.get("manual_configuration_write_attempts_since_boot")
est(d, 4000)
stage(d, 1, target_soc=40)
apply(d, 1)
run(d, c, 3)
stage(d, 1, target_soc=100)
est(d, 4000)
txt = apply(d, 1)
run(d, c, 3)
check(txt.startswith(HOLD_START) and d.get("manual_configuration_write_attempts_since_boot") == n1 + 1, "a refusal by the guard counts no attempt (only the lowering did) (got %r -> %r)" % (n1, d.get("manual_configuration_write_attempts_since_boot")))

print()
print("FAILED %d" % len(FAILURES) if FAILURES else "ALL PASS")
if FAILURES:   # the shape registry/tests/test_offline_suite_exit_codes.py proves (was: sys.exit(1 if FAILURES else 0))
    sys.exit(1)
