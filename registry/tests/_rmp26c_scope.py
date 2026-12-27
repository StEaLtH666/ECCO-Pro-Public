"""rmp26c (pull request 96 stacked on pull request 95: the honest re-seal of the stacked tree, 27 Dec 2026; chain entry after rmp26b). Read only, offline, nothing installed.
Pull request 96 changed TWO files that earlier records pin: the firmware YAML (chain-pinned: declared by the chain entry fw25) and the Free Power schedule package (frozen: declared here). It also added files, and two frozen suites pin lists that must know them.
Each change is declared here, once:
FROZEN (pub0 target) edit: home-assistant/packages/ecco_free_power_schedule.yaml, four exact pairs (the automatic booking arranger, B5, and the press identity, E-2; offline, not installed; stricter only):
  (a) a comment block says that a booking of the owner's standing-permission arranger goes through the same helpers an owner uses, that its origin record starts with AUTO, and that the start script presses the start button for such a booking only while
      the origin sensor reads AUTO (read again just before EACH press); anything else presses nothing and ends in the refusal branch that already exists;
  (b) one new helper, input_text.ecco_free_power_start_press_context: the context id of the running start script, written by the run itself right before each press and cleared when the run ends, so that the lease guard can tell ECCO's own press from any other press;
  (c) the start script's press condition gets ONE more term (stricter only: a booking the owner armed, a booking with no origin record and a house without the automatic path pass it exactly as before), and the run writes its own context id right before the press (it gates nothing);
  (d) the run clears that context id when the result has been written.
FROZEN (pub0 target) edit: registry/tests/test_failback_shadow_evaluator.py, ONE pair. Its Z11 proof pins the files that may name the two schedule result helpers: the two schedule packages, the schedule gate (a declared writer) and the declared READ-ONLY readers. The three automatic-path packages
  ecco_auto_permission.yaml, ecco_auto_sessions.yaml and ecco_lease_guard_auto.yaml name the helpers inside Jinja state reads only (never a write), so they join the declared readers; the proof still requires reader_problems() clean for each (no helper named outside a states() read, no shadow token), no check is loosened.
FROZEN (pub0 target) edit: home-assistant/tests/test_ecco_shadow_check_ux.py, ONE pair. The suite pins the per-package count of every non-template key (script, automation, input_*) to the FB-B3 one; the helper of (b) is the only new key of an existing package,
  so the count of input_text in the Free Power schedule package reads 2 instead of 1. The count stays exact, no check is loosened, no digest of the suite's other pins moves. (The edits of the two frozen suite files themselves are applied by the stack kit: see the stage notes.)
ADDED (the new automatic-path packages and their suites, the intelligence modules and suites, the runtime modules, the document and this module; listed in ADDED_FILES): the folder pins of the older suites skip them as files a post-export entry added.
ZERO firmware (the firmware YAML is the entry fw25's), ecco_core, registry data or Modbus operation is changed by this module; no write of any kind; nothing installed. Not edited here: the Real House card and artwork, any alert level (the 11 kW import alert stays a WARNING),
every safety gate only stays the same or gets stricter.

Same technique as the earlier post-export scope modules: every verbatim edit is held HERE as an exact (before, after) pair, generated from the real files by a script that printed every digest; the reverter raises unless each of its edits is present exactly once.
This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

import hashlib

ID = 'rmp26c'

ADDED_FILES = frozenset({
    'custom_components/ecco_intelligence/runtime/plan_link.py',
    'custom_components/ecco_intelligence/runtime/solar_coord.py',
    'custom_components/ecco_intelligence/runtime/solar_feed.py',
    'custom_components/ecco_intelligence/tests/test_runtime_plan_link.py',
    'custom_components/ecco_intelligence/tests/test_runtime_solar_coord.py',
    'custom_components/ecco_intelligence/tests/test_runtime_solar_coord_l2.py',
    'custom_components/ecco_intelligence/tests/test_runtime_solar_feed.py',
    'custom_components/ecco_intelligence/tests/test_runtime_solar_record.py',
    'docs/intelligence/INTELLIGENCE_SOLAR_COORDINATION.md',
    'home-assistant/packages/ecco_auto_evidence.yaml',
    'home-assistant/packages/ecco_auto_messages.yaml',
    'home-assistant/packages/ecco_auto_permission.yaml',
    'home-assistant/packages/ecco_auto_sessions.yaml',
    'home-assistant/packages/ecco_auto_value.yaml',
    'home-assistant/packages/ecco_export_permission.yaml',
    'home-assistant/packages/ecco_lease_guard_auto.yaml',
    'home-assistant/packages/ecco_night_plan.yaml',
    'home-assistant/tests/test_ecco_auto_evidence.py',
    'home-assistant/tests/test_ecco_auto_export_permission.py',
    'home-assistant/tests/test_ecco_auto_messages.py',
    'home-assistant/tests/test_ecco_auto_permission.py',
    'home-assistant/tests/test_ecco_auto_press_check.py',
    'home-assistant/tests/test_ecco_auto_press_ended.py',
    'home-assistant/tests/test_ecco_auto_press_identity.py',
    'home-assistant/tests/test_ecco_auto_press_proof.py',
    'home-assistant/tests/test_ecco_auto_press_residual.py',
    'home-assistant/tests/test_ecco_auto_sessions.py',
    'home-assistant/tests/test_ecco_auto_support.py',
    'home-assistant/tests/test_ecco_auto_value.py',
    'home-assistant/tests/test_ecco_night_plan.py',
    'home-assistant/tests/test_ecco_night_plan_e2e.py',
    'home-assistant/tests/test_ecco_nobody_arms.py',
    'intelligence/free_session.py',
    'intelligence/night_plan.py',
    'intelligence/solar_pool.py',
    'intelligence/solar_record.py',
    'intelligence/solar_replay.py',
    'intelligence/solar_trust.py',
    'intelligence/surplus.py',
    'intelligence/tests/_solar_coord_fixtures.py',
    'intelligence/tests/test_intel_free_session.py',
    'intelligence/tests/test_intel_night_plan.py',
    'intelligence/tests/test_intel_solar_coord_wiring.py',
    'intelligence/tests/test_intel_solar_pool.py',
    'intelligence/tests/test_intel_solar_record.py',
    'intelligence/tests/test_intel_solar_replay.py',
    'intelligence/tests/test_intel_solar_trust.py',
    'intelligence/tests/test_intel_strict_night_advice.py',
    'intelligence/tests/test_intel_surplus.py',
    'intelligence/tests/test_intel_would_dump.py',
    'intelligence/would_dump.py',
    'registry/tests/_rmp26c_scope.py',
})


def _blk(s: str) -> str:
    """A raw triple-quoted literal that starts on the line after the opening quotes: drops that first newline."""
    assert s.startswith("\n") and s.endswith("\n") and "\r" not in s
    return s[1:]


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _swap(text: str, find: str, put: str, what: str, state: str) -> str:
    n = text.count(find)
    if n != 1:
        raise AssertionError(f"{ID} scope: {what} must be {state} exactly once, found {n}x: {find[:70]!r}")
    i = text.index(find)
    return text[:i] + put + text[i + len(find):]


def _revert(text: str, edits: tuple, what: str) -> str:
    out = text
    for k, (before, after) in reversed(list(enumerate(edits))):
        out = _swap(out, after, before, f"{what} edit {k}", "present")
    for k, (before, _after) in enumerate(edits):
        n = out.count(before)
        if n != 1:
            raise AssertionError(f"{ID} scope: {what} anchor {k} must be unique once the edits are removed, found {n}x")
    return out


def _apply(text: str, edits: tuple, what: str) -> str:
    out = text
    for k, (before, after) in enumerate(edits):
        if after in out:
            raise AssertionError(f"{ID} scope: {what} edit {k} is already present")
        out = _swap(out, before, after, f"{what} anchor {k}", "found")
    return out


# ---- (PEX frozen edit) home-assistant/packages/ecco_free_power_schedule.yaml ----
FREE_REL = 'home-assistant/packages/ecco_free_power_schedule.yaml'
FREE_EDITS = (
    (_blk(r"""
# for Home Assistant's clock to agree with it; if that never happens the capture stays unknown (fail closed).

input_boolean:
  ecco_free_power_schedule_armed:
"""),
     _blk(r"""
# for Home Assistant's clock to agree with it; if that never happens the capture stays unknown (fail closed).

# AUTOMATIC BOOKINGS (B5, 26 Dec 2026; offline, not installed): the owner's standing-permission arranger (ecco_auto_sessions.yaml) books a run through the same helpers an owner uses. For such a booking the
# origin record (input_text.ecco_auto_origin_free_power, written by ecco_auto_permission.yaml) starts with AUTO; and the start script then presses the start button only while
# sensor.ecco_auto_origin_free_power reads AUTO (a valid permission and every readiness check of the arranger), read again just before EACH press. Anything else presses nothing: the existing refusal branch (the one
# for an arm or staged values that are not confirmed) switches the write enable off, says so and looks again after 5 seconds, until the schedule gate has disarmed the booking (about a minute) or the 10 minute
# retry window ends. STRICTER ONLY: one extra condition, (the sensor reads AUTO) or (the origin record does not start with AUTO; and is not an unreadable record of a booking the arranger made: review finding
# FPD-16, an origin record that reads unknown or unavailable while the arranger's booking record says BOOKED or STARTING for exactly the schedule's start counts as automatic and presses nothing). A booking the
# owner armed, a booking with no origin record and a house where the automatic path is not installed (neither entity exists) pass it exactly as before; test_ecco_auto_press_check.py proves that against this
# package without the condition.

input_boolean:
  ecco_free_power_schedule_armed:
""")),
    (_blk(r"""
  ecco_free_power_schedule_last_result:
    name: ECCO Free Power Schedule Last Result
    max: 255

"""),
     _blk(r"""
  ecco_free_power_schedule_last_result:
    name: ECCO Free Power Schedule Last Result
    max: 255

  # PRESS IDENTITY (round 11, owner-coordinator decision E-2 of 27 Dec 2026; offline, not installed): the context id of THIS script run, written by the run itself right before each press of the start
  # button, so that the lease guard (ecco_lease_guard_auto.yaml) can tell ECCO's own press from any other press by comparing it with the context id of the button's state change (proven on the isolated Home
  # Assistant 2026.12.2 by the lab lane p96-lab2: a press made by this run carries the run's own id, a press by anything else carries another id). Never edit it by hand. The run clears it when it ends.
  ecco_free_power_start_press_context:
    name: ECCO Free Power Start Press Context
    max: 255

""")),
    (_blk(r"""
                               and is_state('input_boolean.ecco_free_power_schedule_armed', 'on')
                               and as_timestamp(states.input_boolean.ecco_free_power_schedule_armed.last_changed, 0) <= (run_started | float(0))
                               and (states('sensor.ecco_config_maximum_grid_charge_power') | int(0)) >= (requested_power | int(0)) }}
                      then:
                        # The firmware counts a start attempt only when its gate passes (published every 30 s).
                        - variables:
                            attempts_before: "{{ states('sensor.ecco_clock_dongle_free_power_start_attempts_since_boot') }}"
                        - action: button.press
                          continue_on_error: true
"""),
     _blk(r"""
                               and is_state('input_boolean.ecco_free_power_schedule_armed', 'on')
                               and as_timestamp(states.input_boolean.ecco_free_power_schedule_armed.last_changed, 0) <= (run_started | float(0))
                               and (states('sensor.ecco_config_maximum_grid_charge_power') | int(0)) >= (requested_power | int(0))
                               and (is_state('sensor.ecco_auto_origin_free_power', 'AUTO')
                                    or not (states('input_text.ecco_auto_origin_free_power').startswith('AUTO;')
                                            or (states('input_text.ecco_auto_origin_free_power') in ['unknown', 'unavailable']
                                                and states('input_text.ecco_auto_booking_free_power').startswith(('BOOKED;', 'STARTING;'))
                                                and ((states('input_text.ecco_auto_booking_free_power').split(';') + ['', '', ''])[2] | int(0))
                                                    == (as_timestamp(states('input_datetime.ecco_free_power_schedule_start'), 0) | int(0))))) }}
                      then:
                        # The firmware counts a start attempt only when its gate passes (published every 30 s).
                        - variables:
                            attempts_before: "{{ states('sensor.ecco_clock_dongle_free_power_start_attempts_since_boot') }}"
                        # E-2 (round 11): this run's own context id, written right BEFORE the press, in the same run. It gates nothing: if the write fails the press is made all the same and the guard then
                        # cannot tell it from a foreign press (it leaves the run alone: the safe direction). Home Assistant always defines `context` in a script run; the test interpreters of the other suites do not,
                        # so an undefined context writes an empty text (nothing then matches: the same safe direction).
                        - action: input_text.set_value
                          continue_on_error: true
                          target:
                            entity_id: input_text.ecco_free_power_start_press_context
                          data:
                            value: "{{ context.id if context is defined and context is not none else '' }}"
                        - action: button.press
                          continue_on_error: true
""")),
    (_blk(r"""
        target:
          entity_id: switch.ecco_clock_dongle_free_power_write_enable
      # The owner hears about every failure at once; a later success clears the alert.
      - if:
"""),
     _blk(r"""
        target:
          entity_id: switch.ecco_clock_dongle_free_power_write_enable
      # E-2 (round 11): the press identity is cleared when the result has been written (the run is over; a later press can never carry this run's id).
      - action: input_text.set_value
        continue_on_error: true
        target:
          entity_id: input_text.ecco_free_power_start_press_context
        data:
          value: ""
      # The owner hears about every failure at once; a later success clears the alert.
      - if:
""")),
)


def pre_rmp26c_free(text: str) -> str:
    """home-assistant/packages/ecco_free_power_schedule.yaml with exactly rmp26c's edits undone (a frozen reverter of chain entry rmp26c, PEX): its text as of rmp26b."""
    return _revert(text, FREE_EDITS, FREE_REL)


pre_rmp26c_free.edits = FREE_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


def add_rmp26c_free(text: str) -> str:
    """Applies rmp26c's home-assistant/packages/ecco_free_power_schedule.yaml edits to the text as of rmp26b (the round trip)."""
    return _apply(text, FREE_EDITS, FREE_REL)


# ---- (PEX frozen edit) home-assistant/tests/test_ecco_shadow_check_ux.py ----
SHTEST_REL = 'home-assistant/tests/test_ecco_shadow_check_ux.py'
SHTEST_EDITS = (
    (_blk(r"""
          "ecco_free_power_schedule.yaml": {"input_boolean": 1, "input_datetime": 2, "input_number": 2, "input_text": 1, "script": 2, "automation": 4},   # r9: +1 captured-start helper, +1 capture automation
"""),
     _blk(r"""
          "ecco_free_power_schedule.yaml": {"input_boolean": 1, "input_datetime": 2, "input_number": 2, "input_text": 2, "script": 2, "automation": 4},   # r9: +1 captured-start helper, +1 capture automation; rmp26c: +1 press-context helper (pull request 96)
""")),
)


def pre_rmp26c_shtest(text: str) -> str:
    """home-assistant/tests/test_ecco_shadow_check_ux.py with exactly rmp26c's edit undone (a frozen reverter of chain entry rmp26c, PEX): its text as of rmp26b."""
    return _revert(text, SHTEST_EDITS, SHTEST_REL)


pre_rmp26c_shtest.edits = SHTEST_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


def add_rmp26c_shtest(text: str) -> str:
    """Applies rmp26c's home-assistant/tests/test_ecco_shadow_check_ux.py edit to the text as of rmp26b (the round trip)."""
    return _apply(text, SHTEST_EDITS, SHTEST_REL)


# ---- (PEX frozen edit) registry/tests/test_failback_shadow_evaluator.py ----
EVALTEST_REL = 'registry/tests/test_failback_shadow_evaluator.py'
EVALTEST_EDITS = (
    (_blk(r"""
# undeclared writer / reader). bpd1: the start bypass detector. Declare a reader here only with reader_problems() clean and its own suite.
SCHEDULE_RESULT_READERS = ("home-assistant/packages/ecco_start_bypass_detector.yaml",)
"""),
     _blk(r"""
# undeclared writer / reader). bpd1: the start bypass detector. rmp26c (pull request 96, the automatic path): the owner permission arranger, the booking arranger and the lease guard read the helpers inside Jinja templates only (a read, never a write).
# Declare a reader here only with reader_problems() clean and its own suite.
SCHEDULE_RESULT_READERS = ("home-assistant/packages/ecco_start_bypass_detector.yaml", "home-assistant/packages/ecco_auto_permission.yaml",
                           "home-assistant/packages/ecco_auto_sessions.yaml", "home-assistant/packages/ecco_lease_guard_auto.yaml")
""")),
)


def pre_rmp26c_evaltest(text: str) -> str:
    """registry/tests/test_failback_shadow_evaluator.py with exactly rmp26c's edit undone (a frozen reverter of chain entry rmp26c, PEX): its text as of rmp26b."""
    return _revert(text, EVALTEST_EDITS, EVALTEST_REL)


pre_rmp26c_evaltest.edits = EVALTEST_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


def add_rmp26c_evaltest(text: str) -> str:
    """Applies rmp26c's registry/tests/test_failback_shadow_evaluator.py edit to the text as of rmp26b (the round trip)."""
    return _apply(text, EVALTEST_EDITS, EVALTEST_REL)


# The chain-pinned files this entry edits, with their reverters (the chain entry's reverts): none.
PINNED_REVERTERS = {}

# The frozen files this entry edits, with their reverters (the chain entry's frozen_reverts).
FROZEN_REVERTERS = {
    FREE_REL: pre_rmp26c_free,
    SHTEST_REL: pre_rmp26c_shtest,
    EVALTEST_REL: pre_rmp26c_evaltest,
}
