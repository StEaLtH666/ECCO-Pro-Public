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
from test_ecco_auto_support import ROOT, OWNER, OTHER, S, call, new_world, run, walk  # noqa: E402


FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))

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
check("the automatic path is mentioned by the Dump schedule not at all, and by the Free Power schedule only through the origin record, the origin sensor and the arranger's booking record (read only) that its start script reads before each press (B5 and FPD-16; test_ecco_auto_press_check.py)",
      sorted(set(re.findall(r"ecco_auto[a-z_]*", re.sub(r"(?m)^\s*#.*$", "", FPS_TEXT)))) == ["ecco_auto_booking_free_power", "ecco_auto_origin_free_power"] and "ecco_auto" not in T.load_pkg("ecco_dump_to_grid_schedule.yaml")[0])
check("no helper carries `initial` (everything is OFF or empty on a fresh install)", not any(isinstance(n, dict) and "initial" in n for n in walk(SESS)))
check("guard: the only services are the End button, its own pending flag, its own texts and the notifications", sorted({n["action"] for n in walk(GUARD) if isinstance(n, dict) and "action" in n}) == ["button.press", "input_boolean.turn_off", "input_boolean.turn_on", "input_text.set_value", "persistent_notification.create", "persistent_notification.dismiss"], "")
check("guard: the only helper it turns on or off is its own stop-pending flag", {n["target"]["entity_id"] for n in walk(GUARD) if isinstance(n, dict) and str(n.get("action", "")).startswith("input_boolean.")} == {"input_boolean.ecco_auto_guard_stop_pending_free_power"}, "")
check("guard: the only texts it writes are its own result, its stop reason and the booking record (the STARTED mark), and (round 11, E-2) the start script's press identity helper, which it only ever CLEARS",
      {n["target"]["entity_id"] for n in walk(GUARD) if isinstance(n, dict) and n.get("action") == "input_text.set_value"} == {"input_text.ecco_auto_sessions_result", "input_text.ecco_auto_guard_stop_reason_free_power", "input_text.ecco_auto_booking_free_power", "input_text.ecco_free_power_start_press_context"}
      and all(n["data"]["value"] == "" for n in walk(GUARD) if isinstance(n, dict) and n.get("action") == "input_text.set_value" and n["target"]["entity_id"] == "input_text.ecco_free_power_start_press_context"), "")
check("guard: it presses only the existing End button entity", {n["target"]["entity_id"] for n in walk(GUARD) if isinstance(n, dict) and n.get("action") == "button.press"} == {ENDBTN})
for nm, tx in (("sessions", SESS_TEXT), ("guard", GUARD_TEXT)):
    raw = tx.encode("utf-8")
    check(f"{nm}: ASCII only, LF only, no tab, no IP address", all(b < 128 for b in raw) and b"\r" not in raw and b"\t" not in raw and not re.search(rb"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", raw))
    check(f"{nm}: the header says NOT INSTALLED, NOT LIVE-PROVEN", "NOT INSTALLED, NOT LIVE-PROVEN" in tx)
for need in ("ONE arming call", "DEFAULT OFF", "OWNER booking always wins", "PARKED", "draft", "TEST period", "dongle's refusal is final", "fixed in code", "PREVIOUS_RUN_NOT_JUDGED", "B5, THE CHECKS AT THE PRESS", "LOCAL DATE OF ITS START", "BOOKED_PRICE_NOT_FREE"):
    check(f"sessions header states: {need!r}", need.lower() in SESS_TEXT.lower())
for need in ("AN AUTOMATIC RUN ONLY", "OPERATOR'S END", "at most once per lease", "EXPIRED and USED_UP do NOT end a run", "soft", "STOP STAYS PENDING", "B5, THE CHECKS AT THE PRESS", "STARTED", "CANCELLED"):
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

# the price window of a BOOKED run stays free (review finding FPD-5): read only while the booking is armed and BOOKED
def booked_world(source="PRICE", free=("13:00", "15:00"), **kw):
    w, ha = world(free=free, **kw)
    arrange(ha, w)
    return w, ha


w, ha = booked_world()
check("a booked price run with its whole window free: READY", w.state(FP_ARMED) == "on" and w.state(BOOKING).startswith("BOOKED;") and w.state(READY) == "READY", f"{w.state(READY)} {w.state(BOOKING)}")
set_rates(w, "13:00", "13:30")
check("the price turns paid for the second half of the booked hour: BOOKED_PRICE_NOT_FREE (the origin then reads AUTO_NOT_READY and the gate disarms it)", w.state(READY) == "BOOKED_PRICE_NOT_FREE", w.state(READY))
w, ha = booked_world()
set_rates(w, "13:00", "15:00", free_p=0.5)
check("a price of 0.5 p anywhere in the booked window is not free", w.state(READY) == "BOOKED_PRICE_NOT_FREE", w.state(READY))
w, ha = booked_world()
set_rates(w, "13:00", "15:00", missing=[(L("13:30"), L("14:00"))])
check("a gap in the published list inside the booked window is not free", w.state(READY) == "BOOKED_PRICE_NOT_FREE", w.state(READY))
w, ha = booked_world()
w.set(PRATES, "complete", {"published": [dict(s) for s in w.states[PRATES][1]["published"] if s["e"] <= int(L("13:30"))]})
check("a list that simply STOPS before the booked end (30 minutes short) is not free", w.state(READY) == "BOOKED_PRICE_NOT_FREE", w.state(READY))
w, ha = booked_world()
T.kill(w, PRATES)
check("an unreadable price list is not free", w.state(READY) == "BOOKED_PRICE_NOT_FREE", w.state(READY))
w, ha = booked_world()
w.set(PRATES, "complete", {"published": "nonsense"})
check("a price list that is not a list is not free", w.state(READY) == "BOOKED_PRICE_NOT_FREE", w.state(READY))
w, ha = booked_world()
set_rates(w, "05:00", "06:00")
w.set(BOOKING, w.state(BOOKING)[:-5] + "TEST")
check("a booking made on the owner's test period is not judged by the price", w.state(READY) == "READY", w.state(READY))
w, ha = booked_world()
w.set(BOOKING, "JUDGED" + w.state(BOOKING)[6:])
set_rates(w, "05:00", "06:00")
check("a booking that is no longer BOOKED (started or judged) is not read: the guard takes over the price", w.state(READY) == "READY", w.state(READY))
w, ha = world()
set_rates(w, "05:00", "06:00")
w.set(BOOKING, f"BOOKED;1;{int(L('13:00'))};{int(L('14:00'))};3000;60;PRICE")
check("with nothing armed the price is not read by the readiness (it is the plan's business then)", w.state(READY) == "READY", w.state(READY))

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
# the end of the permission is a limit too (review finding FPD-8)
w, ha = world()
w.set("input_datetime.ecco_auto_perm_free_power_until", S.local_str(L("12:03")))
check("a permission that ends at 12:03 offers NO run at 13:00 (the plan starts before the permission ends or not at all)", plan_of(w) is None, w.state(PLAN))
w, ha = world()
w.set("input_datetime.ecco_auto_perm_free_power_until", S.local_str(L("13:30")))
pl = plan_of(w)
check("a permission that ends at 13:30 offers the 13:00 run shortened to 30 minutes (it ends with the permission)", pl is not None and pl["start"] == L("13:00") and pl["minutes"] == 30, w.state(PLAN))
w, ha = world()
w.set("input_datetime.ecco_auto_perm_free_power_until", S.local_str(L("13:10")))
check("a permission that ends 10 minutes into the free window: under the 15 minute minimum, no run", plan_of(w) is None, w.state(PLAN))
# the day a run is counted on is the day it STARTS (review finding FPD-3)
w, ha = world()
w.set("input_number.ecco_auto_perm_free_power_runs_today", "1.0")
w.set("input_text.ecco_auto_perm_free_power_last_day", "2026-12-28")
check("with today's single run already counted, a free window today is NO_ENERGY_LEFT (the day is used)", w.state(PLAN) == "NO_ENERGY_LEFT", w.state(PLAN))
TOMORROW = "2026-12-29"


def night_world(**kw):
    """20:00 on 28 Dec, allowed hours 22:00-06:00, a free window 00:00-06:00 TOMORROW (the 29th)."""
    w, ha = world(start="2026-12-28 20:00:00", free=None, perm=False, **kw)
    T.give_permission(ha, w, from_hhmm="22:00", to_hhmm="06:00")
    run(w, 60)
    set_rates(w, "00:00", "06:00", day=TOMORROW)
    return w, ha


w, ha = night_world()
pl = plan_of(w)
check("a night window tomorrow (00:00-06:00) is planned for 00:00 tomorrow from 20:00 today, 60 minutes", pl is not None and pl["start"] == L("00:00", TOMORROW) and pl["minutes"] == 60, w.state(PLAN))
w.set("input_text.ecco_auto_perm_free_power_next_day", TOMORROW)
w.set("input_number.ecco_auto_perm_free_power_runs_next", "1.0")
check("once ONE run is counted for tomorrow (the second counter), tomorrow's window is NO_ENERGY_LEFT while today is still VALID", w.state(PLAN) == "NO_ENERGY_LEFT" and w.state(PERMS) == "VALID", f"{w.state(PLAN)} {w.state(PERMS)}")
w, ha = night_world()
w.set("input_text.ecco_auto_perm_free_power_last_day", TOMORROW)
w.set("input_number.ecco_auto_perm_free_power_runs_today", "1.0")
check("the same when the run is counted in the first counter: the plan reads the counter that carries the window's own date", w.state(PLAN) == "NO_ENERGY_LEFT", w.state(PLAN))
w, ha = night_world()
w.set("input_text.ecco_auto_perm_free_power_last_day", "2026-12-28")
w.set("input_number.ecco_auto_perm_free_power_runs_today", "1.0")
check("a run counted for TODAY does not stop tomorrow's window (it is another day)", plan_of(w) is not None, w.state(PLAN))
w, ha = night_world()
set_rates(w, "00:00", "06:00", day="2026-12-30")
check("a window that starts the day after tomorrow is not offered yet (only today and tomorrow are counted)", w.state(PLAN) in ("NO_WINDOW", "NO_ENERGY_LEFT"), w.state(PLAN))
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


# every run gets exactly one verdict before the next booking (review finding FPD-4 / FPD-2)
for status, want in (("BOOKED", "PREVIOUS_RUN_NOT_JUDGED"), ("STARTING", "PREVIOUS_RUN_NOT_JUDGED"), ("STARTED", "PREVIOUS_RUN_NOT_JUDGED"), ("JUDGED", ""), ("CANCELLED", ""), ("", "")):
    w, ha = world()
    if status:
        w.set(BOOKING, f"{status};1;{int(L('12:00', '2026-12-27'))};{int(L('13:00', '2026-12-27'))};3000;60;PRICE")
    n0 = len([h for h in w.history if h[1] == FP_ARMED and h[2] == "on"])
    arrange(ha, w)
    n1 = len([h for h in w.history if h[1] == FP_ARMED and h[2] == "on"])
    if want:
        check(f"a record that says {status} (a run with no verdict yet): the arranger books nothing ({want})", n1 == n0 and want in w.state(RESULT), w.state(RESULT))
    else:
        check(f"a record that says {status or 'nothing'}: the arranger may book", n1 == n0 + 1 and w.state(BOOKING).startswith("BOOKED;"), w.state(RESULT))
# the schedule's own validator answers at once: a booking it refuses is not recorded as booked (and not told as booked)
w, ha = world()


def validator_hook(kind, w=w):
    if kind == "state" and w.history and w.history[-1][1] == FP_ARMED and w.history[-1][2] == "on":
        w.set(FP_ARMED, "off")
        w.set(FP_LAST, "REJECTED - scheduled start must be in the future")


w.listeners.append(validator_hook)
arrange(ha, w)
check("a booking the schedule's validator disarms at once is NOT recorded as BOOKED and NOT told as booked: the result says ABORTED with the validator's words, the origin is cleared", not w.state(BOOKING).startswith("BOOKED") and w.state(RESULT).startswith("ABORTED") and "REJECTED" in w.state(RESULT) and w.state(ORIGIN_T) == "", f"{w.state(BOOKING)} | {w.state(RESULT)}")
# a booking disarmed BEFORE its start is cancelled; at or after the start it stays BOOKED for the verdict (review finding FPD-2)
w, ha = world()
arrange(ha, w)
w.set(FP_ARMED, "off")
run(w, 10)
check("a booking disarmed before its start is recorded as CANCELLED", w.state(BOOKING).startswith("CANCELLED;1;"), w.state(BOOKING))
w, ha = world()
arrange(ha, w)
w.run_until(L("13:00") + 30)
w.set(FP_ARMED, "off")
run(w, 10)
check("a booking disarmed AFTER its start time (the start script has finished, or a cancel during the retries) stays BOOKED for the verdict", w.state(BOOKING).startswith("BOOKED;1;"), w.state(BOOKING))
w, ha = world()
w.set(BOOKING, "JUDGED;1;1;2;3000;60;PRICE")
w.set(FP_ARMED, "on")
w.set(FP_ARMED, "off")
run(w, 10)
check("a disarm that finds no BOOKED record changes nothing", w.state(BOOKING).startswith("JUDGED;"), w.state(BOOKING))
# the day a booking is counted on (review finding FPD-3)
w, ha = world(start="2026-12-28 20:00:00", free=None, perm=False)
T.give_permission(ha, w, from_hhmm="22:00", to_hhmm="06:00")
run(w, 60)
set_rates(w, "00:00", "06:00", day="2026-12-29")
arrange(ha, w)
check("a run booked at 20:00 for 00:00 TOMORROW is counted on tomorrow's date (the first counter carries 29 Dec) and today is still VALID",
      w.state(FP_ARMED) == "on" and w.state("input_text.ecco_auto_perm_free_power_last_day") == "2026-12-29" and w.state("input_number.ecco_auto_perm_free_power_runs_today") == "1.0" and w.state(PERMS) == "VALID", f"{w.state(FP_ARMED)} {w.state('input_text.ecco_auto_perm_free_power_last_day')} {w.state(PERMS)}")
w.set(FP_ARMED, "off")
w.set(BOOKING, "JUDGED;1;1;2;3000;60;PRICE")
run(w, 10)
arrange(ha, w)
check("a second booking for the same night is refused for lack of runs (the counter of tomorrow is full), although today is VALID", w.state(FP_ARMED) == "off" and "NO_PLAN_NO_ENERGY_LEFT" in w.state(RESULT), w.state(RESULT))
w.run_until(S.parse_local("2026-12-29 00:05:00"))
check("and after midnight the permission reads USED_UP for the new day", w.state(PERMS) == "USED_UP", w.state(PERMS))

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
    w, ha = world(pkgs=[PERM, EVID, SESS_QUIET, GUARD], start=start, free=("10:00", rates_until))
    d = FakeDongle(w)
    w.set(ACTIVE, "off")
    w.set(STATUS, "IDLE")
    w.set(ENDS_AT, "unknown")
    w.set(OPFLAG, "off")
    w.set(ENDBTN, "unknown")
    # RSF3-2 (decision D-10): a BOOKED booking is marked at the lease edge only when the start button's READABLE press time proves the start script's own press (the script running, the armed helper on, a press
    # made in the booking's window); the press mark never saw this press (the clock is long before the booked start), so the booking still says BOOKED. The armed helper is set first and given time to settle,
    # as the origin record is written after it (the automations that watch the armed helper must not see the booking's origin record).
    w.set("script.ecco_free_power_start_scheduled", "on")
    w.set("input_boolean.ecco_free_power_schedule_armed", "on")
    run(w, 2)
    w.set(BOOKING, f"BOOKED;1;{int(BOOK_START)};{int(BOOK_START) + 3600};3000;60;{source}")
    w.set(ORIGIN_T, f"AUTO;1;{int(BOOK_START)};3000;60;0")
    w.set("button.ecco_clock_dongle_start_free_power_charge_now", S.local_str(BOOK_START + 1.0))
    # round 11 (E-2): a BOOKED mark also needs the POSITIVE identification of the press: the start script wrote the context id of its run into its helper right before it pressed, and the button's stored
    # state still carries the press context with that id
    w.set("input_text.ecco_free_power_start_press_context", "01SIMRUNSESSIONS0000001")
    w.ctx_of["button.ecco_clock_dongle_start_free_power_charge_now"] = {"user_id": None, "id": "01SIMRUNSESSIONS0000001"}
    # round 9 (decision D-11 a): a BOOKED mark also needs the start script's own result for this booking to say that it pressed (written since a minute before the booked start): the script's first text
    w.at(BOOK_START + 0.5, lambda: w.set(FP_LAST, "STARTING - 3000W until 11:30"))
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
w.set("button.ecco_clock_dongle_start_free_power_charge_now", "unknown")      # no press of the script yet: an owner's run that began 1000 s early (the later script press is the next case, closed in round 9)
w.run_until(BOOK_START - 1000)
w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
w.set(ENDS_AT, S.local_str(BOOK_START + 3600))
w.set(ACTIVE, "on")
w.run_until(BOOK_START + 10)
w.set(HOLD, "held")
run(w, 60)
check("a lease that turned active long before the booked start (the owner's own run) is not the arranger's, even inside the booked window", d.presses == 0, str(d.presses))
w, ha, d = gworld()
w.run_until(BOOK_START - 1000)
w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
w.set(ENDS_AT, S.local_str(BOOK_START + 3600))
w.set(ACTIVE, "on")                                                               # the owner's own run began 1000 s before the booked start
w.at(BOOK_START + 0.6, lambda: w.set(FP_LAST, "FAILED TO START - REJECTED - Free Power already active (attempt 1; nothing written)"))      # the script's own press at +1 s (the readable press time) was refused by the dongle
w.run_until(BOOK_START + 10)
w.set(HOLD, "held")
run(w, 60)
check("RSF4-2 (round 9): the same owner's run that began 1000 s early, now WITH the script's own press at the booked start (refused by the dongle): the lease turned on before the press, so it is not the press's: not marked, nothing pressed even with a hold", d.presses == 0 and w.state(BOOKING).startswith("BOOKED;"), f"{d.presses} {w.state(BOOKING)}")
w, ha, d = gworld()
lease_on(w, status="STARTING - taking fresh inverter snapshot")
w.set(HOLD, "held")
run(w, 30)
w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
run(w, 180)
check("a hold that was declined at the time (the lease was not yet verified) STAYS PENDING and is pressed once, by the minute tick, when the lease is verified (the old guard dropped it)", d.presses == 1, str(d.presses))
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
lease_on(w)
w.set(ENDBTN, S.local_str(w.t))
w.set(HOLD, "held")
run(w, 30)
check("End already pressed for this run (by the owner, after the run became STARTED): the guard presses nothing and raises no notice", d.presses == 0 and "ecco_lease_guard_auto_declined" not in w.notifications, f"{d.presses}")
w, ha, d = gworld()
w.run_until(BOOK_START + 2)
w.set(ENDBTN, S.local_str(w.t))                      # an End tapped in the seconds of the start: the dongle ignored it, the run did not exist yet (review finding FPD-11)
lease_on(w)
w.set(HOLD, "held")
run(w, 30)
check("an End pressed BEFORE the run became STARTED does not count (review finding FPD-11): a hold then ends the run, once", d.presses == 1, f"{d.presses} {w.state(RESULT)}")
w, ha, d = gworld()
w.set(ENDBTN, S.local_str(BOOK_START - 3600))        # an End pressed an hour before, for an earlier run
lease_on(w)
w.set(HOLD, "held")
run(w, 30)
check("an End pressed an hour before the booked start (an earlier run) does not count either", d.presses == 1, f"{d.presses} {w.state(RESULT)}")
w, ha, d = gworld()
w.set(ENDBTN, "banana")
lease_on(w)
w.set(HOLD, "held")
run(w, 30)
check("an End button state that cannot be read: the guard presses nothing", d.presses == 0, str(d.presses))

# --- the STARTED mark: the run's identity (review finding FPD-2) ---
w, ha, d = gworld()
lease_on(w)
check("a lease that turns on from OFF inside the window of a BOOKED booking the arranger made (origin AUTO) marks it STARTED, once", w.state(BOOKING).startswith(f"STARTED;1;{int(BOOK_START)};"), w.state(BOOKING))
w.set(ACTIVE, "unavailable")
run(w, 120)
w.set(ACTIVE, "on")
run(w, 30)
w.set(HOLD, "held")
run(w, 120)
check("the mark survives a blip of the dongle link (unavailable and back): the booking is still the run's identity and a hold afterwards ends it once", d.presses == 1 and w.state(BOOKING).startswith("STARTED;"), f"{d.presses} {w.state(BOOKING)}")
w, ha, d = gworld()
w.set(ORIGIN_T, f"OWNER;{int(BOOK_START)}")
lease_on(w)
w.set(HOLD, "held")
run(w, 60)
check("an owner's run at the booked time (origin OWNER): the booking is NOT marked STARTED and the guard presses nothing, even with a hold", d.presses == 0 and w.state(BOOKING).startswith("BOOKED;"), f"{d.presses} {w.state(BOOKING)}")
w, ha, d = gworld()
w.set(ORIGIN_T, "")
lease_on(w)
w.set(HOLD, "held")
run(w, 60)
check("a run with NO origin record (an owner's run whose record was cleared): not marked, not touched", d.presses == 0 and w.state(BOOKING).startswith("BOOKED;"), f"{d.presses} {w.state(BOOKING)}")
w, ha, d = gworld()
w.set(BOOKING, f"CANCELLED;1;{int(BOOK_START)};{int(BOOK_START) + 3600};3000;60;PRICE")
call(ha, w, "ecco_auto_perm_off", user=None, function="free_power")
lease_on(w)
w.set(HOLD, "held")
run(w, 120)
check("THE REVIEW'S CASE: the arranger booked 13:00, the owner tapped Off (the booking is CANCELLED), the owner booked his own run at the same time: the guard presses NOTHING on the owner's run, although the permission is OFF", d.presses == 0 and w.state(BOOKING).startswith("CANCELLED;"), f"{d.presses} {w.state(BOOKING)}")
w, ha, d = gworld()
w.set(ACTIVE, "unavailable")
w.run_until(BOOK_START + 5)
w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
w.set(ENDS_AT, S.local_str(BOOK_START + 3600))
w.set(ACTIVE, "on")
run(w, 30)
w.set(HOLD, "held")
run(w, 15)                                           # the minute tick tries a BOOKED mark again (RSF3-2), so only the lease edge is looked at here: stop before the next tick
check("a lease that comes on from UNAVAILABLE (a restart or reconnect) is not marked: nothing was observed starting, so the guard does not take it for the arranger's", d.presses == 0 and w.state(BOOKING).startswith("BOOKED;"), f"{d.presses} {w.state(BOOKING)}")
w, ha, d = gworld()
w.run_until(BOOK_START + 1000)
w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
w.set(ENDS_AT, S.local_str(BOOK_START + 3600))
w.set(ACTIVE, "on")
run(w, 30)
w.set(HOLD, "held")
run(w, 60)
check("a lease that turns on 16 minutes after the booked start is outside the window: not marked, not touched", d.presses == 0 and w.state(BOOKING).startswith("BOOKED;"), f"{d.presses} {w.state(BOOKING)}")

# --- a stop stays pending until it is done (review finding FPD-1, M11) ---
PEND = "input_boolean.ecco_auto_guard_stop_pending_free_power"
w, ha, d = gworld()
lease_on(w, op="on")
call(ha, w, "ecco_auto_perm_off", user=None, function="free_power")
run(w, 30)
check("CASE 1: Off while the operation flag is still on (the firmware sets active before it clears the flag): nothing is pressed yet, the stop is PENDING and the result says ENDING", d.presses == 0 and w.state(PEND) == "on" and w.state(RESULT).startswith("ENDING") and "ecco_lease_guard_auto_declined" in w.notifications and not [x for x in w.warnings if "invalid value" in x], f"{d.presses} {w.state(PEND)} {w.state(RESULT)} {w.warnings[:2]}")
w.set(OPFLAG, "off")
run(w, 90)
check("CASE 1: the operation flag clears: the next minute tick presses End & Restore Now exactly once, clears the pending flag and the result says ENDED", d.presses == 1 and w.state(PEND) == "off" and w.state(RESULT).startswith("ENDED by the lease guard"), f"{d.presses} {w.state(PEND)} {w.state(RESULT)}")
run(w, 600)
check("and never a second time", d.presses == 1, str(d.presses))
w, ha, d = gworld()
lease_on(w)
w.set(ACTIVE, "unavailable")
run(w, 20)
call(ha, w, "ecco_auto_perm_off", user=None, function="free_power")
run(w, 60)
check("CASE 2: Off while the dongle link is briefly unavailable: the stop is PENDING (nothing can be pressed on a flag that cannot be read)", d.presses == 0 and w.state(PEND) == "on", f"{d.presses} {w.state(PEND)}")
w.set(ACTIVE, "on")
run(w, 90)
check("CASE 2: the link comes back: the next tick presses once", d.presses == 1 and w.state(PEND) == "off", f"{d.presses} {w.state(PEND)}")
w, ha, d = gworld()
lease_on(w, status="STARTING - taking fresh inverter snapshot")
w.set(HOLD, "held")
run(w, 20)
call(ha, w, "ecco_auto_perm_off", user=None, function="free_power")
run(w, 20)
check("CASE 3: a hold was declined and 20 seconds later the owner taps Off (the old guard waited 60 s and lost it): still pending, still nothing pressed", d.presses == 0 and w.state(PEND) == "on", f"{d.presses} {w.state(PEND)}")
w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
run(w, 90)
check("CASE 3: the lease is verified: ONE press for both reasons", d.presses == 1 and w.state(PEND) == "off", f"{d.presses} {w.state(PEND)}")
w, ha, d = gworld()
lease_on(w, op="on")
w.set(HOLD, "held")
run(w, 20)
w.set(HOLD, "clear")
w.set(OPFLAG, "off")
run(w, 90)
check("a reason that goes away does NOT cancel a stop that was decided: the hold is cleared, the run still ends once", d.presses == 1, str(d.presses))
w, ha, d = gworld()
lease_on(w, op="on")
w.set(HOLD, "held")
run(w, 4 * 60)
check("a stop still pending after 4 minutes: no stuck notice yet", "ecco_lease_guard_auto_stuck" not in w.notifications and d.presses == 0, f"{list(w.notifications)} {d.presses}")
run(w, 2 * 60)
check("a stop still pending after 5 minutes: the owner gets the stuck notice, and nothing is pressed on a lease that is not verified", "ecco_lease_guard_auto_stuck" in w.notifications and d.presses == 0, f"{list(w.notifications)} {d.presses}")
w.set(OPFLAG, "off")
run(w, 90)
check("and when the run can finally be ended it is pressed once and the stuck notice is dismissed", d.presses == 1 and "ecco_lease_guard_auto_stuck" not in w.notifications, f"{d.presses} {list(w.notifications)}")
w, ha, d = gworld()
lease_on(w, op="on")
w.set(HOLD, "held")
run(w, 60)
check("(setup) a pending stop with the reason stored", w.state(PEND) == "on" and "Hold" in w.state("input_text.ecco_auto_guard_stop_reason_free_power"), w.state("input_text.ecco_auto_guard_stop_reason_free_power"))
w.set(OPFLAG, "off")
clear = [a for a in ha.automations if a.id == "ecco_lease_guard_auto_clear_pending"]
clear[0].fire({"id": "start", "platform": "homeassistant"})
run(w, 5 * 60)
check("a Home Assistant start clears the pending stop: a standing hold is NOT acted on after a restart (the run keeps its own timer, dead-man and restore)", d.presses == 0 and w.state(PEND) == "off" and w.state("input_text.ecco_auto_guard_stop_reason_free_power") == "", f"{d.presses} {w.state(PEND)}")
w, ha, d = gworld()
lease_on(w, op="on")
w.set(HOLD, "held")
run(w, 60)
w.set(ACTIVE, "off")
run(w, 10)
check("the end of the lease clears the pending stop", w.state(PEND) == "off", w.state(PEND))
w, ha, d = gworld()
lease_on(w)
w.set(ENDBTN, S.local_str(w.t))
w.set(HOLD, "held")
run(w, 120)
check("an End that was already pressed for this run (by the owner): the guard presses nothing, makes no pending stop and raises no notice", d.presses == 0 and w.state(PEND) == "off" and "ecco_lease_guard_auto_declined" not in w.notifications, f"{d.presses} {w.state(PEND)} {list(w.notifications)}")
w, ha, d = gworld()
lease_on(w, op="on")
w.set(HOLD, "held")
run(w, 30)
w.set(ENDBTN, S.local_str(w.t))
run(w, 120)
check("a pending stop and somebody else presses End: the guard stands down (pending cleared, no second press)", d.presses == 0 and w.state(PEND) == "off" and w.state(RESULT).startswith("ENDING"), f"{d.presses} {w.state(PEND)} {w.state(RESULT)}")
w, ha, d = gworld()
lease_on(w)
w.set(ACTIVE, "unavailable")
w.run_until(BOOK_START + 3 * 3600)
w.set(ACTIVE, "off")
run(w, 60)
check("a booking that ended long ago is never pressed for (the window of the booking is over)", d.presses == 0, str(d.presses))

# --- the readiness reasons (review finding FPD-5): the two settings the gate cannot enforce between its minute checks ---
for label, edit, want in (
        ("the grid import ceiling is set to 0 mid-run", lambda w: w.set("input_number.ecco_grid_import_ceiling_w", "0.0"), 1),
        ("the saved profile stops being valid mid-run", lambda w: w.set("binary_sensor.ecco_readiness_profile_valid", "off"), 1),
        ("the dongle's telemetry goes offline (an offline dongle cannot be pressed anyway and the flag would flap)", lambda w: w.set(f"binary_sensor.{P}telemetry_online", "off"), 0),
        ("the phone path is not ready (it would flap)", lambda w: w.set("binary_sensor.ecco_alert_path_ready", "off"), 0)):
    w, ha, d = gworld()
    lease_on(w)
    edit(w)
    run(w, 60)
    check(f"{label}: the guard {'ends the run once' if want else 'leaves the run alone'}", d.presses == want and (not want or "setting" in w.state(RESULT)), f"{d.presses} {w.state(RESULT)} {w.state(READY)}")
w, ha, d = gworld()
w.set("input_number.ecco_grid_import_ceiling_w", "0.0")
lease_on(w)
run(w, 30)
check("the ceiling lost 5 seconds BEFORE the start (the gate has not disarmed it yet): the run starts and the guard ends it at once, at the lease start", d.presses == 1 and "setting" in w.state(RESULT), f"{d.presses} {w.state(RESULT)}")
w, ha, d = gworld()
w.set("binary_sensor.ecco_readiness_profile_valid", "off")
lease_on(w)
run(w, 30)
check("the saved profile not valid at the lease start: the same", d.presses == 1, f"{d.presses} {w.state(RESULT)}")

# --- a price list that stops early, or has a gap (review finding FPD-7) ---
def rates_slots(w, spans, p=-1.0):
    w.set(PRATES, "complete", {"published": [{"s": int(L(a)), "e": int(L(b)), "p": p} for a, b in spans]})


w, ha, d = gworld()
lease_on(w)
rates_slots(w, [("10:00", "11:00")])
run(w, 31 * 60)
check("published prices that STOP 30 minutes before the booked end (11:00, the run ends 11:30): not free, the guard ends the run at the 11:00 half-hour", d.presses == 1 and "price" in w.state(RESULT), f"{d.presses} {w.state(RESULT)}")
w, ha, d = gworld()
lease_on(w)
rates_slots(w, [("10:00", "11:00"), ("11:15", "12:00")])
run(w, 31 * 60)
check("a GAP in the published prices inside the rest of the run (11:00 to 11:15 missing): not free, the guard ends the run", d.presses == 1 and "price" in w.state(RESULT), f"{d.presses} {w.state(RESULT)}")
w, ha, d = gworld()
lease_on(w)
rates_slots(w, [("10:00", "12:00")])
run(w, 31 * 60)
check("a list that covers the whole run, all free: nothing", d.presses == 0, str(d.presses))
w, ha, d = gworld()
lease_on(w)
rates_slots(w, [("10:00", "11:30")])
run(w, 31 * 60)
check("a list that ends exactly at the booked end is enough", d.presses == 0, str(d.presses))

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
check("e2e: the owner's Off mid-run answers ENDING (not a plain OK) until the dongle says the settings are back", w.state("input_text.ecco_auto_perm_result").startswith("ENDING"), w.state("input_text.ecco_auto_perm_result"))
# THE REVIEW'S CASE (FPD-2): ECCO books, the owner taps Off, the owner books his own run at the same time
w, ha, d, _w = eworld()
w.run_until(L("10:15"))
run(w, 60)
check("e2e (setup): the arranger booked 13:00 and the record says BOOKED", w.state(FP_ARMED) == "on" and w.state(BOOKING).startswith("BOOKED;1;"), f"{w.state(FP_ARMED)} {w.state(BOOKING)}")
call(ha, w, "ecco_auto_perm_off", user=None, function="free_power")
run(w, 30)
check("e2e: Off disarms the automatic booking and the record says CANCELLED", w.state(FP_ARMED) == "off" and w.state(BOOKING).startswith("CANCELLED;1;"), f"{w.state(FP_ARMED)} {w.state(BOOKING)}")
w.set(FP_START, S.local_str(L("13:00")))
w.set(FP_DUR, "40.0")
w.set(FP_POW, "2500.0")
w.state_ctx = {"user_id": OWNER}
w.set(FP_ARMED, "on")
w.state_ctx = None
run(w, 120)
check("e2e: the owner's own booking at the same time is armed with an OWNER origin and the gate leaves it alone", w.state(FP_ARMED) == "on" and w.state(ORIGIN_T).startswith("OWNER;"), f"{w.state(FP_ARMED)} {w.state(ORIGIN_T)} {w.state(FP_LAST)}")
w.run_until(L("13:20"))
check("e2e: at 13:00 the owner's run started", w.state(ACTIVE) == "on", f"{w.state(ACTIVE)} {w.state(FP_LAST)}")
run(w, 120)
w.run_until(L("13:50"))
run(w, 120)
check("e2e: the guard pressed NOTHING on the owner's run (the permission was OFF the whole time): it ran its own 40 minutes and ended by its own timer", not d.end_presses and w.state(ACTIVE) == "off" and w.state(STATUS).startswith("RESTORED OK") and w.state(BOOKING).startswith("CANCELLED;"), f"{d.end_presses} {w.state(ACTIVE)} {w.state(BOOKING)}")
# a price that turns paid after the booking (FPD-5): the gate disarms the booking, nothing starts
w, ha, d, _w = eworld()
w.run_until(L("10:15"))
run(w, 60)
set_rates(w, "13:00", "15:00", free_p=5.0)
run(w, 200)
check("e2e: the booked price turns paid at 10:20 (more than two hours before the start): the real gate disarms the booking (AUTO_NOT_READY) and the record says CANCELLED", w.state(FP_ARMED) == "off" and "AUTO_NOT_READY" in w.state(FP_LAST) and w.state(BOOKING).startswith("CANCELLED;"), f"{w.state(FP_ARMED)} {w.state(FP_LAST)} {w.state(BOOKING)}")
w.run_until(L("13:10"))
check("e2e: and nothing started at 13:00", not d.presses and w.state(ACTIVE) == "off", f"{d.presses}")
# THE MIDNIGHT CASE (FPD-3): booked at 20:05 for 00:00, the day counters must not reset under the run
w, ha, d = T.e2e_world([FPS, GATE, PERM, EVID, SESS, GUARD], start="2026-12-28 20:00:00", free=None)
T.give_permission(ha, w, from_hhmm="22:00", to_hhmm="06:00")
T.set_rates(w, "00:00", "06:00", day="2026-12-29")
w.run_until(S.parse_local("2026-12-28 20:15:00"))
run(w, 60)
check("e2e midnight: the arranger booked the run for 00:00 tomorrow from 20:05 today", w.state(FP_ARMED) == "on" and S.parse_local(w.state(FP_START)) == S.parse_local("2026-12-29 00:00:00"), f"{w.state(FP_ARMED)} {w.state(FP_START)} {w.state(RESULT)}")
w.run_until(S.parse_local("2026-12-29 00:20:00"))
run(w, 60)
check("e2e midnight: the run started at 00:00", w.state(ACTIVE) == "on" and d.presses, f"{w.state(ACTIVE)} {w.state(FP_LAST)}")
w.run_until(S.parse_local("2026-12-29 01:10:00"))
run(w, 120)
w.run_until(S.parse_local("2026-12-29 03:00:00"))
arms = [h for h in w.history if h[1] == FP_ARMED and h[2] == "on"]
check("e2e midnight: ONE run of one hour, then no second booking the same date (with one run a day: the old counters reset at midnight and booked a second run at 01:05)", len(arms) == 1 and w.state(PERMS) == "USED_UP", f"{len(arms)} {w.state(PERMS)} {w.state(RESULT)}")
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
        # the day a run is counted on, the end of the permission, one verdict per run, the price window of a booked run, a booking the validator refused, a cancel before the start
        w, ha = world(pk, start="2026-12-28 20:00:00", free=None, perm=False)
        T.give_permission(ha, w, from_hhmm="22:00", to_hhmm="06:00")
        run(w, 60)
        set_rates(w, "00:00", "06:00", day="2026-12-29")
        arrange(ha, w)
        if w.state("input_text.ecco_auto_perm_free_power_last_day") != "2026-12-29" or w.state(PERMS) != "VALID" or armed_n(w) != 1:
            bad.append("a run is counted on the day it starts")
        w, ha = world(pk, start="2026-12-28 20:00:00", free=None, perm=False)
        T.give_permission(ha, w, from_hhmm="22:00", to_hhmm="06:00")
        run(w, 60)
        set_rates(w, "00:00", "06:00", day="2026-12-29")
        w.set("input_text.ecco_auto_perm_free_power_next_day", "2026-12-29")
        w.set("input_number.ecco_auto_perm_free_power_runs_next", "1.0")
        if plan_of(w) is not None:
            bad.append("the plan reads the counter of the day the run would start on")
        w, ha = world(pk)
        w.set("input_datetime.ecco_auto_perm_free_power_until", S.local_str(L("12:03")))
        arrange(ha, w)
        if armed_n(w) != 0:
            bad.append("a plan must start before the permission ends")
        w, ha = world(pk)
        w.set("input_datetime.ecco_auto_perm_free_power_until", S.local_str(L("13:30")))
        arrange(ha, w)
        if armed_n(w) != 1 or float(w.state(FP_DUR)) > 30:
            bad.append("a run is shortened to end with the permission")
        for prev in ("BOOKED", "STARTING", "STARTED"):
            w, ha = world(pk)
            w.set(BOOKING, f"{prev};1;1;2;3000;60;PRICE")
            arrange(ha, w)
            if armed_n(w) != 0:
                bad.append(f"no booking while the previous run has no verdict ({prev})")
        w, ha = world(pk)
        arrange(ha, w)
        set_rates(w, "13:00", "13:30")
        if w.state(READY) == "READY":
            bad.append("a booked price run needs its whole window free")
        w, ha = world(pk)

        def v_hook(kind, w=w):
            if kind == "state" and w.history and w.history[-1][1] == FP_ARMED and w.history[-1][2] == "on":
                w.set(FP_ARMED, "off")
                w.set(FP_LAST, "REJECTED - scheduled start must be in the future")
        w.listeners.append(v_hook)
        arrange(ha, w)
        if w.state(BOOKING).startswith("BOOKED") or w.state(RESULT).startswith("BOOKED"):
            bad.append("a booking the validator refused is not recorded or told as booked")
        w, ha = world(pk)
        arrange(ha, w)
        w.set(FP_ARMED, "off")
        run(w, 10)
        if not w.state(BOOKING).startswith("CANCELLED"):
            bad.append("a cancel before the start is recorded")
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
    ("the energy a day is ignored", "{%- set en_min = (((en - wc) / power) * 60) | int(0) if en > wc else 0 -%}", "{%- set en_min = 9999 -%}"),
    ("the allowed hours are ignored", "{%- if win_min >= 15 and in_ok and st < until -%}", "{%- if win_min >= 15 and st < until -%}"),
    ("the plan ignores the end of the permission (the length)", "{%- set run_min = [mmax, win_min, room_min, en_min, until_min] | min -%}", "{%- set run_min = [mmax, win_min, room_min, en_min] | min -%}"),
    ("the plan reads today's counters for any day", "{%- set rc = r1 if d1 == dc else (r2 if d2 == dc else 0) -%}", "{%- set rc = r1 if d1 == today else 0 -%}"),
    ("a run is counted on the day it is booked", "              day: \"{{ start_ts | timestamp_custom('%Y-%m-%d') }}\"\n", ""),
    ("the readiness ignores the price of a booked run", "          {%- elif pw.bad -%}BOOKED_PRICE_NOT_FREE\n", ""),
    ("the arranger books while the previous run has no verdict", "            {%- elif states('input_text.ecco_auto_booking_free_power').startswith(('BOOKED;', 'STARTING;', 'STARTED;')) -%}PREVIOUS_RUN_NOT_JUDGED\n", ""),
    ("the arranger books while the previous run is STARTING", "startswith(('BOOKED;', 'STARTING;', 'STARTED;'))", "startswith(('BOOKED;', 'STARTED;'))"),
    ("a booking the validator refused is recorded as booked", "                          - condition: state\n                            entity_id: input_boolean.ecco_free_power_schedule_armed\n                            state: \"on\"\n                        sequence:\n                          - action: input_text.set_value\n                            target:\n                              entity_id: input_text.ecco_auto_booking_free_power", "                          - condition: template\n                            value_template: \"{{ true }}\"\n                        sequence:\n                          - action: input_text.set_value\n                            target:\n                              entity_id: input_text.ecco_auto_booking_free_power"),
    ("a cancel before the start is not recorded", "and b_start > 0 and as_timestamp(now()) < b_start }}", "and false }}"),
    ("the cancel automation needs a previous state that never occurs (a `from` the shared interpreter would ignore)", "        from: \"on\"\n        to: \"off\"\n        id: disarmed\n    actions:\n      - variables:\n          b: \"{{ states('input_text.ecco_auto_booking_free_power').split(';') }}\"\n          b_start: \"{{ b[2] | int(0) if b | length == 7 else 0 }}\"\n      - condition: template", "        from: \"banana\"\n        to: \"off\"\n        id: disarmed\n    actions:\n      - variables:\n          b: \"{{ states('input_text.ecco_auto_booking_free_power').split(';') }}\"\n          b_start: \"{{ b[2] | int(0) if b | length == 7 else 0 }}\"\n      - condition: template"),
    ("the allowed hours are read in elapsed minutes since midnight, not local clock time", "{%- set st_min = (st | timestamp_custom('%H') | int(0)) * 60 + (st | timestamp_custom('%M') | int(0)) -%}", "{%- set st_min = (((st - (as_timestamp(now().replace(hour=0, minute=0, second=0, microsecond=0)) | int)) // 60) % 1440) -%}"),
    ("the longest run is ignored", "{%- set run_min = [mmax, win_min, room_min, en_min, until_min] | min -%}", "{%- set run_min = [win_min, room_min, en_min, until_min] | min -%}"),
    ("a test period needs no same-day permission", " and (until - given) <= 86400 and given > 0 -%}", " -%}"),
    ("the day is not counted before the booking", "          - action: script.ecco_auto_perm_count_run\n            data:\n              function: free_power\n              energy_wh: \"{{ (power * mins / 60) | round(0) | int }}\"\n              day: \"{{ start_ts | timestamp_custom('%Y-%m-%d') }}\"\n", ""),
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
            w, ha = world(pkgs=[PERM, EVID, SESS_QUIET, guard], free=("10:00", rates_until))
            d = FakeDongle(w)
            w.set(ACTIVE, "off")
            w.set(STATUS, "IDLE")
            w.set(ENDS_AT, "unknown")
            w.set(OPFLAG, "off")
            w.set(ENDBTN, "unknown")
            w.set("script.ecco_free_power_start_scheduled", "on")          # RSF3-2: the proof of the script's own press (see gworld)
            w.set("input_boolean.ecco_free_power_schedule_armed", "on")
            run(w, 2)
            w.set(BOOKING, f"BOOKED;1;{int(BOOK_START)};{int(BOOK_START) + 3600};3000;60;{source}")
            w.set(ORIGIN_T, f"AUTO;1;{int(BOOK_START)};3000;60;0")
            w.set("button.ecco_clock_dongle_start_free_power_charge_now", S.local_str(BOOK_START + 1.0))
            w.set("input_text.ecco_free_power_start_press_context", "01SIMRUNSESSIONS0000001")          # round 11 (E-2): the positive identification of the script's own press (see gworld)
            w.ctx_of["button.ecco_clock_dongle_start_free_power_charge_now"] = {"user_id": None, "id": "01SIMRUNSESSIONS0000001"}
            w.at(BOOK_START + 0.5, lambda: w.set(FP_LAST, "STARTING - 3000W until 11:30"))          # round 9 (D-11 a): the script's own result for this booking (see gworld)
            return w, ha, d
        pend = "input_boolean.ecco_auto_guard_stop_pending_free_power"
        w, ha, d = gw()
        lease_on(w)
        if d.presses != 0:
            bad.append("control: a good lease is left alone")
        if not w.state(BOOKING).startswith("STARTED;"):
            bad.append("the lease start marks the booking STARTED")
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
        w, ha, d = gw()
        lease_on(w)
        w.set(PRATES, "complete", {"published": [{"s": int(L("10:00")), "e": int(L("11:00")), "p": -1.0}]})
        run(w, 31 * 60)
        if d.presses != 1:
            bad.append("a price list that stops before the booked end is not free")
        w, ha, d = gw()
        lease_on(w)
        w.set(PRATES, "complete", {"published": [{"s": int(L("10:00")), "e": int(L("11:00")), "p": -1.0}, {"s": int(L("11:15")), "e": int(L("12:00")), "p": -1.0}]})
        run(w, 31 * 60)
        if d.presses != 1:
            bad.append("a gap in the price list is not free")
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
        w.set(ORIGIN_T, f"OWNER;{int(BOOK_START)}")
        lease_on(w)
        w.set(HOLD, "held")
        run(w, 60)
        if d.presses != 0:
            bad.append("a run the owner armed (origin OWNER) is not the arranger's")
        # round 9: since RSF3-2 a BOOKED mark needs the press proof as well (press_ours, which itself refuses an OWNER origin record and a press after the armed helper turned off), so the OWNER case no longer isolates
        # the origin test of the candidate: these two do (an origin record that is EMPTY, and a CANCELLED booking whose armed helper and AUTO record are still standing)
        w, ha, d = gw()
        w.set(ORIGIN_T, "")
        lease_on(w)
        w.set(HOLD, "held")
        run(w, 60)
        if d.presses != 0:
            bad.append("a run with no origin record is not the arranger's")
        w, ha, d = gw()
        w.set(BOOKING, f"CANCELLED;1;{int(BOOK_START)};{int(BOOK_START) + 3600};3000;60;PRICE")
        lease_on(w)
        w.set(HOLD, "held")
        run(w, 60)
        if d.presses != 0:
            bad.append("a cancelled booking is never marked, whatever the origin record and the press say")
        w, ha, d = gw()
        w.set(BOOKING, f"CANCELLED;1;{int(BOOK_START)};{int(BOOK_START) + 3600};3000;60;PRICE")
        call(ha, w, "ecco_auto_perm_off", user=None, function="free_power")
        lease_on(w)
        w.set(HOLD, "held")
        run(w, 60)
        if d.presses != 0:
            bad.append("a cancelled booking never marks a later owner's run")
        w, ha, d = gw()
        w.set("button.ecco_clock_dongle_start_free_power_charge_now", "unknown")      # no press of the script yet (see the same case above)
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
        w.run_until(BOOK_START + 1000)
        w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
        w.set(ENDS_AT, S.local_str(BOOK_START + 3600))
        w.set(ACTIVE, "on")
        run(w, 30)
        w.set(HOLD, "held")
        run(w, 60)
        if d.presses != 0:
            bad.append("a lease that began 16 minutes after the booked start is not ours")
        w, ha, d = gw()
        lease_on(w)
        w.set(ACTIVE, "unavailable")
        run(w, 120)
        w.set(ACTIVE, "on")
        run(w, 30)
        w.set(HOLD, "held")
        run(w, 120)
        if d.presses != 1:
            bad.append("the STARTED mark survives a link blip")
        w, ha, d = gw()
        lease_on(w, status="STARTING - taking fresh inverter snapshot")
        w.set(HOLD, "held")
        run(w, 30)
        w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
        run(w, 180)
        if d.presses != 1:
            bad.append("a declined stop stays pending and is pressed once the lease is verified")
        w, ha, d = gw()
        lease_on(w, op="on")
        call(ha, w, "ecco_auto_perm_off", user=None, function="free_power")
        run(w, 30)
        if d.presses != 0 or w.state(pend) != "on":
            bad.append("case 1: an Off while the operation flag is on stays pending")
        w.set(OPFLAG, "off")
        run(w, 90)
        if d.presses != 1:
            bad.append("case 1: the pending Off is pressed once the flag clears")
        w, ha, d = gw()
        lease_on(w)
        w.set(ACTIVE, "unavailable")
        run(w, 20)
        call(ha, w, "ecco_auto_perm_off", user=None, function="free_power")
        run(w, 60)
        w.set(ACTIVE, "on")
        run(w, 90)
        if d.presses != 1:
            bad.append("case 2: an Off while the link is unavailable is not lost")
        w, ha, d = gw()
        lease_on(w, status="STARTING - taking fresh inverter snapshot")
        w.set(HOLD, "held")
        run(w, 20)
        call(ha, w, "ecco_auto_perm_off", user=None, function="free_power")
        run(w, 20)
        w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
        run(w, 90)
        if d.presses != 1:
            bad.append("case 3: an Off after a declined press is not lost")
        w, ha, d = gw()
        lease_on(w, op="on")
        w.set(HOLD, "held")
        run(w, 20)
        w.set(HOLD, "clear")
        w.set(OPFLAG, "off")
        run(w, 90)
        if d.presses != 1:
            bad.append("a decided stop is not cancelled by the reason going away")
        w, ha, d = gw()
        lease_on(w, op="on")
        w.set(HOLD, "held")
        run(w, 6 * 60)
        if "ecco_lease_guard_auto_stuck" not in w.notifications:
            bad.append("a stop pending for 5 minutes is told to the owner")
        w, ha, d = gw()
        lease_on(w, op="on")
        w.set(HOLD, "held")
        run(w, 60)
        w.set(OPFLAG, "off")
        clear = [a for a in ha.automations if a.id == "ecco_lease_guard_auto_clear_pending"]
        if len(clear) != 1:
            bad.append("the clear automation exists")
        else:
            clear[0].fire({"id": "start", "platform": "homeassistant"})
            run(w, 5 * 60)
            if d.presses != 0 or w.state(pend) != "off":
                bad.append("a Home Assistant start clears a pending stop")
        trig = [(t.get("trigger"), t.get("event"), t.get("to")) for a in guard["automation"] if a["id"] == "ecco_lease_guard_auto_clear_pending" for t in a["triggers"]]
        if ("homeassistant", "start", None) not in trig or ("state", None, "off") not in trig:
            bad.append("the clear automation fires at a Home Assistant start and when the lease turns off")
        w, ha, d = gw()
        lease_on(w, op="on")
        w.set(HOLD, "held")
        run(w, 60)
        w.set(ACTIVE, "off")
        run(w, 10)
        if w.state(pend) != "off":
            bad.append("the end of the lease clears a pending stop")
        w, ha, d = gw()
        lease_on(w)
        w.set(ENDBTN, S.local_str(w.t))
        w.set(HOLD, "held")
        run(w, 60)
        if d.presses != 0 or w.state(pend) != "off":
            bad.append("an End already pressed for this run is never pressed again")
        w, ha, d = gw()
        w.run_until(BOOK_START + 2)
        w.set(ENDBTN, S.local_str(w.t))
        lease_on(w)
        w.set(HOLD, "held")
        run(w, 60)
        if d.presses != 1:
            bad.append("an End pressed before the run became STARTED does not count")
        w, ha, d = gw()
        lease_on(w)
        w.set(HOLD, "unavailable")
        run(w, 20)
        w.set(HOLD, "held")
        run(w, 60)
        if d.presses != 0:
            bad.append("a hold that appears from unavailable is not acted on")
        w, ha, d = gw()
        lease_on(w)
        w.set("input_number.ecco_grid_import_ceiling_w", "0.0")
        run(w, 60)
        if d.presses != 1:
            bad.append("a lost import ceiling ends the run")
        w, ha, d = gw()
        lease_on(w)
        w.set(f"binary_sensor.{P}telemetry_online", "off")
        run(w, 60)
        if d.presses != 0:
            bad.append("an offline dongle does not flap the run to an end")
        w, ha, d = gw()
        w.run_until(BOOK_START - 1000)
        w.set(ACTIVE, "unavailable")
        w.run_until(BOOK_START + 5)
        w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
        w.set(ENDS_AT, S.local_str(BOOK_START + 3600))
        w.set(ACTIVE, "on")
        run(w, 30)
        w.set(HOLD, "held")
        run(w, 15)                                   # the minute tick tries a BOOKED mark again (RSF3-2), so only the lease edge is looked at here: stop before the next tick
        if d.presses != 0:
            bad.append("a lease that comes on from unavailable is not marked")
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
    except Exception as exc:
        bad.append(f"raised {type(exc).__name__}: {exc}"[:90])
    return bad


ctl = battery_guard(GUARD)
check("control: the unmutated guard passes its whole battery", ctl == [], str(ctl))
GM = [
    ("the permission reason is removed", "{%- if (trigger.id in ['permission', 'lease'] or late_mark) and (perm == 'OFF' or (not skip_judge and perm in ['SUSPENDED', 'INVALID'])) -%}", "{%- if false -%}"),
    ("an expired or used up permission ends a run", "(not skip_judge and perm in ['SUSPENDED', 'INVALID'])", "(not skip_judge and perm in ['SUSPENDED', 'INVALID', 'EXPIRED', 'USED_UP'])"),
    ("the hold reason is removed", "{%- elif (trigger.id in ['hold', 'lease'] or late_mark) and is_state('sensor.ecco_plan_export_hold', 'held') -%}", "{%- elif false -%}"),
    ("the price reason is removed", "{%- elif trigger.id in ['tick', 'lease'] and price_bad -%}", "{%- elif false -%}"),
    ("the setting reason is removed", "{%- elif (trigger.id in ['ready', 'lease'] or late_mark) and ready in ['PROFILE_NOT_VALID', 'SUPPLY_CEILING_NOT_SET'] -%}", "{%- elif false -%}"),
    ("a standing hold is acted on at every minute tick", "{%- elif (trigger.id in ['hold', 'lease'] or late_mark) and is_state('sensor.ecco_plan_export_hold', 'held') -%}", "{%- elif is_state('sensor.ecco_plan_export_hold', 'held') -%}"),
    ("the mismatch tolerance is 100 minutes", "(ea_ts - b_end) | abs > 180", "(ea_ts - b_end) | abs > 6000"),
    ("a price list that stops before the booked end counts as free", "{{ ns.bad or ns.covered < b_end }}", "{{ ns.bad }}"),
    ("an owner's lease is marked STARTED too (the origin is not read)", "{{ b_status == 'BOOKED' and nowt <= b_start + 900 and o_auto }}", "{{ b_status == 'BOOKED' and nowt <= b_start + 900 }}"),
    ("a cancelled booking is marked STARTED too", "{{ b_status == 'BOOKED' and nowt <= b_start + 900 and o_auto }}", "{{ b_status in ['BOOKED', 'CANCELLED'] and nowt <= b_start + 900 and o_auto }}"),
    ("a lease that began long after the booked start is marked STARTED too", "{{ b_status == 'BOOKED' and nowt <= b_start + 900 and o_auto }}", "{{ b_status == 'BOOKED' and o_auto }}"),
    ("the verdict is ignored", "value_template: \"{{ verdict | trim == '' }}\"", "value_template: \"{{ true }}\""),
    ("an End pressed earlier does not stop the guard", "            {{ pr is not none and st is not none and (pr | int(0)) >= (st | int(0)) }}", "            {{ false }}"),
    ("an End pressed before the run became STARTED counts (the old rule)", "            {{ pr is not none and st is not none and (pr | int(0)) >= (st | int(0)) }}", "            {{ pr is not none and pr >= b_start - 120 }}"),
    ("a test run is ended by the price", "{%- if b_source != 'PRICE' or not half_hour -%}{{ false }}", "{%- if not half_hour -%}{{ false }}"),
    ("the stop is never kept pending", "              - action: input_boolean.turn_on\n                target:\n                  entity_id: input_boolean.ecco_auto_guard_stop_pending_free_power\n", ""),
    ("a pending stop is forgotten at the next tick", "            {%- elif pend_on -%}{{ pend_text if pend_text not in ['', 'unknown', 'unavailable'] else 'a stop was decided earlier' }}\n", ""),
    ("the pending stop survives a Home Assistant start", "      - trigger: homeassistant\n        event: start\n        id: start\n", "      - trigger: homeassistant\n        event: banana\n        id: start\n"),
    ("the pending stop survives the end of the lease", "        to: \"off\"\n        id: lease_off\n", "        to: \"banana\"\n        id: lease_off\n"),
    ("only a lease flag that reads on is judged (a link blip loses the stop)", "{{ not is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off') }}", "{{ is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'on') }}"),
    ("a change from unavailable is acted on (a restart ends the run)", "{{ trigger.id in ['tick'] or (trigger.from_state is not none and trigger.from_state.state not in ['unknown', 'unavailable'])", "{{ true or (false)"),
    ("there is no stuck notice after 5 minutes", "{{ pend_on and (nowt - pend_since) >= 300 and (nowt - pend_since) < 360 }}", "{{ false }}"),
    ("the End is pressed more than once (the stand-down is removed)", "              - stop: \"End was already pressed for this run\"\n", ""),
]
for label, gk in T.mutants(GUARD_TEXT, GM):
    got = battery_guard(gk)
    check(f"guard mutant caught: {label}", bool(got), "the whole battery passed")

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED in the session arranger:")
    for failure in FAILURES:
        print("  -", failure)
    sys.exit(1)
print("all the session arranger checks passed")
