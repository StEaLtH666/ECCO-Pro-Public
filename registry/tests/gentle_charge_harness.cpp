// Host harness for firmware/include/ecco_gentle_charge.h (Gentle Smart Charging, step S1).
//
// Reads one vector per line on stdin ("<function> <integers...>") and prints one result line per vector
// ("<function> <integers or text>"). registry/tests/test_gentle_charge_core.py builds it with the real header
// (or a mutated copy) and requires every printed line to equal the Python model's line for the same vector
// (registry/gentle_charge_model.py via registry/tests/_gentle_charge_vectors.py).
//
// The harness only calls the header's pure functions. Struct fields are read in declaration order, one per
// line, so the test can pin the order against the header and the model. Host only: never part of a firmware build.

#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

#include "ecco_gentle_charge.h"

using namespace ecco_gentle;

namespace {

struct Args {
  std::vector<long long> a;
  size_t i = 0;
  bool bad = false;
  long long next() {
    if (i >= a.size()) {
      bad = true;
      return 0;
    }
    return a[i++];
  }
  uint8_t U8() { return (uint8_t) next(); }
  uint16_t U16() { return (uint16_t) next(); }
  uint32_t U32() { return (uint32_t) next(); }
  int32_t I32() { return (int32_t) next(); }
  bool B() { return next() != 0; }
};

Evidence read_evidence(Args &x) {
  Evidence e{};
  e.o = x.U16();
  e.v = x.U16();
  e.p = x.U16();
  e.q = x.U16();
  return e;
}

GentleChargeData read_record(Args &x) {
  GentleChargeData d{};
  d.end_epoch = x.U32();
  d.active_persisted = x.U8();
  d.restore_requested = x.U8();
  d.reg230_original = x.U16();
  d.reg230_intended = x.U16();
  d.reg230_pending = x.U16();
  d.reg230_readback = x.U16();
  d.changes = x.U8();
  d.last_reason = x.U8();
  return d;
}

void print_record(const GentleChargeData &d) {
  std::printf(" %u %u %u %u %u %u %u %u %u", (unsigned) d.end_epoch, (unsigned) d.active_persisted,
              (unsigned) d.restore_requested, (unsigned) d.reg230_original, (unsigned) d.reg230_intended,
              (unsigned) d.reg230_pending, (unsigned) d.reg230_readback, (unsigned) d.changes, (unsigned) d.last_reason);
}

StartIn read_start(Args &x) {
  StartIn s{};
  s.armed = x.B();
  s.other_lease_or_owed = x.B();
  s.gentle_restore_owed = x.B();
  s.time_trusted = x.B();
  s.telemetry_fresh = x.B();
  s.grid_connected = x.B();
  s.inverter_fault = x.B();
  s.reg210_fresh = x.B();
  s.reg230_fresh = x.B();
  s.reg230_a = x.U16();
  s.plan_valid = x.B();
  return s;
}

PlanIn read_plan(Args &x) {
  PlanIn p{};
  p.target_soc = x.U8();
  p.aim_epoch = x.U32();
  p.window_end_epoch = x.U32();
  p.ceiling_a = x.U16();
  p.floor_a = x.U16();
  p.request_a = x.U16();
  p.seq = x.U32();
  p.import_ceiling_w = x.U32();
  p.time_trusted = x.B();
  p.now_epoch = x.U32();
  p.last_seq = x.U32();
  p.latched_window_end = x.U32();
  p.supply_cap_w = x.U32();
  return p;
}

RequestIn read_request(Args &x) {
  RequestIn r{};
  r.lease_state = x.U8();
  r.src = x.U8();
  r.request_a = x.U16();
  r.orig_a = x.U16();
  r.v_a = x.U16();
  r.max_a = x.U16();
  r.floor_a = x.U16();
  r.plan_ceiling_a = x.U16();
  r.plan_floor_a = x.U16();
  r.reg210_fresh = x.B();
  r.reg210_a = x.U16();
  r.time_trusted = x.B();
  r.soc_fresh = x.B();
  r.bus_ok = x.B();
  r.plan_age_s = x.U32();
  r.plan_seq = x.U32();
  r.last_eval_seq = x.U32();
  r.since_last_write_s = x.U32();
  r.ordinary_writes = x.U8();
  r.forced_writes = x.U8();
  r.now_epoch = x.U32();
  r.aim_epoch = x.U32();
  r.soc = x.U8();
  r.target_soc = x.U8();
  return r;
}

GateIn read_gate(Args &x) {
  GateIn g{};
  g.owner = x.B();
  g.charging_over = x.B();
  g.time_trusted = x.B();
  g.now_epoch = x.U32();
  g.end_epoch = x.U32();
  g.lease_age_s = x.U32();
  g.ct_ok = x.B();
  g.grid_mean_w = x.I32();
  g.grid_latest_w = x.I32();
  g.ceiling_w = x.U32();
  g.orig_a = x.U16();
  g.in_force_a = x.U16();
  g.bound_s = x.U32();
  return g;
}

TickIn read_tick(Args &x) {
  TickIn t{};
  t.state = x.U8();
  t.owner_end = x.B();
  t.reboot_open = x.B();
  t.time_trusted = x.B();
  t.now_epoch = x.U32();
  t.end_epoch = x.U32();
  t.lease_age_s = x.U32();
  t.plan_age_s = x.U32();
  t.telemetry_ok = x.B();
  t.soc_jump = x.B();
  t.target_reached = x.B();
  t.charging_over = x.B();
  t.verify_failed = x.B();
  t.ct_ok = x.B();
  t.grid_mean_w = x.I32();
  t.grid_latest_w = x.I32();
  t.ceiling_w = x.U32();
  t.orig_a = x.U16();
  t.in_force_a = x.U16();
  t.bound_s = x.U32();
  return t;
}

BootIn read_boot(Args &x) {
  BootIn b{};
  b.marker_load = x.U8();
  b.marker_magic = x.U32();
  b.marker_state = x.U8();
  b.data_load = x.U8();
  b.data_status = x.U8();
  b.retry_operator_needed = x.B();
  return b;
}

SlotTable read_slot_table(Args &x) {
  SlotTable t{};
  t.t1 = x.U16();
  t.t2 = x.U16();
  t.t3 = x.U16();
  t.t4 = x.U16();
  t.t5 = x.U16();
  t.t6 = x.U16();
  t.s1 = x.U16();
  t.s2 = x.U16();
  t.s3 = x.U16();
  t.s4 = x.U16();
  t.s5 = x.U16();
  t.s6 = x.U16();
  return t;
}

GentleStopData read_stop_record(Args &x) {
  GentleStopData d{};
  d.state = x.U8();
  d.slot = x.U8();
  d.prior = x.U16();
  d.ours = x.U16();
  d.seq = x.U8();
  d.crc = x.U8();
  return d;
}

StopIn read_stop_in(Args &x) {
  StopIn s{};
  s.state = x.U8();
  s.lease_state = x.U8();
  s.ending = x.B();
  s.bus_ok = x.B();
  s.ct_ok = x.B();
  s.time_trusted = x.B();
  s.bp_fresh = x.B();
  s.breach = x.B();
  s.forced_writes = x.U8();
  s.cycles = x.U8();
  s.breach_ticks = x.U8();
  s.ok_ticks = x.U8();
  s.age_s = x.U32();
  s.charge_w = x.I32();
  s.import_w = x.I32();
  s.pre_import_w = x.I32();
  s.pre_a = x.U16();
  s.in_force_a = x.U16();
  s.ceiling_w = x.U32();
  return s;
}

bool is(const std::string &name, const char *want) { return name == want; }

// Returns false when the line is not understood or has the wrong number of integers.
bool run_line(const std::string &name, Args &x) {
  if (is(name, "fresh")) {
    uint32_t now = x.U32(), last = x.U32(), mx = x.U32();
    std::printf("fresh %d", fresh(now, last, mx) ? 1 : 0);
  } else if (is(name, "floor5")) {
    std::printf("floor5 %u", (unsigned) floor5(x.U16()));
  } else if (is(name, "eff_floor")) {
    uint16_t s = x.U16(), p = x.U16();
    std::printf("eff_floor %u", (unsigned) effective_floor(s, p));
  } else if (is(name, "prot_floor")) {
    std::printf("prot_floor %u", (unsigned) protective_floor(x.U16()));
  } else if (is(name, "eff_ceiling")) {
    uint16_t m = x.U16(), o = x.U16(), r = x.U16(), p = x.U16();
    std::printf("eff_ceiling %u", (unsigned) effective_ceiling(m, o, r, p));
  } else if (is(name, "soc_jump")) {
    uint8_t p = x.U8(), n = x.U8();
    std::printf("soc_jump %d", soc_jump(p, n) ? 1 : 0);
  } else if (is(name, "latch")) {
    std::printf("latch %u", (unsigned) import_ceiling_latch(x.U32()));
  } else if (is(name, "charger")) {
    std::printf("charger %d", (int) charger_ac_w(x.U16()));
  } else if (is(name, "transition")) {
    uint8_t s = x.U8(), e = x.U8();
    std::printf("transition %u", (unsigned) transition(s, e));
  } else if (is(name, "status")) {
    std::printf("status %s", status_prefix(x.U8()));
  } else if (is(name, "reason_name")) {
    std::printf("reason_name %s", reason_name(x.U8()));
  } else if (is(name, "ev")) {
    uint8_t op = x.U8();
    Evidence e = read_evidence(x);
    uint16_t arg = x.U16();
    Evidence r = e;
    if (op == 0) r = ev_start(e.o);
    else if (op == 1) r = ev_before_write(e, arg);
    else if (op == 2) r = ev_after_verify(e);
    else if (op == 3) r = ev_readback(e, arg);
    std::printf("ev %u %u %u %u", (unsigned) r.o, (unsigned) r.v, (unsigned) r.p, (unsigned) r.q);
  } else if (is(name, "make_record")) {
    uint32_t end = x.U32();
    bool active = x.B(), rr = x.B();
    Evidence e = read_evidence(x);
    uint8_t ch = x.U8(), lr = x.U8();
    GentleChargeData d = make_record(end, active, rr, e, ch, lr);
    std::printf("make_record");
    print_record(d);
    Evidence back = evidence_of(d);
    std::printf(" %u %u %u %u", (unsigned) back.o, (unsigned) back.v, (unsigned) back.p, (unsigned) back.q);
  } else if (is(name, "validate")) {
    std::printf("validate %u", (unsigned) validate(read_record(x)));
  } else if (is(name, "encode")) {
    GentleChargeData d = read_record(x);
    uint8_t b[kRecordSize];
    encode(d, b);
    std::printf("encode");
    for (size_t k = 0; k < kRecordSize; k++) std::printf(" %u", (unsigned) b[k]);
    // the explicit byte image must equal the in-memory struct on this (little-endian) host
    uint8_t viaStruct[kRecordSize];
    std::memcpy(viaStruct, &d, sizeof(d));
    std::printf(" %d", std::memcmp(viaStruct, b, kRecordSize) == 0 ? 1 : 0);
  } else if (is(name, "decode")) {
    long long n = x.next();
    uint8_t b[64] = {0};
    for (long long k = 0; k < n && k < 64; k++) b[k] = x.U8();
    GentleChargeData d{};
    uint8_t st = decode(b, (size_t) n, d);
    std::printf("decode %u", (unsigned) st);
    print_record(d);
  } else if (is(name, "marker")) {
    uint32_t m = x.U32();
    uint8_t s = x.U8();
    std::printf("marker %u", (unsigned) decode_marker(m, s));
  } else if (is(name, "boot")) {
    std::printf("boot %u", (unsigned) boot_decide(read_boot(x)));
  } else if (is(name, "classify")) {
    bool ok = x.B();
    uint16_t live = x.U16();
    Evidence e = read_evidence(x);
    uint8_t c = classify_restore(ok, live, e);
    std::printf("classify %u %u", (unsigned) c, (unsigned) restore_route(c));
  } else if (is(name, "start")) {
    std::printf("start %u", (unsigned) start_check(read_start(x)));
  } else if (is(name, "plan")) {
    std::printf("plan %u", (unsigned) plan_check(read_plan(x)));
  } else if (is(name, "plan_lost")) {
    std::printf("plan_lost %d", plan_lost(x.U32()) ? 1 : 0);
  } else if (is(name, "request")) {
    RequestOut o = check_request(read_request(x));
    std::printf("request %u %d", (unsigned) o.reason, o.forced ? 1 : 0);
  } else if (is(name, "write_op")) {
    uint16_t v = x.U16(), o = x.U16();
    WriteOp w = write_op(v, o);
    std::printf("write_op %d %u %u %u", w.valid ? 1 : 0, (unsigned) w.address, (unsigned) w.count, (unsigned) w.value);
  } else if (is(name, "prewrite")) {
    bool ok = x.B();
    uint16_t live = x.U16(), v = x.U16(), p = x.U16();
    std::printf("prewrite %u", (unsigned) prewrite_check(ok, live, v, p));
  } else if (is(name, "verify")) {
    bool ok = x.B();
    uint16_t rb = x.U16(), p = x.U16();
    std::printf("verify %u", (unsigned) verify_check(ok, rb, p));
  } else if (is(name, "restore_verify")) {
    bool ok = x.B();
    uint16_t rb = x.U16(), o = x.U16();
    uint8_t prior = x.U8();
    std::printf("restore_verify %u", (unsigned) restore_verify(ok, rb, o, prior));
  } else if (is(name, "ct_plausible")) {
    bool ok = x.B();
    int32_t m = x.I32();
    std::printf("ct_plausible %d", ct_plausible(ok, m) ? 1 : 0);
  } else if (is(name, "import_protect")) {
    bool ok = x.B();
    int32_t m = x.I32(), la = x.I32();
    uint32_t c = x.U32();
    uint16_t v = x.U16(), f = x.U16();
    uint8_t fw = x.U8();
    uint32_t since = x.U32();
    int32_t drop = x.I32();
    ImportStep s = import_protect(ok, m, la, c, v, f, fw, since, drop);
    std::printf("import_protect %u %u", (unsigned) s.request_a, (unsigned) s.reason);
  } else if (is(name, "import_latest")) {
    int32_t ct = x.I32();
    bool ok = x.B();
    int32_t ca = x.I32();
    std::printf("import_latest %d", (int) import_latest_w(ct, ok, ca));
  } else if (is(name, "drop")) {
    uint16_t a = x.U16(), b = x.U16();
    std::printf("drop %d", (int) expected_drop_w(a, b));
  } else if (is(name, "decrease")) {
    int32_t ex = x.I32();
    uint16_t v = x.U16(), f = x.U16();
    std::printf("decrease %u", (unsigned) decrease_target(ex, v, f));
  } else if (is(name, "import_ok")) {
    bool ok = x.B();
    int32_t m = x.I32();
    uint32_t c = x.U32();
    uint16_t o = x.U16(), f = x.U16();
    std::printf("import_ok %d", restore_import_ok(ok, m, c, o, f) ? 1 : 0);
  } else if (is(name, "bound")) {
    bool t = x.B();
    uint32_t now = x.U32(), end = x.U32(), age = x.U32(), bound = x.U32();
    std::printf("bound %d", bound_reached(t, now, end, age, bound) ? 1 : 0);
  } else if (is(name, "slot_end")) {
    bool t = x.B();
    uint32_t now = x.U32(), end = x.U32(), age = x.U32(), bound = x.U32();
    std::printf("slot_end %d", slot_end_reached(t, now, end, age, bound) ? 1 : 0);
  } else if (is(name, "lease_bound")) {
    uint32_t start = x.U32(), end = x.U32();
    std::printf("lease_bound %u", (unsigned) lease_bound_s(start, end));
  } else if (is(name, "gate")) {
    GateOut o = restore_gate(read_gate(x));
    std::printf("gate %u %u", (unsigned) o.action, (unsigned) o.reason);
  } else if (is(name, "end_trigger")) {
    std::printf("end_trigger %u", (unsigned) end_trigger(read_tick(x)));
  } else if (is(name, "tick")) {
    TickOut o = tick_decide(read_tick(x));
    std::printf("tick %u %u %u %u", (unsigned) o.next_state, (unsigned) o.action, (unsigned) o.cause, (unsigned) o.gate_reason);
  } else if (is(name, "charging_over")) {
    bool seen = x.B();
    uint8_t low = x.U8();
    bool fr = x.B();
    uint16_t a = x.U16();
    uint8_t st = x.U8();
    std::printf("charging_over %d", charging_over_now(seen, low, fr, a, st) ? 1 : 0);
  } else if (is(name, "restore_in_force")) {
    uint16_t a = x.U16();
    uint8_t st = x.U8();
    uint32_t since = x.U32();
    std::printf("restore_in_force %u", (unsigned) restore_in_force_a(a, st, since));
  } else if (is(name, "stop_masks")) {
    std::printf("stop_masks %d", stop_masks_charge(x.U8()) ? 1 : 0);
  } else if (is(name, "stop_alert")) {
    uint8_t rec = x.U8();
    bool un = x.B(), lk = x.B();
    std::printf("stop_alert %u", (unsigned) stop_owner_alert(rec, un, lk));
  } else if (is(name, "stop_live")) {
    bool ap = x.B(), sv = x.B(), mk = x.B(), cr = x.B(), op = x.B(), rr = x.B(), ho = x.B();
    std::printf("stop_live %d", stop_lease_live(ap, sv, mk, cr, op, rr, ho) ? 1 : 0);
  } else if (is(name, "stop_text")) {
    std::printf("stop_text %s", stop_state_text(x.U8()));
  } else if (is(name, "hhmm")) {
    uint16_t t = x.U16();
    std::printf("hhmm %d %d", hhmm_ok(t) ? 1 : 0, (int) hhmm_minutes(t));
  } else if (is(name, "slot_contains")) {
    uint16_t s = x.U16(), e = x.U16(), n = x.U16();
    std::printf("slot_contains %d", slot_contains(s, e, n) ? 1 : 0);
  } else if (is(name, "pick_slot")) {
    bool ok = x.B(), tr = x.B();
    uint16_t now = x.U16();
    SlotTable tb = read_slot_table(x);
    SlotPick p = pick_running_slot(ok, tr, now, tb);
    std::printf("pick_slot %u %u", (unsigned) p.status, (unsigned) p.slot);
  } else if (is(name, "stop_write_op")) {
    uint8_t slot = x.U8();
    uint16_t v = x.U16(), live = x.U16();
    StopWriteOp w = stop_write_op(slot, v, live);
    std::printf("stop_write_op %d %u %u", w.valid ? 1 : 0, (unsigned) w.slot, (unsigned) w.value);
  } else if (is(name, "stop_make")) {
    uint8_t st = x.U8(), slot = x.U8(), seq = x.U8();
    GentleStopData d = make_stop_record(st, slot, seq);
    std::printf("stop_make %u %u %u %u %u %u %d", (unsigned) d.state, (unsigned) d.slot, (unsigned) d.prior, (unsigned) d.ours,
                (unsigned) d.seq, (unsigned) d.crc, stop_record_ok(d) ? 1 : 0);
  } else if (is(name, "stop_ok")) {
    GentleStopData d = read_stop_record(x);
    std::printf("stop_ok %d %u", stop_record_ok(d) ? 1 : 0, (unsigned) stop_crc(d));
  } else if (is(name, "stop_boot")) {
    uint8_t rs = x.U8();
    bool ok = x.B();
    uint16_t live = x.U16(), prior = x.U16(), ours = x.U16();
    std::printf("stop_boot %u", (unsigned) stop_boot_route(rs, ok, live, prior, ours));
  } else if (is(name, "stop_drop")) {
    std::printf("stop_drop %d", (int) stop_drop_needed_w(x.U16()));
  } else if (is(name, "stop_decide")) {
    StopOut o = stop_decide(read_stop_in(x));
    std::printf("stop_decide %u %u %u %u %u", (unsigned) o.action, (unsigned) o.next_state, (unsigned) o.breach_ticks, (unsigned) o.ok_ticks, (unsigned) o.reason);
  } else {
    return false;
  }
  return !x.bad && x.i == x.a.size();
}

}  // namespace

int main() {
  std::string line;
  char buf[4096];
  int errors = 0;
  while (std::fgets(buf, sizeof(buf), stdin) != nullptr) {
    line.assign(buf);
    while (!line.empty() && (line.back() == '\n' || line.back() == '\r')) line.pop_back();
    if (line.empty()) continue;
    Args x;
    size_t pos = 0;
    while (pos < line.size() && line[pos] != ' ') pos++;
    std::string name = line.substr(0, pos);
    while (pos < line.size()) {
      while (pos < line.size() && line[pos] == ' ') pos++;
      if (pos >= line.size()) break;
      char *end = nullptr;
      long long v = std::strtoll(line.c_str() + pos, &end, 10);
      if (end == line.c_str() + pos) {
        x.bad = true;
        break;
      }
      x.a.push_back(v);
      pos = (size_t) (end - line.c_str());
    }
    if (!run_line(name, x)) {
      std::printf("ERR %s\n", line.c_str());
      errors++;
    } else {
      std::printf("\n");
    }
  }
  return errors == 0 ? 0 : 1;
}
