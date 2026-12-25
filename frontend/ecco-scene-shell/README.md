# ECCO scene shell (`ecco-scene-shell`)

The Real House scene as the setting of one Production view (UI specification 3.1). One card draws the scene, puts the live figures on
it as pins, animates the power routes, shows the protections row, the navigation tiles and the Today dock, and hosts the feature
cards (Gentle and Charging, Exporting, Strategy, Power flow) as heavy-glass docks that overlap the foot of the scene by a lip.

**Status (UI2 round 1, lane G): built and tested offline. Hosting by tag inside the real Home Assistant frontend (gate F1) is
UNPROVEN.** Nothing here has run in Home Assistant.

It is **read-only**. Its only controls are navigation links. It calls no service. Its one network message is the read-only websocket
`media_source/resolve_media` for a plate id the YAML names (private build only). It owns no STOP button: the one STOP GRID CHARGING of
a Production screen is the status strip's.

## Modes

| `mode` | layout, crop | pins | built-in blocks | protections row |
|---|---|---|---|---|
| `home` | side, garden | Home load, Solar, Battery (mini ring), Grid | Today dock, navigation tiles | dongle, ceiling, timer |
| `gentle` | side, garden | the same; the 270 degree gauge on the cabinet from 640 px | | dongle, timer, reserve |
| `masters` | band, corridor | Battery, Grid | | dongle, ceiling, timer |
| `strategy` | band, sky | Solar forecast (today and tomorrow, marked Forecast); on a phone these words are in the advice bar, not a pin | advice bar | none |
| `history` | band, sky | none | | none |

Layouts follow the shell's own width (container queries; fixed numbers): narrow below 640 px (one column, scene 176 to 340 px high, docks
overlap by 44 px), mid 640 to 999 px (docks in two columns, lip 52 px), wide from 1000 px (scene left, dock column 440 px, 520 px from
1600 px, no lip). From 1600 px `data-ecco-density="wall"` and `--ecco-wall-k: 1.25`.

## Focus: the named views of the scene

A page says what it is about with `focus` and the shell crops the plate to that part of the garden, sets the stage height for the width
class, tones down the routes that are not the page's subject and can leave out pins. Without `focus` the mode's crop and heights apply
exactly as before (`crop` stays as the older name; a `focus` names its crop unless the YAML names one too).

| `focus` | what it shows | stage height narrow / mid / wide | kind |
|---|---|---|---|
| `full` | the whole garden (the garden crop) | 340 / 420 / 560 | cover |
| `battery` | the battery cabinet, its route and the inverter (the Gentle page; the gauge sits on the cabinet) | 300 / 380 / 520 | fitted into the stage |
| `grid` | the cabinet row and the grid route down to the inverter, plus the pylon when it is close enough to share the band | 176 / 230 / 270, grows to hold its rows | full-width band |
| `solar` | the main array and its roof | 190 / 240 / 300 | full-width band |
| `panorama` | a compact strip centred between the array and the house: the setting above the Power flow chart | 150 / 190 / 240, never grows | full-width band |

- The region of each view comes from the anchors of the routing in force (the V4 numbers, or a profile's), never from fixed rows, unless a
  profile names the region itself. A band never crops its rows away: it grows (8 % margin on each side). A pin whose anchor lies outside the
  crop is clamped to the stage edge and is never dropped for that reason.
- `chrome.dim_routes` (default: on for `battery`, `grid`, `solar`; off for `full` and `panorama`): the routes outside the page's subject are
  drawn at reduced strength, never removed, and never dimmed while the system is stopped (the alert look stays at full strength).
- In `strategy` mode the `forecast` pin is a pin only from 640 px of shell width. On a phone (narrow) the scene is only 176 to 340 px high and the pin would lie on the array, so its words
  ("Solar today 14.2 kWh, Tomorrow 9.8 kWh") are written into the advice bar under the scene instead (`adviceForecast` in the shell model); nothing is dropped, and the advice bar is
  snugger on a phone (8 px above and below, a 1.3 line) so those words do not add height beyond need.
- `chrome.pins`: a list of the pins to show (`home`, `solar`, `battery`, `grid`, `forecast`). **A grid pin that reports an outage or a
  reading that cannot be read is always kept**, whatever the list says.
- `chrome.aura`: true or false for the glow ring on the battery cabinet; unset follows the mode.
- Never configurable away: the protections row, the status strip, the STOP control (the strip's), the title chip. The panorama only makes
  the chip compact (no subtitle).
- `data-focus` on the shell and the scene says which view is shown (`none` when the page names none).

## Scene profiles: one house's own scene, kept outside the repository

A **profile** is the part of the scene that belongs to one house: its routing numbers, the media ids of its plates, the rule that picks a
plate, and (optionally) its focus regions and the routes it does not have. The shell ships the **generic** profile (the V4 routing, the V4
scene rules and the drawn garden), so a public install needs nothing. A private profile is a small ES module that is **never committed**; it
registers itself beside the shell and the shell validates it strictly:

```js
const reg = (window.eccoSceneProfiles = window.eccoSceneProfiles || {});      // a plain object: name -> profile
reg["my-house"] = { version: 1, name: "my-house", isDefault: true,
  routing: { /* anchors, power, buried ... the same shape as scene.routing */ },
  media: { /* scene key or plate family -> media-source id */ },
  select: (i) => "scene_key",              // i = { month, day, sunUp, elevation, rising, weather, hour } (local date and hour)
  night: (key) => false,                   // optional: is this scene a night scene? (absent: the sun decides)
  focus: { solar: { x0: 0, y0: 100, x1: 1448, y1: 400 } },   // optional regions, plate px (battery by rectangle, bands by rows)
  hide: ["solarGarage"] };                 // optional: routes of an array the house does not have
window.dispatchEvent(new CustomEvent("ecco-scene-profile"));  // optional: a shell that is already drawn re-renders at once
```

- `scene.profile` (default `auto`): `auto` uses the registered profile that names itself the default, else the generic one; `generic` forces
  the drawn scene (public screenshots, tests); any other value names a registered profile. A named profile that is missing or invalid falls
  back to the generic scene, and the optional diagnostics line says so. **A lost or broken profile always fails safe to the generic scene.**
- The page's own YAML wins: `scene.pack` or `scene.media` replace the profile's media, and `scene.routing` is laid on top of the profile's routing.
- Validation: unknown keys, a wrong `version`, a malformed name or media id, regions outside the plate or smaller than 40 plate px, and any
  `hide` entry other than a solar route are refused. Data is copied. A `select` that throws or returns a malformed key is replaced by the
  generic rule for that render. The profile is read at every render (cheap: validated once per object), so load order does not matter.
- The shell itself fetches nothing and stores nothing for a profile; the one websocket message it may send names only the media ids of the
  profile in force.
- A plate that arrives while the drawn scene is showing (the first plate, or one a late profile asks for) fades in over the drawn scene.
- **Not proven offline:** that Home Assistant has loaded a new module resource before the first shell render (the late-registration path
  above covers the other order); needs the isolated Home Assistant check.

## Christmas by date (the drawn garden)

From 1 December to 3 January (the Home Assistant date), whatever the weather, the generic rule picks the key `christmas_day` or
`christmas_night` (the sun decides which); storm weather (lightning, lightning-rainy, exceptional) still wins and the ordinary rules apply.
The drawn garden dresses for those keys: warm bulbs along the roof lines, light strings round the three trees, a decorated tree on the lawn,
a wreath on the door, frost on the roofs and the lawn and light snow (day at about half strength, night full). A private profile's `select`
decides its own plates; its keys that begin with `christmas` dress the drawn scene too. 4 January is an ordinary day again.

## Configuration

See `examples/ecco-scene-shell-example.yaml`. Every entity id comes from the configuration; the repository placeholder device prefix is
`ecco_clock_dongle`. A bad value is reported when the card is configured (the dashboard generator test catches it first).

- `strip_entities`: the same mapping as the status strip's `entities`. Used only to compute `data-stopped` through the strip's own
  `deriveStatus`, to know what is running, for the timer line and for the navigation lines.
- `nodes.grid_outage`: the legacy Grid Status card's flag (`..._grid_connected`): ON = mains present, OFF = outage, anything else =
  cannot be read. **Difference from the legacy card:** it shows GRID OUTAGE for any state that is not ON, including unavailable; the shell
  shows GRID OUTAGE only for an explicit OFF and otherwise says "Grid power unknown" (an unknown is never an outage claim and never
  "grid fine").
- `scene.profile`: see "Scene profiles" above. `scene.pack` or `scene.media`: the private build's plates (never committed). `plates` / `media` may be keyed by a scene key (wins) or
  by a plate family: `day` (bright summer day, soft clear day, golden hour), `overcast` (misty morning, rainy day), `night` (clear
  night, storm night), `winter`, `christmas` (day and night). Without a plate the shell draws its own vector garden on the same
  1448 x 1086 canvas, so anchors, crops, pins and routes land in the same places. Routes and anchors come from the Real House card's
  V4 routing merged with `scene.routing`; use the same block as the installed Real House card for the same plates.
- `perf`: `auto` resolves to `low` when `prefers-reduced-transparency` matches, the device reports 2 GB of memory or less, it has 4 cores
  or fewer, or the first two frames after load each take longer than 50 ms; once low it stays low. Low: no `backdrop-filter`, opaque
  docks, a pre-blurred 200 px copy of the plate instead of the 46 px blur layer, packets become static dashes. Nothing safety-relevant changes.
- `diagnostics: true` adds one line ("Scene: drawn view"). Never set it on Production.

## What the shell shows, and the honesty rules

- A figure that cannot be read prints `--` and "not reporting"; it is never 0, never the last good value.
- Routes carry packets only above 50 W; direction and speed follow the sign and size of the power through the Real House card's own
  `motionFor` and `particleLapS`. Under `data-stopped` (the strip's `critical` level) every route is dead, the gauge is grey and the
  scene takes an alert rim light. This is information only: it never hides anything.
- The protections row writes each of the four protections once, and never says a protection still works if the dongle itself fails or that
  export is guaranteed to stop. The reserve is always "a planning limit". A condition that cannot be checked says "Cannot check this right now".
- The import limit is never shown as adjustable.

## Hosting the child cards (UI specification 3.1.3)

Each `docks:` entry is created with `(await window.loadCardHelpers()).createCardElement({ ...entry, surface: "dock", theme: "dark", perf, motion })`,
placed in the shell's own shadow tree, and afterwards only receives `element.hass = hass` (the shell never rebuilds a child unless that entry
changes). A custom tag that is not registered yet is waited for (3 s); if it never registers the shell shows a placeholder dock ("This card is
not installed: tag") and picks the card up when it does register. Without `loadCardHelpers` the fallback is `customElements.whenDefined` with a
3 s timeout, then `document.createElement` and `setConfig`. If Home Assistant answers with its error card, the placeholder says the card could not be built.

Options of Home Assistant's own card wrapper (`visibility`, `card_mod`, `grid_options`, `layout_options`, `view_layout`) are **not forwarded** to a docked child: `createCardElement` does not
create the `hui-card` wrapper that applies them (measured in the isolated Home Assistant 2026.12.2, lane D2), a `visibility` rule on a dock would be ignored and a child with a strict
configuration would refuse the entry. Put them on the shell card itself. The shell's own `visibility` and `grid_options` work.

### Handshake with child cards (for lanes A, B and C)

Attributes the shell sets on every child element: `data-ecco-theme="dark"`, `data-ecco-perf="low|full"`, `data-ecco-motion="off"` (absent when
motion is on), `data-ecco-density="wall"` (absent otherwise), `data-scene-gauge="on"` (absent otherwise).

The Gentle card (`view: gentle`) may hand the shell its gauge so the shell draws it on the scene from 640 px of shell width. It dispatches the event
when it connects and whenever the model changes, and it answers the shell's `ecco-scene-gauge-request` event (sent to the child right after the shell has
attached it) by dispatching it again, because an event sent before the child is in the shell's tree cannot reach the shell:

```js
this.dispatchEvent(new CustomEvent("ecco-scene-gauge", { bubbles: true, composed: true,
  detail: { level: 57, target: 80, predicted: 76, caption: "23 points to go", ariaLabel: "Charging, 57 percent of 80 percent" } })); // or detail: null
```

The shell validates every field (numbers 0 to 100 or null, plain ASCII text of at most 200 characters; anything else counts as no model). It sets
`data-scene-gauge="on"` on that child only while it holds a model, the shell is at least 640 px wide and the mode is `gentle`; the child hides
its own gauge while the attribute is set and draws it itself otherwise, so a figure is never lost and never shown twice.

## The F1 hosting gate (cannot be proven offline)

`test/childHost.test.ts` runs against a faithful stand-in of `loadCardHelpers`. The claim of 3.1.3 (a dock overlapping the stage foot by the lip,
a child updating live without the shell re-rendering the plate, no black backdrop box) needs the real frontend. The probe is written in the lane G
handover (`UI2_g.md`, "F1 probe") for lane F's render rig and the later isolated Home Assistant. `renderCount` on the element exists for it.
If hosting by tag proves fragile, the fallback is one bundle `ecco-product-pack.js` that exports the shell and every child card and registers them
once; no card source changes (only the pack's `build.mjs` and the YAML types).

## Build and test

```
npm run build        # dist/ecco-scene-shell.js (one ES module, deterministic)
npm run typecheck
npm test             # node --test --test-concurrency=1 "test/*.test.ts"
```

`node_modules` is not installed by anything here; use a directory junction to an existing copy (lit, esbuild, typescript at the versions of
`package-lock.json`). Bundle hashes are taken over LF-normalised content.

## Offline preview harness (a local tool; not Home Assistant)

**Pills never lie on the equipment (25 Dec 2026).** On a phone (narrow) the Battery and Grid pills, which are never dropped, keep 15 px clear of the two pieces of equipment they speak about (the battery
cabinet and the pylon): the corner slot of the Battery pill used to be exactly where the cabinet stands in a phone's crop, on the Charge and export page too. The pill
takes the nearest free spot clear of them; if there is none it searches again without that wish, as before, so a pill is never forced onto another pill because of it. Wider stages are
unchanged. `test/pinsClearAnchor.test.ts` places the pills with the generic V4 anchors that the private plates share, in the three pill modes, phone widths from 390 to 600 px and five focus views, and
checks that neither pill lies on its own equipment, that none is dropped or forced, and that no two overlap. At 360 px both pills only just fit, so three combinations are not claimed there (the
home and gentle modes with the grid focus, and the panorama focus, which no page uses with pills); the Gentle page and the Charge and export page are covered at 360 px. It is geometry only: the real plates and the real pill sizes still need one look
on a phone after install.

`preview/make-harness.mjs` writes one self-contained HTML page (the built bundle, stand-in child cards, a stand-in `loadCardHelpers` and synthetic states,
with a frozen clock) and `preview/run-harness.mjs` drives headless Chrome over a list of jobs (mode, width, state, options such as `--perf low`, `--plate
synthetic`, `--plate broken`, `--missing <tag>`), writes screenshots and probe JSON and checks the geometry in the real layout engine: the lip is exactly 44
or 52 px, no pin overlaps another pin or the title chip, every pin is above stage height - lip - 8, the dock column stands beside the stage from 1000 px, docks
blur (or are solid under perf low), a child-only change does not re-render the shell and keeps the plate node (the stand-in version of gate F1), a synthetic
plate shows and a broken one falls back to the drawn scene. It proves the shell's own markup and CSS only.

## Temporary parts (removed in phase 2)

- `src/design-copy/` holds byte-identical copies of the specification's `tokens.css`, `components.css` and `scene.css` (see its
  `README_TEMPORARY.md`). Phase 2 switches one import to `frontend/ecco-design`.
- `src/view/gauge.ts` duplicates the specified gauge geometry until `ecco-charging-card/src/view/gauge.ts` exists.
- `src/model/fingerprint.ts` duplicates the render gate until `ecco-design/src/fingerprint.ts` exists.
- The status strip is imported for `deriveStatus` and `validateConfig`; `tools/bundle-options.mjs` cuts the strip's element class and
  registration (section 6 of that file) out of the shell bundle. A side-effect-free status module from lane D replaces that plugin.
- System health navigation line: reads an optional text sensor (`nav.health`) or the `healthWord` hook of the element until lane D's pure
  `healthWord(states)` exists.
