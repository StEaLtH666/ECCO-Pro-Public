// Host harness for item DUMP-7 (fw25): how long a Dump lease stays OPEN after the recovery latch is set.
//
// It drives the REAL runtime (firmware/include/ecco_r1_runtime.h) with a simulated inverter, a simulated durable store and the same one-second driver loop as
// registry/tests/r1_runtime_harness.cpp. A Dump lease is open (obligation_open, feature kFeatureDump) when a protective stop is asked, exactly as the firmware glue
// would see it: the lease stays open (the glue keeps the Dump flags set) until the runtime offers IO_TERMINATE and the glue closes the lease.
//
// One line per scenario on stdout:
//   WINDOW <name> latch_set=<0|1> terminate_s=<seconds from the trigger to the offer of IO_TERMINATE> open_until_terminate=<0|1> latch_at_terminate=<0|1> writes=<n> low_writes=<n> first_low_write_s=<s>
// where low_writes counts writes to registers 256..261 (the registers the Dump controller writes) made by the recovery manager before the terminate.
// Exit code 0 when the harness itself ran; the Python test (registry/tests/test_fw25_dump_latch.py) judges the numbers.
#include <cstdint>
#include <cstdio>
#include <cstring>

#include "ecco_r1_runtime.h"

using namespace ecco_r1;

namespace {

struct World {
  R1Runtime rt;
  R1Facts f;
  uint16_t reg[400];
  uint32_t now = 1000000;
  uint32_t ticks = 0;
  int writes = 0;
  int low_writes = 0;
  int first_low_write_s = -1;
  int terminated_at_s = -1;
  bool latch_at_terminate = false;
  uint32_t start_ms = 0;
  bool lease_open_every_second = true;
  int fail_reads = 0;  // reads that fail (the bus answers with an error)
};

FallbackProfileV2 make_profile() {
  FallbackProfileV2 p{};
  p.magic = PROFILE_V2_MAGIC;
  p.schema = PROFILE_V2_SCHEMA;
  p.size = PROFILE_V2_SIZE;
  p.generation = 1;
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

void set_regs(World &w, bool dump_state) {
  std::memset(w.reg, 0, sizeof(w.reg));
  const FallbackProfileV2 p = make_profile();
  w.reg[230] = 185;
  w.reg[232] = p.reg232;
  w.reg[243] = p.reg243;
  w.reg[244] = dump_state ? (uint16_t) 0 : p.reg244;  // a Dump lease leaves export allowed (244 = 0) ...
  w.reg[248] = p.reg248;
  for (int i = 0; i < 6; i++) {
    w.reg[250 + i] = p.reg250_255[i];
    w.reg[256 + i] = dump_state ? (uint16_t) 3000 : p.reg256_261[i];  // ... and the six discharge powers at the controller's ceiling
    w.reg[268 + i] = p.reg268_273[i];
    w.reg[274 + i] = p.reg274_279[i];
  }
}

void init(World &w, bool valid_profile, bool dump_state) {
  w.rt = R1Runtime{};
  w.f = R1Facts{};
  w.f.now_ms = w.now;
  w.f.clock_trusted = true;
  w.f.epoch = 1797000000u + w.now / 1000u;
  w.f.telemetry_online = true;
  w.f.grid_known = true;
  w.f.grid_connected = true;
  w.f.bus_free = true;
  w.f.import_latest_w = 1500;
  w.f.import_mean30_w = 1500;
  w.f.batt_ok = true;
  w.f.batt_discharge_w = 0;
  w.f.supervision_stable = true;
  w.f.secs_to_slot_end = 3600;
  if (valid_profile) {
    w.f.profile_class = PC_VALID;
    w.f.profile = make_profile();
    w.f.profile_live_match = true;
  }
  set_regs(w, dump_state);
  w.writes = 0;
  w.low_writes = 0;
  w.first_low_write_s = -1;
  w.terminated_at_s = -1;
  w.latch_at_terminate = false;
  w.lease_open_every_second = true;
  w.ticks = 0;
  // boot first with nothing open (an obligation open AT boot is its own trigger), then the Dump lease opens
  w.f.obligation_open = false;
  w.f.feature_mask = 0;
  R1BootIn b;
  r1_boot(w.rt, w.f, b);
  w.f.obligation_open = true;
  w.f.feature_mask = kFeatureDump;
  r1_heartbeat(w.rt, w.now);
  r1_ct_sample(w.rt, w.now, 1500);
}

void drive_io(World &w) {
  for (int i = 0; i < 16; i++) {
    const R1Io io = r1_next_io(w.rt, w.f);
    if (io.kind == IO_NONE || io.kind == IO_WAIT) return;
    switch (io.kind) {
      case IO_COMMIT_RECORD:
        r1_io_result(w.rt, w.f, true, nullptr, 0);
        break;
      case IO_COMMIT_SMALL:
        r1_io_result(w.rt, w.f, true, nullptr, 0);
        break;
      case IO_READ: {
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
      case IO_WRITE:
        w.writes++;
        if (io.reg >= 256 && io.reg <= 261) {
          w.low_writes++;
          if (w.first_low_write_s < 0) w.first_low_write_s = (int) ((w.now - w.start_ms) / 1000u);
        }
        w.reg[io.reg] = io.value;
        r1_io_result(w.rt, w.f, true, nullptr, 0);
        break;
      case IO_TERMINATE:
        // the glue closes the Dump lease here: until now the lease flags were set
        w.terminated_at_s = (int) ((w.now - w.start_ms) / 1000u);
        w.latch_at_terminate = urm_latch(w.rt.urm);
        r1_terminated(w.rt, w.f, true);
        w.f.obligation_open = false;
        w.f.feature_mask = 0;
        return;
      default:
        return;
    }
  }
}

void tick(World &w) {
  w.now += 1000;
  w.ticks++;
  w.f.now_ms = w.now;
  w.f.epoch = 1797000000u + w.now / 1000u;
  r1_ct_sample(w.rt, w.now, 1500 + (int32_t) (w.ticks % 7));
  if ((w.ticks % 30) == 0) r1_heartbeat(w.rt, w.now);
  r1_tick(w.rt, w.f);
  drive_io(w);
}

void run(const char *name, bool valid_profile, bool dump_state, const char *reason, int fail_reads = 0) {
  static World w;
  init(w, valid_profile, dump_state);
  w.fail_reads = fail_reads;
  for (int s = 0; s < 3; s++) tick(w);  // a quiet start
  w.start_ms = w.now;
  r1_stop_grid_charging(w.rt, w.f, reason);
  const bool latch_set = urm_latch(w.rt.urm);
  for (int s = 0; s < 240 && w.terminated_at_s < 0; s++) {
    if (!w.f.obligation_open) w.lease_open_every_second = false;
    tick(w);
  }
  std::printf("WINDOW %s latch_set=%d terminate_s=%d open_until_terminate=%d latch_at_terminate=%d writes=%d low_writes=%d first_low_write_s=%d\n", name, latch_set ? 1 : 0, w.terminated_at_s,
              w.lease_open_every_second ? 1 : 0, w.latch_at_terminate ? 1 : 0, w.writes, w.low_writes, w.first_low_write_s);
}

}  // namespace

int main() {
  run("owner_stop_no_profile", false, true, "OWNER_STOP");
  run("owner_stop_valid_profile", true, true, "OWNER_STOP");
  run("hazard_valid_profile", true, true, "HA_HAZARD");
  run("hazard_valid_profile_4_failed_reads", true, true, "HA_HAZARD", 4);
  run("owner_stop_no_profile_6_failed_reads", false, true, "OWNER_STOP", 6);
  return 0;
}
