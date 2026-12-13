#pragma once

// ECCO R1: the Universal Recovery Manager's RESTORE PLANNER (contract 4.2 restore classes, architecture 4.2 and 4.3 R1 PROTECT, R3 RESTORE, R4 VERIFY).
//
// PURE: no ESPHome, no Modbus, no clock, no storage. Every function is a function of the saved profile (FallbackProfileV2), one FRESH read of the inverter
// configuration (UrmLive) and a few flags the firmware computes. The planner never performs I/O: it names the NEXT single register write (or says DONE, HELD or
// BLOCKED); the machine in ecco_urm.h performs it, passes every raise through the one gate T_cur (ecco_safe_release.h) and confirms it with a SEPARATE fresh read.
//
// The classes (contract 4.2, restore rule per register):
//   E1 restrictive writes (no gate, any time, one register per step, in this order):
//        244 0 -> 2 (never 2 -> 0)          1
//        source word Grid bit 1 -> 0        2..7   (the word is written as live & 0xFFFE: bits 1..15 preserved)
//        slot power lowered to the profile  8..13
//        slot target lowered to the profile 14..19
//        230 lowered to the profile         20
//   Raises, ALWAYS through T_cur, one per step, after every restrictive difference is gone:
//        non-Grid slot target raise (a discharge floor; delta AC 0, RK_RAISE_TARGET_FLOOR)   21..26
//        230 raise (the gate SIZES it: largest multiple of 5 A that fits, up to the profile) 27
//        slot power raise (RK_RAISE_POWER)                                                   28..33
//        Grid slot target raise (RK_RAISE_TARGET_GRID)                                        34..39
//        source Grid bit 0 -> 1 (re-tick; ONE slot per step, lowest first; only when the firmware says the slot is not running and not due within 300 s;
//                                RK_RETICK_SOURCE)                                           40..45
//   CTX registers (232 bit 0, 243, 248 bit 0, 250..255) are never written: a mismatch BLOCKS the restore (BLOCKED_CONTEXT_MISMATCH). INFO registers
//   (245, 247, 210, 211) are never read here and never written. A live value outside the E1 domain blocks too (BLOCKED_LIVE_OUT_OF_DOMAIN).
//   A "Grid slot" is a slot whose PROFILE source word has bit 0 set.
//
// The executable specification is registry/urm_model.py (same names, same integer arithmetic); registry/tests/test_urm_plan.py drives this header and the
// model in lockstep through the host harness registry/tests/urm_harness.cpp and checks the properties of the classes above over random inverters.

#include <cstddef>
#include <cstdint>

#include "ecco_r1_contract.h"
#include "ecco_safe_release.h"
#include "ecco_urm_records.h"

namespace ecco_r1 {

// One fresh full read of the registers the URM compares (INFO registers are not part of it).
struct UrmLive {
  uint16_t r230 = 0;
  uint16_t r232 = 0;
  uint16_t r243 = 0;
  uint16_t r244 = 0;
  uint16_t r248 = 0;
  uint16_t power[kSlotCount] = {0, 0, 0, 0, 0, 0};   // 256..261
  uint16_t target[kSlotCount] = {0, 0, 0, 0, 0, 0};  // 268..273
  uint16_t source[kSlotCount] = {0, 0, 0, 0, 0, 0};  // 274..279
  uint16_t times[kSlotCount] = {0, 0, 0, 0, 0, 0};   // 250..255
};

constexpr uint16_t kRegPowerFirst = 256;
constexpr uint16_t kRegTargetFirst = 268;
constexpr uint16_t kRegTimeFirst = 250;
constexpr uint8_t kUrmStepCount = 46;  // step indices 1..45; 0 = none

// Held-back mask bits (record byte 80): bit 0 r230, 1 r244, 2..7 source slot 1..6, 8..13 power slot 1..6, 14..19 target slot 1..6.
constexpr uint32_t held_bit_r230() { return 1u << 0; }
constexpr uint32_t held_bit_r244() { return 1u << 1; }
constexpr uint32_t held_bit_source(uint8_t slot0) { return 1u << (2 + slot0); }
constexpr uint32_t held_bit_power(uint8_t slot0) { return 1u << (8 + slot0); }
constexpr uint32_t held_bit_target(uint8_t slot0) { return 1u << (14 + slot0); }

constexpr bool urm_ctx_equal(const FallbackProfileV2 &p, const UrmLive &l) {
  if (((p.reg232 ^ l.r232) & 1u) != 0 || p.reg243 != l.r243 || ((p.reg248 ^ l.r248) & 1u) != 0) return false;
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if (p.reg250_255[i] != l.times[i]) return false;
  }
  return true;
}

// The live E1 values the planner can reason about: 244 in {0, 2}, 230 in 1..185, source words 0 or 1 (a mode or undecoded bit set is out of domain),
// targets 0..100. Powers are any value (they can only be lowered or raised toward the profile).
constexpr bool urm_live_in_domain(const UrmLive &l) {
  if (!(l.r244 == 0 || l.r244 == 2)) return false;
  if (l.r230 == 0 || l.r230 > kMaxCurrentA) return false;
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if (l.source[i] > 1 || l.target[i] > kSocMax) return false;
  }
  return true;
}

constexpr bool urm_e1_equal(const FallbackProfileV2 &p, const UrmLive &l) {
  if (p.reg244 != l.r244 || p.reg230 != l.r230) return false;
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if (p.reg256_261[i] != l.power[i] || p.reg268_273[i] != l.target[i] || p.reg274_279[i] != l.source[i]) return false;
  }
  return true;
}

// Every E1 register whose live value differs from the profile, in the record's held-back layout.
constexpr uint32_t urm_diff_mask(const FallbackProfileV2 &p, const UrmLive &l) {
  uint32_t m = 0;
  if (p.reg230 != l.r230) m |= held_bit_r230();
  if (p.reg244 != l.r244) m |= held_bit_r244();
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if (p.reg274_279[i] != l.source[i]) m |= held_bit_source(i);
    if (p.reg256_261[i] != l.power[i]) m |= held_bit_power(i);
    if (p.reg268_273[i] != l.target[i]) m |= held_bit_target(i);
  }
  return m;
}

// The live state is MORE permissive than the profile in a charge- or export-raising direction: export allowed (244 = 0), a Grid bit the profile does not
// have, a power, a target or 230 above the profile.
constexpr bool urm_differs_raising(const FallbackProfileV2 &p, const UrmLive &l) {
  if (l.r244 == 0 && p.reg244 != 0) return true;
  if (l.r230 > p.reg230) return true;
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if ((l.source[i] & 1u) != 0 && (p.reg274_279[i] & 1u) == 0) return true;
    if (l.power[i] > p.reg256_261[i] || l.target[i] > p.reg268_273[i]) return true;
  }
  return false;
}

// Every Grid bit of the live words is clear.
constexpr bool urm_no_grid_bit(const UrmLive &l) {
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if ((l.source[i] & 1u) != 0) return false;
  }
  return true;
}
constexpr bool urm_any_grid_bit(const UrmLive &l) { return !urm_no_grid_bit(l); }

enum UrmStepKind : uint8_t { US_DONE = 0, US_WRITE = 1, US_HELD = 2, US_BLOCKED = 3 };

struct UrmStep {
  uint8_t kind = US_BLOCKED;      // fail closed
  bool gated = false;             // the write is a raise and passes T_cur
  uint8_t raise_kind = RK_RAISE_230;
  uint16_t reg = 0;
  uint16_t value = 0;             // the value to write; for RK_RAISE_230 the TARGET (the gate may size it down)
  uint8_t slot = 0;               // 1..6 for per-slot steps, else 0
  uint16_t live_a = 0;            // RK_RAISE_230 and RK_RETICK_SOURCE: the live 230 (the gate needs it)
  uint16_t power_old = 0;         // RK_RAISE_POWER
  uint16_t power_new = 0;
  uint8_t index = 0;              // the journal index 1..45 (0 = none)
  uint8_t result = RE_NONE;       // BLOCKED: the recovery result
  uint8_t reason = kReasonNone;   // HELD / BLOCKED: the reason code
};

constexpr UrmStep urm_blocked(uint8_t result) {
  UrmStep s;
  s.kind = US_BLOCKED;
  s.result = result;
  s.reason = R_URM_RESTORE_STEP_HELD;
  return s;
}

// The restrictive steps only (no gate): R1 PROTECT's lowering (include_targets = false: 244 0 -> 2, powers and 230 lowered to the profile; Grid bits are F4's
// job) and R3's first phase (include_sources and include_targets true). Returns US_DONE when none remains.
constexpr UrmStep urm_restrictive_step(const FallbackProfileV2 &p, const UrmLive &l, bool include_sources, bool include_targets) {
  UrmStep s;
  if (l.r244 == 0 && p.reg244 == 2) {
    s.kind = US_WRITE;
    s.reg = kRegExportMode;
    s.value = 2;
    s.index = 1;
    return s;
  }
  if (include_sources) {
    for (uint8_t i = 0; i < kSlotCount; i++) {
      if ((l.source[i] & 1u) != 0 && (p.reg274_279[i] & 1u) == 0) {
        s.kind = US_WRITE;
        s.reg = (uint16_t) (kRegSourceFirst + i);
        s.value = (uint16_t) (l.source[i] & kF4ClearMask);
        s.slot = (uint8_t) (i + 1);
        s.index = (uint8_t) (2 + i);
        return s;
      }
    }
  }
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if (l.power[i] > p.reg256_261[i]) {
      s.kind = US_WRITE;
      s.reg = (uint16_t) (kRegPowerFirst + i);
      s.value = p.reg256_261[i];
      s.slot = (uint8_t) (i + 1);
      s.index = (uint8_t) (8 + i);
      return s;
    }
  }
  if (include_targets) {
    for (uint8_t i = 0; i < kSlotCount; i++) {
      if (l.target[i] > p.reg268_273[i]) {
        s.kind = US_WRITE;
        s.reg = (uint16_t) (kRegTargetFirst + i);
        s.value = p.reg268_273[i];
        s.slot = (uint8_t) (i + 1);
        s.index = (uint8_t) (14 + i);
        return s;
      }
    }
  }
  if (l.r230 > p.reg230) {
    s.kind = US_WRITE;
    s.reg = kRegCurrent;
    s.value = p.reg230;
    s.index = 20;
    return s;
  }
  s.kind = US_DONE;
  return s;
}

// The next R3 step. tickable_mask: bit i = slot i + 1 may be re-ticked now (not running, not due within 300 s, clock trusted: computed by the firmware).
// A step that needs the gate is returned as US_WRITE with gated = true; the machine asks the gate and turns a HOLD into US_HELD with the gate's reason.
constexpr UrmStep urm_next_step(const FallbackProfileV2 &p, const UrmLive &l, uint8_t tickable_mask) {
  if (!urm_live_in_domain(l)) return urm_blocked(RE_BLOCKED_LIVE_OUT_OF_DOMAIN);
  if (!urm_ctx_equal(p, l)) return urm_blocked(RE_BLOCKED_CONTEXT_MISMATCH);
  UrmStep s = urm_restrictive_step(p, l, true, true);
  if (s.kind != US_DONE) return s;
  const bool grid = urm_any_grid_bit(l);
  // non-Grid slot target raise: a discharge floor, delta AC 0 (still through the gate: SC-12)
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if ((p.reg274_279[i] & 1u) == 0 && l.target[i] < p.reg268_273[i]) {
      s.kind = US_WRITE;
      s.gated = true;
      s.raise_kind = RK_RAISE_TARGET_FLOOR;
      s.reg = (uint16_t) (kRegTargetFirst + i);
      s.value = p.reg268_273[i];
      s.slot = (uint8_t) (i + 1);
      s.live_a = l.r230;
      s.index = (uint8_t) (21 + i);
      return s;
    }
  }
  if (l.r230 < p.reg230) {
    s.kind = US_WRITE;
    s.gated = true;
    s.raise_kind = RK_RAISE_230;
    s.reg = kRegCurrent;
    s.value = p.reg230;
    s.live_a = l.r230;
    s.index = 27;
    return s;
  }
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if (l.power[i] < p.reg256_261[i]) {
      s.kind = US_WRITE;
      s.gated = true;
      s.raise_kind = RK_RAISE_POWER;
      s.reg = (uint16_t) (kRegPowerFirst + i);
      s.value = p.reg256_261[i];
      s.slot = (uint8_t) (i + 1);
      s.live_a = l.r230;
      s.power_old = l.power[i];
      s.power_new = p.reg256_261[i];
      s.index = (uint8_t) (28 + i);
      return s;
    }
  }
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if ((p.reg274_279[i] & 1u) != 0 && l.target[i] < p.reg268_273[i]) {
      s.kind = US_WRITE;
      s.gated = true;
      s.raise_kind = RK_RAISE_TARGET_GRID;
      s.reg = (uint16_t) (kRegTargetFirst + i);
      s.value = p.reg268_273[i];
      s.slot = (uint8_t) (i + 1);
      s.live_a = l.r230;
      s.index = (uint8_t) (34 + i);
      return s;
    }
  }
  bool any_retick = false;
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if ((p.reg274_279[i] & 1u) != 0 && (l.source[i] & 1u) == 0) {
      any_retick = true;
      if (((tickable_mask >> i) & 1u) != 0) {
        s.kind = US_WRITE;
        s.gated = true;
        s.raise_kind = RK_RETICK_SOURCE;
        s.reg = (uint16_t) (kRegSourceFirst + i);
        s.value = (uint16_t) (l.source[i] | 1u);
        s.slot = (uint8_t) (i + 1);
        s.live_a = l.r230;
        s.index = (uint8_t) (40 + i);
        return s;
      }
    }
  }
  if (any_retick) {
    s.kind = US_HELD;
    s.reason = R_BASELINE_TICK_HELD;
    return s;
  }
  (void) grid;
  s.kind = US_DONE;
  return s;
}

// The gate input of a step. The machine adds the live CT, bus, ownership and latch facts.
constexpr GateIn urm_gate_in(const UrmStep &s, const UrmLive &l) {
  GateIn g;
  g.kind = s.raise_kind;
  g.live_a = l.r230;
  g.target_a = s.raise_kind == RK_RAISE_230 ? s.value : l.r230;
  g.power_old_w = s.power_old;
  g.power_new_w = s.power_new;
  g.grid_active = urm_any_grid_bit(l) || s.raise_kind == RK_RETICK_SOURCE;
  g.latch_exempt = true;  // a URM restore step (FULL mode or the owner's RESTORE_PROFILE) may pass the latch, never a running F4
  return g;
}

// ---------------------------------------------------------------------------------------------------------------------
// R4 VERIFY and the PROTECT_ONLY outcome
// ---------------------------------------------------------------------------------------------------------------------
// After a restore run: APPLIED_VERIFIED (it wrote something) or ALREADY_AT_PROFILE (it wrote nothing) when the fresh read equals the profile on E1 and CTX;
// otherwise 0 (not verified).
constexpr uint8_t urm_verify_result(const FallbackProfileV2 &p, const UrmLive &l, bool wrote_any) {
  if (!urm_ctx_equal(p, l) || !urm_e1_equal(p, l)) return RE_NONE;
  return wrote_any ? (uint8_t) RE_APPLIED_VERIFIED : (uint8_t) RE_ALREADY_AT_PROFILE;
}

// The outcome of PROTECT_ONLY (R4 without a restore): the live state against a VALID profile.
constexpr uint8_t urm_protect_only_result(const FallbackProfileV2 &p, const UrmLive &l) {
  if (urm_e1_equal(p, l) && urm_ctx_equal(p, l)) return RE_ALREADY_AT_PROFILE;
  if (urm_differs_raising(p, l)) return RE_PROTECTED_PARTIAL;  // a restrictive difference is still there
  if (!urm_e1_equal(p, l)) return RE_PROTECTED_ONLY_BLOCKED_RAISE;  // only raises are owed: the owner's RESTORE_PROFILE
  return RE_PROTECTED_COMPLETE;  // E1 equal, only a CTX difference: protected, nothing to restore
}

// The result of an R3 run that ended HELD or BLOCKED, from the reason of the last held step.
constexpr uint8_t urm_hold_result(uint8_t last_reason) {
  switch (last_reason) {
    case R_RAISE_NO_HEADROOM: return RE_BLOCKED_HEADROOM;
    case R_RAISE_CT_UNTRUSTED: return RE_BLOCKED_CT;
    case R_F4_LATCHED: return RE_BLOCKED_PROTECT_UNCONFIRMED;
    case kReasonForeign: return RE_BLOCKED_MARKER_DIVERGENCE;
    default: return RE_BLOCKED_APPLY_FAILED;
  }
}

// ---------------------------------------------------------------------------------------------------------------------
// Boot resume classifier (V1 "phase-boundary vector" rule, as an interval test)
// ---------------------------------------------------------------------------------------------------------------------
// An interrupted R3 may resume only when every E1 register's live value lies in the closed interval between its FROM value and its profile value
// (a step writes the profile value, or for 230 a multiple of 5 A in between). Any value outside it is a foreign write: PROTECTIVE_HOLD.
constexpr bool urm_between(uint16_t v, uint16_t a, uint16_t b) { return a <= b ? (v >= a && v <= b) : (v >= b && v <= a); }

constexpr bool urm_resume_allowed(const FallbackProfileV2 &p, const RecoveryRecordV2 &r, const UrmLive &l) {
  if (!urm_between(l.r244, r.from_244, p.reg244) || !urm_between(l.r230, r.from_230, p.reg230)) return false;
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if (!urm_between(l.power[i], r.from_256_261[i], p.reg256_261[i])) return false;
    if (!urm_between(l.target[i], r.from_268_279[i], p.reg268_273[i])) return false;
    if (!urm_between(l.source[i], r.from_268_279[6 + i], p.reg274_279[i])) return false;
  }
  return true;
}

// The restore bound: the end of the current Grid slot plus 1800 s, at most 21600 s (the firmware passes the seconds until the current Grid slot ends, or a
// large number when none is running or the clock is untrusted).
constexpr uint32_t urm_r3_bound_s(uint32_t secs_to_slot_end) {
  const uint64_t b = (uint64_t) secs_to_slot_end + kR3SlotBoundS;
  return b > kR3MaxBoundS ? kR3MaxBoundS : (uint32_t) b;
}

// The retry backoff after a held or failed step: 15, 30, 60, 120, 300 s (the count of consecutive holds, saturating at the last value).
constexpr uint32_t urm_backoff_s(uint8_t holds) {
  return holds == 0 ? 15u : holds == 1 ? 15u : holds == 2 ? 30u : holds == 3 ? 60u : holds == 4 ? 120u : 300u;
}

static_assert(kUrmStepCount == 46, "step journal indices 1..45");
static_assert(urm_backoff_s(1) == 15 && urm_backoff_s(2) == 30 && urm_backoff_s(3) == 60 && urm_backoff_s(4) == 120 && urm_backoff_s(5) == 300 && urm_backoff_s(200) == 300,
              "backoff 15, 30, 60, 120, 300 s");
static_assert(urm_r3_bound_s(0) == 1800 && urm_r3_bound_s(100000) == 21600, "the restore bound: slot end + 1800 s, at most 21600 s");

}  // namespace ecco_r1
