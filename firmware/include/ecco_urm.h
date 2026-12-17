#pragma once

// ECCO R1: the Universal Recovery Manager (URM) MACHINE (contract 4.2 stages, 4.3 F4, 4.5 boot; architecture 4.3; FW-020..FW-035).
//
// PURE: no ESPHome, no Modbus, no durable storage, no clock. The firmware owns the I/O; this header decides. One object (UrmMachine) holds the F4 core (the
// one stop primitive), the in-RAM image of the durable recovery record and the stage; urm_step() returns the NEXT action for the firmware to perform and the
// urm_on_*() functions report what happened. The restore decisions come from ecco_urm_plan.h, every raise passes the gate T_cur in ecco_safe_release.h.
//
// Stages (a trigger edge in any stage but IDLE only coalesces):
//   R0 COMMIT0   the RAM latch is set FIRST (f4_trigger / m.latch), then ONE commit of the PREEMPT_REQUIRED record (reason, profile generation and binding,
//                latched ceiling, mode, event_seq + 1). A commit failure NEVER blocks R1: the commit is retried on the 15 s tick, F4 goes on.
//   R1 PROTECT   F4 (always for an urgent reason; for GRID_LOSS and PLAN_LOST only when an obligation is open or the live state is more permissive than the
//                profile), then, with a valid profile, the lowering writes of the restrictive class (244 0 -> 2, powers and 230 down to the profile).
//   R2 TERMINATE the firmware ends every automation in place (Gentle to HOLDING under the latch, Free Power and Dump closed, arms off). Never END, Force,
//                Accept or a feature's own raising restore.
//   R4 FINAL     PROTECT_ONLY: one fresh read classified against the profile (ALREADY_AT_PROFILE / PROTECTED_COMPLETE / PROTECTED_ONLY_BLOCKED_RAISE /
//                PROTECTED_PARTIAL; no profile: PREEMPTED_NO_PROFILE; unusable profile: BLOCKED_PROFILE_UNAVAILABLE; unreadable: PREEMPTED_ONLY) and HOLD.
//   R3 RESTORE   mode FULL, or the owner's RESTORE_PROFILE from a terminal state: FROM captured and committed (APPLY_IN_PROGRESS) BEFORE the first write; then
//                read, plan one step, gate it if it raises, write, SEPARATE fresh read to confirm (a mismatch is retried once, then BLOCKED_APPLY_FAILED),
//                journal the step; HOLD and retry on backoff 15/30/60/120/300 s; the bound (slot end + 1800 s, at most 21600 s) ends it BLOCKED. DONE on a fresh
//                read equal to the profile is the R4 verify (APPLIED_VERIFIED or ALREADY_AT_PROFILE).
//   HOLD         terminal until the owner acts: RESTORE_PROFILE, REACTIVATE (needs readiness) or ACCEPT (needs the attestation); nothing else clears it. A latch
//                self-clears only when the episode wrote nothing and the live state already equals the profile on E1.
// The latch is "the durable record is not CLEAR" and fails CLOSED: an unreadable store or a defective record is a latch (DURABLE_LOST / MARKER_DIVERGENCE).
// A returning heartbeat, a display tick and SmartDeye activity are NOT triggers and never clear anything.
//
// The executable specification is registry/urm_model.py (same names, same integer arithmetic); registry/tests/test_urm_core.py drives this header and the
// model in lockstep through registry/tests/urm_harness.cpp over a simulated inverter with fault injection and checks the safety properties on the answers.

#include <cstddef>
#include <cstdint>

#include "ecco_f4.h"
#include "ecco_r1_contract.h"
#include "ecco_safe_release.h"
#include "ecco_urm_plan.h"
#include "ecco_urm_records.h"

namespace ecco_r1 {

enum UrmStage : uint8_t {
  UST_IDLE = 0,
  UST_COMMIT0 = 1,
  UST_P_READ = 2,        // GRID_LOSS / PLAN_LOST: one read to decide whether F4 is needed
  UST_P_F4 = 3,          // F4 running (the machine waits; F4 never gives up)
  UST_P_LOWER_READ = 4,  // a fresh read to find the next R1 lowering write
  UST_P_LOWER_WRITE = 5,
  UST_TERMINATE = 6,
  UST_FINAL_READ = 7,
  UST_R3_READ = 8,
  UST_R3_BEGIN = 9,      // FROM and APPLY_IN_PROGRESS are being committed
  UST_R3_WRITE = 10,
  UST_R3_CONFIRM = 11,
  UST_R3_WAIT = 12,
  UST_HOLD = 13,
};

enum UrmActionKind : uint8_t { UA_NONE = 0, UA_WAIT = 1, UA_COMMIT = 2, UA_F4_READ = 3, UA_F4_WRITE = 4, UA_READ_FULL = 5, UA_WRITE = 6, UA_TERMINATE = 7 };

struct UrmAction {
  uint8_t kind = UA_NONE;
  uint16_t reg = 0;
  uint16_t value = 0;
};

// Owner action refusals (SV-002); 0 = accepted.
enum UrmRefusal : uint8_t {
  URF_OK = 0,
  URF_NOT_TERMINAL = 1,   // only from the HOLD stage
  URF_NO_PROFILE = 2,     // RESTORE_PROFILE needs a VALID profile
  URF_NOT_READY = 3,      // REACTIVATE needs readiness (FW-032)
  URF_NO_ATTEST = 4,      // ACCEPT needs the owner's attestation (FW-035)
  URF_F4_PENDING = 5,     // an F4 run is open or UNCONFIRMED
  URF_DURABLE_LOST = 6,   // the owner must save the profile again first
};

// One entry of the recovery ring (S-003): written at the end of each episode.
struct RingEntryV2 {
  uint32_t event_seq = 0;
  uint32_t epoch = 0;
  uint8_t reason = 0;
  uint8_t result = 0;
  uint8_t state = 0;
  uint8_t f4_slots = 0;
  uint16_t held_back_low = 0;
};

// The facts the firmware supplies at every step (all current).
struct UrmEnv {
  uint32_t now_ms = 0;            // monotonic uptime
  bool bus_free = false;
  bool obligation_open = false;   // an ECCO grid charge is open: a lease with a Grid source, Free Power, Dump, an owed planned stop
  uint8_t profile_class = PC_NOT_CAPTURED;
  FallbackProfileV2 profile{};    // meaningful only when profile_class == PC_VALID
  bool ct_fresh = false;          // FW-070
  bool ownership_ok = true;       // the ownership read equals the expected value
  int32_t import_latest_w = 0;
  int32_t import_mean30_w = 0;
  uint8_t tickable_mask = 0;      // slots that may be re-ticked now (not running, not due within 300 s, clock trusted)
  uint32_t secs_to_slot_end = 0;  // seconds until the current Grid slot ends (a large number when none runs or the clock is untrusted)
  uint32_t epoch = 0;             // UTC epoch, 0 when the clock is not trusted
  uint8_t feature_mask = 0;       // kFeature*: which features had an obligation open at the trigger
  int32_t ceiling_latched_w = 0;  // the import ceiling latched by the open lease (0 = none: the 11,000 W default); recorded at the trigger, never reset by a boot
  bool ready = false;             // FW-032 readiness for REACTIVATE
  bool attest = false;            // FW-035
  bool grid_lost = false;         // F-13: the grid state is known and the grid is NOT connected (islanded): the CT then reads about 0 and says nothing about the house, so no restore raise may be made
  // FW4-02 (round 4): the battery discharge that STOPS when a step starts or resumes charging (or raises a discharge floor) and then falls on the grid. The default says "known, none" so the lockstep harness and the model need
  // not state it; the firmware's r1_env always takes both from the facts, which default to "not known" (fail closed).
  bool batt_ok = true;
  int32_t batt_discharge_w = 0;
  // FW6-01 (round 6, part H review VF-01): the inverter's own clock was read at most 90 s ago and is plausible, so tickable_mask was derived from the NTP time AND from the inverter's own time of day. The default says "known" like batt_ok;
  // the firmware's r1_env always takes it from the facts (default: not known, fail closed). Without it the step is not proven idle and keeps the whole gate test.
  // FW7-03 (round 7, part I review F2-03): the firmware's r1_env states it only when, besides the clock having been read, the slot times of the poll cache the mask came from are the saved profile's: a restore step is planned only after
  // urm_ctx_equal, so the times of the fresh read of that very step ARE the profile's; a cache that is behind the registers (up to 90 s) gives the whole gate test.
  bool clock_view_ok = true;
  // FW8-01 (round 8, part J review V3-01): the slot times of the poll cache the tickable mask came from are the saved profile's (the times of the fresh read of the step: urm_ctx_equal), whatever the inverter clock did. The default says "known"
  // like batt_ok and clock_view_ok (FW5-01 as before for a caller that never states it); the firmware's r1_env always takes it from the facts. Without it the battery's discharge is counted for the re-tick, as for any other slot.
  bool times_view_ok = true;
};

struct UrmMachine {
  F4Run f4;
  RecoveryRecordV2 rec = recovery_v2_clear_record(0, 0);
  uint8_t mode = MODE_PROTECT_ONLY;
  uint8_t stage = UST_IDLE;
  bool durable_lost = false;
  bool commit_owed = false;
  bool commit_failed = false;
  uint32_t commit_fail_ms = 0;
  uint32_t stage_ms = 0;
  bool deferred_f4 = false;      // GRID_LOSS: F4 only when needed
  bool settle_hold = false;      // after F4 go straight back to HOLD (a trigger in HOLD, or a boot with a terminal record)
  uint8_t f4_reason = F4R_NONE;
  bool f4_unconfirmed_recorded = false;
  UrmLive live;
  bool live_valid = false;
  UrmStep step;
  uint8_t holds = 0;
  uint8_t last_hold_reason = 0;
  uint8_t mismatch = 0;
  uint8_t lower_tries = 0;
  uint8_t final_fails = 0;
  uint32_t r3_start_ms = 0;
  uint32_t r3_bound_s = 0;
  bool r3_started = false;
  bool resuming = false;         // boot found APPLY_IN_PROGRESS
  bool wrote_any = false;        // an R3 step was confirmed this episode
  bool wrote_lower = false;      // an R1 lowering write was made
  bool terminated_any = false;   // R2 changed something
  uint32_t raises = 0;           // confirmed gated raises (the firmware restarts the post-raise watch on every change)
  uint32_t last_raise_ms = 0;
  bool ring_ready = false;
  RingEntryV2 ring;
  bool f4_asked = false;         // WS-05: F4 was asked in this episode (a GRID_LOSS episode that found nothing to stop never asked it)
  uint8_t refires = 0;           // WS-05: F4 runs repeated because a fresh read showed a Grid bit again after F4 verified (bounded by kF4RefireMax)
  uint32_t hold_reclass = 0;     // FW4-01: how many times an F4 run in a terminal HOLD sent the machine back to ONE fresh classifying read (the runtime keeps the live match unbelieved for two polls after each)
};

// WS-05: after F4 verified, a fresh read of an emergency episode that shows a Grid bit again means a transaction that was already in flight when F4 started (a Free Power START, a TOU
// apply) or a foreign writer put it back. F4 runs again (coalescing); the number of repeats per episode is bounded, then the existing classification (PROTECTED_PARTIAL, held, alert) stands.
constexpr uint8_t kF4RefireMax = 3;

constexpr bool urm_active(const UrmMachine &m) { return m.stage != UST_IDLE; }
// Every raise path refuses while this is true (R_F4_LATCHED): the RAM latch of F4, an open episode, a lost durable store.
inline bool urm_latch(const UrmMachine &m) { return m.stage != UST_IDLE || m.durable_lost || m.f4.latch_ram; }
inline uint8_t urm_published_state(const UrmMachine &m) {
  if (m.durable_lost) return PS_PROTECTIVE_HOLD;
  return published_state_of(m.rec);
}

inline bool urm_profile_valid(const UrmEnv &e) { return e.profile_class == PC_VALID; }

// The F4 reason an urgent trigger uses is the caller's; this maps a recovery reason to whether F4 starts at once (urgent) or only when needed (deferred).
constexpr bool urm_reason_deferred(uint8_t f4_reason) { return f4_reason == F4R_GRID_LOSS; }

// ---------------------------------------------------------------------------------------------------------------------
// Record helpers
// ---------------------------------------------------------------------------------------------------------------------
inline void urm_mark_commit(UrmMachine &m) { m.commit_owed = true; }

inline void urm_sync_f4_slots(UrmMachine &m) {
  if (m.rec.f4_slots != (m.f4.episode_slots & 0x3Fu)) {
    m.rec.f4_slots = (uint8_t) (m.f4.episode_slots & 0x3Fu);
    urm_mark_commit(m);
  }
}

inline void urm_seal(UrmMachine &m) { m.rec = seal_recovery_v2(m.rec); }

// A new episode: the counters survive, everything else is rebuilt; the record is PREEMPT_REQUIRED and is to be committed.
inline void urm_begin_record(UrmMachine &m, uint8_t recovery_reason, bool emergency, const UrmEnv &e) {
  const uint32_t seq = m.rec.event_seq + 1;
  const uint16_t unexplained = m.rec.unexplained_changes;
  RecoveryRecordV2 s{};
  s.magic = RECOVERY_V2_MAGIC;
  s.schema = RECOVERY_V2_SCHEMA;
  s.size = RECOVERY_V2_SIZE;
  s.state = RS_PREEMPT_REQUIRED;
  s.reason = recovery_reason;
  s.result = RE_NONE;
  s.flags = emergency ? kFlagF4Emergency : 0;
  s.event_seq = seq;
  s.event_epoch = e.epoch;
  if (urm_profile_valid(e)) {
    s.profile_generation = e.profile.generation;
    s.profile_binding = e.profile.binding;
  }
  s.feature_mask = (uint8_t) (e.feature_mask & 0x1Fu);
  s.latched_ceiling_w = (uint16_t) effective_ceiling_w(e.ceiling_latched_w);
  s.unexplained_changes = unexplained;
  s.mode_at_event = m.mode;
  m.rec = s;
  urm_seal(m);
  urm_mark_commit(m);
}

inline void urm_finish(UrmMachine &m, uint8_t result, uint8_t fault, const UrmEnv &e) {
  m.rec.result = result;
  m.rec.state = recovery_result_latched(result) ? (uint8_t) RS_LATCHED_COMPLETE : (uint8_t) RS_BLOCKED;
  m.rec.fault_code = fault;
  m.rec.f4_slots = (uint8_t) (m.f4.episode_slots & 0x3Fu);
  m.rec.held_back_mask = (m.live_valid && urm_profile_valid(e)) ? (urm_diff_mask(e.profile, m.live) & 0xFFFFFu) : 0u;
  if (result == RE_ALREADY_AT_PROFILE || result == RE_APPLIED_VERIFIED || result == RE_PREEMPTED_NO_PROFILE || result == RE_PREEMPTED_ONLY) m.rec.held_back_mask = 0;
  urm_seal(m);
  urm_mark_commit(m);
  m.resuming = false;  // FW4-12 (VA-spec F4): a resume decision belongs to the run that found APPLY_IN_PROGRESS at boot; once the run is finished no stale flag may steer the next owner restore (PROTECT_ONLY never resumes a restore)
  m.stage = UST_HOLD;
  m.stage_ms = e.now_ms;
}

inline void urm_end_episode(UrmMachine &m, uint8_t ring_result, const UrmEnv &e) {
  m.ring.event_seq = m.rec.event_seq;
  m.ring.epoch = m.rec.event_epoch;
  m.ring.reason = m.rec.reason;
  m.ring.result = ring_result;
  m.ring.state = m.rec.state;
  m.ring.f4_slots = m.rec.f4_slots;
  m.ring.held_back_low = (uint16_t) (m.rec.held_back_mask & 0xFFFFu);
  m.ring_ready = true;
  m.rec = recovery_v2_clear_record(m.rec.event_seq, m.rec.unexplained_changes);
  urm_mark_commit(m);
  f4_clear_latch(m.f4);
  m.stage = UST_IDLE;
  m.stage_ms = e.now_ms;
  m.live_valid = false;
  m.holds = 0;
  m.mismatch = 0;
  m.lower_tries = 0;
  m.final_fails = 0;
  m.r3_started = false;
  m.resuming = false;
  m.wrote_any = false;
  m.wrote_lower = false;
  m.terminated_any = false;
  m.f4_unconfirmed_recorded = false;
  m.deferred_f4 = false;
  m.settle_hold = false;
  m.f4_asked = false;
  m.refires = 0;
}

// ---------------------------------------------------------------------------------------------------------------------
// Triggers
// ---------------------------------------------------------------------------------------------------------------------
// A trigger edge (every trigger of the contract goes through here). f4_reason is an EMERGENCY F4 reason; recovery_reason the record's reason code.
// The RAM latch is set first (inside f4_trigger for an urgent reason, here for a deferred one), then the record is begun. A trigger in an open episode
// only coalesces (an urgent trigger restarts the protective run in the stage after an interrupted restore).
inline void urm_trigger(UrmMachine &m, uint8_t f4_reason, uint8_t recovery_reason, const UrmEnv &e) {
  const bool deferred = urm_reason_deferred(f4_reason);
  if (m.stage == UST_IDLE && !m.durable_lost) {
    if (!deferred) f4_trigger(m.f4, f4_reason, e.now_ms);
    else m.f4.latch_ram = true;
    m.f4_reason = f4_reason;
    m.deferred_f4 = deferred;
    urm_begin_record(m, recovery_reason, true, e);
    m.stage = UST_COMMIT0;
    m.stage_ms = e.now_ms;
    m.holds = 0;
    m.mismatch = 0;
    m.lower_tries = 0;
    m.final_fails = 0;
    m.r3_started = false;
    m.resuming = false;
    m.wrote_any = false;
    m.wrote_lower = false;
    m.terminated_any = false;
    m.f4_unconfirmed_recorded = false;
    m.settle_hold = false;
    m.live_valid = false;
    m.f4_asked = !deferred;
    m.refires = 0;
    return;
  }
  // an open episode (or a lost store): coalesce
  f4_trigger(m.f4, f4_reason, e.now_ms);
  m.f4_asked = true;
  if (m.stage >= UST_R3_READ && m.stage <= UST_R3_WAIT) {  // an emergency during a restore: stop restoring, protect again (the episode then ends as protected)
    m.stage = UST_P_F4;
    m.stage_ms = e.now_ms;
    m.r3_started = false;
  } else if (m.stage == UST_HOLD) {  // protect again and settle back into the same terminal record
    m.settle_hold = true;
    m.stage = UST_P_F4;
    m.stage_ms = e.now_ms;
  } else if (m.stage == UST_FINAL_READ || m.stage == UST_P_READ) {
    m.stage = UST_P_F4;
    m.stage_ms = e.now_ms;
  }
}

// ---------------------------------------------------------------------------------------------------------------------
// The step
// ---------------------------------------------------------------------------------------------------------------------
inline bool urm_commit_due(const UrmMachine &m, const UrmEnv &e) {
  return m.commit_owed && (!m.commit_failed || elapsed_ms(e.now_ms, m.commit_fail_ms) >= kF4RetryTickS * 1000u);
}

inline void urm_after_f4(UrmMachine &m, const UrmEnv &e) {
  (void) e;
  if (m.stage == UST_IDLE) return;  // a PLANNED run (no episode) keeps its own books
  if (m.f4.state == F4_UNCONFIRMED && !m.f4_unconfirmed_recorded) {
    m.f4_unconfirmed_recorded = true;
    m.rec.state = RS_BLOCKED;
    m.rec.result = RE_BLOCKED_PROTECT_UNCONFIRMED;
    m.rec.fault_code = R_F4_UNCONFIRMED;
    m.rec.f4_slots = (uint8_t) (m.f4.episode_slots & 0x3Fu);
    urm_seal(m);
    urm_mark_commit(m);
  } else if (m.f4.state == F4_VERIFIED && !f4_pending(m.f4)) {
    if (m.f4_unconfirmed_recorded) {  // it verified after all: the record is an ordinary open episode again
      m.f4_unconfirmed_recorded = false;
      if (m.rec.state == RS_BLOCKED && m.rec.result == RE_BLOCKED_PROTECT_UNCONFIRMED) {
        m.rec.state = RS_PREEMPT_REQUIRED;
        m.rec.result = RE_NONE;
        m.rec.fault_code = 0;
      }
    }
    m.rec.f4_slots = (uint8_t) (m.f4.episode_slots & 0x3Fu);
    urm_seal(m);
    urm_mark_commit(m);
  }
}

inline UrmAction urm_wait() {
  UrmAction a;
  a.kind = UA_WAIT;
  return a;
}

inline UrmAction urm_read() {
  UrmAction a;
  a.kind = UA_READ_FULL;
  return a;
}

inline void urm_hold_step(UrmMachine &m, uint8_t reason, const UrmEnv &e) {
  if (m.holds < 255) m.holds = (uint8_t) (m.holds + 1);
  m.last_hold_reason = reason;
  m.stage = UST_R3_WAIT;
  m.stage_ms = e.now_ms;
}

inline void urm_r3_plan(UrmMachine &m, const UrmEnv &e);

// The gate T_cur for a step with the facts of this very moment (called when the step is planned AND again right before it is written).
inline GateOut urm_gate_eval(const UrmMachine &m, const UrmStep &s, const UrmEnv &e) {
  GateIn g = urm_gate_in(s, m.live);
  g.latch_set = urm_latch(m);
  g.f4_pending = f4_pending(m.f4);
  g.ct_fresh = e.ct_fresh;
  g.bus_quiet = e.bus_free;
  g.ownership_ok = e.ownership_ok;
  g.import_latest_w = e.import_latest_w;
  g.import_mean30_w = e.import_mean30_w;
  g.ceiling_latched_w = m.rec.latched_ceiling_w;
  // FW5-01 (round 5, part G review VC-02 / F1): the re-tick of a slot that is NOT running (the planner only plans it for a tickable slot: not running, at least 300 s from its start and from its end, and the write-time check below
  // holds it otherwise) cannot stop the battery now, so the battery's discharge is not counted for it: the evening restore with the battery covering the house load, the CT at about 0, no longer holds for 21,600 s
  if (s.raise_kind == RK_RETICK_SOURCE && s.slot >= 1 && s.slot <= kSlotCount && ((e.tickable_mask >> (s.slot - 1)) & 1u) != 0) {
    g.discharge_rule = DR_NEVER;
    // FW6-01 (round 6, part H review VF-01): such a tick starts nothing now, so the planned charge is not judged against the house load of this moment (the evening restore with 2 kW on the grid was held until the 21,600 s bound and the night
    // charge was lost): the headroom is the house import alone. Only when the inverter's own clock was read too (clock_view_ok): without it the mask is the NTP view alone, the inverter may be minutes or hours away from it, and the whole test stays
    g.idle_slot = e.clock_view_ok;
    // FW8-01 (round 8, part J review V3-01): ... and the discharge is not counted (nor the planned charge left out) only while the cache shows the saved profile's times (the mask is proven on the slot table as it is now); a cache that is behind
    // (the display moved a slot to start now, less than 90 s ago) leaves the rule of any other slot: the battery covering the house is counted, the whole old test applies
    if (!e.times_view_ok) {
      g.discharge_rule = DR_BY_KIND;
      g.idle_slot = false;
    }
  }
  // FW4-02: the battery that covers the house load stops discharging when this step starts or resumes charging (or raises a floor): the discharge is import afterwards; an unknown or stale reading holds the step (FW5-09: ONE composition)
  return gate_decide(gate_with_battery(g, e.batt_ok, e.batt_discharge_w));
}

inline UrmAction urm_step(UrmMachine &m, const UrmEnv &e) {
  UrmAction a;
  // a restore that cannot even commit its APPLY_IN_PROGRESS record (or a journal record behind a step it already wrote) ends at the bound (F-02: R3 writes wait for the durable record)
  if ((m.stage == UST_R3_BEGIN || (m.stage == UST_R3_WRITE && m.commit_owed)) && m.r3_started && elapsed_ms(e.now_ms, m.r3_start_ms) >= m.r3_bound_s * 1000u) {
    urm_finish(m, RE_BLOCKED_APPLY_FAILED, R_URM_RESTORE_STEP_HELD, e);
    return urm_wait();
  }
  // the one bus user goes first: F4, whatever the stage
  if (urm_commit_due(m, e)) {
    a.kind = UA_COMMIT;
    return a;
  }
  if (f4_pending(m.f4)) {
    const F4Action fa = f4_step(m.f4, e.now_ms, e.bus_free);
    if (fa.kind == FA_READ) {
      a.kind = UA_F4_READ;
      return a;
    }
    if (fa.kind == FA_WRITE) {
      a.kind = UA_F4_WRITE;
      a.reg = fa.reg;
      a.value = fa.value;
      return a;
    }
    return urm_wait();
  }
  switch (m.stage) {
    case UST_COMMIT0:
      m.stage = m.deferred_f4 ? (uint8_t) UST_P_READ : (uint8_t) UST_P_F4;
      m.stage_ms = e.now_ms;
      return urm_wait();
    case UST_P_READ:
    case UST_P_LOWER_READ:
    case UST_FINAL_READ:
    case UST_R3_READ:
    case UST_R3_CONFIRM:
      if (m.stage == UST_R3_READ && e.grid_lost) return urm_wait();  // F-13 (contract 4.2: GRID_LOSS restores after the grid returns): no restore starts, and no restore read is made, while the grid is lost
      if (m.stage == UST_P_LOWER_READ && !urm_profile_valid(e)) {
        m.stage = UST_TERMINATE;
        return urm_wait();
      }
      return e.bus_free ? urm_read() : urm_wait();
    case UST_P_F4:  // F4 is idle: it verified (an UNCONFIRMED run is still pending and never reaches here)
      if (m.settle_hold && (m.rec.state == RS_LATCHED_COMPLETE || m.rec.state == RS_BLOCKED)) {
        m.settle_hold = false;
        // FW4-01 (round 4, review VA-spec F1 / VA-break F1): an F4 that ran in a terminal HOLD (a reboot, a breach caught by the post-raise watch, a second owner stop) and CLEARED a Grid bit has undone what a verified
        // result (APPLIED_VERIFIED, ALREADY_AT_PROFILE) said: the live words no longer equal the saved profile, yet the record would keep the old result and readiness would read READY. The result is classified again
        // from ONE fresh read (the same R4 classification as a protect-only episode: PROTECTED_ONLY_BLOCKED_RAISE and so on), so the owner's RESTORE_PROFILE stays the way back and REACTIVATE is refused until it ran.
        // An F4 run that cleared nothing changes no register: the verified result stands. Without a VALID profile nothing can be classified: the record stays as it was.
        if (m.f4.run_slots != 0 && (m.rec.result == RE_APPLIED_VERIFIED || m.rec.result == RE_ALREADY_AT_PROFILE) && urm_profile_valid(e)) {
          m.final_fails = 0;
          m.hold_reclass = m.hold_reclass + 1;
          m.stage = UST_FINAL_READ;
        } else {
          m.stage = UST_HOLD;
        }
      } else {
        m.settle_hold = false;
        m.stage = UST_P_LOWER_READ;
        m.lower_tries = 0;
      }
      m.stage_ms = e.now_ms;
      return urm_wait();
    case UST_P_LOWER_WRITE:
      if (!e.bus_free) return urm_wait();
      a.kind = UA_WRITE;
      a.reg = m.step.reg;
      a.value = m.step.value;
      return a;
    case UST_TERMINATE:
      if (m.commit_owed) return urm_wait();  // F-02: R2 retires the leases (their durable markers are cleared): the recovery record must be durable first, else a reboot would find no obligation and no latch
      a.kind = UA_TERMINATE;
      return a;
    case UST_R3_BEGIN:  // the APPLY_IN_PROGRESS record is committed (the commit was served above): every decision and the final verify use a FRESH read
      if (m.commit_owed) return urm_wait();  // F-02: a failed commit never lets the restore start (FROM and APPLY_IN_PROGRESS are durable BEFORE the first R3 write); the bound above ends it
      m.stage = UST_R3_READ;
      m.stage_ms = e.now_ms;
      return urm_wait();
    case UST_R3_WRITE:
      if (!e.bus_free) return urm_wait();
      if (m.commit_owed) return urm_wait();  // F-02: no R3 write while the recovery record is not durable (the bound above ends a restore that never commits)
      if (m.step.gated && e.grid_lost) {  // F-13: a raise planned before the grid was lost is held (the islanded CT reads about 0 and would pass every raise)
        urm_hold_step(m, R_RAISE_CT_UNTRUSTED, e);
        return urm_wait();
      }
      if (m.step.gated) {  // the raise is re-checked at the moment of the write: the CT, the bus, the ownership and the slot may have changed since the plan
        if (m.step.raise_kind == RK_RETICK_SOURCE && ((e.tickable_mask >> (m.step.slot - 1)) & 1u) == 0) {
          urm_hold_step(m, R_BASELINE_TICK_HELD, e);
          return urm_wait();
        }
        const GateOut o = urm_gate_eval(m, m.step, e);
        if (o.decision != GD_ALLOW && o.decision != GD_SIZED) {
          urm_hold_step(m, o.reason, e);
          return urm_wait();
        }
        if (m.step.raise_kind == RK_RAISE_230) m.step.value = o.allowed_a;
      }
      a.kind = UA_WRITE;
      a.reg = m.step.reg;
      a.value = m.step.value;
      return a;
    case UST_R3_WAIT:
      if (elapsed_ms(e.now_ms, m.stage_ms) >= urm_backoff_s(m.holds) * 1000u) {
        m.stage = UST_R3_READ;
        return e.bus_free ? urm_read() : urm_wait();
      }
      return urm_wait();
    default:
      return a;  // IDLE and HOLD: nothing to do
  }
}

// ---------------------------------------------------------------------------------------------------------------------
// Reports
// ---------------------------------------------------------------------------------------------------------------------
inline void urm_on_commit(UrmMachine &m, bool ok, const UrmEnv &e) {
  if (ok) {
    m.commit_owed = false;
    m.commit_failed = false;
  } else {
    m.commit_failed = true;
    m.commit_fail_ms = e.now_ms;
  }
}

inline void urm_on_f4_read(UrmMachine &m, bool ok, const uint16_t *words, const UrmEnv &e) {
  f4_on_read(m.f4, ok, words, e.now_ms);
  urm_after_f4(m, e);
}
inline void urm_on_f4_write(UrmMachine &m, bool ok, const UrmEnv &e) {
  f4_on_write(m.f4, ok, e.now_ms);
  urm_after_f4(m, e);
}

// R3: plan the next step from the fresh read in m.live.
inline void urm_r3_plan(UrmMachine &m, const UrmEnv &e) {
  const UrmStep s = urm_next_step(e.profile, m.live, e.tickable_mask);
  if (s.kind != US_DONE && s.kind != US_BLOCKED && elapsed_ms(e.now_ms, m.r3_start_ms) >= m.r3_bound_s * 1000u) {
    urm_finish(m, urm_hold_result(m.last_hold_reason), m.last_hold_reason != 0 ? m.last_hold_reason : (uint8_t) R_URM_RESTORE_STEP_HELD, e);
    return;
  }
  if (s.kind == US_DONE) {
    const uint8_t r = urm_verify_result(e.profile, m.live, m.wrote_any);
    if (r == RE_NONE) urm_finish(m, RE_BLOCKED_APPLY_FAILED, R_URM_VERIFY_FAILED, e);
    else urm_finish(m, r, 0, e);
    return;
  }
  if (s.kind == US_BLOCKED) {
    urm_finish(m, s.result, s.reason, e);
    return;
  }
  if (s.kind == US_HELD) {
    urm_hold_step(m, s.reason, e);
    return;
  }
  m.step = s;
  if (s.gated) {
    const GateOut o = urm_gate_eval(m, s, e);
    if (o.decision != GD_ALLOW && o.decision != GD_SIZED) {
      urm_hold_step(m, o.reason, e);
      return;
    }
    if (s.raise_kind == RK_RAISE_230) m.step.value = o.allowed_a;
  }
  m.stage = UST_R3_WRITE;
  m.stage_ms = e.now_ms;
}

inline bool urm_from_capture(UrmMachine &m, const UrmEnv &e) {
  RecoveryRecordV2 s = m.rec;
  s.from_244 = m.live.r244;
  for (uint8_t i = 0; i < kSlotCount; i++) {
    s.from_256_261[i] = m.live.power[i];
    s.from_268_279[i] = m.live.target[i];
    s.from_268_279[6 + i] = m.live.source[i];
  }
  s.from_230 = m.live.r230;
  s.from_232 = m.live.r232;
  s.profile_generation = e.profile.generation;
  s.profile_binding = e.profile.binding;
  s.flags = (uint8_t) (s.flags | kFlagApplyCommitted);
  s.state = RS_APPLY_IN_PROGRESS;
  s.result = RE_NONE;
  s.apply_attempts = 0;
  s.verify_mismatches = 0;
  s.last_step = 0;
  s.last_step_reg = 0;
  s.last_step_readback = 0;
  s.fault_code = 0;
  s.held_back_mask = 0;
  if (!recovery_v2_from_domain_valid(s)) return false;
  m.rec = seal_recovery_v2(s);
  return true;
}

// R1 lowering: with a valid profile the next restrictive lowering write (244 0 -> 2, powers and 230 down to the profile; bounded), else on to R2.
inline void urm_lower_decide(UrmMachine &m, const UrmEnv &e) {
  if (!urm_profile_valid(e)) {
    m.stage = UST_TERMINATE;
    return;
  }
  const UrmStep s = urm_restrictive_step(e.profile, m.live, false, false);
  if (s.kind == US_WRITE && m.lower_tries < 6) {
    m.lower_tries = (uint8_t) (m.lower_tries + 1);
    m.step = s;
    m.stage = UST_P_LOWER_WRITE;
  } else {
    m.stage = UST_TERMINATE;
  }
}

// WS-05: true (and F4 asked again) when this fresh read of an emergency episode shows a Grid bit after F4 has run in it.
inline bool urm_refire_f4(UrmMachine &m, const UrmLive &live, const UrmEnv &e) {
  if (!m.f4_asked || m.refires >= kF4RefireMax || !urm_any_grid_bit(live)) return false;
  m.refires = (uint8_t) (m.refires + 1);
  f4_trigger(m.f4, m.f4_reason, e.now_ms);
  m.stage = UST_P_F4;
  m.stage_ms = e.now_ms;
  return true;
}

inline void urm_on_read(UrmMachine &m, bool ok, const UrmLive &live, const UrmEnv &e) {
  switch (m.stage) {
    case UST_P_READ:
      if (!ok) return;  // retried on the next call
      m.live = live;
      m.live_valid = true;
      if (e.obligation_open || (urm_profile_valid(e) && urm_differs_raising(e.profile, live))) {
        f4_trigger(m.f4, m.f4_reason, e.now_ms);
        m.f4_asked = true;
        m.stage = UST_P_F4;
        m.stage_ms = e.now_ms;
        return;
      }
      urm_lower_decide(m, e);
      return;
    case UST_P_LOWER_READ:
      if (!ok) return;
      m.live = live;
      m.live_valid = true;
      if (urm_refire_f4(m, live, e)) return;
      urm_lower_decide(m, e);
      return;
    case UST_FINAL_READ: {
      if (!ok) {
        m.final_fails = (uint8_t) (m.final_fails + 1);
        if (m.final_fails >= 3) urm_finish(m, RE_PREEMPTED_ONLY, 0, e);
        return;
      }
      m.live = live;
      m.live_valid = true;
      if (urm_refire_f4(m, live, e)) return;
      if (urm_profile_valid(e)) {
        const uint8_t r = urm_protect_only_result(e.profile, live);
        const uint8_t fault = r == RE_PROTECTED_ONLY_BLOCKED_RAISE ? (uint8_t) R_URM_PROTECT_ONLY_HOLD : r == RE_PROTECTED_PARTIAL ? (uint8_t) R_URM_RESTORE_STEP_HELD : (uint8_t) 0;
        urm_finish(m, r, fault, e);
        // proportional latch: nothing written and already at the profile on E1 clears itself
        if ((r == RE_ALREADY_AT_PROFILE || r == RE_PROTECTED_COMPLETE) && !m.wrote_lower && !m.wrote_any && !m.terminated_any && m.f4.episode_slots == 0) urm_end_episode(m, r, e);
      } else if (e.profile_class == PC_NOT_CAPTURED) {
        urm_finish(m, RE_PREEMPTED_NO_PROFILE, 0, e);
      } else {
        urm_finish(m, RE_BLOCKED_PROFILE_UNAVAILABLE, R_START_PROFILE_NOT_VALID, e);
      }
      return;
    }
    case UST_R3_READ: {
      if (!ok) {
        urm_hold_step(m, 0, e);
        return;
      }
      m.live = live;
      m.live_valid = true;
      if (!m.r3_started) {
        m.r3_started = true;
        m.r3_start_ms = e.now_ms;
        m.r3_bound_s = urm_r3_bound_s(e.secs_to_slot_end);
      }
      if (m.rec.state != RS_APPLY_IN_PROGRESS) {
        if (!urm_profile_valid(e)) {
          urm_finish(m, RE_BLOCKED_PROFILE_UNAVAILABLE, R_START_PROFILE_NOT_VALID, e);
          return;
        }
        if (!urm_live_in_domain(live) || !urm_from_capture(m, e)) {
          urm_finish(m, RE_BLOCKED_LIVE_OUT_OF_DOMAIN, R_URM_RESTORE_STEP_HELD, e);
          return;
        }
        urm_mark_commit(m);
        m.stage = UST_R3_BEGIN;  // the next step() serves the commit first; the plan follows from this read
        m.stage_ms = e.now_ms;
        return;
      }
      if (m.resuming) {
        m.resuming = false;
        if (!urm_profile_valid(e) || e.profile.generation != m.rec.profile_generation || e.profile.binding != m.rec.profile_binding ||
            !urm_resume_allowed(e.profile, m.rec, live)) {
          urm_finish(m, RE_BLOCKED_MARKER_DIVERGENCE, R_UNEXPLAINED_CHANGE, e);
          return;
        }
      }
      urm_r3_plan(m, e);
      return;
    }
    case UST_R3_BEGIN:
      return;
    case UST_R3_CONFIRM: {
      if (!ok) {
        urm_hold_step(m, 0, e);
        return;
      }
      m.live = live;
      m.live_valid = true;
      uint16_t got = 0;
      if (m.step.reg == kRegCurrent) got = live.r230;
      else if (m.step.reg == kRegExportMode) got = live.r244;
      else if (m.step.reg >= kRegPowerFirst && m.step.reg < kRegPowerFirst + kSlotCount) got = live.power[m.step.reg - kRegPowerFirst];
      else if (m.step.reg >= kRegTargetFirst && m.step.reg < kRegTargetFirst + kSlotCount) got = live.target[m.step.reg - kRegTargetFirst];
      else if (m.step.reg >= kRegSourceFirst && m.step.reg <= kRegSourceLast) got = live.source[m.step.reg - kRegSourceFirst];
      if (got == m.step.value) {
        m.wrote_any = true;
        m.mismatch = 0;
        m.holds = 0;
        m.last_hold_reason = 0;
        m.rec.last_step = m.step.index;
        m.rec.last_step_reg = m.step.reg;
        m.rec.last_step_readback = got;
        if (m.rec.apply_attempts < 255) m.rec.apply_attempts = (uint8_t) (m.rec.apply_attempts + 1);
        urm_seal(m);
        urm_mark_commit(m);
        if (m.step.gated) {
          m.raises = m.raises + 1;
          m.last_raise_ms = e.now_ms;
        }
        urm_r3_plan(m, e);
        return;
      }
      if (m.rec.verify_mismatches < 255) m.rec.verify_mismatches = (uint8_t) (m.rec.verify_mismatches + 1);
      m.mismatch = (uint8_t) (m.mismatch + 1);
      urm_seal(m);
      if (m.mismatch >= 2) {
        urm_finish(m, RE_BLOCKED_APPLY_FAILED, R_URM_VERIFY_FAILED, e);
        return;
      }
      urm_r3_plan(m, e);
      return;
    }
    default:
      return;
  }
}

inline void urm_on_write(UrmMachine &m, bool ok, const UrmEnv &e) {
  if (m.stage == UST_P_LOWER_WRITE) {
    if (ok) m.wrote_lower = true;
    m.stage = UST_P_LOWER_READ;  // a fresh read confirms and finds the next lowering (bounded by lower_tries)
    return;
  }
  if (m.stage == UST_R3_WRITE) {
    if (!ok) {
      if (m.rec.apply_attempts < 255) m.rec.apply_attempts = (uint8_t) (m.rec.apply_attempts + 1);
      urm_seal(m);
      urm_hold_step(m, 0, e);
      return;
    }
    m.stage = UST_R3_CONFIRM;
  }
}

inline void urm_on_terminated(UrmMachine &m, bool any_changed, const UrmEnv &e) {
  if (m.stage != UST_TERMINATE) return;
  if (any_changed) m.terminated_any = true;
  if (m.durable_lost || !urm_profile_valid(e)) {
    m.stage = UST_FINAL_READ;
  } else if (m.mode == MODE_FULL) {
    m.stage = UST_R3_READ;
  } else {
    m.stage = UST_FINAL_READ;
  }
  m.stage_ms = e.now_ms;
}

// ---------------------------------------------------------------------------------------------------------------------
// Boot (contract 4.5) and the owner's actions (SV-002)
// ---------------------------------------------------------------------------------------------------------------------
inline void urm_boot(UrmMachine &m, uint8_t rec_load, const RecoveryRecordV2 &rec, bool obligation_open, const UrmEnv &e) {
  m.f4 = F4Run{};
  m.stage = UST_IDLE;
  m.durable_lost = false;
  m.commit_owed = false;
  m.commit_failed = false;
  m.resuming = false;
  m.live_valid = false;
  m.holds = 0;
  m.f4_asked = false;
  m.refires = 0;
  if (rec_load == RL_ABSENT) {
    m.rec = recovery_v2_clear_record(0, 0);
    if (obligation_open) urm_trigger(m, F4R_BOOT_OPEN_OBLIGATION, RR_BOOT_OPEN_OBLIGATION, e);
    return;
  }
  if (rec_load == RL_READ_ERROR || rec_load == RL_STORAGE_UNAVAILABLE) {  // the store cannot be read: DURABLE_LOST, no restore writes, the owner saves again
    m.durable_lost = true;
    RecoveryRecordV2 s{};
    s.magic = RECOVERY_V2_MAGIC;
    s.schema = RECOVERY_V2_SCHEMA;
    s.size = RECOVERY_V2_SIZE;
    s.state = RS_BLOCKED;
    s.reason = RR_BOOT_OPEN_OBLIGATION;
    s.result = RE_DURABLE_LOST;
    s.fault_code = R_URM_RESTORE_STEP_HELD;
    s.latched_ceiling_w = (uint16_t) effective_ceiling_w(e.ceiling_latched_w);
    m.rec = seal_recovery_v2(s);
    m.stage = UST_HOLD;
    m.stage_ms = e.now_ms;
    if (obligation_open) {
      f4_trigger(m.f4, F4R_BOOT_OPEN_OBLIGATION, e.now_ms);
      m.f4_asked = true;
    }
    return;
  }
  const bool bad = rec_load == RL_WRONG_SIZE || recovery_v2_defect(rec) != RV2_DEFECT_NONE;
  if (bad) {  // a defective record is a latch (fail closed): protect and hold
    RecoveryRecordV2 s{};
    s.magic = RECOVERY_V2_MAGIC;
    s.schema = RECOVERY_V2_SCHEMA;
    s.size = RECOVERY_V2_SIZE;
    s.state = RS_BLOCKED;
    s.reason = RR_BOOT_OPEN_OBLIGATION;
    s.result = RE_BLOCKED_MARKER_DIVERGENCE;
    s.fault_code = R_UNEXPLAINED_CHANGE;
    s.latched_ceiling_w = (uint16_t) effective_ceiling_w(e.ceiling_latched_w);
    m.rec = seal_recovery_v2(s);
    urm_mark_commit(m);
    f4_trigger(m.f4, F4R_BOOT_OPEN_OBLIGATION, e.now_ms);
    m.f4_asked = true;
    m.settle_hold = true;  // protect (F4) and hold: only the owner's RESTORE_PROFILE or ACCEPT moves a defective record on
    m.stage = UST_P_F4;
    m.stage_ms = e.now_ms;
    return;
  }
  m.rec = rec;
  if (rec.state == RS_CLEAR) {
    if (obligation_open) urm_trigger(m, F4R_BOOT_OPEN_OBLIGATION, RR_BOOT_OPEN_OBLIGATION, e);
    return;
  }
  // a non-CLEAR record: the latch holds and R1 is re-asserted (idempotent) before any other decision
  m.f4.episode_slots = (uint8_t) (rec.f4_slots & 0x3Fu);
  m.f4_reason = F4R_BOOT_OPEN_OBLIGATION;
  f4_trigger(m.f4, F4R_BOOT_OPEN_OBLIGATION, e.now_ms);
  m.f4_asked = true;
  m.stage_ms = e.now_ms;
  m.settle_hold = rec.state == RS_LATCHED_COMPLETE || rec.state == RS_BLOCKED;
  m.wrote_any = (rec.flags & kFlagApplyCommitted) != 0;
  if (rec.state == RS_PREEMPT_REQUIRED) {
    m.stage = UST_P_F4;
  } else if (rec.state == RS_APPLY_IN_PROGRESS) {
    m.stage = UST_P_F4;
    m.resuming = true;  // after R1 and R2: resume only in mode FULL and only if the live vector is between FROM and the profile
  } else {
    m.stage = UST_P_F4;  // LATCHED_COMPLETE or BLOCKED: protect again, then hold as recorded
  }
}

inline uint8_t urm_owner_restore(UrmMachine &m, const UrmEnv &e) {
  if (m.durable_lost) return URF_DURABLE_LOST;
  if (m.stage != UST_HOLD) return URF_NOT_TERMINAL;
  if (!urm_profile_valid(e)) return URF_NO_PROFILE;
  if (f4_pending(m.f4)) return URF_F4_PENDING;
  m.rec.state = RS_PREEMPT_REQUIRED;
  m.rec.result = RE_NONE;
  m.rec.reason = RR_OWNER_RESTORE;
  m.rec.fault_code = 0;
  m.rec.held_back_mask = 0;
  urm_seal(m);
  urm_mark_commit(m);
  m.r3_started = false;
  m.resuming = false;  // FW4-12: an owner restore starts from the record it just rewrote (RS_PREEMPT_REQUIRED): never from a resume flag a reboot left behind
  m.holds = 0;
  m.mismatch = 0;
  m.last_hold_reason = 0;
  m.stage = UST_R3_READ;
  m.stage_ms = e.now_ms;
  return URF_OK;
}

inline uint8_t urm_owner_reactivate(UrmMachine &m, const UrmEnv &e) {
  if (m.durable_lost) return URF_DURABLE_LOST;
  if (m.stage != UST_HOLD) return URF_NOT_TERMINAL;
  if (!e.ready) return URF_NOT_READY;
  if (f4_pending(m.f4)) return URF_F4_PENDING;
  urm_end_episode(m, m.rec.result, e);
  return URF_OK;
}

inline uint8_t urm_owner_accept(UrmMachine &m, const UrmEnv &e) {
  if (m.durable_lost) return URF_DURABLE_LOST;
  if (m.stage != UST_HOLD) return URF_NOT_TERMINAL;
  if (!e.attest) return URF_NO_ATTEST;
  if (f4_pending(m.f4)) return URF_F4_PENDING;
  urm_end_episode(m, RE_ACCEPTED_BY_OWNER, e);
  return URF_OK;
}

inline void urm_set_mode(UrmMachine &m, uint8_t mode) {
  if (mode == MODE_PROTECT_ONLY || mode == MODE_FULL) {
    m.mode = mode;
    // the owner switching to PROTECT_ONLY stops an AUTOMATIC restore (the owner's own RESTORE_PROFILE run goes on)
    if (mode == MODE_PROTECT_ONLY && m.stage >= UST_R3_READ && m.stage <= UST_R3_WAIT && m.rec.reason != RR_OWNER_RESTORE) {
      m.stage = UST_FINAL_READ;
      m.r3_started = false;
      m.final_fails = 0;
    }
  }
}

// The owner saved the profile again after a lost store: the durable store works, the latch clears.
inline void urm_durable_restored(UrmMachine &m, const UrmEnv &e) {
  if (!m.durable_lost) return;
  m.durable_lost = false;
  m.rec = recovery_v2_clear_record(m.rec.event_seq, m.rec.unexplained_changes);
  urm_mark_commit(m);
  f4_clear_latch(m.f4);
  m.stage = UST_IDLE;
  m.stage_ms = e.now_ms;
}

inline void urm_note_unexplained(UrmMachine &m) {
  if (m.rec.unexplained_changes < 65535) m.rec.unexplained_changes = (uint16_t) (m.rec.unexplained_changes + 1);
  urm_seal(m);
  urm_mark_commit(m);
}

}  // namespace ecco_r1
