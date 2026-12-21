"""Shared vectors for the Gentle charge core (firmware/include/ecco_gentle_charge.h and registry/gentle_charge_model.py).

One vector = one line "<function> <integers...>" (the host harness reads exactly this) and one expected result line.

  * GOLDEN: hand-computed expected results, written out literally from the design (NOT computed by the model). The model
    must meet every one (test [4]) and so must the C++ header (it is replayed against these literals).
  * GENERATED: boundary sweeps (every input field of every struct varied one at a time around a known-good base),
    exhaustive grids of the small enumerations, and seeded random cases. The expected line comes from the model.
  * trajectories: closed-loop tick sequences driven by the model (see test_gentle_charge_core.py).

The generator uses its own 64-bit LCG (no `random` module), so the vector set is identical on every Python version and
its digest is pinned in the test.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import gentle_charge_model as M  # noqa: E402

NEVER = 0xFFFFFFFF
NOW = 1000000
MAGIC = 0x45434356  # 'ECCV' (written out here, independent of the model's constant)

# Field type codes, in struct declaration order: b = bool, 8 = u8, h = u16, w = u32, i = i32.
LAYOUT = {
    "StartIn": (M.StartIn, "bbbbbbbbbhb"),
    "PlanIn": (M.PlanIn, "8wwhhhwwbwwww"),
    "RequestIn": (M.RequestIn, "88hhhhhhhbhbbbwwww88ww88"),
    "GateIn": (M.GateIn, "bbbwwwbiiwhhw"),
    "TickIn": (M.TickIn, "8bbbwwwwbbbbbbiiwhhw"),
    "BootIn": (M.BootIn, "8w888b"),
    "Record": (M.GentleChargeData, "w88hhhh88"),
    "SlotTable": (M.SlotTable, "hhhhhhhhhhhh"),
    "StopIn": (M.StopIn, "88bbbbbb8888wiiihhw"),
    "StopRec": (M.GentleStopData, "88hh88"),
}


def _conv(code, t):
    if code == "b":
        return t != 0
    if code == "8":
        return t & 0xFF
    if code == "h":
        return t & 0xFFFF
    if code == "w":
        return t & 0xFFFFFFFF
    t &= 0xFFFFFFFF
    return t - (1 << 32) if t >= (1 << 31) else t


def build(kind, toks):
    cls, code = LAYOUT[kind]
    if len(toks) != len(code):
        raise ValueError(f"{kind} takes {len(code)} integers, got {len(toks)}")
    return cls(*[_conv(c, t) for c, t in zip(code, toks)])


def tokens(obj, kind=None):
    """The integer tokens of a struct, in declaration order (bools as 0/1)."""
    out = []
    for f in obj.__dataclass_fields__:
        v = getattr(obj, f)
        out.append(int(v))
    return out


def with_(obj, **kw):
    """A copy of a dataclass with fields replaced; every key must exist."""
    new = type(obj)(**{f: getattr(obj, f) for f in obj.__dataclass_fields__})
    for k, v in kw.items():
        if k not in obj.__dataclass_fields__:
            raise KeyError(k)
        setattr(new, k, v)
    return new


def _b(x):
    return "1" if x else "0"


def _ev(t):
    return M.Evidence(*[v & 0xFFFF for v in t[:4]])


# ------------------------------------------------------------------------------------------------------------------
# Model line evaluation (the same semantics as the harness: ints are truncated to the field's width)
# ------------------------------------------------------------------------------------------------------------------
def _ints(toks, codes):
    if len(toks) != len(codes):
        raise ValueError(f"{len(codes)} integers expected, got {len(toks)}")
    return [_conv(c, t) for c, t in zip(codes, toks)]


def model_result(name, t):
    """The result line for vector (name, integers t), computed by the Python model."""
    if name == "fresh":
        n, la, mx = _ints(t, "www")
        return f"fresh {_b(M.fresh(n, la, mx))}"
    if name == "floor5":
        (a,) = _ints(t, "h")
        return f"floor5 {M.floor5(a)}"
    if name == "eff_floor":
        s, p = _ints(t, "hh")
        return f"eff_floor {M.effective_floor(s, p)}"
    if name == "prot_floor":
        (s,) = _ints(t, "h")
        return f"prot_floor {M.protective_floor(s)}"
    if name == "eff_ceiling":
        m, o, r, p = _ints(t, "hhhh")
        return f"eff_ceiling {M.effective_ceiling(m, o, r, p)}"
    if name == "soc_jump":
        p, n = _ints(t, "88")
        return f"soc_jump {_b(M.soc_jump(p, n))}"
    if name == "latch":
        (w,) = _ints(t, "w")
        return f"latch {M.import_ceiling_latch(w)}"
    if name == "charger":
        (a,) = _ints(t, "h")
        return f"charger {M.charger_ac_w(a)}"
    if name == "transition":
        s, e = _ints(t, "88")
        return f"transition {M.transition(s, e)}"
    if name == "status":
        (s,) = _ints(t, "8")
        return f"status {M.status_prefix(s)}"
    if name == "reason_name":
        (c,) = _ints(t, "8")
        return f"reason_name {M.reason_name(c)}"
    if name == "ev":
        op, o, v, p, q, arg = _ints(t, "8hhhhh")
        e = M.Evidence(o, v, p, q)
        r = e
        if op == 0:
            r = M.ev_start(e.o)
        elif op == 1:
            r = M.ev_before_write(e, arg)
        elif op == 2:
            r = M.ev_after_verify(e)
        elif op == 3:
            r = M.ev_readback(e, arg)
        return f"ev {r.o} {r.v} {r.p} {r.q}"
    if name == "make_record":
        end, act, rr, o, v, p, q, ch, lr = _ints(t, "wbbhhhh88")
        d = M.make_record(end, act, rr, M.Evidence(o, v, p, q), ch, lr)
        b = M.evidence_of(d)
        return "make_record " + " ".join(str(x) for x in tokens(d)) + f" {b.o} {b.v} {b.p} {b.q}"
    if name == "validate":
        return f"validate {M.validate(build('Record', t))}"
    if name == "encode":
        d = build("Record", t)
        raw = M.encode(d)
        return "encode " + " ".join(str(x) for x in raw) + " 1"
    if name == "decode":
        n = t[0]
        raw = bytes(_conv("8", x) for x in t[1:])
        if len(raw) != min(n, 64):
            raise ValueError("decode takes n and then min(n, 64) bytes")
        st, d = M.decode(raw)
        return f"decode {st} " + " ".join(str(x) for x in tokens(d))
    if name == "marker":
        m, s = _ints(t, "w8")
        return f"marker {M.decode_marker(m, s)}"
    if name == "boot":
        return f"boot {M.boot_decide(build('BootIn', t))}"
    if name == "classify":
        ok, live, o, v, p, q = _ints(t, "bhhhhh")
        c = M.classify_restore(ok, live, M.Evidence(o, v, p, q))
        return f"classify {c} {M.restore_route(c)}"
    if name == "start":
        return f"start {M.start_check(build('StartIn', t))}"
    if name == "plan":
        return f"plan {M.plan_check(build('PlanIn', t))}"
    if name == "plan_lost":
        (a,) = _ints(t, "w")
        return f"plan_lost {_b(M.plan_lost(a))}"
    if name == "request":
        o = M.check_request(build("RequestIn", t))
        return f"request {o.reason} {_b(o.forced)}"
    if name == "write_op":
        v, o = _ints(t, "hh")
        w = M.write_op(v, o)
        return f"write_op {_b(w.valid)} {w.address} {w.count} {w.value}"
    if name == "prewrite":
        ok, live, v, p = _ints(t, "bhhh")
        return f"prewrite {M.prewrite_check(ok, live, v, p)}"
    if name == "verify":
        ok, rb, p = _ints(t, "bhh")
        return f"verify {M.verify_check(ok, rb, p)}"
    if name == "restore_verify":
        ok, rb, o, prior = _ints(t, "bhh8")
        return f"restore_verify {M.restore_verify(ok, rb, o, prior)}"
    if name == "ct_plausible":
        ok, m = _ints(t, "bi")
        return f"ct_plausible {_b(M.ct_plausible(ok, m))}"
    if name == "import_protect":
        ok, m, la, c, v, f, fw, since, drop = _ints(t, "biiwhh8wi")
        s = M.import_protect(ok, m, la, c, v, f, fw, since, drop)
        return f"import_protect {s.request_a} {s.reason}"
    if name == "import_latest":
        ct, ok, ca = _ints(t, "ibi")
        return f"import_latest {M.import_latest_w(ct, ok, ca)}"
    if name == "drop":
        a, b = _ints(t, "hh")
        return f"drop {M.expected_drop_w(a, b)}"
    if name == "decrease":
        ex, v, f = _ints(t, "ihh")
        return f"decrease {M.decrease_target(ex, v, f)}"
    if name == "import_ok":
        ok, m, c, o, f = _ints(t, "biwhh")
        return f"import_ok {_b(M.restore_import_ok(ok, m, c, o, f))}"
    if name == "bound":
        tr, now, end, age, bs = _ints(t, "bwwww")
        return f"bound {_b(M.bound_reached(tr, now, end, age, bs))}"
    if name == "slot_end":
        tr, now, end, age, bs = _ints(t, "bwwww")
        return f"slot_end {_b(M.slot_end_reached(tr, now, end, age, bs))}"
    if name == "lease_bound":
        st, end = _ints(t, "ww")
        return f"lease_bound {M.lease_bound_s(st, end)}"
    if name == "gate":
        o = M.restore_gate(build("GateIn", t))
        return f"gate {o.action} {o.reason}"
    if name == "end_trigger":
        return f"end_trigger {M.end_trigger(build('TickIn', t))}"
    if name == "tick":
        o = M.tick_decide(build("TickIn", t))
        return f"tick {o.next_state} {o.action} {o.cause} {o.gate_reason}"
    if name == "charging_over":
        seen, low, fr, a, st = _ints(t, "b8bh8")
        return f"charging_over {_b(M.charging_over_now(seen, low, fr, a, st))}"
    if name == "restore_in_force":
        a, st, since = _ints(t, "h8w")
        return f"restore_in_force {M.restore_in_force_a(a, st, since)}"
    if name == "stop_masks":
        (st,) = _ints(t, "8")
        return f"stop_masks {_b(M.stop_masks_charge(st))}"
    if name == "stop_alert":
        rec, unreadable, locked = _ints(t, "8bb")
        return f"stop_alert {M.stop_owner_alert(rec, unreadable, locked)}"
    if name == "stop_live":
        ap, sv, mk, cr, op, rr, ho = _ints(t, "bbbbbbb")
        return f"stop_live {_b(M.stop_lease_live(ap, sv, mk, cr, op, rr, ho))}"
    if name == "stop_text":
        (s,) = _ints(t, "8")
        return f"stop_text {M.stop_state_text(s)}"
    if name == "hhmm":
        (x,) = _ints(t, "h")
        return f"hhmm {_b(M.hhmm_ok(x))} {M.hhmm_minutes(x)}"
    if name == "slot_contains":
        s, e, n = _ints(t, "hhh")
        return f"slot_contains {_b(M.slot_contains(s, e, n))}"
    if name == "pick_slot":
        ok, tr, now = _ints(t[:3], "bbh")
        p = M.pick_running_slot(ok, tr, now, build("SlotTable", t[3:]))
        return f"pick_slot {p.status} {p.slot}"
    if name == "stop_write_op":
        slot, v, live = _ints(t, "8hh")
        w = M.stop_write_op(slot, v, live)
        return f"stop_write_op {_b(w.valid)} {w.slot} {w.value}"
    if name == "stop_make":
        st, sl, sq = _ints(t, "888")
        d = M.make_stop_record(st, sl, sq)
        return f"stop_make {d.state} {d.slot} {d.prior} {d.ours} {d.seq} {d.crc} {_b(M.stop_record_ok(d))}"
    if name == "stop_ok":
        d = build("StopRec", t)
        return f"stop_ok {_b(M.stop_record_ok(d))} {M.stop_crc(d)}"
    if name == "stop_boot":
        rs, ok, live, prior, ours = _ints(t, "8bhhh")
        return f"stop_boot {M.stop_boot_route(rs, ok, live, prior, ours)}"
    if name == "stop_drop":
        (a,) = _ints(t, "h")
        return f"stop_drop {M.stop_drop_needed_w(a)}"
    if name == "stop_decide":
        o = M.stop_decide(build("StopIn", t))
        return f"stop_decide {o.action} {o.next_state} {o.breach_ticks} {o.ok_ticks} {o.reason}"
    raise KeyError(name)


def line(name, toks):
    return name + (" " + " ".join(str(int(x)) for x in toks) if toks else "")


# ------------------------------------------------------------------------------------------------------------------
# GOLDEN: literal expectations
# ------------------------------------------------------------------------------------------------------------------
GOLDEN = []  # (input line, expected line)


def g(name, toks, expected):
    GOLDEN.append((line(name, toks), f"{name} {expected}"))


def _golden_scalars():
    # fresh(now, last, max): 0 = never stamped; <= max; wrap safe
    g("fresh", [1000, 0, 90000], "0")
    g("fresh", [100000, 10000, 90000], "1")
    g("fresh", [100001, 10000, 90000], "0")
    g("fresh", [5, 0xFFFFFFF0, 90000], "1")
    g("fresh", [5, 6, 90000], "0")
    for a, w in ((183, 180), (185, 185), (0, 0), (4, 0), (9, 5), (60, 60)):
        g("floor5", [a], str(w))
    for s, p, w in ((0, 0, 120), (60, 0, 60), (0, 130, 130), (50, 0, 50), (150, 130, 150), (60, 60, 60), (0, 60, 120), (5, 0, 5), (4, 0, 5), (10, 0, 10), (1, 3, 5), (5, 5, 5)):
        g("eff_floor", [s, p], str(w))
    # Phase 2 fix B: the protective floor is the default 120 A raised only by the dongle's staged minimum (the plan's floor never enters it)
    # Phase 3a: the staged minimum is the protective floor (0 = the 120 A default), never below the 5 A hard floor
    for s_, w in ((0, 120), (5, 5), (3, 5), (1, 5), (4, 5), (10, 10), (60, 60), (100, 100), (119, 119), (120, 120), (125, 125), (130, 130), (150, 150), (185, 185), (65535, 65535)):
        g("prot_floor", [s_], str(w))
    for m, o, r, p, w in ((185, 185, 185, 0, 185), (185, 185, 183, 0, 180), (185, 150, 185, 0, 150), (170, 185, 185, 0, 170),
                          (185, 185, 185, 165, 165), (200, 200, 200, 0, 0), (185, 185, 0, 0, 0), (185, 185, 185, 167, 165),
                          (185, 185, 185, 200, 185), (0, 185, 185, 0, 0), (185, 0, 185, 0, 0),
                          (185, 123, 185, 0, 0), (185, 115, 185, 0, 0), (185, 190, 185, 0, 0), (185, 120, 185, 0, 120), (170, 120, 185, 0, 120)):
        g("eff_ceiling", [m, o, r, p], str(w))
    for p, n, w in ((50, 55, 0), (50, 56, 1), (50, 48, 0), (50, 47, 1), (50, 101, 1), (100, 100, 0), (0, 0, 0), (0, 5, 0), (0, 6, 1), (100, 101, 1), (99, 101, 1), (96, 101, 1), (95, 100, 0), (50, 255, 1)):
        g("soc_jump", [p, n], str(w))
    g("latch", [0], "11000")
    g("latch", [12000], "12000")
    for a, w in ((185, 8985), (120, 5828), (60, 2914), (0, 0), (5, 243), (150, 7285), (170, 8256)):
        g("charger", [a], str(w))


def _golden_states():
    T = {(M.LS_IDLE, M.EV_START): 1, (M.LS_STARTING, M.EV_START_VERIFIED): 2, (M.LS_ACTIVE, M.EV_HOLD): 3,
         (M.LS_STARTING, M.EV_HOLD): 3, (M.LS_HOLDING, M.EV_HOLD): 255, (M.LS_HOLDING, M.EV_RESTORE): 4,
         (M.LS_RESTORING, M.EV_RESTORE): 4, (M.LS_ACTIVE, M.EV_RESTORE): 4, (M.LS_STARTING, M.EV_RESTORE): 4,
         (M.LS_IDLE, M.EV_RESTORE): 255, (M.LS_OPERATOR, M.EV_RESTORE): 255, (M.LS_RESTORING, M.EV_RESTORE_VERIFIED): 0,
         (M.LS_ACTIVE, M.EV_RESTORE_VERIFIED): 255, (M.LS_OPERATOR, M.EV_ACCEPT): 0, (M.LS_ACTIVE, M.EV_ACCEPT): 255,
         (M.LS_OPERATOR, M.EV_FORCE_RESTORE): 4, (M.LS_IDLE, M.EV_FORCE_RESTORE): 255,
         (M.LS_ACTIVE, M.EV_FOREIGN): 5, (M.LS_HOLDING, M.EV_FOREIGN): 5, (M.LS_RESTORING, M.EV_FOREIGN): 5,
         (M.LS_STARTING, M.EV_FOREIGN): 5, (M.LS_IDLE, M.EV_FOREIGN): 255, (M.LS_OPERATOR, M.EV_FOREIGN): 255,
         (M.LS_RESTORING, M.EV_RESTORE_LOCKOUT): 5, (M.LS_ACTIVE, M.EV_RESTORE_LOCKOUT): 255,
         (M.LS_IDLE, M.EV_METADATA_CORRUPT): 6, (M.LS_ACTIVE, M.EV_METADATA_CORRUPT): 6, (M.LS_BLOCKED, M.EV_METADATA_CORRUPT): 6,
         (7, M.EV_METADATA_CORRUPT): 255,
         (M.LS_BLOCKED, M.EV_START): 255, (M.LS_BLOCKED, M.EV_ACCEPT): 255, (M.LS_BLOCKED, M.EV_FORCE_RESTORE): 255,
         (M.LS_BLOCKED, M.EV_RESTORE): 255, (M.LS_BLOCKED, M.EV_BOOT_OPEN): 255,
         (M.LS_IDLE, M.EV_BOOT_OPEN): 2, (M.LS_ACTIVE, M.EV_BOOT_OPEN): 255, (M.LS_IDLE, M.EV_BOOT_OPERATOR): 5,
         (M.LS_ACTIVE, M.EV_BOOT_OPERATOR): 255, (M.LS_ACTIVE, M.EV_START): 255, (M.LS_IDLE, 99): 255}
    for (s, e), w in T.items():
        g("transition", [s, e], str(w))
    for s, w in ((0, "Inactive"), (1, "STARTING"), (2, "ACTIVE - VERIFIED OK"), (3, "HOLDING - "), (4, "RESTORING"),
                 (5, "OPERATOR DECISION REQUIRED"), (6, "RECOVERY BLOCKED"), (9, "RECOVERY BLOCKED")):
        g("status", [s], w)
    for c, w in ((0, "NONE"), (1, "OK"), (23, "DWELL"), (29, "FOREIGN"), (85, "HOLD_IMPORT_TEST"), (86, "HOLD_CT_UNAVAILABLE"),
                 (87, "CT_BLIND"), (88, "IMPORT_PROTECT_FAILED"), (89, "UNKNOWN"), (200, "UNKNOWN"), (3, "UNKNOWN")):
        g("reason_name", [c], w)


def _golden_records():
    g("ev", [0, 185, 175, 150, 148, 0], "185 185 185 0")
    g("ev", [1, 185, 175, 175, 0, 150], "185 175 150 0")
    g("ev", [2, 185, 175, 150, 0, 0], "185 150 150 0")
    g("ev", [3, 185, 175, 150, 0, 148], "185 175 150 148")
    g("ev", [2, 185, 175, 150, 148, 0], "185 150 150 148")
    g("make_record", [1000100, 1, 0, 185, 175, 150, 0, 2, 1], "1000100 1 0 185 175 150 0 2 1 185 175 150 0")
    g("make_record", [1000100, 0, 1, 185, 185, 185, 148, 0, 0], "1000100 0 1 185 185 185 148 0 0 185 185 185 148")
    good = [1000100, 1, 0, 185, 175, 150, 0, 2, 1]
    g("validate", good, "0")
    g("validate", [1000100, 1, 1, 120, 60, 60, 65535, 11, 88], "0")
    g("validate", [1000100, 2, 0, 185, 175, 150, 0, 2, 1], "2")
    g("validate", [1000100, 1, 2, 185, 175, 150, 0, 2, 1], "2")
    for o, w in ((110, 3), (115, 3), (123, 3), (190, 3), (0, 3), (120, 0), (185, 0)):
        g("validate", [1000100, 1, 0, o, 60 if o < 120 or o > 185 else o, 60 if o < 120 or o > 185 else o, 0, 2, 1], str(w))
    for v, p, w in ((55, 150, 0), (5, 5, 0), (5, 150, 0), (0, 150, 4), (4, 150, 4), (150, 4, 4), (150, 0, 4), (190, 150, 4), (177, 150, 4), (175, 190, 4), (175, 0, 4), (175, 148, 4), (60, 60, 0), (185, 185, 0)):
        g("validate", [1000100, 1, 0, 185, v, p, 0, 2, 1], str(w))
    g("validate", [1000100, 1, 0, 120, 125, 120, 0, 2, 1], "4")  # V above O
    g("validate", [1000100, 1, 0, 185, 175, 150, 0, 11, 1], "0")
    g("validate", [1000100, 1, 0, 185, 175, 150, 0, 12, 1], "5")
    g("validate", [1000100, 1, 0, 185, 175, 150, 0, 2, 88], "0")
    g("validate", [1000100, 1, 0, 185, 175, 150, 0, 2, 89], "6")
    g("validate", [0, 1, 0, 185, 175, 150, 0, 2, 1], "7")
    g("validate", [1, 1, 0, 185, 175, 150, 65535, 2, 1], "0")
    g("encode", good, "164 66 15 0 1 0 185 0 175 0 150 0 0 0 2 1 1")
    g("encode", [0xDEADBEEF, 0, 1, 0x1234, 0x5678, 0x9ABC, 0xDEF0, 7, 9], "239 190 173 222 0 1 52 18 120 86 188 154 240 222 7 9 1")
    img = [164, 66, 15, 0, 1, 0, 185, 0, 175, 0, 150, 0, 0, 0, 2, 1]
    g("decode", [16] + img, "0 1000100 1 0 185 175 150 0 2 1")
    for n in (0, 1, 15, 17, 20):
        g("decode", [n] + (img + [0] * 8)[:n], "1 0 0 0 0 0 0 0 0 0")
    for pos, val, st in ((4, 2, 2), (5, 7, 2), (6, 110, 3), (7, 1, 3), (8, 55, 0), (8, 5, 0), (8, 0, 4), (8, 4, 4), (10, 190, 4), (14, 12, 5), (15, 89, 6),
                         (0, 0, 7), (12, 77, 0), (13, 99, 0)):
        bad = list(img)
        bad[pos] = val
        if pos == 0:
            bad[0] = bad[1] = bad[2] = bad[3] = 0
        want = M.decode(bytes(bad))
        g("decode", [16] + bad, f"{st} " + " ".join(str(x) for x in tokens(want[1])))
    for m, s, w in ((MAGIC, 0, 0), (MAGIC, 1, 1), (MAGIC, 2, 2), (MAGIC, 3, 3), (MAGIC, 255, 3), (MAGIC + 1, 0, 3),
                    (0, 0, 3), (0xFFFFFFFF, 1, 3)):
        g("marker", [m, s], str(w))


def _golden_boot():
    def b(ml=0, mg=MAGIC, ms=1, dl=0, ds=0, ro=0):
        return [ml, mg, ms, dl, ds, ro]
    g("boot", b(ml=1), "0")           # marker never written: nothing owed
    g("boot", b(ml=2), "4")           # wrong size: cannot tell: BLOCKED
    g("boot", b(ml=3), "4")           # read error: BLOCKED (never "no obligation")
    g("boot", b(mg=MAGIC + 1), "4")
    g("boot", b(ms=3), "4")
    g("boot", b(ms=255), "4")
    g("boot", b(ms=0), "0")
    g("boot", b(ms=0, dl=3, ds=1), "0")  # CLEAR needs no data
    g("boot", b(ms=2), "1")           # restore already verified: clear only, no inverter write
    g("boot", b(ms=2, dl=3, ds=1), "1")
    g("boot", b(), "2")               # RESTORE_REQUIRED + valid data: restore
    g("boot", b(ro=1), "3")           # durable operator lockout
    g("boot", b(dl=1), "4")           # data absent
    g("boot", b(dl=2), "4")
    g("boot", b(dl=3), "4")
    g("boot", b(ds=1), "4")
    g("boot", b(ds=3), "4")
    g("boot", b(ds=7), "4")
    g("boot", b(dl=3, ro=1), "4")     # the lockout never hides an unreadable record


def _golden_classify():
    E = [185, 175, 150, 0]
    for ok, live, ev, c, r in ((0, 185, E, 0, 0), (1, 185, E, 1, 1), (1, 175, E, 2, 2), (1, 150, E, 2, 2), (1, 160, E, 3, 3),
                               (1, 0, E, 3, 3), (1, 148, E, 3, 3), (1, 148, [185, 175, 150, 148], 2, 2),
                               (1, 185, [185, 185, 185, 0], 1, 1), (1, 120, [185, 185, 185, 0], 3, 3),
                               (1, 0, [185, 175, 150, 0], 3, 3), (1, 185, [185, 175, 150, 185], 1, 1),
                               (0, 0, [185, 175, 150, 0], 0, 0)):
        g("classify", [ok, live] + ev, f"{c} {r}")


def _golden_start():
    base = tokens(M.golden_start())
    g("start", base, "1")
    names = list(M.StartIn.__dataclass_fields__)

    def flip(field, val, want):
        t = list(base)
        t[names.index(field)] = val
        g("start", t, str(want))
    for field, val, want in (("armed", 0, 40), ("other_lease_or_owed", 1, 41), ("gentle_restore_owed", 1, 42), ("time_trusted", 0, 43),
                             ("telemetry_fresh", 0, 44), ("grid_connected", 0, 45), ("inverter_fault", 1, 46), ("reg210_fresh", 0, 47),
                             ("reg230_fresh", 0, 48), ("plan_valid", 0, 50), ("reg230_a", 0, 49), ("reg230_a", 115, 49),
                             ("reg230_a", 119, 49), ("reg230_a", 123, 49), ("reg230_a", 190, 49), ("reg230_a", 120, 1),
                             ("reg230_a", 185, 1), ("reg230_a", 150, 1), ("reg230_a", 65535, 49)):
        flip(field, val, want)
    t = list(base)
    t[names.index("armed")] = 0
    t[names.index("plan_valid")] = 0
    g("start", t, "40")  # the first failing rule wins
    g("start", tokens(M.StartIn()), "40")  # the all-default input is refused


def _golden_plan():
    base = tokens(M.golden_plan())
    names = list(M.PlanIn.__dataclass_fields__)
    g("plan", base, "1")

    def v(want, **kw):
        t = list(base)
        for k, x in kw.items():
            t[names.index(k)] = x
        g("plan", t, str(want))
    v(14, time_trusted=0)
    v(13, seq=4)
    v(13, seq=3)
    v(1, seq=6)
    v(13, last_seq=NEVER)
    v(13, seq=0, last_seq=0)
    v(1, seq=1, last_seq=0)
    v(60, target_soc=0)
    v(60, target_soc=101)
    v(1, target_soc=1)
    v(1, target_soc=100)
    v(61, aim_epoch=0)
    v(61, window_end_epoch=NOW)
    v(61, window_end_epoch=NOW, aim_epoch=NOW)
    v(61, window_end_epoch=NOW - 5)
    v(1, window_end_epoch=NOW + 1, aim_epoch=NOW)
    v(1, window_end_epoch=NOW + 20400, aim_epoch=NOW + 16000)
    v(61, window_end_epoch=NOW + 20401, aim_epoch=NOW + 16000)
    v(61, aim_epoch=NOW + 9001)
    v(1, aim_epoch=NOW + 9000)
    v(1, latched_window_end=NOW + 8880)
    v(63, latched_window_end=NOW + 8879)
    v(1, latched_window_end=NOW + 9120)
    v(63, latched_window_end=NOW + 9121)
    for cl, fl, want in ((55, 0, 1), (5, 0, 1), (4, 0, 62), (62, 0, 62), (190, 0, 62), (60, 0, 1), (185, 0, 1), (0, 55, 1), (0, 5, 1), (0, 4, 62), (0, 62, 62), (0, 190, 62),
                         (0, 60, 1), (130, 140, 62), (130, 135, 62), (130, 130, 1), (130, 125, 1), (0, 185, 1), (120, 0, 1)):
        v(want, ceiling_a=cl, floor_a=fl)
    # supply limit (21 Dec 2026): the plan's own ceiling is judged against the LIVE cap of the supply limit (PlanIn.supply_cap_w, default the factory cap of 11,000 W), never above the 19,000 W hard ENVELOPE.
    # The factory vectors (no supply_cap_w given) keep their old 11,000 W answers: the 11000 pin moved from a constant to an explicit argument and did not disappear.
    for w, want in ((0, 1), (2999, 64), (3000, 1), (10999, 1), (11000, 1), (11001, 64), (15000, 64), (15001, 64), (65535, 64), (0xFFFFFFFF, 64)):
        v(want, import_ceiling_w=w)
        v(want, import_ceiling_w=w, supply_cap_w=11000)
    for w, cap, want in ((0, 19000, 1), (0, 3000, 1), (0, 0, 1), (3000, 19000, 1), (11000, 19000, 1), (11001, 19000, 1), (15000, 19000, 1), (18999, 19000, 1), (19000, 19000, 1), (19001, 19000, 64),
                         (65535, 19000, 64), (0xFFFFFFFF, 19000, 64), (2999, 19000, 64),
                         (11001, 11000, 64), (11000, 11000, 1), (11001, 12000, 1), (12000, 12000, 1), (12001, 12000, 64), (15000, 12000, 64), (10999, 10999, 1), (11000, 10999, 64),
                         (3000, 3000, 1), (3001, 3000, 64), (5000, 5000, 1), (5001, 5000, 64), (6000, 5000, 64), (3000, 2999, 64), (3000, 2000, 64), (3000, 0, 64), (4000, 0, 64),
                         (19000, 100000, 1), (19001, 100000, 64), (19001, 0xFFFFFFFF, 64), (19000, 0xFFFFFFFF, 1), (15000, 0xFFFFFFFF, 1), (11001, 19001, 1), (19001, 19001, 64)):
        v(want, import_ceiling_w=w, supply_cap_w=cap)
    v(1, request_a=0)
    v(1, request_a=152)  # the request is judged by check_request, not by the plan check
    g("plan", tokens(M.PlanIn()), "14")
    for a, w in ((0, 0), (1200, 0), (1201, 1), (NEVER, 1), (100, 0)):
        g("plan_lost", [a], str(w))


def _req(**kw):
    return tokens(with_(M.golden_request(), **kw))


def _golden_request():
    def q(reason, forced=0, **kw):
        g("request", _req(**kw), f"{reason} {forced}")
    q(1)
    for s in (0, 1, 3, 4, 5, 6, 7):
        q(10, lease_state=s)
    q(11, bus_ok=False)
    q(14, time_trusted=False)
    q(15, soc_fresh=False)
    q(16, reg210_fresh=False)
    q(1, plan_age_s=1200)
    q(12, plan_age_s=1201)
    q(12, plan_age_s=NEVER)
    q(13, plan_seq=9)
    q(13, plan_seq=8)
    q(1, plan_seq=0xFFFFFFFF)
    q(1, plan_seq=10, last_eval_seq=9)
    q(13, plan_seq=0, last_eval_seq=NEVER)
    q(1, 1, src=1, request_a=170, plan_age_s=NEVER, plan_seq=0, last_eval_seq=NEVER)
    q(17, request_a=152)
    q(17, request_a=152, bus_ok=True, soc=50)
    # floor (default 120 A, hard floor 5 A, the staged and plan floors only raise it; the slew limits INCREASES only)
    q(1, v_a=140, request_a=120)
    q(19, v_a=140, request_a=115)
    q(19, v_a=140, request_a=100)
    q(1, v_a=140, request_a=100, floor_a=60)
    q(1, v_a=140, request_a=95, floor_a=60)     # a 45 A DECREASE is not slew-limited (Phase 3a)
    q(1, v_a=185, request_a=140, floor_a=60)
    q(26, v_a=140, request_a=185, floor_a=60)   # a 45 A increase still is
    q(1, v_a=100, request_a=5, floor_a=5)       # the full range: 5 A is a valid ordinary request when the staged minimum is 5 A
    q(19, v_a=100, request_a=5, floor_a=10)
    q(19, v_a=100, request_a=0, floor_a=5)
    q(17, v_a=100, request_a=7, floor_a=5)
    q(19, v_a=100, request_a=5)                 # the default staged minimum (0 = 120 A) still refuses it
    q(1, v_a=100, request_a=10, plan_floor_a=10, floor_a=5)
    q(19, v_a=100, request_a=5, plan_floor_a=10, floor_a=5)
    q(1, v_a=100, request_a=60, floor_a=60)
    q(19, v_a=100, request_a=55, floor_a=60)
    q(1, v_a=100, request_a=55, floor_a=50)
    q(19, v_a=100, request_a=45, floor_a=50)
    q(1, v_a=100, request_a=60, floor_a=50)
    q(19, v_a=140, request_a=125, plan_floor_a=130)
    q(1, v_a=140, request_a=130, plan_floor_a=130)
    q(19, v_a=140, request_a=125, floor_a=130)
    # ceiling = min(staged max, O, 210 read fresh, the plan's ceiling), rounded down to 5 A
    q(1, 0, max_a=170, request_a=170)  # the staged maximum is an ORDINARY limit (was: a forced decrease)
    q(20, max_a=170, request_a=175)
    q(1, 0, max_a=170, request_a=165)
    q(20, max_a=170, request_a=180)
    q(1, 1, reg210_a=150, request_a=150)
    q(32, reg210_a=150, request_a=120)
    q(32, reg210_a=150, request_a=145)
    q(20, reg210_a=150, request_a=155)
    q(19, reg210_a=150, request_a=115)
    q(1, 0, reg210_a=183, request_a=180)
    q(20, reg210_a=183, request_a=185)
    q(1, 0, reg210_a=183, request_a=175, v_a=180)
    q(20, orig_a=150, v_a=150, request_a=155)
    q(2, orig_a=150, v_a=150, request_a=150)
    q(1, 0, orig_a=150, v_a=150, request_a=145)
    q(20, plan_ceiling_a=165, request_a=170)
    q(1, 0, plan_ceiling_a=165, request_a=165)  # the plan's ceiling is an ORDINARY limit (was: a forced decrease)
    q(18, plan_ceiling_a=100)
    q(1, 0, plan_ceiling_a=120, v_a=140, request_a=120)  # ceiling == floor is legal
    q(18, orig_a=0)
    q(18, orig_a=183)
    q(18, orig_a=190)
    q(18, orig_a=115)
    q(18, reg210_a=0)
    q(18, max_a=0)
    q(1, 1, v_a=190, request_a=185)  # a corrupt V above the ceiling is a forced decrease, straight to the ceiling
    q(32, v_a=190, request_a=150)
    q(2, request_a=175)
    # the dongle's own protective answer (src = IMPORT): a strict reduction down to the floor, any size (import_protect sizes it); lease ACTIVE, HOLDING or RESTORING
    q(21, src=1, request_a=180)
    q(21, src=1, request_a=175)  # equal to the value in force: not a reduction
    q(1, 1, src=1, request_a=170)
    q(1, 1, src=1, request_a=135)  # exempt from slew and dwell, and no longer limited to one step
    q(1, 1, src=1, request_a=125)
    q(1, 1, src=1, request_a=120)
    q(1, 1, src=1, v_a=160, request_a=155)
    q(1, 1, src=1, v_a=160, request_a=150)
    q(1, 1, src=1, v_a=160, request_a=135)
    q(1, 1, src=1, reg210_a=150, request_a=150)  # register 210 is not consulted
    q(1, 1, src=1, reg210_a=150, request_a=170)
    q(1, 1, src=1, reg210_a=0, reg210_fresh=False, request_a=170)
    q(1, 1, src=1, reg210_a=170, v_a=180, request_a=175)
    q(1, 1, src=1, v_a=125, request_a=120)
    q(19, src=1, request_a=115)
    q(17, src=1, request_a=172)
    q(1, 1, src=1, request_a=60, floor_a=60)   # Phase 3a: the protective floor is the staged minimum (the default 120 A only when none is staged)
    q(1, 1, src=1, request_a=5, floor_a=5, v_a=100)
    q(19, src=1, request_a=0, floor_a=5, v_a=100)
    q(19, src=1, request_a=5, floor_a=10, v_a=100)
    q(1, 1, src=1, request_a=10, floor_a=10, v_a=100)
    q(19, src=1, request_a=5, v_a=100)
    q(17, src=1, request_a=7, floor_a=5, v_a=100)
    q(19, src=1, request_a=55, floor_a=60)
    q(1, 1, src=1, request_a=115, floor_a=60)
    q(1, 1, src=1, request_a=120, floor_a=60)
    # fix B: the PLAN's floor (a Home Assistant helper, reset to its default by a restart) never limits the protective answer; the dongle's staged minimum does
    q(1, 1, src=1, request_a=125, plan_floor_a=130)
    q(1, 1, src=1, request_a=130, plan_floor_a=130)
    q(1, 1, src=1, request_a=120, plan_floor_a=185)
    q(1, 1, src=1, request_a=120, plan_floor_a=150, v_a=150, forced_writes=1)
    q(19, src=1, request_a=125, floor_a=130)
    q(1, 1, src=1, request_a=130, floor_a=130)
    q(19, src=1, request_a=125, floor_a=130, plan_floor_a=60)
    q(1, 1, src=1, request_a=130, floor_a=130, plan_floor_a=185)
    q(11, src=1, bus_ok=False, request_a=170)
    q(10, src=1, lease_state=0)
    q(10, src=1, lease_state=1)
    q(1, 1, src=1, lease_state=3, request_a=170)  # a hold keeps protecting
    q(1, 1, src=1, lease_state=4, request_a=170)  # so does a held restore
    q(10, src=1, lease_state=5)
    q(10, src=1, lease_state=6)
    q(10, src=1, lease_state=7)
    q(1, 1, src=1, time_trusted=False, soc_fresh=False, reg210_fresh=False, request_a=150)  # no clock, no SOC, no 210 needed
    q(1, 1, src=1, plan_age_s=NEVER, plan_seq=0, last_eval_seq=NEVER, request_a=150)  # no plan needed
    q(10, src=2)
    q(10, src=255)
    q(10, src=2, lease_state=3)
    q(25, src=1, forced_writes=3, request_a=170)  # the budget of forced decreases is spent
    q(1, 1, src=1, forced_writes=1, request_a=170)
    # fix C: the LAST permitted forced decrease goes straight to the protective floor
    q(32, src=1, forced_writes=2, request_a=170)
    q(32, src=1, forced_writes=2, request_a=125)
    q(1, 1, src=1, forced_writes=2, request_a=120)
    q(19, src=1, forced_writes=2, request_a=115)
    q(1, 1, src=1, forced_writes=2, request_a=130, floor_a=130)
    q(32, src=1, forced_writes=2, request_a=135, floor_a=130)
    q(1, 1, src=1, forced_writes=2, request_a=120, plan_floor_a=150)
    q(25, src=1, forced_writes=3, request_a=120)
    q(21, src=1, forced_writes=2, request_a=175)
    q(21, src=1, forced_writes=2, request_a=180)
    q(17, src=1, forced_writes=2, request_a=122)
    q(1, 0, plan_ceiling_a=165, request_a=160)  # ordinary: below the plan ceiling, inside every ordinary limit
    q(1, 0, v_a=173, max_a=170, request_a=170)  # an invalid V above the staged maximum is judged as an ordinary change
    q(1, 1, src=1, plan_ceiling_a=165, request_a=165)  # the import answer is forced whatever the ceilings say
    # FINDING 2 (reviewer probe): only a 210 fall below V or the import step-down is FORCED. The plan's ceiling and the staged maximum
    # are ordinary limits: a request that follows them is refused by dwell, budget, slew, last hour and taper, and costs no forced decrease.
    q(23, plan_ceiling_a=120, request_a=120, since_last_write_s=100, ordinary_writes=8, aim_epoch=NOW + 60, soc=99)  # the probe: was a forced R_ACCEPT
    q(24, plan_ceiling_a=120, request_a=120, ordinary_writes=8, aim_epoch=NOW + 60, soc=99)
    q(27, plan_ceiling_a=120, request_a=120, aim_epoch=NOW + 60, soc=99)  # a 55 A DECREASE: the slew no longer applies, the last hour refuses it
    q(27, plan_ceiling_a=160, request_a=160, aim_epoch=NOW + 60)
    q(28, plan_ceiling_a=160, request_a=160, soc=99)
    q(1, 0, plan_ceiling_a=160, request_a=160, forced_writes=3)  # no forced decrease is used up (and none is needed)
    q(23, max_a=120, request_a=120, since_last_write_s=100)
    q(24, max_a=160, request_a=160, ordinary_writes=8)
    q(1, 0, max_a=120, request_a=120)  # a 55 A decrease is accepted (the slew limits increases only)
    q(26, v_a=120, request_a=170, max_a=185)
    q(27, max_a=160, request_a=160, aim_epoch=NOW + 60)
    q(28, max_a=160, request_a=160, soc=99)
    # a 210 fall IS forced (plan source too): exempt from slew, dwell, budget, last hour and taper, settled, capped, straight to the ceiling
    q(1, 1, v_a=185, reg210_a=120, request_a=120, ordinary_writes=8, aim_epoch=NOW + 60, soc=99, since_last_write_s=90)
    q(25, v_a=185, reg210_a=120, request_a=120, forced_writes=3)
    # fix C: a 210 fall may use at most two of the three forced writes: the last one is reserved for the protective answer (straight to the floor)
    q(25, v_a=185, reg210_a=120, request_a=120, forced_writes=2)
    q(1, 1, v_a=185, reg210_a=120, request_a=120, forced_writes=1)
    q(1, 1, v_a=185, reg210_a=150, request_a=150, forced_writes=1)
    q(25, v_a=185, reg210_a=150, request_a=150, forced_writes=2)
    q(25, v_a=185, reg210_a=150, request_a=150, forced_writes=255)
    q(22, v_a=185, reg210_a=120, request_a=120, since_last_write_s=89)
    q(1, 1, reg210_a=150, plan_ceiling_a=130, request_a=130)  # 210 fell AND the plan ceiling is lower: straight to the lowest ceiling
    q(20, reg210_a=150, plan_ceiling_a=130, request_a=150)
    q(32, reg210_a=150, plan_ceiling_a=130, request_a=125)
    q(1, 1, v_a=183, reg210_a=183, request_a=180)  # the ceiling is rounded down to 5 A before V is compared with it
    q(1, 1, v_a=190, reg210_a=190, request_a=185)  # O bounds the 210 test (210 above O)
    q(1, 1, src=1, request_a=170, since_last_write_s=89)  # the settle is import_protect's (corrected by the expected drop), not the request check's
    q(1, 1, src=1, request_a=170, since_last_write_s=90)
    q(1, 1, src=1, request_a=170, since_last_write_s=NEVER)
    q(22, reg210_a=150, request_a=150, since_last_write_s=89)
    q(25, src=1, request_a=170, forced_writes=3)
    q(32, src=1, request_a=170, forced_writes=2)
    q(1, 1, src=1, request_a=170, forced_writes=1)
    q(25, src=1, request_a=170, forced_writes=255)
    q(1, 1, src=1, request_a=170, ordinary_writes=8)
    q(1, 1, src=1, request_a=170, aim_epoch=NOW, soc=99)  # exempt from the last hour and the taper
    q(1, 1, src=1, request_a=170, since_last_write_s=600, soc=100, target_soc=100)
    # ordinary: dwell, budget, slew, last hour, taper
    q(23, since_last_write_s=599)
    q(23, since_last_write_s=0)
    q(1, since_last_write_s=600)
    q(1, since_last_write_s=NEVER)
    q(24, ordinary_writes=8)
    q(1, ordinary_writes=7)
    q(24, ordinary_writes=255)
    q(1, forced_writes=3)  # the forced cap does not limit ordinary DECREASES
    # fix C: once the forced budget is spent no INCREASE is accepted (ordinary or planner raise); decreases and the owner's END (not a request at all) stay allowed
    q(35, v_a=140, request_a=145, forced_writes=3)
    q(35, v_a=140, request_a=180, forced_writes=3)           # refused as a raise after the cap, not as a slew
    q(35, v_a=140, request_a=145, forced_writes=255)
    q(35, v_a=140, request_a=145, forced_writes=3, since_last_write_s=0)      # before the dwell
    q(35, v_a=140, request_a=145, forced_writes=3, ordinary_writes=8)         # before the ordinary budget
    q(35, v_a=140, request_a=145, forced_writes=3, aim_epoch=NOW + 10, soc=99)  # before the last hour and the taper
    q(1, 0, v_a=140, request_a=145, forced_writes=2)         # one forced write left: a raise is still an ordinary change
    q(1, 0, v_a=140, request_a=145, forced_writes=0)
    q(1, 0, v_a=140, request_a=135, forced_writes=3)         # a decrease is allowed
    q(1, 0, v_a=140, request_a=120, forced_writes=3)
    q(2, v_a=140, request_a=140, forced_writes=3)            # no change comes first
    q(20, v_a=140, request_a=190, forced_writes=3)           # the ceiling comes first
    q(20, v_a=140, request_a=185, forced_writes=3, max_a=170)
    q(19, v_a=140, request_a=115, forced_writes=3)           # the floor comes first
    q(14, v_a=140, request_a=145, forced_writes=3, time_trusted=False)
    q(12, v_a=140, request_a=145, forced_writes=3, plan_age_s=NEVER)
    q(35, v_a=120, request_a=125, forced_writes=3)
    q(1, request_a=135)
    q(1, request_a=130)
    q(1, request_a=125)
    q(1, v_a=140, request_a=180)
    q(26, v_a=140, request_a=185)
    q(27, aim_epoch=NOW + 3600)
    q(1, aim_epoch=NOW + 3601)
    q(27, aim_epoch=NOW)
    q(27, aim_epoch=0)
    q(27, aim_epoch=NOW - 5000)
    q(1, v_a=150, request_a=175, aim_epoch=NOW + 10)  # raising is allowed in the last hour
    q(28, soc=98)
    q(28, soc=99)
    q(28, soc=100)
    q(1, soc=97)
    q(28, target_soc=80, soc=78)
    q(1, target_soc=80, soc=77)
    q(28, target_soc=80, soc=90)
    q(28, v_a=150, request_a=175, soc=98)
    # order of the rules: the first failing rule wins
    q(10, lease_state=0, bus_ok=False)
    q(11, bus_ok=False, time_trusted=False)
    q(14, time_trusted=False, soc_fresh=False)
    q(15, soc_fresh=False, reg210_fresh=False)
    q(16, reg210_fresh=False, plan_age_s=NEVER)
    q(12, plan_age_s=NEVER, plan_seq=0)
    q(17, request_a=102)
    q(17, plan_ceiling_a=100, request_a=152)
    q(18, plan_ceiling_a=100, request_a=150)
    g("request", tokens(M.RequestIn()), "10 0")
    # write descriptor
    for v, o, want in ((150, 185, "1 230 1 150"), (60, 185, "1 230 1 60"), (55, 185, "1 230 1 55"), (5, 185, "1 230 1 5"), (10, 120, "1 230 1 10"), (5, 120, "1 230 1 5"), (4, 185, "0 0 0 0"),
                       (1, 185, "0 0 0 0"), (5, 115, "0 0 0 0"), (185, 185, "1 230 1 185"),
                       (190, 185, "0 0 0 0"), (150, 190, "0 0 0 0"), (150, 115, "0 0 0 0"), (152, 185, "0 0 0 0"),
                       (120, 120, "1 230 1 120"), (125, 120, "0 0 0 0"), (0, 185, "0 0 0 0"), (60, 0, "0 0 0 0"),
                       (65535, 185, "0 0 0 0"), (120, 123, "0 0 0 0")):
        g("write_op", [v, o], want)
    for ok, live, v, p, w in ((1, 175, 175, 175, 0), (1, 176, 175, 175, 1), (0, 175, 175, 175, 2), (1, 0, 175, 175, 1), (0, 0, 0, 0, 2),
                              (1, 150, 175, 150, 3), (1, 150, 175, 145, 1), (1, 175, 175, 150, 0), (1, 150, 150, 150, 0), (0, 150, 175, 150, 2),
                              (1, 0, 175, 0, 1), (1, 60, 175, 60, 3), (1, 55, 175, 55, 3), (1, 5, 175, 5, 3), (1, 4, 175, 4, 1), (1, 5, 175, 0, 1)):
        g("prewrite", [ok, live, v, p], str(w))
    for ok, rb, p, w in ((1, 150, 150, 0), (1, 148, 150, 1), (0, 0, 150, 2), (1, 152, 150, 1), (1, 0, 150, 1)):
        g("verify", [ok, rb, p], str(w))
    for ok, rb, o, pr, w in ((1, 185, 185, 0, 0), (1, 150, 185, 0, 1), (1, 150, 185, 1, 2), (0, 0, 185, 0, 3), (1, 185, 185, 1, 0),
                             (1, 150, 185, 2, 2), (0, 185, 185, 1, 3), (1, 190, 185, 0, 1), (1, 0, 185, 0, 1)):
        g("restore_verify", [ok, rb, o, pr], str(w))


def _golden_import():
    for ok, m, w in ((1, 0, 1), (1, 29999, 1), (1, 30000, 0), (1, -29999, 1), (1, -30000, 0), (0, 0, 0), (1, 100000, 0), (0, 29999, 0)):
        g("ct_plausible", [ok, m], str(w))
    # the protective answer: (ok, mean, latest, ceiling, V, floor, forced used, s since the last write, expected drop W) -> (request, reason)
    NV = NEVER
    for ok, m, la, c, v, f, fw, sn, dr, r, why in (
            (1, 11001, 11001, 11000, 175, 120, 0, NV, 0, 155, 30), (1, 11000, 11000, 11000, 175, 120, 0, NV, 0, 0, 0),
            (0, 20000, 20000, 11000, 175, 120, 0, NV, 0, 0, 0), (1, 20000, 20000, 11000, 120, 120, 0, NV, 0, 0, 31),
            (1, 20000, 20000, 11000, 125, 120, 0, NV, 0, 120, 30), (1, 35000, 35000, 11000, 175, 120, 0, NV, 0, 0, 0),
            (1, 12000, 12000, 11000, 124, 120, 0, NV, 0, 0, 31), (1, 11001, 11001, 11000, 65, 60, 0, NV, 0, 60, 30),
            (1, 11001, 11001, 11000, 60, 60, 0, NV, 0, 0, 31), (1, -5000, -5000, 11000, 175, 120, 0, NV, 0, 0, 0),
            (1, 15001, 15001, 15000, 130, 120, 0, NV, 0, 125, 30),
            # a sudden step: the mean is half of it, the latest sample is all of it
            (1, 11000, 14000, 11000, 175, 120, 0, NV, 0, 120, 30), (1, 11000, 11500, 11000, 175, 120, 0, NV, 0, 0, 0),
            (1, 11000, 11501, 11000, 175, 120, 0, NV, 0, 145, 30), (1, 12000, 30000, 11000, 175, 120, 0, NV, 0, 0, 0),
            (1, 12000, -30000, 11000, 175, 120, 0, NV, 0, 0, 0), (1, 10900, 11600, 11000, 185, 120, 0, NV, 0, 145, 30),
            # sized to the excess from min(V, knee 160 A): 1,000 W is 21 A; 600 W is 13 A; 5,000 W from 185 A with floor 60 reaches the floor
            (1, 12000, 12000, 11000, 185, 60, 0, NV, 0, 135, 30), (1, 11600, 11600, 11000, 150, 120, 1, 90, 972, 135, 30),
            (1, 16000, 16000, 11000, 185, 60, 0, NV, 0, 60, 30), (1, 12000, 12000, 11000, 140, 120, 1, 90, 972, 120, 30),
            # the budget (3 forced decreases) and the floor: nothing can be written, the reason says why (the floor first)
            (1, 14000, 14000, 11000, 175, 120, 3, NV, 0, 0, 25), (1, 14000, 14000, 11000, 175, 120, 2, NV, 0, 120, 30),
            (1, 14000, 14000, 11000, 120, 120, 3, NV, 0, 0, 31), (1, 14000, 14000, 11000, 175, 120, 255, NV, 0, 0, 25),
            # the settle: the write 30 s ago (185 -> 140, expected drop 972 W) is not yet visible in the CT; a second decrease needs the corrected import > ceiling + 100 W
            (1, 12000, 12000, 11000, 140, 120, 1, 30, 972, 0, 0), (1, 13000, 13000, 11000, 140, 120, 1, 30, 972, 120, 30),
            (1, 14000, 14000, 11000, 120, 120, 1, 30, 1943, 0, 31), (1, 11050, 11050, 11000, 150, 120, 1, 89, 0, 0, 0),
            (1, 11050, 11050, 11000, 150, 120, 1, 90, 0, 145, 30), (1, 11101, 11101, 11000, 150, 120, 1, 89, 0, 145, 30),
            (1, 11100, 11100, 11000, 150, 120, 1, 89, 0, 0, 0), (1, 11000, 11000, 11000, 150, 120, 1, 89, 972, 0, 0),
            # Phase 2 fix C: the LAST permitted forced decrease (two already used) is not sized: it goes straight to the floor, whatever the excess
            (1, 11200, 11200, 11000, 185, 120, 2, NV, 0, 120, 30), (1, 11200, 11200, 11000, 185, 120, 1, NV, 0, 155, 30),
            (1, 11200, 11200, 11000, 185, 120, 0, NV, 0, 155, 30), (1, 12000, 12000, 11000, 140, 120, 2, NV, 0, 120, 30),
            (1, 11200, 11200, 11000, 185, 130, 2, NV, 0, 130, 30), (1, 11200, 11200, 11000, 185, 60, 2, NV, 0, 60, 30),
            (1, 11200, 11200, 11000, 124, 120, 2, NV, 0, 0, 31), (1, 11200, 11200, 11000, 125, 120, 2, NV, 0, 120, 30),
            (1, 11200, 11200, 11000, 185, 120, 3, NV, 0, 0, 25), (1, 11000, 11000, 11000, 185, 120, 2, NV, 0, 0, 0),
            (1, 12000, 12000, 11000, 140, 120, 2, 30, 972, 0, 0), (1, 13000, 13000, 11000, 140, 120, 2, 30, 972, 120, 30),
            (1, 11101, 11101, 11000, 150, 120, 2, 89, 0, 120, 30), (1, 11100, 11100, 11000, 150, 120, 2, 89, 0, 0, 0)):
        g("import_protect", [ok, m, la, c, v, f, fw, sn, dr], f"{r} {why}")
    for ex, v, f, w in ((500, 185, 120, 145), (500, 150, 120, 135), (3000, 185, 120, 120), (1, 125, 120, 120), (0, 185, 120, 0), (900, 120, 120, 0),
                        (-5, 185, 120, 0), (5000, 185, 60, 60), (1000, 185, 60, 135), (4000, 185, 120, 120), (200, 170, 120, 155), (2300, 170, 100, 110),
                        (49, 185, 120, 155), (50, 185, 120, 155), (97, 185, 120, 155), (98, 185, 120, 155), (242, 185, 120, 155), (243, 185, 120, 150),
                        (485, 185, 120, 150), (486, 185, 120, 145), (1797, 157, 60, 120), (1800, 185, 122, 122), (1, 60, 60, 0), (1, 65, 60, 60),
                        (30000, 65535, 60, 60), (100, 65535, 120, 155)):
        g("decrease", [ex, v, f], str(w))
    for a, b, w in ((185, 185, 0), (175, 120, 1943), (150, 120, 1457), (120, 150, 0), (185, 160, 0), (160, 155, 243), (65535, 0, 7771), (0, 0, 0),
                    (185, 120, 1943), (140, 185, 0), (160, 160, 0), (159, 120, 1943 - 49)):
        g("drop", [a, b], str(w))
    # the amps form: the larger of the CT power and (current x 216 V); nothing for a missing, negative, zero or implausible (120 A or more) current
    for ct, ok, ca, w in ((9000, 1, 5000, 10800), (12000, 1, 5000, 12000), (9000, 0, 5000, 9000), (9000, 1, 0, 9000), (9000, 1, -500, 9000),
                          (9000, 1, 11999, 25917), (9000, 1, 12000, 9000), (-3000, 1, 100, 216), (9000, 1, 4166, 9000), (9000, 1, 4167, 9000),
                          (9000, 1, 4168, 9002), (9000, 1, 5092, 10998), (-3000, 1, 0, -3000)):
        g("import_latest", [ct, ok, ca], str(w))
    # the rise: 8985 W at 185 A scaled linearly (150 A: 7285 W) -> 1,700 W; margin 100 W
    for ok, m, c, o, f, w in ((1, 9200, 11000, 185, 150, 1), (1, 9201, 11000, 185, 150, 0), (1, 10900, 11000, 185, 185, 1),
                              (1, 10901, 11000, 185, 185, 0), (0, 0, 11000, 185, 150, 0), (1, 30000, 15000, 185, 150, 0),
                              (1, 7743, 11000, 185, 120, 1), (1, 7744, 11000, 185, 120, 0), (1, 10901, 11000, 150, 185, 0),
                              (1, 10900, 11000, 150, 185, 1), (1, -3000, 11000, 185, 60, 1), (1, 7000, 11000, 185, 60, 0),
                              (1, 5000, 11000, 120, 60, 1)):
        g("import_ok", [ok, m, c, o, f], str(w))
    for tr, now, end, age, w in ((1, 100, 100, 0, 1), (1, 99, 100, 0, 0), (0, 1000000000, 100, 0, 0), (0, 0, 100, 21000, 1),
                                 (1, 0, 100, 20999, 0), (1, 0, 100, 21000, 1), (0, 0, 100, 20999, 0), (1, 101, 100, 5, 1),
                                 (1, 0xFFFFFFFF, 0xFFFFFFFF, 0, 1), (1, 0xFFFFFFFE, 0xFFFFFFFF, 0, 0)):
        g("bound", [tr, now, end, age, 21000], str(w))
    # the lease's own bound (bound_s) applies ONLY while the clock is untrusted; a trusted clock decides alone (below the outer cap)
    for tr, now, end, age, bs, w in ((0, 0, 100, 7799, 7800, 0), (0, 0, 100, 7800, 7800, 1), (0, 0, 100, 7801, 7800, 1),
                                     (1, 0, 100, 7800, 7800, 0), (1, 0, 100, 20999, 300, 0), (1, 0, 100, 21000, 300, 1),
                                     (0, 0, 100, 299, 300, 0), (0, 0, 100, 300, 300, 1), (0, 0, 100, 0, 0, 1), (1, 0, 100, 0, 0, 0),
                                     (0, 1000000000, 100, 0, 7800, 0), (0, 0, 100, 20999, 21000, 0), (0, 0, 100, 21000, 21000, 1),
                                     (0, 99, 100, 7800, 7800, 1), (1, 100, 100, 0, 7800, 1)):
        g("bound", [tr, now, end, age, bs], str(w))
    # slot_end_reached: the ONLY ungated release: the trusted clock at slot end + 10 min, or (clock untrusted) the lease's own uptime bound; the 21000 s cap is NOT in it
    for tr, now, end, age, bs, w in ((1, 100, 100, 0, 7800, 1), (1, 99, 100, 0, 7800, 0), (0, 0, 100, 7800, 7800, 1), (0, 0, 100, 7799, 7800, 0),
                                     (1, 0, 100, 21000, 7800, 0), (1, 0, 100, 0xFFFFFFFE, 21000, 0), (0, 0, 100, 21000, 21000, 1), (0, 0, 100, 20999, 21000, 0),
                                     # Phase 2 fix A: a lease found open at boot has no uptime bound (kNever) while the clock is untrusted, whatever its age
                                     (0, 0, 100, 21000, NEVER, 0), (0, 0, 100, 0xFFFFFFFE, NEVER, 0), (0, 0, 100, 300, NEVER, 0), (0, 1000000000, 100, 300, NEVER, 0),
                                     (1, 100, 100, 0, NEVER, 1), (1, 99, 100, 300, NEVER, 0), (0, 0, 100, 0, 0, 1), (1, 0, 100, 0, 0, 0)):
        g("slot_end", [tr, now, end, age, bs], str(w))
    # bound_reached = slot_end_reached OR the 21000 s uptime cap (the cause of an automatic end; the cap is gated by the import test)
    for tr, now, end, age, bs, w in ((1, 0, 100, 21000, NEVER, 1), (0, 0, 100, 21000, NEVER, 1), (0, 0, 100, 20999, NEVER, 0), (0, 0, 100, 300, NEVER, 0),
                                     (1, 99, 100, 20999, NEVER, 0), (1, 100, 100, 0, NEVER, 1), (0, 0, 100, 0xFFFFFFFE, NEVER, 1)):
        g("bound", [tr, now, end, age, bs], str(w))
    # lease_bound_s(start, end): end - start (slot end + 10 min counted from START), kNever without a start reading (found open at boot), 0 when over
    for st, en, w in ((1000, 8800, 7800), (0, 8800, NEVER), (0, 0, NEVER), (0, 0xFFFFFFFF, NEVER), (9000, 8800, 0), (8800, 8800, 0), (1, 0xFFFFFFFF, 21000),
                      (1000, 22000, 21000), (1000, 22001, 21000), (1000, 21999, 20999), (5, 6, 1), (0xFFFFFFFF, 0, 0), (1, 21001, 21000),
                      (1, 21000, 20999), (1000, 999, 0), (NOW, NOW + 7800, 7800), (NOW, NOW + 600, 600)):
        g("lease_bound", [st, en], str(w))


def _same_latest(kw):
    """A vector that sets the 30 s mean says nothing about a sudden step: unless it names the latest sample too, the latest sample equals the mean."""
    if "grid_mean_w" in kw and "grid_latest_w" not in kw:
        kw = dict(kw, grid_latest_w=kw["grid_mean_w"])
    return kw


def _gate(**kw):
    base = M.GateIn(owner=False, charging_over=False, time_trusted=True, now_epoch=NOW, end_epoch=NOW + 7200, lease_age_s=600,
                    ct_ok=True, grid_mean_w=10000, grid_latest_w=10000, ceiling_w=11000, orig_a=185, in_force_a=150)
    return tokens(with_(base, **_same_latest(kw)))


def _tick(**kw):
    return tokens(with_(M.golden_tick(), **_same_latest(kw)))


def _golden_gate_tick():
    def gt(action, reason, **kw):
        g("gate", _gate(**kw), f"{action} {reason}")
    gt(1, 85)
    gt(0, 83, grid_mean_w=9200)
    gt(1, 85, grid_mean_w=9201)
    gt(0, 80, owner=True)
    gt(0, 80, owner=True, ct_ok=False, grid_mean_w=29999)
    gt(0, 81, now_epoch=NOW + 7200)
    gt(0, 81, now_epoch=NOW + 7200, ct_ok=False)
    gt(1, 85, now_epoch=NOW + 7199)
    gt(0, 81, time_trusted=False, lease_age_s=21000)
    gt(1, 85, time_trusted=False, lease_age_s=20999, now_epoch=NOW + 99999)
    gt(1, 86, time_trusted=False, lease_age_s=20999, ct_ok=False)
    gt(0, 82, charging_over=True)
    gt(0, 82, charging_over=True, ct_ok=False)
    gt(0, 84, in_force_a=185, ct_ok=False)
    gt(0, 84, in_force_a=190)
    gt(1, 86, ct_ok=False)
    gt(1, 86, grid_mean_w=30000)
    gt(1, 86, grid_mean_w=-30000)
    gt(1, 85, orig_a=0, in_force_a=0, grid_mean_w=11000)
    gt(1, 86, orig_a=0, in_force_a=0, ct_ok=False)
    gt(0, 83, orig_a=185, in_force_a=120, grid_mean_w=7743)
    gt(1, 85, orig_a=185, in_force_a=120, grid_mean_w=7744)
    gt(0, 83, orig_a=120, in_force_a=60, grid_mean_w=7986)
    gt(1, 85, orig_a=120, in_force_a=60, grid_mean_w=7987)
    gt(0, 83, ceiling_w=15000, grid_mean_w=13200)
    gt(1, 85, ceiling_w=15000, grid_mean_w=13201)
    # FINDING 3: an untrusted clock is bounded by the lease's OWN uptime bound (slot end + 10 min counted from START), not the 5 h 50 cap
    gt(0, 81, time_trusted=False, lease_age_s=7800, bound_s=7800)
    gt(1, 85, time_trusted=False, lease_age_s=7799, bound_s=7800, now_epoch=NOW + 99999)
    gt(1, 86, time_trusted=False, lease_age_s=7799, bound_s=7800, ct_ok=False)
    gt(0, 81, time_trusted=False, lease_age_s=7800, bound_s=7800, ct_ok=False)
    gt(0, 81, time_trusted=False, lease_age_s=300, bound_s=300)  # an uptime bound of 300 s reached
    gt(1, 86, time_trusted=False, lease_age_s=299, bound_s=300, ct_ok=False)
    # Phase 2 fix A (G14): a lease found open at boot has NO uptime bound (kNever) and the 21000 s cap is no release: with no clock they restore only through
    # the import test (a missing, stale or implausible CT HOLDS and is retried every tick; the owner's END and a measured end of charging are not gated)
    gt(1, 86, time_trusted=False, lease_age_s=300, bound_s=NEVER, ct_ok=False)
    gt(1, 86, time_trusted=False, lease_age_s=21000, bound_s=NEVER, ct_ok=False)
    gt(1, 86, time_trusted=False, lease_age_s=0xFFFFFFFE, bound_s=NEVER, ct_ok=False)
    gt(1, 85, time_trusted=False, lease_age_s=21000, bound_s=NEVER)
    gt(1, 85, time_trusted=False, lease_age_s=300, bound_s=NEVER)
    gt(0, 83, time_trusted=False, lease_age_s=300, bound_s=NEVER, grid_mean_w=9200)
    gt(0, 83, time_trusted=False, lease_age_s=21000, bound_s=NEVER, grid_mean_w=9200)
    gt(1, 85, time_trusted=False, lease_age_s=300, bound_s=NEVER, grid_mean_w=9000, grid_latest_w=13000)   # a sudden step is judged too
    gt(1, 86, time_trusted=False, lease_age_s=300, bound_s=NEVER, grid_mean_w=30000)
    gt(0, 80, time_trusted=False, lease_age_s=300, bound_s=NEVER, owner=True, ct_ok=False)
    gt(0, 82, time_trusted=False, lease_age_s=300, bound_s=NEVER, charging_over=True, ct_ok=False)
    gt(0, 81, time_trusted=True, now_epoch=NOW + 7200, lease_age_s=300, bound_s=NEVER, ct_ok=False)          # the trusted clock at slot end + 10 min still releases
    gt(1, 85, time_trusted=True, lease_age_s=7800, bound_s=7800)  # a trusted clock before slot end decides alone: the import test holds
    gt(1, 85, time_trusted=True, lease_age_s=600, bound_s=0)
    gt(0, 81, time_trusted=False, lease_age_s=0, bound_s=0)
    gt(1, 85, time_trusted=True, lease_age_s=21000, bound_s=21000)  # Phase 2 fix A: the outer 21000 s cap is NOT an ungated release (the import test decides)
    gt(1, 86, time_trusted=True, lease_age_s=21000, bound_s=7800, ct_ok=False)
    gt(0, 83, time_trusted=True, lease_age_s=21000, bound_s=7800, grid_mean_w=9200)
    gt(1, 85, time_trusted=True, lease_age_s=0xFFFFFFFE, bound_s=21000)
    # Phase 2 step A review (BLOCKER): the import test judges max(30 s mean, latest sample). The mean lags a sudden step by half: mean 9,000 W, latest
    # 13,000 W, 1,700 W of rise (185 A against 150 A) and the 100 W margin is 14,800 W against the 11,000 W ceiling: HOLD (was RESTORE on the mean alone)
    gt(1, 85, grid_mean_w=9000, grid_latest_w=13000)
    gt(0, 83, grid_mean_w=9000, grid_latest_w=9000)                  # no step: the mean decides as before (10,800 W)
    gt(0, 83, grid_mean_w=9000, grid_latest_w=9200)                  # the latest sample at the edge: 9,200 + 1,700 + 100 = 11,000 W
    gt(1, 85, grid_mean_w=9000, grid_latest_w=9201)                  # one watt over
    gt(0, 83, grid_mean_w=9200, grid_latest_w=0)                     # a latest sample below the mean never relaxes the test
    gt(0, 83, grid_mean_w=9200, grid_latest_w=-30000)                # a garbage-low latest sample is ignored (the mean stands)
    gt(1, 86, grid_mean_w=9000, grid_latest_w=30000)                 # a garbage-high latest sample is not a reading: hold, CT unavailable
    gt(1, 85, grid_mean_w=9000, grid_latest_w=29999)
    gt(1, 85, grid_mean_w=-3000, grid_latest_w=13000)                # an export mean with a step on the latest sample
    gt(1, 85, grid_mean_w=9000, grid_latest_w=7744, orig_a=185, in_force_a=120, ceiling_w=11000)  # mean 9,000 + 3,157 + 100 over the ceiling
    gt(0, 83, grid_mean_w=3000, grid_latest_w=7743, orig_a=185, in_force_a=120)                    # latest 7,743 + 3,157 + 100 = 11,000 W
    gt(1, 85, grid_mean_w=3000, grid_latest_w=7744, orig_a=185, in_force_a=120)
    # every release that is not the import test ignores the latest sample (the owner's END, the bound, a measured end of charging, nothing lowered)
    gt(0, 80, owner=True, grid_mean_w=9000, grid_latest_w=13000)
    gt(0, 81, now_epoch=NOW + 7200, grid_mean_w=9000, grid_latest_w=13000)
    gt(0, 82, charging_over=True, grid_mean_w=9000, grid_latest_w=13000)
    gt(0, 84, in_force_a=185, grid_mean_w=9000, grid_latest_w=13000)
    gt(1, 86, ct_ok=False, grid_mean_w=9000, grid_latest_w=9000)
    g("gate", tokens(M.GateIn()), "1 86")  # the all-default gate input holds
    # end_trigger and tick
    base = _tick()
    g("end_trigger", base, "0")
    g("tick", base, "2 0 0 0")

    def tk(next_state, action, cause, gate_reason, **kw):
        t = _tick(**kw)
        g("tick", t, f"{next_state} {action} {cause} {gate_reason}")
        if kw.get("state", 2) in (1, 2):
            g("end_trigger", t, str(cause))
    tk(4, 1, 70, 80, owner_end=True)
    tk(4, 1, 71, 81, now_epoch=NOW + 7200)
    tk(2, 0, 0, 0, now_epoch=NOW + 7199)
    tk(4, 1, 71, 83, lease_age_s=21000)                                  # the 21000 s cap starts the end; the import test (passing here) releases it
    tk(3, 2, 71, 85, lease_age_s=21000, grid_mean_w=10000)               # Phase 2 fix A: ... and holds it when the import test fails
    tk(3, 2, 71, 86, lease_age_s=21000, ct_ok=False)
    tk(2, 0, 0, 0, lease_age_s=20999)
    tk(4, 1, 74, 83, time_trusted=False)
    tk(3, 2, 74, 85, time_trusted=False, now_epoch=NOW + 7200, grid_mean_w=10000)  # an untrusted clock never reaches the epoch bound
    tk(3, 2, 74, 85, time_trusted=False, now_epoch=NOW + 99999, grid_mean_w=10000, lease_age_s=20999)
    tk(4, 1, 71, 81, time_trusted=False, lease_age_s=21000)
    tk(3, 2, 71, 86, time_trusted=False, lease_age_s=21000, bound_s=NEVER, ct_ok=False)
    # FINDING 3: the untrusted clock is bounded by the lease's own bound, never the outer 21000 s cap alone (reviewer probe included)
    tk(4, 1, 71, 81, time_trusted=False, lease_age_s=7800, bound_s=7800)
    tk(3, 2, 74, 85, time_trusted=False, lease_age_s=7799, bound_s=7800, grid_mean_w=10000)
    tk(4, 1, 0, 81, state=3, time_trusted=False, lease_age_s=7800, bound_s=7800)
    tk(3, 2, 0, 85, state=3, time_trusted=False, lease_age_s=7799, bound_s=7800, grid_mean_w=10000)
    tk(4, 1, 0, 81, state=3, time_trusted=False, end_epoch=NOW - 3600, lease_age_s=20999, bound_s=7800, grid_mean_w=10000)  # the probe: was HOLD
    tk(4, 1, 71, 81, state=1, time_trusted=False, lease_age_s=7800, bound_s=7800)
    tk(4, 1, 71, 81, reboot_open=True, time_trusted=False, lease_age_s=300, bound_s=300, grid_mean_w=10000)  # an uptime bound of 300 s reached
    tk(3, 2, 73, 85, reboot_open=True, time_trusted=False, lease_age_s=299, bound_s=300, grid_mean_w=10000)
    tk(3, 2, 73, 85, reboot_open=True, lease_age_s=400, bound_s=300, grid_mean_w=10000)  # the clock is back: only the clock decides
    tk(4, 1, 71, 81, reboot_open=True, lease_age_s=400, bound_s=300, now_epoch=NOW + 7200)
    # Phase 2 fix A (G14): found open at boot with no trusted clock: no uptime bound. The end (END_REBOOT) goes through the import test: HOLD while the CT is
    # missing, stale or implausible or the import is high, restore on the tick where it passes (retried every tick), never on a timer
    tk(3, 2, 73, 86, reboot_open=True, time_trusted=False, lease_age_s=300, bound_s=NEVER, ct_ok=False)
    tk(3, 2, 73, 85, reboot_open=True, time_trusted=False, lease_age_s=300, bound_s=NEVER, grid_mean_w=10000)
    tk(3, 2, 73, 86, reboot_open=True, time_trusted=False, lease_age_s=300, bound_s=NEVER, grid_mean_w=30000)
    tk(4, 1, 73, 83, reboot_open=True, time_trusted=False, lease_age_s=300, bound_s=NEVER)
    tk(4, 1, 73, 83, reboot_open=True, time_trusted=False, lease_age_s=0, bound_s=NEVER)
    tk(3, 2, 71, 86, reboot_open=True, time_trusted=False, lease_age_s=21000, bound_s=NEVER, ct_ok=False)       # the 21000 s cap does not release it either
    tk(3, 2, 71, 85, reboot_open=True, time_trusted=False, lease_age_s=21000, bound_s=NEVER, grid_mean_w=10000)
    tk(3, 2, 71, 86, reboot_open=True, time_trusted=False, lease_age_s=0xFFFFFFFE, bound_s=NEVER, ct_ok=False)
    tk(4, 1, 71, 83, reboot_open=True, time_trusted=False, lease_age_s=21000, bound_s=NEVER)
    tk(4, 1, 70, 80, reboot_open=True, time_trusted=False, lease_age_s=300, bound_s=NEVER, owner_end=True, ct_ok=False)   # the owner's END stays ungated
    tk(4, 1, 71, 81, reboot_open=True, now_epoch=NOW + 7200, lease_age_s=300, bound_s=NEVER, ct_ok=False)               # the trusted clock at slot end releases
    tk(3, 2, 0, 85, state=3, lease_age_s=7800, bound_s=7800, grid_mean_w=10000)  # trusted, before slot end: still held
    tk(4, 1, 72, 83, verify_failed=True)
    tk(4, 1, 73, 83, reboot_open=True)
    tk(4, 1, 75, 83, telemetry_ok=False)
    tk(4, 1, 76, 83, soc_jump=True)
    tk(4, 1, 77, 83, plan_age_s=1201)
    tk(2, 0, 0, 0, plan_age_s=1200)
    tk(4, 1, 77, 83, plan_age_s=NEVER)
    # FINDING 1: target reached is an ordinary automatic end: restored only through the import test (or a MEASURED charging_over)
    tk(4, 1, 78, 83, target_reached=True)
    tk(4, 1, 78, 83, target_reached=True, grid_mean_w=9200)
    tk(3, 2, 78, 85, target_reached=True, grid_mean_w=9201)
    tk(3, 2, 78, 85, target_reached=True, grid_mean_w=10000, in_force_a=120)  # the reviewer's probe: was A_RESTORE, RESTORE_CHARGING_OVER
    tk(3, 2, 78, 85, target_reached=True, grid_mean_w=10000)
    tk(3, 2, 78, 86, target_reached=True, ct_ok=False)
    tk(3, 2, 78, 86, target_reached=True, grid_mean_w=30000)
    tk(4, 1, 78, 82, target_reached=True, charging_over=True, grid_mean_w=10000)
    tk(4, 1, 78, 84, target_reached=True, grid_mean_w=10000, in_force_a=185)
    tk(4, 1, 71, 81, target_reached=True, grid_mean_w=10000, now_epoch=NOW + 7200)  # the lease timer outranks it, and releases the hold
    # Phase 2 step A review (BLOCKER): an automatic end that lands on the tick of a sudden import step HOLDS (the import test judges the latest sample too);
    # the reviewer's probe: the mean 9,000 W passed, the latest 13,000 W was 2 kW over the ceiling, and the restore raised it again
    tk(3, 2, 78, 85, target_reached=True, grid_mean_w=9000, grid_latest_w=13000)
    tk(4, 1, 78, 83, target_reached=True, grid_mean_w=9000, grid_latest_w=9000)
    tk(4, 1, 78, 83, target_reached=True, grid_mean_w=9000, grid_latest_w=9200)
    tk(3, 2, 78, 85, target_reached=True, grid_mean_w=9000, grid_latest_w=9201)
    tk(3, 2, 77, 85, plan_age_s=1201, grid_mean_w=9000, grid_latest_w=13000)
    tk(3, 2, 75, 85, telemetry_ok=False, grid_mean_w=9000, grid_latest_w=13000)
    tk(3, 2, 72, 85, verify_failed=True, grid_mean_w=9000, grid_latest_w=13000)
    tk(3, 2, 0, 85, state=3, grid_mean_w=9000, grid_latest_w=13000)
    tk(4, 2, 0, 85, state=4, grid_mean_w=9000, grid_latest_w=13000)    # a restore already requested is held too (it stays RESTORING)
    tk(4, 1, 70, 80, owner_end=True, grid_mean_w=9000, grid_latest_w=13000)      # the owner's END, the bound and a measured end of charging are never gated
    tk(4, 1, 70, 80, state=4, owner_end=True, grid_mean_w=9000, grid_latest_w=13000)
    tk(4, 1, 71, 81, now_epoch=NOW + 7200, grid_mean_w=9000, grid_latest_w=13000)
    tk(4, 1, 78, 82, target_reached=True, charging_over=True, grid_mean_w=9000, grid_latest_w=13000)
    tk(4, 1, 78, 84, target_reached=True, in_force_a=185, grid_mean_w=9000, grid_latest_w=13000)
    tk(3, 2, 77, 85, plan_age_s=1201, target_reached=True, grid_mean_w=10000)  # a lost plan holds; the target does not release it
    tk(3, 2, 77, 85, plan_age_s=1201, grid_mean_w=10000)
    tk(3, 2, 77, 86, plan_age_s=1201, grid_mean_w=10000, ct_ok=False)
    tk(4, 1, 77, 83, plan_age_s=1201, grid_mean_w=13200, ceiling_w=15000)
    tk(3, 2, 77, 85, plan_age_s=1201, grid_mean_w=13201, ceiling_w=15000)
    tk(3, 2, 77, 85, plan_age_s=1201, grid_mean_w=2000, ceiling_w=3000)
    tk(4, 1, 77, 83, plan_age_s=1201, grid_mean_w=1200, ceiling_w=3000)
    tk(3, 2, 77, 86, plan_age_s=1201, grid_mean_w=30000)
    tk(4, 1, 77, 84, plan_age_s=1201, grid_mean_w=10000, in_force_a=185)
    tk(4, 1, 77, 82, plan_age_s=1201, grid_mean_w=10000, charging_over=True)
    tk(3, 2, 75, 85, telemetry_ok=False, grid_mean_w=10000)
    tk(3, 2, 74, 85, time_trusted=False, grid_mean_w=10000)
    tk(3, 2, 73, 85, reboot_open=True, grid_mean_w=10000)
    tk(3, 2, 72, 85, verify_failed=True, grid_mean_w=10000)
    tk(4, 1, 70, 80, owner_end=True, now_epoch=NOW + 7200, plan_age_s=NEVER, grid_mean_w=10000)
    tk(4, 1, 72, 83, verify_failed=True, reboot_open=True, grid_mean_w=9200)
    tk(3, 2, 73, 85, reboot_open=True, time_trusted=False, grid_mean_w=10000)
    tk(3, 2, 74, 85, time_trusted=False, telemetry_ok=False, grid_mean_w=10000)
    tk(3, 2, 75, 85, telemetry_ok=False, soc_jump=True, grid_mean_w=10000)
    tk(3, 2, 76, 85, soc_jump=True, plan_age_s=NEVER, grid_mean_w=10000)
    tk(3, 2, 77, 85, plan_age_s=NEVER, target_reached=False, grid_mean_w=10000)
    # HOLDING: the cause is the latched hold, the gate decides every tick
    tk(3, 2, 0, 85, state=3, grid_mean_w=10000)
    tk(3, 2, 0, 86, state=3, ct_ok=False)
    tk(4, 1, 70, 80, state=3, owner_end=True)
    tk(4, 1, 0, 81, state=3, now_epoch=NOW + 7200)
    tk(4, 1, 0, 82, state=3, charging_over=True)
    tk(4, 1, 0, 83, state=3, target_reached=True)
    tk(3, 2, 0, 85, state=3, target_reached=True, grid_mean_w=10000)  # a hold is not released by the SOC reaching the target
    tk(3, 2, 0, 86, state=3, target_reached=True, ct_ok=False)
    tk(4, 1, 0, 82, state=3, target_reached=True, charging_over=True, grid_mean_w=10000)
    tk(4, 1, 0, 83, state=3, grid_mean_w=9200)
    tk(3, 2, 0, 85, state=3, grid_mean_w=9201)
    tk(4, 1, 0, 81, state=3, time_trusted=False, lease_age_s=21000)
    tk(3, 2, 0, 86, state=3, time_trusted=False, lease_age_s=21000, bound_s=NEVER, ct_ok=False)
    tk(3, 2, 0, 85, state=3, time_trusted=True, lease_age_s=21000, grid_mean_w=10000)
    tk(3, 2, 0, 85, state=3, time_trusted=False, grid_mean_w=10000)
    tk(4, 1, 0, 84, state=3, in_force_a=185)
    # STARTING behaves as ACTIVE; the other states do nothing here
    tk(3, 2, 77, 85, state=1, plan_age_s=1201, grid_mean_w=10000)
    tk(2, 0, 0, 0, state=2)
    tk(1, 0, 0, 0, state=1)
    # RESTORING (the end is already committed: restore_requested): EVERY attempt is gated again, except the owner's END. Finding of the S3 review:
    # a restore retried after a comms failure, or found owed at boot after a power cut, used to be written with no import test at all
    tk(4, 1, 0, 83, state=4)                                                  # the import test passes: the restore is asked for
    tk(4, 1, 0, 83, state=4, grid_mean_w=9200)
    tk(4, 2, 0, 85, state=4, grid_mean_w=9201)                                # fails by one watt: HOLD, the state stays RESTORING, nothing is asked
    tk(4, 2, 0, 85, state=4, grid_mean_w=10000)
    tk(4, 2, 0, 86, state=4, ct_ok=False)                                     # no CT reading: HOLD
    tk(4, 2, 0, 86, state=4, grid_mean_w=30000)
    tk(4, 1, 70, 80, state=4, owner_end=True)                                 # the owner's END (durable cause) is never gated
    tk(4, 1, 70, 80, state=4, owner_end=True, grid_mean_w=10000)
    tk(4, 1, 70, 80, state=4, owner_end=True, ct_ok=False, now_epoch=NOW - 5, lease_age_s=0)
    tk(4, 1, 0, 81, state=4, now_epoch=NOW + 7200, grid_mean_w=10000)        # the bound (slot end + 10 min) releases a held restore
    tk(4, 2, 0, 85, state=4, now_epoch=NOW + 7199, grid_mean_w=10000)
    tk(4, 2, 0, 86, state=4, lease_age_s=21000, grid_mean_w=10000, ct_ok=False)               # Phase 2 fix A: the 21000 s cap is gated by the import test
    tk(4, 2, 0, 85, state=4, lease_age_s=21000, grid_mean_w=10000)
    tk(4, 1, 0, 83, state=4, lease_age_s=21000, grid_mean_w=9200)
    tk(4, 2, 0, 86, state=4, time_trusted=False, lease_age_s=0xFFFFFFFE, bound_s=NEVER, ct_ok=False)   # found open, no clock, any age: still held
    tk(4, 2, 0, 86, state=4, lease_age_s=20999, ct_ok=False)
    tk(4, 1, 0, 81, state=4, time_trusted=False, lease_age_s=7800, bound_s=7800, ct_ok=False)    # untrusted clock: the lease's own bound
    tk(4, 2, 0, 86, state=4, time_trusted=False, lease_age_s=7799, bound_s=7800, ct_ok=False)
    tk(4, 1, 0, 81, state=4, time_trusted=False, lease_age_s=300, bound_s=300, ct_ok=False)      # an uptime bound of 300 s reached
    tk(4, 2, 0, 86, state=4, time_trusted=False, lease_age_s=299, bound_s=300, ct_ok=False)
    tk(4, 2, 0, 86, state=4, time_trusted=False, lease_age_s=300, bound_s=NEVER, ct_ok=False)    # found open at boot, no clock: no uptime release, held (retried every tick)
    tk(4, 1, 0, 83, state=4, time_trusted=False, lease_age_s=300, bound_s=NEVER)
    tk(4, 1, 70, 80, state=4, time_trusted=False, lease_age_s=300, bound_s=NEVER, owner_end=True, ct_ok=False)
    tk(4, 1, 0, 82, state=4, charging_over=True, grid_mean_w=10000)           # MEASURED end of grid charging releases
    tk(4, 1, 0, 82, state=4, charging_over=True, ct_ok=False)
    tk(4, 1, 0, 84, state=4, in_force_a=185, ct_ok=False)                     # nothing lowered: nothing to hold
    tk(4, 1, 0, 83, state=4, in_force_a=120, grid_mean_w=7743)                # the rise of a deeper lowered value is in the test
    tk(4, 2, 0, 85, state=4, in_force_a=120, grid_mean_w=7744)
    tk(4, 1, 0, 83, state=4, ceiling_w=15000, grid_mean_w=13200)
    tk(4, 2, 0, 85, state=4, ceiling_w=15000, grid_mean_w=13201)
    # in RESTORING only the gate decides: the causes of an end (lost plan, telemetry, reboot, SOC, target) are not derived again
    tk(4, 2, 0, 85, state=4, target_reached=True, plan_age_s=1201, telemetry_ok=False, soc_jump=True, reboot_open=True, verify_failed=True, grid_mean_w=10000)
    tk(4, 1, 0, 83, state=4, target_reached=True, plan_age_s=1201, telemetry_ok=False, soc_jump=True, reboot_open=True, verify_failed=True)
    tk(0, 0, 0, 0, state=0)
    tk(0, 0, 0, 0, state=0, owner_end=True, reboot_open=True)
    tk(5, 0, 0, 0, state=5, owner_end=True)
    tk(6, 0, 0, 0, state=6, now_epoch=NOW + 99999)
    tk(7, 0, 0, 0, state=7)
    g("tick", tokens(M.TickIn()), "0 0 0 0")


def _sin(**kw):
    """The tokens of a StopIn: a healthy ACTIVE lease with every gate open, then the given fields replaced."""
    s = M.StopIn(state=0, lease_state=2, ending=False, bus_ok=True, ct_ok=True, time_trusted=True, bp_fresh=True, breach=False, forced_writes=0, cycles=0,
                 breach_ticks=0, ok_ticks=0, age_s=NEVER, charge_w=5000, import_w=12000, pre_import_w=12000, pre_a=120, in_force_a=120, ceiling_w=11000)
    for k, v in kw.items():
        if k not in s.__dataclass_fields__:
            raise KeyError(k)
        setattr(s, k, v)
    return tokens(s)


def _golden_stop():
    # ---- charging over: never at a trickle (< 20 A) and never while a stop is pending / in force / resuming ----
    for seen, low, fr, a, st, w in ((1, 3, 1, 120, 0, 1), (1, 2, 1, 120, 0, 0), (0, 3, 1, 120, 0, 0), (1, 3, 0, 120, 0, 0), (1, 255, 1, 120, 0, 1),
                                    (1, 3, 1, 19, 0, 0), (1, 3, 1, 20, 0, 1), (1, 3, 1, 5, 0, 0), (1, 3, 1, 10, 0, 0), (1, 3, 1, 15, 0, 0), (1, 3, 1, 0, 0, 0),
                                    (1, 3, 1, 120, 1, 0), (1, 3, 1, 120, 2, 0), (1, 3, 1, 120, 3, 1), (1, 3, 1, 120, 4, 0), (1, 3, 1, 120, 5, 0), (1, 3, 1, 120, 255, 0)):
        g("charging_over", [seen, low, fr, a, st], str(w))
    # FW3: the import test assumes the charger OFF while a stop is pending / in force / resuming (and for a state this firmware does not know), and for the 90 s
    # settle after ANY stop-surface write (a re-tick: the charger has not ramped, the 30 s mean does not show it yet)
    N_ = NEVER
    for a, st, since, w in ((150, 0, N_, 150), (150, 0, 90, 150), (150, 0, 89, 0), (150, 0, 0, 0), (150, 0, 91, 150), (150, 1, N_, 0), (150, 2, N_, 0), (150, 3, N_, 150),
                            (150, 3, 89, 0), (150, 3, 90, 150), (150, 4, N_, 0), (150, 4, 90, 0), (150, 4, 1000, 0), (0, 0, N_, 0), (120, 2, N_, 0), (120, 255, N_, 0),
                            (120, 5, N_, 0), (5, 0, N_, 5), (5, 0, 10, 0), (185, 1, 5, 0), (185, 3, 0xFFFFFFFE, 185)):
        g("restore_in_force", [a, st, since], str(w))
    # FW1: the tick keeps the charging-over trackers at zero in any state but NONE / AT_MINIMUM
    for st, w in ((0, 0), (1, 1), (2, 1), (3, 0), (4, 1), (5, 1), (6, 1), (7, 1), (255, 1)):
        g("stop_masks", [st], str(w))
    # FW5 / FW9: the standing owner alert (rec state, record unreadable, lease locked out)
    for rec, un, lk, w in ((0, 0, 0, 0), (1, 0, 0, 0), (2, 0, 0, 0), (0, 0, 1, 0), (1, 0, 1, 53), (2, 0, 1, 53), (255, 0, 1, 53), (0, 1, 0, 54), (0, 1, 1, 54),
                           (1, 1, 0, 54), (2, 1, 1, 54), (1, 1, 1, 54)):
        g("stop_alert", [rec, un, lk], str(w))
    # FW6: the lease is live for a stop only when it is open, trusted, not locked out and not ending (a held restore is still live)
    for toks, w in (([1, 1, 1, 0, 0, 0, 0], 1), ([0, 1, 1, 0, 0, 0, 0], 0), ([1, 0, 1, 0, 0, 0, 0], 0), ([1, 1, 0, 0, 0, 0, 0], 0), ([1, 1, 1, 1, 0, 0, 0], 0),
                    ([1, 1, 1, 0, 1, 0, 0], 0), ([1, 1, 1, 0, 0, 1, 0], 0), ([1, 1, 1, 0, 0, 1, 1], 1), ([1, 1, 1, 0, 0, 0, 1], 1), ([0, 1, 1, 0, 0, 1, 1], 0),
                    ([1, 1, 1, 1, 0, 1, 1], 0), ([1, 1, 1, 0, 1, 1, 1], 0)):
        g("stop_live", toks, str(w))
    for s_, w in ((0, "NONE"), (1, "NONE"), (2, "SUSPENDED"), (3, "AT_MINIMUM_NOT_SUSPENDED"), (4, "RESUMING"), (5, "NONE"), (255, "NONE")):
        g("stop_text", [s_], w)
    # ---- clock times and slot windows ----
    for x, w in ((0, "1 0"), (59, "1 59"), (60, "0 60"), (100, "1 60"), (1230, "1 750"), (1260, "0 780"), (2359, "1 1439"), (2360, "0 1440"), (2400, "0 1440"), (65535, "0 39335")):
        g("hhmm", [x], w)
    for s_, e, n, w in ((0, 400, 120, 1), (0, 400, 1, 0), (0, 400, 2, 1), (0, 400, 238, 1), (0, 400, 239, 0), (0, 400, 240, 0), (0, 400, 400, 0), (0, 400, 0, 0),
                        (2200, 200, 0, 1), (2200, 200, 1319, 0), (2200, 200, 1321, 0), (2200, 200, 1322, 1), (2200, 200, 118, 1), (2200, 200, 119, 0),
                        (600, 600, 600, 0), (600, 600, 700, 0), (100, 102, 61, 0), (100, 103, 62, 0), (100, 104, 62, 1), (100, 104, 61, 0)):
        g("slot_contains", [s_, e, n], str(w))
    # ---- the running slot (six times, six source words, the minute of the local day) ----
    A = [0, 400, 800, 1200, 1600, 2000]
    for tup, w in (((1, 1, 300, A, [0, 1, 0, 0, 0, 0]), "0 2"), ((0, 1, 300, A, [0, 1, 0, 0, 0, 0]), "2 0"), ((1, 0, 300, A, [0, 1, 0, 0, 0, 0]), "1 0"),
                   ((1, 1, 1440, A, [0, 1, 0, 0, 0, 0]), "1 0"), ((1, 1, 65535, A, [0, 1, 0, 0, 0, 0]), "1 0"), ((1, 1, 300, A, [0, 3, 0, 0, 0, 0]), "4 0"),
                   ((1, 1, 300, A, [0, 0, 0, 0, 0, 0]), "4 0"), ((1, 1, 300, A, [1, 0, 0, 0, 0, 0]), "4 0"), ((1, 1, 300, A, [0, 2, 0, 0, 0, 0]), "4 0"),
                   ((1, 1, 300, A, [0, 1, 0, 0, 0, 1]), "0 2"), ((1, 1, 300, A, [0, 65535, 0, 0, 0, 0]), "4 0"),
                   ((1, 1, 242, A, [0, 1, 0, 0, 0, 0]), "0 2"), ((1, 1, 241, A, [0, 1, 0, 0, 0, 0]), "4 0"), ((1, 1, 240, A, [0, 1, 0, 0, 0, 0]), "4 0"),
                   ((1, 1, 478, A, [0, 1, 0, 0, 0, 0]), "0 2"), ((1, 1, 479, A, [0, 1, 0, 0, 0, 0]), "4 0"),
                   ((1, 1, 300, [0, 600, 200, 1000, 1400, 1800], [1, 0, 1, 0, 0, 0]), "5 0"),
                   ((1, 1, 300, [0, 400, 800, 2400, 1600, 2000], [0, 1, 0, 0, 0, 0]), "3 0"), ((1, 1, 300, [0, 400, 800, 1200, 1600, 75], [0, 1, 0, 0, 0, 0]), "3 0"),
                   ((1, 1, 300, [0, 400, 800, 1200, 65535, 2000], [0, 1, 0, 0, 0, 0]), "3 0"),
                   ((1, 1, 1380, [100, 500, 900, 1300, 1700, 2100], [0, 0, 0, 0, 0, 1]), "0 6"), ((1, 1, 30, [100, 500, 900, 1300, 1700, 2100], [0, 0, 0, 0, 0, 1]), "0 6"),
                   ((1, 1, 59, [100, 500, 900, 1300, 1700, 2100], [0, 0, 0, 0, 0, 1]), "4 0"), ((1, 1, 1259, [100, 500, 900, 1300, 1700, 2100], [0, 0, 0, 0, 0, 1]), "4 0"),
                   ((1, 1, 300, [0, 400, 800, 1200, 1600, 2000], [1, 1, 1, 1, 1, 1]), "0 2")):
        ok, tr, now, tt, ss = tup
        g("pick_slot", [ok, tr, now] + tt + ss, w)
    g("pick_slot", [1, 1, 300] + [65535] * 12, "3 0")  # an unfilled table is refused
    # ---- the source write descriptor: exactly {0 over 1, 1 over 0} on slots 1..6 ----
    for slot, v, live, w in ((3, 0, 1, "1 3 0"), (3, 1, 0, "1 3 1"), (1, 0, 1, "1 1 0"), (6, 1, 0, "1 6 1"), (3, 0, 0, "0 0 0"), (3, 1, 1, "0 0 0"), (3, 0, 3, "0 0 0"),
                             (3, 2, 1, "0 0 0"), (3, 0, 65535, "0 0 0"), (0, 0, 1, "0 0 0"), (7, 0, 1, "0 0 0"), (255, 1, 0, "0 0 0"), (3, 3, 0, "0 0 0")):
        g("stop_write_op", [slot, v, live], w)
    # ---- the durable stop record (CRC-8, polynomial 0x07: values from an independent bitwise computation, check value 0xF4 for "123456789") ----
    for st, sl, sq, w in ((1, 3, 0, "1 3 1 0 0 198 1"), (2, 3, 0, "2 3 1 0 0 160 1"), (1, 1, 1, "1 1 1 0 1 147 1"), (2, 6, 255, "2 6 1 0 255 222 1"),
                          (0, 0, 0, "0 0 0 0 0 0 1"), (0, 9, 7, "0 0 0 0 7 21 1"), (1, 5, 9, "1 5 1 0 9 15 1"), (1, 0, 0, "1 0 1 0 0 189 0"), (2, 7, 0, "2 7 1 0 0 4 0"),
                          (3, 3, 0, "3 3 1 0 0 127 0")):
        g("stop_make", [st, sl, sq], w)
    for toks, w in (([1, 3, 1, 0, 0, 198], "1 198"), ([1, 3, 1, 0, 0, 197], "0 198"), ([2, 3, 1, 0, 0, 160], "1 160"), ([1, 3, 0, 0, 0, 0], "0 164"),
                    ([1, 3, 1, 1, 0, 0], "0 173"), ([0, 0, 0, 0, 7, 21], "1 21"), ([0, 0, 0, 0, 7, 0], "0 21"), ([4, 3, 1, 0, 0, 0], "0 108"),
                    ([1, 3, 257, 0, 0, 0], "0 208"), ([1, 3, 1, 256, 0, 0], "0 211")):
        g("stop_ok", toks, w)
    # ---- boot / restore classification of the live source word (record state, read ok, live, prior 1, ours 0) ----
    for rs, ok, live, w in ((0, 1, 0, "0"), (0, 0, 7, "0"), (1, 0, 0, "1"), (2, 0, 1, "1"), (1, 1, 0, "2"), (2, 1, 0, "2"), (1, 1, 1, "3"), (2, 1, 1, "3"), (1, 1, 3, "4"),
                            (2, 1, 5, "4"), (2, 1, 2, "4"), (1, 1, 65535, "4")):
        g("stop_boot", [rs, ok, live, 1, 0], w)
    for a, w in ((0, 100), (5, 121), (20, 485), (120, 2914), (150, 3642), (185, 4492)):
        g("stop_drop", [a], str(w))
    # ---- the suspend machine, one tick at a time: [action next_state breach_ticks ok_ticks reason] ----
    N = NEVER
    # trigger: two consecutive breach ticks at the floor, lease ACTIVE or HOLDING, bus / CT / battery / clock all good, fewer than 3 stops
    for kw, w in ((dict(breach=True, breach_ticks=0), "0 0 1 0 0"), (dict(breach=True, breach_ticks=1), "1 0 2 0 33"), (dict(breach=True, breach_ticks=255), "1 0 255 0 33"),
                  (dict(breach=False, breach_ticks=5), "0 0 0 0 0"), (dict(breach=True, breach_ticks=1, lease_state=3), "1 0 2 0 33"),
                  (dict(breach=True, breach_ticks=1, lease_state=4), "0 0 2 0 0"), (dict(breach=True, breach_ticks=1, lease_state=1), "0 0 2 0 0"),
                  (dict(breach=True, breach_ticks=1, lease_state=0), "0 0 2 0 0"), (dict(breach=True, breach_ticks=1, ending=True), "0 0 2 0 0"),
                  (dict(breach=True, breach_ticks=1, bus_ok=False), "0 0 2 0 0"), (dict(breach=True, breach_ticks=1, ct_ok=False), "0 0 2 0 0"),
                  (dict(breach=True, breach_ticks=1, bp_fresh=False), "0 0 2 0 0"), (dict(breach=True, breach_ticks=1, time_trusted=False), "0 0 2 0 0"),
                  (dict(breach=True, breach_ticks=1, cycles=2), "1 0 2 0 33"), (dict(breach=True, breach_ticks=1, cycles=3), "0 0 2 0 0"),
                  (dict(breach=True, breach_ticks=1, cycles=255), "0 0 2 0 0"), (dict(breach=True, breach_ticks=1, age_s=0), "1 0 2 0 33"),
                  (dict(breach=True, breach_ticks=1, forced_writes=3), "1 0 2 0 33"),
                  # FW8: never below 20 A (the verification would be vacuous) and never without a measured charge above 300 W to interrupt
                  (dict(breach=True, breach_ticks=1, in_force_a=19), "0 0 2 0 0"), (dict(breach=True, breach_ticks=1, in_force_a=20), "1 0 2 0 33"),
                  (dict(breach=True, breach_ticks=1, in_force_a=5), "0 0 2 0 0"), (dict(breach=True, breach_ticks=1, in_force_a=0), "0 0 2 0 0"),
                  (dict(breach=True, breach_ticks=1, charge_w=300), "0 0 2 0 0"), (dict(breach=True, breach_ticks=1, charge_w=301), "1 0 2 0 33"),
                  (dict(breach=True, breach_ticks=1, charge_w=0), "0 0 2 0 0"), (dict(breach=True, breach_ticks=1, charge_w=-4000), "0 0 2 0 0")):
        g("stop_decide", _sin(**kw), w)
    # at minimum (not suspended): retried no sooner than 300 s after the last stop-surface action; three quiet ticks clear it
    for kw, w in ((dict(state=3, breach=True, breach_ticks=1, age_s=299), "0 3 2 0 0"), (dict(state=3, breach=True, breach_ticks=1, age_s=300), "1 3 2 0 33"),
                  (dict(state=3, breach=True, breach_ticks=1, age_s=N), "1 3 2 0 33"), (dict(state=3, breach=True, breach_ticks=0, age_s=300), "0 3 1 0 0"),
                  (dict(state=3, breach=True, breach_ticks=1, age_s=300, cycles=3), "0 3 2 0 0"),
                  (dict(state=3, breach=False, ok_ticks=0), "0 3 0 1 0"), (dict(state=3, breach=False, ok_ticks=1), "0 3 0 2 0"), (dict(state=3, breach=False, ok_ticks=2), "0 0 0 0 0"),
                  (dict(state=3, breach=True, ok_ticks=2, breach_ticks=0, age_s=0), "0 3 1 0 0"),
                  (dict(state=3, breach=True, breach_ticks=1, age_s=300, in_force_a=15), "0 3 2 0 0"), (dict(state=3, breach=True, breach_ticks=1, age_s=300, in_force_a=20), "1 3 2 0 33"),
                  (dict(state=3, breach=True, breach_ticks=1, age_s=300, charge_w=300), "0 3 2 0 0"), (dict(state=3, breach=True, breach_ticks=1, age_s=300, charge_w=301), "1 3 2 0 33")):
        g("stop_decide", _sin(**kw), w)
    # pending: verified only with the charge power AND the import drop on three consecutive ticks within 90 s; unverified after 90 s -> undo
    P = dict(state=1, breach=False, ok_ticks=0, age_s=30, charge_w=100, import_w=8000, pre_import_w=12000, pre_a=120)
    for kw, w in ((dict(), "0 1 0 1 0"), (dict(ok_ticks=1), "0 1 0 2 0"), (dict(ok_ticks=2, age_s=45), "0 2 0 0 34"), (dict(ok_ticks=2, age_s=90), "0 2 0 0 34"),
                  (dict(ok_ticks=2, age_s=91), "2 1 0 3 36"), (dict(ok_ticks=0, age_s=89), "0 1 0 1 0"), (dict(ok_ticks=0, age_s=90), "2 1 0 1 36"),
                  (dict(ok_ticks=2, charge_w=301), "0 1 0 0 0"), (dict(ok_ticks=2, charge_w=300, age_s=45), "0 2 0 0 34"), (dict(ok_ticks=2, bp_fresh=False), "0 1 0 0 0"),
                  (dict(ok_ticks=2, ct_ok=False), "0 1 0 0 0"), (dict(ok_ticks=2, import_w=9086, age_s=45), "0 2 0 0 34"), (dict(ok_ticks=2, import_w=9087), "0 1 0 0 0"),
                  (dict(ok_ticks=2, pre_a=5, pre_import_w=12000, import_w=11879, age_s=45), "0 2 0 0 34"), (dict(ok_ticks=2, pre_a=5, import_w=11880), "0 1 0 0 0"),
                  (dict(ok_ticks=2, age_s=0xFFFFFFFE), "2 1 0 3 36"), (dict(age_s=0xFFFFFFFE), "2 1 0 1 36"),
                  # FW4: a pending state of UNKNOWN age (a record found at boot) is adopted (read, never undone unmeasured), whatever the measurements say
                  (dict(ok_ticks=2, age_s=N), "5 1 0 0 0"), (dict(age_s=N), "5 1 0 0 0"), (dict(age_s=N, ok_ticks=255, ct_ok=False, bp_fresh=False, bus_ok=False, time_trusted=False), "5 1 0 0 0"),
                  (dict(age_s=N, lease_state=3), "5 1 0 0 0"), (dict(age_s=N, lease_state=4), "0 1 0 0 0"), (dict(age_s=N, lease_state=1), "0 1 0 0 0"), (dict(age_s=N, ending=True), "0 1 0 0 0"),
                  (dict(age_s=N, charge_w=5000, import_w=12000), "5 1 0 0 0"),
                  (dict(ok_ticks=2, age_s=45, lease_state=4), "0 1 0 0 0"), (dict(ok_ticks=2, age_s=45, ending=True), "0 1 0 0 0"),
                  (dict(ok_ticks=2, age_s=45, lease_state=3), "0 2 0 0 34"), (dict(ok_ticks=2, age_s=200, lease_state=4), "0 1 0 0 0"),
                  (dict(ok_ticks=2, age_s=45, pre_import_w=-5000, import_w=-6000), "0 1 0 0 0"), (dict(ok_ticks=255, age_s=45), "0 2 0 0 34")):
        k = dict(P)
        k.update(kw)
        g("stop_decide", _sin(**k), w)
    # suspended: resume only after 300 s, three headroom ticks (import + the charger at the floor + 100 W <= the ceiling), fewer than 3 stops, budget not spent
    S = dict(state=2, breach=False, ok_ticks=2, age_s=300, cycles=1, import_w=5072, pre_import_w=12000, in_force_a=120, charge_w=0)
    for kw, w in ((dict(), "3 2 0 3 37"), (dict(import_w=5073), "0 2 0 0 0"), (dict(age_s=299), "0 2 0 3 0"), (dict(ok_ticks=1), "0 2 0 2 0"), (dict(ok_ticks=0), "0 2 0 1 0"),
                  (dict(cycles=3), "0 2 0 3 0"), (dict(cycles=2), "3 2 0 3 37"), (dict(forced_writes=3), "0 2 0 3 0"), (dict(forced_writes=2), "3 2 0 3 37"),
                  (dict(time_trusted=False), "0 2 0 3 0"), (dict(bus_ok=False), "0 2 0 3 0"), (dict(ct_ok=False), "0 2 0 0 0"),
                  (dict(in_force_a=5, import_w=10650), "3 2 0 3 37"), (dict(in_force_a=5, import_w=10658), "0 2 0 0 0"),
                  (dict(lease_state=4), "0 2 0 0 0"), (dict(ending=True), "0 2 0 0 0"), (dict(age_s=N), "3 2 0 3 37"),
                  # FW3: a resume only inside an ACTIVE lease: a hold is ended by the restore gate, which re-ticks the source first (the headroom is still counted)
                  (dict(lease_state=3), "0 2 0 3 0"), (dict(lease_state=3, ok_ticks=0), "0 2 0 1 0"),
                  # FW2: a suspension is re-verified on every tick: the charger running (above 300 W with fresh battery frames) on 3 consecutive ticks is an undo
                  (dict(charge_w=301, breach_ticks=0), "0 2 1 0 0"), (dict(charge_w=301, breach_ticks=1), "0 2 2 0 0"), (dict(charge_w=301, breach_ticks=2), "2 2 3 0 36"),
                  (dict(charge_w=301, breach_ticks=3), "2 2 4 0 36"), (dict(charge_w=301, breach_ticks=255), "2 2 255 0 36"), (dict(charge_w=300, breach_ticks=2), "3 2 0 3 37"),
                  (dict(charge_w=5000, breach_ticks=2), "2 2 3 0 36"), (dict(charge_w=5000, breach_ticks=2, lease_state=3), "2 2 3 0 36"),
                  (dict(charge_w=5000, breach_ticks=2, bp_fresh=False), "3 2 0 3 37"), (dict(charge_w=5000, breach_ticks=2, ending=True), "0 2 0 0 0"),
                  (dict(charge_w=5000, breach_ticks=2, lease_state=4), "0 2 0 0 0"), (dict(charge_w=5000, breach_ticks=2, lease_state=0), "0 2 0 0 0"),
                  (dict(charge_w=5000, breach_ticks=2, ct_ok=False, bus_ok=False, time_trusted=False), "2 2 3 0 36"), (dict(charge_w=-400, breach_ticks=2), "3 2 0 3 37"),
                  (dict(charge_w=5000, breach_ticks=2, age_s=0, ok_ticks=2), "2 2 3 0 36"), (dict(charge_w=5000, breach_ticks=1, ok_ticks=2), "0 2 2 0 0"),
                  (dict(charge_w=301, breach_ticks=2, cycles=3), "2 2 3 0 36")):
        k = dict(S)
        k.update(kw)
        g("stop_decide", _sin(**k), w)
    # resuming: back to NONE when the charge is seen (> 300 W) or after the 90 s watch; counts breaches meanwhile
    R = dict(state=4, breach=False, age_s=30, charge_w=100)
    for kw, w in ((dict(), "0 4 0 0 0"), (dict(charge_w=300), "0 4 0 0 0"), (dict(charge_w=301), "0 0 0 0 0"), (dict(age_s=89), "0 4 0 0 0"), (dict(age_s=90), "0 0 0 0 0"),
                  (dict(charge_w=5000, bp_fresh=False), "0 4 0 0 0"), (dict(breach=True, breach_ticks=3), "0 4 4 0 0"), (dict(breach=True, breach_ticks=3, charge_w=400), "0 0 4 0 0"),
                  (dict(lease_state=4, charge_w=400), "0 4 0 0 0"), (dict(ending=True, age_s=200), "0 4 0 0 0")):
        k = dict(R)
        k.update(kw)
        g("stop_decide", _sin(**k), w)
    for stt in (5, 6, 7, 255):
        g("stop_decide", _sin(state=stt, breach=True, breach_ticks=1), f"0 {stt} 0 0 0")


def _build_golden():
    _golden_scalars()
    _golden_states()
    _golden_records()
    _golden_boot()
    _golden_classify()
    _golden_start()
    _golden_plan()
    _golden_request()
    _golden_import()
    _golden_gate_tick()
    _golden_stop()


_build_golden()


# ------------------------------------------------------------------------------------------------------------------
# GENERATED
# ------------------------------------------------------------------------------------------------------------------
class Lcg:
    """64-bit LCG (Knuth MMIX constants); independent of the `random` module so the vectors never depend on the Python version."""

    def __init__(self, seed):
        self.s = (seed * 6364136223846793005 + 1442695040888963407) & 0xFFFFFFFFFFFFFFFF

    def next32(self):
        self.s = (self.s * 6364136223846793005 + 1442695040888963407) & 0xFFFFFFFFFFFFFFFF
        return (self.s >> 32) & 0xFFFFFFFF

    def below(self, n):
        return self.next32() % n

    def pick(self, seq):
        return seq[self.below(len(seq))]

    def chance(self, num, den):
        return self.below(den) < num


def _sweeps(kind, base_obj, values):
    """Vary every field of the base one at a time over its value list (plus the base itself)."""
    out = [tokens(base_obj)]
    names = list(base_obj.__dataclass_fields__)
    for k, f in enumerate(names):
        for v in values[f]:
            t = tokens(base_obj)
            t[k] = v
            out.append(t)
    return out


AMPS = [0, 1, 4, 5, 55, 59, 60, 65, 100, 115, 119, 120, 121, 125, 130, 140, 145, 149, 150, 155, 170, 175, 180, 183, 184, 185, 186, 190, 255, 65535]
SMALL_AMPS = [0, 60, 100, 120, 125, 150, 175, 180, 185]
SECS = [0, 1, 89, 90, 91, 599, 600, 601, 1199, 1200, 1201, 3599, 3600, 3601, 20999, 21000, 21001, 0x7FFFFFFF, 0xFFFFFFFE, NEVER]
EPOCHS = [0, 1, NOW - 1, NOW, NOW + 1, NOW + 3599, NOW + 3600, NOW + 3601, NOW + 7199, NOW + 7200, NOW + 7201, NOW + 9000, NOW + 20400,
          NOW + 20401, 0x7FFFFFFF, 0xFFFFFFFE, 0xFFFFFFFF]
WATTS = [-65536, -30001, -30000, -29999, -1, 0, 1, 1700, 2000, 7743, 7744, 9199, 9200, 9201, 10899, 10900, 10901, 11000, 11001, 14999, 15000,
         29999, 30000, 30001]
CEILS = [0, 1, 2999, 3000, 10999, 11000, 11001, 14999, 15000, 15001, 0xFFFFFFFF]
SMALL = [0, 1, 2, 3, 7, 8, 11, 12, 50, 97, 98, 99, 100, 101, 255]
BOOLS = [0, 1]

REQUEST_VALUES = {
    "lease_state": [0, 1, 3, 4, 5, 6, 7, 255], "src": [1, 2, 255], "request_a": AMPS, "orig_a": AMPS, "v_a": AMPS, "max_a": AMPS,
    "floor_a": AMPS, "plan_ceiling_a": AMPS, "plan_floor_a": AMPS, "reg210_fresh": [0], "reg210_a": AMPS, "time_trusted": [0],
    "soc_fresh": [0], "bus_ok": [0], "plan_age_s": SECS, "plan_seq": [0, 1, 8, 9, 10, 11, 0xFFFFFFFE, NEVER],
    "last_eval_seq": [0, 8, 9, 10, 11, NEVER], "since_last_write_s": SECS, "ordinary_writes": [0, 1, 7, 8, 9, 11, 255],
    "forced_writes": [0, 1, 2, 3, 4, 255], "now_epoch": EPOCHS, "aim_epoch": EPOCHS, "soc": SMALL, "target_soc": SMALL,
}
TICK_VALUES = {
    "state": [0, 1, 3, 4, 5, 6, 7, 255], "owner_end": [1], "reboot_open": [1], "time_trusted": [0], "now_epoch": EPOCHS, "end_epoch": EPOCHS,
    "lease_age_s": SECS, "plan_age_s": SECS, "telemetry_ok": [0], "soc_jump": [1], "target_reached": [1], "charging_over": [1],
    "verify_failed": [1], "ct_ok": [0], "grid_mean_w": WATTS, "grid_latest_w": WATTS, "ceiling_w": CEILS, "orig_a": AMPS, "in_force_a": AMPS, "bound_s": SECS,
}
GATE_VALUES = {
    "owner": [1], "charging_over": [1], "time_trusted": [0], "now_epoch": EPOCHS, "end_epoch": EPOCHS, "lease_age_s": SECS, "ct_ok": [0],
    "grid_mean_w": WATTS, "grid_latest_w": WATTS, "ceiling_w": CEILS, "orig_a": AMPS, "in_force_a": AMPS, "bound_s": SECS,
}
START_VALUES = {f: ([0] if f != "reg230_a" else AMPS) for f in M.StartIn.__dataclass_fields__}
START_VALUES.update({"other_lease_or_owed": [1], "gentle_restore_owed": [1], "inverter_fault": [1]})
PLAN_VALUES = {
    "target_soc": [0, 1, 99, 100, 101, 255], "aim_epoch": EPOCHS, "window_end_epoch": EPOCHS, "ceiling_a": AMPS, "floor_a": AMPS,
    "request_a": AMPS, "seq": [0, 1, 4, 5, 6, NEVER], "import_ceiling_w": CEILS + [18999, 19000, 19001], "time_trusted": [0], "now_epoch": EPOCHS,
    "last_seq": [0, 3, 4, 5, NEVER], "latched_window_end": EPOCHS + [NOW + 8879, NOW + 8880, NOW + 9120, NOW + 9121],
    "supply_cap_w": [0, 2999, 3000, 3001, 5000, 10999, 11000, 11001, 12000, 15000, 18999, 19000, 19001, 65535, 0xFFFFFFFF],
}


def _pick_request(rnd):
    r = M.golden_request()
    base = tokens(r)
    names = list(M.RequestIn.__dataclass_fields__)
    t = list(base)
    # biased: most fields stay near the good base so many cases reach the later rules
    pools = {
        "lease_state": [2, 2, 2, 2, 2, 2, 2, 2, 2, 0, 1, 3, 4, 5, 6], "src": [0, 0, 0, 1], "request_a": AMPS + list(range(100, 190, 5)) * 2,
        "orig_a": [185, 185, 185, 150, 120, 0, 190], "v_a": list(range(100, 195, 5)) + [185] * 8, "max_a": [185, 185, 185, 170, 150, 0],
        "floor_a": [0, 0, 0, 60, 100, 130], "plan_ceiling_a": [0, 0, 0, 0, 165, 120, 100], "plan_floor_a": [0, 0, 0, 0, 130, 60],
        "reg210_fresh": [1, 1, 1, 1, 0], "reg210_a": [185, 185, 185, 183, 150, 120, 0], "time_trusted": [1, 1, 1, 1, 0],
        "soc_fresh": [1, 1, 1, 1, 0], "bus_ok": [1, 1, 1, 1, 0], "plan_age_s": [0, 100, 1200, 1201, NEVER], "plan_seq": [8, 9, 10, 10, 11],
        "last_eval_seq": [9, 9, 9, 10, NEVER], "since_last_write_s": [0, 89, 90, 599, 600, 700, 700, 700, NEVER],
        "ordinary_writes": [0, 2, 2, 7, 8, 9], "forced_writes": [0, 0, 0, 2, 3, 4], "now_epoch": [NOW, NOW, NOW + 3600, NOW + 7200],
        "aim_epoch": [NOW + 7200] * 4 + [NOW + 3600, NOW + 3601, NOW, NOW + 100], "soc": [0, 50, 50, 90, 95, 96, 97, 98, 99, 100],
        "target_soc": [100, 100, 100, 80, 99],
    }
    for k, f in enumerate(names):
        if rnd.chance(2, 3):
            t[k] = rnd.pick(pools[f])
    return t


def _pick_tick(rnd, state_pool=(2, 2, 2, 1, 3, 3, 4, 0, 5, 6)):
    t = tokens(M.golden_tick())
    names = list(M.TickIn.__dataclass_fields__)
    pools = {
        "state": list(state_pool), "owner_end": [0] * 9 + [1], "reboot_open": [0] * 9 + [1], "time_trusted": [1, 1, 1, 0],
        "now_epoch": [NOW, NOW, NOW + 7199, NOW + 7200, NOW + 7201, NOW + 99999], "end_epoch": [NOW + 7200] * 3 + [NOW, NOW + 600, NEVER],
        "lease_age_s": [0, 600, 7200, 20999, 21000, 30000], "plan_age_s": [0, 100, 1200, 1201, NEVER],
        "telemetry_ok": [1, 1, 1, 0], "soc_jump": [0] * 9 + [1], "target_reached": [0] * 9 + [1], "charging_over": [0] * 7 + [1] * 3,
        "verify_failed": [0] * 9 + [1], "ct_ok": [1, 1, 1, 0], "grid_mean_w": [-3000, 0, 2000, 7743, 9200, 9201, 10000, 10900, 11000, 12000, 29999, 30000],
        "grid_latest_w": [-3000, 0, 2000, 7743, 9200, 9201, 10000, 10900, 11000, 12000, 13000, 14000, 29999, 30000],
        "ceiling_w": [11000, 11000, 11000, 3000, 15000], "orig_a": [185, 185, 185, 150, 120, 0], "in_force_a": [60, 120, 150, 150, 175, 185, 190],
        "bound_s": [300, 7800, 7800, 21000, 21000, 600, 0, NEVER],
    }
    for k, f in enumerate(names):
        if rnd.chance(3, 4):
            t[k] = rnd.pick(pools[f])
    return t


def _generated():
    out = []  # (name, tokens)
    add = lambda name, t: out.append((name, list(t)))  # noqa: E731

    # small enumerations, exhaustive
    for s in range(0, 9):
        for e in range(0, 14):
            add("transition", [s, e])
    for s in range(0, 9):
        add("status", [s])
    for c in range(0, 100):
        add("reason_name", [c])
    for a in range(0, 200):
        add("floor5", [a])
        add("charger", [a])
    for a in (0, 5, 60, 65535, 65530):
        add("floor5", [a])
        add("charger", [a])
    for p in (0, 100, 5000, 11000, 15000, NEVER):
        add("latch", [p])
    for p in range(0, 110, 3):
        for n in range(0, 110, 3):
            add("soc_jump", [p, n])
    for p, n in ((250, 255), (255, 250), (100, 106), (100, 101), (0, 100), (0, 101)):
        add("soc_jump", [p, n])
    for s in (0, 1, 50, 60, 100, 120, 130, 150, 185):
        for p in (0, 1, 50, 60, 100, 119, 120, 121, 130, 150, 185):
            add("eff_floor", [s, p])
    for s in list(range(0, 200)) + [65530, 65535]:
        add("prot_floor", [s])
    for m in (0, 150, 170, 185, 200):
        for o in (0, 120, 150, 185, 190):
            for r in (0, 119, 120, 150, 183, 185, 200):
                for p in (0, 100, 120, 165, 167, 185, 200):
                    add("eff_ceiling", [m, o, r, p])
    now_vals = [0, 1, 90000, 90001, 0xFFFFFFFF, 0xFFFFFFF0, 5, 100000]
    for n in now_vals:
        for la in (0, 1, 5, 10000, 0xFFFFFFF0, 0xFFFFFFFF, 6):
            for mx in (0, 90000):
                add("fresh", [n, la, mx])
    for ok in BOOLS:
        for live in (0, 60, 148, 150, 160, 175, 185, 65535):
            for ev in ([185, 175, 150, 0], [185, 185, 185, 0], [185, 175, 150, 148], [120, 100, 60, 0], [185, 150, 150, 150], [0, 0, 0, 0],
                       [185, 175, 175, 175], [185, 180, 185, 185]):
                add("classify", [ok, live] + ev)
    for op in range(0, 5):
        for e in ([185, 175, 150, 0], [185, 185, 185, 0], [120, 60, 60, 148], [0, 0, 0, 0]):
            for arg in (0, 148, 150, 65535):
                add("ev", [op] + e + [arg])
    for act in BOOLS:
        for rr in BOOLS:
            for e in ([185, 175, 150, 0], [185, 185, 185, 148], [0, 0, 0, 0], [65535, 65535, 65535, 65535]):
                add("make_record", [1000100, act, rr] + e + [3, 77])
                add("make_record", [0xFFFFFFFF, act, rr] + e + [255, 255])
    for ok in BOOLS:
        for rb in (0, 60, 148, 150, 152, 185, 65535):
            for p in (60, 150, 185):
                add("verify", [ok, rb, p])
                for v2 in (60, 150, 185):
                    add("prewrite", [ok, rb, v2, p])
            for o in (120, 150, 185):
                for pr in (0, 1, 2, 255):
                    add("restore_verify", [ok, rb, o, pr])
    for m in (MAGIC, MAGIC + 1, MAGIC ^ 0x80000000, 0, 0xFFFFFFFF):
        for s in (0, 1, 2, 3, 4, 127, 128, 255):
            add("marker", [m, s])
    for ml in range(0, 5):
        for mg in (MAGIC, MAGIC ^ 1):
            for ms in (0, 1, 2, 3, 255):
                for dl in range(0, 5):
                    for ds in (0, 1, 2, 3, 4, 5, 6, 7, 8):
                        for ro in BOOLS:
                            add("boot", [ml, mg, ms, dl, ds, ro])
    # start: every combination of the nine booleans, with every original value class
    names = list(M.StartIn.__dataclass_fields__)
    bidx = [k for k, f in enumerate(names) if f != "reg230_a" and f != "plan_valid"]
    for mask in range(1 << len(bidx)):
        for a in (0, 119, 120, 123, 150, 185, 190):
            for pv in BOOLS:
                if (mask + a + pv) % 3 != 0 and a not in (185, 0):
                    continue
                t = [0] * len(names)
                for j, k in enumerate(bidx):
                    t[k] = (mask >> j) & 1
                t[names.index("reg230_a")] = a
                t[names.index("plan_valid")] = pv
                add("start", t)
    for t in _sweeps("StartIn", M.golden_start(), START_VALUES):
        add("start", t)
    # sweeps around the good bases
    for t in _sweeps("PlanIn", M.golden_plan(), PLAN_VALUES):
        add("plan", t)
    for t in _sweeps("RequestIn", M.golden_request(), REQUEST_VALUES):
        add("request", t)
    for src in (0, 1):
        for t in _sweeps("RequestIn", with_(M.golden_request(), src=src, v_a=140, request_a=120, since_last_write_s=600), REQUEST_VALUES):
            add("request", t)
    for t in _sweeps("TickIn", M.golden_tick(), TICK_VALUES):
        add("tick", t)
        add("end_trigger", t)
    for st in (1, 3, 4):
        for t in _sweeps("TickIn", with_(M.golden_tick(), state=st, plan_age_s=1201), TICK_VALUES):
            add("tick", t)
    gate_base = M.GateIn(time_trusted=True, now_epoch=NOW, end_epoch=NOW + 7200, lease_age_s=600, ct_ok=True, grid_mean_w=10000, grid_latest_w=10000,
                         ceiling_w=11000, orig_a=185, in_force_a=150)
    for t in _sweeps("GateIn", gate_base, GATE_VALUES):
        add("gate", t)
    # the import test judges max(mean, latest): every pair around the edge, with every kind of release around it (Phase 2 step A review)
    for m in (-3000, 5000, 9000, 9200, 10900):
        for la in (-30000, 0, 5000, 9000, 9200, 9201, 10900, 11000, 11501, 13000, 29999, 30000):
            for o, fo in ((185, 150), (185, 120), (185, 185), (120, 60)):
                for extra in ({}, {"owner": True}, {"charging_over": True}, {"now_epoch": NOW + 7200}, {"ct_ok": False}):
                    add("gate", tokens(with_(gate_base, grid_mean_w=m, grid_latest_w=la, orig_a=o, in_force_a=fo, **extra)))
    # ct / import
    for ok in BOOLS:
        for m in WATTS:
            add("ct_plausible", [ok, m])
            for c in CEILS:
                for o, fo in ((185, 150), (185, 185), (185, 120), (185, 60), (150, 185), (120, 60), (0, 0), (120, 120)):
                    add("import_ok", [ok, m, c, o, fo])
    for ok in BOOLS:
        for m in WATTS:
            for la in (m, 0, 14000, 29999, 30000, -30000):
                for c in (3000, 11000, 15000):
                    for v in (60, 65, 120, 125, 175, 185):
                        for f in (60, 120):
                            for fw in (0, 2, 3):
                                add("import_protect", [ok, m, la, c, v, f, fw, NEVER, 0])
    for m in (11000, 11050, 11101, 12000, 14000):
        for v in (120, 125, 140, 150, 185):
            for fw in (0, 2, 3):
                for sn in (0, 89, 90, NEVER):
                    for dr in (0, 972, 1943, 5000):
                        add("import_protect", [1, m, m, 11000, v, 120, fw, sn, dr])
    for ex in (-5, 0, 1, 49, 50, 100, 499, 500, 501, 1000, 2000, 3000, 5000, 9000, 30000):
        for v in AMPS:
            for f in (60, 120):
                add("decrease", [ex, v, f])
    for ct in WATTS:
        for ok in BOOLS:
            for ca in (-1, 0, 1, 2000, 5000, 5100, 11999, 12000, 65535):
                add("import_latest", [ct, ok, ca])
    for a in AMPS:
        for b in AMPS:
            add("drop", [a, b])
    for tr in BOOLS:
        for now in EPOCHS:
            for end in (0, NOW + 7200, 0xFFFFFFFF):
                for age in (0, 20999, 21000, NEVER):
                    for bs in (0, 300, 7800, 21000, NEVER):
                        add("bound", [tr, now, end, age, bs])
                        add("slot_end", [tr, now, end, age, bs])
    for st in (0, 1, 1000, NOW, 0xFFFFFFFE, 0xFFFFFFFF):
        for en in (0, 1, 1000, 1001, 8800, NOW + 7200, 21000, 21001, 0xFFFFFFFF):
            add("lease_bound", [st, en])
    for d in (-1, 0, 1, 299, 300, 20999, 21000, 21001, 40000):
        add("lease_bound", [1000, 1000 + d])
    for a in SECS:
        add("plan_lost", [a])
    for v in range(0, 261):
        for o in (0, 100, 115, 120, 123, 125, 150, 180, 185, 190, 65535):
            add("write_op", [v, o])
    # records: every single-byte corruption of a good image, truncations, random images
    img = list(M.encode(M.make_record(1000100, True, False, M.Evidence(185, 175, 150, 0), 2, 1)))
    add("decode", [16] + img)
    for pos in range(16):
        for val in (0, 1, 2, 5, 55, 60, 110, 120, 128, 177, 186, 190, 255):
            bad = list(img)
            bad[pos] = val
            add("decode", [16] + bad)
    for n in (0, 1, 3, 15, 17, 18, 32, 64):
        add("decode", [n] + (img * 5)[:n])
    rnd = Lcg(20261202)
    for _ in range(600):
        add("decode", [16] + [rnd.next32() & 0xFF for _ in range(16)])
    for _ in range(300):
        d = M.make_record(rnd.pick([0, 1, 1000100, 0xFFFFFFFF]), rnd.chance(1, 2), rnd.chance(1, 2),
                          M.Evidence(rnd.pick([0, 100, 120, 185, 190]), rnd.pick([0, 55, 60, 120, 175, 185]), rnd.pick([0, 60, 150, 185, 190]),
                                     rnd.pick([0, 148, 65535])), rnd.pick([0, 11, 12]), rnd.pick([0, 1, 88, 89]))
        add("validate", tokens(d))
        add("encode", tokens(d))
    # random fuzz
    for _ in range(14000):
        add("request", _pick_request(rnd))
    for _ in range(9000):
        add("tick", _pick_tick(rnd))
        add("end_trigger", _pick_tick(rnd))
    for _ in range(2500):
        t = _pick_tick(rnd, state_pool=(2, 3, 3, 1))
        g_ = M.GateIn(owner=bool(t[1]), charging_over=bool(t[11]), time_trusted=bool(t[3]), now_epoch=t[4], end_epoch=t[5], lease_age_s=t[6],
                      ct_ok=bool(t[13]), grid_mean_w=t[14], grid_latest_w=t[15], ceiling_w=t[16], orig_a=t[17], in_force_a=t[18], bound_s=t[19])
        add("gate", tokens(g_))
    for _ in range(1500):
        t = tokens(M.golden_plan())
        for k, f in enumerate(M.PlanIn.__dataclass_fields__):
            if rnd.chance(1, 3):
                t[k] = rnd.pick(PLAN_VALUES[f] + [t[k]] * 4)
        add("plan", t)
    # ---- Phase 3a: the suspend machine, the running slot, the stop record, charging over ----
    for seen in BOOLS:
        for low in (0, 1, 2, 3, 4, 255):
            for fr in BOOLS:
                for a in (0, 5, 10, 15, 19, 20, 21, 25, 60, 119, 120, 185, 65535):
                    for st in range(0, 8):
                        add("charging_over", [seen, low, fr, a, st])
    for a in AMPS:
        for st in list(range(0, 8)) + [255]:
            for since in (0, 1, 89, 90, 91, 3600, 0xFFFFFFFE, NEVER):
                add("restore_in_force", [a, st, since])
    for st in list(range(0, 10)) + [127, 255]:
        add("stop_masks", [st])
    for rec in (0, 1, 2, 3, 255):
        for un in BOOLS:
            for lk in BOOLS:
                add("stop_alert", [rec, un, lk])
    for bits in range(128):
        add("stop_live", [(bits >> k) & 1 for k in range(7)])
    for s_ in list(range(0, 10)) + [255]:
        add("stop_text", [s_])
    for x in list(range(0, 2500, 7)) + [59, 60, 99, 100, 159, 160, 2359, 2360, 2400, 2459, 2500, 65535]:
        add("hhmm", [x])
    HH = (0, 30, 59, 100, 159, 200, 400, 1200, 2200, 2358, 2359)
    for s_ in HH:
        for e in HH:
            for n in (0, 1, 2, 3, 58, 59, 60, 61, 118, 119, 120, 121, 238, 239, 240, 241, 600, 1318, 1319, 1320, 1321, 1322, 1437, 1438, 1439):
                add("slot_contains", [s_, e, n])
    rnd = Lcg(20261206)
    for _ in range(3500):
        tt = rnd.pick([[0, 400, 800, 1200, 1600, 2000], [100, 500, 900, 1300, 1700, 2100], [2200, 200, 600, 1000, 1400, 1800], [0, 600, 200, 1000, 1400, 1800],
                       [rnd.pick(HH) for _ in range(6)], [rnd.pick(HH + (2400, 75, 65535)) for _ in range(6)]])
        ss = [rnd.pick([0, 1, 1, 1, 3, 2, 65535]) for _ in range(6)]
        add("pick_slot", [rnd.pick([1, 1, 1, 1, 0]), rnd.pick([1, 1, 1, 0]), rnd.pick([0, 1, 59, 60, 119, 120, 300, 301, 479, 480, 1380, 1439, 1440, 65535] + [rnd.below(1440)] * 8)] + tt + ss)
    for slot in range(0, 9):
        for v in (0, 1, 2, 255, 65535):
            for live in (0, 1, 2, 3, 65535):
                add("stop_write_op", [slot, v, live])
    for st in range(0, 5):
        for sl in range(0, 9):
            for sq in (0, 1, 255):
                add("stop_make", [st, sl, sq])
    img = [1, 3, 1, 0, 0, 198]
    add("stop_ok", img)
    # a record with a CORRECT checksum and every combination of state, slot, prior and ours: only the shape rules (a cleared record is all zero; a live record
    # names a slot 1..6 and carries exactly the prior 1 and ours 0) can refuse it
    for st_ in range(0, 4):
        for sl_ in (0, 1, 2, 6, 7):
            for pr_ in (0, 1, 2):
                for ou_ in (0, 1, 2):
                    t_ = [st_, sl_, pr_, ou_, 5, 0]
                    t_[5] = M.stop_crc(build("StopRec", t_))
                    add("stop_ok", t_)
    for pos in range(6):
        for val in (0, 1, 2, 3, 4, 5, 6, 7, 127, 128, 197, 198, 255):
            bad = list(img)
            bad[pos] = val
            add("stop_ok", bad)
    for _ in range(300):
        d = M.make_stop_record(rnd.pick([0, 1, 2, 3, 255]), rnd.pick([0, 1, 3, 6, 7]), rnd.pick([0, 9, 255]))
        t = tokens(d)
        if rnd.chance(1, 3):
            t[rnd.below(6)] = rnd.pick([0, 1, 2, 255, 256, 257, 512, 65535])
        add("stop_ok", t)
    for rs in (0, 1, 2, 3, 255):
        for ok in BOOLS:
            for live in (0, 1, 2, 3, 5, 65535):
                for prior, ours in ((1, 0), (0, 1), (1, 1), (0, 0)):
                    add("stop_boot", [rs, ok, live, prior, ours])
    for a in AMPS:
        add("stop_drop", [a])
    STOP_VALUES = {
        "state": [0, 1, 2, 3, 4, 5, 6, 255], "lease_state": [0, 1, 3, 4, 5, 6, 7, 255], "ending": [0, 1], "bus_ok": [0, 1], "ct_ok": [0, 1], "time_trusted": [0, 1],
        "bp_fresh": [0, 1], "breach": [0, 1], "forced_writes": [0, 1, 2, 3, 4, 255], "cycles": [0, 1, 2, 3, 4, 255], "breach_ticks": [0, 1, 2, 3, 254, 255],
        "ok_ticks": [0, 1, 2, 3, 4, 254, 255], "age_s": [0, 1, 45, 89, 90, 91, 299, 300, 301, 0x7FFFFFFF, 0xFFFFFFFE, NEVER],
        "charge_w": [-30000, -1, 0, 1, 299, 300, 301, 5000, 30000], "import_w": WATTS, "pre_import_w": WATTS, "pre_a": AMPS, "in_force_a": AMPS + [19, 20], "ceiling_w": CEILS,
    }
    bases = [
        dict(state=0, breach=True, breach_ticks=1), dict(state=1, ok_ticks=2, age_s=45, charge_w=100, import_w=8000, pre_import_w=12000, pre_a=120),
        dict(state=2, ok_ticks=2, age_s=300, cycles=1, import_w=4000), dict(state=3, breach=True, breach_ticks=1, age_s=300, cycles=1),
        dict(state=4, age_s=30, charge_w=100), dict(state=1, age_s=NEVER, ok_ticks=0, charge_w=100, import_w=8000, pre_import_w=12000, pre_a=120),
        dict(state=2, ok_ticks=2, age_s=300, cycles=1, import_w=4000, charge_w=5000, breach_ticks=2), dict(state=2, ok_ticks=2, age_s=300, cycles=1, import_w=4000, charge_w=0),
        dict(state=2, ok_ticks=2, age_s=300, cycles=1, import_w=4000, charge_w=0, lease_state=3),
    ]
    for b in bases:
        base = _sin(**b)
        names = list(M.StopIn.__dataclass_fields__)
        add("stop_decide", base)
        for k, f in enumerate(names):
            for v in STOP_VALUES[f]:
                t = list(base)
                t[k] = v
                add("stop_decide", t)
    for _ in range(9000):
        b = _sin(**rnd.pick(bases))
        for k, f in enumerate(M.StopIn.__dataclass_fields__):
            if rnd.chance(1, 3):
                b[k] = rnd.pick(STOP_VALUES[f])
        add("stop_decide", b)
    return out



def generated_cases():
    """[(input line, expected line)] with the expected line from the model."""
    return [(line(n, t), model_result(n, t)) for n, t in _generated()]


# ------------------------------------------------------------------------------------------------------------------
# Trajectories: closed-loop watchdog ticks driven by the model (inputs adversarial; the lease state is the model's own)
# ------------------------------------------------------------------------------------------------------------------
TICK_S = 15


def trajectory(seed, hostile=False):
    """One lease from the first watchdog tick to the end of its restore: adversarial inputs (clock, telemetry, CT, plan arrivals,
    owner END, a reboot with an open lease) around the model's own state. Returns (ticks, facts): ticks = [(tokens, TickOut)];
    facts carry what the properties need (the lease's absolute bound, the first tick that requested a restore, the first tick
    at which the lease's slot end (the one ungated release) was reached, the final state)."""
    rnd = Lcg(seed)
    o_a = 185
    in_force = rnd.pick([60, 120, 150] if hostile else [60, 120, 150, 175, 185, 185])
    t0 = NOW + rnd.below(1000)
    window = rnd.pick([1800, 3600, 7200, 18000, 20400])
    end_epoch = t0 + window + M.kHoldGraceS
    state = M.LS_ACTIVE
    clock_ok = rnd.chance(1, 2) if hostile else rnd.chance(3, 4)
    ct_ok = not (hostile and rnd.chance(1, 2))
    ha_down = rnd.chance(1, 2) if hostile else rnd.chance(1, 3)
    last_plan_k = 0 if not ha_down else None
    # found_open: a reboot found the lease open (RAM lost: no START reading); it has no uptime bound (kNever) and lease_age counts from boot.
    # Otherwise the lease started at t0 with a trusted clock: its bound is end - start, counted by the uptime clock.
    found_open = rnd.chance(1, 5)
    if found_open:
        end_epoch = t0 + rnd.pick([-600, -1, 0, 1, 200, 900, 3600, 7200, 20400])
    bound_s = M.lease_bound_s(0 if found_open else t0, end_epoch)
    reboot_open = found_open
    ticks = []
    restoring_since = None
    first_restore_tick = None
    bound_tick = None
    owner_cause = False      # the end's durable cause is the owner's END (the firmware keeps it in last_reason): it stays set while RESTORING
    n_restoring_hold = 0     # ticks that HELD a restore already requested (the import test failed in RESTORING)
    for k in range(0, 4000):
        age = k * TICK_S
        now = t0 + age
        if not hostile:
            if rnd.chance(1, 25):
                clock_ok = not clock_ok
            if rnd.chance(1, 20):
                ct_ok = not ct_ok
            if rnd.chance(1, 200):
                ha_down = not ha_down
        if k % 20 == 0 and not ha_down:
            last_plan_k = k
        plan_age = NEVER if last_plan_k is None else (k - last_plan_k) * TICK_S
        # hostile: only the lease's own bound can end it (no owner END, no release, nothing the import test could pass)
        calm = (lambda num, den: False) if hostile else rnd.chance
        owner_now = calm(1, 400)
        owner_cause = owner_cause or owner_now
        # the 30 s mean and the latest sample: usually the same level, sometimes a sudden step the mean has not shown yet (hostile leases: never a release)
        mean_w = 10000 if hostile else rnd.pick([2000, 8000, 9200, 9201, 10000, 11000, 11500, 30000])
        latest_w = mean_w if (hostile or rnd.chance(3, 4)) else rnd.pick([2000, 9200, 10000, 13000, 14000, 30000])
        tk = M.TickIn(state=state, owner_end=owner_cause, reboot_open=reboot_open and k == 0, time_trusted=clock_ok,
                      now_epoch=now if clock_ok else rnd.pick([0, 12345, now - 5000]), end_epoch=end_epoch, lease_age_s=age,
                      bound_s=bound_s, plan_age_s=plan_age, telemetry_ok=True if hostile else rnd.chance(19, 20), soc_jump=calm(1, 300),
                      target_reached=calm(1, 500), charging_over=calm(1, 300), verify_failed=calm(1, 500),
                      ct_ok=ct_ok, grid_mean_w=mean_w, grid_latest_w=latest_w,
                      ceiling_w=11000 if hostile else rnd.pick([11000, 11000, 15000, 3000]), orig_a=o_a, in_force_a=in_force)
        out = M.tick_decide(tk)
        ticks.append((tokens(tk), out))
        if bound_tick is None and state in (M.LS_STARTING, M.LS_ACTIVE, M.LS_HOLDING) and                 M.slot_end_reached(tk.time_trusted, tk.now_epoch, tk.end_epoch, tk.lease_age_s, tk.bound_s):
            bound_tick = k
        if out.action == M.A_RESTORE and first_restore_tick is None:
            first_restore_tick = k
        if out.action == M.A_HOLD and state == M.LS_RESTORING:
            n_restoring_hold += 1
        state = out.next_state
        if state == M.LS_RESTORING and out.action == M.A_RESTORE:  # the restore worker runs only when the gate asks for it
            if restoring_since is None:
                restoring_since = k
            if k - restoring_since >= rnd.pick([1, 2, 3]):  # ... and finishes 1 to 3 ticks after its first attempt
                state = M.LS_IDLE
                in_force = o_a
        if state == M.LS_IDLE:
            break
    return ticks, {"end_epoch": end_epoch, "t0": t0, "first_restore_tick": first_restore_tick, "bound_tick": bound_tick,
                   "final_state": state, "bound_s": bound_s, "found_open": found_open, "n_restoring_hold": n_restoring_hold}


def trajectory_cases(n=400, seed0=777000, n_hostile=120, seed_hostile=888000):
    out = []
    for s in range(n):
        ticks, _ = trajectory(seed0 + s)
        for t, _o in ticks:
            out.append((line("tick", t), model_result("tick", t)))
    for s in range(n_hostile):
        ticks, _ = trajectory(seed_hostile + s, hostile=True)
        for t, _o in ticks:
            out.append((line("tick", t), model_result("tick", t)))
    return out


def digest_lines(pairs):
    import hashlib
    h = hashlib.sha256()
    for a, b in pairs:
        h.update(a.encode("ascii"))
        h.update(b"\n")
        h.update(b.encode("ascii"))
        h.update(b"\n")
    return h.hexdigest()
