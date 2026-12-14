# ECCO Recovery panel card (Geek, admin)

The Universal Recovery Manager (URM) on one panel: state in plain words, the record of the current or last episode (reason, result, what is
held back and why), the journal (last safety event, last stop, planned versus emergency, counters), the eleven re-activation checks, and the
saved fallback profile exactly as the owner saved it (a deliberate 0 % target stays 0 %). A dependency-free ES module; status: source and
tests only, NOT installed, NOT live-proven. It sits beside the existing `ecco-fallback-recovery-card` (profile Review, Arm and Save), which is
unchanged.

## Controls (administrator only; Geek dashboard)

| Control | Calls | Confirmation |
|---|---|---|
| STOP GRID CHARGING (F4), own region at the top | `button.press` | none (one tap) |
| Restore fallback profile | the configured restore script | inline, names the profile generation |
| Re-activate ECCO | the re-activate script (enabled only when the firmware reports ready) | inline, names the event number |
| Accept the inverter as it is | the accept script | inline; says it does NOT restore the profile |
| Set mode FULL / PROTECT ONLY | the set-mode script with `mode` | inline |
| End lease / End and keep grid stopped | `button.press` | inline; says END is not an emergency stop |
| Gentle recovery tools: arm, force restore original, accept current state | `switch.turn_on`, then `button.press` while the arm reads on | inline |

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
