"""int2 (the coordinator's integration entry for the v1 release candidate, part B: the merge of the firmware work package WP1). Read only, offline, nothing installed.
FROZEN edits (PEX), each an exact edit made by the integrator and nothing else (no assertion weakened):
registry/tests/test_fallback_ha_contract.py (check [4]: the R1 profile entities FW-040..FW-043 are firmware entities too; Home Assistant's readiness mirror reads FW-043 and the check
derives the id from the firmware instead of refusing it) and registry/tests/test_failback_shadow_evaluator.py (Z11 clause (vii): the schedule gate of WP5 is a DECLARED third writer of the
two schedule result helpers, with the same shadow-token test as the two schedule packages, a stale-declaration check, three negative controls and a positive control).
CHAIN-PINNED edit: the firmware YAML (WP2 contract change request CCR-WP2-1: ONE new read-only template sensor, "Gentle Charge Latched Minimum", the minimum current latched at the lease START,
NaN while no lease is owed; no write, no register, no script, no behaviour change). The T-008 compile of the firmware must be regenerated after this edit (the generated source holds the YAML).
ADDED: this module. ZERO Modbus operation; nothing is installed.

Same technique as the earlier post-export scope modules: every verbatim edit is held HERE as an exact (before, after) pair, generated from the real diff and round-trip checked; each
reverter raises unless each of its edits is present exactly once. The post-export chain entry `int2` (registry/tests/_scope_chain.py POST_EXPORT_ENTRIES; registry/tests/_pex.py)
carries them; its fingerprint is sealed with _pex.sealed and must be sealed again if another entry merges before it.

This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

import hashlib

ID = 'int2'

ADDED_FILES = frozenset({
    'registry/tests/_int2_scope.py',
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


# ---- (chain-pinned edit) firmware/ecco_clock_dongle_stage3_4_free_power.yaml (CCR-WP2-1: the Gentle Charge Latched Minimum sensor) ----
FIRMWARE_REL = 'firmware/ecco_clock_dongle_stage3_4_free_power.yaml'
FIRMWARE_EDITS = (
    (_blk(r"""
  # Battery
"""),
     _blk(r"""
  # CCR-WP2-1 (integration part B): the minimum current latched at the lease START (gentle_floor_a: the value of "Gentle Charge Minimum Current" at that moment), NaN while no lease is
  # owed. Read only. Home Assistant reads it only while a lease is open, to check a plan request against the minimum the lease runs with; absent or NaN it uses the live staged minimum.
  # The latched window end is not published: a float32 cannot carry an epoch second, and "Gentle Charge Ends At" already carries the end (the latched window end plus the 600 s hold).
  - platform: template
    name: "Gentle Charge Latched Minimum"
    id: gentle_charge_latched_minimum_sensor
    unit_of_measurement: "A"
    accuracy_decimals: 0
    update_interval: 10s
    entity_category: diagnostic
    lambda: |-
      if (!id(gentle_snapshot_valid) || id(gentle_floor_a) == 0) return NAN;
      return (float) id(gentle_floor_a);

  # Battery
""")),
    (_blk(r"""
                          id(free_power_status).publish_state(std::string("END ") + hm + "; the lease is held and the restore is asked again every 15 s");
"""),
     _blk(r"""
                          id(free_power_status).publish_state(std::string("END DEFERRED - ") + hm + "; the lease is held and the restore is asked again every 15 s");
""")),
    (_blk(r"""
              id(dump_status).publish_state(std::string("RESTORE ") + hm + "; the lease is held and the restore is asked again");
"""),
     _blk(r"""
              id(dump_status).publish_state(std::string("RESTORE DEFERRED - ") + hm + "; the lease is held and the restore is asked again");
""")),
)


def pre_int2_firmware(text: str) -> str:
    """firmware/ecco_clock_dongle_stage3_4_free_power.yaml with exactly int2's edits undone (a reverter of chain entry int2): its text as of the entry before."""
    return _revert(text, FIRMWARE_EDITS, FIRMWARE_REL)


pre_int2_firmware.edits = FIRMWARE_EDITS

# ---- (chain-pinned edit) registry/inverter_capabilities.yaml (CCR-WP2-1: the capability record lists the new Gentle entity) ----
CAPABILITIES_REL = 'registry/inverter_capabilities.yaml'
CAPABILITIES_EDITS = (
    (_blk(r"""
  - sensor.ecco_clock_dongle_gentle_charge_import_ceiling_in_force
"""),
     _blk(r"""
  - sensor.ecco_clock_dongle_gentle_charge_import_ceiling_in_force
  - sensor.ecco_clock_dongle_gentle_charge_latched_minimum
""")),
)


def pre_int2_capabilities(text: str) -> str:
    """registry/inverter_capabilities.yaml with exactly int2's edits undone (a reverter of chain entry int2): its text as of the entry before."""
    return _revert(text, CAPABILITIES_EDITS, CAPABILITIES_REL)


pre_int2_capabilities.edits = CAPABILITIES_EDITS


# ---- (PEX frozen edit) registry/tests/test_fallback_ha_contract.py (check [4]: the R1 profile entities (FW-040..FW-043) are firmware entities too; their ids are derived from the firmware) ----
FHC_REL = 'registry/tests/test_fallback_ha_contract.py'
FHC_EDITS = (
    (_blk(r"""
        refs.setdefault(m.group(0), set()).add(rel)
"""),
     _blk(r"""
        refs.setdefault(m.group(0), set()).add(rel)
# integration part B: the R1 profile entities (FW-040..FW-043: the Profile V2 summary) are firmware entities too, and Home Assistant (the readiness mirror of FW-043 in the status package)
# reads one of them. Their ids are derived from the firmware itself (domain, device slug, display name), never typed; the FB-B letters stay the twelve above.
R1_PROFILE_FW_IDS = {f"{dom}.{DEV}_{slug(e['name'])}": e["id"] for section, dom in (("text_sensor", "sensor"), ("sensor", "sensor"), ("binary_sensor", "binary_sensor"))
                     for e in fw.get(section) or [] if isinstance(e, dict) and e.get("id") in R1_PROFILE_IDS}
check("the four R1 profile entities (FW-040..FW-043) are declared by the firmware and their ids are derived from it",
      sorted(R1_PROFILE_FW_IDS.values()) == sorted(R1_PROFILE_IDS), str(R1_PROFILE_FW_IDS))
""")),
    (_blk(r"""
      set(refs) <= set(FB_IDS), str(sorted(set(refs) - set(FB_IDS))))
"""),
     _blk(r"""
      set(refs) <= set(FB_IDS) | set(R1_PROFILE_FW_IDS), str(sorted(set(refs) - set(FB_IDS) - set(R1_PROFILE_FW_IDS))))
""")),
    (_blk(r"""
      {FB_IDS[r][0] for r in refs} >= {"B1", "B2", "B3", "B4", "B5", "B6", "B7", "B8", "B10", "B12"}, str(sorted({FB_IDS[r][0] for r in refs})))
"""),
     _blk(r"""
      {FB_IDS[r][0] for r in refs if r in FB_IDS} >= {"B1", "B2", "B3", "B4", "B5", "B6", "B7", "B8", "B10", "B12"}, str(sorted({FB_IDS[r][0] for r in refs if r in FB_IDS})))
""")),
    (_blk(r"""
      all(r.split(".")[0] == FB_IDS[r][0] and True or True for r in refs)
      and all(r.startswith("switch.") for r in refs if FB_IDS[r][0] == "B12") and all(r.startswith("sensor.") for r in refs if FB_IDS[r][0] not in ("B11", "B12")))
"""),
     _blk(r"""
      all(r.split(".")[0] == FB_IDS[r][0] and True or True for r in refs if r in FB_IDS)
      and all(r.startswith("switch.") for r in refs if r in FB_IDS and FB_IDS[r][0] == "B12")
      and all(r.startswith("sensor.") for r in refs if r in FB_IDS and FB_IDS[r][0] not in ("B11", "B12")))
""")),
)


def pre_int2_fhc(text: str) -> str:
    """registry/tests/test_fallback_ha_contract.py with exactly int2's edits undone: its text as of the entry before."""
    return _revert(text, FHC_EDITS, FHC_REL)


pre_int2_fhc.edits = FHC_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs

# ---- (PEX frozen edit) registry/tests/test_failback_shadow_evaluator.py (Z11 (vii): the schedule gate is a declared third writer of the two schedule result helpers) ----
FBS_REL = 'registry/tests/test_failback_shadow_evaluator.py'
FBS_EDITS = (
    (_blk(r"""
#   (vii)  the only Home Assistant files that name the two helpers are the two schedule packages (their only writers) and the
#          dashboards, and the schedule packages name no shadow entity or decoder - so no shipped automation can route a shadow
"""),
     _blk(r"""
#   (vii)  the only Home Assistant files that name the two helpers are the two schedule packages and the DECLARED third writer (wpc2: the
#          schedule gate, which writes the `BLOCKED - ...` refusal text when it disarms a schedule and nothing else) - their only writers -
#          and the dashboards, and the writers name no shadow entity or decoder - so no shipped automation can route a shadow
""")),
    (_blk(r"""
SCHEDULE_PACKAGES = ("home-assistant/packages/ecco_free_power_schedule.yaml", "home-assistant/packages/ecco_dump_to_grid_schedule.yaml")
"""),
     _blk(r"""
SCHEDULE_PACKAGES = ("home-assistant/packages/ecco_free_power_schedule.yaml", "home-assistant/packages/ecco_dump_to_grid_schedule.yaml")
# DECLARED THIRD WRITER of the two result helpers (integration part B, entry int2; WP5 wpc2): the schedule gate writes the `BLOCKED - ...` refusal text of a schedule it disarms, and
# nothing else. It gets the same shadow-token test as the two schedule packages; a stale declaration (the file no longer names a helper) is a failure.
SCHEDULE_GATE_WRITERS = ("home-assistant/packages/ecco_schedule_gate.yaml",)
""")),
    (_blk(r"""
        if rel in SCHEDULE_PACKAGES:
"""),
     _blk(r"""
        if rel in SCHEDULE_PACKAGES or rel in SCHEDULE_GATE_WRITERS:
""")),
    (_blk(r"""
        bad.append("(vii) a schedule package is missing from the scan")
"""),
     _blk(r"""
        bad.append("(vii) a schedule package is missing from the scan")
    for wr in SCHEDULE_GATE_WRITERS:
        if wr in ha and not any(hid in ha[wr] for hid in SCHEDULE_RESULT_HELPERS):
            bad.append(f"(vii) {wr} is declared a writer of the schedule result helpers but names none: remove the stale declaration")
""")),
    (_blk(r"""
                                                              "        target:\n          entity_id: " + SCHEDULE_RESULT_HELPERS[0] + "\n"}))
"""),
     _blk(r"""
                                                              "        target:\n          entity_id: " + SCHEDULE_RESULT_HELPERS[0] + "\n"}))
    gate = SCHEDULE_GATE_WRITERS[0]
    run("the schedule gate (a declared writer of the result helpers) names the HA shadow decoder",
        h=dict(ha, **{gate: ha[gate] + "\n# value: \"{{ states('sensor.ecco_shadow_check') }}\"\n"}))
    run("the schedule gate names the Failback Shadow Verdict entity",
        h=dict(ha, **{gate: ha[gate] + "\n# value: \"{{ states('" + shadow + "') }}\"\n"}))
    run("the schedule gate is declared a writer of the result helpers but names none",
        h=dict(ha, **{gate: "script: {}\n"}))
""")),
    (_blk(r"""
          "and every committed dashboard) is one of the two schedule result helpers; their only writers are the two schedule packages "
          "(the one other file naming them is a declared read-only reader: states() reads only, no shadow token); "
"""),
     _blk(r"""
          "and every committed dashboard) is one of the two schedule result helpers; their only writers are the two schedule packages and the "
          "schedule gate (a declared writer of the refusal text, no shadow token; the one other file naming them is a declared read-only reader: states() reads only, no shadow token); "
""")),
    (_blk(r"""
          not z11_card_scope(card_sources(), dict(ha_texts(), **{SCHEDULE_RESULT_READERS[0]: READER_CLEAN})))
"""),
     _blk(r"""
          not z11_card_scope(card_sources(), dict(ha_texts(), **{SCHEDULE_RESULT_READERS[0]: READER_CLEAN})))
    check("Z11 positive control: the declared third writer (the schedule gate) writing a plain `BLOCKED - ...` refusal text into a result helper is accepted",
          not z11_card_scope(card_sources(), dict(ha_texts(), **{SCHEDULE_GATE_WRITERS[0]: "script:\n  zz:\n    sequence:\n      - action: input_text.set_value\n        target:\n"
                                                                                         "          entity_id: " + SCHEDULE_RESULT_HELPERS[0] + "\n        data:\n          value: BLOCKED - probe\n"})))
""")),
)


def pre_int2_fbs(text: str) -> str:
    """registry/tests/test_failback_shadow_evaluator.py with exactly int2's edits undone: its text as of the entry before."""
    return _revert(text, FBS_EDITS, FBS_REL)


pre_int2_fbs.edits = FBS_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs

# The chain-pinned files this entry edits, with their reverters (the chain entry's reverts).
PINNED_REVERTERS = {
    FIRMWARE_REL: pre_int2_firmware,
    CAPABILITIES_REL: pre_int2_capabilities,
}

# The frozen files this entry edits, with their reverters (the chain entry's frozen_reverts).
FROZEN_REVERTERS = {
    FHC_REL: pre_int2_fhc,
    FBS_REL: pre_int2_fbs,
}
