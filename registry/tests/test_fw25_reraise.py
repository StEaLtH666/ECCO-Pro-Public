#!/usr/bin/env python3
"""fw25, item RR1: the bounded re-raise of the Gentle current after a forced decrease, proved on the real pure functions and the real lease tick.

THE FINDING (T5 of 23 Dec 2026, then the code, read first): a kettle forced ONE decrease (60 A to 25 A) and the commanded current stayed at 25 A for the minute that followed. The code already has a way
back up: Home Assistant re-sends the plan every 5 minutes and check_request() accepts a RAISE after the dwell of 10 minutes (at most 40 A a write), judged again by the safe-release gate at the write.
What it lacked is any proof that the load has really gone: it climbed into whatever the house was doing at that moment, and a load that cycles spent the three forced decreases of the lease.

THE RULE (firmware/include/ecco_r1_runtime.h r1_reraise_track / r1_reraise_request, wired into the lease tick in the firmware YAML): only after at least one forced decrease in the lease, a plan RAISE is
asked only when the import (larger of the 30 s mean and the latest sample) plus what the step would add plus 1,000 W stayed at or under the lease's latched (possibly lowered) import ceiling on 20
consecutive 15 s ticks (300 s) with a fresh CT, counted from 90 s after the last write; then by at most 20 A and never above the plan's request. Otherwise nothing is asked and the next tick looks again.
Without a forced decrease nothing changes. No new write path, no new request source. It adds conditions; the one thing it changes beyond that is that a raise the ordinary rule would refuse as too large
(more than 40 A above the current) is now cut to a step that is accepted (review FW-R4); every step is one of the 8 ordinary changes, so a full climb from 25 A to 185 A (eight steps of 20 A, 10 minutes apart)
takes at least 80 minutes and spends the whole ordinary budget (the forced decreases of the protection have their own budget).
REVIEW FIX FW-R3: a forced decrease goes down to the PROTECTIVE floor, which can be below the plan's own floor; a 20 A step that stays under the plan's floor is refused (BELOW_FLOOR) on every plan and the charge
stayed low all night. The step is now min(plan, max(current + 20 A, effective floor rounded up to 5 A)); a step more than the ordinary slew (40 A) above the current cannot be made (the ordinary rule refuses it too)
and asks nothing; the margin test is made for that same step.

ROUND 3 (26 Dec), FW-R8: the 5 minute margin proof must be earned on the same size of step that is then taken. The margin used to be tested for the step the CURRENT plan would make, which can be smaller than 20 A
(a plan of +5 A): the count ripened on that small step, and a later plan of +40 A (a 20 A step) then raised after ONE tick of 20 A margin instead of 300 s. Now the margin is tested for max(the step the plan would
take, the ordinary 20 A step) and the count starts again whenever the tested step grows from one tick to the next (a plan floor that rises during the count), so every count has been earned on the step that is taken.

ROUND 3 (26 Dec), FW-R9: when a forced decrease lands more than 40 A below the plan floor (S6b: 120 A with a floor of 170 A) no step can be made, and the first build asked NOTHING for the rest of the night: the plan
stayed unjudged and no reason was logged anywhere. Now the plan's own request is passed on to the ordinary rule, which refuses it (slew) and logs its reason exactly as the firmware before the re-raise rule did; no write.

  [1] the pure functions in C++ against an independent reference written from the rule above (boundaries and 6,000 random cases);
  [2] the REAL lease tick of the firmware YAML (registry/tests/_gentle_sim.py), its two calls answered by the C++ process, before and after the fix, on scripted nights: no change without a forced decrease;
      a cycling load never gets the raise; the lowered ceiling and the step-sized margin are respected; a stable house gets a bounded step (never above the plan, 20 A at most, 10 minutes apart); an
      import breach after a raise is answered at once; the owner's END and the spent budget behave as before;
  [3] MUTATION: single-line mutants of the header and of the lease tick are each caught.
No hardware, no network. Writes only below the temporary directory.
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "registry"))
import _r1_host as H  # noqa: E402
import _dump_sim as ds  # noqa: E402
import _gentle_sim as gs  # noqa: E402
import gentle_charge_model as gm  # noqa: E402

CHK = H.Checker()
check = CHK.check

FW_PATH = ROOT / "firmware" / "ecco_clock_dongle_stage3_4_free_power.yaml"
LIVE_TEXT = FW_PATH.read_text(encoding="utf-8")
ds._R1_NAMES = ds._R1_NAMES | frozenset({"r1_reraise_track", "r1_reraise_request", "r1_reraise_target", "kReraiseStepA", "kReraiseStableTicks", "r1_target_stop_wait", "r1_target_stop_mark"})

# the rule as the owner reads it (independent of the C++ text): these four numbers are the whole tuning
STABLE_TICKS, MARGIN_W, STEP_A, SETTLE_S, SLEW_A = 20, 1000, 20, 90, 40


def ref_track(ok, ct_ok, mean_w, latest_w, ceiling_w, rise_w, since_s):
    if not ct_ok or since_s < SETTLE_S:
        return 0
    est = max(mean_w, latest_w)
    if est + rise_w + MARGIN_W > ceiling_w:
        return 0
    return min(255, ok + 1)


def ref_target(plan, v, floor):
    """The step the next raise would ask: min(plan, max(v + 20, floor rounded up to 5)); none (0) when it is not a raise or the step is more than the ordinary 40 A slew."""
    if plan <= v:
        return 0
    floor_up = -(-floor // 5) * 5
    to = min(plan, max(v + STEP_A, floor_up))
    return 0 if to - v > SLEW_A else to


def ref_request(plan, v, forced, ok, floor):
    if forced == 0 or plan <= v:
        return plan
    to = ref_target(plan, v, floor)
    if to == 0:
        return plan  # FW-R9: no step can be made: the plan's own request goes on, the ordinary rule refuses it (more than the 40 A slew) and logs the reason
    if ok < STABLE_TICKS:
        return 0
    return to


# ---------------------------------------------------------------------------------------------------------------------------------------
# [1] the pure functions
# ---------------------------------------------------------------------------------------------------------------------------------------
def props(exe: Path) -> list[str]:
    bad: list[str] = []
    c = H.Interactive(exe)
    try:
        if c.ask("CONSTS") != f"{STABLE_TICKS} {MARGIN_W} {STEP_A} {SETTLE_S} {SLEW_A}":
            bad.append("the constants are not 20 ticks / 1000 W / 20 A / 90 s / 40 A slew")
        # boundaries
        cases = []
        for ok in (0, 5, 19, 20, 254, 255):
            for ct in (0, 1):
                for since in (0, 89, 90, 91, 100000):
                    for est in (3000, 9999, 10000, 10001, 11000):
                        cases.append((ok, ct, est, est - 500, 11000, 0, since))
                        cases.append((ok, ct, est - 500, est, 11000, 0, since))
                        cases.append((ok, ct, est, est, 11000, 243, since))
        rng = random.Random(20261225)
        for _ in range(3000):
            cases.append((rng.randrange(0, 256), rng.randrange(0, 2), rng.randrange(-3000, 15000), rng.randrange(-3000, 15000), rng.choice((3000, 6000, 11000, 19000)), rng.randrange(0, 2000),
                          rng.choice((0, 30, 89, 90, 91, 600, 4294967295))))
        for ok, ct, mean, latest, ceil_, rise, since in cases:
            got = int(c.ask(f"TRACK {ok} {ct} {mean} {latest} {ceil_} {rise} {since}"))
            want = ref_track(ok, ct, mean, latest, ceil_, rise, since)
            if got != want:
                bad.append(f"TRACK {(ok, ct, mean, latest, ceil_, rise, since)} gave {got}, the rule says {want}")
                break
        # the step (review FW-R3): boundaries around the floor, the 20 A step and the 40 A slew, floors that are not a multiple of 5, and random cases
        tg = []
        for plan in (0, 5, 25, 60, 155, 160, 175, 185):
            for v in (5, 25, 60, 120, 135, 155, 175, 185):
                for floor in (5, 120, 121, 125, 139, 140, 141, 155, 160, 170, 175, 185):
                    tg.append((plan, v, floor))
        for _ in range(3000):
            tg.append((rng.randrange(0, 186, 5), rng.randrange(5, 186, 5), rng.randrange(5, 186)))
        for plan, v, floor in tg:
            got = int(c.ask(f"TARGET {plan} {v} {floor}"))
            want = ref_target(plan, v, floor)
            if got != want:
                bad.append(f"TARGET {(plan, v, floor)} gave {got}, the rule says {want}")
                break
            if got == 0 and plan > v and plan - v <= SLEW_A:
                bad.append(f"TARGET {(plan, v, floor)} gave 0 for a raise of {plan - v} A, which is inside the ordinary slew: a plan inside the slew always has a step")
                break
            if got != 0 and (got <= v or got > plan or got - v > SLEW_A or got % 5 != 0):
                bad.append(f"TARGET {(plan, v, floor)} gave {got}: not a raise, above the plan, beyond the slew or not a multiple of 5")
                break
            if got != 0 and got - v > STEP_A and got not in (-(-floor // 5) * 5, plan):
                bad.append(f"TARGET {(plan, v, floor)} gave {got}: more than 20 A above the current although neither the floor nor the plan asks for it")
                break
        reqs = []
        for plan in (0, 5, 25, 60, 155, 160, 175, 185):
            for v in (5, 25, 60, 120, 155, 175, 185):
                for forced in (0, 1, 2, 3):
                    for ok in (0, 19, 20, 21, 255):
                        for floor in (120, 155):
                            reqs.append((plan, v, forced, ok, floor))
        for _ in range(3000):
            reqs.append((rng.randrange(0, 186, 5), rng.randrange(5, 186, 5), rng.randrange(0, 4), rng.randrange(0, 256), rng.randrange(5, 186)))
        for plan, v, forced, ok, floor in reqs:
            got = int(c.ask(f"REQ {plan} {v} {forced} {ok} {floor}"))
            want = ref_request(plan, v, forced, ok, floor)
            if got != want:
                bad.append(f"REQ {(plan, v, forced, ok, floor)} gave {got}, the rule says {want}")
                break
            # the rule's own safety statements, checked on every answer. The one answer that is more than the slew above the current is the plan's OWN request when no step can be made (FW-R9: ref_target is 0, which needs the plan more than the slew above the current): the ordinary rule
            # accepts no raise of more than the slew, so it is refused there, with its reason logged; it is passed on at once, the stable count does not matter for a request that cannot be accepted
            passed_on = bool(forced) and plan > v and got == plan and ref_target(plan, v, floor) == 0
            if got > plan and forced and plan > v:
                bad.append(f"REQ {(plan, v, forced, ok, floor)} is above the plan")
                break
            if forced and plan > v and got > v + SLEW_A and not passed_on:
                bad.append(f"REQ {(plan, v, forced, ok, floor)} is above the ordinary slew and is not the plan's own refused request")
                break
            if forced and plan > v and ref_target(plan, v, floor) == 0 and got != plan:
                bad.append(f"REQ {(plan, v, forced, ok, floor)}: a step that cannot be made is not passed on to the ordinary rule (nothing would say why the charge stays low)")
                break
            if forced and plan > v and ok < STABLE_TICKS and got != 0 and not passed_on:
                bad.append(f"REQ {(plan, v, forced, ok, floor)} asks before 20 stable ticks")
                break
            if forced and plan > v and got != 0 and got > v + STEP_A and got not in (-(-floor // 5) * 5, plan):
                bad.append(f"REQ {(plan, v, forced, ok, floor)} is above 20 A although neither the floor nor the plan asks for it")
                break
    finally:
        c.close()
    return bad


# ---------------------------------------------------------------------------------------------------------------------------------------
# [2] the real lease tick
# ---------------------------------------------------------------------------------------------------------------------------------------
E0 = 1_790_000_000
WINDOW_S = 5 * 3600


class TransparentR1(ds.R1PassThrough):
    """The transparent runtime of the legacy scenarios; the lease tick's one question about the planned stop (item D7) is answered "do not wait" (its own suite is test_fw25_target_stop.py)."""

    def r1_target_stop_wait(self, rt, f):
        return False

    def r1_target_stop_mark(self, rt, f):
        return None

    def r1_reraise_target(self, plan, v, floor):
        return 0


class RealR1(TransparentR1):
    """... except the two pure functions of the re-raise, answered by the real C++ process (and its constants)."""

    def __init__(self, cosim):
        super().__init__()
        self.cosim = cosim
        st, _m, step, _s, _sl = (int(x) for x in cosim.ask("CONSTS").split())
        self.kReraiseStableTicks, self.kReraiseStepA = st, step

    def r1_reraise_track(self, ok, ct_ok, mean_w, latest_w, ceiling_w, rise_w, since_s):
        return int(self.cosim.ask(f"TRACK {int(ok)} {1 if ct_ok else 0} {int(mean_w)} {int(latest_w)} {int(ceiling_w)} {int(rise_w)} {int(min(since_s, 4294967295))}"))

    def r1_reraise_target(self, plan, v, floor):
        return int(self.cosim.ask(f"TARGET {int(plan)} {int(v)} {int(floor)}"))

    def r1_reraise_request(self, plan, v, forced, ok, floor):
        return int(self.cosim.ask(f"REQ {int(plan)} {int(v)} {int(forced)} {int(ok)} {int(floor)}"))


class Rig:
    def __init__(self, fw: dict, exe: Path | None, **start_kw):
        self.sim = gs.GentleSim(fw)
        s = self.sim
        s.bank.update({210: 185, 230: 185})
        s.epoch = E0
        s.g["ntp_synced"] = True
        for n, v in dict(configuration_online=True, ecco_grid_connected=True).items():
            s.ent(n).set(v)
        s.ent("gentle_charge_write_enable").set(False)
        s.ent("gentle_charge_recovery_arm").set(False)
        s.ent("ecco_inverter_warning").set(ds.CStr("00000000"))
        s.ent("ecco_inverter_fault").set(ds.CStr("0000000000000000"))
        s.ent("ecco_battery_voltage").set(52.0)
        for n in fw["number"]:
            if n.get("id") in ("gentle_charge_max_current_a", "gentle_charge_min_current_a"):
                s.ent(n["id"]).set(float(n["initial_value"]))
        self.soc, self.grid, self.batt = 30.0, 2000.0, -8000.0
        self.seq = 0
        self.window_end = E0 + WINDOW_S
        self.aim = self.window_end - 3600
        self.cosim = None
        s.D.r1 = TransparentR1()
        if exe is not None:
            self.cosim = H.Interactive(exe)
            s.D.r1 = RealR1(self.cosim)
        self.t = 0
        self.tele()
        self.plan(0, **start_kw)
        s.turn_on_switch("gentle_charge_write_enable")
        s.execute("gentle_charge_start")
        assert self.g["gentle_active_persisted"], self.status()

    def close(self):
        if self.cosim:
            self.cosim.close()

    def tele(self, soc=None, grid=None, batt=None):
        self.soc = self.soc if soc is None else soc
        self.grid = self.grid if grid is None else grid
        self.batt = self.batt if batt is None else batt
        s = self.sim
        s.ent("ecco_battery_soc").set(self.soc)
        s.ent("ecco_grid_ct_power").set(self.grid)
        s.ent("ecco_battery_power").set(self.batt)
        ms = s.millis()
        s.g["dump_soc_last_update_ms"] = ms or 1
        s.g["dump_grid_last_update_ms"] = ms or 1
        s.g["dump_bp_last_ms"] = ms or 1

    def plan(self, req=0, **kw):
        self.seq += 1
        args = dict(target_soc=100, aim_epoch=self.aim, window_end_epoch=self.window_end, ceiling_a=0, floor_a=0, request_current_a=req, plan_seq=self.seq, import_ceiling_w=0)
        args.update(kw)
        self.sim.run_api_action("gentle_charge_set_plan", **args)

    def tick(self, seconds=15, **tele):
        self.sim.now_ms += int(seconds * 1000)
        self.sim.epoch += int(seconds)
        self.t += seconds
        self.tele(**tele)
        self.sim.execute("gentle_charge_tick")

    def press_end(self):
        self.sim.execute("gentle_charge_request_end", {"cause": gm.R_END_OWNER})

    @property
    def g(self):
        return self.sim.g

    def writes230(self):
        return [v[0] for k, a, v, o in self.sim.modbus_log if k == "write" and a == 230]

    def status(self):
        return str(self.sim.ent("gentle_charge_status").state)


def history(r: Rig, total_s: int, grid_at, plan_req: int, plan_every: int = 300, soc: float = 30.0):
    """Tick the lease for total_s seconds (15 s ticks); every plan_every seconds Home Assistant sends the plan again (request plan_req). grid_at(t) is the import at second t. Returns [(t, value)] of the
    register 230 writes seen, in order."""
    seen = len(r.writes230())
    out = []
    for t in range(0, total_s, 15):
        if t % plan_every == 0:
            r.plan(plan_req, **r._plan_kw) if hasattr(r, "_plan_kw") else r.plan(plan_req)
        r.tick(15, grid=grid_at(t), soc=soc)
        w = r.writes230()
        for v in w[seen:]:
            out.append((r.t, v))
        seen = len(w)
    return out


def forced_first(r: Rig, spike_w: float):
    """One forced decrease: the import is above the ceiling for 30 s (the kettle of T5)."""
    r.tick(15, grid=spike_w)
    r.tick(15, grid=spike_w)


def two_phase(fw, ex, switch_t, total, grid_a, grid_b, req_a, req_b, kw_a=None, kw_b=None, first_spike=14000.0, soc=30.0):
    """FW-R8 scenarios: one forced decrease (down to the protective floor v0), then `switch_t` seconds of one house and one plan (req_a(v0) sent every 300 s, plan arguments kw_a), then another house and another plan
    (req_b(v0), kw_b, sent at the switch and then every 300 s). Returns (rig, [(t, value)] of the register 230 writes after the decrease with t the start of the 15 s tick in history time, v0)."""
    kw_a, kw_b = dict(kw_a or {}), dict(kw_b or {})
    rr = Rig(fw, ex, **kw_a)
    forced_first(rr, first_spike)
    v0 = rr.writes230()[-1]
    seen = len(rr.writes230())
    out = []
    for t in range(0, total, 15):
        if t < switch_t:
            if t % 300 == 0:
                rr.plan(req_a(v0), **kw_a)
            g = grid_a(t)
        else:
            if t == switch_t or t % 300 == 0:
                rr.plan(req_b(v0), **kw_b)
            g = grid_b(t)
        rr.tick(15, grid=g, soc=soc)
        w = rr.writes230()
        for v in w[seen:]:
            out.append((t, v))
        seen = len(w)
    return rr, out, v0


REQ_NEW = """            // fw25 (RR1): after a forced decrease in this lease a RAISE is asked only when the import has had its margin for 300 s, and then by at most 20 A (more only where the effective floor needs it,
            // never beyond the ordinary 40 A; ecco_r1::r1_reraise_request). Until the margin is proven nothing is asked this tick (0) and the plan stays unjudged, so the next tick looks again. Where no
            // step can be made at all (the step the plan needs is more than the ordinary 40 A above the current) the plan's own request goes to check_request() as before, which refuses it and logs the
            // reason (FW-R9). A request that is not a raise, or any request in a lease with no forced decrease, goes to check_request() exactly as before.
            uint16_t rr_req = ecco_r1::r1_reraise_request(id(gentle_plan_request), id(gentle_v_a), id(gentle_forced_writes), id(gentle_rr_ok_ticks),
                                                          ecco_gentle::effective_floor(id(gentle_floor_a), id(gentle_plan_floor)));
            if (rr_req != 0) {
              id(gentle_tick_action) = 3;
              id(gentle_tick_req) = rr_req;
              id(gentle_tick_src) = ecco_gentle::SRC_PLAN;
            }
"""
REQ_OLD = """            id(gentle_tick_action) = 3;
            id(gentle_tick_req) = id(gentle_plan_request);
            id(gentle_tick_src) = ecco_gentle::SRC_PLAN;
"""


def old_text_of(text: str) -> str:
    """The firmware before the RR1 wiring: the four edits undone exactly."""
    t = text
    g0 = t.index("  # fw25 (RR1): consecutive 15 s ticks with a fresh CT")
    g1 = t.index("  - id: gentle_alert\n", g0)
    t = t[:g0] + t[g1:]
    line = "            id(gentle_protect_fail_count) = 0;\n            id(gentle_rr_ok_ticks) = 0;\n            id(gentle_last_drop_w) = 0;\n"
    assert t.count(line) == 1
    t = t.replace(line, "            id(gentle_protect_fail_count) = 0;\n            id(gentle_last_drop_w) = 0;\n")
    a = t.index("          // fw25 (RR1): the stable-margin tracker")
    b = t.index("          // An operator lockout, an unreadable record or a transaction in flight: no decision this tick.")
    t = t[:a] + t[b:]
    assert t.count(REQ_NEW) == 1
    t = t.replace(REQ_NEW, REQ_OLD)
    return t


def main() -> None:
    cxx = H.find_cxx()
    tmp = H.tmpdir("fw25_rr_")
    try:
        print("[1] the pure functions of the re-raise")
        exe = tmp / "fw25_reraise_harness.exe"
        r = H.build(cxx, HERE / "fw25_reraise_harness.cpp", [H.INCLUDE], exe)
        check("the harness builds with -Wall -Wextra -Wpedantic -Werror", r.returncode == 0, r.stderr.decode("utf-8", "replace")[:800])
        if r.returncode != 0:
            CHK.finish("fw25 reraise")
        bad = props(exe)
        check("constants 20 ticks / 1000 W / 20 A / 90 s; track and request equal the independent rule on boundaries and 6,000 random cases; never above the plan, never more than 20 A, never before 20 ticks", not bad, "; ".join(bad[:3]))

        print("[2] the real lease tick, before and after the fix")
        fix_fw = ds.load_firmware_text(LIVE_TEXT)
        old_text = old_text_of(LIVE_TEXT)
        check("the exact reverter removes every fw25 RR1 line of the lease tick and nothing else (the old text has no rr_ names)", "gentle_rr_ok_ticks" not in old_text and "gentle_rr_step_a" not in old_text and "r1_reraise" not in old_text and LIVE_TEXT.count("gentle_rr_ok_ticks") >= 4
              and LIVE_TEXT.count("- id: gentle_rr_step_a") == 1 and "restore_value: no" in LIVE_TEXT[LIVE_TEXT.index("- id: gentle_rr_step_a"):LIVE_TEXT.index("- id: gentle_rr_step_a") + 120])
        old_fw = ds.load_firmware_text(old_text)

        def run_pair(total_s, grid_at, plan_req, first_spike=11200.0, start_kw=None, soc=30.0):
            res = []
            for fw, ex in ((old_fw, None), (fix_fw, exe)):
                rr = Rig(fw, ex, **(start_kw or {}))
                rr._plan_kw = dict(start_kw or {})
                forced_first(rr, first_spike)
                n_forced = rr.g["gentle_forced_writes"]
                out = history(rr, total_s, grid_at, plan_req, soc=soc)
                res.append((rr, out, n_forced))
            return res

        # S0: no forced decrease: nothing changes (the ordinary night of the executor suite: three plan changes, then the target)
        night = []
        for fw, ex in ((old_fw, None), (fix_fw, exe)):
            rr = Rig(fw, ex)
            for want in (150, 120, 140):
                rr.plan(want)
                rr.tick(15)
                for _ in range(41):
                    rr.tick(15)
            rr.tick(15, soc=100.0, grid=500.0, batt=0.0)
            for _ in range(8):
                rr.tick(15, soc=100.0, grid=500.0, batt=0.0)
            night.append((rr.writes230(), rr.status(), rr.g["gentle_forced_writes"]))
            rr.close()
        check("S0 no forced decrease in the lease: the night is identical before and after the fix (plan changes 150, 120, 140, then the exact restore 185)", night[0] == night[1] and night[1][0] == [150, 120, 140, 185] and night[1][1] == gm.kStatusRestoredOk and night[1][2] == 0, str(night))

        # S1: a stable house after one forced decrease (the T5 kettle, then calm): a bounded step, never above the plan
        (ro, oo, fo), (rf, of, ff) = run_pair(2400, lambda t: 3000.0, 185)
        check("S1 setup: one forced decrease to 155 A on both firmwares", fo == ff == 1 and ro.writes230()[0] == 155 and rf.writes230()[0] == 155, f"{ro.writes230()} {rf.writes230()}")
        check("S1 BEFORE the fix the plan's raise goes straight back to 185 A at the dwell (a 30 A step)", bool(oo) and oo[0][1] == 185, str(oo))
        check("S1 WITH the fix the first raise is a bounded step of at most 20 A (155 to 175 A), then 185 A at least 10 minutes later; never above the plan", len(of) >= 2 and of[0][1] == 175 and of[1][1] == 185 and of[1][0] - of[0][0] >= 600 and all(v <= 185 for _, v in of), str(of))
        check("S1 ...and not earlier than the old firmware's first raise (never straight after a decrease: at least 300 s of margin plus the 10 minute dwell)", of[0][0] >= oo[0][0] and of[0][0] - 30 >= 600, f"{of} vs {oo}")
        ro.close()
        rf.close()
        # S1b: never above the plan's request
        (ro, oo, fo), (rf, of, ff) = run_pair(1500, lambda t: 3000.0, 165)
        check("S1b the plan asks for 165 A only: the raise is exactly 165 A (not 175), before and after the fix", bool(of) and of[0][1] == 165 and bool(oo) and oo[0][1] == 165 and all(v <= 165 for _, v in of[:1]), f"{oo} {of}")
        ro.close()
        rf.close()

        # S2: a load that cycles (3 quiet minutes, 45 s at 10.5 kW, repeat): never stable, so no raise
        (ro, oo, fo), (rf, of, ff) = run_pair(2400, lambda t: 10500.0 if (t % 240) >= 195 else 3000.0, 185)
        check("S2 a cycling load (45 s at 10.5 kW every 4 minutes, never above the ceiling): the old firmware raises into it, the fixed firmware never does (the count never reaches 20)", bool(oo) and not of, f"old {oo} fixed {of}")
        ro.close()
        rf.close()
        # S2b: the margin counts what the step would add (9.9 kW + 1 kW is under the ceiling, + the 243 W of the step is not)
        (ro, oo, fo), (rf, of, ff) = run_pair(2400, lambda t: 9900.0, 185)
        check("S2b a steady 9.9 kW: no breach, but the step's own power does not fit the margin: the old firmware raises, the fixed firmware does not", bool(oo) and not of, f"old {oo} fixed {of}")
        ro.close()
        rf.close()
        # S2c: the CT is never fresh enough to count: covered by the pure functions; here a CT that goes quiet ends the count (the lease holds, never raises)
        # S3: the lowered ceiling (T5 style: 6,000 W): the margin is judged against it. (A forced decrease from 185 A to 140 A at 6.8 kW; the plan asks 175 A, a step of 35 A, inside the ordinary slew of 40 A.)
        (ro, oo, fo), (rf, of, ff) = run_pair(2400, lambda t: 5200.0, 175, first_spike=6800.0, start_kw=dict(import_ceiling_w=6000))
        check("S3 a lowered import ceiling of 6,000 W and a steady 5.2 kW: the old firmware raises into the margin, the fixed firmware does not", bool(oo) and not of and fo == ff == 1, f"old {oo} fixed {of} forced {fo} {ff}")
        ro.close()
        rf.close()
        (ro, oo, fo), (rf, of, ff) = run_pair(2400, lambda t: 3000.0, 175, first_spike=6800.0, start_kw=dict(import_ceiling_w=6000))
        check("S3b the same lowered ceiling and a calm 3 kW: the fixed firmware raises in bounded steps, never above the plan", bool(of) and all(v <= 185 for _, v in of) and of[0][1] - rf.writes230()[0] <= 20, f"{of} {rf.writes230()}")
        ro.close()
        rf.close()

        # S4: a breach after a re-raise is answered at once (the protective answer comes first), and the next raise waits again
        rr = Rig(fix_fw, exe)
        forced_first(rr, 11200.0)
        out = history(rr, 1500, lambda t: 3000.0, 185)
        n_before = len(rr.writes230())
        v_before = rr.writes230()[-1]
        rr.tick(15, grid=11300.0)
        rr.tick(15, grid=11300.0)
        after = rr.writes230()
        check("S4 a breach right after a re-raise: the protective answer steps DOWN at once (forced decrease 2) and the count starts again",
              bool(out) and len(after) > n_before and after[-1] < v_before and rr.g["gentle_forced_writes"] == 2 and rr.g["gentle_rr_ok_ticks"] == 0, f"{out} {after} forced {rr.g['gentle_forced_writes']} ok {rr.g['gentle_rr_ok_ticks']}")
        t_dec = rr.t
        out2 = history(rr, 1800, lambda t: 3000.0, 185)
        check("S4 ...and the next raise is again not before 10 minutes (the dwell) and 5 minutes of margin after that decrease", (not out2) or out2[0][0] - t_dec >= 600, f"{out2} after decrease at {t_dec}")
        rr.close()
        # S5: the owner's END is never delayed; a spent budget still blocks every raise
        rr = Rig(fix_fw, exe)
        forced_first(rr, 11200.0)
        history(rr, 300, lambda t: 3000.0, 185)
        rr.press_end()
        check("S5 the owner's END during the wait restores the original at once", rr.status() == gm.kStatusRestoredOk and rr.writes230()[-1] == 185 and not rr.g["gentle_snapshot_valid"], f"{rr.status()} {rr.writes230()}")
        rr.close()
        rr = Rig(fix_fw, exe)
        for _ in range(3):
            rr.tick(15, grid=11200.0)
            rr.tick(15, grid=11200.0)
            for _k in range(7):
                rr.tick(15, grid=11200.0)
        forced = rr.g["gentle_forced_writes"]
        n = len(rr.writes230())
        history(rr, 2400, lambda t: 3000.0, 185)
        check("S5b the forced budget spent (3): no raise at all in 40 quiet minutes", forced == 3 and len(rr.writes230()) == n, f"forced {forced} {rr.writes230()}")
        rr.close()

        # S6 (review FW-R3): a plan floor ABOVE the protective floor. A big spike forces the current down to the protective floor (120 A), below the plan's own floor of 155 A; the plan asks 160 A
        (ro, oo, fo), (rf, of, ff) = run_pair(2400, lambda t: 3000.0, 160, first_spike=14000.0, start_kw=dict(floor_a=155))
        check("S6a setup: one forced decrease on both firmwares, down below the plan's floor of 155 A", fo == ff == 1 and ro.writes230()[0] < 155 and rf.writes230()[0] < 155 and ro.writes230()[0] == rf.writes230()[0], f"{ro.writes230()} {rf.writes230()}")
        check("S6a the firmware before the re-raise rule went straight back to 160 A", bool(oo) and oo[0][1] == 160, str(oo))
        check("S6a WITH the fix the raise is not refused for being below the floor: the first step goes up to the plan's floor (155 A, a step of 35 A inside the ordinary 40 A), then 160 A, 10 minutes apart",
              len(of) >= 2 and of[0][1] == 155 and of[1][1] == 160 and of[1][0] - of[0][0] >= 600 and all(155 <= v <= 160 for _, v in of), f"{of} (writes {rf.writes230()})")
        ro.close()
        rf.close()
        # S6b: the floor is so far above the current that no single ordinary step can reach it: the ordinary rule refuses it. Review FW-R9: the fixed firmware passes the plan's own request on, so the refusal and its
        # reason are logged exactly as before the re-raise rule (the first build asked nothing and the plan stayed unjudged without a word); nothing is written either way
        (ro, oo, fo), (rf, of, ff) = run_pair(2400, lambda t: 3000.0, 185, first_spike=14000.0, start_kw=dict(floor_a=170))
        refused = lambda r: [p.get("code") for sid, p in r.sim.executed if sid == "gentle_charge_note" and "refused with" in str(p.get("detail", ""))]  # noqa: E731
        co, cf = refused(ro), refused(rf)
        check("S6b a plan floor of 170 A with the current at the protective floor and a plan of 185 A (a step of more than 40 A): neither firmware raises, and the fixed one logs the SAME refusals as the firmware before the re-raise rule (the dwell, then the slew), judging the plan",
              fo == ff == 1 and not oo and not of and ro.writes230() == rf.writes230() and bool(cf) and cf == co and cf[-1] == gm.R_SLEW and rf.g["gentle_plan_eval_seq"] == rf.g["gentle_plan_seq"], f"{oo} {of} {ro.writes230()} {rf.writes230()} old {co} fixed {cf}")
        ro.close()
        rf.close()
        # S6c: the margin is judged for the step the raise would REALLY take (35 A here), not for a 20 A step
        (ro, oo, fo), (rf, of, ff) = run_pair(2400, lambda t: 8700.0, 160, first_spike=14000.0, start_kw=dict(floor_a=155))
        check("S6c a steady 8.7 kW: a 20 A step would fit the margin, the 35 A step the floor needs does not: the old firmware raises, the fixed firmware does not", fo == ff == 1 and bool(oo) and not of, f"old {oo} fixed {of}")
        ro.close()
        rf.close()

        # S7 (review FW-R8): the proof must be earned on the step that is taken. The house draws 9.4 kW and the plan asks only +5 A (a 5 A step would fit the margin, a 20 A step would not); at 600 s the house
        # goes quiet (3 kW) and the plan asks for 185 A (a 20 A step). The count must start from the moment the 20 A step fits (300 s), exactly as with a +40 A plan from the start.
        SWITCH = 600
        rf7, of7, v0 = two_phase(fix_fw, exe, SWITCH, 1500, lambda t: 9400.0, lambda t: 3000.0, lambda v0: v0 + 5, lambda v0: 185)
        rc7, oc7, _v = two_phase(fix_fw, exe, SWITCH, 1500, lambda t: 9400.0, lambda t: 3000.0, lambda v0: 185, lambda v0: 185)
        check("S7 setup: a forced decrease to the protective floor on a house of 9.4 kW", rf7.g["gentle_forced_writes"] == 1 and v0 < 155 and rf7.writes230()[0] == v0, f"{rf7.writes230()} forced {rf7.g['gentle_forced_writes']}")
        check("S7 a +5 A plan on a 9.4 kW house, then a quiet house and a 185 A plan: the raise (a 20 A step to v0 + 20) comes only after 300 s of margin for THAT step, never after one tick (it would be at 600 s with the proof earned on 5 A)",
              bool(of7) and of7[0][1] == v0 + 20 and of7[0][0] >= SWITCH + 19 * 15 and of7[0][0] <= SWITCH + 19 * 15 + 30, f"{of7} (switch at {SWITCH}, v0 {v0})")
        check("S7 ...and exactly when the same plan arrives from the start (a +40 A plan on the same house): the proof is the same whichever plan came first", bool(oc7) and bool(of7) and oc7[0][1] == of7[0][1] and abs(oc7[0][0] - of7[0][0]) <= 15, f"{of7} vs {oc7}")
        rf7.close()
        rc7.close()
        # S7c: the plan asks only +5 A on a 9.4 kW house for ever: a 5 A step would fit, but the margin is always judged for the ordinary 20 A step now, so the stricter rule never raises (before FW-R8 it raised by 5 A)
        rf7c, of7c, _v = two_phase(fix_fw, exe, 3000, 2400, lambda t: 9400.0, lambda t: 9400.0, lambda v0: v0 + 5, lambda v0: v0 + 5)
        check("S7c a +5 A plan on a 9.4 kW house: no raise (the margin is for a 20 A step, which does not fit), the charge stays at the protective floor", not of7c, f"{of7c}")
        rf7c.close()
        # S7b (review FW-R8): the step grows during the count. Phase A: 8.7 kW house, plan 160 A, plan floor free: the step is 20 A and fits. At 600 s the house goes quiet and the plan floor rises to 155 A: the step
        # is now 35 A. A count earned on 20 A must not be carried over to the 35 A step: it starts again (300 s), it does not raise at once.
        rf7b, of7b, v0b = two_phase(fix_fw, exe, SWITCH, 1500, lambda t: 8700.0, lambda t: 3000.0, lambda v0: 160, lambda v0: 160, kw_a=None, kw_b=dict(floor_a=155))
        check("S7b the step grows from 20 A to 35 A during the count (the plan floor rises to 155 A as the house goes quiet): the count starts again, the raise to 155 A comes after 300 s, not at once",
              bool(of7b) and of7b[0][1] == 155 and of7b[0][0] >= SWITCH + 19 * 15 and of7b[0][0] <= SWITCH + 19 * 15 + 30, f"{of7b} (switch at {SWITCH}, v0 {v0b})")
        rf7b.close()
        # S7d (review FW-R8): the step SHRINKS during a ripe count (the plan minimum falls from 155 A to nothing at 480 s): the proof for the larger step covers the smaller one, so the count is kept and the raise
        # comes at the 10 minute pause (600 s), not 300 s after the change
        rf7d, of7d, v0d = two_phase(fix_fw, exe, 480, 1200, lambda t: 3000.0, lambda t: 3000.0, lambda v0: 160, lambda v0: 160, kw_a=dict(floor_a=155), kw_b=dict(floor_a=0))
        check("S7d the step shrinks from 35 A to 20 A during a ripe count: the count is kept, the raise (to v0 + 20) comes at the 10 minute pause, not 300 s after the change",
              bool(of7d) and of7d[0][1] == v0d + 20 and of7d[0][0] <= 615, f"{of7d} (v0 {v0d})")
        rf7d.close()

        print("[3] mutation")
        survivors = []
        src = (H.INCLUDE / "ecco_r1_runtime.h").read_text(encoding="utf-8")
        mutants = [
            ("the stable count is 19 ticks", "constexpr uint8_t kReraiseStableTicks = 20;", "constexpr uint8_t kReraiseStableTicks = 19;"),
            ("the margin is 0 W", "constexpr int32_t kReraiseMarginW = 1000;", "constexpr int32_t kReraiseMarginW = 0;"),
            ("the step is 40 A", "constexpr uint16_t kReraiseStepA = 20;", "constexpr uint16_t kReraiseStepA = 40;"),
            ("the step is 25 A", "constexpr uint16_t kReraiseStepA = 20;", "constexpr uint16_t kReraiseStepA = 25;"),
            ("the settle is 0 s", "constexpr uint32_t kReraiseSettleS = 90;", "constexpr uint32_t kReraiseSettleS = 0;"),
            ("a stale CT still counts", "  if (!ct_ok || since_write_s < kReraiseSettleS) return 0;", "  if (since_write_s < kReraiseSettleS) return 0;"),
            ("a write in the last 90 s still counts", "  if (!ct_ok || since_write_s < kReraiseSettleS) return 0;", "  if (!ct_ok) return 0;"),
            ("the margin test is not strict enough (>= instead of >)", "if (est + (int64_t) rise_w + (int64_t) kReraiseMarginW > (int64_t) ceiling_w) return 0;", "if (est + (int64_t) rise_w + (int64_t) kReraiseMarginW > (int64_t) ceiling_w + 1) return 0;"),
            ("only the mean is judged", "const int64_t est = mean_w > latest_w ? (int64_t) mean_w : (int64_t) latest_w;", "const int64_t est = (int64_t) mean_w;"),
            ("the step's own power is not counted", "if (est + (int64_t) rise_w + (int64_t) kReraiseMarginW > (int64_t) ceiling_w) return 0;", "if (est + (int64_t) kReraiseMarginW > (int64_t) ceiling_w) return 0;"),
            ("the count never saturates", "return ok_ticks < 255 ? (uint8_t) (ok_ticks + 1) : (uint8_t) 255;", "return (uint8_t) (ok_ticks + 1);"),
            ("a lease with no forced decrease is gated too", "if (forced_writes == 0 || plan_request_a <= v_a) return plan_request_a;", "if (plan_request_a <= v_a) return plan_request_a;"),
            # (the mutant "a decrease request is gated too", which dropped the plan <= current guard, is EQUIVALENT since FW-R9: the target is 0 for such a plan and a target of 0 passes the plan on, so the answer is the
            # same; the answer itself is pinned for every such plan by the reference comparison of the pure functions above)
            ("the stable count is not needed", "if (ok_ticks < kReraiseStableTicks) return 0;", "if (false) return 0;"),
            ("the step is not limited", "  const uint16_t to = plan_request_a < want ? plan_request_a : want;", "  const uint16_t to = plan_request_a;"),
            ("the request can exceed the plan", "  const uint16_t to = plan_request_a < want ? plan_request_a : want;", "  const uint16_t to = want;"),
            ("the step ignores the floor (review FW-R3)", "  const uint16_t want = step_up > floor_up ? step_up : floor_up;", "  const uint16_t want = step_up;"),
            ("the step ignores the 20 A step and goes to the floor", "  const uint16_t want = step_up > floor_up ? step_up : floor_up;", "  const uint16_t want = floor_up;"),
            ("the floor is not rounded up to 5 A", "  const uint16_t floor_up = (uint16_t) ((floor_a + 4u) / 5u * 5u);", "  const uint16_t floor_up = floor_a;"),
            ("the ordinary slew is not respected", "  return (uint16_t) (to - v_a) > kReraiseSlewA ? (uint16_t) 0 : to;", "  return to;"),
            ("a step of exactly the slew is refused", "  return (uint16_t) (to - v_a) > kReraiseSlewA ? (uint16_t) 0 : to;", "  return (uint16_t) (to - v_a) >= kReraiseSlewA ? (uint16_t) 0 : to;"),
            ("a plan that is not above the current still gets a target", "  if (plan_request_a <= v_a) return 0;\n  const uint16_t floor_up", "  if (plan_request_a < v_a) return 0;\n  const uint16_t floor_up"),
            ("the request ignores the floor", "  const uint16_t to = r1_reraise_target(plan_request_a, v_a, floor_a);\n  if (to == 0)", "  const uint16_t to = r1_reraise_target(plan_request_a, v_a, 0);\n  if (to == 0)"),
            ("a step that cannot be made asks nothing (the FW-R9 defect: no reason is logged)", "  if (to == 0) return plan_request_a;", "  if (to == 0) return 0;"),
            ("a step that cannot be made waits for the stable count before it is passed on", "  if (to == 0) return plan_request_a;                                      // FW-R9: no step can be made (more than the ordinary slew above the current): the plan's own request is refused by the ordinary rule, with its reason logged\n  if (ok_ticks < kReraiseStableTicks) return 0;",
             "  if (ok_ticks < kReraiseStableTicks) return 0;\n  if (to == 0) return plan_request_a;"),
            ("a step that cannot be made is passed on as a capped step (which the ordinary rule would accept)", "  if (to == 0) return plan_request_a;", "  if (to == 0) return (uint16_t) (v_a + kReraiseSlewA);"),
            ("a step that cannot be made is passed on as the staged step (the floor)", "  if (to == 0) return plan_request_a;", "  if (to == 0) return floor_a;"),
        ]
        for i, (desc, old, new) in enumerate(mutants):
            if src.count(old) != 1:
                survivors.append(f"{desc}: the mutation text does not occur exactly once (stale test)")
                continue
            inc = H.private_copy(tmp, f"mut{i}")
            H.mutate(inc, "ecco_r1_runtime.h", old, new)
            mexe = tmp / f"mut{i}.exe"
            br = H.build(cxx, HERE / "fw25_reraise_harness.cpp", [inc], mexe)
            if br.returncode != 0:
                H.cleanup(inc)
                continue
            try:
                killed = bool(props(mexe))
            except Exception:  # noqa: BLE001
                killed = True
            H.cleanup(inc)
            if not killed:
                survivors.append(desc)
        yaml_mutants = [
            ("the lease tick asks the plan's request whatever the count", "uint16_t rr_req = ecco_r1::r1_reraise_request(id(gentle_plan_request), id(gentle_v_a), id(gentle_forced_writes), id(gentle_rr_ok_ticks),\n                                                          ecco_gentle::effective_floor(id(gentle_floor_a), id(gentle_plan_floor)));",
             "uint16_t rr_req = id(gentle_plan_request);"),
            ("the lease tick passes no floor to the request (review FW-R3)", "                                                          ecco_gentle::effective_floor(id(gentle_floor_a), id(gentle_plan_floor)));", "                                                          (uint16_t) 0);"),
            ("the lease tick's margin ignores the floor (review FW-R3)", "uint16_t rr_to = ecco_r1::r1_reraise_target(id(gentle_plan_request), id(gentle_v_a), ecco_gentle::effective_floor(id(gentle_floor_a), id(gentle_plan_floor)));",
             "uint16_t rr_to = ecco_r1::r1_reraise_target(id(gentle_plan_request), id(gentle_v_a), 0);"),
            ("the lease tick's margin is for a 20 A step, not the real one (review FW-R3)", "            if (rr_to > rr_step_to) rr_step_to = rr_to;\n", ""),
            ("the lease tick tests only the step of the plan, whatever its size (review FW-R8)", "            uint16_t rr_step_to = (uint16_t) (in_force + ecco_r1::kReraiseStepA);\n            if (rr_to > rr_step_to) rr_step_to = rr_to;\n", "            uint16_t rr_step_to = rr_to != 0 ? rr_to : (uint16_t) (in_force + ecco_r1::kReraiseStepA);\n"),
            ("the count does not start again when the tested step grows (review FW-R8)", "(rr_active && rr_step_to <= id(gentle_rr_step_a)) ? id(gentle_rr_ok_ticks)", "(rr_active) ? id(gentle_rr_ok_ticks)"),
            ("the count starts again when the step does not change (a step memory that is never kept)", "            id(gentle_rr_step_a) = rr_active ? rr_step_to : (uint16_t) 0;\n", ""),
            ("the count starts again also when the tested step shrinks", "rr_step_to <= id(gentle_rr_step_a)) ? id(gentle_rr_ok_ticks)", "rr_step_to == id(gentle_rr_step_a)) ? id(gentle_rr_ok_ticks)"),
            ("the step memory is the step of the plan alone, not the larger tested step", "id(gentle_rr_step_a) = rr_active ? rr_step_to : (uint16_t) 0;", "id(gentle_rr_step_a) = rr_active ? rr_to : (uint16_t) 0;"),
            ("the lease tick never counts", "id(gentle_rr_ok_ticks) = rr_active ? ecco_r1::r1_reraise_track(", "id(gentle_rr_ok_ticks) = rr_active && false ? ecco_r1::r1_reraise_track("),
            ("the lease tick judges against the 100 kW 'ceiling'", "rr_ok, ct_ok, mean_w, latest_w, id(gentle_import_ceiling_w), rr_rise_w,", "rr_ok, ct_ok, mean_w, latest_w, 100000u, rr_rise_w,"),
            ("the lease tick leaves the step's power out", "latest_w, id(gentle_import_ceiling_w), rr_rise_w, rr_since_write_s)", "latest_w, id(gentle_import_ceiling_w), 0, rr_since_write_s)"),
        ]
        for desc, old, new in yaml_mutants:
            if LIVE_TEXT.count(old) != 1:
                survivors.append(f"{desc}: the mutation text does not occur exactly once (stale test)")
                continue
            mfw = ds.load_firmware_text(LIVE_TEXT.replace(old, new))
            killed = False
            # (label, seconds, grid, plan request, first spike, start plan args, what the writes must look like): the scenarios whose outcome each mutant must change
            bounded = lambda out: len(out) >= 2 and out[0][1] == 175  # noqa: E731 - the bounded step 175 then 185
            nothing = lambda out: not out  # noqa: E731
            to_floor = lambda out: len(out) >= 2 and out[0][1] == 155 and out[1][1] == 160  # noqa: E731 - the step up to the plan's floor, then the plan
            for label, total, gridf, plan_req, spike, kw, pred in (("S1", 2400, lambda t: 3000.0, 185, 11200.0, None, bounded), ("S1b", 1500, lambda t: 3000.0, 165, 11200.0, None, lambda out: bool(out) and out[0][1] == 165), ("S2", 2400, lambda t: 10500.0 if (t % 240) >= 195 else 3000.0, 185, 11200.0, None, nothing),
                                                                  ("S2b", 2400, lambda t: 9900.0, 185, 11200.0, None, nothing), ("S3", 2400, lambda t: 5200.0, 175, 6800.0, dict(import_ceiling_w=6000), nothing),
                                                                  ("S6a", 2400, lambda t: 3000.0, 160, 14000.0, dict(floor_a=155), to_floor), ("S6b", 2400, lambda t: 3000.0, 185, 14000.0, dict(floor_a=170), nothing),
                                                                  ("S6c", 2400, lambda t: 8700.0, 160, 14000.0, dict(floor_a=155), nothing)):
                rr = Rig(mfw, exe, **(kw or {}))
                rr._plan_kw = dict(kw or {})
                forced_first(rr, spike)
                out = history(rr, total, gridf, plan_req)
                rr.close()
                if not pred(out):
                    killed = True
                    break
            if not killed:
                # the two-phase scenarios of review FW-R8: the proof must be earned on the step that is taken
                late = lambda out: bool(out) and SWITCH + 19 * 15 <= out[0][0] <= SWITCH + 19 * 15 + 30  # noqa: E731 - the first raise 300 s after the switch, not at once
                at_pause = lambda out: bool(out) and out[0][0] <= 615  # noqa: E731 - the first raise at the 10 minute pause
                for switch, args, pred in ((SWITCH, dict(total=1500, grid_a=lambda t: 9400.0, grid_b=lambda t: 3000.0, req_a=lambda v0: v0 + 5, req_b=lambda v0: 185), late),
                                           (3000, dict(total=2400, grid_a=lambda t: 9400.0, grid_b=lambda t: 9400.0, req_a=lambda v0: v0 + 5, req_b=lambda v0: v0 + 5), lambda out: not out),
                                           (SWITCH, dict(total=1500, grid_a=lambda t: 8700.0, grid_b=lambda t: 3000.0, req_a=lambda v0: 160, req_b=lambda v0: 160, kw_b=dict(floor_a=155)), late),
                                           (480, dict(total=1200, grid_a=lambda t: 3000.0, grid_b=lambda t: 3000.0, req_a=lambda v0: 160, req_b=lambda v0: 160, kw_a=dict(floor_a=155), kw_b=dict(floor_a=0)), at_pause)):
                    rr, out, _v = two_phase(mfw, exe, switch, **args)
                    rr.close()
                    if not pred(out):
                        killed = True
                        break
            if not killed:
                survivors.append(desc)
        check(f"every one of {len(mutants) + len(yaml_mutants)} single-line mutants ({len(mutants)} of the header, {len(yaml_mutants)} of the lease tick) is killed", not survivors, "survivors: " + "; ".join(survivors))
    finally:
        H.cleanup(tmp)
    CHK.finish("fw25 RR1: the bounded re-raise (real pure functions + real lease tick + mutants)")


if __name__ == "__main__":
    main()
