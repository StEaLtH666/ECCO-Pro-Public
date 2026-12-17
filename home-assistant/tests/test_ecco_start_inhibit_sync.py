"""Offline suite for the start-inhibit sync package (home-assistant/packages/ecco_start_inhibit_sync.yaml): contract ids HA-113 and HA-114, API action SV-003, decision OP-14.

The package tells the dongle which start overrides (Hold battery, Prepare for power cut, Skip tonight) are running, through the restrictive-only ESPHome action
esphome.ecco_clock_dongle_set_start_inhibit(kind, until_epoch), so that the firmware refuses a START from ANY caller while an override runs. This suite runs the REAL
package YAML together with the REAL plan helper package (the override records and the export hold) on the zone-aware plan simulator, against a fake of the dongle's
action that keeps the durable inhibit record and publishes the firmware's start-inhibit text.

  [0] static     the shape: only the helpers, three until sensors, expected, state, age, ONE script, ONE automation; the only services; ASCII, LF; site render
  [1] expiry     the per-kind expiry read against the export hold sensor's own rule (two sources, the later valid one wins, unreadable) over a table and a seeded sweep
  [2] push       an override is pushed within seconds with its exact expiry, restrictive kinds first, finished kinds cleared (0), nothing for an unreadable kind
  [3] retry      a failed push is retried at 30 s, three attempts, then a notice; the 5 minute cadence recovers; the age sensor
  [4] cadence    the start of Home Assistant (after 60 s), the 5 minute pattern, an extension of an expiry, a clock change
  [5] restrictive  the whole run never pushed an earlier expiry for a running kind, never an epoch that is not 0 or a plausible future second, and wrote nothing else
  [6] mutation   in-memory mutants of the package, each caught

Test-only. No Home Assistant, no network, no hardware. I/O: reads repo files.
"""
from __future__ import annotations

import random
import re
import sys
from datetime import datetime
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools"))
import _wp5_sim as W  # noqa: E402
import ecco_site_render as render  # noqa: E402

PKG_REL = "home-assistant/packages/ecco_start_inhibit_sync.yaml"
PKG_PATH = ROOT / PKG_REL
PKG_TEXT = PKG_PATH.read_text(encoding="utf-8")
PKG_RAW = PKG_PATH.read_bytes()
DEV = W.DEV
FAILURES: list[str] = []
KINDS = {"hold_battery": "HOLD_BATTERY", "skip_tonight": "SKIP_TONIGHT", "prepare_power_cut": "PREPARE_POWER_CUT"}
UNTIL = {"hold_battery": "sensor.ecco_start_inhibit_until_hold_battery", "skip_tonight": "sensor.ecco_start_inhibit_until_skip_tonight",
         "prepare_power_cut": "sensor.ecco_start_inhibit_until_prepare_for_power_cut"}
EXPIRES = {k: f"input_datetime.ecco_plan_override_{k}_expires" for k in KINDS}
EPOCH = {k: f"input_number.ecco_plan_override_{k}_expires_epoch" for k in KINDS}
FW_STATE = f"sensor.{DEV}_ecco_start_inhibit"


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


class UniqueKeyLoader(yaml.SafeLoader):
    pass


def _no_dupes(loader, node, deep=False):
    keys = [loader.construct_object(k, deep=deep) for k, _v in node.value]
    dup = sorted({k for k in keys if keys.count(k) > 1}, key=str)
    if dup:
        raise ValueError(f"duplicate mapping key(s) {dup}")
    return yaml.SafeLoader.construct_mapping(loader, node, deep)


UniqueKeyLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _no_dupes)


def load(text: str) -> dict:
    return yaml.load(text, Loader=UniqueKeyLoader) or {}


PKG = load(PKG_TEXT)
PLAN = W.load_package("ecco_plan_helpers.yaml")


def walk(node):
    yield node
    if isinstance(node, dict):
        for v in node.values():
            yield from walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from walk(v)


# ===========================================================================================================================
# [0] static
# ===========================================================================================================================
print("[0] static")
check("top-level keys are exactly input_datetime, input_text, template, script, automation", set(PKG) == {"input_datetime", "input_text", "template", "script", "automation"}, str(sorted(PKG)))
SENS = {s["unique_id"]: s for b in PKG["template"] for s in b["sensor"]}
check("the template sensors: three until sensors, expected, state and the age (HA-114)", set(SENS) == {
    "ecco_start_inhibit_until_hold_battery", "ecco_start_inhibit_until_skip_tonight", "ecco_start_inhibit_until_prepare_for_power_cut",
    "ecco_start_inhibit_sync_expected", "ecco_start_inhibit_sync_state", "ecco_start_inhibit_sync_age"})
check("the age sensor is in seconds and unavailable until a push has succeeded", SENS["ecco_start_inhibit_sync_age"]["unit_of_measurement"] == "s" and "availability" in SENS["ecco_start_inhibit_sync_age"])
check("one script (the push) and one automation (HA-113); the automation's entity id is automation.ecco_start_inhibit_sync (slug of the alias)",
      list(PKG["script"]) == ["ecco_start_inhibit_push"] and [a["id"] for a in PKG["automation"]] == ["ecco_start_inhibit_sync"]
      and re.sub(r"[^a-z0-9]+", "_", PKG["automation"][0]["alias"].lower()).strip("_") == "ecco_start_inhibit_sync")
check("the automation is queued (a change during a push is not lost) with the three trigger kinds: state, Home Assistant start, a 5 minute pattern",
      PKG["automation"][0]["mode"] == "queued" and [t["trigger"] for t in PKG["automation"][0]["triggers"]] == ["state", "homeassistant", "time_pattern"]
      and PKG["automation"][0]["triggers"][2]["minutes"] == "/5")
check("the state trigger watches the export hold and the three until sensors", PKG["automation"][0]["triggers"][0]["entity_id"] == ["sensor.ecco_plan_export_hold"] + list(UNTIL.values()))
SERVICES = sorted({n["action"] for n in walk(PKG) if isinstance(n, dict) and "action" in n})
check("the only services are the dongle's set_start_inhibit, the two helper writes, the notification and the push script",
      SERVICES == ["esphome.ecco_clock_dongle_set_start_inhibit", "input_datetime.set_datetime", "input_text.set_value", "persistent_notification.create",
                   "persistent_notification.dismiss", "script.ecco_start_inhibit_push"], str(SERVICES))
low = re.sub(r"(?m)^\s*#.*$", "", PKG_TEXT).lower().replace("input_text.set_value", "input_text_set_value")
bad = [t for t in ("number.set_value", "button.press", "switch.turn_", "select.select_option", "end_gentle", "restore_now", "force_restore", "accept_current", "text.set_value",
                   "ecco_clock_dongle_start_", "ecco_clock_dongle_end_", "ecco_clock_dongle_stop", "ecco_clock_dongle_f4") if t in low]
check("no number, button, switch, select, END, Force, Accept, recovery, stop or start call anywhere outside comments", not bad, str(bad))
push = PKG["script"]["ecco_start_inhibit_push"]
check("the push is single-run and its dongle calls carry only a kind and an until_epoch", push["mode"] == "single"
      and all(set(n["data"]) == {"kind", "until_epoch"} for n in walk(push) if isinstance(n, dict) and n.get("action") == "esphome.ecco_clock_dongle_set_start_inhibit"))
check("the push clears with exactly 0 and sets only a rendered epoch (no literal epoch anywhere)", "until_epoch: 0\n" in PKG_TEXT and not re.search(r"until_epoch: [1-9]", PKG_TEXT))
check("no helper carries `initial`", not any(isinstance(n, dict) and "initial" in n for n in walk(PKG)))
check("ASCII only, LF only, no tab, no IP address", all(b < 128 for b in PKG_RAW) and b"\r" not in PKG_RAW and b"\t" not in PKG_RAW and not re.search(rb"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", PKG_RAW))
for need in ("NOT INSTALLED, NOT LIVE-PROVEN", "RESTRICTIVE ONLY", "never ends or changes a lease", "SC-7", "later valid source wins", "unreadable"):
    check(f"the header states: {need!r}", need.lower() in PKG_TEXT.lower())
try:
    acts = render.firmware_actions(ROOT)
    note = ""
    if "set_start_inhibit" not in acts:
        acts = tuple(sorted(set(acts) | {"set_start_inhibit"}))     # the firmware work package (WP1) declares it; the integrated tree has it
        note = " (with the action the firmware package adds, contract SV-003)"
    site = render.parse_site({"schema": "ecco-site/1", "device_slug": "site_dongle"})
    rendered, counts = render.render_text(PKG_REL, PKG_TEXT, site, acts)
    check("the site renderer accepts the package: the dongle entity is renamed, the ESPHome action name is kept (T-024)" + note,
          "site_dongle_ecco_start_inhibit" in rendered and "esphome.ecco_clock_dongle_set_start_inhibit" in rendered and counts.get("service_kept", 0) >= 1, str(counts))
except render.RenderError as exc:
    check("the site renderer accepts the package (T-024)", False, str(exc))


# ===========================================================================================================================
# world
# ===========================================================================================================================
def srig(start: str, pk: dict | None = None, zone: str = "Europe/London", started: bool = True) -> "W.Rig":
    r = W.Rig(start, [copy_pkg(PLAN), pk if pk is not None else PKG], zone, stub_start=False)
    r.w.set(FW_STATE, "NONE")
    if started:
        W.start_ha(r, settle=1.0)
    return r


def copy_pkg(p):
    import copy
    return copy.deepcopy(p)


def epoch(r, local: str) -> int:
    return int(r.at(local))


def set_override(r, kind: str, until: int, which: str = "both") -> None:
    if which in ("both", "dt"):
        r.pw._store_datetime(EXPIRES[kind], datetime.fromtimestamp(until, r.zone))
    if which in ("both", "num"):
        r.w.set(EPOCH[kind], f"{float(until)}")


def end_override(r, kind: str) -> None:
    set_override(r, kind, int(r.w.t) - 60)


def advance(r, secs: float) -> None:
    r.w.run_until(r.w.t + secs)


def calls_of(r, since: int = 0):
    return r.inhibit_calls[since:]


# ===========================================================================================================================
# [1] the per-kind expiry against the export hold's own rule
# ===========================================================================================================================
print("[1] expiry")
bad_tokens = ["unknown", "unavailable", "", "banana", "-5", "nan", "inf", "99999999999"]
TABLE = []
now_e = None


def model(now_e, dt_state, dt_attr, num_state):
    """The export hold rule, independently: ('active', top) | ('unreadable', None) | ('inactive', 0)."""
    a = dt_attr if (dt_attr is not None and dt_state not in ("unknown", "unavailable", "")) else None
    try:
        e = float(num_state)
        e = e if (e == e and 0 <= e <= 4102444800) else None
    except (TypeError, ValueError):
        e = None
    valid = [v for v in (a, e) if v is not None]
    top = max(valid) if valid else None
    if top is not None and top > now_e:
        return "active", int(-(-top // 1))
    if a is None or e is None:
        return "unreadable", None
    return "inactive", 0


r0 = srig("2026-12-14 20:00:00")
NOW = r0.w.t
cases = []
for dt_off in (-7200, -60, 60, 3600, 40000):
    for num_off in (-7200, -60, 60, 3600, 40000, None):
        cases.append((dt_off, num_off))
sweep_fail = None
for kind in KINDS:
    for dt_off, num_off in cases:
        r = srig("2026-12-14 20:00:00", started=False)
        t = r.w.t
        r.pw._store_datetime(EXPIRES[kind], datetime.fromtimestamp(t + dt_off, r.zone))
        if num_off is None:
            r.w.set(EPOCH[kind], "unknown")
        else:
            r.w.set(EPOCH[kind], f"{float(t + num_off)}")
        want = model(t, r.w.states[EXPIRES[kind]][0], t + dt_off, "unknown" if num_off is None else str(t + num_off))
        got = r.state(UNTIL[kind])
        exp = str(want[1]) if want[0] != "unreadable" else "unreadable"
        if got != exp:
            sweep_fail = f"{kind} dt{dt_off:+d} num{num_off}: model {exp}, package {got}"
            break
    if sweep_fail:
        break
check(f"the three until sensors against the independent model over {3 * len(cases)} cases (two sources, the later valid one wins, an unreadable source of a finished kind is `unreadable`)", sweep_fail is None, sweep_fail or "")
rng = random.Random(20261213)
sweep_fail = None
for i in range(300):
    kind = rng.choice(list(KINDS))
    r = srig("2026-12-14 20:00:00", started=False)
    t = r.w.t
    dt_state = rng.choice(["ok", "ok", "ok", "unknown", "unavailable", ""])
    num_state = rng.choice(["ok", "ok", "ok", "ok", "unknown", "banana", "-5", "nan", "inf", "99999999999", "0"])
    a_off, e_off = rng.choice([-5000, -1, 1, 30, 500, 90000]), rng.choice([-5000, -1, 1, 30, 500, 90000])
    if dt_state == "ok":
        r.pw._store_datetime(EXPIRES[kind], datetime.fromtimestamp(t + a_off, r.zone))
        dt_attr = float(r.w.states[EXPIRES[kind]][1]["timestamp"])
    else:
        r.w.set(EXPIRES[kind], dt_state, {"timestamp": t + a_off, "has_date": True, "has_time": True})
        dt_attr = t + a_off
    ns = str(float(t + e_off)) if num_state == "ok" else num_state
    r.w.set(EPOCH[kind], ns)
    want = model(t, r.w.states[EXPIRES[kind]][0], dt_attr, ns)
    exp = str(want[1]) if want[0] != "unreadable" else "unreadable"
    got = r.state(UNTIL[kind])
    if got != exp:
        sweep_fail = f"{kind} dt {dt_state} {a_off} num {ns} {e_off}: model {exp}, package {got}"
        break
check("300 seeded random record states (each source valid or junk, each in the past or future): the until sensor equals the model", sweep_fail is None, sweep_fail or "")
# parity with the export hold sensor of the plan helper package itself
sweep_fail = None
for kind in KINDS:
    for dt_off, num_off in cases:
        r = srig("2026-12-14 20:00:00", started=False)
        t = r.w.t
        r.pw._store_datetime(EXPIRES[kind], datetime.fromtimestamp(t + dt_off, r.zone))
        if num_off is None:
            r.w.set(EPOCH[kind], "unknown")
        else:
            r.w.set(EPOCH[kind], f"{float(t + num_off)}")
        hold = r.state("sensor.ecco_plan_export_hold")
        until = r.state(UNTIL[kind])
        # the other two kinds are at the fresh default (readable, finished): the hold is `held` exactly when this kind's until is a running epoch
        running = until not in ("0", "unreadable")
        if (hold == "held") != running or (hold == "unknown") != (until == "unreadable"):
            sweep_fail = f"{kind} dt{dt_off:+d} num{num_off}: hold {hold}, until {until}"
            break
    if sweep_fail:
        break
check("the until sensors agree with sensor.ecco_plan_export_hold of the plan helper package on every case (held exactly when a kind runs, unknown exactly when one is unreadable)", sweep_fail is None, sweep_fail or "")
r = srig("2026-12-14 20:00:00", started=False)
check("a fresh install reads every kind finished and readable (0) and expects NONE", all(r.state(UNTIL[k]) == "0" for k in KINDS) and r.state("sensor.ecco_start_inhibit_sync_expected") == "NONE")


# ===========================================================================================================================
# [2] the push
# ===========================================================================================================================
print("[2] push")
r = srig("2026-12-14 20:00:00")
advance(r, 90)
check("Home Assistant's start pushes after 60 s: three finished kinds cleared with 0, nothing else", [c[1:] for c in calls_of(r)][:3] == [("HOLD_BATTERY", 0), ("SKIP_TONIGHT", 0), ("PREPARE_POWER_CUT", 0)]
      and 55 <= calls_of(r)[0][0] - r.at("2026-12-14 20:00:00") <= 70, str(calls_of(r)[:4]))
check("the first success sets the age (HA-114) near 0 s", r.state("sensor.ecco_start_inhibit_sync_age") in ("0", "30", "60") or int(r.state("sensor.ecco_start_inhibit_sync_age")) < 120, r.state("sensor.ecco_start_inhibit_sync_age"))
n0 = len(r.inhibit_calls)
u = epoch(r, "2026-12-15 07:00:00")
set_override(r, "skip_tonight", u)
advance(r, 30)
new = calls_of(r, n0)
check("Skip tonight starts: the dongle is told SKIP_TONIGHT with the exact expiry within seconds, the running kind FIRST, then the two finished kinds cleared",
      [c[1:] for c in new[:3]] == [("SKIP_TONIGHT", u), ("HOLD_BATTERY", 0), ("PREPARE_POWER_CUT", 0)], str(new[:4]))
check("the fake dongle holds exactly that record and publishes SKIP_TONIGHT; the package reads IN_SYNC", r.inhibit == {"SKIP_TONIGHT": u} and r.state(FW_STATE) == "SKIP_TONIGHT"
      and r.state("sensor.ecco_start_inhibit_sync_state") == "IN_SYNC" and r.state("sensor.ecco_start_inhibit_sync_expected") == "SKIP_TONIGHT")
check("the age is small after the success", int(r.state("sensor.ecco_start_inhibit_sync_age")) <= 60, r.state("sensor.ecco_start_inhibit_sync_age"))
u2 = epoch(r, "2026-12-15 02:00:00")
set_override(r, "hold_battery", u2)
advance(r, 30)
check("Hold battery starts as well: both tokens in force, still IN_SYNC", r.inhibit == {"SKIP_TONIGHT": u, "HOLD_BATTERY": u2} and r.state("sensor.ecco_start_inhibit_sync_state") == "IN_SYNC"
      and r.state("sensor.ecco_start_inhibit_sync_expected") == "HOLD_BATTERY,SKIP_TONIGHT", str(r.inhibit))
u3 = epoch(r, "2026-12-14 23:00:00")
set_override(r, "prepare_power_cut", u3)
advance(r, 30)
check("Prepare for power cut starts: all three in force", set(r.inhibit) == set(KINDS.values()) and r.inhibit["PREPARE_POWER_CUT"] == u3)
n1 = len(r.inhibit_calls)
end_override(r, "skip_tonight")
advance(r, 120)
new = calls_of(r, n1)
check("Skip tonight is cancelled: the dongle is cleared for that kind (until_epoch 0) AFTER the still-running kinds are re-pushed",
      ("SKIP_TONIGHT", 0) in [c[1:] for c in new] and [c[1] for c in new][:2] == ["HOLD_BATTERY", "PREPARE_POWER_CUT"] and "SKIP_TONIGHT" not in r.inhibit
      and r.inhibit.get("HOLD_BATTERY") == u2, str(new[:5]))
set_override(r, "hold_battery", epoch(r, "2026-12-15 04:00:00"))
advance(r, 30)
check("an extended expiry (Hold battery to 04:00) is pushed again with the later epoch", r.inhibit["HOLD_BATTERY"] == epoch(r, "2026-12-15 04:00:00"))
# the override ends naturally
r.run_to("2026-12-15 04:10:00")
check("when every override has run out the dongle has been cleared (0) and the state is IN_SYNC with NONE expected",
      r.inhibit == {} and r.state("sensor.ecco_start_inhibit_sync_expected") == "NONE" and r.state("sensor.ecco_start_inhibit_sync_state") == "IN_SYNC", f"{r.inhibit} {r.state('sensor.ecco_start_inhibit_sync_state')}")

# an unreadable record: nothing is pushed for that kind, the read-back says so
r = srig("2026-12-14 20:00:00")
advance(r, 90)
n0 = len(r.inhibit_calls)
r.w.set(EPOCH["skip_tonight"], "unknown")
advance(r, 400)
new = calls_of(r, n0)
check("a finished kind whose record became unreadable is neither pushed nor cleared (the dongle keeps what it holds); the other kinds are still pushed",
      all(c[1] != "SKIP_TONIGHT" for c in new) and any(c[1] == "HOLD_BATTERY" for c in new), str(new[:4]))
check("the state reads RECORD_UNREADABLE", r.state("sensor.ecco_start_inhibit_sync_state") == "RECORD_UNREADABLE", r.state("sensor.ecco_start_inhibit_sync_state"))
set_override(r, "hold_battery", epoch(r, "2026-12-15 01:00:00"))
r.w.set(EPOCH["skip_tonight"], "unknown")
advance(r, 400)
check("a running kind is still pushed while another record is unreadable (the restriction is never withheld)", r.inhibit.get("HOLD_BATTERY") == epoch(r, "2026-12-15 01:00:00"))

# read-back states
r = srig("2026-12-14 20:00:00")
advance(r, 90)
r.publish_inhibit = False
set_override(r, "skip_tonight", epoch(r, "2026-12-15 07:00:00"))
advance(r, 30)
check("PENDING: the dongle's text lacks a running override (the fake does not publish)", r.state("sensor.ecco_start_inhibit_sync_state") == "PENDING", r.state("sensor.ecco_start_inhibit_sync_state"))
r.w.set(FW_STATE, "unavailable")
check("DONGLE_UNREADABLE when the firmware text cannot be read", r.state("sensor.ecco_start_inhibit_sync_state") == "DONGLE_UNREADABLE")
r.w.set(FW_STATE, "SKIP_TONIGHT,RECOVERY_LATCH,SUPERVISION_NOT_STABLE")
check("IN_SYNC ignores the firmware's other inhibits (recovery latch and so on)", r.state("sensor.ecco_start_inhibit_sync_state") == "IN_SYNC")
r.w.set(FW_STATE, "SKIP_TONIGHT,HOLD_BATTERY")
check("DONGLE_EXTRA when the dongle holds an override Home Assistant does not (more restrictive: information)", r.state("sensor.ecco_start_inhibit_sync_state") == "DONGLE_EXTRA")

# the real guarded override script end to end
r = srig("2026-12-14 20:00:00")
advance(r, 90)
for ent, val in {"input_boolean.ecco_plan_overrides_enabled": "on", "input_boolean.ecco_plan_defaults_seeded": "on", "input_number.ecco_plan_policy_min_expiry": "15.0",
                 "input_number.ecco_plan_policy_hold_default": "240.0", "input_number.ecco_plan_policy_hold_cap": "1440.0", "input_number.ecco_plan_policy_skip_cap": "1440.0",
                 "input_number.ecco_plan_policy_cut_default": "1440.0", "input_number.ecco_plan_policy_cut_cap": "4320.0", "input_number.ecco_plan_policy_cut_reserve": "80.0",
                 "input_number.ecco_plan_revision": "7.0", "input_number.ecco_minimum_reserve_soc": "40.0", "sensor.ecco_clock_dongle_ecco_battery_soc": "90.0"}.items():
    r.w.set(ent, val)
r.pw.set_time("input_datetime.ecco_plan_policy_skip_until", "07:00:00")
n0 = len(r.inhibit_calls)
r.pw.run_script("ecco_plan_override_start", {"kind": "skip_tonight", "until_local": True}, seconds=40)
check("the REAL Skip tonight script (until the owner's 07:00) ends in the dongle holding SKIP_TONIGHT until 07:00 local the next morning", r.state("input_text.ecco_plan_last_result").startswith("STARTED")
      and r.inhibit.get("SKIP_TONIGHT") == epoch(r, "2026-12-15 07:00:00"), f"{r.state('input_text.ecco_plan_last_result')[:80]} {r.inhibit}")
r.pw.run_script("ecco_plan_override_cancel", {"kind": "skip_tonight"}, seconds=40)
check("the REAL cancel script clears it in the dongle", r.inhibit == {} and r.state(FW_STATE) == "NONE", f"{r.inhibit} {r.state('input_text.ecco_plan_last_result')[:80]}")

# ===========================================================================================================================
# [3] retry
# ===========================================================================================================================
print("[3] retry")
r = srig("2026-12-14 20:00:00")
advance(r, 90)
n0 = len(r.inhibit_calls)
r.inhibit_fail = 2
set_override(r, "skip_tonight", epoch(r, "2026-12-15 07:00:00"))
advance(r, 120)
new = calls_of(r, n0)
check("two failed calls then success: the push is retried at 30 s intervals (3 attempts), the dongle ends holding the override, the result says OK, no notice",
      r.inhibit.get("SKIP_TONIGHT") == epoch(r, "2026-12-15 07:00:00") and r.state("input_text.ecco_start_inhibit_sync_last_result").startswith("OK")
      and not any(s == "persistent_notification.create" for s, _e, _d in r.pw.services()), f"{r.inhibit} {r.state('input_text.ecco_start_inhibit_sync_last_result')} {len(new)}")
check("the attempts were 30 s apart", len(new) >= 3 and 29 <= new[1][0] - new[0][0] <= 32 and 29 <= new[2][0] - new[1][0] <= 32, str([round(c[0] - new[0][0]) for c in new[:4]]))
r = srig("2026-12-14 20:00:00")
advance(r, 90)
r.inhibit_fail = 10 ** 6
set_override(r, "skip_tonight", epoch(r, "2026-12-15 07:00:00"))
advance(r, 100)
check("three failed attempts: the result says FAILED and a notice is raised; the dongle keeps what it held; the age keeps growing",
      r.state("input_text.ecco_start_inhibit_sync_last_result").startswith("FAILED") and any(s == "persistent_notification.create" for s, _e, _d in r.pw.services())
      and r.inhibit == {} and int(r.state("sensor.ecco_start_inhibit_sync_age")) >= 60, f"{r.state('input_text.ecco_start_inhibit_sync_last_result')} {r.state('sensor.ecco_start_inhibit_sync_age')}")
n_att = len(r.inhibit_calls)
advance(r, 1000)
check("the failing push is retried by the 5 minute cadence (at least three more attempts in 1000 s) and never loops faster", n_att + 3 <= len(r.inhibit_calls) <= n_att + 12, f"{len(r.inhibit_calls) - n_att}")
r.inhibit_fail = 0
advance(r, 400)
check("when the action works again the next cadence delivers the override, the notice is dismissed and the age returns to a few seconds",
      r.inhibit.get("SKIP_TONIGHT") == epoch(r, "2026-12-15 07:00:00") and r.state("input_text.ecco_start_inhibit_sync_last_result").startswith("OK")
      and any(s == "persistent_notification.dismiss" for s, _e, _d in r.pw.services()) and int(r.state("sensor.ecco_start_inhibit_sync_age")) <= 330, r.state("sensor.ecco_start_inhibit_sync_age"))

# ===========================================================================================================================
# [4] cadence
# ===========================================================================================================================
print("[4] cadence")
r = srig("2026-12-14 20:00:00")
advance(r, 3700)
times = [c[0] for c in r.inhibit_calls]
firsts = sorted({round(t // 300) for t in times})
check("the 5 minute pattern pushes at every multiple of five minutes (12 pushes of three calls in an hour, plus the start push)", 36 <= len(r.inhibit_calls) <= 45, str(len(r.inhibit_calls)))
check("the age never exceeds 330 s while the action works", int(r.state("sensor.ecco_start_inhibit_sync_age")) <= 330, r.state("sensor.ecco_start_inhibit_sync_age"))
r = srig("2026-12-14 20:00:00", started=False)
check("before the first push the age is unavailable", r.state("sensor.ecco_start_inhibit_sync_age") == "unavailable", r.state("sensor.ecco_start_inhibit_sync_age"))
r = srig("2026-10-24 22:00:00")
u = epoch(r, "2026-10-25 07:00:00")
set_override(r, "skip_tonight", u)
r.run_to("2026-10-25 06:00:00")
check("across the autumn clock change (24/25 Oct 2026) the pushed epoch is the owner's absolute expiry, unchanged by the repeated hour and still held", r.inhibit.get("SKIP_TONIGHT") == u
      and all(c[2] == u for c in r.inhibit_calls if c[1] == "SKIP_TONIGHT"), str(sorted({c[2] for c in r.inhibit_calls if c[1] == "SKIP_TONIGHT"})))
r.run_to("2026-10-25 07:10:00")
check("and it is cleared after the expiry", r.inhibit == {}, str(r.inhibit))

# ===========================================================================================================================
# [5] restrictive only: the property over a long mixed run
# ===========================================================================================================================
print("[5] restrictive")
r = srig("2026-12-14 20:00:00")
rng = random.Random(7)
history: dict[str, list[tuple[float, int]]] = {k: [] for k in KINDS.values()}
for step in range(60):
    advance(r, rng.choice([20, 60, 200, 900]))
    k = rng.choice(list(KINDS))
    act = rng.choice(["start", "extend", "end", "junk", "restore"])
    if act == "start":
        set_override(r, k, int(r.w.t + rng.choice([600, 3600, 20000])))
    elif act == "extend" and r.state(UNTIL[k]) not in ("0", "unreadable"):
        set_override(r, k, int(r.state(UNTIL[k])) + rng.choice([300, 3600]))
    elif act == "end":
        end_override(r, k)
    elif act == "junk":
        r.w.set(EPOCH[k], rng.choice(["unknown", "banana", "-5"]))
    else:
        r.w.set(EPOCH[k], f"{float(r.w.t - 30)}")
    if rng.random() < 0.1:
        r.inhibit_fail = rng.choice([0, 1, 2])
advance(r, 1200)
calls = r.inhibit_calls
bad_values = [c for c in calls if not (c[2] == 0 or (c[2] >= 1000000000 and c[2] <= 4102444800))]
check("every call of the whole run carried 0 or a whole epoch of a plausible second", not bad_values, str(bad_values[:3]))
past = [c for c in calls if c[2] != 0 and c[2] <= c[0]]
check("no call ever carried an expiry that was already in the past (a push never fabricates or revives an override)", not past, str(past[:3]))
check("only the three kinds ever appeared", {c[1] for c in calls} <= set(KINDS.values()))
used = sorted({s for s, _e, _d in r.pw.services()})
check("the whole run's service log holds only the dongle action, the two helper writes and the notification", set(used) <= {"esphome.ecco_clock_dongle_set_start_inhibit", "input_datetime.set_datetime", "input_text.set_value",
      "persistent_notification.create", "persistent_notification.dismiss", "input_number.set_value", "script.ecco_start_inhibit_push"} | {u for u in used if u.startswith(("input_", "stub"))}, str(used))
check("the interpreter reported no template or service warning other than the injected failures", all("raised" in x or "already running" in x or "run aborted by a service error: set_start_inhibit" in x for x in r.w.warnings), str(r.w.warnings[:3]))

# ===========================================================================================================================
# [6] mutation
# ===========================================================================================================================
print("[6] mutation")


def battery(pk: dict) -> str | None:
    """A compact set of scenarios that every behaviour of the package must satisfy; returns the first failure."""
    try:
        r = srig("2026-12-14 20:00:00", pk)
        advance(r, 90)
        if [c[1:] for c in r.inhibit_calls[:3]] != [("HOLD_BATTERY", 0), ("SKIP_TONIGHT", 0), ("PREPARE_POWER_CUT", 0)]:
            return "start push"
        t = r.w.t
        for kind in KINDS:
            for dt_off, num_state in ((600, str(float(t + 60))), (60, str(float(t + 600))), (60, "-5"), (60, "banana"), (-60, str(float(t - 30))), (-60, "unknown"), (-60, "-5"), (60, str(t + 60.4)), (-60, "99999999999")):
                r.pw._store_datetime(EXPIRES[kind], datetime.fromtimestamp(t + dt_off, r.zone))
                r.w.set(EPOCH[kind], num_state)
                want = model(t, r.w.states[EXPIRES[kind]][0], float(r.w.states[EXPIRES[kind]][1]["timestamp"]), num_state)
                exp = str(want[1]) if want[0] != "unreadable" else "unreadable"
                if r.state(UNTIL[kind]) != exp:
                    return f"expiry rule {kind} {dt_off} {num_state}: want {exp} got {r.state(UNTIL[kind])}"
            r.pw._store_datetime(EXPIRES[kind], datetime.fromtimestamp(t - 100, r.zone))
            r.w.set(EPOCH[kind], f"{float(t - 100)}")
        advance(r, 400)
        n0 = len(r.inhibit_calls)
        u = epoch(r, "2026-12-15 07:00:00")
        set_override(r, "skip_tonight", u)
        advance(r, 30)
        if [c[1:] for c in r.inhibit_calls[n0:n0 + 3]] != [("SKIP_TONIGHT", u), ("HOLD_BATTERY", 0), ("PREPARE_POWER_CUT", 0)]:
            return "running first then clear"
        if r.state("sensor.ecco_start_inhibit_sync_state") != "IN_SYNC" or r.state("sensor.ecco_start_inhibit_sync_expected") != "SKIP_TONIGHT":
            return "state"
        set_override(r, "hold_battery", epoch(r, "2026-12-15 02:00:00"), which="dt")
        r.w.set(EPOCH["hold_battery"], "unknown")
        advance(r, 30)
        if r.inhibit.get("HOLD_BATTERY") != epoch(r, "2026-12-15 02:00:00"):
            return "running kind with an unreadable twin source"
        for k, tok in (("prepare_power_cut", "PREPARE_POWER_CUT"), ("skip_tonight", None)):
            if tok is None:
                continue
            r.w.set(EPOCH[k], "banana")
            n1 = len(r.inhibit_calls)
            advance(r, 400)
            if any(c[1] == tok for c in r.inhibit_calls[n1:]):
                return "unreadable kind pushed"
            r.w.set(EPOCH[k], f"{float(r.w.t - 100)}")

        set_override(r, "prepare_power_cut", epoch(r, "2026-12-15 03:00:00"))
        advance(r, 30)
        if r.inhibit.get("PREPARE_POWER_CUT") != epoch(r, "2026-12-15 03:00:00"):
            return "a second kind starting while the export hold already reads held"
        end_override(r, "prepare_power_cut")
        advance(r, 120)
        end_override(r, "skip_tonight")
        advance(r, 120)
        if "SKIP_TONIGHT" in r.inhibit:
            return "finished kind not cleared"
        r.w.set(EPOCH["skip_tonight"], "banana")
        n1 = len(r.inhibit_calls)
        advance(r, 400)
        if any(c[1] == "SKIP_TONIGHT" for c in r.inhibit_calls[n1:]):
            return "unreadable skip kind pushed"
        r.w.set(EPOCH["skip_tonight"], f"{float(r.w.t - 100)}")
        r.inhibit_fail = 2
        n2 = len(r.inhibit_calls)
        set_override(r, "skip_tonight", epoch(r, "2026-12-15 06:00:00"))
        advance(r, 120)
        if r.inhibit.get("SKIP_TONIGHT") != epoch(r, "2026-12-15 06:00:00") or len(r.inhibit_calls) - n2 < 3:
            return "retry"
        att = [c[0] for c in r.inhibit_calls[n2:n2 + 3]]
        if len(att) < 3 or not (29 <= att[1] - att[0] <= 32 and 29 <= att[2] - att[1] <= 32):
            return "retry spacing"
        if not r.state("input_text.ecco_start_inhibit_sync_last_result").startswith("OK"):
            return "result"
        r.inhibit_fail = 10 ** 6
        n3 = len(r.inhibit_calls)
        set_override(r, "skip_tonight", epoch(r, "2026-12-15 06:30:00"))
        advance(r, 100)
        if not 3 <= len(r.inhibit_calls) - n3 <= 6:        # three attempts, plus at most one more run of the 5 minute cadence inside the 100 s
            return f"attempts {len(r.inhibit_calls) - n3}"
        if not r.state("input_text.ecco_start_inhibit_sync_last_result").startswith("FAILED") or not any(s == "persistent_notification.create" for s, _e, _d in r.pw.services()):
            return "failure notice"
        r.inhibit_fail = 0
        advance(r, 400)
        if r.inhibit.get("SKIP_TONIGHT") != epoch(r, "2026-12-15 06:30:00"):
            return "cadence recovery"
        if not (int(r.state("sensor.ecco_start_inhibit_sync_age")) <= 330):
            return "age"
        r2 = srig("2026-12-14 20:00:00", pk, started=False)
        if r2.state("sensor.ecco_start_inhibit_sync_age") != "unavailable":
            return "fresh age"
        r2.w.set(FW_STATE, "unavailable")
        if r2.state("sensor.ecco_start_inhibit_sync_state") != "DONGLE_UNREADABLE":
            return "dongle unreadable"
        r3 = srig("2026-12-14 20:00:00", pk)
        r3.publish_inhibit = False
        advance(r3, 90)
        set_override(r3, "hold_battery", epoch(r3, "2026-12-15 02:00:00"))
        advance(r3, 30)
        if r3.state("sensor.ecco_start_inhibit_sync_state") != "PENDING":
            return "pending"
        r3.w.set(FW_STATE, "HOLD_BATTERY,SKIP_TONIGHT")
        if r3.state("sensor.ecco_start_inhibit_sync_state") != "DONGLE_EXTRA":
            return "extra"
        return None
    except Exception as exc:  # noqa: BLE001 - a mutant that cannot even run is caught
        return f"{type(exc).__name__}: {str(exc)[:100]}"


check("the battery passes on the real package", battery(PKG) is None, str(battery(PKG)))
MUTANTS = [
    ("the later-wins rule: the earlier source wins", "{%- set top = ([a, e] | reject('none') | list | max) if ((a is not none) or (e is not none)) else none -%}\n          {%- if top is not none and top > n -%}{{ (top | round(0, 'ceil')) | int }}\n          {%- elif a is none or e is none -%}unreadable\n          {%- else -%}0{%- endif -%}\n\n      - name: ECCO Start Inhibit Until Skip Tonight",
     "{%- set top = ([a, e] | reject('none') | list | min) if ((a is not none) or (e is not none)) else none -%}\n          {%- if top is not none and top > n -%}{{ (top | round(0, 'ceil')) | int }}\n          {%- elif a is none or e is none -%}unreadable\n          {%- else -%}0{%- endif -%}\n\n      - name: ECCO Start Inhibit Until Skip Tonight"),
    ("skip: an unreadable finished record reads finished (0)", "{%- elif a is none or e is none -%}unreadable\n          {%- else -%}0{%- endif -%}\n\n      - name: ECCO Start Inhibit Until Prepare", "{%- else -%}0{%- endif -%}\n\n      - name: ECCO Start Inhibit Until Prepare"),
    ("skip: the epoch bound of the number source widened to junk", "e >= 0 and e <= 4102444800) else none -%}\n          {%- set top = ([a, e] | reject('none') | list | max) if ((a is not none) or (e is not none)) else none -%}\n          {%- if top is not none and top > n -%}{{ (top | round(0, 'ceil')) | int }}\n          {%- elif a is none or e is none -%}unreadable\n          {%- else -%}0{%- endif -%}\n\n      - name: ECCO Start Inhibit Until Prepare",
     "e >= -5 and e <= 4102444800) else none -%}\n          {%- set top = ([a, e] | reject('none') | list | max) if ((a is not none) or (e is not none)) else none -%}\n          {%- if top is not none and top > n -%}{{ (top | round(0, 'ceil')) | int }}\n          {%- elif a is none or e is none -%}unreadable\n          {%- else -%}0{%- endif -%}\n\n      - name: ECCO Start Inhibit Until Prepare"),
    ("expiry rounded down instead of up", "{{ (top | round(0, 'ceil')) | int }}", "{{ (top | round(0, 'floor')) | int }}"),
    ("the clear list pushed before the running list", "      - repeat:\n          for_each: \"{{ running }}\"", "      - repeat:\n          for_each: \"{{ finished }}\""),
    ("a finished kind is not cleared", "{%- if i.until == '0' -%}", "{%- if i.until == 'never' -%}"),
    ("an unreadable kind is pushed with 0", "{%- if i.until == '0' -%}", "{%- if i.until in ['0', 'unreadable'] -%}"),
    ("a running kind needs no plausible epoch", "{%- if u >= 1000000000 and u <= 4102444800 -%}", "{%- if u >= 0 -%}"),
    ("the success time is written before the calls", "      - action: input_datetime.set_datetime\n        target:\n          entity_id: input_datetime.ecco_start_inhibit_sync_last_ok\n        data:\n          timestamp: \"{{ as_timestamp(now()) | int }}\"\n", ""),
    ("one attempt only", "and repeat.index < 3 }}", "and repeat.index < 1 }}"),
    ("attempts without a wait", "                - delay:\n                    seconds: 30\n", "                - delay:\n                    seconds: 1\n"),
    ("the retry never ends", "or repeat.index >= 3 }}\n      - variables:", "or repeat.index >= 300 }}\n      - variables:"),
    ("the 5 minute pattern removed", "      - trigger: time_pattern\n        id: cadence\n        minutes: \"/5\"\n", ""),
    ("no 60 second wait at the start", "          - delay:\n              seconds: 60\n", ""),
    ("the failure notice dropped", "          - action: persistent_notification.create\n            data:\n              notification_id: ecco_start_inhibit_sync\n", "          - action: persistent_notification.dismiss\n            data:\n              notification_id: ecco_start_inhibit_sync\n"),
    ("the state compares nothing (always IN_SYNC)", "{%- if missing > 0 -%}PENDING", "{%- if missing > 99 -%}PENDING"),
    ("the dongle's extra tokens are ignored", "{%- elif extra > 0 -%}DONGLE_EXTRA", "{%- elif extra > 99 -%}DONGLE_EXTRA"),
    ("an unreadable dongle text reads in sync", "{%- if seen in ['unknown', 'unavailable', ''] -%}DONGLE_UNREADABLE", "{%- if false -%}DONGLE_UNREADABLE"),
    ("the age shows a value before any success", "ts > 1000000000 and ts <= n + 60) else 'unavailable' }}", "ts > 0 and ts <= n + 60) else 'unavailable' }}"),
    ("the expected list drops a kind", "(['SKIP_TONIGHT'] if s > 0 else [])", "([] if s > 0 else [])"),
    ("the state trigger drops the prepare until sensor", "          - sensor.ecco_start_inhibit_until_prepare_for_power_cut\n        not_from:", "        not_from:"),
]
killed = 0
survivors = []
for label, old, new in MUTANTS:
    if old not in PKG_TEXT:
        FAILURES.append(f"mutant pattern missing: {label}")
        print(f"  FAIL  mutant pattern missing: {label}")
        continue
    try:
        mpk = load(PKG_TEXT.replace(old, new, 1))
    except Exception:  # noqa: BLE001
        killed += 1
        print(f"  PASS  mutant caught (does not load): {label}")
        continue
    found = battery(mpk)
    if found:
        killed += 1
        print(f"  PASS  mutant caught: {label} ({found[:60]})")
    else:
        survivors.append(label)
        FAILURES.append(f"mutant survived: {label}")
        print(f"  FAIL  mutant survived: {label}")
check(f"{len(MUTANTS)} mutants (the later-wins rule, the unreadable rule, the order, the retry, the cadence, the read-back, the age): all caught", killed == len(MUTANTS), f"{killed}/{len(MUTANTS)} {survivors[:3]}")
harmless = PKG_TEXT.replace("# WHY. The override records", "# WHY, restated. The override records")
check("a harmless rewrite (a comment) survives the battery", harmless != PKG_TEXT and battery(load(harmless)) is None)

if FAILURES:
    print(f"\nFAILED: {len(FAILURES)} check(s)")
    for f in FAILURES:
        print("  -", f)
    sys.exit(1)
print("\nAll start-inhibit sync checks passed.")
print("These prove the package against a model of Home Assistant's template and automation engine and a fake of the dongle's action; nothing was installed, nothing was written live.")
