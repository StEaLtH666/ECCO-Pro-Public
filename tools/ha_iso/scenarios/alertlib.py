"""scenarios.alertlib: the observation helpers and the ORACLE TABLES of the alert-path suites (lane H2).

The oracle tables are written from the approved wording and the contract (ALERT_WORDING_CHECK_20261214.md, R1_CONTRACT 7.2 as quoted by
home-assistant/tests/test_ecco_alert_path.py CONTRACT, the owner-approved wording of 14 Dec 2026), NOT read from the package under test: a check of the
delivered text against these tables can fail when the package says something else. Where a text is an ADDITION of the package to the catalogue (no contract
draft exists), the table holds the text of the integrated build at cfe3643 and the check proves delivery and the wording rules only (marked ADDED).
Everything here is SYNTHETIC; nothing talks to a live system.
"""
from __future__ import annotations

import re
import time

from .lab import SLUG, Lab, Tap, find_calls

D = SLUG
BANNED_ADVICE = re.compile(r"\bEND\b|\bSTART\b|(?i:\bforce\b|\baccept\b|\braise[sd]?\b|\braising\b|\bincrease[sd]?\b)")

# (level, text, latch family or None, kind) ; {reason} and {held_back} are filled with the value the case puts on the dongle entity
APPROVED = {
    "ALR_F4_FIRED": ("ALARM", "ECCO stopped grid charging (reason {reason}). Check the inverter display: Grid ticks should be off. Do not change settings.", "hazard", "CONTRACT"),
    "ALR_F4_UNCONFIRMED": ("CRITICAL", "ECCO could NOT confirm that grid charging stopped. At the inverter display untick Grid on every slot now.", "hazard", "CONTRACT"),
    "ALR_RECOVERY_REQUIRED": ("ALARM", "ECCO is protected and waiting (reason {reason}). Automation is blocked until recovery is checked. Open the Recovery panel.", "recovery", "CONTRACT"),
    "ALR_RECOVERY_PROTECTIVE_HOLD": ("CRITICAL", "ECCO could not restore everything: {held_back}. The inverter is held in a protective state. Compare the display with the saved profile.", "recovery", "CONTRACT"),
    "ALR_RECOVERY_RECOVERED": ("INFO", "ECCO recovered to the saved profile and verified it by readback. Re-activate from the Recovery panel when you are ready.", None, "CONTRACT"),
    # reworded 14 Dec 2026 (owner decision J(52): never imply that the dongle's protection is guaranteed or that its failure is covered)
    "ALR_DEADMAN_PRE": ("WARN", "Home Assistant has not answered the dongle for 90 s while ECCO controls charging. The dongle is set to stop grid charging by itself at 300 s. Check the inverter display.", None, "CONTRACT"),
    "ALR_GRID_RETICKED_WHILE_LATCHED": ("CRITICAL", "A Grid charge tick changed while ECCO is latched (display, SmartDeye or another writer). If you did not do it, untick it at the display.", "hazard", "CONTRACT"),
    "ALR_LEASE_OVERDUE": ("ALARM", "A Gentle lease has run past its window with a Grid tick still on. Check the display. ECCO holds and changes nothing.", "recovery", "CONTRACT"),
    "ALR_PROTECTION_DATA_UNTRUSTED": ("CRITICAL", "Grid import data is not trusted while ECCO is charging from the grid. ECCO is lowering the charge current and is set to stop grid charging within 30 s. Change nothing. Check the inverter display.", "hazard", "CONTRACT"),
    # 20 Dec 2026 (owner decision): the rule moved to the 11 kW import line; the old wording said 10.5 kW. 21 Dec 2026 (owner decision): it is a WARNING, not an ALARM (no latch family), with this text
    "ALR_IMPORT_HIGH": ("WARN", "Grid import is above 11 kW. This is a warning only. If you can, switch off a large load.", None, "CONTRACT"),
    "ALR_DONGLE_UNAVAILABLE": ("ALARM", "The ECCO dongle has not reported for 60 s. If it is still powered its own protection continues; if it has failed nothing is stopping grid charging. If charging, look at the inverter display.", "hazard", "CONTRACT"),
    "ALR_INVERTER_LINK_LOST": ("CRITICAL", "The dongle cannot talk to the inverter, so it cannot stop grid charging. At the display untick Grid on every slot.", "hazard", "CONTRACT"),
    "ALR_UNEXPLAINED_CHANGE": ("WARN", "The inverter configuration changed outside ECCO (display, SmartDeye or another writer). Check Settings if you did not do it.", None, "CONTRACT"),
    "ALR_BASELINE_TICK_OVERDUE": ("ALARM", "A planned stop left a cheap-rate Grid tick off and ECCO could not restore it. Tomorrow's cheap charge will not run. Open the Recovery panel.", "recovery", "CONTRACT"),
    "ALR_SUPERVISOR_LOST": ("WARN", "The commissioning runner stopped reporting. Check the inverter display and the PC.", None, "CONTRACT"),
    "ALR_DRILL_STALE": ("INFO", "The alert drill has not been run for 30 days. Run it before the next session.", None, "CONTRACT"),
    # additions of the package (the contract has no draft): the text of cfe3643; the check proves delivery and the wording rules
    "ALR_DONGLE_FLAGS": ("ALARM", "The dongle reports a protective condition (stop needs owner, operator decision, import above ceiling or blind monitor). Check the Grid ticks at the inverter display. ECCO changes nothing here.", "hazard", "ADDED"),
    "ALR_CHARGE_NO_LEASE": ("ALARM", "The battery is charging above 300 W with no ECCO lease. Check the Grid ticks at the inverter display. ECCO changes nothing here.", "hazard", "ADDED"),
    "ALR_GENTLE_STOPPED": ("WARN", "Gentle charging was stopped because the house import limit could not be held. It stays stopped for the rest of this lease. Check the inverter display.", None, "ADDED"),
    # 20 Dec 2026 (owner decision): the WARN between 10.5 kW (two minutes) and the 11 kW alarm; the text is the owner-decided one (an ADDITION to the catalogue)
    "ALR_IMPORT_ELEVATED": ("WARN", "Grid import has stayed above 10.5 kW for two minutes. This is inside ECCO's 11 kW limit. If you can, switch off a large load.", None, "ADDED"),
    "ALR_BRIDGE_LOST": ("CRITICAL", "The alert bridge stopped reporting, so the runner state is unknown. Check the inverter display and the PC.", "deadman", "ADDED"),
    # 23 Dec 2026 (ramp23, ha-fixes): the WARN that comes before the INFO reminder: from day 23 to day 30 after the last passed drill; {days} is the whole number of days (the oracle examples use 24)
    "ALR_DRILL_EXPIRING": ("WARN", "The alert drill is {days} days old and expires at 30 days, when unattended Gentle charging stops. Run the alert drill again before then.", None, "ADDED"),
    # 25 Dec 2026 (ramp25, D10): the three phone alarms of the Dump spec 6.1. Each has its own text; none lowers an existing level (the WARN ALR_DUMP_OVERDUE and the ALARM ALR_BASELINE_TICK_OVERDUE stay).
    # 26 Dec 2026 (pull request 95, owner decision D-10 of 26 Dec ~17:00 UTC): the inverter words of these alarms are the FINAL EMERGENCY WORDING, read from the owner's photographs of his own inverter (gear icon, SYSTEM MODE, then the
    # System1 tab for the export page or the System2 tab for the timer table), in the short form that fits the 200 character limit of a phone alarm. System1 says 'Normal setting, not export off' (it puts the normal solar-export setting back and is not
    # an export-off switch); System2 names the Grid box (ticked or NOT ticked) and the SOC target (a percent figure, written 'SOC N percent') separately and never calls the percent figure a Grid setting. The vendor app is not named (the logger stick that served it was retired).
    # The project's own select options Allow Export, Essentials and Zero Export (register 244) are entity values and never appear in an alarm text. ALR_FREE_POWER_DONGLE_LOST has its own entry so that the lab pins it too.
    "ALR_DUMP_NOT_ENDED": ("ALARM", "Dump to Grid is 15 min past its end; stop failed. Inverter: gear icon, SYSTEM MODE, System1. Normal setting, not export off: Zero Export and Solar Export ticked, Limit to Load Only NOT ticked. OK.", "hazard", "ADDED"),
    "ALR_DUMP_DONGLE_LOST": ("ALARM", "Dongle lost 5 min in Dump to Grid; sale may go on. Inverter: gear icon, SYSTEM MODE, System1. Normal setting, not export off: Zero Export and Solar Export ticked, Limit to Load Only NOT ticked. OK.", "hazard", "ADDED"),
    "ALR_FREE_POWER_DONGLE_LOST": ("ALARM", "Dongle lost in Free Power; grid charge may go on. Inverter: gear icon, SYSTEM MODE, System2. Night charge row: Grid box ticked, SOC 100 percent. Other rows: Grid box NOT ticked, SOC 0 percent. OK.", "hazard", "ADDED"),
    "ALR_NIGHT_CHARGE_OFF": ("ALARM", "A Grid box is still NOT ticked after a stop, so tonight's cheap charge may not run. Open the Recovery panel, then the inverter: gear icon, SYSTEM MODE, System2. Night charge row: Grid box ticked.", "hazard", "ADDED"),
}
# 23 Dec 2026 (ramp23, ha-fixes): the second text of ALR_RECOVERY_REQUIRED. It is used ONLY while the recovery state is PROTECTING with the reason OWNER_RESTORE and the F4 stop is neither pending, unconfirmed nor unreadable
# (the restore the owner asked for is just starting; the level stays ALARM); every other case keeps the contract text above, word for word. Same wording rules as every text of the table.
RECOVERY_REQUIRED_OWNER_RESTORE = ("ECCO is restoring your saved settings because you asked for a restore (reason OWNER_RESTORE). If you did NOT ask for one, look at the inverter display now. "
                                   "Open the Recovery panel.")
LATCHES = ("deadman", "hazard", "supervisor", "recovery")
EVENT_KEYS = {"alert_id", "key", "event", "level", "t", "text", "age_s", "escalation", "producer", "drill", "run_id", "source"}
DECISION = "3 MIN: decide on the last-resort isolation if import is above 11 kW or charging continues. Life safety first: leave and call emergency services if there is smoke, heat, smell or noise."


def text_problems(text: str, limit: int = 200) -> list[str]:
    out = []
    if any(ord(c) < 32 or ord(c) > 126 for c in text):
        out.append("not plain ASCII")
    if len(text) > limit:
        out.append(f"{len(text)} characters")
    m = BANNED_ADVICE.search(text)
    if m:
        out.append(f"advice word {m.group(0)!r}")
    return out


# ramp25 round 3 (DEF-R3-NIGHT): the texts of input_text.ecco_nightly_last_result. Before the gentle-ha lane ANY non-empty text meant "the night is told". Now a request that is still open leaves an
# interim text (REQUESTING hh:mm - ... just before the guarded start is asked, WAITING hh:mm - ... during the 5 minute wait of the single retry; ASKED hh:mm - ... is a REAL interim text of the gentle-ha lane (round 3): the nightly
# start writes it into input_text.ecco_nightly_last_result just before it records the attempt, and ecco_nightly_pending_cleanup turns an ASKED that nothing replaced into SKIPPED INTERRUPTED after 30 minutes; the tonight
# sensor has an ASKED state of its own, which is a different thing) and the final text follows (STARTED, SKIPPED ..., FINISHED, ENDED ...). A suite that waits for the result must wait for a FINAL text, and
# a skip told by the once-only notice has two reasons: SKIPPED MISSED (the due time passed before the first trusted time) and SKIPPED INTERRUPTED (Home Assistant restarted inside a request).
NIGHTLY_OPEN_PREFIXES = ("REQUESTING", "WAITING", "ASKED")
NIGHTLY_TOLD_SKIP_PREFIXES = ("SKIPPED MISSED", "SKIPPED INTERRUPTED")


def nightly_text_final(res) -> bool:
    """True when the helper holds a text that tells how tonight's request ended; False for nothing yet (None, empty, unknown, unavailable) and for an interim text of a request that is still open."""
    r = str(res if res is not None else "").strip()
    return r not in ("", "None", "unknown", "unavailable") and not r.startswith(NIGHTLY_OPEN_PREFIXES)


def nightly_skip_told(res) -> bool:
    """True when the text is the once-only notice of a night that was not requested (SKIPPED MISSED or SKIPPED INTERRUPTED)."""
    return str(res if res is not None else "").startswith(NIGHTLY_TOLD_SKIP_PREFIXES)


def push_class(call: dict) -> str:
    lv = (((call.get("data") or {}).get("push") or {}).get("interruption-level"))
    return "critical" if lv == "critical" else ("high" if lv == "time-sensitive" else "info")


class Ctx:
    """One suite run: the lab, the recorder and the event tap, plus the observation helpers every alert check uses."""

    def __init__(self, lab: Lab, rec):
        self.lab, self.rec = lab, rec
        self.tap = lab.tap or lab.start_tap(["ecco_alert", "ecco_alert_ack", "ecco_dongle_sim_notify", "timer.started", "timer.restarted", "timer.finished", "timer.cancelled"])

    # -- observation ----------------------------------------------------------------------------------------------------------------------
    def mark(self) -> tuple[int, int]:
        return len(self.tap.events), len(self.lab.notify())

    def events(self, key: str | None = None, event: str | None = None, since: tuple[int, int] | int = 0, etype: str = "ecco_alert") -> list[dict]:
        i0 = since[0] if isinstance(since, tuple) else since
        out = []
        for e in self.tap.events[i0:]:
            if e["type"] != etype:
                continue
            d = e["data"] or {}
            if key and d.get("key") != key:
                continue
            if event and d.get("event") != event:
                continue
            out.append(e)
        return out

    def pushes(self, since: tuple[int, int] | int = 0, level: str | None = None, title_has: str | None = None) -> list[dict]:
        n0 = since[1] if isinstance(since, tuple) else since
        calls = self.lab.notify()[n0:]
        return find_calls(calls, level=level, title_has=title_has)

    def latches(self) -> dict:
        return {f: self.lab.state(f"input_boolean.ecco_alert_{f}_latched") for f in LATCHES}

    def only_latch(self, fam: str | None) -> bool:
        want = {f: "off" for f in LATCHES}
        if fam:
            want[fam] = "on"
        return self.latches() == want

    def notice(self, key: str) -> dict | None:
        return self.lab.persistent().get(f"ecco_alert_{key.lower()}")

    def wait_event(self, key: str, event: str, since, timeout: float = 15.0) -> list[dict]:
        t0 = time.time()
        while time.time() - t0 < timeout:
            got = self.events(key, event, since)
            if got:
                return got
            time.sleep(0.3)
        return self.events(key, event, since)

    def keys(self) -> list[str]:
        return [k for k in self.lab.state("input_text.ecco_alert_keys").split(";") if k]

    # -- the clean start of one case --------------------------------------------------------------------------------------------------------
    def clean(self, scenario: bool = True, session: str = "off") -> None:
        lab = self.lab
        lab.try_call("script", "turn_off", {"entity_id": "script.ecco_alert_escalation"})
        lab.try_call("script", "turn_off", {"entity_id": "script.ecco_alert_drill_inject"})
        # a flag-level lever (a raw write on a template flag) stays where it was put: a later write of the same value is no state change and raises nothing, so put it back first
        for flag in ("binary_sensor.ecco_gentle_alert_overdue",):
            if lab.state(flag) != "off":
                lab.set_raw(flag, "off")
        lab.set_helper("input_boolean.ecco_commissioning_session", session)
        lab.set_helper("input_boolean.ecco_alert_drill_mode", "off")
        if scenario:
            lab.scenario("normal_night")
        lab.set_helper("input_text.ecco_alert_cause", "")
        r = lab.run_script("ecco_alert_reset", {"verified_at_display": True})
        for h in ("ecco_alert_raised_at", "ecco_alert_acked_at"):
            lab.set_helper(f"input_datetime.{h}", "2026-12-14 00:00:00")
        for nid in list(lab.persistent()):
            if nid.startswith("ecco_alert") or nid == "ecco_gentle_nightly":
                lab.try_call("persistent_notification", "dismiss", {"notification_id": nid})
        lab.wait_for(lambda: lab.state("binary_sensor.ecco_alert_active") == "off" and lab.state("input_text.ecco_alert_keys") == "", 10)
        lab.clear_logs()
        time.sleep(1.0)
        if not r.ok:
            self.rec.note("clean(): the reset script refused: " + r.error[:120])


def make_ctx(lab: Lab, rec) -> Ctx:
    return Ctx(lab, rec)
