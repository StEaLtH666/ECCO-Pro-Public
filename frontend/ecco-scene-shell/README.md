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
| `strategy` | band, sky | Solar forecast (today and tomorrow, marked Forecast) | advice bar | none |
| `history` | band, sky | none | | none |

Layouts follow the shell's own width (container queries; fixed numbers): narrow below 640 px (one column, scene 176 to 340 px high, docks
overlap by 44 px), mid 640 to 999 px (docks in two columns, lip 52 px), wide from 1000 px (scene left, dock column 440 px, 520 px from
1600 px, no lip). From 1600 px `data-ecco-density="wall"` and `--ecco-wall-k: 1.25`.

## Configuration

See `examples/ecco-scene-shell-example.yaml`. Every entity id comes from the configuration; the repository placeholder device prefix is
`ecco_clock_dongle`. A bad value is reported when the card is configured (the dashboard generator test catches it first).

- `strip_entities`: the same mapping as the status strip's `entities`. Used only to compute `data-stopped` through the strip's own
  `deriveStatus`, to know what is running, for the timer line and for the navigation lines.
- `nodes.grid_outage`: the legacy Grid Status card's flag (`..._grid_connected`): ON = mains present, OFF = outage, anything else =
  cannot be read. **Difference from the legacy card:** it shows GRID OUTAGE for any state that is not ON, including unavailable; the shell
  shows GRID OUTAGE only for an explicit OFF and otherwise says "Grid power unknown" (an unknown is never an outage claim and never
  "grid fine").
- `scene.pack` or `scene.media`: the private build's plates (never committed). `plates` / `media` may be keyed by a scene key (wins) or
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
