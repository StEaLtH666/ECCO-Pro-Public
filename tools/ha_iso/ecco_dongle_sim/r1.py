"""The R1 runtime of the simulated dongle: a Python port of the parts of firmware/include/ecco_r1_runtime.h that Home Assistant can observe,
driven by the repository's own pure models (urm_model, f4_model, safe_release_model, r1_small_model, fallback_profile_v2).

Labels used in comments:  [DOC x]  documented in the entity contract / R1_CONTRACT (x names it)   [CODE x]  computed by the model or header named x
                          [ASSUMED] a stand-in; never evidence of what the firmware does

What is ported (and where it is only an outline):
  * URM drive: the machine's actions (commit, F4 read/write, full read, write, terminate) are executed against a simulated register file, the way
    r1_next_io / r1_io_result do it. [CODE urm_model, f4_model]
  * triggers: dead-man, grid loss (60 s), protection-data response with the protective step-down, owner stop (SV-001), END AND KEEP. [CODE r1_tick]
  * re-activation readiness text (FW-031) and the recovery_execute actions with the firmware's refusal tokens (SV-002). [CODE r1_readiness_text, r1_recovery_execute]
  * publication of the recovery, F4, supervision, profile and counter entities. [CODE r1_publish]
  * the planned stop and the baseline re-tick are an OUTLINE: the owed mask, the timing record and the gate decision are the models', the write and
    verify sequencing is simplified. [ASSUMED sequencing]

Round 3 and 4 of the firmware lane (FW3 and FW4, merged in dev/v1-rc 1ac5070; ported by lane SIMPORT, 15 Dec 2026; every item names the header and function it follows):
  * FW3 [CODE ecco_r1_runtime.h r1_sync_plan / r1_sync_hold / r1_sync_hold_text / r1_note_inverter_clock]: the MANUAL clock sync is refused when the new time would make a Grid charge slot run
    that is not running now (the automatic corrector is not changed and is not modelled as a guarded route).
  * FW4-01 [CODE r1_readiness_text, r1_tick match_wait; urm_model hold_reclass]: readiness needs the live match; after an F4 run in a held episode the match is believed from the second poll after it.
  * FW4-02 [CODE r1_gate_core, r1_env, r1_fp_start_safe_a; safe_release raise_counts_discharge]: the fresh battery discharge is counted by every step that starts or resumes grid charging; a missing or stale
    reading holds the step.
  * FW4-03 / FW4-10 / FW4-11 [CODE r1_editor_plan_chain, r1_slot_view, r1_slot_model_mask, r1_editor_hold, r1_editor_hold_text, r1_slot_facts_apply]: the TOU editor guard judges every state of the write order,
    both sides of the 300 s slot margin, the union with the inverter's own clock view, register 230 of the cache only two polls after an ECCO write, and refuses a mode change on a live slot.
  * FW4-04 / FW4-05 [CODE r1_fp_start_safe_a, kFpReduceAllowanceW]: Free Power sizing by the larger of slot power and AC draw, a reduced grant keeps 1,000 W more room.
  * FW4-06 [CODE r1_tick watch_open / watch_blind, r1_gate_core, r1_start_in]: the post-raise watch is an obligation for the CT rules and the protection response; FROZEN applies to every raise admission.
  * FW4-07 [CODE r1_census_is_busy / r1_census_busy / r1_census_is_owed / r1_census_owed, the YAML script ecco_safety_census and ecco_restart_request]: the safety census (Safe To Flash, Flash Readiness, Restart).
  * FW4-08 / FW4-13 [CODE r1_durable_lost_only, r1_save_blocked, rt.unowned_floor]: DURABLE_LOST alone does not refuse Review and Save; an unowned protective floor of register 230 does.

Round 7 of the firmware lane (FW7, the part I review of dev/v1-rc e58d858, REVIEW_I_FIRMWARE.md):
  * FW7-03 [CODE r1_bt_next, r1_bt_result, r1_env, r1_times_equal]: the idle shortcut of the re-tick (the planned charge is not judged against the house load of this moment) needs the slot start times of the step's own fresh read
    (the baseline: read B) to be the ones the poll cache showed, and, for the recovery manager, the cache to show the saved profile's times; the simulator has no poll lag, so a test states a cache that is behind (cache_times).
  * FW7-04 [CODE r1_note_inverter_clock, r1_inverter_clock_fresh, r1_utc_offset_s]: a read of the inverter clock is a view only under the UTC offset of the dongle's clock it was taken under (a DST step: utc_offset_s).
  Not ported: FW7-01 and FW7-02 are branches of the Dump restore script, which the simulator does not run (see PORT_BASIS.json not_ported).

Round 8 of the firmware lane (FW8, the part J review of dev/v1-rc bb0a4f34, REVIEW_J_FIRMWARE.md):
  * FW8-01 [CODE r1_bt_next, r1_env, urm_gate_eval]: the battery's discharge is not counted for a re-tick of a tickable slot only on the slot times of the step's own fresh read (the baseline) or a cache that shows the saved profile's
    times (the recovery manager: UrmEnv.times_view_ok); with a cache that is behind (cache_times) the rule is the one of any other slot: the battery covering the house counts, the whole old test applies.
  Not ported: FW8-02 is a branch of the Dump restore script (the DEFERRED text for an original register 244 of 0), which the simulator does not run (see PORT_BASIS.json not_ported).

Supply limit, review fix of 21 Dec 2026:
  * [CODE r1_bound_record_ceiling, r1_env_live, r1_boot]: the recovery gate (urm_gate_eval) reads the ceiling from the HELD RECORD (urm.rec.latched_ceiling_w), whose domain check only has the compile-time hard envelope as its bound, so
    r1_env() first brings the held ceiling down to the ceiling in force now (min(record, effective_ceiling_w(the ceiling fact)); only an open record, only ever lowering, a held 0 reads as the 11,000 W default, the seal is renewed only
    if the record was sealed). The simulator has no durable record load at boot (the boot bound of the firmware is proven by the runtime harness).
"""
from __future__ import annotations

from dataclasses import replace

from ._models import CAP, F, G, K, P, S, U

SECS_UNKNOWN = 0xFFFFFFFF
SLOT_DUE_SOON_S = 300            # [CODE kSlotDueSoonS]
BATTERY_FRESH_MS = 20000         # [CODE kBatteryFreshMs, FW4-02] the battery output power reading a start counts is at most this old
READING_FRESH_MS = 90000         # [CODE kReadingFreshMs] the inverter clock reading the sync guard and the slot view use is at most this old
SYNC_CLOCK_AHEAD_MS = 5000       # [CODE kSyncClockAheadMs]
SYNC_DIFF_MAX_S = 43200          # [CODE kSyncDiffMaxS = kSlotViewDiffMaxS] an inverter clock offset beyond +-12 hours is not a clock reading
EDITOR_MODE_CHANGE = 127         # [CODE kEditorModeChange] the editor's own refusal reason: a mode change on a live slot (bit 7 of the coded reason = a refused STEP of the write order)
EDITOR_MODE_OUTSIDE = 126        # [CODE kEditorModeOutside, FW5-03] the editor's own refusal reason: a staged mode (General, Backup, Charge) outside the saved profile's domain
EDITOR_SOURCE_OUTSIDE = 125      # [CODE kEditorSourceOutside, FW6-04] the editor's own refusal reason: a staged Generator source (Generator, or Grid + Generator) that would INTRODUCE bit 1 of the source word: outside the saved profile's domain
FP_REDUCE_ALLOWANCE_W = 1000     # [CODE kFpReduceAllowanceW, FW4-04, FW5-05] EVERY Free Power grant keeps this much room above the 500 W margin (FW4: a reduced grant only)
CONFIG_POLL_S = 60               # [CODE interval 60s of poll_inverter_configuration] one completed configuration poll per minute (cfg_block_b_seq)
LINK_OK_WINDOW_S = 30            # [CODE kLinkOkWindowS] FW-075: the inverter link flag is ON while a Modbus answer is at most this old
SH_NONE, SH_TABLE_UNKNOWN, SH_CLOCK_UNKNOWN, SH_WOULD_RUN = 0, 1, 2, 3     # [CODE enum SyncHold]
MODE_BITS = {"General": 0x04, "Backup": 0x08, "Charge": 0x10}            # [CODE the six apply scripts: staged mode -> bits 2..4 of the source word]
PROTECTIVE_FLOOR_A = 120         # [CODE R1Facts::protective_floor_a default]
STEPDOWN_TRIES = 6               # [CODE kStepDownTries]
STEPDOWN_GAP_MS = 2000           # [CODE kStepDownGapMs]
WATCH_YIELD_BREACH_S = 90        # [CODE kWatchYieldBreachS, cfe3643: WS-03 / F-10]
TARGET_STOP_DEBOUNCE_S = 20      # [CODE kTargetStopDebounceS]
END_KEEP_WINDOW_MS = 600000      # [CODE kEndKeepWindowMs]
FP_REDUCE_FLOOR_W = 1000         # [CODE kFpReduceFloorW, round 2 / FW2: a usefulness limit, NOT a safety limit]
FP_REDUCE_STEP_W = 100           # [CODE kFpReduceStepW]
NATIVE_CHARGE_MIN_W = 300        # [CODE kNativeChargeMinW, round 2 / HA-05]
NATIVE_PV_MAX_W = 100            # [CODE kNativePvMaxW]
START_FLOOR_DEFAULT_A = 120      # [CODE kStartFloorDefaultA = ecco_gentle::kFloorDefaultA]
START_FLOOR_HARD_A = 5           # [CODE kStartFloorHardA = ecco_gentle::kHardFloorA]
KUNKNOWN = None

RR = {n: i for i, n in enumerate(K.RECOVERY_REASON)}
RE = {n: i for i, n in enumerate(K.RECOVERY_RESULT)}
RS = P.RS
PS = P.PS
F4R = F.F4R
EX_OK, EX_UNKNOWN_ACTION, EX_BAD_CONFIRMATION, EX_NEEDS_ARM, EX_BAD_TARGET, EX_REFUSED = range(6)
EX_RC = {EX_OK: "NONE", EX_UNKNOWN_ACTION: "UNKNOWN_ACTION", EX_BAD_CONFIRMATION: "BAD_CONFIRMATION", EX_NEEDS_ARM: "NEEDS_ARM", EX_BAD_TARGET: "BAD_TARGET",
         EX_REFUSED: "URM_REFUSED"}
URF_NAME = {U.URF_OK: "OK", U.URF_NOT_TERMINAL: "NOT_TERMINAL", U.URF_NO_PROFILE: "NO_PROFILE", U.URF_NOT_READY: "NOT_READY", U.URF_NO_ATTEST: "NO_ATTEST",
            U.URF_F4_PENDING: "F4_PENDING", U.URF_DURABLE_LOST: "DURABLE_LOST"}
PROFILE_STATE_NAME = {U.PC_NOT_CAPTURED: "NOT_CAPTURED", U.PC_VALID: "VALID", U.PC_INVALIDATED: "INVALIDATED", U.PC_CORRUPT: "CORRUPT",
                      U.PC_CORRUPT_DOMAIN: "CORRUPT_DOMAIN", U.PC_UNREADABLE: "UNREADABLE"}

# the 31-word order of the V1 capture (registers 244, 256..261, 268..273, 274..279, 232, 243, 248, 250..255, 230, 245, 247)
_REG_BLOCKS = ("244", "256-261", "268-273", "274-279", "232", "243", "248", "250-255", "230", "245", "247")


def _hex(v: int, digits: int) -> str:
    return f"{v & ((1 << (4 * digits)) - 1):0{digits}X}"


def fp_start_w(watts) -> int:
    """[CODE r1_fp_start_w, F-01 / WS-04] the requested power in whole watts; NaN, negative or above 65,000 W reads as 0 (= refused)."""
    try:
        w = float(watts)
    except (TypeError, ValueError):
        return 0
    if w != w or w < 0.0 or w > 65000.0:
        return 0
    return int(w + 0.5)


def fp_start_amps(watts, volts) -> int:
    """[CODE r1_fp_start_amps] the current the legacy START writes at most: requested watts / battery volts rounded, at least 1 A, never above 185 A; 185 A (the worst case) when the voltage is not usable."""
    try:
        w, v = float(watts), float(volts)
    except (TypeError, ValueError):
        return 185
    if w != w or v != v or not v > 0.0 or w < 0.0:
        return 185
    a = int(w / v + 0.5)
    return 1 if a < 1 else (185 if a > 185 else a)


class R1Mixin:
    """Mixed into the Dongle (model.py). Needs from the host class: clock(), up_ms(), epoch(), values plumbing set(), the Gentle lease (self.lease,
    self.original_a), the scenario flags (house, grid, ct), and the legacy leases (self.legacy_open())."""

    # ------------------------------------------------------------------------------------------------------------------------------------
    # state
    # ------------------------------------------------------------------------------------------------------------------------------------
    def r1_reset(self) -> None:
        self.urm = U.UrmMachine()
        self.urm.mode = U.MODE_PROTECT_ONLY            # [DOC FW-030] factory default PROTECT_ONLY
        # the simulated inverter registers the runtime reads and writes (UrmLive): [DOC registry/tou_defaults.yaml for the targets; the rest ASSUMED]
        self.live = U.UrmLive(r230=185, r232=1, r243=0, r244=2, r248=1, power=[8000] * 6, target=[100, 5, 5, 5, 5, 5], source=[1, 0, 0, 0, 0, 0],
                              times=[30, 530, 1000, 1500, 1900, 2300])
        self.profile: "P.FallbackProfileV2 | None" = None
        self.profile_cls = U.PC_NOT_CAPTURED
        self.profile_gen_hw = 0
        self.profile_live_match_override: "bool | None" = None
        self.ct = G.CtTrust()
        self.ct_mode = "normal"                      # normal | stale | frozen | implausible | unknown : how the CT samples are produced
        self.ct_state = 0
        self.ct_fresh = False
        self.import_trusted = False
        self.prot = G.ProtectionState()
        self.prot_out = G.ProtectionOut()
        self.watch = G.PostRaiseWatch()
        self.seen_raises = 0
        self.sd = {"wanted": False, "done": False, "tries": 0, "phase": 0, "last_ms": 0, "have_last": False, "at_floor": False}
        self.breach_on = False                       # [CODE R1Runtime::breach_on / breach_since_ms, F-10 / WS-03]
        self.breach_since_ms = 0
        self.ev_seq = 0
        self.last_event_text = ""
        self.ack_text = ""
        self.f4_prev_phase = F.F4P_IDLE
        self.f4_prev_state = F.F4_NONE
        self.f4_last_reason = 0
        self.f4_last_slots = 0
        self.f4_last_epoch = 0
        self.planned = S.PlannedStopRecordV1()
        self.planned_since_ms = 0
        self.grid_loss = {"tracking": False, "since_ms": 0, "fired": False}
        self.unexplained_at_episode = 0
        self.end_keep = {"pending": False, "ms": 0, "exempt": False, "exempt_ms": 0}
        self.recovery_ring: list = []
        self.ready_now = False
        self.arm_on = False
        self.arm_since_ms = 0
        self.bus_free = True
        self.fault = {"f4_write_fail": False, "f4_read_fail": False, "read_fail": False, "write_fail": False, "commit_fail": False}
        self.counters = dict(f4_runs=0, f4_unconf=0, gate_allowed=0, gate_held=0, start_inhibits=0, unexplained=0, protection_untrusted=0)
        self.tickable_mask = 0
        self.secs_to_slot_end = SECS_UNKNOWN
        self.slot_end_epoch = 0
        self.grid_slot_target = -1
        self.target_seen_ms = None
        self.target_stop_done = False
        self.gate_decision = 0
        self.gate_reason = 0
        self.step_text_cache = ""
        self.fp_granted_w = 0                        # [CODE R1Runtime::fp_granted_w, round 2] the power the last Free Power START check granted (0 = refused or none)
        self.fp_requested_w = 0                      # [CODE R1Runtime::fp_requested_w] ... and the power the owner had asked for (granted below requested = REDUCED)
        # round 3 and 4 (FW3, FW4): the state of the runtime that the new behaviours need
        self.ct_fresh_raise = False                  # [CODE ct_fresh_for_raise(rt.ct, now, true), FW4-06] FW-070 with the FROZEN rule for ANY raise admission, with or without an open charge
        self.watch_blind = False                     # [CODE R1Runtime::watch_blind, FW4-06]
        self.match_wait = False                      # [CODE R1Runtime::match_wait / match_wait_seq / seen_reclass, FW4-01]
        self.match_wait_seq = 0
        self.seen_reclass = 0
        self.unowned_floor = False                   # [CODE R1Runtime::unowned_floor, FW4-13]
        self.poll_seq = 0                            # [CODE cfg_block_b_seq] completed configuration polls ([ASSUMED] one per CONFIG_POLL_S while the configuration is online)
        self.poll_t = self.clock()
        self.poll_seq_seen = 0                       # [CODE R1Runtime::poll_seq_seen, cache_dirty, dirty_poll_seq, FW4-10]
        self.cache_dirty = False
        self.dirty_poll_seq = 0
        self.batt_ring: "list[tuple[int, int]]" = []     # [CODE R1Runtime::batt, FW5-07] (uptime ms, discharge W) of the last 32 ticks with a known battery reading
        self.inv_clock = {"have": False, "ms": 0, "diff_s": 0, "off_s": 0}   # [CODE R1Runtime::inv_clock_have / inv_clock_ms / inv_clock_diff_s / inv_clock_off_s, FW3, FW7-04] the last VALID read of the inverter clock and the UTC offset it was taken under
        self.utc_offset_s = 0                        # [CODE R1Facts::utc_offset_s, FW7-04] the dongle's UTC offset NOW (its local time of day minus the UTC one, seconds: 0 in winter, 3600 in British summer time); a scenario or test steps it like a DST step
        self.cache_times = None                      # [CODE R1Facts::slot_time, FW7-03] the six slot start times of the poll cache the tickable mask is derived from; None = the register image (the simulator has no poll lag: a test sets it to show a cache that is behind the inverter)
        self.sync = {"held": False, "reason": SH_NONE, "slots": 0}   # [CODE R1Runtime::sync_held / sync_reason / sync_slots, FW3]
        self.editor = {"held": False, "reason": 0, "prefix": False, "raise_pending": False}   # [CODE R1Runtime::editor_held / editor_reason / editor_prefix / editor_raise_pending]

    # -- the simulated register file ---------------------------------------------------------------------------------------------------
    def reg_write(self, reg: int, value: int) -> None:
        L = self.live
        self.note_write()                              # [CODE r1_begin, FW4-10] every write the runtime itself makes reports it: register 230 of the poll cache is not believed until two polls later
        if reg == 230:
            L.r230 = value
        elif reg == 232:
            L.r232 = value
        elif reg == 243:
            L.r243 = value
        elif reg == 244:
            L.r244 = value
        elif reg == 248:
            L.r248 = value
        elif 250 <= reg <= 255:
            L.times[reg - 250] = value
        elif 256 <= reg <= 261:
            L.power[reg - 256] = value
        elif 268 <= reg <= 273:
            L.target[reg - 268] = value
        elif 274 <= reg <= 279:
            L.source[reg - 274] = value

    def reg_read(self, reg: int) -> int:
        L = self.live
        if reg == 230:
            return L.r230
        if reg == 232:
            return L.r232
        if reg == 243:
            return L.r243
        if reg == 244:
            return L.r244
        if reg == 248:
            return L.r248
        if 250 <= reg <= 255:
            return L.times[reg - 250]
        if 256 <= reg <= 261:
            return L.power[reg - 256]
        if 268 <= reg <= 273:
            return L.target[reg - 268]
        if 274 <= reg <= 279:
            return L.source[reg - 274]
        return 0

    @property
    def regs(self) -> dict:                           # the source words 274..279 as a read-only view (older tests and tools)
        return {274 + i: w for i, w in enumerate(self.live.source)}

    @property
    def reg230(self) -> int:
        return self.live.r230

    @reg230.setter
    def reg230(self, v: int) -> None:
        self.live.r230 = int(v)

    @property
    def f4(self):
        return self.urm.f4

    @property
    def f4_write_fail(self) -> bool:
        return self.fault["f4_write_fail"]

    @f4_write_fail.setter
    def f4_write_fail(self, v: bool) -> None:
        self.fault["f4_write_fail"] = bool(v)

    @property
    def recovery_event_seq(self) -> int:
        return self.urm.rec.event_seq

    @property
    def recovery_required(self) -> bool:
        return U.urm_latch(self.urm) or self.urm.rec.state != RS["CLEAR"]

    # -- profile ---------------------------------------------------------------------------------------------------------------------------
    def capture_profile(self, generation: int) -> "P.FallbackProfileV2":
        """[DOC SV-006] the profile is exactly the registers the owner reviewed (no default, no interpretation)."""
        L = self.live
        p = P.FallbackProfileV2(magic=P.PROFILE_V2_MAGIC, schema=P.PROFILE_V2_SCHEMA, size=P.PROFILE_V2_SIZE, generation=generation,
                                captured_epoch=self.epoch() if self.clock_trusted else 0, flags=0, reg244=L.r244, reg256_261=list(L.power), reg268_273=list(L.target),
                                reg274_279=list(L.source), reg232=L.r232, reg243=L.r243, reg248=L.r248, reg250_255=list(L.times), reg230=L.r230)
        return P.seal_profile_v2(p)

    def set_profile(self, p: "P.FallbackProfileV2 | None", cls: int | None = None) -> None:
        self.profile = p
        if p is None:
            self.profile_cls = U.PC_NOT_CAPTURED if cls is None else cls
        else:
            self.profile_cls = cls if cls is not None else P.classify_profile_v2(P.LOAD_OK, p)
            self.profile_gen_hw = max(self.profile_gen_hw, p.generation)

    def profile_valid(self) -> bool:
        return self.profile_cls == U.PC_VALID and self.profile is not None

    def live_words(self) -> list:
        L = self.live
        return [L.r244] + list(L.power) + list(L.target) + list(L.source) + [L.r232, L.r243, L.r248] + list(L.times) + [L.r230, 0, 0]

    def profile_words(self, p: "P.FallbackProfileV2") -> list:
        return [p.reg244] + list(p.reg256_261) + list(p.reg268_273) + list(p.reg274_279) + [p.reg232, p.reg243, p.reg248] + list(p.reg250_255) + [p.reg230, p.reg245, p.reg247]

    def live_match_name(self) -> str:
        """[CODE fallback_capture.live_match rules, same order] NO_PROFILE, PAUSED (a lease owns the registers), UNKNOWN (cache not trusted), OUT_OF_DOMAIN, EXPORT, CONTEXT, DRIFT, MATCH."""
        if not self.profile_valid():
            return "NO_PROFILE"
        if self.profile_live_match_override is not None:
            return "MATCH" if self.profile_live_match_override else "DRIFT"
        if self.legacy_open():
            return "PAUSED"
        if not self.telemetry_online or not self.config_online:
            return "UNKNOWN"
        lw, sw = self.live_words(), self.profile_words(self.profile)
        if CAP is not None:
            dx, cx, ox = CAP.e1_delta_mask(lw, sw), CAP.ctx_mismatch_mask(lw, sw), CAP.out_of_domain_mask(lw)
        else:  # pragma: no cover - the capture model is part of the registry
            dx = sum(1 << k for k in range(19) if lw[k] != sw[k])
            cx = ox = 0
        if ox != 0:
            return "OUT_OF_DOMAIN"
        if (dx & 1) != 0 and lw[0] == 0:
            return "EXPORT"
        if cx != 0:
            return "CONTEXT"
        if dx != 0:
            return "DRIFT"
        return "MATCH"

    def live_match_ok(self) -> bool:
        return self.live_match_name() == "MATCH"

    def live_match_text(self) -> str:
        """B10 [CODE fallback_capture.b10_text]: m=..;dx=..;cx=..;ox=..;ix=..;eh=..;obl=..;ca=..;elig=..;ew=.."""
        name = self.live_match_name()
        lw = self.live_words()
        sw = self.profile_words(self.profile) if self.profile_valid() else lw
        if CAP is None:  # pragma: no cover
            return f"m={name}"
        compared = name in ("MATCH", "DRIFT", "CONTEXT", "EXPORT", "OUT_OF_DOMAIN")
        r = CAP.LiveMatchResult()
        r.m = CAP._LM_NAMES.index(name) if name in CAP._LM_NAMES else CAP.LM_UNKNOWN
        r.ca = CAP.CQ_FRESH if (self.telemetry_online and self.config_online) else CAP.CQ_STALE
        r.compared = compared
        if compared:
            r.dx, r.cx, r.ox, r.ix = CAP.e1_delta_mask(lw, sw), CAP.ctx_mismatch_mask(lw, sw), CAP.out_of_domain_mask(lw), CAP.info_mismatch_mask(lw, sw)
        r.eh = CAP.EH_YES if (self.live.r244 == 0) else CAP.EH_NO
        r.obl_valid = True
        clear = CAP.SlotClass(kind=CAP.OBL_CLEAR_PROVEN, basis=CAP.BASIS_MARKER_CLEAR)
        r.fp = r.dump = r.r244 = clear
        r.bus = CAP.SlotClass(kind=CAP.OBL_CLEAR_PROVEN, basis=CAP.BASIS_BUS_IDLE)
        if self.fp_active:
            r.fp = CAP.SlotClass(kind=CAP.OBL_ACTIVE, basis=CAP.BASIS_NONE)
        if self.dump_active:
            r.dump = CAP.SlotClass(kind=CAP.OBL_ACTIVE, basis=CAP.BASIS_NONE)
        r.elig = CAP.ELIG_OK if (name == "MATCH" and self.profile_valid()) else CAP.ELIG_UNK
        try:
            return str(CAP.b10_text(r))
        except Exception:  # noqa: BLE001
            return f"m={name}"

    def profile_slots_text(self) -> str:
        p = self.profile
        if not self.profile_valid():
            return "v=NONE;g=-;244=-;1=-;2=-;3=-;4=-;5=-;6=-;dx=-;b=-"
        slots = ";".join(f"{n}={p.reg250_255[n - 1]:04d}/{p.reg256_261[n - 1]}/{p.reg268_273[n - 1]}/{p.reg274_279[n - 1]}" for n in range(1, 7))
        return f"v=SAVED;g={p.generation};244={p.reg244};{slots};dx=-;b={_hex(p.binding >> 32, 8)}"

    def profile_context_text(self) -> str:
        p = self.profile
        if not self.profile_valid():
            return "v=NONE;232=-;243=-;248=-;ring=-;230=-;245=-;247=-;dc=-;di=-;b=-"
        return (f"v=SAVED;232={_hex(p.reg232, 4)};243={p.reg243};248={_hex(p.reg248, 4)};ring=OK;230={p.reg230};245={p.reg245};247={_hex(p.reg247, 4)};dc=-;di=-;"
                f"b={_hex(p.binding >> 32, 8)}")

    def profile_summary_text(self) -> str:
        p = self.profile
        if not self.profile_valid():
            return "g=-;id=-;at=-;ld=ABS;df=-;w=ABS;hw=-;op=-;why=-;werr=-;us=-"
        return (f"g={p.generation};id={_hex(p.binding, 16)};at={p.captured_epoch};ld=OK;df=-;w=OK;hw={self.profile_gen_hw};op=SAVE;why=-;werr=-;us=-")

    # ------------------------------------------------------------------------------------------------------------------------------------
    # facts
    # ------------------------------------------------------------------------------------------------------------------------------------
    def feature_mask(self) -> int:
        m = 0
        if self.lease is not None:
            m |= K.kFeatureGentle
        if self.fp_active:
            m |= K.kFeatureFreePower
        if self.dump_active:
            m |= K.kFeatureDump
        return m & 0x1F

    def r1_obligation_for_urm(self) -> bool:
        return self.lease is not None or self.fp_active or self.dump_active or self.planned.state == S.PSS_OWED

    def r1_record_open(self) -> bool:
        return self.urm.rec.state != RS["CLEAR"] or self.urm.durable_lost

    def r1_obligation_any(self) -> bool:
        return self.r1_obligation_for_urm() or self.r1_record_open()

    def latched_ceiling_w(self) -> int:
        """The latched-ceiling FACT the glue hands the runtime (ecco_r1::ceiling_fact_w): the ceiling in force while a lease is open (min(latch or the 11,000 W default, the live cap)); nothing open: 0 (= the default)
        unless the live cap is below the default (then the cap)."""
        return K.ceiling_fact_w(bool(self.lease), self.lease["ceiling_w"] if self.lease else 0, self.supply_cap_w)

    def slot_facts(self) -> None:
        """[CODE r1_slot_facts_apply] tickable_mask, secs_to_slot_end, slot_end_epoch, grid_slot_target from the live TOU table and the local time."""
        self.tickable_mask = 0
        self.secs_to_slot_end = SECS_UNKNOWN
        self.slot_end_epoch = 0
        self.grid_slot_target = -1
        if not self.clock_trusted:
            return
        minute_of_day, second = self.local_minute_second()
        start = []
        for i in range(K.kSlotCount):
            t = self.slot_times_cache()[i]
            hh, mm = t // 100, t % 100
            if hh > 23 or mm > 59:
                return
            start.append(hh * 60 + mm)
        any_runs = False
        for i in range(K.kSlotCount):
            s, e = start[i], start[(i + 1) % K.kSlotCount]
            inside = (s <= minute_of_day < e) if e > s else ((minute_of_day >= s or minute_of_day < e) if e < s else False)
            if inside:
                any_runs = True
                until_end_min = (e - minute_of_day + 1440) % 1440
                if (self.live.source[i] & 3) != 0 and self.secs_to_slot_end == SECS_UNKNOWN:
                    self.secs_to_slot_end = until_end_min * 60 - second
                    self.slot_end_epoch = self.epoch() + self.secs_to_slot_end
                if (self.live.source[i] & 1) != 0 and self.grid_slot_target < 0:
                    self.grid_slot_target = self.live.target[i]
            else:
                until_start_min = (s - minute_of_day + 1440) % 1440
                if until_start_min == 0:
                    until_start_min = 1440
                if until_start_min * 60 - second > SLOT_DUE_SOON_S:
                    self.tickable_mask |= 1 << i
                # [CODE r1_slot_facts_apply, FW4-10] a slot that ENDED within the margin may still run on a lagging inverter clock: it is not re-ticked yet
                secs_since_end = ((minute_of_day * 60 + second - e * 60) % 86400 + 86400) % 86400
                if e != s and secs_since_end <= SLOT_DUE_SOON_S:
                    self.tickable_mask &= ~(1 << i)
        if not any_runs:      # [CODE FW4-10] six equal start times cover nothing: the table is not believed
            self.tickable_mask = 0
            self.secs_to_slot_end = SECS_UNKNOWN
            self.slot_end_epoch = 0
            self.grid_slot_target = -1
            return
        # [CODE r1_slot_facts_apply, FW5-13] the slots that the inverter's OWN time of day says run, start within the margin or ended within it are not tickable either (the inverter clock was read at most 90 s ago)
        if self.inverter_clock_fresh() and -SYNC_DIFF_MAX_S <= self.inv_clock["diff_s"] <= SYNC_DIFF_MAX_S:
            t_inv = ((minute_of_day * 60 + second + self.inv_clock["diff_s"]) % 86400 + 86400) % 86400
            self.tickable_mask &= ~self.slot_view(start, t_inv, SLOT_DUE_SOON_S)[0] & 0x3F

    def slot_times_cache(self) -> "list[int]":
        """[CODE R1Facts::slot_time, FW7-03] the slot start times the tickable mask is derived from: the poll cache (up to 90 s old in the firmware), here the register image unless a test states another cache."""
        return list(self.cache_times) if self.cache_times is not None else list(self.live.times)

    def profile_grid_mask(self) -> int:
        if not self.profile_valid():
            return 0
        m = 0
        for i in range(K.kSlotCount):
            if self.profile.reg274_279[i] & 1:
                m |= 1 << i
        return m

    def r1_bound_record_ceiling(self) -> None:
        """[CODE r1_bound_record_ceiling] min(held ceiling of the open recovery record, the ceiling in force now): the recovery gate reads the record, not the facts. Only an open record, only ever lowering; a held 0 is the
        11,000 W default; the seal is renewed only if the record was sealed before (a record that is mid-transition keeps its state)."""
        rec = self.urm.rec
        if rec.state == RS["CLEAR"]:
            return
        bound = K.effective_ceiling_w(self.latched_ceiling_w())
        held = K.kImportCeilingDefaultW if rec.latched_ceiling_w == 0 else rec.latched_ceiling_w
        if held <= bound:
            return
        sealed = rec.binding == P.recovery_v2_binding(rec)
        low = replace(rec, latched_ceiling_w=bound)
        self.urm.rec = P.seal_recovery_v2(low) if sealed else low

    def r1_env(self) -> "U.UrmEnv":
        self.r1_bound_record_ceiling()   # [CODE r1_env_live] every gate evaluation goes through an environment built here
        e = U.UrmEnv(now_ms=self.up_ms(), bus_free=self.bus_free, obligation_open=self.r1_obligation_for_urm(), profile_class=self.profile_cls,
                     profile=self.profile if self.profile is not None else P.FallbackProfileV2(), ct_fresh=self.ct_fresh_raise, ownership_ok=True,
                     import_latest_w=self.latest_w, import_mean30_w=self.mean30_w, tickable_mask=self.tickable_mask, secs_to_slot_end=self.secs_to_slot_end,
                     epoch=self.epoch() if self.clock_trusted else 0, feature_mask=self.feature_mask(), ceiling_latched_w=self.latched_ceiling_w(),
                     ready=self.ready_now, attest=self.arm_on)
        # [CODE r1_env, F-13] the grid state is known and the grid is NOT connected (islanded): no restore raise, no restore read. A source whose urm_model has no such field ignores it.
        e.grid_lost = bool(self.telemetry_online and not self.grid_connected)
        # [CODE r1_env, FW4-02 / FW4-06] ct_fresh is FW-070 WITH the FROZEN rule for any raise of the recovery manager (above); the battery discharge that stops when a restore step starts or resumes charging
        # is import afterwards (the model's UrmEnv defaults say "known, none", the firmware's facts say "not known" until a fresh reading arrives)
        e.batt_ok = self.batt_ok()
        e.batt_discharge_w = self.batt_discharge_est()          # [CODE FW5-07] the larger of the latest sample and the 30 s mean
        # [CODE r1_env, FW6-01, FW7-03] the inverter's own clock was read at most 90 s ago: the tickable mask is then proven on both clocks; and the poll cache shows the saved profile's slot times (a restore step is planned only after
        # urm_ctx_equal, so the times of the step's fresh read ARE the profile's: the mask came from the cache). The model's default says "known"
        e.clock_view_ok = bool(self.inverter_clock_fresh() and self.profile_valid() and list(self.profile.reg250_255) == self.slot_times_cache())
        # [CODE r1_env, FW8-01] the same slot-times condition on its own (the inverter clock is not part of it): the battery's discharge of a tickable slot is not counted only while the cache shows the saved profile's times
        e.times_view_ok = bool(self.profile_valid() and list(self.profile.reg250_255) == self.slot_times_cache())
        return e

    # -- the battery output power reading and the gate input [CODE r1_gate_core, r1_env, r1_fp_start_safe_a; FW4-02 / FW4-06] ------------------------------------------------------
    def battery_output_w(self) -> int:
        """[ASSUMED physics] the battery output power in watts, positive = discharge: the Dump export, the islanded house load and the part of the house load the battery covers (batt_cover_w)."""
        return int(self.dump_w - self.charge_w + (max(0, self.house_w - self.pv_w) if not self.grid_connected else 0) + self.battery_cover_w())

    def battery_cover_w(self) -> int:
        """[ASSUMED physics] the house load the battery covers while no grid charge runs (the evening case of FW4-02: the CT reads about 0 while the battery supplies the house). It stops when a charge starts."""
        if self.charge_w or not self.grid_connected:
            return 0
        return int(max(0, min(self.batt_cover_w, self.house_w - self.pv_w - self.dump_w)))

    def batt_ok(self) -> bool:
        """[CODE f.batt_ok = r1_battery_fresh(ms, dump_bp_last_ms) && has_state && !isnan] the battery output power reading is valid and at most 20 s old. [ASSUMED mechanism] fresh while the telemetry is online
        and the reading is not simulated as stale or unknown (batt_mode)."""
        return bool(self.telemetry_online and self.batt_mode == "normal")

    def batt_discharge_w(self) -> int:
        """[CODE f.batt_discharge_w] the output power above zero, at most 30,000 W; 0 while the battery charges or idles or the reading is not known."""
        if not self.batt_ok():
            return 0
        return int(min(max(0, self.battery_output_w()), 30000))

    def batt_sample(self, now_ms: int) -> None:
        """[CODE r1_batt_sample, FW5-07] one sample per tick, only while the reading is known (valid, fresh, not frozen); 32 entries of history."""
        self.batt_ring.append((now_ms, max(0, self.batt_discharge_w())))
        del self.batt_ring[:-32]

    def batt_discharge_est(self) -> int:
        """[CODE r1_batt_discharge_est, FW5-07] the discharge a step that starts or resumes grid charging counts: the LARGER of the latest sample and the mean of the samples of the last 30 s (rounded to the nearest watt)."""
        now = self.up_ms()
        young = [w for (ms, w) in self.batt_ring if K.elapsed_ms(now, ms) <= 30000]
        if not young:
            return self.batt_discharge_w()
        return max(self.batt_discharge_w(), (sum(young) + len(young) // 2) // len(young))

    def gate_in(self, **kw) -> "G.GateIn":
        """[CODE r1_gate_core] every gate decision of the runtime: FW-070 with the FROZEN rule (ct_fresh_raise) for EVERY raise admission, and for the kinds that START or RESUME grid charging (or raise a discharge floor)
        the fresh battery discharge is added to the mean AND the latest sample; a missing or stale battery reading holds the step (ct_fresh false). Lowering and stopping are never asked here."""
        g = G.GateIn(**kw)
        g.ct_fresh = self.ct_fresh_raise
        # [CODE gate_with_battery, FW5-09] by the kind (FW4), never for a re-tick of a slot that is not running (FW5-01), always for the Dump end (FW5-06): ONE composition shared with the URM
        return G.gate_with_battery(g, self.batt_ok(), self.batt_discharge_est())

    def note_write(self) -> None:
        """[CODE r1_note_write, FW4-10] an ECCO write was made: register 230 of the poll cache is not believed until two polls completed after it."""
        self.cache_dirty = True
        self.dirty_poll_seq = self.poll_seq_seen

    def reg230_cache_ok(self) -> bool:
        """[CODE r1_reg230_cache_ok]"""
        return not self.cache_dirty

    # -- the states in which the firmware refuses the TOU editor, register 244 and the profile Save [CODE r1_editor_blocked / r1_save_blocked, WS-01, F-08, RN-03] ----------------------
    def r1_editor_blocked(self) -> bool:
        """the recovery latch (an open episode, a lost store, the RAM latch), an F4 run pending or UNCONFIRMED, an owed planned stop, an open recovery record."""
        return U.urm_latch(self.urm) or F.f4_pending(self.urm.f4) or self.planned.state == S.PSS_OWED or self.r1_record_open()

    def r1_durable_lost_only(self) -> bool:
        """[CODE r1_durable_lost_only, FW4-08] a DURABLE_LOST latch ALONE: the store could not be read at boot, nothing is leased, nothing is owed, no F4 run belongs to it, the lost-store record is the only open thing."""
        m = self.urm
        return bool(m.durable_lost and m.stage == U.UST_HOLD and m.rec.result == RE["DURABLE_LOST"] and not self.r1_obligation_for_urm() and not F.f4_pending(m.f4) and not m.f4_asked)

    def r1_save_blocked(self) -> bool:
        """[CODE r1_save_blocked, FW4-08 / FW4-13] the editor's states and ANY open lease (Gentle, Free Power, Dump): a Save then would store a lease value or the protective state. Round 4: while the protective
        step-down of register 230 stands with no lease that owns it the live current is ECCO's own floor and a Save would store it; a DURABLE_LOST latch ALONE does not refuse the Save that is meant to clear it
        (contract 4.5, F-14), every other term of the refusal still holds and the editor stays blocked under DURABLE_LOST."""
        if self.unowned_floor:
            return True
        if self.r1_durable_lost_only():
            return False
        return self.r1_editor_blocked() or self.lease is not None or self.fp_active or self.dump_active

    def gentle_locked(self) -> bool:
        """[ASSUMED] the Gentle engine takes a decision (no operator lockout, a readable lease record): the simulator has no lockout state, so the lease always governs register 230."""
        return False

    # ------------------------------------------------------------------------------------------------------------------------------------
    # events, triggers
    # ------------------------------------------------------------------------------------------------------------------------------------
    def r1_event(self, kind: str, reason: str, result: str, detail: str) -> None:
        self.ev_seq += 1
        self.last_event_text = S.event_line(self.ev_seq, self.up_ms() // 1000, kind, reason, result, detail, 200)

    def r1_trigger(self, f4_reason: str, recovery_reason: str) -> None:
        """[CODE r1_trigger] every emergency path goes through here; idempotent while an episode is open."""
        was_idle = self.urm.stage == U.UST_IDLE
        U.urm_trigger(self.urm, F4R[f4_reason], RR[recovery_reason], self.r1_env())
        if was_idle and self.urm.stage != U.UST_IDLE:
            self.unexplained_at_episode = self.urm.rec.unexplained_changes
            self.r1_event("TRIGGER", f4_reason, "STARTED", recovery_reason)

    def r1_stop_grid_charging(self, reason: str) -> tuple:
        """[CODE r1_stop_grid_charging, DOC SV-001] OWNER_STOP, HA_HAZARD and RUNNER_HAZARD stand; anything else is HA_HAZARD."""
        f4r, rr, mapped = "HA_HAZARD", "HA_HAZARD", False
        if reason == "OWNER_STOP":
            f4r, rr = "OWNER_STOP", "OWNER_STOP"
        elif reason == "RUNNER_HAZARD":
            f4r, rr = "RUNNER_HAZARD", "HA_HAZARD"
        elif reason != "HA_HAZARD":
            mapped = True
        self.r1_trigger(f4r, rr)
        return f4r, mapped

    def r1_planned_stop(self, reason: str) -> None:
        """[CODE r1_planned_stop] a PLANNED stop: no latch, no episode; the same F4 run with a planned reason."""
        r = F4R[reason]
        if not K.f4_reason_planned(r):
            return
        self.planned_slot_end_epoch = self.slot_end_epoch
        F.f4_trigger(self.urm.f4, r, self.up_ms())

    def r1_end_keep_stopped(self) -> None:
        """[CODE r1_end_keep_stopped, DOC FW-007] F4 first with the owner's reason OWNER_END_KEEP (the recovery latch is set); the lease ends once F4 is VERIFIED."""
        self.end_keep.update(pending=True, ms=self.up_ms(), exempt=False)
        self.r1_event("OWNER", "END_KEEP", "REQUESTED", "F4 first, then the lease ends")
        self.r1_trigger("OWNER_END_KEEP", "OWNER_END_KEEP")

    def r1_end_keep_due(self) -> bool:
        ek = self.end_keep
        if not ek["pending"]:
            return False
        now = self.up_ms()
        if K.elapsed_ms(now, ek["ms"]) > END_KEEP_WINDOW_MS:
            ek["pending"] = False
            self.r1_event("OWNER", "END_KEEP", "LAPSED", "F4 was not verified in time; the lease was not ended")
            return False
        if self.urm.f4.phase != F.F4P_IDLE or self.urm.f4.state != F.F4_VERIFIED:
            return False
        ek.update(pending=False, exempt=True, exempt_ms=now)
        self.r1_event("OWNER", "END_KEEP", "F4_VERIFIED", "the lease ends now")
        return True

    # ------------------------------------------------------------------------------------------------------------------------------------
    # the tick (once a second)
    # ------------------------------------------------------------------------------------------------------------------------------------
    def ct_feed(self, now_ms: int) -> None:
        """The CT sample of the grid power. [ASSUMED] the sample source: the grid import with a small deterministic ripple (a real CT is never exactly
        constant; a constant value would read FROZEN after 90 s while a lease is open). The modes seed the stale / frozen / implausible cases."""
        mode = self.ct_mode
        if not self.telemetry_online and mode == "normal":
            return
        if mode in ("stale", "unknown"):
            return
        base = self.latest_w if self.grid_connected else 0
        if mode == "frozen":
            w = base
        elif mode == "implausible":
            w = 45000
        else:
            w = base + ((now_ms // 1000) % 5) - 2
        G.ct_observe(self.ct, now_ms, w)

    def r1_tick(self) -> None:
        now = self.up_ms()
        self.config_poll_tick()                      # [CODE r1_tick: rt.poll_seq_seen, cache_dirty, FW4-10] and the legacy writers report their writes while their ownership flag is set
        self.legacy_writers_report()
        if self.batt_ok():                           # [CODE r1_tick, FW5-07] one battery discharge sample per tick, only while the reading is known (valid, fresh, not frozen)
            self.batt_sample(now)
        self.slot_facts()
        self.ct_feed(now)
        # [CODE r1_tick, FW4-06] an ACTIVE post-raise watch is a charge that may be running (an editor raise, a restore and a baseline re-tick start it with no lease open): for the CT rules (FROZEN) and for
        # the protection response (FW-074) it counts like an obligation. A watch whose data went untrusted stays open until the data is back (watch_blind).
        obligation_now = self.r1_obligation_for_urm()
        watch_open = self.watch.active and (G.watch_active(self.watch, now) or self.watch_blind)
        charge_open = obligation_now or watch_open
        self.ct_state = G.ct_classify(self.ct, now, charge_open)
        self.ct_fresh = G.ct_fresh_for_raise(self.ct, now, charge_open)
        self.ct_fresh_raise = G.ct_fresh_for_raise(self.ct, now, True)     # [CODE FW4-06] the gates, the STARTs and the URM environment: a CT frozen for 90 s is no measurement for ANY raise admission
        self.import_trusted = G.import_data_trusted(self.ct_state, self.telemetry_online, True)
        # the recovery arm: self-off after 60 s [DOC FW-035, kArmWindowMs]
        if self.get("ecco_recovery_arm") == "on":
            if not self.arm_on:
                self.arm_on, self.arm_since_ms = True, now
            elif K.elapsed_ms(now, self.arm_since_ms) > K.kArmWindowMs:
                self.set("ecco_recovery_arm", "off")
                self.arm_on = False
                self.r1_event("ARM", "RECOVERY_ARM", "EXPIRED", "self-off after 60 s")
        else:
            self.arm_on = False
        # post-raise watch bookkeeping [CODE]
        if self.urm.raises != self.seen_raises:
            self.seen_raises = self.urm.raises
            G.watch_on_raise(self.watch, self.urm.last_raise_ms)
        # triggers [CODE r1_tick]
        armed = self.r1_obligation_any()
        if G.dead_man_due(armed, U.urm_latch(self.urm), self.have_valid, now, self.last_valid_ms, self.boot_origin_ms, K.kSupervisionLostMs):
            self.r1_trigger("SUPERVISION_LOST", "SUPERVISION_LOST")
        gl = self.grid_loss
        if not self.grid_connected:
            if not gl["tracking"]:
                gl["tracking"], gl["since_ms"] = True, now
            elif not gl["fired"] and K.elapsed_ms(now, gl["since_ms"]) >= K.kGridLossTriggerS * 1000:
                gl["fired"] = True
                self.r1_trigger("GRID_LOSS", "GRID_LOSS")
        else:
            gl["tracking"], gl["fired"] = False, False
        untrusted = K.ct_untrusted(self.ct_state) or not self.telemetry_online
        was_onset = self.prot.onset
        self.prot_out = G.protection_tick(self.prot, charge_open, untrusted, self.sd["done"], self.urm.f4.state, now)
        if self.prot.onset and not was_onset:
            self.counters["protection_untrusted"] += 1
            self.r1_event("PROTECT", "PROTECTION_DATA_UNTRUSTED", K.PROTECTION_RESPONSE[self.prot_out.response], "raises blocked")
        if self.prot_out.request_f4:
            self.r1_trigger("PROTECTION_DATA_UNTRUSTED", "PROTECTION_DATA_UNTRUSTED")
        # the post-raise watch [CODE r1_tick at cfe3643: FW-055, F-05, F-10, WS-03]. Register 230 belongs to the lease that owns it (Gentle, Free Power): R1 steps it down only behind such a lease;
        # under an ACTIVE Gentle lease its own governor writes the decrease and R1 calls F4 when the breach lasts 90 s; under a Free Power lease the lease ends restrictive-first (F4 at the breach).
        # The watch also acts under the recovery latch (every raise of the URM is a raise): there F4 is called again and coalesces into the open episode.
        owns_230 = (self.feature_mask() & (K.kFeatureGentle | K.kFeatureFreePower)) != 0
        sd_want = bool(self.prot_out.step_down) and owns_230
        latched_now = U.urm_latch(self.urm)
        breach_now = self.r1_breach()
        if breach_now:
            if not self.breach_on:
                self.breach_on, self.breach_since_ms = True, now
        else:
            self.breach_on = False
        # [CODE r1_tick, FW4-06] the data went untrusted while a watch was open (or ran out unseen): the watch is HELD open (the protection response above then stops the charge when the data does not come
        # back), and when the data is trusted again it watches a full 10 minutes from that moment
        if self.watch.active and not self.import_trusted:
            self.watch_blind = True
        if self.import_trusted and self.watch_blind:
            self.watch_blind = False
            if self.watch.active:
                G.watch_on_raise(self.watch, now)
        if self.import_trusted and G.watch_active(self.watch, now):
            breach_s = (K.elapsed_ms(now, self.breach_since_ms) // 1000) if self.breach_on else 0
            lease_governs = self.lease is not None and not self.gentle_locked() and not latched_now
            fp_lease = (self.feature_mask() & K.kFeatureFreePower) != 0 and not latched_now
            step_down_spent = self.sd["tries"] >= STEPDOWN_TRIES and not self.sd["done"]
            at_floor = self.sd["at_floor"] or latched_now or fp_lease or step_down_spent or breach_s >= WATCH_YIELD_BREACH_S
            wa = G.watch_decide(self.watch, now, breach_now, at_floor)
            if wa == G.WA_STEP_DOWN:
                if not lease_governs:
                    sd_want = True
            elif wa == G.WA_F4:
                self.r1_trigger("BREACH_AT_FLOOR", "BREACH_AT_FLOOR")
        elif not self.watch_blind:
            G.watch_expire(self.watch, now)
        # WS-03: R1 lowered register 230 under a lease that owns it and the protection data came back before the grace ran out: the lease's evidence no longer matches the register, so
        # the lease ends the clean way NOW (F4, then R2 retires it in place).
        if was_onset and not self.prot.onset and self.sd["done"] and owns_230 and not U.urm_latch(self.urm):
            self.r1_trigger("PROTECTION_DATA_UNTRUSTED", "PROTECTION_DATA_UNTRUSTED")
        if sd_want and not self.sd["wanted"]:
            self.sd["tries"], self.sd["done"] = 0, False
        self.sd["wanted"] = sd_want
        if not sd_want and not self.prot.onset:
            self.sd["done"], self.sd["phase"] = False, 0
        # the protective step-down of register 230 to the floor [CODE r1_next_io IP_SD_*: decrease only, six tries, 2 s apart]
        self.r1_stepdown(now)
        # the stop at target (OP-09) [CODE r1_target_stop_tick]
        self.r1_target_stop_tick(now)
        # END AND KEEP: the lease ends once F4 is verified
        if self.r1_end_keep_due():
            self.end_lease_in_place(neutral_230=True)
        # the episode ring
        if self.urm.ring_ready:
            self.recovery_ring.insert(0, self.urm.ring.key())
            del self.recovery_ring[8:]
            self.urm.ring_ready = False
        # F-11 [CODE r1_tick, cfe3643]: the owner's RESTORE_PROFILE (or the FULL mode) that VERIFIED the whole saved profile has re-ticked every Grid slot the profile ticks: an owed planned stop is paid
        # (without this the baseline re-tick, which does not run under the latch, would keep OBLIGATION_OPEN for ever and REACTIVATE would stay NOT_READY)
        if (self.planned.state == S.PSS_OWED and self.urm.stage == U.UST_HOLD and not self.urm.commit_owed
                and self.urm.rec.result in (RE["APPLIED_VERIFIED"], RE["ALREADY_AT_PROFILE"])):
            self.planned = S.seal_planned(S.PlannedStopRecordV1())
            self.r1_event("BASELINE", "CLEARED", "PROFILE_VERIFIED", "the verified restore paid the owed planned stop")
        # [CODE r1_tick, FW4-01] an F4 run in a terminal HOLD cleared a Grid bit and sent the machine to ONE fresh classifying read: the poll cache is not believed to MATCH the profile until two polls completed after it
        hr = getattr(self.urm, "hold_reclass", 0)
        if hr != self.seen_reclass:
            self.seen_reclass = hr
            self.match_wait = True
            self.match_wait_seq = self.poll_seq + 2
        if self.match_wait and self.urm.stage == U.UST_IDLE:
            self.match_wait = False
        # [CODE r1_tick, FW4-13] the protective step-down floored register 230 behind no lease; the flag ends when the poll cache (believed: no ECCO write since two polls) shows the register above the floor again
        if self.unowned_floor and self.slot_table_ok() and self.reg230_cache_ok() and self.live.r230 > PROTECTIVE_FLOOR_A:
            self.unowned_floor = False
            self.r1_event("WATCH", "FLOOR_RELEASED", "RESTORED", "register 230 is above the protective floor again: the profile Save is possible")
        # readiness (FW-031) before any owner action looks at it
        self.ready_now = (self.r1_readiness_text() == "READY") and U.urm_latch(self.urm)
        # the planned stop's baseline re-tick [ASSUMED sequencing]
        self.r1_baseline_tick(now)
        self.r1_drive()

    def r1_breach(self) -> bool:
        cap = K.effective_ceiling_w(self.latched_ceiling_w())
        return self.mean30_w > cap or self.latest_w > cap + K.kGateMarginW

    def r1_stepdown(self, now: int) -> None:
        sd = self.sd
        if not (sd["wanted"] and not sd["done"] and sd["tries"] < STEPDOWN_TRIES and self.bus_free):
            return
        if sd["have_last"] and K.elapsed_ms(now, sd["last_ms"]) < STEPDOWN_GAP_MS:
            return
        sd["last_ms"], sd["have_last"] = now, True
        if self.live.r230 <= PROTECTIVE_FLOOR_A:
            sd["done"], sd["at_floor"], sd["phase"] = True, True, 0
            return
        sd["tries"] += 1
        if not self.fault["write_fail"]:
            self.live.r230 = PROTECTIVE_FLOOR_A                         # decrease-only: written only after a read that showed a higher value
            self.note_write()
            if self.lease is not None:
                self.lease["forced_dec"] += 1
                self.lease_adjust = f"230:{self.original_a}>{PROTECTIVE_FLOOR_A}"
            # [CODE r1_io_result IP_SD_WRITE, FW4-13] the step-down WRITE succeeded while no Gentle or Free Power lease owns register 230: nothing will put it back, so the profile Save is refused until it is restored
            if (self.feature_mask() & (K.kFeatureGentle | K.kFeatureFreePower)) == 0 and not self.unowned_floor:
                self.unowned_floor = True
                self.r1_event("WATCH", "FLOOR_UNOWNED", "STEPPED_DOWN", "register 230 was lowered with no lease that owns it; the profile Save is refused until it is restored (Stop grid charging, then Restore the saved profile)")
            sd["at_floor"] = True
            sd["done"] = True

    def r1_target_stop_tick(self, now: int) -> None:
        if self.lease is None:
            self.target_stop_done, self.target_seen_ms = False, None
            return
        if self.target_stop_done:
            return
        tgt = self.lease.get("target_soc", 0)
        if tgt == 0 or self.soc < tgt:
            self.target_seen_ms = None
            return
        if self.target_seen_ms is None:
            self.target_seen_ms = now
        if K.elapsed_ms(now, self.target_seen_ms) < TARGET_STOP_DEBOUNCE_S * 1000:
            return
        if U.urm_latch(self.urm) or F.f4_pending(self.urm.f4) or self.urm.stage != U.UST_IDLE:
            return
        # [CODE r1_planned_stop_applies] only when the plan target is below the running Grid slot's own target
        if not (self.grid_slot_target >= 0 and self.grid_slot_target > tgt):
            return
        self.target_stop_done = True
        self.r1_event("F4", "TARGET_REACHED", "REQUESTED", "plan target met below the slot target: planned stop")
        self.r1_planned_stop("TARGET_REACHED")

    # -- the planned stop's baseline re-tick (outline) ---------------------------------------------------------------------------------------
    def r1_baseline_tick(self, now: int) -> None:
        if self.planned.state != S.PSS_OWED:
            return
        if self.urm.stage != U.UST_IDLE or F.f4_pending(self.urm.f4) or not self.bus_free:
            return
        owed_up_s = K.elapsed_ms(now, self.planned_since_ms) // 1000
        if not S.baseline_due(self.planned, self.clock_trusted, self.epoch(), owed_up_s):
            return
        cands = self.planned.owed_mask & self.profile_grid_mask() & self.tickable_mask & 0x3F
        for i in range(K.kSlotCount):
            if (cands >> i) & 1 and (self.live.source[i] & 1) == 0:
                # [CODE r1_bt_next, FW5-01 / FW6-01 / FW7-03 / FW8-01] a tickable slot whose times are those of this step's own fresh read (read B: the registers 250..255, here the register image) and the poll cache's: its discharge is not
                # counted (DR_NEVER) and, when the inverter's own clock was read too, its planned charge is not judged against the house load of this moment (idle_slot). With a cache that is behind the rule is the one of any other slot
                times_fresh = list(self.live.times) == self.slot_times_cache()
                g = G.gate_decide(self.gate_in(kind=G.RK_RETICK_SOURCE, discharge_rule=G.DR_NEVER if times_fresh else G.DR_BY_KIND, idle_slot=bool(self.inverter_clock_fresh() and times_fresh), live_a=self.live.r230, target_a=self.live.r230, ct_fresh=self.ct_fresh, bus_quiet=True,
                                               ownership_ok=True, import_latest_w=self.latest_w, import_mean30_w=self.mean30_w,
                                               ceiling_latched_w=self.latched_ceiling_w(), f4_pending=F.f4_pending(self.urm.f4),
                                               latch_set=U.urm_latch(self.urm), grid_active=True))
                self.gate_decision, self.gate_reason = g.decision, g.reason
                if g.decision in (G.GD_ALLOW, G.GD_SIZED):
                    self.live.source[i] |= 1
                    self.note_write()
                    self.counters["gate_allowed"] += 1
                else:
                    self.counters["gate_held"] += 1
                return
        still = self.planned.owed_mask
        for i in range(K.kSlotCount):
            if (self.live.source[i] & 1) != 0 or not (self.profile_grid_mask() >> i) & 1:
                still &= ~(1 << i)
        if still == 0:
            self.planned = S.seal_planned(S.PlannedStopRecordV1())
            self.r1_event("BASELINE", "PLANNED_STOP", "DONE", "every owed source ticked again")
        else:
            self.planned = S.seal_planned(S.PlannedStopRecordV1(state=S.PSS_OWED, owed_mask=still, reason=self.planned.reason, not_before_epoch=self.planned.not_before_epoch))

    # ------------------------------------------------------------------------------------------------------------------------------------
    # the URM drive (r1_next_io + r1_io_result in one place)
    # ------------------------------------------------------------------------------------------------------------------------------------
    def r1_terminate_in_place(self) -> bool:
        """R2 [DOC architecture 4.2]: every automation ends in place; nothing is restored by it."""
        any_changed = self.lease is not None or self.fp_active or self.dump_active
        if self.lease is not None:
            self.lease = None
            self.lease_adjust = ""
            self.gentle_note("ENDED IN PLACE by the recovery manager")    # [CODE ecco_control_state.yaml reads this prefix as DONE; ASSUMED exact wording of the firmware text]
        self.terminate_legacy_in_place()
        self.native_a = 0
        return any_changed

    def end_lease_in_place(self, neutral_230: bool = False) -> None:
        """The lease is over. neutral_230: the END AND KEEP step that puts register 230 back to the normal value (the latch is exempt, F4 is verified)."""
        if self.lease is None:
            return
        self.lease = None
        self.lease_adjust = ""
        self.native_a = 0
        if neutral_230:
            self.live.r230 = self.original_a
        self.gentle_note("ENDED - Grid kept stopped; the saved profile's Grid slots are re-ticked only by the owner's restore")

    def r1_drive(self) -> None:
        m = self.urm
        for _ in range(48):
            e = self.r1_env()
            before = (m.stage, m.f4.phase, m.holds, m.commit_owed)
            a = U.urm_step(m, e)
            k = a.kind
            if k in (U.UA_NONE, U.UA_WAIT):
                self.r1_f4_bookkeeping()
                if before == (m.stage, m.f4.phase, m.holds, m.commit_owed):
                    break
                continue
            if k == U.UA_COMMIT:
                U.urm_on_commit(m, not self.fault["commit_fail"], e)
            elif k == U.UA_F4_READ:
                ok = not (self.fault["f4_write_fail"] or self.fault["f4_read_fail"])
                U.urm_on_f4_read(m, ok, list(self.live.source), e)
            elif k == U.UA_F4_WRITE:
                ok = not self.fault["f4_write_fail"]
                if ok:
                    self.reg_write(a.reg, a.value)
                U.urm_on_f4_write(m, ok, e)
            elif k == U.UA_READ_FULL:
                U.urm_on_read(m, not self.fault["read_fail"], self.live.copy(), e)
            elif k == U.UA_WRITE:
                ok = not self.fault["write_fail"]
                if ok:
                    self.reg_write(a.reg, a.value)
                U.urm_on_write(m, ok, e)
            elif k == U.UA_TERMINATE:
                self.terminate_requests = getattr(self, "terminate_requests", 0) + 1
                U.urm_on_terminated(m, self.r1_terminate_in_place(), e)
            self.r1_f4_bookkeeping()

    def r1_f4_bookkeeping(self) -> None:
        r = self.urm.f4
        now = self.up_ms()
        pending_now = r.phase != F.F4P_IDLE
        pending_before = self.f4_prev_phase != F.F4P_IDLE
        if pending_now and not pending_before:
            self.counters["f4_runs"] = r.runs
            self.r1_event("F4", K.F4_REASON[r.reason], "PENDING", "planned stop started" if K.f4_reason_planned(r.reason) else "emergency stop started")
        if r.state == F.F4_UNCONFIRMED and self.f4_prev_state != F.F4_UNCONFIRMED:
            self.r1_event("F4", K.F4_REASON[r.reason], "UNCONFIRMED", "five failed attempts; retrying every 15 s")
        if not pending_now and pending_before and r.state == F.F4_VERIFIED:
            self.f4_last_reason, self.f4_last_slots = r.reason, r.run_slots
            self.f4_last_epoch = self.epoch() if self.clock_trusted else 0
            self.r1_event("F4", K.F4_REASON[r.reason], "VERIFIED", S.slots_text(r.run_slots, 24))
            if K.f4_reason_planned(r.reason) and self.urm.stage == U.UST_IDLE:
                self.planned = S.planned_stop_make(r.run_slots, self.profile_grid_mask(), r.reason, self.clock_trusted,
                                                   getattr(self, "planned_slot_end_epoch", 0) or self.slot_end_epoch)
                self.planned_slot_end_epoch = 0
                self.planned_since_ms = now
        if pending_now:
            self.f4_last_reason, self.f4_last_slots = r.reason, r.run_slots
        self.f4_prev_phase, self.f4_prev_state = r.phase, r.state
        self.counters["f4_runs"], self.counters["f4_unconf"] = r.runs, r.unconfirmed

    # ------------------------------------------------------------------------------------------------------------------------------------
    # readiness and text
    # ------------------------------------------------------------------------------------------------------------------------------------
    def r1_readiness_text(self) -> str:
        """[CODE r1_readiness_text] the failing check tokens in the firmware's order, READY when none."""
        now = self.up_ms()
        fails = []
        sup_ok = self.supervised_since_ms is not None and self.sup_state() == S.SUP_SUPERVISED and K.elapsed_ms(now, self.supervised_since_ms) >= K.kReadinessSupervisedS * 1000
        if not sup_ok:
            fails.append("SUPERVISION_NOT_STABLE")
        if self.profile_cls != U.PC_VALID:
            fails.append("PROFILE_NOT_VALID")
        elif self.profile is not None and self.urm.rec.profile_generation != self.profile.generation:
            fails.append("PROFILE_GENERATION_CHANGED")
        # [CODE r1_readiness_text, FW4-01] the verdict of the record is NOT enough on its own: a later F4 in HOLD (a reboot, a breach caught by the post-raise watch, a second owner stop) can have cleared the Grid
        # ticks a verified restore put back. Re-activation needs the live registers to MATCH the saved profile, and after such an F4 run the match is believed only from the second poll that completed after it.
        # FW5-02 (VC-01): EVERY ECCO write makes the poll cache unbelieved until two polls completed after it (cache_dirty), not only an F4 run in a held episode
        live_matches = self.profile_cls == U.PC_VALID and self.live_match_ok() and not (self.match_wait and self.poll_seq < self.match_wait_seq) and not self.cache_dirty
        if not live_matches:
            fails.append("RESULT_NOT_VERIFIED")
        if self.r1_obligation_for_urm():
            fails.append("OBLIGATION_OPEN")
        if self.urm.rec.unexplained_changes != self.unexplained_at_episode:
            fails.append("UNEXPLAINED_CHANGE")
        if not self.ct_fresh:
            fails.append("CT_NOT_FRESH")
        if not self.clock_trusted:
            fails.append("CLOCK_NOT_TRUSTED")
        if not self.grid_connected:
            fails.append("GRID_DISCONNECTED")
        if not self.import_trusted:
            fails.append("PROTECTION_UNTRUSTED")
        return ",".join(fails) if fails else "READY"

    def r1_step_text(self) -> str:
        m = self.urm
        st = m.stage
        if st == U.UST_IDLE:
            return "F4 is running" if F.f4_pending(m.f4) else "idle"
        return {U.UST_COMMIT0: "R0 recording the event", U.UST_P_READ: "R1 checking whether grid charging must be stopped",
                U.UST_P_F4: f"R1 stopping grid charging (F4 {K.F4_STATE[m.f4.state]})", U.UST_P_LOWER_READ: "R1 lowering settings to the saved profile",
                U.UST_P_LOWER_WRITE: "R1 lowering settings to the saved profile", U.UST_TERMINATE: "R2 ending automations in place",
                U.UST_FINAL_READ: "R4 verifying the result", U.UST_R3_READ: f"R3 restoring the saved profile, step {m.step.index}",
                U.UST_R3_BEGIN: f"R3 restoring the saved profile, step {m.step.index}", U.UST_R3_WRITE: f"R3 restoring the saved profile, step {m.step.index}",
                U.UST_R3_CONFIRM: f"R3 restoring the saved profile, step {m.step.index}", U.UST_R3_WAIT: f"R3 waiting to retry (hold {m.holds})",
                U.UST_HOLD: "held until the owner acts"}.get(st, "unknown")

    def r1_status_text(self) -> str:
        return {PS["NONE"]: "Recovery is idle: no fault.", PS["PROTECTING"]: "ECCO is stopping grid charging and holding the system safe.",
                PS["RESTORING"]: "ECCO is restoring your saved settings, one step at a time.",
                PS["PROTECTED"]: "Grid charging is stopped. Nothing more is being changed until you decide.",
                PS["PROTECTIVE_HOLD"]: "Needs your attention: some settings are held back or a protective step could not be completed.",
                PS["RECOVERED"]: "Your saved settings are back in place. Confirm to resume automation."}.get(U.urm_published_state(self.urm), "Recovery state unknown.")

    # ------------------------------------------------------------------------------------------------------------------------------------
    # owner actions (SV-002)
    # ------------------------------------------------------------------------------------------------------------------------------------
    def r1_recovery_execute(self, action: str, target_id: str, confirmation: str) -> dict:
        """[CODE r1_recovery_execute] returns {ok, res, rc, refusal}. Every outcome is published in the request ack and the step text."""
        res, ref = EX_OK, U.URF_OK
        e = self.r1_env()
        gen = self.profile.generation if self.profile_valid() else 0
        seq = self.urm.rec.event_seq
        if action == "RESTORE_PROFILE":
            if confirmation != f"RESTORE {gen}":
                res = EX_BAD_CONFIRMATION
            else:
                ref = U.urm_owner_restore(self.urm, e)
                res = EX_REFUSED if ref != U.URF_OK else EX_OK
        elif action == "REACTIVATE":
            if confirmation != f"REACTIVATE {seq}":
                res = EX_BAD_CONFIRMATION
            else:
                ref = U.urm_owner_reactivate(self.urm, e)
                res = EX_REFUSED if ref != U.URF_OK else EX_OK
                if res == EX_OK:
                    self.after_episode_end()
        elif action == "ACCEPT":
            if not self.arm_on:
                res = EX_NEEDS_ARM
            elif confirmation != f"ACCEPT {seq}":
                res = EX_BAD_CONFIRMATION
            else:
                ref = U.urm_owner_accept(self.urm, e)
                res = EX_REFUSED if ref != U.URF_OK else EX_OK
                if res == EX_OK:
                    self.after_episode_end()
        elif action == "SET_MODE":
            mode = {"PROTECT_ONLY": U.MODE_PROTECT_ONLY, "FULL": U.MODE_FULL}.get(target_id, 255)
            if mode == 255:
                res = EX_BAD_TARGET
            elif not self.arm_on:
                res = EX_NEEDS_ARM
            elif confirmation != f"MODE {target_id}":
                res = EX_BAD_CONFIRMATION
            else:
                U.urm_set_mode(self.urm, mode)
        else:
            res = EX_UNKNOWN_ACTION
        rc = EX_RC[res]
        self.ack_text = f"seq=0;feat=RECOVERY;res={'ACCEPTED' if res == EX_OK else 'REFUSED'};rc={rc};up={self.up_ms() // 1000}"
        self.r1_event("OWNER", action, "ACCEPTED" if res == EX_OK else "REFUSED", "refused by the recovery manager" if res == EX_REFUSED else "owner action")
        # NOTE (finding HA-ISO-10): the contract text of SV-002 says a refusal is also published in recovery_step; the firmware glue publishes it in the request
        # acknowledgement and the event line only (ecco_clock_dongle_stage3_4_free_power.yaml, the comment above the recovery_execute action). The code is followed.
        return {"ok": res == EX_OK, "res": res, "rc": rc, "refusal": URF_NAME.get(ref, str(ref)) if res == EX_REFUSED else None}

    def after_episode_end(self) -> None:
        """An episode that ended (REACTIVATE / ACCEPT): the lease family and the end-keep exemption are over, the CT counters restart."""
        self.end_keep.update(pending=False, exempt=False)
        self.lease = None
        self.lease_adjust = ""

    # ------------------------------------------------------------------------------------------------------------------------------------
    # start inputs
    # ------------------------------------------------------------------------------------------------------------------------------------
    def fp_start_safe_a(self, requested_w: int, amps_max: int, allowance_w: int = 0) -> int:
        """[CODE r1_fp_start_safe_a, F-01 / WS-04 at cfe3643; FW4-02 / FW4-05 / FW4-04 at round 4] the Free Power START check sized to the OVERLAY: the charge it can add plus the house import plus the fresh measured
        battery discharge plus the 500 W margin (plus allowance_w, the extra room of a REDUCED grant) must fit under min(latched ceiling, 11,000 W); 0 = refused, else the current the overlay may use.
        Round 4: (1) the START stops the battery's cover of the house load, so the battery discharge is counted on top of the CT estimate and a missing or stale battery reading refuses the START; (2) the charge
        the overlay adds is the LARGER of the slot power and the charger's AC draw at the current it commands (whether the slot power caps the AC draw is an open measurement: it is not assumed)."""
        if not self.import_trusted or amps_max == 0 or requested_w == 0:
            return 0
        if not self.batt_ok():
            return 0
        amps = min(amps_max, 185)
        add = max(requested_w, K.charger_ac_w(amps))
        return amps if self.est_w() + self.batt_discharge_est() + add + K.kGateMarginW + allowance_w <= K.effective_ceiling_w(self.latched_ceiling_w()) else 0   # [CODE FW5-07] the larger of the latest sample and the 30 s mean

    # ------------------------------------------------------------------------------------------------------------------------------------
    # FW2 (dev/v1-fw2 4b9952c, in dev/v1-rc 419a49e): lane H2 round 2 port of ecco_r1_runtime.h round 2
    # ------------------------------------------------------------------------------------------------------------------------------------
    def fp_start_plan(self, watts, volts) -> dict:
        """[CODE r1_fp_start_plan, round 2, owner direction 5] the Free Power START REDUCES the power to the import headroom: as asked when it fits, else the largest whole 100 W below the
        request that fits (the sizing is monotone), never below 1,000 W; below the floor watts = amps = 0 (refused with R_START_NO_HEADROOM)."""
        requested = fp_start_w(watts)
        plan = {"watts": 0, "amps": 0, "requested_w": requested, "reduced": False}
        if requested == 0:
            return plan
        a_req = fp_start_amps(watts, volts)
        if self.fp_start_safe_a(requested, a_req, FP_REDUCE_ALLOWANCE_W) != 0:        # [CODE FW5-05] as asked only with the SAME room a reduced grant keeps
            plan.update(watts=requested, amps=a_req)
            return plan
        w = (requested - 1) // FP_REDUCE_STEP_W * FP_REDUCE_STEP_W
        while w >= FP_REDUCE_FLOOR_W:
            a = fp_start_amps(float(w), volts)
            if self.fp_start_safe_a(w, a, FP_REDUCE_ALLOWANCE_W) != 0:     # [CODE FW4-04] a reduced grant keeps 1,000 W more room above the margin
                plan.update(watts=w, amps=a, reduced=True)
                return plan
            w -= FP_REDUCE_STEP_W
        return plan

    def fp_start_check(self, watts, volts, other_lease: bool) -> "tuple[str | None, dict]":
        """[CODE r1_fp_start_check] the plan, then the ordinary START inhibits with the plan's current as the headroom argument (0 = refused). The granted power is kept (fp_granted_w; 0 after a
        refusal); a reduction is logged ONCE, when the START is accepted. Returns (refusal name or None, the plan)."""
        plan = self.fp_start_plan(watts, volts)
        si = self.start_inputs_for_legacy(need_batt=True)       # [CODE r1_fp_start_check, FW4-02] this START counts the battery discharge: a missing or stale reading refuses it (CT_UNTRUSTED)
        si.safe_start_a = plan["amps"]
        _tokens, reason = S.start_decide(si)
        self.fp_requested_w = plan["requested_w"]
        self.fp_granted_w = plan["watts"] if not reason else 0
        if not reason and plan["reduced"]:
            self.r1_event("START", "FREE_POWER_REDUCED", "REDUCED", f"Free Power START reduced to {plan['watts']} W of the {plan['requested_w']} W asked: no import room for more; 1500 W kept for a load rise")
        return (K.reason_name_r1(reason) if reason else None), plan

    def slot_table_ok(self) -> bool:
        """[CODE f.slot_table_ok = fresh && clock_trusted && wall.is_valid()] the live TOU table can be used."""
        return bool(self.clock_trusted and self.config_online)

    @staticmethod
    def slot_start_min(hhmm: int) -> int:
        """[CODE r1_slot_start_min] -1 when the time is not a time."""
        hh, mm = hhmm // 100, hhmm % 100
        return -1 if (hhmm < 0 or hh > 23 or mm > 59) else hh * 60 + mm

    def live_slot_mask(self, table_ok: bool, minute_of_day: int, second: int, times) -> int:
        """[CODE r1_live_slot_mask, round 2] the slots (bit i) that run now or start within 5 minutes; 0x3F (all) when the time cannot be used (FAIL CLOSED)."""
        if not table_ok or minute_of_day >= 1440 or second > 59:
            return 0x3F
        start = [self.slot_start_min(t) for t in times]
        if any(s < 0 for s in start):
            return 0x3F
        m = 0
        for i in range(K.kSlotCount):
            s, e = start[i], start[(i + 1) % K.kSlotCount]
            if e > s:
                live = s <= minute_of_day < e
            elif e < s:
                live = minute_of_day >= s or minute_of_day < e
            else:
                live = False
            if not live:
                until = (s - minute_of_day + 1440) % 1440
                if until == 0:
                    until = 1440
                live = until * 60 - second <= SLOT_DUE_SOON_S
            if live:
                m |= 1 << i
        return m

    # -- the slot model of round 4 [CODE r1_slot_view, r1_slot_model_mask, FW4-10] ----------------------------------------------------------------------------------
    @staticmethod
    def slot_view(start_min, t: int, margin_s: int) -> "tuple[int, bool]":
        """[CODE r1_slot_view] ONE view of the six slots at the time of day t (seconds, 0..86399) of ONE clock: bit i = slot i runs, starts within margin_s or ENDED at most margin_s ago (a zero-length slot
        covers nothing, starts nothing and ended nothing). Also returns whether at least one slot has a length (the table covers the day)."""
        m, any_covers = 0, False
        for i in range(K.kSlotCount):
            s = start_min[i] * 60
            e = start_min[(i + 1) % K.kSlotCount] * 60
            if e == s:
                continue
            any_covers = True
            length = ((e - s) % 86400 + 86400) % 86400
            since_start = ((t - s) % 86400 + 86400) % 86400
            if since_start < length:
                m |= 1 << i
                continue
            until_start = ((s - t) % 86400 + 86400) % 86400
            since_end = ((t - e) % 86400 + 86400) % 86400
            if until_start <= margin_s or since_end <= margin_s:
                m |= 1 << i
        return m, any_covers

    def slot_model_mask(self, table_ok: bool, minute_of_day: int, second: int, times, inv_ok: bool = False, inv_diff_s: int = 0) -> int:
        """[CODE r1_slot_model_mask, FW4-10] the slots (bit i) that could be running now: the NTP view, and the inverter-clock view when that clock was read at most 90 s ago, both with the 300 s margin on BOTH
        sides. FAIL CLOSED: 0x3F (every slot) when the table is not trusted, a time is not an HHMM, or no slot covers any time (six equal start times)."""
        if not table_ok or minute_of_day >= 1440 or second > 59:
            return 0x3F
        start = [self.slot_start_min(t) for t in times]
        if any(s < 0 for s in start):
            return 0x3F
        t = minute_of_day * 60 + second
        m, any_covers = self.slot_view(start, t, SLOT_DUE_SOON_S)
        if not any_covers:
            return 0x3F
        if inv_ok and -SYNC_DIFF_MAX_S <= inv_diff_s <= SYNC_DIFF_MAX_S:
            m |= self.slot_view(start, (((t + inv_diff_s) % 86400) + 86400) % 86400, SLOT_DUE_SOON_S)[0]
        return m

    def slot_model_mask_now(self, times=None) -> int:
        """the model above for this dongle's own facts: the live table of the poll cache, the NTP time of day and the inverter-clock view."""
        minute, second = self.local_minute_second()
        return self.slot_model_mask(self.slot_table_ok(), minute, second, self.live.times if times is None else times, self.inverter_clock_fresh(), self.inv_clock["diff_s"])

    def live_mode_bits(self, i: int) -> int:
        """[ASSUMED representation] the mode bits (2..4) of slot i's source word. The simulator keeps the displayed mode NAME apart from the source words (slot_mode), so the mode bits are derived from it; the
        firmware compares the staged bits with `slot_source & 0x1C` of the poll cache."""
        return MODE_BITS.get(self.slot_mode[i], 0)

    def grid_charge_live(self) -> bool:
        """[CODE r1_grid_charge_live, round 2 WS-02, round 4 FW4-10] a Grid charge slot could be running now (register 232 bit 0, a source word with the Grid bit, the slot live in the slot model: runs, starts within
        5 minutes or ended at most 5 minutes ago, also from the inverter's own clock when it was read at most 90 s ago). FAIL CLOSED."""
        ok = self.slot_table_ok()
        if ok and (self.live.r232 & 1) == 0:
            return False
        live = self.slot_model_mask_now()
        return any((live >> i) & 1 and (self.live.source[i] & 1) for i in range(K.kSlotCount))

    def editor_plan(self, slot: int, start_hhmm: int, end_hhmm: int, power_w: int, soc: int, src_grid: bool, grid_enable: bool, reg230_ok: bool = True) -> dict:
        """[CODE r1_editor_plan, round 2 WS-02 / round 4 FW4-10] what an apply does to a Grid charge that could run now: nothing, a START (a Grid slot that did not run begins to), a target raise, a power raise.
        Register 230 of the poll cache is believed only when reg230_ok (no ECCO write since two polls ago); otherwise the worst case 185 A."""
        L = self.live
        reg230 = L.r230
        live_a = reg230 if (reg230_ok and G.kStepA <= reg230 <= G.kMaxCurrentA) else G.kMaxCurrentA
        p = {"kind": "NONE", "live_a": live_a, "slot": 0, "power_old_w": 0, "power_new_w": 0}
        if slot >= K.kSlotCount:
            p["kind"] = "START"
            return p
        time_a, src_a, tgt_a, pow_a = list(L.times), list(L.source), list(L.target), list(L.power)
        time_a[slot] = start_hhmm
        time_a[(slot + 1) % K.kSlotCount] = end_hhmm
        pow_a[slot] = power_w
        tgt_a[slot] = soc
        src_a[slot] = (src_a[slot] & 0xFFFE) | (1 if src_grid else 0)
        live_b = self.slot_model_mask_now(L.times)
        live_n = self.slot_model_mask_now(time_a)
        run_b = run_a = 0
        for i in range(K.kSlotCount):
            if (L.source[i] & 1) and (live_b >> i) & 1 and (L.r232 & 1):
                run_b |= 1 << i
            if (src_a[i] & 1) and (live_n >> i) & 1 and grid_enable:
                run_a |= 1 << i
        if run_a == 0:
            return p
        fresh = run_a & ~run_b & 0x3F
        if fresh:
            p["kind"] = "START"
            p["slot"] = next(i for i in range(K.kSlotCount) if (fresh >> i) & 1)
            return p
        for i in range(K.kSlotCount):
            if (run_a >> i) & 1 and tgt_a[i] > L.target[i]:
                p.update(kind="TARGET", slot=i)
                return p
        for i in range(K.kSlotCount):
            if (run_a >> i) & 1 and pow_a[i] > L.power[i] and (pow_a[i] - L.power[i]) > (p["power_new_w"] - p["power_old_w"]):
                p.update(kind="POWER", slot=i, power_old_w=L.power[i], power_new_w=pow_a[i])
        return p

    @staticmethod
    def editor_plan_delta_w(p: dict) -> int:
        """[CODE r1_editor_plan_delta_w] the AC power a plan adds to the grid import."""
        if p["kind"] in ("START", "TARGET"):
            return K.charger_ac_w(p["live_a"])
        if p["kind"] == "POWER":
            return G.delta_ac_w(G.RK_RAISE_POWER, p["live_a"], 0, p["power_old_w"], p["power_new_w"], True)
        return 0

    def editor_plan_chain(self, slot: int, start_hhmm: int, end_hhmm: int, power_w: int, soc: int, src_grid: bool, grid_enable: bool, reg230_ok: bool = True) -> "tuple[dict, bool]":
        """[CODE r1_editor_plan_chain, FW4-03] the worst state of the apply's WRITE ORDER: register 232, then the times (slots 1..5: start and end in one write; slot 6: its start, register 255, then its end,
        register 250), then the power, then the target, then the source word last; the apply stops at the first failed write, so every one of those states is a real state of the inverter. Returns the plan of
        the worst state and whether it is a step BEFORE the last (on a tie the final state wins)."""
        worst = self.editor_plan(slot, start_hhmm, end_hhmm, power_w, soc, src_grid, grid_enable, reg230_ok)
        if slot >= K.kSlotCount:
            return worst, False
        L = self.live
        worst_d = self.editor_plan_delta_w(worst)
        cur = {"start": L.times[slot], "end": L.times[(slot + 1) % K.kSlotCount], "power": L.power[slot], "soc": L.target[slot], "src_grid": bool(L.source[slot] & 1), "grid_enable": bool(L.r232 & 1)}
        state = {"worst": worst, "d": worst_d, "prefix": False}

        def consider() -> None:
            q = self.editor_plan(slot, cur["start"], cur["end"], cur["power"], cur["soc"], cur["src_grid"], cur["grid_enable"], reg230_ok)
            d = self.editor_plan_delta_w(q)
            if q["kind"] != "NONE" and (state["worst"]["kind"] == "NONE" or d > state["d"]):
                state.update(worst=q, d=d, prefix=True)

        cur["grid_enable"] = grid_enable      # 1: register 232
        consider()
        cur["start"] = start_hhmm             # 2: the times
        if slot != K.kSlotCount - 1:
            cur["end"] = end_hhmm
        else:
            consider()
            cur["end"] = end_hhmm
        cur["power"] = power_w                # 3: the power
        cur["soc"] = soc                      # 4: the target
        consider()                            # the state before the source word stands for the times, the power and the target steps
        return state["worst"], state["prefix"]  # 5: the source word is the final state, already the first candidate

    def editor_hold(self, slot: int, start_hhmm: int, end_hhmm: int, power_w: int, soc: int, src_grid: bool, grid_enable: bool, mode_bits: int = -1, gen_bit: int = -1) -> "tuple[bool, int, bool]":
        """[CODE r1_editor_hold, round 2 WS-02, round 4 FW4-03 / FW4-10 / FW4-11] the guard of the TOU editor, evaluated last in the apply condition, once per press. Returns (held, coded reason, raise_pending): held =
        REFUSED (nothing may be written), raise_pending = an allowed raise whose 10 minute watch the apply starts BEFORE its first write (r1_editor_commit). Bit 7 of the coded reason says that a STEP of the write
        order was refused, not the final state (editor_hold_text reads both). mode_bits is the staged mode word (0x04 General, 0x08 Backup, 0x10 Charge, 0 none); -1 = not stated. gen_bit (FW6-04) is the staged Generator source bit
        (1 = Generator or Grid + Generator, 0 = not, -1 = not stated)."""
        ed = self.editor
        ed.update(raise_pending=False, held=False, prefix=False)
        if mode_bits >= 0 and slot < K.kSlotCount:      # FW4-11: a mode change on a slot that could be running is refused until its effect on grid charging has been characterised
            new_mode = mode_bits & 0x1C
            if new_mode != self.live_mode_bits(slot):
                # [CODE FW5-03] "could be running" is judged BEFORE the apply and AFTER it (this apply's start and the next slot's start, which is its end)
                times_a = list(self.live.times)
                times_a[slot] = start_hhmm
                times_a[(slot + 1) % K.kSlotCount] = end_hhmm
                live_before = self.slot_model_mask_now()
                live_after = self.slot_model_mask_now(times_a)
                if ((live_before | live_after) >> slot) & 1:
                    ed.update(held=True, reason=EDITOR_MODE_CHANGE)
                    self.r1_event("EDITOR", "MODE_CHANGE_ON_LIVE_SLOT", "HELD", "a TOU apply that changes the mode bits of a slot that could be running was refused; nothing written")
                    return True, EDITOR_MODE_CHANGE, False
                if new_mode != 0:       # [CODE FW5-03] a mode that is not None is outside the saved profile (it needs mode None): on ANY slot it made every later restore end BLOCKED_LIVE_OUT_OF_DOMAIN
                    ed.update(held=True, reason=EDITOR_MODE_OUTSIDE)
                    self.r1_event("EDITOR", "MODE_OUTSIDE_PROFILE", "HELD", "a TOU apply that sets a mode outside the saved profile (it requires mode None) was refused; nothing written")
                    return True, EDITOR_MODE_OUTSIDE, False
        if gen_bit == 1 and slot < K.kSlotCount and (self.live.source[slot] & 0x0002) == 0:   # [CODE FW6-04] the same domain rule for the Generator source bit: the apply that INTRODUCES it is refused on every slot (keeping or clearing it is free)
            ed.update(held=True, reason=EDITOR_SOURCE_OUTSIDE)
            self.r1_event("EDITOR", "SOURCE_OUTSIDE_PROFILE", "HELD", "a TOU apply that sets the Generator charge source (outside the saved profile: Grid or None only) was refused; nothing written")
            return True, EDITOR_SOURCE_OUTSIDE, False
        p, prefix = self.editor_plan_chain(slot, start_hhmm, end_hhmm, power_w, soc, src_grid, grid_enable, self.reg230_cache_ok())
        if p["kind"] == "NONE":
            return False, 0, False
        kind = {"START": G.RK_RETICK_SOURCE, "TARGET": G.RK_RAISE_TARGET_GRID, "POWER": G.RK_RAISE_POWER}[p["kind"]]
        g = G.gate_decide(self.gate_in(kind=kind, live_a=p["live_a"], target_a=p["live_a"], power_old_w=p["power_old_w"], power_new_w=p["power_new_w"], ct_fresh=self.ct_fresh,
                                       bus_quiet=True, ownership_ok=True, import_latest_w=self.latest_w, import_mean30_w=self.mean30_w, ceiling_latched_w=self.latched_ceiling_w(),
                                       f4_pending=F.f4_pending(self.urm.f4), latch_set=U.urm_latch(self.urm), grid_active=True))
        self.gate_decision, self.gate_reason = g.decision, g.reason
        if g.decision in (G.GD_ALLOW, G.GD_SIZED):
            self.counters["gate_allowed"] += 1
            ed["raise_pending"] = True
            self.r1_event("EDITOR", "RAISE_ALLOWED", p["kind"], ("a step of a TOU apply raises grid charging on a running slot: the 10 minute watch follows" if prefix
                                                                 else "a TOU apply raises grid charging on a running slot: the 10 minute watch follows"))
            return False, 0, True
        self.counters["gate_held"] += 1
        reason = (g.reason if g.reason else G.R_RAISE_NO_HEADROOM) | (0x80 if prefix else 0)
        ed.update(held=True, reason=reason, prefix=prefix)
        self.r1_event("EDITOR", "RAISE_HELD", K.reason_name_r1(reason & 0x7F), ("a step of a TOU apply would start or raise grid charging on a running slot; the apply was refused; nothing written" if prefix
                                                                               else "a TOU apply that would start or raise grid charging on a running slot was refused; nothing written"))
        return True, reason, False

    @staticmethod
    def editor_hold_text(reason_coded: int) -> str:
        """[CODE r1_editor_hold_text, ED-01 and FW4] plain ASCII, at most 119 characters (the Home Assistant TOU editor keeps the first 120): what was refused, why, that nothing was written and (except for a refused
        STEP) the way on. reason_coded is the guard's reason with bit 7 = a step of the write order; kEditorModeChange (127) = a mode change on a live slot."""
        prefix = bool(reason_coded & 0x80)
        reason = reason_coded & 0x7F
        if reason == EDITOR_MODE_CHANGE:
            return "REJECTED - would change the mode of a running slot (effect on charging unknown); nothing written. Use the guarded start"
        if reason == EDITOR_MODE_OUTSIDE:        # [CODE FW5-03]
            return "REJECTED - this mode is outside the saved profile (it needs mode None) and would block a restore; nothing written"
        if reason == EDITOR_SOURCE_OUTSIDE:      # [CODE FW6-04]
            return "REJECTED - a Generator source is outside the saved profile (Grid or None) and would block a restore; nothing written"
        why = {G.R_RAISE_CT_UNTRUSTED: "import/battery not fresh", G.R_RAISE_NO_HEADROOM: "no import headroom", G.R_F4_LATCHED: "recovery latch set"}.get(reason, "safe-release gate")
        head = "REJECTED - a step of this apply raises grid charging on a running slot (" if prefix else "REJECTED - raises grid charging on a running slot ("
        return head + why + ("); nothing written" if prefix else "); nothing written. Use the guarded start")

    # -- the MANUAL clock sync guard [CODE r1_sync_*, round 3 FW3, decision D4, owner direction 6] ----------------------------------------------------------------------
    def note_inverter_clock(self, diff_s: int) -> None:
        """[CODE r1_note_inverter_clock] every VALID read of the inverter clock (registers 22..24): diff_s = the inverter's time of day minus the NTP one, seconds."""
        self.inv_clock.update(have=True, ms=self.up_ms(), diff_s=int(diff_s), off_s=int(self.utc_offset_s))     # [CODE FW7-04] under the dongle's UTC offset of the moment

    def note_inverter_clock_invalid(self) -> None:
        """[CODE r1_note_inverter_clock_invalid] a read that was not valid (an invalid register image, no NTP) withdraws the reading."""
        self.inv_clock["have"] = False

    def inverter_clock_fresh(self) -> bool:
        """[CODE r1_inverter_clock_fresh] the last read is valid, plausible (+-12 hours) and at most 90 s old (a read taken after the last tick is not old: up to 5 s ahead is fine)."""
        c = self.inv_clock
        if not c["have"] or c["ms"] == 0:
            return False
        if c["diff_s"] < -SYNC_DIFF_MAX_S or c["diff_s"] > SYNC_DIFF_MAX_S:
            return False
        if c["off_s"] != self.utc_offset_s:       # [CODE FW7-04] the dongle's UTC offset stepped (DST) since the read: the stored difference no longer holds
            return False
        age = ((self.up_ms() - c["ms"] + 2 ** 31) % 2 ** 32) - 2 ** 31         # the firmware's signed 32 bit age
        return -SYNC_CLOCK_AHEAD_MS <= age <= READING_FRESH_MS

    def grid_live_mask_at(self, sod: int) -> int:
        """[CODE r1_grid_live_mask_at] bit i: slot i has a Grid source (bit 0) and is live (runs, or starts within 300 s) at the time of day sod (seconds)."""
        live = self.live_slot_mask(True, sod // 60, sod % 60, self.live.times)
        return sum(1 << i for i in range(K.kSlotCount) if (live >> i) & 1 and (self.live.source[i] & 1))

    def sync_plan(self, clock_ok: bool, diff_s: int) -> "tuple[int, int]":
        """[CODE r1_sync_plan] (reason, slots): a manual sync is REFUSED when a Grid charge slot is live after it (at the NTP time) and was not live before it (at the inverter's own time). FAIL CLOSED: an
        untrusted slot table refuses; when a Grid slot would be live after the sync and the inverter clock was not read within 90 s the sync is refused too; register 232 bit 0 off, or no Grid slot live after
        the sync, allows it whatever the inverter clock reads."""
        times_ok = all(self.slot_start_min(t) >= 0 for t in self.live.times)
        minute, second = self.local_minute_second()
        if not self.slot_table_ok() or not times_ok or minute >= 1440 or second > 59:
            return SH_TABLE_UNKNOWN, 0
        if (self.live.r232 & 1) == 0:
            return SH_NONE, 0
        sod = minute * 60 + second
        after = self.grid_live_mask_at(sod)
        if after == 0:
            return SH_NONE, 0
        if not clock_ok or diff_s < -SYNC_DIFF_MAX_S or diff_s > SYNC_DIFF_MAX_S:
            return SH_CLOCK_UNKNOWN, after
        before = self.grid_live_mask_at((((sod + diff_s) % 86400) + 86400) % 86400)
        fresh = after & ~before & 0x3F
        return (SH_WOULD_RUN, fresh) if fresh else (SH_NONE, 0)

    def manual_clock_sync_blocked(self) -> bool:
        """[CODE r1_sync_blocked, N8 / R_SYNC_REFUSED_LEASE] a clock change moves every TOU slot window: refused during any lease, any open obligation (an owed planned stop or a recovery record too) and while
        the recovery latch is set."""
        return self.r1_obligation_any() or U.urm_latch(self.urm)

    def manual_clock_sync_hold(self) -> bool:
        """[CODE r1_sync_hold, FW3] True = the sync is REFUSED (rt.sync_* say why). Asked last of the button's admission, once per press. Every refusal is one event line (kind SYNC, result REFUSED)."""
        sy = self.sync
        sy.update(held=False, reason=SH_NONE, slots=0)
        reason, slots = self.sync_plan(self.inverter_clock_fresh(), self.inv_clock["diff_s"])
        if reason == SH_NONE:
            return False
        sy.update(held=True, reason=reason, slots=slots)
        if reason == SH_WOULD_RUN:
            d = f"a manual clock sync that would make Grid slot {S.slots_text(slots, 24)} run was refused (offset {self.inv_clock['diff_s']} s); nothing written"
        else:
            d = "a manual clock sync was refused: the state of the Grid slots after it cannot be shown; nothing written"
        self.r1_event("SYNC", "GRID_SLOT_WOULD_RUN" if reason == SH_WOULD_RUN else "INVERTER_CLOCK_UNKNOWN" if reason == SH_CLOCK_UNKNOWN else "SLOT_TABLE_UNKNOWN", "REFUSED", d[:119])
        return True

    def manual_clock_sync_take_hold(self) -> bool:
        """[CODE r1_sync_take_hold] true once after the guard refused (and clears the mark), so the owner text is the guard's and not the legacy one."""
        h = self.sync["held"]
        self.sync["held"] = False
        return h

    @staticmethod
    def manual_clock_sync_hold_text(reason: int, slots: int) -> str:
        """[CODE r1_sync_hold_text] plain ASCII, at most 200 characters: what was refused, why, that nothing was written, and the way on."""
        t = "Manual sync REFUSED - "
        if reason == SH_WOULD_RUN:
            t += ("it would start grid charge slot " + S.slots_text(slots, 24) + ", not running now; nothing written. Automatic clock correction can still change it. Wait for its own start or use the guarded start")   # [CODE FW5-11]
        elif reason == SH_CLOCK_UNKNOWN:
            t += "the inverter clock was not read in the last 90 s, so ECCO cannot tell whether the new time would start grid charging; nothing written; try again in a minute"
        else:
            t += "the inverter's charge schedule was not read in the last 90 s, so ECCO cannot tell whether the new time would start grid charging; nothing written; try again in a minute"
        return t[:200]

    # -- the safety census [CODE the YAML script ecco_safety_census and ecco_restart_request, r1_census_*; FW4-07] ---------------------------------------------------------
    def census(self) -> "tuple[str, bool]":
        """(reason, busy): the first term that applies, '' = nothing owed or in flight. BUSY terms are never overridable (a transaction or an F4 run or an R1 bus operation is writing now); OWED terms can be overridden
        by the owner's armed Restart but keep Safe To Flash OFF. Terms the simulator has no state for (a stuck lock, a register 244 transaction, a fallback profile operation, an operator decision, a durable
        marker on its own, a not yet stored settings, inhibit or ring record) are never true here."""
        m = self.urm
        if self.dp["phase"] in ("STARTING", "ENDING", "RESTORING"):
            return "a Dump to Grid transaction is in progress", True
        if self.fp["phase"] in ("STARTING", "ENDING", "RESTORING"):
            return "a Free Power transaction is in progress", True
        if self.manual_write_in_progress:
            return "an inverter write is in progress", True
        if self.rtc_correction:
            return "an RTC correction is in progress", True
        if F.f4_pending(m.f4):                                  # [CODE r1_census_is_busy / r1_census_busy, FW4-07]
            return "an F4 stop of grid charging is in progress", True
        if self.inflight_r1_operation():
            return "an R1 inverter or storage operation is in progress", True
        if self.dp["snap"] is not None:
            return ("a Dump to Grid lease is active" if (self.dump_active and self.dp["phase"] == "ACTIVE") else "a Dump to Grid restore is owed"), False
        if self.fp["snap"] is not None:
            return "a Free Power lease or restore is owed", False
        if self.lease is not None:
            return ("a Gentle Charge restore is owed" if self.lease_end_pending else "a Gentle Charge lease is active"), False
        if U.urm_latch(m) or self.r1_record_open():             # [CODE r1_census_is_owed / r1_census_owed, FW4-07]
            return "a recovery episode is open (the recovery latch is set)", False
        if self.planned.state == S.PSS_OWED:
            return "a planned stop still owes its baseline re-tick", False
        if m.commit_owed and not m.commit_failed:                 # [CODE r1_commit_pending, FW5-08] a record that is owed and has NOT failed is being stored right now: BUSY, never overridable
            return "an R1 record is being stored", True
        if m.commit_owed:
            return "an R1 record is not stored yet", False
        if self.end_keep["pending"]:
            return "an END AND KEEP GRID STOPPED request is waiting for its F4 run", False
        return "", False

    @staticmethod
    def census_reason_names_loss(reason: str) -> bool:
        """[CODE r1_census_reason_names_loss, FW6-07] the reason text of the override already names what a restart loses (the unstored record, the waiting END AND KEEP request): the suffix is then the short one."""
        return reason in ("an R1 record is not stored yet", "an END AND KEEP GRID STOPPED request is waiting for its F4 run")

    def census_loses(self) -> bool:
        """[CODE r1_census_loses, FW5-08] a restart would LOSE state the boot path cannot rebuild: a record that is not stored (the recovery record is the only one the simulator has) or an END AND KEEP request waiting for F4."""
        return bool(self.urm.commit_owed or self.end_keep["pending"])

    def inflight_r1_operation(self) -> bool:
        """[ASSUMED] the simulator's R1 bus operations complete inside one tick, so none is ever in flight between two ticks."""
        return False

    def native_charge_w(self, reg230_a: int, battery_output_w, pv_w) -> int:
        """[CODE r1_native_charge_w, round 2 HA-05] the native slot charge that already runs (inside the CT estimate, NOT new import): needs a Grid slot running now with a usable table, register 230
        in range, the battery charging above 300 W and PV below 100 W; bounded by the measured charge / 0.95 and by the charger's AC power. Anything missing or NaN counts NO charge."""
        if not self.slot_table_ok() or self.grid_slot_target < 0:
            return 0
        if reg230_a < G.kStepA or reg230_a > G.kMaxCurrentA:
            return 0
        try:
            b, pv = float(battery_output_w), float(pv_w)
        except (TypeError, ValueError):
            return 0
        if b != b or pv != pv or not (b < -float(NATIVE_CHARGE_MIN_W)) or not (pv < float(NATIVE_PV_MAX_W)):
            return 0
        measured = int(-b / 0.95 + 0.5)            # lround of a positive number
        return min(K.charger_ac_w(reg230_a), measured)

    @staticmethod
    def start_floor_a(staged_a) -> int:
        """[CODE r1_start_floor_a] the lease's own minimum current: the staged number (5..185 A); 0, NaN or unusable = the default 120 A; never below the hard floor of 5 A."""
        try:
            a = float(staged_a)
        except (TypeError, ValueError):
            return START_FLOOR_DEFAULT_A
        if a != a or a < 1.0 or a > 65000.0:
            return START_FLOOR_DEFAULT_A
        n = int(a + 0.5)
        return START_FLOOR_HARD_A if n < START_FLOOR_HARD_A else (G.kMaxCurrentA if n > G.kMaxCurrentA else n)

    def gentle_start_safe_a(self, reg230_a: int, battery_output_w, pv_w, staged_min_a) -> int:
        """[CODE r1_gentle_start_safe_a, round 2 HA-05] the Gentle START's i_safe (0 = refused): the import data trusted, the native charge counted, the largest fitting current at least the lease's
        minimum current."""
        if not self.import_trusted:
            return 0
        native = self.native_charge_w(reg230_a, battery_output_w, pv_w)
        i = G.safe_current_a(self.est_w() - native, self.latched_ceiling_w(), 0, G.kMaxCurrentA)
        return i if i >= self.start_floor_a(staged_min_a) else 0

    def start_inputs(self, need_batt: bool = False) -> "S.StartIn":
        """[CODE r1_start_in] the START gate's inputs. FW4-06: the CT counts as trusted for a START only when it also passes FW-070 WITH the FROZEN rule (a CT that has held one value for 90 s is no measurement for ANY
        start, with or without an open charge); the simulator keeps its own stricter term (the import data trusted: telemetry online) next to it. FW4-02: a START that starts grid charging counts the battery
        discharge (need_batt): a missing or stale battery reading refuses it (CT_UNTRUSTED)."""
        est = self.est_w()
        safe = G.safe_current_a(est, self.latched_ceiling_w(), 0, 185) if self.import_trusted else 0
        ct_trusted = bool(self.import_trusted and self.ct_fresh_raise)
        if need_batt and not self.batt_ok():
            ct_trusted = False
        return S.StartIn(latch=U.urm_latch(self.urm), other_lease=self.other_lease or self.fp_active or self.dump_active, skip_active=self.inhibit_active("SKIP_TONIGHT"),
                         hold_active=self.inhibit_active("HOLD_BATTERY"), cut_active=self.inhibit_active("PREPARE_POWER_CUT"),
                         profile_valid=self.profile_valid(), live_match=self.live_match_ok(), supervision=self.sup_state(),
                         supervision_stable=self.sup_stable(), ct_trusted=ct_trusted, safe_start_a=safe)

    # ------------------------------------------------------------------------------------------------------------------------------------
    # the 1 s tick helpers of round 3 and 4
    # ------------------------------------------------------------------------------------------------------------------------------------
    def config_poll_tick(self) -> None:
        """[CODE r1_tick, FW4-10; cfg_block_b_seq] one completed configuration poll per minute while the configuration is online ([ASSUMED] the cadence follows the firmware's 60 s poll interval); the poll counter
        of the last tick is remembered, and two polls after an ECCO write the register 230 of the poll cache is believed again."""
        now = self.clock()
        if self.config_online and now - self.poll_t >= CONFIG_POLL_S:
            self.poll_t = now
            self.poll_seq += 1
        self.poll_seq_seen = self.poll_seq
        if self.cache_dirty and self.poll_seq >= self.dirty_poll_seq + 2:
            self.cache_dirty = False

    def poll_now(self) -> None:
        """[CODE poll_inverter_configuration called by the post-write refresh of every apply] one more completed poll."""
        self.poll_seq += 1
        self.poll_t = self.clock()

    def legacy_writers_report(self) -> None:
        """[CODE the interval at r1_note_write: every ECCO writer is reported for as long as its ownership flag is set] a manual write, a clock correction, a Free Power or a Dump transaction in progress."""
        if (self.manual_write_in_progress or self.rtc_correction or self.fp["phase"] in ("STARTING", "ENDING", "RESTORING")
                or self.dp["phase"] in ("STARTING", "ENDING", "RESTORING")):
            self.note_write()

    # ------------------------------------------------------------------------------------------------------------------------------------
    # publication [CODE r1_publish]
    # ------------------------------------------------------------------------------------------------------------------------------------
    def r1_publish(self) -> None:
        P_ = self.set
        m = self.urm
        rec = m.rec
        now = self.up_ms()
        ps = U.urm_published_state(m)
        armed = self.r1_obligation_any()
        P_("ecco_f4_state", K.F4_STATE[m.f4.state])
        P_("ecco_f4_last_reason", K.F4_REASON[self.f4_last_reason])
        P_("ecco_f4_last_slots", S.slots_text(self.f4_last_slots, 40))
        P_("ecco_f4_last_epoch", self.f4_last_epoch if self.f4_last_epoch else None)
        P_("ecco_recovery_state", K.PUBLISHED_STATE[ps])
        P_("ecco_recovery_required", "on" if (U.urm_latch(m) or rec.state != RS["CLEAR"]) else "off")
        P_("ecco_recovery_reason", K.RECOVERY_REASON[0 if rec.state == RS["CLEAR"] else rec.reason])
        P_("ecco_recovery_result", K.RECOVERY_RESULT[rec.result])
        fault = rec.held_back_mask != 0 or P.recovery_result_blocked(rec.result) or m.f4.state == F.F4_UNCONFIRMED or m.durable_lost
        unresolved = fault and ps != PS["NONE"]
        P_("ecco_recovery_held_back", S.held_back_text(rec.held_back_mask, rec.fault_code, 200))
        P_("ecco_recovery_fault_code", K.reason_name_r1(rec.fault_code) if (unresolved and rec.fault_code) else "NONE")
        P_("ecco_recovery_event_seq", rec.event_seq)
        P_("ecco_recovery_event_epoch", rec.event_epoch if rec.event_epoch else None)
        P_("ecco_recovery_step", self.r1_step_text())
        P_("ecco_recovery_mode", K.URM_MODE[m.mode])
        rd = self.r1_readiness_text()
        P_("ecco_recovery_readiness", rd)
        P_("ecco_recovery_ready", "on" if (rd == "READY" and U.urm_latch(m)) else "off")
        P_("ecco_urm_ready", "on" if (self.profile_valid() and self.live_match_ok() and not m.durable_lost) else "off")
        P_("ecco_recovery_status", self.r1_status_text())
        # profile
        pv = self.profile_valid()
        P_("ecco_fallback_profile_state", PROFILE_STATE_NAME.get(self.profile_cls, "UNREADABLE"))
        P_("ecco_fallback_profile_valid", "on" if pv else "off")
        P_("ecco_fallback_live_match", "on" if (pv and self.live_match_ok()) else "off")
        P_("ecco_fallback_profile_normal_current", self.profile.reg230 if pv else None)
        P_("ecco_fallback_profile_targets", ",".join(str(x) for x in self.profile.reg268_273) if pv else "NONE")
        P_("ecco_fallback_profile_version", f"v2;g={self.profile.generation}" if pv else "NONE")
        P_("ecco_fallback_profile_live_match", self.live_match_text())
        P_("ecco_fallback_profile_summary", self.profile_summary_text())
        P_("ecco_fallback_profile_slots", self.profile_slots_text())
        P_("ecco_fallback_profile_context", self.profile_context_text())
        P_("ecco_r1_contract", K.kContractIdentity)
        # supervision
        sup = self.sup_state()
        P_("ecco_supervision_state", K.SUPERVISION_STATE[sup])
        P_("ecco_supervision_stable", "on" if self.sup_stable() else "off")
        P_("ecco_supervision_supervised_s", int(K.elapsed_ms(now, self.supervised_since_ms) / 1000) if (sup == 1 and self.supervised_since_ms is not None) else 0)
        P_("ecco_supervision_challenge", self.challenge)
        P_("ecco_supervision_challenge_generation", self.challenge_gen)
        P_("ecco_supervision_valid_heartbeat_count", self.valid_hb)
        P_("ecco_supervision_invalid_heartbeat_count", self.invalid_hb)
        P_("ecco_supervision_heartbeat_age", int(K.elapsed_ms(now, self.last_valid_ms) / 1000) if self.have_valid else None)
        P_("ecco_deadman_armed", "on" if armed else "off")
        rem = G.deadman_remaining_s(armed, self.have_valid, now, self.last_valid_ms, self.boot_origin_ms, K.kSupervisionLostMs)
        P_("ecco_deadman_remaining_s", rem if rem >= 0 else None)
        # CT and protection
        P_("ecco_ct_state", K.CT_STATE[self.ct_state])
        P_("ecco_ct_fresh", "on" if self.ct_fresh else "off")
        P_("ecco_ct_age_s", G.ct_age_s(self.ct, now) if self.ct.have else None)
        P_("ecco_import_data_trusted", "on" if self.import_trusted else "off")
        # [CODE FW-075] ON iff a Modbus answer arrived within 30 s: the pump's own bus operations (a durable commit is no answer) or a success of the legacy telemetry poller
        # (r1_legacy_modbus_ok in poll_inverter_telemetry, every 10 s while telemetry is online). The simulator's pump issues no idle read, so the answer here is the legacy poll;
        # link_ok False models an inverter that is silent (no answer of either source).
        if self.link_ok and self.telemetry_online:
            self.link_last_ms = now
        link_on = bool(self.link_ok and self.link_last_ms is not None and K.elapsed_ms(now, self.link_last_ms) <= LINK_OK_WINDOW_S * 1000)
        P_("ecco_inverter_link_ok", "on" if link_on else "off")
        est = self.est_w()
        latched = self.latched_ceiling_w()
        P_("ecco_gate_import_estimate_w", est if self.import_trusted else None)
        P_("ecco_gate_headroom_w", G.gate_headroom_w(est, latched) if self.import_trusted else None)
        P_("ecco_gate_safe_current_a", G.safe_current_a(est, latched, 0, 185) if self.import_trusted else None)
        P_("ecco_gate_last_decision", K.GATE_DECISION[self.gate_decision])
        P_("ecco_gate_last_reason", K.reason_name_r1(self.gate_reason) if self.gate_reason else "NONE")
        P_("ecco_post_raise_watch", "on" if G.watch_active(self.watch, now) else "off")
        P_("ecco_protection_response", K.PROTECTION_RESPONSE[self.prot_out.response])
        # the safety census behind Safe To Flash and the gated Restart [CODE ecco_safety_census, ecco_safe_to_flash, ecco_flash_readiness, FW4-07]
        unsafe, _busy = self.census()
        P_("ecco_safe_to_flash", "on" if not unsafe else "off")
        P_("ecco_flash_readiness", "SAFE - no lease, restore, recovery decision or transaction; every durable marker CLEAR" if not unsafe else "NOT SAFE - " + unsafe)
        # requests, inhibits, planned stop
        P_("ecco_request_ack", self.ack_text or "NONE")
        tokens, _reason = S.start_decide(self.start_inputs())
        P_("ecco_start_inhibit", S.start_tokens_text(tokens, 120))
        owed = self.planned.state == S.PSS_OWED
        P_("ecco_planned_stop_owed", "on" if owed else "off")
        P_("ecco_planned_stop_owed_slots", S.slots_text(self.planned.owed_mask if owed else 0, 24))
        P_("ecco_baseline_tick_overdue", "on" if S.baseline_overdue(self.planned, self.clock_trusted, self.epoch(), K.elapsed_ms(now, self.planned_since_ms) // 1000) else "off")
        P_("ecco_lease_adjustments", self.lease_adjust or "NONE")
        P_("ecco_last_event", self.last_event_text or "NONE")
        # counters
        P_("ecco_counter_f4_runs", m.f4.runs)
        P_("ecco_counter_f4_unconfirmed", m.f4.unconfirmed)
        P_("ecco_counter_recoveries", rec.event_seq)
        P_("ecco_counter_gate_allowed", self.counters["gate_allowed"])
        P_("ecco_counter_gate_held", self.counters["gate_held"])
        P_("ecco_counter_start_inhibits", self.counters["start_inhibits"])
        P_("ecco_counter_unexplained_changes", rec.unexplained_changes)
        P_("ecco_counter_protection_untrusted", self.counters["protection_untrusted"])
