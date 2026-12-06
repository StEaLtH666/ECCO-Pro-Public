#pragma once

// Gentle Smart Charging, step S1: the PURE core of the dongle executor `gentle_charge`
// (register 230 only: "grid charge current", amps).
//
// This header defines the durable record of the lease, its new preference tags, the constants and the PURE
// decision functions. It performs no Modbus I/O, reads no clock, touches no preference record and holds no
// state: every function is a constexpr function of its arguments. The firmware (step S3,
// firmware/ecco_clock_dongle_stage3_4_free_power.yaml) gathers the inputs, calls these functions and acts on
// the answers; nothing here can write to an inverter.
//
// The executable specification is registry/gentle_charge_model.py (a C++-exact Python mirror, same names). The
// shared vectors are registry/tests/_gentle_charge_vectors.py; registry/tests/test_gentle_charge_core.py builds
// the host harness registry/tests/gentle_charge_harness.cpp from this header and requires it to agree with the
// model on every vector, runs the property tests, and kills mutants of this file.
//
// Contract: the owner-approved Gentle Smart Charging design (minimal implementation v3, approved 1 Dec 2026): the
// lease, the communication-loss rules, the restore rule and the build brief for this core. The approval authorises no
// live inverter write and no flash.
//
// Safety shape, in one place:
//   * ONE register (230), ONE word per write (write_op()). 210, 211 and the TOU table are never addressed.
//   * A request is checked by check_request(); a refused request writes NOTHING and is never clamped.
//   * Evidence {O original, V verified, P pending, Q owned readback} is committed BEFORE every write, so a
//     power cut can only leave 230 at O, V, P or Q (classify_restore()).
//   * The restore is ONE exact write of O. The owner's END is never gated. An AUTOMATIC end restores only when
//     the import after the step stays within the ceiling, otherwise it HOLDS the lowered value; a hold always
//     ends at slot end + 10 minutes at the latest (slot_end_reached(), restore_gate()): by the trusted clock, and while the
//     clock is untrusted by the lease's own uptime bound, lease_bound_s() = end - start counted from START. The slot end is the
//     ONLY ungated automatic release. A lease found open at boot has no START reading: while the clock is untrusted nothing bounds it
//     (lease_bound_s() = kNever) and, like the kMaxLeaseS uptime cap, it ends only through the import test (HOLD while the grid CT is
//     missing or stale, retried every tick) or the owner's END (Phase 2 fix A, G14: no uptime path restores into an unmeasured import).
//   * Import above the ceiling is answered by a forced DECREASE sized to the excess (import_protect()), at the first tick that detects it, in
//     every state that holds a value, from dongle-local data; never by restoring. The enforced import limit and its upgrade path: see kImportCeilingMaxW.

#include <cstddef>
#include <cstdint>
#include <type_traits>

namespace ecco_gentle {

// ---------------------------------------------------------------------------------------------------------
// Constants (all amps are register 230 units; all times are seconds unless the name ends in Ms)
// ---------------------------------------------------------------------------------------------------------
constexpr uint16_t kRegister = 230;          // the ONLY register this executor addresses
constexpr uint16_t kStepA = 5;               // every value is a multiple of 5 A
constexpr uint16_t kOriginalMinA = 120;      // the original O must be 120..185 A (first commissioning range)
constexpr uint16_t kOriginalMaxA = 185;
constexpr uint16_t kHardFloorA = 60;         // nothing is ever written below this (design floor, never lower)
constexpr uint16_t kFloorDefaultA = 120;     // first commissioning: the lowest measured point
constexpr uint16_t kSlewA = 40;              // largest ordinary change per write
constexpr uint32_t kDwellS = 600;            // ordinary writes at least 10 minutes apart
constexpr uint32_t kSettleS = 90;            // a forced decrease waits at least the 90 s settle after a write
constexpr uint8_t kMaxOrdinaryChanges = 8;   // per lease
constexpr uint8_t kMaxForcedDecreases = 3;   // per lease
constexpr uint32_t kLastHourS = 3600;        // no reduction in the last hour before the aim
constexpr int32_t kTaperPoints = 2;          // no ordinary change within 2 SOC points of the target
constexpr uint32_t kPlanMaxAgeS = 1200;      // 20 minutes: older = plan lost
constexpr uint32_t kTelemetryMaxAgeMs = 90000;  // freshness bound of SOC, grid CT, battery frames (see fresh())
constexpr uint32_t kHoldGraceS = 600;        // slot end + 10 minutes = the end of any hold
constexpr uint32_t kWindowTolS = 120;        // a later plan's window end may differ from the latched one by this
constexpr uint32_t kMaxWindowAheadS = 20400; // a plan's window end is at most 5 h 40 min ahead
constexpr uint32_t kMaxLeaseS = 21000;       // outer cap of any lease bound: kMaxWindowAheadS + kHoldGraceS
// ---- THE ENFORCED IMPORT LIMIT AND ITS UPGRADE PATH (owner decision 2 Dec 2026) -------------------------------------------------
// 11,000 W is the ENFORCED grid-import limit for the initial Gentle commissioning. It is temporary, not the long-term target.
//   * A plan's import ceiling above kImportCeilingMaxW is REFUSED by plan_check() (R_PLAN_BAD_IMPORT), never clamped; 0 means the default.
//   * The upgrade is ONE reviewed change of the named constants below (kImportCeilingMaxW, with kSupplyMinVoltageV / kSupplyMarginW when the
//     verified supply data justify it). It may only be made after ALL of these have passed, each recorded by the owner:
//       1. the electrical verification of the 63 A single-phase supply (cut-out / main fuse rating, tails, consumer unit) by the electrician or the network operator;
//       2. the CT clamp calibration against the supplier meter across the range, and the grid current / voltage channels used by the amps protection;
//       3. the inverter's AC charge limit and maximum grid charge power read back at the new level;
//       4. a supervised commissioning test at the new value (the dongle's import rule exercised, a coincident house load applied).
//   * Formula:  ceiling = verified capacity - stated safety margin,  verified capacity = kSupplyFuseA x kSupplyMinVoltageV.
//     At the statutory 216 V minimum a 63 A supply carries 13,608 W; the 2,000 W margin leaves exactly the 11,000 W limit. About 15 kW needs a
//     verified minimum site voltage of about 240 V with a small margin (or a larger verified supply): the static_assert below fails to compile
//     for any value that the constants do not justify.
constexpr uint32_t kSupplyFuseA = 63;               // the owner's single-phase supply (to be verified electrically, see above)
constexpr uint32_t kSupplyMinVoltageV = 216;        // lowest plausible grid voltage: 230 V nominal - 6 % statutory = 216.2 V
constexpr uint32_t kSupplyMarginW = 2000;           // stated safety margin between the enforced limit and the supply capacity
constexpr uint32_t kImportCeilingDefaultW = 11000;  // the import ceiling in force when a plan carries none
constexpr uint32_t kImportCeilingMinW = 3000;       // a plan's own ceiling is accepted only within [Min, Max]
constexpr uint32_t kImportCeilingMaxW = 11000;      // THE ENFORCED LIMIT (see above): a plan value above it is refused
constexpr int32_t kImportMarginW = 100;      // restore test: grid mean + rise + 100 W <= ceiling
constexpr int32_t kImportSpikeMarginW = 500; // the latest CT sample above the ceiling by more than this is a breach on its own (the 30 s mean lags a sudden step by half)
constexpr int32_t kCurrentPlausibleCa = 12000;  // a grid current reading of 120 A or more (centi-amps; the supply is 63 A) is not a reading: x the supply voltage it stays below kGridPlausibleW
constexpr uint16_t kPlateauKneeA = 160;      // above this register value the charger is power-limited (G1: 185 A gives a 157.9 A plateau, about 166 A of register): those amps buy no import reduction
constexpr uint8_t kProtectRetryMax = 3;      // consecutive failed protective writes before the failure is surfaced and the common end path runs
constexpr int32_t kChargerAcW185 = 8985;     // measured charger AC draw at 185 A; scaled linearly (see charger_ac_w)
constexpr int32_t kGridPlausibleW = 30000;   // a CT reading at or beyond +-30 kW is not a reading
constexpr uint8_t kSocJumpUp = 5;            // SOC rises more than this between ticks: jump
constexpr uint8_t kSocFall = 2;              // SOC falls more than this between ticks: jump
constexpr uint32_t kNever = 0xFFFFFFFFu;     // "no write yet" / "no plan yet" for an age in seconds

// The Free Power / Dump marker magic and states (mirror of ecco_durable::VALID_MARKER_MAGIC / MarkerState in
// ecco_durable_snapshot.h; the host test pins the equality, this header must stay free of ESPHome headers).
constexpr uint32_t kMarkerMagic = 0x45434356u;  // 'ECCV'

constexpr uint16_t kRecordSize = 16;
constexpr uint8_t kMaxChanges = kMaxOrdinaryChanges + kMaxForcedDecreases;

// Durable preference tags (NEW tags, never reused ones; rule 1 of ecco_durable_snapshot.h). The marker is the
// existing ecco_durable::ValidMarker (magic + state) under the VALID tag.
constexpr const char *GENTLE_CHARGE_DATA_TAG = "ecco_gentle_charge_data_v1";
constexpr const char *GENTLE_CHARGE_VALID_TAG = "ecco_gentle_charge_valid_v1";
constexpr const char *GENTLE_CHARGE_RETRY_TAG = "ecco_gentle_charge_retry_v1";

// Status text prefixes (closed vocabulary shared with Free Power / Dump; the readers match on the prefix).
constexpr const char *kStatusIdle = "Inactive";
constexpr const char *kStatusStarting = "STARTING";
constexpr const char *kStatusActive = "ACTIVE - VERIFIED OK";
constexpr const char *kStatusHolding = "HOLDING - ";
constexpr const char *kStatusRestoring = "RESTORING";
constexpr const char *kStatusEndRequested = "END REQUESTED";
constexpr const char *kStatusRestoredOk = "RESTORED OK - original inverter settings verified";
constexpr const char *kStatusOperator = "OPERATOR DECISION REQUIRED";
constexpr const char *kStatusBlocked = "RECOVERY BLOCKED";
constexpr const char *kStatusRejected = "REJECTED - ";

// ---------------------------------------------------------------------------------------------------------
// Reason codes (stored in the record's last_reason byte; shown as `CODE: text`, the code part is reason_name())
// ---------------------------------------------------------------------------------------------------------
enum Reason : uint8_t {
  R_NONE = 0,
  R_ACCEPT = 1,                    // request accepted: apply it
  R_NO_CHANGE = 2,             // request equals the value in force: nothing to write
  R_NOT_ACTIVE = 10,
  R_BUS_BUSY = 11,
  R_PLAN_STALE = 12,
  R_PLAN_SEQ = 13,
  R_TIME_UNTRUSTED = 14,
  R_TELEMETRY_STALE = 15,
  R_REGISTER_STALE = 16,
  R_NOT_MULTIPLE = 17,
  R_CEILING_BELOW_FLOOR = 18,
  R_BELOW_FLOOR = 19,
  R_ABOVE_CEILING = 20,
  R_NOT_REDUCTION = 21,
  R_SETTLING = 22,
  R_DWELL = 23,
  R_CHANGE_BUDGET = 24,
  R_FORCED_CAP = 25,
  R_SLEW = 26,
  R_LAST_HOUR = 27,
  R_TAPER = 28,
  R_FOREIGN = 29,
  R_IMPORT_STEPDOWN = 30,
  R_IMPORT_AT_FLOOR = 31,
  R_FORCED_TARGET = 32,
  R_RAISE_AFTER_FORCED_CAP = 35,   // Phase 2 fix C: the forced-decrease budget is spent: no increase (ordinary or planner) is accepted any more
  R_START_NOT_ARMED = 40,
  R_START_OTHER_LEASE = 41,
  R_START_RESTORE_OWED = 42,
  R_START_TIME_UNTRUSTED = 43,
  R_START_TELEMETRY_STALE = 44,
  R_START_GRID_LOST = 45,
  R_START_INVERTER_FAULT = 46,
  R_START_REG210_STALE = 47,
  R_START_REG230_STALE = 48,
  R_START_ORIGINAL_RANGE = 49,
  R_START_NO_PLAN = 50,
  R_PLAN_BAD_TARGET = 60,
  R_PLAN_BAD_TIME = 61,
  R_PLAN_BAD_LIMITS = 62,
  R_PLAN_WINDOW_MOVED = 63,
  R_PLAN_BAD_IMPORT = 64,
  R_END_OWNER = 70,
  R_END_LEASE_TIMER = 71,
  R_END_VERIFY_FAILED = 72,
  R_END_REBOOT = 73,
  R_END_TIME_UNTRUSTED = 74,
  R_END_TELEMETRY_LOST = 75,
  R_END_SOC_JUMP = 76,
  R_END_PLAN_LOST = 77,
  R_END_TARGET_REACHED = 78,
  R_RESTORE_OWNER = 80,
  R_RESTORE_HOLD_BOUND = 81,
  R_RESTORE_CHARGING_OVER = 82,
  R_RESTORE_IMPORT_OK = 83,
  R_RESTORE_NO_RISE = 84,
  R_HOLD_IMPORT_TEST = 85,
  R_HOLD_CT_UNAVAILABLE = 86,
  R_CT_BLIND = 87,                 // the grid CT has been stale for more than 90 s while a lease is owned (nothing can judge the import)
  R_IMPORT_PROTECT_FAILED = 88,    // the protective decrease failed kProtectRetryMax times in a row
};
constexpr uint8_t kReasonMax = 88;

constexpr const char *reason_name(uint8_t code) {
  switch (code) {
    case R_NONE: return "NONE";
    case R_ACCEPT: return "OK";
    case R_NO_CHANGE: return "NO_CHANGE";
    case R_NOT_ACTIVE: return "NOT_ACTIVE";
    case R_BUS_BUSY: return "BUS_BUSY";
    case R_PLAN_STALE: return "PLAN_STALE";
    case R_PLAN_SEQ: return "PLAN_SEQ";
    case R_TIME_UNTRUSTED: return "TIME_UNTRUSTED";
    case R_TELEMETRY_STALE: return "TELEMETRY_STALE";
    case R_REGISTER_STALE: return "REGISTER_STALE";
    case R_NOT_MULTIPLE: return "NOT_MULTIPLE";
    case R_CEILING_BELOW_FLOOR: return "CEILING_BELOW_FLOOR";
    case R_BELOW_FLOOR: return "BELOW_FLOOR";
    case R_ABOVE_CEILING: return "ABOVE_CEILING";
    case R_NOT_REDUCTION: return "NOT_REDUCTION";
    case R_SETTLING: return "SETTLING";
    case R_DWELL: return "DWELL";
    case R_CHANGE_BUDGET: return "CHANGE_BUDGET";
    case R_FORCED_CAP: return "FORCED_CAP";
    case R_SLEW: return "SLEW";
    case R_LAST_HOUR: return "LAST_HOUR";
    case R_TAPER: return "TAPER";
    case R_FOREIGN: return "FOREIGN";
    case R_IMPORT_STEPDOWN: return "IMPORT_STEPDOWN";
    case R_IMPORT_AT_FLOOR: return "IMPORT_AT_FLOOR";
    case R_FORCED_TARGET: return "FORCED_TARGET";
    case R_RAISE_AFTER_FORCED_CAP: return "RAISE_AFTER_FORCED_CAP";
    case R_START_NOT_ARMED: return "START_NOT_ARMED";
    case R_START_OTHER_LEASE: return "START_OTHER_LEASE";
    case R_START_RESTORE_OWED: return "START_RESTORE_OWED";
    case R_START_TIME_UNTRUSTED: return "START_TIME_UNTRUSTED";
    case R_START_TELEMETRY_STALE: return "START_TELEMETRY_STALE";
    case R_START_GRID_LOST: return "START_GRID_LOST";
    case R_START_INVERTER_FAULT: return "START_INVERTER_FAULT";
    case R_START_REG210_STALE: return "START_REG210_STALE";
    case R_START_REG230_STALE: return "START_REG230_STALE";
    case R_START_ORIGINAL_RANGE: return "START_ORIGINAL_RANGE";
    case R_START_NO_PLAN: return "START_NO_PLAN";
    case R_PLAN_BAD_TARGET: return "PLAN_BAD_TARGET";
    case R_PLAN_BAD_TIME: return "PLAN_BAD_TIME";
    case R_PLAN_BAD_LIMITS: return "PLAN_BAD_LIMITS";
    case R_PLAN_WINDOW_MOVED: return "PLAN_WINDOW_MOVED";
    case R_PLAN_BAD_IMPORT: return "PLAN_BAD_IMPORT";
    case R_END_OWNER: return "END_OWNER";
    case R_END_LEASE_TIMER: return "END_LEASE_TIMER";
    case R_END_VERIFY_FAILED: return "END_VERIFY_FAILED";
    case R_END_REBOOT: return "END_REBOOT";
    case R_END_TIME_UNTRUSTED: return "END_TIME_UNTRUSTED";
    case R_END_TELEMETRY_LOST: return "END_TELEMETRY_LOST";
    case R_END_SOC_JUMP: return "END_SOC_JUMP";
    case R_END_PLAN_LOST: return "END_PLAN_LOST";
    case R_END_TARGET_REACHED: return "END_TARGET_REACHED";
    case R_RESTORE_OWNER: return "RESTORE_OWNER";
    case R_RESTORE_HOLD_BOUND: return "RESTORE_HOLD_BOUND";
    case R_RESTORE_CHARGING_OVER: return "RESTORE_CHARGING_OVER";
    case R_RESTORE_IMPORT_OK: return "RESTORE_IMPORT_OK";
    case R_RESTORE_NO_RISE: return "RESTORE_NO_RISE";
    case R_HOLD_IMPORT_TEST: return "HOLD_IMPORT_TEST";
    case R_HOLD_CT_UNAVAILABLE: return "HOLD_CT_UNAVAILABLE";
    case R_CT_BLIND: return "CT_BLIND";
    case R_IMPORT_PROTECT_FAILED: return "IMPORT_PROTECT_FAILED";
    default: return "UNKNOWN";
  }
}

// ---------------------------------------------------------------------------------------------------------
// Small arithmetic helpers
// ---------------------------------------------------------------------------------------------------------
constexpr uint32_t elapsed_ms(uint32_t now_ms, uint32_t then_ms) { return (uint32_t) (now_ms - then_ms); }

// A stamp is fresh when it was ever set (0 = never) and is at most max_ms old (uptime, wrap safe).
constexpr bool fresh(uint32_t now_ms, uint32_t last_ms, uint32_t max_ms) {
  return last_ms != 0u && elapsed_ms(now_ms, last_ms) <= max_ms;
}

constexpr uint16_t floor5(uint16_t a) { return (uint16_t) (a - a % kStepA); }
constexpr uint16_t imin16(uint16_t a, uint16_t b) { return a < b ? a : b; }
constexpr uint16_t imax16(uint16_t a, uint16_t b) { return a > b ? a : b; }
constexpr bool valid_amps(uint16_t a, uint16_t lo, uint16_t hi) { return a >= lo && a <= hi && a % kStepA == 0; }

// The charger's AC draw at a register-230 current: linear in the current, 8,985 W at 185 A (measured, 29 Nov
// ten nights). Conservative for currents above the natural 157.9 A plateau (the real draw does not rise there).
constexpr int32_t charger_ac_w(uint16_t a) { return (int32_t) (((uint32_t) a * (uint32_t) kChargerAcW185 + 92u) / 185u); }

// The staged floor (0 = default) raised by the plan's own floor, never below the hard floor.
constexpr uint16_t effective_floor(uint16_t staged_a, uint16_t plan_floor_a) {
  return imax16(kHardFloorA, imax16(staged_a == 0 ? kFloorDefaultA : staged_a, plan_floor_a));
}

// The floor of the PROTECTIVE (reactive) path (Phase 2 fix B, G6): the dongle's own default floor, raised only by the dongle's own staged
// minimum. The plan's floor (a Home Assistant helper that a restart returns to its default) is an ORDINARY-operation limit and never
// limits what protects the system from an import above the ceiling.
constexpr uint16_t protective_floor(uint16_t staged_a) { return imax16(kFloorDefaultA, staged_a); }

// min(maximum, O, 210 read fresh, the plan's ceiling), rounded DOWN to a multiple of 5 A, never above 185 A.
// An original that is not a valid 120..185 A value (start_check() never lets one through) leaves NO ceiling (0).
constexpr uint16_t effective_ceiling(uint16_t max_a, uint16_t orig_a, uint16_t reg210_a, uint16_t plan_ceiling_a) {
  if (!valid_amps(orig_a, kOriginalMinA, kOriginalMaxA)) return 0;
  uint16_t c = imin16(max_a, imin16(orig_a, reg210_a));  // O <= 185 A, so the ceiling never exceeds 185 A
  if (plan_ceiling_a != 0) c = imin16(c, plan_ceiling_a);
  return floor5(c);
}

constexpr bool soc_jump(uint8_t prev, uint8_t now) {
  return now > 100 || (uint16_t) now > (uint16_t) prev + kSocJumpUp || (uint16_t) prev > (uint16_t) now + kSocFall;
}

// The ceiling latched at lease start: the plan's value, 0 = none = the 11 kW default.
constexpr uint32_t import_ceiling_latch(uint32_t plan_w) { return plan_w == 0u ? kImportCeilingDefaultW : plan_w; }

// ---------------------------------------------------------------------------------------------------------
// Lease states and the transition table
// ---------------------------------------------------------------------------------------------------------
enum State : uint8_t {
  LS_IDLE = 0,
  LS_STARTING = 1,
  LS_ACTIVE = 2,
  LS_HOLDING = 3,
  LS_RESTORING = 4,
  LS_OPERATOR = 5,
  LS_BLOCKED = 6,
};
constexpr uint8_t kInvalidState = 0xFF;

enum Event : uint8_t {
  EV_START = 0,              // IDLE -> STARTING
  EV_START_VERIFIED = 1,     // STARTING -> ACTIVE
  EV_HOLD = 2,               // STARTING / ACTIVE -> HOLDING (automatic end, import test failed)
  EV_RESTORE = 3,            // STARTING / ACTIVE / HOLDING -> RESTORING (end allowed; owner END; idempotent)
  EV_RESTORE_VERIFIED = 4,   // RESTORING -> IDLE
  EV_FOREIGN = 5,            // any open state -> OPERATOR (nothing written)
  EV_RESTORE_LOCKOUT = 6,    // RESTORING -> OPERATOR (second verify mismatch)
  EV_ACCEPT = 7,             // OPERATOR -> IDLE (recovery arm required, outside this core)
  EV_FORCE_RESTORE = 8,      // OPERATOR -> RESTORING (recovery arm required, outside this core)
  EV_METADATA_CORRUPT = 9,   // any -> BLOCKED
  EV_BOOT_OPEN = 10,         // IDLE (boot) -> ACTIVE: an open lease was loaded, never resumed
  EV_BOOT_OPERATOR = 11,     // IDLE (boot) -> OPERATOR: durable operator lockout
};

constexpr uint8_t transition(uint8_t state, uint8_t event) {
  switch (event) {
    case EV_START:
      return state == LS_IDLE ? (uint8_t) LS_STARTING : kInvalidState;
    case EV_START_VERIFIED:
      return state == LS_STARTING ? (uint8_t) LS_ACTIVE : kInvalidState;
    case EV_HOLD:
      return (state == LS_STARTING || state == LS_ACTIVE) ? (uint8_t) LS_HOLDING : kInvalidState;
    case EV_RESTORE:
      return (state == LS_STARTING || state == LS_ACTIVE || state == LS_HOLDING || state == LS_RESTORING)
                 ? (uint8_t) LS_RESTORING
                 : kInvalidState;
    case EV_RESTORE_VERIFIED:
      return state == LS_RESTORING ? (uint8_t) LS_IDLE : kInvalidState;
    case EV_FOREIGN:
      return (state == LS_STARTING || state == LS_ACTIVE || state == LS_HOLDING || state == LS_RESTORING)
                 ? (uint8_t) LS_OPERATOR
                 : kInvalidState;
    case EV_RESTORE_LOCKOUT:
      return state == LS_RESTORING ? (uint8_t) LS_OPERATOR : kInvalidState;
    case EV_ACCEPT:
      return state == LS_OPERATOR ? (uint8_t) LS_IDLE : kInvalidState;
    case EV_FORCE_RESTORE:
      return state == LS_OPERATOR ? (uint8_t) LS_RESTORING : kInvalidState;
    case EV_METADATA_CORRUPT:
      return state <= LS_BLOCKED ? (uint8_t) LS_BLOCKED : kInvalidState;
    case EV_BOOT_OPEN:
      return state == LS_IDLE ? (uint8_t) LS_ACTIVE : kInvalidState;
    case EV_BOOT_OPERATOR:
      return state == LS_IDLE ? (uint8_t) LS_OPERATOR : kInvalidState;
    default:
      return kInvalidState;
  }
}

constexpr const char *status_prefix(uint8_t state) {
  switch (state) {
    case LS_IDLE: return kStatusIdle;
    case LS_STARTING: return kStatusStarting;
    case LS_ACTIVE: return kStatusActive;
    case LS_HOLDING: return kStatusHolding;
    case LS_RESTORING: return kStatusRestoring;
    case LS_OPERATOR: return kStatusOperator;
    case LS_BLOCKED: return kStatusBlocked;
    default: return kStatusBlocked;
  }
}

// ---------------------------------------------------------------------------------------------------------
// The durable record (16 bytes, no padding) and the evidence set {O, V, P, Q}
// ---------------------------------------------------------------------------------------------------------
struct GentleChargeData {
  uint32_t end_epoch;         //  0  slot end + 10 min, fixed at START; the lease's own absolute timer and the hold bound
  uint8_t active_persisted;   //  4  0 until the START is verified
  uint8_t restore_requested;  //  5  durable "this lease must end"
  uint16_t reg230_original;   //  6  O: snapshot before the first write; the only restore target
  uint16_t reg230_intended;   //  8  V: last VERIFIED written value (== O until the first write)
  uint16_t reg230_pending;    // 10  P: a value whose write MAY have landed (== V when none in flight)
  uint16_t reg230_readback;   // 12  Q: owned differing readback after our own write; 0 = none
  uint8_t changes;            // 14  writes this lease (ordinary + forced), informational
  uint8_t last_reason;        // 15  Reason
};
static_assert(sizeof(GentleChargeData) == kRecordSize, "the Gentle record must be exactly 16 bytes");
static_assert(offsetof(GentleChargeData, end_epoch) == 0 && offsetof(GentleChargeData, active_persisted) == 4 &&
                  offsetof(GentleChargeData, restore_requested) == 5 && offsetof(GentleChargeData, reg230_original) == 6 &&
                  offsetof(GentleChargeData, reg230_intended) == 8 && offsetof(GentleChargeData, reg230_pending) == 10 &&
                  offsetof(GentleChargeData, reg230_readback) == 12 && offsetof(GentleChargeData, changes) == 14 &&
                  offsetof(GentleChargeData, last_reason) == 15,
              "Gentle record field offsets must be 0/4/5/6/8/10/12/14/15");
static_assert(std::is_trivially_copyable<GentleChargeData>::value, "the Gentle record must be trivially copyable");

// Retry pacing / operator lockout (own record, own tag; absent = automatic retries permitted: fail OPEN on pacing only).
struct GentleChargeRetryState {
  uint8_t operator_needed;
};
static_assert(sizeof(GentleChargeRetryState) == 1, "the Gentle retry record is one byte");

struct Evidence {
  uint16_t o;  // original
  uint16_t v;  // last verified
  uint16_t p;  // pending
  uint16_t q;  // owned differing readback, 0 = none
};
constexpr Evidence ev_start(uint16_t o) { return Evidence{o, o, o, 0}; }
// The write-ahead commit {V, P}: P is set (and committed) BEFORE the read and the write; V stays.
constexpr Evidence ev_before_write(Evidence e, uint16_t p) { e.p = p; return e; }
// V advances to P in RAM only AFTER the exact reread.
constexpr Evidence ev_after_verify(Evidence e) { e.v = e.p; return e; }
constexpr Evidence ev_readback(Evidence e, uint16_t q) { e.q = q; return e; }

// The ONE rebuild site: every commit of the record builds it here, so V, P and Q can never be dropped.
constexpr GentleChargeData make_record(uint32_t end_epoch, bool active, bool restore_requested, Evidence e,
                                       uint8_t changes, uint8_t last_reason) {
  GentleChargeData d{};
  d.end_epoch = end_epoch;
  d.active_persisted = active ? 1 : 0;
  d.restore_requested = restore_requested ? 1 : 0;
  d.reg230_original = e.o;
  d.reg230_intended = e.v;
  d.reg230_pending = e.p;
  d.reg230_readback = e.q;
  d.changes = changes;
  d.last_reason = last_reason;
  return d;
}
constexpr Evidence evidence_of(const GentleChargeData &d) {
  return Evidence{d.reg230_original, d.reg230_intended, d.reg230_pending, d.reg230_readback};
}

enum DecodeStatus : uint8_t {
  DEC_OK = 0,
  DEC_WRONG_SIZE = 1,
  DEC_BAD_FLAG = 2,
  DEC_BAD_ORIGINAL = 3,
  DEC_BAD_EVIDENCE = 4,
  DEC_BAD_COUNT = 5,
  DEC_BAD_REASON = 6,
  DEC_BAD_END = 7,
};

// Fail closed: a loaded record that is not exactly what this firmware writes is NOT trusted (the caller treats a
// non-DEC_OK record under a RESTORE_REQUIRED marker as RECOVERY BLOCKED: writes locked, nothing cleared).
constexpr uint8_t validate(const GentleChargeData &d) {
  if (d.active_persisted > 1 || d.restore_requested > 1) return DEC_BAD_FLAG;
  if (!valid_amps(d.reg230_original, kOriginalMinA, kOriginalMaxA)) return DEC_BAD_ORIGINAL;
  if (!valid_amps(d.reg230_intended, kHardFloorA, d.reg230_original) ||
      !valid_amps(d.reg230_pending, kHardFloorA, d.reg230_original))
    return DEC_BAD_EVIDENCE;
  if (d.changes > kMaxChanges) return DEC_BAD_COUNT;
  if (d.last_reason > kReasonMax) return DEC_BAD_REASON;
  if (d.end_epoch == 0u) return DEC_BAD_END;
  return DEC_OK;
}

constexpr void put16(uint8_t *b, uint16_t v) {
  b[0] = (uint8_t) (v & 0xFFu);
  b[1] = (uint8_t) ((v >> 8) & 0xFFu);
}
constexpr uint16_t get16(const uint8_t *b) { return (uint16_t) ((uint16_t) b[0] | ((uint16_t) b[1] << 8)); }

// Explicit little-endian byte image (the ESP32 is little-endian; the host test pins that it equals the struct bytes).
constexpr void encode(const GentleChargeData &d, uint8_t *out) {
  out[0] = (uint8_t) (d.end_epoch & 0xFFu);
  out[1] = (uint8_t) ((d.end_epoch >> 8) & 0xFFu);
  out[2] = (uint8_t) ((d.end_epoch >> 16) & 0xFFu);
  out[3] = (uint8_t) ((d.end_epoch >> 24) & 0xFFu);
  out[4] = d.active_persisted;
  out[5] = d.restore_requested;
  put16(out + 6, d.reg230_original);
  put16(out + 8, d.reg230_intended);
  put16(out + 10, d.reg230_pending);
  put16(out + 12, d.reg230_readback);
  out[14] = d.changes;
  out[15] = d.last_reason;
}

constexpr uint8_t decode(const uint8_t *b, size_t n, GentleChargeData &out) {
  out = GentleChargeData{};
  if (b == nullptr || n != kRecordSize) return DEC_WRONG_SIZE;
  out.end_epoch = (uint32_t) b[0] | ((uint32_t) b[1] << 8) | ((uint32_t) b[2] << 16) | ((uint32_t) b[3] << 24);
  out.active_persisted = b[4];
  out.restore_requested = b[5];
  out.reg230_original = get16(b + 6);
  out.reg230_intended = get16(b + 8);
  out.reg230_pending = get16(b + 10);
  out.reg230_readback = get16(b + 12);
  out.changes = b[14];
  out.last_reason = b[15];
  return validate(out);
}

// ---------------------------------------------------------------------------------------------------------
// The marker and boot classification
// ---------------------------------------------------------------------------------------------------------
enum MarkerKind : uint8_t { MK_CLEAR = 0, MK_RESTORE_REQUIRED = 1, MK_PENDING_CLEAR = 2, MK_MALFORMED = 3 };

constexpr uint8_t decode_marker(uint32_t magic, uint8_t state) {
  if (magic != kMarkerMagic) return MK_MALFORMED;
  if (state == 0) return MK_CLEAR;
  if (state == 1) return MK_RESTORE_REQUIRED;
  if (state == 2) return MK_PENDING_CLEAR;
  return MK_MALFORMED;
}

// ecco_durable::LoadStatus numbering (pinned by the host test).
enum LoadResult : uint8_t { LOAD_OK = 0, LOAD_ABSENT = 1, LOAD_WRONG_SIZE = 2, LOAD_READ_ERROR = 3 };

enum BootAction : uint8_t {
  BOOT_NONE = 0,        // nothing owed
  BOOT_CLEAR_ONLY = 1,  // restore already verified: no inverter write, only the commit to CLEAR remains
  BOOT_RESTORE = 2,     // restore owed: load the record, never resume, classify the live 230, end per the hold rule
  BOOT_OPERATOR = 3,    // durable operator lockout: OPERATOR DECISION REQUIRED, no automatic write
  BOOT_BLOCKED = 4,     // unreadable / malformed record: RECOVERY BLOCKED, writes locked, nothing cleared
};

struct BootIn {
  uint8_t marker_load = LOAD_READ_ERROR;
  uint32_t marker_magic = 0;
  uint8_t marker_state = 0xFF;
  uint8_t data_load = LOAD_READ_ERROR;
  uint8_t data_status = DEC_WRONG_SIZE;  // validate() of the loaded record
  bool retry_operator_needed = false;    // an absent retry record reads false (pacing only)
};

// Only a marker that is genuinely absent is evidence of "no obligation" (SG-06): every other failure is BLOCKED.
constexpr uint8_t boot_decide(const BootIn &b) {
  if (b.marker_load == LOAD_ABSENT) return BOOT_NONE;
  if (b.marker_load != LOAD_OK) return BOOT_BLOCKED;
  const uint8_t mk = decode_marker(b.marker_magic, b.marker_state);
  if (mk == MK_MALFORMED) return BOOT_BLOCKED;
  if (mk == MK_CLEAR) return BOOT_NONE;
  if (mk == MK_PENDING_CLEAR) return BOOT_CLEAR_ONLY;
  if (b.data_load != LOAD_OK || b.data_status != DEC_OK) return BOOT_BLOCKED;
  if (b.retry_operator_needed) return BOOT_OPERATOR;
  return BOOT_RESTORE;
}

// ---------------------------------------------------------------------------------------------------------
// Restore classifier {O, V, P, Q}
// ---------------------------------------------------------------------------------------------------------
enum Classification : uint8_t { CL_COMMS = 0, CL_ORIGINAL = 1, CL_OWNED = 2, CL_FOREIGN = 3 };
enum RestoreRoute : uint8_t { RT_BACKOFF = 0, RT_SKIP_WRITE = 1, RT_WRITE = 2, RT_OPERATOR = 3 };

// A fresh read of 230 (never the config-poll cache): O -> nothing to write; V, P or Q -> ours, write O; else FOREIGN.
constexpr uint8_t classify_restore(bool read_ok, uint16_t live, Evidence e) {
  if (!read_ok) return CL_COMMS;
  if (live == e.o) return CL_ORIGINAL;
  if (live == e.v || live == e.p || (e.q != 0 && live == e.q)) return CL_OWNED;
  return CL_FOREIGN;
}

constexpr uint8_t restore_route(uint8_t classification) {
  switch (classification) {
    case CL_COMMS: return RT_BACKOFF;
    case CL_ORIGINAL: return RT_SKIP_WRITE;
    case CL_OWNED: return RT_WRITE;
    default: return RT_OPERATOR;
  }
}

// ---------------------------------------------------------------------------------------------------------
// Start
// ---------------------------------------------------------------------------------------------------------
struct StartIn {
  bool armed = false;                 // gentle_charge_write_enable
  bool other_lease_or_owed = true;    // Free Power, Dump, register 244, manual TOU write in flight, or any of their restores owed
  bool gentle_restore_owed = true;    // a Gentle obligation (marker not CLEAR)
  bool time_trusted = false;          // NTP synced and valid
  bool telemetry_fresh = false;       // SOC, grid CT, battery frames within 90 s
  bool grid_connected = false;
  bool inverter_fault = true;         // any inverter warning or fault
  bool reg210_fresh = false;
  bool reg230_fresh = false;
  uint16_t reg230_a = 0;              // the live 230 = the original O to snapshot
  bool plan_valid = false;            // a valid plan (window end, age) exists
};

// START writes nothing to the inverter: this only decides whether the snapshot may be taken. R_ACCEPT = go.
constexpr uint8_t start_check(const StartIn &s) {
  if (!s.armed) return R_START_NOT_ARMED;
  if (s.other_lease_or_owed) return R_START_OTHER_LEASE;
  if (s.gentle_restore_owed) return R_START_RESTORE_OWED;
  if (!s.time_trusted) return R_START_TIME_UNTRUSTED;
  if (!s.telemetry_fresh) return R_START_TELEMETRY_STALE;
  if (!s.grid_connected) return R_START_GRID_LOST;
  if (s.inverter_fault) return R_START_INVERTER_FAULT;
  if (!s.reg210_fresh) return R_START_REG210_STALE;
  if (!s.reg230_fresh) return R_START_REG230_STALE;
  if (!valid_amps(s.reg230_a, kOriginalMinA, kOriginalMaxA)) return R_START_ORIGINAL_RANGE;
  if (!s.plan_valid) return R_START_NO_PLAN;
  return R_ACCEPT;
}

// ---------------------------------------------------------------------------------------------------------
// The plan (gentle_charge_set_plan): what Home Assistant sends every 5 minutes
// ---------------------------------------------------------------------------------------------------------
struct PlanIn {
  uint8_t target_soc = 0;
  uint32_t aim_epoch = 0;
  uint32_t window_end_epoch = 0;
  uint16_t ceiling_a = 0;          // 0 = none
  uint16_t floor_a = 0;            // 0 = none
  uint16_t request_a = 0;          // 0 = no request (a heartbeat); judged by check_request(), not here
  uint32_t seq = 0;
  uint32_t import_ceiling_w = 0;   // 0 = none (the 11 kW default)
  bool time_trusted = false;       // context
  uint32_t now_epoch = 0;          // context
  uint32_t last_seq = kNever;      // context: the newest sequence number accepted so far (fail closed: nothing is newer)
  uint32_t latched_window_end = 0; // context: the window end latched at START (0 = not started yet)
};

constexpr uint8_t plan_check(const PlanIn &p) {
  if (!p.time_trusted) return R_TIME_UNTRUSTED;
  if (p.seq <= p.last_seq) return R_PLAN_SEQ;
  if (p.target_soc < 1 || p.target_soc > 100) return R_PLAN_BAD_TARGET;
  if (p.aim_epoch == 0u || p.window_end_epoch <= p.now_epoch ||
      (uint64_t) p.window_end_epoch > (uint64_t) p.now_epoch + kMaxWindowAheadS || p.aim_epoch > p.window_end_epoch)
    return R_PLAN_BAD_TIME;
  if (p.latched_window_end != 0u) {
    const uint32_t d = p.window_end_epoch > p.latched_window_end ? p.window_end_epoch - p.latched_window_end
                                                                  : p.latched_window_end - p.window_end_epoch;
    if (d > kWindowTolS) return R_PLAN_WINDOW_MOVED;
  }
  if ((p.ceiling_a != 0 && !valid_amps(p.ceiling_a, kHardFloorA, kOriginalMaxA)) ||
      (p.floor_a != 0 && !valid_amps(p.floor_a, kHardFloorA, kOriginalMaxA)) ||
      (p.ceiling_a != 0 && p.floor_a != 0 && p.floor_a > p.ceiling_a))
    return R_PLAN_BAD_LIMITS;
  if (p.import_ceiling_w != 0u && (p.import_ceiling_w < kImportCeilingMinW || p.import_ceiling_w > kImportCeilingMaxW))
    return R_PLAN_BAD_IMPORT;
  return R_ACCEPT;
}

constexpr bool plan_lost(uint32_t plan_age_s) { return plan_age_s > kPlanMaxAgeS; }  // kNever (no plan) is lost too

// ---------------------------------------------------------------------------------------------------------
// A change: check_request(), then (under the write mutex) prewrite_check(), the write, verify_check()
// ---------------------------------------------------------------------------------------------------------
enum RequestSource : uint8_t { SRC_PLAN = 0, SRC_IMPORT = 1 };

struct RequestIn {
  uint8_t lease_state = LS_IDLE;
  uint8_t src = SRC_PLAN;
  uint16_t request_a = 0;
  uint16_t orig_a = 0;             // O from the durable snapshot
  uint16_t v_a = 0;                // V: the verified value in force
  uint16_t max_a = 0;              // the staged maximum current latched at START
  uint16_t floor_a = 0;            // the staged minimum current (0 = default 120 A)
  uint16_t plan_ceiling_a = 0;     // the plan's ceiling, 0 = none
  uint16_t plan_floor_a = 0;       // the plan's floor, 0 = none
  bool reg210_fresh = false;
  uint16_t reg210_a = 0;           // register 210 read fresh just before
  bool time_trusted = false;
  bool soc_fresh = false;
  bool bus_ok = false;             // write bus gate open and mutex free
  uint32_t plan_age_s = kNever;
  uint32_t plan_seq = 0;
  uint32_t last_eval_seq = kNever; // the newest plan sequence already evaluated
  uint32_t since_last_write_s = 0; // kNever = no write yet this lease
  uint8_t ordinary_writes = kMaxOrdinaryChanges;
  uint8_t forced_writes = kMaxForcedDecreases;
  uint32_t now_epoch = 0;
  uint32_t aim_epoch = 0;
  uint8_t soc = 0;
  uint8_t target_soc = 100;
};

struct RequestOut {
  uint8_t reason = R_NOT_ACTIVE;   // R_ACCEPT: apply; anything else: REFUSED, nothing written, register unchanged
  bool forced = false;             // a forced decrease (counts against the cap of 3)
};

// The first failing rule wins (the order is part of the contract). PLAN source: lease ACTIVE, bus, time, telemetry, register 210,
// plan age and sequence, multiple of 5, ceiling vs floor, floor, ceiling (min of the staged maximum, O, 210 and the plan's ceiling),
// no-change, forced-must-reduce and forced-target (the ceiling), settle (forced), the reserved last forced write, the cap of forced decreases,
// then for an ordinary change: no increase once the forced budget is spent (R_RAISE_AFTER_FORCED_CAP), dwell, budget, slew, last hour, taper;
// a plan change is FORCED only by a 210 fall below V, and it can use at most kMaxForcedDecreases - 1 of the forced writes (the last one is
// reserved for the protective answer). IMPORT source (the dongle's own protective answer, sized by import_protect()):
// lease ACTIVE, HOLDING or RESTORING (held), bus, multiple of 5, the PROTECTIVE floor (protective_floor(): never the plan's floor), a strict
// reduction, the cap of forced decreases, and the LAST permitted forced decrease goes straight to the protective floor (R_FORCED_TARGET
// otherwise). It needs no clock, no SOC, no register 210 and no plan (it must keep working from dongle-local data), and the settle is judged
// by import_protect() with the expected drop of the write still settling. Any other source is refused.
constexpr RequestOut check_request(const RequestIn &r) {
  RequestOut o{};
  if (r.src != SRC_PLAN && r.src != SRC_IMPORT) return o;
  if (r.src == SRC_IMPORT ? (r.lease_state != LS_ACTIVE && r.lease_state != LS_HOLDING && r.lease_state != LS_RESTORING) : r.lease_state != LS_ACTIVE) return o;
  if (!r.bus_ok) { o.reason = R_BUS_BUSY; return o; }
  if (r.src == SRC_IMPORT) {
    if (r.request_a % kStepA) { o.reason = R_NOT_MULTIPLE; return o; }
    const uint16_t pf = protective_floor(r.floor_a);
    if (r.request_a < pf) { o.reason = R_BELOW_FLOOR; return o; }
    if (r.request_a >= r.v_a) { o.reason = R_NOT_REDUCTION; return o; }
    if (r.forced_writes > kMaxForcedDecreases - 1) { o.reason = R_FORCED_CAP; return o; }
    if (r.forced_writes == kMaxForcedDecreases - 1 && r.request_a != pf) { o.reason = R_FORCED_TARGET; return o; }
    o.reason = R_ACCEPT; o.forced = true; return o;
  }
  if (!r.time_trusted) { o.reason = R_TIME_UNTRUSTED; return o; }
  if (!r.soc_fresh) { o.reason = R_TELEMETRY_STALE; return o; }
  if (!r.reg210_fresh) { o.reason = R_REGISTER_STALE; return o; }
  if (r.plan_age_s > kPlanMaxAgeS) { o.reason = R_PLAN_STALE; return o; }
  if (r.plan_seq <= r.last_eval_seq) { o.reason = R_PLAN_SEQ; return o; }
  if (r.request_a % kStepA != 0) { o.reason = R_NOT_MULTIPLE; return o; }
  const uint16_t lo = effective_floor(r.floor_a, r.plan_floor_a);
  const uint16_t hi = effective_ceiling(r.max_a, r.orig_a, r.reg210_a, r.plan_ceiling_a);
  if (hi < lo) { o.reason = R_CEILING_BELOW_FLOOR; return o; }
  if (r.request_a < lo) { o.reason = R_BELOW_FLOOR; return o; }
  if (r.request_a > hi) { o.reason = R_ABOVE_CEILING; return o; }
  if (r.request_a == r.v_a) { o.reason = R_NO_CHANGE; return o; }
  // FORCED (a plan request) means exactly one thing: register 210 fell below the value in force (the inverter's own charge ceiling
  // min(O, 210)). The plan's ceiling and the staged maximum are ORDINARY limits: a request that merely follows a lower plan ceiling is
  // refused by slew, dwell, budget, last hour and taper like any other change (Home Assistant asks again).
  const uint16_t hi210 = floor5(imin16(r.orig_a, r.reg210_a));
  const bool forced = r.v_a > hi210;
  if (forced) {
    // A forced decrease is exempt from the slew and the dwell, but ONLY for the write it exists for: straight to the ceiling.
    if (r.request_a != hi) { o.reason = R_FORCED_TARGET; return o; }
    if (r.since_last_write_s < kSettleS) { o.reason = R_SETTLING; return o; }
    // the last permitted forced write is reserved for the protective answer, which sends it straight to the floor
    if (r.forced_writes >= kMaxForcedDecreases - 1) { o.reason = R_FORCED_CAP; return o; }
    o.reason = R_ACCEPT;
    o.forced = true;
    return o;
  }
  // Once the forced budget is spent nothing may raise the current any more (the protective answer has run out; the value only goes down or is restored).
  if (r.request_a > r.v_a && r.forced_writes >= kMaxForcedDecreases) { o.reason = R_RAISE_AFTER_FORCED_CAP; return o; }
  if (r.since_last_write_s < kDwellS) { o.reason = R_DWELL; return o; }
  if (r.ordinary_writes >= kMaxOrdinaryChanges) { o.reason = R_CHANGE_BUDGET; return o; }
  const int32_t step = (int32_t) r.request_a - (int32_t) r.v_a;
  if ((step < 0 ? -step : step) > (int32_t) kSlewA) { o.reason = R_SLEW; return o; }
  if (r.request_a < r.v_a && (uint64_t) r.now_epoch + kLastHourS >= (uint64_t) r.aim_epoch) { o.reason = R_LAST_HOUR; return o; }
  if ((int32_t) r.target_soc - (int32_t) r.soc <= kTaperPoints) { o.reason = R_TAPER; return o; }
  o.reason = R_ACCEPT;
  return o;
}

// The ONLY write descriptor this core can produce: register 230, one word, a multiple of 5 A within [60 A, O].
// Defence in depth: it holds whatever check_request() said.
struct WriteOp {
  bool valid = false;
  uint16_t address = 0;
  uint16_t count = 0;
  uint16_t value = 0;
};
constexpr WriteOp write_op(uint16_t value, uint16_t orig_a) {
  WriteOp w{};
  if (!valid_amps(orig_a, kOriginalMinA, kOriginalMaxA) || !valid_amps(value, kHardFloorA, orig_a)) return w;
  w.valid = true;
  w.address = kRegister;
  w.count = 1;
  w.value = value;
  return w;
}

enum PrewriteOutcome : uint8_t { PW_WRITE = 0, PW_FOREIGN = 1, PW_ABORT = 2, PW_ALREADY = 3 };
// The ownership read under the mutex: 230 must equal V. A foreign value is never written over. A live value equal to the pending P
// (live differs from V here: an earlier attempt of ours whose write may have landed, its answer lost) is OURS and already in place: nothing
// is written, the exact reread that follows confirms it (this is what makes a protective retry after a failed write exact).
constexpr uint8_t prewrite_check(bool read_ok, uint16_t live, uint16_t v, uint16_t p) {
  if (!read_ok) return PW_ABORT;  // no answer: no write; retried next tick (protective) or the common end path (plan)
  if (live == v) return PW_WRITE;
  if (p >= kHardFloorA && live == p) return PW_ALREADY;
  return PW_FOREIGN;
}

enum VerifyOutcome : uint8_t { VF_OK = 0, VF_MISMATCH = 1, VF_NO_ANSWER = 2 };
// The exact reread of the word just written. A differing readback is kept as Q before the restore path.
constexpr uint8_t verify_check(bool read_ok, uint16_t readback, uint16_t p) {
  if (!read_ok) return VF_NO_ANSWER;
  return readback == p ? (uint8_t) VF_OK : (uint8_t) VF_MISMATCH;
}

enum RestoreVerify : uint8_t { RV_OK = 0, RV_RETRY = 1, RV_LOCKOUT = 2, RV_NO_ANSWER = 3 };
// The restore's exact reread: the first mismatch retries by backoff, the second sets the durable operator lockout.
constexpr uint8_t restore_verify(bool read_ok, uint16_t readback, uint16_t orig_a, uint8_t prior_mismatches) {
  if (!read_ok) return RV_NO_ANSWER;
  if (readback == orig_a) return RV_OK;
  return prior_mismatches == 0 ? (uint8_t) RV_RETRY : (uint8_t) RV_LOCKOUT;
}

// ---------------------------------------------------------------------------------------------------------
// The import rule: answered by a protective forced DECREASE sized to the excess, never by restoring
// ---------------------------------------------------------------------------------------------------------
constexpr bool ct_plausible(bool ct_ok, int32_t mean_w) {
  return ct_ok && mean_w > -kGridPlausibleW && mean_w < kGridPlausibleW;
}

// The amps form of the import protection: a measured grid current (centi-amps, import positive) expressed as power at the LOWEST plausible
// supply voltage, i.e. the supply's current limit as a power ceiling (ceiling_W / kSupplyMinVoltageV amps). The estimate used is the larger
// of the CT power and this figure, so the amps form can only ADD protection (a mis-signed or missing current changes nothing).
constexpr int32_t import_latest_w(int32_t ct_w, bool cur_ok, int32_t cur_ca) {
  if (!cur_ok || cur_ca <= 0 || cur_ca >= kCurrentPlausibleCa) return ct_w;
  const int32_t w = (int32_t) (((int64_t) cur_ca * (int64_t) kSupplyMinVoltageV) / 100);
  return w > ct_w ? w : ct_w;
}

// The import reduction that lowering register 230 from `from_a` to `to_a` is expected to bring (the charger's AC draw, linear in the
// current, but nothing above the plateau knee: those amps buy no reduction).
constexpr int32_t expected_drop_w(uint16_t from_a, uint16_t to_a) {
  const uint16_t f = from_a < kPlateauKneeA ? from_a : kPlateauKneeA;
  return f > to_a ? charger_ac_w(f) - charger_ac_w(to_a) : 0;
}

// The protective target for an import excess: the largest multiple of 5 A that removes at least the excess starting from the effective
// current min(V, knee), never below the floor, always a reduction of V. 0 = none (at the floor, or no excess).
constexpr uint16_t decrease_target(int32_t excess_w, uint16_t v_a, uint16_t floor_a) {
  if (excess_w <= 0 || v_a < floor_a + kStepA) return 0;
  const int32_t start = v_a < kPlateauKneeA ? (int32_t) v_a : (int32_t) kPlateauKneeA;
  const int32_t need = (int32_t) (((int64_t) excess_w * 185 + (int64_t) (kChargerAcW185 - 1)) / (int64_t) kChargerAcW185);  // ceil(excess x 185 / 8985)
  const int32_t t = start - need;
  if (t <= (int32_t) floor_a) return floor_a;
  return (uint16_t) (t - t % (int32_t) kStepA);  // above the floor (a 5 A multiple), so never below it
}

struct ImportStep {
  uint16_t request_a = 0;  // 0 = nothing to write
  uint8_t reason = R_NONE; // R_IMPORT_STEPDOWN (write request_a), R_IMPORT_AT_FLOOR or R_FORCED_CAP (cannot act, surface it), or R_NONE
};
// The protective answer, judged EVERY tick, in every state that holds a value (ACTIVE, HOLDING, a held RESTORING), from dongle-local data:
//   breach = the 30 s mean above the ceiling, or the latest sample above it by more than kImportSpikeMarginW (the mean lags a sudden step by half;
//            the latest sample is the full step; the margin keeps a one-frame glitch from acting on its own);
//   excess = max(mean, latest) - ceiling, answered at the FIRST tick that detects it with a decrease sized to the excess (decrease_target());
//   settle = while the previous write is still settling (< 90 s) the CT cannot show its effect yet: the excess is corrected by that write's
//            expected drop (drop_w) and a second decrease needs the corrected import above the ceiling by more than kImportMarginW, so the
//            response is neither doubled nor late; after the settle the measured excess is used as it is.
// The last permitted forced decrease (forced_writes == kMaxForcedDecreases - 1) is not sized: it goes straight to the floor (fix C).
// At the floor, or with the forced budget spent: nothing can be written; the reason says which, and the caller raises the condition.
constexpr ImportStep import_protect(bool ct_ok, int32_t mean_w, int32_t latest_w, uint32_t ceiling_w, uint16_t v_a, uint16_t floor_a,
                                    uint8_t forced_writes, uint32_t since_write_s, int32_t drop_w) {
  ImportStep s{};
  if (!ct_plausible(ct_ok, mean_w) || latest_w <= -kGridPlausibleW || latest_w >= kGridPlausibleW) return s;
  const int64_t c = (int64_t) ceiling_w;
  if ((int64_t) mean_w <= c && (int64_t) latest_w <= c + kImportSpikeMarginW) return s;
  const bool settling = since_write_s < kSettleS;
  int64_t e = (int64_t) (mean_w > latest_w ? mean_w : latest_w);
  if (settling) e -= (int64_t) drop_w;
  if (e <= c + (settling ? kImportMarginW : 0)) return s;
  if (v_a < floor_a + kStepA) { s.reason = R_IMPORT_AT_FLOOR; return s; }
  if (forced_writes >= kMaxForcedDecreases) { s.reason = R_FORCED_CAP; return s; }
  // the LAST permitted forced decrease goes straight to the floor: a budget that ends above the floor would leave an unmanaged value
  s.request_a = forced_writes == kMaxForcedDecreases - 1 ? floor_a : decrease_target((int32_t) (e - c), v_a, floor_a);
  s.reason = R_IMPORT_STEPDOWN;
  return s;
}

// The restore test: 30 s mean grid CT + the rise the restore would cause (the charger power difference) + 100 W
// stays within the ceiling. An unavailable or implausible CT reading fails the test.
constexpr bool restore_import_ok(bool ct_ok, int32_t mean_w, uint32_t ceiling_w, uint16_t orig_a, uint16_t in_force_a) {
  if (!ct_plausible(ct_ok, mean_w)) return false;
  const int32_t rise = orig_a > in_force_a ? charger_ac_w(orig_a) - charger_ac_w(in_force_a) : 0;
  return (int64_t) mean_w + rise + kImportMarginW <= (int64_t) ceiling_w;
}

// ---------------------------------------------------------------------------------------------------------
// End, hold and restore
// ---------------------------------------------------------------------------------------------------------
// The lease's own bound in seconds of UPTIME since the lease began. RAM only (the record has no spare byte): it is recomputed
// from the durable end_epoch, never stored.
//   * A lease STARTED in this boot read a trusted clock at START (start_epoch): the bound is end_epoch - start_epoch, so the
//     uptime clock ends it at the same slot end + 10 minutes the trusted clock would, whatever happens to NTP afterwards.
//   * A lease FOUND OPEN at boot (start_epoch 0: the START reading died with the RAM) can be bounded by the clock only once the
//     clock is trusted again; while it is not, NOTHING bounds it by uptime (kNever): it ends through the import test or the owner's END
//     (the former 300 s boot grace restored without any measurement and is gone).
// An end at or before the start (never produced by a valid START) gives 0: restore at once. Never more than kMaxLeaseS.
constexpr uint32_t lease_bound_s(uint32_t start_epoch, uint32_t end_epoch) {
  if (start_epoch == 0u) return kNever;
  if (end_epoch <= start_epoch) return 0u;
  const uint32_t d = end_epoch - start_epoch;
  return d < kMaxLeaseS ? d : kMaxLeaseS;
}

// The slot end: slot end + 10 minutes by the trusted clock; while the clock is NOT trusted, the lease's own uptime bound (bound_s from
// lease_bound_s()). This is the ONLY release that restore_gate() does not test against the import.
constexpr bool slot_end_reached(bool time_trusted, uint32_t now_epoch, uint32_t end_epoch, uint32_t lease_age_s, uint32_t bound_s) {
  return (time_trusted && now_epoch >= end_epoch) || (!time_trusted && lease_age_s >= bound_s);
}

// The lease's own timer (the cause of an automatic end): the slot end, and kMaxLeaseS of uptime as the outer cap whatever the clock claims.
// The cap only STARTS the end: like every automatic end except the slot end it then passes the import test (restore_gate()).
constexpr bool bound_reached(bool time_trusted, uint32_t now_epoch, uint32_t end_epoch, uint32_t lease_age_s, uint32_t bound_s) {
  return slot_end_reached(time_trusted, now_epoch, end_epoch, lease_age_s, bound_s) || lease_age_s >= kMaxLeaseS;
}

enum GateAction : uint8_t { G_RESTORE = 0, G_HOLD = 1 };

struct GateIn {
  bool owner = false;               // the owner's END / RESTORE NOW: immediate, never gated
  bool charging_over = false;       // MEASURED: grid-sourced charge has ended (never derived from the plan's target or the SOC)
  bool time_trusted = false;
  uint32_t now_epoch = 0;
  uint32_t end_epoch = kNever;      // slot end + 10 min (durable)
  uint32_t lease_age_s = 0;         // monotonic seconds since the lease began (or since boot when found open)
  bool ct_ok = false;
  int32_t grid_mean_w = 0;          // 30 s mean of the grid CT, import positive
  int32_t grid_latest_w = 0;        // the latest CT sample (or its amps form, import_latest_w()): the import test judges max(mean, latest)
  uint32_t ceiling_w = kImportCeilingDefaultW;
  uint16_t orig_a = 0;
  uint16_t in_force_a = 0;          // the lowered value in force (the live read, else min(V, P))
  uint32_t bound_s = kMaxLeaseS;    // lease_bound_s(): the uptime bound while the clock is untrusted (the firmware always sets it)
};
struct GateOut {
  uint8_t action = G_HOLD;
  uint8_t reason = R_HOLD_CT_UNAVAILABLE;
};

// Owner: now. Otherwise at the FIRST of: the slot end (slot_end_reached(): the one ungated release), charging is over, nothing is lowered,
// the import test passes. Else HOLD (the missing or stale measurement, a missing clock and the uptime cap all hold; retried every tick).
// The import test judges the SAME estimate the protective answer uses (import_protect): the larger of the 30 s mean and the latest sample. The
// mean lags a sudden step by half, so a restore that the mean alone allows could raise a step the latest sample already shows (Phase 2 step A
// review: an automatic end on the tick of a +8 kW step restored into it); a restore is never asked for while the latest sample says no.
constexpr GateOut restore_gate(const GateIn &g) {
  GateOut o{};
  if (g.owner) { o.action = G_RESTORE; o.reason = R_RESTORE_OWNER; return o; }
  if (slot_end_reached(g.time_trusted, g.now_epoch, g.end_epoch, g.lease_age_s, g.bound_s)) { o.action = G_RESTORE; o.reason = R_RESTORE_HOLD_BOUND; return o; }
  if (g.charging_over) { o.action = G_RESTORE; o.reason = R_RESTORE_CHARGING_OVER; return o; }
  if (g.orig_a != 0 && g.in_force_a >= g.orig_a) { o.action = G_RESTORE; o.reason = R_RESTORE_NO_RISE; return o; }
  const int32_t est_w = g.grid_latest_w > g.grid_mean_w ? g.grid_latest_w : g.grid_mean_w;
  if (restore_import_ok(g.ct_ok, est_w, g.ceiling_w, g.orig_a, g.in_force_a)) { o.action = G_RESTORE; o.reason = R_RESTORE_IMPORT_OK; return o; }
  o.action = G_HOLD;
  o.reason = ct_plausible(g.ct_ok, est_w) ? (uint8_t) R_HOLD_IMPORT_TEST : (uint8_t) R_HOLD_CT_UNAVAILABLE;
  return o;
}

// The 15 s watchdog decision.
struct TickIn {
  uint8_t state = LS_IDLE;
  bool owner_end = false;            // STARTING / ACTIVE: the owner's END arrived; HOLDING / RESTORING: the end's durable cause is the owner's END (never gated)
  bool reboot_open = false;          // an open lease was found at boot (never resumed)
  bool time_trusted = false;
  uint32_t now_epoch = 0;
  uint32_t end_epoch = kNever;
  uint32_t lease_age_s = 0;
  uint32_t plan_age_s = kNever;
  bool telemetry_ok = false;         // SOC, grid CT and battery frames fresh (90 s)
  bool soc_jump = false;
  bool target_reached = false;       // the SOC reading reached the plan's target: an ordinary automatic end, restored ONLY through the import test
  bool charging_over = false;        // MEASURED: grid-sourced charge has ended (S3: battery charge power low for 3 frames); never from SOC or the plan
  bool verify_failed = false;        // a write sequence failed: the common end path
  bool ct_ok = false;
  int32_t grid_mean_w = 0;
  int32_t grid_latest_w = 0;         // the latest CT sample or its amps form (import_latest_w()): the gate's import test judges max(mean, latest)
  uint32_t ceiling_w = kImportCeilingDefaultW;
  uint16_t orig_a = 0;
  uint16_t in_force_a = 0;
  uint32_t bound_s = kMaxLeaseS;     // lease_bound_s(): the uptime bound while the clock is untrusted (the firmware always sets it)
};

// The cause of an automatic end (R_NONE when none): owner, lease timer, failed verify, reboot, clock, telemetry,
// SOC jump, plan lost, target reached. The first one wins. Every one of them except the owner's END goes through the import test
// in restore_gate(): target reached is the SOC reading meeting the plan's target, which does not prove grid charging has ended
// (the plan's target comes from Home Assistant and is not proven equal to the inverter's own TOU cap).
constexpr uint8_t end_trigger(const TickIn &t) {
  if (t.owner_end) return R_END_OWNER;
  if (bound_reached(t.time_trusted, t.now_epoch, t.end_epoch, t.lease_age_s, t.bound_s)) return R_END_LEASE_TIMER;
  if (t.verify_failed) return R_END_VERIFY_FAILED;
  if (t.reboot_open) return R_END_REBOOT;
  if (!t.time_trusted) return R_END_TIME_UNTRUSTED;
  if (!t.telemetry_ok) return R_END_TELEMETRY_LOST;
  if (t.soc_jump) return R_END_SOC_JUMP;
  if (plan_lost(t.plan_age_s)) return R_END_PLAN_LOST;
  if (t.target_reached) return R_END_TARGET_REACHED;
  return R_NONE;
}

enum TickAction : uint8_t { A_NONE = 0, A_RESTORE = 1, A_HOLD = 2 };
struct TickOut {
  uint8_t next_state = LS_IDLE;
  uint8_t action = A_NONE;
  uint8_t cause = R_NONE;        // the automatic-end cause (an R_END_*), R_NONE when none
  uint8_t gate_reason = R_NONE;  // the gate's answer (an R_RESTORE_* or R_HOLD_*), R_NONE when no end is in force
};

// HOLDING and RESTORING are states with an end already in force: every tick runs the gate again (a hold ends at the first release; a
// restore that is retried, or found owed at boot after a power cut, is gated like the first attempt, because it can land later than the gate
// that opened it). In both of them owner_end means "the end's DURABLE cause is the owner's END" (the firmware keeps it in last_reason and
// loads it at boot): the owner's END is never gated, an automatic end always is. A hold in RESTORING keeps the state RESTORING (the durable
// "must end" bit stays set; the restore worker simply is not asked until a release applies).
constexpr TickOut tick_decide(const TickIn &t) {
  TickOut o{};
  o.next_state = t.state;
  if (t.state != LS_STARTING && t.state != LS_ACTIVE && t.state != LS_HOLDING && t.state != LS_RESTORING) return o;
  const bool ending = t.state == LS_HOLDING || t.state == LS_RESTORING;
  o.cause = ending ? (t.owner_end ? (uint8_t) R_END_OWNER : (uint8_t) R_NONE) : end_trigger(t);
  if (o.cause == R_NONE && !ending) return o;
  GateIn g{};
  g.owner = o.cause == R_END_OWNER;
  g.charging_over = t.charging_over;  // measured only: target_reached is an automatic end that goes through the import test
  g.time_trusted = t.time_trusted;
  g.now_epoch = t.now_epoch;
  g.end_epoch = t.end_epoch;
  g.lease_age_s = t.lease_age_s;
  g.bound_s = t.bound_s;
  g.ct_ok = t.ct_ok;
  g.grid_mean_w = t.grid_mean_w;
  g.grid_latest_w = t.grid_latest_w;
  g.ceiling_w = t.ceiling_w;
  g.orig_a = t.orig_a;
  g.in_force_a = t.in_force_a;
  const GateOut r = restore_gate(g);
  o.gate_reason = r.reason;
  if (r.action == G_RESTORE) {
    o.next_state = LS_RESTORING;
    o.action = A_RESTORE;
  } else {
    o.next_state = t.state == LS_RESTORING ? (uint8_t) LS_RESTORING : (uint8_t) LS_HOLDING;
    o.action = A_HOLD;
  }
  return o;
}

// ---------------------------------------------------------------------------------------------------------
// Golden bases (a known-good input to mutate one field at a time; shared with the Python mirror)
// ---------------------------------------------------------------------------------------------------------
constexpr uint32_t kGoldenNow = 1000000u;

constexpr StartIn golden_start() {
  StartIn s{};
  s.armed = true;
  s.other_lease_or_owed = false;
  s.gentle_restore_owed = false;
  s.time_trusted = true;
  s.telemetry_fresh = true;
  s.grid_connected = true;
  s.inverter_fault = false;
  s.reg210_fresh = true;
  s.reg230_fresh = true;
  s.reg230_a = 185;
  s.plan_valid = true;
  return s;
}

constexpr PlanIn golden_plan() {
  PlanIn p{};
  p.target_soc = 100;
  p.window_end_epoch = kGoldenNow + 9000u;
  p.aim_epoch = kGoldenNow + 5400u;
  p.request_a = 150;
  p.seq = 5;
  p.time_trusted = true;
  p.now_epoch = kGoldenNow;
  p.last_seq = 4;
  return p;
}

constexpr RequestIn golden_request() {
  RequestIn r{};
  r.lease_state = LS_ACTIVE;
  r.src = SRC_PLAN;
  r.request_a = 150;
  r.orig_a = 185;
  r.v_a = 175;
  r.max_a = 185;
  r.reg210_fresh = true;
  r.reg210_a = 185;
  r.time_trusted = true;
  r.soc_fresh = true;
  r.bus_ok = true;
  r.plan_age_s = 100;
  r.plan_seq = 10;
  r.last_eval_seq = 9;
  r.since_last_write_s = 700;
  r.ordinary_writes = 2;
  r.forced_writes = 0;
  r.now_epoch = kGoldenNow;
  r.aim_epoch = kGoldenNow + 7200u;
  r.soc = 50;
  r.target_soc = 100;
  return r;
}

constexpr TickIn golden_tick() {
  TickIn t{};
  t.state = LS_ACTIVE;
  t.time_trusted = true;
  t.now_epoch = kGoldenNow;
  t.end_epoch = kGoldenNow + 7200u;
  t.lease_age_s = 600;
  t.plan_age_s = 100;
  t.telemetry_ok = true;
  t.ct_ok = true;
  t.grid_mean_w = 2000;
  t.grid_latest_w = 2000;
  t.orig_a = 185;
  t.in_force_a = 150;
  return t;
}

// ---- golden static_asserts (any compiler, native or the ESP32 cross compiler, proves them in the build; the host
// ---- test strips this block when it measures what the vectors alone kill) ----
static_assert(start_check(golden_start()) == R_ACCEPT, "golden: a good start is allowed");
static_assert(plan_check(golden_plan()) == R_ACCEPT, "golden: a good plan is accepted");
static_assert(check_request(golden_request()).reason == R_ACCEPT && !check_request(golden_request()).forced,
              "golden: a 25 A ordinary reduction is applied");
static_assert(classify_restore(true, 185, ev_start(185)) == CL_ORIGINAL, "golden: live == O needs no write");
static_assert(classify_restore(true, 150, Evidence{185, 175, 150, 0}) == CL_OWNED, "golden: live == P is ours");
static_assert(classify_restore(true, 160, Evidence{185, 175, 150, 0}) == CL_FOREIGN, "golden: a foreign value");
static_assert(restore_gate(GateIn{}).action == G_HOLD, "golden: the default gate input holds (fail closed)");
static_assert(tick_decide(golden_tick()).action == A_NONE, "golden: a healthy lease does nothing");
static_assert(tick_decide([] { TickIn t = golden_tick(); t.target_reached = true; t.grid_mean_w = 9000; t.grid_latest_w = 13000; return t; }()).action == A_HOLD &&
                  tick_decide([] { TickIn t = golden_tick(); t.target_reached = true; t.grid_mean_w = 9000; t.grid_latest_w = 9000; return t; }()).action == A_RESTORE,
              "golden: an automatic end on the tick of a sudden import step holds (the latest sample is judged too), the same end without the step restores");
static_assert(charger_ac_w(185) == 8985 && charger_ac_w(120) == 5828, "golden: charger power scale");
static_assert(lease_bound_s(1000u, 8800u) == 7800u && lease_bound_s(0u, 8800u) == kNever && lease_bound_s(9000u, 8800u) == 0u &&
                  lease_bound_s(1u, 0xFFFFFFFFu) == kMaxLeaseS,
              "golden: the lease bound is end - start (slot end + 10 min), none (kNever) without a start reading, 0 for an end in the past, capped");
static_assert(!bound_reached(false, 0u, 1u, 7799u, 7800u) && bound_reached(false, 0u, 1u, 7800u, 7800u) &&
                  !bound_reached(true, 5u, 9u, 7800u, 7800u) && bound_reached(true, 9u, 9u, 0u, 7800u),
              "golden: untrusted -> the uptime bound; trusted -> the clock only (below the outer cap)");
static_assert(!slot_end_reached(false, 0u, 1u, kMaxLeaseS, kNever) && bound_reached(false, 0u, 1u, kMaxLeaseS, kNever) &&
                  slot_end_reached(false, 0u, 1u, 7800u, 7800u) && slot_end_reached(true, 9u, 9u, 0u, kNever),
              "golden: the outer uptime cap starts an end but is not a slot end (it is gated); a found-open lease has no uptime slot end");
static_assert(decrease_target(500, 185, 120) == 145 && decrease_target(500, 150, 120) == 135 && decrease_target(3000, 185, 120) == 120 &&
                  decrease_target(1, 125, 120) == 120 && decrease_target(0, 185, 120) == 0 && decrease_target(900, 120, 120) == 0,
              "golden: the protective target is sized to the excess from min(V, knee), a 5 A multiple, never below the floor");
static_assert(import_protect(true, 12000, 12000, 11000, 185, 120, 0, kNever, 0).request_a == 135 &&
                  import_protect(true, 12000, 12000, 11000, 185, 120, 0, kNever, 0).reason == R_IMPORT_STEPDOWN &&
                  import_protect(true, 10900, 11600, 11000, 185, 120, 0, kNever, 0).request_a != 0 &&
                  import_protect(true, 10900, 11500, 11000, 185, 120, 0, kNever, 0).request_a == 0,
              "golden: a mean breach and a spike (latest above the ceiling by more than 500 W) are answered at once; 500 W exactly is not");
static_assert(import_protect(true, 12000, 12000, 11000, 185, 120, 1, kNever, 0).request_a == 135 &&
                  import_protect(true, 12000, 12000, 11000, 185, 120, 2, kNever, 0).request_a == 120 &&
                  import_protect(true, 11200, 11200, 11000, 185, 120, 2, kNever, 0).request_a == 120 &&
                  import_protect(true, 12000, 12000, 11000, 185, 120, 3, kNever, 0).reason == R_FORCED_CAP,
              "golden: the last permitted forced decrease goes straight to the floor, whatever the excess; the next breach reports the spent budget");
static_assert(protective_floor(0) == 120 && protective_floor(60) == 120 && protective_floor(150) == 150,
              "golden: the protective floor is the default floor raised only by the dongle's staged minimum");
// ---- end golden static_asserts ----

// ---------------------------------------------------------------------------------------------------------
// Constant relations (kept in every build; a mutant of a constant is killed here or by the vectors)
// ---------------------------------------------------------------------------------------------------------
static_assert(kMaxLeaseS == kMaxWindowAheadS + kHoldGraceS, "the clock-independent bound is the longest window plus the hold grace");
static_assert(kHardFloorA <= kFloorDefaultA && kFloorDefaultA <= kOriginalMinA && kOriginalMinA <= kOriginalMaxA,
              "60 <= default floor <= first original <= 185");
static_assert(kStepA == 5 && kSlewA % kStepA == 0 && kOriginalMinA % kStepA == 0 && kOriginalMaxA % kStepA == 0 &&
                  kHardFloorA % kStepA == 0 && kFloorDefaultA % kStepA == 0,
              "every limit is a multiple of the 5 A step");
static_assert(kSettleS < kDwellS, "the forced-decrease settle is shorter than the ordinary dwell");
static_assert(kImportCeilingMinW < kImportCeilingDefaultW && kImportCeilingDefaultW <= kImportCeilingMaxW,
              "import ceiling bounds");
static_assert(kImportCeilingMaxW + kSupplyMarginW <= kSupplyFuseA * kSupplyMinVoltageV,
              "the enforced import limit plus the stated margin must fit the supply capacity (63 A x the lowest plausible voltage): raise the limit only with the verified supply data");
static_assert(kSupplyFuseA == 63 && kSupplyMinVoltageV >= 200 && kSupplyMinVoltageV <= 240, "the supply constants are the owner's 63 A single-phase supply at a plausible voltage");
static_assert((int64_t) kCurrentPlausibleCa * (int64_t) kSupplyMinVoltageV / 100 < kGridPlausibleW, "the largest plausible grid current as power stays a plausible grid reading");
static_assert(kFloorDefaultA <= kPlateauKneeA && kPlateauKneeA <= kOriginalMaxA && kPlateauKneeA % kStepA == 0, "the plateau knee sits between the default floor and the maximum, in 5 A steps");
static_assert(kRegister == 230, "this executor addresses register 230 and nothing else");
static_assert(kMaxChanges == 11 && kMaxOrdinaryChanges == 8 && kMaxForcedDecreases == 3, "8 ordinary + 3 forced writes per lease");
static_assert(kReasonMax == R_IMPORT_PROTECT_FAILED, "kReasonMax is the last reason code");

}  // namespace ecco_gentle
