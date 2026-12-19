# ECCO Recovery panel card (Geek, admin)

The Universal Recovery Manager (URM) on one panel: state in plain words, the record of the current or last episode (reason, result, what is
held back and why), the journal (last safety event, last stop, planned versus emergency, counters), the ten re-activation checks (the dongle's own list, FW-031; a failing "Restore verified" check carries one plain sentence that the dongle is checking the inverter again, which usually clears within one to two minutes after a stop or a restore), and the
saved profile exactly as the owner saved it (a deliberate 0 % target stays 0 %). A dependency-free ES module; status: source and
tests only, NOT installed, NOT live-proven. It sits beside the existing `ecco-fallback-recovery-card` (profile Review, Arm and Save; its wording is the saved profile's since UI3).

## Controls (administrator only; Geek dashboard)

| Control | Calls | Confirmation |
|---|---|---|
| STOP GRID CHARGING (F4), own region at the top | `button.press` | none (one tap) |
| Restore saved profile | the configured restore script | inline, names the profile generation |
| Re-activate ECCO | the re-activate script (enabled only when the firmware reports ready) | inline, names the event number |
| Accept the inverter as it is | the accept script | inline; says it does NOT restore the profile |
| Set mode FULL / PROTECT ONLY | the set-mode script with `mode` | inline |
| End lease / End and keep grid stopped | `button.press` | inline; says END is not an emergency stop |
| Lease recovery tools (rarely needed): arm; put the original charging current back (Gentle); keep the current state and close the Gentle session | `switch.turn_on`, then `button.press` while the arm reads on | inline |

Every call is trusted-click only and goes through one function (`serviceFor`); the card never types the firmware's confirmation phrases
(the scripts do) and never writes the profile. A refused request is the firmware's answer. Unreadable latch counts as latched.

A button entity that has never been pressed reads `unknown` in Home Assistant, and that is pressable: STOP GRID CHARGING, both END buttons and
the two Gentle recovery buttons are new entities that read unknown from the flash until each is first pressed, so only a missing or
unavailable button is drawn disabled. The arm SWITCH and every sensor keep the rule that unknown is an unreadable value.

## Configuration

```yaml
type: custom:ecco-recovery-panel-card
entities:    # required: recovery_state, recovery_required, f4_button; the rest as in the contract (section 12 "Recovery panel")
  recovery_state: sensor.<id>
  ...
scripts:     # restore_profile, reactivate, accept, set_mode
  restore_profile: script.<id>
```

## Tests

`npm test`: derivation, parsers, token tables against the contract, rendering, the confirmation flow, the element and source guards (two
`callService` sites only).

## UI3: the design package (dashboard phase 2, UI_SPEC 3.8 and 4.3)

The card carries the generated design region (`// <ecco-design:begin>` ... `end`, kept current by `node frontend/ecco-design/tools/sync_design.mjs --write`) and paints its own
flat card, so it follows the Home Assistant light or dark theme (host attributes `data-ecco-theme`, `data-surface`, optional `data-ecco-motion="off"` and `data-ecco-perf="low"` from the
config keys `surface`, `theme`, `perf`, `motion`). The card's own rules use design tokens only (no raw colour, no Home Assistant variable).

Order: state and the 56 px STOP GRID CHARGING region, then the recovery controls, then the record, the journal, the re-activation readiness and the saved profile as folds. The folds open
by themselves while a latch is set, something is held back or a fault is unresolved (the lease tools while the arm is on, the profile while it is not valid); a fold the person opens or
closes keeps that state across updates, and a panel whose text did not change is not painted again. Wording (COPY_AUDIT RP-07, RP-12, RP-13): "Restore saved profile", "Lease recovery
tools (rarely needed)" with "Put the original charging current back (Gentle)" and "Keep the current state and close the Gentle session", "Review and save a new profile on the Saved profile card below."

## Re-activation readiness while nothing is latched (UI5)

The ten re-activation checks matter only while a recovery is open. With the recovery state NONE and nothing latched, the readiness fold's head line reads "Re-activation checks apply only while a recovery is open." (the ten checks stay listed, a failing one still marked). A failing `PROFILE_GENERATION_CHANGED` there gets one plain sentence: the recovery record is stamped with the profile generation only when a recovery begins, so a profile saved afterwards differs until the next recovery starts. That sentence is not shown while a recovery is open, when the same failing check is a real blocker.
