#!/usr/bin/env python3
"""fixfw3 (round 3 of the firmware lane): the MANUAL Sync Inverter Clock is closed as a route to grid charging (coordinator decision D4 of 15 Dec 2026, owner direction 6), and HA-ISO-12 is verified closed.

The REAL firmware lambdas run in the repository's simulators (registry/tests/_dump_sim.py with its transparent `ecco_r1::` pass-through, and the FB-D1 RTC rig registry/tests/_fbd1_harness.py: wall clock, an inverter clock model,
deferred FC16 writes, the 1 s RTC tick). The decision arithmetic itself (which Grid slot would run, the midnight wrap, the 300 s margin, the freshness of the inverter clock reading) is proven by
registry/tests/r1_runtime_harness.cpp (test_r1_runtime.py, scenario s_fw3_sync_guard and its mutants); this suite proves that the firmware calls it at EVERY manual route, with the right inputs, and obeys its answer.

  [1] the Sync Inverter Clock button: the guard is the LAST term of the admission (asked once per press, after the N8 refusal and after every legacy term), a refusal writes nothing, takes no lock and shows its own text;
  [2] a queued RETRY of a manual correction is asked again before it is dispatched (the time, the table or the inverter clock may have moved); a retry the guard admits is dispatched as before;
  [3] the AUTOMATIC corrector is not changed: it never asks the guard (it corrects towards true time; recorded as a residual path);
  [4] every read of the inverter clock reports to the runtime (a valid read: the uptime and the offset; a read that is not valid withdraws the previous one);
  [5] the route inventory: the only writer of registers 22..24 is write_inverter_rtc, executed from exactly two places (the manual button and the 1 s tick's dispatch), the guard is in both; the manual button entity is named by the
      reviewed dashboards only (no Home Assistant package, script, automation, card or integration presses it); the two historical firmware files are not flashable;
  [6] HA-ISO-12: the firmware's refusal of a TOU apply and of the register 244 apply under the R1 latch has its OWN owner text at all seven sites (closed in round 2; verified here, with the real scripts).

No I/O, no hardware. Writes nothing.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools"))
import _dump_sim as ds  # noqa: E402
import _fbd1_harness as X  # noqa: E402

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


FIRMWARE_PATH = ROOT / "firmware" / "ecco_clock_dongle_stage3_4_free_power.yaml"
FW = ds.load_firmware(FIRMWARE_PATH)
if not hasattr(ds.Entity, "current_option"):
    ds.Entity.current_option = lambda self: self.state  # a select keeps its option in .state (the Manual TOU suites do the same)
TEXT = FIRMWARE_PATH.read_text(encoding="utf-8")
SYNC_NAMES = ("r1_sync_blocked", "r1_sync_hold", "r1_sync_take_hold", "r1_sync_hold_text")


def sync_calls(sim) -> list:
    return [c for c in sim.D.r1.calls if c[0] in SYNC_NAMES]


def rig(**kw):
    s = X.make_rig(None, oracle=False, **kw)
    s.run_for(40_000)  # past the first reads of the 60 s RTC interval (its startup delay is 30 s)
    return s


def press(hold=False, take=False, blocked=False, poke=None):
    s = rig()
    s.D.r1.calls.clear()
    s.D.r1.sync_hold = hold
    s.D.r1.sync_take = take
    s.D.r1.sync_blocked = blocked
    for k, v in (poke or {}).items():
        s.poke(k, v)
    t = s.now_ms
    s.press_button("sync_inverter_clock")
    return s, t


# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# [1] the button
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
print("[1] the Sync Inverter Clock button asks the guard last, once per press")
s, t0 = press()
calls = sync_calls(s)
check("a press the guard admits: the N8 refusal is asked first, the new guard ONCE and LAST (nothing else of the sync family is asked), and the manual correction starts", calls == [("r1_sync_blocked",), ("r1_sync_hold",)] and bool(s.g["correction_is_manual"]) and bool(s.g["correction_in_progress"]), str(calls))
s.run_for(30_000)
check("... it writes the inverter clock ONCE (an FC16 to registers 22..24), verifies it and releases the lock: the old behaviour, byte for byte", len(s.rtc_write_attempts()) == 1 and s.g["corrections_since_boot"] == 1 and s.released(), str(s.flags()))

s, t0 = press(hold=True, take=True)
calls = sync_calls(s)
check("a press the guard REFUSES: the guard is asked once, then the else branch asks N8 again (not blocked), takes the hold mark ONCE and builds the owner text from the runtime's reason and slots", calls == [("r1_sync_blocked",), ("r1_sync_hold",), ("r1_sync_blocked",), ("r1_sync_take_hold",), ("r1_sync_hold_text", 0, 0)], str(calls))
s.run_for(30_000)
res = s.results(t0)
check("... NOTHING is written to the inverter, no correction lock is taken (correction_in_progress, correction_is_manual off), no failure is counted and no cooldown is armed", not s.rtc_write_attempts(t0) and not s.g["correction_in_progress"] and not s.g["correction_is_manual"] and s.g["failed_corrections"] == 0 and s.g["cooldown_until_ms"] == 0 and s.released(), str(s.flags()))
check("... the legacy sentences are not published for it ('Manual correction started', the N8 'a lease, an open obligation' text)", "Manual correction started" not in res and not any(r.startswith("Manual sync REFUSED - a lease") for r in res), str(res))

s, t0 = press(blocked=True)
calls = sync_calls(s)
check("the N8 refusal (a lease, an open obligation, the latch) keeps its own text and its place: the new guard is NOT asked when N8 refuses, and the hold mark is not taken", calls == [("r1_sync_blocked",), ("r1_sync_blocked",)] and any(r.startswith("Manual sync REFUSED - a lease, an open obligation or the recovery latch is active") for r in s.results(t0)), str(calls))
check("... nothing is written and no lock is taken", not s.rtc_write_attempts(t0) and not s.g["correction_in_progress"])

s, t0 = press(poke={"correction_in_progress": True})
calls = sync_calls(s)
check("a press that already fails an EARLIER term (a correction is already running) never asks the guard: it is the last term of the conjunction", ("r1_sync_hold",) not in calls and ("r1_sync_blocked",) in calls, str(calls))
check("... and the mark of an earlier refusal cannot leak into this press: the hold mark is only taken when the legacy N8 text did not apply, and take_hold answers False (the stub's default)", calls == [("r1_sync_blocked",), ("r1_sync_take_hold",)] and not any("Manual sync REFUSED" in r for r in s.results(t0)), str(calls))

cond = next(b for b in FW["button"] if b.get("id") == "sync_inverter_clock")["on_press"][0]["if"]["condition"]["lambda"]
terms = [x for x in re.split(r"&&", re.sub(r"//[^\n]*", "", cond).replace("return", "")) if x.strip()]
check("the admission lambda: every legacy term first, N8 second to last, the new guard LAST (the order is the order of the text)", terms[-1].strip().startswith("!ecco_r1::r1_sync_hold(") and terms[-2].strip().startswith("!ecco_r1::r1_sync_blocked(") and cond.count("r1_sync_hold(") == 1, str(terms[-3:]))

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# [2] the retry
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
print("[2] a queued retry of a manual correction is asked again")


def retry_rig():
    s = rig()
    X.bind_outcomes(s, X.outcomes(write=["ack_not_applied", "ok"]))  # the first write is acknowledged and ignored: the verification fails, a retry is queued
    s.D.r1.calls.clear()
    s.press_button("sync_inverter_clock")
    queued = X.run_until(s, lambda sm: sm.g["auto_sync_pending"] and sm.g["correction_attempt"] == 2, 60_000, 20)
    return s, queued


s, queued = retry_rig()
first = len(s.rtc_write_attempts())
check("precondition: the first manual write went out, its verification failed and the retry is queued (attempt 2, auto_sync_pending), the guard was asked once by the press", queued and first == 1 and s.g["correction_is_manual"] and sync_calls(s)[:2] == [("r1_sync_blocked",), ("r1_sync_hold",)], str(s.flags()))
s.D.r1.sync_hold = True   # between the press and the retry the table, the time or the inverter clock moved: the guard now refuses
s.D.r1.sync_take = True
s.D.r1.calls.clear()
t1 = s.now_ms
s.run_for(10_000)
check("the retry is asked again at the dispatch point of the 1 s tick: the guard, then the hold mark and the owner text (NOT the legacy 'Correction cancelled')", [c for c in sync_calls(s) if c[0] != "r1_sync_blocked"][:3] == [("r1_sync_hold",), ("r1_sync_take_hold",), ("r1_sync_hold_text", 0, 0)] and "Correction cancelled" not in s.results(t1), str(sync_calls(s)) + " " + str(s.results(t1)))
check("... NO second write is made, the correction is cancelled (the lock is released, the manual mark is off, no failure counted, no cooldown)", len(s.rtc_write_attempts()) == first and s.released() and not s.g["correction_is_manual"] and s.g["failed_corrections"] == 0 and s.g["cooldown_until_ms"] == 0, str(s.flags()))

s, queued = retry_rig()
s.D.r1.sync_hold = True   # a guard that refuses WITHOUT a mark (the stub's take answers False): the legacy cancel text stands
s.D.r1.sync_take = False
t1 = s.now_ms
s.run_for(10_000)
check("a refused retry whose hold mark was not set keeps the legacy text 'Correction cancelled' (that path is unchanged), and still writes nothing", queued and "Correction cancelled" in s.results(t1) and len(s.rtc_write_attempts()) == 1 and s.released())

s, queued = retry_rig()
s.D.r1.sync_hold = False  # the guard admits the retry
s.run_for(30_000)
check("a retry the guard ADMITS is dispatched as before: the second write goes out, the clock is verified and the lock is released", queued and len(s.rtc_write_attempts()) == 2 and s.g["corrections_since_boot"] == 1 and s.released(), str(s.flags()))

disp = [i for i in FW["interval"] if "Processing queued NTP clock correction" in str(i)]
dtext = str(disp[0]) if disp else ""
check("the dispatch condition asks the guard ONLY for a manual correction: '(!id(correction_is_manual) || !ecco_r1::r1_sync_hold(...))' is the last term, after the legacy ones", len(disp) == 1 and "(!id(correction_is_manual) || !ecco_r1::r1_sync_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts()))" in dtext
      and dtext.index("(id(correction_is_manual) || id(automatic_clock_sync).state)") < dtext.index("r1_sync_hold("))

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# [3] the automatic corrector
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
print("[3] the automatic corrector is not changed")
s = X.make_rig(None, oracle=False)   # the inverter clock is 75 s out, Automatic Clock Sync on, threshold 20 s
s.D.r1.sync_hold = True   # even a guard that refuses everything is never asked by the automatic path
s.D.r1.sync_take = True
done = X.run_until(s, lambda sm: sm.g["corrections_since_boot"] >= 1, 400_000, 100)
check("with the guard set to REFUSE everything the automatic corrector still corrects the clock (one write, verified), and never asks the guard, never takes a hold mark", done and len(s.rtc_write_attempts()) == 1 and not [c for c in s.D.r1.calls if c[0] in ("r1_sync_hold", "r1_sync_take_hold", "r1_sync_hold_text")], str(s.flags()) + str([c for c in s.D.r1.calls if c[0].startswith("r1_sync")]))
check("... the automatic correction is not manual", not s.g["correction_is_manual"] and s.released())

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# [4] the reads feed the runtime
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
print("[4] every read of the inverter clock reports to the runtime")
s = X.make_rig(None, oracle=False, auto_sync=False)   # no correction: the inverter stays 75 s behind
s.run_for(130_000)
notes = [c for c in s.D.r1.calls if c[0] in ("r1_note_inverter_clock", "r1_note_inverter_clock_invalid")]
valid = [c for c in notes if c[0] == "r1_note_inverter_clock"]
check("the 60 s RTC read reports each VALID read (uptime in ms and the offset inverter minus NTP, seconds: -75), each one right after the invalid-mark that every read starts with", len(valid) >= 2 and all(abs(c[2] + 75) <= 1 for c in valid)
      and all(notes[i][0] == "r1_note_inverter_clock_invalid" and notes[i + 1][0] == "r1_note_inverter_clock" for i in range(0, len(notes) - 1, 2)), str(notes[:6]))
check("... the uptime handed over is the uptime of the read (it grows by about 60 s from one read to the next)", len(valid) >= 2 and 55_000 <= valid[1][1] - valid[0][1] <= 65_000, str(valid[:3]))

s = X.make_rig(None, oracle=False, auto_sync=False)
s.inner_read_override = lambda a, c, v: [0xFFFF, 0xFFFF, 0xFFFF] if a == 22 else v   # the register image is not a valid time
s.run_for(130_000)
notes = [c[0] for c in s.D.r1.calls if c[0] in ("r1_note_inverter_clock", "r1_note_inverter_clock_invalid")]
check("a read whose register image is NOT a valid time withdraws the earlier reading and reports no valid one (the guard then treats the inverter clock as not read)", notes.count("r1_note_inverter_clock_invalid") >= 2 and "r1_note_inverter_clock" not in notes, str(notes))

s = X.make_rig(None, oracle=False, auto_sync=False, ntp=False)   # the dongle has no NTP time: the read cannot compute an offset
s.run_for(130_000)
notes = [c[0] for c in s.D.r1.calls if c[0] in ("r1_note_inverter_clock", "r1_note_inverter_clock_invalid")]
check("a read with NTP not synced reports no valid reading either (the offset is meaningless without the true time)", notes.count("r1_note_inverter_clock_invalid") >= 2 and "r1_note_inverter_clock" not in notes, str(notes))

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# [5] the route inventory
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
print("[5] the route inventory: every ECCO-offered writer of the inverter clock")
from analyze_write_surface import DEFAULT_FIRMWARE, analyze  # noqa: E402

res = analyze(DEFAULT_FIRMWARE)
rtc_writers = sorted((pp.kind, pp.name) for pp in res["paths"] if set(pp.written_addresses) & {22, 23, 24})
check("the write-surface analyzer finds exactly ONE writer of the inverter clock (registers 22..24): the script write_inverter_rtc (a new writer fails here until it is reviewed)", rtc_writers == [("script", "write_inverter_rtc")], str(rtc_writers))


def exec_sites(node, target, trail=()):
    """Where `script.execute` runs `target`: a list of (section, id or index)."""
    out = []
    if isinstance(node, dict):
        for k, v in node.items():
            hit = k == "script.execute" and (v == target or (isinstance(v, dict) and v.get("id") == target))
            if hit:
                out.append(trail)
            out += exec_sites(v, target, trail)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            label = v.get("id") if isinstance(v, dict) and v.get("id") else i
            out += exec_sites(v, target, trail + ((label,) if len(trail) < 2 else ()))
    return out


sites = []
for section in ("button", "interval", "script", "switch", "number", "select", "sensor", "binary_sensor", "text_sensor", "time", "esphome", "api", "wifi", "ota", "on_boot"):
    for tr in exec_sites({section: FW.get(section)} if FW.get(section) is not None else {}, "write_inverter_rtc", (section,)):
        sites.append(tr)
sites = sorted({(t[0], t[1] if len(t) > 1 else None) if t[0] != "interval" else ("interval", "1 s tick" if "Processing queued NTP clock correction" in str(FW["interval"][t[1]]) else str(t[1])) for t in sites}, key=str)
check("write_inverter_rtc is executed from exactly TWO places: the Sync Inverter Clock button (manual) and the 1 s tick's queued-correction dispatch (automatic, and the retries of a manual one)", sites == [("button", "sync_inverter_clock"), ("interval", "1 s tick")], str(sites))
check("... the text agrees: three occurrences of 'id: write_inverter_rtc' (the definition and the two executions)", TEXT.count("id: write_inverter_rtc") == 3)
check("the guard is named exactly twice in the firmware (the button's admission and the dispatch condition) and the runtime's record of the inverter clock exactly twice (valid and invalid)", TEXT.count("ecco_r1::r1_sync_hold(") == 2 and TEXT.count("ecco_r1::r1_note_inverter_clock(") == 1 and TEXT.count("ecco_r1::r1_note_inverter_clock_invalid(") == 1)
check("the API actions (the other way into the firmware) hold no clock write: the seven reviewed actions name neither the RTC script nor registers 22..24", all("write_inverter_rtc" not in str(a) and "sync_inverter_clock" not in str(a) for a in FW["api"]["actions"]))


def scan(roots, needle, skip_dirs=("node_modules", "tests", "test", "__pycache__", ".git", "preview", "docs", "dist-test")):
    hits = []
    for r in roots:
        base = ROOT / r
        if not base.exists():
            continue
        for dp, dns, fns in os.walk(base):
            dns[:] = [d for d in dns if d not in skip_dirs]
            for fn in fns:
                if fn.endswith((".yaml", ".yml", ".py", ".ts", ".js", ".mjs", ".json", ".ps1", ".psm1", ".html")):
                    p = Path(dp) / fn
                    try:
                        if needle in p.read_text(encoding="utf-8", errors="replace"):
                            hits.append(p.relative_to(ROOT).as_posix())
                    except OSError:
                        pass
    return sorted(hits)


named = scan(["home-assistant", "frontend", "custom_components", "intelligence", "ecco_core", "health", "influxdb", "deployment", "tools", "registry"], "sync_inverter_clock")
named = [h for h in named if not h.startswith(("registry/tests/", "tools/fbd1_soak", "tools/tests/", "tools/ui_rig/"))]
# part F (the isolated Home Assistant harness joined at 73e4475): the harness's SIMULATED dongle defines the entity (its entity list) and implements the button's simulated press (its model); it presses nothing on a
# real Home Assistant (its only press is the in-process unit test tools/ha_iso/tests/test_dongle_legacy.py, a tests folder). The two files are named exactly, so a third file of the harness that names the button
# (a scenario that presses it on a booted instance, for example) still fails this check.
check("outside the tests, the only files that name the manual sync button are the capability registry, the firmware areas map, the two reviewed dashboards that list it (the Overview and the Geek view) and the two files of the isolated-HA harness that define the SIMULATED button; NO Home Assistant package, script, automation, card, integration or tool presses it",
      named == ["home-assistant/dashboards/ecco_geek.yaml", "home-assistant/dashboards/ecco_pro.yaml", "registry/inverter_capabilities.yaml", "tools/firmware_areas.yaml",
                "tools/ha_iso/ecco_dongle_sim/entities.json", "tools/ha_iso/ecco_dongle_sim/model.py"], str(named))
presses = [h for h in scan(["home-assistant/packages", "frontend", "custom_components", "intelligence"], "button.press") if "sync" in (ROOT / h).read_text(encoding="utf-8", errors="replace").lower() and "ecco_clock_dongle_sync" in (ROOT / h).read_text(encoding="utf-8", errors="replace")]
check("no package, card or integration calls button.press on the sync entity (the only press is the owner's, from the two dashboards)", presses == [], str(presses))
docs = (ROOT / "docs" / "user" / "firmware.md").read_text(encoding="utf-8")
check("the two older firmware files (each carries its own Sync Inverter Clock button and RTC writer) are documented as HISTORICAL, do not flash, kept only as fixtures that offline tests read and hash (they are not an ECCO-offered route)",
      "`firmware/ecco_clock_dongle_stage3_2_manual_slot1.yaml`, `firmware/ecco_clock_dongle_stage3_3_manual_tou6.yaml` | **historical, do not flash**" in docs)
for legacy in ("ecco_clock_dongle_stage3_2_manual_slot1.yaml", "ecco_clock_dongle_stage3_3_manual_tou6.yaml"):
    lt = (ROOT / "firmware" / legacy).read_text(encoding="utf-8")
    check(f"{legacy} has no R1 runtime (nothing to guard with) and is untouched by this round (its hash is pinned by test_fallback_durable_model.py)", "ecco_r1::" not in lt and "r1_sync_hold" not in lt)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# [6] HA-ISO-12
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
print("[6] HA-ISO-12: the refusal under the R1 latch has its own owner text at all seven sites")
BANK_A = {
    230: 185, 232: 1, 244: 2,
    250: 100, 251: 200, 252: 300, 253: 400, 254: 500, 255: 600,
    **{256 + i: 3000 for i in range(6)}, **{268 + i: (80 if i == 0 else 5) for i in range(6)}, **{274 + i: (1 if i == 0 else 0) for i in range(6)},
}
STAGED = {1: (100, 200, 3000, 80), 2: (200, 300, 3000, 5), 3: (300, 400, 3000, 5), 4: (400, 500, 3000, 5), 5: (500, 600, 3000, 5), 6: (600, 100, 3000, 5)}
R1_BLOCKED_TEXT = "REJECTED - recovery is open (latch, pending, owed stop); nothing written. Latched: Restore the saved profile; else wait"   # fixfw6 (FW6-05 / VF-05): changed deliberately: the FW5 sentence advised "Restore the saved profile first", which is refused (NOT_TERMINAL) in the owed-stop state (no latch); 119 characters, the editor keeps 120
H1_TEXT = "the recovery manager holds an episode"
GENERIC = {n: f"staged Slot {n} values" for n in range(1, 7)}


def apply_blocked(n):
    sim = ds.Sim(FW)
    sim.scripts["poll_inverter_configuration"] = {"id": "poll_inverter_configuration", "then": []}
    sim.bank = dict(BANK_A)
    sim.g["manual_config_raw_cache_valid"] = True
    for r in [232, *range(250, 262), *range(268, 280)]:
        sim.g[f"manual_cfg_reg{r}_raw"] = BANK_A[r]
    sim.ent("configuration_online").set(True)
    sim.g[f"manual_slot{n}_staging_loaded"] = True
    start, end, power, soc = STAGED[n]
    sim.ent(f"manual_slot{n}_start_hhmm").set(start)
    sim.ent(f"manual_slot{n}_end_hhmm").set(end)
    sim.ent(f"manual_slot{n}_power").set(power)
    sim.ent(f"manual_slot{n}_soc").set(soc)
    sim.ent(f"manual_slot{n}_charge_source").set(ds.CStr("Grid"))
    sim.ent(f"manual_slot{n}_mode").set(ds.CStr("General"))
    sim.ent("manual_stage_grid_charge_enabled").set(True)
    sim.ent("manual_config_write_enable").set(True)
    sim.D.r1.editor_blocked = True
    sim.execute(f"apply_manual_slot{n}")
    return sim


for n in range(1, 7):
    sim = apply_blocked(n)
    got = str(sim.ent("manual_config_last_result").state)
    check(f"slot {n}: under the R1 latch (or a pending F4, an owed stop, an open record) the apply says WHY, not 'staged values failed validation', writes nothing and spends the arm", got == R1_BLOCKED_TEXT and not [e for e in sim.modbus_log if e[0] == "write"] and sim.ent("manual_config_write_enable").state is False, got)
sim = ds.Sim(FW)
sim.bank = dict(BANK_A)
sim.ent("configuration_online").set(True)
sim.g["reg244_staging_loaded"] = True
sim.ent("manual_reg244_staged_target").set(ds.CStr("Zero Export"))
sim.ent("manual_config_write_enable").set(True)
sim.D.r1.editor_blocked = True
sim.execute("apply_reg244_settings")
check("the register 244 apply: the same owner text under the latch", str(sim.ent("reg244_last_result").state) == R1_BLOCKED_TEXT and not [e for e in sim.modbus_log if e[0] == "write"], str(sim.ent("reg244_last_result").state))
check("the text is spelled out at exactly seven sites (six slot scripts and the register 244 apply), once each, ahead of the generic refusal of each chain", TEXT.count(R1_BLOCKED_TEXT) == 7 and all(TEXT.index(R1_BLOCKED_TEXT, i) < TEXT.index(GENERIC[n], i) for n, i in ((n, [m.start() for m in re.finditer(re.escape(R1_BLOCKED_TEXT), TEXT)][n - 1]) for n in range(1, 7))))
check("the wording of the isolated-Home-Assistant patch (HA-ISO-12 as written against cfe3643) is NOT in the firmware: one text, one owner, no unreachable second branch", H1_TEXT not in TEXT and "restore or re-activate in the Recovery panel first" not in TEXT)
check("the text is plain ASCII, at most 119 characters (the editor keeps 120; it was at most 255 before fixfw5), and names the causes (latch, pending stop, owed stop, open recovery) and what to do", all(32 <= ord(ch) <= 126 for ch in R1_BLOCKED_TEXT) and len(R1_BLOCKED_TEXT) <= 255 and len(R1_BLOCKED_TEXT) <= 119 and all(w in R1_BLOCKED_TEXT for w in ("latch", "pending", "owed stop", "recovery is open", "nothing written", "Restore the saved profile")))   # fixfw5: names the causes in 119 characters (the editor keeps 120)

print("")
if FAILURES:
    print(f"FAILED: {len(FAILURES)} check(s)")
    sys.exit(1)
print("PASS: the manual clock sync is closed as a route to grid charging, the automatic corrector is unchanged, HA-ISO-12 is closed")
