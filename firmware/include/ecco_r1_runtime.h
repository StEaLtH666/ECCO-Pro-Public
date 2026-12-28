#pragma once

// ECCO R1 RUNTIME: the integration layer that binds the pure cores (F4, URM, the safe-release gate, CT trust, the small records) into ONE object the firmware
// drives (contract FW-001..FW-097, SV-001..SV-003; architecture 4.1..4.7 and 6).
//
// PURE like the cores: no ESPHome, no Modbus, no durable storage, no clock of its own. The firmware glue (the interval and script in the firmware YAML) does only
// five things, all through this header:
//   1. r1_ct_sample() / r1_heartbeat() / r1_modbus_ok() / r1_legacy_modbus_ok() / r1_note_write() / r1_note_raise()   report what happened;
//   2. fills R1Facts with the current facts and calls r1_tick() once per second;
//   3. calls r1_next_io(): the ONE next bus or storage operation (a read, a single-word write, a durable commit, "terminate in place") and performs it;
//   4. reports the result with r1_io_result() (or r1_terminated());
//   5. calls r1_publish() and publishes the changed values of R1Pub through the dedup helpers at the end of this file.
// Every decision is made here or in the cores: when F4 starts, what the protection data trust forces, what the dead-man does, what the owner's actions do.
//
// One operation is in flight at a time (rt.inflight). F4 and the URM go first; the small records (planned stop, inhibit, mode), the protective step-down of
// 230 and the idle watch read use the bus only when the URM has nothing to do and the bus is free.
//
// Deterministic: every function depends only on its arguments and the object, so registry/tests/r1_runtime_harness.cpp can drive it step by step.

#include <cmath>
#include <cstddef>
#include <cstdint>
#include <string>

#include "ecco_f4.h"
#include "ecco_r1_contract.h"
#include "ecco_r1_small.h"
#include "ecco_safe_release.h"
#include "ecco_urm.h"
#include "ecco_urm_plan.h"
#include "ecco_urm_records.h"

namespace ecco_r1 {

constexpr int32_t kUnknownNum = (int32_t) 0x80000000;  // a numeric entity that is unknown (the glue publishes NaN)
// The URM full read is TWO reads of shapes the firmware already uses on this inverter: A = 230..232 (the grid-charge current and the enable bit) and
// B = 241..293 (the fallback profile review's read; it holds 243, 244, 248, the six times, powers, targets and source words).
constexpr uint16_t kRegFullAFirst = 230;
constexpr uint16_t kRegFullACount = 3;
constexpr uint16_t kRegFullBFirst = 241;
constexpr uint16_t kRegFullBCount = 53;
constexpr uint16_t kF4ReadCount = 6;                   // registers 274..279
constexpr uint32_t kIdleWatchPeriodS = 60;             // the foreign-write watch read, when enabled and nothing else uses the bus
constexpr uint32_t kLinkOkWindowS = 30;                // FW-075: a Modbus answer within this window
constexpr uint32_t kInflightTimeoutMs = 8000;          // a result that never arrives is a failed operation
constexpr uint32_t kStepDownGapMs = 2000;              // between two step-down operations
constexpr uint8_t kStepDownTries = 6;                  // per onset
constexpr uint32_t kSmallRetryMs = 15000;              // F-04: a failed small-record commit is asked again after this long (like the 128-byte recovery record), never at once
constexpr uint32_t kWatchYieldBreachS = 90;            // WS-03 / F-10: a watch breach that lasts this long calls F4: under an ACTIVE Gentle lease the lease's own governor owns register 230 (it did not cure the breach), and when the step-down cannot be made (a busy bus, an inverter that ignores the writes) nothing else would
constexpr uint32_t kWaitStaleMs = 20000;               // F-06: a Modbus request whose terminal never came stops blocking the pump's reply binding after this long
constexpr uint32_t kBusyHoldMs = 120000;               // a gate refusal is logged at most once per this interval
constexpr uint32_t kRebootLossMs = 900000;             // contract 4.5: the quiescent reboot supervisor acts only after this long without an API client
constexpr uint32_t kRebootRecheckMs = 5000;            // ... and only when quiescence holds again after this re-check
constexpr uint32_t kEndKeepWindowMs = 600000;          // END AND KEEP GRID STOPPED: F4 must be VERIFIED within this time, and the neutral register 230 step may pass the latch for this long
constexpr size_t kTextCap = 201;                       // 200 characters plus NUL
constexpr uint32_t kBatteryFreshMs = 20000;            // FW4-02: the battery output power reading that a step which starts or resumes grid charging counts must be at most this old (the same bound as the newest CT sample: both come from one telemetry frame)
constexpr uint8_t kBattRing = 32;                       // FW5-07: the battery discharge samples kept for the 30 s mean (one per tick: 32 s of history)
constexpr uint8_t kEditorSourceOutside = 125;          // FW6-04: the editor's own refusal reason for a staged Generator source (Generator, or Grid + Generator) that would INTRODUCE bit 1 into the source word: outside the saved profile's domain (source word 0 or 1)
constexpr uint8_t kEditorModeOutside = 126;            // FW5-03: the editor's own refusal reason for a staged mode (General, Backup, Charge) that is outside the saved profile's domain (the profile requires mode bits 0), on a slot that does not run
constexpr uint8_t kEditorModeChange = 127;             // FW4-11: the editor's own refusal reason (not a contract reason code, below 128 so that bit 7 of rt.editor_reason can mean 'a step of the write order'): a mode change on a live slot

// The durable tags the firmware glue commits and loads (S-002, S-005, S-006, S-017). The preference key is ESPHome's FNV-1 32 of the string (ecco_durable::key_for); the keys
// are pinned in registry/fallback_profile_v2.py and collide with no existing tag. The profile V2 tag is declared with the Review and Save sidecar (D4j); the other three R1 tags
// (its witness, the recovery ring, the lease V2) are declared with the wiring that uses them.
constexpr char kTagProfileV2[] = "ecco_fallback_profile_v2";
constexpr char kTagRecoveryV2[] = "ecco_failback_state_v2";
constexpr char kTagInhibitV1[] = "ecco_inhibit_v1";
constexpr char kTagUrmSettingsV1[] = "ecco_urm_settings_v1";
constexpr char kTagPlannedStopV1[] = "ecco_planned_stop_v1";
constexpr char kTagRecoveryRingV2[] = "ecco_recovery_ring_v2";  // D4n (S-003): the last 8 episodes
constexpr char kTagLeaseV2[] = "ecco_gentle_lease_v2";  // D4m (S-004): the persisted extras of the Gentle lease (the latched ceiling, N1 and L2)

// ---------------------------------------------------------------------------------------------------------------------
// I/O vocabulary between the runtime and the glue
// ---------------------------------------------------------------------------------------------------------------------
enum R1IoKind : uint8_t {
  IO_NONE = 0,           // idle: nothing to do
  IO_WAIT = 1,           // something is open but nothing can be done this second
  IO_COMMIT_RECORD = 2,  // commit encode_recovery_v2(rt.urm.rec) (128 bytes) durably, report ok or not
  IO_COMMIT_SMALL = 3,   // reg = which record: 1 planned stop, 2 inhibit, 3 URM settings (16 bytes each)
  IO_READ = 4,           // one FC03 read of count registers from reg
  IO_WRITE = 5,          // one FC16 write of ONE word
  IO_TERMINATE = 6,      // R2: end every automation in place, then call r1_terminated(any_changed)
};

enum R1Purpose : uint8_t {
  IP_NONE = 0,
  IP_COMMIT = 1,
  IP_COMMIT_SMALL = 2,
  IP_F4_READ = 3,
  IP_F4_WRITE = 4,
  IP_FULL_A = 5,
  IP_URM_WRITE = 6,
  IP_SD_READ = 7,
  IP_SD_WRITE = 8,
  IP_FULL_B = 9,
  IP_TERMINATE = 10,
  IP_BT_READ_A = 11,    // D4k: the baseline re-tick reads register 230 (read A)
  IP_BT_READ_SRC = 12,  // ... then the source words (274..279) AND the six slot times (250..255) in ONE read: read B, the 53-register shape the full read already uses (FW7-03)
  IP_BT_WRITE = 13,     // ... writes ONE source word with bit 0 set
  IP_BT_VERIFY = 14,    // ... and reads the source words again (a separate fresh read)
};

struct R1Io {
  uint8_t kind = IO_NONE;
  uint8_t purpose = IP_NONE;
  uint16_t reg = 0;
  uint16_t value = 0;
  uint16_t count = 0;
};

enum SmallWhich : uint8_t { SMALL_PLANNED = 1, SMALL_INHIBIT = 2, SMALL_SETTINGS = 3, SMALL_RING = 4 };

// ---------------------------------------------------------------------------------------------------------------------
// The facts the glue supplies (all current; the defaults are fail-closed EXCEPT three that default to true and that the glue never sets: ownership_ok, records_readable and lease_marker_witness - review F-12 / WP1
// CCR-18; the gate's FOREIGN refusal is therefore never produced by the firmware today, and FW-033 'URM ready' does not depend on the two record facts. The legacy raise sites state their own ownership read)
// ---------------------------------------------------------------------------------------------------------------------
struct R1Facts {
  uint32_t now_ms = 0;              // monotonic uptime
  uint32_t epoch = 0;               // UTC epoch seconds, 0 = the clock is not trusted
  bool clock_trusted = false;
  bool telemetry_online = false;
  bool grid_known = false;          // the grid-connected state is known
  bool grid_connected = false;
  bool bus_free = false;            // every other writer's ownership flag is clear and the Modbus TX is idle
  bool ownership_ok = true;         // the ownership read equals the expected value
  bool obligation_open = false;     // an ECCO lease of any kind is open (Gentle, Free Power, Dump, TOU edit, register 244 apply)
  uint8_t feature_mask = 0;         // kFeature*: which features have an obligation open
  int32_t ceiling_latched_w = 0;    // the import ceiling latched by the open lease (0 = the 11,000 W default)
  int32_t import_latest_w = 0;
  int32_t import_mean30_w = 0;
  uint8_t tickable_mask = 0;
  uint32_t secs_to_slot_end = 0xFFFFFFFFu;
  uint32_t slot_end_epoch = 0;      // end of the Grid slot a planned stop belongs to (0 = unknown)
  uint8_t profile_class = PC_NOT_CAPTURED;
  FallbackProfileV2 profile{};      // meaningful only when profile_class == PC_VALID
  bool profile_live_match = false;  // FW-044
  bool profile_stale = false;       // the V2 profile is older than the V1 record (the class then reads INVALIDATED; the version text says STALE)
  bool supervision_stable = false;  // the EXISTING FW-063 (3 beats, 55 s span), read by the glue
  bool records_readable = true;     // the recovery and lease records could be read at boot
  bool lease_marker_witness = true;
  uint16_t protective_floor_a = 120;  // ecco_gentle::protective_floor(): the target of the protective step-down
  bool arm_on = false;              // FW-035 (the recovery arm)
  bool unexplained_enabled = false; // the detector counts only when every legacy writer reports its writes (r1_note_write)
  bool idle_watch_enabled = false;  // the read-only foreign-write watch (the R1 runtime's OWN reads; the detector of D4k reads the poll cache instead and needs no bus read)
  // D4k: the live TOU table of the poll cache and the local time, from which r1_slot_facts_apply() derives tickable_mask, secs_to_slot_end, slot_end_epoch and grid_slot_target
  bool slot_table_ok = false;                              // a fresh, complete poll cache and a trusted clock (else nothing may be re-ticked and no slot end is known)
  uint16_t slot_time[kSlotCount] = {0, 0, 0, 0, 0, 0};    // registers 250..255 (HHMM)
  uint16_t slot_source[kSlotCount] = {0, 0, 0, 0, 0, 0};  // registers 274..279
  uint16_t slot_target[kSlotCount] = {0, 0, 0, 0, 0, 0};  // registers 268..273 (percent)
  uint16_t minute_of_day = 0;                              // local time of the inverter's slot table
  uint8_t second_of_minute = 0;
  int16_t grid_slot_target = -1;                           // derived: the target of the RUNNING slot whose Grid bit is set (-1 = none or not known)
  // round 2 (WS-02, owner direction 6): the rest of the live TOU table of the same poll cache, for the guard of the TOU editor (r1_editor_hold): the six slot powers (registers 256..261), register 232
  // (bit 0 = the global grid charge enable) and register 230 (the charge current; 0 = not known, the guard then assumes 185 A). Fail closed defaults: nothing known.
  uint16_t slot_power[kSlotCount] = {0, 0, 0, 0, 0, 0};
  uint16_t reg232 = 0;
  uint16_t reg230 = 0;
  // D4k: the Gentle lease and plan the stop at target watches (OP-09)
  bool gentle_active = false;                              // a Gentle lease is ACTIVE (not ending, not holding)
  bool gentle_locked = false;                              // WS-03: ... but its engine takes NO decision (an operator lockout or an unreadable lease record): then R1 governs register 230 itself
  bool soc_ok = false;                                     // the battery SOC reading is fresh
  uint8_t soc = 0;
  uint8_t plan_target = 0;                                 // the Gentle plan's target SOC (0 = none)
  // 9.4 (owner amendment b): the V2 verdict on the current review candidate, appended to the profile version text
  char cand_verdict[128] = {0};
  // round 4 (FW4, independent verification of 15 Dec 2026). Fail closed defaults: nothing known.
  bool batt_ok = false;             // FW4-02: the battery output power reading is valid and at most kBatteryFreshMs old
  int32_t batt_discharge_w = 0;     // FW4-02: the battery discharge in watts (the output power above zero; 0 while it charges or idles). Counted by every step that starts or resumes grid charging: the battery STOPS discharging when charging starts and the house load then falls on the grid
  uint32_t poll_seq = 0;            // FW4-01 / FW4-10: the completed-poll counter of the configuration cache (it rises once per poll)
  bool inv_view_ok = false;         // FW4-10: the inverter clock was read at most 90 s ago (the FW3 reading): the slot model then also looks at the slots from the inverter's own time of day
  int32_t inv_view_diff_s = 0;      // ... the inverter's time of day minus the NTP one, seconds (wrapped to +-12 hours)
  int32_t utc_offset_s = 0;         // FW7-04 (round 7, part I review F2-04): the dongle's UTC offset NOW (its local time of day minus the UTC one, seconds, wrapped to +-12 hours): a read of the inverter clock is a view only while the offset it was read under is this one (a DST step makes the stored difference wrong by an hour)
};

// ---------------------------------------------------------------------------------------------------------------------
// The published values (one struct; the glue publishes the changed ones)
// ---------------------------------------------------------------------------------------------------------------------
struct R1Pub {
  // booleans
  bool recovery_required = false, unresolved_fault = false, recovery_ready = false, urm_ready = false;
  bool fallback_valid = false, fallback_live_match = false, post_raise_watch = false, deadman_armed = false;
  bool ct_fresh = false, import_trusted = false, inverter_link_ok = false, planned_stop_owed = false, baseline_overdue = false;
  // numbers (kUnknownNum = unknown)
  int32_t f4_last_epoch = kUnknownNum, recovery_event_seq = 0, recovery_event_epoch = kUnknownNum, profile_normal_current = kUnknownNum;
  int32_t gate_headroom_w = kUnknownNum, gate_safe_current_a = kUnknownNum, gate_import_estimate_w = kUnknownNum, deadman_remaining_s = kUnknownNum;
  int32_t supervised_s = 0, ct_age_s = kUnknownNum;
  uint32_t c_f4_runs = 0, c_f4_unconfirmed = 0, c_recoveries = 0, c_gate_allowed = 0, c_gate_held = 0, c_unexplained = 0, c_start_inhibits = 0,
           c_protection_untrusted = 0;
  // texts (plain ASCII, at most 200 characters)
  char f4_state[16] = {0}, f4_last_reason[32] = {0}, f4_last_slots[24] = {0};
  char recovery_state[24] = {0}, recovery_reason[32] = {0}, recovery_result[40] = {0}, recovery_held_back[kTextCap] = {0}, recovery_fault_code[40] = {0};
  char recovery_step[kTextCap] = {0}, recovery_mode[16] = {0}, recovery_readiness[kTextCap] = {0}, recovery_status[kTextCap] = {0};
  char gate_last_decision[12] = {0}, gate_last_reason[40] = {0}, ct_state[16] = {0}, protection_response[20] = {0};
  char request_ack[kTextCap] = {0}, start_inhibit[kTextCap] = {0}, planned_owed_slots[24] = {0}, lease_adjustments[kTextCap] = {0}, last_event[kTextCap] = {0};
  char r1_contract[16] = {0};
  char profile_targets[64] = {0}, profile_version[kTextCap] = {0};
};

// ---------------------------------------------------------------------------------------------------------------------
// The runtime object
// ---------------------------------------------------------------------------------------------------------------------
enum SdPhase : uint8_t { SD_IDLE = 0, SD_READ = 1, SD_WRITE = 2, SD_VERIFY = 3 };

// The last grid CT samples, for the 30 s mean the gate and the import governor use (the estimate is max(mean, latest)).
constexpr uint8_t kCtRing = 8;
struct CtRing {
  uint32_t ms[kCtRing] = {0, 0, 0, 0, 0, 0, 0, 0};
  int32_t w[kCtRing] = {0, 0, 0, 0, 0, 0, 0, 0};
  uint32_t count = 0;
};

// FW5-07 (round 5, part G review VC-07 / F6): the battery discharge that a step counts is the LARGER of the latest sample and the mean of the samples of the last 30 s (a load that cycles under battery cover, a kettle, a heater, was
// judged at its momentary value). One sample per tick, only while the reading is valid, fresh and not frozen; positive = discharge, a charging battery reads 0.
struct BattRing {
  uint32_t ms[kBattRing] = {0};
  int32_t w[kBattRing] = {0};
  uint32_t count = 0;
};

struct StepDownState {
  uint8_t phase = SD_IDLE;
  bool wanted = false;      // the protection response or the post-raise watch asks for the protective step-down
  bool done = false;        // 230 verified at or below the floor in this onset
  bool at_floor = false;    // the last read of 230 was at or below the floor
  uint8_t tries = 0;
  uint32_t last_ms = 0;
  bool have_last = false;
};

// The reboot supervisor (contract 4.5): ESPHome's own api and wifi reboot timers are OFF (reboot_timeout: 0); the firmware reboots ONLY after 900 s without an API client and only when nothing is owed.
struct RebootState {
  bool lost = false;
  uint32_t since_ms = 0;
  bool pending = false;
  uint32_t pending_ms = 0;
};

// D4k: the baseline re-tick of a PLANNED stop (OP-10, SC-4): after the slot has ended (+ 300 s), on a trusted clock, the dongle re-ticks the slots the stop owes, ONE at a time, each through
// the safe-release gate (RK_RETICK_SOURCE) and each confirmed by a separate fresh read. It runs only while nothing else is open: no lease, no latch, no F4, no recovery episode, the
// profile VALID, the CT trusted, the bus free. A failed attempt is retried every kBtRetryS; after kBtMaxFails failures in a row it gives up (the alert FW-084 and the owner's
// RESTORE_PROFILE remain). It never runs for an EMERGENCY stop (those are restored only by the URM in FULL mode or by RESTORE_PROFILE).
constexpr uint32_t kBtRetryS = 60;
constexpr uint8_t kBtMaxFails = 5;
constexpr uint32_t kBtVerifyGapMs = 2000;  // the verifying read comes at least this long after the write
constexpr uint32_t kSlotDueSoonS = 300;    // a slot that starts within this many seconds is not re-ticked
constexpr uint32_t kSecsUnknown = 0xFFFFFFFFu;
constexpr uint32_t kTargetStopDebounceS = 20;  // the plan target must be met this long before the planned stop is asked (a single stray SOC frame never stops the charge)
constexpr uint32_t kTargetStopWaitS = 60;      // fw25 (D7): the lease holds its target-reached end for at most this long for one continuous stay at the target (the clock restarts when the reading leaves the target) and for at most kTargetHoldMaxTicks lease ticks per lease, while the planned stop is asked and verified
enum BtPhase : uint8_t { BT_IDLE = 0, BT_READ_A = 1, BT_READ_SRC = 2, BT_GATE = 3, BT_WRITE = 4, BT_VERIFY = 5 };
struct BaselineTick {
  uint8_t phase = BT_IDLE;
  uint8_t slot = 0;          // the slot (0-based) being re-ticked
  uint16_t live_a = 0;       // register 230 as read for the gate
  uint16_t src[kSlotCount] = {0, 0, 0, 0, 0, 0};
  uint16_t times[kSlotCount] = {0, 0, 0, 0, 0, 0};  // FW7-03: the six slot start times (registers 250..255) of the SAME fresh read as src: the idle shortcut of the gate is used only when the poll cache the tickable mask came from shows these times
  uint16_t written = 0;      // the source word written
  uint32_t write_ms = 0;
  uint8_t fails = 0;         // failed attempts in a row
  bool gave_up = false;
  bool have_fail = false;
  uint32_t fail_ms = 0;      // uptime of the last failed or held attempt (the next one waits kBtRetryS)
  uint32_t ticked = 0;       // slots re-ticked and verified (RAM since boot)
};

// N4 (architecture 6.2): every dongle arm expires 60 s after it was turned on. The glue reports each arm's state once per second; one ArmWatch per arm.
struct ArmWatch {
  bool on = false;
  uint32_t since_ms = 0;
};
constexpr uint8_t kArmWatchCount = 6;  // the TOU editor arm, the Free Power and Dump START arms and the three legacy recovery arms

// Round 3 (FW3, coordinator decision D4 of 15 Dec 2026, owner direction 6): why the guard of the MANUAL clock sync refused (r1_sync_hold). Not contract reason codes: the owner text and the event line name them.
enum SyncHold : uint8_t { SH_NONE = 0, SH_TABLE_UNKNOWN = 1, SH_CLOCK_UNKNOWN = 2, SH_WOULD_RUN = 3 };

struct R1Runtime {
  UrmMachine urm;
  CtTrust ct;
  CtRing ring;
  BattRing batt;                   // FW5-07
  ProtectionState prot;
  ProtectionOut prot_out;
  PostRaiseWatch watch;
  StepDownState sd;
  // time bases
  uint32_t boot_origin_ms = 0;
  bool hb_have = false;
  uint32_t hb_last_ms = 0;
  bool sup_tracking = false;
  uint32_t sup_since_ms = 0;
  bool grid_loss_tracking = false;
  uint32_t grid_loss_since_ms = 0;
  bool grid_loss_fired = false;
  bool link_have = false;
  uint32_t link_last_ms = 0;
  uint32_t last_write_ms = 0;
  bool have_write = false;
  // derived each tick
  uint8_t ct_state = CT_UNKNOWN;
  bool ct_fresh = false;
  bool import_trusted = false;
  uint8_t supervision = SUP_STARTUP;
  bool ready_now = false;
  uint32_t seen_raises = 0;
  // in-flight operation
  uint8_t inflight = IP_NONE;
  uint16_t inflight_reg = 0;
  uint16_t inflight_count = 0;
  uint32_t inflight_ms = 0;
  uint8_t small_inflight = 0;
  // small records
  PlannedStopRecordV1 planned = seal_planned(PlannedStopRecordV1{});
  uint32_t planned_since_ms = 0;
  bool planned_commit_owed = false;
  InhibitRecordV1 inhibit = seal_inhibit(InhibitRecordV1{});
  bool inhibit_readable = true;
  bool inhibit_commit_owed = false;
  UrmSettingsV1 settings = seal_settings(UrmSettingsV1{});
  bool settings_commit_owed = false;
  RecoveryRingV2 recovery_ring;    // D4n (S-003): the last 8 episodes, newest first
  bool ring_commit_owed = false;
  // F4 bookkeeping
  uint8_t f4_prev_phase = F4P_IDLE;
  uint8_t f4_prev_state = F4_NONE;
  uint8_t f4_last_reason = F4R_NONE;
  uint8_t f4_last_slots = 0;
  uint32_t f4_last_epoch = 0;
  // gate publication
  uint8_t gate_decision = GD_NONE;
  uint8_t gate_reason = kReasonNone;
  uint32_t c_gate_allowed = 0;
  uint32_t c_gate_held = 0;
  uint32_t c_start_inhibits = 0;
  uint32_t c_protection_untrusted = 0;
  uint32_t gate_log_ms = 0;
  bool gate_log_have = false;
  uint16_t start_tokens = 0;
  // unexplained-change detector
  UrmLive known;
  bool known_valid = false;
  bool write_since_read = false;  // an ECCO write was made since the previous full read: a change seen by this read may be ECCO's own
  uint16_t unexplained_at_episode = 0;
  // events and acknowledgements
  uint32_t ev_seq = 0;
  char last_event[kTextCap] = {0};
  char request_ack[kTextCap] = {0};
  char lease_adjustments[kTextCap] = {0};
  uint32_t watch_read_ms = 0;
  bool watch_read_have = false;
  uint8_t full_phase = 0;      // 0: next is read A; 1: read A is in, next is read B
  uint8_t full_owner = 0;      // 0: the URM asked for the full read; 1: the idle watch
  uint16_t full_a[kRegFullACount] = {0, 0, 0};
  uint32_t full_a_ms = 0;
  uint32_t terminate_requests = 0;
  bool booted = false;
  // D4c: the END family (FW-006, FW-007) and the legacy raise sites
  bool end_keep_pending = false;   // END AND KEEP GRID STOPPED was pressed: the lease ends once F4 is VERIFIED
  uint32_t end_keep_ms = 0;
  bool end_keep_exempt = false;    // that END's neutral register 230 step may pass the recovery latch (never a running F4)
  uint32_t end_keep_exempt_ms = 0;
  uint32_t legacy_raises = 0;      // raises of a legacy writer that were confirmed (the post-raise watch is restarted)
  RebootState reboot;              // D4h: the quiescent reboot supervisor
  // D4k: the unexplained-change detector reads the poll cache (no bus read of its own); the stop at target; the baseline re-tick
  bool obs_have = false;
  uint32_t obs_seq = 0;            // the poll counter of the last observation
  bool target_stop_done = false;   // the planned stop at target was asked for the open lease
  bool target_stop_noted = false;  // fw25 (D7): the "not verified within the wait" event was written once for the open lease
  bool target_seen = false;
  uint32_t target_seen_ms = 0;
  bool target_wait_have = false;       // fw25 (FW-R5, FW-R7): the wait of the open lease for its planned stop has started: the first second of the CURRENT stay at the plan target (cleared when the reading leaves the target, when the plan target changes and when the lease closes) ...
  uint32_t target_wait_start_ms = 0;   // ... at this uptime: the 60 s bound of one stay counts from here ...
  uint8_t target_wait_plan = 0;        // ... for this plan target
  uint8_t target_hold_ticks = 0;       // fw25 (FW-R7): the lease ticks of the open lease that read the battery at the plan target (r1_target_stop_mark counts each one); at most kTargetHoldMaxTicks of them are ever held
  bool target_applies_have = false;    // fw25 (FW-R1): the planned stop applied on the last FRESH slot table of the open lease (the table is briefly unknown while the 60 s settings poll runs) ...
  uint32_t target_applies_ms = 0;      // ... at this uptime ...
  uint8_t target_applies_plan = 0;     // ... for this plan target
  uint32_t planned_slot_end_epoch = 0;  // the end of the running Grid slot when the planned stop was asked (F4 verifies seconds later, the poll cache may have changed by then)
  BaselineTick bt;
  ArmWatch arm_watch[kArmWatchCount];  // N4
  bool small_failed = false;           // F-04: the last small-record commit failed: the next one waits kSmallRetryMs
  uint32_t small_fail_ms = 0;
  bool breach_on = false;              // F-10 / WS-03: the watch's breach has lasted since breach_since_ms
  uint32_t breach_since_ms = 0;
  bool editor_held = false;            // round 2 (WS-02): the TOU editor guard refused the last apply (r1_editor_take_hold hands the mark to the refusal text once)
  bool editor_raise_pending = false;   // ... or let a raise through and the apply has not reported it yet (r1_editor_commit starts the post-raise watch)
  uint8_t editor_reason = kReasonNone; // ... and the reason of the last refusal of the guard (the owner text)
  uint16_t fp_granted_w = 0;           // round 2 (direction 5): the power the last Free Power START check granted (0 = refused or none): the requested power, or the largest that fits when it was REDUCED
  uint16_t fp_requested_w = 0;         // ... and the power the owner had asked for (granted below requested = REDUCED)
  bool inv_clock_have = false;         // round 3 (D4): the last read of the inverter clock (registers 22..24) was valid (the RTC read reports it: r1_note_inverter_clock) ...
  uint32_t inv_clock_ms = 0;           // ... was taken at this uptime (0 = never) ...
  int32_t inv_clock_diff_s = 0;        // ... and read the inverter's time of day minus the NTP one (seconds, wrapped to -43200..43200)
  int32_t inv_clock_off_s = 0;         // FW7-04: ... under this UTC offset of the dongle's clock (a DST step changes it: the difference above then no longer holds)
  bool sync_held = false;              // round 3 (D4): the guard of the manual clock sync refused the last press (r1_sync_take_hold hands the mark to the refusal text once)
  uint8_t sync_reason = SH_NONE;       // ... why (SyncHold) ...
  uint8_t sync_slots = 0;              // ... and which Grid charge slots the new time would have made run (bit i = slot i + 1)
  // round 4 (FW4)
  uint32_t poll_seq_seen = 0;          // the poll counter of the last tick (the facts carry it)
  bool cache_dirty = false;            // FW4-10: an ECCO write was made: the register 230 of the poll cache is not believed (185 A) until two polls completed after it
  uint32_t dirty_poll_seq = 0;
  bool watch_blind = false;            // FW4-06: the protection data went untrusted while the post-raise watch ran: the watch stays open and counts as an obligation until the data is back
  bool match_wait = false;             // FW4-01: an F4 run in a terminal HOLD cleared a Grid bit: the live match is not believed until two polls completed after it
  uint32_t match_wait_seq = 0;
  uint32_t seen_reclass = 0;
  bool unowned_floor = false;          // FW4-13: the protective step-down lowered register 230 with NO lease that owns it: nothing restores it, so a Save is refused until it is back
  bool editor_prefix = false;          // FW4-03: the editor guard refused because a STEP of the write sequence (not the final state) would start or raise grid charging
};

// ---------------------------------------------------------------------------------------------------------------------
// Small text helpers
// ---------------------------------------------------------------------------------------------------------------------
inline void r1_copy(char *dst, size_t cap, const char *src) {
  size_t i = 0;
  while (i + 1 < cap && src[i] != '\0') {
    dst[i] = src[i];
    i++;
  }
  if (cap > 0) dst[i] = '\0';
}

inline bool r1_streq(const char *a, const char *b) {
  size_t i = 0;
  while (a[i] != '\0' && a[i] == b[i]) i++;
  return a[i] == b[i];
}

inline bool r1_add_int(TextOut &t, int32_t v) {
  if (v < 0) {
    if (!t.add("-")) return false;
    return t.add_uint((uint32_t) (-(int64_t) v));
  }
  return t.add_uint((uint32_t) v);
}

// The reason-code name of a fault code: R1 codes by name, the older Gentle codes by number (consumers tolerate unknown tokens).
inline void r1_reason_name(uint8_t code, char *buf, size_t cap) {
  if (code == kReasonNone) {
    r1_copy(buf, cap, "NONE");
  } else if (code >= kReasonFirstR1 && code <= kReasonMaxR1) {
    r1_copy(buf, cap, reason_name_r1(code));
  } else {
    TextOut t(buf, cap);
    t.add("R_");
    t.add_uint(code);
  }
}

// ---------------------------------------------------------------------------------------------------------------------
// Derived facts
// ---------------------------------------------------------------------------------------------------------------------
inline bool r1_planned_owed(const R1Runtime &rt) { return rt.planned.state == PSS_OWED; }
inline bool r1_record_open(const R1Runtime &rt) { return rt.urm.rec.state != RS_CLEAR || rt.urm.durable_lost; }
// Any managed obligation (FW-060): a lease of any kind, an owed planned stop, or a non-CLEAR record.
inline bool r1_obligation_any(const R1Runtime &rt, const R1Facts &f) { return f.obligation_open || r1_planned_owed(rt) || r1_record_open(rt); }
// The obligation the URM and the protection response care about (a record in flight is the URM's own business).
inline bool r1_obligation_for_urm(const R1Runtime &rt, const R1Facts &f) { return f.obligation_open || r1_planned_owed(rt); }

// WS-03: the leases that OWN register 230 (Gentle and Free Power write it and restore it from their own evidence). A step-down of 230 behind such a lease would leave its evidence stale (a Gentle lockout, a
// Free Power restore blocked with the overlay left on); a Dump lease, an owed planned stop or a register 244 transaction never write 230, so a floored 230 would have no owner at all.
inline bool r1_owns_230(const R1Facts &f) { return (f.feature_mask & (kFeatureGentle | kFeatureFreePower)) != 0; }

// WS-01 / F-08 / RN-03: the R1 states in which the firmware's own TOU editor apply and the register 244 harness are REFUSED (contract FW-021: while the recovery latch is on, every editor apply and raise is refused
// by the firmware): the recovery latch (an open episode, an unreadable store, the RAM latch), an F4 run that is pending or UNCONFIRMED (a VERIFIED planned run leaves nothing owed: the owed planned stop below
// covers it), an owed planned stop (its baseline re-tick must not be undone or hidden) and an open recovery record. The leases themselves are refused by the legacy conditions of each script.
inline bool r1_editor_blocked(const R1Runtime &rt, const R1Facts &f) {
  (void) f;
  return urm_latch(rt.urm) || f4_pending(rt.urm.f4) || r1_planned_owed(rt) || r1_record_open(rt);
}

// F-08 / RN-03: the profile SAVE is refused in the editor's states and while ANY lease is open (Gentle, Free Power, Dump, register 244): a Save during a lease would store the lease's value as the normal
// current, a Save during an owed planned stop would store the stopped source word (the owed re-tick would then be retired as "no longer backed"), a Save during an episode would store the protective state.
// FW4-08 (round 4, review VA-spec F2 / VA-break F2): a DURABLE_LOST latch ALONE (the store could not be read at boot, nothing is leased, nothing is owed, no F4 run belongs to it, the only open thing is the lost-store record
// itself) must NOT refuse the Save that is meant to clear it (contract 4.5, F-14: the owner Reviews and Saves again, the sidecar proves the store works and r1_durable_restored clears the latch). Every other term
// of the Save refusal still holds, and the editor stays blocked under DURABLE_LOST.
inline bool r1_durable_lost_only(const R1Runtime &rt, const R1Facts &f) {
  return rt.urm.durable_lost && rt.urm.stage == UST_HOLD && rt.urm.rec.result == RE_DURABLE_LOST && !f.obligation_open && !r1_planned_owed(rt) && !f4_pending(rt.urm.f4) && !rt.urm.f4_asked;
}
// FW4-13: while the protective step-down of register 230 stands with no lease that owns the register (rt.unowned_floor) the live current is ECCO's own floor, not the owner's normal current: a Save would store it.
inline bool r1_save_blocked(const R1Runtime &rt, const R1Facts &f) {
  if (rt.unowned_floor) return true;
  if (r1_durable_lost_only(rt, f)) return false;
  return r1_editor_blocked(rt, f) || f.obligation_open;
}

inline uint8_t r1_profile_grid_mask(const R1Facts &f) {
  uint8_t m = 0;
  if (f.profile_class != PC_VALID) return 0;
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if ((f.profile.reg274_279[i] & 1u) != 0) m = (uint8_t) (m | (1u << i));
  }
  return m;
}

// FW5-07 (round 5, part G review VC-07 / F6): the battery output power (register 190) was used as one latest sample with no frozen rule. (1) FROZEN: the same exact-repeat evidence as the Dump guard (SG-43: dump_bp_same_count counts
// identical consecutive samples that are not an idle battery explained by the grid) makes the reading UNKNOWN, and an unknown reading holds every step that counts it (the stale-reading hold of FW4-02): a stuck register
// can no longer silently remove the protection. (2) The discharge a step counts is the LARGER of the latest sample and the mean of the last 30 s. NOT done, and why: the Dump guard's cross-check against the grid (the battery
// reading below what the net export proves) needs per-sample state that exists only during a Dump lease, and a register 190 stuck at 0 W while the battery covers the house with the CT near 0 is not detectable by any
// evidence the dongle holds (no load measurement): both stay residual (FIXES_fw5.md).
inline bool r1_battery_frozen(int same_count, int frozen_samples) { return same_count >= frozen_samples - 1; }

inline void r1_batt_sample(R1Runtime &rt, uint32_t now_ms, int32_t discharge_w) {
  const uint8_t i = (uint8_t) (rt.batt.count % kBattRing);
  rt.batt.ms[i] = now_ms;
  rt.batt.w[i] = discharge_w < 0 ? 0 : discharge_w;
  rt.batt.count = rt.batt.count + 1;
}
// The mean of the samples younger than 30 s (rounded to the nearest watt); ok is false when there is none.
inline int32_t r1_batt_mean30(const R1Runtime &rt, uint32_t now_ms, bool *ok) {
  int64_t sum = 0;
  int32_t n = 0;
  const uint32_t have = rt.batt.count < kBattRing ? rt.batt.count : (uint32_t) kBattRing;
  for (uint32_t i = 0; i < have; i++) {
    if (elapsed_ms(now_ms, rt.batt.ms[i]) <= 30000u) {
      sum += rt.batt.w[i];
      n++;
    }
  }
  if (ok != nullptr) *ok = n > 0;
  if (n == 0) return 0;
  return (int32_t) ((sum + n / 2) / n);
}
// The discharge a step that starts or resumes grid charging counts: the larger of the latest sample and the 30 s mean (meaningful only when f.batt_ok).
inline int32_t r1_batt_discharge_est(const R1Runtime &rt, const R1Facts &f) {
  bool ok = false;
  const int32_t mean = r1_batt_mean30(rt, f.now_ms, &ok);
  return ok ? imax32(f.batt_discharge_w, mean) : f.batt_discharge_w;
}

// FW7-03 (round 7, part I review F2-03): do two sets of six slot start times agree?
inline bool r1_times_equal(const uint16_t *a, const uint16_t *b) {
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if (a[i] != b[i]) return false;
  }
  return true;
}

inline UrmEnv r1_env(const R1Runtime &rt, const R1Facts &f) {
  UrmEnv e;
  e.now_ms = f.now_ms;
  e.bus_free = f.bus_free;
  e.obligation_open = r1_obligation_for_urm(rt, f);
  e.profile_class = f.profile_class;
  e.profile = f.profile;
  e.ct_fresh = ct_fresh_for_raise(rt.ct, f.now_ms, true);  // FW4-06: FW-070 with the FROZEN rule for ANY raise of the recovery manager, whether or not a charge is open (a CT that has held one value for kCtFrozenS is no measurement)
  e.ownership_ok = f.ownership_ok;
  e.import_latest_w = f.import_latest_w;
  e.import_mean30_w = f.import_mean30_w;
  e.tickable_mask = f.tickable_mask;
  e.secs_to_slot_end = f.secs_to_slot_end;
  e.epoch = f.epoch;
  e.feature_mask = f.feature_mask;
  e.ceiling_latched_w = f.ceiling_latched_w;
  e.ready = rt.ready_now;
  e.attest = f.arm_on;
  e.grid_lost = f.grid_known && !f.grid_connected;
  e.batt_ok = f.batt_ok;                                                  // FW4-02: the battery discharge that stops when a step starts or resumes charging
  e.batt_discharge_w = r1_batt_discharge_est(rt, f);                     // FW5-07: the larger of the latest sample and the 30 s mean
  // FW6-01: the inverter's own clock was read at most 90 s ago: the tickable mask is then proven on both clocks. FW7-03: ... and on the slot times of the fresh read: a restore step is planned only after urm_ctx_equal, so the six times of
  // the fresh full read of that very step ARE the saved profile's times; the mask came from the poll cache (up to 90 s old), so it counts only when the cache shows those same times
  e.clock_view_ok = f.inv_view_ok && f.profile_class == PC_VALID && r1_times_equal(f.profile.reg250_255, f.slot_time);
  // FW8-01 (round 8, part J review V3-01): the same slot-times condition on its own (the inverter clock is not part of it): the battery's discharge is not counted for a tickable slot only while the cache shows the very times the
  // fresh full read of the step returned (they equal the saved profile's: urm_ctx_equal)
  e.times_view_ok = f.profile_class == PC_VALID && r1_times_equal(f.profile.reg250_255, f.slot_time);
  return e;
}

// SUPPLY LIMIT, LAYERING (review fix of 21 Dec 2026). The recovery gate (urm_gate_eval in ecco_urm.h, which is NOT changed by the supply limit) takes its ceiling from the RECORD the machine holds
// (m.rec.latched_ceiling_w, loaded at boot from the durable record or written when the episode began), NOT from the live facts. The record domain check only has the compile-time hard ENVELOPE as its bound, so a record
// written under a raised setting (up to 19,000 W) would otherwise stay in force after the setting was reduced to 63 A (a reduction needs no arm), after the setting fell back to the factory value (INVALID) or after a reboot:
// the 11 kW limit at 63 A would rest on the glue's min() at STORE time alone. This function brings the held ceiling DOWN to the ceiling in force NOW, effective_ceiling_w(the ceiling fact of the glue), which the glue
// has already bounded by the live cap (ceiling_fact_w): min(record, ceiling in force). It only ever lowers. A held 0 in an open record means the 11,000 W default (the gate reads it so), so it is lowered the same way
// (only matters for a live cap below 11,000 W). A CLEAR record holds no ceiling and is never touched. The seal (binding) is renewed only if the record was sealed before: a record that is mid-transition in RAM keeps
// its state. The durable copy is not rewritten here (no commit is added): a boot applies this bound again before the record reaches the machine.
inline RecoveryRecordV2 r1_bound_record_ceiling(RecoveryRecordV2 r, int32_t fact_w) {
  if (r.state == RS_CLEAR) return r;
  const int32_t bound = effective_ceiling_w(fact_w);
  const int32_t held = r.latched_ceiling_w == 0 ? kImportCeilingDefaultW : (int32_t) r.latched_ceiling_w;
  if (held <= bound) return r;
  const bool sealed = r.binding == recovery_v2_binding(r);
  r.latched_ceiling_w = (uint16_t) bound;
  return sealed ? seal_recovery_v2(r) : r;
}

// The environment of the recovery machine, built AFTER the held ceiling was bounded by the ceiling in force (every gate evaluation of the machine goes through an environment built here).
inline UrmEnv r1_env_live(R1Runtime &rt, const R1Facts &f) {
  rt.urm.rec = r1_bound_record_ceiling(rt.urm.rec, f.ceiling_latched_w);
  return r1_env(rt, f);
}

// ---------------------------------------------------------------------------------------------------------------------
// Events (FW-086): EV/1;seq=<n>;up=<s>;k=<KIND>;r=<reason>;x=<result>;d=<detail>
// ---------------------------------------------------------------------------------------------------------------------
inline void r1_event(R1Runtime &rt, uint32_t now_ms, const char *kind, const char *reason, const char *result, const char *detail) {
  rt.ev_seq = rt.ev_seq + 1;
  event_line(rt.ev_seq, now_ms / 1000u, kind, reason, result, detail, rt.last_event, sizeof(rt.last_event));
}

// ---------------------------------------------------------------------------------------------------------------------
// Reports from the glue
// ---------------------------------------------------------------------------------------------------------------------
inline void r1_ct_sample(R1Runtime &rt, uint32_t now_ms, int32_t w) {
  ct_observe(rt.ct, now_ms, w);
  const uint8_t i = (uint8_t) (rt.ring.count % kCtRing);
  rt.ring.ms[i] = now_ms;
  rt.ring.w[i] = w;
  rt.ring.count = rt.ring.count + 1;
}
// The mean of the samples younger than 30 s (rounded to the nearest watt); ok is false when there is none.
inline int32_t r1_ct_mean30(const R1Runtime &rt, uint32_t now_ms, bool *ok) {
  int64_t sum = 0;
  int32_t n = 0;
  const uint32_t have = rt.ring.count < kCtRing ? rt.ring.count : (uint32_t) kCtRing;
  for (uint32_t i = 0; i < have; i++) {
    if (elapsed_ms(now_ms, rt.ring.ms[i]) <= 30000u) {
      sum += rt.ring.w[i];
      n++;
    }
  }
  if (ok != nullptr) *ok = n > 0;
  if (n == 0) return 0;
  return (int32_t) (sum >= 0 ? (sum + n / 2) / n : -((-sum + n / 2) / n));
}
inline void r1_heartbeat(R1Runtime &rt, uint32_t now_ms) {
  rt.hb_have = true;
  rt.hb_last_ms = now_ms;
}
inline void r1_modbus_ok(R1Runtime &rt, uint32_t now_ms) {
  rt.link_have = true;
  rt.link_last_ms = now_ms;
}
// FW-075 (the inverter link flag): it means "a Modbus answer arrived within kLinkOkWindowS". Which operations of the pump really performed a Modbus read or
// a Modbus write, so that a success of theirs is such an answer:
//   IP_F4_READ, IP_F4_WRITE, IP_FULL_A, IP_FULL_B, IP_URM_WRITE, IP_SD_READ, IP_SD_WRITE, IP_BT_READ_A, IP_BT_READ_SRC, IP_BT_WRITE, IP_BT_VERIFY: yes (one FC03 or FC16 on the bus);
//   IP_COMMIT and IP_COMMIT_SMALL: NO, they are DURABLE commits (flash records written by the glue; no byte goes over the Modbus bus, so a success says nothing about the inverter link);
//   IP_TERMINATE: NO, it ends the automations in place (it reports through r1_terminated(), never as an I/O success);
//   IP_NONE: NO, a result with nothing in flight is not an answer.
// The answer to an unknown future purpose is NO (a new purpose that touches the bus must be listed here on purpose).
inline bool r1_purpose_is_modbus(uint8_t purpose) {
  switch (purpose) {
    case IP_F4_READ:
    case IP_F4_WRITE:
    case IP_FULL_A:
    case IP_FULL_B:
    case IP_URM_WRITE:
    case IP_SD_READ:
    case IP_SD_WRITE:
    case IP_BT_READ_A:
    case IP_BT_READ_SRC:
    case IP_BT_WRITE:
    case IP_BT_VERIFY:
      return true;
    default:
      return false;
  }
}
// The legacy pollers (the firmware's telemetry poll, every 10 s: its 150..196 block is the one that reports) read the inverter over the same bus but are not R1 pump operations. The glue
// reports each of their SUCCESSES here, so the flag stays on while the legacy side talks to the inverter (a healthy Gentle lease has the legacy writer and poller
// on the bus, not the pump). Same effect as r1_modbus_ok(); a separate name so the firmware wiring test can pin the call sites. No new bus traffic.
inline void r1_legacy_modbus_ok(R1Runtime &rt, uint32_t now_ms) {
  r1_modbus_ok(rt, now_ms);
}
// Every ECCO write that is not one of the runtime's own (the legacy Gentle, Free Power, Dump, TOU editor and register 244 writers) reports here, so the
// unexplained-change detector can tell ECCO's own changes from a foreign writer's.
inline void r1_note_write(R1Runtime &rt, uint32_t now_ms) {
  rt.have_write = true;
  rt.last_write_ms = now_ms;
  rt.write_since_read = true;
  rt.cache_dirty = true;  // FW4-10: the poll cache no longer shows register 230 as ECCO left it; it is not believed until two polls completed after this write
  rt.dirty_poll_seq = rt.poll_seq_seen;
}
// A raise was confirmed on the inverter (any path): the post-raise watch runs for 10 minutes.
inline void r1_note_raise(R1Runtime &rt, uint32_t now_ms) { watch_on_raise(rt.watch, now_ms); }

// ---------------------------------------------------------------------------------------------------------------------
// Triggers
// ---------------------------------------------------------------------------------------------------------------------
inline void r1_episode_started(R1Runtime &rt) { rt.unexplained_at_episode = rt.urm.rec.unexplained_changes; }

// A trigger edge for the URM (every emergency path goes through here). Idempotent while an episode is open.
inline void r1_trigger(R1Runtime &rt, const R1Facts &f, uint8_t f4_reason, uint8_t recovery_reason) {
  const bool was_idle = rt.urm.stage == UST_IDLE;
  const UrmEnv e = r1_env_live(rt, f);
  urm_trigger(rt.urm, f4_reason, recovery_reason, e);
  if (was_idle && rt.urm.stage != UST_IDLE) {
    r1_episode_started(rt);
    r1_event(rt, f.now_ms, "TRIGGER", f4_reason_text(f4_reason), "STARTED", recovery_reason_text(recovery_reason));
  }
}

// SV-001: the owner's or an automation's F4. The reason text is mapped: OWNER_STOP, HA_HAZARD and RUNNER_HAZARD stand, anything else is HA_HAZARD.
inline void r1_stop_grid_charging(R1Runtime &rt, const R1Facts &f, const char *reason) {
  uint8_t f4r = F4R_HA_HAZARD;
  uint8_t rr = RR_HA_HAZARD;
  if (r1_streq(reason, "OWNER_STOP")) {
    f4r = F4R_OWNER_STOP;
    rr = RR_OWNER_STOP;
  } else if (r1_streq(reason, "RUNNER_HAZARD")) {
    f4r = F4R_RUNNER_HAZARD;
    rr = RR_HA_HAZARD;
  }
  r1_trigger(rt, f, f4r, rr);
}

// A PLANNED stop (TARGET_REACHED or WINDOW_END): no latch, no episode. The same F4 run, a planned reason.
inline void r1_planned_stop(R1Runtime &rt, const R1Facts &f, uint8_t reason) {
  if (!f4_reason_planned(reason)) return;
  rt.planned_slot_end_epoch = f.slot_end_epoch;  // the slot that is running NOW: F4 verifies seconds later and the poll cache may no longer show its Grid bit
  f4_trigger(rt.urm.f4, reason, f.now_ms);
}

// ---------------------------------------------------------------------------------------------------------------------
// The gate: the ONE choke point for every raise path (the legacy paths call this before a write; the URM calls the core directly with the same inputs)
// ---------------------------------------------------------------------------------------------------------------------
// The shared body: the caller has set the bus and ownership inputs (the runtime's own callers take them from the facts; a legacy writer that already holds the bus and has just read the
// register it raises states them itself, because the facts' free-bus flag is false while that writer's own ownership flag is set).
// FW6-03: the facts the gate takes from the runtime (the latch, F4, the CT freshness, the import and the latched ceiling), without the battery: asked by the gate core and, for the Dump end, once more with the battery taken as known
inline GateIn r1_gate_prepare(const R1Runtime &rt, const R1Facts &f, GateIn g) {
  g.latch_set = urm_latch(rt.urm);
  g.f4_pending = f4_pending(rt.urm.f4);
  g.ct_fresh = ct_fresh_for_raise(rt.ct, f.now_ms, true);  // FW4-06: the FW-070 freshness WITH the FROZEN rule, for EVERY raise admission, with or without an open charge (a CT stuck at one value for 90 s is not a measurement)
  g.import_latest_w = f.import_latest_w;
  g.import_mean30_w = f.import_mean30_w;
  g.ceiling_latched_w = f.ceiling_latched_w;
  return g;
}

inline GateOut r1_gate_core(R1Runtime &rt, const R1Facts &f, GateIn g) {
  g = r1_gate_prepare(rt, f, g);
  // FW4-02: the battery that covers the house load stops discharging when this step starts or resumes charging (or raises a floor): the discharge is import afterwards (FW5-01: not for the re-tick of a slot that is not running; FW5-06: also for the
  // Dump end); a missing, stale or frozen reading holds the step (fail closed; lowering and stopping are never asked here). FW5-07: the larger of the latest sample and the 30 s mean. FW5-09: ONE composition, shared with the URM
  g = gate_with_battery(g, f.batt_ok, r1_batt_discharge_est(rt, f));
  const GateOut o = gate_decide(g);
  rt.gate_decision = o.decision;
  rt.gate_reason = o.reason;
  if (o.decision == GD_ALLOW || o.decision == GD_SIZED) {
    rt.c_gate_allowed = rt.c_gate_allowed + 1;
  } else if (o.decision == GD_HOLD || o.decision == GD_REFUSE) {
    rt.c_gate_held = rt.c_gate_held + 1;
    if (!rt.gate_log_have || elapsed_ms(f.now_ms, rt.gate_log_ms) >= kBusyHoldMs) {  // a refusal is logged, not flooded
      rt.gate_log_have = true;
      rt.gate_log_ms = f.now_ms;
      char rn[40];
      r1_reason_name(o.reason, rn, sizeof(rn));
      r1_event(rt, f.now_ms, "GATE", gate_decision_text(o.decision), rn, "raise refused");
    }
  }
  return o;
}

inline GateOut r1_gate(R1Runtime &rt, const R1Facts &f, GateIn g) {
  g.bus_quiet = f.bus_free;
  g.ownership_ok = f.ownership_ok;
  return r1_gate_core(rt, f, g);
}

// ---------------------------------------------------------------------------------------------------------------------
// D4c: the END family (FW-006 renamed END, FW-007 END AND KEEP GRID STOPPED) and the raise sites of the legacy writers (architecture 6.1 L1, 6.3 D01-D22)
// ---------------------------------------------------------------------------------------------------------------------
// END AND KEEP GRID STOPPED (SV-none, FW-007): F4 first (the owner's reason OWNER_END_KEEP, the recovery latch is set), the lease ends once F4 is VERIFIED.
inline void r1_end_keep_stopped(R1Runtime &rt, const R1Facts &f) {
  rt.end_keep_pending = true;
  rt.end_keep_ms = f.now_ms;
  rt.end_keep_exempt = false;
  r1_event(rt, f.now_ms, "OWNER", "END_KEEP", "REQUESTED", "F4 first, then the lease ends");
  r1_trigger(rt, f, F4R_OWNER_END_KEEP, RR_OWNER_END_KEEP);
}

// True ONCE when the END AND KEEP request may end the lease: F4 has finished with every Grid bit verified off. A request whose F4 is not verified in kEndKeepWindowMs lapses (the
// lease is NOT ended; F4 keeps retrying on its own and the owner sees its state).
inline bool r1_end_keep_due(R1Runtime &rt, const R1Facts &f) {
  if (!rt.end_keep_pending) return false;
  if (elapsed_ms(f.now_ms, rt.end_keep_ms) > kEndKeepWindowMs) {
    rt.end_keep_pending = false;
    r1_event(rt, f.now_ms, "OWNER", "END_KEEP", "LAPSED", "F4 was not verified in time; the lease was not ended");
    return false;
  }
  if (rt.urm.f4.phase != F4P_IDLE || rt.urm.f4.state != F4_VERIFIED) return false;
  rt.end_keep_pending = false;
  rt.end_keep_exempt = true;
  rt.end_keep_exempt_ms = f.now_ms;
  r1_event(rt, f.now_ms, "OWNER", "END_KEEP", "F4_VERIFIED", "the lease ends now");
  return true;
}

// The neutral register 230 step of END AND KEEP may pass the recovery latch (all sources are verified off): only inside the window that follows a verified F4, never while F4 runs.
inline bool r1_end_keep_exempt_now(R1Runtime &rt, const R1Facts &f) {
  if (!rt.end_keep_exempt) return false;
  if (elapsed_ms(f.now_ms, rt.end_keep_exempt_ms) > kEndKeepWindowMs || f4_pending(rt.urm.f4)) {
    rt.end_keep_exempt = false;
    return false;
  }
  return true;
}

// A Gentle lease was cleared (its restore was verified): the END AND KEEP exemption ends with it.
inline void r1_lease_cleared(R1Runtime &rt) { rt.end_keep_exempt = false; }

// The recovery record is durable (committed, not CLEAR): a lease engine may let go of a stopped-source record (the manager owns the owed re-tick from here).
inline bool r1_record_durable(const R1Runtime &rt) { return rt.urm.rec.state != RS_CLEAR && !rt.urm.commit_owed && !rt.urm.durable_lost && rt.inflight != IP_COMMIT; }

enum HandoverState : uint8_t { HO_NONE = 0, HO_WAIT = 1, HO_READY = 2 };

// L1, D02, D03, D09, D10, D22: an END (or Force, Accept, a boot) NEVER re-ticks a source the lease engine stopped (a re-tick raises the grid charge). The owed re-tick passes to the
// recovery manager: this opens its record (the same F4 run as END AND KEEP GRID STOPPED, a no-op on a source that is already off) and reports HO_READY once the record is durable. The
// caller then clears its own stop record WITHOUT writing the inverter. The profile's Grid slots are re-ticked later by the gated restore (the owner's Restore fallback profile).
inline uint8_t r1_stop_handover(R1Runtime &rt, const R1Facts &f, bool stop_owed) {
  if (!stop_owed) return HO_NONE;
  if (!urm_latch(rt.urm)) {
    r1_event(rt, f.now_ms, "HANDOVER", "STOP_OWED", "REQUESTED", "a stopped source is owed: the recovery manager takes it over");
    r1_trigger(rt, f, F4R_OWNER_END_KEEP, RR_OWNER_END_KEEP);
    return HO_WAIT;
  }
  return r1_record_durable(rt) ? HO_READY : HO_WAIT;
}

// The raise of register 230 by a legacy writer (the Gentle restore or plan write): ALL OR NOTHING (the legacy restore verifies the exact original), the gate T_cur decides. The caller
// holds the bus and has just read the register (the ownership read), which is why the gate's bus and ownership inputs are stated here. restore_path is true for the end of a lease:
// it is the only caller that may pass the recovery latch, and only after END AND KEEP GRID STOPPED verified F4 (then every source is off and the raise adds no grid power).
struct LegacyRaise {
  bool allowed = false;
  uint16_t allowed_a = 0;
  uint8_t reason = R_RAISE_CT_UNTRUSTED;
  // FW6-03 (round 6, part H review VF-03): the raise was held ONLY because the battery reading is not known (it would pass with the battery taken as known): the part of the restore that does not raise anything (register 244 back,
  // the slot powers contained at the floor) may go on; only the raise waits for the reading. Never set for a latch, a running F4, a CT that is not fresh or a house that leaves no room.
  bool battery_unknown_only = false;
};
inline LegacyRaise r1_legacy_raise_230(R1Runtime &rt, const R1Facts &f, uint16_t live_a, uint16_t target_a, bool restore_path, bool grid_active = true) {
  LegacyRaise r;
  GateIn g;
  g.kind = RK_RAISE_230;
  g.live_a = live_a;
  g.target_a = target_a;
  const bool keep = restore_path && r1_end_keep_exempt_now(rt, f);
  g.latch_exempt = keep;
  g.grid_active = grid_active && !keep;  // conservative: a charge may be running unless F4 has just verified every source off (a Free Power or Dump restore states it from the slot table)
  g.bus_quiet = true;
  g.ownership_ok = true;
  const GateOut o = r1_gate_core(rt, f, g);
  r.allowed_a = o.allowed_a;
  r.reason = o.reason;
  r.allowed = (o.decision == GD_ALLOW) || (o.decision == GD_SIZED && o.allowed_a >= target_a);
  if (!r.allowed && r.reason == kReasonNone) r.reason = R_RAISE_NO_HEADROOM;
  if (o.decision == GD_SIZED && !r.allowed) {
    // a sized step is not a restore (the legacy writer verifies the exact original): it is a refusal, counted, published and logged as one
    rt.c_gate_allowed = rt.c_gate_allowed - 1;
    rt.c_gate_held = rt.c_gate_held + 1;
    rt.gate_decision = GD_HOLD;
    rt.gate_reason = R_RAISE_NO_HEADROOM;
    if (!rt.gate_log_have || elapsed_ms(f.now_ms, rt.gate_log_ms) >= kBusyHoldMs) {
      rt.gate_log_have = true;
      rt.gate_log_ms = f.now_ms;
      r1_event(rt, f.now_ms, "GATE", gate_decision_text(GD_HOLD), "NO_HEADROOM", "only a sized step fits; the legacy restore is all or nothing");
    }
  }
  return r;
}

// A raise of a legacy writer was verified by its reread: the writes are reported (the unexplained-change detector) and the post-raise watch runs for 10 minutes.
inline void r1_legacy_raise_done(R1Runtime &rt, uint32_t now_ms) {
  r1_note_write(rt, now_ms);
  r1_note_raise(rt, now_ms);
  rt.legacy_raises = rt.legacy_raises + 1;
}

// ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
// D4k and round 4 (FW4-10): THE SLOT MODEL (one model for every route that asks "could a charge slot be running?": the TOU editor, the register 244 guard, the Free Power and Dump restores, the re-ticks)
// ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
// Slot i runs from its start time (HHMM, register 250 + i) to the start of slot i + 1; slot 6 wraps to slot 1; a zero-length slot covers nothing. The inverter decides which slot runs from ITS OWN clock, and the
// dongle only knows the NTP time (and, FW3, the offset of the last read of the inverter clock): that clock can lag by seconds to minutes (the documented RTC stalls), so a slot that ENDED a moment ago by the NTP
// time may still run, as one that starts in a moment may already run. Round 2 counted only the second case (kSlotDueSoonS, 300 s ahead); round 4 counts BOTH sides with the same margin, and takes the union with the
// view from the inverter's own time of day when that clock was read at most 90 s ago. A table in which NO slot covers any time (six equal start times) is not a schedule the model can believe: every slot is live.
constexpr int32_t kSlotViewDiffMaxS = 43200;  // an inverter clock offset beyond +-12 hours is not a clock reading (the glue wraps it)

inline int r1_slot_start_min(uint16_t hhmm) {
  const uint16_t hh = (uint16_t) (hhmm / 100u);
  const uint16_t mm = (uint16_t) (hhmm % 100u);
  if (hh > 23 || mm > 59) return -1;
  return (int) (hh * 60u + mm);
}

// ONE view of the six slots at the time of day t (seconds, 0..86399) of ONE clock: bit i = slot i runs, starts within margin_s or ended at most margin_s ago (a zero-length slot covers nothing, starts nothing and
// ended nothing). *any_covers is set when at least one slot has a length (the table covers the day).
inline uint8_t r1_slot_view(const int *start_min, int32_t t, uint32_t margin_s, bool *any_covers) {
  uint8_t m = 0;
  for (uint8_t i = 0; i < kSlotCount; i++) {
    const int32_t s = start_min[i] * 60;
    const int32_t e = start_min[(i + 1) % kSlotCount] * 60;
    if (e == s) continue;
    if (any_covers != nullptr) *any_covers = true;
    const int32_t len = ((e - s) % 86400 + 86400) % 86400;
    const int32_t since_start = ((t - s) % 86400 + 86400) % 86400;
    if (since_start < len) {
      m = (uint8_t) (m | (1u << i));
      continue;
    }
    const int32_t until_start = ((s - t) % 86400 + 86400) % 86400;
    const int32_t since_end = ((t - e) % 86400 + 86400) % 86400;
    if (until_start <= (int32_t) margin_s || since_end <= (int32_t) margin_s) m = (uint8_t) (m | (1u << i));
  }
  return m;
}

// The slots (bit i) that could be running now: the NTP view, and the inverter-clock view when it is known. FAIL CLOSED: 0x3F (every slot) when the table is not trusted (a stale poll cache, an untrusted clock), a time is not
// an HHMM, or no slot covers any time.
inline uint8_t r1_slot_model_mask(bool table_ok, uint16_t minute_of_day, uint8_t second_of_minute, const uint16_t *times, bool inv_ok = false, int32_t inv_diff_s = 0) {
  if (!table_ok || minute_of_day >= 1440 || second_of_minute > 59) return 0x3F;
  int start[kSlotCount];
  for (uint8_t i = 0; i < kSlotCount; i++) {
    start[i] = r1_slot_start_min(times[i]);
    if (start[i] < 0) return 0x3F;
  }
  const int32_t t = (int32_t) minute_of_day * 60 + (int32_t) second_of_minute;
  bool any = false;
  uint8_t m = r1_slot_view(start, t, kSlotDueSoonS, &any);
  if (!any) return 0x3F;
  if (inv_ok && inv_diff_s >= -kSlotViewDiffMaxS && inv_diff_s <= kSlotViewDiffMaxS) m = (uint8_t) (m | r1_slot_view(start, (((t + inv_diff_s) % 86400) + 86400) % 86400, kSlotDueSoonS, nullptr));
  return m;
}

// Does a slot with a charge source RUN now (the model above, so a slot that ended up to 300 s ago or starts within 300 s counts: the Free Power and Dump restores gate their raises on it)? The slot counts when its
// source word has bit 0 or bit 1 set (the slot model of the Dump START). FAIL CLOSED: no trusted clock, or a time that is not an HHMM (hours above 23, minutes above 59), or a table that covers no time, is "a charge slot
// is running". The seconds and the inverter-clock view are optional: the restore sites state the minute only (the margin is five minutes, the minute resolution costs at most 59 s of it).
inline bool r1_grid_slot_running(bool clock_ok, uint16_t minute_of_day, const uint16_t *times, const uint16_t *flags, uint8_t second_of_minute = 0, bool inv_ok = false, int32_t inv_diff_s = 0) {
  if (!clock_ok || minute_of_day >= 1440) return true;
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if (r1_slot_start_min(times[i]) < 0) return true;
  }
  const uint8_t live = r1_slot_model_mask(true, minute_of_day, second_of_minute, times, inv_ok, inv_diff_s);
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if ((live & (1u << i)) != 0 && (flags[i] & 0x0003u) != 0) return true;
  }
  return false;
}

// ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
// D4k: the slot facts (the URM re-tick, the planned stop and the baseline re-tick all need to know which slot runs and which may be re-ticked)
// ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
// The glue fills the live table of the poll cache (slot_time, slot_source, slot_target) and the local time, and sets slot_table_ok only for a fresh, complete cache on a trusted clock. This
// derives, FAIL CLOSED (an unreadable table or an untrusted clock gives nothing):
//   tickable_mask      slot i may be re-ticked now: it does not run, does not start within kSlotDueSoonS and (round 4) did not end within kSlotDueSoonS (bit i);
//   secs_to_slot_end   seconds until the running slot that has a charge source (bit 0 or 1) ends (kSecsUnknown when none);
//   slot_end_epoch     the same as an epoch (0 when unknown);
//   grid_slot_target   the target of the running slot whose Grid bit (bit 0) is set (-1 when none).
// A slot runs from its start time to the start of the next slot; slot 6 wraps to slot 1; a zero-length slot covers nothing (the model of r1_grid_slot_running). A table that covers no time gives nothing (FW4-10).

inline void r1_slot_facts_apply(R1Facts &f) {
  f.tickable_mask = 0;
  f.secs_to_slot_end = kSecsUnknown;
  f.slot_end_epoch = 0;
  f.grid_slot_target = -1;
  if (!f.slot_table_ok || f.minute_of_day >= 1440 || f.second_of_minute > 59) return;
  int start[kSlotCount];
  for (uint8_t i = 0; i < kSlotCount; i++) {
    start[i] = r1_slot_start_min(f.slot_time[i]);
    if (start[i] < 0) return;
  }
  const int t = (int) f.minute_of_day;
  bool any_runs = false;
  for (uint8_t i = 0; i < kSlotCount; i++) {
    const int s = start[i];
    const int e = start[(i + 1) % kSlotCount];
    bool in = false;
    if (e > s) in = t >= s && t < e;
    else if (e < s) in = t >= s || t < e;
    if (in) {
      any_runs = true;
      const int until_end_min = (e - t + 1440) % 1440;  // 1..1439 while the slot runs
      if ((f.slot_source[i] & 0x0003u) != 0 && f.secs_to_slot_end == kSecsUnknown) {
        f.secs_to_slot_end = (uint32_t) until_end_min * 60u - f.second_of_minute;
        f.slot_end_epoch = f.epoch != 0 ? f.epoch + f.secs_to_slot_end : 0u;
      }
      if ((f.slot_source[i] & 0x0001u) != 0 && f.grid_slot_target < 0) f.grid_slot_target = (int16_t) f.slot_target[i];
    } else {
      int until_start_min = (s - t + 1440) % 1440;
      if (until_start_min == 0) until_start_min = 1440;  // a zero-length slot never runs: its start is a day away for this purpose
      const uint32_t secs_to_start = (uint32_t) until_start_min * 60u - f.second_of_minute;
      if (secs_to_start > kSlotDueSoonS) f.tickable_mask = (uint8_t) (f.tickable_mask | (1u << i));
      const int32_t secs_since_end = (((int32_t) t * 60 + (int32_t) f.second_of_minute - (int32_t) e * 60) % 86400 + 86400) % 86400;  // FW4-10: a slot that ended within the margin may still run on a lagging inverter clock: not re-ticked yet
      if (e != s && secs_since_end <= (int32_t) kSlotDueSoonS) f.tickable_mask = (uint8_t) (f.tickable_mask & ~(1u << i));
    }
  }
  if (!any_runs) {  // FW4-10: six equal start times cover nothing: the table is not believed
    f.tickable_mask = 0;
    f.secs_to_slot_end = kSecsUnknown;
    f.slot_end_epoch = 0;
    f.grid_slot_target = -1;
    return;
  }
  // FW5-13 (round 5, part G review VC-10 / F5): the inverter decides from ITS OWN clock, which can lag or lead by minutes (the RTC stalls; the manual sync and, with the automatic sync off, nothing corrects it). The tickable mask is
  // the one fact that lets a re-tick pass WITHOUT counting the battery discharge (FW5-01), so it must not call a slot "not running" that the inverter's own time of day says runs, starts within the margin or ended within it:
  // the slots of the inverter-clock view (the FW3 reading, at most 90 s old) are taken out of it, the union that the editor and the register 244 guard already use (FW4-10).
  if (f.inv_view_ok && f.inv_view_diff_s >= -kSlotViewDiffMaxS && f.inv_view_diff_s <= kSlotViewDiffMaxS) {
    const int32_t t_inv = (((int32_t) f.minute_of_day * 60 + (int32_t) f.second_of_minute + f.inv_view_diff_s) % 86400 + 86400) % 86400;
    f.tickable_mask = (uint8_t) (f.tickable_mask & ~r1_slot_view(start, t_inv, kSlotDueSoonS, nullptr));
  }
}

// ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
// Round 2 (WS-02, owner direction 6): the TOU editor is NOT an unguarded route to grid charging
// ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
// Until round 2 an editor apply (the six apply_manual_slotN scripts) that ticked Grid on the slot that runs now, set register 232 bit 0 while a Grid slot runs, or raised the power or the target of a running Grid slot
// started or raised grid charging AT ONCE with no import test and no 10 minute watch (review WS-02; round 1 recorded it and only added the refusals of WS-01). Now such an apply passes the SAME guard as a guarded start:
// the safe-release gate T_cur on trusted, fresh import data (RK_RETICK_SOURCE for a start, RK_RAISE_TARGET_GRID for a target raise, RK_RAISE_POWER for a power raise: the kinds the recovery manager and the baseline
// re-tick already use), and after a verified allowed raise the post-raise watch runs for 10 minutes (a breach steps register 230 down and, at the floor, calls F4). A refused apply writes NOTHING and the owner is
// told why (r1_editor_hold_text: at most 119 characters, ED-01) and, except for a refused step, to use the guarded start. What does NOT change: editing a slot that does not run now (and does not start within 5 minutes) is
// free (it takes effect at the slot start under the inverter's own behaviour, outside ECCO), a change that only lowers or leaves the charge as it is is free, and the R1 latch refusals of WS-01 stay in front of this.
// The inverter's own display is not an ECCO route: it stays the residual path (the unexplained-change detector reports it afterwards).
//
// "Runs now" is the slot model of the rest of R1 (a slot runs from its start time to the start of the next slot, slot 6 wraps to slot 1, a zero-length slot covers nothing) plus the 300 s margin the baseline
// re-tick uses (kSlotDueSoonS: the inverter's clock may run ahead of this one). FAIL CLOSED: when the poll cache is stale or the clock is not trusted, EVERY slot counts as running.
//
// Round 4 (FW4-03, FW4-10, FW4-11; independent verification of 15 Dec 2026). (1) The apply writes FIELD BY FIELD (register 232, the times, the power, the target, the source word last) and stops at the first failed write,
// so the states in between are real states of the inverter: the guard judges EVERY state of that order (r1_editor_plan_chain) and refuses when the WORST of them would start or raise grid charging without headroom, and an
// allowed worst state starts the watch before the first write (a partial apply can therefore never leave a raise without its watch). (2) "Runs now" is the shared model r1_slot_model_mask: both sides of the 300 s margin
// and the union with the inverter's own time of day. (3) A slot's mode bits (0x04 General, 0x08 Backup, 0x10 Charge) are written by the apply and their effect on grid charging is not characterised: a mode change on a
// live slot is refused. (4) Register 230 of the poll cache is believed only when no ECCO write has happened since two polls ago; otherwise the guard sizes with 185 A.
struct EditorChange {
  uint8_t slot = 0;          // 0..5: the slot the apply writes (registers 250 + slot = its start, 250 + (slot + 1) % 6 = its end, 256 + slot, 268 + slot, 274 + slot)
  uint16_t start_hhmm = 0;
  uint16_t end_hhmm = 0;
  uint16_t power_w = 0;
  uint16_t soc = 0;
  bool src_grid = false;     // the staged charge source includes Grid (bit 0 of the source word)
  bool grid_enable = false;  // register 232 bit 0 after the apply (the staged global grid charge enable)
};

// The slots (bit i) that run now or start within kSlotDueSoonS, from the six start times; 0x3F (all of them) when the time cannot be used.
inline uint8_t r1_live_slot_mask(bool table_ok, uint16_t minute_of_day, uint8_t second_of_minute, const uint16_t *times) {
  if (!table_ok || minute_of_day >= 1440 || second_of_minute > 59) return 0x3F;
  int start[kSlotCount];
  for (uint8_t i = 0; i < kSlotCount; i++) {
    start[i] = r1_slot_start_min(times[i]);
    if (start[i] < 0) return 0x3F;
  }
  const int t = (int) minute_of_day;
  uint8_t m = 0;
  for (uint8_t i = 0; i < kSlotCount; i++) {
    const int s = start[i];
    const int e = start[(i + 1) % kSlotCount];
    bool live = false;
    if (e > s) live = t >= s && t < e;
    else if (e < s) live = t >= s || t < e;
    if (!live) {
      int until_start_min = (s - t + 1440) % 1440;
      if (until_start_min == 0) until_start_min = 1440;  // a zero-length slot never runs: its start is a day away for this purpose
      live = (uint32_t) until_start_min * 60u - second_of_minute <= kSlotDueSoonS;
    }
    if (live) m = (uint8_t) (m | (1u << i));
  }
  return m;
}

// True while a Grid charge slot runs now or starts within 5 minutes (register 232 bit 0 set, a source word with the Grid bit, the slot live). FAIL CLOSED: when the table is not trusted (a stale poll cache, an untrusted
// clock) register 232 is not believed to be off either, and every slot counts as live, so any Grid slot counts.
inline bool r1_grid_charge_live(const R1Facts &f) {
  if (f.slot_table_ok && (f.reg232 & 1u) == 0) return false;
  const uint8_t live = r1_slot_model_mask(f.slot_table_ok, f.minute_of_day, f.second_of_minute, f.slot_time, f.inv_view_ok, f.inv_view_diff_s);
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if ((live & (1u << i)) != 0 && (f.slot_source[i] & 1u) != 0) return true;
  }
  return false;
}

// FW4-10: register 230 of the poll cache is believed only when no ECCO write (any writer: the runtime's own, the legacy ones that report r1_note_write) was made since two polls completed (a poll in flight when the write
// landed may still carry the old word); otherwise the guard takes the worst case, 185 A.
inline bool r1_reg230_cache_ok(const R1Runtime &rt) { return !rt.cache_dirty; }

enum EditorKind : uint8_t { ED_NONE = 0, ED_START = 1, ED_TARGET = 2, ED_POWER = 3 };
struct EditorPlan {
  uint8_t kind = ED_NONE;     // what the apply does to a Grid charge that runs now: nothing, a START (a Grid slot that did not run begins to), a target raise, a power raise
  uint16_t live_a = kMaxCurrentA;
  uint8_t slot = 0;
  int32_t power_old_w = 0;
  int32_t power_new_w = 0;
};

inline EditorPlan r1_editor_plan(const R1Facts &f, const EditorChange &c, bool reg230_ok = true) {
  EditorPlan p;
  p.live_a = (reg230_ok && f.reg230 >= kStepA && f.reg230 <= kMaxCurrentA) ? f.reg230 : (uint16_t) kMaxCurrentA;  // the charge current as the poll cache holds it; unknown (or not believed after an ECCO write) = the worst case
  if (c.slot >= kSlotCount) {  // not a slot: the worst case the model knows
    p.kind = ED_START;
    return p;
  }
  uint16_t time_a[kSlotCount], src_a[kSlotCount], tgt_a[kSlotCount], pow_a[kSlotCount];
  for (uint8_t i = 0; i < kSlotCount; i++) {
    time_a[i] = f.slot_time[i];
    src_a[i] = f.slot_source[i];
    tgt_a[i] = f.slot_target[i];
    pow_a[i] = f.slot_power[i];
  }
  time_a[c.slot] = c.start_hhmm;
  time_a[(c.slot + 1) % kSlotCount] = c.end_hhmm;
  pow_a[c.slot] = c.power_w;
  tgt_a[c.slot] = c.soc;
  src_a[c.slot] = (uint16_t) ((src_a[c.slot] & 0xFFFEu) | (c.src_grid ? 1u : 0u));
  const uint8_t live_b = r1_slot_model_mask(f.slot_table_ok, f.minute_of_day, f.second_of_minute, f.slot_time, f.inv_view_ok, f.inv_view_diff_s);
  const uint8_t live_a = r1_slot_model_mask(f.slot_table_ok, f.minute_of_day, f.second_of_minute, time_a, f.inv_view_ok, f.inv_view_diff_s);
  uint8_t run_b = 0, run_a = 0;
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if ((f.slot_source[i] & 1u) != 0 && (live_b & (1u << i)) != 0 && (f.reg232 & 1u) != 0) run_b = (uint8_t) (run_b | (1u << i));
    if ((src_a[i] & 1u) != 0 && (live_a & (1u << i)) != 0 && c.grid_enable) run_a = (uint8_t) (run_a | (1u << i));
  }
  if (run_a == 0) return p;  // no Grid charge can run now after the apply: nothing starts or rises (a lowering, a slot that does not run now, Grid off)
  const uint8_t fresh = (uint8_t) (run_a & (uint8_t) ~run_b);
  if (fresh != 0) {  // a Grid slot that did not charge before (not ticked, not live, or the global enable was off) can now
    p.kind = ED_START;
    for (uint8_t i = 0; i < kSlotCount; i++) {
      if ((fresh & (1u << i)) != 0) {
        p.slot = i;
        break;
      }
    }
    return p;
  }
  for (uint8_t i = 0; i < kSlotCount; i++) {  // the same Grid slots charge before and after: a raise of a target (charging can resume at the live current) or of a power
    if ((run_a & (1u << i)) == 0) continue;
    if (tgt_a[i] > f.slot_target[i]) {
      p.kind = ED_TARGET;
      p.slot = i;
      return p;
    }
  }
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if ((run_a & (1u << i)) != 0 && pow_a[i] > f.slot_power[i] && (int32_t) pow_a[i] - (int32_t) f.slot_power[i] > (int32_t) p.power_new_w - (int32_t) p.power_old_w) {
      p.kind = ED_POWER;
      p.slot = i;
      p.power_old_w = (int32_t) f.slot_power[i];
      p.power_new_w = (int32_t) pow_a[i];
    }
  }
  return p;
}

// FW4-03: the worst state of the apply's WRITE ORDER. The apply writes register 232, then the times (slots 1..5: start and end in one write; slot 6: its start register 255, then register 250), then the power, then the
// target, then the source word. Every one of those states is a real state of the inverter until the next write lands (or for ever when a later write fails: the apply stops at the first failure and does not retry).
// This evaluates the plan of EACH state against the live table and returns the one that would add the most grid import; *from_prefix says that it is a step before the last. A state in which nothing starts or rises
// is ED_NONE; the final state is always one of the candidates, and on a tie it wins (a refusal then names the apply itself, not a step of it).
inline int32_t r1_editor_plan_delta_w(const EditorPlan &p) {
  if (p.kind == ED_START || p.kind == ED_TARGET) return charger_ac_w(p.live_a);
  if (p.kind == ED_POWER) return delta_ac_w(RK_RAISE_POWER, p.live_a, 0, p.power_old_w, p.power_new_w, true);
  return 0;
}

inline EditorPlan r1_editor_plan_chain(const R1Facts &f, const EditorChange &c, bool reg230_ok, bool *from_prefix) {
  if (from_prefix != nullptr) *from_prefix = false;
  EditorPlan worst = r1_editor_plan(f, c, reg230_ok);
  if (c.slot >= kSlotCount) return worst;
  int32_t worst_d = r1_editor_plan_delta_w(worst);
  EditorChange cur;
  cur.slot = c.slot;
  cur.start_hhmm = f.slot_time[c.slot];
  cur.end_hhmm = f.slot_time[(c.slot + 1) % kSlotCount];
  cur.power_w = f.slot_power[c.slot];
  cur.soc = f.slot_target[c.slot];
  cur.src_grid = (f.slot_source[c.slot] & 1u) != 0;
  cur.grid_enable = (f.reg232 & 1u) != 0;
  auto consider = [&]() {
    const EditorPlan q = r1_editor_plan(f, cur, reg230_ok);
    const int32_t d = r1_editor_plan_delta_w(q);
    if (q.kind != ED_NONE && (worst.kind == ED_NONE || d > worst_d)) {
      worst = q;
      worst_d = d;
      if (from_prefix != nullptr) *from_prefix = true;
    }
  };
  cur.grid_enable = c.grid_enable;  // 1: register 232
  consider();                       // the only write that can start a charge BEFORE the times, and the times (or the source word) may take it away again
  cur.start_hhmm = c.start_hhmm;    // 2: the times
  if (c.slot != kSlotCount - 1) {
    cur.end_hhmm = c.end_hhmm;      // slots 1..5 write the start and the end in one write
  } else {
    consider();                     // slot 6 writes its own start (register 255) first and its end (register 250) after it: the state in between is real
    cur.end_hhmm = c.end_hhmm;
  }
  cur.power_w = c.power_w;          // 3: the power
  cur.soc = c.soc;                  // 4: the target
  consider();                       // the state before the source word: a power or a target write can only ADD to what the writes before made (it cannot undo a raise), so this one state stands for the times, the power and the target steps
  return worst;                     // 5: the source word is the final state, already the first candidate
}

// The guard: true = the apply is REFUSED (nothing may be written; rt.editor_held is set and rt.editor_reason says why), false = it may go on (rt.editor_raise_pending tells the apply to start the watch). Evaluated
// by the apply script's admission, last of its conjunction, once per press. mode_bits is the staged mode word (bits 2..4 of the source word: 0x04 General, 0x08 Backup, 0x10 Charge, 0 none); -1 = not stated. The reason
// is the gate's (or kEditorModeChange, kEditorModeOutside, kEditorSourceOutside); bit 7 of rt.editor_reason says that a STEP of the write order was refused, not the final state (r1_editor_hold_text reads both). gen_bit (FW6-04) is the staged Generator
// source bit (1 = the staged source is Generator or Grid + Generator, 0 = not, -1 = not stated).
inline bool r1_editor_hold(R1Runtime &rt, const R1Facts &f, uint8_t slot, int start_hhmm, int end_hhmm, int power_w, int soc, bool src_grid, bool grid_enable, int mode_bits = -1, int gen_bit = -1) {
  rt.editor_raise_pending = false;
  rt.editor_held = false;
  rt.editor_prefix = false;
  if (mode_bits >= 0 && slot < kSlotCount) {  // FW4-11: a mode change on a slot that could be running is refused until its effect on grid charging has been characterised
    const uint16_t new_mode = (uint16_t) mode_bits & 0x001Cu;
    if (new_mode != (f.slot_source[slot] & 0x001Cu)) {
      // FW5-03 (round 5, part G review VC-03 / F3): "could be running" is judged BEFORE the apply and AFTER it. An apply that moves the slot over the present time (its start or the next slot's start, which is its end) and changes the mode at
      // the same time made the slot run with the new, uncharacterised mode (FW4-11 looked at the old times only: probe P1c).
      uint16_t time_a[kSlotCount];
      for (uint8_t i = 0; i < kSlotCount; i++) time_a[i] = f.slot_time[i];
      time_a[slot] = (uint16_t) start_hhmm;
      time_a[(slot + 1) % kSlotCount] = (uint16_t) end_hhmm;
      const uint8_t live_before = r1_slot_model_mask(f.slot_table_ok, f.minute_of_day, f.second_of_minute, f.slot_time, f.inv_view_ok, f.inv_view_diff_s);
      const uint8_t live_after = r1_slot_model_mask(f.slot_table_ok, f.minute_of_day, f.second_of_minute, time_a, f.inv_view_ok, f.inv_view_diff_s);
      if (((live_before | live_after) & (1u << slot)) != 0) {
        rt.editor_held = true;
        rt.editor_reason = kEditorModeChange;
        r1_event(rt, f.now_ms, "EDITOR", "MODE_CHANGE_ON_LIVE_SLOT", "HELD", "a TOU apply that changes the mode bits of a slot that could be running was refused; nothing written");
        return true;
      }
      // FW5-03: a mode that is not 0 is outside the domain of the saved profile (it can only be saved with mode bits 0): on ANY slot, live or not, it made every later RESTORE_PROFILE end BLOCKED_LIVE_OUT_OF_DOMAIN (the editor is
      // refused under the latch, so ACCEPT or the inverter display was the only way out: probes P2 and P5). A change BACK to mode 0 (towards the profile) is free on a slot that does not run.
      if (new_mode != 0) {
        rt.editor_held = true;
        rt.editor_reason = kEditorModeOutside;
        r1_event(rt, f.now_ms, "EDITOR", "MODE_OUTSIDE_PROFILE", "HELD", "a TOU apply that sets a mode outside the saved profile (it requires mode None) was refused; nothing written");
        return true;
      }
    }
  }
  // FW6-04 (round 6, part H review VF-04): the same domain rule for the Generator source bit. The saved profile can only be saved with source words 0 or 1, so a Generator bit on ANY slot made every later RESTORE_PROFILE end
  // BLOCKED_LIVE_OUT_OF_DOMAIN while the editor is refused under the latch (probe p_d: Grid + Generator on a slot that does not run, F4 left 0x0002). The apply that INTRODUCES the bit is refused on every slot; keeping a bit that is already set
  // and clearing it (towards the profile) stay free.
  if (gen_bit == 1 && slot < kSlotCount && (f.slot_source[slot] & 0x0002u) == 0) {
    rt.editor_held = true;
    rt.editor_reason = kEditorSourceOutside;
    r1_event(rt, f.now_ms, "EDITOR", "SOURCE_OUTSIDE_PROFILE", "HELD", "a TOU apply that sets the Generator charge source (outside the saved profile: Grid or None only) was refused; nothing written");
    return true;
  }
  EditorChange c;
  c.slot = slot;
  c.start_hhmm = (uint16_t) start_hhmm;
  c.end_hhmm = (uint16_t) end_hhmm;
  c.power_w = (uint16_t) power_w;
  c.soc = (uint16_t) soc;
  c.src_grid = src_grid;
  c.grid_enable = grid_enable;
  bool prefix = false;
  const EditorPlan p = r1_editor_plan_chain(f, c, r1_reg230_cache_ok(rt), &prefix);
  if (p.kind == ED_NONE) return false;
  GateIn g;
  g.live_a = p.live_a;
  g.grid_active = true;
  g.bus_quiet = true;
  g.ownership_ok = true;
  if (p.kind == ED_START) {
    g.kind = RK_RETICK_SOURCE;
  } else if (p.kind == ED_TARGET) {
    g.kind = RK_RAISE_TARGET_GRID;
  } else {
    g.kind = RK_RAISE_POWER;
    g.power_old_w = p.power_old_w;
    g.power_new_w = p.power_new_w;
  }
  const GateOut o = r1_gate_core(rt, f, g);
  if (o.decision == GD_ALLOW) {
    rt.editor_raise_pending = true;  // the watch starts BEFORE the first write (r1_editor_commit), so a partial apply can never leave a raise without it
    r1_event(rt, f.now_ms, "EDITOR", "RAISE_ALLOWED", p.kind == ED_START ? "START" : p.kind == ED_TARGET ? "TARGET" : "POWER",
             prefix ? "a step of a TOU apply raises grid charging on a running slot: the 10 minute watch follows" : "a TOU apply raises grid charging on a running slot: the 10 minute watch follows");
    return false;
  }
  rt.editor_held = true;
  rt.editor_prefix = prefix;
  rt.editor_reason = (uint8_t) ((o.reason != kReasonNone ? o.reason : (uint8_t) R_RAISE_NO_HEADROOM) | (prefix ? 0x80u : 0u));
  char rn[40];
  r1_reason_name((uint8_t) (rt.editor_reason & 0x7Fu), rn, sizeof(rn));
  r1_event(rt, f.now_ms, "EDITOR", "RAISE_HELD", rn,
           prefix ? "a step of a TOU apply would start or raise grid charging on a running slot; the apply was refused; nothing written" : "a TOU apply that would start or raise grid charging on a running slot was refused; nothing written");
  return true;
}

// The apply script's first lambda after the admission: an allowed raise starts the post-raise watch (r1_legacy_raise_done also reports the writes to the unexplained-change detector).
inline void r1_editor_commit(R1Runtime &rt, uint32_t now_ms) {
  if (!rt.editor_raise_pending) return;
  rt.editor_raise_pending = false;
  r1_legacy_raise_done(rt, now_ms);
}

// The apply script's refusal branch: true once after the guard refused (and clears the mark), so the owner text is the guard's and not the generic one.
inline bool r1_editor_take_hold(R1Runtime &rt) {
  const bool h = rt.editor_held;
  rt.editor_held = false;
  return h;
}

// The owner text of a refusal (plain ASCII): what was refused, why, that nothing was written and (except for a refused STEP) the way on. reason is rt.editor_reason (bit 7 = a step of the write order).
// ED-01 (isolated Home Assistant, lane H2): the Home Assistant TOU editor copies only the FIRST 120 CHARACTERS of this text into its result (fw_result[:120]); the sentences of FW2 and FW4 were 166 to 199
// characters long, so the owner read a cut-off fragment. Every text is now AT MOST 119 CHARACTERS (a harness check pins it for all four reasons, both kinds and the mode change, and that the HA cut keeps the
// whole sentence). What stays in the 119: REJECTED, that it raises grid charging on a running slot (or changes the mode of one), the reason, "nothing written" and, except for a refused STEP, "Use the guarded
// start". What was shortened or dropped (the room does not exist: even refusal + what it raises + the shortest reason + "nothing written" + the full "Use the guarded Gentle or Free Power start" is 136 characters):
// "start or raise" reads "raises", "Edit it when it is not running, or use the guarded Gentle or Free Power start" reads "Use the guarded start", a refused step carries no pointer, and the reasons lost their articles.
inline void r1_editor_hold_text(uint8_t reason_coded, char *buf, size_t cap) {
  const bool prefix = (reason_coded & 0x80u) != 0;
  const uint8_t reason = (uint8_t) (reason_coded & 0x7Fu);
  TextOut t(buf, cap > 200 ? 200 : cap);
  if (reason == kEditorModeChange) {
    t.add("REJECTED - would change the mode of a running slot (effect on charging unknown); nothing written. Use the guarded start");
    return;
  }
  if (reason == kEditorModeOutside) {  // FW5-03
    t.add("REJECTED - this mode is outside the saved profile (it needs mode None) and would block a restore; nothing written");
    return;
  }
  if (reason == kEditorSourceOutside) {  // FW6-04
    t.add("REJECTED - a Generator source is outside the saved profile (Grid or None) and would block a restore; nothing written");
    return;
  }
  t.add(prefix ? "REJECTED - a step of this apply raises grid charging on a running slot (" : "REJECTED - raises grid charging on a running slot (");
  switch (reason) {
    case R_RAISE_CT_UNTRUSTED: t.add("import/battery not fresh"); break;
    case R_RAISE_NO_HEADROOM: t.add("no import headroom"); break;
    case R_F4_LATCHED: t.add("recovery latch set"); break;
    default: t.add("safe-release gate"); break;
  }
  t.add(prefix ? "); nothing written" : "); nothing written. Use the guarded start");
}

// The telemetry freshness rule of the lease engine (a reading was taken at most 90 s ago; 0 = never taken), restated in this namespace so that the glue of the R1 tick names no ecco_gentle symbol
// (the fallback harness compiles the interval, and that harness models no ecco_gentle).
constexpr uint32_t kReadingFreshMs = 90000;
inline bool r1_reading_fresh(uint32_t now_ms, uint32_t last_ms) { return last_ms != 0u && elapsed_ms(now_ms, last_ms) <= kReadingFreshMs; }
// FW4-02: the battery output power reading that a start counts must be young (kBatteryFreshMs: it comes from the same telemetry frame as the grid CT, whose newest sample may be at most 20 s old for a raise).
inline bool r1_battery_fresh(uint32_t now_ms, uint32_t last_ms) { return last_ms != 0u && elapsed_ms(now_ms, last_ms) <= kBatteryFreshMs; }

// OP-09 (contract 4.3): a PLANNED stop at the plan target applies only when the plan target is BELOW the running Grid slot's own target (else the slot itself ends the charge at the
// target and the lease ends normally). Fail closed: an unknown slot (no table, no clock, nothing running with a Grid bit) is "does not apply" and the lease ends normally.
inline bool r1_planned_stop_applies(const R1Facts &f) { return f.slot_table_ok && f.grid_slot_target >= 0 && f.plan_target != 0 && (int) f.grid_slot_target > (int) f.plan_target; }

// STOP AT TARGET (architecture 4.3, OP-09): once per second while a Gentle lease is ACTIVE. When the battery has met the plan target for kTargetStopDebounceS seconds, the planned stop applies
// and nothing else owns the machine, F4 is asked ONCE for this lease with the PLANNED reason TARGET_REACHED (no latch, no episode: the cleared Grid bits the saved profile ticks are owed
// back as the baseline re-tick). The lease itself ends through its own, gated end (the gate refuses the register 230 raise while F4 runs and asks again). Returns true when F4 was asked.
//
// fw25 (D7, owner roadmap AUTO_DUMP_SURPLUS_FIRST.md 1.2 and 4.4): THE LEASE'S OWN END USED TO BEAT THIS STOP. The lease's tick (every 15 s) ends the lease as soon as it reads the SOC at the plan target
// (R_END_TARGET_REACHED); gentle_active then turns false and the debounce above starts over, so the planned stop was never asked while the 20 s were counting and the slot (Grid tick, target above the plan's)
// went on charging. Now the lease HOLDS that one end (r1_target_stop_wait, called by the lease's tick) from the first second of a continuous stay at the target until F4 is VERIFIED or kTargetStopWaitS (60 s of that stay) have passed (at most kTargetHoldMaxTicks lease ticks in all, FW-R7),
// whichever comes first. Every other end (the owner's END, the lease timer, lost telemetry, a lost plan, a latch or recovery episode) is untouched. Not verified in time: the lease ends exactly as before and an
// event is written once ("NOT_VERIFIED"); F4 itself carries on and an F4 that stays UNCONFIRMED raises its existing owner alert. Where the planned stop does not apply (plan target at or above the slot's own
// target, an unknown slot, no clock) nothing is held at all.
inline bool r1_target_stop_verified(const R1Runtime &rt) {
  return rt.target_stop_done && !f4_pending(rt.urm.f4) && rt.urm.f4.state == F4_VERIFIED && rt.urm.f4.reason == F4R_TARGET_REACHED;
}
// fw25 review fixes (FW-R1, FW-R2, FW-R5, FW-R7). One stay at the target holds the lease for 60 s at the latest and one lease for 16 lease ticks in all, whatever happens; no gate, latch or lock is touched:
//   FW-R1  the slot table of the poll cache is unknown for about 6 s of every 60 s (slot_table_ok is false while the settings poll runs). A lease tick that fell in that window saw "the stop does not apply"
//          and ended the lease before the 20 s were over. The runtime now REMEMBERS, for the open lease, that the stop applied on the last FRESH table (r1_target_remember, once a second, same plan target,
//          at most kTargetAppliesMemoryMs old); the wait may use that memory while the table is briefly unknown. A fresh table that says "does not apply" is believed at once. The stop itself is still
//          asked only on a FRESH table (r1_target_stop_tick uses r1_planned_stop_applies, never the memory).
//   FW-R2  the 1 s pass notes the target as seen; a battery frame that lands between its last pass and the lease's 15 s tick was missed, and nothing waited. The lease tick itself now notes the target as
//          seen (r1_target_stop_mark) just before it asks the wait, from the same facts.
//   FW-R5  the 60 s bound was first counted from the FIRST second of the lease at which the target was seen, kept while a reading flaps, so that a flapping reading could not hold the lease for ever.
//   FW-R7  ... but that clock was never restarted: one early reading at the target followed by a dip of about 45 s or more used the 60 s up, and when the battery really arrived the lease ended at once and D7
//          was back (reproduced with dips of 55, 70 and 300 s). Now the 60 s count only a CONTINUOUS stay at the target: target_wait_start_ms is cleared when the reading leaves the target (a reading below it,
//          or no fresh reading), so the next sighting starts a new stay with its own 60 s. The total is bounded by lease ticks instead of seconds, which is what costs charging beyond the target:
//            * one stay holds the lease for at most 60 s (the clock of the stay; it also ends at once when the plan target changes, the stop is verified, a latch or episode starts, the lease is locked or the
//              slot table says the stop does not apply);
//            * one LEASE holds it for at most kTargetHoldMaxTicks (16) lease ticks in all. r1_target_stop_mark counts EVERY lease tick that read the battery at the target (once per 15 s tick, before the wait
//              is asked, never reset inside the lease, saturating at 255); r1_target_stop_wait answers false from the 17th such tick on. Held ticks never exceed counted ticks, so the lease is never held for more
//              than 16 x 15 s = 4 minutes beyond its first end at the target, whatever the reading does (dips of any length cost nothing, because the ticks below the target are not counted: the lease just goes on
//              as it always did while the battery is below the target). The counter is cleared only when the lease closes;
//            * a wait that ran out unverified (the 60 s of a stay, or the 16 ticks) is written once as the NOT_VERIFIED event and is over for the lease: a later stay does not wait again.
constexpr uint32_t kTargetAppliesMemoryMs = 90000;
constexpr uint8_t kTargetHoldMaxTicks = 16;
inline bool r1_planned_stop_applies_or_remembered(const R1Runtime &rt, const R1Facts &f) {
  if (r1_planned_stop_applies(f)) return true;
  if (f.slot_table_ok) return false;  // a fresh table that says "no" is believed at once
  return rt.target_applies_have && f.plan_target != 0 && rt.target_applies_plan == f.plan_target && elapsed_ms(f.now_ms, rt.target_applies_ms) <= kTargetAppliesMemoryMs;
}
inline void r1_target_remember(R1Runtime &rt, const R1Facts &f) {
  if (!f.gentle_active) {
    rt.target_applies_have = false;
    return;
  }
  if (r1_planned_stop_applies(f)) {
    rt.target_applies_have = true;
    rt.target_applies_ms = f.now_ms;
    rt.target_applies_plan = f.plan_target;
  } else if (f.slot_table_ok) {
    rt.target_applies_have = false;
  }
}
inline void r1_target_note_seen(R1Runtime &rt, const R1Facts &f) {
  if (!rt.target_seen) {
    rt.target_seen = true;
    rt.target_seen_ms = f.now_ms;
  }
  if (!rt.target_wait_have || rt.target_wait_plan != f.plan_target) {
    rt.target_wait_have = true;
    rt.target_wait_start_ms = f.now_ms;
    rt.target_wait_plan = f.plan_target;
  }
}
// The lease tick has just read the battery at the plan target (its own, fresh reading): count the tick (FW-R7: the lease's budget of held ticks), write the NOT_VERIFIED event when the stay is already 60 s old
// (FW-R10) and note the target as seen now, so the wait below does not depend on the 1 s pass having seen the same frame. The tick is counted, and the 60 s event written, even when the stop was already asked
// (the bound of 16 ticks holds whatever the state of the stop); the stay is noted only before it.
inline void r1_target_stop_mark(R1Runtime &rt, const R1Facts &f) {
  if (!f.gentle_active || f.gentle_locked || f.plan_target == 0) return;
  if (rt.target_hold_ticks < 255) rt.target_hold_ticks++;
  if (rt.target_hold_ticks > kTargetHoldMaxTicks && !rt.target_stop_noted && !r1_target_stop_verified(rt) && r1_planned_stop_applies_or_remembered(rt, f)) {
    rt.target_stop_noted = true;
    r1_event(rt, f.now_ms, "F4", "TARGET_REACHED", "NOT_VERIFIED", "planned stop not verified after 16 lease ticks at the target: the lease ends as before");
  }
  // fw25 (FW-R10): the stay at the target is already 60 s old when this lease tick reads it. Only the 1 s pass used to write the 60 s event, so when the lease tick was the first to see the 60 s (the stay was opened by
  // the mark itself, or the pass had not run yet in that second) the wait answered false, the lease ended, the next pass cleared the state and no event was ever written. The tick writes it now, from the same facts
  // and under the same conditions as the pass (same plan target, the stop applies or is remembered, not verified, not noted yet); the wait below is not changed, so the lease ends exactly as before.
  if (!rt.target_stop_noted && rt.target_wait_have && rt.target_wait_plan == f.plan_target && elapsed_ms(f.now_ms, rt.target_wait_start_ms) >= kTargetStopWaitS * 1000u && !r1_target_stop_verified(rt) &&
      r1_planned_stop_applies_or_remembered(rt, f)) {
    rt.target_stop_noted = true;
    r1_event(rt, f.now_ms, "F4", "TARGET_REACHED", "NOT_VERIFIED", "planned stop not verified within 60 s of one stay (seen by the lease tick): the lease ends as before");
  }
  // fw25 (P96FW-3): the plan target changed AFTER the planned stop was asked (the new target is still at or below the battery level). The stay of the old target is no stay of the new one and the mark returns
  // below before it opens a new one, so the wait ends here (target_wait_plan no longer matches the plan target) with the stop asked and not verified; the 1 s pass and the 60 s section above need the same
  // plan target, so no event was ever written for that end. It is written here now, once, under the same conditions as the other events (not verified, not noted yet); under a recovery latch or episode the
  // recovery machine owns the stop and no event is written. The wait itself is not changed: the lease ends exactly as before (diagnostic only; F4 carries on and keeps its own alert).
  if (rt.target_stop_done && !rt.target_stop_noted && rt.target_wait_plan != f.plan_target && !r1_target_stop_verified(rt) && !urm_latch(rt.urm) && rt.urm.stage == UST_IDLE) {
    rt.target_stop_noted = true;
    r1_event(rt, f.now_ms, "F4", "TARGET_REACHED", "NOT_VERIFIED", "planned stop not verified: the plan target changed after it was asked, the lease ends as before");
  }
  // fw25 (P96FW-5): the stop was asked and a FRESH slot table then says that it no longer applies (for example the settings poll read the Grid source off after F4 cleared it and before F4 verified, or the slot's own
  // target fell to the plan target). The wait answers no at once (r1_target_stop_wait asks the same question first) and the lease ends with the stop asked and not verified; none of the events above covers it.
  // Written here now, once, with the same conditions as the plan-change event (not verified, not noted yet, no recovery latch or episode). A table that is only unknown for a moment is still believed through its
  // memory (r1_planned_stop_applies_or_remembered) and writes nothing. The wait is not lengthened: the lease ends exactly as before (diagnostic only).
  if (rt.target_stop_done && !rt.target_stop_noted && !r1_target_stop_verified(rt) && !urm_latch(rt.urm) && rt.urm.stage == UST_IDLE && !r1_planned_stop_applies_or_remembered(rt, f)) {
    rt.target_stop_noted = true;
    r1_event(rt, f.now_ms, "F4", "TARGET_REACHED", "NOT_VERIFIED", "planned stop not verified: the slot table says the stop no longer applies, the lease ends as before");
  }
  if (rt.target_stop_done) return;
  r1_target_note_seen(rt, f);
}
inline bool r1_target_stop_wait(const R1Runtime &rt, const R1Facts &f) {
  if (!f.gentle_active || f.gentle_locked) return false;
  if (!r1_planned_stop_applies_or_remembered(rt, f)) return false;  // (a stay at the target is open exactly when target_wait_have is set: it is set and cleared together with target_seen)
  if (urm_latch(rt.urm) || rt.urm.stage != UST_IDLE) return false;
  if (rt.target_stop_noted || rt.target_hold_ticks > kTargetHoldMaxTicks) return false;  // FW-R7: the wait of this lease is over (it ran out unverified once, or 16 lease ticks were held)
  if (!rt.target_wait_have || rt.target_wait_plan != f.plan_target || elapsed_ms(f.now_ms, rt.target_wait_start_ms) >= kTargetStopWaitS * 1000u) return false;
  return !r1_target_stop_verified(rt);
}
inline bool r1_target_stop_tick(R1Runtime &rt, const R1Facts &f) {
  r1_target_remember(rt, f);
  if (!f.gentle_active) {
    rt.target_wait_have = false;
    rt.target_hold_ticks = 0;
    rt.target_stop_done = false;
    rt.target_stop_noted = false;
    rt.target_seen = false;
    return false;
  }
  if (rt.target_seen && !rt.target_stop_noted && r1_planned_stop_applies_or_remembered(rt, f) && rt.target_wait_have && rt.target_wait_plan == f.plan_target &&
      elapsed_ms(f.now_ms, rt.target_wait_start_ms) >= kTargetStopWaitS * 1000u && !r1_target_stop_verified(rt)) {
    rt.target_stop_noted = true;
    r1_event(rt, f.now_ms, "F4", "TARGET_REACHED", "NOT_VERIFIED", "planned stop not verified in 60 s: the lease ends as before");
  }
  if (rt.target_stop_done) return false;
  if (!f.soc_ok || f.plan_target == 0 || f.soc < f.plan_target) {
    rt.target_wait_have = false;  // FW-R7: the stay at the target is over: the next sighting starts a new stay with its own 60 s
    rt.target_seen = false;
    return false;
  }
  r1_target_note_seen(rt, f);
  if (elapsed_ms(f.now_ms, rt.target_seen_ms) < kTargetStopDebounceS * 1000u) return false;
  if (urm_latch(rt.urm) || f4_pending(rt.urm.f4) || rt.urm.stage != UST_IDLE) return false;
  if (!r1_planned_stop_applies(f)) return false;
  rt.target_stop_done = true;
  r1_event(rt, f.now_ms, "F4", "TARGET_REACHED", "REQUESTED", "plan target met below the slot target: planned stop");
  r1_planned_stop(rt, f, F4R_TARGET_REACHED);
  return true;
}

// ---------------------------------------------------------------------------------------------------------------------
// fw25 (RR1): THE BOUNDED RE-RAISE after a forced decrease (owner roadmap, T5 of 23 Dec 2026).
// What T5 showed: one kettle forced ONE decrease (60 A to 25 A) and the commanded current stayed at 25 A for the minute that followed. What the code does (read first): the plan's request still
// reaches the lease every 5 minutes and check_request() accepts a RAISE (dwell 10 minutes after the last write, at most 40 A a write, the ordinary budget), judged once more by the safe-release
// gate at the moment of the write. So a way back up exists; what it lacked is any proof that the load has really gone: it climbed (at the dwell) into whatever the house was doing that minute, and a
// load that cycles (an oven, a kettle used twice) then spent the three forced decreases of the lease and left the charge at its floor for the night.
// The rule below acts only on a plan raise after at least one forced decrease in the lease; nothing is changed where no decrease happened (the ordinary path is exactly as before), no new
// write path exists, the plan's request, the staged maximum, the original current, register 210 and the plan ceiling still bound the request in check_request(), and the protective answer, the owner's
// END, the stop machine and every end of the lease still run first and unchanged. It ADDS conditions, and it CUTS a raise that the ordinary rule would refuse as too large (more than 40 A above the
// current: Home Assistant already keeps its request within +40 A) to a step that is accepted (review FW-R4). Budget: every step is one of the 8 ordinary changes of the lease and the dwell keeps steps
// 10 minutes apart, so a full climb from 25 A to 185 A (eight steps of 20 A) takes at least 80 minutes and spends the whole ordinary budget; protection (the forced decreases) does not use that budget:
//   * STABLE: the import (the larger of the 30 s mean and the latest sample), plus what the next step would add (rise_w), plus kReraiseMarginW (1,000 W, on top of the gate's own 500 W), must have stayed
//     at or under the lease's latched import ceiling (the possibly lowered one) on kReraiseStableTicks (20) consecutive 15 s ticks (300 s), with a fresh CT, and counted only from kReraiseSettleS (90 s)
//     after the last write of register 230. Any tick that fails the test, a stale CT or a new write starts the count again: never straight after a decrease.
//   * SMALL: the request is at most kReraiseStepA (20 A) above the current in force (the ordinary slew is 40 A) and never above the plan's request.
//   * FW-R3 (review): a forced decrease goes down to the PROTECTIVE floor, which may sit below the plan's own floor (the staged minimum raised by the plan's floor: check_request refuses any request below it,
//     BELOW_FLOOR). A step of 20 A that stays under the plan's floor would be refused on every plan and the charge would stay low all night. So the step is at least the floor (rounded up to 5 A):
//     min(plan, max(current + 20 A, floor)); and a step that would then be more than the ordinary slew (40 A) above the current cannot be made at all (the ordinary rule refuses it too): r1_reraise_target()
//     gives 0 and, since FW-R9 (below), the plan's own request goes to that rule, which refuses it and logs the reason.
// Not stable yet (and a step can be made): no request is made at all (0); the plan is not marked as judged, so the next tick asks again.
// FW-R9 (review of the second round): a step that CANNOT be made (the step the plan needs, up to its own minimum, is more than the ordinary 40 A above the current: a forced decrease that landed far below a high plan floor) used to be
// answered with "no request" for ever: the plan stayed unjudged and nothing, in the status or the log, said why the charge stayed low. Now the plan's OWN request is passed on to check_request(), exactly as before
// the re-raise rule existed: the ordinary rule refuses it (the slew limit of 40 A; the dwell and the other rules may refuse it first), writes nothing, judges the plan and logs its reason, as the old firmware did.
// Nothing can be written by this: r1_reraise_target() returns 0 for a raise ONLY when plan - current is more than the slew (to is at most the plan, and a step of at most 40 A is returned), and the ordinary rule
// accepts no raise of more than 40 A. No other behaviour changes: every step that can be made is asked as before, only after the 300 s of margin.
// ---------------------------------------------------------------------------------------------------------------------
constexpr uint8_t kReraiseStableTicks = 20;
constexpr int32_t kReraiseMarginW = 1000;
constexpr uint16_t kReraiseStepA = 20;
constexpr uint32_t kReraiseSettleS = 90;
inline constexpr uint8_t r1_reraise_track(uint8_t ok_ticks, bool ct_ok, int32_t mean_w, int32_t latest_w, uint32_t ceiling_w, int32_t rise_w, uint32_t since_write_s) {
  if (!ct_ok || since_write_s < kReraiseSettleS) return 0;
  const int64_t est = mean_w > latest_w ? (int64_t) mean_w : (int64_t) latest_w;
  if (est + (int64_t) rise_w + (int64_t) kReraiseMarginW > (int64_t) ceiling_w) return 0;
  return ok_ticks < 255 ? (uint8_t) (ok_ticks + 1) : (uint8_t) 255;
}
constexpr uint16_t kReraiseSlewA = 40;  // ecco_gentle::kSlewA, the ordinary limit of one raise (pinned equal by the fw25 harness)
// The value the next re-raise would ask (0 = none can be made): for a plan RAISE only, min(plan, max(current + 20 A, floor rounded up to 5 A)), and none when that is more than the ordinary slew above the current.
inline constexpr uint16_t r1_reraise_target(uint16_t plan_request_a, uint16_t v_a, uint16_t floor_a) {
  if (plan_request_a <= v_a) return 0;
  const uint16_t floor_up = (uint16_t) ((floor_a + 4u) / 5u * 5u);
  const uint16_t step_up = (uint16_t) (v_a + kReraiseStepA);
  const uint16_t want = step_up > floor_up ? step_up : floor_up;
  const uint16_t to = plan_request_a < want ? plan_request_a : want;
  return (uint16_t) (to - v_a) > kReraiseSlewA ? (uint16_t) 0 : to;
}
// floor_a: the effective floor of the ordinary rule, ecco_gentle::effective_floor(staged minimum, plan floor).
inline constexpr uint16_t r1_reraise_request(uint16_t plan_request_a, uint16_t v_a, uint8_t forced_writes, uint8_t ok_ticks, uint16_t floor_a) {
  if (forced_writes == 0 || plan_request_a <= v_a) return plan_request_a;  // no forced decrease in this lease, or not a raise: the plan's request goes to check_request() as before
  const uint16_t to = r1_reraise_target(plan_request_a, v_a, floor_a);
  if (to == 0) return plan_request_a;                                      // FW-R9: no step can be made (more than the ordinary slew above the current): the plan's own request is refused by the ordinary rule, with its reason logged
  if (ok_ticks < kReraiseStableTicks) return 0;                            // not stable long enough: no request
  return to;
}

// The raises a legacy restore would make, asked BEFORE its first write (the legacy restore is all or nothing: its classifier and its final verify know no partial state, so a refusal is a
// HOLD of the whole attempt, asked again every 15 s, never a comms failure and never a lockout). A restore that raises nothing (restrictive values only) is not gated and nothing is counted;
// a raise counts only while a charge could draw (sources_now for the slot powers, grid_running_after for register 230): a raise that cannot add import is neutral and is never held by a stale
// CT (a Dump end must not be held when nothing can charge). EXCEPT: while the recovery latch is set or F4 runs EVERY restore is held, raising or not (R_F4_LATCHED): the recovery manager owns the
// restore from there (a legacy restore would re-tick the sources F4 cleared), and its terminate-in-place retires the lease.
//   live_a / target_a      register 230 as the lease left it (Free Power's overlay; Dump never writes it: pass the same value twice) and the saved original;
//   overlay_power_w        the one power the lease wrote into every slot (Free Power's TOU power, Dump's export ceiling); saved_power the six saved originals (registers 256..261);
//   sources_now            a Grid source is set while the powers are written back (Free Power: its overlay ticks every slot; Dump: a charge slot is running now);
//   grid_running_after     a charge slot runs when register 230 is written (the saved sources, the slot table, the clock; fail closed).
// The slot powers are written first: the LARGEST raise of any slot is the one asked (one slot runs at a time); register 230 is written last and is all or nothing.
// FW6-03 (round 6): a refusal normally HOLDS the whole attempt. The one exception is the Dump end whose raise is held ONLY because the battery reading is not known (LegacyRaise.battery_unknown_only: the same raise passes with the battery
// taken as known): the caller then restores register 244 first and contains the slot powers (min(saved, floor): never a raise) and ends the attempt as a PARTIAL one that keeps the obligation.
inline LegacyRaise r1_legacy_restore_gate(R1Runtime &rt, const R1Facts &f, uint16_t live_a, uint16_t target_a, uint16_t overlay_power_w, const uint16_t *saved_power, bool sources_now, bool grid_running_after,
                                          bool ends_discharge = false) {
  LegacyRaise r;
  r.allowed = true;
  r.allowed_a = live_a;
  r.reason = kReasonNone;
  if (urm_latch(rt.urm) || f4_pending(rt.urm.f4)) {
    GateIn probe;  // a neutral probe: the gate core refuses it under the latch (counted, published and logged like every refusal)
    probe.kind = RK_RAISE_TARGET_FLOOR;
    probe.bus_quiet = true;
    probe.ownership_ok = true;
    const GateOut o = r1_gate_core(rt, f, probe);
    r.allowed = false;
    r.reason = o.reason != kReasonNone ? o.reason : (uint8_t) R_F4_LATCHED;
    return r;
  }
  bool any = false;
  int32_t worst_d = 0;
  int32_t worst_new = 0;
  for (uint8_t i = 0; i < kSlotCount; i++) {
    const int32_t nw = (int32_t) saved_power[i];
    if (sources_now && nw > (int32_t) overlay_power_w) {
      const int32_t d = delta_ac_w(RK_RAISE_POWER, live_a, 0, (int32_t) overlay_power_w, nw, sources_now);
      if (!any || d > worst_d) {
        worst_d = d;
        worst_new = nw;
        any = true;
      }
    }
  }
  if (any) {
    GateIn g;
    g.kind = RK_RAISE_POWER;
    g.live_a = live_a;
    g.power_old_w = (int32_t) overlay_power_w;
    g.power_new_w = worst_new;
    g.grid_active = sources_now;
    g.bus_quiet = true;
    g.ownership_ok = true;
    if (ends_discharge) g.discharge_rule = DR_ALWAYS;  // FW5-06: the Dump end: the battery that exported stops when the slot power rises under a Grid source, and its discharge is import afterwards
    const GateOut o = r1_gate_core(rt, f, g);
    if (o.decision != GD_ALLOW) {
      r.allowed = false;
      r.reason = o.reason != kReasonNone ? o.reason : (uint8_t) R_RAISE_NO_HEADROOM;
      // FW6-03: would the same raise pass with the battery taken as known (0 W)? Then the battery reading alone holds it (the CT, the latch, F4 and the room are all fine). A raise whose rule does not count the discharge
      // (the Free Power restores) is never held for the reading, so the probe then holds for the reason that held the step and nothing is flagged
      if (!f.batt_ok) {
        const GateIn pg = r1_gate_prepare(rt, f, g);
        r.battery_unknown_only = gate_decide(gate_with_battery(pg, true, 0)).decision == GD_ALLOW;
      }
      return r;
    }
  }
  if (grid_running_after && target_a > live_a) return r1_legacy_raise_230(rt, f, live_a, target_a, false, grid_running_after);
  return r;
}

// The status text of a legacy raise that the gate refused: plain ASCII, at most 200 characters.
inline void r1_hold_text(uint8_t reason, char *buf, size_t cap) {
  TextOut t(buf, cap > 200 ? 200 : cap);
  t.add("HELD by the safe-release gate - ");
  switch (reason) {
    case R_F4_LATCHED: t.add("the recovery latch is set or F4 is running; restore the fallback profile first"); break;
    case R_RAISE_CT_UNTRUSTED: t.add("the grid import measurement is not fresh"); break;
    case R_RAISE_NO_HEADROOM: t.add("not enough import headroom for this raise"); break;
    case kReasonForeign: t.add("register 230 is not the value ECCO set"); break;
    case kReasonBusBusy: t.add("the inverter bus is busy"); break;
    default: t.add("refused"); break;
  }
}

inline StartIn r1_start_in(const R1Runtime &rt, const R1Facts &f, bool other_lease, uint16_t safe_start_a, bool need_live_match = true, bool need_batt = false) {
  StartIn s;
  s.latch = urm_latch(rt.urm);
  s.other_lease = other_lease || r1_planned_owed(rt);
  // HA contact lost: the supervision is LOST; the inhibit fail-closed window counts from the moment it became LOST
  const bool ha_lost = rt.supervision == SUP_LOST;
  const uint32_t age_s = elapsed_ms(f.now_ms, rt.hb_have ? rt.hb_last_ms : rt.boot_origin_ms) / 1000u;
  const uint32_t ha_lost_s = (ha_lost && age_s > kSupervisionLostMs / 1000u) ? age_s - kSupervisionLostMs / 1000u : 0u;
  s.skip_active = inhibit_active(rt.inhibit.skip_until, rt.inhibit_readable, f.clock_trusted, f.epoch, ha_lost, ha_lost_s);
  s.hold_active = inhibit_active(rt.inhibit.hold_until, rt.inhibit_readable, f.clock_trusted, f.epoch, ha_lost, ha_lost_s);
  s.cut_active = inhibit_active(rt.inhibit.cut_until, rt.inhibit_readable, f.clock_trusted, f.epoch, ha_lost, ha_lost_s);
  s.profile_valid = f.profile_class == PC_VALID;
  s.live_match = f.profile_live_match || !need_live_match;  // OP-11: Free Power and Dump snapshot and restore their own changes and do not need the live match (a mismatch is shown, not a refusal)
  s.supervision = rt.supervision;
  s.supervision_stable = f.supervision_stable;
  s.ct_trusted = ct_fresh_for_raise(rt.ct, f.now_ms, true);  // FW4-06: FW-070 with the FROZEN rule: a CT frozen for kCtFrozenS is no measurement for ANY start, with or without an open charge
  if (need_batt && !f.batt_ok) s.ct_trusted = false;                           // FW4-02: a start that starts grid charging counts the battery discharge: a missing or stale reading refuses it (CT_UNTRUSTED)
  s.safe_start_a = safe_start_a;
  return s;
}

// The START gate (FW-081, FW-096): every START path calls this first and refuses when reason != kReasonNone. safe_start_a is the gate's i_safe for the start
// current (0 = none). Counts and logs a refusal. need_live_match is true for Gentle (its START requires the live registers to equal the saved profile, SC-5) and false
// for Free Power and Dump (OP-11: they need a VALID profile but not the live match).
inline StartOut r1_start_check(R1Runtime &rt, const R1Facts &f, bool other_lease, uint16_t safe_start_a, bool need_live_match = true, bool need_batt = false) {
  const StartOut o = start_decide(r1_start_in(rt, f, other_lease, safe_start_a, need_live_match, need_batt));
  rt.start_tokens = o.tokens;
  if (o.reason != kReasonNone) {
    rt.c_start_inhibits = rt.c_start_inhibits + 1;
    r1_event(rt, f.now_ms, "START", "REFUSED", reason_name_r1(o.reason), "start refused by a firmware inhibit");
  }
  return o;
}

// SV-003: restrictive only. kind SKIP_TONIGHT, HOLD_BATTERY or PREPARE_POWER_CUT; until_epoch 0 clears. Returns false for an unknown kind.
inline bool r1_set_inhibit(R1Runtime &rt, const R1Facts &f, const char *kind, uint32_t until_epoch) {
  InhibitRecordV1 r = rt.inhibit;
  if (r1_streq(kind, "SKIP_TONIGHT")) r.skip_until = until_epoch;
  else if (r1_streq(kind, "HOLD_BATTERY")) r.hold_until = until_epoch;
  else if (r1_streq(kind, "PREPARE_POWER_CUT")) r.cut_until = until_epoch;
  else return false;
  rt.inhibit = seal_inhibit(r);
  rt.inhibit_readable = true;
  rt.inhibit_commit_owed = true;
  (void) f;
  return true;
}

// ---------------------------------------------------------------------------------------------------------------------
// Boot (contract 4.5): the stored records are loaded by the glue and handed over
// ---------------------------------------------------------------------------------------------------------------------
struct R1BootIn {
  uint8_t rec_load = RL_ABSENT;
  RecoveryRecordV2 rec = recovery_v2_clear_record(0, 0);
  uint8_t settings_load = RL_ABSENT;
  UrmSettingsV1 settings{};
  uint8_t inhibit_load = RL_ABSENT;
  InhibitRecordV1 inhibit{};
  uint8_t planned_load = RL_ABSENT;
  PlannedStopRecordV1 planned{};
  uint8_t ring_load = RL_ABSENT;
  RingBytes ring{};
};

inline void r1_boot(R1Runtime &rt, const R1Facts &f, const R1BootIn &b) {
  rt = R1Runtime{};
  rt.boot_origin_ms = f.now_ms;
  rt.known_valid = false;
  // mode: a missing, unreadable or defective settings record is PROTECT_ONLY
  rt.settings = b.settings_load == RL_OK ? b.settings : seal_settings(UrmSettingsV1{});
  rt.urm.mode = settings_mode_from(b.settings_load, b.settings);
  // inhibits: an absent record is "no inhibit"; an unreadable or defective one fails closed (inhibit_active)
  if (b.inhibit_load == RL_ABSENT) {
    rt.inhibit = seal_inhibit(InhibitRecordV1{});
    rt.inhibit_readable = true;
  } else {
    rt.inhibit = b.inhibit;
    rt.inhibit_readable = b.inhibit_load == RL_OK && inhibit_defect(b.inhibit) == SM_NONE;
  }
  // the owed planned stop: a defective record is treated as owed on every slot the profile ticks (fail closed toward a re-tick check, never toward charging)
  if (b.planned_load == RL_OK && planned_defect(b.planned) == SM_NONE) {
    rt.planned = b.planned;
  } else if (b.planned_load == RL_ABSENT) {
    rt.planned = seal_planned(PlannedStopRecordV1{});
  } else {
    rt.planned = planned_stop_make(0x3F, 0x3F, F4R_WINDOW_END, false, 0);
  }
  rt.planned_since_ms = f.now_ms;
  if (b.ring_load == RL_OK) rt.recovery_ring = decode_ring(b.ring);  // an unreadable ring is an empty one (it is only history); the next episode rewrites it
  const UrmEnv e = r1_env(rt, f);
  // SUPPLY LIMIT, LAYERING: a durable record written under a raised supply limit (a held ceiling of 11,001 to 19,000 W) is brought down to the ceiling in force at this boot (the glue's ceiling fact, bounded by the live
  // cap) BEFORE it reaches the machine; only a readable, undefective record is touched (a defective one stays defective: it fails closed)
  const RecoveryRecordV2 boot_rec = (b.rec_load == RL_OK && recovery_v2_defect(b.rec) == RV2_DEFECT_NONE) ? r1_bound_record_ceiling(b.rec, f.ceiling_latched_w) : b.rec;
  urm_boot(rt.urm, b.rec_load, boot_rec, r1_obligation_for_urm(rt, f), e);
  if (rt.urm.stage != UST_IDLE) {
    r1_episode_started(rt);
    r1_event(rt, f.now_ms, "BOOT", "BOOT_OPEN_OBLIGATION", published_state_text(urm_published_state(rt.urm)), "episode open at boot");
  }
  rt.booted = true;
}

// ---------------------------------------------------------------------------------------------------------------------
// The unexplained-change detector (FW-095): a live change with no ECCO transaction in the preceding 30 s is a foreign write
// ---------------------------------------------------------------------------------------------------------------------
inline bool r1_live_equal(const UrmLive &a, const UrmLive &b) {
  if (a.r230 != b.r230 || a.r232 != b.r232 || a.r243 != b.r243 || a.r244 != b.r244 || a.r248 != b.r248) return false;
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if (a.power[i] != b.power[i] || a.target[i] != b.target[i] || a.source[i] != b.source[i] || a.times[i] != b.times[i]) return false;
  }
  return true;
}

inline void r1_observe_full_read(R1Runtime &rt, const R1Facts &f, const UrmLive &live) {
  if (rt.known_valid && f.unexplained_enabled && !r1_live_equal(rt.known, live)) {
    // explained = an ECCO write since the previous read (the watch reads once per minute, so a change is seen up to a minute after the write) or within 30 s
    const bool own = rt.write_since_read || (rt.have_write && elapsed_ms(f.now_ms, rt.last_write_ms) < kUnexplainedWindowS * 1000u);
    if (!own) {
      urm_note_unexplained(rt.urm);
      r1_event(rt, f.now_ms, "UNEXPLAINED", "R_UNEXPLAINED_CHANGE", "COUNTED", "live configuration changed with no ECCO transaction");
    }
  }
  rt.known = live;
  rt.known_valid = true;
  rt.write_since_read = false;
}

// D4k: the detector reads the POLL CACHE the firmware already keeps (registers 230, 232, 243, 244, 248, 250..261, 268..279): NO bus read of its own, so it needs no coordination with the
// other writers. The glue calls this every second with the cache as a live vector, the block B poll counter (it rises once per completed poll) and whether the cache is valid and fresh. Each NEW
// poll is compared with the previous one: a difference with no ECCO transaction since the previous poll and none in the preceding 30 s is a foreign write (FW-095). Never causes a write.
inline void r1_observe_poll(R1Runtime &rt, const R1Facts &f, const UrmLive &live, uint32_t poll_seq, bool cache_fresh) {
  if (!cache_fresh) return;
  if (rt.obs_have && poll_seq == rt.obs_seq) return;
  rt.obs_have = true;
  rt.obs_seq = poll_seq;
  r1_observe_full_read(rt, f, live);
}

// a = registers 230..232, b = registers 241..293.
inline UrmLive r1_live_from_blocks(const uint16_t *a, const uint16_t *b) {
  UrmLive l;
  l.r230 = a[0];
  l.r232 = a[2];
  l.r243 = b[2];
  l.r244 = b[3];
  l.r248 = b[7];
  for (uint8_t i = 0; i < kSlotCount; i++) {
    l.times[i] = b[9 + i];
    l.power[i] = b[15 + i];
    l.target[i] = b[27 + i];
    l.source[i] = b[33 + i];
  }
  return l;
}

// ---------------------------------------------------------------------------------------------------------------------
// The tick (once per second)
// ---------------------------------------------------------------------------------------------------------------------
inline int32_t r1_import_est(const R1Facts &f) { return import_estimate_w(f.import_mean30_w, f.import_latest_w); }

// The START gate's i_safe for the Gentle start (0 = none: the import data is not trusted or there is no headroom).
inline uint16_t r1_start_safe_a(const R1Runtime &rt, const R1Facts &f) {
  return rt.import_trusted ? safe_current_a(r1_import_est(f), f.ceiling_latched_w, 0, kMaxCurrentA) : (uint16_t) 0;
}

// Round 2 (HA-05, the firmware half; INTERFACES.md section 2): a Gentle START writes NOTHING and the plan only LOWERS register 230 from its normal value, so the charge that ALREADY runs (the inverter's own slot,
// about 8,985 W at 185 A) is not new import: it is already inside the CT estimate. Sized from zero, the START refused every night as soon as the house drew more than about 1.2 kW while that charge ran.
// This counts it exactly as the Home Assistant readiness does (ecco_readiness.yaml, sensor ecco_readiness_start_headroom: a Grid slot runs now, the battery measures a charge above 300 W, PV is below 100 W,
// register 230 is 5..185 A), bounded by the measured charge power divided by 0.95 (the charger draws about 1.1 times the battery power, so the bound can only under-count the subtraction and never over-count it),
// and takes the same acceptance rule as the readiness token NO_HEADROOM: the largest current that fits must reach the lease's own minimum current (the protective floor: the lowest current the lease can step
// down to). Any fact that is missing, stale or NaN counts NO charge (the safe direction: the estimate then carries no relief). A START never relies on a charge that is not measured.
constexpr int32_t kNativeChargeMinW = 300;  // the battery must measure at least this much charge (a smaller reading is noise)
constexpr int32_t kNativePvMaxW = 100;      // above this much PV the battery charge may be solar, which is NOT grid import: nothing is counted
constexpr uint16_t kStartFloorDefaultA = 120;  // ecco_gentle::kFloorDefaultA: the staged minimum current reads 0 when it is not set (pinned equal by the host harness)
constexpr uint16_t kStartFloorHardA = 5;       // ecco_gentle::kHardFloorA

inline int32_t r1_native_charge_w(const R1Facts &f, uint16_t reg230_a, float battery_output_w, float pv_w) {
  if (!f.slot_table_ok || f.grid_slot_target < 0) return 0;      // no Grid slot is known to run now (stale poll cache, untrusted clock, nothing running)
  if (reg230_a < kStepA || reg230_a > kMaxCurrentA) return 0;
  if (std::isnan(battery_output_w) || std::isnan(pv_w)) return 0;
  if (!(battery_output_w < -(float) kNativeChargeMinW) || !(pv_w < (float) kNativePvMaxW)) return 0;
  const int32_t measured = (int32_t) std::lround((double) (-battery_output_w) / 0.95);
  return imin32(charger_ac_w(reg230_a), measured);
}

// The lease's own minimum current: the staged Gentle minimum (the owner's number, 5..185 A), 0 or unusable = the default 120 A, never below the hard floor of 5 A.
inline uint16_t r1_start_floor_a(float staged_a) {
  if (std::isnan(staged_a) || staged_a < 1.0f || staged_a > 65000.0f) return kStartFloorDefaultA;
  const long a = std::lround(staged_a);
  return a < (long) kStartFloorHardA ? kStartFloorHardA : a > (long) kMaxCurrentA ? (uint16_t) kMaxCurrentA : (uint16_t) a;
}

// The Gentle START's i_safe (0 = refused): the import data trusted, the native charge that runs counted, the largest fitting current at least the lease's minimum current.
inline uint16_t r1_gentle_start_safe_a(const R1Runtime &rt, const R1Facts &f, uint16_t reg230_a, float battery_output_w, float pv_w, float staged_min_a) {
  if (!rt.import_trusted) return 0;
  const int32_t native = r1_native_charge_w(f, reg230_a, battery_output_w, pv_w);
  const uint16_t i = safe_current_a(r1_import_est(f) - native, f.ceiling_latched_w, 0, kMaxCurrentA);
  return i >= r1_start_floor_a(staged_min_a) ? i : (uint16_t) 0;
}

// F-01 / WS-04: the Free Power START check sized to the OVERLAY. START sets the Grid bit on all six slots, the slot powers up to requested_w and register 230 to amps_max AT ONCE, so the charge it can add to
// the house import is the smaller of the charger's AC power at that current and the slot power. The START is refused (0) unless est + that charge + the 500 W margin fits under min(latched ceiling, 11,000 W);
// otherwise the largest current the overlay may use (amps_max, the current the legacy START would write at most) comes back. amps_max is the START's own current limit: min(requested W / battery V, the original
// register 230 when it is known, 185 A); 185 A when the voltage is not usable (the worst case). The generic "some headroom exists" test (r1_start_safe_a, i_safe from zero) stays the Gentle and Dump check.
//
// Round 4 (FW4-02, FW4-05; independent verification of 15 Dec 2026): (1) the START stops the battery's cover of the house load, so the fresh measured battery discharge is counted on top of the CT estimate (the CT reads
// about 0 while the battery covers the load; without it a 4 kW house in the evening was granted the full 8 kW overlay and the real import became 12 kW); a missing or stale battery reading refuses the START (fail
// closed). (2) The charge the overlay adds is the LARGER of the slot power and the charger's AC draw at the current it commands: at a low battery voltage (48..51 V) the commanded current alone is 8,300..8,900 W AC, and
// whether the slot power caps the AC draw is an open measurement (docs/product-ui/ROADMAP.md), so the model must not assume it. allowance_w is extra room that the REDUCED sessions keep (FW4-04).
inline uint16_t r1_fp_start_safe_a(const R1Runtime &rt, const R1Facts &f, uint16_t requested_w, uint16_t amps_max, int32_t allowance_w = 0) {
  if (!rt.import_trusted || amps_max == 0 || requested_w == 0) return 0;
  if (!f.batt_ok) return 0;
  const uint16_t amps = amps_max > kMaxCurrentA ? (uint16_t) kMaxCurrentA : amps_max;
  const int32_t add = imax32((int32_t) requested_w, charger_ac_w(amps));
  return (r1_import_est(f) + r1_batt_discharge_est(rt, f) + add + kGateMarginW + allowance_w <= effective_ceiling_w(f.ceiling_latched_w)) ? amps : (uint16_t) 0;  // FW5-07: the discharge is the larger of the latest sample and the 30 s mean
}

// The glue's two inputs of the Free Power START sizing: the requested power in whole watts (the number entity is bounded 500..8000 W; a NaN or negative reads as 0 = refused) and the current the legacy START
// writes at most (requested watts / battery voltage rounded, at least 1 A, never above 185 A; 185 A, the worst case, when the voltage is not usable).
inline uint16_t r1_fp_start_w(float watts) { return (std::isnan(watts) || watts < 0.0f || watts > 65000.0f) ? (uint16_t) 0 : (uint16_t) std::lround(watts); }
inline uint16_t r1_fp_start_amps(float watts, float volts) {
  if (std::isnan(watts) || std::isnan(volts) || !(volts > 0.0f) || watts < 0.0f) return (uint16_t) kMaxCurrentA;
  const long a = std::lround(watts / volts);
  return a < 1 ? (uint16_t) 1 : a > (long) kMaxCurrentA ? (uint16_t) kMaxCurrentA : (uint16_t) a;
}
// WS-06: the register 230 value a restore gate takes as LIVE: the overlay value the lease wrote, or the LOWER value that a review just read (after a protective step-down the register is below the overlay, so a
// raise back to the original is bigger than the overlay suggests). Never higher than the overlay; a review that read nothing (0) changes nothing.
inline uint16_t r1_gate_live_a(uint16_t reviewed_live, uint16_t overlay_a) { return (reviewed_live != 0 && reviewed_live < overlay_a) ? reviewed_live : overlay_a; }

// ---------------------------------------------------------------------------------------------------------------------
// Round 2 (owner direction 5): the Free Power START REDUCES the power to the import headroom instead of refusing the whole session
// ---------------------------------------------------------------------------------------------------------------------
// F-01 refused a START whose overlay does not fit under the latched ceiling (an 8 kW overlay needs a house load of 2.5 kW or less). Where it can be done SAFELY the START now runs at the LARGEST power that
// fits: whole 100 W steps below the request, never above the requested power (and so never above the charger's AC rating: the sizing already takes the smaller of the slot power and the AC power of the
// current), with the SAME trusted and fresh import data as F-01 (a CT that is not trusted grants nothing), the SAME ceiling min(latched, 11,000 W) (never raised) and the SAME 500 W margin. Below the floor
// the START is refused with the plain reason (R_START_NO_HEADROOM). The floor is a usefulness limit, NOT a safety limit (the ceiling and the margin are the safety limits): a session below 1 kW would still take
// the whole overlay (six Grid slots, a durable snapshot, a restore) for under 1 kWh an hour. The reduced power is the power the whole lease runs at: the six slot powers, the current of register 230 and the
// intended values of the durable snapshot all follow it, so the restore, the evidence and the gate see the reduced lease as the lease.
constexpr uint16_t kFpReduceFloorW = 1000;
constexpr uint16_t kFpReduceStepW = 100;
// FW4-04 (round 4): a REDUCED session sat exactly 500 W under the ceiling (every reduced grant leaves modelled headroom of exactly the margin), and under a Free Power lease any breach is an immediate emergency F4 with the
// latch (the lease owns register 230 and its restore, so no graceful step-down exists): an ordinary load rise of 600 W (a kettle) latched the system and the owner had to restore and reactivate. A reduced grant now keeps
// this much room ABOVE the 500 W margin, 1,500 W in all, so a house load rise of about 1.5 kW does not end the session. The 11,000 W ceiling, the 500 W margin and the 1,000 W floor are untouched; a request that fits
// as asked is not reduced and not changed (it keeps the margin only).
// FW5-05 (round 5, part G review VC-05 / F4): that left the as-asked half of the range with 500 W of room (at a house import of 2,154 W: 8,000 W granted with 500 W of room; at 2,155 W the reduced 7,000 W kept 1,515 W), so a kettle
// latched an as-asked session, the failure FW4-04 meant to remove. EVERY grant now keeps the same room: the as-asked test holds the request to the allowance too (at 51.2 V and 8,000 W asked: as asked up to a house import
// of 1,154 W, it was 2,154 W; above it the largest 100 W step that fits with the same room, never below the 1,000 W floor). The constants are untouched.
constexpr int32_t kFpReduceAllowanceW = 1000;

struct FpStartPlan {
  uint16_t watts = 0;        // the power the START may use (0 = refused)
  uint16_t amps = 0;         // the START's own current limit for that power (0 = refused): what the START check takes as its i_safe
  uint16_t requested_w = 0;  // what the owner asked for (0 = nothing usable)
  bool reduced = false;      // watts < requested_w
};

inline FpStartPlan r1_fp_start_plan(const R1Runtime &rt, const R1Facts &f, float watts, float volts) {
  FpStartPlan p;
  p.requested_w = r1_fp_start_w(watts);
  if (p.requested_w == 0) return p;
  const uint16_t a_req = r1_fp_start_amps(watts, volts);
  if (r1_fp_start_safe_a(rt, f, p.requested_w, a_req, kFpReduceAllowanceW) != 0) {  // it fits as asked (FW5-05: with the SAME room a reduced grant keeps): nothing is reduced
    p.watts = p.requested_w;
    p.amps = a_req;
    return p;
  }
  // it does not fit: the largest whole 100 W below the request that does, not below the floor (the sizing is monotone in the power, so the first fit downwards is the largest)
  for (uint32_t w = ((uint32_t) p.requested_w - 1u) / kFpReduceStepW * kFpReduceStepW; w >= kFpReduceFloorW; w -= kFpReduceStepW) {
    const uint16_t a = r1_fp_start_amps((float) w, volts);
    if (r1_fp_start_safe_a(rt, f, (uint16_t) w, a, kFpReduceAllowanceW) != 0) {
      p.watts = (uint16_t) w;
      p.amps = a;
      p.reduced = true;
      return p;
    }
  }
  return p;
}

// The Free Power START check: the plan, then the ordinary START inhibits (the latch, Skip tonight, Hold battery, ...) with the plan's current as the headroom argument (0 = refused). The granted power is kept in
// the runtime for the START lambda (rt.fp_granted_w; 0 after a refusal) and a reduction is logged ONCE, when the START is accepted. need_live_match is false (OP-11).
inline StartOut r1_fp_start_check(R1Runtime &rt, const R1Facts &f, float watts, float volts) {
  const FpStartPlan p = r1_fp_start_plan(rt, f, watts, volts);
  const StartOut o = r1_start_check(rt, f, false, p.amps, false, true);  // FW4-02: this START counts the battery discharge: a missing or stale reading refuses it
  rt.fp_requested_w = p.requested_w;
  rt.fp_granted_w = o.reason == kReasonNone ? p.watts : (uint16_t) 0;
  if (o.reason == kReasonNone && p.reduced) {
    char d[160];
    TextOut t(d, sizeof(d));
    t.add("Free Power START reduced to ");
    t.add_uint(p.watts);
    t.add(" W of the ");
    t.add_uint(p.requested_w);
    t.add(" W asked: no import room for more; 1500 W kept for a load rise");
    r1_event(rt, f.now_ms, "START", "FREE_POWER_REDUCED", "REDUCED", d);
  }
  return o;
}

inline bool r1_breach(const R1Facts &f) {
  const int32_t cap = effective_ceiling_w(f.ceiling_latched_w);
  return f.import_mean30_w > cap || f.import_latest_w > cap + kGateMarginW;  // the Gentle governor's own test: the mean above, or the latest sample above by more than the margin
}

inline void r1_f4_bookkeeping(R1Runtime &rt, const R1Facts &f) {
  const F4Run &r = rt.urm.f4;
  const bool pending_now = r.phase != F4P_IDLE;
  const bool pending_before = rt.f4_prev_phase != F4P_IDLE;
  if (pending_now && !pending_before) {
    r1_event(rt, f.now_ms, "F4", f4_reason_text(r.reason), "PENDING", f4_reason_planned(r.reason) ? "planned stop started" : "emergency stop started");
  }
  if (r.state == F4_UNCONFIRMED && rt.f4_prev_state != F4_UNCONFIRMED) {
    r1_event(rt, f.now_ms, "F4", f4_reason_text(r.reason), "UNCONFIRMED", "five failed attempts; retrying every 15 s");
  }
  if (!pending_now && pending_before && r.state == F4_VERIFIED) {
    char slots[24];
    slots_text(r.run_slots, slots, sizeof(slots));
    rt.f4_last_reason = r.reason;
    rt.f4_last_slots = r.run_slots;
    rt.f4_last_epoch = f.clock_trusted ? f.epoch : 0u;
    r1_event(rt, f.now_ms, "F4", f4_reason_text(r.reason), "VERIFIED", slots);
    if (f4_reason_planned(r.reason) && rt.urm.stage == UST_IDLE) {  // a planned stop owes the baseline re-tick of the slots the saved profile ticks
      rt.planned = planned_stop_make(r.run_slots, r1_profile_grid_mask(f), r.reason, f.clock_trusted, rt.planned_slot_end_epoch != 0 ? rt.planned_slot_end_epoch : f.slot_end_epoch);
      rt.planned_slot_end_epoch = 0;
      rt.planned_since_ms = f.now_ms;
      rt.planned_commit_owed = true;
      rt.bt = BaselineTick{};  // a new planned stop starts a fresh baseline re-tick budget
    }
  }
  if (pending_now) {
    rt.f4_last_reason = r.reason;
    rt.f4_last_slots = r.run_slots;
  }
  rt.f4_prev_phase = r.phase;
  rt.f4_prev_state = r.state;
}

// Re-activation readiness (architecture 4.7): the failing check tokens, READY when none. Evaluated by the firmware itself.
inline size_t r1_readiness_text(const R1Runtime &rt, const R1Facts &f, char *buf, size_t cap) {
  TextOut t(buf, cap > 200 ? 200 : cap);
  bool any = false;
  auto fail = [&](const char *name) {
    if (any) t.add(",");
    t.add(name);
    any = true;
  };
  if (!(rt.sup_tracking && elapsed_ms(f.now_ms, rt.sup_since_ms) >= kReadinessSupervisedS * 1000u)) fail("SUPERVISION_NOT_STABLE");
  if (f.profile_class != PC_VALID) fail("PROFILE_NOT_VALID");
  else if (rt.urm.rec.profile_generation != f.profile.generation) fail("PROFILE_GENERATION_CHANGED");
  // FW4-01 (round 4, review VA-spec F1 / VA-break F1): the verdict of the record (APPLIED_VERIFIED, ALREADY_AT_PROFILE) is not enough on its own: a later F4 in HOLD (a reboot, a breach caught by the post-raise watch, a second
  // owner stop) can have cleared the Grid ticks a verified restore put back. Re-activation needs the live registers to MATCH the saved profile (the poll cache, fresh), and after such an F4 the match is believed only from
  // the second poll that completed after it (a poll in flight when F4 wrote may still carry the old words).
  // FW5-02 (round 5, part G review VC-01): FW4 started the two-poll wait only when the held episode classified its result again (hold_reclass). A NEW episode that starts from a live state equal to the saved profile (the owner presses
  // STOP; a breach after a re-tick runs F4 with no lease) cleared the Grid tick with a write the cache did not show yet: readiness read READY and REACTIVATE cleared the latch with the tick off (reviewer probes P1, P1b). EVERY ECCO
  // write (the runtime's own F4, restore and step-down writes, and every legacy writer that reports r1_note_write) now makes the cache unbelieved until two polls completed after it (rt.cache_dirty), whatever the verdict says.
  const bool live_matches = f.profile_class == PC_VALID && f.profile_live_match && !(rt.match_wait && f.poll_seq < rt.match_wait_seq) && !rt.cache_dirty;
  if (!live_matches)
    fail("RESULT_NOT_VERIFIED");
  if (r1_obligation_for_urm(rt, f)) fail("OBLIGATION_OPEN");
  if (rt.urm.rec.unexplained_changes != rt.unexplained_at_episode) fail("UNEXPLAINED_CHANGE");
  if (!rt.ct_fresh) fail("CT_NOT_FRESH");
  if (!f.clock_trusted) fail("CLOCK_NOT_TRUSTED");
  if (!(f.grid_known && f.grid_connected)) fail("GRID_DISCONNECTED");
  if (!rt.import_trusted) fail("PROTECTION_UNTRUSTED");
  if (!any) t.add("READY");
  return t.n;
}

inline void r1_tick(R1Runtime &rt, const R1Facts &f) {
  const uint32_t now = f.now_ms;
  // ---- the in-flight guard: a result that never arrives is a failed operation (the glue reports through r1_io_result; this is the safety net)
  // (handled in r1_next_io, which has the facts it needs)

  rt.poll_seq_seen = f.poll_seq;  // FW4-10: the poll counter of this tick; two polls after an ECCO write the cache is believed again
  if (rt.cache_dirty && f.poll_seq >= rt.dirty_poll_seq + 2u) rt.cache_dirty = false;
  if (f.batt_ok) r1_batt_sample(rt, now, f.batt_discharge_w);  // FW5-07: the 30 s mean of the battery discharge (valid, fresh, not frozen samples only)

  // ---- protection-data trust (SC-1): acts at once, independent of the 300 s supervision timer
  // FW4-06 (round 4, review VB-break-05 / VB-spec-03 / VA-break F6): an ACTIVE post-raise watch is a charge that may be running (an editor raise, a restore and a baseline re-tick start it with no lease open): for the CT
  // rules (FROZEN) and for the protection response (FW-074: untrusted data stops the charge after the grace) it counts like an obligation. A watch whose data went untrusted stays open until the data is back (watch_blind).
  const bool obligation_now = r1_obligation_for_urm(rt, f);
  const bool watch_open = rt.watch.active && (watch_active(rt.watch, now) || rt.watch_blind);
  const bool charge_open = obligation_now || watch_open;
  rt.ct_state = ct_classify(rt.ct, now, charge_open);
  rt.ct_fresh = ct_fresh_for_raise(rt.ct, now, charge_open);
  rt.import_trusted = import_data_trusted(rt.ct_state, f.telemetry_online, f.grid_known);

  // ---- supervision (FW-062, FW-064)
  const uint32_t hb_age = elapsed_ms(now, rt.hb_have ? rt.hb_last_ms : rt.boot_origin_ms);
  rt.supervision = supervision_state(rt.hb_have, hb_age);
  if (rt.supervision == SUP_SUPERVISED) {
    if (!rt.sup_tracking) {
      rt.sup_tracking = true;
      rt.sup_since_ms = now;
    }
  } else {
    rt.sup_tracking = false;
  }

  // ---- the post-raise watch bookkeeping (raises the URM confirmed)
  if (rt.urm.raises != rt.seen_raises) {
    rt.seen_raises = rt.urm.raises;
    watch_on_raise(rt.watch, rt.urm.last_raise_ms);
  }

  // ---- triggers (every one goes to the same machine)
  const bool armed = r1_obligation_any(rt, f);
  if (dead_man_due(armed, urm_latch(rt.urm), rt.hb_have, now, rt.hb_last_ms, rt.boot_origin_ms, kSupervisionLostMs)) {
    r1_trigger(rt, f, F4R_SUPERVISION_LOST, RR_SUPERVISION_LOST);
  }
  // grid loss: grid-connected false for 60 s (R1 and R2 only; the URM decides whether F4 is needed)
  if (f.grid_known && !f.grid_connected) {
    if (!rt.grid_loss_tracking) {
      rt.grid_loss_tracking = true;
      rt.grid_loss_since_ms = now;
    } else if (!rt.grid_loss_fired && elapsed_ms(now, rt.grid_loss_since_ms) >= kGridLossTriggerS * 1000u) {
      rt.grid_loss_fired = true;
      r1_trigger(rt, f, F4R_GRID_LOSS, RR_GRID_LOSS);
    }
  } else if (f.grid_known) {
    rt.grid_loss_tracking = false;
    rt.grid_loss_fired = false;
  }
  // the protection response while an ECCO grid charge is open
  const bool untrusted = ct_untrusted(rt.ct_state) || !f.telemetry_online || !f.grid_known;
  const bool was_onset = rt.prot.onset;
  rt.prot_out = protection_tick(rt.prot, charge_open, untrusted, rt.sd.done, rt.urm.f4.state, now);
  if (rt.prot.onset && !was_onset) {
    rt.c_protection_untrusted = rt.c_protection_untrusted + 1;
    r1_event(rt, now, "PROTECT", "PROTECTION_DATA_UNTRUSTED", protection_response_text(rt.prot_out.response), "raises blocked");
  }
  if (rt.prot_out.request_f4) r1_trigger(rt, f, F4R_PROTECTION_DATA_UNTRUSTED, RR_PROTECTION_DATA_UNTRUSTED);
  // the post-raise watch (FW-055): a breach steps 230 down and, at the floor, calls F4. It follows ANY raise and acts also while the recovery latch is set (F-05: the URM's own raises, the restore
  // of an episode and END AND KEEP are raises too; under the latch the URM owns every write, so a breach there is answered by F4 again, which coalesces into the open episode).
  //   WS-03: register 230 belongs to the lease that owns it. Under an ACTIVE Gentle lease its own governor (import_protect) writes the decrease and keeps its evidence, so R1 writes nothing and calls F4 when the
  //   breach lasts kWatchYieldBreachS; under a Free Power lease (no governor of its own) the lease ends restrictive-first: F4 at the breach, never a floored 230 behind its restore.
  //   F-10: when the step-down cannot be completed (its attempts are spent, the inverter ignores the writes) the watch escalates to F4 instead of waiting for a verified floor.
  bool sd_want = rt.prot_out.step_down && r1_owns_230(f);
  const bool latched_now = urm_latch(rt.urm);
  const bool breach_now = r1_breach(f);
  if (breach_now) {
    if (!rt.breach_on) {
      rt.breach_on = true;
      rt.breach_since_ms = now;
    }
  } else {
    rt.breach_on = false;
  }
  // FW4-06: the data went untrusted while a watch was open (or ran out unseen): the watch is HELD open (the protection response above then stops the charge when the data does not come back), and when the data is trusted
  // again it watches a full 10 minutes from that moment.
  if (rt.watch.active && !rt.import_trusted) rt.watch_blind = true;
  if (rt.import_trusted && rt.watch_blind) {
    rt.watch_blind = false;
    if (rt.watch.active) watch_on_raise(rt.watch, now);
  }
  if (rt.import_trusted && watch_active(rt.watch, now)) {
    const uint32_t breach_s = rt.breach_on ? elapsed_ms(now, rt.breach_since_ms) / 1000u : 0u;
    const bool lease_governs = f.gentle_active && !f.gentle_locked && !latched_now;
    const bool fp_lease = (f.feature_mask & kFeatureFreePower) != 0 && !latched_now;
    const bool step_down_spent = rt.sd.tries >= kStepDownTries && !rt.sd.done;
    const bool at_floor = rt.sd.at_floor || latched_now || fp_lease || step_down_spent || (breach_s >= kWatchYieldBreachS);  // a breach that lasts calls F4 whoever should have cured it: the governing Gentle lease, a busy bus that blocks the step-down, an inverter that ignores the writes
    const uint8_t wa = watch_decide(rt.watch, now, breach_now, at_floor);
    if (wa == WA_STEP_DOWN) {
      if (!lease_governs) sd_want = true;
    } else if (wa == WA_F4) {
      r1_trigger(rt, f, F4R_BREACH_AT_FLOOR, RR_BREACH_AT_FLOOR);
    }
  } else if (!rt.watch_blind) {
    watch_expire(rt.watch, now);
  }
  // WS-03: R1 lowered register 230 under a lease that owns it (the protection response) and the protection data came back before the grace ran out (without this the grace's own F4 would have ended the lease):
  // the lease's evidence no longer matches the register (Gentle would lock out at its next write, Free Power could not restore), so the lease is ended the clean way NOW: F4, then R2 retires it in place and the
  // recovery manager owns the way back. The grace is never lengthened: F4 comes at the recovery of the data or at the end of the grace, whichever is first.
  if (was_onset && !rt.prot.onset && rt.sd.done && r1_owns_230(f) && !urm_latch(rt.urm)) r1_trigger(rt, f, F4R_PROTECTION_DATA_UNTRUSTED, RR_PROTECTION_DATA_UNTRUSTED);
  if (sd_want && !rt.sd.wanted) {  // a new request starts a fresh bounded attempt
    rt.sd.tries = 0;
    rt.sd.done = false;
  }
  rt.sd.wanted = sd_want;
  if (!sd_want && !rt.prot.onset) {
    rt.sd.done = false;
    rt.sd.phase = SD_IDLE;
  }

  // ---- D4n (S-003): an episode that ended leaves its entry in the ring of the last 8 (committed with the small records)
  if (rt.urm.ring_ready) {
    RingEntryRec re;
    re.event_seq = rt.urm.ring.event_seq;
    re.epoch = rt.urm.ring.epoch;
    re.reason = rt.urm.ring.reason;
    re.result = rt.urm.ring.result;
    re.state = rt.urm.ring.state;
    re.f4_slots = rt.urm.ring.f4_slots;
    re.held_back_low = rt.urm.ring.held_back_low;
    rt.recovery_ring = ring_push(rt.recovery_ring, re);
    rt.urm.ring_ready = false;
    rt.ring_commit_owed = true;
  }

  // ---- F-11: the owner's RESTORE_PROFILE (or the FULL mode) that VERIFIED the whole saved profile has re-ticked every Grid slot the profile ticks: a planned stop that was owed before the emergency is paid.
  // Without this the baseline re-tick (which does not run under the latch) kept OBLIGATION_OPEN for ever and REACTIVATE stayed NOT_READY.
  if (r1_planned_owed(rt) && !rt.planned_commit_owed && rt.urm.stage == UST_HOLD && !rt.urm.commit_owed &&
      (rt.urm.rec.result == RE_APPLIED_VERIFIED || rt.urm.rec.result == RE_ALREADY_AT_PROFILE)) {
    rt.planned = seal_planned(PlannedStopRecordV1{});
    rt.planned_commit_owed = true;
    r1_event(rt, now, "BASELINE", "CLEARED", "PROFILE_VERIFIED", "the verified restore paid the owed planned stop");
  }

  // ---- FW4-01: an F4 run in a terminal HOLD cleared a Grid bit and sent the machine to ONE fresh classifying read: the poll cache is not believed to MATCH the profile until two polls completed after it
  if (rt.urm.hold_reclass != rt.seen_reclass) {
    rt.seen_reclass = rt.urm.hold_reclass;
    rt.match_wait = true;
    rt.match_wait_seq = f.poll_seq + 2u;
  }
  if (rt.match_wait && rt.urm.stage == UST_IDLE) rt.match_wait = false;
  // ---- FW4-13: the protective step-down floored register 230 behind no lease; the flag ends when the poll cache (believed: no ECCO write since two polls) shows the register above the floor again (the owner's stop and
  // RESTORE_PROFILE raise it through the gate), never before
  if (rt.unowned_floor && f.slot_table_ok && r1_reg230_cache_ok(rt) && f.reg230 > f.protective_floor_a) {
    rt.unowned_floor = false;
    r1_event(rt, now, "WATCH", "FLOOR_RELEASED", "RESTORED", "register 230 is above the protective floor again: the profile Save is possible");
  }

  // ---- re-activation readiness (computed before any owner action looks at it)
  {
    char rd[kTextCap];
    r1_readiness_text(rt, f, rd, sizeof(rd));
    rt.ready_now = r1_streq(rd, "READY") && urm_latch(rt.urm);
  }
  // ---- the start tokens for FW-081 are re-evaluated for display (no counting)
  rt.start_tokens = start_decide(r1_start_in(rt, f, false, rt.import_trusted ? safe_current_a(r1_import_est(f), f.ceiling_latched_w, 0, kMaxCurrentA) : (uint16_t) 0)).tokens;
  r1_f4_bookkeeping(rt, f);
}

// ---------------------------------------------------------------------------------------------------------------------
// The next operation
// ---------------------------------------------------------------------------------------------------------------------
inline R1Io r1_make_io(uint8_t kind, uint8_t purpose, uint16_t reg, uint16_t value, uint16_t count) {
  R1Io io;
  io.kind = kind;
  io.purpose = purpose;
  io.reg = reg;
  io.value = value;
  io.count = count;
  return io;
}

inline void r1_io_result(R1Runtime &rt, const R1Facts &f, bool ok, const uint16_t *v, size_t n);

inline R1Io r1_begin(R1Runtime &rt, const R1Facts &f, uint8_t purpose, uint8_t kind, uint16_t reg, uint16_t value, uint16_t count) {
  rt.inflight = purpose;
  rt.inflight_reg = reg;
  rt.inflight_count = count;
  rt.inflight_ms = f.now_ms;
  if (kind == IO_WRITE) {
    rt.have_write = true;
    rt.last_write_ms = f.now_ms;
    rt.write_since_read = true;
    rt.cache_dirty = true;  // FW4-10
    rt.dirty_poll_seq = rt.poll_seq_seen;
  }
  return r1_make_io(kind, purpose, reg, value, count);
}

// The next read of the full read: A, then B (a read A older than 5 s is read again).
inline R1Io r1_full_read(R1Runtime &rt, const R1Facts &f, uint8_t owner) {
  if (rt.full_phase == 1 && elapsed_ms(f.now_ms, rt.full_a_ms) > 5000u) rt.full_phase = 0;
  rt.full_owner = owner;
  if (rt.full_phase == 0) return r1_begin(rt, f, IP_FULL_A, IO_READ, kRegFullAFirst, 0, kRegFullACount);
  return r1_begin(rt, f, IP_FULL_B, IO_READ, kRegFullBFirst, 0, kRegFullBCount);
}

// ---------------------------------------------------------------------------------------------------------------------
// D4l: arm expiry (N4), the Sync Inverter Clock refusal (N8)
// ---------------------------------------------------------------------------------------------------------------------
// N4: true while the arm has been ON for longer than kArmWindowMs (the glue then turns it off; the next call sees it off and starts again). An arm that was ON when the watch first saw it counts
// from that second (at most one extra second of life).
inline bool r1_arm_expired(ArmWatch &w, bool state, uint32_t now_ms) {
  if (!state) {
    w.on = false;
    return false;
  }
  if (!w.on) {
    w.on = true;
    w.since_ms = now_ms;
    return false;
  }
  return elapsed_ms(now_ms, w.since_ms) > kArmWindowMs;
}

// N8: the manual Sync Inverter Clock button changes the inverter's clock, which moves every TOU slot window: refused during any lease, any open obligation (also an owed planned stop or a
// recovery record) and while the recovery latch is set (reason R_SYNC_REFUSED_LEASE). The legacy button text carries the owner-facing sentence.
inline bool r1_sync_blocked(const R1Runtime &rt, const R1Facts &f) { return r1_obligation_any(rt, f) || urm_latch(rt.urm); }

// ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
// Round 3 (FW3, coordinator decision D4 of 15 Dec 2026, owner direction 6): the MANUAL Sync Inverter Clock is NOT an unguarded route to grid charging
// ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
// The sync writes the NTP time into the inverter's clock (registers 22..24). The inverter decides which TOU slot runs from ITS clock, so a sync can make a Grid charge slot run that was not running (a clock that
// was behind or ahead by hours; the RTC stalls are a known inverter characteristic) with none of the tests of a guarded start (import headroom on trusted data, the 10 minute watch). Round 2 (FW2) found it and
// recorded it as a residual path; the owner's direction 6 and decision D4 close it for the MANUAL route. The AUTOMATIC corrector is NOT changed: it corrects towards true time, the same class as the inverter's
// own schedule, and is recorded as a residual path.
//
// The rule (one shared model with the TOU editor guard: the slot model of r1_live_slot_mask, the 300 s start margin kSlotDueSoonS, the Grid bit 0 of the source word, register 232 bit 0): with the time of day
// the clock will have AFTER the sync (the NTP time) and the time of day it has NOW (the NTP time plus the offset of the last read of the inverter clock), a sync is REFUSED when a Grid charge slot is live
// (runs, or starts within 300 s) after it and was not live before it. A sync that changes no Grid slot state, or that only stops a running Grid slot, stays allowed. FAIL CLOSED: an untrusted slot table (a
// stale poll cache, no trusted clock, a time that is not an HHMM) refuses; when a Grid slot would be live after the sync and the inverter clock was not read within kReadingFreshMs (or the offset is not
// plausible) the sync is refused too (it cannot be shown to change nothing). When no Grid slot is live after the sync, or register 232 bit 0 is off, nothing can start and the sync is allowed whatever the
// inverter clock reads. Nothing is gated on import headroom: the manual sync is REFUSED, not admitted (decision D4). The leases, an owed stop and the latch keep their own refusal (r1_sync_blocked, N8), asked first.
constexpr int32_t kSyncDiffMaxS = 43200;  // the offset of the inverter clock is wrapped to +-12 hours by the glue (a larger one is not a clock reading)
constexpr int32_t kSyncClockAheadMs = 5000;  // a reading taken after the last 1 s tick is not old (now_ms may trail it); one that claims to be further ahead than this is not a reading of now (an uptime that wrapped)

// The glue reports every valid read of the inverter clock (diff_s = the inverter's time of day minus the NTP one, seconds) and every read that was not valid (an invalid register image, no NTP).
// FW7-04: the UTC offset of the dongle's clock (seconds, wrapped to -43200..43200): its local time of day minus the UTC time of day of the same instant (0 in winter, 3600 in British summer time). The glue states it with the
// inverter clock read and with every 1 s tick; a DST step changes it by an hour.
inline constexpr int32_t r1_utc_offset_s(int32_t local_sod, uint32_t epoch_s) {
  int32_t off = local_sod - (int32_t) (epoch_s % 86400u);
  if (off > 43200) off -= 86400;
  if (off < -43200) off += 86400;
  return off;
}

// FW7-04 (round 7, part I review F2-04): off_s is the UTC offset of the dongle's clock at the read (its local time of day minus the UTC one, seconds): the difference is the inverter's time of day minus the LOCAL one, so after a DST step
// (the offset changes by an hour, the inverter does not follow) the stored difference is wrong by that hour until the next read: r1_inverter_clock_fresh then says "not fresh" for the rest of the 90 s.
inline void r1_note_inverter_clock(R1Runtime &rt, uint32_t now_ms, int32_t diff_s, int32_t off_s = 0) {
  rt.inv_clock_have = true;
  rt.inv_clock_ms = now_ms;
  rt.inv_clock_diff_s = diff_s;
  rt.inv_clock_off_s = off_s;
}
inline void r1_note_inverter_clock_invalid(R1Runtime &rt) { rt.inv_clock_have = false; }

// The last read is valid, plausible and at most kReadingFreshMs old (a read taken after the last 1 s tick is not old: now_ms may trail it by up to kSyncClockAheadMs; a reading so old that its signed age
// wrapped negative, after more than 24 days without a read, is not fresh either).
inline bool r1_inverter_clock_fresh(const R1Runtime &rt, uint32_t now_ms, int32_t off_s = 0) {
  if (!rt.inv_clock_have || rt.inv_clock_ms == 0u) return false;
  if (rt.inv_clock_diff_s < -kSyncDiffMaxS || rt.inv_clock_diff_s > kSyncDiffMaxS) return false;
  if (rt.inv_clock_off_s != off_s) return false;  // FW7-04: the dongle's UTC offset stepped (DST) since the read: the stored difference no longer holds
  const int32_t age = (int32_t) (now_ms - rt.inv_clock_ms);
  return age >= -kSyncClockAheadMs && age <= (int32_t) kReadingFreshMs;
}

// Bit i of the result: slot i has a Grid source (bit 0 of its source word) and is live (runs, or starts within kSlotDueSoonS) at the time of day sod (seconds, 0..86399). The times must be usable HHMM words.
inline uint8_t r1_grid_live_mask_at(const R1Facts &f, int32_t sod) {
  const uint8_t live = r1_live_slot_mask(true, (uint16_t) (sod / 60), (uint8_t) (sod % 60), f.slot_time);
  uint8_t m = 0;
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if ((live & (1u << i)) != 0 && (f.slot_source[i] & 1u) != 0) m = (uint8_t) (m | (1u << i));
  }
  return m;
}

struct SyncPlan {
  uint8_t reason = SH_NONE;  // SH_NONE = the sync may go on
  uint8_t slots = 0;         // the Grid slots (bit i = slot i + 1) that the new time would make live (SH_WOULD_RUN) or that are live after it (SH_CLOCK_UNKNOWN)
};

// The decision, pure: the facts of the 1 s tick (the live table of the poll cache and the NTP time of day), whether the last read of the inverter clock is usable and its offset.
inline SyncPlan r1_sync_plan(const R1Facts &f, bool clock_ok, int32_t diff_s) {
  SyncPlan p;
  bool times_ok = true;
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if (r1_slot_start_min(f.slot_time[i]) < 0) times_ok = false;
  }
  if (!f.slot_table_ok || !times_ok || f.minute_of_day >= 1440 || f.second_of_minute > 59) {
    p.reason = SH_TABLE_UNKNOWN;
    return p;
  }
  if ((f.reg232 & 1u) == 0) return p;  // the global grid charge enable is off: nothing can charge from the grid, before or after
  const int32_t sod = (int32_t) f.minute_of_day * 60 + (int32_t) f.second_of_minute;
  const uint8_t after = r1_grid_live_mask_at(f, sod);
  if (after == 0) return p;  // no Grid slot is live at the corrected time: a sync can start nothing (it may stop one)
  if (!clock_ok || diff_s < -kSyncDiffMaxS || diff_s > kSyncDiffMaxS) {
    p.reason = SH_CLOCK_UNKNOWN;
    p.slots = after;
    return p;
  }
  const int32_t inv = (((sod + diff_s) % 86400) + 86400) % 86400;  // the time of day of the inverter now
  const uint8_t before = r1_grid_live_mask_at(f, inv);
  const uint8_t fresh = (uint8_t) (after & (uint8_t) ~before);
  if (fresh != 0) {
    p.reason = SH_WOULD_RUN;
    p.slots = fresh;
  }
  return p;
}

// The guard: true = the sync is REFUSED (nothing may be written; rt.sync_held, rt.sync_reason and rt.sync_slots say why), false = it may go on. Asked by the button's admission, last of its conjunction,
// once per press, and again by the 1 s tick before it dispatches a queued RETRY of a manual correction. Every refusal is one event line (kind SYNC, result REFUSED).
inline bool r1_sync_hold(R1Runtime &rt, const R1Facts &f) {
  rt.sync_held = false;
  rt.sync_reason = SH_NONE;
  rt.sync_slots = 0;
  const SyncPlan p = r1_sync_plan(f, r1_inverter_clock_fresh(rt, f.now_ms, f.utc_offset_s), rt.inv_clock_diff_s);
  if (p.reason == SH_NONE) return false;
  rt.sync_held = true;
  rt.sync_reason = p.reason;
  rt.sync_slots = p.slots;
  char d[120];
  TextOut t(d, sizeof(d));
  if (p.reason == SH_WOULD_RUN) {
    char sl[24];
    slots_text(p.slots, sl, sizeof(sl));
    t.add("a manual clock sync that would make Grid slot ");
    t.add(sl);
    t.add(" run was refused (offset ");
    r1_add_int(t, rt.inv_clock_diff_s);
    t.add(" s); nothing written");
  } else {
    t.add("a manual clock sync was refused: the state of the Grid slots after it cannot be shown; nothing written");
  }
  r1_event(rt, f.now_ms, "SYNC", p.reason == SH_WOULD_RUN ? "GRID_SLOT_WOULD_RUN" : p.reason == SH_CLOCK_UNKNOWN ? "INVERTER_CLOCK_UNKNOWN" : "SLOT_TABLE_UNKNOWN", "REFUSED", d);
  return true;
}

// The button's refusal branch: true once after the guard refused (and clears the mark), so the owner text is the guard's and not the legacy one.
inline bool r1_sync_take_hold(R1Runtime &rt) {
  const bool h = rt.sync_held;
  rt.sync_held = false;
  return h;
}

// The owner text of a refusal (plain ASCII, at most 200 characters): what was refused, why, that nothing was written, and the way on.
inline void r1_sync_hold_text(uint8_t reason, uint8_t slots, char *buf, size_t cap) {
  TextOut t(buf, cap > 200 ? 200 : cap);
  t.add("Manual sync REFUSED - ");
  if (reason == SH_WOULD_RUN) {
    char sl[24];
    slots_text(slots, sl, sizeof(sl));
    t.add("it would start grid charge slot ");
    t.add(sl);
    // FW5-11 (round 5, part G review F10): the automatic clock correction (an error of 300 s or more, two reads, allowed during leases; decision D4) can still write the same time within about 2 minutes: the refusal says so
    // (the text was "Let it start by its own time, or use the guarded Gentle or Free Power start", which promised more than the refusal gives). At most 200 characters with all six slots named.
    t.add(", not running now; nothing written. Automatic clock correction can still change it. Wait for its own start or use the guarded start");
  } else if (reason == SH_CLOCK_UNKNOWN) {
    t.add("the inverter clock was not read in the last 90 s, so ECCO cannot tell whether the new time would start grid charging; nothing written; try again in a minute");
  } else {
    t.add("the inverter's charge schedule was not read in the last 90 s, so ECCO cannot tell whether the new time would start grid charging; nothing written; try again in a minute");
  }
}

// ---------------------------------------------------------------------------------------------------------------------
// D4k: the baseline re-tick of a PLANNED stop (OP-10, SC-4: the only automatic Grid re-enable besides the URM's FULL mode)
// ---------------------------------------------------------------------------------------------------------------------
// Everything else must be closed: no lease, no latch, no F4, no recovery episode, a trusted clock, the profile VALID, the CT and the import data trusted, the planned record durable.
inline bool r1_bt_quiet(const R1Runtime &rt, const R1Facts &f) {
  if (!r1_planned_owed(rt) || rt.bt.gave_up) return false;
  if (!f.clock_trusted || f.profile_class != PC_VALID) return false;
  if (f.obligation_open || urm_latch(rt.urm) || f4_pending(rt.urm.f4) || rt.urm.stage != UST_IDLE || rt.urm.durable_lost) return false;
  if (!rt.import_trusted || !rt.ct_fresh) return false;
  if (rt.planned_commit_owed) return false;
  return true;
}

// The slots the re-tick may take now: owed, still ticked by the saved profile and tickable (not running, not due within kSlotDueSoonS).
inline uint8_t r1_bt_candidates(const R1Runtime &rt, const R1Facts &f) { return (uint8_t) (rt.planned.owed_mask & r1_profile_grid_mask(f) & f.tickable_mask & 0x3Fu); }

inline void r1_bt_set_owed(R1Runtime &rt, uint8_t owed) {
  if (owed == 0) {
    rt.planned = seal_planned(PlannedStopRecordV1{});
  } else {
    PlannedStopRecordV1 r = rt.planned;
    r.owed_mask = owed;
    rt.planned = seal_planned(r);
  }
  rt.planned_commit_owed = true;
}

inline void r1_bt_fail(R1Runtime &rt, const R1Facts &f, const char *why) {
  BaselineTick &b = rt.bt;
  b.phase = BT_IDLE;
  b.have_fail = true;
  b.fail_ms = f.now_ms;
  b.fails = (uint8_t) (b.fails + 1);
  if (b.fails >= kBtMaxFails) {
    b.gave_up = true;
    r1_event(rt, f.now_ms, "BASELINE", "TICK", "GAVE_UP", why);
  } else {
    r1_event(rt, f.now_ms, "BASELINE", "TICK", "FAILED", why);
  }
}

inline R1Io r1_bt_next(R1Runtime &rt, const R1Facts &f) {
  BaselineTick &b = rt.bt;
  const R1Io none = r1_make_io(IO_NONE, IP_NONE, 0, 0, 0);
  if (!r1_planned_owed(rt)) {
    b.phase = BT_IDLE;
    return none;
  }
  // a record the saved profile no longer backs (the owner saved a profile that does not tick the owed slots) owes nothing: clear it
  if (b.phase == BT_IDLE && f.profile_class == PC_VALID && !rt.planned_commit_owed && (rt.planned.owed_mask & r1_profile_grid_mask(f)) == 0) {
    r1_bt_set_owed(rt, 0);
    r1_event(rt, f.now_ms, "BASELINE", "CLEARED", "NOTHING_OWED", "the saved profile no longer ticks the owed slots");
    return none;
  }
  if (b.phase != BT_IDLE && (!r1_bt_quiet(rt, f) || !f.bus_free)) {  // the situation changed between two steps: stop, say nothing, ask again later
    if (b.phase != BT_VERIFY || !r1_bt_quiet(rt, f)) b.phase = BT_IDLE;
    return none;
  }
  switch (b.phase) {
    case BT_IDLE: {
      if (!r1_bt_quiet(rt, f) || !f.bus_free || rt.inflight != IP_NONE) return none;
      if (!baseline_due(rt.planned, f.clock_trusted, f.epoch, elapsed_ms(f.now_ms, rt.planned_since_ms) / 1000u)) return none;
      if (r1_bt_candidates(rt, f) == 0) return none;
      if (b.have_fail && elapsed_ms(f.now_ms, b.fail_ms) < kBtRetryS * 1000u) return none;
      return r1_begin(rt, f, IP_BT_READ_A, IO_READ, kRegFullAFirst, 0, kRegFullACount);
    }
    case BT_READ_SRC:
      return r1_begin(rt, f, IP_BT_READ_SRC, IO_READ, kRegFullBFirst, 0, kRegFullBCount);  // FW7-03: read B (241..293): the source words AND the six slot times, in one fresh read
    case BT_GATE: {
      GateIn g;
      g.kind = RK_RETICK_SOURCE;
      g.live_a = b.live_a;
      g.grid_active = true;  // the charger resumes at the live current whenever any Grid slot runs: the worst case is asked
      g.bus_quiet = f.bus_free;
      g.ownership_ok = true;  // the source word was read a moment ago and is still OFF
      if (((f.tickable_mask >> b.slot) & 1u) != 0) {
        g.discharge_rule = DR_NEVER;  // FW5-01: the slot is not running (a tickable slot, asked again NOW: it may have become due since the read), so this re-tick cannot stop the battery: its discharge is not counted (the evening baseline re-tick with the battery covering the house was held and kept the planned stop owed)
        // FW6-01: ... and cannot start the charger either, so the planned charge is not judged against the house load of this moment (the evening baseline re-tick with 2 kW on the grid was held and kept the planned stop owed); the inverter's
        // own clock must have been read (else the whole test stays). FW7-03 (part I review F2-03): ... and the slot times must be those of this step's own fresh read (b.times: registers 250..255 read a moment ago), not only the poll cache's
        // (up to 90 s old: the display may have moved the slot to start now): the mask came from the cache, so it counts only when the cache shows the very times just read; otherwise the whole old test applies to this tick
        g.idle_slot = f.inv_view_ok && r1_times_equal(b.times, f.slot_time);
        // FW8-01 (round 8, part J review V3-01): ... and the battery's discharge is NOT counted only on those same fresh times too: with a cache that is behind the registers (the display moved the slot to start now less than 90 s ago) the mask
        // "tickable" is not a proof, the battery covering the house (the CT reads about 0) would not be added, and the tick would start the charger at once: the rule is then the one for any other slot (the whole old test)
        if (!r1_times_equal(b.times, f.slot_time)) g.discharge_rule = DR_BY_KIND;
      }
      const GateOut o = r1_gate_core(rt, f, g);
      if (o.decision != GD_ALLOW) {  // HOLD is a normal outcome: asked again after kBtRetryS, not a failure
        b.phase = BT_IDLE;
        b.have_fail = true;
        b.fail_ms = f.now_ms;
        return none;
      }
      b.written = (uint16_t) (b.src[b.slot] | 1u);
      return r1_begin(rt, f, IP_BT_WRITE, IO_WRITE, (uint16_t) (kRegSourceFirst + b.slot), b.written, 1);
    }
    case BT_VERIFY:
      if (elapsed_ms(f.now_ms, b.write_ms) < kBtVerifyGapMs) return none;
      return r1_begin(rt, f, IP_BT_VERIFY, IO_READ, kRegSourceFirst, 0, kF4ReadCount);
    default:
      b.phase = BT_IDLE;
      return none;
  }
}

inline void r1_bt_result(R1Runtime &rt, const R1Facts &f, uint8_t purpose, bool ok, const uint16_t *v) {
  BaselineTick &b = rt.bt;
  if (!ok) {
    r1_bt_fail(rt, f, purpose == IP_BT_WRITE ? "the source word write failed" : "a read failed");
    return;
  }
  switch (purpose) {
    case IP_BT_READ_A:
      b.live_a = v[0];
      if (b.live_a < kStepA || b.live_a > kMaxCurrentA) r1_bt_fail(rt, f, "register 230 does not read as a plausible current");
      else b.phase = BT_READ_SRC;
      break;
    case IP_BT_READ_SRC: {
      for (uint8_t i = 0; i < kSlotCount; i++) {
        b.src[i] = v[kRegSourceFirst - kRegFullBFirst + i];  // FW7-03: read B: the source words at offset 33 ...
        b.times[i] = v[kRegTimeFirst - kRegFullBFirst + i];  // ... and the six slot times at offset 9
      }
      const uint8_t grid = r1_profile_grid_mask(f);
      uint8_t already = 0;
      for (uint8_t i = 0; i < kSlotCount; i++) {
        if ((b.src[i] & 1u) != 0) already = (uint8_t) (already | (1u << i));
      }
      const uint8_t owed = rt.planned.owed_mask;
      const uint8_t still = (uint8_t) (owed & grid & ~already);
      if (still != owed) {  // a slot the owner re-ticked meanwhile (or the profile no longer ticks) is no longer owed
        r1_bt_set_owed(rt, still);
        r1_event(rt, f.now_ms, "BASELINE", still == 0 ? "CLEARED" : "REDUCED", "ALREADY_TICKED", "an owed slot is already ticked or no longer in the saved profile");
      }
      const uint8_t cand = (uint8_t) (still & f.tickable_mask & 0x3Fu);
      if (cand == 0) {
        b.phase = BT_IDLE;
        break;
      }
      uint8_t k = 0;
      while (k < kSlotCount && ((cand >> k) & 1u) == 0) k++;
      b.slot = k;
      b.phase = BT_GATE;
      break;
    }
    case IP_BT_WRITE:
      b.write_ms = f.now_ms;
      b.phase = BT_VERIFY;
      break;
    case IP_BT_VERIFY: {
      if (v[b.slot] != b.written) {
        r1_bt_fail(rt, f, "the source word did not read back as written");
        break;
      }
      r1_note_raise(rt, f.now_ms);  // a re-tick is a raise: the 10 minute post-raise watch runs
      b.ticked = b.ticked + 1;
      b.fails = 0;
      b.have_fail = false;
      b.phase = BT_IDLE;
      char sl[24];
      slots_text((uint8_t) (1u << b.slot), sl, sizeof(sl));
      r1_event(rt, f.now_ms, "BASELINE", "TICK", "VERIFIED", sl);
      r1_bt_set_owed(rt, (uint8_t) (rt.planned.owed_mask & ~(1u << b.slot)));
      break;
    }
    default:
      break;
  }
}

inline R1Io r1_next_io(R1Runtime &rt, const R1Facts &f) {
  if (rt.inflight != IP_NONE) {
    if (elapsed_ms(f.now_ms, rt.inflight_ms) >= kInflightTimeoutMs) {  // the safety net: a result that never came is a failure
      r1_io_result(rt, f, false, nullptr, 0);
    } else {
      return r1_make_io(IO_WAIT, IP_NONE, 0, 0, 0);
    }
  }
  const UrmEnv e = r1_env_live(rt, f);
  UrmAction a;
  for (uint8_t i = 0; i < 8; i++) {  // a WAIT that changed the machine's state is progress: ask again at once
    const uint8_t s0 = rt.urm.stage, p0 = rt.urm.f4.phase, h0 = rt.urm.holds;
    const bool c0 = rt.urm.commit_owed;
    a = urm_step(rt.urm, e);
    if (a.kind != UA_WAIT && a.kind != UA_NONE) break;
    if (s0 == rt.urm.stage && p0 == rt.urm.f4.phase && h0 == rt.urm.holds && c0 == rt.urm.commit_owed) break;
  }
  switch (a.kind) {
    case UA_COMMIT: return r1_begin(rt, f, IP_COMMIT, IO_COMMIT_RECORD, 0, 0, 0);
    case UA_F4_READ: return r1_begin(rt, f, IP_F4_READ, IO_READ, kRegSourceFirst, 0, kF4ReadCount);
    case UA_F4_WRITE: return r1_begin(rt, f, IP_F4_WRITE, IO_WRITE, a.reg, a.value, 1);
    case UA_READ_FULL: return r1_full_read(rt, f, 0);
    case UA_WRITE: return r1_begin(rt, f, IP_URM_WRITE, IO_WRITE, a.reg, a.value, 1);
    case UA_TERMINATE:
      rt.terminate_requests = rt.terminate_requests + 1;
      return r1_begin(rt, f, IP_TERMINATE, IO_TERMINATE, 0, 0, 0);
    default: break;
  }
  if (f4_pending(rt.urm.f4) || (urm_active(rt.urm) && rt.urm.stage != UST_HOLD)) return r1_make_io(IO_WAIT, IP_NONE, 0, 0, 0);  // the URM owns the bus until it is idle or holding
  // F-04: the PROTECTIVE step-down of register 230 is served BEFORE any storage commit: a commit that keeps failing (a full or faulty store) must never starve the import governor (priority inversion)
  if (!urm_active(rt.urm) && rt.sd.wanted && !rt.sd.done && rt.sd.tries < kStepDownTries && f.bus_free && (!rt.sd.have_last || elapsed_ms(f.now_ms, rt.sd.last_ms) >= kStepDownGapMs)) {
    rt.sd.last_ms = f.now_ms;
    rt.sd.have_last = true;
    if (rt.sd.phase == SD_WRITE) return r1_begin(rt, f, IP_SD_WRITE, IO_WRITE, kRegCurrent, f.protective_floor_a, 1);
    rt.sd.phase = rt.sd.phase == SD_VERIFY ? (uint8_t) SD_VERIFY : (uint8_t) SD_READ;
    return r1_begin(rt, f, IP_SD_READ, IO_READ, kRegCurrent, 0, 1);
  }
  // the URM is idle or holding: the small records (storage only); a failed one is asked again only after kSmallRetryMs (F-04)
  const bool small_due = !rt.small_failed || elapsed_ms(f.now_ms, rt.small_fail_ms) >= kSmallRetryMs;
  if (small_due && rt.planned_commit_owed) {
    rt.small_inflight = SMALL_PLANNED;
    return r1_begin(rt, f, IP_COMMIT_SMALL, IO_COMMIT_SMALL, SMALL_PLANNED, 0, 0);
  }
  if (small_due && rt.inhibit_commit_owed) {
    rt.small_inflight = SMALL_INHIBIT;
    return r1_begin(rt, f, IP_COMMIT_SMALL, IO_COMMIT_SMALL, SMALL_INHIBIT, 0, 0);
  }
  if (small_due && rt.settings_commit_owed) {
    rt.small_inflight = SMALL_SETTINGS;
    return r1_begin(rt, f, IP_COMMIT_SMALL, IO_COMMIT_SMALL, SMALL_SETTINGS, 0, 0);
  }
  if (small_due && rt.ring_commit_owed) {
    rt.small_inflight = SMALL_RING;
    return r1_begin(rt, f, IP_COMMIT_SMALL, IO_COMMIT_SMALL, SMALL_RING, 0, 0);
  }
  if (urm_active(rt.urm)) return r1_make_io(IO_NONE, IP_NONE, 0, 0, 0);  // a held episode needs no step-down and no watch read: F4 already stopped the charge
  {
    const R1Io bt = r1_bt_next(rt, f);  // D4k: the baseline re-tick of a planned stop
    if (bt.kind != IO_NONE) return bt;
  }
  // the watch read is two reads (A, then B): once A is in, B follows at once; a new pair is due once per kIdleWatchPeriodS
  const bool watch_due = !rt.watch_read_have || elapsed_ms(f.now_ms, rt.watch_read_ms) >= kIdleWatchPeriodS * 1000u;
  if (f.idle_watch_enabled && f.unexplained_enabled && f.bus_free && (watch_due || (rt.full_phase == 1 && rt.full_owner == 1))) {
    if (rt.full_phase == 0) {
      rt.watch_read_have = true;
      rt.watch_read_ms = f.now_ms;
    }
    return r1_full_read(rt, f, 1);
  }
  return r1_make_io(IO_NONE, IP_NONE, 0, 0, 0);
}

// The result of the operation in flight. v/n: the registers of a read (n >= count when ok).
inline void r1_io_result(R1Runtime &rt, const R1Facts &f, bool ok, const uint16_t *v, size_t n) {
  const uint8_t p = rt.inflight;
  const uint16_t count = rt.inflight_count;
  rt.inflight = IP_NONE;
  const UrmEnv e = r1_env_live(rt, f);
  if (ok && (p == IP_F4_READ || p == IP_FULL_A || p == IP_FULL_B || p == IP_SD_READ || p == IP_BT_READ_A || p == IP_BT_READ_SRC || p == IP_BT_VERIFY) && (v == nullptr || n != count)) ok = false;  // F-06: EXACTLY the registers asked for
  if (ok && r1_purpose_is_modbus(p)) r1_modbus_ok(rt, f.now_ms);  // FW-075: only an operation that really went over the Modbus bus; a durable commit is not an inverter answer
  switch (p) {
    case IP_COMMIT:
      urm_on_commit(rt.urm, ok, e);
      break;
    case IP_COMMIT_SMALL:
      rt.small_failed = !ok;  // F-04: a failure backs the small commits off for kSmallRetryMs
      rt.small_fail_ms = f.now_ms;
      if (ok) {
        if (rt.small_inflight == SMALL_PLANNED) rt.planned_commit_owed = false;
        else if (rt.small_inflight == SMALL_INHIBIT) rt.inhibit_commit_owed = false;
        else if (rt.small_inflight == SMALL_SETTINGS) rt.settings_commit_owed = false;
        else if (rt.small_inflight == SMALL_RING) rt.ring_commit_owed = false;
      }
      rt.small_inflight = 0;
      break;
    case IP_F4_READ: {
      uint16_t w[kSlotCount] = {0, 0, 0, 0, 0, 0};
      if (ok) {
        for (uint8_t i = 0; i < kSlotCount; i++) w[i] = v[i];
      }
      urm_on_f4_read(rt.urm, ok, w, e);
      break;
    }
    case IP_F4_WRITE:
      urm_on_f4_write(rt.urm, ok, e);
      break;
    case IP_FULL_A:
      if (ok) {
        for (uint8_t i = 0; i < kRegFullACount; i++) rt.full_a[i] = v[i];
        rt.full_a_ms = f.now_ms;
        rt.full_phase = 1;
      } else {
        rt.full_phase = 0;
        if (rt.full_owner == 0) urm_on_read(rt.urm, false, UrmLive{}, e);
      }
      break;
    case IP_FULL_B: {
      rt.full_phase = 0;
      UrmLive live;
      if (ok) {
        live = r1_live_from_blocks(rt.full_a, v);
        r1_observe_full_read(rt, f, live);
      }
      if (rt.full_owner == 0) urm_on_read(rt.urm, ok, live, e);
      break;
    }
    case IP_URM_WRITE:
      urm_on_write(rt.urm, ok, e);
      break;
    case IP_SD_READ: {
      if (!ok) {
        rt.sd.tries = (uint8_t) (rt.sd.tries + 1);
        break;
      }
      const bool low = v[0] <= f.protective_floor_a;
      rt.sd.at_floor = low;
      if (low) {
        rt.sd.done = true;
        rt.sd.phase = SD_IDLE;
      } else {
        rt.sd.phase = SD_WRITE;  // decrease-only: the write follows only a read that showed a higher value
      }
      break;
    }
    case IP_SD_WRITE:
      rt.sd.tries = (uint8_t) (rt.sd.tries + 1);
      rt.sd.phase = ok ? (uint8_t) SD_VERIFY : (uint8_t) SD_READ;
      if (ok && !r1_owns_230(f) && !rt.unowned_floor) {  // FW4-13: no Gentle or Free Power lease owns register 230 and nothing will put it back: the Save must not store ECCO's own floor as the normal current
        rt.unowned_floor = true;
        r1_event(rt, f.now_ms, "WATCH", "FLOOR_UNOWNED", "STEPPED_DOWN", "register 230 was lowered with no lease that owns it; the profile Save is refused until it is restored (Stop grid charging, then Restore the saved profile)");
      }
      break;
    case IP_BT_READ_A:
    case IP_BT_READ_SRC:
    case IP_BT_WRITE:
    case IP_BT_VERIFY:
      r1_bt_result(rt, f, p, ok, v);
      break;
    default:
      break;
  }
  r1_f4_bookkeeping(rt, f);
}

// R2 finished (every automation ended in place).
inline void r1_terminated(R1Runtime &rt, const R1Facts &f, bool any_changed) {
  const UrmEnv e = r1_env_live(rt, f);
  if (rt.inflight == IP_TERMINATE) rt.inflight = IP_NONE;
  urm_on_terminated(rt.urm, any_changed, e);
  r1_f4_bookkeeping(rt, f);
}

// ---------------------------------------------------------------------------------------------------------------------
// The reboot policy (contract 4.5, architecture A4 O4-O8): never rely on ESPHome's 15 minute reboot timers
// ---------------------------------------------------------------------------------------------------------------------
// True ONCE every second while the device may reboot now: no API client for kRebootLossMs, AND quiescent - no lease, obligation, owed stop or recovery record, no recovery latch, no F4, no
// operation in flight, the bus free and the safety census clear (census_clear: nothing a restart would interrupt) - and the quiescence still holds kRebootRecheckMs after it was first seen.
// Any lease, obligation, latch or owed stop, at any time, keeps the device running (a restart is never the way out of an open obligation; the manager owns that). Comms back resets everything.
inline bool r1_reboot_due(R1Runtime &rt, const R1Facts &f, bool comms_ok, bool census_clear) {
  RebootState &s = rt.reboot;
  if (comms_ok) {
    s = RebootState{};
    return false;
  }
  if (!s.lost) {
    s.lost = true;
    s.since_ms = f.now_ms;
    s.pending = false;
    return false;
  }
  if (elapsed_ms(f.now_ms, s.since_ms) < kRebootLossMs) return false;
  const bool quiescent = census_clear && f.bus_free && !r1_obligation_any(rt, f) && !urm_latch(rt.urm) && !f4_pending(rt.urm.f4) && rt.inflight == IP_NONE;
  if (!quiescent) {
    s.pending = false;
    return false;
  }
  if (!s.pending) {
    s.pending = true;
    s.pending_ms = f.now_ms;
    return false;
  }
  return elapsed_ms(f.now_ms, s.pending_ms) >= kRebootRecheckMs;
}

// ---------------------------------------------------------------------------------------------------------------------
// FW4-07 (round 4, review VA-spec F3 / VA-break F3): the R1 terms of the SAFETY CENSUS behind Safe To Flash and the gated Restart
// ---------------------------------------------------------------------------------------------------------------------
// The census of the firmware (ecco_safety_census) knew only the legacy leases and flags. A restart or a flash with the recovery latch set, a planned stop owed, a recovery record open, an F4 run pending, a record
// commit owed or an R1 bus operation in flight LOSES state: an owed planned stop would be reopened as a latched emergency at the boot, a held episode would settle again (and could undo a verified restore), an
// episode whose record commit is still owed would not exist. These two give the plain text of the first R1 term that applies ("" = none): BUSY terms are never overridable (a bus operation or an F4 run is writing now),
// OWED terms can be overridden by the owner's armed Restart (the boot path re-opens them from the durable markers) but keep Safe To Flash OFF.
// FW5-08 (round 5, part G review VC-04): an R1 record that is owed but has NOT failed yet is being stored right now (the attempt is made within a second): a restart then would lose it, so it is BUSY (never overridable) like an
// R1 bus operation. Once the commit has FAILED (a faulty or full store: the retry waits kSmallRetryMs, or the URM's own retry) the record cannot be stored by waiting, and a restart is the way out of a failing store: it is then
// OWED and the armed Restart override works, with its own words (r1_census_loses): the boot path does NOT re-open an unstored record, so the 419a49e..FW4 text "the boot path re-opens it from the durable markers" was false for it.
// FW6-02 (round 6, part H review VF-02): r1_next_io serves the SMALL records only while the recovery manager is idle or holding (and no F4 run is pending): during a restore run (R3, up to 21,600 s) a small record that is owed is NOT attempted, so
// it is not "being stored within a second": it is OWED (a restart loses it, the armed Restart override works) and must not stay BUSY for hours. The recovery record's own commit is served first at every stage and stays busy until it fails.
inline bool r1_small_commit_servable(const R1Runtime &rt) { return !f4_pending(rt.urm.f4) && (!urm_active(rt.urm) || rt.urm.stage == UST_HOLD); }
inline bool r1_commit_pending(const R1Runtime &rt) {
  return (rt.urm.commit_owed && !rt.urm.commit_failed) ||
         ((rt.planned_commit_owed || rt.inhibit_commit_owed || rt.settings_commit_owed || rt.ring_commit_owed) && !rt.small_failed && r1_small_commit_servable(rt));
}
inline bool r1_census_is_busy(const R1Runtime &rt) { return f4_pending(rt.urm.f4) || rt.inflight != IP_NONE || r1_commit_pending(rt); }
inline const char *r1_census_busy(const R1Runtime &rt) {
  if (f4_pending(rt.urm.f4)) return "an F4 stop of grid charging is in progress";
  if (rt.inflight != IP_NONE) return "an R1 inverter or storage operation is in progress";
  if (r1_commit_pending(rt)) return "an R1 record is being stored";
  return "";
}
// True when a restart would LOSE state that the boot path cannot rebuild: an R1 record that is not stored, or an END AND KEEP request that is waiting for its F4 run (the glue words the override text from it).
inline bool r1_census_loses(const R1Runtime &rt) {
  return rt.urm.commit_owed || rt.planned_commit_owed || rt.inhibit_commit_owed || rt.settings_commit_owed || rt.ring_commit_owed || rt.end_keep_pending;
}
// FW6-07 (round 6, part H review VF-07): the reason text of the override already names the thing that a restart loses when it is the unstored record or the waiting END AND KEEP request: the suffix is then the short "a restart LOSES it" instead
// of repeating the clause. `reason` is the text the census gave (ecco_unsafe_reason). Pure: no state.
inline bool r1_census_reason_names_loss(const char *reason) {
  return r1_streq(reason, "an R1 record is not stored yet") || r1_streq(reason, "an END AND KEEP GRID STOPPED request is waiting for its F4 run");
}
inline bool r1_census_is_owed(const R1Runtime &rt) {
  return urm_latch(rt.urm) || r1_record_open(rt) || r1_planned_owed(rt) || rt.urm.commit_owed || rt.planned_commit_owed || rt.inhibit_commit_owed || rt.settings_commit_owed || rt.ring_commit_owed ||
         rt.end_keep_pending;
}
inline const char *r1_census_owed(const R1Runtime &rt) {
  if (urm_latch(rt.urm) || r1_record_open(rt)) return "a recovery episode is open (the recovery latch is set)";
  if (r1_planned_owed(rt)) return "a planned stop still owes its baseline re-tick";
  if (rt.urm.commit_owed || rt.planned_commit_owed || rt.inhibit_commit_owed || rt.settings_commit_owed || rt.ring_commit_owed) return "an R1 record is not stored yet";
  if (rt.end_keep_pending) return "an END AND KEEP GRID STOPPED request is waiting for its F4 run";
  return "";
}

// ---------------------------------------------------------------------------------------------------------------------
// The owner's actions (SV-002)
// ---------------------------------------------------------------------------------------------------------------------
enum R1ExecResult : uint8_t { EX_OK = 0, EX_UNKNOWN_ACTION = 1, EX_BAD_CONFIRMATION = 2, EX_NEEDS_ARM = 3, EX_BAD_TARGET = 4, EX_REFUSED = 5 };

inline bool r1_confirm_equals(const char *confirmation, const char *word, uint32_t number) {
  char exp[48];
  TextOut t(exp, sizeof(exp));
  t.add(word);
  t.add(" ");
  t.add_uint(number);
  return r1_streq(confirmation, exp);
}

inline bool r1_confirm_equals_word(const char *confirmation, const char *word, const char *tail) {
  char exp[64];
  TextOut t(exp, sizeof(exp));
  t.add(word);
  t.add(" ");
  t.add(tail);
  return r1_streq(confirmation, exp);
}

// Returns EX_OK or why not; refusal is the URM's refusal code when result == EX_REFUSED. Every refusal is published in the request ack and the step text.
inline uint8_t r1_recovery_execute(R1Runtime &rt, const R1Facts &f, const char *action, const char *target_id, const char *confirmation, uint8_t *refusal) {
  uint8_t res = EX_OK;
  uint8_t ref = URF_OK;
  UrmEnv e = r1_env_live(rt, f);
  if (r1_streq(action, "RESTORE_PROFILE")) {
    if (!r1_confirm_equals(confirmation, "RESTORE", f.profile.generation)) res = EX_BAD_CONFIRMATION;
    else {
      ref = urm_owner_restore(rt.urm, e);
      if (ref != URF_OK) res = EX_REFUSED;
    }
  } else if (r1_streq(action, "REACTIVATE")) {
    if (!r1_confirm_equals(confirmation, "REACTIVATE", rt.urm.rec.event_seq)) res = EX_BAD_CONFIRMATION;
    else {
      ref = urm_owner_reactivate(rt.urm, e);
      if (ref != URF_OK) res = EX_REFUSED;
    }
  } else if (r1_streq(action, "ACCEPT")) {
    if (!f.arm_on) res = EX_NEEDS_ARM;
    else if (!r1_confirm_equals(confirmation, "ACCEPT", rt.urm.rec.event_seq)) res = EX_BAD_CONFIRMATION;
    else {
      ref = urm_owner_accept(rt.urm, e);
      if (ref != URF_OK) res = EX_REFUSED;
    }
  } else if (r1_streq(action, "SET_MODE")) {
    uint8_t mode = 255;
    if (r1_streq(target_id, "PROTECT_ONLY")) mode = MODE_PROTECT_ONLY;
    else if (r1_streq(target_id, "FULL")) mode = MODE_FULL;
    if (mode == 255) res = EX_BAD_TARGET;
    else if (!f.arm_on) res = EX_NEEDS_ARM;
    else if (!r1_confirm_equals_word(confirmation, "MODE", target_id)) res = EX_BAD_CONFIRMATION;
    else {
      urm_set_mode(rt.urm, mode);
      UrmSettingsV1 s;
      s.mode = mode;
      rt.settings = seal_settings(s);
      rt.settings_commit_owed = true;
    }
  } else {
    res = EX_UNKNOWN_ACTION;
  }
  if (refusal != nullptr) *refusal = ref;
  {  // the acknowledgement line (FW-080 form, used here for the owner actions as well)
    TextOut t(rt.request_ack, sizeof(rt.request_ack));
    t.add("seq=0;feat=RECOVERY;res=");
    t.add(res == EX_OK ? "ACCEPTED" : "REFUSED");
    t.add(";rc=");
    if (res == EX_OK) t.add("NONE");
    else if (res == EX_UNKNOWN_ACTION) t.add("UNKNOWN_ACTION");
    else if (res == EX_BAD_CONFIRMATION) t.add("BAD_CONFIRMATION");
    else if (res == EX_NEEDS_ARM) t.add("NEEDS_ARM");
    else if (res == EX_BAD_TARGET) t.add("BAD_TARGET");
    else t.add("URM_REFUSED");
    t.add(";up=");
    t.add_uint(f.now_ms / 1000u);
  }
  r1_event(rt, f.now_ms, "OWNER", action, res == EX_OK ? "ACCEPTED" : "REFUSED", res == EX_REFUSED ? "refused by the recovery manager" : "owner action");
  return res;
}

// The durable store of the profile and records works again (the owner saved the profile after a lost store).
inline void r1_durable_restored(R1Runtime &rt, const R1Facts &f) { urm_durable_restored(rt.urm, r1_env_live(rt, f)); }

// FW-080 for a plan or START request (the glue calls this once per request, published within 2 s).
inline void r1_set_request_ack(R1Runtime &rt, const R1Facts &f, uint32_t seq, const char *feat, bool accepted, uint8_t reason_code) {
  TextOut t(rt.request_ack, sizeof(rt.request_ack));
  char rn[40];
  r1_reason_name(reason_code, rn, sizeof(rn));
  t.add("seq=");
  t.add_uint(seq);
  t.add(";feat=");
  t.add(feat);
  t.add(";res=");
  t.add(accepted ? "ACCEPTED" : "REFUSED");
  t.add(";rc=");
  t.add(rn);
  t.add(";up=");
  t.add_uint(f.now_ms / 1000u);
}

// ---------------------------------------------------------------------------------------------------------------------
// Publication
// ---------------------------------------------------------------------------------------------------------------------
inline void r1_step_text(const R1Runtime &rt, char *buf, size_t cap) {
  TextOut t(buf, cap > 200 ? 200 : cap);
  const UrmMachine &m = rt.urm;
  switch (m.stage) {
    case UST_IDLE: t.add(f4_pending(m.f4) ? "F4 is running" : "idle"); break;
    case UST_COMMIT0: t.add("R0 recording the event"); break;
    case UST_P_READ: t.add("R1 checking whether grid charging must be stopped"); break;
    case UST_P_F4: t.add("R1 stopping grid charging (F4 "); t.add(f4_state_text(m.f4.state)); t.add(")"); break;
    case UST_P_LOWER_READ:
    case UST_P_LOWER_WRITE: t.add("R1 lowering settings to the saved profile"); break;
    case UST_TERMINATE: t.add("R2 ending automations in place"); break;
    case UST_FINAL_READ: t.add("R4 verifying the result"); break;
    case UST_R3_READ:
    case UST_R3_BEGIN:
    case UST_R3_WRITE:
    case UST_R3_CONFIRM:
      t.add("R3 restoring the saved profile, step ");
      t.add_uint(m.step.index);
      break;
    case UST_R3_WAIT: t.add("R3 waiting to retry (hold "); t.add_uint(m.holds); t.add(")"); break;
    case UST_HOLD: t.add("held until the owner acts"); break;
    default: t.add("unknown"); break;
  }
}

inline void r1_status_text(const R1Runtime &rt, char *buf, size_t cap) {
  switch (urm_published_state(rt.urm)) {
    case PS_NONE: r1_copy(buf, cap, "Recovery is idle: no fault."); break;
    case PS_PROTECTING: r1_copy(buf, cap, "ECCO is stopping grid charging and holding the system safe."); break;
    case PS_RESTORING: r1_copy(buf, cap, "ECCO is restoring your saved settings, one step at a time."); break;
    case PS_PROTECTED: r1_copy(buf, cap, "Grid charging is stopped. Nothing more is being changed until you decide."); break;
    case PS_PROTECTIVE_HOLD: r1_copy(buf, cap, "Needs your attention: some settings are held back or a protective step could not be completed."); break;
    case PS_RECOVERED: r1_copy(buf, cap, "Your saved settings are back in place. Confirm to resume automation."); break;
    default: r1_copy(buf, cap, "Recovery state unknown."); break;
  }
}

inline void r1_publish(const R1Runtime &rt, const R1Facts &f, R1Pub &p) {
  const uint32_t now = f.now_ms;
  const UrmMachine &m = rt.urm;
  const RecoveryRecordV2 &rec = m.rec;
  const uint8_t ps = urm_published_state(m);
  const bool armed = r1_obligation_any(rt, f);
  // F4
  r1_copy(p.f4_state, sizeof(p.f4_state), f4_state_text(m.f4.state));
  r1_copy(p.f4_last_reason, sizeof(p.f4_last_reason), f4_reason_text(rt.f4_last_reason));
  slots_text(rt.f4_last_slots, p.f4_last_slots, sizeof(p.f4_last_slots));
  p.f4_last_epoch = rt.f4_last_epoch == 0 ? kUnknownNum : (int32_t) rt.f4_last_epoch;
  // recovery
  r1_copy(p.recovery_state, sizeof(p.recovery_state), published_state_text(ps));
  p.recovery_required = urm_latch(m) || rec.state != RS_CLEAR;
  r1_copy(p.recovery_reason, sizeof(p.recovery_reason), recovery_reason_text(rec.state == RS_CLEAR ? (uint8_t) RR_NONE : rec.reason));
  r1_copy(p.recovery_result, sizeof(p.recovery_result), recovery_result_text(rec.result));
  held_back_text(rec.held_back_mask, rec.fault_code, p.recovery_held_back, sizeof(p.recovery_held_back));
  const bool fault = rec.held_back_mask != 0 || recovery_result_blocked(rec.result) || m.f4.state == F4_UNCONFIRMED || m.durable_lost;
  p.unresolved_fault = fault && ps != PS_NONE;
  if (p.unresolved_fault) r1_reason_name(rec.fault_code, p.recovery_fault_code, sizeof(p.recovery_fault_code));
  else r1_copy(p.recovery_fault_code, sizeof(p.recovery_fault_code), "NONE");
  p.recovery_event_seq = (int32_t) rec.event_seq;
  p.recovery_event_epoch = rec.event_epoch == 0 ? kUnknownNum : (int32_t) rec.event_epoch;
  r1_step_text(rt, p.recovery_step, sizeof(p.recovery_step));
  r1_copy(p.recovery_mode, sizeof(p.recovery_mode), urm_mode_text(m.mode));
  r1_readiness_text(rt, f, p.recovery_readiness, sizeof(p.recovery_readiness));
  p.recovery_ready = r1_streq(p.recovery_readiness, "READY") && urm_latch(m);
  p.urm_ready = f.profile_class == PC_VALID && f.profile_live_match && f.records_readable && f.lease_marker_witness && !m.durable_lost &&
                (m.mode == MODE_PROTECT_ONLY || m.mode == MODE_FULL);
  r1_status_text(rt, p.recovery_status, sizeof(p.recovery_status));
  // profile
  p.fallback_valid = f.profile_class == PC_VALID;
  p.fallback_live_match = f.profile_class == PC_VALID && f.profile_live_match;
  if (f.profile_class == PC_VALID) {
    p.profile_normal_current = f.profile.reg230;
    TextOut t(p.profile_targets, sizeof(p.profile_targets));
    for (uint8_t i = 0; i < kSlotCount; i++) {
      if (i > 0) t.add(",");
      t.add_uint(f.profile.reg268_273[i]);
    }
    TextOut v(p.profile_version, sizeof(p.profile_version));
    v.add("v2;g=");
    v.add_uint(f.profile.generation);
    if (f.cand_verdict[0] != '\0') {
      v.add(";cand=");
      v.add(f.cand_verdict);
    }
  } else {
    p.profile_normal_current = kUnknownNum;
    r1_copy(p.profile_targets, sizeof(p.profile_targets), "NONE");
    TextOut v(p.profile_version, sizeof(p.profile_version));
    v.add("NONE");
    if (f.cand_verdict[0] != '\0') {
      v.add(";cand=");
      v.add(f.cand_verdict);
    }
    if (f.profile_stale) v.add(";STALE");
  }
  // gate and protection data
  const int32_t est = r1_import_est(f);
  if (rt.import_trusted) {
    p.gate_headroom_w = gate_headroom_w(est, f.ceiling_latched_w);
    p.gate_safe_current_a = safe_current_a(est, f.ceiling_latched_w, 0, kMaxCurrentA);
    p.gate_import_estimate_w = est;
  } else {
    p.gate_headroom_w = kUnknownNum;
    p.gate_safe_current_a = kUnknownNum;
    p.gate_import_estimate_w = kUnknownNum;
  }
  r1_copy(p.gate_last_decision, sizeof(p.gate_last_decision), gate_decision_text(rt.gate_decision));
  r1_reason_name(rt.gate_reason, p.gate_last_reason, sizeof(p.gate_last_reason));
  p.post_raise_watch = watch_active(rt.watch, now);
  p.deadman_armed = armed;
  const int32_t rem = deadman_remaining_s(armed, rt.hb_have, now, rt.hb_last_ms, rt.boot_origin_ms, kSupervisionLostMs);
  p.deadman_remaining_s = rem < 0 ? kUnknownNum : rem;
  p.supervised_s = rt.sup_tracking ? (int32_t) (elapsed_ms(now, rt.sup_since_ms) / 1000u) : 0;
  p.ct_fresh = rt.ct_fresh;
  r1_copy(p.ct_state, sizeof(p.ct_state), ct_state_text(rt.ct_state));
  p.ct_age_s = rt.ct.have ? (int32_t) ct_age_s(rt.ct, now) : kUnknownNum;
  p.import_trusted = rt.import_trusted;
  r1_copy(p.protection_response, sizeof(p.protection_response), protection_response_text(rt.prot_out.response));
  p.inverter_link_ok = rt.link_have && elapsed_ms(now, rt.link_last_ms) <= kLinkOkWindowS * 1000u;
  // requests, inhibits, planned stop
  r1_copy(p.request_ack, sizeof(p.request_ack), rt.request_ack[0] == '\0' ? "NONE" : rt.request_ack);
  start_tokens_text(rt.start_tokens, p.start_inhibit, sizeof(p.start_inhibit));
  p.planned_stop_owed = r1_planned_owed(rt);
  slots_text(rt.planned.state == PSS_OWED ? rt.planned.owed_mask : (uint8_t) 0, p.planned_owed_slots, sizeof(p.planned_owed_slots));
  p.baseline_overdue = baseline_overdue(rt.planned, f.clock_trusted, f.epoch, elapsed_ms(now, rt.planned_since_ms) / 1000u);
  r1_copy(p.lease_adjustments, sizeof(p.lease_adjustments), rt.lease_adjustments[0] == '\0' ? "NONE" : rt.lease_adjustments);
  r1_copy(p.last_event, sizeof(p.last_event), rt.last_event[0] == '\0' ? "NONE" : rt.last_event);
  r1_copy(p.r1_contract, sizeof(p.r1_contract), kContractIdentity);
  // counters
  p.c_f4_runs = m.f4.runs;
  p.c_f4_unconfirmed = m.f4.unconfirmed;
  p.c_recoveries = rec.event_seq;
  p.c_gate_allowed = rt.c_gate_allowed;
  p.c_gate_held = rt.c_gate_held;
  p.c_unexplained = rec.unexplained_changes;
  p.c_start_inhibits = rt.c_start_inhibits;
  p.c_protection_untrusted = rt.c_protection_untrusted;
}

// ---------------------------------------------------------------------------------------------------------------------
// Glue helpers: publish only a CHANGED value. Duck-typed on the ESPHome entity (has_state(), state, publish_state()) so this header needs no ESPHome include. ESPHome (2026.8) hands a
// lambda's id(name) over as the entity POINTER, so the firmware calls the pointer overloads below; the reference overloads are the working form and serve host code that holds the object
// itself (the harness). Found by the full compile of 13 Dec (T-008): the lambda stub compile had passed a reference, so only the real generated source could show it.
// ---------------------------------------------------------------------------------------------------------------------
template<typename T> inline void pub_text(T &ent, const char *v) {
  if (!ent.has_state() || !r1_streq(ent.state.c_str(), v)) ent.publish_state(std::string(v));
}
template<typename T> inline void pub_bool(T &ent, bool v) {
  if (!ent.has_state() || ent.state != v) ent.publish_state(v);
}
template<typename T> inline void pub_num(T &ent, int32_t v) {
  if (v == kUnknownNum) {
    if (!ent.has_state() || ent.state == ent.state) ent.publish_state(NAN);  // NaN is the unknown state; NaN != NaN, so an unknown is published once
    return;
  }
  if (!ent.has_state() || ent.state != (float) v) ent.publish_state((float) v);
}
// The pointer forms (what the generated main.cpp passes): each forwards to the reference form, so the two can never differ.
template<typename T> inline void pub_text(T *ent, const char *v) {
  pub_text(*ent, v);
}
template<typename T> inline void pub_bool(T *ent, bool v) {
  pub_bool(*ent, v);
}
template<typename T> inline void pub_num(T *ent, int32_t v) {
  pub_num(*ent, v);
}

// The one runtime, its facts and its published values (function-local statics: the header is emitted after the ESPHome globals, so a global of these types is not possible).
inline R1Runtime &r1_rt() {
  static R1Runtime rt;
  return rt;
}
inline R1Facts &r1_facts() {
  static R1Facts f;
  return f;
}
inline R1Pub &r1_pub() {
  static R1Pub p;
  return p;
}
// The result buffer of the read in flight (the Modbus on_response copies its values here).
inline uint16_t *r1_io_buf() {
  static uint16_t b[64];
  return b;
}
constexpr size_t kIoBufWords = 64;

// ---------------------------------------------------------------------------------------------------------------------
// F-06: the binding of a Modbus reply to the operation that waits for it
// ---------------------------------------------------------------------------------------------------------------------
// The pump issues ONE operation per run and waits for its terminal. Each literal action is its own hub device and the hub gives every accepted request exactly ONE terminal (a response, an error, no response at the
// send-wait watchdog, or not sent). A terminal can arrive AFTER the pump gave up (the request sat in the hub's queue behind others), when the next operation is already waiting; the shared result buffer and flags of
// the first design then took a foreign reply for the waiting operation's own (a 53-word reply read as the six source words: F4 could write undecoded bits into the source words and report VERIFIED).
// The binder accepts a terminal ONLY when it is the terminal of the operation that waits: the pump is still waiting, the shape (read or write, register, count) equals the operation asked for, no earlier request of
// the same class is still outstanding (the terminals of one class come in the order of the requests), and a read carries EXACTLY the registers asked for. Anything else is counted and ignored, and a stale reply
// never touches the result buffer.
struct R1IoWait {
  bool await = false;      // the pump waits for the terminal of the operation it issued last
  bool done = false;       // that terminal arrived
  bool ok = false;
  uint8_t kind = IO_NONE;  // IO_READ or IO_WRITE
  uint16_t reg = 0;
  uint16_t count = 0;      // registers asked for (a write is one word)
  uint16_t rx = 0;         // registers the accepted reply delivered (a read)
  uint8_t pend_rd = 0;     // requests issued and not yet terminated, per class
  uint8_t pend_wr = 0;
  uint32_t pend_ms = 0;    // when both counters last were zero and rose (self-heal of a terminal that never came)
  uint32_t ignored = 0;    // terminals that were not the awaited one
};
inline R1IoWait &r1_io_wait() {
  static R1IoWait w;
  return w;
}
// The pump issues an operation (called by the first lambda of the pump, before the action runs).
inline void r1_wait_issue(R1IoWait &w, uint8_t kind, uint16_t reg, uint16_t count, uint32_t now_ms) {
  if ((w.pend_rd > 0 || w.pend_wr > 0) && elapsed_ms(now_ms, w.pend_ms) > kWaitStaleMs) {  // a terminal that never came must not blind the binding for ever
    w.pend_rd = 0;
    w.pend_wr = 0;
  }
  if (w.pend_rd == 0 && w.pend_wr == 0) w.pend_ms = now_ms;
  uint8_t &pend = kind == IO_READ ? w.pend_rd : w.pend_wr;
  if (pend < 255) pend = (uint8_t) (pend + 1);
  w.await = true;
  w.done = false;
  w.ok = false;
  w.kind = kind;
  w.reg = reg;
  w.count = count;
  w.rx = 0;
}
// A terminal of the action for (kind, reg, count): ok_reply = a response (true) or an error, no response or not sent (false); values / n = the registers of a read response; dest = the result buffer.
inline void r1_wait_terminal(R1IoWait &w, uint8_t kind, uint16_t reg, uint16_t count, bool ok_reply, const uint16_t *values, size_t n, uint16_t *dest, size_t dest_cap) {
  uint8_t &pend = kind == IO_READ ? w.pend_rd : w.pend_wr;
  const bool last_of_class = pend == 1;
  if (pend > 0) pend = (uint8_t) (pend - 1);
  const bool mine = w.await && !w.done && last_of_class && w.kind == kind && w.reg == reg && w.count == count;
  if (!mine) {
    w.ignored = w.ignored + 1;
    return;
  }
  bool ok = ok_reply;
  if (kind == IO_READ) {
    w.rx = (uint16_t) (n > 0xFFFFu ? 0xFFFFu : n);
    if (ok) {
      if (values == nullptr || dest == nullptr || n != (size_t) count || n > dest_cap) {
        ok = false;  // EXACTLY the registers asked for
      } else {
        for (size_t i = 0; i < n; i++) dest[i] = values[i];
      }
    }
  }
  w.ok = ok;
  w.done = true;
}
// The pump's end of the wait: the verdict of the accepted terminal (false when none arrived within the wait). The operation is no longer awaited: a late terminal is counted as ignored.
inline bool r1_wait_finish(R1IoWait &w) {
  const bool ok = w.done && w.ok;
  w.await = false;
  return ok;
}


// ---------------------------------------------------------------------------------------------------------------------
// Profile V2 sidecar (D4j, SV-006). The V1 Review and Save flow (arm, 'SAVE <review id>', the two-pass read, the V1 transaction) is UNCHANGED and stays the only way an owner
// saves a profile: a V1 Save that commits during THIS boot is followed by the V2 record, built from the very 31 words the owner reviewed and typed SAVE for (no default, no
// interpretation, never a migration of an older V1 record: that one reads PROFILE_STALE until the owner saves). The functions below are pure: the glue (the script
// r1_profile_v2_sync of the firmware) feeds them the words and performs the durable commit and the reread.
// ---------------------------------------------------------------------------------------------------------------------
constexpr size_t kProfileWords = 31;  // the V1 capture order (ecco_fallback_capture.h REGS): 244, 256..261, 268..273, 274..279, 232, 243, 248, 250..255, 230, 245, 247

// The V2 profile the firmware holds in RAM: the class of the stored record and a copy (meaningful only when cls == PC_VALID). Function-local static like the runtime.
struct R1ProfileCache {
  uint8_t cls = PC_NOT_CAPTURED;
  uint8_t load = RL_ABSENT;
  bool stale = false;    // a VALID record whose generation differs from the V1 record's (r1_profile_stale): not the owner's latest Save, never restored
  bool v1_only = false;  // no V2 record yet, but the V1 record is VALID (r1_profile_v1_only): the owner has not saved V2 (display only: nothing is usable either way)
  FallbackProfileV2 p{};
};
inline R1ProfileCache &r1_profile_cache() {
  static R1ProfileCache c;
  return c;
}

// The load of the stored V2 record (boot, and the reread after a commit): the class in the V1 class numbers; the copy is kept only for a VALID record.
inline void r1_profile_set_loaded(R1ProfileCache &c, uint8_t load, const ProfileV2Bytes &bytes) {
  const FallbackProfileV2 p = (load == RL_OK) ? decode_profile_v2(bytes) : FallbackProfileV2{};
  c.load = load;
  c.cls = classify_profile_v2(load, p);
  c.p = (c.cls == PC_VALID) ? p : FallbackProfileV2{};
}

// STALE (contract 8.1 and FW-040: the generation rises strictly across V1 and V2, and a V2 record carries the generation of the V1 Save it was built from): a VALID V2 record whose generation
// differs from the stored V1 record's is not the owner's latest decision (the sidecar commit of the newest Save did not happen, or an older firmware saved a V1 record after a rollback) and
// must never be restored. A V1 record that cannot be read (v1_known false) gives no generation to compare: nothing is demoted. Only a VALID record can be stale.
inline bool r1_profile_stale(const R1ProfileCache &c, bool v1_known, uint32_t v1_generation) {
  return c.cls == PC_VALID && v1_known && c.p.generation != v1_generation;
}

// The class the facts carry: a stale VALID record reads INVALIDATED (no START, no restore, no live match) until the next Save writes a fresh V2 record.
inline uint8_t r1_profile_class(const R1ProfileCache &c) {
  return (c.cls == PC_VALID && c.stale) ? (uint8_t) PC_INVALIDATED : c.cls;
}

// FW-040 in words: "a V1 record under the V1 tag is reported PROFILE_STALE until the owner saves V2". The V1 sensor itself is not changed (the V1 scripts stay byte-identical); the V2 view shows it:
// no V2 record at all (NOT_CAPTURED) while the V1 record is VALID. Display only, the class is NOT_CAPTURED either way.
inline bool r1_profile_v1_only(const R1ProfileCache &c, bool v1_valid) {
  return c.cls == PC_NOT_CAPTURED && v1_valid;
}

// What the version text shows as STALE: a demoted V2 record or a V1 record without a V2 one.
inline bool r1_profile_stale_shown(const R1ProfileCache &c) {
  return (c.cls == PC_VALID && c.stale) || c.v1_only;
}

// The V2 record for a Save: the words are copied as they are (the owner's values, never clamped), the generation and the capture time are the V1 record's, the nonce is the
// low 32 bits of the review id the owner confirmed, registers 210 and 211 are information only (a poll cache value or 0).
inline FallbackProfileV2 r1_profile_v2_from_words(const uint16_t *w, uint32_t generation, uint32_t captured_epoch, uint32_t save_nonce, uint16_t reg210, uint16_t reg211) {
  FallbackProfileV2 p{};
  p.magic = PROFILE_V2_MAGIC;
  p.schema = PROFILE_V2_SCHEMA;
  p.size = PROFILE_V2_SIZE;
  p.generation = generation;
  p.captured_epoch = captured_epoch;
  p.flags = 0;
  p.reg244 = w[0];
  for (size_t i = 0; i < kSlotCount; i++) {
    p.reg256_261[i] = w[1 + i];
    p.reg268_273[i] = w[7 + i];
    p.reg274_279[i] = w[13 + i];
    p.reg250_255[i] = w[22 + i];
  }
  p.reg232 = w[19];
  p.reg243 = w[20];
  p.reg248 = w[21];
  p.reg230 = w[28];
  p.reg245 = w[29];
  p.reg247 = w[30];
  p.reg210 = reg210;
  p.reg211 = reg211;
  p.save_nonce = save_nonce;
  return seal_profile_v2(p);
}

// The 31 words of a V2 record in the V1 capture order (the comparison with the V1 record the Save wrote).
inline void r1_profile_v2_words(const FallbackProfileV2 &p, uint16_t *w) {
  w[0] = p.reg244;
  for (size_t i = 0; i < kSlotCount; i++) {
    w[1 + i] = p.reg256_261[i];
    w[7 + i] = p.reg268_273[i];
    w[13 + i] = p.reg274_279[i];
    w[22 + i] = p.reg250_255[i];
  }
  w[19] = p.reg232;
  w[20] = p.reg243;
  w[21] = p.reg248;
  w[28] = p.reg230;
  w[29] = p.reg245;
  w[30] = p.reg247;
}

// The refusal of a Save the V2 domain cannot hold (checked BEFORE anything is stored: the owner sees the reason; never a clamp, never a default). Returns false with the reason
// when the words are not storable, true when they are.
inline bool r1_profile_v2_storable(const uint16_t *w, char *reason, size_t cap) {
  TextOut t(reason, cap);
  if (w[0] != 2) {
    t.add("register 244 reads ");
    t.add_uint(w[0]);
    t.add(" (a profile needs export limited, 2)");
    return false;
  }
  if (!normal_current_valid(w[28])) {
    t.add("register 230 reads ");
    t.add_uint(w[28]);
    t.add(" A (the declared normal current is 120..185 A in steps of 5)");
    return false;
  }
  for (size_t i = 0; i < kSlotCount; i++) {
    if (w[1 + i] < kTouPowerMinW || w[1 + i] > kTouPowerMaxW) {
      t.add("slot ");
      t.add_uint((uint32_t) i + 1);
      t.add(" power reads ");
      t.add_uint(w[1 + i]);
      t.add(" W (500..8000)");
      return false;
    }
    if (w[7 + i] > kSocMax) {
      t.add("slot ");
      t.add_uint((uint32_t) i + 1);
      t.add(" target reads ");
      t.add_uint(w[7 + i]);
      t.add(" (0..100)");
      return false;
    }
    if (w[13 + i] > 1) {
      t.add("slot ");
      t.add_uint((uint32_t) i + 1);
      t.add(" source word reads ");
      t.add_uint(w[13 + i]);
      t.add(" (0 or 1)");
      return false;
    }
  }
  return true;
}

// 9.4 (owner amendment b): the V2 verdict on the CURRENT review candidate, published BEFORE the owner types SAVE (appended to the profile version text as ";cand=<verdict>"; nothing is
// appended while there is no candidate). OK: a Save stores the V2 record. NOT_ELIGIBLE: the V1 review itself does not allow a Save (its own texts say why). REFUSED:<why>: the V2 domain
// cannot hold the 31 words, so a Save would store NOTHING new and invalidate the previous V2 profile (never a clamp, never a default): the owner sees the reason first.
inline void r1_candidate_verdict(bool cand_valid, bool cand_saveable, const uint16_t *w, char *out, size_t cap) {
  if (cap == 0) return;
  out[0] = '\0';
  if (!cand_valid) return;
  TextOut t(out, cap);
  if (!cand_saveable) {
    t.add("NOT_ELIGIBLE");
    return;
  }
  char why[96];
  if (r1_profile_v2_storable(w, why, sizeof(why))) {
    t.add("OK");
    return;
  }
  t.add("REFUSED:");
  t.add(why);
}

// ---------------------------------------------------------------------------------------------------------------------
// D4m: the LeaseRecordV2 sidecar (S-004, N1, L2): the latched import ceiling of a Gentle lease survives a reboot
// ---------------------------------------------------------------------------------------------------------------------
// The lease engine resets its latched ceiling to 11,000 W at every boot (it was RAM only): after a reboot the plan's own, lower ceiling was forgotten. The sidecar keeps a 32-byte record
// of the lease's extras next to the lease engine's own record (which is NOT replaced): the glue builds the WANTED record from the lease engine's globals once per second, commits it
// when it differs from the stored one (at most one attempt per kLeaseCommitGapMs, six failures in a row stop the attempts of this boot), and r1_boot puts the ceiling back.
constexpr uint32_t kLeaseCommitGapMs = 10000;
constexpr uint8_t kLeaseMaxFails = 6;
struct R1LeaseCache {
  bool known = false;                       // the stored record was loaded at boot or committed since
  uint8_t load = RL_ABSENT;                 // the boot load status
  LeaseRecordV2 rec = seal_lease(LeaseRecordV2{});  // what the store holds (a CLEAR record when it holds nothing readable)
  bool have_attempt = false;
  uint32_t attempt_ms = 0;
  uint8_t fails = 0;
};
inline R1LeaseCache &r1_lease_cache() {
  static R1LeaseCache c;
  return c;
}
inline void r1_lease_set_loaded(R1LeaseCache &c, uint8_t load, const LeaseBytes &b) {
  c = R1LeaseCache{};
  c.load = load;
  c.known = true;
  if (load == RL_OK) c.rec = decode_lease(b);
}

// The lease engine's state, as the glue reads it from the Gentle globals.
struct R1LeaseIn {
  bool open = false;  // a Gentle lease exists and its record is trusted
  uint16_t original_a = 0, floor_a = 0, max_a = 0;
  uint8_t forced = 0, changes = 0;
  uint32_t ceiling_w = 0, bound_s = 0, end_epoch = 0, start_epoch = 0;
  uint32_t cap_w = (uint32_t) kImportCeilingDefaultW;  // the LIVE import cap of the stored supply limit (default: the factory 63 A cap); the glue always sets it
  bool adjusted = false;  // register 230 is not at its original
  uint8_t planned_owed = 0;
};
// The record the store should hold now: the open lease's extras, else CLEAR. A latched ceiling that is out of range (or above the live cap) is stored as 0 (none: the 11 kW default); the lease engine
// never produces one, a corrupted RAM value must not make the sidecar write an unreadable record.
inline LeaseRecordV2 r1_lease_want(const R1LeaseIn &in) {
  LeaseRecordV2 r;
  if (!in.open) return seal_lease(r);
  r.state = LV2_ACTIVE;
  r.kind = LVK_GENTLE;
  r.adjusted_mask = in.adjusted ? 1 : 0;
  r.planned_owed_mask = (uint8_t) (in.planned_owed & 0x3F);
  r.original_a = in.original_a;
  r.staged_floor_a = in.floor_a;
  r.staged_max_a = in.max_a;
  r.forced_used = in.forced;
  r.changes_used = in.changes;
  const uint32_t cap = (uint32_t) bounded_cap_w((int32_t) in.cap_w);  // the live cap bounds what is stored (never above the envelope kLeaseCeilingMaxW)
  r.latched_ceiling_w = (in.ceiling_w >= kLeaseCeilingMinW && in.ceiling_w <= kLeaseCeilingMaxW && in.ceiling_w <= cap) ? in.ceiling_w : 0u;
  r.bound_s = in.bound_s;
  r.end_epoch = in.end_epoch;
  r.start_epoch = in.start_epoch;
  return seal_lease(r);
}
// A commit is due when the wanted record differs from the stored one in anything but the informational change counter, the previous attempt is at least kLeaseCommitGapMs old and the
// failures of this boot are not used up. The changed counter alone never costs a flash write.
inline bool r1_lease_commit_due(const R1LeaseCache &c, const LeaseRecordV2 &want, uint32_t now_ms) {
  if (!c.known || c.fails >= kLeaseMaxFails) return false;
  LeaseRecordV2 a = want, b = c.rec;
  a.changes_used = 0;
  b.changes_used = 0;
  a.binding = 0;
  b.binding = 0;
  if (encode_lease(a) == encode_lease(b)) return false;
  return !c.have_attempt || elapsed_ms(now_ms, c.attempt_ms) >= kLeaseCommitGapMs;
}
// The glue reports the commit: ok only when the record was committed AND read back equal.
inline void r1_lease_commit_result(R1LeaseCache &c, const LeaseRecordV2 &want, bool ok, uint32_t now_ms) {
  c.have_attempt = true;
  c.attempt_ms = now_ms;
  if (ok) {
    c.rec = want;
    c.load = RL_OK;
    c.fails = 0;
  } else {
    c.fails = (uint8_t) (c.fails + 1);
  }
}

// The live compare of FW-044 against the V2 profile: ON only when the profile is VALID, the poll cache is valid and at most 90 s old, and every E1 and CTX register equals.
inline bool r1_profile_live_match(const R1ProfileCache &c, const UrmLive &live, bool cache_fresh) {
  if (c.cls != PC_VALID || !cache_fresh) return false;
  if (c.stale) return false;  // D7: a record that is not the owner's latest Save never matches
  return urm_e1_equal(c.p, live) && urm_ctx_equal(c.p, live);
}

// An INVALIDATE of the V1 profile (the owner's, this boot) invalidates the V2 record the same way: the flag, the generation of the V1 record, resealed.
inline FallbackProfileV2 r1_profile_v2_invalidated(FallbackProfileV2 p, uint32_t generation) {
  p.flags = (uint16_t) (p.flags | PROFILE_V2_FLAG_INVALIDATED);
  if (generation > p.generation) p.generation = generation;
  return seal_profile_v2(p);
}

static_assert(kRegFullBFirst + kRegFullBCount - 1 >= kRegSourceLast, "read B covers the source words");
static_assert(kRegFullBFirst + 33 == kRegSourceFirst && kRegFullBFirst + 15 == kRegPowerFirst && kRegFullBFirst + 27 == kRegTargetFirst && kRegFullBFirst + 9 == kRegTimeFirst &&
                  kRegFullBFirst + 3 == kRegExportMode,
              "the offsets of read B");

}  // namespace ecco_r1
