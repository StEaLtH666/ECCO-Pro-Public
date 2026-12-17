// Host harness for firmware/include/ecco_safe_release.h (T-001). Reads one command per line on stdin, prints one result line per command.
// Built and driven by registry/tests/test_safe_release_core.py; it never touches hardware. Integers only.
//
//   GATE kind live target pold pnew grid latch exempt f4pend ctfresh bus own latest mean ceil
//        -> decision reason allowed estimate headroom headroom_valid safe
//   GATEB the GATE fields, then discharge_rule batt_ok batt_w idle_slot   (FW5-09 the battery composition, FW6-01 the idle re-tick)
//   SAFE est ceil live target                      -> i_safe
//   DELTA kind live target pold pnew grid          -> delta_ac_w
//   AC amps                                        -> charger_ac_w
//   CT_RESET | CT_OBS t w | CT_Q t charge_open     -> state fresh_for_raise age_s trusted(telemetry_online=1, grid_known=1)
//   PROT_RESET | PROT t obligation untrusted stepdone f4state -> response block step request_f4
//   WATCH_RESET | WATCH_RAISE t | WATCH_DEC t breach at_floor | WATCH_ACTIVE t
//   DEAD armed latch have now last boot lost       -> due
//   REM armed have now last boot lost              -> remaining_s
//   SUP have age_ms                                -> supervision state
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string>

#include "ecco_safe_release.h"

using namespace ecco_r1;

static CtTrust g_ct;
static ProtectionState g_prot;
static PostRaiseWatch g_watch;

int main() {
  char line[640];
  while (std::fgets(line, sizeof(line), stdin) != nullptr) {
    char cmd[32] = {0};
    long long a[19] = {0};
    int n = std::sscanf(line, "%31s %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld", cmd, &a[0], &a[1], &a[2], &a[3], &a[4], &a[5], &a[6], &a[7], &a[8],
                        &a[9], &a[10], &a[11], &a[12], &a[13], &a[14], &a[15], &a[16], &a[17], &a[18]);
    if (n <= 0) continue;
    const std::string c(cmd);
    if (c == "GATE") {
      GateIn g;
      g.kind = (uint8_t) a[0];
      g.live_a = (uint16_t) a[1];
      g.target_a = (uint16_t) a[2];
      g.power_old_w = (int32_t) a[3];
      g.power_new_w = (int32_t) a[4];
      g.grid_active = a[5] != 0;
      g.latch_set = a[6] != 0;
      g.latch_exempt = a[7] != 0;
      g.f4_pending = a[8] != 0;
      g.ct_fresh = a[9] != 0;
      g.bus_quiet = a[10] != 0;
      g.ownership_ok = a[11] != 0;
      g.import_latest_w = (int32_t) a[12];
      g.import_mean30_w = (int32_t) a[13];
      g.ceiling_latched_w = (int32_t) a[14];
      const GateOut o = gate_decide(g);
      std::printf("%d %d %d %d %d %d %d\n", (int) o.decision, (int) o.reason, (int) o.allowed_a, (int) o.estimate_w, (int) o.headroom_w, o.headroom_valid ? 1 : 0,
                  (int) o.safe_a);
    } else if (c == "GATEB") {  // FW5-09: the gate with the battery composition (gate_with_battery): GATE's fields, then discharge_rule batt_ok batt_discharge_w
      GateIn g;
      g.kind = (uint8_t) a[0];
      g.live_a = (uint16_t) a[1];
      g.target_a = (uint16_t) a[2];
      g.power_old_w = (int32_t) a[3];
      g.power_new_w = (int32_t) a[4];
      g.grid_active = a[5] != 0;
      g.latch_set = a[6] != 0;
      g.latch_exempt = a[7] != 0;
      g.f4_pending = a[8] != 0;
      g.ct_fresh = a[9] != 0;
      g.bus_quiet = a[10] != 0;
      g.ownership_ok = a[11] != 0;
      g.import_latest_w = (int32_t) a[12];
      g.import_mean30_w = (int32_t) a[13];
      g.ceiling_latched_w = (int32_t) a[14];
      g.discharge_rule = (uint8_t) a[15];
      g.idle_slot = a[18] != 0;  // FW6-01: the re-tick of a slot that cannot start charging now (the planned charge is not added)
      const GateOut o = gate_decide(gate_with_battery(g, a[16] != 0, (int32_t) a[17]));
      std::printf("%d %d %d %d %d %d %d\n", (int) o.decision, (int) o.reason, (int) o.allowed_a, (int) o.estimate_w, (int) o.headroom_w, o.headroom_valid ? 1 : 0, (int) o.safe_a);
    } else if (c == "SAFE") {
      std::printf("%d\n", (int) safe_current_a((int32_t) a[0], (int32_t) a[1], (uint16_t) a[2], (uint16_t) a[3]));
    } else if (c == "DELTA") {
      std::printf("%d\n", (int) delta_ac_w((uint8_t) a[0], (uint16_t) a[1], (uint16_t) a[2], (int32_t) a[3], (int32_t) a[4], a[5] != 0));
    } else if (c == "AC") {
      std::printf("%d\n", (int) charger_ac_w((uint16_t) a[0]));
    } else if (c == "CT_RESET") {
      g_ct = CtTrust{};
      std::printf("ok\n");
    } else if (c == "CT_OBS") {
      ct_observe(g_ct, (uint32_t) a[0], (int32_t) a[1]);
      std::printf("ok\n");
    } else if (c == "CT_Q") {
      const uint32_t t = (uint32_t) a[0];
      const bool open = a[1] != 0;
      const uint8_t st = ct_classify(g_ct, t, open);
      std::printf("%d %d %u %d\n", (int) st, ct_fresh_for_raise(g_ct, t, open) ? 1 : 0, (unsigned) ct_age_s(g_ct, t), import_data_trusted(st, true, true) ? 1 : 0);
    } else if (c == "PROT_RESET") {
      g_prot = ProtectionState{};
      std::printf("ok\n");
    } else if (c == "PROT") {
      const ProtectionOut o = protection_tick(g_prot, a[1] != 0, a[2] != 0, a[3] != 0, (uint8_t) a[4], (uint32_t) a[0]);
      std::printf("%d %d %d %d\n", (int) o.response, o.block_raises ? 1 : 0, o.step_down ? 1 : 0, o.request_f4 ? 1 : 0);
    } else if (c == "WATCH_RESET") {
      g_watch = PostRaiseWatch{};
      std::printf("ok\n");
    } else if (c == "WATCH_RAISE") {
      watch_on_raise(g_watch, (uint32_t) a[0]);
      std::printf("ok\n");
    } else if (c == "WATCH_DEC") {
      const int action = (int) watch_decide(g_watch, (uint32_t) a[0], a[1] != 0, a[2] != 0);  // sequenced: the cycle count is read AFTER the decision
      std::printf("%d %d\n", action, (int) g_watch.f4_cycles);
    } else if (c == "WATCH_ACTIVE") {
      std::printf("%d\n", watch_active(g_watch, (uint32_t) a[0]) ? 1 : 0);
    } else if (c == "DEAD") {
      std::printf("%d\n", dead_man_due(a[0] != 0, a[1] != 0, a[2] != 0, (uint32_t) a[3], (uint32_t) a[4], (uint32_t) a[5], (uint32_t) a[6]) ? 1 : 0);
    } else if (c == "REM") {
      std::printf("%d\n", (int) deadman_remaining_s(a[0] != 0, a[1] != 0, (uint32_t) a[2], (uint32_t) a[3], (uint32_t) a[4], (uint32_t) a[5]));
    } else if (c == "SUP") {
      std::printf("%d\n", (int) supervision_state(a[0] != 0, (uint32_t) a[1]));
    } else {
      std::printf("?\n");
    }
  }
  return 0;
}
