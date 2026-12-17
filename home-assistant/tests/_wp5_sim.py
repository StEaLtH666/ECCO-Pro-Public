"""Shared test support for the work package WP5 suites (the Gentle nightly scheduler, the start-inhibit sync and the schedule hardening): ONE virtual Home Assistant
built on the zone-aware plan simulator (_plan_sim.py, which reuses the FPS1 interpreter _ha_script_sim.py unchanged) that runs the REAL package YAML.

What it adds, and why:
  - the real packages are loaded, with the one key the interpreter does not model removed (`input_select`, whose state the test sets by hand; the suites check the
    helper's definition statically);
  - a stub of the guarded Gentle start script that behaves as the test says (STARTS, or REFUSES with a reason in the result text) and records the caller's `source`;
  - the dongle's TOU table, the plan override records and the other entities the packages read, with helpers to set them;
  - a fake of the dongle's `set_start_inhibit` action that keeps the durable inhibit record and publishes the firmware's start-inhibit text.
Everything outside the supported subset still raises (the interpreter is fail-loud). No I/O except reading repository files, no network, no hardware.
"""
from __future__ import annotations

import copy
import sys
from datetime import datetime
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import _ha_script_sim as S  # noqa: E402
import _plan_sim as P  # noqa: E402

FMT = "%Y-%m-%d %H:%M:%S"
PKG_DIR = ROOT / "home-assistant" / "packages"

DEV = "ecco_clock_dongle"
TOU_TIMES = ["00:30", "05:30", "08:00", "12:00", "16:00", "20:00"]
TOU_CHARGE = ["Grid", "None", "None", "None", "None", "None"]
TOU_SOC = [100, 5, 5, 5, 5, 5]

def _install_time_pattern() -> None:
    """The FPS1 interpreter does not model `trigger: time_pattern` (it raises). Home Assistant fires it at every multiple of the period on the wall clock
    (`minutes: "/N"` at second 0). This shim, applied once per process, puts the trigger on the world's event queue: the trigger is replaced by an inert
    placeholder (same index and id, never fires by itself) and the shim fires the automation at each multiple of N minutes of the virtual clock. Whole-hour zones
    only (the period is taken on the epoch), which is all these suites use. Nothing else of the interpreter changes."""
    if getattr(S._Automation, "_wp5_time_pattern", False):
        return
    orig_setup = S._Automation.setup

    def setup(self):
        pats = {}
        triggers = list(self.triggers)
        for i, tr in enumerate(triggers):
            if tr["trigger"] == "time_pattern":
                m = str(tr.get("minutes", ""))
                if not (m.startswith("/") and m[1:].isdigit() and int(m[1:]) > 0) or set(tr) - {"trigger", "id", "minutes"}:
                    raise S.Unsupported(f"time_pattern form {tr!r}")
                pats[i] = (tr.get("id", str(i)), int(m[1:]) * 60)
                triggers[i] = {"trigger": "homeassistant", "event": "never", "id": tr.get("id", str(i))}
        self.triggers = triggers
        orig_setup(self)
        w = self.ha.w
        for _i, (tid, period) in pats.items():
            def arm(after, tid=tid, period=period):
                nxt = (int(after // period) + 1) * period

                def go():
                    self.fire({"id": tid, "platform": "time_pattern"})
                    arm(nxt)
                w.at(nxt, go)
            arm(w.t)

    S._Automation.setup = setup

    # A `trigger: state` on a TEMPLATE sensor: the interpreter keeps template sensors out of its state table (they are rendered on demand), so it never sees them
    # change. The shim keeps the last rendered state of every template entity a state trigger names (the baseline is taken at setup, so the first sight never
    # fires) and fires on a change, honouring `not_from`. Attribute-only changes are not modelled (Home Assistant fires on them; the suites state that).
    orig_setup2 = S._Automation.setup
    orig_poll = S._Automation.poll

    def setup2(self):
        orig_setup2(self)
        w = self.ha.w
        self._wp5_last = {}
        for tr in self.triggers:
            if tr["trigger"] == "state":
                ents = tr["entity_id"] if isinstance(tr["entity_id"], list) else [tr["entity_id"]]
                for ent in ents:
                    if ent in w.template_entities:
                        self._wp5_last[ent] = w.state(ent)

    def poll(self, kind):
        if self.ready and getattr(self, "_wp5_last", None) is not None:
            w = self.ha.w
            for i, tr in enumerate(self.triggers):
                if tr["trigger"] != "state":
                    continue
                ents = tr["entity_id"] if isinstance(tr["entity_id"], list) else [tr["entity_id"]]
                for ent in ents:
                    if ent not in w.template_entities:
                        continue
                    new = w.state(ent)
                    old = self._wp5_last.get(ent, new)
                    self._wp5_last[ent] = new
                    if new != old and old not in [str(x) for x in (tr.get("not_from") or [])]:
                        self.fire({"id": tr.get("id", str(i)), "platform": "state", "entity_id": ent,
                                   "to_state": {"state": new, "attributes": {}}, "from_state": {"state": old, "attributes": {}}})
        return orig_poll(self, kind)

    S._Automation.setup = setup2
    S._Automation.poll = poll
    S._Automation._wp5_time_pattern = True


_install_time_pattern()

LAST_RESULT = "input_text.ecco_gentle_last_result"
ACTIVE = f"binary_sensor.{DEV}_gentle_charge_active"


def load_package(name: str) -> dict:
    return yaml.safe_load((PKG_DIR / name).read_text(encoding="utf-8")) or {}


def runnable(package: dict) -> dict:
    """The package as the interpreter can load it: the `input_select` key (unsupported) is dropped."""
    pk = copy.deepcopy(package)
    pk.pop("input_select", None)
    return pk


STUB_START_SCRIPT = {
    "input_text": {"ecco_gentle_last_result": {"name": "stub last result", "max": 255},
                   "stub_start_sources": {"name": "stub sources", "max": 255},
                   "stub_alerts": {"name": "stub alerts", "max": 255}},
    "script": {
        # the alert raise script of the alert package (HA-19: the nightly scheduler tells the owner every outcome that is not a normal start): the stub only records key, level, event and text
        "ecco_alert_raise": {
            "alias": "stub of the alert raise script (the test reads what the nightly scheduler asked for)",
            "mode": "single",
            "sequence": [
                {"action": "input_text.set_value", "target": {"entity_id": "input_text.stub_alerts"},
                 "data": {"value": "{{ (states('input_text.stub_alerts') ~ (key | default('')) ~ '|' ~ (level | default('')) ~ '|' ~ (event | default('')) ~ '|' ~ (text | default('')) ~ '#')[-250:] }}"}},
            ],
        },
        "ecco_gentle_charge_start_guarded": {
            "alias": "stub of the guarded Gentle start (the test decides what the dongle does)",
            "mode": "single",
            "sequence": [
                {"action": "input_text.set_value", "target": {"entity_id": "input_text.stub_start_sources"},
                 "data": {"value": "{{ states('input_text.stub_start_sources') ~ (source | default('NONE')) ~ ',' }}"}},
                {"action": "stubdongle.start", "target": {"entity_id": ACTIVE}, "data": {}},
            ],
        }
    },
}


class Rig:
    """One world: the packages under test plus the stub and the helpers to set the entities they read."""

    def __init__(self, local_start: str, packages: list[dict], zone: str = "Europe/London", stub_start: bool = True):
        pk = [runnable(p) for p in packages]
        if stub_start:
            pk.append(copy.deepcopy(STUB_START_SCRIPT))
        self.pw = P.PlanWorld(local_start, pk, zone)
        self.w = self.pw.w
        self.zone = self.pw.zone
        self.start_calls: list[float] = []
        self.start_mode = "start"            # "start" | "refuse:<CODE>" | "silent"
        self.inhibit: dict[str, int] = {}    # the fake dongle's durable inhibit record: kind -> until epoch
        self.inhibit_calls: list[tuple[float, str, int]] = []
        self.w.service_handlers["stubdongle.start"] = self._stub_start
        self._orig_call = self.w.call
        self.w.call = self._call            # an ESPHome action has no target entity, which the interpreter's per-entity dispatch cannot express
        self.inhibit_fail = 0                # number of set_start_inhibit calls that raise
        self.publish_inhibit = True          # the fake publishes the firmware's start-inhibit text after a call
        self.ha = self.pw.ha

    # ---- the guarded start stub ---------------------------------------------------------------------------------------
    def _stub_start(self, entity: str, data: dict) -> None:
        self.start_calls.append(self.w.t)
        if self.start_mode == "start":
            self.w.set(ACTIVE, "on")
            self.w.set(LAST_RESULT, "STARTED - the dongle reports the Gentle lease active")
        elif self.start_mode.startswith("refuse:"):
            code = self.start_mode.split(":", 1)[1]
            self.w.set(LAST_RESULT, f"REFUSED {code} - stub refusal")

    # ---- the dongle's start-inhibit action ------------------------------------------------------------------------------
    INHIBIT_SERVICE = "esphome.ecco_clock_dongle_set_start_inhibit"

    def _call(self, service: str, entity_ids: list, data: dict) -> None:
        if service != self.INHIBIT_SERVICE:
            return self._orig_call(service, entity_ids, data)
        self.w.service_log.append((self.w.t, service, ",".join(entity_ids), dict(data)))
        if set(data) != {"kind", "until_epoch"}:
            raise S.Unsupported(f"set_start_inhibit data {sorted(data)}")
        self._set_inhibit("", data)

    def _set_inhibit(self, entity: str, data: dict) -> None:
        self.inhibit_calls.append((self.w.t, str(data["kind"]), int(data["until_epoch"])))
        if self.inhibit_fail > 0:
            self.inhibit_fail -= 1
            raise S.ServiceError("set_start_inhibit")
        kind, until = str(data["kind"]), int(data["until_epoch"])
        if until == 0:
            self.inhibit.pop(kind, None)
        else:
            self.inhibit[kind] = until
        if self.publish_inhibit:
            self.publish_inhibit_state()

    def publish_inhibit_state(self) -> None:
        now = self.w.t
        toks = [k for k in ("SKIP_TONIGHT", "HOLD_BATTERY", "PREPARE_POWER_CUT") if self.inhibit.get(k, 0) > now]
        self.w.set(f"sensor.{DEV}_ecco_start_inhibit", ",".join(toks) if toks else "NONE")

    # ---- entities -----------------------------------------------------------------------------------------------------
    def set(self, entity: str, state, attrs: dict | None = None) -> None:
        self.w.set(entity, state, attrs)

    def tou(self, times=None, charge=None, soc=None) -> None:
        for i in range(6):
            self.w.set(f"sensor.{DEV}_ecco_timezone{i + 1}_time", (times or TOU_TIMES)[i])
            self.w.set(f"sensor.{DEV}_ecco_timezone{i + 1}_charge", (charge or TOU_CHARGE)[i])
            self.w.set(f"sensor.{DEV}_ecco_timezone{i + 1}_soc", str((soc or TOU_SOC)[i]))

    def at(self, local_text: str) -> float:
        return datetime.strptime(local_text, FMT).replace(tzinfo=self.zone).timestamp()

    def run_to(self, local_text: str) -> None:
        self.w.run_until(self.at(local_text))

    def local(self, epoch: float | None = None) -> str:
        return datetime.fromtimestamp(self.w.t if epoch is None else epoch, self.zone).strftime(FMT)

    def state(self, entity: str) -> str:
        return self.w.state(entity)

    def render(self, template: str) -> str:
        return self.w.render(template).strip()


# ---- the standard world of the nightly scheduler suite -------------------------------------------------------------------------------
READY_STATES = {
    "input_boolean.ecco_gentle_automation_enabled": "on",
    "input_boolean.ecco_commissioning_session": "off",
    "binary_sensor.ecco_recovery_latch": "off",
    "binary_sensor.ecco_time_trusted_for_ha_schedules": "on",
    "sensor.ecco_readiness_gentle": "UNATTENDED_READY",
    "sensor.ecco_readiness_gentle_blockers": "NONE",
    "sensor.ecco_plan_export_hold": "clear",
    "sensor.ecco_plan_effective_reserve": "10",
    "input_select.ecco_gentle_target_source": "CONFIGURED",
    "script.ecco_gentle_charge_start_guarded": "off",
    f"binary_sensor.{DEV}_gentle_charge_active": "off",
    f"binary_sensor.{DEV}_gentle_charge_snapshot_valid": "off",
    f"binary_sensor.{DEV}_gentle_charge_operation_in_progress": "off",
    f"binary_sensor.{DEV}_gentle_charge_operator_needed": "off",
    f"binary_sensor.{DEV}_free_power_active": "off",
    f"binary_sensor.{DEV}_dump_to_grid_active": "off",
}


def ready_nightly_rig(start: str, package: dict | None = None, zone: str = "Europe/London", **tou) -> "Rig":
    """The nightly package in a world where everything is ready (slot 1 Grid 00:30 100 %, the standard TOU table, every gate open). Home Assistant is NOT started."""
    r = Rig(start, [package if package is not None else load_package("ecco_gentle_nightly.yaml")], zone)
    r.tou(**tou)
    for e, s in READY_STATES.items():
        r.w.set(e, s)
    return r


def start_ha(r: "Rig", settle: float = 5.0) -> None:
    """Home Assistant starts now: the automations are armed and the start event fires (the capture of the start time runs)."""
    r.ha.start()
    r.w.run_until(r.w.t + settle)
