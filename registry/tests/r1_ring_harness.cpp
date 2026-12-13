// Host harness for the RecoveryRingV2 codec of firmware/include/ecco_r1_small.h (S-003). One command per line on stdin, one reply on stdout.
//   RING <hex256>                        -> eight entries, each "seq epoch reason result state f4 held check" (decoded: a damaged or empty entry reads as all zero)
//   RPUSH <hex256> seq epoch reason result state f4 held   -> hex256 of the ring with that episode pushed in front (the entry is sealed here)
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
static bool parse_hex(const std::string &s, RingBytes &out) {
  if (s.size() != 2 * out.size()) return false;
  for (size_t i = 0; i < out.size(); i++) {
    const int hi = hexval(s[2 * i]);
    const int lo = hexval(s[2 * i + 1]);
    if (hi < 0 || lo < 0) return false;
    out[i] = (uint8_t) (hi * 16 + lo);
  }
  return true;
}
static std::string to_hex(const RingBytes &b) {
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
    std::string cmd, hx;
    if (!(in >> cmd >> hx)) continue;
    RingBytes b{};
    if (!parse_hex(hx, b)) {
      std::printf("badhex\n");
    } else if (cmd == "RING") {
      const RecoveryRingV2 r = decode_ring(b);
      for (size_t i = 0; i < RING_ENTRIES; i++) {
        std::printf("%s%u %u %d %d %d %d %u %u", i ? " | " : "", (unsigned) r.e[i].event_seq, (unsigned) r.e[i].epoch, (int) r.e[i].reason, (int) r.e[i].result, (int) r.e[i].state,
                    (int) r.e[i].f4_slots, (unsigned) r.e[i].held_back_low, (unsigned) r.e[i].check);
      }
      std::printf("\n");
    } else if (cmd == "RPUSH") {
      unsigned long long v[7] = {0};
      for (int i = 0; i < 7; i++) in >> v[i];
      RingEntryRec e;
      e.event_seq = (uint32_t) v[0];
      e.epoch = (uint32_t) v[1];
      e.reason = (uint8_t) v[2];
      e.result = (uint8_t) v[3];
      e.state = (uint8_t) v[4];
      e.f4_slots = (uint8_t) v[5];
      e.held_back_low = (uint16_t) v[6];
      std::printf("%s\n", to_hex(encode_ring(ring_push(decode_ring(b), e))).c_str());
    } else {
      std::printf("?\n");
    }
    std::fflush(stdout);
  }
  return 0;
}
