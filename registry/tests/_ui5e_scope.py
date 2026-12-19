"""ui5e (ui5 lane E: the ECCO tariff layer reads the Octopus day events honestly, and the 20 second DISPLAY hold of the profile-mismatch flicker) change scope: exactly what ui5e changes in the files
the pub0 export froze, and its exact inverse. Offline, nothing installed.

WHAT ui5e IS (owner decisions D4 and D5 of 19 Dec 2026 and the lane reports L6 and L7):
  - home-assistant/packages/ecco_pro.yaml (FROZEN): the 21 ECCO tariff entities move from the trigger-based block (they waited for a five-minute tick after a start or a reload, and
    read integration attributes that are not always there) to ONE state-based block at the end of the file, with the same names, units and unique ids, plus two new entities
    (sensor.ecco_today_import_rates, the core of today's rates, and sensor.ecco_import_rates_ahead, the price contract of the Gentle charge cost). Coverage is honest: a day is full only when
    its slots are contiguous from one local midnight to the next (23, 24 or 25 hours), a partly published day prices nothing, an unreadable list is unavailable, never 0 slots. The old
    trigger block loses its Octopus state triggers (the import current rate stays for the Model Inputs Ready gate) and renders at a template reload. No inverter write, no service call.
  - home-assistant/packages/ecco_fallback_status.yaml (FROZEN): six entities for a bounded 20 s DISPLAY hold of the profile-mismatch flicker (three delayed binary sensors, three display
    twins). The raw sensors, the readiness mirrors, the readiness gate, the alerts and the firmware are untouched; the twins hide exactly three tokens until the failure has lasted 20 s.
  - home-assistant/tests/test_ecco_fallback_packages.py and home-assistant/tests/test_ecco_shadow_check_ux.py (FROZEN): the two locked lists of the status package's unique ids name the six new ids.
ZERO firmware, dashboard, deployment, registry data, Intelligence, ecco_core or Modbus change; ZERO chain-pinned edit.

NOT frozen (ordinary edits, nothing to declare): tools/ecco_site_render.py and its suite (the placeholder guard), docs/user/site-render.md, the packages README, tools/ha_iso/ecco_ext_stubs and its README.
Added: the two suites test_ecco_tariff_layer.py and test_ecco_display_hold.py, and this module.

Same technique as the earlier post-export scope modules: every verbatim edit is held HERE as an exact (before, after) pair, generated from the real diff and round-trip-checked; each reverter raises
unless each of its edits is present exactly once. The post-export chain entry `ui5e` (registry/tests/_scope_chain.py POST_EXPORT_ENTRIES, appended last, parent lnk1; registry/tests/_pex.py)
carries four frozen reverters. This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

import hashlib

ID = "ui5e"

ADDED_FILES = frozenset({
    "home-assistant/tests/test_ecco_display_hold.py",
    "home-assistant/tests/test_ecco_tariff_layer.py",
    "registry/tests/_ui5e_scope.py",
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


# ---- (PEX frozen edit) home-assistant/packages/ecco_pro.yaml ---------------------------------------------------------------
PACKAGE_REL = "home-assistant/packages/ecco_pro.yaml"
PACKAGE_0_OLD = _blk(r"""
      - trigger: homeassistant
        event: start

      - trigger: time_pattern
        minutes: "/5"

""")
PACKAGE_0_NEW = _blk(r"""
      - trigger: homeassistant
        event: start

      # A template reload creates these entities again without a start event: render them at once, not at the next five-minute tick
      # (ui5 lane E: a reload left them unknown for up to five minutes).
      - trigger: event
        event_type: event_template_reloaded

      - trigger: time_pattern
        minutes: "/5"

""")
PACKAGE_1_OLD = _blk(r"""
      - trigger: state
        entity_id:
          - sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_rate
          - sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_rate
          - sensor.octopus_energy_electricity_your_meter_serial_your_export_mpan_export_current_rate
          - sensor.octopus_energy_electricity_your_meter_serial_your_export_mpan_export_next_rate
          - event.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_day_rates
          - event.octopus_energy_electricity_your_meter_serial_your_export_mpan_export_next_day_rates
          - sensor.energy_production_today
          - sensor.energy_production_today_remaining
          - sensor.energy_production_tomorrow
          - sensor.power_production_now
          - sensor.solcast_pv_forecast_forecast_today
          - sensor.solcast_pv_forecast_forecast_remaining_today
          - sensor.solcast_pv_forecast_forecast_tomorrow
    sensor:
      - name: ECCO Import Rate
        unique_id: ecco_import_rate
        availability: >
          {{ states('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_rate') not in ['unknown','unavailable','none',''] }}
        unit_of_measurement: p/kWh
        state_class: measurement
        state: >
          {{ (states('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_rate') | float(0) * 100) | round(4) }}
        attributes:
          sampled_at: "{{ now().isoformat() }}"
      - name: ECCO Export Rate
        unique_id: ecco_export_rate
        availability: >
          {{ states('sensor.octopus_energy_electricity_your_meter_serial_your_export_mpan_export_current_rate') not in ['unknown','unavailable','none',''] }}
        unit_of_measurement: p/kWh
        state_class: measurement
        state: >
          {{ (states('sensor.octopus_energy_electricity_your_meter_serial_your_export_mpan_export_current_rate') | float(0) * 100) | round(4) }}
        attributes:
          sampled_at: "{{ now().isoformat() }}"
      - name: ECCO Next Import Rate
        unique_id: ecco_next_import_rate
        availability: >
          {{ states('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_rate') not in ['unknown','unavailable','none',''] }}
        unit_of_measurement: p/kWh
        state_class: measurement
        state: >
          {{ (states('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_rate') | float(0) * 100) | round(4) }}
        attributes:
          start: "{{ state_attr('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_rate', 'start') }}"
          end: "{{ state_attr('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_rate', 'end') }}"
          sampled_at: "{{ now().isoformat() }}"
      - name: ECCO Today Cheap Import Rate
        unique_id: ecco_today_cheap_import_rate
        availability: >
          {{ state_attr('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_rate', 'current_day_min_rate') is not none }}
        unit_of_measurement: p/kWh
        state_class: measurement
        state: >
          {% set v = state_attr('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_rate', 'current_day_min_rate') %}
          {{ (v | float(0) * 100) | round(4) }}
        attributes:
          sampled_at: "{{ now().isoformat() }}"
      - name: ECCO Today Peak Import Rate
        unique_id: ecco_today_peak_import_rate
        availability: >
          {{ state_attr('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_rate', 'current_day_max_rate') is not none }}
        unit_of_measurement: p/kWh
        state_class: measurement
        state: >
          {% set v = state_attr('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_rate', 'current_day_max_rate') %}
          {{ (v | float(0) * 100) | round(4) }}
        attributes:
          sampled_at: "{{ now().isoformat() }}"
      - name: ECCO Import Export Spread
        unique_id: ecco_import_export_spread
        availability: >
          {{ states('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_rate') not in ['unknown','unavailable','none',''] and states('sensor.octopus_energy_electricity_your_meter_serial_your_export_mpan_export_current_rate') not in ['unknown','unavailable','none',''] }}
        unit_of_measurement: p/kWh
        state_class: measurement
        state: >
          {% set i = states('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_rate') | float(0) * 100 %}
          {% set e = states('sensor.octopus_energy_electricity_your_meter_serial_your_export_mpan_export_current_rate') | float(0) * 100 %}
          {{ (i - e) | round(4) }}
        attributes:
          sampled_at: "{{ now().isoformat() }}"
      - name: ECCO Cheap Energy Delivered Cost
        unique_id: ecco_cheap_energy_delivered_cost
        availability: >
          {{ state_attr('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_rate', 'current_day_min_rate') is not none and states('input_number.ecco_round_trip_efficiency') not in ['unknown','unavailable','none',''] }}
        unit_of_measurement: p/kWh
        state_class: measurement
        state: >
          {% set cheap = state_attr('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_rate', 'current_day_min_rate') | float(0) * 100 %}
          {% set eff = states('input_number.ecco_round_trip_efficiency') | float(90) / 100 %}
          {{ (cheap / eff if eff > 0 else 0) | round(4) }}
        attributes:
          sampled_at: "{{ now().isoformat() }}"
      - name: ECCO Peak Avoidance Margin
        unique_id: ecco_peak_avoidance_margin
        availability: >
          {{ state_attr('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_rate', 'current_day_min_rate') is not none and state_attr('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_rate', 'current_day_max_rate') is not none and states('input_number.ecco_round_trip_efficiency') not in ['unknown','unavailable','none',''] }}
        unit_of_measurement: p/kWh
        state_class: measurement
        state: >
          {% set cheap = state_attr('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_rate', 'current_day_min_rate') | float(0) * 100 %}
          {% set peak = state_attr('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_rate', 'current_day_max_rate') | float(0) * 100 %}
          {% set eff = states('input_number.ecco_round_trip_efficiency') | float(90) / 100 %}
          {% set delivered = cheap / eff if eff > 0 else 0 %}
          {{ (peak - delivered) | round(4) }}
        attributes:
          sampled_at: "{{ now().isoformat() }}"
      - name: ECCO Tariff Band
        unique_id: ecco_tariff_band
        state: >
          {% set ent = 'sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_rate' %}
          {% set c = states(ent) %}
          {% set mn = state_attr(ent, 'current_day_min_rate') %}
          {% set mx = state_attr(ent, 'current_day_max_rate') %}
          {% if c in ['unknown','unavailable','none',''] or mn is none or mx is none %}
            Unknown
          {% else %}
            {% set cv = c | float * 100 %}
            {% set minv = mn | float * 100 %}
            {% set maxv = mx | float * 100 %}
            {% if cv <= minv + 0.01 %}Cheap{% elif cv >= maxv - 0.01 %}Peak{% else %}Standard{% endif %}
          {% endif %}
        attributes:
          sampled_at: "{{ now().isoformat() }}"
      - name: ECCO Next Day Import Slots
        unique_id: ecco_next_day_import_slots
        unit_of_measurement: slots
        state_class: measurement
        state: >
          {% set rates = state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_day_rates', 'rates') | default([], true) %}
          {{ rates | count }}
        attributes:
          sampled_at: "{{ now().isoformat() }}"
      - name: ECCO Next Day Minimum Import Rate
        unique_id: ecco_next_day_minimum_import_rate
        unit_of_measurement: p/kWh
        state_class: measurement
        state: >
          {% set rates = state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_day_rates', 'rates') | default([], true) %}
          {% if rates | count > 0 %}{{ ((rates | map(attribute='value_inc_vat') | list | min) | float * 100) | round(4) }}{% else %}{{ none }}{% endif %}
        attributes:
          sampled_at: "{{ now().isoformat() }}"
      - name: ECCO Next Day Maximum Import Rate
        unique_id: ecco_next_day_maximum_import_rate
        unit_of_measurement: p/kWh
        state_class: measurement
        state: >
          {% set rates = state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_day_rates', 'rates') | default([], true) %}
          {% if rates | count > 0 %}{{ ((rates | map(attribute='value_inc_vat') | list | max) | float * 100) | round(4) }}{% else %}{{ none }}{% endif %}
        attributes:
          sampled_at: "{{ now().isoformat() }}"
      - name: ECCO Next Day Export Slots
        unique_id: ecco_next_day_export_slots
        unit_of_measurement: slots
        state_class: measurement
        state: >
          {% set rates = state_attr('event.octopus_energy_electricity_your_meter_serial_your_export_mpan_export_next_day_rates', 'rates') | default([], true) %}
          {{ rates | count }}
        attributes:
          sampled_at: "{{ now().isoformat() }}"

      - name: ECCO Next Day Minimum Export Rate
        unique_id: ecco_next_day_minimum_export_rate
        availability: >
          {{ (state_attr('event.octopus_energy_electricity_your_meter_serial_your_export_mpan_export_next_day_rates', 'rates') | default([], true) | count) > 0 }}
        unit_of_measurement: p/kWh
        state_class: measurement
        state: >
          {% set rates = state_attr('event.octopus_energy_electricity_your_meter_serial_your_export_mpan_export_next_day_rates', 'rates') | default([], true) %}
          {% if rates | count > 0 %}{{ ((rates | map(attribute='value_inc_vat') | list | min) | float * 100) | round(4) }}{% else %}{{ none }}{% endif %}
        attributes:
          sampled_at: "{{ now().isoformat() }}"

      - name: ECCO Next Day Maximum Export Rate
        unique_id: ecco_next_day_maximum_export_rate
        availability: >
          {{ (state_attr('event.octopus_energy_electricity_your_meter_serial_your_export_mpan_export_next_day_rates', 'rates') | default([], true) | count) > 0 }}
        unit_of_measurement: p/kWh
        state_class: measurement
        state: >
          {% set rates = state_attr('event.octopus_energy_electricity_your_meter_serial_your_export_mpan_export_next_day_rates', 'rates') | default([], true) %}
          {% if rates | count > 0 %}{{ ((rates | map(attribute='value_inc_vat') | list | max) | float * 100) | round(4) }}{% else %}{{ none }}{% endif %}
        attributes:
          sampled_at: "{{ now().isoformat() }}"
      # ------------------------------------------------------------
      # PV FORECAST SOURCES + ECCO BLEND
      # 50/50 Forecast.Solar + Solcast when both are available.
""")
PACKAGE_1_NEW = _blk(r"""
      - trigger: state
        entity_id:
          - sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_rate
          - sensor.energy_production_today
          - sensor.energy_production_today_remaining
          - sensor.energy_production_tomorrow
          - sensor.power_production_now
          - sensor.solcast_pv_forecast_forecast_today
          - sensor.solcast_pv_forecast_forecast_remaining_today
          - sensor.solcast_pv_forecast_forecast_tomorrow
    sensor:
      # ------------------------------------------------------------
      # PV FORECAST SOURCES + ECCO BLEND
      # 50/50 Forecast.Solar + Solcast when both are available.
""")
PACKAGE_2_OLD = _blk(r"""
          sampled_at: "{{ now().isoformat() }}"
          managed_tou_slot: "{{ states('input_select.ecco_managed_tou_slot') }}"
    binary_sensor:
      - name: ECCO Next Day Tariff Ready
        unique_id: ecco_next_day_tariff_ready
        state: >
          {% set rates = state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_day_rates', 'rates') | default([], true) %}
          {{ rates | count >= 46 }}
        attributes:
          slot_count: >
            {% set rates = state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_day_rates', 'rates') | default([], true) %}
            {{ rates | count }}
          sampled_at: "{{ now().isoformat() }}"
      - name: ECCO Next Day Export Tariff Ready
        unique_id: ecco_next_day_export_tariff_ready
        state: >
          {% set rates = state_attr('event.octopus_energy_electricity_your_meter_serial_your_export_mpan_export_next_day_rates', 'rates') | default([], true) %}
          {{ rates | count >= 46 }}
        attributes:
          slot_count: >
            {% set rates = state_attr('event.octopus_energy_electricity_your_meter_serial_your_export_mpan_export_next_day_rates', 'rates') | default([], true) %}
            {{ rates | count }}
          sampled_at: "{{ now().isoformat() }}"

      - name: ECCO Model Inputs Ready
        unique_id: ecco_model_inputs_ready
        state: >
""")
PACKAGE_2_NEW = _blk(r"""
          sampled_at: "{{ now().isoformat() }}"
          managed_tou_slot: "{{ states('input_select.ecco_managed_tou_slot') }}"
    binary_sensor:
      - name: ECCO Model Inputs Ready
        unique_id: ecco_model_inputs_ready
        state: >
""")
PACKAGE_3_OLD = _blk(r"""
          sampled_at: "{{ now().isoformat() }}"
          minimum_forecast_power_w: "{{ states('input_number.ecco_forecast_ratio_min_power') }}"

      - name: ECCO Free Power Now
        unique_id: ecco_free_power_now
        state: >
          {% set p = states('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_rate') | float(999) * 100 %}
          {% set threshold = states('input_number.ecco_free_power_threshold') | float(0) %}
          {{ p <= threshold }}
        attributes:
          sampled_at: "{{ now().isoformat() }}"
      - name: ECCO Tariff Charge Opportunity
        unique_id: ecco_tariff_charge_opportunity
        state: >
          {% set ent = 'sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_rate' %}
          {% set current = states(ent) | float(999) * 100 %}
          {% set peak = state_attr(ent, 'current_day_max_rate') | float(0) * 100 %}
          {% set eff = states('input_number.ecco_round_trip_efficiency') | float(90) / 100 %}
          {% set minsave = states('input_number.ecco_minimum_saving_threshold') | float(5) %}
          {% set wear = states('input_number.ecco_battery_wear_cost') | float(0) %}
          {% set delivered = current / eff if eff > 0 else 999 %}
          {{ is_state('input_boolean.ecco_grid_charging_enabled','on')
             and is_state('input_boolean.ecco_defaults_initialized','on')
             and states(ent) not in ['unknown','unavailable','none','']
             and state_attr(ent, 'current_day_max_rate') is not none
             and (peak - delivered - wear) >= minsave }}
        attributes:
          note: "Economic opportunity only; solar/load/reserve model not yet included."
          sampled_at: "{{ now().isoformat() }}"
      - name: ECCO Automatic Writes Armed
        unique_id: ecco_automatic_writes_armed
        state: >
          {{ states('input_select.ecco_automation_mode') == 'Automatic' and is_state('input_boolean.ecco_automatic_setting_writes_enabled','on') }}
        attributes:
          sampled_at: "{{ now().isoformat() }}"
""")
PACKAGE_3_NEW = _blk(r"""
          sampled_at: "{{ now().isoformat() }}"
          minimum_forecast_power_w: "{{ states('input_number.ecco_forecast_ratio_min_power') }}"

      - name: ECCO Automatic Writes Armed
        unique_id: ecco_automatic_writes_armed
        state: >
          {{ states('input_select.ecco_automation_mode') == 'Automatic' and is_state('input_boolean.ecco_automatic_setting_writes_enabled','on') }}
        attributes:
          sampled_at: "{{ now().isoformat() }}"

  # ---------------------------------------------------------------------------------------------------------------------------
  # TARIFF LAYER (ui5 lane E). STATE-BASED template entities: Home Assistant tracks what each template reads, renders it at start and
  # again whenever an Octopus entity or another ECCO tariff entity changes, and once a minute (they read now()). They are NOT
  # trigger-based, so a restart or a template reload never leaves them unknown until a five-minute tick, and a chain of them
  # (a core, then what reads the core) is always consistent. The entity ids, names, units and unique ids are those of the
  # trigger-based sensors they replace; `sampled_at` is dropped (nothing read it; it changed every minute).
  #
  # SOURCES. The Octopus Energy integration publishes, per direction, the current rate sensor, the day-rate EVENTS (current day, next
  # day: a `rates` list of {start, end, value_inc_vat} in GBP/kWh) and a next-rate sensor that is often unknown. The current rate stays
  # on the integration's own current-rate sensor. The next rate, today's cheapest and dearest rate, the band and the next-day
  # coverage are derived from the day events, because the integration's own next_rate and current_day_min_rate / max_rate
  # attributes are not always there. The ids below are placeholders until `tools/ecco_site_render.py` renders the site's meter
  # numbers; the renderer refuses to write a package that still holds them.
  #
  # HONEST COVERAGE. A rate list is validated slot by slot (a slot with no readable start, end or price is ignored). "Covered" means
  # contiguous from local midnight; "full" means contiguous to the next local midnight (23, 24 or 25 hours: the day length is never
  # assumed), so a flat tariff of one long slot is full too. A day that is only partly published reads `partial` with counts, and
  # prices NOTHING: next-day minimum, maximum and the ready flags are unknown or off until the whole day is there. Nothing is guessed;
  # the one labelled estimate lives in sensor.ecco_import_rates_ahead (attribute `estimated`, never mixed into `published`).
  # ---------------------------------------------------------------------------------------------------------------------------
  - sensor:
      - name: ECCO Import Rate
        unique_id: ecco_import_rate
        availability: >-
          {{ is_number(states('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_rate')) }}
        unit_of_measurement: p/kWh
        state_class: measurement
        state: >-
          {{ (states('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_rate') | float(0) * 100) | round(4) }}
      - name: ECCO Export Rate
        unique_id: ecco_export_rate
        availability: >-
          {{ is_number(states('sensor.octopus_energy_electricity_your_meter_serial_your_export_mpan_export_current_rate')) }}
        unit_of_measurement: p/kWh
        state_class: measurement
        state: >-
          {{ (states('sensor.octopus_energy_electricity_your_meter_serial_your_export_mpan_export_current_rate') | float(0) * 100) | round(4) }}
      # The core of today's import rates: coverage word as the state, the numbers in `stats` (price_min / price_max are in p/kWh and
      # only set when the whole local day is covered). Today's cheapest and dearest rate, the band and the delivered-cost sensors read it.
      - name: ECCO Today Import Rates
        unique_id: ecco_today_import_rates
        icon: mdi:currency-gbp
        availability: >-
          {{ state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_day_rates', 'rates') is iterable and state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_day_rates', 'rates') is not string and state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_day_rates', 'rates') is not mapping }}
        state: >-
          {%- set ns = namespace(p=[]) -%}
          {%- set rl = state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_day_rates', 'rates') -%}
          {%- if rl is iterable and rl is not string and rl is not mapping -%}
            {%- for r in rl -%}
              {%- if r is mapping -%}
                {%- set s = as_timestamp(r.get('start'), none) -%}
                {%- set e = as_timestamp(r.get('end'), none) -%}
                {%- set v = r.get('value_inc_vat') | float(none) -%}
                {%- if s is number and e is number and e > s and v is number and v == v -%}{%- set ns.p = ns.p + [[s, e, v]] -%}{%- endif -%}
              {%- endif -%}
            {%- endfor -%}
          {%- endif -%}
          {%- set day0 = now().replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=0) -%}
          {%- set t0 = as_timestamp(day0) -%}
          {%- set t1 = as_timestamp(day0 + timedelta(days=1)) -%}
          {%- set c = namespace(cur=t0, n=0, lo=none, hi=none, fs=none, le=none) -%}
          {%- for s, e, v in (ns.p | sort) -%}
            {%- if s < t1 and e > t0 -%}
              {%- set c.n = c.n + 1 -%}
              {%- set c.lo = v if (c.lo is none or v < c.lo) else c.lo -%}
              {%- set c.hi = v if (c.hi is none or v > c.hi) else c.hi -%}
              {%- set c.fs = s if (c.fs is none or s < c.fs) else c.fs -%}
              {%- set c.le = e if (c.le is none or e > c.le) else c.le -%}
              {%- if s <= c.cur + 1 and e > c.cur -%}{%- set c.cur = e -%}{%- endif -%}
            {%- endif -%}
          {%- endfor -%}
          {%- set full = c.n > 0 and c.cur >= t1 - 1 -%}
          {{ 'full' if full else ('partial' if c.n > 0 else 'none') }}
        attributes:
          stats: >-
            {%- set ns = namespace(p=[]) -%}
            {%- set rl = state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_day_rates', 'rates') -%}
            {%- if rl is iterable and rl is not string and rl is not mapping -%}
              {%- for r in rl -%}
                {%- if r is mapping -%}
                  {%- set s = as_timestamp(r.get('start'), none) -%}
                  {%- set e = as_timestamp(r.get('end'), none) -%}
                  {%- set v = r.get('value_inc_vat') | float(none) -%}
                  {%- if s is number and e is number and e > s and v is number and v == v -%}{%- set ns.p = ns.p + [[s, e, v]] -%}{%- endif -%}
                {%- endif -%}
              {%- endfor -%}
            {%- endif -%}
            {%- set day0 = now().replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=0) -%}
            {%- set t0 = as_timestamp(day0) -%}
            {%- set t1 = as_timestamp(day0 + timedelta(days=1)) -%}
            {%- set c = namespace(cur=t0, n=0, lo=none, hi=none, fs=none, le=none) -%}
            {%- for s, e, v in (ns.p | sort) -%}
              {%- if s < t1 and e > t0 -%}
                {%- set c.n = c.n + 1 -%}
                {%- set c.lo = v if (c.lo is none or v < c.lo) else c.lo -%}
                {%- set c.hi = v if (c.hi is none or v > c.hi) else c.hi -%}
                {%- set c.fs = s if (c.fs is none or s < c.fs) else c.fs -%}
                {%- set c.le = e if (c.le is none or e > c.le) else c.le -%}
                {%- if s <= c.cur + 1 and e > c.cur -%}{%- set c.cur = e -%}{%- endif -%}
              {%- endif -%}
            {%- endfor -%}
            {%- set full = c.n > 0 and c.cur >= t1 - 1 -%}
            {{ {
              'coverage': 'full' if full else ('partial' if c.n > 0 else 'none'),
              'slots': c.n,
              'expected_slots': ((t1 - t0) / 1800) | round(0) | int,
              'covered_hours': (([[c.cur, t1] | min, t0] | max - t0) / 3600) | round(2),
              'first_start': (c.fs | timestamp_local) if c.fs is number else none,
              'last_end': (c.le | timestamp_local) if c.le is number else none,
              'price_min': ((c.lo * 100) | round(4)) if (full and c.lo is number) else none,
              'price_max': ((c.hi * 100) | round(4)) if (full and c.hi is number) else none,
              'tariff_code': state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_day_rates', 'tariff_code')
            } }}
      # The next half-hour rate: the slot that starts exactly where the current slot ends, from today's and tomorrow's day events (a
      # gap in the lists gives no next rate, never the one after it); the integration's own next-rate sensor only when the events have
      # none. `source` says which.
      - name: ECCO Next Import Rate
        unique_id: ecco_next_import_rate
        availability: >-
          {{ (state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_day_rates', 'rates') is iterable and state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_day_rates', 'rates') is not string)
             or (state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_day_rates', 'rates') is iterable and state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_day_rates', 'rates') is not string)
             or is_number(states('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_rate')) }}
        unit_of_measurement: p/kWh
        state_class: measurement
        state: >-
          {%- set ns = namespace(p=[]) -%}
          {%- set rl = state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_day_rates', 'rates') -%}
          {%- if rl is iterable and rl is not string and rl is not mapping -%}
            {%- for r in rl -%}
              {%- if r is mapping -%}
                {%- set s = as_timestamp(r.get('start'), none) -%}
                {%- set e = as_timestamp(r.get('end'), none) -%}
                {%- set v = r.get('value_inc_vat') | float(none) -%}
                {%- if s is number and e is number and e > s and v is number and v == v -%}{%- set ns.p = ns.p + [[s, e, v]] -%}{%- endif -%}
              {%- endif -%}
            {%- endfor -%}
          {%- endif -%}
          {%- set rl = state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_day_rates', 'rates') -%}
          {%- if rl is iterable and rl is not string and rl is not mapping -%}
            {%- for r in rl -%}
              {%- if r is mapping -%}
                {%- set s = as_timestamp(r.get('start'), none) -%}
                {%- set e = as_timestamp(r.get('end'), none) -%}
                {%- set v = r.get('value_inc_vat') | float(none) -%}
                {%- if s is number and e is number and e > s and v is number and v == v -%}{%- set ns.p = ns.p + [[s, e, v]] -%}{%- endif -%}
              {%- endif -%}
            {%- endfor -%}
          {%- endif -%}
          {%- set tt = as_timestamp(now()) -%}
          {%- set k = namespace(cur_end=none, nxt=none) -%}
          {%- for s, e, v in (ns.p | sort) -%}
            {%- if s <= tt and tt < e -%}{%- set k.cur_end = e -%}{%- endif -%}
          {%- endfor -%}
          {%- if k.cur_end is not none -%}
            {%- for s, e, v in (ns.p | sort) -%}
              {%- if k.nxt is none and ((s - k.cur_end) | abs) <= 1 -%}{%- set k.nxt = [s, e, v] -%}{%- endif -%}
            {%- endfor -%}
          {%- endif -%}
          {%- if k.nxt is not none -%}{{ (k.nxt[2] * 100) | round(4) }}
          {%- elif is_number(states('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_rate')) -%}{{ (states('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_rate') | float(0) * 100) | round(4) }}
          {%- else -%}{{ none }}{%- endif -%}
        attributes:
          start: >-
            {%- set ns = namespace(p=[]) -%}
            {%- set rl = state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_day_rates', 'rates') -%}
            {%- if rl is iterable and rl is not string and rl is not mapping -%}
              {%- for r in rl -%}
                {%- if r is mapping -%}
                  {%- set s = as_timestamp(r.get('start'), none) -%}
                  {%- set e = as_timestamp(r.get('end'), none) -%}
                  {%- set v = r.get('value_inc_vat') | float(none) -%}
                  {%- if s is number and e is number and e > s and v is number and v == v -%}{%- set ns.p = ns.p + [[s, e, v]] -%}{%- endif -%}
                {%- endif -%}
              {%- endfor -%}
            {%- endif -%}
            {%- set rl = state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_day_rates', 'rates') -%}
            {%- if rl is iterable and rl is not string and rl is not mapping -%}
              {%- for r in rl -%}
                {%- if r is mapping -%}
                  {%- set s = as_timestamp(r.get('start'), none) -%}
                  {%- set e = as_timestamp(r.get('end'), none) -%}
                  {%- set v = r.get('value_inc_vat') | float(none) -%}
                  {%- if s is number and e is number and e > s and v is number and v == v -%}{%- set ns.p = ns.p + [[s, e, v]] -%}{%- endif -%}
                {%- endif -%}
              {%- endfor -%}
            {%- endif -%}
            {%- set tt = as_timestamp(now()) -%}
            {%- set k = namespace(cur_end=none, nxt=none) -%}
            {%- for s, e, v in (ns.p | sort) -%}
              {%- if s <= tt and tt < e -%}{%- set k.cur_end = e -%}{%- endif -%}
            {%- endfor -%}
            {%- if k.cur_end is not none -%}
              {%- for s, e, v in (ns.p | sort) -%}
                {%- if k.nxt is none and ((s - k.cur_end) | abs) <= 1 -%}{%- set k.nxt = [s, e, v] -%}{%- endif -%}
              {%- endfor -%}
            {%- endif -%}
            {%- if k.nxt is not none -%}{{ k.nxt[0] | timestamp_local }}
            {%- else -%}{{ state_attr('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_rate', 'start') }}{%- endif -%}
          end: >-
            {%- set ns = namespace(p=[]) -%}
            {%- set rl = state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_day_rates', 'rates') -%}
            {%- if rl is iterable and rl is not string and rl is not mapping -%}
              {%- for r in rl -%}
                {%- if r is mapping -%}
                  {%- set s = as_timestamp(r.get('start'), none) -%}
                  {%- set e = as_timestamp(r.get('end'), none) -%}
                  {%- set v = r.get('value_inc_vat') | float(none) -%}
                  {%- if s is number and e is number and e > s and v is number and v == v -%}{%- set ns.p = ns.p + [[s, e, v]] -%}{%- endif -%}
                {%- endif -%}
              {%- endfor -%}
            {%- endif -%}
            {%- set rl = state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_day_rates', 'rates') -%}
            {%- if rl is iterable and rl is not string and rl is not mapping -%}
              {%- for r in rl -%}
                {%- if r is mapping -%}
                  {%- set s = as_timestamp(r.get('start'), none) -%}
                  {%- set e = as_timestamp(r.get('end'), none) -%}
                  {%- set v = r.get('value_inc_vat') | float(none) -%}
                  {%- if s is number and e is number and e > s and v is number and v == v -%}{%- set ns.p = ns.p + [[s, e, v]] -%}{%- endif -%}
                {%- endif -%}
              {%- endfor -%}
            {%- endif -%}
            {%- set tt = as_timestamp(now()) -%}
            {%- set k = namespace(cur_end=none, nxt=none) -%}
            {%- for s, e, v in (ns.p | sort) -%}
              {%- if s <= tt and tt < e -%}{%- set k.cur_end = e -%}{%- endif -%}
            {%- endfor -%}
            {%- if k.cur_end is not none -%}
              {%- for s, e, v in (ns.p | sort) -%}
                {%- if k.nxt is none and ((s - k.cur_end) | abs) <= 1 -%}{%- set k.nxt = [s, e, v] -%}{%- endif -%}
              {%- endfor -%}
            {%- endif -%}
            {%- if k.nxt is not none -%}{{ k.nxt[1] | timestamp_local }}
            {%- else -%}{{ state_attr('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_rate', 'end') }}{%- endif -%}
          source: >-
            {%- set ns = namespace(p=[]) -%}
            {%- set rl = state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_day_rates', 'rates') -%}
            {%- if rl is iterable and rl is not string and rl is not mapping -%}
              {%- for r in rl -%}
                {%- if r is mapping -%}
                  {%- set s = as_timestamp(r.get('start'), none) -%}
                  {%- set e = as_timestamp(r.get('end'), none) -%}
                  {%- set v = r.get('value_inc_vat') | float(none) -%}
                  {%- if s is number and e is number and e > s and v is number and v == v -%}{%- set ns.p = ns.p + [[s, e, v]] -%}{%- endif -%}
                {%- endif -%}
              {%- endfor -%}
            {%- endif -%}
            {%- set rl = state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_day_rates', 'rates') -%}
            {%- if rl is iterable and rl is not string and rl is not mapping -%}
              {%- for r in rl -%}
                {%- if r is mapping -%}
                  {%- set s = as_timestamp(r.get('start'), none) -%}
                  {%- set e = as_timestamp(r.get('end'), none) -%}
                  {%- set v = r.get('value_inc_vat') | float(none) -%}
                  {%- if s is number and e is number and e > s and v is number and v == v -%}{%- set ns.p = ns.p + [[s, e, v]] -%}{%- endif -%}
                {%- endif -%}
              {%- endfor -%}
            {%- endif -%}
            {%- set tt = as_timestamp(now()) -%}
            {%- set k = namespace(cur_end=none, nxt=none) -%}
            {%- for s, e, v in (ns.p | sort) -%}
              {%- if s <= tt and tt < e -%}{%- set k.cur_end = e -%}{%- endif -%}
            {%- endfor -%}
            {%- if k.cur_end is not none -%}
              {%- for s, e, v in (ns.p | sort) -%}
                {%- if k.nxt is none and ((s - k.cur_end) | abs) <= 1 -%}{%- set k.nxt = [s, e, v] -%}{%- endif -%}
              {%- endfor -%}
            {%- endif -%}
            {{ 'events' if k.nxt is not none else ('sensor' if is_number(states('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_rate')) else 'none') }}
      # Today's cheapest import rate over the whole local day, from the day event (p/kWh). Unavailable until the list covers the day.
      - name: ECCO Today Cheap Import Rate
        unique_id: ecco_today_cheap_import_rate
        availability: >-
          {%- set st = state_attr('sensor.ecco_today_import_rates', 'stats') -%}
          {{ st is mapping and st['price_min'] is number }}
        unit_of_measurement: p/kWh
        state_class: measurement
        state: >-
          {%- set st = state_attr('sensor.ecco_today_import_rates', 'stats') -%}
          {{ st['price_min'] if st is mapping else none }}
        attributes:
          coverage: >-
            {%- set st = state_attr('sensor.ecco_today_import_rates', 'stats') -%}
            {{ st['coverage'] if st is mapping else 'none' }}
      # Today's dearest import rate over the whole local day, from the day event (p/kWh). Unavailable until the list covers the day.
      - name: ECCO Today Peak Import Rate
        unique_id: ecco_today_peak_import_rate
        availability: >-
          {%- set st = state_attr('sensor.ecco_today_import_rates', 'stats') -%}
          {{ st is mapping and st['price_max'] is number }}
        unit_of_measurement: p/kWh
        state_class: measurement
        state: >-
          {%- set st = state_attr('sensor.ecco_today_import_rates', 'stats') -%}
          {{ st['price_max'] if st is mapping else none }}
        attributes:
          coverage: >-
            {%- set st = state_attr('sensor.ecco_today_import_rates', 'stats') -%}
            {{ st['coverage'] if st is mapping else 'none' }}
      - name: ECCO Import Export Spread
        unique_id: ecco_import_export_spread
        availability: >-
          {{ is_number(states('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_rate')) and is_number(states('sensor.octopus_energy_electricity_your_meter_serial_your_export_mpan_export_current_rate')) }}
        unit_of_measurement: p/kWh
        state_class: measurement
        state: >-
          {%- set i = states('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_rate') | float(0) * 100 -%}
          {%- set e = states('sensor.octopus_energy_electricity_your_meter_serial_your_export_mpan_export_current_rate') | float(0) * 100 -%}
          {{ (i - e) | round(4) }}
      - name: ECCO Cheap Energy Delivered Cost
        unique_id: ecco_cheap_energy_delivered_cost
        availability: >-
          {%- set st = state_attr('sensor.ecco_today_import_rates', 'stats') -%}
          {{ st is mapping and st['price_min'] is number and is_number(states('input_number.ecco_round_trip_efficiency')) }}
        unit_of_measurement: p/kWh
        state_class: measurement
        state: >-
          {%- set st = state_attr('sensor.ecco_today_import_rates', 'stats') -%}
          {%- set cheap = st['price_min'] | float(0) -%}
          {%- set eff = states('input_number.ecco_round_trip_efficiency') | float(90) / 100 -%}
          {{ (cheap / eff if eff > 0 else 0) | round(4) }}
      - name: ECCO Peak Avoidance Margin
        unique_id: ecco_peak_avoidance_margin
        availability: >-
          {%- set st = state_attr('sensor.ecco_today_import_rates', 'stats') -%}
          {{ st is mapping and st['price_min'] is number and st['price_max'] is number and is_number(states('input_number.ecco_round_trip_efficiency')) }}
        unit_of_measurement: p/kWh
        state_class: measurement
        state: >-
          {%- set st = state_attr('sensor.ecco_today_import_rates', 'stats') -%}
          {%- set cheap = st['price_min'] | float(0) -%}
          {%- set peak = st['price_max'] | float(0) -%}
          {%- set eff = states('input_number.ecco_round_trip_efficiency') | float(90) / 100 -%}
          {%- set delivered = cheap / eff if eff > 0 else 0 -%}
          {{ (peak - delivered) | round(4) }}
      # Cheap at or below today's cheapest rate (+0.01 p), Peak at or above today's dearest (-0.01 p), Standard between; Unknown when
      # the current rate or the whole day's list is not there.
      - name: ECCO Tariff Band
        unique_id: ecco_tariff_band
        state: >-
          {%- set st = state_attr('sensor.ecco_today_import_rates', 'stats') -%}
          {%- set c = states('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_rate') -%}
          {%- if not is_number(c) or st is not mapping or st['price_min'] is not number or st['price_max'] is not number -%}
            Unknown
          {%- else -%}
            {%- set cv = c | float(0) * 100 -%}
            {%- if cv <= st['price_min'] + 0.01 -%}Cheap{%- elif cv >= st['price_max'] - 0.01 -%}Peak{%- else -%}Standard{%- endif -%}
          {%- endif -%}
      # Tomorrow's import rates. State: how many slots of tomorrow's local day are published. `stats`: coverage (none / partial / full),
      # slots, expected_slots (48, 46 or 50 half-hours; fewer for a coarser tariff are still full when contiguous), covered_hours,
      # first_start, last_end and, only when the whole day is there, price_min and price_max (p/kWh). Unavailable when the integration
      # publishes no list at all, so an unreadable list never hides behind 0 slots.
      - name: ECCO Next Day Import Slots
        unique_id: ecco_next_day_import_slots
        unit_of_measurement: slots
        state_class: measurement
        availability: >-
          {{ state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_day_rates', 'rates') is iterable and state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_day_rates', 'rates') is not string and state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_day_rates', 'rates') is not mapping }}
        state: >-
          {%- set ns = namespace(p=[]) -%}
          {%- set rl = state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_day_rates', 'rates') -%}
          {%- if rl is iterable and rl is not string and rl is not mapping -%}
            {%- for r in rl -%}
              {%- if r is mapping -%}
                {%- set s = as_timestamp(r.get('start'), none) -%}
                {%- set e = as_timestamp(r.get('end'), none) -%}
                {%- set v = r.get('value_inc_vat') | float(none) -%}
                {%- if s is number and e is number and e > s and v is number and v == v -%}{%- set ns.p = ns.p + [[s, e, v]] -%}{%- endif -%}
              {%- endif -%}
            {%- endfor -%}
          {%- endif -%}
          {%- set day0 = now().replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1) -%}
          {%- set t0 = as_timestamp(day0) -%}
          {%- set t1 = as_timestamp(day0 + timedelta(days=1)) -%}
          {%- set c = namespace(cur=t0, n=0, lo=none, hi=none, fs=none, le=none) -%}
          {%- for s, e, v in (ns.p | sort) -%}
            {%- if s < t1 and e > t0 -%}
              {%- set c.n = c.n + 1 -%}
              {%- set c.lo = v if (c.lo is none or v < c.lo) else c.lo -%}
              {%- set c.hi = v if (c.hi is none or v > c.hi) else c.hi -%}
              {%- set c.fs = s if (c.fs is none or s < c.fs) else c.fs -%}
              {%- set c.le = e if (c.le is none or e > c.le) else c.le -%}
              {%- if s <= c.cur + 1 and e > c.cur -%}{%- set c.cur = e -%}{%- endif -%}
            {%- endif -%}
          {%- endfor -%}
          {%- set full = c.n > 0 and c.cur >= t1 - 1 -%}
          {{ c.n }}
        attributes:
          stats: >-
            {%- set ns = namespace(p=[]) -%}
            {%- set rl = state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_day_rates', 'rates') -%}
            {%- if rl is iterable and rl is not string and rl is not mapping -%}
              {%- for r in rl -%}
                {%- if r is mapping -%}
                  {%- set s = as_timestamp(r.get('start'), none) -%}
                  {%- set e = as_timestamp(r.get('end'), none) -%}
                  {%- set v = r.get('value_inc_vat') | float(none) -%}
                  {%- if s is number and e is number and e > s and v is number and v == v -%}{%- set ns.p = ns.p + [[s, e, v]] -%}{%- endif -%}
                {%- endif -%}
              {%- endfor -%}
            {%- endif -%}
            {%- set day0 = now().replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1) -%}
            {%- set t0 = as_timestamp(day0) -%}
            {%- set t1 = as_timestamp(day0 + timedelta(days=1)) -%}
            {%- set c = namespace(cur=t0, n=0, lo=none, hi=none, fs=none, le=none) -%}
            {%- for s, e, v in (ns.p | sort) -%}
              {%- if s < t1 and e > t0 -%}
                {%- set c.n = c.n + 1 -%}
                {%- set c.lo = v if (c.lo is none or v < c.lo) else c.lo -%}
                {%- set c.hi = v if (c.hi is none or v > c.hi) else c.hi -%}
                {%- set c.fs = s if (c.fs is none or s < c.fs) else c.fs -%}
                {%- set c.le = e if (c.le is none or e > c.le) else c.le -%}
                {%- if s <= c.cur + 1 and e > c.cur -%}{%- set c.cur = e -%}{%- endif -%}
              {%- endif -%}
            {%- endfor -%}
            {%- set full = c.n > 0 and c.cur >= t1 - 1 -%}
            {{ {
              'coverage': 'full' if full else ('partial' if c.n > 0 else 'none'),
              'slots': c.n,
              'expected_slots': ((t1 - t0) / 1800) | round(0) | int,
              'covered_hours': (([[c.cur, t1] | min, t0] | max - t0) / 3600) | round(2),
              'first_start': (c.fs | timestamp_local) if c.fs is number else none,
              'last_end': (c.le | timestamp_local) if c.le is number else none,
              'price_min': ((c.lo * 100) | round(4)) if (full and c.lo is number) else none,
              'price_max': ((c.hi * 100) | round(4)) if (full and c.hi is number) else none,
              'tariff_code': state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_day_rates', 'tariff_code')
            } }}
      - name: ECCO Next Day Minimum Import Rate
        unique_id: ecco_next_day_minimum_import_rate
        availability: >-
          {{ state_attr('sensor.ecco_next_day_import_slots', 'stats') is mapping }}
        unit_of_measurement: p/kWh
        state_class: measurement
        state: >-
          {%- set st = state_attr('sensor.ecco_next_day_import_slots', 'stats') -%}
          {{ st['price_min'] if (st is mapping and st['price_min'] is number) else none }}
        attributes:
          coverage: >-
            {%- set st = state_attr('sensor.ecco_next_day_import_slots', 'stats') -%}
            {{ st['coverage'] if st is mapping else 'none' }}
      - name: ECCO Next Day Maximum Import Rate
        unique_id: ecco_next_day_maximum_import_rate
        availability: >-
          {{ state_attr('sensor.ecco_next_day_import_slots', 'stats') is mapping }}
        unit_of_measurement: p/kWh
        state_class: measurement
        state: >-
          {%- set st = state_attr('sensor.ecco_next_day_import_slots', 'stats') -%}
          {{ st['price_max'] if (st is mapping and st['price_max'] is number) else none }}
        attributes:
          coverage: >-
            {%- set st = state_attr('sensor.ecco_next_day_import_slots', 'stats') -%}
            {{ st['coverage'] if st is mapping else 'none' }}
      # Tomorrow's export rates. State: how many slots of tomorrow's local day are published. `stats`: coverage (none / partial / full),
      # slots, expected_slots (48, 46 or 50 half-hours; fewer for a coarser tariff are still full when contiguous), covered_hours,
      # first_start, last_end and, only when the whole day is there, price_min and price_max (p/kWh). Unavailable when the integration
      # publishes no list at all, so an unreadable list never hides behind 0 slots.
      - name: ECCO Next Day Export Slots
        unique_id: ecco_next_day_export_slots
        unit_of_measurement: slots
        state_class: measurement
        availability: >-
          {{ state_attr('event.octopus_energy_electricity_your_meter_serial_your_export_mpan_export_next_day_rates', 'rates') is iterable and state_attr('event.octopus_energy_electricity_your_meter_serial_your_export_mpan_export_next_day_rates', 'rates') is not string and state_attr('event.octopus_energy_electricity_your_meter_serial_your_export_mpan_export_next_day_rates', 'rates') is not mapping }}
        state: >-
          {%- set ns = namespace(p=[]) -%}
          {%- set rl = state_attr('event.octopus_energy_electricity_your_meter_serial_your_export_mpan_export_next_day_rates', 'rates') -%}
          {%- if rl is iterable and rl is not string and rl is not mapping -%}
            {%- for r in rl -%}
              {%- if r is mapping -%}
                {%- set s = as_timestamp(r.get('start'), none) -%}
                {%- set e = as_timestamp(r.get('end'), none) -%}
                {%- set v = r.get('value_inc_vat') | float(none) -%}
                {%- if s is number and e is number and e > s and v is number and v == v -%}{%- set ns.p = ns.p + [[s, e, v]] -%}{%- endif -%}
              {%- endif -%}
            {%- endfor -%}
          {%- endif -%}
          {%- set day0 = now().replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1) -%}
          {%- set t0 = as_timestamp(day0) -%}
          {%- set t1 = as_timestamp(day0 + timedelta(days=1)) -%}
          {%- set c = namespace(cur=t0, n=0, lo=none, hi=none, fs=none, le=none) -%}
          {%- for s, e, v in (ns.p | sort) -%}
            {%- if s < t1 and e > t0 -%}
              {%- set c.n = c.n + 1 -%}
              {%- set c.lo = v if (c.lo is none or v < c.lo) else c.lo -%}
              {%- set c.hi = v if (c.hi is none or v > c.hi) else c.hi -%}
              {%- set c.fs = s if (c.fs is none or s < c.fs) else c.fs -%}
              {%- set c.le = e if (c.le is none or e > c.le) else c.le -%}
              {%- if s <= c.cur + 1 and e > c.cur -%}{%- set c.cur = e -%}{%- endif -%}
            {%- endif -%}
          {%- endfor -%}
          {%- set full = c.n > 0 and c.cur >= t1 - 1 -%}
          {{ c.n }}
        attributes:
          stats: >-
            {%- set ns = namespace(p=[]) -%}
            {%- set rl = state_attr('event.octopus_energy_electricity_your_meter_serial_your_export_mpan_export_next_day_rates', 'rates') -%}
            {%- if rl is iterable and rl is not string and rl is not mapping -%}
              {%- for r in rl -%}
                {%- if r is mapping -%}
                  {%- set s = as_timestamp(r.get('start'), none) -%}
                  {%- set e = as_timestamp(r.get('end'), none) -%}
                  {%- set v = r.get('value_inc_vat') | float(none) -%}
                  {%- if s is number and e is number and e > s and v is number and v == v -%}{%- set ns.p = ns.p + [[s, e, v]] -%}{%- endif -%}
                {%- endif -%}
              {%- endfor -%}
            {%- endif -%}
            {%- set day0 = now().replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1) -%}
            {%- set t0 = as_timestamp(day0) -%}
            {%- set t1 = as_timestamp(day0 + timedelta(days=1)) -%}
            {%- set c = namespace(cur=t0, n=0, lo=none, hi=none, fs=none, le=none) -%}
            {%- for s, e, v in (ns.p | sort) -%}
              {%- if s < t1 and e > t0 -%}
                {%- set c.n = c.n + 1 -%}
                {%- set c.lo = v if (c.lo is none or v < c.lo) else c.lo -%}
                {%- set c.hi = v if (c.hi is none or v > c.hi) else c.hi -%}
                {%- set c.fs = s if (c.fs is none or s < c.fs) else c.fs -%}
                {%- set c.le = e if (c.le is none or e > c.le) else c.le -%}
                {%- if s <= c.cur + 1 and e > c.cur -%}{%- set c.cur = e -%}{%- endif -%}
              {%- endif -%}
            {%- endfor -%}
            {%- set full = c.n > 0 and c.cur >= t1 - 1 -%}
            {{ {
              'coverage': 'full' if full else ('partial' if c.n > 0 else 'none'),
              'slots': c.n,
              'expected_slots': ((t1 - t0) / 1800) | round(0) | int,
              'covered_hours': (([[c.cur, t1] | min, t0] | max - t0) / 3600) | round(2),
              'first_start': (c.fs | timestamp_local) if c.fs is number else none,
              'last_end': (c.le | timestamp_local) if c.le is number else none,
              'price_min': ((c.lo * 100) | round(4)) if (full and c.lo is number) else none,
              'price_max': ((c.hi * 100) | round(4)) if (full and c.hi is number) else none,
              'tariff_code': state_attr('event.octopus_energy_electricity_your_meter_serial_your_export_mpan_export_next_day_rates', 'tariff_code')
            } }}
      - name: ECCO Next Day Minimum Export Rate
        unique_id: ecco_next_day_minimum_export_rate
        availability: >-
          {{ state_attr('sensor.ecco_next_day_export_slots', 'stats') is mapping }}
        unit_of_measurement: p/kWh
        state_class: measurement
        state: >-
          {%- set st = state_attr('sensor.ecco_next_day_export_slots', 'stats') -%}
          {{ st['price_min'] if (st is mapping and st['price_min'] is number) else none }}
        attributes:
          coverage: >-
            {%- set st = state_attr('sensor.ecco_next_day_export_slots', 'stats') -%}
            {{ st['coverage'] if st is mapping else 'none' }}
      - name: ECCO Next Day Maximum Export Rate
        unique_id: ecco_next_day_maximum_export_rate
        availability: >-
          {{ state_attr('sensor.ecco_next_day_export_slots', 'stats') is mapping }}
        unit_of_measurement: p/kWh
        state_class: measurement
        state: >-
          {%- set st = state_attr('sensor.ecco_next_day_export_slots', 'stats') -%}
          {{ st['price_max'] if (st is mapping and st['price_max'] is number) else none }}
        attributes:
          coverage: >-
            {%- set st = state_attr('sensor.ecco_next_day_export_slots', 'stats') -%}
            {{ st['coverage'] if st is mapping else 'none' }}
      # THE PRICE CONTRACT for the Gentle charge cost (ui5 lane E, read by the charging card). State: `complete` (today's and
      # tomorrow's whole local day are published), `partial` (some rates are published, not all) or `none`. Attributes:
      #   published  every valid slot of today and tomorrow as {s, e, p}: s and e are epoch seconds (UTC), p is p/kWh including VAT
      #   estimated  only while tomorrow is not complete: the same-hours slots of TODAY'S rates, moved one day on, for the slots of
      #              tomorrow that are not published; a charge cost that uses one must say "Estimate, today's rates". Empty when
      #              today's list is not complete, when the tariff code of the two days differs, or when the two days are not equally long
      #   estimate_reason `OK` (estimates may be listed), `NOT_NEEDED` (tomorrow is complete), `TODAY_INCOMPLETE`, `TARIFF_CODE_DIFFERS`,
      #              `DAY_LENGTH_DIFFERS`; estimate_label "Estimate, today's rates" when the reason is `OK`, else empty (show it only
      #              when a slot of `estimated` is actually used)
      #   today_coverage / tomorrow_coverage (none / partial / full), today_slots, tomorrow_slots, tomorrow_expected_slots, unit
      # No rate is ever invented: a half-hour in neither list has no price.
      - name: ECCO Import Rates Ahead
        unique_id: ecco_import_rates_ahead
        icon: mdi:chart-timeline-variant
        availability: >-
          {{ state_attr('sensor.ecco_today_import_rates', 'stats') is mapping or state_attr('sensor.ecco_next_day_import_slots', 'stats') is mapping }}
        state: >-
          {%- set a = state_attr('sensor.ecco_today_import_rates', 'stats') -%}
          {%- set b = state_attr('sensor.ecco_next_day_import_slots', 'stats') -%}
          {%- set ac = a['coverage'] if a is mapping else 'none' -%}
          {%- set bc = b['coverage'] if b is mapping else 'none' -%}
          {{ 'complete' if (ac == 'full' and bc == 'full') else ('partial' if (ac != 'none' or bc != 'none') else 'none') }}
        attributes:
          unit: p/kWh
          published: >-
            {%- set ns = namespace(p=[]) -%}
            {%- set rl = state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_day_rates', 'rates') -%}
            {%- if rl is iterable and rl is not string and rl is not mapping -%}
              {%- for r in rl -%}
                {%- if r is mapping -%}
                  {%- set s = as_timestamp(r.get('start'), none) -%}
                  {%- set e = as_timestamp(r.get('end'), none) -%}
                  {%- set v = r.get('value_inc_vat') | float(none) -%}
                  {%- if s is number and e is number and e > s and v is number and v == v -%}{%- set ns.p = ns.p + [[s, e, v]] -%}{%- endif -%}
                {%- endif -%}
              {%- endfor -%}
            {%- endif -%}
            {%- set rl = state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_day_rates', 'rates') -%}
            {%- if rl is iterable and rl is not string and rl is not mapping -%}
              {%- for r in rl -%}
                {%- if r is mapping -%}
                  {%- set s = as_timestamp(r.get('start'), none) -%}
                  {%- set e = as_timestamp(r.get('end'), none) -%}
                  {%- set v = r.get('value_inc_vat') | float(none) -%}
                  {%- if s is number and e is number and e > s and v is number and v == v -%}{%- set ns.p = ns.p + [[s, e, v]] -%}{%- endif -%}
                {%- endif -%}
              {%- endfor -%}
            {%- endif -%}
            {%- set day0 = now().replace(hour=0, minute=0, second=0, microsecond=0) -%}
            {%- set a0 = as_timestamp(day0) -%}
            {%- set b1 = as_timestamp(day0 + timedelta(days=2)) -%}
            {%- set pub = namespace(l=[]) -%}
            {%- for s, e, v in (ns.p | sort) -%}
              {%- if s < b1 and e > a0 -%}
                {%- set pub.l = pub.l + [{'s': s | round(0) | int, 'e': e | round(0) | int, 'p': ((v * 100) | round(4))}] -%}
              {%- endif -%}
            {%- endfor -%}
            {{ pub.l }}
          estimated: >-
            {%- set ns = namespace(p=[]) -%}
            {%- set rl = state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_day_rates', 'rates') -%}
            {%- if rl is iterable and rl is not string and rl is not mapping -%}
              {%- for r in rl -%}
                {%- if r is mapping -%}
                  {%- set s = as_timestamp(r.get('start'), none) -%}
                  {%- set e = as_timestamp(r.get('end'), none) -%}
                  {%- set v = r.get('value_inc_vat') | float(none) -%}
                  {%- if s is number and e is number and e > s and v is number and v == v -%}{%- set ns.p = ns.p + [[s, e, v]] -%}{%- endif -%}
                {%- endif -%}
              {%- endfor -%}
            {%- endif -%}
            {%- set rl = state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_day_rates', 'rates') -%}
            {%- if rl is iterable and rl is not string and rl is not mapping -%}
              {%- for r in rl -%}
                {%- if r is mapping -%}
                  {%- set s = as_timestamp(r.get('start'), none) -%}
                  {%- set e = as_timestamp(r.get('end'), none) -%}
                  {%- set v = r.get('value_inc_vat') | float(none) -%}
                  {%- if s is number and e is number and e > s and v is number and v == v -%}{%- set ns.p = ns.p + [[s, e, v]] -%}{%- endif -%}
                {%- endif -%}
              {%- endfor -%}
            {%- endif -%}
            {%- set day0 = now().replace(hour=0, minute=0, second=0, microsecond=0) -%}
            {%- set a0 = as_timestamp(day0) -%}
            {%- set b1 = as_timestamp(day0 + timedelta(days=2)) -%}
            {%- set pub = namespace(l=[]) -%}
            {%- for s, e, v in (ns.p | sort) -%}
              {%- if s < b1 and e > a0 -%}
                {%- set pub.l = pub.l + [{'s': s | round(0) | int, 'e': e | round(0) | int, 'p': ((v * 100) | round(4))}] -%}
              {%- endif -%}
            {%- endfor -%}
            {%- set tod = state_attr('sensor.ecco_today_import_rates', 'stats') -%}
            {%- set tom = state_attr('sensor.ecco_next_day_import_slots', 'stats') -%}
            {%- set ca = state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_day_rates', 'tariff_code') -%}
            {%- set cb = state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_day_rates', 'tariff_code') -%}
            {%- set day0 = now().replace(hour=0, minute=0, second=0, microsecond=0) -%}
            {%- set a0 = as_timestamp(day0) -%}
            {%- set a1 = as_timestamp(day0 + timedelta(days=1)) -%}
            {%- set b1 = as_timestamp(day0 + timedelta(days=2)) -%}
            {%- if tom is mapping and tom['coverage'] == 'full' -%}{%- set why = 'NOT_NEEDED' -%}
            {%- elif tod is not mapping or tod['coverage'] != 'full' -%}{%- set why = 'TODAY_INCOMPLETE' -%}
            {%- elif ca is not none and cb is not none and ca != cb -%}{%- set why = 'TARIFF_CODE_DIFFERS' -%}
            {%- elif ((a1 - a0) - (b1 - a1)) | abs > 1 -%}{%- set why = 'DAY_LENGTH_DIFFERS' -%}
            {%- else -%}{%- set why = 'OK' -%}{%- endif -%}
            {%- set est = namespace(l=[]) -%}
            {%- if why == 'OK' -%}
              {%- set have = namespace(s=[]) -%}
              {%- for q in pub.l -%}{%- if q['s'] >= a1 -%}{%- set have.s = have.s + [q['s']] -%}{%- endif -%}{%- endfor -%}
              {%- for q in pub.l -%}
                {%- if q['s'] >= a0 and q['s'] < a1 -%}
                  {%- set ts = (q['s'] - a0 + a1) | round(0) | int -%}
                  {%- if ts not in have.s -%}
                    {%- set est.l = est.l + [{'s': ts, 'e': (q['e'] - a0 + a1) | round(0) | int, 'p': q['p']}] -%}
                  {%- endif -%}
                {%- endif -%}
              {%- endfor -%}
            {%- endif -%}
            {{ est.l }}
          estimate_reason: >-
            {%- set tod = state_attr('sensor.ecco_today_import_rates', 'stats') -%}
            {%- set tom = state_attr('sensor.ecco_next_day_import_slots', 'stats') -%}
            {%- set ca = state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_day_rates', 'tariff_code') -%}
            {%- set cb = state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_day_rates', 'tariff_code') -%}
            {%- set day0 = now().replace(hour=0, minute=0, second=0, microsecond=0) -%}
            {%- set a0 = as_timestamp(day0) -%}
            {%- set a1 = as_timestamp(day0 + timedelta(days=1)) -%}
            {%- set b1 = as_timestamp(day0 + timedelta(days=2)) -%}
            {%- if tom is mapping and tom['coverage'] == 'full' -%}{%- set why = 'NOT_NEEDED' -%}
            {%- elif tod is not mapping or tod['coverage'] != 'full' -%}{%- set why = 'TODAY_INCOMPLETE' -%}
            {%- elif ca is not none and cb is not none and ca != cb -%}{%- set why = 'TARIFF_CODE_DIFFERS' -%}
            {%- elif ((a1 - a0) - (b1 - a1)) | abs > 1 -%}{%- set why = 'DAY_LENGTH_DIFFERS' -%}
            {%- else -%}{%- set why = 'OK' -%}{%- endif -%}
            {{ why }}
          estimate_label: >-
            {%- set tod = state_attr('sensor.ecco_today_import_rates', 'stats') -%}
            {%- set tom = state_attr('sensor.ecco_next_day_import_slots', 'stats') -%}
            {%- set ca = state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_day_rates', 'tariff_code') -%}
            {%- set cb = state_attr('event.octopus_energy_electricity_your_meter_serial_your_import_mpan_next_day_rates', 'tariff_code') -%}
            {%- set day0 = now().replace(hour=0, minute=0, second=0, microsecond=0) -%}
            {%- set a0 = as_timestamp(day0) -%}
            {%- set a1 = as_timestamp(day0 + timedelta(days=1)) -%}
            {%- set b1 = as_timestamp(day0 + timedelta(days=2)) -%}
            {%- if tom is mapping and tom['coverage'] == 'full' -%}{%- set why = 'NOT_NEEDED' -%}
            {%- elif tod is not mapping or tod['coverage'] != 'full' -%}{%- set why = 'TODAY_INCOMPLETE' -%}
            {%- elif ca is not none and cb is not none and ca != cb -%}{%- set why = 'TARIFF_CODE_DIFFERS' -%}
            {%- elif ((a1 - a0) - (b1 - a1)) | abs > 1 -%}{%- set why = 'DAY_LENGTH_DIFFERS' -%}
            {%- else -%}{%- set why = 'OK' -%}{%- endif -%}
            {{ "Estimate, today's rates" if why == 'OK' else '' }}
          today_coverage: >-
            {%- set st = state_attr('sensor.ecco_today_import_rates', 'stats') -%}
            {{ st['coverage'] if st is mapping else 'none' }}
          today_slots: >-
            {%- set st = state_attr('sensor.ecco_today_import_rates', 'stats') -%}
            {{ st['slots'] if st is mapping else 0 }}
          tomorrow_coverage: >-
            {%- set st = state_attr('sensor.ecco_next_day_import_slots', 'stats') -%}
            {{ st['coverage'] if st is mapping else 'none' }}
          tomorrow_slots: >-
            {%- set st = state_attr('sensor.ecco_next_day_import_slots', 'stats') -%}
            {{ st['slots'] if st is mapping else 0 }}
          tomorrow_expected_slots: >-
            {%- set st = state_attr('sensor.ecco_next_day_import_slots', 'stats') -%}
            {{ st['expected_slots'] if st is mapping else 0 }}
  - binary_sensor:
      # On only when tomorrow's import rates cover the WHOLE local day without a gap (23, 24 or 25 hours). The old rule counted at
      # least 46 slots, which a coarser tariff never met and a list with a hole could meet. Off while partly published or unreadable.
      - name: ECCO Next Day Tariff Ready
        unique_id: ecco_next_day_tariff_ready
        state: >-
          {%- set st = state_attr('sensor.ecco_next_day_import_slots', 'stats') -%}
          {{ st is mapping and st['coverage'] == 'full' }}
        attributes:
          slot_count: >-
            {%- set st = state_attr('sensor.ecco_next_day_import_slots', 'stats') -%}
            {{ st['slots'] if st is mapping else 0 }}
          expected_slots: >-
            {%- set st = state_attr('sensor.ecco_next_day_import_slots', 'stats') -%}
            {{ st['expected_slots'] if st is mapping else 0 }}
          coverage: >-
            {%- set st = state_attr('sensor.ecco_next_day_import_slots', 'stats') -%}
            {{ st['coverage'] if st is mapping else 'none' }}
          covered_hours: >-
            {%- set st = state_attr('sensor.ecco_next_day_import_slots', 'stats') -%}
            {{ st['covered_hours'] if st is mapping else 0 }}
          first_start: >-
            {%- set st = state_attr('sensor.ecco_next_day_import_slots', 'stats') -%}
            {{ st['first_start'] if st is mapping else none }}
          last_end: >-
            {%- set st = state_attr('sensor.ecco_next_day_import_slots', 'stats') -%}
            {{ st['last_end'] if st is mapping else none }}
          tariff_code: >-
            {%- set st = state_attr('sensor.ecco_next_day_import_slots', 'stats') -%}
            {{ st['tariff_code'] if st is mapping else none }}
          coverage_text: >-
            {%- set st = state_attr('sensor.ecco_next_day_import_slots', 'stats') -%}
            {%- if st is not mapping -%}Tomorrow's import rates cannot be read
            {%- elif st['coverage'] == 'full' -%}Tomorrow's import rates are published: {{ st['slots'] }} of {{ st['expected_slots'] }} half-hours
            {%- elif st['coverage'] == 'partial' -%}Tomorrow's import rates are only partly published: {{ st['slots'] }} of {{ st['expected_slots'] }} half-hours
            {%- else -%}Tomorrow's import rates are not published yet
            {%- endif -%}
      # On only when tomorrow's export rates cover the WHOLE local day without a gap (23, 24 or 25 hours). The old rule counted at
      # least 46 slots, which a coarser tariff never met and a list with a hole could meet. Off while partly published or unreadable.
      - name: ECCO Next Day Export Tariff Ready
        unique_id: ecco_next_day_export_tariff_ready
        state: >-
          {%- set st = state_attr('sensor.ecco_next_day_export_slots', 'stats') -%}
          {{ st is mapping and st['coverage'] == 'full' }}
        attributes:
          slot_count: >-
            {%- set st = state_attr('sensor.ecco_next_day_export_slots', 'stats') -%}
            {{ st['slots'] if st is mapping else 0 }}
          expected_slots: >-
            {%- set st = state_attr('sensor.ecco_next_day_export_slots', 'stats') -%}
            {{ st['expected_slots'] if st is mapping else 0 }}
          coverage: >-
            {%- set st = state_attr('sensor.ecco_next_day_export_slots', 'stats') -%}
            {{ st['coverage'] if st is mapping else 'none' }}
          covered_hours: >-
            {%- set st = state_attr('sensor.ecco_next_day_export_slots', 'stats') -%}
            {{ st['covered_hours'] if st is mapping else 0 }}
          first_start: >-
            {%- set st = state_attr('sensor.ecco_next_day_export_slots', 'stats') -%}
            {{ st['first_start'] if st is mapping else none }}
          last_end: >-
            {%- set st = state_attr('sensor.ecco_next_day_export_slots', 'stats') -%}
            {{ st['last_end'] if st is mapping else none }}
          tariff_code: >-
            {%- set st = state_attr('sensor.ecco_next_day_export_slots', 'stats') -%}
            {{ st['tariff_code'] if st is mapping else none }}
          coverage_text: >-
            {%- set st = state_attr('sensor.ecco_next_day_export_slots', 'stats') -%}
            {%- if st is not mapping -%}Tomorrow's export rates cannot be read
            {%- elif st['coverage'] == 'full' -%}Tomorrow's export rates are published: {{ st['slots'] }} of {{ st['expected_slots'] }} half-hours
            {%- elif st['coverage'] == 'partial' -%}Tomorrow's export rates are only partly published: {{ st['slots'] }} of {{ st['expected_slots'] }} half-hours
            {%- else -%}Tomorrow's export rates are not published yet
            {%- endif -%}
      - name: ECCO Free Power Now
        unique_id: ecco_free_power_now
        state: >-
          {%- set p = states('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_rate') | float(999) * 100 -%}
          {%- set threshold = states('input_number.ecco_free_power_threshold') | float(0) -%}
          {{ p <= threshold }}
      - name: ECCO Tariff Charge Opportunity
        unique_id: ecco_tariff_charge_opportunity
        state: >-
          {%- set st = state_attr('sensor.ecco_today_import_rates', 'stats') -%}
          {%- set c = states('sensor.octopus_energy_electricity_your_meter_serial_your_import_mpan_current_rate') -%}
          {%- set current = c | float(999) * 100 -%}
          {%- set peak = st['price_max'] | float(0) if (st is mapping and st['price_max'] is number) else none -%}
          {%- set eff = states('input_number.ecco_round_trip_efficiency') | float(90) / 100 -%}
          {%- set minsave = states('input_number.ecco_minimum_saving_threshold') | float(5) -%}
          {%- set wear = states('input_number.ecco_battery_wear_cost') | float(0) -%}
          {%- set delivered = current / eff if eff > 0 else 999 -%}
          {{ is_state('input_boolean.ecco_grid_charging_enabled','on')
             and is_state('input_boolean.ecco_defaults_initialized','on')
             and is_number(c)
             and peak is not none
             and (peak - delivered - wear) >= minsave }}
        attributes:
          note: "Economic opportunity only; solar/load/reserve model not yet included."
""")
PACKAGE_EDITS = (
    (PACKAGE_0_OLD, PACKAGE_0_NEW),
    (PACKAGE_1_OLD, PACKAGE_1_NEW),
    (PACKAGE_2_OLD, PACKAGE_2_NEW),
    (PACKAGE_3_OLD, PACKAGE_3_NEW),
)


def pre_ui5e_package(text: str) -> str:
    """home-assistant/packages/ecco_pro.yaml with exactly ui5e's edits undone (a frozen reverter of chain entry ui5e, PEX): its text as of the entry before."""
    return _revert(text, PACKAGE_EDITS, PACKAGE_REL)


pre_ui5e_package.edits = PACKAGE_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


def add_ui5e_package(text: str) -> str:
    """Applies ui5e's home-assistant/packages/ecco_pro.yaml edits to the earlier text (the round trip)."""
    return _apply(text, PACKAGE_EDITS, PACKAGE_REL)


# ---- (PEX frozen edit) home-assistant/packages/ecco_fallback_status.yaml ---------------------------------------------------
STATUS_REL = "home-assistant/packages/ecco_fallback_status.yaml"
STATUS_0_OLD = _blk(r"""
        unique_id: ecco_readiness_live_match
        state: "{{ is_state('binary_sensor.ecco_clock_dongle_ecco_fallback_live_match', 'on') }}"

input_boolean:
  ecco_safety_show_technical_detail:
    name: "ECCO Safety Show Technical Detail"
""")
STATUS_0_NEW = _blk(r"""
        unique_id: ecco_readiness_live_match
        state: "{{ is_state('binary_sensor.ecco_clock_dongle_ecco_fallback_live_match', 'on') }}"

  # ui5 lane E (L7 C4, owner decision D4): a bounded 20 SECOND DISPLAY HOLD for the profile-mismatch flicker. While the dongle re-reads the inverter configuration
  # (about 5 s of every minute) its freshness test fails closed: sensor.ecco_clock_dongle_ecco_start_inhibit lists PROFILE_MISMATCH and the two readiness inputs
  # (URM_NOT_READY, LIVE_NOT_MATCH) flip, although the live comparison text stays MATCH. A card that shows those for 5 s every minute cries wolf. These six
  # entities let a DISPLAY ignore a failure that has not lasted 20 s, and show it the moment it has:
  #   - three binary sensors (delay_on 20 s) that turn ON only after the failure has been there for 20 s without a break;
  #   - three display twins that copy the raw sensor and leave one token out, unless its binary sensor is ON.
  # DISPLAY ONLY. The raw sensors, the two readiness mirrors above, the readiness gate, the Gentle start checks, the alerts, the firmware and every Geek page keep the
  # raw values; nothing in this block gates, arms or writes anything, and nothing here reads or names a dongle profile entity (they read the two mirrors above and the
  # start-inhibit text). The bound: the dongle treats its configuration as fresh for 90 s, so a real mismatch (it does not clear by itself) is on the display after 20 s,
  # well inside that window plus margin; a failure that comes and goes within 20 s is never shown; a twin whose source is unknown or unavailable is unavailable at once
  # (never held). Only the three tokens named here are ever left out; every other token and every other readiness state passes through unchanged.
  #   the status strip and the Gentle charging page read the twins (ids written by the dashboard builder, lane H); nothing else does.
  - binary_sensor:
      - name: "ECCO Display Profile Mismatch"
        unique_id: ecco_display_profile_mismatch
        delay_on: "00:00:20"
        state: >-
          {%- set raw = states('sensor.ecco_clock_dongle_ecco_start_inhibit') -%}
          {{ 'PROFILE_MISMATCH' in (raw.replace(';', ',').split(',') | map('trim') | list) }}
      - name: "ECCO Display Live Not Match"
        unique_id: ecco_display_live_not_match
        delay_on: "00:00:20"
        state: "{{ not is_state('binary_sensor.ecco_readiness_live_match', 'on') }}"
      - name: "ECCO Display Urm Not Ready"
        unique_id: ecco_display_urm_not_ready
        delay_on: "00:00:20"
        state: "{{ not is_state('binary_sensor.ecco_readiness_urm', 'on') }}"

  - sensor:
      - name: "ECCO Start Inhibit Display"
        unique_id: ecco_start_inhibit_display
        icon: mdi:shield-half-full
        availability: "{{ states('sensor.ecco_clock_dongle_ecco_start_inhibit') not in ['unknown', 'unavailable'] }}"
        state: >-
          {%- set raw = states('sensor.ecco_clock_dongle_ecco_start_inhibit') -%}
          {%- set hold = [] if is_state('binary_sensor.ecco_display_profile_mismatch', 'on') else ['PROFILE_MISMATCH'] -%}
          {%- set keep = raw.replace(';', ',').split(',') | map('trim') | reject('equalto', '') | reject('in', hold) | list -%}
          {{ keep | join(',') if keep | count > 0 else 'NONE' }}
        attributes:
          held: >-
            {%- set raw = states('sensor.ecco_clock_dongle_ecco_start_inhibit') -%}
            {{ 'PROFILE_MISMATCH' if ('PROFILE_MISMATCH' in (raw.replace(';', ',').split(',') | map('trim') | list) and not is_state('binary_sensor.ecco_display_profile_mismatch', 'on')) else '' }}
          source: sensor.ecco_clock_dongle_ecco_start_inhibit
      - name: "ECCO Readiness Gentle Blockers Display"
        unique_id: ecco_readiness_gentle_blockers_display
        icon: mdi:format-list-bulleted
        availability: "{{ states('sensor.ecco_readiness_gentle_blockers') not in ['unknown', 'unavailable'] }}"
        state: >-
          {%- set raw = states('sensor.ecco_readiness_gentle_blockers') -%}
          {%- set hold = (['LIVE_NOT_MATCH'] if not is_state('binary_sensor.ecco_display_live_not_match', 'on') else [])
                         + (['URM_NOT_READY'] if not is_state('binary_sensor.ecco_display_urm_not_ready', 'on') else []) -%}
          {%- set keep = raw.split(',') | map('trim') | reject('equalto', '') | reject('in', hold) | list -%}
          {{ keep | join(',') if keep | count > 0 else 'NONE' }}
        attributes:
          held: >-
            {%- set raw = states('sensor.ecco_readiness_gentle_blockers').split(',') | map('trim') | list -%}
            {%- set hold = (['LIVE_NOT_MATCH'] if not is_state('binary_sensor.ecco_display_live_not_match', 'on') else [])
                           + (['URM_NOT_READY'] if not is_state('binary_sensor.ecco_display_urm_not_ready', 'on') else []) -%}
            {{ raw | select('in', hold) | list | join(',') }}
          explain: "{{ state_attr('sensor.ecco_readiness_gentle_blockers', 'explain') | default('', true) }}"
          source: sensor.ecco_readiness_gentle_blockers
      - name: "ECCO Readiness Gentle Display"
        unique_id: ecco_readiness_gentle_display
        icon: mdi:flash-auto
        availability: "{{ states('sensor.ecco_readiness_gentle') not in ['unknown', 'unavailable'] }}"
        state: >-
          {%- set raw = states('sensor.ecco_readiness_gentle') -%}
          {%- set hold = (['LIVE_NOT_MATCH'] if not is_state('binary_sensor.ecco_display_live_not_match', 'on') else [])
                         + (['URM_NOT_READY'] if not is_state('binary_sensor.ecco_display_urm_not_ready', 'on') else []) -%}
          {%- set ub = state_attr('sensor.ecco_readiness_gentle', 'unattended_blockers') -%}
          {%- set ab = state_attr('sensor.ecco_readiness_gentle', 'attended_blockers') -%}
          {%- if raw != 'NOT_READY' or ub is not string or ab is not string -%}{{ raw }}
          {%- else -%}
            {%- set ul = ub.split(',') | map('trim') | reject('equalto', '') | reject('equalto', 'NONE') | reject('in', hold) | list -%}
            {%- set al = ab.split(',') | map('trim') | reject('equalto', '') | reject('equalto', 'NONE') | reject('in', hold) | list -%}
            {%- if ul | count == 0 -%}UNATTENDED_READY
            {%- elif al | count == 0 -%}ATTENDED_READY
            {%- else -%}NOT_READY{%- endif -%}
          {%- endif -%}
        attributes:
          held: >-
            {%- set ub = state_attr('sensor.ecco_readiness_gentle', 'unattended_blockers') -%}
            {%- set ab = state_attr('sensor.ecco_readiness_gentle', 'attended_blockers') -%}
            {%- set hold = (['LIVE_NOT_MATCH'] if not is_state('binary_sensor.ecco_display_live_not_match', 'on') else [])
                           + (['URM_NOT_READY'] if not is_state('binary_sensor.ecco_display_urm_not_ready', 'on') else []) -%}
            {%- set tokens = ((ub ~ ',' ~ ab) if (ub is string and ab is string) else '').split(',') | map('trim') | unique | list -%}
            {{ tokens | select('in', hold) | list | join(',') }}
          source: sensor.ecco_readiness_gentle

input_boolean:
  ecco_safety_show_technical_detail:
    name: "ECCO Safety Show Technical Detail"
""")
STATUS_EDITS = (
    (STATUS_0_OLD, STATUS_0_NEW),
)


def pre_ui5e_status(text: str) -> str:
    """home-assistant/packages/ecco_fallback_status.yaml with exactly ui5e's edits undone (a frozen reverter of chain entry ui5e, PEX): its text as of the entry before."""
    return _revert(text, STATUS_EDITS, STATUS_REL)


pre_ui5e_status.edits = STATUS_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


def add_ui5e_status(text: str) -> str:
    """Applies ui5e's home-assistant/packages/ecco_fallback_status.yaml edits to the earlier text (the round trip)."""
    return _apply(text, STATUS_EDITS, STATUS_REL)


# ---- (PEX frozen edit) home-assistant/tests/test_ecco_fallback_packages.py -------------------------------------------------
FBTEST_REL = "home-assistant/tests/test_ecco_fallback_packages.py"
FBTEST_0_OLD = _blk(r"""
    # R1 (WP2): the two readiness mirrors (this package is the one place that names the dongle's profile entities; ecco_readiness.yaml reads the mirrors)
    "ecco_readiness_profile_valid": ("binary_sensor", "ECCO Readiness Profile Valid"),
    "ecco_readiness_live_match": ("binary_sensor", "ECCO Readiness Live Match"),
}
check("status package defines exactly the locked unique ids",
      sorted(STATUS_ENT) == sorted(expected_status), str(sorted(STATUS_ENT)))
""")
FBTEST_0_NEW = _blk(r"""
    # R1 (WP2): the two readiness mirrors (this package is the one place that names the dongle's profile entities; ecco_readiness.yaml reads the mirrors)
    "ecco_readiness_profile_valid": ("binary_sensor", "ECCO Readiness Profile Valid"),
    "ecco_readiness_live_match": ("binary_sensor", "ECCO Readiness Live Match"),
    # ui5 lane E (L7 C4): the 20 s display hold of the profile-mismatch flicker (test_ecco_display_hold.py owns its behaviour): three delayed binary sensors and three
    # display twins. They read the two readiness mirrors above and the start-inhibit text, never a dongle profile entity.
    "ecco_display_profile_mismatch": ("binary_sensor", "ECCO Display Profile Mismatch"),
    "ecco_display_live_not_match": ("binary_sensor", "ECCO Display Live Not Match"),
    "ecco_display_urm_not_ready": ("binary_sensor", "ECCO Display Urm Not Ready"),
    "ecco_start_inhibit_display": ("sensor", "ECCO Start Inhibit Display"),
    "ecco_readiness_gentle_blockers_display": ("sensor", "ECCO Readiness Gentle Blockers Display"),
    "ecco_readiness_gentle_display": ("sensor", "ECCO Readiness Gentle Display"),
}
check("status package defines exactly the locked unique ids",
      sorted(STATUS_ENT) == sorted(expected_status), str(sorted(STATUS_ENT)))
""")
FBTEST_EDITS = (
    (FBTEST_0_OLD, FBTEST_0_NEW),
)


def pre_ui5e_fbtest(text: str) -> str:
    """home-assistant/tests/test_ecco_fallback_packages.py with exactly ui5e's edits undone (a frozen reverter of chain entry ui5e, PEX): its text as of the entry before."""
    return _revert(text, FBTEST_EDITS, FBTEST_REL)


pre_ui5e_fbtest.edits = FBTEST_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


def add_ui5e_fbtest(text: str) -> str:
    """Applies ui5e's home-assistant/tests/test_ecco_fallback_packages.py edits to the earlier text (the round trip)."""
    return _apply(text, FBTEST_EDITS, FBTEST_REL)


# ---- (PEX frozen edit) home-assistant/tests/test_ecco_shadow_check_ux.py ---------------------------------------------------
SHTEST_REL = "home-assistant/tests/test_ecco_shadow_check_ux.py"
SHTEST_0_OLD = _blk(r"""
      set(STATUS_ENT) == {"ecco_supervision_status", "ecco_fallback_status_code", "ecco_fallback_status", "ecco_shadow_check",
                          "ecco_fallback_save_available", "ecco_fallback_replace_corrupt_available",
                          "ecco_fallback_invalidate_available", "ecco_shadow_episode_open", "ecco_fallback_generation_high_water",
                          "ecco_readiness_profile_valid", "ecco_readiness_live_match"}   # CHANGED DELIBERATELY (R1, WP2): the two readiness mirrors are defined here too
      and SHADOW["_platform"] == "sensor" and STATUS_ENT["ecco_shadow_episode_open"]["_platform"] == "binary_sensor")
check("the new entities are state-based (no trigger block, no `this`, no `trigger`)",
      not SHADOW["_triggers"] and not STATUS_ENT["ecco_shadow_episode_open"]["_triggers"]
""")
SHTEST_0_NEW = _blk(r"""
      set(STATUS_ENT) == {"ecco_supervision_status", "ecco_fallback_status_code", "ecco_fallback_status", "ecco_shadow_check",
                          "ecco_fallback_save_available", "ecco_fallback_replace_corrupt_available",
                          "ecco_fallback_invalidate_available", "ecco_shadow_episode_open", "ecco_fallback_generation_high_water",
                          "ecco_readiness_profile_valid", "ecco_readiness_live_match",   # CHANGED DELIBERATELY (R1, WP2): the two readiness mirrors are defined here too
                          # CHANGED DELIBERATELY (ui5 lane E, L7 C4): the 20 s display hold of the profile-mismatch flicker (test_ecco_display_hold.py owns its behaviour)
                          "ecco_display_profile_mismatch", "ecco_display_live_not_match", "ecco_display_urm_not_ready",
                          "ecco_start_inhibit_display", "ecco_readiness_gentle_blockers_display", "ecco_readiness_gentle_display"}
      and SHADOW["_platform"] == "sensor" and STATUS_ENT["ecco_shadow_episode_open"]["_platform"] == "binary_sensor")
check("the new entities are state-based (no trigger block, no `this`, no `trigger`)",
      not SHADOW["_triggers"] and not STATUS_ENT["ecco_shadow_episode_open"]["_triggers"]
""")
SHTEST_EDITS = (
    (SHTEST_0_OLD, SHTEST_0_NEW),
)


def pre_ui5e_shtest(text: str) -> str:
    """home-assistant/tests/test_ecco_shadow_check_ux.py with exactly ui5e's edits undone (a frozen reverter of chain entry ui5e, PEX): its text as of the entry before."""
    return _revert(text, SHTEST_EDITS, SHTEST_REL)


pre_ui5e_shtest.edits = SHTEST_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


def add_ui5e_shtest(text: str) -> str:
    """Applies ui5e's home-assistant/tests/test_ecco_shadow_check_ux.py edits to the earlier text (the round trip)."""
    return _apply(text, SHTEST_EDITS, SHTEST_REL)


# Every frozen file ui5e edits, with its reverter (the chain entry's frozen_reverts).
FROZEN_REVERTERS = {
    PACKAGE_REL: pre_ui5e_package,
    STATUS_REL: pre_ui5e_status,
    FBTEST_REL: pre_ui5e_fbtest,
    SHTEST_REL: pre_ui5e_shtest,
}
