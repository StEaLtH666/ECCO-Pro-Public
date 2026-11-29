"""Offline suite for slice S-C1 of the shared control integration (owner requirement R-D11, 28 Nov 2026): the guarded Dump to Grid start is bound to the shared
Export start gate and to an INDEPENDENT confirmation that charging is not active.

  home-assistant/packages/ecco_dump_to_grid_guarded_start.yaml      the script the Energy Actions card's Export Start calls (an edit of the Stage 3 script)
  home-assistant/packages/ecco_start_gate.yaml                      the REAL gate (two template binary sensors), run by the template model of the time trust suite

The REAL gate and the REAL script run together on one virtual Home Assistant and one virtual clock (_start_gate_sim.py: the template model for the gate, the FPS1 interpreter for the script,
the repository's dongle model for the presses). Nothing here touches Home Assistant, the dongle or an inverter.

  [1] static     the package is one single-mode script; exactly the four services it always used and ONE press of the dongle's start button, only in the branch that has no refusal; it reads exactly the
                 ten listed entities (also the reads that are not written as states('...')) and names no time trust, control state, charge gate or status text entity (the pinned no-mention rules);
                 the three constants; the order of the refusal codes; ASCII, LF
  [2] gate       the FIRST check: a refusal for each of the 19 codes of the Export gate (the gate really reads off with that one code, the text names it), for a gate that is unreadable, off with no
                 code, or reads another text, and for a gate that does not exist; nothing armed, staged or pressed; no call reaches the dongle; ONE notification; the stable text (250 characters at most)
  [3] hold-off   60 s after a Home Assistant start (5, 30, 59, 59.6 s refuse; 60 and 61 s press), and every capture that is not KNOWN by R9's own rule (unknown, unavailable, empty, missing, the helper's
                 initial 1970, before 2001, in the future, written at another time than its value) refuses; the gate and the hold-off come before the script's own checks
  [4] own checks the checks the script always had (hold, effective reserve, staged Stop SOC) still refuse with their own codes and still press at the boundary, with the gate forced open
  [5] charge     owner requirement R-D11, with the gate FORCED OPEN so that a gate that is wrong cannot hide it: each of the three Free Power flags on or unreadable, the battery power charging beyond the
                 tolerance (the boundaries 100 W and 99.9 W), unreadable (unavailable, unknown, missing, empty, text, nan, inf, an implausible size), a unit that is not exactly W (review finding M1 of the
                 real-core lab: a display unit changed to kW turns 3 kW of charging into -3.0; kW with a charge or a discharge, no unit, w, mW, MW, W with a space, empty, Wh, not text; W still presses and
                 still refuses a charge beyond the tolerance), stale (the poll text 121 s, in the future, missing, text),
                 the contradictions (flags off and the battery charging, flags on and the battery idle) and the precedence between them; an unreadable Free Power STATUS is never permission (the script does not
                 read it), and the real gate ON with a charging battery still refuses
  [6] invariants every run: a refusal presses nothing and makes no call but the last-result text and ONE notification; a press is the dismissal and the one press and nothing else
  [7] mutation   in-memory mutants of the script (a dropped or flipped check, a moved bound, a fail-open on an unreadable reading, the gate no longer first, the hold-off rounded, the unit rule dropped or
                 loosened: kW, a missing unit, no case, a space, any unit that ends in W, the unit checked only for a charge) are each killed by the cases
  [8] documents  the manifest block, the README section, the CHANGELOG bullet and the chain entry say the same

Writes nothing; no Home Assistant, no network, no hardware. It proves the package against a model of the gate and the dongle; it proves nothing about a live Home Assistant, the dongle or the
inverter, and it cannot bind the dongle's own Start button entity.
"""

from __future__ import annotations

import math
import re
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.append(str(ROOT / "registry" / "tests"))          # appended, not inserted: nothing of this directory can shadow a module imported above
import _start_gate_sim as G  # noqa: E402
import _esg1_scope as _esg1  # noqa: E402

PKGS = ROOT / "home-assistant" / "packages"
GATE_TEXT = (PKGS / "ecco_start_gate.yaml").read_text(encoding="utf-8")
GUARD_TEXT = (PKGS / "ecco_dump_to_grid_guarded_start.yaml").read_text(encoding="utf-8")
GUARD_BYTES = (PKGS / "ecco_dump_to_grid_guarded_start.yaml").read_bytes()

FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


# ----------------------------------------------------------------------------------------------------------------------------------
# names, written out here (not taken from the fixture): the second, independent statement of what the script reads and presses
# ----------------------------------------------------------------------------------------------------------------------------------
SCRIPT = "ecco_dump_to_grid_start_guarded"
START_BTN = "button.ecco_clock_dongle_start_dump_to_grid_now"
PLAN_LAST = "input_text.ecco_plan_last_result"
NOTE_ID = "ecco_dump_to_grid_plan_blocked"
GATE = "binary_sensor.ecco_export_start_allowed"
HA_START = "input_datetime.ecco_dump_to_grid_ha_start"
BAT = "sensor.ecco_clock_dongle_ecco_battery_output_power"
POLL = "sensor.ecco_clock_dongle_last_telemetry_update"
FP_FLAGS = ("binary_sensor.ecco_clock_dongle_free_power_active", "binary_sensor.ecco_clock_dongle_free_power_operation_in_progress",
            "binary_sensor.ecco_clock_dongle_free_power_snapshot_valid")
STATUS = "sensor.ecco_clock_dongle_free_power_status"
# the one comparison that makes the battery power count as watts (written out here, the second independent statement of it): the sensor's own unit_of_measurement attribute equals W exactly
BAT_UNIT_RULE = "state_attr('sensor.ecco_clock_dongle_ecco_battery_output_power', 'unit_of_measurement') == 'W'"
READS ={GATE, HA_START, BAT, POLL, "sensor.ecco_plan_export_hold", "sensor.ecco_plan_effective_reserve", "number.ecco_clock_dongle_dump_to_grid_stop_soc", *FP_FLAGS}
TARGETS = {START_BTN, PLAN_LAST}
ENTITY_RE = re.compile(r"(?<![A-Za-z0-9_.])(?:sensor|binary_sensor|input_text|input_number|input_boolean|input_datetime|number|script|button|switch|select|automation|notify)\.[a-z0-9_]+")
# words no part of this package may contain (a comment counts): the pinned reader lists of the time trust package and of the gates, the display read model that nothing may read, the status text
FORBIDDEN = ("ecco_charge_start_allowed", "control_state", "ecco_control_owner", "ecco_time_trust", "ecco_intel" "_", "free_power_status", "ecco_export_proposal", "ecco_export_retarget",
             "export_coordinator", "ecco_" "fallback")      # ("ecco_intel" "_" and "ecco_" "fallback" are written split: a CI scan of home-assistant/ for those whole tokens must not find them here)
CODES_IN_ORDER = ["GATE_BLOCKED", "HA_START_UNKNOWN", "HA_START_HOLDOFF", "OVERRIDE_ACTIVE", "OVERRIDE_UNREADABLE", "RESERVE_INVALID", "RESERVE_UNKNOWN", "STOP_SOC_UNREADABLE",
                  "STOP_SOC_BELOW_RESERVE", "CHARGE_NOT_CONFIRMED_OFF"]


class Problems(list):
    def add(self, text: str) -> None:
        self.append(text)


# ==================================================================================================================================
print("[1] static")
# ==================================================================================================================================
def static_problems(text: str, raw: bytes | None = None) -> list[str]:
    bad: list[str] = []
    try:
        d = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        return [f"does not load: {str(exc)[:80]}"]
    if not isinstance(d, dict) or set(d) != {"script"} or set(d["script"]) != {SCRIPT}:
        return ["the package is not exactly the one script"]
    s = d["script"][SCRIPT]
    if s.get("mode") != "single":
        bad.append("the script is not mode single")
    seq = s.get("sequence") or []
    if len(seq) != 2 or "variables" not in seq[0] or "choose" not in seq[1]:
        return bad + ["the script is not one variables step and one choose step"]
    variables = seq[0]["variables"]
    if list(variables)[-1] != "refusal":
        bad.append("the refusal is not the last variable")
    choose = seq[1]["choose"]
    default = seq[1].get("default")
    if len(choose) != 1 or not default:
        return bad + ["the choose step is not one refusal branch and a default"]

    def acts(seqn):
        out = []
        for a in seqn or []:
            if isinstance(a, dict) and "action" in a:
                out.append(a)
        return out
    refusal_acts, default_acts = acts(choose[0].get("sequence")), acts(default)
    if sorted(a["action"] for a in refusal_acts) != ["input_text.set_value", "persistent_notification.create"]:
        bad.append(f"the refusal branch calls {[a['action'] for a in refusal_acts]}")
    if sorted(a["action"] for a in default_acts) != ["button.press", "persistent_notification.dismiss"]:
        bad.append(f"the default branch calls {[a['action'] for a in default_acts]}")
    presses = [a for a in default_acts if a["action"] == "button.press"]
    if len(presses) != 1 or presses[0]["target"]["entity_id"] != START_BTN:
        bad.append("the script does not press exactly the dongle's start button once, in the branch without a refusal")
    if any(a["target"]["entity_id"] != PLAN_LAST for a in refusal_acts if a["action"] == "input_text.set_value"):
        bad.append("the script writes another helper")
    ids = {a["data"].get("notification_id") if a["action"] == "persistent_notification.create" else a["data"].get("notification_id") for a in refusal_acts + default_acts
           if a["action"].startswith("persistent_notification")}
    if ids != {NOTE_ID}:
        bad.append(f"notification ids {sorted(map(str, ids))}")
    code_lines = "\n".join(ln for ln in text.split("\n") if not ln.lstrip().startswith("#"))
    services = {"button.press", "input_text.set_value"}                 # service names, not entities (the pattern also reads them)
    in_code = set(ENTITY_RE.findall(code_lines)) - services
    in_all = set(ENTITY_RE.findall(text)) - services
    if in_code != READS | TARGETS:
        bad.append(f"entities in the code differ from the listed reads and targets: {sorted(in_code ^ (READS | TARGETS))}")
    if not in_all <= READS | TARGETS:
        bad.append(f"entities named anywhere (comments too) beyond the listed ones: {sorted(in_all - (READS | TARGETS))}")
    # the reads that are not written as states('...') are the same entities: the gate attributes, the helper's state object
    if "state_attr('binary_sensor.ecco_export_start_allowed', 'blocked_by')" not in text or "states.input_datetime.ecco_dump_to_grid_ha_start" not in text:
        bad.append("the gate's blocked_by or the helper's state object is not read the pinned way")
    # the unit of the battery power is the same entity, read as an attribute (not by states('...')): the value counts only while that attribute equals W exactly (review finding M1 of the real-core lab)
    if text.count(BAT_UNIT_RULE) != 1:
        bad.append("the battery power's unit is not compared with W exactly, on the raw unit_of_measurement attribute, in one place")
    for word in FORBIDDEN:
        if word in text:
            bad.append(f"the package names {word!r} (a pinned no-mention rule)")
    for name, value in (("holdoff_s", 60), ("poll_max_age_s", 120), ("charge_tolerance_w", 100)):
        if variables.get(name) != "{{ %d }}" % value:
            bad.append(f"constant {name} is {variables.get(name)!r}, expected {value}")
    ref = variables.get("refusal", "")
    at = [ref.find(c + "|") for c in CODES_IN_ORDER]
    if -1 in at or at != sorted(at):
        bad.append(f"refusal order {at}")
    if "('REFUSED ' ~ refusal.split('|')[0] ~ ' - ' ~ refusal.split('|')[1])[:250]" not in text:
        bad.append("the stable result text format is not the one the file always used")
    if raw is not None:
        if b"\r" in raw or b"\t" in raw or any(c > 127 for c in raw):
            bad.append("not ASCII, LF, no tab")
    return bad


sp = static_problems(GUARD_TEXT, GUARD_BYTES)
check("the package is one single-mode script; four services, ONE press of the start button (no refusal in its branch); the exact reads and targets; no pinned no-mention word; the constants; the order of the codes; "
      "ASCII, LF", sp == [], str(sp))
check("the script reads neither the Free Power status text nor any entity beyond the ten listed (the gate, the captured start, the three flags, the battery power, the poll text, the hold, the reserve and the "
      "staged Stop SOC)", len(READS) == 10 and "free_power_status" not in GUARD_TEXT and STATUS not in GUARD_TEXT)


# ==================================================================================================================================
# the world and the cases
# ==================================================================================================================================
FACT_ENT = {"tl": G.TL, "ts": G.TS, "tel": G.TEL, "cfg": G.CFG, "fp_active": G.FP_ACTIVE, "fp_op": G.FP_OP, "fp_snap": G.FP_SNAP, "dg_active": G.DG_ACTIVE, "dg_op": G.DG_OP,
            "dg_snap": G.DG_SNAP, "manual": G.MANUAL, "hold": G.HOLD, "eff": G.EFF, "stop": G.STOP, "rev": G.REV, "bat": BAT, "status": STATUS}
HEALTHY = {"tl": "on", "ts": "on", "tel": "on", "cfg": "on", "fp_active": "off", "fp_op": "off", "fp_snap": "off", "dg_active": "off", "dg_op": "off", "dg_snap": "off", "manual": "off",
           "hold": "clear", "eff": "40", "stop": "40.0", "rev": "12.0", "bat": "0.0", "status": "RESTORED OK - original inverter settings verified"}
for _k, _e in {"fp_active": FP_FLAGS[0], "fp_op": FP_FLAGS[1], "fp_snap": FP_FLAGS[2]}.items():
    assert FACT_ENT[_k] == _e, "the fixture and this suite name the same flag"
# The battery power is posted WITH the unit Home Assistant keeps beside it (the house's sensor reads W: firmware unit W, device class power). A case that names "bat_unit" posts another text
# (kW, w, mW, "W " ...), or None for a sensor that carries no unit_of_measurement attribute at all; every other case posts W.
HEALTHY_BAT_UNIT = "W"


def gate_text_without_export() -> str:
    d = yaml.safe_load(GATE_TEXT)
    sensors = d["template"][0]["binary_sensor"]
    d["template"][0]["binary_sensor"] = [x for x in sensors if x["name"] != "ECCO Export Start Allowed"]
    assert len(d["template"][0]["binary_sensor"]) == 1
    return yaml.safe_dump(d, sort_keys=False, width=10 ** 6)


def set_capture(gw, spec) -> None:
    """The captured Home Assistant start (R9's helper). int: captured that many seconds ago and written then; ("restored", s): the value of a start s seconds ago, written now (restored at this boot);
    ("drift", s, d): written d seconds after its value; ("future", s): a value s seconds ahead; a str: that state text, written now; None: the helper does not exist."""
    w = gw.w
    now = w.t + w.clock_offset

    def at(value_epoch, stamp=None):
        gw.put(HA_START, gw.tw.local_text(value_epoch))
        stamp = value_epoch if stamp is None else stamp
        w.updated_at[HA_START] = stamp
        w.changed_at[HA_START] = stamp

    if spec is None:
        gw.put(HA_START, None)
    elif isinstance(spec, (int, float)):
        at(math.floor(now) - spec)
    elif isinstance(spec, str):
        gw.put(HA_START, spec)
        w.updated_at[HA_START] = now
    elif spec[0] == "restored":
        at(math.floor(now) - spec[1], now)
    elif spec[0] == "drift":
        v = math.floor(now) - spec[1]
        at(v, v + spec[2])
    elif spec[0] == "future":
        at(math.floor(now) + spec[1], now)
    elif spec[0] == "future_written":                         # the clock stepped back: the value is ahead of now and was written at its own time
        at(math.floor(now) + spec[1])
    elif spec[0] == "written_at":                             # a start at that local time, written at that time (a host whose clock was never set)
        at(datetime.strptime(spec[1], "%Y-%m-%d %H:%M:%S").replace(tzinfo=ZoneInfo(G.ZONE)).timestamp())
    else:
        raise ValueError(spec)


def execute(gw, seconds: float) -> dict:
    """Run the script once on a world as it stands (the last result and the notifications cleared first) and report what happened."""
    w = gw.w
    w.notifications.clear()
    gw.put(G.LAST, "")
    gw.d.button_log.clear()
    n0 = len(w.service_log)
    gate_before = (gw.state(G.EXPORT_GATE), gw.attr(G.EXPORT_GATE, "blocked_by"))
    warn0, err0 = len(w.warnings), len(gw.tw.errors)
    gw.script(SCRIPT, {}, seconds)
    return {"presses": [t for t, e in gw.d.button_log if e == START_BTN], "other_presses": [e for _t, e in gw.d.button_log if e != START_BTN],
            "last": gw.state(G.LAST), "notes": {k: dict(v) for k, v in w.notifications.items()}, "calls": [s for s, _e, _d in gw.services(n0)],
            "gate": gate_before, "script": gw.state("script." + SCRIPT), "warnings": w.warnings[warn0:], "errors": gw.tw.errors[err0:]}


class Runner:
    """One virtual Home Assistant with the real gate and the script under test; each case puts the facts it names (every other fact healthy), runs the script once and reports what happened."""

    def __init__(self, guard_text: str, gate_text: str = GATE_TEXT):
        self.gw = G.GateWorld(gate_text, None, poll=False, start_ha=False, extra=(guard_text,))
        self.cur: dict = {}
        self.gate_override = None
        self.runs = 0

    def run(self, spec: dict) -> dict:
        gw = self.gw
        w = gw.w
        now = w.t + w.clock_offset
        if now != math.floor(now):
            gw.advance(math.ceil(now) - now)                 # a whole second: the boundary cases read exact ages
        if spec.get("frac"):
            gw.advance(spec["frac"])
        full = {**HEALTHY, **{k: v for k, v in spec.items() if k in FACT_ENT}}
        for key, eid in FACT_ENT.items():
            want = full.get(key)
            if key == "bat":
                want = (want, spec["bat_unit"] if "bat_unit" in spec else HEALTHY_BAT_UNIT)      # the reading and the unit it is posted with
            if self.cur.get(key, "<unset>") != want:
                if key == "bat":
                    gw.put(eid, want[0], {"unit_of_measurement": want[1]} if want[1] is not None else None)     # None: a state with no unit attribute (the model's marker attribute only)
                else:
                    gw.put(eid, want)
                self.cur[key] = want
        want_gate = spec.get("gate")
        if want_gate != self.gate_override:
            gw.tw.override(G.EXPORT_GATE, want_gate)
            self.gate_override = want_gate
        poll = spec.get("poll", 0)
        gw.put(G.POLL, poll if (isinstance(poll, str) or poll is None) else gw.poll_text(poll))
        set_capture(gw, spec.get("cap", 600))
        self.runs += 1
        return execute(gw, 3.0)


PRESS = ("press",)


def judge(res: dict, spec: dict, exp: tuple, label: str, pb: Problems) -> None:
    if res["warnings"] or res["errors"]:
        pb.add(f"{label}: the model raised {str((res['warnings'] + res['errors'])[:1])[:90]}")
    if res["other_presses"]:
        pb.add(f"{label}: a button other than the start button was pressed: {res['other_presses']}")
    if res["script"] != "off":
        pb.add(f"{label}: the script is {res['script']} afterwards")
    if "expect_gate" in spec:
        want = spec["expect_gate"]
        if res["gate"] != ("off", want):
            pb.add(f"{label}: the real gate reads {res['gate']}, expected off {want}")
    if exp == PRESS:
        if len(res["presses"]) != 1:
            pb.add(f"{label}: expected ONE press of the start button, got {len(res['presses'])} (result {res['last'][:70]!r})")
        if res["calls"] != ["persistent_notification.dismiss", "button.press"]:
            pb.add(f"{label}: a press makes exactly the dismissal and the press, not {res['calls']}")
        if res["last"] != "" or res["notes"]:
            pb.add(f"{label}: a press left a result {res['last'][:50]!r} or a notification {sorted(res['notes'])}")
        return
    code, frag = exp[0], exp[1]
    if res["presses"]:
        pb.add(f"{label}: PRESSED the start button although it must refuse {code}")
    if sorted(res["calls"]) != ["input_text.set_value", "persistent_notification.create"]:
        pb.add(f"{label}: a refusal makes exactly the result text and one notification, not {res['calls']}")
    text = res["last"]
    note = res["notes"].get(NOTE_ID, {}).get("message", "")
    if not text.startswith(f"REFUSED {code} - ") or len(text) > 250:
        pb.add(f"{label}: the result text is {text[:90]!r}, expected REFUSED {code} - (250 characters at most)")
    if f"(reason {code})" not in note or len(res["notes"]) != 1:
        pb.add(f"{label}: the notification {note[-50:]!r} {sorted(res['notes'])}")
    if frag and frag not in text:
        pb.add(f"{label}: the text does not say {frag!r}: {text[:140]!r}")


def battery(guard_text: str, cases: list, first_only: bool = False, gate_text: str = GATE_TEXT) -> list[str]:
    """Every case on the given script text: the list of problems (empty = all held)."""
    pb = Problems()
    try:
        r = Runner(guard_text, gate_text)
        for label, spec, exp, _core, _group in cases:
            try:
                judge(r.run(spec), spec, exp, label, pb)
            except Exception as exc:  # noqa: BLE001 - a script the model cannot run is a failed proof (the interpreter is fail-loud)
                pb.add(f"{label}: raised {type(exc).__name__}: {str(exc)[:90]}")
            if first_only and pb:
                break
    except Exception as exc:  # noqa: BLE001
        pb.add(f"the world could not be built: {type(exc).__name__}: {str(exc)[:90]}")
    return list(pb)


CASES: list = []     # (label, spec, expected, core, group): the core cases also run for every mutant
GROUP = ["gate"]


def case(label: str, spec: dict, exp: tuple, core: bool = False) -> None:
    CASES.append((label, spec, exp, core, GROUP[0]))


# ---- the gate: every code of the Export gate, with the real gate -------------------------------------------------------------------
GATE_FACTS = {
    "TIME_LEASES": {"tl": "off"}, "TIME_SCHEDULES": {"ts": "off"}, "TELEMETRY_OFFLINE": {"tel": "off"}, "CONFIGURATION_OFFLINE": {"cfg": "off"}, "TELEMETRY_STALE": {"poll": 301},
    "FREE_POWER_ACTIVE": {"fp_active": "on"}, "FREE_POWER_OPERATION": {"fp_op": "on"}, "FREE_POWER_SNAPSHOT": {"fp_snap": "on"},
    "DUMP_ACTIVE": {"dg_active": "on"}, "DUMP_OPERATION": {"dg_op": "on"}, "DUMP_SNAPSHOT": {"dg_snap": "on"}, "MANUAL_WRITE": {"manual": "on"},
    "OVERRIDE_ACTIVE": {"hold": "held"}, "OVERRIDE_UNREADABLE": {"hold": "unknown"}, "RESERVE_INVALID": {"eff": "nan"}, "RESERVE_UNKNOWN": {"eff": "unknown"},
    "STOP_SOC_UNREADABLE": {"stop": "unknown"}, "STOP_SOC_BELOW_RESERVE": {"stop": "30"}, "REVISION_UNREADABLE": {"rev": "unknown"},
}
CORE_GATE = {"TIME_LEASES", "OVERRIDE_ACTIVE", "STOP_SOC_BELOW_RESERVE"}
case("healthy: ONE press, the dismissal and the press and nothing else", {}, PRESS, True)
for _code, _f in GATE_FACTS.items():
    case(f"gate code {_code}", {**_f, "expect_gate": [_code]}, ("GATE_BLOCKED", f"(blocked by: {_code})"), _code in CORE_GATE)
case("two gate codes are both named", {"hold": "held", "eff": "80", "expect_gate": ["OVERRIDE_ACTIVE", "STOP_SOC_BELOW_RESERVE"]},
     ("GATE_BLOCKED", "(blocked by: OVERRIDE_ACTIVE, STOP_SOC_BELOW_RESERVE)"), True)
case("the gate reads unavailable", {"gate": "unavailable"}, ("GATE_BLOCKED", "reads unavailable (blocked by: unreadable)"), True)
case("the gate reads unknown", {"gate": "unknown"}, ("GATE_BLOCKED", "reads unknown (blocked by: unreadable)"))
case("the gate reads empty", {"gate": ""}, ("GATE_BLOCKED", "(blocked by: unreadable)"))
case("the gate is off and lists no code", {"gate": "off"}, ("GATE_BLOCKED", "reads off (blocked by: no code listed)"), True)
case("the gate reads ON (only exactly on opens it)", {"gate": "ON"}, ("GATE_BLOCKED", "reads ON"), True)
case("the gate reads true", {"gate": "true"}, ("GATE_BLOCKED", "reads true"))
case("the gate is open (forced) and everything else healthy: pressed", {"gate": "on"}, PRESS, True)
case("a gate that is off beats a hold-off that applies", {"gate": "off", "cap": 5}, ("GATE_BLOCKED", "reads off"), True)
case("a gate that is off beats a capture that is not known", {"gate": "off", "cap": "unknown"}, ("GATE_BLOCKED", "reads off"), True)
case("a gate that is off beats every own check and the charge check", {"gate": "off", "hold": "held", "fp_active": "on", "bat": "-3000"}, ("GATE_BLOCKED", "reads off"), True)
case("the export gate off while the charge gate would be on: refused (the script reads the Export gate)", {"hold": "held", "expect_gate": ["OVERRIDE_ACTIVE"]},
     ("GATE_BLOCKED", "(blocked by: OVERRIDE_ACTIVE)"), True)

# ---- the hold-off after a Home Assistant start ----------------------------------------------------------------------------------
GROUP[0] = "hold-off"
for _age in (0, 5, 30, 59):
    case(f"hold-off: the start was captured {_age} s ago", {"cap": _age}, ("HA_START_HOLDOFF", f"started {_age} s ago"), _age in (5, 59))
case("hold-off: 59.6 s (not rounded up to 60)", {"cap": 59, "frac": 0.6}, ("HA_START_HOLDOFF", "started 59 s ago"), True)
case("hold-off ends at 60 s exactly: pressed", {"cap": 60}, PRESS, True)
case("hold-off: 61 s: pressed", {"cap": 61}, PRESS, True)
case("hold-off: a start captured long ago: pressed", {"cap": 86400 * 3}, PRESS)
for _label, _cap in (("unknown", "unknown"), ("unavailable", "unavailable"), ("empty", ""), ("missing", None), ("the helper's initial 1970 value", "1970-01-02 00:00:00"),
                     ("before 2001", "1999-12-31 23:59:59"), ("not a time", "soon"), ("restored at this boot (written now, a start 10 minutes old)", ("restored", 600)),
                     ("written 11 s after its value", ("drift", 600, 11)), ("written 11 s before its value", ("drift", 600, -11)), ("a value in the future", ("future", 30))):
    case(f"capture not known ({_label}): refused", {"cap": _cap}, ("HA_START_UNKNOWN", "not known"), _label in ("unknown", "missing", "the helper's initial 1970 value", "restored at this boot (written now, a start 10 minutes old)",
                                                                                                                    "a value in the future"))
case("capture not known (a start in 1999, written at its own time: a host whose clock was never set)", {"cap": ("written_at", "1999-12-31 23:59:59")}, ("HA_START_UNKNOWN", "not known"), True)
case("capture not known (a start 30 s ahead, written at its own time: the clock stepped back)", {"cap": ("future_written", 30)}, ("HA_START_UNKNOWN", "not known"))
case("capture written 10 s after its value is still known: pressed", {"cap": ("drift", 600, 10)}, PRESS, True)
case("a hold-off applies before the script's own checks", {"gate": "on", "cap": 5, "hold": "held"}, ("HA_START_HOLDOFF", "started 5 s ago"), True)
case("a capture that is not known applies before the script's own checks", {"gate": "on", "cap": "unknown", "hold": "held"}, ("HA_START_UNKNOWN", "not known"))

# ---- the script's own checks, kept, with the gate forced open -----------------------------------------------------------------------
GROUP[0] = "own"
case("own check: a Hold battery, Skip tonight or Prepare for power cut is active", {"gate": "on", "hold": "held"}, ("OVERRIDE_ACTIVE", "Hold battery"), True)
case("own check: the override records cannot be read", {"gate": "on", "hold": "unknown"}, ("OVERRIDE_UNREADABLE", "cannot be read"), True)
case("own check: the effective reserve is not a number from 0 to 100", {"gate": "on", "eff": "nan"}, ("RESERVE_INVALID", "not a number from 0 to 100"))
case("own check: the effective reserve cannot be read", {"gate": "on", "eff": "unknown"}, ("RESERVE_UNKNOWN", "cannot be read"), True)
case("own check: the staged Stop SOC cannot be read", {"gate": "on", "stop": "unavailable"}, ("STOP_SOC_UNREADABLE", "staged Stop SOC cannot be read"))
case("own check: the staged Stop SOC is below the effective reserve", {"gate": "on", "stop": "30"}, ("STOP_SOC_BELOW_RESERVE", "(30 %) is below the effective reserve (40 %)"), True)
case("own check: a staged Stop SOC equal to the reserve presses", {"gate": "on", "stop": "40"}, PRESS, True)
case("own checks come before the charge check", {"gate": "on", "hold": "held", "fp_active": "on", "bat": "-3000"}, ("OVERRIDE_ACTIVE", "Hold battery"), True)

# ---- the independent confirmation that charging is not active (owner requirement R-D11): the gate is FORCED OPEN in each case -------------
GROUP[0] = "charge"
for _i, _flag in enumerate(("fp_active", "fp_op", "fp_snap")):
    case(f"charge flag {_flag} reads on", {"gate": "on", _flag: "on"}, ("CHARGE_NOT_CONFIRMED_OFF", "FLAG_ON: a Free Power flag reads on"), True)
    for _v in ("unavailable", "unknown", None, "", "ON", "true"):
        case(f"charge flag {_flag} is not readable ({_v!r})", {"gate": "on", _flag: _v}, ("CHARGE_NOT_CONFIRMED_OFF", "FLAG_UNREADABLE: a Free Power flag cannot be read"),
             _v in ("unavailable", None) and _flag in ("fp_op", "fp_snap") or (_v == "unavailable" and _flag == "fp_active"))
case("a flag that cannot be read beats a flag that reads on", {"gate": "on", "fp_active": "unavailable", "fp_op": "on"}, ("CHARGE_NOT_CONFIRMED_OFF", "FLAG_UNREADABLE"))
case("flags on, the battery idle (the flags contradict the measurement): refused", {"gate": "on", "fp_active": "on", "bat": "0.0"}, ("CHARGE_NOT_CONFIRMED_OFF", "FLAG_ON"), True)
case("an unreadable Free Power status text with a lease flag on: refused", {"gate": "on", "status": "unavailable", "fp_active": "on"}, ("CHARGE_NOT_CONFIRMED_OFF", "FLAG_ON"), True)
case("an unreadable Free Power status text with the battery charging: refused", {"gate": "on", "status": "unavailable", "bat": "-3000"}, ("CHARGE_NOT_CONFIRMED_OFF", "POWER_CHARGING"), True)
case("an unreadable Free Power status text with every reading fine: the status is not read, pressed", {"gate": "on", "status": "unavailable"}, PRESS, True)
case("a missing Free Power status text with every reading fine: pressed", {"gate": "on", "status": None}, PRESS)
for _w, _core in (("-101", True), ("-100.5", False), ("-2000", True), ("-3000.0", False), ("-99999", False)):
    case(f"battery power {_w} W is charging beyond the tolerance", {"gate": "on", "bat": _w}, ("CHARGE_NOT_CONFIRMED_OFF", f"POWER_CHARGING: the measured battery power is {int(round(float(_w)))} W"), _core)
for _w, _core in (("-100", True), ("-100.0", False), ("-99.9", True), ("0", True), ("50", False), ("8000", True), ("99999", False)):
    case(f"battery power {_w} W is not charging beyond the tolerance: pressed", {"gate": "on", "bat": _w}, PRESS, _core)
for _w, _core in (("unavailable", True), ("unknown", True), (None, True), ("", False), ("abc", True), ("nan", True), ("inf", True), ("-inf", True), ("100000", True), ("-100000", False), ("1e9", False)):
    case(f"battery power {_w!r} is not a plausible number", {"gate": "on", "bat": _w}, ("CHARGE_NOT_CONFIRMED_OFF", "POWER_UNREADABLE: the measured battery power cannot be read"), _core)
for _p, _core in ((121, True), (600, False), (3600, False), (-121, True), (-3600, False)):
    case(f"the poll is {_p} s from the clock: stale", {"gate": "on", "poll": _p}, ("CHARGE_NOT_CONFIRMED_OFF", "POWER_STALE: the dongle's last poll is not shown to be recent"), _core)
for _p, _core in ((None, True), ("unavailable", False), ("Waiting for NTP", False), ("garbage", False), ("2026-11-26T12:00:00", False)):
    case(f"the poll text is {_p!r}: stale", {"gate": "on", "poll": _p}, ("CHARGE_NOT_CONFIRMED_OFF", "POWER_STALE"), _core)
case("the poll is 120 s old: pressed", {"gate": "on", "poll": 120}, PRESS, True)
case("the poll is 119 s old: pressed", {"gate": "on", "poll": 119}, PRESS)
case("the poll is 120 s in the future: pressed", {"gate": "on", "poll": -120}, PRESS)
case("a poll that is 121 s old and a gate that allows it (the gate's own limit is 300 s): refused by the independent reading", {"poll": 121, "expect_gate_on": True},
     ("CHARGE_NOT_CONFIRMED_OFF", "POWER_STALE"), True)
case("the real gate is ON, the flags read off, the battery charges 3 kW: refused (the gate does not read the battery power)", {"bat": "-3000", "expect_gate_on": True},
     ("CHARGE_NOT_CONFIRMED_OFF", "POWER_CHARGING: the measured battery power is -3000 W"), True)
case("flags off and the battery discharging 3 kW with the real gate on: pressed", {"bat": "3000", "expect_gate_on": True}, PRESS)
case("unreadable battery power beats a stale poll", {"gate": "on", "bat": "abc", "poll": 500}, ("CHARGE_NOT_CONFIRMED_OFF", "POWER_UNREADABLE"))
case("a stale poll beats a charging battery (the charging value cannot be relied on either)", {"gate": "on", "bat": "-3000", "poll": 500}, ("CHARGE_NOT_CONFIRMED_OFF", "POWER_STALE"), True)
case("a flag that reads on beats an unreadable battery power", {"gate": "on", "fp_op": "on", "bat": "abc"}, ("CHARGE_NOT_CONFIRMED_OFF", "FLAG_ON"))
case("both readings bad: the flags are named first", {"gate": "on", "fp_snap": "on", "bat": "-3000"}, ("CHARGE_NOT_CONFIRMED_OFF", "FLAG_ON"))

# ---- the UNIT of the battery power (finding M1 of the independent review of the real-core lab, 29 Nov 2026): the reading counts only while the sensor's own unit_of_measurement reads exactly W ------------
# An administrator can change the display unit of a power sensor to kW in the entity settings; states() then returns kW, so a 3 kW charge reads -3.0, passes the 100 W test and would press. The gate is FORCED OPEN
# in each case (and the real gate is on in two of them), the Free Power flags read off and the poll is fresh: the unit is the ONLY thing that is wrong. The house's sensor reads W, so this changes nothing there.
UNIT_NOT_W = "POWER_UNREADABLE: the measured battery power cannot be read as watts"
for _label, _w, _unit, _frag, _core in (
        ("unit kW, a charge of 3 kW that would pass the 100 W test as a bare -3.0", "-3.0", "kW", "(its unit reads kW, not W; it reads -3.0)", True),
        ("unit kW, a discharge of 3 kW", "3.0", "kW", "(its unit reads kW, not W; it reads 3.0)", True),
        ("unit kW, an idle battery", "0.0", "kW", "(its unit reads kW, not W; it reads 0.0)", False),
        ("unit kW, a charge that would also be charging in W (-3000)", "-3000", "kW", "(its unit reads kW, not W; it reads -3000)", False),
        ("the unit is missing (no unit_of_measurement attribute), an idle battery", "0.0", None, "(its unit is missing, not W; it reads 0.0)", True),
        ("the unit is missing, a charge of -3.0", "-3.0", None, "(its unit is missing, not W; it reads -3.0)", True),
        ("the unit is missing, a discharge of 3000", "3000", None, "(its unit is missing, not W; it reads 3000)", False),
        ("unit lower-case w, an idle battery", "0.0", "w", "(its unit reads w, not W; it reads 0.0)", True),
        ("unit lower-case w, a charge of -3.0", "-3.0", "w", "(its unit reads w, not W; it reads -3.0)", False),
        ("unit mW", "0.0", "mW", "(its unit reads mW, not W; it reads 0.0)", True),
        ("unit MW", "-3.0", "MW", "(its unit reads MW, not W; it reads -3.0)", False),
        ("unit W with a trailing space", "0.0", "W ", "(its unit reads W , not W; it reads 0.0)", True),
        ("unit W with a leading space", "0.0", " W", "(its unit reads  W, not W; it reads 0.0)", True),
        ("unit W with a trailing space, a charge of -3000", "-3000", "W ", "(its unit reads W , not W; it reads -3000)", False),
        ("an empty unit", "0.0", "", "(its unit reads (empty), not W; it reads 0.0)", False),
        ("unit Wh (an energy unit)", "0.0", "Wh", "(its unit reads Wh, not W; it reads 0.0)", False),
        ("a unit that is not text (the number 1000)", "0.0", 1000, "(its unit is not text, not W; it reads 0.0)", False)):
    case(f"{_label}: refused", {"gate": "on", "bat": _w, "bat_unit": _unit}, ("CHARGE_NOT_CONFIRMED_OFF", f"{UNIT_NOT_W} {_frag}"), _core)
case("unit W (posted with it, as the house's sensor), an idle battery: pressed", {"gate": "on", "bat": "0.0", "bat_unit": "W"}, PRESS, True)
case("unit W, a discharge of 3000 W: pressed", {"gate": "on", "bat": "3000", "bat_unit": "W"}, PRESS, True)
case("unit W, a charge of 100 W (the tolerance boundary): pressed", {"gate": "on", "bat": "-100", "bat_unit": "W"}, PRESS, True)
case("unit W, charging beyond the tolerance (-3000): still POWER_CHARGING", {"gate": "on", "bat": "-3000", "bat_unit": "W"},
     ("CHARGE_NOT_CONFIRMED_OFF", "POWER_CHARGING: the measured battery power is -3000 W"), True)
case("unit W, charging by 101 W: still POWER_CHARGING", {"gate": "on", "bat": "-101", "bat_unit": "W"}, ("CHARGE_NOT_CONFIRMED_OFF", "POWER_CHARGING: the measured battery power is -101 W"))
case("unit W and a battery power that is not a number: the old text, no unit in it", {"gate": "on", "bat": "abc", "bat_unit": "W"},
     ("CHARGE_NOT_CONFIRMED_OFF", "POWER_UNREADABLE: the measured battery power cannot be read (it reads abc), so it is not known"), True)
case("a battery power that is not a number beats a wrong unit (the value is judged first)", {"gate": "on", "bat": "abc", "bat_unit": "kW"},
     ("CHARGE_NOT_CONFIRMED_OFF", "POWER_UNREADABLE: the measured battery power cannot be read (it reads abc), so it is not known"))
case("a wrong unit beats a stale poll (an unreadable battery power is judged before the poll)", {"gate": "on", "bat": "-3.0", "bat_unit": "kW", "poll": 500},
     ("CHARGE_NOT_CONFIRMED_OFF", f"{UNIT_NOT_W} (its unit reads kW, not W"), True)
case("a flag that reads on beats a wrong unit (the flags are named first)", {"gate": "on", "fp_op": "on", "bat": "-3.0", "bat_unit": "kW"}, ("CHARGE_NOT_CONFIRMED_OFF", "FLAG_ON"), True)
case("a flag that cannot be read beats a missing unit", {"gate": "on", "fp_active": "unavailable", "bat": "0.0", "bat_unit": None}, ("CHARGE_NOT_CONFIRMED_OFF", "FLAG_UNREADABLE"))
case("the real gate is ON, the flags read off, the unit is kW and the value is -3.0: refused (the gate does not read the battery power)", {"bat": "-3.0", "bat_unit": "kW", "expect_gate_on": True},
     ("CHARGE_NOT_CONFIRMED_OFF", f"{UNIT_NOT_W} (its unit reads kW, not W; it reads -3.0)"), True)
case("the real gate is ON, the unit is back to W and the battery idle: pressed (the unit is read again at every run)", {"bat": "0.0", "bat_unit": "W", "expect_gate_on": True}, PRESS, True)
case("a wrong unit with the gate off: the gate still comes first", {"gate": "off", "bat": "-3.0", "bat_unit": "kW"}, ("GATE_BLOCKED", "reads off"))
case("a wrong unit with a hold-off that applies: the hold-off still comes first", {"gate": "on", "cap": 5, "bat": "-3.0", "bat_unit": "kW"}, ("HA_START_HOLDOFF", "started 5 s ago"))
case("a wrong unit with a hold active: the script's own check still comes first", {"gate": "on", "hold": "held", "bat": "-3.0", "bat_unit": "kW"}, ("OVERRIDE_ACTIVE", "Hold battery"))

# ---- a gate that does not exist: a world of its own ----------------------------------------------------------------------------------------
NO_GATE_CASES = [("the Export gate does not exist at all: refused, unreadable", {}, ("GATE_BLOCKED", "reads unknown (blocked by: unreadable)"), True)]


# ==================================================================================================================================
print("[2][3][4][5][6] behaviour: the real gate and the real script, one virtual Home Assistant")
# ==================================================================================================================================
REAL_PB = Problems()
_runner = Runner(GUARD_TEXT)
for _label, _spec, _exp, _core, _group in CASES:
    try:
        _res = _runner.run(_spec)
        judge(_res, _spec, _exp, _label, REAL_PB)
        if _spec.get("expect_gate_on") and _res["gate"][0] != "on":
            REAL_PB.add(f"{_label}: the real gate reads {_res['gate']}, expected on")
    except Exception as _exc:  # noqa: BLE001
        REAL_PB.add(f"{_label}: raised {type(_exc).__name__}: {str(_exc)[:100]}")
_by_group = {g: [c for c in CASES if c[4] == g] for g in ("gate", "hold-off", "own", "charge")}


def _group_problems(group: str) -> list:
    labels = [c[0] for c in _by_group[group]]
    return [p for p in REAL_PB if any(p.startswith(lb + ": ") for lb in labels)]


check(f"[2] the Export start gate is the FIRST check: all 19 codes, an unreadable gate, off with no code, another text, and the precedence over the hold-off, the capture and every other check "
      f"({len(_by_group['gate'])} cases)", not _group_problems("gate") and len(_by_group["gate"]) >= 30, str(_group_problems("gate")[:3]))
check(f"[3] the 60 s hold-off after a Home Assistant start, by R9's rule for a known capture: 0, 5, 30, 59 and 59.6 s refuse, 60 and 61 s press, 13 captures that are not known refuse "
      f"({len(_by_group['hold-off'])} cases)", not _group_problems("hold-off") and len(_by_group["hold-off"]) >= 20, str(_group_problems("hold-off")[:3]))
check(f"[4] the script's own checks are kept, in their own order, behind the gate and the hold-off ({len(_by_group['own'])} cases)", not _group_problems("own") and len(_by_group["own"]) == 8,
      str(_group_problems("own")[:3]))
check(f"[5] the independent confirmation that charging is not active, with the gate forced open and with the real gate on: every flag, every battery reading, the unit the battery power is posted with "
      f"(W only: kW, missing, w, mW, a space, empty and not text refuse), the poll, the contradictions and the precedence ({len(_by_group['charge'])} cases)", not _group_problems("charge") and len(_by_group["charge"]) >= 102, str(_group_problems("charge")[:3]))
check(f"[6] over all {len(CASES)} cases (every one of them judged for the invariants: a refusal presses nothing, makes no call but the result text and ONE notification, and ends with the script off; a press "
      f"is the dismissal and the one press), the model raised nothing", REAL_PB == [] and _runner.runs == len(CASES), str(REAL_PB[:3]))

_ng_pb = Problems()
for _label, _spec, _exp, _core in NO_GATE_CASES:
    try:    # (this one case lives in a world of its own: the gate text without its Export sensor)
        judge(Runner(GUARD_TEXT, gate_text_without_export()).run(_spec), _spec, _exp, _label, _ng_pb)
    except Exception as _exc:  # noqa: BLE001
        _ng_pb.add(f"{_label}: raised {type(_exc).__name__}: {str(_exc)[:100]}")
check("[2] a gate entity that does not exist at all refuses (fail closed)", not _ng_pb, str(_ng_pb[:2]))
check("every case that presses presses ONCE and none that refuses presses at all: the presses of the whole run equal the number of PRESS cases",
      sum(1 for c in CASES if c[2] == PRESS) >= 24 and not REAL_PB)

# ==================================================================================================================================
print("[3b] end to end: the REAL capture of R9, a Home Assistant restart, the real plan helpers, the real gate and the real script")
# ==================================================================================================================================
NTP, NTP_SYNC = "sensor.ecco_clock_dongle_ntp_time", "binary_sensor.ecco_clock_dongle_ntp_synced"
PLAN_TEXT = (PKGS / "ecco_plan_helpers.yaml").read_text(encoding="utf-8")


def capture_package() -> str:
    """The Export schedule's captured start: its helper and the ONE real automation that writes it (taken from the real package, not copied)."""
    d = yaml.safe_load((PKGS / "ecco_dump_to_grid_schedule.yaml").read_text(encoding="utf-8"))
    mini = {"input_datetime": {"ecco_dump_to_grid_ha_start": d["input_datetime"]["ecco_dump_to_grid_ha_start"]},
            "automation": [a for a in d["automation"] if a.get("id") == "ecco_dump_to_grid_ha_start_capture"]}
    assert len(mini["automation"]) == 1
    return yaml.safe_dump(mini, sort_keys=False, width=10 ** 6)


def restart_world() -> "G.GateWorld":
    gw = G.GateWorld(GATE_TEXT, None, plan_text=PLAN_TEXT, poll=False, start_ha=False, extra=(GUARD_TEXT, capture_package()))
    w = gw.w
    w.set("input_boolean.ecco_plan_overrides_enabled", "on")
    w.set("input_boolean.ecco_plan_defaults_seeded", "on")
    for k, v in {"min_expiry": 15, "hold_default": 240, "hold_cap": 1440, "skip_cap": 1440, "cut_default": 1440, "cut_cap": 4320, "cut_reserve": 80}.items():
        w.set(f"input_number.ecco_plan_policy_{k}", f"{float(v)}")
    gw.pw.set_time("input_datetime.ecco_plan_policy_skip_until", "07:00:00")
    w.set("input_number.ecco_minimum_reserve_soc", "40.0")
    gw.put(G.STOP, "40.0")
    gw.put(BAT, "0.0", {"unit_of_measurement": HEALTHY_BAT_UNIT})
    gw.tw.feed(G.POLL, period=10.0)
    gw.tw.feed(NTP, period=60.0)
    gw.put(NTP_SYNC, "on")
    gw.put(G.LAST, "")
    gw.sync()
    return gw


def restore_as_a_start_does(gw) -> None:
    """The helper's value is restored from the last boot, and a restored state is stamped when it is restored: its last_updated is no longer the time of its value."""
    gw.w.updated_at[HA_START] = gw.w.t + gw.w.clock_offset


E2E = Problems()


def step(gw, label: str, exp: tuple) -> None:
    res = execute(gw, 0.5)
    res["calls"] = [c for c in res["calls"] if c != "input_datetime.set_datetime"]      # the capture automation's own write may land in the half second the run is watched: it is not the script's call
    judge(res, {}, exp, label, E2E)


try:
    gw = restart_world()
    if (gw.state(G.EXPORT_GATE), gw.attr(G.EXPORT_GATE, "blocked_by")) != ("on", []):
        E2E.add(f"the real gate reads {gw.state(G.EXPORT_GATE)} {gw.attr(G.EXPORT_GATE, 'blocked_by')} with every fact healthy")
    step(gw, "before the first capture (the helper holds its initial value)", ("HA_START_UNKNOWN", "not known"))
    restore_as_a_start_does(gw)
    gw.restart_ha()                                                                       # the start event: the capture waits for nothing (NTP synced, the clock agrees), and writes at the next event
    step(gw, "the instant after a restart (the capture has not run yet)", ("HA_START_UNKNOWN", "not known"))
    gw.advance(4.0)
    step(gw, "restart + 5 s (the real capture has written the start)", ("HA_START_HOLDOFF", "nothing is pressed for 60 s after a start"))
    gw.advance(53.0)
    step(gw, "restart + 58 s", ("HA_START_HOLDOFF", "nothing is pressed for 60 s after a start"))
    gw.advance(3.0)
    step(gw, "restart + 62 s: the hold-off is over", PRESS)
    # the clock is not trusted at the start: the capture waits, the helper stays as it was restored, the script refuses until the capture is written, then 60 s more
    gw2 = restart_world()
    restore_as_a_start_does(gw2)
    gw2.put(NTP_SYNC, "off")
    gw2.restart_ha()
    gw2.advance(150.0)
    step(gw2, "restart with the dongle's NTP not synced: 150 s later the capture still waits", ("HA_START_UNKNOWN", "not known"))
    gw2.put(NTP_SYNC, "on")
    gw2.advance(5.0)
    step(gw2, "the clock is trusted: 5 s after the capture", ("HA_START_HOLDOFF", "nothing is pressed for 60 s after a start"))
    gw2.advance(60.0)
    step(gw2, "65 s after the capture: pressed", PRESS)
except Exception as _exc:  # noqa: BLE001
    E2E.add(f"raised {type(_exc).__name__}: {str(_exc)[:140]}")
check("[3b] with the real capture automation: a restart leaves the helper stale (refused, not known), the capture is followed by 59 s of refusals and a press after 60 s; with the clock not trusted the "
      "capture waits and every start is refused until it is written (and 60 s after it)", E2E == [], str(E2E[:3]))

# ==================================================================================================================================
print("[7] mutation: each mutant of the script is killed by the cases above")
# ==================================================================================================================================
G_IF = "{%- if gate_state != 'on' -%}"
MUTANTS = [
    # the gate
    ("the gate check is dropped", [(G_IF + "GATE_BLOCKED|", "{%- if false -%}GATE_BLOCKED|")]),
    ("an unreadable gate passes (only off refuses)", [(G_IF, "{%- if gate_state == 'off' -%}")]),
    ("the gate is compared without case", [(G_IF, "{%- if gate_state | lower != 'on' -%}")]),
    ("the refusal does not name the gate's codes", [("(blocked by: {{ gate_code_list }})", "(blocked by: )")]),
    ("the script reads the other gate", [("states('binary_sensor.ecco_export_start_allowed') }}\"\n          gate_codes", "states('binary_sensor.ecco_charge_start_allowed') }}\"\n          gate_codes")]),
    ("the gate is no longer the FIRST check (the capture is judged ahead of it)", [(G_IF + "GATE_BLOCKED|", "{%- if ha_start_age < 0 -%}HA_START_UNKNOWN|"),
                                                                                    ("{%- elif ha_start_age < 0 -%}HA_START_UNKNOWN|", "{%- elif gate_state != 'on' -%}GATE_BLOCKED|")]),
    ("the refusal does not stop the press", [("value_template: \"{{ refusal | trim != '' }}\"", "value_template: \"{{ false }}\"")]),
    # the hold-off
    ("the hold-off is dropped", [("{%- elif ha_start_age < holdoff_s -%}", "{%- elif false -%}")]),
    ("the hold-off is 0 s", [("holdoff_s: \"{{ 60 }}\"", "holdoff_s: \"{{ 0 }}\"")]),
    ("the hold-off is 30 s", [("holdoff_s: \"{{ 60 }}\"", "holdoff_s: \"{{ 30 }}\"")]),
    ("the hold-off is 59 s", [("holdoff_s: \"{{ 60 }}\"", "holdoff_s: \"{{ 59 }}\"")]),
    ("the hold-off boundary includes 60 s", [("{%- elif ha_start_age < holdoff_s -%}", "{%- elif ha_start_age <= holdoff_s -%}")]),
    ("the age is rounded (59.6 s reads 60)", [("{{ as_timestamp(now()) - cs }}", "{{ (as_timestamp(now()) - cs) | round(0) }}")]),
    ("a capture that is not known passes (a huge age)", [("{%- else -%}-1\n", "{%- else -%}999999\n")]),
    ("R9's drift rule is dropped (a restored value is known)", [("and u > 0 and (u - cs) | abs <= 10 -%}", "and u > 0 -%}")]),
    # (no mutant for `cs <= as_timestamp(now())`: it is R9's own condition kept for parity, and it is redundant here, since a start in the future reads a NEGATIVE age, which `ha_start_age < 0` refuses as
    # HA_START_UNKNOWN all the same; the case "a start 30 s ahead, written at its own time" pins the behaviour, whichever test makes it)
    ("the lower bound of a plausible start is dropped", [("cs > 1000000000 and", "cs > 0 and")]),
    # the independent confirmation: the flags
    ("the flags check is dropped", [("{%- elif fp_active == 'on' or fp_operation == 'on' or fp_snapshot == 'on' -%}", "{%- elif false -%}")]),
    ("only the active flag is checked", [("fp_active == 'on' or fp_operation == 'on' or fp_snapshot == 'on'", "fp_active == 'on'")]),
    ("the snapshot flag is not checked", [("fp_active == 'on' or fp_operation == 'on' or fp_snapshot == 'on'", "fp_active == 'on' or fp_operation == 'on'")]),
    ("an unreadable flag counts as off", [("{%- if fp_active not in ['on', 'off'] or fp_operation not in ['on', 'off'] or fp_snapshot not in ['on', 'off'] -%}", "{%- if false -%}")]),
    ("only the active flag must be readable", [(" or fp_operation not in ['on', 'off'] or fp_snapshot not in ['on', 'off'] -%}", " -%}")]),
    # the independent confirmation: the battery power
    ("the battery power check is dropped", [("{%- elif bat_w < 0 - charge_tolerance_w -%}", "{%- elif false -%}")]),
    ("the battery power sign is flipped (fail open)", [("bat_w < 0 - charge_tolerance_w", "bat_w > charge_tolerance_w")]),
    ("the tolerance is 5000 W", [("charge_tolerance_w: \"{{ 100 }}\"", "charge_tolerance_w: \"{{ 5000 }}\"")]),
    ("the tolerance is 0 W", [("charge_tolerance_w: \"{{ 100 }}\"", "charge_tolerance_w: \"{{ 0 }}\"")]),
    ("the tolerance boundary includes 100 W", [("bat_w < 0 - charge_tolerance_w", "bat_w <= 0 - charge_tolerance_w")]),
    ("an unreadable battery power passes", [("{%- elif not bat_ok -%}", "{%- elif false -%}")]),
    ("the plausible range of the battery power is dropped", [("{{ x is number and x == x and x > -100000 and x < 100000 }}", "{{ x is number and x == x }}")]),
    ("a non-number battery power is not told from a number", [("{{ x is number and x == x and x > -100000", "{{ x == x and x > -100000")]),
    # the unit of the battery power (review finding M1 of the real-core lab): each way of removing or loosening the unit rule is killed by a case
    ("the unit check is dropped (a value in kW passes as watts)", [("{%- elif not bat_unit_ok -%}", "{%- elif false -%}")]),
    ("a kW unit is accepted", [("'unit_of_measurement') == 'W' }}\"", "'unit_of_measurement') in ['W', 'kW'] }}\"")]),
    ("a missing unit is accepted", [("'unit_of_measurement') == 'W' }}\"", "'unit_of_measurement') in ['W', none] }}\"")]),
    ("an unknown unit is accepted (only a unit that reads kW is refused)", [("'unit_of_measurement') == 'W' }}\"", "'unit_of_measurement') != 'kW' }}\"")]),
    ("the unit is compared without case", [("bat_unit_ok: \"{{ state_attr('sensor.ecco_clock_dongle_ecco_battery_output_power', 'unit_of_measurement') == 'W' }}\"",
                                            "bat_unit_ok: \"{{ (state_attr('sensor.ecco_clock_dongle_ecco_battery_output_power', 'unit_of_measurement') | string | lower) == 'w' }}\"")]),
    ("space around the unit is ignored (W with a space is accepted)", [("bat_unit_ok: \"{{ state_attr('sensor.ecco_clock_dongle_ecco_battery_output_power', 'unit_of_measurement') == 'W' }}\"",
                                                                        "bat_unit_ok: \"{{ (state_attr('sensor.ecco_clock_dongle_ecco_battery_output_power', 'unit_of_measurement') | string | trim) == 'W' }}\"")]),
    ("any unit that ends in W is accepted (kW, mW, MW)", [("bat_unit_ok: \"{{ state_attr('sensor.ecco_clock_dongle_ecco_battery_output_power', 'unit_of_measurement') == 'W' }}\"",
                                                           "bat_unit_ok: \"{{ (state_attr('sensor.ecco_clock_dongle_ecco_battery_output_power', 'unit_of_measurement') | string).endswith('W') }}\"")]),
    ("the unit is only checked for a charging value (a discharge in kW passes)", [("{%- elif not bat_unit_ok -%}", "{%- elif not bat_unit_ok and bat_w < 0 -%}")]),
    ("the unit is only checked when the battery is not idle (an idle battery in kW passes)", [("{%- elif not bat_unit_ok -%}", "{%- elif not bat_unit_ok and bat_w != 0 -%}")]),
    ("the unit is judged before the Free Power flags", [("{%- if fp_active not in ['on', 'off']", "{%- if not bat_unit_ok -%}POWER_UNREADABLE: the measured battery power cannot be read as watts ({{ bat_unit_note }}; it reads {{ bat_raw }})\n            {%- elif fp_active not in ['on', 'off']")]),
    ("a stale poll is judged before the unit", [("{%- elif not bat_unit_ok -%}", "{%- elif poll_age < 0 or poll_age > poll_max_age_s -%}POWER_STALE: the dongle's last poll is not shown to be recent (its poll text reads {{ poll_raw }}), so the measured battery power cannot be relied on\n            {%- elif not bat_unit_ok -%}")]),
    ("the refusal for a wrong unit does not name the unit it found", [("its unit reads {{ u if u | length > 0 else '(empty)' }}, not W", "its unit is not W")]),
    ("the refusal for a missing unit reads like a wrong one", [("{%- elif u is none -%}its unit is missing, not W", "{%- elif u is none -%}its unit reads none, not W")]),
    ("the refusal for a wrong unit has another code", [("POWER_UNREADABLE: the measured battery power cannot be read as watts", "POWER_STALE: the measured battery power cannot be read as watts")]),
    ("the stale-poll check is dropped", [("{%- elif poll_age < 0 or poll_age > poll_max_age_s -%}", "{%- elif false -%}")]),
    ("the poll limit includes 120 s", [("poll_age < 0 or poll_age > poll_max_age_s", "poll_age < 0 or poll_age >= poll_max_age_s")]),
    ("the poll limit is an hour", [("poll_max_age_s: \"{{ 120 }}\"", "poll_max_age_s: \"{{ 3600 }}\"")]),
    ("a poll text that is not a time passes", [("poll_age < 0 or poll_age > poll_max_age_s", "poll_age > poll_max_age_s")]),
    ("the charge refusal has another code", [("CHARGE_NOT_CONFIRMED_OFF|{{ charge_refusal | trim }}", "CHARGE_OK|{{ charge_refusal | trim }}")]),
    ("the charge check is left out of the refusal", [("{%- elif charge_refusal | trim != '' -%}CHARGE_NOT_CONFIRMED_OFF|", "{%- elif false -%}CHARGE_NOT_CONFIRMED_OFF|")]),
    # the script's own checks stay
    ("the hold check is dropped", [("{%- if plan_hold == 'held' -%}", "{%- if false -%}")]),
    ("unreadable override records pass", [("{%- elif plan_hold != 'clear' -%}", "{%- elif false -%}")]),
    ("a staged Stop SOC below the reserve passes", [("{%- elif staged_stop_soc < plan_reserve -%}", "{%- elif false -%}")]),
    ("a staged Stop SOC equal to the reserve is refused", [("{%- elif staged_stop_soc < plan_reserve -%}", "{%- elif staged_stop_soc <= plan_reserve -%}")]),
]
CORE_CASES = [c for c in CASES if c[3]]
killed, survived, static_only = 0, [], []
for label, edits in MUTANTS:
    mutated = GUARD_TEXT
    ok = True
    for old, new in edits:
        if mutated.count(old) != 1 or old == new:
            check(f"mutant anchor: {label}", False, f"anchor found {mutated.count(old)}x: {old[:60]!r}")
            ok = False
            break
        mutated = mutated.replace(old, new)
    if not ok:
        continue
    found = battery(mutated, CORE_CASES, first_only=True)            # by BEHAVIOUR: the cases must kill it, whatever the static pins say
    if found:
        killed += 1
        print(f"  PASS  mutant caught: {label} ({found[0][:90]})")
    elif static_problems(mutated):
        static_only.append(label)
        FAILURES.append(f"mutant caught only by a static pin, not by a case: {label}")
        print(f"  FAIL  mutant caught only by a static pin, not by a case: {label}")
    else:
        survived.append(label)
        FAILURES.append(f"mutant survived: {label}")
        print(f"  FAIL  mutant survived: {label}")
check(f"{len(MUTANTS)} mutants (the gate, the hold-off, the flags, the battery power and its unit, the poll, the codes, the own checks), all killed", killed == len(MUTANTS) and len(MUTANTS) >= 53, f"{killed}/{len(MUTANTS)} {survived[:3]}")
_harmless = GUARD_TEXT.replace("# S-C1 (see the header). Every fact below", "# S-C1 (see the header above). Every fact below")
check("a harmless rewrite (a comment) survives the battery, and a rewrite of a rule does not", _harmless != GUARD_TEXT and static_problems(_harmless) == [] and battery(_harmless, CORE_CASES, first_only=True) == []
      and battery(GUARD_TEXT.replace("bat_w < 0 - charge_tolerance_w", "bat_w < 0 - 1000"), CORE_CASES, first_only=True) != [])

# ==================================================================================================================================
print("[8] documents: the manifest block, the README section, the CHANGELOG bullet and the chain entry")
# ==================================================================================================================================
MANIFEST_TEXT = (ROOT / "deployment" / "ha-manifest.yaml").read_text(encoding="utf-8")
README_TEXT = (PKGS / "README.md").read_text(encoding="utf-8")
CHANGELOG_TEXT = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
HEADER = "\n".join(ln for ln in GUARD_TEXT.split("\n") if ln.startswith("#"))
HEADER_FLAT = re.sub(r"\s*\n#\s*", " ", HEADER)


def flat(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"\n\s*#\s*", " ", s))


block = re.search(r"  # Export Start through the shared gate - esg1.*?\n\ndashboard:\n", MANIFEST_TEXT, re.S)
bf = flat(block.group(0)) if block else ""
check("the manifest carries the esg1 comment block (a change to the guarded start, GATE_BLOCKED first, the 60 s hold-off, CHARGE_NOT_CONFIRMED_OFF with the two readings, the unit of the battery power, the gate is soft, "
      "one file and a script reload, its needs, the owner's go, its proof card needs its own go, removal) and no stanza was added",
      bool(block) and all(s in bf for s in ("NOT installed, NOT LIVE-PROVEN", "GATE_BLOCKED", "60 s after a Home Assistant start", "CHARGE_NOT_CONFIRMED_OFF", "TWO independent readings", "THE GATE IS SOFT",
                                            "reload the scripts", "no restart", "ecco_start_gate.yaml", "R9", "the owner's go", "needs its own go", "Put the previous file back",
                                            "unit_of_measurement must read exactly W", "is in another unit than W"))
      and MANIFEST_TEXT.count("source: home-assistant/packages/ecco_dump_to_grid_guarded_start.yaml") == 1, bf[:160])
sec = README_TEXT.split("## Export Start through the shared gate", 1)[1].split("\n## ", 1)[0] if "## Export Start through the shared gate" in README_TEXT else ""
sflat = flat(sec)
check("the packages README has the section (the order of the checks and every code, the two independent readings and why they are independent, the unit of the battery power, the unreadable status is never "
      "permission, what it does not do, the pin that was widened, the tests, the install and that its proof card needs its own go, esg1, what is not established with the three limits the real-core lab measured: "
      "the whole-second grid, the process time zone, the reload of the helpers; none of the wordings that lab contradicted)",
      all(s in sflat for s in ("`GATE_BLOCKED`", "`HA_START_UNKNOWN`", "`HA_START_HOLDOFF`", "`CHARGE_NOT_CONFIRMED_OFF`", "`FLAG_UNREADABLE`", "`FLAG_ON`", "`POWER_UNREADABLE`", "`POWER_STALE`",
                               "`POWER_CHARGING`", "Why they are independent", "An unreadable Free Power status is never permission to start exporting", "What it does not do", "D-PIN", "EXPORT gate only",
                               "reload the scripts", "own go", "`esg1`", "NOT ESTABLISHED", "R-D11", "FIRST check",
                               "`unit_of_measurement` attribute must read exactly `W`", "its unit reads kW, not W", "display unit of a power sensor", "whole-second grid", "time zone of the Home Assistant process",
                               "leaves the capture known while the capture helper is unchanged", "CHANGES or RE-CREATES that helper", "about a second in the real-core lab"))
      and not any(old in sflat for old in ("read as local time in Home Assistant's zone", "a naive local time is read as local time", "(the install of a package that carries one, such as the bypass detector, reloads them)",
                                           "for a few milliseconds)", "Nothing here has run on a real Home Assistant, dongle or inverter. Recalled")),
      str([s for s in ("Why they are independent", "`esg1`", "NOT ESTABLISHED", "whole-second grid", "its unit reads kW, not W") if s not in sflat]))
bullet = next((ln for ln in CHANGELOG_TEXT.splitlines() if "Export Start through the shared gate" in ln), "")
check("the CHANGELOG has the bullet (S-C1, R-D11, the gate first, the hold-off, the two independent readings, the unit of the battery power, an unreadable status never permission, the widened pin, the suite, "
      "esg1, the install, the three limits the real-core lab measured)",
      all(s in bullet for s in ("S-C1", "R-D11", "GATE_BLOCKED", "HA_START_HOLDOFF", "CHARGE_NOT_CONFIRMED_OFF", "never permission", "D-PIN", "test_ecco_export_start_gated.py", "`esg1`", "owner's go", "`unit_of_measurement` attribute reads exactly `W`", "whole-second grid",
                                    "time zone of the Home Assistant process", "unless it changes or re-creates the capture helper")) and "for a few milliseconds at a start" not in bullet, bullet[:120])
check("the package header says what S-C1 does, the order, why the two readings are independent, what it does not do and the install (the pinned limitation sentence and the first eight lines are untouched)",
      all(s in HEADER_FLAT for s in ("S-C1 OF THE SHARED CONTROL INTEGRATION", "R-D11", "GATE_BLOCKED", "HA_START_HOLDOFF", "CHARGE_NOT_CONFIRMED_OFF", "Why they are independent", "never permission to start exporting",
                                     "WHAT IT DOES NOT DO", "script reload", "STATED LIMITATION (release gate RG-ST3)",
                                     "unit_of_measurement attribute reads exactly W", "its unit reads kW, not W", "whole-second grid", "time zone of the Home Assistant PROCESS"))
      and "a restored value for a few milliseconds at a start" not in HEADER_FLAT and GUARD_TEXT.count("installed in the same deployment, before the one full Home Assistant restart") == 1)
import _scope_chain as _sc  # noqa: E402

_ids = [e.id for e in _sc.POST_EXPORT_ENTRIES]
_esg = next((e for e in _sc.POST_EXPORT_ENTRIES if e.id == "esg1"), None)
check("the chain entry esg1 follows csm1, declares exactly this suite and its scope module, pins the manifest as it is and round-trips its one edit",
      _esg is not None and _ids[_ids.index("esg1") - 1] == "csm1" and _esg.added_files == _esg1.ADDED_FILES and _esg.checkpoints.get("deployment/ha-manifest.yaml") == _esg1.sha(MANIFEST_TEXT)
      and _esg1.add_esg1_manifest(_esg1.pre_esg1_manifest(MANIFEST_TEXT)) == MANIFEST_TEXT and len(_esg1.MANIFEST_EDITS) == 1,
      str(_ids[-3:]))

if FAILURES:
    print(f"\nFAILED: {len(FAILURES)} check(s)")
    for f in FAILURES:
        print("  -", f)
    sys.exit(1)
print("\nAll export start gated checks passed.")
print("These prove the package against a model of the gate and the dongle; nothing was installed, nothing was written live, and nothing here binds the dongle's own Start button.")
