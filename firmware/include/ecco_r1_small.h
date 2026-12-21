#pragma once

// ECCO R1: the small durable records (S-005 InhibitRecordV1, S-006 UrmSettingsV1, S-017 PlannedStopRecordV1), the START gate (closes the Start-button bypass and
// makes "Skip tonight" firmware-enforced), the baseline re-tick timing of a PLANNED stop, and the published text formats (FW-004/FW-083 slot lists, FW-024 held-back
// list, FW-081 start-inhibit tokens, FW-086 event line).
//
// PURE like the other R1 cores: no ESPHome, no storage, no clock (the callers pass the epoch and the uptime). Executable specification:
// registry/r1_small_model.py; registry/tests/test_r1_small.py drives this header and the model in lockstep through registry/tests/r1_small_harness.cpp.
//
// The three records are 16 bytes, little-endian, written field by field, and end in a 32-bit binding: the low 32 bits of FNV-1a-64 over a domain string and the
// first 12 stored bytes (contract 8.4). The contract names a "reserved" field for the inhibit record; with three 32-bit epochs and the 32-bit binding all 16 bytes
// are used, so it has none (a CONTRACT CHANGE REQUEST of no consequence, recorded in the WP1 handover).
//   InhibitRecordV1       0 skip_until u32, 4 hold_until u32, 8 cut_until u32 (UTC epochs, 0 = none), 12 binding
//   UrmSettingsV1         0 mode u8 (0 PROTECT_ONLY, 1 FULL), 1..11 reserved zero, 12 binding
//   PlannedStopRecordV1   0 state u8 (0 CLEAR, 1 OWED), 1 owed slot mask u8, 2 reason u8 (F4 reason TARGET_REACHED or WINDOW_END), 3 reserved, 4 not_before_epoch u32
//                         (0 = the clock was not trusted: the uptime bound applies), 8..11 reserved zero, 12 binding

#include <array>
#include <cstddef>
#include <cstdint>

#include "ecco_f4.h"
#include "ecco_r1_contract.h"
#include "ecco_safe_release.h"
#include "ecco_urm_plan.h"
#include "ecco_urm_records.h"

namespace ecco_r1 {

constexpr size_t SMALL_RECORD_SIZE = 16;
constexpr size_t SMALL_BOUND_BYTES = 12;
using SmallBytes = std::array<uint8_t, SMALL_RECORD_SIZE>;

constexpr char INHIBIT_BINDING_DOMAIN[] = "ECCO-INHIBIT-v1";
constexpr char URM_SETTINGS_BINDING_DOMAIN[] = "ECCO-URM-SETTINGS-v1";
constexpr char PLANNED_STOP_BINDING_DOMAIN[] = "ECCO-PLANNED-STOP-v1";

template<size_t N> constexpr uint32_t small_binding(const char (&domain)[N], const SmallBytes &b) {
  uint64_t h = fnv1a64_literal(FNV1A64_OFFSET_BASIS, domain);
  for (size_t i = 0; i < SMALL_BOUND_BYTES; i++) h = fnv1a64_step(h, b[i]);
  return (uint32_t) (h & 0xFFFFFFFFu);
}

enum SmallDefect : uint8_t { SM_NONE = 0, SM_BINDING = 1, SM_RESERVED = 2, SM_CODES = 3 };

// ---------------------------------------------------------------------------------------------------------------------
// InhibitRecordV1
// ---------------------------------------------------------------------------------------------------------------------
struct InhibitRecordV1 {
  uint32_t skip_until = 0;
  uint32_t hold_until = 0;
  uint32_t cut_until = 0;
  uint32_t binding = 0;
};
constexpr SmallBytes encode_inhibit(const InhibitRecordV1 &r) {
  SmallBytes b{};
  put_le(b, 0, r.skip_until, 4);
  put_le(b, 4, r.hold_until, 4);
  put_le(b, 8, r.cut_until, 4);
  put_le(b, 12, r.binding, 4);
  return b;
}
constexpr InhibitRecordV1 decode_inhibit(const SmallBytes &b) {
  InhibitRecordV1 r;
  r.skip_until = (uint32_t) get_le(b, 0, 4);
  r.hold_until = (uint32_t) get_le(b, 4, 4);
  r.cut_until = (uint32_t) get_le(b, 8, 4);
  r.binding = (uint32_t) get_le(b, 12, 4);
  return r;
}
constexpr InhibitRecordV1 seal_inhibit(InhibitRecordV1 r) {
  r.binding = small_binding(INHIBIT_BINDING_DOMAIN, encode_inhibit(r));
  return r;
}
constexpr uint8_t inhibit_defect(const InhibitRecordV1 &r) { return r.binding == small_binding(INHIBIT_BINDING_DOMAIN, encode_inhibit(r)) ? (uint8_t) SM_NONE : (uint8_t) SM_BINDING; }

// ---------------------------------------------------------------------------------------------------------------------
// UrmSettingsV1
// ---------------------------------------------------------------------------------------------------------------------
struct UrmSettingsV1 {
  uint8_t mode = MODE_PROTECT_ONLY;
  uint8_t reserved[11] = {0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0};
  uint32_t binding = 0;
};
constexpr SmallBytes encode_settings(const UrmSettingsV1 &r) {
  SmallBytes b{};
  put_le(b, 0, r.mode, 1);
  for (size_t i = 0; i < 11; i++) put_le(b, 1 + i, r.reserved[i], 1);
  put_le(b, 12, r.binding, 4);
  return b;
}
constexpr UrmSettingsV1 decode_settings(const SmallBytes &b) {
  UrmSettingsV1 r;
  r.mode = (uint8_t) get_le(b, 0, 1);
  for (size_t i = 0; i < 11; i++) r.reserved[i] = (uint8_t) get_le(b, 1 + i, 1);
  r.binding = (uint32_t) get_le(b, 12, 4);
  return r;
}
constexpr UrmSettingsV1 seal_settings(UrmSettingsV1 r) {
  r.binding = small_binding(URM_SETTINGS_BINDING_DOMAIN, encode_settings(r));
  return r;
}
constexpr uint8_t settings_defect(const UrmSettingsV1 &r) {
  if (r.binding != small_binding(URM_SETTINGS_BINDING_DOMAIN, encode_settings(r))) return SM_BINDING;
  for (size_t i = 0; i < 11; i++) {
    if (r.reserved[i] != 0) return SM_RESERVED;
  }
  return r.mode > MODE_FULL ? (uint8_t) SM_CODES : (uint8_t) SM_NONE;
}
// The mode the machine runs in: a missing, unreadable or defective settings record is PROTECT_ONLY (the first-release default, never FULL by accident).
constexpr uint8_t settings_mode_from(uint8_t load, const UrmSettingsV1 &r) {
  return (load == RL_OK && settings_defect(r) == SM_NONE && r.mode == MODE_FULL) ? (uint8_t) MODE_FULL : (uint8_t) MODE_PROTECT_ONLY;
}

// ---------------------------------------------------------------------------------------------------------------------
// PlannedStopRecordV1
// ---------------------------------------------------------------------------------------------------------------------
enum PlannedStopState : uint8_t { PSS_CLEAR = 0, PSS_OWED = 1 };
struct PlannedStopRecordV1 {
  uint8_t state = PSS_CLEAR;
  uint8_t owed_mask = 0;
  uint8_t reason = F4R_NONE;
  uint8_t reserved0 = 0;
  uint32_t not_before_epoch = 0;
  uint32_t reserved1 = 0;
  uint32_t binding = 0;
};
constexpr SmallBytes encode_planned(const PlannedStopRecordV1 &r) {
  SmallBytes b{};
  put_le(b, 0, r.state, 1);
  put_le(b, 1, r.owed_mask, 1);
  put_le(b, 2, r.reason, 1);
  put_le(b, 3, r.reserved0, 1);
  put_le(b, 4, r.not_before_epoch, 4);
  put_le(b, 8, r.reserved1, 4);
  put_le(b, 12, r.binding, 4);
  return b;
}
constexpr PlannedStopRecordV1 decode_planned(const SmallBytes &b) {
  PlannedStopRecordV1 r;
  r.state = (uint8_t) get_le(b, 0, 1);
  r.owed_mask = (uint8_t) get_le(b, 1, 1);
  r.reason = (uint8_t) get_le(b, 2, 1);
  r.reserved0 = (uint8_t) get_le(b, 3, 1);
  r.not_before_epoch = (uint32_t) get_le(b, 4, 4);
  r.reserved1 = (uint32_t) get_le(b, 8, 4);
  r.binding = (uint32_t) get_le(b, 12, 4);
  return r;
}
constexpr PlannedStopRecordV1 seal_planned(PlannedStopRecordV1 r) {
  r.binding = small_binding(PLANNED_STOP_BINDING_DOMAIN, encode_planned(r));
  return r;
}
constexpr uint8_t planned_defect(const PlannedStopRecordV1 &r) {
  if (r.binding != small_binding(PLANNED_STOP_BINDING_DOMAIN, encode_planned(r))) return SM_BINDING;
  if (r.reserved0 != 0 || r.reserved1 != 0) return SM_RESERVED;
  if (r.state == PSS_CLEAR) return (r.owed_mask == 0 && r.reason == F4R_NONE && r.not_before_epoch == 0) ? (uint8_t) SM_NONE : (uint8_t) SM_CODES;
  if (r.state != PSS_OWED) return SM_CODES;
  if (r.owed_mask == 0 || (r.owed_mask & ~0x3Fu) != 0 || !f4_reason_planned(r.reason)) return SM_CODES;
  return SM_NONE;
}
// The record of a PLANNED stop: only the cleared slots the saved profile ticks are owed (planned_owed_mask); nothing owed is a CLEAR record. The not-before time is
// the slot end + 300 s when the clock is trusted and the slot end is known, else 0 (the uptime bound applies).
constexpr PlannedStopRecordV1 planned_stop_make(uint8_t cleared_mask, uint8_t profile_grid_mask, uint8_t reason, bool clock_trusted, uint32_t slot_end_epoch) {
  PlannedStopRecordV1 r;
  const uint8_t owed = planned_owed_mask(cleared_mask, profile_grid_mask);
  if (owed != 0 && f4_reason_planned(reason)) {
    r.state = PSS_OWED;
    r.owed_mask = owed;
    r.reason = reason;
    r.not_before_epoch = (clock_trusted && slot_end_epoch != 0) ? (uint32_t) (slot_end_epoch + kBaselineTickMarginS) : 0u;
  }
  return seal_planned(r);
}
// Owed baseline re-tick: due when the clock is trusted and now is at or after the recorded not-before time; with an untrusted clock (or a record that has none) it
// is due only after 30 minutes of uptime since the stop. Overdue (the alert of FW-084): 30 minutes after the slot end, or 30 minutes of uptime with no clock.
constexpr bool baseline_due(const PlannedStopRecordV1 &r, bool clock_trusted, uint32_t now_epoch, uint32_t owed_uptime_s) {
  if (r.state != PSS_OWED) return false;
  if (r.not_before_epoch != 0 && clock_trusted) return now_epoch >= r.not_before_epoch;
  return owed_uptime_s >= kBaselineOverdueS;
}
constexpr bool baseline_overdue(const PlannedStopRecordV1 &r, bool clock_trusted, uint32_t now_epoch, uint32_t owed_uptime_s) {
  if (r.state != PSS_OWED) return false;
  if (r.not_before_epoch != 0 && clock_trusted) return (uint64_t) now_epoch >= (uint64_t) r.not_before_epoch + (kBaselineOverdueS - kBaselineTickMarginS);
  return owed_uptime_s >= kBaselineOverdueS;
}

// ---------------------------------------------------------------------------------------------------------------------
// LeaseRecordV2 (S-004): 32 bytes, the persisted extras of a lease (architecture 8.3, A4 O7): the latched import ceiling (N1, L2), the forced-decrease budget used, the staged floor and
// maximum, the lease bound, the adjusted-register mask and the planned-stop-owed mask. A SIDECAR of the lease engine's own 16-byte record (which is NOT replaced): written by the firmware
// glue from the lease engine's globals, loaded at boot to restore the latched ceiling the legacy boot would reset to 11,000 W.
//   0 state u8 (0 CLEAR, 1 ACTIVE), 1 kind u8 (0 none, 1 GENTLE, 2 FREE_POWER, 3 DUMP), 2 adjusted_mask u8 (bit 0: register 230 was adjusted), 3 planned_owed_mask u8,
//   4 original_a u16 (O, register 230 as read at START), 6 staged_floor_a u16, 8 staged_max_a u16, 10 forced_used u8, 11 changes_used u8, 12 latched_ceiling_w u32 (0 = none),
//   16 bound_s u32 (the uptime bound of the lease), 20 end_epoch u32, 24 start_epoch u32, 28 binding u32 (the low 32 bits of FNV-1a-64 over the domain and bytes 0..27)
// ---------------------------------------------------------------------------------------------------------------------
constexpr size_t LEASE_V2_SIZE = 32;
constexpr size_t LEASE_V2_BOUND_BYTES = 28;
using LeaseBytes = std::array<uint8_t, LEASE_V2_SIZE>;
constexpr char LEASE_V2_BINDING_DOMAIN[] = "ECCO-LEASE-v2";
enum LeaseV2State : uint8_t { LV2_CLEAR = 0, LV2_ACTIVE = 1 };
enum LeaseV2Kind : uint8_t { LVK_NONE = 0, LVK_GENTLE = 1, LVK_FREE_POWER = 2, LVK_DUMP = 3 };
constexpr uint32_t kLeaseCeilingMinW = 3000;   // the Gentle plan's own ceiling is accepted only within [3000, live cap] W (0 = none)
constexpr uint32_t kLeaseCeilingMaxW = 19000;  // the compile-time hard ENVELOPE (= ecco_r1::kImportCeilingMaxW; NOT the limit in force): a RECORD may hold any latch up to it, the live cap of the supply limit bounds what is used
static_assert(kLeaseCeilingMaxW == (uint32_t) kImportCeilingMaxW && kLeaseCeilingMinW == (uint32_t) kImportCeilingFloorW, "the sidecar bounds are the envelope and the plan minimum of the contract header");

struct LeaseRecordV2 {
  uint8_t state = LV2_CLEAR;
  uint8_t kind = LVK_NONE;
  uint8_t adjusted_mask = 0;
  uint8_t planned_owed_mask = 0;
  uint16_t original_a = 0;
  uint16_t staged_floor_a = 0;
  uint16_t staged_max_a = 0;
  uint8_t forced_used = 0;
  uint8_t changes_used = 0;
  uint32_t latched_ceiling_w = 0;
  uint32_t bound_s = 0;
  uint32_t end_epoch = 0;
  uint32_t start_epoch = 0;
  uint32_t binding = 0;
};
constexpr LeaseBytes encode_lease(const LeaseRecordV2 &r) {
  LeaseBytes b{};
  put_le(b, 0, r.state, 1);
  put_le(b, 1, r.kind, 1);
  put_le(b, 2, r.adjusted_mask, 1);
  put_le(b, 3, r.planned_owed_mask, 1);
  put_le(b, 4, r.original_a, 2);
  put_le(b, 6, r.staged_floor_a, 2);
  put_le(b, 8, r.staged_max_a, 2);
  put_le(b, 10, r.forced_used, 1);
  put_le(b, 11, r.changes_used, 1);
  put_le(b, 12, r.latched_ceiling_w, 4);
  put_le(b, 16, r.bound_s, 4);
  put_le(b, 20, r.end_epoch, 4);
  put_le(b, 24, r.start_epoch, 4);
  put_le(b, 28, r.binding, 4);
  return b;
}
constexpr LeaseRecordV2 decode_lease(const LeaseBytes &b) {
  LeaseRecordV2 r;
  r.state = (uint8_t) get_le(b, 0, 1);
  r.kind = (uint8_t) get_le(b, 1, 1);
  r.adjusted_mask = (uint8_t) get_le(b, 2, 1);
  r.planned_owed_mask = (uint8_t) get_le(b, 3, 1);
  r.original_a = (uint16_t) get_le(b, 4, 2);
  r.staged_floor_a = (uint16_t) get_le(b, 6, 2);
  r.staged_max_a = (uint16_t) get_le(b, 8, 2);
  r.forced_used = (uint8_t) get_le(b, 10, 1);
  r.changes_used = (uint8_t) get_le(b, 11, 1);
  r.latched_ceiling_w = (uint32_t) get_le(b, 12, 4);
  r.bound_s = (uint32_t) get_le(b, 16, 4);
  r.end_epoch = (uint32_t) get_le(b, 20, 4);
  r.start_epoch = (uint32_t) get_le(b, 24, 4);
  r.binding = (uint32_t) get_le(b, 28, 4);
  return r;
}
constexpr uint32_t lease_binding(const LeaseBytes &b) {
  uint64_t h = fnv1a64_literal(FNV1A64_OFFSET_BASIS, LEASE_V2_BINDING_DOMAIN);
  for (size_t i = 0; i < LEASE_V2_BOUND_BYTES; i++) h = fnv1a64_step(h, b[i]);
  return (uint32_t) (h & 0xFFFFFFFFull);
}
constexpr LeaseRecordV2 seal_lease(LeaseRecordV2 r) {
  r.binding = lease_binding(encode_lease(r));
  return r;
}
// A CLEAR record is all zero but its binding; an ACTIVE record has a known kind, only register 230 may be adjusted, and the latched ceiling is 0 (none) or within [3000 W, the hard envelope].
// The envelope is a property of the RECORD, not of the live setting: a lease latched under a raised supply limit stays readable after the setting was reduced and the dongle rebooted (it is not a
// defect). The live cap is applied when the value is USED: lease_restore_ceiling() below and r1_lease_want() in ecco_r1_runtime.h.
constexpr uint8_t lease_defect(const LeaseRecordV2 &r) {
  if (r.binding != lease_binding(encode_lease(r))) return SM_BINDING;
  if (r.state == LV2_CLEAR) {
    return (r.kind == 0 && r.adjusted_mask == 0 && r.planned_owed_mask == 0 && r.original_a == 0 && r.staged_floor_a == 0 && r.staged_max_a == 0 && r.forced_used == 0 &&
            r.changes_used == 0 && r.latched_ceiling_w == 0 && r.bound_s == 0 && r.end_epoch == 0 && r.start_epoch == 0)
               ? (uint8_t) SM_NONE
               : (uint8_t) SM_CODES;
  }
  if (r.state != LV2_ACTIVE) return SM_CODES;
  if (r.kind < LVK_GENTLE || r.kind > LVK_DUMP || (r.adjusted_mask & ~1u) != 0 || (r.planned_owed_mask & ~0x3Fu) != 0) return SM_CODES;
  if (r.latched_ceiling_w != 0 && (r.latched_ceiling_w < kLeaseCeilingMinW || r.latched_ceiling_w > kLeaseCeilingMaxW)) return SM_CODES;
  return SM_NONE;
}
// The latched ceiling to put back at boot: only from a readable, undamaged, ACTIVE Gentle record of the SAME lease (the original current equals the lease engine's own) while the lease engine
// reports its lease open. 0 = nothing to restore (the lease engine's default stands). Never above the LIVE CAP (cap_w, the import cap of the stored supply limit; default = the factory 63 A cap of
// 11,000 W, the glue always passes the live one) and so never above the hard envelope (the defect check bounds the record to it): a stored latch above the cap is brought DOWN to the cap, not dropped.
constexpr uint32_t lease_restore_ceiling(uint8_t load, const LeaseRecordV2 &r, bool lease_open, uint16_t original_a, uint32_t cap_w = (uint32_t) kImportCeilingDefaultW) {
  if (load != RL_OK || !lease_open || lease_defect(r) != SM_NONE || r.state != LV2_ACTIVE || r.kind != LVK_GENTLE || r.original_a != original_a || r.latched_ceiling_w == 0) return 0;
  const uint32_t cap = (uint32_t) bounded_cap_w((int32_t) cap_w);
  return r.latched_ceiling_w < cap ? r.latched_ceiling_w : cap;  // lease_defect() has bounded the record to [3000, envelope] W; the live cap bounds what is used
}

// ---------------------------------------------------------------------------------------------------------------------
// RecoveryRingV2 (S-003): the last 8 episodes, 8 entries of 16 bytes, newest first, written when an episode ends so that a cleared and repeated failure leaves a trace
//   per entry: 0 event_seq u32, 4 epoch u32 (0 = the clock was not trusted), 8 reason u8, 9 result u8, 10 state u8, 11 f4_slots u8, 12 held_back_low u16, 14 check u16 (the low 16 bits of
//   FNV-1a-64 over the domain and the first 14 bytes of the entry). An empty slot is all zero. An entry whose check fails is read as empty (one damaged entry never hides the others).
// ---------------------------------------------------------------------------------------------------------------------
constexpr size_t RING_ENTRIES = 8;
constexpr size_t RING_ENTRY_SIZE = 16;
constexpr size_t RING_SIZE = RING_ENTRIES * RING_ENTRY_SIZE;
using RingBytes = std::array<uint8_t, RING_SIZE>;
constexpr char RING_ENTRY_DOMAIN[] = "ECCO-RING-v2";
struct RingEntryRec {
  uint32_t event_seq = 0;
  uint32_t epoch = 0;
  uint8_t reason = 0;
  uint8_t result = 0;
  uint8_t state = 0;
  uint8_t f4_slots = 0;
  uint16_t held_back_low = 0;
  uint16_t check = 0;
};
struct RecoveryRingV2 {
  RingEntryRec e[RING_ENTRIES];
};
constexpr uint16_t ring_check(const RingBytes &b, size_t off) {
  uint64_t h = fnv1a64_literal(FNV1A64_OFFSET_BASIS, RING_ENTRY_DOMAIN);
  for (size_t i = 0; i < 14; i++) h = fnv1a64_step(h, b[off + i]);
  return (uint16_t) (h & 0xFFFFull);
}
constexpr RingBytes encode_ring(const RecoveryRingV2 &r) {
  RingBytes b{};
  for (size_t i = 0; i < RING_ENTRIES; i++) {
    const size_t o = i * RING_ENTRY_SIZE;
    put_le(b, o + 0, r.e[i].event_seq, 4);
    put_le(b, o + 4, r.e[i].epoch, 4);
    put_le(b, o + 8, r.e[i].reason, 1);
    put_le(b, o + 9, r.e[i].result, 1);
    put_le(b, o + 10, r.e[i].state, 1);
    put_le(b, o + 11, r.e[i].f4_slots, 1);
    put_le(b, o + 12, r.e[i].held_back_low, 2);
    put_le(b, o + 14, r.e[i].check, 2);
  }
  return b;
}
constexpr RecoveryRingV2 decode_ring(const RingBytes &b) {
  RecoveryRingV2 r;
  for (size_t i = 0; i < RING_ENTRIES; i++) {
    const size_t o = i * RING_ENTRY_SIZE;
    RingEntryRec e;
    e.event_seq = (uint32_t) get_le(b, o + 0, 4);
    e.epoch = (uint32_t) get_le(b, o + 4, 4);
    e.reason = (uint8_t) get_le(b, o + 8, 1);
    e.result = (uint8_t) get_le(b, o + 9, 1);
    e.state = (uint8_t) get_le(b, o + 10, 1);
    e.f4_slots = (uint8_t) get_le(b, o + 11, 1);
    e.held_back_low = (uint16_t) get_le(b, o + 12, 2);
    e.check = (uint16_t) get_le(b, o + 14, 2);
    if (e.event_seq != 0 && e.check == ring_check(b, o)) r.e[i] = e;  // a damaged or empty entry is empty
  }
  return r;
}
// The newest episode goes in front; the oldest falls off the end. The pushed entry is sealed here.
constexpr RecoveryRingV2 ring_push(RecoveryRingV2 r, RingEntryRec e) {
  RecoveryRingV2 n;
  e.check = 0;
  RecoveryRingV2 probe;
  probe.e[0] = e;
  e.check = ring_check(encode_ring(probe), 0);
  n.e[0] = e;
  for (size_t i = 1; i < RING_ENTRIES; i++) n.e[i] = r.e[i - 1];
  return n;
}

// ---------------------------------------------------------------------------------------------------------------------
// The inhibits and the START gate
// ---------------------------------------------------------------------------------------------------------------------
constexpr uint32_t kInhibitFailClosedS = 600;  // an unreadable or expired inhibit still holds for 10 minutes after Home Assistant contact is lost

// One inhibit kind (skip, hold or cut) is ACTIVE when: the record is unreadable or the clock is untrusted (it cannot be judged: active unless HA has been lost for 10
// minutes or more); its time is in the future; or it has expired but HA contact was lost less than 10 minutes ago. until = 0 is never active.
constexpr bool inhibit_active(uint32_t until, bool readable, bool clock_trusted, uint32_t now_epoch, bool ha_lost, uint32_t ha_lost_s) {
  const bool within_window = !ha_lost || ha_lost_s < kInhibitFailClosedS;
  if (!readable) return within_window;
  if (until == 0) return false;
  if (!clock_trusted) return within_window;
  if (until > now_epoch) return true;
  return ha_lost && ha_lost_s < kInhibitFailClosedS;
}

enum StartToken : uint16_t {
  ST_RECOVERY_LATCH = 1u << 0,
  ST_SKIP_TONIGHT = 1u << 1,
  ST_HOLD_BATTERY = 1u << 2,
  ST_PREPARE_POWER_CUT = 1u << 3,
  ST_PROFILE_NOT_VALID = 1u << 4,
  ST_PROFILE_MISMATCH = 1u << 5,
  ST_SUPERVISION_NOT_STABLE = 1u << 6,
  ST_CT_UNTRUSTED = 1u << 7,
  ST_OTHER_LEASE = 1u << 8,
  ST_DEADMAN_SUSPECT = 1u << 9,
};

struct StartIn {
  bool latch = false;             // the recovery latch or a running F4 (urm_latch)
  bool other_lease = false;       // another lease's owed record, or an owed planned stop
  bool skip_active = false;       // inhibit_active() of the three kinds
  bool hold_active = false;
  bool cut_active = false;
  bool profile_valid = false;     // profile V2 VALID
  bool live_match = false;        // the fresh live compare reads MATCH over E1 and CTX (SC-5)
  uint8_t supervision = SUP_STARTUP;
  bool supervision_stable = false;
  bool ct_trusted = false;        // ct_fresh_for_raise
  uint16_t safe_start_a = 0;      // i_safe of the start gate (0 = the gate allows no start current)
};

struct StartOut {
  uint16_t tokens = 0;            // every active START inhibit (FW-081)
  uint8_t reason = kReasonNone;   // the one refusal reason, first by priority; kReasonNone = the START may go on to the gate
};

constexpr StartOut start_decide(const StartIn &s) {
  StartOut o;
  uint16_t t = 0;
  if (s.latch) t |= ST_RECOVERY_LATCH;
  if (s.skip_active) t |= ST_SKIP_TONIGHT;
  if (s.hold_active) t |= ST_HOLD_BATTERY;
  if (s.cut_active) t |= ST_PREPARE_POWER_CUT;
  if (!s.profile_valid) t |= ST_PROFILE_NOT_VALID;
  else if (!s.live_match) t |= ST_PROFILE_MISMATCH;
  if (s.supervision == SUP_SUSPECT) t |= ST_DEADMAN_SUSPECT;
  else if (s.supervision != SUP_SUPERVISED || !s.supervision_stable) t |= ST_SUPERVISION_NOT_STABLE;
  if (!s.ct_trusted) t |= ST_CT_UNTRUSTED;
  if (s.other_lease) t |= ST_OTHER_LEASE;
  o.tokens = t;
  if (t & ST_RECOVERY_LATCH) o.reason = R_START_RECOVERY_REQUIRED;
  else if (t & ST_OTHER_LEASE) o.reason = R_START_OTHER_LATCH;
  else if (t & ST_SKIP_TONIGHT) o.reason = R_START_SKIP_TONIGHT;
  else if (t & (ST_HOLD_BATTERY | ST_PREPARE_POWER_CUT)) o.reason = R_START_OVERRIDE_ACTIVE;
  else if (t & ST_PROFILE_NOT_VALID) o.reason = R_START_PROFILE_NOT_VALID;
  else if (t & ST_PROFILE_MISMATCH) o.reason = R_START_PROFILE_MISMATCH;
  else if (t & (ST_SUPERVISION_NOT_STABLE | ST_DEADMAN_SUSPECT)) o.reason = R_START_SUPERVISION_NOT_STABLE;
  else if (t & ST_CT_UNTRUSTED) o.reason = R_START_CT_UNTRUSTED;
  else if (s.safe_start_a == 0) o.reason = R_START_NO_HEADROOM;
  return o;
}

// ---------------------------------------------------------------------------------------------------------------------
// Published text (all plain ASCII, bounded; every formatter writes at most cap - 1 characters plus the NUL and returns the length)
// ---------------------------------------------------------------------------------------------------------------------
struct TextOut {
  char *p;
  size_t cap;
  size_t n;
  TextOut(char *buf, size_t capacity) : p(buf), cap(capacity), n(0) {
    if (cap > 0) p[0] = '\0';
  }
  // an item that does not fit whole is not added
  bool add(const char *s) {
    size_t len = 0;
    while (s[len] != '\0') len++;
    if (n + len + 1 > cap) return false;
    for (size_t i = 0; i < len; i++) p[n + i] = s[i];
    n += len;
    p[n] = '\0';
    return true;
  }
  bool add_uint(uint32_t v) {
    char tmp[11];
    size_t k = 0;
    if (v == 0) tmp[k++] = '0';
    while (v > 0) {
      tmp[k++] = (char) ('0' + (v % 10));
      v /= 10;
    }
    if (n + k + 1 > cap) return false;
    for (size_t i = 0; i < k; i++) p[n + i] = tmp[k - 1 - i];
    n += k;
    p[n] = '\0';
    return true;
  }
};

// FW-004 / FW-083: NONE or the slot numbers of a mask, comma separated.
inline size_t slots_text(uint8_t mask, char *buf, size_t cap) {
  TextOut t(buf, cap);
  bool any = false;
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if (((mask >> i) & 1u) != 0) {
      if (any) t.add(",");
      t.add_uint((uint32_t) (i + 1));
      any = true;
    }
  }
  if (!any) t.add("NONE");
  return t.n;
}

// FW-081: the active START inhibit tokens, NONE when there are none.
inline size_t start_tokens_text(uint16_t tokens, char *buf, size_t cap) {
  TextOut t(buf, cap);
  static const char *const names[10] = {"RECOVERY_LATCH", "SKIP_TONIGHT", "HOLD_BATTERY", "PREPARE_POWER_CUT", "PROFILE_NOT_VALID", "PROFILE_MISMATCH",
                                        "SUPERVISION_NOT_STABLE", "CT_UNTRUSTED", "OTHER_LEASE", "DEADMAN_SUSPECT"};
  bool any = false;
  for (uint8_t i = 0; i < 10; i++) {
    if (((tokens >> i) & 1u) != 0) {
      if (any) t.add(",");
      t.add(names[i]);
      any = true;
    }
  }
  if (!any) t.add("NONE");
  return t.n;
}

// The short name of a hold or fault reason code in the held-back list (the contract's example: r230:NO_HEADROOM;s1src:CT_UNTRUSTED).
inline const char *hold_reason_short(uint8_t code) {
  switch (code) {
    case R_RAISE_NO_HEADROOM: return "NO_HEADROOM";
    case R_RAISE_CT_UNTRUSTED: return "CT_UNTRUSTED";
    case R_F4_LATCHED: return "F4_LATCHED";
    case R_F4_UNCONFIRMED: return "F4_UNCONFIRMED";
    case kReasonForeign: return "FOREIGN";
    case R_BASELINE_TICK_HELD: return "TICK_HELD";
    case R_URM_RESTORE_STEP_HELD: return "STEP_HELD";
    case R_URM_VERIFY_FAILED: return "VERIFY_FAILED";
    case R_UNEXPLAINED_CHANGE: return "UNEXPLAINED";
    case R_START_PROFILE_NOT_VALID: return "NO_PROFILE";
    case R_URM_PROTECT_ONLY_HOLD: return "PROTECT_ONLY";
    default: return "HELD";
  }
}

// One "name:reason" item of the held-back list (the separator goes first when an item precedes); an item that does not fit whole is left out.
inline bool held_item(TextOut &t, bool &any, const char *prefix, uint32_t num, const char *suffix, const char *why) {
  char tmp[48];
  TextOut u(tmp, sizeof(tmp));
  u.add(prefix);
  if (num != 0) u.add_uint(num);
  u.add(suffix);
  u.add(":");
  u.add(why);
  const size_t save = t.n;
  if (any && !t.add(";")) return false;
  if (!t.add(tmp)) {
    t.n = save;
    t.p[t.n] = '\0';
    return false;
  }
  any = true;
  return true;
}

// FW-024: NONE or register:reason pairs joined by ';' (at most 199 characters).
inline size_t held_back_text(uint32_t mask, uint8_t fault_code, char *buf, size_t cap) {
  TextOut t(buf, cap > 200 ? 200 : cap);
  const char *why = hold_reason_short(fault_code);
  bool any = false;
  if ((mask & 1u) != 0) held_item(t, any, "r230", 0, "", why);
  if ((mask & 2u) != 0) held_item(t, any, "r244", 0, "", why);
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if ((mask & held_bit_source(i)) != 0) held_item(t, any, "s", (uint32_t) (i + 1), "src", why);
  }
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if ((mask & held_bit_power(i)) != 0) held_item(t, any, "s", (uint32_t) (i + 1), "pwr", why);
  }
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if ((mask & held_bit_target(i)) != 0) held_item(t, any, "s", (uint32_t) (i + 1), "tgt", why);
  }
  if (!any) t.add("NONE");
  return t.n;
}

// FW-086: EV/1;seq=<n>;up=<uptime s>;k=<KIND>;r=<reason>;x=<result>;d=<detail>, at most 200 characters (the detail is cut, never the fixed head).
inline size_t event_line(uint32_t seq, uint32_t up_s, const char *kind, const char *reason, const char *result, const char *detail, char *buf, size_t cap) {
  TextOut t(buf, cap > 200 ? 200 : cap);
  t.add("EV/1;seq=");
  t.add_uint(seq);
  t.add(";up=");
  t.add_uint(up_s);
  t.add(";k=");
  t.add(kind);
  t.add(";r=");
  t.add(reason);
  t.add(";x=");
  t.add(result);
  t.add(";d=");
  size_t len = 0;
  while (detail[len] != '\0') len++;
  const size_t room = t.cap > t.n + 1 ? t.cap - t.n - 1 : 0;
  const size_t take = len < room ? len : room;
  for (size_t i = 0; i < take; i++) t.p[t.n + i] = detail[i];
  t.n += take;
  if (t.cap > 0) t.p[t.n] = '\0';
  return t.n;
}

static_assert(SMALL_RECORD_SIZE == 16 && SMALL_BOUND_BYTES == 12, "the small records are 16 bytes with a 12 byte bound area");
static_assert(kInhibitFailClosedS == 600, "fail closed for 10 minutes after Home Assistant contact is lost");

}  // namespace ecco_r1
