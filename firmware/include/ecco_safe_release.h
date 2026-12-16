#pragma once

// ECCO R1: the ONE safe-release gate T_cur, the protection-data trust rule SC-1, the post-raise watch and the dead-man edge.
//
// PURE core (no ESPHome, no Modbus, no clock, no state held here): every function is a function of its arguments; the structs below are plain
// state the firmware owns and passes in. The executable specification is registry/safe_release_model.py (same names, same integer arithmetic); the
// golden vectors are registry/tests/fixtures/ecco_gate_vectors.json; registry/tests/test_safe_release_core.py builds the host harness
// registry/tests/safe_release_harness.cpp from this header and requires it to agree with the model on every vector.
//
// Contract: ecco-contract/1 1.0.0, R1_CONTRACT sections 4.4 (T_cur), 5 (protection-data trust), 3.5 / 3.6 (entities). Architecture 4.4.
//
// Why one gate. Every action that can raise charging current, re-enable a Grid source or raise a power ceiling must pass the same positive test of
// the grid import, never an automatic re-tick (owner rule: restoration must never automatically recreate an unsafe charging state). The twelve
// ungated paths of the ownership map (D01-D04, D08-D10, D12, D15, D17, D20, D22) are routed through gate_decide() by the wiring (later rounds);
// this header is the single definition they all call.
//
// What the gate decides, in order (first match wins):
//   0. a lowering of 230 (target at or below the live value, target not 0) is not a raise: ALLOW at once, whatever the CT or the latch
//   1. the recovery latch or a running / unconfirmed F4 forbids every raise      -> REFUSE R_F4_LATCHED (a URM restore step is exempt from the
//      latch, never from a running F4)
//   2. the ownership read differs from the expected value (a foreign writer)     -> REFUSE FOREIGN (nothing is written, an alert is raised)
//   3. the grid CT is not fresh for a raise (two samples within 40 s, newest at most 20 s old, both plausible) -> HOLD R_RAISE_CT_UNTRUSTED
//   4. the bus is not quiet                                                       -> HOLD R_BUS_BUSY
//   5. est = max(30 s mean, latest sample); the step may add delta_ac; est + delta_ac + 500 W <= min(latched ceiling, 11,000 W)
//      register 230 is SIZED: the largest multiple of 5 A above the live value, up to the target, that fits (ALLOW if the target fits, SIZED if less,
//      HOLD R_RAISE_NO_HEADROOM if nothing above the live value fits). Other raises are ALLOWED or HELD. The re-tick of a slot that cannot start charging now (GateIn.idle_slot, FW6-01)
//      adds no planned charge: the house import alone is judged (est + 500 W <= ceiling); every test above it stays.
// HOLD is a normal outcome (evening raises often HOLD, MEASURED A5 s09), not an error: nothing is written and the caller retries on its next tick.

#include <cstddef>
#include <cstdint>

#include "ecco_r1_contract.h"

namespace ecco_r1 {

// ---------------------------------------------------------------------------------------------------------------------
// The charge-power model
// ---------------------------------------------------------------------------------------------------------------------
// What a raise can add to the grid import (delta AC):
//   RK_RAISE_230          230 from live to target while a Grid source is set: AC(target) - AC(live); with every source off the raise is NEUTRAL (0)
//   RK_RETICK_SOURCE      a Grid source bit 0 -> 1: the charger resumes at the live current: AC(live)
//   RK_RAISE_POWER        a slot power raise while a Grid source is set: the charger is limited by the slot power, so min(new, AC(live)) - min(old, AC(live))
//   RK_RAISE_TARGET_GRID  a Grid slot's target raise while a Grid source is set: charging can resume at the live current: AC(live)
//   RK_RAISE_TARGET_FLOOR a non-Grid slot's target raise (a discharge floor that can raise import, MEASURED 11 Dec): delta 0, but the CT and ceiling
//                         conditions still apply (SC-12, OP-26)
enum RaiseKind : uint8_t { RK_RAISE_230 = 0, RK_RETICK_SOURCE = 1, RK_RAISE_POWER = 2, RK_RAISE_TARGET_GRID = 3, RK_RAISE_TARGET_FLOOR = 4 };
constexpr uint8_t kRaiseKindMax = RK_RAISE_TARGET_FLOOR;

constexpr uint16_t kStepA = 5;       // register 230 moves in multiples of 5 A
constexpr uint16_t kMaxCurrentA = 185;

constexpr int32_t delta_ac_w(uint8_t kind, uint16_t live_a, uint16_t target_a, int32_t power_old_w, int32_t power_new_w, bool grid_active) {
  switch (kind) {
    case RK_RAISE_230:
      return grid_active ? imax32(0, charger_ac_w(target_a) - charger_ac_w(live_a)) : 0;
    case RK_RETICK_SOURCE:
      return charger_ac_w(live_a);
    case RK_RAISE_POWER:
      return grid_active ? imax32(0, imin32(power_new_w, charger_ac_w(live_a)) - imin32(power_old_w, charger_ac_w(live_a))) : 0;
    case RK_RAISE_TARGET_GRID:
      return grid_active ? charger_ac_w(live_a) : 0;
    case RK_RAISE_TARGET_FLOOR:
      return 0;
    default:  // an unknown kind is treated as the worst case the model knows
      return kChargerPlateauW;
  }
}

// FW4-02 (round 4): the raise kinds that START or RESUME grid charging, or raise a discharge floor, take away the battery's cover of the house load: the battery STOPS discharging, so the discharge that the CT could not
// show (it read about 0 while the battery covered the load) is import afterwards. The caller adds the fresh measured discharge to the estimate for these kinds (and holds the step when it is not known). A raise of
// register 230 or of a slot power on a charge that already runs finds the battery charging: nothing to add.
constexpr bool raise_counts_discharge(uint8_t kind) { return kind == RK_RETICK_SOURCE || kind == RK_RAISE_TARGET_GRID || kind == RK_RAISE_TARGET_FLOOR; }

// FW5-01 / FW5-06 (round 5, part G review VC-02 / F1 and VC-06): whether the discharge counts is NOT a function of the kind alone. It counts for a step that can start or raise charging NOW; it must not count for the re-tick of a slot
// that is NOT running (a tickable slot: not running, at least 300 s from its start and from its end), because ticking such a slot cannot stop the battery now (an evening restore with the battery covering the house was held
// for up to 21,600 s and ended BLOCKED_HEADROOM, the night charge was lost), and it must count for the raise that ENDS a discharge lease (the Dump end: the battery that exported stops when the slot power rises). DR_BY_KIND
// is FW4's rule; DR_NEVER is stated by a caller that has just seen the slot is tickable; DR_ALWAYS by the Dump end. Any other value counts (the safe direction).
enum DischargeRule : uint8_t { DR_BY_KIND = 0, DR_NEVER = 1, DR_ALWAYS = 2 };

// The import estimate of the gate: the larger of the 30 s mean and the latest sample (the mean lags a sudden step by half).
constexpr int32_t import_estimate_w(int32_t mean30_w, int32_t latest_w) { return imax32(mean30_w, latest_w); }

// Headroom of the ceiling over the estimate and the margin, before any step: min(latched, 11,000) - (est + 500). Signed.
constexpr int32_t gate_headroom_w(int32_t est_w, int32_t latched_w) { return effective_ceiling_w(latched_w) - (est_w + kGateMarginW); }

// i_safe: the largest multiple of 5 A, not above the target, at which est + AC(i) - AC(live) + 500 W <= the ceiling; 0 = none (A2 i_safe, contract margin).
constexpr uint16_t safe_current_a(int32_t est_w, int32_t latched_w, uint16_t live_a, uint16_t target_a) {
  uint16_t top = (uint16_t) (target_a - target_a % kStepA);
  if (top > kMaxCurrentA) top = kMaxCurrentA;
  for (uint16_t i = top; i >= kStepA; i = (uint16_t) (i - kStepA)) {
    if (est_w + (charger_ac_w(i) - charger_ac_w(live_a)) + kGateMarginW <= effective_ceiling_w(latched_w)) return i;
    if (i == kStepA) break;
  }
  return 0;
}

// ---------------------------------------------------------------------------------------------------------------------
// The gate
// ---------------------------------------------------------------------------------------------------------------------
struct GateIn {
  uint8_t kind = RK_RAISE_230;
  uint8_t discharge_rule = DR_BY_KIND;  // FW5-01 / FW5-06: whether the caller adds the battery discharge for THIS step (the gate itself never adds it); see gate_counts_discharge()
  // FW6-01 (round 6, part H review VF-01): the step is the re-tick (RK_RETICK_SOURCE) of a slot that CANNOT start charging now: not running and at least kSlotDueSoonS from its start and from its end on the dongle's clock AND on the
  // inverter's own clock (read at most 90 s ago), so ticking it adds nothing to the import now: the planned charge is not added (delta 0) and the house import is judged alone (est + 500 W <= ceiling: a house that already breaches
  // is not ticked: the post-raise watch would answer with F4 at once). Every other check stays (latch, F4, ownership, a CT that is not fresh, the bus). Ignored for every other kind. Set only by a caller that has the proof (see FIXES_fw6.md 2).
  bool idle_slot = false;
  uint16_t live_a = 0;          // register 230 as read now
  uint16_t target_a = 0;        // RK_RAISE_230: the requested current
  int32_t power_old_w = 0;      // RK_RAISE_POWER: the slot power now and the requested power
  int32_t power_new_w = 0;
  bool grid_active = false;     // a Grid source bit is set (or this very step sets it)
  bool latch_set = false;       // the recovery latch or the RAM latch f4_active
  bool latch_exempt = false;    // a URM restore step (FULL mode or the owner's RESTORE_PROFILE) may pass the latch, never a running F4
  bool f4_pending = false;      // F4 is running, or UNCONFIRMED
  bool ct_fresh = false;        // FW-070: ct_fresh_for_raise()
  bool bus_quiet = false;
  bool ownership_ok = false;    // the ownership read equals the expected value
  int32_t import_latest_w = 0;
  int32_t import_mean30_w = 0;
  int32_t ceiling_latched_w = 0;  // 0 = none latched (the 11,000 W default)
};

// The discharge rule of one gate input (the callers r1_gate_core and urm_gate_eval add the fresh measured discharge to the import estimate when this is true, and hold the step when the reading is not known).
constexpr bool gate_counts_discharge(const GateIn &g) {
  if (g.discharge_rule == DR_NEVER) return false;
  if (g.discharge_rule == DR_BY_KIND) return raise_counts_discharge(g.kind);
  return true;  // DR_ALWAYS, and any value that is not known
}

// FW5-09 (F7): the ONE composition of the discharge rule with the gate's input, called by every caller that holds the battery facts (r1_gate_core of the runtime, urm_gate_eval of the recovery manager). The gate itself never adds
// the battery: this adds the fresh measured discharge to the mean AND the latest sample for a step that counts it, and a reading that is not known (missing, stale, frozen) HOLDS the step (R_RAISE_CT_UNTRUSTED). Lowering and
// stopping are never asked here. Golden vectors: registry/tests/fixtures/ecco_gate_vectors.json "gate_battery", C++ and model in lockstep.
constexpr GateIn gate_with_battery(GateIn g, bool batt_ok, int32_t discharge_w) {
  if (gate_counts_discharge(g)) {
    if (!batt_ok) {
      g.ct_fresh = false;
    } else {
      g.import_latest_w = g.import_latest_w + discharge_w;
      g.import_mean30_w = g.import_mean30_w + discharge_w;
    }
  }
  return g;
}

struct GateOut {
  uint8_t decision = GD_REFUSE;        // fail closed
  uint8_t reason = R_RAISE_CT_UNTRUSTED;
  uint16_t allowed_a = 0;              // RK_RAISE_230: the current that may be written (the live value when nothing may be raised)
  int32_t estimate_w = 0;
  int32_t headroom_w = 0;              // gate_headroom_w(); meaningful only when headroom_valid
  bool headroom_valid = false;
  uint16_t safe_a = 0;                 // i_safe of this evaluation (0 = none or not evaluated)
};

constexpr GateOut gate_decide(const GateIn &g) {
  GateOut o;
  if (g.kind == RK_RAISE_230 && g.target_a != 0 && g.target_a <= g.live_a) {  // not a raise: a lowering (or no change) is allowed at any time, whatever the CT
    o.decision = GD_ALLOW;
    o.reason = kReasonNone;
    o.allowed_a = g.target_a;
    return o;
  }
  if (g.f4_pending || (g.latch_set && !g.latch_exempt)) {
    o.decision = GD_REFUSE;
    o.reason = R_F4_LATCHED;
    o.allowed_a = g.live_a;
    return o;
  }
  if (!g.ownership_ok) {
    o.decision = GD_REFUSE;
    o.reason = kReasonForeign;
    o.allowed_a = g.live_a;
    return o;
  }
  if (!g.ct_fresh) {
    o.decision = GD_HOLD;
    o.reason = R_RAISE_CT_UNTRUSTED;
    o.allowed_a = g.live_a;
    return o;
  }
  if (!g.bus_quiet) {
    o.decision = GD_HOLD;
    o.reason = kReasonBusBusy;
    o.allowed_a = g.live_a;
    return o;
  }
  const int32_t est = import_estimate_w(g.import_mean30_w, g.import_latest_w);
  const int32_t cap = effective_ceiling_w(g.ceiling_latched_w);
  o.estimate_w = est;
  o.headroom_w = cap - (est + kGateMarginW);
  o.headroom_valid = true;
  o.safe_a = safe_current_a(est, g.ceiling_latched_w, g.live_a, g.target_a == 0 ? kMaxCurrentA : g.target_a);
  if (g.kind == RK_RAISE_230) {
    uint16_t top = (uint16_t) (g.target_a - g.target_a % kStepA);
    if (top > kMaxCurrentA) top = kMaxCurrentA;
    for (uint16_t i = top; i > g.live_a; i = (uint16_t) (i - kStepA)) {
      const int32_t d = delta_ac_w(RK_RAISE_230, g.live_a, i, 0, 0, g.grid_active);
      if (est + d + kGateMarginW <= cap) {
        o.decision = (i == g.target_a) ? GD_ALLOW : GD_SIZED;
        o.reason = (i == g.target_a) ? kReasonNone : (uint8_t) R_RAISE_NO_HEADROOM;  // SIZED carries the reason the full target was not reached
        o.allowed_a = i;
        return o;
      }
    }
    o.decision = GD_HOLD;
    o.reason = R_RAISE_NO_HEADROOM;
    o.allowed_a = g.live_a;
    return o;
  }
  const int32_t d = (g.idle_slot && g.kind == RK_RETICK_SOURCE) ? 0 : delta_ac_w(g.kind, g.live_a, g.target_a, g.power_old_w, g.power_new_w, g.grid_active);  // FW6-01: a tick that cannot start a charge now adds nothing
  if (est + d + kGateMarginW <= cap) {
    o.decision = GD_ALLOW;
    o.reason = kReasonNone;
    o.allowed_a = g.live_a;
  } else {
    o.decision = GD_HOLD;
    o.reason = R_RAISE_NO_HEADROOM;
    o.allowed_a = g.live_a;
  }
  return o;
}

// ---------------------------------------------------------------------------------------------------------------------
// The post-raise watch (FW-055): for 10 minutes after any raise the import governor keeps watching, also without a lease
// ---------------------------------------------------------------------------------------------------------------------
enum WatchAction : uint8_t { WA_NONE = 0, WA_STEP_DOWN = 1, WA_F4 = 2 };

struct PostRaiseWatch {
  bool active = false;
  uint32_t start_ms = 0;
  uint8_t f4_cycles = 0;   // F4 calls made by the watch in this episode (at most kPostRaiseCycles)
};

constexpr void watch_on_raise(PostRaiseWatch &w, uint32_t now_ms) {
  w.active = true;
  w.start_ms = now_ms;  // every raise restarts the 10 minutes; the F4 budget belongs to the episode and is NOT reset
}
constexpr bool watch_active(const PostRaiseWatch &w, uint32_t now_ms) { return w.active && elapsed_ms(now_ms, w.start_ms) < kPostRaiseWatchS * 1000u; }
constexpr void watch_expire(PostRaiseWatch &w, uint32_t now_ms) {
  if (w.active && !watch_active(w, now_ms)) {
    w.active = false;
    w.f4_cycles = 0;  // the episode is over
  }
}
// breach = the governor's own import test failed this tick; at_floor = 230 is already at the protective floor. A breach steps 230 down; at the floor it
// calls F4 (at most kPostRaiseCycles per episode, then it holds and the standing alert stays).
constexpr uint8_t watch_decide(PostRaiseWatch &w, uint32_t now_ms, bool breach, bool at_floor) {
  watch_expire(w, now_ms);
  if (!w.active || !breach) return WA_NONE;
  if (!at_floor) return WA_STEP_DOWN;
  if (w.f4_cycles < kPostRaiseCycles) {
    w.f4_cycles = (uint8_t) (w.f4_cycles + 1);
    return WA_F4;
  }
  return WA_NONE;
}

// ---------------------------------------------------------------------------------------------------------------------
// Protection-data trust (SC-1): the grid CT is the one input the import governor and the gate cannot do without
// ---------------------------------------------------------------------------------------------------------------------
struct CtTrust {
  bool have = false;            // any sample since boot
  bool have_prev = false;
  uint32_t last_ms = 0;         // uptime of the newest sample
  uint32_t prev_ms = 0;         // uptime of the one before it
  int32_t last_w = 0;
  uint32_t same_since_ms = 0;   // since when the value has been identical
  bool last_plausible = true;
  bool prev_plausible = true;
  uint8_t implausible_run = 0;  // consecutive implausible samples (saturating)
};

constexpr bool ct_plausible(int32_t w) { return w > -kGridPlausibleW && w < kGridPlausibleW; }

constexpr void ct_observe(CtTrust &c, uint32_t now_ms, int32_t w) {
  c.have_prev = c.have;
  c.prev_ms = c.last_ms;
  c.prev_plausible = c.last_plausible;
  if (!c.have || w != c.last_w) c.same_since_ms = now_ms;
  c.last_ms = now_ms;
  c.last_w = w;
  c.last_plausible = ct_plausible(w);
  c.implausible_run = c.last_plausible ? (uint8_t) 0 : (uint8_t) (c.implausible_run == 255 ? 255 : c.implausible_run + 1);
  c.have = true;
}

// The state of FW-071. `charge_open` = an ECCO grid charge is running (the FROZEN rule applies only then). Uptime is the clock: a dongle that never saw a
// sample reads UNKNOWN for the first 45 s after boot and STALE after it.
constexpr uint8_t ct_classify(const CtTrust &c, uint32_t now_ms, bool charge_open) {
  const uint32_t age = c.have ? elapsed_ms(now_ms, c.last_ms) : now_ms;
  if (!c.have) return age > kCtUntrustedAgeS * 1000u ? (uint8_t) CT_STALE : (uint8_t) CT_UNKNOWN;
  if (age > kCtUntrustedAgeS * 1000u) return CT_STALE;
  if (c.implausible_run >= 2) return CT_IMPLAUSIBLE;
  if (charge_open && elapsed_ms(now_ms, c.same_since_ms) >= kCtFrozenS * 1000u) return CT_FROZEN;
  return age <= kCtFreshNewestMaxS * 1000u ? (uint8_t) CT_FRESH : (uint8_t) CT_AGING;
}

// FW-070 (governs RAISES): FRESH, two samples within 40 s (the one before the newest at most 40 s old) and both plausible.
constexpr bool ct_fresh_for_raise(const CtTrust &c, uint32_t now_ms, bool charge_open) {
  return ct_classify(c, now_ms, charge_open) == CT_FRESH && c.have_prev && elapsed_ms(now_ms, c.prev_ms) <= kCtFreshPairMaxS * 1000u && c.last_plausible &&
         c.prev_plausible;
}

// FW-073: the protection data can be trusted: the CT is FRESH or AGING, the telemetry link is online and grid-connected is known.
constexpr bool import_data_trusted(uint8_t ct_state, bool telemetry_online, bool grid_connected_known) {
  return (ct_state == CT_FRESH || ct_state == CT_AGING) && telemetry_online && grid_connected_known;
}

// FW-072 for display: the age of the newest sample in whole seconds (saturating; 0 when none).
constexpr uint32_t ct_age_s(const CtTrust &c, uint32_t now_ms) { return c.have ? elapsed_ms(now_ms, c.last_ms) / 1000u : 0u; }

// ---------------------------------------------------------------------------------------------------------------------
// The immediate response to untrusted protection data (FW-074), independent of the 300 s supervision timer
// ---------------------------------------------------------------------------------------------------------------------
struct ProtectionState {
  bool onset = false;
  uint32_t onset_ms = 0;
  bool f4_requested = false;
};

struct ProtectionOut {
  uint8_t response = PR_NONE;
  bool block_raises = false;   // every raise is refused while untrusted (the gate's CT test already does it; this is the published reason)
  bool step_down = false;      // lower 230 to the protective floor in ONE decrease-only write (repeat while it is not done)
  bool request_f4 = false;     // F4 with reason PROTECTION_DATA_UNTRUSTED (emergency, latch set), once
};

// obligation_open = an ECCO grid charge is open (a lease with a Grid source ticked or running, Free Power, Dump, an owed planned stop or a non-CLEAR
// record). Nothing is written when none is open: the native night charge is not ECCO's. stepdown_done = 230 is verified at the protective floor.
// f4_state = the F4 core's state (F4_VERIFIED turns F4_PENDING into F4_DONE).
constexpr ProtectionOut protection_tick(ProtectionState &s, bool obligation_open, bool untrusted, bool stepdown_done, uint8_t f4_state, uint32_t now_ms) {
  ProtectionOut o;
  if (!obligation_open) {
    s = ProtectionState{};
    return o;
  }
  if (s.f4_requested) {
    o.block_raises = true;
    o.response = f4_state == F4_VERIFIED ? (uint8_t) PR_F4_DONE : (uint8_t) PR_F4_PENDING;
    return o;
  }
  if (!untrusted) {
    s.onset = false;
    return o;
  }
  if (!s.onset) {
    s.onset = true;
    s.onset_ms = now_ms;
  }
  o.block_raises = true;
  if (elapsed_ms(now_ms, s.onset_ms) >= kProtectGraceS * 1000u) {
    s.f4_requested = true;
    o.request_f4 = true;
    o.response = PR_F4_PENDING;
    return o;
  }
  o.step_down = !stepdown_done;
  o.response = stepdown_done ? (uint8_t) PR_STEPPED_DOWN : (uint8_t) PR_RAISES_BLOCKED;
  return o;
}

// ---------------------------------------------------------------------------------------------------------------------
// The dead-man edge (operational communications loss, a DIFFERENT signal from the CT trust above)
// ---------------------------------------------------------------------------------------------------------------------
// armed = a managed obligation is open; the age counts from the last valid heartbeat, or from boot when none was seen. A latched episode does not re-fire.
constexpr bool dead_man_due(bool armed, bool latch_set, bool have_valid, uint32_t now_ms, uint32_t last_valid_ms, uint32_t boot_origin_ms, uint32_t lost_ms) {
  return armed && !latch_set && elapsed_ms(now_ms, have_valid ? last_valid_ms : boot_origin_ms) >= lost_ms;
}

// FW-061: seconds until the LOST edge; negative = not armed (the entity is then unknown). Floored at 0 once due.
constexpr int32_t deadman_remaining_s(bool armed, bool have_valid, uint32_t now_ms, uint32_t last_valid_ms, uint32_t boot_origin_ms, uint32_t lost_ms) {
  if (!armed) return -1;
  const uint32_t age = elapsed_ms(now_ms, have_valid ? last_valid_ms : boot_origin_ms);
  return age >= lost_ms ? 0 : (int32_t) ((lost_ms - age + 999u) / 1000u);
}

// The supervision state of FW-062 from the age of the last valid heartbeat (STARTUP until the first one, SUPERVISED, SUSPECT at 90 s, LOST at 300 s).
enum SupervisionState : uint8_t { SUP_STARTUP = 0, SUP_SUPERVISED = 1, SUP_SUSPECT = 2, SUP_LOST = 3 };
constexpr uint8_t supervision_state(bool have_valid, uint32_t age_ms) {
  if (!have_valid) return age_ms >= kSupervisionLostMs ? (uint8_t) SUP_LOST : (uint8_t) SUP_STARTUP;
  return age_ms >= kSupervisionLostMs ? (uint8_t) SUP_LOST : age_ms >= kSupervisionSuspectMs ? (uint8_t) SUP_SUSPECT : (uint8_t) SUP_SUPERVISED;
}

static_assert(gate_decide(GateIn{}).decision == GD_REFUSE, "the default gate input refuses (fail closed)");
static_assert(safe_current_a(1400, 0, 0, 185) == 185, "a quiet evening house passes the full 185 A (the charger plateaus at 8985 W)");

}  // namespace ecco_r1
