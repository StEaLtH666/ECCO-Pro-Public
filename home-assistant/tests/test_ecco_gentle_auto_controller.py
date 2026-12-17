"""Offline suite for the Gentle charge AUTOMATIC mode (home-assistant/packages/ecco_gentle_charge.yaml): SOURCE / SIMULATOR ONLY.

The package gained one Auto / Manual selector and an adaptive kernel that only COMPUTES (fail-closed template sensors): the power wanted in watts, the request
current in register amps (multiples of 5 A, 5 to 185), and one plain sentence. The only path to the dongle stays the existing plan hand-over (and the guarded start),
which reads the request from ONE seam sensor: the manual helper in Manual, the automatic request in Auto. Nothing here ran live; no Home Assistant, dongle or inverter
was touched. The REAL package YAML runs under the same interpreter and the same zone-aware layer as test_ecco_gentle_charge_package.py (its Env, auto=True).

  [1] static    the one selector (Manual first, Manual initial), no new service, switch, button, automation or script, the constants of the law once each, the
                dongle's stop state read in one place and nowhere else, the lowest accepted value is 5 A and every helper range allows 5 to 185 in 5 A steps
  [2] values    all 37 request values 5 to 185 A in 5 A steps: accepted from the manual helper and produced by the automatic law, carried into the plan; values that are
                not multiples of 5 or out of range are refused
  [3] fail-closed  every unreadable, stale or absurd input: the inputs say why, the power wanted is unavailable, a held request never increases and an absent one is
                unavailable (the plan inputs then refuse REQUEST_INVALID and nothing is sent); recovery returns to the law
  [4] tables    hand-computed cases (watts, amps, limits, window, manual window, the last minute) and the hysteresis sequences (a cap-driven decrease at once, a small
                decrease or raise held, a raise when the window end is at risk); an independent Python reference model over random worlds and random sequences
  [5] window    the automatic law derives the same window (source, target, aim, end) as the plan inputs in every kind of world
  [6] status    the plain-English sentences, the dongle's stop states (SUSPENDED with and without a hold, AT_MINIMUM_NOT_SUSPENDED with and without the import-above-ceiling flag,
                RESUMING; unavailable, unknown or any other text is NONE; only while a lease is active), the Stop Needs Owner flag (said first; an absent or unavailable flag is
                OFF), waiting for measurements, no target, target reached, window over, not enough time, on track, behind
  [7] switching Manual / Auto: the plan carries the same eight variables, the plans pass the firmware model's plan check, the manual helper is never written, an unreadable
                selector reads as Manual, a switch back and forth forgets the held value; the guarded start sends the automatic request or refuses REQUEST_INVALID
  [8] closed loop  a synthetic house trace of 1 to 6 kW and a 53.5 W per amp plant (a different efficiency from the law's): the law keeps its own decision-time import
                under the ceiling, reaches the target, holds the lowest current once it is reached and does not flap
  [10] guards   the dongle's slew and the peak window (review fixes HA1, HA2) and, review fix HA5-d, the request sensor's availability against its state over a grid of worlds:
                available exactly when the state renders a number
  [9] mutants   single-line mutants of the kernel, each caught

Test-only. No Home Assistant, no network, no hardware. I/O: reads repo files.
"""

from __future__ import annotations

import math
import random
import re
import sys
import time
from datetime import datetime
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


def check(name: str, ok: bool, detail: str = "") -> None:
    if not ok:
        FAILURES.append(f"FAIL {name} {detail}".rstrip())


LON = ZoneInfo("Europe/London")
D = T.D
BS = T.BS
SN = T.SN
SOC = f"sensor.{D}_ecco_battery_soc"
CAP = "input_number.ecco_battery_model_capacity"
HOUSE = "sensor.ecco_house_power"
PEAK = "sensor.ecco_gentle_house_load_peak_15m"
MODE = "input_select.ecco_gentle_mode"
INP = "sensor.ecco_gentle_auto_inputs"
DESIRED = "sensor.ecco_gentle_desired_power"
AREQ = "sensor.ecco_gentle_auto_request"
STATUS = "sensor.ecco_gentle_auto_status"
SEAM = "sensor.ecco_gentle_request_current"
STOP = f"sensor.{D}_ecco_gentle_stop_state"
TELEM = f"binary_sensor.{D}_telemetry_online"
C230 = T.C230
C210 = f"sensor.{D}_ecco_battery_max_charge"
SMAX = f"number.{D}_gentle_charge_maximum_current"
SMIN = f"number.{D}_gentle_charge_minimum_current"
H_REQ = "input_number.ecco_gentle_request_manual"
H_FLOOR = "input_number.ecco_gentle_floor"
H_IMP = "input_number.ecco_gentle_import_ceiling"
H_BUF = "input_number.ecco_gentle_aim_buffer"
H_MT = "input_number.ecco_gentle_manual_target_soc"
H_MW = "input_datetime.ecco_gentle_manual_window_end"
TZ1_CHARGE = f"sensor.{D}_ecco_timezone1_charge"
TZ1_SOC = f"sensor.{D}_ecco_timezone1_soc"
COMMANDED = SN + "commanded_current"
FORCED = SN + "forced_decreases"
ACTIVE = BS + "active"
HOLDING = BS + "holding"
IMPORT_HIGH = BS + "import_above_ceiling"       # the dongle's standing "import above the ceiling at the lowest current" flag
NEEDS = BS + "stop_needs_owner"                 # the dongle's Stop Needs Owner flag (arrives with the firmware branch; absent reads OFF)
COV = "age_coverage_ratio"       # the attribute of the statistics sensor (PEAK): the share of max_age lying between its oldest and newest stored sample
FIELDS = ("OK", "src", "tgt", "soc", "aim", "end", "left", "lend", "lo", "hi", "whneed", "needw", "needwe", "capw", "needa", "capa", "wpa", "eff", "rstep", "house",
          "done", "over", "dwell")
IX = {n: i for i, n in enumerate(FIELDS)}
STATUS_WAIT = "Waiting for measurements (nothing will increase)."
# the dongle's AT_MINIMUM_NOT_SUSPENDED: what is known (the import is above the ceiling at the lowest current and the charge could not be paused), what to do, what NOT to do
AT_MIN_TAIL = ("The house import is above the ceiling at the lowest current{} and the charge could not be paused. "
               "Reduce the house load or untick Grid on the inverter display; do not press END.")
# AT_MINIMUM_NOT_SUSPENDED while the dongle does NOT report the import above the ceiling (also what it says when the stop record was unreadable): only what is known
AT_MIN_NEUTRAL = ("The charge could not be paused at the lowest current{}; the dongle does not report the house import above the ceiling. "
                  "If the import is high, reduce the house load; do not press END.")
# the Stop Needs Owner flag: the stop could not be written, verified or read (said first); the import is named only when the dongle's own flag says so
NEEDS_SAID = ("The stop of the grid charge source could not be written, verified or read{}. Check the Grid ticks of the TOU slots on the inverter display; do not press END.")
# CHANGED DELIBERATELY (HA-13, review RC d61ffb4): R1 never resumes or re-ticks a stopped grid source (the stop writer ignores SA_RESUME), the stop stays owed to the recovery manager,
# so the old "it will resume when it is safe" promised a charge that does not come
PAUSED_ACTIVE = "Charging is stopped because the house import limit cannot be held; it stays stopped for the rest of this lease and passes to recovery when the lease ends."
PAUSED_HOLD = "Charging is paused and stays paused until the lease ends."

# The constants of the law as THIS suite states them (independently of the package; the package holds them once, in the kernel template).
W_PER_A, EFF, MARGIN_W, HOUSE_X, RAISE_A, MIN_LEFT_S, DWELL_S = 53.5, 0.90, 500.0, 1.2, 10, 60, 600
SLEW_A, COVER_MIN = 40, 0.9          # the dongle's slew (kSlewA) and the least coverage of the peak window at which a raise is taken


def local_epoch(text: str) -> float:
    return datetime.strptime(text, T.P.FMT).replace(tzinfo=LON).timestamp()


def put(e: "T.Env", sets: dict) -> None:
    """Several states at once, then ONE evaluation of the self-reading sensors (so the held value never sees a half-changed world). A value may be (state, attributes)."""
    e._busy = True
    try:
        for ent, val in sets.items():
            if isinstance(val, tuple):
                e.w.set(ent, val[0], val[1])
            else:
                e.w.set(ent, val)
    finally:
        e._busy = False
    e._mirror("batch")


def world(text: str = T.TEXT, start: str = "2026-12-05 01:00:00", mode: str = "Auto", soc=20.0, house=1500.0, peak=None, cap=31.7, tgt=None, full: bool = True, extra: dict | None = None,
          cover=1.0, **kw) -> "T.Env":
    """A healthy world in the window 00:30 to 05:30 (target 80, aim buffer 60 min, import ceiling 11000 W). full=True: the lowest current is 5 A (the floor helper and the
    staged minimum lowered), which is what the kernel supports; full=False: the live minimum of today (floor 120, staged minimum 120). cover: the age_coverage_ratio attribute of the
    15-minute peak sensor (1.0: its window is full; None: the attribute is absent)."""
    e = T.Env(text, start=start, auto=True, **kw)
    if kw.get("arm") is False:      # CHANGED DELIBERATELY (R1): "not armed" is now "Gentle automation off" (the standing setting), the per-session arm is no longer read
        e.w.set("input_boolean.ecco_gentle_automation_enabled", "off")
    sets = {SOC: str(soc), CAP: str(cap), HOUSE: str(house), PEAK: (str(house if peak is None else peak), {COV: cover}), MODE: mode}
    if full:
        sets.update({H_FLOOR: "5.0", SMIN: "5"})
    if tgt is not None:
        sets[TZ1_SOC] = str(tgt)
    sets.update(extra or {})                # in the SAME batch: the first evaluation of the automatic request sees the whole world (no earlier value to hold)
    put(e, sets)
    return e


def kernel(e: "T.Env") -> dict | list:
    v = e.st(INP).split(";")
    if v[0] != "OK" or len(v) != len(FIELDS):
        return v
    return {n: v[i] for i, n in enumerate(FIELDS)}


def fnum(e: "T.Env", ent: str) -> float:
    return float(e.st(ent))


def ceil5(x: float) -> int:
    return int(math.ceil(x)) * 5


def floor5(x: float) -> int:
    return int(math.floor(x)) * 5


def ref_inputs(e: "T.Env", end: str = "2026-12-05 05:30:00", tgt: float | None = None) -> dict:
    """The law, written again from its description (valid inputs only): what the kernel must say for the world `e` is in."""
    now = e.w.t
    end_ts = local_epoch(end)
    bf = fnum(e, H_BUF)
    tg = fnum(e, TZ1_SOC) if tgt is None else tgt
    soc = fnum(e, SOC)
    aim = end_ts - bf * 60
    lend = end_ts - now
    la = aim - now
    left = la if la >= MIN_LEFT_S else max(lend, MIN_LEFT_S)
    done = tg > 0 and soc >= tg
    over = lend < MIN_LEFT_S
    live = not done and not over
    whneed = max(tg - soc, 0) / 100 * fnum(e, CAP) * 1000
    needw = whneed / ((left / 3600) * EFF) if live else 0.0
    needwe = whneed / (max(lend, MIN_LEFT_S) / 3600 * EFF) if live else 0.0
    house = max(fnum(e, HOUSE), fnum(e, PEAK))
    capw = fnum(e, H_IMP) - MARGIN_W - HOUSE_X * house
    needa = ceil5(needw / W_PER_A / 5) if needw > 0 else 0
    capa = floor5(max(capw / W_PER_A / 5, 0))
    lo = ceil5(max(fnum(e, H_FLOOR), fnum(e, SMIN)) / 5)
    hi = floor5(min(fnum(e, C230) if e.st(BS + "snapshot_valid") != "on" else fnum(e, SN + "original_current"), fnum(e, C210), fnum(e, SMAX), 185) / 5)
    return dict(tgt=tg, soc=soc, aim=aim, end=end_ts, left=left, lend=lend, lo=lo, hi=hi, whneed=whneed, needw=needw, needwe=needwe, capw=capw, needa=needa, capa=capa,
                house=house, done=done, over=over)


def ref_up(act: str, cmd) -> str:
    """The raise mode of the request: free (no lease), bounded (a lease and a readable commanded current) or frozen (anything else)."""
    if act == "off":
        return "free"
    ok = act == "on" and isinstance(cmd, int) and 5 <= cmd <= 185 and cmd % 5 == 0
    return "bounded" if ok else "frozen"


def ref_request(prev: int | None, k: dict, held: float, up: str = "free", cmd: int | None = None, cov: float | None = 1.0) -> int | None:
    """The request the law must give (None: unavailable). up / cmd / cov: the dongle's lease, its commanded current and the peak window's coverage."""
    lo, hi = k["lo"], k["hi"]
    fin = k["done"] or k["over"]
    t = lo if fin else min(max(min(k["needa"], k["capa"]), lo), hi)
    can_up = cov is not None and COVER_MIN <= cov <= 10 and up != "frozen"
    if fin:
        v = t
    elif prev is None:
        v = t if can_up else None
    else:
        pc = min(max(prev, lo), hi)
        if t < pc:
            v = t if (k["capa"] < pc or (pc - t >= RAISE_A and held >= DWELL_S)) else pc
        elif t > pc and can_up:
            v = t if (pc * W_PER_A < k["needwe"] or (t - pc >= RAISE_A and held >= DWELL_S)) else pc
        else:
            v = pc
    if v is not None and up == "bounded":
        v = min(v, max(min(hi, cmd + SLEW_A), lo))
    return v


def ref_desired(k: dict) -> int:
    return int(round(max(min(k["needw"], k["capw"]), 0)))


def req(e: "T.Env") -> str:
    return e.st(AREQ)


# ---------------------------------------------------------------------------------------------------------------------------------------
# [1] static
# ---------------------------------------------------------------------------------------------------------------------------------------
def static(text: str) -> None:
    pkg = yaml.safe_load(text)
    base = T.yaml.safe_load(T.TEXT)
    code = "\n".join(l for l in text.splitlines() if not l.lstrip().startswith("#"))
    sel = pkg.get("input_select") or {}
    check("1 exactly one selector", set(sel) == {"ecco_gentle_mode"}, str(sel))
    m = sel.get("ecco_gentle_mode", {})
    # CHANGED DELIBERATELY (R1, L5): the selector has no initial (restored); an unset selector shows its first option, Manual
    check("1 selector options Manual then Auto, first option Manual, no initial (restored across a restart)", m.get("options") == ["Manual", "Auto"] and "initial" not in m, str(m))
    ids = sorted(a["id"] for a in pkg["automation"])
    # CHANGED DELIBERATELY (R1, L5): the one new automation is the first-run seed of the owner's helpers (no scheduler, no unattended start, no writer of the dongle)
    check("1 no new automation but the first-run seed (no scheduler, no unattended start)", ids == ["ecco_gentle_alert_notices", "ecco_gentle_lease_bookkeeping", "ecco_gentle_plan_handover",
                                                                                                 "ecco_gentle_seed_defaults", "ecco_gentle_write_enable_cleanup", "ecco_gentle_write_enable_override_interlock"], str(ids))
    check("1 the guarded start is still the only script", sorted(pkg["script"]) == ["ecco_gentle_charge_start_guarded"])
    check("1 no new booleans, numbers, texts or date-times", set(pkg["input_boolean"]) == set(base["input_boolean"]) and set(pkg["input_number"]) == set(base["input_number"])
          and set(pkg["input_text"]) == set(base["input_text"]) and set(pkg["input_datetime"]) == set(base["input_datetime"]))
    sensors = {it["name"] for blk in pkg["template"] if "sensor" in blk for it in blk["sensor"]}
    check("1 the kernel sensors", {"ECCO Gentle Auto Inputs", "ECCO Gentle Desired Power", "ECCO Gentle Auto Request", "ECCO Gentle Auto Status"} <= sensors, str(sorted(sensors)))
    kern = [it for blk in pkg["template"] if "sensor" in blk for it in blk["sensor"] if it["name"] in
            ("ECCO Gentle Auto Inputs", "ECCO Gentle Desired Power", "ECCO Gentle Auto Request", "ECCO Gentle Auto Status")]
    check("1 a kernel sensor carries no action of any kind (it only computes)", all("action" not in yaml.safe_dump(it) for it in kern))
    stat = [s for s in pkg.get("sensor", []) if s.get("platform") == "statistics"]
    check("1 the 15-minute household peak is one statistics sensor over the canonical house load (value_max, 15 minutes)",
          len(stat) == 1 and stat[0]["entity_id"] == "sensor.ecco_house_power" and stat[0]["state_characteristic"] == "value_max" and stat[0]["max_age"] == {"minutes": 15}, str(stat))
    # the constants of the law: each stated once, in the kernel template, with its label
    for name, val in (("W_PER_A", "53.5"), ("EFF", "0.90"), ("MARGIN_W", "500"), ("HOUSE_X", "1.2"), ("RAISE_A", "10"), ("MIN_LEFT_S", "60"), ("DWELL_S", "600")):
        check(f"1 constant {name} = {val} is set exactly once", code.count("{%- set " + name + " = " + val + " -%}") == 1, name)
    check("1 53.5 appears once in the code (the other sensors read it from the kernel's output)", len(re.findall(r"\b53\.5\b", code)) == 1, str(re.findall(r"\b53\.5\b", code)))
    check("1 the 53.5 W per A constant is labelled MEASURED at 120 A and 150 A and an ESTIMATE below", "MEASURED on 6 Dec 2026 at 120 A (6412 W) and 150 A (8039 W)" in text and "ESTIMATE" in text)
    check("1 the stop state is named in exactly one place of the code", code.count("ecco_gentle_stop_state") == 1, str(code.count("ecco_gentle_stop_state")))
    check("1 the stop state is read only by the status sentence", "ecco_gentle_stop_state" in yaml.safe_dump(
        [it for it in kern if it["name"] == "ECCO Gentle Auto Status"][0]) and all("ecco_gentle_stop_state" not in yaml.safe_dump(it) for it in kern if it["name"] != "ECCO Gentle Auto Status"))
    check("1 the comment says the stop state arrives with the firmware branch", "arrives with the firmware branch" in text)
    # review fixes HA1 / HA2 / HA3: the dongle's slew and the peak window's coverage are named once, in the request sensor, and nothing else reads those entities
    reqs = [it for it in kern if it["name"] == "ECCO Gentle Auto Request"][0]["state"]
    check("1 SLEW_A (40 A) and COVER_MIN (0.9) are each set once, in the request sensor (they are facts of the dongle and of the statistics platform, not constants of the law)",
          code.count("{%- set SLEW_A = 40 -%}") == 1 and code.count("{%- set COVER_MIN = 0.9 -%}") == 1 and "SLEW_A = 40" in reqs and "COVER_MIN = 0.9" in reqs, "")
    reqit = [it for it in kern if it["name"] == "ECCO Gentle Auto Request"][0]
    check("1 the peak window's coverage is read from the statistics attribute age_coverage_ratio by the request sensor only: its state and (review fix HA5-d) its availability",
          code.count("state_attr('sensor.ecco_gentle_house_load_peak_15m', 'age_coverage_ratio')") == 2 and "age_coverage_ratio" in reqs and "age_coverage_ratio" in reqit["availability"]
          and all("age_coverage_ratio" not in yaml.safe_dump(it) for it in kern if it is not reqit))
    # CHANGED DELIBERATELY (R1, L5): the plan hand-over reads the commanded current once more (the reset hold clamps its request to it), so the count is 5
    check("1 the commanded current is read by the request sensor (state and availability), the status sentence and the hand-over's reset hold only", code.count("sensor.ecco_clock_dongle_gentle_charge_commanded_current") == 5 and "commanded_current" in reqs
          and "commanded_current" in reqit["availability"] and all("commanded_current" not in yaml.safe_dump(it) for it in kern if it["name"] in ("ECCO Gentle Auto Inputs", "ECCO Gentle Desired Power")),
          str(code.count("sensor.ecco_clock_dongle_gentle_charge_commanded_current")))
    check("1 the availability repeats the state's gate: the same 0.9 and 10 for the window, the same lease and commanded-current reads (the grid in [10] compares them)",
          re.findall(r"window >= ([0-9.]+) and window <= ([0-9.]+)", reqit["availability"]) == [("0.9", "10")] and "cov >= COVER_MIN and cov <= 10" in reqs
          and "lease == 'off' or (lease == 'on'" in reqit["availability"] and "act == 'off'" in reqs)
    # review fix HA5-b / HA5-c: the Stop Needs Owner flag is read by the status sentence once and by its own alert sentinel (availability and state), nowhere else; ON only, so
    # that an absent, unknown or unavailable flag reads OFF in the sentence; the import flag is read by the status sentence as ON only as well
    SNO = "binary_sensor.ecco_clock_dongle_gentle_charge_stop_needs_owner"
    statit = [it for it in kern if it["name"] == "ECCO Gentle Auto Status"][0]
    sentinel = [it for blk in pkg["template"] if "binary_sensor" in blk for it in blk["binary_sensor"] if it["name"] == "ECCO Gentle Alert Stop Needs Owner"]
    check("1 the Stop Needs Owner flag is named once by the status sentence and twice by its own alert sentinel, nowhere else", code.count(SNO) == 3 and yaml.safe_dump(statit).count(SNO) == 1
          and len(sentinel) == 1 and yaml.safe_dump(sentinel[0]).count(SNO) == 2, str(code.count(SNO)))
    check("1 the status sentence reads the Stop Needs Owner flag and the import flag as ON only (anything else, an absent entity too, is OFF)",
          "{%- set needs_owner = is_state('" + SNO + "', 'on') -%}" in statit["state"]
          and "{%- set import_high = is_state('binary_sensor.ecco_clock_dongle_gentle_charge_import_above_ceiling', 'on') -%}" in statit["state"])
    check("1 the Stop Needs Owner sentence is the first row of the ladder (also with no lease and while idle)", re.search(r"\{%- if needs_owner -%\}The stop of the grid charge source", statit["state"]) is not None)
    check("1 the comment says the Stop Needs Owner flag arrives with the firmware branch and an absent flag is OFF", "Stop Needs Owner flag" in text and "arrive with the firmware branch" in text and "NONE and OFF" in text)
    check("1 the 'Reduced to' false reading after a restart or reconnect is documented as an accepted limit (review note HA5-e)",
          "ACCEPTED LIMIT (review note HA5-e)" in text and "ESPHome API reconnect" in text and "accepted limit, see `stepped` below" in text)
    check("1 the forced-decrease counter is read by the status sentence only", code.count("sensor.ecco_clock_dongle_gentle_charge_forced_decreases") == 2 and "forced_decreases" not in reqs)
    check("1 the comment states the raise bound, the window gate and why a cap-driven decrease stays immediate (HA1, HA2, HA4)", all(x in text for x in (
        "THE DONGLE'S SLEW (review fix HA1)", "THE HOUSE-PEAK WINDOW (review fix HA2)", "Review note HA4", "latent RAISE")))
    check("1 the auto request reads its own previous state (this), nothing is stored in a helper", "this.state" in code and "set_value" not in
          yaml.safe_dump([it for it in kern if it["name"] == "ECCO Gentle Auto Request"]))
    inum = pkg["input_number"]
    for k in ("ecco_gentle_request_manual", "ecco_gentle_floor"):
        check(f"1 helper {k} takes 5 to 185 in steps of 5 (37 values)", (inum[k]["min"], inum[k]["max"], inum[k]["step"]) == (5, 185, 5), str(inum[k]))
    seed = {s["target"]["entity_id"].split(".", 1)[1]: s["data"]["value"] for a in pkg["automation"] if a["id"] == "ecco_gentle_seed_defaults" for s in a["actions"] if s.get("action") == "input_number.set_value"}
    check("1 the live minimum stays 120 A (the first-run seed values; the helpers have no initial)", seed.get("ecco_gentle_request_manual") == 120 and seed.get("ecco_gentle_floor") == 120
          and "initial" not in inum["ecco_gentle_request_manual"] and "initial" not in inum["ecco_gentle_floor"])
    check("1 the 11000 W cap is untouched", inum["ecco_gentle_import_ceiling"]["max"] == 11000 and "im > 11000" in text)
    check("1 the header names Manual and Auto", "AUTOMATIC MODE" in text and "THE REQUEST-SOURCE SEAM" in text)
    # the seam: the one place that names the request source
    seam = [it for blk in pkg["template"] if "sensor" in blk for it in blk["sensor"] if it["name"] == "ECCO Gentle Request Current"]
    check("1 one seam sensor, Manual or Auto", len(seam) == 1 and "sensor.ecco_gentle_auto_request" in seam[0]["state"] and "input_number.ecco_gentle_request_manual" in seam[0]["state"]
          and "input_select.ecco_gentle_mode" in seam[0]["state"])
    check("1 nothing else but the seam, the status and the kernel reads the manual helper", len(re.findall(r"states\('input_number.ecco_gentle_request_manual'\)", code)) == 3, str(len(re.findall(r"input_number.ecco_gentle_request_manual", code))))
    card_parity(pkg)


GENTLE_TS = ROOT / "frontend" / "ecco-energy-actions-card" / "src" / "plan" / "gentleAuto.ts"


def card_parity(pkg: dict) -> None:
    """The card's Gentle block (frontend/ecco-energy-actions-card/src/plan/gentleAuto.ts) names exactly entities this package defines, with the same range and options."""
    import json
    ts = GENTLE_TS.read_text(encoding="utf-8")
    m = re.search(r"// BEGIN GENTLE_IDS_JSON\nexport const GENTLE_IDS = (\{.*?\}) as const;\n// END GENTLE_IDS_JSON", ts, re.S)
    check("1 the card names its Gentle entities in one JSON block", m is not None)
    if m is None:
        return
    ids = json.loads(m.group(1))
    sensors = {"sensor." + it["unique_id"] for blk in pkg["template"] if "sensor" in blk for it in blk["sensor"]}
    defined = ({"input_number." + k for k in pkg["input_number"]} | {"input_datetime." + k for k in pkg["input_datetime"]} | {"input_select." + k for k in pkg["input_select"]} | sensors)
    check("1 every entity the card reads or writes is defined by the package", all(v in defined for v in ids.values()), str({k: v for k, v in ids.items() if v not in defined}))
    check("1 the card names exactly these six entities", sorted(ids) == ["auto_request", "finish_time", "manual_current", "mode", "status", "target_soc"], str(sorted(ids)))
    check("1 the card's selector, current, target and finish are the package's helpers", ids["mode"] == "input_select.ecco_gentle_mode" and ids["manual_current"] == "input_number.ecco_gentle_request_manual"
          and ids["target_soc"] == "input_number.ecco_gentle_manual_target_soc" and ids["finish_time"] == "input_datetime.ecco_gentle_manual_window_end"
          and ids["auto_request"] == AREQ and ids["status"] == STATUS, str(ids))
    rng = tuple(int(re.search(r"export const GENTLE_CURRENT_" + k + r" = (\d+);", ts).group(1)) for k in ("MIN", "MAX", "STEP"))
    cur = pkg["input_number"]["ecco_gentle_request_manual"]
    check("1 the card's current range is the package's manual helper (5 to 185 A in steps of 5 A)", rng == (cur["min"], cur["max"], cur["step"]) == (5, 185, 5), str(rng))
    tgt = pkg["input_number"]["ecco_gentle_manual_target_soc"]
    check("1 the card's target range is the package's (0 to 100, whole percent)", (tgt["min"], tgt["max"], tgt["step"]) == (0, 100, 1) and "v >= 0 && v <= 100" in ts, str(tgt))
    check("1 the card's modes are the selector's options", re.search(r'GENTLE_MODES: readonly GentleMode\[\] = \["Manual", "Auto"\];', ts) is not None
          and pkg["input_select"]["ecco_gentle_mode"]["options"] == ["Manual", "Auto"])
    check("1 the finish helper is time only (the card sends a time of day)", pkg["input_datetime"]["ecco_gentle_manual_window_end"].get("has_time") is True and not pkg["input_datetime"]["ecco_gentle_manual_window_end"].get("has_date"))


# ---------------------------------------------------------------------------------------------------------------------------------------
# [2] the 37 values
# ---------------------------------------------------------------------------------------------------------------------------------------
def values(text: str) -> None:
    VALUES = list(range(5, 190, 5))
    check("2 there are 37 values", len(VALUES) == 37 and VALUES[0] == 5 and VALUES[-1] == 185)
    # Manual: each value is carried by the plan inputs
    e = T.Env(text, start="2026-12-05 01:00:00")
    e.w.set(H_FLOOR, "5.0")
    e.w.set(SMIN, "5")
    for v in VALUES:
        e.w.set(H_REQ, f"{float(v)}")
        p = e.plan()
        check(f"2 manual {v} A is carried", p[0] == "OK" and p[7] == str(v) and e.st(SEAM) == f"{float(v)}", f"{v}: {e.st(T.PLAN)}")
    # Auto: each value is produced by the law (the cap sets it: the need is far above)
    a = world(text, start="2026-12-05 02:30:00", soc=5.0, tgt=100)
    for v in VALUES:
        house = (10500 - v * W_PER_A - 1) / HOUSE_X
        put(a, {HOUSE: f"{house:.1f}", PEAK: f"{house:.1f}", MODE: "Manual"})
        put(a, {MODE: "Auto"})
        k = kernel(a)
        check(f"2 auto {v} A: the kernel is readable and wants more than the cap", isinstance(k, dict) and int(k["needa"]) >= 185 and int(k["capa"]) == v, str(k))
        check(f"2 auto {v} A is produced", req(a) == str(v) and a.plan()[:1] == ["OK"] and a.plan()[7] == str(v), f"{v}: {req(a)} {a.st(T.PLAN)}")
    # values that are not on the grid, below 5 or above 185 are refused
    for val in ("0", "4", "6", "12.5", "187", "190", "-5", "nan", "inf", "unknown", "unavailable", ""):
        e.w.set(H_REQ, val)
        check(f"2 manual {val!r} is refused", e.plan()[:2] == ["BAD", "REQUEST_INVALID"], e.st(T.PLAN))
    e.w.set(H_FLOOR, "120.0")
    e.w.set(SMIN, "120")
    e.w.set(H_REQ, "5.0")
    check("2 5 A against the live minimum of 120 A is refused out of range", e.plan()[:2] == ["BAD", "REQUEST_OUT_OF_RANGE"], e.st(T.PLAN))
    e.w.set(H_REQ, "120.0")
    check("2 120 A against the live minimum is accepted", e.plan()[:1] == ["OK"], e.st(T.PLAN))


# ---------------------------------------------------------------------------------------------------------------------------------------
# [3] fail-closed
# ---------------------------------------------------------------------------------------------------------------------------------------
BAD_CASES = [
    # (label, {entity: value}, kernel code)
    ("no grid slot and no manual pair", {TZ1_CHARGE: "None"}, "WINDOW_UNDERIVABLE"),
    *[(f"target {v}", {TZ1_SOC: v}, "TARGET_INVALID") for v in ("0", "101", "nan", "unknown", "unavailable")],
    *[(f"aim buffer {v}", {H_BUF: v}, "BUFFER_INVALID") for v in ("-5", "121", "nan", "unknown")],
    *[(f"import ceiling {v}", {H_IMP: v}, "IMPORT_INVALID") for v in ("2999", "11001", "12000", "nan", "inf", "unknown")],
    *[(f"floor {v}", {H_FLOOR: v}, "FLOOR_INVALID") for v in ("4", "123", "190", "nan", "unknown")],
    *[(f"register 230 {v}", {C230: v}, "LIMITS_UNREADABLE") for v in ("unknown", "unavailable", "nan", "119", "190")],
    *[(f"register 210 {v}", {C210: v}, "LIMITS_UNREADABLE") for v in ("unknown", "nan", "59", "401")],
    *[(f"staged maximum {v}", {SMAX: v}, "LIMITS_UNREADABLE") for v in ("unknown", "nan", "4", "190")],
    *[(f"staged minimum {v}", {SMIN: v}, "LIMITS_UNREADABLE") for v in ("unknown", "nan", "4", "190")],
    ("floor above the highest allowed", {H_FLOOR: "185.0", SMAX: "150"}, "RANGE_UNUSABLE"),
    ("staged minimum above the staged maximum", {SMIN: "170", SMAX: "150"}, "RANGE_UNUSABLE"),
    ("telemetry offline", {TELEM: "off"}, "TELEMETRY_OFFLINE"),
    ("telemetry unavailable", {TELEM: "unavailable"}, "TELEMETRY_OFFLINE"),
    *[(f"battery SOC {v}", {SOC: v}, "SOC_UNKNOWN") for v in ("unknown", "unavailable", "nan", "inf", "101", "-1")],
    *[(f"battery capacity {v}", {CAP: v}, "CAPACITY_UNKNOWN") for v in ("unknown", "unavailable", "nan", "4", "101")],
    *[(f"house load {v}", {HOUSE: v}, "HOUSE_UNKNOWN") for v in ("unknown", "unavailable", "nan", "-1", "inf")],
    *[(f"house peak {v}", {PEAK: v}, "HOUSE_UNKNOWN") for v in ("unknown", "unavailable", "nan", "-1")],
]


def fail_closed(text: str) -> None:
    e = world(text, soc=20.0)
    good = req(e)
    check("3 the good world gives a request (115 A)", good == "115", good)
    for label, sets, code in BAD_CASES:
        old = {ent: e.st(ent) for ent in sets}
        # a held value: the previous request is kept, never increased, and the status says it is waiting (or that no target is set)
        put(e, sets)
        k = kernel(e)
        check(f"3 {label}: the inputs say {code}", isinstance(k, list) and k[0] == "BAD" and k[1] == code, e.st(INP))
        check(f"3 {label}: the power wanted is unavailable (never a guessed 0 W)", e.st(DESIRED) == "unavailable", e.st(DESIRED))
        check(f"3 {label}: the held request is kept", req(e) == good and e.st(SEAM) == good, f"{req(e)} {e.st(SEAM)}")
        st = e.st(STATUS)
        want = "No charge target or finish time is set." if code in ("WINDOW_UNDERIVABLE", "TARGET_INVALID") else STATUS_WAIT
        check(f"3 {label}: the status says so", st == want, st)
        # no previous value: unavailable, so the plan inputs refuse REQUEST_INVALID and nothing is sent
        put(e, {MODE: "Manual"})
        put(e, {MODE: "Auto"})
        # the plan inputs check the dongle's limits and the floor BEFORE the request, so those cases refuse with their own code; every other case reaches REQUEST_INVALID
        early = bool(set(sets) & {H_FLOOR, C230, C210, SMAX, SMIN})
        check(f"3 {label}: no previous value -> the request is unavailable and the plan is refused (nothing is sent)",
              req(e) == "unavailable" and e.plan()[0] == "BAD" and (early or e.plan()[1] == "REQUEST_INVALID"), f"{req(e)} {e.st(T.PLAN)}")
        put(e, old)
        check(f"3 {label}: recovery returns to the law", req(e) == "115" and e.plan()[:1] == ["OK"], f"{req(e)} {e.st(T.PLAN)}")
    # a held value across a long unreadable stretch is never raised, even when the window gets tighter
    h = world(text, soc=20.0)
    held = req(h)
    put(h, {SOC: "unknown"})
    h.run(1500)
    check("3 a held request never increases over 25 minutes unreadable", req(h) == held, f"{held} -> {req(h)}")
    put(h, {SOC: "20.0"})
    check("3 the law resumes when the input returns (and may raise: the window is tighter now)", int(req(h)) >= int(held), f"{held} -> {req(h)}")
    # the plan hand-over sends nothing while the automatic request is unavailable
    u = world(text, soc="unknown")
    put(u, {BS + "active": "on"})
    u.run(900)
    check("3 the hand-over sends nothing while the automatic request is unavailable", not u.log("esphome."), str(u.log("esphome.")))
    check("3 and says why", u.result().startswith("PLAN NOT SENT - REQUEST_INVALID"), u.result())
    # Manual mode never reads the automatic request, whatever it is
    mm = world(text, mode="Manual", soc="unknown")
    mm.w.set(H_REQ, "120.0")
    check("3 Manual mode ignores an unreadable kernel", mm.st(SEAM) == "120.0" and mm.plan()[:1] == ["OK"], f"{mm.st(SEAM)} {mm.st(T.PLAN)}")
    check("3 the automatic request is unavailable in Manual mode", req(mm) == "unavailable", req(mm))
    for sel in ("unknown", "unavailable", "", "auto", "AUTO"):
        mm.w.set(MODE, sel)
        mm.w.set(H_REQ, "125.0")
        check(f"3 an unreadable or misspelt selector ({sel!r}) reads as Manual", mm.st(SEAM) == "125.0", mm.st(SEAM))


# ---------------------------------------------------------------------------------------------------------------------------------------
# [4] tables
# ---------------------------------------------------------------------------------------------------------------------------------------
def tables(text: str) -> None:
    def case(label, expect_inputs: dict, expect_request, expect_desired, **kw):
        e = world(text, extra=kw.pop("sets", {}), **kw)
        k = kernel(e)
        if not isinstance(k, dict):
            check(f"4 {label}: the kernel is readable", False, e.st(INP))
            return e
        for f, v in expect_inputs.items():
            check(f"4 {label}: {f}", k[f] == str(v), f"{f} {k[f]} != {v}")
        check(f"4 {label}: request", req(e) == str(expect_request), f"{req(e)} != {expect_request}")
        if expect_desired is not None:
            check(f"4 {label}: power wanted", abs(int(e.st(DESIRED)) - expect_desired) <= 2, f"{e.st(DESIRED)} != {expect_desired}")
        return e

    # 1 h after the start of the window 00:30-05:30; aim 04:30; 31.7 kWh. whneed = 60 % of 31.7 kWh = 19020 Wh; needw = 19020 / (3.5 h * 0.9) = 6038 W = 112.9 A -> 115 A.
    case("default", dict(needa=115, capa=160, lo=5, hi=185, src="tou", tgt=80), 115, 6039)                     # capw = 11000 - 500 - 1.2 * 1500 = 8700 W = 162.6 A -> 160 A
    case("house 6 kW", dict(needa=115, capa=60), 60, 3300, house=6000.0)                                        # capw = 11000 - 500 - 7200 = 3300 W = 61.7 A -> 60 A
    case("the 15-minute peak counts", dict(capa=60), 60, 3300, house=1500.0, peak=6000.0)
    case("a burst that just began counts", dict(capa=60), 60, 3300, house=6000.0, peak=1500.0)
    case("nearly there (79 %)", dict(needa=5, whneed=317), 5, 101, soc=79.0)                                    # 317 Wh / 3.15 h = 100.6 W
    case("target reached", dict(done=1, needa=0, whneed=0), 5, 0, soc=80.0)
    case("above the target", dict(done=1), 5, 0, soc=85.0)
    case("live minimum 120 A (floor 120, staged minimum 120)", dict(needa=115, lo=120, hi=185), 120, 6039, full=False)
    case("floor 125, staged minimum 130", dict(lo=130), 145, None, full=False, soc=5.0, sets={H_FLOOR: "125.0", SMIN: "130"})
    # soc 5: whneed = 75 % * 31.7 kWh = 23775 Wh; needw = 7547 W = 141.1 A -> 145 A
    case("limits: original 170, register 210 165, staged maximum 160", dict(hi=160), 160, None, soc=1.0, start="2026-12-05 03:30:00",
         sets={C230: "170", C210: "165", SMAX: "160"})                                                         # 1 h to the aim: the need is far above every limit
    case("manual window (no grid slot): 70 % by 04:30, aim 03:30", dict(src="manual", tgt=70, needa=135, capa=160), 135, None,
         sets={TZ1_CHARGE: "None", H_MT: "70.0", H_MW: "04:30:00"})                                              # 15850 Wh / (2.5 h * 0.9) = 7044 W = 131.7 A -> 135 A
    case("aim buffer 0: the whole 4 h 30 min is the time", dict(needa=90), 90, None, sets={H_BUF: "0.0"})         # 19020 Wh / (4.5 h * 0.9) = 4696 W = 87.8 A -> 90 A
    case("past the aim: the time left is the time to the window end", dict(needa=400, capa=160), 160, None, start="2026-12-05 04:30:30")
    # the window is over (under a minute left): the lowest current, nothing wanted
    case("window over", dict(over=1, needa=0), 5, 0, start="2026-12-05 05:29:30")
    # --- hysteresis sequences (literal) ----------------------------------------------------------------------------------------------------------
    e = world(text)
    seq = []

    def step(label, sets, want):
        put(e, sets)
        seq.append((label, req(e)))
        check(f"4 sequence {label}", req(e) == str(want), f"{req(e)} != {want}")

    step("start (115 A)", {}, 115)
    step("house 6 kW: a cap below the previous value is taken at once", {HOUSE: "6000.0", PEAK: "6000.0"}, 60)
    step("the burst is over but the 15-minute peak holds", {HOUSE: "1500.0"}, 60)
    # 60 A (3210 W) cannot finish by the window end (needwe 4696 W), so the raise of 55 A is taken at once: the dwell never holds back a raise the window end needs
    step("the peak ages out: a raise of 55 A that the window end needs is taken at once", {PEAK: "1500.0"}, 115)
    # the dwell: an unforced change waits 600 s after the last change of the request
    d = world(text, house=4290.0)
    check("4 dwell: soc 20 and the cap at 100 A (house 4.29 kW: capw 5352 W) gives 100 A", req(d) == "100", req(d))
    put(d, {HOUSE: "1500.0", PEAK: "1500.0"})
    # a raise of 15 A (needa 115); 100 A (5350 W) still finishes by the window end (needwe 4696 W): not at risk, so it waits for the dwell
    check("4 dwell: a raise of 15 A that is not at risk is held at the same instant", req(d) == "100", req(d))
    d.run(540)
    check("4 dwell: and after 9 minutes", req(d) == "100", req(d))
    d.run(120)
    check("4 dwell: and taken once the request has been unchanged for 600 s (01:11, needa 120)", req(d) == "120", req(d))
    d = world(text)
    put(d, {SOC: "30.0"})
    # soc 30: 15850 Wh; 5032 W = 94 A (needa 95) at 01:00:01, 5310 W = 99.2 A (needa 100) at 01:11:00: a discretionary decrease of 15 to 20 A, never forced by the cap
    check("4 dwell: a discretionary decrease of 20 A is held at the same instant", req(d) == "115", req(d))
    d.run(660)
    check("4 dwell: and taken after the dwell (needa 100 at 01:11)", req(d) == "100", req(d))
    d = world(text)
    put(d, {SOC: "25.0"})
    d.run(660)
    check("4 dwell: a decrease of 5 A (needa 110 at 01:11) is never taken, dwell or not", req(d) == "115", req(d))
    e2 = world(text, house=5800.0)
    check("4 sequence 2 start: house 5.8 kW gives 65 A", req(e2) == "65", req(e2))
    put(e2, {HOUSE: "6000.0", PEAK: "6000.0"})
    check("4 sequence 2: the cap falls to 60 A at once", req(e2) == "60", req(e2))
    put(e2, {HOUSE: "5800.0", PEAK: "5800.0"})
    # raise 5 A, and the previous value (60 A = 3210 W) cannot finish by the window end (needwe = 4696 W): the raise is taken
    check("4 sequence 2: a small raise is taken when the window end is at risk", req(e2) == "65", req(e2))
    e3 = world(text, soc=69.5)
    check("4 sequence 3 start: soc 69.5 gives 20 A", req(e3) == "20", req(e3))
    put(e3, {SOC: "68.1"})
    # needa is 25 A now, but 20 A (1070 W) finishes by the window end (needwe 931 W): a raise of 5 A is held
    check("4 sequence 3: a small raise is held when the previous value still finishes by the window end", req(e3) == "20", req(e3))
    put(e3, {SOC: "66.0"})
    check("4 sequence 3: a raise of 10 A is taken", req(e3) == "30", req(e3))
    put(e3, {SOC: "80.0"})
    check("4 sequence 3: the target reached drops to the lowest current at once", req(e3) == "5", req(e3))
    # the lowest and highest values: clamps hold the previous value inside the limits when they move
    e4 = world(text, soc=1.0, start="2026-12-05 03:30:00", house=100.0)
    check("4 sequence 4 start: the need is above every limit -> 185 A", req(e4) == "185", req(e4))
    put(e4, {SMAX: "150"})
    check("4 sequence 4: a lower staged maximum clamps the request at once", req(e4) == "150", req(e4))
    put(e4, {SMAX: "185", H_FLOOR: "170.0", SMIN: "170"})
    check("4 sequence 4: a higher floor lifts the request", req(e4) == "185", req(e4))
    # --- the reference model over random worlds and random sequences -----------------------------------------------------------------------------
    rnd = random.Random(20261206)
    starts = ["2026-12-05 00:40:00", "2026-12-05 01:00:00", "2026-12-05 02:30:00", "2026-12-05 03:55:00", "2026-12-05 04:29:00", "2026-12-05 04:31:00", "2026-12-05 05:10:00",
              "2026-12-05 05:28:30"]
    bad = 0
    n = 0
    for s in starts:
        e = world(text, start=s)
        for i in range(24):
            if i % 8 == 0:
                put(e, {MODE: "Manual"})
            # time passes between some steps (never past the window): the dwell and the aim move
            gap = rnd.choice([0, 0, 0, 60, 300, 700])
            if gap and e.w.t + gap < local_epoch("2026-12-05 05:27:00"):
                e.run(gap)
            sets = {MODE: "Auto", SOC: f"{rnd.choice([rnd.uniform(0, 99), rnd.randint(0, 100)]):.1f}", HOUSE: f"{rnd.choice([rnd.uniform(0, 7000), 800, 6000]):.1f}",
                    CAP: f"{rnd.choice([31.7, 10.0, 62.5]):.1f}", H_IMP: f"{rnd.choice([11000, 11000, 8000, 5000, 3000]):.1f}",
                    H_BUF: f"{rnd.choice([0, 60, 60, 30, 120]):.1f}"}
            # the dongle's lease and commanded current, and the coverage of the peak window: free / bounded / frozen raises, a populated or an empty window
            act = rnd.choice(["off", "off", "on", "on", "unknown"])
            cmdv = rnd.choice([5, 60, 120, 160, 185, "unknown", "12"]) if act == "on" else rnd.choice([120, "unknown"])
            cov = rnd.choice([1.0, 1.0, 1.0, 0.95, 0.9, 0.89, 0.5, 0.0, None])
            sets[PEAK] = (f"{max(float(sets[HOUSE]), rnd.choice([0.0, float(sets[HOUSE]), rnd.uniform(0, 8000)])):.1f}", {COV: cov})
            sets[ACTIVE] = act
            sets[COMMANDED] = str(cmdv)
            sets[H_FLOOR] = f"{rnd.choice([5, 5, 120, 60, 185]):.1f}"
            sets[SMIN] = str(rnd.choice([5, 5, 120, 60]))
            sets[SMAX] = str(rnd.choice([185, 185, 160, 100, 5]))
            before = req(e)
            prev = int(before) if before.isdigit() else None          # the held value the sensor reads as `this` in the next evaluation
            held = e.w.t - e.w.changed_at.get(AREQ, e.w.t)
            put(e, sets)
            k = kernel(e)
            if not isinstance(k, dict):
                ok = k[1] == "RANGE_UNUSABLE" and req(e) == (str(prev) if prev is not None else "unavailable")
                if not ok:
                    bad += 1
                    check(f"4 random {s} #{i}: an unusable range holds the previous request", False, f"{e.st(INP)} prev {prev} got {req(e)}")
                continue
            r = ref_inputs(e)
            n += 1
            ok = (int(k["needa"]), int(k["capa"]), int(k["lo"]), int(k["hi"]), int(k["done"]), int(k["over"])) == (r["needa"], r["capa"], r["lo"], r["hi"], int(r["done"]), int(r["over"]))
            ok = ok and all(abs(int(k[f]) - round(r[f])) <= 1 for f in ("whneed", "needw", "needwe", "capw"))
            want = ref_request(prev, r, held, ref_up(act, cmdv if isinstance(cmdv, int) else None), cmdv if isinstance(cmdv, int) else None, cov)
            ok = ok and req(e) == ("unavailable" if want is None else str(want)) and abs(int(e.st(DESIRED)) - ref_desired(r)) <= 1
            ok = ok and (want is None or (want % 5 == 0 and r["lo"] <= want <= r["hi"] and e.st(SEAM) == str(want)))
            if not ok:
                bad += 1
                check(f"4 random {s} #{i}", False, f"kernel {e.st(INP)} ref {r} want {want} got {req(e)} desired {e.st(DESIRED)}")
    check("4 the reference model agrees in every random world", bad == 0 and n >= 120, f"bad {bad} of {n}")


# ---------------------------------------------------------------------------------------------------------------------------------------
# [5] the window equals the plan inputs'
# ---------------------------------------------------------------------------------------------------------------------------------------
def window(text: str) -> None:
    def same(label: str, e: "T.Env") -> None:
        p = e.plan()
        k = kernel(e)
        if p[0] != "OK":
            # the plan inputs refuse for another reason (the request is unavailable in Manual / bad): compare the window only when both read
            check(f"5 {label}: the plan inputs read", False, e.st(T.PLAN))
            return
        check(f"5 {label}: the kernel reads", isinstance(k, dict), e.st(INP))
        if isinstance(k, dict):
            check(f"5 {label}: source, target, aim and end agree", (k["src"], k["tgt"], k["aim"], k["end"]) == (p[1], p[2], p[3], p[4]), f"{e.st(INP)} | {e.st(T.PLAN)}")

    same("live TOU window", world(text, start="2026-12-05 01:00:00", mode="Manual"))
    for buf in ("0.0", "30.0", "120.0"):
        e = world(text, mode="Manual")
        e.w.set(H_BUF, buf)
        same(f"buffer {buf}", e)
    m = world(text, mode="Manual")
    put(m, {TZ1_CHARGE: "None", H_MT: "70.0"})
    m.w.set(H_MW, "04:30:00", {"hour": 4, "minute": 30, "second": 0})
    same("manual pair", m)
    b = world(text, mode="Manual")
    put(b, {H_MT: "70.0"})
    b.w.set(H_MW, "04:30:00", {"hour": 4, "minute": 30, "second": 0})
    same("TOU wins over the manual pair", b)
    mid = world(text, start="2026-12-05 23:35:00", mode="Manual")
    put(mid, {f"sensor.{D}_ecco_timezone6_charge": "Grid", TZ1_CHARGE: "None"})
    same("across midnight", mid)
    ih = world(text, mode="Manual")
    ih.w.set(f"sensor.{D}_ecco_timezone2_time", "530")
    same("hhmm time form", ih)
    # the same refusals: where the plan inputs cannot derive a window, neither can the kernel
    for label, st, sets in (("outside every slot", "2026-12-05 12:00:00", {}), ("two grid slots that contain now", "2026-12-05 01:00:00", {f"sensor.{D}_ecco_timezone6_charge": "Grid", f"sensor.{D}_ecco_timezone6_time": "00:50"}),
                            ("bad slot time", "2026-12-05 01:00:00", {f"sensor.{D}_ecco_timezone2_time": "99:99"})):
        e = world(text, start=st, mode="Manual")
        put(e, sets)
        k = kernel(e)
        p = e.plan()
        check(f"5 {label}: neither derives a window", p[:2] == ["BAD", "WINDOW_UNDERIVABLE"] and isinstance(k, list) and k[1] == "WINDOW_UNDERIVABLE", f"{e.st(T.PLAN)} | {e.st(INP)}")


# ---------------------------------------------------------------------------------------------------------------------------------------
# [6] the status sentence
# ---------------------------------------------------------------------------------------------------------------------------------------
def status(text: str) -> None:
    def say(label: str, want: str, sets: dict | None = None, **kw) -> "T.Env":
        e = world(text, **kw)
        if sets:
            put(e, sets)
        got = e.st(STATUS)
        check(f"6 {label}", got == want, f"{got!r} != {want!r}")
        return e

    act = {BS + "active": "on"}
    # idle and ready
    say("not armed, no lease", "Idle (Gentle automation is off).", arm=False)
    say("ready (Auto)", "Ready: will charge to 80% by 05:30, about 115 A (Auto).")
    e = world(text, mode="Manual")
    e.w.set(H_REQ, "150.0")
    check("6 ready (Manual, enough)", e.st(STATUS) == "Ready: will charge at 150 A (Manual), which is enough to reach 80% by 05:30.", e.st(STATUS))
    e.w.set(H_REQ, "100.0")
    check("6 ready (Manual, not enough)", e.st(STATUS) == "Ready: will charge at 100 A (Manual), which is not enough to reach 80% by 05:30; about 115 A are needed.", e.st(STATUS))
    e.w.set(H_REQ, "nan")
    check("6 ready (Manual, unreadable)", e.st(STATUS) == "Ready: the manual current cannot be read (Manual).", e.st(STATUS))
    # charging
    say("charging on track (Auto)", "Charging at 120 A (Auto), on track to reach 80% by 04:17.", {**act, COMMANDED: "120"})                  # 120 * 53.5 * 0.9 = 5778 W: 19020 Wh in 3 h 17.5 min
    say("charging behind (Auto)", "Charging at 60 A (Auto); at this rate it will reach about 61% by 05:30, not 80%.", {**act, COMMANDED: "60"})   # 2889 W * 4.5 h = 13000 Wh = 41 % of 60 points
    mm = world(text, mode="Manual")
    put(mm, {**act, COMMANDED: "150"})
    check("6 charging on track (Manual)", mm.st(STATUS).startswith("Charging at 150 A (Manual), on track to reach 80% by "), mm.st(STATUS))
    say("not enough time (Auto)", "Not enough time: needs about 400 A but the import limit allows 160 A, will reach about 44% by 05:30.", start="2026-12-05 04:30:30")      # 160 A * 53.5 * 0.9 = 7704 W for 3569 s = 7638 Wh = 40 % of the 19020 Wh needed = 24 points
    # the dongle held the current down because the house uses power
    r = world(text, soc=5.0)                                    # needa 145 A
    put(r, {**act, BS + "holding": "on", COMMANDED: "120"})
    check("6 reduced by the dongle (the lease holds below the request)", r.st(STATUS) == "Reduced to 120 A because the house is using more power.", r.st(STATUS))
    # the dongle's stop states: only while a lease is active; unavailable, unknown or any other text is NONE
    for stop, cur, want in (("SUSPENDED", "5", PAUSED_ACTIVE),
                            ("AT_MINIMUM_NOT_SUSPENDED", "5", AT_MIN_NEUTRAL.format(" (5 A)")),
                            ("AT_MINIMUM_NOT_SUSPENDED", "unknown", AT_MIN_NEUTRAL.format("")),
                            ("RESUMING", "10", "Resuming charging after a pause at 10 A."),
                            ("RESUMING", "unknown", "Resuming charging after a pause.")):
        s = world(text)
        put(s, {**act, COMMANDED: cur, STOP: stop})
        check(f"6 stop state {stop} (current {cur})", s.st(STATUS) == want, s.st(STATUS))
    for cur, want in (("5", AT_MIN_TAIL.format(" (5 A)")), ("unknown", AT_MIN_TAIL.format(""))):
        s = world(text)
        put(s, {**act, COMMANDED: cur, STOP: "AT_MINIMUM_NOT_SUSPENDED", IMPORT_HIGH: "on"})
        check(f"6 stop state AT_MINIMUM_NOT_SUSPENDED with the dongle's import-above-ceiling flag on (current {cur}): the import is said to be above the ceiling", s.st(STATUS) == want, s.st(STATUS))
    normal = "Charging at 120 A (Auto), on track to reach 80% by 04:17."
    for stop in ("NONE", "unavailable", "unknown", "", "suspended", "SOMETHING_ELSE"):
        s = world(text)
        put(s, {**act, COMMANDED: "120", STOP: stop})
        check(f"6 stop state {stop!r} is NONE", s.st(STATUS) == normal, s.st(STATUS))
    s = world(text)
    check("6 an absent stop state entity is NONE", STOP not in s.w.states and s.st(STATUS).startswith("Ready"), s.st(STATUS))
    s = world(text)
    put(s, {STOP: "SUSPENDED"})
    check("6 a stop state without an active lease says nothing about charging", s.st(STATUS) == "Ready: will charge to 80% by 05:30, about 115 A (Auto).", s.st(STATUS))
    # waiting, no target, reached, over
    say("waiting for measurements (SOC unknown)", STATUS_WAIT, soc="unknown")
    say("waiting for measurements (house unknown)", STATUS_WAIT, house="unknown", peak="unknown")
    say("waiting for measurements (telemetry offline)", STATUS_WAIT, {TELEM: "off"})
    say("no target (no slot)", "No charge target or finish time is set.", {TZ1_CHARGE: "None"})
    say("target reached", "Target reached (80%).", soc=80.0)
    say("window over", "The charging window is over.", start="2026-12-05 05:29:30")
    # the stop sentences win over the unreadable inputs only while a lease is active (the dongle's word is the safer thing to show)
    s = world(text, soc="unknown")
    put(s, {**act, COMMANDED: "5", STOP: "SUSPENDED"})
    check("6 a stop state is shown even while the measurements are unreadable", s.st(STATUS).startswith(("Charging is paused", "Charging is stopped")), s.st(STATUS))
    # AT_MINIMUM_NOT_SUSPENDED says only what is known, what to do and what not to do (it must not claim that charging goes on or that the limit is held)
    am = world(text)
    put(am, {**act, COMMANDED: "5", STOP: "AT_MINIMUM_NOT_SUSPENDED", IMPORT_HIGH: "on"})
    check("6 AT_MINIMUM_NOT_SUSPENDED: no false claim, the action and the warning", all(x in am.st(STATUS) for x in ("above the ceiling at the lowest current (5 A)", "could not be paused", "untick Grid on the inverter display",
                                                                                                                     "do not press END")) and "still over" not in am.st(STATUS), am.st(STATUS))

    # --- review fix HA3: the reduction, the Manual lines, the finish time that is far away ----------------------------------------------------------------------------------
    # (a) an ordinary protective step-down keeps the lease ACTIVE (not HOLDING): the forced-decrease counter moves with the commanded current, and the sentence says why
    r = world(text, soc=5.0)                                    # needa 145 A, request 145 A
    put(r, {**act, COMMANDED: "150", FORCED: "0"})
    check("6 no reduction before the step-down (150 A in force, 145 A asked)", not r.st(STATUS).startswith("Reduced"), r.st(STATUS))
    put(r, {COMMANDED: "120", FORCED: "1"})
    check("6 reduced by an ordinary step-down (the lease is not holding): the same sentence", r.st(STATUS) == "Reduced to 120 A because the house is using more power." and req(r) == "145", f"{r.st(STATUS)} {req(r)}")
    r.run(700)
    put(r, {COMMANDED: "125"})
    check("6 a later ordinary write (no forced step) ends the sentence: it is not a reduction any more", not r.st(STATUS).startswith("Reduced"), r.st(STATUS))
    rr = world(text, soc=5.0)
    put(rr, {**act, COMMANDED: "120", FORCED: "0"})
    check("6 below the request with no step-down and no hold (a raise still pending): not a reduction", not rr.st(STATUS).startswith("Reduced"), rr.st(STATUS))
    # (b) Manual mode never says it is waiting for measurements, and says when the manual current cannot be used
    man_bad = world(text, mode="Manual", house="unknown", peak="unknown")
    man_bad.w.set(H_REQ, "150.0")
    check("6 Manual with unreadable measurements: the manual current is shown without a forecast",
          man_bad.st(STATUS) == "Ready: will charge at 150 A (Manual); the forecast and the allowed range cannot be checked because an input cannot be read.", man_bad.st(STATUS))
    put(man_bad, {**act, COMMANDED: "150"})
    check("6 Manual with unreadable measurements while charging: no 'waiting', no forecast", man_bad.st(STATUS) == "Charging at 150 A (Manual); no forecast because an input cannot be read.", man_bad.st(STATUS))
    man_bad.w.set(ACTIVE, "off")
    man_bad.w.set(H_REQ, "nan")
    check("6 Manual with unreadable measurements and an unreadable manual current", man_bad.st(STATUS) == "Ready: the manual current cannot be read (Manual).", man_bad.st(STATUS))

    # --- review fix HA5-a: SUSPENDED while a hold is on stays paused until the lease ends (the firmware resumes only inside an ACTIVE lease, never in a hold) -----------------------
    for hold, want in (("on", PAUSED_HOLD), ("off", PAUSED_ACTIVE), ("unavailable", PAUSED_ACTIVE), ("unknown", PAUSED_ACTIVE)):
        s = world(text)
        put(s, {**act, HOLDING: hold, COMMANDED: "5", STOP: "SUSPENDED"})
        check(f"6 SUSPENDED with the hold flag {hold}", s.st(STATUS) == want, s.st(STATUS))
    s = world(text)
    put(s, {**act, HOLDING: "on", COMMANDED: "5", STOP: "SUSPENDED", NEEDS: "off"})
    check("6 SUSPENDED in a hold never says it will resume", "resume" not in s.st(STATUS) and "until the lease ends" in s.st(STATUS), s.st(STATUS))
    s = world(text)
    put(s, {HOLDING: "on", STOP: "SUSPENDED"})
    check("6 a hold flag and a stop state without an active lease say nothing about charging", s.st(STATUS) == "Ready: will charge to 80% by 05:30, about 115 A (Auto).", s.st(STATUS))
    for stop, want in (("RESUMING", "Resuming charging after a pause at 10 A."), ("AT_MINIMUM_NOT_SUSPENDED", AT_MIN_TAIL.format(" (10 A)"))):
        s = world(text)
        put(s, {**act, HOLDING: "on", COMMANDED: "10", STOP: stop, IMPORT_HIGH: "on"})
        check(f"6 the hold flag changes only the SUSPENDED sentence ({stop})", s.st(STATUS) == want, s.st(STATUS))
    s = world(text, soc=5.0)
    put(s, {**act, HOLDING: "on", COMMANDED: "120"})
    check("6 a hold without a stop state is still the 'Reduced to' sentence", s.st(STATUS) == "Reduced to 120 A because the house is using more power.", s.st(STATUS))

    # --- review fix HA5-b: the Stop Needs Owner flag (the stop could not be written, verified or read) is said first; an import breach only when the dongle's own flag says so ----
    for label, sets, want in (
            ("AT_MINIMUM_NOT_SUSPENDED, import flag off", {STOP: "AT_MINIMUM_NOT_SUSPENDED", IMPORT_HIGH: "off"}, NEEDS_SAID.format("")),
            ("AT_MINIMUM_NOT_SUSPENDED, import flag unavailable", {STOP: "AT_MINIMUM_NOT_SUSPENDED", IMPORT_HIGH: "unavailable"}, NEEDS_SAID.format("")),
            ("AT_MINIMUM_NOT_SUSPENDED, import flag on: both facts, each from its own flag", {STOP: "AT_MINIMUM_NOT_SUSPENDED", IMPORT_HIGH: "on"}, NEEDS_SAID.format(", and the house import is above the ceiling")),
            ("SUSPENDED", {STOP: "SUSPENDED"}, NEEDS_SAID.format("")),
            ("RESUMING", {STOP: "RESUMING"}, NEEDS_SAID.format("")),
            ("no stop state", {}, NEEDS_SAID.format("")),
            ("a hold on", {HOLDING: "on", STOP: "SUSPENDED"}, NEEDS_SAID.format(""))):
        s = world(text)
        put(s, {**act, COMMANDED: "5", NEEDS: "on", **sets})
        check(f"6 Stop Needs Owner on, an active lease, {label}", s.st(STATUS) == want, s.st(STATUS))
    s = world(text, arm=False)
    put(s, {NEEDS: "on"})
    check("6 Stop Needs Owner on while idle (not armed, no lease): said, not 'Idle'", s.st(STATUS) == NEEDS_SAID.format(""), s.st(STATUS))
    s = world(text)
    put(s, {NEEDS: "on"})
    check("6 Stop Needs Owner on while armed with no lease: said, not 'Ready'", s.st(STATUS) == NEEDS_SAID.format(""), s.st(STATUS))
    s = world(text, soc="unknown")
    put(s, {NEEDS: "on"})
    check("6 Stop Needs Owner on while the measurements are unreadable: said", s.st(STATUS) == NEEDS_SAID.format(""), s.st(STATUS))
    sm = world(text, mode="Manual")
    put(sm, {NEEDS: "on"})
    check("6 Stop Needs Owner on in Manual mode: said too", sm.st(STATUS) == NEEDS_SAID.format(""), sm.st(STATUS))
    sx = world(text)
    put(sx, {**act, COMMANDED: "5", STOP: "AT_MINIMUM_NOT_SUSPENDED", NEEDS: "on"})
    check("6 Stop Needs Owner: no claim that the import is above the ceiling unless the import flag says so, no claim that charging goes on or stops",
          "above the ceiling" not in sx.st(STATUS) and "Charging" not in sx.st(STATUS) and "resume" not in sx.st(STATUS) and "could not be written, verified or read" in sx.st(STATUS), sx.st(STATUS))
    # the flag off, unavailable, unknown or absent is OFF: AT_MINIMUM_NOT_SUSPENDED then claims an import breach only with the import flag, else says what is known
    for label, val in (("off", "off"), ("unavailable", "unavailable"), ("unknown", "unknown"), ("an unreadable text", "maybe")):
        for imp, want in (("on", AT_MIN_TAIL.format(" (5 A)")), ("off", AT_MIN_NEUTRAL.format(" (5 A)")), ("unavailable", AT_MIN_NEUTRAL.format(" (5 A)")), ("unknown", AT_MIN_NEUTRAL.format(" (5 A)"))):
            s = world(text)
            put(s, {**act, COMMANDED: "5", STOP: "AT_MINIMUM_NOT_SUSPENDED", NEEDS: val, IMPORT_HIGH: imp})
            check(f"6 Stop Needs Owner {label}, import flag {imp}: AT_MINIMUM_NOT_SUSPENDED", s.st(STATUS) == want, s.st(STATUS))
    s = world(text)
    s.w.states.pop(NEEDS, None)
    put(s, {**act, COMMANDED: "5", STOP: "AT_MINIMUM_NOT_SUSPENDED", IMPORT_HIGH: "off"})
    check("6 an absent Stop Needs Owner entity is OFF (this branch's firmware does not have it)", NEEDS not in s.w.states and s.st(STATUS) == AT_MIN_NEUTRAL.format(" (5 A)"), s.st(STATUS))
    s = world(text)
    s.w.states.pop(NEEDS, None)
    put(s, {**act, COMMANDED: "5", STOP: "AT_MINIMUM_NOT_SUSPENDED", IMPORT_HIGH: "on"})
    check("6 an absent Stop Needs Owner entity with the import flag on: the import sentence", NEEDS not in s.w.states and s.st(STATUS) == AT_MIN_TAIL.format(" (5 A)"), s.st(STATUS))
    s = world(text, arm=False)
    s.w.states.pop(NEEDS, None)
    put(s, {HOLDING: "off"})
    check("6 an absent Stop Needs Owner entity does not change the idle sentence", NEEDS not in s.w.states and s.st(STATUS) == "Idle (Gentle automation is off).", s.st(STATUS))
    man_none = world(text, mode="Manual")
    put(man_none, {TZ1_CHARGE: "None"})
    check("6 Manual without a target or finish time still says so", man_none.st(STATUS) == "No charge target or finish time is set.", man_none.st(STATUS))
    lowrng = world(text, mode="Manual", full=False)                # the live minimum is 120 A
    lowrng.w.set(H_REQ, "5.0")
    check("6 Manual current below the live range: said so (and the plan is refused)", lowrng.st(STATUS) == "The manual current 5 A is outside the allowed 120 to 185 A; the plan is refused (Manual)."
          and lowrng.plan()[:2] == ["BAD", "REQUEST_OUT_OF_RANGE"], f"{lowrng.st(STATUS)} | {lowrng.st(T.PLAN)}")
    put(lowrng, {C210: "150"})
    lowrng.w.set(H_REQ, "185.0")
    check("6 Manual current above the highest allowed (register 210): said so (and the plan is refused)", lowrng.st(STATUS) == "The manual current 185 A is outside the allowed 120 to 150 A; the plan is refused (Manual)."
          and lowrng.plan()[:2] == ["BAD", "REQUEST_OUT_OF_RANGE"], f"{lowrng.st(STATUS)} | {lowrng.st(T.PLAN)}")
    lowrng.w.set(H_REQ, "150.0")
    check("6 Manual current inside the range: the forecast sentence", lowrng.st(STATUS).startswith("Ready: will charge at 150 A (Manual), which is ") and lowrng.plan()[:1] == ["OK"], lowrng.st(STATUS))
    # (c) the finish time is more than 5 h 38 min away (a manual time of day that has passed, or the start of a long slot): when the window opens, not 'Ready'
    gone = world(text, start="2026-12-05 08:00:00", extra={TZ1_CHARGE: "None", H_MT: "70.0", H_MW: "07:00:00"})
    kg = kernel(gone)
    check("6 manual finish time passed: the finish is the next 07:00, the window is not 'over' and no plan can be sent",
          isinstance(kg, dict) and kg["over"] == "0" and kg["src"] == "manual" and gone.plan()[:2] == ["BAD", "WINDOW_TOO_FAR"], f"{gone.st(INP)} | {gone.st(T.PLAN)}")
    check("6 manual finish time passed: the status says when the window opens", gone.st(STATUS) == "The charging window is not open yet; it opens at 01:22 tomorrow (finish 07:00).", gone.st(STATUS))
    put(gone, {MODE: "Manual"})
    gone.w.set(H_REQ, "150.0")
    check("6 manual finish time passed (Manual mode): the same sentence", gone.st(STATUS) == "The charging window is not open yet; it opens at 01:22 tomorrow (finish 07:00).", gone.st(STATUS))
    opened = world(text, start="2026-12-06 02:00:00", extra={TZ1_CHARGE: "None", H_MT: "70.0", H_MW: "07:00:00"})
    check("6 manual finish time 5 h ahead: the window is open, a plan can be sent", opened.plan()[:1] == ["OK"] and opened.st(STATUS).startswith("Ready: will charge to 70% by 07:00"), f"{opened.st(T.PLAN)} | {opened.st(STATUS)}")
    long_slot = world(text, start="2026-12-05 00:35:00", extra={f"sensor.{D}_ecco_timezone2_time": "07:00"})
    check("6 a grid slot longer than 5 h 38 min: not open at its start", long_slot.st(STATUS) == "The charging window is not open yet; it opens at 01:22 (finish 07:00)." and long_slot.plan()[:2] == ["BAD", "WINDOW_TOO_FAR"],
          f"{long_slot.st(STATUS)} | {long_slot.st(T.PLAN)}")
    long_slot.run(3300)
    check("6 and open from 01:22", long_slot.st(STATUS).startswith("Ready: will charge to 80% by 07:00") and long_slot.plan()[:1] == ["OK"], f"{long_slot.st(STATUS)} | {long_slot.st(T.PLAN)}")
    # (d) Auto with no request to give (the peak window is not populated yet and there is no earlier request): waiting, not 'Ready'
    nw = world(text, cover=0.0)
    check("6 Auto before the peak window is populated: no request and a waiting sentence", req(nw) == "unavailable" and nw.st(STATUS) == STATUS_WAIT, f"{req(nw)} | {nw.st(STATUS)}")


# ---------------------------------------------------------------------------------------------------------------------------------------
# [7] Manual / Auto switching and the hand-over
# ---------------------------------------------------------------------------------------------------------------------------------------
def feed_model(sends: list) -> list:
    """The firmware model's plan check for the plans in the order sent (a trusted clock at the send, the last accepted sequence, the window end latched by START)."""
    out = []
    last_seq = 0
    latched = 0
    for t, d in sends:
        p = M.PlanIn(target_soc=int(d["target_soc"]), aim_epoch=int(d["aim_epoch"]), window_end_epoch=int(d["window_end_epoch"]), ceiling_a=int(d["ceiling_a"]),
                     floor_a=int(d["floor_a"]), request_a=int(d["request_current_a"]), seq=int(d["plan_seq"]), import_ceiling_w=int(d["import_ceiling_w"]),
                     time_trusted=True, now_epoch=int(t), last_seq=last_seq, latched_window_end=latched)
        r = M.plan_check(p)
        out.append(r)
        if r == M.R_ACCEPT:
            last_seq = p.seq
            latched = latched or p.window_end_epoch
    return out


def switching(text: str) -> None:
    KEYS = {"target_soc", "aim_epoch", "window_end_epoch", "ceiling_a", "floor_a", "request_current_a", "plan_seq", "import_ceiling_w"}
    e = world(text, mode="Manual", soc=5.0, full=False)            # today's minimum (120 A): needa 145 A
    put(e, {BS + "active": "on", COMMANDED: "150"})                # a lease at 150 A (the commanded current is what the raises are bounded to)
    e.w.set(H_REQ, "150.0")
    sends = []

    def cycle(label: str, want_request: int | None = None):
        n = len(e.accepted)
        e.run(310)
        new = e.accepted[n:]
        if want_request is None:
            want_request = int(req(e))          # the hand-over at the 5-minute mark read the automatic request evaluated at that minute: still the state 11 s later
        check(f"7 {label}: one plan was accepted", len(new) >= 1, str(len(new)))
        if new:
            d = new[-1]
            check(f"7 {label}: the plan carries the eight variables", set(d) - {"t"} == KEYS, str(sorted(d)))
            check(f"7 {label}: request {want_request} A", int(d["request_current_a"]) == want_request, f"{d['request_current_a']} != {want_request}")
            check(f"7 {label}: the other variables are the window's", (int(d["target_soc"]), int(d["ceiling_a"]), int(d["floor_a"]), int(d["import_ceiling_w"])) == (80, 185, 120, 11000),
                  str(d))
            sends.append((d["t"], {k: d[k] for k in KEYS}))

    cycle("Manual", 150)
    put(e, {MODE: "Auto"})
    check("7 Auto: the request is 145 A", req(e) == "145", req(e))
    cycle("Auto")
    put(e, {MODE: "Manual"})
    check("7 Manual again: the automatic request is unavailable (the held value is forgotten)", req(e) == "unavailable", req(e))
    cycle("Manual again", 150)
    put(e, {MODE: "Auto"})
    cycle("Auto again")
    reasons = feed_model(sends)
    check("7 every plan passes the firmware model's plan check", all(r == M.R_ACCEPT for r in reasons), str(reasons))
    check("7 the manual helper was never written", e.w.state(H_REQ) == "150.0" and not e.log("input_number."), str(e.log("input_number.")))
    check("7 the only device calls are plans", {s for s, _e in e.acted()} == {T.SET_PLAN}, str(e.acted()))
    check("7 no press, no switch", not e.log("button.") and not e.log("switch."))
    # the same seam in Manual mode does not depend on any automatic input
    put(e, {MODE: "Manual", SOC: "unknown", HOUSE: "unknown"})
    check("7 Manual mode sends the manual request even if the kernel is unreadable", e.plan()[:1] == ["OK"] and e.plan()[7] == "150", e.st(T.PLAN))
    # a lease that is running keeps receiving plans through a switch (the cadence is the hand-over's, not the selector's)
    ho = [a for a in e.ha.automations if a.id == "ecco_gentle_plan_handover"][0]
    check("7 the hand-over is untouched (mode single)", ho.mode == "single")
    # the guarded start: Auto sends the automatic request, a kernel that cannot be read refuses REQUEST_INVALID, a Manual start is as before
    s = world(text, start="2026-12-05 01:02:00", soc=5.0, full=False)
    s.start(150)
    check("7 guarded start (Auto): started", s.result().startswith("STARTED") and len(s.presses) == 1, s.result())
    check("7 guarded start (Auto): the plan carries the automatic request (145 A)", s.accepted and int(s.accepted[0]["request_current_a"]) == 145, str(s.accepted))
    r = world(text, start="2026-12-05 01:02:00", soc="unknown", full=False)
    r.start(120)
    check("7 guarded start (Auto, kernel unreadable): REQUEST_INVALID, presses nothing", r.result().startswith("REFUSED REQUEST_INVALID - ") and not r.acted(), r.result())
    made = [n for _t, k, n, _x in r.w.notification_log if k == "create" and n == "ecco_gentle_start_refused"]
    check("7 guarded start (Auto, kernel unreadable): one refusal notification with the reason", len(made) == 1 and
          r.w.notifications["ecco_gentle_start_refused"]["message"].endswith("(reason REQUEST_INVALID)"), str(r.w.notification_log))
    m = world(text, start="2026-12-05 01:02:00", mode="Manual", soc="unknown", full=False)
    m.w.set(H_REQ, "130.0")
    m.start(150)
    check("7 guarded start (Manual): unchanged, the kernel is not consulted", m.result().startswith("STARTED") and int(m.accepted[0]["request_current_a"]) == 130, m.result())
    # the refusal rows of the guarded start still come first (an override beats an unreadable kernel)
    o = world(text, start="2026-12-05 01:02:00", soc="unknown", full=False)
    o.w.set(T.HOLD, "held", {"held_by": "skip_tonight"})
    o.start(120)
    check("7 guarded start (Auto): the Skip tonight refusal row still comes first", o.result().startswith("REFUSED SKIP_TONIGHT - ") and not o.acted(), o.result())


# ---------------------------------------------------------------------------------------------------------------------------------------
# [8] closed loop
# ---------------------------------------------------------------------------------------------------------------------------------------
PLANT_EFF = 0.93         # the plant converts AC to battery energy at 93 %: not the law's 90 %, so the law is not tuned to its own model


def house_w(m: int) -> float:
    """The synthetic house trace (W) at minute m of the run: 1 to 6 kW with steps and short bursts."""
    w = 1200.0
    if 20 <= m < 35:
        w += 3800.0
    if 90 <= m < 95:
        w += 4800.0
    if 150 <= m < 200:
        w += 1400.0
    if 220 <= m < 240:
        w += 4800.0
    if 260 <= m < 266:
        w += 3000.0
    return w


UP_STEPS = 5


def closed_loop(text: str, full: bool, label: str, soc0: float = 20.0) -> dict:
    e = world(text, start="2026-12-05 00:35:00", soc=soc0, house=house_w(0), full=full)
    put(e, {BS + "active": "on", COMMANDED: "185"})                # the lease starts at the original current (185 A): the first plan lowers it
    soc = soc0
    cap_wh = 31700.0
    hist = []
    plans = len(e.accepted)
    current = 0.0
    over_min = 0
    max_import = 0.0
    dec_import = []
    reached_at = None
    changes = 0
    series: list[int] = []
    last = None
    seen_done = False
    for m in range(1, 300):
        hw = house_w(m)
        hist.append(hw)
        peak = max(hist[-15:])
        # the plant: the dongle holds the current of the last accepted plan; the battery gains the AC power at the plant's efficiency
        if e.accepted:
            current = float(e.accepted[-1]["request_current_a"])
        ac = current * W_PER_A
        soc = min(soc + ac * PLANT_EFF / 60.0 / cap_wh * 100.0, 100.0)       # a full battery takes nothing more
        imp = hw + ac
        max_import = max(max_import, imp)
        if imp > 11000:
            over_min += 1
        if reached_at is None and soc >= 80.0 - 0.5:
            reached_at = m
        put(e, {SOC: str(round(soc)), HOUSE: f"{hw:.1f}", PEAK: f"{peak:.1f}", COMMANDED: str(int(current)) if current >= 5 else "185"})
        n = len(e.accepted)
        e.run(60)
        if req(e).isdigit():
            series.append(int(req(e)))                    # the automatic request as the sensor shows it every minute (the card reads this, not only the 5-minute samples)
        if len(e.accepted) > n:
            d = e.accepted[-1]
            r = int(d["request_current_a"])
            check(f"8 {label}: minute {m}: the request is a multiple of 5 A inside the allowed range", r % 5 == 0 and (5 if full else 120) <= r <= 185, str(d))
            dec_import.append(hw + r * W_PER_A)
            if last is not None and r != last:
                changes += 1
            last = r
            if reached_at is not None and m > reached_at + 5:
                seen_done = True
                check(f"8 {label}: minute {m}: after the target the lowest current is requested", r == (5 if full else 120), str(r))
    moves = [b - a for a, b in zip(series, series[1:]) if b != a]
    reversals = sum(1 for a, b in zip(moves, moves[1:]) if (a > 0) != (b > 0))
    return dict(soc=soc, over_min=over_min, max_import=max_import, dec_import=dec_import, reached_at=reached_at, changes=changes, reversals=reversals, plans=len(e.accepted) - plans,
                seen_done=seen_done)


def closed(text: str) -> None:
    # TRANSITIONS: the house trace changes level 10 times (5 up, 5 down). A reversal of direction (a raise after a decrease or the other way) needs a cause: a house transition,
    # the aim passing or the target being reached. So reversals <= transitions + 2 is the anti-flapping bound; the undamped law (no dwell) broke it with the whole-percent SOC.
    TRANSITIONS = 10
    for full, soc0, label in ((True, 20.0, "5 A minimum, from 20 %"), (True, 5.0, "5 A minimum, from 5 %"), (False, 5.0, "120 A minimum, from 5 %")):
        res = closed_loop(text, full, label, soc0)
        check(f"8 {label}: 55+ plans were handed over", res["plans"] >= 55, str(res["plans"]))
        check(f"8 {label}: the target is reached before the window end (minute 295 of the run is 05:30)", res["reached_at"] is not None and res["reached_at"] <= 292, str(res["reached_at"]))
        check(f"8 {label}: no flapping (a reversal only when the world changed)", res["reversals"] <= TRANSITIONS + 2, f"{res['reversals']} reversals, {res['changes']} changes of {res['plans']} plans")
        if full:
            check(f"8 {label}: the battery ends within a point of the target", res["soc"] >= 79.0, str(res["soc"]))
            check(f"8 {label}: the import at every decision stays under the 11000 W ceiling (the house at that minute plus the request)", max(res["dec_import"]) <= 11000.0, str(max(res["dec_import"])))
            check(f"8 {label}: the import is over the ceiling only between a house step and the next hand-over (at most 6 minutes per upward step; the dongle's own protection covers that gap)",
                  res["over_min"] <= 6 * UP_STEPS, str(res["over_min"]))
        else:
            # the live minimum: the law asks for the floor when the cap is below it; the import then exceeds the ceiling in the bursts and the dongle's own protection has to act (not tested here)
            check(f"8 {label}: the battery ends full or at the target", res["soc"] >= 79.0, str(res["soc"]))


# ---------------------------------------------------------------------------------------------------------------------------------------
# [10] the dongle's slew and the peak window (review fixes HA1 and HA2)
# ---------------------------------------------------------------------------------------------------------------------------------------
def dongle_trace(text: str, steps: list, minutes: int, **world_kw) -> dict:
    """A lease that starts at 185 A on a model of the dongle that refuses what the real one refuses: a change within 600 s of its last write (R_DWELL) and a RAISE of more than
    40 A over its commanded current (R_SLEW); a decrease is not slew-limited. Every plan the hand-over sends is judged at its own time and the commanded current follows."""
    e = world(text, full=False, **world_kw)
    put(e, {ACTIVE: "on", COMMANDED: "185"})
    v, last, log, seen = 185, None, [], len(e.accepted)
    for m in range(minutes):
        for when, sets in steps:
            if when == m:
                put(e, sets)
        e.run(60)
        for d in e.accepted[seen:]:
            r = int(d["request_current_a"])
            if r == v:
                why = "NO_CHANGE"
            elif last is not None and d["t"] - last < 600:
                why = "DWELL"
            elif r - v > SLEW_A:
                why = "SLEW"
            else:
                why = "ACCEPT"
                v, last = r, d["t"]
                put(e, {COMMANDED: str(r)})
            log.append((d["t"], r, why))
        seen = len(e.accepted)
    return dict(e=e, v=v, log=log)


def guards(text: str) -> None:
    # --- HA1: a raise never exceeds the dongle's commanded current plus its 40 A slew --------------------------------------------------------------------------------------
    # 03:30, 1 h to the aim, soc 20: the need is far above every limit; the house uses 5.8 kW, so the import cap allows 65 A and the lowest allowed current (120 A) is asked
    tr = dongle_trace(text, [(10, {HOUSE: "400.0", PEAK: "400.0"})], 40, start="2026-12-05 03:30:00", soc=20.0, house=5800.0, peak=5800.0)
    acc = [r for _t, r, w in tr["log"] if w == "ACCEPT"]
    check("10 120 -> 185 trace: the first plan lowers 185 to 120 (a decrease of 65 A is not slew-limited)", acc[:1] == [120], str(tr["log"]))
    check("10 120 -> 185 trace: the load drops and the request climbs 120 -> 160 -> 185, each step accepted", acc == [120, 160, 185] and tr["v"] == 185, str(tr["log"]))
    check("10 120 -> 185 trace: not one plan is refused for its slew (the dongle would refuse the same request every cycle)", all(w != "SLEW" for _t, _r, w in tr["log"]), str(tr["log"]))
    check("10 120 -> 185 trace: three writes only (185 -> 120 -> 160 -> 185), every raise within 40 A", len(acc) == 3 and all(b - a <= SLEW_A for a, b in zip([185] + acc, acc)), str(acc))
    # the request itself, state by state (the kernel's own answer, before any hand-over)
    b = world(text, soc=1.0, start="2026-12-05 03:30:00", house=100.0, full=False)
    check("10 no lease: the law runs free (185 A, nothing to bound it to)", req(b) == "185", req(b))
    put(b, {ACTIVE: "on", COMMANDED: "120"})
    check("10 lease at 120 A: a standing 185 A request is bounded to 160 A (commanded + 40)", req(b) == "160" and b.plan()[:1] == ["OK"] and b.plan()[7] == "160", f"{req(b)} {b.st(T.PLAN)}")
    put(b, {COMMANDED: "160"})
    check("10 lease at 160 A: 185 A", req(b) == "185", req(b))
    put(b, {COMMANDED: "185"})
    check("10 lease at 185 A: 185 A", req(b) == "185", req(b))
    put(b, {COMMANDED: "5"})
    check("10 the bound never goes below the lowest allowed current (120 A against a commanded 5 A)", req(b) == "120", req(b))
    f = world(text, soc=1.0, start="2026-12-05 03:30:00", house=100.0)
    put(f, {ACTIVE: "on", COMMANDED: "5"})
    check("10 lowest current 5 A, lease at 5 A: 45 A", req(f) == "45", req(f))
    put(f, {COMMANDED: "10"})
    check("10 lease at 10 A: 50 A", req(f) == "50", req(f))
    put(f, {COMMANDED: "185", H_FLOOR: "185.0", SMIN: "185"})
    check("10 a floor above the lease's current plus 40 A: the range wins (the plan must stay inside it; the dongle judges the slew)", req(f) == "185" and f.plan()[:1] == ["OK"], f"{req(f)} {f.st(T.PLAN)}")
    # the lower clamp is the larger of the floor helper and the dongle's own staged minimum (its R_BELOW_FLOOR): the automatic request is never below it, whatever the cap says
    for fl, sm, want in (("120.0", "120", 120), ("5.0", "120", 120), ("120.0", "5", 120), ("5.0", "5", 5), ("125.0", "130", 130), ("135.0", "130", 135), ("5.0", "60", 60)):
        lw = world(text, soc=20.0, house=9000.0, peak=9000.0, extra={H_FLOOR: fl, SMIN: sm})        # the import cap is gone: the lowest allowed current is asked
        check(f"10 floor {fl} and staged minimum {sm}: the request is never below the larger ({want} A)", req(lw) == str(want) and lw.plan()[:1] == ["OK"] and kernel(lw)["lo"] == str(want), f"{req(lw)} {lw.st(INP)}")
        put(lw, {ACTIVE: "on", COMMANDED: str(want)})
        check(f"10 floor {fl} and staged minimum {sm}: and not on a lease either", req(lw) == str(want), req(lw))
    # a lease whose commanded current or flag cannot be read: nothing is raised, decreases still go through, no previous request means nothing is asked
    for label, sets in (("commanded unknown", {COMMANDED: "unknown"}), ("commanded unavailable", {COMMANDED: "unavailable"}), ("commanded 0", {COMMANDED: "0"}), ("commanded 4", {COMMANDED: "4"}),
                        ("commanded 12 (not a multiple of 5)", {COMMANDED: "12"}), ("commanded 190", {COMMANDED: "190"}), ("commanded nan", {COMMANDED: "nan"}),
                        ("lease flag unknown", {ACTIVE: "unknown", COMMANDED: "120"}), ("lease flag unavailable", {ACTIVE: "unavailable", COMMANDED: "120"})):
        z = world(text, soc=1.0, start="2026-12-05 03:30:00", house=100.0, full=False)
        check(f"10 {label}: the start is the free law", req(z) == "185", req(z))
        put(z, {ACTIVE: "on", COMMANDED: "120", HOUSE: "6000.0", PEAK: "6000.0"})
        check(f"10 {label}: setup (lease at 120 A, cap 60 A: the lowest allowed current)", req(z) == "120", req(z))
        put(z, {ACTIVE: "on", **sets, HOUSE: "100.0", PEAK: "100.0"})
        check(f"10 {label}: the load drops, but nothing is raised (the request is held)", req(z) == "120", req(z))
        put(z, {HOUSE: "6000.0", PEAK: "6000.0", SOC: "80.0"})
        check(f"10 {label}: the target reached still lowers the request (the lowest current)", req(z) == "120", req(z))
        put(z, {MODE: "Manual"})
        put(z, {MODE: "Auto", SOC: "1.0", HOUSE: "100.0", PEAK: "100.0"})
        check(f"10 {label}: no previous request and nothing to bound it to: nothing is asked (unavailable, the plan is refused)", req(z) == "unavailable" and z.plan()[:2] == ["BAD", "REQUEST_INVALID"], f"{req(z)} {z.st(T.PLAN)}")
        put(z, {ACTIVE: "off"})
        check(f"10 {label}: with no lease the law is free again", req(z) == "185", req(z))
    z = world(text, soc=1.0, start="2026-12-05 03:30:00", house=100.0, full=False)
    put(z, {ACTIVE: "on", COMMANDED: "120"})
    put(z, {MODE: "Manual"})
    put(z, {MODE: "Auto"})
    check("10 a first request on a lease with a readable commanded current is bounded too (after a restart)", req(z) == "160", req(z))
    # a standing request above the commanded current plus 40 A (after a protective step-down) is pulled down to what the dongle can accept
    s = world(text, soc=1.0, start="2026-12-05 03:30:00", house=100.0, full=False)
    put(s, {ACTIVE: "on", COMMANDED: "185"})
    check("10 lease at 185 A: the standing 185 A request stays", req(s) == "185", req(s))
    put(s, {COMMANDED: "120"})
    check("10 the dongle stepped down to 120 A: the request follows to 160 A (the highest the dongle accepts now)", req(s) == "160", req(s))

    # --- HA2: no raise (and no first request) until the peak sensor's window is well populated; decreases never wait ------------------------------------------------------------
    o = world(text, soc=20.0, house=6000.0, peak=6000.0)
    check("10 outage setup: the import cap allows 60 A", req(o) == "60", req(o))
    put(o, {HOUSE: "unavailable", PEAK: ("unknown", {COV: None})})
    o.run(1200)
    check("10 outage: nothing changes while the house power is unavailable (20 minutes)", req(o) == "60" and kernel(o)[0] == "BAD", f"{req(o)} {o.st(INP)}")
    put(o, {HOUSE: "1500.0", PEAK: ("1500.0", {COV: 0.0})})
    k = kernel(o)
    check("10 outage: the first new sample makes the cap look high (the law wants more than 60 A)", isinstance(k, dict) and int(k["needa"]) > 60 and int(k["capa"]) >= int(k["needa"]), o.st(INP))
    check("10 outage: no raise on the first new sample (an empty window)", req(o) == "60", req(o))
    o.run(300)
    for cov, want_raise in ((0.33, False), (0.5, False), (0.89, False), (0.9, True)):
        put(o, {PEAK: ("1500.0", {COV: cov})})
        check(f"10 outage: coverage {cov} {'raises to what the law asks' if want_raise else 'holds'}", req(o) == (kernel(o)["needa"] if want_raise else "60"), f"{req(o)} {o.st(INP)}")
    put(o, {HOUSE: "9000.0", PEAK: ("9000.0", {COV: 0.0})})
    check("10 a decrease never waits for the window (coverage 0, the cap is gone: the lowest current)", req(o) == "5", req(o))
    n = world(text, cover=None)
    check("10 no coverage attribute at all (fail closed): no first request", req(n) == "unavailable" and n.plan()[:2] == ["BAD", "REQUEST_INVALID"], f"{req(n)} {n.st(T.PLAN)}")
    for cov in ("nan", "inf", "-1", "0.89", "abc", "11", "1e9"):          # (the simulator reads nan and inf as the default; a huge finite ratio is the same refusal in Home Assistant)
        c = world(text, cover=cov if cov in ("abc",) else float(cov))
        check(f"10 coverage {cov}: no first request", req(c) == "unavailable", req(c))
    for cov in (0.9, 0.99, 1.0, 1.01):
        c = world(text, cover=cov)
        check(f"10 coverage {cov}: the first request is asked", req(c) == "115", req(c))
    d = world(text, soc=80.0, cover=0.0)
    check("10 the target reached asks for the lowest current whatever the window", req(d) == "5", req(d))
    w = world(text, start="2026-12-05 05:29:30", cover=0.0)
    check("10 the window over asks for the lowest current whatever the window", req(w) == "5", req(w))
    # with a lease: the outage while charging at 60 A (commanded 60 A) and the raise after it is bounded too
    ol = world(text, soc=20.0, house=6000.0, peak=6000.0)
    put(ol, {ACTIVE: "on", COMMANDED: "60"})
    put(ol, {HOUSE: "unavailable", PEAK: ("unknown", {COV: None})})
    ol.run(1200)
    put(ol, {HOUSE: "400.0", PEAK: ("400.0", {COV: 0.0})})
    check("10 outage during a lease: held at 60 A on the first new sample", req(ol) == "60", req(ol))
    put(ol, {PEAK: ("400.0", {COV: 0.95})})
    check("10 outage during a lease: then raised, bounded to the commanded current plus 40 A", req(ol) == "100", req(ol))

    # --- HA5-d: the request sensor is available exactly when its state renders a number ----------------------------------------------------------------------------------------
    # After a switch from Manual to Auto or a Home Assistant restart there is no previous request: with readable inputs the state then renders the text 'unavailable' when the peak
    # window is not well populated or the lease flag / the commanded current cannot be read (the first request needs both gates). The availability must say the same, or a numeric
    # template sensor would read available with a non-numeric state. Both templates are rendered here separately, with the previous state given by hand.
    def pair(e, prev):
        it = next(i for i in e.thissens if i["name"] == "ECCO Gentle Auto Request")
        this = None if prev is None else T.S._StateObj(prev, e.w.t - 1000.0, e.w.t - 1000.0)
        return T.S._truthy(e.w.render_native(it["availability"], {"this": this})), e.w.render(it["state"], {"this": this}).strip()

    c0 = world(text)
    check("10 HA5-d control: a healthy world, no previous request: available, and the state is a number", pair(c0, None) == (True, "115") and pair(c0, "unavailable") == (True, "115"), str(pair(c0, None)))
    for label, sets in (("coverage 0", {PEAK: ("1500.0", {COV: 0.0})}), ("coverage 0.89", {PEAK: ("1500.0", {COV: 0.89})}), ("no coverage attribute", {PEAK: ("1500.0", {COV: None})}),
                        ("coverage above 10", {PEAK: ("1500.0", {COV: 11.0})}),
                        ("lease flag unknown", {ACTIVE: "unknown"}), ("lease flag unavailable", {ACTIVE: "unavailable"}),
                        ("lease active, commanded current unavailable", {ACTIVE: "on", COMMANDED: "unavailable"}), ("lease active, commanded current 12 A", {ACTIVE: "on", COMMANDED: "12"})):
        for prev, how in ((None, "no previous state"), ("unavailable", "previous state unavailable"), ("unknown", "previous state unknown")):
            e = world(text)
            put(e, sets)
            k = kernel(e)
            av, st = pair(e, prev)
            check(f"10 HA5-d {label}, {how}: the inputs are OK, there is no previous request: not available, and the state is the text unavailable",
                  isinstance(k, dict) and (av, st) == (False, "unavailable"), f"{av} {st!r} {e.st(INP)[:40]}")
    for label, sets in (("coverage 0", {PEAK: ("1500.0", {COV: 0.0})}), ("lease flag unknown", {ACTIVE: "unknown"})):
        e = world(text)
        put(e, sets)
        put(e, {MODE: "Manual"})
        put(e, {MODE: "Auto"})
        check(f"10 HA5-d {label}: a switch from Manual to Auto reads unavailable (the sensor entity), not a number and not a text under an available sensor", req(e) == "unavailable" and pair(e, e.st(AREQ))[0] is False,
              f"{req(e)} {pair(e, e.st(AREQ))}")
        put(e, {PEAK: ("1500.0", {COV: 0.95}), ACTIVE: "off"})
        check(f"10 HA5-d {label}: the gate opens and the first request is asked", req(e) == "115" and e.plan()[:1] == ["OK"], f"{req(e)} {e.st(T.PLAN)}")
    # the grid: modes x kinds of window x coverage x lease flag and commanded current x previous state. Available <=> the state is a multiple of 5 in 5..185; otherwise the state is 'unavailable'
    grid, n_av, n_un, n_first = [], 0, 0, 0
    for mode in ("Auto", "Manual"):
        for wl, kw in (("ok", {}), ("inputs unreadable", {"soc": "unknown"}), ("target reached", {"soc": 80.0}), ("window over", {"start": "2026-12-05 05:29:30"})):
            e = world(text, mode=mode, **kw)
            for cov in (None, 0.0, 0.89, 0.9, 1.0, 11.0):
                for lease, cmd in (("off", "unknown"), ("on", "120"), ("on", "unknown"), ("on", "12"), ("unknown", "120"), ("unavailable", "120")):
                    put(e, {PEAK: (e.st(PEAK), {COV: cov}), ACTIVE: lease, COMMANDED: cmd})
                    for prev in (None, "unavailable", "7", "200", "120"):
                        av, st = pair(e, prev)
                        num = st.isdigit() and 5 <= int(st) <= 185 and int(st) % 5 == 0
                        if av != num or not (num or st == "unavailable"):
                            grid.append(f"{mode}/{wl}/cov {cov}/{lease} {cmd}/prev {prev!r}: available {av}, state {st!r}")
                        n_av += 1 if av else 0
                        n_un += 0 if av else 1
                        n_first += 1 if (mode == "Auto" and wl == "ok" and prev in (None, "unavailable", "7", "200") and not av) else 0
    check("10 HA5-d grid: available exactly when the state is a number (a numeric sensor never renders text while available), 0 mismatches", not grid, f"{len(grid)} mismatches, first: {grid[:3]}")
    check("10 HA5-d grid: it is not vacuous (both kinds of case, and the no-previous-request refusal occur)", n_av >= 300 and n_un >= 300 and n_first >= 60, f"available {n_av}, unavailable {n_un}, first-request refusals {n_first}")


# ---------------------------------------------------------------------------------------------------------------------------------------
# [9] mutants
# ---------------------------------------------------------------------------------------------------------------------------------------
MUTANTS = [
    ("K01 watts per amp 60", "{%- set W_PER_A = 53.5 -%}", "{%- set W_PER_A = 60 -%}"),
    ("K02 efficiency 1.0", "{%- set EFF = 0.90 -%}", "{%- set EFF = 1.0 -%}"),
    ("K03 no import margin", "{%- set MARGIN_W = 500 -%}", "{%- set MARGIN_W = 0 -%}"),
    ("K04 no demand margin", "{%- set HOUSE_X = 1.2 -%}", "{%- set HOUSE_X = 1.0 -%}"),
    ("K05 the need is rounded down", "{%- set needa = ((needw / W_PER_A / 5) | round(0, 'ceil') | int) * 5 if needw > 0 else 0 -%}",
     "{%- set needa = ((needw / W_PER_A / 5) | round(0, 'floor') | int) * 5 if needw > 0 else 0 -%}"),
    ("K06 the cap is rounded up", "(([capw / W_PER_A / 5, 0] | max) | round(0, 'floor') | int) * 5", "(([capw / W_PER_A / 5, 0] | max) | round(0, 'ceil') | int) * 5"),
    ("K07 the peak is ignored", "{%- set house = [hn, hp] | max -%}", "{%- set house = hn -%}"),
    ("K08 a bad input raises the held request to 185 A instead of holding it", "{{ (p | int) if pok else 'unavailable' }}", "{{ 185 if pok else 'unavailable' }}"),
    ("K09 a small raise is never allowed at risk", "(t if ((pc * wpa) < needwe or ((t - pc) >= rstep and held >= dwell)) else pc)", "(t if (((t - pc) >= rstep and held >= dwell)) else pc)"),
    ("K10 a cap-driven decrease waits for the dwell like any other", "(t if (capa < pc or ((pc - t) >= rstep and held >= dwell)) else pc)", "(t if (((pc - t) >= rstep and held >= dwell)) else pc)"),
    ("K11 a small raise is always taken", "(t if ((pc * wpa) < needwe or ((t - pc) >= rstep and held >= dwell)) else pc)", "t"),
    ("K11b a raise ignores the dwell", "(t if ((pc * wpa) < needwe or ((t - pc) >= rstep and held >= dwell)) else pc)", "(t if ((pc * wpa) < needwe or ((t - pc) >= rstep)) else pc)"),
    ("K10b a discretionary decrease ignores the dwell", "(t if (capa < pc or ((pc - t) >= rstep and held >= dwell)) else pc)", "(t if (capa < pc or ((pc - t) >= rstep)) else pc)"),
    ("K12 SUSPENDED is not read", "['SUSPENDED', 'AT_MINIMUM_NOT_SUSPENDED', 'RESUMING']", "['AT_MINIMUM_NOT_SUSPENDED', 'RESUMING']"),
    ("K13 the power wanted is the larger", "([[k[11] | float(0), k[13] | float(0)] | min, 0] | max)", "([[k[11] | float(0), k[13] | float(0)] | max, 0] | max)"),
    ("K14 telemetry offline is not refused", "{%- if r.code == '' and not is_state('binary_sensor.ecco_clock_dongle_telemetry_online', 'on') -%}", "{%- if false -%}"),
    ("K15 the target is reached only above it", "{%- set done = 1 if (tgt > 0 and soc >= tgt) else 0 -%}", "{%- set done = 1 if (tgt > 0 and soc > tgt) else 0 -%}"),
    ("K16 after the aim the time left is one minute", "{%- set left = left_aim if left_aim >= MIN_LEFT_S else ([lend, MIN_LEFT_S] | max) -%}",
     "{%- set left = left_aim if left_aim >= MIN_LEFT_S else MIN_LEFT_S -%}"),
    # the two guards of the automatic request (the availability and the first branch of the state) are redundant on purpose: a mutant has to break both
    ("K17 the automatic request is computed in Manual mode (both guards removed)",
     ("{%- if not is_state('input_select.ecco_gentle_mode', 'Auto') -%}unavailable", "{{ is_state('input_select.ecco_gentle_mode', 'Auto') and (has_prev or"),
     ("{%- if false -%}unavailable", "{{ true and (has_prev or")),
    ("K18 the finished state asks for the highest current", "{%- set t = lo if fin else", "{%- set t = hi if fin else"),
    ("K19 the lowest accepted request is 60 A", "{%- set vmin = 5 -%}", "{%- set vmin = 60 -%}"),
    ("K20 the seam always reads the manual helper", "{{ states('sensor.ecco_gentle_auto_request') if is_state('input_select.ecco_gentle_mode', 'Auto')\n             else states('input_number.ecco_gentle_request_manual') }}",
     "{{ states('input_number.ecco_gentle_request_manual') }}"),
    ("K22 no dwell: an unforced change is taken at once", "{%- set DWELL_S = 600 -%}", "{%- set DWELL_S = 0 -%}"),
    # L: caught by the closed loop ALONE (the whole-percent SOC makes the undamped request flap near the aim)
    ("L01 no dwell: the closed loop sees the flapping", "{%- set DWELL_S = 600 -%}", "{%- set DWELL_S = 0 -%}"),
    ("K21 the aim ignores the buffer", "{%- set aim = end_ts - (bf * 60) -%}\n          {%- set soc = ", "{%- set aim = end_ts -%}\n          {%- set soc = "),
    # review fixes HA1 (the dongle's slew), HA2 (the peak window) and HA3 (the sentences)
    ("H01 a raise is not bounded to the commanded current", "{%- if o.v < 0 -%}unavailable{%- else -%}{{ ([o.v, up_max] | min) | int }}{%- endif -%}", "{%- if o.v < 0 -%}unavailable{%- else -%}{{ o.v | int }}{%- endif -%}"),
    ("H02 the slew is taken as 60 A", "{%- set SLEW_A = 40 -%}", "{%- set SLEW_A = 60 -%}"),
    ("H03 no lease freezes the raises (the first request of a night is the leftover of the last)", "{%- set up = 'free' if act == 'off' else ('bounded' if (act == 'on' and cmd_ok) else 'frozen') -%}",
     "{%- set up = 'bounded' if (act == 'on' and cmd_ok) else 'frozen' -%}"),
    ("H04 an unreadable commanded current leaves the raises free", "{%- set up = 'free' if act == 'off' else ('bounded' if (act == 'on' and cmd_ok) else 'frozen') -%}",
     "{%- set up = 'free' if act == 'off' else ('bounded' if (act == 'on' and cmd_ok) else 'free') -%}"),
    ("H05 a commanded current that is not a multiple of 5 is trusted", "{%- set cmd_ok = cmd >= 5 and cmd <= 185 and cmd == (cmd | int) and ((cmd | int) % 5) == 0 -%}", "{%- set cmd_ok = cmd >= 5 and cmd <= 185 -%}"),
    ("H06 the bound may go below the lowest allowed current", "{%- set up_max = ([[hi, cmd + SLEW_A] | min, lo] | max) if up == 'bounded' else hi -%}", "{%- set up_max = ([hi, cmd + SLEW_A] | min) if up == 'bounded' else hi -%}"),
    ("H07 no gate on the peak window", "{%- set can_up = cov >= COVER_MIN and cov <= 10 and up != 'frozen' -%}", "{%- set can_up = up != 'frozen' -%}"),
    ("H08 the window gate at 0.5", "{%- set COVER_MIN = 0.9 -%}", "{%- set COVER_MIN = 0.5 -%}"),
    ("H09 an unreadable lease does not freeze the raises", "{%- set can_up = cov >= COVER_MIN and cov <= 10 and up != 'frozen' -%}", "{%- set can_up = cov >= COVER_MIN and cov <= 10 -%}"),
    ("H10 the window gate also holds a decrease", "{%- elif t < pc -%}", "{%- elif t < pc and can_up -%}"),
    ("H11 the first request ignores the window", "{%- elif not pok -%}{%- set o.v = t if can_up else -1 -%}", "{%- elif not pok -%}{%- set o.v = t -%}"),
    ("H12 an absent coverage attribute counts as a full window", "{%- set cov = state_attr('sensor.ecco_gentle_house_load_peak_15m', 'age_coverage_ratio') | float(0)", "{%- set cov = state_attr('sensor.ecco_gentle_house_load_peak_15m', 'age_coverage_ratio') | float(1)"),
    ("A11 availability: an absent coverage attribute counts as a full window", "{%- set window = state_attr('sensor.ecco_gentle_house_load_peak_15m', 'age_coverage_ratio') | float(0)", "{%- set window = state_attr('sensor.ecco_gentle_house_load_peak_15m', 'age_coverage_ratio') | float(1)"),
    ("H13 the finished state waits for the window", "{%- if fin -%}{%- set o.v = t -%}", "{%- if fin and can_up -%}{%- set o.v = t -%}"),
    ("H14 a coverage above 10 (inf) is accepted", "cov >= COVER_MIN and cov <= 10 and up != 'frozen'", "cov >= COVER_MIN and up != 'frozen'"),
    ("S01 AT_MINIMUM_NOT_SUSPENDED claims the charge is not paused again", "and the charge could not be paused. Reduce the house load", "but charging is not paused. Reduce the house load"),
    ("S02 the reduction is only shown while HOLDING", "and v < rq and (holding or stepped) -%}", "and v < rq and holding -%}"),
    ("S03 any forced step-down ever counts as the current reduction", " and (((lc(states['sensor.ecco_clock_dongle_gentle_charge_commanded_current']) | float(0)) - (lc(states['sensor.ecco_clock_dongle_gentle_charge_forced_decreases']) | float(0))) | abs) <= 60 -%}", " -%}"),
    ("S04 the manual current's range is not checked", "{%- elif man_ok and man >= lo and man <= hi and man >= needa -%}", "{%- elif man_ok and man >= needa -%}"),
    ("S05 Manual with unreadable inputs says it is waiting", "{%- elif not ok and auto -%}Waiting for measurements (nothing will increase).", "{%- elif not ok -%}Waiting for measurements (nothing will increase)."),
    ("S06 a far finish time reads Ready", "{%- elif far and not active -%}", "{%- elif false -%}"),
    ("S07 Auto with no request reads Ready", "{%- elif auto and not (rq >= 5) -%}Waiting for measurements (nothing will increase).", "{%- elif false -%}Waiting for measurements (nothing will increase)."),
    ("S08 far starts at 55 h", "{%- set far = ok and lend > 20280 -%}", "{%- set far = ok and lend > 200000 -%}"),
    ("S09 the opening day is not named", "(' tomorrow' if (opens_ts | timestamp_custom('%j')) != (nw | timestamp_custom('%j')) else '')", "''"),
    # review fix HA5-a / HA5-b: the hold flag, the Stop Needs Owner flag and the import flag in the status sentences
    ("S10 SUSPENDED in a hold still says it will resume", "{%- elif active and stop == 'SUSPENDED' and holding -%}", "{%- elif false -%}"),
    ("S11 every SUSPENDED says it stays paused", "{%- elif active and stop == 'SUSPENDED' and holding -%}", "{%- elif active and stop == 'SUSPENDED' -%}"),
    ("S12 the Stop Needs Owner sentence is gone", "{%- if needs_owner -%}The stop of the grid charge source", "{%- if false -%}The stop of the grid charge source"),
    ("S13 the Stop Needs Owner sentence needs an active lease", "{%- if needs_owner -%}The stop of the grid charge source", "{%- if needs_owner and active -%}The stop of the grid charge source"),
    ("S14 the Stop Needs Owner flag reads the wrong state", "{%- set needs_owner = is_state('binary_sensor.ecco_clock_dongle_gentle_charge_stop_needs_owner', 'on') -%}",
     "{%- set needs_owner = not is_state('binary_sensor.ecco_clock_dongle_gentle_charge_stop_needs_owner', 'off') -%}"),
    ("S15 AT_MINIMUM_NOT_SUSPENDED claims an import breach without the dongle's flag", "{%- elif active and stop == 'AT_MINIMUM_NOT_SUSPENDED' and import_high -%}", "{%- elif active and stop == 'AT_MINIMUM_NOT_SUSPENDED' -%}"),
    ("S16 the import flag is not read (the import sentence is never said)", "{%- set import_high = is_state('binary_sensor.ecco_clock_dongle_gentle_charge_import_above_ceiling', 'on') -%}",
     "{%- set import_high = false -%}"),
    ("S17 the Stop Needs Owner sentence names the import without its flag", "{{ ', and the house import is above the ceiling' if import_high else '' }}", "{{ ', and the house import is above the ceiling' }}"),
    ("S18 the Stop Needs Owner sentence drops the Grid ticks", "Check the Grid ticks of the TOU slots on the inverter display; do not press END.\n          {%- elif not active and not enabled", "Do not press END.\n          {%- elif not active and not enabled"),
    # review fix HA5-d: the availability repeats the gate of the first request
    ("A01 availability: the peak window is not required", "{%- set first_ok = lease_ok and window >= 0.9 and window <= 10 -%}", "{%- set first_ok = lease_ok -%}"),
    ("A02 availability: the lease flag and the commanded current are not required", "{%- set first_ok = lease_ok and window >= 0.9 and window <= 10 -%}", "{%- set first_ok = window >= 0.9 and window <= 10 -%}"),
    ("A03 availability: a window below 0.9 but at least 0.5 is enough", "window >= 0.9 and window <= 10 -%}", "window >= 0.5 and window <= 10 -%}"),
    ("A04 availability: a coverage above 10 is accepted", "window >= 0.9 and window <= 10 -%}", "window >= 0.9 -%}"),
    ("A05 availability: an unreadable lease flag counts as no lease", "{%- set lease_ok = lease == 'off' or (lease == 'on' and", "{%- set lease_ok = lease != 'on' or (lease == 'on' and"),
    ("A06 availability: the commanded current need not be a multiple of 5", " and amps == (amps | int) and ((amps | int) % 5) == 0) -%}", ") -%}"),
    ("A07 availability: a finished window is not available without a previous request", "{%- set finished = inputs_ok and ((k[20] | int(0)) == 1 or (k[21] | int(0)) == 1) -%}", "{%- set finished = false -%}"),
    ("A08 availability: a previous request that is not a multiple of 5 counts", "{%- set has_prev = p >= 5 and p <= 185 and p == (p | int) and ((p | int) % 5) == 0 -%}", "{%- set has_prev = p >= 5 and p <= 185 -%}"),
    ("A09 availability: the readable inputs are not required for the first request", "(has_prev or (inputs_ok and (finished or first_ok)))", "(has_prev or finished or first_ok)"),
    ("A10 availability: a held previous request is not available while the inputs are bad", "(has_prev or (inputs_ok and (finished or first_ok)))", "(inputs_ok and (has_prev or finished or first_ok))"),
]


def battery(text: str, stop_early: bool = False, with_static: bool = True, extra=(), only=None) -> list[str]:
    """The fast sections in turn; stop_early (the mutants) ends at the first section that fails. with_static=False: the behavioural sections only (a mutant of a constant must be
    caught by what the law DOES, not only by the static pin of its value)."""
    FAILURES.clear()
    secs = list(only) if only is not None else ([static] if with_static else []) + [values, fail_closed, tables, window, status, switching, guards] + list(extra)
    for sec in secs:
        sec(text)
        if stop_early and FAILURES:
            break
    return list(FAILURES)


def mutants() -> None:
    caught = 0
    survivors = []
    problems = []
    for name, old, new in MUTANTS:
        olds, news = (old, new) if isinstance(old, tuple) else ((old,), (new,))
        counts = [T.TEXT.count(o) for o in olds]
        if counts != [1] * len(olds):
            problems.append(f"FAIL mutant {name}: pattern occurs {counts} times")
            continue
        mtext = T.TEXT
        for o, nw in zip(olds, news):
            mtext = mtext.replace(o, nw)
        try:
            fails = battery(mtext, stop_early=True, with_static=False, only=(closed,) if name.startswith("L") else None)
        except Exception as exc:  # noqa: BLE001 - an error is a kill (the mutant broke the package)
            fails = [f"raised {type(exc).__name__}"]
        if fails:
            caught += 1
        else:
            survivors.append(name)
    FAILURES.clear()
    FAILURES.extend(problems)
    for s in survivors:
        FAILURES.append("FAIL mutant survived: " + s)
    print(f"[9] mutants: {caught} of {len(MUTANTS)} caught; survivors: {survivors or 'none'}")


def main() -> int:
    t0 = time.time()
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else ""
    sections = {"1": static, "2": values, "3": fail_closed, "4": tables, "5": window, "6": status, "7": switching, "8": closed, "10": guards}
    FAILURES.clear()
    for k, fn in sections.items():
        if only and k not in only.split(","):
            continue
        t1 = time.time()
        n0 = len(FAILURES)
        fn(T.TEXT)
        print(f"[{k}] {'PASS' if len(FAILURES) == n0 else 'FAIL'} ({len(FAILURES) - n0} failures) in {time.time() - t1:.1f} s")
    fails = list(FAILURES)
    mf: list[str] = []
    if "--no-mutants" not in sys.argv and not only:
        t2 = time.time()
        mutants()
        mf = list(FAILURES)
        print(f"    mutants took {time.time() - t2:.1f} s")
    for f in fails + mf:
        print("  " + f)
    print(f"RESULT: {'PASS' if not (fails or mf) else 'FAIL'} in {time.time() - t0:.1f} s")
    # The repo's exit gate (registry/tests/test_offline_suite_exit_codes.py) wants a literal `if FAILURES:` returning non-zero after the last check.
    FAILURES[:] = fails + mf
    if FAILURES:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
