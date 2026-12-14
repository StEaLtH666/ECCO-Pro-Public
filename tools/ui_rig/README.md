# ECCO render rig (UI2 lane F)

Offline tools that render ECCO's Lovelace cards in headless Chrome and check them against the acceptance rules of the dashboard specification (UI_SPEC chapters 6 and 7).
**Everything here uses SYNTHETIC DATA. Nothing touches Home Assistant, the dongle, the inverter or InfluxDB, and the rig makes no network request of any kind** (every
`http`, `https`, `ws` and `wss` request is failed inside the browser and recorded as an offence). Source only: no plate, no third-party card bundle and no render is ever
committed. British English, plain ASCII.

Status of each part is in the table at the end. Read "What this cannot prove" before trusting a green line.

## What is here

| Folder | What |
|---|---|
| `lib/cdp.mjs` | a small Chrome DevTools client (Node's global WebSocket, no package) and the throw-away headless Chrome launcher; the network is blocked at the browser |
| `browser/` | the page side: `synthday.cjs` (the deterministic synthetic winter day), `bootstrap.js` (frozen clock, stand-ins for the Home Assistant frontend, the `hass` object, `window.__rig`), `probes.js` (the in-page collectors) |
| `lib/entities.mjs`, `lib/scenarios.mjs`, `lib/legacy.mjs`, `lib/gentle_math.mjs` | the scenario table: one house, parameterised, becomes the states of the 219 ids of the data map plus the ids the existing cards name; the Gentle package arithmetic (23 `auto_inputs` fields, ETA, sentences) written once |
| `lib/harness.mjs`, `lib/matrix.mjs`, `lib/views.mjs` | load a page (viewport, theme, motion, world, card bundles, third-party bundles, view), run a case or a matrix of cases |
| `lib/thirdparty.mjs` | the real third-party cards (card-mod, button-card, mushroom, apexcharts-card, mini-graph-card, power-flow-card-plus, sunsynk-power-flow-card, stack-in-card, layout-card): load order, sample configurations, an honest report |
| `probes/*.mjs` | the checks of UI_SPEC 6.3, one module per check: `collect` in the page, `judge` in Node (pure, unit-tested), `run` = both |
| `fixtures/fixtures.mjs` | seeded failing fixtures: for every probe a page that breaks the rule on purpose and a sibling that keeps it |
| `lib/textlint.mjs`, `lib/sourcelint.mjs` | the text lint of 6.4 (copy.ts files and rendered text) and the source checks of the identity rules I5, I12, I14; the AC-6 outdated-phrase scan |
| `ecco_sim/` | the source of the `ecco_sim` custom integration for the isolated Home Assistant (states from the scenario table, service answers with the dongle's refusal texts) and `seed/seed_history.py` (recorder history and long-term statistics). **UNRUN: Home Assistant is not on this machine.** |
| `views/extract_views.py` | the one YAML step: a generated dashboard to JSON (the rig is Node and has no YAML parser) |
| `cli.mjs`, `proof.mjs` | command lines: a matrix of cases; the first proof against a worktree's existing cards |
| `test/` | `node --test` suites (pure ones and Chrome ones) |

## Running it

Take the heavy-job slot first (`heavy_slot.py run ... --`), set `TEMP` and `TMP` to a scratch folder outside every git tree, and run Node with
`--max-old-space-size=2048` and `--test-concurrency=1`.

```
node --test --test-concurrency=1 tools/ui_rig/test/*.test.mjs
node tools/ui_rig/cli.mjs list
node tools/ui_rig/cli.mjs matrix --worktree <dir> [--worktree <dir> ...] --views-json <json> --view ecco-overview --scenarios idle,gentle_running \
     --viewports phone390,tablet820,desktop1440 --themes dark,light --thirdparty <folder of the third-party bundles> --out <folder> --shots
node tools/ui_rig/cli.mjs thirdparty --thirdparty <folder> --out <folder>
node tools/ui_rig/cli.mjs lint --copy frontend/<card>/src/copy.ts --scope production
node tools/ui_rig/cli.mjs export-scenarios            # regenerate ecco_sim/.../data/scenarios.json (a test fails when it is stale)
python -I -B -X utf8 tools/ui_rig/ecco_sim/tests/test_ecco_sim.py
```

Card bundles are found by folder name in every `--worktree` named (`frontend/<card>/dist/<card>.js`, else the folder-root `<card>.js` of a plain-JS card; a private build is
never read); a later worktree wins. The generated dashboards become JSON with `views/extract_views.py` (name the interpreter with `--python` or `ECCO_RIG_PYTHON`).
Renders and contact sheets go under the offline evidence folder only.

UI3 additions: the viewports `tablet768` (768 x 1024) and `desktop1280` (1280 x 800) join the table (the coordinator's mobile-scrolling widths; their scroll-budget classes are
tablet and desktop), and every case result carries `cardHeights` (the rendered height of each card of the view and of each dock inside a scene shell), so a view over its
scroll budget can name the card that causes it. Pass `--f4-always` for the generated dashboards: every Production and Geek strip carries `f4_always`, so one STOP GRID CHARGING is
expected on every page, whatever the scenario.

## The verdicts

A probe result is `pass` (something was checked, nothing offended), `fail` (an offender, or the probe itself broke) or `n/a` (nothing on the page to check: no shell, no
budget for that size). A probe never passes by default, and an allow-list entry for the console probe must carry a reason.

| Probe (UI_SPEC 6.3) | Id | Collects | Proven failing by |
|---|---|---|---|
| Overflow | `overflow` | document width, every element against its container (plate, route and veil layers exempt) | child wider than its container in a shadow root; page wider than the viewport |
| Text size | `text-size` | the font size of every text node's parent | 9 px; 11 px without tracked caps; a wall label of 12 px |
| Tap targets | `tap-targets` | every control's rectangle | a 30 px button; a 48 px STOP GRID CHARGING |
| Contrast | `contrast` | text rectangles and colours, then a screenshot with the text made transparent, backdrop sampled at the 95th (light text) or 5th (dark text) percentile; graphics that carry meaning (`[data-ecco-meaning]`, gauge, meter, marker, orb classes) at 3 : 1 against four strips round the box | grey on grey; light text on a bright patch; body text at 5.5 : 1; a bar and an svg ring at about 1.2 : 1 |
| Console and network | `console` | exceptions, console.error, error logs, failed or blocked requests, card errors | a throw, a console.error and a blocked fetch |
| Reduced motion | `reduced-motion` | every running animation in every shadow root; two screenshots 2 s apart | an infinite spin |
| `data-ecco-motion` off and `data-ecco-perf` low | `perf-low` | backdrop-filter and dock fill on docks, pins, chips, strip | a blurred translucent dock |
| Light and dark | `theme` | `data-ecco-theme` of every surface | a scene that went light; a flat card that ignored the theme |
| Geometry | `geometry` | stage, docks, lip, pins, title chip | no lip, overlapping pins, a pin in the lip band |
| F4 | `f4` | buttons named STOP GRID CHARGING, their height, company, enabled state | two buttons, 48 px, beside END, disabled while available |
| Scroll budget | `scroll-budget` | the height of the view | 5200 px against 2800 |
| Hosting (F1) | `hosting-f1` | plate identity, shell mutations, backdrop roots, lip | a shell that replaces its plate, a filter on a dock ancestor, a dead child |
| Accessibility basics | `a11y` | strip roles, control names, gauge labels, tabindex, title-only, focus ring (real Tab presses) | all of them |
| Identity (DOM) | `identity` | I1, I3, I13 | two shells, a bad crop, a safety sentence in a closed details |

## Run-wide allowances of the console probe (each with its reason, reported in every result)

| Pattern | Reason |
|---|---|
| a ResizeObserver loop notice | benign Chrome notice: a ResizeObserver callback changed layout; Home Assistant and most cards produce it and nothing fails |
| a request for `/local/ecco/scenes/` | a run without a scene plate: the public 3D card asks for its plate pack, which is not part of the rig (the card draws its own scene); a plate run supplies the plates |

A case may add allowances of its own, and each one must carry a reason or the probe refuses to run.

## What this cannot prove

* **The real Home Assistant frontend is not here.** The app bar, the sidebar, the sections view (its column rule is INFERRED from the layout brief), `hui-*` card
  hosting, `loadCardHelpers`, theme variables, the native cards (`entities`, `markdown`, `heading`, `grid`, stacks, `tile`, `history-graph`, `statistics-graph`,
  `weather-forecast`, `gauge`) and every icon (Material Design icons are drawn as a ring) are STAND-INS, marked `data-rig-standin`, skipped by the probes and never evidence
  of the real thing. Hosting by tag, the Companion app, `layout-card` (it patches Home Assistant's own views), the real recorder and the real sections grid are UNPROVEN
  until the isolated Home Assistant exists.
* The synthetic day is one deterministic December day (London time equals UTC); the BST case, the repeated autumn hour and the clock-change days are not built.
* Non-text contrast covers only the graphics that CARRY a marker (`data-ecco-meaning`) or one of the listed ECCO classes; an icon or ring without either is not looked at.
* Services are recorded, never executed; a card's own state does not change when it calls one (the isolated instance's `ecco_sim` does the answering, UNRUN).
* Private plate pixels are never read: the scene shell does not exist yet, and the rig has no plate option in this round.
