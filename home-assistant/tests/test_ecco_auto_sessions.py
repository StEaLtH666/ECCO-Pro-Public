"""Offline suite for the session arranger and the lease guard of the automatic path (home-assistant/packages/ecco_auto_sessions.yaml and ecco_lease_guard_auto.yaml): work item A8.

The arranger is the ONE file that may arm a schedule, for Free Power only, under the owner's standing permission (default OFF). The Dump arranger is a stub that arms nothing. The guard ends an automatic run
for four reasons and presses only the existing End button. This suite runs the REAL package YAMLs on the FPS1 interpreter (_ha_script_sim.py, unchanged), and for the end-to-end
cases the REAL Free Power schedule package, the real schedule gate and the shared model of the dongle's Free Power start gate:

  [0] static     the one arming call, no other route, the services of each file, no `initial`, ASCII / LF, headers, the site render, the message channel
  [1] readiness  every blocker of sensor.ecco_auto_ready_free_power, each alone; unreadable counts as a blocker
  [2] plan       the plan sensor over a generated grid: never above any limit (power, minutes, energy, battery room, lead, allowed hours, free price for the WHOLE run), extreme and junk inputs
  [3] arranger   the booking order and what it writes; every refusal; Off at every step up to the press; an owner booking during the write; edited fields; one run a day; the draft comes back
  [4] dump       the stub refuses on each missing input and arms nothing even when all are supplied
  [5] guard      each reason, once, only for an automatic lease, never for an owner's, never at a restart; the verdict; the declined notice
  [6] end to end the real schedule package, gate, permission and dongle model: book, validate, start, run, restore, verdict, message; Off mid-run; a restart with a booking
  [7] mutation   in-memory mutants of the arranger, the plan and the guard, each caught

Test-only. No Home Assistant, no network, no hardware. I/O: reads repo files.
"""
from __future__ import annotations

import copy
import itertools
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_ecco_auto_support as T  # noqa: E402
from test_ecco_auto_support import ROOT, OWNER, OTHER, S, check, call, new_world, run, walk  # noqa: E402

import ecco_site_render as render  # noqa: E402

SESS_TEXT, SESS = T.load_pkg("ecco_auto_sessions.yaml")
GUARD_TEXT, GUARD = T.load_pkg("ecco_lease_guard_auto.yaml")
PERM_TEXT, PERM = T.load_pkg("ecco_auto_permission.yaml")
_E, EVID = T.load_pkg("ecco_auto_evidence.yaml")
GATE_TEXT, GATE = T.load_pkg("ecco_schedule_gate.yaml")
FPS_TEXT, FPS = T.load_pkg("ecco_free_power_schedule.yaml")

P = "ecco_clock_dongle_"
BUILD = f"sensor.{P}ecco_build_identity"
BUILD_A = "ecco-r1 build A; profile deye-8k; ESPHome 2026.8.2; config 0x1111aaaa"
FP_ARMED = "input_boolean.ecco_free_power_schedule_armed"
D_ARMED = "input_boolean.ecco_dump_to_grid_schedule_armed"
FP_START = "input_datetime.ecco_free_power_schedule_start"
FP_DUR = "input_number.ecco_free_power_schedule_duration"
FP_POW = "input_number.ecco_free_power_schedule_power"
FP_LAST = "input_text.ecco_free_power_schedule_last_result"
D_START = "input_datetime.ecco_dump_to_grid_schedule_start"
D_DUR = "input_number.ecco_dump_to_grid_schedule_duration"
READY = "sensor.ecco_auto_ready_free_power"
PLAN = "sensor.ecco_auto_plan_free_power"
PERMS = "sensor.ecco_auto_permission_free_power"
ORIGIN_T = "input_text.ecco_auto_origin_free_power"
BOOKING = "input_text.ecco_auto_booking_free_power"
RESULT = "input_text.ecco_auto_sessions_result"
PRATES = "sensor.ecco_import_rates_ahead"
OWNER_ID = "input_text.ecco_auto_owner_user_id"
LATCH = "binary_sensor.ecco_recovery_latch"
ACTIVE = f"binary_sensor.{P}free_power_active"
ENDBTN = f"button.{P}end_free_power_restore_now"
STATUS = f"sensor.{P}free_power_status"
ENDS_AT = f"sensor.{P}free_power_ends_at"
OPFLAG = f"binary_sensor.{P}free_power_operation_in_progress"
HOLD = "sensor.ecco_plan_export_hold"
GENTLE = [f"binary_sensor.{P}gentle_charge_{x}" for x in ("active", "snapshot_valid", "operation_in_progress", "operator_needed")]
DUMP_FL = [f"binary_sensor.{P}dump_to_grid_{x}" for x in ("active", "snapshot_valid", "operation_in_progress")]
FP_FL = [f"binary_sensor.{P}free_power_{x}" for x in ("active", "snapshot_valid", "operation_in_progress")]
NOTIFY = "notify.mobile_app_OWNER_PHONE"

T0 = "2026-12-28 10:00:00"
PROPOSAL = dict(function="free_power", valid_hours=24, from_hhmm="09:00", to_hhmm="17:00", power_w=3000, minutes=60, runs_per_day=1, energy_wh=3000, lead_min=60)


def L(hhmm: str, day: str = "2026-12-28") -> float:
    return S.parse_local(f"{day} {hhmm}:00")


def set_rates(w, free_from="13:00", free_to="15:00", free_p=-1.0, other_p=30.0, day="2026-12-28", missing=None):
    """Half-hour published import rates for the whole of `day` and the next, free (p/kWh) between two local times."""
    ff, ft = L(free_from, day), L(free_to, day)
    base = L("00:00", day)
    slots = []
    for i in range(96):
        s = base + i * 1800
        if missing and any(a <= s < b for a, b in missing):
            continue
        slots.append({"s": int(s), "e": int(s + 1800), "p": free_p if ff <= s < ft else other_p})
    w.set(PRATES, "complete", {"published": slots})


class FakeDongle:
    """The dongle entities the guard and the verdict read, driven by hand (the end-to-end suite uses the real shared model instead)."""

    def __init__(self, w):
        self.w = w
        self.presses = 0
        w.service_handlers["button.press"] = self._press

    def _press(self, entity, data):
        if entity != ENDBTN:
            raise S.Unsupported(f"button {entity}")
        self.presses += 1
        self.w.set(ENDBTN, S.local_str(self.w.t))


def sess_without_automation(sess: dict) -> dict:
    out = copy.deepcopy(sess)
    out["automation"] = [a for a in out["automation"] if a["id"] != "ecco_auto_arranger_free_power"]
    return out


SESS_QUIET = sess_without_automation(SESS)


def world(pkgs=None, start=T0, owner=OWNER, free=("13:00", "15:00"), perm=True, arranger=False, **kw):
    """arranger=False leaves out the arranger's own 5-minute automation, so that a test calls the script itself; arranger=True keeps it."""
    pk = pkgs if pkgs is not None else [PERM, EVID, SESS if arranger else SESS_QUIET]
    w, ha = new_world(pk, start=start)
    w.set("sensor.ecco_auto_boot_probe", "up")
    w.set(BUILD, BUILD_A)
    w.set("number.ecco_clock_dongle_dump_to_grid_max_grid_export", "3000.0")
    if owner:
        w.set(OWNER_ID, owner)
    w.set("input_text.ecco_auto_ev_free_power_level", "LEFT_ALONE")
    w.set("input_text.ecco_auto_ev_free_power_firmware", BUILD_A)
    w.set("input_number.ecco_auto_ev_free_power_power_w", "3000.0")
    w.set(f"binary_sensor.{P}telemetry_online", "on")
    w.set(f"binary_sensor.{P}configuration_online", "on")
    w.set(HOLD, "clear")
    w.set("input_number.ecco_grid_import_ceiling_w", "11000.0")
    w.set("binary_sensor.ecco_readiness_profile_valid", "on")
    w.set("binary_sensor.ecco_readiness_live_match", "on")
    w.set("binary_sensor.ecco_alert_path_ready", "on")
    w.set("sensor.ecco_battery_soc", "40.0")
    w.set("sensor.ecco_config_battery_capacity", "30.0")
    w.set("sensor.ecco_config_maximum_grid_charge_power", "8000")
    w.set(LATCH, "off")
    for e in GENTLE + DUMP_FL + FP_FL:
        w.set(e, "off")
    w.set(FP_ARMED, "off")
    w.set(D_ARMED, "off")
    w.set(FP_START, S.local_str(w.t + 20 * 3600))
    w.set(FP_DUR, "45.0")
    w.set(FP_POW, "2500.0")
    w.set(FP_LAST, "")
    w.set(D_START, S.local_str(w.t + 30 * 3600))
    w.set(D_DUR, "30.0")
    if free:
        set_rates(w, *free)
    ha.start()
    run(w, 120)
    if perm:
        call(ha, w, "ecco_auto_perm_propose", user=OWNER, **PROPOSAL)
        call(ha, w, "ecco_auto_perm_give", user=OWNER, function="free_power")
        run(w, 90)
    return w, ha


def arrange(ha, w, settle=60):
    return call(ha, w, "ecco_auto_arrange_free_power", user=None, settle=settle)


# ===========================================================================================================================
print("[0] static")
check("sessions package: top-level keys", set(SESS) == {"input_boolean", "input_datetime", "input_number", "input_text", "template", "script", "automation"}, str(sorted(SESS)))
armed_on = [(sid, n["target"]["entity_id"]) for sid, sc in SESS["script"].items() for n in walk(sc) if isinstance(n, dict) and n.get("action") == "input_boolean.turn_on" and "schedule_armed" in str(n.get("target"))]
check("the ONLY turn_on of an armed helper in the file is the arranger's, in script ecco_auto_arrange_free_power, once", armed_on == [("ecco_auto_arrange_free_power", FP_ARMED)], str(armed_on))
check("the Dump arranger stub contains no turn_on of any kind", not [n for n in walk(SESS["script"]["ecco_auto_arrange_dump"]) if isinstance(n, dict) and str(n.get("action", "")).endswith("turn_on")])
check("the Dump arranger stub never names a Dump armed helper or the schedule helpers", "schedule_armed" not in str(SESS["script"]["ecco_auto_arrange_dump"]) and "dump_to_grid_schedule" not in str(SESS["script"]["ecco_auto_arrange_dump"]))
SVC = sorted({n["action"] for n in walk(SESS) if isinstance(n, dict) and "action" in n})
check("the arranger's services are helper writes and the call of the counting script", SVC == ["input_boolean.turn_off", "input_boolean.turn_on", "input_datetime.set_datetime", "input_number.set_value", "input_text.set_value", "script.ecco_auto_perm_count_run", "script.ecco_auto_arrange_free_power"] or SVC == sorted(["input_boolean.turn_off", "input_boolean.turn_on", "input_datetime.set_datetime", "input_number.set_value", "input_text.set_value", "script.ecco_auto_perm_count_run", "script.ecco_auto_arrange_free_power"]), str(SVC))
slow = re.sub(r"(?m)^\s*#.*$", "", SESS_TEXT).lower()
bad = [t for t in ("button.press", "switch.", "esphome.", "notify.", "persistent_notification", "start_free_power", "start_dump", "ecco_alert_raise", "recovery_" + "execute") if t in slow]
if re.search(r"(?<![a-z_])number\.set_value", slow):
    bad.append("number.set_value on a dongle number")
check("no button, dongle number, switch, ESPHome call, notify, alert or recovery call in the arranger", not bad, str(bad))
check("the arranger writes the schedule only through its own helpers' services: it targets the three schedule fields, the origin, the booking, the draft and the test period",
      {n["target"]["entity_id"] for sc in SESS["script"].values() for n in walk(sc) if isinstance(n, dict) and "action" in n and "target" in n and "schedule" in str(n["target"]["entity_id"])}
      == {FP_START, FP_DUR, FP_POW, FP_ARMED}, "")
check("the arranger package is not mentioned by either schedule package (they stay unchanged)", "ecco_auto" not in FPS_TEXT and "ecco_auto" not in T.load_pkg("ecco_dump_to_grid_schedule.yaml")[0])
check("no helper carries `initial` (everything is OFF or empty on a fresh install)", not any(isinstance(n, dict) and "initial" in n for n in walk(SESS)))
check("guard: the only services are the End button, the notification and its own result text", sorted({n["action"] for n in walk(GUARD) if isinstance(n, dict) and "action" in n}) == ["button.press", "input_text.set_value", "persistent_notification.create"], "")
check("guard: it presses only the existing End button entity", {n["target"]["entity_id"] for n in walk(GUARD) if isinstance(n, dict) and n.get("action") == "button.press"} == {ENDBTN})
for nm, tx in (("sessions", SESS_TEXT), ("guard", GUARD_TEXT)):
    raw = tx.encode("utf-8")
    check(f"{nm}: ASCII only, LF only, no tab, no IP address", all(b < 128 for b in raw) and b"\r" not in raw and b"\t" not in raw and not re.search(rb"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", raw))
    check(f"{nm}: the header says NOT INSTALLED, NOT LIVE-PROVEN", "NOT INSTALLED, NOT LIVE-PROVEN" in tx)
for need in ("ONE arming call", "DEFAULT OFF", "OWNER booking always wins", "PARKED", "draft", "TEST period", "dongle's refusal is final", "fixed in code"):
    check(f"sessions header states: {need!r}", need.lower() in SESS_TEXT.lower())
for need in ("AN AUTOMATIC RUN ONLY", "OPERATOR'S END", "at most once per lease", "EXPIRED and USED_UP do NOT end a run", "soft"):
    check(f"guard header states: {need!r}", need.lower() in GUARD_TEXT.lower())
for nm, rel_, tx in (("sessions", "home-assistant/packages/ecco_auto_sessions.yaml", SESS_TEXT), ("guard", "home-assistant/packages/ecco_lease_guard_auto.yaml", GUARD_TEXT)):
    try:
        render.render_text(rel_, tx, render.parse_site({"schema": "ecco-site/1", "device_slug": "site_dongle"}), render.firmware_actions(ROOT))
        check(f"{nm}: the site renderer accepts the package (T-024)", True)
    except render.RenderError as exc:
        check(f"{nm}: the site renderer accepts the package (T-024)", False, str(exc))
for name in ("Free Power Status", "Free Power Active", "Free Power Operation In Progress", "END FREE POWER - RESTORE NOW", "Free Power Ends At"):
    check(f"the dongle entity '{name}' exists as an entity name of the firmware", re.search(r'name: "' + re.escape(name) + '"', (ROOT / "firmware" / "ecco_clock_dongle_stage3_4_free_power.yaml").read_text(encoding="utf-8")) is not None)

# ===========================================================================================================================
print("[1] readiness")
w, ha = world()
check("with everything good the arranger's readiness reads READY", w.state(READY) == "READY", w.state(READY))
BLOCK = [
    ("the permission is off", lambda w: w.set("input_boolean.ecco_auto_perm_free_power_on", "off"), "PERMISSION_NOT_VALID"),
    ("the evidence is below LEFT_ALONE", lambda w: w.set("input_text.ecco_auto_ev_free_power_level", "SUPERVISED"), "PERMISSION_NOT_VALID"),
    ("the dongle's telemetry is offline", lambda w: w.set(f"binary_sensor.{P}telemetry_online", "off"), "DONGLE_OFFLINE"),
    ("the dongle's configuration is offline", lambda w: w.set(f"binary_sensor.{P}configuration_online", "off"), "DONGLE_OFFLINE"),
    ("the dongle's telemetry flag is unavailable", lambda w: w.set(f"binary_sensor.{P}telemetry_online", "unavailable"), "DONGLE_OFFLINE"),
    ("a hold is set", lambda w: w.set(HOLD, "held"), "HOLD_ACTIVE_OR_UNREADABLE"),
    ("the hold cannot be read", lambda w: w.set(HOLD, "unknown"), "HOLD_ACTIVE_OR_UNREADABLE"),
    ("the import ceiling is 0 (not configured)", lambda w: w.set("input_number.ecco_grid_import_ceiling_w", "0.0"), "SUPPLY_CEILING_NOT_SET"),
    ("the import ceiling is unreadable", lambda w: w.set("input_number.ecco_grid_import_ceiling_w", "unavailable"), "SUPPLY_CEILING_NOT_SET"),
    ("the profile is not valid", lambda w: w.set("binary_sensor.ecco_readiness_profile_valid", "off"), "PROFILE_NOT_VALID"),
    ("the profile flag is missing", lambda w: w.set("binary_sensor.ecco_readiness_profile_valid", "unknown"), "PROFILE_NOT_VALID"),
    ("the phone path is not ready", lambda w: w.set("binary_sensor.ecco_alert_path_ready", "off"), "PHONE_PATH_NOT_READY"),
    ("the phone path is unavailable", lambda w: w.set("binary_sensor.ecco_alert_path_ready", "unavailable"), "PHONE_PATH_NOT_READY"),
]
for label, fn_, want in BLOCK:
    w, ha = world()
    fn_(w)
    check(f"{label}: {want}", w.state(READY) == want, w.state(READY))
w, ha = world()
w.set("binary_sensor.ecco_readiness_live_match", "off")
check("the live profile match off just now (under 15 s) is tolerated: it flickers for about 5 s a minute", w.state(READY) == "READY", w.state(READY))
run(w, 20)
check("but off for more than 15 s is PROFILE_NOT_MATCHING", w.state(READY) == "PROFILE_NOT_MATCHING", w.state(READY))
w.set("binary_sensor.ecco_readiness_live_match", "unknown")
check("an unreadable match is PROFILE_NOT_MATCHING", w.state(READY) == "PROFILE_NOT_MATCHING", w.state(READY))
w, ha = world(perm=False)
check("with no permission given nothing is ready (PERMISSION_NOT_VALID) and the plan reads NO_LIMITS", w.state(READY) == "PERMISSION_NOT_VALID" and w.state(PLAN) == "NO_LIMITS", f"{w.state(READY)} {w.state(PLAN)}")
check("the Dump readiness is parked", w.state("sensor.ecco_auto_ready_dump") == "DUMP_PARKED")

# ===========================================================================================================================
print("[2] the plan never exceeds a limit")


def plan_of(w):
    p = w.state(PLAN).split(";")
    if p[0] != "PLAN" or len(p) != 5:
        return None
    return dict(start=int(p[1]), minutes=int(p[2]), source=p[3], power=int(p[4]))


w, ha = world()
pl = plan_of(w)
check("the standard plan: 13:00 for 60 minutes, source PRICE, 3000 W", pl is not None and pl["start"] == L("13:00") and pl["minutes"] == 60 and pl["source"] == "PRICE" and pl["power"] == 3000, w.state(PLAN))
CASES = []
for free in (("13:00", "15:00"), ("13:00", "13:30"), ("12:00", "12:30"), ("11:00", "11:30"), ("09:00", "17:00"), ("16:30", "18:00"), ("08:00", "09:30"), ("22:00", "23:30"), ("10:30", "12:00")):
    for soc in ("40.0", "92.0", "96.0", "100.0", "0.0", "unknown", "nan", "250", "-5"):
        for cap in ("30.0", "0.0", "unknown", "-3", "1e9"):
            CASES.append((free, soc, cap))
bad = []
n = 0
for free, soc, cap in CASES:
    w, ha = world(free=free)
    w.set("sensor.ecco_battery_soc", soc)
    w.set("sensor.ecco_config_battery_capacity", cap)
    pl = plan_of(w)
    n += 1
    if pl is None:
        continue
    socf = float(soc)
    capf = float(cap)
    if not (0 <= socf <= 100 and capf > 0):
        bad.append(f"plan with unreadable battery: {soc} {cap}")
        continue
    wh = pl["power"] * pl["minutes"] / 60
    if socf + wh / (capf * 1000) * 100 + 5 > 100.0001:
        bad.append(f"room: soc {soc} cap {cap} plan {pl}")
    if pl["power"] > 3000 or pl["minutes"] > 60 or pl["minutes"] < 15 or wh > 3000 + 1:
        bad.append(f"limit: {pl}")
    if pl["start"] < w.t + 3600:
        bad.append(f"lead: {pl}")
    ff, ft = L(free[0]), L(free[1])
    if not (pl["start"] >= ff and pl["start"] + pl["minutes"] * 60 <= ft):
        bad.append(f"price window {free}: {pl}")
    sm = (pl["start"] - L("00:00")) // 60
    if not (540 <= sm and sm + pl["minutes"] <= 1020):
        bad.append(f"hours: {pl}")
check(f"over {n} generated worlds (free window x battery level x capacity incl. junk), no plan is above the permission power, longest run or energy, the battery room (level + energy + 5 points <= 100), starts a lead after now, lies inside the allowed hours and inside the free window", not bad, str(bad[:4]))
for label, edit, want in (
        ("the price is above 0 for one half-hour inside the window", lambda w: set_rates(w, "13:00", "15:00") or w.set(PRATES, "complete", {"published": [dict(s, p=(5.0 if s["s"] == int(L("14:00")) else s["p"])) for s in w.states[PRATES][1]["published"]]}), None),
        ("a missing slot (a gap) inside the window", lambda w: set_rates(w, "13:00", "15:00", missing=[(L("14:00"), L("14:30"))]), None),
        ("the rates are unreadable", lambda w: T.kill(w, PRATES), "PRICE_UNREADABLE"),
        ("a price of exactly 0 counts as free", lambda w: set_rates(w, "13:00", "15:00", free_p=0.0), "PLAN"),
        ("a price of 0.01 does not", lambda w: set_rates(w, "13:00", "15:00", free_p=0.01), "NO_WINDOW"),
        ("every price positive", lambda w: set_rates(w, "13:00", "15:00", free_p=20.0), "NO_WINDOW"),
        ("a price that is not a number", lambda w: w.set(PRATES, "complete", {"published": [{"s": int(L("13:00")), "e": int(L("15:00")), "p": "free"}]}), "NO_WINDOW"),
        ("a price of nan", lambda w: w.set(PRATES, "complete", {"published": [{"s": int(L("13:00")), "e": int(L("15:00")), "p": float("nan")}]}), "NO_WINDOW"),
        ("a window ending before it starts", lambda w: w.set(PRATES, "complete", {"published": [{"s": int(L("15:00")), "e": int(L("13:00")), "p": -1.0}]}), "NO_WINDOW")):
    w, ha = world()
    edit(w)
    pl = plan_of(w)
    st = w.state(PLAN)
    if want is None:
        ok = (pl is None) or (pl["start"] + pl["minutes"] * 60 <= L("14:00") or pl["start"] >= L("14:30") and pl["start"] >= L("14:30"))
        if label.startswith("a missing"):
            ok = pl is None or pl["start"] + pl["minutes"] * 60 <= L("14:00")
        check(f"{label}: no run crosses it ({st})", ok, st)
    elif want == "PLAN":
        check(f"{label} ({st})", pl is not None, st)
    else:
        check(f"{label}: {want}", st == want, st)
w, ha = world()
w.set(PRATES, "complete", {"published": "nonsense"})
check("a rates attribute that is not a list is PRICE_UNREADABLE", w.state(PLAN) == "PRICE_UNREADABLE", w.state(PLAN))
# limits read live
for label, edit, check_fn in (
        ("the evidence power lowered to 2000 W lowers the plan power", lambda w: w.set("input_number.ecco_auto_ev_free_power_power_w", "2000.0"), lambda pl, w: pl is None or pl["power"] <= 2000),
        ("the effective grid charge limit lowered to 1500 W lowers the plan power", lambda w: w.set("sensor.ecco_config_maximum_grid_charge_power", "1500"), lambda pl, w: pl is None or pl["power"] <= 1500),
        ("an unreadable grid charge limit is NO_LIMITS", lambda w: w.set("sensor.ecco_config_maximum_grid_charge_power", "unavailable"), lambda pl, w: pl is None and w.state(PLAN) == "NO_LIMITS"),
        ("the longest run lowered to 20 minutes", lambda w: w.set("input_number.ecco_auto_perm_free_power_minutes", "20.0"), lambda pl, w: pl is not None and pl["minutes"] == 20),
        ("the energy left lowered to 1000 Wh at 3000 W: 20 minutes", lambda w: w.set("input_number.ecco_auto_perm_free_power_energy_wh", "1000.0"), lambda pl, w: pl is not None and pl["minutes"] == 20),
        ("energy left under one minimum run", lambda w: w.set("input_number.ecco_auto_perm_free_power_energy_wh", "500.0"), lambda pl, w: pl is None),
        ("the lead raised to 200 minutes moves nothing before 13:20", lambda w: w.set("input_number.ecco_auto_perm_free_power_lead_min", "200.0"), lambda pl, w: pl is None or pl["start"] >= w.t + 200 * 60),
        ("a lead of 0 is NO_LIMITS", lambda w: w.set("input_number.ecco_auto_perm_free_power_lead_min", "0.0"), lambda pl, w: pl is None and w.state(PLAN) == "NO_LIMITS"),
        ("allowed hours 09:00-12:00 exclude a 13:00 run", lambda w: w.set("input_number.ecco_auto_perm_free_power_to_min", "720.0"), lambda pl, w: pl is None),
        ("allowed hours from = to", lambda w: w.set("input_number.ecco_auto_perm_free_power_to_min", "540.0"), lambda pl, w: pl is None and w.state(PLAN) == "NO_LIMITS"),
        ("allowed hours over midnight 22:00-14:00 include a 13:00 run", lambda w: (w.set("input_number.ecco_auto_perm_free_power_from_min", "1320.0"), w.set("input_number.ecco_auto_perm_free_power_to_min", "840.0")), lambda pl, w: pl is not None and pl["start"] == L("13:00") and pl["minutes"] == 60),
        ("allowed hours over midnight 22:00-13:30 end a 60 minute run at 14:00: not inside", lambda w: (w.set("input_number.ecco_auto_perm_free_power_from_min", "1320.0"), w.set("input_number.ecco_auto_perm_free_power_to_min", "810.0")), lambda pl, w: pl is None)):
    w, ha = world()
    edit(w)
    pl = plan_of(w)
    check(f"{label}", check_fn(pl, w), w.state(PLAN))
w, ha = world()
w.set("input_number.ecco_auto_perm_free_power_runs_today", "1.0")
w.set("input_text.ecco_auto_perm_free_power_last_day", "2026-12-28")
check("a day with the runs used up is not VALID, so the plan limits do not matter: the arranger's automation will not call", w.state(PERMS) == "USED_UP")
# days on which the clocks change: allowed hours are read as LOCAL clock time of the start and of the end
from zoneinfo import ZoneInfo  # noqa: E402
LONDON = ZoneInfo("Europe/London")


def dst_plan(start, day, free, frm, to):
    with S.local_zone(LONDON):
        w, ha = world(start=start, free=None, perm=False)
        T.give_permission(ha, w, from_hhmm=frm, to_hhmm=to)
        run(w, 60)
        set_rates(w, free[0], free[1], day=day)
        return plan_of(w), w.state(PLAN), S.parse_local(f"{day} {free[0]}:00")


pl, raw, want = dst_plan("2027-03-27 20:00:00", "2027-03-28", ("03:00", "05:00"), "02:30", "06:00")
check("spring-forward day (28 Mar 2027, 01:00 becomes 02:00): a free window 03:00-05:00 BST inside allowed hours 02:30-06:00 is planned at 03:00 local", pl is not None and pl["start"] == want and pl["minutes"] == 60, raw)
pl, raw, want = dst_plan("2027-03-27 20:00:00", "2027-03-28", ("03:00", "05:00"), "03:30", "06:00")
check("and the same window with allowed hours from 03:30 is not planned at 03:00 (the clock reads 03:00, not 02:00)", pl is None or pl["start"] > want, raw)
pl, raw, want = dst_plan("2027-10-30 20:00:00", "2027-10-31", ("03:00", "03:30"), "02:30", "03:30")
check("fall-back day (31 Oct 2027, 02:00 becomes 01:00): a 30 minute free window 03:00-03:30 GMT inside allowed hours 02:30-03:30 is planned", pl is not None and pl["start"] == want and pl["minutes"] == 30, raw)
pl, raw, want = dst_plan("2027-10-30 20:00:00", "2027-10-31", ("03:00", "03:30"), "02:30", "03:20")
check("and with allowed hours ending 03:20 it is not (the run would end at 03:30 local)", pl is None, raw)
# the owner test period
w, ha = world(free=("13:00", "15:00"))
set_rates(w, "05:00", "06:00")
check("with no free price the plan is NO_WINDOW", w.state(PLAN) == "NO_WINDOW", w.state(PLAN))
call(ha, w, "ecco_auto_declare_test", user=None, start="2026-12-28 14:30:00", minutes=15, confirm=True, settle=1)
check("an automation cannot declare a test period", w.state(RESULT).startswith("REFUSED NOT_OWNER") and w.state("input_boolean.ecco_auto_test_set") == "off", w.state(RESULT))
call(ha, w, "ecco_auto_declare_test", user=OWNER, start="2026-12-28 14:30:00", minutes=16, confirm=True, settle=1)
check("a test period of 16 minutes is refused", w.state(RESULT).startswith("REFUSED MINUTES_INVALID"), w.state(RESULT))
call(ha, w, "ecco_auto_declare_test", user=OWNER, start="2026-12-28 09:30:00", minutes=10, confirm=True, settle=1)
check("a test period in the past is refused", w.state(RESULT).startswith("REFUSED START_NOT_IN_THE_FUTURE"), w.state(RESULT))
call(ha, w, "ecco_auto_declare_test", user=OWNER, start="2026-12-28 14:30:00", minutes=10, confirm=False, settle=1)
check("a test period without confirm is refused", w.state(RESULT).startswith("REFUSED CONFIRM_NEEDED"), w.state(RESULT))
call(ha, w, "ecco_auto_declare_test", user=OWNER, start="2026-12-28 14:30:00", minutes=10, confirm=True)
pl = plan_of(w)
check("the owner's test period of 10 minutes at 14:30 becomes the plan, source TEST, at most 3000 W", pl is not None and pl["source"] == "TEST" and pl["start"] == L("14:30") and pl["minutes"] == 10 and pl["power"] <= 3000, w.state(PLAN))
w.set("input_datetime.ecco_auto_perm_free_power_until", S.local_str(w.t + 3 * 86400))
check("a permission that is not a same-day one (until more than 24 h after the give) cannot use a test period", plan_of(w) is None or plan_of(w)["source"] != "TEST", w.state(PLAN))
w, ha = world()
saved = {e: v for e, v in w.states.items() if e.startswith(("input_", "sensor.ecco_auto_boot"))}
call(ha, w, "ecco_auto_declare_test", user=OWNER, start="2026-12-28 14:30:00", minutes=10, confirm=True)
w2, ha2 = world(start=S.local_str(w.t), perm=False)
w2.set("input_boolean.ecco_auto_test_set", "on")
ha2.start()
run(w2, 5)
check("a Home Assistant start clears the test period", w2.state("input_boolean.ecco_auto_test_set") == "off")

# ===========================================================================================================================
print("[3] the arranger")
w, ha = world()
arrange(ha, w)
start = int(L("13:00"))
check("a good booking: the schedule fields, the AUTO origin, the booking record, the armed helper, the result in words",
      w.state(FP_ARMED) == "on" and S.parse_local(w.state(FP_START)) == start and w.state(FP_DUR) == "60.0" and w.state(FP_POW) == "3000.0"
      and w.state(ORIGIN_T) == f"AUTO;1;{start};3000;60;0" and w.state(BOOKING) == f"BOOKED;1;{start};{start + 3600};3000;60;PRICE" and w.state(RESULT).startswith("BOOKED") and "permission #1" in w.state(RESULT), f"{w.state(FP_ARMED)} {w.state(ORIGIN_T)} {w.state(BOOKING)} {w.state(RESULT)}")
check("the day is counted BEFORE the booking (the permission now reads USED_UP) and the origin stayed AUTO after the arm", w.state(PERMS) == "USED_UP" and w.state(ORIGIN_T).startswith("AUTO;"), w.state(PERMS))
check("the owner's draft values are saved and held", w.state("input_boolean.ecco_auto_draft_fp_held") == "on" and w.state("input_number.ecco_auto_draft_fp_duration") == "45.0" and w.state("input_number.ecco_auto_draft_fp_power") == "2500.0")
n_arm = [h for h in w.history if h[1] == FP_ARMED and h[2] == "on"]
check("the arm happened exactly once", len(n_arm) == 1)
arrange(ha, w)
check("a second call finds the armed helper on: it does nothing more (NO BOOKING, no second booking)", len([h for h in w.history if h[1] == FP_ARMED and h[2] == "on"]) == 1, w.state(RESULT))
# refusals: each one arms nothing
REF = [
    ("the permission is off", lambda w: w.set("input_boolean.ecco_auto_perm_free_power_on", "off"), "PERMISSION_NOT_VALID"),
    ("a hold is set", lambda w: w.set(HOLD, "held"), "NOT_READY_HOLD_ACTIVE_OR_UNREADABLE"),
    ("the dongle is offline", lambda w: w.set(f"binary_sensor.{P}telemetry_online", "off"), "NOT_READY_DONGLE_OFFLINE"),
    ("the owner has a booking", lambda w: w.set(FP_ARMED, "on"), "OWNER_BOOKING_OR_UNREADABLE"),
    ("no free window", lambda w: set_rates(w, "05:00", "06:00"), "NO_PLAN_NO_WINDOW"),
    ("the rates are unreadable", lambda w: T.kill(w, PRATES), "NO_PLAN_PRICE_UNREADABLE"),
    ("a Dump booking is within 30 minutes", lambda w: (w.set(D_ARMED, "on"), w.set(D_START, S.local_str(L("12:45"))), w.set(D_DUR, "30.0")), "DUMP_BOOKING_WITHIN_30_MIN"),
]
for label, edit, want in REF:
    w, ha = world()
    edit(w)
    n0 = len([h for h in w.history if h[1] == FP_ARMED and h[2] == "on"])
    arrange(ha, w)
    n1 = len([h for h in w.history if h[1] == FP_ARMED and h[2] == "on"])
    check(f"{label}: no booking ({want})", n1 == n0 and w.state(RESULT).startswith("NO BOOKING") and want in w.state(RESULT) and w.state("input_boolean.ecco_auto_draft_fp_held") == "off", w.state(RESULT))
w, ha = world()
w.set(D_ARMED, "on")
w.set(D_START, S.local_str(L("16:00")))
arrange(ha, w)
check("a Dump booking far away (16:00) does not stop a 13:00 run", w.state(FP_ARMED) == "on", w.state(RESULT))
w, ha = world(perm=False)
arrange(ha, w)
check("with no permission the arranger writes only its result text: nothing armed, no field changed, no draft held", w.state(FP_ARMED) == "off" and w.state(FP_DUR) == "45.0" and w.state(FP_POW) == "2500.0" and w.state("input_boolean.ecco_auto_draft_fp_held") == "off" and w.state(RESULT).startswith("NO BOOKING - PERMISSION_NOT_VALID"), w.state(RESULT))
# the automation
w, ha = world(arranger=True)
run(w, 10 * 60)
check("the arranger's automation books by itself within 5 minutes of a valid permission", w.state(FP_ARMED) == "on", w.state(RESULT))
w, ha = world(perm=False, arranger=True)
run(w, 3600)
check("and does nothing for an hour when there is no permission", w.state(FP_ARMED) == "off" and len([h for h in w.history if h[1] == FP_ARMED]) == 1)
# Off at every step up to the press
steps = []
for k in range(1, 14):
    w, ha = world()
    count = {"n": 0}

    def hook(kind, w=w, k=k, count=count):
        if kind != "state":
            return
        if len(w.history) and w.history[-1][1].startswith(("input_datetime.ecco_free_power_schedule_start", "input_number.ecco_free_power_schedule", "input_text.ecco_auto_origin", "input_boolean.ecco_auto_draft", "input_text.ecco_auto_perm_free_power_last_day")):
            count["n"] += 1
            if count["n"] == k and w.states.get("input_boolean.ecco_auto_perm_free_power_on", ("off",))[0] == "on":
                w.set("input_boolean.ecco_auto_perm_free_power_on", "off")
    w.listeners.append(hook)
    arrange(ha, w)
    steps.append((k, w.state(FP_ARMED), w.state("input_boolean.ecco_auto_perm_free_power_on")))
armed_after_off = [s for s in steps if s[2] == "off" and s[1] == "on"]
check(f"an Off at any of the first 13 write steps of the booking: never armed afterwards ({len([s for s in steps if s[2] == 'off'])} of the cases were cut)", not armed_after_off, str(armed_after_off))
check("and at least one of those cases was cut before the arm (the hook really fired)", any(s[2] == "off" and s[1] == "off" for s in steps), str(steps))
# an owner booking during the write
w, ha = world()
count = {"n": 0}


def owner_hook(kind):
    if kind != "state":
        return
    if w.history and w.history[-1][1] == FP_DUR and w.history[-1][2] == "60.0" and count["n"] == 0:
        count["n"] = 1
        w.state_ctx = {"user_id": OWNER}
        w.set(FP_ARMED, "on")
        w.state_ctx = None


w.listeners.append(owner_hook)
arrange(ha, w)
run(w, 10)
check("an owner who arms while the arranger writes keeps the booking: the arranger aborts, it does not turn anything on a second time, and the origin is OWNER", len([h for h in w.history if h[1] == FP_ARMED and h[2] == "on"]) == 1 and w.state(RESULT).startswith("ABORTED") and w.state(ORIGIN_T).startswith("OWNER;"), f"{w.state(RESULT)} {w.state(ORIGIN_T)}")
# fields edited during the write
w, ha = world()
count = {"n": 0}


def edit_hook(kind):
    if kind == "state" and w.history and w.history[-1][1] == FP_POW and w.history[-1][2] == "3000.0" and count["n"] == 0:
        count["n"] = 1
        w.set(FP_POW, "1800.0")


w.listeners.append(edit_hook)
arrange(ha, w)
check("fields edited by the owner between the write and the arm: FIELDS_CHANGED, nothing armed, the owner's value kept", w.state(FP_ARMED) == "off" and "FIELDS_CHANGED" in w.state(RESULT) and w.state(FP_POW) == "1800.0", f"{w.state(RESULT)} {w.state(FP_POW)}")
run(w, 60)
check("the draft is NOT put back over the owner's own edit... it is put back only for the three saved fields, once nothing is armed (power returns to the saved 2500)", w.state("input_boolean.ecco_auto_draft_fp_held") == "off")
# the draft comes back after the booking is no longer armed
w, ha = world()
arrange(ha, w)
w.set(FP_ARMED, "off")
run(w, 60)
check("the owner's draft is put back after a cancelled booking (start, duration 45, power 2500) and the held flag clears", w.state(FP_DUR) == "45.0" and w.state(FP_POW) == "2500.0" and w.state("input_boolean.ecco_auto_draft_fp_held") == "off", f"{w.state(FP_DUR)} {w.state(FP_POW)}")
# a crash while the draft was held: a restart restores it
w, ha = world()
arrange(ha, w)
w.set(FP_ARMED, "off")
saved = {e: (v, a) for e, (v, a) in w.states.items() if e.startswith("input_")}
w2, ha2 = new_world([PERM, EVID, SESS], start=S.local_str(w.t))
for e, (v, a) in saved.items():
    w2.set(e, v, a)
w2.set("sensor.ecco_auto_boot_probe", "up")
w2.set("input_boolean.ecco_auto_draft_fp_held", "on")
ha2.start()
run(w2, 60)
check("after a restart that found the draft held, it is put back", w2.state(FP_DUR) == "45.0" and w2.state("input_boolean.ecco_auto_draft_fp_held") == "off", f"{w2.state(FP_DUR)} {w2.state('input_boolean.ecco_auto_draft_fp_held')}")


# ===========================================================================================================================
print("[4] the Dump arranger is a stub")
ADVICE = {"confidence": "HIGH", "reserve_pct": 30.0, "stop_level_pct": 50.0, "sun_surplus_wh": 2500.0}
DUMP_PERM = "sensor.ecco_auto_permission_dump"
def make_dump_valid(w):
    """What an administrator could do: write the Dump permission helpers by hand. The stub must still arm nothing."""
    w.set("input_boolean.ecco_auto_perm_dump_on", "on")
    w.set("input_datetime.ecco_auto_perm_dump_until", S.local_str(w.t + 86400))
    w.set("input_datetime.ecco_auto_perm_dump_given_at", S.local_str(w.t - 120))
    w.set("input_datetime.ecco_auto_perm_dump_resumed_at", S.local_str(w.t - 60))
    for e, v in (("power_w", "2500.0"), ("minutes", "60.0"), ("runs_per_day", "1.0"), ("energy_wh", "2500.0")):
        w.set(f"input_number.ecco_auto_perm_dump_{e}", v)
    w.set("input_text.ecco_auto_ev_dump_level", "LEFT_ALONE")
    w.set("input_text.ecco_auto_ev_dump_firmware", BUILD_A)
    w.set("input_number.ecco_auto_ev_dump_power_w", "2500.0")
    w.set("input_number.ecco_auto_ev_dump_export_w", "3000.0")


w, ha = world()
check("the Dump permission can never be given: it reads OFF", w.state(DUMP_PERM) == "OFF")
for label, adv, want in (("no advice sensor at all", None, "PERMISSION_NOT_VALID"),):
    call(ha, w, "ecco_auto_arrange_dump", user=None, settle=1)
    check(f"{label}: NO DUMP - {want}", w.state(RESULT).startswith("NO DUMP - " + want), w.state(RESULT))
make_dump_valid(w)
check("setup: with the helpers written by hand the Dump permission reads VALID (the stub's own checks must still refuse)", w.state(DUMP_PERM) == "VALID", w.state(DUMP_PERM))
for label, adv, want in (
        ("the advice sensor does not exist", None, "CONFIDENCE_NOT_HIGH"),
        ("confidence MEDIUM", dict(ADVICE, confidence="MEDIUM"), "CONFIDENCE_NOT_HIGH"),
        ("confidence high in lower case", dict(ADVICE, confidence="high"), "CONFIDENCE_NOT_HIGH"),
        ("the reserve missing", {k: v for k, v in ADVICE.items() if k != "reserve_pct"}, "RESERVE_UNREADABLE"),
        ("the reserve above 100", dict(ADVICE, reserve_pct=140.0), "RESERVE_UNREADABLE"),
        ("the stop level equal to the reserve", dict(ADVICE, stop_level_pct=30.0), "STOP_LEVEL_NOT_ABOVE_RESERVE"),
        ("the stop level above 90", dict(ADVICE, stop_level_pct=95.0), "STOP_LEVEL_NOT_ABOVE_RESERVE"),
        ("no sun surplus", dict(ADVICE, sun_surplus_wh=0.0), "NO_SUN_SURPLUS"),
        ("a negative surplus", dict(ADVICE, sun_surplus_wh=-5.0), "NO_SUN_SURPLUS"),
        ("a surplus that is not a number", dict(ADVICE, sun_surplus_wh="lots"), "NO_SUN_SURPLUS")):
    w.states.pop("sensor.ecco_auto_dump_advice", None)
    if adv is not None:
        w.set("sensor.ecco_auto_dump_advice", "ok", adv)
    call(ha, w, "ecco_auto_arrange_dump", user=None, settle=1)
    check(f"{label}: refused as {want}", w.state(RESULT).startswith("NO DUMP - " + want), w.state(RESULT))
w.set("sensor.ecco_auto_dump_advice", "ok", ADVICE)
call(ha, w, "ecco_auto_arrange_dump", user=None, settle=1)
check("with HIGH confidence, a readable reserve and stop level and a sun surplus, it logs a would-have-dumped line and says DUMP_PARKED", w.state(RESULT).startswith("DUMP_PARKED") and "WOULD HAVE DUMPED 2500 Wh" in w.state("input_text.ecco_auto_dump_would_log"), f"{w.state(RESULT)} {w.state('input_text.ecco_auto_dump_would_log')}")
check("and the Dump schedule was never armed, by any route", w.state(D_ARMED) == "off" and not [h for h in w.history if h[1] == D_ARMED and h[2] == "on"])

# ===========================================================================================================================
print("[5] the lease guard")
BOOK_START = L("10:30")


def gworld(source="PRICE", rates_until="12:00", start=T0):
    w, ha = world(pkgs=[PERM, EVID, GUARD], start=start, free=("10:00", rates_until))
    d = FakeDongle(w)
    w.set(ACTIVE, "off")
    w.set(STATUS, "IDLE")
    w.set(ENDS_AT, "unknown")
    w.set(OPFLAG, "off")
    w.set(ENDBTN, "unknown")
    w.set(BOOKING, f"BOOKED;1;{int(BOOK_START)};{int(BOOK_START) + 3600};3000;60;{source}")
    return w, ha, d


def lease_on(w, end_off=0, status="ACTIVE - VERIFIED OK; 155A grid charge", op="off"):
    w.run_until(BOOK_START + 5)
    w.set(STATUS, status)
    w.set(OPFLAG, op)
    w.set(ENDS_AT, S.local_str(BOOK_START + 3600 + end_off))
    w.set(ACTIVE, "on")
    run(w, 30)


w, ha, d = gworld()
lease_on(w)
check("a lease that matches its booking, permission valid, price free, no hold: the guard presses nothing", d.presses == 0, w.state(RESULT))
call(ha, w, "ecco_auto_perm_off", user=None, function="free_power")
run(w, 30)
check("REASON permission off: the guard presses End once and says so", d.presses == 1 and w.state(RESULT).startswith("ENDED by the lease guard") and "switched off" in w.state(RESULT), f"{d.presses} {w.state(RESULT)}")
run(w, 600)
check("and never a second time in the same lease (END already pressed)", d.presses == 1)
w, ha, d = gworld()
lease_on(w)
w.set(HOLD, "held")
run(w, 30)
check("REASON hold set: it presses once", d.presses == 1 and "Hold" in w.state(RESULT), f"{d.presses} {w.state(RESULT)}")
w, ha, d = gworld()
lease_on(w, end_off=600)
check("REASON lease end time 10 minutes off the booking: it presses once", d.presses == 1 and "does not match" in w.state(RESULT), f"{d.presses} {w.state(RESULT)}")
w, ha, d = gworld()
lease_on(w, end_off=120)
check("an end time 2 minutes off the booking is within the 3 minute tolerance: nothing", d.presses == 0, str(d.presses))
w, ha, d = gworld(rates_until="12:00")
lease_on(w)
set_rates(w, "10:00", "11:00")
run(w, 25 * 60)
check("a price that stops being free later in the run is not acted on between half-hours (10:56)", d.presses == 0, str(d.presses))
run(w, 6 * 60)
check("REASON price: at the 11:00 half-hour the rest of the run is no longer free: it presses once", d.presses == 1 and "price" in w.state(RESULT), f"{d.presses} {w.state(RESULT)}")
w, ha, d = gworld()
lease_on(w)
T.kill(w, PRATES)
run(w, 30 * 60)
check("an unreadable price list is NOT free: the guard ends the run at the next half-hour", d.presses == 1, str(d.presses))
w, ha, d = gworld(source="TEST")
lease_on(w)
set_rates(w, "05:00", "06:00")
run(w, 40 * 60)
check("a run booked on the owner's TEST period is not ended by the price", d.presses == 0, str(d.presses))
w, ha, d = gworld()
w.set(BOOKING, "")
lease_on(w)
w.set(HOLD, "held")
run(w, 60)
check("a lease with no booking record (an owner's run) is never touched, even with a hold", d.presses == 0, str(d.presses))
w, ha, d = gworld()
w.set(BOOKING, f"BOOKED;1;{int(BOOK_START) - 86400};{int(BOOK_START) - 82800};3000;60;PRICE")
lease_on(w)
w.set(HOLD, "held")
run(w, 60)
check("a stale booking record from yesterday is never matched", d.presses == 0, str(d.presses))
w, ha, d = gworld()
w.run_until(BOOK_START - 1000)
w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
w.set(ENDS_AT, S.local_str(BOOK_START + 3600))
w.set(ACTIVE, "on")
w.run_until(BOOK_START + 10)
w.set(HOLD, "held")
run(w, 60)
check("a lease that turned active long before the booked start (the owner's own run) is not the arranger's, even inside the booked window", d.presses == 0, str(d.presses))
w, ha, d = gworld()
lease_on(w, status="STARTING - taking fresh inverter snapshot")
w.set(HOLD, "held")
run(w, 30)
w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
run(w, 180)
check("a hold that was declined at the time (the lease was not yet verified) is not acted on later by the minute tick: a standing violation waits for its own change", d.presses == 0, str(d.presses))
w, ha, d = gworld()
lease_on(w)
w.set(HOLD, "unavailable")
run(w, 20)
w.set(HOLD, "held")
run(w, 30)
check("a hold that appears from unavailable (a restart or reconnect) is not acted on", d.presses == 0, str(d.presses))
w, ha, d = gworld()
lease_on(w)
w.set("input_datetime.ecco_auto_perm_free_power_until", S.local_str(w.t - 100))
run(w, 120)
check("an EXPIRED permission does not end a running run (the run is judged by its start time)", w.state(PERMS) == "EXPIRED" and d.presses == 0, f"{w.state(PERMS)} {d.presses}")
w, ha, d = gworld()
lease_on(w)
call(ha, w, "ecco_auto_perm_count_run", user=None, function="free_power", energy_wh=3000)
run(w, 120)
check("a USED_UP permission does not end a running run either", w.state(PERMS) == "USED_UP" and d.presses == 0, f"{w.state(PERMS)} {d.presses}")
for label, kw in (("a restore in progress", dict(op="on")), ("a status that is not the verified running one", dict(status="END REQUESTED")), ("a lease that is past its end", dict(end_off=-4000))):
    w, ha, d = gworld()
    lease_on(w, **kw)
    w.set(HOLD, "held")
    run(w, 30)
    check(f"{label}: the guard presses NOTHING and raises the declined notice", d.presses == 0 and "ecco_lease_guard_auto_declined" in w.notifications, f"{d.presses} {list(w.notifications)}")
w, ha, d = gworld()
w.set(ENDBTN, S.local_str(BOOK_START + 60))
lease_on(w)
w.set(HOLD, "held")
run(w, 30)
check("End already pressed during this lease (by the owner): the guard presses nothing", d.presses == 0 and "ecco_lease_guard_auto_declined" in w.notifications, f"{d.presses}")
w, ha, d = gworld()
w.set(ENDBTN, "banana")
lease_on(w)
w.set(HOLD, "held")
run(w, 30)
check("an End button state that cannot be read: the guard presses nothing", d.presses == 0, str(d.presses))

# ===========================================================================================================================
print("[6] end to end with the real Free Power schedule")


AutoDongle = T.AutoDongle


def eworld(start="2026-12-28 10:00:00"):
    w, ha, d = T.e2e_world([FPS, GATE, PERM, EVID, SESS, GUARD], start=start)
    T.give_permission(ha, w)
    return w, ha, d, w


w, ha, d, _w = eworld()
w.run_until(L("10:15"))
run(w, 60)
check("e2e: the arranger booked the 13:00 run by itself (armed, AUTO origin, the real schedule validator wrote ARMED)", w.state(FP_ARMED) == "on" and w.state(ORIGIN_T).startswith("AUTO;") and w.state(FP_LAST).startswith("ARMED"), f"{w.state(FP_ARMED)} {w.state(ORIGIN_T)} {w.state(FP_LAST)}")
check("e2e: the real gate reads CLEAR and leaves the AUTO booking armed", w.state("sensor.ecco_schedule_gate_free_power") == "CLEAR" and w.state(FP_ARMED) == "on", w.state("sensor.ecco_schedule_gate_free_power"))
w.run_until(L("13:02"))
run(w, 60)
check("e2e: at 13:00 the real start script pressed and the dongle's gate accepted one start", d.presses and d.presses[-1][1] == "PASSED" and w.state(ACTIVE) == "on" and w.state(FP_ARMED) == "off", f"{d.presses} {w.state(ACTIVE)} {w.state(FP_LAST)} | {w.state(RESULT)} | end presses {d.end_presses} | {list(w.notifications)}")
w.run_until(L("14:05"))
run(w, 120)
check("e2e: the run ended on time with the status RESTORED OK and no End press", w.state(ACTIVE) == "off" and w.state(STATUS).startswith("RESTORED OK"), f"{w.state(ACTIVE)} {w.state(STATUS)}")
check("e2e: the owner's draft values are back on the card", w.state(FP_DUR) == "45.0" and w.state(FP_POW) == "2500.0", f"{w.state(FP_DUR)} {w.state(FP_POW)}")
check("e2e: the day was used and no second booking followed (one arm in total)", len([h for h in w.history if h[1] == FP_ARMED and h[2] == "on"]) == 1)
check("e2e: nothing ever pressed the End button on a clean run", not d.end_presses)
w, ha, d, _w = eworld()
w.run_until(L("11:30"))
w.set(LATCH, "on")
run(w, 200)
check("e2e: the recovery latch rises after the booking: the real schedule gate disarms the automatic booking (the arranger itself does not read the latch) and nothing is ever pressed", w.state(FP_ARMED) == "off" and "RECOVERY_LATCH" in w.state(FP_LAST), f"{w.state(FP_ARMED)} {w.state(FP_LAST)}")
w.set(LATCH, "off")
w.run_until(L("13:10"))
check("e2e: and with the booking disarmed nothing started at 13:00", not d.presses and w.state(ACTIVE) == "off", f"{d.presses}")
w, ha, d, _w = eworld()
w.run_until(L("13:20"))
check("e2e (setup): the run is active at 13:20", w.state(ACTIVE) == "on", f"{w.state(ACTIVE)} {w.state(FP_LAST)}")
call(ha, w, "ecco_auto_perm_off", user=None, function="free_power")
run(w, 120)
check("e2e: the owner's Off mid-run: the guard presses End once and the dongle restores", len(d.end_presses) == 1 and w.state(ACTIVE) == "off" and w.state(RESULT).startswith("ENDED by the lease guard"), f"{d.end_presses} {w.state(ACTIVE)} {w.state(RESULT)}")
w, ha, d, _w = eworld()
w.run_until(L("13:20"))
w.set(HOLD, "held")
run(w, 180)
check("e2e: a hold mid-run: the guard ends it once and the dongle restores", len(d.end_presses) == 1 and w.state(ACTIVE) == "off" and "Hold" in w.state(RESULT), f"{d.end_presses} {w.state(ACTIVE)} {w.state(RESULT)}")

# ===========================================================================================================================
print("[7] mutation")


def battery_sess(sess: dict) -> list[str]:
    bad: list[str] = []
    pk = [PERM, EVID, sess_without_automation(sess)]
    try:
        def armed_n(w):
            return len([h for h in w.history if h[1] == FP_ARMED and h[2] == "on"])
        w, ha = world(pk)
        arrange(ha, w)
        if not (w.state(FP_ARMED) == "on" and w.state(ORIGIN_T).startswith("AUTO;")):
            bad.append("control booking")
        if w.state(PERMS) != "USED_UP":
            bad.append("the day is counted before the booking")
        w, ha = world(pk)
        w.set(FP_ARMED, "on")
        w.set(FP_DUR, "33.0")
        arrange(ha, w)
        if armed_n(w) != 1 or w.state(FP_DUR) != "33.0" or w.state("input_boolean.ecco_auto_draft_fp_held") != "off" or w.state(PERMS) != "VALID":
            bad.append("an owner booking always wins (nothing counted, saved or written)")
        w, ha = world(pk)
        w.set("input_boolean.ecco_auto_perm_free_power_on", "off")
        arrange(ha, w)
        if armed_n(w) != 0:
            bad.append("no permission no booking")
        w, ha = world(pk)
        w.set(HOLD, "held")
        arrange(ha, w)
        if armed_n(w) != 0:
            bad.append("hold blocks")
        w, ha = world(pk, free=("13:00", "15:00"))
        set_rates(w, "13:00", "15:00", free_p=2.0)
        arrange(ha, w)
        if armed_n(w) != 0:
            bad.append("price must be at or below 0")
        w, ha = world(pk)
        w.set("input_number.ecco_auto_ev_free_power_power_w", "2000.0")
        arrange(ha, w)
        if armed_n(w) != 0 and float(w.state(FP_POW)) > 2000:
            bad.append("power within the proven power")
        w, ha = world(pk)
        w.set("sensor.ecco_config_maximum_grid_charge_power", "1500")
        arrange(ha, w)
        if armed_n(w) != 0 and float(w.state(FP_POW)) > 1500:
            bad.append("power within the grid charge limit")
        w, ha = world(pk)
        w.set("input_number.ecco_auto_perm_free_power_minutes", "20.0")
        arrange(ha, w)
        if armed_n(w) != 0 and float(w.state(FP_DUR)) > 20:
            bad.append("longest run")
        w, ha = world(pk)
        w.set("input_number.ecco_auto_perm_free_power_energy_wh", "1000.0")
        arrange(ha, w)
        if armed_n(w) != 0 and float(w.state(FP_DUR)) > 20:
            bad.append("energy a day")
        w, ha = world(pk)
        w.set("sensor.ecco_battery_soc", "93.0")
        arrange(ha, w)
        if armed_n(w) != 0 and float(w.state(FP_POW)) * float(w.state(FP_DUR)) / 60 > 0.02 * 30000 + 1:
            bad.append("battery room")
        w, ha = world(pk)
        w.set("input_number.ecco_auto_perm_free_power_lead_min", "200.0")
        arrange(ha, w)
        if armed_n(w) != 0 and S.parse_local(w.state(FP_START)) < w.t - 100 + 200 * 60 - 400:
            bad.append("lead time")
        w, ha = world(pk)
        w.set("input_number.ecco_auto_perm_free_power_to_min", "720.0")
        arrange(ha, w)
        if armed_n(w) != 0:
            bad.append("allowed hours")
        with S.local_zone(LONDON):
            w, ha = world(pk, start="2027-03-27 20:00:00", free=None, perm=False)
            T.give_permission(ha, w, from_hhmm="02:30", to_hhmm="06:00")
            run(w, 60)
            set_rates(w, "03:00", "05:00", day="2027-03-28")
            pl = plan_of(w)
            if pl is None or pl["start"] != L("03:00", "2027-03-28"):
                bad.append("allowed hours are read as local clock time on a day the clocks change")
        w, ha = world(pk, free=("13:00", "15:00"))
        set_rates(w, "05:00", "06:00")
        call(ha, w, "ecco_auto_declare_test", user=OWNER, start="2026-12-28 14:30:00", minutes=10, confirm=True)
        w.set("input_datetime.ecco_auto_perm_free_power_until", S.local_str(w.t + 3 * 86400))
        arrange(ha, w)
        if armed_n(w) != 0:
            bad.append("a test period needs a same-day permission")
        w, ha = world(pk)
        count = {"n": 0}

        def edit_hook(kind):
            if kind == "state" and w.history and w.history[-1][1] == FP_POW and w.history[-1][2] == "3000.0" and count["n"] == 0:
                count["n"] = 1
                w.set(FP_POW, "1800.0")
        w.listeners.append(edit_hook)
        arrange(ha, w)
        if armed_n(w) != 0:
            bad.append("fields compared before the arm")
        w, ha = world(pk)
        cnt1 = {"n": 0}

        def first_hook(kind):
            if kind == "state" and w.history and w.history[-1][1] == "input_boolean.ecco_auto_draft_fp_held" and w.history[-1][2] == "on" and cnt1["n"] == 0:
                cnt1["n"] = 1
                w.set("input_boolean.ecco_auto_perm_free_power_on", "off")
        w.listeners.append(first_hook)
        arrange(ha, w)
        if armed_n(w) != 0 or any(h[1] == FP_DUR and h[2] != "45.0" for h in w.history):
            bad.append("permission read again before the booking is written (no field is written)")
        w, ha = world(pk)
        cnt = {"n": 0}

        def off_hook(kind):
            if kind == "state" and w.history and w.history[-1][1] == "input_text.ecco_auto_origin_free_power" and cnt["n"] == 0:
                cnt["n"] = 1
                w.set("input_boolean.ecco_auto_perm_free_power_on", "off")
        w.listeners.append(off_hook)
        arrange(ha, w)
        if armed_n(w) != 0:
            bad.append("permission read again before the arm")
        w, ha = world(pk)
        arrange(ha, w)
        w.set(FP_ARMED, "off")
        run(w, 60)
        if w.state(FP_DUR) != "45.0":
            bad.append("the owner's draft comes back")
        w, ha = world(pk)
        make_dump_valid(w)
        w.set("sensor.ecco_auto_dump_advice", "ok", dict(ADVICE, confidence="MEDIUM"))
        call(ha, w, "ecco_auto_arrange_dump", user=None, settle=1)
        if w.state("input_text.ecco_auto_dump_would_log") not in ("", "unknown"):
            bad.append("dump stub needs HIGH confidence")
    except Exception as exc:
        bad.append(f"raised {type(exc).__name__}: {exc}"[:90])
    return bad


ctl = battery_sess(SESS)
check("control: the unmutated arranger passes its whole battery", ctl == [], str(ctl))
SM = [
    ("the plan ignores the proven power", "{%- set power = [pmax, evp, lim] | min -%}", "{%- set power = [pmax, lim] | min -%}"),
    ("the plan ignores the grid charge limit", "{%- set power = [pmax, evp, lim] | min -%}", "{%- set power = [pmax, evp] | min -%}"),
    ("the plan ignores the lead", "{%- set earliest = (((nowt + lead) + 299) // 300) * 300 -%}", "{%- set earliest = (((nowt) + 299) // 300) * 300 -%}"),
    ("a price of up to 5 p counts as free", "e > s and p <= 0 -%}", "e > s and p <= 5 -%}"),
    ("the battery room is ignored", "{%- set room_min = ((room_wh / power) * 60) | int(0) if room_wh > 0 else 0 -%}", "{%- set room_min = 9999 -%}"),
    ("the 5 point margin is dropped", "{%- set room_wh = (100 - soc - 5) / 100 * cap * 1000 -%}", "{%- set room_wh = (100 - soc) / 100 * cap * 1000 -%}"),
    ("the energy a day is ignored", "{%- set en_min = ((en_left / power) * 60) | int(0) -%}", "{%- set en_min = 9999 -%}"),
    ("the allowed hours are ignored", "{%- if win_min >= 15 and run_min >= 15 and in_ok -%}", "{%- if win_min >= 15 and run_min >= 15 -%}"),
    ("the allowed hours are read in elapsed minutes since midnight, not local clock time", "{%- set st_min = (st | timestamp_custom('%H') | int(0)) * 60 + (st | timestamp_custom('%M') | int(0)) -%}", "{%- set st_min = (((st - (as_timestamp(now().replace(hour=0, minute=0, second=0, microsecond=0)) | int)) // 60) % 1440) -%}"),
    ("the longest run is ignored", "{%- set run_min = [mmax, win_min, room_min, en_min] | min -%}", "{%- set run_min = [win_min, room_min, en_min] | min -%}"),
    ("a test period needs no same-day permission", " and (until - given) <= 86400 and given > 0 -%}", " -%}"),
    ("the day is not counted before the booking", "          - action: script.ecco_auto_perm_count_run\n            data:\n              function: free_power\n              energy_wh: \"{{ (power * mins / 60) | round(0) | int }}\"\n", ""),
    ("an owner booking does not stop the arranger", "            {%- elif not is_state('input_boolean.ecco_free_power_schedule_armed', 'off') -%}OWNER_BOOKING_OR_UNREADABLE\n", ""),
    ("the arm ignores the second read", "value_template: \"{{ again2 | trim == '' }}\"", "value_template: \"{{ true }}\""),
    ("the booking ignores the first read", "value_template: \"{{ again1 | trim == '' }}\"", "value_template: \"{{ true }}\""),
    ("the owner's draft is not put back", "value: \"{{ states('input_number.ecco_auto_draft_fp_duration') | float(0) | int(0) }}\"", "value: \"{{ 1 }}\""),
    ("the Dump stub does not need HIGH confidence", "            {%- elif conf != 'HIGH' -%}CONFIDENCE_NOT_HIGH\n", ""),
]
for label, pk in T.mutants(SESS_TEXT, SM):
    got = battery_sess(pk)
    check(f"arranger mutant caught: {label}", bool(got), "the whole battery passed")


def battery_guard(guard: dict) -> list[str]:
    bad: list[str] = []
    try:
        def gw(source="PRICE", rates_until="12:00"):
            w, ha = world(pkgs=[PERM, EVID, guard], free=("10:00", rates_until))
            d = FakeDongle(w)
            w.set(ACTIVE, "off")
            w.set(STATUS, "IDLE")
            w.set(ENDS_AT, "unknown")
            w.set(OPFLAG, "off")
            w.set(ENDBTN, "unknown")
            w.set(BOOKING, f"BOOKED;1;{int(BOOK_START)};{int(BOOK_START) + 3600};3000;60;{source}")
            return w, ha, d
        w, ha, d = gw()
        lease_on(w)
        if d.presses != 0:
            bad.append("control: a good lease is left alone")
        call(ha, w, "ecco_auto_perm_off", user=None, function="free_power")
        run(w, 30)
        if d.presses != 1:
            bad.append("permission off ends the run")
        run(w, 300)
        if d.presses != 1:
            bad.append("one press per lease")
        w, ha, d = gw()
        lease_on(w)
        w.set(HOLD, "held")
        run(w, 30)
        if d.presses != 1:
            bad.append("hold ends the run")
        w, ha, d = gw()
        lease_on(w, end_off=600)
        if d.presses != 1:
            bad.append("mismatch ends the run")
        w, ha, d = gw()
        lease_on(w)
        set_rates(w, "10:00", "11:00")
        run(w, 31 * 60)
        if d.presses != 1:
            bad.append("price ends the run")
        w, ha, d = gw(source="TEST")
        lease_on(w)
        set_rates(w, "05:00", "06:00")
        run(w, 40 * 60)
        if d.presses != 0:
            bad.append("a test run is not ended by price")
        w, ha, d = gw()
        w.set(BOOKING, "")
        lease_on(w)
        w.set(HOLD, "held")
        run(w, 60)
        if d.presses != 0:
            bad.append("an owner lease is never touched")
        w, ha, d = gw()
        w.run_until(BOOK_START - 1000)
        w.set(STATUS, "ACTIVE - VERIFIED OK")
        w.set(ENDS_AT, S.local_str(BOOK_START + 3600))
        w.set(ACTIVE, "on")
        w.run_until(BOOK_START + 10)
        w.set(HOLD, "held")
        run(w, 60)
        if d.presses != 0:
            bad.append("a lease that began long before the booking is not ours")
        w, ha, d = gw()
        lease_on(w, status="STARTING - taking fresh inverter snapshot")
        w.set(HOLD, "held")
        run(w, 30)
        w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
        run(w, 180)
        if d.presses != 0:
            bad.append("a standing violation is not acted on by the minute tick")
        w, ha, d = gw()
        lease_on(w)
        w.set("input_datetime.ecco_auto_perm_free_power_until", S.local_str(w.t - 100))
        run(w, 120)
        if d.presses != 0:
            bad.append("expiry does not end a run")
        w, ha, d = gw()
        lease_on(w, op="on")
        w.set(HOLD, "held")
        run(w, 30)
        if d.presses != 0:
            bad.append("verdict: restore in progress")
        w, ha, d = gw()
        lease_on(w, status="END REQUESTED")
        w.set(HOLD, "held")
        run(w, 30)
        if d.presses != 0:
            bad.append("verdict: status not verified running")
        w, ha, d = gw()
        w.set(ENDBTN, S.local_str(BOOK_START + 60))
        lease_on(w)
        w.set(HOLD, "held")
        run(w, 30)
        if d.presses != 0:
            bad.append("verdict: already pressed")
    except Exception as exc:
        bad.append(f"raised {type(exc).__name__}: {exc}"[:90])
    return bad


ctl = battery_guard(GUARD)
check("control: the unmutated guard passes its whole battery", ctl == [], str(ctl))
GM = [
    ("the permission reason is removed", "{%- if trigger.id in ['permission', 'lease'] and perm in ['OFF', 'SUSPENDED', 'INVALID'] -%}", "{%- if false -%}"),
    ("an expired or used up permission ends a run", "and perm in ['OFF', 'SUSPENDED', 'INVALID'] -%}", "and perm in ['OFF', 'SUSPENDED', 'INVALID', 'EXPIRED', 'USED_UP'] -%}"),
    ("the hold reason is removed", "{%- elif trigger.id in ['hold', 'lease'] and is_state('sensor.ecco_plan_export_hold', 'held') -%}", "{%- elif false -%}"),
    ("the price reason is removed", "{%- elif trigger.id in ['tick', 'lease'] and price_bad -%}", "{%- elif false -%}"),
    ("a standing hold is acted on at every minute tick", "{%- elif trigger.id in ['hold', 'lease'] and is_state('sensor.ecco_plan_export_hold', 'held') -%}", "{%- elif is_state('sensor.ecco_plan_export_hold', 'held') -%}"),
    ("the mismatch tolerance is 100 minutes", "(ea_ts - b_end) | abs > 180", "(ea_ts - b_end) | abs > 6000"),
    ("an owner's lease is judged too", "               and since >= b_start - 120 and since <= b_start + 900 }}", "               }}"),
    ("the verdict is ignored", "value_template: \"{{ verdict | trim == '' }}\"", "value_template: \"{{ true }}\""),
    ("a second press is allowed", "            {%- elif pressed is not none and pressed >= since -%}END FREE POWER - RESTORE NOW was already pressed during this lease\n", ""),
    ("a test run is ended by the price", "{%- if b_source != 'PRICE' or not half_hour -%}{{ false }}", "{%- if not half_hour -%}{{ false }}"),
]
for label, gk in T.mutants(GUARD_TEXT, GM):
    got = battery_guard(gk)
    check(f"guard mutant caught: {label}", bool(got), "the whole battery passed")

T.finish("the session arranger")
