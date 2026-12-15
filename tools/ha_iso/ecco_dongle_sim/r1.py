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
"""
from __future__ import annotations

from ._models import CAP, F, G, K, P, S, U

SECS_UNKNOWN = 0xFFFFFFFF
SLOT_DUE_SOON_S = 300            # [CODE kSlotDueSoonS]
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

    # -- the simulated register file ---------------------------------------------------------------------------------------------------
    def reg_write(self, reg: int, value: int) -> None:
        L = self.live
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
        return self.lease["ceiling_w"] if self.lease else 0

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
            t = self.live.times[i]
            hh, mm = t // 100, t % 100
            if hh > 23 or mm > 59:
                return
            start.append(hh * 60 + mm)
        for i in range(K.kSlotCount):
            s, e = start[i], start[(i + 1) % K.kSlotCount]
            inside = (s <= minute_of_day < e) if e > s else ((minute_of_day >= s or minute_of_day < e) if e < s else False)
            if inside:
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

    def profile_grid_mask(self) -> int:
        if not self.profile_valid():
            return 0
        m = 0
        for i in range(K.kSlotCount):
            if self.profile.reg274_279[i] & 1:
                m |= 1 << i
        return m

    def r1_env(self) -> "U.UrmEnv":
        e = U.UrmEnv(now_ms=self.up_ms(), bus_free=self.bus_free, obligation_open=self.r1_obligation_for_urm(), profile_class=self.profile_cls,
                     profile=self.profile if self.profile is not None else P.FallbackProfileV2(), ct_fresh=self.ct_fresh, ownership_ok=True,
                     import_latest_w=self.latest_w, import_mean30_w=self.mean30_w, tickable_mask=self.tickable_mask, secs_to_slot_end=self.secs_to_slot_end,
                     epoch=self.epoch() if self.clock_trusted else 0, feature_mask=self.feature_mask(), ceiling_latched_w=self.latched_ceiling_w(),
                     ready=self.ready_now, attest=self.arm_on)
        # [CODE r1_env, F-13] the grid state is known and the grid is NOT connected (islanded): no restore raise, no restore read. A source whose urm_model has no such field ignores it.
        e.grid_lost = bool(self.telemetry_online and not self.grid_connected)
        return e

    # -- the states in which the firmware refuses the TOU editor, register 244 and the profile Save [CODE r1_editor_blocked / r1_save_blocked, WS-01, F-08, RN-03] ----------------------
    def r1_editor_blocked(self) -> bool:
        """the recovery latch (an open episode, a lost store, the RAM latch), an F4 run pending or UNCONFIRMED, an owed planned stop, an open recovery record."""
        return U.urm_latch(self.urm) or F.f4_pending(self.urm.f4) or self.planned.state == S.PSS_OWED or self.r1_record_open()

    def r1_save_blocked(self) -> bool:
        """the editor's states and ANY open lease (Gentle, Free Power, Dump): a Save then would store a lease value or the protective state."""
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
        self.slot_facts()
        charge_open = self.r1_obligation_for_urm()
        self.ct_feed(now)
        self.ct_state = G.ct_classify(self.ct, now, charge_open)
        self.ct_fresh = G.ct_fresh_for_raise(self.ct, now, charge_open)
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
        else:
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
            if self.lease is not None:
                self.lease["forced_dec"] += 1
                self.lease_adjust = f"230:{self.original_a}>{PROTECTIVE_FLOOR_A}"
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
                g = G.gate_decide(G.GateIn(kind=G.RK_RETICK_SOURCE, live_a=self.live.r230, target_a=self.live.r230, ct_fresh=self.ct_fresh, bus_quiet=True,
                                           ownership_ok=True, import_latest_w=self.latest_w, import_mean30_w=self.mean30_w,
                                           ceiling_latched_w=self.latched_ceiling_w(), f4_pending=F.f4_pending(self.urm.f4),
                                           latch_set=U.urm_latch(self.urm), grid_active=True))
                self.gate_decision, self.gate_reason = g.decision, g.reason
                if g.decision in (G.GD_ALLOW, G.GD_SIZED):
                    self.live.source[i] |= 1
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
        if not (self.urm.rec.result in (RE["ALREADY_AT_PROFILE"], RE["APPLIED_VERIFIED"]) or (self.profile_cls == U.PC_VALID and self.live_match_ok())):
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
    def fp_start_safe_a(self, requested_w: int, amps_max: int) -> int:
        """[CODE r1_fp_start_safe_a, F-01 / WS-04, cfe3643] the Free Power START check sized to the OVERLAY: the charge it can add (the smaller of the charger's AC power at that current and the slot power)
        plus the house import plus the 500 W margin must fit under min(latched ceiling, 11,000 W); 0 = refused, else the current the overlay may use."""
        if not self.import_trusted or amps_max == 0 or requested_w == 0:
            return 0
        amps = min(amps_max, 185)
        add = min(requested_w, K.charger_ac_w(amps))
        return amps if self.est_w() + add + K.kGateMarginW <= K.effective_ceiling_w(self.latched_ceiling_w()) else 0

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
        if self.fp_start_safe_a(requested, a_req) != 0:
            plan.update(watts=requested, amps=a_req)
            return plan
        w = (requested - 1) // FP_REDUCE_STEP_W * FP_REDUCE_STEP_W
        while w >= FP_REDUCE_FLOOR_W:
            a = fp_start_amps(float(w), volts)
            if self.fp_start_safe_a(w, a) != 0:
                plan.update(watts=w, amps=a, reduced=True)
                return plan
            w -= FP_REDUCE_STEP_W
        return plan

    def fp_start_check(self, watts, volts, other_lease: bool) -> "tuple[str | None, dict]":
        """[CODE r1_fp_start_check] the plan, then the ordinary START inhibits with the plan's current as the headroom argument (0 = refused). The granted power is kept (fp_granted_w; 0 after a
        refusal); a reduction is logged ONCE, when the START is accepted. Returns (refusal name or None, the plan)."""
        plan = self.fp_start_plan(watts, volts)
        si = self.start_inputs_for_legacy()
        si.safe_start_a = plan["amps"]
        _tokens, reason = S.start_decide(si)
        self.fp_requested_w = plan["requested_w"]
        self.fp_granted_w = plan["watts"] if not reason else 0
        if not reason and plan["reduced"]:
            self.r1_event("START", "FREE_POWER_REDUCED", "REDUCED", f"Free Power START reduced to {plan['watts']} W of the {plan['requested_w']} W asked for: the house import leaves no room for more")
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

    def grid_charge_live(self) -> bool:
        """[CODE r1_grid_charge_live, round 2] a Grid charge slot runs now or starts within 5 minutes (register 232 bit 0, a source word with the Grid bit, the slot live). FAIL CLOSED."""
        ok = self.slot_table_ok()
        if ok and (self.live.r232 & 1) == 0:
            return False
        minute, second = self.local_minute_second()
        live = self.live_slot_mask(ok, minute, second, self.live.times)
        return any((live >> i) & 1 and (self.live.source[i] & 1) for i in range(K.kSlotCount))

    def editor_plan(self, slot: int, start_hhmm: int, end_hhmm: int, power_w: int, soc: int, src_grid: bool, grid_enable: bool) -> dict:
        """[CODE r1_editor_plan, round 2 WS-02] what an apply does to a Grid charge that runs now: nothing, a START (a Grid slot that did not run begins to), a target raise, a power raise."""
        L = self.live
        reg230 = L.r230
        live_a = reg230 if (G.kStepA <= reg230 <= G.kMaxCurrentA) else G.kMaxCurrentA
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
        ok = self.slot_table_ok()
        minute, second = self.local_minute_second()
        live_b = self.live_slot_mask(ok, minute, second, L.times)
        live_n = self.live_slot_mask(ok, minute, second, time_a)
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

    def editor_hold(self, slot: int, start_hhmm: int, end_hhmm: int, power_w: int, soc: int, src_grid: bool, grid_enable: bool) -> "tuple[bool, int, bool]":
        """[CODE r1_editor_hold, round 2 WS-02] the guard of the TOU editor, evaluated last in the apply condition, once per press. Returns (held, reason code, raise_pending): held = REFUSED
        (nothing may be written), raise_pending = an allowed raise whose 10 minute watch the apply starts (r1_editor_commit)."""
        p = self.editor_plan(slot, start_hhmm, end_hhmm, power_w, soc, src_grid, grid_enable)
        if p["kind"] == "NONE":
            return False, 0, False
        kind = {"START": G.RK_RETICK_SOURCE, "TARGET": G.RK_RAISE_TARGET_GRID, "POWER": G.RK_RAISE_POWER}[p["kind"]]
        g = G.gate_decide(G.GateIn(kind=kind, live_a=p["live_a"], target_a=p["live_a"], power_old_w=p["power_old_w"], power_new_w=p["power_new_w"], ct_fresh=self.ct_fresh,
                                   bus_quiet=True, ownership_ok=True, import_latest_w=self.latest_w, import_mean30_w=self.mean30_w, ceiling_latched_w=self.latched_ceiling_w(),
                                   f4_pending=F.f4_pending(self.urm.f4), latch_set=U.urm_latch(self.urm), grid_active=True))
        self.gate_decision, self.gate_reason = g.decision, g.reason
        if g.decision in (G.GD_ALLOW, G.GD_SIZED):
            self.counters["gate_allowed"] += 1
            self.r1_event("EDITOR", "RAISE_ALLOWED", p["kind"], "a TOU apply raises grid charging on a running slot: the 10 minute watch follows")
            return False, 0, True
        self.counters["gate_held"] += 1
        reason = g.reason if g.reason else G.R_RAISE_NO_HEADROOM
        self.r1_event("EDITOR", "RAISE_HELD", K.reason_name_r1(reason), "a TOU apply that would start or raise grid charging on a running slot was refused; nothing written")
        return True, reason, False

    @staticmethod
    def editor_hold_text(reason: int) -> str:
        """[CODE r1_editor_hold_text, part F ED-01] plain ASCII, at most 119 characters (the Home Assistant TOU editor keeps the first 120): what was refused, why, that nothing was written, the way on.
        The firmware's refused-STEP and mode-change texts (FW4) are not ported (the port basis is FW2)."""
        why = {G.R_RAISE_CT_UNTRUSTED: "import/battery not fresh", G.R_RAISE_NO_HEADROOM: "no import headroom", G.R_F4_LATCHED: "recovery latch set"}.get(reason, "safe-release gate")
        return ("REJECTED - raises grid charging on a running slot (" + why + "); nothing written. Use the guarded start")[:119]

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

    def start_inputs(self) -> "S.StartIn":
        est = self.est_w()
        safe = G.safe_current_a(est, self.latched_ceiling_w(), 0, 185) if self.import_trusted else 0
        return S.StartIn(latch=U.urm_latch(self.urm), other_lease=self.other_lease or self.fp_active or self.dump_active, skip_active=self.inhibit_active("SKIP_TONIGHT"),
                         hold_active=self.inhibit_active("HOLD_BATTERY"), cut_active=self.inhibit_active("PREPARE_POWER_CUT"),
                         profile_valid=self.profile_valid(), live_match=self.live_match_ok(), supervision=self.sup_state(),
                         supervision_stable=self.sup_stable(), ct_trusted=self.import_trusted, safe_start_a=safe)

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
        P_("ecco_inverter_link_ok", "on" if self.link_ok else "off")
        est = self.est_w()
        latched = self.latched_ceiling_w()
        P_("ecco_gate_import_estimate_w", est if self.import_trusted else None)
        P_("ecco_gate_headroom_w", G.gate_headroom_w(est, latched) if self.import_trusted else None)
        P_("ecco_gate_safe_current_a", G.safe_current_a(est, latched, 0, 185) if self.import_trusted else None)
        P_("ecco_gate_last_decision", K.GATE_DECISION[self.gate_decision])
        P_("ecco_gate_last_reason", K.reason_name_r1(self.gate_reason) if self.gate_reason else "NONE")
        P_("ecco_post_raise_watch", "on" if G.watch_active(self.watch, now) else "off")
        P_("ecco_protection_response", K.PROTECTION_RESPONSE[self.prot_out.response])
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
