# ecco_sim: the simulator for the isolated Home Assistant of the render rig

SYNTHETIC DATA, NOT A LIVE SYSTEM. Source only. **RUN** in the isolated Home Assistant 2026.12.2 of lane D2 (14 Dec 2026): the glue and the seed tool have run against the real engine and
recorder (see ISO_d.md of that lane). The pure modules are unit-tested (`python -I -B -X utf8 tools/ui_rig/ecco_sim/tests/test_ecco_sim.py`); `custom_components/ecco_sim/__init__.py` and
`seed/seed_history.py write_recorder` are the only files that touch Home Assistant. This integration lives in the isolated instance's config folder only. It is never installed on a real site.

## What it does

* Sets the state of every simulated entity with `hass.states.async_set` from the scenario table `data/scenarios.json` (the 219 ids of the data map plus the ids of the existing
  cards; 22 scenarios: the 17 states of UI_SPEC 4.5, the Intelligence variants, the install-day case where a never-pressed button reads `unknown`).
  The file is GENERATED from the one table in `lib/entities.mjs` and `lib/scenarios.mjs`: `node tools/ui_rig/cli.mjs export-scenarios`. A test fails when it is stale.
* Switches scenario with the service `ecco_sim.set_scenario` (`scenario: gentle_running`) or the helper `input_select.ecco_sim_scenario`; `ecco_sim.reset` removes every entity.
* Answers service calls of the cards (a trusted tap on STOP GRID CHARGING, a guarded start, a helper write) in `answers.py`: STOP always works and leaves a recovery waiting; a
  guarded start is refused with the dongle's own words (UI_SPEC 5.1.5, `refusals.py`) when the scenario says so; a helper write patches the helper. Nothing leaves the machine.
* The seed tool writes the history first: `seed/seed_history.py` (eight days of five-minute rows for the five power series, six `total_increasing` counters with a year of hourly and a
  year of daily statistics) through the recorder's own table classes, never hand-written SQL, from the venv of the isolated instance, with Home Assistant STOPPED.

## Install into the isolated instance

Use the scripts of `tools/ui_rig/iso/` (they copy this folder into the instance's `config/custom_components/`, write the configuration, seed the recorder and start Home Assistant on the
fixed clock). By hand, the configuration is:

```yaml
ecco_sim:
  skip_entities:            # entities that a real integration of the instance provides: the sim leaves them alone
    - sun.sun
    - weather.forecast_home # a template weather entity with a daily and hourly forecast
```

* Do NOT use `default_config`. Home Assistant 2026.12 still sets up its default integrations (script, button, input_*, automation, ...), which register their services for THEIR OWN
  entities; the simulated entities are plain states, so the sim registers its handler OVER those services (the manifest orders it after them). No real helper or script exists in the instance.
* The scenario helper `input_select.ecco_sim_scenario` and `sensor.ecco_sim_scenario_info` (attributes `now_ms`, `now_iso`, `label`) are plain states; switch scenario with the service
  `ecco_sim.set_scenario` (`scenario: gentle_running`). `ecco_sim.set_states` patches single states (used by the hosting probe), `ecco_sim.reset` removes every simulated entity.
* Every state gets the last-updated time its scenario asks for (the scenario moment minus its `ageS`): a stale reading is stale to the second whatever the server clock says.
* Seeding: `seed/seed_history.py --write` runs with Home Assistant STOPPED, from the instance's venv, on a database Home Assistant created itself (it refuses another schema version). It writes
  eight days of five-minute states (with their attributes), hourly statistics (mean, minimum, maximum) of the power series and the battery level, and the six energy counters in ONE running sum
  (a year of hourly rows after a year of daily rows) that ends on the counter's own state, so the recorder's next compile continues it without a jump. The hour that holds `now` and the one before are
  left to the recorder. The lifetime counters of the scenario table start at 30,000 kWh so that two seeded years fit under them.

## What is not solved here

* **The clock.** The instance runs under a fixed, ticking clock (`iso/run_hass.py --clock`, time_machine) at ONE scenario moment (the base moment, 12 Dec 2026 15:00 UTC). The 22 scenarios sit at 11 different
  moments: the page under test runs on the scenario moment through an offset clock of the browser and every state timestamp is relative to the scenario moment, so the two agree; but the recorder
  history ends at the instance's own moment, so a chart opened in a scenario of a later moment shows no data after 15:00 on 12 Dec.
* A state set by `states.async_set` has no entity registry entry, so the frontend shows it without a device or area; real helper entities (`input_*`) are not created.
* The values of entities the data map does not define (the six `_mode` strings, the options of `input_select.ecco_gentle_target_source`) are assumptions.
