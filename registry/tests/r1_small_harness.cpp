// Host harness for firmware/include/ecco_r1_small.h (T-004 small records, SV-003 inhibits, the START gate, FW text formats). One command per line on stdin, one reply on stdout.
//   INH <hex32>                  -> defect skip hold cut binding sealed_binding
//   SET <hex32> <load>           -> defect mode binding sealed_binding mode_from
//   PLN <hex32>                  -> defect state mask reason not_before binding sealed_binding
//   PMAKE cleared grid reason trusted slot_end   -> hex32 of the sealed record
//   DUE <hex32> trusted now uptime               -> due overdue
//   IACT until readable trusted now lost lost_s  -> 0|1
//   START latch other skip hold cut pvalid match sup stable ct safe   -> tokens reason
//   SLOTS mask cap | TOKS tokens cap | HELD mask fault cap | EVENT seq up kind reason result detail cap     -> S:<text>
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
static bool parse_hex(const std::string &s, SmallBytes &out) {
  if (s.size() != 2 * out.size()) return false;
  for (size_t i = 0; i < out.size(); i++) {
    const int hi = hexval(s[2 * i]);
    const int lo = hexval(s[2 * i + 1]);
    if (hi < 0 || lo < 0) return false;
    out[i] = (uint8_t) (hi * 16 + lo);
  }
  return true;
}
static std::string to_hex(const SmallBytes &b) {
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
    if (cmd == "INH" || cmd == "SET" || cmd == "PLN") {
      std::string hx;
      in >> hx;
      SmallBytes b{};
      if (!parse_hex(hx, b)) {
        std::printf("badhex\n");
      } else if (cmd == "INH") {
        const InhibitRecordV1 r = decode_inhibit(b);
        std::printf("%d %u %u %u %u %u\n", (int) inhibit_defect(r), (unsigned) r.skip_until, (unsigned) r.hold_until, (unsigned) r.cut_until, (unsigned) r.binding,
                    (unsigned) seal_inhibit(r).binding);
      } else if (cmd == "SET") {
        unsigned load = 0;
        in >> load;
        const UrmSettingsV1 r = decode_settings(b);
        std::printf("%d %d %u %u %d\n", (int) settings_defect(r), (int) r.mode, (unsigned) r.binding, (unsigned) seal_settings(r).binding, (int) settings_mode_from((uint8_t) load, r));
      } else {
        const PlannedStopRecordV1 r = decode_planned(b);
        std::printf("%d %d %d %d %u %u %u\n", (int) planned_defect(r), (int) r.state, (int) r.owed_mask, (int) r.reason, (unsigned) r.not_before_epoch, (unsigned) r.binding,
                    (unsigned) seal_planned(r).binding);
      }
    } else if (cmd == "PMAKE") {
      unsigned cleared = 0, grid = 0, reason = 0, trusted = 0;
      unsigned long long slot_end = 0;
      in >> cleared >> grid >> reason >> trusted >> slot_end;
      std::printf("%s\n", to_hex(encode_planned(planned_stop_make((uint8_t) cleared, (uint8_t) grid, (uint8_t) reason, trusted != 0, (uint32_t) slot_end))).c_str());
    } else if (cmd == "DUE") {
      std::string hx;
      unsigned trusted = 0;
      unsigned long long now = 0, up = 0;
      in >> hx >> trusted >> now >> up;
      SmallBytes b{};
      if (!parse_hex(hx, b)) {
        std::printf("badhex\n");
      } else {
        const PlannedStopRecordV1 r = decode_planned(b);
        std::printf("%d %d\n", baseline_due(r, trusted != 0, (uint32_t) now, (uint32_t) up) ? 1 : 0, baseline_overdue(r, trusted != 0, (uint32_t) now, (uint32_t) up) ? 1 : 0);
      }
    } else if (cmd == "IACT") {
      unsigned long long until = 0, now = 0, lost_s = 0;
      unsigned readable = 0, trusted = 0, lost = 0;
      in >> until >> readable >> trusted >> now >> lost >> lost_s;
      std::printf("%d\n", inhibit_active((uint32_t) until, readable != 0, trusted != 0, (uint32_t) now, lost != 0, (uint32_t) lost_s) ? 1 : 0);
    } else if (cmd == "START") {
      StartIn s;
      unsigned v[11] = {0};
      for (int i = 0; i < 11; i++) in >> v[i];
      s.latch = v[0] != 0;
      s.other_lease = v[1] != 0;
      s.skip_active = v[2] != 0;
      s.hold_active = v[3] != 0;
      s.cut_active = v[4] != 0;
      s.profile_valid = v[5] != 0;
      s.live_match = v[6] != 0;
      s.supervision = (uint8_t) v[7];
      s.supervision_stable = v[8] != 0;
      s.ct_trusted = v[9] != 0;
      s.safe_start_a = (uint16_t) v[10];
      const StartOut o = start_decide(s);
      std::printf("%u %d\n", (unsigned) o.tokens, (int) o.reason);
    } else if (cmd == "SLOTS" || cmd == "TOKS" || cmd == "HELD" || cmd == "EVENT") {
      char buf[512];
      size_t cap = 0, n = 0;
      if (cmd == "SLOTS") {
        unsigned m = 0;
        in >> m >> cap;
        if (cap > sizeof(buf)) cap = sizeof(buf);
        n = slots_text((uint8_t) m, buf, cap);
      } else if (cmd == "TOKS") {
        unsigned m = 0;
        in >> m >> cap;
        if (cap > sizeof(buf)) cap = sizeof(buf);
        n = start_tokens_text((uint16_t) m, buf, cap);
      } else if (cmd == "HELD") {
        unsigned long long m = 0;
        unsigned fault = 0;
        in >> m >> fault >> cap;
        if (cap > sizeof(buf)) cap = sizeof(buf);
        n = held_back_text((uint32_t) m, (uint8_t) fault, buf, cap);
      } else {
        unsigned long long seq = 0, up = 0;
        std::string kind, reason, result, detail;
        in >> seq >> up >> kind >> reason >> result >> detail >> cap;
        if (cap > sizeof(buf)) cap = sizeof(buf);
        n = event_line((uint32_t) seq, (uint32_t) up, kind.c_str(), reason.c_str(), result.c_str(), detail.c_str(), buf, cap);
      }
      std::printf("%u S:%s\n", (unsigned) n, cap > 0 ? buf : "");
    } else {
      std::printf("?\n");
    }
    std::fflush(stdout);
  }
  return 0;
}
