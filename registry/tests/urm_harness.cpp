// Interactive host harness for firmware/include/ecco_urm.h (T-003, the URM machine). One command per line on stdin, one reply line on stdout:
//   "<ret> <a> <b> | <snapshot numbers...> <record hex>"
// The Python test drives this harness and registry/urm_model.py with the SAME commands and requires identical replies at every step.
//
//   ENV now bus obl pclass ct own latest mean30 tick secs epoch feat ceil ready attest gl batt_ok batt_w cview   set the environment (all integers; the last four: the grid is lost, the battery reading is known, the battery discharge in watts, the inverter's own clock was read: FW6-01)
//   PROF <hex 224>        set the environment's profile (used when pclass is 5 = VALID)
//   MODE n                set the mode (0 PROTECT_ONLY, 1 FULL)
//   BOOT load <hex 256|-> obl      boot with a record load result and the loaded record
//   TRIG f4reason recreason        a trigger edge
//   STEP                           ret = action kind, a = reg, b = value
//   COMMIT ok | F4READ ok w0..w5 | F4WRITE ok | READ ok <29 live numbers> | WRITE ok | TERM any
//   OWN restore|reactivate|accept  ret = refusal
//   RESET (a power cycle: a fresh machine) | DREST | NOTE | SNAP
#include <array>
#include <cstdint>
#include <cstdio>
#include <iostream>
#include <sstream>
#include <string>

#include "ecco_urm.h"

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
template<size_t N> static std::string to_hex(const std::array<uint8_t, N> &b) {
  static const char *d = "0123456789abcdef";
  std::string s;
  for (size_t i = 0; i < N; i++) {
    s += d[b[i] >> 4];
    s += d[b[i] & 15];
  }
  return s;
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

static UrmMachine M;
static UrmEnv E;

static void print_snapshot(int ret, unsigned a, unsigned b) {
  const F4Run &f = M.f4;
  const RecoveryRecordV2 &r = M.rec;
  std::printf("%d %u %u |", ret, a, b);
  const long long v[] = {M.stage, M.durable_lost, M.commit_owed, M.commit_failed, M.holds, M.last_hold_reason, M.mismatch, M.lower_tries, M.final_fails, M.r3_started,
                         M.resuming, M.wrote_any, M.wrote_lower, M.terminated_any, (long long) M.raises, M.settle_hold, M.deferred_f4, M.f4_unconfirmed_recorded, M.mode,
                         urm_latch(M), urm_published_state(M), M.ring_ready, (long long) M.ring.event_seq, (long long) M.ring.epoch, M.ring.reason, M.ring.result, M.ring.state,
                         M.ring.f4_slots, M.ring.held_back_low, f.phase, f.state, f.reason, f.attempts, f.write_index, f.latch_ram, f.episode_slots, (long long) f.runs,
                         (long long) f.unconfirmed, M.step.reg, M.step.value, M.step.index, r.state, r.result, r.reason, (long long) r.event_seq, r.f4_slots, r.fault_code,
                         (long long) r.held_back_mask, r.last_step, r.apply_attempts, r.verify_mismatches, r.flags, r.latched_ceiling_w, r.unexplained_changes,
                         (long long) r.profile_generation, r.mode_at_event, recovery_v2_defect(r), M.f4_asked, M.refires};
  for (long long x : v) std::printf(" %lld", x);
  std::printf(" %s\n", to_hex(encode_recovery_v2(r)).c_str());
}

int main() {
  std::string line;
  while (std::getline(std::cin, line)) {
    std::istringstream in(line);
    std::string cmd;
    if (!(in >> cmd)) continue;
    int ret = 0;
    unsigned a = 0, b = 0;
    if (cmd == "ENV") {
      unsigned long long now = 0;
      int bus, obl, pc, ct, own, latest, mean30, tick, ready, attest, feat, ceil, gl = 0, bok = 1, bw = 0, cview = 1, tview = 1;
      unsigned long long secs, epoch;
      in >> now >> bus >> obl >> pc >> ct >> own >> latest >> mean30 >> tick >> secs >> epoch >> feat >> ceil >> ready >> attest >> gl >> bok >> bw >> cview >> tview;
      E.now_ms = (uint32_t) now;
      E.bus_free = bus != 0;
      E.obligation_open = obl != 0;
      E.profile_class = (uint8_t) pc;
      E.ct_fresh = ct != 0;
      E.ownership_ok = own != 0;
      E.import_latest_w = latest;
      E.import_mean30_w = mean30;
      E.tickable_mask = (uint8_t) tick;
      E.secs_to_slot_end = (uint32_t) secs;
      E.epoch = (uint32_t) epoch;
      E.feature_mask = (uint8_t) feat;
      E.ceiling_latched_w = ceil;
      E.ready = ready != 0;
      E.attest = attest != 0;
      E.grid_lost = gl != 0;
      E.batt_ok = bok != 0;  // FW5-09 (F7): the battery fields reach the lockstep (they never did: no scenario could fail a wrong sign or a missing term of the discharge branch)
      E.batt_discharge_w = bw;
      E.clock_view_ok = cview != 0;  // FW6-01: the inverter's own clock was read (the tickable mask is proven on both clocks)
      E.times_view_ok = tview != 0;  // FW8-01: the cache shows the saved profile's slot times (the discharge of a tickable slot is not counted only then)
    } else if (cmd == "PROF") {
      std::string hx;
      in >> hx;
      ProfileV2Bytes pb{};
      if (parse_hex(hx, pb)) E.profile = decode_profile_v2(pb);
    } else if (cmd == "MODE") {
      unsigned n = 0;
      in >> n;
      urm_set_mode(M, (uint8_t) n);
    } else if (cmd == "BOOT") {
      unsigned load = 0, obl = 0;
      std::string hx;
      in >> load >> hx >> obl;
      RecoveryV2Bytes rb{};
      RecoveryRecordV2 rec = recovery_v2_clear_record(0, 0);
      if (hx != "-" && parse_hex(hx, rb)) rec = decode_recovery_v2(rb);
      urm_boot(M, (uint8_t) load, rec, obl != 0, E);
    } else if (cmd == "TRIG") {
      unsigned f4r = 0, rr = 0;
      in >> f4r >> rr;
      urm_trigger(M, (uint8_t) f4r, (uint8_t) rr, E);
    } else if (cmd == "STEP") {
      const UrmAction act = urm_step(M, E);
      ret = act.kind;
      a = act.reg;
      b = act.value;
    } else if (cmd == "COMMIT") {
      int ok = 0;
      in >> ok;
      urm_on_commit(M, ok != 0, E);
    } else if (cmd == "F4READ") {
      int ok = 0;
      unsigned w[kSlotCount] = {0, 0, 0, 0, 0, 0};
      in >> ok;
      for (uint8_t i = 0; i < kSlotCount; i++) in >> w[i];
      uint16_t words[kSlotCount];
      for (uint8_t i = 0; i < kSlotCount; i++) words[i] = (uint16_t) w[i];
      urm_on_f4_read(M, ok != 0, words, E);
    } else if (cmd == "F4WRITE") {
      int ok = 0;
      in >> ok;
      urm_on_f4_write(M, ok != 0, E);
    } else if (cmd == "READ") {
      int ok = 0;
      UrmLive l;
      in >> ok;
      if (read_live(in, l)) urm_on_read(M, ok != 0, l, E);
      else ret = -1;
    } else if (cmd == "WRITE") {
      int ok = 0;
      in >> ok;
      urm_on_write(M, ok != 0, E);
    } else if (cmd == "TERM") {
      int any = 0;
      in >> any;
      urm_on_terminated(M, any != 0, E);
    } else if (cmd == "OWN") {
      std::string what;
      in >> what;
      if (what == "restore") ret = urm_owner_restore(M, E);
      else if (what == "reactivate") ret = urm_owner_reactivate(M, E);
      else if (what == "accept") ret = urm_owner_accept(M, E);
      else ret = -1;
    } else if (cmd == "DREST") {
      urm_durable_restored(M, E);
    } else if (cmd == "NOTE") {
      urm_note_unexplained(M);
    } else if (cmd == "RESET") {  // a power cycle: every RAM field is lost; the mode is loaded again by a MODE command
      M = UrmMachine{};
    } else if (cmd == "SNAP") {
      // nothing: print the snapshot
    } else {
      std::printf("?\n");
      std::fflush(stdout);
      continue;
    }
    print_snapshot(ret, a, b);
    std::fflush(stdout);
  }
  return 0;
}
