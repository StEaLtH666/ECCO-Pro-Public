// Host harness for the PURE supply limit functions of firmware/include/ecco_r1_contract.h (supply limit change, 21 Dec 2026). One command per line on stdin, one reply on stdout.
//   CAP <amps>                                   -> supply_cap_w(amps)
//   AMPSOK <amps>                                -> supply_limit_amps_ok(amps) as 0/1
//   CHECK <amps>                                 -> supply_limit_check(amps)
//   DEFECT <amps> <check>                        -> supply_limit_defect(amps, check)
//   LIVE <valid> <amps>                          -> live_cap_w(valid, amps)
//   BCAP <cap_w>                                 -> bounded_cap_w(cap_w)
//   EFF <latched_w>                              -> effective_ceiling_w(latched_w)
//   INFORCE <latched_w> <cap_w>                  -> ceiling_in_force_w(latched_w, cap_w)
//   FACT <lease_open> <latched_w> <cap_w>        -> ceiling_fact_w(lease_open, latched_w, cap_w)
//   DECIDE <is_number> <req> <cur> <cur_valid> <armed> <idle> -> supply_limit_decide(...)
//   CONST                                        -> envelope default floor voltage margin factory min hardmax mul add
#include <cstdint>
#include <cstdio>
#include <iostream>
#include <sstream>
#include <string>

#include "ecco_r1_contract.h"

using namespace ecco_r1;

int main() {
  std::string line;
  while (std::getline(std::cin, line)) {
    std::istringstream in(line);
    std::string cmd;
    if (!(in >> cmd)) continue;
    long long a = 0, b = 0, c = 0, d = 0, e = 0, f = 0;
    if (cmd == "CAP") {
      in >> a;
      std::printf("%d\n", (int) supply_cap_w((uint32_t) a));
    } else if (cmd == "AMPSOK") {
      in >> a;
      std::printf("%d\n", supply_limit_amps_ok((int32_t) a) ? 1 : 0);
    } else if (cmd == "CHECK") {
      in >> a;
      std::printf("%u\n", (unsigned) supply_limit_check((int32_t) a));
    } else if (cmd == "DEFECT") {
      in >> a >> b;
      std::printf("%d\n", (int) supply_limit_defect((int32_t) a, (uint32_t) b));
    } else if (cmd == "LIVE") {
      in >> a >> b;
      std::printf("%d\n", (int) live_cap_w(a != 0, (int32_t) b));
    } else if (cmd == "BCAP") {
      in >> a;
      std::printf("%d\n", (int) bounded_cap_w((int32_t) a));
    } else if (cmd == "EFF") {
      in >> a;
      std::printf("%d\n", (int) effective_ceiling_w((int32_t) a));
    } else if (cmd == "INFORCE") {
      in >> a >> b;
      std::printf("%d\n", (int) ceiling_in_force_w((int32_t) a, (int32_t) b));
    } else if (cmd == "FACT") {
      in >> a >> b >> c;
      std::printf("%d\n", (int) ceiling_fact_w(a != 0, (int32_t) b, (int32_t) c));
    } else if (cmd == "DECIDE") {
      in >> a >> b >> c >> d >> e >> f;
      std::printf("%d\n", (int) supply_limit_decide(a != 0, (int32_t) b, (int32_t) c, d != 0, e != 0, f != 0));
    } else if (cmd == "CONST") {
      std::printf("%d %d %d %d %d %u %u %u %u %u\n", (int) kImportCeilingMaxW, (int) kImportCeilingDefaultW, (int) kImportCeilingFloorW, (int) kSupplyMinVoltageV, (int) kSupplyMarginW,
                  (unsigned) kSupplyLimitFactoryA, (unsigned) kSupplyLimitMinA, (unsigned) kSupplyLimitHardMaxA, (unsigned) kSupplyLimitCheckMul, (unsigned) kSupplyLimitCheckAdd);
    } else {
      std::printf("?\n");
    }
    std::fflush(stdout);
  }
  return 0;
}
