# ECCO Fold card (`ecco-fold-card`)

One folded group of READ-ONLY display tiles under a visible heading that says what is inside and how many tiles there are. A tap opens it, a
second tap closes it. A dependency-free ES module: no build step, no npm package, no network. Status (UI4, 15 Dec 2026): source and tests only,
NOT installed, NOT live-proven (hosting by tag in the real Home Assistant frontend is checked by the isolated Home Assistant lane, not here).

## Why it exists

After the dashboard fix lane the phone pages of Intelligence and System health were 1,300 to 1,400 px of older display tiles (tariff tiles, the
electrical detail, the daily totals) longer than the specification's budgets. They are useful, but nobody needs them on every visit. This card
hosts them (the same cards, unchanged) behind one heading; nothing is deleted and every entity stays configured and reachable with one tap.

## Configuration

```yaml
type: custom:ecco-fold-card
title: Tariff details                # required: the heading, plain text, at most 80 characters
contents: Rates chart, tariff intelligence, tariff now, coming up   # optional: what is inside, at most 200 characters
default: auto                        # auto (closed, open from 1600 px) | closed | open
open_from: 1600                      # the card width at which an auto fold starts open (320 to 4000)
theme: auto                          # auto (follows Home Assistant) | light | dark
grid_options: { columns: full, rows: auto }
cards:                               # at least one; any card configuration, in the order they are shown
  - type: custom:apexcharts-card
    ...
  - type: custom:button-card
    ...
```

An unknown option or a bad value is reported when the card is configured (Home Assistant shows its error card with the reason): a mistake never
hides a tile silently.

## What it never folds

A tile is folded only when it is a plain display: type `heading`, `markdown`, `custom:apexcharts-card` or `custom:button-card`, with

- no `template` (a template could add a control the card cannot see),
- no action other than `none` or `more-info` in any `*_action` anywhere in its configuration; a `custom:button-card` must say `tap_action` explicitly
  (its default tap toggles the entity),
- a `more-info` only on an entity that has nothing to operate (a sensor, a binary sensor, the weather, the sun, a person, a zone, a calendar and the like):
  the more-info dialog of a button, switch, script, input helper, number, select, light, lock and so on carries the control. The entity is the action's own
  `entity`, else the entity of the card or badge that holds the action; an entity the guard cannot read is refused. A tile that only SHOWS such an entity
  with tap `none` is a display and may be folded (VD-02),
- no card or badge EMBEDDED in the tile (under `card`, `cards`, `badges`, `elements`, `entities`, `header` or `footer`, or any nested object whose `type` is a
  custom card or a Home Assistant card) unless it is itself a foldable type (and an embedded `custom:button-card` says `tap_action` too): the same rule is
  applied again at every depth, so a button-card that embeds an entities card or the STOP button is never folded (VD-02). ApexCharts series kinds (`line`,
  `area`, `column`) are options, not cards, but only inside a card whose type is `custom:apexcharts-card` (H-01): a custom field of a button-card that is
  merely NAMED `series`, `yaxis`, `apex_config` or `all_series_config` gets no such exemption. A heading with badges is therefore not folded (a badge is an
  embedded card),
- no entity that carries a health, alarm, fault, warning, latch or alert state (H-02): every text and every key of the tile is read for an entity id whose domain
  is one of `binary_sensor`, `sensor`, `input_boolean`, `input_text`, `switch`, `event`, `update` and whose name contains one of `inverter_system_state`,
  `inverter_warning`, `inverter_fault`, `alarm`, `fault`, `warning`, `alert`, `health`, `latch`, `recovery`, `rtc_stall`, `ntp_synced`, `telemetry_online`,
  `configuration_online`, `read_failures`, `grid_connected`, `deadman`, `supervision`, `stop_owed`, `problem` or `error` (exported as `HEALTH_DOMAINS` and
  `HEALTH_NAME_PARTS`; the dashboard test of the generated Production file spells the same two lists and a test compares them). A markdown card that shows the
  recovery latch, a button-card on an alert, or a more-info on the inverter fault sensor is therefore kept open. The rule goes by name: an entity whose id none of
  these patterns knows is not caught, so a new health entity with an unusual name needs its pattern added to both lists,
- no `service`, `perform_action`, `service_data`, `call-service`, `navigation_path`, `url_path` or `confirmation` key,
- no script text that calls a service, the API or the network.

Anything else (a button, an entities card, an ECCO card, the status strip with STOP GRID CHARGING, a recovery or alert tile, a guarded editor) is **never
folded**: it is drawn open, above the heading, whatever the configuration asked for. So a control, a guarded action, STOP GRID CHARGING, a recovery state or
an alert cannot be hidden by this card, even by a mistake in a dashboard. The generated Production dashboard folds only the tiles that pass this check;
a repository test runs this very code over them.

## Behaviour

- **Closed by default** on a phone, a tablet and a laptop; open by default from a card width of 1600 px (the design package's wall width). The width
  is the card's own, measured by the browser.
- **Created on the first opening**, so the tiles draw at their real width, then **kept alive** (closing only hides them). A closed fold gives its tiles
  no `hass` updates and costs nothing; opening hands them the newest.
- **One tap**: the heading is a real `<button>` (`aria-expanded`, `aria-controls`), at least 52 px high, with a visible focus ring; Enter and Space work;
  the body is a labelled region and is `hidden` (out of the tab order) while closed.
- **The person's choice is remembered for the page view only**: it lives in the element. No storage, no cookie, no entity, no helper, no service call;
  nothing is stored. A person's tap wins over the width default.
- **`visibility` of the kind `screen`** (a media query) on a hosted tile is honoured, because a hosted card does not get Home Assistant's own card wrapper
  (the wide-screen and narrow-screen variants of one tile must not both show). A condition of another kind is not evaluated and the tile shows. The count
  in the heading is the number of tiles visible now.
- The options of Home Assistant's own wrapper (`visibility`, `grid_options`, `layout_options`, `view_layout`) are not forwarded to a hosted card (a strict
  card refuses a key it does not know); `card_mod` is.
- A tile whose card is not installed, or refuses its configuration, is replaced by a plain sentence; the other tiles still show. A card whose bundle loads late (a slow
  start) replaces its sentence by the tile, in place, as soon as its tag registers.

## Read-only

The card calls no service, reads no entity, opens no connection and stores nothing. It hands `hass` to the tiles it hosts and reads one flag of it
(`themes.darkMode`) for the light or dark look. Display only.

## Tests

`npm test` (node, no DOM needed: a small fake DOM and a fake card helper): the configuration, 17 kinds of tile that must never be folded, 16 more that
used to slip through (VD-02: embedded cards, more-info on a control entity), 6 more of the ApexCharts option names (H-01) and 11 tiles that name a health
entity (H-02), the open and closed rules, the element's behaviour (lazy creation, order, hass, memory, media queries, placeholders), and source guards.
The real DOM (a real heading button, a keyboard, a real height) is proven in the offline Chrome rig (`tools/ui_rig/test/fold.test.mjs`).
The generated design block between the `ecco-design` markers is written by `node frontend/ecco-design/tools/sync_design.mjs --write`.
