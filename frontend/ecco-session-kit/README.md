# ecco-session-kit

The shared session logic and panels of the ECCO Free Power and Dump to Grid master cards (UI_SPEC 3.4.2, lane B). Plain TypeScript source, **no build
step, no dist**: the cards (`ecco-exporting-card`, and lane A's `ecco-charging-card`) import it by relative path and bundle it with esbuild, the way the
Energy Actions card imports `ecco-plan-core`. Offline and unreleased: nothing here is installed or connected to Home Assistant.

## What it is

About 150 lines of orchestration live inline in the 2,900 line Energy Actions card (`willUpdate`, the two `*VisualStateForInterlock` readers,
`_handleEndRestoreClick`, the staged-number logic, the call handlers). The kit re-hosts them as pure modules around the SAME proven classifiers of that
card (`freePowerState.ts`, `dumpState.ts`, `schedule.ts`, `interlock.ts`, `recoveryPresentation.ts`), so the new cards do not rewrite a state model or a
guarded call and the legacy card stays frozen. The legacy card is the oracle: `test/parity.test.ts` replays its fixtures through the kit and through its own
lines, and `test/mutation.test.ts` proves that suite fails when the kit is wrong.

Everything the kit adds is only ever MORE restrictive than the legacy card (a start it would have enabled can be off here, never the other way round):
Dump to Grid starts only through its guarded script; a hold the dongle or the plan states turns Start and a new Arm off with the reason; Gentle holding the
inverter interlocks both features; End and restore is offered for a RUNNING session only. Recovery controls are never built.

## API (import with the `.ts` extension; prefix `../../ecco-session-kit/src/` from `frontend/<card>/src/x.ts`)

| Module | Exports |
|---|---|
| `read.ts` | `readFreePowerInputs(cfg, states)`, `readDumpInputs(cfg, states)` (exactly the classifier inputs the card builds), `siblingVisualState(kind, session, states)`, `readGentleFlags`, `entityState`, `numericAttr` |
| `vm.ts` | `sessionVM(kind, cfg, schedule, states, siblingState, nowMs, opts)`: visual and display state, the seven-state deck key, interlock, `canStart`, `canArm`, `canEnd`, countdown, fields, schedule, latched values; `readStartInhibit`, `readPlanHold`, `holdReasonsFromInhibit`, `classifyEnd`, `deckState`, `toDatetimeLocal`, `fromDatetimeLocal` |
| `read.ts` `readStartGates(ids, states)` (UI5) | the start conditions of the Ready badge: telemetry, configuration readback, clock, clock correction, manual write and the Home Assistant start gate, each only when configured, a configured one that cannot be read holds the start; `gateCodeWords`. `sessionVM` takes the result as `opts.gates` and adds the reasons to `holdReasons` (state Held); `vm.startable` is true only when an idle or armed feature could really start |
| `confirm.ts` | `createConfirm(timeoutMs = 4000, scheduler?)`: the two-tap End and restore (second tap checks the clock too; drops on a visual-state change) |
| `staged.ts` | `stagedValues(ttlMs?)`: optimistic staged numbers, cleared when the entity echoes them (and after 15 s without an echo) |
| `calls.ts` | call builders (`armCall`, `startCall`, `endCall`, `setNumberCall`, `scheduleArm` ...) and `isSessionCall(call, cfg)`, the strict allow-list |
| `refusal.ts` | `parseRequestAck`, `refusalSentence` (12 codes plus the fallback), `AttemptTracker` (a refusal is shown only as the answer to a Start this page sent) |
| `controller.ts` | `SessionController`: the page state and every handler, `io()` for the panels, `vm()`; all calls pass `isSessionCall` or are dropped and counted |
| `deck.ts` | `freePowerDeck(vm, ctx)` (the seven Free Power headlines), `heldPieces(vm)` |
| `time.ts`, `format.ts`, `copy.ts` | zone-aware parse and day/clock text, honest number text, every string of the kit |
| `view/freePowerPanel.ts`, `view/dumpPanel.ts`, `view/parts.ts` | Lit templates on the v0.2 components: `freePowerPanel(vm, io)`, `dumpPanel(vm, io, slots)`, `PANEL_CSS`, `PANEL_ICONS` |

`sessionVM(kind, cfg, schedule, states, siblingState, nowMs, opts)`: `kind` is `"free_power"` or `"dump"`; `cfg` the Energy Actions block of the feature;
`schedule` the Free Power `schedule:` block (Dump to Grid's is inside its own block); `siblingState` the OTHER feature's visual state (`siblingVisualState`);
`opts` carries the zone (`hass.config.time_zone`), the staged values, the Gentle flags, the dongle's start inhibit list, the plan hold, a card pre-check
reason (`startBlock`) and a last-end text. The view model's `state` is one of `idle | planned | running | held | stopped | needs_you | unknown`.

### Arm schedule needs a second tap (23 Dec 2026, one declared difference from the legacy card)

The FIRST tap on Arm schedule sends nothing: it opens a 4 second window (the same as End and restore) and the panel says back what will be armed (start, power,
length and, for Dump to Grid, the stop level). A SECOND tap inside the window, with every one of those values unchanged, sends the arm. Any change of a value,
of the state or of a hold, or a time-out, drops the first tap. Arm schedule is also held, with the reason in words (`scheduleHold` of the panel IO), while a
value that would be armed cannot be read and while a change the owner just made is still being saved (`scheduleChangeSaving`: the start time waits for the
helper's echo or the staged-value time limit). A card can hold the arm for its own reason through the optional `scheduleBlock(states, nowMs)` hook of
`ControllerInit` (the Exporting card's export limits use it); the hook can only hold an arm back, never allow one the kit would refuse. Cancel stays one tap and is
never held. Covered by `test/confirm.test.ts`, `test/panel.test.ts` and `test/parity.test.ts` (which names the one difference). The Charging, Exporting and Controls
card bundles all carry the kit, so all three are rebuilt together.

## Tests

`node --test --test-concurrency=1 "test/*.test.ts"` (Node 24, no DOM). Parity and mutation (`parity.test.ts`, `mutation.test.ts`, `legacyDrift.test.ts`),
the two-tap window and its reset (`confirm.test.ts`), staged-value reconcile (`staged.test.ts`), the seven states of each feature and the holds
(`vm.test.ts`), the twelve refusal codes plus unknown (`refusal.test.ts`), the allow-list (`calls.test.ts`), both panels rendered to a tree
(`panel.test.ts`, with `test/support/walk.ts`, a DOM-free reader of Lit templates), the text lint (`copy.test.ts`) and hygiene (`package.test.ts`).

## Not proven offline

Lit rendering, hosting by tag, `adoptedStyleSheets`, real events and layout in a Home Assistant frontend: the panels are proved as templates (structure, text,
handlers), not as pixels.
