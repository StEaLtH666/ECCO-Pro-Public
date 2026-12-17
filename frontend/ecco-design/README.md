# ecco-design

The shared design package of the ECCO dashboards (UI_SPEC 3.0 item 2, lane D). Plain TypeScript source, **no dependency, no build
step, no dist**: the other cards import it by relative path and bundle it with esbuild, the way the Energy Actions card imports
`ecco-plan-core`. Offline and unreleased: nothing here is installed, registered or connected to Home Assistant.

It holds the three stylesheets of the specification, the code that puts them into cards, and the small pure helpers every card
shares, so that the strip, the scene shell, the charging, exporting, controls and strategy cards look and agree as one product.

## What is in `src/`

| File | What it is |
|---|---|
| `tokens.css`, `components.css`, `scene.css` | copies of the specification's stylesheets (v0.2). Edited only through the specification (see "Changing the stylesheets") |
| `ecco-design.css.ts` | GENERATED: `ECCO_TOKENS_CSS`, `ECCO_COMPONENTS_CSS`, `ECCO_SCENE_CSS` (comments and blank lines removed), plus `ECCO_DESIGN_SOURCE_SHA256` |
| `theme.ts` | `applyTheme(host, hass, cfg, surface)`: `data-ecco-theme`, `data-surface`, `data-ecco-motion`. Scene and dock surfaces are always dark |
| `perf.ts` | `resolvePerf(setting, env)`, `PerfSession`, `readPerfEnv(win)`, `measureFrames(raf, now, done)` for `data-ecco-perf` |
| `motion.ts` | `registerCountProperty(CSS)`: registers `--ecco-n` once for `.ecco-count` (a non-safety integer that rolls) |
| `icons.ts` | `sprite(names)`, `icon(name)`, `ICON_PATHS` (40 stroke icons) |
| `honest.ts` | `kind`, `fmtKw`, `fmtPct`, `fmtTime`, `fmtRange`, `fmtDuration`, `fmtPounds`, `fmtPence`, `estimate`, `stale`, `notAvailable`, `known` |
| `fingerprint.ts` | `RenderGate`, `fingerprint`, `sameFingerprint`: re-render only when a configured entity's state object changed |
| `read.ts` | `readEntity`, `readText`, `readNumber`, `readOn`, `readTokens`: strict readers that keep WHY a value is unreadable |
| `attention.ts` | `attention(states, cfg)`: the one rule of what needs the owner (UI_SPEC 4.4), per scope |
| `health.ts` | `healthWord(states, ids)`: the legacy hero's nominal, attention, partial ladder as one pure function |
| `wording.ts` | `productionWords(text)`, `productionViolations(text)`, `lintCopy(copy)`, `outdatedPhrases(text)` |
| `phonefold.ts` | the phone fold (HA7): `PHONE_FOLD_BELOW_PX` (600), `isPhoneWidth`, `foldMode`, `afterTap`, the heading and body as a string (`foldHtml`) or a template (`foldTpl`), `PHONE_FOLD_CSS`. NOT in the barrel: a card imports it directly, so a bundle carries it only when it folds |
| `text.ts`, `types.ts` | `clean`, `esc`, `isPlainAscii`, `MAX_TEXT`; `States`, `Surface`, `ThemeName` |
| `index.ts` | the barrel for everything except the CSS module |

`tools/sync_design.mjs` generates `ecco-design.css.ts` and writes or checks the marked regions of plain-JS cards.
`tools/check_css.py` (repository `tools/`) is the static check of the stylesheets and the card scan.

## Using it

Import by relative path **with the `.ts` extension** (Node's type stripping needs it). From `frontend/<card>/src/model/x.ts` or
`src/view/x.ts` the prefix is `../../../ecco-design/src/`; from `frontend/<card>/src/x.ts` it is `../../ecco-design/src/`.

```ts
// Lit card
import { unsafeCSS, css } from "lit";
import { ECCO_TOKENS_CSS, ECCO_COMPONENTS_CSS } from "../../ecco-design/src/ecco-design.css.ts"; // the scene shell also ECCO_SCENE_CSS
static styles = [unsafeCSS(ECCO_TOKENS_CSS), unsafeCSS(ECCO_COMPONENTS_CSS), css`/* card specific, tokens only */`];
```

Import the CSS strings from `ecco-design.css.ts` directly, not through `index.ts`: each string is a pure expression, so esbuild drops the
ones a card does not import (a card without the scene stylesheet does not carry it; `test/bundle.test.ts` proves it).

```ts
// in set hass(): a cheap gate, then the look attributes
const theme = applyTheme(this, hass, this.config, this.config.surface);   // writes an attribute only when it changed
if (!this.gate.update(hass.states, [theme, this.perf])) return;            // RenderGate(ids): 0 rebuilds on an unrelated push
```

**Plain-JS cards** (status strip, recovery panel, chart ...): add the two marker lines and run the tool; the card then carries
`const DESIGN_CSS = String.raw\`...\`;` between them, and a test fails whenever it differs from the sources.

```js
// <ecco-design:begin>
// <ecco-design:end>
```

Options go on the begin line: `// <ecco-design:begin parts=tokens,components,scene const=DESIGN_CSS>`.

```
node frontend/ecco-design/tools/sync_design.mjs --write     regenerate the module and every region found under frontend/
node frontend/ecco-design/tools/sync_design.mjs --check     exit 1 when anything differs (this is what the tests run)
```

## Rules the code keeps (each has a test)

- A card paints its own surface and its own text; no stylesheet reads a Home Assistant text or surface variable (`check_css.py`).
- Scene and dock surfaces are Night only. Flat surfaces follow `cfg.theme`, then `hass.themes.darkMode`.
- No number is invented, carried over or defaulted to 0: an unreadable value is `notAvailable(reason)` and prints no digit.
- Unknown is never off: the recovery latch must read exactly `on` or `off`; a button that was never pressed reads `unknown` and is
  not "unavailable" (`readEntity` keeps the difference).
- Production words only in anything a Production view prints; `productionViolations` is the lint for `copy.ts` files.
- The model modules read no DOM, clock, storage or network: a card passes its environment in.
- The placeholder entity slug `ecco_clock_dongle` only; no real prefix, address or token anywhere in the package.

## Changing the stylesheets

The three CSS files are copies of the specification (`tokens.css`, `components.css`, `scene.css`). The repository stores them with LF
line ends; the specification folder holds them with CRLF (the CRLF form of each copy is byte-identical to the delivered file, and
`test/css.test.ts` pins both hashes). A change goes through the specification: copy the new file, update the pins in
`test/css.test.ts`, run `node tools/sync_design.mjs --write`, then `python -I -B -X utf8 tools/check_css.py` and the tests.

## Tests

```
node --test --test-concurrency=1 "test/*.test.ts"          (from frontend/ecco-design; set NODE_OPTIONS=--max-old-space-size=2048)
python -I -B -X utf8 tools/check_css.py                    (from the repository root)
```

`ECCO_PYTHON` names the Python the CSS-check tests run (default `python`). `test/bundle.test.ts` needs an esbuild beside the package
(a directory junction to another card's `node_modules` is enough) and is skipped, with its reason, without one. Nothing is downloaded.
