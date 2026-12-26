// Host harness for item RR1 (fw25): the pure functions of the bounded re-raise in firmware/include/ecco_r1_runtime.h, driven by registry/tests/test_fw25_reraise.py.
// One command per line on stdin, one reply per line on stdout:
//   CONSTS                                                    -> <kReraiseStableTicks> <kReraiseMarginW> <kReraiseStepA> <kReraiseSettleS> <kReraiseSlewA>
//   TRACK <ok_ticks> <ct_ok> <mean_w> <latest_w> <ceiling_w> <rise_w> <since_write_s>   -> the new tick count (r1_reraise_track)
//   TARGET <plan_request_a> <v_a> <floor_a>                   -> the value the next raise would ask, 0 = none can be made (r1_reraise_target; review FW-R3)
//   REQ <plan_request_a> <v_a> <forced_writes> <ok_ticks> <floor_a>   -> the request to make, 0 = none (r1_reraise_request)
#include <cstdint>
#include <cstdio>
#include <iostream>
#include <sstream>
#include <string>

#include "ecco_gentle_charge.h"
#include "ecco_r1_runtime.h"

using namespace ecco_r1;

// the runtime restates the ordinary slew of one raise (it names no ecco_gentle symbol): pinned equal to the lease engine's own here
static_assert(kReraiseSlewA == ecco_gentle::kSlewA, "the re-raise respects the ordinary slew of the lease engine");
static_assert(kReraiseStepA < ecco_gentle::kSlewA && kReraiseStepA % ecco_gentle::kStepA == 0, "a re-raise step is a multiple of 5 A inside the ordinary slew");

int main() {
  std::string line;
  while (std::getline(std::cin, line)) {
    std::istringstream in(line);
    std::string cmd;
    if (!(in >> cmd)) continue;
    if (cmd == "CONSTS") {
      std::printf("%u %d %u %u %u\n", (unsigned) kReraiseStableTicks, (int) kReraiseMarginW, (unsigned) kReraiseStepA, (unsigned) kReraiseSettleS, (unsigned) kReraiseSlewA);
    } else if (cmd == "TRACK") {
      long long ok = 0, ct = 0, mean = 0, latest = 0, ceiling = 0, rise = 0, since = 0;
      in >> ok >> ct >> mean >> latest >> ceiling >> rise >> since;
      std::printf("%u\n", (unsigned) r1_reraise_track((uint8_t) ok, ct != 0, (int32_t) mean, (int32_t) latest, (uint32_t) ceiling, (int32_t) rise, (uint32_t) since));
    } else if (cmd == "TARGET") {
      long long plan = 0, v = 0, floor_a = 0;
      in >> plan >> v >> floor_a;
      std::printf("%u\n", (unsigned) r1_reraise_target((uint16_t) plan, (uint16_t) v, (uint16_t) floor_a));
    } else if (cmd == "REQ") {
      long long plan = 0, v = 0, forced = 0, ok = 0, floor_a = 0;
      in >> plan >> v >> forced >> ok >> floor_a;
      std::printf("%u\n", (unsigned) r1_reraise_request((uint16_t) plan, (uint16_t) v, (uint8_t) forced, (uint8_t) ok, (uint16_t) floor_a));
    } else {
      std::printf("?\n");
    }
    std::fflush(stdout);
  }
  return 0;
}
