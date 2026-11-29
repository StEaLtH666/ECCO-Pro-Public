"""Test support for the dongle-lost alert package (home-assistant/packages/ecco_dongle_lost_alert.yaml): ONE virtual Home Assistant that runs its two AUTOMATIONS on the
FPS1 interpreter (_ha_script_sim.HA), reused unchanged, over one virtual clock, with the three dongle entities the package reads.

What this module adds, and why:
  - a state trigger for an entity that did not exist before carries `from_state` none, as Home Assistant's does (the interpreter reads a missing old state as 'unknown'); the
    package's conditions are written for both, and the suite needs the first to prove it (the same adapter as the start gate suite);
  - the dongle's side: `lose()` makes entities unavailable one by one IN A CHOSEN ORDER (an ESPHome device's entities all read unavailable when its connection drops, in no fixed
    order), `back()` returns them, `restart()` stops the old automations (their countdowns die), makes the entities unavailable until they report again and starts a NEW instance,
    and `reload_automations()` leaves the instance, its triggers and a countdown in progress as they are (an automation reload with unchanged text re-creates nothing: MEASURED in the
    L3 lab, run A7, C20-L02).
  - TWO ways a triggered run starts (C20-L01). The default (`inline=False`) is the model as it always was: the run is put on the event queue at the write and its first step runs at the
    next `advance()`, i.e. after every write of a `lose()` that did not advance the clock in between (the whole drop is settled before any run looks). The real core starts the run
    INLINE (`inline=True`): the automation_triggered event and the first steps of the run, up to its first real wait, happen at the very write of the state and before the next entity
    changes; a wait_template that is already true continues at once. MEASURED in the L3 lab (RESULT section 7.2). A later resume of a wait (a state change that makes the template true)
    stays on the event queue in both modes (it continues on the next loop turn). `lose(..., gap=0.002)` puts the REST-staggered case of the lab (1 to 4 ms between the writes) on the clock.
Home Assistant's own behaviour is MODELLED as recalled, or as measured where the package header says so, NOT otherwise verified on a real instance. No network, no hardware, no write
to anything: the model supports only the persistent notification service and raises on any other (the interpreter is fail loud).
"""
from __future__ import annotations

import contextlib

import yaml

import _ha_script_sim as S

D = "ecco_clock_dongle"
FP = f"binary_sensor.{D}_free_power_active"
DG = f"binary_sensor.{D}_dump_to_grid_active"
FP_OP = f"binary_sensor.{D}_free_power_operation_in_progress"
FP_SNAP = f"binary_sensor.{D}_free_power_snapshot_valid"
DG_OP = f"binary_sensor.{D}_dump_to_grid_operation_in_progress"
DG_SNAP = f"binary_sensor.{D}_dump_to_grid_snapshot_valid"
TEL = f"binary_sensor.{D}_telemetry_online"
NOTE = "ecco_dongle_lost_in_lease"
FP_FLAGS = (FP, FP_OP, FP_SNAP)
DG_FLAGS = (DG, DG_OP, DG_SNAP)
LEASE = FP_FLAGS + DG_FLAGS        # the six lease flags
ALL = LEASE + (TEL,)               # every entity the package reads (seven)
ORIG = (FP, DG, TEL)               # the three of the first version (Active flags and telemetry)
START = 1795780800.0          # 2026-11-27 12:00:00 UTC (a whole minute: the minute ticks are on the minute)


class _AutomationFromNothing(S._Automation):
    def fire(self, trigger: dict):
        if trigger.get("platform") == "state" and trigger.get("entity_id") not in getattr(self, "_last_states", {}):
            trigger = dict(trigger, from_state=None)
        super().fire(trigger)


class _AutomationInline(_AutomationFromNothing):
    """A triggered run starts INLINE, as the real core does (C20-L01, MEASURED): while `fire` runs, a zero-delay continuation is executed at once instead of being queued, so the first
    steps of the run (the variables, a wait that is already true, the conditions after it) happen inside the state write that triggered it, before the next entity changes. A wait with
    a delay, and the later resume of a wait, are queued as usual."""

    def fire(self, trigger: dict):
        w = self.ha.w
        before = w.__dict__.get("after")
        queued = w.after

        def after(dt, fn):
            if dt == 0:
                fn()
            else:
                queued(dt, fn)

        w.after = after
        try:
            super().fire(trigger)
        finally:
            if before is None:
                del w.after
            else:
                w.after = before


@contextlib.contextmanager
def _from_nothing(inline: bool = False):
    saved = S._Automation
    S._Automation = _AutomationInline if inline else _AutomationFromNothing
    try:
        yield
    finally:
        S._Automation = saved


_DEFAULT = {"inline": False}


@contextlib.contextmanager
def inline_mode(on: bool):
    """Every AlertWorld made inside the block that does not say otherwise starts its runs inline (True) or as the first model did (False)."""
    saved = _DEFAULT["inline"]
    _DEFAULT["inline"] = bool(on)
    try:
        yield
    finally:
        _DEFAULT["inline"] = saved


class AlertWorld:
    def __init__(self, package_text: str, fp: str = "off", dg: str = "off", tel: str = "on", t0: float = START, present: tuple = ALL, extra: dict | None = None,
                 inline: bool | None = None):
        """fp, dg and tel are the Active flags and the telemetry flag; the four other lease flags read `off` unless `extra` maps them to a state (a half-made start: snapshot valid
        on and operation in progress on with the Active flag off). `inline` chooses how a triggered run starts (see the module text); None takes the mode of `inline_mode()`."""
        self.inline = _DEFAULT["inline"] if inline is None else bool(inline)
        self.text = package_text
        self.pkg = yaml.safe_load(package_text)
        self.w = S.World(t0)
        states = {FP: fp, DG: dg, TEL: tel, FP_OP: "off", FP_SNAP: "off", DG_OP: "off", DG_SNAP: "off"}
        states.update(extra or {})
        for eid in ALL:
            if eid in present:
                self.w.set(eid, states[eid])
        with _from_nothing(self.inline):
            self.ha = S.HA(self.w, [self.pkg])
        self.ha.start()

    # --- the dongle's side ---------------------------------------------------------------------------------------------------
    def put(self, eid: str, state: str) -> None:
        self.w.set(eid, state)

    def lose(self, order=ALL, to: str = "unavailable", gap: float = 0.0) -> None:
        """The dongle's entities go to `to` one by one in `order` (by default all seven: the six lease flags, then telemetry). With gap 0 the writes follow one another without the clock
        running (ONE event loop turn: the lab's set_many case); with gap > 0 the clock runs `gap` seconds after each write (the lab's REST case, 1 to 4 ms apart)."""
        for eid in order:
            self.w.set(eid, to)
            if gap:
                self.advance(gap)

    def back(self, states: dict, order=(TEL, FP, DG)) -> None:
        """The entities in `states` return to the state given, in `order` first; a lease flag still unavailable that is not in `states` returns reading off (a dongle that is back reports all of them)."""
        for eid in tuple(order) + tuple(e for e in states if e not in order):
            if eid in states:
                self.w.set(eid, states[eid])
        for eid in LEASE:
            if eid not in states and self.w.state(eid) == "unavailable":
                self.w.set(eid, "off")

    def restart(self, gone=ALL) -> None:
        """Home Assistant restarts: the old automations die with their countdowns, the entities in `gone` read unavailable until they report again, a NEW instance starts."""
        self.ha.stop()
        for eid in gone:
            self.w.set(eid, "unavailable")
        with _from_nothing(self.inline):
            self.ha = S.HA(self.w, [self.pkg])
        self.ha.start()

    def reload_automations(self) -> None:
        """automation.reload with the text unchanged: nothing is re-created, so the instance, its triggers and a countdown in progress stay as they are and no state is touched. MEASURED
        in the L3 lab (run A7: the countdown of a run that was reloaded over ended in its notice as usual; an unchanged automation is not re-created, C20-L02). The first model
        replaced the instance here (a reload killed the countdown), which the real core does not do."""
        return None

    # --- running and reading -------------------------------------------------------------------------------------------------
    def advance(self, seconds: float) -> None:
        self.w.run_until(self.w.t + seconds)

    def state(self, eid: str) -> str:
        return self.w.state(eid)

    @property
    def notifications(self) -> dict:
        return self.w.notifications

    def creates(self) -> int:
        return len([x for x in self.w.notification_log if x[1] == "create"])

    def services(self, since: int = 0) -> list:
        return [(s, e, d) for _t, s, e, d in self.w.service_log[since:]]
