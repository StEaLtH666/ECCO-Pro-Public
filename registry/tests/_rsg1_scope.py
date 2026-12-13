"""rsg1 (the first-run seed's RESERVE GUARD: the seed and the reserve script cannot overwrite one another; offline, nothing installed) change scope: exactly what rsg1 changes in the file the pub0 export froze, and its exact inverse.

WHAT rsg1 IS. input_number.ecco_minimum_reserve_soc is the owner's own, Home Assistant-editable battery reserve (0-80 %). The one-time defaults automation of the core package (home-assistant/packages/ecco_pro.yaml,
a pub0 target, FROZEN; ecco_phase3a_initialize_defaults: triggered by the Home Assistant start event, gated on ecco_defaults_initialized being off, turning that flag on as its last action) used to write the starting
reserve (40 %, rsv1) UNCONDITIONALLY. Whenever the flag read off at a Home Assistant start (turned off on purpose, or not restored as on at a later start) or the seed was run by hand, it therefore replaced a reserve the owner or the
guarded script ecco_reserve_set had chosen. The owner decision of 29 Nov 2026 (the second named writer approved as code only) requires that the seed and the script CANNOT overwrite one another, resolved before the
script is installed. rsg1 changes ONE block of the seed: the reserve write moves inside ONE `if` action whose only condition is a template that is true only when the reserve and the helper's own minimum are both numbers
and equal (what Home Assistant gives a helper with nothing to restore, that is a new installation). Nothing else changes:
  - the seed's trigger, its gate (the flag reads off), its other writes and its last action (turning the flag on) are byte for byte as they were; the helper still has NO `initial`;
  - the guard is an ACTION, not a condition, so it also holds when the automation is run by hand (a manual run skips conditions, not actions);
  - a state that cannot be read writes nothing; the one case that is not prevented (a reserve of exactly 0, which a helper with nothing to restore also reads) is stated in the file, the package header, the README,
    the CHANGELOG and the PR text;
  - the install of this one file is a change of an automation only (copy, configuration check, reload Automations; no restart: recalled, NOT verified on a real instance, the L3 lab measures it);
  - ZERO firmware, dashboard, deployment, registry, Intelligence, ecco_core or Modbus change.

NOT frozen (ordinary edits, nothing to declare): the packages README, CHANGELOG.md, the reserve control package and the two reserve suites (test_ecco_reserve_default.py was ADDED by rsv1 and test_ecco_reserve_control.py
by rrs1; neither is hashed or pinned). Added: this module.

Same technique as the earlier post-export scope modules: the one verbatim edit is held HERE as the single source of truth, as an exact (before, after) pair generated from the real diff and round-trip-checked, and the
reverter raises unless its edit is present exactly once. The post-export chain entry `rsg1` (registry/tests/_scope_chain.py POST_EXPORT_ENTRIES, appended last, parent rrs1; registry/tests/_pex.py) carries one frozen
reverter. This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

import hashlib

ID = "rsg1"

ADDED_FILES = frozenset({
    "registry/tests/_rsg1_scope.py",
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


# ---- (PEX frozen edit) home-assistant/packages/ecco_pro.yaml -------------------------------------------------------------------------
PACKAGE_REL = "home-assistant/packages/ecco_pro.yaml"
# The seed's reserve write (the block rsv1 wrote) becomes the same write inside the reserve guard, with a comment that says what the guard does and the one case it cannot prevent.
PACKAGE_0_OLD = _blk(r"""
      # First-run STARTING value of the user's reserve, not a limit: this automation runs once (until ecco_defaults_initialized
      # is on) and the helper has no `initial`, so Home Assistant restores the user's own value across restarts and updates.
      - action: input_number.set_value
        target: {entity_id: input_number.ecco_minimum_reserve_soc}
        data: {value: 40}
""")
PACKAGE_0_NEW = _blk(r"""
      # First-run STARTING value of the user's reserve, not a limit. The helper has no `initial`, so Home Assistant restores the user's own value across restarts
      # and updates. RESERVE GUARD (rsg1): the value is written ONLY while the helper reads its own minimum (0 here), which is what Home Assistant gives a helper
      # that has nothing to restore, that is a new installation. A reserve that Home Assistant restored, or that the user or the guarded script ecco_reserve_set
      # wrote, is never replaced here, whatever the first-run flag says; the guard is an action, so running this automation by hand does not skip it either.
      # A state that cannot be read writes nothing. NOT decidable here, so NOT prevented: a reserve of exactly 0 (the minimum) reads as a new installation, and
      # is set to 40 (a raise) while the flag is not on.
      - if:
          - condition: template
            value_template: >-
              {%- set r = 'input_number.ecco_minimum_reserve_soc' -%}
              {%- set v = states(r) | float(none) -%}
              {%- set m = state_attr(r, 'min') | float(none) -%}
              {{ v is number and m is number and v == v and m == m and v == m }}
        then:
          - action: input_number.set_value
            target: {entity_id: input_number.ecco_minimum_reserve_soc}
            data: {value: 40}
""")
PACKAGE_EDITS = (
    (PACKAGE_0_OLD, PACKAGE_0_NEW),
)


def pre_rsg1_package(text: str) -> str:
    """home-assistant/packages/ecco_pro.yaml with exactly rsg1's edit undone (a frozen reverter of chain entry rsg1, PEX): its text as of the entry before."""
    return _revert(text, PACKAGE_EDITS, PACKAGE_REL)


pre_rsg1_package.edits = PACKAGE_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


def add_rsg1_package(text: str) -> str:
    """Applies rsg1's home-assistant/packages/ecco_pro.yaml edit to the earlier text (the round trip)."""
    return _apply(text, PACKAGE_EDITS, PACKAGE_REL)


# Every frozen file rsg1 edits, with its reverter (the chain entry's frozen_reverts).
FROZEN_REVERTERS = {
    PACKAGE_REL: pre_rsg1_package,
}
