// Host harness for firmware/include/ecco_urm_records.h (T-004). One command per line on stdin, one reply line on stdout.
// Records travel as lowercase hex of their stored bytes; the Python test builds them and the harness decodes, classifies and re-encodes them.
//
//   PDEC <hex 224>    -> defect class binding_recomputed roundtrip_hex(equal to the input when the codec is lossless) sealed_binding
//   RDEC <hex 256>    -> defect published_state latch(load OK) binding_recomputed roundtrip_hex sealed_binding
//   RLOAD <load> <hex 256> -> latch published_state  (the fail-closed latch for a load result)
//   PLOAD <load> <hex 224> -> class
//   KEY <tag>         -> FNV-1 32 preference key of a tag
//   CLEAR seq changes -> hex of the sealed CLEAR record
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string>

#include "ecco_urm_records.h"

using namespace ecco_r1;

static int hexval(char c) {
  if (c >= '0' && c <= '9') return c - '0';
  if (c >= 'a' && c <= 'f') return c - 'a' + 10;
  if (c >= 'A' && c <= 'F') return c - 'A' + 10;
  return -1;
}

template<size_t N> static bool parse_hex(const char *s, std::array<uint8_t, N> &out) {
  for (size_t i = 0; i < N; i++) {
    const int hi = hexval(s[2 * i]);
    const int lo = hexval(s[2 * i + 1]);
    if (hi < 0 || lo < 0) return false;
    out[i] = (uint8_t) (hi * 16 + lo);
  }
  return true;
}

template<size_t N> static std::string to_hex(const std::array<uint8_t, N> &b) {
  static const char *d = "0123456789abcdef";
  std::string s;
  for (size_t i = 0; i < N; i++) {
    s += d[b[i] >> 4];
    s += d[b[i] & 15];
  }
  return s;
}

int main() {
  static char line[2048];
  while (std::fgets(line, sizeof(line), stdin) != nullptr) {
    char cmd[16] = {0};
    char a[600] = {0};
    char b[600] = {0};
    const int n = std::sscanf(line, "%15s %599s %599s", cmd, a, b);
    if (n <= 0) continue;
    const std::string c(cmd);
    if (c == "PDEC") {
      ProfileV2Bytes bytes{};
      if (!parse_hex(a, bytes)) {
        std::printf("badhex\n");
      } else {
        const FallbackProfileV2 p = decode_profile_v2(bytes);
        const FallbackProfileV2 sealed = seal_profile_v2(p);
        std::printf("%d %d %llu %s %llu\n", (int) profile_v2_defect(p), (int) classify_profile_v2(RL_OK, p), (unsigned long long) profile_v2_binding(p),
                    to_hex(encode_profile_v2(p)).c_str(), (unsigned long long) sealed.binding);
      }
    } else if (c == "RDEC") {
      RecoveryV2Bytes bytes{};
      if (!parse_hex(a, bytes)) {
        std::printf("badhex\n");
      } else {
        const RecoveryRecordV2 s = decode_recovery_v2(bytes);
        const RecoveryRecordV2 sealed = seal_recovery_v2(s);
        std::printf("%d %d %d %llu %s %llu\n", (int) recovery_v2_defect(s), (int) published_state_of(s), recovery_latch_from(RL_OK, s) ? 1 : 0,
                    (unsigned long long) recovery_v2_binding(s), to_hex(encode_recovery_v2(s)).c_str(), (unsigned long long) sealed.binding);
      }
    } else if (c == "RLOAD") {
      RecoveryV2Bytes bytes{};
      if (!parse_hex(b, bytes)) {
        std::printf("badhex\n");
      } else {
        const RecoveryRecordV2 s = decode_recovery_v2(bytes);
        std::printf("%d %d\n", recovery_latch_from((uint8_t) std::atoi(a), s) ? 1 : 0, (int) published_state_of(s));
      }
    } else if (c == "PLOAD") {
      ProfileV2Bytes bytes{};
      if (!parse_hex(b, bytes)) {
        std::printf("badhex\n");
      } else {
        std::printf("%d\n", (int) classify_profile_v2((uint8_t) std::atoi(a), decode_profile_v2(bytes)));
      }
    } else if (c == "KEY") {
      std::printf("%u\n", (unsigned) tag_key_fnv1_32(a));
    } else if (c == "CLEAR") {
      std::printf("%s\n", to_hex(encode_recovery_v2(recovery_v2_clear_record((uint32_t) std::atoll(a), (uint16_t) std::atoi(b)))).c_str());
    } else {
      std::printf("?\n");
    }
    std::fflush(stdout);
  }
  return 0;
}
