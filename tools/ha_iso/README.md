# tools/ha_iso: the isolated Home Assistant harness (lane H1)

Everything here is SYNTHETIC and runs on loopback only. It drives a real Home Assistant (2026.12.x on Python 3.14) inside the
`ecco-l3` WSL distribution, with the repository's packages loaded and a simulated dongle (`ecco_dongle_sim`) in place of the real
one. Every observation is class SIMULATED: a real engine, a simulated device. It is never evidence about the live system.

Nothing in this folder talks to a live Home Assistant, dongle, inverter or InfluxDB, and no command here writes outside the lane
directory `/home/ecco-l3/iso-ha/lanes/<lane>/` (the shared venv, the standalone Python and the coordinator's instance are read-only
to it). Home Assistant is always started with `--skip-pip` (no run-time installs) and without `default_config`.

## Layout

| path | what |
|---|---|
| `iso.py` | the Windows-side driver (stdlib only): forwards a command into the distribution, exports a commit tree, translates paths |
| `ecco_iso/` | the harness, run inside the distribution with the shared venv's Python |
| `ecco_iso/build.py` | config builder (package source, includes/excludes, test secrets, ports, dashboards, simulator) |
| `ecco_iso/proc.py` | start, stop, restart by pid file; readiness and settle waits |
| `ecco_iso/client.py` | loopback REST and websocket client (`Ha`), onboarding |
| `ecco_iso/logs.py` | log parsing and classification (OURS / HARNESS / HA_NOISE / ENVIRONMENT / UNCLASSIFIED) |
| `ecco_iso/report.py` | load report and restart probe |
| `ecco_iso/yamlscan.py`, `merge_validator.py` | the package-merge validator (plain YAML versus Home Assistant's merge) |
| `ecco_iso/declared.py` | the entities a package set declares |
| `ecco_iso/matrix.py`, `inventory.py`, `selftest_sim.py` | the unavailable-entity matrix, the entity availability inventory, the live selftest of the simulator |
| `ecco_dongle_sim/` | the dongle simulator custom component (section below); `r1.py` the R1 runtime port, `legacy.py` the installed behaviours, `_models.py` the model imports |
| `ecco_ext_stubs/` | synthetic tariff, forecast and weather inputs (section below) |
| `ecco_iso/profiles.py`, `failopen.py`, `guarded.py`, `dashboards.py` | owner profiles, the fail-open matrix, the guarded start scripts under input faults, the dashboard read-back |
| `ecco_iso/simcheck.py`, `ecco_dongle_sim/PORT_BASIS.json` | `check-sim`: the simulator's port basis (sha256 of the firmware files it was last made to agree with) against a source |
| `gen_dongle_entities.py` | regenerates `ecco_dongle_sim/entities.json` from the firmware YAML |
| `tests/` | offline tests (`test_ha_iso_pure.py` runs anywhere with PyYAML; the others run in the distribution) |

## Commands

Run from anywhere (the driver finds itself). `PY` is `C:/Users/<WINDOWS_USER>/AppData/Local/Programs/Python/Python312/python.exe -I -B -X utf8`.
Set `TEMP` and `TMP` to your lane's scratch folder first.

    PY tools/ha_iso/iso.py build --name inst --port 18131 --src <worktree> [--sim --scenario normal_night] [--dashboards]
                                 [--include GLOB]... [--exclude GLOB]... [--custom ecco_intelligence] [--extra-yaml FILE]
    PY tools/ha_iso/iso.py build --name inst --port 18131 --src rev:C:/ECCO/workstreams/v1-rc-int@d61ffb4     (a commit tree)
    PY tools/ha_iso/iso.py start --name inst [--clock 2026-12-13T02:10:00+00:00]     (waits for RUNNING and for the entity count to settle)
    PY tools/ha_iso/iso.py stop --name inst            (SIGTERM to the pid in the pid file, after verifying the process is ours)
    PY tools/ha_iso/iso.py restart --name inst         status | states [--prefix sensor.ecco_] | registry | logs [--boot K --level ERROR]
    PY tools/ha_iso/iso.py call --name inst DOMAIN SERVICE '{"entity_id": "..."}'     template --name inst "{{ states('x') }}"
    PY tools/ha_iso/iso.py ws --name inst '{"type":"get_config"}'          webhook-id --name inst  (the TEST webhook id of the instance)
    PY tools/ha_iso/iso.py report-load --name inst --out DIR --label A [--restart]
    PY tools/ha_iso/iso.py validate-merge --name inst --out DIR --label A [--dashboards-from <dashboards dir>]
    PY tools/ha_iso/iso.py inventory --name inst --src <package source dir> --out DIR --label A
    PY tools/ha_iso/iso.py matrix --name inst --out DIR --label A [--scenario S] [--limit K] [--condition unavailable]...
    PY tools/ha_iso/iso.py selftest-sim --name inst           sync-sim --name inst           gen-entities --src <root> --out <entities.json>
    PY tools/ha_iso/iso.py source-report --label A --src rev:<repo>@<commit> --out DIR     (the whole load test of one source, about 2 minutes)
    PY tools/ha_iso/iso.py check-sim --src rev:<repo>@<commit> [--out DIR --label L]        (no instance: does the simulator's port basis match the firmware of that source? exit 3 when it does not)
    PY tools/ha_iso/iso.py probe --name inst --out DIR --label L [--only KEY]... [--condition unavailable]...     (the gates and readiness words 3, 10, 30 and 65 s after one dongle entity went away)
    PY tools/ha_iso/iso.py guarded|failopen [--restrictive S]...|matrix [--global] [--only ENTITY_ID]... --name inst --out DIR --label L        (the matrices; one instance, a permissive baseline from `profile` or a seed)

`--lane` (default `h1`) and `--name` pick `/home/ecco-l3/iso-ha/lanes/<lane>/<name>/` with `config/` (the Home Assistant config dir,
including `.iso_token`, the TEST credential of that instance: never print or copy it) and `run/` (pid, `stdout.log`, `boot<N>.log`
of every earlier boot, `manifest.json` with the source, the package digest and the flags). Ports are checked against the lane's
allocation (`ECCO_ISO_PORTS` overrides it for another lane). One instance per `--name`; `build` refuses while a pid file exists.

## Ready-made lane use from Python (inside the distribution)

    from ecco_iso.client import Ha
    ha = Ha("/home/ecco-l3/iso-ha/lanes/h1/inst/config", 18131)
    ha.states(); ha.call("script", "turn_on", {...}); ha.template("{{ ... }}"); ha.ws({"type": "..."}); ha.webhook(id, body)

## Notes and traps

* A package is MERGED into the configuration, not copied; `homeassistant.config._recursive_merge` skips empty mappings and drops
  falsy list items. `merge_validator` reports every place where that changes a package (the `boolean: {}` selector of
  `script.ecco_alert_reset` is the known case). See `ecco_iso/yamlscan.py`.
* `ecco_battery_outlook_influx.yaml` is excluded by default: it queries a real database host.
* A permit is judged by the fail-open matrix only if its baseline word is OK-class (`matrix.OK_WORDS`: ok, ready, allowed, healthy, trusted, ATTENDED_READY, UNATTENDED_READY, CLEAR, IN_SYNC ...). A new permit word has to be added there,
  or the matrix never tests it (the readiness gate and the schedule gates were missing until 14 Dec 2026).
* Every scenario load (`ecco_dongle_sim.load_scenario`) resets the simulated dongle, including the owner's Dump stop SOC number: the matrices call `profiles.restage` afterwards.
* The permits of the packages reopen by their own delays after a perturbation (60 s trust sensors, up to 5 minutes for the time-triggered TOU templates, 10 minutes for the legacy-writers stage): a step that reads a
  permit while it is still reopening charges the reopening to the wrong entity. The matrices wait for a fully permissive baseline and hold a recovering permit back; a new matrix must do the same.
* A boot without `--skip-pip` made Home Assistant try to install two sdists for `assist_pipeline` (the build failed, nothing was
  installed). `run_hass.py` now always passes `--skip-pip`; `assist_pipeline` and `ffmpeg` errors in a log are ENVIRONMENT.

## Dongle simulator (ecco_dongle_sim)

A custom integration with one device and 454 entities of the real platforms (sensor, binary_sensor, number, select, switch, button), generated
from the firmware YAML so ids, units, device and state classes, options and ranges are the firmware's. Its behaviour is a PORT of what the firmware does that
Home Assistant can see, driven by the repository's own pure models (`registry/`): `r1.py` is the R1 runtime (the URM machine executed against a simulated register
file the way `ecco_r1_runtime.h` does, the readiness text FW-031, `recovery_execute` with the firmware's refusal tokens, CT trust, the protection response and its step-down,
dead-man, grid loss, END and END AND KEEP); `legacy.py` is the installed behaviour (the clock texts the time-trust package needs, Free Power, Dump to Grid, the manual TOU
staging with its refusal chain, the Gentle texts, the profile texts in the grammar of `fallback_capture.py`); `model.py` holds the state, the scenario loader, the Gentle
lease and the physics. Every behaviour is labelled DOCUMENTED, CODE-DERIVED or ASSUMED (`BEHAVIOURS` in `model.py`, also `ecco_dongle_sim.describe`). An ASSUMED behaviour is
a stand-in and never evidence of what the firmware does. The API actions are registered as `esphome.ecco_clock_dongle_<action>` with strict argument checking like the real
ESPHome integration; `notify.mobile_app_owner_phone` is a capture that records every call with its data.

Scenarios (`scenarios.py`): normal_night, normal_day, supervision_startup, supervision_suspect, supervision_lost, supervised_fresh, native_charge_185, gentle_lease_120, ct_stale,
clock_untrusted, grid_outage, profile_missing, recovery_latched, telemetry_offline, dongle_unavailable. Control services (domain `ecco_dongle_sim`): load_scenario, set_values,
set_condition (unavailable / unknown / stale), state, command_log, notify_log, clear_logs, inject_fault (f4_write_fail, f4_read_fail, read_fail, write_fail, commit_fail, bus_free),
publish_clocks (force the next publication of every clock text), describe. Options of the `ecco_dongle_sim:` block (`--sim-option key=json`): `scenario`, `tz` (follows `--tz`),
`time_pub_s` (the NTP and inverter time texts: 60 s like the firmware; 15 gets the time-trust package to TRUSTED in about 30 s), `telemetry_pub_s`.
Engine flags added with the port of firmware rounds 3 and 4 (`set_values` with `engine`, or a scenario's `flags`): `battery_cover_w` (the house load the battery covers while no grid charge runs, the evening case of FW4-02: the CT then reads the house load less this, the battery output power reads it, and the cover stops when a charge starts; ASSUMED physics), `battery_state` (`normal`, `stale` or `unknown`: the battery output power reading that every step which starts or resumes grid charging counts), `inverter_clock_frozen` (no read of the inverter clock arrives, so the manual clock sync cannot tell after 90 s; FW3) and `durable_lost` (a boot with an unreadable recovery store; FW4-08).
Add an entity: `entities_extra.json` (or regenerate from the firmware), a baseline rule in `scenarios.py`, then `sync-sim`.
Entity list: `build --sim` GENERATES the instance's `entities.json` from the firmware YAML of the source (`firmware/ecco_clock_dongle_stage3_4_free_power.yaml`, exported with a `rev:` source), so a firmware that adds, removes or
changes an entity is followed with no manual step (`<instance>/config/custom_components/ecco_dongle_sim/ENTITIES_SOURCE.json` says what was done); a source without firmware keeps the bundled list.
Port basis: the BEHAVIOUR of the simulator is a port of `firmware/include/*.h` and the YAML lambdas; `PORT_BASIS.json` (shipped with the simulator) holds the sha256 of every firmware file as it was when the port was last made
to agree (the firmware commit named in PORT_BASIS.json: dev/v1-fw5, round 5 of the firmware lane, the part G review fixes on top of dev/v1-rc 9a8ef71 (basis 1ac5070 after FW2, FW3, FW4 and ED-01, ported by lane SIMPORT on 15 Dec 2026), ported by lane FW5 on 15 Dec 2026; `check-sim` against it exits 0). `check-sim --src <source>` names every file that differs, new or missing, and the entity differences: a changed header means the ported behaviours (`ecco_dongle_sim.describe`, label CODE-DERIVED from a header)
may lag, so read `git diff <basis commit> <commit> -- firmware/include firmware/*.yaml` before treating a simulated result as evidence about that firmware. The models of `registry/` are NOT ported: they are copied from the source at build.
Tests: `tests/test_dongle_model.py`, `tests/test_dongle_legacy.py`, `tests/test_dongle_cfe.py`, `tests/test_dongle_fw2.py`, `tests/test_dongle_fw4.py`, `tests/test_dongle_fw5.py` and `tests/test_dongle_fw6.py` (the model, no Home Assistant; `test_dongle_fw4.py` pins the ported behaviours of firmware rounds 3 and 4 and `test_dongle_fw5.py` those of round 5 and `test_dongle_fw6.py` those of round 6 (the idle re-tick, the Generator source bit, the recovery sentence, the override text) with the golden vectors of the firmware lanes, and runs against an older simulator folder with `ECCO_SIM_DIR` to show which checks fail there; `ECCO_SIM_REGISTRY=<exported tree>/registry` runs them against another source's models: the checks that need
the cfe3643 urm_model are SKIPPED, never failed, on an older registry), `selftest-sim [--deep]` (inside a booted instance).
Offline root: `tools/ha_iso/tests` is listed in `tools/offline_test_roots.txt` (since the part F integration of the release candidate), so `python tools/run_offline_tests.py --root tools/ha_iso/tests` and CI run its eight
suites (no Home Assistant, no WSL, no network; the harness commands above are NOT run by CI). Two scanners of the same class exist: the repository suite `home-assistant/tests/test_ha_package_merge_safe.py` (HA-ISO-01, part D)
scans every package of `home-assistant/packages` in CI with a model of Home Assistant's package merge recalled from the lane H1 measurement, and `ecco_iso/yamlscan.py` here is the harness's own copy of that class (it also
reports a scalar key defined twice across packages, which the repository suite does not) that `validate-merge` proves against the REAL merge of a booted instance; the two are not shared code and must agree on the class.

## External inputs (ecco_ext_stubs) and owner profiles

`--stubs` installs `ecco_ext_stubs` (synthetic Octopus tariff sensors and next-day and current-day rate events with `rates`, `min_rate`, `max_rate` and `tariff_code`, Forecast.Solar and Solcast sensors, `weather.forecast_home`) and the core `sun`
integration, with the PLACEHOLDER entity ids the packages read; services `ecco_ext_stubs.set_profile` (winter_night, winter_day, no_forecast, tariff_unavailable,
all_unavailable), `set`, `describe`. `profile --profile permissive_attended|permissive_unattended` sets the owner-side helpers so that the readiness gates OPEN (the gates are
restrictive by default; the 10-minute delay of the legacy-writers stage is real and is waited for; the plan needs a night clock: start with `--clock 2026-12-15T02:10:00+00:00`).
`failopen` runs the fail-open matrix from that permissive baseline (an output that stays open when its input is gone), `failopen --restrictive S` from restrictive scenarios
(an output that opens when its input is gone). `dashboards` reads the hosted dashboards back. `--www SRC::NAME` and `--resource URL` host built card bundles (never committed).
`guarded` runs each guarded start script (Free Power, Dump to Grid, Gentle) with each input it depends on unavailable / unknown and reports any start (FAIL_OPEN), the words left and any log
error. `snapshot-state --name N --label L` (instance stopped) saves the restore state AND the entity registry of the YAML-defined entities plus `source.json` (which package set it came from); `build --seed L` starts a new instance already permissive (the 10-minute delay is not repeated)
and WARNS when the seed was made from another package set or holds a script registered under an id that is not `script.<key>` (Home Assistant keeps a registered entity id: an instance that ever ran a package in which a script failed validation registered it under an id derived from its alias, and keeps that id after the package is fixed).
Make the seed from an instance built from the SAME source.
The simulated dongle is a SEPARATE device: it keeps its state (lease, latch, register file, challenge, uptime clock) while Home Assistant restarts (`.storage/ecco_dongle_sim.state`,
saved every 5 s and at the final write; `persist: false` turns it off; a `load_scenario` call replaces the state).
`--custom-kit DIR` installs a kit built by `tools/build_ha_integration.py` (the intelligence component, whose config entry the harness creates after start).

## Isolation

`run_hass.py` installs a guard before Home Assistant is imported: every non-loopback connect, send and host-name lookup in the process is refused and
written to `run/isolation_guard.log` (the load report prints it); `proc.start` runs a guard self-test first and refuses to start Home Assistant when it
fails. After each start the harness promotes the pending http config (Home Assistant 2026.12 otherwise reverts to the default all-interface config and
restarts after 5 minutes) and deletes or disables the default network entries (radio_browser, google_translate, shopping_list, marketplace, analytics).
The guard is a Python-level control. The kernel-level route is the DEFAULT (`build` marks the instance; `--no-netns` opts out): `start` then runs the coordinator's `ha_offline_start.sh` (Home Assistant inside
`unshare -rn`, loopback only, published through a unix-socket relay; the tool refuses to start when a public address is reachable from the namespace and checks the egress again
from inside the running namespace) and `stop` runs `ha_offline_stop.sh`. `tests/live_harness_smoke.py [--no-netns]` is the live test of the harness itself (proven 14 Dec 2026: 12 of 12 PASS through the offline namespace, 70 s).
