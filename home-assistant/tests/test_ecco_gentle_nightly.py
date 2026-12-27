"""Offline suite for the Gentle nightly scheduler package (home-assistant/packages/ecco_gentle_nightly.yaml): contract ids HA-100 to HA-109 and HA-112, test T-018.

The package derives the configured Gentle target and window from the live TOU table, the effective target (never above the configured target, clamped to the
owner's bounds and the plan's effective reserve, an invalid recommendation falls back), the TOU defaults entity (display only) and the nightly start request: ONE
request per window, through the one guarded start script, refused by the latch, the readiness, an override, an open lease, a missed run (R9) and a clock change.
It REQUESTS only: it never writes a register, never presses a dongle button, never calls END, Force, Accept or a recovery action. This suite runs the REAL package
YAML on the zone-aware plan simulator (_plan_sim.py over the FPS1 interpreter _ha_script_sim.py, shared rig _wp5_sim.py).

  [0] static      the shape of the package: helpers, no `initial`, entity ids of the contract, the only services, no write domain, ASCII, LF, the site render
  [1] window      the configured target and window from the TOU table: every slot field unreadable, ambiguity, next slot, wrap over midnight, a clock change
  [2] target      the effective target against an independent model, the whole grid of cases (never above the configured target, clamp, fallback)
  [3] defaults    registry/tou_defaults.yaml and sensor.ecco_tou_defaults agree, 100,5,5,5,5,5, display only, no minimum
  [4] nightly     the start request: one per night, every refusal one at a time, the R9 missed run, the retry classes, clock changes, the offset
  [5] no writes   the only calls the package made in the whole run
  [6] mutation    in-memory mutants of the package, each caught by the scenario battery

Test-only. No Home Assistant, no network, no hardware. I/O: reads repo files.
"""
from __future__ import annotations

import copy
import itertools
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools"))
import _wp5_sim as W  # noqa: E402
import ecco_site_render as render  # noqa: E402

PKG_REL = "home-assistant/packages/ecco_gentle_nightly.yaml"
PKG_PATH = ROOT / PKG_REL
PKG_TEXT = PKG_PATH.read_text(encoding="utf-8")
PKG_RAW = PKG_PATH.read_bytes()
DEF_REL = "registry/tou_defaults.yaml"
DEF_TEXT = (ROOT / DEF_REL).read_text(encoding="utf-8")
DEV = W.DEV
FAILURES: list[str] = []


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


def walk(node):
    yield node
    if isinstance(node, dict):
        for v in node.values():
            yield from walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from walk(v)


def sensors(pk: dict) -> dict:
    out = {}
    for blk in pk.get("template", []):
        for s in blk.get("sensor", []):
            out[s["unique_id"]] = s
    return out


# ===========================================================================================================================
# [0] static
# ===========================================================================================================================
print("[0] static")
check("top-level keys are exactly the helper domains, template and automation (no script, no switch, no number)",
      set(PKG) == {"input_select", "input_number", "input_text", "input_datetime", "template", "automation"}, str(sorted(PKG)))
SENS = sensors(PKG)
check("the contract's template sensors exist with unique_id equal to the object id (HA-100 to HA-102, HA-107 to HA-109)",
      all(i in SENS for i in ("ecco_gentle_configured_target_soc", "ecco_gentle_window_start", "ecco_gentle_window_end", "ecco_gentle_effective_target_soc",
                              "ecco_gentle_target_basis", "ecco_tou_defaults")))
check("HA-103 input_select has exactly CONFIGURED then ASSISTED_ACCEPT and no initial",
      PKG["input_select"]["ecco_gentle_target_source"]["options"] == ["CONFIGURED", "ASSISTED_ACCEPT"] and "initial" not in PKG["input_select"]["ecco_gentle_target_source"])
check("HA-104 and HA-105 are input_numbers 0..100 step 1, HA-106 is 0..60 step 5, none with `initial` (owner settings, restored)",
      all(PKG["input_number"][k]["min"] == 0 and PKG["input_number"][k]["max"] == 100 and PKG["input_number"][k]["step"] == 1 and "initial" not in PKG["input_number"][k]
          for k in ("ecco_gentle_accept_min_soc", "ecco_gentle_accept_max_soc"))
      and PKG["input_number"]["ecco_gentle_start_offset_min"]["max"] == 60 and PKG["input_number"]["ecco_gentle_start_offset_min"]["step"] == 5
      and "initial" not in PKG["input_number"]["ecco_gentle_start_offset_min"])
check("no helper of the package carries `initial` anywhere", not any(isinstance(n, dict) and "initial" in n for n in walk(PKG)))
AUTOS = {a["id"]: a for a in PKG["automation"]}
# changed deliberately (hafix round 3, H2-NS-01 of the isolated Home Assistant run): a THIRD automation tells a night that was missed because Home Assistant was not running at the due
# minute (it asks for nothing and calls only the services this package already calls; test_ecco_gentle_night_integrated.py section 6 proves it). Before: exactly two automations.
# changed deliberately (ramp25, gentle-ha): TWO more automations that only note and tell (test_ecco_gentle_unattended_night.py proves them): the facts of tonight's lease at its start, and the report of how it ended.
# changed deliberately (ramp25 round 3, DASH-R3): a SIXTH automation cleans a pending result text (ASKED) that nothing replaced; it writes one helper and asks for nothing.
check("six automations: the R9 capture of the Home Assistant start, the nightly start request (HA-112), the told missed night at a Home Assistant start (H2-NS-01), the note of the lease at its start, the report of its end (ramp25) and the cleanup of a stale pending text (ramp25 R3)",
      set(AUTOS) == {"ecco_nightly_ha_start_capture", "ecco_gentle_nightly_start", "ecco_nightly_missed_told", "ecco_gentle_night_note", "ecco_gentle_night_outcome", "ecco_nightly_pending_cleanup"})
cl_a = AUTOS["ecco_nightly_pending_cleanup"]
check("ramp25 R3: the pending-text cleanup has exactly two triggers (a Home Assistant start and a change of the result text), mode restart, writes only the result helper (one input_text.set_value), and calls no start script, alert or notice",
      [(tr.get("trigger"), tr.get("event"), tr.get("entity_id")) for tr in cl_a["triggers"]] == [("homeassistant", "start", None), ("state", None, "input_text.ecco_nightly_last_result")] and cl_a["mode"] == "restart"
      and sorted({n["action"] for n in walk(cl_a) if isinstance(n, dict) and "action" in n}) == ["input_text.set_value"]
      and [n["target"]["entity_id"] for n in walk(cl_a) if isinstance(n, dict) and n.get("action") == "input_text.set_value"] == ["input_text.ecco_nightly_last_result"]
      and "script.ecco_gentle_charge_start_guarded" not in str(cl_a) and "ecco_alert_raise" not in str(cl_a) and "persistent_notification" not in str(cl_a))
nstart = AUTOS["ecco_gentle_nightly_start"]["actions"]
sv = [(i, a) for i, a in enumerate(nstart) if isinstance(a, dict) and a.get("action") == "input_text.set_value"]
i_asked = [i for i, a in sv if a["target"]["entity_id"] == "input_text.ecco_nightly_last_result" and "'ASKED '" in a["data"]["value"]]
i_att = [i for i, a in sv if a["target"]["entity_id"] == "input_text.ecco_nightly_last_attempt"]
check("ramp25 R3 (DASH-R3): the nightly start writes the pending text ASKED into the result helper in the step RIGHT BEFORE the one that records the attempt (so a restart after the attempt never leaves the text of an earlier night)",
      len(i_asked) == 1 and len(i_att) == 1 and i_asked[0] + 1 == i_att[0], f"{i_asked} {i_att}")
check("ramp25: the note and the report call only the helper write, the persistent notice and the alert script, never the guarded start, and ask nothing of the dongle",
      all(sorted({n["action"] for n in walk(AUTOS[k]) if isinstance(n, dict) and "action" in n}) in (["input_text.set_value"], ["input_text.set_value", "persistent_notification.create", "script.ecco_alert_raise"])
          for k in ("ecco_gentle_night_note", "ecco_gentle_night_outcome")) and "script.ecco_gentle_charge_start_guarded" not in str(AUTOS["ecco_gentle_night_note"]) + str(AUTOS["ecco_gentle_night_outcome"]))
told_a = AUTOS["ecco_nightly_missed_told"]
check("H2-NS-01: the told-missed automation has only the Home Assistant start trigger, writes only the three helpers and notices the nightly start writes, and calls no start script",
      [tr.get("trigger") for tr in told_a["triggers"]] == ["homeassistant"] and told_a["triggers"][0].get("event") == "start"
      and sorted({n["action"] for n in walk(told_a) if isinstance(n, dict) and "action" in n}) == ["input_text.set_value", "persistent_notification.create", "script.ecco_alert_raise"]
      and "script.ecco_gentle_charge_start_guarded" not in str(told_a))
SERVICES = sorted({n["action"] for n in walk(PKG) if isinstance(n, dict) and "action" in n})
# changed deliberately (HA-19, review RC d61ffb4): the package also asks the alert script for ONE quiet INFO notice (key ALR_GENTLE_NIGHT) for every outcome that is not a normal start
ALLOWED = ["input_datetime.set_datetime", "input_text.set_value", "persistent_notification.create", "persistent_notification.dismiss", "script.ecco_alert_raise", "script.ecco_gentle_charge_start_guarded"]
check("the only services the package calls are the helper writes, the persistent notification, the INFO alert script and the ONE guarded start script", SERVICES == ALLOWED, str(SERVICES))
WRITE_TOKENS = ["number.set_value", "button.press", "switch.turn_", "select.select_option", "esphome.", "climate.", "modbus", "mqtt.", "ecco_clock_dongle_set_",
                "end_gentle", "restore_now", "force_restore", "accept_current", "f4_", "stop_grid"]
low = re.sub(r"(?m)^\s*#.*$", "", PKG_TEXT).lower()
low = re.sub(r"\{#.*?#\}", "", low, flags=re.S)
low = low.replace("input_text.set_value", "input_text_set_value")
hits = [t for t in WRITE_TOKENS if t in low] + (["text.set_value"] if "text.set_value" in low else [])
check("no write domain, no dongle action, no END, Force, Accept, recovery or F4 reference outside comments", not hits, str(hits))
check("the nightly start passes the source NIGHTLY_SCHEDULE to the guarded script (contract section 10.1 source_feature)", PKG_TEXT.count("source: NIGHTLY_SCHEDULE") == 2)
check("ASCII only, LF only, no tab, no IP address, no token", all(b < 128 for b in PKG_RAW) and b"\r" not in PKG_RAW and b"\t" not in PKG_RAW
      and not re.search(rb"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", PKG_RAW))
for need in ("NOT INSTALLED, NOT LIVE-PROVEN", "REQUESTS", "NEVER above the configured target", "DEFAULT and never an enforced minimum", "NEVER written to the inverter",
             "MISSED (R9)", "ONE PER NIGHT", "CLOCK CHANGE", "FULL", "SC-10"):
    check(f"the header states: {need!r}", need in PKG_TEXT)
ENTS = sorted(set(re.findall(r"\b(?:sensor|binary_sensor|button|number|switch|select|text)\.ecco_clock_dongle_[a-z0-9_]+", PKG_TEXT)))
FWTEXT = (ROOT / "firmware" / "ecco_clock_dongle_stage3_4_free_power.yaml").read_text(encoding="utf-8")
# CHANGED DELIBERATELY (VD-07, ha5 round 5, review of 15 Dec 2026): the told-missed-night automation also reads the dongle's read-only planned-stop-owed flag (a night that ran and ended by its target
# or its window leaves it set, as a dead-man end sets the recovery latch, and "was NOT started late" would be false for it). Before: "nothing new". The flag is read once, in that automation only, and nothing is written.
check("every dongle entity the package reads is a TOU table field, a Gentle lease state of the existing Gentle package, or (VD-07) the read-only planned-stop-owed flag (nothing written)",
      all(re.fullmatch(r"sensor\.ecco_clock_dongle_ecco_timezone([1-6]_(time|charge|soc))?|binary_sensor\.ecco_clock_dongle_(gentle_charge_(active|snapshot_valid|operation_in_progress|operator_needed)|free_power_active|dump_to_grid_active|ecco_planned_stop_owed)"
                       r"|sensor\.ecco_clock_dongle_(ecco_battery_soc|gentle_charge_status|ecco_recovery_mode)", e)
          for e in ENTS), str(ENTS))
# ramp25 (gentle-ha): three more dongle entities are READ, never written: the battery percent and the Gentle status (the note and the report of the night) and the restore mode (the sentence of tonight's readiness)
check("ramp25: the restore mode is read only by the tonight sentence (no automation reads it), the battery percent only by the note and the report, the Gentle status only by the report and the words of an unconfirmed START",
      PKG_TEXT.count("sensor.ecco_clock_dongle_ecco_recovery_mode") == 2 and not any("sensor.ecco_clock_dongle_ecco_recovery_mode" in str(a) for a in AUTOS.values())
      and all("sensor.ecco_clock_dongle_ecco_battery_soc" not in str(AUTOS[k]) for k in ("ecco_nightly_ha_start_capture", "ecco_nightly_missed_told", "ecco_gentle_nightly_start"))
      and all("sensor.ecco_clock_dongle_gentle_charge_status" not in str(AUTOS[k]) for k in ("ecco_nightly_ha_start_capture", "ecco_nightly_missed_told", "ecco_gentle_night_note"))
      and PKG_TEXT.count("sensor.ecco_clock_dongle_gentle_charge_status") == 2)
check("VD-07: the planned-stop-owed flag and the recovery latch are read by the told-missed-night automation and by no other automation of the package, each as a condition that must read off",
      PKG_TEXT.count("binary_sensor.ecco_clock_dongle_ecco_planned_stop_owed") == 1 and "is_state('binary_sensor.ecco_clock_dongle_ecco_planned_stop_owed', 'off')" in str(AUTOS["ecco_nightly_missed_told"])
      and "is_state('binary_sensor.ecco_recovery_latch', 'off')" in str(AUTOS["ecco_nightly_missed_told"])
      and "planned_stop_owed" not in str(AUTOS["ecco_gentle_nightly_start"]) and "planned_stop_owed" not in str(AUTOS["ecco_nightly_ha_start_capture"]))
# H-06 (independent review of 16 Dec 2026): the VD-07 comments said the dongle's own safety timer (the dead-man) leaves a planned stop owed. Per the firmware only a planned reason (the target reached or the window
# ended) owes a planned stop; the dead-man ends with SUPERVISION_LOST, which sets the recovery latch. The package header, the automation's own comment and the packages README now say so.
CONTRACT_H = (ROOT / "firmware" / "include" / "ecco_r1_contract.h").read_text(encoding="utf-8")
README_TEXT = (ROOT / "home-assistant" / "packages" / "README.md").read_text(encoding="utf-8")
check("H-06: the firmware owes a planned stop only for the target reached and the window ended (the fact the comments state)",
      re.search(r"constexpr bool f4_reason_planned\(uint8_t r\) \{ return r == F4R_TARGET_REACHED \|\| r == F4R_WINDOW_END; \}", CONTRACT_H) is not None)
OLD_WRONG = ("was ended by the dongle's own safety timer leaves", "was ended by the dongle's safety timer is not a missed night")
check("H-06 FAILS-BEFORE: neither the package comments nor the packages README say that a night ended by the dongle's own safety timer leaves a planned stop owed",
      not any(w in PKG_TEXT or w in README_TEXT for w in OLD_WRONG), "the old sentence is still there")
check("H-06 FAILS-BEFORE: the package header, the automation comment and the README each say that the dead-man end sets the latch and an end by the target or the window leaves a planned stop owed",
      len(re.findall(r"dead-man[^.;]{0,40}(?:end )?sets the (?:recovery )?latch", PKG_TEXT)) >= 2 and re.search(r"dead-man[^.;]{0,40}sets the latch", README_TEXT) is not None
      and len(re.findall(r"(?:target or (?:by )?the window|target or by the window)[^.;]{0,40}planned stop owed", PKG_TEXT)) >= 2 and re.search(r"target or by the window leaves a planned stop owed", README_TEXT) is not None)
try:
    acts = render.firmware_actions(ROOT)
    site = render.parse_site({"schema": "ecco-site/1", "device_slug": "site_dongle"})
    rendered, counts = render.render_text(PKG_REL, PKG_TEXT, site, acts)
    check("the site renderer accepts the package and renames every dongle entity (T-024)", "ecco_clock_dongle" not in rendered and counts.get("entity", 0) >= 10, str(counts))
except render.RenderError as exc:
    check("the site renderer accepts the package (T-024)", False, str(exc))

# ramp25 R3: every token the readiness can put on its UNATTENDED list (the list the nightly night is judged by) has plain words in the tonight sentence, so a new token never reads as a bare code
READY_TEXT = (ROOT / "home-assistant" / "packages" / "ecco_readiness.yaml").read_text(encoding="utf-8")
_ul = re.search(r"unattended_blockers: >-.*?for t in \[(.*?)\] -%\}", READY_TEXT, re.S)
_toks = re.findall(r"'([A-Z0-9_]+)'", _ul.group(1)) if _ul else []
_words = SENS["ecco_gentle_tonight"]["attributes"]["text"]
check("ramp25 R3: every one of the 16 tokens of the readiness's UNATTENDED list (RESTORE_MODE_NOT_FULL included) has words in the tonight sentence, and so have the two tokens of the tonight record that the lease flags use",
      len(_toks) == 16 and "RESTORE_MODE_NOT_FULL" in _toks and all(f"'{t_}':" in _words for t_ in _toks + ["LEASE_OPEN", "DECISION_OPEN", "START_SCRIPT_UNAVAILABLE"]),
      f"{len(_toks)} {[t_ for t_ in _toks if f'{chr(39)}{t_}{chr(39)}:' not in _words]}")

# ramp23 (ha-fixes): the retry of a NOT_READY refusal reads the blockers out of the text the REAL guarded start writes. If the wording of that text ever changes, the retry would silently
# switch itself off (a text this package cannot read is a BLOCK), so the two fragments it reads are pinned here against the guarded start's own file.
GENTLE_TEXT = (ROOT / "home-assistant" / "packages" / "ecco_gentle_charge.yaml").read_text(encoding="utf-8")
check("the guarded start writes the NOT_READY refusal as 'REFUSED NOT_READY - Gentle is not ready for this start (blocked by <blockers>), so nothing was started.' (the text the retry classification reads)",
      "NOT_READY|Gentle is not ready for this start (blocked by {{ blockers }}), so nothing was started." in GENTLE_TEXT and "('REFUSED ' ~ refusal.split('|')[0] ~ ' - ' ~ refusal.split('|')[1])[:250]" in GENTLE_TEXT)
check("the brief blockers the retry accepts are real readiness tokens of the readiness package",
      all(tok in (ROOT / "home-assistant" / "packages" / "ecco_readiness.yaml").read_text(encoding="utf-8") for tok in ("LIVE_NOT_MATCH", "PLAN_INVALID", "IMPORT_DATA_UNTRUSTED")))
check("the classification names exactly the three brief blockers and no others", PKG_TEXT.count("{%- set brief = ['LIVE_NOT_MATCH', 'PLAN_INVALID', 'IMPORT_DATA_UNTRUSTED'] -%}") == 1)

# ===========================================================================================================================
# scenario support
# ===========================================================================================================================
OK_TOU = dict(times=["00:30", "05:30", "08:00", "12:00", "16:00", "20:00"], charge=["Grid", "None", "None", "None", "None", "None"], soc=[100, 5, 5, 5, 5, 5])


def rig(start: str, pk: dict | None = None, zone: str = "Europe/London", started: bool = True, **tou) -> "W.Rig":
    r = W.ready_nightly_rig(start, pk if pk is not None else PKG, zone, **tou)
    if started:
        W.start_ha(r)
    return r


def attr(r, name: str, unique_id: str = "ecco_tou_defaults") -> str:
    """The simulator models a template sensor's state only: an attribute template of the package is rendered here, against the same world."""
    return r.render(SENS[unique_id]["attributes"][name])


def core(r) -> list[str]:
    return r.state("sensor.ecco_nightly_window_core").split(";")


def calls(r) -> int:
    return len(r.start_calls)


def result(r) -> str:
    return r.state("input_text.ecco_nightly_last_result")


def sources(r) -> str:
    return r.state("input_text.stub_start_sources")


UNREADABLE = ["unknown", "unavailable", "", "banana"]

# ===========================================================================================================================
# scenarios: each takes the package dict and returns None (the behaviour holds) or a failure text. The same battery runs against every mutant.
# ===========================================================================================================================
SCEN: list[tuple[str, str, object]] = []


def scenario(group: str, name: str):
    def deco(fn):
        SCEN.append((group, name, fn))
        return fn
    return deco


# ---- [1] window and configured target ----------------------------------------------------------------------------------------------
@scenario("window", "the standard table at 20:00 gives slot 1: target 100, window 00:30 to 05:30 tomorrow, not yet open")
def _w1(pk):
    r = rig("2026-12-14 20:00:00", pk)
    c = core(r)
    if c[:2] != ["OK", "1"] or c[4] != "100" or c[5] != "0" or c[6] != "0":
        return f"core {c}"
    if r.state("sensor.ecco_gentle_configured_target_soc") != "100":
        return "HA-100"
    if int(c[2]) != int(r.at("2026-12-15 00:30:00")) or int(c[3]) != int(r.at("2026-12-15 05:30:00")):
        return f"times {c[2]} {c[3]}"
    if "2026-12-15T00:30:00" not in r.state("sensor.ecco_gentle_window_start") or "2026-12-15T05:30:00" not in r.state("sensor.ecco_gentle_window_end"):
        return f"HA-101/102 {r.state('sensor.ecco_gentle_window_start')} {r.state('sensor.ecco_gentle_window_end')}"


@scenario("window", "inside the window (02:00) the same window is reported as containing now, started today")
def _w2(pk):
    r = rig("2026-12-15 02:00:00", pk)
    c = core(r)
    if c[:2] != ["OK", "1"] or c[5] != "1" or int(c[2]) != int(r.at("2026-12-15 00:30:00")) or int(c[3]) != int(r.at("2026-12-15 05:30:00")):
        return f"core {c}"


@scenario("window", "the owner's own target is HA-100 whatever it is (0, 1, 37, 80, 100); the table is not defaulted")
def _w3(pk):
    for t in (0, 1, 37, 80, 100):
        r = rig("2026-12-14 20:00:00", pk, soc=[t, 5, 5, 5, 5, 5])
        if r.state("sensor.ecco_gentle_configured_target_soc") != str(t):
            return f"target {t} read {r.state('sensor.ecco_gentle_configured_target_soc')}"


@scenario("window", "every field of every slot unreadable, one at a time, makes the whole derivation unavailable (nothing is defaulted)")
def _w4(pk):
    r = rig("2026-12-14 20:00:00", pk)
    for slot in range(1, 7):
        for field in ("time", "charge", "soc"):
            ent = f"sensor.{DEV}_ecco_timezone{slot}_{field}"
            good = r.state(ent)
            for bad in UNREADABLE:
                r.w.set(ent, bad)
                if core(r)[:2] != ["BAD", "TOU_UNREADABLE"] or r.state("sensor.ecco_gentle_configured_target_soc") != "unavailable" \
                        or r.state("sensor.ecco_gentle_window_start") != "unavailable" or r.state("sensor.ecco_gentle_window_end") != "unavailable" \
                        or r.state("sensor.ecco_gentle_effective_target_soc") != "unavailable":
                    return f"slot {slot} {field}={bad!r}: {r.state('sensor.ecco_nightly_window_core')} / {r.state('sensor.ecco_gentle_configured_target_soc')}"
            r.w.set(ent, good)


@scenario("window", "a slot target outside 0..100 or not whole (101, -1, 50.5) is unreadable")
def _w5(pk):
    for bad in ("101", "-1", "50.5", "1000"):
        r = rig("2026-12-14 20:00:00", pk)
        r.w.set(f"sensor.{DEV}_ecco_timezone3_soc", bad)
        if core(r)[0] != "BAD":
            return f"soc {bad}: {core(r)}"


@scenario("window", "two Grid slots that both contain now (an unsorted table) are ambiguous: unavailable")
def _w6(pk):
    r = rig("2026-12-15 01:00:00", pk, times=["00:30", "23:00", "08:00", "12:00", "16:00", "20:00"], charge=["Grid", "Grid", "None", "None", "None", "None"])
    if core(r)[:2] != ["BAD", "AMBIGUOUS_SLOTS"] or r.state("sensor.ecco_gentle_configured_target_soc") != "unavailable":
        return str(core(r))


@scenario("window", "no Grid slot contains now or starts within 12 hours: unavailable (06:00 with only slot 1 on Grid)")
def _w7(pk):
    r = rig("2026-12-15 06:00:00", pk)
    if core(r)[:2] != ["BAD", "NO_GRID_SLOT"]:
        return str(core(r))


@scenario("window", "the next Grid slot within 12 hours is used and its own target is the configured target (06:00, slot 4 Grid at 12:00 with 77)")
def _w8(pk):
    r = rig("2026-12-15 06:00:00", pk, charge=["Grid", "None", "None", "Grid", "None", "None"], soc=[100, 5, 5, 77, 5, 5])
    c = core(r)
    if c[:2] != ["OK", "4"] or c[4] != "77" or int(c[2]) != int(r.at("2026-12-15 12:00:00")) or int(c[3]) != int(r.at("2026-12-15 16:00:00")):
        return str(c)


@scenario("window", "a slot starting more than 12 hours ahead is not taken (07:00 and the only Grid slot at 20:00 with next 12 h limit: 13 h away)")
def _w9(pk):
    r = rig("2026-12-15 07:00:00", pk, charge=["None", "None", "None", "None", "None", "Grid"], times=["00:30", "05:30", "08:00", "12:00", "16:00", "20:00"])
    if core(r)[:2] != ["BAD", "NO_GRID_SLOT"]:
        return str(core(r))


@scenario("window", "a window that wraps midnight (slot 6 Grid 22:00 to slot 1 at 04:00) ends tomorrow when asked at 23:00 and started yesterday when asked at 01:00")
def _w10(pk):
    t = dict(times=["04:00", "05:30", "08:00", "12:00", "16:00", "22:00"], charge=["None", "None", "None", "None", "None", "Grid"], soc=[5, 5, 5, 5, 5, 90])
    r = rig("2026-12-14 23:00:00", pk, **t)
    c = core(r)
    if c[:2] != ["OK", "6"] or int(c[2]) != int(r.at("2026-12-14 22:00:00")) or int(c[3]) != int(r.at("2026-12-15 04:00:00")) or c[5] != "1" or c[4] != "90":
        return f"23:00 {c}"
    r = rig("2026-12-15 01:00:00", pk, **t)
    c = core(r)
    if int(c[2]) != int(r.at("2026-12-14 22:00:00")) or int(c[3]) != int(r.at("2026-12-15 04:00:00")) or c[5] != "1":
        return f"01:00 {c}"


@scenario("window", "a slot with the same start as the next (zero length) is never a window")
def _w11(pk):
    r = rig("2026-12-14 20:00:00", pk, times=["00:30", "00:30", "08:00", "12:00", "16:00", "20:00"])
    if core(r)[0] == "OK" and core(r)[1] == "1":
        return str(core(r))


@scenario("window", "the spring clock change (28 Mar 2027, 01:00 to 02:00): the 00:30 to 05:30 window is flagged as spanning a clock change")
def _w12(pk):
    r = rig("2027-03-27 20:00:00", pk)
    c = core(r)
    if c[0] != "OK" or c[6] != "1":
        return str(c)


@scenario("window", "the autumn clock change (25 Oct 2026, 02:00 to 01:00): the 00:30 to 05:30 window is flagged; the night after is not")
def _w13(pk):
    r = rig("2026-10-24 20:00:00", pk)
    c = core(r)
    if c[0] != "OK" or c[6] != "1":
        return f"change night {c}"
    r = rig("2026-10-25 20:00:00", pk)
    c = core(r)
    if c[0] != "OK" or c[6] != "0":
        return f"night after {c}"


@scenario("window", "a window that starts in the skipped hour (slot at 01:30 on the spring change night) is flagged")
def _w14(pk):
    r = rig("2027-03-27 20:00:00", pk, times=["01:30", "05:30", "08:00", "12:00", "16:00", "20:30"])
    c = core(r)
    if c[0] != "OK" or c[6] != "1":
        return str(c)


@scenario("window", "a window after the change on the change day (slot 03:00 to 07:00 asked at 02:30 on 28 Mar 2027) is NOT flagged")
def _w15(pk):
    r = rig("2027-03-28 02:30:00", pk, times=["03:00", "07:00", "08:00", "12:00", "16:00", "20:30"])
    c = core(r)
    if c[0] != "OK" or c[6] != "0":
        return str(c)


@scenario("window", "a non-clock-change zone (UTC) never flags a window")
def _w16(pk):
    r = rig("2027-03-27 20:00:00", pk, zone="UTC")
    c = core(r)
    if c[0] != "OK" or c[6] != "0":
        return str(c)


# ---- [2] effective target ----------------------------------------------------------------------------------------------------------
def target_world(pk, cfg, source, intent, status, valid_until, reserve, mn, mx, r=None):
    if r is None:
        r = rig("2026-12-14 20:00:00", pk)
    r.w.set(f"sensor.{DEV}_ecco_timezone1_soc", str(cfg))
    r.w.set("input_select.ecco_gentle_target_source", source)
    attrs = {} if valid_until is None else {"valid_until": valid_until}
    r.w.set("sensor.ecco_intent_tonight_target_soc", str(intent), attrs)
    r.w.set("sensor.ecco_intent_tonight_status", status)
    r.w.set("sensor.ecco_plan_effective_reserve", str(reserve))
    r.w.set("input_number.ecco_gentle_accept_min_soc", str(mn))
    r.w.set("input_number.ecco_gentle_accept_max_soc", str(mx))
    return r


def target_model(cfg, source, intent, status, valid_until, reserve, mn, mx, now):
    """The contract's HA-107 rule, independently: (target, basis)."""
    if source != "ASSISTED_ACCEPT":
        return cfg, "CONFIGURED"

    def num(v):
        try:
            f = float(v)
        except (TypeError, ValueError):
            return None
        return f if f == f and abs(f) != float("inf") else None
    it, rs, a, b = num(intent), num(reserve), num(mn), num(mx)
    if status != "VALID" or any(v is None or v < 0 or v > 100 for v in (it, rs, a, b)) or max(a, rs) > b or (valid_until not in (None, 0) and valid_until <= now):
        return cfg, "INTENT_INVALID_FALLBACK"
    ir = -(-it // 1)
    lo = max(a, rs)
    cl = min(max(ir, int(lo)), int(b))
    eff = min(cfg, int(cl))
    return int(eff), "INTENT_ACCEPTED" if eff == ir else "INTENT_CLAMPED"


TARGET_CASES = []
for cfg_, intent_, rs_, mn_, mx_ in itertools.product((100, 80, 50), (0, 30, 59.2, 60, 75, 100), (0, 10, 35, 70), (0, 40, 60), (50, 90, 100)):
    TARGET_CASES.append((cfg_, "ASSISTED_ACCEPT", intent_, "VALID", None, rs_, mn_, mx_))
for status_ in ("STALE", "BLOCKED", "NO_ADVICE", "STARTING", "unavailable", "unknown", "valid"):
    TARGET_CASES.append((80, "ASSISTED_ACCEPT", 60, status_, None, 10, 40, 90))
for intent_ in ("unavailable", "unknown", "", "banana", "101", "-1", "nan"):
    TARGET_CASES.append((80, "ASSISTED_ACCEPT", intent_, "VALID", None, 10, 40, 90))
for rs_ in ("unavailable", "unknown", "banana", "101", "-5"):
    TARGET_CASES.append((80, "ASSISTED_ACCEPT", 60, "VALID", None, rs_, 40, 90))
for mn_, mx_ in (("unknown", 90), (40, "unknown"), (101, 100), (60, 40), (40, 40)):
    TARGET_CASES.append((80, "ASSISTED_ACCEPT", 60, "VALID", None, 10, mn_, mx_))
for src_ in ("CONFIGURED", "unknown", "unavailable", "something"):
    TARGET_CASES.append((80, src_, 40, "VALID", None, 10, 0, 100))
TARGET_CASES.append((80, "ASSISTED_ACCEPT", 60, "VALID", 1, 10, 40, 90))          # valid_until in the past
TARGET_CASES.append((80, "ASSISTED_ACCEPT", 60, "VALID", 4102444800, 10, 40, 90))  # in the future
TARGET_CASES.append((80, "ASSISTED_ACCEPT", 60, "VALID", 0, 10, 40, 90))          # no expiry given


@scenario("target", f"the effective target against the independent model over {len(TARGET_CASES)} cases (valid, clamped, every invalid input, every source value), and NEVER above the configured target")
def _t1(pk):
    r = rig("2026-12-14 20:00:00", pk)
    for case in TARGET_CASES:
        cfg, source, intent, status, vu, rs, mn, mx = case
        target_world(pk, cfg, source, intent, status, vu, rs, mn, mx, r)
        eff, basis = target_model(cfg, source, intent, status, vu, rs, mn, mx, r.w.t)
        got, gb = r.state("sensor.ecco_gentle_effective_target_soc"), r.state("sensor.ecco_gentle_target_basis")
        if got != str(eff) or gb != basis:
            return f"{case}: model {eff} {basis}, package {got} {gb}"
        if got == "unavailable" or int(got) > cfg:
            return f"{case}: above the configured target or unavailable ({got})"


@scenario("target", "a configured target that cannot be read makes the effective target unavailable with the basis UNAVAILABLE, even in ASSISTED_ACCEPT")
def _t3(pk):
    r = target_world(pk, 80, "ASSISTED_ACCEPT", 60, "VALID", None, 10, 40, 90)
    r.w.set(f"sensor.{DEV}_ecco_timezone1_soc", "unknown")
    if r.state("sensor.ecco_gentle_effective_target_soc") != "unavailable" or r.state("sensor.ecco_gentle_target_basis") != "UNAVAILABLE":
        return f"{r.state('sensor.ecco_gentle_effective_target_soc')} {r.state('sensor.ecco_gentle_target_basis')}"


@scenario("target", "a first run (no owner bounds: both 0) falls back to the configured target: Intelligence changes nothing until the owner has set bounds")
def _t4(pk):
    r = target_world(pk, 80, "ASSISTED_ACCEPT", 50, "VALID", None, 10, 0, 0)
    if r.state("sensor.ecco_gentle_effective_target_soc") != "80" or r.state("sensor.ecco_gentle_target_basis") != "INTENT_INVALID_FALLBACK":
        return f"{r.state('sensor.ecco_gentle_effective_target_soc')} {r.state('sensor.ecco_gentle_target_basis')}"


# ---- [4] nightly start --------------------------------------------------------------------------------------------------------------
@scenario("nightly", "the standard night: ONE request at 00:30 with the source NIGHTLY_SCHEDULE, result recorded, nothing at 00:35 or later, and again the next night")
def _n1(pk):
    r = rig("2026-12-14 20:00:00", pk)
    r.run_to("2026-12-15 00:29:59")
    if calls(r) != 0:
        return "early request"
    r.run_to("2026-12-15 04:00:00")
    if calls(r) != 1 or sources(r) != "NIGHTLY_SCHEDULE,":
        return f"calls {calls(r)} sources {sources(r)!r}"
    if not result(r).startswith("STARTED") or not (0 <= r.start_calls[0] - r.at("2026-12-15 00:30:00") <= 60):
        return f"{result(r)!r} at {r.local(r.start_calls[0])}"
    r.w.set(f"binary_sensor.{DEV}_gentle_charge_active", "off")
    r.run_to("2026-12-16 02:00:00")
    if calls(r) != 2:
        return f"second night calls {calls(r)}"


@scenario("nightly", "the start offset is honoured: 15 minutes means 00:45 and not 00:30")
def _n2(pk):
    r = rig("2026-12-14 20:00:00", pk)
    r.w.set("input_number.ecco_gentle_start_offset_min", "15.0")
    r.run_to("2026-12-15 00:44:00")
    if calls(r) != 0:
        return "request before the offset"
    r.run_to("2026-12-15 00:50:00")
    if calls(r) != 1 or not (0 <= r.start_calls[0] - r.at("2026-12-15 00:45:00") <= 60):
        return f"calls {calls(r)}"


@scenario("nightly", "an offset that cannot be read or is outside 0..60 asks for nothing")
def _n3(pk):
    for bad in ("unknown", "unavailable", "banana", "-5", "65", "nan"):
        r = rig("2026-12-14 20:00:00", pk)
        r.w.set("input_number.ecco_gentle_start_offset_min", bad)
        r.run_to("2026-12-15 02:00:00")
        if calls(r) != 0:
            return f"offset {bad!r}: {calls(r)} calls"


def _blocked(name: str, mutate, code: str, notify: bool = True):
    """One refusal: the condition is made false, the night runs, nothing is asked, the result says why and the attempt is recorded."""
    def fn(pk):
        r = rig("2026-12-14 20:00:00", pk)
        mutate(r)
        r.run_to("2026-12-15 01:00:00")
        if calls(r) != 0:
            return f"{calls(r)} request(s) made"
        res = result(r)
        if not res.startswith(f"SKIPPED {code} - "):
            return f"result {res!r}"
        if r.state("input_text.ecco_nightly_last_attempt") != str(int(r.at("2026-12-15 00:30:00"))):
            return "attempt not recorded"
        if notify and not any(s == "persistent_notification.create" for s, _e, _d in r.pw.services()):
            return "no notification"
    return fn


READINESS_BAD = ["NOT_READY", "BLOCKED", "STARTING", "unknown", "unavailable", "", "ATTENDED_READY"]
for _rd in READINESS_BAD:
    scenario("nightly", f"readiness {_rd!r} (session off) asks for nothing: NOT_READY")(_blocked("rd", (lambda rd: lambda r: r.w.set("sensor.ecco_readiness_gentle", rd))(_rd), "NOT_READY"))
for _lt in ("on", "unknown", "unavailable", ""):
    scenario("nightly", f"recovery latch {_lt!r}: unknown and unavailable BLOCK like on (RECOVERY_LATCH)")(_blocked("lt", (lambda v: lambda r: r.w.set("binary_sensor.ecco_recovery_latch", v))(_lt), "RECOVERY_LATCH"))
for _au in ("off", "unknown", "unavailable"):
    scenario("nightly", f"Gentle automation switch {_au!r}: AUTOMATION_DISABLED")(_blocked("au", (lambda v: lambda r: r.w.set("input_boolean.ecco_gentle_automation_enabled", v))(_au), "AUTOMATION_DISABLED"))
for _tt in ("off", "unknown", "unavailable"):
    scenario("nightly", f"time trust {_tt!r}: TIME_NOT_TRUSTED")(_blocked("tt", (lambda v: lambda r: r.w.set("binary_sensor.ecco_time_trusted_for_ha_schedules", v))(_tt), "TIME_NOT_TRUSTED"))
for _held_by, _code in (("skip_tonight", "SKIP_TONIGHT"), ("hold_battery", "OVERRIDE_ACTIVE"), ("prepare_power_cut", "OVERRIDE_ACTIVE"), ("skip_tonight,hold_battery", "OVERRIDE_ACTIVE"),
                        ("", "OVERRIDE_ACTIVE")):
    scenario("nightly", f"export hold held by {_held_by!r}: {_code}")(_blocked("hb", (lambda hb: lambda r: r.w.set("sensor.ecco_plan_export_hold", "held", {"held_by": hb}))(_held_by), _code))
for _eh in ("unknown", "unavailable", ""):
    scenario("nightly", f"export hold {_eh!r} (override records unreadable): OVERRIDE_UNREADABLE")(_blocked("eh", (lambda v: lambda r: r.w.set("sensor.ecco_plan_export_hold", v))(_eh), "OVERRIDE_UNREADABLE"))
for _ent in ("gentle_charge_active", "gentle_charge_snapshot_valid", "gentle_charge_operation_in_progress", "gentle_charge_operator_needed", "free_power_active", "dump_to_grid_active"):
    for _v in ("on", "unavailable", "unknown"):
        if (_ent, _v) == ("free_power_active", "on"):
            continue      # P95HA-L2: a Free Power run that reads ON at the due minute stops the start silently (scenario _n25fp below); an unreadable flag is still refused here
        scenario("nightly", f"{_ent} {_v!r}: ALREADY_ACTIVE (an open lease, restore or operator decision, or a state that cannot be read)")(
            _blocked("ent", (lambda e, v: lambda r: r.w.set(f"binary_sensor.{DEV}_{e}", v))(_ent, _v), "ALREADY_ACTIVE"))
scenario("nightly", "a configured target of 0 (a slot that charges to nothing) asks for nothing: TARGET_INVALID")(
    _blocked("t0", lambda r: r.w.set(f"sensor.{DEV}_ecco_timezone1_soc", "0"), "TARGET_INVALID"))
scenario("nightly", "the guarded start script reading running (or unavailable) asks for nothing: START_SCRIPT_UNAVAILABLE")(
    _blocked("ss", lambda r: r.w.set("script.ecco_gentle_charge_start_guarded", "on"), "START_SCRIPT_UNAVAILABLE"))


@scenario("nightly", "ATTENDED_READY with the commissioning session ON starts; with the session off it does not")
def _n4(pk):
    r = rig("2026-12-14 20:00:00", pk)
    r.w.set("sensor.ecco_readiness_gentle", "ATTENDED_READY")
    r.w.set("input_boolean.ecco_commissioning_session", "on")
    r.run_to("2026-12-15 01:00:00")
    if calls(r) != 1:
        return f"session on: {calls(r)} calls, {result(r)!r}"


@scenario("nightly", "an unreadable commissioning session switch never upgrades ATTENDED_READY")
def _n5(pk):
    for v in ("unknown", "unavailable", "off", ""):
        r = rig("2026-12-14 20:00:00", pk)
        r.w.set("sensor.ecco_readiness_gentle", "ATTENDED_READY")
        r.w.set("input_boolean.ecco_commissioning_session", v)
        r.run_to("2026-12-15 01:00:00")
        if calls(r) != 0:
            return f"session {v!r}: {calls(r)} calls"


def alerts(r) -> list[str]:
    return [x for x in r.state("input_text.stub_alerts").split("#") if x]


@scenario("nightly", "HA-07: a readiness that is not ready at the due minute (the chain of template sensors renders late) but reads ready 2 minutes later still starts that night, once, after the wait")
def _n5a(pk):
    r = rig("2026-12-14 20:00:00", pk)
    r.w.set("sensor.ecco_readiness_gentle", "NOT_READY")
    r.run_to("2026-12-15 00:32:00")
    if calls(r) != 0 or r.state("input_text.ecco_nightly_last_attempt") == str(int(r.at("2026-12-15 00:30:00"))):
        return f"decided before the wait ended: {calls(r)} calls, attempt {r.state('input_text.ecco_nightly_last_attempt')!r}"
    r.w.set("sensor.ecco_readiness_gentle", "UNATTENDED_READY")
    r.run_to("2026-12-15 01:30:00")
    if calls(r) != 1 or not result(r).startswith("STARTED") or not (120 <= r.start_calls[0] - r.at("2026-12-15 00:30:00") <= 135):
        return f"{calls(r)} calls, {result(r)!r}, at {r.local(r.start_calls[0]) if r.start_calls else None}"


@scenario("nightly", "HA-07: a readiness that never comes: the verdict is read after the 5 minute wait (not before) and says NOT_READY with the blockers, with one INFO alert")
def _n5b(pk):
    r = rig("2026-12-14 20:00:00", pk)
    r.w.set("sensor.ecco_readiness_gentle", "NOT_READY")
    r.w.set("sensor.ecco_readiness_gentle_blockers", "PLAN_INVALID")
    r.run_to("2026-12-15 00:34:30")
    if result(r).startswith("SKIPPED"):
        return f"verdict before the wait ended: {result(r)!r}"
    r.run_to("2026-12-15 00:36:00")
    if calls(r) != 0 or not result(r).startswith("SKIPPED NOT_READY - ") or "PLAN_INVALID" not in result(r):
        return f"{calls(r)} calls, {result(r)!r}"
    a = alerts(r)
    if len(a) != 1 or not a[0].startswith("ALR_GENTLE_NIGHT|INFO|REPEAT|") or "NOT_READY" not in a[0]:
        return f"alerts {a}"


@scenario("nightly", "HA-19: a night that is skipped for a reason that is not the owner's own choice tells the owner on the phone (INFO); Skip tonight, a Hold battery, a Prepare for power cut and a switched-off automation do not")
def _n5c(pk):
    for name, mut, want in (("recovery latch", lambda r: r.w.set("binary_sensor.ecco_recovery_latch", "on"), True), ("time not trusted", lambda r: r.w.set("binary_sensor.ecco_time_trusted_for_ha_schedules", "off"), True),
                            ("a lease already open", lambda r: r.w.set(f"binary_sensor.{DEV}_gentle_charge_active", "on"), True), ("target 0", lambda r: r.w.set(f"sensor.{DEV}_ecco_timezone1_soc", "0"), True),
                            ("skip tonight", lambda r: r.w.set("sensor.ecco_plan_export_hold", "held", {"held_by": "skip_tonight"}), False),
                            ("hold battery", lambda r: r.w.set("sensor.ecco_plan_export_hold", "held", {"held_by": "hold_battery"}), False),
                            ("automation off", lambda r: r.w.set("input_boolean.ecco_gentle_automation_enabled", "off"), False)):
        r = rig("2026-12-14 20:00:00", pk)
        mut(r)
        r.run_to("2026-12-15 01:00:00")
        a = alerts(r)
        if want and not (len(a) == 1 and a[0].startswith("ALR_GENTLE_NIGHT|INFO|REPEAT|Tonight's Gentle charge was not requested (reason ")):
            return f"{name}: alerts {a}"
        if not want and a:
            return f"{name}: an alert for the owner's own choice: {a}"
    # with the REAL readiness an override reads NOT_READY (token OVERRIDE_ACTIVE) before the override's own verdict: still the owner's own choice, no alert
    r = rig("2026-12-14 20:00:00", pk)
    r.w.set("sensor.ecco_plan_export_hold", "held", {"held_by": "skip_tonight"})
    r.w.set("sensor.ecco_readiness_gentle", "NOT_READY")
    r.w.set("sensor.ecco_readiness_gentle_blockers", "OVERRIDE_ACTIVE")
    r.run_to("2026-12-15 01:00:00")
    if alerts(r) or not result(r).startswith("SKIPPED NOT_READY"):
        return f"skip tonight seen through the real readiness: {result(r)!r} alerts {alerts(r)}"


@scenario("nightly", "HA-06 and HA-19: an ATTENDED night (ATTENDED_READY with the session on) starts through the scheduler and tells the owner so once; an UNATTENDED night tells nothing")
def _n5d(pk):
    r = rig("2026-12-14 20:00:00", pk)
    r.w.set("sensor.ecco_readiness_gentle", "ATTENDED_READY")
    r.w.set("input_boolean.ecco_commissioning_session", "on")
    r.run_to("2026-12-15 01:00:00")
    a = alerts(r)
    if calls(r) != 1 or sources(r) != "NIGHTLY_SCHEDULE," or len(a) != 1 or "ATTENDED night" not in a[0] or "Switch the session off" not in a[0]:
        return f"{calls(r)} calls {sources(r)!r} alerts {a}"
    r = rig("2026-12-14 20:00:00", pk)
    r.run_to("2026-12-15 01:00:00")
    if calls(r) != 1 or alerts(r):
        return f"unattended: {calls(r)} calls, alerts {alerts(r)}"


@scenario("nightly", "HA-19: the retry classes tell the owner too: GAVE UP, BLOCKED and FIX INPUT each raise one INFO alert; a skip by design (Skip tonight at the dongle) raises none")
def _n5e(pk):
    for code, head in (("R_BUS_BUSY", "did not start"), ("R_START_RECOVERY_REQUIRED", "is blocked"), ("R_PLAN_BAD_TARGET", "plan was refused")):
        r = _refuse_world(pk, code)
        r.run_to("2026-12-15 02:00:00")
        a = alerts(r)
        if len(a) != 1 or head not in a[0] or not a[0].startswith("ALR_GENTLE_NIGHT|INFO|REPEAT|"):
            return f"{code}: alerts {a}"
    r = _refuse_world(pk, "R_START_SKIP_TONIGHT")
    r.run_to("2026-12-15 02:00:00")
    if alerts(r):
        return f"skip by design: alerts {alerts(r)}"


@scenario("nightly", "the readiness check is made at the due time: a latch that comes on at 00:20 stops the 00:30 request, one that goes off at 00:31 does not rescue it (one attempt per window)")
def _n6(pk):
    r = rig("2026-12-14 20:00:00", pk)
    r.run_to("2026-12-15 00:20:00")
    r.w.set("binary_sensor.ecco_recovery_latch", "on")
    r.run_to("2026-12-15 00:31:00")
    r.w.set("binary_sensor.ecco_recovery_latch", "off")
    r.run_to("2026-12-15 04:00:00")
    if calls(r) != 0:
        return f"{calls(r)} calls after the attempt was refused"


@scenario("nightly", "R9: Home Assistant started BEFORE the due time starts the night; started AFTER it (00:40) never starts it late")
def _n7(pk):
    r = rig("2026-12-14 20:00:00", pk, started=False)
    r.run_to("2026-12-15 00:40:00")
    W.start_ha(r)
    r.run_to("2026-12-15 04:00:00")
    if calls(r) != 0 or not result(r).startswith("SKIPPED MISSED") and result(r) != "":
        return f"late start: {calls(r)} calls, {result(r)!r}"
    r = rig("2026-12-15 00:20:00", pk)
    r.run_to("2026-12-15 01:00:00")
    if calls(r) != 1:
        return f"start before the due time: {calls(r)} calls"


@scenario("nightly", "R9: a Home Assistant start captured only after the due time (time trust arrives at 00:50) never starts the night")
def _n8(pk):
    r = rig("2026-12-14 23:50:00", pk, started=False)
    r.w.set("binary_sensor.ecco_time_trusted_for_ha_schedules", "off")
    r.ha.start()
    r.run_to("2026-12-15 00:50:00")
    r.w.set("binary_sensor.ecco_time_trusted_for_ha_schedules", "on")
    r.run_to("2026-12-15 04:00:00")
    if calls(r) != 0:
        return f"{calls(r)} calls"


@scenario("nightly", "R9: with the capture never written (time never trusted) or stale (a helper restored from an earlier boot) every due time is a missed run")
def _n9(pk):
    r = rig("2026-12-14 20:00:00", pk, started=False)
    r.w.set("binary_sensor.ecco_time_trusted_for_ha_schedules", "off")
    r.ha.start()
    r.run_to("2026-12-15 00:20:00")
    r.w.set("binary_sensor.ecco_time_trusted_for_ha_schedules", "on")
    r.run_to("2026-12-15 02:00:00")
    if calls(r) != 0:
        return f"capture unknown: {calls(r)} calls"
    r = rig("2026-12-14 20:00:00", pk, started=False)
    r.pw.set_local("input_datetime.ecco_nightly_ha_start", "2026-12-13 08:00:00")
    r.w.set("binary_sensor.ecco_time_trusted_for_ha_schedules", "off")
    r.ha.start()
    r.run_to("2026-12-15 02:00:00")
    if calls(r) != 0:
        return f"capture stale: {calls(r)} calls"


@scenario("nightly", "R9: the capture is written once the clock is trusted (time trust arrives 5 minutes after the start, inside the 10 minute wait), so a due time after that still runs")
def _n10(pk):
    r = rig("2026-12-14 20:00:00", pk, started=False)
    r.w.set("binary_sensor.ecco_time_trusted_for_ha_schedules", "off")
    r.ha.start()
    r.run_to("2026-12-14 20:05:00")
    r.w.set("binary_sensor.ecco_time_trusted_for_ha_schedules", "on")
    r.run_to("2026-12-15 01:00:00")
    if calls(r) != 1:
        return f"{calls(r)} calls"


@scenario("nightly", "one request per window: the due condition false and true again inside the five minutes (the table unreadable for a minute) asks again for nothing")
def _n11(pk):
    r = rig("2026-12-14 20:00:00", pk)
    r.start_mode = "refuse:R_START_RECOVERY_REQUIRED"      # the first request is refused (a BLOCK reason): nothing else stands between a second request and the dongle
    r.run_to("2026-12-15 00:32:00")
    r.w.set(f"sensor.{DEV}_ecco_timezone6_time", "unavailable")
    r.run_to("2026-12-15 00:33:00")
    r.w.set(f"sensor.{DEV}_ecco_timezone6_time", "20:00")
    r.run_to("2026-12-15 02:00:00")
    if calls(r) != 1:
        return f"{calls(r)} calls"


@scenario("nightly", "a window that only becomes readable after the five minute grace (the table unreadable until 00:40) is never started late")
def _n11b(pk):
    r = rig("2026-12-14 20:00:00", pk)
    r.w.set(f"sensor.{DEV}_ecco_timezone6_time", "unavailable")
    r.run_to("2026-12-15 00:40:00")
    r.w.set(f"sensor.{DEV}_ecco_timezone6_time", "20:00")
    r.run_to("2026-12-15 03:00:00")
    if calls(r) != 0:
        return f"{calls(r)} calls, started late"


@scenario("nightly", "a window that becomes readable within the five minutes (00:33) still starts that night, once")
def _n11c(pk):
    r = rig("2026-12-14 20:00:00", pk)
    r.w.set(f"sensor.{DEV}_ecco_timezone6_time", "unavailable")
    r.run_to("2026-12-15 00:33:00")
    r.w.set(f"sensor.{DEV}_ecco_timezone6_time", "20:00")
    r.run_to("2026-12-15 03:00:00")
    if calls(r) != 1:
        return f"{calls(r)} calls"


def _refuse_world(pk, code, short_window=False):
    t = dict(times=["00:30", "00:50", "08:00", "12:00", "16:00", "20:00"]) if short_window else {}
    r = rig("2026-12-14 20:00:00", pk, **t)
    r.start_mode = f"refuse:{code}"
    return r


WAIT_CODES = ["R_START_SUPERVISION_NOT_STABLE", "R_START_CT_UNTRUSTED", "R_START_OTHER_LEASE", "R_START_OTHER_LATCH", "R_BUS_BUSY", "R_SETTLING", "R_START_NO_HEADROOM", "DONGLE_STALE",
              "TRANSACTION_IN_PROGRESS", "PLAN_NOT_ACCEPTED", "ARM_NOT_CONFIRMED"]
BLOCK_CODES = ["R_START_RECOVERY_REQUIRED", "R_F4_LATCHED", "R_START_PROFILE_NOT_VALID", "R_START_PROFILE_MISMATCH", "SOMETHING_NEW", "R_FUTURE_REASON"]
SKIP_CODES = ["R_START_SKIP_TONIGHT", "R_START_OVERRIDE_ACTIVE", "SKIP_TONIGHT", "OVERRIDE_ACTIVE"]
FIX_CODES = ["R_PLAN_BAD_TARGET", "R_PLAN_BAD_TIME", "R_PLAN_BAD_LIMITS", "R_PLAN_BAD_IMPORT", "R_NOT_MULTIPLE", "R_PLAN_SEQ", "INPUTS_INVALID", "WINDOW_UNDERIVABLE"]


@scenario("nightly", f"WAIT reasons ({len(WAIT_CODES)}): ONE retry 5 minutes later with the whole list read again, then the night is given up (exactly 2 requests)")
def _n12(pk):
    for code in WAIT_CODES:
        r = _refuse_world(pk, code)
        r.run_to("2026-12-15 03:00:00")
        if calls(r) != 2 or not (299 <= r.start_calls[1] - r.start_calls[0] <= 305) or not result(r).startswith("GAVE UP"):
            return f"{code}: {calls(r)} calls, {result(r)!r}"


@scenario("nightly", "WAIT then the retry starts: the result says it started on the second request")
def _n13(pk):
    r = _refuse_world(pk, "R_START_SUPERVISION_NOT_STABLE")
    r.run_to("2026-12-15 00:32:00")
    r.start_mode = "start"
    r.run_to("2026-12-15 02:00:00")
    if calls(r) != 2 or not result(r).startswith("STARTED - on the second request"):
        return f"{calls(r)} calls {result(r)!r}"


@scenario("nightly", "the retry is NOT made when the readiness, the latch, an override or the time trust changed in the five minutes")
def _n14(pk):
    for ent, val in (("binary_sensor.ecco_recovery_latch", "on"), ("binary_sensor.ecco_time_trusted_for_ha_schedules", "off"), ("input_boolean.ecco_gentle_automation_enabled", "off"),
                     ("sensor.ecco_plan_export_hold", "held"), ("sensor.ecco_readiness_gentle", "NOT_READY")):
        r = _refuse_world(pk, "R_START_SUPERVISION_NOT_STABLE")
        r.run_to("2026-12-15 00:32:00")
        r.w.set(ent, val)
        r.run_to("2026-12-15 03:00:00")
        if calls(r) != 1:
            return f"{ent}={val}: {calls(r)} calls"


@scenario("nightly", "no retry when 15 minutes or less of the window remain (window 00:30 to 00:50)")
def _n15(pk):
    r = _refuse_world(pk, "R_START_SUPERVISION_NOT_STABLE", short_window=True)
    r.run_to("2026-12-15 03:00:00")
    if calls(r) != 1:
        return f"{calls(r)} calls"


@scenario("nightly", f"BLOCK reasons ({len(BLOCK_CODES)}, including reasons this package does not know): no retry, BLOCKED, a notification")
def _n16(pk):
    for code in BLOCK_CODES:
        r = _refuse_world(pk, code)
        r.run_to("2026-12-15 03:00:00")
        if calls(r) != 1 or not result(r).startswith("BLOCKED ") or "needs the owner" not in result(r):
            return f"{code}: {calls(r)} calls {result(r)!r}"
        if not any(s == "persistent_notification.create" for s, _e, _d in r.pw.services()):
            return f"{code}: no notification"


@scenario("nightly", f"SKIPPED-BY-DESIGN reasons ({len(SKIP_CODES)}): no retry, no notification, the result says by design")
def _n17(pk):
    for code in SKIP_CODES:
        r = _refuse_world(pk, code)
        r.run_to("2026-12-15 03:00:00")
        if calls(r) != 1 or not result(r).startswith("SKIPPED BY DESIGN"):
            return f"{code}: {calls(r)} calls {result(r)!r}"
        if any(s == "persistent_notification.create" for s, _e, _d in r.pw.services()):
            return f"{code}: notified"


@scenario("nightly", f"FIX-INPUT reasons ({len(FIX_CODES)}): no retry, a notification, the result says FIX INPUT")
def _n18(pk):
    for code in FIX_CODES:
        r = _refuse_world(pk, code)
        r.run_to("2026-12-15 03:00:00")
        if calls(r) != 1 or not result(r).startswith("FIX INPUT"):
            return f"{code}: {calls(r)} calls {result(r)!r}"


@scenario("nightly", "a start that does nothing and reports nothing (silent) is a BLOCK with the reason UNKNOWN: no retry")
def _n19(pk):
    r = rig("2026-12-14 20:00:00", pk)
    r.start_mode = "silent"
    r.run_to("2026-12-15 03:00:00")
    if calls(r) != 1 or not result(r).startswith("BLOCKED UNKNOWN"):
        return f"{calls(r)} calls {result(r)!r}"


# ---- ramp23 (ha-fixes): NOT_READY is a WAIT only when every blocker the dongle's refusal text names is one of the three brief ones ----------------------------------------------
BRIEF_LISTS = ["LIVE_NOT_MATCH", "PLAN_INVALID", "IMPORT_DATA_UNTRUSTED", "LIVE_NOT_MATCH,PLAN_INVALID", "PLAN_INVALID,LIVE_NOT_MATCH", "IMPORT_DATA_UNTRUSTED,LIVE_NOT_MATCH,PLAN_INVALID"]
# anything else is a BLOCK: one other blocker, a mixed list, an empty or unreadable list, a list that was cut off (the result text holds 250 characters), no list at all
LASTING_LISTS = ["URM_NOT_READY", "SUPERVISION_UNSTABLE", "PROFILE_NOT_VALID", "RECOVERY_LATCH", "OVERRIDE_ACTIVE", "NO_HEADROOM", "AUTOMATION_DISABLED", "DONGLE_UNAVAILABLE", "FIRMWARE_NOT_R1",
                 "OWNER_NOT_PRESENT", "UNATTENDED_NOT_ALLOWED", "ALERT_DRILL_STALE", "LEGACY_NOT_RETIRED", "LIVE_NOT_MATCH,URM_NOT_READY", "URM_NOT_READY,LIVE_NOT_MATCH",
                 "PLAN_INVALID,PROFILE_NOT_VALID,LIVE_NOT_MATCH", "LIVE_NOT_MATCH,MORE", "NONE", "READINESS_UNREADABLE", "", ",", "LIVE_NOT_MATCH,", ",LIVE_NOT_MATCH", "LIVE_NOT_MATCH,,PLAN_INVALID",
                 "live_not_match", "LIVE_NOT_MATCH PLAN_INVALID", "LIVE_NOT_MATCH;PLAN_INVALID", "LIVE_NOT_MATCHX", "XLIVE_NOT_MATCH", "OVERRIDE_ACTIVE,LIVE_NOT_MATCH"]


def _nr_text(blockers: str) -> str:
    """The text the real guarded start writes for a NOT_READY refusal (ecco_gentle_charge.yaml, the `refusal` template)."""
    return f"REFUSED NOT_READY - Gentle is not ready for this start (blocked by {blockers}), so nothing was started."


def _nr_world(pk, text: str, then_start: bool = False, short_window: bool = False, second_text: str | None = None, second_silent: bool = False):
    """A night whose guarded start is refused with `text` (the readiness the nightly itself reads stays ready: the flicker came between the two); with then_start the SECOND request starts;
    with second_text the SECOND request writes that result instead (P95HA-4: for example a START FAILED after a first try that was refused); with second_silent the SECOND request writes NOTHING (P95R2-7: a retry that
    stops before it writes its result)."""
    t = dict(times=["00:30", "00:50", "08:00", "12:00", "16:00", "20:00"]) if short_window else {}
    r = rig("2026-12-14 20:00:00", pk, **t)

    def handler(entity, data):
        r.start_calls.append(r.w.t)
        if then_start and len(r.start_calls) >= 2:
            r.w.set(W.ACTIVE, "on")
            r.w.set(W.LAST_RESULT, "STARTED - the dongle reports the Gentle lease active")
        elif second_silent and len(r.start_calls) >= 2:
            pass                                                     # P95R2-7: the retry stops before it writes any result
        elif second_text is not None and len(r.start_calls) >= 2:
            r.w.set(W.LAST_RESULT, second_text)
        else:
            r.w.set(W.LAST_RESULT, text)
    r.w.service_handlers["stubdongle.start"] = handler
    return r


@scenario("nightly", f"NOT_READY with only brief blockers ({len(BRIEF_LISTS)} lists): ONE retry 5 minutes later, with the whole list read again, then the night is given up (exactly 2 requests)")
def _n19a(pk):
    for bl in BRIEF_LISTS:
        r = _nr_world(pk, _nr_text(bl))
        r.run_to("2026-12-15 03:00:00")
        if calls(r) != 2 or not (299 <= r.start_calls[1] - r.start_calls[0] <= 305) or not result(r).startswith("GAVE UP") or "NOT_READY" not in result(r):
            return f"{bl!r}: {calls(r)} calls, {result(r)!r}"


@scenario("nightly", "NOT_READY with only brief blockers, and the second request starts: the result says it started on the second request, one request more is never made")
def _n19b(pk):
    for bl in BRIEF_LISTS:
        r = _nr_world(pk, _nr_text(bl), then_start=True)
        r.run_to("2026-12-15 03:00:00")
        if calls(r) != 2 or not result(r).startswith("STARTED - on the second request") or r.state(W.ACTIVE) != "on":
            return f"{bl!r}: {calls(r)} calls, {result(r)!r}"


@scenario("nightly", f"NOT_READY with any other, mixed, empty, cut-off or missing blocker list ({len(LASTING_LISTS)} lists): no retry, BLOCKED, a notification (the rule only widens for the three named blockers)")
def _n19c(pk):
    for bl in LASTING_LISTS:
        r = _nr_world(pk, _nr_text(bl))
        r.run_to("2026-12-15 03:00:00")
        if calls(r) != 1 or not result(r).startswith("BLOCKED NOT_READY") or "needs the owner" not in result(r):
            return f"{bl!r}: {calls(r)} calls, {result(r)!r}"
        if not any(s == "persistent_notification.create" for s, _e, _d in r.pw.services()):
            return f"{bl!r}: no notification"
    for name, text in (("the text cut off before the closing bracket (250 characters)", "REFUSED NOT_READY - Gentle is not ready for this start (blocked by LIVE_NOT_MATCH"),
                       ("the text cut off inside the blockers", "REFUSED NOT_READY - Gentle is not ready for this start (blocked by LIVE_NOT_MATCH,PLAN_INV"),
                       ("no blockers named at all", "REFUSED NOT_READY - stub refusal"), ("the words without the list", "REFUSED NOT_READY - Gentle is not ready for this start, so nothing was started."),
                       ("a list word in the wrong text", "REFUSED NOT_READY - the blockers LIVE_NOT_MATCH and PLAN_INVALID were seen"),
                       ("the word blocked by after the closing text", "REFUSED NOT_READY - so nothing was started (blocked by LIVE_NOT_MATCH"),
                       ("the closing words BEFORE the list", "REFUSED NOT_READY - x), so nothing was started (blocked by LIVE_NOT_MATCH"),
                       ("another reason that merely mentions a brief blocker", "REFUSED OVERRIDE_UNREADABLE - nothing (blocked by LIVE_NOT_MATCH), so nothing was started.")):
        r = _nr_world(pk, text)
        r.run_to("2026-12-15 03:00:00")
        if calls(r) != 1 or not result(r).startswith("BLOCKED "):
            return f"{name}: {calls(r)} calls, {result(r)!r}"


@scenario("nightly", "NOT_READY with brief blockers that are STILL there after 5 minutes (readiness not back): no second request, GAVE UP; the notice and the phone text say so plainly")
def _n19d(pk):
    for ent, val in (("sensor.ecco_readiness_gentle", "NOT_READY"), ("sensor.ecco_readiness_gentle", "BLOCKED"), ("sensor.ecco_readiness_gentle", "unknown"), ("binary_sensor.ecco_recovery_latch", "on"),
                     ("binary_sensor.ecco_time_trusted_for_ha_schedules", "off"), ("input_boolean.ecco_gentle_automation_enabled", "off"), ("sensor.ecco_plan_export_hold", "held")):
        r = _nr_world(pk, _nr_text("LIVE_NOT_MATCH"))
        r.run_to("2026-12-15 00:32:00")
        r.w.set(ent, val)
        r.run_to("2026-12-15 03:00:00")
        a = alerts(r)
        notes = [d for s, _e, d in r.pw.services() if s == "persistent_notification.create"]
        if calls(r) != 1 or not result(r).startswith("GAVE UP") or "was not possible" not in result(r):
            return f"{ent}={val}: {calls(r)} calls, {result(r)!r}"
        if len(a) != 1 or "no second try" not in a[0] or "did not start" not in a[0] or "failed too" in a[0]:
            return f"{ent}={val}: alert {a}"
        if not notes or "no second request was made" not in str(notes[-1]) or "did not start it either" in str(notes[-1]):
            return f"{ent}={val}: notice {notes[-1:]}"
    r = _nr_world(pk, _nr_text("LIVE_NOT_MATCH"))
    r.run_to("2026-12-15 03:00:00")
    a = alerts(r)
    notes = [d for s, _e, d in r.pw.services() if s == "persistent_notification.create"]
    if len(a) != 1 or "failed too" not in a[0] or "no second try" in a[0] or not notes or "did not start it either" not in str(notes[-1]):
        return f"a retry that was made and refused again: alert {a} notice {notes[-1:]}"
    if any(len(x) > 200 for x in alerts(r)):
        return "alert text longer than 200 characters"


SF_TEXT = "START FAILED - the dongle did not confirm the start, status unknown"


@scenario("nightly", "P95HA-4: the first request is refused and the retry ends START FAILED: the result, the notice and the phone text say the second start was NOT confirmed (never 'refused too' or 'not affected'), for a short and a very long reason code")
def _n19g(pk):
    for code in ("R_BUS_BUSY", "R_START_SUPERVISION_NOT_STABLE"):
        r = _nr_world(pk, f"REFUSED {code} - the dongle could not take the request now", second_text=SF_TEXT)
        r.run_to("2026-12-15 00:32:00")
        if not result(r).startswith("WAITING") or f"refused ({code})" not in result(r):
            return f"{code}: waiting text {result(r)!r}"
        r.run_to("2026-12-15 03:00:00")
        res = result(r)
        a = alerts(r)
        notes = [str(d) for s, _e, d in r.pw.services() if s == "persistent_notification.create"]
        if calls(r) != 2 or not res.startswith("GAVE UP") or f"({code})" not in res or "(START_FAILED)" not in res or "not confirmed" not in res:
            return f"{code}: {calls(r)} calls, result {res!r}"
        if "refused too" in res or "is not affected" in res or "was not possible" in res or len(res) > 250:
            return f"{code}: result says refused or untouched, or is too long: {res!r}"
        if len(a) != 1 or "not confirmed (START_FAILED)" not in a[0] or f"not accepted ({code[:30]})" not in a[0] or "failed too" in a[0] or "is not affected" in a[0] or len(a[0].split("|", 3)[-1]) > 200:
            return f"{code}: alert {a}"
        if not notes or "did not accept the first nightly request" not in notes[-1] or "ended without a confirmed start (START_FAILED)" not in notes[-1] or "cannot say that nothing was changed" not in notes[-1] \
                or "did not start it either" in notes[-1] or "is not affected" in notes[-1]:
            return f"{code}: notice {notes[-1:]}"
    # P95T-8: any other result of the retry that was made (unavailable, unknown, empty, a text nobody recognises) is told as not confirmed too, never as refused or not affected
    for second in ("unavailable", "unknown", "", "STARTED 00:36 - the dongle reports the lease active (but the flag is off here)", "something nobody recognises"):
        r = _nr_world(pk, "REFUSED R_BUS_BUSY - the dongle could not take the request now", second_text=second)
        r.run_to("2026-12-15 03:00:00")
        res = result(r)
        a = alerts(r)
        notes = [str(d) for s, _e, d in r.pw.services() if s == "persistent_notification.create"]
        if calls(r) != 2 or not res.startswith("GAVE UP") or "(R_BUS_BUSY)" not in res or "(NO_CLEAR_RESULT)" not in res or "not confirmed" not in res or "cannot say that nothing changed" not in res:
            return f"second result {second!r}: {calls(r)} calls, result {res!r}"
        if "refused too" in res or "is not affected" in res or "was not possible" in res or len(res) > 250:
            return f"second result {second!r}: result says refused or untouched, or is too long: {res!r}"
        if len(a) != 1 or "second try not confirmed (NO_CLEAR_RESULT)" not in a[0] or "failed too" in a[0] or "is not affected" in a[0] or len(a[0].split("|", 3)[-1]) > 200:
            return f"second result {second!r}: alert {a}"
        if not notes or "ended without a confirmed start (NO_CLEAR_RESULT)" not in notes[-1] or "cannot say that nothing was changed" not in notes[-1] or "did not start it either" in notes[-1] or "is not affected" in notes[-1]:
            return f"second result {second!r}: notice {notes[-1:]}"
    # P95R2-7: a retry that stops before it writes ANY result (its START press has no continue_on_error and the nightly call swallows the error) must read as NOT CONFIRMED, never as refused and not affected:
    # the helper is set to a neutral text just before the retry, so it can no longer hold the FIRST refusal as the answer to the retry
    for code, first in (("R_BUS_BUSY", "REFUSED R_BUS_BUSY - the dongle could not take the request now"), ("R_START_SUPERVISION_NOT_STABLE", "REFUSED R_START_SUPERVISION_NOT_STABLE - the dongle could not take the request now"),
                        ("NOT_READY", _nr_text("LIVE_NOT_MATCH"))):
        r = _nr_world(pk, first, second_silent=True)
        r.run_to("2026-12-15 00:32:00")
        if r.state(W.LAST_RESULT) != first or not result(r).startswith("WAITING"):
            return f"{code}: before the retry the helper must still hold the first refusal: {r.state(W.LAST_RESULT)!r} {result(r)!r}"
        r.run_to("2026-12-15 03:00:00")
        res = result(r)
        a = alerts(r)
        notes = [str(d) for s, _e, d in r.pw.services() if s == "persistent_notification.create"]
        if calls(r) != 2 or not r.state(W.LAST_RESULT).startswith("RETRY ASKED "):
            return f"{code}: a retry that writes nothing: {calls(r)} calls, helper {r.state(W.LAST_RESULT)!r}"
        if not res.startswith("GAVE UP") or f"({code})" not in res or "(NO_CLEAR_RESULT)" not in res or "not confirmed" not in res or "cannot say that nothing changed" not in res:
            return f"{code}: a retry that writes nothing is not told as not confirmed: {res!r}"
        if "refused too" in res or "is not affected" in res or "was not possible" in res or len(res) > 250:
            return f"{code}: a retry that writes nothing reads as refused or untouched, or the result is too long: {res!r}"
        if len(a) != 1 or "second try not confirmed (NO_CLEAR_RESULT)" not in a[0] or "failed too" in a[0] or "is not affected" in a[0] or len(a[0].split("|", 3)[-1]) > 200:
            return f"{code}: a retry that writes nothing, alert {a}"
        if not notes or "ended without a confirmed start (NO_CLEAR_RESULT)" not in notes[-1] or "cannot say that nothing was changed" not in notes[-1] or "did not start it either" in notes[-1] or "is not affected" in notes[-1]:
            return f"{code}: a retry that writes nothing, notice {notes[-1:]}"
    # P95T-8: when NO retry was made (the recovery latch came on during the 5 minutes), an unreadable result helper says nothing about a retry: the words stay "was not possible" and nothing is told as unconfirmed
    r = _nr_world(pk, "REFUSED R_BUS_BUSY - the dongle could not take the request now")
    r.run_to("2026-12-15 00:32:00")
    r.w.set("binary_sensor.ecco_recovery_latch", "on")
    r.w.set(W.LAST_RESULT, "unavailable")
    r.run_to("2026-12-15 03:00:00")
    a = alerts(r)
    if calls(r) != 1 or "was not possible" not in result(r) or "not confirmed" in result(r) or "cannot say" in result(r) or len(a) != 1 or "no second try" not in a[0] or "not confirmed" in a[0]:
        return f"no retry made and an unreadable result helper: {calls(r)} calls, {result(r)!r} {a}"
    # and a retry that WAS refused (the result starts with REFUSED) keeps the old words: refused too, nothing changed, the inverter's own charge is not affected
    r = _nr_world(pk, "REFUSED R_BUS_BUSY - the dongle could not take the request now", second_text="REFUSED R_BUS_BUSY - the dongle could not take the request now")
    r.run_to("2026-12-15 03:00:00")
    a = alerts(r)
    if calls(r) != 2 or "one retry was refused too" not in result(r) or "is not affected" not in result(r) or "not confirmed" in result(r) or len(a) != 1 or "failed too" not in a[0] or "is not affected" not in a[0]:
        return f"a refused retry: {result(r)!r} {a}"
    # the existing cases stay as they were: a first try that ended START FAILED ...
    r = _nr_world(pk, SF_TEXT)
    r.run_to("2026-12-15 00:32:00")
    if not result(r).startswith("WAITING") or "not confirmed (START_FAILED)" not in result(r) or "refused" in result(r):
        return f"START FAILED first: waiting text {result(r)!r}"
    r.run_to("2026-12-15 03:00:00")
    a = alerts(r)
    if "the request was refused (START_FAILED) and one retry was refused too; the start was not confirmed" not in result(r) or len(a) != 1 or "The start was not confirmed" not in a[0]:
        return f"START FAILED twice: {result(r)!r} {a}"
    # ... and two plain refusals keep 'refused too' and 'not affected'
    r = _nr_world(pk, "REFUSED R_BUS_BUSY - the dongle could not take the request now")
    r.run_to("2026-12-15 03:00:00")
    a = alerts(r)
    if "was refused too" not in result(r) or "cheap-rate charge is not affected" not in result(r) or len(a) != 1 or "failed too" not in a[0] or "is not affected" not in a[0]:
        return f"two refusals: {result(r)!r} {a}"


@scenario("nightly", "NOT_READY with brief blockers: no retry when 15 minutes or less of the window remain (window 00:30 to 00:50)")
def _n19e(pk):
    r = _nr_world(pk, _nr_text("LIVE_NOT_MATCH"), short_window=True)
    r.run_to("2026-12-15 03:00:00")
    if calls(r) != 1:
        return f"{calls(r)} calls"


@scenario("nightly", "the verdict BEFORE the request is unchanged: a readiness that never comes is still SKIPPED NOT_READY with no request at all, whatever the blockers are")
def _n19f(pk):
    for bl in ("LIVE_NOT_MATCH", "PLAN_INVALID,LIVE_NOT_MATCH", "URM_NOT_READY"):
        r = rig("2026-12-14 20:00:00", pk)
        r.w.set("sensor.ecco_readiness_gentle", "NOT_READY")
        r.w.set("sensor.ecco_readiness_gentle_blockers", bl)
        r.run_to("2026-12-15 03:00:00")
        if calls(r) != 0 or not result(r).startswith("SKIPPED NOT_READY - ") or bl not in result(r):
            return f"{bl}: {calls(r)} calls, {result(r)!r}"


@scenario("nightly", "the spring clock-change night (27/28 Mar 2027) asks for nothing and says CLOCK_CHANGE; the next night starts")
def _n20(pk):
    r = rig("2027-03-27 20:00:00", pk)
    r.run_to("2027-03-28 03:00:00")
    if calls(r) != 0 or not result(r).startswith("SKIPPED CLOCK_CHANGE"):
        return f"{calls(r)} calls {result(r)!r}"
    r.run_to("2027-03-29 02:00:00")
    if calls(r) != 1:
        return f"next night {calls(r)} calls"


@scenario("nightly", "the autumn clock-change night (24/25 Oct 2026) asks for nothing; the night after starts")
def _n21(pk):
    r = rig("2026-10-24 20:00:00", pk)
    r.run_to("2026-10-25 03:00:00")
    if calls(r) != 0 or not result(r).startswith("SKIPPED CLOCK_CHANGE"):
        return f"{calls(r)} calls {result(r)!r}"
    r.run_to("2026-10-26 02:00:00")
    if calls(r) != 1:
        return f"next night {calls(r)} calls"


@scenario("nightly", "a window that cannot be derived at the due time (a slot unreadable) asks for nothing and does not crash the next night")
def _n22(pk):
    r = rig("2026-12-14 20:00:00", pk)
    r.w.set(f"sensor.{DEV}_ecco_timezone2_time", "unavailable")
    r.run_to("2026-12-15 02:00:00")
    if calls(r) != 0:
        return f"{calls(r)} calls"
    r.w.set(f"sensor.{DEV}_ecco_timezone2_time", "05:30")
    r.run_to("2026-12-16 02:00:00")
    if calls(r) != 1:
        return f"next night {calls(r)} calls"


@scenario("nightly", "ASSISTED_ACCEPT does not change when the nightly start is requested, only the target in the plan (the start asks the same script)")
def _n23(pk):
    r = target_world(pk, 100, "ASSISTED_ACCEPT", 60, "VALID", None, 10, 40, 90)
    W.start_ha(r)
    r.run_to("2026-12-15 01:00:00")
    if calls(r) != 1 or r.state("sensor.ecco_gentle_effective_target_soc") != "60":
        return f"{calls(r)} calls, target {r.state('sensor.ecco_gentle_effective_target_soc')}"


@scenario("nightly", "a request made while the latch reads on EXACTLY at the due time cannot happen even if every other input is perfect (latch is the first safety gate after the window and the missed-run checks)")
def _n24(pk):
    r = rig("2026-12-14 20:00:00", pk)
    r.w.set("binary_sensor.ecco_recovery_latch", "on")
    r.w.set("sensor.ecco_readiness_gentle", "UNATTENDED_READY")
    r.run_to("2026-12-15 01:00:00")
    if calls(r) != 0 or r.start_calls:
        return "started under the latch"


@scenario("nightly", "P95HA-L2: a Free Power run that reads ON at the due minute stops the start silently (no request, no result written, no attempt recorded, no notice, no phone message), and a run that ends inside the five minutes starts nothing either")
def _n25fp(pk):
    r = rig("2026-12-14 20:00:00", pk)
    res0, att0 = result(r), r.state("input_text.ecco_nightly_last_attempt")
    r.w.set(f"binary_sensor.{DEV}_free_power_active", "on")
    r.run_to("2026-12-15 00:33:00")
    r.w.set(f"binary_sensor.{DEV}_free_power_active", "off")
    r.run_to("2026-12-15 04:00:00")
    if calls(r) != 0:
        return f"{calls(r)} request(s) made"
    if result(r) != res0:
        return f"the result helper was written: {result(r)!r}"
    if r.state("input_text.ecco_nightly_last_attempt") != att0:
        return "an attempt was recorded"
    if any(s == "persistent_notification.create" for s, _e, _d in r.pw.services()):
        return "a notification was made"
    if alerts(r):
        return f"a phone message was raised: {alerts(r)}"


@scenario("nightly", "P95HA-L2: a Free Power flag that cannot be read at the due minute is still refused with a result and a notice (ALREADY_ACTIVE), not stopped silently")
def _n26fp(pk):
    for v in ("unavailable", "unknown"):
        r = rig("2026-12-14 20:00:00", pk)
        r.w.set(f"binary_sensor.{DEV}_free_power_active", v)
        r.run_to("2026-12-15 01:00:00")
        if calls(r) != 0 or not result(r).startswith("SKIPPED ALREADY_ACTIVE - ") or r.state("input_text.ecco_nightly_last_attempt") != str(int(r.at("2026-12-15 00:30:00"))):
            return f"{v!r}: {calls(r)} calls, result {result(r)!r}"


# ===========================================================================================================================
# run the battery on the real package
# ===========================================================================================================================
def battery(pk: dict, groups=None, first_only: bool = False) -> list[str]:
    """Run every scenario (optionally only some groups) and return the failure texts; for a mutant stop at the first failure."""
    out = []
    for group, name, fn in SCEN:
        if groups and group not in groups:
            continue
        try:
            err = fn(pk)
        except Exception as exc:  # noqa: BLE001 - a mutant may break the interpreter's loading or rendering; that is a catch
            err = f"{type(exc).__name__}: {str(exc)[:120]}"
        if err:
            out.append(f"{name}: {err}")
            if first_only:
                return out
    return out


def pattr(pk, r, name: str, unique_id: str = "ecco_tou_defaults") -> str:
    """An attribute template of the package under test (the simulator models a template sensor's state only), rendered against the world."""
    return r.render(sensors(pk)[unique_id]["attributes"][name])


@scenario("defaults", "annotation: all six slots at the defaults read DEFAULT; the entity reads 100,5,5,5,5,5")
def _d1(pk):
    r = rig("2026-12-14 20:00:00", pk)
    ann = pattr(pk, r, "slot_annotation")
    if ann != "DEFAULT,DEFAULT,DEFAULT,DEFAULT,DEFAULT,DEFAULT" or r.state("sensor.ecco_tou_defaults") != "100,5,5,5,5,5":
        return f"{ann} {r.state('sensor.ecco_tou_defaults')}"


@scenario("defaults", "annotation: a deliberate 0 percent, 80 and 7 read OWNER_SET (information, not a fault); the defaults entity does not change; the live targets are shown verbatim")
def _d2(pk):
    r = rig("2026-12-14 20:00:00", pk, soc=[100, 0, 5, 80, 5, 7])
    ann, live = pattr(pk, r, "slot_annotation"), pattr(pk, r, "live_targets")
    if ann != "DEFAULT,OWNER_SET,DEFAULT,OWNER_SET,DEFAULT,OWNER_SET" or r.state("sensor.ecco_tou_defaults") != "100,5,5,5,5,5" or live != "100,0,5,80,5,7":
        return f"{ann} {live}"


@scenario("defaults", "annotation: an unreadable or out-of-range live target reads UNKNOWN, never a default")
def _d3(pk):
    for bad in ("unknown", "unavailable", "", "banana", "101", "-1"):
        r = rig("2026-12-14 20:00:00", pk)
        r.w.set(f"sensor.{DEV}_ecco_timezone2_soc", bad)
        if pattr(pk, r, "slot_annotation").split(",")[1] != "UNKNOWN" or pattr(pk, r, "live_targets").split(",")[1] != "-":
            return f"{bad!r}: {pattr(pk, r, 'slot_annotation')} {pattr(pk, r, 'live_targets')}"


@scenario("defaults", "the defaults are independent of the owner's table and of the effective target: slot 1 at 80 and the target source ASSISTED_ACCEPT leave HA-109 at 100,5,5,5,5,5")
def _d4(pk):
    r = target_world(pk, 80, "ASSISTED_ACCEPT", 40, "VALID", None, 10, 20, 90)
    if r.state("sensor.ecco_tou_defaults") != "100,5,5,5,5,5":
        return r.state("sensor.ecco_tou_defaults")


for group, title in (("window", "[1] window"), ("target", "[2] target"), ("defaults", "[3] defaults"), ("nightly", "[4] nightly")):
    print(title)
    for g, name, fn in SCEN:
        if g != group:
            continue
        try:
            err = fn(PKG)
        except Exception as exc:  # noqa: BLE001
            import traceback
            err = f"{type(exc).__name__}: {exc} {traceback.format_exc()[-300:]}"
        check(name, err is None, err or "")
    if group == "defaults":
        d = yaml.safe_load(DEF_TEXT)
        check("registry/tou_defaults.yaml: schema, slots 100,5,5,5,5,5, min 0, max 100, no_minimum true", d["schema"] == "ecco-tou-defaults/1" and d["slot_target_soc"] == [100, 5, 5, 5, 5, 5]
              and d["min"] == 0 and d["max"] == 100 and d["no_minimum"] is True)
        check("registry/tou_defaults.yaml says what a default is never: written to the inverter, a recovery value, an enforced minimum, substituted for a saved value",
              set(d["never"]) == {"written_to_inverter", "recovery_value", "enforced_minimum", "substituted_for_a_saved_value"})
        r = rig("2026-12-14 20:00:00")
        check("sensor.ecco_tou_defaults (HA-109) is exactly the file's six numbers, and the annotation list in the package carries the same six", r.state("sensor.ecco_tou_defaults") == ",".join(str(x) for x in d["slot_target_soc"])
              and "{%- set defaults = [100, 5, 5, 5, 5, 5] -%}" in PKG_TEXT)
        check("the entity says it is never an enforced minimum and never a recovery value", "no_minimum" in PKG_TEXT and "never a recovery value" in PKG_TEXT)
        ed = (ROOT / "home-assistant" / "packages" / "ecco_tou_target_soc_edit.yaml").read_text(encoding="utf-8")
        check("the TOU editor still offers 0 to 100 percent (no enforced minimum)", "target SOC must be 0-100 %" in ed and "(want < 0 or want > 100)" in ed and "no lower bound" in ed)
        check("no package other than the defaults entity carries the 100,5,5,5,5,5 table as a value to write (display only)",
              not [f.name for f in (ROOT / "home-assistant" / "packages").glob("*.yaml") if f.name != "ecco_gentle_nightly.yaml" and re.search(r"\b100, ?5, ?5, ?5, ?5, ?5\b", f.read_text(encoding="utf-8"))])

# ===========================================================================================================================
# [5] no writes: one more full run of the whole battery on a fresh world, then the audit of every call
# ===========================================================================================================================
print("[5] no writes")
r = rig("2026-12-14 20:00:00")
r.run_to("2026-12-15 02:00:00")
log = r.pw.services()
kinds = sorted({s for s, _e, _d in log})
check("a whole night's service log holds only the helper writes, the notification and the stubbed guarded start (nothing else)",
      set(kinds) <= {"input_text.set_value", "input_datetime.set_datetime", "persistent_notification.create", "persistent_notification.dismiss", "stubdongle.start", "script.ecco_gentle_charge_start_guarded"}, str(kinds))
check("the package never wrote a helper it does not own", all(e.startswith(("input_text.ecco_gentle_nightly", "input_datetime.ecco_gentle_nightly", "input_text.stub_", "")) for _s, e, _d in log))
check("the interpreter reported no warning for the package's templates", not r.w.warnings, str(r.w.warnings[:3]))

# ===========================================================================================================================
# [6] mutation
# ===========================================================================================================================
print("[6] mutation")
BLOCK_OLD = '                      # P95R2-7: just before the retry the result helper of the guarded start is set to a neutral text. If the retry stops before it writes its own result (its START press has no continue_on_error\n                      # and the call below swallows the error), the helper would still hold the FIRST refusal, and the words below would read that old text as the answer to the retry ("refused too", "not affected").\n                      # The neutral text does not start with REFUSED, so such a retry is told as NOT CONFIRMED. A retry that does write a result overwrites this text. A failed write here is swallowed (the retry goes on).\n                      - action: input_text.set_value\n                        continue_on_error: true\n                        target:\n                          entity_id: input_text.ecco_gentle_last_result\n                        data:\n                          value: "{{ \'RETRY ASKED \' ~ (as_timestamp(now()) | timestamp_custom(\'%H:%M\')) ~ \' - the second request was made and its result is not written yet\' }}"\n'
MUTANTS = [
    # P95HA-4
    ("nightly: the GAVE UP text uses the first reason only after a START FAILED retry", "{%- elif second_unconfirmed -%}GAVE UP for tonight", "{%- elif false -%}GAVE UP for tonight", 0),
    ("nightly: the notice uses the first reason only after a START FAILED retry", "{% if second_unconfirmed %}The dongle did not accept", "{% if false %}The dongle did not accept", 0),
    ("nightly: the phone text uses the first reason only after a START FAILED retry", "{% if second_unconfirmed %}Tonight's Gentle charge did not start cleanly", "{% if false %}Tonight's Gentle charge did not start cleanly", 0),
    ("nightly: the result of the retry is not read again (second_unconfirmed is never true)", "second_unconfirmed: \"{{ retry_ok and not retry_result.startswith('REFUSED') and reason != 'START_FAILED' }}\"", "second_unconfirmed: \"{{ false }}\"", 0),
    # P95T-8: the fail-safe reading of the retry result: only a result that starts with REFUSED may be told as refused and not affected
    ("nightly: only a retry result that starts with START FAILED is told as not confirmed (an unreadable second result reads as refused: P95T-8)", "second_unconfirmed: \"{{ retry_ok and not retry_result.startswith('REFUSED') and reason != 'START_FAILED' }}\"", "second_unconfirmed: \"{{ retry_ok and retry_result.startswith('START FAILED') and reason != 'START_FAILED' }}\"", 0),
    ("nightly: a retry result that is not REFUSED is told as not confirmed even when the retry was not made (the retry_ok test dropped)", "second_unconfirmed: \"{{ retry_ok and not retry_result.startswith('REFUSED') and reason != 'START_FAILED' }}\"", "second_unconfirmed: \"{{ not retry_result.startswith('REFUSED') and reason != 'START_FAILED' }}\"", 0),
    ("nightly: the unconfirmed words always name START_FAILED, also after an unreadable result (P95T-8)", "retry_why: \"{{ 'START_FAILED' if retry_result.startswith('START FAILED') else 'NO_CLEAR_RESULT' }}\"", "retry_why: \"{{ 'START_FAILED' }}\"", 0),
    # P95R2-7: the neutral text before the retry (without it a retry that writes nothing is read as the first refusal: refused too, not affected)
    ("nightly: the result helper is not set to a neutral text before the retry (a retry that writes nothing reads as refused too: P95R2-7)", BLOCK_OLD, "", 0),
    ("nightly: the neutral text before the retry starts with REFUSED (a retry that writes nothing reads as refused too: P95R2-7)", "'RETRY ASKED ' ~", "'REFUSED RETRY ASKED ' ~", 0),
    ("nightly: the neutral text is written to the nightly's own result instead of the guarded start's (the retry result still holds the first refusal: P95R2-7)", "entity_id: input_text.ecco_gentle_last_result\n                        data:\n                          value: \"{{ 'RETRY ASKED '",
     "entity_id: input_text.ecco_nightly_last_result\n                        data:\n                          value: \"{{ 'RETRY ASKED '", 0),
    ("nightly: the waiting text for a START_FAILED first try says refused again", "('not confirmed' if reason == 'START_FAILED' else 'refused')", "'refused'", 0),
    ("window: slot target not read from the slot of the window", "{{ ts[i] | float(0) | int }}", "{{ ts[0] | float(0) | int }}", 0),
    ("window: the 12 hour look-ahead widened to 24", "d <= 720", "d <= 1440", 0),
    ("window: a slot whose start equals the next start counts", "{%- if a != b and tc[i] == 'Grid' -%}", "{%- if tc[i] == 'Grid' -%}", 0),
    ("window: ambiguity ignored", "{%- elif r.n > 1 -%}BAD;AMBIGUOUS_SLOTS", "{%- elif r.n > 99 -%}BAD;AMBIGUOUS_SLOTS", 0),
    ("window: an unreadable slot no longer blocks", "{%- if r.unread > 0 -%}BAD;TOU_UNREADABLE", "{%- if false -%}BAD;TOU_UNREADABLE", 0),
    ("window: the clock-change flag always 0", "{%- set cc = 1 if (", "{%- set cc = 0 if (", 0),
    ("window: the offset comparison dropped from the clock-change flag", "or (s0 | timestamp_custom('%z', true, 'x')) != (e0 | timestamp_custom('%z', true, 'y'))", "", 0),
    ("window: target upper bound 100 to 101", "t < 0 or t > 100 or t != (t | int)", "t < 0 or t > 101 or t != (t | int)", 0),
    ("target: the minimum with the configured target dropped", "{%- set eff = [cfg | int, cl] | min -%}", "{%- set eff = cl -%}", 0),
    ("target: the reserve no longer raises the lower bound", "{%- set lo = [mn, rs] | max -%}", "{%- set lo = mn -%}", 0),
    ("target: the upper bound ignored", "{%- set cl = [[ir, lo | int] | max, mx | int] | min -%}", "{%- set cl = [ir, lo | int] | max -%}", 0),
    ("target: contradicting bounds accepted", "and lo <= mx and", "and", 0),
    ("target: the status VALID check dropped", "is_state('sensor.ecco_intent_tonight_status', 'VALID') and it >= 0", "it >= 0", 0),
    ("target: the expiry of the recommendation ignored", "and (vu == 0 or vu > as_timestamp(now()))", "", 0),
    ("target: ASSISTED_ACCEPT always on", "{%- elif not is_state('input_select.ecco_gentle_target_source', 'ASSISTED_ACCEPT') -%}", "{%- elif false -%}", 0),
    ("target: rounded down instead of up", "{%- set ir = it | round(0, 'ceil') | int -%}", "{%- set ir = it | round(0, 'floor') | int -%}", 0),
    ("nightly: the offset window of the trigger widened to an hour", "{{ age >= 0 and age <= 300 }}", "{{ age >= 0 and age <= 3600 }}", 0),
    ("nightly: the R9 missed-run rule dropped", "{%- elif missed_run -%}MISSED", "{%- elif false -%}MISSED", 0),
    ("nightly: an unknown capture no longer counts as missed", "missed_run: \"{{ not ha_start_known or", "missed_run: \"{{ false or", 0),
    ("nightly: the one-attempt record not kept", "{{ not already }}", "{{ true }}", 0),
    ("nightly: the clock-change refusal dropped", "{%- elif (c[6] | int(1)) != 0 -%}CLOCK_CHANGE", "{%- elif false -%}CLOCK_CHANGE", 0),
    ("nightly: the latch gate dropped", "{%- elif not is_state('binary_sensor.ecco_recovery_latch', 'off') -%}RECOVERY_LATCH", "{%- elif false -%}RECOVERY_LATCH", 0),
    ("nightly: the latch accepts unknown as off", "{%- elif not is_state('binary_sensor.ecco_recovery_latch', 'off') -%}", "{%- elif is_state('binary_sensor.ecco_recovery_latch', 'on') -%}", 0),
    ("nightly: the readiness gate dropped", "{%- elif not (rd == 'UNATTENDED_READY' or", "{%- elif false and not (rd == 'UNATTENDED_READY' or", 0),
    ("nightly: ATTENDED_READY without a session accepted", "(rd == 'ATTENDED_READY' and is_state('input_boolean.ecco_commissioning_session', 'on'))", "(rd == 'ATTENDED_READY')", 0),
    ("nightly: the override gate dropped", "{%- elif hold != 'clear' -%}OVERRIDE_UNREADABLE", "{%- elif false -%}OVERRIDE_UNREADABLE", 0),
    ("nightly: an unreadable override record allowed", "{%- elif hold != 'clear' -%}OVERRIDE_UNREADABLE", "{%- elif hold == 'held' and false -%}OVERRIDE_UNREADABLE", 0),
    ("nightly: the open lease gate dropped", "{%- elif ns.owed > 0 -%}ALREADY_ACTIVE", "{%- elif false -%}ALREADY_ACTIVE", 0),
    ("nightly: the Free Power silent stop dropped (P95HA-L2)", "      - condition: template\n        value_template: \"{{ not is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'on') }}\"\n", "", 0),
    ("nightly: the Free Power silent stop also stops on an unreadable flag (P95HA-L2)", "{{ not is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'on') }}", "{{ is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off') }}", 0),
    ("nightly: an unreadable lease state counts as clear", "{%- if not is_state(e, 'off') -%}{%- set ns.owed = ns.owed + 1 -%}{%- endif -%}", "{%- if is_state(e, 'on') -%}{%- set ns.owed = ns.owed + 1 -%}{%- endif -%}", 0),
    ("nightly: the automation switch dropped", "{%- elif not is_state('input_boolean.ecco_gentle_automation_enabled', 'on') -%}AUTOMATION_DISABLED", "{%- elif false -%}AUTOMATION_DISABLED", 0),
    ("nightly: the time trust gate dropped", "{%- elif not is_state('binary_sensor.ecco_time_trusted_for_ha_schedules', 'on') -%}TIME_NOT_TRUSTED", "{%- elif false -%}TIME_NOT_TRUSTED", 0),
    ("nightly: a target of 0 accepted", "{%- elif not (tgt >= 1 and tgt <= 100) -%}", "{%- elif not (tgt >= 0 and tgt <= 100) -%}", 0),
    ("nightly: the retry delay shortened", "seconds: 300", "seconds: 5", 0),
    ("nightly: the retry makes a third request", "                      - action: script.ecco_gentle_charge_start_guarded\n                        continue_on_error: true\n                        data:\n                          source: NIGHTLY_SCHEDULE\n",
     "                      - action: script.ecco_gentle_charge_start_guarded\n                        continue_on_error: true\n                        data:\n                          source: NIGHTLY_SCHEDULE\n                      - action: script.ecco_gentle_charge_start_guarded\n                        continue_on_error: true\n                        data:\n                          source: NIGHTLY_SCHEDULE\n", 0),
    ("nightly: the retry window margin dropped", "(window_end | int(0)) - as_timestamp(now()) > 900", "(window_end | int(0)) - as_timestamp(now()) > 0", 0),
    ("nightly: the retry ignores the latch", "                           and is_state('binary_sensor.ecco_recovery_latch', 'off')\n", "", 0),
    ("nightly: the retry ignores an override", "                           and is_state('sensor.ecco_plan_export_hold', 'clear')\n", "", 0),
    ("nightly: an unknown refusal retried (WAIT list grows)", "{%- set wait = ['DONGLE_STALE',", "{%- set wait = ['UNKNOWN', 'DONGLE_STALE',", 0),
    ("nightly: BLOCK reasons retried", "'R_START_NO_HEADROOM', 'R_RAISE_NO_HEADROOM'", "'R_START_NO_HEADROOM', 'R_START_RECOVERY_REQUIRED', 'R_RAISE_NO_HEADROOM'", 0),
    ("nightly: NOT_READY retried for ANY blocker (the all-brief rule dropped)", "{%- if (tok | trim) not in brief -%}{%- set ns.brief_only = false -%}{%- endif -%}", "", 0),
    ("nightly: the NOT_READY retry never happens (the rule is dead)", "{%- set ns.brief_only = true -%}", "{%- set ns.brief_only = false -%}", 0),
    ("nightly: NOT_READY retried when SOME blocker is brief (any instead of all)",
     "{%- set ns.brief_only = true -%}\n                  {%- for tok in (tail.split('), so nothing was started')[0]).split(',') -%}\n                    {%- if (tok | trim) not in brief -%}{%- set ns.brief_only = false -%}{%- endif -%}",
     "{%- for tok in (tail.split('), so nothing was started')[0]).split(',') -%}\n                    {%- if (tok | trim) in brief -%}{%- set ns.brief_only = true -%}{%- endif -%}", 0),
    ("nightly: empty entries of the blocker list are ignored", "{%- if (tok | trim) not in brief -%}", "{%- if (tok | trim) != '' and (tok | trim) not in brief -%}", 0),
    ("nightly: a fourth blocker counts as brief", "{%- set brief = ['LIVE_NOT_MATCH', 'PLAN_INVALID', 'IMPORT_DATA_UNTRUSTED'] -%}", "{%- set brief = ['LIVE_NOT_MATCH', 'PLAN_INVALID', 'IMPORT_DATA_UNTRUSTED', 'URM_NOT_READY'] -%}", 0),
    ("nightly: PLAN_INVALID no longer counts as brief", "{%- set brief = ['LIVE_NOT_MATCH', 'PLAN_INVALID', 'IMPORT_DATA_UNTRUSTED'] -%}", "{%- set brief = ['LIVE_NOT_MATCH', 'IMPORT_DATA_UNTRUSTED'] -%}", 0),
    ("nightly: a cut-off blocker list is accepted", "{%- if reason == 'NOT_READY' and '), so nothing was started' in tail -%}", "{%- if reason == 'NOT_READY' -%}", 0),
    ("nightly: any reason with a brief list is retried (the NOT_READY test dropped)", "{%- if reason == 'NOT_READY' and '), so nothing was started' in tail -%}", "{%- if '), so nothing was started' in tail -%}", 0),
    ("nightly: the retry is made whatever the readiness says (retry_ok forced true in the wording only)", "if retry_ok else 'Five minutes later", "if true else 'Five minutes later", 0),
    ("nightly: the source of the request is not passed", "data:\n              source: NIGHTLY_SCHEDULE", "data: {}", 0),
    ("nightly: the capture does not wait for trusted time", "timeout: \"00:10:00\"\n        continue_on_timeout: true", "timeout: \"00:00:01\"\n        continue_on_timeout: false", 0),
    ("nightly: the capture records a fixed time", "timestamp: \"{{ as_timestamp(now()) | int }}\"", "timestamp: 1000000001", 0),
    ("defaults: the annotation default of slot 1 changed", "{%- set defaults = [100, 5, 5, 5, 5, 5] -%}", "{%- set defaults = [100, 0, 5, 5, 5, 5] -%}", 0),
    # review RC d61ffb4 (HA-06, HA-07, HA-19)
    ("nightly: the wait for readiness is one second (the verdict reads the previous minute's chain)", "timeout: \"00:05:00\"\n        continue_on_timeout: true", "timeout: \"00:00:01\"\n        continue_on_timeout: true", 0),
    ("nightly: an owner's own choice is also alerted", "value_template: \"{{ not is_state('input_boolean.ecco_gentle_automation_enabled', 'off') and not is_state('sensor.ecco_plan_export_hold', 'held') }}\"", "value_template: \"{{ true }}\"", 0),
    ("nightly: an attended night is not told", "{{ ready_at_start == 'ATTENDED_READY' }}", "{{ false }}", 0),
    ("nightly: a skipped night is not told (the alert key is another)", "key: ALR_GENTLE_NIGHT\n                      level: INFO\n                      event: REPEAT\n                      source: automation.ecco_gentle_nightly_start\n                      text: \"Tonight's Gentle charge was not requested", "key: ALR_OTHER_NIGHT\n                      level: INFO\n                      event: REPEAT\n                      source: automation.ecco_gentle_nightly_start\n                      text: \"Tonight's Gentle charge was not requested", 0),
]
killed = 0
survivors = []
for label, old, new, nth in MUTANTS:
    if old not in PKG_TEXT:
        FAILURES.append(f"mutant pattern missing: {label}")
        print(f"  FAIL  mutant pattern missing: {label}")
        continue
    mutated_text = PKG_TEXT.replace(old, new, 1)
    try:
        mpk = load(mutated_text)
    except Exception as exc:  # noqa: BLE001
        killed += 1
        print(f"  PASS  mutant caught (does not even load): {label}")
        continue
    tag = label.split(":", 1)[0]
    found = battery(mpk, groups={tag}, first_only=True) or battery(mpk, first_only=True)
    if found:
        killed += 1
        print(f"  PASS  mutant caught: {label} ({found[0][:100]})")
    else:
        survivors.append(label)
        FAILURES.append(f"mutant survived: {label}")
        print(f"  FAIL  mutant survived: {label}")
check(f"{len(MUTANTS)} mutants (every bound, every gate, the retry rules, the R9 capture, the clock-change flag): all caught", killed == len(MUTANTS), f"{killed}/{len(MUTANTS)} {survivors[:3]}")
harmless = PKG_TEXT.replace("# THE CONFIGURED TARGET AND WINDOW (HA-100, HA-101, HA-102).", "# THE CONFIGURED TARGET AND WINDOW, restated (HA-100, HA-101, HA-102).")
check("a harmless rewrite (a comment) survives the battery", harmless != PKG_TEXT and battery(load(harmless), groups={"window", "nightly"}, first_only=True) == [])

if FAILURES:
    print(f"\nFAILED: {len(FAILURES)} check(s)")
    for f in FAILURES:
        print("  -", f)
    sys.exit(1)
print("\nAll Gentle nightly scheduler checks passed.")
print("These prove the package against a model of Home Assistant's template and automation engine; nothing was installed, nothing was written live.")
