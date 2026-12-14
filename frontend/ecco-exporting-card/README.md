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

## Build and test

`npm run build` writes `dist/ecco-exporting-card.js` (esbuild; `lit` is aliased to this package's copy so the kit and the card share one). `npm test` runs
`node --test --test-concurrency=1 "test/*.test.ts"`; `npm run typecheck` runs `tsc`. THIRD_PARTY_NOTICES: this package's lock resolves lit, esbuild and
typescript, so its name belongs in those three rows (the coordinator edits that file).

## Not proven offline

Rendering and layout in a real Home Assistant frontend (hosting inside the scene shell by tag, `adoptedStyleSheets`, `backdrop-filter`, the Companion
app); the card is proved as templates (structure, text, handlers) and as a bundle.
