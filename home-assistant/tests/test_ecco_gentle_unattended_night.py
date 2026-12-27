"""Unattended-night rehearsal: the Gentle packages and a model of the dongle's Gentle executor, from the evening check to the morning report (ramp25, gentle-ha).

The REAL packages run together on the WP2 model (_wp2_sim.py, shared and not edited here): recovery gate, alert helpers and scripts, readiness, the Gentle charge package (its template
inputs, the guarded start script and the plan hand-over every 5 minutes) and the nightly scheduler package. The dongle is a small model written in THIS file (it answers the plan, the
arm and the START like the firmware, charges the battery, ends the lease at the window end or when the plan goes silent for 20 minutes, restores, and can lose its link). Home Assistant
can be restarted in the middle of the night (a clean restart restores the helpers, a crash restores them to a save up to 15 minutes old).
Fixer round (ramp25, 25 Dec night): the dongle model now follows the firmware where the review found it did not: it ENDS A LEASE THE MOMENT THE BATTERY MEETS THE PLAN'S TARGET (ecco_gentle_charge.h
end_trigger, R_END_TARGET_REACHED; firmware yaml `t.target_reached = soc >= gentle_plan_target`), and while a lease holds register 230 below the saved profile the live match and the recovery manager read OFF
(ecco_urm_plan.h urm_e1_equal), so the readiness reads NOT_READY during an ordinary lease.

  [1] evening   the answer to "is tonight ready?" at 22:00 (sensor.ecco_gentle_tonight): the readiness itself reads NOT_READY with PLAN_INVALID outside the window, so it cannot answer
  [2] night     one whole unattended night 23:55 to 05:45: one start, plans every 5 minutes, the dongle ends it, the report of the morning is true and quiet
  [3] restarts  Home Assistant restarts before the window, inside the 5 minute wait, in the middle of the request, in the middle of the night, and loses power (crash)
  [4] drops     the dongle link drops before the start, for a few minutes in the night, and for longer than the dongle's 20 minute plan bound
  [5] others    clock changes (the two nights of 2027), clock untrusted, battery already full, a lowered register 230 on record, an owner edit of the TOU table before and during the lease, an unexplained change in the night,
                a START the dongle accepts late
  [6] report    the morning report: every claim is read (restored only when the dongle says so), an early end, a lease nobody can see end, a stale note, a spent note
  [7] mutation  single changes of the new logic, each caught by the scenario written for it
  [8] finding   ALR_READINESS_LOST outside the window AND during the lease (open defect of ecco_alerts.yaml, which this lane does not own) and the tested corrected line (whole nights with the real alert package)
  [9] auto      the commissioned Auto law through a whole lease, and a Home Assistant restart in the middle of it: the plan can fall silent for as long as the 15 minute peak window of the
                statistics sensor needs to fill (finding, an assumption about the real sensor) and a tested hold-at-the-commanded-current proposal that keeps the plan coming

Test-only. No Home Assistant, no network, no hardware. I/O: reads repo files.
"""
from __future__ import annotations

import copy
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import yaml  # noqa: E402

import _wp2_sim as W  # noqa: E402

PK = HERE.parent / "packages"
D = W.D
S_ = W.S
LOCAL = S_.local_str
T = W.Suite("unattended Gentle night: evening check to morning report, with restarts and link drops (ramp25)")
FAILURES: list[str] = []
NIGHTLY_REL = PK / "ecco_gentle_nightly.yaml"
NIGHTLY_TEXT = NIGHTLY_REL.read_text(encoding="utf-8")
ALERTS_TEXT = (PK / "ecco_alerts.yaml").read_text(encoding="utf-8")
GENTLE_KEEP = ("input_boolean", "input_number", "input_datetime", "input_text", "input_select", "timer", "template", "script", "automation")
GENTLE_TEMPLATES = ("ecco_gentle_request_current", "ecco_gentle_plan_inputs")
AUTO_TEMPLATES = ("ecco_gentle_auto_inputs", "ecco_gentle_desired_power", "ecco_gentle_auto_request")
PEAK = "sensor.ecco_gentle_house_load_peak_15m"
CHARGE_TEXT = (PK / "ecco_gentle_charge.yaml").read_text(encoding="utf-8")
TOU = [("00:30", "Grid", "100"), ("05:30", "None", "5"), ("08:00", "None", "5"), ("12:00", "None", "5"), ("16:00", "None", "5"), ("20:00", "None", "5")]
HELPER_DOMAINS = ("input_boolean", "input_number", "input_text", "input_datetime", "input_select", "timer")
TRUST = "binary_sensor.ecco_time_trusted_for_ha_schedules"
RESULT = "input_text.ecco_nightly_last_result"
ATTEMPT = "input_text.ecco_nightly_last_attempt"
NOTE = "input_text.ecco_nightly_night_note"
ACTIVE = f"binary_sensor.{D}_gentle_charge_active"


def check(name: str, ok: bool, detail: str = "") -> None:
    T.check(name, bool(ok), detail)
    if not ok:
        FAILURES.append(name)


def at_local(hhmm: str, day_offset: int = 1) -> float:
    """The epoch of a local time on the day `day_offset` days after the day of the model's START."""
    import datetime as _dt
    d0 = _dt.datetime.strptime(LOCAL(W.START)[:10], "%Y-%m-%d") + _dt.timedelta(days=day_offset)
    return S_.parse_local(d0.strftime("%Y-%m-%d") + " " + hhmm + ":00")


def package(name: str, keep=None, only_templates=None, autos=None, text=None) -> dict:
    doc = yaml.load(text if text is not None else (PK / f"{name}.yaml").read_text(encoding="utf-8"), Loader=W._Loader)
    if keep is not None:
        doc = {k: v for k, v in doc.items() if k in keep}
    if only_templates is not None:
        doc["template"] = [{kind: [e for e in items if e.get("unique_id") in only_templates] for kind, items in blk.items()} for blk in doc["template"]]
    if autos is not None:
        doc["automation"] = [a for a in doc.get("automation", []) if a["id"] in autos]
    return doc


# ======================================================================================================================================================
# the dongle: the Gentle executor as Home Assistant can see it
# ======================================================================================================================================================
class Dongle:
    """What the firmware does at the level the packages can observe. Written for this suite; every number is a model, not a measurement."""

    def __init__(self, soc: float = 62.0, tou=TOU, recovery_mode: str = "FULL", ack_delay: float = 0.0, press_delay: float = 0.0, min_a: int = 120, rate: float = 18.0):
        self.tou = [list(x) for x in tou]
        self.soc = float(soc)
        self.rate = rate                      # percent of the battery per hour while the lease charges (about 6 kW at the battery for 18)
        self.min_a = min_a                    # the staged minimum current of the dongle
        self.cmd = 185                        # the commanded current of the lease (a decrease is taken at once, a raise is at most 40 A and after 600 s)
        self.cmd_t = 0.0
        self.r230 = 185
        self.active = False
        self.plan = None
        self.plan_t = None
        self.last_seq = 0
        self.window_end = 0
        self.target = 100
        self.write_enable = False
        self.arm_t = None
        self.restoring_until = 0.0
        self.ever = False
        self.stop_owed_until = 0.0
        self.latch = False
        self.link_down: list[tuple[float, float]] = []
        self.ha_link_at = 0.0
        self.sup_since = -1e12
        self.was_up = True
        self.ack = "seq=0;feat=NONE;res=ACCEPTED;rc=NONE;up=1"
        self.ack_at = 0.0
        self.pending_ack = None
        self.ack_delay = ack_delay
        self.press_delay = press_delay
        self.pending_start_at = None
        self.recovery_mode = recovery_mode
        self.status_hold = None               # a status text that never turns into RESTORED OK (a restore nobody confirms)
        self.soc_unread = False               # the battery percent reads unavailable (the link is up, the reading is not)
        self.lease_kind = None                # P95HA-1: None, "free_power" or "dump_to_grid": a supervised Free Power or Dump lease as the firmware shows it (see publish)
        self.lease_v = 51.0                   # P95R2-6: the LIVE battery voltage the firmware divides the Free Power charge power by (register 230 = power / volts); 51 V unless a case says otherwise
        self.lease_w = 3000                   # P95T-3: the charge power (Free Power) or the export power (Dump) of the lease in watts; Free Power writes register 230 = round(power / 51)
        self.house_w = 500                    # P95T-3: the house load in watts (the normal house of the model)
        self.solar_w = 0                      # P95T-3: the solar power in watts (0 in the evening; the nightly model's own default is 0)
        self.overrides: dict[str, str] = {}   # P95T-6: entity -> raw state written after everything else (an unreadable flag, a Gentle restore still owed)
        self.cfg_frozen = False               # P95T-1: the configuration time stamp stops moving (a stale dongle configuration)
        self.t_last = None
        self.sim = None
        self.boot = True
        self.extra: dict[str, str] = {}
        self.plans: list[tuple[float, dict]] = []
        self.presses: list[float] = []
        self.refusals: list[tuple[float, str]] = []
        self.end_log: list[tuple[float, str]] = []
        self.last_cfg_min = -1

    # ---- wiring --------------------------------------------------------------------------------------------------------------
    def attach(self, sim, link_delay: float = 0.0, fresh_supervision: bool = False):
        self.sim = sim
        self.boot = True
        self.ha_link_at = sim.t + link_delay
        if fresh_supervision:
            self.sup_since = sim.t + 60.0
        elif self.sup_since < -1e11:
            self.sup_since = sim.t - 3600.0
        if self.t_last is None:
            self.t_last = sim.t
        if not self.extra:
            for eid, val in W.NORMAL.items():
                if D in eid:
                    self.extra[eid] = val
        sim.services[f"esphome.{D}_gentle_charge_set_plan"] = self.set_plan
        sim.services["switch.turn_on"] = self.switch_on
        sim.services["switch.turn_off"] = self.switch_off
        sim.services["button.press"] = self.press
        self.publish()

        def loop():
            if sim is not self.sim:
                return
            self.tick()
            sim.after(10.0, loop)
        sim.after(10.0, loop)

    def go_live(self):
        self.boot = False

    def vis(self) -> bool:
        now = self.sim.t
        return now >= self.ha_link_at and not any(a <= now < b for a, b in self.link_down)

    def _put(self, eid: str, val):
        if self.boot:
            self.sim.states[eid] = (str(val), {})
        else:
            self.sim.set(eid, val)

    def status_text(self) -> str:
        now = self.sim.t
        if self.active:
            return "ACTIVE - VERIFIED OK"
        if now < self.restoring_until:
            return "RESTORING"
        if self.status_hold is not None and self.ever:
            return self.status_hold
        return "RESTORED OK - original inverter settings verified" if self.ever else "IDLE"

    def publish(self):
        sim = self.sim
        now = sim.t
        up = self.vis()
        v = (lambda x: x) if up else (lambda x: "unavailable")
        vals: dict[str, str] = {}

        def P(eid, val):
            vals[eid] = val
        for eid, val in self.extra.items():
            P(eid, v(val))
        # GHA-3: while a lease holds register 230 below the profile's value (every lease that commands anything but 185 A) the firmware's live match reads OFF (urm_e1_equal compares register 230 with
        # the saved profile: ecco_urm_plan.h) and the recovery manager is not ready with it; the two readiness inputs follow (LIVE_NOT_MATCH, URM_NOT_READY). Back on when the lease ends.
        lowered = self.active and self.cmd != 185
        P(f"binary_sensor.{D}_ecco_urm_ready", v("off" if lowered else "on"))
        P("binary_sensor.ecco_readiness_live_match", "off" if lowered else "on")
        for i, (tm, ch, soc) in enumerate(self.tou, 1):
            P(f"sensor.{D}_ecco_timezone{i}_time", v(tm))
            P(f"sensor.{D}_ecco_timezone{i}_charge", v(ch))
            P(f"sensor.{D}_ecco_timezone{i}_soc", v(soc))
        on = "on" if self.active else "off"
        P(f"binary_sensor.{D}_gentle_charge_active", v(on))
        P(f"binary_sensor.{D}_gentle_charge_snapshot_valid", v(on))
        for nm in ("gentle_charge_operation_in_progress", "gentle_charge_operator_needed", "free_power_active", "free_power_snapshot_valid", "free_power_operation_in_progress",
                   "dump_to_grid_active", "dump_to_grid_snapshot_valid", "dump_to_grid_operation_in_progress", "manual_write_in_progress", "rtc_correction_in_progress"):
            P(f"binary_sensor.{D}_{nm}", v("off"))
        P(f"binary_sensor.{D}_ecco_planned_stop_owed", v("on" if now < self.stop_owed_until else "off"))
        P(f"binary_sensor.{D}_ecco_recovery_required", v("on" if self.latch else "off"))
        P(f"sensor.{D}_reg244_original_snapshot", v("X"))
        P(f"sensor.{D}_gentle_charge_status", v(self.status_text()))
        P(f"sensor.{D}_ecco_supervision_heartbeat_age", v("5"))
        sup = max(0.0, now - self.sup_since)
        P(f"sensor.{D}_ecco_supervision_supervised_s", v(str(int(min(sup, 3600.0) // 300 * 300))))
        P(f"sensor.{D}_gentle_charge_plan_age", v("unknown"))
        P(f"sensor.{D}_ecco_request_ack", v(self.ack if now >= self.ack_at else self.prev_ack))
        P(f"sensor.{D}_ecco_grid_charge_current", v(str(self.r230)))
        P(f"sensor.{D}_ecco_battery_max_charge", v("300"))
        P(f"sensor.{D}_gentle_charge_original_current", v("185"))
        P(f"number.{D}_gentle_charge_maximum_current", v("185"))
        P(f"number.{D}_gentle_charge_minimum_current", v(str(self.min_a)))
        P(f"sensor.{D}_gentle_charge_commanded_current", v(str(self.cmd) if self.active else "unknown"))
        P(f"sensor.{D}_gentle_charge_latched_minimum", v("unknown"))
        P(f"sensor.{D}_gentle_charge_ends_at", v(LOCAL(self.window_end + 600) if self.active else "unknown"))
        P(f"switch.{D}_gentle_charge_write_enable", v("on" if self.write_enable else "off"))
        P(f"button.{D}_start_gentle_charge", v("unknown"))
        P(f"sensor.{D}_ecco_battery_soc", v("unavailable" if self.soc_unread else str(int(self.soc))))
        P(f"sensor.{D}_ecco_recovery_mode", v(self.recovery_mode))
        P(f"sensor.{D}_ecco_battery_output_power", v("0"))
        P(f"sensor.{D}_ecco_gate_import_estimate_w", v("500"))
        P(f"binary_sensor.{D}_telemetry_online", v("on"))
        P(f"binary_sensor.{D}_configuration_online", v("on"))
        minute = int(now // 60)
        if minute != self.last_cfg_min and not self.cfg_frozen:
            self.last_cfg_min = minute
            P(f"sensor.{D}_last_configuration_update", v(LOCAL(now - 20)))
        if self.lease_kind:
            # P95HA-1 (pull request 95 review): a Free Power or Dump to Grid lease as the dongle shows it. The flags of the lease read on; the firmware live match compares registers 230, 244, 256-261 and
            # 268-279 with the saved profile (ecco_urm_plan.h urm_e1_equal), and a Free Power changes 230, all powers, all targets and all sources while a Dump changes 244 and may change powers, so the live
            # match and the recovery manager read OFF for both. Free Power also writes the Grid source and target 100 into all six TOU slots, so the running slot is the window (the TOU rows are the model's own).
            fl = self.lease_kind
            P(f"binary_sensor.{D}_{fl}_active", v("on"))
            P(f"binary_sensor.{D}_{fl}_snapshot_valid", v("on"))
            P(f"binary_sensor.{D}_ecco_urm_ready", v("off"))
            P("binary_sensor.ecco_readiness_live_match", "off")
            # P95T-3 (second review of pull request 95): the lease also changes the NUMBERS the readiness reads, and the first form of this model left them at their quiet values (register 230 at 185 A, the import
            # estimate at 500 W), so it proved lists a real Free Power day never gives. Free Power: the firmware writes register 230 = charge power / battery volts (about 51 V: 3 kW gives 59 A, 8 kW gives 157 A), which is
            # almost never a multiple of 5 A from 120 to 185 A, so the plan inputs read BAD;ORIGINAL_INVALID; the grid import is the house load plus the charge; the battery charges at about 95 percent of the charge
            # power (a negative output power); the solar power is the model's own. Dump: register 230 stays at the profile value, the battery discharges (a positive output power) and the import is what the house
            # draws beyond the export (nothing, at the normal house load).
            if fl == "free_power":
                for i in range(1, 7):
                    P(f"sensor.{D}_ecco_timezone{i}_charge", v("Grid"))
                    P(f"sensor.{D}_ecco_timezone{i}_soc", v("100"))
                P(f"sensor.{D}_ecco_grid_charge_current", v(str(int(round(self.lease_w / self.lease_v)))))
                P(f"sensor.{D}_ecco_gate_import_estimate_w", v(str(int(self.house_w + self.lease_w))))
                P(f"sensor.{D}_ecco_battery_output_power", v(str(-int(round(0.95 * self.lease_w)))))
            else:
                P(f"sensor.{D}_ecco_gate_import_estimate_w", v(str(int(max(0, self.house_w - self.lease_w)))))
                P(f"sensor.{D}_ecco_battery_output_power", v(str(int(self.lease_w))))
            P("sensor.ecco_pv_power", str(int(self.solar_w)))
        for eid, val in self.overrides.items():
            P(eid, val)
        for eid, val in vals.items():
            self._put(eid, val)

    prev_ack = "seq=0;feat=NONE;res=ACCEPTED;rc=NONE;up=1"

    # ---- the executor --------------------------------------------------------------------------------------------------------
    def tick(self):
        sim = self.sim
        now = sim.t
        dt = max(0.0, now - self.t_last)
        self.t_last = now
        up = self.vis()
        if up and not self.was_up:
            self.sup_since = now                      # the supervision starts again when the link is back
        self.was_up = up
        if self.write_enable and self.arm_t is not None and now - self.arm_t > 60:
            self.write_enable = False
        if self.pending_start_at is not None and now >= self.pending_start_at:
            self.pending_start_at = None
            self._start()
        if self.active:
            if self.soc < self.target:
                self.soc = min(100.0, self.soc + self.rate * dt / 3600.0)
            if self.plan_t is not None and now - self.plan_t > 1200:
                self._end("PLAN_LOST")
            elif now >= self.window_end + 120:
                self._end("WINDOW")
            elif self.soc >= self.target:
                # GHA-2: the firmware ends a lease the moment the battery percent meets the plan's target (ecco_gentle_charge.h end_trigger: R_END_TARGET_REACHED, after the lease timer and
                # the plan-lost test; firmware yaml t.target_reached = soc >= gentle_plan_target). A start with the battery already at the target therefore ends within one tick.
                self._end("TARGET")
        self.publish()

    def _start(self):
        now = self.sim.t
        self.active = True
        self.ever = True
        self.window_end = int(self.plan["window_end_epoch"])
        self.target = int(self.plan["target_soc"])
        self.cmd = max(self.min_a, min(185, int(self.plan.get("request_current_a", 185))))
        self.cmd_t = now
        self.write_enable = False
        self.status_hold = None

    def _end(self, kind: str):
        now = self.sim.t
        self.active = False
        self.restoring_until = now + 20.0
        self.end_log.append((now, kind))
        if kind in ("WINDOW", "TARGET"):
            self.stop_owed_until = now + 180.0              # an end by the target or by the window leaves a planned stop owed (the nightly package's own header says so)
        if kind == "PLAN_LOST":
            self.latch = True

    def force_end(self, kind: str = "FORCED"):
        self._end(kind)
        self.publish()

    def set_plan(self, ents, data):
        if not self.vis():
            raise S_.ServiceError("the dongle is not connected")
        now = self.sim.t
        self.plans.append((now, dict(data)))
        seq = int(data["plan_seq"])
        rc = "NONE"
        if seq <= self.last_seq:
            rc = "R_PLAN_SEQ"
        elif self.active and int(data["window_end_epoch"]) != int(self.window_end):
            rc = "R_PLAN_WINDOW_MOVED"
        if rc == "NONE":
            self.last_seq = seq
            self.plan = dict(data)
            self.plan_t = now
            if self.active:
                req = int(data["request_current_a"])
                if req < self.cmd:
                    self.cmd, self.cmd_t = max(self.min_a, req), now
                elif req > self.cmd and now - self.cmd_t >= 600:
                    self.cmd, self.cmd_t = min(req, self.cmd + 40, 185), now
        else:
            self.refusals.append((now, rc))
        self.prev_ack = self.ack
        self.ack = f"seq={seq};feat=GENTLE;res={'ACCEPTED' if rc == 'NONE' else 'REFUSED'};rc={rc};up=100"
        self.ack_at = now + self.ack_delay
        self.publish()

    def switch_on(self, ents, data):
        if not self.vis():
            raise S_.ServiceError("the dongle is not connected")
        self.write_enable = True
        self.arm_t = self.sim.t
        self.publish()

    def switch_off(self, ents, data):
        if not self.vis():
            raise S_.ServiceError("the dongle is not connected")
        self.write_enable = False
        self.publish()

    def press(self, ents, data):
        if not self.vis():
            raise S_.ServiceError("the dongle is not connected")
        now = self.sim.t
        self.presses.append(now)
        armed = self.write_enable and self.arm_t is not None and now - self.arm_t <= 60
        if not (armed and self.plan is not None and not self.active and not self.latch and self.plan_t is not None and now - self.plan_t <= 120):
            self.refusals.append((now, "START_REFUSED"))
            return
        if self.press_delay > 0:
            self.pending_start_at = now + self.press_delay
        else:
            self._start()
        self.publish()


# ======================================================================================================================================================
# the world: Home Assistant with the real packages, the dongle model, restarts
# ======================================================================================================================================================
class Night:
    def __init__(self, t0: float | None = None, session: bool = False, unattended: bool = True, soc: float = 62.0, delay: float = 0.0, nightly_text: str | None = None,
                 ack_delay: float = 0.0, press_delay: float = 0.0, tou=TOU, recovery_mode: str = "FULL", extra_packages=(), alerts_text: str | None = None,
                 trust_delay: float = 0.0, pre: dict | None = None, auto: bool = False, stats: str = "recorder", charge_text: str | None = None, min_a: int = 120, rate: float = 18.0,
                 auto_held: float | None = None):
        self.session, self.unattended, self.delay = session, unattended, delay
        self.auto, self.stats, self.charge_text = auto, stats, charge_text
        # auto_held: the Auto request of the last night is still held (no restart). The WP2 model gives a template no `this`, so a template request can never hold a previous value; here the request
        # is a plain entity that already reads this number, which is exactly what the real sensor shows while Home Assistant stays up
        self.auto_held = auto_held
        self.pre = dict(pre or {})
        self.nightly_doc = package("ecco_gentle_nightly", text=nightly_text if nightly_text is not None else NIGHTLY_TEXT)
        self.extra_packages = tuple(extra_packages)
        self.alerts_text = alerts_text
        self.dongle = Dongle(soc=soc, tou=tou, recovery_mode=recovery_mode, ack_delay=ack_delay, press_delay=press_delay, min_a=min_a, rate=rate)
        self.old_events: list[dict] = []
        self.old_calls: list[tuple] = []
        self.crash_snap: dict = {}
        self.s = None
        self._build(t0 if t0 is not None else at_local("23:55", 0), None, 0.0, trust_delay, False)

    @staticmethod
    def _helpers(states: dict) -> dict:
        return {k: v for k, v in states.items() if k.split(".")[0] in HELPER_DOMAINS}

    def _build(self, t0: float, restore, link_delay: float, trust_delay: float, fresh_sup: bool):
        sim = W.Sim(t0=t0, datetime_default="today", minute_refresh_delay=self.delay)
        names = ["ecco_recovery_gate", "ecco_alert_helpers", "ecco_alert_scripts", "ecco_readiness"]
        sim.load(*[str(PK / f"{n}.yaml") for n in names])
        for extra in self.extra_packages:
            if extra == "ecco_alerts" and self.alerts_text is not None:
                sim.load(package("ecco_alerts", text=self.alerts_text))
            else:
                sim.load(str(PK / f"{extra}.yaml"))
        sim.load(package("ecco_gentle_charge", GENTLE_KEEP, GENTLE_TEMPLATES + ((AUTO_TEMPLATES[:2] if self.auto_held is not None else AUTO_TEMPLATES) if self.auto else ()), autos=("ecco_gentle_plan_handover",), text=self.charge_text), self.nightly_doc)
        if self.auto and self.auto_held is not None:
            sim.states["sensor.ecco_gentle_auto_request"] = (str(int(self.auto_held)), {})
        for eid, val in W.NORMAL.items():
            sim.states.setdefault(eid, (val, {}))
        for eid, val in (("input_number.ecco_gentle_floor", "120.0"), ("input_number.ecco_gentle_normal_current", "185.0"), ("input_number.ecco_gentle_import_ceiling", "11000.0"),
                         ("input_number.ecco_gentle_aim_buffer", "0.0"), ("input_number.ecco_gentle_request_manual", "120.0"), ("input_select.ecco_gentle_mode", "Manual"),
                         ("input_boolean.ecco_gentle_automation_enabled", "on"), ("input_boolean.ecco_commissioning_session", "on" if self.session else "off"),
                         ("input_boolean.ecco_gentle_unattended_allowed", "on" if self.unattended else "off"), ("input_select.ecco_gentle_target_source", "CONFIGURED"),
                         ("input_boolean.ecco_legacy_smartdeye_disconnected", "on")):
            sim.states[eid] = (val, sim.states.get(eid, ("", {}))[1])
        sim.selects.setdefault("input_select.ecco_gentle_target_source", ["CONFIGURED", "ASSISTED_ACCEPT"])
        for eid, val in (("binary_sensor.ecco_legacy_writers_disabled", "on"), ("binary_sensor.ecco_legacy_smartdeye_silent_24h", "on"), ("sensor.ecco_plan_export_hold", "clear"),
                         ("sensor.ecco_plan_effective_reserve", "10"), ("sensor.ecco_pv_power", "0"), ("binary_sensor.ecco_alert_path_ready", "on" if self.unattended else "off")):
            sim.states[eid] = (val, {})
        if self.auto:
            # the automatic law: the owner's floor of the commissioned range, the battery model capacity, the house load, and the 15 minute peak (the statistics sensor is a plain entity here:
            # its window is full when Home Assistant has been up for long, and EMPTY after a restart when the test says stats="empty", filling at one 15th per minute)
            for eid, val in (("input_select.ecco_gentle_mode", "Auto"), ("input_number.ecco_gentle_floor", "60.0"), ("input_number.ecco_battery_model_capacity", "31.7"), ("sensor.ecco_house_power", "800")):
                sim.states[eid] = (val, sim.states.get(eid, ("", {}))[1])
            sim.states[PEAK] = ("1500", {"age_coverage_ratio": 0.0 if (fresh_sup and self.stats == "empty") else 1.0})
            if fresh_sup and self.stats == "empty":
                up_t = t0

                def cover():
                    if sim is not self.s:
                        return
                    sim.set(PEAK, "1500", {"age_coverage_ratio": round(min(1.0, (sim.t - up_t) / 900.0), 3)})
                    sim.after(60.0, cover)
                sim.after(60.0, cover)
        for eid, val in self.pre.items():
            sim.states[eid] = (val, {})
        if restore:
            for eid, st in restore.items():
                sim.states[eid] = st
        sim.states[TRUST] = ("on" if trust_delay <= 0 else "off", {})
        if trust_delay > 0:
            sim.after(trust_delay, lambda: sim.set(TRUST, "on"))
        sim.services["notify.mobile_app_OWNER_PHONE"] = True
        self.dongle.attach(sim, link_delay, fresh_sup)
        self.s = sim
        snap = {"v": self._helpers(sim.states)}
        self.crash_snap = snap["v"]

        def save():
            if sim is not self.s:
                return
            self.crash_snap = self._helpers(sim.states)
            sim.after(900.0, save)
        sim.after(900.0, save)
        sim.start()
        sim.settle()
        self.dongle.go_live()

    # ---- driving -------------------------------------------------------------------------------------------------------------
    def run_to(self, hhmm: str, day_offset: int = 1, sec: int = 0):
        self.s.run_until(at_local(hhmm, day_offset) + sec)
        self.s.settle()

    def restart(self, down_s: float = 120.0, crash: bool = False, trust_delay: float = 90.0, link_delay: float = 40.0):
        old = self.s
        self.old_events += old.events_of("ecco_alert")
        self.old_calls += list(old.service_log)
        restore = self.crash_snap if crash else self._helpers(old.states)
        restore = {k: (v[0], dict(v[1])) if isinstance(v, tuple) else v for k, v in restore.items()}
        old.stop()
        old.run_until(old.t + down_s)                    # the dongle goes on without Home Assistant (its ticks live in the old queue)
        self.dongle.sim = old
        self._build(old.t, restore, link_delay, trust_delay, True)

    def link_drop(self, a_hhmm: str, b_hhmm: str, day_offset: int = 1):
        self.dongle.link_down.append((at_local(a_hhmm, day_offset), at_local(b_hhmm, day_offset)))

    # ---- reading -------------------------------------------------------------------------------------------------------------
    def st(self, eid: str) -> str:
        return self.s.state(eid)

    def result(self) -> str:
        return self.st(RESULT)

    def alerts(self, key: str = "ALR_GENTLE_NIGHT") -> list[dict]:
        return [e for e in self.old_events + self.s.events_of("ecco_alert") if e.get("key") == key]

    def calls(self) -> list[tuple]:
        return self.old_calls + list(self.s.service_log)

    def clean(self) -> bool:
        return self.s.template_errors == [] and self.s.warnings == []


def clean_detail(n: Night) -> str:
    return str((n.s.template_errors[:2], n.s.warnings[:2]))


def tonight(n: Night) -> tuple[str, str, str]:
    a = n.s.states.get("sensor.ecco_gentle_tonight", ("unavailable", {}))
    return a[0], str(a[1].get("blockers", "")), str(a[1].get("text", ""))


DOC = package("ecco_gentle_nightly", text=NIGHTLY_TEXT)


def tpl(uid: str, key: str = "state", attr: str | None = None, doc: dict | None = None) -> str:
    for blk in (doc or DOC)["template"]:
        for _kind, items in blk.items():
            for e in items:
                if e.get("unique_id") == uid:
                    return e["attributes"][attr] if attr else e[key]
    raise KeyError(uid)


def tonight_for(n: Night, window_core: str, text: str | None = None) -> tuple[str, str]:
    """The tonight record and its sentence for a window rule state that is written straight into the model (the model's own sensors are not re-rendered in between).
    `text`: the package text to take the two templates from (a mutant); the default is the package as it is."""
    doc = package("ecco_gentle_nightly", text=text) if text is not None else DOC
    n.s.states["sensor.ecco_nightly_window_core"] = (window_core, {})
    core = str(n.s.render_native(tpl("ecco_gentle_tonight_core", doc=doc), {})).strip()
    n.s.states["sensor.ecco_gentle_tonight_core"] = (core, {})
    sentence = str(n.s.render_native(tpl("ecco_gentle_tonight", attr="text", doc=doc), {})).strip()
    return core, sentence


# ======================================================================================================================================================
T.section("1 the evening check: is tonight ready? (22:00, unattended)")
EV = Night(t0=at_local("21:50", 0))
EV.run_to("22:00", 0)
rd, rb = EV.st("sensor.ecco_readiness_gentle"), EV.s.states["sensor.ecco_readiness_gentle"][1].get("unattended_blockers")
check("1.1 the readiness itself reads NOT_READY with PLAN_INVALID as its only blocker at 22:00 (no Grid slot contains now): it cannot answer the evening check", rd == "NOT_READY" and rb == "PLAN_INVALID", f"{rd} {rb}")
state, blockers, text = tonight(EV)
check("1.2 sensor.ecco_gentle_tonight reads READY with no blocker and says plainly what will happen", state == "READY" and blockers == "NONE" and text.startswith("Ready for tonight: ECCO will ask the dongle to start Gentle at 00:30 and charge to 100% by 05:30.")
      and "The dongle can still refuse" in text and "cheap-rate schedule" in text and "Recovery mode is FULL." in text and W.text_problems(text, 400) == [], f"{state} {blockers} {text!r}")
at = EV.s.states["sensor.ecco_gentle_tonight"][1]
check("1.3 the attributes carry the window, the start time, the target and the restore mode", "T00:30:00" in at.get("window_start", "") and "T05:30:00" in at.get("window_end", "") and "T00:30:00" in at.get("start_due", "")
      and str(at.get("target")) == "100" and at.get("restore_mode") == "FULL", str(at))


def variant(label: str, change, back, want_state: str, want_block: str, want_text: str = ""):
    change()
    EV.s.settle()
    s_, b_, t_ = tonight(EV)
    check(f"1.v {label}: {want_state}, blocker {want_block}", s_ == want_state and want_block in b_.split(",") and (want_text in t_) and (t_ != "") and W.text_problems(t_, 600) == [], f"{s_} {b_} {t_!r}")
    back()
    EV.s.settle()


def setst(eid, val):
    return lambda: EV.s.set(eid, val)


variant("unattended not allowed", setst("input_boolean.ecco_gentle_unattended_allowed", "off"), setst("input_boolean.ecco_gentle_unattended_allowed", "on"), "NOT_READY", "UNATTENDED_NOT_ALLOWED", "unattended Gentle is not allowed yet")
variant("automation switch off", setst("input_boolean.ecco_gentle_automation_enabled", "off"), setst("input_boolean.ecco_gentle_automation_enabled", "on"), "NOT_READY", "AUTOMATION_DISABLED", "automation switch is off")
variant("an override is held", lambda: EV.s.set("sensor.ecco_plan_export_hold", "held", {"held_by": "skip_tonight"}), setst("sensor.ecco_plan_export_hold", "clear"), "NOT_READY", "OVERRIDE_ACTIVE", "Skip tonight")
variant("the alert drill is out of date", setst("binary_sensor.ecco_alert_path_ready", "off"), setst("binary_sensor.ecco_alert_path_ready", "on"), "NOT_READY", "ALERT_DRILL_STALE", "alert drill")
variant("the clock is not trusted", setst(TRUST, "off"), setst(TRUST, "on"), "NOT_READY", "TIME_NOT_TRUSTED", "not yet trusted")
variant("the start offset is 30 minutes", setst("input_number.ecco_gentle_start_offset_min", "30.0"), setst("input_number.ecco_gentle_start_offset_min", "0.0"), "READY", "NONE", "start Gentle at 01:00")
# changed deliberately (ramp25 R3, RESTORE_MODE_NOT_FULL): before, a stop-only restore mode and an unreadable one still read READY here (the owner had to put FULL back by hand); the readiness now lists
# RESTORE_MODE_NOT_FULL on the unattended list, so tonight reads NOT_READY and the sentence says what the owner does
variant("the restore mode is stop-only", lambda: EV.s.set(f"sensor.{D}_ecco_recovery_mode", "PROTECT_ONLY"), lambda: EV.s.set(f"sensor.{D}_ecco_recovery_mode", "FULL"), "NOT_READY", "RESTORE_MODE_NOT_FULL", "press Set recovery mode FULL in the Recovery panel")
variant("the restore mode cannot be read", lambda: EV.s.set(f"sensor.{D}_ecco_recovery_mode", "unavailable"), lambda: EV.s.set(f"sensor.{D}_ecco_recovery_mode", "FULL"), "NOT_READY", "RESTORE_MODE_NOT_FULL", "or cannot be read")
EV.s.set(f"sensor.{D}_ecco_recovery_mode", "PROTECT_ONLY")
EV.s.settle()
s_, b_, t_ = tonight(EV)
check("1.v3 RESTORE_MODE_NOT_FULL: with the stop-only mode the sentence names it, says what the owner does (press Set recovery mode FULL in the Recovery panel), keeps the line on the restore mode, and does not say it clears by itself",
      s_ == "NOT_READY" and b_ == "RESTORE_MODE_NOT_FULL" and t_.startswith("As things stand now Gentle would not start tonight: the dongle recovery mode is not FULL, or cannot be read (press Set recovery mode FULL in the Recovery panel). The inverter then charges on its own cheap-rate schedule.")
      and "Recovery mode is stop-only (PROTECT_ONLY)" in t_ and "clear by itself" not in t_ and W.text_problems(t_, 600) == [], f"{s_} {b_} {t_!r}")
EV.s.set(f"sensor.{D}_ecco_recovery_mode", "FULL")
EV.s.settle()
s_, b_, t_ = tonight(EV)
check("1.v3 and with FULL back tonight reads READY again", s_ == "READY" and b_ == "NONE" and "Recovery mode is FULL." in t_, f"{s_} {b_} {t_!r}")
# an ATTENDED night (the session switch on) is exactly as before: READY with the stop-only mode, the sentence still states the mode
AT = Night(t0=at_local("21:50", 0), session=True, recovery_mode="PROTECT_ONLY")
AT.run_to("22:00", 0)
s_, b_, t_ = tonight(AT)
check("1.v4 RESTORE_MODE_NOT_FULL: an ATTENDED night (session on) with the stop-only mode still reads READY, no blocker, and the sentence says the mode is stop-only (unchanged)",
      s_ == "READY" and b_ == "NONE" and "Recovery mode is stop-only (PROTECT_ONLY)" in t_, f"{s_} {b_} {t_!r}")
# a lowered register 230 left on record: the plan inputs fail for a reason that is NOT the missing window, so PLAN_INVALID stays a blocker
EV.dongle.r230 = 60
EV.dongle.publish()
EV.s.settle()
s_, b_, t_ = tonight(EV)
check("1.v a lowered register 230 on record (60 A): NOT_READY and PLAN_INVALID stays listed (the missing window is not the only thing wrong)", s_ == "NOT_READY" and "PLAN_INVALID" in b_.split(","), f"{s_} {b_}")
EV.dongle.r230 = 185
EV.dongle.publish()
EV.s.settle()
# the Home Assistant start record (R9) that is stale: the night would be skipped as missed
good = EV.s.states["input_datetime.ecco_nightly_ha_start"]
EV.s.states["input_datetime.ecco_nightly_ha_start"] = (LOCAL(EV.s.t - 86400), {})
EV.s.refresh()
s_, b_, t_ = tonight(EV)
check("1.v a stale Home Assistant start record: NOT_READY with HA_START_UNKNOWN and the sentence says the start would be skipped as missed", s_ == "NOT_READY" and "HA_START_UNKNOWN" in b_.split(",") and "skipped as missed" in t_, f"{s_} {b_} {t_!r}")
EV.s.states["input_datetime.ecco_nightly_ha_start"] = good
EV.s.refresh()
# the dongle link lost in the evening
EV.dongle.link_down.append((EV.s.t, EV.s.t + 3600))
EV.dongle.publish()
EV.s.settle()
s_, b_, t_ = tonight(EV)
check("1.v the dongle link is down: NOT_READY with DONGLE_UNAVAILABLE and the plan cannot be built", s_ == "NOT_READY" and "DONGLE_UNAVAILABLE" in b_.split(",") and "PLAN_INVALID" in b_.split(","), f"{s_} {b_}")
EV.dongle.link_down.clear()
EV.dongle.publish()
EV.s.settle()
# window rule states written straight into the model
WIN = lambda cc=0, contains=0, end_h=5.5, tgt=100: f"OK;1;{int(at_local('00:30'))};{int(at_local('00:30') + end_h * 3600 - 1800)};{tgt};{contains};{cc}"
core, text = tonight_for(EV, WIN(cc=1))
check("1.w a window that spans a clock change: NOT_READY CLOCK_CHANGE", core.startswith("NOT_READY|") and "CLOCK_CHANGE" in core.split("|")[1].split(","), core)
core, text = tonight_for(EV, WIN(end_h=7.0))
check("1.w a window longer than the dongle accepts at the start (over 5 h 38 min): NOT_READY WINDOW_TOO_LONG", core.startswith("NOT_READY|") and "WINDOW_TOO_LONG" in core.split("|")[1].split(","), core)
core, text = tonight_for(EV, "BAD;TOU_UNREADABLE;a TOU slot cannot be read")
check("1.w an unreadable TOU table: NOT_READY WINDOW_UNAVAILABLE, said in words", core.startswith("NOT_READY|") and "WINDOW_UNAVAILABLE" in core.split("|")[1].split(",") and "cannot be read from the TOU table" in text, f"{core} {text!r}")
core, text = tonight_for(EV, "BAD;NO_GRID_SLOT;no Grid-charge slot contains now or starts within 12 hours")
check("1.w no Grid charge window within 12 hours: IDLE (nothing is due, not a fault)", core.startswith("IDLE|") and text == "No Gentle charge is due in the next 12 hours.", f"{core} {text!r}")
core, text = tonight_for(EV, WIN())
check("1.w a normal window again: READY", core.startswith("READY|NONE|"), core)
EV.s.refresh()
EV.s.states["input_text.ecco_nightly_last_attempt"] = (str(int(at_local("00:30"))), {})
core, text = tonight_for(EV, WIN())
check("1.w this window already attempted: ASKED", core.startswith("ASKED|") and "already been dealt with" in text, f"{core} {text!r}")
check("1.x no template error and no warning of the model", EV.clean(), clean_detail(EV))
# the morning after: the window is over and none is due for 12 hours
ID = Night(t0=at_local("05:35"))
ID.run_to("05:40")
s_, b_, t_ = tonight(ID)
check("1.y at 05:40 (the window is over, none is due for 12 hours) tonight reads IDLE, said in words", s_ == "IDLE" and t_ == "No Gentle charge is due in the next 12 hours.", f"{s_} {b_} {t_!r}")
ID.s.set("input_boolean.ecco_gentle_automation_enabled", "off")
ID.s.settle()
s_, b_, t_ = tonight(ID)
check("1.y and with the automation switch off at 05:40 it reads NOT_READY: IDLE does not hide a lapse at any hour", s_ == "NOT_READY" and "AUTOMATION_DISABLED" in b_.split(","), f"{s_} {b_}")

# GHA-5: the sentence names the PRESENT state, not a failed night, and says when a blocker can pass by itself (the evening world again: no attempt recorded, the window rule re-rendered from the TOU table)
EV.s.states["input_text.ecco_nightly_last_attempt"] = ("", {})
EV.s.refresh()
EV.s.settle()
EV.s.set(f"binary_sensor.{D}_ecco_import_data_trusted", "off")
EV.s.settle()
s_, b_, t_ = tonight(EV)
check("1.z1 GHA-5: a blocker normal evening life clears (the import reading is not trusted): the sentence says As things stand now Gentle would not start tonight, names it, says it can clear by itself and to check again before the start time",
      s_ == "NOT_READY" and "IMPORT_DATA_UNTRUSTED" in b_.split(",") and t_.startswith("As things stand now Gentle would not start tonight: the grid import reading is not trusted.") and "can clear by itself" in t_
      and "check again before the start time" in t_ and "cheap-rate schedule" in t_ and W.text_problems(t_, 600) == [], f"{s_} {b_} {t_!r}")
EV.s.set(f"binary_sensor.{D}_ecco_import_data_trusted", "on")
EV.s.settle()
EV.s.set("input_boolean.ecco_gentle_automation_enabled", "off")
EV.s.settle()
s_, b_, t_ = tonight(EV)
check("1.z2 GHA-5: a blocker that only the owner clears (the automation switch is off) does NOT say it can clear by itself", s_ == "NOT_READY" and t_.startswith("As things stand now Gentle would not start tonight: the Gentle automation switch is off.") and "clear by itself" not in t_, f"{s_} {t_!r}")
EV.s.set("input_boolean.ecco_gentle_automation_enabled", "on")
EV.s.settle()
# GHA-6: what the nightly start itself refuses on and the readiness does not list.
# GHA-8: the six flags are split in two. A charge that RUNS, or a flag that cannot be read, is LEASE_OPEN (it can end or come back by itself). An operator decision (operator_needed on) is DECISION_OPEN:
# only the owner settles it, so the sentence must say the owner has to decide or act and must NOT say it clears by itself.
# GHA-R3-1: a kept snapshot with nothing running and NO operator decision (snapshot_valid on, active off, operator_needed off) is a restore the dongle retries by itself (a verified restore whose clear is
# pending, or an interrupted start found at boot; Force Restore and Accept Current State are refused there): it is LEASE_OPEN with the can-clear-by-itself words, never a decision for the owner.
DB = f"binary_sensor.{D}_"
NEED, SNAP, ACT, FPA, DMP = DB + "gentle_charge_operator_needed", DB + "gentle_charge_snapshot_valid", DB + "gentle_charge_active", DB + "free_power_active", DB + "dump_to_grid_active"
LEASE_W, DECISION_W = "Free Power or Dump to Grid charge is open", "waiting for your decision"
GHA6_CASES = (
    # label, [(entity, value that makes it open)], tokens that must be listed, tokens that must NOT be listed, words that must be in the sentence, may say it clears by itself, must say the owner decides
    ("a Free Power lease is open", [(FPA, "on")], ["LEASE_OPEN"], ["DECISION_OPEN"], LEASE_W, True, False),
    ("a Dump to Grid lease is open", [(DMP, "on")], ["LEASE_OPEN"], ["DECISION_OPEN"], LEASE_W, True, False),
    ("a restore or operator decision is open (operator_needed on)", [(NEED, "on")], ["DECISION_OPEN"], ["LEASE_OPEN"], DECISION_W, False, True),
    ("a snapshot is kept with nothing running and no operator decision (a restore the dongle retries by itself)", [(SNAP, "on")], ["LEASE_OPEN"], ["DECISION_OPEN"], LEASE_W, True, False),
    ("a snapshot is kept together with an operator decision (the lockout case: the owner decides)", [(SNAP, "on"), (NEED, "on")], ["DECISION_OPEN"], ["LEASE_OPEN"], DECISION_W, False, True),
    ("a snapshot with a Gentle lease running is the lease itself, not a decision", [(SNAP, "on"), (ACT, "on")], ["LEASE_OPEN"], ["DECISION_OPEN"], LEASE_W, True, False),
    ("an operator decision AND a Free Power lease: both are said", [(NEED, "on"), (FPA, "on")], ["DECISION_OPEN", "LEASE_OPEN"], [], DECISION_W, True, True),
    ("the operator flag cannot be read (not a decision the owner can see)", [(NEED, "unavailable")], ["LEASE_OPEN"], ["DECISION_OPEN"], "or its state cannot be read", True, False),
    ("a flag of the dongle cannot be read", [(SNAP, "unavailable")], ["LEASE_OPEN"], ["DECISION_OPEN"], "or its state cannot be read", True, False),
    ("the guarded start script is not available", [("script.ecco_gentle_charge_start_guarded", "unavailable")], ["START_SCRIPT_UNAVAILABLE"], ["DECISION_OPEN", "LEASE_OPEN"], "start script is missing or busy", True, False),
    ("the guarded start script is busy", [("script.ecco_gentle_charge_start_guarded", "on")], ["START_SCRIPT_UNAVAILABLE"], ["DECISION_OPEN", "LEASE_OPEN"], "start script is missing or busy", True, False),
)
for label, sets, want_tok, no_tok, words, may_clear, owner_acts in GHA6_CASES:
    for eid, on_val in sets:
        EV.s.set(eid, on_val)
    EV.s.settle()
    s_, b_, t_ = tonight(EV)
    toks = b_.split(",")
    ok_clear = ("can clear by itself" in t_) == may_clear and (may_clear or "clear by itself" not in t_)
    ok_owner = ("Recovery panel" in t_ and "does not go away on its own" in t_ and "decide or act" in t_) == owner_acts
    check(f"1.z3 GHA-6 and GHA-8: {label}: NOT_READY with {'+'.join(want_tok)} (the nightly start would skip), said in words; "
          f"{'it may clear by itself' if may_clear else 'it does NOT say it clears by itself'}{', and says the owner decides or acts' if owner_acts else ''}",
          s_ == "NOT_READY" and all(x in toks for x in want_tok) and not any(x in toks for x in no_tok) and words in t_ and ok_clear and ok_owner and W.text_problems(t_, 600) == [], f"{s_} {b_} {t_!r}")
    for eid, _on_val in sets:
        EV.s.set(eid, "off")
    EV.s.settle()
    s_, b_, t_ = tonight(EV)
    check("1.z3 GHA-6: and with it back to normal tonight reads READY again", s_ == "READY" and b_ == "NONE", f"{s_} {b_}")
# an attempted window reads ASKED and never lists them (the attempt is the answer)
EV.s.states["input_text.ecco_nightly_last_attempt"] = (str(int(at_local("00:30"))), {})
EV.s.set(f"binary_sensor.{D}_free_power_active", "on")
EV.s.settle()
core, text = tonight_for(EV, WIN())
check("1.z4 GHA-6: a window already attempted reads ASKED and does not list LEASE_OPEN (the lease of the night itself is the normal state)", core.startswith("ASKED|NONE|"), core)
# GHA-R3-3: the same for an operator decision: an attempted window never lists DECISION_OPEN either (the state stays ASKED, only the blockers attribute would be wrong)
EV.s.set(NEED, "on")
EV.s.settle()
core, text = tonight_for(EV, WIN())
check("1.z4b GHA-R3-3: a window already attempted does not list DECISION_OPEN either, with an operator decision open and the lease running (the night's own state is the answer)", core.startswith("ASKED|NONE|"), core)
EV.s.set(NEED, "off")
EV.s.set(f"binary_sensor.{D}_free_power_active", "off")
EV.s.states["input_text.ecco_nightly_last_attempt"] = ("", {})
EV.s.settle()
# no window within 12 hours: an open lease is not tonight's business (IDLE stays IDLE)
EV.s.set(f"binary_sensor.{D}_free_power_active", "on")
core, text = tonight_for(EV, "BAD;NO_GRID_SLOT;no Grid-charge slot contains now or starts within 12 hours")
check("1.z5 GHA-6: with no window within 12 hours an open lease does not turn IDLE into NOT_READY", core.startswith("IDLE|"), core)
EV.s.set(f"binary_sensor.{D}_free_power_active", "off")
EV.s.settle()
# a Manual request that is not valid is a real fault (not the missing window): PLAN_INVALID stays listed
EV.s.set("input_number.ecco_gentle_request_manual", "123.0")
EV.s.settle()
s_, b_, t_ = tonight(EV)
check("1.z6 GHA-4: in Manual mode an invalid request (123 A) reads BAD;REQUEST_INVALID too and stays a real fault: NOT_READY with PLAN_INVALID listed (only the Auto mode with no previous request is read as the missing window)",
      EV.st("sensor.ecco_gentle_plan_inputs").startswith("BAD;REQUEST_INVALID") and s_ == "NOT_READY" and "PLAN_INVALID" in b_.split(","), f"{EV.st('sensor.ecco_gentle_plan_inputs')} {s_} {b_}")
EV.s.set("input_number.ecco_gentle_request_manual", "120.0")
EV.s.settle()


def auto_evening(label: str, pre: dict | None = None, edit=None, held: float | None = None) -> tuple[Night, str, str, str]:
    n = Night(t0=at_local("21:50", 0), auto=True, min_a=60, rate=9.0, pre=pre or {}, auto_held=held)
    if edit:
        edit(n)
    n.run_to("22:00", 0)
    s_, b_, t_ = tonight(n)
    return n, s_, b_, t_


AU, s_, b_, t_ = auto_evening("restart")
rd = AU.st("sensor.ecco_readiness_gentle")
check("1.a1 GHA-4 mechanism: in Auto mode with no previous request (a fresh Home Assistant) the plan inputs read BAD;REQUEST_INVALID (a check BEFORE the window check), the Auto inputs BAD;WINDOW_UNDERIVABLE, and the readiness NOT_READY with PLAN_INVALID",
      AU.st("sensor.ecco_gentle_plan_inputs").startswith("BAD;REQUEST_INVALID") and AU.st("sensor.ecco_gentle_auto_inputs").startswith("BAD;WINDOW_UNDERIVABLE") and rd == "NOT_READY", f"{AU.st('sensor.ecco_gentle_plan_inputs')} {AU.st('sensor.ecco_gentle_auto_inputs')} {rd}")
check("1.a2 GHA-4: and tonight still reads READY at 22:00, with no blocker and the true sentence (the window is the only thing missing)", s_ == "READY" and b_ == "NONE" and t_.startswith("Ready for tonight: ECCO will ask the dongle to start Gentle at 00:30"), f"{s_} {b_} {t_!r}")
AU.s.set("input_number.ecco_gentle_aim_buffer", "130.0")
AU.s.settle()
s_, b_, t_ = tonight(AU)
check("1.a3 GHA-4: a real Auto fault (the aim buffer 130 minutes, above 120) keeps PLAN_INVALID listed: NOT_READY", s_ == "NOT_READY" and "PLAN_INVALID" in b_.split(","), f"{s_} {b_}")
AU.s.set("input_number.ecco_gentle_aim_buffer", "0.0")
AU.s.set("input_number.ecco_gentle_import_ceiling", "12000.0")
AU.s.settle()
s_, b_, t_ = tonight(AU)
check("1.a4 GHA-4: a real Auto fault (the import ceiling 12000 W, above the enforced 11000) keeps PLAN_INVALID listed: NOT_READY", s_ == "NOT_READY" and "PLAN_INVALID" in b_.split(","), f"{s_} {b_}")
AU.s.set("input_number.ecco_gentle_import_ceiling", "11000.0")
AU.dongle.r230 = 60
AU.dongle.publish()
AU.s.settle()
s_, b_, t_ = tonight(AU)
check("1.a5 GHA-4: a real Auto fault that comes BEFORE the request check (register 230 left at 60 A) keeps PLAN_INVALID listed: NOT_READY", s_ == "NOT_READY" and "PLAN_INVALID" in b_.split(","), f"{s_} {b_}")
AU.dongle.r230 = 185
AU.dongle.publish()
AU.s.settle()
AU.s.states["sensor.ecco_gentle_auto_inputs"] = ("BAD;SOC_UNKNOWN;the battery SOC cannot be read", {})
core, text = tonight_for(AU, WIN())
check("1.a6 GHA-4: when the Auto inputs themselves fail for a reason that is not the missing window (SOC_UNKNOWN), PLAN_INVALID stays listed", core.startswith("NOT_READY|") and "PLAN_INVALID" in core.split("|")[1].split(","), core)
AU.s.set("input_select.ecco_gentle_mode", "Manual")
AU.s.settle()
s_, b_, t_ = tonight(AU)
check("1.a7 and the same evening in Manual mode (nothing to fix there): READY as before", s_ == "READY" and b_ == "NONE", f"{s_} {b_} {AU.st('sensor.ecco_gentle_plan_inputs')}")
# the world WITHOUT a restart: the request of the last night is still held (a template sensor reads its own previous state), so the plan inputs reach their window check
AP, s_, b_, t_ = auto_evening("kept", held=60)
print(f"  NOTE     1.a8 the model with a previous Auto request of 60 A at 22:00: request {AP.st('sensor.ecco_gentle_auto_request')!r}, plan inputs {AP.st('sensor.ecco_gentle_plan_inputs')[:40]!r}")
check("1.a8 Auto mode WITHOUT a restart (a previous request of 60 A is held) reads READY as before; the plan inputs then say BAD;WINDOW_UNDERIVABLE, not REQUEST_INVALID",
      s_ == "READY" and b_ == "NONE" and AP.st("sensor.ecco_gentle_auto_request") == "60" and AP.st("sensor.ecco_gentle_plan_inputs").startswith("BAD;WINDOW_UNDERIVABLE"), f"{s_} {b_} {AP.st('sensor.ecco_gentle_auto_request')} {AP.st('sensor.ecco_gentle_plan_inputs')}")
check("1.a9 no template error and no warning of the model in the evening worlds", EV.clean() and AU.clean() and AP.clean(), f"{clean_detail(EV)} {clean_detail(AU)} {clean_detail(AP)}")

# ======================================================================================================================================================
T.section("2 one whole unattended night, 23:55 to 05:45 (worst re-render order of the minute tick)")
G = Night(t0=at_local("23:55", 0), delay=1.0, soc=62.0)
G.run_to("00:29")
check("2.1 nothing is asked before the window opens", G.dongle.presses == [] and G.dongle.plans == [] and not G.dongle.active)
G.run_to("00:36")
check("2.2 00:30: the scheduler asked once (plan, arm, START) and the lease is active; the result says STARTED at 00:30 in words", len(G.dongle.presses) == 1 and len(G.dongle.plans) >= 1 and G.dongle.active
      and G.result().startswith("STARTED 00:3") and "the Gentle charge for tonight is running" in G.result(), f"{G.result()!r} {G.dongle.presses}")
note = G.st(NOTE).split(";")
check("2.3 the facts of the start are kept: when, the battery percent (62), the target (100) and the planned end (05:30)", len(note) == 5 and note[0] == "v1" and note[2] == "62" and note[3] == "100" and note[4] == str(int(at_local("05:30"))), G.st(NOTE))
check("2.4 an unattended night tells nothing at its start", G.alerts() == [], str(G.alerts()))
G.run_to("02:55")
t_end = G.dongle.end_log[0][0] if G.dongle.end_log else 0.0
check("2.5 GHA-2: the battery meets the target of 100 percent at about 02:37 and the DONGLE ENDS THE LEASE THEN (its own rule, R_END_TARGET_REACHED), 3 hours before the window end; no second lease follows",
      [k for _t, k in G.dongle.end_log] == ["TARGET"] and at_local("02:30") < t_end < at_local("02:50") and G.dongle.soc >= 100.0 and not G.dongle.active and len(G.dongle.presses) == 1, f"{G.dongle.end_log} {G.dongle.soc} {G.dongle.presses}")
res = G.result()
check("2.5b the morning report of that end is FINISHED, true and plain: the battery reached its target, 62 to 100, settings put back because the dongle says so, ONE notice, NO phone message (not an early end)",
      res.startswith("FINISHED 02:") and "the battery reached its target" in res and "ENDED EARLY" not in res and "The battery was at 62% when it started and is at 100% now (target 100%)." in res
      and "Your inverter settings were put back (the dongle says so)." in res and "does not know why" not in res and W.text_problems(res, 250) == [] and res.endswith(".")
      and "ecco_gentle_night_outcome" in G.s.notifications and G.st(NOTE) == "" and G.alerts() == [], f"{res!r} {G.st(NOTE)!r} {G.alerts()}")
G.run_to("05:25")
plans = [p for _t, p in G.dongle.plans]
seqs = [int(p["plan_seq"]) for p in plans]
check("2.6 plans every 5 minutes while the lease is open (00:30 to 02:37: about 26), sequence strictly increasing, always 100 percent, 120 A, the window end 05:30 and the owner's 11000 W; none after the lease ended",
      22 <= len(plans) <= 30 and all(a < b for a, b in zip(seqs, seqs[1:])) and all(int(p["target_soc"]) == 100 and int(p["request_current_a"]) == 120 and int(p["window_end_epoch"]) == int(at_local("05:30"))
                                                                                       and int(p["import_ceiling_w"]) == 11000 for p in plans) and max(t for t, _p in G.dongle.plans) <= t_end + 30, f"{len(plans)} plans")
check("2.7 exactly one START press in the whole night, no second lease, no END, no recovery call", len(G.dongle.presses) == 1 and [c[1] for c in G.calls() if c[1].startswith(("button.", "number.", "select."))] == ["button.press"], str(G.dongle.presses))
G.run_to("05:45")
check("2.8 nothing more happened after the target end: still one end (TARGET), one start, the dongle idle and restored at the window end", len(G.dongle.end_log) == 1 and G.dongle.end_log[0][1] == "TARGET" and not G.dongle.active and len(G.dongle.presses) == 1, str(G.dongle.end_log))
check("2.9 and the morning report is still that of the target end (nothing overwrote it at the planned end)", G.result() == res and G.alerts() == [], f"{G.result()!r}")
check("2.10 one persistent notice carries it, the note is spent, and a normal night sends NO phone message", "ecco_gentle_night_outcome" in G.s.notifications and G.st(NOTE) == "" and G.alerts() == [], f"{list(G.s.notifications)} {G.st(NOTE)!r} {G.alerts()}")
check("2.11 no template error and no warning of the model through the whole night", G.clean(), clean_detail(G))
DONGLE_SVC = {c[1] for c in G.calls() if c[1].startswith(("esphome", "switch", "button", "number", "select", "climate", "mqtt", "modbus"))}
check("2.12 every call of the night to the dongle is the plan, the arm or the one START press (no number, select, END, Force, Accept, recovery or F4 call anywhere)",
      DONGLE_SVC <= {f"esphome.{D}_gentle_charge_set_plan", "switch.turn_on", "switch.turn_off", "button.press"} and {f"esphome.{D}_gentle_charge_set_plan", "switch.turn_on", "button.press"} <= DONGLE_SVC, str(sorted(DONGLE_SVC)))

# 2b a night that does NOT reach its target (a slow charge): the lease lasts to the window end and the report says so (the one night that ends at the window end below the target)
G2 = Night(t0=at_local("23:55", 0), delay=1.0, soc=40.0, rate=9.0)
G2.run_to("05:45")
res2 = G2.result()
check("2.13 a slow night (40 percent, 9 percent an hour): the target is not reached, the dongle ends the lease at the window end (WINDOW), one start", [k for _t, k in G2.dongle.end_log] == ["WINDOW"] and len(G2.dongle.presses) == 1
      and G2.dongle.soc < 100.0, f"{G2.dongle.end_log} {G2.dongle.soc} {G2.dongle.presses}")
check("2.14 its report is FINISHED as planned (the end is the planned one), with the truth about the battery (40 to about 85, target 100), settings put back, NO phone message", res2.startswith("FINISHED 05:3") and "ended as planned" in res2
      and "the battery reached its target" not in res2 and "The battery was at 40% when it started and is at 8" in res2 and "% now (target 100%)." in res2 and "Your inverter settings were put back (the dongle says so)." in res2
      and G2.alerts() == [] and G2.clean(), f"{res2!r} {G2.alerts()}")

# ======================================================================================================================================================
T.section("3 Home Assistant restarts and a power loss")
# 3.1 a restart that is over long before the window
n = Night(t0=at_local("00:00"))
n.run_to("00:10")
n.restart(down_s=120)
n.run_to("00:45")
check("3.1 restart 00:10 to 00:12: the night starts at 00:30 as usual, once, and nothing is told", len(n.dongle.presses) == 1 and n.dongle.active and n.result().startswith("STARTED") and n.alerts() == [], f"{n.result()!r} {n.dongle.presses}")
check("3.1b the record of the Home Assistant start was taken again after the restart (R9): it is newer than 00:10", S_.parse_local(n.st("input_datetime.ecco_nightly_ha_start")) > at_local("00:10"),
      n.st("input_datetime.ecco_nightly_ha_start"))
# 3.2 a restart that ends inside the 5 minute wait for the readiness: the dongle's 10 minutes of steady supervision come back at 00:32 and the night still starts
n = Night(t0=at_local("00:05"))
n.run_to("00:19", sec=30)
n.restart(down_s=120)
n.run_to("00:45")
check("3.2 restart 00:19:30 to 00:21:30: the supervision is steady again at about 00:32, inside the 5 minute wait: the night starts then, once", len(n.dongle.presses) == 1 and n.dongle.active
      and n.result().startswith("STARTED") and 00 <= n.dongle.presses[0] - at_local("00:30") <= 300, f"{n.result()!r} {[round(p - at_local('00:30')) for p in n.dongle.presses]}")
# 3.3 a restart so close to the window that the supervision is not steady in time: fails closed and the owner is told
n = Night(t0=at_local("00:10"))
n.run_to("00:25")
n.restart(down_s=120)
n.run_to("00:45")
a = n.alerts()
check("3.3 restart 00:25 to 00:27: the supervision is not steady for 10 minutes before the wait ends: SKIPPED NOT_READY, nothing asked of the dongle, ONE quiet INFO message that names it",
      n.dongle.presses == [] and n.dongle.plans == [] and not n.dongle.active and n.result().startswith("SKIPPED NOT_READY") and "SUPERVISION_UNSTABLE" in n.result()
      and len(a) == 1 and a[0]["level"] == "INFO" and "NOT_READY" in a[0]["text"] and W.text_problems(a[0]["text"]) == [], f"{n.result()!r} {a}")
# 3.4 a restart in the middle of the request: the plan was sent, the answer not yet read
n = Night(t0=at_local("00:15"), ack_delay=20.0)
n.run_to("00:30", sec=10)
check("3.4 setup: at 00:30:10 the request is in its wait for the dongle's answer (attempt recorded, the result says REQUESTING, no lease yet)", n.st(ATTEMPT) == str(int(at_local("00:30"))) and n.result().startswith("REQUESTING 00:30")
      and not n.dongle.active and len(n.dongle.plans) == 1, f"{n.st(ATTEMPT)!r} {n.result()!r}")
n.restart(down_s=120)
n.run_to("00:45")
a = n.alerts()
check("3.4 the request was interrupted by the restart: nothing was started later (R9), and the owner is told ONCE that it was INTERRUPTED (result, notice and one quiet INFO message)",
      not n.dongle.active and n.dongle.presses == [] and n.result().startswith("SKIPPED INTERRUPTED - ") and "NOT requested again" in n.result() and len(a) == 1 and a[0]["level"] == "INFO"
      and "INTERRUPTED" in a[0]["text"] and W.text_problems(a[0]["text"]) == [] and "reason INTERRUPTED" in str(n.s.notifications.get("ecco_gentle_nightly")), f"{n.result()!r} {a}")
n.run_to("01:30")
check("3.4 and it stays told once for the rest of the night", len(n.alerts()) == 1 and n.dongle.presses == [], str(n.alerts()))
check("3.4 no template error and no warning of the model", n.clean(), clean_detail(n))
# 3.5 a restart in the middle of the night, lease running
n = Night(t0=at_local("00:15"))
n.run_to("00:40")
n.restart(down_s=240)
n.run_to("01:30")
check("3.5 restart 00:40 to 00:44 in the middle of the lease: no second start, the plan goes on being sent, nothing is told, the note of the start is kept", len(n.dongle.presses) == 1 and n.dongle.active
      and any(t > at_local("00:44") for t, _p in n.dongle.plans) and n.alerts() == [] and n.st(NOTE).startswith("v1;") and n.st(NOTE).split(";")[2] == "62", f"{n.dongle.presses} {n.alerts()} {n.st(NOTE)!r}")
gaps = [b[0] - a_[0] for a_, b in zip(n.dongle.plans, n.dongle.plans[1:])]
check("3.5b the longest silence of plans across the restart is below the dongle's 20 minute bound", max(gaps) < 1200, str([round(g) for g in gaps]))
# 3.6 a power loss: Home Assistant comes back with the helpers of an older save (no attempt recorded, no note)
n = Night(t0=at_local("00:07"))
n.run_to("00:34")
n.restart(down_s=120, crash=True)
n.run_to("01:00")
check("3.6 a power loss at 00:34 restores the helpers of the 00:22 save: the lease is running, so nothing is told and nothing is started a second time (R9 and the open-lease rule)",
      n.dongle.active and len(n.dongle.presses) == 1 and n.alerts() == [] and not n.result().startswith("SKIPPED"), f"{n.result()!r} {n.alerts()} {n.dongle.presses}")
check("3.6b the plan keeps coming after the power loss", any(t > at_local("00:40") for t, _p in n.dongle.plans), str(len(n.dongle.plans)))
check("3.6c the report of the end of this night will be MISSING (the note was lost with the save): stated limit, no false claim is made instead", n.st(NOTE) == "", n.st(NOTE))

# ======================================================================================================================================================
T.section("3b the pending text ASKED (DASH-R3): a restart after the attempt never leaves the text of an earlier night, and a stale ASKED does not stay for ever")
EARLIER_NIGHT = "STARTED 00:30 - the dongle reports the Gentle charge for tonight is running (asked for by the nightly schedule)"


def helper_at(hist: list, idx: int, eid: str, default: str = "") -> str:
    """The value a helper holds right after history entry `idx` (the history lists every change in order)."""
    val = default
    for (_t, e, s) in hist[: idx + 1]:
        if e == eid:
            val = s
    return val


def pending_night(text: str | None, skip: bool = False):
    """A night 00:15 to 00:36 in a world whose result helper still holds the text of an EARLIER night. Returns (night, window start, result right after the attempt was recorded, attempt entry index)."""
    n = Night(t0=at_local("00:15"), nightly_text=text, pre={RESULT: EARLIER_NIGHT})
    if skip:
        n.s.set("input_boolean.ecco_gentle_automation_enabled", "off")        # a refused night: the SKIPPED branch writes the result, not the request
    n.run_to("00:36")
    win = str(int(at_local("00:30")))
    idx = [i for i, (_t, e, s) in enumerate(n.s.history) if e == ATTEMPT and s == win]
    return n, win, (helper_at(n.s.history, idx[0], RESULT, EARLIER_NIGHT) if len(idx) == 1 else "<attempt written %d times>" % len(idx)), (idx[0] if len(idx) == 1 else -1)


def scn_pending_order(text: str | None) -> list[str]:
    """The result reads ASKED at the instant the attempt is recorded (a restart right after it leaves ASKED), and the first text after it is REQUESTING (a request) or the SKIPPED text (a refusal)."""
    out = []
    for skip in (False, True):
        n, _win, at_attempt, i = pending_night(text, skip)
        if i < 0:
            return [at_attempt]
        if not at_attempt.startswith("ASKED "):
            out.append(f"{'refused' if skip else 'normal'} night: at the instant the attempt is recorded the result reads {at_attempt[:50]!r}")
        elif not (at_attempt.startswith("ASKED 00:3") and " - " in at_attempt[:14] and len(at_attempt) <= 250 and W.text_problems(at_attempt, 250) == [] and "nothing was asked of the dongle" in at_attempt):
            out.append(f"the ASKED text is not plain or too long: {at_attempt!r}")
        after = [s for (_t, e, s) in n.s.history[i + 1:] if e == RESULT]
        want = "SKIPPED " if skip else "REQUESTING "
        if not after or not after[0].startswith(want):
            out.append(f"the text after ASKED is {after[:1]!r}, not {want!r}")
    return out


def scn_pending_restart(text: str | None) -> list[str]:
    """Home Assistant goes down right after the attempt is recorded and comes back at 00:35 inside the window: the result reads ASKED (never the earlier night), and the owner is told ONCE as INTERRUPTED."""
    out = []
    n, win, res_at, i = pending_night(text)
    if i < 0:
        return [res_at]
    r = Night(t0=at_local("00:35"), nightly_text=text, pre={RESULT: res_at, ATTEMPT: win})
    r.run_to("00:35", sec=30)
    if not r.result().startswith("ASKED") or "STARTED" in r.result():
        out.append(f"after the restart the result reads {r.result()[:60]!r}")
    r.run_to("00:45")
    a = r.alerts()
    if not r.result().startswith("SKIPPED INTERRUPTED - "):
        out.append(f"the interrupted check is not told: {r.result()[:60]!r}")
    if len(a) != 1 or a[0]["level"] != "INFO" or "INTERRUPTED" not in a[0]["text"]:
        out.append(f"not told once as INTERRUPTED: {a}")
    if r.dongle.presses or r.dongle.plans:
        out.append("something was asked of the dongle after the restart")
    return out


def scn_pending_between(text: str | None) -> list[str]:
    """Home Assistant goes down between the two writes (ASKED is there, the attempt is not): the missed night is told as MISSED, never the earlier night's text."""
    n, _win, res_at, i = pending_night(text)
    if i < 0:
        return [res_at]
    r = Night(t0=at_local("00:35"), nightly_text=text, pre={RESULT: res_at})
    r.run_to("00:45")
    return [] if r.result().startswith("SKIPPED MISSED") and len(r.alerts()) == 1 else [f"the result reads {r.result()[:60]!r}"]


def stale_night(text: str | None, t0: str = "06:00", asked: str | None = None):
    return Night(t0=at_local(t0), nightly_text=text, pre={RESULT: asked if asked is not None else ASKED_REAL, ATTEMPT: str(int(at_local("00:30")))})


def scn_pending_stale(text: str | None) -> list[str]:
    """An ASKED that nothing replaces (Home Assistant restarted after the window, nothing runs): kept for 30 minutes, then SKIPPED INTERRUPTED naming the time; never earlier (the missed-night automation goes first); quiet."""
    out = []
    n = stale_night(text)
    n.run_to("06:25")
    if not n.result().startswith("ASKED"):
        out.append(f"cleaned too early: {n.result()[:50]!r}")
    n.run_to("06:35")
    r = n.result()
    if not (r.startswith("SKIPPED INTERRUPTED - ") and "Gentle charge of 00:30 did not finish" in r and "Home Assistant may have restarted" in r and "nothing was asked of the dongle" in r and len(r) <= 250 and W.text_problems(r, 250) == []):
        out.append(f"a stale ASKED stays or is told wrongly: {r[:80]!r}")
    if "stopped" in r or "under way" in r:
        out.append(f"the cleanup text states a cause it has not read: {r[:120]!r}")
    if n.alerts():
        out.append("the cleanup raised a phone message")
    return out


def scn_pending_running(text: str | None) -> list[str]:
    """While the nightly start is running (its run count is above 0) the cleanup writes nothing."""
    n = stale_night(text)
    n.s.states["automation.ecco_gentle_nightly_start"] = ("on", {"current": 1})
    n.run_to("06:40")
    return [] if n.result().startswith("ASKED") else [f"written while the nightly start runs: {n.result()[:50]!r}"]


def scn_pending_other(text: str | None) -> list[str]:
    """Any other text that arrives during the 30 minutes is never overwritten."""
    n = stale_night(text)
    n.run_to("06:10")
    n.s.set(RESULT, "REQUESTING 06:10 - test text of a request that goes on")
    n.run_to("06:50")
    return [] if n.result().startswith("REQUESTING 06:10") else [f"another text was overwritten: {n.result()[:50]!r}"]


def scn_pending_nostart(text: str | None) -> list[str]:
    """No restart at all (the run of the nightly start died, an automation reload): a text ASKED that appears and stays is cleaned 30 minutes later too."""
    n = Night(t0=at_local("12:00"), nightly_text=text)
    n.run_to("12:00", sec=5)
    n.s.set(RESULT, ASKED_REAL)
    n.run_to("12:25")
    out = []
    if not n.result().startswith("ASKED"):
        out.append("cleaned too early")
    n.run_to("12:40")
    if not n.result().startswith("SKIPPED INTERRUPTED - "):
        out.append(f"stays for ever without a restart: {n.result()[:50]!r}")
    return out


_n0, _w0, ASKED_REAL, _i0 = pending_night(None)
_p1, _p2, _p3, _p4, _p5, _p6, _p7 = (scn_pending_order(None), scn_pending_restart(None), scn_pending_between(None), scn_pending_stale(None), scn_pending_running(None), scn_pending_other(None), scn_pending_nostart(None))
check("3b.1 the REAL package: at the instant the attempt is recorded the result reads ASKED hh:mm (plain, under 250 characters, says nothing has been asked yet) and not the text of the earlier night; the next text is REQUESTING (a request) or SKIPPED (a refusal)",
      _p1 == [] and ASKED_REAL.startswith("ASKED 00:30 - "), f"{_p1} {ASKED_REAL!r}")
check("3b.2 a night that was asked and restarted right after the attempt: the result reads ASKED, not the text of the earlier night, and the owner is told ONCE as INTERRUPTED (result, quiet INFO message), nothing asked of the dongle", _p2 == [], str(_p2))
check("3b.3 a restart between the two writes (ASKED there, no attempt): told as MISSED, once", _p3 == [], str(_p3))
check("3b.4 an ASKED that nothing replaces (restart after the window): still ASKED at 25 minutes, SKIPPED INTERRUPTED naming 00:30 at 35 minutes, quiet", _p4 == [], str(_p4))
check("3b.5 the cleanup writes nothing while the nightly start is running", _p5 == [], str(_p5))
check("3b.6 and never over another text (a request that goes on)", _p6 == [], str(_p6))
check("3b.7 without any restart a stale ASKED is cleaned too (25 minutes: still there, 40 minutes: cleaned)", _p7 == [], str(_p7))
_ok_night = Night(t0=at_local("23:55", 0), delay=1.0)
_ok_night.run_to("00:36")
check("3b.8 a normal night: the result is STARTED (never ASKED), the cleanup wrote nothing (no INTERRUPTED text anywhere in the history of the result) and the model is clean",
      _ok_night.result().startswith("STARTED") and not any(e == RESULT and "INTERRUPTED" in s for (_t, e, s) in _ok_night.s.history) and _ok_night.clean(), f"{_ok_night.result()!r} {clean_detail(_ok_night)}")

# ======================================================================================================================================================
T.section("3c ramp25 R3: the restore mode (RESTORE_MODE_NOT_FULL): an unattended night needs FULL, an attended night does not")
n = Night(t0=at_local("23:55", 0), delay=1.0, recovery_mode="PROTECT_ONLY")
n.run_to("00:45")
a = n.alerts()
check("3c.1 a whole unattended night with the restore mode PROTECT_ONLY: nothing is asked of the dongle (no plan, no arm, no START), no lease, the result is SKIPPED NOT_READY naming RESTORE_MODE_NOT_FULL, ONE quiet INFO message, a clean model",
      n.dongle.presses == [] and n.dongle.plans == [] and not n.dongle.active and n.result().startswith("SKIPPED NOT_READY - ") and "RESTORE_MODE_NOT_FULL" in n.result()
      and len(a) == 1 and a[0]["level"] == "INFO" and "NOT_READY" in a[0]["text"] and W.text_problems(a[0]["text"]) == [] and n.clean(), f"{n.result()!r} {a} {clean_detail(n)}")
n = Night(t0=at_local("23:55", 0), delay=1.0, recovery_mode="PROTECT_ONLY")
n.run_to("00:10")
n.dongle.recovery_mode = "FULL"          # the owner sets FULL in the Recovery panel before the window opens
n.dongle.publish()
n.s.settle()
n.run_to("00:45")
check("3c.2 the owner sets FULL at 00:10: the same night starts at 00:30 (one start, nothing told)", n.dongle.active and len(n.dongle.presses) == 1 and n.result().startswith("STARTED") and n.alerts() == [], f"{n.result()!r} {n.alerts()}")
n = Night(t0=at_local("23:55", 0), delay=1.0, session=True, recovery_mode="PROTECT_ONLY")
n.run_to("00:45")
check("3c.3 an ATTENDED night (session on) with the restore mode PROTECT_ONLY starts as before (one start): the token is not on the attended list", n.dongle.active and len(n.dongle.presses) == 1 and n.result().startswith("STARTED"), f"{n.result()!r}")

# ======================================================================================================================================================
T.section("4 the dongle link drops")
# 4.1 before the start
n = Night(t0=at_local("00:10"))
n.link_drop("00:20", "00:29")
n.run_to("00:45")
a = n.alerts()
check("4.1 the link is down 00:20 to 00:29: the supervision starts again, so at 00:30 the night is SKIPPED NOT_READY after the 5 minute wait, nothing asked, ONE quiet INFO message",
      n.dongle.presses == [] and not n.dongle.active and n.result().startswith("SKIPPED NOT_READY") and len(a) == 1 and a[0]["level"] == "INFO", f"{n.result()!r} {a}")
# 4.2 a short drop in the middle of the lease
n = Night(t0=at_local("00:15"))
n.link_drop("02:00", "02:06")
n.run_to("02:30")
check("4.2 the link is down 02:00 to 02:06: the lease goes on, no second start, the plan is sent again once the link is back, nothing is told", n.dongle.active and len(n.dongle.presses) == 1
      and any(t > at_local("02:06") for t, _p in n.dongle.plans) and n.alerts() == [] and n.dongle.end_log == [], f"{n.dongle.end_log} {n.alerts()}")
check("4.2b no plan was sent while the link was down", not [t for t, _p in n.dongle.plans if at_local("02:00") < t < at_local("02:06")], str([round(t - at_local('02:00')) for t, _p in n.dongle.plans]))
# 4.3 a long drop: the dongle ends the lease by itself after 20 minutes without a plan
n = Night(t0=at_local("00:15"))
n.link_drop("02:00", "02:30")
n.run_to("02:45")
a = n.alerts()
res = n.result()
check("4.3 the link is down 02:00 to 02:30: the dongle ended the lease by itself (plan lost, latch set); nobody asked for a second start", [k for _t, k in n.dongle.end_log] == ["PLAN_LOST"] and n.dongle.latch and len(n.dongle.presses) == 1, f"{n.dongle.end_log}")
check("4.3b the morning report says the end was NOT SEEN (ECCO could not see when or why) and does not invent a time or a reason, with ONE quiet INFO message", res.startswith("ENDED NOT SEEN 02:3") and "could not see when or why" in res
      and "ENDED EARLY" not in res and len(a) == 1 and a[0]["level"] == "INFO" and "unseen" in a[0]["text"] and W.text_problems(a[0]["text"]) == [], f"{res!r} {a}")
check("4.3c no template error in the model (the plan calls that found the link down are the warnings of continue_on_error)", n.s.template_errors == [], str(n.s.template_errors[:2]))

# ======================================================================================================================================================
T.section("5 other failure modes of the night")
# 5.1 the clock is not trusted at the due minute
n = Night(t0=at_local("00:15"))
n.s.set(TRUST, "off")
n.run_to("00:45")
a = n.alerts()
check("5.1 the clock is not trusted for schedules at 00:30: SKIPPED TIME_NOT_TRUSTED, nothing asked, ONE quiet INFO message", n.dongle.presses == [] and n.result().startswith("SKIPPED TIME_NOT_TRUSTED") and len(a) == 1 and a[0]["level"] == "INFO", f"{n.result()!r} {a}")
# 5.2 the battery is already full (GHA-2: the dongle's own rule ends the lease at once, because the battery percent already meets the plan's target)
n = Night(t0=at_local("00:15"), soc=100.0)
n.run_to("01:30")
res = n.result()
check("5.2 the battery is already at 100 percent at 00:30 (target 100): the scheduler still asks (the packages do not read the battery at the start), the dongle accepts the start and ENDS the lease within seconds (target reached); no second start follows",
      len(n.dongle.presses) == 1 and [k for _t, k in n.dongle.end_log] == ["TARGET"] and n.dongle.end_log[0][0] - at_local("00:30") < 120 and not n.dongle.active, f"{n.dongle.end_log} {n.dongle.presses}")
check("5.2b the report is true and quiet: FINISHED, the battery reached its target (100 to 100), settings put back, no phone message, no ENDED EARLY",
      res.startswith("FINISHED 00:3") and "the battery reached its target" in res and "The battery was at 100% when it started and is at 100% now (target 100%)." in res and "ENDED EARLY" not in res
      and n.alerts() == [] and n.st(NOTE) == "" and W.text_problems(res, 250) == [] and n.clean(), f"{res!r} {n.alerts()} {n.st(NOTE)!r}")
# 5.3 a lowered register 230 on record
n = Night(t0=at_local("00:15"))
n.dongle.r230 = 60
n.dongle.publish()
n.run_to("00:45")
a = n.alerts()
check("5.3 register 230 was left lowered (60 A) by an earlier test: the plan cannot be built, the night is SKIPPED NOT_READY (PLAN_INVALID), nothing asked of the dongle, ONE quiet INFO message",
      n.dongle.presses == [] and n.dongle.plans == [] and n.result().startswith("SKIPPED NOT_READY") and "PLAN_INVALID" in n.result() and len(a) == 1, f"{n.result()!r} {a}")
# 5.4 the owner moves the window before the night
n = Night(t0=at_local("23:50", 0))
n.dongle.tou[0][0] = "01:00"
n.dongle.tou[1][0] = "06:00"
n.dongle.publish()
n.run_to("01:10")
check("5.4 the owner edited the TOU table at 23:50 (slot 1 from 01:00, ends 06:00): the start waits for the NEW time (nothing at 00:30), starts at 01:00 and the plan carries the new window end",
      len(n.dongle.presses) == 1 and 0 <= n.dongle.presses[0] - at_local("01:00") <= 120 and int(n.dongle.plans[0][1]["window_end_epoch"]) == int(at_local("06:00")), f"{[round(p - at_local('01:00')) for p in n.dongle.presses]} {n.result()!r}")
# 5.5 the owner edits the end of the window while the lease runs; 5.6 an unexplained change in the night
n = Night(t0=at_local("00:15"))
n.run_to("02:00")
n.dongle.tou[1][0] = "06:30"
n.dongle.publish()
n.s.set("input_boolean.ecco_unexplained_change_recorded", "on")
n.s.set("input_datetime.ecco_unexplained_change_last", LOCAL(n.s.t))
n.run_to("02:25")
check("5.5 the owner moved the window end to 06:30 at 02:00: the plan keeps the end the dongle latched at the start (05:30), no plan is refused, the lease goes on", n.dongle.refusals == [] and n.dongle.active
      and all(int(p["window_end_epoch"]) == int(at_local("05:30")) for t, p in n.dongle.plans if t > at_local("02:00")), f"{n.dongle.refusals}")
check("5.6 an edit at the inverter display counts as an unexplained change (readiness NOT_READY, LEGACY_NOT_RETIRED), yet the lease that runs is not touched and the plan goes on",
      n.st("sensor.ecco_readiness_gentle") == "NOT_READY" and "LEGACY_NOT_RETIRED" in n.s.states["sensor.ecco_readiness_gentle"][1].get("unattended_blockers", "") and n.dongle.active
      and any(t > at_local("02:10") for t, _p in n.dongle.plans) and n.alerts() == [], f"{n.st('sensor.ecco_readiness_gentle')}")
# 5.7 a START the dongle accepts late (after the 90 s the script waits)
n = Night(t0=at_local("00:15"), press_delay=100.0)
n.run_to("00:42")
res = n.result()
check("5.7 the dongle accepts the START after 100 s: the script gave up at 90 s (START FAILED), the lease turned active at 100 s; the result does NOT claim a second request (none was made), and the stale START FAILED notice is gone",
      n.dongle.active and len(n.dongle.presses) == 1 and res.startswith("STARTED - the dongle reported the lease active about 5 minutes after the first request was reported refused (START_FAILED)") and "no second request was made" in res
      and "ecco_gentle_start_failed" not in n.s.notifications, f"{res!r} {list(n.s.notifications)}")
check("5.7b the owner is not told that it failed (the night is running)", n.alerts() == [], str(n.alerts()))
# 5.8 a START the dongle never confirms: two requests, then GAVE UP; nobody can say from here that nothing was changed
n = Night(t0=at_local("00:15"), press_delay=1e6)
n.run_to("00:50")
res = n.result()
a = n.alerts()
note8 = str(n.s.notifications.get("ecco_gentle_nightly"))
check("5.8 a START that is never confirmed (two requests, 90 s each): GAVE UP, and neither the result, the notice nor the phone message claims that nothing changed or that the cheap-rate charge is untouched; they point at the display",
      not n.dongle.active and len(n.dongle.presses) == 2 and res.startswith("GAVE UP for tonight") and "the start was not confirmed, so ECCO cannot say that nothing changed" in res and "cheap-rate" not in res
      and "cannot say that nothing was changed" in note8 and "Nothing was changed" not in note8 and len(a) == 1 and "The start was not confirmed" in a[0]["text"] and "cheap-rate" not in a[0]["text"]
      and W.text_problems(a[0]["text"]) == [], f"{res!r} {note8!r} {a}")

# 5.9 the two clock-change nights of 2027 in the real zone of the owner (Europe/London): spring 27 to 28 Mar 2027 (01:00 to 02:00), autumn 30 to 31 Oct 2027 (02:00 to 01:00)
from zoneinfo import ZoneInfo  # noqa: E402


def zoned_night(day: str, start_hhmm: str, **kw) -> Night:
    return Night(t0=S_.parse_local(f"{day} {start_hhmm}:00"), **kw)


def zrun(n: Night, day: str, hhmm: str):
    n.s.run_until(S_.parse_local(f"{day} {hhmm}:00"))
    n.s.settle()


with S_.local_zone(ZoneInfo("Europe/London")):
    for label, d0, d1, d2 in (("spring", "2027-03-27", "2027-03-28", "2027-03-29"), ("autumn", "2027-10-30", "2027-10-31", "2027-11-01")):
        n = zoned_night(d0, "21:50")
        zrun(n, d0, "22:00")
        s_, b_, t_ = tonight(n)
        check(f"5.9 {label}: at 22:00 the evening of the clock-change night reads NOT_READY with CLOCK_CHANGE in words (the night is not asked for)", s_ == "NOT_READY" and "CLOCK_CHANGE" in b_.split(",")
              and "spans a clock change" in t_, f"{s_} {b_} {t_!r}")
        zrun(n, d1, "00:50")
        a = n.alerts()
        check(f"5.9 {label}: at 00:30 nothing is asked of the dongle, the result says SKIPPED CLOCK_CHANGE, ONE quiet INFO message", n.dongle.presses == [] and n.dongle.plans == [] and n.result().startswith("SKIPPED CLOCK_CHANGE")
              and len(a) == 1 and a[0]["level"] == "INFO", f"{n.result()!r} {a}")
        n = zoned_night(d1, "21:50")
        zrun(n, d1, "22:00")
        s_, b_, t_ = tonight(n)
        check(f"5.9 {label}: the night after reads READY at 22:00", s_ == "READY" and b_ == "NONE", f"{s_} {b_}")
        zrun(n, d2, "00:50")
        check(f"5.9 {label}: and the night after starts at 00:30 as usual", len(n.dongle.presses) == 1 and n.dongle.active and n.result().startswith("STARTED"), f"{n.result()!r}")

# ======================================================================================================================================================
T.section("6 the morning report, claim by claim")


def end_world(variant: str, nightly_text: str | None = None, soc: float | None = None, note_soc0: int = 62) -> Night:
    """05:18: a lease the schedule asked for is running with its note; the variant says how it ends. The battery starts BELOW the target of 100 percent (GHA-2: the dongle ends a lease the moment the
    battery meets the target, so a world whose lease must run to a planned end needs a battery that does not get there; `target` and `unread` use 97 so that the dongle itself ends it at about 05:28)."""
    if soc is None:
        soc = 97.0 if variant in ("target", "target_unknown", "unread") else 80.0
    n = Night(t0=at_local("05:15"), nightly_text=nightly_text, soc=soc, pre={ATTEMPT: str(int(at_local("00:30")))})
    d = n.dongle
    n.run_to("05:18")                                 # Home Assistant has been up for a few minutes (its start-up run of the note automation is over)
    d.active = True
    d.ever = True
    d.plan = {"window_end_epoch": int(at_local("05:30")), "target_soc": 100}
    d.plan_t = n.s.t
    d.window_end = int(at_local("05:30"))
    d.target = 100
    d.publish()
    n.s.settle()                                      # the note of the start is written by the automation now ...
    t_note = n.s.t - 3600 if variant != "stale" else n.s.t - 20 * 3600
    n.s.set(NOTE, f"v1;{int(t_note)};{note_soc0};100;{int(at_local('05:30'))}")      # ... and replaced by the one of the variant
    n.s.settle()
    if variant == "early":
        d.window_end = int(at_local("07:00"))
        n.s.set(NOTE, f"v1;{int(n.s.t - 3600)};{note_soc0};100;{int(at_local('07:00'))}")
        n.run_to("05:25")
        d.force_end("FORCED")
    elif variant in ("target", "target_unknown", "unread"):
        # a night planned to end at 07:00 whose battery meets the target of 100 at about 05:28: the dongle itself ends the lease then (R_END_TARGET_REACHED), 1 h 30 min before the planned end
        d.window_end = int(at_local("07:00"))
        n.s.set(NOTE, f"v1;{int(n.s.t - 3600)};{note_soc0};{-1 if variant == 'target_unknown' else 100};{int(at_local('07:00'))}")
        if variant == "unread":
            d.soc_unread = True
            d.publish()
    elif variant == "no_confirm":
        d.status_hold = "RESTORE BLOCKED - waiting"
    elif variant == "gap":
        d.link_down.append((at_local("05:25"), at_local("05:36")))
    elif variant == "stale":
        pass
    n.run_to("05:40")
    return n


n = end_world("normal")
res = n.result()
check("6.1 a lease that ends at its planned end and is confirmed restored: FINISHED, battery 62 to 100, put back (the dongle says so); one notice; the note is spent; no phone message",
      res.startswith("FINISHED 05:") and "Your inverter settings were put back (the dongle says so)." in res and "62% when it started" in res and n.st(NOTE) == "" and "ecco_gentle_night_outcome" in n.s.notifications and n.alerts() == [], f"{res!r}")
n.dongle.active = True
n.dongle.publish()
n.s.settle()
n.dongle.force_end("AGAIN")
n.run_to("05:46")
check("6.2 the end of a LATER lease (no note) says nothing: the note was spent, a leftover never describes another lease", n.result() == res and n.st(NOTE) == "", f"{n.result()!r}")
n = end_world("early")
res = n.result()
a = n.alerts()
note_ = str(n.s.notifications.get("ecco_gentle_night_outcome"))
check("6.3 a lease that ends 1 h 35 min before its planned end with the battery BELOW the target (about 82 of 100): ENDED EARLY, no reason invented (said in the notice), battery sentence in the stored result, ONE quiet INFO message",
      res.startswith("ENDED EARLY 05:2") and "before the planned end at 07:00" in res and "is at 8" in res and "% now (target 100%)." in res and res.endswith(".") and len(res) <= 250 and "does not know why" in note_ and "does not know why" not in res
      and len(a) == 1 and a[0]["level"] == "INFO" and "early" in a[0]["text"] and W.text_problems(a[0]["text"]) == [], f"{res!r} {note_!r} {a}")
n = end_world("target")
res = n.result()
check("6.3b GHA-1: a lease the DONGLE ends at the target (battery 97 to 100) 1 h 30 min before the planned end of 07:00: FINISHED, the battery reached its target, settings put back, NO ENDED EARLY, NO phone message, no 'does not know why'",
      res.startswith("FINISHED 05:2") and "the battery reached its target" in res and "ENDED EARLY" not in res and "is at 100% now (target 100%)." in res and "Your inverter settings were put back (the dongle says so)." in res
      and "does not know why" not in res and "does not know why" not in str(n.s.notifications.get("ecco_gentle_night_outcome")) and n.alerts() == [] and n.st(NOTE) == "" and n.clean(), f"{res!r} {n.alerts()}")
n = end_world("target_unknown")
res = n.result()
check("6.3c the same end with the target NOT KNOWN (the note says -1): ENDED EARLY stays (nothing is proven), the battery sentence has no target, one quiet INFO message", res.startswith("ENDED EARLY 05:2") and "is at 100% now." in res and "(target" not in res and len(n.alerts()) == 1, f"{res!r} {n.alerts()}")
n = end_world("unread")
res = n.result()
check("6.3d the same end with the battery percent UNREADABLE: ENDED EARLY stays and the text says the percent cannot be read, one quiet INFO message", res.startswith("ENDED EARLY 05:2") and res.endswith("The battery percent cannot be read now.") and len(n.alerts()) == 1, f"{res!r} {n.alerts()}")
n = end_world("no_confirm")
res = n.result()
a = n.alerts()
note_ = str(n.s.notifications.get("ecco_gentle_night_outcome"))
check("6.4 the dongle never says the settings were put back: the report says it could NOT confirm (it never claims a restore), points at the display and the Recovery panel (the notice), one quiet INFO message",
      res.startswith("ENDED 05:") and "could not confirm that your inverter settings were put back" in res and "put back (the dongle says so)" not in res and "Recovery panel" in note_ and len(a) == 1 and "could not confirm" in a[0]["text"], f"{res!r} {a}")
n = end_world("stale")
check("6.5 a note that is 20 hours old is a leftover: no report, no notice, no message, and the note is dropped", n.result() == "" and "ecco_gentle_night_outcome" not in n.s.notifications and n.alerts() == [] and n.st(NOTE) == "", f"{n.result()!r}")
n = end_world("gap")
res = n.result()
a = n.alerts()
check("6.6 a lease that ended while the link was down (it comes back as off): ENDED NOT SEEN, time and reason unknown and said so, the dongle's status read when the link is back, one quiet INFO message",
      res.startswith("ENDED NOT SEEN 05:3") and "could not see when or why" in res and len(a) == 1 and a[0]["level"] == "INFO", f"{res!r} {a}")
check("6.7 no template error and no warning of the model in the report worlds", n.clean(), clean_detail(n))

# GHA-7: every branch of the report, rendered from the REAL variable templates of the automation with three-digit percents, keeps its stored result inside 250 characters and ends it with a full stop
OUT_AUTO = next(a for a in DOC["automation"] if a["id"] == "ecco_gentle_night_outcome")
OUT_VARS = next(st["variables"] for st in OUT_AUTO["actions"] if isinstance(st, dict) and "variables" in st)
RW = Night(t0=at_local("05:15"))


def report_for(restored: bool, seen: bool, soc0: int, soc1, tgt: int, early_by_min: int, nightly_vars=None) -> dict:
    """Render the variables of ecco_gentle_night_outcome one after the other (the way Home Assistant does) for a note and a battery reading written into the model."""
    now = RW.s.t
    RW.s.states[NOTE] = (f"v1;{int(now - 3600)};{soc0};{tgt};{int(now + early_by_min * 60)}", {})
    RW.s.states[f"sensor.{D}_ecco_battery_soc"] = (str(soc1), {})
    ctx: dict = {"wait": {"completed": restored}, "trigger": {"from_state": {"state": "on" if seen else "unavailable"}}}
    for k, tp in (nightly_vars or OUT_VARS).items():
        ctx[k] = RW.s.render_native(tp, ctx) if isinstance(tp, str) else tp
    return ctx


WORST = [("FINISHED reached", dict(restored=True, seen=True, soc0=100, soc1=100, tgt=100, early_by_min=90), "FINISHED"),
         ("FINISHED planned", dict(restored=True, seen=True, soc0=100, soc1=99, tgt=100, early_by_min=5), "FINISHED"),
         ("ENDED EARLY", dict(restored=True, seen=True, soc0=100, soc1=99, tgt=100, early_by_min=90), "ENDED EARLY"),
         ("ENDED early, unconfirmed", dict(restored=False, seen=True, soc0=100, soc1=99, tgt=100, early_by_min=90), "ENDED 0"),
         ("ENDED reached, unconfirmed", dict(restored=False, seen=True, soc0=100, soc1=100, tgt=100, early_by_min=90), "ENDED 0"),
         ("ENDED NOT SEEN restored", dict(restored=True, seen=False, soc0=100, soc1=100, tgt=100, early_by_min=90), "ENDED NOT SEEN"),
         ("ENDED NOT SEEN unconfirmed", dict(restored=False, seen=False, soc0=100, soc1=100, tgt=100, early_by_min=90), "ENDED NOT SEEN"),
         ("ENDED EARLY, battery unreadable", dict(restored=True, seen=True, soc0=100, soc1="unavailable", tgt=100, early_by_min=90), "ENDED EARLY"),
         ("ENDED EARLY, target unknown", dict(restored=True, seen=True, soc0=100, soc1=100, tgt=-1, early_by_min=90), "ENDED EARLY")]
longest = 0
for label, kw, head in WORST:
    ctx = report_for(**kw)
    rt, rep = str(ctx["result_text"]), str(ctx["report"])
    longest = max(longest, len(rt))
    check(f"6.9 stored result of the branch '{label}': at most 250 characters, plain ASCII, no advice word, begins with {head!r}, ends with a full stop, and is the front part of the notice text",
          len(rt) <= 250 and rt.endswith(".") and rt.startswith(head) and W.text_problems(rt, 250) == [] and rep.startswith(rt) and len(rep) >= len(rt), f"{len(rt)} {rt!r}")
check("6.9b the longest stored result of all branches is at most 250 characters (measured)", longest <= 250, str(longest))
ctx = report_for(True, True, 62, 100, 100, 90)
check("6.9c the rules of GHA-1 in the variables: the battery at the target is REACHED and not early; below it, 90 minutes before the planned end, it is EARLY; target unknown or battery unreadable is never reached",
      ctx["reached"] is True and ctx["early"] is False and report_for(True, True, 62, 99, 100, 90)["early"] is True and report_for(True, True, 62, 100, -1, 90)["reached"] is False
      and report_for(True, True, 62, "unavailable", 100, 90)["reached"] is False and report_for(True, True, 62, 100, 100, 90)["reached"] is True, str({k: ctx[k] for k in ("reached", "early")}))

# a lease that nobody asked for (an owner test inside the window, before the schedule's own start time) writes no note
n = Night(t0=at_local("00:15"))
n.s.set("input_number.ecco_gentle_start_offset_min", "60.0")          # the schedule's own start is at 01:30; the owner starts one by hand at 00:45
n.run_to("00:45")
n.dongle.plan = {"window_end_epoch": int(at_local("05:30")), "target_soc": 100}
n.dongle.plan_t = n.s.t
n.dongle.window_end = int(at_local("05:30"))
n.dongle.active = True
n.dongle.ever = True
n.dongle.publish()
n.run_to("00:50")
check("6.8 a lease the nightly schedule did not ask for (no attempt of this window) writes no note", n.dongle.active and n.st(NOTE) == "" and n.st(ATTEMPT) == "", f"{n.st(NOTE)!r} {n.st(ATTEMPT)!r}")

# ======================================================================================================================================================
T.section("7 mutation: single changes of the new logic, each caught")


def run_mutant(label: str, old: str, new: str, scenario) -> None:
    assert NIGHTLY_TEXT.count(old) == 1, f"mutant {label}: the old text occurs {NIGHTLY_TEXT.count(old)} times"
    mutated = NIGHTLY_TEXT.replace(old, new)
    problems = scenario(mutated)
    check(f"7 mutant caught: {label}", bool(problems), "the scenario still passed with the mutant" if not problems else "")


def scn_tonight(text: str) -> list[str]:
    n = Night(t0=at_local("21:50", 0), nightly_text=text)
    n.run_to("22:00", 0)
    out = []
    if tonight(n)[0] != "READY":
        out.append("READY")
    n.dongle.r230 = 60
    n.dongle.publish()
    n.s.settle()
    s_, b_, _t = tonight(n)
    if "PLAN_INVALID" not in b_.split(","):
        out.append("PLAN_INVALID kept")
    n.dongle.r230 = 185
    n.dongle.publish()
    n.s.settle()
    n.s.states["input_datetime.ecco_nightly_ha_start"] = (LOCAL(n.s.t - 86400), {})
    n.s.refresh()
    if "HA_START_UNKNOWN" not in tonight(n)[1].split(","):
        out.append("HA_START_UNKNOWN")
    return out


def scn_idle(text: str) -> list[str]:
    n = Night(t0=at_local("05:35"), nightly_text=text)
    n.run_to("05:40")
    n.s.set("input_boolean.ecco_gentle_automation_enabled", "off")
    n.s.settle()
    return [] if tonight(n)[0] == "NOT_READY" else ["idle hides a lapse"]


def scn_outcome(variant: str):
    def run(text: str) -> list[str]:
        n = end_world(variant, text)
        res = n.result()
        out = []
        if variant == "no_confirm" and "could not confirm" not in res:
            out.append("restored claim")
        if variant == "stale" and res != "":
            out.append("stale note reported")
        if variant == "gap" and not res.startswith("ENDED NOT SEEN"):
            out.append("gap")
        if variant == "target" and not (res.startswith("FINISHED") and "the battery reached its target" in res and n.alerts() == []):
            out.append("a target end is not a good night")
        if variant == "target_unknown" and not res.startswith("ENDED EARLY"):
            out.append("an unknown target counts as reached")
        if variant == "early" and not (res.endswith(".") and "is at 8" in res and len(res) <= 250):
            out.append("stored result cut in the middle")
        if variant == "normal":
            n.dongle.active = True
            n.dongle.publish()
            n.s.settle()
            n.dongle.force_end("AGAIN")
            n.run_to("05:46")
            if n.result() != res or n.st(NOTE) != "":
                out.append("note not spent")
        return out
    return run


def scn_interrupted(text: str) -> list[str]:
    n = Night(t0=at_local("00:15"), ack_delay=20.0, nightly_text=text)
    n.run_to("00:30", sec=10)
    n.restart(down_s=120)
    n.run_to("00:45")
    return [] if n.result().startswith("SKIPPED INTERRUPTED") else ["interrupted"]


def scn_late(text: str) -> list[str]:
    n = Night(t0=at_local("00:15"), press_delay=100.0, nightly_text=text)
    n.run_to("00:42")
    return [] if "no second request was made" in n.result() else ["late start text"]


def scn_start_failed(text: str) -> list[str]:
    n = Night(t0=at_local("00:15"), press_delay=1e6, nightly_text=text)
    n.run_to("00:50")
    return [] if "cannot say that nothing changed" in n.result() else ["claim"]


def scn_note_scope(text: str) -> list[str]:
    n = Night(t0=at_local("00:15"), nightly_text=text)
    n.s.set("input_number.ecco_gentle_start_offset_min", "60.0")
    n.run_to("00:45")
    n.dongle.plan = {"window_end_epoch": int(at_local("05:30")), "target_soc": 100}
    n.dongle.plan_t = n.s.t
    n.dongle.window_end = int(at_local("05:30"))
    n.dongle.active = True
    n.dongle.publish()
    n.run_to("00:50")
    return [] if n.st(NOTE) == "" else ["note written"]


run_mutant("tonight: PLAN_INVALID is never dropped", "(t == 'PLAN_INVALID' and ((wok and c[5] == '0') or nogrid)", "(False and t == 'PLAN_INVALID' and ((wok and c[5] == '0') or nogrid)", scn_tonight)
run_mutant("tonight: PLAN_INVALID is dropped whatever the plan inputs say", " or nogrid) and (plan.startswith('BAD;WINDOW_UNDERIVABLE') or auto_gap)) -%}", " or nogrid)) -%}", scn_tonight)
run_mutant("tonight: the stale Home Assistant start record is not a blocker", "{%- if not cap_known -%}{%- set ns.l = ns.l + ['HA_START_UNKNOWN'] -%}{%- endif -%}", "", scn_tonight)
run_mutant("tonight: IDLE hides every other blocker", "{%- if nogrid and (ns.l | length) == 0 -%}IDLE", "{%- if nogrid -%}IDLE", scn_idle)
run_mutant("report: the settings are claimed put back without the dongle's word", "restored: \"{{ wait.completed }}\"", "restored: \"{{ true }}\"", scn_outcome("no_confirm"))
run_mutant("report: a note of any age is reported", "fresh: \"{{ (t0 | int(0)) > 0 and ((now_ts | float(0)) - (t0 | int(0))) >= 0 and ((now_ts | float(0)) - (t0 | int(0))) <= 32400 }}\"", "fresh: \"{{ true }}\"", scn_outcome("stale"))
run_mutant("report: the note is never spent", "          value: \"\"", "          value: \"{{ states('input_text.ecco_nightly_night_note') }}\"", scn_outcome("normal"))
run_mutant("report: an end nobody saw is not reported", "{%- if not seen -%}ENDED NOT SEEN", "{%- if false -%}ENDED NOT SEEN", scn_outcome("gap"))
run_mutant("nightly: an interrupted request is not told", "and (not already or interrupted) and", "and (not already) and", scn_interrupted)
run_mutant("nightly: a late first start is again called the second request", "{%- if is_state('binary_sensor.ecco_clock_dongle_gentle_charge_active', 'on') and retry_ok -%}STARTED - on the second request", "{%- if is_state('binary_sensor.ecco_clock_dongle_gentle_charge_active', 'on') -%}STARTED - on the second request", scn_late)
run_mutant("nightly: an unconfirmed START is again said to have changed nothing", "'; the start was not confirmed, so ECCO cannot say that nothing changed: look at the inverter display and the Gentle status' if reason == 'START_FAILED' else", "'; the start was not confirmed, so ECCO cannot say that nothing changed: look at the inverter display and the Gentle status' if False else", scn_start_failed)
run_mutant("note: a lease nobody asked for gets a note", "and states('input_text.ecco_nightly_last_attempt') == ((c[2] | int(0)) | string)\n             and (trigger.id", "and (trigger.id", scn_note_scope)

def evening(text: str, auto: bool = False) -> Night:
    n = Night(t0=at_local("21:50", 0), nightly_text=text, auto=auto, min_a=60, rate=9.0)
    n.run_to("22:00", 0)
    return n


def scn_auto_evening(text: str) -> list[str]:
    s_, b_, _t = tonight(evening(text, auto=True))
    return [] if (s_ == "READY" and b_ == "NONE") else ["auto evening after a restart not READY"]


def scn_auto_fault(text: str) -> list[str]:
    n = evening(text, auto=True)
    n.s.set("input_number.ecco_gentle_aim_buffer", "130.0")
    n.s.settle()
    s_, b_, _t = tonight(n)
    return [] if (s_ == "NOT_READY" and "PLAN_INVALID" in b_.split(",")) else ["a real Auto fault is hidden"]


def scn_auto_inputs_bad(text: str) -> list[str]:
    n = evening(text, auto=True)
    n.s.states["sensor.ecco_gentle_auto_inputs"] = ("BAD;SOC_UNKNOWN;the battery SOC cannot be read", {})
    core, _t = tonight_for(n, WIN(), text)
    return [] if (core.startswith("NOT_READY|") and "PLAN_INVALID" in core.split("|")[1].split(",")) else ["Auto inputs fault is hidden"]


def scn_manual_request(text: str) -> list[str]:
    n = evening(text, auto=True)
    n.s.set("input_select.ecco_gentle_mode", "Manual")
    n.s.set("input_number.ecco_gentle_request_manual", "123.0")
    n.s.settle()
    s_, b_, _t = tonight(n)
    return [] if (s_ == "NOT_READY" and "PLAN_INVALID" in b_.split(",")) else ["a Manual request fault is hidden"]


def scn_lease_open(text: str) -> list[str]:
    n = evening(text)
    n.s.set(f"binary_sensor.{D}_free_power_active", "on")
    n.s.settle()
    s_, b_, _t = tonight(n)
    return [] if (s_ == "NOT_READY" and "LEASE_OPEN" in b_.split(",")) else ["open lease not read"]


def scn_script_busy(text: str) -> list[str]:
    n = evening(text)
    n.s.set("script.ecco_gentle_charge_start_guarded", "unavailable")
    n.s.settle()
    s_, b_, _t = tonight(n)
    return [] if (s_ == "NOT_READY" and "START_SCRIPT_UNAVAILABLE" in b_.split(",")) else ["start script not read"]


def scn_asked_clean(text: str) -> list[str]:
    n = evening(text)
    n.s.states[ATTEMPT] = (str(int(at_local("00:30"))), {})
    n.s.set(f"binary_sensor.{D}_free_power_active", "on")
    n.s.set(f"binary_sensor.{D}_gentle_charge_operator_needed", "on")        # GHA-R3-3: an operator decision as well; an attempted window lists neither word
    core, _t = tonight_for(n, WIN(), text)
    return [] if core.startswith("ASKED|NONE|") else ["an attempted window lists a lease or a decision"]


def scn_passing_text(text: str) -> list[str]:
    n = evening(text)
    n.s.set(f"binary_sensor.{D}_ecco_import_data_trusted", "off")
    n.s.settle()
    return [] if "can clear by itself" in tonight(n)[2] else ["no word on a passing blocker"]


def scn_decision(text: str) -> list[str]:
    """GHA-8: an operator decision is DECISION_OPEN (the owner decides, never 'clears by itself'); GHA-R3-1: a kept snapshot with no operator decision is LEASE_OPEN (the dongle retries it, the sentence says it can
    clear by itself) and a kept snapshot WITH a decision is a decision only; a snapshot of a running lease is the lease; an unreadable flag is not a decision."""
    out = []
    n = evening(text)
    n.s.set(f"binary_sensor.{D}_gentle_charge_operator_needed", "on")
    n.s.settle()
    s_, b_, t_ = tonight(n)
    if not (s_ == "NOT_READY" and "DECISION_OPEN" in b_.split(",")):
        out.append("operator decision not named")
    if "clear by itself" in t_:
        out.append("an operator decision is said to clear by itself")
    if "decide or act" not in t_:
        out.append("the owner is not told to decide or act")
    n.s.set(f"binary_sensor.{D}_gentle_charge_operator_needed", "unavailable")
    n.s.settle()
    s_, b_, t_ = tonight(n)
    if "DECISION_OPEN" in b_.split(",") or "LEASE_OPEN" not in b_.split(","):
        out.append("an unreadable operator flag is read as a decision")
    n.s.set(f"binary_sensor.{D}_gentle_charge_operator_needed", "off")
    n.s.set(f"binary_sensor.{D}_gentle_charge_snapshot_valid", "on")
    n.s.settle()
    s_, b_, t_ = tonight(n)
    if not (s_ == "NOT_READY" and "LEASE_OPEN" in b_.split(",") and "DECISION_OPEN" not in b_.split(",")):
        out.append("a kept snapshot with no operator decision is not read as an open lease")
    if "can clear by itself" not in t_ or "waiting for your decision" in t_ or "decide or act" in t_:
        out.append("a kept snapshot with no operator decision is told to the owner as a decision")
    n.s.set(f"binary_sensor.{D}_gentle_charge_operator_needed", "on")
    n.s.settle()
    s_, b_, t_ = tonight(n)
    if not (s_ == "NOT_READY" and "DECISION_OPEN" in b_.split(",") and "LEASE_OPEN" not in b_.split(",")):
        out.append("a kept snapshot WITH an operator decision is not a decision only")
    n.s.set(f"binary_sensor.{D}_gentle_charge_operator_needed", "off")
    n.s.set(f"binary_sensor.{D}_gentle_charge_active", "on")
    n.s.settle()
    s_, b_, t_ = tonight(n)
    if "DECISION_OPEN" in b_.split(",") or "LEASE_OPEN" not in b_.split(","):
        out.append("a snapshot of a running lease is read as a decision")
    return out


run_mutant("tonight: Auto mode after a restart is read as a fault (GHA-4)", "(plan.startswith('BAD;WINDOW_UNDERIVABLE') or auto_gap)", "(plan.startswith('BAD;WINDOW_UNDERIVABLE'))", scn_auto_evening)
run_mutant("tonight: the Auto exception ignores the import ceiling and the aim buffer", "and im >= 3000 and im <= 11000 and bf >= 0 and bf <= 120 -%}", "-%}", scn_auto_fault)
run_mutant("tonight: the Auto exception ignores the Auto inputs", " and states('sensor.ecco_gentle_auto_inputs').startswith('BAD;WINDOW_UNDERIVABLE')", "", scn_auto_inputs_bad)
run_mutant("tonight: the Auto exception also applies in Manual mode", "is_state('input_select.ecco_gentle_mode', 'Auto') and plan.startswith('BAD;REQUEST_INVALID')", "plan.startswith('BAD;REQUEST_INVALID')", scn_manual_request)
run_mutant("tonight: an open lease is not read (GHA-6)", "{%- if not already and lease_open -%}", "{%- if False -%}", scn_lease_open)
run_mutant("tonight: the guarded start script is not read (GHA-6)", "{%- if not already and not is_state('script.ecco_gentle_charge_start_guarded', 'off') -%}", "{%- if False -%}", scn_script_busy)
run_mutant("tonight: an attempted window lists the open lease too (GHA-6)", "{%- if not already and lease_open -%}", "{%- if lease_open -%}", scn_asked_clean)
run_mutant("tonight: an attempted window lists the operator decision too (GHA-R3-3)", "{%- if not already and decision_open -%}", "{%- if decision_open -%}", scn_asked_clean)
run_mutant("tonight: no word on a blocker that passes by itself (GHA-5)", "if ns.p > 0 else ''", "if False else ''", scn_passing_text)
run_mutant("tonight: an operator decision is listed as an open lease that clears by itself (GHA-8)", "{%- set ns.l = ns.l + ['DECISION_OPEN'] -%}", "{%- set ns.l = ns.l + ['LEASE_OPEN'] -%}", scn_decision)
run_mutant("tonight: DECISION_OPEN is in the list of blockers that pass by themselves (GHA-8)", "'LEASE_OPEN', 'START_SCRIPT_UNAVAILABLE'] -%}", "'LEASE_OPEN', 'START_SCRIPT_UNAVAILABLE', 'DECISION_OPEN'] -%}", scn_decision)
run_mutant("tonight: the owner is not told to decide or act (GHA-8)", "if ns.d > 0 else ''", "if False else ''", scn_decision)
run_mutant("tonight: a kept snapshot with no operator decision is told as a decision for the owner (GHA-R3-1, the old rule)", "{%- set decision_open = need == 'on' -%}", "{%- set decision_open = need == 'on' or (snap == 'on' and busy.n == 0) -%}", scn_decision)
run_mutant("tonight: a kept snapshot with no operator decision is not read at all (GHA-R3-1)", " or snap not in ['on', 'off'] or (snap == 'on' and need != 'on') -%}", " or snap not in ['on', 'off'] -%}", scn_decision)
run_mutant("tonight: a kept snapshot WITH an operator decision is also read as an open lease (GHA-R3-1)", " or snap not in ['on', 'off'] or (snap == 'on' and need != 'on') -%}", " or snap not in ['on', 'off'] or snap == 'on' -%}", scn_decision)
run_mutant("tonight: the snapshot of a running lease is read as a decision (GHA-8)", "{%- set decision_open = need == 'on' -%}", "{%- set decision_open = need == 'on' or snap == 'on' -%}", scn_decision)
run_mutant("tonight: an unreadable operator flag is read as a decision (GHA-8)", "{%- set decision_open = need == 'on' -%}", "{%- set decision_open = need != 'off' -%}", scn_decision)


def scn_restore_words(text: str) -> list[str]:
    n = evening(text)
    n.s.set(f"sensor.{D}_ecco_recovery_mode", "PROTECT_ONLY")
    n.s.settle()
    s_, b_, t_ = tonight(n)
    return [] if (s_ == "NOT_READY" and "RESTORE_MODE_NOT_FULL" in b_.split(",") and "press Set recovery mode FULL in the Recovery panel" in t_) else ["the owner is not told what to do about the recovery mode"]


run_mutant("tonight: the restore mode token has no words for the owner (RESTORE_MODE_NOT_FULL)", "the dongle recovery mode is not FULL, or cannot be read (press Set recovery mode FULL in the Recovery panel)", "restore mode", scn_restore_words)
# R3 (DASH-R3): the pending text and its cleanup
ASKED_BLOCK = """      - action: input_text.set_value
        target:
          entity_id: input_text.ecco_nightly_last_result
        data:
          value: "{{ ('ASKED ' ~ (as_timestamp(now()) | timestamp_custom('%H:%M')) ~ ' - ECCO is checking the Gentle start for tonight now, so the text of an earlier night is no longer current. If this text stays, the check did not finish and nothing was asked of the dongle.')[:250] }}"
"""
ATTEMPT_BLOCK = """      - action: input_text.set_value
        target:
          entity_id: input_text.ecco_nightly_last_attempt
        data:
          value: "{{ window_start | string }}"
"""
run_mutant("pending: the text ASKED is written AFTER the attempt, not before", ASKED_BLOCK + ATTEMPT_BLOCK, ATTEMPT_BLOCK + ASKED_BLOCK, scn_pending_order)
run_mutant("pending: the pending text starts with another word", "{{ ('ASKED ' ~ (as_timestamp(now())", "{{ ('STARTED ' ~ (as_timestamp(now())", scn_pending_order)
run_mutant("pending: an ASKED with the attempt recorded is not told as interrupted", "(states('input_text.ecco_nightly_last_result').startswith('ASKED') or states('input_text.ecco_nightly_last_result').startswith('REQUESTING')", "(states('input_text.ecco_nightly_last_result').startswith('REQUESTING')", scn_pending_restart)
run_mutant("cleanup: never writes", "states('input_text.ecco_nightly_last_result').startswith('ASKED') and (state_attr('automation.ecco_gentle_nightly_start'", "states('input_text.ecco_nightly_last_result').startswith('NEVER') and (state_attr('automation.ecco_gentle_nightly_start'", scn_pending_stale)
run_mutant("cleanup: writes while the nightly start is running", "'current') | int(0)) == 0 }}", "'current') | int(0)) >= 0 }}", scn_pending_running)
run_mutant("cleanup: acts after one minute (before the missed-night automation had its turn)", "      - delay:\n          seconds: 1800\n", "      - delay:\n          seconds: 60\n", scn_pending_restart)
run_mutant("cleanup: acts after one minute (a stale text is cleaned too early)", "      - delay:\n          seconds: 1800\n", "      - delay:\n          seconds: 60\n", scn_pending_stale)
run_mutant("cleanup: the text states a cause it has not read (GHA-R3-2, the old words: Home Assistant stopped while the check was under way)", "SKIPPED INTERRUPTED - the check for the Gentle charge{{ (' of ' ~ asked_at) if asked_at else '' }} did not finish (Home Assistant may have restarted), so",
           "SKIPPED INTERRUPTED - Home Assistant stopped while the check for the Gentle charge{{ (' of ' ~ asked_at) if asked_at else '' }} was under way, so", scn_pending_stale)
run_mutant("cleanup: no change-of-text trigger (a text that appears and stays without a restart is never cleaned)", "      - trigger: state\n        entity_id: input_text.ecco_nightly_last_result\n        id: changed\n", "", scn_pending_nostart)
run_mutant("cleanup: no Home Assistant start trigger (a stale text after a restart is never cleaned)", "      - trigger: homeassistant\n        event: start\n        id: start\n", "", scn_pending_stale)
run_mutant("report: a battery at the target is still called an early end (GHA-1, the target test removed)", "early: \"{{ seen and not reached and (we", "early: \"{{ seen and (we", scn_outcome("target"))
run_mutant("report: a reached end is said to be an end as planned", "{%- elif restored and reached -%}FINISHED", "{%- elif False -%}FINISHED", scn_outcome("target"))
run_mutant("report: an unknown target counts as reached", "and (tgt | int(-1)) >= 1 and (soc1 | float(-1)) >= (tgt | int(-1)) }}", "and (soc1 | float(-1)) >= (tgt | int(-1)) }}", scn_outcome("target_unknown"))
run_mutant("report: the stored result is the whole long notice, cut at 250 (GHA-7)", "value: \"{{ result_text[:250] }}\"", "value: \"{{ (report | trim)[:250] }}\"", scn_outcome("early"))

# ======================================================================================================================================================
T.section("8 the readiness-lost phone warning outside the window and in the night (ecco_alerts.yaml carries the corrected line since the merge of the defects lane, pull request 95)")
# Pull request 95 (26 Dec 2026): the corrected line is IN ecco_alerts.yaml, so check 8.0 pins it (the new line only) and the old line and the first proposal are used as in-memory copies of the alert file,
# which keeps proving that the cases would fail without the correction (the checks 8.1, 8.4, 8.5 and 8.6b below). The defects lane added one clause to the line of INTERFACE.md section 2.5 (DEF-R3V-1: the
# supervised Free Power or Dump day stays quiet: a lease flag on, tonight NOT_READY and every listed blocker in a named allow list). P95HA-1/2 (review of pull request 95): the first form of that clause needed LEASE_OPEN
# as the ONLY blocker, which cannot hold in the real house, so it was reworked; section 8.8 and on of this suite prove it with the REAL tonight and readiness templates (a Free Power or Dump lease as the dongle shows it),
# and section 15 of test_ecco_alert_path.py drives the clause itself with hand-written lists and a mutant for every part.
OLD_ALERT = "state: \"{{ is_state('input_boolean.ecco_gentle_unattended_allowed', 'on') and states('sensor.ecco_readiness_gentle') != 'UNATTENDED_READY' }}\""
# GHA-3: the FIRST proposal (tonight not READY or IDLE) is not enough: while the lease holds register 230 below normal the firmware live match reads OFF and the readiness is NOT_READY, and tonight then
# reads ASKED (this window was attempted), which that line does not exclude. The corrected line also leaves a RUNNING Gentle lease alone (the lease flag of the dongle).
NEW_ALERT_V1 = "state: \"{{ is_state('input_boolean.ecco_gentle_unattended_allowed', 'on') and states('sensor.ecco_readiness_gentle') != 'UNATTENDED_READY' and states('sensor.ecco_gentle_tonight') not in ['READY', 'IDLE'] }}\""
NEW_ALERT_BODY = ("{%- set tl = (state_attr('sensor.ecco_gentle_tonight', 'blockers') | string).split(',') -%}{%- set fp = is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'on') -%}"
                  "{%- set dg = is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'on') -%}"
                  "{%- set pi = states('sensor.ecco_gentle_plan_inputs') -%}"
                  "{%- set regs_ok = is_number(states('sensor.ecco_clock_dongle_ecco_grid_charge_current')) and (states('sensor.ecco_clock_dongle_ecco_battery_max_charge') | float(-1)) >= 60 and (states('sensor.ecco_clock_dongle_ecco_battery_max_charge') | float(-1)) <= 400 -%}"
                  "{%- set lim_ok = is_number(states('number.ecco_clock_dongle_gentle_charge_maximum_current')) and is_number(states('number.ecco_clock_dongle_gentle_charge_minimum_current')) and is_number(states('input_number.ecco_gentle_aim_buffer')) -%}"
                  "{%- set imp_ok = (states('input_number.ecco_gentle_import_ceiling') | float(-1)) >= 3000 and (states('input_number.ecco_gentle_import_ceiling') | float(-1)) <= 11000 -%}"
                  "{%- set room_ok = is_number(states('sensor.ecco_readiness_start_headroom')) and is_number(states('input_number.ecco_gentle_floor')) -%}"
                  "{%- set fp_plan = fp and (regs_ok and lim_ok and imp_ok and (pi.startswith('BAD;ORIGINAL_INVALID;') or pi.startswith('BAD;WINDOW_TOO_FAR;') or pi.startswith('BAD;WINDOW_ENDING;'))) -%}"
                  "{%- set okl = ['LEASE_OPEN', 'URM_NOT_READY', 'LIVE_NOT_MATCH', 'START_TIME_PASSED'] + (['WINDOW_TOO_LONG'] if fp else []) + (['NO_HEADROOM'] if (fp and room_ok) else []) + (['PLAN_INVALID'] if fp_plan else []) -%}"
                  "{%- set gentle_off = is_state('binary_sensor.ecco_clock_dongle_gentle_charge_active', 'off') and is_state('binary_sensor.ecco_clock_dongle_gentle_charge_operation_in_progress', 'off') and is_state('binary_sensor.ecco_clock_dongle_gentle_charge_operator_needed', 'off') and is_state('binary_sensor.ecco_clock_dongle_gentle_charge_snapshot_valid', 'off') -%}"
                  "{%- set one_lease = (fp and is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'off')) or (dg and is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off')) -%}"
                  "{%- set supervised = gentle_off and one_lease and states('sensor.ecco_gentle_tonight') == 'NOT_READY' and (tl | reject('in', okl) | list | length) == 0 -%}"
                  "{%- set busy_quiet = tl == ['NO_HEADROOM'] and room_ok and gentle_off and is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off') "
                  "and is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'off') and states('sensor.ecco_gentle_tonight') == 'NOT_READY' -%}"
                  "{{ is_state('input_boolean.ecco_gentle_unattended_allowed', 'on') and states('sensor.ecco_readiness_gentle') != 'UNATTENDED_READY' "
                  "and states('sensor.ecco_gentle_tonight') not in ['READY', 'IDLE'] and not is_state('binary_sensor.ecco_clock_dongle_gentle_charge_active', 'on') and not supervised and not busy_quiet }}")
NEW_ALERT = "state: \"" + NEW_ALERT_BODY + "\""
check("8.0 the corrected readiness-lost line is in ecco_alerts.yaml exactly once, and neither the old line nor the first proposal is (the new line only)",
      ALERTS_TEXT.count(NEW_ALERT) == 1 and ALERTS_TEXT.count(OLD_ALERT) == 0 and ALERTS_TEXT.count(NEW_ALERT_V1) == 0, f"{ALERTS_TEXT.count(NEW_ALERT)} {ALERTS_TEXT.count(OLD_ALERT)} {ALERTS_TEXT.count(NEW_ALERT_V1)}")
# in-memory copies of the alert file with the line as it was before the correction (the old line) and as the first proposal had it: the file on disk is never changed
OLD_COPY = ALERTS_TEXT.replace(NEW_ALERT, OLD_ALERT)
V1_COPY = ALERTS_TEXT.replace(NEW_ALERT, NEW_ALERT_V1)
check("8.0b the two in-memory copies differ from the file in that one line and nowhere else", OLD_COPY != ALERTS_TEXT and V1_COPY != ALERTS_TEXT and OLD_COPY.count(OLD_ALERT) == 1 and V1_COPY.count(NEW_ALERT_V1) == 1
      and len(OLD_COPY.splitlines()) == len(ALERTS_TEXT.splitlines()) == len(V1_COPY.splitlines()), "")


def readiness_lost(alerts_text: str | None, edit=None) -> tuple[list[dict], str, str]:
    t0 = at_local("05:25")
    # the alert package decides ecco_alert_path_ready itself: the owner's drill is recorded a day ago, so nothing but the window is wrong
    n = Night(t0=t0, extra_packages=("ecco_alerts",), alerts_text=alerts_text, pre={"input_boolean.ecco_alert_drill_recorded": "on", "input_datetime.ecco_alert_drill_passed_at": LOCAL(t0 - 86400)})
    if edit:
        edit(n)
    n.run_to("05:50")
    return n.alerts("ALR_READINESS_LOST"), n.st("sensor.ecco_readiness_gentle"), n.st("sensor.ecco_gentle_tonight")


got, rd_, tn_ = readiness_lost(OLD_COPY)
print(f"  NOTE     the alert file with the OLD line (in memory) at 05:50 (the window ended at 05:30, unattended allowed, nothing wrong): readiness {rd_}, tonight {tn_}, ALR_READINESS_LOST events {len(got)}")
check("8.1 the old line (in-memory copy of ecco_alerts.yaml) gives the owner ALR_READINESS_LOST every day 10 minutes after the window ends: the cases below can tell the corrected line from it", len(got) >= 1 and rd_ == "NOT_READY", f"{rd_} {tn_} {got[:1]}")
FIXED = ALERTS_TEXT
got2, rd2, tn2 = readiness_lost(FIXED)
check("8.2 with the one-line fix (not lost while tonight reads READY or IDLE) the daily message is gone", got2 == [] and tn2 in ("READY", "IDLE"), f"{rd2} {tn2} {got2[:1]}")
got3, rd3, tn3 = readiness_lost(FIXED, edit=lambda w: w.s.set("input_boolean.ecco_gentle_automation_enabled", "off"))
check("8.3 and the real lapse is still told: with the fix, the automation switch off while unattended is allowed raises it", len(got3) == 1 and "AUTOMATION_DISABLED" in got3[0]["text"], f"{rd3} {tn3} {got3[:1]}")


def whole_night_alerts(alerts_text: str | None, lapse_at: str | None = None) -> Night:
    """A whole unattended night 23:55 to 05:50 with the REAL alert package loaded; the owner's alert drill is recorded a day ago, so nothing is wrong. `lapse_at`: the automation switch is turned off then.
    n.probe holds what the world looks like at 02:30, while the lease still runs (it ends at about 02:37 when the battery meets the target)."""
    t0 = at_local("23:55", 0)
    n = Night(t0=t0, delay=1.0, extra_packages=("ecco_alerts",), alerts_text=alerts_text, pre={"input_boolean.ecco_alert_drill_recorded": "on", "input_datetime.ecco_alert_drill_passed_at": LOCAL(t0 - 86400)})
    n.run_to("02:30")
    n.probe = {"active": n.dongle.active, "readiness": n.st("sensor.ecco_readiness_gentle"), "blockers": n.s.states["sensor.ecco_readiness_gentle"][1].get("unattended_blockers", ""),
               "tonight": n.st("sensor.ecco_gentle_tonight"), "lost": len(n.alerts("ALR_READINESS_LOST"))}
    if lapse_at:
        n.run_to(lapse_at)
        n.s.set("input_boolean.ecco_gentle_automation_enabled", "off")
    n.run_to("05:50")
    return n


WN_OLD = whole_night_alerts(OLD_COPY)
lost_old = WN_OLD.alerts("ALR_READINESS_LOST")
pr = WN_OLD.probe
check("8.4 GHA-3 facts in the model: at 02:30 the lease runs with register 230 below normal, so the readiness reads NOT_READY (LIVE_NOT_MATCH and URM_NOT_READY) and tonight reads ASKED (this night was attempted)",
      pr["active"] and pr["readiness"] == "NOT_READY" and "LIVE_NOT_MATCH" in pr["blockers"].split(",") and "URM_NOT_READY" in pr["blockers"].split(",") and pr["tonight"] == "ASKED", str(pr))
WN_V1 = whole_night_alerts(V1_COPY)
check("8.5 GHA-3 finding: the FIRST proposed line (in-memory copy) still raises ALR_READINESS_LOST in the middle of an ordinary unattended night (at 02:30 the lease still runs and the message is already out): it does not exclude ASKED",
      WN_V1.probe["lost"] >= 1, str(WN_V1.probe))
WN_FIX = whole_night_alerts(FIXED)
lost_fix = WN_FIX.alerts("ALR_READINESS_LOST")
check("8.6 GHA-3: with the corrected line (not while a Gentle lease is running) a WHOLE unattended night 23:55 to 05:50 raises NO ALR_READINESS_LOST (not at 02:30 and not later), and the night itself is normal (one start, ended at the target, FINISHED, no other message)",
      lost_fix == [] and WN_FIX.probe["lost"] == 0 and len(WN_FIX.dongle.presses) == 1 and WN_FIX.result().startswith("FINISHED") and WN_FIX.alerts() == [] and WN_FIX.clean(), f"{lost_fix[:1]} {WN_FIX.result()!r} {clean_detail(WN_FIX)}")
check("8.6b and the old line (in-memory copy, no fix) raises it in the same night, so the test can tell the two apart", len(lost_old) >= 1, f"{len(lost_old)}")
WN_LAPSE = whole_night_alerts(FIXED, lapse_at="04:50")
lost_lapse = WN_LAPSE.alerts("ALR_READINESS_LOST")
check("8.7 GHA-3: and a REAL lapse after the lease (the automation switch turned off at 04:50 while unattended is allowed) is still told, once, naming it", len(lost_lapse) == 1 and "AUTOMATION_DISABLED" in lost_lapse[0]["text"], f"{len(lost_lapse)} {lost_lapse[:1]}")

# ------------------------------------------------------------------------------------------------------------------------------------------------------
# 8.8 P95HA-1/2 and P95T-1/2/3/6 (reviews of pull request 95): a supervised FREE POWER or DUMP TO GRID day with the REAL tonight and readiness templates. The lease is shown as the dongle shows it (Dongle.lease_kind: the flags of the
# lease on, the firmware live match and the recovery manager off, for Free Power all six TOU slots Grid at 100, and, since the second review, the NUMBERS of a real lease: register 230 = round(charge power / 51), the import estimate
# = house load plus the charge, the battery power and the solar power; see Dongle.publish). The first form of the quiet clause needed LEASE_OPEN as the ONLY tonight blocker; the real list is longer, so it warned 10 minutes into every
# lease (reviewer probe, lease.log). The second form still warned on a real Free Power day, because this model had left register 230 at 185 A and the import at 500 W, so it never saw PLAN_INVALID or NO_HEADROOM. The lists below are what
# the real templates give: asserted here, and used as the hand-written lists of section 15 of test_ecco_alert_path.py.
# WHAT THE WORD LEASE_OPEN COVERS (P95T-6): the tonight record lists it when a Gentle, Free Power or Dump charge is open, OR one of the six start-refusal flags cannot be read, OR a Gentle restore is still owed (the Gentle snapshot flag on with
# no operator decision). The quiet clause therefore also needs the four Gentle flags (active, operation in progress, operator needed, snapshot valid) to read OFF, or a Free Power or Dump flag would hide an unreadable Gentle flag and a restore still owed until the lease ended; and (P95R2-3, P95R2-4) exactly ONE of the Free Power and Dump flags reads ON while the other reads OFF.
HOUSE_TOU = [("00:30", "Grid", "100"), ("05:30", "None", "0"), ("12:00", "None", "0"), ("15:15", "None", "0"), ("22:00", "None", "0"), ("00:25", "None", "0")]
FP_FLAG = f"binary_sensor.{D}_free_power_active"
DG_FLAG = f"binary_sensor.{D}_dump_to_grid_active"
NEED_FLAG = f"binary_sensor.{D}_gentle_charge_operator_needed"
SNAP_FLAG = f"binary_sensor.{D}_gentle_charge_snapshot_valid"
# key: lease kind, TOU rows of the model (None: the default table), clock start, lease start, check time, charge (or export) power in W, solar power in W, the plan inputs prefix the real template reads during the lease,
# and the blockers the real tonight record lists during the lease. Register 230 of a Free Power lease is round(power / 51): 59 A at 3 kW, 157 A at 8 kW (the work order says 156: 8000 / 51 is 156.9, which rounds to 157), 125 A at 6375 W.
LEASE_DAYS = {
    "fp3_evening": dict(kind="free_power", tou=None, a="16:30", b="16:50", c="17:10", power=3000, solar=0, plan="BAD;ORIGINAL_INVALID;", want={"URM_NOT_READY", "LIVE_NOT_MATCH", "START_TIME_PASSED", "LEASE_OPEN", "PLAN_INVALID"}),
    "fp8_evening": dict(kind="free_power", tou=None, a="16:30", b="16:50", c="17:10", power=8000, solar=0, plan="BAD;ORIGINAL_INVALID;", want={"URM_NOT_READY", "LIVE_NOT_MATCH", "START_TIME_PASSED", "LEASE_OPEN", "PLAN_INVALID"}),
    "fp3_midday": dict(kind="free_power", tou=HOUSE_TOU, a="11:00", b="11:20", c="11:40", power=3000, solar=1500, plan="BAD;ORIGINAL_INVALID;", want={"URM_NOT_READY", "LIVE_NOT_MATCH", "START_TIME_PASSED", "LEASE_OPEN", "PLAN_INVALID", "WINDOW_TOO_LONG"}),
    "fp8_midday": dict(kind="free_power", tou=HOUSE_TOU, a="11:00", b="11:20", c="11:40", power=8000, solar=1500, plan="BAD;ORIGINAL_INVALID;", want={"URM_NOT_READY", "LIVE_NOT_MATCH", "START_TIME_PASSED", "LEASE_OPEN", "PLAN_INVALID", "WINDOW_TOO_LONG", "NO_HEADROOM"}),
    "fp_early": dict(kind="free_power", tou=HOUSE_TOU, a="05:35", b="05:50", c="06:15", power=6375, solar=0, plan="BAD;WINDOW_TOO_FAR;", want={"URM_NOT_READY", "LIVE_NOT_MATCH", "START_TIME_PASSED", "LEASE_OPEN", "PLAN_INVALID", "WINDOW_TOO_LONG"}),
    "fp_end": dict(kind="free_power", tou=HOUSE_TOU, a="11:30", b="11:40", c="11:59", power=6375, solar=0, plan="BAD;WINDOW_ENDING;", want={"URM_NOT_READY", "LIVE_NOT_MATCH", "START_TIME_PASSED", "LEASE_OPEN", "PLAN_INVALID", "WINDOW_TOO_LONG"}),
    "dump_evening": dict(kind="dump_to_grid", tou=None, a="16:30", b="16:50", c="17:10", power=3000, solar=0, plan="BAD;WINDOW_UNDERIVABLE;", want={"URM_NOT_READY", "LIVE_NOT_MATCH", "LEASE_OPEN"}),
    "dump_midday": dict(kind="dump_to_grid", tou=HOUSE_TOU, a="11:00", b="11:20", c="11:40", power=3000, solar=1500, plan="BAD;WINDOW_UNDERIVABLE;", want={"URM_NOT_READY", "LIVE_NOT_MATCH"}),
}


def lease_day(key: str, alerts_text: str | None = None, lapse=None, mode: str = "FULL", after=None) -> dict:
    """The day `key` with the REAL packages: 20 minutes of lease after a quiet start. `lapse(n)` is applied at the start of the lease.
    after=(fn, "HH:MM"): P95R2-5, once the 20 minutes are read fn(n) is applied (the lease ends) and the day runs to HH:MM; the raises of that tail are in `lost_after`."""
    d_ = LEASE_DAYS[key]
    t0 = at_local(d_["a"])
    kw = {"tou": d_["tou"]} if d_["tou"] else {}
    pre = {"input_boolean.ecco_alert_drill_recorded": "on", "input_datetime.ecco_alert_drill_passed_at": LOCAL(t0 - 86400), "sensor.ecco_pv_power": str(d_["solar"])}
    n = Night(t0=t0, extra_packages=("ecco_alerts",), alerts_text=alerts_text, recovery_mode=mode, pre=pre, **kw)
    n.run_to(d_["b"])
    before = (n.st("sensor.ecco_gentle_tonight"), len(n.alerts("ALR_READINESS_LOST")))
    n.dongle.lease_kind = d_["kind"]
    n.dongle.lease_w, n.dongle.solar_w = d_["power"], d_["solar"]
    if lapse:
        lapse(n)
    n.run_to(d_["c"])
    tn = n.s.states.get("sensor.ecco_gentle_tonight", ("", {}))
    out = {"before": before, "tonight": tn[0], "blockers": set(str(tn[1].get("blockers", "")).split(",")), "lost": n.alerts("ALR_READINESS_LOST"), "live": n.st("binary_sensor.ecco_readiness_live_match"),
            "flag": n.st(FP_FLAG if d_["kind"] == "free_power" else DG_FLAG), "clean": n.clean(), "plan": n.st("sensor.ecco_gentle_plan_inputs"), "r230": n.st(f"sensor.{D}_ecco_grid_charge_current"),
            "import": n.st(f"sensor.{D}_ecco_gate_import_estimate_w"), "headroom": n.st("sensor.ecco_readiness_start_headroom"), "request": n.st("sensor.ecco_gentle_request_current")}
    if after:
        after[0](n)
        n.run_to(after[1])
        out["lost_after"] = n.alerts("ALR_READINESS_LOST")
        out["tonight_after"] = n.st("sensor.ecco_gentle_tonight")
    return out


def lapse_automation(n: Night) -> None:
    n.s.set("input_boolean.ecco_gentle_automation_enabled", "off")


def lapse_mode(n: Night) -> None:
    n.dongle.recovery_mode = "PROTECT_ONLY"


def lapse_drill(n: Night) -> None:
    n.s.set("input_boolean.ecco_alert_drill_recorded", "off")


def lapse_latch(n: Night) -> None:
    n.dongle.latch = True


def lapse_import(n: Night) -> None:
    n.dongle.house_w = 12000                      # a real import problem: the house itself draws 12 kW (a Dump of 3 kW still leaves 9 kW of import)


def lapse_register(n: Night) -> None:
    n.dongle.r230 = 157                           # register 230 is not a multiple of 5 A while a Dump runs: the plan inputs read BAD;ORIGINAL_INVALID and no Dump causes that


def lapse_config(n: Night) -> None:
    n.dongle.cfg_frozen = True                    # the dongle configuration stops updating: the plan inputs read BAD;CONFIG_STALE, a plan fault the lease does not cause
    n.s.set(f"sensor.{D}_last_configuration_update", LOCAL(n.s.t - 900))


def lapse_floor(n: Night) -> None:
    n.s.set("input_number.ecco_gentle_floor", "7")      # the floor is not a multiple of 5 A: BAD;FLOOR_INVALID (behind a valid register 230)


def lapse_need_unreadable(n: Night) -> None:
    n.dongle.overrides[NEED_FLAG] = "unavailable"


def lapse_snap_owed(n: Night) -> None:
    n.dongle.overrides[SNAP_FLAG] = "on"          # a Gentle restore is still owed (the snapshot flag on, nothing running, no operator decision)


def lapse_fp_flag_unreadable(n: Night) -> None:
    n.dongle.overrides[FP_FLAG] = "unavailable"


def lapse_dg_flag_unreadable(n: Night) -> None:
    n.dongle.overrides[DG_FLAG] = "unavailable"


# P95R2-3 / P95R2-4: the Gentle active and operation-in-progress flags that cannot be read, and the OTHER lease flag unreadable or set (both lease flags on is never a supervised day)
GOP_FLAG = f"binary_sensor.{D}_gentle_charge_operation_in_progress"


def lapse_gactive_unreadable(n: Night) -> None:
    n.dongle.overrides[ACTIVE] = "unavailable"


def lapse_gop_unreadable(n: Night) -> None:
    n.dongle.overrides[GOP_FLAG] = "unavailable"


def lapse_dg_flag_on(n: Night) -> None:
    n.dongle.overrides[DG_FLAG] = "on"


def lapse_fp_flag_on(n: Night) -> None:
    n.dongle.overrides[FP_FLAG] = "on"


# P95R2-2: an unreadable INPUT of the plan or of the start headroom must not hide behind the words a real Free Power lease causes. The plan inputs test register 230 first, so an unreadable register 230 or 210 reads BAD;ORIGINAL_INVALID
# (the lease's own code) and the floor, the request and the import ceiling are read behind it; the start headroom reads unavailable when the import estimate or the import ceiling cannot be read, and NO_HEADROOM then lists as well.
def lapse_r230_unreadable(n: Night) -> None:
    n.dongle.overrides[f"sensor.{D}_ecco_grid_charge_current"] = "unavailable"


def lapse_r210_unreadable(n: Night) -> None:
    n.dongle.overrides[f"sensor.{D}_ecco_battery_max_charge"] = "unavailable"


def lapse_import_unreadable(n: Night) -> None:
    n.dongle.overrides[f"sensor.{D}_ecco_gate_import_estimate_w"] = "unavailable"


def lapse_ceiling_unreadable(n: Night) -> None:
    n.s.set("input_number.ecco_gentle_import_ceiling", "unavailable")


def lapse_floor_unreadable(n: Night) -> None:
    n.s.set("input_number.ecco_gentle_floor", "unavailable")


# P95R2B-1: the staged maximum current, the staged minimum current and the aim buffer sit behind BAD;ORIGINAL_INVALID in the plan inputs, so an unreadable one must not hide behind the lease's own code either
def lapse_smax_unreadable(n: Night) -> None:
    n.dongle.overrides[f"number.{D}_gentle_charge_maximum_current"] = "unavailable"


def lapse_smin_unreadable(n: Night) -> None:
    n.dongle.overrides[f"number.{D}_gentle_charge_minimum_current"] = "unavailable"


def lapse_buffer_unreadable(n: Night) -> None:
    n.s.set("input_number.ecco_gentle_aim_buffer", "unavailable")


# P95R2B-2: register 210 and the import ceiling read, but outside the ranges the plan inputs accept (60 to 400 A and 3000 to 11000 W): they would hide behind BAD;ORIGINAL_INVALID too
def lapse_r210_is(v: str):
    def f(n: Night) -> None:
        n.dongle.overrides[f"sensor.{D}_ecco_battery_max_charge"] = v
    return f


def lapse_ceiling_is(v: str):
    def f(n: Night) -> None:
        n.s.set("input_number.ecco_gentle_import_ceiling", v)
    return f


def lease_ends(n: Night) -> None:
    n.dongle.lease_kind = None                    # the lease ends: the flags read off, register 230 and the numbers are the normal ones again


def lapse_floor_7(n: Night) -> None:
    n.s.set("input_number.ecco_gentle_floor", "7")


def lapse_request_123(n: Night) -> None:
    n.s.set("input_number.ecco_gentle_request_manual", "123")


def lapse_533v(request: str):
    """P95R2-6: an 8 kW Free Power run at a battery voltage of 53.3 V (the firmware divides by the LIVE voltage: 8000 / 53.3 = 150 A, a valid step) with the Gentle request `request`."""
    def f(n: Night) -> None:
        n.dongle.lease_v = 53.3
        n.s.set("input_number.ecco_gentle_request_manual", request)
    return f


def lapse_request_unreadable(n: Night) -> None:
    n.s.set("input_number.ecco_gentle_request_manual", "unavailable")      # the request current reads unavailable (in Auto mode it normally does after a restart): NOT a reason to warn during the lease


LEASE_REAL: dict = {}
for _k, _d in LEASE_DAYS.items():
    LEASE_REAL[_k] = lease_day(_k)
    _r = LEASE_REAL[_k]
    print(f"  NOTE     8.8 {_k}: r230 {_r['r230']} A, import {_r['import']} W, start headroom {_r['headroom']} A, plan inputs {_r['plan'].split(';')[1] if _r['plan'].startswith('BAD') else 'OK'}, tonight lists {','.join(sorted(_r['blockers']))}")
    check(f"8.8 {_k}: the REAL tonight record during the lease reads NOT_READY and lists exactly {sorted(_d['want'])} (flag on, live match off, plan inputs {_d['plan']}), and it was quiet and READY or IDLE before",
          _r["tonight"] == "NOT_READY" and _r["blockers"] == _d["want"] and _r["flag"] == "on" and _r["live"] == "off" and _r["plan"].startswith(_d["plan"]) and _r["before"][0] in ("READY", "IDLE") and _r["before"][1] == 0,
          str(sorted(_r["blockers"])) + " " + str(_r["before"]) + " " + _r["plan"][:40])
    check(f"8.9 {_k}: P95HA-1/2, P95T-1/2/3: 20 minutes of the supervised lease raise NO ALR_READINESS_LOST (the quiet clause holds with the real lists), and the model is clean", _r["lost"] == [] and _r["clean"], f"{_r['lost'][:1]}")

# the lapses and faults that must STILL warn with the lease flag on (real templates): every one warns exactly once, 10 minutes into the lease, and names the word
# (word, key) -> (what happened, lapse, the word the message names, the day)
LAPSES = (
    ("the automation switch is turned off", lapse_automation, "AUTOMATION_DISABLED", "fp3_evening"),
    ("the automation switch is turned off", lapse_automation, "AUTOMATION_DISABLED", "dump_evening"),
    ("the alert drill record is lost", lapse_drill, "ALERT_DRILL_STALE", "fp8_midday"),
    ("the recovery latch is set", lapse_latch, "RECOVERY_LATCH", "dump_midday"),
    # P95T-1/2: the plan faults the lease does NOT cause stay loud (CONFIG_STALE comes before ORIGINAL_INVALID in the plan inputs; FLOOR_INVALID is read behind a valid register 230)
    ("the dongle configuration goes stale during Free Power (a plan fault the lease does not cause)", lapse_config, "PLAN_INVALID", "fp3_evening"),
    ("the floor is not a multiple of 5 A during Free Power with a valid register 230 (a plan fault the lease does not cause)", lapse_floor, "PLAN_INVALID", "fp_early"),
    # a Dump never gets PLAN_INVALID or NO_HEADROOM
    ("a Dump runs while register 230 is not a multiple of 5 A (PLAN_INVALID is never allowed for a Dump)", lapse_register, "PLAN_INVALID", "dump_evening"),
    ("a Dump runs while the house import is 9 kW (NO_HEADROOM is never allowed for a Dump)", lapse_import, "NO_HEADROOM", "dump_evening"),
    # P95T-6: what LEASE_OPEN also covers
    ("the Gentle operator-needed flag cannot be read during Free Power", lapse_need_unreadable, "LEASE_OPEN", "fp3_evening"),
    ("the Gentle operator-needed flag cannot be read during a Dump", lapse_need_unreadable, "LEASE_OPEN", "dump_evening"),
    ("a Gentle restore is still owed during Free Power (the Gentle snapshot flag reads on)", lapse_snap_owed, "LEASE_OPEN", "fp3_evening"),
    ("a Gentle restore is still owed during a Dump (the Gentle snapshot flag reads on)", lapse_snap_owed, "LEASE_OPEN", "dump_evening"),
    # an unreadable lease flag is not the supervised day
    ("the Free Power flag cannot be read (cannot tell)", lapse_fp_flag_unreadable, "LEASE_OPEN", "fp3_evening"),
    ("the Dump flag cannot be read (cannot tell)", lapse_dg_flag_unreadable, "LEASE_OPEN", "dump_evening"),
    # P95R2-3: an unreadable Gentle active or operation-in-progress flag and an unreadable OTHER lease flag are never hidden by the lease words; P95R2-4: both lease flags on is not a supervised day
    ("the Gentle active flag cannot be read during Free Power", lapse_gactive_unreadable, "LEASE_OPEN", "fp3_evening"),
    ("the Gentle active flag cannot be read during a Dump", lapse_gactive_unreadable, "LEASE_OPEN", "dump_evening"),
    ("the Gentle operation-in-progress flag cannot be read during Free Power", lapse_gop_unreadable, "LEASE_OPEN", "fp3_evening"),
    ("the Gentle operation-in-progress flag cannot be read during a Dump", lapse_gop_unreadable, "LEASE_OPEN", "dump_evening"),
    ("the Dump flag cannot be read during Free Power (the other lease flag must read off)", lapse_dg_flag_unreadable, "LEASE_OPEN", "fp3_evening"),
    ("the Free Power flag cannot be read during a Dump (the other lease flag must read off)", lapse_fp_flag_unreadable, "LEASE_OPEN", "dump_evening"),
    ("the Dump flag reads on as well during Free Power (both lease flags on)", lapse_dg_flag_on, "LEASE_OPEN", "fp3_evening"),
    ("the Free Power flag reads on as well during a Dump (both lease flags on)", lapse_fp_flag_on, "LEASE_OPEN", "dump_evening"),
    # P95R2-2: an input that cannot be read is never hidden by the lease words (Free Power only: a Dump never gets PLAN_INVALID or NO_HEADROOM at all)
    ("register 230 cannot be read during Free Power (it would read BAD;ORIGINAL_INVALID, the lease's own plan code)", lapse_r230_unreadable, "PLAN_INVALID", "fp3_evening"),
    ("register 210 cannot be read during Free Power (the plan inputs stop at register 230 first)", lapse_r210_unreadable, "PLAN_INVALID", "fp3_evening"),
    ("the import estimate cannot be read during Free Power (the start headroom reads unavailable)", lapse_import_unreadable, "NO_HEADROOM", "fp3_evening"),
    ("the import ceiling cannot be read during Free Power (the start headroom reads unavailable)", lapse_ceiling_unreadable, "NO_HEADROOM", "fp3_evening"),
    ("the Gentle floor cannot be read during Free Power (it hides behind the lease's own plan code and fails NO_HEADROOM)", lapse_floor_unreadable, "NO_HEADROOM", "fp3_evening"),
    ("register 230 cannot be read during the 8 kW midday Free Power", lapse_r230_unreadable, "PLAN_INVALID", "fp8_midday"),
    ("the import estimate cannot be read during the 8 kW midday Free Power", lapse_import_unreadable, "NO_HEADROOM", "fp8_midday"),
    # P95R2B-1: the staged limits and the aim buffer (the request current is deliberately NOT tested: see the quiet case below)
    ("the staged maximum current cannot be read during the 3 kW evening Free Power", lapse_smax_unreadable, "PLAN_INVALID", "fp3_evening"),
    ("the staged minimum current cannot be read during the 3 kW evening Free Power", lapse_smin_unreadable, "PLAN_INVALID", "fp3_evening"),
    ("the aim buffer cannot be read during the 3 kW evening Free Power", lapse_buffer_unreadable, "PLAN_INVALID", "fp3_evening"),
    ("the staged maximum current cannot be read during the 8 kW midday Free Power", lapse_smax_unreadable, "PLAN_INVALID", "fp8_midday"),
    ("the staged minimum current cannot be read during the 8 kW midday Free Power", lapse_smin_unreadable, "PLAN_INVALID", "fp8_midday"),
    ("the aim buffer cannot be read during the 8 kW midday Free Power", lapse_buffer_unreadable, "PLAN_INVALID", "fp8_midday"),
)
for _what, _fn, _word, _k in LAPSES:
    _r = lease_day(_k, lapse=_fn)
    _t = _r["lost"][0]["text"] if _r["lost"] else ""
    check(f"8.10 {_k}: a REAL lapse during the lease ({_what}) still warns exactly once and names {_word}", len(_r["lost"]) == 1 and _word in _t.split("paused: ")[-1].split(".")[0].split(","), f"{len(_r['lost'])} {_t[:160]}")
# P95R2B-2: both edges of both ranges with the REAL templates (the plan inputs accept register 210 from 60 to 400 A and the import ceiling from 3000 to 11000 W): inside stays quiet, outside warns once and names PLAN_INVALID
EDGES = (
    ("register 210 reads 0", lapse_r210_is("0"), True, "fp3_evening"), ("register 210 reads 59", lapse_r210_is("59"), True, "fp3_evening"), ("register 210 reads 401", lapse_r210_is("401"), True, "fp3_evening"),
    ("register 210 reads 60 (the low edge)", lapse_r210_is("60"), False, "fp3_evening"), ("register 210 reads 400 (the high edge)", lapse_r210_is("400"), False, "fp3_evening"),
    ("register 210 reads 300.0", lapse_r210_is("300.0"), False, "fp3_evening"),
    ("register 210 reads 0 at 8 kW midday", lapse_r210_is("0"), True, "fp8_midday"), ("register 210 reads 60 at 8 kW midday (the low edge)", lapse_r210_is("60"), False, "fp8_midday"),
    ("the import ceiling reads 2000", lapse_ceiling_is("2000"), True, "fp3_evening"), ("the import ceiling reads 2999", lapse_ceiling_is("2999"), True, "fp3_evening"), ("the import ceiling reads 11001", lapse_ceiling_is("11001"), True, "fp3_evening"),
    ("the import ceiling reads 3000 (the low edge)", lapse_ceiling_is("3000"), False, "fp3_evening"), ("the import ceiling reads 11000 (the high edge)", lapse_ceiling_is("11000"), False, "fp3_evening"),
    ("the import ceiling reads 11000.0", lapse_ceiling_is("11000.0"), False, "fp3_evening"),
    ("the import ceiling reads 2000 at 8 kW midday", lapse_ceiling_is("2000"), True, "fp8_midday"), ("the import ceiling reads 3000 at 8 kW midday (the low edge)", lapse_ceiling_is("3000"), False, "fp8_midday"),
)
for _what, _fn, _warns, _k in EDGES:
    _r = lease_day(_k, lapse=_fn)
    _t = _r["lost"][0]["text"] if _r["lost"] else ""
    _ok = (len(_r["lost"]) == 1 and "PLAN_INVALID" in _t.split("paused: ")[-1].split(".")[0].split(",")) if _warns else (_r["lost"] == [] and _r["clean"])
    check(f"8.10c {_k}: {_what}: " + ("warns once and names PLAN_INVALID (outside the range the plan inputs accept)" if _warns else "stays quiet (inside the range the plan inputs accept)"), _ok, f"{len(_r['lost'])} {_t[:120]}")
# P95R2-5 (KNOWN LIMIT, pinned): while register 230 holds a value that is not a normal setting (59 A at 3 kW) the plan inputs stop at ORIGINAL_INVALID, so a floor or a request that is not a multiple of 5 A is NOT told apart during the lease;
# it is told about 10 minutes after the run ends (the control: the same day without a fault is quiet after the lease too)
for _what, _fn in (("no fault", None), ("a floor of 7 A (not a multiple of 5 A)", lapse_floor_7), ("a request of 123 A (not a multiple of 5 A)", lapse_request_123)):
    _r = lease_day("fp3_evening", lapse=_fn, after=(lease_ends, "17:30"))
    _t = _r["lost_after"][0]["text"] if _r["lost_after"] else ""
    if _fn is None:
        check("8.10d fp3_evening: with no fault the 20 minutes of the lease AND the 20 minutes after it raise nothing (control of the known-limit cases)", _r["lost"] == [] and _r["lost_after"] == [] and _r["clean"], f"{_r['lost'][:1]} {_r['lost_after'][:1]}")
    else:
        check(f"8.10d fp3_evening: KNOWN LIMIT: {_what} is NOT told during the Free Power lease (it hides behind ORIGINAL_INVALID, register 230 is 59 A) and IS told once after the lease ends, naming PLAN_INVALID",
              _r["lost"] == [] and len(_r["lost_after"]) == 1 and "PLAN_INVALID" in _t.split("paused: ")[-1].split(".")[0].split(",") and _r["r230"] == "59", f"{_r['lost'][:1]} {len(_r['lost_after'])} {_t[:120]}")
# P95R2-6 (pinned, not hidden): an 8 kW run at 53.3 V writes register 230 = 150 A (a valid step), the plan inputs go on to the request, and a request above 150 A gives ONE extra warning that names PLAN_INVALID; a request inside 120 to 150 A
# and a 3 kW run (56 A at 53.3 V) stay quiet
for _k, _req, _warns in (("fp8_midday", "185", True), ("fp8_evening", "185", True), ("fp8_midday", "120", False), ("fp3_evening", "185", False)):
    _r = lease_day(_k, lapse=lapse_533v(_req))
    _t = _r["lost"][0]["text"] if _r["lost"] else ""
    if _warns:
        check(f"8.10e {_k}: at 53.3 V register 230 reads 150 A (a valid step) and a request of {_req} A gives exactly ONE extra warning that names PLAN_INVALID while the plan inputs read BAD;REQUEST_OUT_OF_RANGE (noisy, not unsafe; the sheet of an 8 kW run has to say so)",
              _r["r230"] == "150" and _r["plan"].startswith("BAD;REQUEST_OUT_OF_RANGE;") and len(_r["lost"]) == 1 and "PLAN_INVALID" in _t.split("paused: ")[-1].split(".")[0].split(","), f"{_r['r230']} {_r['plan'][:40]} {len(_r['lost'])} {_t[:120]}")
    else:
        check(f"8.10e {_k}: at 53.3 V with a request of {_req} A the day is quiet (register 230 reads {_r['r230']} A, plan inputs {_r['plan'].split(';')[0]}{';' + _r['plan'].split(';')[1] if _r['plan'].startswith('BAD') else ''})",
              _r["lost"] == [] and _r["clean"] and _r["r230"] == ("56" if _k == "fp3_evening" else "150"), f"{_r['r230']} {_r['plan'][:40]} {len(_r['lost'])} {_t[:120]}")
# P95R2B-1 (decided by the coordinator): the request current is deliberately NOT one of the inputs the quiet rule reads. In Auto mode it is normally unreadable after a restart, and that must stay quiet during a supervised lease
for _k in ("fp3_evening", "fp8_midday"):
    _r = lease_day(_k, lapse=lapse_request_unreadable)
    check(f"8.10b {_k}: the request current cannot be read during the lease (as in Auto mode after a restart): NO warning (the request current is deliberately not tested), and the sensor really reads unavailable",
          _r["lost"] == [] and _r["clean"] and _r["request"] == "unavailable", f"{_r['lost'][:1]} {_r['request']}")
for _k in ("fp8_midday", "dump_midday"):
    _r = lease_day(_k, lapse=lapse_mode)
    _t = _r["lost"][0]["text"] if _r["lost"] else ""
    check(f"8.11 {_k}: the supervised sheets switch the recovery mode to stop-only (PROTECT_ONLY): that is a real reason why unattended Gentle is paused, so the warning DOES come once and names RESTORE_MODE_NOT_FULL (expected message of the 2 and 3 January sheets)",
          len(_r["lost"]) == 1 and "RESTORE_MODE_NOT_FULL" in _t, f"{len(_r['lost'])} {_t[:120]}")


def mutated_alerts(old: str, new: str) -> str:
    assert NEW_ALERT_BODY.count(old) == 1, old
    out = ALERTS_TEXT.replace(NEW_ALERT, NEW_ALERT.replace(old, new))
    assert out != ALERTS_TEXT
    return out


def lease_mutant(label: str, old: str, new: str, key: str, quiet_expected: bool = True, lapse=None) -> None:
    """A mutant of the quiet clause must lose the case written for it: a day that must stay quiet warns, or a lapse that must warn stays silent."""
    r = lease_day(key, alerts_text=mutated_alerts(old, new), lapse=lapse)
    caught = (len(r["lost"]) >= 1) if quiet_expected else (len(r["lost"]) == 0)
    check(f"8.12 negative control: the real-template day {key} catches the mutant {label}", caught, f"{len(r['lost'])}")


_ALLOW4 = "['LEASE_OPEN', 'URM_NOT_READY', 'LIVE_NOT_MATCH', 'START_TIME_PASSED']"
lease_mutant("quiet clause removed", " and not supervised", "", "fp3_evening")
lease_mutant("the allow list is not tested", "(tl | reject('in', okl) | list | length) == 0", "True", "fp3_evening", quiet_expected=False, lapse=lapse_automation)
lease_mutant("WINDOW_TOO_LONG not allowed for Free Power", "(['WINDOW_TOO_LONG'] if fp else [])", "[]", "fp3_midday")
lease_mutant("LEASE_OPEN not allowed", _ALLOW4, "['URM_NOT_READY', 'LIVE_NOT_MATCH', 'START_TIME_PASSED']", "dump_evening")
lease_mutant("URM_NOT_READY not allowed", _ALLOW4, "['LEASE_OPEN', 'LIVE_NOT_MATCH', 'START_TIME_PASSED']", "dump_midday")
lease_mutant("LIVE_NOT_MATCH not allowed", _ALLOW4, "['LEASE_OPEN', 'URM_NOT_READY', 'START_TIME_PASSED']", "dump_midday")
lease_mutant("START_TIME_PASSED not allowed", _ALLOW4, "['LEASE_OPEN', 'URM_NOT_READY', 'LIVE_NOT_MATCH']", "fp3_evening")
lease_mutant("RESTORE_MODE_NOT_FULL is silent", "'START_TIME_PASSED']", "'START_TIME_PASSED', 'RESTORE_MODE_NOT_FULL']", "fp8_midday", quiet_expected=False, lapse=lapse_mode)
ONE_LEASE = "(fp and is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'off')) or (dg and is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off'))"
FP_SIDE = "(fp and is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'off'))"
DG_SIDE = "(dg and is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off'))"
lease_mutant("the Free Power and Dump flags are ignored", ONE_LEASE, "False", "dump_evening")
# P95T-1/2/3: the words and the plan codes a REAL Free Power day needs, each removed (the day warns) and each allowed too widely (a real fault is silent)
lease_mutant("NO_HEADROOM not allowed for Free Power (the 8 kW midday day warns)", "(['NO_HEADROOM'] if (fp and room_ok) else [])", "[]", "fp8_midday")
lease_mutant("NO_HEADROOM allowed for a Dump too (a Dump with a heavy import is silent)", "(['NO_HEADROOM'] if (fp and room_ok) else [])", "['NO_HEADROOM']", "dump_evening", quiet_expected=False, lapse=lapse_import)
lease_mutant("PLAN_INVALID not allowed for Free Power", "(['PLAN_INVALID'] if fp_plan else [])", "[]", "fp3_evening")
lease_mutant("PLAN_INVALID allowed for a Dump too (a Dump with a plan fault the lease codes name is silent)", "{%- set fp_plan = fp and (", "{%- set fp_plan = (", "dump_evening", quiet_expected=False, lapse=lapse_register)
lease_mutant("PLAN_INVALID allowed for any plan code (a stale configuration is silent)", "(['PLAN_INVALID'] if fp_plan else [])", "(['PLAN_INVALID'] if fp else [])", "fp3_evening", quiet_expected=False, lapse=lapse_config)
lease_mutant("PLAN_INVALID allowed for any plan code (a bad floor is silent)", "(['PLAN_INVALID'] if fp_plan else [])", "(['PLAN_INVALID'] if fp else [])", "fp_early", quiet_expected=False, lapse=lapse_floor)
lease_mutant("the plan code ORIGINAL_INVALID is not allowed (the 3 kW evening day warns)", "pi.startswith('BAD;ORIGINAL_INVALID;') or ", "", "fp3_evening")
lease_mutant("the plan code WINDOW_TOO_FAR is not allowed (the early day warns)", "pi.startswith('BAD;WINDOW_TOO_FAR;') or ", "", "fp_early")
# the plan code WINDOW_ENDING lasts under 2 minutes in the real house (the next slot starts at once), so it can never hold for the 10 minute delay and no night day can show its removal; the day fp_end proves the plan reads it
# (check 8.8 fp_end) and the hand-written section 15 of test_ecco_alert_path.py carries its mutant
# P95T-6: the two Gentle flags
lease_mutant("the Gentle operator-needed flag is not required to read off (an unreadable flag is silent during Free Power)", "is_state('binary_sensor.ecco_clock_dongle_gentle_charge_operator_needed', 'off') and ", "", "fp3_evening", quiet_expected=False, lapse=lapse_need_unreadable)
lease_mutant("the Gentle snapshot flag is not required to read off (a restore still owed is silent during Free Power)", " and is_state('binary_sensor.ecco_clock_dongle_gentle_charge_snapshot_valid', 'off')", "", "fp3_evening", quiet_expected=False, lapse=lapse_snap_owed)
lease_mutant("the Gentle operator-needed flag is not required to read off (an unreadable flag is silent during a Dump)", "is_state('binary_sensor.ecco_clock_dongle_gentle_charge_operator_needed', 'off') and ", "", "dump_evening", quiet_expected=False, lapse=lapse_need_unreadable)
lease_mutant("the Gentle snapshot flag is not required to read off (a restore still owed is silent during a Dump)", " and is_state('binary_sensor.ecco_clock_dongle_gentle_charge_snapshot_valid', 'off')", "", "dump_evening", quiet_expected=False, lapse=lapse_snap_owed)
# P95R2-3 / P95R2-4: the Gentle active and operation-in-progress flags read off, exactly one lease flag on and the other off
lease_mutant("the Gentle active flag is not required to read off (an unreadable flag is silent during Free Power)", "is_state('binary_sensor.ecco_clock_dongle_gentle_charge_active', 'off') and ", "", "fp3_evening", quiet_expected=False, lapse=lapse_gactive_unreadable)
lease_mutant("the Gentle active flag is not required to read off (an unreadable flag is silent during a Dump)", "is_state('binary_sensor.ecco_clock_dongle_gentle_charge_active', 'off') and ", "", "dump_evening", quiet_expected=False, lapse=lapse_gactive_unreadable)
lease_mutant("the Gentle operation-in-progress flag is not required to read off (an unreadable flag is silent during Free Power)", "is_state('binary_sensor.ecco_clock_dongle_gentle_charge_operation_in_progress', 'off') and ", "", "fp3_evening", quiet_expected=False, lapse=lapse_gop_unreadable)
lease_mutant("the Gentle operation-in-progress flag is not required to read off (an unreadable flag is silent during a Dump)", "is_state('binary_sensor.ecco_clock_dongle_gentle_charge_operation_in_progress', 'off') and ", "", "dump_evening", quiet_expected=False, lapse=lapse_gop_unreadable)
lease_mutant("both lease flags on count as one lease (Free Power with the Dump flag also on is silent)", ONE_LEASE, "(fp or dg)", "fp3_evening", quiet_expected=False, lapse=lapse_dg_flag_on)
lease_mutant("both lease flags on count as one lease (a Dump with the Free Power flag also on is silent)", ONE_LEASE, "(fp or dg)", "dump_evening", quiet_expected=False, lapse=lapse_fp_flag_on)
lease_mutant("the Dump flag need not read off while Free Power runs (an unreadable Dump flag is silent)", FP_SIDE, "fp", "fp3_evening", quiet_expected=False, lapse=lapse_dg_flag_unreadable)
lease_mutant("the Dump flag need not read off while Free Power runs (a Dump flag that is on too is silent)", FP_SIDE, "fp", "fp3_evening", quiet_expected=False, lapse=lapse_dg_flag_on)
lease_mutant("the Free Power flag need not read off while a Dump runs (an unreadable Free Power flag is silent)", DG_SIDE, "dg", "dump_evening", quiet_expected=False, lapse=lapse_fp_flag_unreadable)
lease_mutant("the Free Power flag need not read off while a Dump runs (a Free Power flag that is on too is silent)", DG_SIDE, "dg", "dump_evening", quiet_expected=False, lapse=lapse_fp_flag_on)
# P95R2-2: one mutant for every input that must read as a number (each is silent without its condition when that input cannot be read), and one for each of the two groups tied to the wrong lease kind or dropped
lease_mutant("register 230 is not required to read as a number (an unreadable register 230 hides behind ORIGINAL_INVALID during Free Power)", "is_number(states('sensor.ecco_clock_dongle_ecco_grid_charge_current')) and ", "", "fp3_evening", quiet_expected=False, lapse=lapse_r230_unreadable)
lease_mutant("register 210 is not required to read from 60 to 400 A (an unreadable register 210 hides behind ORIGINAL_INVALID during Free Power)", " and (states('sensor.ecco_clock_dongle_ecco_battery_max_charge') | float(-1)) >= 60 and (states('sensor.ecco_clock_dongle_ecco_battery_max_charge') | float(-1)) <= 400", "", "fp3_evening", quiet_expected=False, lapse=lapse_r210_unreadable)
# P95R2B-2: both edges of both ranges, each moved by one and each side dropped; the mutants of the ranges themselves
_R2 = "(states('sensor.ecco_clock_dongle_ecco_battery_max_charge') | float(-1))"
_CE = "(states('input_number.ecco_gentle_import_ceiling') | float(-1))"
lease_mutant("register 210 has no lower bound (a register 210 of 0 is silent)", f" and {_R2} >= 60", "", "fp3_evening", quiet_expected=False, lapse=lapse_r210_is("0"))
lease_mutant("register 210 has no upper bound (a register 210 of 401 is silent)", f" and {_R2} <= 400", "", "fp3_evening", quiet_expected=False, lapse=lapse_r210_is("401"))
lease_mutant("register 210 lower edge moved to 59 A (a register 210 of 59 is silent)", f"{_R2} >= 60", f"{_R2} >= 59", "fp3_evening", quiet_expected=False, lapse=lapse_r210_is("59"))
lease_mutant("register 210 lower edge excludes 60 A (the low edge warns)", f"{_R2} >= 60", f"{_R2} > 60", "fp3_evening", quiet_expected=True, lapse=lapse_r210_is("60"))
lease_mutant("register 210 upper edge moved to 401 A (a register 210 of 401 is silent)", f"{_R2} <= 400", f"{_R2} <= 401", "fp3_evening", quiet_expected=False, lapse=lapse_r210_is("401"))
lease_mutant("register 210 upper edge excludes 400 A (the high edge warns)", f"{_R2} <= 400", f"{_R2} < 400", "fp3_evening", quiet_expected=True, lapse=lapse_r210_is("400"))
lease_mutant("the import ceiling is not required to read from 3000 to 11000 W at all (a ceiling of 2000 W is silent)", "regs_ok and lim_ok and imp_ok and (", "regs_ok and lim_ok and (", "fp3_evening", quiet_expected=False, lapse=lapse_ceiling_is("2000"))
lease_mutant("the import ceiling has no lower bound (a ceiling of 2000 W is silent)", f"{_CE} >= 3000 and ", "", "fp3_evening", quiet_expected=False, lapse=lapse_ceiling_is("2000"))
lease_mutant("the import ceiling has no upper bound (a ceiling of 11001 W is silent)", f" and {_CE} <= 11000", "", "fp3_evening", quiet_expected=False, lapse=lapse_ceiling_is("11001"))
lease_mutant("the import ceiling lower edge moved to 2999 W (a ceiling of 2999 W is silent)", f"{_CE} >= 3000", f"{_CE} >= 2999", "fp3_evening", quiet_expected=False, lapse=lapse_ceiling_is("2999"))
lease_mutant("the import ceiling lower edge excludes 3000 W (the low edge warns)", f"{_CE} >= 3000", f"{_CE} > 3000", "fp3_evening", quiet_expected=True, lapse=lapse_ceiling_is("3000"))
lease_mutant("the import ceiling upper edge moved to 11001 W (a ceiling of 11001 W is silent)", f"{_CE} <= 11000", f"{_CE} <= 11001", "fp3_evening", quiet_expected=False, lapse=lapse_ceiling_is("11001"))
lease_mutant("the import ceiling upper edge excludes 11000 W (the high edge warns)", f"{_CE} <= 11000", f"{_CE} < 11000", "fp3_evening", quiet_expected=True, lapse=lapse_ceiling_is("11000"))
lease_mutant("the start headroom is not required to read as a number (an unreadable import estimate hides behind NO_HEADROOM during Free Power)", "is_number(states('sensor.ecco_readiness_start_headroom')) and ", "", "fp3_evening", quiet_expected=False, lapse=lapse_import_unreadable)
# (an unreadable import ceiling is told twice since P95R2B-2: through NO_HEADROOM, because the start headroom reads unavailable, and through PLAN_INVALID, because the ceiling is outside 3000 to 11000 W. Removing either test alone
# leaves the other, so a single mutant of the start-headroom test cannot be caught by an unreadable ceiling any more; the unreadable import estimate above and the ceiling mutants below prove each test)
lease_mutant("the Gentle floor is not required to read as a number (an unreadable floor hides behind NO_HEADROOM during Free Power)", " and is_number(states('input_number.ecco_gentle_floor'))", "", "fp3_evening", quiet_expected=False, lapse=lapse_floor_unreadable)
lease_mutant("the registers are not required at all for PLAN_INVALID (an unreadable register 230 is silent at 8 kW midday)", "(regs_ok and lim_ok and imp_ok and (", "(True and lim_ok and imp_ok and (", "fp8_midday", quiet_expected=False, lapse=lapse_r230_unreadable)
lease_mutant("the staged maximum current is not required to read as a number (an unreadable one hides behind ORIGINAL_INVALID during Free Power)", "is_number(states('number.ecco_clock_dongle_gentle_charge_maximum_current')) and ", "", "fp3_evening", quiet_expected=False, lapse=lapse_smax_unreadable)
lease_mutant("the staged minimum current is not required to read as a number (an unreadable one hides behind ORIGINAL_INVALID during Free Power)", "is_number(states('number.ecco_clock_dongle_gentle_charge_minimum_current')) and ", "", "fp3_evening", quiet_expected=False, lapse=lapse_smin_unreadable)
lease_mutant("the aim buffer is not required to read as a number (an unreadable one hides behind ORIGINAL_INVALID during Free Power)", " and is_number(states('input_number.ecco_gentle_aim_buffer'))", "", "fp3_evening", quiet_expected=False, lapse=lapse_buffer_unreadable)
lease_mutant("the request current is also required to read as a number (an Auto-mode restart would give a false warning during a supervised Free Power day)", " and is_number(states('input_number.ecco_gentle_aim_buffer')) -%}", " and is_number(states('input_number.ecco_gentle_aim_buffer')) and is_number(states('sensor.ecco_gentle_request_current')) -%}", "fp3_evening", quiet_expected=True, lapse=lapse_request_unreadable)
# P95R2-6: the 53.3 V day is pinned: a rule that hid it (any plan code allowed, or REQUEST_OUT_OF_RANGE allowed) is caught by it
lease_mutant("PLAN_INVALID allowed for any plan code (a request of 185 A beside register 230 = 150 A at 53.3 V is silent)", "(['PLAN_INVALID'] if fp_plan else [])", "(['PLAN_INVALID'] if fp else [])", "fp8_midday", quiet_expected=False, lapse=lapse_533v("185"))
lease_mutant("the plan code REQUEST_OUT_OF_RANGE is allowed (a request of 185 A beside register 230 = 150 A at 53.3 V is silent)", " or pi.startswith('BAD;WINDOW_ENDING;')", " or pi.startswith('BAD;WINDOW_ENDING;') or pi.startswith('BAD;REQUEST_OUT_OF_RANGE;')", "fp8_midday", quiet_expected=False, lapse=lapse_533v("185"))
lease_mutant("the three inputs are not required at all for PLAN_INVALID (an unreadable staged maximum current is silent at 8 kW midday)", "regs_ok and lim_ok and imp_ok and (", "regs_ok and imp_ok and (", "fp8_midday", quiet_expected=False, lapse=lapse_smax_unreadable)
lease_mutant("the headroom group is not required at all for NO_HEADROOM (an unreadable import estimate is silent at 8 kW midday)", "(fp and room_ok)", "fp", "fp8_midday", quiet_expected=False, lapse=lapse_import_unreadable)

# ------------------------------------------------------------------------------------------------------------------------------------------------------
# 8.13 P95HA-L1 and P95LO-1 (fix round of pull request 95): a BUSY HOUSE is not a lapse. With NO lease the real tonight record reads NOT_READY with NO_HEADROOM as its only blocker whenever the house import is above about 4.1 kW (11000 W ceiling,
# 500 W margin, 120 A floor at about 53.5 V = 6420 W): cooking with an empty battery is enough, at any hour, and it clears by itself. The line used to warn after 10 minutes of it (reviewer probes: 4200 W for 10 minutes at 08:20 and 18:20, 4100 W at 17:20,
# 5500 W at 07:50, and a second spell after a clear rang again). The corrected line stays quiet while NO_HEADROOM is the only word and the headroom and the floor read as numbers; the tonight sensor, the readiness and every start check still list and refuse on it, and
# the nightly start tells a real refusal at the due minute. Everything else (a second word, an unreadable import estimate or floor) still warns, once.
BUSY_DEF = ("{%- set busy_quiet = tl == ['NO_HEADROOM'] and room_ok and gentle_off and is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off') "
            "and is_state('binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'off') and states('sensor.ecco_gentle_tonight') == 'NOT_READY' -%}")
PRE_L1_ALERTS = ALERTS_TEXT.replace(NEW_ALERT, NEW_ALERT.replace(BUSY_DEF, "").replace(" and not busy_quiet", ""))
check("8.13 the in-memory copy of ecco_alerts.yaml from before the busy-house clause differs from the file in that clause only (same number of lines)",
      PRE_L1_ALERTS != ALERTS_TEXT and BUSY_DEF in ALERTS_TEXT and BUSY_DEF not in PRE_L1_ALERTS and " and not busy_quiet" not in PRE_L1_ALERTS
      and len(PRE_L1_ALERTS.splitlines()) == len(ALERTS_TEXT.splitlines()), "")
IMPORT_EST = f"sensor.{D}_ecco_gate_import_estimate_w"


def busy_day(a: str, spells, end: str, alerts_text: str | None = None, mode: str = "FULL", lapse=None) -> dict:
    """An ordinary day with NO lease from `a` to `end` (the day after the model's start). spells: [(on, off, value)]: from `on` to `off` the import estimate of the dongle reads `value` (watts, or raw text); `lapse(n)` is applied at the start.
    snaps: (label, tonight state, set of blockers) just before every spell and at the end of every spell; raised: the RAISE events of ALR_READINESS_LOST; the owner's alert drill is recorded a day ago, so nothing else is wrong."""
    t0 = at_local(a)
    pre = {"input_boolean.ecco_alert_drill_recorded": "on", "input_datetime.ecco_alert_drill_passed_at": LOCAL(t0 - 86400)}
    n = Night(t0=t0, extra_packages=("ecco_alerts",), alerts_text=alerts_text, recovery_mode=mode, pre=pre)
    snaps = []
    for i, (on, off, w) in enumerate(spells):
        n.run_to(on)
        if lapse and i == 0:
            lapse(n)                              # applied when the first spell starts, so a second word and NO_HEADROOM appear together
        s0, b0, _x = tonight(n)
        snaps.append((f"before {on}", s0, set(b0.split(","))))
        n.dongle.overrides[IMPORT_EST] = str(w)
        n.run_to(off)
        s1, b1, _x = tonight(n)
        snaps.append((f"end {off}", s1, set(b1.split(","))))
        n.dongle.overrides.pop(IMPORT_EST, None)
    n.run_to(end)
    raised = [e for e in n.alerts("ALR_READINESS_LOST") if e.get("event") == "RAISE"]
    return {"snaps": snaps, "raised": raised, "clean": n.clean(), "n": n}


BUSY_DAYS = {
    "4200 W at 08:20": ("08:00", [("08:10", "08:35", 4200)], "08:45"),
    "4200 W at 18:20": ("18:00", [("18:10", "18:35", 4200)], "18:45"),
    "5500 W at 07:50 (17 hours before the window)": ("07:35", [("07:40", "08:05", 5500)], "08:15"),
    "4100 W at 17:20": ("17:00", [("17:10", "17:35", 4100)], "17:45"),
}
BUSY_REAL = {}
for _k, (_a, _sp, _e) in BUSY_DAYS.items():
    BUSY_REAL[_k] = busy_day(_a, _sp, _e)
    _r = BUSY_REAL[_k]
    print(f"  NOTE     8.13 {_k}: " + "; ".join(f"{lab}: {st} {','.join(sorted(bl))}" for lab, st, bl in _r["snaps"]) + f"; raised {len(_r['raised'])}")
    check(f"8.13 {_k}: the REAL tonight record reads NOT_READY with NO_HEADROOM as its only blocker during the busy spell and was quiet (READY or IDLE) before it",
          _r["snaps"][0][1] in ("READY", "IDLE") and _r["snaps"][1][1] == "NOT_READY" and _r["snaps"][1][2] == {"NO_HEADROOM"}, str(_r["snaps"]))
    check(f"8.13 {_k}: more than 10 minutes of it raise NO ALR_READINESS_LOST, and the model is clean", _r["raised"] == [] and _r["clean"], f"{_r['raised'][:1]} {clean_detail(_r['n'])}")
    _p = busy_day(_a, _sp, _e, alerts_text=PRE_L1_ALERTS)
    check(f"8.13 {_k}: the copy from before the clause raises it (the case can tell the two lines apart)", len(_p["raised"]) == 1, f"{len(_p['raised'])}")
# a day below the limit, and two spells with a clear between them
_r = busy_day("08:00", [("08:10", "08:35", 3500)], "08:45")
check("8.13 3500 W (below the limit): nothing is listed and nothing is raised", _r["snaps"][1][1] in ("READY", "IDLE") and _r["raised"] == [], str(_r["snaps"]))
_two = [("17:10", "17:30", 4200), ("17:50", "18:15", 5000)]
_r = busy_day("17:00", _two, "18:25")
check("8.13 two busy spells with a clear between them (the second one rings again with the old line): quiet both times, the record is READY or IDLE in between",
      _r["raised"] == [] and _r["snaps"][1][2] == {"NO_HEADROOM"} and _r["snaps"][2][1] in ("READY", "IDLE") and _r["snaps"][3][2] == {"NO_HEADROOM"}, str(_r["snaps"]))
_p = busy_day("17:00", _two, "18:25", alerts_text=PRE_L1_ALERTS)
check("8.13 and the copy from before the clause rings once for each spell", len(_p["raised"]) == 2, f"{len(_p['raised'])}")
# what must STILL warn (real templates), once, 10 minutes in
_B = ("08:00", [("08:10", "08:35", 4200)], "08:45")
_u = busy_day(_B[0], [("08:10", "08:35", "unavailable")], _B[2])
print(f"  NOTE     8.13 import estimate unreadable: {_u['snaps'][1][1]} {','.join(sorted(_u['snaps'][1][2]))}; raised {len(_u['raised'])}")
check("8.13 the import estimate cannot be read for 25 minutes (the start headroom reads unavailable): it still warns, once", len(_u["raised"]) == 1 and "NO_HEADROOM" in _u["snaps"][1][2], f"{len(_u['raised'])} {_u['snaps'][1]}")
_f = busy_day(*_B, lapse=lapse_floor_unreadable)
print(f"  NOTE     8.13 floor unreadable and 4200 W: {_f['snaps'][1][1]} {','.join(sorted(_f['snaps'][1][2]))}; raised {len(_f['raised'])}")
check("8.13 the Gentle floor cannot be read while the house is busy: it still warns, once", len(_f["raised"]) == 1, f"{len(_f['raised'])} {_f['snaps'][1]}")
_a = busy_day(*_B, lapse=lapse_automation)
check("8.13 the automation switch is off while the house is busy (NO_HEADROOM plus AUTOMATION_DISABLED): it warns once and names the lapse", len(_a["raised"]) == 1 and "AUTOMATION_DISABLED" in _a["raised"][0]["text"], f"{len(_a['raised'])} {_a['snaps'][1]}")
_m = busy_day(*_B, mode="PROTECT_ONLY")
check("8.13 the recovery mode is not FULL while the house is busy (NO_HEADROOM plus RESTORE_MODE_NOT_FULL): it warns once and names it", len(_m["raised"]) == 1 and "RESTORE_MODE_NOT_FULL" in _m["raised"][0]["text"], f"{len(_m['raised'])} {_m['snaps'][1]}")
# the due minute: the record keeps listing NO_HEADROOM, the start still refuses, and the owner is told (ALR_GENTLE_NIGHT)
_n = Night(extra_packages=("ecco_alerts",), pre={"input_boolean.ecco_alert_drill_recorded": "on", "input_datetime.ecco_alert_drill_passed_at": LOCAL(at_local("23:55", 0) - 86400)})
_n.run_to("00:05")
_n.dongle.overrides[IMPORT_EST] = "4200"
_n.run_to("00:20")
_t0 = tonight(_n)
_n.run_to("00:50")
_told = _n.alerts("ALR_GENTLE_NIGHT")
check("8.13 at the due minute with a busy house: the record lists NO_HEADROOM before it, the start refuses (nothing pressed, SKIPPED NOT_READY) and the owner is told by ALR_GENTLE_NIGHT",
      _t0[0] == "NOT_READY" and "NO_HEADROOM" in _t0[1].split(",") and _n.dongle.presses == [] and _n.result().startswith("SKIPPED NOT_READY") and len(_told) == 1 and "NOT_READY" in _told[0]["text"],
      f"{_t0[:2]} {_n.dongle.presses} {_n.result()[:60]!r} {len(_told)}")


def busy_mutant(label: str, old: str, new: str, quiet_expected: bool, lapse=None) -> None:
    """A mutant of the busy-house clause must lose the case written for it: a busy day that must stay quiet warns, or a day that must warn stays silent."""
    r = busy_day(_B[0], [("08:10", "08:35", 4200)], _B[2], alerts_text=mutated_alerts(old, new), lapse=lapse)
    caught = (len(r["raised"]) >= 1) if quiet_expected else (len(r["raised"]) == 0)
    check(f"8.13 negative control: the real-template busy day catches the mutant {label}", caught, f"{len(r['raised'])}")


busy_mutant("busy-house clause removed", " and not busy_quiet", "", True)
busy_mutant("NO_HEADROOM may stand beside other words (the automation switch off is silent)", "tl == ['NO_HEADROOM'] and room_ok", "'NO_HEADROOM' in tl and room_ok", False, lapse=lapse_automation)
busy_mutant("the list is not tested at all (the automation switch off is silent)", "tl == ['NO_HEADROOM'] and room_ok", "room_ok", False, lapse=lapse_automation)

# ------------------------------------------------------------------------------------------------------------------------------------------------------
# 8.14 P95HA-L2 (fix round of pull request 95): a FREE POWER run that is ON when a slot starts. Free Power ticks Grid on all six rows, so the 12:00 row of the house table looks like a new charge window and the nightly start ran at 12:00: it wrote SKIPPED NOT_READY (or
# ALREADY_ACTIVE), told the owner that tonight's Gentle charge was not requested (untrue: the real night window, 00:30, is still to come), recorded the attempt, so tonight turned ASKED, which the readiness-lost warning never treats as quiet: a warning 10 minutes later
# (reviewer probe: 3 kW from 11:20, mode FULL, message at 12:05, warning by 12:20). The start now stops silently while the Free Power flag reads ON at the due minute. The day below runs 3 kW and 8 kW from 11:20 through 12:00 to 12:25 with the real packages.
FP_STOP = "      - condition: template\n        value_template: \"{{ not is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'on') }}\"\n"
PRE_L2_NIGHTLY = NIGHTLY_TEXT.replace(FP_STOP, "")
check("8.14 the in-memory copy of the nightly package from before the silent stop differs from the file in that one condition", PRE_L2_NIGHTLY != NIGHTLY_TEXT and FP_STOP in NIGHTLY_TEXT and FP_STOP not in PRE_L2_NIGHTLY, "")


def fp_cross(power: int, nightly_text: str | None = None, then_night: bool = False) -> dict:
    """The house table, Free Power from 11:20 at `power` W (solar 1500 W) through the 12:00 slot start to 12:25; with then_night the lease ends and the day runs to 00:45 of the next night."""
    t0 = at_local("11:00")
    pre = {"input_boolean.ecco_alert_drill_recorded": "on", "input_datetime.ecco_alert_drill_passed_at": LOCAL(t0 - 86400), "sensor.ecco_pv_power": "1500"}
    n = Night(t0=t0, extra_packages=("ecco_alerts",), nightly_text=nightly_text, pre=pre, tou=HOUSE_TOU)
    n.run_to("11:20")
    out = {"n": n, "r0": n.result(), "a0": n.st(ATTEMPT)}
    n.dongle.lease_kind = "free_power"
    n.dongle.lease_w, n.dongle.solar_w = power, 1500
    n.run_to("12:25")
    out.update(tonight=tonight(n), told=n.alerts("ALR_GENTLE_NIGHT"), lost=[e for e in n.alerts("ALR_READINESS_LOST") if e.get("event") == "RAISE"], flag=n.st(FP_FLAG), presses=list(n.dongle.presses),
               res=n.result(), att=n.st(ATTEMPT), clean=n.clean(), clean_txt=clean_detail(n))
    if then_night:
        n.dongle.lease_kind = None
        n.run_to("00:45", day_offset=2)
        out.update(night_presses=list(n.dongle.presses), night_result=n.result(), night_lost=[e for e in n.alerts("ALR_READINESS_LOST") if e.get("event") == "RAISE"])
    return out


for _kw_, _w_ in (("3 kW", 3000), ("8 kW", 8000)):
    _f = fp_cross(_w_, then_night=(_w_ == 3000))
    print(f"  NOTE     8.14 Free Power {_kw_} through 12:00: result {_f['res'][:50]!r} (before {_f['r0'][:30]!r}), tonight {_f['tonight'][0]} {_f['tonight'][1]}, told {len(_f['told'])}, readiness-lost {len(_f['lost'])}")
    check(f"8.14 Free Power at {_kw_} from 11:20 through the 12:00 slot start to 12:25: the flag is on, nothing was written or recorded (result and attempt unchanged), no phone message (INFO or warning), nothing pressed, tonight still reads NOT_READY, the model is clean",
          _f["flag"] == "on" and _f["res"] == _f["r0"] and _f["att"] == _f["a0"] and _f["told"] == [] and _f["lost"] == [] and _f["presses"] == [] and _f["tonight"][0] == "NOT_READY" and _f["clean"],
          f"{_f['res'][:60]!r} {_f['att']} {_f['a0']} {len(_f['told'])} {len(_f['lost'])} {_f['tonight'][:2]} {_f['clean_txt']}")
    _g = fp_cross(_w_, nightly_text=PRE_L2_NIGHTLY)
    print(f"  NOTE     8.14 the same day with the nightly package from before the fix: result {_g['n'].result()[:50]!r}, tonight {_g['tonight'][0]}, told {len(_g['told'])}, readiness-lost {len(_g['lost'])}")
    check(f"8.14 negative control: with the nightly package from before the silent stop the same {_kw_} day writes a result or tells the owner or turns tonight to ASKED (the case can tell the fix from the old file)",
          _g["n"].result() != _g["r0"] or _g["told"] != [] or _g["tonight"][0] == "ASKED", f"{_g['n'].result()[:60]!r} {len(_g['told'])} {_g['tonight'][:2]}")
    if _w_ == 3000:
        check("8.14 the night itself is not harmed: after the Free Power run the next 00:30 window is started once by the nightly start (one press, no readiness-lost warning)",
              len(_f["night_presses"]) == 1 and _f["night_lost"] == [], f"{_f['night_presses']} {_f['night_result'][:60]!r} {len(_f['night_lost'])}")

# ======================================================================================================================================================
T.section("9 Auto mode through the night, and a restart in the middle of the lease")
AUTO = dict(auto=True, min_a=60, rate=9.0)
OLD_HOLD_STATE = "{%- elif not pok -%}{%- set o.v = t if can_up else -1 -%}"
NEW_HOLD_STATE = "{%- elif not pok -%}{%- set o.v = t if can_up else (([[cmd | int, lo] | max, hi] | min) if up == 'bounded' else -1) -%}"
OLD_HOLD_AVAIL = "(has_prev or (inputs_ok and (finished or first_ok)))"
NEW_HOLD_AVAIL = "(has_prev or (inputs_ok and (finished or first_ok or (lease == 'on' and lease_ok))))"
APPLIED = CHARGE_TEXT.count(NEW_HOLD_STATE) == 1 and CHARGE_TEXT.count(NEW_HOLD_AVAIL) == 1          # the day the proposal is adopted, the two findings below become checks of the real file
HOLD_TEXT = CHARGE_TEXT if APPLIED else CHARGE_TEXT.replace(OLD_HOLD_STATE, NEW_HOLD_STATE).replace(OLD_HOLD_AVAIL, NEW_HOLD_AVAIL)
check("9.0 the two lines of ecco_gentle_charge.yaml the proposal changes exist exactly once (or the proposal is already adopted)",
      APPLIED or (CHARGE_TEXT.count(OLD_HOLD_STATE) == 1 and CHARGE_TEXT.count(OLD_HOLD_AVAIL) == 1 and HOLD_TEXT != CHARGE_TEXT), "")


def auto_restart(stats: str, down_s: float, charge_text=None):
    n = Night(t0=at_local("00:15"), stats=stats, charge_text=charge_text, **AUTO)
    n.run_to("01:01")
    n.restart(down_s=down_s)
    n.run_to("02:00")
    gaps = [b[0] - a_[0] for a_, b in zip(n.dongle.plans, n.dongle.plans[1:])]
    return n, (max(gaps) if gaps else 0.0)


n = Night(t0=at_local("00:15"), **AUTO)
n.run_to("01:00")
req = [int(p["request_current_a"]) for _t, p in n.dongle.plans]
check("9.1 Auto night: the law asks 60 A (the need is about 55 A, below the commissioned floor of 60 A), every plan says so, the dongle commands 60 A, nothing is told", n.dongle.active and len(req) >= 6 and set(req) == {60}
      and n.dongle.cmd == 60 and n.alerts() == [] and n.clean(), f"{req} {n.dongle.cmd} {n.result()!r}")
n, gap = auto_restart("recorder", 240.0)
check("9.2 restart 01:01 to 01:05 in Auto mode when the statistics window is full again at once (it reloads from the recorder): the plan is back at the next 5 minute mark (silence at most 10 minutes) and the lease goes on",
      n.dongle.active and n.dongle.end_log == [] and gap <= 660, f"gap {gap} {n.dongle.end_log}")
n, gap = auto_restart("empty", 240.0, charge_text=CHARGE_TEXT)
lost = [k for _t, k in n.dongle.end_log]
print(f"  FINDING  Auto mode, restart 01:01 to 01:05, the 15 minute peak window empty after the restart: no plan for {round(gap / 60, 1)} minutes (the dongle's bound is 20), lease ended by the dongle: {lost or 'no'}")
if not APPLIED:
    check("9.3 FINDING (rests on an assumption about the real statistics sensor, case for the isolated Home Assistant): with an EMPTY peak window after the restart the first request waits for coverage 0.9 (13.5 minutes), so the plan is silent for the whole 20 minutes of the dongle's bound or longer",
          gap >= 1190 or "PLAN_LOST" in lost, f"gap {gap} {lost}")
    n, gap = auto_restart("empty", 420.0, charge_text=CHARGE_TEXT)
    lost = [k for _t, k in n.dongle.end_log]
    check("9.4 FINDING: the same restart lasting 7 minutes: the dongle ends the lease by itself (plan lost, latch set) and the rest of the night is the inverter's own charge", "PLAN_LOST" in lost and n.dongle.latch, f"gap {gap} {lost}")
n, gap = auto_restart("empty", 240.0, charge_text=HOLD_TEXT)
check("9.5 PROPOSAL (not applied, owner and review decide): while a lease is running and its commanded current is readable, a request with no previous value holds the commanded current (never a raise, never below the floor); with the empty window the plan is back at the next mark (10 minutes) and the lease goes on",
      n.dongle.active and n.dongle.end_log == [] and gap <= 660 and n.dongle.cmd == 60, f"gap {gap} {n.dongle.end_log} {n.dongle.cmd}")
n, gap = auto_restart("empty", 420.0, charge_text=HOLD_TEXT)
check("9.6 PROPOSAL: the 7 minute restart no longer loses the lease", n.dongle.active and n.dongle.end_log == [] and gap <= 900, f"gap {gap} {n.dongle.end_log}")

print("\n  CASES FOR THE ISOLATED REAL HOME ASSISTANT (what this model cannot prove): the order in which template sensors re-render at the minute tick (the model tries 0 and 1 s); the false-to-true edge of the nightly template trigger; "
      "the restore of helpers after a crash and the 15 minute save; the time the ESPHome link needs after a restart; wait_template and delay timing across a restart; trigger.from_state when an entity comes back from "
      "unavailable; the statistics sensor of the automatic law after a restart (Auto mode: coverage of the 15 minute peak window, a raise is not taken until it is 0.9 full); the companion app message for a quiet INFO alert.")
T.finish()
if FAILURES:
    sys.exit(1)
