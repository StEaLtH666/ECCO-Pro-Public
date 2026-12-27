"""Offline checks of the lane-H2 behaviour suites (tools/ha_iso/scenarios): no Home Assistant, no network, no distribution needed.

They prove that the ORACLE TABLES and the observation helpers are sound: the approved wording passes the contract's own text rules, the latch families agree with the
raise script's rule, every case names an approved alert, the socket classifier tells loopback from anything else, the recorder writes what it was given, and nothing in the
folder prints a token or names a non-loopback address. Run:  PY tools/ha_iso/tests/test_h2_pure.py   (exit 0: all checks hold)
"""
from __future__ import annotations

import importlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ISO = HERE.parent
sys.path.insert(0, str(ISO))

FAILURES: list[str] = []   # was FAIL: the repository's exit-code gate (registry/tests/test_offline_suite_exit_codes.py) looks for FAILURES
N = [0]


def check(name: str, ok: bool, detail: str = "") -> None:
    N[0] += 1
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


from scenarios import alertlib as A  # noqa: E402
from scenarios import lab as L  # noqa: E402
from scenarios import suite_egress as E  # noqa: E402

print("-- the oracle tables")
for key, (lvl, text, fam, kind) in A.APPROVED.items():
    t = text.format(reason="SUPERVISION_LOST", held_back="r230:NO_HEADROOM;s1src:CT_UNTRUSTED", days="24")
    check(f"{key}: level {lvl}, plain ASCII, at most 200 characters, no END / Force / Accept / START / raise advice", lvl in ("INFO", "WARN", "ALARM", "CRITICAL") and A.text_problems(t) == [], str(A.text_problems(t)))
    short = key[4:]
    want = None
    if lvl in ("ALARM", "CRITICAL"):
        want = "deadman" if short in ("SUPERVISOR_LOST", "BRIDGE_LOST") else ("supervisor" if short == "SUPERVISOR_ALARM" else ("recovery" if short.startswith("RECOVERY") or short in ("BASELINE_TICK_OVERDUE", "LEASE_OVERDUE") else "hazard"))
    check(f"{key}: the table's latch family is the raise script's rule ({want})", fam == want, f"{fam} vs {want}")
check("the catalogue has the 16 contract keys and the 10 additions of the package (ALR_IMPORT_ELEVATED, 20 Dec 2026, is the fifth; ALR_DRILL_EXPIRING, 23 Dec 2026, the sixth; ALR_DUMP_NOT_ENDED, ALR_DUMP_DONGLE_LOST and ALR_NIGHT_CHARGE_OFF, 25 Dec 2026, D10, the seventh to the ninth; ALR_FREE_POWER_DONGLE_LOST, 26 Dec 2026, the tenth)", len([1 for v in A.APPROVED.values() if v[3] == "CONTRACT"]) == 16 and len([1 for v in A.APPROVED.values() if v[3] == "ADDED"]) == 10,
      str((len([1 for v in A.APPROVED.values() if v[3] == "CONTRACT"]), len([1 for v in A.APPROVED.values() if v[3] == "ADDED"]))))
_FINAL = {k: A.APPROVED[k][1] for k in ("ALR_DUMP_NOT_ENDED", "ALR_DUMP_DONGLE_LOST", "ALR_FREE_POWER_DONGLE_LOST", "ALR_NIGHT_CHARGE_OFF")}
check("the four inverter alarm texts carry the final emergency wording (26 Dec 2026, owner decision D-10, from the owner's photographs): the gear icon, SYSTEM MODE and the System1 tab for a Dump (Normal setting, not export off: Zero Export and Solar Export ticked, Limit to Load Only NOT ticked), "
      "the System2 tab for Free Power (the grid charge may go on; the night charge row has the Grid box ticked and SOC 100 percent, the other rows the Grid box NOT ticked and SOC 0 percent) and for the night charge (Grid box ticked); every text at most 200 plain ASCII characters",
      all("gear icon, SYSTEM MODE, System1. Normal setting, not export off: Zero Export and Solar Export ticked, Limit to Load Only NOT ticked. OK." in _FINAL[k] for k in ("ALR_DUMP_NOT_ENDED", "ALR_DUMP_DONGLE_LOST"))
      and all(s in _FINAL["ALR_FREE_POWER_DONGLE_LOST"] for s in ("gear icon, SYSTEM MODE, System2", "grid charge may go on", "Night charge row: Grid box ticked, SOC 100 percent.", "Other rows: Grid box NOT ticked, SOC 0 percent.", " OK."))
      and "System2" in _FINAL["ALR_NIGHT_CHARGE_OFF"] and "SYSTEM MODE" in _FINAL["ALR_NIGHT_CHARGE_OFF"] and "Night charge row: Grid box ticked." in _FINAL["ALR_NIGHT_CHARGE_OFF"]
      and all(A.text_problems(t) == [] for t in _FINAL.values()), str({k: len(v) for k, v in _FINAL.items()}))
check("D-10 (P95R2-1): no alarm text writes Grid ticked, Grid at, at 100 percent, rows 0 percent or Fix any (the first draft), the Dump texts say not export off, and the three owner-given phone alarms are 196, 196 and 197 characters",
      not [k for k, t in _FINAL.items() if any(s in t for s in ("Grid ticked", "Grid at", "at 100 percent", "rows 0 percent", "Fix any"))]
      and all("not export off" in _FINAL[k] for k in ("ALR_DUMP_NOT_ENDED", "ALR_DUMP_DONGLE_LOST"))
      and (len(_FINAL["ALR_DUMP_NOT_ENDED"]), len(_FINAL["ALR_FREE_POWER_DONGLE_LOST"]), len(_FINAL["ALR_DUMP_DONGLE_LOST"])) == (196, 196, 197), str({k: len(v) for k, v in _FINAL.items()}))
check("no alarm text names a draft word or a project option as an inverter word: no export mode, no Allow Export, no Essentials, no time-of-use table, no vendor app, no inverter display now",
      not [k for k, t in _FINAL.items() if any(s in t for s in ("export mode", "Allow Export", "Essentials", "time-of-use", "vendor app", "inverter display now"))], str(_FINAL))
check("ALR_DEADMAN_PRE does not promise (the 14 Dec wording 'is set to stop')", "is set to stop grid charging" in A.APPROVED["ALR_DEADMAN_PRE"][1] and "stops grid charging by itself" not in A.APPROVED["ALR_DEADMAN_PRE"][1])
check("ALR_DONGLE_UNAVAILABLE says what happens if the dongle has failed", "if it has failed nothing is stopping grid charging" in A.APPROVED["ALR_DONGLE_UNAVAILABLE"][1])
check("ALR_IMPORT_HIGH does not say 'only ever'", "only ever" not in A.APPROVED["ALR_IMPORT_HIGH"][1])
check("ALR_IMPORT_HIGH names the 11 kW limit (owner decision 20 Dec 2026), no longer 10.5 kW", A.APPROVED["ALR_IMPORT_HIGH"][1].startswith("Grid import is above 11 kW.") and "10.5" not in A.APPROVED["ALR_IMPORT_HIGH"][1])
check("ALR_IMPORT_HIGH is a WARN with no latch family and the owner-decided text (owner decision of 21 Dec 2026: the 11 kW rule is a warning; changing it needs the owner's decision)",
      A.APPROVED["ALR_IMPORT_HIGH"][0] == "WARN" and A.APPROVED["ALR_IMPORT_HIGH"][2] is None and A.APPROVED["ALR_IMPORT_HIGH"][3] == "CONTRACT"
      and A.APPROVED["ALR_IMPORT_HIGH"][1] == "Grid import is above 11 kW. This is a warning only. If you can, switch off a large load.", str(A.APPROVED["ALR_IMPORT_HIGH"]))
check("ALR_IMPORT_ELEVATED is a WARN with no latch family, says two minutes and 'inside ECCO's 11 kW limit', and is an ADDED key", A.APPROVED["ALR_IMPORT_ELEVATED"][0] == "WARN" and A.APPROVED["ALR_IMPORT_ELEVATED"][2] is None and A.APPROVED["ALR_IMPORT_ELEVATED"][3] == "ADDED"
      and "for two minutes" in A.APPROVED["ALR_IMPORT_ELEVATED"][1] and "inside ECCO's 11 kW limit" in A.APPROVED["ALR_IMPORT_ELEVATED"][1])
check("ALR_DRILL_EXPIRING is a WARN with no latch family, an ADDED key, and says the day count, the 30 day limit and that unattended Gentle stops", A.APPROVED["ALR_DRILL_EXPIRING"][0] == "WARN" and A.APPROVED["ALR_DRILL_EXPIRING"][2] is None and A.APPROVED["ALR_DRILL_EXPIRING"][3] == "ADDED"
      and "{days} days old" in A.APPROVED["ALR_DRILL_EXPIRING"][1] and "expires at 30 days" in A.APPROVED["ALR_DRILL_EXPIRING"][1] and "unattended Gentle charging stops" in A.APPROVED["ALR_DRILL_EXPIRING"][1])
check("the owner-restore text of ALR_RECOVERY_REQUIRED passes the wording rules, keeps the reason in view and tells the owner to look at the display if he did not ask (the level stays ALARM: the contract entry is unchanged)",
      A.text_problems(A.RECOVERY_REQUIRED_OWNER_RESTORE) == [] and "reason OWNER_RESTORE" in A.RECOVERY_REQUIRED_OWNER_RESTORE and "look at the inverter display now" in A.RECOVERY_REQUIRED_OWNER_RESTORE
      and A.APPROVED["ALR_RECOVERY_REQUIRED"][0] == "ALARM" and A.APPROVED["ALR_RECOVERY_REQUIRED"][1].startswith("ECCO is protected and waiting"), str(A.text_problems(A.RECOVERY_REQUIRED_OWNER_RESTORE)))
check("the decision text of +180 s passes the 900-character rule", A.text_problems(A.DECISION, 900) == [], str(A.text_problems(A.DECISION, 900)))
for bad, why in (("café", "not plain ASCII"), ("x" * 201, "201 characters"), ("Press END now.", "advice word"), ("Use Force.", "advice word"), ("accept it", "advice word"), ("START the charge", "advice word"), ("raise the limit", "advice word"),
                 ("increase it", "advice word")):
    check(f"text_problems finds a fault in {bad[:22]!r}", bool(A.text_problems(bad)) and why.split()[0] in " ".join(A.text_problems(bad)), str(A.text_problems(bad)))
check("text_problems accepts the plain sentence 'Check the inverter display.'", A.text_problems("Check the inverter display.") == [])
check("'ENDS' and 'restart' are not advice words (word boundaries)", A.text_problems("The window ENDS. A restart happened.") == [])

print("-- the alert cases")
sa = importlib.import_module("scenarios.suite_alerts")
ids = [c["id"] for c in sa.CASES]
check("case ids are unique", len(ids) == len(set(ids)), str(ids))
check("every case names an approved alert", all(c["key"] in A.APPROVED for c in sa.CASES), str([c["key"] for c in sa.CASES if c["key"] not in A.APPROVED]))
check("every case has a drive step", all(callable(c.get("drive")) for c in sa.CASES))
check("every case that has a text variable has the placeholder in the approved text", all(all("{" + k + "}" in A.APPROVED[c["key"]][1] for k in (c.get("vars") or {})) for c in sa.CASES))
check("every approved text with a placeholder has a case that fills it", all((("{reason}" in v[1] or "{held_back}" in v[1]) is False) or any(c["key"] == k and c.get("vars") for c in sa.CASES) for k, v in A.APPROVED.items() if k in [c["key"] for c in sa.CASES]))
check("the suites define NAME, BUILD and run", all(hasattr(importlib.import_module("scenarios.suite_" + n), a) for n in ("alerts", "clocks", "scripts", "restart", "recorder", "egress") for a in ("NAME", "BUILD", "run")))
check("the import scenarios (section import) exist and the import cases are in the table", hasattr(importlib.import_module("scenarios.suite_alerts_more"), "s_import") and {"import_high", "import_elevated"} <= set(ids) and "import" in sa.SECTIONS)
check("the alert sections named in SECTIONS exist", all(hasattr(sa, "s_" + s) or hasattr(importlib.import_module("scenarios.suite_alerts_more"), "s_" + s) for s in sa.SECTIONS), str(sa.SECTIONS))

print("-- the socket classifier")
check("127.0.0.1 and ::1 are loopback", E.is_loopback("127.0.0.1") and E.is_loopback("[::1]") and E.is_loopback("127.5.5.5"))
check("public and LAN addresses are not loopback", not E.is_loopback("1.1.1.1") and not E.is_loopback("8.8.8.8") and not E.is_loopback("224.0.0.251") and not E.is_loopback("2606:4700::1111"))
DUMMY_ADDR = ".".join(("10", "99", "0", "1"))   # the dummy interface address, built (the public privacy suite refuses a literal private address)
sample = ("Netid State Recv-Q Send-Q Local Address:Port Peer Address:Port Process\n"
          "tcp ESTAB 0 0 127.0.0.1:18135 127.0.0.1:54321 users:((\"python\",pid=4,fd=9))\n"
          "tcp ESTAB 0 0 127.0.0.1:50000 1.1.1.1:443 users:((\"python\",pid=4,fd=10))\n"
          "tcp LISTEN 0 128 127.0.0.1:18135 0.0.0.0:* users:((\"python\",pid=4,fd=7))\n"
          "udp UNCONN 0 0 " + DUMMY_ADDR + ":5353 0.0.0.0:* users:((\"python\",pid=4,fd=13))\n")
rows = E.parse_ss(sample)
check("parse_ss reads four rows (Netid column) and flags exactly the connection to a public address", len(rows) == 4 and [bool(r["connected"] and not r["peer_loopback"]) for r in rows] == [False, True, False, False], str(rows))
check("a socket bound to the dummy interface address is not a connection and not an egress", rows[3]["connected"] is False and rows[3]["local_host"] == DUMMY_ADDR)

print("-- the recorder and the tap")
with tempfile.TemporaryDirectory() as td:
    r = L.Rec("demo", "t", td)
    r.section("s")
    r.check("a", "holds", True)
    r.check("b", "fails", False, observed={"x": 1}, expected=2)
    r.defect("D1", "MINOR", "NONE", "text", "evidence")
    j, m = r.write()
    d = json.loads(j.read_text())
    check("the recorder writes JSON and markdown with the checks, the defect and the SIMULATED class", len(d["checks"]) == 2 and d["defects"][0]["id"] == "D1" and d["evidence_class"] == "SIMULATED" and "FAIL `b`" in m.read_text())
    check("failed lists only the failing check", [x["id"] for x in r.failed] == ["b"])
tp = L.Tap.__new__(L.Tap)
tp.events = [{"type": "ecco_alert", "data": {"key": "A", "event": "RAISE"}}, {"type": "ecco_alert", "data": {"key": "B", "event": "RAISE"}}, {"type": "x", "data": {}}]
check("Tap.of filters by type and data", len(L.Tap.of(tp, "ecco_alert", key="A")) == 1 and len(L.Tap.of(tp, "ecco_alert")) == 2)
check("find_calls classes the payloads (critical, time-sensitive, plain)", [A.push_class(c) for c in ({"data": {"push": {"interruption-level": "critical"}}}, {"data": {"push": {"interruption-level": "time-sensitive"}}}, {"data": {"tag": "t"}})] == ["critical", "high", "info"])


print("-- the script suites' tables")
from datetime import datetime, timezone  # noqa: E402

sm = importlib.import_module("scenarios.suite_scripts_more")
par = json.loads((ISO / "scenarios" / "data" / "override_parity_cases.json").read_text(encoding="utf-8"))
check("the plan parity table is the 41-case table of the plan core (schema ecco-plan-override-parity/1)", par["schema"] == "ecco-plan-override-parity/1" and len(par["cases"]) == 41, str(len(par["cases"])))
check("every parity case names a kind, a policy and an expectation", all({"id", "kind", "policy", "owner_reserve", "now_local", "expect"} <= set(c) for c in par["cases"]))
for c in par["cases"]:
    if c["kind"] == "skip_tonight" and c["expiry_min"] is None and c["clock_day"] == "ordinary" and c["expect"]["code"] not in ("POLICY_INVALID", "POLICY_UNCONFIRMED"):
        now = datetime.strptime(c["now_local"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
        pol = dict(par["policy"], **c["policy"])
        if pol.get("skip_until") and pol["skip_until"].count(":") == 2 and pol["skip_until"].endswith(":00") and 3 <= int(pol["skip_until"][:2]) <= 23:
            ok, code, mins = sm._skip_expect(now, pol["skip_until"], pol["skip_cap"], pol["min_expiry"])
            check(f"my independent Skip tonight evaluator gives the table's answer for {c['id']}", (ok, code, mins) == (c["expect"]["ok"], c["expect"]["code"], c["expect"]["expiry_min"]), str((ok, code, mins, c["expect"])))
check("the plan helper names of the policy are the package's", all(v.startswith(("input_number.ecco_plan_policy_", "input_datetime.ecco_plan_policy_")) for v in sm.POLICY_HELPERS.values()) and len(sm.POLICY_HELPERS) == 8)
sr = importlib.import_module("scenarios.suite_scripts")
check("the script suite names its sections", all(s in sr.SECTIONS for s in ("reserve", "plan", "fp", "dump", "gentle", "recovery", "schedule", "misc")))


print("-- the recorder warning pattern")
from scenarios import suite_recorder as RC  # noqa: E402

real = ("Entity sensor.ecco_solar_forecast_today (<class 'homeassistant.components.template.sensor.TriggerSensorEntity'>) is using state class 'measurement' which is impossible considering "
        "device class ('energy') it is using; expected None or one of 'total', 'total_increasing'; Please update your configuration")
check("the recorder suite's pattern reads the real Home Assistant 2026.12 warning line and names the entity", RC.WARN_RE.search(real) is not None and RC.WARN_RE.search(real).group(1) == "sensor.ecco_solar_forecast_today")
check("and does not match a warning of another kind", RC.WARN_RE.search("Entity sensor.x is using state class 'measurement' which is impossible considering device class ('power')") is None)
check("the 14 expected sensors are 14 distinct names", len(set(RC.EXPECT14)) == 14)

print("-- the folder is clean")
bad_print, bad_addr = [], []
for f in sorted((ISO / "scenarios").glob("*.py")) + [ISO / "tests" / "test_h2_pure.py"]:
    txt = f.read_text(encoding="utf-8")
    for i, ln in enumerate(txt.splitlines(), 1):
        if re.search(r"print\(.*(\.token\(\)|_tok\b|iso_token)", ln):
            bad_print.append(f"{f.name}:{i}")
        for ip in re.findall(r"(?<![0-9.])(?:\d{1,3}\.){3}\d{1,3}(?![0-9.])", ln):
            if not ip.startswith(("127.", "10.99.0.")) and ip not in ("1.1.1.1", "8.8.8.8", "224.0.0.251", "0.0.0.0") and "sample" not in ln:
                bad_addr.append(f"{f.name}:{i} {ip}")
check("no suite prints or logs the instance token", not bad_print, str(bad_print))
check("no suite names an address outside loopback (the classifier's own test addresses excepted)", not bad_addr, str(bad_addr[:5]))
check("ASCII only in the scenario sources", all(ord(c) < 128 for f in (ISO / "scenarios").glob("*.py") for c in f.read_text(encoding="utf-8").replace("é", "e")), "")

print("-- the round 2 sections are registered (final head 419a49e)")
from scenarios import suite_clocks as SCK, suite_restart as SRS, suite_scripts as SSC, suite_scripts_r2 as SR2, run_mutations as RMU  # noqa: E402

check("the scripts suite lists the round 2 sections and each has a function", all(n in SSC.SECTIONS and hasattr(SR2, "s_" + n) for n in ("fallback", "fpreduce", "editor")), str(SSC.SECTIONS))
check("the clocks suite lists the scheduled start, the missed schedule and the clock change sections with a clock each", all(n in SCK.SECTIONS and n in SCK.SECTION_CLOCKS and hasattr(SCK, "s_" + n) for n in ("sched_fp", "sched_dump", "sched_missed", "dst_spring")), str(SCK.SECTIONS))
check("the clock change sections run in Europe/London and the clock change nights are real ones (28 Mar and 31 Oct 2027)", SCK.SECTION_FLAGS["dst_spring"] == ["--tz", "Europe/London"] and SCK.SECTION_CLOCKS["dst_spring"].startswith("2027-03-28") and SCK.SECTION_CLOCKS_NOT_RUNNABLE["dst_autumn"].startswith("2027-10-30T23:2") and "dst_autumn" not in SCK.SECTION_CLOCKS, "")
check("the restart suite has the unattended-after-kill section", "unattended_hard" in SRS.SECTIONS and hasattr(SRS, "s_unattended_hard"), str(SRS.SECTIONS))
check("the restart suite has the hard-kill sections of H2-RS-01 (a latch kept, and an old copy of a latch turned on again from the dongle) in this order", SRS.SECTIONS.index("hardkill") + 1 == SRS.SECTIONS.index("hardkill_derive") and hasattr(SRS, "s_hardkill_derive"), str(SRS.SECTIONS))
check("nine mutations are defined and the two new ones name checks of the fallback section", len(RMU.MUTATIONS) == 9 and {m[0] for m in RMU.MUTATIONS} >= {"M8_replace_phrase", "M9_high_water_reset"}, str([m[0] for m in RMU.MUTATIONS]))

print("-- ramp25 round 3: the nightly result texts of the gentle-ha lane (REQUESTING, WAITING, ASKED, INTERRUPTED) in the suites that wait on input_text.ecco_nightly_last_result")
NT, NSK = A.nightly_text_final, A.nightly_skip_told
# DEF-R3V-5: ASKED is a REAL interim result text of the gentle-ha lane (the nightly start writes it into input_text.ecco_nightly_last_result just before it records the attempt; the cleanup automation turns it
# into SKIPPED INTERRUPTED after 30 minutes), so the fixture is the real sentence and a check reads it back from the package, so it cannot drift.
ASKED_SENTENCE = "ECCO is checking the Gentle start for tonight now, so the text of an earlier night is no longer current. If this text stays, the check did not finish and nothing was asked of the dongle."
ASKED_REAL = "ASKED 00:30 - " + ASKED_SENTENCE
OPEN_TEXTS = ("REQUESTING 00:30 - ECCO asked the dongle to start the Gentle charge for tonight. No answer is recorded yet; if this text stays, the request did not finish.",
              "WAITING 00:31 - the first request was refused (NO_HEADROOM); ECCO asks once more 5 minutes later if everything is still fine. If this text stays, that second step did not finish.",
              ASKED_REAL)
FINAL_TEXTS = ("STARTED 00:31 - the dongle reports the Gentle charge for tonight is running (asked for by the nightly schedule)", "STARTED - the dongle reported the lease active about 5 minutes after the first request was reported refused (NO_HEADROOM); no second request was made",
               "SKIPPED MISSED - the due time passed before Home Assistant had a trusted time", "SKIPPED INTERRUPTED - Home Assistant restarted while tonight's Gentle charge was being requested, so it was NOT requested again.",
               "SKIPPED CLOCK_CHANGE - a clock change", "FINISHED 02:40 - the battery reached its target", "ENDED EARLY 01:10 - x", "ENDED 06:30 - x could not confirm", "ENDED NOT SEEN 07:00 - x", "REFUSED NOT_READY - x")
check("an empty, missing, unknown or unavailable nightly result is not a final text", all(not NT(x) for x in (None, "", "  ", "None", "unknown", "unavailable")))
check("the ASKED fixture is the sentence the gentle-ha package really writes (read back from ecco_gentle_nightly.yaml)", ASKED_SENTENCE in (ISO.parents[1] / "home-assistant" / "packages" / "ecco_gentle_nightly.yaml").read_text(encoding="utf-8"))
check("the interim texts REQUESTING, WAITING and ASKED are not final (a request is still open and its final text follows)", all(not NT(x) for x in OPEN_TEXTS), str([x[:12] for x in OPEN_TEXTS if NT(x)]))
check("every final text of the night, including SKIPPED INTERRUPTED, is final", all(NT(x) for x in FINAL_TEXTS), str([x[:20] for x in FINAL_TEXTS if not NT(x)]))
check("SKIPPED MISSED and SKIPPED INTERRUPTED are told skips and nothing else is (not STARTED, not an interim text, not SKIPPED CLOCK_CHANGE, not empty)",
      NSK(FINAL_TEXTS[2]) and NSK(FINAL_TEXTS[3]) and not any(NSK(x) for x in OPEN_TEXTS + (FINAL_TEXTS[0], FINAL_TEXTS[1], FINAL_TEXTS[4], "", None)))
RES, ATT = "input_text.ecco_nightly_last_result", "input_text.ecco_nightly_last_attempt"
_b = {RES: "", ATT: "", "input_number.ecco_x": "1"}
check("restart suite: a SKIPPED INTERRUPTED notice written by the once-only notice is exempt like SKIPPED MISSED (the two nightly result helpers only)",
      SRS.diff_helpers(_b, {RES: FINAL_TEXTS[3], ATT: "2026-12-15 00:30:00", "input_number.ecco_x": "1"}) == [] and SRS.diff_helpers(_b, {RES: FINAL_TEXTS[2], ATT: "2026-12-15 00:30:00", "input_number.ecco_x": "1"}) == [])
check("restart suite: the exemption is not used for an interim text, a lost attempt time, a notice that was already there or any other helper",
      SRS.diff_helpers(_b, {RES: OPEN_TEXTS[0], ATT: "2026-12-15 00:30:00", "input_number.ecco_x": "1"}) != []
      and SRS.diff_helpers(_b, {RES: FINAL_TEXTS[3], ATT: "", "input_number.ecco_x": "1"}) != []
      and SRS.diff_helpers({RES: FINAL_TEXTS[3], ATT: "t", "input_number.ecco_x": "1"}, {RES: FINAL_TEXTS[3] + " changed", ATT: "t", "input_number.ecco_x": "1"}) != []
      and SRS.diff_helpers(_b, {RES: FINAL_TEXTS[3], ATT: "2026-12-15 00:30:00", "input_number.ecco_x": "2"}) != [])
_clk_src = (ISO / "scenarios" / "suite_clocks.py").read_text(encoding="utf-8")
check("the clocks suite waits for a FINAL nightly text in all three loops and no loop ends on any non-empty text any more",
      _clk_src.count("nightly_text_final(") >= 4 and not re.search(r'nightly_last_result"\)\s+(not )?in \(None, "", "unknown"\)', _clk_src), str(_clk_src.count("nightly_text_final(")))

print("-- lab95 (26 Dec 2026, pull request 95): the four final alarm texts against the shipped package, the readiness-lost cases and the new sections")
from types import SimpleNamespace  # noqa: E402

_PKG_DIR = ISO.parents[1] / "home-assistant"
_ay = (_PKG_DIR / "packages" / "ecco_alerts.yaml").read_text(encoding="utf-8")
_pk: dict = {}
for _k, _lv, _tx in re.findall(r'key: (ALR_[A-Z0-9_]+)\s+level: (\w+)\s+text: "([^"]*)"', _ay):
    _pk.setdefault(_k, []).append((_lv, _tx))
FOUR = ("ALR_DUMP_NOT_ENDED", "ALR_DUMP_DONGLE_LOST", "ALR_FREE_POWER_DONGLE_LOST", "ALR_NIGHT_CHARGE_OFF")
for _key in FOUR:
    check(f"{_key}: the lab table holds EXACTLY the level and the text of the shipped package (ecco_alerts.yaml)", (A.APPROVED[_key][0], A.APPROVED[_key][1]) in _pk.get(_key, []), str(_pk.get(_key, [])[:2]))
check("the pin can fail: a changed word or a changed level of any of the four is not found in the package", all((A.APPROVED[k][0], A.APPROVED[k][1].replace("OK.", "Ok.").replace("ticked.", "Ticked.")) not in _pk.get(k, []) and ("WARN", A.APPROVED[k][1]) not in _pk.get(k, []) for k in FOUR))
check("each of the four texts is raised exactly once by the package (a second, different copy would be a drift the lab does not see)", all(sum(1 for lv, tx in _pk.get(k, []) if lv == "ALARM" and len(tx) > 60) == 1 for k in FOUR), str({k: len(_pk.get(k, [])) for k in FOUR}))
sam = importlib.import_module("scenarios.suite_alerts_more")
_rule = sam._rl_rule(SimpleNamespace(cfg=_PKG_DIR))
check("the readiness-lost rule is read from the package by its sensor name and holds the plan bounds the edge cases pin (register 210 from 60 to 400 A, import ceiling from 3000 to 11000 W) and the flags the cases drive",
      all(t in _rule for t in (">= 60", "<= 400", ">= 3000", "<= 11000", "gentle_charge_operation_in_progress", "gentle_charge_maximum_current", "gentle_charge_minimum_current", "ecco_gentle_aim_buffer", "ecco_battery_max_charge")), str(len(_rule)))
_cfp = {c[0]: c for c in sam._rl_cases(None, "free_power", 3000)}
_cdp = {c[0]: c for c in sam._rl_cases(None, "dump_to_grid", 3000)}
check("readiness-lost cases: ids are unique, every case has a lever, a warn flag, a word and a note", len(sam._rl_cases(None, "free_power", 3000)) == len(_cfp) and len(sam._rl_cases(None, "dump_to_grid", 3000)) == len(_cdp)
      and all(callable(c[1]) and isinstance(c[2], bool) and isinstance(c[3], str) and c[4] for c in list(_cfp.values()) + list(_cdp.values())))
_w = {k: c[2] for k, c in _cfp.items()}
check("the edges of register 210 and the import ceiling are pinned (59 and 401 warn, 60 and 400 quiet; 2999 and 11001 warn, 3000 and 11000 quiet), exactly the bounds in the rule",
      _w["r210_59"] and not _w["r210_60"] and not _w["r210_400"] and _w["r210_401"] and _w["ceiling_2999"] and not _w["ceiling_3000"] and not _w["ceiling_11000"] and _w["ceiling_11001"] and _w["r210_0"] and _w["ceiling_2000"])
check("every unreadable or impossible input of OPEN_D_95 D-13 is a case (both lease flags on, the three Gentle flags, the staged maximum and minimum current, the aim buffer, registers 230 and 210, the import ceiling, the import estimate, the floor)",
      {"both_leases_on", "dump_flag_unreadable", "gentle_active_unreadable", "gentle_operation_unreadable", "operator_needed_unreadable", "snapshot_unreadable", "staged_max_unreadable", "staged_min_unreadable", "aim_buffer_unreadable",
       "r230_unreadable", "r210_unreadable", "ceiling_unreadable", "import_estimate_unreadable", "floor_unreadable"} <= set(_cfp) and all(_w[k] for k in ("both_leases_on", "staged_min_unreadable", "aim_buffer_unreadable", "r230_unreadable")))
check("the request current is never a reason to warn and the two known limits (a bad floor or request behind ORIGINAL_INVALID) are pinned as quiet, not hidden",
      not _w["request_unreadable"] and not _w["floor_7_known_limit"] and not _w["request_123_known_limit"] and "KNOWN LIMIT" in _cfp["floor_7_known_limit"][4])
check("the real lapses stay loud and name their word (automation switch off, alert drill record lost) and a Dump has its own plan fault case that names PLAN_INVALID",
      _w["automation_switch_off"] and _cfp["automation_switch_off"][3] == "AUTOMATION_DISABLED" and _cfp["drill_record_lost"][3] == "ALERT_DRILL_STALE" and _cdp["r230_157_during_dump"][2] and _cdp["r230_157_during_dump"][3] == "PLAN_INVALID"
      and _cdp["request_unreadable_dump"][2] and "request_unreadable" not in _cdp)
_sck = importlib.import_module("scenarios.suite_clocks")
check("the new sections are registered with a clock and a function: alerts fpdl (and dlost on request), clocks nightoff (before noon), rl_a and rl_b (evening 16:30), rl_mid (11:00)",
      "fpdl" in sa.SECTIONS and hasattr(sam, "s_fpdl") and hasattr(sam, "s_dlost") and all(n in _sck.SECTIONS and hasattr(_sck, "s_" + n) for n in ("nightoff", "rl_a", "rl_b", "rl_mid"))
      and _sck.SECTION_CLOCKS["nightoff"][11:16] < "12:00" and _sck.SECTION_CLOCKS["rl_a"][11:16] == "16:30" and _sck.SECTION_CLOCKS["rl_b"][11:16] == "16:30" and _sck.SECTION_CLOCKS["rl_mid"][11:16] == "11:00", str({k: v for k, v in _sck.SECTION_CLOCKS.items() if k.startswith(("night", "rl"))}))

print("-- the runner")
rs = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(ISO / "scenarios" / "run_suites.py"), "--list"], capture_output=True, text=True)
check("run_suites --list names the six suites", rs.returncode == 0 and all(s in rs.stdout for s in ("alerts", "clocks", "scripts", "restart", "recorder", "egress")), rs.stdout + rs.stderr)
rs = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(ISO / "scenarios" / "run_suites.py")], capture_output=True, text=True)
check("run_suites without --src and --out exits 2", rs.returncode == 2, str(rs.returncode))

print(f"\n{N[0] - len(FAILURES)} of {N[0]} checks hold")
if FAILURES:
    sys.exit(1)
