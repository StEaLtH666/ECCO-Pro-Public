"""wp2a (the WP2 Home Assistant safety and notification package, round 1: recovery latch gate, alert path, Gentle readiness, recovery scripts; offline, nothing installed).
ADDED: five Home Assistant packages (ecco_recovery_gate, ecco_alert_helpers, ecco_alert_scripts, ecco_alerts, ecco_readiness), the test model _wp2_sim.py, six suites (four of the
packages, the T-010 contract conformance suite and the T-024 site render suite) and this module.
CHAIN-PINNED edit: the deployment manifest (five stanzas with their comment blocks). FROZEN (pub0) edit: home-assistant/packages/ecco_fallback_profile_actions.yaml (its header comment
and four operator-only recovery scripts, the place the header reserved). ZERO firmware, registry data, Intelligence, ecco_core or VERSION.yaml byte; no Modbus operation; none of the new
packages calls a dongle service except the four operator scripts of the actions file, which are never called by an automation.

Same technique as the earlier post-export scope modules: every edit is held HERE as an exact (before, after) pair, round-trip-checked, and the reverter raises unless the edit is present
exactly once. The post-export chain entry `wp2a` (registry/tests/_scope_chain.py POST_EXPORT_ENTRIES) carries it; its fingerprint and its manifest checkpoint are re-sealed by the integrator
(reseal.py of the merge sequence) when another entry merges first. This module imports no other scope module, not _scope_chain and not _pex. No I/O.
"""

from __future__ import annotations

ID = 'wp2a'

ADDED_FILES = frozenset({
    'home-assistant/packages/ecco_recovery_gate.yaml',
    'home-assistant/packages/ecco_alert_helpers.yaml',
    'home-assistant/packages/ecco_alert_scripts.yaml',
    'home-assistant/packages/ecco_alerts.yaml',
    'home-assistant/packages/ecco_readiness.yaml',
    'home-assistant/tests/_wp2_sim.py',
    'home-assistant/tests/test_ecco_recovery_gate.py',
    'home-assistant/tests/test_ecco_alert_path.py',
    'home-assistant/tests/test_ecco_readiness.py',
    'home-assistant/tests/test_ecco_recovery_scripts.py',
    'home-assistant/tests/test_ecco_wp2_contract.py',
    'home-assistant/prototypes/acs-stage1/wp2l_transform.py',
    'tools/tests/test_site_render_contract.py',
    'registry/tests/_wp2a_scope.py',
})

import hashlib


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


# ---- (chain-pinned edit) deployment/ha-manifest.yaml -------------------------------------------------------------
MANIFEST_REL = 'deployment/ha-manifest.yaml'
MANIFEST_EDITS = (
    (_blk(r"""
    restart_required: false

dashboard:
"""),
     _blk(r"""
    restart_required: false

  # Recovery latch gate - wp2a (R1; NOT installed, NOT LIVE-PROVEN; needs the R1 firmware): binary_sensor.ecco_recovery_latch, the ONE Home Assistant input for the dongle's recovery latch (unavailable means
  # blocked), the status-strip banner, the relay of the dongle's last-event line to the ecco_safety_event bus event and the unexplained-change time stamp. Writes one helper only. Install the whole wp2a set in ONE
  # window with ONE full Home Assistant restart (new helpers, timers and a webhook trigger).
  - source: home-assistant/packages/ecco_recovery_gate.yaml
    destination: /config/packages/ecco_recovery_gate.yaml
    method: ssh_file_copy
    restart_required: true
  # Alert path helpers and timers - wp2a (helpers only; the latches, the drill record and the runner dead-man timers; no initial values).
  - source: home-assistant/packages/ecco_alert_helpers.yaml
    destination: /config/packages/ecco_alert_helpers.yaml
    method: ssh_file_copy
    restart_required: true
  # Alert path scripts - wp2a: script.ecco_alert_raise (the ONLY entry to the alert channels), the escalation loop, the phone / audible / persistent / second-contact channels, the owner's reset and the drill. The
  # phone channel names the PLACEHOLDER target notify.mobile_app_OWNER_PHONE: the reviewed installer substitutes the owner's phone from a secret; until then the phone channel fails inside its own script only.
  # The audible device and the second contact are inert until the owner names them. Calls no dongle service.
  - source: home-assistant/packages/ecco_alert_scripts.yaml
    destination: /config/packages/ecco_alert_scripts.yaml
    method: ssh_file_copy
    restart_required: true
  # Alerts - wp2a: the condition sensors and the automations of the 20 alert keys, the runner dead-man receiver (webhook id from secrets.yaml key ecco_alert_webhook_id, never in a repository), the phone
  # acknowledgement and the 60 s resync. Calls no dongle service.
  - source: home-assistant/packages/ecco_alerts.yaml
    destination: /config/packages/ecco_alerts.yaml
    method: ssh_file_copy
    restart_required: true
  # Gentle readiness and LEGACY_WRITERS_RETIRED - wp2a: replaces the per-session arm and the legacy-writer acknowledgement as the START precondition (the old helpers stay, deprecated). Read-only.
  - source: home-assistant/packages/ecco_readiness.yaml
    destination: /config/packages/ecco_readiness.yaml
    method: ssh_file_copy
    restart_required: true

dashboard:
""")),
)


def pre_wp2a_manifest(text: str) -> str:
    """deployment/ha-manifest.yaml with exactly wp2a's edit undone (a reverter of chain entry wp2a, PEX): its text as of the entry before."""
    return _revert(text, MANIFEST_EDITS, MANIFEST_REL)


pre_wp2a_manifest.edits = MANIFEST_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


def add_wp2a_manifest(text: str) -> str:
    """Applies wp2a's edit to deployment/ha-manifest.yaml as of the entry before (the round trip)."""
    return _apply(text, MANIFEST_EDITS, MANIFEST_REL)


# ---- (PEX frozen edit) home-assistant/packages/ecco_fallback_profile_actions.yaml -----------------------------------------------------
ACTIONS_REL = 'home-assistant/packages/ecco_fallback_profile_actions.yaml'
ACTIONS_EDITS = (
    (_blk(r"""
# There is no RESTORE or ACKNOWLEDGE wrapper yet (reserved for FB-E / FB-F; they
# are added to THIS file and nowhere else).
"""),
     _blk(r"""
# RECOVERY SCRIPTS (R1, WP2; the place reserved by the lines this block replaces). Four more OPERATOR-ONLY scripts call the dongle's
# recovery action esphome.<node>_recovery_execute, each from ONE press on the admin Geek view: ecco_recovery_restore_profile (RESTORE_PROFILE,
# confirmation "RESTORE <profile generation>"), ecco_recovery_reactivate (REACTIVATE, "REACTIVATE <event_seq>", one tap, refused HERE unless the
# dongle's own readiness reads ready), ecco_recovery_accept (arms, then ACCEPT "ACCEPT <event_seq>") and ecco_recovery_set_mode (arms, then
# SET_MODE "MODE <mode>"). They are NEVER called from an automation, a schedule, a blueprint or another script (the pin of this file's tests
# extends to them; a runner package may name them one by one). Each refuses without a call, in Home Assistant, when its own precondition cannot
# be read; the firmware re-validates everything and publishes every refusal in its request acknowledgement and its recovery step. None of them
# writes an inverter register from here, none re-ticks a source and none raises anything: the dongle's recovery manager restores toward the SAVED
# profile through its own safe-release gate, exactly as saved (never a generated interpretation, never a default).
""")),
    (_blk(r"""
      - event: ecco_fallback_reset_high_water
"""),
     _blk(r"""
      - event: ecco_fallback_reset_high_water

  # ---- R1 recovery scripts (operator only; see the header) ----------------------------------------------------------------------------------
  # RESTORE FALLBACK PROFILE: runs the dongle's restore once from a terminal state. The confirmation carries the profile generation of the
  # summary (g=<n>); the saved profile must read VALID.
  ecco_recovery_restore_profile:
    alias: "ECCO - Recovery: Restore Fallback Profile"
    icon: mdi:backup-restore
    mode: single
    max_exceeded: silent
    sequence:
      - variables:
          summ: "{{ ';' ~ states('sensor.ecco_clock_dongle_ecco_fallback_profile_summary') ~ ';' }}"
          gen: "{{ (summ.split(';g=')[1].split(';')[0] if ';g=' in summ else '') | string }}"
          ready: "{{ is_state('sensor.ecco_clock_dongle_ecco_fallback_profile_state', 'VALID') and ((gen | string) | regex_match('^[0-9]+$')) }}"
      - condition: template
        value_template: "{{ ready }}"
      - action: esphome.ecco_clock_dongle_recovery_execute
        data:
          action: RESTORE_PROFILE
          target_id: "{{ gen | string }}"
          confirmation: "RESTORE {{ gen }}"
      - delay:
          seconds: 3

  # RE-ACTIVATE: the one-tap clear of the latch. Refused here unless the dongle's own readiness is on; the firmware checks it again.
  ecco_recovery_reactivate:
    alias: "ECCO - Recovery: Re-activate"
    icon: mdi:shield-check
    mode: single
    max_exceeded: silent
    sequence:
      - variables:
          seq: "{{ states('sensor.ecco_clock_dongle_ecco_recovery_event_seq') | string }}"
          ready: "{{ is_state('binary_sensor.ecco_clock_dongle_ecco_recovery_ready', 'on') and ((seq | string) | regex_match('^[0-9]+$')) }}"
      - condition: template
        value_template: "{{ ready }}"
      - action: esphome.ecco_clock_dongle_recovery_execute
        data:
          action: REACTIVATE
          target_id: "{{ seq | string }}"
          confirmation: "REACTIVATE {{ seq }}"
      - delay:
          seconds: 3

  # ACCEPT: keep a state that does not match the profile (clears the latch WITHOUT restoring; the live match then shows the difference). Needs the
  # dongle's recovery arm, which this script turns on, waits for (10 s) and turns off again if it never reads on.
  ecco_recovery_accept:
    alias: "ECCO - Recovery: Accept Current State"
    icon: mdi:check-circle-outline
    mode: single
    max_exceeded: silent
    sequence:
      - variables:
          seq: "{{ states('sensor.ecco_clock_dongle_ecco_recovery_event_seq') | string }}"
          ready: "{{ (not is_state('binary_sensor.ecco_clock_dongle_ecco_recovery_required', 'off')) and ((seq | string) | regex_match('^[0-9]+$')) }}"
      - condition: template
        value_template: "{{ ready }}"
      - action: switch.turn_on
        target:
          entity_id: switch.ecco_clock_dongle_ecco_recovery_arm
      - wait_template: "{{ is_state('switch.ecco_clock_dongle_ecco_recovery_arm', 'on') }}"
        timeout: "00:00:10"
        continue_on_timeout: true
      - if:
          - condition: state
            entity_id: switch.ecco_clock_dongle_ecco_recovery_arm
            state: "on"
        then:
          - action: esphome.ecco_clock_dongle_recovery_execute
            data:
              action: ACCEPT
              target_id: "{{ seq | string }}"
              confirmation: "ACCEPT {{ seq }}"
          - delay:
              seconds: 3
        else:
          - action: switch.turn_off
            target:
              entity_id: switch.ecco_clock_dongle_ecco_recovery_arm

  # SET MODE: PROTECT_ONLY (the factory default) or FULL (the recovery manager also restores by itself). Arms first, like ACCEPT.
  ecco_recovery_set_mode:
    alias: "ECCO - Recovery: Set Recovery Mode"
    icon: mdi:cog-outline
    mode: single
    max_exceeded: silent
    fields:
      mode:
        description: "PROTECT_ONLY or FULL."
        example: PROTECT_ONLY
    sequence:
      - variables:
          wanted: "{{ mode | default('') | string }}"
      - condition: template
        value_template: "{{ wanted in ['PROTECT_ONLY', 'FULL'] }}"
      - action: switch.turn_on
        target:
          entity_id: switch.ecco_clock_dongle_ecco_recovery_arm
      - wait_template: "{{ is_state('switch.ecco_clock_dongle_ecco_recovery_arm', 'on') }}"
        timeout: "00:00:10"
        continue_on_timeout: true
      - if:
          - condition: state
            entity_id: switch.ecco_clock_dongle_ecco_recovery_arm
            state: "on"
        then:
          - action: esphome.ecco_clock_dongle_recovery_execute
            data:
              action: SET_MODE
              target_id: "{{ wanted | string }}"
              confirmation: "MODE {{ wanted }}"
          - delay:
              seconds: 3
        else:
          - action: switch.turn_off
            target:
              entity_id: switch.ecco_clock_dongle_ecco_recovery_arm
""")),
)


def pre_wp2a_actions(text: str) -> str:
    """The profile actions package with exactly wp2a's edits undone (a frozen reverter of chain entry wp2a, PEX): its state as of the previous entry."""
    return _revert(text, ACTIONS_EDITS, ACTIONS_REL)


pre_wp2a_actions.edits = ACTIONS_EDITS


def add_wp2a_actions(text: str) -> str:
    """Applies wp2a's edits to the profile actions package as of the previous entry (the round trip)."""
    return _apply(text, ACTIONS_EDITS, ACTIONS_REL)


# ---- (PEX frozen edit) home-assistant/packages/ecco_system_health.yaml -- ecco_system_health.yaml (L6 paused is UNKNOWN, L8 an ordinary manual write under 30 s is not a WARNING) ------------------------------------
HEALTH_REL = 'home-assistant/packages/ecco_system_health.yaml'
HEALTH_EDITS = (
    (_blk(r"""
          {%- set c = states('sensor.ecco_fallback_status_code') -%}
          {%- if c in ['match', 'paused'] -%}HEALTHY
          {%- elif c in ['not_captured', 'invalidated', 'drift_values'] -%}DEGRADED
"""),
     _blk(r"""
          {%- set c = states('sensor.ecco_fallback_status_code') -%}
          {#- L6 (WP2, R1): a paused comparison says nothing about the saved profile, so it is UNKNOWN, never HEALTHY (it used to read HEALTHY: fail open) -#}
          {%- if c == 'match' -%}HEALTHY
          {%- elif c == 'paused' -%}UNKNOWN
          {%- elif c in ['not_captured', 'invalidated', 'drift_values'] -%}DEGRADED
""")),
    (_blk(r"""
            {%- if c in ['match', 'paused'] -%}[]
            {%- elif c == 'live_unknown' -%}['FALLBACK_LIVE_UNKNOWN']
"""),
     _blk(r"""
            {%- if c == 'match' -%}[]
            {%- elif c == 'paused' -%}['FALLBACK_LIVE_UNKNOWN']
            {%- elif c == 'live_unknown' -%}['FALLBACK_LIVE_UNKNOWN']
""")),
    (_blk(r"""
            {% set duration = as_timestamp(now()) - as_timestamp(states[e].last_changed) %}
            {% if duration >= 180 %}
              FAILED
            {% else %}
              WARNING
            {% endif %}
"""),
     _blk(r"""
            {% set duration = as_timestamp(now()) - as_timestamp(states[e].last_changed) %}
            {# L8 (WP2, R1): an ordinary transaction (an apply, an RTC correction) lasts seconds: under 30 s it is BUSY, which this check reports as HEALTHY (the attribute busy says so), not as a WARNING #}
            {% if duration >= 180 %}
              FAILED
            {% elif duration >= 30 %}
              WARNING
            {% else %}
              HEALTHY
            {% endif %}
""")),
    (_blk(r"""
          represented_checks: "{{ ['manual_write_duration'] }}"
"""),
     _blk(r"""
          represented_checks: "{{ ['manual_write_duration'] }}"
          busy: "{{ is_state('binary_sensor.ecco_clock_dongle_manual_write_in_progress', 'on') }}"
""")),
)


def pre_wp2a_health(text: str) -> str:
    """home-assistant/packages/ecco_system_health.yaml with exactly wp2a's edits undone (a frozen reverter of chain entry wp2a, PEX): its state as of the previous entry."""
    return _revert(text, HEALTH_EDITS, HEALTH_REL)


pre_wp2a_health.edits = HEALTH_EDITS


def add_wp2a_health(text: str) -> str:
    """Applies wp2a's edits to home-assistant/packages/ecco_system_health.yaml as of the previous entry (the round trip)."""
    return _apply(text, HEALTH_EDITS, HEALTH_REL)


# ---- (PEX frozen edit) home-assistant/packages/ecco_fallback_status.yaml -- ecco_fallback_status.yaml (L6 paused reads Unknown, not Ready; two readiness mirrors) ------------------------------------
FBSTATUS_REL = 'home-assistant/packages/ecco_fallback_status.yaml'
FBSTATUS_EDITS = (
    (_blk(r"""
            'match': 'Ready', 'paused': 'Ready', 'shadow_episode': 'Shadow Recovery'} -%}
"""),
     _blk(r"""
            'match': 'Ready', 'paused': 'Unknown', 'shadow_episode': 'Shadow Recovery'} -%}{#- L6 (WP2, R1): paused reads Unknown, not Ready (same line: pub0 records line numbers) -#}
""")),
    (_blk(r"""
            any action. Reset only via script.ecco_fallback_reset_high_water.

input_boolean:
"""),
     _blk(r"""
            any action. Reset only via script.ecco_fallback_reset_high_water.

  # R1 (WP2, contract FW-043 and FW-044): two plain mirrors for the Gentle readiness (ecco_readiness.yaml). This package is the ONE place that names the dongle's profile
  # entities (the FB-B3 token pin), so the readiness reads these two and not the dongle's own. Anything but on (unknown, unavailable, empty) reads OFF: a gate that cannot
  # read its input is blocked. They write nothing. (They sit after the last line pub0 records, so no recorded line number moves.)
  - binary_sensor:
      - name: "ECCO Readiness Profile Valid"
        unique_id: ecco_readiness_profile_valid
        state: "{{ is_state('binary_sensor.ecco_clock_dongle_ecco_fallback_profile_valid', 'on') }}"
      - name: "ECCO Readiness Live Match"
        unique_id: ecco_readiness_live_match
        state: "{{ is_state('binary_sensor.ecco_clock_dongle_ecco_fallback_live_match', 'on') }}"

input_boolean:
""")),
)


def pre_wp2a_fbstatus(text: str) -> str:
    """home-assistant/packages/ecco_fallback_status.yaml with exactly wp2a's edits undone (a frozen reverter of chain entry wp2a, PEX): its state as of the previous entry."""
    return _revert(text, FBSTATUS_EDITS, FBSTATUS_REL)


pre_wp2a_fbstatus.edits = FBSTATUS_EDITS


def add_wp2a_fbstatus(text: str) -> str:
    """Applies wp2a's edits to home-assistant/packages/ecco_fallback_status.yaml as of the previous entry (the round trip)."""
    return _apply(text, FBSTATUS_EDITS, FBSTATUS_REL)


# ---- (PEX frozen edit) home-assistant/tests/test_ecco_fallback_packages.py -- test_ecco_fallback_packages.py (the pins of the two frozen packages and of the actions package change deliberately) ------------------------------------
FBTEST_REL = 'home-assistant/tests/test_ecco_fallback_packages.py'
FBTEST_EDITS = (
    (_blk(r"""
    "match": "Ready", "paused": "Ready",
    "shadow_episode": "Shadow Recovery",   # FB-C3
"""),
     _blk(r"""
    "match": "Ready", "paused": "Unknown",   # CHANGED DELIBERATELY (R1, L6): a paused comparison says nothing about the saved profile, so it no longer reads Ready
    "shadow_episode": "Shadow Recovery",   # FB-C3
""")),
    (_blk(r"""
check("paused subline names the running feature (Ready, with subline)",
"""),
     _blk(r"""
check("paused subline names the running feature (Unknown, with subline; L6)",
""")),
    (_blk(r"""
    "match": ("HEALTHY", []), "paused": ("HEALTHY", []),
"""),
     _blk(r"""
    "match": ("HEALTHY", []), "paused": ("UNKNOWN", ["FALLBACK_LIVE_UNKNOWN"]),   # CHANGED DELIBERATELY (R1, L6): paused was HEALTHY (fail open); the registered code says the live comparison is not available
""")),
    (_blk(r"""
check("MATCH and PAUSED are HEALTHY, drift values DEGRADED, context WARNING (brief)",
      render(FB_H["state"], {CODE: "match"}) == "HEALTHY" and render(FB_H["state"], {CODE: "paused"}) == "HEALTHY"
"""),
     _blk(r"""
check("MATCH is HEALTHY, PAUSED is UNKNOWN (L6: never HEALTHY), drift values DEGRADED, context WARNING (brief)",
      render(FB_H["state"], {CODE: "match"}) == "HEALTHY" and render(FB_H["state"], {CODE: "paused"}) == "UNKNOWN"
""")),
    (_blk(r"""
check("actions package defines exactly save / replace_corrupt / invalidate / reset_high_water",
      sorted(scripts) == sorted(["ecco_fallback_profile_save", "ecco_fallback_profile_replace_corrupt",
                                 "ecco_fallback_profile_invalidate", "ecco_fallback_reset_high_water"]), str(sorted(scripts)))
check("no RESTORE / ACKNOWLEDGE wrapper yet",
      not any(("restore" in s or "acknowledge" in s) for s in scripts))
"""),
     _blk(r"""
# CHANGED DELIBERATELY (R1, WP2): the place this block reserved for the FB-E / FB-F wrappers now holds the four OPERATOR-ONLY recovery scripts of the integration contract
# (HA-013 restore, HA-014 reactivate, HA-015 accept, HA-016 set mode); no automation calls them (section [10] and test_ecco_recovery_scripts.py pin that)
FB_B3 = ["ecco_fallback_profile_save", "ecco_fallback_profile_replace_corrupt", "ecco_fallback_profile_invalidate", "ecco_fallback_reset_high_water"]
RECOVERY = ["ecco_recovery_restore_profile", "ecco_recovery_reactivate", "ecco_recovery_accept", "ecco_recovery_set_mode"]
check("actions package defines exactly the four FB-B3 scripts and the four operator-only recovery scripts",
      sorted(scripts) == sorted(FB_B3 + RECOVERY), str(sorted(scripts)))
check("the only RESTORE wrapper is the operator-only ecco_recovery_restore_profile; there is no ACKNOWLEDGE wrapper",
      sorted(s for s in scripts if ("restore" in s or "acknowledge" in s)) == ["ecco_recovery_restore_profile"])
""")),
    (_blk(r"""
check("no wrapper references the arm entity or turns anything on",
      ARM_ENTITY not in actions_code and "turn_on" not in actions_code and "toggle" not in actions_code
      and "switch." not in actions_code and "button." not in actions_code)
"""),
     _blk(r"""
fb_b3_text = yaml.safe_dump({k: scripts[k] for k in FB_B3})
check("no FB-B3 wrapper references the arm entity or turns anything on",
      ARM_ENTITY not in fb_b3_text and "turn_on" not in fb_b3_text and "toggle" not in fb_b3_text and "switch." not in fb_b3_text and "button." not in fb_b3_text)
# CHANGED DELIBERATELY (R1): across the whole file the profile's own arm is never named, nothing toggles and no button is pressed; the only switch is the RECOVERY arm, turned on
# only by the two operator scripts that need it (accept and set mode), never by restore or reactivate
check("whole file: the profile arm is never named, nothing toggles, no button, and the only switch is the recovery arm (turned on by accept and set mode only)",
      ARM_ENTITY not in actions_code and "toggle" not in actions_code and "button." not in actions_code
      and set(re.findall(r"switch\.[a-z0-9_]+", actions_code)) <= {"switch.turn_on", "switch.turn_off", "switch.ecco_clock_dongle_ecco_recovery_arm"}
      and all("turn_on" not in yaml.safe_dump(scripts[k]) for k in scripts if k not in ("ecco_recovery_accept", "ecco_recovery_set_mode")))
""")),
    (_blk(r"""
    "ecco_shadow_episode_open": ("binary_sensor", "ECCO Shadow Episode Open"),
}
"""),
     _blk(r"""
    "ecco_shadow_episode_open": ("binary_sensor", "ECCO Shadow Episode Open"),
    # R1 (WP2): the two readiness mirrors (this package is the one place that names the dongle's profile entities; ecco_readiness.yaml reads the mirrors)
    "ecco_readiness_profile_valid": ("binary_sensor", "ECCO Readiness Profile Valid"),
    "ecco_readiness_live_match": ("binary_sensor", "ECCO Readiness Live Match"),
}
""")),
    (_blk(r"""
hw_ent = STATUS_ENT["ecco_fallback_generation_high_water"]
"""),
     _blk(r"""
# R1 (WP2): the two readiness mirrors read ONE dongle flag each and read off for anything but on
for uid, src in (("ecco_readiness_profile_valid", f"binary_sensor.{DEV}_ecco_fallback_profile_valid"), ("ecco_readiness_live_match", f"binary_sensor.{DEV}_ecco_fallback_live_match")):
    ent = STATUS_ENT[uid]
    got = {val: render(tpl(ent), {src: val}, extra={"is_state": (lambda e, s, V={src: val}: V.get(e, "unknown") == s)}) for val in ("on", "off", "unknown", "unavailable", "", "ON")}
    check(f"{uid}: reads on only for on (off, unknown, unavailable, empty and any other text read off)",
          got == {"on": "True", "off": "False", "unknown": "False", "unavailable": "False", "": "False", "ON": "False"}, str(got))
    check(f"{uid}: names exactly its one dongle entity and nothing else", re.findall(r"(?:binary_sensor|sensor)\.[a-z0-9_]+", tpl(ent)) == [src], tpl(ent))
hw_ent = STATUS_ENT["ecco_fallback_generation_high_water"]
""")),
)


def pre_wp2a_fbtest(text: str) -> str:
    """home-assistant/tests/test_ecco_fallback_packages.py with exactly wp2a's edits undone (a frozen reverter of chain entry wp2a, PEX): its state as of the previous entry."""
    return _revert(text, FBTEST_EDITS, FBTEST_REL)


pre_wp2a_fbtest.edits = FBTEST_EDITS


def add_wp2a_fbtest(text: str) -> str:
    """Applies wp2a's edits to home-assistant/tests/test_ecco_fallback_packages.py as of the previous entry (the round trip)."""
    return _apply(text, FBTEST_EDITS, FBTEST_REL)


# ---- (PEX frozen edit) home-assistant/tests/test_ecco_shadow_check_ux.py -- test_ecco_shadow_check_ux.py (the status package's entity set gains the two readiness mirrors) ------------------------------------
SHADOWUX_REL = 'home-assistant/tests/test_ecco_shadow_check_ux.py'
SHADOWUX_EDITS = (
    (_blk(r"""
                          "ecco_fallback_invalidate_available", "ecco_shadow_episode_open", "ecco_fallback_generation_high_water"}
"""),
     _blk(r"""
                          "ecco_fallback_invalidate_available", "ecco_shadow_episode_open", "ecco_fallback_generation_high_water",
                          "ecco_readiness_profile_valid", "ecco_readiness_live_match"}   # CHANGED DELIBERATELY (R1, WP2): the two readiness mirrors are defined here too
""")),
    (_blk(r"""
"drift_export": "Drifted", "drift_context": "Drifted", "drift_values": "Drifted", "match": "Ready", "paused": "Ready",
"""),
     _blk(r"""
"drift_export": "Drifted", "drift_context": "Drifted", "drift_values": "Drifted", "match": "Ready", "paused": "Unknown",   # CHANGED DELIBERATELY (R1, L6): paused no longer reads Ready
""")),
    (_blk(r"""
    "match": ("HEALTHY", []), "paused": ("HEALTHY", []), "not_captured": ("DEGRADED", ["FALLBACK_NOT_CAPTURED"]),
"""),
     _blk(r"""
    "match": ("HEALTHY", []), "paused": ("UNKNOWN", ["FALLBACK_LIVE_UNKNOWN"]), "not_captured": ("DEGRADED", ["FALLBACK_NOT_CAPTURED"]),   # CHANGED DELIBERATELY (R1, L6): paused was HEALTHY (fail open)
""")),
    (_blk(r"""
          "ecco_fallback_profile_actions.yaml": {"script": 4}, "ecco_fallback_status.yaml": {"input_boolean": 1},
"""),
     _blk(r"""
          "ecco_fallback_profile_actions.yaml": {"script": 8}, "ecco_fallback_status.yaml": {"input_boolean": 1},   # CHANGED DELIBERATELY (R1, WP2): +4 operator-only recovery scripts (HA-013..HA-016)
""")),
)


def pre_wp2a_shadowux(text: str) -> str:
    """home-assistant/tests/test_ecco_shadow_check_ux.py with exactly wp2a's edits undone (a frozen reverter of chain entry wp2a, PEX): its state as of the previous entry."""
    return _revert(text, SHADOWUX_EDITS, SHADOWUX_REL)


pre_wp2a_shadowux.edits = SHADOWUX_EDITS


def add_wp2a_shadowux(text: str) -> str:
    """Applies wp2a's edits to home-assistant/tests/test_ecco_shadow_check_ux.py as of the previous entry (the round trip)."""
    return _apply(text, SHADOWUX_EDITS, SHADOWUX_REL)


# ---- (PEX frozen edit) registry/tests/test_fallback_ha_contract.py -- registry/tests/test_fallback_ha_contract.py (the word table maps paused -> Unknown: L6) ------------------------------------
HACONTRACT_REL = 'registry/tests/test_fallback_ha_contract.py'
HACONTRACT_EDITS = (
    (_blk(r"""
check("m=PAUSED and m=PAUSED_IO (no recovery code in obl) both map to `paused`, the Ready / HEALTHY display row 21", paused == {"paused"}, str(paused))
check("the code -> display word table keeps paused -> Ready and has no shadow_block row",
      "'paused': 'Ready'" in ents["ecco_fallback_status"]["state"] and "shadow_block" not in yaml.dump(status_doc))
"""),
     _blk(r"""
check("m=PAUSED and m=PAUSED_IO (no recovery code in obl) both map to `paused`, display row 21 (Unknown / UNKNOWN since R1, L6)", paused == {"paused"}, str(paused))
# CHANGED DELIBERATELY (R1, WP2, L6): a paused comparison says nothing about the saved profile, so the word table maps paused -> Unknown (it was Ready: fail open)
check("the code -> display word table maps paused -> Unknown and has no shadow_block row",
      "'paused': 'Unknown'" in ents["ecco_fallback_status"]["state"] and "'paused': 'Ready'" not in ents["ecco_fallback_status"]["state"] and "shadow_block" not in yaml.dump(status_doc))
""")),
)


def pre_wp2a_hacontract(text: str) -> str:
    """registry/tests/test_fallback_ha_contract.py with exactly wp2a's edits undone (a frozen reverter of chain entry wp2a, PEX): its state as of the previous entry."""
    return _revert(text, HACONTRACT_EDITS, HACONTRACT_REL)


pre_wp2a_hacontract.edits = HACONTRACT_EDITS


def add_wp2a_hacontract(text: str) -> str:
    """Applies wp2a's edits to registry/tests/test_fallback_ha_contract.py as of the previous entry (the round trip)."""
    return _apply(text, HACONTRACT_EDITS, HACONTRACT_REL)


PINNED_REVERTERS = {
    MANIFEST_REL: pre_wp2a_manifest,
}

FROZEN_REVERTERS = {
    ACTIONS_REL: pre_wp2a_actions,
    HEALTH_REL: pre_wp2a_health,
    FBSTATUS_REL: pre_wp2a_fbstatus,
    FBTEST_REL: pre_wp2a_fbtest,
    SHADOWUX_REL: pre_wp2a_shadowux,
    HACONTRACT_REL: pre_wp2a_hacontract,
}
