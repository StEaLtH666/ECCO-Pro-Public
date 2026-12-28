"""Shared support for the test_ecco_auto_*.py suites (automatic Free Power and Dump to Grid path, work items A2 to A9). NOT a suite: it holds no checks.

It builds ONE virtual Home Assistant on the FPS1 interpreter (_ha_script_sim.py, used unchanged) that runs the REAL package YAML of the automatic path (and, for the
end-to-end suites, the real schedule packages). It adds nothing to the shared simulators: everything extra (the few template filters those packages use that the
interpreter does not define, the `script mode: queued` -> `single` rewrite of an in-memory copy, a user context on a script call) is done here, on the World the
interpreter returns, and is stated in each suite that uses it.

Test-only. No Home Assistant, no network, no hardware. I/O: reads repository files.
"""
from __future__ import annotations

import copy
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools"))
import _ha_script_sim as S  # noqa: E402
import _wp5_sim as W  # noqa: E402,F401  (installs the time_pattern and template-state-trigger shims; this suite family needs both)

PKGS = ROOT / "home-assistant" / "packages"
FAILURES: list[str] = []
OWNER = "owner-user-0001"
OTHER = "tool-user-0002"
START = "2026-12-28 10:00:00"


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def finish(label: str) -> None:
    print("")
    if FAILURES:
        print(f"{len(FAILURES)} check(s) FAILED in {label}:")
        for f in FAILURES:
            print("  -", f)
        sys.exit(1)
    print(f"all {label} checks passed")


class UniqueKeyLoader(yaml.SafeLoader):
    pass


def _no_dupes(loader, node, deep=False):
    keys = [loader.construct_object(k, deep=deep) for k, _v in node.value]
    dup = sorted({k for k in keys if keys.count(k) > 1}, key=str)
    if dup:
        raise ValueError(f"duplicate mapping key(s) {dup}")
    return yaml.SafeLoader.construct_mapping(loader, node, deep)


UniqueKeyLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _no_dupes)


def load_text(text: str) -> dict:
    return yaml.load(text, Loader=UniqueKeyLoader) or {}


def load_pkg(name: str) -> tuple[str, dict]:
    text = (PKGS / name).read_text(encoding="utf-8")
    return text, load_text(text)


def walk(node):
    yield node
    if isinstance(node, dict):
        for v in node.values():
            yield from walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from walk(v)


def sim_copy(pkg: dict) -> dict:
    """An in-memory copy the interpreter can run: scripts with `mode: queued` run as `single` (the interpreter models only `single`). The package file is not changed."""
    out = copy.deepcopy(pkg)
    for sc in (out.get("script") or {}).values():
        if sc.get("mode", "single") != "single":
            sc["mode"] = "single"
            sc.pop("max", None)
    return out


class _CtxStateObj(S._StateObj):
    """The state object with its context, as Home Assistant keeps it with the state: who made the call that changed the state (round 9, decision D-11 c, user id of a press)."""

    def __init__(self, state, last_changed, last_updated=None, context=None):
        super().__init__(state, last_changed, last_updated)
        self.context = context


_CTX_N = [0]


def new_ctx_id(kind: str = "ctx") -> str:
    """A context id as Home Assistant makes them: unique, never reused (round 11, E-2: the lab lane p96-lab2 proved that the context id of a button state change made by a script run equals the run's own context id,
    and that a press by anything else has another id). The text carries letters so that a template never reads it as a number."""
    _CTX_N[0] += 1
    return f"01SIM{kind.upper()}{_CTX_N[0]:010d}"


def _state_obj(w, eid):
    ctx = getattr(w, "ctx_of", {}).get(eid)
    if ctx is None:
        ctx = {"user_id": None, "id": f"01SIMINIT{eid}"}
    elif "id" not in ctx and not ctx.get("unreadable"):
        ctx = dict(ctx, id=f"01SIMNOID{eid}")
    return _CtxStateObj(w.states[eid][0], w.changed_at.get(eid, 0.0), w.updated_at.get(eid), ctx)


def _states_getitem(self, key):
    """`states['domain.object']` as Home Assistant answers it (the state object, or None for an entity that does not exist). The interpreter models only the attribute form."""
    w = self._w
    if isinstance(key, str) and "." in key:
        if key in w.states:
            return _state_obj(w, key)
        return None
    raise KeyError(key)


def _states_getattr(self, domain):
    """`states.domain.object`: the interpreter's own answer, with the context of the last state change added to the state object (the lab facts of 26 Dec: a state object keeps the context of the call that
    changed its state; a no-change write keeps it; an attribute-only rewrite or a restart gives a new state object with a fresh context)."""
    w = self._w
    if domain.startswith("_") or not any(e.startswith(domain + ".") for e in w.states):
        raise AttributeError(domain)

    class _Domain:
        def __getattr__(inner, obj):
            eid = f"{domain}.{obj}"
            return _state_obj(w, eid) if eid in w.states else None
    return _Domain()


S._States.__getitem__ = _states_getitem
S._States.__getattr__ = _states_getattr
_ORIG_WORLD_SET = S.World.set


def _world_set(self, entity_id, state, attrs=None):
    """The context of each entity's last state change (world.ctx_of), recorded BEFORE the listeners run, from world.state_ctx (a test sets it around a person's call; the default is no user, as for an
    automation). A write that changes only the attributes makes a new state object with a fresh context (no user); a write that changes nothing keeps the context."""
    if not hasattr(self, "ctx_of"):
        self.ctx_of = {}
    old = self.states.get(entity_id)
    new = str(state)
    if old is None or old[0] != new:
        ctx = dict(getattr(self, "state_ctx", None) or {"user_id": None})
        if "id" not in ctx and not ctx.get("unreadable"):
            ctx["id"] = new_ctx_id("chg")                 # round 11: every state change has its own context id (a test or the dongle model sets state_ctx["id"] for a press)
        self.ctx_of[entity_id] = ctx
    elif attrs is not None and attrs != old[1]:
        self.ctx_of[entity_id] = {"user_id": None, "id": new_ctx_id("rew")}
    return _ORIG_WORLD_SET(self, entity_id, state, attrs)


S.World.set = _world_set


def kill(w: "S.World", entity: str, state: str = "unavailable") -> None:
    """Set a state AND drop its attributes (World.set keeps the old attributes when given an empty dict)."""
    w.states[entity] = (state, {})
    if not hasattr(w, "ctx_of"):
        w.ctx_of = {}
    w.ctx_of[entity] = {"user_id": None, "id": new_ctx_id("kill")}
    w.changed_at[entity] = w.t
    w.updated_at[entity] = w.t
    w.history.append((w.t, entity, state))
    w._changed()


def install_filters(w: "S.World") -> None:
    """Template filters the interpreter does not define and these packages use (all pure)."""
    env = w.env
    env.filters.setdefault("trim", lambda v: str(v).strip())
    env.filters.setdefault("string", lambda v: str(v))
    env.filters.setdefault("lower", lambda v: str(v).lower())
    env.filters.setdefault("upper", lambda v: str(v).upper())


def _as_list(v) -> list[str]:
    return [] if v is None else [str(x) for x in (v if isinstance(v, list) else [v])]


def _install_not_from() -> None:
    """The interpreter's `trigger: state` ignores `from`, `not_from` and `not_to` on a real entity (the _wp5_sim shim honours not_from only for template sensors, and no shim honours `from`).
    Home Assistant does not fire a state trigger whose previous state is not listed in `from`, is listed in `not_from`, or whose new state is listed in `not_to`. This wrapper drops such a
    firing before the automation runs, in this process only (the shared file is not changed). A trigger with a `from` that nothing satisfies therefore never fires here, as in Home Assistant."""
    if getattr(S._Automation, "_auto_not_from", False):
        return
    orig_fire = S._Automation.fire

    def fire(self, trigger):
        if trigger.get("platform") == "state":
            tr = next((t for i, t in enumerate(self.triggers) if t.get("id", str(i)) == trigger.get("id")), None)
            fr = _as_list((tr or {}).get("from"))
            if fr and (trigger.get("from_state") or {}).get("state") not in fr:
                return
            nf = [str(x) for x in ((tr or {}).get("not_from") or [])]
            if nf and (trigger.get("from_state") or {}).get("state") in nf:
                return
            nt = [str(x) for x in ((tr or {}).get("not_to") or [])]
            if nt and (trigger.get("to_state") or {}).get("state") in nt:
                return
            # the context of the state change, as Home Assistant gives it: who made the call (a test sets world.state_ctx before the change; the default is no user, as for an automation)
            trigger = dict(trigger)
            to_state = dict(trigger.get("to_state") or {})
            # round 11: the context recorded for THIS state change (world.ctx_of, written by the patched World.set just before the listeners run), so that its id is the one the state object keeps
            ctx = (getattr(self.ha.w, "ctx_of", {}) or {}).get(trigger.get("entity_id"))
            to_state["context"] = dict(ctx) if ctx is not None else dict(getattr(self.ha.w, "state_ctx", None) or {"user_id": None})
            trigger["to_state"] = to_state
        return orig_fire(self, trigger)

    S._Automation.fire = fire
    S._Automation._auto_not_from = True


_install_not_from()


def _install_call_context() -> None:
    """Round 11 (decision E-2; lab facts CID1 and CID5 of p96-lab2): a script run has the template variable `context`, and every state change that a service call of that run makes carries the run's context id.
    (1) a script that is started without a context (an automation's `script.name` action, a test) gets a fresh one with an id; (2) while an action of a run is executed, `world.call_ctx` is the run's `context`,
    so that the model of the dongle's start button can give the press the run's context id. A press made by a test directly (no run) has its own fresh id: it is another house automation's or a person's press."""
    if getattr(S.HA, "_auto_call_ctx", False):
        return
    orig_start = S.HA.start_script
    orig_action = S.HA._action

    def start_script(self, name, variables, on_done=None):
        variables = dict(variables)
        ctx = variables.get("context")
        ctx = dict(ctx) if isinstance(ctx, dict) else {"user_id": None}
        ctx.setdefault("id", new_ctx_id("run"))
        variables["context"] = ctx
        return orig_start(self, name, variables, on_done)

    def _action(self, act, v):
        gen = orig_action(self, act, v)
        ctx = v.get("context") if isinstance(v, dict) else None
        send_val, exc = None, None
        while True:
            saved = getattr(self.w, "call_ctx", None)
            self.w.call_ctx = ctx
            try:
                req = gen.throw(exc) if exc is not None else gen.send(send_val)
            except StopIteration as stop:
                return stop.value
            finally:
                self.w.call_ctx = saved
            exc = None
            try:
                send_val = yield req
            except GeneratorExit:
                gen.close()
                raise
            except BaseException as e:      # noqa: BLE001  (forwarded into the wrapped generator, as `yield from` does)
                exc, send_val = e, None

    S.HA.start_script = start_script
    S.HA._action = _action
    S.HA._auto_call_ctx = True


_install_call_context()

STUB_ALERT = {"input_text": {"stub_alerts": {"name": "stub alerts", "max": 255}},
              "script": {"ecco_alert_raise": {"alias": "stub of the alert raise script", "mode": "single", "sequence": [
                  {"action": "input_text.set_value", "target": {"entity_id": "input_text.stub_alerts"},
                   "data": {"value": "{{ (states('input_text.stub_alerts') ~ (key | default('')) ~ '|' ~ (level | default('')) ~ '|' ~ (event | default('')) ~ '|' ~ (text | default('')) ~ '#')[-250:] }}"}}]}}}


def new_world(pkgs: list[dict], start: str = START, stub_alert: bool = True) -> tuple["S.World", "S.HA"]:
    w = S.World(S.parse_local(start))
    install_filters(w)
    allp = [sim_copy(p) for p in pkgs] + ([copy.deepcopy(STUB_ALERT)] if stub_alert else [])
    ha = S.HA(w, allp)
    return w, ha


def run(w: "S.World", secs: float) -> None:
    w.run_until(w.t + secs)


def call(ha: "S.HA", w: "S.World", script: str, user: str | None = None, settle: float = 30.0, **fields) -> bool:
    """Start one script as a service call would: with its fields as variables and, when `user` is given, a context that carries that Home Assistant user
    (user=None is a call from an automation or a script: a context with no user). Runs the clock for `settle` seconds."""
    variables = dict(fields)
    variables["context"] = {"user_id": user}
    started = ha.start_script(script, variables)
    run(w, settle)
    return started


def seed_dongle(w: "S.World", build: str = "ecco-r1 build A; profile deye-8k; ESPHome 2026.8.2; config 0x1111aaaa", max_export: str = "3000.0") -> None:
    w.set("sensor.ecco_clock_dongle_ecco_build_identity", build)
    w.set("number.ecco_clock_dongle_dump_to_grid_max_grid_export", max_export)


# ---------------------------------------------------------------------------------------------------------------------------------------------
# the end-to-end world: the real Free Power schedule, its gate, the automatic path and the shared model of the dongle's Free Power start gate
# ---------------------------------------------------------------------------------------------------------------------------------------------
DEV = "ecco_clock_dongle_"
ACTIVE = f"binary_sensor.{DEV}free_power_active"
STATUS = f"sensor.{DEV}free_power_status"
ENDS_AT = f"sensor.{DEV}free_power_ends_at"
ENDBTN = f"button.{DEV}end_free_power_restore_now"
BUILD_A = "ecco-r1 build A; profile deye-8k; ESPHome 2026.8.2; config 0x1111aaaa"
PROPOSAL = dict(function="free_power", valid_hours=24, from_hhmm="09:00", to_hhmm="17:00", power_w=3000, minutes=60, runs_per_day=1, energy_wh=3000, lead_min=60)


def local(hhmm: str, day: str = "2026-12-28") -> float:
    return S.parse_local(f"{day} {hhmm}:00")


def set_rates(w, free_from="13:00", free_to="15:00", free_p=-1.0, other_p=30.0, day="2026-12-28", missing=None):
    """Half-hour published import rates for the whole of `day` and the next, free (p/kWh) between two local times."""
    ff, ft = local(free_from, day), local(free_to, day)
    base = local("00:00", day)
    slots = []
    for i in range(96):
        s = base + i * 1800
        if missing and any(a <= s < b for a, b in missing):
            continue
        slots.append({"s": int(s), "e": int(s + 1800), "p": free_p if ff <= s < ft else other_p})
    w.set("sensor.ecco_import_rates_ahead", "complete", {"published": slots})


class AutoDongle(S.Dongle):
    """The shared Free Power dongle model (_ha_script_sim.py, not edited) plus the End button, the lease's end time and the firmware's own restore wording. An addition of this suite family only."""

    def __init__(self, w, **k):
        super().__init__(w, **k)
        self.end_presses: list = []
        self.end_ignored: list = []                  # End presses made while the button was unavailable (Home Assistant skips a service call to an unavailable entity)
        self.button_last: dict = {S.E_PRESS: None, ENDBTN: None}      # the time of each button's last press, kept by Home Assistant's own button entity
        self.press_user: str | None = None           # the user whose call makes a press of the START button (None: an automation or a script it calls)
        w.set(ENDBTN, "unknown")
        w.set(ENDS_AT, "unknown")
        w.service_handlers["button.press"] = self._press_any

    def _press_any(self, entity, data):
        if entity == ENDBTN:
            if self.is_offline(self.w.t):
                self.end_ignored.append(self.w.t)
                return
            self.end_presses.append(self.w.t)
            self.button_last[ENDBTN] = self.w.t
            self.w.set(ENDBTN, S.local_str(self.w.t))
            if self.active:
                self.w.after(2.0, self._end)
            return
        if entity == S.E_PRESS:
            # Home Assistant's own button entity: its state is the time of the last press and it is written at the press, before the press reaches the device
            # (round 5, FPD-24: an unavailable button is skipped by the service call, so a press made while the link is down changes nothing)
            if not self.is_offline(self.w.t):
                self.button_last[S.E_PRESS] = self.w.t
                # round 9 (decision D-11 c): `press_user` is the Home Assistant user whose call makes the press: a person who started the start script himself (the nested press inherits his user id,
                # lab fact UID_SCRIPT_BY_HUMAN). None is a press made by an automation, or by a script an automation calls: no user (UID_AUTOMATION, UID_SCRIPT_BY_AUTOMATION).
                saved = getattr(self.w, "state_ctx", None)
                # round 11 (E-2): the press has a context id. Precedence: a context the caller set (a test: a person, an unreadable context) > the context of the script run that makes the call (its id: lab fact CID1)
                # > a fresh one (a press made by something else, for example another automation of the house). A test that sets only the user gets a fresh id.
                run_ctx = getattr(self.w, "call_ctx", None)
                if saved is not None:
                    ctx = dict(saved)
                elif run_ctx is not None:
                    ctx = {"user_id": run_ctx.get("user_id"), "id": run_ctx.get("id")}
                else:
                    ctx = {"user_id": None}
                if self.press_user is not None:
                    ctx["user_id"] = self.press_user
                if "id" not in ctx and not ctx.get("unreadable"):
                    ctx["id"] = new_ctx_id("press")
                self.w.state_ctx = ctx
                try:
                    self.w.set(S.E_PRESS, S.local_str(self.w.t))
                finally:
                    self.w.state_ctx = saved
        return self._press(entity, data)

    def _finish(self):
        super()._finish()
        if self.active:
            self._pub(ENDS_AT, S.local_str(self.ends_at))

    def set_offline(self, a: float, b: float, buttons_late: float | None = None) -> None:
        """The shared model's link drop, plus the lease's end time: it goes unavailable with the rest of the dongle and is published again when the link comes back (as every ESPHome entity is).
        Round 5, FPD-24: the START and END buttons go unavailable at the drop too, as every entity of the device does, and come back with the time of their last press (Home Assistant's button
        entity keeps it; it reads unknown when the button was never pressed). By default they come back just BEFORE the other entities (a button has no state to wait for, so it is available
        as soon as the device is connected again: the order the owner's Home Assistant is believed to follow, still to be proven on the real one). `buttons_late` (seconds after the
        link returns) models the other order: they come back AFTER the lease flag, so the lease flag reads on while the start button still reads unavailable."""
        super().set_offline(a, b)
        self.w.at(a, lambda: self.w.set(ENDS_AT, "unavailable"))
        self.w.at(b + 0.01, lambda: self.w.set(ENDS_AT, S.local_str(self.ends_at) if (self.active and self.ends_at) else "unknown"))

        def buttons_down():
            for e in (S.E_PRESS, ENDBTN):
                self.w.set(e, "unavailable")

        def buttons_up():
            for e in (S.E_PRESS, ENDBTN):
                last = self.button_last.get(e)
                self.w.set(e, S.local_str(last) if last is not None else "unknown")
        self.w.at(a, buttons_down)
        self.w.at(b - 0.001 if not buttons_late else b + float(buttons_late), buttons_up)

    def _end(self):
        if not self.active:
            return
        self.active = False
        self._pub(ACTIVE, "off")
        self._pub(STATUS, "RESTORED OK - original inverter settings verified")


def e2e_world(packages: list[dict], start: str = "2026-12-28 10:00:00", owner: str = OWNER, free=("13:00", "15:00")):
    """The packages (real YAML), the dongle model, and every reading the automatic path needs, all good. The permission is NOT given: the caller proposes and gives it."""
    w = S.World(S.parse_local(start))
    install_filters(w)
    pk = [sim_copy(p) for p in packages] + [copy.deepcopy(STUB_ALERT)]
    ha = S.HA(w, pk)
    d = AutoDongle(w)
    w.service_handlers["notify.mobile_app_OWNER_PHONE"] = lambda e, data: None      # the interpreter logs every call in world.service_log; the notify service has no entity target
    w.set("sensor.ecco_auto_boot_probe", "up")
    w.set(f"sensor.{DEV}ecco_build_identity", BUILD_A)
    w.set("input_text.ecco_auto_owner_user_id", owner)
    w.set("input_text.ecco_auto_ev_free_power_level", "LEFT_ALONE")
    w.set("input_text.ecco_auto_ev_free_power_firmware", BUILD_A)
    w.set("input_number.ecco_auto_ev_free_power_power_w", "3000.0")
    w.set("sensor.ecco_plan_export_hold", "clear")
    w.set("input_number.ecco_grid_import_ceiling_w", "11000.0")
    w.set("binary_sensor.ecco_readiness_profile_valid", "on")
    w.set("binary_sensor.ecco_readiness_live_match", "on")
    w.set("binary_sensor.ecco_alert_path_ready", "on")
    w.set("sensor.ecco_battery_soc", "40.0")
    w.set("sensor.ecco_config_battery_capacity", "30.0")
    w.set("sensor.ecco_config_maximum_grid_charge_power", "8000")
    w.set("binary_sensor.ecco_recovery_latch", "off")
    w.set("input_boolean.ecco_dump_to_grid_schedule_armed", "off")
    w.set("input_boolean.ecco_free_power_schedule_armed", "off")
    w.set("input_datetime.ecco_free_power_schedule_start", S.local_str(w.t + 20 * 3600))
    w.set("input_number.ecco_free_power_schedule_duration", "45.0")
    w.set("input_number.ecco_free_power_schedule_power", "2500.0")
    w.set("input_text.ecco_free_power_schedule_last_result", "")
    if free:
        set_rates(w, *free)
    ha.start()
    run(w, 180)
    return w, ha, d


def give_permission(ha, w, **override) -> None:
    fields = dict(PROPOSAL)
    fields.update(override)
    call(ha, w, "ecco_auto_perm_propose", user=OWNER, **fields)
    call(ha, w, "ecco_auto_perm_give", user=OWNER, function=fields["function"])


def mutants(text: str, edits: list[tuple[str, str, str]]) -> list[tuple[str, dict]]:
    """In-memory mutants of one package: (label, old, new); each old text must occur exactly once. Returns (label, parsed mutant)."""
    out = []
    for label, old, new in edits:
        assert text.count(old) == 1, f"mutant {label!r}: the old text occurs {text.count(old)} times"
        out.append((label, load_text(text.replace(old, new))))
    return out


if __name__ == "__main__":
    print("test_ecco_auto_support.py is a support module for the test_ecco_auto_*.py suites; it holds no checks.")
    sys.exit(0)


# This module is not a suite and holds no checks, but CI and the exit-code proof (registry/tests/test_offline_suite_exit_codes.py) read every test_*.py file.
# So it ends like every suite: a failure recorded at import time (none is) would exit non-zero. Run directly, it exits 0.
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED in the automatic path support:")
    for failure in FAILURES:
        print("  -", failure)
    sys.exit(1)
