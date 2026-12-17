// Host harness for firmware/include/ecco_f4.h (T-002). An INTERACTIVE driver: one command per line on stdin, one reply line on stdout, flushed.
// Built and driven by registry/tests/test_f4_core.py (the simulated inverter and the fault injection live in the test, not here).
//
//   PLAN w0 w1 w2 w3 w4 w5                -> count then (reg value) pairs
//   RESET                                 -> ok
//   TRIGGER reason now                    -> started latch
//   STEP now busfree                      -> kind reg value phase state
//   READ ok w0 .. w5 now                  -> phase state attempts
//   WRITE ok now                          -> phase state attempts
//   STATUS                                -> phase state reason attempts write_index latch run_slots episode_slots runs unconfirmed pending
//   CLEARLATCH                            -> ok
//   OWED cleared profile                  -> mask
#include <cstdint>
#include <cstdio>
#include <string>

#include "ecco_f4.h"

using namespace ecco_r1;

static F4Run g_run;

int main() {
  char line[512];
  while (std::fgets(line, sizeof(line), stdin) != nullptr) {
    char cmd[32] = {0};
    long long a[16] = {0};
    int n = std::sscanf(line, "%31s %lld %lld %lld %lld %lld %lld %lld %lld %lld", cmd, &a[0], &a[1], &a[2], &a[3], &a[4], &a[5], &a[6], &a[7], &a[8]);
    if (n <= 0) continue;
    const std::string c(cmd);
    if (c == "PLAN") {
      const uint16_t w[6] = {(uint16_t) a[0], (uint16_t) a[1], (uint16_t) a[2], (uint16_t) a[3], (uint16_t) a[4], (uint16_t) a[5]};
      const F4Plan p = f4_plan(w);
      std::printf("%d", (int) p.count);
      for (uint8_t i = 0; i < p.count; i++) std::printf(" %d %d", (int) p.w[i].reg, (int) p.w[i].value);
      std::printf("\n");
    } else if (c == "RESET") {
      g_run = F4Run{};
      std::printf("ok\n");
    } else if (c == "TRIGGER") {
      const bool started = f4_trigger(g_run, (uint8_t) a[0], (uint32_t) a[1]);
      std::printf("%d %d\n", started ? 1 : 0, g_run.latch_ram ? 1 : 0);
    } else if (c == "STEP") {
      const F4Action act = f4_step(g_run, (uint32_t) a[0], a[1] != 0);
      std::printf("%d %d %d %d %d\n", (int) act.kind, (int) act.reg, (int) act.value, (int) g_run.phase, (int) g_run.state);
    } else if (c == "READ") {
      const uint16_t w[6] = {(uint16_t) a[1], (uint16_t) a[2], (uint16_t) a[3], (uint16_t) a[4], (uint16_t) a[5], (uint16_t) a[6]};
      f4_on_read(g_run, a[0] != 0, w, (uint32_t) a[7]);
      std::printf("%d %d %d\n", (int) g_run.phase, (int) g_run.state, (int) g_run.attempts);
    } else if (c == "WRITE") {
      f4_on_write(g_run, a[0] != 0, (uint32_t) a[1]);
      std::printf("%d %d %d\n", (int) g_run.phase, (int) g_run.state, (int) g_run.attempts);
    } else if (c == "STATUS") {
      std::printf("%d %d %d %d %d %d %d %d %u %u %d\n", (int) g_run.phase, (int) g_run.state, (int) g_run.reason, (int) g_run.attempts, (int) g_run.write_index,
                  g_run.latch_ram ? 1 : 0, (int) g_run.run_slots, (int) g_run.episode_slots, (unsigned) g_run.runs, (unsigned) g_run.unconfirmed,
                  f4_pending(g_run) ? 1 : 0);
    } else if (c == "CLEARLATCH") {
      f4_clear_latch(g_run);
      std::printf("ok\n");
    } else if (c == "OWED") {
      std::printf("%d\n", (int) planned_owed_mask((uint8_t) a[0], (uint8_t) a[1]));
    } else {
      std::printf("?\n");
    }
    std::fflush(stdout);
  }
  return 0;
}
