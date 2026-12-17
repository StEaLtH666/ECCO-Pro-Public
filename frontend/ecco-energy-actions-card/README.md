# ECCO Energy Actions Card

A Lovelace card presenting ECCO's live-proven **Energy Actions** as real product
features - not raw entity tiles. Sits directly beneath the sibling
[`ecco-energy-flow-card`](../ecco-energy-flow-card) in the ECCO Pro Overview
dashboard.

Ships with two tiles:

- **Free Power** - fully interactive, with a **NOW / LATER** selector:
  - **NOW** stages Max Charge Power/Duration, arms the existing write-enable
    switch, starts/ends the existing Free Power firmware feature, and shows
    every transient/recovery state the firmware can report (see "Free Power
    states" below).
  - **LATER** presents the existing Scheduled Free Power Home Assistant
    package (arm/edit/cancel a future session) - see "Scheduled Free Power
    (LATER)" below.
- **Dump to Grid** - Manual V1, fully interactive when `dump_to_grid:` is
  configured (ARM/START/END, Export Power/Stop SOC/Duration staging, the same
  status-driven state machine as Free Power). Implemented and locally
  validated as of 2026-09-26; **not yet live-proven** - see "Dump to Grid"
  below and `docs/DUMP_TO_GRID_V1.md`. Falls back to the original locked,
  non-interactive preview shell when left unconfigured.

## Install

1. Build (or use the committed `dist/ecco-energy-actions-card.js`) and copy
   it to Home Assistant. From the repository root:
   ```powershell
   .\tools\deploy-ha.ps1 frontend\ecco-energy-actions-card\dist\ecco-energy-actions-card.js
   ```
   This lands it at `/config/www/ecco/ecco-energy-actions-card.js` (served as
   `/local/ecco/ecco-energy-actions-card.js`) through the same staged/
   SHA256-verified/backed-up/rolled-back sequence every other ECCO deployment
   uses - see `docs/HA_SSH_DEPLOYMENT.md`.
2. Register it as a Lovelace dashboard resource - **Settings -> Dashboards ->
   Resources -> Add Resource**, URL `/local/ecco/ecco-energy-actions-card.js`,
   type **JavaScript Module**. This step is always manual; no tooling in this
   repository edits Home Assistant's `.storage`.
3. Add a card of type `custom:ecco-energy-actions-card` - see Configuration
   below, or pick "ECCO Energy Actions Card" from the card picker (it
   registers itself via `window.customCards`).

## Why a separate card from Energy Flow

Energy Flow is a live telemetry diagram; Energy Actions is a set of
controls with a real safety model (arm/start/confirm, disabled states,
firmware-authoritative recovery text). Mixing the two would blur "what is
happening" with "what you can do about it" into one card with two very
different responsibilities. They're deliberately independent components -
Energy Actions has no dependency on Energy Flow's source and vice versa -
but follow the same visual language (same `--ecco-*` colour/glow/radius
conventions) so they read as one dashboard.

## Configuration

```yaml
type: custom:ecco-energy-actions-card
title: Energy Actions            # optional, default "Energy Actions"

free_power:
  active: binary_sensor.ecco_clock_dongle_free_power_active
  operation_in_progress: binary_sensor.ecco_clock_dongle_free_power_operation_in_progress
  snapshot_valid: binary_sensor.ecco_clock_dongle_free_power_snapshot_valid
  status: sensor.ecco_clock_dongle_free_power_status
  ends_at: sensor.ecco_clock_dongle_free_power_ends_at
  # Diagnostic counters - independently optional, shown as a small chip row
  # only in the Active state:
  failures: sensor.ecco_clock_dongle_free_power_failures_since_boot
  start_attempts: sensor.ecco_clock_dongle_free_power_start_attempts_since_boot
  start_successes: sensor.ecco_clock_dongle_free_power_start_successes_since_boot
  restore_successes: sensor.ecco_clock_dongle_free_power_restore_successes_since_boot
  write_enable: switch.ecco_clock_dongle_free_power_write_enable
  max_charge_power: number.ecco_clock_dongle_free_power_max_charge_power
  duration: number.ecco_clock_dongle_free_power_duration
  start: button.ecco_clock_dongle_start_free_power_charge_now
  end_restore: button.ecco_clock_dongle_end_free_power_restore_now

# Optional - omit entirely to hide the NOW/LATER selector and the schedule
# banner, leaving the manual (NOW-only) experience exactly as before. Maps
# to the existing, unmodified home-assistant/packages/ecco_free_power_schedule.yaml
# package - this card never duplicates its validation/automation logic.
schedule:
  armed: input_boolean.ecco_free_power_schedule_armed
  start: input_datetime.ecco_free_power_schedule_start
  duration: input_number.ecco_free_power_schedule_duration
  power: input_number.ecco_free_power_schedule_power
  last_result: input_text.ecco_free_power_schedule_last_result
  status: sensor.ecco_free_power_schedule_status
  cancel: script.ecco_free_power_cancel_schedule

# Optional - omit entirely to show the static "Coming Soon" preview shell
# instead. See "Dump to Grid" below - implemented and locally validated as
# of 2026-09-26, NOT yet live-proven on real hardware.
dump_to_grid:
  active: binary_sensor.ecco_clock_dongle_dump_to_grid_active
  operation_in_progress: binary_sensor.ecco_clock_dongle_dump_to_grid_operation_in_progress
  snapshot_valid: binary_sensor.ecco_clock_dongle_dump_to_grid_snapshot_valid
  status: sensor.ecco_clock_dongle_dump_to_grid_status
  ends_at: sensor.ecco_clock_dongle_dump_to_grid_ends_at
  battery_soc: sensor.ecco_clock_dongle_ecco_battery_soc
  failures: sensor.ecco_clock_dongle_dump_to_grid_failures_since_boot
  start_attempts: sensor.ecco_clock_dongle_dump_to_grid_start_attempts_since_boot
  start_successes: sensor.ecco_clock_dongle_dump_to_grid_start_successes_since_boot
  restore_successes: sensor.ecco_clock_dongle_dump_to_grid_restore_successes_since_boot
  write_enable: switch.ecco_clock_dongle_dump_to_grid_write_enable
  export_power: number.ecco_clock_dongle_dump_to_grid_export_power
  stop_soc: number.ecco_clock_dongle_dump_to_grid_stop_soc
  duration: number.ecco_clock_dongle_dump_to_grid_duration
  start: button.ecco_clock_dongle_start_dump_to_grid_now
  end_restore: button.ecco_clock_dongle_end_dump_to_grid_restore_now
  active_export_power: sensor.ecco_clock_dongle_dump_to_grid_active_export_power
  active_stop_soc: sensor.ecco_clock_dongle_dump_to_grid_active_stop_soc
  last_end_reason: sensor.ecco_clock_dongle_dump_to_grid_last_end_reason
  recovery_arm: switch.ecco_clock_dongle_dump_to_grid_recovery_arm
  recovery_force_restore: button.ecco_clock_dongle_dump_to_grid_force_restore_original
  recovery_accept: button.ecco_clock_dongle_dump_to_grid_accept_current_state
  recovery_state: sensor.ecco_clock_dongle_dump_to_grid_recovery_state
  # Optional - the NOW/LATER selector for Dump to Grid, driving
  # home-assistant/packages/ecco_dump_to_grid_schedule.yaml's helpers.
  schedule:
    armed: input_boolean.ecco_dump_to_grid_schedule_armed
    start: input_datetime.ecco_dump_to_grid_schedule_start
    duration: input_number.ecco_dump_to_grid_schedule_duration
    power: input_number.ecco_dump_to_grid_schedule_power
    stop_soc: input_number.ecco_dump_to_grid_schedule_stop_soc
    last_result: input_text.ecco_dump_to_grid_schedule_last_result
    status: sensor.ecco_dump_to_grid_schedule_status
    cancel: script.ecco_dump_to_grid_cancel_schedule
```

`free_power:` is required (the card has nothing to draw without it) and every
sub-field maps directly to one existing Home Assistant entity - see
[`examples/ecco-example.yaml`](examples/ecco-example.yaml) for the real ECCO
installation's entity ids. No entity id is ever hard-coded in `src/`.

### Layouts

`layout:` is optional and presentation-only: it changes no entity mapping
and no service call.

```yaml
type: custom:ecco-energy-actions-card
layout: tabbed        # optional - side-by-side (default) | tabbed
```

- **`side-by-side`** (the default, and what any other value falls back to -
  the card does not reject unknown values) renders both tiles in one grid,
  exactly as before this option existed.
- **`tabbed`** (used by the ECCO Pro Overview) shows one mode at a time:
  - The title row carries a **track strip**: one chip per mode (`Free Power
    · Ready`, `Dump to Grid · Scheduled`, ...) in the same state tones as the
    tiles' own pills. Both chips are always visible, and both modes' display
    states are classified on every render exactly as the tiles do (hardware
    state, then the schedule overlay, then the sibling interlock) - the
    hidden mode is never short-circuited.
  - A **Free Power / Dump to Grid** selector (`role="tablist"`, 44 px
    targets, the NOW/LATER selector's look) picks which mode's full tile
    renders beneath it. The tile itself is unchanged: the same NOW/LATER
    panels, staged sliders, ARM / START / END & RESTORE, banners, recovery
    panel and firmware status line as in the side-by-side layout.
  - **Initial tab:** chosen once, on the first render in which at least
    one mode has a real state, by state priority `recovery_attention >
    deferred > busy > active > armed > scheduled > interlocked > ready >
    unavailable`; a tie goes to Free Power. While both modes are
    unavailable (device offline, entities not registered yet) Free Power
    shows provisionally and the choice waits, so a recovery that surfaces
    on reconnect still wins the first tab. After that only a tap on a tab
    changes it - the card never switches tabs by itself, even when the
    hidden mode's state changes (you may be mid-edit).
  - **Cross-mode alert banner** (not dismissible) directly under the
    selector whenever the hidden mode is **active** (accent), **busy** or
    **deferred** (amber) or in **recovery attention** (red): it names the
    mode, its state label and the firmware's literal status text, with a
    **Show** button that switches to that tab. A hidden mode that is armed,
    scheduled, interlocked, ready or unavailable is announced by its chip
    only. The rules live in `src/trackSelection.ts` (pure, no regex
    literal) and are pinned by `test/trackSelection.test.ts`.
  - **Nothing transfers between modes.** ARM toggles only the visible
    mode's own write-enable switch, START / END & RESTORE press only its
    own buttons, NOW/LATER and staged values stay per mode, and switching
    tabs cancels any pending two-tap End & Restore confirmation of *both*
    modes so a stale "tap again" can never apply to the other one. The
    firmware's own mutual-exclusion preconditions apply unchanged.

### Plan views and guarded overrides (default off)

`show_plan: true` adds a **Plan** section at the bottom of the card: a **Tomorrow's Plan** strip (expected import, export,
solar, charge finish, reserve, confidence, each with a Proposed / Armed / Executing / Applied and verified / Mismatch / Unknown
chip, plus a **Why?** detail and the planned settings), a **six-slot TOU timeline** (intended versus what the inverter reports,
mismatches and plans that do not fit six slots in plain words) and an honest SHADOW / advice-only line. Absent, `false` or any
value other than `true`: the card renders exactly as before (pinned by `test/planView.test.ts` against a golden captured
from the pre-plan source).

```yaml
show_plan: true
plan:                                   # all optional; anything missing is shown as unknown, never guessed
  entity_prefix: ecco_clock_dongle      # the six TOU slot entities (same prefix as the TOU Settings card)
  reserve: input_number.ecco_minimum_reserve_soc
  control_lock: input_boolean.example   # only an explicit "off" counts as unlocked; absent = export is not placed (fail-safe)
  advice:                               # defaults: the Intelligence contract's generic sensor.ecco_intel_* ids
    status: sensor.ecco_intel_status
```

The views **display**: with no plan helper entity configured there is no button, no handler, no service call and no entity write (a
test asserts `hass.callService` is never called). Quick overrides appear as a read-only "none active" line. Figures come from the Intelligence advice entities
(import is Intelligence's planned overnight grid charge); a paused, stale or not-OK advice withholds every figure with its
reason. A setting reads "Applied and verified" only when a read-back equals it. The logic is the pure `frontend/ecco-plan-core`
package, bundled in (no runtime dependency): `src/plan/adapter.ts` (entities to plan inputs), `present.ts` (wording and
chips), `view.ts` (Lit templates).

**Quick overrides (stage 3, offline, nothing installed).** With the plan helper package installed
(`home-assistant/packages/ecco_plan_helpers.yaml`, see `frontend/ecco-plan-core/README.md`) the same section also offers Hold battery, Skip
tonight and Prepare for power cut: the owner's default, the lengths inside the owner's limits and "until 07:00", the running override with
its expiry and a Cancel, why a start is not offered, and the scripts' own last answer (a refusal says why, with a stable code). Each button
calls `script.turn_on` on `script.ecco_plan_override_start` or `script.ecco_plan_override_cancel` and on nothing else: `src/plan/planActions.ts`
is the closed list and the card drops any other call. Home Assistant decides again, with the same rules, and may refuse a start. An
override holds back ECCO's own scheduled and guarded export starts and ECCO's own guarded Gentle charge start; it does not stop the battery charging or discharging and it does not
stop the dongle's own Start button. The Gentle charge start is the guarded start script of `home-assistant/packages/ecco_gentle_charge.yaml` (offline, not installed
yet): it refuses while any override is active, Skip tonight included (reason `SKIP_TONIGHT`: it presses nothing and says that tonight's Gentle charge was not started).
Skip tonight holds back a START only: it does not stop an export or a Gentle charge that is already running and it does not change the inverter's own
time-of-use charging. Prepare for power cut also sets the reserve ECCO's plan uses (the larger of your own reserve and the
power-cut reserve, each rounded up). It does not change the inverter's own reserve or any inverter setting, does not stop the house using
the battery, and never charges. Prepare for power cut with the battery below that reserve says so ("... Nothing is charging. Use Charge
Battery if you want it filled.") and offers nothing automatic. Without the plan helpers nothing is added (the golden renders are unchanged).
What is not enforced and what is not proven is listed in `frontend/ecco-plan-core/README.md`, "Known limitations (stated, not fixed in this change)".

**Stated limitation.** Partial protection only: the dongle's own Start button (the Dump to Grid or Free Power start entity) can still be pressed from Home Assistant or by an assistant. These overrides and the reserve protect ECCO's own starts and this card, not an administrator, an assistant or a press of the dongle's own button, and their helpers are plain helpers that an administrator or assistant can write. Binding the Start button needs a firmware gate (a flash, approved separately).

**Reserves, installed status and the compact layout (card fixes after the first install).** Prepare for power cut shows two figures side by side:
`Reserve now` (your backup reserve helper, read the way the installed scripts read it: any number from 0 to 100, so 5 % is a valid reserve; the
plan settings model's own 10 % floor is not applied to it) and `Power cut target` (the owner's limit, 10 to 100). An override can only raise a
reserve, so Prepare for power cut is offered only while the target is strictly above your reserve ROUNDED UP, because the installed effective-reserve
sensor rounds your reserve up (79.5 is published as 80, so a target of 80 over it raises nothing; the installed script would still accept it and the
card does not offer it; an equal target is not offered either). Hold battery and Skip tonight never depend on the reserve. A reserve that cannot be
read, or is not from 0 to 100, hides the control and says why. Two reserves can differ while an override is held, so the card never lets them share
a label: while any override record is active or held, or whenever the installed effective-reserve sensor reads a figure other than yours, your
figure is labelled `Your reserve` and `Plan reserve now` (the reserve ECCO's plan uses, read from `sensor.ecco_plan_effective_reserve`; "unknown"
with the reason when it cannot be read) stands beside it; otherwise `Reserve now` stands alone. The Tomorrow's Plan summary always says
`Your reserve`. Whether the overrides are installed is read from the entities that exist in Home Assistant (the two plan scripts, the confirmation
switch, the two plan sensors and, when configured, the guarded Dump to Grid start script). The status line says "Overrides ready." only when every
one of them is found and the stored plan revision can be read; it asks you to turn on the confirmation switch; it says "Overrides only partly
ready. Not found: ..." (in the warning colour) when a plan sensor or the guarded Dump start script is missing; it says the plan revision cannot
be read (the installed start script then refuses every start) when it cannot; it names the one guarded script that is missing when only one is
("Only part of the override package is installed: ... was not found"); and it says the overrides are not installed only when BOTH guarded scripts
are absent. With the plan helpers present the Plan section is compact: Tomorrow's Plan, Why?, the planned settings, the override limits and the
six-slot timeline sit behind closed details, each with a one-line summary, while the start choices, Cancel, the reserve figures and the stated
limitation stay visible; because Start and Cancel work there, the "Status only" line of the read-only record view is replaced, in the override
limits fold, by a note about the list of records alone (shown only when a record exists). Without the plan helpers the read-only section keeps
its former markup, and with `show_plan` off the card renders exactly as before.

**Reserve panel (opt-in; offline, nothing installed).** With `plan.reserve_panel: true` (and `show_plan: true`) the Plan section also shows your reserve, the
reserve ECCO's plan uses, and what the inverter's floor registers read: the reserve floor read-back (MATCH, BELOW, ABOVE, PENDING or UNREADABLE, each in words, with
its reason and its warning sensor). `plan.reserve` must be `input_number.ecco_minimum_reserve_soc`, the helper the reserve script writes. A register is not
behaviour: the panel never says that the inverter keeps your reserve, and while the registers read below it the panel says that your reserve is a setting inside
ECCO and the inverter has not been set to it. One number field and one button change your reserve. They call `script.turn_on` on the guarded reserve set script
(`home-assistant/packages/ecco_reserve_control.yaml`) and on nothing else: `src/plan/reserveActions.ts` is the closed list, the card drops any other call, and the
plan allow-list above refuses this one. A raise is one press. A lowering (below your reserve, or below the reserve the plan uses now) needs a second, separate Confirm
after the card says what changes; the first press sends nothing. The script checks again, writes only the reserve helper and leaves a result text; the card shows that
text verbatim, and says "Confirmed" only when your reserve reads the requested value afterwards. The control is switched off, with the reason, when the script, your
reserve or its range, the script's result text, or the floor read-back (both sensors, and they must agree) cannot be read. Absent, `false` or any other value of
`reserve_panel`: the card renders exactly as before (pinned by the golden renders and by a test that takes the panel's text out of the section).

```yaml
plan:
  reserve: input_number.ecco_minimum_reserve_soc
  reserve_panel: true                   # optional, default off
```

**Guarded manual Dump to Grid start.** Set `dump_to_grid.guarded_start: script.ecco_dump_to_grid_start_guarded`
(`home-assistant/packages/ecco_dump_to_grid_guarded_start.yaml`) and the Start button calls ONLY that script, which refuses while an override
holds export or the staged Stop SOC is below the effective reserve, and otherwise presses the same start button itself. A `guarded_start`
that is not a script id does nothing (it never falls back to the direct press). Without it the button is pressed directly, as before, and no
override binds the manual start from this card. **Residual:** the dongle's own Start button entity can still be pressed from Home Assistant
by other means (another card, the entity page, an assistant); binding that needs a firmware gate, a flash and a separate approval.

```yaml
dump_to_grid:
  # ...the entities above...
  guarded_start: script.ecco_dump_to_grid_start_guarded   # optional
```

## The safety model

Two-step, deliberately never collapsible into one click:

1. **ARM** toggles ONLY `free_power.write_enable` (a switch). This never
   writes the inverter by itself - it's the existing durable write-enable
   gate the firmware itself requires before accepting a start.
2. **START** calls ONLY `free_power.start` (a button), and is disabled unless
   the tile is in the plain **Armed** state - not just "write_enable
   happens to be on", but genuinely idle-and-armed (not active, not mid
   transaction, not in a firmware attention state).

**END & RESTORE NOW** calls ONLY `free_power.end_restore`. It never requires
the arm (ending/restoring is the safe direction) and stays available in every
state except mid-transaction ("busy") or fully unavailable - see "Recovery
presentation" below for exactly when the Recovery Attention state shows it,
under what label, and when it's deliberately withheld. It requires two taps
within four seconds ("End & Restore Now" -> "Tap again to End & Restore",
with a visible shrinking progress bar) purely as a front-end mis-tap guard;
the firmware remains the sole safety authority; nothing here recreates or
bypasses its own validation. The confirmation resets immediately if the
Free Power visual state itself changes mid-window (e.g. it flips to ACTIVE
or a fresh Recovery Attention while "tap again" was showing), so a stale
confirmation can never apply to a different situation than the one the user
actually saw.

Staging Max Charge Power/Duration (the two number entities) is always safe -
editing them never touches the inverter, only what a subsequent Start would
use. **Arm Free Power is single-use**: the firmware itself turns
`write_enable` back off the instant a Start attempt either succeeds or is
rejected (see the `id(free_power_write_enable).turn_off()` calls in both
branches of `start_free_power_override` in
`firmware/ecco_clock_dongle_stage3_4_free_power.yaml`) - arming again is
always a fresh, conscious action.

## Free Power states

The tile renders exactly one of seven visual states at a time, resolved by
[`src/freePowerState.ts`](src/freePowerState.ts)'s `classifyFreePower()` -
see that file for the full priority order and the firmware status-text
patterns it matches (`test/freePowerState.test.ts` pins the behaviour against
the actual strings the firmware publishes):

- **Unavailable** - any of the three core entities (active/armed/operation
  in progress) is unavailable/unknown.
- **Recovery Attention** - the firmware's status text says `RECOVERY
  REQUIRED`, `OPERATOR DECISION REQUIRED`, `RESTORE BLOCKED`, `RECOVERY
  BLOCKED`, or contains `FAILED`/a verify `ERROR`/`TIMEOUT`/`REFUSED`. Shown
  as a high-attention (red) panel with the literal firmware text always
  visible. No invented corrective action, no automatic retry.
- **Waiting For Inverter (Deferred)** - status text contains `DEFERRED`
  (e.g. the live-proven `END DEFERRED - Modbus bus busy...` case). Neutral/
  amber, explicitly reassuring ("the watchdog will retry automatically"),
  never issues another command.
- **Working (Busy)** - a transaction is genuinely in flight (`operation_in_
  progress`, or status text starting `STARTING`/`RESTORING`/`ACTIVATION
  VERIFY`). Spinner treatment, all controls disabled.
- **Active** - `free_power.active` is on. Strong green glow; a large hero
  countdown ("time remaining") is the primary visual element, with target
  power and Ends At (parsed from the firmware's `YYYY-MM-DD HH:MM:SS`
  local-time string) demoted to one quiet secondary line beneath it, plus
  the snapshot-valid safety indicator. Since-boot diagnostic counters
  (starts/successes/failures) sit behind a collapsed "Details" disclosure -
  present, but never competing with the countdown for attention.
- **Armed** - `write_enable` is on and nothing else is happening. Amber tint;
  Start becomes enabled.
- **Scheduled** - a purely cosmetic upgrade of the plain **Ready** state,
  shown only once a configured `schedule:` is confirmed armed (see
  "Scheduled Free Power (LATER)" below) - never applied over any hardware/
  safety state.
- **Ready** - the plain idle/safe state.

A status text that doesn't match any of the special patterns above (e.g. a
benign `REJECTED - arm Free Power Write Enable first`, or a settled `RESTORED
OK - ...`) never hijacks the tile into an alarming state - it falls through
to whatever the booleans actually say, with the literal text still shown as a
small note. This is deliberate: a REJECTED start attempt means the system is
still perfectly safe and idle, not that it needs recovery attention.

The firmware status line itself is a quiet, single-line, always-tappable
area (opens Home Assistant's more-info dialog for the status sensor) in
every state that shows one - not just Active.

## Recovery presentation

Recovery Attention no longer offers one generic "End & Restore Now" for
every attention-worthy status. [`src/recoveryPresentation.ts`](src/recoveryPresentation.ts)'s
`classifyRecoveryAction()` refines it using nothing but the firmware's own
`snapshot_valid` boolean and its literal status text (`test/recoveryPresentation.test.ts`
pins every rule against the real firmware strings):

| Firmware situation | snapshot_valid | Presentation |
| --- | --- | --- |
| `OPERATOR DECISION REQUIRED ...` naming End Free Power as the retry | `true` | **Retry End & Restore** (primary) |
| `RECOVERY REQUIRED - saved snapshot found` | `true` | **Restore Saved Settings** (primary) |
| A restore verify step failed but the snapshot was retained (`... snapshot retained ...`) | `true` | **End & Restore Now**, but styled as a quiet secondary action, not the dominant CTA |
| `RECOVERY BLOCKED` / "deliberate recovery required" / "inverter writes locked" | any | **No actionable button at all** - a neutral explanation is shown instead; this will not clear on its own |
| `START FAILED` / an activation write/verify failure | `false` | **No actionable button** - there is no snapshot to restore |
| Anything else attention-worthy | any | Falls back to the original plain **End & Restore Now** (primary) |

No rule here invents a corrective action the firmware didn't already name,
and the top-level state classifier (`classifyFreePower()`) itself is
unchanged - this only refines how ONE already-recovery_attention state
presents its action.

## Scheduled Free Power (LATER)

The LATER tab presents - and never duplicates - the existing
`home-assistant/packages/ecco_free_power_schedule.yaml` package. This card
only stages its `input_number`/`input_datetime` entities and arms/cancels
via its own `input_boolean`/`script`; the package's own validation
automation (`ecco_free_power_schedule_arm_validation`) remains the sole
authority on whether an arm attempt is accepted.

- **Arm Schedule** (`input_boolean.turn_on`) is visually and semantically
  distinct from manual **Arm Free Power** - a violet calendar icon/accent
  versus the amber shield, and a completely different entity/service
  (`input_boolean.*_schedule_armed`, never `switch.*_write_enable`). Arming
  a schedule never touches the manual write-enable switch.
- The schedule banner (date/time, power, duration, a live "starts in"
  countdown, and **Cancel**) renders in **both** the NOW and LATER views,
  but **only once `armed` is the confirmed entity state** - never
  optimistically the instant the arm service call is issued, since the
  validation automation can reject it and turn the boolean back off (its
  outcome is always shown verbatim via `last_result`, e.g. `REJECTED -
  scheduled start must be in the future`).
- While a schedule is armed, its start/power/duration fields **lock** in the
  UI - cancel, edit, then re-arm is the only path, so an already-validated
  schedule is never silently mutated out from under the automation that
  validated it.
- The scheduled power slider's max is clamped to
  `sensor.ecco_free_power_schedule_status`'s `effective_power_limit_w`
  attribute when it's lower than the `input_number` entity's own schema max
  - reusing the site's real configured ceiling rather than a static number.
- The scheduled start uses a plain native `<input type="datetime-local">`,
  not an internal/lazily-loaded Home Assistant frontend element.
- **Hardware/safety states always win**: `src/schedule.ts`'s
  `resolveDisplayState()` can only ever upgrade the plain **Ready** state to
  **Scheduled** cosmetically - Unavailable, Recovery Attention, Deferred,
  Busy, Active and manual Armed are never concealed or reinterpreted by
  schedule state (`test/schedule.test.ts` pins this for every one of those
  states).

## Dump to Grid

Manual Dump to Grid V1 (2026-09-26): battery -> grid export, the sibling of
Free Power (grid -> battery charge). Same two-step ARM/START safety model,
same status-text-driven state machine (`src/dumpState.ts`'s `classifyDump()`,
a mirror of `classifyFreePower()` with one addition: it also takes
`snapshot_valid`, so the tile never shows Ready/Armed while the firmware
still holds a restore obligation - see `test/dumpState.test.ts`), same
two-tap End & Restore confirmation. See [`docs/DUMP_TO_GRID_V1.md`](../../docs/DUMP_TO_GRID_V1.md)
in the repository root for the full design/write-surface/recovery writeup.

**V1.1 (2026-09-26): closed-loop export controller.** `export_power` is now
a TARGET NET GRID EXPORT, not a battery ceiling - the firmware's
`dump_controller_tick` dynamically derives the actual battery discharge
ceiling from measured grid power. This card's config schema and tile are
unchanged by V1.1 (see `docs/DUMP_TO_GRID_V1.md` "Closed-loop export
controller (V1.1)" > "Presentation" - correct control semantics came first,
per the task brief). Two new plain sensor entities exist for anyone wiring
a supplementary display (e.g. a generic entities card) while a richer tile
is designed:

- `sensor.*_dump_to_grid_commanded_battery_ceiling` - the live, dynamically
  adjusted battery discharge ceiling.
- The existing `sensor.*_dump_to_grid_active_export_power` (already wired
  as `active_export_power` above) now reports the fixed target rather than
  the ceiling.

Configuring `dump_to_grid:` (see above) replaces the static preview shell
with the real tile. Omitting it keeps the original static "Coming Soon"
preview - no config, no entities, no `hass.callService` reachable from it at
all - so existing dashboards predating this feature render unchanged.

Same NOW/LATER selector as Free Power (2026-09-26 pre-live hardening):
`dump_to_grid.schedule` maps exactly the helpers
`home-assistant/packages/ecco_dump_to_grid_schedule.yaml` defines. LATER only
stages those helpers and arms/cancels via the package's own input_boolean /
script; at the start time the package stages, arms and presses START, and the
firmware re-checks every safety precondition. The package refuses to arm a
window that overlaps an armed Free Power schedule or a TOU slot with a charge
source set.

While ACTIVE the tile shows the Export Power / Stop SOC **latched at START**
(`active_export_power` / `active_stop_soc`, falling back to the firmware status
text) - never the staged numbers, which can still be edited. When the firmware
reports OPERATOR DECISION REQUIRED (or refuses an Accept), and
`recovery_arm` / `recovery_force_restore` / `recovery_accept` are configured, the
attention panel shows the recovery controls; the firmware still requires the
Recovery Arm and re-checks everything.

Deliberate V1 difference from Free Power, documented in `docs/DUMP_TO_GRID_V1.md`:

- **One extra staged value, Stop SOC** (`dump_to_grid.stop_soc`) - the
  minimum battery percentage Dump to Grid must not intentionally export
  below. Enforced entirely in firmware against the existing trusted battery
  SOC sensor; this card only stages and displays it.

The Active body additionally shows the live trusted battery SOC percentage
(`dump_to_grid.battery_soc`) alongside the countdown, since Stop SOC is a
percentage-based safety floor rather than a duration.

## Architecture

Same pattern as the sibling `ecco-energy-flow-card`: a single-file
LitElement custom card (`src/ecco-energy-actions-card.ts`) plus a portable,
entity-id-free config schema (`src/config.ts`), bundled by esbuild into one
dependency-free `dist/ecco-energy-actions-card.js` - the standard HACS
"plugin" shape, no build step required on the end user's side.

Pure, DOM-free logic lives in small modules (plus the plan views and controls under `src/plan/`: `planActions.ts` the closed list of calls,
`controlsModel.ts` what is offered, `controls.ts` the buttons, `clock.ts` the browser's zone), all unit tested without a DOM (see `test/`):

- `src/freePowerState.ts` - the seven-state hardware classifier.
- `src/recoveryPresentation.ts` - the Recovery Attention action refinement.
- `src/schedule.ts` - schedule banner/lock classification, the
  hardware-always-wins display-state merge, and every schedule service-call
  mapping.
- `src/utils/time.ts` / `src/utils/format.ts` - local-timestamp parsing/
  formatting and HA state coercion. `utils/format.ts` intentionally
  duplicates a few small formatters from the sibling card's own
  `utils/format.ts` rather than importing across packages: each card bundles
  to one standalone file for HACS, and there is no shared workspace between
  them.

Registers itself via `window.customCards` (same pattern as
`ecco-energy-flow-card`) so it appears in Home Assistant's Lovelace card
picker with a name/description, not just as a raw `custom:` type string.

## Development

```bash
npm install
npm run typecheck   # tsc --noEmit, strict mode
npm run test         # node's built-in test runner against src/*.ts directly (Node 22.6+/23.6+ strips types natively - no build step for tests)
npm run build         # esbuild -> dist/ecco-energy-actions-card.js (minified)
npm run watch         # esbuild in watch mode, unminified with inline sourcemaps
```

## License

GPL-3.0-or-later, the licence of the ECCO-Pro project (see the repository's `LICENSE` file).

The built file `dist/ecco-energy-actions-card.js` also contains the Lit library (BSD-3-Clause, Copyright 2017
Google LLC). Its licence notices are kept at the end of that file, and the full Lit licence text is in
`frontend/LIT-LICENSE.txt`.
