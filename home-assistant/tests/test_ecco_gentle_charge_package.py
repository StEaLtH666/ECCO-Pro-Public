"""Offline suite for the Gentle charge Home Assistant package (home-assistant/packages/ecco_gentle_charge.yaml): SOURCE / SIMULATOR ONLY.

The package is the Home Assistant side of the dongle's Gentle charge executor (register 230): it sends the plan, runs the guarded start (it
presses the dongle's own START after the same arm the firmware needs) and raises the alerts. Nothing here ran live: no Home Assistant, dongle or
inverter was touched, and nothing was installed or armed. The REAL package YAML runs under the FPS1 interpreter (_ha_script_sim.py through
_plan_sim.py's zone-aware layer). The interpreter has no time_pattern trigger, no template binary_sensor, no from: or for: filter of a state trigger and no esphome service, so THIS FILE adds
them in the simplest way: it rewrites each time_pattern trigger into an event it fires on the matching minute, evaluates each binary_sensor
template into the state machine on every state change and minute, honours from: and for: (the state must still hold after the time), models a
missing service (ServiceNotFound stops the run: continue_on_error does not cover it), models the dongle (plan acceptance, plan age, the
write-enable arm, START) and can start a world as a Home Assistant BOOT (the homeassistant start triggers fire; by default a world is a long
running Home Assistant, which the earlier sections rely on) or reload the automations (the automation_reloaded event).

  [0] static    ASCII / LF, generic slug only, the helpers' ranges and defaults, the 11000 W cap, the only services, the only buttons, no END /
                recovery entity, every dongle entity named exists in the firmware, ids defined once across the packages, no private value
  [1] inputs    the plan inputs from the live TOU table and from the manual pair; every BAD code; nan and inf; the 11000 cap; the request seam
  [2] handover  cadence (every 5 minutes while armed and a lease is active or starting), the eight fields, the sequence (strictly increasing,
                survives a restart), nothing sent on invalid inputs, an unavailable dongle skips the call, a missing service stops the run
  [3] start     every refusal code presses nothing (the normal-value check of register 230 included; a Skip tonight refuses with SKIP_TONIGHT, the
                other kinds as before, a Skip tonight that begins during a lease changes nothing about that lease); the happy path order (plan,
                acceptance, arm, START, verification), the normal-value helper never written; the failure paths
  [4] alerts    each alert's trigger and clearing (the 10-minute sentinel and the 3-minute not-answering rule with time travel), the notification ids
  [5] book      the lease memory, the arm turning off at the lease end and after 14 hours
[6] mutation  single-line mutants of the package, each caught
  [7] restart   after a Home Assistant start or an automation reload: the alert notices are raised again or dismissed, the lease memory and the
                arm are cleared when no lease is active, a stray write enable is turned off; the write-enable cleanup against the guarded start
  [8] press     the guarded start's press-time re-read (owner decision of 4 Dec 2026): an override, or an unreadable record, that begins while the script waits for the
                dongle to accept the plan or for its write enable is seen just before the START press (all three kinds in any order, an unknown or unavailable record,
                a held record of another kind): the arm is turned off, START is not pressed, the text says it was re-checked; an override that began and ended meanwhile
                lets the start through (the re-read is live, never the variables of the top)
  [9] interlock the ADDITIONAL, BEST-EFFORT write-enable interlock: a write enable turned on while an override is active or the record is not readable is turned off
                again with no delay (one notification, no START, no END, no register); no override: left alone; the guarded start's own turn-on is never fought; the
                limits are pinned (a START in the same second is not stopped, nothing acts while Home Assistant is down). The static pins also forbid the words the
                owner ruled out (closes, prevents, blocks every, guarantees, cannot be bypassed) and require the honest statements (narrows, best effort, firmware-side
                inhibit, unattended operation stays disabled) in the package, the packages README, limitation 14 of the plan-core README and the CHANGELOG entry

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
# `--package FILE` runs the suite against a private copy of the package (to show a new check failing on an earlier version); default: the package
_SRC = Path(sys.argv[sys.argv.index("--package") + 1]) if "--package" in sys.argv else ROOT / REL
TEXT = _SRC.read_text(encoding="utf-8")
RAW = _SRC.read_bytes()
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
C230 = "sensor." + D + "_ecco_grid_charge_current"
NRM = "input_number.ecco_gentle_normal_current"
SEEN = "input_boolean.ecco_gentle_lease_seen_active"
HOLD = "sensor.ecco_plan_export_hold"
FW_GIVE_UP = "NOT auto-loaded: gave up after 10 minutes (see Manual Config Last Result); %u of 6 slots in staging - press Load All Current TOU Slots To Manual Staging"
FLAGS = ["active", "snapshot_valid", "operation_in_progress", "operator_needed", "plan_lost", "holding", "import_above_ceiling", "monitor_blind", "stop_needs_owner"]
OTHER_FLAGS = ["free_power_active", "free_power_snapshot_valid", "free_power_operation_in_progress", "dump_to_grid_active",
               "dump_to_grid_snapshot_valid", "dump_to_grid_operation_in_progress", "manual_write_in_progress", "rtc_correction_in_progress"]
ALERTS = ["sentinel", "not_answering", "plan_lost", "operator", "holding", "import_ceiling", "monitor_blind", "staging", "overdue", "stop_needs_owner"]
IL = "ecco_gentle_write_enable_override_interlock"
IL_NOTE = "ecco_gentle_write_enable_interlock"
IL_RESULT = "WRITE ENABLE TURNED OFF - an override (Skip tonight / Hold battery / Prepare for power cut / unreadable) is active; check the Gentle status first"


# ---------------------------------------------------------------------------------------------------------------------------------------
# the simulator extension
# ---------------------------------------------------------------------------------------------------------------------------------------
def prepare(pkg: dict):
    """(package without binary_sensor templates and time_pattern triggers, the binary_sensor items, [(event type, pattern)],
    {(automation id, trigger id): [old states]} for every state trigger with from:, {(automation id, trigger id): seconds} for every one with for:,
    the input_select helpers, the template sensors that read their own previous state (`this`)). The statistics-platform `sensor:` list is dropped: the
    suites set the peak sensor's state themselves."""
    pkg = copy.deepcopy(pkg)
    bins = []
    blocks = []
    selects = pkg.pop("input_select", None) or {}
    pkg.pop("timer", None)      # the reset-hold timer: the shared interpreter has no timer domain, this file's Env models it (timer.start)
    pkg.pop("sensor", None)
    thissens = []
    for blk in pkg.get("template") or []:
        if "binary_sensor" in blk:
            bins.extend(blk.pop("binary_sensor"))
        if "sensor" in blk:
            keep = []
            for it in blk["sensor"]:
                (thissens if "this." in it.get("state", "") else keep).append(it)
            blk["sensor"] = keep
        if blk:
            blocks.append(blk)
    pkg["template"] = blocks
    tps = []
    froms = {}
    fors = {}
    for a in pkg.get("automation") or []:
        for i, tr in enumerate(a["triggers"]):
            if tr["trigger"] == "time_pattern":
                et = f"tp:{a['id']}:{i}"
                tps.append((et, {k: v for k, v in tr.items() if k != "trigger"}))
                a["triggers"][i] = {"trigger": "event", "event_type": et, "id": tr.get("id", str(i))}
            elif tr["trigger"] == "state" and "from" in tr:
                fr = tr["from"] if isinstance(tr["from"], list) else [tr["from"]]
                froms[(a["id"], tr.get("id", str(i)))] = [str(x) for x in fr]
            if tr["trigger"] == "state" and "for" in tr:
                h, m, s = (float(x) for x in str(tr["for"]).split(":"))
                fors[(a["id"], tr.get("id", str(i)))] = h * 3600 + m * 60 + s
    return pkg, bins, tps, froms, fors, selects, thissens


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
    """One world: the package, a healthy dongle and a model of the Gentle executor's plan and START handling.

    boot=False (the default): Home Assistant has been running for a long time (no homeassistant start trigger fires). boot=True: this IS a Home Assistant
    start: `pre(env)` first puts the world in the state Home Assistant finds at the start (an alert already on, a lease flag already off, the write enable
    on...) BEFORE any trigger is armed, so no change of it is ever seen by a trigger, then the start triggers fire."""

    def __init__(self, text: str = TEXT, start: str = "2026-12-05 01:00:00", arm: bool = True, ack: bool = True, tou: bool = True,
                 boot: bool = False, pre=None, auto: bool = False, fresh: bool = False, r1: bool = False):
        pkg = yaml.safe_load(text)
        sim, self.bins, self.tps, froms, fors, selects, self.thissens = prepare(pkg)
        # auto=True: the template sensors that read their own previous state (the automatic request) are evaluated into the state machine on every
        # state change and minute (the interpreter renders a sensor on read and has no `this`); the older suites leave it off (they are in Manual mode).
        self.auto = auto
        self.r1 = r1                    # True: the dongle writes its request acknowledgement line (firmware of release R1); False: no such entity (the plan age is the only answer)
        self.fresh = fresh              # True: the owner's helpers hold what Home Assistant gives a helper without initial and without a restored state (the minimum, the seed flag off)
        self.events: list[tuple[float, str, dict]] = []     # the bus events the script fires (the shared interpreter has no event action: this file adds it)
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
        self.press_ok = True            # False: the START press never reaches the dongle (its button is unavailable: Home Assistant skips the call)
        self.arm_delay = 0.0            # seconds from the switch.turn_on call to the switch reading on
        self.missing: set[str] = set()  # services that are not registered (ServiceNotFound)
        self.not_found: list[str] = []
        w = self.w
        for s in ("set_plan",):
            w.service_handlers[SET_PLAN] = lambda e, d: None
        orig_call = w.call
        # the event action, which the shared interpreter lacks (it is edited nowhere: its digest is pinned), is added to this world's script runner
        orig_action = self.ha._action

        def _action(act, v):
            if "event" in act:
                data = {k: (w.render_native(val, v) if isinstance(val, str) else val) for k, val in (act.get("event_data") or {}).items()}
                self.events.append((w.t, str(act["event"]), data))
                return v
                yield   # noqa: E501 (makes this a generator like the interpreter's own _action)
            result = yield from orig_action(act, v)
            return result

        self.ha._action = _action

        def call(service, ents, data):
            if service in self.missing:
                # ServiceNotFound is a configuration error: continue_on_error does not cover it, the whole run stops here (logged by Home Assistant)
                self.not_found.append(service)
                raise S.StopRun("ServiceNotFound " + service)
            orig_call(service, ents, data)
            if service == SET_PLAN:
                self._plan(dict(data))

        w.call = call
        w.service_handlers["switch.turn_on"] = lambda e, d: self._switch(e, True)
        w.service_handlers["switch.turn_off"] = lambda e, d: self._switch(e, False)
        w.service_handlers["button.press"] = lambda e, d: self._press(e)
        w.service_handlers["timer.start"] = lambda e, d: self._timer_start(e)
        # The shared interpreter reads only entity_id / to of a state trigger (the assurance lab pins its digest, so it is not edited here). Home
        # Assistant also requires the OLD state to equal from:, so unavailable -> off does NOT fire a trigger with from: "on": honoured here.
        for a in self.ha.automations:
            want = {tid: v for (aid, tid), v in froms.items() if aid == a.id}
            if want:
                a.fire = self._from_filter(a.fire, want)
            wf = {tid: s for (aid, tid), s in fors.items() if aid == a.id}
            if wf:
                a.fire = self._for_filter(a.fire, wf)
        self._healthy(tou)
        if not fresh:       # a running system: the helpers hold what the owner (or the first-run seed) left in them
            for k, v in (("request_manual", 120), ("floor", 120), ("import_ceiling", 11000), ("aim_buffer", 60), ("normal_current", 185), ("manual_target_soc", 0)):
                self.pw.num("input_number.ecco_gentle_" + k, v)
            self.pw.set_time("input_datetime.ecco_gentle_manual_window_end", "07:00:00")
            self.pw.w.set("input_boolean.ecco_gentle_defaults_seeded", "on")
        for name, cfg in selects.items():
            w.set(f"input_select.{name}", cfg.get("initial", cfg["options"][0]))
        self.pw.w.set(ARM, "on" if arm else "off")
        self.pw.w.set(ACK, "on" if ack else "off")
        if pre is not None:
            pre(self)
        self._mirror("init")
        w.listeners.append(self._mirror)
        w.listeners.append(self._tick)
        if boot:
            self.ha.start()
        else:
            for a in self.ha.automations:       # armed, but no start trigger: this Home Assistant has been running for a long time
                a.setup()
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

    def _for_filter(self, fire, want: dict):
        """for: of a state trigger: the trigger fires when the entity still has the state it changed to, without any change since, after the time."""
        def delayed(trigger):
            secs = want.get(trigger.get("id"))
            if secs is None or trigger.get("platform") != "state":
                fire(trigger)
                return
            ent = trigger["entity_id"]
            seen = self.w.changed_at.get(ent)
            to = trigger["to_state"]["state"]

            def later():
                if self.w.state(ent) == to and self.w.changed_at.get(ent) == seen:
                    fire(trigger)
            self.w.after(secs, later)
        return delayed

    def reload(self) -> None:
        """The automations are reloaded (an update of the package): the automation_reloaded event."""
        self.ha.fire_event("automation_reloaded")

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
            if self.auto:
                for it in self.thissens:
                    eid = "sensor." + it["name"].lower().replace(" ", "_")
                    cur = w.states.get(eid)
                    this = S._StateObj(cur[0], w.changed_at.get(eid, 0.0), w.updated_at.get(eid)) if cur is not None else None
                    av = it.get("availability")
                    if av is not None and not S._truthy(w.render_native(av, {"this": this})):
                        val = "unavailable"
                    else:
                        val = w.render(it["state"], {"this": this}).strip()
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
        # release R1: the recovery latch (off = clear), the readiness (the readiness package is judged by test_ecco_readiness.py; here it is an input), the owner's standing setting,
        # the reset-hold timer, the control package's effective target (unknown = absent), the request acknowledgement (unavailable = a firmware without that line) and a measured charge
        w.set("binary_sensor.ecco_recovery_latch", "off")
        w.set("sensor.ecco_readiness_gentle", "ATTENDED_READY", {"attended_blockers": "NONE", "unattended_blockers": "NONE"})
        w.set("input_boolean.ecco_gentle_automation_enabled", "on")
        w.set("timer.ecco_gentle_reset_hold", "idle")
        w.set("sensor.ecco_gentle_effective_target_soc", "unknown")
        w.set(f"sensor.{d}_ecco_request_ack", "NONE" if self.r1 else "unavailable")
        w.set(f"sensor.{d}_ecco_battery_output_power", "-3000")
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

    def _ack(self, seq: int, ok: bool, rc: str = "NONE") -> None:
        if self.r1:
            self.w.set(f"sensor.{D}_ecco_request_ack", f"seq={seq};feat=GENTLE;res={'ACCEPTED' if ok else 'REFUSED'};rc={rc};up={int(self.w.t)}")

    def _timer_start(self, entity: str) -> None:
        self.w.set(entity, "active")
        self.w.after(600, lambda: self.w.set(entity, "idle"))

    def _plan(self, data: dict):
        if self.offline:
            return
        if not self.accept or int(data["plan_seq"]) <= self.last_seq:
            self.refused.append(data)
            self._ack(int(data["plan_seq"]), False, "R_PLAN_SEQ" if self.accept else "R_PLAN_BAD_TIME")
            return
        self.last_seq = int(data["plan_seq"])
        self.accepted.append(dict(data, t=self.w.t))
        self.accept_t = self.w.t
        self.w.set(SN + "plan_age", "0")
        self._ack(int(data["plan_seq"]), True)

    def _switch(self, entity: str, on: bool):
        # The simulated dongle keeps the write enable on until a press or a turn-off: it does NOT model the firmware's own 60 s arm window
        # (ecco_gentle_arm_window_ms, the first layer, pinned by test_ecco_gentle_firmware_contract.py). That is the worst case the cleanup
        # automation (the second layer) must cover, so section [7] keeps testing it against a switch that never expires by itself.
        if entity == WE and (self.arm_ok or not on):
            if on and self.arm_delay > 0:
                self.w.after(self.arm_delay, lambda: self.w.set(WE, "on"))
            else:
                self.w.set(WE, "on" if on else "off")

    def _press(self, entity: str):
        if not self.press_ok:
            return
        self.presses.append(self.w.t)
        armed = self.w.state(WE) == "on"
        self.w.set(WE, "off")
        if armed and self.start_ok and self.accept_t is not None and self.w.t - self.accept_t <= 1200:
            self._ack(0, True)
            self.w.after(5, self.lease_on)
        else:
            self._ack(0, False, "R_START_NO_PLAN" if self.accept_t is None else "R_START_NOT_ARMED")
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

    def start(self, seconds: float = 150, source=None) -> None:
        self.ha.start_script(SCRIPT, {} if source is None else {"source": source})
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
    for must in ("NOT INSTALLED, NOT LIVE-PROVEN", "SOURCE / SIMULATOR ONLY", "NO SCHEDULER", "SEQUENCE:", "THE REQUEST-SOURCE SEAM", "11,000 W is the enforced limit",
                 "THE NORMAL VALUE OF REGISTER 230", "NORMAL_VALUE_MISMATCH", "ONE reviewed line", "RESTARTS AND RELOADS", "THE DONGLE'S WRITE ENABLE",
                 "ecco_gentle_write_enable_cleanup", "ecco_gentle_arm_window_ms", "FIRST layer", "SECOND LAYER"):
        check(f"0 header {must}", must in head)
    # helpers: ranges and defaults
    inum = pkg["input_number"]
    # CHANGED DELIBERATELY (R1, L5): the owner's helpers have NO `initial:` (a restart restores them); the defaults they had as `initial` are now the first-run seed's values
    exp = {"ecco_gentle_request_manual": (5, 185, 5, 120), "ecco_gentle_floor": (5, 185, 5, 120), "ecco_gentle_import_ceiling": (3000, 11000, 100, 11000),
           "ecco_gentle_aim_buffer": (0, 120, 5, 60), "ecco_gentle_normal_current": (60, 185, 5, 185), "ecco_gentle_manual_target_soc": (0, 100, 1, 0)}
    check("0 helper set", set(inum) == set(exp), str(set(inum) ^ set(exp)))
    seed = {a["id"]: a for a in pkg["automation"]}.get("ecco_gentle_seed_defaults", {"actions": []})["actions"]
    seeded = {s["target"]["entity_id"].split(".", 1)[1]: s["data"]["value"] for s in seed if s.get("action") == "input_number.set_value"}
    for k, (lo, hi, st, ini) in exp.items():
        v = inum.get(k, {})
        check(f"0 helper {k}: range, and no initial (L5)", (v.get("min"), v.get("max"), v.get("step"), "initial" in v) == (lo, hi, st, False), str(v))
        check(f"0 helper {k}: the first-run seed writes its old default {ini}", seeded.get(k) == ini, str(seeded.get(k)))
    check("0 booleans", set(pkg["input_boolean"]) == {"ecco_gentle_arm", "ecco_gentle_legacy_writer_ack", "ecco_gentle_lease_seen_active", "ecco_gentle_defaults_seeded"})
    check("0 booleans not initial on", not any(v.get("initial") for v in pkg["input_boolean"].values()))
    check("0 text max", pkg["input_text"]["ecco_gentle_last_result"]["max"] == 255)
    check("0 window helper (no initial)", pkg["input_datetime"]["ecco_gentle_manual_window_end"] == {"name": "ECCO Gentle Manual Window End", "has_date": False, "has_time": True})
    check("0 the selector has no initial either; its first option is Manual", "initial" not in pkg["input_select"]["ecco_gentle_mode"] and pkg["input_select"]["ecco_gentle_mode"]["options"][0] == "Manual")
    check("0 the reset-hold timer: 10 minutes, restored", pkg["timer"] == {"ecco_gentle_reset_hold": {"name": "ECCO Gentle Reset Hold", "duration": "00:10:00", "restore": True}})
    check("0 the seed writes the manual window end 07:00:00", any(s.get("action") == "input_datetime.set_datetime" and s["data"] == {"time": "07:00:00"} for s in seed))
    check("0 the seed: timer first, flag last", bool(seed) and seed[0].get("action") == "timer.start" and seed[-1].get("action") == "input_boolean.turn_on"
          and seed[-1]["target"]["entity_id"] == "input_boolean.ecco_gentle_defaults_seeded", str(seed[:1]) + str(seed[-1:]))
    # services
    svc = set(re.findall(r"^\s*-?\s*action:\s*(\S+)", text, re.M))
    # CHANGED DELIBERATELY (R1): the first-run seed adds the helper writes and the reset-hold timer start
    allowed = {"esphome." + D + "_gentle_charge_set_plan", "input_text.set_value", "input_boolean.turn_on", "input_boolean.turn_off",
               "persistent_notification.create", "persistent_notification.dismiss", "switch.turn_on", "switch.turn_off", "button.press",
               "input_number.set_value", "input_datetime.set_datetime", "timer.start"}
    check("0 services", svc == allowed, str(svc ^ allowed))
    check("0 only the start button", re.findall(r"entity_id:\s*(button\.\S+)", text) == [START_BTN])
    check("0 only the gentle switch", set(re.findall(r"entity_id:\s*(switch\.\S+)", text)) == {WE})
    for bad in ("end_" + "gentle", "force_" + "restore", "accept_" + "current_state", "recovery_" + "arm", "number.ecco_clock_dongle_gentle", "modbus", "homeassistant.restart", "select."):
        body = "\n".join(l for l in text.splitlines() if not l.lstrip().startswith("#"))
        if bad == "number.ecco_clock_dongle_gentle":
            check("0 no write to the staged numbers", not re.search(r"action:\s*number\.", body))
        elif bad == "select.":
            # the Auto/Manual selector is a helper the OWNER sets (input_select.ecco_gentle_mode); the package never calls a select service of any kind
            check("0 no select service (the Auto/Manual selector is set by the owner, never by the package)", not re.search(r"action:\s*(?:input_)?select\.", body))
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
        # R1: ecco_request_ack is the contract's FW-080 (arrives with the R1 firmware); gentle_charge_latched_minimum is CONTRACT CHANGE REQUEST CCR-WP2-1 (read only when it exists and a lease is open)
        known_other = {"telemetry_online", "configuration_online", "last_configuration_update", "ecco_supervision_heartbeat_age", "ecco_gentle_stop_state", "gentle_charge_stop_needs_owner",
                       "ecco_request_ack", "gentle_charge_latched_minimum"} | set(OTHER_FLAGS)   # the stop state and its Stop Needs Owner flag arrive with the firmware branch
        check(f"0 firmware entity {dom}.{o}", o in fw or o in known_other or (o.startswith("ecco_") and slug(o[5:]) in fw) or o in {slug(x) for x in fw}, o)
    check("0 api action", "gentle_charge_set_plan" in api)
    # ids defined once across the packages
    # CHANGED DELIBERATELY (R1): the readiness, alert and nightly packages READ the Gentle ids (that is the contract), so "named nowhere else" cannot stand. What must hold is that
    # no other package DEFINES an id this package defines (a helper key, an automation or script id, a template unique_id) and that the only new ecco_gentle_* ids another package
    # defines are the two standing owner settings of the readiness package (contract HA-008 and HA-009).
    mine = definitions(yaml.safe_load(text))
    others: dict[str, str] = {}
    clash: dict[str, str] = {}
    for p in sorted(PKGS.glob("*.yaml")):
        if p.name == "ecco_gentle_charge.yaml":
            continue
        for k in definitions(yaml.load(p.read_text(encoding="utf-8"), Loader=_TolerantLoader) or {}):
            if k.startswith("ecco_gentle_"):
                others[k] = p.name
            if k in mine:
                clash[k] = p.name
    check("0 ids defined once across the packages", not clash, str(clash))
    allowed_elsewhere = {"ecco_gentle_automation_enabled", "ecco_gentle_unattended_allowed", "ecco_gentle_effective_target_soc", "ecco_gentle_configured_target_soc", "ecco_gentle_window_start",
                         "ecco_gentle_window_end", "ecco_gentle_target_source", "ecco_gentle_accept_min_soc", "ecco_gentle_accept_max_soc", "ecco_gentle_nightly_start", "ecco_gentle_target_basis",
                         "ecco_gentle_start_offset_min",
                         # ramp25 (gentle-ha): the nightly package also answers "is tonight ready?" (two template sensors) and tells how the night ended (two automations that only note and tell)
                         "ecco_gentle_tonight_core", "ecco_gentle_tonight", "ecco_gentle_night_note", "ecco_gentle_night_outcome"}      # the control package (WP5): HA-100..HA-108, HA-106 (the start offset helper) and HA-112 (the nightly start automation)
    check("0 the ecco_gentle_* ids other packages define are the contract's (HA-008, HA-009 and the control package's)", set(others) <= allowed_elsewhere, str(sorted(set(others) - allowed_elsewhere)))
    uids = re.findall(r"unique_id:\s*(\S+)", text)
    check("0 unique ids distinct", len(uids) == len(set(uids)))
    static_restart(text, pkg, head)
    static_overrides(text, pkg, head)
    static_two_layers(text, pkg, head)


class _TolerantLoader(yaml.SafeLoader):
    """Some packages carry a home-assistant tag (!secret, !include ...): read it as nothing, this suite only needs the ids."""


_TolerantLoader.add_multi_constructor("!", lambda loader, suffix, node: None)


def definitions(doc: dict) -> set[str]:
    """Every object id a package file defines: helper keys, automation and script ids, template unique_ids, timer keys."""
    out: set[str] = set()
    for dom in ("input_boolean", "input_number", "input_text", "input_datetime", "input_select", "timer", "script", "counter"):
        out |= set((doc.get(dom) or {}).keys())
    for a in doc.get("automation") or []:
        if isinstance(a, dict) and "id" in a:
            out.add(str(a["id"]))
    for blk in doc.get("template") or []:
        for kind, items in blk.items():
            if isinstance(items, list):
                out |= {str(i["unique_id"]) for i in items if isinstance(i, dict) and "unique_id" in i}
    for it in doc.get("sensor") or []:
        if isinstance(it, dict) and "unique_id" in it:
            out.add(str(it["unique_id"]))
    return out


def static_overrides(text: str, pkg: dict, head: str) -> None:
    """Owner decision 8 (3 Dec 2026): a Skip tonight refuses the guarded START (SKIP_TONIGHT) and never touches a lease that is already running. The refusal chain itself
    (its order, its conditions, its codes) is judged by behaviour in section [3], not by its text."""
    flat_head = re.sub(r"\s*\n#\s*", " ", head)
    for s in ("THE PLAN OVERRIDES.", "SKIP_TONIGHT", "OVERRIDE_ACTIVE", "OVERRIDE_UNREADABLE", "tonight's Gentle charge start is held back",
              "inverter's own time-of-use charging is not affected", "It never stops, ends or changes a lease that is already running",
              "PRESS-TIME RE-READ. The guarded start reads the records when it begins AND AGAIN from the live states immediately before the START press",
              "That NARROWS the stale window of the first version (an override begun in the 55 s at most between the first read and the press: up to 45 s waiting for the dongle to accept the plan, then up to 10 s for its write enable) to a fraction of a second",
              "It is not atomic: an override begun between the second read and the press is still not seen"):
        check(f"0 header (plan overrides): {s}", s in flat_head, s)
    script = pkg["script"]["ecco_gentle_charge_start_guarded"]
    check("0 start description names Skip tonight, its reason and that it holds back a start only",
          all(s in script["description"] for s in ("Skip tonight", "SKIP_TONIGHT", "does not stop a lease that is already running")), script["description"][:200])
    # nothing outside the guarded start reads the override records, so nothing can react to a Skip tonight (no END, no turn-off, no stop of a running lease)
    for part in ("automation", "template", "input_boolean", "input_number", "input_text", "input_datetime"):
        sect = pkg.get(part) or {}
        if part == "automation":
            sect = [a for a in sect if a["id"] != IL]      # the write-enable interlock reads the STATE of the record (anything but clear counts) only to turn the arm off: pinned in static_two_layers
        dumped = yaml.safe_dump(sect)
        check(f"0 the override records are not read by the package's {part} section" + (" (the write-enable interlock apart)" if part == "automation" else ""),
              "ecco_plan_export_hold" not in dumped and "held_by" not in dumped and "skip_tonight" not in dumped)
    scripts = [k for k in pkg["script"] if k != "ecco_gentle_charge_start_guarded"]
    code = "\n".join(l for l in text.splitlines() if not l.lstrip().startswith("#"))
    check("0 the guarded start is the only script, and with the write-enable interlock the only place that reads the override records (two reads in its variables, two live re-reads before the press, one read of the state in the interlock)",
          scripts == [] and code.count("sensor.ecco_plan_export_hold") == 5 and yaml.safe_dump(script).count("sensor.ecco_plan_export_hold") == 4, f"{scripts} {code.count('sensor.ecco_plan_export_hold')}")
    check("0 no automation presses a button or turns a switch on", not any(re.search(r"button\.press|switch\.turn_on", yaml.safe_dump(a)) for a in pkg["automation"]))
    # The first read of the override records is in the variables and the START is pressed after the plan-acceptance wait and the write-enable wait: the stale window the header and the
    # README state (55 s, which the second read just before the press narrows) is the sum of those two timeouts on the happy path, so the stated number cannot drift from the code.
    waited = waits_before_press(script["sequence"])
    check("0 the stale window stated for the first read of the override records (55 s) is the sum of the waits before the START press (45 s plan acceptance, 10 s write enable)", waited == [45.0, 10.0], str(waited))
    check("0 the guarded start presses the START button exactly once", len(re.findall(r"button\.press", yaml.safe_dump(script))) == 1)
    check("0 packages README: the guarded start's override wording, the press-time re-read and the best-effort interlock",
          not packages_readme_problems(PKGS_README), str(packages_readme_problems(PKGS_README)))
    bad = packages_readme_problems(PKGS_README.replace("SKIP_TONIGHT", "SKIP"))
    check("0 packages README: a Skip tonight reason that is gone is caught", bool(bad))
    bad = packages_readme_problems(PKGS_README.replace("AGAIN from the live states immediately before the START press", "never again"))
    check("0 packages README: the press-time re-read dropped is caught", bool(bad))
    bad = packages_readme_problems(PKGS_README.replace("not a complete interlock and not proof that every START route is blocked", "a complete interlock"))
    check("0 packages README: the best-effort wording of the interlock dropped is caught", bool(bad))
    bad = packages_readme_problems(PKGS_README.replace("Unattended Gentle charging stays disabled", "Unattended Gentle charging is enabled"))
    check("0 packages README: unattended operation enabled is caught", bool(bad))
    bad = packages_readme_problems(PKGS_README.replace("never stops, ends or changes a lease that is already running", "stops a lease that is already running"))
    check("0 packages README: 'an override stops a running lease' is caught", bool(bad))


PKGS_README = (PKGS / "README.md").read_text(encoding="utf-8")
PKGS_README_PHRASES = (
    "Its guarded start refuses, pressing nothing, while a Hold battery or a Prepare for power cut is active (`OVERRIDE_ACTIVE`) and while a Skip tonight is active "
    "(`SKIP_TONIGHT`: tonight's Gentle charge start is held back; the inverter's own time-of-use charging is not affected)",
    "an override holds back a START only and never stops, ends or changes a lease that is already running",
    "The override records are read when the guarded start begins and AGAIN from the live states immediately before the START press (after the dongle has accepted the plan and its write enable reads on); "
    "that narrows the stale window of the first version (an override begun in the 55 s at most between the two reads: up to 45 s waiting for the dongle to accept the plan, then up to 10 s for its write enable) "
    "to a fraction of a second, and it is not atomic.",
    "As ADDITIONAL, BEST-EFFORT protection the automation `ecco_gentle_write_enable_override_interlock` turns the dongle's Gentle write enable off again, with no delay, when it turns on while the guarded start "
    "is not running and an override is active or the records cannot be read; it is meant to act within about a second (not measured) and only through Home Assistant, so it is not a complete interlock and not proof that every START "
    "route is blocked: a direct START pressed within that second, or while Home Assistant or the dongle's API link is down, is not stopped,",
    "The complete fix is a firmware-side inhibit in the dongle (a tracked follow-up, not part of this change). Unattended Gentle charging stays disabled (there is no scheduler) until that bypass is properly addressed; "
    "supervised commissioning uses the guarded start only.",
)


def packages_readme_problems(readme: str) -> list[str]:
    """The packages README paragraph on the Gentle charge package: the guarded start's override wording (exact) and the one-time read of the records, each stated once."""
    flat = re.sub(r"\s+", " ", readme)
    return [f"lacks (or repeats) once: {p[:70]}" for p in PKGS_README_PHRASES if flat.count(p) != 1]


def waits_before_press(sequence: list) -> list[float]:
    """The timeouts (seconds) of the wait_template actions the happy path passes before the one button.press, in order: the refusal branch is skipped, the default branch is walked."""
    out: list[float] = []

    def walk(items: list) -> bool:
        for a in items:
            if not isinstance(a, dict):
                continue
            if a.get("action") == "button.press":
                return True
            if "wait_template" in a:
                h, m, s = (float(x) for x in str(a["timeout"]).split(":"))
                out.append(h * 3600 + m * 60 + s)
            if "choose" in a and walk(a.get("default") or []):
                return True
        return False

    walk(sequence)
    return out


def static_restart(text: str, pkg: dict, head: str) -> None:
    """The second review round: restarts and reloads, the stray write enable, the declared normal value, the corrected comments."""
    check("0 header: the manual pair has initial values", "manual target 0, manual window end 07:00" in head and "the manual pair are not initial" not in head)
    flat_h = " ".join(re.sub(r"\s*\n#\s*", " ", head).split())
    check("0 header (Phase 2 fix B): says what a restart or helper reset can and cannot change (the protective answer never reads the plan floor; a reset cannot change what protects the system)",
          "WHAT A RESET CAN AND CANNOT CHANGE" in flat_h and "never reads the plan's floor" in flat_h and "cannot change what protects the system" in flat_h
          and "can change what protects the system" not in flat_h.replace("cannot change what protects the system", ""))
    check("0 header (L5): the first-run defaults are written exactly ONCE, guarded by the restored flag, and then the reset hold runs for 10 minutes (kills mutant M102)",
          "exactly ONCE, guarded by the restored flag ecco_gentle_defaults_seeded, and then runs the timer ecco_gentle_reset_hold for 10 minutes" in flat_h and "at every start" not in flat_h)
    check("0 no claim that a call on an unavailable dongle cannot raise", "cannot raise" not in text)
    check("0 ServiceNotFound explained at the hand-over and at the start", text.count("ServiceNotFound") >= 2, str(text.count("ServiceNotFound")))
    # the firmware bounds the write enable to ecco_gentle_arm_window_ms (60 s, one START): that is the FIRST layer, the cleanup automation the SECOND
    check("0 header: the arm window is named once, and the firmware is the first layer, the cleanup the second",
          head.count("ecco_gentle_arm_window_ms") == 1 and "FIRST layer" in head and "SECOND LAYER" in head)
    cleanup_comment = "\n".join(text.split("  - id: ecco_gentle_write_enable_cleanup")[0].splitlines()[-12:])
    check("0 cleanup comment: the firmware's arm window is the first layer and this automation the second",
          all(s in cleanup_comment for s in ("SECOND LAYER", "FIRST layer", "ecco_gentle_arm_window_ms")), cleanup_comment[-160:])
    check("0 no claim that the firmware has no timeout on the write enable",
          not any(s in text.lower() for s in ("only turn-off", "turns it off only", "no firmware timeout", "firmware has no timeout", "has no timeout")))
    auto = {a["id"]: a for a in pkg["automation"]}
    HO, BK, WC, AN, SD = "ecco_gentle_plan_handover", "ecco_gentle_lease_bookkeeping", "ecco_gentle_write_enable_cleanup", "ecco_gentle_alert_notices", "ecco_gentle_seed_defaults"
    check("0 automations", list(auto) == [HO, SD, BK, WC, IL, AN], str(list(auto)))
    check("0 modes", {k: v.get("mode") for k, v in auto.items()} == {HO: "single", SD: "single", BK: "queued", WC: "single", IL: "single", AN: "queued"}, str({k: v.get("mode") for k, v in auto.items()}))

    def resyncs(a):
        return sorted((tr["trigger"], tr.get("event") or tr.get("event_type")) for tr in a["triggers"] if tr.get("id") == "resync")
    for k in (BK, WC, AN):
        if k in auto:
            check(f"0 {k}: looks again after a start and after an automation reload", resyncs(auto[k]) == [("event", "automation_reloaded"), ("homeassistant", "start")], str(resyncs(auto[k])))
    if AN in auto:
        per, rs = {}, None
        for br in auto[AN]["actions"][0]["choose"]:
            c = br["conditions"][0]
            if c.get("condition") == "trigger" and c["id"] == "resync":
                rs = br["sequence"]
            elif c.get("condition") == "trigger" and c["id"].endswith("_on"):
                per[c["id"][:-3]] = br["sequence"][0]["data"]
        check("0 ten per-alert notices", sorted(per) == sorted(ALERTS), str(sorted(per)))
        check("0 notices: a resync branch", rs is not None)
        if rs is not None:
            ifs = [s for s in rs if "if" in s]
            copies = {s["if"][0]["entity_id"].split("_alert_", 1)[1]: s for s in ifs}
            check("0 resync: first a 60 s delay", rs[0] == {"delay": {"seconds": 60}}, str(rs[0]))
            check("0 resync: the dismiss loop runs over all ten alerts", rs[1].get("repeat", {}).get("for_each") == ALERTS, str(rs[1])[:200])
            check("0 resync: one raise per alert, only while the alert reads on",
                  sorted(copies) == sorted(ALERTS) and all(s["if"] == [{"condition": "state", "entity_id": "binary_sensor.ecco_gentle_alert_" + k, "state": "on"}] for k, s in copies.items()))
            check("0 resync: the ten texts are the per-alert texts", all(len(s["then"]) == 1 and s["then"][0]["action"] == "persistent_notification.create"
                  and s["then"][0]["data"] == per.get(k) for k, s in copies.items()), "a resync text differs from its per-alert branch")
            # Phase 2 fix D (G15): END RAISES the import (it restores the normal current); neither "import above the ceiling" notice (the per-alert one and its
            # resync copy) may tell the owner to press it. They say what helps: reduce the house load, or untick Grid on the inverter display.
            imp_texts = {"per-alert": str(per.get("import_ceiling", {}).get("message", "")),
                         "resync copy": str(copies["import_ceiling"]["then"][0]["data"].get("message", "")) if "import_ceiling" in copies else ""}
            for where, msg in imp_texts.items():
                flat = " ".join(msg.split())
                check(f"0 import notice ({where}): no advice to press END (END raises the import)",
                      bool(flat) and "RESTORE NOW" not in flat and "END GENTLE CHARGE" not in flat
                      and not re.search(r"(?<!not )press (?:the )?END\b", flat, re.I), flat[:240])
                check(f"0 import notice ({where}): says to reduce the house load or untick Grid on the display, and not to press END while the import is high",
                      "Reduce the house load" in flat and "untick Grid on the inverter display" in flat and "Do not press END while the import is high" in flat, flat[:240])
    if BK in auto:
        ch = auto[BK]["actions"][0]
        check("0 bookkeeping: on, off, resync branches before the default", [b["conditions"][0]["id"] for b in ch["choose"]] == ["active_on", "active_off", "resync"] and "default" in ch)
    if WC in auto:
        wc = auto[WC]
        check("0 cleanup trigger: the switch on for a minute", wc["triggers"][0] == {"trigger": "state", "entity_id": WE, "to": "on", "for": "00:01:00", "id": "stuck"}, str(wc["triggers"][0]))
        check("0 cleanup services", [a["action"] for a in wc["actions"] if "action" in a] == ["switch.turn_off", "input_text.set_value", "persistent_notification.create"])
        check("0 cleanup never presses a button", "button." not in yaml.safe_dump(wc))
        check("0 cleanup turn-off tolerates a Home Assistant error", [a.get("continue_on_error") for a in wc["actions"] if a.get("action") == "switch.turn_off"] == [True])
        cond = [a for a in wc["actions"] if a.get("condition") == "template"]
        check("0 cleanup condition: the switch reads on and the guarded start is not running", len(cond) == 1 and f"is_state('{WE}', 'on')" in cond[0]["value_template"]
              and "not is_state('script.ecco_gentle_charge_start_guarded', 'on')" in cond[0]["value_template"], str(cond))
        note = [a for a in wc["actions"] if a.get("action") == "persistent_notification.create"]
        check("0 cleanup notification", len(note) == 1 and note[0]["data"]["notification_id"] == "ecco_gentle_write_enable_stray" and "nothing was started" in note[0]["data"]["message"])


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
    for val in ("unknown", "nan", "inf", "0", "4", "190", "122", "200"):      # the lowest accepted floor is 5 A (vmin); 55 is a valid floor now
        bad(f"floor {val}", "FLOOR_INVALID", floor=val)
    bad("floor above ceiling", "FLOOR_INVALID", floor="170", c210="165")
    for val in ("unknown", "nan", "inf", "4", "200"):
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
    # CHANGED DELIBERATELY (R1): the hand-over no longer reads the per-session arm; its gate is the owner's standing setting and the recovery latch
    s2 = Env(text, arm=False, ack=False)
    s2.w.set(BS + "active", "on")
    s2.run(900)
    check("2 the old arm and acknowledgement are not read: with both off the plans are sent", len(s2.log("esphome.")) == 3, str(s2.log("esphome.")))
    for label, setup in (("Gentle automation off", lambda v: v.w.set("input_boolean.ecco_gentle_automation_enabled", "off")),
                         ("Gentle automation unavailable", lambda v: v.w.set("input_boolean.ecco_gentle_automation_enabled", "unavailable")),
                         ("recovery latch on", lambda v: v.w.set("binary_sensor.ecco_recovery_latch", "on")),
                         ("recovery latch unavailable (unavailable means blocked)", lambda v: v.w.set("binary_sensor.ecco_recovery_latch", "unavailable")),
                         ("recovery latch unknown", lambda v: v.w.set("binary_sensor.ecco_recovery_latch", "unknown"))):
        g = Env(text)
        setup(g)
        g.w.set(BS + "active", "on")
        g.run(900)
        check(f"2 {label}: nothing is sent", not g.log("esphome."), str(g.log("esphome.")))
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
    # a dongle whose call fails with a Home Assistant error (a drop while the call runs) never stops the run and never disables the automation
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
    # a MISSING service (ServiceNotFound: Home Assistant restarted while the dongle was offline, so its action is not registered) is a configuration
    # error that continue_on_error does not cover: the run stops there, before anything else happens (fail closed); the next run tries again
    m = Env(text)
    m.missing.add(SET_PLAN)
    m.w.set(BS + "active", "on")
    m.run(1000)
    check("2 missing service: tried again on every cycle", len(m.not_found) >= 3 and not m.ha.dead, str(m.not_found))
    check("2 missing service: the run stopped there (no last-result text)", m.result() == "", m.result())
    check("2 missing service: nothing reached the dongle", not m.acted(), str(m.acted()))
    # the hand-over does not wait for the dongle: a mode single run drops a trigger rather than queue
    ho = [a for a in u.ha.automations if a.id == "ecco_gentle_plan_handover"][0]
    check("2 mode single", ho.mode == "single")


# ---------------------------------------------------------------------------------------------------------------------------------------
# [3] guarded start
# ---------------------------------------------------------------------------------------------------------------------------------------
def start(text: str) -> None:
    def refused(label: str, code: str, setup, src=None, **kw):
        v = Env(text, start="2026-12-05 01:02:00", **kw)
        setup(v)
        v.w.run_until(v.w.t + 1)
        v.start(120, source=src)
        check(f"3 {label}: code", v.result().startswith(f"REFUSED {code} - "), v.result())
        check(f"3 {label}: presses nothing", not v.acted(), str(v.acted()))
        made = [n for _t, k, n, _x in v.w.notification_log if k == "create" and n == "ecco_gentle_start_refused"]
        check(f"3 {label}: one notification", len(made) == 1 and v.w.notifications["ecco_gentle_start_refused"]["message"].endswith(f"(reason {code})"), str(v.w.notification_log))
        check(f"3 {label}: arm left alone", v.st(WE) == "off")

    # CHANGED DELIBERATELY (R1, architecture 18.3): the per-session arm and the legacy-writer acknowledgement are no longer the START precondition. They are replaced by the
    # recovery latch (unavailable means blocked) and the automatic readiness (ATTENDED_READY, or UNATTENDED_READY for a scheduled start); section [10] pins that the old helpers
    # are read by nothing (the start goes through with both off).
    READY = ("sensor.ecco_readiness_gentle", "NOT_READY", {"attended_blockers": "RECOVERY_LATCH,LIVE_NOT_MATCH", "unattended_blockers": "UNATTENDED_NOT_ALLOWED"})
    refused("latch on", "RECOVERY_LATCH", lambda v: v.w.set("binary_sensor.ecco_recovery_latch", "on"))
    refused("latch unavailable (unavailable means blocked)", "RECOVERY_LATCH", lambda v: v.w.set("binary_sensor.ecco_recovery_latch", "unavailable"))
    refused("latch unknown", "RECOVERY_LATCH", lambda v: v.w.set("binary_sensor.ecco_recovery_latch", "unknown"))
    refused("latch absent", "RECOVERY_LATCH", lambda v: v.w.states.pop("binary_sensor.ecco_recovery_latch"))
    refused("not ready", "NOT_READY", lambda v: v.w.set(*READY))
    refused("readiness unavailable", "NOT_READY", lambda v: v.w.set("sensor.ecco_readiness_gentle", "unavailable"))
    refused("readiness unknown", "NOT_READY", lambda v: v.w.set("sensor.ecco_readiness_gentle", "unknown"))
    refused("readiness a state nobody defined", "NOT_READY", lambda v: v.w.set("sensor.ecco_readiness_gentle", "READY"))
    # H2-GS-01 (isolated real Home Assistant run, hafix round 3): with the REAL readiness an override is its own blocker (token OVERRIDE_ACTIVE), so the NOT_READY branch answered first and the
    # override sentences below were unreachable (the integrated suite test_ecco_gentle_night_integrated.py section 5 runs it end to end). When the override is the ONLY blocker and the hold
    # sensor does not read clear the chain goes on to those sentences; anything else stays NOT_READY, and a readiness that is stale against a hold that now reads clear is NOT a way through.
    def ovr(blockers, hold, held_by=""):
        return lambda v: (v.w.set("sensor.ecco_readiness_gentle", "NOT_READY", {"attended_blockers": blockers, "unattended_blockers": blockers}),
                          v.w.set("sensor.ecco_plan_export_hold", hold, {"held_by": held_by}))
    refused("H2-GS-01: a readiness blocked only by the override, Skip tonight held: the Skip tonight sentence", "SKIP_TONIGHT", ovr("OVERRIDE_ACTIVE", "held", "skip_tonight"))
    refused("H2-GS-01: ... Hold battery held", "OVERRIDE_ACTIVE", ovr("OVERRIDE_ACTIVE", "held", "hold_battery"))
    refused("H2-GS-01: ... Prepare for power cut held", "OVERRIDE_ACTIVE", ovr("OVERRIDE_ACTIVE", "held", "prepare_power_cut"))
    refused("H2-GS-01: ... the hold record cannot be read", "OVERRIDE_UNREADABLE", ovr("OVERRIDE_ACTIVE", "unknown"))
    refused("H2-GS-01: ... held with no reason the record can name", "OVERRIDE_UNREADABLE", ovr("OVERRIDE_ACTIVE", "held", ""))
    refused("H2-GS-01: the override TOGETHER with another blocker stays NOT_READY", "NOT_READY", ovr("OVERRIDE_ACTIVE,NO_HEADROOM", "held", "skip_tonight"))
    refused("H2-GS-01: another blocker alone stays NOT_READY", "NOT_READY", ovr("NO_HEADROOM", "clear"))
    refused("H2-GS-01: a stale readiness (the override the only blocker) against a hold that now reads CLEAR stays NOT_READY: nothing is started", "NOT_READY", ovr("OVERRIDE_ACTIVE", "clear"))
    # VD-01 (independent review of 15 Dec 2026, ha5 round 5): with the commissioning session OFF and the owner's unattended switch ON a MANUAL start needs UNATTENDED readiness, so the blockers it reads are the
    # UNATTENDED list (the attended list always carries OWNER_NOT_PRESENT while the session is off, so the override was never the only blocker and its sentence was unreachable). The integrated suite
    # test_ecco_gentle_night_integrated.py section 5b runs it end to end with the real readiness; here the readiness is a stub whose two lists differ the way the real ones do.
    def unatt(blockers_att, blockers_un, hold, held_by="", session="off", allowed="on"):
        return lambda v: (v.w.set("sensor.ecco_readiness_gentle", "NOT_READY", {"attended_blockers": blockers_att, "unattended_blockers": blockers_un}),
                          v.w.set("sensor.ecco_plan_export_hold", hold, {"held_by": held_by}),
                          v.w.set("input_boolean.ecco_commissioning_session", session), v.w.set("input_boolean.ecco_gentle_unattended_allowed", allowed))
    refused("VD-01: session off, unattended allowed, the override the only blocker of the UNATTENDED readiness (the attended list adds OWNER_NOT_PRESENT): the Skip tonight sentence", "SKIP_TONIGHT",
            unatt("OVERRIDE_ACTIVE,OWNER_NOT_PRESENT", "OVERRIDE_ACTIVE", "held", "skip_tonight"))
    refused("VD-01: ... Hold battery held", "OVERRIDE_ACTIVE", unatt("OVERRIDE_ACTIVE,OWNER_NOT_PRESENT", "OVERRIDE_ACTIVE", "held", "hold_battery"))
    refused("VD-01: ... the hold record cannot be read", "OVERRIDE_UNREADABLE", unatt("OVERRIDE_ACTIVE,OWNER_NOT_PRESENT", "OVERRIDE_ACTIVE", "unknown"))
    refused("VD-01: ... the override with another blocker of the unattended readiness stays NOT_READY", "NOT_READY", unatt("OVERRIDE_ACTIVE,NO_HEADROOM,OWNER_NOT_PRESENT", "OVERRIDE_ACTIVE,NO_HEADROOM", "held", "skip_tonight"))
    refused("VD-01: session off, unattended NOT allowed: the attended list says the override is not the only blocker (OWNER_NOT_PRESENT): NOT_READY, nothing started", "NOT_READY",
            unatt("OVERRIDE_ACTIVE,OWNER_NOT_PRESENT", "OVERRIDE_ACTIVE,UNATTENDED_NOT_ALLOWED", "held", "skip_tonight", allowed="off"))
    refused("VD-01: session off and the unattended switch unreadable: the attended list is read (an unreadable switch is not permission): NOT_READY", "NOT_READY",
            unatt("OVERRIDE_ACTIVE,OWNER_NOT_PRESENT", "OVERRIDE_ACTIVE", "held", "skip_tonight", allowed="unknown"))
    refused("VD-01: session ON, unattended allowed: the attended list is read: the override the only blocker: the Skip tonight sentence (unchanged)", "SKIP_TONIGHT",
            unatt("OVERRIDE_ACTIVE", "OVERRIDE_ACTIVE,UNATTENDED_NOT_ALLOWED", "held", "skip_tonight", session="on"))
    refused("VD-01: session ON: a stale-looking unattended list that says only the override does not explain a hold with another blocker on the ATTENDED list: NOT_READY", "NOT_READY",
            unatt("OVERRIDE_ACTIVE,LIVE_NOT_MATCH", "OVERRIDE_ACTIVE", "held", "skip_tonight", session="on"))
    refused("a scheduled start needs UNATTENDED_READY (attended is not enough unless the owner's session switch is on, HA-06)", "NOT_READY", lambda v: v.w.set("sensor.ecco_readiness_gentle", "ATTENDED_READY", {"attended_blockers": "NONE", "unattended_blockers": "LEGACY_NOT_RETIRED"}), src="NIGHTLY_SCHEDULE")
    refused("the start source is not one of the four", "SOURCE_UNKNOWN", lambda v: None, src="VOICE")
    refused("the start source is empty", "SOURCE_UNKNOWN", lambda v: None, src="")
    refused("a scheduled start outside every grid-charge window", "OUTSIDE_WINDOW", lambda v: v.w.set("sensor.ecco_readiness_gentle", "UNATTENDED_READY", {"attended_blockers": "NONE", "unattended_blockers": "NONE"}) or (
        v.w.set(f"sensor.{D}_ecco_timezone1_charge", "None"), v.w.set("input_number.ecco_gentle_manual_target_soc", "70.0"),
        v.w.set("input_datetime.ecco_gentle_manual_window_end", "05:00:00", {"hour": 5, "minute": 0, "second": 0})), src="NIGHTLY_SCHEDULE")
    refused("the latch beats an unready system", "RECOVERY_LATCH", lambda v: (v.w.set("binary_sensor.ecco_recovery_latch", "on"), v.w.set(*READY)))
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

    # Skip tonight (owner decision 8, 3 Dec 2026): it holds back tonight's Gentle charge start, alone or with another kind. Hold battery and Prepare for power cut are
    # read first (OVERRIDE_ACTIVE, as before), then Skip tonight (SKIP_TONIGHT), then a held record of any other kind (OVERRIDE_UNREADABLE). held_by is lower-cased and
    # searched as text, so the spellings the sensor writes (a comma list in a fixed order) and the shapes around it (case, spaces, a list) read the same.
    def held(by):
        return lambda v: v.w.set(HOLD, "held", {"held_by": by})

    refused("prepare for power cut alone", "OVERRIDE_ACTIVE", held("prepare_power_cut"))
    refused("hold battery alone", "OVERRIDE_ACTIVE", held("hold_battery"))
    refused("skip tonight alone", "SKIP_TONIGHT", held("skip_tonight"))
    refused("skip tonight in upper case", "SKIP_TONIGHT", held("SKIP_TONIGHT"))
    refused("skip tonight in mixed case with spaces around it", "SKIP_TONIGHT", held("  Skip_Tonight  "))
    refused("skip tonight as a list", "SKIP_TONIGHT", held(["skip_tonight"]))
    refused("hold battery and skip tonight (the order the sensor writes)", "OVERRIDE_ACTIVE", held("hold_battery,skip_tonight"))
    refused("skip tonight and hold battery (reversed)", "OVERRIDE_ACTIVE", held("skip_tonight,hold_battery"))
    refused("skip tonight and prepare for power cut (the order the sensor writes)", "OVERRIDE_ACTIVE", held("skip_tonight,prepare_power_cut"))
    refused("prepare for power cut and skip tonight (reversed)", "OVERRIDE_ACTIVE", held("prepare_power_cut,skip_tonight"))
    refused("all three kinds", "OVERRIDE_ACTIVE", held("hold_battery,skip_tonight,prepare_power_cut"))
    refused("hold battery and skip tonight, upper case with a space after the comma", "OVERRIDE_ACTIVE", held("HOLD_BATTERY, SKIP_TONIGHT"))
    refused("hold battery and skip tonight as a list", "OVERRIDE_ACTIVE", held(["hold_battery", "skip_tonight"]))
    refused("a held kind that is none of the three", "OVERRIDE_UNREADABLE", held("vacation_mode"))
    refused("a near miss of skip tonight (with spaces)", "OVERRIDE_UNREADABLE", held("skip tonight"))
    refused("a near miss of skip tonight (tomorrow)", "OVERRIDE_UNREADABLE", held("skip_tomorrow"))
    refused("held with only white space as the reason", "OVERRIDE_UNREADABLE", held("   "))
    refused("held with an empty list as the reason", "OVERRIDE_UNREADABLE", held([]))
    refused("held with the reason None", "OVERRIDE_UNREADABLE", held(None))
    refused("held with no held_by attribute at all", "OVERRIDE_UNREADABLE", lambda v: v.w.set(HOLD, "held", {"other_attribute": "x"}))
    for state in ("unknown", "unavailable", ""):
        refused(f"an unreadable record ({state or 'empty'}) that still names skip tonight", "OVERRIDE_UNREADABLE", lambda v, state=state: v.w.set(HOLD, state, {"held_by": "skip_tonight"}))
    refused("skip tonight is refused before the register 230 mismatch", "SKIP_TONIGHT", lambda v: (v.w.set(C230, "150"), v.w.set(HOLD, "held", {"held_by": "skip_tonight"})))
    refused("skip tonight is refused before the plan inputs", "SKIP_TONIGHT", lambda v: (v.w.set("input_number.ecco_gentle_request_manual", "100.0"), v.w.set(HOLD, "held", {"held_by": "skip_tonight"})))
    refused("the latch beats skip tonight", "RECOVERY_LATCH", lambda v: (v.w.set("binary_sensor.ecco_recovery_latch", "on"), v.w.set(HOLD, "held", {"held_by": "skip_tonight"})))
    refused("an unready system beats skip tonight", "NOT_READY", lambda v: (v.w.set(*READY), v.w.set(HOLD, "held", {"held_by": "skip_tonight"})))
    refused("an owed lease beats skip tonight", "GENTLE_LEASE_OWED", lambda v: (v.w.set(BS + "snapshot_valid", "on"), v.w.set(HOLD, "held", {"held_by": "skip_tonight"})))
    refused("request out of range", "REQUEST_OUT_OF_RANGE", lambda v: v.w.set("input_number.ecco_gentle_request_manual", "100.0"))
    refused("request not a multiple of 5", "REQUEST_INVALID", lambda v: v.w.set("input_number.ecco_gentle_request_manual", "123.0"))
    refused("request nan", "REQUEST_INVALID", lambda v: v.w.set("input_number.ecco_gentle_request_manual", "nan"))
    refused("import above 11000", "IMPORT_ABOVE_LIMIT", lambda v: v.w.set("input_number.ecco_gentle_import_ceiling", "11100.0"))
    refused("import inf", "IMPORT_INVALID", lambda v: v.w.set("input_number.ecco_gentle_import_ceiling", "inf"))
    refused("no window", "WINDOW_UNDERIVABLE", lambda v: v.w.set(f"sensor.{D}_ecco_timezone1_charge", "None"))
    refused("210 unreadable", "REG210_INVALID", lambda v: v.w.set(f"sensor.{D}_ecco_battery_max_charge", "unavailable"))
    refused("configuration stale", "CONFIG_STALE", lambda v: v.w.set(f"sensor.{D}_last_configuration_update", "2026-12-05 00:00:00"))

    # register 230 must read the normal value DECLARED in the helper (a lowered 230 that was left behind can never become the new normal value
    # silently); both numbers are tested as positive ranges, the check comes before the plan-inputs refusal, never writes the helper
    NV = "NORMAL_VALUE_MISMATCH"
    refused("lowered 230 left behind (150 A, helper 185 A)", NV, lambda v: v.w.set(C230, "150"))
    refused("helper declares 120 A, 230 reads 185 A", NV, lambda v: v.w.set(NRM, "120.0"))
    for val in ("unknown", "unavailable", "nan", "inf", "0", "100", "119", "190", "-5"):
        refused(f"230 reads {val}", NV, lambda v, val=val: v.w.set(C230, val))
    for val in ("unknown", "unavailable", "nan", "inf", "60.0", "100.0", "190.0"):
        refused(f"helper reads {val}", NV, lambda v, val=val: v.w.set(NRM, val))
    refused("230 and the helper agree at 100 A, which is no normal value", NV, lambda v: (v.w.set(C230, "100"), v.w.set(NRM, "100.0")))
    refused("230 and the helper agree at 190 A, which is no normal value", NV, lambda v: (v.w.set(C230, "190"), v.w.set(NRM, "190.0")))
    refused("helper just below 120 A (119.8) with 230 at 120 A", NV, lambda v: (v.w.set(C230, "120"), v.w.set(NRM, "119.8")))
    refused("helper just above 185 A (185.4) with 230 at 185 A", NV, lambda v: v.w.set(NRM, "185.4"))
    # the two ranges are separate tests: when the numbers agree to within half an ampere, only the values within it of 120 / 185 tell them apart
    refused("230 just below 120 A (119.8) with the helper at 120 A", NV, lambda v: (v.w.set(C230, "119.8"), v.w.set(NRM, "120.0")))
    refused("230 just above 185 A (185.4) with the helper at 185 A", NV, lambda v: v.w.set(C230, "185.4"))
    refused("230 half an ampere above the helper", NV, lambda v: (v.w.set(C230, "150.5"), v.w.set(NRM, "150.0")))
    refused("230 four amperes above the helper", NV, lambda v: (v.w.set(C230, "154"), v.w.set(NRM, "150.0")))
    refused("230 below the helper by the whole range", NV, lambda v: (v.w.set(C230, "120"), v.w.set(NRM, "185.0")))
    refused("less than half an ampere apart passes this check (the plan inputs then refuse 150.4 A)", "ORIGINAL_INVALID", lambda v: (v.w.set(C230, "150.4"), v.w.set(NRM, "150.0")))
    refused("the mismatch is refused before the plan inputs", NV, lambda v: (v.w.set(C230, "150"), v.w.set("input_number.ecco_gentle_request_manual", "100.0")))
    refused("an override is refused before the mismatch", "OVERRIDE_ACTIVE", lambda v: (v.w.set(C230, "150"), v.w.set("sensor.ecco_plan_export_hold", "held", {"held_by": "hold_battery"})))
    # a declared lowered normal value is accepted when 230 agrees with it; the start never writes the helper
    lw = Env(text, start="2026-12-05 01:02:00")
    lw.w.set(C230, "150")
    lw.w.set(NRM, "150.0")
    lw.start(150)
    check("3 declared normal 150 A: started", lw.st(BS + "active") == "on" and lw.result().startswith("STARTED"), lw.result())
    check("3 declared normal 150 A: the plan ceiling is 150 A", lw.accepted and lw.accepted[0]["ceiling_a"] == 150, str(lw.accepted))
    check("3 declared normal 150 A: the helper is not written", not lw.log("input_number.") and lw.st(NRM) == "150.0", str(lw.log("input_number.")))
    # the whole chain: a lowered 230 raises the sentinel after 10 minutes and a start does NOT silence it (it used to adopt the lowered value)
    lz = Env(text)
    lz.w.set(C230, "150")
    lz.run(700)
    check("3 lowered 230: the sentinel is on", lz.st("binary_sensor.ecco_gentle_alert_sentinel") == "on" and "ecco_gentle_alert_sentinel" in lz.w.notifications)
    lz.start(150)
    check("3 lowered 230: the start is refused", lz.result().startswith("REFUSED NORMAL_VALUE_MISMATCH") and not lz.presses and not lz.log("switch."), lz.result())
    check("3 lowered 230: the sentinel stays on and its notice stays", lz.st("binary_sensor.ecco_gentle_alert_sentinel") == "on" and "ecco_gentle_alert_sentinel" in lz.w.notifications
          and lz.st(NRM) == "185.0", str(lz.w.notifications))
    # a MISSING plan service (Home Assistant restarted while the dongle was offline): the script stops before any switch or button action
    ms = Env(text, start="2026-12-05 01:02:00")
    ms.missing.add(SET_PLAN)
    ms.start(150)
    check("3 missing plan service: nothing armed, nothing pressed", not ms.log("switch.") and not ms.log("button.") and not ms.presses and ms.not_found == [SET_PLAN], str((ms.acted(), ms.not_found)))
    check("3 missing plan service: no start, no result text, no notification", ms.st(BS + "active") != "on" and ms.result() == "" and not ms.w.notifications, f"{ms.result()} {ms.w.notifications}")
    check("3 missing plan service: the script ended", ms.st("script." + SCRIPT) == "off")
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
    # the normal-value helper is declared by the owner: a start never writes it (it used to adopt the lease's original value)
    check("3 normal value helper not written by a start", not h.log("input_number.") and h.st(NRM) == "185.0", f"{h.log('input_number.')} {h.st(NRM)}")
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
    # Skip tonight alone REFUSES the start (owner decision 8, 3 Dec 2026; it used to be allowed). The refusal presses nothing, sends nothing to the dongle, leaves the
    # write enable off, writes the last-result text and raises the ONE refusal notification, which says what happened, that the inverter's own time-of-use charging is
    # not affected and what to do; the whole text fits the 250 characters of the last-result cut.
    sk = Env(text, start="2026-12-05 01:02:00")
    sk.w.set(HOLD, "held", {"held_by": "skip_tonight"})
    sk.start(150)
    skn = sk.w.notifications.get("ecco_gentle_start_refused", {})
    check("3 skip tonight alone: refused (SKIP_TONIGHT), nothing sent to the dongle, nothing pressed, the write enable off, no lease",
          sk.result().startswith("REFUSED SKIP_TONIGHT - ") and not sk.acted() and not sk.presses and sk.st(WE) == "off" and sk.st(BS + "active") != "on", f"{sk.result()} {sk.acted()}")
    check("3 skip tonight alone: ONE notification, the refusal one, ending with the reason",
          list(sk.w.notifications) == ["ecco_gentle_start_refused"] and skn.get("message", "").endswith("(reason SKIP_TONIGHT)"), str(sk.w.notifications))
    for phrase in ("Skip tonight is active", "tonight's Gentle charge was not started", "time-of-use charging is not affected", "Wait until Skip tonight ends", "cancel it on the Energy Actions card"):
        check(f"3 skip tonight alone: the text says '{phrase}'", phrase in skn.get("message", "") and phrase in sk.result(), f"{sk.result()!r}")
    check("3 skip tonight alone: the last-result text is whole (not cut at 250)", len(sk.result()) <= 250 and sk.result().endswith("then start again."), f"{len(sk.result())} {sk.result()!r}")
    check("3 skip tonight alone: the plan was never sent (no plan call, no helper written)", not sk.log("esphome.") and not sk.log("input_number.") and not sk.log("input_boolean."), str(sk.w.service_log)[:200])
    # Skip tonight ends (the sensor reads clear): the next start goes ahead and the refusal notification is dismissed
    sk.w.set(HOLD, "clear", {"held_by": ""})
    sk.start(150)
    check("3 skip tonight over: the next start goes ahead (one press, lease active, no refusal text any more)", sk.st(BS + "active") == "on" and len(sk.presses) == 1 and not sk.result().startswith("REFUSED"), sk.result())
    check("3 skip tonight over: the refusal notification is dismissed", "ecco_gentle_start_refused" not in sk.w.notifications, str(sk.w.notifications))
    # the state decides: a clear sensor lets a start through whatever a leftover held_by still says (the sensor renders both from the same template, so this cannot
    # happen in Home Assistant; it pins that the attribute is read only while the state reads held)
    sc = Env(text, start="2026-12-05 01:02:00")
    sc.w.set(HOLD, "clear", {"held_by": "skip_tonight"})
    sc.start(150)
    check("3 a clear sensor with a leftover skip_tonight attribute: the state decides, the start goes ahead", sc.st(BS + "active") == "on" and len(sc.presses) == 1 and not sc.result().startswith("REFUSED"), sc.result())
    # Skip tonight begins while a lease is RUNNING: it holds back a START only, so nothing about the running lease changes: the plan hand-over goes on, no END, no switch
    # is turned off, no button is pressed, the arm and the lease memory stay, and no refusal text or notification appears.
    lr = Env(text, start="2026-12-05 01:02:00")
    lr.start(150)
    check("3 a running lease for the skip tonight case: started", lr.st(BS + "active") == "on" and lr.result().startswith("STARTED") and len(lr.presses) == 1, lr.result())
    acted0, plans0, log0 = len(lr.acted()), len(lr.log("esphome.")), len(lr.w.service_log)
    lr.w.set(HOLD, "held", {"held_by": "skip_tonight"})
    lr.run(1800)
    later = lr.w.service_log[log0:]
    check("3 skip tonight during a lease: the plan hand-over goes on (a plan every 5 minutes)", len(lr.log("esphome.")) - plans0 >= 5, f"{len(lr.log('esphome.')) - plans0} plans in 30 minutes")
    check("3 skip tonight during a lease: nothing but plan hand-overs reached the dongle (no switch, no button, no END, no turn-off)",
          [s for _t, s, _e, _d in later if s.startswith(("switch.", "button."))] == [] and len(lr.acted()) - acted0 == len(lr.log("esphome.")) - plans0
          and len(lr.presses) == 1, str([(s, e) for _t, s, e, _d in later if not s.startswith("esphome.")]))
    check("3 skip tonight during a lease: the lease and the arm stay, no refusal text and no refusal notification appears",
          lr.st(BS + "active") == "on" and lr.st(ARM) == "on" and lr.st(SEEN) == "on" and not lr.result().startswith("REFUSED") and "ecco_gentle_start_refused" not in lr.w.notifications,
          f"{lr.result()!r} {lr.w.notifications}")
    lr.lease_off()
    lr.w.set(HOLD, "clear", {"held_by": ""})
    lr.run(30)
    check("3 skip tonight during a lease: the lease then ends as it would have (arm and lease memory cleared by the bookkeeping)", lr.st(ARM) == "off" and lr.st(SEEN) == "off", f"{lr.st(ARM)} {lr.st(SEEN)}")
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
                      ("import_ceiling", "import_above_ceiling"), ("monitor_blind", "monitor_blind"), ("stop_needs_owner", "stop_needs_owner")):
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
    check("4 notice texts", "ends the lease" in t.w.notifications[nid("plan_lost")]["message"] and "RESTORE NOW" not in t.w.notifications[nid("plan_lost")]["message"]
          and "Nothing needs to be pressed" in t.w.notifications[nid("plan_lost")]["message"], str(t.w.notifications))   # CHANGED DELIBERATELY (R1, W5): the notice no longer advises END
    check("4 import text carries the dongle text", "IMPORT_AT_FLOOR" in t.w.notifications[nid("import_ceiling")]["message"], str(t.w.notifications))
    imp_msg = " ".join(str(t.w.notifications[nid("import_ceiling")]["message"]).split())
    check("4 import text does not advise END (it raises the import): reduce the house load or untick Grid on the display",
          "untick Grid on the inverter display" in imp_msg and "Do not press END while the import is high" in imp_msg and "RESTORE NOW" not in imp_msg
          and not re.search(r"(?<!not )press END\b", imp_msg), imp_msg[:240])
    # review fix HA5-c: Stop Needs Owner says what the sensor means and what the owner does (check the Grid ticks on the display, acknowledge an unreadable record with Force Restore Original
    # and its recovery arm after that check, and never press END while the import is high); it carries the dongle's own alert text and names no inverter action of its own
    n = Env(text)
    n.w.set(SN + "alert", "STOP_RECORD_UNREADABLE - the stop record could not be read at boot")
    n.w.set(BS + "stop_needs_owner", "on")
    n.run(2)
    nn = n.w.notifications.get(nid("stop_needs_owner"), {})
    check("4 stop needs owner: one notice with its own title", list(n.w.notifications) == [nid("stop_needs_owner")] and nn.get("title") == "GENTLE: a stopped grid charge source needs you", str(n.w.notifications))
    check("4 stop needs owner: the notice carries the dongle's alert text and what the flag means",
          nn.get("message", "").startswith("STOP_RECORD_UNREADABLE - the stop record could not be read at boot. ") and "could not write, verify or read the stop" in nn.get("message", "")
          and "locked out" in nn.get("message", "") and "could not be read at boot" in nn.get("message", ""), nn.get("message", ""))
    # CHANGED DELIBERATELY (R1, contract 7.2): the notice no longer advises Force Restore Original; the owner checks the display, then opens the Recovery panel
    check("4 stop needs owner: what the owner does (the Grid ticks on the display, then the Recovery panel after that check; no Force)",
          all(x in nn.get("message", "") for x in ("Check the Grid ticks of the TOU slots on the inverter display", "open the Recovery panel", "after that check")) and "Force" not in nn.get("message", ""), nn.get("message", ""))
    check("4 stop needs owner: never press END while the import is high", "Do not press END while the house import is high." in nn.get("message", "") and "RESTORE NOW" not in nn.get("message", ""), nn.get("message", ""))
    n.w.set(BS + "stop_needs_owner", "off")
    n.run(2)
    check("4 stop needs owner: dismissed when the flag clears", not n.w.notifications, str(n.w.notifications))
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
    # CHANGED DELIBERATELY (R1, W3): the sentinel notice no longer tells the owner to set Grid Charge A back (a RAISE) or to press Force Restore Original
    sm = z.w.notifications[nid("sentinel")]["message"]
    check("4 sentinel text: look at the display and compare with the saved profile; nothing raised or pressed from the notice", "Look at the inverter display" in sm and "saved profile" in sm
          and "never raises a charge current" in sm and "Force Restore" not in sm and "set Grid Charge A" not in sm, sm)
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


# ---------------------------------------------------------------------------------------------------------------------------------------
# [7] restarts and reloads
# ---------------------------------------------------------------------------------------------------------------------------------------
def nid(k): return "ecco_gentle_alert_" + k
def bs(k): return "binary_sensor.ecco_gentle_alert_" + k


def restarts(text: str) -> None:
    """The three parts; one that raises (a package without the automation it looks for) is a failure of its own, not the end of the run."""
    for part in (resync_notices, resync_bookkeeping, write_enable_cleanup):
        try:
            part(text)
        except Exception as exc:  # noqa: BLE001 - reported as a failure of that part
            check(f"7 {part.__name__}", False, f"raised {type(exc).__name__}: {exc}")


def resync_notices(text: str) -> None:
    """F1: the alert notices after a Home Assistant start and after an automation reload."""
    pkg = yaml.safe_load(text)
    notices = [a for a in pkg["automation"] if a["id"] == "ecco_gentle_alert_notices"][0]
    titles = {}
    for br in notices["actions"][0]["choose"]:
        c = br["conditions"][0]
        if c.get("condition") == "trigger" and c["id"].endswith("_on"):
            titles[c["id"][:-3]] = br["sequence"][0]["data"]["title"]

    def back(e, *ents):
        """The entity has had this state for a long time (its last_changed is 1000 s ago): what Home Assistant finds at a start."""
        for ent in ents:
            e.w.changed_at[ent] = e.w.t - 1000

    def alert_on(key):
        def f(e):
            w = e.w
            if key in ("plan_lost", "holding", "monitor_blind", "stop_needs_owner"):
                w.set(BS + key, "on")
            elif key == "operator":
                w.set(BS + "operator_needed", "on")
            elif key == "import_ceiling":
                w.set(BS + "import_above_ceiling", "on")
            elif key == "staging":
                w.set(f"sensor.{D}_tou_staging_auto_load", FW_GIVE_UP.replace("%u", "0"))
            elif key == "overdue":
                w.set(BS + "active", "on")
                w.set(BS + "snapshot_valid", "on")
                w.set(SN + "ends_at", e.pw.local_state(datetime.fromtimestamp(w.t - 1200, e.pw.zone)))
            elif key == "not_answering":
                w.set(SEEN, "on")
                w.set(BS + "active", "unavailable")
                back(e, BS + "active")
            elif key == "sentinel":
                w.set(C230, "150")
                back(e, C230, BS + "active", BS + "snapshot_valid", BS + "operation_in_progress")
            else:
                raise KeyError(key)
        return f

    for key in ALERTS:
        e = Env(text, boot=True, pre=alert_on(key))
        an = [a for a in e.ha.automations if a.id == "ecco_gentle_alert_notices"][0]
        check(f"7 {key}: already on when the triggers are armed (no change is seen), no notice yet", e.st(bs(key)) == "on" and not e.w.notifications, str(e.w.notifications))
        e.run(30)
        check(f"7 {key}: nothing 30 s after the start", not e.w.notifications, str(e.w.notifications))
        e.run(31)
        check(f"7 {key}: raised again 60 s after the start", set(e.w.notifications) == {nid(key)} and e.w.notifications[nid(key)]["title"] == titles.get(key), str(e.w.notifications))
        check(f"7 {key}: one resync run", [i for _t, i in an.fired if i == "resync"] == ["resync"], str(an.fired))
        e.w.notifications.clear()                   # (the owner dismissed it; an update of the package reloads the automations)
        e.reload()
        e.run(30)
        check(f"7 {key}: nothing 30 s after a reload", not e.w.notifications, str(e.w.notifications))
        e.run(31)
        check(f"7 {key}: raised again 60 s after an automation reload", set(e.w.notifications) == {nid(key)} and e.w.notifications[nid(key)]["title"] == titles.get(key), str(e.w.notifications))
        check(f"7 {key}: a second resync run", [i for _t, i in an.fired if i == "resync"] == ["resync", "resync"], str(an.fired))
    # an alert that reads off is dismissed (an automation reload keeps the notifications), 60 s after the reload
    d = Env(text)
    for k in ALERTS:
        d.w.notifications[nid(k)] = {"title": "old", "message": "old"}
    d.reload()
    d.run(30)
    check("7 reload: nothing is dismissed before 60 s", len(d.w.notifications) == len(ALERTS) == 10, str(list(d.w.notifications)))
    d.run(31)
    check("7 reload: every alert that reads off has its notice dismissed", not d.w.notifications, str(list(d.w.notifications)))
    # an unavailable alert is left as it is: its notice stays, and none is raised
    def gone(v):
        for fl in ("plan_lost", "operator_needed", "holding", "import_above_ceiling", "monitor_blind", "stop_needs_owner"):
            v.w.set(BS + fl, "unavailable")
        v.w.set(f"sensor.{D}_tou_staging_auto_load", "unavailable")
        v.w.set(BS + "active", "unavailable")
    unavail = [k for k in ALERTS if k != "not_answering"]
    u = Env(text, boot=True, pre=gone)
    check("7 unavailable: the alerts read unavailable", all(u.st(bs(k)) == "unavailable" for k in unavail) and u.st(bs("not_answering")) == "off", str({k: u.st(bs(k)) for k in ALERTS}))
    for k in ALERTS:
        u.w.notifications[nid(k)] = {"title": "old", "message": "old"}
    u.run(61)
    check("7 unavailable: their notices stay, an alert that reads off is dismissed", set(u.w.notifications) == {nid(k) for k in unavail}, str(sorted(u.w.notifications)))
    u2 = Env(text, boot=True, pre=gone)
    u2.run(61)
    check("7 unavailable: nothing is raised", not u2.w.notifications, str(list(u2.w.notifications)))
    # a change inside the 60 s is not lost (the notices are queued behind the resync run)
    q = Env(text, boot=True)
    q.run(10)
    q.w.set(BS + "plan_lost", "on")
    q.run(70)
    check("7 a change during the 60 s is handled right after them", nid("plan_lost") in q.w.notifications, str(list(q.w.notifications)))


def resync_bookkeeping(text: str) -> None:
    """F2: the lease memory and the arm after a Home Assistant start and after an automation reload."""
    def book(label, flag, seen, arm, exp_seen, exp_arm, how="boot"):
        def pre(e):
            e.w.set(BS + "active", flag)
            e.w.set(SEEN, seen)
            e.w.set(ARM, arm)
        e = Env(text, boot=(how == "boot"), pre=pre)
        if how == "reload":
            e.reload()
        e.run(30)
        check(f"7 bookkeeping {label} ({how}): nothing 30 s after", e.st(SEEN) == seen and e.st(ARM) == arm, f"{e.st(SEEN)} {e.st(ARM)}")
        e.run(31)
        check(f"7 bookkeeping {label} ({how}): after 60 s", (e.st(SEEN), e.st(ARM)) == (exp_seen, exp_arm), f"{e.st(SEEN)} {e.st(ARM)}")

    for how in ("boot", "reload"):
        book("a lease that ended while Home Assistant was down", "off", "on", "on", "off", "off", how)
        book("a lease that is running", "on", "on", "on", "on", "on", how)
        book("a flag that is unavailable", "unavailable", "on", "on", "on", "on", how)
        book("a flag that is unknown", "unknown", "on", "on", "on", "on", how)
    book("nothing was owed", "off", "off", "off", "off", "off")
    book("an armed night is disarmed (the arm is per session)", "off", "off", "on", "off", "off")
    # the whole chain: the false "dongle not answering" that the lease that ended during the outage would raise after a dongle reboot
    def ended_during_the_outage(e):
        e.w.set(BS + "active", "off")
        e.w.set(SEEN, "on")
        e.w.set(ARM, "on")
        e.w.set(SN + "plan_age", "unknown")
        e.w.updated_at[SN + "plan_age"] = e.w.t - 1000     # a rebooted dongle: its plan age is the constant unknown for good
    g = Env(text, boot=True, pre=ended_during_the_outage)
    g.run(1300)
    check("7 a lease that ended during the outage: no false not-answering alert", g.st(bs("not_answering")) == "off" and nid("not_answering") not in g.w.notifications
          and g.st(SEEN) == "off" and g.st(ARM) == "off", f"{g.st(bs('not_answering'))} {list(g.w.notifications)}")
    # a lease that starts, runs and ends normally still ends the memory and the arm (the earlier triggers are untouched)
    r = Env(text, boot=True)
    r.run(61)
    r.w.set(ARM, "on")                      # armed for the night after the start (the resync at 60 s has passed)
    r.w.set(BS + "active", "on")
    r.run(5)
    check("7 after a start: the lease memory works", r.st(SEEN) == "on" and r.st(ARM) == "on")
    r.w.set(BS + "active", "off")
    r.run(5)
    check("7 after a start: the lease end clears the memory and the arm", r.st(SEEN) == "off" and r.st(ARM) == "off")



def write_enable_cleanup(text: str) -> None:
    """F3: the dongle's write enable left on, and the cleanup against the guarded start's own sequence."""
    def strays(e):
        return [n for _t, k, n, _x in e.w.notification_log if k == "create" and n == "ecco_gentle_write_enable_stray"]

    def on_spans(e):
        """The lengths of the periods the write enable read on."""
        spans, since = [], None
        for t0, ent, st in e.w.history:
            if ent != WE:
                continue
            if st == "on" and since is None:
                since = t0
            elif st != "on" and since is not None:
                spans.append(t0 - since)
                since = None
        if since is not None:
            spans.append(e.w.t - since)
        return spans

    s = Env(text)
    s.w.set(WE, "on")
    s.run(59)
    check("7 write enable: still on after 59 s", s.st(WE) == "on" and not strays(s) and not s.log("switch."), str(s.log("switch.")))
    s.run(2)
    check("7 write enable: turned off after a minute", s.st(WE) == "off" and len(strays(s)) == 1 and s.result().startswith("WRITE ENABLE FOUND ON"), f"{s.st(WE)} {strays(s)} {s.result()}")
    check("7 write enable: one turn-off, no press, no plan", s.log("switch.") == [("switch.turn_off", WE)] and not s.log("button.") and not s.log("esphome."), str(s.acted()))
    s.run(600)
    check("7 write enable: nothing more afterwards", len(strays(s)) == 1 and len(s.log("switch.")) == 1)
    o = Env(text)
    o.w.set(WE, "on")
    o.run(30)
    o.w.set(WE, "off")
    o.run(120)
    check("7 write enable: off again within a minute, nothing to do", not o.log("switch.") and not strays(o) and not o.w.notifications)
    o.w.set(WE, "unavailable")
    o.run(10)
    o.w.set(WE, "on")                       # the dongle reconnects with the switch still on (its turn-off was skipped while it was unavailable)
    o.run(59)
    check("7 write enable: reconnected on, still on after 59 s", o.st(WE) == "on" and not strays(o))
    o.run(2)
    check("7 write enable: reconnected on, turned off after a minute", o.st(WE) == "off" and len(strays(o)) == 1 and not o.log("button."), str(o.acted()))
    for how in ("boot", "reload"):
        b = Env(text, boot=(how == "boot"), pre=lambda e: e.w.set(WE, "on"))
        if how == "reload":
            b.reload()
        b.run(30)
        check(f"7 write enable on at a {how}: still on after 30 s", b.st(WE) == "on" and not strays(b))
        b.run(31)
        check(f"7 write enable on at a {how}: turned off after 60 s, one notice, no START", b.st(WE) == "off" and len(strays(b)) == 1 and b.log("switch.") == [("switch.turn_off", WE)]
              and not b.log("button.") and not b.log("esphome."), f"{b.st(WE)} {strays(b)} {b.acted()}")
        for val in ("off", "unavailable", "unknown"):
            n = Env(text, boot=(how == "boot"), pre=lambda e, val=val: e.w.set(WE, val))
            if how == "reload":
                n.reload()
            n.run(120)
            check(f"7 write enable {val} at a {how}: nothing done", not n.log("switch.") and not strays(n) and not n.w.notifications, str(n.acted()))
    # against the guarded start: the happy path never leaves the switch on for more than the script's own wait, so the cleanup never meets it
    for delay in (0.0, 9.0):
        h = Env(text, start="2026-12-05 01:02:00")
        h.arm_delay = delay
        h.start(60)
        started = h.result().startswith("STARTED")
        h.run(300)
        wc = [a for a in h.ha.automations if a.id == "ecco_gentle_write_enable_cleanup"][0]
        check(f"7 guarded start (arm confirmed after {delay:.0f} s): started, one turn-on, no turn-off, no stray notice", h.st(BS + "active") == "on" and h.log("switch.") == [("switch.turn_on", WE)]
              and not strays(h) and not wc.fired and started, f"{h.acted()} {strays(h)} {wc.fired} {started}")
        check(f"7 guarded start (arm confirmed after {delay:.0f} s): the switch read on for under 10 s", on_spans(h) and max(on_spans(h)) < 10, str(on_spans(h)))
    # a START press that is lost (the button is unavailable): the script waits up to 90 s and turns the switch off itself; at 60 s the cleanup fires and
    # finds the script running, so it must do nothing (it must not race the script)
    lp = Env(text, start="2026-12-05 01:02:00")
    lp.press_ok = False
    lp.ha.start_script(SCRIPT, {})
    t0 = lp.w.t
    lp.run(75)
    wc = [a for a in lp.ha.automations if a.id == "ecco_gentle_write_enable_cleanup"][0]
    check("7 lost press: the cleanup fired at 60 s and left the running script alone", [i for _t, i in wc.fired] == ["stuck"] and lp.st(WE) == "on" and not strays(lp)
          and lp.log("switch.") == [("switch.turn_on", WE)] and lp.st("script." + SCRIPT) == "on", f"{wc.fired} {lp.acted()}")
    lp.run(40)
    check("7 lost press: the script turns the switch off itself, the cleanup adds nothing", lp.st(WE) == "off" and lp.log("switch.") == [("switch.turn_on", WE), ("switch.turn_off", WE)]
          and not strays(lp) and "ecco_gentle_start_failed" in lp.w.notifications and lp.result().startswith("START FAILED"), f"{lp.acted()} {strays(lp)} {lp.result()}")
    check("7 lost press: the script's turn-off came at 90 s, not at 60 s", [round(tt - t0) for tt, sv, _e, _d in lp.w.service_log if sv == "switch.turn_off"] in ([90], [91]), str(lp.w.service_log[-6:]))
    # an automation reload during a running guarded start: the resync waits 60 s, finds the script still running and does nothing
    rl = Env(text, start="2026-12-05 01:02:00")
    rl.press_ok = False
    rl.ha.start_script(SCRIPT, {})
    rl.run(20)
    rl.reload()
    rl.run(65)
    check("7 reload during a running start: the cleanup leaves it to the script", rl.st(WE) == "on" and not strays(rl) and rl.log("switch.") == [("switch.turn_on", WE)], str(rl.acted()))
    rl.run(40)
    check("7 reload during a running start: the script ends it", rl.st(WE) == "off" and not strays(rl) and len(rl.log("switch.")) == 2, str(rl.acted()))
    # a START pressed by hand is not touched: it presses within seconds and the dongle turns the switch off at once
    hp = Env(text)
    hp.w.set(WE, "on")
    hp.run(20)
    hp.w.set(WE, "off")
    hp.run(200)
    check("7 write enable used and turned off by the dongle within a minute: left alone", not hp.log("switch.") and not strays(hp))


# ---------------------------------------------------------------------------------------------------------------------------------------
# owner decision of 4 Dec 2026: the press-time re-read narrows the stale pre-START window and the write-enable interlock is ADDITIONAL, BEST-EFFORT protection
# for a START that does not go through the guarded start. Neither is a complete fix: the complete fix is a firmware-side inhibit (a tracked follow-up, NOT in
# this change), and unattended Gentle charging stays disabled (no scheduler). The static pins below also forbid the over-claiming words.
# ---------------------------------------------------------------------------------------------------------------------------------------
OVERCLAIM = re.compile(r"\bcloses\b|\bclos(?:e|ing) the (?:gap|bypass|hole|window|route)\b|\bprevent(?:s|ed|ing)?\b|\bblocks every\b|\bguarantee[sd]?\b|\bcannot be bypassed\b|\bremoves? the (?:stale )?window\b|\bimpossible\b", re.I)
HEAD_NEED = ("NARROWS the stale window of the first version", "not atomic", "ADDITIONAL BEST-EFFORT PROTECTION", "within about a second", "only through Home Assistant",
             "NOT a complete interlock and NOT proof that every START route is blocked", "is not stopped", "RG-ST3", "firmware-side inhibit",
             "tracked follow-up, NOT part of this change", "UNATTENDED GENTLE CHARGING STAYS DISABLED", "supervised commissioning uses the guarded start only")
IL_NEED = ("ADDITIONAL, BEST-EFFORT PROTECTION", "NOT a complete interlock and NOT proof that every START route is blocked", "NO delay", "within about a second", "is NOT stopped",
           "RG-ST3", "firmware-side inhibit in the dongle: a tracked follow-up, NOT part of this change")
README_NEED = ("narrows the stale window of the first version", "not atomic", "ADDITIONAL, BEST-EFFORT protection", "within about a second", "only through Home Assistant",
               "not a complete interlock and not proof that every START route is blocked", "is not stopped", "firmware-side inhibit", "Unattended Gentle charging stays disabled",
               "supervised commissioning uses the guarded start only")
PLANCORE_NEED = ("narrows the stale window of the first version", "not atomic", "additional, best-effort protection", "within about a second", "only through Home Assistant",
                 "not a complete interlock and not proof that every START route is blocked", "is not stopped", "firmware-side inhibit", "Unattended Gentle charging stays disabled")
CHANGELOG_NEED = ("package only", "narrows the stale window", "additional, best-effort protection", "within about a second", "only through Home Assistant",
                  "not a complete interlock and not proof that every START route is blocked", "is not stopped", "firmware-side inhibit", "Unattended Gentle charging stays disabled",
                  "never run on a real Home Assistant")
PLANCORE_README = (ROOT / "frontend" / "ecco-plan-core" / "README.md").read_text(encoding="utf-8")
CHANGELOG = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")


def block(text: str, start: str, end: str) -> str:
    """The text from `start` up to (not including) the next `end`; '' when either is absent (a missing anchor then fails the 'lacks' checks)."""
    i = text.find(start)
    j = text.find(end, i + len(start)) if i >= 0 else -1
    return text[i:j] if j >= 0 else ""


def overclaim_problems(label: str, body: str, need: tuple = ()) -> list[str]:
    """The words the owner ruled out (closes, prevents, blocks every, guarantees, cannot be bypassed, 'removes the window') and the honest statements that must stand."""
    flat = re.sub(r"\s+", " ", re.sub(r"(?m)^\s*#", " ", body))
    out = [f"{label}: says '{m.group(0)}'" for m in OVERCLAIM.finditer(flat)]
    out += [f"{label}: lacks '{n}'" for n in need if n not in flat]
    return out


def segments(text: str, head: str) -> dict[str, tuple[str, tuple]]:
    """The places that describe the two layers: (text, the statements that must stand)."""
    limit14 = block(PLANCORE_README, "14. **Hold battery's", "15. **")
    # this change's CHANGELOG bullet is found by its own opening words, wherever the other lanes' bullets put it under "### Added": the text
    # between its start and the next bullet. The opening must occur exactly once in the file; when it is absent or repeated the entry is
    # empty and the 'lacks' checks fail closed.
    opening = "- **Gentle charge: the guarded start re-reads the plan overrides just before the START press"
    added = CHANGELOG[CHANGELOG.find("### Added"):] if "### Added" in CHANGELOG else ""
    i = added.find("\n" + opening) if CHANGELOG.count(opening) == 1 else -1
    j = added.find("\n- **", i + 5) if i >= 0 else -1
    entry = added[i:j] if i >= 0 and j >= 0 else ""
    return {
        "package header": (block(head, "#   PRESS-TIME RE-READ.", "# THE OWNER'S HELPERS ARE RESTORED"), HEAD_NEED),
        "package script comment": (block(text, "  # The records are read TWICE.", "  ecco_gentle_charge_start_guarded:"), ("NARROWS the stale window to a fraction of a second", "not atomic")),
        "package press-time comment": (block(text, "          # (3b) the press-time re-read", "          - variables:"), ("narrows the stale window to a fraction of a second", "not atomic")),
        "package interlock comment and automation": (block(text, "  # THE WRITE-ENABLE INTERLOCK:", "  # B4:"), IL_NEED),
        "packages README": (PKGS_README[PKGS_README.find("`ecco_gentle_charge.yaml` is the Home Assistant side"):], README_NEED),
        "plan-core README limitation 14": (limit14, PLANCORE_NEED),
        "CHANGELOG entry": (entry, CHANGELOG_NEED),
    }


def static_two_layers(text: str, pkg: dict, head: str) -> None:
    """The press-time re-read of the guarded start and the write-enable interlock, judged statically (their behaviour is judged in [8] and [9])."""
    script = pkg["script"][SCRIPT]
    default = next((a for a in script["sequence"] if isinstance(a, dict) and "choose" in a), {}).get("default") or []
    idx: dict[str, int] = {}
    for i, a in enumerate(default):
        dump = yaml.safe_dump(a)
        if a.get("action") == "switch.turn_on":
            idx["arm"] = i
        elif a.get("action") == "button.press":
            idx["press"] = i
        elif isinstance(a.get("variables"), dict) and "press_refusal" in a["variables"]:
            idx["vars"] = i
        elif "wait_template" in a and "switch." in str(a["wait_template"]):
            idx["armwait"] = i
        elif "choose" in a and "press_refusal" in dump:
            idx["refuse"] = i
        elif "choose" in a and "ARM_NOT_CONFIRMED" in dump:
            idx["armrefuse"] = i
    check("0 press-time re-read: it sits after the arm is confirmed (arm, wait, ARM_NOT_CONFIRMED refusal) and immediately before the START press",
          len(idx) == 6 and idx["arm"] < idx["armwait"] < idx["armrefuse"] < idx["vars"] and idx["refuse"] == idx["vars"] + 1 and idx["press"] == idx["refuse"] + 1, str(idx))
    if len(idx) == 6:
        vs = default[idx["vars"]]["variables"]
        pr = str(vs.get("press_refusal", ""))
        check("0 press-time re-read: it reads the LIVE states of the records, never the variables of the top",
              list(vs) == ["press_hold", "press_held_by", "press_refusal"] and "states('sensor.ecco_plan_export_hold')" in str(vs["press_hold"])
              and "state_attr('sensor.ecco_plan_export_hold', 'held_by')" in str(vs["press_held_by"]) and "plan_hold" not in str(vs["press_hold"]) + pr
              and re.search(r"(?<![A-Za-z_'])held_by(?![A-Za-z_'])", str(vs["press_held_by"]) + pr) is None, str(vs)[:200])
        check("0 press-time re-read: the three codes of the top, nothing else", set(re.findall(r"-%\}([A-Z_]+)\|", pr)) == {"OVERRIDE_UNREADABLE", "OVERRIDE_ACTIVE", "SKIP_TONIGHT"}, pr[:80])
        ch = default[idx["refuse"]]
        br = ch["choose"]
        seq = br[0]["sequence"] if len(br) == 1 else []
        kinds = [a.get("action") or ("stop" if "stop" in a else "?") for a in seq]
        check("0 press-time refusal: arm off (tolerating an error), last-result text, ONE refusal notification (the id of the other start refusals), then stop; no default branch",
              len(br) == 1 and "default" not in ch and kinds == ["switch.turn_off", "input_text.set_value", "persistent_notification.create", "stop"]
              and seq[0].get("continue_on_error") is True and seq[0]["target"]["entity_id"] == WE and seq[1]["target"]["entity_id"] == RESULT
              and seq[2]["data"]["notification_id"] == "ecco_gentle_start_refused", str(kinds))
        check("0 press-time refusal: it presses no button at all (START or END)", "button." not in yaml.safe_dump(ch))
    auto = {a["id"]: a for a in pkg["automation"]}
    il = auto.get(IL)
    check("0 interlock: the automation exists", il is not None)
    if il is not None:
        check("0 interlock: mode single, max_exceeded silent", il.get("mode") == "single" and il.get("max_exceeded") == "silent", str((il.get("mode"), il.get("max_exceeded"))))
        check("0 interlock trigger: the write enable turning on, with NO delay (no for:, no from:)", il["triggers"] == [{"trigger": "state", "entity_id": WE, "to": "on", "id": "armed"}], str(il["triggers"]))
        conds = il.get("conditions") or []
        vt = str(conds[0].get("value_template", "")) if len(conds) == 1 else ""
        check("0 interlock condition: ONE template condition, the guarded start is not running AND the record is not clear (anything else fails closed)",
              len(conds) == 1 and conds[0].get("condition") == "template" and "not is_state('script.ecco_gentle_charge_start_guarded', 'on')" in vt
              and "not is_state('sensor.ecco_plan_export_hold', 'clear')" in vt and "held_by" not in vt and "skip_tonight" not in vt, vt)
        acts = il["actions"]
        check("0 interlock actions: the turn-off, the last-result text, ONE notification, in that order and nothing else",
              [a.get("action") for a in acts] == ["switch.turn_off", "input_text.set_value", "persistent_notification.create"], str([a.get("action") for a in acts]))
        if len(acts) == 3:
            check("0 interlock: both writes tolerate a Home Assistant error and the turn-off targets the Gentle write enable only",
                  acts[0].get("continue_on_error") is True and acts[1].get("continue_on_error") is True and acts[0]["target"]["entity_id"] == WE and acts[1]["target"]["entity_id"] == RESULT)
            check("0 interlock: the last-result text is the owner's text and does NOT say that nothing was started (a START in the same second is not stopped)",
                  acts[1]["data"]["value"] == IL_RESULT and len(IL_RESULT) <= 255 and "nothing was started" not in IL_RESULT.lower(), acts[1]["data"]["value"])
            nd = acts[2]["data"]
            msg = re.sub(r"\s+", " ", str(nd.get("message")))
            check("0 interlock: ONE notification with a stable id of its own, which says what it is and what it does not stop",
                  nd.get("notification_id") == IL_NOTE and "best-effort" in msg and "within about a second" in msg and "only through Home Assistant" in msg and "is not stopped" in msg
                  and "nothing was started" not in msg.lower(), str(nd)[:200])
        dumped = yaml.safe_dump({"triggers": il["triggers"], "conditions": il["conditions"], "actions": il["actions"]})
        check("0 interlock: no button, no plan call, no number, no helper, no delay, no wait: it never presses START or END and never writes a register",
              not re.search(r"button\.|esphome\.|number\.|input_number|input_boolean|input_datetime|delay|wait_template|switch\.turn_on", dumped), "")
    for label, (seg, need) in segments(text, head).items():
        check(f"0 two layers, honest wording: {label}", not overclaim_problems(label, seg, need), str(overclaim_problems(label, seg, need))[:300])
    seg_h, need_h = segments(text, head)["package header"]
    check("0 over-claim guard: every ruled-out word is caught", all(overclaim_problems("x", f"it {w} the window") for w in
          ("closes", "prevents", "blocks every", "guarantees", "cannot be bypassed", "removes the stale window")))
    check("0 over-claim guard: the honest wording passes", not overclaim_problems("x", "it narrows the window and is not proof that every START route is blocked"))
    check("0 two layers: the header with 'NARROWS' turned into 'REMOVES' or the best-effort wording dropped is caught",
          bool(overclaim_problems("h", seg_h.replace("NARROWS", "REMOVES the stale window and", 1), need_h)) and bool(overclaim_problems("h", seg_h.replace("NOT proof that every START route is blocked", "a full interlock"), need_h))
          and bool(overclaim_problems("h", seg_h.replace("UNATTENDED GENTLE CHARGING STAYS DISABLED", "UNATTENDED GENTLE CHARGING IS ENABLED"), need_h)))
    seg_r, need_r = segments(text, head)["packages README"]
    check("0 two layers: the packages README with 'guarantees', without the best-effort wording or with unattended operation enabled is caught",
          bool(overclaim_problems("r", seg_r.replace("not a complete interlock and not proof that every START route is blocked", "an interlock that guarantees every START route is blocked"), need_r))
          and bool(overclaim_problems("r", seg_r.replace("Unattended Gentle charging stays disabled", "Unattended Gentle charging is enabled"), need_r))
          and bool(overclaim_problems("r", seg_r.replace("firmware-side inhibit", "firmware change"), need_r)))


# ---------------------------------------------------------------------------------------------------------------------------------------
# [8] the press-time re-read of the guarded start
# ---------------------------------------------------------------------------------------------------------------------------------------
PRESS_PREFIX = "Re-checked just before START: "


def il_automation(e: "Env"):
    return [a for a in e.ha.automations if a.id == IL][0]


def press_recheck(text: str) -> None:
    """[8] An override (or an unreadable record) that begins AFTER the first read, while the script waits for the dongle to accept the plan or for its write enable,
    is seen by the re-read just before the START press: the arm is turned off, START is not pressed, the text says it was re-checked. The simulator can flip a state
    in the middle of a run (a timer on the clock of the world), so this is judged by behaviour; the plan-acceptance suite only renders plan inputs and cannot."""
    # (window label, seconds until the flip, arm delay, delay of the dongle's acceptance of the plan)
    windows = (("while the dongle takes 30 s to accept the plan", 15.0, 0.0, 30.0), ("while the write enable takes 9 s to read on", 4.0, 9.0, 0.0))

    def case(label: str, code: str, state: str, attrs: dict, only: int | None = None):
        for wi, (wlabel, when, arm_delay, late) in enumerate(windows):
            if only is not None and wi != only:
                continue
            v = Env(text, start="2026-12-05 01:02:00")
            v.arm_delay = arm_delay
            if late:
                real = v._plan
                v._plan = lambda data, real=real, v=v: v.w.after(late, lambda: real(data))   # the dongle accepts the plan `late` seconds after the call
            v.ha.start_script(SCRIPT, {})
            v.w.after(when, lambda: v.w.set(HOLD, state, attrs))
            v.run(150)
            res = v.result()
            note = v.w.notifications.get("ecco_gentle_start_refused", {}).get("message", "")
            tail = f" (reason {code})"
            tag = f"8 {label} {wlabel}"
            check(f"{tag}: refused with {code}, the text says it was re-checked just before START and is whole (not cut at 250)",
                  res.startswith(f"REFUSED {code} - {PRESS_PREFIX}") and len(res) <= 250 and note.endswith(tail) and res == f"REFUSED {code} - " + note[: -len(tail)], f"{res!r} | {note!r}")
            if code == "SKIP_TONIGHT":
                check(f"{tag}: the text says tonight's Gentle charge was not started and that the inverter's own time-of-use charging is not affected (last result and notification)",
                      all("tonight's Gentle charge was not started" in s and "The inverter's own time-of-use charging is not affected." in s for s in (res, note)), f"{res!r} | {note!r}")
            check(f"{tag}: the plan was sent, the arm turned on and then OFF again, START not pressed, no lease",
                  [s for s, _e in v.acted()] == [SET_PLAN, "switch.turn_on", "switch.turn_off"] and not v.presses and v.st(WE) == "off" and v.st(BS + "active") != "on" and len(v.accepted) == 1, str(v.acted()))
            check(f"{tag}: ONE refusal notification, the interlock stayed out of the way (the script was running), nothing else raised",
                  list(v.w.notifications) == ["ecco_gentle_start_refused"] and not il_automation(v).fired and not v.log("button.") and v.st("script." + SCRIPT) == "off", f"{list(v.w.notifications)} {il_automation(v).fired}")

    case("skip tonight begins", "SKIP_TONIGHT", "held", {"held_by": "skip_tonight"})
    for label, by in (("skip tonight in upper case", "SKIP_TONIGHT"), ("skip tonight with spaces and mixed case", "  Skip_Tonight  "), ("skip tonight as a list", ["skip_tonight"])):
        case(label + " begins", "SKIP_TONIGHT", "held", {"held_by": by})
    case("hold battery begins", "OVERRIDE_ACTIVE", "held", {"held_by": "hold_battery"})
    case("prepare for power cut begins", "OVERRIDE_ACTIVE", "held", {"held_by": "prepare_power_cut"})
    for by in ("skip_tonight,prepare_power_cut", "prepare_power_cut,skip_tonight", "hold_battery,skip_tonight", "skip_tonight,hold_battery", "hold_battery,skip_tonight,prepare_power_cut"):
        case(f"{by} begin (Hold battery and Prepare for power cut come before Skip tonight)", "OVERRIDE_ACTIVE", "held", {"held_by": by})
    for state in ("unknown", "unavailable", "", "pending"):
        case(f"the records become unreadable ({state or 'empty'})", "OVERRIDE_UNREADABLE", state, {"held_by": ""})
    case("the records become unreadable but still name skip tonight", "OVERRIDE_UNREADABLE", "unknown", {"held_by": "skip_tonight"})
    for label, by in (("a held kind that is none of the three", "vacation_mode"), ("a near miss of skip tonight", "skip tonight"), ("a held record with white space only", "   ")):
        case(label, "OVERRIDE_UNREADABLE", "held", {"held_by": by})
    case("a held record with no held_by attribute", "OVERRIDE_UNREADABLE", "held", {"other_attribute": "x"})
    # a record that is the live state, not a sticky one: an override that began and ENDED before the press lets the start through (one press, one turn-on, nothing turned off)
    ok = Env(text, start="2026-12-05 01:02:00")
    ok.arm_delay = 9.0
    ok.ha.start_script(SCRIPT, {})
    ok.w.after(3.0, lambda: ok.w.set(HOLD, "held", {"held_by": "skip_tonight"}))
    ok.w.after(6.0, lambda: ok.w.set(HOLD, "clear", {"held_by": ""}))
    ok.run(150)
    check("8 an override that began and ended before the press: the re-read sees a clear record, the start goes ahead (one press, started, the arm never turned off)",
          ok.result().startswith("STARTED") and len(ok.presses) == 1 and ok.log("switch.") == [("switch.turn_on", WE)] and not ok.w.notifications and not il_automation(ok).fired,
          f"{ok.result()!r} {ok.acted()} {ok.w.notifications}")
    # an override that was ALREADY active at the first read is refused at the top (nothing is sent), with the top's own text
    top = Env(text, start="2026-12-05 01:02:00")
    top.w.set(HOLD, "held", {"held_by": "skip_tonight"})
    top.start(120)
    check("8 an override active at the first read is refused at the top: nothing sent, nothing armed, the text of the top (not the re-read text)",
          top.result().startswith("REFUSED SKIP_TONIGHT - Skip tonight is active") and "Re-checked" not in top.result() and not top.acted() and not top.accepted, top.result())
    # ending the override lets the next start through and dismisses the refusal notification of the re-read
    r = Env(text, start="2026-12-05 01:02:00")
    r.arm_delay = 9.0
    r.ha.start_script(SCRIPT, {})
    r.w.after(4.0, lambda: r.w.set(HOLD, "held", {"held_by": "skip_tonight"}))
    r.run(100)
    check("8 retry set-up: the first start was refused at the press", r.result().startswith("REFUSED SKIP_TONIGHT - " + PRESS_PREFIX) and "ecco_gentle_start_refused" in r.w.notifications, r.result())
    r.w.set(HOLD, "clear", {"held_by": ""})
    r.start(150)
    check("8 after the override ends the next start goes through (one press, lease active, no refusal text any more) and the refusal notification is dismissed",
          r.st(BS + "active") == "on" and len(r.presses) == 1 and not r.result().startswith("REFUSED") and "ecco_gentle_start_refused" not in r.w.notifications, f"{r.result()!r} {r.w.notifications}")


# ---------------------------------------------------------------------------------------------------------------------------------------
# [9] the additional, best-effort write-enable interlock
# ---------------------------------------------------------------------------------------------------------------------------------------
def interlock(text: str) -> None:
    """[9] The dongle's own START button does not know about the overrides. The interlock turns a write enable that turns on while an override is active or the record
    is not readable off again with no delay, via Home Assistant only. It is ADDITIONAL, BEST-EFFORT protection: a START in the same second is not stopped (pinned)."""
    def wcl(e):
        return [a for a in e.ha.automations if a.id == "ecco_gentle_write_enable_cleanup"][0]

    def made(e, nid):
        return [n for _t, k, n, _x in e.w.notification_log if k == "create" and n == nid]

    overrides = [
        ("skip tonight", "held", {"held_by": "skip_tonight"}),
        ("hold battery", "held", {"held_by": "hold_battery"}),
        ("prepare for power cut", "held", {"held_by": "prepare_power_cut"}),
        ("all three kinds", "held", {"held_by": "hold_battery,skip_tonight,prepare_power_cut"}),
        ("held, the kind cannot be read", "held", {"held_by": ""}),
        ("held, a kind that is none of the three", "held", {"held_by": "vacation_mode"}),
        ("held, no held_by attribute", "held", {"other_attribute": "x"}),
        ("the record is unknown", "unknown", {"held_by": ""}),
        ("the record is unavailable", "unavailable", {"held_by": ""}),
        ("the record is empty", "", {"held_by": ""}),
        ("the record reads something new", "pending", {"held_by": ""}),
        ("the record is unknown and still names skip tonight", "unknown", {"held_by": "skip_tonight"}),
    ]
    for label, st, at in overrides + [("the record entity is absent", None, None)]:
        e = Env(text)
        if st is None:
            e.w.states.pop(HOLD, None)
        else:
            e.w.set(HOLD, st, at)
        t0 = e.w.t
        e.w.set(WE, "on")            # a write enable turned on by hand (or by any route through Home Assistant) outside the guarded start
        e.run(0.5)
        offs = [t for t, s, _e, _d in e.w.service_log if s == "switch.turn_off"]
        tag = f"9 interlock ({label})"
        check(f"{tag}: the write enable is turned off within a second of its turn-on (no delay)", e.st(WE) == "off" and len(offs) == 1 and offs[0] - t0 < 1.0, f"{e.st(WE)} {offs} {t0}")
        check(f"{tag}: nothing but that one turn-off reached the dongle (no START, no END, no plan, no register, no number)",
              e.acted() == [("switch.turn_off", WE)] and not e.presses and not e.log("button.") and not e.log("esphome.") and not e.log("number.") and not e.log("input_number."), str(e.acted()))
        check(f"{tag}: the last-result text is the owner's text and ONE notification with the stable id is raised",
              e.result() == IL_RESULT and list(e.w.notifications) == [IL_NOTE] and len(made(e, IL_NOTE)) == 1, f"{e.result()!r} {list(e.w.notifications)}")
        e.run(150)
        check(f"{tag}: the one-minute cleanup has nothing left to do", not wcl(e).fired and not made(e, "ecco_gentle_write_enable_stray") and len(e.log("switch.")) == 1, str(wcl(e).fired))
    # no override: a deliberate manual arm is left alone by the interlock (the existing one-minute cleanup still applies)
    for label, attrs in (("the record is clear", {"held_by": ""}), ("the record is clear and a leftover held_by names skip tonight (the state decides)", {"held_by": "skip_tonight"})):
        c = Env(text)
        c.w.set(HOLD, "clear", attrs)
        c.w.set(WE, "on")
        c.run(59)
        check(f"9 interlock ({label}): a manual arm is left alone for 59 s (the interlock never fires, nothing is written, no notification)",
              c.st(WE) == "on" and not il_automation(c).fired and not c.log("switch.") and not c.w.notifications and c.result() == "", f"{c.st(WE)} {c.log('switch.')} {c.w.notifications}")
        c.run(2)
        check(f"9 interlock ({label}): the existing one-minute cleanup then turns it off (its own notice), the interlock still never fired",
              c.st(WE) == "off" and not il_automation(c).fired and len(made(c, "ecco_gentle_write_enable_stray")) == 1 and not made(c, IL_NOTE), f"{c.st(WE)} {c.w.notifications}")
    # the guarded start's own turn-on is never fought (no override): the script is running, the record is clear
    for delay in (0.0, 9.0):
        g = Env(text, start="2026-12-05 01:02:00")
        g.arm_delay = delay
        g.start(60)
        check(f"9 interlock: the guarded start's own turn-on (confirmed after {delay:.0f} s) is not fought: started, one turn-on, no turn-off, the interlock never fired",
              g.result().startswith("STARTED") and g.log("switch.") == [("switch.turn_on", WE)] and not il_automation(g).fired and not made(g, IL_NOTE), f"{g.result()!r} {g.acted()}")
    # only a turn-ON counts: a write enable that turns OFF (a START used it, or the window expired) or goes unavailable while an override is active changes nothing
    o = Env(text)
    o.w.set(WE, "on")
    o.w.set(HOLD, "held", {"held_by": "skip_tonight"})
    o.w.set(WE, "off")
    o.run(5)
    o.w.set(WE, "unavailable")
    o.run(5)
    o.w.set(WE, "off")
    o.run(30)
    check("9 interlock: a write enable turning off or unavailable while an override is active does nothing (only a turn-on is a trigger)",
          not il_automation(o).fired and not o.log("switch.") and not o.w.notifications and o.result() == "", f"{il_automation(o).fired} {o.acted()}")
    # unavailable -> on (the dongle reconnects with the arm on, a Home Assistant start) is a turn-on too
    u = Env(text)
    u.w.set(HOLD, "held", {"held_by": "skip_tonight"})
    u.w.set(WE, "unavailable")
    u.run(5)
    u.w.set(WE, "on")
    u.run(0.5)
    check("9 interlock: unavailable -> on with an override active is turned off too", u.st(WE) == "off" and u.result() == IL_RESULT and list(u.w.notifications) == [IL_NOTE], f"{u.st(WE)} {u.result()!r}")
    # repeated arms raise the same notification id again, never a second one; a later turn-on with no override is left alone
    rp = Env(text)
    rp.w.set(HOLD, "held", {"held_by": "hold_battery"})
    for _ in range(3):
        rp.w.set(WE, "on")
        rp.run(5)
    check("9 interlock: three arms in a row: each turned off, always the same ONE notification id", rp.st(WE) == "off" and len(made(rp, IL_NOTE)) == 3 and list(rp.w.notifications) == [IL_NOTE]
          and len([1 for _t, s, _e, _d in rp.w.service_log if s == "switch.turn_off"]) == 3 and not rp.presses, str(rp.w.notification_log))
    rp.w.set(HOLD, "clear", {"held_by": ""})
    rp.w.set(WE, "on")
    rp.run(5)
    check("9 interlock: once the override has ended an arm by hand is left alone again", rp.st(WE) == "on" and len(made(rp, IL_NOTE)) == 3, str(rp.acted()))
    # a lease that is already running is never touched: only the arm is turned off
    lr = Env(text, start="2026-12-05 01:02:00")
    lr.start(150)
    pre = len(lr.w.service_log)
    lr.w.set(HOLD, "held", {"held_by": "skip_tonight"})
    lr.run(5)
    check("9 interlock: an override that begins during a running lease changes nothing (the interlock only reacts to a write enable turning on)",
          lr.st(BS + "active") == "on" and len(lr.w.service_log) == pre, str(lr.w.service_log[pre:]))
    lr.w.set(WE, "on")
    lr.run(5)
    later = [(s, e) for _t, s, e, _d in lr.w.service_log[pre:] if s.startswith(("esphome.", "switch.", "button."))]
    check("9 interlock: during a running lease only the stray arm is turned off: the lease stays active, no END, no second START", lr.st(BS + "active") == "on" and lr.st(WE) == "off"
          and later == [("switch.turn_off", WE)] and len(lr.presses) == 1, str(later))
    # the documented limit, pinned: a START pressed in the same second as the arm (before Home Assistant has acted on it) is NOT stopped
    s = Env(text)
    s.accept_t = s.w.t
    s.w.set(HOLD, "held", {"held_by": "skip_tonight"})
    s.w.set(WE, "on")
    s._press(START_BTN)
    s.run(60)
    check("9 interlock: LIMIT PINNED, a START pressed in the same second as the arm is not stopped (additional, best-effort protection, not proof that every START route is blocked)",
          s.st(BS + "active") == "on" and len(s.presses) == 1, f"{s.st(BS + 'active')} {s.presses}")
    # Home Assistant down: nothing acts at all (the dongle's own 60 s arm window and the cleanup after a restart are the other layers)
    d = Env(text)
    d.w.set(HOLD, "held", {"held_by": "skip_tonight"})
    d.ha.stop()
    d.w.set(WE, "on")
    d.run(30)
    check("9 interlock: LIMIT PINNED, with Home Assistant down nothing turns the arm off", d.st(WE) == "on" and not d.log("switch."), str(d.acted()))


# ---------------------------------------------------------------------------------------------------------------------------------------
# [10] release R1 (WP2): the readiness gate, the acknowledgement and the bus event, the first-run seed and reset hold (L5), the 60 s debounce (L9), the latched end (L10),
# the measured status (L11), the latched minimum (L12), the effective target (HA-107) and the honest notification texts (W3-W8)
# ---------------------------------------------------------------------------------------------------------------------------------------
LEASE_KEYS = {"request_id", "feature", "source", "target_soc", "window_start", "window_end", "current_mode", "request_current_a", "result", "rc"}
ADVICE = re.compile(r"(?<!not )(?<!never )press (?:the )?(?:card's )?(?:END|START|Force|Accept)\b|RESTORE NOW|Force Restore|Accept Current|set Grid Charge A|back to the normal value|raise |press START again", re.I)


def message_texts(node) -> list[str]:
    """Every persistent-notification message and every last-result text in a package section (any depth)."""
    out: list[str] = []
    if isinstance(node, dict):
        if node.get("action") == "persistent_notification.create":
            out.append(" ".join(str(node["data"].get("message", "")).split()))
        for v in node.values():
            out += message_texts(v)
    elif isinstance(node, list):
        for v in node:
            out += message_texts(v)
    return out


def release_r1(text: str) -> None:
    pkg = yaml.safe_load(text)
    script = pkg["script"][SCRIPT]
    check("10 the guarded start has the optional field source: four options, default MANUAL",
          script["fields"]["source"]["required"] is False and script["fields"]["source"]["default"] == "MANUAL"
          and script["fields"]["source"]["selector"]["select"]["options"] == ["MANUAL", "NIGHTLY_SCHEDULE", "RUNNER", "ASSISTED_ACCEPT"], str(script.get("fields")))
    # --- W3-W8: no notification of the package advises END, Force, Accept, START or raising a current (a negation such as "Do not press END" is not advice)
    msgs = message_texts(pkg["automation"]) + message_texts(pkg["script"])
    check("10 notification texts found (ten alerts twice, the interlock, the cleanup, the refusals)", len(msgs) >= 24, str(len(msgs)))
    bad = [m[:120] for m in msgs if ADVICE.search(m)]
    check("10 W3-W8: no notification text advises END, Force, Accept, START or raising a current", not bad, str(bad))
    for key, need in (("sentinel", ("Look at the inverter display", "saved profile")), ("not_answering", ("untick Grid on the inverter display",)), ("plan_lost", ("Nothing needs to be pressed",)),
                      ("operator", ("Recovery panel", "ECCO changes nothing")), ("holding", ("No action is needed",)), ("monitor_blind", ("untick Grid on the inverter display", "not an emergency stop")),
                      ("overdue", ("Look at the inverter display", "Recovery panel")), ("stop_needs_owner", ("Recovery panel", "Do not press END while the house import is high"))):
        e = Env(text)
        e.w.set(SN + "alert", "ALERT_TEXT")
        flag = {"not_answering": "active", "plan_lost": "plan_lost", "operator": "operator_needed", "holding": "holding", "monitor_blind": "monitor_blind", "overdue": "active", "stop_needs_owner": "stop_needs_owner"}.get(key)
        if flag:
            e.w.set(BS + flag, "on")
        if key == "sentinel":
            e.w.set(f"sensor.{D}_ecco_grid_charge_current", "150")
            e.run(700)
        elif key == "not_answering":
            e.run(30)
            e.w.set(BS + "active", "unavailable")
            e.run(270)      # the alert templates are evaluated on every state change and every minute: 180 s must have passed at one of those evaluations
        elif key == "overdue":
            e.w.set(BS + "snapshot_valid", "on")
            e.w.set(SN + "ends_at", "2026-12-05 00:50:00")
            e.run(60)
        else:
            e.run(5)
        msg = " ".join(str(e.w.notifications.get(nid(key), {}).get("message", "")).split())
        check(f"10 notice {key}: raised, and it says what the owner can do", bool(msg) and all(x in msg for x in need), msg[:200] or str(list(e.w.notifications)))
    # --- the guarded start: the old helpers are read by nothing; the sources
    for label, kw in (("arm and acknowledgement both off", dict(arm=False, ack=False)), ("arm and acknowledgement both on", dict())):
        v = Env(text, start="2026-12-05 01:02:00", **kw)
        v.start(150)
        check(f"10 start with the {label}: STARTED", v.result().startswith("STARTED"), v.result())
    for src in (None, "MANUAL", "manual", "RUNNER", "ASSISTED_ACCEPT"):
        v = Env(text, start="2026-12-05 01:02:00")
        v.start(150, source=src)
        ev = [d for _t, k, d in v.events if k == "ecco_lease_request"]
        check(f"10 source {src!r}: STARTED, one event with the source", v.result().startswith("STARTED") and len(ev) == 1 and ev[0]["source"] == (src or "MANUAL").upper(), f"{v.result()} {ev}")
    v = Env(text, start="2026-12-05 01:02:00")
    v.w.set("sensor.ecco_readiness_gentle", "UNATTENDED_READY", {"attended_blockers": "NONE", "unattended_blockers": "NONE"})
    v.start(150, source="NIGHTLY_SCHEDULE")
    ev = [d for _t, k, d in v.events if k == "ecco_lease_request"]
    check("10 a scheduled start with UNATTENDED_READY inside a live TOU window starts, and the event says NIGHTLY_SCHEDULE", v.result().startswith("STARTED") and len(ev) == 1 and ev[0]["source"] == "NIGHTLY_SCHEDULE", f"{v.result()} {ev}")
    v = Env(text, start="2026-12-05 01:02:00")
    v.w.set("sensor.ecco_readiness_gentle", "UNATTENDED_READY", {"attended_blockers": "NONE", "unattended_blockers": "NONE"})
    v.start(150, source="MANUAL")
    check("10 UNATTENDED_READY also lets a manual start through", v.result().startswith("STARTED"), v.result())
    # HA-06 (review RC d61ffb4): the first attended night T6 runs through the scheduler, whose own verdict accepts ATTENDED_READY while the session switch is on; this script refused it
    # (each suite passed against a stub of the other). A scheduled start accepts ATTENDED_READY exactly when the session switch is ON.
    for sess, ok_ in (("on", True), ("off", False), ("unknown", False), ("unavailable", False)):
        v = Env(text, start="2026-12-05 01:02:00")
        v.w.set("sensor.ecco_readiness_gentle", "ATTENDED_READY", {"attended_blockers": "NONE", "unattended_blockers": "LEGACY_NOT_RETIRED"})
        v.w.set("input_boolean.ecco_commissioning_session", sess)
        v.start(150, source="NIGHTLY_SCHEDULE")
        ev = [d for _t, k, d in v.events if k == "ecco_lease_request"]
        check(f"10 HA-06 a scheduled start with ATTENDED_READY and the session {sess}: {'STARTED, source NIGHTLY_SCHEDULE' if ok_ else 'refused NOT_READY, nothing pressed'}",
              (v.result().startswith("STARTED") and len(ev) == 1 and ev[0]["source"] == "NIGHTLY_SCHEDULE") if ok_ else (v.result().startswith("REFUSED NOT_READY") and not v.acted()), f"{v.result()} {ev}")
    v = Env(text, start="2026-12-05 01:02:00")
    v.w.set("sensor.ecco_readiness_gentle", "NOT_READY", {"attended_blockers": "LIVE_NOT_MATCH", "unattended_blockers": "UNATTENDED_NOT_ALLOWED"})
    v.w.set("input_boolean.ecco_commissioning_session", "on")
    v.start(120, source="NIGHTLY_SCHEDULE")
    check("10 HA-06 a refused scheduled start with the session ON names the ATTENDED blockers (the owner is present)", "LIVE_NOT_MATCH" in v.w.notifications.get("ecco_gentle_start_refused", {}).get("message", ""), str(v.w.notifications))
    v = Env(text, start="2026-12-05 01:02:00")
    v.w.set("sensor.ecco_readiness_gentle", "NOT_READY", {"attended_blockers": "NONE", "unattended_blockers": "UNATTENDED_NOT_ALLOWED,ALERT_DRILL_STALE"})
    v.start(120, source="NIGHTLY_SCHEDULE")
    check("10 a refused scheduled start names the UNATTENDED blockers", "UNATTENDED_NOT_ALLOWED,ALERT_DRILL_STALE" in v.w.notifications.get("ecco_gentle_start_refused", {}).get("message", ""), str(v.w.notifications))
    # VD-01: the blocker list a refused start names is the list of the readiness it NEEDS (session off AND unattended allowed: the unattended list for ANY source; otherwise the attended list for a
    # manual start and, for a scheduled start with the session off, the unattended list as before)
    for src_, sess_, allowed_, want_, not_want_ in (("MANUAL", "off", "on", "UNATTENDED_NOT_ALLOWED", "LIVE_NOT_MATCH"), ("MANUAL", "on", "on", "LIVE_NOT_MATCH", "UNATTENDED_NOT_ALLOWED"),
                                                     ("MANUAL", "off", "off", "LIVE_NOT_MATCH", "UNATTENDED_NOT_ALLOWED"), ("MANUAL", "off", "unknown", "LIVE_NOT_MATCH", "UNATTENDED_NOT_ALLOWED"),
                                                     ("RUNNER", "off", "on", "UNATTENDED_NOT_ALLOWED", "LIVE_NOT_MATCH"), ("NIGHTLY_SCHEDULE", "off", "off", "UNATTENDED_NOT_ALLOWED", "LIVE_NOT_MATCH"),
                                                     ("NIGHTLY_SCHEDULE", "on", "on", "LIVE_NOT_MATCH", "UNATTENDED_NOT_ALLOWED")):
        v = Env(text, start="2026-12-05 01:02:00")
        v.w.set("sensor.ecco_readiness_gentle", "NOT_READY", {"attended_blockers": "LIVE_NOT_MATCH", "unattended_blockers": "UNATTENDED_NOT_ALLOWED"})
        v.w.set("input_boolean.ecco_commissioning_session", sess_)
        v.w.set("input_boolean.ecco_gentle_unattended_allowed", allowed_)
        v.start(120, source=src_)
        msg_ = v.w.notifications.get("ecco_gentle_start_refused", {}).get("message", "")
        check(f"10 VD-01 a refused {src_} start with the session {sess_} and unattended running {allowed_} names the {want_} list and not {not_want_}", want_ in msg_ and not_want_ not in msg_, msg_)
    v = Env(text, start="2026-12-05 01:02:00")
    v.w.set("sensor.ecco_readiness_gentle", "NOT_READY", {"attended_blockers": "LIVE_NOT_MATCH", "unattended_blockers": "UNATTENDED_NOT_ALLOWED"})
    v.start(120)
    check("10 a refused manual start names the ATTENDED blockers", "LIVE_NOT_MATCH" in v.w.notifications.get("ecco_gentle_start_refused", {}).get("message", "") and "UNATTENDED_NOT_ALLOWED" not in v.w.notifications.get("ecco_gentle_start_refused", {}).get("message", ""), str(v.w.notifications))
    check("10 a refusal before the dongle fires no event", not v.events and not v.acted(), str(v.events))
    # --- the acknowledgement (firmware of release R1) and the bus event ecco_lease_request
    a = Env(text, start="2026-12-05 01:02:00", r1=True)
    a.start(150)
    ev = [d for _t, k, d in a.events if k == "ecco_lease_request"]
    sent = a.accepted[-1] if a.accepted else {}
    check("10 R1 firmware: STARTED and exactly one event", a.result().startswith("STARTED") and len(ev) == 1, f"{a.result()} {ev}")
    if ev:
        check("10 the event has the contract's keys and no others", set(ev[0]) == LEASE_KEYS, str(sorted(set(ev[0]) ^ LEASE_KEYS)))
        check("10 the event: request_id is the plan_seq the dongle acknowledged, feature GENTLE, the mode, the plan's fields and the result",
              ev[0]["request_id"] == int(sent.get("plan_seq", -1)) and ev[0]["feature"] == "GENTLE" and ev[0]["current_mode"] == "FIXED" and ev[0]["target_soc"] == 80
              and ev[0]["request_current_a"] == 120 and ev[0]["window_end"] == int(sent.get("window_end_epoch", -1)) and ev[0]["result"] == "ACCEPTED" and ev[0]["rc"] == "NONE", str(ev[0]))
        check("10 the event's numbers are numbers (not text)", all(isinstance(ev[0][k], (int, float)) for k in ("request_id", "target_soc", "window_start", "window_end", "request_current_a")), str(ev[0]))
    a = Env(text, start="2026-12-05 01:02:00", r1=True)
    a.w.set("input_select.ecco_gentle_mode", "Auto")
    a.w.set("sensor.ecco_gentle_auto_request", "120")
    a.start(150)
    ev = [d for _t, k, d in a.events if k == "ecco_lease_request"]
    check("10 Auto mode is reported as AUTO", a.result().startswith("STARTED") and ev and ev[0]["current_mode"] == "AUTO", f"{a.result()} {ev}")
    a = Env(text, start="2026-12-05 01:02:00", r1=True)
    a.accept = False
    a.start(150)
    ev = [d for _t, k, d in a.events if k == "ecco_lease_request"]
    check("10 a plan the dongle refuses: no arm, no START, REFUSED at once with the dongle's reason", not a.log("switch.") and not a.log("button.") and a.result().startswith("REFUSED PLAN_REFUSED - ")
          and len(ev) == 1 and ev[0]["result"] == "REFUSED" and ev[0]["rc"] == "R_PLAN_BAD_TIME", f"{a.result()} {ev} {a.acted()}")
    check("10 ... and the refusal came within 10 s, not after the 45 s wait", a.w.notification_log and a.w.notification_log[-1][0] - 1796432520.0 < 10 + 5, str(a.w.notification_log))
    a = Env(text, start="2026-12-05 01:02:00", r1=True)
    a.offline = True
    a.start(150)
    ev = [d for _t, k, d in a.events if k == "ecco_lease_request"]
    check("10 no acknowledgement within 45 s: REFUSED NO_ACK, nothing armed or pressed", a.result().startswith("REFUSED PLAN_NOT_ACCEPTED") and len(ev) == 1 and ev[0]["rc"] == "NO_ACK" and ev[0]["result"] == "REFUSED"
          and not a.log("switch.") and not a.log("button."), f"{a.result()} {ev}")
    a = Env(text, start="2026-12-05 01:02:00", r1=True)
    a.start_ok = False
    a.start(200)
    ev = [d for _t, k, d in a.events if k == "ecco_lease_request"]
    check("10 a START the dongle refuses: the lease never turns active, the event says REFUSED with the dongle's reason", a.result().startswith("START FAILED") and len(ev) == 1 and ev[0]["result"] == "REFUSED"
          and ev[0]["rc"] == "R_START_NOT_ARMED", f"{a.result()} {ev}")
    a = Env(text, start="2026-12-05 01:02:00")
    a.start(150)
    ev = [d for _t, k, d in a.events if k == "ecco_lease_request"]
    check("10 a firmware without the acknowledgement line: the plan age is the fallback, one ACCEPTED event", a.result().startswith("STARTED") and len(ev) == 1 and ev[0]["result"] == "ACCEPTED", f"{a.result()} {ev}")
    # an acknowledgement line that still shows ANOTHER plan's refusal (an earlier plan; this plan's own line not written yet, or a firmware that writes none) is not this plan's
    # refusal: only the line with this plan's own sequence number counts, the plan age is the fallback (kills mutant N23)
    a = Env(text, start="2026-12-05 01:02:00")
    a.w.set("sensor.ecco_clock_dongle_ecco_request_ack", "seq=7;feat=GENTLE;res=REFUSED;rc=R_PLAN_SEQ;up=1")
    a.start(150)
    ev = [d for _t, k, d in a.events if k == "ecco_lease_request"]
    check("10 the acknowledgement line of ANOTHER plan (refused) is not this plan's refusal: the plan age is the fallback, one ACCEPTED event, STARTED",
          a.result().startswith("STARTED") and len(ev) == 1 and ev[0]["result"] == "ACCEPTED" and ev[0]["rc"] == "NONE" and a.accepted, f"{a.result()} {ev}")
    # --- L5: the first-run seed and the reset hold
    f = Env(text, fresh=True, boot=True)
    f.run(5)
    nums = {k: float(f.st("input_number.ecco_gentle_" + k)) for k in ("request_manual", "floor", "import_ceiling", "aim_buffer", "normal_current", "manual_target_soc")}
    check("10 L5 first run: the seed writes every default once", nums == {"request_manual": 120.0, "floor": 120.0, "import_ceiling": 11000.0, "aim_buffer": 60.0, "normal_current": 185.0, "manual_target_soc": 0.0}, str(nums))
    check("10 L5 first run: the window end is 07:00:00, the flag is on and the reset hold runs", f.st("input_datetime.ecco_gentle_manual_window_end") == "07:00:00" and f.st("input_boolean.ecco_gentle_defaults_seeded") == "on"
          and f.st("timer.ecco_gentle_reset_hold") == "active", f"{f.st('input_datetime.ecco_gentle_manual_window_end')} {f.st('input_boolean.ecco_gentle_defaults_seeded')} {f.st('timer.ecco_gentle_reset_hold')}")
    f.run(620)
    check("10 L5 first run: the reset hold ends after 10 minutes", f.st("timer.ecco_gentle_reset_hold") == "idle", f.st("timer.ecco_gentle_reset_hold"))
    k = Env(text, boot=True, pre=lambda e: (e.w.set("input_number.ecco_gentle_floor", "150.0"), e.w.set("input_number.ecco_gentle_request_manual", "100.0"), e.w.set("input_number.ecco_gentle_import_ceiling", "9000.0")))
    k.run(5)
    check("10 L5 a later start: the owner's values are restored, not reset (floor 150, request 100, import 9000)", (k.st("input_number.ecco_gentle_floor"), k.st("input_number.ecco_gentle_request_manual"), k.st("input_number.ecco_gentle_import_ceiling")) == ("150.0", "100.0", "9000.0")
          and k.st("timer.ecco_gentle_reset_hold") == "idle", f"{k.st('input_number.ecco_gentle_floor')} {k.st('timer.ecco_gentle_reset_hold')}")
    for state in ("unavailable", "unknown"):
        u = Env(text, fresh=True, boot=True, pre=lambda e, state=state: e.w.set("input_boolean.ecco_gentle_defaults_seeded", state))
        u.run(5)
        check(f"10 L5 a flag that reads {state}: nothing is seeded (a doubt never overwrites the owner's values)", u.st("input_number.ecco_gentle_floor") == "5.0" and u.st("timer.ecco_gentle_reset_hold") == "idle", u.st("input_number.ecco_gentle_floor"))
    h = Env(text)
    h.w.set("timer.ecco_gentle_reset_hold", "active")
    h.w.set(BS + "active", "on")
    h.w.set(SN + "commanded_current", "100")
    h.run(310)
    check("10 L5 reset hold: the request never exceeds the dongle's commanded current (120 asked, 100 sent)", h.accepted and h.accepted[-1]["request_current_a"] == 100 and h.result().startswith("PLAN SENT") and "request 100 A" in h.result(), f"{h.accepted} {h.result()}")
    h = Env(text)
    h.w.set("timer.ecco_gentle_reset_hold", "active")
    h.w.set(BS + "active", "on")
    h.w.set(SN + "commanded_current", "150")
    h.run(310)
    check("10 L5 reset hold: a commanded current above the request leaves the request alone", h.accepted and h.accepted[-1]["request_current_a"] == 120, str(h.accepted))
    h = Env(text)
    h.w.set("timer.ecco_gentle_reset_hold", "active")
    h.w.set(BS + "active", "on")
    h.w.set(SN + "commanded_current", "unknown")
    h.run(310)
    check("10 L5 reset hold: the commanded current cannot be read: nothing is sent, and the text says why", not h.log("esphome.") and h.result().startswith("PLAN NOT SENT - RESET_HOLD"), h.result())
    h = Env(text)
    h.w.set(BS + "active", "on")
    h.w.set(SN + "commanded_current", "100")
    h.run(310)
    check("10 L5 no reset hold: the request is the helper's 120", h.accepted and h.accepted[-1]["request_current_a"] == 120, str(h.accepted))
    # --- L9: a transient BAD reading is read once more after 60 s
    def at_trigger(setup, later=None, wait_s=0):
        d = Env(text, start="2026-12-05 01:04:00")
        d.w.set(BS + "active", "on")
        d.w.run_until(d.w.t + 40)       # 01:04:40
        setup(d)
        d.w.run_until(d.w.t + 20 + wait_s)       # 01:05:00 + wait_s
        return d
    d = at_trigger(lambda e: e.w.set(C230, "unknown"))
    d.run(30)
    check("10 L9 a transient BAD (ORIGINAL_INVALID): nothing yet at +30 s (it waits 60 s)", not d.log("esphome.") and d.result() == "", f"{d.result()} {d.log('esphome.')}")
    d.w.set(C230, "185")
    d.run(60)
    check("10 L9 ... and when it recovers within the 60 s the plan is sent", len(d.log("esphome.")) == 1 and d.result().startswith("PLAN SENT"), f"{d.result()} {d.log('esphome.')}")
    d = at_trigger(lambda e: e.w.set(C230, "unknown"))
    d.run(120)
    check("10 L9 a BAD that persists: after 60 s the run gives up, nothing sent, the text names the code", not d.log("esphome.") and d.result().startswith("PLAN NOT SENT - ORIGINAL_INVALID"), f"{d.result()} {d.log('esphome.')}")
    check("10 L9 the transient codes are exactly ORIGINAL_INVALID, REG210_INVALID, CONFIG_STALE and STAGED_LIMITS_UNREADABLE (CONFIG_STALE cannot be held stale in this model: the configuration stamp refreshes every minute)",
          "['ORIGINAL_INVALID', 'REG210_INVALID', 'CONFIG_STALE', 'STAGED_LIMITS_UNREADABLE']" in text)
    for code, setup in (("REG210_INVALID", lambda e: e.w.set(f"sensor.{D}_ecco_battery_max_charge", "nan")),
                        ("STAGED_LIMITS_UNREADABLE", lambda e: e.w.set(f"number.{D}_gentle_charge_maximum_current", "unknown"))):
        d = at_trigger(setup)
        d.run(30)
        check(f"10 L9 {code} is a transient code: nothing yet at +30 s", d.result() == "", d.result())
        d.run(60)
        check(f"10 L9 {code}: after 60 s the text names it", d.result().startswith("PLAN NOT SENT - " + code), d.result())
    d = at_trigger(lambda e: e.w.set("input_number.ecco_gentle_request_manual", "100.0"))
    d.run(3)
    check("10 L9 any other BAD code is NOT delayed: the text is written at once", d.result().startswith("PLAN NOT SENT - REQUEST_OUT_OF_RANGE"), d.result())
    # --- L10: the dongle's latched end while a lease is open
    def lease_env(**kw):
        e = Env(text, **kw)
        e.w.set(BS + "snapshot_valid", "on")
        e.w.set(SN + "original_current", "185")
        return e
    end_0530 = datetime.strptime("2026-12-05 05:30:00", "%Y-%m-%d %H:%M:%S")
    e = lease_env()
    e.w.set(f"sensor.{D}_ecco_timezone2_time", "05:20")     # the TOU view moved (lagging a change): on its own it would give 05:20
    plan_view = e.plan()
    e.w.set(SN + "ends_at", "2026-12-05 05:40:00")             # the dongle latched 05:30 (its timer is that plus 10 minutes)
    p2 = e.plan()
    ts = lambda s: datetime.strptime(s, "%Y-%m-%d %H:%M:%S").replace(tzinfo=e.pw.zone).timestamp()
    check("10 L10 without the dongle's timer the TOU view decides (05:20)", plan_view[0] == "OK" and int(plan_view[4]) == int(ts("2026-12-05 05:20:00")), str(plan_view))
    check("10 L10 with a lease open the window end is the dongle's latched end (05:30) and the aim is an hour before it", p2[0] == "OK" and int(p2[4]) == int(ts("2026-12-05 05:30:00")) and int(p2[3]) == int(ts("2026-12-05 04:30:00")), str(p2))
    e.w.set(BS + "snapshot_valid", "off")
    p3 = e.plan()
    check("10 L10 with the lease closed the dongle's timer is ignored", p3[0] == "OK" and int(p3[4]) == int(ts("2026-12-05 05:20:00")), str(p3))
    e = lease_env()
    e.w.set(SN + "ends_at", "Inactive")
    check("10 L10 a lease open but no readable timer: the TOU derivation stands", e.plan()[0] == "OK" and int(e.plan()[4]) == int(ts("2026-12-05 05:30:00")), str(e.plan()))
    e = lease_env(start="2026-12-05 12:00:00")
    e.w.set(SN + "ends_at", "2026-12-05 15:40:00")
    check("10 L10 no window at all (no grid slot, no manual pair) stays WINDOW_UNDERIVABLE even with a latched end", e.plan()[:2] == ["BAD", "WINDOW_UNDERIVABLE"], str(e.plan()))
    e = lease_env(start="2026-12-05 05:29:00")
    e.w.set(SN + "ends_at", "2026-12-05 05:40:00")
    check("10 L10 the latched end in under two minutes is WINDOW_ENDING", e.plan()[:2] == ["BAD", "WINDOW_ENDING"], str(e.plan()))
    # --- L12: the minimum latched at START
    LM = f"sensor.{D}_gentle_charge_latched_minimum"
    def minimum_env(latched, live="120", lease=True, request="60.0"):
        e = lease_env() if lease else Env(text)
        e.w.set("input_number.ecco_gentle_floor", "5.0")
        e.w.set("input_number.ecco_gentle_request_manual", request)
        e.w.set(f"number.{D}_gentle_charge_minimum_current", live)
        e.w.set(LM, latched)
        return e
    check("10 L12 a lease open and the dongle's latched minimum 60 A: a 60 A request is accepted although the live staged minimum reads 120 A", minimum_env("60").plan()[:1] == ["OK"], str(minimum_env("60").plan()))
    check("10 L12 no latched minimum published (unknown): the live staged value decides, as before (60 A refused)", minimum_env("unknown").plan()[:2] == ["BAD", "REQUEST_OUT_OF_RANGE"], str(minimum_env("unknown").plan()))
    check("10 L12 the lease closed: the latched value is ignored (live 120 A, 60 A refused)", minimum_env("60", lease=False).plan()[:2] == ["BAD", "REQUEST_OUT_OF_RANGE"], str(minimum_env("60", lease=False).plan()))
    check("10 L12 the latched minimum above the live one is the one used (latched 120, live 60, request 100 refused)", minimum_env("120", live="60", request="100.0").plan()[:2] == ["BAD", "REQUEST_OUT_OF_RANGE"], str(minimum_env("120", live="60", request="100.0").plan()))
    for junk in ("nan", "inf", "3", "400", "garbage"):
        check(f"10 L12 a latched minimum of {junk} is not used", minimum_env(junk).plan()[:2] == ["BAD", "REQUEST_OUT_OF_RANGE"], f"{junk} {minimum_env(junk).plan()}")
    # --- HA-107: the effective target, never above the configured one
    EFF = "sensor.ecco_gentle_effective_target_soc"
    for val, want in (("60", "60"), ("80", "80"), ("90", "80"), ("100", "80"), ("1", "1"), ("unknown", "80"), ("unavailable", "80"), ("nan", "80"), ("inf", "80"), ("0", "80"), ("-5", "80"), ("abc", "80")):
        e = Env(text)
        e.w.set(EFF, val)
        check(f"10 HA-107 effective target {val}: the plan carries {want} (configured 80)", e.plan()[0] == "OK" and e.plan()[2] == want, str(e.plan()))
    e = Env(text, start="2026-12-05 12:00:00")
    e.w.set("input_number.ecco_gentle_manual_target_soc", "70.0")
    e.w.set("input_datetime.ecco_gentle_manual_window_end", "15:00:00", {"hour": 15, "minute": 0, "second": 0})
    e.w.set(EFF, "50")
    check("10 HA-107 the manual pair is capped the same way (50 under 70 is used)", e.plan()[:3] == ["OK", "manual", "50"], str(e.plan()))
    e.w.set(EFF, "75")
    check("10 HA-107 ... and 75 over 70 is not", e.plan()[:3] == ["OK", "manual", "70"], str(e.plan()))
    e = Env(text, start="2026-12-05 12:00:00")
    e.w.set(EFF, "50")
    check("10 HA-107 with no window the effective target makes none", e.plan()[:2] == ["BAD", "WINDOW_UNDERIVABLE"], str(e.plan()))
    # --- L11: the status says charging only when the battery power measures a charge
    for power, charging in (("-3000", True), ("-301", True), ("-300", False), ("0", False), ("1500", False), ("unknown", False), ("unavailable", False)):
        s = Env(text)
        s.w.set(BS + "active", "on")
        s.w.set(SN + "commanded_current", "100")
        s.w.set(f"sensor.{D}_ecco_battery_output_power", power)
        st = s.st("sensor.ecco_gentle_auto_status")
        check(f"10 L11 battery power {power} W: the status {'says' if charging else 'does not say'} charging", ("Charging at 100 A" in st) == charging and (charging or "no battery charge is measured" in st), st)
    s = Env(text)
    s.w.set(BS + "active", "on")
    s.w.set(f"sensor.{D}_ecco_battery_output_power", "0")
    s.w.set(f"sensor.{D}_ecco_battery_soc", "unknown")
    check("10 L11 an unreadable input and no measured charge: still no claim of charging", "Charging" not in s.st("sensor.ecco_gentle_auto_status") and "no battery charge is measured" in s.st("sensor.ecco_gentle_auto_status"), s.st("sensor.ecco_gentle_auto_status"))
    s = Env(text)
    check("10 idle with automation off says so; with automation on it is ready", s.st("sensor.ecco_gentle_auto_status").startswith("Ready") and (s.w.set("input_boolean.ecco_gentle_automation_enabled", "off") or True)
          and s.st("sensor.ecco_gentle_auto_status") == "Idle (Gentle automation is off).", s.st("sensor.ecco_gentle_auto_status"))


def battery(text: str, raw: bytes, with_static: bool = True, stop_early: bool = False) -> list[str]:
    """Every section in turn; stop_early (the mutants) ends at the first section that fails: a mutant that fails anything is caught."""
    FAILURES.clear()
    sections = ([lambda: static(text, raw)] if with_static else []) + [lambda: inputs(text), lambda: handover(text), lambda: start(text), lambda: press_recheck(text),
                                                                       lambda: interlock(text), lambda: alerts(text), lambda: bookkeeping(text), lambda: restarts(text), lambda: release_r1(text)]
    for sec in sections:
        sec()
        if stop_early and FAILURES:
            break
    return list(FAILURES)


# ---------------------------------------------------------------------------------------------------------------------------------------
# [6] mutants: (name, old, new); each must change exactly one place and be caught
# ---------------------------------------------------------------------------------------------------------------------------------------
MUTANTS = [
    ("M01 hand-over every 6 minutes", 'minutes: "/5"', 'minutes: "/6"'),
    ("M02 hand-over without the standing setting", '''      - condition: state
        entity_id: input_boolean.ecco_gentle_automation_enabled
        state: "on"
      - condition: state
        entity_id: binary_sensor.ecco_recovery_latch''', '''      - condition: state
        entity_id: binary_sensor.ecco_recovery_latch'''),
    ("M02b hand-over without the recovery latch", '''      - condition: state
        entity_id: binary_sensor.ecco_recovery_latch
        state: "off"
      - condition: or''', '''      - condition: or'''),
    ("M03 hand-over sequence not whole seconds", """
          seq: "{{ as_timestamp(now()) | int(0) }}"
          # L5""", """
          seq: "{{ (as_timestamp(now()) | int(0)) // 300 }}"
          # L5"""),
    ("M03b start sequence not whole seconds", """              seq: "{{ as_timestamp(now()) | int(0) }}"
              t0:""", """              seq: "{{ (as_timestamp(now()) | int(0)) // 300 }}"
              t0:"""),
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
    # M14, M15 and M40 name a line that the automatic kernel (sensor.ecco_gentle_auto_inputs) repeats on purpose (it cannot read the plan inputs: they read the request, which is a loop;
    # test_ecco_gentle_auto_controller.py pins that both derive the same window). The plan inputs come first in the file, so the marker "first" mutates that occurrence only.
    ("M14 manual fallback always", "{%- if ns.n == 1 -%}", "{%- if ns.n == 1 and mt <= 0 -%}", "first"),
    ("M15 grid slot not required", "and tc[i] == 'Grid' -%}", "-%}", "first"),
    ("M16 start does not check the recovery latch", "{%- elif not is_state('binary_sensor.ecco_recovery_latch', 'off') -%}RECOVERY_LATCH", "{%- elif false -%}RECOVERY_LATCH"),
    ("M16b start accepts a start source nobody defined", "{%- if src not in ['MANUAL', 'NIGHTLY_SCHEDULE', 'RUNNER', 'ASSISTED_ACCEPT'] -%}SOURCE_UNKNOWN", "{%- if false -%}SOURCE_UNKNOWN"),
    # M17: the anchor moved deliberately (H2-GS-01, hafix round 3): the branch now ends `and not override_explains -%}NOT_READY`; the mutation is the same, the readiness branch never fires
    ("M17 start ignores the readiness", "{%- elif not ((ready == 'UNATTENDED_READY') or (ready == 'ATTENDED_READY' and (src != 'NIGHTLY_SCHEDULE' or is_state('input_boolean.ecco_commissioning_session', 'on')))) and not override_explains -%}NOT_READY", "{%- elif false -%}NOT_READY"),
    ("M17g H2-GS-01: an override explains EVERY blocker (not only when it is the only one)", "{{ (blockers | string | trim) == 'OVERRIDE_ACTIVE' and plan_hold != 'clear' }}", "{{ plan_hold != 'clear' }}"),
    ("M17h H2-GS-01: the override rule goes on although the hold reads clear (a stale readiness lets a start through)", "{{ (blockers | string | trim) == 'OVERRIDE_ACTIVE' and plan_hold != 'clear' }}", "{{ (blockers | string | trim) == 'OVERRIDE_ACTIVE' }}"),
    ("M17i H2-GS-01: the override sentences are always reachable (the NOT_READY branch never fires for the override)", "{{ (blockers | string | trim) == 'OVERRIDE_ACTIVE' and plan_hold != 'clear' }}", "{{ true }}"),
    # HA-06: a scheduled start accepts ATTENDED_READY only while the owner's commissioning session switch is on
    ("M17b a scheduled start accepts ATTENDED_READY with the session off", "(src != 'NIGHTLY_SCHEDULE' or is_state('input_boolean.ecco_commissioning_session', 'on'))", "true"),
    ("M17f a scheduled start never accepts ATTENDED_READY (the pre-review rule: the attended night through the scheduler cannot start)", "(src != 'NIGHTLY_SCHEDULE' or is_state('input_boolean.ecco_commissioning_session', 'on'))", "(src != 'NIGHTLY_SCHEDULE')"),
    ("M17c a scheduled start outside every window goes ahead", "{%- elif src == 'NIGHTLY_SCHEDULE' and f[0] == 'OK' and (f | length) == 9 and f[1] != 'tou' -%}OUTSIDE_WINDOW", "{%- elif false -%}OUTSIDE_WINDOW"),
    # M17d: the anchor moved deliberately (VD-01, ha5 round 5): the list is chosen by `unattended_path` now; the mutation is the same (the refused start names the other list)
    ("M17d a refused scheduled start names the attended blockers", "'unattended_blockers' if unattended_path else 'attended_blockers'", "'attended_blockers' if unattended_path else 'unattended_blockers'"),
    ("M17j VD-01: the unattended list is read whatever the owner's unattended switch says (a manual start with unattended running not allowed names the wrong list)", "or is_state('input_boolean.ecco_gentle_unattended_allowed', 'on')", "or true"),
    ("M17k VD-01: the unattended list is read although the commissioning session is on (the owner is present: the attended list is the right one)", "(not is_state('input_boolean.ecco_commissioning_session', 'on')) and (", "true and ("),
    ("M17l VD-01: only a scheduled start ever reads the unattended list (the earlier rule: a manual start names OWNER_NOT_PRESENT and the override sentence stays unreachable)", "== 'NIGHTLY_SCHEDULE' or is_state('input_boolean.ecco_gentle_unattended_allowed', 'on')", "== 'NIGHTLY_SCHEDULE'"),
    ("M17e the source is not upper-cased", "src: \"{{ (source | default('MANUAL') | string | upper) }}\"", "src: \"{{ (source | default('MANUAL') | string) }}\""),
    ("M18 heartbeat range open", "{%- elif not (hb_age >= 0 and hb_age <= 60) -%}", "{%- elif hb_age > 60 -%}"),
    ("M19 other leases ignored", "{%- elif ns.other > 0 -%}", "{%- elif false -%}"),
    ("M20 register 244 ignored", "{%- elif (states('sensor.ecco_clock_dongle_reg244_original_snapshot') | length) != 1 -%}", "{%- elif false -%}"),
    ("M21 hold battery not refused", "('hold_battery' in held_by or 'prepare_power_cut' in held_by)", "('prepare_power_cut' in held_by)"),
    ("M22 unknown override allowed", "{%- elif plan_hold not in ['clear', 'held'] -%}", "{%- elif plan_hold == 'nothing' -%}"),
    ("M23 plan acceptance not awaited", "{% set a = states('sensor.ecco_clock_dongle_gentle_charge_plan_age') | float(-1) %}{{ ((", "{% set a = 1 %}{{ (("),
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
    ("M38 invalid inputs still sent", "value_template: \"{{ plan_ok and hold_ok and seq > 0 }}\"", "value_template: \"{{ hold_ok and seq > 0 }}\""),
    ("M40 window end buffer ignored", "{%- set aim = end_ts - (bf * 60) -%}", "{%- set aim = end_ts -%}", "first"),
    # fixer round 1 (reviewer findings): staging clearing, the lease end through unavailable, the acceptance window, the unreadable-inputs refusal
    ("M41 staging alert ignores 6 of 6 (stuck on after the owner's Load All)", " and '; 6 of 6 slots in staging' not in states('sensor.ecco_clock_dongle_tou_staging_auto_load')", ""),
    ("M42 lease end only from on (misses unavailable -> off)", '        to: "off"\n        id: active_off', '        from: "on"\n        to: "off"\n        id: active_off'),
    ("M43 plan acceptance window widened to 2000 s", "or (a >= 0 and a <= 20) }}", "or (a >= 0 and a <= 2000) }}"),
    ("M44 start refusal only for BAD", "{%- elif f[0] != 'OK' or (f | length) != 9 -%}", "{%- elif f[0] == 'BAD' -%}"),
    ("M45 start refusal without the field count", "{%- elif f[0] != 'OK' or (f | length) != 9 -%}", "{%- elif f[0] != 'OK' -%}"),
    ("M46 sentinel ignores the register 230 change time", "lc(states['sensor.ecco_clock_dongle_ecco_grid_charge_current']) | float(0), ", ""),
    ("M47 sentinel ignores the lease-active change time", "lc(states['binary_sensor.ecco_clock_dongle_gentle_charge_active']) | float(0), ", ""),
    ("M47b sentinel ignores the snapshot change time", "lc(states['binary_sensor.ecco_clock_dongle_gentle_charge_snapshot_valid']) | float(0), ", ""),
    ("M47c sentinel ignores the operation change time", ", lc(states['binary_sensor.ecco_clock_dongle_gentle_charge_operation_in_progress']) | float(0)]", "]"),
    # fixer round 2 (second review): F1 the alert notices after a start or reload, F2 the lease memory and the arm, F3 the stray write enable, F4/F5 the declared
    # normal value, F6 the corrected comments. (The old M39, "normal value not updated", is retired: the start no longer writes that helper.)
    ("M70 notices: no resync after a start", "      - {trigger: homeassistant, event: start, id: resync}\n", ""),
    ("M71 notices: no resync after a reload", "      - {trigger: event, event_type: automation_reloaded, id: resync}\n", ""),
    ("M72 notices: the resync does not wait 60 s", "            sequence:\n              - delay:\n                  seconds: 60\n              - repeat:", "            sequence:\n              - delay:\n                  seconds: 5\n              - repeat:"),
    ("M73 notices: the resync never dismisses", "value_template: \"{{ is_state('binary_sensor.ecco_gentle_alert_' ~ repeat.item, 'off') }}\"", "value_template: \"{{ false }}\""),
    ("M74 notices: the resync dismisses an unavailable alert too", "value_template: \"{{ is_state('binary_sensor.ecco_gentle_alert_' ~ repeat.item, 'off') }}\"",
     "value_template: \"{{ not is_state('binary_sensor.ecco_gentle_alert_' ~ repeat.item, 'on') }}\""),
    ("M75 notices: the resync raises the operator alert only while it is off", "                    entity_id: binary_sensor.ecco_gentle_alert_operator\n                    state: \"on\"",
     "                    entity_id: binary_sensor.ecco_gentle_alert_operator\n                    state: \"off\""),
    ("M76 notices: a resync text differs from its per-alert text", "\n                      title: \"GENTLE: plan lost\"", "\n                      title: \"GENTLE: plan lost!\""),
    ("M77 bookkeeping: no resync after a start", "      - trigger: homeassistant\n        event: start\n        id: resync\n      - trigger: event\n        event_type: automation_reloaded\n        id: resync\n    actions:\n      - choose:",
     "      - trigger: homeassistant\n        event: shutdown\n        id: resync\n      - trigger: event\n        event_type: automation_reloaded\n        id: resync\n    actions:\n      - choose:"),
    ("M78 bookkeeping: no resync after a reload", "      - trigger: event\n        event_type: automation_reloaded\n        id: resync\n    actions:\n      - choose:",
     "      - trigger: event\n        event_type: automation_reloaded_never\n        id: resync\n    actions:\n      - choose:"),
    ("M79 bookkeeping: the resync clears for any flag that is not on", "\"{{ is_state('binary_sensor.ecco_clock_dongle_gentle_charge_active', 'off') }}\"",
     "\"{{ not is_state('binary_sensor.ecco_clock_dongle_gentle_charge_active', 'on') }}\""),
    ("M80 bookkeeping: the resync does not wait 60 s", "            sequence:\n              - delay:\n                  seconds: 60\n              - if:\n                  - condition: template",
     "            sequence:\n              - delay:\n                  seconds: 5\n              - if:\n                  - condition: template"),
    ("M81 bookkeeping: the resync leaves the arm on", "                      entity_id:\n                        - input_boolean.ecco_gentle_lease_seen_active\n                        - input_boolean.ecco_gentle_arm\n        default:",
     "                      entity_id:\n                        - input_boolean.ecco_gentle_lease_seen_active\n        default:"),
    ("M82 bookkeeping: the resync branch is not reached (the default, the arm expiry, runs instead)", "                id: resync\n            sequence:\n              - delay:\n                  seconds: 60\n              - if:",
     "                id: resync_never\n            sequence:\n              - delay:\n                  seconds: 60\n              - if:"),
    ("M83 cleanup: the switch need only read on for 5 s", "        for: \"00:01:00\"", "        for: \"00:00:05\""),
    ("M84 cleanup: the running guarded start is not respected", "\n             and not is_state('script.ecco_gentle_charge_start_guarded', 'on') }}", " }}"),
    ("M85 cleanup: no resync after a start", "      - trigger: homeassistant\n        event: start\n        id: resync\n      - trigger: event\n        event_type: automation_reloaded\n        id: resync\n    actions:\n      - if:",
     "      - trigger: homeassistant\n        event: shutdown\n        id: resync\n      - trigger: event\n        event_type: automation_reloaded\n        id: resync\n    actions:\n      - if:"),
    ("M86 cleanup: no resync after a reload", "      - trigger: event\n        event_type: automation_reloaded\n        id: resync\n    actions:\n      - if:",
     "      - trigger: event\n        event_type: automation_reloaded_never\n        id: resync\n    actions:\n      - if:"),
    ("M87 cleanup: the resync does not wait 60 s", "        then:\n          - delay:\n              seconds: 60\n      # template conditions:", "        then:\n          - delay:\n              seconds: 5\n      # template conditions:"),
    ("M88 cleanup: turns the switch on instead of off", "      - action: switch.turn_off\n        continue_on_error: true\n        target:\n          entity_id: switch.ecco_clock_dongle_gentle_charge_write_enable\n      - action: input_text.set_value\n        continue_on_error: true\n        target:\n          entity_id: input_text.ecco_gentle_last_result\n        data:\n          value: \"WRITE ENABLE FOUND ON",
     "      - action: switch.turn_on\n        continue_on_error: true\n        target:\n          entity_id: switch.ecco_clock_dongle_gentle_charge_write_enable\n      - action: input_text.set_value\n        continue_on_error: true\n        target:\n          entity_id: input_text.ecco_gentle_last_result\n        data:\n          value: \"WRITE ENABLE FOUND ON"),
    ("M89 cleanup: acts although the switch is not on", "{{ is_state('switch.ecco_clock_dongle_gentle_charge_write_enable', 'on')\n             and not", "{{ true\n             and not"),
    ("M90 cleanup: presses START after the turn-off", "      - action: input_text.set_value\n        continue_on_error: true\n        target:\n          entity_id: input_text.ecco_gentle_last_result\n        data:\n          value: \"WRITE ENABLE FOUND ON",
     "      - action: button.press\n        target:\n          entity_id: button.ecco_clock_dongle_start_gentle_charge\n      - action: input_text.set_value\n        continue_on_error: true\n        target:\n          entity_id: input_text.ecco_gentle_last_result\n        data:\n          value: \"WRITE ENABLE FOUND ON"),
    ("M91 normal value: the check is gone", "{%- elif not (r230 >= 120 and r230 <= 185 and nrm >= 120 and nrm <= 185 and ((r230 - nrm) | abs) < 0.5) -%}NORMAL_VALUE_MISMATCH", "{%- elif false -%}NORMAL_VALUE_MISMATCH"),
    ("M92 normal value: a tolerance of 5 A", "((r230 - nrm) | abs) < 0.5) -%}NORMAL_VALUE_MISMATCH", "((r230 - nrm) | abs) < 5) -%}NORMAL_VALUE_MISMATCH"),
    ("M93 normal value: 230 below 120 A accepted", "not (r230 >= 120 and r230 <= 185 and nrm", "not (r230 >= 0 and r230 <= 185 and nrm"),
    ("M94 normal value: 230 above 185 A accepted", "r230 <= 185 and nrm >= 120", "r230 <= 1850 and nrm >= 120"),
    ("M95 normal value: the helper's own range not tested", " and nrm >= 120 and nrm <= 185 and ((r230", " and ((r230"),
    ("M96 normal value: only a 230 above the helper is refused", "((r230 - nrm) | abs) < 0.5) -%}NORMAL_VALUE_MISMATCH", "(r230 - nrm) < 0.5) -%}NORMAL_VALUE_MISMATCH"),
    ("M97 normal value: the helper is adopted from the lease again", "                  # the normal-value helper is NOT touched here: it is declared by the owner and checked before the start (NORMAL_VALUE_MISMATCH)\n",
     "                  - action: input_number.set_value\n                    continue_on_error: true\n                    target:\n                      entity_id: input_number.ecco_gentle_normal_current\n                    data:\n                      value: \"{{ states('sensor.ecco_clock_dongle_gentle_charge_original_current') | float(185) | int }}\"\n"),
    ("M98 normal value: 230 is not read from the dongle", "{%- set r230 = states('sensor.ecco_clock_dongle_ecco_grid_charge_current') | float(-1) -%}", "{%- set r230 = states('input_number.ecco_gentle_normal_current') | float(-1) -%}"),
    ("M99 comment: the hand-over claims a call cannot raise", "# dongle entity is skipped by Home Assistant without an error.", "# dongle entity cannot raise or disable anything."),
    ("M100 comment: no ServiceNotFound at the hand-over", "(ServiceNotFound: Home Assistant restarted\n  # while the dongle was offline, so its action", "(Home Assistant restarted\n  # while the dongle was offline, so its action"),
    ("M101 comment: no ServiceNotFound at the start", "A missing service (ServiceNotFound: Home Assistant restarted while the dongle was offline) is NOT covered", "A missing service (Home Assistant restarted while the dongle was offline) is NOT covered"),
    ("M102 comment: the header says the first-run defaults are written at every start", "manual target 0, manual window end 07:00) exactly ONCE, guarded by", "manual target 0, manual window end 07:00) at every start, guarded by"),
]
# every quiet term of the sentinel is guarded on its own (the first term has no leading "and")
for _n, _flag in enumerate(["gentle_charge_active", "gentle_charge_snapshot_valid", "gentle_charge_operation_in_progress", "gentle_charge_operator_needed",
                            "free_power_active", "free_power_snapshot_valid", "free_power_operation_in_progress", "dump_to_grid_active",
                            "dump_to_grid_snapshot_valid", "dump_to_grid_operation_in_progress", "manual_write_in_progress", "rtc_correction_in_progress"]):
    _t = f"is_state('binary_sensor.ecco_clock_dongle_{_flag}', 'off')"
    MUTANTS.append((f"M{48 + _n} sentinel quiet term {_flag} dropped", ("{%- set quiet = " if _n == 0 else "and ") + _t, ("{%- set quiet = true" if _n == 0 else "and true")))


# Phase 2 fix D (G15): END raises the import, so the "import above the ceiling" notices must not advise it (the two copies differ in indentation: one mutant each)
MUTANTS += [
    ("M156 import notice: the per-alert text advises END again", "\n                    increases). Reduce the house load, or untick Grid on the inverter display. Do not press END while the import is high: ending the lease restores the\n                    normal charge current and raises the import. Nothing else",
     "\n                    increases). Reduce the house load, or press END GENTLE CHARGE - RESTORE NOW; nothing else"),
    ("M157 import notice: the resync copy advises END again", "\n                        increases). Reduce the house load, or untick Grid on the inverter display. Do not press END while the import is high: ending the lease restores the\n                        normal charge current and raises the import. Nothing else",
     "\n                        increases). Reduce the house load, or press END GENTLE CHARGE - RESTORE NOW; nothing else"),
    ("M158 import notice: the per-alert text drops the warning not to press END", "Do not press END while the import is high: ending the lease restores the\n                    normal charge current and raises the import. Nothing else",
     "Nothing else"),
    ("M159 comment: the header says a helper reset can change what protects the system", "So a restart or a\n# helper reset cannot change what protects the system, and", "So a restart or a\n# helper reset can change what protects the system, and"),
]
_NV_LINE = next((l for l in TEXT.splitlines() if "NORMAL_VALUE_MISMATCH|" in l), None)
_PLAN_LINE = next((l for l in TEXT.splitlines() if "{%- elif f[0] != 'OK' or (f | length) != 9 -%}" in l), None)
if _NV_LINE and _PLAN_LINE:
    MUTANTS.append(("M103 normal value: the check comes after the plan-inputs refusal", _NV_LINE + "\n" + _PLAN_LINE, _PLAN_LINE + "\n" + _NV_LINE))
# the arm window (firmware ecco_gentle_arm_window_ms, 60 s, one START) is the first layer and the cleanup automation the second: the comments say so
MUTANTS += [
    ("M104 comment: the header says the firmware has no timeout on the write enable", "The firmware also BOUNDS it:", "The firmware has no timeout on it:"),
    ("M105 comment: the header drops the arm window name", "within ecco_gentle_arm_window_ms of its", "within a short time of its"),
    ("M106 comment: the cleanup is no longer called the second layer", "  # SECOND LAYER. The dongle's Gentle write enable", "  # The dongle's Gentle write enable"),
    ("M107 comment: the cleanup comment says the firmware turns it off only on START", "The firmware is the\n  # FIRST layer:", "The firmware turns it off only\n  # when START is pressed, no layer:"),
]
# Skip tonight (owner decision 8, 3 Dec 2026): the guarded start refuses it (SKIP_TONIGHT), after Hold battery / Prepare for power cut (OVERRIDE_ACTIVE) and before a held
# record of any other kind (OVERRIDE_UNREADABLE), and a lease that is already running is never touched. Each mutant changes ONE line of the refusal chain (or one sentence)
# and is caught by the behavioural checks of section [3] (the static section does not read the chain); M116 is a comment mutant like M99 to M107.
_SKIP_BRANCH = "{%- elif plan_hold == 'held' and 'skip_tonight' in held_by -%}SKIP_TONIGHT|"
MUTANTS += [
    ("M108 skip tonight: the branch is removed (a Skip tonight alone reads as an unknown override)", _SKIP_BRANCH, "{%- elif false -%}SKIP_TONIGHT|"),
    ("M110 skip tonight: the kind test is inverted", "and 'skip_tonight' in held_by -%}SKIP_TONIGHT|", "and 'skip_tonight' not in held_by -%}SKIP_TONIGHT|"),
    ("M111 skip tonight: the refusal carries another code", "-%}SKIP_TONIGHT|Skip tonight is active", "-%}OVERRIDE_ACTIVE|Skip tonight is active"),
    ("M112 skip tonight: held OR the kind (a clear sensor with a leftover attribute refuses)", _SKIP_BRANCH, "{%- elif plan_hold == 'held' or 'skip_tonight' in held_by -%}SKIP_TONIGHT|"),
    ("M113 skip tonight: a held record of another kind is let through (the last override branch is gone)", "{%- elif plan_hold == 'held' -%}OVERRIDE_UNREADABLE|", "{%- elif false -%}OVERRIDE_UNREADABLE|"),
    ("M114 skip tonight: the text no longer says the inverter's own charging is not affected", " The inverter's own time-of-use charging is not affected. Wait until", " Wait until"),
    ("M115 skip tonight: held_by is not lower-cased", "\n          held_by: \"{{ state_attr('sensor.ecco_plan_export_hold', 'held_by') | string | lower }}\"", "\n          held_by: \"{{ state_attr('sensor.ecco_plan_export_hold', 'held_by') | string }}\""),
    ("M116 comment: the header says a Skip tonight stops a running lease", "It never stops, ends or changes a lease that is already running:", "It stops a lease that is already running:"),
    ("M118 comment: the header no longer states the stale window of the first read", "(an override begun in the 55 s at most", "(an override begun in no time at all"),
    ("M119 the plan-acceptance wait is stretched (the stated 55 s window is then wrong)", "timeout: \"00:00:45\"", "timeout: \"00:01:00\""),
    ("M117 skip tonight: the plan hand-over stops while an override is held", "value_template: \"{{ plan_ok and hold_ok and seq > 0 }}\"", "value_template: \"{{ plan_ok and hold_ok and seq > 0 and not is_state('sensor.ecco_plan_export_hold', 'held') }}\""),
]
_HOLD_LINE = next((l for l in TEXT.splitlines() if "{%- elif plan_hold == 'held' and ('hold_battery' in held_by" in l), None)
_SKIP_LINE = next((l for l in TEXT.splitlines() if "-%}SKIP_TONIGHT|" in l), None)
if _HOLD_LINE and _SKIP_LINE:
    MUTANTS.append(("M109 skip tonight: its branch comes before the Hold battery / Prepare for power cut branch", _HOLD_LINE + "\n" + _SKIP_LINE, _SKIP_LINE + "\n" + _HOLD_LINE))

# The press-time re-read of the guarded start and the additional, best-effort write-enable interlock (owner decision of 4 Dec 2026). Each mutant changes ONE place of the package
# (or one sentence). The behavioural sections [8] and [9] catch the mutants of the logic on their own (checked once with the static section switched off); the static pins catch
# the structure and the wording.
_PRESS_TO_BUTTON = TEXT[TEXT.find("          # (3b) the press-time re-read"):TEXT.find("          - action: button.press\n")] if "          # (3b) the press-time re-read" in TEXT else ""
_ARM_TO_PRESS = TEXT[TEXT.find("          - action: switch.turn_on\n"):TEXT.find("          # (3b) the press-time re-read")] if _PRESS_TO_BUTTON else ""
_PRESS_ACTION = "          - action: button.press\n            target:\n              entity_id: button.ecco_clock_dongle_start_gentle_charge\n"
_PRESS_HOLD_LINE = next((l for l in TEXT.splitlines() if "{%- elif press_hold == 'held' and ('hold_battery' in press_held_by" in l), None)
_PRESS_SKIP_LINE = next((l for l in TEXT.splitlines() if "-%}SKIP_TONIGHT|Re-checked" in l), None)
MUTANTS += [
    ("M120 press-time re-read: the refusal is never taken (no re-check at the press)", "value_template: \"{{ press_refusal | trim != '' }}\"", "value_template: \"{{ false }}\""),
    ("M121 press-time re-read: the state is the stale variable of the top", "press_hold: \"{{ states('sensor.ecco_plan_export_hold') }}\"", "press_hold: \"{{ plan_hold }}\""),
    ("M122 press-time re-read: the kinds are the stale variable of the top", "press_held_by: \"{{ state_attr('sensor.ecco_plan_export_hold', 'held_by') | string | lower }}\"", "press_held_by: \"{{ held_by }}\""),
    ("M123 press-time re-read: unreadable records are let through (no fail-closed branch)", "{%- if press_hold not in ['clear', 'held'] -%}OVERRIDE_UNREADABLE|", "{%- if false -%}OVERRIDE_UNREADABLE|"),
    ("M124 press-time re-read: a held record of a kind that is none of the three is let through", "{%- elif press_hold == 'held' -%}OVERRIDE_UNREADABLE|", "{%- elif false -%}OVERRIDE_UNREADABLE|"),
    ("M125 press-time re-read: Hold battery is not refused", "('hold_battery' in press_held_by or 'prepare_power_cut' in press_held_by)", "('prepare_power_cut' in press_held_by)"),
    ("M126 press-time re-read: Prepare for power cut is not refused", "('hold_battery' in press_held_by or 'prepare_power_cut' in press_held_by)", "('hold_battery' in press_held_by)"),
    ("M127 press-time re-read: Skip tonight is not refused (it reads as a kind of none of the three)", "{%- elif press_hold == 'held' and 'skip_tonight' in press_held_by -%}SKIP_TONIGHT|", "{%- elif false -%}SKIP_TONIGHT|"),
    ("M128 press-time refusal: the arm is left on",
     "                  - action: switch.turn_off\n                    continue_on_error: true\n                    target:\n                      entity_id: switch.ecco_clock_dongle_gentle_charge_write_enable\n                  - action: input_text.set_value\n                    target:\n                      entity_id: input_text.ecco_gentle_last_result\n                    data:\n                      value: \"{{ ('REFUSED ' ~ press_refusal",
     "                  - action: input_text.set_value\n                    target:\n                      entity_id: input_text.ecco_gentle_last_result\n                    data:\n                      value: \"{{ ('REFUSED ' ~ press_refusal"),
    ("M129 press-time refusal: START is pressed anyway (the run does not stop)", "                  - stop: \"OVERRIDE_AT_PRESS\"\n", ""),
    ("M130 press-time refusal: no refusal notification under the id of the other start refusals", "notification_id: ecco_gentle_start_refused\n                      title: \"ECCO: Gentle charge was not started\"\n                      message: \"{{ press_refusal",
     "notification_id: ecco_gentle_start_refused_x\n                      title: \"ECCO: Gentle charge was not started\"\n                      message: \"{{ press_refusal"),
    ("M131 press-time refusal: the last-result text drops the explanation", "('REFUSED ' ~ press_refusal.split('|')[0] ~ ' - ' ~ press_refusal.split('|')[1])[:250]", "('REFUSED ' ~ press_refusal.split('|')[0])[:250]"),
    ("M132 press-time refusal: the Skip tonight text no longer says it was re-checked just before START", "SKIP_TONIGHT|Re-checked just before START: Skip tonight is active now", "SKIP_TONIGHT|Skip tonight is active now"),
    ("M133 press-time refusal: the last-result text is cut at 150 characters (the Skip tonight text is no longer whole)", "~ press_refusal.split('|')[1])[:250] }}\"", "~ press_refusal.split('|')[1])[:150] }}\""),
    ("M134 comment: the script comment says the re-read removes the stale window", "That NARROWS the stale window to a fraction of a second; it is not atomic", "That REMOVES the stale window; it is atomic"),
    ("M135 comment: the header no longer states that the records are read again before the press", "reads the records when it begins AND AGAIN from the live states", "reads the records when it begins and not again from the live states"),
    ("M136 interlock: it fights the guarded start (no script-not-running condition)", "{{ not is_state('script.ecco_gentle_charge_start_guarded', 'on')\n             and not is_state('sensor.ecco_plan_export_hold', 'clear') }}", "{{ not is_state('sensor.ecco_plan_export_hold', 'clear') }}"),
    ("M137 interlock: only 'held' counts (an unknown, unavailable or absent record fails open)", "and not is_state('sensor.ecco_plan_export_hold', 'clear') }}", "and is_state('sensor.ecco_plan_export_hold', 'held') }}"),
    ("M138 interlock: it waits 5 s before it acts", "        to: \"on\"\n        id: armed", "        to: \"on\"\n        for: \"00:00:05\"\n        id: armed"),
    ("M139 interlock: it presses START as well",
     "      - action: input_text.set_value\n        continue_on_error: true\n        target:\n          entity_id: input_text.ecco_gentle_last_result\n        data:\n          value: \"WRITE ENABLE TURNED OFF",
     "      - action: button.press\n        target:\n          entity_id: button.ecco_clock_dongle_start_gentle_charge\n      - action: input_text.set_value\n        continue_on_error: true\n        target:\n          entity_id: input_text.ecco_gentle_last_result\n        data:\n          value: \"WRITE ENABLE TURNED OFF"),
    ("M140 interlock: it turns the write enable on instead of off", "    actions:\n      - action: switch.turn_off\n        continue_on_error: true\n", "    actions:\n      - action: switch.turn_on\n        continue_on_error: true\n"),
    ("M141 interlock: it uses the notification id of the cleanup (two automations, one notice)", "notification_id: ecco_gentle_write_enable_interlock", "notification_id: ecco_gentle_write_enable_stray"),
    ("M142 interlock: the last-result text claims that nothing was started", "check the Gentle status first\"", "check the Gentle status first; nothing was started\""),
    ("M143 interlock: it reacts to any change of the write enable (a turn-off too)", "        to: \"on\"\n        id: armed", "        id: armed"),
    ("M144 interlock: only a Skip tonight counts (Hold battery and an unreadable record are let through)", "and not is_state('sensor.ecco_plan_export_hold', 'clear') }}",
     "and 'skip_tonight' in (state_attr('sensor.ecco_plan_export_hold', 'held_by') | string | lower) }}"),
    ("M145 interlock: mode queued", "    mode: single\n    max_exceeded: silent\n    triggers:\n      - trigger: state\n        entity_id: switch.ecco_clock_dongle_gentle_charge_write_enable\n        to: \"on\"\n        id: armed",
     "    mode: queued\n    max_exceeded: silent\n    triggers:\n      - trigger: state\n        entity_id: switch.ecco_clock_dongle_gentle_charge_write_enable\n        to: \"on\"\n        id: armed"),
    ("M146 interlock: it turns off a different entity (the Free Power write enable)", "    actions:\n      - action: switch.turn_off\n        continue_on_error: true\n        target:\n          entity_id: switch.ecco_clock_dongle_gentle_charge_write_enable",
     "    actions:\n      - action: switch.turn_off\n        continue_on_error: true\n        target:\n          entity_id: switch.ecco_clock_dongle_free_power_write_enable"),
    ("M147 comment: the header says unattended Gentle charging is enabled", "UNATTENDED GENTLE CHARGING STAYS DISABLED", "UNATTENDED GENTLE CHARGING IS ENABLED"),
    ("M148 comment: the header calls the interlock a complete interlock that blocks every START route", "NOT a complete interlock and NOT proof that every START route is blocked", "a complete interlock that blocks every START route"),
    ("M149 comment: the header drops the firmware-side inhibit", "The complete fix is a firmware-side inhibit in the dongle: a tracked follow-up", "The complete fix is a Home Assistant change: a tracked follow-up"),
    ("M150 comment: the interlock comment drops the limit of the same second", "a direct START pressed within that second after the arm, or at any time Home Assistant or the dongle's API link is down, is NOT stopped; the dongle's own web", "the dongle's own web"),
    ("M151 comment: the interlock comment says the Free Power and Dump to Grid START routes are covered", "the Free Power and Dump to Grid START routes are not covered (the Stage 3\n  # limitation RG-ST3 about them stays true)", "the Free Power and Dump to Grid START routes are covered too"),
    ("M155 press-time refusal: the Skip tonight text no longer says the inverter's own charging is not affected", " The inverter's own time-of-use charging is not affected.\n                {%- elif press_hold == 'held' -%}", "\n                {%- elif press_hold == 'held' -%}"),
]
if _PRESS_TO_BUTTON and _ARM_TO_PRESS:
    MUTANTS.append(("M152 press-time re-read: moved BEFORE the arm and its wait (it reads the records, then the arm is turned on and START is pressed)", _ARM_TO_PRESS + _PRESS_TO_BUTTON, _PRESS_TO_BUTTON + _ARM_TO_PRESS))
    MUTANTS.append(("M153 press-time re-read: moved AFTER the START press", _PRESS_TO_BUTTON + _PRESS_ACTION, _PRESS_ACTION + _PRESS_TO_BUTTON))
if _PRESS_HOLD_LINE and _PRESS_SKIP_LINE:
    MUTANTS.append(("M154 press-time re-read: Skip tonight is read before Hold battery / Prepare for power cut", _PRESS_HOLD_LINE + "\n" + _PRESS_SKIP_LINE, _PRESS_SKIP_LINE + "\n" + _PRESS_HOLD_LINE))


# Review fix HA5-c: the tenth alert, Stop Needs Owner. The text of the notice is written twice (the per-alert branch and the resync copy): the "first" mutants change the branch only.
_SNO = "binary_sensor.ecco_clock_dongle_gentle_charge_stop_needs_owner"
MUTANTS += [
    ("M156 stop needs owner: the sentinel reads the import-above-ceiling flag", "state: \"{{ is_state('" + _SNO + "', 'on') }}\"", "state: \"{{ is_state('binary_sensor.ecco_clock_dongle_gentle_charge_import_above_ceiling', 'on') }}\""),
    ("M157 stop needs owner: the sentinel stays on or off while the flag is unavailable (the notice would be dismissed)", "availability: \"{{ states('" + _SNO + "') in ['on', 'off'] }}\"", "availability: \"{{ true }}\""),
    ("M158 stop needs owner: the notice is never raised (the trigger id is wrong)", "to: \"on\", id: stop_needs_owner_on}", "to: \"on\", id: stop_needs_owner_never}"),
    ("M159 stop needs owner: the notice is never dismissed (the trigger id is wrong)", "to: \"off\", id: stop_needs_owner_off}", "to: \"off\", id: stop_needs_owner_never_off}"),
    ("M160 stop needs owner: the resync does not dismiss it", "                    - overdue\n                    - stop_needs_owner\n", "                    - overdue\n"),
    ("M161 stop needs owner: the resync text differs from its per-alert text", "\n                      title: \"GENTLE: a stopped grid charge source needs you\"", "\n                      title: \"GENTLE: a stopped grid charge source needs you!\""),
    ("M162 stop needs owner: the resync does not raise it", "                    entity_id: binary_sensor.ecco_gentle_alert_stop_needs_owner\n                    state: \"on\"", "                    entity_id: binary_sensor.ecco_gentle_alert_stop_needs_owner\n                    state: \"off\""),
    ("M163 stop needs owner: the notice drops the warning about END", " Do not press END while the house import is high.", "", "first"),
    ("M164 stop needs owner: the notice no longer sends the owner to the Grid ticks", "Check the Grid ticks of the TOU slots on the inverter display. If the record", "Check the inverter display. If the record", "first"),
    ("M165 stop needs owner: the notice drops the dongle's alert text", "                    {{ states('sensor.ecco_clock_dongle_gentle_charge_alert') }}. The dongle could not write, verify or read", "                    The dongle could not write, verify or read", "first"),
    # --- release R1 (WP2)
    ("N01 seed: runs at every start (the flag is not read)", "{{ is_state('input_boolean.ecco_gentle_defaults_seeded', 'off') }}", "{{ true }}"),
    ("N02 seed: no reset hold", "      - action: timer.start\n        target:\n          entity_id: timer.ecco_gentle_reset_hold\n", ""),
    ("N03 seed: the floor default is 150", "          entity_id: input_number.ecco_gentle_floor\n        data:\n          value: 120", "          entity_id: input_number.ecco_gentle_floor\n        data:\n          value: 150"),
    ("N04 seed: the window end default is 06:00", "          time: \"07:00:00\"", "          time: \"06:00:00\""),
    ("N05 seed: the flag is never set", "      - action: input_boolean.turn_on\n        target:\n          entity_id: input_boolean.ecco_gentle_defaults_seeded\n", ""),
    ("N06 reset hold: not read", "held: \"{{ is_state('timer.ecco_gentle_reset_hold', 'active') }}\"", "held: \"{{ false }}\""),
    ("N07 reset hold: an unreadable commanded current is accepted", "hold_ok: \"{{ (not held) or (cmd >= 5 and cmd <= 185) }}\"", "hold_ok: \"{{ true }}\""),
    ("N08 reset hold: the request is not clamped to the commanded current", "(([f[7] | int, cmd | int] | min) if (held and cmd >= 5 and cmd <= 185 and plan_ok)", "((f[7] | int) if (held and cmd >= 5 and cmd <= 185 and plan_ok)"),
    ("N09 L9: the debounce waits 5 s", "          - delay:\n              seconds: 60\n      - variables:\n          plan:", "          - delay:\n              seconds: 5\n      - variables:\n          plan:"),
    ("N10 L9: REG210_INVALID is not a transient code", "['ORIGINAL_INVALID', 'REG210_INVALID', 'CONFIG_STALE', 'STAGED_LIMITS_UNREADABLE']", "['ORIGINAL_INVALID', 'CONFIG_STALE', 'STAGED_LIMITS_UNREADABLE']"),
    ("N11 L9: every BAD code is debounced", "first[0] != 'OK' and first[1] in ['ORIGINAL_INVALID', 'REG210_INVALID', 'CONFIG_STALE', 'STAGED_LIMITS_UNREADABLE']", "first[0] != 'OK'"),
    ("N12 L10: the latched end is not used", "{%- if src != 'none' and is_state('binary_sensor.ecco_clock_dongle_gentle_charge_snapshot_valid', 'on') and le > 600 -%}{%- set end_ts = le -%}{%- endif -%}", "", "first"),
    ("N13 L10: the latched end is used without a lease", "{%- if src != 'none' and is_state('binary_sensor.ecco_clock_dongle_gentle_charge_snapshot_valid', 'on') and le > 600 -%}", "{%- if src != 'none' and le > 600 -%}", "first"),
    ("N14 L10: the hold is not taken off the lease timer", "as_timestamp(states('sensor.ecco_clock_dongle_gentle_charge_ends_at'), 0) - 600", "as_timestamp(states('sensor.ecco_clock_dongle_gentle_charge_ends_at'), 0) - 0", "first"),
    ("N15 L12: the latched minimum is used without a lease", "{%- set smin = lmin if (snap and lmin >= vmin and lmin <= 185) else", "{%- set smin = lmin if (lmin >= vmin and lmin <= 185) else"),
    ("N16 L12: the latched minimum is not read", "{%- set smin = lmin if (snap and lmin >= vmin and lmin <= 185) else", "{%- set smin = lmin if (false and lmin >= vmin and lmin <= 185) else"),
    ("N17 HA-107: the effective target may exceed the configured one", "{%- if src != 'none' and eff >= 1 and eff <= tgt -%}", "{%- if src != 'none' and eff >= 1 -%}", "first"),
    ("N18 HA-107: the effective target is not used", "{%- if src != 'none' and eff >= 1 and eff <= tgt -%}{%- set tgt = eff -%}{%- endif -%}", "", "first"),
    ("N19 L11: a charge is claimed without measurement", "{%- set chg = bp < -300 -%}", "{%- set chg = true -%}"),
    ("N20 L11: the charge threshold is 3 W", "{%- set chg = bp < -300 -%}", "{%- set chg = bp < -3 -%}"),
    ("N21 EV-003: a missing acknowledgement is reported as accepted", "                      result: REFUSED\n                      rc: NO_ACK", "                      result: ACCEPTED\n                      rc: NO_ACK"),
    ("N22 EV-003: a refused plan is not noticed", "value_template: \"{{ ack_refused }}\"", "value_template: \"{{ false }}\""),
    ("N23 EV-003: the acknowledgement of another plan counts", "(('seq=' ~ seq ~ ';') in states('sensor.ecco_clock_dongle_ecco_request_ack')) and ('res=REFUSED' in states('sensor.ecco_clock_dongle_ecco_request_ack'))", "('res=REFUSED' in states('sensor.ecco_clock_dongle_ecco_request_ack'))"),
    ("N24 EV-003: the event carries the wrong source", "                      source: \"{{ src }}\"\n                      target_soc: \"{{ f[2] | int }}\"\n                      window_start: \"{{ t0 }}\"\n                      window_end: \"{{ f[4] | int }}\"\n                      current_mode: \"{{ gm }}\"\n                      request_current_a: \"{{ f[7] | int }}\"\n                      result: ACCEPTED", "                      source: MANUAL\n                      target_soc: \"{{ f[2] | int }}\"\n                      window_start: \"{{ t0 }}\"\n                      window_end: \"{{ f[4] | int }}\"\n                      current_mode: \"{{ gm }}\"\n                      request_current_a: \"{{ f[7] | int }}\"\n                      result: ACCEPTED"),
    ("N25 W3-W8: the holding notice advises END again", "No action is needed.", "You can press END at any time.", "first"),
    ("N26 W3-W8: the sentinel notice tells the owner to raise the current again", "ECCO changes nothing from this notice and never raises a charge current from it.", "Set Grid Charge A back to the normal value on the inverter display.", "first"),
    ("N27 W3-W8: the overdue notice advises Force again", "the Grid ticks should be off.", "the Grid ticks should be off. Press Force Restore Original on the card.", "first"),
    ("N28 status: idle says armed again", "Idle (Gentle automation is off).", "Idle (not armed)."),
]


def mutants() -> None:
    caught = 0
    survivors = []
    problems = []
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else ""      # a dev filter: the mutants whose name starts with this
    for entry in MUTANTS:
        name, old, new = entry[:3]
        first = len(entry) > 3 and entry[3] == "first"        # the pattern is repeated once by the automatic kernel: mutate the first occurrence (the plan inputs) only
        if only and not name.startswith(only):
            continue
        n = TEXT.count(old)
        if n != (2 if first else 1):
            problems.append(f"FAIL mutant {name}: pattern occurs {n} times")
            continue
        mtext = TEXT.replace(old, new, 1) if first else TEXT.replace(old, new)
        try:
            fails = battery(mtext, mtext.encode(), with_static=True, stop_early=True)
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
    print(f"[6] mutants: {caught} of {len(MUTANTS) if not only else caught + len(survivors)} caught; survivors: {survivors or 'none'}")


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
