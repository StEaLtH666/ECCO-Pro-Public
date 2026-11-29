"""Test support for the reserve control package (home-assistant/packages/ecco_reserve_control.yaml): ONE virtual Home Assistant for its guarded script.

It runs the REAL package on the repository's own models, reused unchanged: the FPS1 interpreter (_ha_script_sim.py), the zone-aware plan layer (_plan_sim.PlanWorld,
whose helper services carry Home Assistant's own range checks: input_number.set_value outside min / max / step raises), the REAL owner reserve helper definition
(read from ecco_pro.yaml, so a changed range there reaches this suite) and, by default, the REAL plan helper package (ecco_plan_helpers.yaml), so the effective
reserve sensor is produced by its real template and a Prepare for power cut reserve can be put in place the way the plan package records it.

What this module adds, and why:
  - fault hooks on the one write the script makes: `drop` (the call succeeds and the helper does not change), `skew` (the helper takes another number), `raise_next`
    (the call raises a Home Assistant error: continue_on_error continues on it) and `invalid_next` (the call raises a VALIDATION error, vol.Invalid, which is what Home Assistant's
    input_number raises for a value outside its own minimum and maximum: continue_on_error does NOT continue on it, so the run ENDS at the call, the model's StopRun);
  - the reserve helper carries the state attributes min, max, step and mode (as Home Assistant's input_number does): the script reads its own range from them; `narrow_helper`
    changes the range (the attributes and the model's check together);
  - helpers to put a power cut reserve in place, to remove the plan package's sensor, and to read the result text and the notifications;
  - EVERY service call is recorded with its target and data (the model's `w.service_log`), and an unsupported service raises (the interpreter is fail loud), so a suite
    can pin the whole write vocabulary;
  - the FIRST-RUN FLAG (input_boolean.ecco_defaults_initialized, owner decision of 29 Nov 2026): a world posts it (`flag`, on by default; None = the entity is missing; or any raw
    state) next to a DECOY (another input_boolean that always reads on, so a guard that reads the wrong entity is told apart); with `seed=True` the REAL first-run seed automation of
    ecco_pro.yaml and the helpers it touches are loaded as well and run at every `boot()` (a Home Assistant start), so a suite can run the script and the seed in one world and look
    for a conflict (`boot=False` builds the world without starting Home Assistant: the state before the first start).
Home Assistant's own behaviour is MODELLED as recalled, NOT verified on a real instance (the package header lists it). No network, no hardware, no write to anything.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

import yaml

import _ha_script_sim as S
import _plan_sim as PL

HERE = Path(__file__).resolve().parent
PKGS = HERE.parent / "packages"
HELPER = "input_number.ecco_minimum_reserve_soc"
PLAN = "sensor.ecco_plan_effective_reserve"
RESULT = "input_text.ecco_reserve_set_result"
NOTE = "ecco_reserve_set_refused"
FLAG = "input_boolean.ecco_defaults_initialized"
DECOY = "input_boolean.ecco_grid_charging_enabled"
SEED_ID = "ecco_phase3a_initialize_defaults"
FMT = "%Y-%m-%d %H:%M:%S"
START = "2026-11-27 12:00:00"


def helper_package() -> dict:
    """The owner reserve helper, exactly as ecco_pro.yaml defines it."""
    d = yaml.safe_load((PKGS / "ecco_pro.yaml").read_text(encoding="utf-8"))
    return {"input_number": {"ecco_minimum_reserve_soc": d["input_number"]["ecco_minimum_reserve_soc"]}}


def seed_package(mutate=None) -> dict:
    """The REAL first-run seed automation of ecco_pro.yaml with the helpers of that package (the flag, the reserve and the other numbers it sets), exactly as the file defines them.
    `mutate` (test only, rsg1) is called with the parsed automation before it is loaded: a suite uses it to show that a broken seed (its reserve guard removed or changed) is caught by the
    cases that run the script and the seed in one world."""
    d = yaml.safe_load((PKGS / "ecco_pro.yaml").read_text(encoding="utf-8"))
    autos = [a for a in d["automation"] if a.get("id") == SEED_ID]
    assert len(autos) == 1, "the first-run seed automation must exist once"
    if mutate is not None:
        mutate(autos[0])
    return {"input_boolean": d["input_boolean"], "input_number": d["input_number"], "automation": autos}


class VolInvalid(S.StopRun):
    """A validation error from a service call (vol.Invalid): not a HomeAssistantError, so continue_on_error does not continue on it and the run ends there (the interpreter ends a run on StopRun)."""


class ControlWorld:
    def __init__(self, package_text: str, reserve=5, with_plan: bool = True, start: str = START, zone: str = "Europe/London", with_helper: bool = True,
                 flag: str | None = "on", seed: bool = False, boot: bool = True, seed_mut=None):
        self.package_text = package_text
        self.seed = seed
        pkgs = ([helper_package()] if (with_helper and not seed) else []) + ([seed_package(seed_mut)] if seed else []) \
            + ([yaml.safe_load((PKGS / "ecco_plan_helpers.yaml").read_text(encoding="utf-8"))] if with_plan else []) + [yaml.safe_load(package_text)]
        self.pw = PL.PlanWorld(start, pkgs, zone)
        self.w, self.ha = self.pw.w, self.pw.ha
        self.zone = self.pw.zone
        self.with_plan = with_plan
        self.drop = False
        self.skew = 0.0
        self.raise_next = 0
        self.invalid_next = 0
        self.write_log: list = []
        self._plan_number = self.w.service_handlers["input_number.set_value"]
        self.w.service_handlers["input_number.set_value"] = self._number
        if with_helper:
            self.pw.num(HELPER, reserve)
            h = helper_package()["input_number"]["ecco_minimum_reserve_soc"]
            self.w.set(HELPER, self.w.state(HELPER), {"min": float(h["min"]), "max": float(h["max"]), "step": float(h["step"]), "mode": h.get("mode", "slider")})
        if not with_plan:
            self.w.set(PLAN, str(reserve))
        if seed:
            # the real seed calls input_select.select_option on two selects this model does not define: the call is accepted and sets the select's state
            self.w.service_handlers["input_select.select_option"] = lambda e, d: self.w.set(e, str(d["option"]))
        # the first-run flag as Home Assistant restored it before the start (a seed world: the helper's own default, off, unless a state is given)
        if flag is None:
            if not seed:
                self.w.states.pop(FLAG, None)
        else:
            self.w.set(FLAG, flag)
        if not seed:
            self.w.set(DECOY, "on")
        self.boot_writes: list = []
        if boot:
            self.boot()

    def boot(self) -> None:
        """Home Assistant starts (or restarts): every start trigger fires (the plan package's first-run seed, and with seed=True the real first-run seed of ecco_pro.yaml) and the virtual
        clock runs one second, before any request. The reserve writes of that start are kept in `boot_writes`; `write_log` is cleared (it counts the script's own writes)."""
        self.write_log.clear()
        self.ha.start()
        self.w.run_until(self.w.t + 1.0)          # the first-run seeds run here, before any request
        self.boot_writes = list(self.write_log)
        self.write_log.clear()

    def _number(self, entity: str, data: dict) -> None:
        if entity == HELPER:
            self.write_log.append((self.w.t, entity, data.get("value")))
        if self.invalid_next > 0:
            self.invalid_next -= 1
            raise VolInvalid(f"{entity} {data.get('value')!r}")
        if self.raise_next > 0:
            self.raise_next -= 1
            raise S.ServiceError(f"{entity} {data.get('value')!r}")
        lo, hi, step = self.pw.bounds.get(entity, (float("-inf"), float("inf"), 0))
        v = data.get("value")
        if entity == HELPER and not isinstance(v, bool) and isinstance(v, (int, float)) and not (lo <= float(v) <= hi):
            self.pw.rejected.append(f"{entity}: {v!r} outside {lo}..{hi} step {step}")
            raise VolInvalid(f"{entity} {v!r} outside {lo}..{hi}")
        if self.drop:
            return
        if self.skew:
            data = dict(data, value=float(data["value"]) + self.skew)
        self._plan_number(entity, data)

    def narrow_helper(self, lo: float, hi: float) -> None:
        """The reserve helper's range is changed (as an edit in Home Assistant's helper settings would): its attributes and the model's own range check together."""
        step = self.pw.bounds.get(HELPER, (0, 80, 1))[2]
        self.pw.bounds[HELPER] = (float(lo), float(hi), step)
        self.w.set(HELPER, self.w.state(HELPER), {"min": float(lo), "max": float(hi), "step": float(step), "mode": "slider"})

    # --- the world ---------------------------------------------------------------------------------------------------------
    def set_owner(self, value) -> None:
        self.pw.num(HELPER, value)

    def raw(self, entity: str, state: str | None) -> None:
        """Put a raw state (a junk, unavailable or unknown helper state); None removes the entity."""
        if state is None:
            self.w.states.pop(entity, None)
            self.w._changed()
        else:
            self.w.set(entity, state)

    def power_cut(self, reserve: int = 80, minutes: int = 120) -> None:
        """A running Prepare for power cut reserve, recorded the way the plan package records it (its reserve, and its expiry in both of its sources)."""
        exp = datetime.fromtimestamp(self.w.t, self.zone) + timedelta(minutes=minutes)
        self.pw.num("input_number.ecco_plan_override_prepare_power_cut_reserve", reserve)
        self.pw.num("input_number.ecco_plan_override_prepare_power_cut_expires_epoch", exp.timestamp())
        self.pw.set_local("input_datetime.ecco_plan_override_prepare_power_cut_expires", exp.strftime(FMT))

    # --- running -----------------------------------------------------------------------------------------------------------
    def run(self, value=S._MISSING, confirm=S._MISSING, seconds: float = 30.0) -> str:
        """Run the script with the given fields (an omitted field is not passed at all); returns the result text it leaves."""
        data = {}
        if value is not S._MISSING:
            data["value"] = value
        if confirm is not S._MISSING:
            data["confirm"] = confirm
        self.pw.run_script("ecco_reserve_set", data, seconds)
        return self.result

    @property
    def result(self) -> str:
        return self.w.state(RESULT)

    def owner(self) -> str:
        return self.w.state(HELPER)

    def services(self, since: int = 0) -> list:
        return self.pw.services(since)

    def notified(self) -> dict:
        return self.w.notifications
