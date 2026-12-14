# ECCO Controls card

The Controls card of the Production Overview (UI_SPEC 3.5): **Overrides** (Hold battery, Skip tonight, Prepare for power cut) and **Your reserve**, two
panels on one flat card, each folded to one line with its controls behind a fold. Offline and unreleased: nothing here is installed or connected to Home
Assistant.

The models of the Energy Actions card decide what is offered and which call each button carries (`buildControlsVM`, `buildReserveVM`, `pressSet`,
`pressConfirm`); this card puts them in Production words on the v0.2 components. No new backend and no new write path.

## Overrides

"Start for 30 min, 1 h, 2 h, 4 h, until 07:00 ..." and Cancel, through the guarded override scripts only. A running override stays in plain sight with its
time left and a Cancel (the safe direction never hides behind the fold). **Skip tonight is started only from the Gentle card**: here it is a status line
and, only while it is on, a Cancel. The sentence under each override is chosen by data (UI_SPEC 5.1.6): "The dongle also refuses a start while this is on."
when the firmware states the expected contract and the sync is confirmed; "The dongle has not confirmed this yet; ECCO's own starts are held back." while
it is pending or the push is old; and the more cautious statement when the contract is missing or not the expected one. "Overrides cannot be read, so ECCO
will not start a charge or an export." when the records cannot be read. The retired paragraph about the dongle's own Start button is not shown.

## Your reserve

Your reserve (planning limit), the reserve the plan uses, one field with Set. A raise goes at once; **a lowering builds no call until a separate Confirm
press** ("Confirm: set N %" / "Keep N %"). Calls only the guarded reserve script. The standing line "Your reserve is a planning limit inside ECCO. It is not
a guaranteed emergency reserve: the house can still use the battery below it, and it does nothing if Home Assistant fails." is written once, next to the
field. The inverter's register read-back, its chips and the amber "Warning on" are not on Production (they move to the Geek dashboard).

## What it can call (`isAllowedCall`)

Exactly: the override start script for Hold battery and Prepare for power cut (one length within the kind's hard ceiling, or until-a-time for Hold battery;
never Skip tonight); the override cancel script for any of the three; the guarded reserve script with a whole percent from 0 to 80 and a boolean. Nothing
else (stricter than the Energy Actions card's own list, which also accepts the Gentle writes and the guarded Dump to Grid start).

## Configuration

See `examples/ecco-controls-example.yaml`. The plan helpers, the two scripts, the reserve helper, its result text and the floor read-back are fixed ids held
in the Energy Actions card's constants; `plan.reserve` must be the helper the guarded reserve script writes (otherwise the panel says it is not set up).
`sources:` names the dongle's start inhibit list and contract version.

## Build and test

`npm run build` writes `dist/ecco-controls-card.js`; `npm test`; `npm run typecheck`. THIRD_PARTY_NOTICES: this package's lock resolves lit, esbuild and
typescript (the coordinator edits that file).

## Not proven offline

Rendering and layout in a real Home Assistant frontend; the card is proved as templates (structure, text, handlers) and as a bundle.
