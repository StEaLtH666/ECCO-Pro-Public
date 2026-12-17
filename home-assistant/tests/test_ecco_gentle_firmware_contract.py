"""Offline contract suite: the Gentle charge firmware (PR 82) against the Gentle charge Home Assistant package (PR 83). SOURCE ONLY.

The firmware (firmware/ecco_clock_dongle_stage3_4_free_power.yaml, the dongle's register-230 executor) and the package
(home-assistant/packages/ecco_gentle_charge.yaml, the plan hand-over, the guarded start and the alerts) were built in two steps. This suite reads
the REAL firmware YAML and the REAL package from this tree and proves that the names, the Home Assistant domains, the argument lists and the
literal texts one side relies on are the ones the other side declares or publishes:

  [1] entities  every dongle entity the package names exists in the firmware, with the SAME Home Assistant domain (text sensors are sensors), and is
                neither internal (never exported) nor disabled by default
  [2] plan      the plan action: the service name Home Assistant derives from the node and the action name, the firmware's eight int variables, and
                BOTH package call sites (the hand-over and the guarded start) send exactly those keys, once each, as integer expressions
  [3] texts     the literal texts the package tests (the two status prefixes, the TOU staging give-up text and its "6 of 6" marker, the one-character
                register 244 clear marker, the "Grid" charge text, the HH:MM time text, the local-time format and the dongle's time zone)
  [4] writes    the package may call only the allowed services; its ONLY switch is the Gentle write enable (one turn-on), its ONLY button is START GENTLE
                CHARGE (one press); that button runs the script that consumes the arm; no END, recovery, number or other device action
  [5] arm       ecco_gentle_arm_window_ms exists, the firmware stamps, honours and expires the write enable with it, and in the guarded start the
                WORST-CASE time between the turn-on of the write enable and the START press (every delay and wait timeout between them) is below
                half of the window
  [6] negative  mutations of in-memory copies (never of a file): renamed or re-typed firmware entities and variables, changed package keys, types and
                prefixes, a second button or switch, a 45 s wait between arm and START: each must make the suite fail, and harmless variants must not

This suite proves NAMES AND SHAPES ONLY. It does not run a Home Assistant, a dongle or an inverter, does not parse a live entity state, and says
nothing about a live system: whether the service exists in a real Home Assistant, how fast a switch reads back, or how Home Assistant parses the
dongle's naive local-time text are NOT established here (they are supervised read-only checks that wait for the flash and the install).

Test-only. No Home Assistant, no network, no hardware. I/O: reads two repo files. Plain script: prints PASS / FAIL, exit code 0 or 1.
"""

from __future__ import annotations

import re
import sys
from functools import lru_cache
from pathlib import Path

import yaml

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    """The repo's check()/FAILURES convention (registry/tests/test_offline_suite_exit_codes.py): a failed check is recorded here
    and main() turns the record into the non-zero exit status, so CI cannot stay green on a failure."""
    if not condition:
        FAILURES.append(name + (f" - {detail}" if detail else ""))


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FW_REL = "firmware/ecco_clock_dongle_stage3_4_free_power.yaml"
PKG_REL = "home-assistant/packages/ecco_gentle_charge.yaml"
FW_TEXT = (ROOT / FW_REL).read_text(encoding="utf-8")
PKG_TEXT = (ROOT / PKG_REL).read_text(encoding="utf-8")

NODE = "ecco_clock_dongle"          # the generic slug of the dongle node (the repository never names a site)
PLAN_ACTION = "gentle_charge_set_plan"
WRITE_ENABLE = "switch." + NODE + "_gentle_charge_write_enable"
START_BUTTON = "button." + NODE + "_start_gentle_charge"
START_SCRIPT = "ecco_gentle_charge_start_guarded"
ARM_WINDOW_KEY = "ecco_gentle_arm_window_ms"
HA_DOMAIN = {"sensor": "sensor", "text_sensor": "sensor", "binary_sensor": "binary_sensor", "number": "number", "switch": "switch",
             "button": "button", "select": "select", "text": "text"}
# CHANGED DELIBERATELY (R1, L5): the first-run seed writes the owner's helpers once (input_number, input_datetime) and starts the reset-hold timer
ALLOWED_SERVICES = {"esphome." + NODE + "_" + PLAN_ACTION, "input_text.set_value", "input_boolean.turn_on", "input_boolean.turn_off",
                    "persistent_notification.create", "persistent_notification.dismiss", "switch.turn_on", "switch.turn_off", "button.press",
                    "input_number.set_value", "input_datetime.set_datetime", "timer.start"}
# CHANGED DELIBERATELY (R1): two entities the package reads that the base firmware does not declare yet. sensor.<node>_ecco_request_ack is FW-080 of the integration contract
# (the R1 firmware's acknowledgement line; the package falls back to the plan age without it); sensor.<node>_gentle_charge_latched_minimum is CONTRACT CHANGE REQUEST CCR-WP2-1
# (read only when a lease is open and it reads a number). Neither is needed for anything to be safe: absent they read unknown.
R1_ENTITIES = {("sensor", "ecco_request_ack"), ("sensor", "gentle_charge_latched_minimum")}


# ---------------------------------------------------------------------------------------------------------------------------------------
# loaders
# ---------------------------------------------------------------------------------------------------------------------------------------
class FwLoader(yaml.SafeLoader):
    """ESPHome YAML: the custom tags (!lambda, !secret, !include, ...) are read as their plain content."""


def _any_tag(loader, _suffix, node):
    if isinstance(node, yaml.ScalarNode):
        return loader.construct_scalar(node)
    if isinstance(node, yaml.SequenceNode):
        return loader.construct_sequence(node)
    return loader.construct_mapping(node)


FwLoader.add_multi_constructor("!", _any_tag)


class DupKeyError(Exception):
    pass


class PkgLoader(yaml.SafeLoader):
    """The package: a mapping with a repeated key is refused (safe_load would keep the last one silently)."""


def _no_dup_mapping(loader, node, deep=False):
    seen = set()
    for key_node, _v in node.value:
        key = loader.construct_object(key_node, deep=True)
        if key in seen:
            raise DupKeyError(f"duplicate key {key!r} (line {key_node.start_mark.line + 1})")
        seen.add(key)
    return yaml.SafeLoader.construct_mapping(loader, node, deep)


PkgLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _no_dup_mapping)


@lru_cache(maxsize=4)
def parse_fw(text: str):
    return yaml.load(text, Loader=FwLoader)


@lru_cache(maxsize=4)
def parse_pkg(text: str):
    return yaml.load(text, Loader=PkgLoader)


def slug(s: str) -> str:
    return re.sub(r"_+", "_", re.sub(r"[^a-z0-9]+", "_", str(s).lower())).strip("_")


# ---------------------------------------------------------------------------------------------------------------------------------------
# the package: every service call, with its target entities and the variables in scope
# ---------------------------------------------------------------------------------------------------------------------------------------
def _entity_ids(call: dict) -> list:
    out: list = []
    for holder in (call.get("target"), call.get("data")):
        if isinstance(holder, dict) and "entity_id" in holder:
            v = holder["entity_id"]
            out.extend(v if isinstance(v, list) else [v])
    return [str(x) for x in out]


def service_calls(node, scope: dict | None = None) -> list[dict]:
    """Every service call dict ({'action': 'domain.service', ...}) under `node`, with {'_entities': [...], '_scope': {variables set earlier}}."""
    found: list[dict] = []
    scope = dict(scope or {})
    if isinstance(node, list):
        for item in node:
            if isinstance(item, dict) and isinstance(item.get("variables"), dict):
                scope.update(item["variables"])
            found.extend(service_calls(item, scope))
    elif isinstance(node, dict):
        act = node.get("action")
        if isinstance(act, str) and "." in act:
            found.append(dict(node, _entities=_entity_ids(node), _scope=dict(scope)))
        for k, v in node.items():
            if k != "data" and isinstance(v, (list, dict)):
                found.extend(service_calls(v, scope))
    return found


def is_int_expr(value, scope: dict, depth: int = 0) -> bool:
    """True when a service-data value renders to an integer: a template whose last filter is | int or | int(default), or a variable defined so."""
    m = re.fullmatch(r"\{\{\s*(.+?)\s*\}\}", str(value).strip())
    if not m or depth > 3:
        return False
    e = m.group(1)
    if re.search(r"\|\s*int(\(\s*-?\d+\s*\))?\s*$", e):
        return True
    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", e) and e in scope:
        return is_int_expr(scope[e], scope, depth + 1)
    return False


# ---------------------------------------------------------------------------------------------------------------------------------------
# the worst-case time between the arm and the START press in the guarded start
# ---------------------------------------------------------------------------------------------------------------------------------------
INF = float("inf")


class Unbounded(Exception):
    """A step whose time cannot be bounded from the YAML (fail closed)."""


def duration_s(v) -> float:
    if v is None or isinstance(v, bool):
        return INF
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, dict):
        if any(not isinstance(x, (int, float)) or isinstance(x, bool) for x in v.values()):
            return INF
        return sum(float(v.get(k, 0)) * m for k, m in (("days", 86400), ("hours", 3600), ("minutes", 60), ("seconds", 1), ("milliseconds", 0.001)))
    s = str(v).strip()
    m = re.fullmatch(r"(\d+):(\d{1,2}):(\d{1,2}(?:\.\d+)?)", s)
    if m:
        return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    m = re.fullmatch(r"(\d+):(\d{1,2})", s)
    if m:
        return int(m.group(1)) * 3600 + int(m.group(2)) * 60
    return float(s) if re.fullmatch(r"\d+(?:\.\d+)?", s) else INF      # a template ("{{ ... }}") or anything else: unbounded


ZERO_TIME_STEPS = {"action", "service", "variables", "condition", "event", "set_conversation_response"}


def step_time(st) -> float | None:
    """Longest time one step can take before the next step starts; None when the run can never go past it (it ends: stop / every branch stops)."""
    if not isinstance(st, dict):
        raise Unbounded(f"step is not a mapping: {st!r}")
    if "stop" in st:
        return None
    if "delay" in st:
        return duration_s(st["delay"])
    if "wait_template" in st or "wait_for_trigger" in st:
        return duration_s(st.get("timeout"))
    if "choose" in st:
        branches = [b.get("sequence") or [] for b in st["choose"]]
        if "default" in st:
            branches.append(st["default"] or [])
        times = [path_time(b) for b in branches]
        if "default" not in st:
            times.append(0.0)               # no condition true and no default: the run goes on
        times = [t for t in times if t is not None]
        return max(times) if times else None
    if "if" in st:
        times = [path_time(st.get("then") or []), path_time(st["else"]) if "else" in st else 0.0]
        times = [t for t in times if t is not None]
        return max(times) if times else None
    if "repeat" in st:
        rep = st["repeat"]
        count = rep.get("count") if isinstance(rep, dict) else None
        if not isinstance(count, int) or isinstance(count, bool):
            return INF                      # while / until / for_each / templated count: unbounded
        body = path_time(rep.get("sequence") or [])
        return None if body is None else count * body
    if "parallel" in st:
        times = [path_time(b["sequence"] if isinstance(b, dict) and "sequence" in b else [b]) for b in st["parallel"]]
        times = [t for t in times if t is not None]
        return max(times) if times else None
    if "sequence" in st and not (set(st) & ZERO_TIME_STEPS):
        return path_time(st["sequence"])
    if set(st) & ZERO_TIME_STEPS:
        return 0.0                          # a service call or a helper: its own latency is NOT modelled (the half-window margin is the allowance)
    raise Unbounded(f"unknown step type {sorted(st)[:3]}")


def path_time(steps) -> float | None:
    total = 0.0
    for st in steps or []:
        t = step_time(st)
        if t is None:
            return None
        total += t
    return total


def find_holder(node, pred):
    """(the list that directly holds a step satisfying pred, its index), searched depth first; None when there is none."""
    if isinstance(node, list):
        for i, item in enumerate(node):
            if isinstance(item, dict) and pred(item):
                return node, i
        for item in node:
            r = find_holder(item, pred)
            if r:
                return r
    elif isinstance(node, dict):
        for v in node.values():
            r = find_holder(v, lambda s, p=pred: p(s))
            if r:
                return r
    return None


def is_call(st: dict, service: str, entity: str) -> bool:
    if st.get("action") != service:
        return False
    return _entity_ids(st) == [entity]


def arm_to_press_worst_case(script_seq):
    """(worst-case seconds from the arm's switch.turn_on to the START press, '') or (None, why)."""
    hit = find_holder(script_seq, lambda s: is_call(s, "switch.turn_on", WRITE_ENABLE))
    if not hit:
        return None, "no switch.turn_on of the Gentle write enable in the guarded start"
    holder, i = hit
    total = 0.0
    try:
        for st in holder[i + 1:]:
            if isinstance(st, dict) and is_call(st, "button.press", START_BUTTON):
                return total, ""
            t = step_time(st)
            if t is None:
                return None, "the run can stop between the arm and the press at a step that never goes on"
            total += t
    except Unbounded as exc:
        return None, "a step between the arm and the press cannot be bounded: " + str(exc)
    return None, "no START press follows the arm in the same sequence"


# ---------------------------------------------------------------------------------------------------------------------------------------
# the contract
# ---------------------------------------------------------------------------------------------------------------------------------------
def contract(fw_text: str, pkg_text: str) -> list[tuple[str, bool, str]]:
    """Every check of [1] to [5] on the given pair of texts: [(label, ok, detail)]."""
    rows: list[tuple[str, bool, str]] = []

    def chk(label: str, ok: bool, detail: str = "") -> None:
        rows.append((label, bool(ok), detail))

    try:
        fw = parse_fw(fw_text)
    except Exception as exc:  # noqa: BLE001 - a firmware that does not parse fails the contract
        return [("the firmware YAML parses", False, f"{type(exc).__name__}: {str(exc)[:120]}")]
    try:
        pkg = parse_pkg(pkg_text)
    except Exception as exc:  # noqa: BLE001
        return [("the package YAML parses, with no repeated mapping key", False, f"{type(exc).__name__}: {str(exc)[:120]}")]
    chk("the firmware and the package parse (the package with no repeated mapping key)", isinstance(fw, dict) and isinstance(pkg, dict))

    subs = {str(k): str(v) for k, v in (fw.get("substitutions") or {}).items()}

    def sub(s) -> str:
        return re.sub(r"\$\{(\w+)\}", lambda m: subs.get(m.group(1), m.group(0)), str(s))

    node = slug(sub((fw.get("esphome") or {}).get("name", "")))
    chk("the firmware node is the generic slug the package names", node == NODE, node)

    ents: dict = {}
    for key, dom in HA_DOMAIN.items():
        for item in fw.get(key) or []:
            if isinstance(item, dict) and item.get("name"):
                ents.setdefault((dom, slug(sub(item["name"]))), []).append(item)

    body = "\n".join(l for l in pkg_text.splitlines() if not l.lstrip().startswith("#"))

    # ---- [1] entities ---------------------------------------------------------------------------------------------------------------------
    refs = sorted(set(re.findall(r"\b(binary_sensor|sensor|number|switch|button|select|text)\." + NODE + r"_([a-z0-9_]+)", body)))
    chk("the package names at least 40 dongle entities (a blind scan must not pass vacuously)", len(refs) >= 40, str(len(refs)))
    # Every entity the package names must be declared by the firmware (the dongle's Gentle stop state and its Stop Needs Owner flag are declared by the full-range
    # firmware; the package reads both as optional and treats unavailable / unknown / absent as NONE / OFF).
    missing = [f"{d}.{o}" for d, o in refs if (d, o) not in ents and (d, o) not in R1_ENTITIES]
    chk("every dongle entity the package names exists in the firmware with the same Home Assistant domain", not missing, str(missing[:6]))
    twice = [f"{d}.{o}" for d, o in refs if len(ents.get((d, o), [])) > 1]
    chk("no named dongle entity is declared twice in the firmware (one object id, one entity)", not twice, str(twice[:6]))
    hidden = [f"{d}.{o}" for d, o in refs for it in ents.get((d, o), []) if it.get("internal") is True]
    chk("no named dongle entity is internal (an internal entity is never exported to Home Assistant)", not hidden, str(hidden[:6]))
    off = [f"{d}.{o}" for d, o in refs for it in ents.get((d, o), []) if it.get("disabled_by_default") is True]
    chk("no named dongle entity is disabled by default (it would read unavailable until enabled)", not off, str(off[:6]))

    # ---- [2] the plan action ---------------------------------------------------------------------------------------------------------------
    actions = [a for a in ((fw.get("api") or {}).get("actions") or []) if isinstance(a, dict) and a.get("action") == PLAN_ACTION]
    chk("the firmware declares the plan action once", len(actions) == 1, str(len(actions)))
    fvars = dict(actions[0].get("variables") or {}) if len(actions) == 1 else {}
    chk("the plan action declares eight variables, all int", len(fvars) == 8 and set(fvars.values()) == {"int"}, str(fvars))
    service = "esphome." + node + "_" + PLAN_ACTION
    calls = service_calls({"a": pkg.get("automation"), "s": pkg.get("script")})
    es = [c for c in calls if str(c["action"]).startswith("esphome.")]
    chk("the package calls no ESPHome service other than the plan action, under the name Home Assistant derives (esphome.<node>_<action>)",
        bool(es) and all(c["action"] == service for c in es), str(sorted({c["action"] for c in es})))
    chk("the package calls the plan action in exactly two places (the hand-over and the guarded start)", len(es) == 2, str(len(es)))
    for i, c in enumerate(es, 1):
        data = c.get("data") or {}
        chk(f"plan call {i} sends exactly the firmware's variable names, once each", set(data) == set(fvars) and len(data) == len(fvars),
            str(sorted(set(data) ^ set(fvars))))
        bad = [k for k, v in data.items() if not is_int_expr(v, c["_scope"])]
        chk(f"plan call {i} sends every value as an integer expression (the firmware types are int)", not bad, str(bad))

    # ---- [3] the literal texts ---------------------------------------------------------------------------------------------------------------
    prefixes = sorted(set(re.findall(r"states\('sensor\." + NODE + r"_gentle_charge_status'\)\.startswith\('([^']+)'\)", pkg_text)))
    chk("the package tests at least two prefixes of the Gentle status text", len(prefixes) >= 2, str(prefixes))
    published = re.findall(r'id\(gentle_charge_status\)\.publish_state\("([^"]*)"', fw_text)
    for p in prefixes:
        chk(f"status prefix {p!r}: a text the firmware publishes to the Gentle status starts with it", any(x.startswith(p) for x in published))
    stg = sorted(set(re.findall(r"states\('sensor\." + NODE + r"_tou_staging_auto_load'\)\.startswith\('([^']+)'\)", pkg_text)))
    chk("the package tests the TOU staging text with one prefix", len(stg) == 1, str(stg))
    fw_stg = re.findall(r'"(NOT auto-loaded[^"]*)"', fw_text)
    for p in stg:
        chk(f"TOU staging prefix {p!r}: a text the firmware builds starts with it", any(x.startswith(p) for x in fw_stg), str(fw_stg[:1]))
    marker = re.findall(r"'(; 6 of 6 slots in staging)'", pkg_text)
    chk("the package's '6 of 6 slots in staging' marker is the firmware's format '; %u of 6 slots in staging' at 6",
        len(marker) >= 1 and all(any(m in x.replace("%u", "6") for x in fw_stg) for m in marker), str(marker))
    clear = re.findall(r"states\('sensor\." + NODE + r"_reg244_original_snapshot'\) \| length\) == 1", pkg_text)
    snap = re.findall(r'id\(reg244_snapshot_display\)\.publish_state\("([^"]*)"\)', fw_text)
    chk("the package reads the register 244 snapshot as clear at exactly one character", len(clear) >= 1, str(len(clear)))
    chk("the firmware publishes a one-character clear marker to that snapshot text", any(len(s) == 1 for s in snap), str([len(s) for s in snap]))
    chk("the TOU charge text for a grid slot is the literal the package compares ('Grid')",
        "== 'Grid'" in pkg_text and 'return std::string("Grid");' in fw_text)
    chk("the TOU time text is HH:MM (the format the package parses)", '"%02d:%02d"' in fw_text and "hm(" in pkg_text)
    chk("the dongle's local-time text format is %Y-%m-%d %H:%M:%S (last configuration update and lease end)", fw_text.count('"%Y-%m-%d %H:%M:%S"') >= 2)
    tz = [t.get("timezone") for t in (fw.get("time") or []) if isinstance(t, dict)]
    chk("the dongle formats its local times in Europe/London (the zone the package suites use for Home Assistant)", tz == ["Europe/London"], str(tz))

    # ---- [4] the write surface ---------------------------------------------------------------------------------------------------------------
    svc = sorted({c["action"] for c in calls})
    chk("the package calls only the allowed services (the plan action, helper writes, notifications, the one switch and the one button)",
        set(svc) <= ALLOWED_SERVICES, str(sorted(set(svc) - ALLOWED_SERVICES)))
    sw = [c for c in calls if str(c["action"]).startswith("switch.")]
    chk("every switch call targets the Gentle write enable and nothing else (no second switch)", bool(sw) and all(c["_entities"] == [WRITE_ENABLE] for c in sw),
        str(sorted({e for c in sw for e in c["_entities"]})))
    turn_on = [c for c in sw if c["action"] == "switch.turn_on"]
    chk("the package turns the Gentle write enable on in exactly one place", len(turn_on) == 1, str(len(turn_on)))
    bt = [c for c in calls if str(c["action"]).startswith("button.")]
    chk("the package presses exactly one button, once: START GENTLE CHARGE",
        len(bt) == 1 and bt[0]["action"] == "button.press" and bt[0]["_entities"] == [START_BUTTON], str([(c["action"], c["_entities"]) for c in bt]))
    chk("no END, recovery, accept or force-restore press anywhere in the package",
        not re.search(r"end_gentle|force_restore|accept_current|recovery_arm|restore_original", re.sub(r"(?i)END GENTLE CHARGE - RESTORE NOW|Force Restore Original|Accept Current State", "", body)))
    btn = [b for b in (fw.get("button") or []) if isinstance(b, dict) and slug(sub(b.get("name", ""))) == "start_gentle_charge"]
    runs = [x.get("script.execute", {}).get("id") for b in btn for x in (b.get("on_press") or []) if isinstance(x, dict)]
    chk("the firmware button the package presses runs the script gentle_charge_start", runs == ["gentle_charge_start"], str(runs))
    start_scripts = [s for s in (fw.get("script") or []) if isinstance(s, dict) and s.get("id") == "gentle_charge_start"]
    first = (start_scripts[0].get("then") or [{}])[0].get("lambda", "") if len(start_scripts) == 1 else ""
    chk("that script consumes the arm: it reads the Gentle write enable and clears it", "id(gentle_charge_write_enable).state" in first
        and "id(gentle_charge_write_enable).turn_off()" in first, first[:60])
    wswitch = [s for s in (fw.get("switch") or []) if isinstance(s, dict) and slug(sub(s.get("name", ""))) == "gentle_charge_write_enable"]
    chk("the Gentle write enable is a template switch that is always off after a boot", len(wswitch) == 1 and wswitch[0].get("restore_mode") == "ALWAYS_OFF",
        str(wswitch[:1]))

    # ---- [5] the arm window ----------------------------------------------------------------------------------------------------------------
    raw = subs.get(ARM_WINDOW_KEY, "")
    window_ms = int(raw) if re.fullmatch(r"\d+", raw) else 0
    chk(f"the firmware substitution {ARM_WINDOW_KEY} exists and is a whole number of milliseconds", window_ms > 0, repr(raw))
    stamp = " ".join(str(x) for x in (wswitch[0].get("turn_on_action") or [])) if len(wswitch) == 1 else ""
    chk("the write enable's turn-on stamps the time the window counts from (a second turn-on restarts it)", "id(gentle_arm_ms) = millis();" in stamp, stamp[:80])
    chk("START honours the arm only within the window: the switch is on AND (uint32_t) (millis() - stamp) <= the window (wrap-safe)",
        re.search(r"id\(gentle_charge_write_enable\)\.state\s*&&\s*\(uint32_t\)\s*\(millis\(\)\s*-\s*id\(gentle_arm_ms\)\)\s*<=\s*\$\{" + ARM_WINDOW_KEY + r"\}UL", first) is not None, first[:120])
    ivs = [i for i in (fw.get("interval") or []) if isinstance(i, dict) and str(i.get("interval")) == "5s"]
    iv_text = " ".join(str(t.get("lambda", "")) for i in ivs for t in (i.get("then") or []) if isinstance(t, dict))
    chk("the 5 s interval turns the write enable off once the window has passed",
        re.search(r"id\(gentle_charge_write_enable\)\.state\s*&&\s*\(uint32_t\)\s*\(millis\(\)\s*-\s*id\(gentle_arm_ms\)\)\s*>\s*\$\{" + ARM_WINDOW_KEY + r"\}UL\)\s*\{\s*id\(gentle_charge_write_enable\)\.turn_off\(\);", iv_text) is not None,
        iv_text[:80])
    script = (pkg.get("script") or {}).get(START_SCRIPT)
    chk("the package has the guarded start script", isinstance(script, dict) and bool(script.get("sequence")))
    worst, why = arm_to_press_worst_case((script or {}).get("sequence") or [])
    half = window_ms / 2000.0
    detail = why if worst is None else f"worst case {worst:g} s, half of the window {half:g} s"
    chk("guarded start: the worst-case time from the write-enable turn-on to the START press is below half of the arm window",
        worst is not None and window_ms > 0 and worst < half, detail)
    return rows


# ---------------------------------------------------------------------------------------------------------------------------------------
# negative controls: (name, 'fw' | 'pkg', old, new, how many times old occurs, the label fragment of a failing check; None = must STAY green)
# ---------------------------------------------------------------------------------------------------------------------------------------
START_PRESS = "          - action: button.press\n            target:\n              entity_id: button.ecco_clock_dongle_start_gentle_charge\n"
ARM_ON = "          - action: switch.turn_on\n            target:\n              entity_id: switch.ecco_clock_dongle_gentle_charge_write_enable\n"
ARM_WAIT_TIMEOUT = "            timeout: \"00:00:10\"\n"
PLAN_CALL_1 = "\n                  aim_epoch: \"{{ f[3] | int }}\""      # the hand-over (deeper indent)
PLAN_CALL_2 = "\n              aim_epoch: \"{{ f[3] | int }}\""          # the guarded start
START_BTN_BLOCK = "    name: \"START GENTLE CHARGE\"\n    id: start_gentle_charge_button\n    icon: \"mdi:current-ac\"\n    on_press:\n      - script.execute:\n          id: gentle_charge_start\n"
SNAP_CLEAR = 'id(reg244_snapshot_display).publish_state("\u2014")'      # the em dash the firmware publishes for "clear" (written as an escape: this file is ASCII)

MUTATIONS = [
    # --- a firmware entity the package uses is renamed, hidden or disabled --------------------------------------------------------------
    ("fw: an entity the package reads is renamed (Plan Age)", "fw", 'name: "Gentle Charge Plan Age"', 'name: "Gentle Charge Plan Aged"', 1, "exists in the firmware"),
    ("fw: the Holding flag is renamed", "fw", 'name: "Gentle Charge Holding"', 'name: "Gentle Charge Holds"', 1, "exists in the firmware"),
    ("fw: the write enable is renamed", "fw", 'name: "Gentle Charge Write Enable"', 'name: "Gentle Charge Arm"', 1, "exists in the firmware"),
    ("fw: an entity the package reads becomes internal", "fw", '    name: "Gentle Charge Holding"\n', '    name: "Gentle Charge Holding"\n    internal: true\n', 1, "internal"),
    ("fw: an entity the package reads is disabled by default", "fw", '    name: "Gentle Charge Plan Age"\n', '    name: "Gentle Charge Plan Age"\n    disabled_by_default: true\n', 1,
     "disabled by default"),
    ("pkg: an entity name the package uses is misspelled (all uses)", "pkg", "sensor.ecco_clock_dongle_gentle_charge_plan_age", "sensor.ecco_clock_dongle_gentle_charge_plan_aged", 0,
     "exists in the firmware"),
    ("pkg: a binary sensor is read as a sensor (domain mismatch, all uses)", "pkg", "binary_sensor.ecco_clock_dongle_gentle_charge_holding",
     "sensor.ecco_clock_dongle_gentle_charge_holding", 0, "same Home Assistant domain"),
    ("pkg: the Stop Needs Owner flag is misspelled (all uses)", "pkg", "binary_sensor.ecco_clock_dongle_gentle_charge_stop_needs_owner",
     "binary_sensor.ecco_clock_dongle_gentle_charge_stop_needs_owne", 0, "exists in the firmware"),
    ("pkg: the Stop Needs Owner flag is read as a sensor (domain mismatch, all uses)", "pkg", "binary_sensor.ecco_clock_dongle_gentle_charge_stop_needs_owner",
     "sensor.ecco_clock_dongle_gentle_charge_stop_needs_owner", 0, "same Home Assistant domain"),
    # --- the plan action ------------------------------------------------------------------------------------------------------------------
    ("fw: a plan variable is renamed", "fw", "        aim_epoch: int", "        aim_ts: int", 1, "plan call 1 sends exactly"),
    ("fw: a plan variable becomes float", "fw", "        plan_seq: int", "        plan_seq: float", 1, "eight variables, all int"),
    ("fw: a plan variable becomes string", "fw", "        floor_a: int", "        floor_a: string", 1, "eight variables, all int"),
    ("fw: a ninth plan variable", "fw", "        import_ceiling_w: int", "        import_ceiling_w: int\n        spare_w: int", 1, "plan call 1 sends exactly"),
    ("fw: a plan variable is dropped", "fw", "        import_ceiling_w: int\n", "", 1, "plan call 1 sends exactly"),
    ("fw: the plan action is renamed", "fw", "    - action: gentle_charge_set_plan\n", "    - action: gentle_charge_set_plan_v2\n", 1, "declares the plan action once"),
    ("pkg: the service name differs from the one Home Assistant derives (all uses)", "pkg", "esphome.ecco_clock_dongle_gentle_charge_set_plan",
     "esphome.ecco_clock_dongle_gentle_charge_set_plans", 0, "no ESPHome service other than the plan action"),
    ("pkg: a plan key is renamed in the hand-over", "pkg", PLAN_CALL_1, PLAN_CALL_1.replace("aim_epoch", "aim_ts"), 1, "plan call 1 sends exactly"),
    ("pkg: a plan key is renamed in the guarded start", "pkg", PLAN_CALL_2, PLAN_CALL_2.replace("aim_epoch", "aim_ts"), 1, "plan call 2 sends exactly"),
    ("pkg: a plan key is dropped in the guarded start", "pkg", "\n              import_ceiling_w: \"{{ f[8] | int }}\"", "", 1, "plan call 2 sends exactly"),
    ("pkg: a ninth plan key in the hand-over", "pkg", "\n                  import_ceiling_w: \"{{ f[8] | int }}\"",
     "\n                  import_ceiling_w: \"{{ f[8] | int }}\"\n                  spare_w: \"{{ 0 | int }}\"", 1, "plan call 1 sends exactly"),
    # CHANGED DELIBERATELY (R1): the hand-over's request is the variable req_a (the reset-hold clamp); the anchor is its call line, and its definition has its own control below
    ("pkg: a plan value is no longer an integer (hand-over request)", "pkg", "\n                  request_current_a: \"{{ req_a }}\"",
     "\n                  request_current_a: \"{{ req_a | float }}\"", 1, "plan call 1 sends every value"),
    ("pkg: a plan value is text (guarded start sequence)", "pkg", "\n              seq: \"{{ as_timestamp(now()) | int(0) }}\"\n              t0:",
     "\n              seq: \"{{ as_timestamp(now()) | string }}\"\n              t0:", 1, "plan call 2 sends every value"),
    ("pkg: the request after a reset hold is no longer an integer (hand-over)", "pkg", "else (f[7] | int if plan_ok else 0)) | int }}\"", "else (f[7] | int if plan_ok else 0)) | float }}\"", 1, "plan call 1 sends every value"),
    ("pkg: the hand-over sequence is no longer a whole number", "pkg", "\n                  plan_seq: \"{{ seq }}\"", "\n                  plan_seq: \"{{ seq | string }}\"", 1,
     "plan call 1 sends every value"),
    # --- the texts the package tests ------------------------------------------------------------------------------------------------------
    ("pkg: the status prefix OPERATOR DECISION is changed", "pkg", ".startswith('OPERATOR DECISION')", ".startswith('OPERATOR DECISION NEEDED')", 1, "OPERATOR DECISION"),
    ("pkg: the status prefix RECOVERY BLOCKED is changed", "pkg", ".startswith('RECOVERY BLOCKED')", ".startswith('RECOVERY BLOCKED:')", 1, "RECOVERY BLOCKED"),
    ("fw: every OPERATOR DECISION status text is reworded", "fw", 'id(gentle_charge_status).publish_state("OPERATOR DECISION', 'id(gentle_charge_status).publish_state("OPERATOR NEEDED', 0,
     "OPERATOR DECISION"),
    ("pkg: the TOU staging prefix is changed", "pkg", ".startswith('NOT auto-loaded')", ".startswith('Not auto-loaded')", 1, "TOU staging prefix"),
    ("pkg: the 6 of 6 staging marker is changed", "pkg", "'; 6 of 6 slots in staging'", "'; 6 of 6 slots staged'", 0, "marker"),
    ("fw: the give-up text no longer starts with the prefix", "fw", '"NOT auto-loaded: gave up', '"Auto-load gave up', 1, "TOU staging prefix"),
    ("fw: the register 244 clear marker is longer than one character", "fw", SNAP_CLEAR, 'id(reg244_snapshot_display).publish_state("clear")', 0, "one-character clear marker"),
    ("fw: the grid charge text is renamed", "fw", 'return std::string("Grid");', 'return std::string("Mains");', 1, "'Grid'"),
    ("fw: the dongle's time zone is changed", "fw", "timezone: Europe/London", "timezone: UTC", 1, "Europe/London"),
    # --- the write surface ----------------------------------------------------------------------------------------------------------------
    ("pkg: a second button is pressed after START", "pkg", START_PRESS,
     START_PRESS + "          - action: button.press\n            target:\n              entity_id: button.ecco_clock_dongle_end_gentle_charge_restore_now\n", 1, "presses exactly one button"),
    ("pkg: START is pressed twice", "pkg", START_PRESS, START_PRESS + START_PRESS, 1, "presses exactly one button"),
    ("pkg: the press is moved to the END button", "pkg", "              entity_id: button.ecco_clock_dongle_start_gentle_charge\n",
     "              entity_id: button.ecco_clock_dongle_end_gentle_charge_restore_now\n", 1, "presses exactly one button"),
    ("pkg: a second switch is turned on", "pkg", ARM_ON, ARM_ON + "          - action: switch.turn_on\n            target:\n              entity_id: switch.ecco_clock_dongle_gentle_charge_recovery_arm\n", 1,
     "no second switch"),
    ("pkg: a device number is written", "pkg", ARM_ON, ARM_ON + "          - action: number.set_value\n            target:\n              entity_id: number.ecco_clock_dongle_gentle_charge_maximum_current\n            data:\n              value: 185\n", 1,
     "calls only the allowed services"),
    ("pkg: the write enable is turned on in a second place", "pkg", "                  - action: switch.turn_off\n                    continue_on_error: true\n                    target:\n                      entity_id: switch.ecco_clock_dongle_gentle_charge_write_enable\n                  - action: input_text.set_value\n                    target:\n                      entity_id: input_text.ecco_gentle_last_result\n                    data:\n                      value: \"REFUSED ARM_NOT_CONFIRMED",
     "                  - action: switch.turn_on\n                    continue_on_error: true\n                    target:\n                      entity_id: switch.ecco_clock_dongle_gentle_charge_write_enable\n                  - action: input_text.set_value\n                    target:\n                      entity_id: input_text.ecco_gentle_last_result\n                    data:\n                      value: \"REFUSED ARM_NOT_CONFIRMED", 1,
     "exactly one place"),
    ("pkg: the press-time refusal turns the write enable on instead of off", "pkg",
     "                  - action: switch.turn_off\n                    continue_on_error: true\n                    target:\n                      entity_id: switch.ecco_clock_dongle_gentle_charge_write_enable\n                  - action: input_text.set_value\n                    target:\n                      entity_id: input_text.ecco_gentle_last_result\n                    data:\n                      value: \"{{ ('REFUSED ' ~ press_refusal",
     "                  - action: switch.turn_on\n                    continue_on_error: true\n                    target:\n                      entity_id: switch.ecco_clock_dongle_gentle_charge_write_enable\n                  - action: input_text.set_value\n                    target:\n                      entity_id: input_text.ecco_gentle_last_result\n                    data:\n                      value: \"{{ ('REFUSED ' ~ press_refusal", 1,
     "exactly one place"),
    ("pkg: the write enable interlock turns the write enable on instead of off", "pkg",
     "    actions:\n      - action: switch.turn_off\n        continue_on_error: true\n        target:\n          entity_id: switch.ecco_clock_dongle_gentle_charge_write_enable\n      - action: input_text.set_value\n        continue_on_error: true\n        target:\n          entity_id: input_text.ecco_gentle_last_result\n        data:\n          value: \"WRITE ENABLE TURNED OFF",
     "    actions:\n      - action: switch.turn_on\n        continue_on_error: true\n        target:\n          entity_id: switch.ecco_clock_dongle_gentle_charge_write_enable\n      - action: input_text.set_value\n        continue_on_error: true\n        target:\n          entity_id: input_text.ecco_gentle_last_result\n        data:\n          value: \"WRITE ENABLE TURNED OFF", 1,
     "exactly one place"),
    ("pkg: the write enable interlock presses START as well", "pkg",
     "      - action: input_text.set_value\n        continue_on_error: true\n        target:\n          entity_id: input_text.ecco_gentle_last_result\n        data:\n          value: \"WRITE ENABLE TURNED OFF",
     "      - action: button.press\n        target:\n          entity_id: button.ecco_clock_dongle_start_gentle_charge\n      - action: input_text.set_value\n        continue_on_error: true\n        target:\n          entity_id: input_text.ecco_gentle_last_result\n        data:\n          value: \"WRITE ENABLE TURNED OFF", 1,
     "presses exactly one button"),
    ("fw: the START button runs another script", "fw", START_BTN_BLOCK, START_BTN_BLOCK.replace("id: gentle_charge_start", "id: gentle_charge_request_end"), 1, "runs the script gentle_charge_start"),
    # --- the arm window --------------------------------------------------------------------------------------------------------------------
    ("fw: the arm window substitution is removed", "fw", '  ecco_gentle_arm_window_ms: "60000"\n', "", 1, "substitution"),
    ("fw: the arm window is shortened to 15 s (worst case 10 s is not below 7.5 s)", "fw", 'ecco_gentle_arm_window_ms: "60000"', 'ecco_gentle_arm_window_ms: "15000"', 1, "below half"),
    ("fw: the arm window is not a number", "fw", 'ecco_gentle_arm_window_ms: "60000"', 'ecco_gentle_arm_window_ms: "sixty"', 1, "substitution"),
    ("fw: START ignores the window", "fw", "<= ${ecco_gentle_arm_window_ms}UL", "<= 4294967295UL", 1, "START honours the arm only within the window"),
    ("fw: the interval no longer expires the arm", "fw", "> ${ecco_gentle_arm_window_ms}UL", "> 4294967295UL", 1, "turns the write enable off once the window"),
    ("fw: the turn-on no longer stamps", "fw", "id(gentle_arm_ms) = millis();", "/* no stamp */", 1, "stamps"),
    ("pkg: a 45 s wait between the arm and START", "pkg", START_PRESS, '          - delay: "00:00:45"\n' + START_PRESS, 1, "below half of the arm window"),
    ("pkg: the arm confirmation wait is 40 s", "pkg", ARM_WAIT_TIMEOUT, '            timeout: "00:00:40"\n', 1, "below half of the arm window"),
    ("pkg: a 20 s delay (10 + 20 = 30 s is NOT below half)", "pkg", START_PRESS, '          - delay: "00:00:20"\n' + START_PRESS, 1, "below half of the arm window"),
    ("pkg: a templated delay cannot be bounded", "pkg", START_PRESS, '          - delay: "{{ 5 }}"\n' + START_PRESS, 1, "below half of the arm window"),
    ("pkg: a wait without a timeout cannot be bounded", "pkg", ARM_WAIT_TIMEOUT, "", 1, "below half of the arm window"),
    ("pkg: the arm is no longer turned on before START", "pkg", ARM_ON, "", 1, "exactly one place"),
    # --- harmless variants must stay green (the checks are not simply refusing every change) -------------------------------------------------
    ("ok: a 15 s delay (10 + 15 = 25 s is below 30 s)", "pkg", START_PRESS, '          - delay: "00:00:15"\n' + START_PRESS, 1, None),
    ("ok: a 19 s delay (10 + 19 = 29 s is below 30 s)", "pkg", START_PRESS, '          - delay: {seconds: 19}\n' + START_PRESS, 1, None),
    ("ok: the arm confirmation wait is 25 s", "pkg", ARM_WAIT_TIMEOUT, '            timeout: "00:00:25"\n', 1, None),
    ("ok: a longer window (120 s) only loosens the bound", "fw", 'ecco_gentle_arm_window_ms: "60000"', 'ecco_gentle_arm_window_ms: "120000"', 1, None),
    ("ok: a comment is added to the package", "pkg", "# ECCO Pro - Gentle charge, Home Assistant side", "# a comment\n# ECCO Pro - Gentle charge, Home Assistant side", 1, None),
]


def mutate(text: str, old: str, new: str, count: int) -> str | None:
    """text with `old` replaced by `new`; None when `old` does not occur exactly `count` times (0 = one or more): a vacuous mutation is a failure."""
    n = text.count(old)
    if (count == 0 and n < 1) or (count and n != count):
        return None
    return text.replace(old, new)


def failing(rows) -> list[str]:
    return [label for label, ok, _d in rows if not ok]


def main() -> int:
    problems: list[str] = []
    rows = contract(FW_TEXT, PKG_TEXT)
    bad = [(label, d) for label, ok, d in rows if not ok]
    print(f"[1-5] the real firmware and the real package: {'PASS' if not bad else 'FAIL'} ({len(rows)} checks, {len(bad)} failures)")
    for label, d in bad:
        print(f"  FAIL {label} :: {d}")
        problems.append(label)
    if len(rows) < 40:
        print(f"  FAIL too few checks ran ({len(rows)}): a scan has gone blind")
        problems.append("check count")
    worst = next((d for label, _ok, d in rows if label.startswith("guarded start: the worst-case")), "")
    print(f"      arm window: {worst}")

    caught = 0
    controls = 0
    for name, side, old, new, count, expect in MUTATIONS:
        fw_text, pkg_text = FW_TEXT, PKG_TEXT
        if side == "fw":
            fw_text = mutate(FW_TEXT, old, new, count)
        else:
            pkg_text = mutate(PKG_TEXT, old, new, count)
        if fw_text is None or pkg_text is None:
            print(f"  FAIL control '{name}': its anchor does not occur the expected number of times (a vacuous mutation proves nothing)")
            problems.append("anchor " + name)
            continue
        controls += 1
        fails = failing(contract(fw_text, pkg_text))
        if expect is None:
            if fails:
                print(f"  FAIL control '{name}' must stay green but failed: {fails[:2]}")
                problems.append("false alarm " + name)
            else:
                caught += 1
        elif not fails:
            print(f"  FAIL control '{name}' was NOT caught")
            problems.append("survivor " + name)
        elif not any(expect in f for f in fails):
            print(f"  FAIL control '{name}' failed, but not on '{expect}': {fails[:2]}")
            problems.append("wrong check " + name)
        else:
            caught += 1
    print(f"[6] negative controls: {caught} of {controls} behave as required ({sum(1 for m in MUTATIONS if m[5] is not None)} must fail, "
          f"{sum(1 for m in MUTATIONS if m[5] is None)} must stay green)")

    for problem in problems:
        check(problem, False)
    print("RESULT: " + ("PASS" if not problems else f"FAIL ({len(problems)})"))
    print("NOTE: this suite proves names and shapes only (entity names and domains, the plan action's arguments, literal texts, the write surface and the\n"
          "      arm-window arithmetic of the YAML). It proves nothing about a live system: no Home Assistant, dongle or inverter was run or read, and\n"
          "      the service name, the switch read-back time and the parsing of the dongle's local-time text are still to be checked read-only after the flash.")
    if FAILURES:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
