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
// the import ceiling constants (the 19,000 W compile-time hard ENVELOPE, the 11,000 W default and factory cap, the 3,000 W plan minimum), the 500 W margin, the 30 kW CT plausibility bound and the 21,000 s lease bound.
// Supply limit change (21 Dec 2026): the old single assert "Max == Gentle Max == Gentle Default" pinned 11,000 W as one fact. It is now separate facts: the ENVELOPE (a bound of the mechanism, NOT the limit
// in force), the DEFAULT operating ceiling (also the factory 63 A cap), and the cap function that turns an amps setting into a cap. The 11,000 W pin did not disappear: it is the DEFAULT and the cap of 63 A.
static_assert(ecco_r1::kImportCeilingMaxW == (int32_t) ecco_gentle::kImportCeilingMaxW && ecco_r1::kImportCeilingMaxW == 19000, "the 19,000 W hard ENVELOPE is the same in R1 and in Gentle");
static_assert(ecco_r1::kImportCeilingDefaultW == (int32_t) ecco_gentle::kImportCeilingDefaultW && ecco_r1::kImportCeilingDefaultW == 11000, "the 11,000 W default operating ceiling is the same in R1 and in Gentle");
static_assert(ecco_r1::supply_cap_w(ecco_r1::kSupplyLimitFactoryA) == ecco_r1::kImportCeilingDefaultW && ecco_r1::supply_cap_w(ecco_gentle::kSupplyFuseFactoryA) == (int32_t) ecco_gentle::kImportCeilingDefaultW,
              "63 A (the factory supply limit) gives exactly the 11,000 W of 2 Dec 2026 in both headers");
static_assert(ecco_r1::supply_cap_w(ecco_r1::kSupplyLimitHardMaxA) == ecco_r1::kImportCeilingMaxW && ecco_r1::supply_cap_w(ecco_gentle::kSupplyFuseHardMaxA) == (int32_t) ecco_gentle::kImportCeilingMaxW,
              "100 A (the hard maximum) gives exactly the envelope in both headers");
static_assert(ecco_r1::kImportCeilingFloorW == (int32_t) ecco_gentle::kImportCeilingMinW && ecco_r1::supply_cap_w(ecco_r1::kSupplyLimitMinA) >= ecco_r1::kImportCeilingFloorW, "the plan minimum is the same and the lowest setting still reaches it");
static_assert(ecco_r1::kSupplyMinVoltageV == (int32_t) ecco_gentle::kSupplyMinVoltageV && ecco_r1::kSupplyMarginW == (int32_t) ecco_gentle::kSupplyMarginW, "the supply voltage and margin of the cap formula are the same in R1 and in Gentle");
static_assert(ecco_r1::kLeaseCeilingMaxW == (uint32_t) ecco_r1::kImportCeilingMaxW && ecco_r1::kLeaseCeilingMinW == (uint32_t) ecco_r1::kImportCeilingFloorW, "the lease record bounds are the plan minimum and the envelope");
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
  w.f.batt_ok = true;  // round 4 (FW4-02): the base world has a fresh battery output reading that says the battery idles (0 W discharge); the scenarios of round 4 change it
  w.f.batt_discharge_w = 0;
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

// FW5-02 (round 5, part G review VC-01): readiness needs the live match of the poll cache and, after ANY ECCO write, two configuration polls that completed after it. The harness has no poll cadence of its own; a scenario that
// waits for READY after its writes says that the polls came (the counter the glue reads from cfg_block_b_seq), then lets the runtime see them.
static void polls_done(World &w, uint32_t n = 2) {
  w.f.poll_seq += n;
  tick(w, 3);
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
  polls_done(w);
  r1_publish(w.rt, w.f, p);
  check("readiness: READY after 10 supervised minutes with no obligation, a fresh CT, the clock and the grid (and two polls after the last write)", r1_streq(p.recovery_readiness, "READY") && p.recovery_ready);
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

// FW-075 (ecco_inverter_link_ok): "ON iff a Modbus answer arrived within 30 s". An answer is a pump operation that really went over the bus (a read or a write that
// succeeded) or a success of a LEGACY poller reported through r1_legacy_modbus_ok(); a DURABLE COMMIT is not an answer (it touches flash, not the inverter).
static bool link_now(World &w, uint32_t at_ms) {
  R1Pub p;
  const uint32_t keep = w.f.now_ms;
  w.f.now_ms = at_ms;
  r1_publish(w.rt, w.f, p);
  w.f.now_ms = keep;
  return p.inverter_link_ok;
}

static void s_link_flag() {
  static World w;
  // the purposes: which ones count as a Modbus answer (the table of r1_purpose_is_modbus, one entry per R1Purpose)
  const bool expect_modbus[15] = {false /*NONE*/, false /*COMMIT*/, false /*COMMIT_SMALL*/, true /*F4_READ*/, true /*F4_WRITE*/, true /*FULL_A*/, true /*URM_WRITE*/, true /*SD_READ*/, true /*SD_WRITE*/, true /*FULL_B*/, false /*TERMINATE*/, true /*BT_READ_A*/, true /*BT_READ_SRC*/, true /*BT_WRITE*/, true /*BT_VERIFY*/};
  bool table_ok = true;
  for (uint8_t i = 0; i < 15; i++) table_ok = table_ok && (r1_purpose_is_modbus(i) == expect_modbus[i]);
  check("link flag: the bus purposes count as Modbus answers, the durable commits, terminate and 'nothing in flight' do not", table_ok);
  check("link flag: an unknown purpose is not a Modbus answer", !r1_purpose_is_modbus(15) && !r1_purpose_is_modbus(200));

  // nothing has answered yet
  init(w, true, false, 185, 0x0000);
  check("link flag: before any answer the flag is OFF", !link_now(w, w.now));

  // a legacy poller answer turns it ON; the 30 s window: still ON at 30.000 s, OFF at 30.001 s
  r1_legacy_modbus_ok(w.rt, w.now);
  check("link flag: a legacy poller answer turns it ON", link_now(w, w.now));
  check("link flag: still ON 30.000 s after the answer (the window is inclusive)", link_now(w, w.now + 30000u));
  check("link flag: OFF 30.001 s after the answer (the 30 s expiry)", !link_now(w, w.now + 30001u));
  check("link flag: the legacy answer made the runtime see a link, and only that", w.rt.link_have && w.rt.link_last_ms == w.now);

  // the legacy telemetry poll answers every 10 s while the pump has nothing to do (idle: no bus operation of its own): the flag stays ON throughout
  init(w, true, false, 185, 0x0000);
  bool stays_on = true;
  for (int i = 0; i < 36; i++) {  // six minutes
    tick(w, 10);
    r1_legacy_modbus_ok(w.rt, w.now);
    stays_on = stays_on && link_now(w, w.now);
  }
  check("link flag: legacy answers every 10 s keep the flag ON for six minutes", stays_on);
  check("link flag: ... and the pump itself issued no bus operation at idle (no idle watch)", w.reads == 0 && w.writes.empty());

  // no answer from either source: OFF
  tick(w, 31);
  check("link flag: no answer from either source for more than 30 s turns it OFF", !link_now(w, w.now) && w.reads == 0 && w.writes.empty());

  // a durable commit alone does not turn it ON and does not extend a window (checked at the I/O result, for both commit purposes)
  init(w, true, false, 185, 0x0000);
  r1_legacy_modbus_ok(w.rt, w.now);
  tick(w, 20);
  w.rt.inflight = IP_COMMIT_SMALL;
  w.rt.small_inflight = SMALL_SETTINGS;
  r1_io_result(w.rt, w.f, true, nullptr, 0);
  tick(w, 11);  // 31 s after the legacy answer, 11 s after the successful small commit
  check("link flag: a successful small durable commit does not extend the window", !link_now(w, w.now) && w.reads == 0);
  init(w, true, false, 185, 0x0000);
  w.rt.inflight = IP_COMMIT_SMALL;
  w.rt.small_inflight = SMALL_SETTINGS;
  r1_io_result(w.rt, w.f, true, nullptr, 0);
  check("link flag: a successful small durable commit alone does not turn it ON", !w.rt.link_have && !link_now(w, w.now));
  w.rt.inflight = IP_COMMIT;
  r1_io_result(w.rt, w.f, true, nullptr, 0);
  check("link flag: a successful record durable commit alone does not turn it ON", !w.rt.link_have && !link_now(w, w.now));

  // the same through the real pump: every Modbus operation fails, the durable commits all succeed: the flag stays OFF
  init(w, true, true, 185, 0x0001);
  w.fail_reads = w.fail_writes = 1000000;
  tick(w, 3);
  r1_stop_grid_charging(w.rt, w.f, "OWNER_STOP");
  tick(w, 40);
  check("link flag: with every bus operation failing and the durable commits succeeding the flag stays OFF", w.record_commits > 0 && w.reads > 0 && !w.rt.link_have && !link_now(w, w.now));

  // the pump path still sets it (an owner stop: the F4 reads and writes succeed)
  init(w, true, true, 185, 0x0001);
  check("link flag: a fresh runtime has seen no answer", !w.rt.link_have);
  tick(w, 3);
  r1_stop_grid_charging(w.rt, w.f, "OWNER_STOP");
  tick(w, 25);
  check("link flag: the pump's own successful reads and writes turn it ON", w.reads > 0 && !w.writes.empty() && w.rt.link_have && link_now(w, w.now));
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
  check("slot model (FW4-10): slot 6 ended where slot 1 starts (00:30): its end counts for 300 s (a lagging inverter clock may still run it): 00:30 and 00:35 count, 00:36 does not (it was a clean stop at 00:30 before round 4)", r1_grid_slot_running(true, 30, times, flags6) && r1_grid_slot_running(true, 35, times, flags6) && !r1_grid_slot_running(true, 36, times, flags6));
  check("slot model (FW4-10): slot 1 (00:30 to 05:30) stops where slot 2 starts: 05:29 runs; 05:30 .. 05:35 still count (it ended at most 300 s ago); 05:36 does not; 00:30 runs", r1_grid_slot_running(true, 329, times, flags1) && r1_grid_slot_running(true, 330, times, flags1) && r1_grid_slot_running(true, 335, times, flags1) && !r1_grid_slot_running(true, 336, times, flags1) && r1_grid_slot_running(true, 30, times, flags1));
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
  in2.cap_w = 11000;  // the factory cap, explicit (it is also the default of the field)
  check("lease sidecar: a ceiling above the live cap (12000 W at the factory 11000 W cap) is stored as none (0), never as an unreadable record", r1_lease_want(in2).latched_ceiling_w == 0 && lease_defect(r1_lease_want(in2)) == SM_NONE);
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
  polls_done(w);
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
  polls_done(v);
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
  polls_done(w);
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
  check("F-01 golden: house 2500 W, 8000 W at 149 A (7972 W of AC, below the slot power): 11000 exactly fits (the boundary is inclusive)", safe(2500, 8000, 149) == 149);
  check("F-01 golden (FW4-05): ... at 150 A the AC draw of the current (8025 W) is the larger and counts: 2500 + 8025 + 500 = 11025 is refused, 2475 W fits", safe(2500, 8000, 150) == 0 && safe(2475, 8000, 150) == 150);
  check("F-01 golden: house 2501 W, 8000 W: one watt over, refused", safe(2501, 8000, 150) == 0);
  check("F-01 golden: house 9000 W, 1000 W at 19 A: the overlay adds only 1000 W (9000 + 1000 + 500 = 10500): accepted", safe(9000, 1000, 19) == 19);
  check("F-01 golden: house 10000 W, 500 W at 9 A (482 W of AC): 10000 + 500 + 500 = 11000 fits", safe(10000, 500, 9) == 9);
  check("F-01 golden (FW4-05): ... at 10 A the AC draw (535 W) is the larger and counts: 10000 + 535 + 500 = 11035 is refused", safe(10000, 500, 10) == 0);
  check("F-01 golden: house 10001 W, 500 W: refused", safe(10001, 500, 10) == 0);
  check("F-01 golden (FW4-05): the slot power is NOT assumed to cap the charger: the overlay adds the LARGER of the slot power and the AC draw of the current (8000 W requested with 40 A = 2140 W of AC: 8000 counts), 2500 W fits", safe(2500, 8000, 40) == 40);
  check("F-01 golden (FW4-05): ... and 2501 W of house import does not (2501 + 8000 + 500 = 11001)", safe(2501, 8000, 40) == 0);
  check("F-01 golden: a latched ceiling of 9000 W is honoured (2000 + 8000 + 500 > 9000)", safe(2000, 8000, 150, 9000) == 0);
  check("F-01 golden (FW4-05): a current above 185 A is clamped to 185 A (the largest the charger can use): the overlay adds max(8000, 8985) = 8985 W (1515 W of house import fits, 1516 does not)", safe(1515, 8000, 300) == 185 && safe(1516, 8000, 300) == 0);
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
  polls_done(w);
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
  // supply limit (21 Dec 2026): the 11,000 W pin of the pure function moves to an explicit cap argument: the glue hands the runtime ceiling_fact_w / ceiling_in_force_w(latched, LIVE cap). At the factory cap of
  // 11,000 W a latched 15,000 W is the 11,000 W ceiling exactly as before; the 11,000 W vectors above (no latch) are unchanged.
  f.ceiling_latched_w = ceiling_in_force_w(15000, 11000);
  f.import_mean30_w = 11001;
  f.import_latest_w = 0;
  check("F-09: a latched value above 11,000 W never raises the ceiling at the factory cap (the fact is min(latch, 11,000 W cap): 11,000 W stays the cap)", f.ceiling_latched_w == 11000 && r1_breach(f));
  f.import_mean30_w = 11000;
  check("F-09: ... and the mean exactly at 11,000 W is still not a breach", !r1_breach(f));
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
  set_est(w, 1000);
  FpStartPlan p = r1_fp_start_plan(w.rt, w.f, 8000.0f, 51.2f);
  check("FW2 (a) golden (FW5-05): house 1000 W, 8000 W asked: it fits as asked with the same room a reduced grant keeps (1000 + 8346 + 500 + 1000 = 10846): NOT reduced, 156 A", p.watts == 8000 && p.amps == 156 && !p.reduced && p.requested_w == 8000);
  // round 4 (FW4-05): the charge the overlay adds is the LARGER of the slot power and the AC draw of the commanded current (156 A at 51.2 V = 8346 W AC, above the 8000 W slot power), so the boundary of "as asked" was
  // 11000 - 500 - 8346 = 2154 W of house import (it was 2500 W when the slot power alone was counted). FW5-05 (round 5, part G review VC-05 / F4): every grant keeps the room of a reduced grant (the 500 W margin and the 1000 W
  // allowance), so the boundary is 11000 - 500 - 1000 - 8346 = 1154 W; at 2154 W the request is now reduced to 7000 W (137 A, room 1516 W), where 419a49e..9a8ef71 granted 8000 W with 500 W of room, and at 2155 W
  // (unchanged) 7000 W with 1515 W: a kettle no longer latches the as-asked half of the range
  set_est(w, 1154);
  p = r1_fp_start_plan(w.rt, w.f, 8000.0f, 51.2f);
  check("FW2 (a) golden (FW5-05): house 1154 W: 1154 + 8346 (AC of 156 A) + 500 + 1000 = 11000 exactly fits, not reduced (the boundary is inclusive; it was 2154 W with 500 W of room)", p.watts == 8000 && p.amps == 156 && !p.reduced);
  set_est(w, 1155);
  p = r1_fp_start_plan(w.rt, w.f, 8000.0f, 51.2f);
  check("FW2 (a) golden (FW5-05): house 1155 W: one watt over, reduced to 7900 W, 154 A", p.watts == 7900 && p.amps == 154 && p.reduced);
  set_est(w, 2000);
  p = r1_fp_start_plan(w.rt, w.f, 8000.0f, 51.2f);
  check("FW2 (a) golden (FW5-05): house 2000 W: reduced to 7100 W, 139 A (it was granted as asked, 8000 W with 654 W of room)", p.watts == 7100 && p.amps == 139 && p.reduced && p.requested_w == 8000);
  set_est(w, 2154);
  p = r1_fp_start_plan(w.rt, w.f, 8000.0f, 51.2f);
  check("FW2 (a) golden (FW5-05): house 2154 W: reduced to 7000 W, 137 A: 2154 + 7330 + 500 + 1000 = 10984, room 1516 W (it was 8000 W with 500 W of room, and 7000 W with 1515 W one watt later)", p.watts == 7000 && p.amps == 137 && p.reduced && 11000 - (2154 + 7330) == 1516);
  set_est(w, 2155);
  p = r1_fp_start_plan(w.rt, w.f, 8000.0f, 51.2f);
  check("FW2 (a) golden (FW4-04, FW4-05): house 2155 W: one watt over, the START runs at 7000 W, 137 A, reduced: 2155 + 7330 (AC of 137 A) + 500 + the 1000 W allowance = 10985; 7100 W would need 11092", p.watts == 7000 && p.amps == 137 && p.reduced && p.requested_w == 8000);
  set_est(w, 8000);
  p = r1_fp_start_plan(w.rt, w.f, 8000.0f, 51.2f);
  check("FW2 (a) golden (FW4-04): house 8000 W: reduced to 1400 W, 27 A (8000 + 1445 + 500 + 1000 = 10945; 1500 W needs 11052)", p.watts == 1400 && p.amps == 27 && p.reduced);
  set_est(w, 8430);
  p = r1_fp_start_plan(w.rt, w.f, 8000.0f, 51.2f);
  check("FW2 (a) golden (FW4-04): house 8430 W: exactly the 1000 W floor fits with the allowance (8430 + 1070 + 500 + 1000 = 11000): reduced to 1000 W, 20 A (inclusive)", p.watts == 1000 && p.amps == 20 && p.reduced);
  set_est(w, 8431);
  p = r1_fp_start_plan(w.rt, w.f, 8000.0f, 51.2f);
  check("FW2 (a) golden (FW4-04): house 8431 W: one watt below the floor's room: refused (0 W, 0 A), never a smaller session (it was 9501 W before the allowance)", p.watts == 0 && p.amps == 0 && !p.reduced);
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
  check("FW2 (a) golden: 8050 W asked at 2501 W: it does not fit as asked, so 6600 W, 129 A (never above the request, whole 100 W steps; 6700 W needs 11,001 with the allowance)", p.watts == 6600 && p.amps == 129 && p.reduced && p.requested_w == 8050);
  set_est(w, 2000);
  w.f.ceiling_latched_w = 9000;
  p = r1_fp_start_plan(w.rt, w.f, 8000.0f, 51.2f);
  check("FW2 (a) golden: a latched ceiling of 9000 W is honoured by the reduction (2000 + 5457 (AC of 102 A) + 500 + 1000 = 8957 <= 9000; 5300 W needs 9064): 5200 W, 102 A", p.watts == 5200 && p.amps == 102 && p.reduced);
  w.f.ceiling_latched_w = ceiling_fact_w(true, 20000, 11000);  // supply limit: the glue's fact for a lease latched at 20000 W under the factory cap of 11,000 W
  set_est(w, 6000);
  p = r1_fp_start_plan(w.rt, w.f, 8000.0f, 51.2f);
  check("FW2 (a) golden: a latched ceiling above 11000 W at the factory 11000 W cap is the 11000 W ceiling (never raised): 6000 + 3424 (AC of 64 A) + 500 + 1000 = 10924 -> 3300 W, 64 A", w.f.ceiling_latched_w == 11000 && p.watts == 3300 && p.amps == 64 && p.reduced);
  w.f.ceiling_latched_w = 0;
  set_est(w, 515);
  p = r1_fp_start_plan(w.rt, w.f, 8000.0f, 0.0f);
  check("FW2 (a) golden (FW4-05, FW5-05): an unusable battery voltage is the worst case (185 A = 8985 W AC counts whatever the slot power): 515 + 8985 + 500 + 1000 = 11000 fits as asked (it was 1515 W of house import with 500 W of room)", p.watts == 8000 && p.amps == 185 && !p.reduced);
  set_est(w, 516);
  p = r1_fp_start_plan(w.rt, w.f, 8000.0f, 0.0f);
  check("FW2 (a) golden (FW4-05, FW5-05): ... one watt more and nothing fits (a smaller power does not lower the 185 A that the worst case commands): refused", p.watts == 0 && p.amps == 0);
  // FW4-05: low battery voltages. The commanded current alone is 8300 .. 8900 W of AC at 48 .. 51.2 V, above the 8000 W slot power; the golden vectors of each voltage (independent model: C:/ECCO/workstreams/_tmp/r3/fw4/fpmodel.py)
  {
    struct V { float volts; uint16_t amps8000; int32_t as_asked_max_est; int32_t est; uint16_t watts; uint16_t amps; };
    const V vs[] = {
        {48.0f, 167, 565, 2500, 6200, 129}, {48.0f, 167, 565, 5000, 4000, 83}, {49.0f, 163, 779, 2500, 6300, 129}, {49.0f, 163, 779, 5000, 4100, 84},
        {50.0f, 160, 940, 2500, 6500, 130}, {50.0f, 160, 940, 5000, 4200, 84}, {51.2f, 156, 1154, 2500, 6600, 129}, {51.2f, 156, 1154, 5000, 4300, 84},
    };
    bool ok_asked = true, ok_over = true, ok_red = true;
    for (const V &v : vs) {
      set_est(w, v.as_asked_max_est);
      p = r1_fp_start_plan(w.rt, w.f, 8000.0f, v.volts);
      ok_asked = ok_asked && p.watts == 8000 && p.amps == v.amps8000 && !p.reduced;
      set_est(w, v.as_asked_max_est + 1);
      p = r1_fp_start_plan(w.rt, w.f, 8000.0f, v.volts);
      ok_over = ok_over && p.reduced && p.watts < 8000;
      set_est(w, v.est);
      p = r1_fp_start_plan(w.rt, w.f, 8000.0f, v.volts);
      ok_red = ok_red && p.reduced && p.watts == v.watts && p.amps == v.amps;
    }
    check("FW2 (a) golden (FW4-05, FW5-05): at 48, 49, 50 and 51.2 V the 8000 W request fits as asked only up to 565, 779, 940 and 1154 W of house import (8935, 8721, 8560 and 8346 W of AC of the commanded current count, not 8000 W, and every grant keeps the 500 W margin plus the 1000 W allowance: it was 1565, 1779, 1940 and 2154 W)", ok_asked);
    check("FW2 (a) golden (FW4-05): ... and one watt more is reduced at every one of the four voltages", ok_over);
    check("FW2 (a) golden (FW4-04, FW4-05): ... and the reduced grants at 2500 W and 5000 W of house import are the independent model's (6200/6300/6500/6600 W and 4000/4100/4200/4300 W)", ok_red);
  }
  check("FW2 (a) golden: NaN, negative and absurd requests grant nothing", r1_fp_start_plan(w.rt, w.f, NAN, 51.2f).watts == 0 && r1_fp_start_plan(w.rt, w.f, -5.0f, 51.2f).watts == 0 && r1_fp_start_plan(w.rt, w.f, 70000.0f, 51.2f).watts == 0);
  // the property over the whole range: never above the request or the 100 W-rounded request, always inside the ceiling and the margin, maximal, never below the floor when reduced
  int bad_cap = 0, bad_max = 0, bad_floor = 0, bad_req = 0, n_red = 0, n_ref = 0, n_ok = 0;
  const float reqs[] = {500.0f, 1000.0f, 1050.0f, 1700.0f, 3000.0f, 5555.0f, 8000.0f};
  const float vlist[] = {48.0f, 49.0f, 50.0f, 51.2f, 53.5f, 56.0f};  // FW4-05: the sweep runs at every voltage that matters (it ran at 51.2 V only)
  auto add_w = [](uint16_t watts, uint16_t amps) { return imax32((int32_t) watts, charger_ac_w(amps)); };  // the overlay adds the LARGER of the slot power and the AC draw of the commanded current
  for (float vv : vlist) {
    for (int32_t est = -2000; est <= 12000; est += 37) {
      set_est(w, est);
      for (float rq : reqs) {
        p = r1_fp_start_plan(w.rt, w.f, rq, vv);
        if (p.watts != 0) {
          if (p.watts > p.requested_w) bad_req++;
          if (est + add_w(p.watts, p.amps) + 500 + kFpReduceAllowanceW > 11000) bad_cap++;  // FW5-05: EVERY grant keeps the allowance above the margin
          if (p.reduced) {
            n_red++;
            if (p.watts < kFpReduceFloorW) bad_floor++;
            const uint16_t up = (uint16_t) (p.watts + kFpReduceStepW);
            if (up < p.requested_w && est + add_w(up, r1_fp_start_amps((float) up, vv)) + 500 + kFpReduceAllowanceW <= 11000) bad_max++;  // a larger 100 W step would have fitted
          } else {
            n_ok++;
            if (p.watts != p.requested_w) bad_req++;
          }
        } else {
          n_ref++;
          if (p.requested_w != 0 && est + add_w(p.requested_w, r1_fp_start_amps(rq, vv)) + 500 + kFpReduceAllowanceW <= 11000) bad_max++;  // refused although the request itself fit (with the room every grant keeps)
          if (p.requested_w > kFpReduceFloorW && est + add_w(kFpReduceFloorW, r1_fp_start_amps((float) kFpReduceFloorW, vv)) + 500 + kFpReduceAllowanceW <= 11000) bad_max++;  // refused although the floor fits
        }
      }
    }
  }
  check("FW2 (a) property: a granted power is never above the request, and est + the overlay (the larger of the slot power and the AC draw of its current) + 500 W + 1000 W never exceeds 11000 W (FW5-05: every grant keeps the same room)", bad_req == 0 && bad_cap == 0);
  check("FW2 (a) property: a reduction is the LARGEST whole 100 W step that fits, never below the floor, and nothing is refused that fits", bad_max == 0 && bad_floor == 0);
  check("FW2 (a) property: the sweep exercised every outcome (as asked, reduced, refused)", n_red > 20 && n_ref > 20 && n_ok > 20);
  // through the START check: a reduction is an accepted START with the granted power kept in the runtime and logged
  static World v;
  init(v, true, false, 185, 0x0000);
  tick(v, 45);
  set_est(v, 5000);
  StartOut s = r1_fp_start_check(v.rt, v.f, 8000.0f, 51.2f);
  check("FW2 (a): at 5 kW house load the Free Power START is ACCEPTED (it was refused on a0a55b7) with 4300 W granted", s.reason == kReasonNone && v.rt.fp_granted_w == 4300 && v.rt.fp_requested_w == 8000 && v.rt.c_start_inhibits == 0);
  check("FW2 (a): the reduction is logged once, with both powers, in the event line (and says that 1500 W of room is kept for a load rise: FW4-04)", std::strstr(v.rt.last_event, "FREE_POWER_REDUCED") != nullptr && std::strstr(v.rt.last_event, "4300") != nullptr && std::strstr(v.rt.last_event, "8000") != nullptr && std::strstr(v.rt.last_event, "1500 W kept for a load rise") != nullptr);
  set_est(v, 1000);
  s = r1_fp_start_check(v.rt, v.f, 8000.0f, 51.2f);
  check("FW2 (a): a START that fits as asked is granted as asked (no reduction)", s.reason == kReasonNone && v.rt.fp_granted_w == 8000 && v.rt.fp_requested_w == 8000);
  set_est(v, 8600);
  const uint32_t before = v.rt.c_start_inhibits;
  s = r1_fp_start_check(v.rt, v.f, 8000.0f, 51.2f);
  check("FW2 (a): below the floor the START is refused with the plain reason R_START_NO_HEADROOM, counted, and nothing is granted", s.reason == R_START_NO_HEADROOM && v.rt.fp_granted_w == 0 && v.rt.c_start_inhibits == before + 1);
  set_est(v, 5000);
  v.f.profile_live_match = false;
  s = r1_fp_start_check(v.rt, v.f, 8000.0f, 51.2f);
  check("FW2 (a): the live profile match is NOT needed by this START (OP-11): a mismatch is shown, not a refusal", s.reason == kReasonNone && v.rt.fp_granted_w == 4300);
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
  set_est(u, 5000);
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
      all_ok = all_ok && n > 60 && n <= 200 && std::strstr(buf, "REJECTED") == buf && std::strstr(buf, "nothing written") != nullptr && std::strstr(buf, "guarded start") != nullptr;   // ED-01: the pointer reads "guarded start" (was "guarded Gentle or Free Power start": no room in 119 characters)
      for (size_t i = 0; i < n; i++) all_ok = all_ok && (unsigned char) buf[i] >= 32 && (unsigned char) buf[i] <= 126;
    }
    check("FW2 (b): every owner text is plain ASCII, at most 200 characters, starts with REJECTED, says nothing was written and names the guarded start", all_ok);
    // ED-01 (part F, H2-ED-01): the Home Assistant TOU editor keeps only the FIRST 120 characters of the firmware's result (fw_result[:120]); a sentence of 166 to 199 characters (the FW2 and FW4 texts) was read cut off
    // mid-word. Every text of every reason, of the whole apply and of a refused step (bit 7), and the mode change, must fit: at most 119 characters, so the cut keeps ALL of it.
    {
      const uint8_t rs[] = {R_RAISE_CT_UNTRUSTED, R_RAISE_NO_HEADROOM, R_F4_LATCHED, kReasonBusBusy, kEditorModeChange};
      bool fits = true, whole = true, ends_ok = true, step_ok = true, plain_ok = true;
      size_t longest = 0;
      for (uint8_t r0 : rs) {
        for (int st = 0; st < 2; st++) {
          const uint8_t coded = (uint8_t) (r0 | (st ? 0x80u : 0u));
          r1_editor_hold_text(coded, buf, sizeof(buf));
          const size_t n = std::strlen(buf);
          if (n > longest) longest = n;
          fits = fits && n >= 60 && n <= 119;
          whole = whole && std::strlen(std::string(buf).substr(0, 120).c_str()) == n;
          ends_ok = ends_ok && buf[n - 1] != ' ' && buf[n - 1] != ';' && buf[n - 1] != '(';
          if (r0 != kEditorModeChange) {
            step_ok = step_ok && ((std::strstr(buf, "a step of this apply") != nullptr) == (st == 1));
            plain_ok = plain_ok && std::strstr(buf, "raises grid charging on a running slot (") != nullptr && std::strstr(buf, "); nothing written") != nullptr;
          } else {
            plain_ok = plain_ok && std::strstr(buf, "mode of a running slot") != nullptr;
          }
        }
      }
      check("ED-01: every refusal text (four reasons, the whole apply and a refused step, and the mode change) is at most 119 characters, so the editor's first-120-characters copy keeps ALL of it (166 to 199 characters on 534374d: the harness FAILS this check there)", fits && whole);
      check("ED-01: ... none ends in the middle of a phrase, a refused step says so and the others do not, and every text keeps what it raises (or the mode), the reason in brackets and nothing written", ends_ok && step_ok && plain_ok);
      check("ED-01: ... the longest of the ten texts is the mode change, at most 119 characters (measured 119)", longest <= 119 && longest >= 110);
    }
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

// -----------------------------------------------------------------------------------------------------------------------------------------------
// Round 3 (FW3, coordinator decision D4, owner direction 6): the MANUAL Sync Inverter Clock is not an unguarded route to grid charging. The sync writes the NTP time into the inverter, whose clock decides
// which TOU slot runs: refused when it would make a Grid charge slot live (runs, or starts within 300 s) that is not live now; a sync that changes no Grid slot state or only stops one stays allowed.
// -----------------------------------------------------------------------------------------------------------------------------------------------
// a sync evaluated on the world's table: the NTP time of day is minute:second, the inverter clock was read with the offset diff_s a moment ago (read = false: it was never read)
static bool sync_at(World &w, uint16_t minute, uint8_t second, int32_t diff_s, bool read = true) {
  fill_slot_table(w, minute, second);
  w.rt.inv_clock_have = false;
  if (read) r1_note_inverter_clock(w.rt, w.now, diff_s);
  return r1_sync_hold(w.rt, w.f);
}

// an independent model of "slot i is live at the time of day t_sec": the slot runs from its start to the start of the next slot (the last wraps to the first, a zero-length slot covers nothing), and a slot
// that starts within 300 s counts too
static bool model_live(const uint16_t *times, int i, int t_sec) {
  const int s = ((times[i] / 100) * 60 + times[i] % 100) * 60;
  const int e = ((times[(i + 1) % 6] / 100) * 60 + times[(i + 1) % 6] % 100) * 60;
  bool running = false;
  if (e > s) running = t_sec >= s && t_sec < e;
  else if (e < s) running = t_sec >= s || t_sec < e;
  if (running) return true;
  const int d = ((s - t_sec) % 86400 + 86400) % 86400;
  return d != 0 && d <= 300;
}

// the mask of the Grid slots the sync would make live (independent model)
static int model_sync_fresh(const uint16_t *times, const uint16_t *src, int t_after, int diff_s) {
  const int t_before = (((t_after + diff_s) % 86400) + 86400) % 86400;
  int m = 0;
  for (int i = 0; i < 6; i++) {
    if ((src[i] & 1u) != 0 && model_live(times, i, t_after) && !model_live(times, i, t_before)) m |= 1 << i;
  }
  return m;
}

static void s_fw3_sync_guard() {
  static World w;
  editor_world(w, 90);  // slots start 01:00, 02:00 .. 06:00; only slot 1 has a Grid source; register 232 bit 0 set
  check("FW3 (a): the table of the tests: slot 1 (01:00 to 02:00) is the only Grid slot", w.f.slot_table_ok && w.f.slot_source[0] == 1 && w.f.slot_source[1] == 0 && w.f.slot_time[0] == 100 && (w.f.reg232 & 1u) != 0);
  // the NTP time is 01:30:00, slot 1 runs at the corrected time
  const uint32_t ev0 = w.rt.ev_seq;
  check("FW3 (a): an inverter that agrees (offset 0) and one a few seconds out: the same Grid slot runs before and after: ALLOWED, no event", !sync_at(w, 90, 0, 0) && !sync_at(w, 90, 0, 20) && !sync_at(w, 90, 0, -20) && w.rt.ev_seq == ev0 && !w.rt.sync_held);
  check("FW3 (a) golden: the inverter is an hour BEHIND (00:30; slot 1 starts in 30 min): the sync would make slot 1 run: REFUSED, reason SH_WOULD_RUN, slot 1 named", sync_at(w, 90, 0, -3600) && w.rt.sync_held && w.rt.sync_reason == SH_WOULD_RUN && w.rt.sync_slots == 0x01);
  check("FW3 (a): ... the refusal is ONE event line: kind SYNC, reason GRID_SLOT_WOULD_RUN, result REFUSED, the offset and 'nothing written'", w.rt.ev_seq == ev0 + 1 && std::strstr(w.rt.last_event, ";k=SYNC;r=GRID_SLOT_WOULD_RUN;x=REFUSED;d=") != nullptr && std::strstr(w.rt.last_event, "offset -3600 s") != nullptr && std::strstr(w.rt.last_event, "nothing written") != nullptr && std::strstr(w.rt.last_event, "slot 1 ") != nullptr);
  // the start margin: 300 s inclusive, on the inverter's side (before)
  check("FW3 (a) golden: the inverter at 01:00:00 (offset -1800 s: slot 1 has just started) is live before: ALLOWED", !sync_at(w, 90, 0, -1800));
  check("FW3 (a) golden: the inverter at 00:59:59 (offset -1801 s: slot 1 starts in 1 s) is live before (the margin): ALLOWED", !sync_at(w, 90, 0, -1801));
  check("FW3 (a) golden: the inverter at 00:55:00 (offset -2100 s: slot 1 starts in exactly 300 s) is live before (inclusive): ALLOWED", !sync_at(w, 90, 0, -2100));
  check("FW3 (a) golden: the inverter at 00:54:59 (offset -2101 s: 301 s before the start) is not live before: REFUSED", sync_at(w, 90, 0, -2101) && w.rt.sync_reason == SH_WOULD_RUN && w.rt.sync_slots == 0x01);
  // the end of the slot on the inverter's side: a clock that is AHEAD
  check("FW3 (a) golden: the inverter at 01:59:59 (offset +1799 s) still runs slot 1 before: ALLOWED", !sync_at(w, 90, 0, 1799));
  check("FW3 (a) golden: the inverter at 02:00:00 (offset +1800 s): slot 1 is over, slot 2 (no Grid source) runs: the sync would make slot 1 run: REFUSED", sync_at(w, 90, 0, 1800) && w.rt.sync_reason == SH_WOULD_RUN && w.rt.sync_slots == 0x01);
  check("FW3 (a): ... an inverter hours ahead (+2 h) or hours behind (-12 h) is refused too", sync_at(w, 90, 0, 7200) && sync_at(w, 90, 0, -43200) && sync_at(w, 90, 0, 43200));
  // the NTP time is 12:00: no Grid slot is live after the sync: nothing can start
  check("FW3 (b): the corrected time 12:00 has no Grid slot: ALLOWED whatever the inverter shows, also an inverter INSIDE the Grid slot (the sync only STOPS it) and an inverter clock that was never read", !sync_at(w, 720, 0, -39000) && !sync_at(w, 720, 0, -39000, false) && !sync_at(w, 720, 0, 0, false) && !sync_at(w, 720, 0, 5000));
  check("FW3 (b): ... the same for the corrected time 02:30 (slot 2 is not a Grid slot) with the inverter inside slot 1, and no event line for an allowed sync", [&]() {
    const uint32_t before = w.rt.ev_seq;
    return !sync_at(w, 150, 0, -4200) && w.rt.ev_seq == before;
  }());
  // the start margin on the NTP side (after)
  check("FW3 (b) golden: the corrected time 00:54:59 (slot 1 starts in 301 s) is not live after: ALLOWED even with an inverter clock never read", !sync_at(w, 54, 59, 0, false) && !sync_at(w, 54, 59, -3000, false));
  check("FW3 (b) golden: the corrected time 00:55:00 (exactly 300 s) is live after: an inverter clock NEVER read refuses (SH_CLOCK_UNKNOWN, the slot named)", sync_at(w, 55, 0, 0, false) && w.rt.sync_reason == SH_CLOCK_UNKNOWN && w.rt.sync_slots == 0x01 && std::strstr(w.rt.last_event, ";k=SYNC;r=INVERTER_CLOCK_UNKNOWN;x=REFUSED;") != nullptr);
  check("FW3 (b): ... with an inverter that agrees (offset 0) the same time is ALLOWED (nothing changes), with one an hour behind it is REFUSED", !sync_at(w, 55, 0, 0) && sync_at(w, 55, 0, -3600) && w.rt.sync_reason == SH_WOULD_RUN);
  // the freshness of the inverter clock reading
  w.rt.inv_clock_have = false;
  r1_note_inverter_clock(w.rt, 100000, 0);
  check("FW3 (c): a reading is fresh for 90 s (inclusive), 90.001 s old it is not", r1_inverter_clock_fresh(w.rt, 190000) && !r1_inverter_clock_fresh(w.rt, 190001));
  check("FW3 (c): a reading taken after the last 1 s tick (the tick's clock trails it) is not old: up to 5 s ahead (inclusive), not 5.001 s", r1_inverter_clock_fresh(w.rt, 99500) && r1_inverter_clock_fresh(w.rt, 100000) && r1_inverter_clock_fresh(w.rt, 95000) && !r1_inverter_clock_fresh(w.rt, 94999));
  check("FW3 (c): a reading 30 days old (the signed age wrapped negative) is NOT fresh, nor is one 25 days old; across the uptime wrap the age is still exact (90.000 s fresh, 90.001 s not)", [&]() {
    static R1Runtime x;
    x = R1Runtime{};
    r1_note_inverter_clock(x, 1000, 0);
    const uint32_t d30 = 30u * 86400u * 1000u;
    const uint32_t d25 = 25u * 86400u * 1000u;
    const bool stale30 = !r1_inverter_clock_fresh(x, 1000u + d30);
    const bool stale25 = !r1_inverter_clock_fresh(x, 1000u + d25);
    r1_note_inverter_clock(x, 0xFFFFFFFFu - 40000u, 0);
    return stale30 && stale25 && r1_inverter_clock_fresh(x, 49999u) && !r1_inverter_clock_fresh(x, 50000u);
  }());
  check("FW3 (c): a reading never taken (uptime 0) or reported invalid is not usable, and an invalid report after a valid one withdraws it", [&]() {
    static R1Runtime x;
    x = R1Runtime{};
    const bool none = !r1_inverter_clock_fresh(x, 5000);
    r1_note_inverter_clock(x, 0, 0);
    const bool zero = !r1_inverter_clock_fresh(x, 5000);
    r1_note_inverter_clock(x, 4000, 10);
    const bool ok = r1_inverter_clock_fresh(x, 5000);
    r1_note_inverter_clock_invalid(x);
    return none && zero && ok && !r1_inverter_clock_fresh(x, 5000);
  }());
  check("FW3 (c): an offset beyond 12 hours is not a clock reading (43200 s is the largest), at the reading and in the decision", [&]() {
    static R1Runtime x;
    x = R1Runtime{};
    r1_note_inverter_clock(x, 4000, 43200);
    const bool in43200 = r1_inverter_clock_fresh(x, 5000);
    r1_note_inverter_clock(x, 4000, 43201);
    const bool out_hi = !r1_inverter_clock_fresh(x, 5000);
    r1_note_inverter_clock(x, 4000, -43200);
    const bool in_lo = r1_inverter_clock_fresh(x, 5000);
    r1_note_inverter_clock(x, 4000, -43201);
    const bool out_lo = !r1_inverter_clock_fresh(x, 5000);
    fill_slot_table(w, 90, 0);
    return in43200 && out_hi && in_lo && out_lo && r1_sync_plan(w.f, true, 43201).reason == SH_CLOCK_UNKNOWN && r1_sync_plan(w.f, true, -43201).reason == SH_CLOCK_UNKNOWN && r1_sync_plan(w.f, true, 43200).reason == SH_WOULD_RUN;
  }());
  // a reading that is 91 s old at the press: the same as never read
  fill_slot_table(w, 90, 0);
  w.rt.inv_clock_have = false;
  r1_note_inverter_clock(w.rt, w.now - 91000, 0);
  check("FW3 (c): a reading 91 s old does not allow a sync that would be live after (REFUSED, SH_CLOCK_UNKNOWN), one 90 s old does (offset 0: nothing changes)", r1_sync_hold(w.rt, w.f) && w.rt.sync_reason == SH_CLOCK_UNKNOWN && [&]() {
    w.rt.inv_clock_have = false;
    r1_note_inverter_clock(w.rt, w.now - 90000, 0);
    return !r1_sync_hold(w.rt, w.f);
  }());
  // the midnight wrap: slot 1 runs 23:30 to 00:30 (Grid), slot 4 runs 04:00 to 05:00 (Grid)
  static World m;
  editor_world(m, 0);
  const uint16_t mt[6] = {2330, 30, 100, 400, 500, 600};
  const uint16_t ms[6] = {1, 0, 0, 1, 0, 0};
  for (int i = 0; i < 6; i++) {
    m.reg[250 + i] = mt[i];
    m.reg[274 + i] = ms[i];
  }
  check("FW3 (d) golden (midnight wrap): NTP 00:03, the inverter at 23:58 of the day before (offset -300 s): slot 1 runs before and after: ALLOWED", !sync_at(m, 3, 0, -300));
  check("FW3 (d) golden: ... the inverter at 23:03 (offset -3600 s: slot 1 starts in 27 min): REFUSED, slot 1", sync_at(m, 3, 0, -3600) && m.rt.sync_reason == SH_WOULD_RUN && m.rt.sync_slots == 0x01);
  check("FW3 (d) golden: NTP 23:58, the inverter at 00:03 of the day after (offset +300 s): slot 1 runs before and after: ALLOWED", !sync_at(m, 23 * 60 + 58, 0, 300));
  check("FW3 (d) golden: ... the inverter at 00:58 (offset +3600 s: slot 1 is over, slot 2 runs): REFUSED", sync_at(m, 23 * 60 + 58, 0, 3600) && m.rt.sync_reason == SH_WOULD_RUN && m.rt.sync_slots == 0x01);
  check("FW3 (d) golden: NTP 00:02, the inverter 12 hours out (offset +43200 s and -43200 s: 12:02): REFUSED both ways (the offset wraps over midnight)", sync_at(m, 2, 0, 43200) && sync_at(m, 2, 0, -43200));
  check("FW3 (d) golden: NTP 00:40 (slot 2 runs, no Grid source; slot 1 ended 10 minutes ago): nothing can start: ALLOWED with the inverter inside slot 1 or never read", !sync_at(m, 40, 0, -1800) && !sync_at(m, 40, 0, 0, false));
  check("FW3 (d) golden: NTP 23:25:00 (slot 1 starts in exactly 300 s: live after), the inverter at 22:00 (offset -5100 s): REFUSED; the inverter at 23:25 (offset 0): ALLOWED", sync_at(m, 23 * 60 + 25, 0, -5100) && !sync_at(m, 23 * 60 + 25, 0, 0));
  check("FW3 (d) golden: NTP 23:25:00, the inverter at 23:24:59 (offset -1 s; 301 s before the start, not live): the sync would make slot 1 live: REFUSED; at 23:25:01 (offset +1 s) ALLOWED", sync_at(m, 23 * 60 + 25, 0, -1) && m.rt.sync_reason == SH_WOULD_RUN && !sync_at(m, 23 * 60 + 25, 0, 1));
  check("FW3 (d) golden: NTP 04:30 (inside slot 4, the second Grid slot), the inverter at 23:40 inside slot 1 (offset -17400 s): the sync moves it from one Grid slot INTO ANOTHER: REFUSED, slot 4 named; the inverter at 04:40 inside slot 4 (offset +600 s): ALLOWED", sync_at(m, 270, 0, -17400) && m.rt.sync_slots == 0x08 && !sync_at(m, 270, 0, 600));
  // a stop and a change of one Grid slot into another
  check("FW3 (d): a sync that only STOPS a running Grid slot is allowed (NTP 05:30, the inverter at 04:30 inside slot 4: slot 4 is over after the sync)", !sync_at(m, 330, 0, -3600));
  // facts that cannot be trusted
  static World u;
  editor_world(u, 90);
  u.f.slot_table_ok = false;
  check("FW3 (e): an untrusted slot table (a stale poll cache, no trusted clock) REFUSES (SH_TABLE_UNKNOWN), whatever the inverter shows, even when register 232 reads off", [&]() {
    r1_note_inverter_clock(u.rt, u.now, 0);
    const bool a = r1_sync_hold(u.rt, u.f) && u.rt.sync_reason == SH_TABLE_UNKNOWN && u.rt.sync_slots == 0 && std::strstr(u.rt.last_event, ";k=SYNC;r=SLOT_TABLE_UNKNOWN;x=REFUSED;") != nullptr;
    u.f.reg232 = 0;
    const bool b = r1_sync_hold(u.rt, u.f) && u.rt.sync_reason == SH_TABLE_UNKNOWN;
    u.f.reg232 = 1;
    return a && b;
  }());
  u.f.slot_table_ok = true;
  check("FW3 (e): a slot time that is not an HHMM (2500, 1260) or a minute 1440 or a second 60 REFUSES (the live mask would count every slot live before AND after: it must not read as 'nothing changes')", [&]() {
    bool ok = true;
    const uint16_t bad[2] = {2500, 1260};
    for (uint16_t b : bad) {
      u.f.slot_time[4] = b;
      ok = ok && r1_sync_plan(u.f, true, 0).reason == SH_TABLE_UNKNOWN;
    }
    u.f.slot_time[4] = 500;
    u.f.minute_of_day = 1440;
    ok = ok && r1_sync_plan(u.f, true, 0).reason == SH_TABLE_UNKNOWN;
    u.f.minute_of_day = 90;
    u.f.second_of_minute = 60;
    ok = ok && r1_sync_plan(u.f, true, 0).reason == SH_TABLE_UNKNOWN;
    u.f.second_of_minute = 0;
    return ok && r1_sync_plan(u.f, true, 0).reason == SH_NONE;
  }());
  u.f.reg232 = 0;
  check("FW3 (e): register 232 bit 0 off (a trusted table): no grid charge can run before or after: ALLOWED even into a Grid slot and with the clock never read", r1_sync_plan(u.f, true, -3600).reason == SH_NONE && r1_sync_plan(u.f, false, 0).reason == SH_NONE);
  u.f.reg232 = 0x0002;
  check("FW3 (e): ... only bit 0 is the global grid charge enable (bit 1 alone does not enable it)", r1_sync_plan(u.f, true, -3600).reason == SH_NONE);
  u.f.reg232 = 3;
  check("FW3 (e): ... and with bit 0 set (232 = 3) the same sync is refused", r1_sync_plan(u.f, true, -3600).reason == SH_WOULD_RUN);
  u.f.reg232 = 1;
  u.f.slot_source[0] = 2;  // Generator only
  check("FW3 (e): a slot whose source is Generator only (bit 1, no Grid bit) is no grid charge: ALLOWED", r1_sync_plan(u.f, true, -3600).reason == SH_NONE);
  u.f.slot_source[0] = 3;  // Grid + Generator
  check("FW3 (e): a slot whose source is Grid + Generator is a Grid slot: REFUSED", r1_sync_plan(u.f, true, -3600).reason == SH_WOULD_RUN);
  u.f.slot_source[0] = 0;
  check("FW3 (e): a slot with no source at all is no grid charge: ALLOWED", r1_sync_plan(u.f, true, -3600).reason == SH_NONE);
  // the mark and the counters
  static World h;
  editor_world(h, 90);
  const uint32_t e0 = h.rt.ev_seq;
  check("FW3 (f): a refusal sets the mark once (take_hold hands it over ONCE and clears it)", sync_at(h, 90, 0, -3600) && r1_sync_take_hold(h.rt) && !r1_sync_take_hold(h.rt));
  sync_at(h, 90, 0, -3600);
  check("FW3 (f): a later allowed evaluation clears the mark, the reason and the slots: a stale mark never reaches the refusal text", !sync_at(h, 90, 0, 0) && !h.rt.sync_held && h.rt.sync_reason == SH_NONE && h.rt.sync_slots == 0 && !r1_sync_take_hold(h.rt));
  check("FW3 (f): two refusals are two event lines (no event for the allowed ones)", h.rt.ev_seq == e0 + 2);
  // the owner texts
  {
    char buf[201];
    bool all_ok = true;
    const uint8_t reasons[] = {SH_WOULD_RUN, SH_CLOCK_UNKNOWN, SH_TABLE_UNKNOWN};
    const uint8_t masks[] = {0x01, 0x3F, 0x24};
    for (uint8_t rs : reasons) {
      for (uint8_t mk : masks) {
        r1_sync_hold_text(rs, mk, buf, sizeof(buf));
        const size_t n = std::strlen(buf);
        all_ok = all_ok && n > 80 && n <= 200 && std::strstr(buf, "Manual sync REFUSED - ") == buf && std::strstr(buf, "nothing written") != nullptr;
        for (size_t i = 0; i < n; i++) all_ok = all_ok && (unsigned char) buf[i] >= 32 && (unsigned char) buf[i] <= 126;
      }
    }
    check("FW3 (g): every owner text is plain ASCII, at most 200 characters (with all six slots named), starts with the legacy prefix 'Manual sync REFUSED - ' and says nothing was written", all_ok);
    r1_sync_hold_text(SH_WOULD_RUN, 0x05, buf, sizeof(buf));
    check("FW5-11 (was FW3 (g)): the would-run text names the slots, says that the AUTOMATIC clock correction can still change the clock, and names the guarded start", std::strstr(buf, "grid charge slot 1,3, not running now") != nullptr && std::strstr(buf, "Automatic clock correction can still change it") != nullptr && std::strstr(buf, "guarded start") != nullptr);
    r1_sync_hold_text(SH_WOULD_RUN, 0x3F, buf, sizeof(buf));
    check("FW5-11: ... with all six slots named the text still fits 200 characters whole (it ends with the pointer, nothing cut)", std::strlen(buf) <= 200 && std::strlen(buf) > 150 && std::strstr(buf, "slot 1,2,3,4,5,6,") != nullptr && std::strcmp(buf + std::strlen(buf) - 17, "the guarded start") == 0);
    r1_sync_hold_text(SH_CLOCK_UNKNOWN, 0x01, buf, sizeof(buf));
    check("FW3 (g): the clock text says the inverter clock was not read in the last 90 s and to try again", std::strstr(buf, "inverter clock was not read in the last 90 s") != nullptr && std::strstr(buf, "try again in a minute") != nullptr);
    r1_sync_hold_text(SH_TABLE_UNKNOWN, 0x00, buf, sizeof(buf));
    check("FW3 (g): the schedule text says the inverter's charge schedule was not read in the last 90 s and to try again", std::strstr(buf, "charge schedule was not read in the last 90 s") != nullptr && std::strstr(buf, "try again in a minute") != nullptr);
    char tiny[40];
    r1_sync_hold_text(SH_WOULD_RUN, 0x3F, tiny, sizeof(tiny));
    check("FW3 (g): a small buffer is cut, never overrun (the text always ends in a NUL inside it)", std::strlen(tiny) < sizeof(tiny));
  }
  // property: the decision equals an independent model over three tables, times of day in 331 s steps plus every slot boundary (+-301, +-300, +-299, +-61, +-60, +-1, 0 and +59 s) and offsets in 601 s steps plus the boundary offsets
  {
    static World p;
    editor_world(p, 90);
    const uint16_t tables[3][6] = {{100, 200, 300, 400, 500, 600}, {2330, 30, 100, 400, 500, 600}, {100, 100, 300, 2200, 500, 600}};
    const uint16_t sources[3][6] = {{1, 0, 0, 0, 0, 0}, {1, 0, 0, 1, 0, 0}, {1, 1, 0, 1, 0, 2}};
    long evaluated = 0, refused = 0, bad = 0;
    for (int tb = 0; tb < 3; tb++) {
      for (int i = 0; i < 6; i++) {
        p.reg[250 + i] = tables[tb][i];
        p.reg[274 + i] = sources[tb][i];
      }
      std::vector<int> times;
      for (int t = 0; t < 86400; t += 331) times.push_back(t);
      for (int i = 0; i < 6; i++) {
        const int s = ((tables[tb][i] / 100) * 60 + tables[tb][i] % 100) * 60;
        for (int dt : {-301, -300, -299, -61, -60, -1, 0, 1, 59, 60, 61}) times.push_back(((s + dt) % 86400 + 86400) % 86400);
      }
      std::vector<int> diffs;
      for (int d = -43200; d <= 43200; d += 601) diffs.push_back(d);
      for (int d : {-43200, -43199, -3600, -2101, -2100, -2099, -301, -300, -299, -1, 0, 1, 299, 300, 301, 1799, 1800, 1801, 3600, 43199, 43200}) diffs.push_back(d);
      for (int t : times) {
        fill_slot_table(p, (uint16_t) (t / 60), (uint8_t) (t % 60));
        for (int d : diffs) {
          const SyncPlan pl = r1_sync_plan(p.f, true, d);
          const int want = model_sync_fresh(tables[tb], sources[tb], t, d);
          evaluated++;
          if (pl.reason == SH_WOULD_RUN) refused++;
          if ((want != 0) != (pl.reason == SH_WOULD_RUN) || (want != 0 && pl.slots != (uint8_t) want) || (want == 0 && pl.reason != SH_NONE)) bad++;
          // with the clock never read the decision is SH_CLOCK_UNKNOWN exactly when a Grid slot is live after, else SH_NONE
          const SyncPlan pu = r1_sync_plan(p.f, false, d);
          int after = 0;
          for (int i = 0; i < 6; i++) {
            if ((sources[tb][i] & 1u) != 0 && model_live(tables[tb], i, t)) after |= 1 << i;
          }
          if ((after != 0) != (pu.reason == SH_CLOCK_UNKNOWN) || (after == 0 && pu.reason != SH_NONE) || (after != 0 && pu.slots != (uint8_t) after)) bad++;
          // an offset of 0 changes nothing: never refused
          if (d == 0 && pl.reason != SH_NONE) bad++;
        }
      }
    }
    check("FW3 (h) property: the decision equals the independent model on every (time, offset) of three tables (a normal one, one with a Grid slot over midnight and two Grid slots, one with a zero-length slot and a Generator-only slot): zero differences", bad == 0 && evaluated > 100000 && refused > 3000);
  }
  // the pure decision ignores the runtime's own state: a refusal needs no lease, and the legacy N8 refusal (a lease, an owed stop, the latch) is a separate question asked first
  {
    static World x;
    editor_world(x, 90);
    check("FW3 (i): the guard is independent of r1_sync_blocked (N8): with nothing open and no latch the legacy question is 'not blocked' while the new guard refuses", !r1_sync_blocked(x.rt, x.f) && sync_at(x, 90, 0, -3600));
    x.f.obligation_open = true;
    check("FW3 (i): ... and with a lease open the legacy refusal holds (the guard is then never asked by the button)", r1_sync_blocked(x.rt, x.f));
  }
}

// -----------------------------------------------------------------------------------------------------------------------------------------------
// Round 4 (FW4, independent verification of 15 Dec 2026, VERIFY_FW_419a49e_opus.md): the scenarios of FW4-01 .. FW4-13
// -----------------------------------------------------------------------------------------------------------------------------------------------
static bool readiness_token_is(const World &w, const char *token) { return readiness_has(w, token); }

// FW4-01 (VA-spec F1, VA-break F1): an F4 run in a terminal HOLD that clears a Grid tick which a verified restore put back must not leave the verified result standing
static void s_fw4_hold_reclass() {
  static World w;
  init(w, true, true, 60, 0x0001);
  w.f.tickable_mask = 63;
  tick(w, 3);
  r1_stop_grid_charging(w.rt, w.f, "OWNER_STOP");
  tick(w, 40);
  w.f.obligation_open = false;
  uint8_t refusal = 0;
  uint8_t r = r1_recovery_execute(w.rt, w.f, "RESTORE_PROFILE", "", "RESTORE 1", &refusal);
  tick(w, 120);
  check("FW4-01 (watch path): the owner's restore verified: APPLIED_VERIFIED, slot 1 ticked again, 230 back at 185 A, the episode held", r == EX_OK && w.rt.urm.rec.result == RE_APPLIED_VERIFIED && w.reg[274] == 1 && w.reg[230] == 185 && w.rt.urm.stage == UST_HOLD);
  w.f.import_latest_w = 12500;
  w.f.import_mean30_w = 12500;
  tick(w, 60);
  w.f.import_latest_w = 1500;
  w.f.import_mean30_w = 1500;
  tick(w, 30);
  check("FW4-01 (watch path): a breach caught by the post-raise watch ran F4 in HOLD and cleared the restored Grid tick again", w.reg[274] == 0 && w.rt.urm.f4.runs >= 2 && w.rt.urm.stage == UST_HOLD);
  check("FW4-01 (watch path): the result is CLASSIFIED AGAIN from a fresh read (only a raise is owed: PROTECTED_ONLY_BLOCKED_RAISE), it no longer says APPLIED_VERIFIED (419a49e kept it)", w.rt.urm.rec.result == RE_PROTECTED_ONLY_BLOCKED_RAISE && w.rt.urm.hold_reclass == 1);
  tick(w, 700);
  check("FW4-01: readiness does NOT read READY while the poll cache (still saying MATCH: it is older than the F4 run) has not completed two polls since it", readiness_token_is(w, "RESULT_NOT_VERIFIED") && !readiness_token_is(w, "READY"));
  r = r1_recovery_execute(w.rt, w.f, "REACTIVATE", "", "REACTIVATE 1", &refusal);
  check("FW4-01: ... and REACTIVATE is refused (NOT_READY) while the live registers are not known to match the saved profile (419a49e accepted it and cleared the latch with slot 1 off)", r == EX_REFUSED && refusal == URF_NOT_READY && urm_latch(w.rt.urm));
  w.f.poll_seq = 1;
  tick(w, 2);
  check("FW4-01: ... one completed poll is not enough (the poll in flight when F4 wrote may still carry the old words): still not ready", readiness_token_is(w, "RESULT_NOT_VERIFIED") && w.rt.match_wait);
  w.f.poll_seq = 2;
  w.f.profile_live_match = false;  // two polls later the cache shows the truth: slot 1 is not ticked
  tick(w, 3);
  check("FW4-01: ... and after the polls it still reads RESULT_NOT_VERIFIED: the live registers do NOT match the profile", readiness_token_is(w, "RESULT_NOT_VERIFIED"));
  r = r1_recovery_execute(w.rt, w.f, "RESTORE_PROFILE", "", "RESTORE 1", &refusal);
  check("FW4-01: RESTORE_PROFILE is accepted again from the held episode (the way back)", r == EX_OK);
  tick(w, 120);
  check("FW4-01: ... it re-ticks slot 1 through the gate and verifies: APPLIED_VERIFIED again", w.reg[274] == 1 && w.rt.urm.rec.result == RE_APPLIED_VERIFIED && w.rt.urm.stage == UST_HOLD);
  w.f.poll_seq = 4;
  w.f.profile_live_match = true;
  tick(w, 700);
  check("FW4-01: ... the cache then matches and the readiness is READY", readiness_token_is(w, "READY"));
  r = r1_recovery_execute(w.rt, w.f, "REACTIVATE", "", "REACTIVATE 1", &refusal);
  check("FW4-01: ... and REACTIVATE clears the latch", r == EX_OK && !urm_latch(w.rt.urm));
  tick(w, 3);
  check("FW4-01: ... and the barrier of the episode ends with it (a later episode starts without one)", !w.rt.match_wait);

  // the reboot path: the record says APPLIED_VERIFIED, slot 1 is ticked as the restore left it; the boot re-asserts R1 and clears it
  static World b;
  init(b, true, false, 185, 0x0001);
  RecoveryRecordV2 rec = recovery_v2_clear_record(4, 0);
  rec.state = RS_LATCHED_COMPLETE;
  rec.reason = RR_OWNER_STOP;
  rec.result = RE_APPLIED_VERIFIED;
  rec.flags = (uint8_t) kFlagApplyCommitted;
  rec.f4_slots = 1;
  rec.profile_generation = 1;
  rec.profile_binding = make_profile(1).binding;
  rec.from_244 = 2;
  rec.from_230 = 185;
  rec.from_232 = 1;
  for (int i = 0; i < 6; i++) {
    rec.from_256_261[i] = 4000;
    rec.from_268_279[i] = (uint16_t) (i == 0 ? 100 : 5);
    rec.from_268_279[6 + i] = (uint16_t) (i == 0 ? 1 : 0);
  }
  rec = seal_recovery_v2(rec);
  b.rt = R1Runtime{};
  R1BootIn bi;
  bi.rec_load = RL_OK;
  bi.rec = rec;
  r1_boot(b.rt, b.f, bi);
  check("FW4-01 (boot path): the verified record is accepted at boot (APPLIED_VERIFIED, latch held)", b.rt.urm.rec.result == RE_APPLIED_VERIFIED && urm_latch(b.rt.urm));
  tick(b, 30);
  check("FW4-01 (boot path): the boot re-asserted R1 and cleared the restored tick, and the result is classified again (PROTECTED_ONLY_BLOCKED_RAISE), the stage is HOLD", b.reg[274] == 0 && b.rt.urm.rec.result == RE_PROTECTED_ONLY_BLOCKED_RAISE && b.rt.urm.stage == UST_HOLD && b.rt.urm.hold_reclass == 1);
  b.f.profile_live_match = false;
  tick(b, 700);
  check("FW4-01 (boot path): a verified RESULT with a live state that does not match is NOT ready (the readiness needs the live match, not the verdict of the record alone)", readiness_token_is(b, "RESULT_NOT_VERIFIED"));

  // an F4 run that clears nothing leaves the verified result standing
  static World c;
  init(c, true, false, 185, 0x0000);
  c.rt = R1Runtime{};
  R1BootIn ci;
  ci.rec_load = RL_OK;
  ci.rec = rec;
  r1_boot(c.rt, c.f, ci);
  tick(c, 30);
  check("FW4-01: an F4 run in HOLD that cleared no Grid bit changes no register: the verified result stands and nothing is read again", c.rt.urm.rec.result == RE_APPLIED_VERIFIED && c.rt.urm.stage == UST_HOLD && c.rt.urm.hold_reclass == 0 && c.rt.urm.f4.run_slots == 0);
  c.f.profile_live_match = false;
  tick(c, 700);
  check("FW4-01: ... but even then the readiness needs the live match (RESULT_NOT_VERIFIED while the cache does not match)", readiness_token_is(c, "RESULT_NOT_VERIFIED"));
  c.f.profile_live_match = true;
  tick(c, 2);
  check("FW4-01: ... and with the match, no barrier and the verified result it does not read RESULT_NOT_VERIFIED", !readiness_token_is(c, "RESULT_NOT_VERIFIED"));
}

// FW4-12 (VA-spec F4): no stale resume flag after a run, and none at an owner restore
static void s_fw4_resuming_flag() {
  UrmMachine m;
  UrmEnv e;
  m.resuming = true;
  m.stage = UST_FINAL_READ;
  urm_finish(m, RE_PROTECTED_COMPLETE, 0, e);
  check("FW4-12: a run that finished (urm_finish) leaves no resume flag behind (PROTECT_ONLY never resumes a restore)", !m.resuming && m.stage == UST_HOLD);
  static World w;
  init(w, true, true, 60, 0x0001);
  tick(w, 3);
  r1_stop_grid_charging(w.rt, w.f, "OWNER_STOP");
  tick(w, 40);
  w.f.obligation_open = false;
  check("FW4-12: the episode is held (positive control)", w.rt.urm.stage == UST_HOLD);
  w.rt.urm.resuming = true;  // what a reboot in PROTECT_ONLY used to leave behind
  uint8_t refusal = 0;
  const uint8_t r = r1_recovery_execute(w.rt, w.f, "RESTORE_PROFILE", "", "RESTORE 1", &refusal);
  check("FW4-12: an owner restore starts clean: the stale resume flag is cleared (the resume test would otherwise run against the FROM it just captured)", r == EX_OK && !w.rt.urm.resuming);
}

// FW4-02 (VB-break-01, VB-spec-02): the battery that covers the house load stops discharging when a step starts or resumes charging
static void s_fw4_battery_discharge() {
  static World w;
  editor_world(w, 90);
  w.reg[274] = 0;
  w.f.slot_source[0] = 0;
  r1_slot_facts_apply(w.f);
  set_est(w, 0);
  w.f.batt_discharge_w = 4000;  // evening: the battery covers a 4 kW house, the CT reads about 0
  check("FW4-02: ticking Grid on the running slot with the CT at 0 W and the battery covering 4 kW is HELD (the real import would be 4000 + 8985): on 419a49e this was allowed at an estimate of 0 W", ed_hold(w, 0, 100, 200, 3000, 80, true) && w.rt.editor_reason == R_RAISE_NO_HEADROOM && !w.rt.editor_raise_pending);
  w.f.batt_discharge_w = 1515;
  check("FW4-02 golden: ... at a discharge of 1515 W (0 + 1515 + 8985 + 500 = 11000) it is ALLOWED, the watch is owed", !ed_hold(w, 0, 100, 200, 3000, 80, true) && w.rt.editor_raise_pending);
  w.f.batt_discharge_w = 1516;
  check("FW4-02 golden: ... at 1516 W it is HELD", ed_hold(w, 0, 100, 200, 3000, 80, true) && w.rt.editor_reason == R_RAISE_NO_HEADROOM);
  w.f.import_mean30_w = 0;       // the discharge is added to the mean AND to the latest sample (the estimate is the larger of the two): a latest sample above the mean counts the discharge too
  w.f.import_latest_w = 1100;
  w.f.batt_discharge_w = 500;
  check("FW4-02: the discharge is added to the latest sample as well as to the 30 s mean: latest 1100 + 500 + 8985 + 500 = 11085 is HELD (the mean alone, 500 + 8985 + 500, would fit)", ed_hold(w, 0, 100, 200, 3000, 80, true));
  w.f.import_mean30_w = 1100;
  w.f.import_latest_w = 0;
  check("FW4-02: ... and to the mean: mean 1100 + 500 + 8985 + 500 = 11085 is HELD", ed_hold(w, 0, 100, 200, 3000, 80, true));
  w.f.batt_discharge_w = 500;
  set_est(w, 1015);
  check("FW4-02 golden: the discharge ADDS to the CT estimate: 1015 W import + 500 W discharge + 8985 + 500 = 11000 fits", !ed_hold(w, 0, 100, 200, 3000, 80, true));
  set_est(w, 1016);
  check("FW4-02 golden: ... one more watt of import does not", ed_hold(w, 0, 100, 200, 3000, 80, true));
  set_est(w, 0);
  w.f.batt_discharge_w = 0;
  w.f.batt_ok = false;
  check("FW4-02: a missing or stale battery reading HOLDS the start (fail closed, R_RAISE_CT_UNTRUSTED) even with plenty of room", ed_hold(w, 0, 100, 200, 3000, 80, true) && w.rt.editor_reason == R_RAISE_CT_UNTRUSTED);
  check("FW4-02: ... a stop and a lowering are never held for it (Grid off, global enable off, nothing raised)", !ed_hold(w, 0, 100, 200, 3000, 80, false) && !ed_hold(w, 0, 100, 200, 3000, 80, true, false));
  char hb[201];
  r1_editor_hold_text(R_RAISE_CT_UNTRUSTED, hb, sizeof(hb));
  check("FW4-02: the owner text names the battery reading as well as the import reading", std::strstr(hb, "battery") != nullptr && std::strstr(hb, "not fresh") != nullptr && std::strlen(hb) <= 200);
  w.f.batt_ok = true;
  // a target raise on the running Grid slot also resumes charging
  static World t;
  editor_world(t, 90);
  set_est(t, 0);
  t.f.batt_discharge_w = 4000;
  check("FW4-02: raising the target of the running Grid slot (charging may resume at the live current) counts the discharge too: HELD", ed_hold(t, 0, 100, 200, 3000, 100, true) && t.rt.editor_reason == R_RAISE_NO_HEADROOM);
  t.f.batt_discharge_w = 0;
  check("FW4-02: ... and with the battery idle it is allowed at the same estimate", !ed_hold(t, 0, 100, 200, 3000, 100, true));
  t.f.batt_discharge_w = 4000;
  set_est(t, 5500);
  check("FW4-02: a POWER raise on a charge that already runs adds only its own difference (the battery is charging, not discharging): 5500 + 5000 + 500 = 11000 is ALLOWED with a battery reading that says 4000 W of discharge", !ed_hold(t, 0, 100, 200, 8000, 80, true));
  t.f.batt_ok = false;
  check("FW4-02: ... and a stale battery reading does not hold a power raise (the discharge is not part of its arithmetic)", !ed_hold(t, 0, 100, 200, 8000, 80, true));
  t.f.batt_ok = true;

  // the gate wrapper: the kinds that count the discharge, and the ones that do not
  static World g;
  init(g, true, false, 185, 0x0000);
  tick(g, 45);
  set_est(g, 1000);
  g.f.batt_discharge_w = 3000;
  GateIn gi;
  gi.kind = RK_RETICK_SOURCE;
  gi.live_a = 185;
  gi.grid_active = true;
  GateOut go = r1_gate(g.rt, g.f, gi);
  check("FW4-02: the gate holds a re-tick of a Grid source: 1000 + 3000 (battery) + 8985 + 500 > 11000", go.decision == GD_HOLD && go.reason == R_RAISE_NO_HEADROOM);
  g.f.batt_discharge_w = 0;
  go = r1_gate(g.rt, g.f, gi);
  check("FW4-02: ... and allows it when the battery does not discharge (1000 + 8985 + 500)", go.decision == GD_ALLOW);
  g.f.batt_discharge_w = 2000;
  set_est(g, 9000);
  gi.kind = RK_RAISE_TARGET_FLOOR;
  go = r1_gate(g.rt, g.f, gi);
  check("FW4-02: raising a discharge FLOOR takes the battery's cover away too (MEASURED 11 Dec: 20 W to 1.5 kW): 9000 + 2000 + 500 > 11000 is HELD", go.decision == GD_HOLD);
  g.f.batt_discharge_w = 0;
  go = r1_gate(g.rt, g.f, gi);
  check("FW4-02: ... and allowed with no discharge (9000 + 500)", go.decision == GD_ALLOW);
  g.f.batt_discharge_w = 5000;
  gi.kind = RK_RAISE_230;
  gi.live_a = 100;
  gi.target_a = 185;
  gi.grid_active = false;
  go = r1_gate(g.rt, g.f, gi);
  check("FW4-02: a raise of register 230 with every source off is neutral and does not count the discharge", go.decision == GD_ALLOW);
  g.f.batt_ok = false;
  gi.kind = RK_RETICK_SOURCE;
  gi.live_a = 185;
  gi.grid_active = true;
  set_est(g, 100);
  go = r1_gate(g.rt, g.f, gi);
  check("FW4-02: ... and with no battery reading a re-tick is HELD with R_RAISE_CT_UNTRUSTED", go.decision == GD_HOLD && go.reason == R_RAISE_CT_UNTRUSTED);
  g.f.batt_ok = true;
  g.f.batt_discharge_w = 0;

  // the Free Power START
  static World v;
  init(v, true, false, 185, 0x0000);
  tick(v, 45);
  set_est(v, 0);
  v.f.batt_discharge_w = 4000;
  FpStartPlan p = r1_fp_start_plan(v.rt, v.f, 8000.0f, 51.2f);
  check("FW4-02: a Free Power START at a CT estimate of 0 W with the battery covering 4 kW is REDUCED to 5200 W (8000 W as asked was granted on 419a49e: the real import would be 4000 + 8346 W)", p.reduced && p.watts == 5200 && p.amps == 102);
  v.f.batt_discharge_w = 0;
  p = r1_fp_start_plan(v.rt, v.f, 8000.0f, 51.2f);
  check("FW4-02: ... and as asked when the battery idles", !p.reduced && p.watts == 8000);
  v.f.batt_ok = false;
  p = r1_fp_start_plan(v.rt, v.f, 8000.0f, 51.2f);
  const StartOut so = r1_fp_start_check(v.rt, v.f, 8000.0f, 51.2f);
  check("FW4-02: ... a missing or stale battery reading grants NOTHING and the START is refused with R_START_CT_UNTRUSTED (the told reason), nothing granted", p.watts == 0 && so.reason == R_START_CT_UNTRUSTED && v.rt.fp_granted_w == 0);
  v.f.batt_ok = true;

  // the URM restore: the re-tick of the owner's RESTORE_PROFILE
  // FW5-01 (round 5, part G review VC-02 / F1): FW4 held this re-tick while the battery covered the house load. The re-tick is only planned for a TICKABLE slot (not running, at least 300 s from its start and from its end), where
  // ticking cannot stop the battery now: an evening restore with a 2 to 3 kW load covered by the battery (CT about 0) was held up to the 21,600 s bound and ended BLOCKED_HEADROOM, the night charge was lost (probe P4). The
  // discharge is no longer counted for it (the CT test, the margin and every other guard stay); the scenarios s_fw5_retick_idle prove it in full, these two pin what changed here.
  static World u;
  init(u, true, true, 60, 0x0001);
  u.f.tickable_mask = 63;
  // FW8-01 (round 8): the discharge is not counted for a tickable slot only while the cache shows the saved profile's slot times: the hand-set mask of this scenario states that premise (the cache holds the profile's times)
  for (int i = 0; i < 6; i++) u.f.slot_time[i] = u.f.profile.reg250_255[i];
  tick(u, 3);
  r1_stop_grid_charging(u.rt, u.f, "OWNER_STOP");
  tick(u, 40);
  u.f.obligation_open = false;
  u.f.batt_discharge_w = 4000;
  set_est(u, 500);
  uint8_t refusal = 0;
  r1_recovery_execute(u.rt, u.f, "RESTORE_PROFILE", "", "RESTORE 1", &refusal);
  tick(u, 200);
  check("FW5-01 (was FW4-02): the restore RE-TICKS slot 1 although the battery covers 4 kW: the slot is tickable (not running), ticking it cannot stop the battery now (500 + 8985 + 500 fits); on 9a8ef71 it was held", u.reg[274] == 1 && u.rt.urm.holds == 0 && u.rt.urm.rec.result == RE_APPLIED_VERIFIED);
  // a restore step that the CT estimate itself holds is still held (the CT test, the margin and the ceiling are untouched)
  static World n;
  init(n, true, true, 60, 0x0001);
  n.f.tickable_mask = 63;
  // FW8-01 (round 8): the discharge is not counted for a tickable slot only while the cache shows the saved profile's slot times: the hand-set mask of this scenario states that premise (the cache holds the profile's times)
  for (int i = 0; i < 6; i++) n.f.slot_time[i] = n.f.profile.reg250_255[i];
  tick(n, 3);
  r1_stop_grid_charging(n.rt, n.f, "OWNER_STOP");
  tick(n, 40);
  n.f.obligation_open = false;
  n.f.batt_ok = false;
  set_est(n, 500);
  r1_recovery_execute(n.rt, n.f, "RESTORE_PROFILE", "", "RESTORE 1", &refusal);
  tick(n, 200);
  check("FW5-01 (was FW4-02): with NO battery reading a re-tick of a slot that is not running is not held either (the discharge is not part of its arithmetic); the CT estimate still is", n.reg[274] == 1 && n.rt.urm.holds == 0);
  static World n2;
  init(n2, true, true, 60, 0x0001);
  n2.f.tickable_mask = 63;
  tick(n2, 3);
  r1_stop_grid_charging(n2.rt, n2.f, "OWNER_STOP");
  tick(n2, 40);
  n2.f.obligation_open = false;
  set_est(n2, 2600);
  r1_recovery_execute(n2.rt, n2.f, "RESTORE_PROFILE", "", "RESTORE 1", &refusal);
  tick(n2, 200);
  check("FW5-01: the CT estimate still holds the re-tick (2600 + 8985 + 500 > 11000): nothing written to 274 but F4's own clear, the holds count up", count_writes_to(n2, 274) == 1 && n2.reg[274] == 0 && n2.rt.urm.holds >= 1 && n2.rt.urm.last_hold_reason == R_RAISE_NO_HEADROOM);
  set_est(n2, 500);
  tick(n2, 400);
  check("FW5-01: ... and it re-ticks and verifies once the house load is gone", n2.reg[274] == 1 && n2.rt.urm.rec.result == RE_APPLIED_VERIFIED);
  static World q;
  init(q, true, true, 60, 0x0001);
  q.f.tickable_mask = 63;
  tick(q, 3);
  r1_stop_grid_charging(q.rt, q.f, "OWNER_STOP");
  tick(q, 40);
  q.f.obligation_open = false;
  q.ct_vary = false;
  tick(q, 120);
  r1_recovery_execute(q.rt, q.f, "RESTORE_PROFILE", "", "RESTORE 1", &refusal);
  tick(q, 100);
  check("FW4-06: a restore on a CT that has held one value for 90 s does not re-tick the Grid source (the URM's gate asks the FROZEN rule too: no charge was open, so the tick's own rule was off)", q.reg[274] == 0 && q.rt.urm.holds >= 1);
  q.ct_vary = true;
  tick(q, 400);
  check("FW4-06: ... and it proceeds when the CT moves", q.reg[274] == 1);
}

// FW4-03 (VB-break-02, VB-spec-01): the guard judges EVERY state of the apply's write order, not only the last
static void s_fw4_editor_chain() {
  static World w;
  editor_world(w, 90);  // 01:30: slot 1 runs with Grid; register 232 bit 0 is set
  w.reg[232] = 0;
  w.f.reg232 = 0;
  set_est(w, 5000);
  check("FW4-03 (1): slot 1 runs with Grid ticked and register 232 OFF; the owner stages source None with the grid charge enable ON: the FINAL state charges nothing, but the first write (232 on) starts a 185 A charge: HELD as a STEP (on 419a49e: free, no gate, no watch)",
        ed_hold(w, 0, 100, 200, 3000, 80, false, true) && w.rt.editor_reason == (uint8_t) (R_RAISE_NO_HEADROOM | 0x80) && w.rt.editor_prefix && !w.rt.editor_raise_pending);
  char hb[201];
  r1_editor_hold_text(w.rt.editor_reason, hb, sizeof(hb));
  const size_t hn = std::strlen(hb);
  check("FW4-03 (1): the owner text names the STEP of the apply, says nothing was written and gives the reason (ASCII, at most 119 characters since ED-01: a refused step carries no pointer, the room is the reason's)", hn > 60 && hn <= 119 && std::strstr(hb, "a step of this apply") != nullptr && std::strstr(hb, "nothing written") != nullptr && std::strstr(hb, "no import headroom") != nullptr);
  check("FW4-03 (1): the refusal mark is handed to the owner text once", r1_editor_take_hold(w.rt) && !r1_editor_take_hold(w.rt));
  set_est(w, 1515);
  check("FW4-03 (1) golden: ... at 1515 W of house import the worst step (AC(185 A) = 8985 W) fits: ALLOWED and the 10 minute watch is owed BEFORE the first write", !ed_hold(w, 0, 100, 200, 3000, 80, false, true) && w.rt.editor_raise_pending);
  r1_editor_commit(w.rt, w.now);
  check("FW4-03 (1): ... the commit starts the watch before any register is written, so a partial apply (a later write fails, the apply stops) can never leave a raise without its watch", watch_active(w.rt.watch, w.now));
  set_est(w, 1516);
  check("FW4-03 (1) golden: ... at 1516 W it is HELD as a step", ed_hold(w, 0, 100, 200, 3000, 80, false, true) && w.rt.editor_prefix);
  set_est(w, 5000);
  check("FW4-03: the same stage with register 232 staying OFF is free (no step charges)", !ed_hold(w, 0, 100, 200, 3000, 80, false, false));

  // slot 4 runs with Grid (target reached): source None and target 100 % -> the 268 write resumes the charge with the Grid bit still set
  static World s;
  editor_world(s, 270);  // 04:30: slot 4 (04:00-05:00)
  s.reg[277] = 1;
  s.reg[271] = 80;
  fill_slot_table(s, 270, 0);
  s.f.slot_power[3] = s.reg[259];
  set_est(s, 5000);
  check("FW4-03 (2): slot 4 runs with Grid; source None AND target 100 %: the final state charges nothing, the target write (268, before the source write 274) resumes the charge: HELD as a step", ed_hold(s, 3, 400, 500, 3000, 100, false, true) && s.rt.editor_prefix);
  check("FW4-03 (2): ... on its own the target raise (Grid kept) is held too (the FW2 behaviour) and the final-state hold is NOT marked as a step", ed_hold(s, 3, 400, 500, 3000, 100, true, true) && !s.rt.editor_prefix);
  set_est(s, 1515);
  check("FW4-03 (2) golden: ... at 1515 W the worst step fits: ALLOWED, the watch is owed", !ed_hold(s, 3, 400, 500, 3000, 100, false, true) && s.rt.editor_raise_pending);
  set_est(s, 5000);
  check("FW4-03: a pure lowering stays free: source None with the target kept, or the target lowered", !ed_hold(s, 3, 400, 500, 3000, 80, false, true) && !ed_hold(s, 3, 400, 500, 3000, 60, false, true));

  // the times step: a slot that is ticked but does not run is moved over now while its source is switched off in the same apply
  static World tm;
  editor_world(tm, 90);
  tm.reg[275] = 1;  // slot 2 (02:00-03:00) is ticked Grid but does not run
  fill_slot_table(tm, 90, 0);
  set_est(tm, 5000);
  check("FW4-03 (times): moving the start of the ticked slot 2 to 01:30 (so it covers now) while switching its Grid source off: the final state charges nothing, the TIMES write makes a Grid slot run: HELD as a step", ed_hold(tm, 1, 130, 300, 3000, 5, false, true) && tm.rt.editor_prefix && tm.rt.editor_reason == (uint8_t) (R_RAISE_NO_HEADROOM | 0x80));
  // the power step: a power raise on the running Grid slot together with a Grid-off source
  static World pw;
  editor_world(pw, 90);
  set_est(pw, 5501);
  check("FW4-03 (power): raising the running Grid slot's power 3000 -> 8000 W while switching its Grid source off: the final state charges nothing, the POWER write is a raise that does not fit (5501 + 5000 + 500 = 11001): HELD as a step", ed_hold(pw, 0, 100, 200, 8000, 80, false, true) && pw.rt.editor_prefix);
  set_est(pw, 5500);
  check("FW4-03 (power): ... at 5500 W it is allowed (11000 exactly)", !ed_hold(pw, 0, 100, 200, 8000, 80, false, true) && pw.rt.editor_raise_pending);
  // the register 232 step: the Grid slot that runs is ticked, register 232 is OFF, and the apply switches 232 ON while it moves the slot away (so the FINAL state charges nothing)
  static World e2;
  editor_world(e2, 90);
  e2.reg[232] = 0;
  e2.f.reg232 = 0;
  set_est(e2, 5000);
  check("FW4-03 (232 step): register 232 ON while the Grid slot 1 is moved to 02:50-03:00 (it no longer covers 01:30): the final state charges nothing, the FIRST write (232 on, the slot still running) starts a 185 A charge: HELD as a step", ed_hold(e2, 0, 250, 300, 3000, 80, true, true) && e2.rt.editor_prefix);
  // slot 6 writes its start (register 255) and its end (register 250) as two writes: the state in between is real
  static World s6;
  editor_world(s6, 330);  // 05:30: slot 5 (05:00-06:00) runs
  s6.reg[274] = 0;
  s6.reg[279] = 1;       // slot 6 (06:00-01:00) is ticked Grid and does not run yet
  fill_slot_table(s6, 330, 0);
  set_est(s6, 5000);
  check("FW4-03 (slot 6): slot 6 is moved to 05:15-05:20 (its end is register 250, the start of slot 1): the final state does not cover 05:30, but after the start write (255) alone it is 05:15-01:00 and runs with Grid: HELD as a step", ed_hold(s6, 5, 515, 520, 3000, 5, true, true) && s6.rt.editor_prefix);
  check("FW4-03 (slot 6): the same slot with the end write that keeps it running (05:15-05:45) is the final state's own hold, not a step's", ed_hold(s6, 5, 515, 545, 3000, 5, true, true) && !s6.rt.editor_prefix);
  // a power raise in one step and a start in another: the larger one is asked
  static World x;
  editor_world(x, 90);
  x.reg[274] = 0;
  x.f.slot_source[0] = 0;
  r1_slot_facts_apply(x.f);
  set_est(x, 2000);
  check("FW4-03: a START step (AC(185 A) = 8985 W) is the worst step of an apply that also raises the power: HELD at 2000 W with the reason of the start", ed_hold(x, 0, 100, 200, 8000, 80, true, true) && x.rt.editor_reason == R_RAISE_NO_HEADROOM && !x.rt.editor_prefix);

  // the order is the YAML's: slots 1..5 write start and end together, slot 6 writes its start (255) and then its end (250)
  static World y;
  editor_world(y, 90);
  EditorChange c;
  c.slot = 5;
  c.start_hhmm = 600;  // slot 6 as it is: 06:00 to 01:00 (its end is register 250, the start of slot 1) ...
  c.end_hhmm = 100;
  c.power_w = 3000;
  c.soc = 5;
  c.src_grid = false;
  c.grid_enable = true;
  bool prefix = false;
  const EditorPlan pl = r1_editor_plan_chain(y.f, c, true, &prefix);
  check("FW4-03: the chain handles slot 6's split time write (start register 255, then end register 250): the plan of a state that is already running is none", pl.kind == ED_NONE && !prefix);
}

// FW4-04 (VB-break-03, VB-spec-06): a reduced Free Power session survives an ordinary load rise
static void s_fw4_fp_allowance() {
  static World w;
  init(w, true, false, 185, 0x0000);
  tick(w, 45);
  set_est(w, 5000);
  const StartOut so = r1_fp_start_check(w.rt, w.f, 8000.0f, 51.2f);
  check("FW4-04: at a house import of 5000 W the START is REDUCED to 4300 W (84 A: AC 4494 W): modelled import 5000 + 4494 = 9494 W, 1506 W under the ceiling after the margin and the allowance", so.reason == kReasonNone && w.rt.fp_granted_w == 4300);
  w.f.obligation_open = true;  // the lease is open
  w.f.feature_mask = kFeatureFreePower;
  w.f.ceiling_latched_w = 0;
  r1_note_raise(w.rt, w.now);
  set_est(w, 9494);
  tick(w, 120);
  const uint32_t runs = w.rt.urm.f4.runs;
  set_est(w, 9494 + 1500);
  tick(w, 120);
  check("FW4-04: a house load rise of 1500 W (a kettle and more) after the START leaves the import at 10994 W: no breach, no F4, no latch, the session goes on (a reduced session of 419a49e had 500 W: a rise of 600 W latched it)", w.rt.urm.f4.runs == runs && !urm_latch(w.rt.urm));
  set_est(w, 9494 + 2600);
  tick(w, 120);
  check("FW4-04: ... a rise that carries the import over 11000 W is still an emergency (BREACH_AT_FLOOR, latch): the ceiling is untouched", urm_latch(w.rt.urm) && w.rt.urm.f4.runs > runs && w.rt.f4_last_reason == F4R_BREACH_AT_FLOOR);
}

// FW4-06 (VB-break-05, VB-spec-03, VA-break F6): an active watch is an obligation for the CT rules and for the protection response
static void s_fw4_watch_blind() {
  static World w;
  editor_world(w, 90);
  w.reg[274] = 0;
  w.f.slot_source[0] = 0;
  r1_slot_facts_apply(w.f);
  set_est(w, 1000);
  check("FW4-06: an editor START is allowed at 1000 W (the positive control)", !ed_hold(w, 0, 100, 200, 3000, 80, true) && w.rt.editor_raise_pending);
  r1_editor_commit(w.rt, w.now);
  w.reg[274] = 1;  // the apply wrote the source word: grid charging runs, no lease, no obligation
  check("FW4-06: the post-raise watch runs and no lease or obligation is open", watch_active(w.rt.watch, w.now) && !w.f.obligation_open && !r1_obligation_for_urm(w.rt, w.f));
  w.ct_on = false;
  tick(w, 110);
  check("FW4-06: the CT goes silent after the raise: the protection response runs although nothing but the watch is open: F4 clears the source word and the latch is set (on 419a49e: no step-down, no F4, the watch expired unobserved)", w.reg[274] == 0 && urm_latch(w.rt.urm) && w.rt.urm.f4.runs >= 1 && w.rt.f4_last_reason == F4R_PROTECTION_DATA_UNTRUSTED);

  // the data goes untrusted just before the end of the 10 minutes: the watch is held open and the response still comes
  static World h;
  editor_world(h, 90);
  h.reg[274] = 0;
  h.f.slot_source[0] = 0;
  r1_slot_facts_apply(h.f);
  set_est(h, 1000);
  ed_hold(h, 0, 100, 200, 3000, 80, true);
  r1_editor_commit(h.rt, h.now);
  h.reg[274] = 1;
  tick(h, 550);
  h.ct_on = false;
  tick(h, 50);
  check("FW4-06: the CT stales at minute 9:50 of the watch: the watch is HELD OPEN (blind), it does not run out at minute 10", h.rt.watch_blind && h.rt.watch.active);
  tick(h, 60);
  check("FW4-06: ... and the response comes after the 30 s grace although the 10 minutes are over: F4 cleared the source word", h.reg[274] == 0 && urm_latch(h.rt.urm) && h.rt.urm.f4.runs >= 1);

  // the watch is restarted when the data is back
  static World r;
  editor_world(r, 90);
  r.reg[274] = 0;
  r.f.slot_source[0] = 0;
  r1_slot_facts_apply(r.f);
  set_est(r, 1000);
  ed_hold(r, 0, 100, 200, 3000, 80, true);
  r1_editor_commit(r.rt, r.now);
  r.ct_on = false;
  tick(r, 50);
  check("FW4-06: untrusted data inside the watch marks it blind", r.rt.watch_blind);
  r.ct_on = true;
  tick(r, 3);
  check("FW4-06: ... and the first trusted samples end the blindness and give the watch a fresh 10 minutes", !r.rt.watch_blind && r.rt.watch.active && watch_active(r.rt.watch, r.now) && elapsed_ms(r.now, r.rt.watch.start_ms) < 10000u);

  // FROZEN: a CT stuck at one value for 90 s is no measurement for a raise, with or without an open charge
  static World z;
  editor_world(z, 90);
  z.reg[274] = 0;
  z.f.slot_source[0] = 0;
  r1_slot_facts_apply(z.f);
  z.ct_vary = false;
  tick(z, 120);
  set_est(z, 100);
  check("FW4-06: the CT held one value for 120 s and nothing is open: the FROZEN rule applies to the raise admission: the editor START is HELD with R_RAISE_CT_UNTRUSTED (on 419a49e: allowed on a CT stuck at one value)", ed_hold(z, 0, 100, 200, 3000, 80, true) && z.rt.editor_reason == R_RAISE_CT_UNTRUSTED && z.rt.ct_state == CT_FRESH);
  z.ct_vary = true;
  tick(z, 5);
  check("FW4-06: ... and with a CT that moves it is allowed again", !ed_hold(z, 0, 100, 200, 3000, 80, true));
  z.ct_vary = false;
  tick(z, 120);
  const StartOut fo = r1_fp_start_check(z.rt, z.f, 3000.0f, 51.2f);
  check("FW4-06: a Free Power START on a frozen CT is refused too (R_START_CT_UNTRUSTED)", fo.reason == R_START_CT_UNTRUSTED && z.rt.fp_granted_w == 0);
}

// FW4-08 (VA-spec F2, VA-break F2): a DURABLE_LOST latch alone does not refuse the Save that clears it
static void s_fw4_durable_lost_save() {
  static World w;
  init(w, true, false, 185, 0x0000);
  w.rt = R1Runtime{};
  R1BootIn b;
  b.rec_load = RL_READ_ERROR;
  r1_boot(w.rt, w.f, b);
  check("FW4-08: the unreadable recovery record at boot is DURABLE_LOST (a latch, held)", w.rt.urm.durable_lost && urm_latch(w.rt.urm) && w.rt.urm.stage == UST_HOLD);
  check("FW4-08: the profile Save is NOT refused for it alone (419a49e refused it, so contract 4.5's way out was unreachable)", !r1_save_blocked(w.rt, w.f) && r1_durable_lost_only(w.rt, w.f));
  check("FW4-08: the editor stays blocked under DURABLE_LOST", r1_editor_blocked(w.rt, w.f));
  uint8_t refusal = 0;
  w.f.arm_on = true;
  r1_recovery_execute(w.rt, w.f, "RESTORE_PROFILE", "", "RESTORE 1", &refusal);
  check("FW4-08: the owner actions still refuse (URF_DURABLE_LOST)", refusal == URF_DURABLE_LOST);
  w.f.obligation_open = true;
  w.f.feature_mask = kFeatureGentle;
  check("FW4-08: an open lease keeps the Save refused", r1_save_blocked(w.rt, w.f) && !r1_durable_lost_only(w.rt, w.f));
  w.f.obligation_open = false;
  w.f.feature_mask = 0;
  w.rt.planned = planned_stop_make(1, 1, F4R_TARGET_REACHED, true, w.f.epoch + 100u);
  check("FW4-08: an owed planned stop keeps the Save refused", r1_save_blocked(w.rt, w.f));
  w.rt.planned = seal_planned(PlannedStopRecordV1{});
  check("FW4-08: ... and with nothing owed the Save is possible again", !r1_save_blocked(w.rt, w.f));
  r1_durable_restored(w.rt, w.f);
  check("FW4-08: the sidecar's r1_durable_restored (the Save proved the store works) clears the latch", !w.rt.urm.durable_lost && !urm_latch(w.rt.urm) && w.rt.urm.stage == UST_IDLE);

  // a lost store that comes with a lease at boot opened an F4 run and an episode: the Save stays refused
  static World v;
  init(v, true, true, 60, 0x0001);
  v.rt = R1Runtime{};
  v.f.obligation_open = true;
  v.f.feature_mask = kFeatureGentle;
  R1BootIn b2;
  b2.rec_load = RL_READ_ERROR;
  r1_boot(v.rt, v.f, b2);
  check("FW4-08: a lost store WITH an open lease (F4 asked) keeps the Save refused", v.rt.urm.durable_lost && r1_save_blocked(v.rt, v.f) && !r1_durable_lost_only(v.rt, v.f));
  v.f.obligation_open = false;
  v.f.feature_mask = 0;
  tick(v, 30);
  check("FW4-08: ... and so does the same lost store after the lease is gone: an F4 run was asked for this episode (it stays an episode)", v.rt.urm.durable_lost && v.rt.urm.f4_asked && r1_save_blocked(v.rt, v.f));
}

// FW4-09 (VA-break F4): the episode a boot opens records the generation of the profile it was opened under
static void s_fw4_boot_profile_order() {
  static World w;
  init(w, true, false, 60, 0x0001);
  w.f.obligation_open = true;
  w.f.feature_mask = kFeatureGentle;
  w.rt = R1Runtime{};
  R1BootIn b;
  r1_boot(w.rt, w.f, b);  // the profile facts are filled BEFORE the boot (the firmware's own order from round 4: r1_boot script)
  check("FW4-09: an episode opened at boot with the profile facts filled records the generation of the saved profile (1) and its binding", w.rt.urm.rec.profile_generation == 1 && w.rt.urm.rec.profile_binding == make_profile(1).binding);
  static World v;
  init(v, true, false, 60, 0x0001);
  v.f.obligation_open = true;
  v.f.feature_mask = kFeatureGentle;
  v.f.profile_class = PC_NOT_CAPTURED;  // the facts of 419a49e at the boot (the tick had not filled them yet)
  v.rt = R1Runtime{};
  r1_boot(v.rt, v.f, b);
  check("FW4-09 (the cause): with the facts NOT filled at the boot the same episode records generation 0 (the harness of 419a49e booted in a different order than the firmware, so no suite could see it)", v.rt.urm.rec.profile_generation == 0);
}

// FW4-10 (VB-break-06/07, VB-spec-05/13, VA-break F9, VA-spec F6): ONE slot model, both sides of the margin, no trust in a table that covers nothing, no trust in register 230 right after a write
static void s_fw4_slot_model() {
  static World w;
  editor_world(w, 121);  // 02:01: slot 1 (01:00-02:00) ended 60 s ago by the dongle's clock
  w.reg[274] = 0;
  w.f.slot_source[0] = 0;
  r1_slot_facts_apply(w.f);
  set_est(w, 5000);
  check("FW4-10: ticking Grid on slot 1 60 s after it ended by NTP is a START (the lagging inverter clock may still run it): HELD at 5000 W (on 419a49e: free, no gate, no watch)", ed_hold(w, 0, 100, 200, 3000, 80, true) && w.rt.editor_reason == R_RAISE_NO_HEADROOM);
  editor_world(w, 125, 0);  // 02:05:00: exactly 300 s: live (inclusive, the same margin as ahead of a start)
  w.reg[274] = 0;
  w.f.slot_source[0] = 0;
  r1_slot_facts_apply(w.f);
  set_est(w, 5000);
  check("FW4-10 golden: ... exactly 300 s after the end it still counts", ed_hold(w, 0, 100, 200, 3000, 80, true));
  editor_world(w, 125, 1);  // 301 s
  w.reg[274] = 0;
  w.f.slot_source[0] = 0;
  r1_slot_facts_apply(w.f);
  set_est(w, 5000);
  check("FW4-10 golden: ... 301 s after the end it does not: free", !ed_hold(w, 0, 100, 200, 3000, 80, true) && !w.rt.editor_raise_pending);
  // the inverter clock view
  editor_world(w, 140, 0);  // 02:20 by NTP; the inverter lags by 25 minutes: 01:55 there
  w.reg[274] = 0;
  w.f.slot_source[0] = 0;
  r1_slot_facts_apply(w.f);
  set_est(w, 5000);
  check("FW4-10: without a reading of the inverter clock slot 1 (ended 20 minutes ago by NTP) is free", !ed_hold(w, 0, 100, 200, 3000, 80, true));
  w.f.inv_view_ok = true;
  w.f.inv_view_diff_s = -1500;
  check("FW4-10: with a fresh reading that the inverter runs 25 minutes behind (01:55 there) slot 1 still runs: HELD", ed_hold(w, 0, 100, 200, 3000, 80, true));
  w.f.inv_view_diff_s = 84900;  // would put the inverter at 01:55 too (02:20 + 84900 s wraps), but it is beyond 12 hours: not a clock reading
  check("FW4-10: an implausible offset (beyond 12 hours) is no reading: free again", !ed_hold(w, 0, 100, 200, 3000, 80, true));
  w.f.inv_view_ok = false;
  w.f.inv_view_diff_s = -1500;
  check("FW4-10: ... and a reading that is not fresh (inv_view_ok false) is not used whatever its offset", !ed_hold(w, 0, 100, 200, 3000, 80, true));
  w.f.slot_source[0] = 0x0001;  // slot 1 is ticked Grid (the START tests above had it unticked)
  check("FW4-10: the register 244 guard sees a Grid slot that the inverter still runs only with the fresh inverter-clock view", !r1_grid_charge_live(w.f) && ([&]() { R1Facts g = w.f; g.inv_view_ok = true; return r1_grid_charge_live(g); }()));
  w.f.slot_source[0] = 0;
  w.f.inv_view_diff_s = 0;
  // a table with six equal start times covers nothing: not believed, every slot is live
  static World e;
  editor_world(e, 90);
  for (int i = 0; i < 6; i++) e.f.slot_time[i] = 100;
  r1_slot_facts_apply(e.f);
  set_est(e, 5600);
  check("FW4-10: six equal start times: no slot covers any time, the table is not believed: ticking Grid on ANY slot is a start (held at 5600 W)", ed_hold(e, 3, 100, 200, 3000, 80, true) && e.rt.editor_reason == R_RAISE_NO_HEADROOM);
  check("FW4-10: ... the slot facts give nothing (no tickable slot, no end, no target)", e.f.tickable_mask == 0 && e.f.secs_to_slot_end == kSecsUnknown && e.f.grid_slot_target < 0);
  uint16_t same[6] = {100, 100, 100, 100, 100, 100};
  uint16_t flg[6] = {1, 1, 1, 1, 1, 1};
  check("FW4-10: ... and the Free Power and Dump restores read it as 'a charge slot is running'", r1_grid_slot_running(true, 600, same, flg));
  check("FW4-10: the live mask of the shared model: an untrusted table, and a table that covers nothing, are 0x3F", r1_slot_model_mask(false, 90, 0, same) == 0x3F && r1_slot_model_mask(true, 90, 0, same) == 0x3F);
  const uint16_t tm[6] = {100, 200, 300, 400, 500, 600};
  check("FW4-10: the shared model at 02:01: slot 1 ended 60 s ago and slot 2 runs: 0x03; at 02:06 only slot 2: 0x02; at 01:55 slots 1 and 2 (slot 2 starts in 300 s): 0x03", r1_slot_model_mask(true, 121, 0, tm) == 0x03 && r1_slot_model_mask(true, 126, 0, tm) == 0x02 && r1_slot_model_mask(true, 115, 0, tm) == 0x03);
  check("FW4-10: the last second of a running slot is still the slot (01:59:59: slot 1 runs, slot 2 starts in 1 s)", r1_slot_model_mask(true, 119, 59, tm) == 0x03);
  check("FW4-10: the inverter-clock view is a UNION (02:20 NTP, inverter 25 minutes behind = 01:55: slots 1 and 2 as at 01:55, and slot 3 runs by NTP)", r1_slot_model_mask(true, 140, 0, tm, true, -1500) == 0x03 && r1_slot_model_mask(true, 140, 0, tm, false, -1500) == 0x02);
  check("FW4-10: a zero-length slot (slot 2 here: 02:00 to 02:00) covers nothing, starts nothing and ended nothing: at 02:00 and at 02:01 only slots 1 (just ended) and 3 (runs) are live", [&]() { uint16_t zl[6] = {100, 200, 200, 400, 500, 600}; return r1_slot_model_mask(true, 120, 0, zl) == 0x05 && r1_slot_model_mask(true, 121, 0, zl) == 0x05 && r1_slot_model_mask(true, 119, 0, zl) == 0x05; }());

  // tickable: a slot that ended within the margin is not re-ticked yet
  static World f;
  init(f, true, false, 185, 0x0000);
  tick(f, 3);
  fill_slot_table(f, 123, 0);
  const uint8_t m1 = f.f.tickable_mask;
  fill_slot_table(f, 126, 0);
  const uint8_t m2 = f.f.tickable_mask;
  check("FW4-10: slot 1 ended at 02:00: it is not tickable at 02:03 (300 s margin), and it is at 02:06", (m1 & 0x01) == 0 && (m2 & 0x01) != 0);

  // register 230 of the poll cache is not believed after an ECCO write
  static World c;
  editor_world(c, 90);
  c.reg[274] = 0;
  c.f.slot_source[0] = 0;
  r1_slot_facts_apply(c.f);
  c.reg[230] = 60;
  c.f.reg230 = 60;
  set_est(c, 7000);
  check("FW4-10: the poll cache says register 230 is 60 A (AC 3210 W): a start at 7000 W of import is allowed (7000 + 3210 + 500)", !ed_hold(c, 0, 100, 200, 3000, 80, true));
  r1_note_write(c.rt, c.now);  // an ECCO writer wrote since the poll (the END of a Gentle lease restored 185 A, say)
  check("FW4-10: after an ECCO write the cached 230 is NOT believed: the guard sizes with 185 A and HOLDS the same start (it sized with AC(60) on 419a49e)", ed_hold(c, 0, 100, 200, 3000, 80, true));
  c.f.poll_seq = 1;
  tick(c, 2);
  check("FW4-10: ... one poll later the cache is still not believed (the poll in flight may carry the old word)", ed_hold(c, 0, 100, 200, 3000, 80, true));
  c.f.poll_seq = 2;
  tick(c, 2);
  fill_slot_table(c, 90, 0);
  c.f.reg230 = 60;
  for (int i = 0; i < 6; i++) c.f.slot_power[i] = c.reg[256 + i];
  c.f.reg232 = c.reg[232];
  c.reg[274] = 0;
  c.f.slot_source[0] = 0;
  r1_slot_facts_apply(c.f);
  set_est(c, 7000);
  check("FW4-10: ... two completed polls after the write it is believed again", !ed_hold(c, 0, 100, 200, 3000, 80, true));
}

// FW4-11 (VB-09, VB-break-09): a mode change on a live slot is refused
static void s_fw4_mode_bits() {
  static World w;
  editor_world(w, 90);
  set_est(w, 100);
  check("FW4-11: staging the mode General (0x04) on the running slot 1 (live mode 0) is REFUSED with its own reason, nothing written", r1_editor_hold(w.rt, w.f, 0, 100, 200, 3000, 80, true, true, 0x04) && w.rt.editor_reason == kEditorModeChange && w.rt.editor_held);
  char hb[201];
  r1_editor_hold_text(w.rt.editor_reason, hb, sizeof(hb));
  const size_t n = std::strlen(hb);
  bool ascii = true;
  for (size_t i = 0; i < n; i++) ascii = ascii && (unsigned char) hb[i] >= 32 && (unsigned char) hb[i] <= 126;
  check("FW4-11: ... the owner text says it is the MODE of a running slot, that nothing was written and names the guarded start (ASCII, at most 119 since ED-01; the pointer reads \"guarded start\", it read \"guarded Gentle or Free Power start\")", ascii && n > 60 && n <= 119 && std::strstr(hb, "mode") != nullptr && std::strstr(hb, "nothing written") != nullptr && std::strstr(hb, "guarded start") != nullptr);
  check("FW4-11: the same mode as the live one is free", !r1_editor_hold(w.rt, w.f, 0, 100, 200, 3000, 80, true, true, 0x00) && !w.rt.editor_held);
  w.f.slot_source[0] = 0x0004 | 0x0001;
  check("FW4-11: a live slot with the mode General: changing it to Charge (0x10) is refused, keeping it is free", r1_editor_hold(w.rt, w.f, 0, 100, 200, 3000, 80, true, true, 0x10) && !r1_editor_hold(w.rt, w.f, 0, 100, 200, 3000, 80, true, true, 0x04));
  w.f.slot_source[0] = 0x0001;
  // FW5-03 (round 5, part G review VC-03 / F3): FW4-11 let ANY mode change through on a slot that does not run. A mode that is not None leaves the domain of the saved profile (a restore then ends BLOCKED_LIVE_OUT_OF_DOMAIN while the
  // editor is latched): it is refused on every slot with its own reason; a change BACK to None on a slot that does not run (towards the profile) stays free
  check("FW5-03 (was FW4-11): a mode change TO Backup on a slot that does not run (slot 4, 04:00, at 01:30) is refused with its own reason: the mode is outside the saved profile", r1_editor_hold(w.rt, w.f, 3, 400, 500, 3000, 80, true, true, 0x08) && w.rt.editor_reason == kEditorModeOutside && w.rt.editor_held);
  w.f.slot_source[3] = 0x0008;
  check("FW5-03: ... a change BACK to mode None on a slot that does not run is free (towards the profile)", !r1_editor_hold(w.rt, w.f, 3, 400, 500, 3000, 80, true, true, 0x00));
  check("FW5-03: ... keeping that mode as it is (no change) is free, as before", !r1_editor_hold(w.rt, w.f, 3, 400, 500, 3000, 80, true, true, 0x08));
  w.f.slot_source[3] = 0x0000;
  w.f.slot_table_ok = false;
  check("FW4-11: with an untrusted table every slot may run: a mode change is refused (fail closed)", r1_editor_hold(w.rt, w.f, 3, 400, 500, 3000, 80, true, true, 0x08));
  w.f.slot_table_ok = true;
  check("FW4-11: a call that does not state the mode bits (-1) asks nothing about them", !r1_editor_hold(w.rt, w.f, 0, 100, 200, 3000, 80, true, true));
}

// FW4-13 (VB-break-08): the protective step-down with no lease that owns register 230
static void s_fw4_unowned_floor() {
  static World w;
  editor_world(w, 90);
  w.reg[274] = 0;
  w.f.slot_source[0] = 0;
  r1_slot_facts_apply(w.f);
  set_est(w, 1000);
  ed_hold(w, 0, 100, 200, 3000, 80, true);
  r1_editor_commit(w.rt, w.now);
  w.reg[274] = 1;
  w.f.protective_floor_a = 120;
  check("FW4-13: before any step-down the Save is not refused for it", !w.rt.unowned_floor && !r1_save_blocked(w.rt, w.f));
  set_est(w, 11800);
  for (int s = 0; s < 40; s++) {  // the breach ends when the step-down has landed (the harness does not model the effect of the lower current on the house import)
    tick(w, 1);
    if (w.reg[230] == 120) set_est(w, 1000);
  }
  set_est(w, 1000);
  tick(w, 30);
  check("FW4-13: a breach inside the watch with no lease stepped register 230 down to the floor (the existing WS-03 behaviour) and no F4 was needed", w.reg[230] == 120 && !urm_latch(w.rt.urm) && w.rt.urm.f4.runs == 0);
  check("FW4-13: ... and nothing will put it back: the Save is REFUSED (the next Review and Save would store 120 A as the normal current: on 419a49e it did)", w.rt.unowned_floor && r1_save_blocked(w.rt, w.f));
  check("FW4-10: the runtime's own write (the step-down) leaves the poll cache not believed until two polls completed after it", w.rt.cache_dirty && !r1_reg230_cache_ok(w.rt));
  fill_slot_table(w, 90, 0);
  w.f.reg230 = 185;  // a cache that already shows the register high is NOT believed yet (no poll has completed since the write)
  tick(w, 3);
  check("FW4-13: ... a cache that shows the register above the floor right after the write does not release the refusal (it is not believed yet)", w.rt.unowned_floor && r1_save_blocked(w.rt, w.f));
  check("FW4-13: ... the event line says so", std::strstr(w.rt.last_event, "FLOOR_UNOWNED") != nullptr);
  // the poll cache still shows 120 A: not released
  w.f.poll_seq = 4;
  w.f.reg230 = 120;
  tick(w, 3);
  check("FW4-13: while the cache shows the floor the refusal stands", r1_save_blocked(w.rt, w.f));
  w.f.reg230 = 185;  // the owner's Stop and RESTORE_PROFILE raised it
  tick(w, 3);
  check("FW4-13: when the believed poll cache shows the register above the floor again the refusal ends", !w.rt.unowned_floor && !r1_save_blocked(w.rt, w.f));

  // a lease that owns register 230 (Gentle) writes its own evidence: no flag
  static World g;
  init(g, true, true, 185, 0x0001);
  tick(g, 45);
  g.ct_on = false;
  tick(g, 60);
  check("FW4-13: under a Gentle lease the protection step-down (it happened: register 230 is at the floor) is the lease's business: the flag stays off", g.reg[230] == 120 && !g.rt.unowned_floor);
}


// FW4-07 (VA-spec F3, VA-break F3): the R1 terms of the safety census
// the boolean forms (what the firmware's census script asks) and the text forms (what it says) must agree
static bool census_consistent(const World &w) {
  return r1_census_is_busy(w.rt) == (r1_census_busy(w.rt)[0] != '\0') && r1_census_is_owed(w.rt) == (r1_census_owed(w.rt)[0] != '\0');
}

static void s_fw4_census() {
  static World w;
  init(w, true, false, 185, 0x0000);
  tick(w, 45);
  check("FW4-07: at rest the census finds nothing from the R1 runtime (positive control)", r1_census_busy(w.rt)[0] == '\0' && r1_census_owed(w.rt)[0] == '\0' && !r1_census_is_busy(w.rt) && !r1_census_is_owed(w.rt));
  w.rt.inhibit_commit_owed = true;
  check("FW4-07: a small record that is not stored yet is owed (a restart would lose the owner's Skip tonight)", std::strstr(r1_census_owed(w.rt), "record is not stored yet") != nullptr && r1_census_is_owed(w.rt) && census_consistent(w));
  w.rt.inhibit_commit_owed = false;
  w.rt.settings_commit_owed = true;
  const bool s1 = r1_census_is_owed(w.rt);
  w.rt.settings_commit_owed = false;
  w.rt.ring_commit_owed = true;
  const bool s2 = r1_census_is_owed(w.rt);
  w.rt.ring_commit_owed = false;
  w.rt.planned_commit_owed = true;
  const bool s3 = r1_census_is_owed(w.rt);
  w.rt.planned_commit_owed = false;
  w.rt.urm.commit_owed = true;
  const bool s4 = r1_census_is_owed(w.rt);
  w.rt.urm.commit_owed = false;
  check("FW4-07: every record that is not stored yet is owed (the mode, the ring, the planned stop, the recovery record)", s1 && s2 && s3 && s4 && !r1_census_is_owed(w.rt));
  static World v;
  init(v, true, true, 60, 0x0001);
  tick(v, 3);
  r1_stop_grid_charging(v.rt, v.f, "OWNER_STOP");
  check("FW4-07: with the stop just triggered F4 is pending: BUSY (never overridable)", r1_census_busy(v.rt)[0] != '\0' && std::strstr(r1_census_busy(v.rt), "F4") != nullptr && r1_census_is_busy(v.rt) && census_consistent(v));
  tick(v, 40);
  v.f.obligation_open = false;
  check("FW4-10: the runtime's own writes (F4 cleared the Grid tick) leave the poll cache not believed until two polls completed after them", v.rt.cache_dirty && !r1_reg230_cache_ok(v.rt));
  check("FW4-07: the held episode is OWED, not busy: the recovery latch is set (419a49e read it as nothing owed: Safe To Flash on, Restart answered RESTARTING)", r1_census_busy(v.rt)[0] == '\0' && std::strstr(r1_census_owed(v.rt), "recovery episode is open") != nullptr && !r1_census_is_busy(v.rt) && r1_census_is_owed(v.rt) && census_consistent(v));
  uint8_t refusal = 0;
  v.f.arm_on = true;
  r1_recovery_execute(v.rt, v.f, "ACCEPT", "", "ACCEPT 1", &refusal);
  tick(v, 5);
  check("FW4-07: after the owner's ACCEPT the episode is closed and the census finds nothing again", r1_census_busy(v.rt)[0] == '\0' && r1_census_owed(v.rt)[0] == '\0' && !r1_census_is_owed(v.rt) && census_consistent(v));
  static World p;
  init(p, true, false, 185, 0x0001);
  p.f.slot_end_epoch = p.f.epoch + 600;
  tick(p, 3);
  r1_planned_stop(p.rt, p.f, F4R_TARGET_REACHED);
  tick(p, 15);
  check("FW4-07: an owed planned stop is owed (its baseline re-tick would be reopened as a latched emergency by a restart: VA-break F5)", r1_planned_owed(p.rt) && !urm_latch(p.rt.urm) && std::strstr(r1_census_owed(p.rt), "baseline re-tick") != nullptr && r1_census_is_owed(p.rt) && census_consistent(p));
  static World k;
  init(k, true, false, 185, 0x0000);
  tick(k, 45);
  k.rt.inflight = IP_FULL_A;
  check("FW4-07: an R1 operation in flight is BUSY", std::strstr(r1_census_busy(k.rt), "operation") != nullptr && r1_census_is_busy(k.rt) && census_consistent(k));
  k.rt.inflight = IP_NONE;
  k.rt.end_keep_pending = true;
  check("FW4-07: an END AND KEEP request waiting for F4 is owed", std::strstr(r1_census_owed(k.rt), "END AND KEEP") != nullptr && r1_census_is_owed(k.rt) && census_consistent(k));
}

// -----------------------------------------------------------------------------------------------------------------------------------------------
// Round 5 (FW5, part G review of dev/v1-rc 1ac5070: REVIEW_G_FIRMWARE.md; SIMPORT.md section 8 item 2): the scenarios of FW5-01 .. FW5-13
// -----------------------------------------------------------------------------------------------------------------------------------------------
// The harness tick without the driver (the scenario then plays the glue's I/O by hand)
static void tick_noio(World &w, int seconds) {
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
  }
}

// answers a read the way drive_io does
static void feed_read(World &w, const R1Io &io) {
  uint16_t vals[64];
  for (uint16_t k = 0; k < io.count && k < 64; k++) vals[k] = w.reg[io.reg + k];
  r1_io_result(w.rt, w.f, true, vals, io.count);
}

// FW5-01 (VC-02 / F1, both reviewers): the battery's discharge is NOT counted for the re-tick of a slot that is not running now
static void s_fw5_retick_idle() {
  // (a) the evening restore: 18:00, slot 1 (01:00) is tickable, the battery covers 3 kW, the CT reads about 0
  static World a;
  init(a, true, true, 60, 0x0001);
  tick_slots(a, 3, 1080);
  r1_stop_grid_charging(a.rt, a.f, "OWNER_STOP");
  tick_slots(a, 40, 1080);
  a.f.obligation_open = false;
  a.f.batt_discharge_w = 3000;
  set_est(a, 0);
  check("FW5-01 (a): at 18:00 slot 1 is tickable (not running, 7 h from its start): the slot facts say so", (a.f.tickable_mask & 1u) != 0);
  uint8_t refusal = 0;
  r1_recovery_execute(a.rt, a.f, "RESTORE_PROFILE", "", "RESTORE 1", &refusal);
  tick_slots(a, 200, 1080);
  check("FW5-01 (a): the evening RESTORE_PROFILE with the battery covering 3 kW and the CT at 0 W completes: slot 1 is re-ticked and verified, no hold (probe P4 of the review: 76 holds, ended BLOCKED_HEADROOM after 6 h 15 min, the night charge lost)",
        a.reg[274] == 1 && a.rt.urm.rec.result == RE_APPLIED_VERIFIED && a.rt.urm.holds == 0 && a.rt.urm.stage == UST_HOLD);
  // the same restore at 01:30 (slot 1 runs now): the re-tick is not planned at all (not tickable), the step is held by its own reason, whatever the battery does
  static World b;
  init(b, true, true, 60, 0x0001);
  tick_slots(b, 3, 90);
  r1_stop_grid_charging(b.rt, b.f, "OWNER_STOP");
  tick_slots(b, 40, 90);
  b.f.obligation_open = false;
  b.f.batt_discharge_w = 3000;
  set_est(b, 0);
  r1_recovery_execute(b.rt, b.f, "RESTORE_PROFILE", "", "RESTORE 1", &refusal);
  tick_slots(b, 200, 90);
  check("FW5-01 (b): at 01:30 slot 1 RUNS: the restore does not re-tick it (held: R_BASELINE_TICK_HELD), nothing written to 274 but F4's own clear", b.reg[274] == 0 && count_writes_to(b, 274) == 1 && b.rt.urm.holds >= 1 && b.rt.urm.last_hold_reason == R_BASELINE_TICK_HELD);
  tick_slots(b, 400, 1080);
  check("FW5-01 (b): ... and it re-ticks once the slot is tickable again (18:00)", b.reg[274] == 1 && b.rt.urm.rec.result == RE_APPLIED_VERIFIED);

  // (b) the gate wrapper: a re-tick of a slot that runs NOW still counts the discharge (golden 1515 / 1516 W), the rule can be stated per step
  static World g;
  init(g, true, false, 185, 0x0000);
  tick(g, 45);
  set_est(g, 0);
  GateIn gi;
  gi.kind = RK_RETICK_SOURCE;
  gi.live_a = 185;
  gi.grid_active = true;
  g.f.batt_discharge_w = 1515;
  GateOut go = r1_gate(g.rt, g.f, gi);
  const bool a1515 = go.decision == GD_ALLOW;
  g.f.batt_discharge_w = 1516;
  go = r1_gate(g.rt, g.f, gi);
  check("FW5-01 (c): a re-tick of a slot that runs NOW (the default rule) still counts the discharge: 0 + 1515 + 8985 + 500 = 11000 is ALLOWED, 1516 W is HELD", a1515 && go.decision == GD_HOLD && go.reason == R_RAISE_NO_HEADROOM);
  g.f.batt_discharge_w = 4000;
  gi.discharge_rule = DR_NEVER;
  go = r1_gate(g.rt, g.f, gi);
  check("FW5-01 (c): ... the same step stated as the re-tick of a slot that is not running (DR_NEVER) does not count it: ALLOWED at 4000 W", go.decision == GD_ALLOW);
  g.f.batt_ok = false;
  go = r1_gate(g.rt, g.f, gi);
  check("FW5-01 (c): ... and does not need the reading either (ALLOWED with no battery reading), the CT estimate and the margin are still asked", go.decision == GD_ALLOW);
  set_est(g, 2600);
  go = r1_gate(g.rt, g.f, gi);
  check("FW5-01 (c): ... the CT test stays: 2600 + 8985 + 500 > 11000 is HELD", go.decision == GD_HOLD && go.reason == R_RAISE_NO_HEADROOM);
  g.f.batt_ok = true;
  set_est(g, 0);
  gi.discharge_rule = 9;
  g.f.batt_discharge_w = 1516;
  go = r1_gate(g.rt, g.f, gi);
  check("FW5-01 (c): a discharge rule that is not known counts the discharge (the safe direction)", go.decision == GD_HOLD);
  gi.discharge_rule = DR_BY_KIND;
  g.f.batt_discharge_w = 0;

  // the URM's own evaluation: the rule of a re-tick step is decided by the tickable mask of the environment (a direct call, the machine holds a non-tickable step before it asks)
  {
    UrmMachine um;
    um.live.r230 = 185;
    um.rec.latched_ceiling_w = 0;
    UrmStep us;
    us.kind = US_WRITE;
    us.gated = true;
    us.raise_kind = RK_RETICK_SOURCE;
    us.slot = 1;
    us.live_a = 185;
    UrmEnv ue;
    ue.bus_free = true;
    ue.ct_fresh = true;
    ue.ownership_ok = true;
    ue.import_latest_w = 0;
    ue.import_mean30_w = 0;
    ue.batt_ok = true;
    ue.batt_discharge_w = 4000;
    ue.tickable_mask = 0x01;
    const bool tickable_ok = urm_gate_eval(um, us, ue).decision == GD_ALLOW;
    ue.tickable_mask = 0x3E;
    const GateOut not_tickable = urm_gate_eval(um, us, ue);
    ue.tickable_mask = 0x01;
    ue.batt_ok = false;
    const bool no_reading = urm_gate_eval(um, us, ue).decision == GD_ALLOW;
    check("FW5-01 (f): the URM's own gate evaluation: a re-tick of slot 1 with the battery covering 4 kW is ALLOWED when slot 1 is tickable (and with no battery reading), HELD when it is not tickable (the discharge counts: 4000 + 8985 + 500 > 11000)",
          tickable_ok && no_reading && not_tickable.decision == GD_HOLD && not_tickable.reason == R_RAISE_NO_HEADROOM);
  }

  // (c) the baseline re-tick at 02:30 with the battery covering the house: it completes and the planned stop is no longer owed (it kept the next Gentle START refused)
  static World c;
  bt_setup(c, true, 1, 0);
  c.f.batt_discharge_w = 3000;
  set_est(c, 0);
  tick_slots(c, 40, 150);
  check("FW5-01 (d): the baseline re-tick of a planned stop at 02:30 with the battery covering 3 kW (CT 0 W) is written and verified: slot 1 is ticked", c.reg[274] == 0x0001 && count_writes_to(c, 274) == 1 && c.rt.bt.ticked == 1);
  check("FW5-01 (d): ... the planned stop is no longer owed (a held baseline re-tick kept it owed and the next Gentle START was refused as another lease)", !r1_planned_owed(c.rt) && !r1_start_in(c.rt, c.f, false, 185).other_lease);

  // (d) the slot became due between the read and the gate: the gate asks the tickable mask AGAIN, and the discharge counts for a slot that may run now
  static World m;
  bt_setup(m, true, 1, 0);
  m.f.bus_free = false;
  m.f.batt_discharge_w = 3000;
  set_est(m, 0);
  tick_slots(m, 45, 150);
  m.f.bus_free = true;
  fill_slot_table(m, 150, 0);
  tick_noio(m, 1);
  R1Io io = r1_next_io(m.rt, m.f);
  const bool r1ok = io.kind == IO_READ && io.purpose == IP_BT_READ_A;
  feed_read(m, io);
  io = r1_next_io(m.rt, m.f);
  const bool r2ok = io.kind == IO_READ && io.purpose == IP_BT_READ_SRC;
  feed_read(m, io);
  fill_slot_table(m, 59, 0);  // 00:59: slot 1 starts in 60 s (it may run on a lagging clock): no longer tickable
  tick_noio(m, 1);
  io = r1_next_io(m.rt, m.f);
  check("FW5-01 (e): the read, then the source words are read for the re-tick of slot 1 at 02:30 (the manual drive is in step)", r1ok && r2ok);
  check("FW5-01 (e): the slot became due (00:59) before the gate: the discharge counts again (0 + 3000 + 8985 + 500 > 11000): the re-tick is HELD, nothing written, retried later", io.kind == IO_NONE && count_writes_to(m, 274) == 0 && m.rt.bt.have_fail && r1_planned_owed(m.rt));
  static World m2;
  bt_setup(m2, true, 1, 0);
  m2.f.bus_free = false;
  m2.f.batt_discharge_w = 3000;
  set_est(m2, 0);
  tick_slots(m2, 45, 150);
  m2.f.bus_free = true;
  fill_slot_table(m2, 150, 0);
  tick_noio(m2, 1);
  io = r1_next_io(m2.rt, m2.f);
  feed_read(m2, io);
  io = r1_next_io(m2.rt, m2.f);
  feed_read(m2, io);
  tick_noio(m2, 1);
  io = r1_next_io(m2.rt, m2.f);
  check("FW5-01 (e): ... and with the slot still tickable at the gate the same re-tick is written (positive control)", io.kind == IO_WRITE && io.reg == 274 && io.value == 0x0001);
}

// FW5-13 (VC-10 / F5): the tickable mask also takes out the slots that the inverter's own time of day says run, start or ended within the margin
static void s_fw5_tickable_view() {
  static World s;
  init(s, true, false, 185, 0x0001);
  fill_slot_table(s, 130, 0);  // 02:10: slot 1 (01:00-02:00) ended 10 minutes ago
  check("FW5-13 (a): at 02:10 by the NTP time slot 1 is tickable (it ended 10 minutes ago), as before", (s.f.tickable_mask & 1u) != 0);
  const uint8_t mask_ntp = s.f.tickable_mask;
  s.f.inv_view_ok = true;
  s.f.inv_view_diff_s = 0;
  r1_slot_facts_apply(s.f);
  check("FW5-13 (a): ... and with the inverter clock read and agreeing the whole mask is the same", s.f.tickable_mask == mask_ntp);
  s.f.inv_view_diff_s = -600;  // the inverter's clock lags by 10 minutes: it reads 02:00, slot 1 has just ended: it may still run
  r1_slot_facts_apply(s.f);
  check("FW5-13 (b): the inverter's clock lags 10 minutes (02:00 there): slot 1 ended 0 s ago on it, so it is NOT tickable (a lagging clock was not looked at: the re-tick would have passed without the discharge)", (s.f.tickable_mask & 1u) == 0);
  fill_slot_table(s, 133, 0);  // 02:13: slot 1 ended 13 minutes ago by the NTP time
  s.f.inv_view_ok = true;
  s.f.inv_view_diff_s = -600;  // the inverter reads 02:03: slot 1 ended 3 minutes ago there, inside the 5 minute margin
  r1_slot_facts_apply(s.f);
  check("FW5-13 (b): the margin of 300 s applies to the inverter's view as well: it reads 02:03, slot 1 ended 180 s ago there: NOT tickable", (s.f.tickable_mask & 1u) == 0);
  fill_slot_table(s, 130, 0);
  s.f.inv_view_ok = true;
  s.f.inv_view_diff_s = -1200;  // 01:50: slot 1 runs
  r1_slot_facts_apply(s.f);
  check("FW5-13 (b): ... 20 minutes behind: slot 1 RUNS there: not tickable", (s.f.tickable_mask & 1u) == 0);
  s.f.inv_view_diff_s = -1500;  // 01:45
  r1_slot_facts_apply(s.f);
  check("FW5-13 (b): ... and the other slots are not touched by it (slot 4 stays tickable)", (s.f.tickable_mask & 0x08u) != 0);
  s.f.inv_view_diff_s = -600;
  s.f.inv_view_ok = false;
  r1_slot_facts_apply(s.f);
  check("FW5-13 (c): an inverter clock that was NOT read in the last 90 s (inv_view_ok false) is not a view: the NTP view stands", (s.f.tickable_mask & 1u) != 0);
  s.f.inv_view_ok = true;
  s.f.inv_view_diff_s = 85200;  // not a clock reading (beyond +-12 h); taken modulo a day it would read -1200 s: 01:50, slot 1 running
  r1_slot_facts_apply(s.f);
  check("FW5-13 (c): ... nor is an offset beyond 12 hours (85200 s would wrap to -1200 s, where slot 1 runs: it is not used)", (s.f.tickable_mask & 1u) != 0);
  // the ahead side: NTP 00:30 (slot 1 starts at 01:00: tickable), the inverter reads 01:15 (+45 min): it runs there
  fill_slot_table(s, 30, 0);
  s.f.inv_view_ok = true;
  s.f.inv_view_diff_s = 2700;
  r1_slot_facts_apply(s.f);
  check("FW5-13 (d): the inverter's clock is 45 minutes AHEAD (01:15 there, slot 1 runs): not tickable although the NTP time says it starts in 30 minutes", (s.f.tickable_mask & 1u) == 0);
  s.f.inv_view_diff_s = 0;
  r1_slot_facts_apply(s.f);
  check("FW5-13 (d): ... and at offset 0 it is (positive control)", (s.f.tickable_mask & 1u) != 0);
  // a slot table that covers nothing gives no facts, with or without the view (FW4-10)
  for (int i = 0; i < 6; i++) s.f.slot_time[i] = 100;
  s.f.inv_view_ok = true;
  r1_slot_facts_apply(s.f);
  check("FW5-13 (e): six equal start times still give no tickable slot", s.f.tickable_mask == 0);
}

// FW5-02 (VC-01, probes P1 and P1b): every ECCO write makes the poll cache unbelieved for two completed polls: readiness never reads READY on the old match
static void s_fw5_readiness_polls() {
  // P1: the owner presses STOP while the live registers equal the saved profile
  static World w;
  init(w, true, true, 185, 0x0001);
  tick(w, 3);
  r1_stop_grid_charging(w.rt, w.f, "OWNER_STOP");
  tick(w, 40);
  w.f.obligation_open = false;
  tick(w, 700);
  check("FW5-02 (P1): STOP while live equals saved: F4 cleared slot 1 (a write the poll cache does not show yet), the episode is held", w.reg[274] == 0 && w.rt.urm.stage == UST_HOLD && w.rt.cache_dirty && w.f.profile_live_match);
  check("FW5-02 (P1): readiness does NOT read READY on the stale MATCH (it read READY on 9a8ef71: probe P1)", readiness_token_is(w, "RESULT_NOT_VERIFIED") && !readiness_token_is(w, "READY"));
  uint8_t refusal = 0;
  uint8_t r = r1_recovery_execute(w.rt, w.f, "REACTIVATE", "", "REACTIVATE 1", &refusal);
  check("FW5-02 (P1): REACTIVATE is refused (NOT_READY), the latch stays: slot 1 is not left un-ticked behind a cleared latch", r == EX_REFUSED && refusal == URF_NOT_READY && urm_latch(w.rt.urm) && w.reg[274] == 0);
  w.f.poll_seq = 1;
  tick(w, 2);
  check("FW5-02 (P1): one completed poll is not enough (the poll in flight when F4 wrote may carry the old words)", readiness_token_is(w, "RESULT_NOT_VERIFIED"));
  w.f.poll_seq = 2;
  w.f.profile_live_match = false;  // the cache now shows the truth (slot 1 is not ticked)
  tick(w, 3);
  check("FW5-02 (P1): two polls later the cache shows the real state: still not ready, and RESTORE_PROFILE is the way back", readiness_token_is(w, "RESULT_NOT_VERIFIED") && !w.rt.cache_dirty);
  // P1b: the breach path (no lease): the watch steps register 230 down to the floor, then F4 clears the tick
  static World p;
  init(p, true, false, 185, 0x0001);
  tick(p, 45);
  r1_note_raise(p.rt, p.now);
  p.f.import_latest_w = 12600;
  p.f.import_mean30_w = 12600;
  tick(p, 150);
  p.f.import_latest_w = 1500;
  p.f.import_mean30_w = 1500;
  tick(p, 700);
  check("FW5-02 (P1b): a breach after a raise with no lease: register 230 was stepped down to the floor and F4 cleared slot 1: a latched episode, held", p.reg[230] == 120 && p.reg[274] == 0 && urm_latch(p.rt.urm) && p.rt.urm.stage == UST_HOLD && p.rt.cache_dirty && p.f.profile_live_match);
  check("FW5-02 (P1b): readiness is not READY on the stale match, REACTIVATE is refused (on 9a8ef71: READY, accepted, latch cleared with register 230 at 120 and slot 1 off)", readiness_token_is(p, "RESULT_NOT_VERIFIED") && r1_recovery_execute(p.rt, p.f, "REACTIVATE", "", "REACTIVATE 1", &refusal) == EX_REFUSED && urm_latch(p.rt.urm));
  // the FW4-01 barrier counts from the RE-CLASSIFYING read (it can come after a poll that completed between the write and that read): it keeps the readiness down one poll longer than the cache does
  static World h;
  init(h, true, true, 60, 0x0001);
  h.f.tickable_mask = 63;
  tick(h, 3);
  r1_stop_grid_charging(h.rt, h.f, "OWNER_STOP");
  tick(h, 40);
  h.f.obligation_open = false;
  r1_recovery_execute(h.rt, h.f, "RESTORE_PROFILE", "", "RESTORE 1", &refusal);
  tick(h, 120);
  h.f.import_latest_w = 12500;
  h.f.import_mean30_w = 12500;
  for (int k = 0; k < 90; k++) {
    tick(h, 1);
    if (h.f.poll_seq == 0 && count_writes_to(h, 274) >= 3) h.f.poll_seq = 1;  // a poll completes right after F4's write (the third write to 274: the stop, the restore, the breach)
  }
  h.f.import_latest_w = 1500;
  h.f.import_mean30_w = 1500;
  tick(h, 700);
  check("FW5-02 (FW4-01): the breach after a verified restore ran F4 in HOLD and the result was classified again with the poll counter at 1 (the barrier ends at poll 3, the cache at poll 2)", h.reg[274] == 0 && h.rt.urm.hold_reclass == 1 && h.f.poll_seq == 1 && h.rt.match_wait && h.rt.match_wait_seq == 3 && h.rt.cache_dirty);
  h.f.poll_seq = 2;
  tick(h, 3);
  check("FW5-02 (FW4-01): at poll 2 the cache is believed again (match shown) but the barrier of the re-classification still holds: not READY", !h.rt.cache_dirty && readiness_token_is(h, "RESULT_NOT_VERIFIED") && !readiness_token_is(h, "READY"));
  h.f.poll_seq = 3;
  tick(h, 3);
  check("FW5-02 (FW4-01): at poll 3 the barrier is over: READY (the match is shown)", readiness_token_is(h, "READY"));
  // positive control: an episode whose F4 run wrote NOTHING (slot 1 was already off) waits for no poll
  static World q;
  init(q, true, true, 185, 0x0000);
  tick(q, 3);
  r1_stop_grid_charging(q.rt, q.f, "OWNER_STOP");
  tick(q, 40);
  q.f.obligation_open = false;
  tick(q, 700);
  check("FW5-02 (control): an F4 run that wrote nothing leaves the cache believable: READY without a poll (no write, no wait)", !q.rt.cache_dirty && q.writes.empty() && readiness_token_is(q, "READY"));
  // a legacy writer's reported write is a write too
  static World l;
  make_ready(l);
  check("FW5-02 (control): the base state is READY", readiness_token_is(l, "READY"));
  r1_note_write(l.rt, l.now);
  tick(l, 2);
  check("FW5-02: a write reported by a legacy writer (r1_note_write) makes the readiness wait for two polls as well", readiness_token_is(l, "RESULT_NOT_VERIFIED") && !readiness_token_is(l, "READY"));
  polls_done(l);
  check("FW5-02: ... and READY returns two polls later", readiness_token_is(l, "READY"));
}

// FW5-03 (VC-03 / F3): the mode guard judges the slot before AND after the apply; a mode outside the saved profile is refused on every slot
static void s_fw5_mode_guard() {
  static World w;
  editor_world(w, 90);  // 01:30: slot 1 runs; slot 4 starts at 04:00
  set_est(w, 100);
  // P1c: an apply that moves slot 4 over the present time (it starts at 01:00 after it) and changes its mode
  check("FW5-03 (a): an apply that sets slot 4 to start at 01:00 (it RUNS after the apply, it is 01:30) and changes its mode to Charge is REFUSED with the live-slot reason (9a8ef71 allowed it: probe P1c)",
        r1_editor_hold(w.rt, w.f, 3, 100, 500, 3000, 80, false, true, 0x10) && w.rt.editor_reason == kEditorModeChange && w.rt.editor_held);
  check("FW5-03 (a): an apply that moves slot 1 (it RUNS now, 01:00 to 02:00) AWAY from the present time (05:00 to 06:00) and changes its mode is refused too: the slot is judged before the apply as well", r1_editor_hold(w.rt, w.f, 0, 500, 600, 3000, 80, false, true, 0x04) && w.rt.editor_reason == kEditorModeChange);
  check("FW5-03 (a): ... the same move with the mode kept as it is (None) is not a mode matter (positive control: nothing refused by the mode guard)", !r1_editor_hold(w.rt, w.f, 3, 100, 500, 3000, 80, false, true, 0x00) || w.rt.editor_reason != kEditorModeChange);
  static World x;  // slot 1 (01:00) ended at 01:20 (slot 2 starts then): at 01:30 it does not run; an apply that moves ITS END to 02:00 makes it run
  editor_world(x, 90);
  x.reg[251] = 120;
  fill_slot_table(x, 90, 0);
  set_est(x, 100);
  check("FW5-03 (a): ... the END of the slot counts too: slot 1 (01:00 to 01:20, ended 10 minutes ago) given the end 02:00 by this apply runs after it: a mode change is refused with the live-slot reason", (x.f.tickable_mask & 1u) != 0 && r1_editor_hold(x.rt, x.f, 0, 100, 200, 3000, 80, false, true, 0x04) && x.rt.editor_reason == kEditorModeChange);
  // P2 / P5: a mode that is not None on a slot that does not run
  check("FW5-03 (b): the mode Charge on slot 5 (05:00, does not run before or after) is refused with its own reason: it leaves the saved profile's domain", r1_editor_hold(w.rt, w.f, 4, 500, 600, 3000, 80, false, true, 0x10) && w.rt.editor_reason == kEditorModeOutside && w.rt.editor_held);
  char hb[201];
  r1_editor_hold_text(w.rt.editor_reason, hb, sizeof(hb));
  const size_t n = std::strlen(hb);
  bool ascii = true;
  for (size_t i = 0; i < n; i++) ascii = ascii && (unsigned char) hb[i] >= 32 && (unsigned char) hb[i] <= 126;
  check("FW5-03 (b): ... the owner text says the mode is outside the saved profile, that a restore would be blocked and that nothing was written (ASCII, at most 119 characters for the editor's cut)", ascii && n > 60 && n <= 119 && std::strstr(hb, "outside the saved profile") != nullptr && std::strstr(hb, "needs mode None") != nullptr && std::strstr(hb, "block a restore") != nullptr && std::strstr(hb, "nothing written") != nullptr && std::strstr(hb, "REJECTED") == hb);
  check("FW5-03 (b): every other mode (General, Backup) is refused the same way on a slot that does not run", r1_editor_hold(w.rt, w.f, 4, 500, 600, 3000, 80, false, true, 0x04) && r1_editor_hold(w.rt, w.f, 4, 500, 600, 3000, 80, false, true, 0x08));
  check("FW5-03 (b): the same slot with no mode change (mode None stays None) is free", !r1_editor_hold(w.rt, w.f, 4, 500, 600, 3000, 80, false, true, 0x00));
  // the reason of the guard: with a mode bit set a restore ends BLOCKED_LIVE_OUT_OF_DOMAIN (the planner's domain), the editor is refused under the latch
  static World d;
  init(d, true, true, 60, 0x0001);
  d.f.tickable_mask = 63;
  tick(d, 3);
  r1_stop_grid_charging(d.rt, d.f, "OWNER_STOP");
  tick(d, 40);
  d.f.obligation_open = false;
  d.reg[277] = 0x0008;  // a Backup mode bit on slot 4 that an apply left behind
  uint8_t refusal = 0;
  r1_recovery_execute(d.rt, d.f, "RESTORE_PROFILE", "", "RESTORE 1", &refusal);
  tick(d, 120);
  check("FW5-03 (c): WHY the guard exists: a mode bit on any slot makes the restore end BLOCKED_LIVE_OUT_OF_DOMAIN (probe P5), and the editor is refused under the latch, so ACCEPT or the display was the only way out", d.rt.urm.rec.result == RE_BLOCKED_LIVE_OUT_OF_DOMAIN && r1_editor_blocked(d.rt, d.f));
}

// FW5-06 (VC-06): the Dump end raise counts the battery discharge: the battery that exported stops when the slot power rises under a Grid source
static void s_fw5_dump_end() {
  static World w;
  init(w, true, false, 185, 0x0000);
  tick(w, 45);
  uint16_t saved[6] = {8000, 8000, 8000, 8000, 8000, 8000};
  set_est(w, 2000);
  w.f.batt_discharge_w = 3000;
  LegacyRaise lr = r1_legacy_restore_gate(w.rt, w.f, 185, 185, 1000, saved, true, true, false);
  check("FW5-06 (a): the old call (no discharge): 2000 + 7000 (8000 W over the 1000 W overlay) + 500 = 9500 is ALLOWED with the battery covering 3 kW (the discharge that stops was not added)", lr.allowed);
  lr = r1_legacy_restore_gate(w.rt, w.f, 185, 185, 1000, saved, true, true, true);
  check("FW5-06 (a): the Dump end (the raise ends a discharge): 2000 + 3000 + 7000 + 500 = 12500 is HELD, no headroom", !lr.allowed && lr.reason == R_RAISE_NO_HEADROOM);
  w.f.batt_discharge_w = 1500;
  lr = r1_legacy_restore_gate(w.rt, w.f, 185, 185, 1000, saved, true, true, true);
  check("FW5-06 (a): golden: 2000 + 1500 + 7000 + 500 = 11000 is ALLOWED (inclusive)", lr.allowed);
  w.f.batt_discharge_w = 1501;
  lr = r1_legacy_restore_gate(w.rt, w.f, 185, 185, 1000, saved, true, true, true);
  check("FW5-06 (a): ... one watt more is HELD", !lr.allowed);
  w.f.batt_discharge_w = 0;
  lr = r1_legacy_restore_gate(w.rt, w.f, 185, 185, 1000, saved, true, true, true);
  check("FW5-06 (b): with no discharge the Dump end is allowed as before", lr.allowed);
  w.f.batt_ok = false;
  lr = r1_legacy_restore_gate(w.rt, w.f, 185, 185, 1000, saved, true, true, true);
  check("FW5-06 (b): a missing, stale or frozen battery reading holds the Dump end raise (fail closed)", !lr.allowed && lr.reason == R_RAISE_CT_UNTRUSTED);
  lr = r1_legacy_restore_gate(w.rt, w.f, 185, 185, 1000, saved, true, true, false);
  check("FW5-06 (b): ... the callers that do not end a discharge (the Free Power restores) are not held by it", lr.allowed);
  w.f.batt_ok = true;
  w.f.batt_discharge_w = 5000;
  lr = r1_legacy_restore_gate(w.rt, w.f, 185, 185, 1000, saved, false, true, true);
  check("FW5-06 (c): with no charge slot running now (sources_now false: the normal Dump end) nothing is asked for the powers, so the discharge is not asked either", lr.allowed);
}

// FW5-07 (VC-07 / F6): the battery reading: the frozen rule (the glue states it through r1_battery_frozen) and the larger of the latest sample and the 30 s mean
static void s_fw5_battery_reading() {
  check("FW5-07 (a): the frozen rule of the Dump guard (SG-43): 6 identical samples in a row (the counter reads 5) is frozen, 5 (4) is not", r1_battery_frozen(5, 6) && !r1_battery_frozen(4, 6) && r1_battery_frozen(9, 6) && !r1_battery_frozen(0, 6));
  static World w;
  init(w, true, false, 185, 0x0000);
  tick(w, 45);
  set_est(w, 1500);
  GateIn gi;
  gi.kind = RK_RETICK_SOURCE;
  gi.live_a = 185;
  gi.grid_active = true;
  // a load that cycles under battery cover: 3 kW for 40 s, then the heater is off (the latest sample reads 0 W)
  w.f.batt_discharge_w = 3000;
  tick(w, 40);
  w.f.batt_discharge_w = 0;
  tick(w, 1);
  bool ok = false;
  const int32_t mean = r1_batt_mean30(w.rt, w.f.now_ms, &ok);
  check("FW5-07 (b): the 30 s mean of the discharge is formed from the tick samples (3000 W for 29 of the last 30 s, the latest sample 0 W)", ok && mean > 2800 && mean <= 3000);
  GateOut go = r1_gate(w.rt, w.f, gi);
  check("FW5-07 (b): a re-tick of a running slot in the heater's OFF phase (latest 0 W, mean about 2.9 kW) is HELD: 1500 + 2.9 kW + 8985 + 500 > 11000 (9a8ef71 judged it at the momentary 0 W and allowed it)", go.decision == GD_HOLD && go.reason == R_RAISE_NO_HEADROOM);
  check("FW5-07 (b): ... the estimate is the LARGER of the latest sample and the mean: latest 3500 W with a mean of 1000 W counts 3500 W", [&]() {
    static World x;
    init(x, true, false, 185, 0x0000);
    tick(x, 45);
    x.f.batt_discharge_w = 1000;
    tick(x, 40);
    x.f.batt_discharge_w = 3500;
    return r1_batt_discharge_est(x.rt, x.f) == 3500;
  }());
  tick(w, 40);
  check("FW5-07 (b): ... and 31 seconds of 0 W later the old samples are gone: the mean is 0 and the re-tick is allowed again", [&]() { go = r1_gate(w.rt, w.f, gi); return go.decision == GD_ALLOW; }());
  // samples older than 30 s and a charging battery
  static World y;
  init(y, true, false, 185, 0x0000);
  tick(y, 45);
  y.f.batt_discharge_w = -4000;  // a charging battery: the glue states 0, but a negative value must never count as a credit either
  r1_batt_sample(y.rt, y.f.now_ms, y.f.batt_discharge_w);
  y.f.batt_discharge_w = 0;
  check("FW5-07 (c): a negative sample counts 0 (never a credit against the import)", r1_batt_discharge_est(y.rt, y.f) == 0);
  y.f.batt_ok = false;
  const uint32_t before = y.rt.batt.count;
  tick(y, 5);
  check("FW5-07 (c): an unknown (stale, missing or frozen) reading is not sampled, so a stuck register never feeds the mean", y.rt.batt.count == before);
  // the wrap of the ring (more than 32 samples) and the empty ring
  static World z;
  init(z, true, false, 185, 0x0000);
  bool zok = true;
  const int32_t zmean0 = r1_batt_mean30(z.rt, z.now, &zok);
  check("FW5-07 (c): an empty ring gives no mean (the latest sample alone counts)", !zok && zmean0 == 0);
  z.f.batt_discharge_w = 800;
  tick(z, 100);
  zok = false;
  const int32_t zmean = r1_batt_mean30(z.rt, z.f.now_ms, &zok);
  check("FW5-07 (c): after 100 samples the ring (32 entries) still means 800 W over the last 30 s", zok && zmean == 800 && r1_batt_discharge_est(z.rt, z.f) == 800);
  // goldens of the mean: rounded to the nearest watt, a negative sample is 0 (never a credit inside a mean), samples older than 30 s are gone
  static World m1;
  init(m1, true, false, 185, 0x0000);
  bool mok = false;
  r1_batt_sample(m1.rt, m1.now, 1000);
  r1_batt_sample(m1.rt, m1.now, 1001);
  check("FW5-07 (d): the mean of 1000 W and 1001 W is 1001 W (rounded to the nearest watt)", r1_batt_mean30(m1.rt, m1.now, &mok) == 1001 && mok);
  static World m2;
  init(m2, true, false, 185, 0x0000);
  r1_batt_sample(m2.rt, m2.now, 3000);
  r1_batt_sample(m2.rt, m2.now, -4000);
  check("FW5-07 (d): a negative sample counts 0 inside the mean: 3000 W and -4000 W mean 1500 W (not -500 W)", r1_batt_mean30(m2.rt, m2.now, &mok) == 1500);
  static World m3;
  init(m3, true, false, 185, 0x0000);
  r1_batt_sample(m3.rt, m3.now, 3000);
  m3.now += 31000;
  r1_batt_sample(m3.rt, m3.now, 0);
  check("FW5-07 (d): a sample that is 31 s old is not part of the mean (3000 W 31 s ago, 0 W now: mean 0 W)", r1_batt_mean30(m3.rt, m3.now, &mok) == 0 && mok);
  // the Free Power START and the URM restore use the same estimate (the larger of the latest sample and the 30 s mean)
  static World f;
  init(f, true, false, 185, 0x0000);
  f.f.batt_discharge_w = 4000;
  tick(f, 40);
  f.f.batt_discharge_w = 0;
  set_est(f, 0);
  const FpStartPlan fp = r1_fp_start_plan(f.rt, f.f, 8000.0f, 51.2f);
  check("FW5-07 (e): a Free Power START right after the battery stopped covering 4 kW (the latest sample 0 W, the 30 s mean 4000 W) is REDUCED to 5200 W (102 A) like one made while it covers", fp.reduced && fp.watts == 5200 && fp.amps == 102);
  static World t;
  init(t, true, true, 60, 0x0001);
  t.f.tickable_mask = 63;
  // FW8-01 (round 8): the discharge is not counted for a tickable slot only while the cache shows the saved profile's slot times: the hand-set mask of this scenario states that premise (the cache holds the profile's times)
  for (int i = 0; i < 6; i++) t.f.slot_time[i] = t.f.profile.reg250_255[i];
  tick(t, 3);
  r1_stop_grid_charging(t.rt, t.f, "OWNER_STOP");
  tick(t, 40);
  t.f.obligation_open = false;
  t.reg[268] = 50;  // the Grid slot 1's target is below the profile's 100: the restore owes a target raise, which counts the discharge
  t.f.batt_discharge_w = 10600;
  tick(t, 35);
  t.f.batt_discharge_w = 0;
  set_est(t, 500);
  uint8_t refusal = 0;
  r1_recovery_execute(t.rt, t.f, "RESTORE_PROFILE", "", "RESTORE 1", &refusal);
  tick(t, 10);
  check("FW5-07 (e): the restore's target raise right after the battery stopped covering 10.6 kW is HELD by the 30 s mean (the latest sample is 0 W: 500 + 0 + 500 would fit)", t.reg[268] == 50 && t.rt.urm.holds >= 1 && t.rt.urm.last_hold_reason == R_RAISE_NO_HEADROOM);
  tick(t, 400);
  check("FW5-07 (e): ... and it goes through once the mean has run down (30 s of 0 W)", t.reg[268] == 100 && t.reg[274] == 1 && t.rt.urm.rec.result == RE_APPLIED_VERIFIED);
  // a step that counts the discharge is held by a battery reading that is not known (missing, stale or frozen), through the URM too: the reading is part of its arithmetic
  static World t2;
  init(t2, true, true, 60, 0x0001);
  t2.f.tickable_mask = 63;
  // FW8-01 (round 8): the discharge is not counted for a tickable slot only while the cache shows the saved profile's slot times: the hand-set mask of this scenario states that premise (the cache holds the profile's times)
  for (int i = 0; i < 6; i++) t2.f.slot_time[i] = t2.f.profile.reg250_255[i];
  tick(t2, 3);
  r1_stop_grid_charging(t2.rt, t2.f, "OWNER_STOP");
  tick(t2, 40);
  t2.f.obligation_open = false;
  t2.reg[268] = 50;
  t2.f.batt_ok = false;
  set_est(t2, 500);
  r1_recovery_execute(t2.rt, t2.f, "RESTORE_PROFILE", "", "RESTORE 1", &refusal);
  tick(t2, 200);
  check("FW5-07 (f): the restore's target raise with NO battery reading is HELD (R_RAISE_CT_UNTRUSTED): the discharge it would add is not known (FW4-02 through the URM; the re-tick of a tickable slot does not need the reading)", t2.reg[268] == 50 && t2.rt.urm.holds >= 1 && t2.rt.urm.last_hold_reason == R_RAISE_CT_UNTRUSTED);
  t2.f.batt_ok = true;
  tick(t2, 400);
  check("FW5-07 (f): ... and it goes through when the reading is back", t2.reg[268] == 100 && t2.rt.urm.rec.result == RE_APPLIED_VERIFIED);
}

// FW5-05 (VC-05 / F4): every Free Power grant keeps the same room: an as-asked session survives a 1.5 kW rise too
static void s_fw5_fp_room() {
  static World w;
  init(w, true, false, 185, 0x0000);
  tick(w, 45);
  bool survived_all = true, none_latched = true;
  const int32_t houses[] = {1000, 1154, 1155, 2000, 2154, 2155, 3000};
  for (int32_t house : houses) {
    init(w, true, false, 185, 0x0000);
    tick(w, 45);
    set_est(w, house);
    const StartOut so = r1_fp_start_check(w.rt, w.f, 8000.0f, 51.2f);
    const uint16_t granted = w.rt.fp_granted_w;
    if (so.reason != kReasonNone || granted == 0) {
      survived_all = false;
      continue;
    }
    const uint16_t amps = r1_fp_start_amps((float) granted, 51.2f);
    const int32_t with_overlay = house + imax32((int32_t) granted, charger_ac_w(amps));
    w.f.obligation_open = true;  // the lease is open
    w.f.feature_mask = kFeatureFreePower;
    r1_note_raise(w.rt, w.now);
    set_est(w, with_overlay);
    tick(w, 120);
    const uint32_t runs = w.rt.urm.f4.runs;
    set_est(w, with_overlay + 1500);  // a kettle and more
    tick(w, 120);
    survived_all = survived_all && w.rt.urm.f4.runs == runs;
    none_latched = none_latched && !urm_latch(w.rt.urm);
  }
  check("FW5-05: at house loads of 1000, 1154, 1155, 2000, 2154, 2155 and 3000 W (8000 W asked at 51.2 V) the granted session survives a 1500 W load rise: no breach, no F4, no latch (on 9a8ef71 the as-asked half of the range, up to 2154 W, kept 500 W and a 600 W kettle latched it)", survived_all && none_latched);
  // the numbers before and after, for the owner package
  static World v;
  init(v, true, false, 185, 0x0000);
  tick(v, 45);
  set_est(v, 2154);
  r1_fp_start_check(v.rt, v.f, 8000.0f, 51.2f);
  const uint16_t g2154 = v.rt.fp_granted_w;
  set_est(v, 2155);
  r1_fp_start_check(v.rt, v.f, 8000.0f, 51.2f);
  const uint16_t g2155 = v.rt.fp_granted_w;
  check("FW5-05: house 2154 W and 2155 W now grant the SAME 7000 W (on 9a8ef71: 8000 W with 500 W of room, then 7000 W with 1515 W)", g2154 == 7000 && g2155 == 7000);
  // the event line: the whole sentence fits (it was cut at 200 characters: "...a load ris")
  static World e;
  init(e, true, false, 185, 0x0000);
  tick(e, 45);
  e.rt.ev_seq = 4294967000u;  // ten digits: the longest sequence number the line can carry
  set_est(e, 5000);
  r1_fp_start_check(e.rt, e.f, 8000.0f, 51.2f);
  const size_t el = std::strlen(e.rt.last_event);
  check("FW5-12 (SIMPORT): the REDUCED event line is not cut: it ends with the whole sentence (\"1500 W kept for a load rise\") even with a ten-digit sequence number, and has at most 200 characters (on 9a8ef71 the last words were cut: \"...a load ris\")",
        std::strstr(e.rt.last_event, "FREE_POWER_REDUCED") != nullptr && el < 200 && el > 150 && std::strcmp(e.rt.last_event + el - 27, "1500 W kept for a load rise") == 0);
}

// FW5-08 (VC-04): an R1 record that is owed and has not failed yet is BUSY (never overridable); once its commit failed a restart is the way out and the override says that it LOSES it
static void s_fw5_census() {
  static World w;
  init(w, true, false, 185, 0x0000);
  tick(w, 45);
  w.rt.inhibit_commit_owed = true;
  check("FW5-08 (a): an inhibit record that is owed and has not failed (its commit is made within a second) is BUSY: never overridable", r1_commit_pending(w.rt) && r1_census_is_busy(w.rt) && std::strstr(r1_census_busy(w.rt), "being stored") != nullptr && census_consistent(w));
  w.rt.small_failed = true;
  check("FW5-08 (b): once its commit FAILED (a faulty or full store) it is no longer busy: it is OWED, so the armed Restart can override it (a restart is the way out of a failing store)", !r1_commit_pending(w.rt) && !r1_census_is_busy(w.rt) && r1_census_is_owed(w.rt) && std::strstr(r1_census_owed(w.rt), "record is not stored yet") != nullptr && census_consistent(w));
  check("FW5-08 (b): ... and a restart LOSES it: the glue words the override from this (the boot path does not re-open an unstored record)", r1_census_loses(w.rt));
  w.rt.inhibit_commit_owed = false;
  w.rt.small_failed = false;
  check("FW5-08 (c): nothing owed, nothing lost, nothing busy at rest", !r1_census_loses(w.rt) && !r1_census_is_busy(w.rt) && !r1_census_is_owed(w.rt));
  w.rt.planned_commit_owed = true;
  const bool p1 = r1_census_is_busy(w.rt);
  w.rt.planned_commit_owed = false;
  w.rt.settings_commit_owed = true;
  const bool p2 = r1_census_is_busy(w.rt);
  w.rt.settings_commit_owed = false;
  w.rt.ring_commit_owed = true;
  const bool p3 = r1_census_is_busy(w.rt);
  w.rt.ring_commit_owed = false;
  check("FW5-08 (c): the planned stop, the mode and the ring record are busy while their commit has not failed", p1 && p2 && p3);
  w.rt.urm.commit_owed = true;
  const bool u1 = r1_census_is_busy(w.rt) && r1_census_is_owed(w.rt) && r1_census_loses(w.rt);
  w.rt.urm.commit_failed = true;
  const bool u2 = !r1_census_is_busy(w.rt) && r1_census_is_owed(w.rt) && r1_census_loses(w.rt);
  w.rt.urm.commit_owed = false;
  w.rt.urm.commit_failed = false;
  check("FW5-08 (d): the recovery record: busy while its commit has not failed, owed (and lost by a restart) after it failed", u1 && u2 && !r1_census_loses(w.rt));
  // the latch alone: a restart re-opens it from the durable record (nothing is lost)
  static World v;
  init(v, true, true, 60, 0x0001);
  tick(v, 3);
  r1_stop_grid_charging(v.rt, v.f, "OWNER_STOP");
  bool f4_alone = false;
  for (int k = 0; k < 20 && !f4_alone; k++) {
    tick(v, 1);
    f4_alone = f4_pending(v.rt.urm.f4) && !v.rt.urm.commit_owed && !v.rt.planned_commit_owed && v.rt.inflight == IP_NONE;
  }
  check("FW5-08 (e0): while the F4 run is pending and the record is already stored (nothing else is owed or in flight) the census is BUSY because of the F4 run alone", f4_alone && r1_census_is_busy(v.rt) && std::strstr(r1_census_busy(v.rt), "F4") != nullptr);
  tick(v, 40);
  v.f.obligation_open = false;
  check("FW5-08 (e): a held episode whose record is stored is OWED but loses nothing: the boot path re-opens it from the durable record", r1_census_is_owed(v.rt) && !r1_census_is_busy(v.rt) && !r1_census_loses(v.rt));
  v.rt.end_keep_pending = true;
  check("FW5-08 (f): an END AND KEEP request waiting for F4 is owed and lost by a restart", r1_census_loses(v.rt));
}

// FW5-10 (F8): the Save exemption of a lost store is per boot: an F4 run asked in the episode keeps the Save refused (the live state is then the protective state); a restart gives the exemption back
static void s_fw5_durable_lost_trigger() {
  static World w;
  init(w, true, false, 185, 0x0001);
  w.rt = R1Runtime{};
  R1BootIn b;
  b.rec_load = RL_READ_ERROR;
  r1_boot(w.rt, w.f, b);
  check("FW5-10 (a): a lost store with nothing else open: the Save is possible (FW4-08)", !r1_save_blocked(w.rt, w.f));
  r1_stop_grid_charging(w.rt, w.f, "OWNER_STOP");
  tick(w, 40);
  check("FW5-10 (b): the owner stops grid charging in the lost-store episode: F4 clears slot 1 (the live state is now the PROTECTIVE state) and the Save is refused (the F8 finding: the exemption is lost for the rest of the boot; changing it to the pending-F4 state would let a Save store the cleared tick as the profile)", w.reg[274] == 0 && w.rt.urm.f4_asked && r1_save_blocked(w.rt, w.f) && !r1_durable_lost_only(w.rt, w.f));
  // the way out: put the live state right, restart (a boot starts again with the exemption)
  w.reg[274] = 0x0001;
  w.rt = R1Runtime{};
  R1BootIn b2;
  b2.rec_load = RL_READ_ERROR;
  r1_boot(w.rt, w.f, b2);
  check("FW5-10 (c): after a restart the exemption is back (a new boot, nothing asked): the Save that proves the store is possible again", r1_durable_lost_only(w.rt, w.f) && !r1_save_blocked(w.rt, w.f));
}

// FW5-04 / FW5-09: the whole set of editor sentences (ED-01) is at most 119 characters, including the two mode reasons; the texts of the editor and of the sync button
static void s_fw5_texts() {
  char buf[201];
  bool fits = true, nothing = true;
  size_t longest = 0;
  const uint8_t reasons[] = {R_RAISE_CT_UNTRUSTED, R_RAISE_NO_HEADROOM, R_F4_LATCHED, R_F4_UNCONFIRMED, kEditorModeChange, kEditorModeOutside, kEditorSourceOutside};  // FW6-04: the Generator source reason too
  for (uint8_t rs : reasons) {
    for (uint8_t step = 0; step < 2; step++) {
      const uint8_t coded = (uint8_t) (rs | (step != 0 ? 0x80u : 0u));
      r1_editor_hold_text(coded, buf, sizeof(buf));
      const size_t n = std::strlen(buf);
      if (n > longest) longest = n;
      fits = fits && n >= 60 && n <= 119;
      nothing = nothing && std::strstr(buf, "nothing written") != nullptr && std::strstr(buf, "REJECTED - ") == buf;
    }
  }
  check("FW5-04 / ED-01: every sentence the editor guard can show (the four gate reasons, whole apply and refused step, and both mode reasons) is at most 119 characters and says REJECTED and nothing written", fits && nothing && longest <= 119);
}


// -----------------------------------------------------------------------------------------------------------------------------------------------
// Round 6 (FW6): the part H review findings VF-01 .. VF-04 and VF-07 (VF-05 is a YAML text, VF-06 is not changed)
// -----------------------------------------------------------------------------------------------------------------------------------------------
// the inverter's own clock was read at most 90 s ago and agrees with the NTP time (the dongle reads it every 60 s)
static void clock_read(World &w, int32_t diff_s = 0) {
  w.f.inv_view_ok = true;
  w.f.inv_view_diff_s = diff_s;
}

// time stands still at minute:second for `seconds` ticks (the slot facts are derived at every tick)
static void tick_at(World &w, int seconds, uint16_t minute, uint8_t second) {
  for (int s = 0; s < seconds; s++) {
    fill_slot_table(w, minute, second);
    tick(w, 1);
  }
}

// an episode that the owner stopped (F4 has cleared slot 1) and that holds, at `minute` of the day, with the house importing est_w, the battery at reserve (idle: 0 W), the inverter clock read or not
static uint8_t fw6_episode(World &a, uint16_t minute, int32_t est_w, bool clock) {
  init(a, true, true, 60, 0x0001);
  if (clock) clock_read(a);
  tick_slots(a, 3, minute);
  r1_stop_grid_charging(a.rt, a.f, "OWNER_STOP");
  tick_slots(a, 40, minute);
  a.f.obligation_open = false;
  a.f.batt_discharge_w = 0;
  set_est(a, est_w);
  uint8_t refusal = 0;
  r1_recovery_execute(a.rt, a.f, "RESTORE_PROFILE", "", "RESTORE 1", &refusal);
  return refusal;
}

// FW6-01 (VF-01, probes p_a and p_a2 of the part H review): the re-tick of a slot that cannot start charging now is not judged against the house load of this moment
static void s_fw6_retick_headroom() {
  // (a) the evening restore with the house on the grid
  static World a;
  fw6_episode(a, 1080, 2000, true);
  tick_slots(a, 200, 1080);
  check("FW6-01 (a): the evening RESTORE_PROFILE with the house importing 2000 W and the battery at reserve completes: slot 1 is re-ticked and verified at once, no hold (on 4515eb5: 76 holds, ended BLOCKED_HEADROOM after 6 h 15 min, the night charge lost: probe p_a)",
        a.reg[274] == 1 && a.rt.urm.rec.result == RE_APPLIED_VERIFIED && a.rt.urm.holds == 0 && a.rt.urm.stage == UST_HOLD);
  static World a3;
  fw6_episode(a3, 1080, 3000, true);
  tick_slots(a3, 200, 1080);
  check("FW6-01 (a): ... and with 3000 W of house import", a3.reg[274] == 1 && a3.rt.urm.rec.result == RE_APPLIED_VERIFIED && a3.rt.urm.holds == 0);
  check("FW6-01 (a): ... the re-tick starts the 10 minute post-raise watch as before (a gated raise)", a.rt.watch.active && a.rt.urm.raises >= 1);
  // the kept path: the inverter's own clock was NOT read, so the mask is the NTP view alone: the whole test stays (FW5 behaviour)
  static World k;
  fw6_episode(k, 1080, 2000, false);
  tick_slots(k, 200, 1080);
  check("FW6-01 (a): the inverter clock NOT read: the NTP-only mask is not a proof that the slot cannot run (the inverter may be hours off): 2000 + 8985 + 500 > 11000 is HELD (R_RAISE_NO_HEADROOM), nothing ticked",
        k.reg[274] == 0 && k.rt.urm.holds >= 1 && k.rt.urm.last_hold_reason == R_RAISE_NO_HEADROOM && k.rt.urm.stage == UST_R3_WAIT);
  clock_read(k);
  tick_slots(k, 400, 1080);
  check("FW6-01 (a): ... and it completes within the next retry once the clock has been read (it is read every 60 s)", k.reg[274] == 1 && k.rt.urm.rec.result == RE_APPLIED_VERIFIED);
  static World k2;
  fw6_episode(k2, 1080, 1500, false);
  tick_slots(k2, 200, 1080);
  check("FW6-01 (a): ... the same at 1500 W with the clock not read still completes (positive control of the kept path: 1500 + 8985 + 500 = 10985)", k2.reg[274] == 1 && k2.rt.urm.rec.result == RE_APPLIED_VERIFIED && k2.rt.urm.holds == 0);
  // the house alone: nothing is ticked into a breach
  static World h;
  fw6_episode(h, 1080, 10600, true);
  tick_slots(h, 200, 1080);
  check("FW6-01 (a): a house that already imports 10600 W (10600 + 0 + 500 > 11000) holds the re-tick even with the clock read (R_RAISE_NO_HEADROOM): nothing is ticked into a breach that the watch would answer with F4",
        h.reg[274] == 0 && h.rt.urm.holds >= 1 && h.rt.urm.last_hold_reason == R_RAISE_NO_HEADROOM);
  set_est(h, 10500);
  tick_slots(h, 400, 1080);
  check("FW6-01 (a): ... golden: 10500 + 0 + 500 = 11000 is allowed (inclusive)", h.reg[274] == 1 && h.rt.urm.rec.result == RE_APPLIED_VERIFIED);

  // (c) the boundary of the slot model: slot 1 starts at 01:00
  static World e1;
  fw6_episode(e1, 54, 2000, true);
  tick_at(e1, 200, 54, 59);
  check("FW6-01 (c): at 00:54:59 slot 1 starts in 301 s: tickable, the re-tick completes", e1.reg[274] == 1 && e1.rt.urm.rec.result == RE_APPLIED_VERIFIED);
  static World e2;
  fw6_episode(e2, 55, 2000, true);
  tick_at(e2, 200, 55, 1);
  check("FW6-01 (c): at 00:55:01 slot 1 starts in 299 s: not tickable (the slot may run on a clock that is 5 minutes ahead): held with R_BASELINE_TICK_HELD, nothing ticked", e2.reg[274] == 0 && e2.rt.urm.holds >= 1 && e2.rt.urm.last_hold_reason == R_BASELINE_TICK_HELD);
  static World e3;
  fw6_episode(e3, 55, 2000, true);
  tick_at(e3, 200, 55, 0);
  check("FW6-01 (c): at exactly 00:55:00 (300 s) the slot is still inside the margin (the slot model says 'starts within 300 s': the one boundary of every route, unchanged): held", e3.reg[274] == 0 && e3.rt.urm.last_hold_reason == R_BASELINE_TICK_HELD);

  // (b) a slot that runs now keeps the whole test
  static World r;
  fw6_episode(r, 90, 2000, true);  // 01:30: slot 1 runs
  tick_slots(r, 200, 90);
  check("FW6-01 (b): at 01:30 slot 1 RUNS: it is not re-ticked (R_BASELINE_TICK_HELD), whatever the idle rule says: it is not tickable", r.reg[274] == 0 && r.rt.urm.last_hold_reason == R_BASELINE_TICK_HELD);
  static World g;
  init(g, true, false, 185, 0x0000);
  tick(g, 45);
  GateIn gi;
  gi.kind = RK_RETICK_SOURCE;
  gi.live_a = 185;
  gi.grid_active = true;
  set_est(g, 1515);
  GateOut go = r1_gate(g.rt, g.f, gi);
  const bool a1515 = go.decision == GD_ALLOW;
  set_est(g, 1516);
  go = r1_gate(g.rt, g.f, gi);
  check("FW6-01 (b): the gate wrapper of a re-tick that is not stated idle (a slot that runs now): 1515 + 8985 + 500 = 11000 is ALLOWED, 1516 W is HELD (the golden of FW4, unchanged)", a1515 && go.decision == GD_HOLD && go.reason == R_RAISE_NO_HEADROOM);
  gi.idle_slot = true;
  set_est(g, 2000);
  go = r1_gate(g.rt, g.f, gi);
  check("FW6-01 (b): the same step stated idle at 2000 W is ALLOWED (the planned charge is not added), and its estimate and headroom are still reported", go.decision == GD_ALLOW && go.estimate_w == 2000 && go.headroom_valid && go.headroom_w == 8500);
  gi.kind = RK_RAISE_TARGET_GRID;
  go = r1_gate(g.rt, g.f, gi);
  check("FW6-01 (b): ... the idle flag is honoured for the re-tick of a source word only: a Grid slot's target raise stays judged with the planned charge (2000 + 8985 + 500 > 11000: HELD)", go.decision == GD_HOLD && go.reason == R_RAISE_NO_HEADROOM);
  gi.kind = RK_RETICK_SOURCE;
  g.f.batt_ok = false;
  gi.discharge_rule = DR_BY_KIND;
  go = r1_gate(g.rt, g.f, gi);
  check("FW6-01 (b): ... and it does not replace the discharge rule: stated idle but still counting the discharge by kind, a missing battery reading holds the step (R_RAISE_CT_UNTRUSTED)", go.decision == GD_HOLD && go.reason == R_RAISE_CT_UNTRUSTED);
  g.f.batt_ok = true;

  // the URM's own evaluation, with and without the clock view, with the machine's environment
  {
    UrmMachine um;
    um.live.r230 = 185;
    um.rec.latched_ceiling_w = 0;
    UrmStep us;
    us.kind = US_WRITE;
    us.gated = true;
    us.raise_kind = RK_RETICK_SOURCE;
    us.slot = 1;
    us.live_a = 185;
    UrmEnv ue;
    ue.bus_free = true;
    ue.ct_fresh = true;
    ue.ownership_ok = true;
    ue.import_latest_w = 2000;
    ue.import_mean30_w = 2000;
    ue.batt_ok = true;
    ue.batt_discharge_w = 0;
    ue.tickable_mask = 0x01;
    ue.clock_view_ok = true;
    const GateOut proven = urm_gate_eval(um, us, ue);
    ue.clock_view_ok = false;
    const GateOut unproven = urm_gate_eval(um, us, ue);
    ue.clock_view_ok = true;
    ue.tickable_mask = 0x3E;
    const GateOut not_tickable = urm_gate_eval(um, us, ue);
    check("FW6-01 (f): the URM's own evaluation at 2000 W: ALLOWED for a tickable slot with the inverter clock read, HELD (R_RAISE_NO_HEADROOM) with the clock not read and for a slot that is not tickable", proven.decision == GD_ALLOW && unproven.decision == GD_HOLD && unproven.reason == R_RAISE_NO_HEADROOM && not_tickable.decision == GD_HOLD && not_tickable.reason == R_RAISE_NO_HEADROOM);
    ue.tickable_mask = 0x01;
    ue.ct_fresh = false;
    const GateOut stale = urm_gate_eval(um, us, ue);
    ue.ct_fresh = true;
    ue.bus_free = false;
    const GateOut busy = urm_gate_eval(um, us, ue);
    ue.bus_free = true;
    ue.ownership_ok = false;
    const GateOut foreign = urm_gate_eval(um, us, ue);
    ue.ownership_ok = true;
    const GateOut mid = urm_gate_eval(um, us, ue);
    check("FW6-01 (e): every other hold stays for the idle re-tick: a CT that is not fresh (R_RAISE_CT_UNTRUSTED), a busy bus, a foreign writer (REFUSE); with all of them clear it is ALLOWED (the control)",
          stale.decision == GD_HOLD && stale.reason == R_RAISE_CT_UNTRUSTED && busy.decision == GD_HOLD && busy.reason == kReasonBusBusy && foreign.decision == GD_REFUSE && foreign.reason == kReasonForeign && mid.decision == GD_ALLOW);
    f4_trigger(um.f4, F4R_OWNER_STOP, 1000);
    const GateOut f4run = urm_gate_eval(um, us, ue);
    check("FW6-01 (e): ... a running F4 refuses the idle re-tick (R_F4_LATCHED): no raise is made behind a stop that is being made", f4run.decision == GD_REFUSE && f4run.reason == R_F4_LATCHED);
  }

  // (e) the same holds for the whole restore at the runtime level
  static World s;
  init(s, true, true, 60, 0x0001);
  clock_read(s);
  tick_slots(s, 3, 1080);
  r1_stop_grid_charging(s.rt, s.f, "OWNER_STOP");
  tick_slots(s, 40, 1080);
  s.f.obligation_open = false;
  set_est(s, 2000);
  s.ct_on = false;
  tick_slots(s, 70, 1080);  // the CT has been silent for more than 45 s when the owner presses RESTORE_PROFILE
  uint8_t s_refusal = 0;
  r1_recovery_execute(s.rt, s.f, "RESTORE_PROFILE", "", "RESTORE 1", &s_refusal);
  tick_slots(s, 120, 1080);
  check("FW6-01 (e): a CT that went silent holds the evening re-tick (R_RAISE_CT_UNTRUSTED) although the headroom number is not part of the test: a stale CT is not a measurement", s.reg[274] == 0 && s.rt.urm.holds >= 1 && s.rt.urm.last_hold_reason == R_RAISE_CT_UNTRUSTED);
  s.ct_on = true;
  tick_slots(s, 400, 1080);
  check("FW6-01 (e): ... and it completes when the CT is back", s.reg[274] == 1 && s.rt.urm.rec.result == RE_APPLIED_VERIFIED);
  static World bz;
  fw6_episode(bz, 1080, 2000, true);
  bz.f.bus_free = false;
  tick_slots(bz, 100, 1080);
  check("FW6-01 (e): a busy bus: nothing is read or written, the restore waits", bz.reg[274] == 0 && count_writes_to(bz, 274) == 1);
  bz.f.bus_free = true;
  tick_slots(bz, 300, 1080);
  check("FW6-01 (e): ... and it completes when the bus is free", bz.reg[274] == 1 && bz.rt.urm.rec.result == RE_APPLIED_VERIFIED);
  static World ow;
  fw6_episode(ow, 1080, 2000, true);
  ow.f.ownership_ok = false;
  tick_slots(ow, 100, 1080);
  check("FW6-01 (e): a foreign writer (the ownership read differs) holds the idle re-tick with the foreign reason", ow.reg[274] == 0 && ow.rt.urm.holds >= 1 && ow.rt.urm.last_hold_reason == kReasonForeign);
  static World gl;
  fw6_episode(gl, 1080, 2000, true);
  gl.f.grid_connected = false;
  tick_slots(gl, 100, 1080);
  check("FW6-01 (e): a lost grid holds the restore (no restore read is made, nothing is ticked: the islanded CT reads about 0)", gl.reg[274] == 0);

  // (d) the baseline re-tick of a planned stop: written, verified, and the stop is no longer owed (it refused the next Gentle START as another lease)
  static World c2;
  bt_setup(c2, true, 1, 0);
  clock_read(c2);
  set_est(c2, 2000);
  tick_slots(c2, 40, 150);
  check("FW6-01 (d): the baseline re-tick of a planned stop at 02:30 with the house importing 2000 W is written and verified: slot 1 is ticked", c2.reg[274] == 0x0001 && count_writes_to(c2, 274) == 1 && c2.rt.bt.ticked == 1);
  check("FW6-01 (d): ... and the planned stop is no longer owed: the next Gentle START is not refused as another lease (probe p_a2: on 4515eb5 it stayed owed at every retry)", !r1_planned_owed(c2.rt) && !r1_start_in(c2.rt, c2.f, false, 185).other_lease);
  static World c3;
  bt_setup(c3, true, 1, 0);
  clock_read(c3);
  set_est(c3, 3000);
  tick_slots(c3, 40, 150);
  check("FW6-01 (d): ... also at 3000 W", c3.reg[274] == 0x0001 && !r1_planned_owed(c3.rt));
  static World c4;
  bt_setup(c4, true, 1, 0);
  set_est(c4, 2000);
  tick_slots(c4, 120, 150);
  check("FW6-01 (d): the baseline re-tick with the inverter clock NOT read keeps the whole test (kept path): held at 2000 W, still owed", c4.reg[274] == 0 && r1_planned_owed(c4.rt) && c4.rt.bt.have_fail);
  clock_read(c4);
  tick_slots(c4, 200, 150);
  check("FW6-01 (d): ... and it is written once the clock has been read", c4.reg[274] == 0x0001 && !r1_planned_owed(c4.rt));
  static World c5;
  bt_setup(c5, true, 1, 0);
  clock_read(c5);
  set_est(c5, 2000);
  c5.ct_on = false;
  tick_slots(c5, 120, 150);
  check("FW6-01 (d): a baseline re-tick with a silent CT is not made at all (the baseline runs only on a trusted CT)", c5.reg[274] == 0 && r1_planned_owed(c5.rt));
}

// FW6-02 (VF-02, probe p_c): a small R1 record that is owed while a restore run is active (not HOLD) is not attempted: it is OWED, not busy, and the armed Restart override works
static void s_fw6_census_during_restore() {
  static World c;
  fw6_episode(c, 90, 2000, true);  // 01:30: slot 1 runs, the restore waits in R3_WAIT
  tick_slots(c, 30, 90);
  check("FW6-02 (a): the restore run waits (R3_WAIT) with slot 1 running", c.rt.urm.stage == UST_R3_WAIT && urm_active(c.rt.urm));
  const int att0 = c.small_attempts;
  r1_set_inhibit(c.rt, c.f, "SKIP_TONIGHT", c.f.epoch + 7200u);
  tick_slots(c, 600, 90);
  check("FW6-02 (a): the inhibit record is owed and is NOT attempted while the run is active (it is served only when the manager is idle or holding)", c.rt.inhibit_commit_owed && c.small_attempts == att0);
  check("FW6-02 (a): the census is NOT busy for it (on 4515eb5 it said 'an R1 record is being stored' for the whole run, up to 21,600 s, and the override was never available)", !r1_commit_pending(c.rt) && !r1_census_is_busy(c.rt) && census_consistent(c));
  check("FW6-02 (a): ... it is OWED, and a restart LOSES it (the armed Restart override works and says so)", r1_census_is_owed(c.rt) && r1_census_loses(c.rt));
  tick_slots(c, 400, 1080);
  check("FW6-02 (b): when the restore ends (18:00, slot 1 tickable) the held manager serves the record at once", c.rt.urm.stage == UST_HOLD && !c.rt.inhibit_commit_owed && c.small_attempts > att0 && c.small_commits[SMALL_INHIBIT] >= 1);
  check("FW6-02 (b): ... and a restart then loses nothing (the record is stored; the episode is re-opened from its durable record)", !r1_census_loses(c.rt) && !r1_census_is_busy(c.rt) && r1_census_is_owed(c.rt));
  // a failed commit stays owed in every stage; and the other three small records are not busy while the run is active either
  static World d;
  fw6_episode(d, 90, 2000, true);
  tick_slots(d, 30, 90);
  d.rt.planned_commit_owed = true;
  const bool p1 = r1_census_is_busy(d.rt);
  d.rt.planned_commit_owed = false;
  d.rt.settings_commit_owed = true;
  const bool p2 = r1_census_is_busy(d.rt);
  d.rt.settings_commit_owed = false;
  d.rt.ring_commit_owed = true;
  const bool p3 = r1_census_is_busy(d.rt);
  d.rt.ring_commit_owed = false;
  check("FW6-02 (c): the planned stop, the mode and the ring record are not busy during a restore run either (they are owed)", !p1 && !p2 && !p3);
  d.rt.urm.commit_owed = true;
  check("FW6-02 (c): ... but the RECOVERY record's own commit is served first at every stage: busy until it fails", r1_census_is_busy(d.rt) && r1_commit_pending(d.rt));
  d.rt.urm.commit_failed = true;
  check("FW6-02 (c): ... and owed once it failed", !r1_census_is_busy(d.rt) && r1_census_is_owed(d.rt) && r1_census_loses(d.rt));
  d.rt.urm.commit_owed = false;
  d.rt.urm.commit_failed = false;
  // control: the manager idle or holding: a small record is attempted within a second, so it is BUSY until it fails (FW5-08, unchanged)
  static World i;
  init(i, true, false, 185, 0x0001);
  tick(i, 45);
  i.rt.inhibit_commit_owed = true;
  check("FW6-02 (d): control: with the manager IDLE an owed small record is busy (its commit is made within a second)", r1_commit_pending(i.rt) && r1_census_is_busy(i.rt));
  i.rt.urm.stage = UST_HOLD;
  check("FW6-02 (d): ... and with the manager HOLDING", r1_commit_pending(i.rt) && r1_census_is_busy(i.rt));
  i.rt.urm.stage = UST_R3_WAIT;
  check("FW6-02 (d): ... but not while the run waits", !r1_commit_pending(i.rt) && !r1_census_is_busy(i.rt));
  i.rt.urm.stage = UST_HOLD;
  i.rt.small_failed = true;
  check("FW6-02 (d): ... and a failed commit is owed in HOLD too", !r1_commit_pending(i.rt) && r1_census_is_owed(i.rt));
  i.rt.small_failed = false;
  i.rt.urm.stage = UST_HOLD;
  f4_trigger(i.rt.urm.f4, F4R_OWNER_STOP, i.now);
  check("FW6-02 (d): ... and a pending F4 run serves nothing (the census is busy for the F4 run itself, not for the record)", !r1_commit_pending(i.rt) && r1_census_is_busy(i.rt) && std::strstr(r1_census_busy(i.rt), "F4") != nullptr);
  i.rt.urm.f4 = F4Run{};
  i.rt.urm.stage = UST_IDLE;
  tick(i, 3);
  check("FW6-02 (d): control: the record is stored at the first attempt with the manager idle (the idle path is unchanged)", !i.rt.inhibit_commit_owed && i.small_commits[SMALL_INHIBIT] >= 1);
}

// FW6-03 (VF-03, probe p_b): the Dump end held ONLY because the battery reading is not known may still restore the restrictive part
static void s_fw6_dump_end_battery() {
  static World w;
  init(w, true, false, 185, 0x0000);
  tick(w, 45);
  const uint16_t saved[6] = {8000, 8000, 8000, 8000, 8000, 8000};
  set_est(w, -2000);
  w.f.batt_ok = false;
  LegacyRaise lr = r1_legacy_restore_gate(w.rt, w.f, 185, 185, 1000, saved, true, true, true);
  check("FW6-03 (a): the Dump end near a Grid slot with the battery reading not known (the frozen register 190) and the CT at -2000 W: the raise is held (R_RAISE_CT_UNTRUSTED) and it says that ONLY the battery reading holds it", !lr.allowed && lr.reason == R_RAISE_CT_UNTRUSTED && lr.battery_unknown_only);
  set_est(w, 2000);
  lr = r1_legacy_restore_gate(w.rt, w.f, 185, 185, 1000, saved, true, true, true);
  check("FW6-03 (a): ... at 2000 W of import too (the battery taken as known at 0 W leaves 2000 + 7000 + 500 = 9500 <= 11000)", !lr.allowed && lr.battery_unknown_only);
  set_est(w, 4000);
  lr = r1_legacy_restore_gate(w.rt, w.f, 185, 185, 1000, saved, true, true, true);
  check("FW6-03 (b): when the house leaves no room even with the battery taken as known (4000 + 7000 + 500 > 11000) the hold is the room's, not the battery's: the whole attempt waits", !lr.allowed && !lr.battery_unknown_only);
  set_est(w, 2000);
  w.f.batt_ok = true;
  lr = r1_legacy_restore_gate(w.rt, w.f, 185, 185, 1000, saved, true, true, true);
  check("FW6-03 (b): with the battery reading known the raise is allowed and nothing is flagged", lr.allowed && !lr.battery_unknown_only);
  w.f.batt_discharge_w = 3000;
  lr = r1_legacy_restore_gate(w.rt, w.f, 185, 185, 1000, saved, true, true, true);
  check("FW6-03 (b): with the reading KNOWN and the battery covering 3 kW (2000 + 3000 + 7000 + 500 > 11000) the hold is the discharge's, not the reading's: held, and NOT flagged (the whole attempt waits)", !lr.allowed && lr.reason == R_RAISE_NO_HEADROOM && !lr.battery_unknown_only);
  w.f.batt_discharge_w = 0;
  w.f.batt_ok = false;
  lr = r1_legacy_restore_gate(w.rt, w.f, 185, 185, 1000, saved, true, true, false);
  check("FW6-03 (b): a caller that does not end a discharge (the Free Power restores) never needs the battery: allowed, nothing flagged", lr.allowed && !lr.battery_unknown_only);
  lr = r1_legacy_restore_gate(w.rt, w.f, 185, 185, 1000, saved, false, false, true);
  check("FW6-03 (b): with no charge slot near (nothing raises) the Dump end is allowed whatever the battery reads, nothing flagged", lr.allowed && !lr.battery_unknown_only);
  static World st;
  init(st, true, false, 185, 0x0000);
  tick(st, 45);
  st.ct_on = false;
  tick(st, 120);
  set_est(st, 2000);
  st.f.batt_ok = false;
  lr = r1_legacy_restore_gate(st.rt, st.f, 185, 185, 1000, saved, true, true, true);
  check("FW6-03 (c): a CT that is not fresh holds the whole attempt (the battery is not the only reason): nothing flagged", !lr.allowed && !lr.battery_unknown_only);
  static World lt;
  init(lt, true, true, 60, 0x0001);
  tick(lt, 3);
  r1_stop_grid_charging(lt.rt, lt.f, "OWNER_STOP");
  tick(lt, 5);
  set_est(lt, 2000);
  lt.f.batt_ok = false;
  lr = r1_legacy_restore_gate(lt.rt, lt.f, 185, 185, 1000, saved, true, true, true);
  check("FW6-03 (c): the recovery latch (an F4 run, an open episode) holds the whole attempt: nothing flagged", !lr.allowed && lr.reason == R_F4_LATCHED && !lr.battery_unknown_only);
}

// FW6-04 (VF-04, probe p_d): the editor refuses a staged Generator source bit that would leave the saved profile's domain
static void s_fw6_source_guard() {
  static World w;
  editor_world(w, 90);  // 01:30: slot 1 runs; slot 4 starts at 04:00
  set_est(w, 100);
  check("FW6-04 (a): the apply that sets slot 4 (04:00, does not run) to Grid + Generator with mode None is REFUSED with its own reason (4515eb5 allowed it and every later restore ended BLOCKED_LIVE_OUT_OF_DOMAIN: probe p_d)",
        r1_editor_hold(w.rt, w.f, 3, 400, 500, 3000, 80, true, true, 0x00, 1) && w.rt.editor_reason == kEditorSourceOutside && w.rt.editor_held);
  check("FW6-04 (a): ... and the Generator source alone", r1_editor_hold(w.rt, w.f, 3, 400, 500, 3000, 80, false, true, 0x00, 1) && w.rt.editor_reason == kEditorSourceOutside);
  check("FW6-04 (a): ... on a slot that RUNS (slot 1 at 01:30) it is refused with the same reason, before the gate is asked (nothing started, no watch)", r1_editor_hold(w.rt, w.f, 0, 100, 200, 3000, 80, true, true, 0x00, 1) && w.rt.editor_reason == kEditorSourceOutside && !w.rt.editor_raise_pending);
  w.f.slot_source[3] = 0x0001;  // a Grid slot: adding the Generator bit on top of it is an introduction too
  check("FW6-04 (a): ... also on top of an existing Grid tick (Grid to Grid + Generator)", r1_editor_hold(w.rt, w.f, 3, 400, 500, 3000, 80, true, true, 0x00, 1) && w.rt.editor_reason == kEditorSourceOutside);
  w.f.slot_source[3] = 0x0002;  // a slot that already has the Generator bit and no Grid bit: keeping the bit is free
  check("FW6-04 (a): ... and a slot that already carries ONLY the Generator bit keeps it freely (bit 1 is the one that counts, not bit 0)", !r1_editor_hold(w.rt, w.f, 3, 400, 500, 3000, 80, false, true, 0x00, 1));
  w.f.slot_source[3] = 0x0000;
  check("FW6-04 (b): the same slot staged as Grid only (the Generator bit not set) is free (positive control)", !r1_editor_hold(w.rt, w.f, 3, 400, 500, 3000, 80, true, true, 0x00, 0));
  check("FW6-04 (b): a call that does not state the bit (-1, the default) is not refused by it", !r1_editor_hold(w.rt, w.f, 3, 400, 500, 3000, 80, true, true, 0x00));
  w.f.slot_source[3] = 0x0003;  // the slot already carries the Generator bit (set at the inverter display): keeping it is not an introduction
  check("FW6-04 (c): keeping a Generator bit that the slot already has is free (the refusal would block every other edit of that slot)", !r1_editor_hold(w.rt, w.f, 3, 400, 500, 3000, 80, true, true, 0x00, 1));
  check("FW6-04 (c): ... and clearing it (towards the saved profile) is free", !r1_editor_hold(w.rt, w.f, 3, 400, 500, 3000, 80, true, true, 0x00, 0));
  w.f.slot_source[3] = 0x0001;
  w.rt.editor_reason = kReasonNone;
  (void) r1_editor_hold(w.rt, w.f, 6, 400, 500, 3000, 80, true, true, 0x00, 1);
  check("FW6-04 (d): a slot number outside the six is not read past the table (it is not refused by the Generator guard)", w.rt.editor_reason != kEditorSourceOutside);
  check("FW6-04 (d): slot 6 (06:00) is judged the same way (the guard is per slot, not slot 1 only)", r1_editor_hold(w.rt, w.f, 5, 600, 700, 3000, 80, true, true, 0x00, 1) && w.rt.editor_reason == kEditorSourceOutside);
  char hb[201];
  r1_editor_hold_text(kEditorSourceOutside, hb, sizeof(hb));
  const size_t n = std::strlen(hb);
  bool ascii = true;
  for (size_t i = 0; i < n; i++) ascii = ascii && (unsigned char) hb[i] >= 32 && (unsigned char) hb[i] <= 126;
  check("FW6-04 (e): the owner text names the Generator source, says that it is outside the saved profile and would block a restore, ends 'nothing written' and fits the editor's 120 characters (ASCII, at most 119)",
        ascii && n > 60 && n <= 119 && std::strstr(hb, "Generator") != nullptr && std::strstr(hb, "outside the saved profile") != nullptr && std::strstr(hb, "block a restore") != nullptr && std::strstr(hb, "REJECTED - ") == hb && n >= 15 && std::strcmp(hb + n - 15, "nothing written") == 0);
  check("FW6-04 (e): the event line says so too (at most 200 characters, nothing written)", std::strstr(w.rt.last_event, "SOURCE_OUTSIDE_PROFILE") != nullptr && std::strlen(w.rt.last_event) < 200 && std::strstr(w.rt.last_event, "nothing written") != nullptr);
  // WHY (probe p_d): a Generator bit on any slot makes the restore end BLOCKED_LIVE_OUT_OF_DOMAIN while the editor is refused under the latch
  static World d;
  init(d, true, true, 60, 0x0001);
  d.f.tickable_mask = 63;
  d.reg[277] = 0x0003;
  tick(d, 3);
  r1_stop_grid_charging(d.rt, d.f, "OWNER_STOP");
  tick(d, 40);
  d.f.obligation_open = false;
  uint8_t refusal = 0;
  r1_recovery_execute(d.rt, d.f, "RESTORE_PROFILE", "", "RESTORE 1", &refusal);
  tick(d, 120);
  check("FW6-04 (f): WHY the guard exists: a Generator bit left on slot 4 makes the restore end BLOCKED_LIVE_OUT_OF_DOMAIN and the editor is refused under the latch", d.rt.urm.rec.result == RE_BLOCKED_LIVE_OUT_OF_DOMAIN && r1_editor_blocked(d.rt, d.f));
}

// FW6-07 (VF-07): the override says "a restart LOSES it" only once when the reason already names the thing that is lost
static void s_fw6_census_text() {
  check("FW6-07 (a): the reason 'an R1 record is not stored yet' already names what a restart loses", r1_census_reason_names_loss("an R1 record is not stored yet"));
  check("FW6-07 (a): ... and so does 'an END AND KEEP GRID STOPPED request is waiting for its F4 run'", r1_census_reason_names_loss("an END AND KEEP GRID STOPPED request is waiting for its F4 run"));
  check("FW6-07 (a): the other reasons do not (the latch, an owed planned stop, any other term of the census, the empty text)",
        !r1_census_reason_names_loss("a recovery episode is open (the recovery latch is set)") && !r1_census_reason_names_loss("a planned stop still owes its baseline re-tick") && !r1_census_reason_names_loss("a Dump to Grid lease is open") && !r1_census_reason_names_loss(""));
  static World w;
  init(w, true, false, 185, 0x0000);
  tick(w, 45);
  w.rt.inhibit_commit_owed = true;
  w.rt.small_failed = true;
  check("FW6-07 (b): the reason the census gives for a failed small record is exactly the one that names it", r1_census_reason_names_loss(r1_census_owed(w.rt)) && r1_census_loses(w.rt));
  w.rt.inhibit_commit_owed = false;
  w.rt.small_failed = false;
  w.rt.end_keep_pending = true;
  check("FW6-07 (b): ... and so is the one for a waiting END AND KEEP request", r1_census_reason_names_loss(r1_census_owed(w.rt)) && r1_census_loses(w.rt));
}

// -----------------------------------------------------------------------------------------------------------------------------------------------
// Round 7 (FW7): the part I review findings F2-03 (stale slot times behind the idle re-tick) and F2-04 (a DST step behind the inverter-clock view); F2-01 and F2-02 are the Dump restore script (test_fixfw7_behaviour.py)
// -----------------------------------------------------------------------------------------------------------------------------------------------
// the poll cache shows `cache` as the six slot start times while the registers of the inverter (w.reg) may hold others (the display moved a slot less than 90 s ago): the slot facts follow the CACHE
static void tick_cache(World &w, int seconds, uint16_t minute, uint8_t second, const uint16_t *cache) {
  for (int s = 0; s < seconds; s++) {
    fill_slot_table(w, minute, second);
    for (int i = 0; i < 6; i++) w.f.slot_time[i] = cache[i];
    r1_slot_facts_apply(w.f);
    tick(w, 1);
  }
}

// the baseline re-tick of a planned stop owed for slot 1 at minute:30 with the house importing est_w, the cache showing `cache`, the registers `live`, the inverter clock read or not
static void fw7_bt(World &c, const uint16_t *cache, const uint16_t *live, uint16_t minute, int32_t est_w, bool clock, int seconds = 40) {
  bt_setup(c, true, 1, 0);
  if (clock) clock_read(c);
  set_est(c, est_w);
  for (int i = 0; i < 6; i++) c.reg[250 + i] = live[i];
  tick_cache(c, seconds, minute, 30, cache);
}

static void s_fw7_stale_slot_times() {
  const uint16_t old_t[6] = {100, 200, 300, 400, 500, 600};  // the cache: slot 1 01:00-02:00, so at 02:30 it ended 30 minutes ago and is tickable
  const uint16_t new_t[6] = {230, 300, 400, 500, 600, 700};  // the registers: the display moved slot 1 to 02:30-03:00, so it starts NOW (it runs at 02:30:30)
  // (a) the baseline re-tick with a cache that is behind the registers (the reviewer's bt_cache cases): the shortcut is not used, the whole old test applies
  static World a;
  fw7_bt(a, old_t, new_t, 150, 2000, true);
  check("FW7-03 (a): the cache is tickable for slot 1 but the registers say it starts NOW (display change): the slot facts of the cache say tickable (the premise of the finding)", (a.f.tickable_mask & 1u) != 0);
  check("FW7-03 (a): ... the baseline re-tick at 2000 W of house import is HELD (2000 + 8985 + 500 > 11000): slot 1 is NOT ticked, the stop stays owed, no watch (on e58d858: ticked at once, charging started)",
        a.reg[274] == 0 && count_writes_to(a, 274) == 0 && r1_planned_owed(a.rt) && !a.rt.watch.active && a.rt.bt.have_fail && !a.rt.bt.gave_up);
  static World a8;
  fw7_bt(a8, old_t, new_t, 150, 8000, true);
  check("FW7-03 (a): ... and at 8000 W of house import (on e58d858: ticked, about 17 kW of import)", a8.reg[274] == 0 && count_writes_to(a8, 274) == 0 && r1_planned_owed(a8.rt) && !a8.rt.watch.active);
  static World a15;
  fw7_bt(a15, old_t, new_t, 150, 1515, true);
  static World a16;
  fw7_bt(a16, old_t, new_t, 150, 1516, true, 120);
  check("FW7-03 (a): ... golden: with the stale cache the old test is exactly as before FW6: 1515 W completes (1515 + 8985 + 500 = 11000), 1516 W is held",
        a15.reg[274] == 1 && count_writes_to(a15, 274) == 1 && !r1_planned_owed(a15.rt) && a16.reg[274] == 0 && count_writes_to(a16, 274) == 0 && r1_planned_owed(a16.rt));
  static World an;
  fw7_bt(an, old_t, new_t, 150, 2000, false);
  check("FW7-03 (a): ... with the inverter clock not read it is held too (the FW6 path that stays)", an.reg[274] == 0 && r1_planned_owed(an.rt));
  // the read that the baseline now makes: read B (241..293), 53 registers: the source words at offset 33 and the six times at offset 9, ONE read for both
  static World r;
  bt_setup(r, true, 1, 0);
  clock_read(r);
  set_est(r, 2000);
  r.f.bus_free = false;
  tick_slots(r, 45, 150);
  r.f.bus_free = true;
  fill_slot_table(r, 150, 0);
  tick_noio(r, 1);
  R1Io io = r1_next_io(r.rt, r.f);
  const bool read_a = io.kind == IO_READ && io.purpose == IP_BT_READ_A;
  feed_read(r, io);
  io = r1_next_io(r.rt, r.f);
  check("FW7-03 (b): the baseline reads register 230 and then read B (241, 53 registers: the shape of the recovery manager's full read, no new shape for the glue)", read_a && io.kind == IO_READ && io.purpose == IP_BT_READ_SRC && io.reg == 241 && io.count == 53);
  feed_read(r, io);
  bool same_times = true;
  for (int i = 0; i < 6; i++) same_times = same_times && r.rt.bt.times[i] == r.reg[250 + i] && r.rt.bt.src[i] == r.reg[274 + i];
  check("FW7-03 (b): ... the six times and the six source words were taken from that one read", same_times && r.rt.bt.times[0] == 100 && r.rt.bt.times[5] == 600);
  tick_noio(r, 1);
  io = r1_next_io(r.rt, r.f);
  check("FW7-03 (b): ... with the cache showing the times just read the idle shortcut is used: slot 1 (7 h from its start) is written at 2000 W (positive control)", io.kind == IO_WRITE && io.reg == 274 && io.value == 0x0001);
  // (c) the cache changes between the read and the gate (a poll with other times): the stored fresh times no longer equal it: the whole test
  static World g;
  bt_setup(g, true, 1, 0);
  clock_read(g);
  set_est(g, 2000);
  g.f.bus_free = false;
  tick_slots(g, 45, 150);
  g.f.bus_free = true;
  fill_slot_table(g, 150, 0);
  tick_noio(g, 1);
  io = r1_next_io(g.rt, g.f);
  feed_read(g, io);
  io = r1_next_io(g.rt, g.f);
  feed_read(g, io);
  g.f.slot_time[5] = 610;  // a poll lands between the read and the gate with another time for slot 6
  r1_slot_facts_apply(g.f);
  tick_noio(g, 1);
  io = r1_next_io(g.rt, g.f);
  check("FW7-03 (c): the cache changed after the read (slot 6 now 06:10): the times are no longer the ones just read: HELD at 2000 W, nothing written, asked again later", io.kind == IO_NONE && count_writes_to(g, 274) == 0 && g.rt.bt.have_fail && r1_planned_owed(g.rt) && (g.f.tickable_mask & 1u) != 0);
  // (d) VF-01 stays fixed: a fresh cache equal to the registers, slot 1 hours away, completes at 2000 W and 3000 W; the boundary of the slot model is the one of every route (301 s completes, 300 s and 299 s hold)
  static World f2;
  fw7_bt(f2, new_t, new_t, 1080, 2000, true);
  static World f3;
  fw7_bt(f3, old_t, old_t, 1080, 3000, true);
  check("FW7-03 (d): a cache equal to the registers (slot 1 starts in 7 h or more): the baseline re-tick completes at 2000 W and at 3000 W (VF-01 stays fixed)", f2.reg[274] == 1 && !r1_planned_owed(f2.rt) && f3.reg[274] == 1 && !r1_planned_owed(f3.rt) && f3.rt.watch.active);
  static World b1, b2, b3;
  bt_setup(b1, true, 1, 0);
  clock_read(b1);
  set_est(b1, 2000);
  tick_at(b1, 40, 54, 59);
  bt_setup(b2, true, 1, 0);
  clock_read(b2);
  set_est(b2, 2000);
  tick_at(b2, 40, 55, 0);
  bt_setup(b3, true, 1, 0);
  clock_read(b3);
  set_est(b3, 2000);
  tick_at(b3, 40, 55, 1);
  check("FW7-03 (d): slot 1 starts in 301 s (00:54:59): the baseline re-tick completes; in 300 s (00:55:00) and in 299 s (00:55:01) it is not tickable and nothing is read or written", b1.reg[274] == 1 && !r1_planned_owed(b1.rt) && b2.reg[274] == 0 && b2.reads == 0 && b3.reg[274] == 0 && b3.reads == 0);
  static World rn;
  bt_setup(rn, true, 1, 0);
  clock_read(rn);
  set_est(rn, 2000);
  tick_slots(rn, 40, 90);
  check("FW7-03 (d): a slot that RUNS (01:30) is not re-ticked at all (no read is spent on it)", rn.reg[274] == 0 && rn.reads == 0);

  // (e) the recovery manager: the idle shortcut needs the cache to show the saved profile's times (the fresh read of the step equals the profile: urm_ctx_equal)
  static World u;
  fw6_episode(u, 1080, 2000, true);
  const uint16_t drift[6] = {130, 200, 300, 400, 500, 600};  // the cache is behind the profile (slot 1 01:30 instead of 01:00): slot 1 is still hours away, tickable
  tick_cache(u, 200, 1080, 0, drift);
  check("FW7-03 (e): the restore step at 18:00 with the house importing 2000 W and a cache that does not show the saved profile's times: HELD (R_RAISE_NO_HEADROOM: the whole old test), nothing ticked (on e58d858: completed)",
        u.reg[274] == 0 && u.rt.urm.holds >= 1 && u.rt.urm.last_hold_reason == R_RAISE_NO_HEADROOM && u.rt.urm.stage == UST_R3_WAIT);
  tick_slots(u, 400, 1080);
  check("FW7-03 (e): ... and it completes once the cache shows the profile's times (the next poll)", u.reg[274] == 1 && u.rt.urm.rec.result == RE_APPLIED_VERIFIED);
  static World u15;
  fw6_episode(u15, 1080, 1500, true);
  tick_cache(u15, 200, 1080, 0, drift);
  check("FW7-03 (e): ... with the cache behind the profile the old test is as before FW6: 1500 W completes (1500 + 8985 + 500 = 10985)", u15.reg[274] == 1 && u15.rt.urm.rec.result == RE_APPLIED_VERIFIED);
  {
    R1Facts ef;
    ef.profile_class = PC_VALID;
    ef.profile = make_profile(1);
    for (int i = 0; i < 6; i++) ef.slot_time[i] = ef.profile.reg250_255[i];
    ef.inv_view_ok = true;
    R1Runtime er;
    const bool all_ok = r1_env(er, ef).clock_view_ok;
    R1Facts f2x = ef;
    f2x.slot_time[3] = 415;
    const bool differs = r1_env(er, f2x).clock_view_ok;
    R1Facts f3x = ef;
    f3x.inv_view_ok = false;
    const bool no_clock = r1_env(er, f3x).clock_view_ok;
    R1Facts f4x = ef;
    f4x.profile_class = PC_NOT_CAPTURED;
    const bool no_profile = r1_env(er, f4x).clock_view_ok;
    check("FW7-03 (e): the environment states the clock view only with the inverter clock read AND a valid profile AND the cache showing exactly the profile's six times", all_ok && !differs && !no_clock && !no_profile);
  }
}

// FW7-04 (part I review F2-04): a DST step makes the stored difference of the inverter clock wrong by an hour for the rest of the 90 s: the view is not fresh when the dongle's UTC offset is not the one it was read under
static void s_fw7_dst() {
  check("FW7-04 (c): the UTC offset of the dongle's clock from its local time of day and the epoch: 3600 s in British summer time, 0 in winter, across midnight and at both DST steps of 2026 (25 Oct: 00:30 UTC is 01:30 BST, 01:30 UTC is 01:30 GMT; 29 Mar: 00:30 UTC is 00:30 GMT, 01:30 UTC is 02:30 BST)",
        r1_utc_offset_s(5400, 1792888200u) == 3600 && r1_utc_offset_s(5400, 1792891800u) == 0 && r1_utc_offset_s(1800, 1774744200u) == 0 && r1_utc_offset_s(9000, 1774747800u) == 3600 && r1_utc_offset_s(1800, 1792884600u) == 3600 &&
            r1_utc_offset_s(43200, 1797422400u) == 0 && r1_utc_offset_s(84600, 1792888200u) == -3600);
  R1Runtime rt;
  r1_note_inverter_clock(rt, 100000, 0, 3600);  // read at 01:59 BST (UTC offset 3600 s)
  check("FW7-04 (a): a read is fresh under the offset it was read under (50 s old)", r1_inverter_clock_fresh(rt, 150000, 3600));
  check("FW7-04 (a): ... and NOT fresh once the dongle's offset has stepped to 0 (the autumn step), although it is only 50 s old (on e58d858: fresh for the rest of the 90 s)", !r1_inverter_clock_fresh(rt, 150000, 0));
  check("FW7-04 (a): ... nor after the spring step (0 to 3600) for a read taken at offset 0", [&]() {
    R1Runtime x;
    r1_note_inverter_clock(x, 100000, 0, 0);
    return r1_inverter_clock_fresh(x, 150000, 0) && !r1_inverter_clock_fresh(x, 150000, 3600);
  }());
  r1_note_inverter_clock(rt, 160000, 3600, 0);  // the next read after the step: the inverter is an hour ahead of the new local time
  check("FW7-04 (a): the next read (taken under the new offset) is fresh again; the 90 s bound and the plausibility bound are unchanged", r1_inverter_clock_fresh(rt, 200000, 0) && !r1_inverter_clock_fresh(rt, 250001, 0) && [&]() {
    R1Runtime x;
    r1_note_inverter_clock(x, 100000, 43201, 0);
    return !r1_inverter_clock_fresh(x, 100000, 0);
  }());
  check("FW7-04 (a): the two-argument call (offset 0) of the older callers keeps its meaning for a read taken at offset 0", [&]() {
    R1Runtime x;
    r1_note_inverter_clock(x, 100000, 5);
    return r1_inverter_clock_fresh(x, 150000) && r1_inverter_clock_fresh(x, 150000, 0) && !r1_inverter_clock_fresh(x, 150000, 3600);
  }());
  // the manual clock sync guard takes the offset from the facts: after a step it cannot show that the sync changes nothing, so it refuses while a Grid slot is live after it
  static World w;
  editor_world(w, 90);  // slots start 01:00, 02:00 .. 06:00; only slot 1 has a Grid source; register 232 bit 0 set (the table of the FW3 guard tests)
  fill_slot_table(w, 90, 0);  // 01:30:00, slot 1 (Grid) runs at the corrected time
  w.rt.inv_clock_have = false;
  r1_note_inverter_clock(w.rt, w.now, 0, 0);
  w.f.utc_offset_s = 0;
  const bool same = r1_sync_hold(w.rt, w.f);
  const uint8_t same_reason = w.rt.sync_reason;
  w.f.utc_offset_s = 3600;  // the dongle's clock stepped since the read
  const bool stepped = r1_sync_hold(w.rt, w.f);
  const uint8_t stepped_reason = w.rt.sync_reason;
  check("FW7-04 (b): the manual Sync guard: under the offset of the read a sync that changes nothing is allowed; after a step of the dongle's offset it is REFUSED (SH_CLOCK_UNKNOWN: the clock cannot be shown to agree)", !same && same_reason == SH_NONE && stepped && stepped_reason == SH_CLOCK_UNKNOWN);
}

// -----------------------------------------------------------------------------------------------------------------------------------------------
// Round 8 (FW8): the part J review finding V3-01: the battery's discharge is not counted for a slot the tick treats as tickable ONLY when the slot times the decision relies on are the times of the step's own fresh read
// -----------------------------------------------------------------------------------------------------------------------------------------------
// the baseline re-tick of a planned stop owed for slot 1 at minute:30 with the house importing est_w and the battery covering batt_w (the battery reading known unless batt_known is false), the cache showing `cache`, the registers `live`
static void fw8_bt(World &c, const uint16_t *cache, const uint16_t *live, uint16_t minute, int32_t est_w, int32_t batt_w, bool clock, bool batt_known = true, int seconds = 40) {
  bt_setup(c, true, 1, 0);
  if (clock) clock_read(c);
  set_est(c, est_w);
  c.f.batt_ok = batt_known;
  c.f.batt_discharge_w = batt_w;
  for (int i = 0; i < 6; i++) c.reg[250 + i] = live[i];
  tick_cache(c, seconds, minute, 30, cache);
}

// the recovery manager's restore of an owner-stopped episode at minute:second with the profile (and the registers) showing `prof`, the house importing est_w and the battery covering batt_w; the restore is asked, then run with the cache showing `cache`
static void fw8_urm(World &u, const uint16_t *prof, const uint16_t *cache, uint16_t minute, uint8_t second, int32_t est_w, int32_t batt_w, int ticks = 200) {
  init(u, true, true, 60, 0x0001);
  for (int i = 0; i < 6; i++) {
    u.f.profile.reg250_255[i] = prof[i];
    u.reg[250 + i] = prof[i];
  }
  u.f.profile = seal_profile_v2(u.f.profile);
  clock_read(u);
  tick_at(u, 3, minute, second);
  r1_stop_grid_charging(u.rt, u.f, "OWNER_STOP");
  tick_at(u, 40, minute, second);
  u.f.obligation_open = false;
  u.f.batt_ok = true;
  u.f.batt_discharge_w = batt_w;
  set_est(u, est_w);
  uint8_t refusal = 0;
  r1_recovery_execute(u.rt, u.f, "RESTORE_PROFILE", "", "RESTORE 1", &refusal);
  tick_cache(u, ticks, minute, second, cache);
}

static void s_fw8_stale_discharge() {
  const uint16_t old_t[6] = {100, 200, 300, 400, 500, 600};    // the cache: slot 1 01:00-02:00, so at 02:30 it ended 30 minutes ago and at 18:00 it starts in 7 h: tickable at both
  const uint16_t new_t[6] = {230, 300, 400, 500, 600, 700};    // the registers: the display moved slot 1 to 02:30-03:00, so it starts NOW (it runs at 02:30:30)
  const uint16_t far_t[6] = {500, 600, 700, 800, 900, 1000};   // the registers: the display moved slot 1 to 05:00: hours away (tickable by the registers too)
  // (a) the baseline re-tick, stale cache, the display moved so that slot 1 starts NOW, the battery covers the house (CT 0): the discharge counts, the tick is HELD (the reviewer's bt_batt cases; on bb0a4f34: ticked, reg 274 = 1)
  static World a3, a6, an;
  fw8_bt(a3, old_t, new_t, 150, 0, 3000, true);
  fw8_bt(a6, old_t, new_t, 150, 0, 6000, true);
  fw8_bt(an, old_t, new_t, 150, 0, 6000, false);
  check("FW8-01 (a): the premise: the cache says slot 1 is tickable while the registers say it starts NOW (display change)", (a3.f.tickable_mask & 1u) != 0 && a3.reg[250] == 230);
  check("FW8-01 (a): stale cache, CT 0, the battery covering 3000 W: the baseline re-tick is HELD (0 + 3000 + 8985 + 500 > 11000: R_RAISE_NO_HEADROOM), slot 1 is NOT ticked, the stop stays owed, no watch (on bb0a4f34: ticked, import about 12 kW)",
        a3.reg[274] == 0 && count_writes_to(a3, 274) == 0 && r1_planned_owed(a3.rt) && !a3.rt.watch.active && a3.rt.bt.have_fail && !a3.rt.bt.gave_up && a3.rt.gate_reason == R_RAISE_NO_HEADROOM);
  check("FW8-01 (a): ... the battery covering 6000 W (on bb0a4f34: ticked, import about 15 kW)", a6.reg[274] == 0 && count_writes_to(a6, 274) == 0 && r1_planned_owed(a6.rt) && !a6.rt.watch.active && a6.rt.gate_reason == R_RAISE_NO_HEADROOM);
  check("FW8-01 (a): ... and with the inverter clock not read (the discharge term does not depend on the clock)", an.reg[274] == 0 && count_writes_to(an, 274) == 0 && r1_planned_owed(an.rt) && an.rt.gate_reason == R_RAISE_NO_HEADROOM);
  static World au;
  fw8_bt(au, old_t, new_t, 150, 0, 0, true, false);
  check("FW8-01 (a): ... a stale cache and NO battery reading: HELD too (the whole old test needs the reading: R_RAISE_CT_UNTRUSTED; the DR_NEVER step needed none)", au.reg[274] == 0 && r1_planned_owed(au.rt) && au.rt.gate_reason == R_RAISE_CT_UNTRUSTED);

  // (b) stale cache, the display moved to a time hours away: the whole old test (the sum: est + the planned charge + the discharge + 500 W against 11000 W)
  static World b3, b15, b16;
  fw8_bt(b3, old_t, far_t, 150, 0, 3000, true);
  fw8_bt(b15, old_t, far_t, 150, 0, 1515, true);
  fw8_bt(b16, old_t, far_t, 150, 0, 1516, true, true, 120);
  check("FW8-01 (b): stale cache, registers say slot 1 starts in hours, the battery covering 3000 W: HELD (the whole old sum: 0 + 3000 + 8985 + 500 > 11000), nothing written (on bb0a4f34: ticked)", b3.reg[274] == 0 && count_writes_to(b3, 274) == 0 && r1_planned_owed(b3.rt) && b3.rt.gate_reason == R_RAISE_NO_HEADROOM);
  check("FW8-01 (b): ... golden: with the stale cache a discharge of 1515 W completes (1515 + 8985 + 500 = 11000), 1516 W is held (on bb0a4f34: both ticked)",
        b15.reg[274] == 1 && count_writes_to(b15, 274) == 1 && !r1_planned_owed(b15.rt) && b15.rt.watch.active && b16.reg[274] == 0 && count_writes_to(b16, 274) == 0 && r1_planned_owed(b16.rt));
  tick_cache(b3, 150, 150, 30, far_t);  // the next poll: the cache now shows the registers
  check("FW8-01 (b): ... it converges: once the cache shows the times of the registers (the next poll, at most 60 s later) the discharge is not counted again and the re-tick completes at the next retry (60 s)",
        b3.reg[274] == 1 && !r1_planned_owed(b3.rt) && b3.rt.watch.active && !b3.rt.bt.gave_up);

  // (c) fresh equal times (the cache is the registers): VF-01 and FW5-01 stay fixed
  static World c3, c6, cn, cn2, cu;
  fw8_bt(c3, old_t, old_t, 1080, 0, 3000, true);
  fw8_bt(c6, old_t, old_t, 1080, 2000, 6000, true);
  fw8_bt(cn, old_t, old_t, 1080, 0, 3000, false);
  fw8_bt(cn2, old_t, old_t, 1080, 1515, 3000, false);
  fw8_bt(cu, old_t, old_t, 1080, 0, 0, true, false);
  check("FW8-01 (c): a cache equal to the registers, slot 1 starts in 7 h, CT 0, the battery covering 3000 W: the re-tick COMPLETES (FW5-01 and VF-01 stay fixed: the discharge is not counted, the planned charge is not added)",
        c3.reg[274] == 1 && count_writes_to(c3, 274) == 1 && !r1_planned_owed(c3.rt) && c3.rt.watch.active && c3.rt.gate_reason == kReasonNone);
  check("FW8-01 (c): ... also at 2000 W of house import with the battery covering 6000 W", c6.reg[274] == 1 && !r1_planned_owed(c6.rt));
  check("FW8-01 (c): ... with the inverter clock NOT read the discharge is still not counted (the slot times alone decide, as FW5-01 left it): 0 W and 1515 W of house import with the battery covering 3000 W complete (the planned charge is counted: 1515 + 8985 + 500 = 11000)",
        cn.reg[274] == 1 && !r1_planned_owed(cn.rt) && cn2.reg[274] == 1 && !r1_planned_owed(cn2.rt));
  check("FW8-01 (c): ... and with no battery reading (nothing is asked of it for a slot that cannot start now)", cu.reg[274] == 1 && !r1_planned_owed(cu.rt));
  // the boundary of the slot model is unchanged: 301 s completes (with the battery covering the house), 300 s and 299 s are not tickable (nothing read, nothing written)
  static World s1, s2, s3;
  bt_setup(s1, true, 1, 0);
  clock_read(s1);
  set_est(s1, 0);
  s1.f.batt_discharge_w = 3000;
  tick_at(s1, 40, 54, 59);
  bt_setup(s2, true, 1, 0);
  clock_read(s2);
  set_est(s2, 0);
  s2.f.batt_discharge_w = 3000;
  tick_at(s2, 40, 55, 0);
  bt_setup(s3, true, 1, 0);
  clock_read(s3);
  set_est(s3, 0);
  s3.f.batt_discharge_w = 3000;
  tick_at(s3, 40, 55, 1);
  check("FW8-01 (c): slot 1 starts in 301 s with the battery covering 3000 W: the baseline re-tick completes; in 300 s and in 299 s it is not tickable and nothing is read or written", s1.reg[274] == 1 && !r1_planned_owed(s1.rt) && s2.reg[274] == 0 && s2.reads == 0 && s3.reg[274] == 0 && s3.reads == 0);
  static World rn;
  bt_setup(rn, true, 1, 0);
  clock_read(rn);
  set_est(rn, 0);
  rn.f.batt_discharge_w = 3000;
  tick_slots(rn, 40, 90);
  check("FW8-01 (c): a slot that RUNS (01:30) is not re-ticked at all, whatever the battery does", rn.reg[274] == 0 && rn.reads == 0);

  // (d) the cache changes between the read and the gate (a poll with other times): the times of the fresh read are no longer the cache's: the discharge counts again
  static World g;
  bt_setup(g, true, 1, 0);
  clock_read(g);
  set_est(g, 0);
  g.f.batt_ok = true;
  g.f.batt_discharge_w = 3000;
  g.f.bus_free = false;
  tick_slots(g, 45, 1080);
  g.f.bus_free = true;
  fill_slot_table(g, 1080, 0);
  tick_noio(g, 1);
  R1Io io = r1_next_io(g.rt, g.f);
  feed_read(g, io);
  io = r1_next_io(g.rt, g.f);
  feed_read(g, io);
  g.f.slot_time[5] = 610;  // a poll lands between the read and the gate with another time for slot 6
  r1_slot_facts_apply(g.f);
  tick_noio(g, 1);
  io = r1_next_io(g.rt, g.f);
  check("FW8-01 (d): the cache changed after the read (slot 6 now 06:10), the battery covering 3000 W: HELD at the gate, nothing written, asked again later (on bb0a4f34: written)", io.kind == IO_NONE && count_writes_to(g, 274) == 0 && g.rt.bt.have_fail && r1_planned_owed(g.rt) && (g.f.tickable_mask & 1u) != 0 && g.rt.gate_reason == R_RAISE_NO_HEADROOM);

  // (e) the recovery manager: the discharge is not counted only while the cache shows the saved profile's six times
  const uint16_t drift[6] = {130, 200, 300, 400, 500, 600};  // the cache behind the profile (slot 1 01:30 instead of 01:00): still hours away at 18:00, so tickable
  static World u, uh;
  fw8_urm(u, old_t, drift, 1080, 0, 0, 3000);
  check("FW8-01 (e): the restore at 18:00, the battery covering 3000 W, CT 0, a cache that does not show the saved profile's times: HELD (R_RAISE_NO_HEADROOM: the discharge counts, the whole old sum), slot 1 is not ticked (on bb0a4f34: completed)",
        u.reg[274] == 0 && u.rt.urm.holds >= 1 && u.rt.urm.last_hold_reason == R_RAISE_NO_HEADROOM && u.rt.urm.stage == UST_R3_WAIT);
  tick_cache(u, 400, 1080, 0, old_t);
  check("FW8-01 (e): ... it converges: once the cache shows the profile's times (the next poll) the restore completes (RE_APPLIED_VERIFIED)", u.reg[274] == 1 && u.rt.urm.rec.result == RE_APPLIED_VERIFIED);
  fw8_urm(uh, new_t, old_t, 150, 30, 0, 3000);
  check("FW8-01 (e): the hazard: the saved profile has slot 1 at 02:30 (it RUNS at 02:30:30) while the stale cache still shows 01:00 (tickable): the battery covering 3000 W: HELD, slot 1 is not ticked (on bb0a4f34: ticked, import about 12 kW)",
        uh.reg[274] == 0 && uh.rt.urm.holds >= 1 && uh.rt.urm.last_hold_reason == R_RAISE_NO_HEADROOM && (uh.f.tickable_mask & 1u) != 0 && uh.rt.urm.rec.result != RE_APPLIED_VERIFIED);
  static World uc, uc6;
  fw8_urm(uc, old_t, old_t, 1080, 0, 0, 3000);
  fw8_urm(uc6, old_t, old_t, 1080, 0, 2000, 6000);
  check("FW8-01 (e): a cache that shows the profile's times (18:00, slot 1 in 7 h), the battery covering 3000 W and CT 0: completes without a hold (FW5-01 stays fixed); also at 2000 W of house import with 6000 W of battery (FW6-01 / FW7-03)",
        uc.reg[274] == 1 && uc.rt.urm.rec.result == RE_APPLIED_VERIFIED && uc.rt.urm.holds == 0 && uc6.reg[274] == 1 && uc6.rt.urm.rec.result == RE_APPLIED_VERIFIED && uc6.rt.urm.holds == 0);
  {
    // the URM's own evaluation: the rule is decided by the tickable mask AND the slot-times fact of the environment
    UrmMachine um;
    um.live.r230 = 185;
    um.rec.latched_ceiling_w = 0;
    UrmStep us;
    us.kind = US_WRITE;
    us.gated = true;
    us.raise_kind = RK_RETICK_SOURCE;
    us.slot = 1;
    us.live_a = 185;
    UrmEnv ue;
    ue.bus_free = true;
    ue.ct_fresh = true;
    ue.ownership_ok = true;
    ue.import_latest_w = 0;
    ue.import_mean30_w = 0;
    ue.batt_ok = true;
    ue.batt_discharge_w = 4000;
    ue.tickable_mask = 0x01;
    const bool default_ok = urm_gate_eval(um, us, ue).decision == GD_ALLOW;  // the default of the new fact is "known": FW5-01 as before
    ue.times_view_ok = true;
    const bool times_ok = urm_gate_eval(um, us, ue).decision == GD_ALLOW;
    ue.times_view_ok = false;
    const GateOut stale = urm_gate_eval(um, us, ue);
    ue.batt_ok = false;
    const GateOut stale_unknown = urm_gate_eval(um, us, ue);
    ue.batt_ok = true;
    ue.batt_discharge_w = 1500;
    ue.clock_view_ok = true;
    const GateOut stale_clock = urm_gate_eval(um, us, ue);
    ue.batt_discharge_w = 0;
    ue.import_latest_w = 3000;
    ue.import_mean30_w = 3000;
    const GateOut stale_idle = urm_gate_eval(um, us, ue);  // a cache that is behind is no proof for the idle shortcut either, whatever the clock fact says (the glue never states that combination: the model and the header agree on it)
    ue.times_view_ok = true;
    const GateOut fresh_idle = urm_gate_eval(um, us, ue);
    check("FW8-01 (f): the URM's own gate evaluation: a re-tick of slot 1 with the battery covering 4000 W is ALLOWED when the cache shows the profile's times (and by default), HELD when it does not (the discharge counts: 4000 + 8985 + 500 > 11000), HELD with no battery reading, and a 1500 W discharge fits (1500 + 8985 + 500 = 10985) even then",
          default_ok && times_ok && stale.decision == GD_HOLD && stale.reason == R_RAISE_NO_HEADROOM && stale_unknown.decision == GD_HOLD && stale_unknown.reason == R_RAISE_CT_UNTRUSTED && stale_clock.decision == GD_ALLOW);
    check("FW8-01 (f): ... and a cache that does not show the profile's times does not state the idle shortcut even when the clock fact is true (3000 W of house import: 3000 + 8985 + 500 > 11000 HELD), while the same step with the times fact true is ALLOWED (the house import alone)",
          stale_idle.decision == GD_HOLD && stale_idle.reason == R_RAISE_NO_HEADROOM && fresh_idle.decision == GD_ALLOW);
  }
  {
    R1Facts ef;
    ef.profile_class = PC_VALID;
    ef.profile = make_profile(1);
    for (int i = 0; i < 6; i++) ef.slot_time[i] = ef.profile.reg250_255[i];
    ef.inv_view_ok = false;
    R1Runtime er;
    const UrmEnv same = r1_env(er, ef);  // the inverter clock NOT read: the times fact is true, the clock fact is false
    R1Facts f2x = ef;
    f2x.slot_time[3] = 415;
    const UrmEnv differs = r1_env(er, f2x);
    R1Facts f3x = ef;
    f3x.profile_class = PC_NOT_CAPTURED;
    const UrmEnv no_profile = r1_env(er, f3x);
    R1Facts f4x = ef;
    f4x.inv_view_ok = true;
    const UrmEnv all_ok = r1_env(er, f4x);
    check("FW8-01 (g): the environment states the slot-times fact for a valid profile AND the cache showing exactly the profile's six times, whatever the inverter clock did; the clock fact keeps its meaning (needs the clock too)",
          same.times_view_ok && !same.clock_view_ok && !differs.times_view_ok && !differs.clock_view_ok && !no_profile.times_view_ok && !no_profile.clock_view_ok && all_ok.times_view_ok && all_ok.clock_view_ok);
  }
}

// -----------------------------------------------------------------------------------------------------------------------------------------------
// Supply limit (21 Dec 2026): the incoming supply limit is ONE persisted owner setting in amps; its cap (supply_cap_w) bounds the import ceiling. The compile-time constant kImportCeilingMaxW (19,000 W) is only the
// hard ENVELOPE. LAYERING: the 11 kW limit at the factory 63 A must not rest on the YAML min() alone, so every value that is used or stored passes the LIVE cap first (ceiling_in_force_w, ceiling_fact_w,
// lease_restore_ceiling(cap), r1_lease_want(cap_w), plan_check(supply_cap_w)). Every 11,000 W pin of the old harness is kept at cap = 11000 and the cap is an EXPLICIT argument.
// -----------------------------------------------------------------------------------------------------------------------------------------------
static bool sc_breach(int32_t fact_w, int32_t mean, int32_t latest) {
  R1Facts g;
  g.ceiling_latched_w = fact_w;
  g.import_mean30_w = mean;
  g.import_latest_w = latest;
  return r1_breach(g);
}

static LeaseRecordV2 sc_want(uint32_t ceiling_w, uint32_t cap_w) {
  R1LeaseIn in = open_lease_in();
  in.ceiling_w = ceiling_w;
  in.cap_w = cap_w;
  return r1_lease_want(in);
}

static void s_supply_cap() {
  // ---- the cap function: whole kilowatts, rounded down, saturating at the envelope ----
  check("supply cap: 63 A (the factory supply limit) gives exactly today's 11,000 W", supply_cap_w(63) == 11000 && supply_cap_w(kSupplyLimitFactoryA) == kImportCeilingDefaultW);
  check("supply cap: 100 A (the hard maximum) gives 19,000 W, the hard envelope", supply_cap_w(100) == 19000 && supply_cap_w(kSupplyLimitHardMaxA) == kImportCeilingMaxW);
  check("supply cap: 25 A (the lowest setting) gives 3,000 W, the plan minimum", supply_cap_w(25) == 3000 && supply_cap_w(kSupplyLimitMinA) >= kImportCeilingFloorW);
  check("supply cap: the steps of whole kilowatts: 40 A 6 kW, 59 A 10 kW, 60 A 10 kW, 61 to 64 A 11 kW, 65 and 66 A 12 kW, 70 A 13 kW, 80 A 15 kW, 90 A 17 kW, 99 A 19 kW",
        supply_cap_w(40) == 6000 && supply_cap_w(59) == 10000 && supply_cap_w(60) == 10000 && supply_cap_w(61) == 11000 && supply_cap_w(62) == 11000 && supply_cap_w(64) == 11000 &&
            supply_cap_w(65) == 12000 && supply_cap_w(66) == 12000 && supply_cap_w(70) == 13000 && supply_cap_w(80) == 15000 && supply_cap_w(90) == 17000 && supply_cap_w(99) == 19000);
  check("supply cap: below the margin there is no cap (0): 0, 10, 13 A; 14 A is 1,000 W", supply_cap_w(0) == 0 && supply_cap_w(10) == 0 && supply_cap_w(13) == 0 && supply_cap_w(14) == 1000);
  check("supply cap: an amps value above the hard maximum counts as the hard maximum (101, 1000, the largest 32-bit value): 19,000 W", supply_cap_w(101) == 19000 && supply_cap_w(1000) == 19000 && supply_cap_w(4294967295u) == 19000);
  {
    bool mono = true, kw = true, fits = true;
    int32_t prev = 0;
    for (uint32_t a = 0; a <= 130; a++) {
      const int32_t c = supply_cap_w(a);
      mono = mono && c >= prev;
      kw = kw && c % 1000 == 0 && c <= kImportCeilingMaxW;
      if (a >= kSupplyLimitMinA && a <= kSupplyLimitHardMaxA) fits = fits && c + kSupplyMarginW <= (int32_t) a * kSupplyMinVoltageV && c >= kImportCeilingFloorW;
      prev = c;
    }
    check("supply cap: over 0 to 130 A the cap never falls, is a whole number of kilowatts, never above the envelope, and for every accepted setting plus the 2,000 W margin fits amps x 216 V (and reaches 3,000 W)", mono && kw && fits);
  }
  check("supply limit: the accepted range is 25 to 100 A", !supply_limit_amps_ok(24) && supply_limit_amps_ok(25) && supply_limit_amps_ok(63) && supply_limit_amps_ok(100) && !supply_limit_amps_ok(101) && !supply_limit_amps_ok(0) && !supply_limit_amps_ok(-63));
  check("supply limit: the integrity value of the factory setting is 63012534 (the YAML substitution ecco_supply_limit_default_check)", supply_limit_check(63) == 63012534u && supply_limit_check(63) == 63u * kSupplyLimitCheckMul + kSupplyLimitCheckAdd);
  {
    bool distinct = true;
    for (int32_t a = 25; a <= 100; a++)
      for (int32_t b = a + 1; b <= 100; b++) distinct = distinct && supply_limit_check(a) != supply_limit_check(b);
    check("supply limit: the integrity value differs for every accepted amps value (a value written under another setting is caught)", distinct);
  }
  check("supply limit boot validation: range first, then the integrity value (VALID only when both hold)",
        supply_limit_defect(63, supply_limit_check(63)) == kSupplyLimitOk && supply_limit_defect(25, supply_limit_check(25)) == kSupplyLimitOk && supply_limit_defect(100, supply_limit_check(100)) == kSupplyLimitOk &&
            supply_limit_defect(63, supply_limit_check(63) + 1u) == kSupplyLimitDefectCheck && supply_limit_defect(63, 0u) == kSupplyLimitDefectCheck && supply_limit_defect(63, supply_limit_check(64)) == kSupplyLimitDefectCheck &&
            supply_limit_defect(24, supply_limit_check(24)) == kSupplyLimitDefectRange && supply_limit_defect(101, supply_limit_check(101)) == kSupplyLimitDefectRange &&
            supply_limit_defect(0, supply_limit_check(0)) == kSupplyLimitDefectRange && supply_limit_defect(-1, 0u) == kSupplyLimitDefectRange && supply_limit_defect(2147483647, 0u) == kSupplyLimitDefectRange);
  check("supply limit: a freshly erased flash (0 and 0) is INVALID, not a silent 0 A or a silent 63 A with a valid mark", supply_limit_defect(0, 0u) == kSupplyLimitDefectRange);

  // ---- the live cap: an INVALID or out-of-range setting is the FACTORY 63 A cap, never a larger value ----
  check("live cap: a VALID setting gives its own cap (25 A 3,000 W, 40 A 6,000 W, 63 A 11,000 W, 100 A 19,000 W)", live_cap_w(true, 25) == 3000 && live_cap_w(true, 40) == 6000 && live_cap_w(true, 63) == 11000 && live_cap_w(true, 100) == 19000);
  check("live cap: an INVALID setting is the factory 63 A cap whatever the amps say (100 A and 25 A both read 11,000 W)", live_cap_w(false, 100) == 11000 && live_cap_w(false, 25) == 11000 && live_cap_w(false, 63) == 11000 && live_cap_w(false, 0) == 11000);
  check("live cap: an out-of-range amps value is the factory cap even when marked VALID (a corrupt RAM value cannot raise or lower it)", live_cap_w(true, 24) == 11000 && live_cap_w(true, 101) == 11000 && live_cap_w(true, 0) == 11000 && live_cap_w(true, -5) == 11000);
  check("bounded cap: a cap handed to the pure functions is brought into 3,000 W .. the envelope (0, negative and 2,999 W become 3,000 W; 19,001 and 100,000 become 19,000 W)",
        bounded_cap_w(0) == 3000 && bounded_cap_w(-1) == 3000 && bounded_cap_w(2999) == 3000 && bounded_cap_w(3000) == 3000 && bounded_cap_w(11000) == 11000 && bounded_cap_w(19000) == 19000 && bounded_cap_w(19001) == 19000 &&
            bounded_cap_w(100000) == 19000 && bounded_cap_w(-2147483647) == 3000);

  // ---- the ceiling functions: the DEFAULT stays 11,000 W after a raise; the cap only ever lowers; the envelope is the last resort ----
  check("effective_ceiling_w: 0 and below mean the 11,000 W DEFAULT (not the envelope), a value is kept up to the envelope and clamped there", effective_ceiling_w(0) == 11000 && effective_ceiling_w(-1) == 11000 &&
        effective_ceiling_w(3000) == 3000 && effective_ceiling_w(11000) == 11000 && effective_ceiling_w(11001) == 11001 && effective_ceiling_w(18999) == 18999 && effective_ceiling_w(19000) == 19000 &&
        effective_ceiling_w(19001) == 19000 && effective_ceiling_w(2147483647) == 19000);
  check("ceiling in force at the factory cap (11,000 W): nothing latched 11,000 W; 3,000, 8,000 and 11,000 W kept; 11,001, 15,000, 19,000 and 25,000 W all 11,000 W (the 11 kW limit does not rest on the envelope)",
        ceiling_in_force_w(0, 11000) == 11000 && ceiling_in_force_w(3000, 11000) == 3000 && ceiling_in_force_w(8000, 11000) == 8000 && ceiling_in_force_w(11000, 11000) == 11000 && ceiling_in_force_w(11001, 11000) == 11000 &&
            ceiling_in_force_w(15000, 11000) == 11000 && ceiling_in_force_w(19000, 11000) == 11000 && ceiling_in_force_w(25000, 11000) == 11000);
  check("ceiling in force at the envelope cap (19,000 W, a 100 A supply): NOTHING latched stays the 11,000 W DEFAULT (Option Y); a latch up to the cap is kept; above it 19,000 W",
        ceiling_in_force_w(0, 19000) == 11000 && ceiling_in_force_w(11000, 19000) == 11000 && ceiling_in_force_w(15000, 19000) == 15000 && ceiling_in_force_w(19000, 19000) == 19000 && ceiling_in_force_w(19001, 19000) == 19000 &&
            ceiling_in_force_w(25000, 19000) == 19000);
  check("ceiling in force at intermediate caps: 12,000 W cap keeps 12,000 and lowers 15,000; a 6,000 W cap lowers the 11,000 W default to 6,000 W and keeps 5,000 W",
        ceiling_in_force_w(12000, 12000) == 12000 && ceiling_in_force_w(15000, 12000) == 12000 && ceiling_in_force_w(0, 12000) == 11000 && ceiling_in_force_w(0, 6000) == 6000 && ceiling_in_force_w(8000, 6000) == 6000 &&
            ceiling_in_force_w(5000, 6000) == 5000 && ceiling_in_force_w(0, 3000) == 3000);
  check("ceiling in force with a corrupt cap: never 0, never above the envelope (a cap of 0 or below is 3,000 W; 100,000 W is the envelope)", ceiling_in_force_w(0, 0) == 3000 && ceiling_in_force_w(0, -1) == 3000 && ceiling_in_force_w(15000, 0) == 3000 &&
        ceiling_in_force_w(15000, 100000) == 15000 && ceiling_in_force_w(25000, 100000) == 19000 && ceiling_in_force_w(0, 100000) == 11000);
  check("ceiling fact, a lease open: the ceiling in force (never 0)", ceiling_fact_w(true, 0, 11000) == 11000 && ceiling_fact_w(true, 15000, 11000) == 11000 && ceiling_fact_w(true, 15000, 19000) == 15000 && ceiling_fact_w(true, 0, 19000) == 11000 &&
        ceiling_fact_w(true, 8000, 6000) == 6000 && ceiling_fact_w(true, 0, 6000) == 6000);
  check("ceiling fact, NOTHING open (Free Power, Dump, idle): 0 (= the 11,000 W default, exactly as before) at a cap of 11,000 W or more, also at 19,000 W (the default does not follow a raised setting)",
        ceiling_fact_w(false, 0, 11000) == 0 && ceiling_fact_w(false, 0, 12000) == 0 && ceiling_fact_w(false, 0, 19000) == 0 && ceiling_fact_w(false, 15000, 19000) == 0 && ceiling_fact_w(false, 15000, 11000) == 0);
  check("ceiling fact, NOTHING open and a cap BELOW 11,000 W (decision: a lower cap bounds every gate, Free Power and Dump too, and the episode record they open): the cap itself, never 0",
        ceiling_fact_w(false, 0, 10000) == 10000 && ceiling_fact_w(false, 0, 6000) == 6000 && ceiling_fact_w(false, 0, 3000) == 3000 && ceiling_fact_w(false, 0, 10999) == 10999 && ceiling_fact_w(false, 0, 0) == 3000 &&
            ceiling_fact_w(false, 9000, 6000) == 6000);

  // ---- the decision of a change request ----
  {
    bool reduction_free = true, raise_gated = true, range_first = true, invalid_gated = true, same_free = true;
    for (int armed = 0; armed < 2; armed++) {
      for (int idle = 0; idle < 2; idle++) {
        for (int32_t cur = 25; cur <= 100; cur += 15) {
          for (int32_t req = 25; req <= 100; req++) {
            const uint8_t d = supply_limit_decide(true, req, cur, true, armed != 0, idle != 0);
            if (req < cur) reduction_free = reduction_free && d == kSupplyRefuseNone;
            if (req == cur) same_free = same_free && d == kSupplyRefuseNone;
            if (req > cur) raise_gated = raise_gated && d == (!armed ? kSupplyRefuseNotArmed : (!idle ? kSupplyRefuseBusy : kSupplyRefuseNone));
          }
          range_first = range_first && supply_limit_decide(true, 24, cur, true, armed != 0, idle != 0) == kSupplyRefuseRange && supply_limit_decide(true, 101, cur, true, armed != 0, idle != 0) == kSupplyRefuseRange &&
                        supply_limit_decide(false, 63, cur, true, armed != 0, idle != 0) == kSupplyRefuseRange && supply_limit_decide(false, 200, cur, false, armed != 0, idle != 0) == kSupplyRefuseRange;
          for (int32_t req = 25; req <= 100; req += 5)
            invalid_gated = invalid_gated && supply_limit_decide(true, req, cur, false, armed != 0, idle != 0) == (!armed ? kSupplyRefuseNotArmed : (!idle ? kSupplyRefuseBusy : kSupplyRefuseNone));
        }
      }
    }
    check("supply limit decide: a REDUCTION of a valid setting is ALWAYS accepted (armed or not, idle or not)", reduction_free);
    check("supply limit decide: setting the same value again is accepted without the arm", same_free);
    check("supply limit decide: a RAISE needs the arm first (NOT_ARMED) and then an idle system (BUSY): both, every raise of every value", raise_gated);
    check("supply limit decide: a request that is not a number or outside 25 to 100 A is refused for its range before anything else (not armed, busy or idle alike)", range_first);
    check("supply limit decide: leaving INVALID (any value, also a lower one or the same one) needs the arm AND an idle system", invalid_gated);
    check("supply limit decide: golden: 64 over 63 unarmed NOT_ARMED, armed and busy BUSY, armed and idle OK; 62 under 63 OK unarmed and busy; 63 over an INVALID 63 unarmed NOT_ARMED",
          supply_limit_decide(true, 64, 63, true, false, true) == kSupplyRefuseNotArmed && supply_limit_decide(true, 64, 63, true, true, false) == kSupplyRefuseBusy && supply_limit_decide(true, 64, 63, true, true, true) == kSupplyRefuseNone &&
              supply_limit_decide(true, 62, 63, true, false, false) == kSupplyRefuseNone && supply_limit_decide(true, 63, 63, false, false, true) == kSupplyRefuseNotArmed);
  }

  // ---- the lease sidecar: the live cap bounds what is stored; the record bound is the envelope ----
  {
    const LeaseRecordV2 a = sc_want(11000, 11000), b = sc_want(11001, 11000), c = sc_want(15000, 19000), d = sc_want(19000, 19000), e = sc_want(19001, 19000), f = sc_want(15000, 12000), g = sc_want(12000, 12000);
    check("lease sidecar at cap 11000: 11,000 W is stored, 11,001 W (above the cap) is stored as none (0)", a.latched_ceiling_w == 11000 && b.latched_ceiling_w == 0);
    check("lease sidecar at cap 19000: 15,000 W and the envelope 19,000 W are stored (a record may hold them), 19,001 W is stored as none (above the envelope)", c.latched_ceiling_w == 15000 && d.latched_ceiling_w == 19000 && e.latched_ceiling_w == 0);
    check("lease sidecar at cap 12000: 12,000 W is stored, 15,000 W (above the cap) is stored as none", g.latched_ceiling_w == 12000 && f.latched_ceiling_w == 0);
    check("lease sidecar at the lowest caps: 3,000 W is stored at cap 3000, 5,000 W is not; a corrupt cap of 0 counts as 3,000 W; a corrupt cap of 100,000 counts as the envelope (15,000 W stored, 19,001 W not)",
          sc_want(3000, 3000).latched_ceiling_w == 3000 && sc_want(5000, 3000).latched_ceiling_w == 0 && sc_want(3000, 0).latched_ceiling_w == 3000 && sc_want(8000, 0).latched_ceiling_w == 0 &&
              sc_want(15000, 100000).latched_ceiling_w == 15000 && sc_want(19001, 100000).latched_ceiling_w == 0 && sc_want(2999, 19000).latched_ceiling_w == 0);
    check("lease sidecar: every wanted record above is a readable record (a ceiling above the cap is stored as none, never as a defect)",
          lease_defect(a) == SM_NONE && lease_defect(b) == SM_NONE && lease_defect(c) == SM_NONE && lease_defect(d) == SM_NONE && lease_defect(e) == SM_NONE && lease_defect(f) == SM_NONE && lease_defect(g) == SM_NONE);
    R1LeaseIn dflt = open_lease_in();
    dflt.ceiling_w = 12000;
    check("lease sidecar: the DEFAULT cap of the input is the factory 11,000 W (an old caller keeps the 11 kW bound): 12,000 W is stored as none", R1LeaseIn{}.cap_w == 11000u && r1_lease_want(dflt).latched_ceiling_w == 0);

    // the boot restore: the stored latch is brought DOWN to the live cap, never dropped and never raised
    check("lease restore at the factory cap: a latch of 15,000 W stored under a raised limit comes back as 11,000 W; the default argument is the factory cap too",
          lease_restore_ceiling(RL_OK, c, true, 185, 11000) == 11000 && lease_restore_ceiling(RL_OK, c, true, 185) == 11000 && lease_restore_ceiling(RL_OK, d, true, 185) == 11000);
    check("lease restore at a raised cap: 15,000 W stays 15,000 W at 19,000 W and at 15,000 W; at 12,000 W it is brought down to 12,000 W; at 3,000 W to 3,000 W",
          lease_restore_ceiling(RL_OK, c, true, 185, 19000) == 15000 && lease_restore_ceiling(RL_OK, c, true, 185, 15000) == 15000 && lease_restore_ceiling(RL_OK, c, true, 185, 12000) == 12000 &&
              lease_restore_ceiling(RL_OK, c, true, 185, 3000) == 3000 && lease_restore_ceiling(RL_OK, d, true, 185, 19000) == 19000);
    check("lease restore: a stored latch is never RAISED to the cap (8,000 W stays 8,000 W at 19,000 W), a corrupt cap of 0 counts as 3,000 W, one of 100,000 as the envelope",
          lease_restore_ceiling(RL_OK, sc_want(8000, 11000), true, 185, 19000) == 8000 && lease_restore_ceiling(RL_OK, sc_want(8000, 11000), true, 185, 0) == 3000 &&
              lease_restore_ceiling(RL_OK, d, true, 185, 100000) == 19000 && lease_restore_ceiling(RL_OK, sc_want(8000, 11000), true, 185, 100000) == 8000);
    check("lease restore: nothing from an unreadable load, a closed lease or another lease, whatever the cap", lease_restore_ceiling(RL_READ_ERROR, c, true, 185, 19000) == 0 && lease_restore_ceiling(RL_OK, c, false, 185, 19000) == 0 &&
          lease_restore_ceiling(RL_OK, c, true, 150, 19000) == 0);
    LeaseRecordV2 over = c;
    over.latched_ceiling_w = 19001;
    over = seal_lease(over);
    check("lease restore: a sealed record above the ENVELOPE is a defect and restores nothing even at the envelope cap (the record bound is the envelope)", lease_defect(over) != SM_NONE && lease_restore_ceiling(RL_OK, over, true, 185, 19000) == 0);
    check("lease record after a reduction and a reboot: a lease latched at 15,000 W is still a READABLE record (not a defect) and restores as the new 11,000 W cap", lease_defect(c) == SM_NONE && lease_restore_ceiling(RL_OK, c, true, 185, 11000) == 11000);
  }

  // ---- the governor: the fact is the ceiling in force; the pure function clamps at the envelope as the last resort ----
  check("governor at the factory cap, nothing open (fact 0): 11,000 W is not a breach, 11,001 W is (the 11 kW pin, unchanged)", !sc_breach(ceiling_fact_w(false, 0, 11000), 11000, 0) && sc_breach(ceiling_fact_w(false, 0, 11000), 11001, 0));
  check("governor at a RAISED cap (19,000 W), nothing open: the DEFAULT 11,000 W still holds (11,001 W is a breach): the setting alone never raises a gate", !sc_breach(ceiling_fact_w(false, 0, 19000), 11000, 0) && sc_breach(ceiling_fact_w(false, 0, 19000), 11001, 0));
  check("governor at a raised cap with a lease latched at 15,000 W: 15,000 W is not a breach, 15,001 W is; the latest sample may be 500 W above (15,500 W no, 15,501 W yes); 11,001 W is not",
        !sc_breach(ceiling_fact_w(true, 15000, 19000), 15000, 0) && sc_breach(ceiling_fact_w(true, 15000, 19000), 15001, 0) && !sc_breach(ceiling_fact_w(true, 15000, 19000), 5000, 15500) &&
            sc_breach(ceiling_fact_w(true, 15000, 19000), 5000, 15501) && !sc_breach(ceiling_fact_w(true, 15000, 19000), 11001, 11001));
  check("governor: the same lease at the factory cap is the 11,000 W ceiling (11,001 W is a breach): a REDUCTION of the setting lowers the gate at once", sc_breach(ceiling_fact_w(true, 15000, 11000), 11001, 0) && !sc_breach(ceiling_fact_w(true, 15000, 11000), 11000, 0));
  check("governor with a lease that latched the default (0) at a raised cap: still 11,000 W", sc_breach(ceiling_fact_w(true, 0, 19000), 11001, 0) && !sc_breach(ceiling_fact_w(true, 0, 19000), 11000, 0));
  check("governor at a cap BELOW 11,000 W, nothing open: the cap is the ceiling (6,000 W: 6,001 W is a breach), also for a lease with a latch of 8,000 W (6,000 W) and one with 5,000 W (5,000 W)",
        !sc_breach(ceiling_fact_w(false, 0, 6000), 6000, 0) && sc_breach(ceiling_fact_w(false, 0, 6000), 6001, 0) && sc_breach(ceiling_fact_w(true, 8000, 6000), 6001, 0) && !sc_breach(ceiling_fact_w(true, 8000, 6000), 6000, 0) &&
            sc_breach(ceiling_fact_w(true, 5000, 6000), 5001, 0) && !sc_breach(ceiling_fact_w(true, 5000, 6000), 5000, 0));
  check("governor: the pure function alone clamps a raw latched value at the ENVELOPE (a last resort, not the limit): 19,000 W is not a breach, 19,001 W is", !sc_breach(25000, 19000, 0) && sc_breach(25000, 19001, 0));

  // ---- the gates: Free Power START (sized by the ceiling fact) and its episode record ----
  static World w;
  init(w, true, false, 185, 0x0000);
  tick(w, 45);
  check("supply cap: the CT is trusted for the gate tests", w.rt.import_trusted);
  auto safe = [&](int32_t est, uint16_t watts, uint16_t amps, int32_t fact) {
    w.f.import_latest_w = est;
    w.f.import_mean30_w = est;
    w.f.ceiling_latched_w = fact;
    return r1_fp_start_safe_a(w.rt, w.f, watts, amps);
  };
  check("gate at the factory cap, nothing open: house 9000 W, 8000 W at 150 A is refused (9000 + 8025 + 500 > 11000); 2475 W fits (the F-01 golden is unchanged)",
        safe(9000, 8000, 150, ceiling_fact_w(false, 0, 11000)) == 0 && safe(2475, 8000, 150, ceiling_fact_w(false, 0, 11000)) == 150 && safe(2476, 8000, 150, ceiling_fact_w(false, 0, 11000)) == 0);
  check("gate at a RAISED cap (19,000 W), nothing open: the same refusal and the same boundary (the default operating ceiling stays 11,000 W: Option Y)",
        safe(9000, 8000, 150, ceiling_fact_w(false, 0, 19000)) == 0 && safe(2475, 8000, 150, ceiling_fact_w(false, 0, 19000)) == 150 && safe(2476, 8000, 150, ceiling_fact_w(false, 0, 19000)) == 0);
  check("gate with a lease latched at 15,000 W at the raised cap: house 6900 W + 8025 W + 500 W = 15425 W is refused, 6475 W fits exactly (15000); at the factory cap (the lease bounded to 11,000 W) the same house is refused",
        safe(6900, 8000, 150, ceiling_fact_w(true, 15000, 19000)) == 0 && safe(6475, 8000, 150, ceiling_fact_w(true, 15000, 19000)) == 150 && safe(6476, 8000, 150, ceiling_fact_w(true, 15000, 19000)) == 0 &&
            safe(6475, 8000, 150, ceiling_fact_w(true, 15000, 11000)) == 0);
  check("gate with a lease latched at the envelope (19,000 W) at the raised cap: house 9000 W + 8025 W + 500 W = 17525 W is accepted (150 A), 10475 W is the boundary", safe(9000, 8000, 150, ceiling_fact_w(true, 19000, 19000)) == 150 &&
        safe(10475, 8000, 150, ceiling_fact_w(true, 19000, 19000)) == 150 && safe(10476, 8000, 150, ceiling_fact_w(true, 19000, 19000)) == 0);
  check("gate at a cap BELOW 11,000 W with NOTHING open (6,000 W): house 2000 W + 8025 W + 500 W is refused (the same house is accepted under the 11 kW default, fact 0: the cap is what refuses it); 500 W at 9 A fits at 2000 W and exactly at 5000 W (the boundary is inclusive: 5000 + 500 + 500 = 6000), 5001 W does not",
        safe(2000, 8000, 150, ceiling_fact_w(false, 0, 6000)) == 0 && safe(2000, 500, 9, ceiling_fact_w(false, 0, 6000)) == 9 && safe(5000, 500, 9, ceiling_fact_w(false, 0, 6000)) == 9 && safe(5001, 500, 9, ceiling_fact_w(false, 0, 6000)) == 0 && safe(2000, 8000, 150, 0) == 150);
  {
    set_est(w, 6000);
    w.f.ceiling_latched_w = ceiling_fact_w(false, 0, 19000);
    FpStartPlan p0 = r1_fp_start_plan(w.rt, w.f, 8000.0f, 51.2f);
    check("Free Power plan at a raised cap with nothing open: identical to the factory plan (6000 W of house load: 3300 W, 64 A, reduced): the raised setting does not enlarge a plan on its own", p0.watts == 3300 && p0.amps == 64 && p0.reduced);
    w.f.ceiling_latched_w = ceiling_fact_w(true, 19000, 19000);
    FpStartPlan p1 = r1_fp_start_plan(w.rt, w.f, 8000.0f, 51.2f);
    check("Free Power plan with an open lease latched at the envelope at the raised cap: 6000 + 8346 + 500 + 1000 = 15846 W fits 19,000 W: granted as asked, not reduced", p1.watts == 8000 && p1.amps == 156 && !p1.reduced);
    w.f.ceiling_latched_w = ceiling_fact_w(true, 15000, 19000);
    FpStartPlan p2 = r1_fp_start_plan(w.rt, w.f, 8000.0f, 51.2f);
    check("Free Power plan with a lease latched at 15,000 W: 15846 W does not fit, so it is reduced, larger than the 11 kW plan and always inside the latch (est + AC + 500 + 1000 <= 15000)",
          p2.reduced && p2.watts > 3300 && p2.watts < 8000 && 6000 + imax32((int32_t) p2.watts, charger_ac_w(p2.amps)) + 500 + kFpReduceAllowanceW <= 15000);
    w.f.ceiling_latched_w = ceiling_fact_w(false, 0, 6000);
    set_est(w, 2000);
    FpStartPlan p3 = r1_fp_start_plan(w.rt, w.f, 8000.0f, 51.2f);
    check("Free Power plan at a cap BELOW 11,000 W (6,000 W) with nothing open: bounded by the cap, not by the default: reduced, and 2000 + AC + 500 + 1000 <= 6000",
          p3.reduced && p3.watts > 0 && p3.watts < 8000 && 2000 + imax32((int32_t) p3.watts, charger_ac_w(p3.amps)) + 500 + kFpReduceAllowanceW <= 6000);
    w.f.ceiling_latched_w = 0;
    set_est(w, 1500);
  }

  // ---- the episode record: what the recovery machine writes is the ceiling fact, bounded by the live cap in the glue ----
  auto episode_ceiling = [&](int32_t fact_w, int32_t breach_w) -> int32_t {
    static World x;
    init(x, true, false, 185, 0x0000);
    tick(x, 45);
    x.f.obligation_open = true;
    x.f.feature_mask = kFeatureFreePower;
    x.f.ceiling_latched_w = fact_w;
    r1_note_raise(x.rt, x.now);
    set_est(x, 1000);
    tick(x, 120);
    set_est(x, breach_w);
    tick(x, 120);
    return urm_latch(x.rt.urm) ? (int32_t) x.rt.urm.rec.latched_ceiling_w : -1;
  };
  check("episode record at the factory cap, nothing open (fact 0): a breach above 11,000 W records the 11,000 W default", episode_ceiling(ceiling_fact_w(false, 0, 11000), 13500) == 11000);
  check("episode record at a RAISED cap, nothing open (fact 0): the same breach records 11,000 W (the default does not follow the setting)", episode_ceiling(ceiling_fact_w(false, 0, 19000), 13500) == 11000);
  check("episode record at a raised cap with a lease latched at 15,000 W: a breach above 15,000 W records 15,000 W (inside the envelope, a readable record)", episode_ceiling(ceiling_fact_w(true, 15000, 19000), 17500) == 15000);
  check("episode record at a cap BELOW 11,000 W (6,000 W) with nothing open: it records the cap (6,000 W), not 0 and not 11,000 W (decided: a lower cap bounds every gate and every record)", episode_ceiling(ceiling_fact_w(false, 0, 6000), 7500) == 6000);
}

// -----------------------------------------------------------------------------------------------------------------------------------------------
// Supply limit, review fix (21 Dec 2026): the recovery gate (ecco_urm.h, unchanged) reads the ceiling from the RECORD the machine holds, not from the live facts. A record written under a raised setting (11,001 to 19,000 W)
// passes the record domain check (the envelope), so the runtime brings the held ceiling DOWN to the ceiling in force now (r1_bound_record_ceiling / r1_env_live, and at the boot before the record reaches the machine):
// the 11 kW limit at 63 A does not rest on the store-time min() alone. Pinned here: the pure function, the gate itself (urm_gate_eval) through raise, reduce, raise again and reboot, a record of 15,000 W at a cap of 11,000 W.
// -----------------------------------------------------------------------------------------------------------------------------------------------
static RecoveryRecordV2 sc_open_record(uint16_t ceiling_w) {
  RecoveryRecordV2 rec = recovery_v2_clear_record(4, 2);
  rec.state = RS_LATCHED_COMPLETE;
  rec.reason = RR_SUPERVISION_LOST;
  rec.result = RE_PROTECTED_COMPLETE;
  rec.f4_slots = 1;
  rec.latched_ceiling_w = ceiling_w;
  return seal_recovery_v2(rec);
}

// the headroom the recovery gate computes for a restore raise of register 230 (60 -> 185 A) NOW, with the house importing est W: the facts as they are, the held ceiling bounded first, exactly as every gate evaluation
// of the runtime does (r1_env_live); an F4 that is still pending would refuse before the headroom is computed, so the probe runs on a copy of the machine with F4 idle
static GateOut sc_rec_gate(R1Runtime &rt, const R1Facts &f, int32_t est) {
  R1Facts g = f;
  g.import_latest_w = est;
  g.import_mean30_w = est;
  const UrmEnv e = r1_env_live(rt, g);
  UrmMachine m = rt.urm;
  m.f4 = F4Run{};
  m.live.r230 = 60;
  UrmStep s;
  s.kind = US_WRITE;
  s.gated = true;
  s.raise_kind = RK_RAISE_230;
  s.reg = 230;
  s.value = 185;
  s.live_a = 60;
  return urm_gate_eval(m, s, e);
}

static uint16_t sc_boot_held(int32_t fact_w, const RecoveryRecordV2 &rec, World &b) {
  init(b, false, false, 60, 0x0001);
  b.rt = R1Runtime{};
  b.f.ceiling_latched_w = fact_w;
  R1BootIn bi;
  bi.rec_load = RL_OK;
  bi.rec = rec;
  r1_boot(b.rt, b.f, bi);
  return b.rt.urm.rec.latched_ceiling_w;
}

static void s_supply_record_bound() {
  // ---- the pure function: min(held, ceiling in force), lowers only ----
  {
    const RecoveryRecordV2 r15 = sc_open_record(15000), r8 = sc_open_record(8000), r0 = sc_open_record(0), r19 = sc_open_record(19000);
    const RecoveryRecordV2 a = r1_bound_record_ceiling(r15, 11000), b = r1_bound_record_ceiling(r15, 0), c = r1_bound_record_ceiling(r15, 15000), d = r1_bound_record_ceiling(r15, 19000), e = r1_bound_record_ceiling(r19, 15000);
    check("record bound at the factory cap (fact 11,000 W): a held 15,000 W comes down to 11,000 W and stays a SEALED, defect-free record", a.latched_ceiling_w == 11000 && recovery_v2_defect(a) == RV2_DEFECT_NONE);
    check("record bound with nothing open (fact 0 = the 11,000 W default): a held 15,000 W comes down to 11,000 W, sealed", b.latched_ceiling_w == 11000 && recovery_v2_defect(b) == RV2_DEFECT_NONE);
    check("record bound with a lease latched at 15,000 W under a raised cap (fact 15,000 W): the held 15,000 W stays; a fact of 19,000 W keeps it too (never raised); the envelope 19,000 W held comes down to 15,000 W",
          c.latched_ceiling_w == 15000 && d.latched_ceiling_w == 15000 && e.latched_ceiling_w == 15000 && recovery_v2_defect(e) == RV2_DEFECT_NONE);
    check("record bound: a held value below the ceiling in force is never RAISED (8,000 W stays 8,000 W at 11,000 W and at 19,000 W; it comes down to 6,000 W at a cap of 6,000 W)",
          r1_bound_record_ceiling(r8, 11000).latched_ceiling_w == 8000 && r1_bound_record_ceiling(r8, 19000).latched_ceiling_w == 8000 && r1_bound_record_ceiling(r8, 6000).latched_ceiling_w == 6000 &&
              recovery_v2_defect(r1_bound_record_ceiling(r8, 6000)) == RV2_DEFECT_NONE);
    check("record bound: a held 0 of an open record means the 11,000 W default: it stays 0 at 11,000 W and above, and is the cap itself at 6,000 W (never 0, never the default beyond the cap)",
          r1_bound_record_ceiling(r0, 11000).latched_ceiling_w == 0 && r1_bound_record_ceiling(r0, 0).latched_ceiling_w == 0 && r1_bound_record_ceiling(r0, 6000).latched_ceiling_w == 6000 &&
              r1_bound_record_ceiling(r0, 3000).latched_ceiling_w == 3000 && recovery_v2_defect(r1_bound_record_ceiling(r0, 6000)) == RV2_DEFECT_NONE);
    const RecoveryRecordV2 clr = recovery_v2_clear_record(7, 3);
    check("record bound: a CLEAR record holds no ceiling and is never touched (it stays 0, sealed, whatever the fact says)", r1_bound_record_ceiling(clr, 3000).latched_ceiling_w == 0 && r1_bound_record_ceiling(clr, 6000).latched_ceiling_w == 0 &&
          recovery_v2_defect(r1_bound_record_ceiling(clr, 3000)) == RV2_DEFECT_NONE);
    RecoveryRecordV2 mid = r15;  // a record that is mid-transition in RAM (changed after its last seal)
    mid.result = RE_PROTECTED_PARTIAL;
    const RecoveryRecordV2 mb = r1_bound_record_ceiling(mid, 11000);
    check("record bound: a record that is NOT sealed at that moment (mid-transition in RAM) is lowered but not sealed by it (it keeps its state: the machine seals it at its own commit)", mb.latched_ceiling_w == 11000 && mb.binding == mid.binding &&
          recovery_v2_defect(mb) == RV2_DEFECT_BINDING);
    check("record bound: nothing but the held ceiling (and its seal) changes", a.state == r15.state && a.reason == r15.reason && a.result == r15.result && a.event_seq == r15.event_seq && a.unexplained_changes == r15.unexplained_changes &&
          a.f4_slots == r15.f4_slots && a.flags == r15.flags && a.feature_mask == r15.feature_mask);
  }

  // ---- the gate itself through raise, reduce, raise again and reboot: a record of 15,000 W at a cap of 11,000 W ----
  static World x;
  init(x, true, false, 185, 0x0000);
  tick(x, 45);
  x.f.obligation_open = true;
  x.f.feature_mask = kFeatureFreePower;
  x.f.ceiling_latched_w = ceiling_fact_w(true, 15000, 19000);  // a lease latched at 15,000 W under a raised cap of 19,000 W
  r1_note_raise(x.rt, x.now);
  set_est(x, 1000);
  tick(x, 120);
  set_est(x, 17500);
  tick(x, 120);
  check("record gate, raised setting: the episode record holds 15,000 W (a readable record inside the envelope)", urm_latch(x.rt.urm) && x.rt.urm.rec.latched_ceiling_w == 15000 && recovery_v2_defect(x.rt.urm.rec) == RV2_DEFECT_NONE);
  const RecoveryRecordV2 durable15 = x.rt.urm.rec;  // what the flash holds from here on: the durable copy is not rewritten by the bound
  {
    const GateOut o = sc_rec_gate(x.rt, x.f, 5000);
    check("record gate, raised setting: the restore gate has 9,500 W of headroom at a house import of 5,000 W (15,000 - 5,000 - 500)", o.headroom_valid && o.headroom_w == 9500);
  }
  x.f.ceiling_latched_w = ceiling_fact_w(true, 15000, 11000);  // the setting is REDUCED to 63 A (a reduction needs no arm): the glue's fact is 11,000 W at once
  tick(x, 2);
  {
    const GateOut o = sc_rec_gate(x.rt, x.f, 5000);
    check("record gate after a REDUCTION to 63 A: the held ceiling is 11,000 W and the gate has 5,500 W of headroom (11,000 - 5,000 - 500), not 9,500 W: the 11 kW limit does not rest on the store-time min()", x.rt.urm.rec.latched_ceiling_w == 11000 &&
          o.headroom_valid && o.headroom_w == 5500);
    const GateOut p = sc_rec_gate(x.rt, x.f, 10500);
    check("record gate after the reduction: 11,000 W is the boundary (a house import of 10,500 W leaves exactly 0 W of headroom, 10,501 W is 1 W short; under 15,000 W it would still have 4,000 W)", p.headroom_valid && p.headroom_w == 0 &&
          sc_rec_gate(x.rt, x.f, 10501).headroom_w == -1);
  }
  x.f.ceiling_latched_w = ceiling_fact_w(true, 15000, 19000);  // the setting is raised AGAIN: the held ceiling is never lifted back
  tick(x, 2);
  {
    const GateOut o = sc_rec_gate(x.rt, x.f, 5000);
    check("record gate after a later raise of the setting: the held ceiling stays 11,000 W (the bound only lowers): 5,500 W of headroom", x.rt.urm.rec.latched_ceiling_w == 11000 && o.headroom_valid && o.headroom_w == 5500);
  }

  // ---- a reboot: the durable record (15,000 W) is bounded by the ceiling in force at the boot, before it reaches the machine ----
  static World b1, b2, b3, b4, b5, b6;
  check("record gate, reboot at 63 A with a lease open (fact 11,000 W): the durable 15,000 W record is held as 11,000 W", sc_boot_held(ceiling_fact_w(true, 15000, 11000), durable15, b1) == 11000);
  check("record gate, reboot at 63 A with nothing open (fact 0): the durable 15,000 W record is held as 11,000 W", sc_boot_held(ceiling_fact_w(false, 0, 11000), durable15, b2) == 11000);
  check("record gate, reboot with the setting INVALID (the factory 63 A, fact 11,000 W): the durable 15,000 W record is held as 11,000 W", sc_boot_held(ceiling_fact_w(true, 15000, live_cap_w(false, 100)), durable15, b3) == 11000);
  check("record gate, reboot under the SAME raised setting with the lease restored at 15,000 W (fact 15,000 W): the record keeps 15,000 W (the episode of that lease)", sc_boot_held(ceiling_fact_w(true, 15000, 19000), durable15, b4) == 15000);
  check("record gate, reboot under a raised setting with nothing open (fact 0): the record is held as the 11,000 W default (the conservative choice: a closed lease no longer carries a higher ceiling)", sc_boot_held(ceiling_fact_w(false, 0, 19000), durable15, b5) == 11000);
  check("record gate, reboot at a cap BELOW 11,000 W (6,000 W): a held 15,000 W and a held 0 are both held as the cap, 6,000 W", sc_boot_held(ceiling_fact_w(false, 0, 6000), durable15, b6) == 6000 && sc_boot_held(ceiling_fact_w(false, 0, 6000), sc_open_record(0), b6) == 6000);
  tick(b1, 12);
  {
    const GateOut o = sc_rec_gate(b1.rt, b1.f, 5000);
    check("record gate after the reboot at 63 A: the restore gate has 5,500 W of headroom at 5,000 W of house import (11,000 W), the same as without the setting", o.headroom_valid && o.headroom_w == 5500 && b1.rt.urm.rec.latched_ceiling_w == 11000);
  }
  tick(b4, 12);
  {
    const GateOut o = sc_rec_gate(b4.rt, b4.f, 5000);
    check("record gate after the reboot under the raised setting with the lease restored: 9,500 W of headroom (15,000 W)", o.headroom_valid && o.headroom_w == 9500 && b4.rt.urm.rec.latched_ceiling_w == 15000);
  }

  // ---- a defective record stays defective: the bound never heals a record (it fails closed) ----
  {
    static World d1, d2, d3;
    RecoveryRecordV2 bad = sc_open_record(15000);
    bad.binding ^= 1u;  // a broken seal
    sc_boot_held(ceiling_fact_w(false, 0, 11000), bad, d1);
    check("record bound at boot: a record with a broken seal is NOT lowered and healed: it is still a defect (protect and hold, marker divergence)", recovery_v2_defect(bad) == RV2_DEFECT_BINDING && d1.rt.urm.rec.result == RE_BLOCKED_MARKER_DIVERGENCE && urm_latch(d1.rt.urm));
    RecoveryRecordV2 over = sc_open_record(19000);
    over.latched_ceiling_w = 19001;  // above the envelope: a domain defect, even though sealed
    over = seal_recovery_v2(over);
    sc_boot_held(ceiling_fact_w(false, 0, 11000), over, d2);
    check("record bound at boot: a sealed record above the ENVELOPE (19,001 W) is still a domain defect (protect and hold), not lowered to a valid record", recovery_v2_defect(over) == RV2_DEFECT_DOMAIN && d2.rt.urm.rec.result == RE_BLOCKED_MARKER_DIVERGENCE && urm_latch(d2.rt.urm));
    sc_boot_held(ceiling_fact_w(false, 0, 11000), sc_open_record(11000), d3);
    check("record bound at boot: a record at the cap (11,000 W) is loaded as it is (the latch holds, the unexplained counter survives)", d3.rt.urm.rec.latched_ceiling_w == 11000 && urm_latch(d3.rt.urm) && d3.rt.urm.rec.unexplained_changes == 2);
  }
}

int main() {
  s_fw4_hold_reclass();
  s_fw4_resuming_flag();
  s_fw4_battery_discharge();
  s_fw4_editor_chain();
  s_fw4_fp_allowance();
  s_fw4_watch_blind();
  s_fw4_durable_lost_save();
  s_fw4_boot_profile_order();
  s_fw4_slot_model();
  s_fw4_mode_bits();
  s_fw4_unowned_floor();
  s_fw4_census();
  s_fw5_retick_idle();
  s_fw5_tickable_view();
  s_fw5_readiness_polls();
  s_fw5_mode_guard();
  s_fw5_dump_end();
  s_fw5_battery_reading();
  s_fw5_fp_room();
  s_fw5_census();
  s_fw5_durable_lost_trigger();
  s_fw5_texts();
  s_fw6_retick_headroom();
  s_fw6_census_during_restore();
  s_fw6_dump_end_battery();
  s_fw6_source_guard();
  s_fw6_census_text();
  s_fw7_stale_slot_times();
  s_fw7_dst();
  s_fw8_stale_discharge();
  s_fw3_sync_guard();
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
  s_link_flag();
  s_supply_cap();
  s_supply_record_bound();
  std::printf("SUMMARY pass=%d fail=%d\n", g_pass, g_fail);
  return g_fail > 100 ? 100 : g_fail;
}
