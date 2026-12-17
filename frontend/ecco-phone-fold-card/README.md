# ECCO Phone Fold card (`ecco-phone-fold-card`)

HA7 (the owner's final dashboard decision of 16 Dec 2026). Hosts the weather card and the forecast dampening tile of the Production Intelligence view and folds them behind ONE heading on a phone, so
that page is shorter. At 600 px and above (the card's own width, or a page that is 600 px or wider; one constant shared with the other three folds) it draws the hosted cards one under the other with no heading and no chrome, as the
two cards stood side by side before.

Status: source and tests only; NOT installed, NOT live-proven (hosting by tag in the real Home Assistant frontend is checked by the isolated Home Assistant lane, not here).

## Configuration

```yaml
type: custom:ecco-phone-fold-card
title: Weather and forecast dampening          # optional, plain text, at most 80 characters
contents: The daily weather forecast and the forecast dampening in use   # optional: what is inside
weather: weather.forecast_home                 # required: the weather entity (its age and state decide whether the panel may fold)
dampening: sensor.ecco_intent_pv_dampening     # required: the forecast dampening factor in force (0.00 to 1.00); the status line shows it
stale_hours: 3                                 # optional: the weather entity is stale after this many hours (the weather card's own default)
theme: auto                                    # auto | light | dark
grid_options: { columns: full, rows: auto }
cards:                                         # one to six cards, in the order shown
  - type: custom:ecco-weather-solar-card
    layout: daily_compact
  - type: entities
    entities: [...]
```

An unknown option or a bad value is reported when the card is configured (Home Assistant shows its error card with the reason): a mistake never hides a card silently.

## What it does on a phone

- **Folded** (nothing is wrong): one heading button (56 px, `aria-expanded`, `aria-controls`, Enter and Space work, a visible focus ring) with plain words saying what is inside and ONE line of live
  status, the dampening factor in force ("Forecast dampening in use: 0.85"). The hosted cards are not made until the panel is first shown; once made they are kept and only hidden.
- **Held open** (the forecast cannot be trusted): whatever the person tapped before, the panel is drawn open and a tap does nothing, while the weather entity is missing, unavailable, unknown or older than
  `stale_hours`, or the dampening factor is missing, unavailable, not a number or outside 0 to 1, or (HA8, review VH3-04) any OTHER entity that a hosted card shows for what it says is missing, unavailable or
  unknown. Those entities are not a second list: they are read from the hosted cards' own configuration (`tiles` in `src/model.ts`): `entity` of a single-entity card and every `entities` row that is a bare
  id or a mapping with an `entity`, without the weather and dampening entities (they have their own reasons). On the Production dashboard they are the two advised-window sensors of the dampening tile,
  `sensor.ecco_intent_tonight_latest_finish` and `sensor.ecco_intent_dump_window`. "NONE" is a normal state of the dump-window sensor and does not hold the panel. The status line says which. An unknown
  state opens the panel (fail safe). Cost, stated plainly: the latest-finish sensor is unavailable whenever the intent engine has no finish time, and then the panel stays open.
- **What the rule cannot see** (review VH3-04, stated plainly): the weather card draws a forecast-error line (and a loading line) from a websocket subscription that it makes itself, and while the panel is folded
  no hosted card is made, so no such subscription exists. No entity or `hass` value tells this card that the forecast could not be loaded, so a forecast that cannot be loaded while the weather entity is fresh and
  every entity above is readable can sit folded behind the calm status. The panel is NOT open whenever the weather card could say something; it is open whenever this card can know that something is wrong. Open
  the panel to see the weather card's own error line.
- **A hosted card that registers late** (HA8, review VH3-03): if a hosted custom card's bundle registers after the 3 s wait (a slow Home Assistant start or a slow mobile load), its placeholder sentence is replaced
  by the card when its tag registers (`customElements.whenDefined`, then the card is made once, given its configuration and hass, in the same place), as the read-only Fold card does. No second card, no extra
  listener, no loop; a card that stays unbuildable keeps its sentence.
- **Opened by the person**: heading and panel; the choice is kept for the page view only (no storage, no cookie, no helper, no entity, no service call) and survives the width crossing 600 px.

## Read-only

The card calls no service and opens no connection. It reads the weather entity, the dampening factor and the entities its hosted cards show (see above), and hands the Home Assistant object to the cards it hosts (as the Fold card does). It is not the Fold card: the read-only Fold
card (`frontend/ecco-fold-card`) refuses to host an ECCO card and is left exactly as it is.

## Build and tests

`npm run build` writes `dist/ecco-phone-fold-card.js` (esbuild, deterministic, one file); `npm test` runs `node --test "test/*.test.ts"`. The shared look and decision come from
`frontend/ecco-design/src/phonefold.ts` (one implementation for the four folds).
