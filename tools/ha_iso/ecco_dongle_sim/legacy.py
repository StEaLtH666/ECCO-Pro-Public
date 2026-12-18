"""The installed (legacy) behaviours of the simulated dongle that Home Assistant observes: the clocks and freshness texts, Free Power, Dump to Grid,
the manual TOU configuration (staging, load, apply) and the Gentle status texts.

Labels: [CODE fw] the text, the order of the refusals or the arithmetic is taken from firmware/ecco_clock_dongle_stage3_4_free_power.yaml (the lambda is named);
        [CODE model] computed by a registry model;  [DOC x] documented;  [ASSUMED] a stand-in (sequencing, durations, physics), never evidence of the firmware.
The durable two-phase commit, the recovery marker and the restore retry machinery of Free Power and Dump are NOT modelled: a restore here is one
verified step after a short delay. What Home Assistant reads (texts, flags, registers, timing of the flags) is what is modelled.
"""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from ._models import F, G, K, S, U
from .r1 import MODE_BITS, SYNC_DIFF_MAX_S, fp_start_amps, fp_start_w

# --- [CODE fw] idle and boot texts (publish_state literals and template sensors) -----------------------------------------------------
IDLE_TEXT = {
    "free_power_status": "Inactive", "dump_to_grid_status": "Inactive", "gentle_charge_status": "Inactive",           # [CODE fw on_boot lines 942, 1047, 1335]
    "free_power_ends_at": "Inactive", "dump_to_grid_ends_at": "Inactive", "gentle_charge_ends_at": "Inactive",         # [CODE fw ends_at templates]
    "dump_to_grid_controller_state": "IDLE", "dump_to_grid_export_containment": "NOT_APPLICABLE", "dump_to_grid_recovery_state": "NONE",
    "configuration_access_mode": "Manual TOU Slots 1-6 writes available - master arm required; automatic writes disabled",     # [CODE fw on_boot]
    "manual_configuration_last_result": "No manual write since boot", "last_correction": "Never", "last_correction_result": "None since boot",
    "ecco_gentle_stop_state": "NONE", "free_power_recovery_state": "NONE", "free_power_recovery_last_action_result": "No Free Power recovery action since boot",
    "free_power_register_244_context_diagnostic": "NONE", "reg244_original_snapshot": "\u2014", "reg244_test_last_result": "No register 244 test since boot",
    "restart_status": "RESTARTING - nothing owed or in progress", "dump_power_limits_status": "No limits change since boot",
    "ecco_fallback_profile_last_action_result": "No Fallback Profile action since boot", "dump_to_grid_last_end_reason": "None since boot",
    "gentle_charge_alert": "NONE", "gentle_charge_last_reason": "NONE",
    "ecco_build_identity": "ecco-r1 simulated", "inverter_capability_profile": "SUNSYNK-8K-SG01LP1-EU (simulated)",
    # ecco_flash_readiness and ecco_safe_to_flash are computed by the census (r1.py, FW4-07)
    "ecco_failback_shadow_state": "SHADOW_IDLE", "ecco_failback_shadow_verdict": "NONE", "ecco_failback_shadow_episode": "NONE", "ecco_failback_shadow_inputs": "NONE",
    "ecco_failback_shadow_soak": "NONE",
    "ecco_aux_port_function": "Generator input", "ecco_battery_control_mode": "Lithium", "ecco_battery_operation_mode": "Capacity",
    "ecco_energy_management_model": "Battery First Mode", "ecco_load_limit_exp_ess_non_ess": "Zero Export", "ecco_inverter_system_state": "normal",
    "ecco_inverter_basic_settings_beep": "Off", "ecco_inverter_basic_settings_sync_clock": "On", "ecco_grid_signal": "Grid connected", "ecco_generator_signal": "No generator",
    "ecco_battery_wake_up_lithium": "Off", "ecco_supervision_last_invalid_heartbeat_reason": "NONE", "ecco_supervision_last_valid_heartbeat": "NONE",
    "free_power_recovery_context": "-", "free_power_recovery_evidence_230_232": "-", "free_power_recovery_evidence_256_261": "-",
    "free_power_recovery_evidence_268_273": "-", "free_power_recovery_evidence_274_279": "-", "free_power_recovery_evidence_id": "-",
    "ecco_fallback_profile_review": "st=IDLE;prior=-;exp=-;warn=-;obl=-;latch=-;sv=-", "ecco_fallback_profile_review_id": "-",
    "ecco_fallback_profile_review_slots": "v=NONE;g=-;244=-;1=-;2=-;3=-;4=-;5=-;6=-;dx=-", "ecco_fallback_profile_review_context": "v=NONE;232=-;243=-;248=-;ring=-;230=-;245=-;247=-;dc=-;di=-",
}

SLOT_SOURCE_NAMES = ("None", "Grid", "Generator", "Grid + Generator")
SLOT_MODE_NAMES = ("None", "General", "Backup", "Charge")


def _hhmm_text(v: int) -> str:
    return f"{v:04d}"


class LegacyMixin:
    # ------------------------------------------------------------------------------------------------------------------------------------
    # reset
    # ------------------------------------------------------------------------------------------------------------------------------------
    def legacy_reset(self) -> None:
        self.fp_active = False
        self.dump_active = False
        self.fp = {"phase": "IDLE", "t0": 0.0, "snap": None, "end_epoch": 0, "amps": 0, "tou_w": 0}
        self.dp = {"phase": "IDLE", "t0": 0.0, "snap": None, "end_epoch": 0, "export_w": 0, "stop_soc": 0, "ceiling_w": 0, "reason": ""}
        self.gentle_status = IDLE_TEXT["gentle_charge_status"]
        self.gentle_alert_text = "NONE"
        self.gentle_last_reason = "NONE"
        self.texts = {k: v for k, v in IDLE_TEXT.items()}
        self.stage_loaded = [True] * 6             # the simulated boot has already auto-loaded the staging [CODE fw tou_autoload_state 1]
        self.stage_auto_state = 1
        self.stage = [self._stage_from_live(i) for i in range(6)]
        self.stage_reg244 = "Zero Export"
        self.stage_grid_charge = True
        self.slot_mode = ["Charge", "General", "General", "General", "General", "General"]   # [ASSUMED] the displayed mode names (not part of the 274..279 words)
        self.manual_write_in_progress = False
        self.manual_attempts = getattr(self, "manual_attempts", 0)          # [CODE manual_write_attempts, since boot: counted once per admitted apply; the editor package expects +1 per Apply]
        self.mw_t0 = 0.0
        self.tz = getattr(self, "tz", "UTC")
        self.time_pub_s = getattr(self, "time_pub_s", 60)
        self.telemetry_pub_s = getattr(self, "telemetry_pub_s", 10)
        self.config_pub_s = 30
        self._clk = {"ntp": None, "inv": None, "tel": None, "cfg": None, "boot": self.clock()}
        self.ntp_synced = True
        self.clock_diff_s = 3                      # inverter minus NTP, seconds [ASSUMED small]
        self.failed_corrections = 0
        self.max_clock_error = 5
        self.rtc_stall = False
        self.rtc_correction = False
        self.ntp_frozen = False
        self.inverter_frozen = False
        self.config_online = True
        self.link_ok = True                        # False: the inverter answers nothing (see r1_publish, FW-075)
        self.link_last_ms = None                   # [CODE rt.link_last_ms] the uptime of the last Modbus answer (the legacy telemetry poll is the one the simulator models)
        self.verified_corrections = 0

    def _stage_from_live(self, i: int) -> dict:
        L = self.live
        return {"start": L.times[i], "end": L.times[(i + 1) % 6], "power": L.power[i], "soc": L.target[i], "src": SLOT_SOURCE_NAMES[L.source[i] & 3],
                "mode": "Charge" if i == 0 else "General"}

    # ------------------------------------------------------------------------------------------------------------------------------------
    # clocks and freshness texts [CODE fw intervals; ASSUMED periods except the 60 s of the NTP text documented in ecco_time_trust.yaml]
    # ------------------------------------------------------------------------------------------------------------------------------------
    def local_dt(self, t: float | None = None) -> datetime:
        return datetime.fromtimestamp(self.clock() if t is None else t, ZoneInfo(self.tz))

    def local_minute_second(self) -> tuple:
        d = self.local_dt()
        return d.hour * 60 + d.minute, d.second

    def clock_text(self, offset_s: float = 0.0) -> str:
        return self.local_dt(self.clock() + offset_s).strftime("%Y-%m-%d %H:%M:%S")   # [DOC ecco_time_trust.yaml: the exact form YYYY-MM-DD HH:MM:SS, local time]

    def clocks_tick(self) -> None:
        now = self.clock()
        c = self._clk
        P_ = self.set
        P_("ntp_synced", "on" if self.ntp_synced else "off")
        P_("rtc_stall_detected", "on" if self.rtc_stall else "off")
        P_("rtc_correction_in_progress", "on" if self.rtc_correction else "off")
        P_("clock_difference", self.clock_diff_s)
        P_("failed_corrections_since_boot", self.failed_corrections)
        P_("verified_corrections_since_boot", self.verified_corrections)
        P_("maximum_clock_error_since_boot", self.max_clock_error)
        P_("telemetry_online", "on" if self.telemetry_online else "off")
        P_("configuration_online", "on" if self.config_online else "off")
        if not self.ntp_frozen and (c["ntp"] is None or now - c["ntp"] >= self.time_pub_s):
            c["ntp"] = now
            P_("ntp_time", self.clock_text() if self.ntp_synced else "Waiting for NTP")
        if not self.inverter_frozen and not self.rtc_correction and (c["inv"] is None or now - c["inv"] >= self.time_pub_s):
            c["inv"] = now
            P_("inverter_time", self.clock_text(self.clock_diff_s))
            # [CODE the RTC read lambda, FW3] the runtime keeps the last VALID read of the inverter clock (the guard of the manual clock sync needs the offset); a read that is not valid (no NTP) withdraws it
            if self.ntp_synced:
                self.note_inverter_clock((self.clock_diff_s + SYNC_DIFF_MAX_S) % 86400 - SYNC_DIFF_MAX_S)      # the glue wraps the offset of the time of day to -43200..43199 s
            else:
                self.note_inverter_clock_invalid()
        if self.telemetry_online and (c["tel"] is None or now - c["tel"] >= self.telemetry_pub_s):
            c["tel"] = now
            P_("last_telemetry_update", self.clock_text())
        if self.config_online and (c["cfg"] is None or now - c["cfg"] >= self.config_pub_s):
            c["cfg"] = now
            P_("last_configuration_update", self.clock_text())

    def publish_clocks_now(self) -> None:
        """Force the next publication of every clock text (control service: lets a test reach the second publication in 11 s instead of waiting 60 s)."""
        self._clk.update(ntp=None, inv=None, tel=None, cfg=None)
        self.clocks_tick()
        self.flush()

    # ------------------------------------------------------------------------------------------------------------------------------------
    # Gentle status texts [CODE fw gentle_charge_status literals]
    # ------------------------------------------------------------------------------------------------------------------------------------
    def gentle_note(self, text: str) -> None:
        self.gentle_status = text

    def gentle_texts(self) -> None:
        P_ = self.set
        if self.lease is not None:
            tgt = self.lease.get("target_soc", 0)
            if self.lease_end_pending:
                st = "END DEFERRED - the safe-release gate holds the register 230 raise; the watchdog will retry"
            else:
                st = f"ACTIVE - VERIFIED OK; holding {self.live.r230} A"        # [CODE kStatusActive + "; holding %u A"]
            P_("gentle_charge_status", st)
            end = self.lease["window_end"]
            P_("gentle_charge_ends_at", self.local_dt(end).strftime("%Y-%m-%d %H:%M:%S") if self.clock_trusted else "Active - end time unavailable")
        else:
            P_("gentle_charge_status", self.gentle_status)
            P_("gentle_charge_ends_at", "Inactive")
        age = self.plan_age_s()
        P_("gentle_charge_plan_age", None if self.plan is None else age)                       # [CODE] seconds since the stored plan arrived; unknown without a plan
        P_("gentle_charge_pending_current", self.plan["request"] if (self.plan is not None and self.lease is not None) else None)
        P_("gentle_charge_writes_tonight", self.lease["changes"] if self.lease is not None else 0)
        P_("gentle_charge_alert", self.gentle_alert_text)
        P_("gentle_charge_last_reason", self.gentle_last_reason)
        P_("gentle_charge_active", "on" if self.lease is not None else "off")
        P_("gentle_charge_holding", "off")
        P_("gentle_charge_operation_in_progress", "off")
        P_("gentle_charge_snapshot_valid", "on" if self.lease is not None else "off")
        P_("gentle_charge_operator_needed", "off")
        P_("gentle_charge_plan_lost", "off")
        P_("gentle_charge_stop_needs_owner", "off")
        P_("gentle_charge_monitor_blind", "off")
        P_("gentle_charge_import_above_ceiling", "on" if (self.lease is not None and self.r1_breach()) else "off")

    # ------------------------------------------------------------------------------------------------------------------------------------
    # legacy leases
    # ------------------------------------------------------------------------------------------------------------------------------------
    def legacy_open(self) -> bool:
        return self.fp_active or self.dump_active or self.fp["phase"] != "IDLE" or self.dp["phase"] != "IDLE" or self.manual_write_in_progress

    def _bat_v(self) -> float:
        v = self.get("ecco_battery_voltage")
        return float(v) if v is not None else 0.0

    def _num(self, key: str, default: float) -> float:
        v = self.get(key)
        try:
            return float(v) if v is not None else default
        except (TypeError, ValueError):
            return default

    def _arm(self, key: str) -> bool:
        return self.get(key) == "on"

    def _arm_off(self, key: str) -> None:
        if self._arm(key):
            self.set(key, "off")

    def _start_refusal_name(self, free_power: bool = False) -> str | None:
        """[CODE fw] r1_start_refusal: the START gate of the runtime (latch, inhibits, profile, supervision, CT, headroom) refuses a legacy start too.
        Free Power (cfe3643, F-01 / WS-04): the headroom test is sized to the overlay the START writes (r1_fp_start_safe_a); since round 2 (FW2) the START is REDUCED to the headroom
        (r1_fp_start_plan, floor 1,000 W); Dump keeps the generic test."""
        if free_power:
            # round 2 (FW2, owner direction 5): the START runs at the largest power that fits (fp_start_plan) instead of being refused as a whole; the granted power stays in fp_granted_w
            watts = self._num("free_power_max_charge_power", 3000.0)
            name, _plan = self.fp_start_check(watts, self._bat_v(), False)
            return name
        si = self.start_inputs_for_legacy()
        tokens, reason = S.start_decide(si)
        return K.reason_name_r1(reason) if reason else None

    def start_inputs_for_legacy(self, need_batt: bool = False):
        si = self.start_inputs(need_batt)
        si.other_lease = self.lease is not None
        return si

    # -- Free Power -----------------------------------------------------------------------------------------------------------------------
    def fp_reject_text(self) -> str | None:
        """[CODE fw start_free_power_override else-branch, in the firmware's order]"""
        if self.fp_active:
            return "REJECTED - Free Power already active"
        if self.fp["snap"] is not None:
            return "REJECTED - saved snapshot pending restore/recovery"
        if self.fp["phase"] != "IDLE" or self.manual_write_in_progress or self.dp["phase"] != "IDLE":
            return "REJECTED - another inverter write is active"
        if self.rtc_correction:
            return "REJECTED - RTC correction currently active"
        if self.dump_active or self.dp["snap"] is not None:
            return "REJECTED - Dump to Grid override/recovery owns inverter settings"
        if self.lease is not None or (self.planned.state == S.PSS_OWED):
            return "REJECTED - a grid-charge source stopped by Gentle Charge is still owed (it is re-ticked first)"
        if not self.config_online:
            return "REJECTED - inverter configuration offline"
        if not self.ntp_synced or not self.clock_trusted:
            return "REJECTED - valid NTP time required for automatic end"
        v = self._bat_v()
        if not (40.0 <= v <= 65.0):
            return "REJECTED - plausible live battery voltage required for W-to-A conversion"
        if not self._arm("free_power_write_enable"):
            return "REJECTED - arm Free Power Write Enable first"
        if not self.bus_free:
            return "REJECTED - Modbus bus busy with another transaction; try again shortly"
        refusal = self._start_refusal_name(free_power=True)
        if refusal:
            return f"REJECTED - START refused by a firmware inhibit ({refusal}); nothing written"
        return None

    def fp_press_start(self) -> str:
        txt = self.fp_reject_text()
        if txt:
            self.set("free_power_status", txt)
            self._arm_off("free_power_write_enable")
            self.counters.setdefault("fp_failures", 0)
            return txt
        self.fp.update(phase="STARTING", t0=self.clock(), snap=self.live.copy())
        self.set("free_power_status", "STARTING - taking fresh inverter snapshot")
        self.fp_attempts = getattr(self, "fp_attempts", 0) + 1
        return "STARTING"

    def fp_activate(self) -> None:
        """[CODE fw] amps = lround(watts / volts) clamped to 1..snapshot reg230; all six TOU powers = watts; every slot Grid; the activation is a gated RAISE."""
        snap: U.UrmLive = self.fp["snap"]
        watts = self._num("free_power_max_charge_power", 3000.0)
        if self.fp_granted_w != 0 and float(self.fp_granted_w) < watts:      # [CODE round 2] the power the START check granted when it is below the request (the reduced lease)
            watts = float(self.fp_granted_w)
        minutes = int(round(self._num("free_power_duration", 60.0)))
        amps = max(1, min(int(round(watts / max(1.0, self._bat_v()))), snap.r230))
        g = G.gate_decide(self.gate_in(kind=G.RK_RAISE_230, live_a=self.live.r230, target_a=amps, ct_fresh=self.ct_fresh, bus_quiet=True, ownership_ok=True,
                                       import_latest_w=self.latest_w, import_mean30_w=self.mean30_w, ceiling_latched_w=0, f4_pending=F.f4_pending(self.urm.f4),
                                       latch_set=U.urm_latch(self.urm), grid_active=True))
        self.gate_decision, self.gate_reason = g.decision, g.reason
        if g.decision not in (G.GD_ALLOW, G.GD_SIZED) and amps > self.live.r230:
            self.counters["gate_held"] += 1
            self.fp.update(phase="IDLE", snap=None)
            self.set("free_power_status", f"REJECTED - START refused by a firmware inhibit ({K.reason_name_r1(g.reason)}); nothing written")
            return
        self.counters["gate_allowed"] += 1
        amps = min(amps, g.allowed_a) if g.decision == G.GD_SIZED and g.allowed_a else amps
        self.live.r230 = amps
        self.live.power = [int(round(watts))] * 6
        self.live.source = [w | 1 for w in self.live.source]
        self.live.r232 |= 1
        self.note_write()
        self.fp.update(phase="ACTIVE", amps=amps, tou_w=int(round(watts)), end_epoch=self.epoch() + minutes * 60)
        self.fp_active = True
        self.native_a = 0
        G.watch_on_raise(self.watch, self.up_ms())                       # [CODE fw r1_legacy_raise_done] the 10 minute post-raise watch
        if self.fp_granted_w != 0 and self.fp_granted_w < self.fp_requested_w:                 # [CODE round 2] the status says it was REDUCED
            self.set("free_power_status", f"ACTIVE - VERIFIED OK; REDUCED to {int(round(watts))}W (requested {self.fp_requested_w}W) for import headroom; {amps}A grid charge; automatic restore armed")
        else:
            self.set("free_power_status", f"ACTIVE - VERIFIED OK; {amps}A grid charge; automatic restore armed")

    def fp_press_end(self) -> str:
        if self.fp["snap"] is None and not self.fp_active:
            self.set("free_power_status", "END IGNORED - no saved Free Power snapshot")
            return "IGNORED"
        if self.fp["phase"] in ("ENDING", "RESTORING"):
            return "ALREADY"
        self.fp.update(phase="ENDING", t0=self.clock())
        self.set("free_power_status", "END REQUESTED - restoring as soon as inverter write path is clear")
        return "ENDING"

    def fp_restore(self) -> None:
        snap: U.UrmLive = self.fp["snap"]
        if snap is not None:
            self.live.r230, self.live.r232 = snap.r230, snap.r232
            self.live.power, self.live.target, self.live.source = list(snap.power), list(snap.target), list(snap.source)
            self.note_write()
        self.fp.update(phase="IDLE", snap=None)
        self.fp_active = False
        self.set("free_power_status", "RESTORED OK - original inverter settings verified")
        self._arm_off("free_power_write_enable")

    def fp_tick(self) -> None:
        now = self.clock()
        ph = self.fp["phase"]
        if ph == "STARTING" and now - self.fp["t0"] >= 3:
            self.fp_activate()
        elif ph == "ACTIVE":
            if self.epoch() >= self.fp["end_epoch"]:
                self.fp_press_end()
        elif ph == "ENDING" and now - self.fp["t0"] >= 2:
            self.fp.update(phase="RESTORING", t0=now)
            self.set("free_power_status", "RESTORING - confirming live inverter state before writing")
        elif ph == "RESTORING" and now - self.fp["t0"] >= 3:
            self.fp_restore()

    # -- Dump to Grid ---------------------------------------------------------------------------------------------------------------------
    def dump_reject_text(self) -> str | None:
        """[CODE fw start_dump_to_grid_override, same chain as Free Power]"""
        if self.dump_active:
            return "REJECTED - Dump to Grid already active"
        if self.dp["snap"] is not None:
            return "REJECTED - saved snapshot pending restore/recovery"
        if self.dp["phase"] != "IDLE" or self.manual_write_in_progress or self.fp["phase"] != "IDLE":
            return "REJECTED - another inverter write is active"
        if self.rtc_correction:
            return "REJECTED - RTC correction currently active"
        if self.fp_active or self.fp["snap"] is not None:
            return "REJECTED - Free Power override/recovery owns inverter settings"
        if self.lease is not None or (self.planned.state == S.PSS_OWED):
            return "REJECTED - a grid-charge source stopped by Gentle Charge is still owed (it is re-ticked first)"
        if not self.config_online:
            return "REJECTED - inverter configuration offline"
        if not self.ntp_synced or not self.clock_trusted:
            return "REJECTED - valid NTP time required for automatic end"
        if not self._arm("dump_to_grid_write_enable"):
            return "REJECTED - arm Dump to Grid Write Enable first"
        if not self.bus_free:
            return "REJECTED - Modbus bus busy with another transaction; try again shortly"
        refusal = self._start_refusal_name()
        if refusal:
            return f"REJECTED - START refused by a firmware inhibit ({refusal}); nothing written"
        return None

    def dump_press_start(self) -> str:
        txt = self.dump_reject_text()
        if txt:
            self.set("dump_to_grid_status", txt)
            self._arm_off("dump_to_grid_write_enable")
            return txt
        self.dp.update(phase="STARTING", t0=self.clock(), snap=self.live.copy(), reason="")
        self.set("dump_to_grid_status", "STARTING - taking fresh inverter snapshot")
        return "STARTING"

    def dump_activate(self) -> None:
        export_w = int(self._num("dump_to_grid_export_power", 3000.0))
        stop_soc = int(self._num("dump_to_grid_stop_soc", 30.0))
        minutes = int(self._num("dump_to_grid_duration", 60.0))
        ceiling = int(self._num("dump_to_grid_power_ceiling", 8000.0))
        self.live.r244 = 0                                              # Allow Export for the lease [ASSUMED mapping of the lease's export mode]
        self.note_write()
        self.dp.update(phase="ACTIVE", t0=self.clock(), export_w=export_w, stop_soc=stop_soc, ceiling_w=ceiling, end_epoch=self.epoch() + minutes * 60)
        self.dump_active = True
        self.native_a = 0
        self.set("dump_to_grid_controller_state", "SETTLING")
        self.dump_status_text()

    def dump_status_text(self) -> None:
        d = self.dp
        state = self.get("dump_to_grid_controller_state") or "SETTLING"
        self.set("dump_to_grid_status",
                 f"ACTIVE - VERIFIED OK; target {d['export_w']}W export - {state} - battery ceiling {min(d['ceiling_w'], d['export_w'] + max(0, self.house_w))}W; Stop SOC {d['stop_soc']}%")

    def dump_press_end(self, reason: str = "MANUAL END") -> str:
        if self.dp["snap"] is None and not self.dump_active:
            self.set("dump_to_grid_status", "END IGNORED - no saved Dump to Grid snapshot")
            return "IGNORED"
        if self.dp["phase"] in ("ENDING", "RESTORING"):
            return "ALREADY"
        if not self.dp["reason"]:
            self.dp["reason"] = reason
            self.set("dump_to_grid_last_end_reason", reason)
        self.dp.update(phase="ENDING", t0=self.clock())
        self.set("dump_to_grid_status", "END REQUESTED - restoring as soon as inverter write path is clear")
        return "ENDING"

    def dump_restore(self) -> None:
        snap: U.UrmLive = self.dp["snap"]
        if snap is not None:
            self.live.r244 = snap.r244
            self.live.power, self.live.target, self.live.source = list(snap.power), list(snap.target), list(snap.source)
            self.note_write()
        self.dp.update(phase="IDLE", snap=None)
        self.dump_active = False
        self.set("dump_to_grid_controller_state", "IDLE")
        self.set("dump_to_grid_status", "RESTORED OK - original inverter settings verified")
        self._arm_off("dump_to_grid_write_enable")

    def dump_tick(self) -> None:
        now = self.clock()
        ph = self.dp["phase"]
        if ph == "STARTING" and now - self.dp["t0"] >= 3:
            self.dump_activate()
        elif ph == "ACTIVE":
            if now - self.dp["t0"] >= 30 and self.get("dump_to_grid_controller_state") == "SETTLING":
                self.set("dump_to_grid_controller_state", "TRACKING")
            self.dump_status_text()
            if self.epoch() >= self.dp["end_epoch"]:
                self.dump_press_end("DURATION EXPIRED")
            elif self.soc <= self.dp["stop_soc"]:
                self.dump_press_end("STOP SOC REACHED")
            elif not self.telemetry_online:
                self.dump_press_end("TELEMETRY LOST")
        elif ph == "ENDING" and now - self.dp["t0"] >= 2:
            self.dp.update(phase="RESTORING", t0=now)
            self.set("dump_to_grid_status", "RESTORING - confirming live inverter state before writing")
        elif ph == "RESTORING" and now - self.dp["t0"] >= 3:
            self.dump_restore()

    def terminate_legacy_in_place(self) -> None:
        """R2 [DOC architecture 4.2]: every automation ends in place; nothing is restored by it (the recovery manager owns the registers from here)."""
        if self.fp_active or self.fp["snap"] is not None:
            self.fp.update(phase="IDLE", snap=None)
            self.fp_active = False
            self.set("free_power_status", "ENDED IN PLACE by the recovery manager")
        if self.dump_active or self.dp["snap"] is not None:
            self.dp.update(phase="IDLE", snap=None)
            self.dump_active = False
            self.set("dump_to_grid_controller_state", "IDLE")
            self.set("dump_to_grid_status", "ENDED IN PLACE by the recovery manager")

    def legacy_publish(self) -> None:
        P_ = self.set
        P_("free_power_active", "on" if self.fp_active else "off")
        P_("free_power_operation_in_progress", "on" if self.fp["phase"] in ("STARTING", "ENDING", "RESTORING") else "off")
        P_("free_power_snapshot_valid", "on" if self.fp["snap"] is not None else "off")
        P_("dump_to_grid_active", "on" if self.dump_active else "off")
        P_("dump_to_grid_operation_in_progress", "on" if self.dp["phase"] in ("STARTING", "ENDING", "RESTORING") else "off")
        P_("dump_to_grid_snapshot_valid", "on" if self.dp["snap"] is not None else "off")
        P_("manual_write_in_progress", "on" if self.manual_write_in_progress else "off")
        P_("manual_configuration_write_attempts_since_boot", self.manual_attempts)
        P_("free_power_ends_at", self.local_dt(self.fp["end_epoch"]).strftime("%Y-%m-%d %H:%M:%S") if self.fp_active else "Inactive")
        P_("dump_to_grid_ends_at", self.local_dt(self.dp["end_epoch"]).strftime("%Y-%m-%d %H:%M:%S") if self.dump_active else "Inactive")
        P_("dump_to_grid_active_export_power", self.dp["export_w"] if self.dump_active else None)
        P_("dump_to_grid_active_stop_soc", self.dp["stop_soc"] if self.dump_active else None)
        P_("dump_to_grid_commanded_battery_ceiling", min(self.dp["ceiling_w"], self.dp["export_w"] + max(0, self.house_w)) if self.dump_active else None)
        # the live register file as the inverter-configuration sensors the dashboards and the TOU editor read
        L = self.live
        P_("ecco_grid_charge_current", L.r230)
        P_("ecco_battery_grid_charge_enabled", "on" if (L.r232 & 1) else "off")
        P_("ecco_time_of_use_enabled", "on" if (L.r248 & 1) else "off")
        for i in range(6):
            n = i + 1
            P_(f"ecco_timezone{n}_time", _hhmm_text(L.times[i]))
            P_(f"ecco_timezone{n}_soc", L.target[i])
            P_(f"ecco_timezone{n}_power", L.power[i])
            P_(f"ecco_timezone{n}_charge", SLOT_SOURCE_NAMES[L.source[i] & 3])
            P_(f"ecco_timezone{n}_mode", self.slot_mode[i])
            P_(f"ecco_timezone{n}_raw_flags", L.source[i])
        P_("ecco_load_limit_exp_ess_non_ess", ("Allow Export", "Essentials", "Zero Export")[L.r244] if L.r244 in (0, 1, 2) else "Zero Export")
        n_loaded = sum(1 for x in self.stage_loaded if x)
        P_("tou_staging_auto_load", f"Loaded since boot - {n_loaded} of 6 TOU slots are in manual staging now" if self.stage_auto_state == 1
           else "Pending - staging not loaded since boot (attempt 1 of 10)")
        self.gentle_texts()

    # ------------------------------------------------------------------------------------------------------------------------------------
    # manual TOU configuration [CODE fw: the refusal order of apply_manual_slot_N, the VERIFIED OK text; ASSUMED staging semantics]
    # ------------------------------------------------------------------------------------------------------------------------------------
    def stage_publish(self) -> None:
        P_ = self.set
        for i in range(6):
            n = i + 1
            s = self.stage[i]
            P_(f"manual_slot_{n}_start_hhmm", s["start"])
            P_(f"manual_slot_{n}_end_hhmm", s["end"])
            P_(f"manual_slot_{n}_power", s["power"])
            P_(f"manual_slot_{n}_target_soc", s["soc"])
            P_(f"manual_slot_{n}_charge_source", s["src"])
            P_(f"manual_slot_{n}_mode", s["mode"])
        P_("manual_reg244_staged_load_export_mode", self.stage_reg244)
        P_("manual_stage_grid_charge_enabled", "on" if self.stage_grid_charge else "off")

    def manual_load(self, n: int | None) -> str:
        """Load current slot n (1..6) or all slots into manual staging."""
        idx = range(6) if n is None else [n - 1]
        for i in idx:
            self.stage[i] = self._stage_from_live(i)
            self.stage[i]["mode"] = self.slot_mode[i]
            self.stage_loaded[i] = True
        self.stage_grid_charge = bool(self.live.r232 & 1)
        self.stage_auto_state = 1
        return "loaded"

    def manual_apply_reject(self, n: int) -> str | None:
        if self.planned.state == S.PSS_OWED:
            return "REJECTED - a grid-charge source stopped by Gentle Charge is still owed (it is re-ticked first)"
        if self.lease is not None:
            return "REJECTED - Gentle Charge lease/recovery owns inverter register 230"
        if self.fp_active or self.dump_active or self.fp["snap"] is not None or self.dp["snap"] is not None:
            return "REJECTED - Free Power or Dump to Grid override/recovery owns TOU settings"
        if not self.bus_free:
            return "REJECTED - Modbus bus busy with another transaction; try again shortly"
        if not self.config_online:
            return "REJECTED - inverter configuration is offline"
        if self.rtc_correction:
            return "REJECTED - RTC correction currently active"
        if self.manual_write_in_progress:
            return "REJECTED - manual configuration write already active"
        if not self._arm("manual_configuration_write_enable"):
            return "REJECTED - arm Manual Configuration Write Enable first"
        if not self.stage_loaded[n - 1]:
            return f"REJECTED - load current Slot {n} values into staging first"
        if self.r1_editor_blocked():
            # [CODE fw apply_manual_slotN] the apply condition refuses under the R1 latch, a pending or UNCONFIRMED F4, an owed planned stop or an open recovery record (cfe3643, WS-01). Since round 2
            # (FW2, 419a49e) the refusal chain HAS a branch of its own for it (the owner is told why: finding HA-ISO-12 is CLOSED); before it ended at the default text.
            return self.MANUAL_BLOCKED_TEXT
        return None

    MANUAL_BLOCKED_TEXT = "REJECTED - recovery is open (latch, pending, owed stop); nothing written. Latched: Restore the saved profile; else wait"   # [CODE FW6-05 / VF-05] 119 characters (the editor keeps 120); true in the latch state AND in the owed-stop state (the FW5 sentence advised a restore that is refused when only a planned stop is owed)

    @staticmethod
    def manual_default_refusal(n: int) -> str:
        """[CODE fw apply_manual_slotN default branch] slot 1 says 'values failed safety validation', slots 2 to 6 say 'values or source/mode safety check failed'."""
        return "REJECTED - staged Slot 1 values failed safety validation" if n == 1 else f"REJECTED - staged Slot {n} values or source/mode safety check failed"

    def manual_apply(self, n: int) -> str:
        txt = self.manual_apply_reject(n)
        if txt:
            self.set("manual_configuration_last_result", txt)
            self._arm_off("manual_configuration_write_enable")
            return txt
        s = self.stage[n - 1]
        i = n - 1
        src = SLOT_SOURCE_NAMES.index(s["src"]) if s["src"] in SLOT_SOURCE_NAMES else 0
        ok_domain = (0 <= s["soc"] <= 100 and 0 <= s["power"] <= 8000 and 0 <= s["start"] <= 2359 and (s["start"] % 100) < 60
                     and 0 <= s["end"] <= 2359 and (s["end"] % 100) < 60 and s["start"] != s["end"])       # [CODE fw valid_hhmm(start) && valid_hhmm(end) && start != end]
        if not ok_domain:
            txt = self.manual_default_refusal(n)
            self.set("manual_configuration_last_result", txt)
            self._arm_off("manual_configuration_write_enable")
            return txt
        # round 2 (FW2, WS-02, owner direction 6): an apply that would start or raise grid charging on a slot that runs now (or starts within 5 minutes) passes the safe-release gate on trusted
        # import data (the guard r1_editor_hold, evaluated LAST in the apply condition, once per press); an allowed raise starts the 10 minute post-raise watch; otherwise it is refused and
        # NOTHING is written. An edit of a slot that does not run, a lowering and a change that leaves the charge as it is are free (they were free before too).
        grid_src = s["src"] in ("Grid", "Grid + Generator")
        # round 4 (FW4-03, FW4-10, FW4-11): the guard judges EVERY state of the apply's write order, both sides of the 300 s slot margin, register 230 of the cache only two polls after an ECCO write, and the staged
        # mode bits (a mode change on a slot that could be running is refused); the staged mode word is 0x04 General, 0x08 Backup, 0x10 Charge, else 0 [CODE the six apply scripts]
        # round 6 (FW6-04): and the staged Generator source bit (Generator or Grid + Generator) [CODE the six apply scripts]
        held, reason, raise_pending = self.editor_hold(i, s["start"], s["end"], s["power"], s["soc"], grid_src, bool(self.stage_grid_charge), MODE_BITS.get(s["mode"], 0),
                                                       1 if s["src"] in ("Generator", "Grid + Generator") else 0)
        if held:
            txt = self.editor_hold_text(reason)
            self.set("manual_configuration_last_result", txt)
            self._arm_off("manual_configuration_write_enable")
            return txt
        if raise_pending:
            G.watch_on_raise(self.watch, self.up_ms())                       # [CODE r1_editor_commit -> r1_legacy_raise_done] the 10 minute post-raise watch
        self.manual_attempts += 1                                            # [CODE id(manual_write_attempts)++ right after the admission]
        self.live.times[i], self.live.power[i], self.live.target[i] = s["start"], s["power"], s["soc"]
        self.live.times[(i + 1) % 6] = s["end"]                              # [CODE fw] the end of slot n is the start register of slot n + 1
        self.live.source[i] = (self.live.source[i] & ~3) | (src & 3)
        self.slot_mode[i] = s["mode"]
        self.note_write()
        self.manual_write_in_progress = True
        self.mw_t0 = self.clock()
        self.mw_slot = n
        self.set("manual_configuration_last_result", f"VERIFIED OK - manual Slot {n} settings match inverter readback")
        self._arm_off("manual_configuration_write_enable")
        return "APPLIED"

    def manual_tick(self) -> None:
        if self.manual_write_in_progress and self.clock() - self.mw_t0 >= 2:
            self.manual_write_in_progress = False
            self.poll_now()                                   # [CODE the post-write refresh: every apply script ends with poll_inverter_configuration] one more completed poll
