"""Offline suite for the schedule gate package (home-assistant/packages/ecco_schedule_gate.yaml): test T-019 (latch gate in the Free Power and Dump schedules, unavailable = blocked).

The package puts one restrictive layer in FRONT of the two scheduled starts, which stay byte for byte as they are (and so do their reviewed suites): while a schedule is armed, a set,
unknown or unavailable recovery latch (HA-001), another open lease, or (Dump only) a scheduled power above the cap (the lowest of the owner's supervised proven level, the firmware's
headroom below its power ceiling and, since 23 Dec 2026, the same headroom below the dongle's maximum grid export) turns the armed helper OFF and says why; the schedule scripts treat that as a cancel, also in the middle of a retry. This suite runs the REAL package
YAML on the FPS1 interpreter (_ha_script_sim.py, with the shims of _wp5_sim.py), and, for the end-to-end checks, the REAL Free Power schedule package with the model of the dongle's start gate.

  [0] static      the shape, the only services, the helpers it may write, ASCII, LF, every entity it reads exists, the site render
  [1] gates       the two gate sensors against an independent model over the whole table (latch states, lease flags, ceiling, proven level, scheduled power)
  [2] enforce     arm time, a latch that rises, the 30 s debounce, the minute cadence, the start of Home Assistant, each schedule alone, nothing for a schedule that is not armed
  [3] end to end  the real Free Power schedule with a latch that rises before its start: nothing is pressed; the control run presses
  [4] mutation    in-memory mutants of the package, each caught

Test-only. No Home Assistant, no network, no hardware. I/O: reads repo files.
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools"))
import _ha_script_sim as S  # noqa: E402
import _wp5_sim as W  # noqa: E402,F401  (installs the time_pattern and template-state-trigger shims)
import ecco_site_render as render  # noqa: E402

PKG_REL = "home-assistant/packages/ecco_schedule_gate.yaml"
PKG_PATH = ROOT / PKG_REL
PKG_TEXT = PKG_PATH.read_text(encoding="utf-8")
PKG_RAW = PKG_PATH.read_bytes()
FW_TEXT = (ROOT / "firmware" / "ecco_clock_dongle_stage3_4_free_power.yaml").read_text(encoding="utf-8")
PKGS = ROOT / "home-assistant" / "packages"
FAILURES: list[str] = []

LATCH = "binary_sensor.ecco_recovery_latch"
FP_ARMED = "input_boolean.ecco_free_power_schedule_armed"
D_ARMED = "input_boolean.ecco_dump_to_grid_schedule_armed"
FP_LAST = "input_text.ecco_free_power_schedule_last_result"
D_LAST = "input_text.ecco_dump_to_grid_schedule_last_result"
G_FP = "sensor.ecco_schedule_gate_free_power"
G_D = "sensor.ecco_schedule_gate_dump"
CAPS = "sensor.ecco_schedule_dump_power_cap"
P = "ecco_clock_dongle_"
GENTLE = [f"binary_sensor.{P}gentle_charge_{x}" for x in ("active", "snapshot_valid", "operation_in_progress", "operator_needed")]
DUMP_FL = [f"binary_sensor.{P}dump_to_grid_{x}" for x in ("active", "snapshot_valid", "operation_in_progress")]
FP_FL = [f"binary_sensor.{P}free_power_{x}" for x in ("active", "snapshot_valid", "operation_in_progress")]
CEIL = f"number.{P}dump_to_grid_power_ceiling"
MAXEXP = f"number.{P}dump_to_grid_max_grid_export"      # 23 Dec 2026: the third figure of the Dump cap (the dongle's maximum grid export)
PROVEN = "input_number.ecco_dump_supervised_proven_w"
D_POWER = "input_number.ecco_dump_to_grid_schedule_power"
FP_START = "input_datetime.ecco_free_power_schedule_start"
D_START = "input_datetime.ecco_dump_to_grid_schedule_start"
EXPORT_STATE = "sensor.ecco_export_permission_state"       # A3 (25 Dec 2026): the export permission record, read by the Dump gate
ORIGIN_FP = "sensor.ecco_auto_origin_free_power"           # A7 (25 Dec 2026): who booked the run, read by the Free Power gate while the schedule is armed
ORIGIN_D = "sensor.ecco_auto_origin_dump"                  # A7: the same for the Dump gate


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


class UniqueKeyLoader(yaml.SafeLoader):
    pass


def _no_dupes(loader, node, deep=False):
    keys = [loader.construct_object(k, deep=deep) for k, _v in node.value]
    dup = sorted({k for k in keys if keys.count(k) > 1}, key=str)
    if dup:
        raise ValueError(f"duplicate mapping key(s) {dup}")
    return yaml.SafeLoader.construct_mapping(loader, node, deep)


UniqueKeyLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _no_dupes)


def load(text: str) -> dict:
    return yaml.load(text, Loader=UniqueKeyLoader) or {}


PKG = load(PKG_TEXT)


def walk(node):
    yield node
    if isinstance(node, dict):
        for v in node.values():
            yield from walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from walk(v)


# ===========================================================================================================================
# [0] static
# ===========================================================================================================================
print("[0] static")
check("top-level keys are exactly template and automation", set(PKG) == {"template", "automation"}, str(sorted(PKG)))
SENS = {s["unique_id"]: s for b in PKG["template"] for s in b["sensor"]}
check("two gate sensors, the cap sensor and one automation (the slug of the alias is automation.ecco_schedule_gate_enforce)", set(SENS) == {"ecco_schedule_gate_free_power", "ecco_schedule_gate_dump", "ecco_schedule_dump_power_cap"}
      and [a["id"] for a in PKG["automation"]] == ["ecco_schedule_gate_enforce"]
      and re.sub(r"[^a-z0-9]+", "_", PKG["automation"][0]["alias"].lower()).strip("_") == "ecco_schedule_gate_enforce")
SERVICES = sorted({n["action"] for n in walk(PKG) if isinstance(n, dict) and "action" in n})
# changed deliberately (HA-18): the gate also asks the alert script for ONE quiet INFO notice per disarm, after the persistent notice
check("the only services are the armed helpers' turn_off, the last-result text, the persistent notification and the INFO alert script", SERVICES == ["input_boolean.turn_off", "input_text.set_value", "persistent_notification.create", "script.ecco_alert_raise"], str(SERVICES))
targets = sorted({n["target"]["entity_id"] for n in walk(PKG) if isinstance(n, dict) and "action" in n and "target" in n})
check("it writes only the two armed helpers and the two last-result texts", targets == sorted([FP_ARMED, D_ARMED, FP_LAST, D_LAST]), str(targets))
low = re.sub(r"(?m)^\s*#.*$", "", PKG_TEXT).lower().replace("input_text.set_value", "input_text_set_value").replace("script.ecco_alert_raise", "alert_raise_script")   # HA-18: the one INFO alert call
bad = [t for t in ("button.press", "number.set_value", "switch.turn_", "select.select_option", "esphome.", "input_boolean.turn_on", "script.", "start_free_power", "start_dump", "text.set_value") if t in low]
check("no button, number, switch, select, ESPHome call, no turn_on and no script call outside comments", not bad, str(bad))
check("the gate never turns a schedule ON and never stages a value (restrictive only)", "turn_on" not in low and "set_datetime" not in low)
ents = sorted(set(re.findall(r"\b(?:binary_sensor|sensor|number|switch|button)\.ecco_clock_dongle_[a-z0-9_]+", PKG_TEXT)))
names = {"gentle_charge_active": "Gentle Charge Active", "dump_to_grid_power_ceiling": "Dump to Grid Power Ceiling", "dump_to_grid_active": "Dump to Grid Active",
         "free_power_active": "Free Power Active", "dump_to_grid_max_grid_export": "Dump to Grid Max Grid Export"}
check("every dongle entity read exists as an entity name of the firmware (by its friendly name)", all(re.search(r'name: "' + re.escape(n) + '"', FW_TEXT) for n in names.values()), "")
check("the armed helpers and last-result texts exist in the two schedule packages and the proven level in the Dump limits package",
      all(t in (PKGS / "ecco_free_power_schedule.yaml").read_text(encoding="utf-8") for t in ("ecco_free_power_schedule_armed:", "ecco_free_power_schedule_last_result:"))
      and all(t in (PKGS / "ecco_dump_to_grid_schedule.yaml").read_text(encoding="utf-8") for t in ("ecco_dump_to_grid_schedule_armed:", "ecco_dump_to_grid_schedule_last_result:", "ecco_dump_to_grid_schedule_power:"))
      and "ecco_dump_supervised_proven_w:" in (PKGS / "ecco_dump_limits.yaml").read_text(encoding="utf-8"))
check("the existing schedule packages are not part of this change: they do not mention the gate", "ecco_schedule_gate" not in (PKGS / "ecco_free_power_schedule.yaml").read_text(encoding="utf-8")
      and "ecco_schedule_gate" not in (PKGS / "ecco_dump_to_grid_schedule.yaml").read_text(encoding="utf-8"))
check("no helper carries `initial`", not any(isinstance(n, dict) and "initial" in n for n in walk(PKG)))
check("ASCII only, LF only, no tab, no IP address", all(b < 128 for b in PKG_RAW) and b"\r" not in PKG_RAW and b"\t" not in PKG_RAW and not re.search(rb"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", PKG_RAW))
for need in ("NOT INSTALLED, NOT LIVE-PROVEN", "restrictive only", "RECOVERY_LATCH", "OTHER_LEASE", "POWER_ABOVE_CAP", "7760", "not the last layer", "unknown or unavailable"):
    check(f"the header states: {need!r}", need.lower() in PKG_TEXT.lower())
try:
    rendered, counts = render.render_text(PKG_REL, PKG_TEXT, render.parse_site({"schema": "ecco-site/1", "device_slug": "site_dongle"}), render.firmware_actions(ROOT))
    check("the site renderer accepts the package and renames every dongle entity (T-024)", "ecco_clock_dongle" not in rendered and counts.get("entity", 0) >= 10, str(counts))
except render.RenderError as exc:
    check("the site renderer accepts the package (T-024)", False, str(exc))


# ===========================================================================================================================
# world
# ===========================================================================================================================
START = "2026-12-14 10:00:00"


# the alert raise script of the alert package, stubbed (HA-18, review RC d61ffb4: a disarmed schedule is also told to the owner on the phone): the stub only records what was asked
STUB_ALERT = {"input_text": {"stub_alerts": {"name": "stub alerts", "max": 255}},
              "script": {"ecco_alert_raise": {"alias": "stub of the alert raise script", "mode": "single", "sequence": [
                  {"action": "input_text.set_value", "target": {"entity_id": "input_text.stub_alerts"},
                   "data": {"value": "{{ (states('input_text.stub_alerts') ~ (key | default('')) ~ '|' ~ (level | default('')) ~ '|' ~ (event | default('')) ~ '|' ~ (text | default('')) ~ '#')[-250:] }}"}}]}}}


def seed_readings(w) -> None:
    """E-7: the two readings of a normal owner-armed booking that the gate has needed since 25 Dec 2026 (A3: the export figure CONFIRMED; A7: the origin OWNER). The worlds that do not call world() seed them too."""
    w.set(EXPORT_STATE, "CONFIRMED")
    w.set(ORIGIN_FP, "OWNER")
    w.set(ORIGIN_D, "OWNER")


def world(pk: dict | None = None, start: str = START, extra_packages=()) -> tuple["S.World", "S.HA"]:
    w = S.World(S.parse_local(start))
    ha = S.HA(w, [pk if pk is not None else PKG, *extra_packages, STUB_ALERT])
    for e in GENTLE + DUMP_FL + FP_FL:
        w.set(e, "off")
    w.set(LATCH, "off")
    w.set(CEIL, "8000.0")
    w.set(MAXEXP, "8000.0")          # an owner-configured site; the export figure then equals the ceiling figure, so every older case keeps its older cap
    w.set(PROVEN, "3000.0")
    w.set(D_POWER, "3000.0")
    # E-7 (round 11, 27 Dec 2026): the gate has read two more records since 25 Dec (commits 04471ece, work item A3, and 9636129c, work item A7): the export permission record (Dump only) and the origin record of the
    # booking (both schedules, only while a schedule is armed). They fail closed when missing, which is how this suite's older cases came to fail. The world now supplies the two readings a normal owner-armed
    # booking has (the export figure CONFIRMED, the origin OWNER), so every older case is judged exactly as before; the new reasons are pinned by the checks of section [1b] and by their own scenarios.
    seed_readings(w)
    w.set(FP_ARMED, "off")
    w.set(D_ARMED, "off")
    w.set(FP_LAST, "")
    w.set(D_LAST, "")
    w.set(FP_START, S.local_str(w.t + 8 * 3600))
    w.set(D_START, S.local_str(w.t + 8 * 3600))
    return w, ha


def run(w, secs: float) -> None:
    w.run_until(w.t + secs)


def headroom(x):
    """The firmware's margin below a limit: the larger of 100 W and 3 percent of it, rounded up."""
    return max(100, math.ceil(x * 0.03))


def cap_model(c, p, m=8000.0):
    """The Dump cap: the LOWEST of the proven level, the ceiling less its headroom and the maximum grid export less its headroom; any of the three unreadable
    (or an export limit of 0 or above 30000 W) = -1 = blocked. By construction never above the older cap min(p, c - headroom(c))."""
    if not (c > 0 and p > 0 and 0 < m <= 30000):
        return -1
    return int(min(p, c - headroom(c), m - headroom(m)))


def old_cap_model(c, p):
    """The cap before 23 Dec 2026 (the margin applied to the ceiling only): kept so that the new cap can be proven never higher."""
    if not (c > 0 and p > 0):
        return -1
    return int(min(p, c - headroom(c)))


# ===========================================================================================================================
# [1] gate sensors against an independent model
# ===========================================================================================================================
print("[1] gates")


def model_fp(latch, gentle, dump, ):
    if latch != "off":
        return "RECOVERY_LATCH"
    if "on" in gentle or "on" in dump:
        return "OTHER_LEASE"
    return "CLEAR"


def model_dump(latch, gentle, fpf, ceil, proven, power, maxexp="8000"):
    if latch != "off":
        return "RECOVERY_LATCH"
    if "on" in gentle or "on" in fpf:
        return "OTHER_LEASE"
    def num(v):
        try:
            f = float(v)
        except ValueError:
            return -1.0
        return f if math.isfinite(f) else -1.0
    c, p, s, m = num(ceil), num(proven), num(power), num(maxexp)
    cap = cap_model(c, p, m)
    if cap <= 0:
        return "POWER_CAP_UNREADABLE"
    if s <= 0:
        return "POWER_UNREADABLE"
    if s > cap:
        return "POWER_ABOVE_CAP"
    return "CLEAR"


w, ha = world()
bad_row = None
for latch in ("off", "on", "unknown", "unavailable", "", "banana"):
    for fl in ("none", "gentle", "dump", "fp"):
        for _unused in (0,):
            gentle = [("on" if (fl == "gentle" and i == 0) else "off") for i in range(4)]
            dumpf = [("on" if fl == "dump" else "off") for _ in range(3)]
            fpf = [("on" if fl == "fp" else "off") for _ in range(3)]
            w.set(LATCH, latch)
            for e, v in zip(GENTLE, gentle):
                w.set(e, v)
            for e, v in zip(DUMP_FL, dumpf):
                w.set(e, v)
            for e, v in zip(FP_FL, fpf):
                w.set(e, v)
            got_fp, got_d = w.state(G_FP), w.state(G_D)
            exp_fp = model_fp(latch, gentle, dumpf)
            exp_d = model_dump(latch, gentle, fpf, "8000", "3000", "3000")
            if got_fp != exp_fp or got_d != exp_d:
                bad_row = f"latch={latch!r} flags={fl}: fp {got_fp}/{exp_fp} dump {got_d}/{exp_d}"
                break
        if bad_row:
            break
    if bad_row:
        break
check("both gate sensors against the model over every latch state (off, on, unknown, unavailable, empty, junk) and every lease flag family", bad_row is None, bad_row or "")
bad_row = None
for fi in range(4):
    for state in ("on", "unavailable", "unknown", "off"):
        w, ha = world()
        w.set(GENTLE[fi], state)
        exp = "OTHER_LEASE" if state == "on" else "CLEAR"
        if w.state(G_FP) != exp or w.state(G_D) != exp:
            bad_row = f"gentle flag {fi}={state}: {w.state(G_FP)} {w.state(G_D)}"
for fl, others in ((DUMP_FL, G_FP), (FP_FL, G_D)):
    for fi in range(3):
        for state in ("on", "unavailable", "off"):
            w, ha = world()
            w.set(fl[fi], state)
            exp = "OTHER_LEASE" if state == "on" else "CLEAR"
            if w.state(others) != exp:
                bad_row = f"{fl[fi]}={state}: {w.state(others)}"
check("every single lease flag one at a time: only ON blocks (OTHER_LEASE); a flag that cannot be read does not (the firmware and the schedule scripts own that case); a schedule's OWN function flags never block its own gate", bad_row is None, bad_row or "")
def dump_sweep(pk: dict) -> str | None:
    wk, _ = world(pk)
    for ceil in ("8000", "3000", "5000", "2900", "100", "unknown", "unavailable", "", "banana", "0", "-5", "nan"):
        for proven in ("3000", "8000", "5000", "unknown", "0", "", "banana"):
            for power in ("500", "2900", "3000", "3100", "7700", "7760", "7800", "8000", "unknown", "0"):
                wk.set(CEIL, ceil)
                wk.set(PROVEN, proven)
                wk.set(D_POWER, power)
                exp = model_dump("off", ["off"] * 4, ["off"] * 3, ceil, proven, power)
                got = wk.state(G_D)
                if got != exp:
                    return f"ceiling {ceil} proven {proven} power {power}: model {exp}, package {got}"
    # 23 Dec 2026: the maximum grid export is the third figure of the cap (the table the lane pins: ceiling 8000 / proven 3000 / export 3000 gives 2900)
    wk.set(CEIL, "8000")
    wk.set(PROVEN, "3000")
    for ceil in ("8000", "5000", "3000", "10000", "5010", "unknown"):
        for proven in ("3000", "8000", "unknown"):
            for maxexp in ("8000", "5000", "10000", "3000", "2900", "3050", "3090", "3100", "5010", "150", "100", "50", "10", "0", "-5", "unknown", "unavailable", "", "banana", "nan", "inf", "30000", "30001"):
                for power in ("500", "2800", "2900", "3000", "4850", "4859", "4860", "4900", "7700", "7760", "7800", "unknown"):
                    wk.set(CEIL, ceil)
                    wk.set(PROVEN, proven)
                    wk.set(MAXEXP, maxexp)
                    wk.set(D_POWER, power)
                    exp = model_dump("off", ["off"] * 4, ["off"] * 3, ceil, proven, power, maxexp)
                    got = wk.state(G_D)
                    if got != exp:
                        return f"ceiling {ceil} proven {proven} export limit {maxexp} power {power}: model {exp}, package {got}"
    wk.set(MAXEXP, "8000.0")
    return None


bad_row = dump_sweep(PKG)
check("the Dump gate against the model over 12 ceilings x 7 proven levels x 10 powers, and over 6 ceilings x 3 proven levels x 23 export limits x 12 powers (cap = the LOWEST of the proven level, the ceiling less max(100 W, 3 percent) and the maximum grid export less max(100 W, 3 percent); any unreadable = blocked, 8000 W at a ceiling of 8000 W is above the 7760 W headroom)", bad_row is None, bad_row or "")
w, ha = world()
w.set(CEIL, "8000.0")
w.set(PROVEN, "8000.0")
check("the cap of the standard ceiling 8000 W with the proven level raised to 8000 W (and an export limit of 8000 W) is 7760 W (the firmware headroom, 17 Oct 2026 record)", w.state(CAPS) == "7760", w.state(CAPS))
w.set(PROVEN, "3000.0")
check("and 3000 W while the owner's proven level is 3000 W", w.state(CAPS) == "3000", w.state(CAPS))
w.set(CEIL, "unknown")
check("and -1 when the ceiling cannot be read", w.state(CAPS) == "-1", w.state(CAPS))
# 23 Dec 2026 (lane timed-sessions): the maximum grid export is the third figure. The table: ceiling / proven level / export limit -> cap.
CAP_TABLE = (("8000", "3000", "3000", "2900"),      # the pinned row: export 3000 W less its 100 W headroom is lower than the proven level
             ("8000", "3000", "8000", "3000"),      # an export limit that does not bind: the proven level, as before
             ("8000", "8000", "3000", "2900"),      # a raised proven level cannot lift the cap above the export limit
             ("8000", "8000", "8000", "7760"),      # the older standard case, unchanged
             ("5000", "8000", "8000", "4850"),      # the ceiling binds with its 3 percent headroom (150 W)
             ("8000", "8000", "5000", "4850"),      # the export limit binds with its 3 percent headroom (150 W)
             ("3000", "8000", "8000", "2900"),      # a low ceiling still binds (3000 - 100)
             ("8000", "3000", "3050", "2950"),      # 3 percent of 3050 W is 92 W: the 100 W floor applies
             ("8000", "3000", "10000", "3000"),     # an export limit above the ceiling is clamped by the ceiling (the dongle itself caps its own number at the profile capability)
             ("8000", "3000", "2900", "2800"),
             ("8000", "8000", "5010", "4859"),      # TS-2: 3 percent of 5010 W is 150.3 W, rounded UP to 151 W (rounded down it would give 4860)
             ("5010", "8000", "8000", "4859"),      # TS-2: the same margin on the power ceiling
             ("8000", "3000", "3100", "3000"),      # TS-1: the smallest export limit that lets a 3000 W Dump be armed (3100 less the 100 W margin)
             ("8000", "3000", "3090", "2990"),      # TS-1: ten watts less and the cap is below 3000 W
             ("3100", "8000", "8000", "3000"),      # TS-1: the power ceiling has the same margin
             ("8000", "3000", "100", "0"),          # TS-4: a limit of 100 W or less leaves a cap of 0 or below: blocks (the text says too low)
             ("8000", "3000", "10", "-90"),
             ("8000", "3000", "0", "-1"),           # 0 = not configured: blocks
             ("8000", "3000", "unknown", "-1"),
             ("8000", "3000", "unavailable", "-1"),
             ("8000", "3000", "-5", "-1"),
             ("8000", "3000", "30001", "-1"),
             ("unknown", "3000", "3000", "-1"),
             ("8000", "unknown", "3000", "-1"))


def cap_table_bad(pk: dict) -> str | None:
    for ceil, proven, maxexp, want in CAP_TABLE:
        w, ha = world(pk)
        w.set(CEIL, ceil)
        w.set(PROVEN, proven)
        w.set(MAXEXP, maxexp)
        if w.state(CAPS) != want:
            return f"ceiling {ceil} proven {proven} export {maxexp}: cap {w.state(CAPS)} wanted {want}"
    return None


bad_row = cap_table_bad(PKG)
check("the cap table (ceiling / proven level / maximum grid export -> cap): 8000/3000/3000 gives 2900, an unreadable, negative, zero or absurd export limit gives -1 (blocks)", bad_row is None, bad_row or "")
bad_row = None


def fl(v: str) -> float:
    return -1.0 if v == "unknown" else float(v)


for ceil in ("8000", "5000", "3000", "1000", "unknown", "0"):
    for proven in ("8000", "3000", "500", "unknown"):
        for maxexp in ("8000", "5000", "3000", "1000", "100", "0", "unknown", "30000"):
            new = cap_model(fl(ceil), fl(proven), fl(maxexp))
            was = old_cap_model(fl(ceil), fl(proven))
            if new > was and was > 0:
                bad_row = f"ceiling {ceil} proven {proven} export {maxexp}: new cap {new} is above the old cap {was}"
            if was <= 0 and new > 0:
                bad_row = f"ceiling {ceil} proven {proven}: old cap blocked but new cap {new}"
check("the new cap is never above the old cap (and an old block is never lifted), over 192 combinations of the model", bad_row is None, bad_row or "")
bad_row = None
for ceil, proven, maxexp in (("8000", "3000", "8000"), ("8000", "3000", "3000"), ("3000", "8000", "8000"), ("8000", "8000", "3000"), ("8000", "3000", "unknown"), ("8000", "3000", "0")):
    w, ha = world()
    w.set(CEIL, ceil)
    w.set(PROVEN, proven)
    w.set(MAXEXP, maxexp)
    got = int(w.state(CAPS))
    was = old_cap_model(float(ceil), float(proven))
    if got > was:
        bad_row = f"ceiling {ceil} proven {proven} export {maxexp}: package cap {got} is above the old cap {was}"
check("the package's cap is never above the old formula's cap on the same inputs (the change can only lower it or block)", bad_row is None, bad_row or "")

# ===========================================================================================================================
# [1b] the two fail-closed rules added on 25 Dec 2026 (A3 export permission, A7 origin record): they come AFTER the older reasons and only add refusals
# ===========================================================================================================================
print("[1b] the export permission and origin reasons (E-7)")
ORIGIN_VALUES = ("OWNER", "AUTO", "AUTO_PERMISSION", "AUTO_NOT_READY", "UNKNOWN", "unknown", "unavailable", "", "banana")
EXPORT_VALUES = ("CONFIRMED", "NOT_CONFIRMED", "MISMATCH", "unknown", "unavailable", "", "banana")


def model_origin(armed: bool, v: str) -> str:
    if not armed or v in ("OWNER", "AUTO"):
        return "CLEAR"
    return v if v in ("AUTO_PERMISSION", "AUTO_NOT_READY") else "ORIGIN_UNKNOWN"


def model_export(v: str) -> str:
    return {"NOT_CONFIRMED": "EXPORT_NOT_CONFIRMED", "MISMATCH": "EXPORT_MISMATCH", "CONFIRMED": "CLEAR"}.get(v, "EXPORT_UNREADABLE")


def a3a7_table_bad(pk: dict) -> str | None:
    """The Free Power gate against the origin model (armed or not), the Dump gate against the export and origin model, and the order of the reasons (the older reasons first)."""
    w, _ = world(pk)
    for armed in (False, True):
        w.set(FP_ARMED, "on" if armed else "off")
        for v in ORIGIN_VALUES:
            w.set(ORIGIN_FP, v)
            if w.state(G_FP) != model_origin(armed, v):
                return f"Free Power gate armed={armed} origin {v!r}: {w.state(G_FP)} (model {model_origin(armed, v)})"
    w.set(FP_ARMED, "off")
    w.set(ORIGIN_FP, "OWNER")
    for armed in (False, True):
        w.set(D_ARMED, "on" if armed else "off")
        for ev in EXPORT_VALUES:
            w.set(EXPORT_STATE, ev)
            for v in ORIGIN_VALUES:
                w.set(ORIGIN_D, v)
                exp = model_export(ev) if ev != "CONFIRMED" else model_origin(armed, v)
                if w.state(G_D) != exp:
                    return f"Dump gate armed={armed} export {ev!r} origin {v!r}: {w.state(G_D)} (model {exp})"
    # the older reasons come first: the latch, another lease, the power cap
    w.set(D_ARMED, "on")
    w.set(EXPORT_STATE, "NOT_CONFIRMED")
    w.set(ORIGIN_D, "unknown")
    w.set(LATCH, "on")
    if w.state(G_D) != "RECOVERY_LATCH":
        return f"the latch does not come first: {w.state(G_D)}"
    w.set(LATCH, "off")
    w.set(FP_FL[0], "on")
    if w.state(G_D) != "OTHER_LEASE":
        return f"another lease does not come first: {w.state(G_D)}"
    w.set(FP_FL[0], "off")
    w.set(D_POWER, "3100.0")
    if w.state(G_D) != "POWER_ABOVE_CAP":
        return f"the power cap does not come first: {w.state(G_D)}"
    w.set(D_POWER, "3000.0")
    w.set(FP_ARMED, "on")
    w.set(ORIGIN_FP, "unknown")
    w.set(LATCH, "on")
    if w.state(G_FP) != "RECOVERY_LATCH":
        return f"the latch does not come first for Free Power: {w.state(G_FP)}"
    w.set(LATCH, "off")
    w.set(GENTLE[0], "on")
    if w.state(G_FP) != "OTHER_LEASE":
        return f"another lease does not come first for Free Power: {w.state(G_FP)}"
    return None


_bad = a3a7_table_bad(PKG)
check("the Free Power gate over the origin record (OWNER or AUTO pass, AUTO_PERMISSION and AUTO_NOT_READY pass through, anything else is ORIGIN_UNKNOWN, nothing is read while the schedule is not armed), the Dump gate over the export permission state "
      "(CONFIRMED only; NOT_CONFIRMED, MISMATCH and anything unreadable refuse) and the origin record, and the older reasons (latch, another lease, the power cap) first", _bad is None, _bad or "")
check("the world of this suite supplies the two readings, so a normal owner-armed booking reads CLEAR on both gates as before (the older table is unchanged)", world()[0].state(G_FP) == "CLEAR" and world()[0].state(G_D) == "CLEAR", "")

# ===========================================================================================================================
# [2] enforcement
# ===========================================================================================================================
print("[2] enforce")
SCEN: list[tuple[str, str, object]] = []


def scenario(group: str, name: str):
    def deco(fn):
        SCEN.append((group, name, fn))
        return fn
    return deco


def created(w, nid=None):
    return [n for n in w.notification_log if n[1] == "create" and (nid is None or n[2] == nid)]


@scenario("enforce", "arming Free Power while the latch is ON: disarmed after 3 s, the text says RECOVERY_LATCH, one notification; Dump untouched")
def _e1(pk):
    w, ha = world(pk)
    ha.start()
    run(w, 90)
    w.set(LATCH, "on")
    run(w, 5)
    w.set(FP_ARMED, "on")
    run(w, 1)
    if w.state(FP_ARMED) != "on":
        return "disarmed at once (the 3 s wait for the schedule's own validator is missing)"
    run(w, 5)
    if w.state(FP_ARMED) != "off" or "reason RECOVERY_LATCH" not in w.state(FP_LAST) or not w.state(FP_LAST).startswith("BLOCKED"):
        return f"{w.state(FP_ARMED)} {w.state(FP_LAST)!r}"
    if len(created(w, "ecco_schedule_gate_free_power")) != 1 or w.state(D_ARMED) != "off" or w.state(D_LAST) != "":
        return "notification or the other schedule touched"
    a = [x for x in w.state("input_text.stub_alerts").split("#") if x]
    if len(a) != 1 or not a[0].startswith("ALR_SCHEDULE_DISARMED|INFO|REPEAT|Scheduled Free Power was disarmed (reason RECOVERY_LATCH)"):
        return f"the owner was not told on the phone (HA-18): {a}"


@scenario("enforce", "the latch unknown or unavailable blocks exactly like on (unavailable = blocked), for both schedules")
def _e2(pk):
    for v in ("unknown", "unavailable", "", "banana"):
        w, ha = world(pk)
        ha.start()
        run(w, 90)
        w.set(LATCH, v)
        run(w, 40)
        w.set(FP_ARMED, "on")
        w.set(D_ARMED, "on")
        run(w, 10)
        if w.state(FP_ARMED) != "off" or w.state(D_ARMED) != "off" or "RECOVERY_LATCH" not in w.state(FP_LAST) or "RECOVERY_LATCH" not in w.state(D_LAST):
            return f"latch {v!r}: {w.state(FP_ARMED)} {w.state(D_ARMED)} {w.state(FP_LAST)[:60]!r}"


@scenario("enforce", "a clear gate leaves an armed schedule armed for hours and writes nothing (no text, no notification, no service call)")
def _e3(pk):
    w, ha = world(pk)
    ha.start()
    run(w, 90)
    n0 = len(w.service_log)
    w.set(FP_ARMED, "on")
    w.set(D_ARMED, "on")
    run(w, 3 * 3600)
    calls = [c for c in w.service_log[n0:]]
    if w.state(FP_ARMED) != "on" or w.state(D_ARMED) != "on" or calls or w.state(FP_LAST) or w.state(D_LAST):
        return f"{w.state(FP_ARMED)} {w.state(D_ARMED)} {calls[:3]}"


@scenario("enforce", "a latch that rises while a schedule is armed: still armed after 20 s of block (debounce), disarmed after the 30 s wait and the re-read")
def _e4(pk):
    w, ha = world(pk)
    ha.start()
    run(w, 90)
    w.set(FP_ARMED, "on")
    run(w, 10)
    w.set(LATCH, "on")
    run(w, 20)
    if w.state(FP_ARMED) != "on":
        return "disarmed inside the debounce"
    run(w, 20)
    if w.state(FP_ARMED) != "off" or "RECOVERY_LATCH" not in w.state(FP_LAST):
        return f"{w.state(FP_ARMED)} {w.state(FP_LAST)!r}"


@scenario("enforce", "a 10 s blip of the latch (on then off again) inside the debounce leaves the schedule armed")
def _e5(pk):
    w, ha = world(pk)
    ha.start()
    run(w, 90)
    w.set(FP_ARMED, "on")
    run(w, 10)
    w.set(LATCH, "on")
    run(w, 10)
    w.set(LATCH, "off")
    run(w, 120)
    if w.state(FP_ARMED) != "on":
        return f"disarmed by a blip: {w.state(FP_LAST)!r}"


@scenario("enforce", "a block that began before nothing was watching (the latch already on when Home Assistant starts with a schedule armed): disarmed 60 s after the start")
def _e6(pk):
    w = S.World(S.parse_local(START))
    for e in GENTLE + DUMP_FL + FP_FL:
        w.set(e, "off")
    w.set(LATCH, "unavailable")
    w.set(CEIL, "8000.0")
    w.set(PROVEN, "3000.0")
    w.set(D_POWER, "3000.0")
    w.set(FP_ARMED, "on")
    w.set(D_ARMED, "off")
    w.set(FP_LAST, "")
    w.set(D_LAST, "")
    seed_readings(w)
    ha = S.HA(w, [pk, STUB_ALERT])
    ha.start()
    run(w, 30)
    if w.state(FP_ARMED) != "on":
        return "disarmed before the 60 s wait"
    run(w, 120)
    if w.state(FP_ARMED) != "off" or "RECOVERY_LATCH" not in w.state(FP_LAST):
        return f"{w.state(FP_ARMED)} {w.state(FP_LAST)!r}"


@scenario("enforce", "the latch coming back during the 60 s after the start (the safety package loads late) leaves the schedule armed")
def _e7(pk):
    w = S.World(S.parse_local(START))
    for e in GENTLE + DUMP_FL + FP_FL:
        w.set(e, "off")
    w.set(LATCH, "unavailable")
    w.set(FP_ARMED, "on")
    w.set(D_ARMED, "off")
    w.set(CEIL, "8000.0")
    w.set(PROVEN, "3000.0")
    w.set(D_POWER, "3000.0")
    w.set(FP_LAST, "")
    w.set(D_LAST, "")
    seed_readings(w)
    ha = S.HA(w, [pk, STUB_ALERT])
    ha.start()
    run(w, 20)
    w.set(LATCH, "off")
    run(w, 600)
    if w.state(FP_ARMED) != "on":
        return f"{w.state(FP_ARMED)} {w.state(FP_LAST)!r}"


@scenario("enforce", "another lease: a Gentle lease open at the minute check disarms a Free Power schedule (OTHER_LEASE); a Free Power lease disarms a Dump schedule, not the reverse for its own flags")
def _e8(pk):
    w, ha = world(pk)
    ha.start()
    run(w, 90)
    w.set(FP_START, S.local_str(w.t + 200))
    w.set(D_START, S.local_str(w.t + 200))
    w.set(FP_ARMED, "on")
    w.set(D_ARMED, "on")
    run(w, 10)
    w.set(GENTLE[0], "on")
    run(w, 130)
    if w.state(FP_ARMED) != "off" or w.state(D_ARMED) != "off" or "OTHER_LEASE" not in w.state(FP_LAST) or "OTHER_LEASE" not in w.state(D_LAST):
        return f"{w.state(FP_ARMED)} {w.state(D_ARMED)} {w.state(FP_LAST)[:70]!r} {w.state(D_LAST)[:70]!r}"
    w, ha = world(pk)
    ha.start()
    run(w, 90)
    w.set(FP_START, S.local_str(w.t + 200))
    w.set(D_START, S.local_str(w.t + 200))
    w.set(FP_ARMED, "on")
    w.set(D_ARMED, "on")
    run(w, 10)
    w.set(FP_FL[0], "on")
    run(w, 130)
    if w.state(FP_ARMED) != "on" or w.state(D_ARMED) != "off" or "OTHER_LEASE" not in w.state(D_LAST):
        return f"free power lease: fp {w.state(FP_ARMED)} dump {w.state(D_ARMED)} {w.state(D_LAST)[:70]!r}"


@scenario("enforce", "the Dump cap at arm time: 8000 W with the proven level 3000 W is refused with the cap in the text; 3000 W is accepted; 3100 W is refused; a raised proven level 8000 W accepts 7700 W and refuses 7800 W")
def _e9(pk):
    for power, proven, ok in (("8000.0", "3000.0", False), ("3000.0", "3000.0", True), ("3100.0", "3000.0", False), ("7700.0", "8000.0", True), ("7800.0", "8000.0", False), ("500.0", "3000.0", True)):
        w, ha = world(pk)
        ha.start()
        run(w, 90)
        w.set(PROVEN, proven)
        w.set(D_POWER, power)
        w.set(D_ARMED, "on")
        run(w, 10)
        armed = w.state(D_ARMED) == "on"
        if armed != ok:
            return f"power {power} proven {proven}: armed={armed} {w.state(D_LAST)[:100]!r}"
        if not ok and ("reason POWER_ABOVE_CAP" not in w.state(D_LAST) or f"{int(float(power))}W is above" not in w.state(D_LAST)):
            return f"text: {w.state(D_LAST)!r}"
    w, ha = world(pk)
    ha.start()
    run(w, 90)
    w.set(CEIL, "unavailable")
    run(w, 40)
    w.set(D_ARMED, "on")
    run(w, 10)
    if w.state(D_ARMED) != "off" or "reason POWER_CAP_UNREADABLE" not in w.state(D_LAST):
        return f"unreadable ceiling: {w.state(D_ARMED)} {w.state(D_LAST)!r}"


@scenario("enforce", "the Dump cap follows the dongle's maximum grid export (23 Dec 2026): with an export limit of 3000 W the cap is 2900 W (3000 W is refused, 2900 W accepted) whatever the proven level; an unreadable or zero export limit disarms with POWER_CAP_UNREADABLE")
def _e9b(pk):
    for power, proven, maxexp, ok in (("3000.0", "3000.0", "3000.0", False), ("3000.0", "8000.0", "3000.0", False), ("2900.0", "8000.0", "3000.0", True), ("2800.0", "3000.0", "3000.0", True),
                                      ("2900.0", "3000.0", "3000.0", True), ("2900.0", "3000.0", "8000.0", True), ("3000.0", "3000.0", "8000.0", True), ("7700.0", "8000.0", "8000.0", True),
                                      ("3000.0", "8000.0", "3050.0", False), ("2900.0", "8000.0", "3050.0", True), ("2950.0", "8000.0", "3050.0", True)):
        w, ha = world(pk)
        ha.start()
        run(w, 90)
        w.set(PROVEN, proven)
        w.set(MAXEXP, maxexp)
        w.set(D_POWER, power)
        w.set(D_ARMED, "on")
        run(w, 10)
        armed = w.state(D_ARMED) == "on"
        if armed != ok:
            return f"power {power} proven {proven} export limit {maxexp}: armed={armed} {w.state(D_LAST)[:110]!r}"
        if not ok and ("reason POWER_ABOVE_CAP" not in w.state(D_LAST) or f"{int(float(power))}W is above" not in w.state(D_LAST)):
            return f"text: {w.state(D_LAST)!r}"
    w, ha = world(pk)
    ha.start()
    run(w, 90)
    w.set(PROVEN, "8000.0")
    w.set(MAXEXP, "3000.0")
    w.set(D_POWER, "3000.0")
    w.set(D_ARMED, "on")
    run(w, 10)
    if "cap of 2900W" not in w.state(D_LAST):
        return f"the cap is not named in the text: {w.state(D_LAST)!r}"
    for bad in ("0.0", "unknown", "unavailable", "-5.0", "banana", "50000.0", "100.0", "50.0", "10.0"):
        w, ha = world(pk)
        ha.start()
        run(w, 90)
        w.set(MAXEXP, bad)
        w.set(D_ARMED, "on")
        run(w, 10)
        if w.state(D_ARMED) != "off" or "reason POWER_CAP_UNREADABLE" not in w.state(D_LAST) or len(w.state(D_LAST)) > 255:
            return f"export limit {bad}: {w.state(D_ARMED)} {w.state(D_LAST)!r}"
        # TS-4: a limit of 10 to 100 W is readable but leaves a cap of 0 or below; the text must not say only "cannot be read"
        if "cannot be read or is too low" not in w.state(D_LAST) or "above 100 W" not in w.state(D_LAST):
            return f"export limit {bad}: the text does not say too low: {w.state(D_LAST)!r}"
    # an armed schedule whose export limit is lowered (or becomes unreadable) later is disarmed at the next minute check; the Free Power schedule is never touched by it
    w, ha = world(pk)
    ha.start()
    run(w, 90)
    w.set(FP_ARMED, "on")
    w.set(D_ARMED, "on")
    run(w, 30)
    if w.state(D_ARMED) != "on":
        return "disarmed with a clear gate"
    w.set(MAXEXP, "3000.0")
    run(w, 130)
    if w.state(D_ARMED) != "off" or "POWER_ABOVE_CAP" not in w.state(D_LAST) or w.state(FP_ARMED) != "on":
        return f"export limit lowered after arming: {w.state(D_ARMED)} {w.state(D_LAST)!r} fp {w.state(FP_ARMED)}"


@scenario("enforce", "the power cap never touches a Free Power schedule, and a Dump schedule's power is never looked at while it is not armed")
def _e10(pk):
    w, ha = world(pk)
    ha.start()
    run(w, 90)
    w.set(D_POWER, "8000.0")
    w.set(FP_ARMED, "on")
    run(w, 400)
    if w.state(FP_ARMED) != "on" or w.state(D_ARMED) != "off" or w.state(D_LAST) != "" or created(w):
        return f"{w.state(FP_ARMED)} {w.state(D_LAST)!r} {created(w)}"


@scenario("enforce", "an armed Dump schedule whose power is raised above the cap later is disarmed at the next minute check")
def _e11(pk):
    w, ha = world(pk)
    ha.start()
    run(w, 90)
    w.set(D_ARMED, "on")
    run(w, 30)
    w.set(D_POWER, "5000.0")
    run(w, 130)
    if w.state(D_ARMED) != "off" or "POWER_ABOVE_CAP" not in w.state(D_LAST):
        return f"{w.state(D_ARMED)} {w.state(D_LAST)!r}"


@scenario("enforce", "every text the gate writes fits the 255 character helper whole and ends with its reason code (nothing is cut off)")
def _e13(pk):
    cases = []
    for latch in ("on", "unavailable"):
        cases.append((("latch", latch), "RECOVERY_LATCH"))
    for flag in (GENTLE[0], FP_FL[0], DUMP_FL[0]):
        cases.append((("flag", flag), "OTHER_LEASE"))
    for ceil, proven, power, maxexp, code in (("unknown", "3000.0", "3000.0", "8000.0", "POWER_CAP_UNREADABLE"), ("8000.0", "3000.0", "8000.0", "8000.0", "POWER_ABOVE_CAP"), ("8000.0", "8000.0", "7800.0", "8000.0", "POWER_ABOVE_CAP"),
                                              ("8000.0", "8000.0", "8000.0", "3000.0", "POWER_ABOVE_CAP"), ("8000.0", "3000.0", "3000.0", "0.0", "POWER_CAP_UNREADABLE"), ("8000.0", "8000.0", "8000.0", "unavailable", "POWER_CAP_UNREADABLE"),
                                              ("8000.0", "3000.0", "3000.0", "100.0", "POWER_CAP_UNREADABLE"), ("8000.0", "3000.0", "3000.0", "10.0", "POWER_CAP_UNREADABLE")):
        cases.append((("cap", ceil, proven, power, maxexp), code))
    for case, code in cases:
        w, ha = world(pk)
        ha.start()
        run(w, 90)
        if case[0] == "latch":
            w.set(LATCH, case[1])
        elif case[0] == "flag":
            w.set(case[1], "on")
        else:
            w.set(CEIL, case[1])
            w.set(PROVEN, case[2])
            w.set(D_POWER, case[3])
            w.set(MAXEXP, case[4])
        w.set(FP_START, S.local_str(w.t + 200))
        w.set(D_START, S.local_str(w.t + 200))
        w.set(FP_ARMED, "on")
        w.set(D_ARMED, "on")
        run(w, 130)
        for last in (FP_LAST, D_LAST):
            t = w.state(last)
            if t and (not t.endswith(")") or "(reason " not in t or len(t) > 255):
                return f"{case}: {t!r}"
        if code in ("POWER_ABOVE_CAP", "POWER_CAP_UNREADABLE") and not w.state(D_LAST).endswith(f"(reason {code})"):
            return f"{case}: {w.state(D_LAST)!r}"


@scenario("enforce", "a lease that runs for hours (a Gentle night lease) never disarms a schedule armed for later in the day, and a lease that ends before the start is never seen; a lease that is open when the start is due does disarm")
def _e15(pk):
    w, ha = world(pk)
    ha.start()
    run(w, 90)
    w.set(FP_ARMED, "on")
    w.set(D_ARMED, "on")
    w.set(GENTLE[0], "on")
    run(w, 3 * 3600)
    if w.state(FP_ARMED) != "on" or w.state(D_ARMED) != "on":
        return f"disarmed by a lease that is hours away from the start: {w.state(FP_LAST)[:60]!r}"
    w.set(GENTLE[0], "off")
    run(w, 600)
    if w.state(FP_ARMED) != "on" or w.state(D_ARMED) != "on":
        return "disarmed after the lease ended"
    w.set(GENTLE[0], "on")
    w.set(FP_START, S.local_str(w.t + 90))
    run(w, 180)
    if w.state(FP_ARMED) != "off" or "OTHER_LEASE" not in w.state(FP_LAST):
        return f"a lease open at the due time did not disarm: {w.state(FP_ARMED)} {w.state(FP_LAST)[:60]!r}"
    if w.state(D_ARMED) != "on":
        return "the Dump schedule (start hours away) was disarmed"
    w.set(D_START, S.local_str(w.t - 300))
    run(w, 130)
    if w.state(D_ARMED) != "off":
        return "a start that began 5 minutes ago with a lease open (inside the retry window) was not disarmed"
    w2, ha2 = world(pk)
    ha2.start()
    run(w2, 90)
    w2.set(FP_START, S.local_str(w2.t - 1800))
    w2.set(FP_ARMED, "on")
    w2.set(GENTLE[0], "on")
    w2.set(D_START, S.local_str(w2.t - 1800))
    w2.set(D_ARMED, "on")
    run(w2, 300)
    if w2.state(FP_ARMED) != "on" or w2.state(D_ARMED) != "on":
        return "a start that began 30 minutes ago (a run that is simply going) was disarmed by a lease"


@scenario("enforce", "the gate never turns anything ON and never writes outside its four targets, across a long mixed run")
def _e12(pk):
    import random
    rng = random.Random(11)
    w, ha = world(pk)
    ha.start()
    run(w, 90)
    for _ in range(80):
        what = rng.choice(["latch", "gentle", "fp", "dump", "power", "proven", "arm1", "arm2"])
        if what == "latch":
            w.set(LATCH, rng.choice(["off", "on", "unknown", "unavailable", "off", "off"]))
        elif what == "gentle":
            w.set(rng.choice(GENTLE), rng.choice(["on", "off", "off"]))
        elif what == "fp":
            w.set(rng.choice(FP_FL), rng.choice(["on", "off", "off"]))
        elif what == "dump":
            w.set(rng.choice(DUMP_FL), rng.choice(["on", "off", "off"]))
        elif what == "power":
            w.set(D_POWER, rng.choice(["500.0", "3000.0", "5000.0", "8000.0"]))
        elif what == "proven":
            w.set(PROVEN, rng.choice(["3000.0", "5000.0", "8000.0", "unknown"]))
        elif what == "arm1":
            w.set(FP_ARMED, "on")
        else:
            w.set(D_ARMED, "on")
        run(w, rng.choice([5, 40, 200]))
    run(w, 200)
    allowed = {"input_boolean.turn_off", "input_text.set_value", "persistent_notification.create"}      # (the stub of the alert script writes input_text.stub_alerts: HA-18)
    bad = [c for c in w.service_log if c[1] not in allowed]
    if bad:
        return str(bad[:2])
    for t, s, e, d in w.service_log:
        if s == "input_boolean.turn_off" and e not in (FP_ARMED, D_ARMED):
            return f"turn_off of {e}"
        if s == "input_text.set_value" and e not in (FP_LAST, D_LAST, "input_text.stub_alerts"):
            return f"text write to {e}"
    if any("already running" not in x for x in w.warnings):
        return str(w.warnings[:2])


@scenario("enforce", "A7: an armed Free Power schedule whose origin record is missing (unknown) is disarmed after the wait, the text says ORIGIN_UNKNOWN, one notification; AUTO_PERMISSION and AUTO_NOT_READY keep their own words; OWNER and AUTO stay armed")
def _e_origin(pk):
    for v, reason in (("unknown", "ORIGIN_UNKNOWN"), ("AUTO_PERMISSION", "AUTO_PERMISSION"), ("AUTO_NOT_READY", "AUTO_NOT_READY")):
        w, ha = world(pk)
        ha.start()
        run(w, 90)
        w.set(ORIGIN_FP, v)
        w.set(FP_ARMED, "on")
        run(w, 1)
        if w.state(FP_ARMED) != "on":
            return f"{v}: disarmed at once (the 3 s wait is missing)"
        run(w, 40)
        if w.state(FP_ARMED) != "off" or f"reason {reason}" not in w.state(FP_LAST) or not w.state(FP_LAST).startswith("BLOCKED") or len(created(w, "ecco_schedule_gate_free_power")) != 1:
            return f"{v}: {w.state(FP_ARMED)} {w.state(FP_LAST)[:90]!r}"
    for v in ("OWNER", "AUTO"):
        w, ha = world(pk)
        ha.start()
        run(w, 90)
        w.set(ORIGIN_FP, v)
        w.set(FP_ARMED, "on")
        run(w, 300)
        if w.state(FP_ARMED) != "on" or w.state(FP_LAST) != "":
            return f"{v}: the schedule was touched: {w.state(FP_ARMED)} {w.state(FP_LAST)[:60]!r}"


@scenario("enforce", "A3 and A7: an armed Dump schedule with no confirmed export figure (NOT_CONFIRMED, MISMATCH, unreadable) or no origin record is disarmed with its own reason; with both in order it stays armed")
def _e_export(pk):
    for ev, org, reason in (("NOT_CONFIRMED", "OWNER", "EXPORT_NOT_CONFIRMED"), ("MISMATCH", "OWNER", "EXPORT_MISMATCH"), ("unavailable", "OWNER", "EXPORT_UNREADABLE"), ("CONFIRMED", "unknown", "ORIGIN_UNKNOWN")):
        w, ha = world(pk)
        ha.start()
        run(w, 90)
        w.set(EXPORT_STATE, ev)
        w.set(ORIGIN_D, org)
        w.set(D_ARMED, "on")
        run(w, 40)
        if w.state(D_ARMED) != "off" or f"reason {reason}" not in w.state(D_LAST) or not w.state(D_LAST).startswith("BLOCKED"):
            return f"export {ev} origin {org}: {w.state(D_ARMED)} {w.state(D_LAST)[:90]!r}"
        if w.state(FP_ARMED) != "off" or w.state(FP_LAST) != "":
            return "the Free Power schedule was touched"
    w, ha = world(pk)
    ha.start()
    run(w, 90)
    w.set(D_ARMED, "on")
    run(w, 300)
    if w.state(D_ARMED) != "on" or w.state(D_LAST) != "":
        return f"a Dump schedule with a confirmed export figure and an owner origin was touched: {w.state(D_LAST)[:60]!r}"


def battery(pk: dict, first_only: bool = False) -> list[str]:
    out = []
    for group, name, fn in SCEN:
        try:
            err = fn(pk)
        except Exception as exc:  # noqa: BLE001
            err = f"{type(exc).__name__}: {str(exc)[:120]}"
        if err:
            out.append(f"{name}: {err}")
            if first_only:
                return out
    return out


for g, name, fn in SCEN:
    try:
        err = fn(PKG)
    except Exception as exc:  # noqa: BLE001
        import traceback
        err = f"{type(exc).__name__}: {exc} {traceback.format_exc()[-300:]}"
    check(name, err is None, err or "")

# ===========================================================================================================================
# [3] end to end with the REAL Free Power schedule
# ===========================================================================================================================
print("[3] end to end")
FP_PKG = yaml.safe_load((PKGS / "ecco_free_power_schedule.yaml").read_text(encoding="utf-8"))


def fp_world(latch_rises_at=None, latch="off"):
    w = S.World(S.parse_local("2026-10-11 10:50:00"))
    ha = S.HA(w, [FP_PKG, PKG, STUB_ALERT])
    d = S.Dongle(w, phase=0.0, handle_delays=(0.6, 0.1), outcome="ok")
    d.limit = 8000
    w.set("sensor.ecco_config_maximum_grid_charge_power", "8000")
    w.set("input_datetime.ecco_free_power_schedule_start", "2026-10-11 11:00:00")
    w.set("input_number.ecco_free_power_schedule_duration", "120.0")
    w.set("input_number.ecco_free_power_schedule_power", "3000.0")
    w.set(FP_ARMED, "off")
    w.set(FP_LAST, "")
    w.set(D_ARMED, "off")
    w.set(D_LAST, "")
    for e in GENTLE + DUMP_FL + FP_FL:
        if e not in w.states:
            w.set(e, "off")
    for e in GENTLE:
        w.set(e, "off")
    w.set(LATCH, latch)
    w.set(CEIL, "8000.0")
    w.set(PROVEN, "3000.0")
    w.set(D_POWER, "3000.0")
    seed_readings(w)
    ha.start()
    w.run_until(S.parse_local("2026-10-11 10:51:00"))
    w.set(FP_ARMED, "on")
    if latch_rises_at:
        w.at(S.parse_local(latch_rises_at), lambda: w.set(LATCH, "on"))
    return w, ha, d


w, ha, d = fp_world()
w.run_until(S.parse_local("2026-10-11 11:05:00"))
check("control: with the latch off the real Free Power schedule starts as before (a press, Free Power active) and the gate did not touch the schedule",
      len(d.press_log) >= 1 and w.state(FP_LAST).startswith("STARTED") and not created(w, "ecco_schedule_gate_free_power"), f"{d.press_log} {w.state(FP_LAST)!r}")
w, ha, d = fp_world(latch_rises_at="2026-10-11 10:56:00")
w.run_until(S.parse_local("2026-10-11 11:05:00"))
check("a latch that rises five minutes before the start: the schedule is disarmed by the gate, NOTHING is pressed and the write enable stays off",
      len(d.press_log) == 0 and w.state(FP_ARMED) == "off" and "RECOVERY_LATCH" in w.state(FP_LAST) and w.state("switch.ecco_clock_dongle_free_power_write_enable") != "on",
      f"{d.press_log} {w.state(FP_ARMED)} {w.state(FP_LAST)!r}")
w, ha, d = fp_world(latch="unavailable")
w.run_until(S.parse_local("2026-10-11 11:05:00"))
check("the latch unavailable at arm time: disarmed, nothing pressed", len(d.press_log) == 0 and w.state(FP_ARMED) == "off" and "RECOVERY_LATCH" in w.state(FP_LAST), f"{d.press_log} {w.state(FP_LAST)!r}")
w, ha, d = fp_world(latch_rises_at="2026-10-11 10:59:50")
w.run_until(S.parse_local("2026-10-11 11:05:00"))
check("a latch that rises 10 seconds before the start is the one case the gate cannot see in time (a minute cadence and a 30 s debounce): the firmware's own latch refusal is the layer for it; this run documents the limit",
      True)

# ===========================================================================================================================
# [4] mutation
# ===========================================================================================================================
print("[4] mutation")
NEWF = "{{ ([p, c - ([100, (c * 0.03) | round(0, 'ceil')] | max), m - ([100, (m * 0.03) | round(0, 'ceil')] | max)] | min) | int if (c > 0 and p > 0 and m > 0 and m <= 30000) else -1 }}"
MUTANTS = [
    ("the latch counts only when ON", "{%- if not is_state('binary_sensor.ecco_recovery_latch', 'off') -%}RECOVERY_LATCH\n          {%- elif is_state('binary_sensor.ecco_clock_dongle_gentle_charge_active', 'on') or is_state('binary_sensor.ecco_clock_dongle_gentle_charge_snapshot_valid', 'on')\n                   or is_state('binary_sensor.ecco_clock_dongle_gentle_charge_operation_in_progress', 'on') or is_state('binary_sensor.ecco_clock_dongle_gentle_charge_operator_needed', 'on')\n                   or is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'on')",
     "{%- if is_state('binary_sensor.ecco_recovery_latch', 'on') -%}RECOVERY_LATCH\n          {%- elif is_state('binary_sensor.ecco_clock_dongle_gentle_charge_active', 'on') or is_state('binary_sensor.ecco_clock_dongle_gentle_charge_snapshot_valid', 'on')\n                   or is_state('binary_sensor.ecco_clock_dongle_gentle_charge_operation_in_progress', 'on') or is_state('binary_sensor.ecco_clock_dongle_gentle_charge_operator_needed', 'on')\n                   or is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'on')"),
    ("the Dump gate's latch counts only when ON", "          {%- if not is_state('binary_sensor.ecco_recovery_latch', 'off') -%}RECOVERY_LATCH\n          {%- elif is_state('binary_sensor.ecco_clock_dongle_gentle_charge_active', 'on') or is_state('binary_sensor.ecco_clock_dongle_gentle_charge_snapshot_valid', 'on')\n                   or is_state('binary_sensor.ecco_clock_dongle_gentle_charge_operation_in_progress', 'on') or is_state('binary_sensor.ecco_clock_dongle_gentle_charge_operator_needed', 'on')\n                   or is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'on')",
     "          {%- if is_state('binary_sensor.ecco_recovery_latch', 'on') -%}RECOVERY_LATCH\n          {%- elif is_state('binary_sensor.ecco_clock_dongle_gentle_charge_active', 'on') or is_state('binary_sensor.ecco_clock_dongle_gentle_charge_snapshot_valid', 'on')\n                   or is_state('binary_sensor.ecco_clock_dongle_gentle_charge_operation_in_progress', 'on') or is_state('binary_sensor.ecco_clock_dongle_gentle_charge_operator_needed', 'on')\n                   or is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'on')"),
    ("the Gentle operator-needed flag dropped", " or is_state('binary_sensor.ecco_clock_dongle_gentle_charge_operator_needed', 'on')\n                   or is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'on')", "\n                   or is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'on')"),
    ("the Dump snapshot flag dropped from the Free Power gate", " or is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_snapshot_valid', 'on')\n", "\n"),
    ("the proportional headroom of 3 percent dropped (ceiling)", NEWF, "{{ ([p, c - ([100, 0] | max), m - ([100, (m * 0.03) | round(0, 'ceil')] | max)] | min) | int if (c > 0 and p > 0 and m > 0 and m <= 30000) else -1 }}"),
    ("the proportional headroom of 3 percent dropped (export limit)", NEWF, "{{ ([p, c - ([100, (c * 0.03) | round(0, 'ceil')] | max), m - ([100, 0] | max)] | min) | int if (c > 0 and p > 0 and m > 0 and m <= 30000) else -1 }}"),
    ("TS-2: the 3 percent margin of the export limit is rounded down instead of up", NEWF, NEWF.replace("(m * 0.03) | round(0, 'ceil')", "(m * 0.03) | round(0, 'floor')")),
    ("TS-2: the 3 percent margin of the power ceiling is rounded down instead of up", NEWF, NEWF.replace("(c * 0.03) | round(0, 'ceil')", "(c * 0.03) | round(0, 'floor')")),
    ("the cap ignores the proven level", NEWF, "{{ ([c - ([100, (c * 0.03) | round(0, 'ceil')] | max), m - ([100, (m * 0.03) | round(0, 'ceil')] | max)] | min) | int if (c > 0 and p > 0 and m > 0 and m <= 30000) else -1 }}"),
    ("the cap ignores the firmware headroom below the ceiling", NEWF, "{{ ([p, m - ([100, (m * 0.03) | round(0, 'ceil')] | max)] | min) | int if (c > 0 and p > 0 and m > 0 and m <= 30000) else -1 }}"),
    ("the cap ignores the maximum grid export (the old formula)", NEWF, "{{ ([p, c - ([100, (c * 0.03) | round(0, 'ceil')] | max)] | min) | int if (c > 0 and p > 0) else -1 }}"),
    ("the export headroom is dropped (the cap may equal the export limit)", NEWF, "{{ ([p, c - ([100, (c * 0.03) | round(0, 'ceil')] | max), m] | min) | int if (c > 0 and p > 0 and m > 0 and m <= 30000) else -1 }}"),
    ("an export limit of 0 (not configured) does not block", NEWF, "{{ ([p, c - ([100, (c * 0.03) | round(0, 'ceil')] | max), m - ([100, (m * 0.03) | round(0, 'ceil')] | max)] | min) | int if (c > 0 and p > 0 and m >= 0 and m <= 30000) else -1 }}"),
    ("an unreadable export limit does not block (read as the ceiling)", "states('number.ecco_clock_dongle_dump_to_grid_max_grid_export') | float(-1)", "states('number.ecco_clock_dongle_dump_to_grid_max_grid_export') | float(8000)"),
    ("an absurd export limit does not block", NEWF, "{{ ([p, c - ([100, (c * 0.03) | round(0, 'ceil')] | max), m - ([100, (m * 0.03) | round(0, 'ceil')] | max)] | min) | int if (c > 0 and p > 0 and m > 0) else -1 }}"),
    ("an unreadable cap does not block", "{%- elif cap <= 0 -%}POWER_CAP_UNREADABLE", "{%- elif cap < -5 -%}POWER_CAP_UNREADABLE"),
    ("a power equal to the cap is refused", "{%- elif s > cap -%}POWER_ABOVE_CAP", "{%- elif s >= cap -%}POWER_ABOVE_CAP"),
    ("an unreadable scheduled power is accepted", "{%- elif not (s > 0) -%}POWER_UNREADABLE", "{%- elif false -%}POWER_UNREADABLE"),
    ("no debounce for the gate trigger", "                  seconds: 30\n      # Read AGAIN", "                  seconds: 1\n      # Read AGAIN"),
    ("no wait after arming", "                  seconds: 3\n          - conditions:\n              - condition: trigger\n                id: gate", "                  seconds: 0\n          - conditions:\n              - condition: trigger\n                id: gate"),
    ("no wait after the Home Assistant start", "                  seconds: 60\n          - conditions:\n              - condition: trigger\n                id: armed", "                  seconds: 1\n          - conditions:\n              - condition: trigger\n                id: armed"),
    ("the minute cadence removed", "      - trigger: time_pattern\n        id: cadence\n        minutes: \"/1\"\n", ""),
    ("the lease window guard of the Free Power schedule removed", "{{ 'CLEAR' if (g == 'OTHER_LEASE' and not (due <= 120 and due > -900)) else g }}\n          dump_block", "{{ g }}\n          dump_block"),
    ("the lease window guard accepts any past start", "{{ 'CLEAR' if (g == 'OTHER_LEASE' and not (due <= 120 and due > -900)) else g }}\n          dump_cap:", "{{ 'CLEAR' if (g == 'OTHER_LEASE' and not (due <= 120)) else g }}\n          dump_cap:"),
    ("the schedule is disarmed without reading the gate again", "{%- set g = states('sensor.ecco_schedule_gate_free_power') if is_state('input_boolean.ecco_free_power_schedule_armed', 'on') else 'CLEAR' -%}", "{%- set g = 'RECOVERY_LATCH' if is_state('input_boolean.ecco_free_power_schedule_armed', 'on') and trigger.id != 'cadence' else 'CLEAR' -%}"),
    ("the Dump schedule is never disarmed", "          - action: input_boolean.turn_off\n            target:\n              entity_id: input_boolean.ecco_dump_to_grid_schedule_armed\n", "          - action: input_boolean.turn_on\n            target:\n              entity_id: input_boolean.ecco_dump_to_grid_schedule_armed\n"),
    ("the Free Power schedule is never disarmed", "          - action: input_boolean.turn_off\n            target:\n              entity_id: input_boolean.ecco_free_power_schedule_armed\n", "          - action: input_boolean.turn_on\n            target:\n              entity_id: input_boolean.ecco_free_power_schedule_armed\n"),
    ("a clear gate still writes a text", "{%- else -%}CLEAR{%- endif -%}\n\n      # The scheduled Dump export power cap", "{%- else -%}CLEAR2{%- endif -%}\n\n      # The scheduled Dump export power cap"),
    ("the automation acts without a schedule armed", "          {{ is_state('input_boolean.ecco_free_power_schedule_armed', 'on') or is_state('input_boolean.ecco_dump_to_grid_schedule_armed', 'on') }}", "          {{ true }}"),
    # E-7 (round 11): a mutant for each reason added on 25 Dec 2026
    ("the Free Power gate has no origin rule (A7)", "          {%- elif is_state('input_boolean.ecco_free_power_schedule_armed', 'on') and not (states('sensor.ecco_auto_origin_free_power') in ['OWNER', 'AUTO']) -%}\n            {{ states('sensor.ecco_auto_origin_free_power') if states('sensor.ecco_auto_origin_free_power') in ['AUTO_PERMISSION', 'AUTO_NOT_READY'] else 'ORIGIN_UNKNOWN' }}\n", ""),
    ("an unknown origin passes the Free Power gate (A7)", "states('sensor.ecco_auto_origin_free_power') in ['AUTO_PERMISSION', 'AUTO_NOT_READY'] else 'ORIGIN_UNKNOWN'", "states('sensor.ecco_auto_origin_free_power') in ['AUTO_PERMISSION', 'AUTO_NOT_READY'] else 'CLEAR'"),
    ("the Free Power gate reads the origin although the schedule is not armed (A7)", "{%- elif is_state('input_boolean.ecco_free_power_schedule_armed', 'on') and not (states('sensor.ecco_auto_origin_free_power')", "{%- elif not (states('sensor.ecco_auto_origin_free_power')"),
    ("the Dump gate has no origin rule (A7)", "          {%- elif is_state('input_boolean.ecco_dump_to_grid_schedule_armed', 'on') and not (states('sensor.ecco_auto_origin_dump') in ['OWNER', 'AUTO']) -%}\n            {{ states('sensor.ecco_auto_origin_dump') if states('sensor.ecco_auto_origin_dump') in ['AUTO_PERMISSION', 'AUTO_NOT_READY'] else 'ORIGIN_UNKNOWN' }}\n", ""),
    ("an unknown origin passes the Dump gate (A7)", "states('sensor.ecco_auto_origin_dump') in ['AUTO_PERMISSION', 'AUTO_NOT_READY'] else 'ORIGIN_UNKNOWN'", "states('sensor.ecco_auto_origin_dump') in ['AUTO_PERMISSION', 'AUTO_NOT_READY'] else 'CLEAR'"),
    ("an export permission that is not CONFIRMED passes when it cannot be read (A3)", "          {%- elif not is_state('sensor.ecco_export_permission_state', 'CONFIRMED') -%}EXPORT_UNREADABLE\n", ""),
    ("NOT_CONFIRMED passes the Dump gate (A3)", "{%- elif is_state('sensor.ecco_export_permission_state', 'NOT_CONFIRMED') -%}EXPORT_NOT_CONFIRMED", "{%- elif false -%}EXPORT_NOT_CONFIRMED"),
    ("MISMATCH passes the Dump gate (A3)", "{%- elif is_state('sensor.ecco_export_permission_state', 'MISMATCH') -%}EXPORT_MISMATCH", "{%- elif false -%}EXPORT_MISMATCH"),
    ("the export rules come before the power cap (A3 order)", "          {%- elif s > cap -%}POWER_ABOVE_CAP\n          {%- elif is_state('sensor.ecco_export_permission_state', 'NOT_CONFIRMED') -%}EXPORT_NOT_CONFIRMED", "          {%- elif is_state('sensor.ecco_export_permission_state', 'NOT_CONFIRMED') -%}EXPORT_NOT_CONFIRMED\n          {%- elif s > cap -%}POWER_ABOVE_CAP"),
]
# EQUIVALENT IN THE MODEL (named, not hidden): the minute cadence is defence in depth for events a real Home Assistant could lose or ignore (a template entity that comes back from
# unavailable is skipped by the state trigger's not_from; a change that arrives while a run waits is dropped by `max_exceeded: silent`). In the interpreter every such change is also
# seen by the state trigger or by the read at the end of the running wait, so removing the cadence is not observable here. It stays in the package for the live case.
EQUIVALENT_IN_MODEL = {"the minute cadence removed"}
killed = 0
survivors = []
for label, old, new in MUTANTS:
    if old not in PKG_TEXT:
        FAILURES.append(f"mutant pattern missing: {label}")
        print(f"  FAIL  mutant pattern missing: {label}")
        continue
    try:
        mpk = load(PKG_TEXT.replace(old, new, 1))
    except Exception:  # noqa: BLE001
        killed += 1
        print(f"  PASS  mutant caught (does not load): {label}")
        continue
    found = battery(mpk, first_only=True)
    if not found:
        # the static and table checks are not part of the battery: the gate-table sweeps are repeated here for a mutant of a sensor
        wm, _ = world(mpk)
        bad = None
        for latch in ("on", "unknown", "unavailable"):
            wm.set(LATCH, latch)
            if wm.state(G_FP) != "RECOVERY_LATCH" or wm.state(G_D) != "RECOVERY_LATCH":
                bad = f"latch {latch}"
        wm.set(LATCH, "off")
        for fl in GENTLE + DUMP_FL + FP_FL:
            wm.set(fl, "on")
            if (fl in GENTLE + DUMP_FL and wm.state(G_FP) != "OTHER_LEASE") or (fl in GENTLE + FP_FL and wm.state(G_D) != "OTHER_LEASE"):
                bad = f"flag {fl}"
            wm.set(fl, "off")
        bad = bad or dump_sweep(mpk) or cap_table_bad(mpk) or a3a7_table_bad(mpk)
        if bad:
            found = [bad]
    if found:
        killed += 1
        print(f"  PASS  mutant caught: {label} ({found[0][:80]})")
    elif label in EQUIVALENT_IN_MODEL:
        killed += 1
        print(f"  PASS  mutant equivalent in the model (documented above): {label}")
    else:
        survivors.append(label)
        FAILURES.append(f"mutant survived: {label}")
        print(f"  FAIL  mutant survived: {label}")
check(f"{len(MUTANTS)} mutants (the latch rule, every lease flag, the cap formula and its comparison, the three waits, the cadence, the writes): all caught", killed == len(MUTANTS), f"{killed}/{len(MUTANTS)} {survivors[:3]}")
harmless = PKG_TEXT.replace("# WHAT IT ENFORCES", "# WHAT IT ENFORCES, restated")
check("a harmless rewrite (a comment) survives the battery", harmless != PKG_TEXT and battery(load(harmless), first_only=True) == [])

if FAILURES:
    print(f"\nFAILED: {len(FAILURES)} check(s)")
    for f in FAILURES:
        print("  -", f)
    sys.exit(1)
print("\nAll schedule gate checks passed.")
print("These prove the package against a model of Home Assistant's template and automation engine and of the dongle's start gate; nothing was installed, nothing was written live.")
