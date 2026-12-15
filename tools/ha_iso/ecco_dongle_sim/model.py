"""The simulated dongle: a state model that answers the ECCO R1 firmware contract. Pure Python (no Home Assistant import), testable offline.

EVERY behaviour carries a label (see BEHAVIOURS at the bottom, printed into the handover):
  DOCUMENTED    stated in registry/ecco_entity_contract.json or R1_CONTRACT (the text is quoted or referenced)
  CODE-DERIVED  computed by the repository's own pure models (registry/f4_model.py, urm_model.py, safe_release_model.py, r1_small_model.py,
                fallback_profile_v2.py, ecco_r1_contract.py) or taken from the firmware source text (the lambda is named in a comment); this
                module only calls them
  ASSUMED       NOT stated anywhere checked: a stand-in so the Home Assistant side has something to talk to. An ASSUMED behaviour must
                never be read as evidence of what the firmware does. Each is listed so a reviewer can replace it.
This module never invents a number the models compute; it never raises a limit; the 11 kW import ceiling is the models' constant.

Layout: the R1 runtime port (URM, F4, triggers, readiness, recovery_execute, publication of the recovery entities) is in r1.py (R1Mixin); the
installed behaviours (clocks, Free Power, Dump to Grid, manual TOU, Gentle texts) are in legacy.py (LegacyMixin); this file holds the state,
the scenario loader, the Gentle lease, the physics, the commands and the publication of the telemetry.
"""
from __future__ import annotations

import json
import pickle
import time
from typing import Any, Callable

from . import _models
from ._models import F, G, K, P, S, U
from .gentle import GentleMixin
from .legacy import LegacyMixin
from .r1 import R1Mixin

SLUG = "ecco_clock_dongle"


def now_s() -> float:
    return time.time()


class Dongle(R1Mixin, LegacyMixin, GentleMixin):
    """State, commands and the 1-second engine. `table` is entities.json's entity list. All keys are object ids without the device slug."""

    boot_origin_ms = 3_000_000   # the simulated uptime clock starts at ~50 minutes [ASSUMED]; 'no valid heartbeat yet' ages from here

    def __init__(self, table: list[dict], *, clock: Callable[[], float] = now_s, scenario: str = "normal_night", seed_overrides: dict | None = None,
                 tz: str = "UTC", time_pub_s: int = 60, telemetry_pub_s: int = 10):
        self.clock = clock
        self.rows = {r["key"]: r for r in table}
        self.values: dict[str, Any] = {k: r.get("default") for k, r in self.rows.items()}
        self.unavailable: set[str] = set()
        self.unknown: set[str] = set()
        self.stale: dict[str, float] = {}      # key -> age_s the state is held at (Home Assistant side applies the timestamp)
        self.listeners: list[Callable[[set], None]] = []
        self.cmd_log: list[dict] = []
        self.notify_log: list[dict] = []
        self.boot_t = clock()
        self.tz = tz
        self.time_pub_s = time_pub_s
        self.telemetry_pub_s = telemetry_pub_s
        self.scenario_name = scenario
        self.scenario_desc = ""
        self.seq = 0                           # request-ack sequence
        self.dirty: set[str] = set()
        self._reset_engine()
        self.load_scenario(scenario, seed_overrides)

    # -- persistence across a Home Assistant restart ---------------------------------------------------------------------------------
    _NOT_PERSISTED = frozenset({"clock", "listeners", "rows", "dirty", "unavailable", "unknown", "stale", "cmd_log", "notify_log", "_clk"})

    def snapshot(self) -> bytes:
        """The dongle is a SEPARATE device: it keeps its state (a lease, a latch, the register file, the challenge) while Home Assistant restarts. [ASSUMED mechanism: a pickle of
        the engine state; the condition injections (unavailable / unknown / stale) and the logs are NOT kept]"""
        d = {k: v for k, v in self.__dict__.items() if k not in self._NOT_PERSISTED}
        d["_saved_clock"] = self.clock()
        d["_saved_up_ms"] = self.up_ms()
        return pickle.dumps(d, protocol=4)

    def restore(self, blob: bytes) -> bool:
        """Restore a snapshot: the simulated device kept running while Home Assistant was away, so its uptime clock continues by the wall time that passed (never backwards)."""
        try:
            d = pickle.loads(blob)
        except Exception:  # noqa: BLE001 - a model class changed since the snapshot: start from the scenario instead
            return False
        saved_clock, saved_up = d.pop("_saved_clock"), d.pop("_saved_up_ms")
        elapsed = max(0.0, self.clock() - saved_clock)
        self.__dict__.update(d)
        self.boot_t = self.clock() - ((saved_up - self.boot_origin_ms) / 1000.0 + elapsed)
        self.last_tick = self.clock()
        self._clk = {"ntp": None, "inv": None, "tel": None, "cfg": None, "boot": self.clock()}
        self.unavailable, self.unknown, self.stale = set(), set(), {}
        self.dirty |= set(self.rows)
        self._log("restore", {"elapsed_s": round(elapsed, 1)}, "ASSUMED")
        return True

    # -- clocks -----------------------------------------------------------------------------------------------------------
    def up_ms(self) -> int:
        return int((self.clock() - self.boot_t) * 1000) + self.boot_origin_ms

    def epoch(self) -> int:
        return int(self.clock())

    # -- engine state -----------------------------------------------------------------------------------------------------
    def _reset_engine(self) -> None:
        self.r1_reset()
        self.legacy_reset()
        self.gentle_reset()
        self.arm_t: dict = {}
        self.planned_slot_end_epoch = 0
        self.lease = None                   # dict when a Gentle lease is open
        self.lease_adjust = ""
        self.lease_end_pending = False
        self.original_a = 185
        self.have_valid = True
        self.last_valid_ms = self.up_ms() - 10_000
        self.supervised_since_ms: int | None = self.up_ms() - 700_000
        self.challenge_gen = 1
        self.challenge = self._new_challenge()
        self.valid_hb = 40
        self.invalid_hb = 0
        self.inhibit_until = {"SKIP_TONIGHT": 0, "HOLD_BATTERY": 0, "PREPARE_POWER_CUT": 0}
        self.clock_trusted = True
        self.other_lease = False
        self.house_w = 450
        self.pv_w = 0
        self.native_a = 0                   # the running native Grid charge (register 230 while a Grid slot contains now), 0 when none
        self.grid_w = 450                   # signed: import positive, export negative
        self.mean30_w = 450
        self.latest_w = 450
        self.charge_w = 0
        self.dump_w = 0
        self.soc = 55.0
        self.grid_connected = True
        self.telemetry_online = True
        self.last_tick = self.clock()
        self.review = None                  # the fallback-profile review candidate {id, t, words}

    def _new_challenge(self) -> str:
        return f"c{self.challenge_gen:05d}-{(self.challenge_gen * 7919) % 100003:05d}"   # ASSUMED format: opaque, single use

    # -- value plumbing ----------------------------------------------------------------------------------------------------
    def get(self, key: str):
        return self.values.get(key)

    def set(self, key: str, value) -> None:
        if key not in self.rows:
            return
        if self.values.get(key) != value:
            self.values[key] = value
            self.dirty.add(key)

    def flush(self) -> set:
        d, self.dirty = self.dirty, set()
        if d:
            for cb in self.listeners:
                cb(d)
        return d

    def is_available(self, key: str) -> bool:
        return key not in self.unavailable

    def condition(self, keys: list[str] | str, cond: str, stale_age_s: float = 3600.0) -> list[str]:
        """Set entities to unavailable | unknown | stale | ok (the fail-closed matrix). keys may be ['ALL']. Returns the keys touched."""
        ks = list(self.rows) if keys in ("ALL", ["ALL"]) else [k.split(f"{SLUG}_", 1)[-1].split(".", 1)[-1] if "." in k else k for k in keys]
        ks = [k[len(SLUG) + 1:] if k.startswith(SLUG + "_") else k for k in ks]
        ks = [k for k in ks if k in self.rows]
        for k in ks:
            self.unavailable.discard(k)
            self.unknown.discard(k)
            self.stale.pop(k, None)
            if cond == "unavailable":
                self.unavailable.add(k)
            elif cond == "unknown":
                self.unknown.add(k)
            elif cond == "stale":
                self.stale[k] = stale_age_s
            elif cond != "ok":
                raise ValueError(f"unknown condition {cond}")
            self.dirty.add(k)
        self._log("condition", {"keys": len(ks), "cond": cond}, "harness")
        self.flush()
        return ks

    def _log(self, kind: str, data: dict, label: str, result: str = "") -> None:
        self.cmd_log.append({"t": round(self.clock(), 1), "kind": kind, "data": data, "label": label, "result": result})
        if len(self.cmd_log) > 4000:
            del self.cmd_log[:1000]

    # -- scenario -----------------------------------------------------------------------------------------------------------
    def load_scenario(self, name: str, overrides: dict | None = None) -> None:
        from . import scenarios

        sc = scenarios.SCENARIOS[name]
        self.scenario_name, self.scenario_desc = name, sc["desc"]
        self.unavailable.clear()
        self.unknown.clear()
        self.stale.clear()
        self._reset_engine()
        for k, row in self.rows.items():
            self.values[k] = scenarios.baseline(row)
        # the baseline profile is exactly what the baseline registers say (generation 2: the owner saved twice) [ASSUMED generation]
        self.set_profile(self.capture_profile(2))
        self.profile_gen_hw = 2
        flags = dict(sc.get("flags", {}))
        for k, v in (overrides or {}).items():
            flags[k] = v
        for k, v in sc.get("set", {}).items():
            if k in self.rows:
                self.values[k] = v
        self._seed_ct()
        order = sorted(flags.items(), key=lambda kv: 1 if kv[0] in ("recovery_required", "lease") else 0)
        for k, v in order:
            self._apply_flag(k, v)
        if "ALL_UNAVAILABLE" in flags:
            self.unavailable = set(self.rows)
        self.slot_facts()
        self.r1_tick()
        self.clocks_tick()
        self._publish(initial=True)
        self.dirty |= set(self.rows)
        self._log("scenario", {"name": name}, "harness")
        self.flush()

    def _seed_ct(self) -> None:
        """Give the CT trust model its history so the scenario starts in the intended class (a real CT has been sampling for a long time)."""
        now = self.up_ms()
        mode = self.ct_mode
        w = self.latest_w
        self.ct = G.CtTrust()
        if mode == "stale":
            G.ct_observe(self.ct, now - 60_000, w)
        elif mode == "frozen":
            G.ct_observe(self.ct, now - 100_000, w)
            G.ct_observe(self.ct, now - 1_000, w)
        elif mode == "implausible":
            G.ct_observe(self.ct, now - 2_000, 45000)
            G.ct_observe(self.ct, now - 1_000, 45000)
        elif mode == "unknown":
            pass
        else:
            G.ct_observe(self.ct, now - 2_000, w)
            G.ct_observe(self.ct, now - 1_000, w)

    def _apply_flag(self, k: str, v) -> None:
        if k == "house_w":
            self.house_w = self.mean30_w = self.latest_w = self.grid_w = v
        elif k == "pv_w":
            self.pv_w = v
        elif k == "soc":
            self.soc = float(v)
        elif k == "native_a":
            self.native_a = v
        elif k == "ct_state":
            self.ct_mode = {"FRESH": "normal", "AGING": "normal", "STALE": "stale", "IMPLAUSIBLE": "implausible", "FROZEN": "frozen", "UNKNOWN": "unknown"}[v]
            self._seed_ct()
        elif k == "ct_age_s":
            pass
        elif k == "clock_trusted":
            self.clock_trusted = bool(v)
            self.ntp_synced = bool(v)
        elif k == "profile_valid":
            if not v:
                self.set_profile(None)
        elif k == "time_pub_s":                     # [lane H2 round 2] the period of the clock texts (60 s is the firmware's; the suites run at 15 s so that the time trust arrives in 30 s)
            self.time_pub_s = max(1, int(v))
        elif k == "telemetry_pub_s":
            self.telemetry_pub_s = max(1, int(v))
        elif k == "profile_state":                  # [lane H2 round 2] the stored profile's class: CORRUPT (a damaged record: the SAVE then needs the REPLACE CORRUPT phrase), VALID is the default
            if v == "CORRUPT":
                self.profile_cls = U.PC_CORRUPT
            elif v == "VALID" and self.profile is not None:
                self.profile_cls = U.PC_VALID
            else:
                raise KeyError(f"unknown profile_state {v}")
        elif k == "live_match":
            self.profile_live_match_override = None if v else False
        elif k == "grid_connected":
            self.grid_connected = bool(v)
        elif k == "telemetry_online":
            self.telemetry_online = bool(v)
            self.config_online = bool(v)
        elif k == "config_online":
            self.config_online = bool(v)
        elif k == "ntp_synced":
            self.ntp_synced = bool(v)
        elif k == "clock_difference":
            self.clock_diff_s = int(v)
        elif k == "rtc_stall":
            self.rtc_stall = bool(v)
        elif k == "rtc_correction":
            self.rtc_correction = bool(v)
        elif k == "bus_free":
            self.bus_free = bool(v)
        elif k == "supervision":
            if v == "STARTUP":
                self.have_valid = False
                self.supervised_since_ms = None
            elif v == "SUSPECT":
                self.last_valid_ms = self.up_ms() - 120_000
                self.supervised_since_ms = None
            elif v == "LOST":
                self.last_valid_ms = self.up_ms() - 400_000
                self.supervised_since_ms = None
            elif v == "SUPERVISED_FRESH":
                self.last_valid_ms = self.up_ms() - 5_000
                self.supervised_since_ms = self.up_ms() - 60_000
        elif k == "slots":
            for i, w in enumerate(v):
                self.live.source[i] = w
        elif k == "lease":
            self.lease_open_scripted(v["request_a"], v.get("target_soc", 80), v.get("window_h", 5))
        elif k == "other_lease":
            self.other_lease = bool(v)
        elif k == "recovery_required":
            if v:
                self._script_past_episode()
        elif k == "profile_drift":
            self.live.target[1] = (self.live.target[1] + 10) % 100      # a deliberate drift: live differs from the saved profile
        elif k == "ALL_UNAVAILABLE":
            pass
        else:
            raise KeyError(f"unknown scenario flag {k}")

    def _script_past_episode(self) -> None:
        """An emergency F4 happened earlier and has finished: the URM holds a LATCHED_COMPLETE / PROTECTED_COMPLETE record, F4 VERIFIED, Grid bits clear.
        [ASSUMED] the record is constructed here (a scripted past), not produced by a run; the live runs are produced by the URM model itself."""
        m = self.urm
        epoch = self.epoch() if self.clock_trusted else 0
        gen = self.profile.generation if self.profile_valid() else 0
        binding = self.profile.binding if self.profile_valid() else 0
        self.live.source = [0] * 6                                   # F4 cleared every Grid bit
        if self.profile_valid():
            result = P.RE["PROTECTED_ONLY_BLOCKED_RAISE"] if not U.urm_e1_equal(self.profile, self.live) else P.RE["ALREADY_AT_PROFILE"]   # [CODE urm_protect_only_result]
        else:
            result = P.RE["PREEMPTED_NO_PROFILE"]
        fault = K.REASON_R1_BY_NAME["R_URM_PROTECT_ONLY_HOLD"] if result == P.RE["PROTECTED_ONLY_BLOCKED_RAISE"] else 0
        mask = U.urm_diff_mask(self.profile, self.live) if (self.profile_valid() and result not in (P.RE["ALREADY_AT_PROFILE"], P.RE["PREEMPTED_NO_PROFILE"])) else 0
        rec = P.RecoveryRecordV2(magic=P.RECOVERY_V2_MAGIC, schema=P.RECOVERY_V2_SCHEMA, size=P.RECOVERY_V2_SIZE, state=P.RS["LATCHED_COMPLETE"],
                                 reason=P.RR["OWNER_STOP"], result=result, flags=K.kFlagF4Emergency, event_seq=1, event_epoch=epoch,
                                 profile_generation=gen, profile_binding=binding, f4_slots=1, fault_code=fault, held_back_mask=mask, mode_at_event=m.mode)
        m.rec = P.seal_recovery_v2(rec)
        m.f4.state, m.f4.phase, m.f4.reason, m.f4.latch_ram, m.f4.runs, m.f4.episode_slots, m.f4.run_slots = F.F4_VERIFIED, F.F4P_IDLE, F4_OWNER_STOP, True, 1, 1, 1
        m.stage = U.UST_HOLD
        m.stage_ms = self.up_ms()
        self.f4_last_reason, self.f4_last_slots = F4_OWNER_STOP, 1
        self.f4_last_epoch = epoch
        self.f4_prev_state = F.F4_VERIFIED
        self.ev_seq = 3
        self.last_event_text = S.event_line(3, self.up_ms() // 1000, "F4", "OWNER_STOP", "VERIFIED", "1", 200)
        self.counters["f4_runs"] = 1

    # -- supervision, CT and clock-derived reads --------------------------------------------------------------------------------
    def sup_state(self) -> int:
        age = self.up_ms() - (self.last_valid_ms if self.have_valid else self.boot_origin_ms)   # no valid heartbeat since boot: age counts from boot
        return G.supervision_state(self.have_valid, age)

    def sup_stable(self) -> bool:
        return self.sup_state() == S.SUP_SUPERVISED and self.supervised_since_ms is not None and (self.up_ms() - self.supervised_since_ms) >= K.kReadinessSupervisedS * 1000

    def est_w(self) -> int:
        return G.import_estimate_w(self.mean30_w, self.latest_w)

    def inhibit_active(self, kind: str) -> bool:
        until = self.inhibit_until[kind]
        return S.inhibit_active(until, True, self.clock_trusted, self.epoch(), False, 0)

    # -- leases ----------------------------------------------------------------------------------------------------------------
    def end_lease(self, restore: bool) -> None:
        """END: [DOC FW-006/FW-007] END-AND-RESTORE puts register 230 back to the normal value when the safe-release gate allows it; END AND KEEP GRID STOPPED
        runs F4 first (reason OWNER_END_KEEP) and ends the lease once F4 is VERIFIED (r1_end_keep_stopped)."""
        if self.lease is None:
            self.gentle_note("END IGNORED - no Gentle Charge lease or restore is owed")
            return
        if restore:
            self.lease_end_pending = True
            self.end_retry_ms = self.up_ms()
            self.try_end_restore()
        else:
            self.r1_end_keep_stopped()

    def try_end_restore(self) -> None:
        """[CODE gate_decide] the raise of register 230 back to the saved normal value goes through the safe-release gate; refused = the lease stays and END is
        asked again every tick (the watchdog)."""
        if self.lease is None or not self.lease_end_pending:
            return
        g = G.gate_decide(G.GateIn(kind=G.RK_RAISE_230, live_a=self.live.r230, target_a=self.original_a, ct_fresh=self.ct_fresh, bus_quiet=self.bus_free,
                                   ownership_ok=True, import_latest_w=self.latest_w, import_mean30_w=self.mean30_w, ceiling_latched_w=self.lease["ceiling_w"],
                                   f4_pending=F.f4_pending(self.urm.f4), latch_set=U.urm_latch(self.urm), grid_active=True))
        self.gate_decision, self.gate_reason = g.decision, g.reason
        if g.decision in (G.GD_ALLOW, G.GD_SIZED):
            self.counters["gate_allowed"] += 1
            self.live.r230 = g.allowed_a
            if g.allowed_a >= self.original_a:
                self.lease = None
                self.lease_end_pending = False
                self.lease_adjust = ""
                self.native_a = 0
                self.gentle_note("RESTORED OK - original inverter settings verified")
        else:
            self.counters["gate_held"] += 1
            self.gentle_last_reason = K.reason_name_r1(g.reason)

    # -- the 1-second tick ---------------------------------------------------------------------------------------------------------
    def tick(self) -> None:
        t = self.clock()
        dt = max(0.0, min(30.0, t - self.last_tick))
        self.last_tick = t
        now_ms = self.up_ms()
        # supervision bookkeeping
        st = self.sup_state()
        if st != S.SUP_SUPERVISED:
            self.supervised_since_ms = None
        elif self.supervised_since_ms is None:
            self.supervised_since_ms = now_ms
        # physics (ASSUMED simple model; the models decide every protective step)
        self._physics(dt)
        # the Gentle governor: protective step-down of an open lease when the import estimate exceeds the ceiling [DOC FW-074/FW-085; CODE gate_decide]
        if self.lease and self.charge_w and self.est_w() + K.kGateMarginW > K.effective_ceiling_w(self.lease["ceiling_w"]):
            safe = G.safe_current_a(self.est_w() - K.charger_ac_w(self.live.r230), self.lease["ceiling_w"], 0, self.live.r230)
            if safe < self.live.r230 and safe > 0:
                self.lease_adjust = f"230:{self.live.r230}>{safe}"
                self.live.r230 = safe
                self.lease["forced_dec"] += 1
        if self.lease_end_pending and (now_ms - getattr(self, "end_retry_ms", -10**9)) >= 15_000:     # the watchdog asks again every 15 s
            self.end_retry_ms = now_ms
            self.try_end_restore()
        if self.lease and self.epoch() >= self.lease["window_end"] and not self.lease_end_pending:
            self.r1_planned_stop("WINDOW_END") if self.profile_valid() and self.clock_trusted else None
            self.lease_end_pending = True
        for k in ("free_power_write_enable", "dump_to_grid_write_enable", "gentle_charge_write_enable", "dump_power_limits_write_enable"):   # [CODE the arms switch themselves off after 60 s]
            if self.get(k) == "on" and t - self.arm_t.get(k, t) > 60:
                self.set(k, "off")
        self.fp_tick()
        self.dump_tick()
        self.manual_tick()
        self.r1_tick()
        self.clocks_tick()
        self._publish()
        self.flush()

    def _physics(self, dt: float) -> None:
        L = self.live
        any_grid_bit = any(w & 1 for w in L.source)
        stopped = self.urm.f4.latch_ram or F.f4_pending(self.urm.f4)
        active_charge = (self.lease is not None or self.native_a > 0 or self.fp_active) and any_grid_bit and not stopped and self.grid_connected
        charge_a = L.r230 if active_charge else 0
        self.charge_w = K.charger_ac_w(charge_a) if charge_a else 0
        self.dump_w = 0
        if self.dump_active and not stopped and self.grid_connected:
            self.dump_w = min(self.dp["ceiling_w"], self.dp["export_w"] + max(0, self.house_w - self.pv_w))
        net = self.house_w + self.charge_w - self.pv_w - self.dump_w
        self.grid_w = net if self.grid_connected else 0
        self.latest_w = max(0, self.grid_w)
        self.mean30_w = int(self.mean30_w + (self.latest_w - self.mean30_w) * min(1.0, dt / 30.0))
        discharge_w = self.dump_w + (max(0, self.house_w - self.pv_w) if not self.grid_connected else 0)
        self.soc = max(0.0, min(100.0, self.soc + (self.charge_w - discharge_w) * dt / (15360.0 * 36.0)))

    # -- publish: write every derived entity from the engine state ------------------------------------------------------------------
    def _publish(self, initial: bool = False) -> None:
        P_ = self.set
        self.r1_publish()
        self.legacy_publish()
        self.stage_publish()
        cw, dw = self.charge_w, self.dump_w
        P_("ecco_battery_soc", round(self.soc, 1))
        P_("ecco_battery_output_power", dw - cw + (max(0, self.house_w - self.pv_w) if not self.grid_connected else 0))   # positive = discharge (INTERFACES s3)
        P_("ecco_load_power", self.house_w)
        P_("ecco_pv_power", self.pv_w)
        P_("ecco_grid_power_ct_clamp", self.grid_w)
        P_("ecco_grid_voltage_l1", 230 if self.grid_connected else 0)
        P_("ecco_grid_voltage_l2", 230 if self.grid_connected else 0)
        P_("ecco_grid_frequency", 50.0 if self.grid_connected else 0.0)
        if self.lease:
            P_("gentle_charge_commanded_current", self.live.r230)
            P_("gentle_charge_original_current", self.original_a)
            P_("gentle_charge_import_ceiling_in_force", self.lease["ceiling_w"] or K.kImportCeilingMaxW)
            P_("gentle_charge_changes_this_lease", self.lease["changes"])
            P_("gentle_charge_forced_decreases", self.lease["forced_dec"])
        P_("ecco_planned_stop_owed_slots", S.slots_text(self.planned.owed_mask if self.planned.state == S.PSS_OWED else 0, 24))

    # -- supervision -------------------------------------------------------------------------------------------------------------------
    def heartbeat(self, challenge: str) -> dict:
        """[DOCUMENTED supervision heartbeat package header + FW-062/-064] The firmware accepts only the CURRENT challenge, consumes it, and
        publishes the next one."""
        if challenge == self.challenge:
            now = self.up_ms()
            self.have_valid = True
            self.last_valid_ms = now
            self.valid_hb += 1
            self.challenge_gen += 1
            self.challenge = self._new_challenge()
            if self.supervised_since_ms is None:
                self.supervised_since_ms = now          # [ASSUMED] the SUPERVISED stretch starts at the first valid heartbeat
            res = "VALID"
            self.set("ecco_supervision_last_valid_heartbeat", self.clock_text())
        else:
            self.invalid_hb += 1
            res = "INVALID"
            self.set("ecco_supervision_last_invalid_heartbeat_reason", "CHALLENGE_MISMATCH")   # [ASSUMED] token
        self._log("ha_supervision_heartbeat", {"ok": res}, "DOCUMENTED", res)
        return {"result": res}

    # -- request acknowledgement (FW-080) --------------------------------------------------------------------------------------------
    def _ack(self, feat: str, accepted: bool, rc: str) -> str:
        self.seq += 1
        text = f"seq={self.seq};feat={feat};res={'ACCEPTED' if accepted else 'REFUSED'};rc={rc};up={self.up_ms() // 1000}"
        self.ack_text = text
        self.counters["gate_allowed" if accepted else "gate_held"] += 1
        return text

    # -- commands: buttons, numbers, switches, selects ------------------------------------------------------------------------------
    def press(self, key: str) -> dict:
        row = self.rows.get(key)
        if not row:
            return {"ok": False, "why": "no such entity"}
        res: dict = {"ok": True}
        label = "ASSUMED"
        if key == "stop_grid_charging":
            # [DOCUMENTED FW-001] always accepted, also while latched or BLOCKED; needs no arm, phrase, lease, clock, HA or plan
            self.r1_stop_grid_charging("OWNER_STOP")
            res["effect"] = "F4 OWNER_STOP started"
            label = "DOCUMENTED"
        elif key == "end_gentle_lease_restore_when_safe":
            self.end_lease(True)
            res["effect"] = "END requested (the raise of 230 goes through the gate)"
            label = "DOCUMENTED"
        elif key == "end_and_keep_grid_stopped":
            self.end_lease(False)
            res["effect"] = "END AND KEEP: F4 OWNER_END_KEEP first, the lease ends once F4 is verified"
            label = "DOCUMENTED"
        elif key == "start_gentle_charge":
            res.update(self.gentle_start())          # [CODE gentle_charge_start: arm, start_check, the R1 start check; nothing is written to the inverter]
            label = "CODE-DERIVED"
        elif key == "start_free_power_charge_now":
            res["effect"] = self.fp_press_start()
            label = "CODE-DERIVED"
        elif key == "end_free_power_restore_now":
            res["effect"] = self.fp_press_end()
            label = "CODE-DERIVED"
        elif key == "start_dump_to_grid_now":
            res["effect"] = self.dump_press_start()
            label = "CODE-DERIVED"
        elif key == "end_dump_to_grid_restore_now":
            res["effect"] = self.dump_press_end()
            label = "CODE-DERIVED"
        elif key == "load_all_current_tou_slots_to_manual_staging":
            res["effect"] = self.manual_load(None)
            label = "CODE-DERIVED"
        elif key.startswith("load_current_slot_") and key.endswith("_to_manual_staging"):
            res["effect"] = self.manual_load(int(key.split("_")[3]))
            label = "CODE-DERIVED"
        elif key.startswith("apply_manual_slot_") and key.endswith("_settings"):
            res["effect"] = self.manual_apply(int(key.split("_")[3]))
            label = "CODE-DERIVED"
        elif key == "ecco_fallback_profile_review_current_configuration":
            res["effect"] = self.profile_review()
            label = "CODE-DERIVED"
        elif key == "sync_inverter_clock":
            self.clock_diff_s = 0
            self.verified_corrections += 1
            self.set("last_correction", self.clock_text())
            self.set("last_correction_result", "Verified - inverter clock matches NTP")
            res["effect"] = "inverter clock corrected"
        else:
            self.set(f"_pressed_{key}", self.clock())   # [ASSUMED] every other button is recorded and has no effect
            res["effect"] = "recorded only (ASSUMED: no behaviour modelled)"
        self._log("press", {"key": key}, label, res.get("effect", ""))
        self._publish()
        self.flush()
        return res

    def set_number(self, key: str, value: float) -> None:
        self.set(key, value)             # a number stores its value; range checks are the Home Assistant number entity's
        if key.startswith("manual_slot_"):
            n = int(key.split("_")[2])
            f = key.split("_", 3)[3]
            fld = {"start_hhmm": "start", "end_hhmm": "end", "power": "power", "target_soc": "soc"}.get(f)
            if fld:
                self.stage[n - 1][fld] = int(value)
        self._log("number", {"key": key, "value": value}, "ASSUMED")
        self.flush()

    def set_switch(self, key: str, on: bool) -> None:
        self.set(key, "on" if on else "off")
        if on:
            self.arm_t[key] = self.clock()
        if key == "gentle_charge_write_enable" and on:
            self.gentle_arm_since = self.clock()
        if key == "ecco_recovery_arm":
            self.arm_on = on
            if on:
                self.arm_since_ms = self.up_ms()
        elif key == "manual_stage_grid_charge_enabled":
            self.stage_grid_charge = on
        self._log("switch", {"key": key, "on": on}, "DOCUMENTED" if key == "ecco_recovery_arm" else "ASSUMED")
        self.flush()

    def select_option(self, key: str, option: str) -> None:
        self.set(key, option)
        if key.startswith("manual_slot_"):
            n = int(key.split("_")[2])
            if key.endswith("charge_source"):
                self.stage[n - 1]["src"] = option
            elif key.endswith("_mode"):
                self.stage[n - 1]["mode"] = option
        elif key == "manual_reg244_staged_load_export_mode":
            self.stage_reg244 = option
        self._log("select", {"key": key, "option": option}, "ASSUMED")
        self.flush()

    # -- the fallback profile: Review, Save, Invalidate (SV-006) ----------------------------------------------------------------------------
    def profile_review(self) -> str:
        """[CODE fallback_capture texts] the review reads the live registers (31 words) and offers a candidate id for 120 s."""
        if self.legacy_open() or self.r1_save_blocked():       # [CODE cfe3643 F-08 / RN-03] the editor's states and any open lease make the candidate not saveable
            txt = "REVIEW CLEARED - a temporary operation started (Free Power)" if self.fp_active else "REFUSED - a temporary operation or a recovery is open"
            self.set("ecco_fallback_profile_last_action_result", txt)
            return txt
        words = self.live_words()
        cid = P.fnv1a64(("|".join(str(w) for w in words)).encode()) & 0xFFFFFFFFFFFFFFFF
        self.review = {"id": f"{cid:016X}", "t": self.clock(), "words": words}
        self.set("ecco_fallback_profile_review_id", self.review["id"])
        self.set("ecco_fallback_profile_review", "st=CANDIDATE_READY;prior=" + ("VALID" if self.profile_valid() else "NOT_CAPTURED") + ";exp=120;warn=-;obl=FP:CM,DP:CM,R4:CM,BUS:OK;latch=-;sv=-")
        self.set("ecco_fallback_profile_last_action_result", "CANDIDATE READY - both read passes agree on all 31 registers; check the values, then arm and save within 120 s")
        return "CANDIDATE READY"

    def profile_execute(self, action: str, target_id: str, confirmation: str) -> dict:
        """SV-006 [DOC: protocol Review, Arm, 'SAVE <review id>'; refusal texts CODE fallback_save.py]. SAVE writes profile V2 from the reviewed words."""
        pre = "SAVE REFUSED - " if action == "SAVE" else "INVALIDATE REFUSED - "

        def refuse(body: str) -> dict:
            self.set("ecco_fallback_profile_last_action_result", pre + body)
            return {"ok": False, "text": pre + body}

        if action == "SAVE":
            if not self.arm_on:
                return refuse("ECCO Fallback Profile Arm is not on")
            if self.review is None or self.r1_save_blocked():
                # [CODE cfe3643 F-08 / RN-03] while a lease, an owed planned stop, an open recovery record or the recovery latch is open the reviewed candidate is made NOT saveable (cand_saveable = false)
                return refuse("no saveable candidate - press Review Current Configuration first")
            if self.clock() - self.review["t"] > 120:
                return refuse("candidate expired (120 s) - review again")
            if len(target_id) != 16 or any(c not in "0123456789ABCDEFabcdef" for c in target_id):
                return refuse("candidate ID must be 16 hex characters")
            if target_id.upper() != self.review["id"]:
                return refuse("candidate ID does not match the current candidate")
            rid = self.review["id"]
            # [CODE ecco_fallback_save.h G7 / save_requires_replace_phrase] the phrase is "SAVE <id>", and "SAVE <id> REPLACE CORRUPT" exactly when the stored profile is CORRUPT
            expected = f"SAVE {rid}" + (" REPLACE CORRUPT" if self.profile_cls == U.PC_CORRUPT else "")
            if confirmation != expected:
                return refuse(f"confirmation phrase mismatch (expected '{expected}')")
            if not self.sup_stable():
                return refuse("Home Assistant heartbeat is not stable; wait until the dashboard shows it healthy, then review and save again")
            if not self.clock_trusted or not self.ntp_synced:
                return refuse("clock not NTP-synchronised this boot; the capture time would be untrusted")
            if self.legacy_open() or any(self._arm(k) for k in ("free_power_write_enable", "dump_to_grid_write_enable", "manual_configuration_write_enable")):
                return refuse("a Free Power / Dump to Grid / Manual Configuration write arm is on; finish or turn it off first")
            if self.review["words"] != self.live_words():
                return refuse("another ECCO inverter write started since Review - review again")
            gen = self.profile_gen_hw + 1
            self.set_profile(self.capture_profile(gen))
            self.profile_gen_hw = gen
            if self.urm.durable_lost and hasattr(U, "urm_durable_restored"):
                U.urm_durable_restored(self.urm, self.r1_env())     # [CODE cfe3643 F-14, contract 4.5] the owner's re-save after a lost store proved the store works: the DURABLE_LOST latch clears
            self.review = None
            self.set("ecco_fallback_profile_last_action_result", f"SAVED - generation {gen} committed and read back")
            self.set("ecco_recovery_arm", "off")
            self.arm_on = False
            return {"ok": True, "generation": gen}
        if action == "INVALIDATE":
            if not self.arm_on:
                return refuse("ECCO Fallback Profile Arm is not on")
            if not self.profile_valid():
                return refuse("no valid saved profile to invalidate")
            bid = f"{self.profile.binding:016X}"
            if target_id.upper() != bid or confirmation != f"INVALIDATE {target_id}":
                return refuse("confirmation phrase mismatch")
            self.profile = P.seal_profile_v2(P.FallbackProfileV2(**{**self.profile.__dict__, "flags": P.PROFILE_V2_FLAG_INVALIDATED}))
            self.profile_cls = U.PC_INVALIDATED
            self.set("ecco_fallback_profile_last_action_result", "INVALIDATED - the saved profile will not be used")
            self.set("ecco_recovery_arm", "off")
            self.arm_on = False
            return {"ok": True}
        return refuse(f"unsupported action {action}")

    # -- API actions (SV-001..SV-007) ------------------------------------------------------------------------------------------------
    def service(self, name: str, data: dict) -> dict:
        d = dict(data or {})
        if name == "stop_grid_charging":
            # [DOCUMENTED SV-001] reason in OWNER_STOP|HA_HAZARD|RUNNER_HAZARD; anything else is mapped to HA_HAZARD and noted
            reason = d.get("reason", "HA_HAZARD")
            f4r, mapped = self.r1_stop_grid_charging(reason)
            out = {"ok": True, "reason": f4r, "note": "mapped" if mapped else ""}
            label = "DOCUMENTED"
        elif name == "ha_supervision_heartbeat":
            out = self.heartbeat(str(d.get("challenge", "")))
            label = "DOCUMENTED"
        elif name == "set_start_inhibit":
            kind, until = str(d.get("kind", "")), int(d.get("until_epoch", 0))
            if kind not in ("SKIP_TONIGHT", "HOLD_BATTERY", "PREPARE_POWER_CUT"):
                out = {"ok": False, "why": "unknown kind"}
            else:
                self.inhibit_until[kind] = until          # [DOCUMENTED SV-003] restrictive only; until_epoch 0 clears
                if until:
                    self.counters["start_inhibits"] += 1
                out = {"ok": True}
            label = "DOCUMENTED"
        elif name == "gentle_charge_set_plan":
            out = self.set_plan(d)
            label = "CODE-DERIVED"
        elif name == "recovery_execute":
            out = self.r1_recovery_execute(str(d.get("action", "")), str(d.get("target_id", "")), str(d.get("confirmation", "")))
            label = "CODE-DERIVED"
        elif name == "fallback_profile_execute":
            out = self.profile_execute(str(d.get("action", "")), str(d.get("target_id", "")), str(d.get("confirmation", "")))
            label = "CODE-DERIVED"
        elif name == "free_power_recovery_execute":
            self.set("free_power_recovery_last_action_result", f"{d.get('action', '')} refused - no Free Power recovery is owed")   # [ASSUMED] text
            out = {"ok": False, "why": "no Free Power recovery is owed"}
            label = "ASSUMED"
        else:
            out = {"ok": False, "why": "unmodelled action"}
            label = "ASSUMED"
        self._log("service:" + name, d, label, json.dumps(out, default=str)[:200])
        self._publish()
        self.flush()
        return out


F4_OWNER_STOP = F.F4R["OWNER_STOP"]

BEHAVIOURS = [
    ("F4 stop (button and SV-001)", "DOCUMENTED", "FW-001, SV-001, FW-002..005; the phase machine is registry/f4_model.py (CODE-DERIVED) inside the URM machine, driven over a simulated register file and ticked once a second"),
    ("URM episode: R0 record, R1 protect, R2 end automations in place, R4 verify, hold, R3 restore, owner actions", "CODE-DERIVED", "registry/urm_model.py (the machine) executed against the simulated registers the way ecco_r1_runtime.h r1_next_io does; mode PROTECT_ONLY by default (FW-030)"),
    ("Recovery latch, state, reason, result, held-back text, event line, readiness FW-031", "CODE-DERIVED", "published exactly as r1_publish: urm_latch, published_state_of, held_back_text, event_line, r1_readiness_text"),
    ("recovery_execute RESTORE_PROFILE / REACTIVATE / ACCEPT / SET_MODE", "CODE-DERIVED", "r1_recovery_execute: confirmation 'RESTORE <generation>', 'REACTIVATE <seq>', 'ACCEPT <seq>' (arm), 'MODE <m>' (arm); refusal tokens UNKNOWN_ACTION BAD_CONFIRMATION NEEDS_ARM BAD_TARGET URM_REFUSED in the request ack and the event line (the contract text also names recovery_step: finding HA-ISO-10)"),
    ("Recovery arm self-off", "DOCUMENTED", "FW-035: off after 60 s (kArmWindowMs)"),
    ("Supervision challenge and state", "DOCUMENTED", "heartbeat package header: single-use challenge, echo accepted once, next challenge published; state from safe_release_model.supervision_state (CODE-DERIVED)"),
    ("Dead-man", "CODE-DERIVED", "safe_release_model.dead_man_due / deadman_remaining_s: armed while any obligation or record is open; due after 300 s without a valid heartbeat triggers F4 SUPERVISION_LOST"),
    ("CT trust, import trusted, protection response, step-down to 120 A, post-raise watch", "CODE-DERIVED", "safe_release_model ct_*, protection_tick, watch_*; the CT samples are the simulated grid power with a small ripple (ASSUMED source). The watch follows ecco_r1_runtime.h at cfe3643 (WS-03 / F-10): it acts also under the recovery latch; register 230 is stepped down only behind a lease that owns it; under an ACTIVE Gentle lease the lease's own governor writes the decrease and F4 comes when the breach lasts 90 s; under a Free Power lease F4 comes at the breach"),
    ("TOU editor, register 244 and profile Save refused under the R1 latch, a pending F4, an owed planned stop or an open recovery record", "CODE-DERIVED", "r1_editor_blocked / r1_save_blocked (cfe3643, WS-01, F-08, RN-03). Since round 2 (FW2, 419a49e) the apply refusal chain has a branch of its own for it (the owner is told why: HA-ISO-12 CLOSED); register 244 apply is not modelled"),
    ("Free Power START sized to the overlay (house import + min(requested W, charger AC power at the START current) + 500 W under min(latched ceiling, 11 kW))", "CODE-DERIVED", "r1_fp_start_safe_a, r1_fp_start_w, r1_fp_start_amps (cfe3643, F-01 / WS-04); Gentle and Dump keep the generic headroom test"),
    ("Free Power START REDUCED to the import headroom: the largest whole 100 W below the request that fits, never above it, floor 1,000 W (below it R_START_NO_HEADROOM); the status says REDUCED to <W> (requested <W>); one event line", "CODE-DERIVED", "r1_fp_start_plan, r1_fp_start_check, kFpReduceFloorW / kFpReduceStepW (round 2 / FW2, owner direction 5; golden vectors of FIXES_fw2.md reproduced by tests/test_dongle_fw2.py). The intermediate status SNAPSHOT DURABLY COMMITTED - REDUCED is not modelled"),
    ("TOU editor guard: an apply that would start or raise grid charging on a slot that runs now or starts within 300 s passes the safe-release gate (RK_RETICK_SOURCE / RK_RAISE_TARGET_GRID / RK_RAISE_POWER) on trusted import data, an allowed raise starts the 10 minute watch, a refusal writes nothing and the owner text says why; an untrusted clock counts every slot as running", "CODE-DERIVED", "r1_editor_plan, r1_editor_hold, r1_editor_hold_text, r1_live_slot_mask (round 2 / FW2, WS-02, owner direction 6; tests/test_dongle_fw2.py). Editing a slot that does not run is free; register 244 apply is not modelled"),
    ("Gentle START counts the native slot charge that already runs (a Grid slot running, the battery charging above 300 W, PV below 100 W, register 230 5..185 A) and needs the largest fitting current to reach the lease's own minimum current; the plan hand-over is refused while the recovery latch is set (R_F4_LATCHED in the ack, R_NOT_ACTIVE in the note)", "CODE-DERIVED", "r1_native_charge_w, r1_start_floor_a, r1_gentle_start_safe_a, the gentle_charge_set_plan latch branch (round 2 / FW2, HA-05 and WS-10; tests/test_dongle_fw2.py)"),
    ("Grid lost: no restore read, no restore raise (islanded CT reads about 0); F4 re-fired when a fresh read of an emergency episode shows a Grid bit after F4 verified; a verified restore pays an owed planned stop; a re-save after a lost store clears DURABLE_LOST", "CODE-DERIVED", "urm_model (grid_lost, f4_asked, refires: followed from the source's registry/) and r1_tick F-11 / F-14 at cfe3643"),
    ("Start gate tokens and reasons", "CODE-DERIVED", "r1_small_model.start_decide and start_tokens_text over the simulated state"),
    ("Import estimate, headroom, safe current", "CODE-DERIVED", "safe_release_model.import_estimate_w, gate_headroom_w, safe_current_a (live_a = 0 for FW-053, INTERFACES s2); unknown when import data is not trusted (FW-050)"),
    ("Gentle plan hand-over, START, lease, plan evaluation", "CODE-DERIVED", "set_plan only STORES a plan (plan_check, ack feat=GENTLE_PLAN); START (arm + start_check + the R1 start check) opens the lease holding the original current and writes nothing; each plan on an ACTIVE lease goes through gentle_charge_model.check_request (slew, dwell, budget, floor, ceiling, taper) and a raise through gate_decide; the 11 kW ceiling is clamped; the first request after START is not held by the dwell timer (ASSUMED)"),
    ("Start inhibits", "DOCUMENTED", "SV-003: SKIP_TONIGHT, HOLD_BATTERY, PREPARE_POWER_CUT with an until epoch, 0 clears; activity from r1_small_model.inhibit_active"),
    ("Gentle governor step-down", "CODE-DERIVED", "an open lease above the ceiling steps 230 down to safe_current_a and publishes 230:from>to (FW-085); the rule that triggers it is ASSUMED to be est + margin > ceiling"),
    ("END, END AND KEEP", "CODE-DERIVED", "END raises 230 through gate_decide, asked again every second when refused; END AND KEEP runs F4 OWNER_END_KEEP first and ends the lease once F4 is VERIFIED (r1_end_keep_*)"),
    ("Planned stop and baseline re-tick", "ASSUMED", "owed mask and timing from r1_small_model (CODE-DERIVED); the re-tick sequencing is simplified"),
    ("Fallback profile: baseline VALID, live match text, summary, slots, context, Review, Save, Invalidate", "CODE-DERIVED", "fallback_capture text grammars (b2, b5..b8, b10) and fallback_save refusal texts; the profile is exactly the reviewed registers; the V1 durability and probe machinery is not modelled"),
    ("Clocks: NTP text every 60 s, inverter time, last telemetry/configuration update, synced flag, clock difference", "DOCUMENTED", "ecco_time_trust.yaml header: the exact text YYYY-MM-DD HH:MM:SS in the dongle's local time, published about once a minute; periods of the other texts ASSUMED"),
    ("Free Power and Dump to Grid: start preconditions and their texts, ACTIVE text, end, restore", "CODE-DERIVED", "the refusal chain and the status literals are the firmware's (lambda text); amps = lround(W / V) clamped to the saved 230; durations of the phases are ASSUMED; the durable two-phase commit is not modelled"),
    ("Manual TOU configuration: load into staging, apply with the firmware's refusal order, VERIFIED OK", "CODE-DERIVED", "refusal chain and texts from the apply_manual_slot lambdas; the raise of a TOU value goes through gate_decide"),
    ("Physics (house, PV, battery, grid, SOC)", "ASSUMED", "constant house and PV power from the scenario, first-order mean, SOC integration over a 15.36 kWh bank; only the charger power curve is CODE-DERIVED (charger_ac_w)"),
    ("Everything not listed (other buttons, switches, selects, numbers)", "ASSUMED", "recorded, stored and echoed"),
]
