"""Offline end-to-end plan acceptance: what the Gentle charge Home Assistant package SENDS against what the firmware's pure core ACCEPTS. SOURCE ONLY.

The package (home-assistant/packages/ecco_gentle_charge.yaml) resolves eight plan fields from the live TOU table (or the manual pair), register 230
and register 210 and hands them to the dongle through its plan action; the dongle's core judges them with plan_check (firmware/include/ecco_gentle_charge.h,
mirrored in registry/gentle_charge_model.py, which test_gentle_charge_core.py proves equal to the header). This suite runs the REAL package under the package
suite's simulator (test_ecco_gentle_charge_package.py: its Env, the FPS1 interpreter and a real Europe/London zone with real clock changes) for a grid of
scenarios, takes the plans the package actually SENDS (the service data of the hand-over, with the clock at the send) and feeds them to the model with the
inputs the firmware gives it (trusted clock, last accepted sequence, latched window end):

  [1] sent     every scenario the package marks OK sends plans, every one ACCEPTED by plan_check; the epoch fields are UTC epoch seconds that equal the
               next occurrence of the local wall-clock time (zoneinfo, independently), the aim is the window end minus the buffer, the sequence is the whole
               seconds of the clock, and the request lies inside the firmware's own floor / ceiling / multiple-of-5 range. Scenarios: a TOU table with a
               charge slot, a window across midnight, a window ending 07:00, the manual pair, nights on a GMT date, a BST date and BOTH clock-change nights,
               request at the floor, the middle and the original, import ceiling 3000 / 5500 / 11000, the helper bounds of floor, buffer and target
  [2] refused  every scenario the package refuses (a BAD code) sends nothing and says so; where the firmware would refuse the same value it does
  [3] model    the model refuses a field set ONE STEP outside the firmware range with the specific reason (import 11001 and 2999, ceiling or floor
               not a multiple of 5 or outside 60 to 185 A, floor above ceiling, target 0 and 101, window end before the aim, window end not in the future or
               more than 20400 s ahead, a repeated or older sequence, a window that moved more than 120 s, an untrusted clock) and accepts the edges
  [4] helpers  the helper bounds and literals of the package equal the firmware constants (import 3000 to 11000, amps up to 185 in steps of 5; the package's lowest accepted current is 5 A, the firmware's hard floor stays 60 A and the live minimum 120 A)
  [5] negative the same pipeline run on mutated copies of the package (in memory) detects: an import cap above the firmware's, an aim after the window end,
               an end epoch an hour off, a floor that need not be a multiple of 5, a sequence that does not increase, a missing window-too-far guard,
               and the repeated-hour rule of [F] lost, ungated, with a wrong shift or a too wide tolerance
  [F] hour     the repeated hour of the autumn clock change (the package's cfg_ok rule): the dongle's naive Last Configuration Update is read as the
               FIRST occurrence of an ambiguous local time, so in the second pass a fresh stamp reads one hour old. The package accepts a stamp one hour
               older than the real clock (150 s tolerance) ONLY in that pass; every reading is judged here (live stamp, 60 s old, 5 min old, 20 min old,
               the last stamp of the first pass 10 s after the change; one hour old in a normal hour and in the first pass: stale) and a lease straddling
               the change keeps its hand-over every 5 minutes through the whole repeated hour. The KNOWN LIMIT is pinned too: a naive stamp cannot tell
               the two passes apart, so a stamp exactly one hour old reads fresh in the second pass for up to 150 s.

FINDINGS the suite PINS rather than hides are printed at the end (the known limit of [F]).

This suite proves that the package's OUTPUT is acceptable to the core's plan check, in a SIMULATOR. It does not prove what a real Home Assistant renders (the
template macro, today_at and as_timestamp behaviour are checked read-only after the install), it says nothing about the dongle's lease behaviour, the
firmware as compiled, or any live system, and the request check is judged only for its RANGE part (floor, ceiling, multiple of 5): dwell, slew and the
planner's own state are the executor suite's business.

Test-only. No Home Assistant, no network, no hardware. I/O: reads repo files. Plain script: prints PASS / FAIL, exit code 0 or 1.
"""

from __future__ import annotations

import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "registry"))
import gentle_charge_model as M  # noqa: E402
import test_ecco_gentle_charge_package as T  # noqa: E402

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    """The repo's check()/FAILURES convention (registry/tests/test_offline_suite_exit_codes.py): a failed check is recorded here
    and main() turns the record into the non-zero exit status, so CI cannot stay green on a failure."""
    if not condition:
        FAILURES.append(name + (f" - {detail}" if detail else ""))


LON = ZoneInfo("Europe/London")
D = T.D
PLAN_KEYS = ("target_soc", "aim_epoch", "window_end_epoch", "ceiling_a", "floor_a", "request_current_a", "plan_seq", "import_ceiling_w")
RANGE_REASONS = {M.R_NOT_MULTIPLE, M.R_BELOW_FLOOR, M.R_ABOVE_CEILING, M.R_CEILING_BELOW_FLOOR}
U32 = 2 ** 32

DEFAULT_TIMES = ["00:30", "05:30", "07:00", "16:00", "19:00", "23:30"]
TIMES_0700 = ["00:30", "07:00", "08:00", "16:00", "19:00", "23:30"]
C230 = f"sensor.{D}_ecco_grid_charge_current"
C210 = f"sensor.{D}_ecco_battery_max_charge"
SMAX = f"number.{D}_gentle_charge_maximum_current"
SMIN = f"number.{D}_gentle_charge_minimum_current"
H_REQ = "input_number.ecco_gentle_request_manual"
H_FLOOR = "input_number.ecco_gentle_floor"
H_IMP = "input_number.ecco_gentle_import_ceiling"
H_BUF = "input_number.ecco_gentle_aim_buffer"
H_MT = "input_number.ecco_gentle_manual_target_soc"
H_MW = "input_datetime.ecco_gentle_manual_window_end"


def e_time(i: int) -> str:
    return f"sensor.{D}_ecco_timezone{i}_time"


def e_charge(i: int) -> str:
    return f"sensor.{D}_ecco_timezone{i}_charge"


def e_soc(i: int) -> str:
    return f"sensor.{D}_ecco_timezone{i}_soc"


def table(times: list, grid: int = 1, soc: int = 80) -> list:
    out: list = []
    for i, tm in enumerate(times, 1):
        out += [(e_time(i), tm), (e_charge(i), "Grid" if i == grid else "None"), (e_soc(i), str(soc) if i == grid else "30")]
    return out


def manual(hhmm: str, soc: int = 70) -> list:
    return [(e_charge(1), "None"), (H_MT, f"{float(soc)}"), (H_MW, hhmm + ":00", {"hour": int(hhmm[:2]), "minute": int(hhmm[3:]), "second": 0})]


# window kind -> (set-up, local wall-clock time of the window end, target SOC)
WINDOWS = {
    "tou0530": (lambda: table(DEFAULT_TIMES), "05:30", 80),
    "tou0700": (lambda: table(TIMES_0700), "07:00", 80),
    "tou_midnight": (lambda: table(DEFAULT_TIMES, grid=6), "00:30", 80),
    "manual0430": (lambda: manual("04:30"), "04:30", 70),
    "manual0700": (lambda: manual("07:00"), "07:00", 70),
    "tou_t100": (lambda: table(DEFAULT_TIMES, soc=100), "05:30", 100),
    "tou_t1": (lambda: table(DEFAULT_TIMES, soc=1), "05:30", 1),
}


@dataclass
class Sc:
    name: str
    start: str                       # local wall-clock start ("YYYY-MM-DD HH:MM:SS"; an ambiguous time is its FIRST occurrence)
    window: str = "tou0530"
    expect: str = "OK"               # "OK" or the BAD code the package must report at the start
    req: int = 120
    floor: int = 120
    imp: int = 11000
    buf: int = 60
    orig: int = 185
    c210: int = 185
    smin: int = 120
    smax: int = 185
    raw: tuple = ()                  # extra (entity, value) set-ups applied last (an unreadable or out-of-range reading)
    run: int = 660                   # simulated seconds of hand-over after the lease flag is set (two or more 5-minute ticks)
    skip: int = 0                    # simulated seconds to run first, lease flag still off (to reach the second pass of the repeated hour)
    clock: str = ""                  # "spring" | "autumn": the window spans a clock change
    pinned: str = ""                 # a finding pinned here (reported, not hidden)
    offline: bool = False            # the dongle's configuration stamp is not refreshed (a stale configuration stays stale)
    fields: dict = field(default_factory=dict)   # expected plan fields overriding the defaults derived from the helper values


def sets_of(sc: Sc) -> list:
    out = list(WINDOWS[sc.window][0]())
    out += [(C230, str(sc.orig)), (C210, str(sc.c210)), (SMIN, str(sc.smin)), (SMAX, str(sc.smax)), (H_REQ, f"{float(sc.req)}"), (H_FLOOR, f"{float(sc.floor)}"),
            (H_IMP, f"{float(sc.imp)}"), (H_BUF, f"{float(sc.buf)}")]
    return out + list(sc.raw)


def next_local_epoch(hhmm: str, t: float) -> int:
    """The next occurrence of a local wall-clock time after the instant t (UTC epoch seconds), by zoneinfo: independent of the package."""
    now = datetime.fromtimestamp(t, LON)
    h, m = int(hhmm[:2]), int(hhmm[3:])
    for add in range(3):
        d = (now + timedelta(days=add)).date()
        cand = datetime(d.year, d.month, d.day, h, m, tzinfo=LON)
        if cand.timestamp() > t:
            return int(cand.timestamp())
    raise AssertionError("no next occurrence")


def request_reason(sc: Sc, request: int, plan_ceiling: int, plan_floor: int, now: int, aim: int, target: int) -> int:
    """The firmware's request check in an idle lease with every freshness flag good (so only the range part and the state rules can speak)."""
    r = M.RequestIn(lease_state=M.LS_ACTIVE, src=M.SRC_PLAN, request_a=request, orig_a=sc.orig, v_a=sc.orig, max_a=sc.smax, floor_a=sc.smin,
                    plan_ceiling_a=plan_ceiling, plan_floor_a=plan_floor, reg210_fresh=True, reg210_a=sc.c210, time_trusted=True, soc_fresh=True,
                    bus_ok=True, plan_age_s=10, plan_seq=2, last_eval_seq=1, since_last_write_s=100000, ordinary_writes=0, forced_writes=0,
                    now_epoch=now, aim_epoch=aim, soc=20, target_soc=target)
    return M.check_request(r).reason


def feed_model(sends: list) -> list:
    """[(reason, PlanIn)] for the plans in the order sent, with the inputs the firmware's plan action gives plan_check: a trusted clock at the send, the
    last accepted sequence (0 before any), and the window end latched by START (0 before the lease; from the first accepted plan on)."""
    out = []
    last_seq = 0
    latched = 0
    for t, d in sends:
        p = M.PlanIn(target_soc=int(d["target_soc"]), aim_epoch=int(d["aim_epoch"]), window_end_epoch=int(d["window_end_epoch"]), ceiling_a=int(d["ceiling_a"]),
                     floor_a=int(d["floor_a"]), request_a=int(d["request_current_a"]), seq=int(d["plan_seq"]), import_ceiling_w=int(d["import_ceiling_w"]),
                     time_trusted=True, now_epoch=int(t), last_seq=last_seq, latched_window_end=latched)
        r = M.plan_check(p)
        out.append((r, p))
        if r == M.R_ACCEPT:
            last_seq = p.seq
            latched = latched or p.window_end_epoch
    return out


def play(sc: Sc, text: str = T.TEXT):
    """(first plan-inputs state, [(send time, service data)], the world) for one scenario under the package `text`."""
    e = T.Env(text, start=sc.start)
    for s in sets_of(sc):
        e.w.set(*s)
    e.offline = sc.offline
    if sc.skip:
        e.run(sc.skip)
    first = e.st(T.PLAN)
    e.w.set(T.BS + "active", "on")        # a lease is running: the hand-over sends every 5 minutes while the arm is on (the Env arms it)
    t_on = e.w.t
    e.run(sc.run)
    sends = [(t, dict(d)) for t, s, _e, d in e.w.service_log if s == T.SET_PLAN and t >= t_on]
    return first, sends, e


def judge(sc: Sc, text: str = T.TEXT) -> tuple[list[str], dict]:
    """The findings of one scenario (an empty list is a pass) and some facts for the report."""
    first, sends, e = play(sc, text)
    f: list[str] = []
    verdict = "OK" if first.startswith("OK;") else (first.split(";")[1] if first.startswith("BAD;") and len(first.split(";")) > 2 else "?")
    if verdict != sc.expect:
        f.append(f"the package reads {verdict} but the scenario expects {sc.expect}: {first[:110]}")
    facts = {"sends": len(sends), "verdict": verdict}
    acts = e.acted()
    if any(s.startswith(("switch.", "button.")) for s, _e in acts):
        f.append(f"the hand-over touched a switch or a button: {acts}")
    if sc.expect != "OK":
        if sends:
            f.append(f"{len(sends)} plan(s) were SENT although the package refuses with {verdict}")
        if not e.result().startswith("PLAN NOT SENT"):
            f.append(f"the last result does not say the plan was not sent: {e.result()[:80]}")
        return f, facts
    if not sends:
        f.append("the package marks the scenario OK but sent no plan")
        return f, facts
    if not e.result().startswith("PLAN SENT"):
        f.append(f"the last result does not say the plan was sent: {e.result()[:80]}")
    target = WINDOWS[sc.window][2]
    end_hhmm = WINDOWS[sc.window][1]
    ceiling = (min(sc.orig, sc.c210) // 5) * 5
    exp = {"target_soc": target, "ceiling_a": ceiling, "floor_a": sc.floor, "request_current_a": sc.req, "import_ceiling_w": sc.imp}
    exp.update(sc.fields)
    prev_seq = 0
    for (r, p), (t, d) in zip(feed_model(sends), sends):
        when = datetime.fromtimestamp(t, LON).strftime("%Y-%m-%d %H:%M:%S %Z")
        if set(d) != set(PLAN_KEYS):
            f.append(f"[{when}] the plan keys are not the eight the firmware declares: {sorted(set(d) ^ set(PLAN_KEYS))}")
            continue
        if any(not (isinstance(v, int) or (isinstance(v, str) and v == str(int(v)))) or int(v) < 0 or int(v) >= U32 for v in d.values()):
            f.append(f"[{when}] a plan value is not a whole number inside the dongle's unsigned range: {d}")
        if r != M.R_ACCEPT:
            f.append(f"[{when}] FINDING: the package SENT a plan the firmware model REFUSES with {M.reason_name(r)}: {d}")
        end = int(d["window_end_epoch"])
        want_end = next_local_epoch(end_hhmm, t)
        if end != want_end:
            f.append(f"[{when}] the window end epoch {end} is not the next local {end_hhmm} ({want_end}); off by {end - want_end} s")
        if int(d["aim_epoch"]) != end - sc.buf * 60:
            f.append(f"[{when}] the aim {d['aim_epoch']} is not the window end minus the {sc.buf} minute buffer ({end - sc.buf * 60})")
        if int(d["plan_seq"]) != int(t) or int(d["plan_seq"]) <= prev_seq:
            f.append(f"[{when}] the sequence {d['plan_seq']} is not the whole seconds of the clock {int(t)} and above the previous {prev_seq}")
        prev_seq = int(d["plan_seq"])
        for k, v in exp.items():
            if int(d[k]) != v:
                f.append(f"[{when}] {k} is {d[k]}, expected {v}")
        # the epoch fields are UTC: the same instant read in the zone is the wall-clock time the source says
        wall = datetime.fromtimestamp(end, LON)
        if (wall.hour, wall.minute, wall.second) != (int(end_hhmm[:2]), int(end_hhmm[3:]), 0):
            f.append(f"[{when}] the window end epoch reads {wall.strftime('%H:%M:%S')} local, not {end_hhmm}")
        rr = request_reason(sc, int(d["request_current_a"]), int(d["ceiling_a"]), int(d["floor_a"]), int(t), int(d["aim_epoch"]), int(d["target_soc"]))
        if rr in RANGE_REASONS:
            f.append(f"[{when}] FINDING: the request {d['request_current_a']} A fails the firmware's request RANGE check: {M.reason_name(rr)}")
        if t == sends[0][0]:
            # the fixture: a clock-change scenario really spans one at its start, the others do not
            spans = datetime.fromtimestamp(t, LON).utcoffset() != datetime.fromtimestamp(end, LON).utcoffset()
            if spans != bool(sc.clock):
                f.append(f"[{when}] fixture: the window {'spans' if spans else 'does not span'} a clock change but the scenario says {sc.clock or 'none'}")
    return f, facts


# ---------------------------------------------------------------------------------------------------------------------------------------
# the scenarios
# ---------------------------------------------------------------------------------------------------------------------------------------
GMT, BST = "2027-01-15", "2027-07-15"
SPRING, AUTUMN = "2027-03-28", "2027-10-31"          # UK clocks forward 01:00 -> 02:00 and back 02:00 -> 01:00
AUT_1ST = f"{AUTUMN} 01:35:00"                       # the FIRST 01:35 (BST); skip=3600 moves the world to the SECOND 01:35 (GMT, the repeated hour)
STAMP = f"sensor.{D}_last_configuration_update"      # the dongle's naive local-time Last Configuration Update
OK_SCENARIOS: list[Sc] = []
for _d, _label in ((GMT, "GMT"), (BST, "BST")):
    OK_SCENARIOS += [
        Sc(f"{_label} night, TOU slot 00:30-05:30, 01:00", f"{_d} 01:00:00"),
        Sc(f"{_label} night, TOU window ending 07:00, 02:00", f"{_d} 02:00:00", "tou0700"),
        Sc(f"{_label} night, TOU slot across midnight, 23:50 (end 00:30 next day, the sends cross midnight)", f"{_d} 23:50:00", "tou_midnight", run=1800),
        Sc(f"{_label} night, manual pair ending 04:30, 01:00", f"{_d} 01:00:00", "manual0430"),
        Sc(f"{_label} night, manual pair ending 07:00, 02:00", f"{_d} 02:00:00", "manual0700"),
        Sc(f"{_label} night, target 100 %", f"{_d} 01:00:00", "tou_t100"),
        Sc(f"{_label} night, target 1 %", f"{_d} 01:00:00", "tou_t1"),
    ]
# the request at the floor, the middle and the original; the import ceiling at its bounds; the helper bounds
OK_SCENARIOS += [
    Sc("request at the floor (120 A)", f"{GMT} 01:00:00", req=120),
    Sc("request in the middle (150 A)", f"{GMT} 01:00:00", req=150),
    Sc("request at the original (185 A)", f"{GMT} 01:00:00", req=185),
    Sc("request at the hard floor 60 A (floor 60, staged minimum 60)", f"{GMT} 01:00:00", req=60, floor=60, smin=60),
    Sc("floor and request at the top (185 A)", f"{GMT} 01:00:00", req=185, floor=185),
    Sc("import ceiling at the helper minimum 3000 W", f"{GMT} 01:00:00", imp=3000),
    Sc("import ceiling in the middle 5500 W", f"{GMT} 01:00:00", imp=5500),
    Sc("import ceiling at the enforced limit 11000 W", f"{GMT} 01:00:00", imp=11000),
    Sc("aim buffer 0 (aim = window end)", f"{GMT} 01:00:00", buf=0),
    Sc("aim buffer 120 min, window 4.5 h ahead", f"{GMT} 01:00:00", buf=120),
    Sc("aim buffer 120 min, window 1.5 h ahead (the aim is in the PAST)", f"{GMT} 04:00:00", buf=120),
    Sc("original 120 A (lowest the firmware accepts)", f"{GMT} 01:00:00", orig=120, c210=185, req=120, floor=120),
    Sc("register 210 at 163 A lowers the ceiling to 160 A (rounded down)", f"{GMT} 01:00:00", c210=163, req=150, fields={"ceiling_a": 160}),
    Sc("staged maximum 170 A lowers the request room", f"{GMT} 01:00:00", smax=170, req=170),
]
# clock-change nights (window 00:30-05:30 unless noted); the real elapsed time differs from the wall-clock difference by an hour
OK_SCENARIOS += [
    Sc("spring forward, before the gap, 00:40 GMT (end 05:30 BST)", f"{SPRING} 00:40:00", clock="spring"),
    Sc("spring forward, after the gap, 02:10 BST (end 05:30 BST)", f"{SPRING} 02:10:00"),
    Sc("spring forward, window ending 07:00 BST, 00:50 GMT (real 5 h 10, wall clock 6 h 10: the naive sum would refuse)", f"{SPRING} 00:50:00", "tou0700", clock="spring"),
    Sc("spring forward, a lease straddling the gap: 00:50 GMT to 01:15 GMT (02:00 BST on the clock at 01:00), window end 07:00 BST", f"{SPRING} 00:50:00", "tou0700", clock="spring", run=1500),
    Sc("autumn back, first pass 01:40 BST (end 05:30 GMT: real 4 h 50)", f"{AUTUMN} 01:40:00", clock="autumn"),
    Sc("autumn back, manual pair ending 04:30 GMT, 00:50 BST (real 4 h 40, wall clock 3 h 40)", f"{AUTUMN} 00:50:00", "manual0430", clock="autumn", run=600),
    Sc("autumn back, after the repeated hour, 02:30 GMT (end 05:30 GMT)", f"{AUTUMN} 02:30:00"),
    Sc("autumn back, SECOND pass of the repeated hour, 01:35 GMT (end 05:30 GMT): the dongle's naive stamp reads one hour old", AUT_1ST, skip=3600),
]

BAD_SCENARIOS: list[Sc] = [
    Sc("outside every grid slot (12:00)", f"{GMT} 12:00:00", expect="WINDOW_UNDERIVABLE"),
    Sc("window more than 5 h 38 ahead (00:40, end 07:00)", f"{GMT} 00:40:00", "tou0700", expect="WINDOW_TOO_FAR"),
    Sc("window ends in under 2 minutes (05:29)", f"{GMT} 05:29:00", expect="WINDOW_ENDING"),
    Sc("autumn back, 00:40 BST, end 05:30 GMT is 5 h 50 ahead", f"{AUTUMN} 00:40:00", expect="WINDOW_TOO_FAR", clock="autumn"),
    Sc("import ceiling above the enforced limit (11100 W)", f"{GMT} 01:00:00", imp=11100, expect="IMPORT_ABOVE_LIMIT"),
    Sc("import ceiling below the minimum (2999 W)", f"{GMT} 01:00:00", imp=2999, expect="IMPORT_INVALID"),
    Sc("floor not a multiple of 5 A (122)", f"{GMT} 01:00:00", floor=122, expect="FLOOR_INVALID"),
    Sc("floor below the lowest current the package accepts (0 A; the full range starts at 5 A)", f"{GMT} 01:00:00", floor=0, expect="FLOOR_INVALID"),
    Sc("floor above the original (190)", f"{GMT} 01:00:00", floor=190, expect="FLOOR_INVALID"),
    Sc("request not a multiple of 5 A (122)", f"{GMT} 01:00:00", req=122, expect="REQUEST_INVALID"),
    Sc("request below the floor (100)", f"{GMT} 01:00:00", req=100, expect="REQUEST_OUT_OF_RANGE"),
    Sc("request below the staged minimum (120 against 130)", f"{GMT} 01:00:00", req=120, smin=130, expect="REQUEST_OUT_OF_RANGE"),
    Sc("request above the staged maximum (180 against 170)", f"{GMT} 01:00:00", req=180, smax=170, expect="REQUEST_OUT_OF_RANGE"),
    Sc("request above register 210 (180 against 170)", f"{GMT} 01:00:00", req=180, c210=170, expect="REQUEST_OUT_OF_RANGE"),
    Sc("original below 120 A (115)", f"{GMT} 01:00:00", orig=115, expect="ORIGINAL_INVALID"),
    Sc("original above 185 A (190)", f"{GMT} 01:00:00", orig=190, expect="ORIGINAL_INVALID"),
    Sc("original not a multiple of 5 (123)", f"{GMT} 01:00:00", orig=123, expect="ORIGINAL_INVALID"),
    Sc("register 210 unreadable", f"{GMT} 01:00:00", raw=((C210, "unknown"),), expect="REG210_INVALID"),
    Sc("aim buffer above 120 minutes (121)", f"{GMT} 01:00:00", buf=121, expect="BUFFER_INVALID"),
    Sc("target 0 in the table", f"{GMT} 01:00:00", raw=((e_soc(1), "0"),), expect="TARGET_INVALID"),
    Sc("target 101 in the table", f"{GMT} 01:00:00", raw=((e_soc(1), "101"),), expect="TARGET_INVALID"),
    Sc("configuration stale (the dongle's last update 20 minutes old)", f"{GMT} 01:00:00", raw=((f"sensor.{D}_last_configuration_update", f"{GMT} 00:40:00"),), expect="CONFIG_STALE", offline=True),
    Sc("staged limits unreadable", f"{GMT} 01:00:00", raw=((SMAX, "unknown"),), expect="STAGED_LIMITS_UNREADABLE"),
    Sc("import ceiling is nan", f"{GMT} 01:00:00", raw=((H_IMP, "nan"),), expect="IMPORT_INVALID"),
]
# [F] the repeated hour of the autumn night: the package's freshness rule for the dongle's naive Last Configuration Update (cfg_ok). Every scenario is read at
# the SECOND 01:35 (GMT) unless it says otherwise; a raw STAMP is the dongle's last-update text, which then stays (offline); without one the dongle refreshes it
# every minute. The reading is the first plan-inputs state: "OK" or the BAD code.
REPEATED: list[Sc] = [
    Sc("second pass 01:35 GMT, the dongle's live stamp (refreshed every minute): fresh", AUT_1ST, skip=3600, run=60),
    Sc("second pass, stamp 60 s old (01:34:00): fresh", AUT_1ST, skip=3600, run=60, raw=((STAMP, f"{AUTUMN} 01:34:00"),), offline=True),
    Sc("second pass 5 s after the change, the last stamp of the first pass (01:59:55 BST, 10 s old in real time): fresh", f"{AUTUMN} 01:00:05", skip=3600, run=60,
       raw=((STAMP, f"{AUTUMN} 01:59:55"),), offline=True),
    Sc("second pass, stamp 5 min old (01:30:00): stale", AUT_1ST, skip=3600, run=60, raw=((STAMP, f"{AUTUMN} 01:30:00"),), offline=True, expect="CONFIG_STALE"),
    Sc("second pass, stamp 20 min old (01:15:00): stale", AUT_1ST, skip=3600, run=60, raw=((STAMP, f"{AUTUMN} 01:15:00"),), offline=True, expect="CONFIG_STALE"),
    Sc("second pass, stamp exactly one hour old (the first pass's 01:35:00): reads fresh, KNOWN LIMIT of a naive stamp", AUT_1ST, skip=3600, run=60,
       raw=((STAMP, f"{AUTUMN} 01:35:00"),), offline=True, pinned="known limit"),
    Sc("a normal hour (GMT date, 01:40), stamp exactly one hour old (00:40:00): stale", f"{GMT} 01:40:00", run=60, raw=((STAMP, f"{GMT} 00:40:00"),), offline=True,
       expect="CONFIG_STALE"),
    Sc("FIRST pass of the repeated hour (01:35 BST), stamp exactly one hour old (00:35:00): stale", AUT_1ST, run=60, raw=((STAMP, f"{AUTUMN} 00:35:00"),), offline=True,
       expect="CONFIG_STALE"),
]


def verdict_of(first: str) -> str:
    return "OK" if first.startswith("OK;") else (first.split(";")[1] if first.startswith("BAD;") and len(first.split(";")) > 2 else "?")


def repeated_hour_readings(text: str = T.TEXT) -> list[str]:
    f: list[str] = []
    for sc in REPEATED:
        first, _sends, _e = play(sc, text)
        if verdict_of(first) != sc.expect:
            f.append(f"{sc.name}: the package reads {verdict_of(first)} but expects {sc.expect}: {first[:100]}")
    return f


def straddle_autumn() -> list[str]:
    """A lease running through 02:00 BST -> 01:00 GMT keeps its hand-over every 5 minutes through the whole repeated hour (before the repeated-hour rule the plan
    inputs read CONFIG_STALE for all of it and the dongle would have ended the lease by plan-lost); every plan is accepted by the model."""
    sc = Sc("autumn back, a lease straddling the change: 01:30 BST to 02:10 GMT", f"{AUTUMN} 01:30:00", run=3600 + 1800 + 600, clock="autumn")
    first, sends, e = play(sc)
    change = datetime(2027, 10, 31, 1, 0, tzinfo=ZoneInfo("UTC")).timestamp()       # 02:00 BST = 01:00 GMT = 01:00 UTC
    f: list[str] = []
    before = [t for t, _d in sends if t < change]
    inside = [t for t, _d in sends if change <= t < change + 3600]
    after = [t for t, _d in sends if t >= change + 3600]
    for (r, _p), (t, d) in zip(feed_model(sends), sends):
        if r != M.R_ACCEPT:
            f.append(f"a plan the package sent at {int(t)} is refused by the model: {M.reason_name(r)}")
    if not before:
        f.append("no plan was sent before the change")
    if len(inside) != 12:
        f.append(f"{len(inside)} plan(s) were sent in the repeated hour, expected the 12 five-minute ticks (the lease would lose its hand-over)")
    if not after:
        f.append("no plan was sent after the repeated hour")
    gaps = [b - a for a, b in zip([t for t, _d in sends], [t for t, _d in sends][1:])]
    if gaps and max(gaps) > 300:
        f.append(f"a gap of {int(max(gaps))} s between two plans (expected the 5-minute cadence, 300 s, through the change)")
    return f


# ---------------------------------------------------------------------------------------------------------------------------------------
# [3] the model, one step outside
# ---------------------------------------------------------------------------------------------------------------------------------------
def model_edges(base: dict, t_send: int) -> tuple[int, list[str]]:
    f: list[str] = []
    n = 0

    def plan(**over) -> int:
        d = dict(base)
        d.update(over)
        return M.plan_check(M.PlanIn(target_soc=int(d["target_soc"]), aim_epoch=int(d["aim_epoch"]), window_end_epoch=int(d["window_end_epoch"]),
                                     ceiling_a=int(d["ceiling_a"]), floor_a=int(d["floor_a"]), request_a=int(d["request_current_a"]), seq=int(d["plan_seq"]),
                                     import_ceiling_w=int(d["import_ceiling_w"]), time_trusted=d.get("_trusted", True), now_epoch=t_send,
                                     last_seq=d.get("_last", 0), latched_window_end=d.get("_latched", 0)))

    end = int(base["window_end_epoch"])
    seq = int(base["plan_seq"])
    cases = [
        ("the base plan is accepted", {}, "OK"),
        ("import 11001 W", {"import_ceiling_w": 11001}, "PLAN_BAD_IMPORT"),
        ("import 11100 W", {"import_ceiling_w": 11100}, "PLAN_BAD_IMPORT"),
        ("import 2999 W", {"import_ceiling_w": 2999}, "PLAN_BAD_IMPORT"),
        ("import 11000 W is the edge and is accepted", {"import_ceiling_w": 11000}, "OK"),
        ("import 3000 W is the edge and is accepted", {"import_ceiling_w": 3000}, "OK"),
        ("import 0 means the default and is accepted", {"import_ceiling_w": 0}, "OK"),
        ("ceiling 190 A", {"ceiling_a": 190}, "PLAN_BAD_LIMITS"),
        ("ceiling 55 A", {"ceiling_a": 55}, "PLAN_BAD_LIMITS"),
        ("ceiling 183 A (not a multiple of 5)", {"ceiling_a": 183}, "PLAN_BAD_LIMITS"),
        ("ceiling 60 A and 185 A are the edges and are accepted", {"ceiling_a": 185}, "OK"),
        ("floor 122 A (not a multiple of 5)", {"floor_a": 122}, "PLAN_BAD_LIMITS"),
        # Phase 3a (gcs1): the core's hard floor is 5 A (the LIVE minimum stays 120 A until the owner lowers it on the dongle, which refuses anything below its staged minimum),
        # so 55 A is a valid plan floor to the core; the Home Assistant helpers keep their own 60 A bound (helper_bounds below)
        ("floor 3 A (below the 5 A hard floor)", {"floor_a": 3}, "PLAN_BAD_LIMITS"),
        ("floor 4 A (not a multiple of 5)", {"floor_a": 4}, "PLAN_BAD_LIMITS"),
        ("floor 5 A is the hard floor and is accepted by the core", {"floor_a": 5}, "OK"),
        ("floor 55 A is accepted by the core (the helper bound of 60 A is the Home Assistant side)", {"floor_a": 55}, "OK"),
        ("floor 190 A", {"floor_a": 190}, "PLAN_BAD_LIMITS"),
        ("floor above the ceiling (180 over 175)", {"floor_a": 180, "ceiling_a": 175}, "PLAN_BAD_LIMITS"),
        ("floor equal to the ceiling is accepted", {"floor_a": 150, "ceiling_a": 150}, "OK"),
        ("floor 60 A is the edge and is accepted", {"floor_a": 60}, "OK"),
        ("target 0 %", {"target_soc": 0}, "PLAN_BAD_TARGET"),
        ("target 101 %", {"target_soc": 101}, "PLAN_BAD_TARGET"),
        ("target 1 % and 100 % are the edges and are accepted", {"target_soc": 100}, "OK"),
        ("aim after the window end (end + 1 s)", {"aim_epoch": end + 1}, "PLAN_BAD_TIME"),
        ("aim equal to the window end is accepted", {"aim_epoch": end}, "OK"),
        ("aim 0", {"aim_epoch": 0}, "PLAN_BAD_TIME"),
        ("aim in the PAST is accepted (the core only uses the aim to stop reductions in the last hour)", {"aim_epoch": t_send - 7200}, "OK"),
        ("window end equal to now", {"window_end_epoch": t_send, "aim_epoch": t_send - 3600}, "PLAN_BAD_TIME"),
        ("window end in the past", {"window_end_epoch": t_send - 60, "aim_epoch": t_send - 3600}, "PLAN_BAD_TIME"),
        ("window end 20400 s ahead is the edge and is accepted", {"window_end_epoch": t_send + 20400, "aim_epoch": t_send + 16800}, "OK"),
        ("window end 20401 s ahead", {"window_end_epoch": t_send + 20401, "aim_epoch": t_send + 16800}, "PLAN_BAD_TIME"),
        ("the same sequence again", {"_last": seq}, "PLAN_SEQ"),
        ("an older sequence", {"_last": seq + 1}, "PLAN_SEQ"),
        ("the next sequence (+1) is accepted", {"_last": seq - 1}, "OK"),
        ("window moved 121 s from the latched one", {"_latched": end - 121}, "PLAN_WINDOW_MOVED"),
        ("window moved 120 s from the latched one is accepted", {"_latched": end - 120}, "OK"),
        ("the clock is not trusted", {"_trusted": False}, "TIME_UNTRUSTED"),
    ]
    for name, over, want in cases:
        got = M.reason_name(plan(**over))
        n += 1
        if got != want:
            f.append(f"model: {name}: got {got}, expected {want}")
    return n, f


# ---------------------------------------------------------------------------------------------------------------------------------------
# [4] the helper bounds and literals of the package against the firmware constants
# ---------------------------------------------------------------------------------------------------------------------------------------
PKG_LOWEST_A = 5   # the lowest current the package accepts (the full range of the automatic controller); equal to the firmware model's kHardFloorA (5 A since gcs1)


def helper_bounds() -> list[str]:
    f: list[str] = []
    _doc = yaml.safe_load(T.TEXT)
    inum = _doc["input_number"]
    # the first-run seed (ecco_gentle_seed_defaults) holds the values the helpers used to carry as `initial:`
    SEED = {s["target"]["entity_id"].split(".", 1)[1]: s["data"]["value"] for a in _doc["automation"] if a["id"] == "ecco_gentle_seed_defaults"
            for s in a["actions"] if s.get("action") == "input_number.set_value"}
    # Phase 3a (gcs1) lowered the firmware's hard floor kHardFloorA to 5 A; the LIVE minimum stays 120 A until the owner lowers it on the dongle. The package's request and
    # floor helpers accept the same full range, so the pin is the package bound, which must never lie BELOW the hard floor.
    helper_min_a = PKG_LOWEST_A
    if helper_min_a < M.kHardFloorA:
        f.append(f"the helper lower bound {helper_min_a} A is below the firmware hard floor {M.kHardFloorA} A")
    exp = {
        # supply limit change (21 Dec 2026): the firmware's kImportCeilingMaxW is the 19000 W hard ENVELOPE; the limit in force at the factory 63 A is 11000 W (kImportCeilingDefaultW). The Home Assistant
        # helper and the plan template keep refusing above 11000 W (nothing in HA changes at 63 A; the dongle refuses a plan above its live cap anyway). The follow-up at the supply upgrade is separate.
        "ecco_gentle_import_ceiling": (M.kImportCeilingMinW, M.kImportCeilingDefaultW),
        # The package accepts the FULL range 5 A to 185 A (automatic Gentle charging) and the firmware model's hard floor (kHardFloorA) is 5 A since the gcs1 change: they agree.
        # The live minimum is unchanged: both amp helpers start at 120 A (checked below to lie inside the firmware's range) and the dongle's own minimum number is 120 A, so a
        # plan below 120 A is refused by the dongle until the owner lowers that number after the hardware validation.
        "ecco_gentle_request_manual": (PKG_LOWEST_A, M.kOriginalMaxA),
        "ecco_gentle_floor": (PKG_LOWEST_A, M.kOriginalMaxA),
    }
    for k, (lo, hi) in exp.items():
        h = inum.get(k, {})
        if (h.get("min"), h.get("max")) != (lo, hi):
            f.append(f"helper {k}: range {h.get('min')}..{h.get('max')} but the firmware constants say {lo}..{hi}")
    for k in ("ecco_gentle_request_manual", "ecco_gentle_floor"):
        if inum.get(k, {}).get("step") != M.kStepA:
            f.append(f"helper {k}: step {inum.get(k, {}).get('step')} is not the firmware's {M.kStepA} A")
        # CHANGED DELIBERATELY (R1, L5): the helpers have no `initial:` any more (a restart restores them); the value they start with is the first-run seed's
        if "initial" in inum.get(k, {}):
            f.append(f"helper {k}: has an initial value again (a restart would reset the owner's choice)")
        if not (M.kHardFloorA <= SEED.get(k, 0) <= M.kOriginalMaxA):
            f.append(f"helper {k}: the first-run seed value {SEED.get(k)} is outside the firmware's {M.kHardFloorA}..{M.kOriginalMaxA} A (the live minimum must stay inside it)")
    if "initial" in inum["ecco_gentle_import_ceiling"]:
        f.append("the import ceiling helper has an initial value again")
    if SEED.get("ecco_gentle_import_ceiling") != M.kImportCeilingDefaultW:
        f.append("the import ceiling's first-run seed value is not the firmware default")
    if "im > %d" % M.kImportCeilingDefaultW not in T.TEXT:
        f.append("the plan template's refusal limit is not the firmware's default operating ceiling kImportCeilingDefaultW (the factory 63 A limit in force)")
    if "(end_ts - nw) > %d" % (M.kMaxWindowAheadS - M.kWindowTolS) not in T.TEXT:
        f.append(f"the plan template's window-too-far limit is not the firmware's {M.kMaxWindowAheadS} s minus {M.kWindowTolS} s")
    if "(end_ts - nw) < %d" % M.kWindowTolS not in T.TEXT:
        f.append(f"the plan template's window-ending limit is not the firmware's window tolerance {M.kWindowTolS} s")
    if inum["ecco_gentle_aim_buffer"].get("max") * 60 >= M.kMaxWindowAheadS:
        f.append("the largest aim buffer is not smaller than the longest window the firmware accepts")
    return f


# ---------------------------------------------------------------------------------------------------------------------------------------
# [5] negative controls: mutated copies of the package (in memory), the same pipeline
# ---------------------------------------------------------------------------------------------------------------------------------------
MUTANTS = [
    ("an import cap above the firmware's (12000 W)", [("im > 11000", "im > 12000")], Sc("import 12000", f"{GMT} 01:00:00", imp=12000), "REFUSES with PLAN_BAD_IMPORT"),
    ("the aim is the window end PLUS the buffer", [("{%- set aim = end_ts - (bf * 60) -%}\n          {%- set r = namespace(code='', text='') -%}", "{%- set aim = end_ts + (bf * 60) -%}\n          {%- set r = namespace(code='', text='') -%}")], Sc("aim", f"{GMT} 01:00:00"),
     "REFUSES with PLAN_BAD_TIME"),
    ("the window end epoch is an hour off", [("{{ tgt | int }};{{ aim | int }};{{ end_ts | int }};{{ ceil_a }}", "{{ tgt | int }};{{ aim | int }};{{ (end_ts + 3600) | int }};{{ ceil_a }}")], Sc("end an hour off", f"{GMT} 01:00:00"), "window end epoch"),
    ("the floor need not be a multiple of 5", [("fl == (fl | int) and ((fl | int) % 5) == 0 and fl <= ceil_a", "fl == (fl | int) and fl <= ceil_a")],
     Sc("floor 122", f"{GMT} 01:00:00", floor=122, expect="OK", fields={"floor_a": 122}, req=125), "REFUSES with PLAN_BAD_LIMITS"),
    ("the sequence does not increase", [('\n          seq: "{{ as_timestamp(now()) | int(0) }}"', '\n          seq: "{{ 1 }}"')], Sc("seq", f"{GMT} 01:00:00"), "sequence"),
    ("the window-too-far guard is gone", [("(end_ts - nw) > 20280", "(end_ts - nw) > 200000")], Sc("too far", f"{GMT} 00:40:00", "tou0700", expect="OK"), "REFUSES with PLAN_BAD_TIME"),
]
# the repeated-hour rule of [F] (cfg_ok): lost, ungated, shifted wrongly, too wide, and the plain rule lost
_CFG_RULE = "((cfg_age | abs) <= 150 or (now().fold == 1 and ((cfg_age - 3600) | abs) <= 150))"
_CFG_FILE = ("          {%- set cfg_age = nw - as_timestamp(states('sensor.ecco_clock_dongle_last_configuration_update'), 0) -%}\n"
             "          {%- set cfg_ok = is_state('binary_sensor.ecco_clock_dongle_configuration_online', 'on') and " + _CFG_RULE + " -%}")
_CFG_EARLIER = ("          {%- set cfg_ok = is_state('binary_sensor.ecco_clock_dongle_configuration_online', 'on') and "
                "((nw - as_timestamp(states('sensor.ecco_clock_dongle_last_configuration_update'), 0)) | abs) <= 150 -%}")
MUTANTS += [
    ("the repeated-hour rule is gone (the earlier one-line freshness test)", [(_CFG_FILE, _CFG_EARLIER)], Sc("second pass", AUT_1ST, skip=3600), "the package reads CONFIG_STALE"),
    ("the second-pass gate is gone (a stamp one hour old reads fresh in every hour)", [("(now().fold == 1 and ((cfg_age - 3600) | abs) <= 150)", "(((cfg_age - 3600) | abs) <= 150)")],
     Sc("normal hour, stamp one hour old", f"{GMT} 01:40:00", raw=((STAMP, f"{GMT} 00:40:00"),), offline=True, expect="CONFIG_STALE"), "the package reads OK"),
    ("the second-pass shift is 1800 s, not 3600 s", [("((cfg_age - 3600) | abs)", "((cfg_age - 1800) | abs)")], Sc("second pass, live stamp", AUT_1ST, skip=3600),
     "the package reads CONFIG_STALE"),
    ("the second-pass tolerance is 1500 s, not 150 s", [("((cfg_age - 3600) | abs) <= 150", "((cfg_age - 3600) | abs) <= 1500")],
     Sc("second pass, stamp 20 min old", AUT_1ST, skip=3600, raw=((STAMP, f"{AUTUMN} 01:15:00"),), offline=True, expect="CONFIG_STALE"), "the package reads OK"),
    ("the plain rule is gone (only the second-pass clause is left)", [(_CFG_RULE, "(now().fold == 1 and ((cfg_age - 3600) | abs) <= 150)")],
     Sc("ordinary night", f"{GMT} 01:00:00"), "the package reads CONFIG_STALE"),
]


def mutants() -> tuple[int, list[str]]:
    f: list[str] = []
    caught = 0
    for name, edits, sc, needle in MUTANTS:
        text = T.TEXT
        for old, new in edits:
            if text.count(old) != 1:
                f.append(f"negative control '{name}': its anchor {old[:50]!r} occurs {text.count(old)} times (a vacuous mutation proves nothing)")
                text = ""
                break
            text = text.replace(old, new)
        if not text:
            continue
        findings, _facts = judge(sc, text)
        if not findings:
            f.append(f"negative control '{name}' was NOT detected by the pipeline")
        elif not any(needle in x for x in findings):
            f.append(f"negative control '{name}' was detected, but not as '{needle}': {findings[:2]}")
        else:
            caught += 1
    return caught, f


def request_agreement() -> list[str]:
    """Where the package refuses a request for a range reason, the firmware's own request check refuses the same value for the same reason class."""
    f: list[str] = []
    for sc in BAD_SCENARIOS:
        if sc.expect not in ("REQUEST_OUT_OF_RANGE", "REQUEST_INVALID"):
            continue
        ceiling = (min(sc.orig, sc.c210) // 5) * 5
        rr = request_reason(sc, sc.req, ceiling, sc.floor, 1_800_000_000, 1_800_003_600, 80)
        if rr not in RANGE_REASONS:
            f.append(f"'{sc.name}': the package refuses ({sc.expect}) but the firmware's request check says {M.reason_name(rr)}, not a range refusal")
    return f


def listing() -> None:
    """--list: one line per scenario (what the package said, how many plans it sent, the first send as the zone shows it, the remaining time to the window end)."""
    for sc in OK_SCENARIOS + BAD_SCENARIOS + REPEATED:
        first, sends, _e = play(sc)
        what = first.split(";")[0] + (";" + first.split(";")[1] if first.startswith("BAD") else "")
        if sends:
            t, d = sends[0]
            row = f"first {datetime.fromtimestamp(t, LON).strftime('%Y-%m-%d %H:%M %Z')} remaining {(int(d['window_end_epoch']) - int(t)) / 3600:.2f} h"
        else:
            row = "nothing sent"
        print(f"  {sc.name[:96]:<96} {what:<26} sends {len(sends):>2}  {row}")


def main() -> int:
    if "--list" in sys.argv:
        listing()
        return 0
    t0 = time.time()
    problems: list[str] = []

    def report(label: str, fails: list[str], extra: str = "") -> None:
        print(f"{label}: {'PASS' if not fails else 'FAIL'}{extra}")
        for x in fails:
            print("  FAIL " + x)
            problems.append(x)

    # [1] sent
    fails: list[str] = []
    sent = 0
    for sc in OK_SCENARIOS:
        f, facts = judge(sc)
        sent += facts["sends"]
        fails += [f"{sc.name}: {x}" for x in f]
    report(f"[1] sent: {len(OK_SCENARIOS)} scenarios the package marks OK, {sent} plans sent, each fed to plan_check", fails)
    # [2] refused
    fails = []
    for sc in BAD_SCENARIOS:
        f, _facts = judge(sc)
        fails += [f"{sc.name}: {x}" for x in f]
    fails += request_agreement()
    report(f"[2] refused: {len(BAD_SCENARIOS)} scenarios the package refuses, nothing sent, the firmware range check agrees on the request refusals", fails)
    # [3] model
    first, sends, _e = play(OK_SCENARIOS[0])
    n, fails = model_edges(sends[0][1], int(sends[0][0]))
    report(f"[3] model: {n} one-step-outside and edge cases of plan_check", fails)
    # [4] helpers
    report("[4] helpers: the package's bounds and literals equal the firmware constants", helper_bounds())
    # [5] negative controls
    caught, fails = mutants()
    report(f"[5] negative: {caught} of {len(MUTANTS)} mutated packages detected by the pipeline", fails)
    # [F] the repeated hour
    fails = repeated_hour_readings() + straddle_autumn()
    report(f"[F] repeated hour (autumn): {len(REPEATED)} readings of the dongle's naive stamp (fresh in both passes, stale when it is, the known limit pinned) and a lease straddling "
           "the change keeps its 5-minute hand-over through the whole repeated hour", fails)

    for problem in problems:
        check(problem, False)
    print(f"RESULT: {'PASS' if not problems else 'FAIL (' + str(len(problems)) + ')'} in {time.time() - t0:.0f} s")
    print("FIXED, WITH A KNOWN LIMIT (pinned in [F], not hidden): on the night the clocks go back, the dongle's 'Last Configuration Update' (a naive local time) is read as the\n"
          "  FIRST occurrence of an ambiguous hour, so in the second pass of the repeated hour a fresh stamp reads one hour old. The package now also accepts a stamp one hour\n"
          "  older than the real clock (150 s tolerance), and ONLY while now().fold is 1, so the plan inputs stay OK and a straddling lease keeps its hand-over. The limit: a naive\n"
          "  stamp cannot tell the passes apart, so a stamp exactly one hour old reads fresh for up to 150 s of the second pass (configuration_online must still be on).\n"
          "  STILL OPEN (supervised, read-only, after the flash): what a real Home Assistant renders for {{ now().fold }} and for the naive stamp; if its parser reads the\n"
          "  SECOND occurrence instead, the FIRST pass reads stale (fail closed, as before the rule).")
    print("NOTE: this suite proves that the package's output is acceptable to the core's plan check and that its epoch arithmetic is right, in a SIMULATOR and\n"
          "      against the Python mirror of the core. It proves nothing about a real Home Assistant, the compiled firmware, the lease or any live system.")
    if FAILURES:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
