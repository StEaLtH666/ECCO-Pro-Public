"""g1p1 (the G1 probe select for register 230) change scope: exactly what g1p1 changes in
firmware/ecco_clock_dongle_stage3_4_free_power.yaml, and its exact inverse.

Same technique as _fcp2_scope.py / _dtgp1_scope.py: the verbatim edits are held HERE as the single source of truth, as exact
(before, after) pairs, and the reverter raises unless every edit is present exactly once. The post-export chain entry `g1p1`
(registry/tests/_scope_chain.py POST_EXPORT_ENTRIES, appended last after epc4; registry/tests/_pex.py) carries `pre_g1p1_firmware`:
the current firmware text with exactly these two edits removed, which reproduces the firmware of public main @ BASE_COMMIT byte for
byte (BASE_FW_SHA = the chain's fcp2 checkpoint: every entry between fcp2 and g1p1 edits no firmware).

WHAT g1p1 IS (owner decision 2026-11-30). A ONE-OFF live proof ("G1") that register 230 (Grid Charge Current) limits the battery charge
current on the real inverter: two short Free Power leases through the EXISTING proven transaction, one with register 230 held at 185 A
(baseline) and one at 120 A. The probe is a RAM-only template select, "Free Power G1 Probe Current" (Off, "185 A", "120 A"; initial Off,
no restore_value, so a reboot returns it to Off). It writes nothing by itself and is never a setting. The firmware changes in two places:

  select       the select itself, first entry of the select: section (optimistic, RAM only, initial Off)
  start_amps   in the Free Power START lambda, right after the existing clamp of amps to the pre-lease value of register 230 and
               BEFORE the durable record is built, ONE block, ONE-SHOT: the START reads the select, decides (armed AND the request
               is the maximum request, ecco_inverter_tou_power_ceiling_w), sets the select back to Off whenever it was armed (also
               when it ignores it, so a probe left armed can only affect the very next start), makes amps 185 or 120 instead of
               watts / volts when it applies, clamps to the pre-lease value again and logs one warning when it was armed. Off (the
               default) changes nothing.

Everything downstream is unchanged: the durable record stores the intended 230 (reg230_intended = amps), the verify, the restore
classifier, the watchdog and the recovery all use free_power_target_reg230; the TOU power overlay value (tou_power_w) is still the
requested watts; every restore is the unchanged Free Power restore (268-279 first, register 230 last).

Measured, not declared: ZERO new Modbus operation (the write surface and every register address are unchanged), zero commit / load /
status / NVS durable sites, zero durable tags, no script / global / interval / sensor / switch / button / number, no substitution, no
include, no op path; ONE new select (the delta). The firmware area map (tools/firmware_areas.yaml) is not chain-pinned and carries one
new run for the select (area free_power).

ONE frozen edit (PEX, section 4): firmware/README.md gets one appended note (section 3, not chain-pinned), and the frozen pub0 suite
test_failback_shadow_ha_contract.py, which hashes every tracked file under firmware/ as of fbc3, reads that README without the note.

This module imports no other scope module and not _scope_chain (the chain imports it). No I/O.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

# Public main the change is based on (Gentle Smart Charging night planner, PR 68).
BASE_COMMIT = "3488084e5e020b369fdad1946195397d5be76a0b"
FIRMWARE_REL = "firmware/ecco_clock_dongle_stage3_4_free_power.yaml"
# sha256 (LF) of the firmware YAML at BASE_COMMIT (= the chain's fcp2 checkpoint): what pre_g1p1_firmware() must reproduce.
BASE_FW_SHA = "9cb4bd6c4f4d2dc9a95af8a7a4af2fa770c582d62a7545649dff0895ffef9b8d"

ADDED_FILES = frozenset({
    "registry/tests/_g1p1_scope.py",
    "registry/tests/test_free_power_g1_probe.py",
})

# The select g1p1 adds.
SELECT_ID = "free_power_g1_amps_mode"
SELECT_NAME = "Free Power G1 Probe Current"
SELECT_OPTIONS = ("Off", "185 A", "120 A")


def _blk(s: str) -> str:
    """A raw triple-quoted literal that starts on the line after the opening quotes: drops that first newline."""
    assert s.startswith("\n") and s.endswith("\n") and "\r" not in s
    return s[1:]


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# ---- 1. the probe select (first entry of the select: section) ---------------------------------------------------------------------
SELECT_OLD = _blk(r"""
select:
  # Staged values only - these do not write until Apply is pressed.
""")
SELECT_NEW = _blk(r"""
select:
  # G1 probe (owner decision of 2026-11-30): a ONE-OFF, ONE-SHOT proof of register 230, never a setting. RAM only (no restore_value: a
  # reboot returns it to Off) and staging only: it writes nothing by itself. When it reads "185 A" or "120 A" the next Free Power
  # START that requests the maximum power writes exactly that current to register 230 (never above the pre-lease value) instead of
  # watts / volts. EVERY START that reads an armed probe sets it back to Off (also when it ignores it), so a probe left armed can only
  # affect the very next start. The slot powers are still overlaid with the requested watts, every restore is the unchanged Free
  # Power restore. Off keeps the proven computation.
  - platform: template
    name: "Free Power G1 Probe Current"
    id: free_power_g1_amps_mode
    optimistic: true
    options:
      - "Off"
      - "185 A"
      - "120 A"
    initial_option: "Off"
    icon: "mdi:current-ac"

  # Staged values only - these do not write until Apply is pressed.
""")

# ---- 2. the probe in the Free Power START lambda (after the clamp to the pre-lease value, before the durable record) ------------------
AMPS_OLD = _blk(r"""
                      if (amps > id(free_power_snapshot_reg230)) amps = id(free_power_snapshot_reg230);
                      // 2026-09-23 hardening (TOU Power ownership): the
""")
AMPS_NEW = _blk(r"""
                      if (amps > id(free_power_snapshot_reg230)) amps = id(free_power_snapshot_reg230);
                      // G1 probe (see the select free_power_g1_amps_mode): ONE-SHOT. This START reads the select, decides, and sets it
                      // back to Off whenever it was armed (also when it ignores it below), so an armed probe can only ever affect THIS
                      // start, never a later (for example scheduled) one. It applies only to the maximum request
                      // (${ecco_inverter_tou_power_ceiling_w} W, the bound of free_power_max_power): exactly 185 A or 120 A instead of
                      // watts / volts; any other request keeps watts / volts. Order: read, decide, reset, clamp (never above the
                      // pre-lease value of register 230), then the persistence below. Off (the default) changes nothing.
                      {
                        auto g1_mode = id(free_power_g1_amps_mode).current_option();
                        const bool g1_185 = (g1_mode == "185 A");
                        const bool g1_120 = (g1_mode == "120 A");
                        const bool g1_armed = g1_185 || g1_120;
                        const bool g1_applies = g1_armed && (watts == ${ecco_inverter_tou_power_ceiling_w}.0f);
                        if (g1_armed) id(free_power_g1_amps_mode).make_call().set_option("Off").perform();
                        if (g1_applies) amps = g1_185 ? 185 : 120;
                        if (amps > id(free_power_snapshot_reg230)) amps = id(free_power_snapshot_reg230);
                        if (g1_armed) ESP_LOGW("free_power", "G1 probe %s (%s): request %.0f W, pre-lease register 230 = %u A, amps used = %u A", g1_applies ? "APPLIED" : "IGNORED", g1_185 ? "185 A" : "120 A", watts, (unsigned) id(free_power_snapshot_reg230), (unsigned) amps);
                      }
                      // 2026-09-23 hardening (TOU Power ownership): the
""")


@dataclass(frozen=True)
class Edit:
    name: str
    region: str
    before: str
    after: str


EDITS = (
    Edit("select", "select: the G1 probe select Free Power G1 Probe Current (first entry)", SELECT_OLD, SELECT_NEW),
    Edit("start_amps", "script free_power_start lambda: the probe, right after the clamp of amps to the pre-lease reg230", AMPS_OLD,
         AMPS_NEW),
)
EDIT_NAMES = tuple(e.name for e in EDITS)
assert len(set(EDIT_NAMES)) == len(EDITS) == 2


def _swap(text: str, find: str, put: str, what: str, state: str) -> str:
    n = text.count(find)
    if n != 1:
        raise AssertionError(f"g1p1 scope: {what} must be {state} exactly once, found {n}x: {find[:70]!r}")
    i = text.index(find)
    return text[:i] + put + text[i + len(find):]


def add_g1p1_firmware(text: str) -> str:
    """Applies g1p1 to a firmware text that has none of it (generates the change; the suite's round trip). Every `before` must be
    unique and no `after` may already be present."""
    out = text
    for e in EDITS:
        if e.after in out:
            raise AssertionError(f"g1p1 scope: {e.name} edit already present")
        out = _swap(out, e.before, e.after, f"{e.name} anchor", "found")
    return out


def pre_g1p1_firmware(text: str) -> str:
    """The firmware text with exactly g1p1's edits undone (the exact-match reverter of chain entry g1p1). Every edit must occur
    exactly once, in place, else AssertionError; after the revert every base anchor must again be unique. Reproduces the firmware of
    public main @ BASE_COMMIT byte for byte (BASE_FW_SHA)."""
    out = text
    for e in reversed(EDITS):
        out = _swap(out, e.after, e.before, f"{e.name} edit", "present")
    for e in EDITS:
        n = out.count(e.before)
        if n != 1:
            raise AssertionError(f"g1p1 scope: the {e.name} anchor must be unique once the edit is removed, found {n}x")
    return out


# ---- 3. the firmware README note (NOT chain-pinned: the file is neither a pub0 target nor an entry artifact) -----------------------------------
# firmware/README.md gets one appended section. It is declared nowhere in the chain; test_failback_shadow_ha_contract.py hashes every
# git-tracked .h / .yaml / .md under firmware/ as of fbc3, so that ONE older suite reads the README as of fbc3 through pre_g1p1_readme (the
# suffix removed exactly once, at the end). Its other assertions are unchanged.
README_REL = "firmware/README.md"
README_NOTE = _blk(r"""

## G1 probe select (one-off, ONE-SHOT proof tool, never a setting)

The Free Power firmware carries one extra template select, "Free Power G1 Probe Current" (id `free_power_g1_amps_mode`; options Off, "185 A", "120 A"). It exists for a single owner-supervised proof that register 230 (Grid Charge Current) limits the battery charge current: two short Free Power leases through the existing transaction, one with 230 held at 185 A and one at 120 A.

- It is a one-off proof tool and never a setting. It is held in RAM only (no `restore_value`), so a reboot always returns it to Off, and it starts at Off. It writes nothing by itself.
- It is ONE-SHOT: the next Free Power START reads it and sets it back to Off, whatever the request is (also when the probe is ignored). A probe left armed (a crashed script, a click in the Home Assistant UI) can therefore only affect that one start, never a later one, for example a scheduled one.
- At Off the START computes the current from watts and volts exactly as before. Armed ("185 A" or "120 A") and only when the request is the maximum request (8000 W by default, the bound of the request number), the START uses that current instead, never above the value register 230 had before the lease; for any other request the probe is ignored. When the probe was armed the START logs one warning ("G1 probe APPLIED" or "G1 probe IGNORED") with the mode, the request, the pre-lease register 230 and the current used. The slot powers are still overlaid with the requested watts, and every restore is the unchanged Free Power restore.
- It is not exposed in any Home Assistant package or dashboard. Do not flash it, and do not leave it armed, without the owner's explicit go. The registry change scope is the chain entry `g1p1` (`registry/tests/_g1p1_scope.py`), pinned by `registry/tests/test_free_power_g1_probe.py`.
""")


def pre_g1p1_readme(text: str) -> str:
    """The firmware README with exactly g1p1's appended section removed (it must be present exactly once, at the end), else AssertionError."""
    if text.count(README_NOTE) != 1 or not text.endswith(README_NOTE):
        raise AssertionError("g1p1 scope: the README note must be present exactly once, at the end of firmware/README.md")
    return text[:-len(README_NOTE)]


# ---- 4. (PEX frozen edit) the fbc3 firmware-tree pin of test_failback_shadow_ha_contract.py ----------------------------------------------------
# registry/tests/test_failback_shadow_ha_contract.py is a pub0 target (frozen). It hashes every git-tracked .h / .yaml / .md under firmware/ as of
# fbc3; the README note of section 3 is inside that set, so its ONE read function lf_fbc3 reads firmware/README.md without the note
# (pre_g1p1_readme). This is the only edit g1p1 makes to a frozen file; the reverter below undoes it exactly, so as of pub0 the suite is the
# export byte for byte.
SHADOW_CONTRACT_REL = "registry/tests/test_failback_shadow_ha_contract.py"
SHADOW_CONTRACT_OLD = _blk(r'''
def lf_fbc3(rel: str) -> str:
    """A firmware file's LF text as of fbc3 (only the chain-pinned firmware YAML is ever reverted)."""
    return chain.CHAIN.as_of(chain.FIRMWARE, "fbc3", lf(rel)) if rel == chain.FIRMWARE else lf(rel)
''')
SHADOW_CONTRACT_NEW = _blk(r'''
def lf_fbc3(rel: str) -> str:
    """A firmware file's LF text as of fbc3 (only the chain-pinned firmware YAML is ever reverted)."""
    if rel == "firmware/README.md":
        # g1p1: the firmware README gained one appended section (the G1 probe note, registry/tests/_g1p1_scope.py README_NOTE). It is not a chain
        # artifact, so this ONE read of it as of fbc3 removes that exact suffix (raises unless it is present exactly once, at the end): the tree
        # hash below still covers the README byte for byte as it was at fbc3.
        import _g1p1_scope as _g1p1  # noqa: E402
        return _g1p1.pre_g1p1_readme(lf(rel))
    return chain.CHAIN.as_of(chain.FIRMWARE, "fbc3", lf(rel)) if rel == chain.FIRMWARE else lf(rel)
''')


def pre_g1p1_shadow_contract(text: str) -> str:
    """test_failback_shadow_ha_contract.py with g1p1's one edit undone (the frozen reverter of chain entry g1p1, PEX)."""
    return _swap(text, SHADOW_CONTRACT_NEW, SHADOW_CONTRACT_OLD, "shadow_contract edit", "present")


pre_g1p1_shadow_contract.edits = ((SHADOW_CONTRACT_OLD, SHADOW_CONTRACT_NEW),)   # the PEX contract: exact pairs

# Every frozen file g1p1 edits, with its reverter (the chain entry's frozen_reverts).
FROZEN_REVERTERS = {
    SHADOW_CONTRACT_REL: pre_g1p1_shadow_contract,
}
