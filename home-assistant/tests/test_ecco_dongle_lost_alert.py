"""Offline suite for the dongle-lost alert package (home-assistant/packages/ecco_dongle_lost_alert.yaml): READ-ONLY, it only informs.

When a Free Power or Dump to Grid lease was REPORTED ACTIVE and the dongle's telemetry has then stayed offline for 5 minutes, ONE persistent notification (fixed id) says that no
firmware guard may be running and what the owner can do; a second automation dismisses it when the telemetry returns. Every trigger is a change FROM `on`, so a restart, a reload or an
unavailable-to-on transition never creates it. Nothing was installed and nothing was written live. This suite runs the REAL package under the repository's own automation
interpreter on a virtual clock.

  [0] static      two automations and nothing else; the only service calls are persistent_notification create and dismiss, with one fixed id; it reads exactly the lease flags and
                  the telemetry flag (all of them exist in the firmware); no forecast, no Intelligence entity, no write domain, no helper; ASCII, LF, no site value; the header states
                  the 5 minutes with their reasons, the manual fallback and the limits; the site renderer's exact slug rules; the manifest stanza, the README section, the CHANGELOG bullet
  [1] scenarios   a lease lost in every order of the three entities, a telemetry loss with the dongle alive, both leases, the boundary at 5 minutes, a return inside the window, a
                  lease reported over, a flap, a second loss, a notice dismissed by the return, a second trigger that does not restart the count
  [1a] the model  how a run starts (INLINE, the real core's, and the first model's), the legacy text rebuilt and pinned to the old file's parse, and the lab reproduced with it (C20-L01)
  [1b] drop order C20-L01: the alert gives ONE notice at 5 minutes in EVERY order of the drop (the lease flags before telemetry, telemetry before them, mixed, each lease flag first,
                  one event loop turn and REST-staggered), the cases of the L3 lab run (A1 to A8 and the clean no-lease run, with the figures it measured), the parts of the rule
                  "dongle back = telemetry on and no lease flag unavailable or unknown" (a flag that returns before telemetry, telemetry before the flags, a flag stuck unavailable
                  while telemetry is on, unknown, partial and mixed drops), and an automation reload that does NOT stop a countdown (C20-L02)
  [2] never       a restart, an unavailable-to-on transition, an unknown start, a lease flag that reads off, no lease at all, a countdown killed by a restart and a
                  dongle lost while Home Assistant restarts (the stated limit): none creates the notification
  [2b] sweep      every flag from every state it can have to every state it can go to, one at a time
  [3] vocabulary  over a whole session the only service calls are the notification create and dismiss, and no state is written
  [4] mutation    in-memory mutants of the package, each caught

TWO WAYS A RUN STARTS in the model (_dongle_lost_alert_sim.py). The first model started a run after the whole drop (the writes of a drop with no clock running in between were all settled
before any run looked); the real core starts it INLINE, at the state write, before the next entity changes (MEASURED in the L3 lab, C20-L01), and in that mode the package of tip 20b1f3a is
silent when the lease flags drop before telemetry. Every scenario of this suite runs in BOTH modes, a mutant is caught when either mode catches it, and section [1b] reproduces the lab with
the legacy text (the package of that tip, rebuilt from this file and checked against the parse of the old file).

Test-only. No Home Assistant, no network, no hardware. I/O: reads repo files.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import random
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools"))
import _dongle_lost_alert_sim as M  # noqa: E402
import ecco_site_render as render  # noqa: E402

PKG_REL = "home-assistant/packages/ecco_dongle_lost_alert.yaml"
PKG_TEXT = (ROOT / PKG_REL).read_text(encoding="utf-8")
PKG_RAW = (ROOT / PKG_REL).read_bytes()
PKGS = ROOT / "home-assistant" / "packages"
FW_TEXT = (ROOT / "firmware" / "ecco_clock_dongle_stage3_4_free_power.yaml").read_text(encoding="utf-8")
MANIFEST_TEXT = (ROOT / "deployment" / "ha-manifest.yaml").read_text(encoding="utf-8")
DONGLE = "ecco_clock_dongle"
FP, DG, TEL, NOTE = M.FP, M.DG, M.TEL, M.NOTE
FP_OP, FP_SNAP, DG_OP, DG_SNAP = M.FP_OP, M.FP_SNAP, M.DG_OP, M.DG_SNAP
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


class FwLoader(yaml.SafeLoader):
    pass


FwLoader.add_multi_constructor("!", lambda loader, suffix, node: loader.construct_scalar(node) if isinstance(node, yaml.ScalarNode) else None)


def slug(name: str) -> str:
    return re.sub(r"_+", "_", re.sub(r"[^a-z0-9]+", "_", name.lower())).strip("_")


def firmware_ids() -> set:
    d = yaml.load(FW_TEXT, Loader=FwLoader)
    out = set()
    for plat, domain in (("sensor", "sensor"), ("binary_sensor", "binary_sensor"), ("text_sensor", "sensor")):
        for e in d.get(plat) or []:
            if isinstance(e, dict) and e.get("name"):
                out.add(f"{domain}.{DONGLE}_{slug(e['name'])}")
    return out


ID_RE = re.compile(r"(?<![A-Za-z0-9_.])((?:binary_)?sensor|input_[a-z]+|switch|button|number|select|script|automation|climate|light|lock|cover|fan|esphome|modbus|mqtt|rest_command|"
                   r"shell_command|scene|group|timer|counter)\.([a-z0-9_]+)")
FORBIDDEN_DOMAINS = ("number", "select", "switch", "button", "script", "climate", "light", "lock", "cover", "fan", "esphome", "modbus", "mqtt", "rest_command", "shell_command",
                     "scene", "group", "timer", "counter", "input_boolean", "input_number", "input_text", "input_select", "input_datetime", "sensor")
INTEL = "ecco_" "intel"
SOLCAST = "solc" "ast"
HEADER_MUST = ("WHEN IT RUNS", "WHAT IT NEVER DOES BY ITSELF", "THE WORDS TO THE OWNER", "HARD RULES", "LIMITS", "RECORDER FOOTPRINT (ESTIMATE", "INSTALL.", "5 minutes", "Zero Export",
               "15 minutes", "90 s", "about 70 s", "Why 5 minutes", "SOFT", "NOT announced", "FROM A POSITIVE READING", "START THAT FAILED HALF-WAY", "six lease flags", "seven dongle flags",
               "WHY THE LEASE FLAGS COUNT IN", "none of the six lease flags unavailable or unknown", "INLINE", "does NOT stop a countdown", "in no fixed order", "inverter DISPLAY, not in the vendor app", "logger stick that served the app was retired")
# the legacy alert (tip 20b1f3a, file sha256 below): the wait ended when telemetry read on. Its parse (canonical JSON, sha256) pins the text the lab reproduction runs; only comment lines differ.
LEGACY_FILE_SHA256 = "c6074057197345585be8ab311ef3ef4c4e870686d3b25ded3503f81f8550a7e3"
LEGACY_DATA_SHA256 = "a6ebd587ac2733c375835c5652990fea68401646781be48f7c16e19504702abc"
_TEL_ON = "is_state('binary_sensor.ecco_clock_dongle_telemetry_online', 'on')"
_LOST_COUNT = "{%- if states(e) in ['unavailable', 'unknown'] -%}{%- set n.lost = n.lost + 1 -%}{%- endif -%}"
_WAIT_END = "{{ (" + _TEL_ON + " and n.lost == 0) or n.off == 6 }}"
# r1fw1 (integration part B): the notification's one sentence about a restart of a dongle that has lost Home Assistant, as the legacy package (tip 20b1f3a) had it and as the R1 reboot policy now
# words it (ESPHome's 15 minute restart is off; the dongle stops grid charging by itself after 5 minutes without Home Assistant). legacy_text() undoes this exact sentence, so the proof that
# the rest of the package parses to exactly the legacy data is unchanged.
_RESTART_NEW = ("With the R1 firmware a dongle that is alive but has lost Home Assistant does not restart itself while a lease is open (the old restart after 15 minutes is switched off):\n"
                "            after 5 minutes without Home Assistant it stops grid charging by itself, and the lease's own guards keep running. This notice is\n")
_RESTART_OLD = ("A dongle that is alive but has lost Home Assistant restarts itself about 15 minutes after it last had a client, and its boot ends the lease. This notice is\n")
# ramp25 round 3 (DEF-R1-REST): the notification no longer sends the owner to the vendor app (no link to the inverter since the logger stick was retired); legacy_text() undoes this one phrase too
# 26 Dec 2026 (P95HA-7 and the final inverter wording; owner decision D-10, P95R2-1): the notice carries the FINAL EMERGENCY WORDING (gear icon, SYSTEM MODE, System1 for a Dump with its normal setting put back and not an export-off switch, System2 for Free Power with the Grid box and the SOC target named separately). The span below runs from "What you can do"
# to the closing "(this ends a forced charge)" of the legacy text, which sat on two lines, so that legacy_text() can put the old two-line phrase back.
_DISPLAY_NEW = ('What you can do, on the inverter: tap the gear icon, then SYSTEM MODE. For a Dump to Grid open the System1 tab. This puts your normal solar-export setting back: solar export stays on, and it is not an export-off switch.\n'
                '            It should look like this: Zero Export ticked, Solar Export ticked, Limit to Load Only NOT ticked. Fix any box that differs, then press OK. Do not tick Limit to Load Only: it would stop the battery feeding the house.\n'
                '            For Free Power open the System2 tab. Two different things are shown on each row, and they are never the same: the Grid box (ticked or NOT ticked) and the SOC target (a percent figure). It should look like this: Use Timer ticked; the night charge row (00:30 to 05:30)\n'
                '            has the Grid box ticked AND an SOC target of 100 percent; every other row has the Grid box NOT ticked AND an SOC target of 0 percent. Do not untick the Grid box on the night charge row (it would switch off the cheap night charge) and leave its SOC target at 100.\n'
                '            Fix any row that differs, then press OK')
_DISPLAY_OLD = ("What you can do: open the inverter's vendor app and set the export policy back to Zero Export (this stops a forced export) or put your usual time-of-use table back\n"
                "            (this ends a forced charge)")


def legacy_text(text: str) -> str:
    """The package as it was before C20-L01: the wait ended when telemetry read on (the lease flags were not looked at). Each replacement must find its anchor, so a rewrite of the wait
    cannot silently turn this into the new text."""
    out = text
    for find, put, n in (("namespace(fp_on=false, dg_on=false, off=0, lost=0)", "namespace(fp_on=false, dg_on=false, off=0)", 1), (_LOST_COUNT, "", 2),
                         (_WAIT_END, "{{ " + _TEL_ON + " or n.off == 6 }}", 1), (_RESTART_NEW, _RESTART_OLD, 1), (_DISPLAY_NEW, _DISPLAY_OLD, 1)):
        if out.count(find) != n:
            raise AssertionError(f"legacy_text: {find[:60]!r} found {out.count(find)}x, wanted {n}x")
        out = out.replace(find, put)
    return out


def code_lines(text: str) -> str:
    return "\n".join(ln for ln in text.split("\n") if not ln.lstrip().startswith("#"))


def collect(node, key: str, acc: list) -> list:
    if isinstance(node, dict):
        for k, v in node.items():
            if k == key and isinstance(v, str):
                acc.append(v)
            collect(v, key, acc)
    elif isinstance(node, list):
        for v in node:
            collect(v, key, acc)
    return acc


def privacy_problems(text: str) -> list:
    bad = []
    if re.search(r"(?<![0-9.])(?:\d{1,3}\.){3}\d{1,3}(?![0-9.])", text):
        bad.append("an IPv4 address")
    if re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}", text):
        bad.append("an e-mail address")
    if re.search(r"https?://|www\.", text):
        bad.append("a link")
    if re.search(r"api[_ -]?key|password|secret|token", text, re.I):
        bad.append("a key or secret word")
    if re.search(r"[A-Za-z]:\\|/Users/|/home/", text):
        bad.append("a path")
    if any(ord(c) > 126 or (ord(c) < 32 and c != "\n") for c in text):
        bad.append("a non-ASCII or control character")
    if re.search(r"[ \t]+$", text, re.M):
        bad.append("trailing space")
    return bad


def static_problems(text: str) -> list:
    bad = []
    try:
        doc = yaml.load(text, Loader=UniqueKeyLoader) or {}
    except Exception as exc:  # noqa: BLE001
        return [f"YAML does not parse: {str(exc)[:100]}"]
    if set(doc) != {"automation"}:
        return [f"top-level keys are {sorted(doc)}"]
    autos = doc["automation"]
    if [a.get("id") for a in autos] != ["ecco_dongle_lost_alert", "ecco_dongle_lost_alert_clear"] or any(a.get("mode") != "single" for a in autos):
        bad.append("the automations are not exactly ecco_dongle_lost_alert and ecco_dongle_lost_alert_clear, both mode single")
    acts = collect(doc, "action", [])
    if sorted(set(acts)) != ["persistent_notification.create", "persistent_notification.dismiss"]:
        bad.append(f"the service calls are {sorted(set(acts))}")
    ids = collect(doc, "notification_id", [])
    if set(ids) != {NOTE} or len(ids) != 2:
        bad.append(f"the notification ids are {ids}")
    code = code_lines(text)
    found = {f"{m.group(1)}.{m.group(2)}" for m in ID_RE.finditer(code)}
    if found != set(M.ALL):
        bad.append(f"it mentions {sorted(found)}")
    dom = sorted({i for i in found if i.split(".", 1)[0] in FORBIDDEN_DOMAINS})
    if dom:
        bad.append(f"a write or helper domain appears: {dom}")
    low = code.lower()
    for word in (INTEL, SOLCAST, "forecast", "intelligence"):
        if word in low:
            bad.append(f"it reads or names {word!r}")
    if re.search(r"\bnotify\.|\bhomeassistant\.|\bbutton\.|\.turn_on|\.turn_off|\.set_value|\.press|\.select_", code):
        bad.append("a service other than the notification appears")
    if "NO FIRMWARE GUARD MAY BE RUNNING" not in code or "Zero Export" not in code:
        bad.append("the notification no longer says that no firmware guard may be running and what to do")
    if "vendor app" in code or "export policy" in code or "export mode to Zero Export" in code or "time-of-use table" in code or not all(s in code for s in (
            "tap the gear icon, then SYSTEM MODE", "System1 tab", "System2 tab", "Zero Export ticked, Solar Export ticked", "Limit to Load Only NOT ticked", "Do not tick Limit to Load Only", "then press OK")):
        bad.append("the notification sends the owner to the vendor app (no link to the inverter since the logger stick was retired), uses a draft word, or lost the final inverter wording (gear icon, SYSTEM MODE, System1, System2)")
    # D-10 (P95R2-1): the wording rules of the owner decision of 26 Dec ~17:00 UTC: System1 restores the normal setting and is not an export-off switch; System2 names the Grid box and the SOC target separately and keeps the night charge row
    if not all(s in code for s in ("This puts your normal solar-export setting back: solar export stays on, and it is not an export-off switch.", "the Grid box (ticked or NOT ticked) and the SOC target (a percent figure)",
                                   "the night charge row (00:30 to 05:30)", "has the Grid box ticked AND an SOC target of 100 percent", "every other row has the Grid box NOT ticked AND an SOC target of 0 percent",
                                   "Do not untick the Grid box on the night charge row (it would switch off the cheap night charge) and leave its SOC target at 100.")) \
            or any(s in code for s in ("Grid ticked", "at 100 percent, and every other row", "this stops a forced export", "Grid at ")):
        bad.append("the notification lost a D-10 sentence (normal setting, not an export-off switch; the Grid box and the SOC target named separately; keep the night charge row) or carries a first-draft phrase")
    for p in privacy_problems(text):
        bad.append(f"hygiene: {p}")
    if "\r" in text or "\t" in text:
        bad.append("a CR or a tab")
    for phrase in HEADER_MUST:
        if phrase not in text:
            bad.append(f"the header lost {phrase!r}")
    return bad


# ===========================================================================================================================
# scenarios
# ===========================================================================================================================
def notified(aw) -> bool:
    return NOTE in aw.notifications


def _title(which: str) -> str:
    return f"ECCO: the dongle is lost while a {which} lease may be running"


def _title_ok(title, which: str) -> bool:
    """The title that names the family, or the generic one: a run that starts on a telemetry trigger can see every lease flag already unavailable (an ESPHome device's entities drop in no
    fixed order), and then the notice says 'Free Power or Dump to Grid'. The WRONG family, or both when only one lease is on, is never acceptable (the single-trigger cases are exact: sc_titles)."""
    return title in (_title(which), _title("Free Power or Dump to Grid"))


_RNG = random.Random(20261127)
_SHUFFLES = []
for _i in range(24):
    _l = list(M.ALL)
    _RNG.shuffle(_l)
    _SHUFFLES.append(tuple(_l))


def _orders() -> list:
    """The orders in which the dongle's entities may go unavailable: the six orders of the three Active/telemetry entities alone (the other four lease flags keep reading off), the same
    six with the four other lease flags lost first and last, and 24 shuffles of all seven (a fixed seed)."""
    extra = tuple(e for e in M.ALL if e not in M.ORIG)
    out = []
    for o in itertools.permutations(M.ORIG):
        out += [o, extra + o, o + extra]
    out += _SHUFFLES
    return list(dict.fromkeys(out))


def sc_orders(text: str, gap: float = 0.0) -> list:
    """A lease lost, in the orders the dongle's entities may go unavailable: exactly one notification, at 5 minutes and not before. With `gap` the writes are REST-staggered (the clock
    runs between them, the lab's A4); without it they follow one another in one event loop turn (the lab's set_many)."""
    bad = []
    for lease, title in ((FP, "Free Power"), (DG, "Dump to Grid")):
        for order in _orders():
            aw = M.AlertWorld(text, fp="on" if lease == FP else "off", dg="on" if lease == DG else "off")
            aw.lose(order, gap=gap)
            aw.advance(299)
            if aw.notifications:
                bad.append(f"{lease} lost in order {[e[-14:] for e in order]}: a notification before 5 minutes")
            aw.advance(3)
            msg = aw.notifications.get(NOTE, {})
            if list(aw.notifications) != [NOTE] or aw.creates() != 1 or not _title_ok(msg.get("title"), title):
                bad.append(f"{lease} lost in order {[e[-14:] for e in order]}: {list(aw.notifications)} creates {aw.creates()} title {msg.get('title')!r}")
            aw.advance(7200)
            if aw.creates() != 1:
                bad.append(f"{lease}: created again while it stands")
    return bad


def sc_halfway(text: str) -> list:
    """F6: a START THAT FAILED HALF-WAY (the snapshot committed and an operation in progress, the Active flag never on), a restore owed, or an operation alone: the dongle lost in that state is
    announced like a lost lease; the dongle back, or everything reported over, is not."""
    bad = []
    for fam, flags, which in (("Free Power", M.FP_FLAGS, "Free Power"), ("Dump to Grid", M.DG_FLAGS, "Dump to Grid")):
        act, op, snap = flags
        for label, on in (("half-made start", (snap, op)), ("restore owed", (snap,)), ("operation alone", (op,))):
            extra = {e: "on" for e in on}
            for order in [M.ALL] + _SHUFFLES[:6]:
                aw = M.AlertWorld(text, extra=extra)
                aw.lose(order)
                aw.advance(299)
                early = bool(aw.notifications)
                aw.advance(3)
                if early or list(aw.notifications) != [NOTE] or not _title_ok(aw.notifications[NOTE].get("title"), which):
                    bad.append(f"{fam} {label}, lost in {[e[-12:] for e in order]}: early {early}, {list(aw.notifications)} {aw.notifications.get(NOTE, {}).get('title')!r}")
            # the dongle is alive but cannot read the inverter
            for tel in ("off", "unavailable"):
                aw = M.AlertWorld(text, extra=extra)
                aw.put(M.TEL, tel)
                aw.advance(299)
                early = bool(aw.notifications)
                aw.advance(3)
                if early or list(aw.notifications) != [NOTE] or not _title_ok(aw.notifications[NOTE].get("title"), which):
                    bad.append(f"{fam} {label} with telemetry {tel}: early {early}, {list(aw.notifications)}")
            # the dongle returns inside the window with the flags still on: nothing; with everything reported over and telemetry still not on: nothing
            aw = M.AlertWorld(text, extra=extra)
            aw.lose()
            aw.advance(100)
            aw.back({M.TEL: "on", **{e: "on" for e in on}})
            aw.advance(3600)
            if aw.creates():
                bad.append(f"{fam} {label}: the dongle returned at 100 s and a notice was created")
            aw = M.AlertWorld(text, extra=extra)
            aw.put(M.TEL, "off")
            aw.advance(100)
            for e in on:
                aw.put(e, "off")
            aw.advance(3600)
            if aw.creates():
                bad.append(f"{fam} {label}: reported over (all six readable and off) and a notice was created")
            # one flag of the lease gone unavailable with telemetry still on: the wait ends at once
            aw = M.AlertWorld(text, extra=extra)
            aw.put(on[0], "unavailable")
            aw.advance(3600)
            if aw.creates():
                bad.append(f"{fam} {label}: one flag unavailable with telemetry on raised a notice")
            # reported over only in part: a flag of the lease reads off but another reads unavailable: not over
            aw = M.AlertWorld(text, extra=extra)
            aw.put(M.TEL, "off")
            aw.advance(10)
            for e in on:
                aw.put(e, "off")
            aw.put(act, "unavailable")
            aw.advance(400)
            if aw.creates() != 1:
                bad.append(f"{fam} {label}: a lease flag unavailable is not 'reported over' ({aw.creates()} notices)")
    # the lease flags of the OTHER family read off while the half-made start lost: unaffected
    aw = M.AlertWorld(text, extra={M.FP_SNAP: "on"}, dg="off")
    aw.lose()
    aw.advance(301)
    if not _title_ok(aw.notifications.get(NOTE, {}).get("title"), "Free Power"):
        bad.append("a Free Power restore owed was named for the other family")
    return bad


def sc_titles(text: str) -> list:
    """The notice names the lease family the flags that read on belong to, whichever flag and whichever trigger: one flag on at a time (six), each telemetry loss and a flag lost; and every pair of
    one Free Power flag and one Dump flag together (nine) names both."""
    bad = []
    for flag in M.LEASE:
        which = "Free Power" if flag in M.FP_FLAGS else "Dump to Grid"
        for how in ("tel_off", "tel_gone", "flag_gone"):
            aw = M.AlertWorld(text, extra={flag: "on"})
            if how == "tel_off":
                aw.put(M.TEL, "off")
            elif how == "tel_gone":
                aw.put(M.TEL, "unavailable")
            else:
                aw.put(flag, "unavailable")
                aw.put(M.TEL, "unavailable")
            aw.advance(301)
            title = aw.notifications.get(NOTE, {}).get("title")
            if title != _title(which):
                bad.append(f"{flag[-26:]} on, {how}: title {title!r}, wanted {which!r}")
    for f in M.FP_FLAGS:
        for d in M.DG_FLAGS:
            aw = M.AlertWorld(text, extra={f: "on", d: "on"})
            aw.put(M.TEL, "off")
            aw.advance(301)
            title = aw.notifications.get(NOTE, {}).get("title")
            if title != _title("Free Power and Dump to Grid"):
                bad.append(f"{f[-26:]} and {d[-26:]} on: title {title!r}")
    # a Dump-only lease with the Free Power flags off and readable: the Dump only (F9: the Free Power name must not read the Dump flag)
    aw = M.AlertWorld(text, dg="on")
    aw.put(M.TEL, "off")
    aw.advance(301)
    if aw.notifications.get(NOTE, {}).get("title") != _title("Dump to Grid"):
        bad.append(f"a Dump-only lease: {aw.notifications.get(NOTE, {}).get('title')!r}")
    return bad


def sc_return(text: str) -> list:
    """F9: the dongle returns inside the window but its telemetry does NOT read on (off, unknown, unavailable): a lease flag reads on again, telemetry is not back: the notice still comes at
    5 minutes. A telemetry that returns on ends it; flags that all read off end it."""
    bad = []
    for tel_back in ("off", "unknown", "unavailable", ""):
        for flag_back in ({M.FP: "on", M.DG: "off"}, {M.FP: "on", M.DG: "off", M.FP_SNAP: "on"}):
            aw = M.AlertWorld(text, fp="on")
            aw.lose()
            aw.advance(100)
            aw.back({M.TEL: tel_back, **flag_back})
            aw.advance(199)
            early = bool(aw.notifications)
            aw.advance(3)
            if early or list(aw.notifications) != [NOTE]:
                bad.append(f"telemetry back as {tel_back!r} with a lease flag on: early {early}, then {list(aw.notifications)}")
    # telemetry back as unknown/off, but every lease flag reads off: the lease is reported over: nothing
    for tel_back in ("off", "unknown"):
        aw = M.AlertWorld(text, fp="on")
        aw.lose()
        aw.advance(100)
        aw.back({M.TEL: tel_back, M.FP: "off", M.DG: "off"})
        aw.advance(3600)
        if aw.creates():
            bad.append(f"telemetry {tel_back!r} with every lease flag off raised a notice")
    # telemetry is unknown at the END of the wait, the lease flags on and readable: not 'back'
    aw = M.AlertWorld(text, fp="on")
    aw.put(M.TEL, "off")
    aw.advance(250)
    aw.put(M.TEL, "unknown")
    aw.advance(51)
    if list(aw.notifications) != [NOTE]:
        bad.append("telemetry unknown at the end of the wait counted as back")
    # telemetry that is off at the end (flapped between off and unavailable): still lost
    aw = M.AlertWorld(text, fp="on")
    aw.put(M.TEL, "unavailable")
    aw.advance(250)
    aw.put(M.TEL, "off")
    aw.advance(51)
    if list(aw.notifications) != [NOTE]:
        bad.append("telemetry off at the end of the wait counted as back")
    return bad


def sc_clear(text: str) -> list:
    """F9: the notice stands until the telemetry flag reads on; nothing else dismisses it (a lease flag returning first, a telemetry state change that is not 'on')."""
    bad = []
    aw = M.AlertWorld(text, fp="on")
    aw.lose()
    aw.advance(301)
    if list(aw.notifications) != [NOTE]:
        return ["no notice to test the dismissal against"]
    for eid, st in ((M.FP, "on"), (M.FP_SNAP, "on"), (M.DG, "off"), (M.FP_SNAP, "off"), (M.DG_OP, "off"), (M.DG_SNAP, "unknown"), (M.TEL, "off"), (M.TEL, "unavailable"), (M.TEL, "unknown"),
                    (M.TEL, "off"), (M.FP, "unavailable"), (M.FP, "on")):
        aw.put(eid, st)
        aw.advance(5)
        if NOTE not in aw.notifications:
            bad.append(f"{eid[-24:]} -> {st}: the notice was dismissed while telemetry did not read on")
            aw.w.notifications.pop(NOTE, None)
    aw.put(M.TEL, "on")
    aw.advance(1)
    if aw.notifications:
        bad.append("telemetry on did not dismiss the notice")
    # the clear automation with no notice standing is harmless and creates nothing
    n0 = aw.creates()
    aw.put(M.TEL, "off")
    aw.put(M.TEL, "on")
    aw.advance(1)
    if aw.creates() != n0:
        bad.append("a dismissal created a notice")
    return bad




def sc_text(text: str) -> list:
    bad = []
    aw = M.AlertWorld(text, fp="on")
    aw.lose()
    aw.advance(301)
    msg = aw.notifications.get(NOTE, {})
    body = msg.get("message", "")
    if "Free Power" not in msg.get("title", "") or "may be running" not in msg.get("title", ""):
        bad.append(f"the title {msg.get('title')!r}")
    aw = M.AlertWorld(text)
    aw.put(TEL, "on")
    aw.put(FP, "on")
    aw.put(DG, "on")
    aw.put(TEL, "off")
    aw.advance(301)
    if "Free Power and Dump to Grid" not in aw.notifications.get(NOTE, {}).get("title", ""):
        bad.append(f"both leases still on: title {aw.notifications.get(NOTE, {}).get('title')!r}")
    aw = M.AlertWorld(text, fp="on")
    aw.put(TEL, "unavailable")
    aw.put(FP, "unavailable")
    aw.put(DG, "unavailable")
    aw.advance(301)
    # the first model starts the run after the whole drop, when no flag reads on any more: the generic title. The real core starts it at the telemetry write, while the Free Power flag still
    # reads on (the run's condition needs a flag on): the title names Free Power. The generic title is the template's defensive branch, killed by a mutant in the first model's mode.
    want_title = _title("Free Power") if aw.inline else _title("Free Power or Dump to Grid")
    if aw.notifications.get(NOTE, {}).get("title", "") != want_title:
        bad.append(f"no flag reading on: title {aw.notifications.get(NOTE, {}).get('title')!r}")
    for needle in ("NO FIRMWARE GUARD MAY BE RUNNING", "Zero Export", "Stop SOC", "15 minutes", "5 minutes", "informational", "clears itself", "(or the restore it still owes)", "tap the gear icon, then SYSTEM MODE", "System1 tab", "System2 tab", "Zero Export ticked, Solar Export ticked, Limit to Load Only NOT ticked", "Do not tick Limit to Load Only", "then press OK"):
        if needle not in body:
            bad.append(f"the notification lacks {needle!r}")
    if "\n" in body.strip() and False:
        bad.append("x")
    return bad


def sc_telemetry(text: str) -> list:
    """The dongle is alive but cannot read the inverter, or only its telemetry flag goes unavailable, while a lease flag reads on."""
    bad = []
    for lease, kw in ((FP, dict(fp="on")), (DG, dict(dg="on")), ("both", dict(fp="on", dg="on"))):
        for to in ("off", "unavailable"):
            aw = M.AlertWorld(text, **kw)
            aw.put(TEL, to)
            aw.advance(299)
            early = bool(aw.notifications)
            aw.advance(3)
            if early or list(aw.notifications) != [NOTE]:
                bad.append(f"{lease} with telemetry {to}: early {early}, then {list(aw.notifications)}")
    # the dongle comes back on every path: no notice, or it is dismissed
    aw = M.AlertWorld(text, fp="on")
    aw.put(TEL, "off")
    aw.advance(299)
    aw.put(TEL, "on")
    aw.advance(3600)
    if aw.notifications or aw.creates():
        bad.append("telemetry returned at 299 s and a notice was created")
    aw = M.AlertWorld(text, fp="on")
    aw.put(TEL, "off")
    aw.advance(301)
    aw.put(TEL, "on")
    aw.advance(1)
    if aw.notifications or aw.creates() != 1:
        bad.append("the notice was not dismissed when telemetry returned")
    return bad


def sc_window(text: str) -> list:
    bad = []
    # the dongle returns inside the window with the lease still on: nothing
    for back_at in (1, 100, 299):
        aw = M.AlertWorld(text, fp="on")
        aw.lose()
        aw.advance(back_at)
        aw.back({TEL: "on", FP: "on", DG: "off"})
        aw.advance(3600)
        if aw.creates():
            bad.append(f"the dongle returned after {back_at} s and a notice was created")
    # the dongle returns inside the window and the lease has ended meanwhile
    aw = M.AlertWorld(text, fp="on")
    aw.lose()
    aw.advance(120)
    aw.back({TEL: "on", FP: "off", DG: "off"})
    aw.advance(3600)
    if aw.creates():
        bad.append("a lease that ended while the dongle was away raised a notice")
    # telemetry off (the dongle is alive) and the lease is reported over: nothing
    aw = M.AlertWorld(text, fp="on")
    aw.put(TEL, "off")
    aw.advance(60)
    aw.put(FP, "off")
    aw.advance(3600)
    if aw.creates():
        bad.append("a lease reported over (both flags readable and off) still raised a notice")
    # telemetry off, one lease reported over and the other still on: the lease is not over
    aw = M.AlertWorld(text, fp="on", dg="off")
    aw.put(TEL, "off")
    aw.advance(301)
    if list(aw.notifications) != [NOTE]:
        bad.append("a readable off flag of the OTHER lease ended the wait")
    # a flap: two losses of 200 s apart by a return raise nothing; one of 301 s does
    aw = M.AlertWorld(text, fp="on")
    aw.put(TEL, "off")
    aw.advance(200)
    aw.put(TEL, "on")
    aw.advance(10)
    aw.put(TEL, "off")
    aw.advance(200)
    if aw.creates():
        bad.append("two losses of 200 s raised a notice")
    aw.advance(101)
    if aw.creates() != 1:
        bad.append("a loss of 301 s after a flap raised nothing")
    # a second trigger inside the countdown does not restart it (mode single): the notice comes 5 minutes after the FIRST loss, once
    aw = M.AlertWorld(text, fp="on")
    aw.put(TEL, "off")
    aw.advance(100)
    aw.put(FP, "unavailable")
    aw.advance(202)
    if aw.creates() != 1:
        bad.append(f"a second trigger inside the countdown moved the notice ({aw.creates()} creates at 302 s)")
    aw.advance(1000)
    if aw.creates() != 1:
        bad.append("a second countdown raised a second notice")
    # a second loss after the first was dismissed raises a second notice
    aw = M.AlertWorld(text, fp="on")
    aw.lose()
    aw.advance(301)
    aw.back({TEL: "on", FP: "on", DG: "off"})
    aw.advance(10)
    aw.lose()
    aw.advance(301)
    if aw.creates() != 2 or list(aw.notifications) != [NOTE]:
        bad.append(f"a second loss: {aw.creates()} creates, {list(aw.notifications)}")
    # the boundary: just under 5 minutes nothing, just over a notice
    aw = M.AlertWorld(text, fp="on")
    aw.lose()
    aw.advance(299.9)
    under = aw.creates()
    aw.advance(0.4)
    if under or aw.creates() != 1:
        bad.append(f"the 5 minute boundary: {under} before, {aw.creates()} after")
    return bad


# ---------------------------------------------------------------------------------------------------------------------------
# [1b] the drop order (C20-L01), the cases of the L3 lab run, the parts of the new rule, an automation reload (C20-L02)
# ---------------------------------------------------------------------------------------------------------------------------
TEL_LAST = M.LEASE + (M.TEL,)                        # the lease flags first, telemetry last
TEL_FIRST = (M.TEL,) + M.LEASE                       # telemetry first, then the lease flags
LAB_ORDER = M.DG_FLAGS + M.FP_FLAGS + (M.TEL,)       # the lab's REST order (entity-id order): the Dump flags, the Free Power flags, telemetry LAST
LEASE_STATES = {M.FP: "on", M.FP_OP: "off", M.FP_SNAP: "on", M.DG: "off", M.DG_OP: "off", M.DG_SNAP: "off"}   # the lab's lease: Free Power Active and Snapshot Valid posted on
REST_GAP = 0.002                                     # the lab's REST writes were 1 to 4 ms apart


def lease_world(text: str, **kw):
    """The lab's lease: Free Power Active and Free Power Snapshot Valid on, the four other lease flags off, telemetry on."""
    return M.AlertWorld(text, fp="on", extra={M.FP_SNAP: "on"}, **kw)


def create_times(aw, t0: float) -> list:
    return [round(x[0] - t0, 3) for x in aw.w.notification_log if x[1] == "create"]


def running(aw) -> bool:
    return aw.ha.automations[0].running


def flags_back(aw) -> None:
    """Every lease flag reports again (the lab's lease), telemetry not touched."""
    for eid, st in LEASE_STATES.items():
        aw.put(eid, st)


def one_notice_at_300(aw, t0: float, label: str, bad: list, title=None, slack: float = 0.02) -> None:
    """The world has just had its drop at t0 (the run's own clock starts at the write that triggered it, up to `slack` later): nothing before 299.9 s, ONE create at 300 s, none again."""
    aw.advance(299.9 - (aw.w.t - t0))
    if aw.creates():
        bad.append(f"{label}: a notice before 5 minutes")
    aw.advance(0.1 + slack + 0.01)
    times = create_times(aw, t0)
    if len(times) != 1 or not (300.0 <= times[0] <= 300.0 + slack) or list(aw.notifications) != [NOTE]:
        bad.append(f"{label}: creates at {times}, standing {list(aw.notifications)}")
    elif title is not None and aw.notifications[NOTE].get("title") not in ((title,) if aw.inline else (title, _title("Free Power or Dump to Grid"))):
        bad.append(f"{label}: title {aw.notifications[NOTE].get('title')!r}, wanted {title!r}")
    aw.advance(3600)
    if aw.creates() != len(times):
        bad.append(f"{label}: created again while it stands")


def sc_orders_rest(text: str) -> list:
    """The same orders as `orders`, REST-staggered (the clock runs 2 ms after each write, the lab's A4)."""
    return sc_orders(text, gap=REST_GAP)


def sc_dropfirst(text: str) -> list:
    """C20-L01. Each of the six lease flags that reads on, dropping FIRST (the other flags after it, telemetry last or in the middle), one event loop turn and REST-staggered, both leases
    and a half-made start: ONE notice at 5 minutes. The flag a run starts on is the only one reading on, so a wait that did not count THIS flag (or any of them) would be over at once."""
    bad = []
    for flag in M.LEASE:
        title = _title("Free Power" if flag in M.FP_FLAGS else "Dump to Grid")
        rest = tuple(e for e in M.LEASE if e != flag)
        for label, order in (("telemetry last", (flag,) + rest + (M.TEL,)), ("telemetry in the middle", (flag,) + rest[:2] + (M.TEL,) + rest[2:]),
                             ("telemetry second", (flag, M.TEL) + rest)):
            for gap in (0.0, REST_GAP):
                aw = M.AlertWorld(text, extra={flag: "on"})
                t0 = aw.w.t
                aw.lose(order, gap=gap)
                one_notice_at_300(aw, t0, f"{flag[-26:]} on and first, {label}, gap {gap}", bad, title=title, slack=0.02)
    return bad


def sc_lab(text: str) -> list:
    """The cases of the L3 lab run on a real core (RESULT section 7.1), each with the figure the lab measured. The lab's slow clock (4.9 percent) made its 300 s timer read +315 s on the wall;
    the model's clock is exact, so every create is at +300 s."""
    bad = []
    # A1: lease on, Telemetry Online on -> off: ONE notice 5 minutes later (lab +314.685 s wall), none at +2 min, still ONE standing at +10:40 (no repeat), dismissed when telemetry is back
    aw = lease_world(text)
    t0 = aw.w.t
    aw.put(M.TEL, "off")
    aw.advance(120)
    if aw.creates():
        bad.append("A1: a notice at +2 min")
    aw.advance(180)
    if create_times(aw, t0) != [300.0] or list(aw.notifications) != [NOTE] or "Free Power" not in aw.notifications[NOTE]["title"]:
        bad.append(f"A1: creates {create_times(aw, t0)}, standing {list(aw.notifications)}")
    aw.advance(340)
    if aw.creates() != 1 or list(aw.notifications) != [NOTE]:
        bad.append(f"A1: at +10:40 {aw.creates()} creates, standing {list(aw.notifications)}")
    aw.put(M.TEL, "on")
    aw.advance(1)
    if aw.notifications:
        bad.append("A1: not dismissed when telemetry came back")
    # A2: never without a lease (all six flags off; telemetry on -> off for 399.7 s and back): the alert automation does not even start, nothing is created
    aw = M.AlertWorld(text)
    aw.put(M.TEL, "off")
    aw.advance(399.7)
    aw.put(M.TEL, "on")
    aw.advance(3600)
    if aw.ha.automations[0].fired or aw.creates() or aw.notifications:
        bad.append(f"A2: no lease: fired {aw.ha.automations[0].fired}, creates {aw.creates()}")
    # A3: returns inside 5 minutes (lab: telemetry off, back on at +253.7 s): the run ends at the return, no create
    aw = lease_world(text)
    aw.put(M.TEL, "off")
    aw.advance(253.7)
    aw.put(M.TEL, "on")
    aw.advance(1)
    if running(aw):
        bad.append("A3: the run did not end at the return")
    aw.advance(3600)
    if aw.creates() or aw.notifications:
        bad.append("A3: a notice although telemetry returned inside 5 minutes")
    # A5: lease reported over (lab: both lease flags off at +94.9 s): the run ends at once, no create to +340 s
    aw = lease_world(text)
    aw.put(M.TEL, "off")
    aw.advance(94.9)
    aw.put(M.FP, "off")
    aw.put(M.FP_SNAP, "off")
    aw.advance(0.1)
    if running(aw):
        bad.append("A5: the run did not end when the lease was reported over")
    aw.advance(3600)
    if aw.creates():
        bad.append("A5: a notice although the lease was reported over")
    # A7: an automation reload during the countdown (lab: at +115 s): the countdown SURVIVES, the notice is created 300 s after the trigger (lab +315.5 s wall) (C20-L02)
    aw = lease_world(text)
    t0 = aw.w.t
    aw.put(M.TEL, "off")
    aw.advance(115)
    aw.reload_automations()
    aw.advance(184.9)
    if aw.creates():
        bad.append("A7: a notice before 5 minutes")
    aw.advance(0.2)
    if create_times(aw, t0) != [300.0] or list(aw.notifications) != [NOTE]:
        bad.append(f"A7: after a reload at +115 s the creates are {create_times(aw, t0)}")
    # A4 (REST, flags first, the lab's order, telemetry LAST): ONE notice naming Free Power (lab, old text: NONE; model +310 s); the dongle back later (flags first, telemetry last): dismissed
    aw = lease_world(text)
    t0 = aw.w.t
    aw.lose(LAB_ORDER, gap=REST_GAP)
    one_notice_at_300(aw, t0, "A4 REST flags first", bad, title=_title("Free Power"))
    for e in M.LEASE:
        aw.put(e, "off")
    aw.put(M.TEL, "on")
    aw.advance(1)
    if aw.notifications:
        bad.append("A4: the notice stood after the dongle was back")
    # A4s: the drop in ONE event loop turn, telemetry first (lab: create at +315.858 s wall) and telemetry last (lab, old text: NONE)
    for name, order in (("A4s telemetry first", TEL_FIRST), ("A4s telemetry last", LAB_ORDER)):
        aw = lease_world(text)
        t0 = aw.w.t
        aw.lose(order)
        one_notice_at_300(aw, t0, name, bad, title=_title("Free Power"))
        flags_back(aw)
        aw.put(M.TEL, "on")
        aw.advance(1)
        if aw.notifications:
            bad.append(f"{name}: the notice stood after the dongle was back")
    # A8 and A8s: a 3 s reconnect during a lease, flags first (REST, and one event loop turn): no notice, the return runs the clear automation
    for name, gap in (("A8 REST", REST_GAP), ("A8s one turn", 0.0)):
        aw = lease_world(text)
        aw.lose(LAB_ORDER, gap=gap)
        aw.advance(3)
        flags_back(aw)
        aw.put(M.TEL, "on")
        aw.advance(1)
        if running(aw) or not aw.ha.automations[1].fired:
            bad.append(f"{name}: run still going {running(aw)} or the clear automation did not run")
        aw.advance(3600)
        if aw.creates() or aw.notifications:
            bad.append(f"{name}: a notice for a 3 s reconnect")
    return bad


def sc_back(text: str) -> list:
    """The parts of the rule `dongle back = telemetry on AND no lease flag unavailable or unknown`, and the unchanged end of the wait (telemetry not on and the lease not reported over)."""
    bad = []
    # (a) the lease flags report again BEFORE telemetry, telemetry returns later: the wait goes on until telemetry is on, then ends; nothing is raised
    aw = lease_world(text)
    aw.lose(TEL_LAST)
    aw.advance(100)
    flags_back(aw)
    aw.advance(50)
    if not running(aw):
        bad.append("(a) the wait ended when the flags returned and telemetry had not")
    aw.put(M.TEL, "on")
    aw.advance(1)
    if running(aw):
        bad.append("(a) the wait did not end when the dongle was back")
    aw.advance(3600)
    if aw.creates():
        bad.append("(a) a flag that returned before telemetry raised a notice")
    # (b) the flags return, telemetry never does: the notice at 5 minutes from the first trigger
    aw = lease_world(text)
    t0 = aw.w.t
    aw.lose(TEL_LAST)
    aw.advance(100)
    flags_back(aw)
    one_notice_at_300(aw, t0, "(b) flags back, telemetry not", bad, title=_title("Free Power"))
    # (c) telemetry returns BEFORE the flags: the wait goes on until the last flag reports, then ends
    aw = lease_world(text)
    aw.lose(TEL_LAST)
    aw.advance(100)
    aw.put(M.TEL, "on")
    aw.advance(50)
    if not running(aw):
        bad.append("(c) the wait ended when telemetry returned and the flags had not")
    aw.advance(50)
    flags_back(aw)
    aw.advance(1)
    if running(aw):
        bad.append("(c) the wait did not end when the last flag reported")
    aw.advance(3600)
    if aw.creates():
        bad.append("(c) telemetry before the flags raised a notice")
    # (d) telemetry returns and ONE flag stays unavailable: the wait lasts the 5 minutes, then NOTHING is raised (telemetry reads on: not lost); a stale notice that nothing dismisses is the harm
    aw = lease_world(text)
    aw.lose(TEL_LAST)
    aw.advance(100)
    aw.put(M.TEL, "on")
    for eid, st in LEASE_STATES.items():
        if eid != M.FP_SNAP:
            aw.put(eid, st)
    aw.advance(100)
    if not running(aw):
        bad.append("(d) the wait ended while one flag was still unavailable")
    aw.advance(99.8)
    if aw.creates():
        bad.append("(d) a notice before 5 minutes")
    aw.advance(1.2)
    if running(aw) or aw.creates() or aw.notifications:
        bad.append(f"(d) at 5 minutes: running {running(aw)}, creates {aw.creates()}: telemetry reads on, nothing is lost")
    # (e) a LONE lease flag unavailable, telemetry on: the wait is open until it returns (at +60 s here) or the 5 minutes end (nothing raised)
    aw = lease_world(text)
    aw.put(M.FP, "unavailable")
    aw.advance(59)
    if not running(aw):
        bad.append("(e) the wait ended while the lone flag was unavailable")
    aw.put(M.FP, "on")
    aw.advance(1)
    if running(aw):
        bad.append("(e) the wait did not end when the lone flag returned")
    aw = lease_world(text)
    aw.put(M.FP, "unavailable")
    aw.advance(301)
    if running(aw) or aw.creates():
        bad.append(f"(e) a lone flag that stays unavailable with telemetry on: running {running(aw)}, creates {aw.creates()}")
    # (f) a partial drop: the two flags that read on go unavailable, telemetry stays on: nothing; and if telemetry drops later, ONE notice 300 s after the FIRST trigger
    aw = lease_world(text)
    aw.lose((M.FP, M.FP_SNAP))
    aw.advance(3600)
    if aw.creates():
        bad.append("(f) a partial drop with telemetry on raised a notice")
    aw = lease_world(text)
    t0 = aw.w.t
    aw.lose((M.FP, M.FP_SNAP))
    aw.advance(100)
    aw.put(M.TEL, "off")
    one_notice_at_300(aw, t0, "(f) partial drop, telemetry off at +100 s", bad, title=_title("Free Power"))
    # (g) mixed orders: a flag, telemetry, the rest; a flag that reads off first, then the one that reads on; telemetry between the two Free Power flags
    for order in ((M.FP_SNAP, M.TEL, M.FP, M.FP_OP, M.DG, M.DG_OP, M.DG_SNAP), (M.DG, M.DG_OP, M.TEL, M.DG_SNAP, M.FP_OP, M.FP, M.FP_SNAP),
                  (M.FP_OP, M.FP, M.TEL, M.FP_SNAP, M.DG_SNAP, M.DG_OP, M.DG)):
        for gap in (0.0, REST_GAP):
            aw = lease_world(text)
            t0 = aw.w.t
            aw.lose(order, gap=gap)
            one_notice_at_300(aw, t0, f"(g) mixed order {[e[-12:] for e in order[:3]]} gap {gap}", bad, title=_title("Free Power"))
    # (h) the dongle comes back with every lease flag reading off while telemetry is still gone: the lease is reported over, the wait ends, nothing
    aw = lease_world(text)
    aw.lose(TEL_LAST)
    aw.advance(100)
    for e in M.LEASE:
        aw.put(e, "off")
    aw.advance(1)
    if running(aw):
        bad.append("(h) the wait did not end when all six flags reported off")
    aw.advance(3600)
    if aw.creates():
        bad.append("(h) a lease reported over after a drop raised a notice")
    # (i) a flag reading UNKNOWN is not back either: telemetry returns at +100 s with one flag unknown, telemetry goes off again at +150 s: the first run is still counting
    #     (a second trigger does not restart it), so the notice comes at 300 s, not at 450 s
    aw = lease_world(text)
    aw.lose(TEL_LAST)
    aw.advance(100)
    aw.put(M.TEL, "on")
    for eid, st in LEASE_STATES.items():
        aw.put(eid, "unknown" if eid == M.FP_SNAP else st)
    aw.advance(50)
    if not running(aw):
        bad.append("(i) the wait ended while a flag read unknown")
    aw.put(M.TEL, "off")
    aw.advance(149.9)
    if aw.creates():
        bad.append("(i) a notice before 300 s")
    aw.advance(1.2)
    if aw.creates() != 1:
        bad.append(f"(i) with a flag unknown the notice is at 300 s from the first trigger: {aw.creates()} creates at 301 s")
    # (j) no lease at all, flags first, whatever the order: nothing
    for order in (LAB_ORDER, TEL_LAST, TEL_FIRST):
        aw = M.AlertWorld(text)
        aw.lose(order, gap=REST_GAP)
        aw.advance(3600)
        if aw.creates():
            bad.append("(j) a dongle drop with no lease raised a notice")
    return bad


def sc_reload(text: str) -> list:
    """C20-L02, MEASURED (lab run A7): an automation reload does not stop a countdown in progress. The model's reload changes nothing; this case keeps the package header, the model and the lab
    from drifting apart again (it also shows the package has no trigger of its own on a reload)."""
    bad = []
    aw = lease_world(text)
    ha0 = aw.ha
    t0 = aw.w.t
    aw.put(M.TEL, "off")
    aw.advance(115)
    aw.reload_automations()
    if aw.ha is not ha0 or not running(aw):
        bad.append("a reload replaced the instance or stopped the countdown")
    aw.advance(184.8)
    if aw.creates():
        bad.append("a notice before 5 minutes after a reload")
    aw.advance(0.4)
    if create_times(aw, t0) != [300.0] or list(aw.notifications) != [NOTE]:
        bad.append(f"after a reload at +115 s the creates are {create_times(aw, t0)}")
    aw.reload_automations()
    aw.advance(7200)
    if aw.creates() != 1 or list(aw.notifications) != [NOTE]:
        bad.append("a reload with the notice standing changed it")
    aw = lease_world(text)
    aw.reload_automations()
    aw.advance(30)
    if aw.creates() or aw.ha.automations[0].fired:
        bad.append("a reload with no loss raised or started something")
    aw.lose(LAB_ORDER)
    aw.advance(301)
    if aw.creates() != 1:
        bad.append("a loss after a reload was not announced")
    return bad


def sc_never(text: str) -> list:
    bad = []
    # no lease at all: nothing, whatever the dongle does
    for kw in (dict(fp="off", dg="off"),):
        aw = M.AlertWorld(text, **kw)
        aw.lose()
        aw.advance(3600)
        aw.back({TEL: "on", FP: "off", DG: "off"})
        aw.put(TEL, "off")
        aw.advance(3600)
        if aw.creates():
            bad.append("a dongle loss with no lease raised a notice")
    # unavailable and unknown at the start, then everything returns on: an unavailable-to-on transition creates nothing
    for first in ("unavailable", "unknown"):
        aw = M.AlertWorld(text, fp=first, dg=first, tel=first)
        aw.put(TEL, "on")
        aw.put(FP, "on")
        aw.put(DG, "on")
        aw.advance(7200)
        if aw.creates():
            bad.append(f"entities that were {first} and returned on raised a notice")
        aw.put(TEL, "off")
        aw.advance(301)
        if aw.creates() != 1:
            bad.append(f"a real loss after a {first} start raised {aw.creates()} notices")
    # the lease flag was unknown, then unavailable: not a change from a reading
    aw = M.AlertWorld(text, fp="unknown", dg="unknown", tel="unknown")
    aw.put(FP, "unavailable")
    aw.put(TEL, "unavailable")
    aw.advance(7200)
    if aw.creates():
        bad.append("unknown to unavailable raised a notice")
    # a lease flag that reads off and then goes unavailable
    aw = M.AlertWorld(text, fp="off", dg="off")
    aw.lose()
    aw.advance(7200)
    if aw.creates():
        bad.append("off to unavailable raised a notice")
    # an entity that did not exist before
    aw = M.AlertWorld(text, present=())
    aw.put(FP, "unavailable")
    aw.put(TEL, "unavailable")
    aw.advance(7200)
    if aw.creates():
        bad.append("an entity that did not exist raised a notice")
    # a telemetry flag that was already off (or unknown) when the countdown could have started: not a change from on, and a violation that stands is not acted on
    for first in ("off", "unknown"):
        aw = M.AlertWorld(text, fp="on", tel=first)
        aw.put(TEL, "unavailable")
        aw.advance(7200)
        if aw.creates():
            bad.append(f"a telemetry flag that was {first} and went unavailable raised a notice")
    # a restart with the dongle healthy, and with a lease on: the entities read unavailable, then return on
    aw = M.AlertWorld(text, fp="on")
    aw.advance(100)
    aw.restart()
    aw.advance(30)
    aw.back({TEL: "on", FP: "on", DG: "off"})
    aw.advance(7200)
    if aw.creates():
        bad.append("a restart with a lease running raised a notice")
    # a countdown in progress dies with a restart (an automation reload does NOT stop it: C20-L02, MEASURED in the lab, run A7; see sc_reload)
    aw = M.AlertWorld(text, fp="on")
    aw.lose()
    aw.advance(100)
    aw.restart()
    aw.advance(7200)
    if aw.creates():
        bad.append("a countdown survived a restart")
    # a dongle lost while Home Assistant restarts is NOT announced (the stated limit)
    aw = M.AlertWorld(text, fp="on")
    aw.restart()
    aw.advance(7200)
    if aw.creates():
        bad.append("a notice appeared with no change from on after a restart")
    return bad


def sc_sweep(text: str) -> list:
    """Every input one at a time: each of the seven flags, from every state it can have to every state it can go to (a missing entity, unavailable, unknown, empty, on, off, junk):
    the notification is created exactly for the one transition each trigger is written for and never for another. The first state is the world's own at its start (no trigger fires
    for it), the second is one change."""
    bad = []
    states = [None, "unavailable", "unknown", "", "on", "off", "garbage"]
    # each lease flag, the others reading off, the telemetry flag standing off (so that the dongle is not back): the notification only for on -> unavailable
    for lease in M.LEASE:
        for first in states:
            for second in states:
                present = tuple(e for e in M.ALL if e != lease or first is not None)
                aw = M.AlertWorld(text, tel="off", present=present, extra={lease: first if first is not None else "off"})
                if second is None:
                    aw.w.states.pop(lease, None)
                else:
                    aw.put(lease, second)
                aw.advance(301)
                want = first == "on" and second == "unavailable"
                if bool(aw.creates()) != want:
                    bad.append(f"{lease[-30:]} {first!r} -> {second!r}: {aw.creates()} notices, wanted {int(want)}")
    # the telemetry flag, with each lease flag in turn standing on: the notification only for on -> off and on -> unavailable
    for lease in M.LEASE:
        for first in states:
            for second in states:
                present = tuple(e for e in M.ALL if e != M.TEL or first is not None)
                aw = M.AlertWorld(text, tel=first if first is not None else "on", present=present, extra={lease: "on"})
                if second is None:
                    aw.w.states.pop(M.TEL, None)
                else:
                    aw.put(M.TEL, second)
                aw.advance(301)
                want = first == "on" and second in ("off", "unavailable")
                if bool(aw.creates()) != want:
                    bad.append(f"telemetry {first!r} -> {second!r} with {lease[-26:]} on: {aw.creates()} notices, wanted {int(want)}")
    # and with every lease flag junk, missing or off while the telemetry goes off: only a lease reading on counts
    for lease_state in (None, "unavailable", "unknown", "", "off", "garbage"):
        extra = {e: ("off" if lease_state is None else lease_state) for e in M.LEASE}
        aw = M.AlertWorld(text, tel="on", extra=extra, present=tuple(e for e in M.ALL if e not in M.LEASE or lease_state is not None))
        aw.put(M.TEL, "off")
        aw.advance(301)
        if aw.creates():
            bad.append(f"telemetry off with the lease flags {lease_state!r}: {aw.creates()} notices")
    return bad


def sc_vocabulary(text: str) -> list:
    bad = []
    aw = M.AlertWorld(text, fp="on", dg="on")
    n0, h0 = len(aw.w.service_log), len(aw.w.history)
    aw.lose()
    aw.advance(400)
    aw.back({TEL: "on", FP: "on", DG: "on"})
    aw.advance(10)
    aw.put(TEL, "off")
    aw.advance(400)
    aw.put(TEL, "on")
    aw.advance(10)
    calls = aw.services(n0)
    if {s for s, _e, _d in calls} != {"persistent_notification.create", "persistent_notification.dismiss"} or any(d.get("notification_id") != NOTE for _s, _e, d in calls):
        bad.append(f"services {[(s, d.get('notification_id')) for s, _e, d in calls]}")
    touched = {e for _t, e, _s in aw.w.history[h0:]}
    if touched - set(M.ALL):
        bad.append(f"states written beyond the seven flags: {sorted(touched - set(M.ALL))}")
    return bad


BATTERY = [("static", lambda t: static_problems(t)), ("orders", sc_orders), ("orders_rest", sc_orders_rest), ("dropfirst", sc_dropfirst), ("lab", sc_lab), ("back", sc_back),
           ("reload", sc_reload), ("halfway", sc_halfway), ("titles", sc_titles), ("text", sc_text), ("telemetry", sc_telemetry), ("window", sc_window),
           ("return", sc_return), ("clear", sc_clear), ("never", sc_never), ("sweep", sc_sweep), ("vocabulary", sc_vocabulary)]


def battery(text: str, kill: bool = False, prefer: str | None = None, info: dict | None = None, modes: tuple = (True, False)) -> list:
    """Every scenario in each start mode of the model (INLINE first, the real core's, then the first model's); with `kill` it returns at the first problem, so a mutant is caught when either
    mode catches it. The static section does not depend on the mode and runs once."""
    found = []
    for k, inline in enumerate(modes):
        with M.inline_mode(inline):
            for name, fn in sorted(BATTERY, key=lambda b: 0 if b[0] == prefer else 1):
                if name == "static" and k:
                    continue
                try:
                    probs = fn(text)
                except Exception as exc:  # noqa: BLE001 - a mutant that breaks the model is caught
                    probs = [f"{type(exc).__name__}: {str(exc)[:100]}"]
                if probs:
                    found += [f"[{name}{'' if inline else '/batch'}] {p}" for p in probs]
                    if info is not None:
                        info["section"] = name
                    if kill:
                        return found
    return found


# ===========================================================================================================================
print("[0] static: the file, its vocabulary, its reads, its words")
# ===========================================================================================================================
check("the package parses and satisfies every static rule (two automations, the notification vocabulary, the three reads, the words, hygiene, the header)", static_problems(PKG_TEXT) == [],
      str(static_problems(PKG_TEXT)[:3]))
check("the static rules are live: each flags an injected breach",
      all(static_problems(m) for m in (PKG_TEXT + "\n# 203.0.113.5\n", PKG_TEXT.replace("persistent_notification.dismiss", "button.press"), PKG_TEXT + "\t",
                                       PKG_TEXT.replace("binary_sensor.ecco_clock_dongle_telemetry_online\n        to: \"on\"", "sensor.ecco_clock_dongle_ecco_battery_shutdown\n        to: \"on\""),
                                       PKG_TEXT.replace("NO FIRMWARE GUARD MAY BE RUNNING", "a guard may be running"), PKG_TEXT.replace("notification_id: ecco_dongle_lost_in_lease", "notification_id: other", 1))))
FW_IDS = firmware_ids()
check("the seven dongle entities it reads (the six lease flags and Telemetry Online) exist in the firmware (ids derived from the firmware's own names)", set(M.ALL) <= FW_IDS, str(sorted(set(M.ALL) - FW_IDS)))
_fp_commit = re.search(r"if \(data_committed && marker_committed\) \{\s+id\(free_power_snapshot_valid\) = true;", FW_TEXT)
_fp_active = re.search(r"if \(ok\) \{\s+id\(free_power_active_persisted\) = true;", FW_TEXT)
_dg_commit = re.search(r"if \(data_committed && marker_committed\) \{\s+id\(dump_snapshot_valid\) = true;", FW_TEXT)
_dg_active = re.search(r"if \(ok\) \{\s+id\(dump_active_persisted\) = true;", FW_TEXT)
check("F6, pinned to the firmware: the snapshot is committed (Snapshot Valid true) BEFORE the first write and the Active flag is set only after a verified start (`if (ok)`), for Free Power and for Dump to Grid, so a start that fails "
      "half-way leaves Snapshot Valid and Operation In Progress on with Active off; the three flags of each lease are the firmware's own entities",
      all(m is not None for m in (_fp_commit, _fp_active, _dg_commit, _dg_active)) and _fp_commit.start() < _fp_active.start() and _dg_commit.start() < _dg_active.start()
      and 'name: "Free Power Operation In Progress"' in FW_TEXT and 'name: "Free Power Snapshot Valid"' in FW_TEXT and 'name: "Dump to Grid Operation In Progress"' in FW_TEXT
      and 'name: "Dump to Grid Snapshot Valid"' in FW_TEXT and "id(free_power_operation_in_progress) = true;" in FW_TEXT and "id(dump_operation_in_progress) = true;" in FW_TEXT)
check("the firmware facts the alert relies on, pinned: the telemetry flag is published false on every failed read and true after a good one, the two lease flags exist, and a restore at boot ends an open lease",
      'name: "Telemetry Online"' in FW_TEXT and FW_TEXT.count("id(telemetry_online).publish_state(false);") >= 5 and "id(telemetry_online).publish_state(true);" in FW_TEXT
      and 'name: "Free Power Active"' in FW_TEXT and 'name: "Dump to Grid Active"' in FW_TEXT)
class _TagTolerantLoader(UniqueKeyLoader):
    pass


_TagTolerantLoader.add_multi_constructor("!", lambda loader, suffix, node: loader.construct_scalar(node) if isinstance(node, yaml.ScalarNode) else None)   # !secret and the like


def defined_ids(path_or_text) -> tuple:
    """(entity ids, unique_ids, automation ids) a package defines."""
    text = path_or_text.read_text(encoding="utf-8") if isinstance(path_or_text, Path) else path_or_text
    d = yaml.load(text, Loader=_TagTolerantLoader) or {}
    ents, uids = set(), set()
    for dom in ("input_boolean", "input_datetime", "input_number", "input_text", "input_select", "script", "counter", "timer"):
        for k in d.get(dom) or {}:
            ents.add(f"{dom}.{k}")
    for blk in d.get("template") or []:
        for kind in ("sensor", "binary_sensor"):
            for it in blk.get(kind) or []:
                if isinstance(it, dict) and it.get("name"):
                    ents.add(f"{kind}.{slug(it['name'])}")
                    if it.get("unique_id"):
                        uids.add(it["unique_id"])
    autos = {a["id"] for a in d.get("automation") or [] if isinstance(a, dict) and a.get("id")}
    return ents, uids, autos


_mine = defined_ids(PKG_TEXT)
_clash = []
for _p in sorted(PKGS.glob("*.yaml")):
    if _p.name == Path(PKG_REL).name:
        continue
    try:
        _theirs = defined_ids(_p)
    except Exception as exc:  # noqa: BLE001
        _clash.append(f"{_p.name}: {exc}")
        continue
    for _a, _b, _what in zip(_mine, _theirs, ("entity", "unique_id", "automation id")):
        if _a & _b:
            _clash.append(f"{_p.name}: {_what} {sorted(_a & _b)[:2]}")
check(f"every id the package defines ({sum(len(x) for x in _mine)}: entities, unique_ids, automation ids) is defined in no other package of the repository ({len(list(PKGS.glob('*.yaml'))) - 1} others)",
      _clash == [] and sum(len(x) for x in _mine) >= 2, str(_clash[:3]))

_stale = re.search(r'ecco_dump_soc_stale_ms: "(\d+)"', FW_TEXT)
_reboot = re.search(r'ecco_' r'failback_shadow_assumed_reboot_timeout_ms: "(\d+)"', FW_TEXT)
# r1fw1 (integration part B): the R1 reboot policy replaced ESPHome's default 15 minute restart: api and wifi reboot_timeout are 0s and the quiescent reboot supervisor of the 1 s R1 tick restarts a
# dongle with no Home Assistant client only after 900 s (kRebootLossMs) and only when nothing is owed. The two bounds (90 s and 900 s) and the 5 minutes between them are unchanged.
_R1_HDR = (ROOT / "firmware" / "include" / "ecco_r1_runtime.h").read_text(encoding="utf-8")
_kr = re.search(r"constexpr uint32_t kRebootLossMs = (\d+);", _R1_HDR)
check("the 5 minutes sit between the firmware's two bounds, both pinned: a Dump lease ends (fail closed) when its SOC telemetry is older than 90 s, and the R1 reboot supervisor restarts a dongle with no "
      "Home Assistant client only after 900 s and only when nothing is owed (ESPHome's own 15 minute timer is off; the firmware models the assumed timeout as 900000 ms)",
      _stale is not None and _reboot is not None and _kr is not None and int(_stale.group(1)) == 90000 and int(_reboot.group(1)) == 900000 and int(_kr.group(1)) == 900000
      and int(_stale.group(1)) < 5 * 60 * 1000 < int(_reboot.group(1)) and "Reboot policy (R1, contract 4.5): this api: block no longer relies on" in FW_TEXT
      and FW_TEXT.count("reboot_timeout: 0s") >= 2 and "(fail closed)" in FW_TEXT and 'timeout: "00:05:00"' in PKG_TEXT)
site = render.parse_site({"schema": "ecco-site/1", "device_slug": "site_dongle"})
slug_spots = [m.start() for m in re.finditer(DONGLE, PKG_TEXT)]
try:
    rendered, counts = render.render_text(PKG_REL, PKG_TEXT, site, render.firmware_actions(ROOT))
except render.RenderError as exc:
    rendered, counts = "", {"error": str(exc)[:120]}
check("the default device slug appears only as dongle entity ids (the site renderer's exact rules): the renderer rewrites every one of them for another device slug and leaves none behind",
      counts == {"entity": len(slug_spots)} and len(slug_spots) >= 6 and DONGLE not in rendered and "binary_sensor.site_dongle_telemetry_online" in rendered, str(counts))
man = yaml.safe_load(MANIFEST_TEXT)
stanza = [p for p in man["home_assistant_packages"] if p["source"] == PKG_REL]
check("the deployment manifest lists the package exactly once, to /config/packages, by ssh_file_copy, with restart_required false (an automation reload installs it; the pin-chain entry rrb1 pins the stanza)",
      stanza == [{"source": PKG_REL, "destination": "/config/packages/ecco_dongle_lost_alert.yaml", "method": "ssh_file_copy", "restart_required": False}], str(stanza))
README = re.sub(r"\s+", " ", (PKGS / "README.md").read_text(encoding="utf-8"))
CHANGELOG = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
BULLET = next((ln for ln in CHANGELOG.splitlines() if "ecco_dongle_lost_alert.yaml" in ln), "")
check("the packages README has a Dongle lost during a lease section (the two automations, the fixed id, the 5 minutes with their reasons, the change-from-on rule, the manual fallback, the install reload) and the CHANGELOG has one "
      "bullet that says read-only, offline, nothing installed and that no firmware guard may be running",
      all(s in README for s in ("## Dongle lost during a lease", "ecco_dongle_lost_alert", "ecco_dongle_lost_alert_clear", "ecco_dongle_lost_in_lease", "5 minutes", "no firmware guard may be running", "Zero Export",
                                "15 minutes", "90 second", "a change FROM `on`", "reload the Automations", "persistent_notification.create", "half-way", "Operation In Progress", "Snapshot Valid"))
      and all(s in BULLET for s in ("read-only", "nothing installed", "no firmware guard may be running", "5 minutes", "change from `on`", "Automations", "half-way")), BULLET[:80])
check("D-10 (P95R2-1): the packages README and the CHANGELOG bullet carry the owner decision of 26 Dec evening: System1 puts the normal setting back and is not an export-off switch, and the Grid box and the SOC target are named separately; the first-draft words are gone",
      all(s in README for s in ("not an export-off switch", "the Grid box and the SOC target", "Grid box NOT ticked AND an SOC target of 0 percent")) and all(s in BULLET for s in ("not an export-off switch", "Grid box ticked AND an SOC target of 100 percent"))
      and "only the night charge row has Grid ticked" not in README and "only the night charge row has Grid ticked" not in CHANGELOG, BULLET[:80])
check("the package, the model and this suite are ASCII with LF line ends", b"\r" not in PKG_RAW and all(ord(c) < 128 for c in PKG_TEXT)
      and b"\r" not in (HERE / "_dongle_lost_alert_sim.py").read_bytes() and b"\r" not in Path(__file__).read_bytes())
aw0 = M.AlertWorld(PKG_TEXT, present=())
aw0.put(FP, "unavailable")
aw0.advance(1)
aw1 = M.AlertWorld(PKG_TEXT, fp="on")
aw1.put(FP, "unavailable")
aw1.advance(1)
check("the model's own control: a state trigger for an entity that did not exist carries from_state none (Home Assistant's) and starts no countdown, a change from on does",
      aw0.ha.automations[0].fired == [] and len(aw1.ha.automations[0].fired) == 1)

# ===========================================================================================================================
print("[1a] the model: how a run starts, and the legacy text against the lab (C20-L01)")
# ===========================================================================================================================
LEGACY = legacy_text(PKG_TEXT)


def canon(text: str) -> str:
    return json.dumps(yaml.safe_load(text), sort_keys=True, separators=(",", ":"))


def drop_facts(text: str, order: tuple, inline: bool, gap: float = 0.0) -> dict:
    """The lab's lease, ONE drop in `order`: when the alert's runs started (seconds after the first write), whether the last one had ended at once, the creates in the next hour."""
    aw = lease_world(text, inline=inline)
    t0 = aw.w.t
    aw.lose(order, gap=gap)
    started = [round(t - t0, 3) for t, _tid in aw.ha.automations[0].fired]
    ended_at_once = not running(aw)
    aw.advance(3600)
    return {"started": started, "ended_at_once": ended_at_once, "creates": create_times(aw, t0), "standing": list(aw.notifications)}


def _one_at_300(f: dict, started: list | None = None) -> bool:
    return len(f["creates"]) == 1 and 300.0 <= f["creates"][0] <= 300.02 and f["standing"] == [NOTE] and not f["ended_at_once"] and (started is None or f["started"] == started)


check(f"the legacy text (the wait ended when telemetry read on) is rebuilt from this file and parses to EXACTLY the data of the file of tip 20b1f3a (sha256 {LEGACY_FILE_SHA256[:8]}, canonical "
      "parse pinned): only comment lines differ; the new package parses to something else",
      hashlib.sha256(canon(LEGACY).encode("utf-8")).hexdigest() == LEGACY_DATA_SHA256 and canon(PKG_TEXT) != canon(LEGACY) and LEGACY != PKG_TEXT)
_lab_one = drop_facts(LEGACY, LAB_ORDER, True)
_lab_rest = drop_facts(LEGACY, LAB_ORDER, True, REST_GAP)
_lab_tel = drop_facts(LEGACY, TEL_FIRST, True)
check("INLINE start reproduces the lab for the legacy text, the lab's order (Dump flags, Free Power flags, telemetry last) in ONE event loop turn (A4s flags first: two runs started on the two lease "
      "flags that had read on, 23:21:01.313 and .314, and ended at once; telemetry started none; NO notice, the list empty): two runs at the same instant, both ended, no create",
      _lab_one == {"started": [0.0, 0.0], "ended_at_once": True, "creates": [], "standing": []}, str(_lab_one))
check("INLINE start reproduces the lab for the legacy text, REST-staggered (A4: two runs started 22:51:45.707 and .711, 4 ms apart, ended at once, telemetry at .714 started none, NO notice)",
      _lab_rest == {"started": [0.006, 0.01], "ended_at_once": True, "creates": [], "standing": []}, str(_lab_rest))
check("INLINE start reproduces the lab for the legacy text, telemetry FIRST (A4s telemetry first, A1: ONE notice, lab +315.858 s and +314.685 s on a lab clock 4.9 percent slow, a 300 s timer): one run, one create at 300 s",
      _one_at_300(_lab_tel, [0.0]), str(_lab_tel))
_old_one = drop_facts(LEGACY, LAB_ORDER, False)
_old_rest = drop_facts(LEGACY, LAB_ORDER, False, REST_GAP)
check("the first model, kept as it was (the writes of a drop with no clock between them are settled before any run looks): the legacy text shows ONE notice at 300 s in the lab's order, which the real "
      "core does not (the lab: none; the model differed, C20-L01); with the clock running between the writes it is silent as the lab was",
      _one_at_300(_old_one, [0.0]) and _old_rest["creates"] == [] and _old_rest["started"] == [0.006, 0.01], f"{_old_one} {_old_rest}")
def reconnect_facts(text: str, inline: bool, gap: float) -> dict:
    """A8 / A8s: a 3 s reconnect during the lab's lease, the flags first; the flags report again, then telemetry."""
    aw = lease_world(text, inline=inline)
    aw.lose(LAB_ORDER, gap=gap)
    aw.advance(3)
    flags_back(aw)
    aw.put(M.TEL, "on")
    aw.advance(1)
    ended = not running(aw)
    aw.advance(3600)
    return {"ended": ended, "creates": aw.creates(), "standing": list(aw.notifications)}


check("A8 and A8s (a 3 s reconnect during a lease, flags first, REST and one event loop turn) give no notice with the legacy text AND with the new package, in both start modes (the lab: two runs "
      "ended at once, nothing created); the new package's run ends at the return",
      all(reconnect_facts(txt, inl, g) == {"ended": True, "creates": 0, "standing": []} for txt in (LEGACY, PKG_TEXT) for inl in (True, False) for g in (0.0, REST_GAP)))
_new_facts = {(inl, order_name, gap): drop_facts(PKG_TEXT, order, inl, gap) for inl in (True, False) for order_name, order in (("lab order", LAB_ORDER), ("telemetry first", TEL_FIRST),
                                                                                                                             ("telemetry in the middle", M.LEASE[:3] + (M.TEL,) + M.LEASE[3:]))
                                                                  for gap in (0.0, REST_GAP)}
check("the NEW package gives ONE notice at 300 s for the lab's drop in every order and both start modes (flags first, telemetry first, telemetry in the middle; one event loop turn and REST-staggered): "
      "the first run waits, later triggers are dropped (mode single)", all(_one_at_300(f) and len(f["started"]) == 1 for f in _new_facts.values()), str([k for k, f in _new_facts.items() if not _one_at_300(f)][:3]))
with M.inline_mode(True):
    _legacy_found = sc_lab(LEGACY) + sc_dropfirst(LEGACY) + sc_orders_rest(LEGACY)
with M.inline_mode(False):
    _legacy_batch_orders = sc_orders(LEGACY)
check("the suite KILLS the legacy text: in the inline mode the lab cases, each lease flag dropping first and the REST-staggered orders find the missing notice; the one-turn orders of the first model "
      "(batch mode) alone do not, which is why the inline mode exists", len(_legacy_found) >= 6 and _legacy_batch_orders == [], f"{len(_legacy_found)} problems, batch orders {_legacy_batch_orders[:1]}")

# ===========================================================================================================================
print("[1] to [3] scenarios, never, vocabulary")
# ===========================================================================================================================
for name, fn in BATTERY[1:]:
    probs = []
    for _inline in (True, False):
        with M.inline_mode(_inline):
            probs += [f"{'inline' if _inline else 'batch'}: {p}" for p in fn(PKG_TEXT)]
    check({"orders_rest": "C20-L01: the same orders and shuffles with the writes REST-staggered (the clock runs 2 ms after each write, the lab's A4): ONE notification at 5 minutes in every order",
           "dropfirst": "C20-L01: each of the six lease flags that reads on dropping FIRST (telemetry last, second or in the middle; one event loop turn and REST-staggered): ONE notification at 300 s with the right title",
           "lab": "the cases of the L3 lab run on a real core, with its figures: A1 (one notice, no repeat, dismissed), A2 (no lease: the alert does not even start), A3 (return inside 5 minutes), A4 and A4s "
                  "(the dongle vanishes, telemetry last and first: ONE notice), A5 (lease reported over), A7 (a reload does not stop the countdown), A8 and A8s (a 3 s reconnect: nothing)",
           "back": "the rule 'dongle back = telemetry on AND no lease flag unavailable or unknown': a flag back before telemetry, telemetry before the flags, one flag stuck unavailable with telemetry on (nothing: "
                   "telemetry reads on), a lone flag, a partial drop, mixed orders, all six reported off, a flag unknown (the countdown is the first trigger's), no lease at all",
           "reload": "C20-L02: an automation reload does not stop a countdown (the notice at 300 s from the trigger), is harmless with a notice standing and with no loss",
           "orders": "a Free Power or a Dump lease lost, the dongle's entities going unavailable in each of the six orders of the Active and telemetry flags (the four other lease flags first, last or untouched) and 24 shuffles of all seven: nothing before 5 minutes, exactly one notification after with the right title, never a second while it stands",
           "halfway": "F6: a start that failed half-way (snapshot valid and operation in progress with the Active flag off), a restore owed, an operation alone, for each lease: the dongle lost or its telemetry off is announced at 5 minutes; a return, a lease reported over, or one flag unavailable with telemetry on is not",
           "titles": "the notice names the lease family of the flag that reads on, for each of the six flags and each trigger, and both when one flag of each family reads on (nine pairs); a Dump-only lease is not called Free Power",
           "return": "F9: the dongle returns inside the window with telemetry off, unknown, unavailable or empty and a lease flag on: the notice still comes; every lease flag off ends it; telemetry unknown or off at the end of the wait is not 'back'",
           "clear": "F9: the notice stands until the telemetry flag reads on: a lease flag returning first, a telemetry change to off, unavailable or unknown dismisses nothing; a dismissal with no notice creates nothing",
           "text": "the notification names the leases (both here), says NO FIRMWARE GUARD MAY BE RUNNING, the manual fallback (the System1 tab for a Dump and the System2 tab for Free Power of the inverter, with the final wording), the Stop SOC gap, the 15 minute self-restart, and that it clears itself",
           "telemetry": "a telemetry loss with the dongle alive or only the telemetry flag unavailable, with each lease on: the notice at 5 minutes; a return before it raises nothing and a return after it dismisses it",
           "window": "a return inside the window, a lease that ended meanwhile, a lease reported over, the other lease's off flag, a flap, a second trigger inside the countdown, a second loss after a dismissal, and the 299.9 s to 300.3 s boundary",
           "never": "no lease, an unavailable or unknown start, unknown to unavailable, off to unavailable, an entity that did not exist, a restart, a restart with a lease, a countdown killed by a restart, and a dongle lost "
                    "while Home Assistant restarts (the stated limit): none creates the notification",
           "sweep": "each of the seven flags from every state it can have to every state it can go to (a missing entity, unavailable, unknown, empty, on, off, junk), with each lease flag in turn standing on for the telemetry sweep: the notification exactly for the one transition each trigger is written for",
           "vocabulary": "over a whole session the only service calls are the notification create and dismiss, with the one fixed id, and only the seven dongle flags change state"}[name],
          probs == [], str(probs[:2]))

# ===========================================================================================================================
print("[4] mutation: in-memory mutants of the package, each caught")
# ===========================================================================================================================
_TRIG_DG = "          - binary_sensor.ecco_clock_dongle_dump_to_grid_active\n"
MUTANTS = [
    # --- the first version's mutants (anchors updated for the six lease flags) ---
    ("timeout: the wait is 5 seconds", "timeout: \"00:05:00\"", "timeout: \"00:00:05\""),
    ("timeout: the wait is 4 minutes 59 seconds", "timeout: \"00:05:00\"", "timeout: \"00:04:59\""),
    ("timeout: the wait is 5 minutes 1 second", "timeout: \"00:05:00\"", "timeout: \"00:05:01\""),
    ("timeout: the wait is 50 minutes", "timeout: \"00:05:00\"", "timeout: \"00:50:00\""),
    ("timeout: no continue on timeout", "continue_on_timeout: true", "continue_on_timeout: false"),
    ("trigger: the lease flag trigger fires on off", "        to: \"unavailable\"\n        id: lease_flag_lost", "        to: \"off\"\n        id: lease_flag_lost"),
    ("trigger: the Dump Active flag is not watched", _TRIG_DG, ""),
    ("trigger: the Free Power Active flag is not watched", "          - binary_sensor.ecco_clock_dongle_free_power_active\n          - binary_sensor.ecco_clock_dongle_free_power_operation_in_progress\n", "          - binary_sensor.ecco_clock_dongle_free_power_operation_in_progress\n"),
    ("trigger: the Free Power operation flag is not watched", "          - binary_sensor.ecco_clock_dongle_free_power_operation_in_progress\n          - binary_sensor.ecco_clock_dongle_free_power_snapshot_valid\n", "          - binary_sensor.ecco_clock_dongle_free_power_snapshot_valid\n"),
    ("trigger: the Free Power snapshot flag is not watched", "          - binary_sensor.ecco_clock_dongle_free_power_snapshot_valid\n          - binary_sensor.ecco_clock_dongle_dump_to_grid_active\n", "          - binary_sensor.ecco_clock_dongle_dump_to_grid_active\n"),
    ("trigger: the Dump operation flag is not watched", "          - binary_sensor.ecco_clock_dongle_dump_to_grid_operation_in_progress\n          - binary_sensor.ecco_clock_dongle_dump_to_grid_snapshot_valid\n", "          - binary_sensor.ecco_clock_dongle_dump_to_grid_snapshot_valid\n"),
    ("trigger: the Dump snapshot flag is not watched", "          - binary_sensor.ecco_clock_dongle_dump_to_grid_snapshot_valid\n        to:", "        to:"),
    ("trigger: the telemetry-off trigger is gone", "        to: \"off\"\n        id: telemetry_off", "        to: \"on\"\n        id: telemetry_off"),
    ("trigger: the telemetry-unavailable trigger is gone", "        to: \"unavailable\"\n        id: telemetry_gone", "        to: \"unknown\"\n        id: telemetry_gone"),
    ("from: a lease flag that read off counts", "{%- if trigger.id == 'lease_flag_lost' -%}{{ was == 'on' }}", "{%- if trigger.id == 'lease_flag_lost' -%}{{ was in ['on', 'off'] }}"),
    ("from: a lease flag that was unknown counts", "{%- if trigger.id == 'lease_flag_lost' -%}{{ was == 'on' }}", "{%- if trigger.id == 'lease_flag_lost' -%}{{ was != 'unavailable' }}"),
    ("from: a lease flag that did not exist counts", "{%- set was = trigger.from_state.state if trigger.from_state is not none else '' -%}", "{%- set was = trigger.from_state.state if trigger.from_state is not none else 'on' -%}"),
    ("from: the lease trigger is judged as a telemetry loss", "{%- if trigger.id == 'lease_flag_lost' -%}", "{%- if trigger.id == 'telemetry_off' -%}"),
    ("from: a telemetry loss counts without a lease", "{{ was == 'on' and (n.fp_on or n.dg_on) }}", "{{ was == 'on' }}"),
    ("from: a telemetry loss counts only with a Free Power lease", "{{ was == 'on' and (n.fp_on or n.dg_on) }}", "{{ was == 'on' and n.fp_on }}"),
    ("from: a telemetry loss counts only with a Dump lease", "{{ was == 'on' and (n.fp_on or n.dg_on) }}", "{{ was == 'on' and n.dg_on }}"),
    ("from: a telemetry flag that was off counts", "{{ was == 'on' and (n.fp_on or n.dg_on) }}", "{{ was != 'unavailable' and (n.fp_on or n.dg_on) }}"),
    ("wait: unavailable telemetry ends the wait", _WAIT_END, "{{ (not is_state('binary_sensor.ecco_clock_dongle_telemetry_online', 'off') and n.lost == 0) or n.off == 6 }}"),
    ("wait: either family reported off ends the wait", "or n.off == 6 }}", "or n.off >= 3 }}"),
    ("wait: five of six reported off ends the wait", "or n.off == 6 }}", "or n.off >= 5 }}"),
    ("wait: a return never ends the wait", _WAIT_END, "{{ (false and n.lost == 0) or n.off == 6 }}"),
    ("final: a return is not re-checked", "{{ not " + _TEL_ON + " and n.off != 6 }}", "{{ true and n.off != 6 }}"),
    ("final: a lease reported over is not re-checked", "{{ not " + _TEL_ON + " and n.off != 6 }}", "{{ not " + _TEL_ON + " and true }}"),
    ("mode: a new trigger restarts the count", "    mode: single\n    max_exceeded: silent\n    triggers:\n      - trigger: state\n        entity_id:\n          - binary_sensor.ecco_clock_dongle_free_power_active", "    mode: parallel\n    max_exceeded: silent\n    triggers:\n      - trigger: state\n        entity_id:\n          - binary_sensor.ecco_clock_dongle_free_power_active"),
    ("clear: the notice is dismissed when telemetry goes off", "        entity_id: binary_sensor.ecco_clock_dongle_telemetry_online\n        to: \"on\"\n    actions:", "        entity_id: binary_sensor.ecco_clock_dongle_telemetry_online\n        to: \"off\"\n    actions:"),
    ("clear: the dismissal names another id", "      - action: persistent_notification.dismiss\n        data:\n          notification_id: ecco_dongle_lost_in_lease", "      - action: persistent_notification.dismiss\n        data:\n          notification_id: ecco_dongle_lost_x"),
    ("create: the notification has another id", "          notification_id: ecco_dongle_lost_in_lease\n          title", "          notification_id: ecco_dongle_lost_x\n          title"),
    ("which: Free Power is named for a Dump", "trigger.entity_id in fpl", "trigger.entity_id in dgl"),
    ("which: both leases are not named", "{{ 'Free Power and Dump to Grid' if (a and b) else ('Free Power' if a else ('Dump to Grid' if b else 'Free Power or Dump to Grid')) }}", "{{ 'Free Power' if a else ('Dump to Grid' if b else 'Free Power or Dump to Grid') }}"),
    ("text: the guard warning is removed", "NO FIRMWARE GUARD MAY BE RUNNING", "a guard may be running"),
    ("text: the manual fallback is removed", "It should look like this: Zero Export ticked, Solar Export ticked,", "It should look like this: the usual boxes ticked,"),
    ("text: the notification sends the owner to the vendor app again", "What you can do, on the inverter: tap the gear icon, then SYSTEM MODE.", "What you can do: open the inverter's vendor app."),
    ("text: the notification names no place for the fallback", "tap the gear icon, then SYSTEM MODE", "go to the settings"),
    ("text: the warning about Limit to Load Only is removed (it would stop the battery feeding the house)", "Do not tick Limit to Load Only: it would stop the battery feeding the house.", "Tick every box."),
    ("text: the Free Power table is not named", "open the System2 tab.", "open the settings."),
    ("text (D-10): the System1 sentence loses that it is not an export-off switch", "solar export stays on, and it is not an export-off switch.", "solar export stays on."),
    ("text (D-10): the System1 sentence loses that solar export stays on", "solar export stays on, and it is not an export-off switch.", "it is not an export-off switch."),
    ("text (D-10): the System1 sentence goes back to stopping a forced export", "This puts your normal solar-export setting back: solar export stays on, and it is not an export-off switch.", "(this stops a forced export)"),
    ("text (D-10): the Grid box and the SOC target are mixed again (Grid ticked at 100 percent)", "has the Grid box ticked AND an SOC target of 100 percent;", "has Grid ticked at 100 percent;"),
    ("text (D-10): the SOC target of the other rows is not told", "every other row has the Grid box NOT ticked AND an SOC target of 0 percent.", "every other row has the Grid box NOT ticked."),
    ("text (D-10): the warning not to untick the Grid box of the night charge row is removed", "Do not untick the Grid box on the night charge row (it would switch off the cheap night charge) and leave its SOC target at 100.", "Untick every Grid box."),
    ("text: the Dump page is not named", "open the System1 tab.", "open the settings."),
    ("text: the box Limit to Load Only is told as ticked", "Limit to Load Only NOT ticked. Fix any box", "Limit to Load Only ticked. Fix any box"),
    ("wording: the header goes back to the vendor app", "At the inverter DISPLAY, not in the vendor app", "In the inverter's vendor app"),
    ("which: no flag reading on is not named", "('Dump to Grid' if b else 'Free Power or Dump to Grid')", "('Dump to Grid' if b else 'Dump to Grid')"),
    ("text: the self-clearing is removed", "it clears itself when the dongle's telemetry returns", "it stays"),
    ("vocabulary: a button is pressed", "      - action: persistent_notification.create\n        data:\n          notification_id: ecco_dongle_lost_in_lease", "      - action: button.press\n        data:\n          notification_id: ecco_dongle_lost_in_lease"),
    ("reads: another dongle entity is read", "            {%- set a = (trigger.id == 'lease_flag_lost'", "            {%- set zz = states('sensor.ecco_clock_dongle_ecco_battery_shutdown') -%}\n            {%- set a = (trigger.id == 'lease_flag_lost'"),
    ("hygiene: an address appears in a comment", "# NOT INSTALLED, NOT LIVE-PROVEN.", "# 198.51.100.7 NOT INSTALLED, NOT LIVE-PROVEN."),
    ("wording: the header drops the 5 minute reasons", "Why 5 minutes:", "Why:"),
    # --- NEW (F6 and F9): the half-made start, the names, the return, the clear ---
    ("new lease flags: the snapshot flags are not lease flags (all four templates)", ", 'binary_sensor.ecco_clock_dongle_free_power_snapshot_valid'", "", 4),
    ("new lease flags: the Dump snapshot flag is not a lease flag (all four templates)", ", 'binary_sensor.ecco_clock_dongle_dump_to_grid_snapshot_valid'", "", 4),
    ("new lease flags: the Free Power operation flag is not a lease flag (all four templates)", ", 'binary_sensor.ecco_clock_dongle_free_power_operation_in_progress'", "", 4),
    ("new lease flags: the Dump operation flag is not a lease flag (all four templates)", ", 'binary_sensor.ecco_clock_dongle_dump_to_grid_operation_in_progress'", "", 4),
    ("new lease flags: the Active flags are not lease flags (templates)", "['binary_sensor.ecco_clock_dongle_free_power_active', ", "[", 4),
    ("new which: the Free Power name reads the Dump flag", "or n.fp_on -%}", "or n.dg_on -%}"),
    ("new which: the Dump name reads the Free Power flag", "or n.dg_on -%}", "or n.fp_on -%}"),
    ("new which: both named when either reads on", "(a and b)", "(a or b)"),
    ("new which: the Dump name is shortened", "('Dump to Grid' if b else", "('Dump' if b else"),
    ("new which: a Dump trigger is named a Free Power flag", "(trigger.id == 'lease_flag_lost' and trigger.entity_id in dgl) or n.dg_on", "(trigger.id == 'lease_flag_lost' and trigger.entity_id in fpl) or n.dg_on"),
    ("new clear: it also fires on the Free Power flag on", "        entity_id: binary_sensor.ecco_clock_dongle_telemetry_online\n        to: \"on\"\n    actions:", "        entity_id:\n          - binary_sensor.ecco_clock_dongle_telemetry_online\n          - binary_sensor.ecco_clock_dongle_free_power_active\n        to: \"on\"\n    actions:"),
    ("new clear: it fires on any telemetry change", "        to: \"on\"\n    actions:\n      - action: persistent_notification.dismiss", "    actions:\n      - action: persistent_notification.dismiss"),
    ("new clear: it fires on telemetry off or on", "        entity_id: binary_sensor.ecco_clock_dongle_telemetry_online\n        to: \"on\"\n    actions:", "        entity_id: binary_sensor.ecco_clock_dongle_telemetry_online\n        to:\n          - \"on\"\n          - \"unknown\"\n    actions:"),
    ("new final: telemetry unknown at the end counts as back", "{{ not " + _TEL_ON + " and n.off != 6 }}", "{{ not " + _TEL_ON + " and not is_state('binary_sensor.ecco_clock_dongle_telemetry_online', 'unknown') and n.off != 6 }}"),
    ("new final: telemetry off at the end counts as back", "{{ not " + _TEL_ON + " and n.off != 6 }}", "{{ not " + _TEL_ON + " and not is_state('binary_sensor.ecco_clock_dongle_telemetry_online', 'off') and n.off != 6 }}"),
    ("new final: a readable off flag of any lease ends it", "and n.off != 6 }}", "and n.off < 1 }}"),
    ("new wait: telemetry unknown ends the wait", _WAIT_END, "{{ (not is_state('binary_sensor.ecco_clock_dongle_telemetry_online', 'unavailable') and n.lost == 0) or n.off == 6 }}"),
    ("new wait: telemetry off ends the wait", _WAIT_END, "{{ (states('binary_sensor.ecco_clock_dongle_telemetry_online') in ['on', 'off'] and n.lost == 0) or n.off == 6 }}"),
    ("new wait: an unavailable flag counts as reported over", "{%- if is_state(e, 'off') -%}{%- set n.off = n.off + 1 -%}{%- endif -%}" + _LOST_COUNT,
     "{%- if is_state(e, 'off') or is_state(e, 'unavailable') -%}{%- set n.off = n.off + 1 -%}{%- endif -%}" + _LOST_COUNT, 2),
    ("new wait: the Dump flags are not counted as reported over",
     "{%- for e in dgl -%}{%- if is_state(e, 'on') -%}{%- set n.dg_on = true -%}{%- endif -%}{%- if is_state(e, 'off') -%}{%- set n.off = n.off + 1 -%}{%- endif -%}" + _LOST_COUNT
     + "{%- endfor -%}\n          " + _WAIT_END,
     "{%- for e in dgl -%}{%- if is_state(e, 'on') -%}{%- set n.dg_on = true -%}{%- endif -%}" + _LOST_COUNT + "{%- endfor -%}\n          {{ (" + _TEL_ON + " and n.lost == 0) or n.off >= 3 }}"),
    ("new condition: a telemetry loss with only a Dump snapshot flag on does not count (the Dump list lacks it)", "{%- set dgl = ['binary_sensor.ecco_clock_dongle_dump_to_grid_active', 'binary_sensor.ecco_clock_dongle_dump_to_grid_operation_in_progress', 'binary_sensor.ecco_clock_dongle_dump_to_grid_snapshot_valid'] -%}\n          {%- set n = namespace(fp_on=false, dg_on=false, off=0) -%}\n          {%- for e in fpl -%}{%- if is_state(e, 'on') -%}{%- set n.fp_on = true -%}{%- endif -%}{%- if is_state(e, 'off') -%}{%- set n.off = n.off + 1 -%}{%- endif -%}{%- endfor -%}\n          {%- for e in dgl -%}{%- if is_state(e, 'on') -%}{%- set n.dg_on = true -%}{%- endif -%}{%- if is_state(e, 'off') -%}{%- set n.off = n.off + 1 -%}{%- endif -%}{%- endfor -%}\n          {%- set was",
     "{%- set dgl = ['binary_sensor.ecco_clock_dongle_dump_to_grid_active'] -%}\n          {%- set n = namespace(fp_on=false, dg_on=false, off=0) -%}\n          {%- for e in fpl -%}{%- if is_state(e, 'on') -%}{%- set n.fp_on = true -%}{%- endif -%}{%- if is_state(e, 'off') -%}{%- set n.off = n.off + 1 -%}{%- endif -%}{%- endfor -%}\n          {%- for e in dgl -%}{%- if is_state(e, 'on') -%}{%- set n.dg_on = true -%}{%- endif -%}{%- if is_state(e, 'off') -%}{%- set n.off = n.off + 1 -%}{%- endif -%}{%- endfor -%}\n          {%- set was"),
    ("new text: the half-made start wording is removed", "(or the restore it still owes)", "(or so)"),
    # --- NEW (C20-L01, the drop order): each part of 'dongle back = telemetry on AND no lease flag unavailable or unknown' ---
    ("drop order: the lease flags are not looked at (the legacy wait)", _WAIT_END, "{{ (" + _TEL_ON + " and true) or n.off == 6 }}"),
    ("drop order: telemetry on OR no flag lost is back", _WAIT_END, "{{ (" + _TEL_ON + " or n.lost == 0) or n.off == 6 }}"),
    ("drop order: telemetry does not count, only the flags", _WAIT_END, "{{ (true and n.lost == 0) or n.off == 6 }}"),
    ("drop order: one flag lost still counts as back", _WAIT_END, "{{ (" + _TEL_ON + " and n.lost < 2) or n.off == 6 }}"),
    ("drop order: five flags lost still count as back", _WAIT_END, "{{ (" + _TEL_ON + " and n.lost < 6) or n.off == 6 }}"),
    ("drop order: unavailable is not lost (both loops)", "{%- if states(e) in ['unavailable', 'unknown'] -%}", "{%- if states(e) in ['unknown'] -%}", 2),
    ("drop order: unknown is not lost (both loops)", "{%- if states(e) in ['unavailable', 'unknown'] -%}", "{%- if states(e) in ['unavailable'] -%}", 2),
    ("drop order: the Free Power flags are not counted", _LOST_COUNT + "{%- endfor -%}\n          {%- for e in dgl -%}", "{%- endfor -%}\n          {%- for e in dgl -%}"),
    ("drop order: the Dump flags are not counted", _LOST_COUNT + "{%- endfor -%}\n          {{ (", "{%- endfor -%}\n          {{ ("),
    ("drop order: the lost count starts below zero (a return never counts as back)", "namespace(fp_on=false, dg_on=false, off=0, lost=0)", "namespace(fp_on=false, dg_on=false, off=0, lost=-9)"),
    ("final: a lease flag stuck unavailable with telemetry on counts as lost (the first proposal: a stale notice nothing dismisses)", "{{ not " + _TEL_ON + " and n.off != 6 }}",
     "{{ not (" + _TEL_ON + " and states('binary_sensor.ecco_clock_dongle_free_power_snapshot_valid') not in ['unavailable', 'unknown']) and n.off != 6 }}"),
]
# one mutant per lease flag: that flag is not counted as lost (the other five are), so a run started by it while telemetry still reads on would be over at once
for _flag in ("free_power_active", "free_power_operation_in_progress", "free_power_snapshot_valid", "dump_to_grid_active", "dump_to_grid_operation_in_progress", "dump_to_grid_snapshot_valid"):
    MUTANTS.append((f"drop order: the {_flag} flag is not counted as lost (both loops)", "{%- if states(e) in ['unavailable', 'unknown'] -%}",
                    "{%- if states(e) in ['unavailable', 'unknown'] and e != 'binary_sensor.ecco_clock_dongle_" + _flag + "' -%}", 2))
total = len(MUTANTS)
killed = 0
survivors: list = []
prefer: dict = {}
for entry in MUTANTS:
    label, old, new = entry[:3]
    want_n = entry[3] if len(entry) > 3 else 1
    if PKG_TEXT.count(old) != want_n:
        check(f"mutant anchor is found {want_n}x: {label}", False, f"{PKG_TEXT.count(old)}x")
        continue
    mutated = PKG_TEXT.replace(old, new)
    family = label.split(":", 1)[0]
    info: dict = {}
    found = battery(mutated, kill=True, prefer=prefer.get(family), info=info)
    if found:
        killed += 1
        prefer[family] = info.get("section")
        print(f"  PASS  mutant caught: {label} ({found[0][:90]})")
    else:
        survivors.append(label)
        FAILURES.append(f"mutant survived: {label}")
        print(f"  FAIL  mutant survived: {label}")
_new = len([m for m in MUTANTS if m[0].startswith("new ")])
_drop = len([m for m in MUTANTS if m[0].startswith("drop order:")])
check(f"{total} mutants, {_new} of them new for F6 and F9 and {_drop} for the drop order C20-L01 (the 5 minutes on both sides, every trigger of the six lease flags, every from-state rule, the wait and the final "
      "re-check, telemetry off or unknown at the end, the mode, the dismissal and its triggers, the ids, the lease names, the words, the vocabulary and the reads; and each part of 'dongle back = telemetry "
      "on AND no lease flag unavailable or unknown': the flags counted at all, telemetry needed, 'and' not 'or', none lost, unavailable and unknown each, each family, EACH of the six flags): all caught, "
      "each in the start mode that sees it", killed == total and total >= 70 and _new >= 15 and _drop >= 15, f"{killed}/{total} {survivors[:3]}")
_harmless = PKG_TEXT.replace("# WHY. A Free Power or Dump to Grid lease is guarded", "# WHY, restated. A Free Power or Dump to Grid lease is guarded")
check("a harmless rewrite (a comment) survives the battery, and a rewrite of a rule does not", _harmless != PKG_TEXT and battery(_harmless, kill=True) == []
      and battery(PKG_TEXT.replace("timeout: \"00:05:00\"", "timeout: \"00:05:30\""), kill=True) != [])

if FAILURES:
    print(f"\nFAILED: {len(FAILURES)} check(s)")
    for f in FAILURES:
        print("  -", f)
    sys.exit(1)
print("\nAll dongle-lost alert checks passed.")
print("These prove the package against the repository's own automation interpreter; nothing was installed, nothing was written live, and the package only informs.")
