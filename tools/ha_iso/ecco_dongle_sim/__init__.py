"""ecco_dongle_sim: a SIMULATED ECCO Clock Dongle for the isolated Home Assistant test instances (lane H1, 14 Dec 2026).

Its entities are real Home Assistant entities of the real platforms (sensor, binary_sensor, number, select, switch, button) with
registry entries, one device, device classes, units and state classes, generated from the firmware YAML (entities.json). Its behaviour
is the Dongle model in model.py (each behaviour labelled DOCUMENTED / CODE-DERIVED / ASSUMED). It also registers

  * the dongle's API actions as esphome.ecco_clock_dongle_<action> with the contract's argument names and types (strict, like the real
    ESPHome integration: a missing, extra or mistyped argument is rejected);
  * a notify capture notify.mobile_app_owner_phone that records every call with its data (stands in for the Companion app);
  * control services under ecco_dongle_sim.* for tests: load_scenario, set_values, set_condition, state, command_log, notify_log,
    clear_logs, inject_fault.

NOTHING here talks to a network. Evidence class of everything it produces: SIMULATED.
"""
from __future__ import annotations

import json
import logging
import time
from datetime import timedelta
from pathlib import Path

from homeassistant.config_entries import SOURCE_IMPORT, ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_FINAL_WRITE
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_time_interval

from .const import DOMAIN, NOTIFY_SERVICE, PLATFORMS, SIGNAL, SLUG

_LOGGER = logging.getLogger(__name__)
HERE = Path(__file__).resolve().parent


def _read_json(name: str) -> dict:
    try:
        return json.loads((HERE / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


# read once at import (the import runs in the executor): what the behaviours were last made to agree with, and where the entity list came from
_PORT_BASIS = {k: v for k, v in _read_json("PORT_BASIS.json").items() if k != "files"}
_ENTITIES_SOURCE = _read_json("ENTITIES_SOURCE.json")

# argument specs of the API actions (registry/ecco_entity_contract.json api_actions; used when the contract file is not shipped)
_FALLBACK_ARGS = {
    "stop_grid_charging": {"reason": "string"},
    "recovery_execute": {"action": "string", "target_id": "string", "confirmation": "string"},
    "set_start_inhibit": {"kind": "string", "until_epoch": "int"},
    "gentle_charge_set_plan": {"target_soc": "int", "aim_epoch": "int", "window_end_epoch": "int", "ceiling_a": "int", "floor_a": "int",
                               "request_current_a": "int", "plan_seq": "int", "import_ceiling_w": "int"},
    "ha_supervision_heartbeat": {"challenge": "string"},
    "fallback_profile_execute": {"action": "string", "target_id": "string", "confirmation": "string"},
    "free_power_recovery_execute": {"action": "string", "target_id": "string", "confirmation": "string"},
}


class Hub:
    """What the platforms and services share."""

    def __init__(self, hass: HomeAssistant, table: dict, model, conf: dict):
        self.hass = hass
        self.rows = table["entities"]
        self.device_name = table["device_name"]
        self.model = model
        self.conf = conf
        self.notify_log: list[dict] = []
        self.unsub = []


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _load_table() -> dict:
    """entities.json (generated from the firmware) plus entities_extra.json when present (hand-written rows for entities the firmware
    does not have, same record shape: key, entity_id, domain, fw_platform, name, unit, device_class, ...)."""
    table = _load(HERE / "entities.json")
    extra = HERE / "entities_extra.json"
    if extra.exists():
        have = {r["entity_id"] for r in table["entities"]}
        table["entities"] += [r for r in _load(extra) if r["entity_id"] not in have]
    return table


def _action_specs() -> dict:   # runs in the executor (file read)
    specs = {k: dict(v) for k, v in _FALLBACK_ARGS.items()}
    p = HERE / "models" / "ecco_entity_contract.json"
    if p.exists():
        try:
            for a in _load(p)["api_actions"]:
                name = a["ha_service"].split(f"{SLUG}_", 1)[-1]
                args = {}
                for part in a["arguments"].split(","):
                    if ":" in part:
                        n, t = part.split(":", 1)
                        args[n.strip()] = t.strip()
                specs[name] = args
        except Exception:  # noqa: BLE001
            _LOGGER.exception("could not read the contract's api_actions; using the built-in specs")
    return specs


def _coerce(name: str, args: dict, data: dict) -> dict:
    """The real ESPHome integration builds a strict schema per user service (homeassistant/components/esphome/manager.py, ARG_TYPE_METADATA): required names, no extras, int via
    vol.Coerce(int) and string via cv.string, which turns a number or a boolean into its text and refuses only None, a list and a mapping. Lane H2 (14 Dec 2026): this function used to refuse a number
    for a string argument, which is STRICTER than the real integration and made every script that passes an all-digit id fail in the simulator; Home Assistant's own template engine
    delivers '{{ x | string }}' of the text 1 as the number 1 (native result parsing)."""
    out = {}
    extra = set(data) - set(args)
    if extra:
        raise ServiceValidationError(f"extra keys not allowed for {name}: {sorted(extra)}")
    for n, t in args.items():
        if n not in data:
            raise ServiceValidationError(f"required key not provided for {name}: {n}")
        v = data[n]
        if t == "int":
            try:
                out[n] = int(v)
            except (TypeError, ValueError) as e:
                raise ServiceValidationError(f"expected int for {name}.{n}, got {v!r}") from e
        else:
            if v is None or isinstance(v, (list, dict)):
                raise ServiceValidationError(f"expected string for {name}.{n}, got {type(v).__name__}")
            out[n] = str(v)
    return out


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    conf = dict(config.get(DOMAIN) or {})
    hass.data[DOMAIN] = {"conf": conf}
    if not hass.config_entries.async_entries(DOMAIN):
        hass.async_create_task(hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_IMPORT}, data={}))
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    from .model import BEHAVIOURS, Dongle
    from .scenarios import SCENARIOS

    conf = hass.data[DOMAIN].get("conf", {})
    table = await hass.async_add_executor_job(_load_table)
    model = Dongle(table["entities"], clock=time.time, scenario=conf.get("scenario", "normal_night"), tz=str(conf.get("tz", hass.config.time_zone or "UTC")),
                   time_pub_s=int(conf.get("time_pub_s", 60)), telemetry_pub_s=int(conf.get("telemetry_pub_s", 10)))
    hub = Hub(hass, table, model, conf)
    hass.data[DOMAIN]["hub"] = hub
    # the dongle keeps its state while Home Assistant restarts (conf `persist: false` turns it off; a scenario service call replaces the state)
    state_path = Path(hass.config.path(".storage", "ecco_dongle_sim.state"))
    persist = bool(conf.get("persist", True))

    def _read_state():
        return state_path.read_bytes() if state_path.is_file() else None

    def _write_state(blob: bytes) -> None:
        tmp = state_path.with_suffix(".tmp")
        tmp.write_bytes(blob)
        tmp.replace(state_path)

    if persist:
        blob = await hass.async_add_executor_job(_read_state)
        if blob and model.restore(blob):
            _LOGGER.warning("ecco_dongle_sim: state restored from the previous run (the simulated dongle kept running while Home Assistant was away)")

    @callback
    def _dirty(keys: set) -> None:
        async_dispatcher_send(hass, SIGNAL, keys)

    model.listeners.append(_dirty)

    # -- the dongle's API actions (esphome.<slug>_<action>) --------------------------------------------------------------
    specs = await hass.async_add_executor_job(_action_specs)

    def _make(name: str, args: dict):
        async def handler(call: ServiceCall):
            raw = dict(call.data)
            data = _coerce(name, args, raw)
            model._log("raw_args:" + name, {k: f"{type(v).__name__}:{str(v)[:24]}" for k, v in raw.items()}, "H2")      # what Home Assistant's templates really delivered (native types)
            model.service(name, data)
            return None

        return handler

    for name, args in specs.items():
        hass.services.async_register("esphome", f"{SLUG}_{name}", _make(name, args))

    # -- notify capture (stands in for the Companion app) --------------------------------------------------------------------
    async def notify_capture(call: ServiceCall):
        rec = {"t": round(time.time(), 3), "service": f"notify.{NOTIFY_SERVICE}", "message": call.data.get("message"),
               "title": call.data.get("title"), "data": call.data.get("data"), "target": call.data.get("target"),
               "keys": sorted(call.data.keys())}
        hub.notify_log.append(rec)
        hass.bus.async_fire("ecco_dongle_sim_notify", {"message": rec["message"], "title": rec["title"], "n": len(hub.notify_log)})
        if len(hub.notify_log) > 2000:
            del hub.notify_log[:500]

    hass.services.async_register("notify", NOTIFY_SERVICE, notify_capture)

    # -- control services ----------------------------------------------------------------------------------------------------
    async def s_load_scenario(call: ServiceCall):
        name = call.data.get("name", "normal_night")
        if name not in SCENARIOS:
            raise ServiceValidationError(f"unknown scenario {name}; known: {sorted(SCENARIOS)}")
        model.load_scenario(name, call.data.get("overrides"))
        return {"scenario": name}

    async def s_set_values(call: ServiceCall):
        for k, v in (call.data.get("values") or {}).items():
            k = k[len(SLUG) + 1:] if k.startswith(SLUG + "_") else (k.split(f"{SLUG}_", 1)[-1] if "." in k else k)
            model.set(k, v)
        for k, v in (call.data.get("engine") or {}).items():
            model._apply_flag(k, v)
        model._publish()
        model.flush()
        return {"ok": True}

    async def s_set_condition(call: ServiceCall):
        keys = call.data.get("keys") or call.data.get("entities") or "ALL"
        done = model.condition(keys, call.data.get("condition", "ok"), float(call.data.get("stale_age_s", 3600)))
        return {"touched": len(done)}

    async def s_state(call: ServiceCall):
        L = model.live
        return {"scenario": model.scenario_name, "supervision": model.sup_state(), "lease": model.lease, "reg230": model.reg230,
                "f4": {"state": model.f4.state, "phase": model.f4.phase, "latch": model.f4.latch_ram, "runs": model.f4.runs},
                "urm": {"stage": model.urm.stage, "mode": model.urm.mode, "rec_state": model.urm.rec.state, "rec_result": model.urm.rec.result,
                        "rec_reason": model.urm.rec.reason, "event_seq": model.urm.rec.event_seq, "holds": model.urm.holds},
                "recovery_required": model.recovery_required, "soc": model.soc, "house_w": model.house_w, "pv_w": model.pv_w, "grid_w": model.grid_w,
                "challenge": model.challenge, "regs": {"230": L.r230, "232": L.r232, "243": L.r243, "244": L.r244, "248": L.r248, "250_255": L.times,
                                                       "256_261": L.power, "268_273": L.target, "274_279": L.source},
                "profile": {"class": model.profile_cls, "generation": model.profile.generation if model.profile else None},
                "free_power": model.fp["phase"], "dump": model.dp["phase"], "ct_mode": model.ct_mode, "ct_state": model.ct_state,
                "inhibit_until": model.inhibit_until, "tz": model.tz, "time_pub_s": model.time_pub_s,
                "unavailable": len(model.unavailable), "unknown": len(model.unknown), "stale": len(model.stale)}

    async def s_command_log(call: ServiceCall):
        n = int(call.data.get("last", 50))
        return {"log": model.cmd_log[-n:], "total": len(model.cmd_log)}

    async def s_notify_log(call: ServiceCall):
        return {"calls": hub.notify_log[-int(call.data.get("last", 100)):], "total": len(hub.notify_log)}

    async def s_clear_logs(call: ServiceCall):
        model.cmd_log.clear()
        hub.notify_log.clear()
        return {"ok": True}

    async def s_inject_fault(call: ServiceCall):
        for k in model.fault:
            if k in call.data:
                model.fault[k] = bool(call.data[k])
        if "bus_free" in call.data:
            model.bus_free = bool(call.data["bus_free"])
        return {"faults": dict(model.fault), "bus_free": model.bus_free}

    async def s_publish_clocks(call: ServiceCall):
        model.publish_clocks_now()
        return {"ntp_time": model.get("ntp_time"), "inverter_time": model.get("inverter_time")}

    async def s_notify_target(call: ServiceCall):
        """Lane H2: make the phone target absent (enabled false: the placeholder never substituted, a renamed phone) or present again. The capture log is kept."""
        have = hass.services.has_service("notify", NOTIFY_SERVICE)
        if call.data.get("enabled", True) and not have:
            hass.services.async_register("notify", NOTIFY_SERVICE, notify_capture)
        elif not call.data.get("enabled", True) and have:
            hass.services.async_remove("notify", NOTIFY_SERVICE)
        return {"enabled": hass.services.has_service("notify", NOTIFY_SERVICE)}

    async def s_describe(call: ServiceCall):
        return {"scenarios": {k: v["desc"] for k, v in SCENARIOS.items()}, "behaviours": [list(b) for b in BEHAVIOURS],
                "actions": {f"esphome.{SLUG}_{k}": v for k, v in specs.items()}, "entities": len(hub.rows),
                "port_basis": _PORT_BASIS, "entities_source": _ENTITIES_SOURCE}

    for nm, fn in (("load_scenario", s_load_scenario), ("set_values", s_set_values), ("set_condition", s_set_condition), ("state", s_state),
                   ("command_log", s_command_log), ("notify_log", s_notify_log), ("clear_logs", s_clear_logs),
                   ("inject_fault", s_inject_fault), ("describe", s_describe), ("publish_clocks", s_publish_clocks), ("notify_target", s_notify_target)):
        hass.services.async_register(DOMAIN, nm, fn, supports_response=SupportsResponse.OPTIONAL)

    # -- the engine tick (once a second) --------------------------------------------------------------------------------------
    @callback
    def _tick(_now) -> None:
        model.tick()

    hub.unsub.append(async_track_time_interval(hass, _tick, timedelta(seconds=1)))

    if persist:
        async def _save(_now=None) -> None:
            await hass.async_add_executor_job(_write_state, model.snapshot())

        hub.unsub.append(async_track_time_interval(hass, _save, timedelta(seconds=5)))
        hub.unsub.append(hass.bus.async_listen_once(EVENT_HOMEASSISTANT_FINAL_WRITE, _save))
        hub.save = _save
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    model.tick()
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    hub = hass.data[DOMAIN].pop("hub", None)
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if hub:
        for u in hub.unsub:
            u()
        if getattr(hub, "save", None):
            await hub.save()
    return ok
