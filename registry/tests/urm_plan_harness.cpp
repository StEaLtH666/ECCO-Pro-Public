// Host harness for firmware/include/ecco_urm_plan.h (T-003, restore planner). One command per line on stdin, one reply line on stdout.
//
//   NEXT  <profile hex 224> <tickable> <live: r230 r232 r243 r244 r248 p0..p5 t0..t5 s0..s5 x0..x5>
//         -> kind gated raise_kind reg value slot live_a power_old power_new index result reason  |  gate-in: g_kind g_live g_target g_pold g_pnew g_grid g_exempt
//   FACTS <profile hex> <live...>  -> ctx in_domain e1 diff_mask differs_raising no_grid verify_wrote verify_none protect_only_result restrictive_protect(index) restrictive_all(index)
//   RESUME <profile hex> <record hex 256> <live...> -> 0|1
//   RESTR <profile hex> <flags: 1 sources, 2 targets> <live...> -> kind reg value slot index   (urm_restrictive_step, also for out-of-domain live values)
//   HOLD <reason> -> result      BOUND <s> -> seconds      BACK <n> -> seconds
#include <array>
#include <cstdint>
#include <cstdio>
#include <iostream>
#include <sstream>
#include <string>

#include "ecco_urm_plan.h"

using namespace ecco_r1;

static int hexval(char c) {
  if (c >= '0' && c <= '9') return c - '0';
  if (c >= 'a' && c <= 'f') return c - 'a' + 10;
  if (c >= 'A' && c <= 'F') return c - 'A' + 10;
  return -1;
}

template<size_t N> static bool parse_hex(const std::string &s, std::array<uint8_t, N> &out) {
  if (s.size() != 2 * N) return false;
  for (size_t i = 0; i < N; i++) {
    const int hi = hexval(s[2 * i]);
    const int lo = hexval(s[2 * i + 1]);
    if (hi < 0 || lo < 0) return false;
    out[i] = (uint8_t) (hi * 16 + lo);
  }
  return true;
}

static bool read_live(std::istringstream &in, UrmLive &l) {
  unsigned v;
  auto next = [&](uint16_t &dst) -> bool {
    if (!(in >> v)) return false;
    dst = (uint16_t) v;
    return true;
  };
  if (!next(l.r230) || !next(l.r232) || !next(l.r243) || !next(l.r244) || !next(l.r248)) return false;
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if (!next(l.power[i])) return false;
  }
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if (!next(l.target[i])) return false;
  }
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if (!next(l.source[i])) return false;
  }
  for (uint8_t i = 0; i < kSlotCount; i++) {
    if (!next(l.times[i])) return false;
  }
  return true;
}

int main() {
  std::string line;
  while (std::getline(std::cin, line)) {
    std::istringstream in(line);
    std::string cmd;
    if (!(in >> cmd)) continue;
    if (cmd == "NEXT" || cmd == "FACTS" || cmd == "RESUME" || cmd == "RESTR") {
      std::string phex;
      in >> phex;
      ProfileV2Bytes pb{};
      if (!parse_hex(phex, pb)) {
        std::printf("badhex\n");
        std::fflush(stdout);
        continue;
      }
      const FallbackProfileV2 p = decode_profile_v2(pb);
      if (cmd == "RESUME") {
        std::string rhex;
        in >> rhex;
        RecoveryV2Bytes rb{};
        UrmLive l;
        if (!parse_hex(rhex, rb) || !read_live(in, l)) {
          std::printf("badargs\n");
        } else {
          std::printf("%d\n", urm_resume_allowed(p, decode_recovery_v2(rb), l) ? 1 : 0);
        }
      } else if (cmd == "RESTR") {
        unsigned flags = 0;
        UrmLive l;
        if (!(in >> flags) || !read_live(in, l)) {
          std::printf("badargs\n");
        } else {
          const UrmStep s = urm_restrictive_step(p, l, (flags & 1u) != 0, (flags & 2u) != 0);
          std::printf("%d %u %u %d %d\n", (int) s.kind, (unsigned) s.reg, (unsigned) s.value, (int) s.slot, (int) s.index);
        }
      } else if (cmd == "NEXT") {
        unsigned tick = 0;
        UrmLive l;
        if (!(in >> tick) || !read_live(in, l)) {
          std::printf("badargs\n");
        } else {
          const UrmStep s = urm_next_step(p, l, (uint8_t) tick);
          const GateIn g = urm_gate_in(s, l);
          std::printf("%d %d %d %u %u %d %u %u %u %d %d %d | %d %u %u %d %d %d %d\n", (int) s.kind, s.gated ? 1 : 0, (int) s.raise_kind, (unsigned) s.reg, (unsigned) s.value,
                      (int) s.slot, (unsigned) s.live_a, (unsigned) s.power_old, (unsigned) s.power_new, (int) s.index, (int) s.result, (int) s.reason, (int) g.kind,
                      (unsigned) g.live_a, (unsigned) g.target_a, (int) g.power_old_w, (int) g.power_new_w, g.grid_active ? 1 : 0, g.latch_exempt ? 1 : 0);
        }
      } else {
        UrmLive l;
        if (!read_live(in, l)) {
          std::printf("badargs\n");
        } else {
          std::printf("%d %d %d %u %d %d %d %d %d %d %d\n", urm_ctx_equal(p, l) ? 1 : 0, urm_live_in_domain(l) ? 1 : 0, urm_e1_equal(p, l) ? 1 : 0,
                      (unsigned) urm_diff_mask(p, l), urm_differs_raising(p, l) ? 1 : 0, urm_no_grid_bit(l) ? 1 : 0, (int) urm_verify_result(p, l, true),
                      (int) urm_verify_result(p, l, false), (int) urm_protect_only_result(p, l), (int) urm_restrictive_step(p, l, false, false).index,
                      (int) urm_restrictive_step(p, l, true, true).index);
        }
      }
    } else if (cmd == "HOLD") {
      unsigned r = 0;
      in >> r;
      std::printf("%d\n", (int) urm_hold_result((uint8_t) r));
    } else if (cmd == "BOUND") {
      unsigned long long s = 0;
      in >> s;
      std::printf("%u\n", (unsigned) urm_r3_bound_s((uint32_t) s));
    } else if (cmd == "BACK") {
      unsigned n = 0;
      in >> n;
      std::printf("%u\n", (unsigned) urm_backoff_s((uint8_t) n));
    } else {
      std::printf("?\n");
    }
    std::fflush(stdout);
  }
  return 0;
}
