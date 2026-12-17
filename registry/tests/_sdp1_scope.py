"""sdp1 (SmartDeye parity, WP4: the legacy inventory package, the canonical parity telemetry and the InfluxDB include plan; read only, offline, nothing installed).
ADDED: the legacy inventory package (home-assistant/packages/ecco_legacy_inventory.yaml), the SmartDeye inventory tool (tools/smartdeye_inventory.py) with its suite,
the package's simulator and suite, the canonical parity telemetry suite, the InfluxDB v1.4 options file and include plan with their suite, and this module. CHAIN-PINNED
edit: the deployment manifest (one stanza with its comment block). FROZEN edit (PEX): home-assistant/packages/ecco_canonical_telemetry.yaml gains ONE block at its end
(forty-six template sensors: battery, the four PV strings, grid voltage / frequency / current, inverter power and temperatures, the fault and warning text, the twelve energy
counters, and the inverter output per phase, the load port and the generator port; every one an alias of ONE raw dongle entity, unavailable when the raw entity is not a finite number, no moving time, no write); everything before the block is
byte for byte the file as hd1 left it (the pre-sdp1 state, sha256 pinned by home-assistant/tests/test_ecco_canonical_parity_telemetry.py). ZERO firmware, registry data,
Intelligence, ecco_core or VERSION.yaml byte; ZERO Modbus operation; neither package writes anything.

Same technique as the earlier post-export scope modules: every verbatim edit is held HERE as an exact (before, after) pair, generated from the real diff and round-trip
checked; each reverter raises unless each of its edits is present exactly once. The post-export chain entry `sdp1` (registry/tests/_scope_chain.py POST_EXPORT_ENTRIES;
registry/tests/_pex.py) carries them; its fingerprint is sealed with _pex.sealed and must be sealed again if another entry merges first (the integrator re-links and
re-seals in merge order), and its manifest checkpoint recomputed if that entry edits the manifest.

This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

import hashlib

ID = 'sdp1'

ADDED_FILES = frozenset({
    'home-assistant/packages/ecco_legacy_inventory.yaml',
    'home-assistant/tests/_legacy_inventory_sim.py',
    'home-assistant/tests/test_ecco_legacy_inventory.py',
    'home-assistant/tests/test_ecco_canonical_parity_telemetry.py',
    'influxdb/ecco_influxdb_options_v1_4.yaml',
    'influxdb/legacy_include_plan.yaml',
    'influxdb/tests/test_legacy_include_plan.py',
    'registry/tests/_sdp1_scope.py',
    'tools/smartdeye_inventory.py',
    'tools/tests/test_smartdeye_inventory.py',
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


# ---- (chain-pinned edit) deployment/ha-manifest.yaml -------------------------------------------------------------
MANIFEST_REL = 'deployment/ha-manifest.yaml'
MANIFEST_EDITS = (
    (_blk(r"""


dashboard:
"""),
     _blk(r"""


  # Legacy inventory - sdp1 (READ-ONLY; NOT installed, NOT LIVE-PROVEN). The stage inputs of the legacy-writer readiness (WP4): three template binary sensors (writers disabled, SmartDeye silent for 24 hours, integration absent), the inventory status, the model they are built from, the owner's one-time statement that SmartDeye is physically disconnected (a restored helper, no initial value) and the helper that holds the one-line result of the read-only inventory (tools/smartdeye_inventory.py). It reads Home Assistant's own state machine only; a stage input is off or unavailable whenever the facts cannot be read, and a record that is missing, incomplete or older than 30 days keeps stages 1 and 3 off. It writes nothing: no service, no automation, no script. Install = copy the file, check the configuration and RELOAD three domains (Developer tools, YAML): Template entities, Input booleans and Input texts; no restart, which is why restart_required is false here. Rollback = delete the file and reload.
  - source: home-assistant/packages/ecco_legacy_inventory.yaml
    destination: /config/packages/ecco_legacy_inventory.yaml
    method: ssh_file_copy
    restart_required: false


dashboard:
""")),
)


def pre_sdp1_manifest(text: str) -> str:
    """deployment/ha-manifest.yaml with exactly sdp1's edit undone (a reverter of chain entry sdp1, PEX): its text as of the entry before."""
    return _revert(text, MANIFEST_EDITS, MANIFEST_REL)


pre_sdp1_manifest.edits = MANIFEST_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


def add_sdp1_manifest(text: str) -> str:
    """Applies sdp1's edit to deployment/ha-manifest.yaml as of the entry before (the round trip)."""
    return _apply(text, MANIFEST_EDITS, MANIFEST_REL)


# The chain-pinned file this entry edits, with its reverter (the chain entry's reverts).
PINNED_REVERTERS = {
    MANIFEST_REL: pre_sdp1_manifest,
}

# ---- (PEX frozen edit) home-assistant/packages/ecco_canonical_telemetry.yaml ------------------------------------------------
CANONICAL_REL = 'home-assistant/packages/ecco_canonical_telemetry.yaml'
CANONICAL_EDITS = (
    (_blk(r"""
          note: "Sourced from the external CT clamp reading, not the inverter's own internal grid-power register (sensor.ecco_clock_dongle_ecco_grid_load), matching existing dashboard/intelligence practice."
          refreshed_at: "{{ now().isoformat() }}"
"""),
     _blk(r"""
          note: "Sourced from the external CT clamp reading, not the inverter's own internal grid-power register (sensor.ecco_clock_dongle_ecco_grid_load), matching existing dashboard/intelligence practice."
          refreshed_at: "{{ now().isoformat() }}"

  # ---- WP4 (sdp1): SmartDeye parity telemetry, READ ONLY -------------------------------------------------------------------------------
  # The raw dongle entities that SmartDeye also showed (battery, the four PV strings, grid voltage / frequency / current, inverter output and
  # temperatures, the inverter's fault and warning words, the twelve daily and lifetime energy counters; and the inverter output per phase, the load
  # port and the generator port) under stable, hardware-independent names, following the same pattern as the aliases above: an alias of ONE raw
  # entity, unavailable (never a guessed zero) when the raw entity is unknown, unavailable or not a finite number, no moving time in an attribute, no
  # service, no write, no register operation. Raw entities stay the source of truth. The twelve energy counters carry state_class total_increasing so
  # Home Assistant keeps long-term statistics for them (the upgraded Power Flow chart and the Energy dashboard read those). The last sixteen sensors
  # (inverter output per phase, load port, generator port) go beyond the thirty ids of the integration contract: SmartDeye parity for the full register view.
  #
  # SIGN CONVENTION (CODE-DERIVED, registers 190 and 191): battery power and battery current are POSITIVE WHILE DISCHARGING and negative while
  # charging, exactly as the raw entities and the Energy Flow card; the aliases do not invert them (a consumer may swap the raw entity for the
  # alias and see the same numbers). The fault and warning words are the inverter's raw bit words; the vendor code table is not in this repository,
  # so the text lists WHICH bits are set (register and bit) and never invents a code name.
  - sensor:
      - name: ECCO Battery Voltage
        unique_id: ecco_battery_voltage
        unit_of_measurement: "V"
        device_class: voltage
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_battery_voltage') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_battery_voltage') | float(0) | round(2) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_battery_voltage
      - name: ECCO Battery Current
        unique_id: ecco_battery_current
        unit_of_measurement: "A"
        device_class: current
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_battery_output_current') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_battery_output_current') | float(0) | round(2) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_battery_output_current
          sign_convention: "Positive = discharging, negative = charging (the ECCO convention; the raw entity is not inverted)"
      - name: ECCO Battery Power
        unique_id: ecco_battery_power
        unit_of_measurement: "W"
        device_class: power
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_battery_output_power') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_battery_output_power') | float(0) | round(0) | int }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_battery_output_power
          sign_convention: "Positive = discharging, negative = charging (the ECCO convention; the raw entity is not inverted)"
      - name: ECCO Battery Temperature
        unique_id: ecco_battery_temperature
        unit_of_measurement: "\u00B0C"
        device_class: temperature
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_battery_temperature') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_battery_temperature') | float(0) | round(1) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_battery_temperature
      - name: ECCO PV1 Power
        unique_id: ecco_pv1_power
        unit_of_measurement: "W"
        device_class: power
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_pv1_power') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_pv1_power') | float(0) | round(0) | int }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_pv1_power
          note: "PV string 1 (the combined PV power is sensor.ecco_pv_power)."
      - name: ECCO PV2 Power
        unique_id: ecco_pv2_power
        unit_of_measurement: "W"
        device_class: power
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_pv2_power') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_pv2_power') | float(0) | round(0) | int }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_pv2_power
          note: "PV string 2."
      - name: ECCO PV3 Power
        unique_id: ecco_pv3_power
        unit_of_measurement: "W"
        device_class: power
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_pv3_power') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_pv3_power') | float(0) | round(0) | int }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_pv3_power
          note: "PV string 3."
      - name: ECCO PV4 Power
        unique_id: ecco_pv4_power
        unit_of_measurement: "W"
        device_class: power
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_pv4_power') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_pv4_power') | float(0) | round(0) | int }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_pv4_power
          note: "PV string 4."
      - name: ECCO Grid Voltage L1
        unique_id: ecco_grid_voltage_l1
        unit_of_measurement: "V"
        device_class: voltage
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_grid_voltage_l1') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_grid_voltage_l1') | float(0) | round(1) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_grid_voltage_l1
      - name: ECCO Grid Voltage L2
        unique_id: ecco_grid_voltage_l2
        unit_of_measurement: "V"
        device_class: voltage
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_grid_voltage_l2') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_grid_voltage_l2') | float(0) | round(1) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_grid_voltage_l2
      - name: ECCO Grid Frequency
        unique_id: ecco_grid_frequency
        unit_of_measurement: "Hz"
        device_class: frequency
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_grid_frequency') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_grid_frequency') | float(0) | round(2) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_grid_frequency
      - name: ECCO Grid Current L1
        unique_id: ecco_grid_current_l1
        unit_of_measurement: "A"
        device_class: current
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_grid_current_l1') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_grid_current_l1') | float(0) | round(2) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_grid_current_l1
          note: "The inverter's own measurement of the grid port, not the external CT clamp."
      - name: ECCO Grid Current L2
        unique_id: ecco_grid_current_l2
        unit_of_measurement: "A"
        device_class: current
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_grid_current_l2') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_grid_current_l2') | float(0) | round(2) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_grid_current_l2
          note: "The inverter's own measurement of the grid port, not the external CT clamp."
      - name: ECCO Inverter Power
        unique_id: ecco_inverter_power
        unit_of_measurement: "W"
        device_class: power
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_inverter_output_power') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_inverter_output_power') | float(0) | round(0) | int }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_inverter_output_power
          note: "Inverter AC output power (positive = supplying AC, negative = charging from AC)."
      - name: ECCO Inverter Temperature DC
        unique_id: ecco_inverter_temperature_dc
        unit_of_measurement: "\u00B0C"
        device_class: temperature
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_temperature_dc_transformer') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_temperature_dc_transformer') | float(0) | round(1) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_temperature_dc_transformer
          note: "DC transformer temperature."
      - name: ECCO Inverter Temperature AC
        unique_id: ecco_inverter_temperature_ac
        unit_of_measurement: "\u00B0C"
        device_class: temperature
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_temperature_ac_transformer') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_temperature_ac_transformer') | float(0) | round(1) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_temperature_ac_transformer
          note: "AC transformer temperature."
      - name: ECCO Inverter Fault Text
        unique_id: ecco_inverter_fault_text
        availability: >-
          {%- set raw = states('sensor.ecco_clock_dongle_ecco_inverter_fault') | upper | trim -%}
          {%- set ns = namespace(ok=(raw | length == 16)) -%}
          {%- for c in raw -%}
            {%- if c not in '0123456789ABCDEF' -%}{%- set ns.ok = false -%}{%- endif -%}
          {%- endfor -%}
          {{ ns.ok }}
        state: >-
          {%- set raw = states('sensor.ecco_clock_dongle_ecco_inverter_fault') | upper | trim -%}
          {%- set ns = namespace(bits=[]) -%}
          {%- for i in range(raw | length // 4) -%}
            {%- set word = raw[i * 4:i * 4 + 4] -%}
            {%- for k in range(4) -%}
              {%- set nib = '0123456789ABCDEF'.index(word[3 - k]) -%}
              {%- for b in range(4) -%}
                {%- if (nib // (2 ** b)) % 2 == 1 -%}
                  {%- set ns.bits = ns.bits + ['r' ~ (103 + i) ~ ':b' ~ (k * 4 + b)] -%}
                {%- endif -%}
              {%- endfor -%}
            {%- endfor -%}
          {%- endfor -%}
          {%- if ns.bits | count == 0 -%}No fault{%- else -%}Fault bits set: {{ ns.bits[:12] | join(', ') }}{{ ' (+' ~ (ns.bits | count - 12) ~ ' more)' if ns.bits | count > 12 else '' }}{%- endif -%}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_inverter_fault
          raw: "{{ states('sensor.ecco_clock_dongle_ecco_inverter_fault') | upper | trim }}"
          note: "The inverter's fault word as 4 registers (103-106); the text names the set bits (register and bit, bit 0 is the least significant bit of the register), at most twelve of them. The vendor code table is not in this repository, so no code name is guessed."
      - name: ECCO Inverter Warning Text
        unique_id: ecco_inverter_warning_text
        availability: >-
          {%- set raw = states('sensor.ecco_clock_dongle_ecco_inverter_warning') | upper | trim -%}
          {%- set ns = namespace(ok=(raw | length == 8)) -%}
          {%- for c in raw -%}
            {%- if c not in '0123456789ABCDEF' -%}{%- set ns.ok = false -%}{%- endif -%}
          {%- endfor -%}
          {{ ns.ok }}
        state: >-
          {%- set raw = states('sensor.ecco_clock_dongle_ecco_inverter_warning') | upper | trim -%}
          {%- set ns = namespace(bits=[]) -%}
          {%- for i in range(raw | length // 4) -%}
            {%- set word = raw[i * 4:i * 4 + 4] -%}
            {%- for k in range(4) -%}
              {%- set nib = '0123456789ABCDEF'.index(word[3 - k]) -%}
              {%- for b in range(4) -%}
                {%- if (nib // (2 ** b)) % 2 == 1 -%}
                  {%- set ns.bits = ns.bits + ['r' ~ (101 + i) ~ ':b' ~ (k * 4 + b)] -%}
                {%- endif -%}
              {%- endfor -%}
            {%- endfor -%}
          {%- endfor -%}
          {%- if ns.bits | count == 0 -%}No warning{%- else -%}Warning bits set: {{ ns.bits[:12] | join(', ') }}{{ ' (+' ~ (ns.bits | count - 12) ~ ' more)' if ns.bits | count > 12 else '' }}{%- endif -%}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_inverter_warning
          raw: "{{ states('sensor.ecco_clock_dongle_ecco_inverter_warning') | upper | trim }}"
          note: "The inverter's warning word as 2 registers (101-102); the text names the set bits (register and bit, bit 0 is the least significant bit of the register), at most twelve of them. The vendor code table is not in this repository, so no code name is guessed."
      - name: ECCO Energy PV Today
        unique_id: ecco_energy_pv_today
        unit_of_measurement: kWh
        device_class: energy
        state_class: total_increasing
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_day_pv_energy') | float(none) -%}
          {{ v is number and v == v and v >= 0 and v < 100000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_day_pv_energy') | float(0) | round(1) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_day_pv_energy
          note: "Daily counter (PV generation): the inverter's own day counter, back to zero at the inverter's midnight; total_increasing, so a fall is a new day for the statistics."
      - name: ECCO Energy PV Total
        unique_id: ecco_energy_pv_total
        unit_of_measurement: kWh
        device_class: energy
        state_class: total_increasing
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_total_pv_energy') | float(none) -%}
          {{ v is number and v == v and v >= 0 and v < 100000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_total_pv_energy') | float(0) | round(1) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_total_pv_energy
          note: "Lifetime counter (PV generation): the inverter's own total, only rising."
      - name: ECCO Energy Load Today
        unique_id: ecco_energy_load_today
        unit_of_measurement: kWh
        device_class: energy
        state_class: total_increasing
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_day_load_energy') | float(none) -%}
          {{ v is number and v == v and v >= 0 and v < 100000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_day_load_energy') | float(0) | round(1) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_day_load_energy
          note: "Daily counter (house consumption): the inverter's own day counter, back to zero at the inverter's midnight; total_increasing, so a fall is a new day for the statistics."
      - name: ECCO Energy Load Total
        unique_id: ecco_energy_load_total
        unit_of_measurement: kWh
        device_class: energy
        state_class: total_increasing
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_total_load_energy') | float(none) -%}
          {{ v is number and v == v and v >= 0 and v < 100000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_total_load_energy') | float(0) | round(1) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_total_load_energy
          note: "Lifetime counter (house consumption): the inverter's own total, only rising."
      - name: ECCO Energy Battery Charge Today
        unique_id: ecco_energy_battery_charge_today
        unit_of_measurement: kWh
        device_class: energy
        state_class: total_increasing
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_day_battery_charge') | float(none) -%}
          {{ v is number and v == v and v >= 0 and v < 100000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_day_battery_charge') | float(0) | round(1) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_day_battery_charge
          note: "Daily counter (battery charge): the inverter's own day counter, back to zero at the inverter's midnight; total_increasing, so a fall is a new day for the statistics."
      - name: ECCO Energy Battery Charge Total
        unique_id: ecco_energy_battery_charge_total
        unit_of_measurement: kWh
        device_class: energy
        state_class: total_increasing
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_total_battery_charge') | float(none) -%}
          {{ v is number and v == v and v >= 0 and v < 100000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_total_battery_charge') | float(0) | round(1) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_total_battery_charge
          note: "Lifetime counter (battery charge): the inverter's own total, only rising."
      - name: ECCO Energy Battery Discharge Today
        unique_id: ecco_energy_battery_discharge_today
        unit_of_measurement: kWh
        device_class: energy
        state_class: total_increasing
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_day_battery_discharge') | float(none) -%}
          {{ v is number and v == v and v >= 0 and v < 100000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_day_battery_discharge') | float(0) | round(1) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_day_battery_discharge
          note: "Daily counter (battery discharge): the inverter's own day counter, back to zero at the inverter's midnight; total_increasing, so a fall is a new day for the statistics."
      - name: ECCO Energy Battery Discharge Total
        unique_id: ecco_energy_battery_discharge_total
        unit_of_measurement: kWh
        device_class: energy
        state_class: total_increasing
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_total_battery_discharge') | float(none) -%}
          {{ v is number and v == v and v >= 0 and v < 100000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_total_battery_discharge') | float(0) | round(1) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_total_battery_discharge
          note: "Lifetime counter (battery discharge): the inverter's own total, only rising."
      - name: ECCO Energy Grid Import Today
        unique_id: ecco_energy_grid_import_today
        unit_of_measurement: kWh
        device_class: energy
        state_class: total_increasing
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_day_grid_import') | float(none) -%}
          {{ v is number and v == v and v >= 0 and v < 100000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_day_grid_import') | float(0) | round(1) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_day_grid_import
          note: "Daily counter (grid import): the inverter's own day counter, back to zero at the inverter's midnight; total_increasing, so a fall is a new day for the statistics."
      - name: ECCO Energy Grid Import Total
        unique_id: ecco_energy_grid_import_total
        unit_of_measurement: kWh
        device_class: energy
        state_class: total_increasing
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_total_grid_import') | float(none) -%}
          {{ v is number and v == v and v >= 0 and v < 100000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_total_grid_import') | float(0) | round(1) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_total_grid_import
          note: "Lifetime counter (grid import): the inverter's own total, only rising."
      - name: ECCO Energy Grid Export Today
        unique_id: ecco_energy_grid_export_today
        unit_of_measurement: kWh
        device_class: energy
        state_class: total_increasing
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_day_grid_export') | float(none) -%}
          {{ v is number and v == v and v >= 0 and v < 100000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_day_grid_export') | float(0) | round(1) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_day_grid_export
          note: "Daily counter (grid export): the inverter's own day counter, back to zero at the inverter's midnight; total_increasing, so a fall is a new day for the statistics."
      - name: ECCO Energy Grid Export Total
        unique_id: ecco_energy_grid_export_total
        unit_of_measurement: kWh
        device_class: energy
        state_class: total_increasing
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_total_grid_export') | float(none) -%}
          {{ v is number and v == v and v >= 0 and v < 100000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_total_grid_export') | float(0) | round(1) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_total_grid_export
          note: "Lifetime counter (grid export): the inverter's own total, only rising."
      # BI-1 (round 2): the remaining SmartDeye telemetry (inverter output per phase, the load port, the generator port); extras beyond the contract list, same pattern
      - name: ECCO Inverter Voltage L1
        unique_id: ecco_inverter_voltage_l1
        unit_of_measurement: "V"
        device_class: voltage
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_inverter_output_voltage_l1') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_inverter_output_voltage_l1') | float(0) | round(1) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_inverter_output_voltage_l1
          note: "Inverter AC output voltage, phase L1."
      - name: ECCO Inverter Voltage L2
        unique_id: ecco_inverter_voltage_l2
        unit_of_measurement: "V"
        device_class: voltage
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_inverter_output_voltage_l2') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_inverter_output_voltage_l2') | float(0) | round(1) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_inverter_output_voltage_l2
          note: "Inverter AC output voltage, phase L2."
      - name: ECCO Inverter Voltage L1 L2
        unique_id: ecco_inverter_voltage_l1_l2
        unit_of_measurement: "V"
        device_class: voltage
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_inverter_output_voltage_l1_l2') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_inverter_output_voltage_l1_l2') | float(0) | round(1) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_inverter_output_voltage_l1_l2
          note: "Inverter AC output voltage, line to line (L1 to L2)."
      - name: ECCO Inverter Current L1
        unique_id: ecco_inverter_current_l1
        unit_of_measurement: "A"
        device_class: current
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_inverter_output_current_l1') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_inverter_output_current_l1') | float(0) | round(2) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_inverter_output_current_l1
          note: "Inverter AC output current, phase L1."
      - name: ECCO Inverter Current L2
        unique_id: ecco_inverter_current_l2
        unit_of_measurement: "A"
        device_class: current
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_inverter_output_current_l2') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_inverter_output_current_l2') | float(0) | round(2) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_inverter_output_current_l2
          note: "Inverter AC output current, phase L2."
      - name: ECCO Inverter Power L1
        unique_id: ecco_inverter_power_l1
        unit_of_measurement: "W"
        device_class: power
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_inverter_output_power_l1') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_inverter_output_power_l1') | float(0) | round(0) | int }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_inverter_output_power_l1
          note: "Inverter AC output power, phase L1 (positive = supplying AC, negative = charging from AC)."
      - name: ECCO Inverter Power L2
        unique_id: ecco_inverter_power_l2
        unit_of_measurement: "W"
        device_class: power
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_inverter_output_power_l2') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_inverter_output_power_l2') | float(0) | round(0) | int }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_inverter_output_power_l2
          note: "Inverter AC output power, phase L2 (positive = supplying AC, negative = charging from AC)."
      - name: ECCO Inverter Frequency
        unique_id: ecco_inverter_frequency
        unit_of_measurement: "Hz"
        device_class: frequency
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_inverter_output_frequency') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_inverter_output_frequency') | float(0) | round(2) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_inverter_output_frequency
          note: "Inverter AC output frequency."
      - name: ECCO Load Voltage L1
        unique_id: ecco_load_voltage_l1
        unit_of_measurement: "V"
        device_class: voltage
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_load_voltage_l1') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_load_voltage_l1') | float(0) | round(1) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_load_voltage_l1
          note: "The inverter's own load-port measurement, phase L1."
      - name: ECCO Load Voltage L2
        unique_id: ecco_load_voltage_l2
        unit_of_measurement: "V"
        device_class: voltage
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_load_voltage_l2') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_load_voltage_l2') | float(0) | round(1) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_load_voltage_l2
          note: "The inverter's own load-port measurement, phase L2."
      - name: ECCO Load Current L1
        unique_id: ecco_load_current_l1
        unit_of_measurement: "A"
        device_class: current
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_load_current_l1') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_load_current_l1') | float(0) | round(2) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_load_current_l1
          note: "The inverter's own load-port measurement, phase L1."
      - name: ECCO Load Current L2
        unique_id: ecco_load_current_l2
        unit_of_measurement: "A"
        device_class: current
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_load_current_l2') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_load_current_l2') | float(0) | round(2) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_load_current_l2
          note: "The inverter's own load-port measurement, phase L2."
      - name: ECCO Load Power L1
        unique_id: ecco_load_power_l1
        unit_of_measurement: "W"
        device_class: power
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_load_power_l1') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_load_power_l1') | float(0) | round(0) | int }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_load_power_l1
          note: "The inverter's own load-port measurement, phase L1; the house power ECCO uses is sensor.ecco_house_power (derived, never a guessed zero)."
      - name: ECCO Load Power L2
        unique_id: ecco_load_power_l2
        unit_of_measurement: "W"
        device_class: power
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_load_power_l2') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_load_power_l2') | float(0) | round(0) | int }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_load_power_l2
          note: "The inverter's own load-port measurement, phase L2; the house power ECCO uses is sensor.ecco_house_power (derived, never a guessed zero)."
      - name: ECCO Load Frequency
        unique_id: ecco_load_frequency
        unit_of_measurement: "Hz"
        device_class: frequency
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_load_frequency') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_load_frequency') | float(0) | round(2) }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_load_frequency
          note: "The inverter's own load-port frequency."
      - name: ECCO Generator Power
        unique_id: ecco_generator_power
        unit_of_measurement: "W"
        device_class: power
        state_class: measurement
        availability: >-
          {%- set v = states('sensor.ecco_clock_dongle_ecco_generator_port_power') | float(none) -%}
          {{ v is number and v == v and v | abs < 1000000 }}
        state: >-
          {{ states('sensor.ecco_clock_dongle_ecco_generator_port_power') | float(0) | round(0) | int }}
        attributes:
          source_entity: sensor.ecco_clock_dongle_ecco_generator_port_power
          note: "Power at the generator / AUX port (whatever the port reports; zero or unavailable when nothing is connected)."
""")),
)


def pre_sdp1_canonical(text: str) -> str:
    """home-assistant/packages/ecco_canonical_telemetry.yaml with exactly sdp1's edit undone (a frozen reverter of chain entry sdp1, PEX)."""
    return _revert(text, CANONICAL_EDITS, CANONICAL_REL)


pre_sdp1_canonical.edits = CANONICAL_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


def add_sdp1_canonical(text: str) -> str:
    """Applies sdp1's home-assistant/packages/ecco_canonical_telemetry.yaml edit to the earlier text (the round trip)."""
    return _apply(text, CANONICAL_EDITS, CANONICAL_REL)


FROZEN_REVERTERS = {
    CANONICAL_REL: pre_sdp1_canonical,
}
