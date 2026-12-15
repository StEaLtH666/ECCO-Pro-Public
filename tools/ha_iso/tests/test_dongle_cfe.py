"""Offline tests of the simulated dongle's port of the firmware lane fixes that came after d61ffb4 (no Home Assistant):
the TOU editor and the profile Save refused under the R1 latch (WS-01, F-08), the Free Power START sized to its overlay (F-01 / WS-04), the grid-lost restore hold (F-13),
the F4 re-fire (WS-05), the post-raise watch under a lease (WS-03 / F-10) and the owed planned stop paid by a verified restore (F-11).

Run: python -I -B -X utf8 tools/ha_iso/tests/test_dongle_cfe.py
The checks that need the cfe3643 registry models (urm_model with grid_lost and f4_asked) are SKIPPED, not failed, when the registry in use is older; point
ECCO_SIM_REGISTRY at the registry/ folder of an exported commit tree to run them (for example the tree `iso.py` exported under the scratch folder for cfe3643).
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
NEW_MODELS = hasattr(U.UrmMachine(), "f4_asked") and hasattr(U.UrmEnv(), "grid_lost")


def check(cond, what):
    if not cond:
        FAILURES.append(what)
        print("FAIL", what)
    else:
        print("PASS", what)


def skip(what):
    print("SKIP", what, "(the registry in use has no cfe3643 urm_model: set ECCO_SIM_REGISTRY)")


ROWS = json.loads((SIM / "entities.json").read_text(encoding="utf-8"))["entities"]


class Clk:
    def __init__(self, t=1_800_000_000.0):      # 2027-01-15 08:00:00 UTC
        self.t = t

    def __call__(self):
        return self.t


def mk(scenario="normal_night"):
    c = Clk()
    return model.Dongle(ROWS, clock=c, scenario=scenario), c


def run(d, c, seconds, heartbeats=True):
    """tick once a second; the package's heartbeat automation is simulated by a valid heartbeat every 20 s (without it supervision lapses after 120 s)"""
    for i in range(int(seconds)):
        c.t += 1
        d.tick()
        if heartbeats and i % 20 == 0:
            d.heartbeat(d.challenge)


def stage_and_apply(d, c, n=2):
    d.press("load_all_current_tou_slots_to_manual_staging")
    d.set_switch("manual_configuration_write_enable", True)
    d.press(f"apply_manual_slot_{n}_settings")
    return d.get("manual_configuration_last_result")


# -- WS-01: the TOU editor is refused under the R1 latch, with the firmware's default refusal text -------------------------------------------------
d, c = mk()
run(d, c, 130)
check(stage_and_apply(d, c).startswith("VERIFIED OK"), "idle: the manual Slot 2 apply is verified")
run(d, c, 5)
d.service("stop_grid_charging", {"reason": "OWNER_STOP"})
run(d, c, 30)
check(U.urm_latch(d.urm) and d.r1_editor_blocked(), "after STOP GRID CHARGING the latch is set and the editor is blocked")
txt = stage_and_apply(d, c)
check(txt == "REJECTED - ECCO holds a recovery latch, a pending stop, an owed planned stop or an open recovery record: restore the saved profile or clear it first; nothing written",
      "the apply under the latch has its own refusal text since round 2 (FW2; HA-ISO-12 is closed: before it ended at the default branch) (got %r)" % txt)
d.set_switch("manual_configuration_write_enable", False)

# -- F-08 / RN-03: Review and Save are refused under the latch and under a lease ---------------------------------------------------------------------
d.press("ecco_fallback_profile_review_current_configuration")
check(d.get("ecco_fallback_profile_last_action_result").startswith("REFUSED"), "Review is refused under the recovery latch (got %r)" % d.get("ecco_fallback_profile_last_action_result"))
d2, c2 = mk("gentle_lease_120")
run(d2, c2, 130)
check(d2.lease is not None and d2.r1_save_blocked() and not d2.r1_editor_blocked(), "a lease blocks the Save but not the editor's own states")
d2.press("ecco_fallback_profile_review_current_configuration")
check(d2.get("ecco_fallback_profile_last_action_result").startswith("REFUSED"), "Review is refused while a lease is open")
d3, c3 = mk()
run(d3, c3, 130)
d3.press("ecco_fallback_profile_review_current_configuration")
check(d3.get("ecco_fallback_profile_last_action_result").startswith("CANDIDATE READY"), "idle: Review offers a candidate")
d3.service("stop_grid_charging", {"reason": "OWNER_STOP"})
run(d3, c3, 10)
d3.set("ecco_recovery_arm", "on")
d3.arm_on = True
rid = d3.review["id"] if d3.review else "0" * 16
r = d3.profile_execute("SAVE", rid, f"SAVE {rid}")
check(not r["ok"] and "no saveable candidate" in d3.get("ecco_fallback_profile_last_action_result"), "a candidate reviewed before the latch can no longer be saved (G3 text) (got %r)" % d3.get("ecco_fallback_profile_last_action_result"))

# -- F-01 / WS-04: the Free Power START is sized to the overlay it writes -----------------------------------------------------------------------------
check(r1m.fp_start_w(3000) == 3000 and r1m.fp_start_w(-1) == 0 and r1m.fp_start_w(70000) == 0 and r1m.fp_start_w(float("nan")) == 0,
      "fp_start_w: whole watts, 0 for a negative, an oversize or a NaN request")
check(r1m.fp_start_amps(3000, 52.0) == 58 and r1m.fp_start_amps(3000, 0) == 185 and r1m.fp_start_amps(100, 52.0) == 2 and r1m.fp_start_amps(60000, 50.0) == 185,
      "fp_start_amps: watts over volts rounded, 185 A when the voltage is unusable, clamped to 1..185")


def fp_start(house_w: int):
    dd, cc = mk()
    run(dd, cc, 130)
    dd._apply_flag("house_w", house_w)
    run(dd, cc, 3)
    dd.set_switch("free_power_write_enable", True)
    dd.press("start_free_power_charge_now")
    return dd, dd.get("free_power_status")


dd, st = fp_start(450)
check(st.startswith("STARTING"), "Free Power at 3 kW with a 450 W house starts (got %r)" % st)
dd, st = fp_start(9800)
generic_safe = dd.import_trusted and K.effective_ceiling_w(0) - K.kGateMarginW - dd.est_w()
check(generic_safe > 0 and st.startswith("REJECTED - START refused by a firmware inhibit"),
      "Free Power at 3 kW with a 9.8 kW house is refused although the generic headroom test would pass (generic headroom %s W; got %r)" % (generic_safe, st))
dd, st = fp_start(7400)
check(st.startswith("STARTING"), "Free Power at 3 kW with a 7.4 kW house (7400 + 3000 + 500 = 10,900 W) starts (got %r)" % st)

# -- F-13 / WS-05 / F-11: the models of cfe3643 -------------------------------------------------------------------------------------------------------
if NEW_MODELS:
    dg, cg = mk("grid_outage")
    run(dg, cg, 5)
    check(dg.r1_env().grid_lost, "a known islanded grid sets the URM environment's grid_lost")
    dn, cn = mk()
    run(dn, cn, 5)
    check(not dn.r1_env().grid_lost, "a connected grid does not")
    # an emergency episode on a lease: F4 verifies and the machine remembers it asked (the re-fire itself is the model's: registry/tests/test_urm_core.py)
    de, ce = mk("gentle_lease_120")
    run(de, ce, 130)
    de.service("stop_grid_charging", {"reason": "OWNER_STOP"})
    run(de, ce, 30)
    check(de.urm.f4.state == F.F4_VERIFIED and de.urm.f4_asked and de.urm.refires == 0, "F4 verified in the episode and the machine remembers it asked (f4_asked %s, refires %s)" % (de.urm.f4_asked, de.urm.refires))
else:
    skip("grid_lost environment, f4_asked")

# -- WS-03 / F-10: the watch under a lease --------------------------------------------------------------------------------------------------------------
check(r1m.WATCH_YIELD_BREACH_S == 90, "the watch yield constant is the firmware's 90 s")
dw, cw = mk("gentle_lease_120")
run(dw, cw, 130)
check(dw.lease is not None and not dw.gentle_locked(), "Gentle lease open: its engine governs register 230")
G.watch_on_raise(dw.watch, dw.up_ms())                         # a raise was just made
dw._apply_flag("house_w", 12500)                                 # the house alone is above the 11 kW ceiling: a breach no step-down of the charger can cure
run(dw, cw, 60)
check(not U.urm_latch(dw.urm) and not dw.sd["wanted"], "a breach under an ACTIVE Gentle lease for 60 s: R1 writes nothing (the lease governs) and has not called F4 (latch %s, sd.wanted %s)" % (U.urm_latch(dw.urm), dw.sd["wanted"]))
run(dw, cw, 45)
check(U.urm_latch(dw.urm) and K.F4_REASON[dw.urm.f4_reason] == "BREACH_AT_FLOOR", "the same breach after 90 s calls F4 (BREACH_AT_FLOOR) (latch %s, reason %s)" % (U.urm_latch(dw.urm), K.F4_REASON[dw.urm.f4_reason]))
dq, cq = mk()
run(dq, cq, 130)
dq.set_switch("free_power_write_enable", True)
dq.press("start_free_power_charge_now")
run(dq, cq, 40)
check(dq.fp_active, "Free Power lease open (got %r)" % dq.get("free_power_status"))
G.watch_on_raise(dq.watch, dq.up_ms())
dq._apply_flag("house_w", 12500)
run(dq, cq, 20)
check(U.urm_latch(dq.urm), "a breach under a Free Power lease calls F4 at once (the lease ends restrictive-first, never a floored register 230 behind its restore)")

# -- F-11: a verified restore pays an owed planned stop ----------------------------------------------------------------------------------------------
dp, cp = mk("gentle_lease_120")
run(dp, cp, 130)
dp.planned = S.seal_planned(S.PlannedStopRecordV1(state=S.PSS_OWED, owed_mask=1, reason=1, not_before_epoch=0))
check(dp.r1_editor_blocked() and dp.r1_save_blocked(), "an owed planned stop blocks the editor and the Save")
dp.urm.stage = U.UST_HOLD
dp.urm.rec.result = K.RECOVERY_RESULT.index("APPLIED_VERIFIED") if "APPLIED_VERIFIED" in K.RECOVERY_RESULT else dp.urm.rec.result
dp.tick()
check(dp.planned.state != S.PSS_OWED, "in HOLD with a verified restore result the owed planned stop is paid (F-11)")

print()
if FAILURES:
    print("FAILED", len(FAILURES))
    sys.exit(1)
print("ALL PASS")
