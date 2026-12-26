"""rmp23 (the ramp-up integration wave of 23 Dec 2026: six reviewed lane branches merged on public main e5367727; chain entry after sup1). Read only, offline, nothing installed.
CHAIN-PINNED edit: deployment/ha-manifest.yaml, two exact (before, after) pairs generated from the real diff and round-trip checked:
  (a) one stanza and its comment block for the new read-only package home-assistant/packages/ecco_session_outcome_alerts.yaml (phone messages for a scheduled Free Power or Dump to Grid run that failed, was missed, ended
      early, ended, is stuck or still owes a restore; INFO and WARN only; restart_required false);
  (b) the schedule gate's comment now names the third figure of the Dump power cap (the headroom below the dongle's Max Grid Export), so the cap is never higher than before.
FROZEN (pub0 target) edits, exact pairs generated from the real diff and round-trip checked (each is the lane's own reviewed edit; this entry only declares it):
  home-assistant/packages/ecco_dump_to_grid_schedule.yaml     the firmware-inhibit retry list (R_START_CT_UNTRUSTED and R_START_SUPERVISION_NOT_STABLE), and the arm check on the TOU slot targets (a slot target at or
                                                              above the Stop SOC, a target that cannot be read or a run minute that belongs to no slot refuses the arm; only ever refuses)
  home-assistant/packages/ecco_free_power_schedule.yaml       the three brief firmware refusals retried inside the same 10 minute limit (R_START_CT_UNTRUSTED, R_START_SUPERVISION_NOT_STABLE, R_START_NO_HEADROOM)
  home-assistant/packages/ecco_fallback_profile_actions.yaml  Re-activate and Accept read a whole-number event number such as 1.0 inside one template (a refusal sends nothing and arms nothing)
  home-assistant/tests/test_ecco_dump_to_grid_schedule_package.py   the checks for the Dump retry text and the slot target arm check
  registry/tests/test_failback_shadow_evaluator.py            the Z11 proof declares a second class of read-only readers of the two schedule result helpers (a reader that also wakes on a change of one, as the entity_id
                                                              of a state trigger; a trigger cannot write): the session outcome alerts package is its one member; every other occurrence of a helper id is still refused,
                                                              the first reader class still refuses a trigger, and new positive and negative controls pin both
ADDED: the read-only package ecco_session_outcome_alerts.yaml and its suite, the PV skill gate documents, tests and tool, the Exporting card limits module and this module (listed in ADDED_FILES).
ZERO firmware, registry data, ecco_core or Modbus operation; no write of any kind; nothing installed. Not edited here: the Real House card and artwork, any alert level (the 11 kW import alert stays a WARNING), every safety gate
only stays the same or gets stricter.

Same technique as the earlier post-export scope modules: every verbatim edit is held HERE as an exact (before, after) pair; the reverter raises unless each of its edits is present exactly once.
This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

import hashlib

ID = 'rmp23'

ADDED_FILES = frozenset({
    'docs/intelligence/INTELLIGENCE_PV_SKILL_GATE.md',
    'frontend/ecco-exporting-card/src/model/limits.ts',
    'home-assistant/packages/ecco_session_outcome_alerts.yaml',
    'home-assistant/tests/test_ecco_session_outcome_alerts.py',
    'intelligence/tests/_pv_worlds.py',
    'intelligence/tests/_pv_worlds2.py',
    'intelligence/tests/test_intel_pv_bakeoff.py',
    'intelligence/tests/test_intel_pv_gate_planning.py',
    'intelligence/tests/test_intel_pv_recent_envelope.py',
    'intelligence/tests/test_intel_pv_skill_gate.py',
    'intelligence/tools/pv_bakeoff.py',
    'registry/tests/_rmp23_scope.py',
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
  - source: home-assistant/packages/ecco_alerts.yaml
    destination: /config/packages/ecco_alerts.yaml
    method: ssh_file_copy
    restart_required: true
"""),
     _blk(r"""
  - source: home-assistant/packages/ecco_alerts.yaml
    destination: /config/packages/ecco_alerts.yaml
    method: ssh_file_copy
    restart_required: true
  # Session outcome alerts - ramp23 (ha-fixes; NOT installed, NOT LIVE-PROVEN; READ-ONLY). Phone messages for a scheduled Free Power or Dump to Grid run that failed, was missed, ended early, ended, is stuck or still owes a restore: eight alert keys
  # (ALR_FREE_POWER_RUN, _END, _RESTORE_OWED and _OVERDUE and the four Dump to Grid twins), INFO or WARN only (no ALARM, no CRITICAL, no latch). The ONLY service it calls is script.ecco_alert_raise; it defines no helper and presses, arms, writes and stages nothing. Needs
  # ecco_alert_helpers.yaml, ecco_alert_scripts.yaml (its reset list names the eight keys) and the two schedule packages (the last-result texts it watches: FAILED, MISSED, BLOCKED, UNCONFIRMED, STARTED, ARMED and STARTING must stay as they are). Install = copy the file and
  # reload Template entities and Automations; it needs no restart of its own (the bundled install restarts Home Assistant once for the other packages).
  - source: home-assistant/packages/ecco_session_outcome_alerts.yaml
    destination: /config/packages/ecco_session_outcome_alerts.yaml
    method: ssh_file_copy
    restart_required: false
""")),
    (_blk(r"""
  # treat that as a cancel, also in the middle of a retry. It never presses, stages, writes a register or turns anything on. The firmware's own refusal stays final. Needs ecco_free_power_schedule.yaml, ecco_dump_to_grid_schedule.yaml, ecco_dump_limits.yaml and the
"""),
     _blk(r"""
  # treat that as a cancel, also in the middle of a retry. It never presses, stages, writes a register or turns anything on. The firmware's own refusal stays final. Ramp23 (23 Dec 2026): the Dump cap is now the LOWEST of the proven level, the headroom below the power ceiling and the same
  # headroom below the dongle's Max Grid Export (2900 W at an export limit of 3000 W; a 3000 W Dump needs an export limit of at least 3100 W that the site may really export; at 0 or unreadable the gate blocks every Dump arm), so the cap is never higher than before. Needs ecco_free_power_schedule.yaml, ecco_dump_to_grid_schedule.yaml, ecco_dump_limits.yaml and the
""")),
    )


def pre_rmp23_manifest(text: str) -> str:
    """deployment/ha-manifest.yaml with exactly rmp23's edits undone (a reverter of chain entry rmp23): its text as of the entry before."""
    return _revert(text, MANIFEST_EDITS, MANIFEST_REL)


pre_rmp23_manifest.edits = MANIFEST_EDITS


def add_rmp23_manifest(text: str) -> str:
    """Applies rmp23's edits to deployment/ha-manifest.yaml as of the entry before (the round trip)."""
    return _apply(text, MANIFEST_EDITS, MANIFEST_REL)


# ---- (frozen edit) home-assistant/packages/ecco_dump_to_grid_schedule.yaml ----
DUMP_REL = 'home-assistant/packages/ecco_dump_to_grid_schedule.yaml'
DUMP_EDITS = (
    (_blk(r"""
#   - a readiness check 5 min before, a missed-trigger watchdog 3 min after, restart recovery, and a
#     persistent notification for every failure or miss; the write enable always ends off.
#
# R9 (2026-11, owner requirement of 12 Nov): a missed scheduled run is never started after a Home Assistant restart. A start
"""),
     _blk(r"""
#   - a readiness check 5 min before, a missed-trigger watchdog 3 min after, restart recovery, and a
#     persistent notification for every failure or miss; the write enable always ends off.
#
# TIMED SESSIONS (23 Dec 2026, lane timed-sessions; offline, not installed). Two changes, both restrictive or neutral:
#   - FIRMWARE INHIBIT REFUSALS. The firmware's own start check can refuse a press with the exact text "REJECTED - START refused by a firmware
#     inhibit (<reason>); nothing written" (no side effect: the write enable is turned off and nothing is written). Two of its reasons are brief by
#     nature and are now retried inside the same 10 minute limit, like the other transient refusals: R_START_CT_UNTRUSTED (the grid reading is not
#     fresh) and R_START_SUPERVISION_NOT_STABLE (the Home Assistant link has not been steady for long enough). The reason is read from between the
#     brackets and matched whole, with the closing bracket and the semicolon: any other reason is FINAL, as before (the recovery latch, another
#     lease, a hold or power-cut override, skip tonight, a profile that is not valid or does not match, and R_START_NO_HEADROOM, which belongs to
#     Free Power only), and so is a reason that is unknown, a longer name that merely starts the same way, or text that cannot be read. A refusal is
#     answered (the switch was seen going off) and no start transaction began, so a retry never presses while a start may have begun; the firmware
#     re-checks everything, the latch included, on every retry. The deadline, the 30 s rule at the end of the window, the attempt cap and the
#     cancel checks are unchanged.
#   - SLOT TARGET AT ARMING. Arming is refused when a TOU slot that the run window touches has a target SOC at or above the Stop SOC, or a target
#     that cannot be read. A slot's target SOC may act as the lowest level the inverter lets the battery reach in that period (the working reading
#     of ecco_reserve_floor_status.yaml; a register is not behaviour and this package does not prove it), so such a window might never reach the Stop
#     SOC and the export could stall or never start; this package refuses it at arming rather than let the owner find out at the start. The window is walked on the real instants exactly as the charge-source check does (so a window over
#     midnight or a clock change is read correctly), the target is compared with the Stop SOC as set (not the effective one, which the plan can raise: the lower
#     figure refuses more, never less), and an unreadable slot TABLE (a time that cannot be read) still defers to the firmware's own refusal. A run minute that belongs to no slot (six equal slot
#     times, so every slot has zero length) is refused too: there is no target to read for it.
#     A slot edited after arming is not looked at again here.
#
# R9 (2026-11, owner requirement of 12 Nov): a missed scheduled run is never started after a Home Assistant restart. A start
""")),
    (_blk(r"""
                                            or s.startswith('REJECTED - no fresh inverter configuration readback yet')
                                            or s.startswith('REJECTED - grid CT telemetry is not fresh/plausible')
                                            or s.startswith('REJECTED - arm Dump to Grid Write Enable first')) }}
                              sequence:
                                - action: input_text.set_value
"""),
     _blk(r"""
                                            or s.startswith('REJECTED - no fresh inverter configuration readback yet')
                                            or s.startswith('REJECTED - grid CT telemetry is not fresh/plausible')
                                            or s.startswith('REJECTED - arm Dump to Grid Write Enable first')
                                            or s.startswith('REJECTED - START refused by a firmware inhibit (R_START_CT_UNTRUSTED);')
                                            or s.startswith('REJECTED - START refused by a firmware inhibit (R_START_SUPERVISION_NOT_STABLE);')) }}
                              sequence:
                                - action: input_text.set_value
""")),
    (_blk(r"""
                    REJECTED - window overlaps a TOU slot with a charge source set
                    (e.g. the overnight grid-charge slot); Dump V1 will not start there
        default:
          - action: input_text.set_value
"""),
     _blk(r"""
                    REJECTED - window overlaps a TOU slot with a charge source set
                    (e.g. the overnight grid-charge slot); Dump V1 will not start there
          # 23 Dec 2026 (lane timed-sessions): a slot that the run window touches has a target SOC at or above the Stop SOC, or a target that cannot be read.
          # The same walk on real instants as the charge-source check above (so a window over midnight or a clock change is read correctly), but it asks about
          # the slot's TARGET: a slot's target may be the lowest level the inverter lets the battery reach in that period, so the export could stall or never
          # start. Compared with the Stop SOC as set. A slot table whose TIMES cannot be read defers to the firmware (it refuses an unreadable table itself);
          # a readable table with an unreadable or out-of-range target for a slot the window touches refuses (fail closed). A run minute that belongs to NO slot (the only such table is one whose six
          # times are all equal, so every slot has zero length) also refuses: nothing could be read for that minute, and a target nobody can read fails closed (the charge-source check above has
          # the same gap, but the firmware checks that one itself and has no slot-target check). Last in the list, so every older
          # refusal keeps its own text first; it only ever refuses.
          - conditions:
              - condition: template
                value_template: >-
                  {% set ns = namespace(ok=true, starts=[], socs=[], hit=0, bad=false, cover=0) %}
                  {% for i in range(1, 7) %}
                    {% set t = states('sensor.ecco_clock_dongle_ecco_timezone' ~ i ~ '_time') %}
                    {% set g = states('sensor.ecco_clock_dongle_ecco_timezone' ~ i ~ '_soc') | float(-1) %}
                    {% if t is match('^\\d{1,2}:\\d{2}$') %}
                      {% set ns.starts = ns.starts + [ (t.split(':')[0] | int) * 60 + (t.split(':')[1] | int) ] %}
                      {% set ns.socs = ns.socs + [g] %}
                    {% else %}
                      {% set ns.ok = false %}
                    {% endif %}
                  {% endfor %}
                  {% if ns.ok and (start_ts | float(0)) > 0 %}
                    {% set dur = states('input_number.ecco_dump_to_grid_schedule_duration') | int(0) %}
                    {% for k in range(0, dur + 1) %}
                      {% set sk = ((start_ts | float(0)) + k * 60) | timestamp_local %}
                      {% set hh = sk[11:13] | int(-1) %}
                      {% set mi = sk[14:16] | int(-1) %}
                      {% if hh < 0 or hh > 23 or mi < 0 or mi > 59 %}
                        {% set ns.bad = true %}
                      {% endif %}
                      {% set m = hh * 60 + mi %}
                      {% set ns.cover = 0 %}
                      {% for i in range(0, 6) %}
                        {% set s = ns.starts[i] %}
                        {% set e = ns.starts[(i + 1) % 6] %}
                        {% set inside = (e > s and m >= s and m < e) or (e < s and (m >= s or m < e)) %}
                        {% if inside %}
                          {% set ns.cover = ns.cover + 1 %}
                        {% endif %}
                        {% if ns.hit == 0 and inside and (not (ns.socs[i] >= 0 and ns.socs[i] <= 100) or ns.socs[i] >= (scheduled_stop_soc | float(0))) %}
                          {% set ns.hit = i + 1 %}
                        {% endif %}
                      {% endfor %}
                      {% if ns.cover == 0 %}
                        {% set ns.bad = true %}
                      {% endif %}
                    {% endfor %}
                  {% endif %}
                  {{ ns.hit > 0 or ns.bad }}
            sequence:
              - action: input_boolean.turn_off
                target:
                  entity_id: input_boolean.ecco_dump_to_grid_schedule_armed
              - action: input_text.set_value
                target:
                  entity_id: input_text.ecco_dump_to_grid_schedule_last_result
                data:
                  value: >-
                    REJECTED - a TOU slot inside the run window has a target SOC at or above the Stop SOC
                    ({{ scheduled_stop_soc }}%), or one that cannot be read, or the slot times leave a gap; the battery might not discharge
                    to the Stop SOC. Lower that slot's target or choose another window
        default:
          - action: input_text.set_value
""")),
    )


def pre_rmp23_dump(text: str) -> str:
    """home-assistant/packages/ecco_dump_to_grid_schedule.yaml with exactly rmp23's edits undone (a frozen reverter of chain entry rmp23): its text as of the entry before."""
    return _revert(text, DUMP_EDITS, DUMP_REL)


pre_rmp23_dump.edits = DUMP_EDITS


def add_rmp23_dump(text: str) -> str:
    """Applies rmp23's edits to home-assistant/packages/ecco_dump_to_grid_schedule.yaml as of the entry before (the round trip)."""
    return _apply(text, DUMP_EDITS, DUMP_REL)


# ---- (frozen edit) home-assistant/packages/ecco_free_power_schedule.yaml ----
FREE_REL = 'home-assistant/packages/ecco_free_power_schedule.yaml'
FREE_EDITS = (
    (_blk(r"""
#   - nothing is retried once a start transaction has begun (the firmware then owns restore), and
#     an outcome that cannot be confirmed is reported, never retried;
#   - nothing is staged or pressed while another Free Power / manual write is in progress, while
#     the dongle is offline, above the effective grid charge limit, or once the schedule has been
"""),
     _blk(r"""
#   - nothing is retried once a start transaction has begun (the firmware then owns restore), and
#     an outcome that cannot be confirmed is reported, never retried;
#   - FIRMWARE INHIBIT REFUSALS (23 Dec 2026): the firmware's own start check can also refuse a press with the exact text
#     "REJECTED - START refused by a firmware inhibit (<reason>); nothing written" (no side effect: the write enable is turned off,
#     nothing is written). Three of its reasons are brief by nature and are retried inside the same 10 minute limit: R_START_CT_UNTRUSTED
#     (the grid import reading is not fresh), R_START_SUPERVISION_NOT_STABLE (the Home Assistant link has not been steady for long
#     enough) and R_START_NO_HEADROOM (no import headroom for a start at this moment). The reason is read from between the brackets and
#     matched whole, including the closing bracket and semicolon: any other reason, a longer name that merely starts the same way, or
#     text that cannot be read is FINAL, exactly as before. The final ones include R_START_RECOVERY_REQUIRED (the recovery latch),
#     R_START_OTHER_LATCH (another lease owns the inverter), R_START_OVERRIDE_ACTIVE (a hold or power-cut override), R_START_SKIP_TONIGHT,
#     R_START_PROFILE_NOT_VALID and R_START_PROFILE_MISMATCH. The refusal is answered, so the switch was seen going off and no start
#     transaction began; the retry therefore never presses while a start may have begun. Every retry re-arms and the firmware re-checks
#     everything, including the latch, so a retry can never start what the firmware would refuse. The deadline (10 minutes, never in the
#     last 30 s of the window), the attempt cap and the cancel checks are unchanged;
#   - nothing is staged or pressed while another Free Power / manual write is in progress, while
#     the dongle is offline, above the effective grid charge limit, or once the schedule has been
""")),
    (_blk(r"""
                                            or s.startswith('REJECTED - valid NTP time required')
                                            or s.startswith('REJECTED - plausible live battery voltage required')
                                            or s.startswith('REJECTED - arm Free Power Write Enable first')) }}
                              sequence:
                                - action: input_text.set_value
"""),
     _blk(r"""
                                            or s.startswith('REJECTED - valid NTP time required')
                                            or s.startswith('REJECTED - plausible live battery voltage required')
                                            or s.startswith('REJECTED - arm Free Power Write Enable first')
                                            or s.startswith('REJECTED - START refused by a firmware inhibit (R_START_NO_HEADROOM);')
                                            or s.startswith('REJECTED - START refused by a firmware inhibit (R_START_CT_UNTRUSTED);')
                                            or s.startswith('REJECTED - START refused by a firmware inhibit (R_START_SUPERVISION_NOT_STABLE);')) }}
                              sequence:
                                - action: input_text.set_value
""")),
    )


def pre_rmp23_free(text: str) -> str:
    """home-assistant/packages/ecco_free_power_schedule.yaml with exactly rmp23's edits undone (a frozen reverter of chain entry rmp23): its text as of the entry before."""
    return _revert(text, FREE_EDITS, FREE_REL)


pre_rmp23_free.edits = FREE_EDITS


def add_rmp23_free(text: str) -> str:
    """Applies rmp23's edits to home-assistant/packages/ecco_free_power_schedule.yaml as of the entry before (the round trip)."""
    return _apply(text, FREE_EDITS, FREE_REL)


# ---- (frozen edit) home-assistant/packages/ecco_fallback_profile_actions.yaml ----
ACTIONS_REL = 'home-assistant/packages/ecco_fallback_profile_actions.yaml'
ACTIONS_EDITS = (
    (_blk(r"""
# writes an inverter register from here, none re-ticks a source and none raises anything: the dongle's recovery manager restores toward the SAVED
# profile through its own safe-release gate, exactly as saved (never a generated interpretation, never a default).
#
# script.ecco_fallback_reset_high_water is a helper-only script: it fires a
"""),
     _blk(r"""
# writes an inverter register from here, none re-ticks a source and none raises anything: the dongle's recovery manager restores toward the SAVED
# profile through its own safe-release gate, exactly as saved (never a generated interpretation, never a default).
#
# THE EVENT NUMBER (ramp23, ha-fixes). The dongle's event number reaches Home Assistant as a number and can read 1.0 instead of 1 (it did on the live system, so Re-activate
# and Accept stopped silently on a digits-only text test). Re-activate and Accept now read it as TEXT and accept ONLY a whole number: digits, optionally followed by .0 (or .00 ...),
# no sign, no exponent, no leading zero, at most ten digits and at most 4294967295 (the dongle's 32-bit counter). The number is taken from the digits before the point and is sent as plain digits, so 1.0 is
# sent as 1, in the target and in the confirmation phrase, and a number can never be rounded or changed on the way. Everything else (1.5, nan, inf, -1, unknown, unavailable, empty,
# text) is refused HERE: nothing is sent, nothing is armed, and a notification says so in plain words. The readiness and latch checks in front of it are unchanged.
#
# script.ecco_fallback_reset_high_water is a helper-only script: it fires a
""")),
    (_blk(r"""
    sequence:
      - variables:
          seq: "{{ states('sensor.ecco_clock_dongle_ecco_recovery_event_seq') | string }}"
          ready: "{{ is_state('binary_sensor.ecco_clock_dongle_ecco_recovery_ready', 'on') and ((seq | string) | regex_match('^[0-9]+$')) }}"
      - condition: template
        value_template: "{{ ready }}"
      - action: esphome.ecco_clock_dongle_recovery_execute
        data:
"""),
     _blk(r"""
    sequence:
      - variables:
          # the raw state text is tested and converted INSIDE this one template (a variable would first be turned into a number by Home Assistant)
          seq: >-
            {%- set t = states('sensor.ecco_clock_dongle_ecco_recovery_event_seq') | string -%}
            {%- set n = (t.split('.')[0] | int(-1)) if (t | regex_match('^(0|[1-9][0-9]{0,9})([.]0+)?$')) else -1 -%}
            {{ (n | string) if (n >= 0 and n <= 4294967295) else '' }}
          ready: "{{ is_state('binary_sensor.ecco_clock_dongle_ecco_recovery_ready', 'on') }}"
      - condition: template
        value_template: "{{ ready }}"
      - if:
          - condition: template
            value_template: "{{ not ((seq | string) | regex_match('^[0-9]+$')) }}"
        then:
          - action: persistent_notification.create
            data:
              notification_id: ecco_recovery_event_number
              title: "ECCO: Re-activate was not sent"
              message: "The dongle's event number reads '{{ states('sensor.ecco_clock_dongle_ecco_recovery_event_seq')[:30] }}', which is not a whole number, so ECCO sent nothing and changed nothing. Wait a minute and try again from the Recovery panel. If this keeps happening, ask your helper."
          - stop: "the event number is not a whole number"
      - action: persistent_notification.dismiss
        data:
          notification_id: ecco_recovery_event_number
      - action: esphome.ecco_clock_dongle_recovery_execute
        data:
""")),
    (_blk(r"""
    sequence:
      - variables:
          seq: "{{ states('sensor.ecco_clock_dongle_ecco_recovery_event_seq') | string }}"
          ready: "{{ (not is_state('binary_sensor.ecco_clock_dongle_ecco_recovery_required', 'off')) and ((seq | string) | regex_match('^[0-9]+$')) }}"
      - condition: template
        value_template: "{{ ready }}"
      - action: switch.turn_on
        target:
"""),
     _blk(r"""
    sequence:
      - variables:
          # the raw state text is tested and converted INSIDE this one template (a variable would first be turned into a number by Home Assistant)
          seq: >-
            {%- set t = states('sensor.ecco_clock_dongle_ecco_recovery_event_seq') | string -%}
            {%- set n = (t.split('.')[0] | int(-1)) if (t | regex_match('^(0|[1-9][0-9]{0,9})([.]0+)?$')) else -1 -%}
            {{ (n | string) if (n >= 0 and n <= 4294967295) else '' }}
          ready: "{{ not is_state('binary_sensor.ecco_clock_dongle_ecco_recovery_required', 'off') }}"
      - condition: template
        value_template: "{{ ready }}"
      - if:
          - condition: template
            value_template: "{{ not ((seq | string) | regex_match('^[0-9]+$')) }}"
        then:
          - action: persistent_notification.create
            data:
              notification_id: ecco_recovery_event_number
              title: "ECCO: Accept was not sent"
              message: "The dongle's event number reads '{{ states('sensor.ecco_clock_dongle_ecco_recovery_event_seq')[:30] }}', which is not a whole number, so ECCO sent nothing, armed nothing and changed nothing. Wait a minute and try again from the Recovery panel. If this keeps happening, ask your helper."
          - stop: "the event number is not a whole number"
      - action: persistent_notification.dismiss
        data:
          notification_id: ecco_recovery_event_number
      - action: switch.turn_on
        target:
""")),
    )


def pre_rmp23_actions(text: str) -> str:
    """home-assistant/packages/ecco_fallback_profile_actions.yaml with exactly rmp23's edits undone (a frozen reverter of chain entry rmp23): its text as of the entry before."""
    return _revert(text, ACTIONS_EDITS, ACTIONS_REL)


pre_rmp23_actions.edits = ACTIONS_EDITS


def add_rmp23_actions(text: str) -> str:
    """Applies rmp23's edits to home-assistant/packages/ecco_fallback_profile_actions.yaml as of the entry before (the round trip)."""
    return _apply(text, ACTIONS_EDITS, ACTIONS_REL)


# ---- (frozen edit) home-assistant/tests/test_ecco_dump_to_grid_schedule_package.py ----
PKGTEST_REL = 'home-assistant/tests/test_ecco_dump_to_grid_schedule_package.py'
PKGTEST_EDITS = (
    (_blk(r"""
dump_overlap = next(b for b in dump_choose if "overlaps the armed Scheduled Free Power window" in str(b["sequence"]))
dump_slot = next(b for b in dump_choose if "charge source set" in str(b["sequence"]))
_, fp_choose = arm_branches(fp, "ecco_free_power_schedule_arm_validation")
fp_overlap = next(b for b in fp_choose if "overlaps the armed Scheduled Dump to Grid window" in str(b["sequence"]))
"""),
     _blk(r"""
dump_overlap = next(b for b in dump_choose if "overlaps the armed Scheduled Free Power window" in str(b["sequence"]))
dump_slot = next(b for b in dump_choose if "charge source set" in str(b["sequence"]))
dump_target = next(b for b in dump_choose if "has a target SOC at or above the Stop SOC" in str(b["sequence"]))   # 23 Dec 2026: the slot-target refusal
_, fp_choose = arm_branches(fp, "ecco_free_power_schedule_arm_validation")
fp_overlap = next(b for b in fp_choose if "overlaps the armed Scheduled Dump to Grid window" in str(b["sequence"]))
""")),
    (_blk(r"""

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED:")
"""),
     _blk(r"""

print("")
print("[5] Slot target against the Stop SOC at arming (23 Dec 2026)")
# the six slots of this suite: 00:00 (Grid charge, target 100), then 05:30, 08:00, 16:00, 19:00, 23:30 with no charge source and target 5 (the slot defaults)
TARGETS = [100, 5, 5, 5, 5, 5]
for i, tg in enumerate(TARGETS, start=1):
    slots[f"sensor.ecco_clock_dongle_ecco_timezone{i}_soc"] = str(tg)
NO_CHARGE = {"sensor.ecco_clock_dongle_ecco_timezone1_charge": "None"}      # slot 1 as a plain discharge slot, so that the walk is about targets only


def target(i, value):
    return {f"sensor.ecco_clock_dongle_ecco_timezone{i}_soc": str(value)}


def target_hit(start, duration, stop=25, extra=None):
    state = {**slots, **NO_CHARGE, "input_number.ecco_dump_to_grid_schedule_duration": str(duration), **(extra or {})}
    return branch_fires(dump_target, state, {"start_ts": ts(start), "scheduled_stop_soc": stop})


check("the slot-target refusal is a branch of the arm validation's choose, after the charge-source refusal (every older refusal keeps its own text first)",
      dump_choose.index(dump_target) == dump_choose.index(dump_slot) + 1 == len(dump_choose) - 1)
check("target below the Stop SOC (24 against 25) in the slot the window sits in: allowed", not target_hit("2026-09-27 10:00:00", 60, 25, target(3, 24)))
check("target EQUAL to the Stop SOC (25 against 25): refused", target_hit("2026-09-27 10:00:00", 60, 25, target(3, 25)))
check("target above the Stop SOC (26 against 25): refused", target_hit("2026-09-27 10:00:00", 60, 25, target(3, 26)))
check("the default targets (5) against a Stop SOC of 25: allowed", not target_hit("2026-09-27 10:00:00", 60, 25))
check("a high target in a slot the window does not touch (slot 2, 05:30-08:00; the window is 10:00-11:00) does not matter", not target_hit("2026-09-27 10:00:00", 60, 25, target(2, 90)))
check("a high target in the slot the window touches (slot 3, 08:00-16:00) at the window's first minute, last minute and a middle minute: refused",
      all(target_hit(s_, d_, 25, target(3, 60)) for s_, d_ in (("2026-09-27 08:00:00", 30), ("2026-09-27 15:00:00", 60), ("2026-09-27 12:00:00", 30))))
check("a window that ENDS exactly where the next slot begins touches that slot (the end minute counts, as for the charge-source check)",
      target_hit("2026-09-27 15:00:00", 60, 25, target(4, 40)) and not target_hit("2026-09-27 15:00:00", 59, 25, target(4, 40)))
check("a window that spans two slots is refused when EITHER target is at or above the Stop SOC",
      target_hit("2026-09-27 15:30:00", 60, 25, target(3, 30)) and target_hit("2026-09-27 15:30:00", 60, 25, target(4, 30)) and not target_hit("2026-09-27 15:30:00", 60, 25))
check("the Stop SOC is read from the helper's value: the same slot target is refused at Stop SOC 25 and allowed at Stop SOC 40",
      target_hit("2026-09-27 10:00:00", 60, 25, target(3, 30)) and not target_hit("2026-09-27 10:00:00", 60, 40, target(3, 30)))
check("the top of the range: target 89 against Stop SOC 90 allowed, 90 against 90 refused",
      not target_hit("2026-09-27 10:00:00", 60, 90, target(3, 89)) and target_hit("2026-09-27 10:00:00", 60, 90, target(3, 90)))
# over midnight: 23:40 for 30 minutes sits in slot 6 (23:30-24:00) and then in slot 1 (00:00-05:30)
check("a window over midnight (23:40 + 30 min) is refused for a high target in the slot after midnight (slot 1) and for one in the slot before it (slot 6), and allowed when both are low",
      target_hit("2026-09-27 23:40:00", 30, 25, target(1, 30)) and target_hit("2026-09-27 23:40:00", 30, 25, target(6, 30))
      and not target_hit("2026-09-27 23:40:00", 30, 25, target(1, 5)))
check("...the same window ending before midnight (23:40 + 15 min) never reads slot 1: a high slot 1 target does not matter",
      not target_hit("2026-09-27 23:40:00", 15, 25, target(1, 100)))
check("the first slot's default of 100 stops a window that touches it (the charge slot): refused as well by the target branch (the charge branch speaks first)",
      target_hit("2026-09-27 02:00:00", 30, 25, {"sensor.ecco_clock_dongle_ecco_timezone1_charge": "Grid"}) and branch_fires(dump_slot, {**slots, "input_number.ecco_dump_to_grid_schedule_duration": "30"}, {"start_ts": ts("2026-09-27 02:00:00")}))
for bad in ("unavailable", "unknown", "", "banana", "-3", "101", "nan"):
    check(f"an unreadable or out-of-range target ({bad!r}) in a slot the window touches: refused (fail closed)", target_hit("2026-09-27 10:00:00", 60, 25, target(3, bad)))
    check(f"...the same value in a slot the window does not touch: allowed", not target_hit("2026-09-27 10:00:00", 60, 25, target(2, bad)))
check("a slot table whose TIMES cannot be read defers to the firmware's own refusal (not refused here, even with a high target)",
      not target_hit("2026-09-27 10:00:00", 60, 25, {**target(3, 90), "sensor.ecco_clock_dongle_ecco_timezone5_time": "unavailable"}))
check("a window with no readable start (start_ts 0) is not read by this branch (the start-time refusals own that case)",
      not branch_fires(dump_target, {**slots, **NO_CHARGE, "input_number.ecco_dump_to_grid_schedule_duration": "60"}, {"start_ts": 0, "scheduled_stop_soc": 25}))
# TS-3 (round 2): a run minute that belongs to no slot. With all six slot times equal every slot has zero length, so no minute is inside any slot: refused (fail closed).
def at_times(times):
    return {f"sensor.ecco_clock_dongle_ecco_timezone{i}_time": t_ for i, t_ in enumerate(times, start=1)}


for tm in ("00:00", "06:00", "23:59"):
    check(f"six equal slot times ({tm}): no slot holds the window; refused, whatever the targets (all 5 here) and whichever minute the window starts in",
          all(target_hit(s_, 30, 25, at_times((tm,) * 6)) for s_ in ("2026-09-27 02:00:00", "2026-09-27 10:00:00", "2026-09-27 23:50:00")))
check("...even a window of a single minute (duration 0) is refused with six equal times", target_hit("2026-09-27 10:00:00", 0, 25, at_times(("06:00",) * 6)))
check("two slots with the same time (one has zero length) while the others cover the day: allowed (low targets)",
      not target_hit("2026-09-27 10:00:00", 60, 25, at_times(("00:00", "05:30", "05:30", "16:00", "19:00", "23:30"))))
check("five equal times and one different (the wrap-around slots still cover every minute): allowed with low targets, refused with a high target in the slot the window sits in",
      not target_hit("2026-09-27 10:00:00", 60, 25, at_times(("06:00",) * 5 + ("07:00",)))
      and target_hit("2026-09-27 10:00:00", 60, 25, {**at_times(("06:00",) * 5 + ("07:00",)), **target(6, 30)}))
check("six equal times with one unreadable still defers to the firmware (this branch needs six readable times)",
      not target_hit("2026-09-27 10:00:00", 60, 25, at_times(("00:00", "unavailable") + ("00:00",) * 4)))
text_target = next(a["data"]["value"] for a in dump_target["sequence"] if a["action"] == "input_text.set_value")
shown = " ".join(render(text_target, {}, {"scheduled_stop_soc": 40}).split())
shown_90 = " ".join(render(text_target, {}, {"scheduled_stop_soc": 90}).split())
check("the longest refusal text (Stop SOC 90, the top of its 10 to 90 range) also fits the 255 character helper whole", len(shown_90) <= 255 and "(90%)" in shown_90, f"{len(shown_90)}")
check("the refusal text names the Stop SOC and what to do, and fits the 255 character helper whole", "(40%)" in shown and "Lower that slot's target or choose another window" in shown and "the slot times leave a gap" in shown and len(shown) <= 255
      and shown.startswith("REJECTED - "), f"{len(shown)}: {shown}")
check("the refusal turns the armed helper off and writes only the schedule's last-result text (the same two writes as every other refusal)",
      [a["action"] for a in dump_target["sequence"]] == ["input_boolean.turn_off", "input_text.set_value"]
      and dump_target["sequence"][0]["target"]["entity_id"] == "input_boolean.ecco_dump_to_grid_schedule_armed")

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED:")
""")),
    )


def pre_rmp23_pkgtest(text: str) -> str:
    """home-assistant/tests/test_ecco_dump_to_grid_schedule_package.py with exactly rmp23's edits undone (a frozen reverter of chain entry rmp23): its text as of the entry before."""
    return _revert(text, PKGTEST_EDITS, PKGTEST_REL)


pre_rmp23_pkgtest.edits = PKGTEST_EDITS


def add_rmp23_pkgtest(text: str) -> str:
    """Applies rmp23's edits to home-assistant/tests/test_ecco_dump_to_grid_schedule_package.py as of the entry before (the round trip)."""
    return _apply(text, PKGTEST_EDITS, PKGTEST_REL)


# ---- (frozen edit) registry/tests/test_failback_shadow_evaluator.py ----
EVALTEST_REL = 'registry/tests/test_failback_shadow_evaluator.py'
EVALTEST_EDITS = (
    (_blk(r"""
# undeclared writer / reader). bpd1: the start bypass detector. Declare a reader here only with reader_problems() clean and its own suite.
SCHEDULE_RESULT_READERS = ("home-assistant/packages/ecco_start_bypass_detector.yaml",)
# a minimal reader that only READS the helpers (the positive control and the base of the reader negative controls)
READER_CLEAN = ("template:\n  - sensor:\n      - name: probe\n        state: \"{{ states('" + SCHEDULE_RESULT_HELPERS[0] + "') }}\"\n"
                "      - name: probe_two\n        state: \"{% set o = states." + SCHEDULE_RESULT_HELPERS[1] + " %}{{ o.state }}\"\n")
# the five firmware shadow entities (ids, names, HA entity ids) and the FB-C3 HA shadow decoder (sensor.ecco_shadow_check,
# binary_sensor.ecco_shadow_episode_open) and anything named like them
"""),
     _blk(r"""
# undeclared writer / reader). bpd1: the start bypass detector. Declare a reader here only with reader_problems() clean and its own suite.
SCHEDULE_RESULT_READERS = ("home-assistant/packages/ecco_start_bypass_detector.yaml",)
# DECLARED STATE-TRIGGER READERS (ramp23, 23 Dec 2026; the ha-fixes lane): a read-only package that reads a helper's state inside Jinja templates (exactly as above) AND wakes on a change of it, as the entity_id of a
# `- trigger: state` item. A trigger cannot write a helper, so a reader of this class cannot route a shadow string into one; every other occurrence of a helper id in it (a service target, an entity_id of an action, a
# constructed name) is still refused, and the first class above still refuses a trigger. The session outcome alerts package (phone messages for a scheduled run) is the one member; a file joins only with reader_problems() clean and its own suite.
SCHEDULE_RESULT_TRIGGER_READERS = ("home-assistant/packages/ecco_session_outcome_alerts.yaml",)
# a minimal reader that only READS the helpers (the positive control and the base of the reader negative controls)
READER_CLEAN = ("template:\n  - sensor:\n      - name: probe\n        state: \"{{ states('" + SCHEDULE_RESULT_HELPERS[0] + "') }}\"\n"
                "      - name: probe_two\n        state: \"{% set o = states." + SCHEDULE_RESULT_HELPERS[1] + " %}{{ o.state }}\"\n")
# the same plus a state trigger on a helper (the positive control and the base of the state-trigger reader negative controls)
READER_TRIGGER_CLEAN = (READER_CLEAN + "automation:\n  - triggers:\n      - trigger: state\n        entity_id: " + SCHEDULE_RESULT_HELPERS[0] + "\n")
# the five firmware shadow entities (ids, names, HA entity ids) and the FB-C3 HA shadow decoder (sensor.ecco_shadow_check,
# binary_sensor.ecco_shadow_episode_open) and anything named like them
""")),
    (_blk(r"""


def reader_problems(rel: str, text: str) -> list[str]:
    # A declared READ-ONLY reader of the schedule result helpers (bpd1). Every occurrence of a helper id must be a Jinja state read:
    # states('<id>') or states.<id>, never an entity_id, target, trigger or a constructed name, so the file cannot write a helper;
"""),
     _blk(r"""


def reader_problems(rel: str, text: str, state_trigger_ok: bool = False) -> list[str]:
    # A declared READ-ONLY reader of the schedule result helpers (bpd1). Every occurrence of a helper id must be a Jinja state read:
    # states('<id>') or states.<id>, never an entity_id, target, trigger or a constructed name, so the file cannot write a helper;
""")),
    (_blk(r"""
        for m in re.finditer(re.escape(hid) + r"(?![A-Za-z0-9_])", text):
            n += 1
            if not re.search(r"states(?:\(\s*['\"]|\.)$", text[max(0, m.start() - 12):m.start()]):
                bad.append(f"{rel}: a schedule result helper is named outside a states('...') / states.<id> read: "
                           f"{text[max(0, m.start() - 30):m.end() + 12]!r}")
"""),
     _blk(r"""
        for m in re.finditer(re.escape(hid) + r"(?![A-Za-z0-9_])", text):
            n += 1
            if not re.search(r"states(?:\(\s*['\"]|\.)$", text[max(0, m.start() - 12):m.start()]) and not (
                    state_trigger_ok and re.search(r"- trigger: state\n[ ]+entity_id: $", text[max(0, m.start() - 80):m.start()])):
                bad.append(f"{rel}: a schedule result helper is named outside a states('...') / states.<id> read: "
                           f"{text[max(0, m.start() - 30):m.end() + 12]!r}")
""")),
    (_blk(r"""
            if hit:
                bad.append(f"(vii) {rel} (a writer of the schedule result helpers) names a shadow entity / decoder {hit}")
        elif rel in SCHEDULE_RESULT_READERS:
            bad.extend("(vii) " + p for p in reader_problems(rel, text))
        elif not rel.startswith("home-assistant/dashboards/"):
            bad.append(f"(vii) {rel} names a schedule result helper: an undeclared writer / reader")
"""),
     _blk(r"""
            if hit:
                bad.append(f"(vii) {rel} (a writer of the schedule result helpers) names a shadow entity / decoder {hit}")
        elif rel in SCHEDULE_RESULT_READERS or rel in SCHEDULE_RESULT_TRIGGER_READERS:
            bad.extend("(vii) " + p for p in reader_problems(rel, text, state_trigger_ok=rel in SCHEDULE_RESULT_TRIGGER_READERS))
        elif not rel.startswith("home-assistant/dashboards/"):
            bad.append(f"(vii) {rel} names a schedule result helper: an undeclared writer / reader")
""")),
    (_blk(r"""
        if wr in ha and not any(hid in ha[wr] for hid in SCHEDULE_RESULT_HELPERS):
            bad.append(f"(vii) {wr} is declared a writer of the schedule result helpers but names none: remove the stale declaration")
    for rdr in SCHEDULE_RESULT_READERS:
        if rdr in ha and not any(hid in ha[rdr] for hid in SCHEDULE_RESULT_HELPERS):
            bad.append(f"(vii) {rdr} is declared a reader of the schedule result helpers but names none: remove the stale declaration")
"""),
     _blk(r"""
        if wr in ha and not any(hid in ha[wr] for hid in SCHEDULE_RESULT_HELPERS):
            bad.append(f"(vii) {wr} is declared a writer of the schedule result helpers but names none: remove the stale declaration")
    for rdr in SCHEDULE_RESULT_READERS + SCHEDULE_RESULT_TRIGGER_READERS:
        if rdr in ha and not any(hid in ha[rdr] for hid in SCHEDULE_RESULT_HELPERS):
            bad.append(f"(vii) {rdr} is declared a reader of the schedule result helpers but names none: remove the stale declaration")
""")),
    (_blk(r"""
    run("a declared reader names no schedule result helper at all",
        h=dict(ha, **{rdr: "template:\n  - sensor:\n      - name: probe\n        state: \"{{ 1 }}\"\n"}))
    return out

"""),
     _blk(r"""
    run("a declared reader names no schedule result helper at all",
        h=dict(ha, **{rdr: "template:\n  - sensor:\n      - name: probe\n        state: \"{{ 1 }}\"\n"}))
    trg = SCHEDULE_RESULT_TRIGGER_READERS[0]
    run("a declared state-trigger reader writes a schedule result helper (a service target)",
        h=dict(ha, **{trg: READER_TRIGGER_CLEAN + "\nscript:\n  zz:\n    sequence:\n      - action: input_text.set_value\n        target:\n          entity_id: " + SCHEDULE_RESULT_HELPERS[0] + "\n"}))
    run("a declared state-trigger reader names a helper as the entity_id of an action (not of a state trigger)",
        h=dict(ha, **{trg: READER_TRIGGER_CLEAN + "\nscript:\n  zz:\n    sequence:\n      - action: input_text.set_value\n        entity_id: " + SCHEDULE_RESULT_HELPERS[1] + "\n"}))
    run("a declared state-trigger reader triggers on a helper through a template trigger (not a state trigger)",
        h=dict(ha, **{trg: READER_TRIGGER_CLEAN + "\nautomation:\n  - triggers:\n      - trigger: template\n        entity_id: " + SCHEDULE_RESULT_HELPERS[1] + "\n"}))
    run("a declared state-trigger reader builds a helper name by concatenation",
        h=dict(ha, **{trg: READER_TRIGGER_CLEAN + "\n# x: \"{{ 'input_text.ecco_' ~ kind ~ '_schedule_last_result' }}\"\n"}))
    run("a declared state-trigger reader names the HA shadow decoder",
        h=dict(ha, **{trg: READER_TRIGGER_CLEAN + "\n# x: \"{{ states('sensor.ecco_shadow_check') }}\"\n"}))
    run("a declared state-trigger reader names no schedule result helper at all",
        h=dict(ha, **{trg: "template:\n  - sensor:\n      - name: probe\n        state: \"{{ 1 }}\"\n"}))
    return out

""")),
    (_blk(r"""
    check("Z11 positive control: a declared reader that only reads the helpers (states() forms) is accepted",
          not z11_card_scope(card_sources(), dict(ha_texts(), **{SCHEDULE_RESULT_READERS[0]: READER_CLEAN})))
    check("Z11 positive control: the declared third writer (the schedule gate) writing a plain `BLOCKED - ...` refusal text into a result helper is accepted",
          not z11_card_scope(card_sources(), dict(ha_texts(), **{SCHEDULE_GATE_WRITERS[0]: "script:\n  zz:\n    sequence:\n      - action: input_text.set_value\n        target:\n"
"""),
     _blk(r"""
    check("Z11 positive control: a declared reader that only reads the helpers (states() forms) is accepted",
          not z11_card_scope(card_sources(), dict(ha_texts(), **{SCHEDULE_RESULT_READERS[0]: READER_CLEAN})))
    check("Z11 positive control: a declared state-trigger reader that reads the helpers (states() forms) and wakes on one as the entity_id of a state trigger is accepted",
          not z11_card_scope(card_sources(), dict(ha_texts(), **{SCHEDULE_RESULT_TRIGGER_READERS[0]: READER_TRIGGER_CLEAN})))
    check("Z11 the session outcome alerts package IS a declared state-trigger reader, and the first reader class (the start bypass detector) still refuses a state trigger",
          SCHEDULE_RESULT_TRIGGER_READERS == ("home-assistant/packages/ecco_session_outcome_alerts.yaml",)
          and bool(reader_problems("probe", READER_TRIGGER_CLEAN)) and not reader_problems("probe", READER_TRIGGER_CLEAN, state_trigger_ok=True))
    check("Z11 positive control: the declared third writer (the schedule gate) writing a plain `BLOCKED - ...` refusal text into a result helper is accepted",
          not z11_card_scope(card_sources(), dict(ha_texts(), **{SCHEDULE_GATE_WRITERS[0]: "script:\n  zz:\n    sequence:\n      - action: input_text.set_value\n        target:\n"
""")),
    )


def pre_rmp23_evaltest(text: str) -> str:
    """registry/tests/test_failback_shadow_evaluator.py with exactly rmp23's edits undone (a frozen reverter of chain entry rmp23): its text as of the entry before."""
    return _revert(text, EVALTEST_EDITS, EVALTEST_REL)


pre_rmp23_evaltest.edits = EVALTEST_EDITS


def add_rmp23_evaltest(text: str) -> str:
    """Applies rmp23's edits to registry/tests/test_failback_shadow_evaluator.py as of the entry before (the round trip)."""
    return _apply(text, EVALTEST_EDITS, EVALTEST_REL)


# The chain-pinned files this entry edits, with their reverters (the chain entry's reverts).
PINNED_REVERTERS = {
    MANIFEST_REL: pre_rmp23_manifest,
}

# The frozen files this entry edits, with their reverters (the chain entry's frozen_reverts).
FROZEN_REVERTERS = {
    DUMP_REL: pre_rmp23_dump,
    FREE_REL: pre_rmp23_free,
    ACTIONS_REL: pre_rmp23_actions,
    PKGTEST_REL: pre_rmp23_pkgtest,
    EVALTEST_REL: pre_rmp23_evaltest,
}
