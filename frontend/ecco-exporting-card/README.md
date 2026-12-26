# ECCO Exporting card

The master Exporting card of the ECCO dashboards (UI_SPEC 3.4.1): **Dump to Grid**, down to a stop level you choose. A compact head (state pill, one
headline, one sub-line, a 44 px expander) that opens by itself when something is armed, scheduled, running, held or has failed. Offline and unreleased:
nothing here is installed or connected to Home Assistant.

It is a thin Lit element over `src/core.ts` (tested in node) and the session kit (`../ecco-session-kit`), which re-hosts the orchestration of the
Energy Actions card. No new backend and no new write path: it calls only the guarded services below.

## The seven states

| State | Headline | Controls |
|---|---|---|
| idle | Nothing is exporting. | Arm Dump to Grid, Start now |
| planned | Export starts Sun 13 Dec 16:30: 2.0 kW down to 30 %, up to 40 min. | Cancel |
| running | Exporting 2.0 kW. Battery 52 %, stops at 30 %. 25m 00s left. | End and restore settings (tap again to confirm) |
| held | Held: {Hold battery is on / Skip tonight is on / a recovery is open / the Home Assistant link is not steady / ...}. | none needed |
| stopped | Export ended: stopped for safety. | none |
| needs you | Export needs you. Your settings may not be back to normal and ECCO will not retry by itself. | none (no recovery control on Production) |
| unknown | Dump to Grid cannot be read right now. Nothing will start. | none |

Figures carry their kind (Measured, Reported, Setting, Estimate); an estimate has a tilde and says "about"; a figure with no source says so. The export
power and stop level shown while running are the LATCHED ones, never the staged numbers. The stop-level slider (10 to 90 %, refused not clamped) carries a
read-only amber mark at your reserve, with the standing line "Your reserve is a planning limit inside ECCO. It is not a guaranteed emergency reserve ..."
once, next to it. The card never writes the reserve.

## What it can call (`isSessionCall` of the kit: the strictest list of the build)

`switch.turn_on` / `turn_off` of the Dump to Grid write-enable arm; `script.turn_on` of the **guarded start** (`dump_to_grid.guarded_start`; with no valid
script id there is no Start at all) and of the schedule cancel; `button.press` of End and restore; `number.set_value` of the staged power, stop level and
duration (hard ranges); `input_boolean.turn_on`, `input_datetime.set_datetime` and `input_number.set_value` of the schedule helpers. Nothing else, and no
recovery control. A hand-built bad call is dropped and counted.

## Configuration

See `examples/ecco-exporting-example.yaml`. The `dump_to_grid:` block (with its `schedule:` and `guarded_start:`) is the Energy Actions card's own; the
optional `free_power:` block and `gentle:` flags feed only the interlock; `sources:` names the optional entities (the dongle's start inhibit list and
acknowledgement, the meter, the capacity and efficiency, the export rate, the control state and recovery state that open the card by the shared attention
rule). The effective reserve and the export hold are the plan backend's fixed ids, taken from the Energy Actions card's own constants.

`surface: flat` (own card, follows the Home Assistant theme) or `dock` (heavy glass, hosted by the scene shell, always Night). `open: auto | true | false`.

### Ready only when it can start (UI5)

The pill says **Ready** only when an export could really start. A start condition that does not hold, or that is configured and cannot be read, turns it into Held with the reason in words; an idle card whose start would not go through (the guarded start is not set up, the stop level is below your reserve, or the export would run into a charging slot of the inverter or start within 5 minutes after it) says **Not ready** with the reason. Nothing here turns a control on: it only ever adds a reason.

The optional start conditions are `sources:` keys (all entity ids, none defaulted): `telemetry_online` (must read on), `configuration_online` (on), `time_trusted` (on), `rtc_correction` (off), `manual_write` (off) and `start_gate` (the Home Assistant export start gate, `binary_sensor.ecco_export_start_allowed`, when that package is installed: it must read on, and its `blocked_by` list is said in words). The optional top-level `device:` (the dongle's name, the same as the Charging card's) lets the card read the six inverter slots for the charging-slot rule above.

### The export limits (23 Dec 2026)

Four optional `sources:` keys let the card show and judge the Dump to Grid limits (entity ids, none defaulted):
`limits_state` (`sensor.ecco_dump_limits_state`: VALID, NOT CONFIGURED, INVALID ...; its attributes carry the permitted export and the power ceiling),
`ceiling_assessment` (`sensor.ecco_dump_ceiling_assessment`: above, at or below the owner's proven level), `schedule_power_cap`
(`sensor.ecco_schedule_dump_power_cap`: the most a scheduled export may ask for, in watts; the card applies it to Start now as well and calls it the **export power
cap**) and `schedule_gate` (`sensor.ecco_schedule_gate_dump`: CLEAR or the first reason Home Assistant would switch an armed schedule off). A source that is not given
is not judged, so an old configuration reads exactly as before; a source that IS given and cannot be read, is not set, or says the limits are not in order keeps the
Ready badge, Start and Arm schedule off. The card only shows and checks: the dongle and the Home Assistant schedule gate stay the real limits. A 3000 W Dump needs a
power cap of 3000 W, which needs the dongle's Max Grid Export at 3100 W or more (the cap is the export limit less the larger of 100 W and 3 percent) and 3100 W must be
a figure the site may really export; with an export limit of 3000 W the cap is 2900 W. A power ceiling of 3100 W reads "Above proven level" until a supervised test is recorded.
**The dashboard generator does NOT wire these four sources yet** (`WIRE_EXPORTING_LIMIT_SOURCES = False` in `home-assistant/dashboards/build_product_dashboards.py`): the gate
package that creates the last two sensors is not installed on the house, and a configured source that cannot be read would hold every Arm schedule. Wire them (set the
constant to True, rebuild the dashboards, run the dashboard suite) only after both gate sensors have been read live, and deploy the dashboards with or after the gate package.
The commented lines at the end of `examples/ecco-exporting-example.yaml` show the four keys.

### The start panel on a phone (`phone_fold: true`, HA7)

An opt-in option (default off, so an existing dashboard is drawn exactly as before). While the card is open and its OWN width is under 600 px on a page that is itself under 600 px (the Exporting card sits in a 400 to 500 px dock of the scene shell on a tablet and a desktop page, and is NOT a phone there; one constant shared with the other folds,
`frontend/ecco-design/src/phonefold.ts`), the Dump to Grid panel (power, stop level, duration, Arm, Start, the schedule) sits behind ONE heading button (56 px, `aria-expanded`, `aria-controls`, Enter and Space, a
visible focus ring) whose one-line status says whether an export is running. The figures, the session's own status and the reserve sentence stay outside the fold (the reserve sentence
is drawn once, below the heading, while the stop-level slider is folded). End and restore (review VH3-07, corrected) sits INSIDE the fold body: the panel the heading controls is the whole Dump to Grid panel, and while a
session is running that panel draws only the End and restore control; a running session HOLDS the panel open (the `state` and `session` reasons below), so the control is drawn, and visible, whenever it exists, and a
folded panel never hides it. At 600 px and above the card is drawn exactly as before.

The panel is HELD OPEN (the heading stays, a tap does nothing, an earlier tap never closes it) unless the session is idle with nothing else going on (`src/model/fold.ts`, a whitelist): not scheduled, running, held,
ended by a safety stop, needing you or unknown; not armed; no answer to a Start on the card (waiting, accepted, refused); no first tap on End waiting for its second; no hold; no slider value on its way; and the
shared attention rule does not open the card (starting, scheduled, ending, a failure, a recovery not settled, a state that cannot be read). The person's tap is kept for the page view only.

## Build and test

`npm run build` writes `dist/ecco-exporting-card.js` (esbuild; `lit` is aliased to this package's copy so the kit and the card share one). `npm test` runs
`node --test --test-concurrency=1 "test/*.test.ts"`; `npm run typecheck` runs `tsc`. THIRD_PARTY_NOTICES: this package's lock resolves lit, esbuild and
typescript, so its name belongs in those three rows (the coordinator edits that file).

## Not proven offline

Rendering and layout in a real Home Assistant frontend (hosting inside the scene shell by tag, `adoptedStyleSheets`, `backdrop-filter`, the Companion
app); the card is proved as templates (structure, text, handlers) and as a bundle.
