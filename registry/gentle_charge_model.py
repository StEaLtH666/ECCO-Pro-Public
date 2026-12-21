#!/usr/bin/env python3
"""Gentle Smart Charging, step S1: the C++-exact Python mirror of the pure core firmware/include/ecco_gentle_charge.h.

The executable specification of the dongle executor `gentle_charge` (register 230 only): the same constants,
enumerations, structs (same fields, same order, same fail-closed defaults) and pure functions (same names, same
integer arithmetic) as the header. registry/tests/test_gentle_charge_core.py proves the header equals this module on
every shared vector (registry/tests/_gentle_charge_vectors.py), runs the property tests on both, and kills mutants of
the header. Nothing here performs Modbus I/O, reads a clock or touches a durable record.

Contract: the owner-approved Gentle Smart Charging design (minimal implementation v3, approved 1 Dec 2026): the lease, the
communication-loss rules, the restore rule and the build brief for this core. Do not add behaviour here that the header lacks (a
test fails).
"""

from dataclasses import dataclass, field

# ---------------------------------------------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------------------------------------------
kRegister = 230
kStepA = 5
kOriginalMinA = 120
kOriginalMaxA = 185
kHardFloorA = 5
kFloorDefaultA = 120
kSlewA = 40
kDwellS = 600
kSettleS = 90
kMaxOrdinaryChanges = 8
kMaxForcedDecreases = 3
kLastHourS = 3600
kTaperPoints = 2
kPlanMaxAgeS = 1200
kTelemetryMaxAgeMs = 90000
kHoldGraceS = 600
kWindowTolS = 120
kMaxWindowAheadS = 20400
kMaxLeaseS = 21000
kImportCeilingDefaultW = 11000
kImportCeilingMinW = 3000
kImportCeilingMaxW = 19000   # the compile-time HARD ENVELOPE (NOT the limit in force: that is min(envelope, the live cap of the stored supply limit, 63 A = 11,000 W at the factory value)); upgrade path in the header and docs/dev/gentle-charge-import-limit.md
kSupplyFuseFactoryA = 63
kSupplyFuseHardMaxA = 100
kSupplyMinVoltageV = 216
kSupplyMarginW = 2000
kImportMarginW = 100
kImportSpikeMarginW = 500
kCurrentPlausibleCa = 12000
kPlateauKneeA = 160
kProtectRetryMax = 3
kChargerAcW185 = 8985
kGridPlausibleW = 30000
kSocJumpUp = 5
kSocFall = 2
kNever = 0xFFFFFFFF
kMarkerMagic = 0x45434356
kRecordSize = 16
kMaxChanges = kMaxOrdinaryChanges + kMaxForcedDecreases
kObservableMinA = 20
kChargingOverFrames = 3
kSlotCount = 6
kSourceNone = 0
kSourceGrid = 1
kSlotMarginMin = 2
kMaxStopCycles = 3
kStopOffW = 300
kStopVerifyWindowS = 90
kStopVerifyTicks = 3
kStopBreachTicks = 2
kResumeQuietS = 300
kResumeTicks = 3
kResumeWatchS = 90
kStopMinDropW = 100
kStopRecordSize = 8
kGoldenNow = 1000000

GENTLE_CHARGE_DATA_TAG = "ecco_gentle_charge_data_v1"
GENTLE_CHARGE_VALID_TAG = "ecco_gentle_charge_valid_v1"
GENTLE_CHARGE_RETRY_TAG = "ecco_gentle_charge_retry_v1"
GENTLE_STOP_DATA_TAG = "ecco_gentle_stop_v1"

kStatusIdle = "Inactive"
kStatusStarting = "STARTING"
kStatusActive = "ACTIVE - VERIFIED OK"
kStatusHolding = "HOLDING - "
kStatusRestoring = "RESTORING"
kStatusEndRequested = "END REQUESTED"
kStatusRestoredOk = "RESTORED OK - original inverter settings verified"
kStatusOperator = "OPERATOR DECISION REQUIRED"
kStatusBlocked = "RECOVERY BLOCKED"
kStatusRejected = "REJECTED - "
kStatusStopOwedLocked = "STOP OWED - lease locked out: Force Restore Original or Accept Current State (arm Gentle Charge Recovery Arm first) hands only the grid-charge source Gentle Charge stopped to the recovery manager (it is never re-ticked); register 230 and the lease record stay untouched"
kStopOwedOperatorTail = "; a grid-charge source Gentle Charge stopped is ALSO owed (arm Gentle Charge Recovery Arm first): Accept Current State hands it to the recovery manager (never re-ticked) and keeps register 230 as it is; Force Restore Original hands it over AND restores register 230 to the original through the safe-release gate"
kStatusStopUnreadable = "STOP RECORD UNREADABLE - check the slot Grid ticks on the inverter display: a stopped grid-charge source may remain; no stop is written until you arm Gentle Charge Recovery Arm and press Force Restore Original (it writes nothing to the inverter)"
kStopTextNone = "NONE"
kStopTextSuspended = "SUSPENDED"
kStopTextAtMinimum = "AT_MINIMUM_NOT_SUSPENDED"
kStopTextResuming = "RESUMING"

M8 = 0xFF
M16 = 0xFFFF
M32 = 0xFFFFFFFF

# ---------------------------------------------------------------------------------------------------------------
# Enumerations (numbers identical to the header)
# ---------------------------------------------------------------------------------------------------------------
R_NONE = 0
R_ACCEPT = 1
R_NO_CHANGE = 2
R_NOT_ACTIVE = 10
R_BUS_BUSY = 11
R_PLAN_STALE = 12
R_PLAN_SEQ = 13
R_TIME_UNTRUSTED = 14
R_TELEMETRY_STALE = 15
R_REGISTER_STALE = 16
R_NOT_MULTIPLE = 17
R_CEILING_BELOW_FLOOR = 18
R_BELOW_FLOOR = 19
R_ABOVE_CEILING = 20
R_NOT_REDUCTION = 21
R_SETTLING = 22
R_DWELL = 23
R_CHANGE_BUDGET = 24
R_FORCED_CAP = 25
R_SLEW = 26
R_LAST_HOUR = 27
R_TAPER = 28
R_FOREIGN = 29
R_IMPORT_STEPDOWN = 30
R_IMPORT_AT_FLOOR = 31
R_FORCED_TARGET = 32
R_STOP_REQUESTED = 33
R_STOP_VERIFIED = 34
R_STOP_NOT_VERIFIED = 36
R_STOP_RESUMED = 37
R_STOP_SOURCE_RESTORED = 38
R_STOP_NO_SLOT = 39
R_RAISE_AFTER_FORCED_CAP = 35
R_START_NOT_ARMED = 40
R_START_OTHER_LEASE = 41
R_START_RESTORE_OWED = 42
R_START_TIME_UNTRUSTED = 43
R_START_TELEMETRY_STALE = 44
R_START_GRID_LOST = 45
R_START_INVERTER_FAULT = 46
R_START_REG210_STALE = 47
R_START_REG230_STALE = 48
R_START_ORIGINAL_RANGE = 49
R_START_NO_PLAN = 50
R_STOP_FOREIGN = 51
R_STOP_WRITE_FAILED = 52
R_STOP_OWED_LOCKED = 53
R_STOP_RECORD_UNREADABLE = 54
R_PLAN_BAD_TARGET = 60
R_PLAN_BAD_TIME = 61
R_PLAN_BAD_LIMITS = 62
R_PLAN_WINDOW_MOVED = 63
R_PLAN_BAD_IMPORT = 64
R_END_OWNER = 70
R_END_LEASE_TIMER = 71
R_END_VERIFY_FAILED = 72
R_END_REBOOT = 73
R_END_TIME_UNTRUSTED = 74
R_END_TELEMETRY_LOST = 75
R_END_SOC_JUMP = 76
R_END_PLAN_LOST = 77
R_END_TARGET_REACHED = 78
R_RESTORE_OWNER = 80
R_RESTORE_HOLD_BOUND = 81
R_RESTORE_CHARGING_OVER = 82
R_RESTORE_IMPORT_OK = 83
R_RESTORE_NO_RISE = 84
R_HOLD_IMPORT_TEST = 85
R_HOLD_CT_UNAVAILABLE = 86
R_CT_BLIND = 87
R_IMPORT_PROTECT_FAILED = 88
kReasonMax = 88

SS_NONE = 0
SS_PENDING = 1
SS_SUSPENDED = 2
SS_AT_MINIMUM = 3
SS_RESUMING = 4
SA_NONE = 0
SA_STOP = 1
SA_UNDO = 2
SA_RESUME = 3
SA_RESTORE = 4
SA_ADOPT = 5
STR_NONE = 0
STR_PENDING = 1
STR_STOPPED = 2
SP_OK = 0
SP_NO_CLOCK = 1
SP_NO_READ = 2
SP_BAD_TABLE = 3
SP_NONE = 4
SP_AMBIGUOUS = 5
SB_NONE = 0
SB_BACKOFF = 1
SB_RETICK = 2
SB_CLEAR = 3
SB_FOREIGN = 4

_REASON_NAMES = {
    R_NONE: "NONE", R_ACCEPT: "OK", R_NO_CHANGE: "NO_CHANGE", R_NOT_ACTIVE: "NOT_ACTIVE", R_BUS_BUSY: "BUS_BUSY",
    R_PLAN_STALE: "PLAN_STALE", R_PLAN_SEQ: "PLAN_SEQ", R_TIME_UNTRUSTED: "TIME_UNTRUSTED",
    R_TELEMETRY_STALE: "TELEMETRY_STALE", R_REGISTER_STALE: "REGISTER_STALE", R_NOT_MULTIPLE: "NOT_MULTIPLE",
    R_CEILING_BELOW_FLOOR: "CEILING_BELOW_FLOOR", R_BELOW_FLOOR: "BELOW_FLOOR", R_ABOVE_CEILING: "ABOVE_CEILING",
    R_NOT_REDUCTION: "NOT_REDUCTION", R_SETTLING: "SETTLING", R_DWELL: "DWELL", R_CHANGE_BUDGET: "CHANGE_BUDGET",
    R_FORCED_CAP: "FORCED_CAP", R_SLEW: "SLEW", R_LAST_HOUR: "LAST_HOUR", R_TAPER: "TAPER", R_FOREIGN: "FOREIGN",
    R_IMPORT_STEPDOWN: "IMPORT_STEPDOWN", R_IMPORT_AT_FLOOR: "IMPORT_AT_FLOOR",
    R_FORCED_TARGET: "FORCED_TARGET", R_RAISE_AFTER_FORCED_CAP: "RAISE_AFTER_FORCED_CAP",
    R_STOP_REQUESTED: "STOP_REQUESTED", R_STOP_VERIFIED: "STOP_VERIFIED", R_STOP_NOT_VERIFIED: "STOP_NOT_VERIFIED",
    R_STOP_RESUMED: "STOP_RESUMED", R_STOP_SOURCE_RESTORED: "STOP_SOURCE_RESTORED", R_STOP_NO_SLOT: "STOP_NO_SLOT",
    R_STOP_FOREIGN: "STOP_FOREIGN", R_STOP_WRITE_FAILED: "STOP_WRITE_FAILED",
    R_STOP_OWED_LOCKED: "STOP_OWED_LOCKED", R_STOP_RECORD_UNREADABLE: "STOP_RECORD_UNREADABLE",
    R_START_NOT_ARMED: "START_NOT_ARMED", R_START_OTHER_LEASE: "START_OTHER_LEASE",
    R_START_RESTORE_OWED: "START_RESTORE_OWED", R_START_TIME_UNTRUSTED: "START_TIME_UNTRUSTED",
    R_START_TELEMETRY_STALE: "START_TELEMETRY_STALE", R_START_GRID_LOST: "START_GRID_LOST",
    R_START_INVERTER_FAULT: "START_INVERTER_FAULT", R_START_REG210_STALE: "START_REG210_STALE",
    R_START_REG230_STALE: "START_REG230_STALE", R_START_ORIGINAL_RANGE: "START_ORIGINAL_RANGE",
    R_START_NO_PLAN: "START_NO_PLAN", R_PLAN_BAD_TARGET: "PLAN_BAD_TARGET", R_PLAN_BAD_TIME: "PLAN_BAD_TIME",
    R_PLAN_BAD_LIMITS: "PLAN_BAD_LIMITS", R_PLAN_WINDOW_MOVED: "PLAN_WINDOW_MOVED", R_PLAN_BAD_IMPORT: "PLAN_BAD_IMPORT",
    R_END_OWNER: "END_OWNER", R_END_LEASE_TIMER: "END_LEASE_TIMER", R_END_VERIFY_FAILED: "END_VERIFY_FAILED",
    R_END_REBOOT: "END_REBOOT", R_END_TIME_UNTRUSTED: "END_TIME_UNTRUSTED", R_END_TELEMETRY_LOST: "END_TELEMETRY_LOST",
    R_END_SOC_JUMP: "END_SOC_JUMP", R_END_PLAN_LOST: "END_PLAN_LOST", R_END_TARGET_REACHED: "END_TARGET_REACHED",
    R_RESTORE_OWNER: "RESTORE_OWNER", R_RESTORE_HOLD_BOUND: "RESTORE_HOLD_BOUND",
    R_RESTORE_CHARGING_OVER: "RESTORE_CHARGING_OVER", R_RESTORE_IMPORT_OK: "RESTORE_IMPORT_OK",
    R_RESTORE_NO_RISE: "RESTORE_NO_RISE", R_HOLD_IMPORT_TEST: "HOLD_IMPORT_TEST",
    R_HOLD_CT_UNAVAILABLE: "HOLD_CT_UNAVAILABLE", R_CT_BLIND: "CT_BLIND", R_IMPORT_PROTECT_FAILED: "IMPORT_PROTECT_FAILED",
}


def reason_name(code):
    return _REASON_NAMES.get(code, "UNKNOWN")


LS_IDLE = 0
LS_STARTING = 1
LS_ACTIVE = 2
LS_HOLDING = 3
LS_RESTORING = 4
LS_OPERATOR = 5
LS_BLOCKED = 6
kInvalidState = 0xFF

EV_START = 0
EV_START_VERIFIED = 1
EV_HOLD = 2
EV_RESTORE = 3
EV_RESTORE_VERIFIED = 4
EV_FOREIGN = 5
EV_RESTORE_LOCKOUT = 6
EV_ACCEPT = 7
EV_FORCE_RESTORE = 8
EV_METADATA_CORRUPT = 9
EV_BOOT_OPEN = 10
EV_BOOT_OPERATOR = 11

DEC_OK = 0
DEC_WRONG_SIZE = 1
DEC_BAD_FLAG = 2
DEC_BAD_ORIGINAL = 3
DEC_BAD_EVIDENCE = 4
DEC_BAD_COUNT = 5
DEC_BAD_REASON = 6
DEC_BAD_END = 7

MK_CLEAR = 0
MK_RESTORE_REQUIRED = 1
MK_PENDING_CLEAR = 2
MK_MALFORMED = 3

LOAD_OK = 0
LOAD_ABSENT = 1
LOAD_WRONG_SIZE = 2
LOAD_READ_ERROR = 3

BOOT_NONE = 0
BOOT_CLEAR_ONLY = 1
BOOT_RESTORE = 2
BOOT_OPERATOR = 3
BOOT_BLOCKED = 4

CL_COMMS = 0
CL_ORIGINAL = 1
CL_OWNED = 2
CL_FOREIGN = 3

RT_BACKOFF = 0
RT_SKIP_WRITE = 1
RT_WRITE = 2
RT_OPERATOR = 3

SRC_PLAN = 0
SRC_IMPORT = 1

PW_WRITE = 0
PW_FOREIGN = 1
PW_ABORT = 2
PW_ALREADY = 3

VF_OK = 0
VF_MISMATCH = 1
VF_NO_ANSWER = 2

RV_OK = 0
RV_RETRY = 1
RV_LOCKOUT = 2
RV_NO_ANSWER = 3

G_RESTORE = 0
G_HOLD = 1

A_NONE = 0
A_RESTORE = 1
A_HOLD = 2


# ---------------------------------------------------------------------------------------------------------------
# Structs (same fields, same order, same fail-closed defaults as the header)
# ---------------------------------------------------------------------------------------------------------------
@dataclass
class GentleChargeData:
    end_epoch: int = 0
    active_persisted: int = 0
    restore_requested: int = 0
    reg230_original: int = 0
    reg230_intended: int = 0
    reg230_pending: int = 0
    reg230_readback: int = 0
    changes: int = 0
    last_reason: int = 0


@dataclass
class Evidence:
    o: int = 0
    v: int = 0
    p: int = 0
    q: int = 0


@dataclass
class BootIn:
    marker_load: int = LOAD_READ_ERROR
    marker_magic: int = 0
    marker_state: int = 0xFF
    data_load: int = LOAD_READ_ERROR
    data_status: int = DEC_WRONG_SIZE
    retry_operator_needed: bool = False


@dataclass
class StartIn:
    armed: bool = False
    other_lease_or_owed: bool = True
    gentle_restore_owed: bool = True
    time_trusted: bool = False
    telemetry_fresh: bool = False
    grid_connected: bool = False
    inverter_fault: bool = True
    reg210_fresh: bool = False
    reg230_fresh: bool = False
    reg230_a: int = 0
    plan_valid: bool = False


@dataclass
class PlanIn:
    target_soc: int = 0
    aim_epoch: int = 0
    window_end_epoch: int = 0
    ceiling_a: int = 0
    floor_a: int = 0
    request_a: int = 0
    seq: int = 0
    import_ceiling_w: int = 0
    time_trusted: bool = False
    now_epoch: int = 0
    last_seq: int = kNever
    latched_window_end: int = 0
    supply_cap_w: int = kImportCeilingDefaultW  # context: the LIVE import cap of the stored supply limit (default: the factory 63 A cap of 11,000 W); the glue always sets it


@dataclass
class RequestIn:
    lease_state: int = LS_IDLE
    src: int = SRC_PLAN
    request_a: int = 0
    orig_a: int = 0
    v_a: int = 0
    max_a: int = 0
    floor_a: int = 0
    plan_ceiling_a: int = 0
    plan_floor_a: int = 0
    reg210_fresh: bool = False
    reg210_a: int = 0
    time_trusted: bool = False
    soc_fresh: bool = False
    bus_ok: bool = False
    plan_age_s: int = kNever
    plan_seq: int = 0
    last_eval_seq: int = kNever
    since_last_write_s: int = 0
    ordinary_writes: int = kMaxOrdinaryChanges
    forced_writes: int = kMaxForcedDecreases
    now_epoch: int = 0
    aim_epoch: int = 0
    soc: int = 0
    target_soc: int = 100


@dataclass
class RequestOut:
    reason: int = R_NOT_ACTIVE
    forced: bool = False


@dataclass
class WriteOp:
    valid: bool = False
    address: int = 0
    count: int = 0
    value: int = 0


@dataclass
class ImportStep:
    request_a: int = 0
    reason: int = R_NONE


@dataclass
class GateIn:
    owner: bool = False
    charging_over: bool = False
    time_trusted: bool = False
    now_epoch: int = 0
    end_epoch: int = kNever
    lease_age_s: int = 0
    ct_ok: bool = False
    grid_mean_w: int = 0
    grid_latest_w: int = 0
    ceiling_w: int = kImportCeilingDefaultW
    orig_a: int = 0
    in_force_a: int = 0
    bound_s: int = kMaxLeaseS


@dataclass
class GateOut:
    action: int = G_HOLD
    reason: int = R_HOLD_CT_UNAVAILABLE


@dataclass
class TickIn:
    state: int = LS_IDLE
    owner_end: bool = False
    reboot_open: bool = False
    time_trusted: bool = False
    now_epoch: int = 0
    end_epoch: int = kNever
    lease_age_s: int = 0
    plan_age_s: int = kNever
    telemetry_ok: bool = False
    soc_jump: bool = False
    target_reached: bool = False
    charging_over: bool = False
    verify_failed: bool = False
    ct_ok: bool = False
    grid_mean_w: int = 0
    grid_latest_w: int = 0
    ceiling_w: int = kImportCeilingDefaultW
    orig_a: int = 0
    in_force_a: int = 0
    bound_s: int = kMaxLeaseS


@dataclass
class TickOut:
    next_state: int = LS_IDLE
    action: int = A_NONE
    cause: int = R_NONE
    gate_reason: int = R_NONE


# ---------------------------------------------------------------------------------------------------------------
# Small arithmetic helpers
# ---------------------------------------------------------------------------------------------------------------
@dataclass
class SlotTable:
    t1: int = 0xFFFF
    t2: int = 0xFFFF
    t3: int = 0xFFFF
    t4: int = 0xFFFF
    t5: int = 0xFFFF
    t6: int = 0xFFFF
    s1: int = 0xFFFF
    s2: int = 0xFFFF
    s3: int = 0xFFFF
    s4: int = 0xFFFF
    s5: int = 0xFFFF
    s6: int = 0xFFFF


@dataclass
class SlotPick:
    status: int = SP_NO_READ
    slot: int = 0


@dataclass
class StopWriteOp:
    valid: bool = False
    slot: int = 0
    value: int = 0


@dataclass
class GentleStopData:
    state: int = 0
    slot: int = 0
    prior: int = 0
    ours: int = 0
    seq: int = 0
    crc: int = 0


@dataclass
class StopIn:
    state: int = SS_NONE
    lease_state: int = 0
    ending: bool = False
    bus_ok: bool = False
    ct_ok: bool = False
    time_trusted: bool = False
    bp_fresh: bool = False
    breach: bool = False
    forced_writes: int = 0
    cycles: int = 0
    breach_ticks: int = 0
    ok_ticks: int = 0
    age_s: int = kNever
    charge_w: int = 0
    import_w: int = 0
    pre_import_w: int = 0
    pre_a: int = 0
    in_force_a: int = 0
    ceiling_w: int = kImportCeilingDefaultW


@dataclass
class StopOut:
    action: int = SA_NONE
    next_state: int = SS_NONE
    breach_ticks: int = 0
    ok_ticks: int = 0
    reason: int = R_NONE


def elapsed_ms(now_ms, then_ms):
    return (now_ms - then_ms) & M32


def fresh(now_ms, last_ms, max_ms):
    return last_ms != 0 and elapsed_ms(now_ms, last_ms) <= max_ms


def floor5(a):
    return (a - a % kStepA) & M16


def imin16(a, b):
    return a if a < b else b


def imax16(a, b):
    return a if a > b else b


def valid_amps(a, lo, hi):
    return a >= lo and a <= hi and a % kStepA == 0


def charger_ac_w(a):
    return (a * kChargerAcW185 + 92) // 185


def effective_floor(staged_a, plan_floor_a):
    return imax16(kHardFloorA, imax16(kFloorDefaultA if staged_a == 0 else staged_a, plan_floor_a))


def protective_floor(staged_a):
    return imax16(kHardFloorA, kFloorDefaultA if staged_a == 0 else staged_a)


def effective_ceiling(max_a, orig_a, reg210_a, plan_ceiling_a):
    if not valid_amps(orig_a, kOriginalMinA, kOriginalMaxA):
        return 0
    c = imin16(max_a, imin16(orig_a, reg210_a))
    if plan_ceiling_a != 0:
        c = imin16(c, plan_ceiling_a)
    return floor5(c)


def soc_jump(prev, now):
    return now > 100 or now > prev + kSocJumpUp or prev > now + kSocFall


def import_ceiling_latch(plan_w):
    return kImportCeilingDefaultW if plan_w == 0 else plan_w


# ---------------------------------------------------------------------------------------------------------------
# Lease states
# ---------------------------------------------------------------------------------------------------------------
def transition(state, event):
    if event == EV_START:
        return LS_STARTING if state == LS_IDLE else kInvalidState
    if event == EV_START_VERIFIED:
        return LS_ACTIVE if state == LS_STARTING else kInvalidState
    if event == EV_HOLD:
        return LS_HOLDING if state in (LS_STARTING, LS_ACTIVE) else kInvalidState
    if event == EV_RESTORE:
        return LS_RESTORING if state in (LS_STARTING, LS_ACTIVE, LS_HOLDING, LS_RESTORING) else kInvalidState
    if event == EV_RESTORE_VERIFIED:
        return LS_IDLE if state == LS_RESTORING else kInvalidState
    if event == EV_FOREIGN:
        return LS_OPERATOR if state in (LS_STARTING, LS_ACTIVE, LS_HOLDING, LS_RESTORING) else kInvalidState
    if event == EV_RESTORE_LOCKOUT:
        return LS_OPERATOR if state == LS_RESTORING else kInvalidState
    if event == EV_ACCEPT:
        return LS_IDLE if state == LS_OPERATOR else kInvalidState
    if event == EV_FORCE_RESTORE:
        return LS_RESTORING if state == LS_OPERATOR else kInvalidState
    if event == EV_METADATA_CORRUPT:
        return LS_BLOCKED if state <= LS_BLOCKED else kInvalidState
    if event == EV_BOOT_OPEN:
        return LS_ACTIVE if state == LS_IDLE else kInvalidState
    if event == EV_BOOT_OPERATOR:
        return LS_OPERATOR if state == LS_IDLE else kInvalidState
    return kInvalidState


_STATUS_PREFIX = {
    LS_IDLE: kStatusIdle, LS_STARTING: kStatusStarting, LS_ACTIVE: kStatusActive, LS_HOLDING: kStatusHolding,
    LS_RESTORING: kStatusRestoring, LS_OPERATOR: kStatusOperator, LS_BLOCKED: kStatusBlocked,
}


def status_prefix(state):
    return _STATUS_PREFIX.get(state, kStatusBlocked)


# ---------------------------------------------------------------------------------------------------------------
# The record and the evidence set
# ---------------------------------------------------------------------------------------------------------------
def ev_start(o):
    return Evidence(o, o, o, 0)


def ev_before_write(e, p):
    return Evidence(e.o, e.v, p, e.q)


def ev_after_verify(e):
    return Evidence(e.o, e.p, e.p, e.q)


def ev_readback(e, q):
    return Evidence(e.o, e.v, e.p, q)


def make_record(end_epoch, active, restore_requested, e, changes, last_reason):
    return GentleChargeData(end_epoch, 1 if active else 0, 1 if restore_requested else 0, e.o, e.v, e.p, e.q,
                            changes, last_reason)


def evidence_of(d):
    return Evidence(d.reg230_original, d.reg230_intended, d.reg230_pending, d.reg230_readback)


def validate(d):
    if d.active_persisted > 1 or d.restore_requested > 1:
        return DEC_BAD_FLAG
    if not valid_amps(d.reg230_original, kOriginalMinA, kOriginalMaxA):
        return DEC_BAD_ORIGINAL
    if not valid_amps(d.reg230_intended, kHardFloorA, d.reg230_original) or \
            not valid_amps(d.reg230_pending, kHardFloorA, d.reg230_original):
        return DEC_BAD_EVIDENCE
    if d.changes > kMaxChanges:
        return DEC_BAD_COUNT
    if d.last_reason > kReasonMax:
        return DEC_BAD_REASON
    if d.end_epoch == 0:
        return DEC_BAD_END
    return DEC_OK


def encode(d):
    """The 16-byte little-endian image."""
    return bytes([d.end_epoch & M8, (d.end_epoch >> 8) & M8, (d.end_epoch >> 16) & M8, (d.end_epoch >> 24) & M8,
                  d.active_persisted & M8, d.restore_requested & M8,
                  d.reg230_original & M8, (d.reg230_original >> 8) & M8,
                  d.reg230_intended & M8, (d.reg230_intended >> 8) & M8,
                  d.reg230_pending & M8, (d.reg230_pending >> 8) & M8,
                  d.reg230_readback & M8, (d.reg230_readback >> 8) & M8,
                  d.changes & M8, d.last_reason & M8])


def decode(b):
    """(status, record). A wrong size gives a zero record; otherwise the fields as stored and validate()'s status."""
    if b is None or len(b) != kRecordSize:
        return DEC_WRONG_SIZE, GentleChargeData()
    d = GentleChargeData(
        end_epoch=b[0] | (b[1] << 8) | (b[2] << 16) | (b[3] << 24),
        active_persisted=b[4], restore_requested=b[5],
        reg230_original=b[6] | (b[7] << 8), reg230_intended=b[8] | (b[9] << 8),
        reg230_pending=b[10] | (b[11] << 8), reg230_readback=b[12] | (b[13] << 8),
        changes=b[14], last_reason=b[15])
    return validate(d), d


# ---------------------------------------------------------------------------------------------------------------
# Marker and boot
# ---------------------------------------------------------------------------------------------------------------
def decode_marker(magic, state):
    if magic != kMarkerMagic:
        return MK_MALFORMED
    if state == 0:
        return MK_CLEAR
    if state == 1:
        return MK_RESTORE_REQUIRED
    if state == 2:
        return MK_PENDING_CLEAR
    return MK_MALFORMED


def boot_decide(b):
    if b.marker_load == LOAD_ABSENT:
        return BOOT_NONE
    if b.marker_load != LOAD_OK:
        return BOOT_BLOCKED
    mk = decode_marker(b.marker_magic, b.marker_state)
    if mk == MK_MALFORMED:
        return BOOT_BLOCKED
    if mk == MK_CLEAR:
        return BOOT_NONE
    if mk == MK_PENDING_CLEAR:
        return BOOT_CLEAR_ONLY
    if b.data_load != LOAD_OK or b.data_status != DEC_OK:
        return BOOT_BLOCKED
    if b.retry_operator_needed:
        return BOOT_OPERATOR
    return BOOT_RESTORE


# ---------------------------------------------------------------------------------------------------------------
# Restore classifier
# ---------------------------------------------------------------------------------------------------------------
def classify_restore(read_ok, live, e):
    if not read_ok:
        return CL_COMMS
    if live == e.o:
        return CL_ORIGINAL
    if live == e.v or live == e.p or (e.q != 0 and live == e.q):
        return CL_OWNED
    return CL_FOREIGN


def restore_route(classification):
    if classification == CL_COMMS:
        return RT_BACKOFF
    if classification == CL_ORIGINAL:
        return RT_SKIP_WRITE
    if classification == CL_OWNED:
        return RT_WRITE
    return RT_OPERATOR


# ---------------------------------------------------------------------------------------------------------------
# Start and plan
# ---------------------------------------------------------------------------------------------------------------
def start_check(s):
    if not s.armed:
        return R_START_NOT_ARMED
    if s.other_lease_or_owed:
        return R_START_OTHER_LEASE
    if s.gentle_restore_owed:
        return R_START_RESTORE_OWED
    if not s.time_trusted:
        return R_START_TIME_UNTRUSTED
    if not s.telemetry_fresh:
        return R_START_TELEMETRY_STALE
    if not s.grid_connected:
        return R_START_GRID_LOST
    if s.inverter_fault:
        return R_START_INVERTER_FAULT
    if not s.reg210_fresh:
        return R_START_REG210_STALE
    if not s.reg230_fresh:
        return R_START_REG230_STALE
    if not valid_amps(s.reg230_a, kOriginalMinA, kOriginalMaxA):
        return R_START_ORIGINAL_RANGE
    if not s.plan_valid:
        return R_START_NO_PLAN
    return R_ACCEPT


def plan_check(p):
    if not p.time_trusted:
        return R_TIME_UNTRUSTED
    if p.seq <= p.last_seq:
        return R_PLAN_SEQ
    if p.target_soc < 1 or p.target_soc > 100:
        return R_PLAN_BAD_TARGET
    if p.aim_epoch == 0 or p.window_end_epoch <= p.now_epoch or \
            p.window_end_epoch > p.now_epoch + kMaxWindowAheadS or p.aim_epoch > p.window_end_epoch:
        return R_PLAN_BAD_TIME
    if p.latched_window_end != 0:
        d = (p.window_end_epoch - p.latched_window_end) if p.window_end_epoch > p.latched_window_end \
            else (p.latched_window_end - p.window_end_epoch)
        if d > kWindowTolS:
            return R_PLAN_WINDOW_MOVED
    if (p.ceiling_a != 0 and not valid_amps(p.ceiling_a, kHardFloorA, kOriginalMaxA)) or \
            (p.floor_a != 0 and not valid_amps(p.floor_a, kHardFloorA, kOriginalMaxA)) or \
            (p.ceiling_a != 0 and p.floor_a != 0 and p.floor_a > p.ceiling_a):
        return R_PLAN_BAD_LIMITS
    if p.import_ceiling_w != 0 and (p.import_ceiling_w < kImportCeilingMinW or p.import_ceiling_w > min(p.supply_cap_w, kImportCeilingMaxW)):
        return R_PLAN_BAD_IMPORT
    return R_ACCEPT


def plan_lost(plan_age_s):
    return plan_age_s > kPlanMaxAgeS


# ---------------------------------------------------------------------------------------------------------------
# A change
# ---------------------------------------------------------------------------------------------------------------
def check_request(r):
    o = RequestOut()
    if r.src != SRC_PLAN and r.src != SRC_IMPORT:
        return o
    if (r.lease_state not in (LS_ACTIVE, LS_HOLDING, LS_RESTORING)) if r.src == SRC_IMPORT else (r.lease_state != LS_ACTIVE):
        return o
    if not r.bus_ok:
        o.reason = R_BUS_BUSY
        return o
    if r.src == SRC_IMPORT:
        if r.request_a % kStepA != 0:
            o.reason = R_NOT_MULTIPLE
            return o
        pf = protective_floor(r.floor_a)
        if r.request_a < pf:
            o.reason = R_BELOW_FLOOR
            return o
        if r.request_a >= r.v_a:
            o.reason = R_NOT_REDUCTION
            return o
        if r.forced_writes > kMaxForcedDecreases - 1:
            o.reason = R_FORCED_CAP
            return o
        if r.forced_writes == kMaxForcedDecreases - 1 and r.request_a != pf:
            o.reason = R_FORCED_TARGET
            return o
        o.reason = R_ACCEPT
        o.forced = True
        return o
    if not r.time_trusted:
        o.reason = R_TIME_UNTRUSTED
        return o
    if not r.soc_fresh:
        o.reason = R_TELEMETRY_STALE
        return o
    if not r.reg210_fresh:
        o.reason = R_REGISTER_STALE
        return o
    if r.plan_age_s > kPlanMaxAgeS:
        o.reason = R_PLAN_STALE
        return o
    if r.plan_seq <= r.last_eval_seq:
        o.reason = R_PLAN_SEQ
        return o
    if r.request_a % kStepA != 0:
        o.reason = R_NOT_MULTIPLE
        return o
    lo = effective_floor(r.floor_a, r.plan_floor_a)
    hi = effective_ceiling(r.max_a, r.orig_a, r.reg210_a, r.plan_ceiling_a)
    if hi < lo:
        o.reason = R_CEILING_BELOW_FLOOR
        return o
    if r.request_a < lo:
        o.reason = R_BELOW_FLOOR
        return o
    if r.request_a > hi:
        o.reason = R_ABOVE_CEILING
        return o
    if r.request_a == r.v_a:
        o.reason = R_NO_CHANGE
        return o
    hi210 = floor5(imin16(r.orig_a, r.reg210_a))
    forced = r.v_a > hi210
    if forced:
        if r.request_a != hi:
            o.reason = R_FORCED_TARGET
            return o
        if r.since_last_write_s < kSettleS:
            o.reason = R_SETTLING
            return o
        if r.forced_writes >= kMaxForcedDecreases - 1:
            o.reason = R_FORCED_CAP
            return o
        o.reason = R_ACCEPT
        o.forced = True
        return o
    if r.request_a > r.v_a and r.forced_writes >= kMaxForcedDecreases:
        o.reason = R_RAISE_AFTER_FORCED_CAP
        return o
    if r.since_last_write_s < kDwellS:
        o.reason = R_DWELL
        return o
    if r.ordinary_writes >= kMaxOrdinaryChanges:
        o.reason = R_CHANGE_BUDGET
        return o
    step = r.request_a - r.v_a
    if step > kSlewA:
        o.reason = R_SLEW
        return o
    if r.request_a < r.v_a and r.now_epoch + kLastHourS >= r.aim_epoch:
        o.reason = R_LAST_HOUR
        return o
    if r.target_soc - r.soc <= kTaperPoints:
        o.reason = R_TAPER
        return o
    o.reason = R_ACCEPT
    return o


def write_op(value, orig_a):
    w = WriteOp()
    if not valid_amps(orig_a, kOriginalMinA, kOriginalMaxA) or not valid_amps(value, kHardFloorA, orig_a):
        return w
    w.valid = True
    w.address = kRegister
    w.count = 1
    w.value = value
    return w


def prewrite_check(read_ok, live, v, p):
    if not read_ok:
        return PW_ABORT
    if live == v:
        return PW_WRITE
    if p >= kHardFloorA and live == p:
        return PW_ALREADY
    return PW_FOREIGN


def verify_check(read_ok, readback, p):
    if not read_ok:
        return VF_NO_ANSWER
    return VF_OK if readback == p else VF_MISMATCH


def restore_verify(read_ok, readback, orig_a, prior_mismatches):
    if not read_ok:
        return RV_NO_ANSWER
    if readback == orig_a:
        return RV_OK
    return RV_RETRY if prior_mismatches == 0 else RV_LOCKOUT


# ---------------------------------------------------------------------------------------------------------------
# The import rule
# ---------------------------------------------------------------------------------------------------------------
def ct_plausible(ct_ok, mean_w):
    return ct_ok and mean_w > -kGridPlausibleW and mean_w < kGridPlausibleW


def import_latest_w(ct_w, cur_ok, cur_ca):
    if not cur_ok or cur_ca <= 0 or cur_ca >= kCurrentPlausibleCa:
        return ct_w
    w = (cur_ca * kSupplyMinVoltageV) // 100
    return w if w > ct_w else ct_w


def expected_drop_w(from_a, to_a):
    f = from_a if from_a < kPlateauKneeA else kPlateauKneeA
    return charger_ac_w(f) - charger_ac_w(to_a) if f > to_a else 0


def decrease_target(excess_w, v_a, floor_a):
    if excess_w <= 0 or v_a < floor_a + kStepA:
        return 0
    start = v_a if v_a < kPlateauKneeA else kPlateauKneeA
    need = (excess_w * 185 + (kChargerAcW185 - 1)) // kChargerAcW185
    tt = start - need
    if tt <= floor_a:
        return floor_a
    return tt - tt % kStepA


def import_protect(ct_ok, mean_w, latest_w, ceiling_w, v_a, floor_a, forced_writes, since_write_s, drop_w):
    s = ImportStep()
    if not ct_plausible(ct_ok, mean_w) or latest_w <= -kGridPlausibleW or latest_w >= kGridPlausibleW:
        return s
    c = ceiling_w
    if mean_w <= c and latest_w <= c + kImportSpikeMarginW:
        return s
    settling = since_write_s < kSettleS
    e = mean_w if mean_w > latest_w else latest_w
    if settling:
        e -= drop_w
    if e <= c + (kImportMarginW if settling else 0):
        return s
    if v_a < floor_a + kStepA:
        s.reason = R_IMPORT_AT_FLOOR
        return s
    if forced_writes >= kMaxForcedDecreases:
        s.reason = R_FORCED_CAP
        return s
    s.request_a = floor_a if forced_writes == kMaxForcedDecreases - 1 else decrease_target(e - c, v_a, floor_a)
    s.reason = R_IMPORT_STEPDOWN
    return s


def restore_import_ok(ct_ok, mean_w, ceiling_w, orig_a, in_force_a):
    if not ct_plausible(ct_ok, mean_w):
        return False
    rise = charger_ac_w(orig_a) - charger_ac_w(in_force_a) if orig_a > in_force_a else 0
    return mean_w + rise + kImportMarginW <= ceiling_w


# ---------------------------------------------------------------------------------------------------------------
# End, hold and restore
# ---------------------------------------------------------------------------------------------------------------
def lease_bound_s(start_epoch, end_epoch):
    if start_epoch == 0:
        return kNever
    if end_epoch <= start_epoch:
        return 0
    d = (end_epoch - start_epoch) & M32
    return d if d < kMaxLeaseS else kMaxLeaseS


def slot_end_reached(time_trusted, now_epoch, end_epoch, lease_age_s, bound_s):
    return (time_trusted and now_epoch >= end_epoch) or (not time_trusted and lease_age_s >= bound_s)


def bound_reached(time_trusted, now_epoch, end_epoch, lease_age_s, bound_s):
    return slot_end_reached(time_trusted, now_epoch, end_epoch, lease_age_s, bound_s) or lease_age_s >= kMaxLeaseS


def restore_gate(g):
    o = GateOut()
    if g.owner:
        o.action, o.reason = G_RESTORE, R_RESTORE_OWNER
        return o
    if slot_end_reached(g.time_trusted, g.now_epoch, g.end_epoch, g.lease_age_s, g.bound_s):
        o.action, o.reason = G_RESTORE, R_RESTORE_HOLD_BOUND
        return o
    if g.charging_over:
        o.action, o.reason = G_RESTORE, R_RESTORE_CHARGING_OVER
        return o
    if g.orig_a != 0 and g.in_force_a >= g.orig_a:
        o.action, o.reason = G_RESTORE, R_RESTORE_NO_RISE
        return o
    est_w = g.grid_latest_w if g.grid_latest_w > g.grid_mean_w else g.grid_mean_w
    if restore_import_ok(g.ct_ok, est_w, g.ceiling_w, g.orig_a, g.in_force_a):
        o.action, o.reason = G_RESTORE, R_RESTORE_IMPORT_OK
        return o
    o.action = G_HOLD
    o.reason = R_HOLD_IMPORT_TEST if ct_plausible(g.ct_ok, est_w) else R_HOLD_CT_UNAVAILABLE
    return o


def end_trigger(t):
    if t.owner_end:
        return R_END_OWNER
    if bound_reached(t.time_trusted, t.now_epoch, t.end_epoch, t.lease_age_s, t.bound_s):
        return R_END_LEASE_TIMER
    if t.verify_failed:
        return R_END_VERIFY_FAILED
    if t.reboot_open:
        return R_END_REBOOT
    if not t.time_trusted:
        return R_END_TIME_UNTRUSTED
    if not t.telemetry_ok:
        return R_END_TELEMETRY_LOST
    if t.soc_jump:
        return R_END_SOC_JUMP
    if plan_lost(t.plan_age_s):
        return R_END_PLAN_LOST
    if t.target_reached:
        return R_END_TARGET_REACHED
    return R_NONE


def tick_decide(t):
    # HOLDING and RESTORING have an end already in force: every tick runs the gate again (a restore that is retried, or found owed at
    # boot after a power cut, is gated like the first attempt). owner_end there means "the end's durable cause is the owner's END".
    o = TickOut()
    o.next_state = t.state
    if t.state not in (LS_STARTING, LS_ACTIVE, LS_HOLDING, LS_RESTORING):
        return o
    ending = t.state in (LS_HOLDING, LS_RESTORING)
    if ending:
        o.cause = R_END_OWNER if t.owner_end else R_NONE
    else:
        o.cause = end_trigger(t)
    if o.cause == R_NONE and not ending:
        return o
    g = GateIn()
    g.owner = o.cause == R_END_OWNER
    g.charging_over = t.charging_over
    g.time_trusted = t.time_trusted
    g.now_epoch = t.now_epoch
    g.end_epoch = t.end_epoch
    g.lease_age_s = t.lease_age_s
    g.bound_s = t.bound_s
    g.ct_ok = t.ct_ok
    g.grid_mean_w = t.grid_mean_w
    g.grid_latest_w = t.grid_latest_w
    g.ceiling_w = t.ceiling_w
    g.orig_a = t.orig_a
    g.in_force_a = t.in_force_a
    r = restore_gate(g)
    o.gate_reason = r.reason
    if r.action == G_RESTORE:
        o.next_state = LS_RESTORING
        o.action = A_RESTORE
    else:
        o.next_state = LS_RESTORING if t.state == LS_RESTORING else LS_HOLDING
        o.action = A_HOLD
    return o


# ---------------------------------------------------------------------------------------------------------------
# Phase 3a: the full 5..185 A range and the genuine suspend (the header's section of the same name)
# ---------------------------------------------------------------------------------------------------------------
def stop_masks_charge(stop_state):
    return stop_state != SS_NONE and stop_state != SS_AT_MINIMUM


def charging_over_now(seen_charging, low_frames, bp_fresh, in_force_a, stop_state):
    return bool(seen_charging and low_frames >= kChargingOverFrames and bp_fresh and in_force_a >= kObservableMinA and
                not stop_masks_charge(stop_state))


def restore_in_force_a(in_force_a, stop_state, since_stop_write_s):
    return 0 if (stop_masks_charge(stop_state) or since_stop_write_s < kSettleS) else in_force_a


def stop_owner_alert(rec_state, record_unreadable, locked_out):
    if record_unreadable:
        return R_STOP_RECORD_UNREADABLE
    if rec_state != STR_NONE and locked_out:
        return R_STOP_OWED_LOCKED
    return R_NONE


def stop_lease_live(active_persisted, snapshot_valid, marker_required, corrupt, operator_needed, restore_requested, holding):
    return bool(active_persisted and snapshot_valid and marker_required and not corrupt and not operator_needed and (not restore_requested or holding))


def stop_state_text(state):
    if state == SS_SUSPENDED:
        return kStopTextSuspended
    if state == SS_AT_MINIMUM:
        return kStopTextAtMinimum
    if state == SS_RESUMING:
        return kStopTextResuming
    return kStopTextNone


def slot_time(t, slot):
    return {1: t.t1, 2: t.t2, 3: t.t3, 4: t.t4, 5: t.t5, 6: t.t6}.get(slot, 0xFFFF)


def slot_source(t, slot):
    return {1: t.s1, 2: t.s2, 3: t.s3, 4: t.s4, 5: t.s5, 6: t.s6}.get(slot, 0xFFFF)


def hhmm_ok(t):
    return t <= 2359 and t % 100 <= 59


def hhmm_minutes(t):
    return (t // 100) * 60 + (t % 100)


def slot_contains(start_hhmm, end_hhmm, now_min):
    ln = (hhmm_minutes(end_hhmm) - hhmm_minutes(start_hhmm) + 1440) % 1440
    d = (now_min - hhmm_minutes(start_hhmm) + 1440) % 1440
    return ln != 0 and d >= kSlotMarginMin and ln - d >= kSlotMarginMin


def pick_running_slot(read_ok, time_trusted, now_min, tb):
    p = SlotPick()
    if not read_ok:
        p.status = SP_NO_READ
        return p
    if not time_trusted or now_min >= 1440:
        p.status = SP_NO_CLOCK
        return p
    for i in range(1, kSlotCount + 1):
        if not hhmm_ok(slot_time(tb, i)):
            p.status = SP_BAD_TABLE
            return p
    found = 0
    n = 0
    for i in range(1, kSlotCount + 1):
        nxt = 1 if i == kSlotCount else i + 1
        if slot_source(tb, i) == kSourceGrid and slot_contains(slot_time(tb, i), slot_time(tb, nxt), now_min):
            found = i
            n += 1
    p.status = SP_NONE if n == 0 else (SP_AMBIGUOUS if n > 1 else SP_OK)
    p.slot = found if n == 1 else 0
    return p


def stop_write_op(slot, value, expected_live):
    w = StopWriteOp()
    pair = (value == kSourceNone and expected_live == kSourceGrid) or (value == kSourceGrid and expected_live == kSourceNone)
    if slot < 1 or slot > kSlotCount or not pair:
        return w
    w.valid = True
    w.slot = slot
    w.value = value
    return w


def crc8_step(crc, byte):
    crc = (crc ^ byte) & M8
    for _ in range(8):
        crc = (((crc << 1) ^ 0x07) & M8) if (crc & 0x80) else ((crc << 1) & M8)
    return crc


def stop_crc(d):
    c = 0
    for b in (d.state, d.slot, d.prior & 0xFF, (d.prior >> 8) & 0xFF, d.ours & 0xFF, (d.ours >> 8) & 0xFF, d.seq):
        c = crc8_step(c, b & M8)
    return c


def make_stop_record(state, slot, seq):
    d = GentleStopData()
    d.state = state
    d.slot = 0 if state == STR_NONE else slot
    d.prior = 0 if state == STR_NONE else kSourceGrid
    d.ours = kSourceNone
    d.seq = seq
    d.crc = stop_crc(d)
    return d


def stop_record_ok(d):
    if d.state > STR_STOPPED or d.crc != stop_crc(d):
        return False
    if d.state == STR_NONE:
        return d.slot == 0 and d.prior == 0 and d.ours == 0
    return d.slot >= 1 and d.slot <= kSlotCount and d.prior == kSourceGrid and d.ours == kSourceNone


def stop_boot_route(rec_state, read_ok, live, prior, ours):
    if rec_state == STR_NONE:
        return SB_NONE
    if not read_ok:
        return SB_BACKOFF
    if live == ours:
        return SB_RETICK
    if live == prior:
        return SB_CLEAR
    return SB_FOREIGN


def sat_inc(v):
    return v if v == 255 else v + 1


def stop_drop_needed_w(pre_a):
    half = charger_ac_w(pre_a) // 2
    return half if half > kStopMinDropW else kStopMinDropW


def stop_decide(s):
    o = StopOut()
    o.next_state = s.state
    lease_ok = (s.lease_state == LS_ACTIVE or s.lease_state == LS_HOLDING) and not s.ending
    bt = sat_inc(s.breach_ticks) if s.breach else 0
    if s.state == SS_PENDING:
        if not lease_ok:
            return o
        if s.age_s == kNever:
            o.action = SA_ADOPT
            return o
        leg_charge = s.bp_fresh and s.charge_w <= kStopOffW
        leg_import = s.ct_ok and s.pre_import_w - s.import_w >= stop_drop_needed_w(s.pre_a)
        o.ok_ticks = sat_inc(s.ok_ticks) if (leg_charge and leg_import) else 0
        if o.ok_ticks >= kStopVerifyTicks and s.age_s <= kStopVerifyWindowS:
            o.next_state = SS_SUSPENDED
            o.ok_ticks = 0
            o.reason = R_STOP_VERIFIED
            return o
        if s.age_s >= kStopVerifyWindowS:
            o.action = SA_UNDO
            o.reason = R_STOP_NOT_VERIFIED
        return o
    if s.state == SS_SUSPENDED:
        if not lease_ok:
            return o
        running = s.bp_fresh and s.charge_w > kStopOffW
        o.breach_ticks = sat_inc(s.breach_ticks) if running else 0
        if o.breach_ticks >= kStopVerifyTicks:
            o.action = SA_UNDO
            o.reason = R_STOP_NOT_VERIFIED
            return o
        if running:
            return o
        headroom = s.ct_ok and s.import_w + charger_ac_w(s.in_force_a) + kImportMarginW <= s.ceiling_w
        o.ok_ticks = sat_inc(s.ok_ticks) if headroom else 0
        if (o.ok_ticks >= kResumeTicks and s.lease_state == LS_ACTIVE and s.age_s >= kResumeQuietS and s.cycles < kMaxStopCycles and
                s.forced_writes < kMaxForcedDecreases and s.bus_ok and s.time_trusted and s.ct_ok):
            o.action = SA_RESUME
            o.reason = R_STOP_RESUMED
        return o
    if s.state == SS_RESUMING:
        o.breach_ticks = bt
        if not lease_ok:
            return o
        if (s.bp_fresh and s.charge_w > kStopOffW) or s.age_s >= kResumeWatchS:
            o.next_state = SS_NONE
        return o
    if s.state != SS_NONE and s.state != SS_AT_MINIMUM:
        return o
    o.breach_ticks = bt
    if s.state == SS_AT_MINIMUM:
        o.ok_ticks = 0 if s.breach else sat_inc(s.ok_ticks)
        if o.ok_ticks >= kResumeTicks:
            o.next_state = SS_NONE
            o.ok_ticks = 0
            return o
    if (lease_ok and s.breach and bt >= kStopBreachTicks and s.bus_ok and s.ct_ok and s.bp_fresh and s.time_trusted and
            s.cycles < kMaxStopCycles and s.in_force_a >= kObservableMinA and s.charge_w > kStopOffW and
            (s.state == SS_NONE or s.age_s >= kResumeQuietS)):
        o.action = SA_STOP
        o.reason = R_STOP_REQUESTED
    return o


# ---------------------------------------------------------------------------------------------------------------
# Golden bases
# ---------------------------------------------------------------------------------------------------------------
def golden_start():
    s = StartIn()
    s.armed = True
    s.other_lease_or_owed = False
    s.gentle_restore_owed = False
    s.time_trusted = True
    s.telemetry_fresh = True
    s.grid_connected = True
    s.inverter_fault = False
    s.reg210_fresh = True
    s.reg230_fresh = True
    s.reg230_a = 185
    s.plan_valid = True
    return s


def golden_plan():
    p = PlanIn()
    p.target_soc = 100
    p.window_end_epoch = kGoldenNow + 9000
    p.aim_epoch = kGoldenNow + 5400
    p.request_a = 150
    p.seq = 5
    p.time_trusted = True
    p.now_epoch = kGoldenNow
    p.last_seq = 4
    return p


def golden_request():
    r = RequestIn()
    r.lease_state = LS_ACTIVE
    r.src = SRC_PLAN
    r.request_a = 150
    r.orig_a = 185
    r.v_a = 175
    r.max_a = 185
    r.reg210_fresh = True
    r.reg210_a = 185
    r.time_trusted = True
    r.soc_fresh = True
    r.bus_ok = True
    r.plan_age_s = 100
    r.plan_seq = 10
    r.last_eval_seq = 9
    r.since_last_write_s = 700
    r.ordinary_writes = 2
    r.forced_writes = 0
    r.now_epoch = kGoldenNow
    r.aim_epoch = kGoldenNow + 7200
    r.soc = 50
    r.target_soc = 100
    return r


def golden_tick():
    t = TickIn()
    t.state = LS_ACTIVE
    t.time_trusted = True
    t.now_epoch = kGoldenNow
    t.end_epoch = kGoldenNow + 7200
    t.lease_age_s = 600
    t.plan_age_s = 100
    t.telemetry_ok = True
    t.ct_ok = True
    t.grid_mean_w = 2000
    t.grid_latest_w = 2000
    t.orig_a = 185
    t.in_force_a = 150
    return t
