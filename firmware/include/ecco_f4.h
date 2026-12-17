#pragma once

// ECCO R1: F4 "STOP GRID CHARGING", the one stop primitive (contract FW-001..FW-005, SV-001; architecture 4.3 R1 PROTECT and 4.5).
//
// PURE core: no ESPHome, no Modbus, no clock, no durable storage. The firmware performs the I/O and calls these functions; the functions decide.
//   * f4_plan()      what to write for six source words: for every word with bit 0 (the Grid source) SET one single-word write of (word & 0xFFFE);
//                    a word without bit 0 is NEVER written; bits 1..15 (generator, mode, any undecoded bit) are preserved; registers 274..279 only.
//   * f4_step() / f4_on_read() / f4_on_write()   the run machine: wait for a free bus (at most 3 s, then go ahead), one fresh read of 274..279, the
//                    single-word clears, a verifying read, a second verifying read at least 2 s after the first clear one; VERIFIED needs BOTH.
//                    A failed read, a failed write or a Grid bit that is still (or again) set counts as a failed attempt (attempts 1 s apart); five failed
//                    attempts in a cycle publish UNCONFIRMED and the machine tries once per 15 s tick until it verifies. It never gives up silently.
//   * Idempotent and coalescing: a trigger while a run is open only upgrades its reason (planned -> emergency) and never starts a second run; a trigger
//                    after a verified run starts a fresh run that finds nothing to write and verifies again. A power cut loses the RAM run; the boot
//                    re-assertion (URM R1) simply runs it again.
//   * F4 NEEDS no clock (only the monotonic uptime), no lease, no arm, no plan, no Home Assistant. It NEVER raises or re-ticks anything.
//   * Two classes: EMERGENCY reasons set the RAM latch at the trigger (before any I/O, so every raise path sees it at once); PLANNED reasons
//                    (TARGET_REACHED, WINDOW_END) do not. The latch is cleared only by the URM (f4_clear_latch) after the durable record is CLEAR.
//
// The executable specification is registry/f4_model.py (same names, same integer arithmetic). registry/tests/test_f4_core.py drives this header and the
// model step by step through the host harness registry/tests/f4_harness.cpp over a simulated inverter with injected faults and requires identical actions.

#include <cstddef>
#include <cstdint>

#include "ecco_r1_contract.h"

namespace ecco_r1 {

// ---------------------------------------------------------------------------------------------------------------------
// The plan
// ---------------------------------------------------------------------------------------------------------------------
struct F4Write {
  uint16_t reg = 0;
  uint16_t value = 0;
};

struct F4Plan {
  uint8_t count = 0;
  F4Write w[kSlotCount];
};

constexpr bool f4_grid_bit(uint16_t word) { return (word & 1u) != 0u; }

constexpr F4Plan f4_plan(const uint16_t *words) {
  F4Plan p;
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if (f4_grid_bit(words[i])) {
      p.w[p.count].reg = (uint16_t) (kRegSourceFirst + i);
      p.w[p.count].value = (uint16_t) (words[i] & kF4ClearMask);
      p.count = (uint8_t) (p.count + 1);
    }
  }
  return p;
}

constexpr bool f4_all_clear(const uint16_t *words) {
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if (f4_grid_bit(words[i])) return false;
  }
  return true;
}

// Bit i set = slot i + 1 has its Grid bit set in these words (the slots F4 is about to clear).
constexpr uint8_t f4_slot_mask(const uint16_t *words) {
  uint8_t m = 0;
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if (f4_grid_bit(words[i])) m = (uint8_t) (m | (1u << i));
  }
  return m;
}

// The owed baseline re-tick of a PLANNED stop: only the slots F4 cleared whose saved-profile Grid bit is 1 (the slots the owner's schedule uses).
constexpr uint8_t planned_owed_mask(uint8_t cleared_mask, uint8_t profile_grid_mask) { return (uint8_t) (cleared_mask & profile_grid_mask); }

// The text of FW-004 / FW-083 ("NONE" or a comma list of slot numbers) is built by the firmware from the mask; this gives the digit count for tests.
constexpr uint8_t slot_mask_count(uint8_t m) {
  uint8_t n = 0;
  for (uint8_t i = 0; i < kSlotCount; i++) n = (uint8_t) (n + ((m >> i) & 1u));
  return n;
}

// ---------------------------------------------------------------------------------------------------------------------
// The run machine
// ---------------------------------------------------------------------------------------------------------------------
enum F4Phase : uint8_t {
  F4P_IDLE = 0,           // no run open
  F4P_WAIT_BUS = 1,       // trigger seen, waiting (at most 3 s) for a free bus
  F4P_READ_PLAN = 2,      // next: one fresh read of 274..279
  F4P_WRITE = 3,          // next: the planned single-word write number write_index
  F4P_VERIFY1 = 4,        // next: the first verifying read
  F4P_GAP = 5,            // the first verifying read was clear: wait the confirm gap
  F4P_VERIFY2 = 6,        // next: the second verifying read
  F4P_ATTEMPT_WAIT = 7,   // a failed attempt: wait 1 s
  F4P_RETRY_WAIT = 8,     // UNCONFIRMED: wait for the next 15 s tick
};

enum F4ActionKind : uint8_t { FA_NONE = 0, FA_WAIT = 1, FA_READ = 2, FA_WRITE = 3 };

struct F4Action {
  uint8_t kind = FA_NONE;
  uint16_t reg = 0;    // FA_WRITE
  uint16_t value = 0;  // FA_WRITE
};

struct F4Run {
  uint8_t phase = F4P_IDLE;
  uint8_t state = F4_NONE;       // FW-002
  uint8_t reason = F4R_NONE;     // FW-003 (the reason of the open or last run; an emergency reason replaces a planned one)
  uint8_t attempts = 0;          // failed attempts in this cycle
  uint8_t write_index = 0;
  F4Plan plan;
  uint32_t phase_ms = 0;         // uptime at which the current phase was entered
  uint32_t first_clear_ms = 0;   // uptime of the first clear verifying read
  uint8_t run_slots = 0;         // slots cleared in THIS run (FW-004)
  uint8_t episode_slots = 0;     // accumulated until the URM clears the episode (the recovery record's f4_slots)
  bool latch_ram = false;        // the RAM latch f4_active: set at an EMERGENCY trigger, before any I/O
  uint32_t runs = 0;             // FW-090
  uint32_t unconfirmed = 0;      // FW-091: cycles that ended UNCONFIRMED
};

// A trigger. Returns true when a NEW run was started, false when it was coalesced into an open run. The RAM latch is set here, first, for an EMERGENCY reason.
constexpr bool f4_trigger(F4Run &r, uint8_t reason, uint32_t now_ms) {
  const bool planned = f4_reason_planned(reason);
  if (!planned) r.latch_ram = true;
  if (r.phase != F4P_IDLE) {
    if (!planned && f4_reason_planned(r.reason)) r.reason = reason;  // an emergency upgrades a planned run; nothing downgrades
    return false;
  }
  r.phase = F4P_WAIT_BUS;
  r.state = F4_PENDING;
  r.reason = reason;
  r.attempts = 0;
  r.write_index = 0;
  r.plan = F4Plan{};
  r.phase_ms = now_ms;
  r.run_slots = 0;
  r.runs = r.runs + 1;
  return true;
}

constexpr bool f4_pending(const F4Run &r) { return r.phase != F4P_IDLE; }  // running, or UNCONFIRMED and retrying: every raise is refused

constexpr void f4_clear_latch(F4Run &r) {  // only the URM does this, after the durable recovery record is CLEAR
  r.latch_ram = false;
  r.episode_slots = 0;
}

constexpr void f4_fail(F4Run &r, uint32_t now_ms) {
  if (r.attempts < 255) r.attempts = (uint8_t) (r.attempts + 1);
  r.phase_ms = now_ms;
  if (r.state == F4_UNCONFIRMED) {
    r.phase = F4P_RETRY_WAIT;
  } else if (r.attempts >= kF4Attempts) {
    r.state = F4_UNCONFIRMED;
    r.unconfirmed = r.unconfirmed + 1;
    r.phase = F4P_RETRY_WAIT;
  } else {
    r.phase = F4P_ATTEMPT_WAIT;
  }
}

// Advance time-based phases and say what to do next. The caller performs the action and reports the result with f4_on_read / f4_on_write; FA_WAIT means
// "call again later" (the firmware calls this once per second while a run is open and once per 15 s tick).
constexpr F4Action f4_step(F4Run &r, uint32_t now_ms, bool bus_free) {
  F4Action a;
  switch (r.phase) {
    case F4P_WAIT_BUS:
      if (bus_free || elapsed_ms(now_ms, r.phase_ms) >= kF4BusWaitS * 1000u) {
        r.phase = F4P_READ_PLAN;
        r.phase_ms = now_ms;
        a.kind = FA_READ;
      } else {
        a.kind = FA_WAIT;
      }
      break;
    case F4P_ATTEMPT_WAIT:
      if (elapsed_ms(now_ms, r.phase_ms) >= kF4AttemptGapS * 1000u) {
        r.phase = F4P_READ_PLAN;
        r.phase_ms = now_ms;
        a.kind = FA_READ;
      } else {
        a.kind = FA_WAIT;
      }
      break;
    case F4P_RETRY_WAIT:
      if (elapsed_ms(now_ms, r.phase_ms) >= kF4RetryTickS * 1000u) {
        r.phase = F4P_READ_PLAN;
        r.phase_ms = now_ms;
        a.kind = FA_READ;
      } else {
        a.kind = FA_WAIT;
      }
      break;
    case F4P_READ_PLAN:
    case F4P_VERIFY1:
      a.kind = FA_READ;
      break;
    case F4P_GAP:
      if (elapsed_ms(now_ms, r.first_clear_ms) >= kF4ConfirmGapS * 1000u) {
        r.phase = F4P_VERIFY2;
        a.kind = FA_READ;
      } else {
        a.kind = FA_WAIT;
      }
      break;
    case F4P_VERIFY2:
      a.kind = FA_READ;
      break;
    case F4P_WRITE:
      if (r.write_index < r.plan.count) {
        a.kind = FA_WRITE;
        a.reg = r.plan.w[r.write_index].reg;
        a.value = r.plan.w[r.write_index].value;
      } else {
        r.phase = F4P_VERIFY1;
        a.kind = FA_READ;
      }
      break;
    default:
      a.kind = FA_NONE;
      break;
  }
  return a;
}

// The result of the read just issued. words = the six source words (274..279), meaningful when ok.
constexpr void f4_on_read(F4Run &r, bool ok, const uint16_t *words, uint32_t now_ms) {
  if (r.phase != F4P_READ_PLAN && r.phase != F4P_VERIFY1 && r.phase != F4P_VERIFY2) return;
  if (!ok) {
    f4_fail(r, now_ms);
    return;
  }
  if (r.phase == F4P_READ_PLAN) {
    r.plan = f4_plan(words);
    r.write_index = 0;
    if (r.plan.count == 0) {  // nothing to clear: this read is already the first clear verifying read
      r.first_clear_ms = now_ms;
      r.phase = F4P_GAP;
      r.phase_ms = now_ms;
    } else {
      const uint8_t m = f4_slot_mask(words);
      r.run_slots = (uint8_t) (r.run_slots | m);
      r.episode_slots = (uint8_t) (r.episode_slots | m);
      r.phase = F4P_WRITE;
      r.phase_ms = now_ms;
    }
    return;
  }
  if (!f4_all_clear(words)) {  // a Grid bit is (still or again) set: the clear did not take, or a foreign writer ticked it again
    f4_fail(r, now_ms);
    return;
  }
  if (r.phase == F4P_VERIFY1) {
    r.first_clear_ms = now_ms;
    r.phase = F4P_GAP;
    r.phase_ms = now_ms;
    return;
  }
  if (elapsed_ms(now_ms, r.first_clear_ms) < kF4ConfirmGapS * 1000u) {  // defensive: the two reads must be at least 2 s apart
    r.first_clear_ms = now_ms;
    r.phase = F4P_GAP;
    r.phase_ms = now_ms;
    return;
  }
  r.state = F4_VERIFIED;
  r.phase = F4P_IDLE;
  r.attempts = 0;
  r.phase_ms = now_ms;
}

// The result of the single-word write just issued.
constexpr void f4_on_write(F4Run &r, bool ok, uint32_t now_ms) {
  if (r.phase != F4P_WRITE) return;
  if (!ok) {
    f4_fail(r, now_ms);
    return;
  }
  r.write_index = (uint8_t) (r.write_index + 1);
  if (r.write_index >= r.plan.count) {
    r.phase = F4P_VERIFY1;
    r.phase_ms = now_ms;
  }
}

namespace f4_detail {
constexpr uint16_t kNoGridWords[kSlotCount] = {0, 2, 0, 0xFFFEu, 0, 0x8000u};  // generator-only, undecoded bits: none of them has the Grid bit
}  // namespace f4_detail
static_assert(f4_plan(f4_detail::kNoGridWords).count == 0, "no Grid bit, nothing to write");
static_assert(kF4ClearMask == 0xFFFEu, "F4 clears bit 0 only");

}  // namespace ecco_r1
