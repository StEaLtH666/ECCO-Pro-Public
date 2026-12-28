# ECCO Status Strip card

One plain-language state for the Production view: what ECCO is doing, tonight's charge (target ring, window, why that target,
readiness in words), the recovery banner while the recovery latch is on, and the **F4 STOP GRID CHARGING** button while anything that can
charge from the grid is open. A dependency-free ES module (no build step); status: source and tests only, NOT installed, NOT live-proven.

## What it does, and the one thing it can do

- It READS entities from `hass.states` and says one sentence. The order of precedence is fixed: recovery latch, an F4 stop in progress or
  unconfirmed, an active alert, an overdue planned stop, a running lease (Gentle charging, Free Power, Dump to Grid), an owed planned stop,
  a start inhibit or override, then "All clear".
- **Protection on (UI5).** While the only thing off is Gentle automation (the readiness blocker `AUTOMATION_DISABLED`) and nothing above it in
  that order speaks, the strip shows a calm blue shield, the label "Protection on" and the sentence "Protection only. ECCO is watching and
  protecting your system. Automatic charging is off by your choice.", with one info chip "Automatic charging: off". The level stays the closed
  `ok` (no new level name: the charging card's floor and the scene shell read it) and the model gains `posture: "protection"`. The amber "Not
  ready" chip and the expected blockers (plan, older writer, owner, unattended) are not drawn then; they belong on the Gentle page. A safety
  blocker (profile, live match, recovery, supervision, firmware, grid measurement), an alert, a running charge, an outage, an inhibit or an
  unreadable input is still said first, and the posture never applies beside one. With automation ON, a house that is not ready is a Note with
  the first reason; "All clear" is only drawn when the house is ready (or no readiness entity is configured).
- Its **only control** is F4: one tap calls `button.press` on `entities.f4_button`. No dialog, no arm, no phrase. It happens only from a
  trusted click (`event.isTrusted`), never from a timer, a render or a state change, and never twice within a second. F4 only ever stops
  grid charging; it never raises anything. The card has no END, RESTORE or ACCEPT control, so F4 is never beside one.
- **Unknown is never off.** An unknown, unavailable or missing recovery latch counts as latched. An unreadable dead-man or lease flag keeps
  the F4 region visible. Texts never advise END, Force, Accept, START or any raise.
- **No green while a safety input cannot be read.** A configured alert flag, stop state, owed-stop or overdue-stop flag, start inhibit,
  override hold, lease flag or dead-man flag that is missing, unknown or unavailable turns an otherwise green card amber ("ECCO cannot read
  ..., so it cannot say that all is clear") and, when something else is already being said, adds a note naming it. While the readiness
  blockers include the saved profile, recovery, supervision, firmware or grid-measurement conditions, the card says Gentle charging is not
  ready instead of "nothing needs you".
- **The F4 button is the one entity where unknown is fine.** Home Assistant reports a button that has never been pressed as `unknown`, so
  the new STOP GRID CHARGING button reads unknown from the flash until its first press. It is enabled then; only a missing or unavailable
  button is drawn disabled (with the text that points to the inverter display).

## Time left and the End link while Free Power or Dump to Grid runs (display only)

While `free_power_active` or `dump_active` is on, the strip adds one line from the session's end-time sensor (`free_power_ends_at`, `dump_ends_at`: the dongle's plain
local time "YYYY-MM-DD HH:MM:SS", read in the Home Assistant time zone): "Free Power: 42m left, ends 13:30." (the same words and rounding as the Charging and Exporting cards, without their seconds, because the strip redraws by the minute; the weekday is added when the end is not today). When another
state leads the strip (an alert, a stop, a recovery) the same sentence is a note, never lost. The detail is at most 200 characters (the card contract) and the time left and the end come first:
when a long Gentle status would not fit beside them, the Gentle status becomes a note. Nothing is cut and nothing is lost.

- Inside 3 minutes of the end time it says "due to end at 13:30". After that the session is still open and the strip is a "Needs a look" (attention), never a calm "running".
- An end sensor that is configured but missing, unknown, unavailable or not a time says "the end time cannot be read". An older dashboard that names no end sensor says nothing about time.
- `end_path` (optional, a dashboard path such as `/ecco-production/ecco-charge-export`, never a URL) makes the strip draw one link, "Open End and restore", while a session runs or while the Free Power or Dump to Grid flag cannot be read (a session that may be open is never left without the way to End it). One tap
  navigates (history and the `location-changed` event, as the other cards do); it is not a service call, asks nothing and is not drawn on that page itself. The End control is not on the
  strip and nothing here slows it. The STOP GRID CHARGING region is unchanged.

## The emergency region: a compact bar at rest, the full region when something is open (UIFIX, round 3)

With `f4_always` the region is always there, so it is a compact bar when nothing needs it (`data-f4mode="rest"` on the strip frame): one bordered red row with the sentence as a caption beside the 56 px
STOP GRID CHARGING button (the "Emergency stop" eyebrow is dropped; the group keeps its label). It is the full region (`data-f4mode="open"`) while a charge, an export, a recovery, a stop in progress,
an owed stop or an unreadable charging flag is open, and whenever the button is not available (its refusal text keeps the whole region). The button markup is the same in both modes, so a press or a focus
survives a change of mode; a button that has never been pressed (`unknown`) works at rest. The region spans the strip below 860 px and is the third column of the one row from 860 px.

## Configuration (every id comes from the dashboard; the card spells none)

```yaml
type: custom:ecco-status-strip-card
f4_always: false           # true shows the F4 region all the time (the Geek dashboard uses the Recovery panel instead)
entities:                  # required: recovery_latch, f4_button
  recovery_latch: binary_sensor.<id>      # ON when the firmware latch is on, or unknown, or unavailable
  recovery_banner: sensor.<id>            # the sentence shown while latched (NONE otherwise)
  recovery_status: sensor.<id>            # the firmware's progress sentence
  f4_state: sensor.<id>                   # NONE | PENDING | VERIFIED | UNCONFIRMED
  f4_button: button.<id>
  deadman_armed: binary_sensor.<id>
  gentle_active / free_power_active / dump_active: binary_sensor.<id>
  readiness / readiness_blockers: sensor.<id>      # NOT_READY | ATTENDED_READY | UNATTENDED_READY and the 18 blocker tokens
  target_soc / target_basis / window_start / window_end / auto_status: sensor.<id>
  start_inhibit / alert_active / plan_export_hold / intent_status / intent_target: ...
  planned_stop_owed / baseline_tick_overdue: binary_sensor.<id>
  free_power_ends_at / dump_ends_at: sensor.<id>     # optional: the session's end time (text), for the time left
end_path: /ecco-production/ecco-charge-export   # optional: the page that holds End and restore
hide_chips: []             # optional: any of tonight, intent. A view that already shows tonight's plan elsewhere hides the plan chip
                           # ("Tonight 00:30 to 05:30, to 80 %") and the Intelligence suggestion. No other chip (readiness, override, start
                           # inhibit, grid outage) can be hidden. The main page of the Production dashboard sets it; the other views do not.
```

The entity names and tokens are the contract's (`R1_CONTRACT`, section 12 "Status strip" and "F4 placement"). The dashboard generator
(`home-assistant/dashboards/build_product_dashboards.py`) writes the real configuration.

## Placement

Outside the mode shell, above it (the shell refuses a control in its always-visible list on purpose). Production: first section of the
Overview.

**Mirrors of the core.** The scene shell and the Charging card bundle this file's pure core (sections 1 to 4) at build time, so a change here
changes their `dist/` bundles. Refresh them by rebuilding, not by copying: `npm ci --offline` then `npm run build` in `frontend/ecco-scene-shell`
and in `frontend/ecco-charging-card` (the Charging card cuts the file at the section 5 banner, `tools/strip-core-plugin.mjs`).

## Tests

`npm test` (or `node --test --test-concurrency=1 test/*.test.mjs`): derivation, rendering, the element (fake DOM) and source guards (one
`callService`, no network, no storage, no entity id, ASCII, LF).
