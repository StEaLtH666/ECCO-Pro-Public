// Host harness for item D7 (fw25): the planned stop at the plan target, joined to the REAL lease tick by registry/tests/test_fw25_target_stop.py.
//
// It drives the REAL runtime (firmware/include/ecco_r1_runtime.h): a simulated inverter (registers 230..279, slot 1 carries the Grid tick), a simulated durable store and the one-second driver loop of
// registry/tests/r1_runtime_harness.cpp. The Python test advances this process in lockstep with the real firmware source of the lease tick (executed by registry/tests/_gentle_sim.py) and forwards the
// two calls the lease tick makes into the runtime (r1_target_stop_wait and r1_legacy_raise_230) here, so the lease tick, the planned stop and a held restore are one chain.
// One command per line on stdin, one reply per line on stdout:
//   INIT <plan_target> <slot_target> <fail_reads>   a fresh world; the lease is open (obligation) but not yet active; fail_reads bus reads fail (a slow F4)
//   SOC <n>                                         the battery level the runtime sees (fresh)
//   ACTIVE <0|1>                                    f.gentle_active (the lease is ACTIVE: not ending, not holding)
//   LOCKED <0|1>                                    f.gentle_locked
//   SLOTOK <0|1>                                    f.slot_table_ok (the slot table of the poll cache is readable)
//   SLOTTARGET <n>                                  f.grid_slot_target (the target of the running Grid slot: a fresh table that now says another value)
//   PLAN <n>                                        f.plan_target (the plan's target changes while the lease runs)
//   MARK                                            r1_target_stop_mark(): what the lease tick does just before it asks the wait (review FW-R2); it counts the lease tick (review FW-R7) and writes the 60 s event when the stay is that old (review FW-R10)
//   RUN <seconds>                                   advance one second at a time: CT sample, heartbeat, r1_target_stop_tick, r1_tick, bus operations
//   SKIP <ms>                                       advance the clock WITHOUT running the one-second pass (the lease tick can fall in the second before the pass)
//   WAIT                                            -> 0|1  r1_target_stop_wait()
//   RAISE <live_a> <target_a> <restore 0|1>         -> <allowed 0|1> <reason>  r1_legacy_raise_230()
//   STATE                                           -> <f4_state> <f4_pending> <done> <seen> <noted> <verified> <reg274> <not_verified_events> <latch> <wait_have> <applies_have> <hold_ticks>
//   LATCH                                           an owner stop (r1_stop_grid_charging OWNER_STOP): sets the recovery latch
//   DURLOST                                         the unreadable recovery store of a boot (durable_lost): the latch is set while the recovery machine stays IDLE (review P96FW2-2)
//   STAGE                                           -> <recovery machine stage> (0 = IDLE)
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <iostream>
#include <sstream>
#include <string>

#include "ecco_r1_runtime.h"

using namespace ecco_r1;

namespace {

struct World {
  R1Runtime rt;
  R1Facts f;
  uint16_t reg[400];
  uint32_t now = 1000000;
  uint32_t ticks = 0;
  int fail_reads = 0;
  int not_verified_events = 0;
  uint32_t last_ev_seq = 0;
};

World w;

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

void init(int plan_target, int slot_target, int fail_reads) {
  w.rt = R1Runtime{};
  w.f = R1Facts{};
  w.now = 1000000;
  w.ticks = 0;
  w.fail_reads = fail_reads;
  w.not_verified_events = 0;
  w.last_ev_seq = 0;
  std::memset(w.reg, 0, sizeof(w.reg));
  const FallbackProfileV2 p = make_profile();
  w.reg[230] = 150;  // a Gentle lease holds a lowered current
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
  w.f.profile_class = PC_VALID;
  w.f.profile = p;
  w.f.profile_live_match = true;
  w.f.obligation_open = false;
  w.f.feature_mask = 0;
  R1BootIn b;
  r1_boot(w.rt, w.f, b);
  w.f.obligation_open = true;
  w.f.feature_mask = kFeatureGentle;
  w.f.slot_table_ok = true;
  w.f.grid_slot_target = slot_target;
  w.f.plan_target = (uint8_t) plan_target;
  w.f.gentle_active = false;
  w.f.gentle_locked = false;
  w.f.soc_ok = true;
  w.f.soc = 0;
  r1_heartbeat(w.rt, w.now);
  r1_ct_sample(w.rt, w.now, 1500);
}

void drive_io() {
  for (int i = 0; i < 16; i++) {
    const R1Io io = r1_next_io(w.rt, w.f);
    if (io.kind == IO_NONE || io.kind == IO_WAIT) return;
    switch (io.kind) {
      case IO_COMMIT_RECORD:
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
        w.reg[io.reg] = io.value;
        r1_io_result(w.rt, w.f, true, nullptr, 0);
        break;
      case IO_TERMINATE:
        r1_terminated(w.rt, w.f, false);
        break;
      default:
        return;
    }
  }
}

// the NOT_VERIFIED event can be written by the one-second pass or by the lease tick's mark (review FW-R7): count it once, wherever it came from
void note_events() {
  if (w.rt.ev_seq != w.last_ev_seq) {
    w.last_ev_seq = w.rt.ev_seq;
    if (std::strstr(w.rt.last_event, "NOT_VERIFIED") != nullptr) w.not_verified_events++;
  }
}

void run_one_second() {
  w.now += 1000;
  w.ticks++;
  w.f.now_ms = w.now;
  w.f.epoch = 1797000000u + w.now / 1000u;
  r1_ct_sample(w.rt, w.now, 1500 + (int32_t) (w.ticks % 7));
  if ((w.ticks % 30) == 0) r1_heartbeat(w.rt, w.now);
  r1_target_stop_tick(w.rt, w.f);
  r1_tick(w.rt, w.f);
  drive_io();
  note_events();
}

}  // namespace

int main() {
  std::string line;
  while (std::getline(std::cin, line)) {
    std::istringstream in(line);
    std::string cmd;
    if (!(in >> cmd)) continue;
    if (cmd == "INIT") {
      int a = 0, b = 0, c = 0;
      in >> a >> b >> c;
      init(a, b, c);
      std::printf("OK\n");
    } else if (cmd == "SOC") {
      int s = 0;
      in >> s;
      w.f.soc = (uint8_t) s;
      w.f.soc_ok = true;
      std::printf("OK\n");
    } else if (cmd == "ACTIVE") {
      int s = 0;
      in >> s;
      w.f.gentle_active = s != 0;
      std::printf("OK\n");
    } else if (cmd == "LOCKED") {
      int s = 0;
      in >> s;
      w.f.gentle_locked = s != 0;
      std::printf("OK\n");
    } else if (cmd == "SLOTOK") {
      int s = 0;
      in >> s;
      w.f.slot_table_ok = s != 0;
      std::printf("OK\n");
    } else if (cmd == "SLOTTARGET") {
      int s = 0;
      in >> s;
      w.f.grid_slot_target = (int16_t) s;
      std::printf("OK\n");
    } else if (cmd == "PLAN") {
      int s = 0;
      in >> s;
      w.f.plan_target = (uint8_t) s;
      std::printf("OK\n");
    } else if (cmd == "MARK") {
      r1_target_stop_mark(w.rt, w.f);
      note_events();
      std::printf("OK\n");
    } else if (cmd == "RUN") {
      int s = 0;
      in >> s;
      for (int i = 0; i < s && i < 600; i++) run_one_second();
      std::printf("OK\n");
    } else if (cmd == "SKIP") {
      unsigned long ms = 0;
      in >> ms;
      w.now += (uint32_t) ms;
      w.f.now_ms = w.now;
      w.f.epoch = 1797000000u + w.now / 1000u;
      std::printf("OK\n");
    } else if (cmd == "LATCH") {
      r1_stop_grid_charging(w.rt, w.f, "OWNER_STOP");
      std::printf("OK\n");
    } else if (cmd == "DURLOST") {
      // the state a boot with an unreadable recovery store leaves (urm_boot, RL_READ_ERROR): the recovery machine stays IDLE and the latch is SET (urm_latch is true through durable_lost alone), so a
      // later trigger only coalesces and never moves the stage (review P96FW2-2: a latch with an idle stage, to prove the latch checks of the mark and the wait alone)
      w.rt.urm.durable_lost = true;
      std::printf("OK\n");
    } else if (cmd == "STAGE") {
      std::printf("%u\n", (unsigned) w.rt.urm.stage);
    } else if (cmd == "WAIT") {
      std::printf("%d\n", r1_target_stop_wait(w.rt, w.f) ? 1 : 0);
    } else if (cmd == "RAISE") {
      unsigned live = 0, target = 0, restore = 0;
      in >> live >> target >> restore;
      const LegacyRaise r = r1_legacy_raise_230(w.rt, w.f, (uint16_t) live, (uint16_t) target, restore != 0);
      std::printf("%d %u\n", r.allowed ? 1 : 0, (unsigned) r.reason);
    } else if (cmd == "STATE") {
      std::printf("%u %d %d %d %d %d %u %d %d %d %d %u\n", (unsigned) w.rt.urm.f4.state, f4_pending(w.rt.urm.f4) ? 1 : 0, w.rt.target_stop_done ? 1 : 0, w.rt.target_seen ? 1 : 0, w.rt.target_stop_noted ? 1 : 0,
                  r1_target_stop_verified(w.rt) ? 1 : 0, (unsigned) w.reg[274], w.not_verified_events, urm_latch(w.rt.urm) ? 1 : 0, w.rt.target_wait_have ? 1 : 0, w.rt.target_applies_have ? 1 : 0, (unsigned) w.rt.target_hold_ticks);
    } else {
      std::printf("?\n");
    }
    std::fflush(stdout);
  }
  return 0;
}
