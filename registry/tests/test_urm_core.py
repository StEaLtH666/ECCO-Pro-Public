#!/usr/bin/env python3
"""R1 D3c, T-003 (part 2): the Universal Recovery Manager MACHINE: C++ header and Python model in lockstep, with fault injection and safety properties.

Header firmware/include/ecco_urm.h, model registry/urm_model.py, interactive host harness registry/tests/urm_harness.cpp. Every command goes to BOTH and every
reply (action, all counters, the whole recovery record as bytes) must be identical. A simulated inverter answers the actions, with injected faults.

  [1] the header compiles under three standards with -Werror and the harness builds;
  [2] DIRECTED scenarios (A4 S1-S9 style, expectations written here): supervision lost in PROTECT_ONLY then the owner's RESTORE_PROFILE through the gate, FULL mode
      restoring by itself, no profile, a held restore (CT not fresh, no headroom) that ends BLOCKED at the bound, a foreign write, a write that does not take,
      a commit failure that never blocks F4, F4 UNCONFIRMED then verified, an emergency in the middle of a restore, REACTIVATE and ACCEPT refusals, the proportional
      latch, a returning heartbeat that clears nothing, GRID_LOSS that stops nothing when nothing is open;
  [3] FAULT INJECTION: a reboot after every step of a reference run (reboot in every stage), a lost durable store at boot, a defective record at boot, each
      non-CLEAR record state at boot, an interrupted restore that resumes only between FROM and the profile;
  [4] RANDOM lockstep scenarios with injected read, write and commit failures, silent write loss, foreign writers, reboots and owner actions, and SAFETY PROPERTIES
      checked at every step: only E1 registers are written; no write goes above the saved profile; a Grid bit is set only by a gated re-tick of a profile Grid slot
      with the gate's inequality true at that moment; a restore never starts without the committed APPLY_IN_PROGRESS record; every record the machine commits is valid
      (no defect); a non-CLEAR record is a latch; RECOVERED is only published for an inverter that equals the profile; nothing is written while the store is lost
      except F4's single-word clears;
  [5] MUTATION: single-line mutants of the header are each killed.

Writes only below the temporary directory. No hardware, no network.
"""

from __future__ import annotations

import dataclasses
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "registry"))
import _r1_host as H  # noqa: E402
import ecco_r1_contract as K  # noqa: E402
import f4_model as F  # noqa: E402
import fallback_profile_v2 as P  # noqa: E402
import safe_release_model as G  # noqa: E402
import urm_model as U  # noqa: E402

CHK = H.Checker()
check = CHK.check
PRINT = True


def say(text: str) -> None:
    if PRINT:
        print(text)


class Quiet:
    """Collects the failed checks of one run of the directed scenarios against a mutant (nothing is printed)."""

    def __init__(self) -> None:
        self.failures: list[str] = []

    def check(self, name: str, condition: bool, detail: str = "") -> None:
        if not condition:
            self.failures.append(name)


RE, R, RS, RR, PS, F4R = U.RE, U.R, U.RS, U.RR, U.PS, U.F4R
NOW0 = 1_000_000
LOCKSTEP_DIFFS = [0]   # every reply where the C++ header and the model differed (the spec-level mutation pass requires 0: its mutants change BOTH)


def make_profile(sources=(1, 0, 0, 1, 0, 0), targets=(100, 5, 5, 5, 5, 5), powers=(3000,) * 6, r230=185, generation=3) -> P.FallbackProfileV2:
    p = P.FallbackProfileV2(magic=P.PROFILE_V2_MAGIC, schema=2, size=112, generation=generation, captured_epoch=1797000000, flags=0, reg244=2, reg256_261=list(powers),
                            reg268_273=list(targets), reg274_279=list(sources), reg232=1, reg243=0, reg248=1, reg250_255=[30, 530, 1130, 1430, 1830, 2230], reg230=r230,
                            reg245=8000, reg247=1, reg210=185, reg211=185, save_nonce=0xA1B2C3D4)
    return P.seal_profile_v2(p)


def live_of(p: P.FallbackProfileV2) -> U.UrmLive:
    return U.UrmLive(r230=p.reg230, r232=p.reg232, r243=p.reg243, r244=p.reg244, r248=p.reg248, power=list(p.reg256_261), target=list(p.reg268_273),
                     source=list(p.reg274_279), times=list(p.reg250_255))


def live_args(l: U.UrmLive) -> str:
    return " ".join(str(x) for x in [l.r230, l.r232, l.r243, l.r244, l.r248] + l.power + l.target + l.source + l.times)


class Duo:
    """The C++ harness and the model driven with the same commands; every reply is compared."""

    def __init__(self, exe: Path) -> None:
        self.cpp = H.Interactive(exe)
        self.m = U.UrmMachine()
        self.e = U.UrmEnv()
        self.diffs: list = []

    def close(self) -> None:
        self.cpp.close()

    def expect(self, ret: int, a: int, b: int) -> str:
        return f"{ret} {a} {b} |" + "".join(f" {x}" for x in U.urm_snapshot(self.m)) + " " + P.encode_recovery_v2(self.m.rec).hex()

    def cmp(self, cmd: str, ret: int = 0, a: int = 0, b: int = 0) -> None:
        got = self.cpp.ask(cmd)
        want = self.expect(ret, a, b)
        if got != want:
            LOCKSTEP_DIFFS[0] += 1
        if got != want and len(self.diffs) < 5:
            gs, ws = got.split(), want.split()
            idx = next((i for i, (x, y) in enumerate(zip(gs, ws)) if x != y), -1)
            self.diffs.append((cmd[:60], idx, gs[idx] if idx >= 0 and idx < len(gs) else "", ws[idx] if idx >= 0 and idx < len(ws) else ""))

    def env(self, **kw) -> None:
        for k, v in kw.items():
            setattr(self.e, k, v)
        e = self.e
        self.cpp_env_cmd = (f"ENV {e.now_ms} {int(e.bus_free)} {int(e.obligation_open)} {e.profile_class} {int(e.ct_fresh)} {int(e.ownership_ok)} {e.import_latest_w} "
                            f"{e.import_mean30_w} {e.tickable_mask} {e.secs_to_slot_end} {e.epoch} {e.feature_mask} {e.ceiling_latched_w} {int(e.ready)} {int(e.attest)} {int(e.grid_lost)} "
                            f"{int(e.batt_ok)} {e.batt_discharge_w} {int(e.clock_view_ok)} {int(e.times_view_ok)}")
        self.cmp(self.cpp_env_cmd)

    def prof(self, p: P.FallbackProfileV2) -> None:
        self.e.profile = p
        self.cmp("PROF " + P.encode_profile_v2(p).hex())

    def mode(self, n: int) -> None:
        U.urm_set_mode(self.m, n)
        self.cmp(f"MODE {n}")

    def reset(self) -> None:
        mode = self.m.mode
        self.m = U.UrmMachine()
        self.cmp("RESET")
        self.mode(mode)

    def boot(self, load: int, rec: P.RecoveryRecordV2 | None, obl: bool) -> None:
        U.urm_boot(self.m, load, rec if rec is not None else P.recovery_v2_clear_record(0, 0), obl, self.e)
        self.cmp(f"BOOT {load} {P.encode_recovery_v2(rec).hex() if rec is not None else '-'} {int(obl)}")

    def trig(self, f4r: int, rr: int) -> None:
        U.urm_trigger(self.m, f4r, rr, self.e)
        self.cmp(f"TRIG {f4r} {rr}")

    def step(self) -> U.UrmAction:
        act = U.urm_step(self.m, self.e)
        self.cmp("STEP", act.kind, act.reg, act.value)
        return act

    def commit(self, ok: bool) -> None:
        U.urm_on_commit(self.m, ok, self.e)
        self.cmp(f"COMMIT {int(ok)}")

    def f4read(self, ok: bool, words) -> None:
        U.urm_on_f4_read(self.m, ok, list(words), self.e)
        self.cmp(f"F4READ {int(ok)} " + " ".join(str(w) for w in words))

    def f4write(self, ok: bool) -> None:
        U.urm_on_f4_write(self.m, ok, self.e)
        self.cmp(f"F4WRITE {int(ok)}")

    def read(self, ok: bool, live: U.UrmLive) -> None:
        U.urm_on_read(self.m, ok, live, self.e)
        self.cmp(f"READ {int(ok)} {live_args(live)}")

    def write(self, ok: bool) -> None:
        U.urm_on_write(self.m, ok, self.e)
        self.cmp(f"WRITE {int(ok)}")

    def term(self, any_changed: bool) -> None:
        U.urm_on_terminated(self.m, any_changed, self.e)
        self.cmp(f"TERM {int(any_changed)}")

    def own(self, what: str) -> int:
        fn = {"restore": U.urm_owner_restore, "reactivate": U.urm_owner_reactivate, "accept": U.urm_owner_accept}[what]
        r = fn(self.m, self.e)
        self.cmp(f"OWN {what}", r)
        return r

    def drest(self) -> None:
        U.urm_durable_restored(self.m, self.e)
        self.cmp("DREST")

    def note(self) -> None:
        U.urm_note_unexplained(self.m)
        self.cmp("NOTE")


class Sim:
    """A simulated inverter, a durable store and the fault injection. Faults are decided by the scenario's rng, identically for both machines."""

    def __init__(self, profile: P.FallbackProfileV2, rng: random.Random, faults: dict | None = None) -> None:
        self.p = profile
        self.live = live_of(profile)
        self.rng = rng
        self.f = faults or {}
        self.store: bytes | None = None
        self.writes: list = []          # (reg, value, f4: bool) every write the inverter received
        self.violations: list[str] = []
        self.terminated = False

    def chance(self, name: str) -> bool:
        return self.rng.random() < self.f.get(name, 0.0)

    def apply(self, reg: int, value: int) -> None:
        l = self.live
        if reg == 230:
            l.r230 = value
        elif reg == 244:
            l.r244 = value
        elif 256 <= reg <= 261:
            l.power[reg - 256] = value
        elif 268 <= reg <= 273:
            l.target[reg - 268] = value
        elif 274 <= reg <= 279:
            l.source[reg - 274] = value
        else:
            self.violations.append(f"write to a register outside the E1 set: {reg}")

    def foreign(self) -> None:
        i = self.rng.randrange(6)
        which = self.rng.randrange(4)
        if which == 0:
            self.live.source[i] |= 1
        elif which == 1:
            self.live.power[i] = self.rng.choice((500, 3000, 8000))
        elif which == 2:
            self.live.target[i] = self.rng.choice((0, 5, 100))
        else:
            self.live.r230 = self.rng.choice((60, 120, 185))


def import_ok_for(sim: Sim, e: U.UrmEnv, step: U.UrmStep, live_before: U.UrmLive) -> bool:
    """Independent check of the gate inequality of a gated raise at the moment of the write (est + delta AC + 500 W <= 11000 W)."""
    est = max(e.import_latest_w, e.import_mean30_w)
    cap = K.effective_ceiling_w(0)
    grid = any(w & 1 for w in live_before.source)
    # FW4-02 / FW5-01 / FW5-09 (an independent statement of the discharge rule, not the model's code): a step that starts or resumes grid charging, or raises a discharge floor, counts the battery's discharge and needs the reading;
    # the re-tick of a slot that is NOT running now (the planner only plans it for a tickable slot) does not
    # FW8-01 (part J review V3-01): ... AND only while the cache shows the saved profile's slot times (times_view_ok): with a cache that is behind the mask proves nothing, the discharge counts and the planned charge is not left out
    retick_idle = step.raise_kind == G.RK_RETICK_SOURCE and 1 <= step.slot <= 6 and bool((e.tickable_mask >> (step.slot - 1)) & 1) and e.times_view_ok
    # FW6-01 (an independent statement again): the re-tick of a slot that is not running, with the inverter's own clock read too, cannot start the charger now: the planned charge is not added (the house import is judged alone)
    retick_proven = retick_idle and e.clock_view_ok
    if step.raise_kind in (G.RK_RAISE_TARGET_GRID, G.RK_RAISE_TARGET_FLOOR) or (step.raise_kind == G.RK_RETICK_SOURCE and not retick_idle):
        if not e.batt_ok:
            return False
        est += e.batt_discharge_w
    if step.raise_kind == G.RK_RAISE_230:
        d = max(0, K.charger_ac_w(step.value) - K.charger_ac_w(live_before.r230)) if grid else 0
    elif step.raise_kind == G.RK_RETICK_SOURCE:
        d = 0 if retick_proven else K.charger_ac_w(live_before.r230)
    elif step.raise_kind == G.RK_RAISE_POWER:
        ac = K.charger_ac_w(live_before.r230)
        d = max(0, min(step.value, ac) - min(step.power_old, ac)) if grid else 0
    elif step.raise_kind == G.RK_RAISE_TARGET_GRID:
        d = K.charger_ac_w(live_before.r230) if grid else 0
    else:
        d = 0
    return est + d + K.kGateMarginW <= cap


class Runner:
    def __init__(self, duo: Duo, sim: Sim, profile: P.FallbackProfileV2 | None = None, mode: int = 0) -> None:
        self.d = duo
        self.s = sim
        self.now = NOW0
        self.owner_restored = False
        self.max_stage_seen = 0
        self.committed: list[bytes] = []
        self.prev_published = 0
        self.d.env(now_ms=self.now, bus_free=True, obligation_open=False, profile_class=U.PC_VALID if profile is not None else U.PC_NOT_CAPTURED, ct_fresh=True,
                   ownership_ok=True, import_latest_w=1500, import_mean30_w=1400, tickable_mask=63, secs_to_slot_end=600, epoch=1797000000, feature_mask=1, ceiling_latched_w=0,
                   ready=True, attest=True)
        if profile is not None:
            self.d.prof(profile)
        self.d.mode(mode)

    # one engine tick: advance the clock, ask the machine for an action, perform it on the simulated inverter, report the result
    def tick(self, dt_ms: int = 1000) -> U.UrmAction:
        d, s = self.d, self.s
        self.now += dt_ms
        prev_stage = d.m.stage
        d.env(now_ms=self.now)
        act = d.step()
        m = d.m
        if act.kind == U.UA_COMMIT:
            ok = not s.chance("commit_fail")
            if ok:
                s.store = P.encode_recovery_v2(m.rec)
                self.committed.append(s.store)
                if P.recovery_v2_defect(m.rec) != P.RV2_DEFECT_NONE:
                    s.violations.append(f"committed a defective record (defect {P.recovery_v2_defect(m.rec)}, state {m.rec.state})")
            d.commit(ok)
        elif act.kind == U.UA_F4_READ:
            ok = not s.chance("read_fail")
            d.f4read(ok, s.live.source)
        elif act.kind == U.UA_F4_WRITE:
            f4_words = s.live.source
            idx = act.reg - 274
            if not (0 <= idx < 6) or (f4_words[idx] & 1) == 0 or act.value != (f4_words[idx] & 0xFFFE):
                s.violations.append(f"F4 wrote {act.reg}={act.value} that is not a single-word clear of a Grid bit")
            ok = not s.chance("write_fail")
            if ok and not s.chance("write_lost"):
                s.apply(act.reg, act.value)
            s.writes.append((act.reg, act.value, True))
            d.f4write(ok)
        elif act.kind == U.UA_READ_FULL:
            d.read(not s.chance("read_fail"), s.live)
        elif act.kind == U.UA_WRITE:
            self.check_write(act)
            ok = not s.chance("write_fail")
            if ok and not s.chance("write_lost"):
                s.apply(act.reg, act.value)
            s.writes.append((act.reg, act.value, False))
            d.write(ok)
        elif act.kind == U.UA_TERMINATE:
            stored = P.decode_recovery_v2(s.store) if s.store is not None else None
            if stored is None or stored.state == RS["CLEAR"]:   # F-02: R2 clears the leases' durable markers; the recovery record (the latch) must already be in the STORE
                s.violations.append("R2 terminate-in-place with no durable non-CLEAR recovery record in the store")
            changed = d.e.obligation_open and not s.terminated
            s.terminated = True
            d.term(changed)
        self.check_state(prev_stage)
        return act

    def check_write(self, act: U.UrmAction) -> None:
        d, s = self.d, self.s
        m = d.m
        v = s.violations
        p = d.e.profile
        reg, val = act.reg, act.value
        if m.durable_lost:
            v.append(f"a URM write while the durable store is lost: {reg}")
        if not (reg in (230, 244) or 256 <= reg <= 261 or 268 <= reg <= 273 or 274 <= reg <= 279):
            v.append(f"write outside E1: {reg}")
            return
        if d.e.profile_class != U.PC_VALID:
            v.append(f"a URM write without a valid profile: {reg}")
            return
        if m.stage in (U.UST_R3_WRITE,) and not (m.rec.state == RS["APPLY_IN_PROGRESS"] and (m.rec.flags & K.kFlagApplyCommitted)):
            v.append("an R3 write without the APPLY_IN_PROGRESS record")
        if m.stage in (U.UST_R3_WRITE,):
            stored = P.decode_recovery_v2(s.store) if s.store is not None else None   # F-02 / F-03: the DURABLE store, compared before every R3 write
            if stored is None or not (stored.state == RS["APPLY_IN_PROGRESS"] and (stored.flags & K.kFlagApplyCommitted)):
                v.append("an R3 write while the durable store does not hold the committed APPLY_IN_PROGRESS record")
        if m.stage == U.UST_R3_WRITE and not self.owner_restored and m.mode != U.MODE_FULL and m.rec.reason != RR["OWNER_RESTORE"]:
            v.append("an R3 write in PROTECT_ONLY without the owner's RESTORE_PROFILE")
        if reg == 230 and val > p.reg230:
            v.append("230 written above the saved normal current")
        if 256 <= reg <= 261 and val > p.reg256_261[reg - 256]:
            v.append("a power written above the profile")
        if 268 <= reg <= 273 and val > p.reg268_273[reg - 268]:
            v.append("a target written above the profile")
        if reg == 244 and not (m.live.r244 == 0 and val == 2):
            v.append("244 written other than 0 to 2")
        if 274 <= reg <= 279:
            i = reg - 274
            if val & 1:
                if not (m.step.gated and m.step.raise_kind == G.RK_RETICK_SOURCE and p.reg274_279[i] == 1 and (d.e.tickable_mask >> i) & 1 and (m.live.source[i] & 1) == 0):
                    v.append("a Grid bit set outside an allowed gated re-tick")
                if F.f4_pending(m.f4):
                    v.append("a re-tick while F4 is pending")
            elif (val ^ m.live.source[i]) != (m.live.source[i] & 1):
                v.append("a source clear that changed bits other than bit 0")
        if m.step.gated and m.stage == U.UST_R3_WRITE:
            if d.e.grid_lost:
                v.append("a gated raise written while the grid is lost (F-13)")
            if not (d.e.ct_fresh and d.e.ownership_ok and d.e.bus_free) or not import_ok_for(s, d.e, m.step, m.live):
                v.append("a gated raise written without the gate's conditions true")

    def check_state(self, prev_stage: int) -> None:
        d, s = self.d, self.s
        m = d.m
        v = s.violations
        if m.stage == U.UST_IDLE and not m.durable_lost and m.rec.state != RS["CLEAR"]:
            v.append("stage IDLE with a record that is not CLEAR")
        if m.rec.state != RS["CLEAR"] and not U.urm_latch(m):
            v.append("a non-CLEAR record that is not a latch")
        pub = U.urm_published_state(m)
        if (pub == PS["RECOVERED"] and m.stage == U.UST_HOLD and prev_stage in (U.UST_R3_READ, U.UST_R3_CONFIRM, U.UST_R3_WAIT, U.UST_R3_WRITE, U.UST_FINAL_READ)
                and d.e.profile_class == U.PC_VALID):
            # the episode was FINISHED on this very tick (not a settle back into HOLD after a later trigger): the inverter must equal the profile now
            lv = s.live
            if not (U.urm_e1_equal(d.e.profile, lv) and U.urm_ctx_equal(d.e.profile, lv)):
                v.append("RECOVERED published for an inverter that does not equal the profile")
        self.prev_published = pub

    def run(self, max_ticks: int = 400, until_hold: bool = True) -> int:
        for n in range(max_ticks):
            self.tick()
            m = self.d.m
            if until_hold and m.stage in (U.UST_IDLE, U.UST_HOLD) and not m.commit_owed and not F.f4_pending(m.f4):
                return n + 1
        return -1


def new_duo(exe: Path, profile: P.FallbackProfileV2 | None, mode: int = 0, seed: int = 1, faults: dict | None = None, live_mut=None) -> tuple[Duo, Sim, Runner]:
    duo = Duo(exe)
    sim = Sim(profile if profile is not None else make_profile(), random.Random(seed), faults)
    if live_mut:
        live_mut(sim.live)
    run = Runner(duo, sim, profile, mode)
    return duo, sim, run


def done(duo: Duo) -> list:
    return duo.diffs


def lockstep_clean(duo: Duo, sim: Sim) -> bool:
    return not duo.diffs and not sim.violations


trig_pool = [(F4R["SUPERVISION_LOST"], RR["SUPERVISION_LOST"]), (F4R["OWNER_STOP"], RR["OWNER_STOP"]), (F4R["BOOT_OPEN_OBLIGATION"], RR["BOOT_OPEN_OBLIGATION"]),
             (F4R["PROTECTION_DATA_UNTRUSTED"], RR["PROTECTION_DATA_UNTRUSTED"]), (F4R["GRID_LOSS"], RR["GRID_LOSS"]), (F4R["HA_HAZARD"], RR["HA_HAZARD"]),
             (F4R["BREACH_AT_FLOOR"], RR["BREACH_AT_FLOOR"]), (F4R["OWNER_END_KEEP"], RR["OWNER_END_KEEP"])]



def random_scenario(seed: int, exe_path: Path) -> tuple[Duo, Sim, Runner, dict]:
    rg = random.Random(seed)
    pr = make_profile(sources=[rg.choice((0, 1)) for _ in range(6)], targets=[rg.choice((0, 5, 80, 100)) for _ in range(6)], powers=[rg.choice((1500, 3000, 8000)) for _ in range(6)],
                      r230=rg.choice((120, 150, 185)))
    have_profile = rg.random() < 0.9
    faults = {"read_fail": rg.choice((0, 0, 0.1, 0.3)), "write_fail": rg.choice((0, 0, 0.1, 0.3)), "write_lost": rg.choice((0, 0, 0.05, 0.2)), "commit_fail": rg.choice((0, 0, 0.2, 0.5))}
    duo, sim, run = new_duo(exe_path, pr if have_profile else None, mode=rg.choice((0, 1)), seed=seed * 7 + 1, faults=faults)
    sim.p = pr
    sim.live = live_of(pr)
    for i in range(6):
        if rg.random() < 0.4:
            sim.live.source[i] = rg.choice((0, 1))
        if rg.random() < 0.2:
            sim.live.power[i] = rg.choice((1500, 3000, 8000))
        if rg.random() < 0.2:
            sim.live.target[i] = rg.choice((0, 5, 80, 100))
    if rg.random() < 0.5:
        sim.live.r230 = rg.choice((5, 60, 120, 150, 185))
    if rg.random() < 0.15:
        sim.live.r244 = 0
    if rg.random() < 0.08:
        sim.live.r232 ^= 1  # a CTX difference
    return duo, sim, run, {"rg": rg, "have_profile": have_profile}


def directed(exe: Path) -> None:
    prof = make_profile()
    SUP, OWN = F4R["SUPERVISION_LOST"], F4R["OWNER_STOP"]

    say("[2] directed scenarios")

    def scenario(name: str, mode: int = 0, profile=prof, faults=None, seed: int = 1, live_mut=None):
        duo, sim, run = new_duo(exe, profile, mode, seed, faults, live_mut)
        return name, duo, sim, run

    # S1: supervision lost, an F4-able lease open, PROTECT_ONLY
    name, duo, sim, run = scenario("S1")
    sim.live.source = [1, 0, 0, 1, 0, 0]
    sim.live.r230 = 60
    duo.env(obligation_open=True, feature_mask=1, ceiling_latched_w=11000)
    duo.trig(SUP, RR["SUPERVISION_LOST"])
    check("S1 a trigger sets the RAM latch and PREEMPT_REQUIRED at once (published PROTECTING), the record carries the latched ceiling 11000 and the profile generation",
          U.urm_latch(duo.m) and duo.m.rec.state == RS["PREEMPT_REQUIRED"] and U.urm_published_state(duo.m) == PS["PROTECTING"] and duo.m.rec.latched_ceiling_w == 11000
          and duo.m.rec.profile_generation == 3 and duo.m.rec.event_seq == 1)
    n = run.run()
    m = duo.m
    check("S1 PROTECT_ONLY: F4 clears both Grid bits (words 274 and 277 now 0), the lease is terminated, the episode ends HOLD with PROTECTED_ONLY_BLOCKED_RAISE (nothing is restored)",
          n > 0 and m.stage == U.UST_HOLD and m.rec.result == RE["PROTECTED_ONLY_BLOCKED_RAISE"] and sim.live.source == [0] * 6 and m.rec.f4_slots == 0b1001 and sim.terminated)
    check("S1 published PROTECTIVE_HOLD, the record is valid, 230 stays at 60 (never raised by PROTECT_ONLY), no write other than F4's two clears",
          U.urm_published_state(m) == PS["PROTECTIVE_HOLD"] and P.recovery_v2_defect(m.rec) == 0 and sim.live.r230 == 60 and [w for w in sim.writes] == [(274, 0, True), (277, 0, True)])
    for _ in range(60):  # a returning heartbeat is not an input: nothing changes, nothing clears
        run.tick()
    check("S1 sixty more ticks (HA back, readiness true): still HOLD, latched", duo.m.stage == U.UST_HOLD and U.urm_latch(duo.m) and duo.m.rec.state == RS["LATCHED_COMPLETE"])
    duo.env(ready=False)
    check("S1 REACTIVATE is refused while readiness is false (not ready)", duo.own("reactivate") == U.URF_NOT_READY)
    duo.env(ready=True, profile_class=U.PC_NOT_CAPTURED)
    check("S1 RESTORE_PROFILE is refused without a valid profile", duo.own("restore") == U.URF_NO_PROFILE)
    duo.env(profile_class=U.PC_VALID)
    run.owner_restored = True
    check("S1 RESTORE_PROFILE from the terminal state is accepted", duo.own("restore") == U.URF_OK and duo.m.stage == U.UST_R3_READ)
    n = run.run(300)
    check("S1 R3: 230 raised through the gate (sized to a multiple of 5 A), slot 1 and slot 4 re-ticked one per step, the run ends APPLIED_VERIFIED and the inverter EQUALS the profile",
          n > 0 and m.rec.result == RE["APPLIED_VERIFIED"] and U.urm_e1_equal(prof, sim.live) and U.urm_ctx_equal(prof, sim.live) and m.rec.state == RS["LATCHED_COMPLETE"])
    check("S1 published RECOVERED, the step journal is committed (last step the second re-tick, index 43), FROM was stored by the APPLY_IN_PROGRESS commit",
          U.urm_published_state(m) == PS["RECOVERED"] and m.rec.last_step == 43 and m.rec.flags & 2 and m.rec.from_230 == 60 and m.raises >= 3)
    check("S1 the restore wrote only after the committed APPLY_IN_PROGRESS record (a record with FROM 60 A was stored before the first R3 write)",
          any(P.decode_recovery_v2(b).state == RS["APPLY_IN_PROGRESS"] and P.decode_recovery_v2(b).from_230 == 60 for b in run.committed))
    duo.env(ready=False)
    check("S1 ACCEPT without the attestation is refused", (duo.env(attest=False), duo.own("accept"))[1] == U.URF_NO_ATTEST)
    duo.env(ready=True, attest=True)
    check("S1 REACTIVATE clears the latch: CLEAR record, event_seq kept, IDLE, ring entry written",
          duo.own("reactivate") == U.URF_OK and duo.m.stage == U.UST_IDLE and duo.m.rec.state == RS["CLEAR"] and duo.m.rec.event_seq == 1 and duo.m.ring_ready and not U.urm_latch(duo.m))
    check("S1 lockstep C++ == model and no property violation", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()

    # S1v (supply limit, 21 Dec 2026): the episode record stores effective_ceiling_w(the latched ceiling FACT). The fact is bounded by the LIVE cap in the firmware glue (ceiling_fact_w, tested in the runtime
    # harness and in test_supply_limit.py); this suite pins what the recovery machine does with it: 0 and every value up to the compile-time hard ENVELOPE (19,000 W) are stored as they are (0 = the 11,000 W
    # default), a value above the envelope is stored as the envelope, and the record it writes is never a defect (its domain check has the envelope as its only bound). The file ecco_urm_records.h text
    # is unchanged; its domain check now widens to the envelope through the shared constant, so the 11 kW limit at the factory 63 A rests on the glue bound, not on this check (stated in the docs).
    for fact_w, want_w in ((0, 11000), (-5, 11000), (3000, 3000), (11000, 11000), (11001, 11001), (15000, 15000), (18999, 18999), (19000, 19000), (19001, 19000), (25000, 19000), (65535, 19000)):
        name, duo, sim, run = scenario("S1v")
        sim.live.source = [1, 0, 0, 1, 0, 0]
        sim.live.r230 = 60
        duo.env(obligation_open=True, feature_mask=1, ceiling_latched_w=fact_w)
        duo.trig(SUP, RR["SUPERVISION_LOST"])
        check(f"S1v ceiling fact {fact_w} W: the record carries {want_w} W at the trigger (the model and the C++ machine agree), and it is not a defect",
              duo.m.rec.latched_ceiling_w == want_w and P.recovery_v2_defect(duo.m.rec) == P.RV2_DEFECT_NONE, str(duo.m.rec.latched_ceiling_w))
        run.run()
        check(f"S1v ceiling fact {fact_w} W: the episode ends HOLD with the same {want_w} W in a valid record, lockstep C++ == model",
              duo.m.rec.latched_ceiling_w == want_w and P.recovery_v2_defect(duo.m.rec) == P.RV2_DEFECT_NONE and duo.m.stage == U.UST_HOLD and lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
        if fact_w == 0:
            # the same record with the envelope as the only bound: 11001 .. 19000 W read as valid, 19001 W is the domain defect (a record written under a raised limit stays readable)
            for ceil_w, defect in ((11000, P.RV2_DEFECT_NONE), (11001, P.RV2_DEFECT_NONE), (19000, P.RV2_DEFECT_NONE), (19001, P.RV2_DEFECT_DOMAIN)):
                rr = P.seal_recovery_v2(dataclasses.replace(duo.m.rec, latched_ceiling_w=ceil_w))
                check(f"S1v a stored HOLD record with a latched ceiling of {ceil_w} W: defect {defect} (the envelope is the only bound)", P.recovery_v2_defect(rr) == defect)
        duo.close()
    # S1b (FW4-01, round 4): a trigger in a HELD episode whose F4 run CLEARS a Grid tick that a verified restore put back classifies the result again from one fresh read (lockstep C++ == model)
    name, duo, sim, run = scenario("S1b")
    sim.live.source = [1, 0, 0, 1, 0, 0]
    sim.live.r230 = 60
    duo.env(obligation_open=True, feature_mask=1, ceiling_latched_w=11000)
    duo.trig(SUP, RR["SUPERVISION_LOST"])
    run.run()
    duo.env(ready=True, profile_class=U.PC_VALID)
    run.owner_restored = True
    duo.own("restore")
    run.run(300)
    m = duo.m
    check("S1b the restore verified (APPLIED_VERIFIED) and the inverter equals the profile, the episode is held", m.rec.result == RE["APPLIED_VERIFIED"] and U.urm_e1_equal(prof, sim.live) and m.stage == U.UST_HOLD and m.hold_reclass == 0)
    duo.trig(OWN, RR["OWNER_STOP"])
    run.run(300)
    check("S1b an F4 run in the held episode cleared the restored Grid ticks and the result is CLASSIFIED AGAIN (PROTECTED_ONLY_BLOCKED_RAISE, one fresh read), the stage is HOLD again; on 534374d the record kept APPLIED_VERIFIED",
          m.stage == U.UST_HOLD and m.rec.result == RE["PROTECTED_ONLY_BLOCKED_RAISE"] and m.hold_reclass == 1 and sim.live.source == [0] * 6 and not U.urm_e1_equal(prof, sim.live))
    duo.trig(OWN, RR["OWNER_STOP"])
    run.run(300)
    check("S1b a second trigger that finds every Grid bit already clear changes nothing more (the result stays, no new classification)", m.stage == U.UST_HOLD and m.rec.result == RE["PROTECTED_ONLY_BLOCKED_RAISE"] and m.hold_reclass == 1)
    check("S1b lockstep C++ == model and no property violation", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()

    # S1c (FW5-01 and FW5-09 / F7, round 5): the battery fields reach the lockstep (none of the 1,100 earlier scenarios set them: a wrong sign or a missing term of the discharge branch would have passed). The RE-TICK of a TICKABLE
    # slot (not running now) does not count the battery's discharge: the evening restore with the battery covering 4 kW and the CT at 500 W completes, with the reading missing too
    def held_episode(label, **env_kw):
        nm, d, sm, rn = scenario(label)
        sm.live.source = [1, 0, 0, 1, 0, 0]
        sm.live.r230 = 60
        d.env(obligation_open=True, feature_mask=1, ceiling_latched_w=11000)
        d.trig(SUP, RR["SUPERVISION_LOST"])
        rn.run()
        d.env(ready=True, profile_class=U.PC_VALID, import_latest_w=500, import_mean30_w=500, **env_kw)
        rn.owner_restored = True
        return d, sm, rn

    duo, sim, run = held_episode("S1c", batt_ok=True, batt_discharge_w=4000)
    duo.own("restore")
    run.run(300)
    m = duo.m
    check("S1c the evening restore with the battery covering 4 kW and the CT at 500 W re-ticks both tickable slots and verifies (the discharge is not counted for a re-tick of a slot that is not running; on 9a8ef71 it was held)",
          m.rec.result == RE["APPLIED_VERIFIED"] and m.holds == 0 and U.urm_e1_equal(prof, sim.live) and m.stage == U.UST_HOLD)
    check("S1c lockstep C++ == model and no property violation (the independent gate check includes the discharge rule)", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()
    duo, sim, run = held_episode("S1c2", batt_ok=False, batt_discharge_w=0)
    duo.own("restore")
    run.run(300)
    m = duo.m
    check("S1c ... and with NO battery reading a tickable re-tick is not held either (the reading is part of the discharge arithmetic only); the CT estimate still is", m.rec.result == RE["APPLIED_VERIFIED"] and m.holds == 0 and U.urm_e1_equal(prof, sim.live))
    check("S1c lockstep C++ == model (no reading)", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()
    # FW6-01 (round 6): this scenario pinned "2600 + 8985 + 500 > 11000 holds a tickable re-tick". The design changed on purpose (part H review VF-01: an evening restore at 2 kW of house load lost the night charge): the re-tick of a tickable slot
    # is judged against the house import alone WHEN the inverter's own clock was read too. The pin now states the path that keeps the whole test: the inverter clock was NOT read (clock_view_ok false), so the mask is the NTP view alone.
    duo, sim, run = held_episode("S1c3", batt_ok=True, batt_discharge_w=0, clock_view_ok=False)
    duo.env(import_latest_w=2600, import_mean30_w=2600)
    duo.own("restore")
    run.run(200)
    m = duo.m
    check("S1c ... and with the inverter's own clock NOT read the CT estimate still holds the re-tick: 2600 + 8985 + 500 > 11000: held with R_RAISE_NO_HEADROOM, nothing re-ticked (FW6-01: the kept path)", m.stage == U.UST_R3_WAIT and m.holds >= 1 and m.last_hold_reason == K.REASON_R1_BY_NAME["R_RAISE_NO_HEADROOM"] and sim.live.source == [0] * 6)
    duo.env(import_latest_w=500, import_mean30_w=500)
    run.run(400)
    check("S1c ... and it completes when the house load is gone", duo.m.rec.result == RE["APPLIED_VERIFIED"] and U.urm_e1_equal(prof, sim.live))
    check("S1c lockstep C++ == model (CT hold)", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()

    # FW8-01 (round 8, part J review V3-01): the discharge of a TICKABLE slot is not counted only while the cache shows the saved profile's slot times (times_view_ok). With a cache that is behind (the display moved a slot less than 90 s ago) the
    # battery covering 4 kW is counted like for any other slot: the whole old test holds the re-tick (4000 + 500 + 8985 + 500 > 11000), then the next poll (times_view_ok again) lets the restore complete
    duo, sim, run = held_episode("S1c4", batt_ok=True, batt_discharge_w=4000, times_view_ok=False)
    duo.own("restore")
    run.run(200)
    m = duo.m
    check("S1c4 a cache that does not show the saved profile's times: the battery covering 4 kW counts and holds the re-tick (R_RAISE_NO_HEADROOM), nothing re-ticked (on bb0a4f34: ticked, the discharge was not counted)",
          m.stage == U.UST_R3_WAIT and m.holds >= 1 and m.last_hold_reason == K.REASON_R1_BY_NAME["R_RAISE_NO_HEADROOM"] and sim.live.source == [0] * 6)
    duo.env(times_view_ok=True)
    run.run(400)
    check("S1c4 ... and it completes once the cache shows the profile's times again (the next poll): the restore verifies", duo.m.rec.result == RE["APPLIED_VERIFIED"] and U.urm_e1_equal(prof, sim.live))
    check("S1c4 lockstep C++ == model and no property violation (the independent gate check includes the slot-times fact)", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()
    duo, sim, run = held_episode("S1c5", batt_ok=False, batt_discharge_w=0, times_view_ok=False)
    duo.own("restore")
    run.run(200)
    m = duo.m
    check("S1c5 a cache that does not show the saved profile's times AND no battery reading: held (R_RAISE_CT_UNTRUSTED: the whole old test needs the reading), nothing re-ticked", m.stage == U.UST_R3_WAIT and m.holds >= 1 and m.last_hold_reason == K.REASON_R1_BY_NAME["R_RAISE_CT_UNTRUSTED"] and sim.live.source == [0] * 6)
    duo.close()
    duo, sim, run = held_episode("S1c6", batt_ok=True, batt_discharge_w=0, times_view_ok=False)
    duo.env(import_latest_w=3000, import_mean30_w=3000)
    duo.own("restore")
    run.run(200)
    m = duo.m
    check("S1c6 a cache that does not show the saved profile's times is no proof for the idle shortcut either, even if the inverter clock was read: 3000 + 8985 + 500 > 11000 holds the re-tick (R_RAISE_NO_HEADROOM)", m.stage == U.UST_R3_WAIT and m.holds >= 1 and m.last_hold_reason == K.REASON_R1_BY_NAME["R_RAISE_NO_HEADROOM"] and sim.live.source == [0] * 6)
    duo.close()

    # S1e (FW6-01, round 6, part H review VF-01): the evening restore with the house on the grid. With the inverter's own clock read too, the re-tick of a tickable slot is judged against the house import ALONE (the planned charge starts at the slot
    # start, hours away): 2600 W and 3000 W complete; a house that already leaves less than 500 W under the ceiling (10600 W) still holds it; a CT that is not fresh holds it; the other holds of the machine are untouched (lockstep C++ == model)
    duo, sim, run = held_episode("S1e", batt_ok=True, batt_discharge_w=0)
    duo.env(import_latest_w=3000, import_mean30_w=3000)
    duo.own("restore")
    run.run(300)
    m = duo.m
    check("S1e with the house importing 3000 W and the inverter clock read, both tickable slots are re-ticked and verified at once (no hold): the restore completes (on 4515eb5 it was held: 3000 + 8985 + 500 > 11000)", m.rec.result == RE["APPLIED_VERIFIED"] and m.holds == 0 and U.urm_e1_equal(prof, sim.live) and m.stage == U.UST_HOLD)
    check("S1e lockstep C++ == model and no property violation (the independent gate check states the idle rule)", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()
    duo, sim, run = held_episode("S1e2", batt_ok=True, batt_discharge_w=0)
    duo.env(import_latest_w=10600, import_mean30_w=10600)
    duo.own("restore")
    run.run(200)
    m = duo.m
    check("S1e a house that already imports 10600 W (10600 + 0 + 500 > 11000) holds the re-tick with R_RAISE_NO_HEADROOM: nothing is ticked into a breach the watch would answer with F4", m.stage == U.UST_R3_WAIT and m.holds >= 1 and m.last_hold_reason == K.REASON_R1_BY_NAME["R_RAISE_NO_HEADROOM"] and sim.live.source == [0] * 6)
    duo.env(import_latest_w=10500, import_mean30_w=10500)
    run.run(400)
    check("S1e ... golden: 10500 + 0 + 500 = 11000 is allowed (inclusive): the restore completes", duo.m.rec.result == RE["APPLIED_VERIFIED"] and U.urm_e1_equal(prof, sim.live))
    check("S1e lockstep C++ == model (the boundary)", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()
    duo, sim, run = held_episode("S1e3", batt_ok=True, batt_discharge_w=0)
    duo.env(import_latest_w=2000, import_mean30_w=2000, ct_fresh=False)
    duo.own("restore")
    run.run(200)
    m = duo.m
    check("S1e a CT that is not fresh still holds the re-tick (R_RAISE_CT_UNTRUSTED): a stale CT is not a measurement, whatever the idle rule says", m.stage == U.UST_R3_WAIT and m.holds >= 1 and m.last_hold_reason == K.REASON_R1_BY_NAME["R_RAISE_CT_UNTRUSTED"] and sim.live.source == [0] * 6)
    duo.env(ct_fresh=True)
    run.run(400)
    check("S1e ... and it completes when the CT is fresh again", duo.m.rec.result == RE["APPLIED_VERIFIED"] and U.urm_e1_equal(prof, sim.live))
    check("S1e lockstep C++ == model (CT hold)", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()
    duo, sim, run = held_episode("S1e4", batt_ok=True, batt_discharge_w=0)
    duo.env(import_latest_w=2000, import_mean30_w=2000, grid_lost=True)
    duo.own("restore")
    run.run(200)
    check("S1e a lost grid still holds the restore (no read, no re-tick: the islanded CT reads about 0 and says nothing)", duo.m.stage == U.UST_R3_READ and sim.live.source == [0] * 6)
    check("S1e lockstep C++ == model (grid lost)", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()

    # S1d (FW5-09 / F7): the kinds that DO count the discharge (a Grid slot's target raise) hold with the battery covering the load, and with no reading; the lockstep proves the sign and the term
    def target_episode(label, **env_kw):
        d, sm, rn = held_episode(label, **env_kw)
        sm.live.target[0] = 50   # the Grid slot 1 target is below the profile's 100: the restore owes a target raise (RK_RAISE_TARGET_GRID)
        return d, sm, rn

    duo, sim, run = target_episode("S1d", batt_ok=True, batt_discharge_w=10600)
    duo.own("restore")
    run.run(200)
    m = duo.m
    check("S1d a Grid slot's target raise with the battery covering 10.6 kW (CT 500: 500 + 10600 + 0 + 500 > 11000) is HELD (the discharge counts for this kind: FW4-02), the target stays 50",
          m.stage == U.UST_R3_WAIT and m.holds >= 1 and m.last_hold_reason == K.REASON_R1_BY_NAME["R_RAISE_NO_HEADROOM"] and sim.live.target[0] == 50)
    duo.env(batt_discharge_w=10499)
    run.run(400)
    check("S1d ... golden: at 10499 W (500 + 10499 + 500 = 11499 is still over): one watt does not matter, the boundary is 10000 W: held until the discharge falls to 10000 W", duo.m.stage == U.UST_R3_WAIT and sim.live.target[0] == 50)
    duo.env(batt_discharge_w=10000)
    run.run(400)
    check("S1d ... golden: at 10000 W (500 + 10000 + 500 = 11000, inclusive) the raise passes and the restore completes", duo.m.rec.result == RE["APPLIED_VERIFIED"] and U.urm_e1_equal(prof, sim.live))
    check("S1d lockstep C++ == model and no property violation", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()
    duo, sim, run = target_episode("S1d2", batt_ok=False, batt_discharge_w=0)
    duo.own("restore")
    run.run(200)
    m = duo.m
    check("S1d with NO battery reading the target raise is HELD with R_RAISE_CT_UNTRUSTED (fail closed), and proceeds when the reading is back",
          m.stage == U.UST_R3_WAIT and m.holds >= 1 and m.last_hold_reason == K.REASON_R1_BY_NAME["R_RAISE_CT_UNTRUSTED"] and sim.live.target[0] == 50)
    duo.env(batt_ok=True, batt_discharge_w=0)
    run.run(400)
    check("S1d ... (the reading back: the restore completes)", duo.m.rec.result == RE["APPLIED_VERIFIED"] and U.urm_e1_equal(prof, sim.live))
    check("S1d lockstep C++ == model (no reading)", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()

    # S2: FULL mode restores by itself after the slot has ended
    name, duo, sim, run = scenario("S2", mode=1)
    sim.live.source = [1, 0, 0, 1, 0, 0]
    duo.env(obligation_open=True)
    duo.trig(F4R["PROTECTION_DATA_UNTRUSTED"], RR["PROTECTION_DATA_UNTRUSTED"])
    duo.env(ct_fresh=False)
    n = run.run(120)
    m = duo.m
    check("S2 FULL, CT not fresh: F4 and terminate run, the restore HOLDS (nothing raised, gate says R_RAISE_CT_UNTRUSTED), the Grid bits stay cleared",
          m.stage in (U.UST_R3_WAIT, U.UST_R3_READ) and sim.live.source == [0] * 6 and m.last_hold_reason == R["R_RAISE_CT_UNTRUSTED"] and m.holds >= 2)
    duo.env(ct_fresh=True)
    n = run.run(400)
    check("S2 FULL, CT back: the restore completes by itself and verifies (APPLIED_VERIFIED); inverter equals the profile", n > 0 and m.rec.result == RE["APPLIED_VERIFIED"] and U.urm_e1_equal(prof, sim.live))
    check("S2 lockstep and properties", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()

    # S3: no profile
    name, duo, sim, run = scenario("S3", profile=None)
    sim.live.source = [1, 0, 0, 0, 0, 0]
    duo.env(obligation_open=True)
    duo.trig(OWN, RR["OWNER_STOP"])
    run.run(120)
    m = duo.m
    check("S3 no profile: F4 still clears the Grid bit, the result is PREEMPTED_NO_PROFILE (protect and hold), nothing but F4's clear is written",
          m.stage == U.UST_HOLD and m.rec.result == RE["PREEMPTED_NO_PROFILE"] and sim.live.source == [0] * 6 and [w for w in sim.writes] == [(274, 0, True)])
    check("S3 lockstep and properties", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()

    # S4: the restore cannot get headroom: BLOCKED_HEADROOM at the bound, with the held-back mask
    # FW6-01 (round 6): this scenario pins the WHOLE gate test for a re-tick (10100 + 8985 + 500 > 11000). The design changed on purpose (part H review VF-01): with the inverter's own clock read too, the re-tick of a tickable slot is judged
    # against the house import alone. The pin now states the path that keeps the whole test: the inverter clock NOT read (clock_view_ok false: the mask is the NTP view alone); S4c / S4d state the new path
    name, duo, sim, run = scenario("S4", mode=1)
    sim.live.source = [1, 0, 0, 1, 0, 0]
    sim.live.r230 = 60
    duo.env(obligation_open=True, import_latest_w=10200, import_mean30_w=10100, secs_to_slot_end=0, clock_view_ok=False)
    duo.trig(SUP, RR["SUPERVISION_LOST"])
    n = 0
    while n < 40000 and duo.m.stage != U.UST_HOLD:
        run.tick(5000)
        n += 1
    m = duo.m
    check("S4 the house import is near the ceiling: no Grid bit is ever re-ticked, the run ends at the bound (slot end + 1800 s, the last backoff 300 s) as BLOCKED_HEADROOM with the Grid bits still off",
          m.stage == U.UST_HOLD and m.rec.result == RE["BLOCKED_HEADROOM"] and m.rec.state == RS["BLOCKED"] and sim.live.source == [0] * 6 and 1800 <= n * 5 <= 2150,
          f"ticks={n} result={m.rec.result}")
    check("S4 held-back mask names exactly the two source slots, fault code R_RAISE_NO_HEADROOM",
          m.rec.held_back_mask == (1 << 2 | 1 << 5) and m.rec.fault_code == R["R_RAISE_NO_HEADROOM"])
    check("S4 published PROTECTIVE_HOLD; 230 was raised only while NO Grid bit was set (neutral: 10100 W + 500 W fits), never a re-tick",
          U.urm_published_state(m) == PS["PROTECTIVE_HOLD"] and sim.live.r230 == 185 and all(not (w[0] in range(274, 280) and w[1] & 1) for w in sim.writes))
    check("S4 lockstep and properties", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()

    # S4b: the ceiling latched at the lease start (9000 W) is honoured by the restore: 1500 + 8985 + 500 = 10985 W does not fit
    # (FW6-01: ... when the inverter's own clock was NOT read, the kept path; S4d states the ceiling with the clock read)
    name, duo, sim, run = scenario("S4b", mode=1)
    sim.live.source = [1, 0, 0, 1, 0, 0]
    duo.env(obligation_open=True, import_latest_w=1500, import_mean30_w=1400, secs_to_slot_end=0, ceiling_latched_w=9000, clock_view_ok=False)
    duo.trig(SUP, RR["SUPERVISION_LOST"])
    n = 0
    while n < 40000 and duo.m.stage != U.UST_HOLD:
        run.tick(5000)
        n += 1
    m = duo.m
    check("S4b the latched ceiling 9000 W is recorded and honoured: the re-tick never fits, BLOCKED_HEADROOM, no Grid bit written",
          m.rec.latched_ceiling_w == 9000 and m.rec.result == RE["BLOCKED_HEADROOM"] and sim.live.source == [0] * 6 and lockstep_clean(duo, sim), str(duo.diffs[:1]) + str(sim.violations[:2]))
    duo.close()

    # S4c / S4d (FW6-01): with the inverter's own clock read, the re-tick is judged against the house import alone: 10100 W of house leaves 500 W under the ceiling (10100 + 500 <= 11000): the restore completes; the latched ceiling
    # of the lease still bounds the house (9000 W: 8600 + 500 = 9100 > 9000: never re-ticked, BLOCKED_HEADROOM)
    name, duo, sim, run = scenario("S4c", mode=1)
    sim.live.source = [1, 0, 0, 1, 0, 0]
    sim.live.r230 = 60
    duo.env(obligation_open=True, import_latest_w=10200, import_mean30_w=10100, secs_to_slot_end=0, clock_view_ok=True)
    duo.trig(SUP, RR["SUPERVISION_LOST"])
    n = 0
    while n < 4000 and duo.m.stage != U.UST_HOLD:
        run.tick(5000)
        n += 1
    m = duo.m
    check("S4c with the inverter clock read and the house at 10100 W (10200 latest: 10200 + 500 <= 11000) the Grid bits ARE re-ticked and the restore completes: the planned charge is not added for a slot that cannot start now",
          m.stage == U.UST_HOLD and m.rec.result == RE["APPLIED_VERIFIED"] and U.urm_e1_equal(prof, sim.live) and lockstep_clean(duo, sim), f"ticks={n} result={m.rec.result} " + str(duo.diffs[:1]) + str(sim.violations[:2]))
    duo.close()
    name, duo, sim, run = scenario("S4d", mode=1)
    sim.live.source = [1, 0, 0, 1, 0, 0]
    duo.env(obligation_open=True, import_latest_w=8600, import_mean30_w=8600, secs_to_slot_end=0, ceiling_latched_w=9000, clock_view_ok=True)
    duo.trig(SUP, RR["SUPERVISION_LOST"])
    n = 0
    while n < 40000 and duo.m.stage != U.UST_HOLD:
        run.tick(5000)
        n += 1
    m = duo.m
    check("S4d the latched ceiling 9000 W bounds the house even for an idle re-tick (8600 + 500 = 9100 > 9000): BLOCKED_HEADROOM, no Grid bit written, the record keeps 9000",
          m.rec.latched_ceiling_w == 9000 and m.rec.result == RE["BLOCKED_HEADROOM"] and sim.live.source == [0] * 6 and lockstep_clean(duo, sim), str(duo.diffs[:1]) + str(sim.violations[:2]))
    duo.close()

    # S5: a foreign writer: ownership read fails -> REFUSE FOREIGN -> hold; a silently lost write twice -> BLOCKED_APPLY_FAILED
    name, duo, sim, run = scenario("S5", mode=1)
    sim.live.source = [1, 0, 0, 0, 0, 0]
    duo.env(obligation_open=True, ownership_ok=False)
    duo.trig(SUP, RR["SUPERVISION_LOST"])
    for _ in range(200):
        run.tick()
    m = duo.m
    check("S5 foreign (ownership mismatch): no raise is written and the hold reason is FOREIGN", m.last_hold_reason == K.kReasonForeign and sim.live.source == [0] * 6 and m.stage in (U.UST_R3_WAIT, U.UST_R3_READ))
    duo.close()
    name, duo, sim, run = scenario("S5b", mode=0, faults={"write_lost": 1.0})
    sim.live.source = [1, 0, 0, 0, 0, 0]
    duo.env(obligation_open=True)
    duo.trig(SUP, RR["SUPERVISION_LOST"])
    # F4's own clear is lost too: F4 keeps trying (UNCONFIRMED after five), the machine never gives up silently
    for _ in range(120):
        run.tick()
    m = duo.m
    check("S5b F4 whose writes are all lost goes UNCONFIRMED, the record is BLOCKED_PROTECT_UNCONFIRMED (published PROTECTIVE_HOLD) and F4 keeps trying every 15 s",
          m.f4.state == F.F4_UNCONFIRMED and m.rec.result == RE["BLOCKED_PROTECT_UNCONFIRMED"] and U.urm_published_state(m) == PS["PROTECTIVE_HOLD"] and F.f4_pending(m.f4) and m.f4.unconfirmed >= 1)
    sim.f["write_lost"] = 0.0
    run.run(80)
    check("S5b the write works again: F4 verifies, the record returns to an ordinary open episode and the machine goes on to HOLD", m.stage == U.UST_HOLD and m.f4.state == F.F4_VERIFIED and sim.live.source == [0] * 6)
    check("S5b lockstep and properties", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()
    # a write that does not take during R3 (not F4): after F4 verified, lose the 230 write twice
    name, duo, sim, run = scenario("S5c", mode=1)
    sim.live.r230 = 60
    duo.env(obligation_open=False)
    duo.trig(F4R["GRID_LOSS"], RR["GRID_LOSS"])
    sim.f["write_lost"] = 1.0
    run.run(100)
    m = duo.m
    check("S5c GRID_LOSS with nothing open and the live state equal to the profile except a lower 230: F4 is NOT started (deferred, nothing to stop), R3 raises 230 through the gate, the write is lost twice: BLOCKED_APPLY_FAILED",
          m.f4.runs == 0 and m.stage == U.UST_HOLD and m.rec.result == RE["BLOCKED_APPLY_FAILED"] and m.rec.verify_mismatches == 2 and sim.live.r230 == 60, f"stage={m.stage} res={m.rec.result} runs={m.f4.runs}")
    check("S5c lockstep and properties", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()

    # S6: a commit failure never blocks F4; the record is committed later
    name, duo, sim, run = scenario("S6", faults={"commit_fail": 1.0})
    sim.live.source = [1, 0, 0, 1, 0, 0]
    duo.env(obligation_open=True)
    duo.trig(OWN, RR["OWNER_STOP"])
    for _ in range(60):
        run.tick()
    # CHANGED DELIBERATELY (F-02): this check used to pin that R2 and HOLD proceed while every commit fails, which is the defect (the leases' durable markers are cleared while the store holds
    # no record, so a reboot finds no obligation and no latch). F4 is still never blocked; R2 waits for the durable record.
    check("S6 every commit fails: F4 still verifies (both Grid bits cleared); R2 does NOT run (the machine waits in TERMINATE, the lease is not retired) and the commit stays owed",
          sim.live.source == [0] * 6 and duo.m.stage == U.UST_TERMINATE and duo.m.commit_owed and not sim.terminated and sim.store is None)
    sim.f["commit_fail"] = 0.0
    for _ in range(80):
        run.tick()
    check("S6 when the store works the record is committed and valid, and only then R2 runs and the machine reaches HOLD", not duo.m.commit_owed and sim.store is not None and P.recovery_v2_defect(P.decode_recovery_v2(sim.store)) == 0
          and sim.terminated and duo.m.stage == U.UST_HOLD)
    check("S6 lockstep and properties", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()

    # S7: an emergency in the middle of a restore stops restoring
    name, duo, sim, run = scenario("S7", mode=1)
    sim.live.source = [1, 0, 0, 1, 0, 0]
    sim.live.r230 = 60
    duo.env(obligation_open=True)
    duo.trig(SUP, RR["SUPERVISION_LOST"])
    for _ in range(400):
        run.tick()
        if duo.m.stage in (U.UST_R3_WRITE, U.UST_R3_CONFIRM):
            break
    stage_before = duo.m.stage
    sim.live.source[1] |= 1  # somebody ticks a Grid bit at the display: the owner's emergency stop
    duo.trig(OWN, RR["OWNER_STOP"])
    run.run(200)
    check("S7 an emergency during R3: the machine returns to protect (F4 clears ALL Grid bits again), then goes on as the mode says; the latch never dropped",
          stage_before in (U.UST_R3_WRITE, U.UST_R3_CONFIRM) and U.urm_latch(duo.m) and duo.m.f4.runs >= 2 and duo.m.stage in (U.UST_HOLD, U.UST_R3_READ, U.UST_R3_WAIT, U.UST_R3_WRITE, U.UST_R3_CONFIRM))
    check("S7 lockstep and properties", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()

    # S8: the proportional latch: nothing to stop, nothing written, equal to the profile: the latch clears itself
    name, duo, sim, run = scenario("S8")
    duo.env(obligation_open=False)
    duo.trig(F4R["GRID_LOSS"], RR["GRID_LOSS"])
    run.run(60)
    check("S8 GRID_LOSS with nothing open and the inverter at the profile: nothing is written, F4 never runs, the latch SELF-CLEARS (IDLE, ring entry ALREADY_AT_PROFILE)",
          duo.m.stage == U.UST_IDLE and duo.m.f4.runs == 0 and not sim.writes and duo.m.ring_ready and duo.m.ring.result == RE["ALREADY_AT_PROFILE"] and not U.urm_latch(duo.m))
    check("S8 lockstep and properties", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()

    # S9b: a live state that is only LOWER than the profile is not a reason for F4
    name, duo, sim, run = scenario("S9b")
    sim.live.power = [1000, 3000, 3000, 3000, 3000, 3000]
    duo.env(obligation_open=False)
    duo.trig(F4R["GRID_LOSS"], RR["GRID_LOSS"])
    run.run(80)
    check("S9b GRID_LOSS with a live power BELOW the profile and nothing open: no F4, nothing written, the owed raise waits for the owner (PROTECTED_ONLY_BLOCKED_RAISE)",
          duo.m.f4.runs == 0 and not sim.writes and duo.m.rec.result == RE["PROTECTED_ONLY_BLOCKED_RAISE"] and duo.m.stage == U.UST_HOLD and lockstep_clean(duo, sim))
    duo.close()

    # S9: R1 lowering with a valid profile: 244 = 0 and a power above the profile are lowered by PROTECT (no restore), F4 not needed
    name, duo, sim, run = scenario("S9")
    sim.live.r244 = 0
    sim.live.power = [3000, 6000, 3000, 3000, 3000, 3000]
    duo.env(obligation_open=False)
    duo.trig(F4R["GRID_LOSS"], RR["GRID_LOSS"])
    run.run(80)
    check("S9 live more permissive than the profile (244 = 0, a power above it): F4 runs (the contract's condition), PROTECT lowers 244 to 2 and the power (register 257) to the profile; the owed re-ticks wait for the owner (PROTECTED_ONLY_BLOCKED_RAISE)",
          [w for w in sim.writes] == [(274, 0, True), (277, 0, True), (244, 2, False), (257, 3000, False)] and duo.m.f4.runs == 1 and duo.m.rec.result == RE["PROTECTED_ONLY_BLOCKED_RAISE"])
    check("S9 lockstep and properties", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()

    # S10 (F-02): the recovery record must be DURABLE before R2 retires a lease and before the first R3 write (the property check compares the STORE, not the RAM record)
    name, duo, sim, run = scenario("S10", mode=1, faults={"commit_fail": 1.0})
    sim.live.source = [1, 0, 0, 1, 0, 0]
    sim.live.r230 = 60
    duo.env(obligation_open=True)
    duo.trig(SUP, RR["SUPERVISION_LOST"])
    for _ in range(120):
        run.tick()
    m = duo.m
    check("S10 FULL mode, every commit fails: F4 clears both Grid bits, R2 does NOT retire the lease (waits in TERMINATE), nothing is raised, the store holds no record",
          sim.live.source == [0] * 6 and m.stage == U.UST_TERMINATE and not sim.terminated and sim.store is None and all(w[2] for w in sim.writes), f"stage={m.stage} writes={sim.writes}")
    sim.f["commit_fail"] = 0.0
    run.run(600)
    check("S10 the store works again: R2 runs after the record is stored, the FULL restore completes and verifies", sim.terminated and m.rec.result == RE["APPLIED_VERIFIED"] and U.urm_e1_equal(prof, sim.live))
    check("S10 lockstep and properties (the store held APPLY_IN_PROGRESS before every R3 write, a record before the terminate)", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()

    # S10b (F-02): the APPLY_IN_PROGRESS commit fails when the restore begins: no R3 write at all, the restore ends at its bound (a commit that never succeeds)
    name, duo, sim, run = scenario("S10b", mode=1)
    sim.live.source = [1, 0, 0, 1, 0, 0]
    sim.live.r230 = 60
    duo.env(obligation_open=True, secs_to_slot_end=0)
    duo.trig(SUP, RR["SUPERVISION_LOST"])
    for _ in range(400):
        run.tick()
        if duo.m.stage == U.UST_R3_BEGIN:
            break
    m = duo.m
    sim.f["commit_fail"] = 1.0
    writes_before = len(sim.writes)
    for _ in range(300):
        run.tick(5000)
    check("S10b the APPLY_IN_PROGRESS commit fails: after 1500 s the restore still waits in R3_BEGIN, not one inverter write was made, the durable store never held APPLY_IN_PROGRESS",
          m.stage == U.UST_R3_BEGIN and len(sim.writes) == writes_before and not any(P.decode_recovery_v2(b).state == RS["APPLY_IN_PROGRESS"] for b in run.committed), f"stage={m.stage}")
    for _ in range(100):
        run.tick(5000)
    check("S10b past the R3 bound (slot end + 1800 s) the restore ends BLOCKED_APPLY_FAILED with still no R3 write", m.stage == U.UST_HOLD and m.rec.result == RE["BLOCKED_APPLY_FAILED"] and len(sim.writes) == writes_before)
    check("S10b lockstep and properties", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()

    # S11 (B7, F-03): an emergency whose F4 WROTE and left the inverter equal to the profile on E1 does NOT clear its own latch (the proportional latch needs episode_slots == 0)
    prof0 = make_profile(sources=(0, 0, 0, 0, 0, 0))
    name, duo, sim, run = scenario("S11", profile=prof0)
    sim.live.source = [1, 0, 0, 0, 0, 0]
    duo.env(obligation_open=False)
    duo.trig(OWN, RR["OWNER_STOP"])
    run.run(120)
    m = duo.m
    check("S11 owner stop, F4 clears slot 1, the inverter then equals the profile: the latch STAYS (HOLD, record not CLEAR); it is not an episode that wrote nothing",
          sim.live.source == [0] * 6 and m.f4.episode_slots == 1 and m.stage == U.UST_HOLD and U.urm_latch(m) and m.rec.state != RS["CLEAR"] and not m.ring_ready, f"stage={m.stage} slots={m.f4.episode_slots}")
    check("S11 lockstep and properties", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()

    # S12 (B12, F-03): GRID_LOSS with an obligation OPEN and the live state equal to the profile still runs F4 (the deferred read decides on the open obligation)
    name, duo, sim, run = scenario("S12")
    duo.env(obligation_open=True)
    duo.trig(F4R["GRID_LOSS"], RR["GRID_LOSS"])
    run.run(120)
    m = duo.m
    check("S12 GRID_LOSS with a lease open and the inverter equal to the profile: F4 runs (both profile Grid bits cleared), the lease is ended in place, the latch stays",
          m.f4.runs == 1 and sim.live.source == [0] * 6 and sim.terminated and m.stage == U.UST_HOLD and U.urm_latch(m), f"runs={m.f4.runs} stage={m.stage}")
    check("S12 lockstep and properties", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()

    # S13 (WS-05): a Grid bit that a transaction already in flight puts back AFTER F4 verified is stopped again (F4 re-runs, bounded), also at the final read
    for where, st_name in (("lower", U.UST_P_LOWER_READ), ("final", U.UST_FINAL_READ)):
        name, duo, sim, run = scenario("S13" + where)
        sim.live.source = [1, 0, 0, 0, 0, 0]
        duo.env(obligation_open=True)
        duo.trig(OWN, RR["OWNER_STOP"])
        for _ in range(200):
            if duo.m.stage == st_name:
                break
            run.tick()
        sim.live.source[3] |= 1   # the START block of a Free Power overlay that was admitted before the trigger lands now
        run.tick()
        m = duo.m
        check(f"S13 the read at the {where} step sees the re-ticked bit and F4 is asked again AT ONCE (the machine returns to the F4 stage, not on to R2)", m.stage == U.UST_P_F4 and m.refires == 1 and F.f4_pending(m.f4), f"stage={m.stage} refires={m.refires}")
        run.run(200)
        check(f"S13 a Grid bit re-ticked after F4 verified (seen at the {where} read): F4 runs again, the bit is cleared again, the episode ends HOLD with every Grid bit off",
              m.f4.runs == 2 and m.refires == 1 and sim.live.source == [0] * 6 and m.stage == U.UST_HOLD, f"runs={m.f4.runs} refires={m.refires} src={sim.live.source}")
        check(f"S13 ({where}) lockstep and properties", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
        duo.close()
    name, duo, sim, run = scenario("S13c")   # a writer that re-ticks every time: bounded, then the existing classification stands (held, never a loop)
    sim.live.source = [1, 0, 0, 0, 0, 0]
    duo.env(obligation_open=True)
    duo.trig(OWN, RR["OWNER_STOP"])
    for _ in range(600):
        if duo.m.stage == U.UST_HOLD and not F.f4_pending(duo.m.f4):
            break
        if duo.m.stage == U.UST_P_LOWER_READ or duo.m.stage == U.UST_FINAL_READ:
            sim.live.source[2] |= 1
        run.tick()
    check("S13 a writer that re-ticks at every read: F4 is re-run at most kF4RefireMax times, then the machine holds (no loop)", duo.m.refires == U.kF4RefireMax and duo.m.stage == U.UST_HOLD, f"refires={duo.m.refires} stage={duo.m.stage}")
    check("S13c lockstep and properties", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()

    # S15 (F-13): FULL mode and the grid is lost: R1 and R2 run, but no restore starts (no read, no write) until the grid is back; the owed raises are then made through the gate
    name, duo, sim, run = scenario("S15", mode=1)
    sim.live.source = [1, 0, 0, 1, 0, 0]
    sim.live.r230 = 60
    duo.env(obligation_open=True, grid_lost=True)
    duo.trig(F4R["GRID_LOSS"], RR["GRID_LOSS"])
    for _ in range(120):
        run.tick()
    m = duo.m
    check("S15 FULL mode, grid lost: F4 and R2 run, then the restore WAITS (stage R3 read, nothing raised, only F4's clears were written)",
          sim.live.source == [0] * 6 and sim.terminated and m.stage == U.UST_R3_READ and sim.live.r230 == 60 and all(w[2] for w in sim.writes), f"stage={m.stage}")
    duo.env(grid_lost=False)
    run.run(400)
    check("S15 the grid returns: the FULL restore runs by itself and verifies", m.rec.result == RE["APPLIED_VERIFIED"] and U.urm_e1_equal(prof, sim.live))
    check("S15 lockstep and properties (no raise while the grid was lost)", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()
    name, duo, sim, run = scenario("S15b", mode=1)   # a raise planned just before the grid is lost is held at the write
    sim.live.source = [1, 0, 0, 1, 0, 0]
    sim.live.r230 = 60
    duo.env(obligation_open=True, secs_to_slot_end=0)
    duo.trig(SUP, RR["SUPERVISION_LOST"])
    for _ in range(600):
        if duo.m.stage == U.UST_R3_WRITE and duo.m.step.gated:
            break
        run.tick()
    n_before = len(sim.writes)
    at_write_stage = duo.m.stage == U.UST_R3_WRITE and duo.m.step.gated
    duo.env(grid_lost=True)
    run.tick()
    check("S15b a gated raise is planned, then the grid is lost before the write: the write is NOT made, the step is held", at_write_stage and len(sim.writes) == n_before and duo.m.stage == U.UST_R3_WAIT and duo.m.last_hold_reason == R["R_RAISE_CT_UNTRUSTED"], f"stage={duo.m.stage}")
    check("S15b lockstep and properties", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()

    # S14: the gate is asked AGAIN at the moment of the R3 write: the CT turns stale between the plan of a gated raise and its write: nothing is written, the step is held
    name, duo, sim, run = scenario("S14", mode=1)
    sim.live.source = [1, 0, 0, 1, 0, 0]
    sim.live.r230 = 60
    duo.env(obligation_open=True, secs_to_slot_end=0)
    duo.trig(SUP, RR["SUPERVISION_LOST"])
    for _ in range(600):
        if duo.m.stage == U.UST_R3_WRITE and duo.m.step.gated:
            break
        run.tick()
    m = duo.m
    n_before = len(sim.writes)
    at_write_stage = m.stage == U.UST_R3_WRITE and m.step.gated
    duo.env(ct_fresh=False)
    run.tick()
    check("S14 a gated raise is planned, then the CT turns stale before the write: the write is NOT made and the step is held (R3_WAIT, reason CT untrusted)",
          at_write_stage and len(sim.writes) == n_before and m.stage == U.UST_R3_WAIT and m.last_hold_reason == R["R_RAISE_CT_UNTRUSTED"], f"stage={m.stage} hold={m.last_hold_reason}")
    check("S14 lockstep and properties", lockstep_clean(duo, sim), str(duo.diffs[:2]) + str(sim.violations[:3]))
    duo.close()

    say("[3] fault injection: reboot in every stage, a lost store, a defective record, each record state at boot")
    # a reference run to count its ticks, then a reboot after every tick
    def reference(rebo: int | None, faults=None):
        duo, sim, run = new_duo(exe, prof, mode=1, seed=5, faults=faults)
        sim.live.source = [1, 0, 0, 1, 0, 0]
        sim.live.r230 = 60
        duo.env(obligation_open=True)
        duo.trig(SUP, RR["SUPERVISION_LOST"])
        ticks = 0
        rebooted = False
        while ticks < 600:
            run.tick()
            ticks += 1
            if rebo is not None and ticks == rebo and not rebooted:
                rebooted = True
                stage_at = duo.m.stage
                duo.reset()
                store = sim.store
                if store is None:
                    duo.boot(P.LOAD_ABSENT, None, not sim.terminated)
                else:
                    duo.boot(P.LOAD_OK, P.decode_recovery_v2(store), not sim.terminated)
                sim.stage_at_reboot = stage_at
            if duo.m.stage in (U.UST_HOLD, U.UST_IDLE) and not duo.m.commit_owed and not F.f4_pending(duo.m.f4) and (rebo is None or rebooted):
                break
        return duo, sim, run, ticks

    d0, s0, r0, total = reference(None)
    check("reference run (FULL, a lease open, 230 at 60 A): reaches HOLD with the inverter equal to the profile", d0.m.rec.result == RE["APPLIED_VERIFIED"] and U.urm_e1_equal(prof, s0.live) and lockstep_clean(d0, s0))
    d0.close()
    bad_reboot = []
    stages_seen = set()
    for rebo in range(1, total, 1):
        d1, s1, r1, _ = reference(rebo)
        stages_seen.add(getattr(s1, "stage_at_reboot", -1))
        ok_end = (d1.m.stage in (U.UST_HOLD, U.UST_IDLE) and U.urm_latch(d1.m) is not None)
        safe_end = (s1.live.source == [0] * 6 or U.urm_e1_equal(prof, s1.live) or d1.m.stage in (U.UST_HOLD,)) and not s1.violations
        if d1.diffs or not ok_end or not safe_end:
            bad_reboot.append((rebo, d1.diffs[:1], s1.violations[:1], d1.m.stage))
        d1.close()
    check(f"a power cycle after each of the {total - 1} ticks of the run (every stage: {sorted(stages_seen)}): C++ equals the model, no violation, the episode always ends protected (HOLD or restored)", not bad_reboot, str(bad_reboot[:2]))

    # boot with each record state
    def boot_with(rec: P.RecoveryRecordV2 | None, load: int, live_mut=None, mode: int = 0, obl: bool = False):
        duo, sim, run = new_duo(exe, prof, mode, 9)
        if live_mut:
            live_mut(sim.live)
        duo.boot(load, rec, obl)
        return duo, sim, run

    def mkrec(state, result, reason="SUPERVISION_LOST", committed=False, **kw) -> P.RecoveryRecordV2:
        s = P.RecoveryRecordV2(magic=P.RECOVERY_V2_MAGIC, schema=2, size=128, state=RS[state], reason=RR[reason], result=RE[result], event_seq=5, event_epoch=1, profile_generation=3,
                               profile_binding=prof.binding, mode_at_event=0, latched_ceiling_w=11000)
        if committed:
            s.flags |= 0x02
            s.from_244 = 2
            s.from_256_261 = [3000] * 6
            s.from_268_279 = [5] * 6 + [0] * 6
            s.from_230 = 60
            s.from_232 = 1
        for k, v in kw.items():
            setattr(s, k, v)
        return P.seal_recovery_v2(s)

    d, s, r = boot_with(None, P.LOAD_ABSENT)
    check("boot, record proven absent: IDLE, no latch, nothing to do", d.m.stage == U.UST_IDLE and not U.urm_latch(d.m))
    d.close()
    d, s, r = boot_with(P.recovery_v2_clear_record(7, 2), P.LOAD_OK, obl=True)
    r.run(80)
    check("boot, CLEAR record but a lease open: BOOT_OPEN_OBLIGATION episode, F4 first, event_seq continues (8), unexplained counter kept (2)",
          d.m.rec.event_seq == 8 and d.m.rec.unexplained_changes == 2 and d.m.rec.reason == RR["BOOT_OPEN_OBLIGATION"] and d.m.f4.runs == 1 and lockstep_clean(d, s))
    d.close()
    for state, result, committed in (("PREEMPT_REQUIRED", "NONE", False), ("LATCHED_COMPLETE", "PROTECTED_ONLY_BLOCKED_RAISE", False), ("LATCHED_COMPLETE", "PROTECTED_COMPLETE", False),
                                     ("BLOCKED", "BLOCKED_HEADROOM", True), ("BLOCKED", "BLOCKED_CONTEXT_MISMATCH", False)):
        rec = mkrec(state, result, committed=committed)
        d, s, r = boot_with(rec, P.LOAD_OK, live_mut=lambda l: l.source.__setitem__(1, 1))
        check(f"boot with a {state}/{result} record: the latch holds from the first instant, R1 re-asserted (a stray Grid bit is cleared), the machine settles and nothing is raised",
              U.urm_latch(d.m) and (r.run(100) > 0 or d.m.stage == U.UST_HOLD) and s.live.source[1] == 0 and d.m.f4.runs == 1 and lockstep_clean(d, s) and all(w[2] for w in s.writes if w[0] in range(274, 280)),
              str(d.diffs[:1]) + str(s.violations[:2]))
        d.close()
    # APPLY_IN_PROGRESS interrupted
    frm = mkrec("APPLY_IN_PROGRESS", "NONE", committed=True)
    d, s, r = boot_with(frm, P.LOAD_OK, live_mut=lambda l: (setattr(l, "r230", 120), l.source.__setitem__(0, 1)), mode=1)
    r.run(300)
    check("boot with an interrupted restore (FULL) and a live state between FROM and the profile: F4 first (it clears the ticked slot 1), then the restore RESUMES and completes",
          d.m.rec.result == RE["APPLIED_VERIFIED"] and U.urm_e1_equal(prof, s.live) and lockstep_clean(d, s), f"{d.m.rec.result} {d.diffs[:1]} {s.violations[:2]}")
    d.close()
    d, s, r = boot_with(frm, P.LOAD_OK, live_mut=lambda l: (setattr(l, "r230", 120), l.target.__setitem__(1, 1)), mode=1)
    r.run(300)
    check("boot with an interrupted restore and a foreign target (outside FROM and the profile): PROTECTIVE_HOLD, BLOCKED_MARKER_DIVERGENCE, nothing written by the restore",
          d.m.rec.result == RE["BLOCKED_MARKER_DIVERGENCE"] and d.m.stage == U.UST_HOLD and lockstep_clean(d, s) and not [w for w in s.writes if not w[2]], f"{d.m.rec.result} {d.diffs[:1]} {s.violations[:2]}")
    d.close()
    d, s, r = boot_with(frm, P.LOAD_OK, live_mut=lambda l: setattr(l, "r230", 120), mode=0)
    r.run(300)
    check("boot with an interrupted restore in PROTECT_ONLY: the restore does NOT resume (the owner presses RESTORE_PROFILE again); result protected, no raise written",
          d.m.stage == U.UST_HOLD and d.m.rec.result in (RE["PROTECTED_ONLY_BLOCKED_RAISE"], RE["PROTECTED_COMPLETE"], RE["ALREADY_AT_PROFILE"]) and not [w for w in s.writes if not w[2]] and lockstep_clean(d, s),
          f"{d.m.rec.result} {d.diffs[:1]} {s.violations[:2]}")
    d.close()
    # NVS lost
    for load in (P.LOAD_READ_ERROR, P.LOAD_STORAGE_UNAVAILABLE):
        d, s, r = boot_with(None, load, live_mut=lambda l: l.source.__setitem__(0, 1), obl=False)
        for _ in range(60):
            r.tick()
        check(f"boot with the store unreadable (load {load}): DURABLE_LOST, published PROTECTIVE_HOLD, the latch is set, NO write of any kind (nothing open to stop)",
              d.m.durable_lost and d.m.rec.result == RE["DURABLE_LOST"] and U.urm_published_state(d.m) == PS["PROTECTIVE_HOLD"] and U.urm_latch(d.m) and not s.writes and lockstep_clean(d, s))
        check("DURABLE_LOST refuses RESTORE, REACTIVATE and ACCEPT until the owner saves the profile again; then the latch clears",
              d.own("restore") == U.URF_DURABLE_LOST and d.own("reactivate") == U.URF_DURABLE_LOST and d.own("accept") == U.URF_DURABLE_LOST and (d.drest(), not d.m.durable_lost and d.m.stage == U.UST_IDLE)[1])
        d.close()
    d, s, r = boot_with(None, P.LOAD_STORAGE_UNAVAILABLE, live_mut=lambda l: l.source.__setitem__(0, 1), obl=True)
    for _ in range(60):
        r.tick()
    check("DURABLE_LOST with an obligation open at boot: F4 still stops grid charging (single-word clear), still no restore write", s.live.source == [0] * 6 and len(s.writes) == 2 and all(w[2] for w in s.writes) and lockstep_clean(d, s))
    d.close()
    # defective records
    good = mkrec("LATCHED_COMPLETE", "PROTECTED_COMPLETE")
    bad = P.RecoveryRecordV2(**{**good.__dict__}) if False else None
    raw = bytearray(P.encode_recovery_v2(good))
    raw[30] ^= 0x10  # a flipped byte inside the bound bytes: the binding no longer matches
    bad = P.decode_recovery_v2(bytes(raw))
    d, s, r = boot_with(bad, P.LOAD_OK)
    r.run(100)
    check("boot with a record whose binding is wrong: fail closed, BLOCKED_MARKER_DIVERGENCE, PROTECTIVE_HOLD, latched", d.m.rec.result == RE["BLOCKED_MARKER_DIVERGENCE"] and U.urm_latch(d.m) and lockstep_clean(d, s))
    d.close()
    d, s, r = boot_with(None, P.LOAD_WRONG_SIZE)
    r.run(100)
    check("boot with a wrong-size record: the same", d.m.rec.result == RE["BLOCKED_MARKER_DIVERGENCE"] and U.urm_latch(d.m) and lockstep_clean(d, s))
    d.close()
    # supply limit (21 Dec 2026): the record's domain check has the compile-time hard ENVELOPE (19,000 W) as its only bound. A record written under a raised supply limit (a latched ceiling of 11,001 .. 19,000 W)
    # is readable at boot; one above the envelope is a defect and fails closed. (The live cap bounds what is WRITTEN, in the glue: ceiling_fact_w; the file text of ecco_urm_records.h is unchanged.)
    for ceil_w, readable in ((11000, True), (11001, True), (15000, True), (18999, True), (19000, True), (19001, False), (65535, False)):
        d, s, r = boot_with(mkrec("LATCHED_COMPLETE", "PROTECTED_COMPLETE", latched_ceiling_w=ceil_w), P.LOAD_OK)
        r.run(100)
        if readable:
            check(f"boot with a record that holds a latched ceiling of {ceil_w} W (inside the envelope): a readable record, the latch holds, the ceiling is kept, no defect", U.urm_latch(d.m) and d.m.rec.latched_ceiling_w == ceil_w
                  and d.m.rec.result != RE["BLOCKED_MARKER_DIVERGENCE"] and lockstep_clean(d, s), f"{d.m.rec.result} {d.m.rec.latched_ceiling_w} {d.diffs[:1]}")
        else:
            check(f"boot with a record that holds a latched ceiling of {ceil_w} W (above the envelope): a domain defect, fail closed, BLOCKED_MARKER_DIVERGENCE, latched", d.m.rec.result == RE["BLOCKED_MARKER_DIVERGENCE"] and U.urm_latch(d.m)
                  and lockstep_clean(d, s), f"{d.m.rec.result} {d.diffs[:1]}")
        d.close()


def main() -> None:
    cxx = H.find_cxx()
    tmp = H.tmpdir("urm_core_")
    try:
        print("[1] the header compiles")
        for std in ("c++14", "gnu++17", "c++20"):
            r = H.syntax_only(cxx, "ecco_urm.h", H.INCLUDE, std, tmp)
            check(f"ecco_urm.h compiles under {std} with -Werror", r.returncode == 0, r.stderr.decode("utf-8", "replace")[:400])
        exe = tmp / "urm_harness.exe"
        r = H.build(cxx, HERE / "urm_harness.cpp", [H.INCLUDE], exe)
        check("the host harness builds with -Wall -Wextra -Wpedantic -Werror", r.returncode == 0, r.stderr.decode("utf-8", "replace")[:800])
        if r.returncode != 0:
            CHK.finish("urm core")

        directed(exe)

        print("[4] 120 random lockstep scenarios with injected faults, reboots and owner actions")
        problems: list = []
        counts = {"hold": 0, "idle": 0, "reboots": 0, "owner": 0}
        for seed in range(120):
            duo, sim, run, ctx = random_scenario(seed, exe)
            rg: random.Random = ctx["rg"]
            duo.env(obligation_open=rg.random() < 0.7, ct_fresh=rg.random() < 0.85, import_latest_w=rg.choice((800, 1500, 4000, 9000, 10400)), import_mean30_w=rg.choice((800, 1500, 4000, 9000)),
                    tickable_mask=rg.choice((0, 63, 9)), secs_to_slot_end=rg.choice((0, 600, 5000)), ceiling_latched_w=rg.choice((0, 9000, 11000)))
            cv = random.Random(seed * 7919 + 13)  # FW6-01: its own stream (the draws of the earlier scenarios stay as they were): whether the inverter's own clock was read
            duo.env(clock_view_ok=cv.random() < 0.8)
            tv = random.Random(seed * 104729 + 31)  # FW8-01: its own stream again (the draws of the earlier scenarios stay as they were): whether the cache shows the saved profile's slot times
            duo.env(times_view_ok=tv.random() < 0.8)
            if rg.random() < 0.7:
                f4r, rr = rg.choice(trig_pool)
                duo.trig(f4r, rr)
            for t in range(160):
                if rg.random() < 0.03:
                    sim.foreign()
                if rg.random() < 0.05:
                    duo.env(ct_fresh=rg.random() < 0.8, bus_free=rg.random() < 0.8, ownership_ok=rg.random() < 0.9, tickable_mask=rg.choice((0, 63, 9)),
                            import_latest_w=rg.choice((800, 1500, 4000, 9000, 10400)), obligation_open=rg.random() < 0.3)
                    duo.env(clock_view_ok=cv.random() < 0.8)
                    duo.env(times_view_ok=tv.random() < 0.8)
                elif rg.random() < 0.3:
                    duo.env(bus_free=True)
                r = rg.random()
                if r < 0.015:
                    f4r, rr = rg.choice(trig_pool)
                    duo.trig(f4r, rr)
                elif r < 0.03 and duo.m.stage == U.UST_HOLD:
                    what = rg.choice(("restore", "reactivate", "accept"))
                    if what == "restore" and ctx["have_profile"]:
                        run.owner_restored = True
                    duo.env(ready=rg.random() < 0.7, attest=rg.random() < 0.7)
                    duo.own(what)
                    counts["owner"] += 1
                elif r < 0.04:
                    duo.mode(rg.choice((0, 1)))
                elif r < 0.05:
                    counts["reboots"] += 1
                    duo.reset()
                    store = sim.store
                    load = rg.choice((P.LOAD_OK, P.LOAD_OK, P.LOAD_OK, P.LOAD_READ_ERROR)) if store is not None else rg.choice((P.LOAD_ABSENT, P.LOAD_ABSENT, P.LOAD_STORAGE_UNAVAILABLE))
                    obl = duo.e.obligation_open and not sim.terminated
                    run.owner_restored = False
                    duo.boot(load, P.decode_recovery_v2(store) if (store is not None and load == P.LOAD_OK) else None, obl)
                run.tick(rg.choice((1000, 1000, 5000, 15000)))
            if duo.m.stage == U.UST_HOLD:
                counts["hold"] += 1
            if duo.m.stage == U.UST_IDLE:
                counts["idle"] += 1
            if duo.diffs or sim.violations:
                problems.append((seed, duo.diffs[:1], sim.violations[:2]))
            duo.close()
        check("120 random scenarios (read, write and commit failures, silent write loss, foreign writers, reboots, owner actions, mode changes, CT and bus changes): C++ == model at every step",
              not any(p[1] for p in problems), str([p for p in problems if p[1]][:2]))
        check("the same 120 scenarios: every safety property held at every step (E1 only, never above the profile, gated raises with the inequality true, valid committed records, latch)",
              not any(p[2] for p in problems), str([p for p in problems if p[2]][:2]))
        check("the random scenarios covered terminal HOLD, IDLE, reboots and owner actions", counts["hold"] > 10 and counts["idle"] > 3 and counts["reboots"] > 50 and counts["owner"] > 20, str(counts))

        print("[5] mutation")
        mutants = [
            ("F4 not started for an urgent trigger", "if (!deferred) f4_trigger(m.f4, f4_reason, e.now_ms);\n    else m.f4.latch_ram = true;", "m.f4.latch_ram = true;"),
            ("deferred reason defers everything", "constexpr bool urm_reason_deferred(uint8_t f4_reason) { return f4_reason == F4R_GRID_LOSS; }",
             "constexpr bool urm_reason_deferred(uint8_t f4_reason) { return f4_reason == F4R_GRID_LOSS || f4_reason == F4R_OWNER_STOP; }"),
            ("a new episode keeps no event_seq", "const uint32_t seq = m.rec.event_seq + 1;", "const uint32_t seq = 1;"),
            ("the profile generation is not bound", "    s.profile_generation = e.profile.generation;\n    s.profile_binding = e.profile.binding;\n  }\n  s.feature_mask", "  }\n  s.feature_mask"),
            ("the ceiling is reset to 11000", "s.latched_ceiling_w = (uint16_t) effective_ceiling_w(e.ceiling_latched_w);\n  s.unexplained_changes = unexplained;", "s.latched_ceiling_w = (uint16_t) effective_ceiling_w(0);\n  s.unexplained_changes = unexplained;"),
            ("the unexplained counter is dropped", "s.unexplained_changes = unexplained;\n  s.mode_at_event", "s.mode_at_event"),
            ("latch only while the record is open", "inline bool urm_latch(const UrmMachine &m) { return m.stage != UST_IDLE || m.durable_lost || m.f4.latch_ram; }",
             "inline bool urm_latch(const UrmMachine &m) { return m.stage != UST_IDLE || m.durable_lost; }"),
            ("a commit failure blocks the machine", "return m.commit_owed && (!m.commit_failed || elapsed_ms(e.now_ms, m.commit_fail_ms) >= kF4RetryTickS * 1000u);", "return m.commit_owed;"),
            ("commit retried every tick after a failure is never retried", "elapsed_ms(e.now_ms, m.commit_fail_ms) >= kF4RetryTickS * 1000u);", "elapsed_ms(e.now_ms, m.commit_fail_ms) >= kF4RetryTickS * 100000u);"),
            ("the deferred read does not decide on an open obligation", "if (e.obligation_open || (urm_profile_valid(e) && urm_differs_raising(e.profile, live))) {", "if (urm_profile_valid(e) && urm_differs_raising(e.profile, live)) {"),
            ("F4 UNCONFIRMED is not recorded", "if (m.f4.state == F4_UNCONFIRMED && !m.f4_unconfirmed_recorded) {", "if (false) {"),
            ("an UNCONFIRMED record is not restored", "if (m.rec.state == RS_BLOCKED && m.rec.result == RE_BLOCKED_PROTECT_UNCONFIRMED) {", "if (false) {"),
            ("TERMINATE before the lowering decision is skipped", "case UST_TERMINATE:\n      if (m.commit_owed) return urm_wait();  // F-02: R2 retires the leases (their durable markers are cleared): the recovery record must be durable first, else a reboot would find no obligation and no latch\n      a.kind = UA_TERMINATE;\n      return a;",
             "case UST_TERMINATE:\n      urm_on_terminated(m, false, e);\n      return urm_wait();"),
            ("FULL mode ignored", "  } else if (m.mode == MODE_FULL) {\n    m.stage = UST_R3_READ;", "  } else if (false) {\n    m.stage = UST_R3_READ;"),
            ("PROTECT_ONLY restores too", "  } else {\n    m.stage = UST_FINAL_READ;\n  }\n  m.stage_ms = e.now_ms;\n}", "  } else {\n    m.stage = UST_R3_READ;\n  }\n  m.stage_ms = e.now_ms;\n}"),
            ("the restore skips the commit before the first write", "        urm_mark_commit(m);\n        m.stage = UST_R3_BEGIN;", "        m.commit_owed = false;\n        m.stage = UST_R3_BEGIN;"),
            ("FROM is not stored", "  s.from_244 = m.live.r244;\n", "  s.from_244 = 0;\n"),
            ("the gate is skipped at the plan", "  if (s.gated) {\n    const GateOut o = urm_gate_eval(m, s, e);", "  if (false) {\n    const GateOut o = urm_gate_eval(m, s, e);"),
            ("the gate is not re-checked at the write", "      if (m.step.gated) {  // the raise is re-checked at the moment of the write", "      if (false) {  // the raise is re-checked at the moment of the write"),
            ("the re-tick slot is not re-checked at the write", "if (m.step.raise_kind == RK_RETICK_SOURCE && ((e.tickable_mask >> (m.step.slot - 1)) & 1u) == 0) {", "if (false) {"),
            ("the gate does not size the 230 raise", "if (s.raise_kind == RK_RAISE_230) m.step.value = o.allowed_a;", ""),
            ("the gate sees no CT", "g.ct_fresh = e.ct_fresh;", "g.ct_fresh = true;"),
            ("the gate ignores ownership", "g.ownership_ok = e.ownership_ok;", "g.ownership_ok = true;"),
            ("the gate sees a quiet bus always", "g.bus_quiet = e.bus_free;", "g.bus_quiet = true;"),
            ("the gate sees no import", "g.import_latest_w = e.import_latest_w;", "g.import_latest_w = 0;"),
            ("the gate uses the 11 kW default for the latched ceiling", "g.ceiling_latched_w = m.rec.latched_ceiling_w;", "g.ceiling_latched_w = 0;"),
            ("a held step does not back off", "if (m.holds < 255) m.holds = (uint8_t) (m.holds + 1);", ""),
            ("the confirm read is not compared", "if (got == m.step.value) {", "if (true) {"),
            ("one mismatch is already BLOCKED", "if (m.mismatch >= 2) {", "if (m.mismatch >= 1) {"),
            ("the restore bound is ignored", "if (s.kind != US_DONE && s.kind != US_BLOCKED && elapsed_ms(e.now_ms, m.r3_start_ms) >= m.r3_bound_s * 1000u) {", "if (false) {"),
            ("DONE is not verified", "    if (r == RE_NONE) urm_finish(m, RE_BLOCKED_APPLY_FAILED, R_URM_VERIFY_FAILED, e);\n    else urm_finish(m, r, 0, e);", "    urm_finish(m, RE_APPLIED_VERIFIED, 0, e);"),
            ("the interrupted restore resumes without the interval test", "!urm_resume_allowed(e.profile, m.rec, live)) {", "false) {"),
            ("self-clear without the proportional test", "&& !m.wrote_lower && !m.wrote_any && !m.terminated_any && m.f4.episode_slots == 0) urm_end_episode(m, r, e);", ") urm_end_episode(m, r, e);"),
            ("an emergency in R3 does not stop restoring", "if (m.stage >= UST_R3_READ && m.stage <= UST_R3_WAIT) {", "if (false) {"),
            ("REACTIVATE without readiness", "  if (!e.ready) return URF_NOT_READY;\n", ""),
            ("ACCEPT without attestation", "  if (!e.attest) return URF_NO_ATTEST;\n", ""),
            ("RESTORE from any stage", "  if (m.stage != UST_HOLD) return URF_NOT_TERMINAL;\n  if (!urm_profile_valid(e)) return URF_NO_PROFILE;", "  if (!urm_profile_valid(e)) return URF_NO_PROFILE;"),
            ("a lost store is not a latch", "if (rec_load == RL_READ_ERROR || rec_load == RL_STORAGE_UNAVAILABLE) {  // the store cannot be read: DURABLE_LOST, no restore writes, the owner saves again\n    m.durable_lost = true;",
             "if (rec_load == RL_READ_ERROR || rec_load == RL_STORAGE_UNAVAILABLE) {  // the store cannot be read: DURABLE_LOST, no restore writes, the owner saves again\n    m.durable_lost = false;"),
            ("a defective record at boot is trusted", "const bool bad = rec_load == RL_WRONG_SIZE || recovery_v2_defect(rec) != RV2_DEFECT_NONE;", "const bool bad = rec_load == RL_WRONG_SIZE;"),
            ("a non-CLEAR boot record does not re-assert F4", "  f4_trigger(m.f4, F4R_BOOT_OPEN_OBLIGATION, e.now_ms);\n  m.f4_asked = true;\n  m.stage_ms = e.now_ms;\n  m.settle_hold", "  m.f4_asked = true;\n  m.stage_ms = e.now_ms;\n  m.settle_hold"),
            ("the lowering write is not bounded", "if (s.kind == US_WRITE && m.lower_tries < 6) {", "if (s.kind == US_WRITE) {"),
            ("FW6-01: a re-tick is stated idle without the inverter clock having been read", "    g.idle_slot = e.clock_view_ok;", "    g.idle_slot = true;"),
            ("FW6-01: a re-tick is never stated idle", "    g.idle_slot = e.clock_view_ok;", "    g.idle_slot = false;"),
            ("FW6-01: an idle re-tick is stated for a slot that is not tickable", "((e.tickable_mask >> (s.slot - 1)) & 1u) != 0) {\n    g.discharge_rule = DR_NEVER;", "(true) {\n    g.discharge_rule = DR_NEVER;"),
            ("F4 slots are recorded for four slots only", "m.rec.f4_slots = (uint8_t) (m.f4.episode_slots & 0x3Fu);\n  m.rec.held_back_mask", "m.rec.f4_slots = (uint8_t) (m.f4.episode_slots & 0x0Fu);\n  m.rec.held_back_mask"),
            ("FW8-01: a re-tick with a stale cache still does not count the discharge", "    if (!e.times_view_ok) {\n      g.discharge_rule = DR_BY_KIND;", "    if (!e.times_view_ok) {\n      (void) 0;"),
            ("FW8-01: a re-tick with a stale cache is still stated idle", "      g.discharge_rule = DR_BY_KIND;\n      g.idle_slot = false;", "      g.discharge_rule = DR_BY_KIND;\n      (void) 0;"),
            ("FW8-01: the slot-times fact is never read", "    if (!e.times_view_ok) {\n      g.discharge_rule = DR_BY_KIND;", "    if (false) {\n      g.discharge_rule = DR_BY_KIND;"),
            ("FW8-01: every re-tick counts the discharge", "    if (!e.times_view_ok) {\n      g.discharge_rule = DR_BY_KIND;", "    if (true) {\n      g.discharge_rule = DR_BY_KIND;"),
        ]
        survivors = []
        suite = [3, 11, 17, 29, 40, 55, 71, 88]
        for i, (desc, old, new) in enumerate(mutants):
            inc = H.private_copy(tmp, f"mut{i}")
            if not H.mutate(inc, "ecco_urm.h", old, new):
                survivors.append(f"{desc}: the mutation text does not occur exactly once (stale test)")
                continue
            mexe = tmp / f"mut{i}.exe"
            r = H.build(cxx, HERE / "urm_harness.cpp", [inc], mexe)
            if r.returncode != 0:
                H.cleanup(inc)
                continue
            killed = False
            try:
                for sd in suite:
                    duo, sim, run, ctx = random_scenario(sd, mexe)
                    rg = ctx["rg"]
                    duo.env(obligation_open=True, ct_fresh=True, import_latest_w=1500, import_mean30_w=1500, tickable_mask=63, secs_to_slot_end=600, ceiling_latched_w=9000, ready=True, attest=True)
                    if sd % 3 == 0:
                        duo.env(ct_fresh=False)
                    duo.trig(*trig_pool[sd % len(trig_pool)])
                    for t in range(140):
                        if t == 40 and sd % 2 == 0:
                            duo.trig(F4R["OWNER_STOP"], RR["OWNER_STOP"])
                        if t == 70 and duo.m.stage == U.UST_HOLD:
                            duo.own("restore" if sd % 2 else "reactivate")
                        if t == 90 and sd % 4 == 1:
                            duo.reset()
                            st = sim.store
                            duo.boot(P.LOAD_OK if st else P.LOAD_ABSENT, P.decode_recovery_v2(st) if st else None, not sim.terminated)
                        if t == 100 and sd % 5 == 0:
                            duo.reset()
                            duo.boot(P.LOAD_STORAGE_UNAVAILABLE, None, True)
                        run.tick(1000)
                    if duo.diffs or sim.violations:
                        killed = True
                    duo.close()
                    if killed:
                        break
                if not killed:
                    q = Quiet()
                    saved_check, saved_print = globals()["check"], globals()["PRINT"]
                    globals()["check"], globals()["PRINT"] = q.check, False
                    try:
                        directed(mexe)
                    finally:
                        globals()["check"], globals()["PRINT"] = saved_check, saved_print
                    if q.failures:
                        killed = True
                if not killed:
                    # the directed refusal paths
                    duo, sim, run = new_duo(mexe, prof, 0, 1)
                    duo.env(ready=False, attest=False)
                    duo.trig(OWN, RR["OWNER_STOP"])
                    run.run(100)
                    for what in ("reactivate", "accept"):
                        want = {"reactivate": U.URF_NOT_READY, "accept": U.URF_NO_ATTEST}[what]
                        if duo.own(what) != want:
                            killed = True
                    duo.env(profile_class=U.PC_NOT_CAPTURED)
                    duo.own("restore")
                    killed = killed or bool(duo.diffs)
                    duo.close()
            except Exception:  # noqa: BLE001
                killed = True
            H.cleanup(inc)
            if not killed:
                survivors.append(desc)
        check(f"every one of {len(mutants)} single-line mutants is killed by the compiler or the lockstep and property scenarios", not survivors, "survivors: " + "; ".join(survivors))

        print("[6] SPEC-LEVEL mutation: the C++ header AND the Python model are mutated TOGETHER, so the lockstep cannot notice; only the directed expectations and the safety properties (store-based) can kill")
        import types
        model_path = ROOT / "registry" / "urm_model.py"
        model_src = model_path.read_text(encoding="utf-8")
        H_BEGIN_HOLD = "      if (m.commit_owed) return urm_wait();  // F-02: a failed commit never lets the restore start (FROM and APPLY_IN_PROGRESS are durable BEFORE the first R3 write); the bound above ends it\n"
        H_WRITE_HOLD = "      if (m.commit_owed) return urm_wait();  // F-02: no R3 write while the recovery record is not durable (the bound above ends a restore that never commits)\n"
        H_TERM_HOLD = "      if (m.commit_owed) return urm_wait();  // F-02: R2 retires the leases (their durable markers are cleared): the recovery record must be durable first, else a reboot would find no obligation and no latch\n"
        M_BEGIN_HOLD = ("    if st == UST_R3_BEGIN:\n        if m.commit_owed:\n            return UrmAction(UA_WAIT)\n        m.stage = UST_R3_READ", "    if st == UST_R3_BEGIN:\n        m.stage = UST_R3_READ")
        M_WRITE_HOLD = ("        if st == UST_R3_WRITE and m.commit_owed:\n            return UrmAction(UA_WAIT)\n", "")
        M_TERM_HOLD = ("    if st == UST_TERMINATE:\n        if m.commit_owed:\n            return UrmAction(UA_WAIT)\n        return UrmAction(UA_TERMINATE)", "    if st == UST_TERMINATE:\n        return UrmAction(UA_TERMINATE)")
        spec_mutants = [
            ("F-02: R3_BEGIN does not wait for the durable APPLY_IN_PROGRESS record", [(H_BEGIN_HOLD, "")], [M_BEGIN_HOLD]),
            ("F-02: no R3 step waits for a durable record anywhere (BEGIN and WRITE)", [(H_BEGIN_HOLD, ""), (H_WRITE_HOLD, "")], [M_BEGIN_HOLD, M_WRITE_HOLD]),
            ("F-02: R2 terminates (retires the leases) before the recovery record is durable", [(H_TERM_HOLD, "")], [M_TERM_HOLD]),
            ("F-02/F-03: the APPLY_IN_PROGRESS record is never committed before the first R3 write", [("        urm_mark_commit(m);\n        m.stage = UST_R3_BEGIN;", "        m.stage = UST_R3_BEGIN;")],
             [("            m.commit_owed = True\n            m.stage = UST_R3_BEGIN", "            m.stage = UST_R3_BEGIN")]),
            ("B7: the latch clears itself although F4 wrote", [("&& !m.terminated_any && m.f4.episode_slots == 0) urm_end_episode(m, r, e);", "&& !m.terminated_any) urm_end_episode(m, r, e);")],
             [("and not m.terminated_any and m.f4.episode_slots == 0:", "and not m.terminated_any:")]),
            ("B12: GRID_LOSS ignores an open obligation", [("if (e.obligation_open || (urm_profile_valid(e) && urm_differs_raising(e.profile, live))) {\n        f4_trigger(m.f4, m.f4_reason, e.now_ms);",
                                                           "if ((urm_profile_valid(e) && urm_differs_raising(e.profile, live))) {\n        f4_trigger(m.f4, m.f4_reason, e.now_ms);")],
             [("if e.obligation_open or (urm_profile_valid(e) and urm_differs_raising(e.profile, live)):", "if (urm_profile_valid(e) and urm_differs_raising(e.profile, live)):")]),
            ("WS-05: a Grid bit seen at the lowering read is not stopped again", [("      if (urm_refire_f4(m, live, e)) return;\n      urm_lower_decide(m, e);", "      urm_lower_decide(m, e);")],
             [("        if urm_refire_f4(m, live, e):\n            return\n        urm_lower_decide(m, e)", "        urm_lower_decide(m, e)")]),
            ("WS-05: a Grid bit seen at the final read is not stopped again", [("      if (urm_refire_f4(m, live, e)) return;\n      if (urm_profile_valid(e)) {", "      if (urm_profile_valid(e)) {")],
             [("        if urm_refire_f4(m, live, e):\n            return\n        if urm_profile_valid(e):", "        if urm_profile_valid(e):")]),
            ("WS-05: the re-run budget is unbounded", [("m.refires >= kF4RefireMax || !urm_any_grid_bit(live)", "!urm_any_grid_bit(live)")], [("m.refires >= kF4RefireMax or not urm_any_grid_bit(live)", "not urm_any_grid_bit(live)")]),
            ("WS-05: F4 is re-run in an episode that never asked it", [("if (!m.f4_asked || m.refires >= kF4RefireMax", "if (m.refires >= kF4RefireMax")], [("if not m.f4_asked or m.refires >= kF4RefireMax", "if m.refires >= kF4RefireMax")]),
            ("F-13: a restore starts (reads) while the grid is lost", [("      if (m.stage == UST_R3_READ && e.grid_lost) return urm_wait();  // F-13 (contract 4.2: GRID_LOSS restores after the grid returns): no restore starts, and no restore read is made, while the grid is lost\n", "")],
             [("        if st == UST_R3_READ and e.grid_lost:\n            return UrmAction(UA_WAIT)\n", "")]),
            ("F-13: a raise planned before the grid was lost is written", [("      if (m.step.gated && e.grid_lost) {  // F-13: a raise planned before the grid was lost is held (the islanded CT reads about 0 and would pass every raise)\n        urm_hold_step(m, R_RAISE_CT_UNTRUSTED, e);\n        return urm_wait();\n      }\n", "")],
             [("        if st == UST_R3_WRITE and m.step.gated and e.grid_lost:\n            urm_hold_step(m, R[\"R_RAISE_CT_UNTRUSTED\"], e)\n            return UrmAction(UA_WAIT)\n", "")]),
            ("the gate is not asked at the moment of the R3 write", [("      if (m.step.gated) {  // the raise is re-checked at the moment of the write", "      if (false) {  // the raise is re-checked at the moment of the write")],
             [("        if st == UST_R3_WRITE and m.step.gated:", "        if False:")]),
            # (the gate asked when a step is PLANNED is redundant BY DESIGN with the gate asked again at the write: removing only the plan-time ask changes a timing, never an outcome, so it is not listed)
        ]
        spec_survivors = []
        spec_names_run = 0
        lock_before = LOCKSTEP_DIFFS[0]
        for i, (desc, h_edits, m_edits) in enumerate(spec_mutants):
            inc = H.private_copy(tmp, f"spec{i}")
            bad_text = False
            for h_old, h_new in h_edits:
                if not H.mutate(inc, "ecco_urm.h", h_old, h_new):
                    bad_text = True
            msrc = model_src
            for m_old, m_new in m_edits:
                if msrc.count(m_old) != 1:
                    bad_text = True
                else:
                    msrc = msrc.replace(m_old, m_new)
            if bad_text:
                spec_survivors.append(f"{desc}: a mutation text does not occur exactly once (stale test)")
                H.cleanup(inc)
                continue
            mexe = tmp / f"spec{i}.exe"
            r = H.build(cxx, HERE / "urm_harness.cpp", [inc], mexe)
            if r.returncode != 0:
                spec_survivors.append(f"{desc}: the mutated header does not compile")
                H.cleanup(inc)
                continue
            modname = f"urm_model_spec{i}"
            mod = types.ModuleType(modname)
            mod.__file__ = str(model_path)
            sys.modules[modname] = mod
            saved_u = globals()["U"]
            killed = False
            try:
                exec(compile(msrc, str(model_path), "exec"), mod.__dict__)
                globals()["U"] = mod
                q = Quiet()
                saved_check, saved_print = globals()["check"], globals()["PRINT"]
                globals()["check"], globals()["PRINT"] = q.check, False
                try:
                    directed(mexe)
                finally:
                    globals()["check"], globals()["PRINT"] = saved_check, saved_print
                if q.failures:
                    killed = True
                for sd in (3, 11, 17, 29, 40, 55, 71, 88, 5, 9, 23, 37):
                    if killed:
                        break
                    duo, sim, run, ctx = random_scenario(sd, mexe)
                    duo.env(obligation_open=True, ct_fresh=True, import_latest_w=1500, import_mean30_w=1500, tickable_mask=63, secs_to_slot_end=600, ceiling_latched_w=9000, ready=True, attest=True)
                    duo.trig(*trig_pool[sd % len(trig_pool)])
                    for t_i in range(160):
                        if t_i == 40 and sd % 2 == 0:
                            duo.trig(F4R["OWNER_STOP"], RR["OWNER_STOP"])
                        if t_i == 70 and duo.m.stage == U.UST_HOLD:
                            duo.own("restore" if sd % 2 else "reactivate")
                        run.tick(1000)
                    if sim.violations:
                        killed = True
                    duo.close()
            except Exception:  # noqa: BLE001 - a crash of a mutant is a kill
                killed = True
            finally:
                globals()["U"] = saved_u
                sys.modules.pop(modname, None)
            H.cleanup(inc)
            spec_names_run += 1
            if not killed:
                spec_survivors.append(desc)
        check("the spec-level mutants change header and model together, so the lockstep cannot differ on them (a divergence would mean the pair is not the same mutation)", LOCKSTEP_DIFFS[0] == lock_before, f"{LOCKSTEP_DIFFS[0] - lock_before} divergent replies")
        check(f"every one of {len(spec_mutants)} spec-level mutants (model AND header mutated together) is killed by a directed expectation or a safety property", not spec_survivors, "survivors: " + "; ".join(spec_survivors))
    finally:
        H.cleanup(tmp)
    CHK.finish("the URM machine: the C++ header and the model agree step by step and every safety property holds under fault injection")


if __name__ == "__main__":
    main()
