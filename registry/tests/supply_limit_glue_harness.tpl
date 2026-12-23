// Host harness TEMPLATE for the firmware GLUE of the supply limit (supply limit change, 21 Dec 2026): registry/tests/test_supply_limit.py extracts the REAL lambda text of the firmware YAML
// (the number's set_action, the validator at the top of r1_boot, the START latch, the plan ingest line, the boot restore and facts, the 1 s facts and clamp, the sidecar line), pastes it at the
// double-at markers below and compiles the result against the real headers with a mock of the ESPHome surface (id(), millis(), the preferences backend, the entities). Nothing here is the firmware:
// it is the smallest model of what the extracted text touches. One command per line on stdin, one reply line on stdout.
//
//   RESET                      factory state: setting 63 A, integrity value of 63, flash the same, INVALID until BOOT, cap 11000 W, nothing open, arm off, clock 1,000,000 ms
//   BOOT                       the validator block of r1_boot
//   REBOOT                     RAM from the flash image (restore_value), lease engine default latch 11000 W, arm off, then the validator block
//   FLASH <amps> <check>       set the flash image directly (a corrupt or erased flash); REBOOT applies it
//   SYNCFAIL <0|1>             global_preferences->sync() reports failure and flushes nothing
//   CUT <n>                    a power cut after n queued items were flushed (-1 = none)
//   ARM <ms ago>               the write enable switch is on, turned on <ms ago>        ARMOFF
//   CLOCK <ms>                 the millis() value
//   BUSY <name> <0|1>          one of the idle-blocking states (a global named in the extracted idle expression, or obligation_open / urm_latch / planned_owed)
//   GENT <w>                   the Gentle latch (gentle_import_ceiling_w)
//   SET <x>                    the number's set_action with the float x (nan, inf allowed)
//   CORRUPTCAP <w>             a corrupted RAM cap (supply_cap_w = w, also negative): the standing defence of every call site
//   STATE                      a check valid cap arm latch flash_a flash_check number order status (order = the sequence in which the last flush wrote the flash: a = setting, c = integrity value)
//   PLAN <w>                   plan ingest line + plan_check on a plan that is otherwise acceptable -> reason code
//   START <plan_import_w>      the START latch statement -> the latch
//   RESTORE <stored_w> <snap>  boot restore of a latch from a readable ACTIVE Gentle record (stored_w 0 = none) with the lease open when snap=1 -> the latch
//   FACTS_BOOT <open> <latch> <stop_owed>   the boot facts line -> f.ceiling_latched_w
//   FACTS_TICK <gentle_open> <latch>        the 1 s facts line -> f.ceiling_latched_w
//   CLAMP <latch>              the 1 s standing clamp -> the latch
//   SIDECAR <latch>            the sidecar input (ceiling and cap) -> the latched ceiling of r1_lease_want
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <iostream>
#include <sstream>
#include <string>
#include <utility>
#include <vector>

namespace ecco_durable {
enum MarkerState : uint8_t { MARKER_CLEAR = 0, MARKER_SET = 1 };
}
#include "ecco_gentle_charge.h"
#include "ecco_r1_runtime.h"

static uint32_t g_clock_ms = 1000000;
static uint32_t millis() { return g_clock_ms; }

template <typename T>
struct G {
  T v{};
  operator T &() { return v; }
  G &operator=(T n) {
    v = n;
    return *this;
  }
};
struct Sw {
  bool state = false;
  void turn_off() { state = false; }
};
static std::string g_status = "";
static float g_number = -1.0f;
struct PubS {
  void publish_state(const char *s) { g_status = s; }
};
struct PubN {
  void publish_state(float f) { g_number = f; }
};

// ---- the persisted globals and the preferences backend (a queue flushed in order by sync(); a failed sync or a power cut flushes nothing / a prefix) ----
struct FlashImage {
  int a = 63;
  uint32_t check = 63012534u;
};
static FlashImage g_flash;
static std::vector<std::pair<int, long long>> g_queue;
static std::string g_flush_order;
static bool g_sync_fail = false;
static int g_cut_after = -1;
#define id(x) (g_##x)
static G<int> g_supply_limit_a;
static G<uint32_t> g_supply_limit_check;
static G<bool> g_supply_limit_valid;
static G<int> g_supply_cap_w;
static G<uint32_t> g_supply_limit_arm_ms;
static Sw g_supply_limit_arm;
static PubS g_supply_limit_status;
static PubN g_supply_limit_number;
struct Upd {
  int kind;
  void update() { g_queue.push_back({kind, kind == 0 ? (long long) g_supply_limit_a.v : (long long) g_supply_limit_check.v}); }
};
static Upd g_u_a{0}, g_u_check{1};
static Upd *supply_limit_a = &g_u_a;
static Upd *supply_limit_check = &g_u_check;
struct Pref {
  bool sync() {
    if (g_sync_fail) {
      g_queue.clear();
      return false;
    }
    int n = 0;
    for (auto &q : g_queue) {
      if (g_cut_after >= 0 && n >= g_cut_after) {
        g_queue.clear();
        return false;  // the power went: the rest never reaches the flash (the reply is never seen by the firmware)
      }
      if (q.first == 0) g_flash.a = (int) q.second;
      else g_flash.check = (uint32_t) q.second;
      g_flush_order += q.first == 0 ? 'a' : 'c';
      n++;
    }
    g_queue.clear();
    return true;
  }
};
static Pref g_pref;
static Pref *global_preferences = &g_pref;

// ---- the Gentle, Free Power, Dump and register 244 state the extracted idle expression reads ----
static G<uint32_t> g_gentle_import_ceiling_w;
static G<uint32_t> g_gentle_plan_import_w;
static G<uint16_t> g_gentle_orig_a;
static G<bool> g_gentle_active_persisted, g_gentle_snapshot_valid, g_gentle_operation_in_progress, g_gentle_recovery_metadata_corrupt, g_gentle_restore_requested, g_gentle_operator_needed;
static G<uint8_t> g_gentle_marker_state, g_gentle_stop_rec_state;
static G<bool> g_free_power_active_persisted, g_free_power_snapshot_valid, g_free_power_operation_in_progress, g_free_power_recovery_metadata_corrupt, g_free_power_restore_requested,
    g_free_power_recovery_force_in_progress, g_free_power_recovery_accept_in_progress;
static G<bool> g_dump_active_persisted, g_dump_snapshot_valid, g_dump_operation_in_progress, g_dump_recovery_metadata_corrupt;
static G<bool> g_reg244_snapshot_valid, g_reg244_apply_in_progress, g_reg244_recovery_metadata_corrupt, g_correction_in_progress;

#define BUSY_BOOLS(X)                                                                                                                                                                      \
  X(gentle_active_persisted) X(gentle_snapshot_valid) X(gentle_operation_in_progress) X(gentle_recovery_metadata_corrupt) X(gentle_restore_requested) X(gentle_operator_needed)         \
  X(free_power_active_persisted) X(free_power_snapshot_valid) X(free_power_operation_in_progress) X(free_power_recovery_metadata_corrupt) X(free_power_restore_requested)             \
  X(free_power_recovery_force_in_progress) X(free_power_recovery_accept_in_progress) X(dump_active_persisted) X(dump_snapshot_valid) X(dump_operation_in_progress)                    \
  X(dump_recovery_metadata_corrupt) X(reg244_snapshot_valid) X(reg244_apply_in_progress) X(reg244_recovery_metadata_corrupt) X(correction_in_progress)

static void clear_busy() {
#define X(n) g_##n = false;
  BUSY_BOOLS(X)
#undef X
  g_gentle_marker_state = (uint8_t) ecco_durable::MARKER_CLEAR;
  g_gentle_stop_rec_state = (uint8_t) ecco_gentle::STR_NONE;
  ecco_r1::r1_facts().obligation_open = false;
  ecco_r1::r1_rt().urm.f4.latch_ram = false;
  ecco_r1::r1_rt().planned.state = ecco_r1::PSS_CLEAR;
}

static bool set_busy(const std::string &name, bool on) {
#define X(n) \
  if (name == #n) { g_##n = on; return true; }
  BUSY_BOOLS(X)
#undef X
  if (name == "gentle_marker_state") { g_gentle_marker_state = on ? (uint8_t) ecco_durable::MARKER_SET : (uint8_t) ecco_durable::MARKER_CLEAR; return true; }
  if (name == "gentle_stop_rec_state") { g_gentle_stop_rec_state = on ? (uint8_t) 1 : (uint8_t) ecco_gentle::STR_NONE; return true; }
  if (name == "obligation_open") { ecco_r1::r1_facts().obligation_open = on; return true; }
  if (name == "urm_latch") { ecco_r1::r1_rt().urm.f4.latch_ram = on; return true; }
  if (name == "planned_owed") { ecco_r1::r1_rt().planned.state = on ? ecco_r1::PSS_OWED : ecco_r1::PSS_CLEAR; return true; }
  return false;
}

// ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
// THE EXTRACTED FIRMWARE TEXT (verbatim from the YAML, with the substitutions applied)
// ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
static void fw_set_action(float x) {
@@SET_ACTION@@
}

static void fw_boot_validator() {
@@BOOT_VALIDATOR@@
}

static uint32_t fw_plan_cap_check(uint32_t import_ceiling_w) {
  ecco_gentle::PlanIn p;
  p.target_soc = 100;
  p.window_end_epoch = 1000000u + 9000u;
  p.aim_epoch = 1000000u + 5400u;
  p.request_a = 150;
  p.seq = 5;
  p.time_trusted = true;
  p.now_epoch = 1000000u;
  p.last_seq = 4;
  p.import_ceiling_w = import_ceiling_w;
@@PLAN_CAP@@
  return ecco_gentle::plan_check(p);
}

static uint32_t fw_start_latch() {
@@START_LATCH@@
  return id(gentle_import_ceiling_w);
}

static uint32_t fw_boot_restore(uint32_t stored_w, bool snapshot_valid) {
  ecco_r1::LeaseRecordV2 r;
  r.state = ecco_r1::LV2_ACTIVE;
  r.kind = ecco_r1::LVK_GENTLE;
  r.original_a = 185;
  r.staged_floor_a = 120;
  r.staged_max_a = 185;
  r.latched_ceiling_w = stored_w;
  r.bound_s = 21600;
  r.end_epoch = 1797010800u;
  r.start_epoch = 1797000000u;
  r = ecco_r1::seal_lease(r);
  const ecco_r1::LeaseBytes lb = ecco_r1::encode_lease(r);
  ecco_r1::r1_lease_set_loaded(ecco_r1::r1_lease_cache(), (uint8_t) ecco_r1::RL_OK, lb);
  const uint8_t lease_load = (uint8_t) ecco_r1::RL_OK;
  id(gentle_snapshot_valid) = snapshot_valid;
  id(gentle_recovery_metadata_corrupt) = false;
  id(gentle_orig_a) = 185;
  id(gentle_import_ceiling_w) = (uint32_t) ecco_gentle::kImportCeilingDefaultW;  // the lease engine's own boot (legacy line) before the R1 restore
  {
@@BOOT_RESTORE@@
  }
  return id(gentle_import_ceiling_w);
}

static int32_t fw_boot_facts(bool open, uint32_t latch, bool r1_stop_owed) {
  ecco_r1::R1Facts f;
  id(gentle_snapshot_valid) = open;
  id(gentle_active_persisted) = false;
  id(gentle_import_ceiling_w) = latch;
@@BOOT_FACTS@@
  return f.ceiling_latched_w;
}

static int32_t fw_tick_facts(bool gentle_open, uint32_t latch) {
  ecco_r1::R1Facts f;
  id(gentle_import_ceiling_w) = latch;
@@TICK_FACTS@@
  return f.ceiling_latched_w;
}

static uint32_t fw_clamp(uint32_t latch) {
  id(gentle_import_ceiling_w) = latch;
@@CLAMP@@
  return id(gentle_import_ceiling_w);
}

static uint32_t fw_sidecar(uint32_t latch) {
  ecco_r1::R1LeaseIn in;
  in.open = true;
  in.original_a = 185;
  in.floor_a = 120;
  in.max_a = 185;
  in.bound_s = 21600;
  in.end_epoch = 1797010800u;
  in.start_epoch = 1797000000u;
  id(gentle_import_ceiling_w) = latch;
  in.ceiling_w = id(gentle_import_ceiling_w);
@@SIDECAR@@
  return ecco_r1::r1_lease_want(in).latched_ceiling_w;
}

static void reset() {
  g_flash = FlashImage{};
  g_queue.clear();
  g_flush_order.clear();
  g_sync_fail = false;
  g_cut_after = -1;
  g_clock_ms = 1000000;
  g_status = "";
  g_number = -1.0f;
  id(supply_limit_a) = 63;
  id(supply_limit_check) = ecco_r1::supply_limit_check(63);
  id(supply_limit_valid) = false;
  id(supply_cap_w) = 11000;
  id(supply_limit_arm_ms) = 0;
  g_supply_limit_arm.state = false;
  id(gentle_import_ceiling_w) = (uint32_t) ecco_gentle::kImportCeilingDefaultW;
  clear_busy();
}

static void reboot() {
  id(supply_limit_a) = g_flash.a;
  id(supply_limit_check) = g_flash.check;
  id(supply_limit_valid) = false;
  id(supply_cap_w) = 11000;
  g_supply_limit_arm.state = false;
  id(gentle_import_ceiling_w) = (uint32_t) ecco_gentle::kImportCeilingDefaultW;
  g_queue.clear();
  g_status = "";
  fw_boot_validator();
}

int main() {
  std::string line;
  while (std::getline(std::cin, line)) {
    std::istringstream in(line);
    std::string cmd;
    if (!(in >> cmd)) continue;
    if (cmd == "RESET") {
      reset();
      std::printf("ok\n");
    } else if (cmd == "BOOT") {
      fw_boot_validator();
      std::printf("ok\n");
    } else if (cmd == "REBOOT") {
      reboot();
      std::printf("ok\n");
    } else if (cmd == "FLASH") {
      long long a = 0, c = 0;
      in >> a >> c;
      g_flash.a = (int) a;
      g_flash.check = (uint32_t) c;
      std::printf("ok\n");
    } else if (cmd == "SYNCFAIL") {
      int v = 0;
      in >> v;
      g_sync_fail = v != 0;
      std::printf("ok\n");
    } else if (cmd == "CUT") {
      in >> g_cut_after;
      std::printf("ok\n");
    } else if (cmd == "ARM") {
      long long ago = 0;
      in >> ago;
      g_supply_limit_arm.state = true;
      id(supply_limit_arm_ms) = (uint32_t) (g_clock_ms - (uint32_t) ago);
      std::printf("ok\n");
    } else if (cmd == "ARMOFF") {
      g_supply_limit_arm.state = false;
      std::printf("ok\n");
    } else if (cmd == "CLOCK") {
      long long ms = 0;
      in >> ms;
      g_clock_ms = (uint32_t) ms;
      std::printf("ok\n");
    } else if (cmd == "BUSY") {
      std::string name;
      int v = 0;
      in >> name >> v;
      std::printf(set_busy(name, v != 0) ? "ok\n" : "unknown\n");
    } else if (cmd == "GENT") {
      long long w = 0;
      in >> w;
      id(gentle_import_ceiling_w) = (uint32_t) w;
      std::printf("ok\n");
    } else if (cmd == "SET") {
      std::string tok;
      in >> tok;
      float x = 0.0f;
      if (tok == "nan") x = std::nanf("");
      else if (tok == "inf") x = INFINITY;
      else if (tok == "-inf") x = -INFINITY;
      else x = (float) std::atof(tok.c_str());
      g_status = "";
      g_number = -1.0f;
      g_flush_order.clear();
      fw_set_action(x);
      std::printf("ok\n");
    } else if (cmd == "STATE") {
      std::printf("a=%d check=%u valid=%d cap=%d arm=%d latch=%u flash_a=%d flash_check=%u number=%g order=%s status=%s\n", (int) id(supply_limit_a), (unsigned) (uint32_t) id(supply_limit_check),
                  (int) (bool) id(supply_limit_valid), (int) id(supply_cap_w), g_supply_limit_arm.state ? 1 : 0, (unsigned) (uint32_t) id(gentle_import_ceiling_w), g_flash.a,
                  (unsigned) g_flash.check, (double) g_number, g_flush_order.empty() ? "-" : g_flush_order.c_str(), g_status.c_str());
    } else if (cmd == "CORRUPTCAP") {
      long long w = 0;
      in >> w;
      id(supply_cap_w) = (int) w;
      std::printf("ok\n");
    } else if (cmd == "PLAN") {
      long long w = 0;
      in >> w;
      std::printf("%u\n", (unsigned) fw_plan_cap_check((uint32_t) w));
    } else if (cmd == "START") {
      long long w = 0;
      in >> w;
      id(gentle_plan_import_w) = (uint32_t) w;
      std::printf("%u\n", (unsigned) fw_start_latch());
    } else if (cmd == "RESTORE") {
      long long stored = 0;
      int snap = 0;
      in >> stored >> snap;
      std::printf("%u\n", (unsigned) fw_boot_restore((uint32_t) stored, snap != 0));
    } else if (cmd == "FACTS_BOOT") {
      int open = 0, owed = 0;
      long long latch = 0;
      in >> open >> latch >> owed;
      std::printf("%d\n", (int) fw_boot_facts(open != 0, (uint32_t) latch, owed != 0));
    } else if (cmd == "FACTS_TICK") {
      int open = 0;
      long long latch = 0;
      in >> open >> latch;
      std::printf("%d\n", (int) fw_tick_facts(open != 0, (uint32_t) latch));
    } else if (cmd == "CLAMP") {
      long long latch = 0;
      in >> latch;
      std::printf("%u\n", (unsigned) fw_clamp((uint32_t) latch));
    } else if (cmd == "SIDECAR") {
      long long latch = 0;
      in >> latch;
      std::printf("%u\n", (unsigned) fw_sidecar((uint32_t) latch));
    } else {
      std::printf("?\n");
    }
    std::fflush(stdout);
  }
  return 0;
}
