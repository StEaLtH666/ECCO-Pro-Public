# tools/ha_iso/scenarios: behaviour suites on the real Home Assistant (lane H2)

Everything here is SYNTHETIC and runs on loopback inside the offline network namespace of the `ecco-l3` distribution, on top of the lane-H1 harness
(`tools/ha_iso`: builder, simulated dongle, stubs). A suite drives the simulated dongle, the helpers and the webhook of a LOADED instance of the repository's packages and
reads back what the REAL engine did. Every result is class SIMULATED: a real Home Assistant engine, a simulated device. It is never evidence about the real dongle, inverter or site.

## One command per run

    PY = C:/Users/<WINDOWS_USER>/AppData/Local/Programs/Python/Python312/python.exe -I -B -X utf8      (set TEMP and TMP to your scratch folder first)
    PY tools/ha_iso/scenarios/run_suites.py --src rev:<repo>@<commit> --label L --out DIR [--suites alerts,scripts,restart,recorder,egress] [--only sec,sec] [--seed permissive_cfe3643]
    PY tools/ha_iso/scenarios/run_mutations.py --src rev:<repo>@<commit> --label L --out DIR [--only M1_wording,...]      (does a check FAIL when the package is wrong? M1..M9)
    PY tools/ha_iso/scenarios/run_patchproof.py --src rev:<repo>@<commit> --file packages/<name>.yaml=<patched file> --suite scripts --only gentle --label L --out DIR      (a proposed patch on a PATCHED COPY)
    PY tools/ha_iso/tests/test_h2_pure.py                                                                                     (offline: the oracle tables and the helpers; exit 0)

`run_suites.py` runs the offline checks and `check-sim` first, then for each suite: build one instance from the source, start it in the offline namespace at the suite's clock,
run the suite inside the distribution, stop the instance (always, by its pid file). The egress suite runs BESIDE the first other suite so that the instance is loaded. Exit code 0:
every check held; 1: a check failed; 2: a suite could not run; 3: the simulator's port basis is stale (read SIMCHECK first). Reports: `<suite>_<label>.json` and `.md` (every check with
its id, what was observed and what was expected) and `RUN_<label>.md`.
A lane other than h1 sets `ECCO_ISO_LANE`, `ECCO_ISO_PORTS` (the runner defaults are h2 and 18135,18136) and `ECCO_ISO_SCRATCH` (where `rev:` sources are exported).
Seeds: the permissive state of a source is a seed (`h1_reports/MKSEED.sh`); a seed made from another package set is reported by `build`.

## The suites (sections selected with --only)

| suite | what | sections |
|---|---|---|
| alerts | every alert condition raised on the real engine (event, level, latch family, critical or high or quiet push, wording against the APPROVED table, persistent notice, near misses, CLEAR); the raise script (duplicate guard, REPEAT, CLEAR, invalid calls, families, the phone target absent); the owner's reset; escalation timings (30 s, +60 s, +180 s), acknowledgement, no repeat after it, a real CRITICAL is never a drill; the drill; the one-loop rule; the runner webhook with the exact bodies of the runner emitter and the negative bodies; the dead-men; the resync after an automation reload; the 10-minute and 5-minute timers | cat, raise, reset, esc, drill, keeps, webhook, deadman, resync, long, import, outcome (the session-outcome restore-owed sensor of Free Power reads its own state: a refused Start keeps a standing notice, HF-4-R2; round 4: another refusal text and a dropped link keep it too), d10 (ALR_DUMP_DONGLE_LOST on the engine; with the cat case dump_not_ended; BUILT, NOT YET RUN on the engine) |
| scripts | the scripts of the packages through the real script integration with valid and invalid inputs, compared with the offline models (case tables copied from the offline suites); round 2: the fallback profile wrappers (REPLACE CORRUPT, the generation high water), the Free Power start REDUCED to the import headroom (FW2), the TOU editor end to end (review, phrase, apply, the firmware's WS-02 guard on a running Grid slot) | inventory, reserve, plan, fp, dump, gentle, recovery, schedule, misc, ids, fallback, fpreduce, editor |
| restart | graceful and kill -9 restarts at chosen states: helpers restored, spurious alerts, the latch, the time trust and the gates, the owner notice, the recorder after a hard kill, a lease open; round 2: the unattended readiness after a kill -9 (H2-INFO-3); 25 Dec 2026 (H2-RS-01): a latch set just before a kill -9 is kept, a reset one stays reset, an OLD copy of a latch in the restore state is turned on again from the dongle's own recovery latch, and a start never clears a latch (hardkill_derive) | quiet, latched, hardkill, hardkill_derive, recorder, lease, unattended, unattended_hard (and smartdeye on its own build) |
| recorder | the power series write history and statistics, the energy counters are total_increasing, the 14 state class warnings | series, counters, warnings, dynamic |
| egress | every socket of the instance's namespace for 10 minutes: loopback only | watch |
| clocks | automations under fixed simulated clocks (each section its own instance): the minute ticks, the time trust, the nightly start at 00:30, the window edges, Skip tonight to 07:00, a new installation; round 2: a scheduled Free Power and Dump to Grid start at a clock time (time trigger, arm validation, R9 capture), a schedule whose time falls while Home Assistant is down (MISSED), the spring clock change night in Europe/London (the nightly start tells CLOCK_CHANGE, a skipped schedule time is refused; the autumn night is defined but NOT runnable on a shifted clock: Home Assistant under time_machine reads a naive local text as UTC, see suite_clocks.py) | ticks, trust, night, missed, skip, fresh, edge_a, edge_b, edge_c, edge_late, sched_fp, sched_dump, sched_missed, dst_spring |

## Evidence rules

* The ORACLE of a check is named in it: the offline suite and section (`test_ecco_alert_path.py [7]`, `test_ecco_reserve_control.py sc_table`), or the approved wording tables in
  `alertlib.APPROVED` (written from the owner-approved wording of 14 Dec 2026, not read from the package). A disagreement is a DEFECT in the model or in the package.
* A lever that the simulated dongle does not offer is a raw state write (REST) on the dongle's entity: it stands until the simulator writes that entity again. The levers are named per case.
* The notify capture (`notify.mobile_app_owner_phone`) stands for the Companion app: it proves what Home Assistant SENT (title, message, data with the channel, priority, tag, ACK action),
  not what a phone does with it.
* Time is real: the escalation, dead-man and 10 minute tests wait in real time (the simulated clock ticks at the real rate). The long section of the alerts suite takes about 11 minutes.
* A mutation that survives means a check is too weak: fix the check.
