// Host harness for firmware/include/ecco_r1_runtime.h (T-005 integration scenarios, T-006 reboot and fault injection at the runtime level).
//
// A SIMULATED inverter (registers 230..279), a SIMULATED durable store and a driver loop that does exactly what the firmware glue does: once per second it
// reports the CT sample and the heartbeat, fills the facts, calls r1_tick(), then performs the operations r1_next_io() asks for against the simulation and
// reports the results. Every scenario prints "PASS <name>" or "FAIL <name> <detail>"; the exit code is the number of failures (capped at 100).
//
// registry/tests/test_r1_runtime.py builds this file, runs it, requires every line to be PASS and then re-runs it against single-line MUTANTS of the header,
// each of which must produce at least one FAIL (or not compile).
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>

#include "ecco_gentle_charge.h"
#include "ecco_r1_runtime.h"

using namespace ecco_r1;

// F-21: the safety constants that the R1 headers and the Gentle header each carry are tied together here, at compile time (a drift in one header fails this build, and so every suite that builds this harness):
// the 11 kW import ceiling (its default and its maximum), the 500 W margin, the 30 kW CT plausibility bound and the 21,000 s lease bound.
static_assert(ecco_r1::kImportCeilingMaxW == (int32_t) ecco_gentle::kImportCeilingMaxW && ecco_r1::kImportCeilingMaxW == (int32_t) ecco_gentle::kImportCeilingDefaultW, "the 11,000 W import ceiling is the same in R1 and in Gentle");
static_assert(ecco_r1::kGateMarginW == ecco_gentle::kImportSpikeMarginW, "the 500 W margin is the same in R1 and in Gentle");
static_assert(ecco_r1::kGridPlausibleW == ecco_gentle::kGridPlausibleW, "the CT plausibility bound is the same in R1 and in Gentle");
static_assert(ecco_r1::kLeaseBoundS == ecco_gentle::kMaxLeaseS, "the 21,000 s lease bound is the same in R1 and in Gentle");

static int g_fail = 0;
static int g_pass = 0;

static void check(const char *name, bool ok, const char *detail = "") {
  if (ok) {
    g_pass++;
    std::printf("PASS %s\n", name);
  } else {
    g_fail++;
    std::printf("FAIL %s %s\n", name, detail);
  }
}

struct Wr {
  uint16_t reg;
  uint16_t value;
  uint32_t at_ms;
};

struct World {
  R1Runtime rt;
  R1Facts f;
  uint16_t reg[400];
  uint32_t now = 1000000;  // ms
  uint32_t last_ct_ms = 0;
  // feeds
  bool ct_on = true;
  bool ct_vary = true;
  int32_t ct_w = 1500;
  bool ha_on = true;
  uint32_t ticks = 0;
  // fault injection
  int fail_reads = 0;
  int fail_writes = 0;
  int fail_commits = 0;
  bool drop_results = false;
  int stuck_reg = -1;  // a register whose writes are acknowledged but never take effect (a verifying read then shows the old word)
  // logs
  std::vector<Wr> writes;
  int reads = 0;
  int record_commits = 0;
  int small_commits[5] = {0, 0, 0, 0, 0};
  int fail_small = 0;     // small-record commits that fail (-1 = every one)
  int small_attempts = 0;
  int terminates = 0;
  RecoveryRecordV2 stored{};
  bool stored_valid = false;
  uint32_t first_ct_loss_ms = 0;
};

static FallbackProfileV2 make_profile(uint32_t generation) {
  FallbackProfileV2 p{};
  p.magic = PROFILE_V2_MAGIC;
  p.schema = PROFILE_V2_SCHEMA;
  p.size = PROFILE_V2_SIZE;
  p.generation = generation;
  p.captured_epoch = 1797000000u;
  p.reg244 = 2;
  for (int i = 0; i < 6; i++) {
    p.reg256_261[i] = 4000;
    p.reg268_273[i] = (uint16_t) (i == 0 ? 100 : 5);
    p.reg274_279[i] = (uint16_t) (i == 0 ? 1 : 0);
    p.reg250_255[i] = (uint16_t) (100 * (i + 1));
  }
  p.reg232 = 1;
  p.reg243 = 0;
  p.reg248 = 1;
  p.reg230 = 185;
  return seal_profile_v2(p);
}

// The inverter as the profile describes it, with register 230 and the slot-1 source word as a Gentle lease would leave them.
static void set_regs(World &w, uint16_t r230, uint16_t src1) {
  std::memset(w.reg, 0, sizeof(w.reg));
  const FallbackProfileV2 p = make_profile(1);
  w.reg[230] = r230;
  w.reg[232] = p.reg232;
  w.reg[243] = p.reg243;
  w.reg[244] = p.reg244;
  w.reg[248] = p.reg248;
  for (int i = 0; i < 6; i++) {
    w.reg[250 + i] = p.reg250_255[i];
    w.reg[256 + i] = p.reg256_261[i];
    w.reg[268 + i] = p.reg268_273[i];
    w.reg[274 + i] = p.reg274_279[i];
  }
  w.reg[274] = src1;
}

static void init(World &w, bool valid_profile, bool obligation, uint16_t r230, uint16_t src1) {
  w.rt = R1Runtime{};
  w.f = R1Facts{};
  w.f.now_ms = w.now;
  w.f.clock_trusted = true;
  w.f.epoch = 1797000000u + w.now / 1000u;
  w.f.telemetry_online = true;
  w.f.grid_known = true;
  w.f.grid_connected = true;
  w.f.bus_free = true;
  w.f.obligation_open = obligation;
  w.f.feature_mask = obligation ? kFeatureGentle : 0;
  w.f.import_latest_w = 1500;
  w.f.import_mean30_w = 1500;
  w.f.supervision_stable = true;
  w.f.secs_to_slot_end = 3600;
  if (valid_profile) {
    w.f.profile_class = PC_VALID;
    w.f.profile = make_profile(1);
    w.f.profile_live_match = true;
  }
  set_regs(w, r230, src1);
  w.writes.clear();
  w.reads = 0;
  w.record_commits = 0;
  for (int i = 0; i < 5; i++) w.small_commits[i] = 0;
  w.fail_small = 0;
  w.small_attempts = 0;
  w.terminates = 0;
  w.stored_valid = false;
  w.fail_reads = w.fail_writes = w.fail_commits = 0;
  w.drop_results = false;
  w.stuck_reg = -1;
  w.ct_on = true;
  w.ct_vary = true;
  w.ha_on = true;
  w.ticks = 0;
  w.f.obligation_open = false;  // boot first (an obligation open AT boot is its own trigger, tested separately) ...
  w.f.feature_mask = 0;
  R1BootIn b;
  r1_boot(w.rt, w.f, b);
  w.f.obligation_open = obligation;  // ... then the lease opens
  w.f.feature_mask = obligation ? kFeatureGentle : 0;
  r1_heartbeat(w.rt, w.now);
  r1_ct_sample(w.rt, w.now, w.ct_w);
  w.last_ct_ms = w.now;
}

static void drive_io(World &w) {
  for (int i = 0; i < 16; i++) {
    const R1Io io = r1_next_io(w.rt, w.f);
    if (io.kind == IO_NONE || io.kind == IO_WAIT) return;
    switch (io.kind) {
      case IO_COMMIT_RECORD: {
        bool ok = true;
        if (w.fail_commits > 0) {
          w.fail_commits--;
          ok = false;
        }
        if (w.drop_results) return;
        if (ok) {
          w.stored = w.rt.urm.rec;
          w.stored_valid = true;
          w.record_commits++;
        }
        r1_io_result(w.rt, w.f, ok, nullptr, 0);
        break;
      }
      case IO_COMMIT_SMALL:
        w.small_attempts++;
        if (w.fail_small != 0) {
          if (w.fail_small > 0) w.fail_small--;
          r1_io_result(w.rt, w.f, false, nullptr, 0);
          break;
        }
        if (io.reg < 5) w.small_commits[io.reg]++;
        r1_io_result(w.rt, w.f, true, nullptr, 0);
        break;
      case IO_READ: {
        w.reads++;
        if (w.drop_results) return;
        if (w.fail_reads > 0) {
          w.fail_reads--;
          r1_io_result(w.rt, w.f, false, nullptr, 0);
          break;
        }
        uint16_t vals[64];
        for (uint16_t k = 0; k < io.count && k < 64; k++) vals[k] = w.reg[io.reg + k];
        r1_io_result(w.rt, w.f, true, vals, io.count);
        break;
      }
      case IO_WRITE: {
        Wr x;
        x.reg = io.reg;
        x.value = io.value;
        x.at_ms = w.now;
        w.writes.push_back(x);
        if (w.drop_results) return;
        if (w.fail_writes > 0) {
          w.fail_writes--;
          r1_io_result(w.rt, w.f, false, nullptr, 0);
          break;
        }
        if (io.reg != w.stuck_reg) w.reg[io.reg] = io.value;
        r1_io_result(w.rt, w.f, true, nullptr, 0);
        break;
      }
      case IO_TERMINATE:
        w.terminates++;
        r1_terminated(w.rt, w.f, false);
        break;
      default:
        return;
    }
  }
}

static void tick(World &w, int seconds) {
  for (int s = 0; s < seconds; s++) {
    w.now += 1000;
    w.ticks++;
    w.f.now_ms = w.now;
    w.f.epoch = w.f.clock_trusted ? 1797000000u + w.now / 1000u : 0u;
    if (w.ct_on) {
      r1_ct_sample(w.rt, w.now, w.ct_w + (w.ct_vary ? (int32_t) (w.ticks % 7) : 0));
      w.last_ct_ms = w.now;
    }
    if (w.ha_on && (w.ticks % 30) == 0) r1_heartbeat(w.rt, w.now);
    r1_tick(w.rt, w.f);
    drive_io(w);
  }
}

static int count_writes_to(const World &w, uint16_t reg) {
  int n = 0;
  for (const Wr &x : w.writes) {
    if (x.reg == reg) n++;
  }
  return n;
}

static bool all_ascii_bounded(const R1Pub &p) {
  const char *texts[] = {p.f4_state, p.f4_last_reason, p.f4_last_slots, p.recovery_state, p.recovery_reason, p.recovery_result, p.recovery_held_back,
                         p.recovery_fault_code, p.recovery_step, p.recovery_mode, p.recovery_readiness, p.recovery_status, p.gate_last_decision, p.gate_last_reason,
                         p.ct_state, p.protection_response, p.request_ack, p.start_inhibit, p.planned_owed_slots, p.lease_adjustments, p.last_event, p.r1_contract,
                         p.profile_targets, p.profile_version};
  for (const char *t : texts) {
    size_t n = std::strlen(t);
    if (n == 0 || n > 200) return false;
    for (size_t i = 0; i < n; i++) {
      if ((unsigned char) t[i] < 32 || (unsigned char) t[i] > 126) return false;
    }
  }
  return true;
}

// -----------------------------------------------------------------------------------------------------------------------------------------------
// Scenarios
// -----------------------------------------------------------------------------------------------------------------------------------------------
static void s_owner_stop() {
  static World w;
  init(w, false, true, 60, 0x0003);  // slot 1 has bit 0 (Grid) and bit 1 set; the other bits must survive
  w.reg[277] = 0x0001;               // slot 4 also ticked
  w.reg[279] = 0x8001;               // slot 6 ticked with an undecoded bit 15 that must survive
  w.f.clock_trusted = false;         // F4 needs no clock ...
  w.ha_on = false;                   // ... no Home Assistant ...
  w.ct_on = false;                   // ... and no CT data
  tick(w, 3);
  r1_stop_grid_charging(w.rt, w.f, "OWNER_STOP");
  check("owner stop: the RAM latch is set at the trigger, before any I/O", urm_latch(w.rt.urm) && w.rt.urm.f4.latch_ram && w.writes.empty());
  tick(w, 12);
  check("owner stop: slot 1 keeps its other bits (0x0003 -> 0x0002), slot 4 is cleared (1 -> 0), slot 6 keeps bit 15 (0x8001 -> 0x8000)", w.reg[274] == 0x0002 && w.reg[277] == 0x0000 && w.reg[279] == 0x8000);
  bool only_sources = !w.writes.empty();
  for (const Wr &x : w.writes) only_sources = only_sources && x.reg >= 274 && x.reg <= 279;
  check("owner stop: only registers 274..279 are written, and only the three words with a Grid bit", only_sources && w.writes.size() == 3);
  check("owner stop: 230 is never written without a valid profile", count_writes_to(w, 230) == 0);
  check("owner stop: F4 VERIFIED", w.rt.urm.f4.state == F4_VERIFIED && !f4_pending(w.rt.urm.f4));
  check("owner stop: the durable record was committed non-CLEAR before the end", w.record_commits >= 1 && w.stored_valid);
  check("owner stop: R2 terminate-in-place ran once", w.terminates == 1);
  check("owner stop: no profile -> PREEMPTED_NO_PROFILE, state PROTECTED, latch stays on until the owner acts",
        w.rt.urm.rec.result == RE_PREEMPTED_NO_PROFILE && urm_published_state(w.rt.urm) == PS_PROTECTED && urm_latch(w.rt.urm) && w.rt.urm.stage == UST_HOLD);
  R1Pub p;
  r1_publish(w.rt, w.f, p);
  check("owner stop: published F4 state, reason and slots", r1_streq(p.f4_state, "VERIFIED") && r1_streq(p.f4_last_reason, "OWNER_STOP") && r1_streq(p.f4_last_slots, "1,4,6"));
  check("owner stop: published recovery state and reason", r1_streq(p.recovery_state, "PROTECTED") && r1_streq(p.recovery_reason, "OWNER_STOP") && p.recovery_required);
  check("owner stop: every published text is ASCII, non-empty and at most 200 characters", all_ascii_bounded(p));
  check("owner stop: the last event line starts with EV/1 and names F4 or the URM", std::strncmp(p.last_event, "EV/1;seq=", 9) == 0);
  check("owner stop: the F4 run counter counts the run", p.c_f4_runs == 1 && p.c_recoveries == 1);
  const uint32_t before = (uint32_t) w.writes.size();
  tick(w, 20);
  check("owner stop: a held episode writes nothing more", w.writes.size() == before);
}

static void s_owner_stop_with_profile() {
  static World w;
  init(w, true, true, 185, 0x0001);  // the live state equals the profile (slot 1 ticked) apart from nothing: the lease is at the profile values
  tick(w, 3);
  r1_stop_grid_charging(w.rt, w.f, "SOMETHING_ELSE");  // any other text maps to HA_HAZARD
  tick(w, 25);
  check("hazard stop: the text is mapped to HA_HAZARD", w.rt.urm.rec.reason == RR_HA_HAZARD);
  check("hazard stop: slot 1 Grid bit cleared, the saved profile ticks it (a restrictive-only first release leaves it stopped)", w.reg[274] == 0);
  const int r230_writes = count_writes_to(w, 230);
  check("hazard stop with a valid profile: exactly ONE write, the slot-1 source word (nothing else differs from the profile)", w.writes.size() == 1 && w.writes[0].reg == 274);
  check("hazard stop with a valid profile: 230 is not raised (it is at the profile value)", r230_writes == 0);
  check("hazard stop with a valid profile: only a raise is owed (the slot-1 Grid bit), so the result is PROTECTED_ONLY_BLOCKED_RAISE and the latch stays",
        urm_latch(w.rt.urm) && w.rt.urm.stage == UST_HOLD && w.rt.urm.rec.result == RE_PROTECTED_ONLY_BLOCKED_RAISE);
  check("hazard stop with a valid profile: the held-back list is exactly slot 1's source word (the full read maps 230..232 and 241..293 correctly)",
        w.rt.urm.rec.held_back_mask == held_bit_source(0) && urm_published_state(w.rt.urm) == PS_PROTECTIVE_HOLD);
  R1Pub hp;
  r1_publish(w.rt, w.f, hp);
  check("hazard stop with a valid profile: the published held-back text names slot 1's source word", std::strncmp(hp.recovery_held_back, "s1src:", 6) == 0);
  check("hazard stop: PROTECT_ONLY is the first-release mode", w.rt.urm.mode == MODE_PROTECT_ONLY);
}

static void s_deadman() {
  static World w;
  init(w, false, true, 60, 0x0001);
  tick(w, 100);
  w.ha_on = false;
  const uint32_t hb_ms = w.rt.hb_last_ms;
  tick(w, 280);  // 280 s after the last heartbeat (at most 30 s old): still before the 300 s edge
  check("dead-man: nothing is written before the 300 s edge", w.writes.empty() && !urm_latch(w.rt.urm));
  R1Pub p;
  r1_publish(w.rt, w.f, p);
  check("dead-man: armed while an obligation is open, remaining time counts down", p.deadman_armed && p.deadman_remaining_s != kUnknownNum && p.deadman_remaining_s <= 25);
  tick(w, 40);
  check("dead-man: SUPERVISION_LOST starts F4 and the latch", urm_latch(w.rt.urm) && w.rt.urm.rec.reason == RR_SUPERVISION_LOST && w.reg[274] == 0);
  const uint32_t first_write = w.writes.empty() ? 0 : w.writes[0].at_ms;
  check("dead-man: the first write is after the 300 s edge and within 8 s of it", first_write >= hb_ms + 300000u && first_write <= hb_ms + 308000u);
}

static void s_deadman_not_armed() {
  static World w;
  init(w, false, false, 185, 0x0000);  // no obligation: the native night charge is not ECCO's
  w.ha_on = false;
  tick(w, 700);
  check("dead-man: not armed without an obligation, nothing happens in 700 s without Home Assistant", w.writes.empty() && !urm_latch(w.rt.urm));
  R1Pub p;
  r1_publish(w.rt, w.f, p);
  check("dead-man: not armed publishes an unknown remaining time", !p.deadman_armed && p.deadman_remaining_s == kUnknownNum);
}

static void s_ct_stale() {
  static World w;
  init(w, false, true, 185, 0x0001);
  tick(w, 60);
  const uint32_t last_good = w.last_ct_ms;
  w.ct_on = false;
  tick(w, 40);  // 40 s of silence: AGING, raises blocked, nothing else
  check("CT silence 40 s: AGING (raises blocked, no other action), nothing written", w.rt.ct_state == CT_AGING && w.writes.empty() && !w.rt.ct_fresh && w.rt.import_trusted);
  tick(w, 10);
  check("CT silence 50 s: STALE, the protection response blocks raises", w.rt.ct_state == CT_STALE && !w.rt.import_trusted && w.rt.prot_out.block_raises);
  tick(w, 10);
  check("CT silence 60 s: 230 was lowered in ONE decrease-only write to the protective floor", count_writes_to(w, 230) == 1 && w.reg[230] == 120);
  bool dec_only = true;
  for (const Wr &x : w.writes) {
    if (x.reg == 230 && x.value > 185) dec_only = false;
  }
  check("CT silence: the step-down never raises", dec_only);
  R1Pub p;
  r1_publish(w.rt, w.f, p);
  check("CT silence: the protection response reads STEPPED_DOWN", r1_streq(p.protection_response, "STEPPED_DOWN") && !p.import_trusted);
  check("CT silence: no F4 yet (the grace is 30 s after the onset)", w.reg[274] == 1 && !urm_latch(w.rt.urm));
  tick(w, 30);
  check("CT silence: F4 with PROTECTION_DATA_UNTRUSTED, independent of the 300 s supervision timer", w.reg[274] == 0 && w.rt.urm.rec.reason == RR_PROTECTION_DATA_UNTRUSTED);
  uint32_t f4_write = 0;
  for (const Wr &x : w.writes) {
    if (x.reg == 274) f4_write = x.at_ms;
  }
  check("CT silence: the F4 write is at most 75 s after the last good sample plus the 1 s tick and I/O quantisation (3 s)", f4_write != 0 && f4_write <= last_good + 75000u + 3000u);
  check("CT silence: the protection-untrusted counter counts one episode", w.rt.c_protection_untrusted == 1);
}

static void s_ct_stale_below_floor() {
  static World w;
  init(w, false, true, 60, 0x0001);  // a lease value of 60 A is already below the protective floor of 120 A
  tick(w, 30);
  w.ct_on = false;
  tick(w, 70);
  check("CT silence with 230 below the floor: the step-down never RAISES 230 to the floor (decrease-only)", count_writes_to(w, 230) == 0 && w.reg[230] == 60);
  check("CT silence with 230 below the floor: the response still reads STEPPED_DOWN (nothing to lower)", w.rt.prot_out.response == PR_STEPPED_DOWN || w.rt.prot_out.response == PR_F4_PENDING);
}

static void s_boot_small_records() {
  static World w;
  init(w, false, false, 185, 0x0000);
  w.rt = R1Runtime{};
  R1BootIn b;
  b.inhibit_load = RL_READ_ERROR;
  b.planned_load = RL_READ_ERROR;
  b.settings_load = RL_READ_ERROR;
  r1_boot(w.rt, w.f, b);
  check("boot with an unreadable inhibit record: it fails closed (Skip tonight reads active)", !w.rt.inhibit_readable && (r1_start_in(w.rt, w.f, false, 185).skip_active));
  check("boot with an unreadable planned-stop record: a stop is treated as owed", r1_planned_owed(w.rt) && w.rt.planned.owed_mask == 0x3F);
  check("boot with an unreadable settings record: PROTECT_ONLY, never FULL", w.rt.urm.mode == MODE_PROTECT_ONLY);
  static World v;
  init(v, false, false, 185, 0x0000);
  v.rt = R1Runtime{};
  R1BootIn c;
  UrmSettingsV1 s;
  s.mode = MODE_FULL;
  c.settings_load = RL_OK;
  c.settings = seal_settings(s);
  c.inhibit_load = RL_OK;
  InhibitRecordV1 ih;
  ih.hold_until = v.f.epoch + 7200;
  c.inhibit = seal_inhibit(ih);
  r1_boot(v.rt, v.f, c);
  check("boot with a stored FULL mode and a stored Hold battery inhibit: both are honoured", v.rt.urm.mode == MODE_FULL && r1_start_in(v.rt, v.f, false, 185).hold_active);
}

static void s_ct_silent_no_obligation() {
  static World w;
  init(w, false, false, 185, 0x0000);
  tick(w, 30);
  w.ct_on = false;
  tick(w, 200);
  check("CT silence without an obligation: nothing is written (the native night charge is not ECCO's)", w.writes.empty() && !urm_latch(w.rt.urm));
  check("CT silence without an obligation: the state itself is STALE and the data untrusted (published for the readiness)", w.rt.ct_state == CT_STALE && !w.rt.import_trusted);
}

static void s_ct_frozen() {
  static World w;
  init(w, false, true, 185, 0x0001);
  w.ct_vary = false;
  tick(w, 85);
  check("CT identical for 85 s while a charge is open: still FRESH", w.rt.ct_state == CT_FRESH);
  tick(w, 10);
  check("CT identical for 95 s while a charge is open: FROZEN, raises blocked", w.rt.ct_state == CT_FROZEN && w.rt.prot_out.block_raises);
  static World v;
  init(v, false, false, 185, 0x0000);
  v.ct_vary = false;
  tick(v, 200);
  check("CT identical for 200 s without a charge: FRESH (the FROZEN rule applies only while an ECCO grid charge is open)", v.rt.ct_state == CT_FRESH);
}

static void s_ct_implausible() {
  static World w;
  init(w, false, true, 185, 0x0001);
  tick(w, 5);
  w.ct_w = 45000;  // two implausible samples in a row
  tick(w, 3);
  check("CT implausible twice in a row: IMPLAUSIBLE, import data untrusted", w.rt.ct_state == CT_IMPLAUSIBLE && !w.rt.import_trusted);
}

static void s_telemetry_offline() {
  static World w;
  init(w, false, true, 185, 0x0001);
  tick(w, 10);
  w.f.telemetry_online = false;
  tick(w, 5);
  check("telemetry offline with a charge open: the import data is untrusted at once, raises blocked", !w.rt.import_trusted && w.rt.prot_out.block_raises);
  tick(w, 30);
  check("telemetry offline for 30 s with a charge open: F4", w.reg[274] == 0 && urm_latch(w.rt.urm));
}

static void s_boot_open_obligation() {
  static World w;
  init(w, false, false, 60, 0x0001);
  w.f.obligation_open = true;
  w.f.feature_mask = kFeatureGentle;
  w.rt = R1Runtime{};
  R1BootIn b;
  r1_boot(w.rt, w.f, b);
  check("boot with an open obligation: the latch is set by r1_boot before any I/O", urm_latch(w.rt.urm) && w.rt.urm.f4.latch_ram && w.writes.empty());
  tick(w, 12);
  check("boot with an open obligation: F4 BOOT_OPEN_OBLIGATION clears the Grid bit", w.reg[274] == 0 && w.rt.urm.rec.reason == RR_BOOT_OPEN_OBLIGATION);
}

static void s_boot_with_record() {
  static World w;
  init(w, false, false, 60, 0x0001);
  w.rt = R1Runtime{};
  RecoveryRecordV2 rec = recovery_v2_clear_record(4, 2);
  rec.state = RS_LATCHED_COMPLETE;
  rec.reason = RR_SUPERVISION_LOST;
  rec.result = RE_PROTECTED_COMPLETE;
  rec.f4_slots = 1;
  rec = seal_recovery_v2(rec);
  R1BootIn b;
  b.rec_load = RL_OK;
  b.rec = rec;
  r1_boot(w.rt, w.f, b);
  check("boot with a non-CLEAR record: the latch holds", urm_latch(w.rt.urm) && w.rt.urm.rec.event_seq == 4);
  tick(w, 12);
  check("boot with a non-CLEAR record: R1 is re-asserted (the Grid bit is cleared again), the record settles back into HOLD", w.reg[274] == 0 && w.rt.urm.stage == UST_HOLD);
  check("boot with a non-CLEAR record: the unexplained counter of the record survives", w.rt.urm.rec.unexplained_changes == 2);
}

static void s_boot_defective_record() {
  static World w;
  init(w, false, false, 60, 0x0000);
  w.rt = R1Runtime{};
  R1BootIn b;
  b.rec_load = RL_WRONG_SIZE;
  r1_boot(w.rt, w.f, b);
  check("boot with a wrong-size record: it protects and holds, it never restores", urm_latch(w.rt.urm) && w.rt.urm.rec.result == RE_BLOCKED_MARKER_DIVERGENCE);
  tick(w, 10);
  check("boot with a wrong-size record: no raise of any kind", count_writes_to(w, 230) == 0);
  static World v;
  init(v, false, false, 60, 0x0000);
  v.rt = R1Runtime{};
  R1BootIn c;
  c.rec_load = RL_READ_ERROR;
  r1_boot(v.rt, v.f, c);
  check("boot with an unreadable store: DURABLE_LOST, the latch fails closed", urm_latch(v.rt.urm) && v.rt.urm.durable_lost);
  R1Pub p;
  r1_publish(v.rt, v.f, p);
  check("boot with an unreadable store: published PROTECTIVE_HOLD with an unresolved fault", r1_streq(p.recovery_state, "PROTECTIVE_HOLD") && p.unresolved_fault && p.recovery_required);
}

static void s_planned_stop() {
  static World w;
  init(w, true, true, 120, 0x0001);
  w.f.slot_end_epoch = w.f.epoch + 600;
  tick(w, 3);
  r1_planned_stop(w.rt, w.f, F4R_TARGET_REACHED);
  tick(w, 12);
  check("planned stop: slot 1 cleared", w.reg[274] == 0 && w.rt.urm.f4.state == F4_VERIFIED);
  check("planned stop: no latch, no episode (a planned stop is not an emergency)", !urm_latch(w.rt.urm) && w.rt.urm.stage == UST_IDLE && w.rt.urm.rec.state == RS_CLEAR);
  check("planned stop: the baseline re-tick is owed for slot 1 (the saved profile ticks it) and committed", r1_planned_owed(w.rt) && w.rt.planned.owed_mask == 1 && w.small_commits[SMALL_PLANNED] >= 1);
  R1Pub p;
  r1_publish(w.rt, w.f, p);
  check("planned stop: published owed, slots 1, reason TARGET_REACHED, F4 VERIFIED", p.planned_stop_owed && r1_streq(p.planned_owed_slots, "1") && r1_streq(p.f4_last_reason, "TARGET_REACHED") && r1_streq(p.f4_state, "VERIFIED"));
  check("planned stop: not overdue yet", !p.baseline_overdue);
  tick(w, 2200);  // slot end was 600 s after the start, now 2215 s: 1615 s after the slot end
  r1_publish(w.rt, w.f, p);
  check("planned stop: not overdue 27 minutes after the slot end", !p.baseline_overdue);
  tick(w, 300);
  r1_publish(w.rt, w.f, p);
  check("planned stop: overdue 30 minutes after the slot end (FW-084)", p.baseline_overdue);
  check("planned stop: START is refused while a planned stop is owed (OTHER_LEASE)", (w.rt.start_tokens & ST_OTHER_LEASE) != 0);
}

static void s_planned_then_emergency() {
  static World w;
  init(w, true, true, 120, 0x0001);
  tick(w, 2);
  r1_planned_stop(w.rt, w.f, F4R_WINDOW_END);
  r1_stop_grid_charging(w.rt, w.f, "OWNER_STOP");  // an emergency upgrades the open planned run
  check("an emergency during a planned stop upgrades the run and sets the latch", w.rt.urm.f4.reason == F4R_OWNER_STOP && urm_latch(w.rt.urm));
  tick(w, 15);
  check("an emergency during a planned stop: one run, verified", w.reg[274] == 0 && w.rt.urm.f4.runs == 1);
}

static void s_watch_breach() {
  static World w;
  init(w, false, true, 185, 0x0001);
  tick(w, 5);
  r1_note_raise(w.rt, w.now);
  w.f.import_latest_w = 12000;  // above the ceiling by more than the 500 W margin
  w.f.import_mean30_w = 9000;  // the mean lags: the latest sample alone is above the ceiling by more than the margin
  tick(w, 3);
  check("post-raise watch: a breach with 230 above the floor steps 230 down (decrease-only)", w.rt.sd.wanted);
  tick(w, 8);
  check("post-raise watch: 230 lowered to the protective floor 120", w.reg[230] == 120 && count_writes_to(w, 230) == 1);
  tick(w, 6);
  check("post-raise watch: a breach AT the floor calls F4 (BREACH_AT_FLOOR)", w.reg[274] == 0 && w.rt.urm.rec.reason == RR_BREACH_AT_FLOOR);
  R1Pub p;
  r1_publish(w.rt, w.f, p);
  check("post-raise watch: published ON while the 10 minutes run", p.post_raise_watch);
}

static void s_watch_quiet() {
  static World w;
  init(w, false, true, 185, 0x0001);
  tick(w, 5);
  r1_note_raise(w.rt, w.now);
  tick(w, 700);
  check("post-raise watch: no breach, nothing written, watch ends after 10 minutes", w.writes.empty() && !watch_active(w.rt.watch, w.now));
}

static void s_gate_wrapper() {
  static World w;
  init(w, true, false, 120, 0x0000);
  tick(w, 45);  // two CT samples, FRESH
  GateIn g;
  g.kind = RK_RAISE_230;
  g.live_a = 120;
  g.target_a = 185;
  g.grid_active = true;  // a Grid source is ticked: the raise draws from the grid
  GateOut o = r1_gate(w.rt, w.f, g);
  check("gate wrapper: a quiet house allows the raise to 185 A", o.decision == GD_ALLOW && o.allowed_a == 185 && w.rt.c_gate_allowed == 1);
  w.f.import_latest_w = 9000;
  w.f.import_mean30_w = 9000;
  o = r1_gate(w.rt, w.f, g);
  check("gate wrapper: 9 kW of house import sizes or holds the raise (never ALLOW at 185 A)", o.decision != GD_ALLOW);
  check("gate wrapper: HOLD or SIZED are counted and the last decision is published", w.rt.gate_decision == o.decision);
  w.f.import_latest_w = 10900;
  w.f.import_mean30_w = 10900;
  o = r1_gate(w.rt, w.f, g);
  check("gate wrapper: no headroom is a HOLD with R_RAISE_NO_HEADROOM and counted", o.decision == GD_HOLD && o.reason == R_RAISE_NO_HEADROOM && w.rt.c_gate_held >= 1);
  w.ct_on = false;
  tick(w, 25);  // CT older than 20 s: AGING
  w.f.import_latest_w = 1500;
  w.f.import_mean30_w = 1500;
  o = r1_gate(w.rt, w.f, g);
  check("gate wrapper: an AGING CT holds every raise (R_RAISE_CT_UNTRUSTED)", o.decision == GD_HOLD && o.reason == R_RAISE_CT_UNTRUSTED);
  g.target_a = 100;
  o = r1_gate(w.rt, w.f, g);
  check("gate wrapper: a lowering is allowed at any time, whatever the CT", o.decision == GD_ALLOW);
  r1_stop_grid_charging(w.rt, w.f, "OWNER_STOP");
  g.target_a = 185;
  w.ct_on = true;
  tick(w, 30);
  o = r1_gate(w.rt, w.f, g);
  check("gate wrapper: while the latch is set every raise is refused (R_F4_LATCHED)", o.decision == GD_REFUSE && o.reason == R_F4_LATCHED);
}

static void s_start_check() {
  static World w;
  init(w, true, false, 185, 0x0000);
  tick(w, 45);
  StartOut s = r1_start_check(w.rt, w.f, false, 185);
  check("START check: nothing inhibits a healthy start", s.reason == kReasonNone && w.rt.c_start_inhibits == 0);
  r1_set_inhibit(w.rt, w.f, "SKIP_TONIGHT", w.f.epoch + 3600);
  s = r1_start_check(w.rt, w.f, false, 185);
  check("START check: Skip tonight is firmware-enforced (R_START_SKIP_TONIGHT) and counted", s.reason == R_START_SKIP_TONIGHT && w.rt.c_start_inhibits == 1);
  tick(w, 3);
  check("START check: the inhibit record is committed durably (S-005)", w.small_commits[SMALL_INHIBIT] >= 1);
  r1_set_inhibit(w.rt, w.f, "SKIP_TONIGHT", 0);
  s = r1_start_check(w.rt, w.f, false, 185);
  check("START check: until_epoch 0 clears the inhibit", s.reason == kReasonNone);
  check("START check: an unknown kind is refused", !r1_set_inhibit(w.rt, w.f, "BOGUS", 5));
  r1_stop_grid_charging(w.rt, w.f, "OWNER_STOP");
  s = r1_start_check(w.rt, w.f, false, 185);
  check("START check: the recovery latch refuses first (R_START_RECOVERY_REQUIRED)", s.reason == R_START_RECOVERY_REQUIRED);
  static World v;
  init(v, false, false, 185, 0x0000);
  tick(v, 45);
  s = r1_start_check(v.rt, v.f, false, 185);
  check("START check: no valid profile refuses (R_START_PROFILE_NOT_VALID)", s.reason == R_START_PROFILE_NOT_VALID);
  R1Pub p;
  r1_publish(v.rt, v.f, p);
  check("START check: FW-081 lists the active inhibit tokens", std::strstr(p.start_inhibit, "PROFILE_NOT_VALID") != nullptr);
  // D4h (OP-11): Free Power and Dump need a VALID profile but NOT the live match; Gentle needs both
  static World m;
  init(m, true, false, 185, 0x0000);
  m.f.profile_live_match = false;
  tick(m, 45);
  s = r1_start_check(m.rt, m.f, false, 185);
  check("START check: a live mismatch refuses the Gentle START (R_START_PROFILE_MISMATCH)", s.reason == R_START_PROFILE_MISMATCH);
  s = r1_start_check(m.rt, m.f, false, 185, false);
  check("START check: a live mismatch does not refuse a Free Power or Dump START", s.reason == kReasonNone);
  s = r1_start_check(v.rt, v.f, false, 185, false);
  check("START check: no valid profile refuses a Free Power or Dump START too", s.reason == R_START_PROFILE_NOT_VALID);
  r1_set_inhibit(m.rt, m.f, "HOLD_BATTERY", m.f.epoch + 3600);
  s = r1_start_check(m.rt, m.f, false, 185, false);
  check("START check: an override inhibit refuses a Free Power or Dump START (R_START_OVERRIDE_ACTIVE)", s.reason == R_START_OVERRIDE_ACTIVE);
  r1_set_inhibit(m.rt, m.f, "HOLD_BATTERY", 0);
  s = r1_start_check(m.rt, m.f, true, 185, false);
  check("START check: another lease refuses a Free Power or Dump START (R_START_OTHER_LATCH)", s.reason == R_START_OTHER_LATCH);
  s = r1_start_check(m.rt, m.f, false, 0, false);
  check("START check: no import headroom refuses a Free Power or Dump START (R_START_NO_HEADROOM)", s.reason == R_START_NO_HEADROOM);
  r1_stop_grid_charging(m.rt, m.f, "OWNER_STOP");
  s = r1_start_check(m.rt, m.f, false, 185, false);
  check("START check: the recovery latch refuses a Free Power or Dump START", s.reason == R_START_RECOVERY_REQUIRED);
}

static void s_recovery_execute() {
  static World w;
  init(w, true, true, 185, 0x0001);
  tick(w, 3);
  r1_stop_grid_charging(w.rt, w.f, "OWNER_STOP");
  tick(w, 25);
  uint8_t refusal = 0;
  uint8_t r = r1_recovery_execute(w.rt, w.f, "REACTIVATE", "", "REACTIVATE 1", &refusal);
  check("recovery_execute: REACTIVATE is refused when the readiness fails (NOT_READY)", r == EX_REFUSED && refusal == URF_NOT_READY);
  r = r1_recovery_execute(w.rt, w.f, "REACTIVATE", "", "REACTIVATE 99", &refusal);
  check("recovery_execute: a wrong confirmation phrase is refused before anything else", r == EX_BAD_CONFIRMATION);
  r = r1_recovery_execute(w.rt, w.f, "ACCEPT", "", "ACCEPT 1", &refusal);
  check("recovery_execute: ACCEPT needs the arm", r == EX_NEEDS_ARM);
  r = r1_recovery_execute(w.rt, w.f, "SET_MODE", "FULL", "MODE FULL", &refusal);
  check("recovery_execute: SET_MODE needs the arm", r == EX_NEEDS_ARM && w.rt.urm.mode == MODE_PROTECT_ONLY);
  w.f.arm_on = true;
  r = r1_recovery_execute(w.rt, w.f, "SET_MODE", "SIDEWAYS", "MODE SIDEWAYS", &refusal);
  check("recovery_execute: an unknown mode is refused", r == EX_BAD_TARGET);
  r = r1_recovery_execute(w.rt, w.f, "SET_MODE", "FULL", "MODE FULL", &refusal);
  check("recovery_execute: SET_MODE FULL with the arm and the phrase switches the mode", r == EX_OK && w.rt.urm.mode == MODE_FULL);
  tick(w, 2);
  check("recovery_execute: the mode is committed durably (S-006)", w.small_commits[SMALL_SETTINGS] >= 1);
  r = r1_recovery_execute(w.rt, w.f, "NO_SUCH", "", "", &refusal);
  check("recovery_execute: an unknown action is refused", r == EX_UNKNOWN_ACTION);
  r = r1_recovery_execute(w.rt, w.f, "ACCEPT", "", "ACCEPT 1", &refusal);
  check("recovery_execute: ACCEPT with the arm, the phrase and a terminal state clears the latch WITHOUT restoring", r == EX_OK && !urm_latch(w.rt.urm) && w.rt.urm.rec.state == RS_CLEAR);
  R1Pub p;
  r1_publish(w.rt, w.f, p);
  check("recovery_execute: every refusal and acceptance is in the request ack", std::strstr(p.request_ack, "feat=RECOVERY") != nullptr);
}

static void s_io_faults() {
  static World w;
  init(w, false, true, 60, 0x0001);
  tick(w, 3);
  w.fail_reads = 3;
  w.fail_writes = 2;
  w.fail_commits = 2;
  r1_stop_grid_charging(w.rt, w.f, "OWNER_STOP");
  tick(w, 60);
  check("I/O faults: F4 verifies after failed reads, failed writes and failed commits (R1 is never blocked by a commit)", w.reg[274] == 0 && w.rt.urm.f4.state == F4_VERIFIED);
  check("I/O faults: the record is eventually committed", w.stored_valid && w.stored.state != RS_CLEAR);
}

static void s_f4_unconfirmed() {
  static World w;
  init(w, false, true, 60, 0x0001);
  tick(w, 3);
  w.fail_writes = 1000;
  r1_stop_grid_charging(w.rt, w.f, "OWNER_STOP");
  tick(w, 40);
  R1Pub p;
  r1_publish(w.rt, w.f, p);
  check("F4 unconfirmed: five failed attempts publish UNCONFIRMED and the latch stays", r1_streq(p.f4_state, "UNCONFIRMED") && p.recovery_required && p.c_f4_unconfirmed >= 1);
  check("F4 unconfirmed: the unresolved fault is published (PROTECTIVE_HOLD)", p.unresolved_fault && r1_streq(p.recovery_state, "PROTECTIVE_HOLD"));
  w.fail_writes = 0;
  tick(w, 40);
  check("F4 unconfirmed: the machine retries each 15 s tick and verifies once the bus works", w.reg[274] == 0 && w.rt.urm.f4.state == F4_VERIFIED);
}

static void s_inflight_timeout() {
  static World w;
  init(w, false, true, 60, 0x0001);
  tick(w, 3);
  w.drop_results = true;  // the glue never reports
  r1_stop_grid_charging(w.rt, w.f, "OWNER_STOP");
  tick(w, 30);
  check("in-flight timeout: a result that never arrives is a failed operation, not a stuck machine", w.rt.urm.f4.attempts > 0 || w.rt.urm.f4.unconfirmed > 0);
  w.drop_results = false;
  tick(w, 60);
  check("in-flight timeout: F4 recovers and verifies once the results arrive again", w.reg[274] == 0 && w.rt.urm.f4.state == F4_VERIFIED);
}

static void s_grid_loss() {
  static World w;
  init(w, true, false, 185, 0x0000);
  tick(w, 5);
  w.f.grid_connected = false;
  tick(w, 55);
  check("grid loss: nothing happens before 60 s", !urm_latch(w.rt.urm));
  tick(w, 10);
  check("grid loss: GRID_LOSS episode after 60 s", urm_latch(w.rt.urm) && w.rt.urm.rec.reason == RR_GRID_LOSS);
  tick(w, 20);
  check("grid loss: with nothing charging and the live state not more permissive, F4 writes nothing and 230 is never raised", w.writes.empty());
  w.f.grid_connected = true;
  tick(w, 30);
  check("grid return: the returning grid is NOT a trigger and clears nothing (the latch stays)", urm_latch(w.rt.urm));
}

static void s_unexplained() {
  static World w;
  init(w, false, false, 185, 0x0000);
  w.f.unexplained_enabled = true;
  w.f.idle_watch_enabled = true;
  tick(w, 130);  // the watch reads every 60 s
  check("unexplained: an unchanged inverter counts nothing", w.rt.urm.rec.unexplained_changes == 0 && w.reads >= 1);
  w.reg[248] = 0;  // a foreign writer (the display, SmartDeye) changes a register
  tick(w, 130);
  check("unexplained: a change with no ECCO transaction in the preceding 30 s is counted once", w.rt.urm.rec.unexplained_changes == 1);
  r1_note_write(w.rt, w.now);
  w.reg[230] = 150;  // an ECCO write is reported, then the register changes within 30 s
  tick(w, 70);
  check("unexplained: a change within 30 s of a reported ECCO write is not counted", w.rt.urm.rec.unexplained_changes == 1);
  R1Pub p;
  r1_publish(w.rt, w.f, p);
  check("unexplained: the counter is published and persists in the record", p.c_unexplained == 1 && w.stored_valid && w.stored.unexplained_changes == 1);
  w.reg[279] ^= 0x0001;  // the LAST register of the live map (slot 6 source word): a map shifted by one register would miss it
  tick(w, 130);
  check("unexplained: a change of the last source word (register 279) is counted", w.rt.urm.rec.unexplained_changes == 2);
  static World v;
  init(v, false, false, 185, 0x0000);
  v.f.idle_watch_enabled = true;  // detector disabled: no reads at all, no counting
  tick(v, 200);
  check("unexplained: disabled until every legacy writer reports its writes (no watch read, no count)", v.reads == 0 && v.rt.urm.rec.unexplained_changes == 0);
}

static void s_readiness() {
  static World w;
  init(w, true, true, 185, 0x0001);
  tick(w, 3);
  r1_stop_grid_charging(w.rt, w.f, "OWNER_STOP");
  tick(w, 25);
  R1Pub p;
  r1_publish(w.rt, w.f, p);
  check("readiness: a fresh episode is not READY (supervision not stable for 10 minutes, obligation checks)", !p.recovery_ready && !r1_streq(p.recovery_readiness, "READY") && std::strstr(p.recovery_readiness, "SUPERVISION_NOT_STABLE") != nullptr && std::strstr(p.recovery_readiness, "OBLIGATION_OPEN") != nullptr);
  w.f.obligation_open = false;
  tick(w, 700);
  r1_publish(w.rt, w.f, p);
  check("readiness: READY after 10 supervised minutes with no obligation, a fresh CT, the clock and the grid", r1_streq(p.recovery_readiness, "READY") && p.recovery_ready);
  uint8_t refusal = 0;
  const uint8_t r = r1_recovery_execute(w.rt, w.f, "REACTIVATE", "", "REACTIVATE 1", &refusal);
  check("readiness: REACTIVATE then clears the latch", r == EX_OK && !urm_latch(w.rt.urm));
  w.f.clock_trusted = false;
  r1_publish(w.rt, w.f, p);
  check("readiness: with no latch READY is never ON (FW-032 needs the latch)", !p.recovery_ready);
}

static void s_publication() {
  static World w;
  init(w, true, false, 185, 0x0000);
  tick(w, 45);
  R1Pub p;
  r1_publish(w.rt, w.f, p);
  check("publication (idle): ASCII, bounded, every text non-empty", all_ascii_bounded(p));
  check("publication (idle): contract identity", r1_streq(p.r1_contract, "ecco-r1/1.0"));
  check("publication (idle): quiet defaults", !p.recovery_required && r1_streq(p.recovery_state, "NONE") && r1_streq(p.f4_state, "NONE") && r1_streq(p.recovery_held_back, "NONE"));
  check("publication (idle): CT fresh, data trusted, link ok after Modbus answers", p.ct_fresh && p.import_trusted && p.fallback_valid && p.fallback_live_match);
  check("publication (idle): the gate numbers are valid with trusted import data", p.gate_headroom_w == 11000 - (1500 + 500) && p.gate_safe_current_a == 185);
  check("publication (idle): profile targets and normal current come from the saved profile", r1_streq(p.profile_targets, "100,5,5,5,5,5") && p.profile_normal_current == 185);
  check("publication (idle): an unknown deadman remaining time is NaN, not 0", p.deadman_remaining_s == kUnknownNum);
  w.ct_on = false;
  tick(w, 60);
  r1_publish(w.rt, w.f, p);
  check("publication (CT lost): the gate numbers become unknown, not zero", p.gate_headroom_w == kUnknownNum && p.gate_safe_current_a == kUnknownNum && p.gate_import_estimate_w == kUnknownNum);
  check("publication (CT lost): the CT state and age are published", r1_streq(p.ct_state, "STALE") && p.ct_age_s >= 60);
}

static void s_ct_mean() {
  static R1Runtime rt;
  rt = R1Runtime{};
  bool ok = true;
  check("CT mean: no sample is reported as not ok", r1_ct_mean30(rt, 100000, &ok) == 0 && !ok);
  r1_ct_sample(rt, 100000, 1000);
  r1_ct_sample(rt, 110000, 2000);
  r1_ct_sample(rt, 120000, 3000);
  check("CT mean: three samples within 30 s average to 2000 W", r1_ct_mean30(rt, 121000, &ok) == 2000 && ok);
  check("CT mean: a sample older than 30 s is dropped (35 s old)", r1_ct_mean30(rt, 135000, &ok) == 2500 && ok);
  check("CT mean: every sample stale is reported as not ok", r1_ct_mean30(rt, 200000, &ok) == 0 && !ok);
  static R1Runtime n;
  n = R1Runtime{};
  r1_ct_sample(n, 1000, -1000);
  r1_ct_sample(n, 2000, -2001);
  check("CT mean: a negative mean rounds to the nearest watt (-1500.5 -> -1501)", r1_ct_mean30(n, 3000, &ok) == -1501);
  static R1Runtime g;
  g = R1Runtime{};
  for (int i = 1; i <= 12; i++) r1_ct_sample(g, (uint32_t) (i * 1000), i * 100);
  check("CT mean: the ring keeps the last eight samples (500..1200 average 850 W)", r1_ct_mean30(g, 13000, &ok) == 850);
}

struct FakeText {
  bool has = false;
  std::string state;
  int publishes = 0;
  bool has_state() const { return has; }
  void publish_state(const std::string &s) {
    has = true;
    state = s;
    publishes++;
  }
};
struct FakeBool {
  bool has = false;
  bool state = false;
  int publishes = 0;
  bool has_state() const { return has; }
  void publish_state(bool b) {
    has = true;
    state = b;
    publishes++;
  }
};
struct FakeNum {
  bool has = false;
  float state = 0;
  int publishes = 0;
  bool has_state() const { return has; }
  void publish_state(float v) {
    has = true;
    state = v;
    publishes++;
  }
};

static void s_dedup_helpers() {
  FakeText t;
  FakeBool b;
  FakeNum n;
  pub_text(t, "A");
  pub_text(t, "A");
  pub_text(t, "B");
  check("dedup helpers: text is published once per change", t.publishes == 2 && t.state == "B");
  pub_bool(b, true);
  pub_bool(b, true);
  pub_bool(b, false);
  check("dedup helpers: bool is published once per change", b.publishes == 2 && !b.state);
  pub_num(n, 5);
  pub_num(n, 5);
  pub_num(n, 6);
  check("dedup helpers: number is published once per change", n.publishes == 2 && n.state == 6.0f);
  pub_num(n, kUnknownNum);
  pub_num(n, kUnknownNum);
  check("dedup helpers: an unknown number is published once as NaN", n.publishes == 3 && n.state != n.state);
  pub_num(n, 0);
  check("dedup helpers: a value after unknown is published (0 is not unknown)", n.publishes == 4 && n.state == 0.0f);
  // ESPHome 2026.8 passes a lambda's id(name) as the entity POINTER (T-008, 13 Dec): the same helpers must accept a pointer, a const pointer and a pointer held in a variable.
  FakeText pt;
  FakeBool pb;
  FakeNum pn;
  FakeText *ptp = &pt;
  FakeText *const ptc = &pt;
  pub_text(ptp, "A");
  pub_text(ptc, "A");
  pub_text(&pt, "B");
  check("dedup helpers by pointer: text is published once per change", pt.publishes == 2 && pt.state == "B");
  FakeBool *const pbc = &pb;
  pub_bool(pbc, true);
  pub_bool(&pb, true);
  pub_bool(&pb, false);
  check("dedup helpers by pointer: bool is published once per change", pb.publishes == 2 && !pb.state);
  FakeNum *const pnc = &pn;
  pub_num(pnc, 5);
  pub_num(&pn, 5);
  pub_num(&pn, 6);
  check("dedup helpers by pointer: number is published once per change", pn.publishes == 2 && pn.state == 6.0f);
  pub_num(&pn, kUnknownNum);
  pub_num(pnc, kUnknownNum);
  check("dedup helpers by pointer: an unknown number is published once as NaN", pn.publishes == 3 && pn.state != pn.state);
  pub_num(&pn, 0);
  check("dedup helpers by pointer: a value after unknown is published (0 is not unknown)", pn.publishes == 4 && pn.state == 0.0f);
  // the pointer and the reference form act on the same object
  pub_text(&t, "B");
  pub_bool(&b, false);
  pub_num(&n, 0);
  check("dedup helpers: the pointer form dedups against a state published through the reference form", t.publishes == 2 && b.publishes == 2 && n.publishes == 4);
}

static void s_f4_does_not_wait_for_flags() {
  static World w;
  init(w, false, true, 60, 0x0001);
  tick(w, 3);
  w.f.bus_free = false;  // another writer holds the bus
  r1_stop_grid_charging(w.rt, w.f, "OWNER_STOP");
  tick(w, 2);
  check("F4 waits at most 3 s for a free bus: nothing in the first 2 s", w.writes.empty());
  tick(w, 4);
  check("F4 goes ahead after 3 s even with the bus flag still set", w.reg[274] == 0);
}

// ---- D4c: the END family and the legacy raise sites
static void s_end_keep() {
  static World w;
  init(w, true, true, 60, 0x0001);  // a Gentle lease holds register 230 at 60 A with slot 1 ticked
  tick(w, 45);
  check("END AND KEEP: nothing is pending before the press", !w.rt.end_keep_pending && !r1_end_keep_due(w.rt, w.f));
  r1_end_keep_stopped(w.rt, w.f);
  check("END AND KEEP: the press sets the latch at once (F4 first) and the request is pending", urm_latch(w.rt.urm) && w.rt.end_keep_pending && w.rt.urm.f4.reason == F4R_OWNER_END_KEEP);
  check("END AND KEEP: the lease may not end while F4 is still running", !r1_end_keep_due(w.rt, w.f) && w.rt.end_keep_pending);
  tick(w, 12);
  check("END AND KEEP: F4 cleared slot 1 and is VERIFIED", w.reg[274] == 0 && w.rt.urm.f4.state == F4_VERIFIED && !f4_pending(w.rt.urm.f4));
  check("END AND KEEP: the recovery reason is OWNER_END_KEEP", w.rt.urm.rec.reason == RR_OWNER_END_KEEP);
  check("END AND KEEP: the lease ends once F4 is verified, and only once", r1_end_keep_due(w.rt, w.f) && !r1_end_keep_due(w.rt, w.f) && !w.rt.end_keep_pending);
  LegacyRaise a = r1_legacy_raise_230(w.rt, w.f, 60, 185, true);
  check("END AND KEEP: the neutral register 230 step passes the latch (all sources are verified off), the full original is allowed", a.allowed && a.allowed_a == 185);
  LegacyRaise b = r1_legacy_raise_230(w.rt, w.f, 60, 185, false);
  check("END AND KEEP: any other raise path is still refused by the latch (R_F4_LATCHED)", !b.allowed && b.reason == R_F4_LATCHED);
  r1_lease_cleared(w.rt);
  LegacyRaise c = r1_legacy_raise_230(w.rt, w.f, 60, 185, true);
  check("END AND KEEP: the exemption ends with the lease", !c.allowed && c.reason == R_F4_LATCHED);
  check("END AND KEEP: the exemption never lasts beyond its window", [&]() {
    static World x;
    init(x, true, true, 60, 0x0001);
    tick(x, 45);
    r1_end_keep_stopped(x.rt, x.f);
    tick(x, 12);
    r1_end_keep_due(x.rt, x.f);
    x.now += 601000;
    x.f.now_ms = x.now;
    const bool before = r1_end_keep_exempt_now(x.rt, x.f) == false;
    return before && !x.rt.end_keep_exempt;
  }());
  static World v;
  init(v, true, true, 60, 0x0001);
  v.fail_reads = 100000;  // F4 can never verify
  tick(v, 45);
  r1_end_keep_stopped(v.rt, v.f);
  tick(v, 650);
  const bool never_due = !r1_end_keep_due(v.rt, v.f);  // the glue asks once a second; the lapse is decided there
  check("END AND KEEP: a request whose F4 is never verified lapses and does NOT end the lease", never_due && !v.rt.end_keep_pending && !v.rt.end_keep_exempt && v.rt.urm.f4.state != F4_VERIFIED);
}

static void s_restore_gate() {
  static World w;
  init(w, true, false, 120, 0x0001);
  tick(w, 45);
  const uint16_t same[6] = {4000, 4000, 4000, 4000, 4000, 4000};
  const uint16_t high[6] = {8000, 8000, 8000, 8000, 8000, 8000};
  LegacyRaise a = r1_legacy_restore_gate(w.rt, w.f, 120, 120, 4000, same, true, true);
  check("restore gate: a restore that raises nothing is not gated and nothing is counted", a.allowed && w.rt.c_gate_allowed == 0 && w.rt.c_gate_held == 0);
  LegacyRaise b = r1_legacy_restore_gate(w.rt, w.f, 120, 185, 4000, same, true, true);
  check("restore gate: register 230 back up to 185 A with a Grid slot running, quiet house: allowed and counted", b.allowed && w.rt.c_gate_allowed == 1);
  w.f.import_latest_w = 9500;
  w.f.import_mean30_w = 9500;
  LegacyRaise c = r1_legacy_restore_gate(w.rt, w.f, 120, 185, 4000, same, true, true);
  check("restore gate: the same raise with 9.5 kW of house import is HELD (R_RAISE_NO_HEADROOM), counted as a hold", !c.allowed && c.reason == R_RAISE_NO_HEADROOM && w.rt.c_gate_held == 1);
  LegacyRaise d = r1_legacy_restore_gate(w.rt, w.f, 120, 185, 4000, same, true, false);
  check("restore gate: with NO charge slot running after the restore the 230 raise is neutral (no added import) and passes, even with 9.5 kW of house import", d.allowed && w.rt.c_gate_held == 1);
  w.f.import_latest_w = 1500;
  w.f.import_mean30_w = 1500;
  LegacyRaise e = r1_legacy_restore_gate(w.rt, w.f, 120, 120, 3000, high, true, false);
  check("restore gate: slot powers 3000 -> 8000 W while the overlay's sources are ticked: allowed for a quiet house", e.allowed);
  w.f.import_latest_w = 8000;
  w.f.import_mean30_w = 8000;
  LegacyRaise f2 = r1_legacy_restore_gate(w.rt, w.f, 120, 120, 3000, high, true, false);
  check("restore gate: the same power raise with 8 kW of house import is HELD", !f2.allowed && f2.reason == R_RAISE_NO_HEADROOM);
  LegacyRaise g2 = r1_legacy_restore_gate(w.rt, w.f, 120, 120, 3000, high, false, false);
  check("restore gate: the same power raise with no source set (nothing charges) is neutral and passes", g2.allowed && w.rt.c_gate_held == 2);
  w.f.import_latest_w = 9500;
  w.f.import_mean30_w = 9500;
  LegacyRaise h2 = r1_legacy_restore_gate(w.rt, w.f, 120, 120, 7000, high, true, false);
  check("restore gate: a power raise above what the charger can draw at the live current adds nothing (AC(120 A) is 6420 W) and passes", h2.allowed);
  const uint16_t mixed[6] = {3000, 3000, 8000, 3000, 3000, 3000};
  w.f.import_latest_w = 8000;
  w.f.import_mean30_w = 8000;
  LegacyRaise i2 = r1_legacy_restore_gate(w.rt, w.f, 120, 120, 3000, mixed, true, false);
  check("restore gate: ONE raised slot is enough to hold (the largest raise of any slot is the one asked)", !i2.allowed);
  const uint16_t two[6] = {3500, 8000, 3000, 3200, 3000, 3000};
  LegacyRaise i3 = r1_legacy_restore_gate(w.rt, w.f, 120, 120, 3000, two, true, false);
  check("restore gate: with a small raise listed BEFORE a large one the LARGE one decides (the small one alone would fit)", !i3.allowed && i3.reason == R_RAISE_NO_HEADROOM);
  const uint16_t small_only[6] = {3500, 3000, 3000, 3200, 3000, 3000};
  LegacyRaise i4 = r1_legacy_restore_gate(w.rt, w.f, 120, 120, 3000, small_only, true, false);
  check("restore gate: small raises that fit pass", i4.allowed);
  const uint16_t lower[6] = {1000, 1000, 1000, 1000, 1000, 1000};
  LegacyRaise j2 = r1_legacy_restore_gate(w.rt, w.f, 120, 120, 3000, lower, true, true);
  check("restore gate: lowering the powers is never gated", j2.allowed);
  w.f.import_latest_w = 1500;
  w.f.import_mean30_w = 1500;
  w.ct_on = false;
  tick(w, 25);
  LegacyRaise k2 = r1_legacy_restore_gate(w.rt, w.f, 120, 185, 4000, same, true, true);
  check("restore gate: an AGING CT holds the raise (R_RAISE_CT_UNTRUSTED)", !k2.allowed && k2.reason == R_RAISE_CT_UNTRUSTED);
  LegacyRaise k3 = r1_legacy_restore_gate(w.rt, w.f, 120, 120, 3000, lower, true, true);
  check("restore gate: ...but LOWERING the powers goes ahead with an AGING CT (a restrictive restore is never held)", k3.allowed);
  LegacyRaise k4 = r1_legacy_restore_gate(w.rt, w.f, 120, 185, 4000, same, true, false);
  check("restore gate: ...and a raise that no charge can draw (no charge slot runs) is neutral: an AGING CT does not hold a Dump or Free Power end", k4.allowed);
  LegacyRaise k5 = r1_legacy_restore_gate(w.rt, w.f, 120, 120, 3000, high, false, false);
  check("restore gate: ...nor a power raise with no source set", k5.allowed);
  LegacyRaise l2 = r1_legacy_restore_gate(w.rt, w.f, 120, 120, 4000, same, true, true);
  check("restore gate: ...but a restore that raises nothing still goes ahead (restrictive values are never held)", l2.allowed);
  w.ct_on = true;
  tick(w, 30);
  r1_stop_grid_charging(w.rt, w.f, "OWNER_STOP");
  tick(w, 30);
  LegacyRaise m2 = r1_legacy_restore_gate(w.rt, w.f, 120, 185, 4000, same, true, true);
  check("restore gate: with the recovery latch set a raise is refused (R_F4_LATCHED), the restore is never an END AND KEEP exemption", !m2.allowed && m2.reason == R_F4_LATCHED);
  LegacyRaise n2 = r1_legacy_restore_gate(w.rt, w.f, 120, 120, 3000, high, true, false);
  check("restore gate: with the recovery latch set a power raise is refused too", !n2.allowed && n2.reason == R_F4_LATCHED);
  const uint32_t held_before = w.rt.c_gate_held;
  LegacyRaise o2 = r1_legacy_restore_gate(w.rt, w.f, 120, 120, 4000, same, true, false);
  check("restore gate: with the recovery latch set even a restore that raises nothing is held (the recovery manager owns it), counted as a hold", !o2.allowed && o2.reason == R_F4_LATCHED && w.rt.c_gate_held == held_before + 1);
  LegacyRaise p2 = r1_legacy_restore_gate(w.rt, w.f, 120, 120, 3000, lower, false, false);
  check("restore gate: ...also a pure lowering", !p2.allowed && p2.reason == R_F4_LATCHED);
  static World pl;
  init(pl, true, true, 120, 0x0001);
  pl.f.slot_end_epoch = pl.f.epoch + 600;
  tick(pl, 3);
  r1_planned_stop(pl.rt, pl.f, F4R_TARGET_REACHED);
  check("restore gate: precondition: a planned F4 is pending and no latch is set", f4_pending(pl.rt.urm.f4) && !urm_latch(pl.rt.urm));
  LegacyRaise q2 = r1_legacy_restore_gate(pl.rt, pl.f, 120, 120, 4000, same, true, false);
  check("restore gate: a running (planned) F4 holds a restore even without the latch", !q2.allowed && q2.reason == R_F4_LATCHED);
  // the slot model: slot 1 00:30, 2 05:30, 3 10:00, 4 14:00, 5 18:00, 6 22:00; only slot 1 has a charge source
  const uint16_t times[6] = {30, 530, 1000, 1400, 1800, 2200};
  const uint16_t flags1[6] = {1, 0, 0, 0, 0, 0};
  check("slot model: 01:00 is inside the charge slot 1", r1_grid_slot_running(true, 60, times, flags1));
  check("slot model: 06:00 is inside slot 2, which has no charge source", !r1_grid_slot_running(true, 360, times, flags1));
  check("slot model: 23:50 is inside slot 6 without a charge source", !r1_grid_slot_running(true, 1430, times, flags1));
  const uint16_t flags6[6] = {0, 0, 0, 0, 0, 2};
  check("slot model: slot 6 (22:00 to 00:30) with a charge source runs at 23:50 and, wrapping, at 00:10", r1_grid_slot_running(true, 1430, times, flags6) && r1_grid_slot_running(true, 10, times, flags6));
  check("slot model: slot 6 stops where slot 1 starts (00:30)", !r1_grid_slot_running(true, 30, times, flags6));
  check("slot model: slot 1 (00:30 to 05:30) stops where slot 2 starts: 05:29 runs, 05:30 does not", r1_grid_slot_running(true, 329, times, flags1) && !r1_grid_slot_running(true, 330, times, flags1) && r1_grid_slot_running(true, 30, times, flags1));
  const uint16_t none[6] = {0, 0, 0, 0, 0, 0};
  check("slot model: no charge source anywhere: never running", !r1_grid_slot_running(true, 60, times, none) && !r1_grid_slot_running(true, 1430, times, none));
  check("slot model: no trusted clock fails closed (running)", r1_grid_slot_running(false, 360, times, none));
  const uint16_t bad_hour[6] = {30, 530, 1000, 2500, 1800, 2200};
  const uint16_t bad_min[6] = {30, 530, 1000, 1475, 1800, 2200};
  check("slot model: an unreadable slot time (hour 25, minute 75) fails closed (running)", r1_grid_slot_running(true, 360, bad_hour, none) && r1_grid_slot_running(true, 360, bad_min, none));
  const uint16_t zero_len[6] = {30, 30, 1000, 1400, 1800, 2200};
  const uint16_t flagsz[6] = {1, 0, 0, 0, 0, 0};
  check("slot model: a zero-length slot covers nothing", !r1_grid_slot_running(true, 60, zero_len, flagsz));
}

static void s_reboot_policy() {
  static World w;
  init(w, true, false, 120, 0x0000);
  w.f.bus_free = true;
  w.f.now_ms = 1000;
  bool due = r1_reboot_due(w.rt, w.f, true, true);
  check("reboot policy: with an API client nothing is ever due", !due);
  w.f.now_ms = 2000;
  due = r1_reboot_due(w.rt, w.f, false, true);
  check("reboot policy: the loss is first seen (the 900 s start here), not due", !due && w.rt.reboot.lost && w.rt.reboot.since_ms == 2000);
  w.f.now_ms = 2000 + 899000;
  check("reboot policy: not due at 899 s", !r1_reboot_due(w.rt, w.f, false, true));
  w.f.now_ms = 2000 + 900000;
  check("reboot policy: at 900 s the quiescence is seen: the 5 s re-check starts, not due yet", !r1_reboot_due(w.rt, w.f, false, true) && w.rt.reboot.pending);
  w.f.now_ms += 4000;
  check("reboot policy: not due 4 s into the re-check", !r1_reboot_due(w.rt, w.f, false, true));
  w.f.now_ms += 1000;
  check("reboot policy: due when the 5 s re-check holds", r1_reboot_due(w.rt, w.f, false, true));
  w.f.now_ms += 1000;
  check("reboot policy: ... and a client that came back at the last moment cancels everything", !r1_reboot_due(w.rt, w.f, true, true) && !w.rt.reboot.lost && !w.rt.reboot.pending);
  // every way quiescence can fail keeps the device running, however long the loss lasts: the re-check has ALREADY been running for 5 s, then the obstacle appears
  auto arm = [](World &x) {
    x.f.now_ms = 1000;
    r1_reboot_due(x.rt, x.f, false, true);
    x.f.now_ms += 900000;
    r1_reboot_due(x.rt, x.f, false, true);
    x.f.now_ms += 5000;
  };
  static World o1;
  init(o1, true, false, 120, 0x0000);
  arm(o1);
  check("reboot policy: a census that is not clear (a transaction or a lease the census sees) never reboots, however long the loss", !r1_reboot_due(o1.rt, o1.f, false, false) && !o1.rt.reboot.pending);
  static World o2;
  init(o2, true, false, 120, 0x0000);
  arm(o2);
  o2.f.bus_free = false;
  check("reboot policy: a busy bus never reboots", !r1_reboot_due(o2.rt, o2.f, false, true));
  static World o3;
  init(o3, true, false, 120, 0x0000);
  arm(o3);
  o3.f.obligation_open = true;
  check("reboot policy: an open lease or obligation never reboots", !r1_reboot_due(o3.rt, o3.f, false, true));
  static World o4;
  init(o4, true, false, 120, 0x0000);
  arm(o4);
  o4.rt.inflight = IP_COMMIT;
  check("reboot policy: an operation in flight never reboots", !r1_reboot_due(o4.rt, o4.f, false, true));
  static World o5;
  init(o5, true, false, 120, 0x0001);
  tick(o5, 45);
  arm(o5);
  r1_stop_grid_charging(o5.rt, o5.f, "OWNER_STOP");
  check("reboot policy: the instant the recovery latch is set (F4 pending, no record yet) nothing reboots", urm_latch(o5.rt.urm) && !r1_reboot_due(o5.rt, o5.f, false, true));
  static World o6;
  init(o6, true, false, 120, 0x0001);
  o6.f.slot_end_epoch = o6.f.epoch + 600;
  tick(o6, 3);
  arm(o6);
  r1_planned_stop(o6.rt, o6.f, F4R_TARGET_REACHED);
  check("reboot policy: a running planned F4 (no latch, no record) never reboots", f4_pending(o6.rt.urm.f4) && !urm_latch(o6.rt.urm) && !r1_reboot_due(o6.rt, o6.f, false, true));
  tick(o6, 12);
  o6.f.now_ms = o6.now;
  arm(o6);
  check("reboot policy: an owed planned stop (the baseline re-tick) never reboots", r1_planned_owed(o6.rt) && !r1_reboot_due(o6.rt, o6.f, false, true));
  static World o7;
  init(o7, true, true, 185, 0x0001);
  tick(o7, 3);
  r1_stop_grid_charging(o7.rt, o7.f, "OWNER_STOP");
  tick(o7, 30);
  o7.f.obligation_open = false;
  arm(o7);
  check("reboot policy: a recovery record that is not CLEAR never reboots", o7.rt.urm.rec.state != RS_CLEAR && !r1_reboot_due(o7.rt, o7.f, false, true));
  // quiescence lost inside the re-check window: a fresh 5 s is needed
  static World q;
  init(q, true, false, 120, 0x0000);
  q.f.now_ms = 10;
  r1_reboot_due(q.rt, q.f, false, true);
  q.f.now_ms += 900000;
  r1_reboot_due(q.rt, q.f, false, true);
  q.f.now_ms += 3000;
  q.f.bus_free = false;
  r1_reboot_due(q.rt, q.f, false, true);
  q.f.bus_free = true;
  q.f.now_ms += 3000;
  bool d1 = r1_reboot_due(q.rt, q.f, false, true);
  q.f.now_ms += 4000;
  bool d2 = r1_reboot_due(q.rt, q.f, false, true);
  q.f.now_ms += 1000;
  bool d3 = r1_reboot_due(q.rt, q.f, false, true);
  check("reboot policy: quiescence lost inside the re-check window restarts the 5 s (never due at once, due only after a fresh 5 s)", !d1 && !d2 && d3);
}

static void s_stop_handover() {
  static World w;
  init(w, true, true, 60, 0x0001);
  tick(w, 45);
  check("hand-over: nothing owed, nothing to do", r1_stop_handover(w.rt, w.f, false) == HO_NONE && !urm_latch(w.rt.urm));
  check("hand-over: a stopped source owed opens the recovery record (the latch) and waits", r1_stop_handover(w.rt, w.f, true) == HO_WAIT && urm_latch(w.rt.urm));
  check("hand-over: the record is not durable at once, the lease engine must not let go yet", r1_stop_handover(w.rt, w.f, true) == HO_WAIT && !r1_record_durable(w.rt));
  tick(w, 12);
  check("hand-over: once the record is committed non-CLEAR the lease engine may clear its own record (without writing the inverter)", r1_stop_handover(w.rt, w.f, true) == HO_READY && r1_record_durable(w.rt) && w.stored_valid);
  check("hand-over: the reason is OWNER_END_KEEP and nothing was re-ticked (the source word stays off)", w.rt.urm.rec.reason == RR_OWNER_END_KEEP && w.reg[274] == 0);
  const uint32_t n = (uint32_t) w.writes.size();
  r1_stop_handover(w.rt, w.f, true);
  tick(w, 5);
  check("hand-over: asking again writes nothing and opens no second episode", w.writes.size() == n && w.rt.urm.rec.event_seq == w.stored.event_seq);
}

static void s_legacy_raise() {
  static World w;
  init(w, true, false, 60, 0x0000);
  tick(w, 45);
  LegacyRaise a = r1_legacy_raise_230(w.rt, w.f, 60, 185, false);
  check("legacy raise: a quiet house allows the full raise 60 -> 185 A and counts it", a.allowed && a.allowed_a == 185 && w.rt.c_gate_allowed == 1);
  w.f.import_latest_w = 5000;
  w.f.import_mean30_w = 5000;
  LegacyRaise b = r1_legacy_raise_230(w.rt, w.f, 60, 185, false);
  check("legacy raise: ALL OR NOTHING - a sized step is not a restore (5 kW of import: the full 185 A does not fit)", !b.allowed && b.reason == R_RAISE_NO_HEADROOM && b.allowed_a < 185);
  check("legacy raise: that refusal is counted and published as a HOLD, not as an allowed raise", w.rt.c_gate_allowed == 1 && w.rt.c_gate_held == 1 && w.rt.gate_decision == GD_HOLD);
  w.f.import_latest_w = 10900;
  w.f.import_mean30_w = 10900;
  LegacyRaise c = r1_legacy_raise_230(w.rt, w.f, 60, 185, false);
  check("legacy raise: no headroom is refused and counted", !c.allowed && c.reason == R_RAISE_NO_HEADROOM && w.rt.c_gate_held >= 2);
  LegacyRaise d = r1_legacy_raise_230(w.rt, w.f, 185, 120, false);
  check("legacy raise: a lowering is allowed at any time", d.allowed);
  w.f.import_latest_w = 1500;
  w.f.import_mean30_w = 1500;
  w.ct_on = false;
  tick(w, 25);
  LegacyRaise e = r1_legacy_raise_230(w.rt, w.f, 60, 185, false);
  check("legacy raise: an AGING CT refuses (R_RAISE_CT_UNTRUSTED), whatever the house import was", !e.allowed && e.reason == R_RAISE_CT_UNTRUSTED);
  char t[kTextCap];
  const uint8_t codes[] = {R_F4_LATCHED, R_RAISE_CT_UNTRUSTED, R_RAISE_NO_HEADROOM, kReasonForeign, kReasonBusBusy, 7};
  bool ok = true;
  for (uint8_t k : codes) {
    r1_hold_text(k, t, sizeof(t));
    size_t len = std::strlen(t);
    ok = ok && len > 20 && len <= 200 && std::strncmp(t, "HELD by the safe-release gate - ", 32) == 0;
    for (size_t i = 0; i < len; i++) ok = ok && (unsigned char) t[i] >= 32 && (unsigned char) t[i] <= 126;
  }
  check("legacy raise: every hold text is plain ASCII, at most 200 characters, and starts with the HELD prefix", ok);
  check("legacy raise: no raise is confirmed yet, no watch runs", w.rt.legacy_raises == 0 && !watch_active(w.rt.watch, w.now));
  r1_legacy_raise_done(w.rt, w.now);
  check("legacy raise: a verified raise is reported (a write, the 10 minute post-raise watch)", w.rt.legacy_raises == 1 && w.rt.have_write && watch_active(w.rt.watch, w.now));
  static World v;
  init(v, false, false, 120, 0x0000);
  tick(v, 45);
  check("START safe current: the trusted import gives a current, an untrusted one gives none", r1_start_safe_a(v.rt, v.f) > 0);
  v.ct_on = false;
  tick(v, 60);
  check("START safe current: a lost CT gives none (the START refuses with R_START_NO_HEADROOM or the CT reason)", r1_start_safe_a(v.rt, v.f) == 0);
}


// ---------------------------------------------------------------------------------------------------------------------
// D4j: the Profile V2 sidecar helpers (the words the owner reviewed become the V2 record; the domain refusals; the load classes; the live compare; the invalidate)
// ---------------------------------------------------------------------------------------------------------------------
static void golden_words(uint16_t *w) {
  const uint16_t slots[kSlotCount] = {1, 2, 3, 4, 5, 6};
  w[0] = 2;
  for (size_t i = 0; i < kSlotCount; i++) {
    w[1 + i] = (uint16_t) (3000 + 100 * slots[i]);   // 256..261
    w[7 + i] = (uint16_t) (i == 0 ? 100 : (i == 3 ? 0 : 5));  // 268..273: slot 1 at 100, slot 4 at a deliberate 0 (restored as saved), the rest 5
    w[13 + i] = (uint16_t) (i == 2 ? 1 : 0);          // 274..279
    w[22 + i] = (uint16_t) (0x0100 + i);              // 250..255
  }
  w[19] = 1;
  w[20] = 7;
  w[21] = 0;
  w[28] = 185;
  w[29] = 11;
  w[30] = 13;
}

static void s_profile_v2() {
  uint16_t w[kProfileWords];
  golden_words(w);
  const FallbackProfileV2 p = r1_profile_v2_from_words(w, 7, 1000000, 0xCAFEF00Du, 185, 120);
  check("profile v2: built from the reviewed words it is defect-free and VALID", profile_v2_defect(p) == PV2_DEFECT_NONE && classify_profile_v2(RL_OK, p) == PC_VALID);
  uint16_t back[kProfileWords];
  r1_profile_v2_words(p, back);
  check("profile v2: the 31 words come back exactly (a deliberate 0 % target stays 0, nothing is defaulted)", std::memcmp(w, back, sizeof(w)) == 0 && p.reg268_273[3] == 0 && p.reg268_273[1] == 5);
  check("profile v2: generation, capture time, nonce and the information registers are the ones given", p.generation == 7 && p.captured_epoch == 1000000 && p.save_nonce == 0xCAFEF00Du && p.reg210 == 185 && p.reg211 == 120 && p.flags == 0);
  char why[160];
  why[0] = 0;
  check("profile v2: the golden words are storable", r1_profile_v2_storable(w, why, sizeof(why)));
  struct Bad { size_t idx; uint16_t val; const char *word; };
  const Bad bad[] = {{0, 0, "244"}, {28, 105, "230"}, {28, 190, "230"}, {28, 100, "230"}, {2, 100, "power"}, {3, 9000, "power"}, {8, 101, "target"}, {15, 2, "source"}};
  bool all_refused = true, all_named = true;
  for (const Bad &b : bad) {
    uint16_t x[kProfileWords];
    std::memcpy(x, w, sizeof(x));
    x[b.idx] = b.val;
    why[0] = 0;
    if (r1_profile_v2_storable(x, why, sizeof(why))) all_refused = false;
    if (std::strstr(why, b.word) == nullptr) all_named = false;
  }
  check("profile v2: every value outside the V2 domain is refused BEFORE anything is stored", all_refused);
  check("profile v2: the refusal names the register or word", all_named);
  uint16_t ok_edge[kProfileWords];
  std::memcpy(ok_edge, w, sizeof(ok_edge));
  ok_edge[28] = 120;
  ok_edge[7] = 0;
  ok_edge[1] = 500;
  ok_edge[2] = 8000;
  why[0] = 0;
  check("profile v2: the edges are storable (230 = 120, a 0 % target, 500 W and 8000 W)", r1_profile_v2_storable(ok_edge, why, sizeof(why)));

  R1ProfileCache c;
  ProfileV2Bytes bytes = encode_profile_v2(p);
  r1_profile_set_loaded(c, RL_ABSENT, bytes);
  check("profile v2 load: an absent record is NOT_CAPTURED and carries no profile", c.cls == PC_NOT_CAPTURED && c.p.generation == 0);
  r1_profile_set_loaded(c, RL_OK, bytes);
  check("profile v2 load: a stored valid record is VALID and its copy is kept", c.cls == PC_VALID && c.p.generation == 7 && c.p.reg230 == 185);
  r1_profile_set_loaded(c, RL_WRONG_SIZE, bytes);
  check("profile v2 load: a record of the wrong size is CORRUPT and carries no profile", c.cls == PC_CORRUPT && c.p.generation == 0);
  r1_profile_set_loaded(c, RL_READ_ERROR, bytes);
  check("profile v2 load: an unreadable store is UNREADABLE, never NOT_CAPTURED", c.cls == PC_UNREADABLE);
  ProfileV2Bytes torn = bytes;
  torn[30] = (uint8_t) (torn[30] ^ 0x01);
  r1_profile_set_loaded(c, RL_OK, torn);
  check("profile v2 load: a flipped bit breaks the binding (CORRUPT) and carries no profile", c.cls == PC_CORRUPT && c.p.generation == 0);
  FallbackProfileV2 odd = p;
  odd.reg230 = 105;
  odd = seal_profile_v2(odd);
  r1_profile_set_loaded(c, RL_OK, encode_profile_v2(odd));
  check("profile v2 load: a sealed record outside the domain is CORRUPT_DOMAIN", c.cls == PC_CORRUPT_DOMAIN && c.p.generation == 0);

  const FallbackProfileV2 inv = r1_profile_v2_invalidated(p, 8);
  r1_profile_set_loaded(c, RL_OK, encode_profile_v2(inv));
  check("profile v2 invalidate: the flag, the V1 generation and a fresh seal make it INVALIDATED (not VALID, no profile)", c.cls == PC_INVALIDATED && inv.generation == 8 && profile_v2_defect(inv) == PV2_DEFECT_NONE && c.p.generation == 0);
  check("profile v2 invalidate: the generation never falls", r1_profile_v2_invalidated(p, 3).generation == 7);

  r1_profile_set_loaded(c, RL_OK, bytes);
  UrmLive live;
  live.r230 = p.reg230;
  live.r232 = p.reg232;
  live.r243 = p.reg243;
  live.r244 = p.reg244;
  live.r248 = p.reg248;
  for (size_t i = 0; i < kSlotCount; i++) {
    live.power[i] = p.reg256_261[i];
    live.target[i] = p.reg268_273[i];
    live.source[i] = p.reg274_279[i];
    live.times[i] = p.reg250_255[i];
  }
  check("profile v2 live match: equal on every E1 and CTX register and a fresh cache is a MATCH", r1_profile_live_match(c, live, true));
  check("profile v2 live match: a stale cache is never a match", !r1_profile_live_match(c, live, false));
  UrmLive d1 = live;
  d1.target[0] = 99;
  check("profile v2 live match: one E1 difference (a target) is no match", !r1_profile_live_match(c, d1, true));
  UrmLive d2 = live;
  d2.times[4] = 7;
  check("profile v2 live match: one CTX difference (a slot time) is no match", !r1_profile_live_match(c, d2, true));
  UrmLive d3 = live;
  d3.source[1] = 1;
  check("profile v2 live match: a source word the profile does not have is no match", !r1_profile_live_match(c, d3, true));
  r1_profile_set_loaded(c, RL_OK, encode_profile_v2(inv));
  check("profile v2 live match: an INVALIDATED profile never matches", !r1_profile_live_match(c, live, true));
}


// -----------------------------------------------------------------------------------------------------------------------------------------------
// D4k: the V2 verdict on the review candidate (9.4), the unexplained-change detector over the poll cache (9.2), the slot facts, the stop at target and the baseline re-tick (9.3)
// -----------------------------------------------------------------------------------------------------------------------------------------------
static void s_candidate_verdict() {
  uint16_t w31[31];
  r1_profile_v2_words(make_profile(1), w31);
  char out[128];
  r1_candidate_verdict(false, true, w31, out, sizeof(out));
  check("verdict: no candidate, no verdict text", out[0] == '\0');
  r1_candidate_verdict(true, false, w31, out, sizeof(out));
  check("verdict: a candidate the V1 review does not allow is NOT_ELIGIBLE", r1_streq(out, "NOT_ELIGIBLE"));
  r1_candidate_verdict(true, true, w31, out, sizeof(out));
  check("verdict: a candidate the V2 domain holds is OK", r1_streq(out, "OK"));
  uint16_t bad[31];
  for (int i = 0; i < 31; i++) bad[i] = w31[i];
  bad[28] = 100;  // register 230 outside 120..185
  r1_candidate_verdict(true, true, bad, out, sizeof(out));
  check("verdict: register 230 outside the declared domain is REFUSED with the reason", std::strncmp(out, "REFUSED:register 230 reads 100 A", 32) == 0);
  bad[28] = w31[28];
  bad[0] = 1;
  r1_candidate_verdict(true, true, bad, out, sizeof(out));
  check("verdict: register 244 not at 2 is REFUSED with the reason", std::strncmp(out, "REFUSED:register 244 reads 1", 28) == 0);
  bad[0] = w31[0];
  bad[2] = 100;  // slot 2 power below 500 W
  r1_candidate_verdict(true, true, bad, out, sizeof(out));
  check("verdict: a slot power outside 500..8000 is REFUSED naming the slot", std::strncmp(out, "REFUSED:slot 2 power reads 100 W", 32) == 0);
  static World w;
  init(w, true, false, 185, 0x0000);
  tick(w, 3);
  R1Pub p;
  r1_publish(w.rt, w.f, p);
  check("verdict: no candidate leaves the profile version text as it was", r1_streq(p.profile_version, "v2;g=1"));
  std::strncpy(w.f.cand_verdict, "OK", sizeof(w.f.cand_verdict) - 1);
  r1_publish(w.rt, w.f, p);
  check("verdict: the verdict is appended to the profile version text", r1_streq(p.profile_version, "v2;g=1;cand=OK") && all_ascii_bounded(p));
  std::strncpy(w.f.cand_verdict, "REFUSED:slot 2 power reads 100 W (500..8000)", sizeof(w.f.cand_verdict) - 1);
  r1_publish(w.rt, w.f, p);
  check("verdict: a refusal reaches the owner in the same text", std::strstr(p.profile_version, ";cand=REFUSED:slot 2 power") != nullptr);
  static World n;
  init(n, false, false, 185, 0x0000);
  std::strncpy(n.f.cand_verdict, "OK", sizeof(n.f.cand_verdict) - 1);
  r1_publish(n.rt, n.f, p);
  check("verdict: with no saved profile the text is NONE plus the verdict (the first Save)", r1_streq(p.profile_version, "NONE;cand=OK"));
}

static UrmLive live_of(const World &w) {
  uint16_t a[3] = {w.reg[230], w.reg[231], w.reg[232]};
  uint16_t b[53];
  for (int i = 0; i < 53; i++) b[i] = w.reg[241 + i];
  return r1_live_from_blocks(a, b);
}

static void s_poll_detector() {
  static World w;
  init(w, false, false, 185, 0x0000);
  w.f.unexplained_enabled = true;
  r1_observe_poll(w.rt, w.f, live_of(w), 1, true);
  check("poll detector: the first poll only sets the baseline", w.rt.urm.rec.unexplained_changes == 0 && w.rt.known_valid);
  w.reg[248] = 0;
  r1_observe_poll(w.rt, w.f, live_of(w), 1, true);
  check("poll detector: the same poll counter is not observed twice", w.rt.urm.rec.unexplained_changes == 0);
  r1_observe_poll(w.rt, w.f, live_of(w), 2, false);
  check("poll detector: a cache that is not fresh is never observed", w.rt.urm.rec.unexplained_changes == 0);
  r1_observe_poll(w.rt, w.f, live_of(w), 2, true);
  check("poll detector: a change between two polls with no ECCO write is counted once, no bus read was needed", w.rt.urm.rec.unexplained_changes == 1 && w.reads == 0 && w.writes.empty());
  r1_observe_poll(w.rt, w.f, live_of(w), 3, true);
  check("poll detector: an unchanged next poll counts nothing more", w.rt.urm.rec.unexplained_changes == 1);
  tick(w, 5);
  r1_note_write(w.rt, w.now);
  w.reg[250] = 130;
  tick(w, 40);  // the poll comes later than 30 s after the write, but no poll has been seen since the write
  r1_observe_poll(w.rt, w.f, live_of(w), 4, true);
  check("poll detector: a change seen by the first poll after an ECCO write is the write's own, however late the poll", w.rt.urm.rec.unexplained_changes == 1);
  r1_note_write(w.rt, w.now);
  r1_observe_poll(w.rt, w.f, live_of(w), 4, true);  // the same poll counter: must NOT consume the write flag
  tick(w, 40);
  w.reg[251] = 230;
  r1_observe_poll(w.rt, w.f, live_of(w), 5, true);
  check("poll detector: a repeated poll counter does not use up the write report", w.rt.urm.rec.unexplained_changes == 1);
  tick(w, 5);
  w.reg[279] ^= 1;
  r1_observe_poll(w.rt, w.f, live_of(w), 6, true);
  check("poll detector: the last source word (register 279) is watched", w.rt.urm.rec.unexplained_changes == 2);
  tick(w, 5);
  R1Pub p;
  r1_publish(w.rt, w.f, p);
  check("poll detector: the counter is published and persists in the record", p.c_unexplained == 2 && w.stored_valid && w.stored.unexplained_changes == 2);
  static World v;
  init(v, false, false, 185, 0x0000);
  r1_observe_poll(v.rt, v.f, live_of(v), 1, true);
  v.reg[248] = 0;
  r1_observe_poll(v.rt, v.f, live_of(v), 2, true);
  check("poll detector: disabled, it counts nothing (but keeps the baseline)", v.rt.urm.rec.unexplained_changes == 0 && v.rt.known_valid);
}

static void fill_slot_table(World &w, uint16_t minute, uint8_t second) {
  w.f.slot_table_ok = true;
  for (int i = 0; i < 6; i++) {
    w.f.slot_time[i] = w.reg[250 + i];
    w.f.slot_source[i] = w.reg[274 + i];
    w.f.slot_target[i] = w.reg[268 + i];
  }
  w.f.minute_of_day = minute;
  w.f.second_of_minute = second;
  r1_slot_facts_apply(w.f);
}

static void tick_slots(World &w, int seconds, uint16_t minute) {
  for (int s = 0; s < seconds; s++) {
    fill_slot_table(w, minute, 0);
    tick(w, 1);
  }
}

static void s_slot_facts() {
  static World w;
  init(w, true, false, 185, 0x0001);  // slots start 01:00, 02:00 .. 06:00; only slot 1 has a Grid source and its target is 100
  fill_slot_table(w, 90, 10);          // 01:30:10, slot 1 runs
  check("slot facts: the running Grid slot ends in 1790 s", w.f.secs_to_slot_end == 1790u && w.f.slot_end_epoch == w.f.epoch + 1790u);
  check("slot facts: slot 1 runs and is not tickable, slots 2..6 start more than 300 s away and are", w.f.tickable_mask == 0x3E);
  check("slot facts: the target of the running Grid slot is read (100)", w.f.grid_slot_target == 100);
  w.f.plan_target = 80;
  check("slot facts: a plan target below the slot target makes the planned stop apply", r1_planned_stop_applies(w.f));
  w.f.plan_target = 100;
  check("slot facts: a plan target equal to the slot target does not (the lease ends normally)", !r1_planned_stop_applies(w.f));
  w.f.plan_target = 0;
  check("slot facts: no plan target, no planned stop", !r1_planned_stop_applies(w.f));
  w.f.plan_target = 80;
  fill_slot_table(w, 118, 0);  // 01:58, slot 2 starts in 120 s
  check("slot facts: a slot that starts within 300 s is not tickable", w.f.tickable_mask == 0x3C);
  fill_slot_table(w, 30, 0);  // 00:30: slot 6 wraps over midnight and has no Grid source
  check("slot facts: no running Grid slot (slot 6 has no source): no end, no target, the planned stop does not apply", w.f.secs_to_slot_end == kSecsUnknown && w.f.slot_end_epoch == 0 && w.f.grid_slot_target < 0 && !r1_planned_stop_applies(w.f));
  check("slot facts: slot 6 wraps over midnight and runs at 00:30, slot 1 starts in 30 minutes", (w.f.tickable_mask & 0x20) == 0 && (w.f.tickable_mask & 0x01) != 0);
  w.f.slot_table_ok = false;
  fill_slot_table(w, 90, 10);
  w.f.slot_table_ok = false;
  r1_slot_facts_apply(w.f);
  check("slot facts: an untrusted table or clock gives nothing (fail closed)", w.f.tickable_mask == 0 && w.f.secs_to_slot_end == kSecsUnknown && w.f.slot_end_epoch == 0 && w.f.grid_slot_target < 0 && !r1_planned_stop_applies(w.f));
  w.reg[274] = 0x0002;  // bit 1 only (not the Grid bit): still a charge source, so the slot end is known, but it is no Grid slot
  fill_slot_table(w, 90, 10);
  check("slot facts: a charge source other than Grid still gives the slot end but no Grid slot target", w.f.secs_to_slot_end == 1790u && w.f.grid_slot_target < 0);
  w.reg[274] = 0x0001;
  w.reg[252] = 2500;  // not a time
  fill_slot_table(w, 90, 10);
  check("slot facts: a slot time that is not an HHMM gives nothing (fail closed)", w.f.tickable_mask == 0 && w.f.secs_to_slot_end == kSecsUnknown);
  w.reg[252] = 300;
  fill_slot_table(w, 1440, 0);
  check("slot facts: a minute of day out of range gives nothing", w.f.tickable_mask == 0 && w.f.grid_slot_target < 0);
  w.reg[251] = w.reg[250];  // a zero-length slot 1 covers nothing
  fill_slot_table(w, 60, 0);
  check("slot facts: a zero-length slot never runs and is not due soon", w.f.grid_slot_target < 0 && (w.f.tickable_mask & 0x01) != 0);
}

static void s_target_stop() {
  static World w;
  init(w, true, true, 120, 0x0001);
  w.f.gentle_active = true;
  w.f.soc_ok = true;
  w.f.plan_target = 80;
  w.f.soc = 79;
  fill_slot_table(w, 90, 0);
  bool asked = false;
  for (int s = 0; s < 30; s++) {
    tick(w, 1);
    asked = asked || r1_target_stop_tick(w.rt, w.f);
  }
  check("stop at target: below the plan target nothing is asked", !asked && w.rt.urm.f4.runs == 0);
  w.f.soc = 80;
  int asked_at = -1;
  const uint32_t slot_end_when_asked = w.f.slot_end_epoch;
  for (int s = 0; s < 40; s++) {
    tick(w, 1);
    if (r1_target_stop_tick(w.rt, w.f) && asked_at < 0) {
      asked_at = s;
      w.f.slot_end_epoch = 0;  // the poll cache moves on before F4 verifies: the end of the slot is the one captured when the stop was asked
      w.f.grid_slot_target = -1;
    }
  }
  check("stop at target: asked once, after the target has been met for 20 s", asked_at >= 19 && asked_at <= 21);
  check("stop at target: a PLANNED F4 (TARGET_REACHED) cleared slot 1 and verified, no latch, no episode", w.reg[274] == 0 && w.rt.urm.f4.state == F4_VERIFIED && w.rt.urm.f4.reason == F4R_TARGET_REACHED && !urm_latch(w.rt.urm) && w.rt.urm.stage == UST_IDLE);
  check("stop at target: the baseline re-tick is owed 300 s after the slot end that was running when it was asked", r1_planned_owed(w.rt) && w.rt.planned.owed_mask == 1 && slot_end_when_asked != 0 && w.rt.planned.not_before_epoch == slot_end_when_asked + kBaselineTickMarginS);
  check("stop at target: F4 ran once", w.rt.urm.f4.runs == 1);
  static World d;
  init(d, true, true, 120, 0x0001);
  d.f.gentle_active = true;
  d.f.soc_ok = true;
  d.f.plan_target = 80;
  d.f.soc = 80;
  fill_slot_table(d, 90, 0);
  int dasked_at = -1;
  for (int s = 0; s < 50; s++) {
    tick(d, 1);
    if (s == 10) d.f.soc = 79;  // a stray frame: the target must be met for 20 s in a row
    if (s == 12) d.f.soc = 80;
    if (r1_target_stop_tick(d.rt, d.f) && dasked_at < 0) dasked_at = s;
  }
  check("stop at target: a dip below the target restarts the 20 s debounce", dasked_at == 32 && d.rt.urm.f4.runs == 1);
  static World e;
  init(e, true, true, 120, 0x0001);
  e.f.gentle_active = true;
  e.f.soc_ok = true;
  e.f.plan_target = 100;  // not below the slot target (100): the lease ends normally
  e.f.soc = 100;
  fill_slot_table(e, 90, 0);
  bool easked = false;
  for (int s = 0; s < 60; s++) {
    tick(e, 1);
    easked = easked || r1_target_stop_tick(e.rt, e.f);
  }
  check("stop at target: a target equal to the slot's own target is a normal end (no F4)", !easked && e.rt.urm.f4.runs == 0 && e.reg[274] == 1);
  static World g;
  init(g, true, true, 120, 0x0001);
  g.f.gentle_active = true;
  g.f.soc_ok = false;  // no fresh SOC reading
  g.f.plan_target = 80;
  g.f.soc = 90;
  fill_slot_table(g, 90, 0);
  bool gasked = false;
  for (int s = 0; s < 60; s++) {
    tick(g, 1);
    gasked = gasked || r1_target_stop_tick(g.rt, g.f);
  }
  check("stop at target: a stale SOC reading never stops the charge", !gasked && g.reg[274] == 1);
  static World h;
  init(h, true, true, 120, 0x0001);
  h.f.gentle_active = true;
  h.f.soc_ok = true;
  h.f.plan_target = 80;
  h.f.soc = 90;
  fill_slot_table(h, 90, 0);
  r1_stop_grid_charging(h.rt, h.f, "OWNER_STOP");
  bool hasked = false;
  for (int s = 0; s < 60; s++) {
    tick(h, 1);
    hasked = hasked || r1_target_stop_tick(h.rt, h.f);
  }
  check("stop at target: nothing is asked while the recovery latch is set", !hasked && h.rt.urm.f4.runs == 1);
  static World k;
  init(k, true, true, 120, 0x0001);
  k.f.gentle_active = true;
  k.f.soc_ok = true;
  k.f.plan_target = 80;
  k.f.soc = 90;
  k.f.slot_table_ok = false;  // the slot table is not known: the lease ends normally
  r1_slot_facts_apply(k.f);
  bool kasked = false;
  for (int s = 0; s < 60; s++) {
    tick(k, 1);
    kasked = kasked || r1_target_stop_tick(k.rt, k.f);
  }
  check("stop at target: with no slot table the planned stop does not apply", !kasked && k.reg[274] == 1);
  w.f.gentle_active = false;
  r1_target_stop_tick(w.rt, w.f);
  check("stop at target: the once-per-lease latch is released when the lease ends", !w.rt.target_stop_done);
}

static void bt_setup(World &w, bool valid_profile, uint8_t cleared_mask, uint8_t second_slot_profile_mask) {
  init(w, valid_profile, false, 185, 0x0000);  // slot 1's Grid bit is cleared (the planned stop ran); the profile ticks it
  if (valid_profile && second_slot_profile_mask != 0) {
    for (int i = 1; i < 6; i++) {
      if ((second_slot_profile_mask >> i) & 1) {
        w.f.profile.reg274_279[i] = 1;
        w.reg[274 + i] = 0;
      }
    }
    w.f.profile = seal_profile_v2(w.f.profile);
  }
  w.rt.planned = planned_stop_make(cleared_mask, (uint8_t) (1 | second_slot_profile_mask), F4R_TARGET_REACHED, true, w.f.epoch - 400u);  // the profile ticked these slots when the stop ran; due 100 s ago
  w.rt.planned_since_ms = w.now;
}

static void s_baseline_tick() {
  static World w;
  bt_setup(w, true, 1, 0);
  w.reg[274] = 0x0002;  // an undecoded bit of the source word must survive
  int write_tick = -1, retired_tick = -1;
  for (int s = 0; s < 40; s++) {  // 02:30, slot 2 runs, slot 1 starts in 22.5 h
    tick_slots(w, 1, 150);
    if (write_tick < 0 && count_writes_to(w, 274) >= 1) write_tick = s;
    if (retired_tick < 0 && !r1_planned_owed(w.rt)) retired_tick = s;
  }
  check("baseline: the confirming read is a SEPARATE fresh read at least 2 s after the write", write_tick >= 0 && retired_tick >= write_tick + 2);
  check("baseline: the owed slot is re-ticked once the slot has ended (the word keeps its other bits)", w.reg[274] == 0x0003 && count_writes_to(w, 274) == 1);
  check("baseline: only register 274 was written, and nothing else (230 and the other words stay)", w.writes.size() == 1 && w.reg[230] == 185);
  check("baseline: the owed record is retired and committed", !r1_planned_owed(w.rt) && w.small_commits[SMALL_PLANNED] >= 1 && w.rt.bt.ticked == 1);
  check("baseline: exactly three reads (register 230, the source words, the confirming read) and one write: a verified slot is retired at once, not by another round", w.reads == 3 && w.writes.size() == 1);
  check("baseline: a re-tick is a raise, the 10 minute post-raise watch runs", w.rt.watch.active);
  R1Pub p;
  r1_publish(w.rt, w.f, p);
  check("baseline: published: no longer owed, not overdue", !p.planned_stop_owed && !p.baseline_overdue);
  check("baseline: no latch, no episode, no recovery record", !urm_latch(w.rt.urm) && w.rt.urm.stage == UST_IDLE && w.rt.urm.rec.state == RS_CLEAR);
  tick_slots(w, 30, 150);
  check("baseline: nothing more is written once nothing is owed", w.writes.size() == 1);

  static World a;
  bt_setup(a, true, 1, 0);
  a.rt.planned = planned_stop_make(1, 1, F4R_TARGET_REACHED, true, a.f.epoch + 1000u);  // not before slot end + 300 s, 1300 s ahead
  tick_slots(a, 60, 150);
  check("baseline: not before the recorded time (slot end + 300 s)", a.writes.empty() && r1_planned_owed(a.rt));

  static World b;
  bt_setup(b, true, 1, 0);
  tick_slots(b, 30, 90);  // 01:30: slot 1 runs
  check("baseline: a slot that is running is never re-ticked (and no read is spent on it)", b.writes.empty() && b.reads == 0 && r1_planned_owed(b.rt));
  tick_slots(b, 5, 59);   // 00:59: slot 1 starts in 60 s
  check("baseline: a slot that starts within 300 s is not re-ticked", b.writes.empty() && r1_planned_owed(b.rt));

  static World c;
  bt_setup(c, true, 1, 0);
  r1_stop_grid_charging(c.rt, c.f, "OWNER_STOP");
  tick_slots(c, 60, 150);
  check("baseline: the recovery latch holds it (an emergency stop is restored only by the manager)", count_writes_to(c, 274) == 0 && urm_latch(c.rt.urm) && r1_planned_owed(c.rt));

  static World d;
  bt_setup(d, true, 1, 0);
  d.ct_on = false;
  tick_slots(d, 90, 150);
  check("baseline: a stale CT holds it (no raise without trusted import data; the protection response may only LOWER register 230)", count_writes_to(d, 274) == 0 && d.reg[274] == 0 && r1_planned_owed(d.rt));

  static World e;
  bt_setup(e, false, 1, 0);
  tick_slots(e, 60, 150);
  check("baseline: without a VALID saved profile nothing is re-ticked", e.writes.empty());

  static World g;
  bt_setup(g, true, 1, 0);
  g.f.obligation_open = true;
  g.f.feature_mask = kFeatureGentle;
  tick_slots(g, 60, 150);
  check("baseline: while a lease is open nothing is re-ticked", g.writes.empty());

  static World h;
  bt_setup(h, true, 1, 0);
  h.reg[274] = 0x0001;  // the owner re-ticked it at the display
  tick_slots(h, 30, 150);
  check("baseline: a slot the owner re-ticked meanwhile is retired without a write", h.writes.empty() && !r1_planned_owed(h.rt));

  static World i;
  bt_setup(i, true, 1, 0);
  i.f.import_latest_w = 3000;
  i.f.import_mean30_w = 3000;
  tick_slots(i, 130, 150);
  check("baseline: no headroom holds it (the gate, 3000 W import + the charger at 185 A + 500 W > 11 kW), asked again, never a failure", i.writes.empty() && r1_planned_owed(i.rt) && !i.rt.bt.gave_up && i.rt.bt.fails == 0);
  i.f.import_latest_w = 500;
  i.f.import_mean30_w = 500;
  tick_slots(i, 140, 150);
  check("baseline: the held re-tick goes through once there is headroom", i.reg[274] == 1 && !r1_planned_owed(i.rt));

  static World j;
  bt_setup(j, true, 1, 0);
  j.stuck_reg = 274;  // the write never takes effect
  tick_slots(j, 30, 150);
  check("baseline: a failed attempt waits 60 s before the next one", count_writes_to(j, 274) == 1 && j.rt.bt.fails == 1);
  tick_slots(j, 370, 150);
  check("baseline: a re-tick that does not read back is a failure, retried every 60 s, and the machine gives up after five", j.rt.bt.gave_up && j.rt.bt.fails == kBtMaxFails && count_writes_to(j, 274) == kBtMaxFails && r1_planned_owed(j.rt));
  R1Pub q;
  r1_publish(j.rt, j.f, q);
  check("baseline: the owner is told: GAVE_UP in the last event, the stop stays owed (FW-082)", q.planned_stop_owed && std::strstr(q.last_event, "GAVE_UP") != nullptr);
  tick_slots(j, 200, 150);
  check("baseline: after giving up nothing more is written", count_writes_to(j, 274) == kBtMaxFails);

  static World n;
  bt_setup(n, true, 1, 0);
  n.reg[230] = 0;  // not a plausible current: the read is a failure, nothing is written
  tick_slots(n, 20, 150);
  check("baseline: register 230 that does not read as a current stops the attempt (nothing written)", n.writes.empty() && n.rt.bt.fails >= 1);

  static World k;
  bt_setup(k, true, 9, 8);  // slots 1 and 4 owed and ticked by the profile
  tick_slots(k, 60, 150);
  check("baseline: two owed slots are re-ticked one at a time, each confirmed by its own read", k.reg[274] == 1 && k.reg[277] == 1 && !r1_planned_owed(k.rt) && k.rt.bt.ticked == 2 && k.reads == 6);
  check("baseline: slot 1 was written before slot 4 (lowest first)", k.writes.size() == 2 && k.writes[0].reg == 274 && k.writes[1].reg == 277 && k.writes[1].at_ms > k.writes[0].at_ms);

  static World m;
  bt_setup(m, true, 1, 0);
  m.f.profile.reg274_279[0] = 0;  // the owner saved a profile that no longer ticks slot 1
  m.f.profile = seal_profile_v2(m.f.profile);
  tick_slots(m, 20, 150);
  check("baseline: a saved profile that no longer ticks the owed slot retires the record (nothing is re-ticked)", m.writes.empty() && !r1_planned_owed(m.rt));

  // end to end: the stop at target, then the re-tick after the slot end
  static World z;
  init(z, true, true, 120, 0x0001);
  z.f.gentle_active = true;
  z.f.soc_ok = true;
  z.f.plan_target = 80;
  z.f.soc = 80;
  uint16_t minute = 90;  // 01:30
  for (int s = 0; s < 2300; s++) {
    if (s == 100) {  // the lease ends (its restore is not modelled here)
      z.f.gentle_active = false;
      z.f.obligation_open = false;
      z.f.feature_mask = 0;
    }
    minute = (uint16_t) (90 + s / 60);
    fill_slot_table(z, minute, (uint8_t) (s % 60));
    tick(z, 1);
    r1_target_stop_tick(z.rt, z.f);
  }
  check("stop at target, end to end: F4 stopped the charge at the target and the owed slot was re-ticked after the slot end", z.rt.urm.f4.runs == 1 && z.reg[274] == 1 && !r1_planned_owed(z.rt) && z.rt.bt.ticked == 1);
  uint32_t first_write_s = 0;
  for (const Wr &x : z.writes) {
    if (x.reg == 274 && x.value == 1) first_write_s = (x.at_ms - 1000000u) / 1000u;
  }
  check("stop at target, end to end: the re-tick came after the slot end (02:00) plus 300 s, i.e. not before 02:05", first_write_s >= 2100u - 5u + 0u && first_write_s <= 2250u);
}


static void s_arm_and_sync() {
  check("reading fresh: a reading never taken is not fresh (also within the first 90 s of uptime)", !r1_reading_fresh(100000, 0) && !r1_reading_fresh(50000, 0));
  check("reading fresh: 90 s old is fresh, 90.001 s old is not", r1_reading_fresh(190000, 100000) && !r1_reading_fresh(190001, 100000));
  check("reading fresh: the uptime wrap does not matter", r1_reading_fresh(5000, 0xFFFFFFFFu - 10000u));
  ArmWatch a;
  check("arm expiry: an arm that is off never expires", !r1_arm_expired(a, false, 1000));
  check("arm expiry: the first look at an arm that is on starts its 60 s", !r1_arm_expired(a, true, 2000));
  check("arm expiry: still valid after exactly 60 s", !r1_arm_expired(a, true, 62000));
  check("arm expiry: expired just after 60 s", r1_arm_expired(a, true, 62001));
  check("arm expiry: turning it off resets the watch (a new turn on gets a fresh 60 s)", !r1_arm_expired(a, false, 63000) && !r1_arm_expired(a, true, 64000) && !r1_arm_expired(a, true, 100000));
  check("arm expiry: and it expires 60 s after the NEW turn on", !r1_arm_expired(a, true, 124000) && r1_arm_expired(a, true, 124001));
  ArmWatch b;
  check("arm expiry: the watches of two arms are independent", !r1_arm_expired(a, false, 130000) && !r1_arm_expired(b, true, 130000) && r1_arm_expired(b, true, 190001));
  static World w;
  init(w, true, false, 185, 0x0000);
  tick(w, 3);
  check("sync: with nothing open and no latch the clock sync is allowed", !r1_sync_blocked(w.rt, w.f));
  w.f.obligation_open = true;
  check("sync: refused during a lease (any open obligation)", r1_sync_blocked(w.rt, w.f));
  w.f.obligation_open = false;
  w.rt.planned = planned_stop_make(1, 1, F4R_TARGET_REACHED, true, w.f.epoch);
  check("sync: refused while a planned stop is owed", r1_sync_blocked(w.rt, w.f));
  w.rt.planned = seal_planned(PlannedStopRecordV1{});
  r1_stop_grid_charging(w.rt, w.f, "OWNER_STOP");
  tick(w, 20);
  check("sync: refused while the recovery latch is set or a recovery record is open", r1_sync_blocked(w.rt, w.f));
}


static R1LeaseIn open_lease_in() {
  R1LeaseIn in;
  in.open = true;
  in.original_a = 185;
  in.floor_a = 120;
  in.max_a = 185;
  in.forced = 0;
  in.changes = 1;
  in.ceiling_w = 8000;
  in.bound_s = 21600;
  in.end_epoch = 1797010800u;
  in.start_epoch = 1797000000u;
  return in;
}

static void s_lease_sidecar() {
  R1LeaseCache c;
  LeaseBytes none{};
  check("lease sidecar: a cache that was never loaded commits nothing", !r1_lease_commit_due(c, r1_lease_want(open_lease_in()), 100000));
  r1_lease_set_loaded(c, RL_ABSENT, none);
  check("lease sidecar: an absent record is a CLEAR record in the cache", c.known && c.rec.state == LV2_CLEAR && c.load == RL_ABSENT && lease_defect(c.rec) == SM_NONE);
  R1LeaseIn in = open_lease_in();
  const LeaseRecordV2 w = r1_lease_want(in);
  check("lease sidecar: the wanted record of an open Gentle lease is sealed and carries the extras",
        lease_defect(w) == SM_NONE && w.state == LV2_ACTIVE && w.kind == LVK_GENTLE && w.latched_ceiling_w == 8000 && w.original_a == 185 && w.staged_floor_a == 120 && w.staged_max_a == 185 &&
            w.forced_used == 0 && w.changes_used == 1 && w.bound_s == 21600 && w.end_epoch == 1797010800u && w.start_epoch == 1797000000u && w.adjusted_mask == 0);
  check("lease sidecar: a commit is due for a record that differs from the stored one", r1_lease_commit_due(c, w, 100000));
  r1_lease_commit_result(c, w, false, 100000);
  check("lease sidecar: after a failed attempt nothing is due for 10 s, then it is asked again", !r1_lease_commit_due(c, w, 105000) && r1_lease_commit_due(c, w, 110000) && c.fails == 1);
  for (int i = 0; i < 5; i++) r1_lease_commit_result(c, w, false, 110000 + 10000u * (uint32_t) (i + 1));
  check("lease sidecar: six failures in a row stop the attempts of this boot", c.fails == kLeaseMaxFails && !r1_lease_commit_due(c, w, 500000));
  R1LeaseCache c2 = c;
  c2.fails = 3;
  r1_lease_commit_result(c2, w, true, 600000);
  check("lease sidecar: a verified commit after failures resets the failure count", c2.fails == 0 && c2.rec.latched_ceiling_w == 8000);
  R1LeaseCache d;
  r1_lease_set_loaded(d, RL_ABSENT, none);
  r1_lease_commit_result(d, w, true, 120000);
  check("lease sidecar: a verified commit makes the stored record the wanted one", d.rec.latched_ceiling_w == 8000 && d.load == RL_OK && d.fails == 0 && !r1_lease_commit_due(d, w, 200000));
  R1LeaseIn in2 = in;
  in2.changes = 9;
  check("lease sidecar: the informational change counter alone never costs a flash write", !r1_lease_commit_due(d, r1_lease_want(in2), 200000));
  in2.ceiling_w = 6000;
  check("lease sidecar: a lowered ceiling is committed (10 s after the previous attempt)", !r1_lease_commit_due(d, r1_lease_want(in2), 125000) && r1_lease_commit_due(d, r1_lease_want(in2), 130000));
  in2 = in;
  in2.forced = 2;
  check("lease sidecar: the forced-decrease budget used is committed", r1_lease_commit_due(d, r1_lease_want(in2), 200000));
  in2 = in;
  in2.adjusted = true;
  in2.planned_owed = 0x01;
  const LeaseRecordV2 w3 = r1_lease_want(in2);
  check("lease sidecar: the adjusted-register mask and the planned-owed mask are carried", w3.adjusted_mask == 1 && w3.planned_owed_mask == 1 && r1_lease_commit_due(d, w3, 200000));
  in2 = in;
  in2.ceiling_w = 12000;
  check("lease sidecar: a ceiling out of range is stored as none (0), never as an unreadable record", r1_lease_want(in2).latched_ceiling_w == 0 && lease_defect(r1_lease_want(in2)) == SM_NONE);
  in2 = in;
  in2.ceiling_w = 2000;
  check("lease sidecar: a ceiling below 3000 W is stored as none (0)", r1_lease_want(in2).latched_ceiling_w == 0);
  R1LeaseIn closed;
  const LeaseRecordV2 wc = r1_lease_want(closed);
  check("lease sidecar: a closed lease wants a CLEAR record, and clearing the stored ACTIVE one is due", wc.state == LV2_CLEAR && lease_defect(wc) == SM_NONE && r1_lease_commit_due(d, wc, 200000));
  R1LeaseCache e;
  r1_lease_set_loaded(e, RL_OK, encode_lease(w));
  check("lease sidecar: the boot load puts the stored record in the cache (and an equal wanted record costs nothing)", e.rec.latched_ceiling_w == 8000 && !r1_lease_commit_due(e, w, 100000));
  R1LeaseCache f2;
  r1_lease_set_loaded(f2, RL_READ_ERROR, none);
  check("lease sidecar: an unreadable stored record is a CLEAR cache, so the open lease's record is written", f2.rec.state == LV2_CLEAR && r1_lease_commit_due(f2, w, 100000));
  check("lease sidecar: the boot restores the stored ceiling only for the same lease while it is open",
        lease_restore_ceiling(RL_OK, e.rec, true, 185) == 8000 && lease_restore_ceiling(RL_OK, e.rec, false, 185) == 0 && lease_restore_ceiling(RL_OK, e.rec, true, 150) == 0);
}


static void s_recovery_ring() {
  static World w;
  init(w, true, true, 120, 0x0001);
  tick(w, 3);
  check("ring: nothing is committed while no episode has ended", w.small_commits[SMALL_RING] == 0 && w.rt.recovery_ring.e[0].event_seq == 0);
  r1_stop_grid_charging(w.rt, w.f, "OWNER_STOP");
  tick(w, 25);
  w.f.obligation_open = false;
  tick(w, 700);
  uint8_t refusal = 0;
  const uint32_t seq1 = w.rt.urm.rec.event_seq;
  const uint8_t r = r1_recovery_execute(w.rt, w.f, "REACTIVATE", "", "REACTIVATE 1", &refusal);
  check("ring: the episode ends with the owner's REACTIVATE", r == EX_OK && !urm_latch(w.rt.urm) && seq1 == 1);
  tick(w, 5);
  check("ring: the ended episode is in front of the ring (its event sequence, reason, the slots F4 stopped) and was committed once", w.rt.recovery_ring.e[0].event_seq == seq1 && w.rt.recovery_ring.e[0].event_seq != 0 && w.rt.recovery_ring.e[0].reason == RR_OWNER_STOP && (w.rt.recovery_ring.e[0].f4_slots & 1) != 0 && w.small_commits[SMALL_RING] == 1 && !w.rt.ring_commit_owed);
  check("ring: the entry is sealed (it survives a decode of the committed bytes)", decode_ring(encode_ring(w.rt.recovery_ring)).e[0].event_seq == seq1);
  tick(w, 30);
  check("ring: nothing more is committed while nothing changes", w.small_commits[SMALL_RING] == 1);
  static World v;
  init(v, true, true, 120, 0x0001);
  tick(v, 3);
  r1_stop_grid_charging(v.rt, v.f, "OWNER_STOP");
  tick(v, 25);
  v.f.obligation_open = false;
  tick(v, 700);
  v.rt.ring_commit_owed = false;
  r1_recovery_execute(v.rt, v.f, "REACTIVATE", "", "REACTIVATE 1", &refusal);
  tick(v, 2);
  check("ring: a commit that is owed is asked again until it succeeds (the io result decides, not the ask)", v.small_commits[SMALL_RING] >= 1 || v.rt.ring_commit_owed);
  R1BootIn b;
  b.ring_load = RL_OK;
  b.ring = encode_ring(w.rt.recovery_ring);
  static World u;
  init(u, true, false, 185, 0x0000);
  r1_boot(u.rt, u.f, b);
  check("ring: the boot loads the stored ring", u.rt.recovery_ring.e[0].event_seq == seq1 && !u.rt.ring_commit_owed);
  b.ring_load = RL_READ_ERROR;
  r1_boot(u.rt, u.f, b);
  check("ring: an unreadable stored ring is an empty one (history only; the next episode rewrites it)", u.rt.recovery_ring.e[0].event_seq == 0);
}

// ---------------------------------------------------------------------------------------------------------------------
// T-006: the A4 offline scenarios S1..S9 (design a4 REBOOT_POLICY_OPTIONS section 5), at the runtime level.
// A reboot loses the RAM runtime and keeps (a) the durable recovery record the dongle committed (w.stored), (b) the inverter (the registers), (c) the lease
// engine's own durable obligation (obligation_open at boot). Every scenario name starts with "A4 S<n>:" (test_r1_runtime pins that all nine exist).
// ---------------------------------------------------------------------------------------------------------------------
static void a4_reboot(World &w, bool obligation_open, bool clock_ok, int rec_override = -1) {
  w.f.now_ms = w.now;
  w.f.obligation_open = obligation_open;
  w.f.feature_mask = obligation_open ? kFeatureGentle : 0;
  w.f.clock_trusted = clock_ok;
  w.f.epoch = clock_ok ? 1797000000u + w.now / 1000u : 0u;
  R1BootIn b;
  if (rec_override >= 0) {
    b.rec_load = (uint8_t) rec_override;
  } else if (w.stored_valid) {
    b.rec_load = RL_OK;
    b.rec = w.stored;
  }
  r1_boot(w.rt, w.f, b);
  w.ticks = 0;
  if (w.ha_on) r1_heartbeat(w.rt, w.now);
  if (w.ct_on) {
    r1_ct_sample(w.rt, w.now, w.ct_w);
    w.last_ct_ms = w.now;
  }
}

static bool grid_bit_set(const World &w) {
  for (int i = 0; i < 6; i++) {
    if ((w.reg[274 + i] & 1u) != 0) return true;
  }
  return false;
}

static void s_a4_s1() {
  static World w;
  init(w, true, true, 60, 0x0001);
  w.ct_w = 1400;
  w.f.import_latest_w = 1400;
  w.f.import_mean30_w = 1400;
  tick(w, 30);
  const size_t n0 = w.writes.size();
  check("A4 S1: before the reboot a 60 A lease with slot 1 ticked is left alone (no write, 230 = 60 A)", n0 == 0 && w.reg[230] == 60 && w.reg[274] == 1 && !urm_latch(w.rt.urm));
  a4_reboot(w, true, true);
  check("A4 S1: the boot with the lease's obligation still open sets the latch before any I/O", urm_latch(w.rt.urm) && w.rt.urm.f4.latch_ram && w.writes.size() == n0);
  tick(w, 20);
  check("A4 S1: the Grid source is stopped (bit 0 of word 274 cleared) and 230 stays 60 A", !grid_bit_set(w) && w.reg[230] == 60 && count_writes_to(w, 230) == 0);
  check("A4 S1: the fault is recorded durably (record not CLEAR, reason BOOT_OPEN_OBLIGATION)", w.stored_valid && w.stored.state != RS_CLEAR && w.stored.reason == RR_BOOT_OPEN_OBLIGATION);
  R1Pub p;
  r1_publish(w.rt, w.f, p);
  check("A4 S1: published as a protective hold that names register 230 and slot 1's source word as held back",
        r1_streq(p.recovery_state, "PROTECTIVE_HOLD") && std::strstr(p.recovery_held_back, "r230") != nullptr && std::strstr(p.recovery_held_back, "s1src") != nullptr);
  tick(w, 900);
  check("A4 S1: 15 minutes later nothing was re-ticked and nothing was raised (one write in all: the stop)", !grid_bit_set(w) && w.reg[230] == 60 && w.writes.size() == n0 + 1 && w.writes[n0].reg == 274);
}

static void s_a4_s2() {
  static World w;
  init(w, true, true, 120, 0x0001);
  tick(w, 10);
  r1_stop_grid_charging(w.rt, w.f, "OWNER_STOP");
  tick(w, 20);
  check("A4 S2: the owner's stop is in force (slot 1 stopped, record not CLEAR, latch set)", !grid_bit_set(w) && w.stored_valid && w.stored.state != RS_CLEAR && urm_latch(w.rt.urm));
  const size_t n0 = w.writes.size();
  a4_reboot(w, false, true);
  check("A4 S2: the boot keeps the latch and the episode (the stored event is still the one before the reboot)", urm_latch(w.rt.urm) && w.rt.urm.rec.event_seq == w.stored.event_seq && w.rt.urm.rec.reason == RR_OWNER_STOP);
  tick(w, 1800);
  check("A4 S2: half an hour after the reboot the stopped source is still stopped: no automatic re-tick, no raise of 230", !grid_bit_set(w) && w.reg[230] == 120 && w.writes.size() == n0);
  LegacyRaise a = r1_legacy_raise_230(w.rt, w.f, 120, 185, true);
  check("A4 S2: a lease's own restore of 230 is held by the latch (R_F4_LATCHED), so END, Force, Accept and the plan cannot undo the stop", !a.allowed && a.reason == R_F4_LATCHED);
}

static void s_a4_s3() {
  static World w;
  init(w, true, false, 185, 0x0000);
  tick(w, 5);
  const size_t n0 = w.writes.size();
  a4_reboot(w, false, true, RL_READ_ERROR);
  check("A4 S3: an unreadable store at boot is DURABLE_LOST and the latch fails closed", urm_latch(w.rt.urm) && w.rt.urm.durable_lost && w.rt.urm.rec.result == RE_DURABLE_LOST);
  tick(w, 120);
  R1Pub p;
  r1_publish(w.rt, w.f, p);
  check("A4 S3: published 'durable unknown' as an unresolved fault in a protective hold", r1_streq(p.recovery_state, "PROTECTIVE_HOLD") && p.unresolved_fault && p.recovery_required);
  check("A4 S3: nothing is written (no restore, no raise, no re-tick) while the store is unknown", w.writes.size() == n0 && w.reg[230] == 185);
  static World v;
  init(v, true, true, 60, 0x0001);
  tick(v, 5);
  a4_reboot(v, true, true, RL_READ_ERROR);
  tick(v, 30);
  check("A4 S3: an unreadable store with a lease open still stops grid charging (a restrictive write only) and still never raises 230", !grid_bit_set(v) && v.reg[230] == 60 && count_writes_to(v, 230) == 0);
}

static void s_a4_s4() {
  static World w;
  init(w, true, true, 60, 0x0001);
  w.ha_on = false;
  tick(w, 330);
  check("A4 S4: the Home Assistant host is away for more than 300 s: SUPERVISION_LOST stops the Grid source", !grid_bit_set(w) && w.rt.urm.rec.reason == RR_SUPERVISION_LOST && urm_latch(w.rt.urm));
  const size_t n0 = w.writes.size();
  const uint32_t seq = w.stored.event_seq;
  const uint8_t reason = w.stored.reason;
  const uint32_t held = w.stored.held_back_mask;
  bool survived = true;
  bool quiet = true;
  bool no_reboot_due = true;
  for (int loop = 0; loop < 2; loop++) {  // the old 15 minute reboot loop: two more reboots, the host still away
    tick(w, 900);
    no_reboot_due = no_reboot_due && !r1_reboot_due(w.rt, w.f, false, true);
    a4_reboot(w, false, true);
    tick(w, 20);
    survived = survived && urm_latch(w.rt.urm) && w.rt.urm.rec.event_seq == seq && w.rt.urm.rec.reason == reason && w.rt.urm.rec.held_back_mask == held;
    quiet = quiet && !grid_bit_set(w) && w.reg[230] == 60;
  }
  check("A4 S4: the recovery state survives every reboot of the loop (same event, same reason, same held-back list, latch set)", survived);
  check("A4 S4: nothing is written by the later boots and 230 stays 60 A", quiet && w.writes.size() == n0);
  check("A4 S4: the quiescent reboot supervisor itself never asks for a reboot while the latch is set, however long the host is away", no_reboot_due);
}

static void s_a4_s5() {
  static World w;
  init(w, false, true, 120, 0x0003);
  w.reg[276] = 0x0001;
  w.ha_on = false;
  w.ct_on = false;
  w.f.telemetry_online = false;
  tick(w, 3);
  a4_reboot(w, true, false);
  tick(w, 20);
  check("A4 S5: after a reboot with no Wi-Fi, no clock, no Home Assistant and no CT the stop still works: every Grid bit cleared, other bits kept",
        !grid_bit_set(w) && w.reg[274] == 0x0002 && w.reg[276] == 0);
  check("A4 S5: the record is committed with an unknown time (epoch 0), the reason is BOOT_OPEN_OBLIGATION, 230 is not written (no profile)",
        w.stored_valid && w.stored.event_epoch == 0 && w.stored.reason == RR_BOOT_OPEN_OBLIGATION && count_writes_to(w, 230) == 0);
  R1Pub p;
  r1_publish(w.rt, w.f, p);
  check("A4 S5: published as protected without a profile (PREEMPTED_NO_PROFILE), every text plain ASCII", w.rt.urm.rec.result == RE_PREEMPTED_NO_PROFILE && all_ascii_bounded(p));
}

static void s_a4_s6() {
  static World w;
  init(w, true, true, 60, 0x0001);
  tick(w, 20);
  w.reg[230] = 80;  // the write 60 -> 80 reached the inverter; the dongle rebooted before it noted the result
  const size_t n0 = w.writes.size();
  a4_reboot(w, true, true);
  tick(w, 30);
  check("A4 S6: a reboot after a 230 write that took effect: the new value is classified (it stays), only the Grid stop is written", w.reg[230] == 80 && count_writes_to(w, 230) == 0 && w.writes.size() == n0 + 1 && !grid_bit_set(w));
  check("A4 S6: that is not counted as a foreign change (the unexplained counter stays 0)", w.rt.urm.rec.unexplained_changes == 0);
  R1Pub p;
  r1_publish(w.rt, w.f, p);
  check("A4 S6: 230 below the saved 185 A is a held-back raise, named in the held-back list", std::strstr(p.recovery_held_back, "r230") != nullptr);
  static World v;
  init(v, true, true, 60, 0x0001);
  tick(v, 20);
  const size_t m0 = v.writes.size();
  a4_reboot(v, true, true);  // the write never reached the inverter
  tick(v, 30);
  check("A4 S6: a reboot after a 230 write that did not take effect: 230 stays 60 A, no write to 230, only the Grid stop", v.reg[230] == 60 && count_writes_to(v, 230) == 0 && v.writes.size() == m0 + 1);
  static World x;
  init(x, true, true, 185, 0x0001);
  x.f.profile.reg230 = 120;  // the owner saved 120 A as the normal current
  x.f.profile = seal_profile_v2(x.f.profile);
  tick(x, 20);
  a4_reboot(x, true, true);
  tick(x, 30);
  check("A4 S6: 230 above the saved current after an in-flight raise is lowered once to the saved value (a restrictive write), never raised",
        x.reg[230] == 120 && count_writes_to(x, 230) <= 1 && x.rt.urm.rec.unexplained_changes == 0 && !grid_bit_set(x));
}

static void s_a4_s7() {
  static World w;
  init(w, true, true, 60, 0x0001);
  tick(w, 10);
  const size_t n0 = w.writes.size();
  a4_reboot(w, true, true);
  tick(w, 1);  // the second reboot comes one second into the first recovery: the latch exists, the first commit may or may not have happened
  a4_reboot(w, true, true);
  tick(w, 2);
  a4_reboot(w, true, true);
  tick(w, 30);
  check("A4 S7: three reboots in a row with the lease still open: the latch is set and the stop is in force", urm_latch(w.rt.urm) && !grid_bit_set(w) && w.reg[230] == 60);
  check("A4 S7: the stop is written at most once per boot and never anything else", w.writes.size() <= n0 + 3 && count_writes_to(w, 230) == 0);
  check("A4 S7: the recorded episode is the same cause after every boot", w.stored_valid && w.stored.reason == RR_BOOT_OPEN_OBLIGATION);
  const size_t n1 = w.writes.size();
  tick(w, 600);
  check("A4 S7: afterwards the dongle is quiet (no writes in 10 minutes)", w.writes.size() == n1);
}

static void s_a4_s8() {
  static World w;
  init(w, true, true, 60, 0x0001);
  tick(w, 60);
  w.ha_on = false;
  tick(w, 90);  // the measured longest planned Home Assistant restart
  w.ha_on = true;
  r1_heartbeat(w.rt, w.now);
  tick(w, 120);
  check("A4 S8: a planned restart of 90 s: no action (no write, no latch, the lease runs on)", w.writes.empty() && !urm_latch(w.rt.urm) && w.reg[274] == 1 && w.reg[230] == 60);
  static World v;
  init(v, true, true, 60, 0x0001);
  tick(v, 60);
  v.ha_on = false;
  tick(v, 280);
  check("A4 S8: 280 s without Home Assistant: still no action", v.writes.empty() && !urm_latch(v.rt.urm));
  tick(v, 40);
  check("A4 S8: past 300 s the dead-man stops grid charging (the defined action)", !grid_bit_set(v) && urm_latch(v.rt.urm) && v.rt.urm.rec.reason == RR_SUPERVISION_LOST);
  const size_t n0 = v.writes.size();
  tick(v, 1200);  // 25 minutes in all
  check("A4 S8: at 25 minutes the stop is held, nothing was re-ticked or raised, and no reboot was asked for", !grid_bit_set(v) && v.reg[230] == 60 && v.writes.size() == n0 && !r1_reboot_due(v.rt, v.f, false, true));
}

static void s_a4_s9() {
  static World w;
  init(w, true, false, 60, 0x0001);
  w.ct_w = 4600;
  w.f.import_latest_w = 4600;  // a quiet 1.4 kW house plus the 60 A charge (about 3.2 kW)
  w.f.import_mean30_w = 4600;
  tick(w, 45);
  LegacyRaise a = r1_legacy_raise_230(w.rt, w.f, 60, 185, true);
  check("A4 S9: the slot-end release at a quiet house passes the gate while the Grid slot still runs (the whole 60 -> 185 A fits under 11 kW)", a.allowed && a.allowed_a == 185);
  static World v;
  init(v, true, false, 60, 0x0001);
  v.ct_w = 6200;
  v.f.import_latest_w = 6200;  // 3 kW of house load plus the charge
  v.f.import_mean30_w = 6200;
  tick(v, 45);
  LegacyRaise b = r1_legacy_raise_230(v.rt, v.f, 60, 185, true);
  check("A4 S9: the same release at a busy house is HELD (all or nothing: 185 A would take the import over 11 kW), 230 stays 60 A", !b.allowed && b.reason == R_RAISE_NO_HEADROOM && v.reg[230] == 60);
  v.f.import_latest_w = 4600;
  v.f.import_mean30_w = 4600;
  LegacyRaise c = r1_legacy_raise_230(v.rt, v.f, 60, 185, true);
  check("A4 S9: asked again when the house has quietened, the release is allowed (held, not failed)", c.allowed);
  v.reg[230] = 185;  // the legacy writer's verified raise
  r1_legacy_raise_done(v.rt, v.now);
  v.f.import_latest_w = 11800;
  v.f.import_mean30_w = 9500;
  tick(v, 20);
  check("A4 S9: after the released raise the 10 minute watch is on and a breach steps 230 down at once (decrease only)", watch_active(v.rt.watch, v.now) && v.reg[230] < 185 && v.reg[230] >= 120);
}

// ---------------------------------------------------------------------------------------------------------------------
// D7: the STALE rule of the Profile V2 record (contract 8.1 and FW-040: the generation rises strictly across V1 and V2, a V2 record carries the generation of the V1 Save it was built from)
// ---------------------------------------------------------------------------------------------------------------------
static void s_profile_stale() {
  R1ProfileCache c;
  c.cls = PC_VALID;
  c.p = make_profile(5);
  check("profile stale: the V2 generation equals the V1 generation: not stale, the class stays VALID", !r1_profile_stale(c, true, 5) && r1_profile_class(c) == PC_VALID);
  check("profile stale: the V1 record is newer (a Save whose sidecar commit never happened, or a V1 Save by an older firmware after a rollback): stale", r1_profile_stale(c, true, 6));
  check("profile stale: the V1 record is older than the V2 record: stale as well", r1_profile_stale(c, true, 4));
  check("profile stale: a V1 record that cannot be read gives nothing to compare: nothing is demoted", !r1_profile_stale(c, false, 0) && !r1_profile_stale(c, false, 9));
  R1ProfileCache n;
  n.cls = PC_NOT_CAPTURED;
  R1ProfileCache iv;
  iv.cls = PC_INVALIDATED;
  check("profile stale: only a VALID record can be stale (NOT_CAPTURED and INVALIDATED keep their class)", !r1_profile_stale(n, true, 3) && !r1_profile_stale(iv, true, 3) && r1_profile_class(iv) == PC_INVALIDATED);
  c.stale = r1_profile_stale(c, true, 6);
  check("profile stale: a stale record reads INVALIDATED in the facts (no START, no restore) while the cache keeps the record", r1_profile_class(c) == PC_INVALIDATED && c.cls == PC_VALID);
  UrmLive live;
  const FallbackProfileV2 p = c.p;
  live.r230 = p.reg230;
  live.r232 = p.reg232;
  live.r243 = p.reg243;
  live.r244 = p.reg244;
  live.r248 = p.reg248;
  for (size_t i = 0; i < kSlotCount; i++) {
    live.power[i] = p.reg256_261[i];
    live.target[i] = p.reg268_273[i];
    live.source[i] = p.reg274_279[i];
    live.times[i] = p.reg250_255[i];
  }
  check("profile stale: a stale record never matches the live state, even when every register is equal", !r1_profile_live_match(c, live, true));
  c.stale = false;
  check("profile stale: the same record that is not stale does match (the rule above is the only difference)", r1_profile_live_match(c, live, true));
  R1ProfileCache o;
  o.cls = PC_NOT_CAPTURED;
  check("profile stale: no V2 record while the V1 record is VALID is shown as STALE (FW-040 in words), the class stays NOT_CAPTURED", r1_profile_v1_only(o, true) && r1_profile_class(o) == PC_NOT_CAPTURED);
  o.v1_only = true;
  check("profile stale: ... and the display flag follows", r1_profile_stale_shown(o) && !r1_profile_stale_shown(n));
  check("profile stale: no V2 record and no VALID V1 record is plain NOT_CAPTURED; an INVALIDATED or CORRUPT V2 record is never 'V1 only'", !r1_profile_v1_only(o, false) && !r1_profile_v1_only(iv, true) && !r1_profile_v1_only(c, true));
  // the sidecar commit of the newest Save replaces the whole cache: the new record is not stale
  R1ProfileCache fresh;
  r1_profile_set_loaded(fresh, RL_OK, encode_profile_v2(make_profile(6)));
  check("profile stale: after the sidecar stored the newest Save (generation 6) the fresh cache is VALID and not stale", fresh.cls == PC_VALID && !fresh.stale && !r1_profile_stale(fresh, true, 6));
  // through the runtime: the class, the start check and the published text
  static World w;
  init(w, true, false, 185, 0x0000);
  w.f.profile_class = PC_INVALIDATED;
  w.f.profile_stale = true;
  tick(w, 5);
  R1Pub pub;
  r1_publish(w.rt, w.f, pub);
  check("profile stale: the published version says NONE;STALE (display only) and the profile is not VALID", r1_streq(pub.profile_version, "NONE;STALE") && !pub.fallback_valid && !pub.fallback_live_match);
  check("profile stale: a START is refused with the not-valid reason", r1_start_in(w.rt, w.f, false, 185).profile_valid == false);
  w.f.profile_stale = false;
  w.f.profile_class = PC_INVALIDATED;
  r1_publish(w.rt, w.f, pub);
  check("profile stale: an INVALIDATED profile that is not stale publishes plain NONE", r1_streq(pub.profile_version, "NONE"));
}

// -----------------------------------------------------------------------------------------------------------------------------------------------
// Release-candidate review fixes (round 1): F-01/WS-04 Free Power START sizing, F-02 durable record before R2 and R3, F-04 governor before storage, F-05 watch under the latch, F-06 reply binding,
// F-09 readiness and governor thresholds, F-10 watch escalation, F-11 owed stop paid by a verified restore, WS-01/F-08 editor and Save refusals, WS-03 lease ownership of register 230
// -----------------------------------------------------------------------------------------------------------------------------------------------
static bool readiness_has(const World &w, const char *token) {
  R1Pub p;
  r1_publish(w.rt, w.f, p);
  return std::strstr(p.recovery_readiness, token) != nullptr;
}

static void make_ready(World &w) {
  init(w, true, true, 185, 0x0001);
  tick(w, 3);
  r1_stop_grid_charging(w.rt, w.f, "OWNER_STOP");
  tick(w, 25);
  w.f.obligation_open = false;
  tick(w, 700);
}

static void s_fix_fp_start_sizing() {
  static World w;
  init(w, true, false, 185, 0x0000);
  tick(w, 45);
  check("F-01: the CT is trusted for the sizing tests", w.rt.import_trusted);
  auto safe = [&](int32_t est, uint16_t watts, uint16_t amps, int32_t latched = 0) {
    w.f.import_latest_w = est;
    w.f.import_mean30_w = est;
    w.f.ceiling_latched_w = latched;
    return r1_fp_start_safe_a(w.rt, w.f, watts, amps);
  };
  check("F-01 golden: house 9000 W, Free Power 8000 W at 150 A: REFUSED (it would add 8000 W: 9000 + 8000 + 500 > 11000; d61ffb4 accepted it)", safe(9000, 8000, 150) == 0);
  check("F-01 golden: house 2000 W, 8000 W at 150 A: 2000 + 8000 + 500 = 10500 fits, the current comes back", safe(2000, 8000, 150) == 150);
  check("F-01 golden: house 2500 W, 8000 W: 11000 exactly fits (the boundary is inclusive)", safe(2500, 8000, 150) == 150);
  check("F-01 golden: house 2501 W, 8000 W: one watt over, refused", safe(2501, 8000, 150) == 0);
  check("F-01 golden: house 9000 W, 1000 W at 19 A: the overlay adds only 1000 W (9000 + 1000 + 500 = 10500): accepted", safe(9000, 1000, 19) == 19);
  check("F-01 golden: house 10000 W, 500 W at 10 A: 10000 + 500 + 500 = 11000 fits", safe(10000, 500, 10) == 10);
  check("F-01 golden: house 10001 W, 500 W: refused", safe(10001, 500, 10) == 0);
  check("F-01 golden: the charger AC power, not the slot power, bounds the overlay when it is smaller (8000 W requested but 40 A = 2140 W: 8000 + 2140 + 500 = 10640 fits)", safe(8000, 8000, 40) == 40);
  check("F-01 golden: ... and 8400 W house with that overlay does not fit (8400 + 2140 + 500 = 11040)", safe(8400, 8000, 40) == 0);
  check("F-01 golden: a latched ceiling of 9000 W is honoured (2000 + 8000 + 500 > 9000)", safe(2000, 8000, 150, 9000) == 0);
  check("F-01 golden: a current above 185 A is clamped to 185 A (the largest the charger can use): the overlay adds min(8000, 8985)", safe(2000, 8000, 300) == 185);
  check("F-01 golden: no current, or no power, is refused", safe(1000, 8000, 0) == 0 && safe(1000, 0, 150) == 0);
  w.f.import_latest_w = 1000;
  w.f.import_mean30_w = 1000;
  w.f.ceiling_latched_w = 0;
  w.ct_on = false;
  tick(w, 55);
  check("F-01: with the import data not trusted the START is refused whatever the headroom", !w.rt.import_trusted && r1_fp_start_safe_a(w.rt, w.f, 500, 10) == 0);
  // through the START check: 0 is the refusal R_START_NO_HEADROOM, a current is no refusal
  static World v;
  init(v, true, false, 185, 0x0000);
  tick(v, 45);
  v.f.import_latest_w = 9000;
  v.f.import_mean30_w = 9000;
  StartOut s = r1_start_check(v.rt, v.f, false, r1_fp_start_safe_a(v.rt, v.f, 8000, 150), false);
  check("F-01: the Free Power START check refuses the 8 kW overlay at 9 kW house load (R_START_NO_HEADROOM)", s.reason == R_START_NO_HEADROOM);
  v.f.import_latest_w = 1500;
  v.f.import_mean30_w = 1500;
  s = r1_start_check(v.rt, v.f, false, r1_fp_start_safe_a(v.rt, v.f, 8000, 150), false);
  check("F-01: ... and accepts it at 1.5 kW", s.reason == kReasonNone);
}

static void s_fix_fp_start_inputs() {
  check("F-01 inputs: 8000 W at 51.2 V is 156 A (156.25 rounded)", r1_fp_start_amps(8000.0f, 51.2f) == 156);
  check("F-01 inputs: 500 W at 51.2 V is 10 A (9.77 rounded)", r1_fp_start_amps(500.0f, 51.2f) == 10);
  check("F-01 inputs: a tiny power is at least 1 A", r1_fp_start_amps(10.0f, 51.2f) == 1);
  check("F-01 inputs: a huge power or a tiny voltage is clamped to 185 A", r1_fp_start_amps(8000.0f, 20.0f) == 185 && r1_fp_start_amps(60000.0f, 51.2f) == 185);
  check("F-01 inputs: a voltage that is zero, negative or NaN, or a NaN power, is the worst case (185 A)", r1_fp_start_amps(8000.0f, 0.0f) == 185 && r1_fp_start_amps(8000.0f, -5.0f) == 185 && r1_fp_start_amps(8000.0f, NAN) == 185 && r1_fp_start_amps(NAN, 51.2f) == 185);
  check("F-01 inputs: the requested power is the rounded whole watts; a NaN, negative or absurd value reads 0 (refused)", r1_fp_start_w(8000.4f) == 8000 && r1_fp_start_w(8000.6f) == 8001 && r1_fp_start_w(NAN) == 0 && r1_fp_start_w(-1.0f) == 0 && r1_fp_start_w(70000.0f) == 0);
  check("WS-06: the gate's live register 230 is the LOWER of the review's reading and the overlay", r1_gate_live_a(120, 154) == 120 && r1_gate_live_a(154, 154) == 154 && r1_gate_live_a(185, 154) == 154);
  check("WS-06: a review that read nothing (0) changes nothing", r1_gate_live_a(0, 154) == 154);
}

static void s_fix_grid_loss_full() {
  // F-13 (contract 4.2): in FULL mode a GRID_LOSS episode restores AFTER the grid returns, never during the island (the islanded CT reads about 0 and the gate would allow every raise)
  static World w;
  init(w, true, true, 60, 0x0001);
  w.rt.urm.mode = MODE_FULL;
  w.f.tickable_mask = 63;
  w.f.grid_connected = false;
  tick(w, 100);
  check("F-13: the grid has been lost for 100 s: the GRID_LOSS episode ran (F4 cleared the Grid bit)", w.rt.urm.rec.reason == RR_GRID_LOSS && w.reg[274] == 0);
  check("F-13: ... but the FULL restore does not start while the grid is lost: register 230 is not raised, no Grid bit is re-ticked", w.reg[230] == 60 && w.reg[274] == 0);
  w.f.obligation_open = false;
  w.f.grid_connected = true;
  tick(w, 400);
  check("F-13: the grid is back: the FULL restore runs and verifies", w.reg[230] == 185 && w.reg[274] == 1 && w.rt.urm.rec.result == RE_APPLIED_VERIFIED);
}

static void s_fix_urm_durable_order() {
  // D5: R2 terminate-in-place must not run (and so must not retire a lease) while the recovery record is not in the store
  static World w;
  init(w, true, true, 60, 0x0001);
  w.fail_commits = 100000;
  tick(w, 3);
  r1_stop_grid_charging(w.rt, w.f, "OWNER_STOP");
  tick(w, 120);
  check("F-02 (D5): every commit fails: F4 still clears the Grid bit (R1 is never blocked by the store)", w.reg[274] == 0 && w.rt.urm.f4.state == F4_VERIFIED);
  check("F-02 (D5): ... but R2 terminate-in-place is NOT asked while the recovery record is not durable (a lease would be retired with no latch in the store)", w.terminates == 0 && !w.stored_valid);
  w.fail_commits = 0;
  tick(w, 40);
  check("F-02 (D5): the store works again: the record is committed first, then R2 runs once", w.stored_valid && w.terminates == 1);
  // D3: an R3 write must not be made while the APPLY_IN_PROGRESS record is not durable
  static World v;
  init(v, true, true, 60, 0x0001);
  v.f.tickable_mask = 63;
  tick(v, 3);
  r1_stop_grid_charging(v.rt, v.f, "OWNER_STOP");
  tick(v, 40);
  v.f.obligation_open = false;
  check("F-02 (D3): the owner's episode is held, nothing raised yet", v.rt.urm.stage == UST_HOLD && v.reg[230] == 60);
  v.fail_commits = 100000;
  uint8_t refusal = 0;
  const uint8_t r = r1_recovery_execute(v.rt, v.f, "RESTORE_PROFILE", "", "RESTORE 1", &refusal);
  check("F-02 (D3): RESTORE_PROFILE is accepted", r == EX_OK);
  const size_t writes_before = v.writes.size();
  tick(v, 200);
  check("F-02 (D3): the restore's first commit (FROM and APPLY_IN_PROGRESS) keeps failing: NOT ONE restore write is made (d61ffb4 wrote 230 and re-ticked slot 1 while the store held LATCHED_COMPLETE)",
        v.writes.size() == writes_before && v.reg[230] == 60 && v.reg[274] == 0, "writes after the restore started");
  v.fail_commits = 0;
  tick(v, 200);
  check("F-02 (D3): the store works again: the restore proceeds and verifies", v.reg[230] == 185 && v.reg[274] == 1 && v.rt.urm.rec.result == RE_APPLIED_VERIFIED);
}

static void s_fix_small_commit_priority() {
  // D7: a failing small-record commit must not starve the import governor; and it backs off
  static World w;
  init(w, false, true, 185, 0x0001);
  w.fail_small = -1;
  tick(w, 5);
  r1_set_inhibit(w.rt, w.f, "SKIP_TONIGHT", w.f.epoch + 86400);  // a hand-over from Home Assistant: its commit fails from now on
  r1_note_raise(w.rt, w.now);
  w.f.import_latest_w = 12500;
  w.f.import_mean30_w = 12500;
  tick(w, 180);
  check("F-04 (D7): a failing small commit and a 12.5 kW breach: 230 IS stepped down to the protective floor", count_writes_to(w, 230) >= 1 && w.reg[230] == 120);
  check("F-04 (D7): ... and the watch escalates: F4 cleared the Grid bit", w.reg[274] == 0 && w.rt.urm.rec.reason == RR_BREACH_AT_FLOOR);
  static World v;
  init(v, false, false, 185, 0x0000);
  v.fail_small = -1;
  tick(v, 3);
  r1_set_inhibit(v.rt, v.f, "SKIP_TONIGHT", v.f.epoch + 86400);
  tick(v, 120);
  check("F-04: a failing small commit is asked again only every 15 s (at most 9 attempts in 120 s; d61ffb4 asked on every run)", v.small_attempts >= 2 && v.small_attempts <= 9, "attempts");
  v.fail_small = 0;
  tick(v, 20);
  check("F-04: when the store works the owed record is committed", v.small_commits[SMALL_INHIBIT] >= 1);
}

static void s_fix_watch_latched() {
  // D1: the post-raise watch acts while the recovery latch is set (the URM's own restore raises)
  static World w;
  init(w, true, true, 60, 0x0001);
  w.f.tickable_mask = 63;
  tick(w, 3);
  r1_stop_grid_charging(w.rt, w.f, "OWNER_STOP");
  tick(w, 40);
  w.f.obligation_open = false;
  uint8_t refusal = 0;
  const uint8_t r = r1_recovery_execute(w.rt, w.f, "RESTORE_PROFILE", "", "RESTORE 1", &refusal);
  tick(w, 120);
  check("F-05 (D1): the restore ran: 230 raised, slot 1 re-ticked, the episode is held (latched) with the watch ON", r == EX_OK && w.reg[230] == 185 && w.reg[274] == 1 && urm_latch(w.rt.urm) && watch_active(w.rt.watch, w.now));
  R1Pub p;
  r1_publish(w.rt, w.f, p);
  check("F-05: FW-055 is published ON while the watch is active under the latch", p.post_raise_watch);
  const uint32_t runs = w.rt.urm.f4.runs;
  w.f.import_latest_w = 12500;
  w.f.import_mean30_w = 12500;
  tick(w, 60);
  check("F-05 (D1): a 12.5 kW breach for 60 s under the latch is answered: F4 runs again and clears the re-ticked Grid bit (d61ffb4: no step-down, no F4)", w.reg[274] == 0 && w.rt.urm.f4.runs > runs && urm_latch(w.rt.urm));
  check("F-05: the episode returns to its held state (HOLD), the latch stays", w.rt.urm.stage == UST_HOLD && w.rt.urm.rec.state != RS_CLEAR);
}

static void s_fix_watch_escalation() {
  // D6: 230 writes that do not take effect: the watch escalates to F4 when the step-down attempts are spent
  static World w;
  init(w, false, true, 185, 0x0001);
  w.stuck_reg = 230;
  tick(w, 5);
  r1_note_raise(w.rt, w.now);
  w.f.import_latest_w = 12500;
  w.f.import_mean30_w = 12500;
  tick(w, 180);
  check("F-10 (D6): the inverter ignores the 230 writes: the step-down is tried a bounded number of times", count_writes_to(w, 230) >= 1 && count_writes_to(w, 230) <= kStepDownTries);
  check("F-10 (D6): ... and the watch then calls F4 (BREACH_AT_FLOOR) although 230 never read the floor", w.reg[274] == 0 && w.rt.urm.rec.reason == RR_BREACH_AT_FLOOR);
}

static void s_fix_watch_busy_bus() {
  // F-10: the bus never frees (another writer's flag stays set): no step-down can be made, so no attempt is spent; a breach that lasts 90 s still calls F4 (it does not need a free bus)
  static World w;
  init(w, false, true, 185, 0x0001);
  w.f.bus_free = false;
  tick(w, 5);
  r1_note_raise(w.rt, w.now);
  w.f.import_latest_w = 12500;
  w.f.import_mean30_w = 12500;
  tick(w, 80);
  check("F-10: 80 s of breach on a busy bus: nothing was written yet (no step-down is possible, no F4 before the bound)", count_writes_to(w, 230) == 0 && w.reg[274] == 1 && !urm_latch(w.rt.urm));
  tick(w, 30);
  check("F-10: after 90 s of breach F4 runs (BREACH_AT_FLOOR) although no step-down could ever be made", w.reg[274] == 0 && w.rt.urm.rec.reason == RR_BREACH_AT_FLOOR);
}

static void s_fix_lease_owns_230() {
  // WS-03: an ACTIVE Gentle lease governs register 230 itself: R1 does not write it on a watch breach; the breach that lasts calls F4
  static World g;
  init(g, false, true, 150, 0x0001);
  g.f.gentle_active = true;
  tick(g, 5);
  r1_note_raise(g.rt, g.now);
  g.f.import_latest_w = 12500;
  g.f.import_mean30_w = 12500;
  tick(g, 60);
  check("WS-03: a watch breach under an ACTIVE Gentle lease: R1 writes NOTHING to register 230 (the lease's own governor owns it and keeps its evidence)", count_writes_to(g, 230) == 0 && g.reg[230] == 150 && !urm_latch(g.rt.urm));
  tick(g, 50);
  check("WS-03: the breach lasted kWatchYieldBreachS: F4 (BREACH_AT_FLOOR) ends the lease cleanly instead", g.reg[274] == 0 && g.rt.urm.rec.reason == RR_BREACH_AT_FLOOR && count_writes_to(g, 230) == 0);
  // an ACTIVE Gentle lease whose engine decides NOTHING (an operator lockout, an unreadable lease record) does not govern register 230: R1's own step-down keeps the import governor alive there
  static World k;
  init(k, false, true, 150, 0x0001);
  k.f.gentle_active = true;
  k.f.gentle_locked = true;
  tick(k, 5);
  r1_note_raise(k.rt, k.now);
  k.f.import_latest_w = 12500;
  k.f.import_mean30_w = 12500;
  tick(k, 15);
  check("WS-03: a Gentle lease in an operator lockout does not govern register 230: R1 steps it down to the floor", k.reg[230] == 120 && count_writes_to(k, 230) == 1);
  // a Free Power lease has no governor of its own: it ends restrictive-first, at once, never a floored 230 behind its restore
  static World f;
  init(f, false, true, 150, 0x0001);
  f.f.feature_mask = kFeatureFreePower;
  tick(f, 5);
  r1_note_raise(f.rt, f.now);
  f.f.import_latest_w = 12500;
  f.f.import_mean30_w = 12500;
  tick(f, 12);
  check("WS-03: a watch breach under a Free Power lease: F4 at once, register 230 is never written (the restore of the lease keeps its evidence)", f.reg[274] == 0 && count_writes_to(f, 230) == 0 && f.rt.urm.rec.reason == RR_BREACH_AT_FLOOR);
  // a lease that does not own 230 (Dump) gets no step-down from the protection response (a floored 230 would have no owner)
  static World d;
  init(d, false, true, 185, 0x0001);
  d.f.feature_mask = kFeatureDump;
  tick(d, 30);
  d.ct_on = false;
  tick(d, 62);
  check("WS-03: CT silence under a Dump lease: raises are blocked but register 230 is not written (a Dump lease never owns it)", count_writes_to(d, 230) == 0 && d.reg[230] == 185);
  // the protection response under a Gentle lease: the step-down is written, then the data comes back before the grace ran out: the lease is ended the clean way at once
  static World p;
  init(p, false, true, 150, 0x0001);
  tick(p, 30);
  p.ct_on = false;
  tick(p, 62);
  check("WS-03: CT silence 62 s under a Gentle lease: 230 stepped down to the floor and no F4 yet (the grace is kept)", p.reg[230] == 120 && p.reg[274] == 1 && !urm_latch(p.rt.urm));
  p.ct_on = true;
  tick(p, 12);
  check("WS-03: the data returns inside the grace: the lease is ended (F4, PROTECTION_DATA_UNTRUSTED) instead of continuing behind a floored register 230", p.reg[274] == 0 && p.rt.urm.rec.reason == RR_PROTECTION_DATA_UNTRUSTED && urm_latch(p.rt.urm));
  // the data comes back BEFORE the step-down was made: R1 never touched register 230, the lease is not ended (nothing diverged)
  static World r;
  init(r, false, true, 150, 0x0001);
  tick(r, 30);
  r.ct_on = false;
  tick(r, 46);
  check("WS-03: CT silence 46 s under a Gentle lease: the protection response has started but register 230 is not written yet", r.rt.prot.onset && count_writes_to(r, 230) == 0);
  r.ct_on = true;
  tick(r, 6);
  check("WS-03: the data returns before the step-down was written: no write to 230, the lease is NOT ended (nothing diverged)", count_writes_to(r, 230) == 0 && r.reg[230] == 150 && !urm_latch(r.rt.urm) && r.reg[274] == 1);
  // no lease at all (a URM raise or a baseline re-tick): the step-down is unchanged
  static World n;
  init(n, false, false, 185, 0x0000);
  tick(n, 5);
  r1_note_raise(n.rt, n.now);
  n.f.import_latest_w = 12500;
  n.f.import_mean30_w = 12500;
  tick(n, 15);
  check("WS-03: with no lease at all the post-raise watch steps 230 down as before", n.reg[230] == 120);
}

static void s_fix_owed_stop_paid() {
  // D2: a planned stop owed before an emergency is paid by the owner's verified RESTORE_PROFILE: REACTIVATE becomes available
  static World w;
  init(w, true, true, 185, 0x0001);
  w.f.slot_end_epoch = w.f.epoch + 600;
  w.f.tickable_mask = 63;
  tick(w, 3);
  r1_planned_stop(w.rt, w.f, F4R_TARGET_REACHED);
  tick(w, 15);
  check("F-11 (D2): a planned stop is owed for slot 1", r1_planned_owed(w.rt) && w.reg[274] == 0);
  r1_stop_grid_charging(w.rt, w.f, "OWNER_STOP");
  tick(w, 40);
  w.f.obligation_open = false;
  check("F-11: the emergency episode is held, the planned stop is still owed (the restore has not verified anything yet)", w.rt.urm.stage == UST_HOLD && r1_planned_owed(w.rt));
  uint8_t refusal = 0;
  const uint8_t r = r1_recovery_execute(w.rt, w.f, "RESTORE_PROFILE", "", "RESTORE 1", &refusal);
  tick(w, 120);
  check("F-11 (D2): RESTORE_PROFILE verified the whole profile (slot 1 re-ticked)", r == EX_OK && w.reg[274] == 1 && w.rt.urm.rec.result == RE_APPLIED_VERIFIED);
  check("F-11 (D2): the owed planned stop is retired by the verified restore (and committed)", !r1_planned_owed(w.rt) && !w.rt.planned_commit_owed);
  tick(w, 700);
  check("F-11 (D2): OBLIGATION_OPEN is gone from the readiness", !readiness_has(w, "OBLIGATION_OPEN"));
  check("F-11 (D2): REACTIVATE is accepted after the supervised minutes", r1_recovery_execute(w.rt, w.f, "REACTIVATE", "", "REACTIVATE 1", &refusal) == EX_OK && !urm_latch(w.rt.urm), "readiness");
}

static void s_fix_editor_and_save_blocked() {
  static World w;
  init(w, true, false, 185, 0x0000);
  tick(w, 5);
  check("WS-01: nothing is open: the TOU editor, the register 244 harness and the profile Save are not refused by R1", !r1_editor_blocked(w.rt, w.f) && !r1_save_blocked(w.rt, w.f));
  static World q;
  init(q, true, false, 185, 0x0001);
  tick(q, 3);
  r1_planned_stop(q.rt, q.f, F4R_TARGET_REACHED);
  check("WS-01: a planned F4 that is pending (no latch, no record yet) refuses the editor and the Save", f4_pending(q.rt.urm.f4) && !urm_latch(q.rt.urm) && r1_editor_blocked(q.rt, q.f) && r1_save_blocked(q.rt, q.f));
  w.f.obligation_open = true;
  check("F-08: an open lease refuses the profile Save (a Save would store the lease's value), the editor's own terms refuse the leases they know", !r1_editor_blocked(w.rt, w.f) && r1_save_blocked(w.rt, w.f));
  w.f.obligation_open = false;
  r1_stop_grid_charging(w.rt, w.f, "OWNER_STOP");
  check("WS-01: F4 pending and the recovery latch (the owner's stop) refuse the editor and the Save at once", r1_editor_blocked(w.rt, w.f) && r1_save_blocked(w.rt, w.f));
  tick(w, 40);
  check("WS-01: a held episode (VERIFIED F4, latch on) still refuses both", w.rt.urm.stage == UST_HOLD && r1_editor_blocked(w.rt, w.f) && r1_save_blocked(w.rt, w.f));
  uint8_t refusal = 0;
  w.f.arm_on = true;
  r1_recovery_execute(w.rt, w.f, "ACCEPT", "", "ACCEPT 1", &refusal);
  check("WS-01: the latch cleared by the owner: no refusal remains", !urm_latch(w.rt.urm) && !r1_editor_blocked(w.rt, w.f) && !r1_save_blocked(w.rt, w.f));
  static World p;
  init(p, true, false, 185, 0x0001);
  p.f.slot_end_epoch = p.f.epoch + 600;
  tick(p, 3);
  r1_planned_stop(p.rt, p.f, F4R_TARGET_REACHED);
  tick(p, 15);
  check("F-08 / RN-03: an owed planned stop refuses the editor and the Save (a Save would store the stopped source word and the owed re-tick would be retired as 'no longer backed')", r1_planned_owed(p.rt) && r1_editor_blocked(p.rt, p.f) && r1_save_blocked(p.rt, p.f));
  static World s;
  init(s, false, false, 185, 0x0000);
  tick(s, 3);
  s.rt.urm.durable_lost = true;
  check("WS-01: an unreadable store (DURABLE_LOST) is a latch for the editor too", r1_editor_blocked(s.rt, s.f));
}

static void s_fix_readiness_tokens() {
  static World w;
  make_ready(w);
  check("F-09: the base state is READY (positive control for the negative cases below)", readiness_has(w, "READY"));
  make_ready(w);
  w.ct_on = false;
  tick(w, 25);
  check("F-09: a CT that is not fresh (AGING, still trusted for protection) reads CT_NOT_FRESH and nothing else", readiness_has(w, "CT_NOT_FRESH") && !readiness_has(w, "PROTECTION_UNTRUSTED") && !readiness_has(w, "READY"));
  make_ready(w);
  w.f.grid_connected = false;
  tick(w, 3);
  check("F-09: a disconnected grid reads GRID_DISCONNECTED", readiness_has(w, "GRID_DISCONNECTED") && !readiness_has(w, "READY"));
  make_ready(w);
  w.f.grid_known = false;
  tick(w, 3);
  check("F-09: an unknown grid state reads GRID_DISCONNECTED too (fail closed)", readiness_has(w, "GRID_DISCONNECTED"));
  make_ready(w);
  w.f.profile.generation = 2;
  tick(w, 2);
  check("F-09: a profile saved after the episode began (another generation) reads PROFILE_GENERATION_CHANGED", readiness_has(w, "PROFILE_GENERATION_CHANGED") && !readiness_has(w, "READY"));
  make_ready(w);
  urm_note_unexplained(w.rt.urm);
  tick(w, 2);
  check("F-09: a foreign change counted after the episode began reads UNEXPLAINED_CHANGE", readiness_has(w, "UNEXPLAINED_CHANGE") && !readiness_has(w, "READY"));
  make_ready(w);
  w.f.clock_trusted = false;
  tick(w, 2);
  check("F-09: an untrusted clock reads CLOCK_NOT_TRUSTED", readiness_has(w, "CLOCK_NOT_TRUSTED"));
  make_ready(w);
  w.f.telemetry_online = false;
  tick(w, 2);
  check("F-09: telemetry offline reads PROTECTION_UNTRUSTED", readiness_has(w, "PROTECTION_UNTRUSTED"));
  make_ready(w);
  w.f.obligation_open = true;
  tick(w, 2);
  check("F-09: an open lease reads OBLIGATION_OPEN", readiness_has(w, "OBLIGATION_OPEN"));
  make_ready(w);
  w.f.profile_live_match = false;
  tick(w, 2);
  check("F-09: a live state that does not match the profile (the result is not verified) reads RESULT_NOT_VERIFIED", readiness_has(w, "RESULT_NOT_VERIFIED"));
  make_ready(w);
  w.f.profile_class = PC_NOT_CAPTURED;
  tick(w, 2);
  check("F-09: no valid profile reads PROFILE_NOT_VALID", readiness_has(w, "PROFILE_NOT_VALID"));
  make_ready(w);
  w.ha_on = false;
  tick(w, 100);
  check("F-09: Home Assistant silent for 100 s reads SUPERVISION_NOT_STABLE", readiness_has(w, "SUPERVISION_NOT_STABLE"));
}

static void s_fix_governor_thresholds() {
  R1Facts f;
  f.import_mean30_w = 11000;
  f.import_latest_w = 11000;
  check("F-09: the 30 s mean exactly at the 11,000 W ceiling is not a breach", !r1_breach(f));
  f.import_mean30_w = 11001;
  check("F-09: the mean 1 W above the ceiling is a breach", r1_breach(f));
  f.import_mean30_w = 11200;
  f.import_latest_w = 5000;
  check("F-09: the mean 200 W above the ceiling is a breach (the margin applies to the latest sample only)", r1_breach(f));
  f.import_mean30_w = 5000;
  f.import_latest_w = 11500;
  check("F-09: the latest sample exactly the margin (500 W) above the ceiling is not a breach", !r1_breach(f));
  f.import_latest_w = 11501;
  check("F-09: the latest sample 501 W above the ceiling is a breach", r1_breach(f));
  f.ceiling_latched_w = 9000;
  f.import_mean30_w = 9000;
  f.import_latest_w = 9000;
  check("F-09: a ceiling latched at 9000 W: the mean at 9000 W is not a breach", !r1_breach(f));
  f.import_mean30_w = 9001;
  check("F-09: ... 9001 W is", r1_breach(f));
  f.import_mean30_w = 5000;
  f.import_latest_w = 9500;
  check("F-09: ... the latest sample at 9500 W is not", !r1_breach(f));
  f.import_latest_w = 9501;
  check("F-09: ... 9501 W is", r1_breach(f));
  f.ceiling_latched_w = 15000;
  f.import_mean30_w = 11001;
  f.import_latest_w = 0;
  check("F-09: a latched value above 11,000 W never raises the ceiling (11,000 W stays the cap)", r1_breach(f));
}

static void s_fix_start_ct_and_window() {
  static World w;
  init(w, true, false, 185, 0x0000);
  tick(w, 45);
  StartOut s = r1_start_check(w.rt, w.f, false, 185);
  check("F-09: a START with a fresh CT is not refused for the CT", s.reason == kReasonNone);
  w.ct_on = false;
  tick(w, 25);
  s = r1_start_check(w.rt, w.f, false, 185);
  check("F-09: a CT that is not fresh (silent 25 s) refuses the START (R_START_CT_UNTRUSTED), although the import data is still trusted for protection", w.rt.import_trusted && s.reason == R_START_CT_UNTRUSTED);
  // the 30 s window of the unexplained-change detector: a change within 30 s of an ECCO write is the write's own; later it is foreign
  static World v;
  init(v, false, false, 185, 0x0000);
  v.f.unexplained_enabled = true;
  r1_observe_poll(v.rt, v.f, live_of(v), 1, true);
  r1_note_write(v.rt, v.now);
  r1_observe_poll(v.rt, v.f, live_of(v), 2, true);  // consumes the write report; nothing changed
  tick(v, 10);
  v.reg[250] = 130;
  r1_observe_poll(v.rt, v.f, live_of(v), 3, true);
  check("F-09: a change 10 s after an ECCO write (seen by a later poll) is explained by the 30 s window", v.rt.urm.rec.unexplained_changes == 0);
  tick(v, 40);
  v.reg[251] = 230;
  r1_observe_poll(v.rt, v.f, live_of(v), 4, true);
  check("F-09: a change 50 s after the last ECCO write is foreign: the 30 s window is a window", v.rt.urm.rec.unexplained_changes == 1);
}

static void s_fix_reply_binding() {
  R1IoWait w;
  uint16_t buf[64];
  std::memset(buf, 0, sizeof(buf));
  uint16_t big[53];
  for (int i = 0; i < 53; i++) big[i] = (uint16_t) (1000 + i);
  uint16_t six[6] = {1, 0, 0, 1, 0, 0};
  // D: a 241x53 read times out; its reply lands while F4 waits for 274x6
  r1_wait_issue(w, IO_READ, 241, 53, 1000);
  check("F-06: an operation is awaited", w.await && !w.done);
  check("F-06: the pump gives up (no terminal in time): the verdict is a failure and the operation is no longer awaited", !r1_wait_finish(w) && !w.await);
  r1_wait_issue(w, IO_READ, 274, 6, 4000);
  r1_wait_terminal(w, IO_READ, 241, 53, true, big, 53, buf, 64);
  check("F-06: the stale 241x53 reply arrives while 274x6 is awaited: IGNORED (the shape differs), the result buffer is untouched, nothing is done", !w.done && buf[0] == 0 && w.ignored == 1);
  r1_wait_terminal(w, IO_READ, 274, 6, true, six, 6, buf, 64);
  check("F-06: the awaited reply is accepted: exactly its six words are in the buffer", w.done && w.ok && w.rx == 6 && buf[0] == 1 && buf[3] == 1 && buf[6] == 0);
  check("F-06: the pump's finish reports success once", r1_wait_finish(w));
  // the same shape twice: a late terminal of the first request must not complete the second
  std::memset(buf, 0, sizeof(buf));
  R1IoWait x;
  uint16_t old6[6] = {7, 7, 7, 7, 7, 7};
  r1_wait_issue(x, IO_READ, 274, 6, 10000);
  r1_wait_finish(x);  // timed out
  r1_wait_issue(x, IO_READ, 274, 6, 14000);
  r1_wait_terminal(x, IO_READ, 274, 6, true, old6, 6, buf, 64);
  check("F-06: the LATE terminal of the first 274x6 read arrives while the second 274x6 read is awaited: ignored (an earlier request of the class was still outstanding)", !x.done && buf[0] == 0 && x.ignored == 1);
  r1_wait_terminal(x, IO_READ, 274, 6, true, six, 6, buf, 64);
  check("F-06: the second request's own terminal is then accepted", x.done && x.ok && buf[0] == 1 && buf[1] == 0);
  // exact value count
  R1IoWait y;
  uint16_t five[5] = {1, 0, 0, 0, 0};
  uint16_t seven[7] = {1, 0, 0, 0, 0, 0, 0};
  std::memset(buf, 0, sizeof(buf));
  r1_wait_issue(y, IO_READ, 274, 6, 20000);
  r1_wait_terminal(y, IO_READ, 274, 6, true, five, 5, buf, 64);
  check("F-06: a reply with 5 words for a 6-word read is a failure (never padded)", y.done && !y.ok && buf[0] == 0);
  r1_wait_finish(y);
  r1_wait_issue(y, IO_READ, 274, 6, 30000);
  r1_wait_terminal(y, IO_READ, 274, 6, true, seven, 7, buf, 64);
  check("F-06: a reply with 7 words for a 6-word read is a failure too", y.done && !y.ok && buf[0] == 0);
  // an error terminal of the awaited operation finishes it as a failure; a write is bound by its register
  R1IoWait z;
  r1_wait_issue(z, IO_WRITE, 275, 1, 40000);  // an earlier write to ANOTHER register whose terminal is still to come
  r1_wait_finish(z);
  r1_wait_issue(z, IO_WRITE, 274, 1, 43000);
  r1_wait_terminal(z, IO_WRITE, 275, 1, true, nullptr, 0, buf, 64);
  check("F-06: the late terminal of the earlier write to ANOTHER register is ignored", !z.done && z.ignored == 1);
  r1_wait_terminal(z, IO_WRITE, 274, 1, true, nullptr, 0, buf, 64);
  check("F-06: the awaited write's own terminal completes it", z.done && z.ok && r1_wait_finish(z));
  R1IoWait z2;
  r1_wait_issue(z2, IO_WRITE, 274, 1, 46000);
  r1_wait_finish(z2);
  r1_wait_issue(z2, IO_WRITE, 274, 1, 49000);
  r1_wait_terminal(z2, IO_WRITE, 274, 1, true, nullptr, 0, buf, 64);
  check("F-06: with two writes to the same register outstanding the first terminal is the earlier request's", !z2.done);
  r1_wait_terminal(z2, IO_WRITE, 274, 1, true, nullptr, 0, buf, 64);
  check("F-06: the last terminal completes the awaited write", z2.done && z2.ok && r1_wait_finish(z2));
  R1IoWait e;
  r1_wait_issue(e, IO_READ, 230, 1, 50000);
  r1_wait_terminal(e, IO_READ, 230, 1, false, nullptr, 0, buf, 64);
  check("F-06: an error or no-response terminal of the awaited read is a failure verdict", e.done && !e.ok && !r1_wait_finish(e));
  // a terminal that arrives after the pump stopped waiting (or after the awaited terminal was taken) is never used
  R1IoWait q;
  std::memset(buf, 0, sizeof(buf));
  r1_wait_issue(q, IO_READ, 274, 6, 70000);
  r1_wait_finish(q);  // the pump gave up
  r1_wait_terminal(q, IO_READ, 274, 6, true, six, 6, buf, 64);
  check("F-06: a terminal that arrives after the pump stopped waiting is ignored and does not touch the buffer", !q.done && buf[0] == 0 && q.ignored == 1);
  r1_wait_issue(q, IO_READ, 274, 6, 80000);
  r1_wait_terminal(q, IO_READ, 274, 6, true, six, 6, buf, 64);
  std::memset(buf, 0, sizeof(buf));
  r1_wait_terminal(q, IO_READ, 274, 6, true, six, 6, buf, 64);
  check("F-06: a second terminal after the awaited one was taken is ignored too", q.done && buf[0] == 0 && q.ignored == 2);
  q.pend_rd = 1;  // even when the request counter would allow it (defence in depth: the verdict of an operation is never replaced)
  r1_wait_terminal(q, IO_READ, 274, 6, true, old6, 6, buf, 64);
  check("F-06: a terminal that finds the operation already done never replaces its verdict or its buffer", q.done && q.ok && buf[0] == 0 && q.ignored == 3);
  // a terminal that never came does not blind the binding for ever
  R1IoWait h;
  r1_wait_issue(h, IO_READ, 274, 6, 60000);
  r1_wait_finish(h);
  r1_wait_issue(h, IO_READ, 274, 6, 60000 + kWaitStaleMs + 1000);
  r1_wait_terminal(h, IO_READ, 274, 6, true, six, 6, buf, 64);
  check("F-06: an outstanding request whose terminal never came is forgotten after kWaitStaleMs: the next operation binds again", h.done && h.ok);
  // the runtime refuses a read result that does not carry exactly the registers asked for
  static World w2;
  init(w2, true, true, 60, 0x0001);
  tick(w2, 3);
  r1_stop_grid_charging(w2.rt, w2.f, "OWNER_STOP");
  w2.f.now_ms = w2.now;
  r1_tick(w2.rt, w2.f);
  R1Io io = r1_next_io(w2.rt, w2.f);
  if (io.kind == IO_COMMIT_RECORD) {
    w2.stored = w2.rt.urm.rec;
    w2.stored_valid = true;
    r1_io_result(w2.rt, w2.f, true, nullptr, 0);
    io = r1_next_io(w2.rt, w2.f);
  }
  check("F-06: the first bus operation of F4 is the read of 274..279", io.kind == IO_READ && io.reg == 274 && io.count == 6);
  uint16_t seven_words[7] = {1, 0, 0, 0, 0, 0, 0};
  r1_io_result(w2.rt, w2.f, true, seven_words, 7);
  check("F-06: the runtime takes a 7-word result for a 6-word read as a failed read (F4 counts a failed attempt, never decodes it)", w2.rt.urm.f4.attempts >= 1 && w2.rt.urm.f4.write_index == 0 && w2.rt.urm.f4.phase != F4P_IDLE);
}

// -----------------------------------------------------------------------------------------------------------------------------------------------
// Release-candidate review fixes (round 2, FW2): owner direction 5 (the Free Power START reduces the power to the import headroom), owner direction 6 / WS-02 (the TOU editor is not an unguarded route
// to grid charging) and HA-05, the firmware half (the Gentle START counts the native charge that already runs)
// -----------------------------------------------------------------------------------------------------------------------------------------------
static void set_est(World &w, int32_t est) {
  w.f.import_latest_w = est;
  w.f.import_mean30_w = est;
}

static void s_fw2_fp_reduce() {
  static World w;
  init(w, true, false, 185, 0x0000);
  tick(w, 45);
  check("FW2 (a): the CT is trusted for the reduction tests", w.rt.import_trusted && w.rt.ct_fresh);
  set_est(w, 2000);
  FpStartPlan p = r1_fp_start_plan(w.rt, w.f, 8000.0f, 51.2f);
  check("FW2 (a) golden: house 2000 W, 8000 W asked: it fits as asked (2000 + 8000 + 500 = 10500): NOT reduced, 156 A", p.watts == 8000 && p.amps == 156 && !p.reduced && p.requested_w == 8000);
  set_est(w, 2500);
  p = r1_fp_start_plan(w.rt, w.f, 8000.0f, 51.2f);
  check("FW2 (a) golden: house 2500 W: 11000 exactly fits, not reduced (the boundary is inclusive)", p.watts == 8000 && !p.reduced);
  set_est(w, 2501);
  p = r1_fp_start_plan(w.rt, w.f, 8000.0f, 51.2f);
  check("FW2 (a) golden: house 2501 W: one watt over, the START runs at 7900 W (the largest whole 100 W below 8000 that fits), 154 A, reduced (on a0a55b7 this was a refusal)", p.watts == 7900 && p.amps == 154 && p.reduced && p.requested_w == 8000);
  set_est(w, 9000);
  p = r1_fp_start_plan(w.rt, w.f, 8000.0f, 51.2f);
  check("FW2 (a) golden: house 9000 W: 1500 W of room: reduced to 1500 W, 29 A (9000 + 1500 + 500 = 11000)", p.watts == 1500 && p.amps == 29 && p.reduced);
  set_est(w, 9500);
  p = r1_fp_start_plan(w.rt, w.f, 8000.0f, 51.2f);
  check("FW2 (a) golden: house 9500 W: exactly the 1000 W floor fits: reduced to 1000 W, 20 A (inclusive)", p.watts == 1000 && p.amps == 20 && p.reduced);
  set_est(w, 9501);
  p = r1_fp_start_plan(w.rt, w.f, 8000.0f, 51.2f);
  check("FW2 (a) golden: house 9501 W: 999 W of room is below the floor: refused (0 W, 0 A), never a smaller session", p.watts == 0 && p.amps == 0 && !p.reduced);
  set_est(w, 10000);
  p = r1_fp_start_plan(w.rt, w.f, 8000.0f, 51.2f);
  check("FW2 (a) golden: house 10000 W: refused", p.watts == 0 && p.amps == 0);
  set_est(w, 10000);
  p = r1_fp_start_plan(w.rt, w.f, 800.0f, 51.2f);
  check("FW2 (a) golden: 800 W asked (below the floor) with 10000 W of house load does not fit and is NOT reduced (there is nothing below the floor): refused", p.watts == 0 && !p.reduced);
  set_est(w, 5000);
  p = r1_fp_start_plan(w.rt, w.f, 800.0f, 51.2f);
  check("FW2 (a) golden: 800 W asked and it fits: granted as asked, not reduced (the floor limits a REDUCTION, never a request)", p.watts == 800 && !p.reduced);
  set_est(w, 2501);
  p = r1_fp_start_plan(w.rt, w.f, 8050.0f, 51.2f);
  check("FW2 (a) golden: 8050 W asked at 2501 W: 8000 does not fit either (11001), so 7900 W (never above the request, whole 100 W steps)", p.watts == 7900 && p.reduced && p.requested_w == 8050);
  set_est(w, 2000);
  w.f.ceiling_latched_w = 9000;
  p = r1_fp_start_plan(w.rt, w.f, 8000.0f, 51.2f);
  check("FW2 (a) golden: a latched ceiling of 9000 W is honoured by the reduction (2000 + 6500 + 500 = 9000): 6500 W, 127 A", p.watts == 6500 && p.amps == 127 && p.reduced);
  w.f.ceiling_latched_w = 20000;
  set_est(w, 6000);
  p = r1_fp_start_plan(w.rt, w.f, 8000.0f, 51.2f);
  check("FW2 (a) golden: a latched ceiling above 11000 W is the 11000 W ceiling (never raised): 6000 + 4500 + 500 = 11000 -> 4500 W", p.watts == 4500 && p.reduced);
  w.f.ceiling_latched_w = 0;
  set_est(w, 2501);
  p = r1_fp_start_plan(w.rt, w.f, 8000.0f, 0.0f);
  check("FW2 (a) golden: an unusable battery voltage is the worst case (185 A) and the slot power bounds the overlay: 7900 W", p.watts == 7900 && p.amps == 185);
  check("FW2 (a) golden: NaN, negative and absurd requests grant nothing", r1_fp_start_plan(w.rt, w.f, NAN, 51.2f).watts == 0 && r1_fp_start_plan(w.rt, w.f, -5.0f, 51.2f).watts == 0 && r1_fp_start_plan(w.rt, w.f, 70000.0f, 51.2f).watts == 0);
  // the property over the whole range: never above the request or the 100 W-rounded request, always inside the ceiling and the margin, maximal, never below the floor when reduced
  int bad_cap = 0, bad_max = 0, bad_floor = 0, bad_req = 0, n_red = 0, n_ref = 0, n_ok = 0;
  const float reqs[] = {500.0f, 1000.0f, 1050.0f, 1700.0f, 3000.0f, 5555.0f, 8000.0f};
  for (int32_t est = -2000; est <= 12000; est += 37) {
    set_est(w, est);
    for (float rq : reqs) {
      p = r1_fp_start_plan(w.rt, w.f, rq, 51.2f);
      const int32_t room = 11000 - 500 - est;
      if (p.watts != 0) {
        if (p.watts > p.requested_w) bad_req++;
        if (est + imin32((int32_t) p.watts, charger_ac_w(p.amps)) + 500 > 11000) bad_cap++;
        if (p.reduced) {
          n_red++;
          if (p.watts < kFpReduceFloorW) bad_floor++;
          const uint16_t up = (uint16_t) (p.watts + kFpReduceStepW);
          if (up < p.requested_w && est + imin32((int32_t) up, charger_ac_w(r1_fp_start_amps((float) up, 51.2f))) + 500 <= 11000) bad_max++;  // a larger 100 W step would have fitted
        } else {
          n_ok++;
          if (p.watts != p.requested_w) bad_req++;
        }
      } else {
        n_ref++;
        if (room >= (int32_t) p.requested_w && p.requested_w != 0) bad_max++;  // refused although the request itself fit
      }
    }
  }
  check("FW2 (a) property: a granted power is never above the request, and est + the overlay + 500 W never exceeds 11000 W", bad_req == 0 && bad_cap == 0);
  check("FW2 (a) property: a reduction is the LARGEST whole 100 W step that fits, never below the floor, and nothing is refused that fits", bad_max == 0 && bad_floor == 0);
  check("FW2 (a) property: the sweep exercised every outcome (as asked, reduced, refused)", n_red > 20 && n_ref > 20 && n_ok > 20);
  // through the START check: a reduction is an accepted START with the granted power kept in the runtime and logged
  static World v;
  init(v, true, false, 185, 0x0000);
  tick(v, 45);
  set_est(v, 9000);
  StartOut s = r1_fp_start_check(v.rt, v.f, 8000.0f, 51.2f);
  check("FW2 (a): at 9 kW house load the Free Power START is ACCEPTED (it was refused on a0a55b7) with 1500 W granted", s.reason == kReasonNone && v.rt.fp_granted_w == 1500 && v.rt.fp_requested_w == 8000 && v.rt.c_start_inhibits == 0);
  check("FW2 (a): the reduction is logged once, with both powers, in the event line", std::strstr(v.rt.last_event, "FREE_POWER_REDUCED") != nullptr && std::strstr(v.rt.last_event, "1500") != nullptr && std::strstr(v.rt.last_event, "8000") != nullptr);
  set_est(v, 1000);
  s = r1_fp_start_check(v.rt, v.f, 8000.0f, 51.2f);
  check("FW2 (a): a START that fits as asked is granted as asked (no reduction)", s.reason == kReasonNone && v.rt.fp_granted_w == 8000 && v.rt.fp_requested_w == 8000);
  set_est(v, 9600);
  const uint32_t before = v.rt.c_start_inhibits;
  s = r1_fp_start_check(v.rt, v.f, 8000.0f, 51.2f);
  check("FW2 (a): below the floor the START is refused with the plain reason R_START_NO_HEADROOM, counted, and nothing is granted", s.reason == R_START_NO_HEADROOM && v.rt.fp_granted_w == 0 && v.rt.c_start_inhibits == before + 1);
  set_est(v, 9000);
  v.f.profile_live_match = false;
  s = r1_fp_start_check(v.rt, v.f, 8000.0f, 51.2f);
  check("FW2 (a): the live profile match is NOT needed by this START (OP-11): a mismatch is shown, not a refusal", s.reason == kReasonNone && v.rt.fp_granted_w == 1500);
  v.f.profile_live_match = true;
  r1_set_inhibit(v.rt, v.f, "SKIP_TONIGHT", v.f.epoch + 3600);
  s = r1_fp_start_check(v.rt, v.f, 8000.0f, 51.2f);
  check("FW2 (a): Skip tonight still refuses a reducible START and grants nothing, and no reduction is logged for a START that did not happen", s.reason == R_START_SKIP_TONIGHT && v.rt.fp_granted_w == 0 && std::strstr(v.rt.last_event, "FREE_POWER_REDUCED") == nullptr);
  r1_set_inhibit(v.rt, v.f, "SKIP_TONIGHT", 0);
  r1_stop_grid_charging(v.rt, v.f, "OWNER_STOP");
  s = r1_fp_start_check(v.rt, v.f, 8000.0f, 51.2f);
  check("FW2 (a): the recovery latch still refuses a reducible START and grants nothing", s.reason == R_START_RECOVERY_REQUIRED && v.rt.fp_granted_w == 0);
  static World u;
  init(u, true, false, 185, 0x0000);
  tick(u, 45);
  set_est(u, 9000);
  u.ct_on = false;
  tick(u, 55);
  s = r1_fp_start_check(u.rt, u.f, 8000.0f, 51.2f);
  check("FW2 (a): with the CT not trusted nothing is granted, however much room the stale estimate shows (the same data rule as F-01)", s.reason != kReasonNone && u.rt.fp_granted_w == 0 && r1_fp_start_plan(u.rt, u.f, 8000.0f, 51.2f).watts == 0);
}

static void s_fw2_gentle_start() {
  static World w;
  init(w, true, false, 185, 0x0001);
  tick(w, 45);
  fill_slot_table(w, 90, 10);  // 01:30:10: slot 1 (Grid) runs
  check("FW2 (c): a Grid slot runs for the native charge tests", w.f.slot_table_ok && w.f.grid_slot_target >= 0);
  check("FW2 (c): the staged minimum reads like the Gentle protective floor (parity with ecco_gentle::protective_floor)",
        r1_start_floor_a(0.0f) == ecco_gentle::protective_floor(0) && r1_start_floor_a(NAN) == 120 && r1_start_floor_a(3.0f) == ecco_gentle::protective_floor(3) && r1_start_floor_a(5.0f) == ecco_gentle::protective_floor(5) &&
            r1_start_floor_a(60.0f) == ecco_gentle::protective_floor(60) && r1_start_floor_a(120.0f) == ecco_gentle::protective_floor(120) && r1_start_floor_a(185.0f) == 185 && r1_start_floor_a(190.0f) == 185 && r1_start_floor_a(-4.0f) == 120);
  static_assert(kStartFloorDefaultA == ecco_gentle::kFloorDefaultA && kStartFloorHardA == ecco_gentle::kHardFloorA, "the START floor constants are the Gentle ones");
  check("FW2 (c): the native charge counts when a Grid slot runs, the battery measures it and PV is low: min(AC(185 A) = 8985 W, 8200 W / 0.95 = 8632 W)", r1_native_charge_w(w.f, 185, -8200.0f, 0.0f) == 8632);
  check("FW2 (c): the charger's own AC power bounds it when the measurement is higher", r1_native_charge_w(w.f, 100, -9000.0f, 0.0f) == charger_ac_w(100));
  check("FW2 (c): a small measured charge is bounded by the measurement (3000 W / 0.95 = 3158 W)", r1_native_charge_w(w.f, 185, -3000.0f, 0.0f) == 3158);
  check("FW2 (c): below 300 W of measured charge nothing counts (noise)", r1_native_charge_w(w.f, 185, -299.0f, 0.0f) == 0 && r1_native_charge_w(w.f, 185, -300.0f, 0.0f) == 0 && r1_native_charge_w(w.f, 185, -301.0f, 0.0f) > 0);
  check("FW2 (c): PV of 100 W or more means the charge may be solar: nothing counts (99 W still counts)", r1_native_charge_w(w.f, 185, -8200.0f, 100.0f) == 0 && r1_native_charge_w(w.f, 185, -8200.0f, 99.0f) > 0);
  check("FW2 (c): a discharging or missing battery reading, or a missing PV reading, counts nothing (fail closed)", r1_native_charge_w(w.f, 185, 500.0f, 0.0f) == 0 && r1_native_charge_w(w.f, 185, NAN, 0.0f) == 0 && r1_native_charge_w(w.f, 185, -8200.0f, NAN) == 0);
  check("FW2 (c): a register 230 outside 5..185 A counts nothing", r1_native_charge_w(w.f, 4, -8200.0f, 0.0f) == 0 && r1_native_charge_w(w.f, 186, -8200.0f, 0.0f) == 0 && r1_native_charge_w(w.f, 5, -8200.0f, 0.0f) > 0);
  // the START sizing: the nightly case that d61ffb4 and a0a55b7 refused
  set_est(w, 10185);  // 1.2 kW of house load plus the native 185 A charge
  check("FW2 (c) golden: house 1.2 kW + the native 185 A charge (est 10185 W): the Gentle START is accepted: 165 A fits once the charge that runs (8632 W, bounded by the measurement) is counted (10185 - 8632 + 8828 + 500 = 10881), which is above the lease's 120 A minimum; the old sizing from zero gave 5 A",
        r1_gentle_start_safe_a(w.rt, w.f, 185, -8200.0f, 0.0f, 120.0f) == 165 && r1_start_safe_a(w.rt, w.f) == 5);
  set_est(w, 12500);  // 3.5 kW house + native
  check("FW2 (c) golden: house 3.5 kW + the native charge (est 12500 W): 120 A is the largest that fits and equals the lease's minimum: accepted (inclusive)", r1_gentle_start_safe_a(w.rt, w.f, 185, -8200.0f, 0.0f, 120.0f) == 120);
  set_est(w, 12900);
  check("FW2 (c) golden: est 12900 W: the largest fitting current is below the lease's minimum of 120 A: REFUSED (the lease could not hold its own floor under the ceiling)", r1_gentle_start_safe_a(w.rt, w.f, 185, -8200.0f, 0.0f, 120.0f) == 0);
  check("FW2 (c) golden: ... but accepted when the lease's minimum is 60 A (the full range of the owner's number)", r1_gentle_start_safe_a(w.rt, w.f, 185, -8200.0f, 0.0f, 60.0f) >= 60);
  set_est(w, 10185);
  check("FW2 (c): without a measured charge (PV 500 W) nothing is counted and the same house load refuses: never relies on a charge that is not measured", r1_gentle_start_safe_a(w.rt, w.f, 185, -8200.0f, 500.0f, 120.0f) == 0);
  check("FW2 (c): with the battery reading missing nothing is counted either", r1_gentle_start_safe_a(w.rt, w.f, 185, NAN, 0.0f, 120.0f) == 0);
  w.f.slot_table_ok = false;
  check("FW2 (c): an untrusted slot table (stale poll cache, no clock) counts nothing", r1_gentle_start_safe_a(w.rt, w.f, 185, -8200.0f, 0.0f, 120.0f) == 0);
  fill_slot_table(w, 30, 0);  // 00:30: slot 6 runs, no Grid source
  check("FW2 (c): no Grid slot running now counts nothing (the charge may be somebody else's)", r1_gentle_start_safe_a(w.rt, w.f, 185, -8200.0f, 0.0f, 120.0f) == 0);
  fill_slot_table(w, 90, 10);
  set_est(w, 1500);
  check("FW2 (c): a quiet house with nothing charging: 185 A fits, accepted", r1_gentle_start_safe_a(w.rt, w.f, 185, 0.0f, 0.0f, 120.0f) == 185);
  set_est(w, 4080);
  check("FW2 (c) golden: nothing charging, house 4080 W: 120 A fits exactly (4080 + 6420 + 500 = 11000): accepted", r1_gentle_start_safe_a(w.rt, w.f, 185, 0.0f, 0.0f, 120.0f) == 120);
  set_est(w, 4081);
  check("FW2 (c) golden: nothing charging, house 4081 W: 115 A is the best, below the minimum: refused (the same rule as the readiness token NO_HEADROOM)", r1_gentle_start_safe_a(w.rt, w.f, 185, 0.0f, 0.0f, 120.0f) == 0);
  static World u;
  init(u, true, false, 185, 0x0001);
  tick(u, 45);
  fill_slot_table(u, 90, 10);
  set_est(u, 10185);
  u.ct_on = false;
  tick(u, 55);
  check("FW2 (c): with the import data not trusted nothing starts, whatever is counted", !u.rt.import_trusted && r1_gentle_start_safe_a(u.rt, u.f, 185, -8200.0f, 0.0f, 5.0f) == 0);
  // through the START check
  static World v;
  init(v, true, false, 185, 0x0001);
  tick(v, 45);
  fill_slot_table(v, 90, 10);
  set_est(v, 10185);
  StartOut s = r1_start_check(v.rt, v.f, false, r1_gentle_start_safe_a(v.rt, v.f, 185, -8200.0f, 0.0f, 120.0f));
  check("FW2 (c): through the START check the nightly Gentle START at 1.2 kW of house load is no longer refused (R_START_NO_HEADROOM)", s.reason == kReasonNone);
  set_est(v, 12900);
  s = r1_start_check(v.rt, v.f, false, r1_gentle_start_safe_a(v.rt, v.f, 185, -8200.0f, 0.0f, 120.0f));
  check("FW2 (c): ... and a start that could not hold the lease's own minimum under the ceiling still is", s.reason == R_START_NO_HEADROOM);
}

// a slot table of the editor tests: the six slots start at 01:00, 02:00 .. 06:00 (the World's profile); slot 1 has the Grid source, target 80 and 3000 W; register 232 bit 0 set; register 230 = 185 A
static void editor_world(World &w, uint16_t minute, uint8_t second = 0) {
  init(w, true, false, 185, 0x0001);
  w.reg[268] = 80;
  for (int i = 0; i < 6; i++) w.reg[256 + i] = 3000;
  w.reg[232] = 1;
  tick(w, 45);
  fill_slot_table(w, minute, second);
  for (int i = 0; i < 6; i++) w.f.slot_power[i] = w.reg[256 + i];
  w.f.reg232 = w.reg[232];
  w.f.reg230 = w.reg[230];
}

static bool ed_hold(World &w, uint8_t slot, int start, int end, int power, int soc, bool src_grid, bool grid_enable = true) {
  return r1_editor_hold(w.rt, w.f, slot, start, end, power, soc, src_grid, grid_enable);
}

static void s_fw2_editor_guard() {
  static World w;
  editor_world(w, 90);  // 01:30: slot 1 (01:00-02:00) runs with Grid
  check("FW2 (b): the table of the tests: slot 1 runs, charges from the grid (target 80, 3000 W), register 232 bit 0 set", w.f.grid_slot_target == 80 && r1_grid_charge_live(w.f));
  set_est(w, 500);
  uint32_t allowed0 = w.rt.c_gate_allowed;
  check("FW2 (b): editing a slot that does not run now (slot 4 at 04:00, Grid, 8000 W, 100 %) is free: no gate, nothing held, no watch", !ed_hold(w, 3, 400, 500, 8000, 100, true) && !w.rt.editor_raise_pending && w.rt.c_gate_allowed == allowed0 && !w.rt.editor_held);
  check("FW2 (b): ... also a slot that starts in 30 minutes (slot 2 at 02:00 ticked Grid)", !ed_hold(w, 1, 200, 300, 8000, 100, true) && !w.rt.editor_raise_pending && w.rt.c_gate_allowed == allowed0);
  check("FW2 (b): lowering the running Grid slot's target and its power, or changing nothing, is free", !ed_hold(w, 0, 100, 200, 3000, 60, true) && !ed_hold(w, 0, 100, 200, 2000, 80, true) && !ed_hold(w, 0, 100, 200, 3000, 80, true) && w.rt.c_gate_allowed == allowed0);
  check("FW2 (b): switching the running slot's Grid source off, or the global enable off, is free (a stop is never held)", !ed_hold(w, 0, 100, 200, 3000, 80, false) && !ed_hold(w, 0, 100, 200, 8000, 100, true, false) && w.rt.c_gate_allowed == allowed0);
  // a raise of the target of the running Grid slot: charging may resume at the live current: AC(185 A) = 8985 W
  set_est(w, 1515);
  check("FW2 (b) golden: raising the running Grid slot's target 80 -> 100 % at a house import of 1515 W: 1515 + 8985 + 500 = 11000 fits: ALLOWED, the watch is owed", !ed_hold(w, 0, 100, 200, 3000, 100, true) && w.rt.editor_raise_pending && w.rt.c_gate_allowed == allowed0 + 1);
  set_est(w, 1516);
  check("FW2 (b) golden: ... at 1516 W it is HELD with R_RAISE_NO_HEADROOM, nothing may be written (on a0a55b7 this apply started charging with no test at all)", ed_hold(w, 0, 100, 200, 3000, 100, true) && w.rt.editor_held && w.rt.editor_reason == R_RAISE_NO_HEADROOM && !w.rt.editor_raise_pending);
  check("FW2 (b): a refusal is counted by the gate and the pending mark of the allowed press was cleared by the next press", w.rt.c_gate_held >= 1 && !w.rt.editor_raise_pending);
  // a raise of the power: min(new, AC) - min(old, AC)
  set_est(w, 5500);
  check("FW2 (b) golden: raising the running slot's power 3000 -> 8000 W at 5500 W: 5500 + 5000 + 500 = 11000: ALLOWED", !ed_hold(w, 0, 100, 200, 8000, 80, true) && w.rt.editor_raise_pending);
  set_est(w, 5501);
  check("FW2 (b) golden: ... at 5501 W it is HELD", ed_hold(w, 0, 100, 200, 8000, 80, true) && w.rt.editor_reason == R_RAISE_NO_HEADROOM);
  set_est(w, 9000);
  check("FW2 (b) golden: a small power raise 3000 -> 3500 W adds only 500 W: 9000 + 500 + 500 fits: ALLOWED", !ed_hold(w, 0, 100, 200, 3500, 80, true));
  // a start: ticking Grid on the slot that runs now, enabling register 232 while a Grid slot runs, a slot that starts within 300 s
  set_est(w, 1515);
  check("FW2 (b) golden: ticking Grid on slot 1 while it runs and is NOT ticked (a slot that did not charge starts): AC(185 A) = 8985 W: ALLOWED at 1515 W", [&]() {
    static World x;
    editor_world(x, 90);
    x.reg[274] = 0;
    x.f.slot_source[0] = 0;
    r1_slot_facts_apply(x.f);
    set_est(x, 1515);
    const bool ok = !ed_hold(x, 0, 100, 200, 3000, 80, true) && x.rt.editor_raise_pending;
    set_est(x, 1516);
    return ok && ed_hold(x, 0, 100, 200, 3000, 80, true) && x.rt.editor_reason == R_RAISE_NO_HEADROOM;
  }());
  {
    static World x;
    editor_world(x, 118);  // 01:58: slot 2 starts in 120 s
    set_est(x, 2000);
    check("FW2 (b): ticking Grid on a slot that starts within 300 s counts as a start (2000 + 8985 + 500 > 11000: HELD)", ed_hold(x, 1, 200, 300, 3000, 80, true) && x.rt.editor_reason == R_RAISE_NO_HEADROOM);
    editor_world(x, 115);  // 01:55:00: slot 2 starts in exactly 300 s: live (the margin is inclusive)
    set_est(x, 2000);
    check("FW2 (b): ... exactly 300 s before the start it is still live (inclusive)", ed_hold(x, 1, 200, 300, 3000, 80, true));
    editor_world(x, 114, 59);  // 301 s
    set_est(x, 2000);
    check("FW2 (b): ... 301 s before the start it is not: free", !ed_hold(x, 1, 200, 300, 3000, 80, true) && !x.rt.editor_raise_pending);
    editor_world(x, 90);
    x.reg[232] = 0;
    x.f.reg232 = 0;
    set_est(x, 2000);
    check("FW2 (b): enabling register 232 while a Grid slot runs is a start: HELD at 2000 W", ed_hold(x, 0, 100, 200, 3000, 80, true, true) && x.rt.editor_reason == R_RAISE_NO_HEADROOM);
    check("FW2 (b): ... while register 232 stays off nothing can charge: free", !ed_hold(x, 0, 100, 200, 8000, 100, true, false));
    editor_world(x, 90);
    set_est(x, 2000);
    check("FW2 (b): moving the start of slot 3 and so the end of slot 2 so that a Grid slot now covers the present time is a start: slot 2 (Grid, stretched over 01:30) HELD", [&]() {
      x.reg[275] = 1;
      x.f.slot_source[1] = 1;
      r1_slot_facts_apply(x.f);
      // slot 2 currently 02:00-03:00; moving its START to 01:30 makes it run now
      return ed_hold(x, 1, 130, 300, 3000, 80, true) && x.rt.editor_reason == R_RAISE_NO_HEADROOM;
    }());
  }
  // the unknown table (stale poll cache, no clock): every slot counts as running
  {
    static World x;
    editor_world(x, 90);
    x.f.slot_table_ok = false;
    set_est(x, 5600);
    check("FW2 (b): with an untrusted slot table, ticking Grid on ANY slot is a start (held at 5600 W)", ed_hold(x, 3, 400, 500, 3000, 80, true) && x.rt.editor_reason == R_RAISE_NO_HEADROOM);
    check("FW2 (b): ... a power raise of the Grid slot is a raise (held), the target raise is a raise (held)", ed_hold(x, 0, 100, 200, 8000, 80, true) && ed_hold(x, 0, 100, 200, 3000, 100, true));
    check("FW2 (b): ... but a non-raising edit, a non-Grid edit and a Grid-off edit are free", !ed_hold(x, 0, 100, 200, 3000, 80, true) && !ed_hold(x, 3, 400, 500, 3000, 80, false) && !ed_hold(x, 0, 100, 200, 3000, 80, false));
    check("FW2 (b): ... and the register 244 guard counts a Grid slot as live", r1_grid_charge_live(x.f));
    x.f.reg232 = 0;
    check("FW2 (b): ... and register 232 = 0 of an UNTRUSTED table is not believed either (fail closed)", r1_grid_charge_live(x.f));
    x.f.slot_table_ok = true;
    check("FW2 (b): ... but with a trusted table register 232 bit 0 off means nothing can charge", !r1_grid_charge_live(x.f));
  }
  // the gate's own refusals reach the owner: stale CT, the latch
  {
    static World x;
    editor_world(x, 90);
    set_est(x, 100);
    x.ct_on = false;
    tick(x, 25);
    fill_slot_table(x, 90, 0);
    for (int i = 0; i < 6; i++) x.f.slot_power[i] = x.reg[256 + i];
    x.f.reg232 = 1;
    x.f.reg230 = 185;
    check("FW2 (b): an AGING CT holds a raise (R_RAISE_CT_UNTRUSTED): the apply is refused even with plenty of room", ed_hold(x, 0, 100, 200, 3000, 100, true) && x.rt.editor_reason == R_RAISE_CT_UNTRUSTED);
    check("FW2 (b): the refusal mark is handed to the owner text ONCE", r1_editor_take_hold(x.rt) && !r1_editor_take_hold(x.rt));
    ed_hold(x, 0, 100, 200, 3000, 100, true);  // refused again: the mark is set
    ed_hold(x, 0, 100, 200, 3000, 80, true);   // a later press that raises nothing
    check("FW2 (b): a held mark never outlives the next evaluation: a later free press leaves nothing for the refusal text", !r1_editor_take_hold(x.rt));
    static World y;
    editor_world(y, 90);
    set_est(y, 100);
    r1_stop_grid_charging(y.rt, y.f, "OWNER_STOP");
    check("FW2 (b): under the recovery latch the gate refuses a raise (R_F4_LATCHED) even if a caller forgot the WS-01 term", ed_hold(y, 0, 100, 200, 3000, 100, true) && y.rt.editor_reason == R_F4_LATCHED);
  }
  // the owner texts
  {
    char buf[201];
    bool all_ok = true;
    const uint8_t reasons[] = {R_RAISE_CT_UNTRUSTED, R_RAISE_NO_HEADROOM, R_F4_LATCHED, kReasonBusBusy};
    for (uint8_t rs : reasons) {
      r1_editor_hold_text(rs, buf, sizeof(buf));
      const size_t n = std::strlen(buf);
      all_ok = all_ok && n > 60 && n <= 200 && std::strstr(buf, "REJECTED") == buf && std::strstr(buf, "nothing written") != nullptr && std::strstr(buf, "guarded Gentle or Free Power start") != nullptr;
      for (size_t i = 0; i < n; i++) all_ok = all_ok && (unsigned char) buf[i] >= 32 && (unsigned char) buf[i] <= 126;
    }
    check("FW2 (b): every owner text is plain ASCII, at most 200 characters, starts with REJECTED, says nothing was written and names the guarded Gentle or Free Power start", all_ok);
    r1_editor_hold_text(R_RAISE_NO_HEADROOM, buf, sizeof(buf));
    check("FW2 (b): the no-headroom text says so", std::strstr(buf, "no import headroom") != nullptr);
    r1_editor_hold_text(R_RAISE_CT_UNTRUSTED, buf, sizeof(buf));
    check("FW2 (b): the stale-reading text says so", std::strstr(buf, "not fresh") != nullptr);
  }
  // an allowed raise starts the watch; a refusal or a later free press does not
  {
    static World x;
    editor_world(x, 90);
    set_est(x, 1000);
    check("FW2 (b): before any raise the post-raise watch is off", !watch_active(x.rt.watch, x.now) && x.rt.legacy_raises == 0);
    check("FW2 (b): an allowed raise is pending, and the commit (the apply script's first lambda) starts the 10 minute watch and counts the raise", !ed_hold(x, 0, 100, 200, 3000, 100, true) && x.rt.editor_raise_pending);
    r1_editor_commit(x.rt, x.now);
    check("FW2 (b): ... the watch is on, the pending mark is cleared, one raise is counted", watch_active(x.rt.watch, x.now) && !x.rt.editor_raise_pending && x.rt.legacy_raises == 1);
    r1_editor_commit(x.rt, x.now);
    check("FW2 (b): a commit with nothing pending changes nothing", x.rt.legacy_raises == 1);
    static World y;
    editor_world(y, 90);
    set_est(y, 1000);
    ed_hold(y, 0, 100, 200, 3000, 100, true);  // allowed: pending
    ed_hold(y, 0, 100, 200, 3000, 80, true);   // a later press that raises nothing clears the mark
    r1_editor_commit(y.rt, y.now);
    check("FW2 (b): a pending mark never outlives the next evaluation: a later free press starts no watch", !watch_active(y.rt.watch, y.now) && y.rt.legacy_raises == 0);
    static World z;
    editor_world(z, 90);
    set_est(z, 3000);
    check("FW2 (b): a refused raise leaves no watch and no pending mark", ed_hold(z, 0, 100, 200, 3000, 100, true) && !z.rt.editor_raise_pending);
    r1_editor_commit(z.rt, z.now);
    check("FW2 (b): ... and a commit after a refusal starts nothing", !watch_active(z.rt.watch, z.now));
  }
  // the whole path: an allowed editor raise, the load rises, the watch steps register 230 down and at the floor calls F4 (with no lease and no obligation)
  {
    static World x;
    editor_world(x, 90);
    set_est(x, 1000);
    const bool allowed = !ed_hold(x, 0, 100, 200, 3000, 100, true);
    r1_editor_commit(x.rt, x.now);
    set_est(x, 12600);
    tick_slots(x, 12, 90);
    check("FW2 (b): after an allowed editor raise a breach is answered: the import governor steps register 230 down to the protective floor", allowed && x.reg[230] == 120 && count_writes_to(x, 230) == 1);
    tick_slots(x, 20, 90);
    check("FW2 (b): ... and at the floor it calls F4 (the Grid bit is cleared and the recovery latch is set): the post-raise watch with F4 on a breach", x.reg[274] == 0 && x.rt.urm.rec.reason == RR_BREACH_AT_FLOOR);
  }
  // property: the guard never lets a raise through that the gate would refuse (est + delta + 500 within 11000 W), over a sweep of the house import
  {
    static World x;
    editor_world(x, 90);
    int viol = 0, n_allow = 0, n_hold = 0;
    for (int32_t est = 0; est <= 12000; est += 53) {
      set_est(x, est);
      const bool h1 = ed_hold(x, 0, 100, 200, 3000, 100, true);     // target raise: delta 8985
      if (!h1) {
        n_allow++;
        if (est + 8985 + 500 > 11000) viol++;
      } else {
        n_hold++;
        if (est + 8985 + 500 <= 11000) viol++;
      }
      const bool h2 = ed_hold(x, 0, 100, 200, 6000, 80, true);      // power raise 3000 -> 6000: delta 3000
      if (!h2 && est + 3000 + 500 > 11000) viol++;
      if (h2 && est + 3000 + 500 <= 11000) viol++;
    }
    check("FW2 (b) property: over 12 kW of house import the guard allows exactly what est + delta + 500 W <= 11000 W allows (target raise 8985 W, power raise 3000 W)", viol == 0 && n_allow > 10 && n_hold > 10);
  }
  // the charge current the guard sizes with: the live register 230 (100 A = 5350 W), the worst case (185 A) when it is not known
  {
    static World x;
    editor_world(x, 90);
    x.reg[230] = 100;
    x.f.reg230 = 100;
    set_est(x, 5150);
    check("FW2 (b): the guard sizes a target raise with the LIVE register 230 (100 A = 5350 W): 5150 + 5350 + 500 = 11000 fits", !ed_hold(x, 0, 100, 200, 3000, 100, true) && x.rt.editor_raise_pending);
    set_est(x, 5151);
    check("FW2 (b): ... and 5151 W does not", ed_hold(x, 0, 100, 200, 3000, 100, true));
    x.f.reg230 = 0;
    set_est(x, 2000);
    check("FW2 (b): a register 230 that is not known (0) is the worst case, 185 A: a target raise at 2000 W is held", ed_hold(x, 0, 100, 200, 3000, 100, true) && x.rt.editor_reason == R_RAISE_NO_HEADROOM);
    x.f.reg230 = 400;
    check("FW2 (b): a register 230 above 185 A is not believed either (worst case)", ed_hold(x, 0, 100, 200, 3000, 100, true));
  }
  // the register 244 guard: live Grid slots only
  {
    static World x;
    editor_world(x, 210);  // 03:30: slot 3 (03:00-04:00) runs and has no Grid source; slot 1 is not live
    check("FW2 (b): a live slot WITHOUT a Grid source is no Grid charge: the register 244 guard is off at 03:30", !r1_grid_charge_live(x.f));
    editor_world(x, 56);   // 00:56: slot 1 starts in 240 s (due within 300 s)
    check("FW2 (b): a Grid slot due within 5 minutes is live (00:56)", r1_grid_charge_live(x.f));
    editor_world(x, 50);   // 00:50: slot 1 starts in 600 s
    check("FW2 (b): ... 10 minutes before it is not (00:50)", !r1_grid_charge_live(x.f));
    editor_world(x, 90);
    x.f.slot_source[0] = 2;  // Generator only: no Grid bit
    check("FW2 (b): a slot whose source is Generator only is not a Grid charge", !r1_grid_charge_live(x.f));
  }
  // the live-slot mask and the not-a-slot case
  {
    static World x;
    editor_world(x, 90);
    check("FW2 (b): an index that is not a slot is the worst case (a start)", [&]() { set_est(x, 5000); return ed_hold(x, 6, 100, 200, 3000, 80, true) && x.rt.editor_reason == R_RAISE_NO_HEADROOM; }());
    const uint16_t tm[6] = {100, 200, 300, 400, 500, 600};
    check("FW2 (b): the live mask: at 01:30 slot 1 runs; slot 2 starts in 1800 s: not live", r1_live_slot_mask(true, 90, 0, tm) == 0x01);
    check("FW2 (b): ... at 01:55:00 slot 2 is live (300 s) and slot 1 still runs", r1_live_slot_mask(true, 115, 0, tm) == 0x03);
    check("FW2 (b): ... at 00:55:00 slot 1 is due within 300 s and slot 6 (06:00 to 01:00 over midnight) runs", r1_live_slot_mask(true, 55, 0, tm) == 0x21);
    check("FW2 (b): ... an untrusted table, a minute out of range, a second out of range or a time that is not HHMM gives all six slots (fail closed)",
          r1_live_slot_mask(false, 90, 0, tm) == 0x3F && r1_live_slot_mask(true, 1440, 0, tm) == 0x3F && r1_live_slot_mask(true, 90, 60, tm) == 0x3F && [&]() { uint16_t bad[6] = {100, 200, 300, 400, 2500, 600}; return r1_live_slot_mask(true, 90, 0, bad) == 0x3F; }());
    const uint16_t zl[6] = {100, 100, 300, 400, 500, 600};
    check("FW2 (b): a zero-length slot 1 (01:00 = slot 2's start) is due within 300 s like any slot, but covers nothing once its start has come: at 00:58 slots 1, 2 and 6 are live, at 01:00 only slot 2",
          r1_live_slot_mask(true, 58, 0, zl) == 0x23 && r1_live_slot_mask(true, 60, 0, zl) == 0x02);
  }
}

int main() {
  s_fw2_fp_reduce();
  s_fw2_gentle_start();
  s_fw2_editor_guard();
  s_fix_fp_start_sizing();
  s_fix_fp_start_inputs();
  s_fix_grid_loss_full();
  s_fix_urm_durable_order();
  s_fix_small_commit_priority();
  s_fix_watch_latched();
  s_fix_watch_escalation();
  s_fix_lease_owns_230();
  s_fix_watch_busy_bus();
  s_fix_owed_stop_paid();
  s_fix_editor_and_save_blocked();
  s_fix_readiness_tokens();
  s_fix_governor_thresholds();
  s_fix_start_ct_and_window();
  s_fix_reply_binding();
  s_profile_stale();
  s_a4_s1();
  s_a4_s2();
  s_a4_s3();
  s_a4_s4();
  s_a4_s5();
  s_a4_s6();
  s_a4_s7();
  s_a4_s8();
  s_a4_s9();
  s_recovery_ring();
  s_lease_sidecar();
  s_arm_and_sync();
  s_candidate_verdict();
  s_poll_detector();
  s_slot_facts();
  s_target_stop();
  s_baseline_tick();
  s_profile_v2();
  s_end_keep();
  s_stop_handover();
  s_legacy_raise();
  s_restore_gate();
  s_reboot_policy();
  s_owner_stop();
  s_owner_stop_with_profile();
  s_deadman();
  s_deadman_not_armed();
  s_ct_stale();
  s_ct_stale_below_floor();
  s_boot_small_records();
  s_ct_silent_no_obligation();
  s_ct_frozen();
  s_ct_implausible();
  s_telemetry_offline();
  s_boot_open_obligation();
  s_boot_with_record();
  s_boot_defective_record();
  s_planned_stop();
  s_planned_then_emergency();
  s_watch_breach();
  s_watch_quiet();
  s_gate_wrapper();
  s_start_check();
  s_recovery_execute();
  s_io_faults();
  s_f4_unconfirmed();
  s_inflight_timeout();
  s_grid_loss();
  s_unexplained();
  s_readiness();
  s_publication();
  s_dedup_helpers();
  s_ct_mean();
  s_f4_does_not_wait_for_flags();
  std::printf("SUMMARY pass=%d fail=%d\n", g_pass, g_fail);
  return g_fail > 100 ? 100 : g_fail;
}
