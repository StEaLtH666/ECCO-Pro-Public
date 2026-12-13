"""Behavioural simulator for the Gentle Smart Charging executor `gentle_charge` firmware scripts (S3).

Built ON registry/tests/_dump_sim.py: the REAL firmware YAML (the parsed action trees of the Gentle scripts, the 15 s watchdog tick, the plan
API action and the boot recovery block, and every lambda inside them) runs against an in-memory inverter register bank, an in-memory NVS store and
scripted Modbus outcomes, exactly as the Free Power / Dump simulator does. This module adds only what the Gentle code needs:

  * the `ecco_gentle::` namespace. The pure core firmware/include/ecco_gentle_charge.h is executed through its C++-exact Python mirror
    registry/gentle_charge_model.py (the same mirror registry/tests/test_gentle_charge_core.py pins to the header on every shared vector):
    constants, functions and struct types (the model's dataclasses ARE the structs: same fields, same fail-closed defaults). The transpiler
    resolves `ecco_durable::<name>` against the durable object, so the lambda text is rewritten `ecco_gentle::` -> `ecco_durable::` and the durable
    object falls back to the model for every name it does not define itself (LOAD_*, MARKER_* and comms_backoff_ms stay the durable ones; the host
    test pins the numeric equality of the shared enumerations);
  * durable commit / load of the Gentle record (a model dataclass) next to the Dump / Free Power records, with the same failure injection
    (nvs_fail_tags, nvs_fail_next, nvs_fail_attempts, nvs_fail_load_tags, power-cut hooks through `event_hook`);
  * `id(<script>).execute(a, b)` from inside a lambda (the Gentle note script), mapped onto the script's declared parameters.

Deliberate simplifications are those of _dump_sim.py (scripts run synchronously; a Modbus handler runs when the action executes; entities are plain
objects) plus: the simulated inverter keeps register 230 as a plain bank word, and the CHARGER is not modelled (the scenarios drive the telemetry
stamps, SOC, battery power and grid CT directly). Nothing here proves how the compiled firmware behaves on hardware.
"""

from __future__ import annotations

import copy
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import _dump_sim as ds  # noqa: E402
import gentle_charge_model as gm  # noqa: E402

Unsupported = ds.Unsupported
wrap = ds.wrap
CStr = ds.CStr


class GentleRetryRecord(ds.Record):
    """GentleChargeRetryState: one byte, operator_needed (a Record of the same one-field shape as the Dump / Free Power retry state)."""

    def __init__(self, *init):
        super().__init__("DumpToGridRetryState", *init)


class GentleDurable(ds.Durable):
    """The durable object seen by the lambdas. Records of the Dump / Free Power kinds go through the base class unchanged; a Gentle record (the
    model's GentleChargeData dataclass) is stored by copy under its key with the SAME failure injection and event log."""

    def __getattr__(self, name):
        # only reached for names the base class does not define: the Gentle core (constants, functions, struct types)
        if name == "r1":
            raise AttributeError(name)
        if name in ds._R1_NAMES:
            return getattr(self.r1, name)
        if name == "GentleChargeRetryState":
            return GentleRetryRecord
        if name == "reason_name":
            return lambda code: CStr(gm.reason_name(int(code)))
        if name.startswith("k") and isinstance(getattr(gm, name, None), str):
            return CStr(getattr(gm, name))
        try:
            return getattr(gm, name)
        except AttributeError as exc:
            raise Unsupported(f"ecco_gentle::{name} is not in the model") from exc

    @staticmethod
    def _is_gentle(record) -> bool:
        # the 16-byte lease record and (Phase 3a) the 8-byte stop record: both are model dataclasses stored by copy under their own key
        return isinstance(record, (gm.GentleChargeData, gm.GentleStopData))

    def commit_record(self, key, record):
        if not self._is_gentle(record):
            return super().commit_record(key, record)
        sim = self.sim
        sim.nvs_commits.append((key, copy.copy(record)))
        attempt = sum(1 for k, _r in sim.nvs_commits if k == key)
        failed = (attempt in sim.nvs_fail_attempts.get(key, ()) or key in sim.nvs_fail_tags or sim.nvs_fail_all)
        if not failed and sim.nvs_fail_next.get(key, 0) > 0:
            sim.nvs_fail_next[key] -= 1
            failed = True
        if failed:
            sim._log_event(("commit", key, copy.copy(record), False))
            return False
        sim.nvs[key] = copy.copy(record)
        sim._log_event(("commit", key, copy.copy(record), True))
        sim.pref_sync()
        return True

    def load_record(self, key, record):
        if not self._is_gentle(record):
            return super().load_record(key, record)
        sim = self.sim
        sim.nvs_loads.append(key)
        if key in sim.nvs_fail_load_tags or sim.nvs_fail_load_all:
            sim._log_event(("load", key, False))
            return False
        stored = sim.nvs.get(key)
        if stored is None or not self._is_gentle(stored):
            sim._log_event(("load", key, False))
            return False
        if type(stored) is not type(record):
            sim._log_event(("load", key, False))
            return False
        for f in type(record).__dataclass_fields__:
            setattr(record, f, getattr(stored, f))
        sim._log_event(("load", key, True))
        return True


class GentleEntity(ds.Entity):
    """An entity that is a SCRIPT: `.execute(a, b)` maps positionally onto the script's declared parameters."""

    def execute(self, *args):
        params = self._sim.scripts[self.name].get("parameters") or {}
        names = list(params)
        if len(args) > len(names):
            raise Unsupported(f"{self.name}.execute() takes {len(names)} arguments, got {len(args)}")
        self._sim.execute(self.name, {n: a for n, a in zip(names, args)})


class GentleSim(ds.Sim):
    STRIP_GENTLE_BOOT = False   # this simulator RUNS the Gentle boot block (the other simulators cut it out)
    # Phase 2 step A3: the TOU auto-load interval presses the Load All button, which presses the six slot loads. Those presses are PERFORMED (their on_press
    # action trees run); every other button.press stays recorded only, as in the base simulator (the gated Restart has no reboot to perform).
    PRESS_PERFORMED = frozenset({"load_all_manual_tou_staging"} | {f"load_manual_slot{n}_staging" for n in range(1, 7)})

    def __init__(self, firmware: dict, **kw):
        super().__init__(firmware, **kw)
        self.D = GentleDurable(self)
        self.D.r1 = ds.R1PassThrough()  # the transparent ecco_r1 runtime of the legacy scenarios (see R1PassThrough)
        self.api_actions = {a["action"]: a for a in firmware.get("api", {}).get("actions", [])}
        self.buttons = {b["id"]: b for b in firmware.get("button", []) if b.get("id")}
        self.switches = {s["id"]: s for s in firmware.get("switch", []) if s.get("id")}

    def turn_on_switch(self, name):
        """What ESPHome does when a template switch is turned ON from outside (the Home Assistant service, a dashboard tap): the state becomes ON and the switch's own
        turn_on_action runs, on EVERY turn-on (also when it is already ON). The Gentle START arm stamps the start of its time window in that action."""
        self.ent(name).set(True)
        self.run_actions(self.switches[name].get("turn_on_action") or [])

    def ent(self, name):
        if name not in self.entities:
            self.entities[name] = GentleEntity(self, name) if name in self.scripts else ds.Entity(self, name)
        return self.entities[name]

    def compile(self, code, params=()):
        # the `ecco_r1::` side (reference declarations, the namespace) is handled by the base class (_dump_sim.Sim.compile, R1PassThrough)
        return super().compile(code.replace("ecco_gentle::", "ecco_durable::"), params)

    def execute(self, script_id, params=None):
        # script parameters are plain ints / strings (ESPHome `int` / `string`): keep ints as ints, never CStr
        super().execute(script_id, params)

    def run_actions(self, actions, local=None):
        # script.execute with a lambda-valued parameter: ESPHome passes the typed value (an `int` stays an int)
        for action in actions or []:
            (kind, body), = action.items()
            if kind == "script.execute" and isinstance(body, dict):
                params = {}
                for k, v in body.items():
                    if k == "id":
                        continue
                    if isinstance(v, ds.LambdaStr):
                        params[k] = self.run_lambda(v, local, params=tuple((local or {}).keys()))
                    else:
                        params[k] = v
                self.executed.append((body["id"], dict(params)))
                if body["id"] in self.running:
                    continue
                self.running.add(body["id"])
                try:
                    super().run_actions(self.scripts[body["id"]]["then"], dict(params))
                finally:
                    self.running.discard(body["id"])
            elif kind == "button.press" and str(body) in self.PRESS_PERFORMED:
                self.pressed.append(str(body))
                on_press = self.buttons[str(body)].get("on_press") or []
                self.run_actions(on_press["then"] if isinstance(on_press, dict) else on_press, local)
            else:
                super().run_actions([action], local)

    def run_api_action(self, name, **variables):
        act = self.api_actions[name]
        self.run_actions(act["then"], dict(variables))
