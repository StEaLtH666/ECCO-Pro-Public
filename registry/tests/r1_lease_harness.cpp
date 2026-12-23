// Host harness for the LeaseRecordV2 codec of firmware/include/ecco_r1_small.h (S-004). One command per line on stdin, one reply on stdout.
//   LEASE <hex64>                 -> defect state kind adjusted planned original floor max forced changes ceiling bound end start binding sealed_binding
//   LMAKE <state kind adj planned original floor max forced changes ceiling bound end start> -> hex64 of the SEALED record
//   LREST <hex64> <load> <lease_open> <original> [cap_w] -> the latched ceiling lease_restore_ceiling() would put back (0 = nothing); no cap_w = the function's own default (the factory 63 A cap, 11000 W)
#include <array>
#include <cstdint>
#include <cstdio>
#include <iostream>
#include <sstream>
#include <string>

#include "ecco_r1_small.h"

using namespace ecco_r1;

static int hexval(char c) {
  if (c >= '0' && c <= '9') return c - '0';
  if (c >= 'a' && c <= 'f') return c - 'a' + 10;
  if (c >= 'A' && c <= 'F') return c - 'A' + 10;
  return -1;
}
static bool parse_hex(const std::string &s, LeaseBytes &out) {
  if (s.size() != 2 * out.size()) return false;
  for (size_t i = 0; i < out.size(); i++) {
    const int hi = hexval(s[2 * i]);
    const int lo = hexval(s[2 * i + 1]);
    if (hi < 0 || lo < 0) return false;
    out[i] = (uint8_t) (hi * 16 + lo);
  }
  return true;
}
static std::string to_hex(const LeaseBytes &b) {
  static const char *d = "0123456789abcdef";
  std::string s;
  for (size_t i = 0; i < b.size(); i++) {
    s += d[b[i] >> 4];
    s += d[b[i] & 15];
  }
  return s;
}

int main() {
  std::string line;
  while (std::getline(std::cin, line)) {
    std::istringstream in(line);
    std::string cmd;
    if (!(in >> cmd)) continue;
    if (cmd == "LEASE" || cmd == "LREST") {
      std::string hx;
      in >> hx;
      LeaseBytes b{};
      if (!parse_hex(hx, b)) {
        std::printf("badhex\n");
      } else if (cmd == "LEASE") {
        const LeaseRecordV2 r = decode_lease(b);
        std::printf("%d %d %d %d %d %d %d %d %d %d %u %u %u %u %u %u\n", (int) lease_defect(r), (int) r.state, (int) r.kind, (int) r.adjusted_mask, (int) r.planned_owed_mask,
                    (int) r.original_a, (int) r.staged_floor_a, (int) r.staged_max_a, (int) r.forced_used, (int) r.changes_used, (unsigned) r.latched_ceiling_w, (unsigned) r.bound_s,
                    (unsigned) r.end_epoch, (unsigned) r.start_epoch, (unsigned) r.binding, (unsigned) seal_lease(r).binding);
      } else {
        unsigned load = 0, open = 0, original = 0;
        long long cap = -1;
        in >> load >> open >> original;
        const bool has_cap = (bool) (in >> cap);
        const unsigned got = has_cap ? (unsigned) lease_restore_ceiling((uint8_t) load, decode_lease(b), open != 0, (uint16_t) original, (uint32_t) cap)
                                     : (unsigned) lease_restore_ceiling((uint8_t) load, decode_lease(b), open != 0, (uint16_t) original);
        std::printf("%u\n", got);
      }
    } else if (cmd == "LMAKE") {
      unsigned long long v[13] = {0};
      for (int i = 0; i < 13; i++) in >> v[i];
      LeaseRecordV2 r;
      r.state = (uint8_t) v[0];
      r.kind = (uint8_t) v[1];
      r.adjusted_mask = (uint8_t) v[2];
      r.planned_owed_mask = (uint8_t) v[3];
      r.original_a = (uint16_t) v[4];
      r.staged_floor_a = (uint16_t) v[5];
      r.staged_max_a = (uint16_t) v[6];
      r.forced_used = (uint8_t) v[7];
      r.changes_used = (uint8_t) v[8];
      r.latched_ceiling_w = (uint32_t) v[9];
      r.bound_s = (uint32_t) v[10];
      r.end_epoch = (uint32_t) v[11];
      r.start_epoch = (uint32_t) v[12];
      std::printf("%s\n", to_hex(encode_lease(seal_lease(r))).c_str());
    } else {
      std::printf("?\n");
    }
    std::fflush(stdout);
  }
  return 0;
}
