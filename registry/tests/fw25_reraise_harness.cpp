// Host harness for item RR1 (fw25): the pure functions of the bounded re-raise in firmware/include/ecco_r1_runtime.h, driven by registry/tests/test_fw25_reraise.py.
// One command per line on stdin, one reply per line on stdout:
//   CONSTS                                                    -> <kReraiseStableTicks> <kReraiseMarginW> <kReraiseStepA> <kReraiseSettleS>
//   TRACK <ok_ticks> <ct_ok> <mean_w> <latest_w> <ceiling_w> <rise_w> <since_write_s>   -> the new tick count (r1_reraise_track)
//   REQ <plan_request_a> <v_a> <forced_writes> <ok_ticks>     -> the request to make, 0 = none (r1_reraise_request)
#include <cstdint>
#include <cstdio>
#include <iostream>
#include <sstream>
#include <string>

#include "ecco_r1_runtime.h"

using namespace ecco_r1;

int main() {
  std::string line;
  while (std::getline(std::cin, line)) {
    std::istringstream in(line);
    std::string cmd;
    if (!(in >> cmd)) continue;
    if (cmd == "CONSTS") {
      std::printf("%u %d %u %u\n", (unsigned) kReraiseStableTicks, (int) kReraiseMarginW, (unsigned) kReraiseStepA, (unsigned) kReraiseSettleS);
    } else if (cmd == "TRACK") {
      long long ok = 0, ct = 0, mean = 0, latest = 0, ceiling = 0, rise = 0, since = 0;
      in >> ok >> ct >> mean >> latest >> ceiling >> rise >> since;
      std::printf("%u\n", (unsigned) r1_reraise_track((uint8_t) ok, ct != 0, (int32_t) mean, (int32_t) latest, (uint32_t) ceiling, (int32_t) rise, (uint32_t) since));
    } else if (cmd == "REQ") {
      long long plan = 0, v = 0, forced = 0, ok = 0;
      in >> plan >> v >> forced >> ok;
      std::printf("%u\n", (unsigned) r1_reraise_request((uint16_t) plan, (uint16_t) v, (uint8_t) forced, (uint8_t) ok));
    } else {
      std::printf("?\n");
    }
    std::fflush(stdout);
  }
  return 0;
}
