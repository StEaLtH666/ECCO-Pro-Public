#!/usr/bin/env python3
"""Offline tests for the Scheduled Dump to Grid package and its Free Power
schedule-overlap counterpart (2026-09-26 pre-live hardening).

Structural checks (helper/entity mapping to the card + dashboard, deployment
manifest, no direct register-write services) plus BEHAVIOURAL evaluation of
the packages' own Jinja templates (schedule overlap, TOU charging-slot
overlap) using jinja2 with small stand-ins for the Home Assistant template
functions they use (states, as_timestamp, timestamp_local, the `match` test).

NOTE: this does not prove the templates render identically inside a real
Home Assistant instance - only `ha core check` plus live observation can
prove that. The package remains STAGED / NOT LIVE-PROVEN.
"""

from __future__ import annotations

import re
import sys
from datetime import datetime
from pathlib import Path

import jinja2
import yaml

ROOT = Path(__file__).resolve().parents[2]
DUMP_PKG = ROOT / "home-assistant" / "packages" / "ecco_dump_to_grid_schedule.yaml"
FP_PKG = ROOT / "home-assistant" / "packages" / "ecco_free_power_schedule.yaml"
DASHBOARD = ROOT / "home-assistant" / "dashboards" / "ecco_pro.yaml"
MANIFEST = ROOT / "deployment" / "ha-manifest.yaml"

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


dump = yaml.safe_load(DUMP_PKG.read_text(encoding="utf-8"))
fp = yaml.safe_load(FP_PKG.read_text(encoding="utf-8"))

print("[1] Helper set and card/dashboard mapping")
helpers = {
    "armed": "input_boolean.ecco_dump_to_grid_schedule_armed",
    "start": "input_datetime.ecco_dump_to_grid_schedule_start",
    "duration": "input_number.ecco_dump_to_grid_schedule_duration",
    "power": "input_number.ecco_dump_to_grid_schedule_power",
    "stop_soc": "input_number.ecco_dump_to_grid_schedule_stop_soc",
    "last_result": "input_text.ecco_dump_to_grid_schedule_last_result",
    "cancel": "script.ecco_dump_to_grid_cancel_schedule",
}
defined = set()
for domain in ("input_boolean", "input_datetime", "input_number", "input_text", "script"):
    for key in (dump.get(domain) or {}):
        defined.add(f"{domain}.{key}")
for name, entity in helpers.items():
    check(f"package defines {entity}", entity in defined)
check("package defines the ECCO Dump to Grid Schedule Status template sensor (-> sensor.ecco_dump_to_grid_schedule_status)",
      any(s.get("name") == "ECCO Dump to Grid Schedule Status" for t in dump["template"] for s in t.get("sensor", [])))

dash = yaml.safe_load(DASHBOARD.read_text(encoding="utf-8"))


def find_card(node):
    if isinstance(node, dict):
        if node.get("type") == "custom:ecco-energy-actions-card":
            return node
        for v in node.values():
            hit = find_card(v)
            if hit:
                return hit
    elif isinstance(node, list):
        for v in node:
            hit = find_card(v)
            if hit:
                return hit
    return None


card = find_card(dash)
dump_sched = (card or {}).get("dump_to_grid", {}).get("schedule", {})
for name, entity in helpers.items():
    check(f"dashboard card dump_to_grid.schedule.{name} maps to the package's {entity}", dump_sched.get(name) == entity,
          str(dump_sched.get(name)))
check("dashboard schedule status maps to sensor.ecco_dump_to_grid_schedule_status",
      dump_sched.get("status") == "sensor.ecco_dump_to_grid_schedule_status")

print("")
print("[2] Deployment manifest")
manifest = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))
sources = [p["source"] for p in manifest["home_assistant_packages"]]
dests = [p["destination"] for p in manifest["home_assistant_packages"]]
check("ha-manifest lists the Dump schedule package", "home-assistant/packages/ecco_dump_to_grid_schedule.yaml" in sources)
check("...deployed to /config/packages/ecco_dump_to_grid_schedule.yaml",
      "/config/packages/ecco_dump_to_grid_schedule.yaml" in dests)
check("...and the Free Power schedule package is still listed", "home-assistant/packages/ecco_free_power_schedule.yaml" in sources)

print("")
print("[3] No direct register-write path from Home Assistant")
text = DUMP_PKG.read_text(encoding="utf-8")
actions = set(re.findall(r"action:\s*([a-z_]+\.[a-z_]+)", text))
allowed = {"input_text.set_value", "number.set_value", "switch.turn_on", "switch.turn_off", "button.press",
           "input_boolean.turn_off", "script.ecco_dump_to_grid_start_scheduled",
           # dgs1: a failed or missed scheduled start raises (and a later start clears) a persistent notification
           "persistent_notification.create", "persistent_notification.dismiss",
           # r9: the capture automation writes the captured Home Assistant start into the package's own helper
           "input_datetime.set_datetime"}
check("every service the package calls is staging/arm/press/helper-only", actions <= allowed, f"{sorted(actions - allowed)}")
check("no modbus/esphome raw-write services", not re.search(r"modbus\.|esphome\.|write_register", text))
check("the only firmware entities touched are the Dump staging numbers, the Dump write-enable and the Dump START button",
      set(re.findall(r"(?:number|switch|button)\.ecco_clock_dongle_\w+", text)) == {
          "number.ecco_clock_dongle_dump_to_grid_duration",
          "number.ecco_clock_dongle_dump_to_grid_export_power",
          "number.ecco_clock_dongle_dump_to_grid_stop_soc",
          "switch.ecco_clock_dongle_dump_to_grid_write_enable",
          "button.ecco_clock_dongle_start_dump_to_grid_now",
      })
# The recovery-action words are assembled from fragments on purpose: this
# file lives under home-assistant/, which registry/tests/
# test_free_power_recovery_evidence.py scans for those exact tokens (no HA
# file may reference a recovery-execute action).
RECOVERY_TOKENS = ("force_restore" + "_original", "accept" + "_current_state")
check("no HA package references the Dump recovery buttons (no automatic Force/Accept caller)",
      not any(any(tok in p.read_text(encoding="utf-8") for tok in RECOVERY_TOKENS)
              for p in (ROOT / "home-assistant" / "packages").glob("*.yaml")))

print("")
print("[4] Template behaviour - schedule overlap and TOU charging-slot refusal")


def arm_branches(pkg, automation_id):
    auto = next(a for a in pkg["automation"] if a["id"] == automation_id)
    choose = next(a["choose"] for a in auto["actions"] if "choose" in a)
    return auto, choose


def render(template: str, state: dict, variables: dict) -> str:
    env = jinja2.Environment()

    def states(entity_id):
        return state.get(entity_id, "unknown")

    def as_timestamp(value, default=None):
        try:
            return datetime.strptime(str(value), "%Y-%m-%d %H:%M:%S").timestamp()
        except ValueError:
            return default

    env.globals.update(states=states, as_timestamp=as_timestamp,
                       is_state=lambda e, v: state.get(e) == v, namespace=jinja2.utils.Namespace)
    env.filters["timestamp_local"] = lambda ts: datetime.fromtimestamp(float(ts)).isoformat()
    env.tests["match"] = lambda value, pattern: re.match(pattern, str(value)) is not None
    return env.from_string(template).render(**variables).strip()


def branch_fires(branch, state, variables) -> bool:
    for cond in branch["conditions"]:
        if cond["condition"] == "state":
            if state.get(cond["entity_id"]) != cond["state"]:
                return False
        elif cond["condition"] == "template":
            if render(cond["value_template"], state, variables) != "True":
                return False
        else:
            raise AssertionError(cond)
    return True


_, dump_choose = arm_branches(dump, "ecco_dump_to_grid_schedule_arm_validation")
dump_overlap = next(b for b in dump_choose if "overlaps the armed Scheduled Free Power window" in str(b["sequence"]))
dump_slot = next(b for b in dump_choose if "charge source set" in str(b["sequence"]))
dump_target = next(b for b in dump_choose if "has a target SOC at or above the Stop SOC" in str(b["sequence"]))   # 23 Dec 2026: the slot-target refusal
_, fp_choose = arm_branches(fp, "ecco_free_power_schedule_arm_validation")
fp_overlap = next(b for b in fp_choose if "overlaps the armed Scheduled Dump to Grid window" in str(b["sequence"]))


def ts(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M:%S").timestamp()


base = {
    "input_boolean.ecco_free_power_schedule_armed": "on",
    "input_datetime.ecco_free_power_schedule_start": "2026-09-27 17:00:00",
    "input_number.ecco_free_power_schedule_duration": "60",
    "input_boolean.ecco_dump_to_grid_schedule_armed": "on",
    "input_datetime.ecco_dump_to_grid_schedule_start": "2026-09-27 17:00:00",
    "input_number.ecco_dump_to_grid_schedule_duration": "30",
}
dump_vars = lambda start: {"start_ts": ts(start)}  # noqa: E731
check("Dump arm refused: same start minute as an armed Free Power schedule",
      branch_fires(dump_overlap, base, dump_vars("2026-09-27 17:00:00")))
check("Dump arm refused: starts inside the armed Free Power window",
      branch_fires(dump_overlap, {**base, "input_datetime.ecco_dump_to_grid_schedule_start": "2026-09-27 17:45:00"},
                   dump_vars("2026-09-27 17:45:00")))
check("Dump arm refused: ends within 2 minutes of the Free Power start (restore buffer)",
      branch_fires(dump_overlap, {**base, "input_datetime.ecco_dump_to_grid_schedule_start": "2026-09-27 16:29:00"},
                   dump_vars("2026-09-27 16:29:00")))
check("Dump arm allowed: well clear of the Free Power window",
      not branch_fires(dump_overlap, {**base, "input_datetime.ecco_dump_to_grid_schedule_start": "2026-09-27 19:00:00"},
                       dump_vars("2026-09-27 19:00:00")))
check("Dump arm allowed: Free Power schedule not armed",
      not branch_fires(dump_overlap, {**base, "input_boolean.ecco_free_power_schedule_armed": "off"},
                       dump_vars("2026-09-27 17:00:00")))
check("Free Power arm refused: overlaps an armed Dump schedule",
      branch_fires(fp_overlap, base, {"start_ts": ts("2026-09-27 17:00:00")}))
check("Free Power arm unaffected when the Dump package is absent (helper never 'on')",
      not branch_fires(fp_overlap, {k: v for k, v in base.items() if "dump_to_grid" not in k},
                       {"start_ts": ts("2026-09-27 17:00:00")}))

slots = {}
for i, (t, c) in enumerate([("00:00", "Grid"), ("05:30", "None"), ("08:00", "None"),
                            ("16:00", "None"), ("19:00", "None"), ("23:30", "None")], start=1):
    slots[f"sensor.ecco_clock_dongle_ecco_timezone{i}_time"] = t
    slots[f"sensor.ecco_clock_dongle_ecco_timezone{i}_charge"] = c


def slot_hit(start, duration, extra=None):
    state = {**slots, "input_number.ecco_dump_to_grid_schedule_duration": str(duration), **(extra or {})}
    return branch_fires(dump_slot, state, {"start_ts": ts(start)})


check("slot check: 02:00 (inside the slot-1 grid-charge window) refused", slot_hit("2026-09-27 02:00:00", 10))
check("slot check: 23:50 + 30 min (crosses midnight into slot 1) refused", slot_hit("2026-09-27 23:50:00", 30))
check("slot check: 14:00 + 60 min (slot 3, no charge source) allowed", not slot_hit("2026-09-27 14:00:00", 60))
check("slot check: 23:00 + 20 min (ends before 00:00) allowed", not slot_hit("2026-09-27 23:00:00", 20))
check("slot check: slot sensors unavailable -> does not refuse (defers to the firmware's own START check)",
      not slot_hit("2026-09-27 02:00:00", 10, {"sensor.ecco_clock_dongle_ecco_timezone3_time": "unavailable"}))

print("")
print("[5] Slot target against the Stop SOC at arming (23 Dec 2026)")
# the six slots of this suite: 00:00 (Grid charge, target 100), then 05:30, 08:00, 16:00, 19:00, 23:30 with no charge source and target 5 (the slot defaults)
TARGETS = [100, 5, 5, 5, 5, 5]
for i, tg in enumerate(TARGETS, start=1):
    slots[f"sensor.ecco_clock_dongle_ecco_timezone{i}_soc"] = str(tg)
NO_CHARGE = {"sensor.ecco_clock_dongle_ecco_timezone1_charge": "None"}      # slot 1 as a plain discharge slot, so that the walk is about targets only


def target(i, value):
    return {f"sensor.ecco_clock_dongle_ecco_timezone{i}_soc": str(value)}


def target_hit(start, duration, stop=25, extra=None):
    state = {**slots, **NO_CHARGE, "input_number.ecco_dump_to_grid_schedule_duration": str(duration), **(extra or {})}
    return branch_fires(dump_target, state, {"start_ts": ts(start), "scheduled_stop_soc": stop})


check("the slot-target refusal is a branch of the arm validation's choose, after the charge-source refusal (every older refusal keeps its own text first)",
      dump_choose.index(dump_target) == dump_choose.index(dump_slot) + 1 == len(dump_choose) - 1)
check("target below the Stop SOC (24 against 25) in the slot the window sits in: allowed", not target_hit("2026-09-27 10:00:00", 60, 25, target(3, 24)))
check("target EQUAL to the Stop SOC (25 against 25): refused", target_hit("2026-09-27 10:00:00", 60, 25, target(3, 25)))
check("target above the Stop SOC (26 against 25): refused", target_hit("2026-09-27 10:00:00", 60, 25, target(3, 26)))
check("the default targets (5) against a Stop SOC of 25: allowed", not target_hit("2026-09-27 10:00:00", 60, 25))
check("a high target in a slot the window does not touch (slot 2, 05:30-08:00; the window is 10:00-11:00) does not matter", not target_hit("2026-09-27 10:00:00", 60, 25, target(2, 90)))
check("a high target in the slot the window touches (slot 3, 08:00-16:00) at the window's first minute, last minute and a middle minute: refused",
      all(target_hit(s_, d_, 25, target(3, 60)) for s_, d_ in (("2026-09-27 08:00:00", 30), ("2026-09-27 15:00:00", 60), ("2026-09-27 12:00:00", 30))))
check("a window that ENDS exactly where the next slot begins touches that slot (the end minute counts, as for the charge-source check)",
      target_hit("2026-09-27 15:00:00", 60, 25, target(4, 40)) and not target_hit("2026-09-27 15:00:00", 59, 25, target(4, 40)))
check("a window that spans two slots is refused when EITHER target is at or above the Stop SOC",
      target_hit("2026-09-27 15:30:00", 60, 25, target(3, 30)) and target_hit("2026-09-27 15:30:00", 60, 25, target(4, 30)) and not target_hit("2026-09-27 15:30:00", 60, 25))
check("the Stop SOC is read from the helper's value: the same slot target is refused at Stop SOC 25 and allowed at Stop SOC 40",
      target_hit("2026-09-27 10:00:00", 60, 25, target(3, 30)) and not target_hit("2026-09-27 10:00:00", 60, 40, target(3, 30)))
check("the top of the range: target 89 against Stop SOC 90 allowed, 90 against 90 refused",
      not target_hit("2026-09-27 10:00:00", 60, 90, target(3, 89)) and target_hit("2026-09-27 10:00:00", 60, 90, target(3, 90)))
# over midnight: 23:40 for 30 minutes sits in slot 6 (23:30-24:00) and then in slot 1 (00:00-05:30)
check("a window over midnight (23:40 + 30 min) is refused for a high target in the slot after midnight (slot 1) and for one in the slot before it (slot 6), and allowed when both are low",
      target_hit("2026-09-27 23:40:00", 30, 25, target(1, 30)) and target_hit("2026-09-27 23:40:00", 30, 25, target(6, 30))
      and not target_hit("2026-09-27 23:40:00", 30, 25, target(1, 5)))
check("...the same window ending before midnight (23:40 + 15 min) never reads slot 1: a high slot 1 target does not matter",
      not target_hit("2026-09-27 23:40:00", 15, 25, target(1, 100)))
check("the first slot's default of 100 stops a window that touches it (the charge slot): refused as well by the target branch (the charge branch speaks first)",
      target_hit("2026-09-27 02:00:00", 30, 25, {"sensor.ecco_clock_dongle_ecco_timezone1_charge": "Grid"}) and branch_fires(dump_slot, {**slots, "input_number.ecco_dump_to_grid_schedule_duration": "30"}, {"start_ts": ts("2026-09-27 02:00:00")}))
for bad in ("unavailable", "unknown", "", "banana", "-3", "101", "nan"):
    check(f"an unreadable or out-of-range target ({bad!r}) in a slot the window touches: refused (fail closed)", target_hit("2026-09-27 10:00:00", 60, 25, target(3, bad)))
    check(f"...the same value in a slot the window does not touch: allowed", not target_hit("2026-09-27 10:00:00", 60, 25, target(2, bad)))
check("a slot table whose TIMES cannot be read defers to the firmware's own refusal (not refused here, even with a high target)",
      not target_hit("2026-09-27 10:00:00", 60, 25, {**target(3, 90), "sensor.ecco_clock_dongle_ecco_timezone5_time": "unavailable"}))
check("a window with no readable start (start_ts 0) is not read by this branch (the start-time refusals own that case)",
      not branch_fires(dump_target, {**slots, **NO_CHARGE, "input_number.ecco_dump_to_grid_schedule_duration": "60"}, {"start_ts": 0, "scheduled_stop_soc": 25}))
# TS-3 (round 2): a run minute that belongs to no slot. With all six slot times equal every slot has zero length, so no minute is inside any slot: refused (fail closed).
def at_times(times):
    return {f"sensor.ecco_clock_dongle_ecco_timezone{i}_time": t_ for i, t_ in enumerate(times, start=1)}


for tm in ("00:00", "06:00", "23:59"):
    check(f"six equal slot times ({tm}): no slot holds the window; refused, whatever the targets (all 5 here) and whichever minute the window starts in",
          all(target_hit(s_, 30, 25, at_times((tm,) * 6)) for s_ in ("2026-09-27 02:00:00", "2026-09-27 10:00:00", "2026-09-27 23:50:00")))
check("...even a window of a single minute (duration 0) is refused with six equal times", target_hit("2026-09-27 10:00:00", 0, 25, at_times(("06:00",) * 6)))
check("two slots with the same time (one has zero length) while the others cover the day: allowed (low targets)",
      not target_hit("2026-09-27 10:00:00", 60, 25, at_times(("00:00", "05:30", "05:30", "16:00", "19:00", "23:30"))))
check("five equal times and one different (the wrap-around slots still cover every minute): allowed with low targets, refused with a high target in the slot the window sits in",
      not target_hit("2026-09-27 10:00:00", 60, 25, at_times(("06:00",) * 5 + ("07:00",)))
      and target_hit("2026-09-27 10:00:00", 60, 25, {**at_times(("06:00",) * 5 + ("07:00",)), **target(6, 30)}))
check("six equal times with one unreadable still defers to the firmware (this branch needs six readable times)",
      not target_hit("2026-09-27 10:00:00", 60, 25, at_times(("00:00", "unavailable") + ("00:00",) * 4)))
text_target = next(a["data"]["value"] for a in dump_target["sequence"] if a["action"] == "input_text.set_value")
shown = " ".join(render(text_target, {}, {"scheduled_stop_soc": 40}).split())
shown_90 = " ".join(render(text_target, {}, {"scheduled_stop_soc": 90}).split())
check("the longest refusal text (Stop SOC 90, the top of its 10 to 90 range) also fits the 255 character helper whole", len(shown_90) <= 255 and "(90%)" in shown_90, f"{len(shown_90)}")
check("the refusal text names the Stop SOC and what to do, and fits the 255 character helper whole", "(40%)" in shown and "Lower that slot's target or choose another window" in shown and "the slot times leave a gap" in shown and len(shown) <= 255
      and shown.startswith("REJECTED - "), f"{len(shown)}: {shown}")
check("the refusal turns the armed helper off and writes only the schedule's last-result text (the same two writes as every other refusal)",
      [a["action"] for a in dump_target["sequence"]] == ["input_boolean.turn_off", "input_text.set_value"]
      and dump_target["sequence"][0]["target"]["entity_id"] == "input_boolean.ecco_dump_to_grid_schedule_armed")

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED:")
    for n in FAILURES:
        print(f"  - {n}")
else:
    print("All Scheduled Dump to Grid package checks PASSED.")
print("")
print("NOTE: jinja2 with stand-in HA helpers is not Home Assistant itself - only `ha core check` plus live")
print("observation can prove the templates render identically there. This package remains STAGED / NOT LIVE-PROVEN.")
if FAILURES:
    sys.exit(1)
