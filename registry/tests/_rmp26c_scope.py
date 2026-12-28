"""rmp26c (pull request 96 stacked on pull request 95: the honest re-seal of the stacked tree, 27 Dec 2026; chain entry after rmp26b). Read only, offline, nothing installed.
Pull request 96 changed TWO files that earlier records pin: the firmware YAML (chain-pinned: declared by the chain entry fw25) and the Free Power schedule package (frozen: declared here). It also added files, and two frozen suites pin lists that must know them.
Each change is declared here, once:
CHAIN-PINNED edit (the deployment manifest re-seal of 28 Dec 2026): deployment/ha-manifest.yaml, ONE exact (before, after) pair. The deploy list named 43 of the 52 package files; the eight packages of pull request 96 were missing
  (ecco_auto_evidence, ecco_export_permission, ecco_auto_value, ecco_auto_permission, ecco_night_plan, ecco_auto_sessions, ecco_auto_messages, ecco_lease_guard_auto), although the schedule gate that the list does name refuses by design
  without two of them (without the permission package every armed schedule is disarmed, without the export permission package every Dump to Grid start is refused: both fail closed). The pair appends the eight stanzas after the intent package
  (each says what it is, what it needs and how it installs; restart_required true for the six with helpers or automations, false for the two that are template entities only) and corrects the kit comment in the same place from a 61-file kit
  to the 69 files the kit tool builds with this tree. No existing stanza, key or value changes; nothing is installed or enabled by the list. One package, the Time-of-Use schedule adapter, stays unlisted on purpose: it is not a pull request 96 file
  and a guard suite pins that it is not listed.
FROZEN (pub0 target) edit: home-assistant/packages/ecco_free_power_schedule.yaml, four exact pairs (the automatic booking arranger, B5, and the press identity, E-2; offline, not installed; stricter only):
  (a) a comment block says that a booking of the owner's standing-permission arranger goes through the same helpers an owner uses, that its origin record starts with AUTO, and that the start script presses the start button for such a booking only while
      the origin sensor reads AUTO (read again just before EACH press); anything else presses nothing and ends in the refusal branch that already exists;
  (b) one new helper, input_text.ecco_free_power_start_press_context: the context id of the running start script, written by the run itself right before each press and cleared when the run ends, so that the lease guard can tell ECCO's own press from any other press;
  (c) the start script's press condition gets ONE more term (stricter only: a booking the owner armed, a booking with no origin record and a house without the automatic path pass it exactly as before), and the run writes its own context id right before the press (it gates nothing);
  (d) the run clears that context id when the result has been written.
FROZEN (pub0 target) edit: registry/tests/test_failback_shadow_evaluator.py, ONE pair. Its Z11 proof pins the files that may name the two schedule result helpers: the two schedule packages, the schedule gate (a declared writer) and the declared READ-ONLY readers. The three automatic-path packages
  ecco_auto_permission.yaml, ecco_auto_sessions.yaml and ecco_lease_guard_auto.yaml name the helpers inside Jinja state reads only (never a write), so they join the declared readers; the proof still requires reader_problems() clean for each (no helper named outside a states() read, no shadow token), no check is loosened.
FROZEN (pub0 target) edit: home-assistant/tests/test_ecco_shadow_check_ux.py, ONE pair. The suite pins the per-package count of every non-template key (script, automation, input_*) to the FB-B3 one; the helper of (b) is the only new key of an existing package,
  so the count of input_text in the Free Power schedule package reads 2 instead of 1. The count stays exact, no check is loosened, no digest of the suite's other pins moves. (The edits of the two frozen suite files themselves are in the tree since commit be945fa0; the digests the chain declares for them are the ones those files now have.)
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
    'home-assistant/tests/_ecco_auto_support.py',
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


# ---- (chain-pinned edit) deployment/ha-manifest.yaml ----
MANIFEST_REL = 'deployment/ha-manifest.yaml'
MANIFEST_EDITS = (
    (_blk(r"""
  # the 61-file kit with the scoring block of the diagnostics download) installs by its own kit route, as the SHADOW, Ghost and power-balance kits did, and is not listed here.
  - source: home-assistant/packages/ecco_intent.yaml
    destination: /config/packages/ecco_intent.yaml
    method: ssh_file_copy
    restart_required: false
"""),
     _blk(r"""
  # the 69-file kit with the scoring block of the diagnostics download and, from pull request 96, the night plan link and the solar coordination) installs by its own kit route, as the SHADOW, Ghost and power-balance kits did, and is not listed here.
  - source: home-assistant/packages/ecco_intent.yaml
    destination: /config/packages/ecco_intent.yaml
    method: ssh_file_copy
    restart_required: false

  # The automatic path of pull request 96: the eight packages below (NONE installed, NONE live-proven, every automatic behaviour DEFAULT OFF; nothing is installed or enabled by this list: the deploy tool copies, checks the configuration and restarts Home Assistant only as
  # separately approved steps, and the order of the stanzas in this list does not matter). They are listed in the order of their dependencies. Install them TOGETHER with the changed ecco_free_power_schedule.yaml and the schedule gate, in ONE deployment with ONE full Home Assistant
  # restart, and only with the owner's separate install authorisation: ecco_schedule_gate.yaml refuses by design when its partners are missing (without ecco_auto_permission.yaml every ARMED schedule is disarmed, without ecco_export_permission.yaml every Dump to Grid start is
  # refused; both fail closed, never open), so a schedule the owner has armed would be disarmed by a deployment that leaves those two packages out.
  # Automatic path evidence - A2 (NOT installed, NOT LIVE-PROVEN; RECORDS AND REPORTS ONLY). The run record and the evidence state of Free Power and Dump to Grid, per function: NONE, SUPERVISED or LEFT_ALONE, tied to the firmware build, the power and the export figure the proof was made on, so that a firmware flash or a new export figure leaves no old record looking valid. A fresh install reads NONE for both functions: no earlier run counts and nothing is seeded. Three scripts that write only this package's own helpers; it presses, arms, starts and writes nothing else and calls no dongle service. After the install the owner sets his own user id helper once; until he does no script here can raise a record (fail closed). Install with the ONE full Home Assistant restart (new helpers). Delete the file and restart to remove it.
  - source: home-assistant/packages/ecco_auto_evidence.yaml
    destination: /config/packages/ecco_auto_evidence.yaml
    method: ssh_file_copy
    restart_required: true
  # Export permission record - A3 (NOT installed, NOT LIVE-PROVEN; RECORDS AND REPORTS ONLY). The permitted export figure the owner confirms from his own network paperwork, typed twice with its basis and its letter date, kept next to the dongle's own maximum grid export and power ceiling as they were at the moment of confirming: CONFIRMED, NOT_CONFIRMED, MISMATCH or unreadable. The figure is an owner setting: this file holds none, invents none and never raises one. It writes no register and no dongle number and presses and arms nothing; its one automation only turns its own tick off. Needs ecco_auto_evidence.yaml (the owner id helper) and ecco_dump_limits.yaml. INSTALL ORDER MATTERS: ecco_schedule_gate.yaml reads its state and refuses every Dump to Grid start until a figure is CONFIRMED (and, without this file, refuses every Dump to Grid start as well: fail closed), so install it WITH the gate. It never blocks an End, a Cancel, an Off or a restore. Install with the ONE full Home Assistant restart (new helpers). Delete the file and restart to remove it (the gate then keeps refusing Dump to Grid starts).
  - source: home-assistant/packages/ecco_export_permission.yaml
    destination: /config/packages/ecco_export_permission.yaml
    method: ssh_file_copy
    restart_required: true
  # Automatic path value - A4 (NOT installed, NOT LIVE-PROVEN; ADVICE AND DISPLAY ONLY). Two owner helpers and six template entities (five sensors and one binary sensor): the tariff facts an automatic Free Power or Dump to Grid must read and a worth-it verdict that never counts a purchase at the cheap rate to export it (it reads no import price at all; the only energy it values is energy that came from the sun, and at a flat export price it says what share of the sun would have to be wasted). Nothing is built in: every price, wear figure and efficiency is read live, and a missing, stale or unaccepted input gives HOLD, never a guess. No automation, script, service call or write of any kind; nothing reads it until the arranger or a dashboard is wired to it (parked). The Octopus ids in it are the site placeholders that the site renderer fills in. Install = copy the file, check the configuration and RELOAD Template entities and Input texts; no restart, which is why restart_required is false here. Delete the file and reload to remove it.
  - source: home-assistant/packages/ecco_auto_value.yaml
    destination: /config/packages/ecco_auto_value.yaml
    method: ssh_file_copy
    restart_required: false
  # Standing permission - A7 (NOT installed, NOT LIVE-PROVEN; DEFAULT OFF; THIS PACKAGE CAN ONLY TURN THINGS OFF). The owner's dated standing permission per function (today Free Power only: a Dump to Grid permission is refused, DUMP_PARKED), given from a proposal he saw and confirmed with a second tap, with its state (OFF, SUSPENDED, INVALID, EXPIRED, USED_UP or VALID, also in plain English) and its restart rule: a Home Assistant restart, a template reload or a restored backup suspends it until the owner's own Resume. It also writes the ORIGIN record of every armed booking (OWNER, AUTO, or the reason the booking is not trusted). It never arms, starts, ends, schedules or presses anything: outside its own helpers it only turns an armed helper OFF, and only for a booking whose origin says AUTO. Needs ecco_auto_evidence.yaml (and ecco_auto_sessions.yaml for a booking). INSTALL ORDER MATTERS: ecco_schedule_gate.yaml reads its origin sensors, so install it WITH the gate: without it every ARMED schedule is disarmed (fail closed). Install with the ONE full Home Assistant restart (new helpers and a new boot marker).
  - source: home-assistant/packages/ecco_auto_permission.yaml
    destination: /config/packages/ecco_auto_permission.yaml
    method: ssh_file_copy
    restart_required: true
  # Night plan - READ-ONLY (NOT installed, NOT LIVE-PROVEN; ADVICE AND DISPLAY ONLY). The one energy plan for tonight and tomorrow, as nine small template entities (eight sensors and one binary sensor) read from sensor.ecco_energy_plan_record, which the Intelligence integration publishes. Until that integration is installed and publishes, every sensor reads unavailable, NO_PLAN or STALE, and a consumer falls back to the slot's own target exactly as it does today. Template entities only: no helper, script, automation, service call or write of any kind, and no dongle or inverter entity is read. Nothing reads it until the owner wires Gentle Charging or a dashboard to it (a separate, approved change). Install = copy the file and reload Template entities; no restart, which is why restart_required is false here. Delete the file and reload to remove it.
  - source: home-assistant/packages/ecco_night_plan.yaml
    destination: /config/packages/ecco_night_plan.yaml
    method: ssh_file_copy
    restart_required: false
  # Session arranger - A8 (NOT installed, NOT LIVE-PROVEN; DEFAULT OFF). The ONE file that may arm a schedule, and only a Free Power one, only under the owner's standing permission, one dated session at a time, through the same helpers an owner uses: the schedule validator, the schedule gate, the Free Power start script and the dongle then judge every booking again and each can only refuse (the dongle's refusal is final). With no permission given it arranges nothing and writes only its own result text; the Dump to Grid arranger gates are stubs. It never raises or widens a permission, a power, an export figure, a ceiling or a supply limit, never retries a start the dongle refused and never starts a run that was missed. Needs ecco_auto_permission.yaml, ecco_auto_evidence.yaml, ecco_schedule_gate.yaml, ecco_plan_helpers.yaml, ecco_free_power_schedule.yaml, ecco_runtime_config.yaml and the alert path packages (ecco_alert_helpers.yaml, ecco_alert_scripts.yaml, ecco_alerts.yaml); install ecco_auto_messages.yaml WITH it (without its verdict watcher the arranger books one run and then waits). Nothing happens until the owner has proved the function, recorded LEFT_ALONE, proposed and given the permission and resumed it after the restart. Install with the ONE full Home Assistant restart.
  - source: home-assistant/packages/ecco_auto_sessions.yaml
    destination: /config/packages/ecco_auto_sessions.yaml
    method: ssh_file_copy
    restart_required: true
  # Automatic path messages - A9 (NOT installed, NOT LIVE-PROVEN; it only WATCHES and TELLS, apart from the verdict record). Plain-English phone messages for the automatic path (who armed a run, a booking that was stopped, what ended a run and why, a morning report) and the verdict watcher that writes the verdict of each automatic run into the evidence record. It has its OWN message script, tag family and channel at normal priority and never calls script.ecco_alert_raise, so it uses no alarm stream, alert latch, acknowledge loop or alert key and cannot wake the owner the way an alarm does; the alarms of the alert path are unchanged. A failure of the phone service stays inside the message script. It arms, starts, ends and presses nothing. The phone target is the placeholder notify.mobile_app_OWNER_PHONE that the reviewed installer replaces from the owner's private phone file; until then the message script fails inside itself only. Deploy WITH ecco_auto_sessions.yaml and ecco_auto_evidence.yaml. Install with the ONE full Home Assistant restart (a new input_text and template sensors).
  - source: home-assistant/packages/ecco_auto_messages.yaml
    destination: /config/packages/ecco_auto_messages.yaml
    method: ssh_file_copy
    restart_required: true
  # Lease guard, automatic Free Power runs only - A8 (NOT installed, NOT LIVE-PROVEN; THIS GUARD NEEDS THE OWNER'S SEPARATE INSTALL AUTHORISATION). It only ever presses END FREE POWER - RESTORE NOW, and only for a run ECCO can PROVE it started (the press identity the changed Free Power start script writes right before each press; an unreadable start button never establishes ownership of a run). It ends an automatic run when the owner turns the permission off or it is suspended, a hold is set, a setting the run depends on is lost, the price stops being free or cannot be read, or the lease does not match the booking. It never arms, starts, books or stages anything, writes no register and touches no schedule helper; it writes only its own result text, a stop-pending helper pair and the STARTING and STARTED marks of the booking record, and raises persistent notifications. It is SOFT (it runs in Home Assistant) and is a different thing from the dongle's own protective stops (the lease timer, the dead-man switch, the import ceiling guard, the independent F4 stop and the owner's own End), which act on any run, need no proof of who started it and are not changed by this file. Install the changed ecco_free_power_schedule.yaml in the SAME deployment (without its press identity no press is positively identified and every automatic run is left alone, the safe direction). It reads ecco_auto_permission.yaml, ecco_auto_sessions.yaml, the plan hold and the price list; without them it stays inert. Install with the ONE full Home Assistant restart (new helpers).
  - source: home-assistant/packages/ecco_lease_guard_auto.yaml
    destination: /config/packages/ecco_lease_guard_auto.yaml
    method: ssh_file_copy
    restart_required: true
""")),
)


def pre_rmp26c_manifest(text: str) -> str:
    """deployment/ha-manifest.yaml with exactly rmp26c's edit undone (a reverter of chain entry rmp26c): its text as of rmp26b."""
    return _revert(text, MANIFEST_EDITS, MANIFEST_REL)


pre_rmp26c_manifest.edits = MANIFEST_EDITS


def add_rmp26c_manifest(text: str) -> str:
    """Applies rmp26c's edit to deployment/ha-manifest.yaml as of rmp26b (the round trip)."""
    return _apply(text, MANIFEST_EDITS, MANIFEST_REL)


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


# The chain-pinned files this entry edits, with their reverters (the chain entry's reverts).
PINNED_REVERTERS = {
    MANIFEST_REL: pre_rmp26c_manifest,
}

# The frozen files this entry edits, with their reverters (the chain entry's frozen_reverts).
FROZEN_REVERTERS = {
    FREE_REL: pre_rmp26c_free,
    SHTEST_REL: pre_rmp26c_shtest,
    EVALTEST_REL: pre_rmp26c_evaltest,
}
