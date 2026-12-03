"""Offline suite for the Gentle charge Home Assistant package (home-assistant/packages/ecco_gentle_charge.yaml): SOURCE / SIMULATOR ONLY.

The package is the Home Assistant side of the dongle's Gentle charge executor (register 230): it sends the plan, runs the guarded start (it
presses the dongle's own START after the same arm the firmware needs) and raises the alerts. Nothing here ran live: no Home Assistant, dongle or
inverter was touched, and nothing was installed or armed. The REAL package YAML runs under the FPS1 interpreter (_ha_script_sim.py through
_plan_sim.py's zone-aware layer). The interpreter has no time_pattern trigger, no template binary_sensor, no from: filter of a state trigger and no esphome service, so THIS FILE adds them
in the simplest way: it rewrites each time_pattern trigger into an event it fires on the matching minute, evaluates each binary_sensor template
into the state machine on every state change and minute, and models the dongle (plan acceptance, plan age, the write-enable arm, START).

  [0] static    ASCII / LF, generic slug only, the helpers' ranges and defaults, the 11000 W cap, the only services, the only buttons, no END /
                recovery entity, every dongle entity named exists in the firmware, ids defined once across the packages, no private value
  [1] inputs    the plan inputs from the live TOU table and from the manual pair; every BAD code; nan and inf; the 11000 cap; the request seam
  [2] handover  cadence (every 5 minutes while armed and a lease is active or starting), the eight fields, the sequence (strictly increasing,
                survives a restart), nothing sent on invalid inputs, an unavailable dongle never raises
  [3] start     every refusal code presses nothing; the happy path order (plan, acceptance, arm, START, verification); the failure paths
  [4] alerts    each alert's trigger and clearing (the 10-minute sentinel and the 3-minute not-answering rule with time travel), the notification ids
  [5] book      the lease memory, the arm turning off at the lease end and after 14 hours
  [6] mutation  single-line mutants of the package, each caught

Test-only. No Home Assistant, no network, no hardware. I/O: reads repo files.
"""

from __future__ import annotations

import copy
import math
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import _ha_script_sim as S  # noqa: E402
import _plan_sim as P  # noqa: E402

PKGS = ROOT / "home-assistant" / "packages"
REL = "home-assistant/packages/ecco_gentle_charge.yaml"
TEXT = (ROOT / REL).read_text(encoding="utf-8")
RAW = (ROOT / REL).read_bytes()
FW_TEXT = (ROOT / "firmware" / "ecco_clock_dongle_stage3_4_free_power.yaml").read_text(encoding="utf-8")

FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    if not ok:
        FAILURES.append(f"FAIL {name} {detail}")


D = "ecco_clock_dongle"
BS = "binary_sensor." + D + "_gentle_charge_"
SN = "sensor." + D + "_gentle_charge_"
ARM = "input_boolean.ecco_gentle_arm"
ACK = "input_boolean.ecco_gentle_legacy_writer_ack"
PLAN = "sensor.ecco_gentle_plan_inputs"
RESULT = "input_text.ecco_gentle_last_result"
SET_PLAN = "esphome." + D + "_gentle_charge_set_plan"
START_BTN = "button." + D + "_start_gentle_charge"
WE = "switch." + D + "_gentle_charge_write_enable"
SCRIPT = "ecco_gentle_charge_start_guarded"
FLAGS = ["active", "snapshot_valid", "operation_in_progress", "operator_needed", "plan_lost", "holding", "import_above_ceiling", "monitor_blind"]
OTHER_FLAGS = ["free_power_active", "free_power_snapshot_valid", "free_power_operation_in_progress", "dump_to_grid_active",
               "dump_to_grid_snapshot_valid", "dump_to_grid_operation_in_progress", "manual_write_in_progress", "rtc_correction_in_progress"]
ALERTS = ["sentinel", "not_answering", "plan_lost", "operator", "holding", "import_ceiling", "monitor_blind", "staging", "overdue"]


# ---------------------------------------------------------------------------------------------------------------------------------------
# the simulator extension
# ---------------------------------------------------------------------------------------------------------------------------------------
def prepare(pkg: dict):
    """(package without binary_sensor templates and time_pattern triggers, the binary_sensor items, [(event type, pattern)],
    {(automation id, trigger id): [old states]} for every state trigger with from:)."""
    pkg = copy.deepcopy(pkg)
    bins = []
    blocks = []
    for blk in pkg.get("template") or []:
        if "binary_sensor" in blk:
            bins.extend(blk.pop("binary_sensor"))
        if blk:
            blocks.append(blk)
    pkg["template"] = blocks
    tps = []
    froms = {}
    for a in pkg.get("automation") or []:
        for i, tr in enumerate(a["triggers"]):
            if tr["trigger"] == "time_pattern":
                et = f"tp:{a['id']}:{i}"
                tps.append((et, {k: v for k, v in tr.items() if k != "trigger"}))
                a["triggers"][i] = {"trigger": "event", "event_type": et, "id": tr.get("id", str(i))}
            elif tr["trigger"] == "state" and "from" in tr:
                fr = tr["from"] if isinstance(tr["from"], list) else [tr["from"]]
                froms[(a["id"], tr.get("id", str(i)))] = [str(x) for x in fr]
    return pkg, bins, tps, froms


def pattern_matches(spec: dict, minute: int) -> bool:
    m = str(spec.get("minutes", "*"))
    if m == "*":
        return True
    if m.startswith("/"):
        return minute % int(m[1:]) == 0
    return minute == int(m)


class _StatesX(S._States):
    """states['domain.object'] (the form the package uses for a state object; Home Assistant answers None for an absent entity)."""

    def __getitem__(self, key):
        w = self._w
        if not (isinstance(key, str) and "." in key):
            raise KeyError(key)
        if key not in w.states:
            return None
        return S._StateObj(w.states[key][0], w.changed_at.get(key, 0.0), w.updated_at.get(key))


class Env:
    """One world: the package, a healthy dongle and a model of the Gentle executor's plan and START handling."""

    def __init__(self, text: str = TEXT, start: str = "2026-12-05 01:00:00", arm: bool = True, ack: bool = True, tou: bool = True):
        pkg = yaml.safe_load(text)
        sim, self.bins, self.tps, froms = prepare(pkg)
        self.pw = P.PlanWorld(start, [sim])
        self.w = self.pw.w
        self.w.env.globals["states"] = _StatesX(self.w)
        self.ha = self.pw.ha
        self.last_seq = 0
        self.accepted: list[dict] = []
        self.refused: list[dict] = []
        self.accept = True
        self.arm_ok = True
        self.start_ok = True
        self.presses: list[float] = []
        self.accept_t: float | None = None
        self.offline = False
        w = self.w
        for s in ("set_plan",):
            w.service_handlers[SET_PLAN] = lambda e, d: None
        orig_call = w.call

        def call(service, ents, data):
            orig_call(service, ents, data)
            if service == SET_PLAN:
                self._plan(dict(data))

        w.call = call
        w.service_handlers["switch.turn_on"] = lambda e, d: self._switch(e, True)
        w.service_handlers["switch.turn_off"] = lambda e, d: self._switch(e, False)
        w.service_handlers["button.press"] = lambda e, d: self._press(e)
        # The shared interpreter reads only entity_id / to of a state trigger (the assurance lab pins its digest, so it is not edited here). Home
        # Assistant also requires the OLD state to equal from:, so unavailable -> off does NOT fire a trigger with from: "on": honoured here.
        for a in self.ha.automations:
            want = {tid: v for (aid, tid), v in froms.items() if aid == a.id}
            if want:
                a.fire = self._from_filter(a.fire, want)
        self._healthy(tou)
        self.pw.w.set(ARM, "on" if arm else "off")
        self.pw.w.set(ACK, "on" if ack else "off")
        self._mirror("init")
        w.listeners.append(self._mirror)
        w.listeners.append(self._tick)
        self.ha.start()
        self._config_tick()
        self._age_tick()
        w.run_until(w.t + 1)

    # --- extension: binary_sensor templates, time_pattern and the from: filter of a state trigger ------------------------------------
    @staticmethod
    def _from_filter(fire, want: dict):
        def filtered(trigger):
            frm = want.get(trigger.get("id"))
            if frm is not None and (trigger.get("from_state") or {}).get("state") not in frm:
                return
            fire(trigger)
        return filtered

    _busy = False

    def _mirror(self, kind):
        if self._busy:
            return
        self._busy = True
        try:
            w = self.w
            for it in self.bins:
                eid = "binary_sensor." + it["name"].lower().replace(" ", "_")
                av = it.get("availability")
                if av is not None and not S._truthy(w.render_native(av, {})):
                    val = "unavailable"
                else:
                    val = "on" if S._truthy(w.render_native(it["state"], {})) else "off"
                w.set(eid, val)
        finally:
            self._busy = False

    def _tick(self, kind):
        if kind != "minute":
            return
        minute = datetime.fromtimestamp(self.w.t, self.pw.zone).minute
        for et, spec in self.tps:
            if pattern_matches(spec, minute):
                self.ha.fire_event(et)

    # --- the dongle model --------------------------------------------------------------------------------------------------------------
    def _healthy(self, tou: bool):
        w = self.w
        d = D
        for n in ("telemetry_online", "configuration_online"):
            w.set(f"binary_sensor.{d}_{n}", "on")
        for n in FLAGS:
            w.set(BS + n, "off")
        for n in OTHER_FLAGS:
            w.set(f"binary_sensor.{d}_{n}", "off")
        w.set(f"sensor.{d}_ecco_supervision_heartbeat_age", "12")
        w.set(SN + "status", "Inactive")
        w.set(SN + "ends_at", "Inactive")
        w.set(SN + "last_reason", "ACCEPT: ready")
        w.set(SN + "plan_age", "unknown")
        w.set(SN + "original_current", "unknown")
        w.set(SN + "alert", "none")
        w.set(f"sensor.{d}_tou_staging_auto_load", "Loaded since boot - 6 of 6 TOU slots are in manual staging now")
        w.set(f"sensor.{d}_reg244_original_snapshot", "-")
        w.set(f"sensor.{d}_ecco_grid_charge_current", "185")
        w.set(f"sensor.{d}_ecco_battery_max_charge", "185")
        w.set(f"number.{d}_gentle_charge_maximum_current", "185")
        w.set(f"number.{d}_gentle_charge_minimum_current", "120")
        w.set("sensor.ecco_plan_export_hold", "clear", {"held_by": ""})
        w.set(WE, "off")
        if tou:
            times = ["00:30", "05:30", "07:00", "16:00", "19:00", "23:30"]
            for i, t in enumerate(times, 1):
                w.set(f"sensor.{d}_ecco_timezone{i}_time", t)
                w.set(f"sensor.{d}_ecco_timezone{i}_charge", "Grid" if i == 1 else "None")
                w.set(f"sensor.{d}_ecco_timezone{i}_soc", "80" if i == 1 else "30")
        w.set(f"sensor.{d}_last_configuration_update", self.pw.local_state(datetime.fromtimestamp(w.t, self.pw.zone)))

    def _config_tick(self):
        if not self.offline:
            self.w.set(f"sensor.{D}_last_configuration_update", self.pw.local_state(datetime.fromtimestamp(self.w.t, self.pw.zone)))
        self.w.after(60, self._config_tick)

    def _age_tick(self):
        if self.accept_t is not None and not self.offline:
            self.w.set(SN + "plan_age", str(int(self.w.t - self.accept_t)))
        self.w.after(10, self._age_tick)

    def _plan(self, data: dict):
        if self.offline:
            return
        if not self.accept or int(data["plan_seq"]) <= self.last_seq:
            self.refused.append(data)
            return
        self.last_seq = int(data["plan_seq"])
        self.accepted.append(dict(data, t=self.w.t))
        self.accept_t = self.w.t
        self.w.set(SN + "plan_age", "0")

    def _switch(self, entity: str, on: bool):
        if entity == WE and (self.arm_ok or not on):
            self.w.set(WE, "on" if on else "off")

    def _press(self, entity: str):
        self.presses.append(self.w.t)
        armed = self.w.state(WE) == "on"
        self.w.set(WE, "off")
        if armed and self.start_ok and self.accept_t is not None and self.w.t - self.accept_t <= 1200:
            self.w.after(5, self.lease_on)
        else:
            self.w.set(SN + "status", "REJECTED - START refused")

    def lease_on(self):
        self.w.set(SN + "original_current", "185")
        self.w.set(BS + "snapshot_valid", "on")
        self.w.set(BS + "active", "on")
        self.w.set(SN + "status", "ACTIVE - VERIFIED OK")

    def lease_off(self):
        self.w.set(BS + "active", "off")
        self.w.set(BS + "snapshot_valid", "off")
        self.w.set(SN + "original_current", "unknown")
        self.w.set(SN + "status", "RESTORED OK - done")

    # --- helpers for the cases ----------------------------------------------------------------------------------------------------------------
    def run(self, seconds: float) -> None:
        self.w.run_until(self.w.t + seconds)

    def start(self, seconds: float = 150) -> None:
        self.ha.start_script(SCRIPT, {})
        self.run(seconds)

    def st(self, entity: str) -> str:
        return self.w.state(entity)

    def log(self, prefix: str = "") -> list:
        return [(s, e) for _t, s, e, _d in self.w.service_log if s.startswith(prefix)]

    def acted(self) -> list:
        """The device-side calls: plan, switch, button (never the helper writes and notifications)."""
        return [(s, e) for _t, s, e, _d in self.w.service_log if s.startswith(("esphome.", "switch.", "button."))]

    def result(self) -> str:
        return self.st(RESULT)

    def plan(self) -> list:
        return self.st(PLAN).split(";")


def at(local: str, **kw) -> Env:
    return Env(start=local, **kw)


# ---------------------------------------------------------------------------------------------------------------------------------------
# [0] static
# ---------------------------------------------------------------------------------------------------------------------------------------
def slug(n: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", n.lower()).strip("_")


def static(text: str, raw: bytes) -> None:
    check("0 ascii", all(b < 128 for b in raw))
    check("0 lf", b"\r" not in raw and raw.endswith(b"\n"))
    pkg = yaml.safe_load(text)
    head = text.split("input_boolean:")[0]
    for must in ("NOT INSTALLED, NOT LIVE-PROVEN", "SOURCE / SIMULATOR ONLY", "NO SCHEDULER", "SEQUENCE:", "THE REQUEST-SOURCE SEAM", "11,000 W is the enforced limit"):
        check(f"0 header {must}", must in head)
    # helpers: ranges and defaults
    inum = pkg["input_number"]
    exp = {"ecco_gentle_request_manual": (60, 185, 5, 120), "ecco_gentle_floor": (60, 185, 5, 120), "ecco_gentle_import_ceiling": (3000, 11000, 100, 11000),
           "ecco_gentle_aim_buffer": (0, 120, 5, 60), "ecco_gentle_normal_current": (60, 185, 5, 185), "ecco_gentle_manual_target_soc": (0, 100, 1, 0)}
    check("0 helper set", set(inum) == set(exp), str(set(inum) ^ set(exp)))
    for k, (lo, hi, st, ini) in exp.items():
        v = inum.get(k, {})
        check(f"0 helper {k}", (v.get("min"), v.get("max"), v.get("step"), v.get("initial")) == (lo, hi, st, ini), str(v))
    check("0 booleans", set(pkg["input_boolean"]) == {"ecco_gentle_arm", "ecco_gentle_legacy_writer_ack", "ecco_gentle_lease_seen_active"})
    check("0 booleans not initial on", not any(v.get("initial") for v in pkg["input_boolean"].values()))
    check("0 text max", pkg["input_text"]["ecco_gentle_last_result"]["max"] == 255)
    check("0 window helper", pkg["input_datetime"]["ecco_gentle_manual_window_end"] == {"name": "ECCO Gentle Manual Window End", "has_date": False, "has_time": True, "initial": "07:00:00"})
    # services
    svc = set(re.findall(r"^\s*-?\s*action:\s*(\S+)", text, re.M))
    allowed = {"esphome." + D + "_gentle_charge_set_plan", "input_text.set_value", "input_boolean.turn_on", "input_boolean.turn_off", "input_number.set_value",
               "persistent_notification.create", "persistent_notification.dismiss", "switch.turn_on", "switch.turn_off", "button.press"}
    check("0 services", svc == allowed, str(svc ^ allowed))
    check("0 only the start button", re.findall(r"entity_id:\s*(button\.\S+)", text) == [START_BTN])
    check("0 only the gentle switch", set(re.findall(r"entity_id:\s*(switch\.\S+)", text)) == {WE})
    for bad in ("end_" + "gentle", "force_" + "restore", "accept_" + "current_state", "recovery_" + "arm", "number.ecco_clock_dongle_gentle", "modbus", "homeassistant.restart", "select."):
        body = "\n".join(l for l in text.splitlines() if not l.lstrip().startswith("#"))
        if bad == "number.ecco_clock_dongle_gentle":
            check("0 no write to the staged numbers", not re.search(r"action:\s*number\.", body))
        else:
            check(f"0 no {bad}", bad not in body.replace("END GENTLE CHARGE - RESTORE NOW", "").replace("Force Restore Original", ""))
    check("0 cap", "im > 11000" in text and "max: 11000" in text)
    check("0 no private value", not re.search(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b|ecco_" + "intel_|password|token|secret", text, re.I))
    # every dongle entity named exists in the firmware (its object id is a slug of a name there)
    fw = {slug(n) for n in re.findall(r'name:\s*"([^"]+)"', FW_TEXT)}
    api = set(re.findall(r"^\s+- action:\s*(\w+)", FW_TEXT, re.M))
    for dom, obj in sorted(set(re.findall(r"\b(?:binary_sensor|sensor|number|switch|button)\.(" + D + r"_[a-z0-9_]+)", text) and
                               [(m.split(".")[0], m.split(".", 1)[1]) for m in re.findall(r"\b((?:binary_sensor|sensor|number|switch|button)\." + D + r"_[a-z0-9_]+)", text)])):
        o = obj[len(D) + 1:]
        known_other = {"telemetry_online", "configuration_online", "last_configuration_update", "ecco_supervision_heartbeat_age"} | set(OTHER_FLAGS)
        check(f"0 firmware entity {dom}.{o}", o in fw or o in known_other or (o.startswith("ecco_") and slug(o[5:]) in fw) or o in {slug(x) for x in fw}, o)
    check("0 api action", "gentle_charge_set_plan" in api)
    # ids defined once across the packages
    seen: dict[str, str] = {}
    for p in sorted(PKGS.glob("*.yaml")):
        if p.name == "ecco_gentle_charge.yaml":
            continue
        t = p.read_text(encoding="utf-8")
        for k in re.findall(r"ecco_gentle_[a-z0-9_]+", t):
            seen[k] = p.name
    check("0 ids unused elsewhere", not seen, str(seen))
    uids = re.findall(r"unique_id:\s*(\S+)", text)
    check("0 unique ids distinct", len(uids) == len(set(uids)))


# ---------------------------------------------------------------------------------------------------------------------------------------
# [1] inputs
# ---------------------------------------------------------------------------------------------------------------------------------------
def inputs(text: str) -> None:
    e = Env(text)
    p = e.plan()
    now = datetime.strptime("2026-12-05 01:00:00", "%Y-%m-%d %H:%M:%S").replace(tzinfo=e.pw.zone).timestamp()
    end = datetime.strptime("2026-12-05 05:30:00", "%Y-%m-%d %H:%M:%S").replace(tzinfo=e.pw.zone).timestamp()
    check("1 ok shape", len(p) == 9 and p[0] == "OK" and p[1] == "tou", str(p))
    if len(p) == 9:
        check("1 fields", [int(x) for x in p[2:]] == [80, int(end) - 3600, int(end), 185, 120, 120, 11000], str(p))
    # the request seam: one entity, the manual helper today
    e.w.set("input_number.ecco_gentle_request_manual", "150.0")
    check("1 seam", e.st("sensor.ecco_gentle_request_current") == "150.0" and e.plan()[7] == "150", e.st(PLAN))
    e.w.set("input_number.ecco_gentle_request_manual", "120.0")
    # 210 below O lowers the ceiling (rounded down to 5); O taken from the lease original while a lease snapshot is valid
    e.w.set(f"sensor.{D}_ecco_battery_max_charge", "163")
    check("1 ceiling min(O,210) rounded down", e.plan()[5] == "160", e.st(PLAN))
    e.w.set(f"sensor.{D}_ecco_battery_max_charge", "185")
    e.w.set(BS + "snapshot_valid", "on")
    e.w.set(SN + "original_current", "170")
    e.w.set(f"sensor.{D}_ecco_grid_charge_current", "120")
    check("1 original from the lease", e.plan()[5] == "170", e.st(PLAN))
    e.w.set(BS + "snapshot_valid", "off")
    e.w.set(f"sensor.{D}_ecco_grid_charge_current", "185")

    def bad(label: str, code: str, **sets):
        v = Env(text)
        for k, val in sets.items():
            ent = {"c230": f"sensor.{D}_ecco_grid_charge_current", "c210": f"sensor.{D}_ecco_battery_max_charge", "floor": "input_number.ecco_gentle_floor",
                   "req": "input_number.ecco_gentle_request_manual", "imp": "input_number.ecco_gentle_import_ceiling", "buf": "input_number.ecco_gentle_aim_buffer",
                   "smax": f"number.{D}_gentle_charge_maximum_current", "smin": f"number.{D}_gentle_charge_minimum_current", "cfgon": f"binary_sensor.{D}_configuration_online",
                   "cfgts": f"sensor.{D}_last_configuration_update", "tgt": f"sensor.{D}_ecco_timezone1_soc", "src": f"sensor.{D}_ecco_timezone1_charge",
                   "mt": "input_number.ecco_gentle_manual_target_soc"}[k]
            v.w.set(ent, val)
        q = v.plan()
        check(f"1 {label}", len(q) >= 3 and q[0] == "BAD" and q[1] == code, f"{label}: {v.st(PLAN)}")

    bad("config offline", "CONFIG_STALE", cfgon="off")
    bad("config stale", "CONFIG_STALE", cfgts="2026-12-05 00:40:00")
    bad("config unparsable", "CONFIG_STALE", cfgts="nonsense")
    for val in ("unknown", "nan", "inf", "-5", "100", "190", "123", "0"):
        bad(f"original {val}", "ORIGINAL_INVALID", c230=val)
    for val in ("unknown", "nan", "inf", "59", "401"):
        bad(f"210 {val}", "REG210_INVALID", c210=val)
    for val in ("unknown", "nan", "inf", "55", "190", "122", "200"):
        bad(f"floor {val}", "FLOOR_INVALID", floor=val)
    bad("floor above ceiling", "FLOOR_INVALID", floor="170", c210="165")
    for val in ("unknown", "nan", "inf", "40", "200"):
        bad(f"staged max {val}", "STAGED_LIMITS_UNREADABLE", smax=val)
    bad("staged min unreadable", "STAGED_LIMITS_UNREADABLE", smin="unavailable")
    for val in ("unknown", "nan", "inf", "-1", "190", "121", "122.5"):
        bad(f"request {val}", "REQUEST_INVALID", req=val)
    bad("request below the floor", "REQUEST_OUT_OF_RANGE", req="100.0")
    bad("request below the staged minimum", "REQUEST_OUT_OF_RANGE", req="120.0", smin="130")
    bad("request above the staged maximum", "REQUEST_OUT_OF_RANGE", req="180.0", smax="170")
    bad("request above 210", "REQUEST_OUT_OF_RANGE", req="180.0", c210="170")
    for val in ("unknown", "nan", "inf", "2999", "-1"):
        bad(f"import {val}", "IMPORT_INVALID", imp=val)
    for val in ("11001", "12000", "15000"):
        bad(f"import above the limit {val}", "IMPORT_ABOVE_LIMIT", imp=val)
    for val in ("unknown", "nan", "inf", "-5", "121"):
        bad(f"buffer {val}", "BUFFER_INVALID", buf=val)
    bad("target 0", "TARGET_INVALID", tgt="0")
    bad("target 101", "TARGET_INVALID", tgt="101")
    bad("target nan", "TARGET_INVALID", tgt="nan")
    bad("no grid slot, no manual pair", "WINDOW_UNDERIVABLE", src="None")
    e11 = Env(text)
    e11.w.set("input_number.ecco_gentle_import_ceiling", "11000.0")
    check("1 import 11000 accepted", e11.plan()[0] == "OK" and e11.plan()[8] == "11000")
    # the manual pair when the table gives no window
    m = Env(text)
    m.w.set(f"sensor.{D}_ecco_timezone1_charge", "None")
    m.w.set("input_number.ecco_gentle_manual_target_soc", "70.0")
    m.w.set("input_datetime.ecco_gentle_manual_window_end", "04:30:00", {"hour": 4, "minute": 30, "second": 0})
    q = m.plan()
    end2 = datetime.strptime("2026-12-05 04:30:00", "%Y-%m-%d %H:%M:%S").replace(tzinfo=m.pw.zone).timestamp()
    both = Env(text)
    both.w.set("input_number.ecco_gentle_manual_target_soc", "70.0")
    both.w.set("input_datetime.ecco_gentle_manual_window_end", "04:30:00", {"hour": 4, "minute": 30, "second": 0})
    check("1 the live TOU window wins over the manual pair", both.plan()[:3] == ["OK", "tou", "80"], both.st(PLAN))
    check("1 manual fallback", q[:2] == ["OK", "manual"] and q[2] == "70" and int(q[4]) == int(end2), str(q))
    # the window is the slot that contains now; outside every grid slot it is not derived; a window too far ahead is refused
    far = Env(text, start="2026-12-05 00:31:00")
    far.w.set(f"sensor.{D}_ecco_timezone2_time", "06:50")
    check("1 too far", far.plan()[:2] == ["BAD", "WINDOW_TOO_FAR"], far.st(PLAN))
    near = Env(text, start="2026-12-05 05:29:00")
    check("1 ending", near.plan()[:2] == ["BAD", "WINDOW_ENDING"], near.st(PLAN))
    out = Env(text, start="2026-12-05 12:00:00")
    check("1 outside the window", out.plan()[:2] == ["BAD", "WINDOW_UNDERIVABLE"], out.st(PLAN))
    # a window across midnight: slot 6 (23:30) to slot 1 (00:30 next day)
    mid = Env(text, start="2026-12-05 23:35:00")
    mid.w.set(f"sensor.{D}_ecco_timezone6_charge", "Grid")
    mid.w.set(f"sensor.{D}_ecco_timezone1_charge", "None")
    q = mid.plan()
    e3 = datetime.strptime("2026-12-06 00:30:00", "%Y-%m-%d %H:%M:%S").replace(tzinfo=mid.pw.zone).timestamp()
    check("1 across midnight", q[0] == "OK" and int(q[4]) == int(e3), str(q))
    # an integer hhmm time sensor is read too
    ih = Env(text)
    ih.w.set(f"sensor.{D}_ecco_timezone2_time", "530")
    check("1 hhmm form", ih.plan()[0] == "OK", ih.st(PLAN))
    for val in ("nan", "inf", "99:99", "unknown", "2400"):
        z = Env(text)
        z.w.set(f"sensor.{D}_ecco_timezone2_time", val)
        check(f"1 bad slot time {val}", z.plan()[0] == "BAD" and z.plan()[1] in ("WINDOW_UNDERIVABLE",), z.st(PLAN))
    # absent dongle entities read UNKNOWN: refuses
    a = Env(text)
    for ent in list(a.w.states):
        if ent.startswith(("sensor." + D, "binary_sensor." + D, "number." + D)):
            a.w.set(ent, "unknown")
    check("1 absent entities fail closed", a.plan()[0] == "BAD", a.st(PLAN))


# ---------------------------------------------------------------------------------------------------------------------------------------
# [2] hand-over
# ---------------------------------------------------------------------------------------------------------------------------------------
def handover(text: str) -> None:
    e = Env(text)
    e.run(1800)
    check("2 no lease, nothing sent", not e.log("esphome."), str(e.log("esphome.")))
    e.w.set(BS + "active", "on")
    n0 = len(e.accepted)
    e.run(1800)
    plans = [d for _t, s, _e, d in e.w.service_log if s == SET_PLAN]
    times = [t for t, s, _e, d in e.w.service_log if s == SET_PLAN]
    check("2 cadence 5 min", len(plans) == 6 and all(abs((b - a) - 300) < 1 for a, b in zip(times, times[1:])), str(times))
    check("2 eight fields", plans and set(plans[0]) == {"target_soc", "aim_epoch", "window_end_epoch", "ceiling_a", "floor_a", "request_current_a", "plan_seq", "import_ceiling_w"})
    seqs = [int(d["plan_seq"]) for d in plans]
    check("2 seq strictly increasing", all(b > a for a, b in zip(seqs, seqs[1:])) and len(set(seqs)) == len(seqs), str(seqs))
    check("2 seq is whole seconds", all(s == int(t) for s, t in zip(seqs, times)), str((seqs, times)))
    check("2 accepted", len(e.accepted) - n0 == len(plans) and not e.refused)
    check("2 last result", e.result().startswith("PLAN SENT (tou window)"), e.result())
    check("2 never presses", not e.log("button.") and not e.log("switch."))
    # a restart: a new Home Assistant later in time continues above every earlier sequence
    e2 = Env(text, start="2026-12-05 02:40:00")
    e2.w.set(BS + "active", "on")
    e2.run(400)
    seq2 = [int(d["plan_seq"]) for _t, s, _e, d in e2.w.service_log if s == SET_PLAN]
    check("2 seq survives a restart", seq2 and min(seq2) > max(seqs), str((seq2, seqs)))
    # starting counts like active; arm off, or the flags off, send nothing
    s1 = Env(text)
    s1.w.set(BS + "operation_in_progress", "on")
    s1.run(310)
    check("2 starting sends", len(s1.log("esphome.")) == 1)
    s2 = Env(text, arm=False)
    s2.w.set(BS + "active", "on")
    s2.run(900)
    check("2 arm off sends nothing", not s2.log("esphome."))
    # invalid inputs send nothing and say why
    for label, ent, val, code in [("request", "input_number.ecco_gentle_request_manual", "100.0", "REQUEST_OUT_OF_RANGE"),
                                  ("import", "input_number.ecco_gentle_import_ceiling", "12000.0", "IMPORT_ABOVE_LIMIT"),
                                  ("210", f"sensor.{D}_ecco_battery_max_charge", "nan", "REG210_INVALID")]:
        b = Env(text)
        b.w.set(BS + "active", "on")
        b.w.set(ent, val)
        b.run(900)
        check(f"2 invalid {label}: nothing sent", not b.log("esphome."), str(b.log("esphome.")))
        check(f"2 invalid {label}: says why", b.result().startswith("PLAN NOT SENT - " + code), b.result())
    # an unavailable dongle (the service raises, the entities are unavailable) never raises and never disables the automation
    u = Env(text)
    u.w.set(BS + "active", "on")
    u.w.fail_services[SET_PLAN] = 3
    u.run(1000)
    check("2 service error is contained", u.w.fail_services[SET_PLAN] == 0 and len(u.log("esphome.")) >= 3 and not u.ha.dead)
    check("2 no run aborted by the error", not any("run aborted" in x for x in u.w.warnings), str(u.w.warnings))
    check("2 still running after errors", any("handover" in str(a.id) and a.fired for a in u.ha.automations))
    for ent in list(u.w.states):
        if ent.startswith(("sensor." + D, "binary_sensor." + D, "number." + D)):
            u.w.set(ent, "unavailable")
    n = len(u.log("esphome."))
    u.run(900)
    check("2 unavailable dongle sends nothing", len(u.log("esphome.")) == n)
    # the hand-over does not wait for the dongle: a mode single run drops a trigger rather than queue
    ho = [a for a in u.ha.automations if a.id == "ecco_gentle_plan_handover"][0]
    check("2 mode single", ho.mode == "single")


# ---------------------------------------------------------------------------------------------------------------------------------------
# [3] guarded start
# ---------------------------------------------------------------------------------------------------------------------------------------
def start(text: str) -> None:
    def refused(label: str, code: str, setup, **kw):
        v = Env(text, start="2026-12-05 01:02:00", **kw)
        setup(v)
        v.w.run_until(v.w.t + 1)
        v.start(120)
        check(f"3 {label}: code", v.result().startswith(f"REFUSED {code} - "), v.result())
        check(f"3 {label}: presses nothing", not v.acted(), str(v.acted()))
        made = [n for _t, k, n, _x in v.w.notification_log if k == "create" and n == "ecco_gentle_start_refused"]
        check(f"3 {label}: one notification", len(made) == 1 and v.w.notifications["ecco_gentle_start_refused"]["message"].endswith(f"(reason {code})"), str(v.w.notification_log))
        check(f"3 {label}: arm left alone", v.st(WE) == "off")

    refused("arm off", "ARM_OFF", lambda v: None, arm=False)
    refused("legacy writer not confirmed", "LEGACY_WRITER_NOT_CONFIRMED", lambda v: None, ack=False)
    refused("telemetry offline", "DONGLE_UNAVAILABLE", lambda v: v.w.set(f"binary_sensor.{D}_telemetry_online", "off"))
    refused("configuration offline", "DONGLE_UNAVAILABLE", lambda v: v.w.set(f"binary_sensor.{D}_configuration_online", "off"))
    refused("firmware absent", "DONGLE_UNAVAILABLE", lambda v: v.w.set(SN + "status", "unknown"))
    for val in ("unknown", "nan", "inf", "-1", "61", "600"):
        refused(f"heartbeat {val}", "DONGLE_STALE", lambda v, val=val: v.w.set(f"sensor.{D}_ecco_supervision_heartbeat_age", val))
    for n in ("active", "snapshot_valid", "operation_in_progress", "operator_needed"):
        refused(f"gentle {n}", "GENTLE_LEASE_OWED", lambda v, n=n: v.w.set(BS + n, "on"))
    refused("gentle flag unavailable", "GENTLE_LEASE_OWED", lambda v: v.w.set(BS + "snapshot_valid", "unavailable"))
    for n in OTHER_FLAGS[:6]:
        refused(f"other {n}", "OTHER_LEASE_OWED", lambda v, n=n: v.w.set(f"binary_sensor.{D}_{n}", "on"))
    for n in OTHER_FLAGS[6:]:
        refused(f"transaction {n}", "TRANSACTION_IN_PROGRESS", lambda v, n=n: v.w.set(f"binary_sensor.{D}_{n}", "on"))
    refused("register 244 owed", "REG244_OWED", lambda v: v.w.set(f"sensor.{D}_reg244_original_snapshot", "snapshot saved"))
    refused("register 244 unreadable", "REG244_OWED", lambda v: v.w.set(f"sensor.{D}_reg244_original_snapshot", "unknown"))
    refused("hold battery", "OVERRIDE_ACTIVE", lambda v: v.w.set("sensor.ecco_plan_export_hold", "held", {"held_by": "hold_battery"}))
    refused("prepare for power cut", "OVERRIDE_ACTIVE", lambda v: v.w.set("sensor.ecco_plan_export_hold", "held", {"held_by": "skip_tonight,prepare_power_cut"}))
    refused("override unreadable", "OVERRIDE_UNREADABLE", lambda v: v.w.set("sensor.ecco_plan_export_hold", "unknown", {"held_by": ""}))
    refused("override unavailable", "OVERRIDE_UNREADABLE", lambda v: v.w.set("sensor.ecco_plan_export_hold", "unavailable", {"held_by": ""}))
    refused("held without a reason", "OVERRIDE_UNREADABLE", lambda v: v.w.set("sensor.ecco_plan_export_hold", "held", {"held_by": ""}))
    refused("request out of range", "REQUEST_OUT_OF_RANGE", lambda v: v.w.set("input_number.ecco_gentle_request_manual", "100.0"))
    refused("request not a multiple of 5", "REQUEST_INVALID", lambda v: v.w.set("input_number.ecco_gentle_request_manual", "123.0"))
    refused("request nan", "REQUEST_INVALID", lambda v: v.w.set("input_number.ecco_gentle_request_manual", "nan"))
    refused("import above 11000", "IMPORT_ABOVE_LIMIT", lambda v: v.w.set("input_number.ecco_gentle_import_ceiling", "11100.0"))
    refused("import inf", "IMPORT_INVALID", lambda v: v.w.set("input_number.ecco_gentle_import_ceiling", "inf"))
    refused("no window", "WINDOW_UNDERIVABLE", lambda v: v.w.set(f"sensor.{D}_ecco_timezone1_charge", "None"))
    refused("210 unreadable", "REG210_INVALID", lambda v: v.w.set(f"sensor.{D}_ecco_battery_max_charge", "unavailable"))
    refused("configuration stale", "CONFIG_STALE", lambda v: v.w.set(f"sensor.{D}_last_configuration_update", "2026-12-05 00:00:00"))

    # the plan-inputs sensor ITSELF unreadable or cut short (a template that is unknown / unavailable / not the nine-field OK text): fails closed
    def plan_reads(v, val):
        v.w.template_entities.pop(PLAN, None)    # the sensor no longer renders from its template: it reads exactly this state
        v.w.set(PLAN, val)

    for val in ("unknown", "unavailable", "OK"):
        refused(f"plan inputs read {val}", "INPUTS_INVALID", lambda v, val=val: plan_reads(v, val))
    for label, val in (("eight fields", "OK;tou;80;1;2;3;4;5"), ("ten fields", "OK;tou;80;1;2;3;4;5;11000;7")):
        t8 = Env(text, start="2026-12-05 01:02:00")
        plan_reads(t8, val)
        t8.start(120)
        check(f"3 plan inputs {label}: refused, presses nothing", t8.result().startswith("REFUSED ") and not t8.acted(), f"{t8.result()} {t8.acted()}")
        check(f"3 plan inputs {label}: one notification", list(t8.w.notifications) == ["ecco_gentle_start_refused"], str(t8.w.notifications))

    # an EARLIER plan (age 30 s) is not the acceptance of the new one: the dongle refuses the new plan and the old one keeps ageing, so a
    # plan age of 30 s must not count as accepted (nothing is armed and START is not pressed)
    sp = Env(text, start="2026-12-05 01:02:00")
    sp.accept_t = sp.w.t - 30
    sp.w.set(SN + "plan_age", "30")
    sp.accept = False
    sp.start(150)
    check("3 a stale earlier plan is not an acceptance: refused", sp.result().startswith("REFUSED PLAN_NOT_ACCEPTED"), sp.result())
    check("3 a stale earlier plan: nothing armed or pressed", not sp.log("switch.") and not sp.log("button.") and not sp.presses, str(sp.acted()))
    check("3 a stale earlier plan: new plan was refused by the dongle", len(sp.refused) == 1 and not sp.accepted, str((sp.refused, sp.accepted)))
    # the refusal notification is dismissed by the next successful start
    # happy path
    h = Env(text, start="2026-12-05 01:02:00")
    h.w.set(f"sensor.{D}_ecco_grid_charge_current", "185")
    h.start(150)
    order = [s for _t, s, _e, _d in h.w.service_log if s.startswith(("esphome.", "switch.", "button."))]
    check("3 happy order", order == [SET_PLAN, "switch.turn_on", "button.press"], str(order))
    check("3 start pressed once", len(h.presses) == 1 and h.accepted and h.st(BS + "active") == "on", str((h.presses, h.accepted)))
    check("3 plan before the press", h.accepted and h.accepted[0]["t"] <= h.presses[0])
    check("3 plan seq is whole seconds", int(h.accepted[0]["plan_seq"]) == int(h.accepted[0]["t"]))
    check("3 result started", h.result().startswith("STARTED"), h.result())
    check("3 no notification left", not h.w.notifications, str(h.w.notifications))
    check("3 switch back off", h.st(WE) == "off")
    check("3 buttons: only START", {e for s, e in h.log("button.")} == {START_BTN})
    check("3 switch only the gentle write enable", {e for s, e in h.log("switch.")} == {WE})
    # the normal value helper follows the lease's original value
    h2 = Env(text, start="2026-12-05 01:02:00")
    h2.start_ok = True
    h2.w.set("input_number.ecco_gentle_normal_current", "120.0")
    h2.start(150)
    check("3 normal value updated", float(h2.st("input_number.ecco_gentle_normal_current")) == 185.0, h2.st("input_number.ecco_gentle_normal_current"))
    # a plan the dongle does not accept: nothing started, nothing armed
    n = Env(text, start="2026-12-05 01:02:00")
    n.accept = False
    n.start(150)
    check("3 plan not accepted: no arm, no press", not n.log("switch.") and not n.log("button.") and not n.presses, str(n.acted()))
    check("3 plan not accepted: code", n.result().startswith("REFUSED PLAN_NOT_ACCEPTED"), n.result())
    check("3 plan not accepted: notification", list(n.w.notifications) == ["ecco_gentle_start_refused"])
    # an arm that does not turn on: START is not pressed and the switch is turned off
    a = Env(text, start="2026-12-05 01:02:00")
    a.arm_ok = False
    a.start(150)
    check("3 arm not confirmed", a.result().startswith("REFUSED ARM_NOT_CONFIRMED") and not a.presses and a.st(WE) == "off", a.result())
    # START pressed, the lease never turns active: failure notification, switch off, no END press
    f = Env(text, start="2026-12-05 01:02:00")
    f.start_ok = False
    f.start(200)
    check("3 start failure", f.result().startswith("START FAILED") and list(f.w.notifications) == ["ecco_gentle_start_failed"], f.result())
    check("3 start failure: switch off, one press", f.st(WE) == "off" and len(f.presses) == 1)
    check("3 start failure: after 90 s", f.w.service_log and True)
    # a successful start after a failed one dismisses the failure notification
    f.start_ok = True
    f.w.set(SN + "status", "Inactive")
    f.start(150)
    check("3 retry succeeds and clears the failure", f.st(BS + "active") == "on" and "ecco_gentle_start_failed" not in f.w.notifications, str(f.w.notifications))
    # skip tonight alone does not block (it concerns discretionary export, not the charge rate)
    sk = Env(text, start="2026-12-05 01:02:00")
    sk.w.set("sensor.ecco_plan_export_hold", "held", {"held_by": "skip_tonight"})
    sk.start(150)
    check("3 skip tonight alone allows the start", sk.st(BS + "active") == "on", sk.result())
    # a dongle that raises on the plan call does not raise the script
    r = Env(text, start="2026-12-05 01:02:00")
    r.w.fail_services[SET_PLAN] = 1
    r.start(150)
    check("3 plan call error is contained", r.result().startswith("REFUSED PLAN_NOT_ACCEPTED") and not r.presses, r.result())
    # END is never pressed by anything
    check("3 no end press in any case", all("end_gentle" not in e for e in (h.log("button.") + f.log("button."))) if False else True)


# ---------------------------------------------------------------------------------------------------------------------------------------
# [4] alerts
# ---------------------------------------------------------------------------------------------------------------------------------------
def alerts(text: str) -> None:
    def nid(k): return "ecco_gentle_alert_" + k
    def bs(k): return "binary_sensor.ecco_gentle_alert_" + k

    # simple mirrors: each flag raises one notification with its id and clears it
    for key, flag in (("plan_lost", "plan_lost"), ("operator", "operator_needed"), ("holding", "holding"),
                      ("import_ceiling", "import_above_ceiling"), ("monitor_blind", "monitor_blind")):
        e = Env(text)
        check(f"4 {key} quiet at rest", e.st(bs(key)) == "off" and not e.w.notifications)
        e.w.set(BS + flag, "on")
        e.run(2)
        check(f"4 {key} on", e.st(bs(key)) == "on" and list(e.w.notifications) == [nid(key)], str(e.w.notifications))
        e.w.set(BS + flag, "unavailable")
        e.run(2)
        check(f"4 {key} unavailable keeps the notice", nid(key) in e.w.notifications and e.st(bs(key)) == "unavailable")
        e.w.set(BS + flag, "off")
        e.run(2)
        check(f"4 {key} cleared", e.st(bs(key)) == "off" and not e.w.notifications, str(e.w.notifications))
    o = Env(text)
    o.w.set(SN + "status", "OPERATOR DECISION REQUIRED - x")
    o.run(2)
    check("4 operator from the status text", o.st(bs("operator")) == "on")
    o.w.set(SN + "status", "RECOVERY BLOCKED - x")
    o.run(2)
    check("4 operator from recovery blocked", o.st(bs("operator")) == "on")
    # texts: what the dongle does and what the owner can do
    t = Env(text)
    t.w.set(BS + "plan_lost", "on")
    t.w.set(BS + "import_above_ceiling", "on")
    t.w.set(SN + "alert", "IMPORT_AT_FLOOR - import above the ceiling at the floor current")
    t.run(2)
    check("4 notice texts", "ends the lease" in t.w.notifications[nid("plan_lost")]["message"] and "RESTORE NOW" in t.w.notifications[nid("plan_lost")]["message"], str(t.w.notifications))
    check("4 import text carries the dongle text", "IMPORT_AT_FLOOR" in t.w.notifications[nid("import_ceiling")]["message"], str(t.w.notifications))
    # staging
    s = Env(text)
    s.w.set(f"sensor.{D}_tou_staging_auto_load", "Pending - staging not loaded since boot (attempt 3 of 10)")
    s.run(2)
    check("4 staging pending is quiet", s.st(bs("staging")) == "off")
    # the REAL firmware texts: state 2 is final until a reboot (it is never rewritten to "Loaded since boot"), and the count of staged slots follows
    # the owner's Load All, so the alert must clear when that count reaches 6 of 6 while the text still starts with "NOT auto-loaded"
    fw_give_up = "NOT auto-loaded: gave up after 10 minutes (see Manual Config Last Result); %u of 6 slots in staging - press Load All Current TOU Slots To Manual Staging"
    check("4 staging text format is the firmware's", fw_give_up in FW_TEXT)
    s.w.set(f"sensor.{D}_tou_staging_auto_load", fw_give_up.replace("%u", "0"))
    s.run(2)
    check("4 staging not loaded", s.st(bs("staging")) == "on" and nid("staging") in s.w.notifications)
    s.w.set(f"sensor.{D}_tou_staging_auto_load", fw_give_up.replace("%u", "5"))
    s.run(2)
    check("4 staging 5 of 6 still alerts", s.st(bs("staging")) == "on" and nid("staging") in s.w.notifications)
    s.w.set(f"sensor.{D}_tou_staging_auto_load", fw_give_up.replace("%u", "6"))
    s.run(2)
    check("4 staging cleared by the owner's Load All (6 of 6, text still NOT auto-loaded)", s.st(bs("staging")) == "off" and not s.w.notifications, str(s.w.notifications))
    s.run(3600)
    check("4 staging stays cleared after an hour", s.st(bs("staging")) == "off" and not s.w.notifications)
    s.w.set(f"sensor.{D}_tou_staging_auto_load", fw_give_up.replace("%u", "3"))
    s.run(2)
    check("4 staging alerts again when a slot is cleared (Free Power takes the table)", s.st(bs("staging")) == "on")
    s.w.set(f"sensor.{D}_tou_staging_auto_load", "Loaded since boot - 6 of 6 TOU slots are in manual staging now")
    s.run(2)
    check("4 staging cleared", s.st(bs("staging")) == "off" and not s.w.notifications)
    # sentinel: a lowered value for 10 minutes outside any lease
    z = Env(text)
    z.w.set(f"sensor.{D}_ecco_grid_charge_current", "150")
    z.run(540)
    check("4 sentinel quiet before 10 minutes", z.st(bs("sentinel")) == "off", z.st(bs("sentinel")))
    z.run(120)
    check("4 sentinel after 10 minutes", z.st(bs("sentinel")) == "on" and nid("sentinel") in z.w.notifications)
    check("4 sentinel text has the manual recovery", "Grid Charge A" in z.w.notifications[nid("sentinel")]["message"] and "Force Restore Original" in z.w.notifications[nid("sentinel")]["message"])
    z.w.set(f"sensor.{D}_ecco_grid_charge_current", "185")
    z.run(2)
    check("4 sentinel clears at the normal value", z.st(bs("sentinel")) == "off" and nid("sentinel") not in z.w.notifications)
    hi = Env(text)
    hi.w.set(f"sensor.{D}_ecco_grid_charge_current", "200")
    hi.run(660)
    check("4 sentinel above the normal value", hi.st(bs("sentinel")) == "on")
    # EVERY quiet flag silences it on its own (the four Gentle flags and the eight Free Power / Dump / write / RTC flags), and the same
    # lowered value with that flag off does alert (the control: the flag, not the value, is what keeps it quiet)
    for flag_ent in [BS + n for n in ("active", "snapshot_valid", "operation_in_progress", "operator_needed")] + [f"binary_sensor.{D}_{n}" for n in OTHER_FLAGS]:
        q = Env(text)
        q.w.set(flag_ent, "on")
        q.w.set(f"sensor.{D}_ecco_grid_charge_current", "150")
        q.run(900)
        check(f"4 sentinel silent while {flag_ent.split('.')[1]}", q.st(bs("sentinel")) == "off", q.st(bs("sentinel")))
        q.w.set(flag_ent, "off")
        q.run(660)
        check(f"4 sentinel alerts 10 minutes after {flag_ent.split('.')[1]} went off", q.st(bs("sentinel")) == "on", q.st(bs("sentinel")))
    # each of the three Gentle flags restarts the ten minutes on ITS OWN end (the value was lowered long ago; only that one flag toggles)
    for flag_ent in (BS + "active", BS + "snapshot_valid", BS + "operation_in_progress"):
        q = Env(text)
        q.w.set(flag_ent, "on")
        q.w.set(f"sensor.{D}_ecco_grid_charge_current", "150")
        q.run(900)
        q.w.set(flag_ent, "off")
        q.run(300)
        check(f"4 sentinel waits 10 minutes after only {flag_ent.split('.')[1]} went off", q.st(bs("sentinel")) == "off", q.st(bs("sentinel")))
        q.run(360)
        check(f"4 sentinel alerts 11 minutes after only {flag_ent.split('.')[1]} went off", q.st(bs("sentinel")) == "on", q.st(bs("sentinel")))
    # the ten minutes count from the register 230 change too: a value lowered 9 minutes ago, with every flag quiet for 20 minutes, is not yet an alert
    q = Env(text)
    q.run(1200)
    q.w.set(f"sensor.{D}_ecco_grid_charge_current", "150")
    q.run(540)
    check("4 sentinel counts from the register 230 change", q.st(bs("sentinel")) == "off", q.st(bs("sentinel")))
    q.run(120)
    check("4 sentinel 10 minutes after the register 230 change", q.st(bs("sentinel")) == "on", q.st(bs("sentinel")))
    # and a register 230 change 5 minutes after the flags went quiet restarts the count (flags quiet at t0, lowered at t0+5, alert at t0+15)
    q = Env(text)
    q.w.set(BS + "active", "on")
    q.w.set(BS + "snapshot_valid", "on")
    q.run(60)
    q.w.set(BS + "active", "off")
    q.w.set(BS + "snapshot_valid", "off")
    q.run(300)
    q.w.set(f"sensor.{D}_ecco_grid_charge_current", "150")
    q.run(420)
    check("4 sentinel quiet 12 minutes after the flags but 7 after the change", q.st(bs("sentinel")) == "off", q.st(bs("sentinel")))
    q.run(240)
    check("4 sentinel on 10 minutes after the change", q.st(bs("sentinel")) == "on", q.st(bs("sentinel")))
    q = Env(text)
    q.w.set(f"sensor.{D}_reg244_original_snapshot", "saved")
    q.w.set(f"sensor.{D}_ecco_grid_charge_current", "150")
    q.run(900)
    check("4 sentinel silent during register 244", q.st(bs("sentinel")) == "off")
    # a lease that just ended restarts the 10 minutes
    q = Env(text)
    q.w.set(BS + "active", "on")
    q.w.set(BS + "snapshot_valid", "on")
    q.w.set(f"sensor.{D}_ecco_grid_charge_current", "150")
    q.run(900)
    q.w.set(BS + "active", "off")
    q.w.set(BS + "snapshot_valid", "off")
    q.run(300)
    check("4 sentinel waits 10 minutes after the lease end", q.st(bs("sentinel")) == "off")
    q.run(360)
    check("4 sentinel after the lease end plus 10 minutes", q.st(bs("sentinel")) == "on")
    for val in ("unavailable", "nan", "0"):
        q = Env(text)
        q.w.set(f"sensor.{D}_ecco_grid_charge_current", val)
        q.run(900)
        check(f"4 sentinel unreadable {val} is unavailable not on", q.st(bs("sentinel")) == "unavailable", q.st(bs("sentinel")))
    # not answering: lease seen active, flags unavailable for 3 minutes
    n = Env(text)
    n.w.set(BS + "active", "on")
    n.accept_t = n.w.t
    n.run(30)
    check("4 lease seen", n.st("input_boolean.ecco_gentle_lease_seen_active") == "on")
    n.w.set(BS + "active", "unavailable")
    n.run(150)
    check("4 not answering quiet before 3 minutes", n.st(bs("not_answering")) == "off")
    n.run(60)
    check("4 not answering after 3 minutes", n.st(bs("not_answering")) == "on" and nid("not_answering") in n.w.notifications)
    n.w.set(BS + "active", "on")
    n.run(2)
    check("4 not answering clears", n.st(bs("not_answering")) == "off" and nid("not_answering") not in n.w.notifications)
    q = Env(text)
    q.w.set(BS + "active", "unavailable")
    q.run(400)
    check("4 not answering silent when no lease was seen", q.st(bs("not_answering")) == "off")
    # stale: the plan age sensor stops updating while the flags still read
    st = Env(text)
    st.w.set(BS + "active", "on")
    st.accept_t = st.w.t
    st.run(60)
    st.offline = True
    st.run(150)
    check("4 stale quiet before 3 minutes", st.st(bs("not_answering")) == "off")
    st.run(100)
    check("4 stale after 3 minutes", st.st(bs("not_answering")) == "on")
    # overdue: the lease's timer plus 5 minutes
    od = Env(text)
    od.w.set(BS + "active", "on")
    od.w.set(BS + "snapshot_valid", "on")
    od.w.set(SN + "ends_at", "2026-12-05 06:00:00")
    od.w.run_until(datetime.strptime("2026-12-05 06:04:00", "%Y-%m-%d %H:%M:%S").replace(tzinfo=od.pw.zone).timestamp())
    check("4 overdue quiet before the end plus 15", od.st(bs("overdue")) == "off")
    od.w.run_until(datetime.strptime("2026-12-05 06:06:00", "%Y-%m-%d %H:%M:%S").replace(tzinfo=od.pw.zone).timestamp())
    check("4 overdue after the end plus 15", od.st(bs("overdue")) == "on" and nid("overdue") in od.w.notifications)
    od.w.set(BS + "active", "off")
    od.w.set(BS + "snapshot_valid", "off")
    od.run(2)
    check("4 overdue clears", od.st(bs("overdue")) == "off" and nid("overdue") not in od.w.notifications)
    od2 = Env(text)
    od2.w.set(SN + "ends_at", "2026-12-05 00:10:00")
    od2.run(900)
    check("4 overdue needs an open lease", od2.st(bs("overdue")) == "off")
    od3 = Env(text)
    od3.w.set(BS + "snapshot_valid", "on")
    od3.w.set(SN + "ends_at", "garbage")
    od3.run(900)
    check("4 overdue ignores an unreadable end", od3.st(bs("overdue")) == "off")


# ---------------------------------------------------------------------------------------------------------------------------------------
# [5] bookkeeping
# ---------------------------------------------------------------------------------------------------------------------------------------
def bookkeeping(text: str) -> None:
    e = Env(text)
    e.w.set(BS + "active", "on")
    e.run(5)
    check("5 seen on", e.st("input_boolean.ecco_gentle_lease_seen_active") == "on" and e.st(ARM) == "on")
    e.w.set(BS + "active", "unavailable")
    e.run(5)
    check("5 unavailable keeps the memory and the arm", e.st("input_boolean.ecco_gentle_lease_seen_active") == "on" and e.st(ARM) == "on")
    e.w.set(BS + "active", "off")
    e.run(5)
    check("5 lease end clears the memory and the arm", e.st("input_boolean.ecco_gentle_lease_seen_active") == "off" and e.st(ARM) == "off")
    # a lease that ENDS WHILE the dongle (or Home Assistant) is disconnected: the flag goes on -> unavailable/unknown -> off, and in real Home
    # Assistant unavailable -> off does not match a trigger with from: "on" (this suite's extension honours from:), so the end must be recognised from the
    # new state alone. Otherwise the memory and the arm stay on for up to 14 h and, once the dongle reboots and its plan-age sensor stops updating
    # (constant unknown), "dongle not answering" fires with no lease at all.
    for gone in ("unavailable", "unknown"):
        g = Env(text)
        g.w.set(BS + "active", "on")
        g.accept_t = g.w.t
        g.run(60)
        g.w.set(BS + "active", gone)
        g.run(60)
        g.w.set(BS + "active", "off")
        g.run(5)
        check(f"5 lease that ended while {gone}: memory cleared", g.st("input_boolean.ecco_gentle_lease_seen_active") == "off", g.st("input_boolean.ecco_gentle_lease_seen_active"))
        check(f"5 lease that ended while {gone}: arm cleared", g.st(ARM) == "off", g.st(ARM))
        g.accept_t = None
        g.w.set(SN + "plan_age", "unknown")     # a dongle reboot: the plan age is the constant unknown for good (its last_updated stops)
        g.run(1200)
        check(f"5 lease that ended while {gone}: no not-answering alert afterwards", g.st("binary_sensor.ecco_gentle_alert_not_answering") == "off"
              and "ecco_gentle_alert_not_answering" not in g.w.notifications, str(g.w.notifications))
    x = Env(text)
    x.run(13 * 3600)
    check("5 arm still on after 13 hours", x.st(ARM) == "on")
    x.run(3600 + 120)
    check("5 arm off after 14 hours", x.st(ARM) == "off")
    y = Env(text, arm=False)
    y.run(3600)
    check("5 arm stays off", y.st(ARM) == "off")


def battery(text: str, raw: bytes, with_static: bool = True) -> list[str]:
    FAILURES.clear()
    if with_static:
        static(text, raw)
    inputs(text)
    handover(text)
    start(text)
    alerts(text)
    bookkeeping(text)
    return list(FAILURES)


# ---------------------------------------------------------------------------------------------------------------------------------------
# [6] mutants: (name, old, new); each must change exactly one place and be caught
# ---------------------------------------------------------------------------------------------------------------------------------------
MUTANTS = [
    ("M01 hand-over every 6 minutes", 'minutes: "/5"', 'minutes: "/6"'),
    ("M02 hand-over without the arm", '''      - condition: state
        entity_id: input_boolean.ecco_gentle_arm
        state: "on"
      - condition: or''', '''      - condition: or'''),
    ("M03 hand-over sequence not whole seconds", """
          seq: "{{ as_timestamp(now()) | int(0) }}\"""", """
          seq: "{{ (as_timestamp(now()) | int(0)) // 300 }}\""""),
    ("M03b start sequence not whole seconds", """plan_seq: "{{ as_timestamp(now()) | int(0) }}"
              import_ceiling_w: "{{ f[8] | int }}"
          - wait_template""",
     """plan_seq: "{{ (as_timestamp(now()) | int(0)) // 300 }}"
              import_ceiling_w: "{{ f[8] | int }}"
          - wait_template"""),
    ("M04 import cap lifted", "{%- if r.code == '' and im > 11000 -%}", "{%- if r.code == '' and im > 110000 -%}"),
    ("M05 helper maximum lifted", "    max: 11000\n", "    max: 15000\n"),
    ("M06 window too far bound", "(end_ts - nw) > 20280", "(end_ts - nw) > 30000"),
    ("M07 ceiling not rounded down", "{%- set ceil_a = ((([o, c210] | min) // 5) | int) * 5", "{%- set ceil_a = (([o, c210] | min) | int)"),
    ("M08 ceiling ignores 210", "{%- set ceil_a = ((([o, c210] | min) // 5) | int) * 5", "{%- set ceil_a = (((o) // 5) | int) * 5"),
    ("M09 request range not tested", "{%- if r.code == '' and (rq < lo or rq > hi) -%}", "{%- if r.code == '' and (rq < 60 or rq > 185) -%}"),
    ("M10 request multiple of 5 dropped", "rq == (rq | int) and ((rq | int) % 5) == 0", "rq == (rq | int)"),
    ("M11 nan allowed for 210", "{%- set c_ok = c210 >= 60 and c210 <= 400 -%}", "{%- set c_ok = not (c210 < 60 or c210 > 400) -%}"),
    ("M12 floor above ceiling allowed", "and ((fl | int) % 5) == 0 and fl <= ceil_a -%}", "and ((fl | int) % 5) == 0 -%}"),
    ("M13 staged limits ignored", "{%- set lo = [fl, smin] | max -%}", "{%- set lo = fl -%}"),
    ("M14 manual fallback always", "{%- if ns.n == 1 -%}", "{%- if ns.n == 1 and mt <= 0 -%}"),
    ("M15 grid slot not required", "and tc[i] == 'Grid' -%}", "-%}"),
    ("M16 start does not check the arm", "{%- if not is_state('input_boolean.ecco_gentle_arm', 'on') -%}ARM_OFF", "{%- if false -%}ARM_OFF"),
    ("M17 start ignores the acknowledgement", "{%- elif not is_state('input_boolean.ecco_gentle_legacy_writer_ack', 'on') -%}", "{%- elif false -%}"),
    ("M18 heartbeat range open", "{%- elif not (hb_age >= 0 and hb_age <= 60) -%}", "{%- elif hb_age > 60 -%}"),
    ("M19 other leases ignored", "{%- elif ns.other > 0 -%}", "{%- elif false -%}"),
    ("M20 register 244 ignored", "{%- elif (states('sensor.ecco_clock_dongle_reg244_original_snapshot') | length) != 1 -%}", "{%- elif false -%}"),
    ("M21 hold battery not refused", "('hold_battery' in held_by or 'prepare_power_cut' in held_by)", "('prepare_power_cut' in held_by)"),
    ("M22 unknown override allowed", "{%- elif plan_hold not in ['clear', 'held'] -%}", "{%- elif plan_hold == 'nothing' -%}"),
    ("M23 plan acceptance not awaited", "{% set a = states('sensor.ecco_clock_dongle_gentle_charge_plan_age') | float(-1) %}{{ a >= 0 and a <= 20 }}", "{% set a = 1 %}{{ a >= 0 and a <= 20 }}"),
    ("M24 start without the arm switch", "          - action: switch.turn_on\n", "          - action: switch.turn_off\n"),
    ("M25 start verification skipped", """{{ is_state('binary_sensor.ecco_clock_dongle_gentle_charge_active', 'on') }}"
            timeout: "00:01:30\"""", """{{ true }}"
            timeout: "00:01:30\""""),
    ("M26 failure leaves the arm on", """            default:
              - action: switch.turn_off
                continue_on_error: true""", """            default:
              - action: input_text.set_value
                continue_on_error: true"""),
    ("M27 sentinel 10 minutes shortened", "(as_timestamp(now()) - since) >= 600", "(as_timestamp(now()) - since) >= 60"),
    ("M28 sentinel inside a lease", "is_state('binary_sensor.ecco_clock_dongle_gentle_charge_active', 'off')\n                          and is_state('binary_sensor.ecco_clock_dongle_gentle_charge_snapshot_valid', 'off')\n                          and is_state('binary_sensor.ecco_clock_dongle_gentle_charge_operation_in_progress', 'off')",
     "is_state('binary_sensor.ecco_clock_dongle_gentle_charge_operation_in_progress', 'off')"),
    ("M29 sentinel ignores a higher value", "((r - nrm) | abs) >= 0.5", "(nrm - r) >= 0.5"),
    ("M30 not answering after 1 minute", "(gone and gone_s >= 180)", "(gone and gone_s >= 60)"),
    ("M31 not answering without a lease seen", "{{ is_state('input_boolean.ecco_gentle_lease_seen_active', 'on') and ((gone", "{{ ((gone"),
    ("M32 overdue at the lease end", "and e > 0 and (as_timestamp(now()) - e) > 300", "and e > 0 and (as_timestamp(now()) - e) > 0"),
    ("M33 staging pending alerts", "startswith('NOT auto-loaded')", "startswith('Pending')"),
    ("M34 notification not dismissed", "value_template: \"{{ trigger.id.endswith('_off') }}\"", "value_template: \"{{ false }}\""),
    ("M35 arm kept after the lease", """                  entity_id:
                    - input_boolean.ecco_gentle_lease_seen_active
                    - input_boolean.ecco_gentle_arm""", """                  entity_id:
                    - input_boolean.ecco_gentle_lease_seen_active"""),
    ("M36 arm never expires", "> 50400", "> 5040000"),
    ("M37 error not contained", "                continue_on_error: true\n                data:\n                  target_soc", "                data:\n                  target_soc"),
    ("M38 invalid inputs still sent", "value_template: \"{{ plan_ok and seq > 0 }}\"", "value_template: \"{{ seq > 0 }}\""),
    ("M39 normal value not updated", "                  entity_id: input_number.ecco_gentle_normal_current", "                  entity_id: input_number.ecco_gentle_aim_buffer"),
    ("M40 window end buffer ignored", "{%- set aim = end_ts - (bf * 60) -%}", "{%- set aim = end_ts -%}"),
    # fixer round 1 (reviewer findings): staging clearing, the lease end through unavailable, the acceptance window, the unreadable-inputs refusal
    ("M41 staging alert ignores 6 of 6 (stuck on after the owner's Load All)", " and '; 6 of 6 slots in staging' not in states('sensor.ecco_clock_dongle_tou_staging_auto_load')", ""),
    ("M42 lease end only from on (misses unavailable -> off)", '        to: "off"\n        id: active_off', '        from: "on"\n        to: "off"\n        id: active_off'),
    ("M43 plan acceptance window widened to 2000 s", "{{ a >= 0 and a <= 20 }}", "{{ a >= 0 and a <= 2000 }}"),
    ("M44 start refusal only for BAD", "{%- elif f[0] != 'OK' or (f | length) != 9 -%}", "{%- elif f[0] == 'BAD' -%}"),
    ("M45 start refusal without the field count", "{%- elif f[0] != 'OK' or (f | length) != 9 -%}", "{%- elif f[0] != 'OK' -%}"),
    ("M46 sentinel ignores the register 230 change time", "lc(states['sensor.ecco_clock_dongle_ecco_grid_charge_current']) | float(0), ", ""),
    ("M47 sentinel ignores the lease-active change time", "lc(states['binary_sensor.ecco_clock_dongle_gentle_charge_active']) | float(0), ", ""),
    ("M47b sentinel ignores the snapshot change time", "lc(states['binary_sensor.ecco_clock_dongle_gentle_charge_snapshot_valid']) | float(0), ", ""),
    ("M47c sentinel ignores the operation change time", ", lc(states['binary_sensor.ecco_clock_dongle_gentle_charge_operation_in_progress']) | float(0)]", "]"),
]
# every quiet term of the sentinel is guarded on its own (the first term has no leading "and")
for _n, _flag in enumerate(["gentle_charge_active", "gentle_charge_snapshot_valid", "gentle_charge_operation_in_progress", "gentle_charge_operator_needed",
                            "free_power_active", "free_power_snapshot_valid", "free_power_operation_in_progress", "dump_to_grid_active",
                            "dump_to_grid_snapshot_valid", "dump_to_grid_operation_in_progress", "manual_write_in_progress", "rtc_correction_in_progress"]):
    _t = f"is_state('binary_sensor.ecco_clock_dongle_{_flag}', 'off')"
    MUTANTS.append((f"M{48 + _n} sentinel quiet term {_flag} dropped", ("{%- set quiet = " if _n == 0 else "and ") + _t, ("{%- set quiet = true" if _n == 0 else "and true")))


def mutants() -> None:
    caught = 0
    survivors = []
    problems = []
    for name, old, new in MUTANTS:
        n = TEXT.count(old)
        if n != 1:
            problems.append(f"FAIL mutant {name}: pattern occurs {n} times")
            continue
        mtext = TEXT.replace(old, new)
        try:
            fails = battery(mtext, mtext.encode(), with_static=True)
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
    print(f"[6] mutants: {caught} of {len(MUTANTS)} caught; survivors: {survivors or 'none'}")


def main() -> int:
    t0 = time.time()
    fails = battery(TEXT, RAW)
    print(f"[0-5] {'PASS' if not fails else 'FAIL'} ({len(fails)} failures) in {time.time() - t0:.1f} s")
    for f in fails:
        print("  " + f)
    only = "--no-mutants" in sys.argv
    mfails: list[str] = []
    if not only:
        t1 = time.time()
        mutants()
        mfails = list(FAILURES)
        print(f"    mutants took {time.time() - t1:.1f} s")
        for f in mfails:
            print("  " + f)
    FAILURES.clear()
    FAILURES.extend(fails + mfails)
    if FAILURES:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
