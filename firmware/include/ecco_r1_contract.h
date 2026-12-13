#pragma once

// ECCO firmware release R1, the integration contract in code: identity, frozen constants, closed token vocabularies and the reason codes that R1
// appends to the Gentle reason enum (90..124).
//
// This header is PURE: no ESPHome header, no Modbus I/O, no clock, no state. It is the C++ side of two other files that must always agree with it:
//   * registry/ecco_r1_contract.py   the Python mirror (same names, same numbers), and
//   * registry/ecco_entity_contract.json   the entity contract every work package reads.
// registry/tests/test_r1_contract_parity.py proves the three agree. Contract: ecco-contract/1, version 1.0.0 (12 Dec 2026), `R1_CONTRACT.md`
// sections 4.6 (constants), 5 (protection-data trust), 8 and 9 (records, reason and recovery codes).
//
// Evidence classes in the comments follow the contract: MEASURED / CODE-DERIVED / INFERRED / OWNER / DESIGN.

#include <cstddef>
#include <cstdint>

namespace ecco_r1 {

// The contract version the firmware publishes in `ECCO R1 Contract` (FW-087). Home Assistant readiness compares MAJOR.MINOR.
constexpr const char *kContractIdentity = "ecco-r1/1.0";

// ---------------------------------------------------------------------------------------------------------------------
// Frozen constants (R1_CONTRACT 4.6). Times in seconds unless the name ends in Ms. Changing one is an OWNER decision (SC-1, SC-4, SC-6).
// ---------------------------------------------------------------------------------------------------------------------
constexpr int32_t kImportCeilingMaxW = 11000;      // OWNER: the 11 kW import ceiling is retained and never raised (SEF:9-10; GH kImportCeilingMaxW)
constexpr int32_t kGateMarginW = 500;              // CODE GH:85 kImportSpikeMarginW; SC-6: A2's step allowance is NOT adopted
constexpr int32_t kChargerMilliWPerA = 53500;      // MEASURED 53.3-53.6 W/A (OM N2): replaces 48.57 W/A (milli-watts per amp, exact integer arithmetic)
constexpr int32_t kChargerPlateauW = 8985;         // MEASURED: the AC plateau of the charger (185 A gives about 157.9 A of charge current)
constexpr int32_t kGridPlausibleW = 30000;         // a CT reading at or beyond +-30 kW is not a reading (GH kGridPlausibleW)
constexpr uint32_t kCtFreshNewestMaxS = 20;        // the newest CT sample at most this old for a raise
constexpr uint32_t kCtFreshPairMaxS = 40;          // the sample before it at most this old (two samples within 40 s)
constexpr uint32_t kCtUntrustedAgeS = 45;          // MEASURED: genuine CT silences up to 40.4 s; outage precursors 45-64 s (SC-1)
constexpr uint32_t kCtFrozenS = 90;                // MEASURED: longest held value 60.0 s in 190 h, 0 false trips at 90 s (SC-1)
constexpr uint32_t kProtectGraceS = 30;            // INFERRED: one more CT sample plus margin; F4 starts at most 75 s after the last good sample (SC-1)
constexpr uint32_t kSupervisionSuspectMs = 90000;  // MEASURED longest planned HA gap 90.4 s; SUSPECT refuses new STARTs
constexpr uint32_t kSupervisionLostMs = 300000;    // LOST starts URM while an obligation is open (3.3x margin over the longest planned gap)
constexpr uint32_t kSupervisionHeartbeatPeriodS = 30;
constexpr uint32_t kF4ConfirmGapS = 2;             // the two verifying reads are at least this far apart
constexpr uint8_t kF4Attempts = 5;                 // failed attempts per cycle before UNCONFIRMED
constexpr uint32_t kF4BusWaitS = 3;                // wait for a free bus at most this long, then go ahead
constexpr uint32_t kF4RetryTickS = 15;             // after UNCONFIRMED: one attempt per tick
constexpr uint32_t kF4AttemptGapS = 1;             // A2: attempts 1 s apart inside a cycle
constexpr uint32_t kArmWindowMs = 60000;           // every dongle arm expires after 60 s (the profile SAVE arm stays at its V1 120 s)
constexpr uint32_t kPostRaiseWatchS = 600;         // the import governor keeps watching this long after any raise, also without a lease
constexpr uint8_t kPostRaiseCycles = 2;            // at most this many F4 cycles per episode from the watch
constexpr uint32_t kReadinessSupervisedS = 600;    // re-activation needs SUPERVISED continuously for this long
constexpr uint32_t kR3SlotBoundS = 1800;           // R3 bound: end of the current Grid slot + this ...
constexpr uint32_t kR3MaxBoundS = 21600;           // ... and at most this
constexpr uint32_t kGridLossTriggerS = 60;         // grid-connected false for this long: GRID_LOSS (R1 and R2 only)
constexpr uint32_t kUnexplainedWindowS = 30;       // a live change with no ECCO transaction in the preceding 30 s is a foreign write
constexpr uint32_t kBaselineTickMarginS = 300;     // SC-4: the planned-stop baseline re-tick waits this long after the slot end
constexpr uint32_t kBaselineOverdueS = 1800;       // 30 minutes after the slot end an owed re-tick raises the alert
constexpr uint32_t kQuiescentRebootAfterS = 900;   // the reboot supervisor: loss for this long AND no obligation, latch or owed stop
constexpr uint32_t kLeaseBoundS = 21000;           // the existing ecco_gentle::kMaxLeaseS
constexpr uint32_t kPlanPeriodS = 300;
constexpr uint32_t kPlanMaxAgeS = 1200;
constexpr uint8_t kSlotCount = 6;                  // the six TOU slots (registers 274..279 are their source words)

constexpr uint16_t kRegSourceFirst = 274;          // slot 1 source word; slot n is 273 + n
constexpr uint16_t kRegSourceLast = 279;
constexpr uint16_t kRegCurrent = 230;              // grid charge current, amps
constexpr uint16_t kRegExportMode = 244;           // 2 = zero export
constexpr uint16_t kF4ClearMask = 0xFFFEu;         // F4 clears bit 0 only (the Grid source) and preserves bits 1..15

// ---------------------------------------------------------------------------------------------------------------------
// Closed token vocabularies (contract section 3 and 9.2). Consumers must tolerate unknown tokens; the firmware only emits these.
// ---------------------------------------------------------------------------------------------------------------------
enum F4State : uint8_t { F4_NONE = 0, F4_PENDING = 1, F4_VERIFIED = 2, F4_UNCONFIRMED = 3 };
constexpr const char *f4_state_text(uint8_t s) {
  return s == F4_NONE ? "NONE" : s == F4_PENDING ? "PENDING" : s == F4_VERIFIED ? "VERIFIED" : s == F4_UNCONFIRMED ? "UNCONFIRMED" : "UNKNOWN";
}

// The reason of an F4 run (FW-003). TARGET_REACHED and WINDOW_END are PLANNED stops (no latch); every other reason is an EMERGENCY stop (latch set).
enum F4Reason : uint8_t {
  F4R_NONE = 0,
  F4R_OWNER_STOP = 1,
  F4R_SUPERVISION_LOST = 2,
  F4R_BOOT_OPEN_OBLIGATION = 3,
  F4R_BREACH_AT_FLOOR = 4,
  F4R_PROTECTION_DATA_UNTRUSTED = 5,
  F4R_HA_HAZARD = 6,
  F4R_RUNNER_HAZARD = 7,
  F4R_GRID_LOSS = 8,
  F4R_OWNER_END_KEEP = 9,
  F4R_TARGET_REACHED = 10,
  F4R_WINDOW_END = 11,
};
constexpr uint8_t kF4ReasonMax = F4R_WINDOW_END;
constexpr const char *f4_reason_text(uint8_t r) {
  switch (r) {
    case F4R_NONE: return "NONE";
    case F4R_OWNER_STOP: return "OWNER_STOP";
    case F4R_SUPERVISION_LOST: return "SUPERVISION_LOST";
    case F4R_BOOT_OPEN_OBLIGATION: return "BOOT_OPEN_OBLIGATION";
    case F4R_BREACH_AT_FLOOR: return "BREACH_AT_FLOOR";
    case F4R_PROTECTION_DATA_UNTRUSTED: return "PROTECTION_DATA_UNTRUSTED";
    case F4R_HA_HAZARD: return "HA_HAZARD";
    case F4R_RUNNER_HAZARD: return "RUNNER_HAZARD";
    case F4R_GRID_LOSS: return "GRID_LOSS";
    case F4R_OWNER_END_KEEP: return "OWNER_END_KEEP";
    case F4R_TARGET_REACHED: return "TARGET_REACHED";
    case F4R_WINDOW_END: return "WINDOW_END";
    default: return "UNKNOWN";
  }
}
constexpr bool f4_reason_planned(uint8_t r) { return r == F4R_TARGET_REACHED || r == F4R_WINDOW_END; }

enum CtState : uint8_t { CT_FRESH = 0, CT_AGING = 1, CT_STALE = 2, CT_IMPLAUSIBLE = 3, CT_FROZEN = 4, CT_UNKNOWN = 5 };
constexpr const char *ct_state_text(uint8_t s) {
  switch (s) {
    case CT_FRESH: return "FRESH";
    case CT_AGING: return "AGING";
    case CT_STALE: return "STALE";
    case CT_IMPLAUSIBLE: return "IMPLAUSIBLE";
    case CT_FROZEN: return "FROZEN";
    case CT_UNKNOWN: return "UNKNOWN";
    default: return "UNKNOWN";
  }
}
// STALE, IMPLAUSIBLE and FROZEN are UNTRUSTED (they act at once, independent of the 300 s supervision timer); AGING only blocks raises.
constexpr bool ct_untrusted(uint8_t s) { return s == CT_STALE || s == CT_IMPLAUSIBLE || s == CT_FROZEN; }

enum GateDecision : uint8_t { GD_NONE = 0, GD_ALLOW = 1, GD_SIZED = 2, GD_HOLD = 3, GD_REFUSE = 4 };
constexpr const char *gate_decision_text(uint8_t d) {
  return d == GD_NONE ? "NONE" : d == GD_ALLOW ? "ALLOW" : d == GD_SIZED ? "SIZED" : d == GD_HOLD ? "HOLD" : d == GD_REFUSE ? "REFUSE" : "UNKNOWN";
}

enum ProtectionResponse : uint8_t { PR_NONE = 0, PR_RAISES_BLOCKED = 1, PR_STEPPED_DOWN = 2, PR_F4_PENDING = 3, PR_F4_DONE = 4 };
constexpr const char *protection_response_text(uint8_t r) {
  return r == PR_NONE ? "NONE" : r == PR_RAISES_BLOCKED ? "RAISES_BLOCKED" : r == PR_STEPPED_DOWN ? "STEPPED_DOWN" : r == PR_F4_PENDING ? "F4_PENDING"
         : r == PR_F4_DONE ? "F4_DONE" : "UNKNOWN";
}

// The URM durable record state (V1 codes, unchanged) and the published recovery state (FW-020).
enum RecordState : uint8_t { RS_CLEAR = 0, RS_PREEMPT_REQUIRED = 1, RS_APPLY_IN_PROGRESS = 2, RS_LATCHED_COMPLETE = 3, RS_BLOCKED = 4 };
constexpr uint8_t kRecordStateMax = RS_BLOCKED;
enum PublishedState : uint8_t { PS_NONE = 0, PS_PROTECTING = 1, PS_RESTORING = 2, PS_PROTECTED = 3, PS_PROTECTIVE_HOLD = 4, PS_RECOVERED = 5 };
constexpr const char *published_state_text(uint8_t s) {
  return s == PS_NONE ? "NONE" : s == PS_PROTECTING ? "PROTECTING" : s == PS_RESTORING ? "RESTORING" : s == PS_PROTECTED ? "PROTECTED"
         : s == PS_PROTECTIVE_HOLD ? "PROTECTIVE_HOLD" : s == PS_RECOVERED ? "RECOVERED" : "UNKNOWN";
}

// Recovery reason (record byte 9, FW-022). Codes 0..2 exist in V1 (NONE, SUPERVISION_LOST, OPERATOR_APPLY).
enum RecoveryReason : uint8_t {
  RR_NONE = 0,
  RR_SUPERVISION_LOST = 1,
  RR_OPERATOR_APPLY = 2,
  RR_BOOT_OPEN_OBLIGATION = 3,
  RR_PLAN_LOST = 4,
  RR_SAFETY_TRIP = 5,
  RR_OWNER_STOP = 6,
  RR_OWNER_RESTORE = 7,
  RR_GRID_LOSS = 8,
  RR_PROTECTION_DATA_UNTRUSTED = 9,
  RR_OWNER_END_KEEP = 10,
  RR_BREACH_AT_FLOOR = 11,
  RR_HA_HAZARD = 12,
};
constexpr uint8_t kRecoveryReasonMax = RR_HA_HAZARD;
constexpr const char *recovery_reason_text(uint8_t r) {
  switch (r) {
    case RR_NONE: return "NONE";
    case RR_SUPERVISION_LOST: return "SUPERVISION_LOST";
    case RR_OPERATOR_APPLY: return "OPERATOR_APPLY";
    case RR_BOOT_OPEN_OBLIGATION: return "BOOT_OPEN_OBLIGATION";
    case RR_PLAN_LOST: return "PLAN_LOST";
    case RR_SAFETY_TRIP: return "SAFETY_TRIP";
    case RR_OWNER_STOP: return "OWNER_STOP";
    case RR_OWNER_RESTORE: return "OWNER_RESTORE";
    case RR_GRID_LOSS: return "GRID_LOSS";
    case RR_PROTECTION_DATA_UNTRUSTED: return "PROTECTION_DATA_UNTRUSTED";
    case RR_OWNER_END_KEEP: return "OWNER_END_KEEP";
    case RR_BREACH_AT_FLOOR: return "BREACH_AT_FLOOR";
    case RR_HA_HAZARD: return "HA_HAZARD";
    default: return "UNKNOWN";
  }
}

// Recovery result (record byte 10, FW-023). Codes 0..11 exist in V1 and keep their meaning; APPLIED_VERIFIED is the architecture's COMPLETE_VERIFIED.
enum RecoveryResult : uint8_t {
  RE_NONE = 0,
  RE_PREEMPTED_ONLY = 1,
  RE_PREEMPTED_NO_PROFILE = 2,
  RE_ALREADY_AT_PROFILE = 3,
  RE_APPLIED_VERIFIED = 4,
  RE_BLOCKED_LEASE_RESTORE_LOCKED = 5,
  RE_BLOCKED_MARKER_DIVERGENCE = 6,
  RE_BLOCKED_PROFILE_UNAVAILABLE = 7,
  RE_BLOCKED_CONTEXT_MISMATCH = 8,
  RE_BLOCKED_LIVE_OUT_OF_DOMAIN = 9,
  RE_BLOCKED_SITE_CEILING = 10,
  RE_BLOCKED_APPLY_FAILED = 11,
  RE_PROTECTED_ONLY_BLOCKED_RAISE = 12,
  RE_PROTECTED_COMPLETE = 13,
  RE_PROTECTED_PARTIAL = 14,
  RE_BLOCKED_HEADROOM = 15,
  RE_BLOCKED_CT = 16,
  RE_BLOCKED_PROTECT_UNCONFIRMED = 17,
  RE_BLOCKED_DUAL_OBLIGATION = 18,
  RE_DURABLE_LOST = 19,
  RE_ACCEPTED_BY_OWNER = 20,
};
constexpr uint8_t kRecoveryResultMax = RE_ACCEPTED_BY_OWNER;
constexpr const char *recovery_result_text(uint8_t r) {
  switch (r) {
    case RE_NONE: return "NONE";
    case RE_PREEMPTED_ONLY: return "PREEMPTED_ONLY";
    case RE_PREEMPTED_NO_PROFILE: return "PREEMPTED_NO_PROFILE";
    case RE_ALREADY_AT_PROFILE: return "ALREADY_AT_PROFILE";
    case RE_APPLIED_VERIFIED: return "APPLIED_VERIFIED";
    case RE_BLOCKED_LEASE_RESTORE_LOCKED: return "BLOCKED_LEASE_RESTORE_LOCKED";
    case RE_BLOCKED_MARKER_DIVERGENCE: return "BLOCKED_MARKER_DIVERGENCE";
    case RE_BLOCKED_PROFILE_UNAVAILABLE: return "BLOCKED_PROFILE_UNAVAILABLE";
    case RE_BLOCKED_CONTEXT_MISMATCH: return "BLOCKED_CONTEXT_MISMATCH";
    case RE_BLOCKED_LIVE_OUT_OF_DOMAIN: return "BLOCKED_LIVE_OUT_OF_DOMAIN";
    case RE_BLOCKED_SITE_CEILING: return "BLOCKED_SITE_CEILING";
    case RE_BLOCKED_APPLY_FAILED: return "BLOCKED_APPLY_FAILED";
    case RE_PROTECTED_ONLY_BLOCKED_RAISE: return "PROTECTED_ONLY_BLOCKED_RAISE";
    case RE_PROTECTED_COMPLETE: return "PROTECTED_COMPLETE";
    case RE_PROTECTED_PARTIAL: return "PROTECTED_PARTIAL";
    case RE_BLOCKED_HEADROOM: return "BLOCKED_HEADROOM";
    case RE_BLOCKED_CT: return "BLOCKED_CT";
    case RE_BLOCKED_PROTECT_UNCONFIRMED: return "BLOCKED_PROTECT_UNCONFIRMED";
    case RE_BLOCKED_DUAL_OBLIGATION: return "BLOCKED_DUAL_OBLIGATION";
    case RE_DURABLE_LOST: return "DURABLE_LOST";
    case RE_ACCEPTED_BY_OWNER: return "ACCEPTED_BY_OWNER";
    default: return "UNKNOWN";
  }
}

enum UrmMode : uint8_t { MODE_PROTECT_ONLY = 0, MODE_FULL = 1 };
constexpr const char *urm_mode_text(uint8_t m) { return m == MODE_PROTECT_ONLY ? "PROTECT_ONLY" : m == MODE_FULL ? "FULL" : "UNKNOWN"; }

// Record flags (byte 11): V1 flags 0x01 0x02 0x04, V2 flags 0x08 0x10.
constexpr uint8_t kFlagLeasePreempted = 0x01;
constexpr uint8_t kFlagApplyCommitted = 0x02;
constexpr uint8_t kFlagDivergenceRebootUsed = 0x04;
constexpr uint8_t kFlagF4Emergency = 0x08;
constexpr uint8_t kFlagPlannedStopOwed = 0x10;

// Feature mask (record byte 77).
constexpr uint8_t kFeatureGentle = 0x01;
constexpr uint8_t kFeatureFreePower = 0x02;
constexpr uint8_t kFeatureDump = 0x04;
constexpr uint8_t kFeatureTouEdit = 0x08;
constexpr uint8_t kFeatureReg244 = 0x10;

// The R1 reason codes appended to the Gentle Reason enum (R_ prefix kept). Codes 0..88 are unchanged; kReasonMax becomes 124 when they are appended.
enum ReasonR1 : uint8_t {
  R_START_RECOVERY_REQUIRED = 90,
  R_F4_LATCHED = 91,
  R_START_SKIP_TONIGHT = 92,
  R_START_OVERRIDE_ACTIVE = 93,
  R_START_PROFILE_NOT_VALID = 94,
  R_START_PROFILE_MISMATCH = 95,
  R_START_SUPERVISION_NOT_STABLE = 96,
  R_START_CT_UNTRUSTED = 97,
  R_START_NO_HEADROOM = 98,
  R_RAISE_NO_HEADROOM = 99,
  R_RAISE_CT_UNTRUSTED = 100,
  R_RELEASE_HELD_GRID_ACTIVE = 101,
  R_F4_REQUESTED = 102,
  R_F4_VERIFIED = 103,
  R_F4_UNCONFIRMED = 104,
  R_END_KEEP_STOPPED = 105,
  R_PLANNED_STOP_AT_TARGET = 106,
  R_PLANNED_STOP_OWED = 107,
  R_BASELINE_TICK_DONE = 108,
  R_BASELINE_TICK_HELD = 109,
  R_PROTECTION_DATA_UNTRUSTED = 110,
  R_PROTECT_STEP_DOWN_BLIND = 111,
  R_URM_TRIGGER_SUPERVISION_LOST = 112,
  R_URM_TRIGGER_BOOT_OPEN = 113,
  R_URM_TRIGGER_GRID_LOSS = 114,
  R_URM_PROTECT_ONLY_HOLD = 115,
  R_URM_RESTORE_STEP_OK = 116,
  R_URM_RESTORE_STEP_HELD = 117,
  R_URM_VERIFY_OK = 118,
  R_URM_VERIFY_FAILED = 119,
  R_UNEXPLAINED_CHANGE = 120,
  R_ARM_EXPIRED = 121,
  R_SYNC_REFUSED_LEASE = 122,
  R_DUMP_START_CLOCK_MARGIN = 123,
  R_START_OTHER_LATCH = 124,
};
constexpr uint8_t kReasonFirstR1 = R_START_RECOVERY_REQUIRED;
constexpr uint8_t kReasonMaxR1 = R_START_OTHER_LATCH;

// Reason codes of the existing Gentle enum that the R1 gate and F4 reuse (numbers are CODE-DERIVED from ecco_gentle_charge.h and pinned by the parity test).
constexpr uint8_t kReasonNone = 0;
constexpr uint8_t kReasonBusBusy = 11;
constexpr uint8_t kReasonForeign = 29;

constexpr const char *reason_name_r1(uint8_t code) {
  switch (code) {
    case R_START_RECOVERY_REQUIRED: return "R_START_RECOVERY_REQUIRED";
    case R_F4_LATCHED: return "R_F4_LATCHED";
    case R_START_SKIP_TONIGHT: return "R_START_SKIP_TONIGHT";
    case R_START_OVERRIDE_ACTIVE: return "R_START_OVERRIDE_ACTIVE";
    case R_START_PROFILE_NOT_VALID: return "R_START_PROFILE_NOT_VALID";
    case R_START_PROFILE_MISMATCH: return "R_START_PROFILE_MISMATCH";
    case R_START_SUPERVISION_NOT_STABLE: return "R_START_SUPERVISION_NOT_STABLE";
    case R_START_CT_UNTRUSTED: return "R_START_CT_UNTRUSTED";
    case R_START_NO_HEADROOM: return "R_START_NO_HEADROOM";
    case R_RAISE_NO_HEADROOM: return "R_RAISE_NO_HEADROOM";
    case R_RAISE_CT_UNTRUSTED: return "R_RAISE_CT_UNTRUSTED";
    case R_RELEASE_HELD_GRID_ACTIVE: return "R_RELEASE_HELD_GRID_ACTIVE";
    case R_F4_REQUESTED: return "R_F4_REQUESTED";
    case R_F4_VERIFIED: return "R_F4_VERIFIED";
    case R_F4_UNCONFIRMED: return "R_F4_UNCONFIRMED";
    case R_END_KEEP_STOPPED: return "R_END_KEEP_STOPPED";
    case R_PLANNED_STOP_AT_TARGET: return "R_PLANNED_STOP_AT_TARGET";
    case R_PLANNED_STOP_OWED: return "R_PLANNED_STOP_OWED";
    case R_BASELINE_TICK_DONE: return "R_BASELINE_TICK_DONE";
    case R_BASELINE_TICK_HELD: return "R_BASELINE_TICK_HELD";
    case R_PROTECTION_DATA_UNTRUSTED: return "R_PROTECTION_DATA_UNTRUSTED";
    case R_PROTECT_STEP_DOWN_BLIND: return "R_PROTECT_STEP_DOWN_BLIND";
    case R_URM_TRIGGER_SUPERVISION_LOST: return "R_URM_TRIGGER_SUPERVISION_LOST";
    case R_URM_TRIGGER_BOOT_OPEN: return "R_URM_TRIGGER_BOOT_OPEN";
    case R_URM_TRIGGER_GRID_LOSS: return "R_URM_TRIGGER_GRID_LOSS";
    case R_URM_PROTECT_ONLY_HOLD: return "R_URM_PROTECT_ONLY_HOLD";
    case R_URM_RESTORE_STEP_OK: return "R_URM_RESTORE_STEP_OK";
    case R_URM_RESTORE_STEP_HELD: return "R_URM_RESTORE_STEP_HELD";
    case R_URM_VERIFY_OK: return "R_URM_VERIFY_OK";
    case R_URM_VERIFY_FAILED: return "R_URM_VERIFY_FAILED";
    case R_UNEXPLAINED_CHANGE: return "R_UNEXPLAINED_CHANGE";
    case R_ARM_EXPIRED: return "R_ARM_EXPIRED";
    case R_SYNC_REFUSED_LEASE: return "R_SYNC_REFUSED_LEASE";
    case R_DUMP_START_CLOCK_MARGIN: return "R_DUMP_START_CLOCK_MARGIN";
    case R_START_OTHER_LATCH: return "R_START_OTHER_LATCH";
    default: return "UNKNOWN";
  }
}

// ---------------------------------------------------------------------------------------------------------------------
// Small pure helpers shared by the R1 cores.
// ---------------------------------------------------------------------------------------------------------------------
// Wrap-safe millisecond difference of the monotonic uptime counter.
constexpr uint32_t elapsed_ms(uint32_t now_ms, uint32_t then_ms) { return (uint32_t) (now_ms - then_ms); }

// The charger's AC draw at a register-230 current: 53.5 W per A below the plateau, 8,985 W at and above it (MEASURED). Rounded UP to a whole watt
// (conservative: it can only make the gate stricter); 0 A draws 0 W.
constexpr int32_t imin32(int32_t a, int32_t b) { return a < b ? a : b; }
constexpr int32_t imax32(int32_t a, int32_t b) { return a > b ? a : b; }

constexpr int32_t charger_ac_w(uint16_t amps) {
  return imin32((int32_t) (((int64_t) amps * kChargerMilliWPerA + 999) / 1000), kChargerPlateauW);
}

// The ceiling the gate uses: min(the ceiling latched at lease start / persisted, 11,000 W). 0 = none latched = the 11,000 W default.
constexpr int32_t effective_ceiling_w(int32_t latched_w) {
  return latched_w <= 0 ? kImportCeilingMaxW : (latched_w < kImportCeilingMaxW ? latched_w : kImportCeilingMaxW);
}

static_assert(kImportCeilingMaxW == 11000, "the owner's 11 kW import ceiling is retained and never raised");
static_assert(kProtectGraceS + kCtUntrustedAgeS == 75, "F4 starts at most 75 s after the last good CT sample");
static_assert(kSupervisionLostMs == 300000 && kSupervisionSuspectMs == 90000, "SUSPECT 90 s, LOST 300 s");
static_assert(charger_ac_w(0) == 0 && charger_ac_w(60) == 3210 && charger_ac_w(185) == kChargerPlateauW, "53.5 W per A with the 8985 W plateau");
static_assert(kReasonMaxR1 == 124 && kReasonFirstR1 == 90, "the R1 reason codes are 90..124");

}  // namespace ecco_r1
