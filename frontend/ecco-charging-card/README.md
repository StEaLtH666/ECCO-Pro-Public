# ECCO Charging card (`custom:ecco-charging-card`)

The master **Charging** card and the prominent **Gentle Charging** interface of the ECCO Pro dashboards (UI specification 3.3, lane A).
Offline and unreleased: nothing here is installed, registered or connected to Home Assistant, the dongle, the inverter or InfluxDB.

One Lit element, five views, one model:

| `view` | Where | What it shows |
|---|---|---|
| `tonight` | the Home dock | head with the state pill, a compact ring with the target tick and the dotted predicted arc, one headline figure ("about 03:22", an estimate, or tonight's window while the charge has not started), the compact window rail, at most two sentences of why, chips, the link "Open Gentle Charging" |
| `gentle` | the Gentle view | the full interface: the 270 degree gauge, three large figures (Actual power, Expected finish, Target), chips (the current ECCO chose, points to go and energy, the window, Intelligence's suggestion), the window rail with hour ticks, the Now flag, the hatched projection and the finish diamond, the Why box, the house import meter, Change target, Skip tonight |
| `master` | Charge and export, left dock | a 76 px head, the one-line Gentle summary and the Free Power slot (phase 2: lane B's session kit) |
| `settings` | Settings and Scheduling | mode Auto or Manual, the manual current, the target, the finish time and the accepted ranges: the four helper writes |
| `full` | flat standalone use | the Gentle interface, then the master body, in one card |

## Configuration

```yaml
type: custom:ecco-charging-card
view: gentle                    # tonight | gentle | master | settings | full
device: ecco_clock_dongle       # the dongle's device name (or plan: entity_prefix): REQUIRED, never guessed
surface: flat                   # scene | dock | flat (the scene shell sets dock on its children)
theme: auto                     # auto | light | dark (flat only; dock and scene are always night)
perf: auto                      # auto | low | full
motion: auto                    # auto | off
wall: auto                      # true | false | auto (wall density from 1600 px of card width)
gauge: dock                     # dock | scene (scene: the shell draws the gauge on the plate; the dock shows the number in its title only)
plan: { reserve: input_number.ecco_minimum_reserve_soc }   # the same block as the Energy Actions card; needed for Skip tonight
settings_path: /ecco-settings   # where "Change target in Settings" goes (a path inside Home Assistant, never a URL)
gentle_path: /ecco-gentle       # where "Open Gentle Charging" goes
gentle: {}                      # optional one-by-one overrides of the entity ids (the keys are in src/model/ids.ts)
grid_options: { columns: full, rows: auto }
```

An invalid configuration is shown as an error card that says what is wrong. A wrong device name would only read "unknown", silently, so the
card refuses to start without one. `examples/ecco-example.yaml` has five complete examples.

### The WHY panel on a phone (`phone_fold: true`, HA7)

An opt-in option (default off, so an existing dashboard is drawn exactly as before). On the gentle and full views, while the card's OWN width is under 600 px on a page that is itself under 600 px (a card in a narrow dock of a wide page is not a phone; one constant shared with the other folds,
`frontend/ecco-design/src/phonefold.ts`), the WHY panel and the cost line sit behind ONE heading button (56 px, `aria-expanded`, `aria-controls`, Enter and Space, a visible focus ring) whose one-line status is the
package's own reason sentence. The running charge (the gauge, the three figures, the chips, the window rail), the strip's note and every control stay outside the fold. At 600 px and above, or while the width
is unknown, the card is drawn exactly as before.

The panel is HELD OPEN (the heading stays, a tap does nothing, and an earlier tap never closes it) unless the state is one of planned, charging, target reached or window over AND the package's sentence is one of the
calm "as planned" forms (`src/model/whyFold.ts`, a whitelist: an unknown reason class opens it) AND nothing else is going on: no strip floor, no notice or alert, no note or refusal, fresh readings, readable inputs, no
recovery latch, no owner needed, no alert, no owed stop, a trusted import figure and a healthy inverter link. The person's tap is kept for the page view only (no storage, no entity, no service call).

## What the card reads

Every entity is read **only** through `stateText`, `stateNumber` and `readTouTable` of the Energy Actions card's plan adapter
(`src/model/inputs.ts`). A value that cannot be read is `null`, never 0, and the view prints "Not available" or `--` with the reason. The
default entity ids are in `src/model/ids.ts`: the ids that carry no device name are written there as they are, the dongle ids are built from
`device`, and the 31 ids that the dashboard-YAML rule T-023 would refuse are defaults here (the pattern of the Intelligence card), never YAML.
Intelligence's ids are held as defaults in `plan/adapter.ts`.

The model reuses, by relative import and never by copy: `plan/gentleAuto.ts` (the four helper writes and their closed list), `plan/adapter.ts`
(readers and the six-slot table), `plan/controlsModel.ts` and `plan/helpers.ts` (Skip tonight), `plan/planActions.ts`, `plan/clock.ts`, the
status strip's pure core (`deriveStatus`, the closed word lists) and the shared design package `frontend/ecco-design`.

## The Gentle hero model (`src/model/gentleHero.ts`)

Pure: states in, a view model out. The 18-row ladder of the data map picks the state (first match wins), and the state is never calmer than
the status strip: the model first runs the strip's own `deriveStatus` over the same entities and takes the more severe of the two.

| UI state | Ladder row | Tone |
|---|---|---|
| planned, planned (not ready) | 13, 15 | ok, warn |
| charging, charging (no charge measured), reduced, held | 9, 10, 6 or 9, 7 | violet live, note |
| ending, stopping | 8, 4 | working, attention |
| target reached, window over, skipped (or held off by an override) | 11, 12, 14 | ok, note |
| stopped (latched or latch unreadable), fault | 1, 2, 3 and 5 | alert |
| off, no plan, unknown | 16, 17, 18 | neutral, warn |
| needs a look (only ever from the strip's floor) | none | warn |

Figures follow the honesty rules (UI specification 1.4 I8): the actual power is shown only above 300 W into the battery and is blanked by
stale telemetry; the expected finish is an **estimate** computed with the package's own arithmetic and equal to the time in the package's
sentence to the minute (it never runs from a stale reading or from an automatic-law text that is not exactly 23 valid fields); the target is
a setting with its basis in words; the cost is "Not available, no verified tariff". The 11 kW import limit is never raised or shown as adjustable.

## What the card can do to the system

Every call passes `isAllowedCall` in `send()`, whoever built it; a call that does not is dropped and counted (`card.dropped`):

* the four Gentle helper writes (`input_select`, `input_number`, `input_datetime`), through the Gentle block's own closed list: the settings
  view makes all four, every other view only the manual target and the manual finish time;
* **Skip tonight**: the guarded override scripts of the plan package, for that one kind only (a start or cancel of any other kind is dropped);
* (phase 2) the calls of the Free Power slot, judged by the slot's own predicate, in `master` and `full` only.

It has **no** button press, no switch, no websocket message, no END or RESTORE and no recovery control. STOP GRID CHARGING is the status strip's
alone (one per screen); this card only says where it is.

## For the scene shell and the session kit

* **Gauge handshake.** `card.gaugeModel` (a getter) holds the validated gauge model, and the card dispatches a bubbling, composed
  `ecco-gauge-model` event with it whenever it changes. With `gauge: scene` the dock draws no gauge. The model is one object, drawn in one place.
* **Free Power slot.** `EccoChargingCard.defaultSlot` (or `card.freePowerSlot`) takes `{ render(ctx), isCall(call), wantsOpen?(ctx) }`
  (`src/slot.ts`). The master view renders `render(ctx)` inside `[data-slot="free-power"]`; a call the slot sends goes out only while
  `isCall(call)` says yes; a slot that throws is treated as absent.

## Build and test

```
npm run build        node build.mjs    (dist/ecco-charging-card.js, one ES module, minified)
npm run typecheck    tsc --noEmit -p tsconfig.json
npm test             node --test --test-concurrency=1 "test/*.test.ts"    (set NODE_OPTIONS=--max-old-space-size=2048)
python -I -B -X utf8 tools/check_css.py --cards frontend/ecco-charging-card/src    (from the repository root: tokens only, no raw colour)
```

`node_modules` is not committed; a directory junction to another card's copy is enough (same versions: lit ^3.1.4, esbuild ^0.28.1,
typescript ^5.5.4). **The bundle never registers the status strip.** The strip is one plain-JavaScript file whose last section defines its
custom element at import time; `tools/strip-core-plugin.mjs` cuts that file before the section-5 banner, so only the pure core (constants,
parsing, word tables, `deriveStatus`) is bundled. The build fails loudly if the banner is missing.

Not proved offline (needs a real Home Assistant frontend): hosting by tag inside the scene shell, Lit styles in a real shadow root,
`backdrop-filter` on a dock, container queries at the real widths, the Companion app. See the lane handover.
