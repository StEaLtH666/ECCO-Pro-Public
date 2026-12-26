"""Test model for the WP2 safety and notification packages (recovery latch gate, alerts, readiness, recovery scripts, Gentle guarded start).

ONE small, deterministic, FAIL-LOUD model of Home Assistant on the FPS1 clock (`_ha_script_sim.World`, reused unchanged: the virtual clock, the event queue, the
state store and the Jinja environment). What it adds to the older FPS1 interpreter, which supports script mode `single` only, and only `sensor` template entities:

  - template `sensor` AND `binary_sensor` entities, re-rendered after every state change and every minute, with `availability`, `delay_on` / `delay_off`, attributes and
    the entity id derived from the NAME (as Home Assistant does; the suites assert unique_id == object id);
  - helper domains input_boolean, input_number, input_text, input_datetime, input_select and timer (with `timer.finished`);
  - scripts in the modes single / restart / queued / parallel, `script.turn_on` with `variables`, a blocking `script.<name>` call, fields as variables;
  - automations in the modes single / restart / queued / parallel with the triggers state (to / from / not_to / not_from), event (with event_data), time_pattern
    (minutes and seconds "/n"), homeassistant start, webhook and template (false to true); trigger ids and the `trigger` template variable;
  - the actions condition, stop, variables, choose, if, repeat (count / while / until / for_each), delay, wait_template, event, service calls with
    continue_on_error; a service nobody registered raises ServiceNotFound and ends the run (continue_on_error does not cover it, as the Gentle package header says).
Anything outside this subset raises Unsupported. Home Assistant's behaviour is MODELLED as recalled, never verified on a real instance. No network, no hardware.

Two fidelity switches (review RC d61ffb4, HA-02 and HA-07; both are RECALLED behaviour, T-013 must prove them on a real instance):
  - `datetime_default`: what a date-and-time helper reads when it has no `initial` and nothing to restore. "today" (the default of this model since 14 Dec 2026) is today at
    00:00:00 local, which is what Home Assistant core is recalled to do; "1970" is the old assumption of this model (1970-01-01 00:00:00). Suites that depend on a
    never-set stamp must pass under BOTH.
  - `minute_refresh_delay`: seconds by which the template entities re-render AFTER the automations have looked at the new minute (0 = they render first, the old model;
    a positive value is the WORST ORDER Home Assistant may use, a template trigger or its first actions seeing the previous minute's chain of template states).
"""
from __future__ import annotations

import itertools
import re
from datetime import datetime, timedelta
from types import SimpleNamespace

import jinja2
import yaml

import _ha_script_sim as S

Unsupported = S.Unsupported
SimError = S.SimError
D = "ecco_clock_dongle"
START = 1795780800.0          # 2026-11-27 12:00:00 UTC, a whole minute (the simulator's local zone is UTC+1)


class ServiceNotFound(Exception):
    """A service nobody registered: Home Assistant ends the run (continue_on_error does not cover it)."""


class _Loader(yaml.SafeLoader):
    pass


_Loader.add_constructor("!secret", lambda loader, node: "SECRET:" + loader.construct_scalar(node))


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def load_yaml(path_or_text: str):
    text = path_or_text
    if "\n" not in text and text.endswith((".yaml", ".yml")):
        with open(text, encoding="utf-8") as f:
            text = f.read()
    return yaml.load(text, Loader=_Loader)


def _dur(value, world, v) -> float:
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, dict):
        return (float(world.render_native(value.get("hours", 0), v)) * 3600 + float(world.render_native(value.get("minutes", 0), v)) * 60
                + float(world.render_native(value.get("seconds", 0), v)) + float(world.render_native(value.get("milliseconds", 0), v)) / 1000)
    h, m, s = (float(x) for x in str(world.render(value, v)).split(":"))
    return h * 3600 + m * 60 + s


class _TemplateEntity:
    def __init__(self, domain: str, cfg: dict):
        self.domain = domain
        self.cfg = cfg
        self.eid = f"{domain}.{slug(cfg['name'])}"
        self.unique_id = cfg.get("unique_id")
        self.published = None        # the state the entity shows
        self.pending = None          # (target, token) of a delayed flip
        self.token = 0


class _StatesPlus(S._States):
    """`states('x')`, `states.domain.object` and `states['domain.object']` (the last one is what Home Assistant allows for a full entity id; None when it does not exist)."""

    def __getattr__(self, name: str):
        if "." in name and not name.startswith("_"):
            w = self._w
            if name not in w.states:
                return None
            return S._StateObj(w.states[name][0], w.changed_at.get(name, 0.0), w.updated_at.get(name))
        return super().__getattr__(name)


class Sim(S.World):
    """One virtual Home Assistant with the loaded packages."""

    DATETIME_DEFAULT = "today"                  # class default of the switch described in the module docstring: "today" or "1970"
    MINUTE_REFRESH_DELAY = 0.0

    def __init__(self, t0: float = START, datetime_default: str | None = None, minute_refresh_delay: float | None = None):
        super().__init__(t0)
        self.datetime_default = datetime_default or self.DATETIME_DEFAULT
        if self.datetime_default not in ("today", "1970"):
            raise Unsupported(f"datetime_default {self.datetime_default}")
        self.minute_refresh_delay = self.MINUTE_REFRESH_DELAY if minute_refresh_delay is None else float(minute_refresh_delay)
        env = self.env
        env.globals["states"] = _StatesPlus(self)
        env.globals.update(has_value=self._has_value, is_number=self._is_number, iif=self._iif, today_at=self._today_at, timedelta=timedelta,
                           as_datetime=self._as_datetime)
        env.filters.update({
            "regex_replace": lambda v, find="", replace="", ignorecase=False: re.sub(find, replace, str(v), flags=re.I if ignorecase else 0),
            "regex_match": lambda v, find="": re.match(find, str(v)) is not None,
            "iif": self._iif,
            "is_number": self._is_number,
            "as_timestamp": self.as_timestamp,
            "from_json": __import__("json").loads,
            "bool": self._bool,
        })
        env.tests["match"] = lambda v, find="": re.match(find, str(v)) is not None
        self.entities: list[_TemplateEntity] = []
        self.automations: list[_Automation] = []
        self.scripts: dict[str, "_Script"] = {}
        self.timers: dict[str, dict] = {}
        self.selects: dict[str, list] = {}
        self.services: dict[str, object] = {}       # "domain.service" -> callable(entity_ids, data) | True (record only)
        self.events: list[tuple[float, str, dict]] = []
        self.template_errors: list[tuple[str, str]] = []
        self.unsupported_calls: list[str] = []
        self._refreshing = False
        self._dirty = False
        self._run_seq = itertools.count(1)
        self.listeners.append(self._on_change)
        self.dead = False
        # ramp25 round 3: homeassistant.save_persistent_states (Home Assistant's own state-file write, a core service of the homeassistant integration) is called by the alert package's latch-persist
        # automation (H2-RS-01); registered here as a default record-only service so that every suite that loads ecco_alerts.yaml stops seeing an aborted persist run (a model warning) on each latch change
        for svc in ("persistent_notification.create", "persistent_notification.dismiss", "homeassistant.save_persistent_states"):
            self.services.setdefault(svc, True)

    # ---- template helper functions ---------------------------------------------------------------------------------
    def _has_value(self, eid):
        return self.state(eid) not in ("unknown", "unavailable", "none", "")

    @staticmethod
    def _is_number(v):
        try:
            f = float(v)
            return f == f and f not in (float("inf"), float("-inf"))
        except (TypeError, ValueError):
            return False

    @staticmethod
    def _bool(value, default=False):
        """Home Assistant's bool filter: true / yes / on / 1 / enable are True, false / no / off / 0 / disable are False, anything else is the default."""
        if isinstance(value, bool):
            return value
        if isinstance(value, (int, float)):
            return bool(value)
        s = str(value).strip().lower()
        if s in ("true", "yes", "on", "1", "enable"):
            return True
        if s in ("false", "no", "off", "0", "disable"):
            return False
        return default

    @staticmethod
    def _iif(cond, yes=True, no=False, none=None):
        return yes if cond else no

    def _today_at(self, hhmm="00:00"):
        h, m = (int(x) for x in str(hhmm).split(":")[:2])
        return self.now().replace(hour=h, minute=m, second=0, microsecond=0)

    @staticmethod
    def _as_datetime(v):
        return datetime.fromisoformat(str(v))

    # ---- loading ---------------------------------------------------------------------------------------------------------
    def load(self, *packages) -> "Sim":
        """Load package texts, paths or parsed dicts (several are merged by domain). Call `start()` afterwards."""
        for pk in packages:
            if isinstance(pk, str):
                pk = load_yaml(pk)
            self._load_one(pk)
        return self

    def _load_one(self, pk: dict):
        known = {"input_boolean", "input_number", "input_text", "input_datetime", "input_select", "timer", "template", "script", "automation", "sensor"}
        unknown = set(pk) - known
        if unknown:
            raise Unsupported(f"package keys {sorted(unknown)}")
        for k, v in (pk.get("input_boolean") or {}).items():
            self.states.setdefault(f"input_boolean.{k}", ("on" if (v or {}).get("initial") else "off", {}))
        for k, v in (pk.get("input_number") or {}).items():
            v = v or {}
            self.states.setdefault(f"input_number.{k}", (f"{float(v.get('initial', v.get('min', 0)))}", {"min": v.get("min"), "max": v.get("max"), "step": v.get("step", 1)}))
        for k, v in (pk.get("input_text") or {}).items():
            v = v or {}
            self.text_max[f"input_text.{k}"] = int(v.get("max", 100))
            self.states.setdefault(f"input_text.{k}", (str(v.get("initial", "")), {}))
        for k, v in (pk.get("input_datetime") or {}).items():
            v = v or {}
            day = S.local_str(self.t)[:10] if self.datetime_default == "today" else "1970-01-01"
            if v.get("has_date") and v.get("has_time"):
                init = str(v.get("initial", f"{day} 00:00:00"))
            elif v.get("has_time"):
                init = str(v.get("initial", "00:00:00"))
            else:
                init = str(v.get("initial", day))
            self.states.setdefault(f"input_datetime.{k}", (init, {}))
        for k, v in (pk.get("input_select") or {}).items():
            self.selects[f"input_select.{k}"] = list(v["options"])
            self.states.setdefault(f"input_select.{k}", (str(v.get("initial", v["options"][0])), {}))
        for k, v in (pk.get("timer") or {}).items():
            self.timers[f"timer.{k}"] = {"duration": _dur((v or {}).get("duration", "0:00:00"), self, {}), "end": None, "token": 0}
            self.states.setdefault(f"timer.{k}", ("idle", {}))
        for blk in pk.get("template") or []:
            for kind, items in blk.items():
                if kind not in ("sensor", "binary_sensor"):
                    raise Unsupported(f"template {kind}")
                for it in items:
                    for key in it:
                        if key not in {"name", "unique_id", "state", "availability", "delay_on", "delay_off", "device_class", "icon", "attributes",
                                       "unit_of_measurement", "state_class"}:
                            raise Unsupported(f"template key {key}")
                    self.entities.append(_TemplateEntity(kind, it))
        for k, v in (pk.get("script") or {}).items():
            self.scripts[k] = _Script(self, k, v)
            self.states.setdefault(f"script.{k}", ("off", {}))
        for a in pk.get("automation") or []:
            self.automations.append(_Automation(self, a))
            self.states.setdefault(f"automation.{slug(a.get('alias', a['id']))}", ("on", {}))

    def start(self) -> "Sim":
        """homeassistant start: render every template entity once, arm the automations, fire the start triggers."""
        self.refresh()
        for a in self.automations:
            a.arm()
        self.refresh()
        for a in self.automations:
            a.on_start()
        self._schedule_patterns()
        return self

    def stop(self):
        """Home Assistant goes down: nothing of this instance runs again."""
        self.dead = True
        for a in self.automations:
            a.ready = False
        for sc in self.scripts.values():
            sc.kill_all()
        if self._on_change in self.listeners:
            self.listeners.remove(self._on_change)

    # ---- template entities ------------------------------------------------------------------------------------------------
    def _render_entity(self, te: _TemplateEntity):
        cfg = te.cfg
        try:
            if "availability" in cfg and not S._truthy(self.render_native(cfg["availability"], {})):
                return "unavailable", {}
            raw = self.render_native(cfg["state"], {})
            attrs = {k: self.render_native(v, {}) for k, v in (cfg.get("attributes") or {}).items()}
        except (jinja2.TemplateError, S.SimError, ValueError, TypeError, ZeroDivisionError, KeyError, AttributeError) as exc:
            self.template_errors.append((te.eid, f"{type(exc).__name__}: {exc}"))
            return "unavailable", {}
        if te.domain == "binary_sensor":
            return ("on" if S._truthy(raw) else "off"), attrs
        return ("unknown" if raw is None else str(raw).strip()), attrs

    def refresh(self):
        """Re-render every template entity until nothing changes (a template may read another one)."""
        if self._refreshing:
            self._dirty = True
            return
        self._refreshing = True
        try:
            for _ in range(12):
                self._dirty = False
                for te in self.entities:
                    new, attrs = self._render_entity(te)
                    self._apply(te, new, attrs)
                if not self._dirty:
                    break
            else:
                raise SimError("template entities do not settle (a loop)")
        finally:
            self._refreshing = False

    def _apply(self, te: _TemplateEntity, new: str, attrs: dict):
        delay = None
        if te.published is not None and new != te.published and te.domain == "binary_sensor":
            delay = te.cfg.get("delay_on") if new == "on" else te.cfg.get("delay_off") if new == "off" else None
        if delay is not None:
            secs = _dur(delay, self, {})
            if te.pending is None or te.pending[0] != new:
                te.token += 1
                tok = te.token
                te.pending = (new, tok)

                def flip(te=te, tok=tok, new=new):
                    if te.pending == (new, tok):
                        te.pending = None
                        n2, a2 = self._render_entity(te)
                        if n2 == new:
                            te.published = n2
                            self.set(te.eid, n2, a2)
                self.after(secs, flip)
            return
        if te.pending is not None and te.pending[0] != new:
            te.pending = None                        # the condition ended before the delay: cancelled
        if te.pending is not None:
            return
        te.published = new
        old = self.states.get(te.eid)
        if old is None or old[0] != new or old[1] != attrs:
            self._dirty = True
            self.set(te.eid, new, attrs)
            if not attrs and self.states.get(te.eid, (None, {}))[1]:
                # a template entity that turns unavailable (or has no attributes) keeps NO attributes; World.set keeps the old ones for an empty dict
                self.states[te.eid] = (new, {})

    def _on_change(self, kind):
        if self.dead:
            return
        if kind == "minute" and self.minute_refresh_delay > 0:
            # the worst order: the automations see the new minute first, the template entities re-render a moment later
            for a in list(self.automations):
                a.poll(kind)
            self.after(self.minute_refresh_delay, self.refresh)
            return
        self.refresh()
        for a in list(self.automations):
            a.poll(kind)

    def state(self, entity_id: str) -> str:
        return self.states.get(entity_id, ("unknown", {}))[0]

    # ---- events ---------------------------------------------------------------------------------------------------------
    def fire_event(self, event_type: str, data: dict | None = None):
        data = dict(data or {})
        self.events.append((self.t, event_type, data))
        for a in list(self.automations):
            a.on_event(event_type, data)

    def events_of(self, event_type: str) -> list[dict]:
        return [d for (_t, et, d) in self.events if et == event_type]

    def webhook(self, webhook_id: str, payload: dict):
        # Home Assistant hands the automation the body AFTER a JSON decode: only JSON types arrive (an integer stays an int, 1.0 stays a float, a tuple is a list, a key is text)
        payload = __import__("json").loads(__import__("json").dumps(payload))
        for a in list(self.automations):
            a.on_webhook("SECRET:" + webhook_id if not webhook_id.startswith("SECRET:") else webhook_id, payload)

    # ---- services ---------------------------------------------------------------------------------------------------------
    def call(self, service: str, entity_ids: list, data: dict) -> None:
        self.service_log.append((self.t, service, ",".join(entity_ids), dict(data)))
        domain, _, svc = service.partition(".")
        if self.fail_services.get(service, 0) > 0:
            self.fail_services[service] -= 1
            raise S.ServiceError(service)
        if service == "persistent_notification.create":
            nid = str(data.get("notification_id", "default"))
            self.notifications[nid] = {"title": data.get("title", ""), "message": data.get("message", "")}
            self.notification_log.append((self.t, "create", nid, str(data.get("title", ""))))
            return
        if service == "persistent_notification.dismiss":
            nid = str(data.get("notification_id", "default"))
            if self.notifications.pop(nid, None) is not None:
                self.notification_log.append((self.t, "dismiss", nid, ""))
            return
        handler = self.services.get(service)
        if callable(handler):
            handler(entity_ids, data)
            return
        if handler is True:
            return
        if domain == "input_text" and svc == "set_value":
            for e in entity_ids:
                v = str(data["value"])
                if len(v) > self.text_max.get(e, 100):
                    self.warnings.append(f"{self.t:.3f} input_text {e}: invalid value of length {len(v)} (kept old)")
                    continue
                self.set(e, v)
        elif domain == "input_boolean" and svc in ("turn_on", "turn_off"):
            for e in entity_ids:
                self.set(e, "on" if svc == "turn_on" else "off")
        elif domain == "input_number" and svc == "set_value":
            for e in entity_ids:
                self.set(e, f"{float(data['value'])}")
        elif domain == "input_select" and svc == "select_option":
            for e in entity_ids:
                if data["option"] not in self.selects[e]:
                    raise S.ServiceError(f"{e}: no option {data['option']}")
                self.set(e, data["option"])
        elif domain == "input_datetime" and svc == "set_datetime":
            for e in entity_ids:
                if "datetime" in data:
                    self.set(e, str(data["datetime"]))
                elif "timestamp" in data:
                    self.set(e, S.local_str(float(data["timestamp"])))
                else:
                    raise Unsupported(f"set_datetime {sorted(data)}")
        elif domain == "timer" and svc in ("start", "cancel", "finish"):
            for e in entity_ids:
                self._timer(e, svc, data)
        else:
            self.unsupported_calls.append(service)
            raise ServiceNotFound(service)

    def _timer(self, eid: str, svc: str, data: dict):
        tm = self.timers[eid]
        tm["token"] += 1
        tok = tm["token"]
        if svc == "start":
            secs = _dur(data["duration"], self, {}) if "duration" in data else tm["duration"]
            tm["end"] = self.t + secs
            self.set(eid, "active")

            def fin():
                if tm["token"] == tok:
                    tm["end"] = None
                    self.set(eid, "idle")
                    self.fire_event("timer.finished", {"entity_id": eid})
            self.after(secs, fin)
        elif svc == "cancel":
            tm["end"] = None
            self.set(eid, "idle")
            self.fire_event("timer.cancelled", {"entity_id": eid})
        else:
            tm["end"] = None
            self.set(eid, "idle")
            self.fire_event("timer.finished", {"entity_id": eid})

    # ---- running ------------------------------------------------------------------------------------------------------------
    def _schedule_patterns(self):
        for a in self.automations:
            a.schedule_patterns()

    def advance(self, seconds: float):
        self.run_until(self.t + seconds)

    def settle(self):
        """Run everything that is due now (queued zero-delay steps)."""
        self.run_until(self.t)

    def set_state(self, entity_id: str, state, attrs: dict | None = None):
        """A test write (a dongle entity changing) followed by the zero-delay work it causes."""
        self.set(entity_id, state, attrs)
        self.settle()

    def calls(self, prefix: str) -> list[tuple]:
        return [c for c in self.service_log if c[1].startswith(prefix)]

    def run_script(self, name: str, variables: dict | None = None, wait: float = 0.0):
        self.scripts[name].start(dict(variables or {}))
        self.settle()
        if wait:
            self.advance(wait)


class _Run:
    def __init__(self):
        self.alive = True
        self.waiters: list = []


class _Script:
    def __init__(self, sim: Sim, name: str, cfg: dict):
        self.sim, self.name, self.cfg = sim, name, cfg
        self.mode = cfg.get("mode", "single")
        if self.mode not in ("single", "restart", "queued", "parallel"):
            raise Unsupported(f"script mode {self.mode}")
        self.runs: list[_Run] = []
        self.queue: list = []
        self.count = 0

    def kill_all(self):
        for r in list(self.runs):
            r.alive = False
        self.runs.clear()

    def start(self, variables: dict, on_done=None) -> bool:
        sim = self.sim
        if self.runs and self.mode == "single":
            sim.warnings.append(f"{sim.t:.3f} script.{self.name} already running")
            if on_done:
                on_done()
            return False
        if self.runs and self.mode == "queued":
            self.queue.append((variables, on_done))
            return True
        if self.runs and self.mode == "restart":
            self.kill_all()
        run = _Run()
        self.runs.append(run)
        self.count += 1
        sim.set(f"script.{self.name}", "on", {"current": len(self.runs)})
        v = dict(variables)
        for fname, fld in (self.cfg.get("fields") or {}).items():
            if fname not in v and isinstance(fld, dict) and "default" in fld:
                v[fname] = fld["default"]
        v.setdefault("this", {})

        def done(err=None):
            if run in self.runs:
                self.runs.remove(run)
            sim.set(f"script.{self.name}", "on" if self.runs else "off", {"current": len(self.runs)})
            if on_done:
                on_done(err) if err is not None else on_done()
            if not self.runs and self.queue:
                nv, nd = self.queue.pop(0)
                sim.after(0, lambda: self.start(nv, nd))

        _drive(sim, run, _seq(sim, run, self.cfg["sequence"], v, self.cfg.get("variables")), done)
        return True


def _drive(sim: Sim, run: _Run, gen, done):
    def step(value=None, error=None):
        if sim.dead or not run.alive:
            return
        try:
            req = gen.throw(error) if error is not None else gen.send(value)
        except (StopIteration, S.StopRun):
            done()
            return
        except (S.ServiceError, ServiceNotFound) as exc:
            sim.warnings.append(f"{sim.t:.3f} run aborted by {type(exc).__name__}: {exc}")
            done(exc)
            return
        kind = req[0]
        if kind == "delay":
            sim.after(req[1], lambda: step(None))
        elif kind == "wait":
            pred, timeout = req[1], req[2]
            if pred():
                sim.after(0, lambda: step(True))
                return
            flag = {"done": False}

            def resume(ok):
                if flag["done"]:
                    return
                flag["done"] = True
                sim.after(0, lambda: step(ok))
            entry = (pred, resume)
            sim.waiters.append(entry)

            def on_timeout():
                if entry in sim.waiters:
                    sim.waiters.remove(entry)
                resume(False)
            sim.after(timeout, on_timeout)
        elif kind == "call":
            def child_done(err=None, coe=req[3]):
                if err is not None and not coe:
                    sim.after(0, lambda: step(None, err))
                else:
                    sim.after(0, lambda: step(None))
            sim.scripts[req[1]].start(req[2], on_done=child_done)
        else:
            raise Unsupported(f"yield {kind}")
    sim.after(0, step)


def _render_vars(sim: Sim, spec: dict, variables: dict) -> dict:
    out = dict(variables)
    for k, val in spec.items():
        out[k] = sim.render_native(val, out) if isinstance(val, str) else val
    return out


def _seq(sim: Sim, run: _Run, actions, variables, script_vars=None):
    if script_vars:
        variables = _render_vars(sim, script_vars, variables)
    for act in actions:
        variables = yield from _action(sim, run, act, variables)


def _data(sim: Sim, data, v):
    if isinstance(data, dict):
        return {k: _data(sim, x, v) for k, x in data.items()}
    if isinstance(data, list):
        return [_data(sim, x, v) for x in data]
    if isinstance(data, str):
        return sim.render_native(data, v)
    return data


def _action(sim: Sim, run: _Run, act: dict, v: dict):
    keys = set(act) - {"alias", "enabled", "continue_on_error", "id"}
    if act.get("enabled") is False:
        return v
    if "condition" in keys:
        if not cond(sim, [act], v):
            raise S.StopRun("condition")
        return v
    if "stop" in keys:
        raise S.StopRun(str(act["stop"]))
    if "variables" in keys:
        return _render_vars(sim, act["variables"], v)
    if "choose" in keys:
        for br in act["choose"]:
            if cond(sim, br["conditions"], v):
                yield from _seq(sim, run, br["sequence"], dict(v))
                return v
        if "default" in act:
            yield from _seq(sim, run, act["default"], dict(v))
        return v
    if "if" in keys:
        if cond(sim, act["if"], v):
            yield from _seq(sim, run, act["then"], dict(v))
        elif "else" in act:
            yield from _seq(sim, run, act["else"], dict(v))
        return v
    if "repeat" in keys:
        r = act["repeat"]
        if "for_each" in r:
            items = sim.render_native(r["for_each"], v) if isinstance(r["for_each"], str) else r["for_each"]
            for i, item in enumerate(items, 1):
                yield from _seq(sim, run, r["sequence"], dict(v, repeat={"index": i, "first": i == 1, "item": item}))
            return v
        index = 0
        count = int(sim.render_native(r["count"], v)) if "count" in r else None
        while True:
            index += 1
            if count is not None and index > count:
                return v
            if "while" in r and not cond(sim, r["while"], dict(v, repeat={"index": index})):
                return v
            iv = dict(v, repeat={"index": index, "first": index == 1})
            yield from _seq(sim, run, r["sequence"], dict(iv))
            if "until" in r and cond(sim, r["until"], iv):
                return v
    if "delay" in keys:
        yield ("delay", _dur(act["delay"], sim, v))
        return v
    if "wait_template" in keys:
        tpl = act["wait_template"]
        timeout = _dur(act.get("timeout", "00:00:00"), sim, v)
        if timeout <= 0:
            raise Unsupported("wait_template without a timeout")
        ok = yield ("wait", lambda: S._truthy(sim.render_native(tpl, v)), timeout)
        return dict(v, wait={"completed": bool(ok)})
    if "event" in keys:
        sim.fire_event(str(sim.render(act["event"], v)), _data(sim, act.get("event_data") or {}, v))
        return v
    if "action" in keys:
        service = act["action"]
        data = _data(sim, act.get("data") or {}, v)
        target = (act.get("target") or {}).get("entity_id", [])
        ents = target if isinstance(target, list) else [target]
        ents = [str(sim.render_native(x, v)) if isinstance(x, str) and "{{" in x else x for x in ents]
        if service == "script.turn_on":
            for e in ents:
                sim.scripts[e.split(".", 1)[1]].start(dict(data.get("variables") or {}))
            return v
        if service.startswith("script.") and service.split(".", 1)[1] in sim.scripts:
            yield ("call", service.split(".", 1)[1], dict(data), bool(act.get("continue_on_error")))
            return v
        try:
            sim.call(service, ents, data)
        except S.ServiceError:
            if not act.get("continue_on_error"):
                raise
            sim.warnings.append(f"{sim.t:.3f} {service} raised (continue_on_error)")
        return v
    raise Unsupported(f"action {sorted(keys)}")


def cond(sim: Sim, conds, v) -> bool:
    if isinstance(conds, (dict, str)):
        conds = [conds]
    for c in conds:
        if isinstance(c, str):                       # a bare template string is a template condition
            if not S._truthy(sim.render_native(c, v)):
                return False
            continue
        kind = c.get("condition")
        if kind == "state":
            want = c["state"] if isinstance(c["state"], list) else [c["state"]]
            ents = c["entity_id"] if isinstance(c["entity_id"], list) else [c["entity_id"]]
            if not all(sim.state(e) in [str(x) for x in want] for e in ents):
                return False
        elif kind == "template":
            if not S._truthy(sim.render_native(c["value_template"], v)):
                return False
        elif kind == "or":
            if not any(cond(sim, x, v) for x in c["conditions"]):
                return False
        elif kind == "and":
            if not all(cond(sim, x, v) for x in c["conditions"]):
                return False
        elif kind == "not":
            if any(cond(sim, x, v) for x in c["conditions"]):
                return False
        elif kind == "trigger":
            ids = c["id"] if isinstance(c["id"], list) else [c["id"]]
            if str((v.get("trigger") or {}).get("id")) not in [str(i) for i in ids]:
                return False
        else:
            raise Unsupported(f"condition {kind}")
    return True


class _Automation:
    def __init__(self, sim: Sim, cfg: dict):
        self.sim, self.cfg = sim, cfg
        self.id = cfg["id"]
        self.mode = cfg.get("mode", "single")
        if self.mode not in ("single", "restart", "queued", "parallel"):
            raise Unsupported(f"automation mode {self.mode}")
        self.triggers = cfg.get("triggers") or []
        for tr in self.triggers:
            if tr.get("trigger") not in ("state", "event", "time_pattern", "homeassistant", "webhook", "template"):
                raise Unsupported(f"trigger {tr.get('trigger')}")
            if tr.get("trigger") == "state" and ("for" in tr or "attribute" in tr):
                raise Unsupported("state trigger with for / attribute")
        self.runs: list[_Run] = []
        self.queue: list = []
        self.ready = False
        self.fired: list[tuple[float, str]] = []
        self.dropped: list[tuple[float, str]] = []
        self._last: dict = {}
        self._tpl: dict[int, bool] = {}
        self.disabled: set = set()                    # test hook: ids of triggers that are lost

    def arm(self):
        self.ready = True
        self._last = dict(self.sim.states)
        for i, tr in enumerate(self.triggers):
            if tr["trigger"] == "template":
                self._tpl[i] = S._truthy(self.sim.render_native(tr["value_template"], {}))

    def on_start(self):
        for i, tr in enumerate(self.triggers):
            if tr["trigger"] == "homeassistant" and tr.get("event") == "start":
                self.fire({"id": tr.get("id", str(i)), "platform": "homeassistant", "event": "start"})

    def schedule_patterns(self):
        sim = self.sim
        for i, tr in enumerate(self.triggers):
            if tr["trigger"] != "time_pattern":
                continue
            if "seconds" in tr:
                step = float(str(tr["seconds"]).lstrip("/"))
                self._pattern_loop(i, tr, step, seconds=True)
            # minutes patterns are checked on the minute tick in poll()

    def _pattern_loop(self, i, tr, step, seconds):
        sim = self.sim

        def tick():
            if not self.ready or sim.dead:
                return
            self.fire({"id": tr.get("id", str(i)), "platform": "time_pattern"})
            sim.after(step, tick)
        sim.after(step - (sim.t % step), tick)

    def poll(self, kind):
        if not self.ready:
            return
        sim = self.sim
        for i, tr in enumerate(self.triggers):
            t = tr["trigger"]
            tid = tr.get("id", str(i))
            if t == "template":
                val = S._truthy(sim.render_native(tr["value_template"], {}))
                was = self._tpl.get(i, False)
                self._tpl[i] = val
                if val and not was and tid not in self.disabled:
                    self.fire({"id": tid, "platform": "template"})
            elif t == "time_pattern" and kind == "minute" and "minutes" in tr and "seconds" not in tr:
                step = int(str(tr["minutes"]).lstrip("/"))
                if int(sim.t // 60) % step == 0 and tid not in self.disabled:
                    self.fire({"id": tid, "platform": "time_pattern"})
            elif t == "state" and kind == "state":
                ents = tr["entity_id"] if isinstance(tr["entity_id"], list) else [tr["entity_id"]]
                for ent in ents:
                    new = sim.states.get(ent, ("unknown", {}))
                    old = self._last.get(ent, ("unknown", {}))
                    if new[0] == old[0]:
                        continue                          # only a change of the STATE triggers (never an attribute alone)
                    if "to" in tr and tr["to"] is not None and str(new[0]) not in [str(x) for x in (tr["to"] if isinstance(tr["to"], list) else [tr["to"]])]:
                        continue
                    if "from" in tr and tr["from"] is not None and str(old[0]) not in [str(x) for x in (tr["from"] if isinstance(tr["from"], list) else [tr["from"]])]:
                        continue
                    if "not_to" in tr and str(new[0]) in [str(x) for x in (tr["not_to"] if isinstance(tr["not_to"], list) else [tr["not_to"]])]:
                        continue
                    if "not_from" in tr and str(old[0]) in [str(x) for x in (tr["not_from"] if isinstance(tr["not_from"], list) else [tr["not_from"]])]:
                        continue
                    if tid in self.disabled:
                        continue
                    self.fire({"id": tid, "platform": "state", "entity_id": ent,
                               "to_state": {"state": new[0], "attributes": dict(new[1]), "entity_id": ent},
                               "from_state": {"state": old[0], "attributes": dict(old[1]), "entity_id": ent}})
        if kind == "state":
            self._last = dict(sim.states)

    def on_event(self, event_type: str, data: dict):
        if not self.ready:
            return
        for i, tr in enumerate(self.triggers):
            if tr["trigger"] != "event" or tr.get("event_type") != event_type:
                continue
            want = tr.get("event_data") or {}
            if all(str(data.get(k)) == str(v) for k, v in want.items()) and tr.get("id", str(i)) not in self.disabled:
                self.fire({"id": tr.get("id", str(i)), "platform": "event", "event": {"event_type": event_type, "data": dict(data)}})

    def on_webhook(self, webhook_id: str, payload: dict):
        if not self.ready:
            return
        for i, tr in enumerate(self.triggers):
            if tr["trigger"] == "webhook" and tr.get("webhook_id") == webhook_id:
                self.fire({"id": tr.get("id", str(i)), "platform": "webhook", "json": dict(payload)})

    def fire(self, trigger: dict):
        sim = self.sim
        if sim.dead:
            return
        variables = {"trigger": trigger, "this": {}}
        if self.runs and self.mode == "single":
            self.dropped.append((sim.t, str(trigger["id"])))
            sim.warnings.append(f"{sim.t:.3f} automation {self.id} already running (trigger {trigger['id']} dropped)")
            return
        if self.runs and self.mode == "queued":
            if len(self.queue) < int(self.cfg.get("max", 10)):
                self.queue.append(trigger)
            return
        if self.runs and self.mode == "parallel" and len(self.runs) >= int(self.cfg.get("max", 10)):
            # hafix round 3: Home Assistant drops a trigger beyond `max` parallel runs (its own default is 10); until now the model let any number run
            self.dropped.append((sim.t, str(trigger["id"])))
            sim.warnings.append(f"{sim.t:.3f} automation {self.id} maximum number of runs exceeded (trigger {trigger['id']} dropped)")
            return
        if self.runs and self.mode == "restart":
            for r in self.runs:
                r.alive = False
            self.runs.clear()
        try:
            variables = _render_vars(sim, self.cfg.get("variables") or {}, variables)
            if not cond(sim, self.cfg.get("conditions") or [], variables):
                return
        except (jinja2.TemplateError, S.SimError) as exc:
            sim.template_errors.append((f"automation.{self.id}", f"{type(exc).__name__}: {exc}"))
            return
        self.fired.append((sim.t, str(trigger["id"])))
        run = _Run()
        self.runs.append(run)

        def done(err=None):
            if run in self.runs:
                self.runs.remove(run)
            if self.queue and not self.runs:
                nxt = self.queue.pop(0)
                sim.after(0, lambda: self.fire(nxt))

        _drive(sim, run, _seq(sim, run, self.cfg["actions"], variables), done)


def new_world(*packages, t0: float = START, start: bool = True, datetime_default: str | None = None, minute_refresh_delay: float | None = None) -> Sim:
    sim = Sim(t0, datetime_default, minute_refresh_delay)
    sim.load(*packages)
    if start:
        sim.start()
        sim.settle()
    return sim


# ======================================================================================================================================================================
# Scenario state packs: the dongle entities of the contract (section 3) in a healthy R1 system, and the HA entities the WP2 packages read from other packages.
# (WP1 publishes registry/tests/fixtures/ecco_r1_states.json at its delivery step D1; these packs are the same scenarios written from the contract's names.)
# ======================================================================================================================================================================
def d(domain: str, obj: str) -> str:
    return f"{domain}.{D}_{obj}"


NORMAL = {
    d("binary_sensor", "telemetry_online"): "on",
    d("binary_sensor", "configuration_online"): "on",
    d("sensor", "ecco_r1_contract"): "ecco-r1/1.0",
    d("binary_sensor", "ecco_recovery_required"): "off",
    d("sensor", "ecco_recovery_state"): "NONE",
    d("sensor", "ecco_recovery_reason"): "NONE",
    d("sensor", "ecco_recovery_result"): "NONE",
    d("sensor", "ecco_recovery_held_back"): "NONE",
    d("sensor", "ecco_recovery_status"): "ECCO is normal.",
    d("binary_sensor", "ecco_recovery_unresolved_fault"): "off",
    d("binary_sensor", "ecco_recovery_ready"): "off",
    d("sensor", "ecco_recovery_event_seq"): "7",
    d("sensor", "ecco_f4_state"): "NONE",
    d("sensor", "ecco_f4_last_reason"): "NONE",
    d("sensor", "ecco_gentle_stop_state"): "NONE",
    d("sensor", "ecco_supervision_state"): "SUPERVISED",
    d("sensor", "ecco_supervision_supervised_s"): "3600",
    d("binary_sensor", "ecco_deadman_armed"): "off",
    d("binary_sensor", "ecco_import_data_trusted"): "on",
    d("binary_sensor", "ecco_inverter_link_ok"): "on",
    d("binary_sensor", "ecco_urm_ready"): "on",
    d("binary_sensor", "ecco_fall" "back_profile_valid"): "on",
    d("binary_sensor", "ecco_fall" "back_live_match"): "on",
    "binary_sensor.ecco_readiness_profile_valid": "on",      # the two mirrors of the fallback status package (the readiness reads these, not the dongle's own flags)
    "binary_sensor.ecco_readiness_live_match": "on",
    d("sensor", "ecco_fall" "back_profile_state"): "VALID",
    d("sensor", "ecco_fall" "back_profile_summary"): "g=12;id=00ff00ff00ff00ff;hw=12",
    d("sensor", "ecco_gate_safe_current_a"): "185",
    d("sensor", "ecco_gate_import_estimate_w"): "500",           # the readiness headroom sensor (HA-05) reads the estimate and the owner's import ceiling
    d("sensor", "ecco_grid_charge_current"): "185",
    "input_number.ecco_gentle_import_ceiling": "11000.0",
    d("sensor", "ecco_counter_unexplained_changes"): "0",
    d("binary_sensor", "ecco_baseline_tick_overdue"): "off",
    d("sensor", "ecco_last_event"): "EV/1;seq=1;up=100;k=BOOT;r=NONE;x=OK;d=none",
    d("sensor", "ecco_battery_output_power"): "0",
    d("binary_sensor", "gentle_charge_active"): "off",
    d("binary_sensor", "free_power_active"): "off",
    d("binary_sensor", "dump_to_grid_active"): "off",
    d("switch", "ecco_recovery_arm"): "off",
    "sensor.ecco_grid_power": "500",
    "sensor.ecco_pv_power": "0",
    "binary_sensor.ecco_gentle_alert_stop_needs_owner": "off",
    "binary_sensor.ecco_gentle_alert_operator": "off",
    "binary_sensor.ecco_gentle_alert_import_ceiling": "off",
    "binary_sensor.ecco_gentle_alert_monitor_blind": "off",
    "binary_sensor.ecco_gentle_alert_overdue": "off",
    "sensor.ecco_plan_export_hold": "clear",
    "sensor.ecco_gentle_plan_inputs": "OK;tou;80;1795800000;1795803600;185;120;120;11000",
    "sensor.ecco_gentle_effective_target_soc": "80",
    "input_number.ecco_gentle_floor": "120.0",
    "binary_sensor.ecco_legacy_writers_disabled": "on",
    "binary_sensor.ecco_legacy_smartdeye_silent_24h": "off",
    "binary_sensor.ecco_legacy_integration_absent": "off",
    "input_boolean.ecco_legacy_smartdeye_disconnected": "off",
}


def load_pack(sim: "Sim", pack: dict | None = None, **overrides) -> "Sim":
    """Write a dongle state pack (the NORMAL one by default, with `overrides` keyed by `domain.object` or by the short `domain__object` form) into the world."""
    pk = dict(NORMAL if pack is None else pack)
    for k, v in overrides.items():
        dom, _, obj = k.partition("__")
        pk[d(dom, obj)] = v
    for eid, val in pk.items():
        sim.set(eid, val)
    sim.settle()
    return sim


def wp2_world(*names: str, root: str | None = None, pack: dict | None = None, notify: bool = True, datetime_default: str | None = None,
              minute_refresh_delay: float | None = None, **overrides) -> "Sim":
    """A started world with the named WP2 packages (default: gate, helpers, scripts, alerts, readiness), the NORMAL pack, and the placeholder phone service registered
    (as it is after the installer substitutes the owner's phone) unless notify=False."""
    import pathlib
    base = pathlib.Path(root) if root else pathlib.Path(__file__).resolve().parents[1] / "packages"
    names = names or ("ecco_recovery_gate", "ecco_alert_helpers", "ecco_alert_scripts", "ecco_alerts", "ecco_readiness")
    sim = Sim(datetime_default=datetime_default, minute_refresh_delay=minute_refresh_delay)
    sim.load(*[str(base / f"{n}.yaml") for n in names])
    for eid, val in (NORMAL if pack is None else pack).items():
        sim.states.setdefault(eid, (val, {}))
    for k, v in overrides.items():
        dom, _, obj = k.partition("__")
        sim.states[d(dom, obj)] = (v, {})
    if notify:
        sim.services["notify.mobile_app_OWNER_PHONE"] = True
    sim.start()
    sim.settle()
    return sim


class Suite:
    """The repository's check()/FAILURES convention: PASS and FAIL lines, exit code 1 on any failure."""

    def __init__(self, title: str):
        self.title = title
        self.failures: list[str] = []
        self.count = 0
        print(title)

    def check(self, name: str, ok: bool, detail: str = "") -> None:
        self.count += 1
        if ok:
            print(f"  PASS  {name}")
        else:
            self.failures.append(name)
            print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))

    def section(self, name: str) -> None:
        print(f"\n[{name}]")

    def finish(self) -> None:
        import sys
        if self.failures:
            print(f"\nFAILED: {len(self.failures)} of {self.count} check(s)")
            for f in self.failures:
                print("  -", f)
            sys.exit(1)
        print(f"\nAll {self.count} checks passed ({self.title}).")
        print("These prove the packages against the offline model of Home Assistant in _wp2_sim.py; nothing was installed and nothing was written live.")


BANNED_ADVICE = re.compile(r"\bEND\b|\bSTART\b|(?i:\bforce\b|\baccept\b|\braise[sd]?\b|\braising\b|\bincrease[sd]?\b)")


def text_problems(text: str, limit: int = 200) -> list[str]:
    """The text rules of the contract (7.2, T-011): plain ASCII, at most `limit` characters, never advising END, Force, Accept, START or raising anything."""
    out = []
    if any(ord(c) < 32 or ord(c) > 126 for c in text):
        out.append("not plain ASCII")
    if len(text) > limit:
        out.append(f"{len(text)} characters")
    m = BANNED_ADVICE.search(text)
    if m:
        out.append(f"advice word {m.group(0)!r}")
    return out
