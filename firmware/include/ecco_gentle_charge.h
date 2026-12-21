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
//   * ONE register (230), ONE word per write (write_op()). 210, 211 and the TOU table are never addressed by the CURRENT controller; Phase 3a adds
//     the one exception, the stop of the running slot's grid-charge source (stop_write_op()), reachable only inside a lease (see the section below).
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
//     every state that holds a value, from dongle-local data; never by restoring. The import limit in force and its upgrade path: see the section below (kImportCeilingMaxW is the compile-time hard ENVELOPE, not the limit).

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
constexpr uint16_t kHardFloorA = 5;          // nothing is ever written below this (the charger's own 5 A step; the LIVE minimum is the staged floor, 120 A by default)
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
// ---- THE IMPORT LIMIT IN FORCE, THE HARD ENVELOPE AND THE UPGRADE PATH (owner decision 2 Dec 2026; supply limit in amps, 21 Dec 2026) --------------
// The limit in force is NOT a compile-time constant any more. It is derived from ONE persisted owner setting on the dongle, the incoming SUPPLY LIMIT in amps (factory 63 A; see
// ecco_r1_contract.h: supply_cap_w(amps) = floor((amps x 216 V - 2,000 W) / 1,000) x 1,000 W, so 63 A gives exactly the 11,000 W of 2 Dec 2026 and 100 A gives 19,000 W). The constants below
// are only the bounds of that mechanism:
//   * kImportCeilingMaxW is the compile-time HARD ENVELOPE (19,000 W = the cap of the hard maximum setting, 100 A). It is NOT the enforced limit and a reader must never mistake it for one: at the
//     factory 63 A the limit in force is 11,000 W, and no pure function may rely on the envelope alone for it.
//   * kImportCeilingDefaultW (11,000 W) is the ceiling in force when a plan carries none, and it STAYS 11,000 W when the setting is raised: only a plan ceiling up to the live cap can latch higher.
//   * A plan's import ceiling above the LIVE CAP (PlanIn::supply_cap_w, at most the envelope) is REFUSED by plan_check() (R_PLAN_BAD_IMPORT), never clamped; 0 means the default.
//   * The ceiling latched at START is min(import_ceiling_latch(plan), live cap) (ecco_r1::ceiling_in_force_w) and a reduction of the setting lowers an open lease's latch at once.
//   * Raising the setting is an owner action on the dongle (armed, one change per arm, nothing open), and it may only be made after ALL of these have passed, each recorded by the owner:
//       1. the electrical verification of the new supply (cut-out / main fuse rating, tails, consumer unit) by the electrician or the network operator;
//       2. the CT clamp calibration against the supplier meter across the range, and the grid current / voltage channels used by the amps protection;
//       3. the inverter's AC charge limit and maximum grid charge power read back at the new level;
//       4. a supervised commissioning test at the new value (the dongle's import rule exercised, a coincident house load applied).
//   * Formula:  cap = verified capacity - stated safety margin,  verified capacity = supply limit x kSupplyMinVoltageV.
//     At the statutory 216 V minimum a 63 A supply carries 13,608 W; the 2,000 W margin leaves exactly the 11,000 W limit. The static_asserts below fail to compile for any constants the
//     supply data do not justify: the factory default plus the margin must fit 63 A, and the envelope plus the margin must fit the hard maximum current.
constexpr uint32_t kSupplyFuseFactoryA = 63;        // the owner's single-phase supply today: the factory value of the supply limit setting (to be verified electrically, see above)
constexpr uint32_t kSupplyFuseHardMaxA = 100;       // the highest supply limit this firmware accepts (the planned 100 A supply); the envelope is sized for it
constexpr uint32_t kSupplyMinVoltageV = 216;        // lowest plausible grid voltage: 230 V nominal - 6 % statutory = 216.2 V
constexpr uint32_t kSupplyMarginW = 2000;           // stated safety margin between the import limit and the supply capacity
constexpr uint32_t kImportCeilingDefaultW = 11000;  // the import ceiling in force when a plan carries none (also the factory live cap at 63 A)
constexpr uint32_t kImportCeilingMinW = 3000;       // a plan's own ceiling is accepted only within [Min, live cap]
constexpr uint32_t kImportCeilingMaxW = 19000;      // the compile-time HARD ENVELOPE (NOT the limit in force, see above): no plan value above it is ever accepted, whatever the setting
constexpr int32_t kImportMarginW = 100;      // restore test: grid mean + rise + 100 W <= ceiling
constexpr int32_t kImportSpikeMarginW = 500; // the latest CT sample above the ceiling by more than this is a breach on its own (the 30 s mean lags a sudden step by half)
constexpr int32_t kCurrentPlausibleCa = 12000;  // a grid current reading of 120 A or more (centi-amps; the supply is 63 A, at most 100 A) is not a reading: x the supply voltage it stays below kGridPlausibleW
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

// ---- Phase 3a: the full 5..185 A range and the genuine suspend (owner directive 6 Dec 2026; details in the section before the golden bases) ----
constexpr uint16_t kObservableMinA = 20;     // below this commanded current the charge power cannot reliably exceed 300 W (5 A is about 243 W of AC): charging_over is never judged
constexpr uint8_t kChargingOverFrames = 3;   // low-power battery frames in a row that mean "charging is over" (the existing 3-frame rule)
constexpr uint8_t kSlotCount = 6;            // the inverter's six TOU slots
constexpr uint16_t kSourceNone = 0;          // a slot's source word: no charge source (the stop)
constexpr uint16_t kSourceGrid = 1;          // a slot's source word: grid charge (exactly this word is a candidate; any other word is never written over)
constexpr uint16_t kSlotMarginMin = 2;       // the running slot must contain "now" by at least this many minutes at both ends
constexpr uint8_t kMaxStopCycles = 3;        // stop writes per lease
constexpr int32_t kStopOffW = 300;           // a charge power at or below this is "charge is off"; above it a resume is confirmed
constexpr uint32_t kStopVerifyWindowS = 90;  // a stop must be verified within this many seconds of its write
constexpr uint8_t kStopVerifyTicks = 3;      // consecutive ticks that must show the charge off
constexpr uint8_t kStopBreachTicks = 2;      // consecutive ticks of a breach at the floor before a stop is requested
constexpr uint32_t kResumeQuietS = 300;      // a suspension lasts at least this long before an automatic resume; an unverified stop is retried no sooner
constexpr uint8_t kResumeTicks = 3;          // consecutive ticks with headroom before an automatic resume
constexpr uint32_t kResumeWatchS = 90;       // after a resume: how long to wait for the charge to come back
constexpr int32_t kStopMinDropW = 100;       // a stop must show an import drop of at least this (and of half the charger's draw)
constexpr uint16_t kStopRecordSize = 8;

// Durable preference tags (NEW tags, never reused ones; rule 1 of ecco_durable_snapshot.h). The marker is the
// existing ecco_durable::ValidMarker (magic + state) under the VALID tag.
constexpr const char *GENTLE_CHARGE_DATA_TAG = "ecco_gentle_charge_data_v1";
constexpr const char *GENTLE_CHARGE_VALID_TAG = "ecco_gentle_charge_valid_v1";
constexpr const char *GENTLE_CHARGE_RETRY_TAG = "ecco_gentle_charge_retry_v1";
constexpr const char *GENTLE_STOP_DATA_TAG = "ecco_gentle_stop_v1";  // Phase 3a: the durable stop record (8 bytes)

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
constexpr const char *kStatusStopOwedLocked = "STOP OWED - lease locked out: Force Restore Original or Accept Current State (arm Gentle Charge Recovery Arm first) hands only the grid-charge source Gentle Charge stopped to the recovery manager (it is never re-ticked); register 230 and the lease record stay untouched";
constexpr const char *kStopOwedOperatorTail = "; a grid-charge source Gentle Charge stopped is ALSO owed (arm Gentle Charge Recovery Arm first): Accept Current State hands it to the recovery manager (never re-ticked) and keeps register 230 as it is; Force Restore Original hands it over AND restores register 230 to the original through the safe-release gate";
constexpr const char *kStatusStopUnreadable = "STOP RECORD UNREADABLE - check the slot Grid ticks on the inverter display: a stopped grid-charge source may remain; no stop is written until you arm Gentle Charge Recovery Arm and press Force Restore Original (it writes nothing to the inverter)";

// The stop-state text vocabulary (the text sensor publishes exactly one of these).
constexpr const char *kStopTextNone = "NONE";
constexpr const char *kStopTextSuspended = "SUSPENDED";
constexpr const char *kStopTextAtMinimum = "AT_MINIMUM_NOT_SUSPENDED";
constexpr const char *kStopTextResuming = "RESUMING";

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
  R_STOP_REQUESTED = 33,           // Phase 3a: the protective answer is at the floor and the import is still above the ceiling: the running slot's grid source is stopped
  R_STOP_VERIFIED = 34,            // the charge is measured off (SUSPENDED)
  R_STOP_NOT_VERIFIED = 36,        // the charge was not measured off within 90 s: the stop is undone (AT_MINIMUM_NOT_SUSPENDED)
  R_STOP_RESUMED = 37,             // an automatic resume: the exact re-tick of the source
  R_STOP_SOURCE_RESTORED = 38,     // the source word is back at the owner's value (verified by reread)
  R_STOP_NO_SLOT = 39,             // no stop is possible (no running slot, ambiguous table, clock or read missing): AT_MINIMUM_NOT_SUSPENDED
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
  R_STOP_FOREIGN = 51,             // the slot's source word is neither ours nor the owner's original: nothing is written over it
  R_STOP_WRITE_FAILED = 52,        // a source write or its verifying reread failed
  R_STOP_OWED_LOCKED = 53,         // FW5: a stop record is owed while the lease is locked out (corrupt record / operator decision): nothing is re-ticked unmeasured, the owner is told
  R_STOP_RECORD_UNREADABLE = 54,   // FW9: the stop record could not be loaded at boot: a stopped word may remain on the inverter, no new stop is ever written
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
    case R_STOP_REQUESTED: return "STOP_REQUESTED";
    case R_STOP_VERIFIED: return "STOP_VERIFIED";
    case R_STOP_NOT_VERIFIED: return "STOP_NOT_VERIFIED";
    case R_STOP_RESUMED: return "STOP_RESUMED";
    case R_STOP_SOURCE_RESTORED: return "STOP_SOURCE_RESTORED";
    case R_STOP_NO_SLOT: return "STOP_NO_SLOT";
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
    case R_STOP_FOREIGN: return "STOP_FOREIGN";
    case R_STOP_WRITE_FAILED: return "STOP_WRITE_FAILED";
    case R_STOP_OWED_LOCKED: return "STOP_OWED_LOCKED";
    case R_STOP_RECORD_UNREADABLE: return "STOP_RECORD_UNREADABLE";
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

// The floor of the PROTECTIVE (reactive) path (Phase 2 fix B, G6; Phase 3a range): the dongle's own staged minimum (0 = the 120 A default),
// never below the hard floor of 5 A. The staged minimum is the owner's number on the dongle (5..185 A, initial 120 A): lowering it IS the range
// decision. The plan's floor (a Home Assistant helper that a restart returns to its default) is an ORDINARY-operation limit and never
// limits what protects the system from an import above the ceiling.
constexpr uint16_t protective_floor(uint16_t staged_a) { return imax16(kHardFloorA, staged_a == 0 ? kFloorDefaultA : staged_a); }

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

// The ceiling latched at lease start BEFORE the live cap: the plan's value, 0 = none = the 11 kW default. The firmware glue bounds it by the live cap (ecco_r1::ceiling_in_force_w).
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
  uint32_t supply_cap_w = kImportCeilingDefaultW;  // context: the LIVE import cap of the stored supply limit (default: the factory 63 A cap of 11,000 W); the firmware glue always sets it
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
  if (p.import_ceiling_w != 0u &&
      (p.import_ceiling_w < kImportCeilingMinW || p.import_ceiling_w > (p.supply_cap_w < kImportCeilingMaxW ? p.supply_cap_w : kImportCeilingMaxW)))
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
  // the slew limits INCREASES only (Phase 3a): a decrease goes straight to the requested value (>= the floor, already checked)
  const int32_t step = (int32_t) r.request_a - (int32_t) r.v_a;
  if (step > (int32_t) kSlewA) { o.reason = R_SLEW; return o; }
  if (r.request_a < r.v_a && (uint64_t) r.now_epoch + kLastHourS >= (uint64_t) r.aim_epoch) { o.reason = R_LAST_HOUR; return o; }
  if ((int32_t) r.target_soc - (int32_t) r.soc <= kTaperPoints) { o.reason = R_TAPER; return o; }
  o.reason = R_ACCEPT;
  return o;
}

// The ONLY register-230 write descriptor this core can produce: one word, a multiple of 5 A within [5 A, O].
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
// Phase 3a (owner directive 6 Dec 2026): the full 5..185 A range and the genuine suspend
// ---------------------------------------------------------------------------------------------------------
// Register 230 lowers the charger's current; nothing here assumes that a value of 0 stops it (unknown; never written). The PROVEN stop is the
// running TOU slot's grid-charge SOURCE word (0 = none, 1 = grid). The dongle writes it ONLY inside a Gentle lease, ONLY when the protective
// answer is already at the floor and the import is still above the ceiling, ONLY to the one slot it identified itself from fresh reads on a trusted
// clock, and commits the intention durably BEFORE the write (GentleStopData), so a power cut leaves either nothing to undo or an exact re-tick.
// A suspension is claimed only when the charge is MEASURED off, it is released (exact re-tick, verified by reread) before register 230 is restored
// and it never outlives the lease. Nothing below performs I/O.
enum StopState : uint8_t { SS_NONE = 0, SS_PENDING = 1, SS_SUSPENDED = 2, SS_AT_MINIMUM = 3, SS_RESUMING = 4 };
// The operation of the stop writer, also the answer of stop_decide(): 1 stop, 2 undo (a stop that is not in force: unverified, or running again), 3 resume,
// 4 restore (an end of the lease, an owner END or an orphaned record), 5 adopt (FW4: a record found at boot is READ, never undone: a word that still reads 0
// is adopted as a suspension, a word back at 1 clears the record, any other word is left alone; nothing is written). 2, 3 and 4 are the same exact re-tick;
// they differ in what the state becomes afterwards.
enum StopAction : uint8_t { SA_NONE = 0, SA_STOP = 1, SA_UNDO = 2, SA_RESUME = 3, SA_RESTORE = 4, SA_ADOPT = 5 };
enum StopRecordState : uint8_t { STR_NONE = 0, STR_PENDING = 1, STR_STOPPED = 2 };
enum SlotPickStatus : uint8_t { SP_OK = 0, SP_NO_CLOCK = 1, SP_NO_READ = 2, SP_BAD_TABLE = 3, SP_NONE = 4, SP_AMBIGUOUS = 5 };
enum StopBootRoute : uint8_t { SB_NONE = 0, SB_BACKOFF = 1, SB_RETICK = 2, SB_CLEAR = 3, SB_FOREIGN = 4 };

// While a stop is pending, in force or being resumed (and for any state this firmware does not know) the charge is low because the DONGLE made it so:
// it says nothing about the end of the charge. FW1: the tick keeps the two trackers of charging_over_now (a charge seen, the low frames counted since) at
// ZERO in such a state, so a stop that ends (unverified, undone, resumed, restored) leaves nothing behind that could read as "charging over": the end then
// needs a NEW observed charge of 300 W and three low frames after it.
constexpr bool stop_masks_charge(uint8_t stop_state) { return stop_state != SS_NONE && stop_state != SS_AT_MINIMUM; }

// charging over = MEASURED end of grid-sourced charging (the battery was seen charging and its charge power then stayed under 300 W for
// kChargingOverFrames ticks, with fresh battery frames). It is NEVER judged when the commanded current is below kObservableMinA (a trickle of
// 5..15 A stays under 300 W whatever the charger does: that is not "over"), and never while a stop is pending, in force or being resumed.
constexpr bool charging_over_now(bool seen_charging, uint8_t low_frames, bool bp_fresh, uint16_t in_force_a, uint8_t stop_state) {
  return seen_charging && low_frames >= kChargingOverFrames && bp_fresh && in_force_a >= kObservableMinA && !stop_masks_charge(stop_state);
}

// The current the restore's import test must assume is in force. While a stop is pending, in force or being resumed the charger is OFF, and for kSettleS
// after ANY write of the stop surface (a stop, an undo, a resume, a restore) it has not ramped yet and the 30 s mean of the grid CT does not show it:
// FW3 - in all of those the restore adds the WHOLE charger power of the original (and the re-tick comes first), so a source re-ticked a moment ago never lets
// register 230 return to a value the import has not been measured at.
constexpr uint16_t restore_in_force_a(uint16_t in_force_a, uint8_t stop_state, uint32_t since_stop_write_s) {
  return (stop_masks_charge(stop_state) || since_stop_write_s < kSettleS) ? (uint16_t) 0 : in_force_a;
}

// FW5 / FW9: the standing alert for the owner about the stop surface (0 = none). An unreadable stop record outranks (a stopped word may remain and nothing can be
// said about it); a stop record that is owed while the lease is locked out (an unreadable lease record, an operator decision outstanding) is never re-ticked by
// the tick (that would be an increase nothing has measured): the owner releases it with Force Restore Original / Accept Current State.
constexpr uint8_t stop_owner_alert(uint8_t rec_state, bool record_unreadable, bool locked_out) {
  return record_unreadable ? (uint8_t) R_STOP_RECORD_UNREADABLE : (rec_state != STR_NONE && locked_out) ? (uint8_t) R_STOP_OWED_LOCKED : (uint8_t) R_NONE;
}

// FW6: a stop, an undo or a resume is taken only inside a live Gentle lease: the durable lease record is open and trusted, no operator decision is outstanding and
// no end is in progress (a held restore is still live: it keeps protecting). The writer asks again AFTER its asynchronous read, so an END that arrived meanwhile
// abandons the stop before anything is committed or written.
constexpr bool stop_lease_live(bool active_persisted, bool snapshot_valid, bool marker_required, bool corrupt, bool operator_needed, bool restore_requested, bool holding) {
  return active_persisted && snapshot_valid && marker_required && !corrupt && !operator_needed && (!restore_requested || holding);
}

// The published text of the stop state: exactly one of NONE / SUSPENDED / AT_MINIMUM_NOT_SUSPENDED / RESUMING (idle and a pending stop read NONE).
constexpr const char *stop_state_text(uint8_t state) {
  switch (state) {
    case SS_SUSPENDED: return kStopTextSuspended;
    case SS_AT_MINIMUM: return kStopTextAtMinimum;
    case SS_RESUMING: return kStopTextResuming;
    default: return kStopTextNone;
  }
}

// The six TOU slots as read from the inverter in ONE fresh read: start times (HHMM decimal) and source words. Slot i ends where slot i+1 starts;
// slot 6 ends at the start of slot 1. The defaults are not valid HHMM, so an unfilled table is refused.
struct SlotTable {
  uint16_t t1 = 0xFFFF;
  uint16_t t2 = 0xFFFF;
  uint16_t t3 = 0xFFFF;
  uint16_t t4 = 0xFFFF;
  uint16_t t5 = 0xFFFF;
  uint16_t t6 = 0xFFFF;
  uint16_t s1 = 0xFFFF;
  uint16_t s2 = 0xFFFF;
  uint16_t s3 = 0xFFFF;
  uint16_t s4 = 0xFFFF;
  uint16_t s5 = 0xFFFF;
  uint16_t s6 = 0xFFFF;
};
constexpr uint16_t slot_time(const SlotTable &t, uint8_t slot) {
  switch (slot) {
    case 1: return t.t1;
    case 2: return t.t2;
    case 3: return t.t3;
    case 4: return t.t4;
    case 5: return t.t5;
    case 6: return t.t6;
    default: return 0xFFFF;
  }
}
constexpr uint16_t slot_source(const SlotTable &t, uint8_t slot) {
  switch (slot) {
    case 1: return t.s1;
    case 2: return t.s2;
    case 3: return t.s3;
    case 4: return t.s4;
    case 5: return t.s5;
    case 6: return t.s6;
    default: return 0xFFFF;
  }
}
constexpr bool hhmm_ok(uint16_t t) { return t <= 2359 && t % 100 <= 59; }
constexpr int32_t hhmm_minutes(uint16_t t) { return (int32_t) (t / 100) * 60 + (int32_t) (t % 100); }
// `now` (minutes since local midnight) is inside [start, end) by at least kSlotMarginMin minutes at both ends; the window is cyclic over midnight
// and an empty window (start == end) contains nothing.
constexpr bool slot_contains(uint16_t start_hhmm, uint16_t end_hhmm, uint16_t now_min) {
  const int32_t len = (hhmm_minutes(end_hhmm) - hhmm_minutes(start_hhmm) + 1440) % 1440;
  const int32_t d = ((int32_t) now_min - hhmm_minutes(start_hhmm) + 1440) % 1440;
  return len != 0 && d >= (int32_t) kSlotMarginMin && len - d >= (int32_t) kSlotMarginMin;
}
struct SlotPick {
  uint8_t status = SP_NO_READ;  // SP_OK only when exactly one candidate exists
  uint8_t slot = 0;             // 1..6 when SP_OK, else 0
};
// The running slot, identified by the dongle itself: a candidate is a slot whose window contains now (trusted local clock, margin both ends) and
// whose source word is EXACTLY the grid word. Exactly one candidate is a pick; none, several, a table that is not six valid times, a stale or failed
// read or an untrusted clock is a refusal (nothing is written).
constexpr SlotPick pick_running_slot(bool read_ok, bool time_trusted, uint16_t now_min, const SlotTable &tb) {
  SlotPick p{};
  if (!read_ok) { p.status = SP_NO_READ; return p; }
  if (!time_trusted || now_min >= 1440) { p.status = SP_NO_CLOCK; return p; }
  for (uint8_t i = 1; i <= kSlotCount; i++) {
    if (!hhmm_ok(slot_time(tb, i))) { p.status = SP_BAD_TABLE; return p; }
  }
  uint8_t found = 0;
  uint8_t n = 0;
  for (uint8_t i = 1; i <= kSlotCount; i++) {
    const uint8_t nxt = (uint8_t) (i == kSlotCount ? 1 : i + 1);
    if (slot_source(tb, i) == kSourceGrid && slot_contains(slot_time(tb, i), slot_time(tb, nxt), now_min)) {
      found = i;
      n++;
    }
  }
  p.status = n == 0 ? (uint8_t) SP_NONE : n > 1 ? (uint8_t) SP_AMBIGUOUS : (uint8_t) SP_OK;
  p.slot = n == 1 ? found : (uint8_t) 0;
  return p;
}

// The ONLY descriptor of a source write this core can produce: one of the six slots, and only the exact pair {0 over a found 1, 1 over a found 0}
// (the stop and its exact re-tick). Any other word is never written over. The register addresses live in the firmware as six literal writes.
struct StopWriteOp {
  bool valid = false;
  uint8_t slot = 0;
  uint16_t value = 0;
};
constexpr StopWriteOp stop_write_op(uint8_t slot, uint16_t value, uint16_t expected_live) {
  StopWriteOp w{};
  const bool pair = (value == kSourceNone && expected_live == kSourceGrid) || (value == kSourceGrid && expected_live == kSourceNone);
  if (slot < 1 || slot > kSlotCount || !pair) return w;
  w.valid = true;
  w.slot = slot;
  w.value = (uint16_t) value;
  return w;
}

// The durable STOP RECORD (8 bytes, no padding; its own tag; the 16-byte lease record is not touched). Committed PENDING before the write and
// STOPPED after the verified reread; cleared (STR_NONE) only after the exact re-tick is verified or the live word proves there is nothing to undo.
struct GentleStopData {
  uint8_t state;   //  0  StopRecordState
  uint8_t slot;    //  1  1..6 (0 when STR_NONE)
  uint16_t prior;  //  2  the source word found before our write: always kSourceGrid
  uint16_t ours;   //  4  the word our write puts there: always kSourceNone
  uint8_t seq;     //  6  commit counter (informational)
  uint8_t crc;     //  7  CRC-8 (polynomial 0x07, start 0) over bytes 0..6
};
static_assert(sizeof(GentleStopData) == kStopRecordSize, "the stop record must be exactly 8 bytes");
static_assert(offsetof(GentleStopData, state) == 0 && offsetof(GentleStopData, slot) == 1 && offsetof(GentleStopData, prior) == 2 &&
                  offsetof(GentleStopData, ours) == 4 && offsetof(GentleStopData, seq) == 6 && offsetof(GentleStopData, crc) == 7,
              "stop record field offsets must be 0/1/2/4/6/7");
static_assert(std::is_trivially_copyable<GentleStopData>::value, "the stop record must be trivially copyable");

constexpr uint8_t crc8_step(uint8_t crc, uint8_t byte) {
  crc = (uint8_t) (crc ^ byte);
  for (uint8_t k = 0; k < 8; k++) crc = (crc & 0x80u) ? (uint8_t) ((crc << 1) ^ 0x07u) : (uint8_t) (crc << 1);
  return crc;
}
constexpr uint8_t stop_crc(const GentleStopData &d) {
  uint8_t c = 0;
  c = crc8_step(c, d.state);
  c = crc8_step(c, d.slot);
  c = crc8_step(c, (uint8_t) (d.prior & 0xFFu));
  c = crc8_step(c, (uint8_t) ((d.prior >> 8) & 0xFFu));
  c = crc8_step(c, (uint8_t) (d.ours & 0xFFu));
  c = crc8_step(c, (uint8_t) ((d.ours >> 8) & 0xFFu));
  c = crc8_step(c, d.seq);
  return c;
}
// The ONE rebuild site of the record. STR_NONE is the cleared record (slot, prior and ours zero).
constexpr GentleStopData make_stop_record(uint8_t state, uint8_t slot, uint8_t seq) {
  GentleStopData d{};
  d.state = state;
  d.slot = state == STR_NONE ? (uint8_t) 0 : slot;
  d.prior = state == STR_NONE ? (uint16_t) 0 : kSourceGrid;
  d.ours = kSourceNone;
  d.seq = seq;
  d.crc = stop_crc(d);
  return d;
}
// Fail closed: a loaded record that is not exactly what this firmware writes is NOT trusted (the caller blocks recovery and writes nothing).
constexpr bool stop_record_ok(const GentleStopData &d) {
  if (d.state > STR_STOPPED || d.crc != stop_crc(d)) return false;
  if (d.state == STR_NONE) return d.slot == 0 && d.prior == 0 && d.ours == 0;
  return d.slot >= 1 && d.slot <= kSlotCount && d.prior == kSourceGrid && d.ours == kSourceNone;
}

// A record is present: classify the slot's live source word (a FRESH read). `ours` (the stop is in place) -> re-tick the exact prior (an end, an undo, a
// resume) or ADOPT it as a suspension (a boot, FW4); `prior` (already back, or the stop never landed) -> nothing to undo, clear the record; anything else -> a
// value we did not write: NOTHING is written, the record is cleared and the owner is told. No answer -> back off and retry.
constexpr uint8_t stop_boot_route(uint8_t rec_state, bool read_ok, uint16_t live, uint16_t prior, uint16_t ours) {
  if (rec_state == STR_NONE) return SB_NONE;
  if (!read_ok) return SB_BACKOFF;
  if (live == ours) return SB_RETICK;
  if (live == prior) return SB_CLEAR;
  return SB_FOREIGN;
}

constexpr uint8_t sat_inc(uint8_t v) { return v == 0xFFu ? v : (uint8_t) (v + 1); }
// The drop in grid import that a stop must show: at least kStopMinDropW and half of the charger's AC draw at the current it interrupted.
constexpr int32_t stop_drop_needed_w(uint16_t pre_a) {
  const int32_t half = charger_ac_w(pre_a) / 2;
  return half > kStopMinDropW ? half : kStopMinDropW;
}

struct StopIn {
  uint8_t state = SS_NONE;
  uint8_t lease_state = LS_IDLE;
  bool ending = false;        // an end is decided or in force this tick (an owner END, an automatic end passing the gate, RESTORING): no new stop, no resume
  bool bus_ok = false;        // write bus free (no other write in flight, tx buffer empty)
  bool ct_ok = false;         // the 30 s grid mean is available (two fresh CT samples)
  bool time_trusted = false;
  bool bp_fresh = false;      // battery frames fresh
  bool breach = false;        // this tick: the protective answer is at the floor (or the forced budget is spent) and the import is still above the ceiling after the settle
  uint8_t forced_writes = 0;
  uint8_t cycles = 0;         // stop writes so far this lease
  uint8_t breach_ticks = 0;   // consecutive ticks of `breach` so far (before this tick)
  uint8_t ok_ticks = 0;       // consecutive verification / resume / recovery ticks so far (before this tick)
  uint32_t age_s = kNever;    // seconds since the last write of the stop surface (stop, undo, resume or refusal stamp); kNever = none
  int32_t charge_w = 0;       // battery charge power, positive = charging (judged only when bp_fresh)
  int32_t import_w = 0;       // max(30 s mean, latest sample) of the grid import now
  int32_t pre_import_w = 0;   // the same estimate at the tick of the stop write
  uint16_t pre_a = 0;         // the current in force at the stop write
  uint16_t in_force_a = 0;    // the current in force now (what a resume lets the charger draw)
  uint32_t ceiling_w = kImportCeilingDefaultW;
};
struct StopOut {
  uint8_t action = SA_NONE;
  uint8_t next_state = SS_NONE;
  uint8_t breach_ticks = 0;
  uint8_t ok_ticks = 0;
  uint8_t reason = R_NONE;
};

// The per-tick decision of the suspend machine (the stop writer script carries it out and sets the state it reports). Only the states and counters
// the tick owns change here; SS_PENDING -> SS_SUSPENDED needs kStopVerifyTicks consecutive ticks that show the charge OFF on two independent legs
// (the battery's charge power and the import drop) within kStopVerifyWindowS of the write, else the stop is undone. While SS_PENDING or
// SS_SUSPENDED an end of the lease (ending, or a lease that is not ACTIVE / HOLDING) is the restore path's business: it re-ticks the source first.
// FW4: a pending state of UNKNOWN age (age_s == kNever: a record found at boot) is never undone unmeasured: the writer READS the slot and adopts it (SA_ADOPT).
// FW2: a suspension is re-verified on every tick: the charge power above kStopOffW on kStopVerifyTicks consecutive ticks (an adjacent slot with a grid source, the
// owner's re-tick, a resume whose reread was lost) is an undo (reason STOP_NOT_VERIFIED): the writer re-ticks the word if it still reads 0, or only clears the record if
// it reads 1, and the state becomes AT_MINIMUM so the protective answer and a new stop (counted in the three cycles) can run.
// FW3: a resume only inside an ACTIVE lease (a hold is ended by the restore gate, which re-ticks the source first). FW8: a stop is never started below
// kObservableMinA (its verification would be vacuous: the charge leg is already under 300 W at 15 A) nor without a MEASURED charge above kStopOffW to interrupt.
constexpr StopOut stop_decide(const StopIn &s) {
  StopOut o{};
  o.next_state = s.state;
  const bool lease_ok = (s.lease_state == LS_ACTIVE || s.lease_state == LS_HOLDING) && !s.ending;
  const uint8_t bt = s.breach ? sat_inc(s.breach_ticks) : (uint8_t) 0;
  if (s.state == SS_PENDING) {
    if (!lease_ok) return o;  // a pending stop: the end path owns the release
    if (s.age_s == kNever) {  // a record found at boot: its age is unknown, it is read and adopted, never undone unmeasured
      o.action = SA_ADOPT;
      return o;
    }
    const bool leg_charge = s.bp_fresh && s.charge_w <= kStopOffW;
    const bool leg_import = s.ct_ok && (int64_t) s.pre_import_w - (int64_t) s.import_w >= (int64_t) stop_drop_needed_w(s.pre_a);
    o.ok_ticks = (leg_charge && leg_import) ? sat_inc(s.ok_ticks) : (uint8_t) 0;
    if (o.ok_ticks >= kStopVerifyTicks && s.age_s <= kStopVerifyWindowS) {
      o.next_state = SS_SUSPENDED;
      o.ok_ticks = 0;
      o.reason = R_STOP_VERIFIED;
      return o;
    }
    if (s.age_s >= kStopVerifyWindowS) {
      o.action = SA_UNDO;
      o.reason = R_STOP_NOT_VERIFIED;
    }
    return o;
  }
  if (s.state == SS_SUSPENDED) {
    if (!lease_ok) return o;  // a suspension: the end path re-ticks the source first
    const bool running = s.bp_fresh && s.charge_w > kStopOffW;  // the charger runs although the stop is claimed in force
    o.breach_ticks = running ? sat_inc(s.breach_ticks) : (uint8_t) 0;
    if (o.breach_ticks >= kStopVerifyTicks) { o.action = SA_UNDO; o.reason = R_STOP_NOT_VERIFIED; }
    if (running) return o;
    const bool headroom = s.ct_ok && (int64_t) s.import_w + (int64_t) charger_ac_w(s.in_force_a) + (int64_t) kImportMarginW <= (int64_t) s.ceiling_w;
    o.ok_ticks = headroom ? sat_inc(s.ok_ticks) : (uint8_t) 0;
    if (o.ok_ticks >= kResumeTicks && s.lease_state == LS_ACTIVE && s.age_s >= kResumeQuietS && s.cycles < kMaxStopCycles && s.forced_writes < kMaxForcedDecreases &&
        s.bus_ok && s.time_trusted && s.ct_ok) {
      o.action = SA_RESUME;
      o.reason = R_STOP_RESUMED;
    }
    return o;
  }
  if (s.state == SS_RESUMING) {
    o.breach_ticks = bt;
    if (!lease_ok) return o;  // a resume in progress: the end path owns it
    if ((s.bp_fresh && s.charge_w > kStopOffW) || s.age_s >= kResumeWatchS) o.next_state = SS_NONE;
    return o;
  }
  if (s.state != SS_NONE && s.state != SS_AT_MINIMUM) return o;  // an unknown state decides nothing: no stop is ever started from it
  o.breach_ticks = bt;
  if (s.state == SS_AT_MINIMUM) {
    o.ok_ticks = s.breach ? (uint8_t) 0 : sat_inc(s.ok_ticks);
    if (o.ok_ticks >= kResumeTicks) {
      o.next_state = SS_NONE;
      o.ok_ticks = 0;
      return o;
    }
  }
  if (lease_ok && s.breach && bt >= kStopBreachTicks && s.bus_ok && s.ct_ok && s.bp_fresh && s.time_trusted && s.cycles < kMaxStopCycles &&
      s.in_force_a >= kObservableMinA && s.charge_w > kStopOffW && (s.state == SS_NONE || s.age_s >= kResumeQuietS)) {
    o.action = SA_STOP;
    o.reason = R_STOP_REQUESTED;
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
static_assert(protective_floor(0) == 120 && protective_floor(5) == 5 && protective_floor(60) == 60 && protective_floor(150) == 150 && protective_floor(3) == 5,
              "golden: the protective floor is the staged minimum (0 = 120 A), never below the 5 A hard floor");
static_assert(!charging_over_now(true, 3, true, 19, SS_NONE) && charging_over_now(true, 3, true, 20, SS_NONE) && !charging_over_now(true, 3, true, 120, SS_SUSPENDED) &&
                  !charging_over_now(true, 3, true, 120, SS_PENDING) && !charging_over_now(true, 3, true, 120, SS_RESUMING) && charging_over_now(true, 3, true, 120, SS_AT_MINIMUM),
              "golden: a trickle below 20 A, a pending / suspended / resuming stop is never read as charging over");
static_assert(restore_in_force_a(150, SS_NONE, kNever) == 150 && restore_in_force_a(150, SS_NONE, kSettleS) == 150 && restore_in_force_a(150, SS_NONE, kSettleS - 1) == 0 &&
                  restore_in_force_a(150, SS_PENDING, kNever) == 0 && restore_in_force_a(150, SS_SUSPENDED, kNever) == 0 && restore_in_force_a(150, SS_RESUMING, kNever) == 0 &&
                  restore_in_force_a(150, SS_AT_MINIMUM, kNever) == 150 && restore_in_force_a(150, SS_AT_MINIMUM, 0) == 0,
              "golden: the restore's import test assumes the charger OFF while a stop is pending / in force / resuming and for the 90 s settle after any stop-surface write");
static_assert(pick_running_slot(true, true, 300, SlotTable{0, 400, 800, 1200, 1600, 2000, 0, 1, 0, 0, 0, 0}).slot == 2 &&
                  pick_running_slot(true, false, 300, SlotTable{0, 400, 800, 1200, 1600, 2000, 0, 1, 0, 0, 0, 0}).status == SP_NO_CLOCK &&
                  pick_running_slot(true, true, 300, SlotTable{0, 400, 800, 1200, 1600, 2000, 0, 3, 0, 0, 0, 0}).status == SP_NONE,
              "golden: the running slot is the one whose window holds now and whose source is exactly the grid word");
static_assert(stop_write_op(3, 0, 1).valid && stop_write_op(3, 1, 0).valid && !stop_write_op(3, 0, 3).valid && !stop_write_op(0, 0, 1).valid && !stop_write_op(7, 0, 1).valid,
              "golden: only the exact pair 0 over 1 (the stop) and 1 over 0 (its re-tick) on slots 1..6 is a source write");
// ---- end golden static_asserts ----

// ---------------------------------------------------------------------------------------------------------
// Constant relations (kept in every build; a mutant of a constant is killed here or by the vectors)
// ---------------------------------------------------------------------------------------------------------
static_assert(kMaxLeaseS == kMaxWindowAheadS + kHoldGraceS, "the clock-independent bound is the longest window plus the hold grace");
static_assert(kHardFloorA <= kFloorDefaultA && kFloorDefaultA <= kOriginalMinA && kOriginalMinA <= kOriginalMaxA,
              "5 <= default floor <= first original <= 185");
static_assert(kObservableMinA > kHardFloorA && kObservableMinA <= kFloorDefaultA && kObservableMinA % kStepA == 0, "the observable minimum sits between the hard floor and the default floor");
static_assert(kStopVerifyTicks * 15u < kStopVerifyWindowS && kResumeQuietS > kStopVerifyWindowS && kResumeWatchS == kStopVerifyWindowS && kMaxStopCycles == 3 && kSlotCount == 6 &&
                  kSourceNone == 0 && kSourceGrid == 1,
              "the stop machine: three 15 s ticks fit the 90 s verification window, a suspension outlasts it, three cycles, six slots, source words 0 / 1");
static_assert(kStepA == 5 && kSlewA % kStepA == 0 && kOriginalMinA % kStepA == 0 && kOriginalMaxA % kStepA == 0 &&
                  kHardFloorA % kStepA == 0 && kFloorDefaultA % kStepA == 0,
              "every limit is a multiple of the 5 A step");
static_assert(kSettleS < kDwellS, "the forced-decrease settle is shorter than the ordinary dwell");
static_assert(kImportCeilingMinW < kImportCeilingDefaultW && kImportCeilingDefaultW <= kImportCeilingMaxW,
              "import ceiling bounds");
static_assert(kImportCeilingDefaultW + kSupplyMarginW <= kSupplyFuseFactoryA * kSupplyMinVoltageV,
              "the default import ceiling (the factory cap) plus the stated margin must fit the factory supply capacity (63 A x the lowest plausible voltage)");
static_assert(kImportCeilingMaxW + kSupplyMarginW <= kSupplyFuseHardMaxA * kSupplyMinVoltageV,
              "the hard ENVELOPE plus the stated margin must fit the capacity of the hard maximum supply limit (100 A x the lowest plausible voltage): raise the envelope only with verified supply data");
static_assert(kSupplyFuseFactoryA == 63 && kSupplyFuseHardMaxA == 100 && kSupplyMinVoltageV >= 200 && kSupplyMinVoltageV <= 240, "the supply constants: 63 A factory, 100 A hard maximum, a plausible voltage");
static_assert(kImportCeilingMaxW == 19000 && kImportCeilingDefaultW == 11000 && kImportCeilingMinW == 3000, "envelope 19,000 W, default 11,000 W, plan minimum 3,000 W (mirrored in ecco_r1_contract.h)");
static_assert((int64_t) kCurrentPlausibleCa * (int64_t) kSupplyMinVoltageV / 100 < kGridPlausibleW, "the largest plausible grid current as power stays a plausible grid reading");
static_assert(kFloorDefaultA <= kPlateauKneeA && kPlateauKneeA <= kOriginalMaxA && kPlateauKneeA % kStepA == 0, "the plateau knee sits between the default floor and the maximum, in 5 A steps");
static_assert(kRegister == 230, "this executor addresses register 230 and nothing else");
static_assert(kMaxChanges == 11 && kMaxOrdinaryChanges == 8 && kMaxForcedDecreases == 3, "8 ordinary + 3 forced writes per lease");
static_assert(kReasonMax == R_IMPORT_PROTECT_FAILED, "kReasonMax is the last reason code");
static_assert(R_STOP_WRITE_FAILED < kReasonMax && R_STOP_FOREIGN < kReasonMax && R_STOP_NO_SLOT < kReasonMax, "the stop reason codes sit below kReasonMax");

}  // namespace ecco_gentle
