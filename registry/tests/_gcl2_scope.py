"""gcl2 (Gentle Smart Charging Phase 2, four offline safety fixes on the installed 120..185 A controller) change scope: exactly what gcl2 changes in
firmware/ecco_clock_dongle_stage3_4_free_power.yaml, and its exact inverse.

The post-export chain entry `gcl2` (registry/tests/_scope_chain.py POST_EXPORT_ENTRIES, appended last after gcr1; registry/tests/_pex.py) declares the
verbatim EDITS of the firmware YAML, held HERE as the single source of truth as exact (before, after) pairs (same technique as _gcl1_scope.py): the
reverter raises unless every edit is present exactly once, and reproduces the firmware as it stood after gcl1 byte for byte (BASE_FW_SHA = the chain
checkpoint as of gcl1; no entry between gcl1 and gcl2 edits the firmware). gcl1 stays sealed and is not edited: this entry undoes ITSELF first when the
chain looks back at gcl1.

WHAT gcl2 IS. Four bounded fixes of the executor; the header (firmware/include/ecco_gentle_charge.h, an added file of gcl1) carries the decisions, the
YAML only the wiring:

  A  reboot, no clock, stale measurement (G14): a lease found open with no trusted clock has NO slot-end bound (lease_bound_s = kNever: the 300 s
     boot grace is gone), so every automatic release below the original passes the import test and a missing measurement holds and retries on later
     ticks; a measured end of charging counts only while the battery frames are fresh (the tick's charging_over term)
  B  protective floor independence (G6): the reactive path uses protective_floor() = max(kFloorDefaultA, the dongle's own staged minimum) and never the
     plan floor (the tick's floor_eff line)
  C  protective write budget (G5 / G7): the last permitted forced decrease goes straight to the floor, and once the budget is spent every increase is
     refused (R_RAISE_AFTER_FORCED_CAP); the retry term and the last-reason note of the apply follow (a retry that would be refused is not taken; the
     last forced write is announced as R_FORCED_CAP in last_reason); and the change counter saturates at kMaxChanges, so the durable record stays
     decodable when the RAM budgets restart after a reboot (the apply's counter line)

The Home Assistant notice texts (fix D) are in an added file of gha1 and need no entry. NOT changed: the 120..185 A range, kFloorDefaultA, kHardFloorA,
the 16-byte record, kMaxChanges (11) and the record format; no global, no commit or load site, no Modbus operation, no entity (zero deltas).
Nothing here is installed. Not for flashing without the owner's separate authorisation.

This module imports no other scope module and not _scope_chain (the chain imports it). No I/O.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

FIRMWARE_REL = "firmware/ecco_clock_dongle_stage3_4_free_power.yaml"
# sha256 (LF) of the firmware YAML before gcl2 (the chain checkpoint of gcl1: what pre_gcl2_firmware() must reproduce) and after it (the chain checkpoint).
BASE_FW_SHA = "e31735fa3c8170e80cdf0752c5dbe0908f725912466309ab8a17d582806b6f2c"
NEW_FW_SHA = "64c823a53beebd19721e04053ffd2294073e7714b6e795ee878024b48d495009"

ADDED_FILES = frozenset({
    "registry/tests/_gcl2_scope.py",
})


def _blk(s: str) -> str:
    """A raw triple-quoted literal that starts on the line after the opening quotes: drops that first newline."""
    assert s.startswith("\n") and s.endswith("\n") and "\r" not in s
    return s[1:]


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Edit:
    n: int
    region: str
    before: str
    after: str


# 4 exact (before, after) pairs, in firmware order. Every `before` is unique in the base text and every `after` is unique in the new text.
EDITS = (
    Edit(1, 'hunk 1: gcl1 lines 22617-22621: ecco_gentle::Evidence e = ecco_gentle::ev_after_verify(e0);',
         _blk(r"""
                            ecco_gentle::Evidence e = ecco_gentle::ev_after_verify(e0);
                            id(gentle_v_a) = e.v;
                            id(gentle_changes)++;
                            id(gentle_writes_total)++;
                            if (id(gentle_pending_forced)) id(gentle_forced_writes)++; else id(gentle_ordinary_writes)++;
"""),
         _blk(r"""
                            ecco_gentle::Evidence e = ecco_gentle::ev_after_verify(e0);
                            id(gentle_v_a) = e.v;
                            // the record keeps at most kMaxChanges (11): the RAM budgets restart at a reboot while `changes` is loaded from the record, so the count
                            // saturates instead of making the record undecodable (an image that rejects more than 11 changes would block the restore after a reboot)
                            if (id(gentle_changes) < ecco_gentle::kMaxChanges) id(gentle_changes)++;
                            id(gentle_writes_total)++;
                            if (id(gentle_pending_forced)) id(gentle_forced_writes)++; else id(gentle_ordinary_writes)++;
""")),
    Edit(2, 'hunk 2: gcl1 lines 22629-22635: id(gentle_charge_status).publish_state(msg);',
         _blk(r"""
                              id(gentle_charge_status).publish_state(msg);
                            }
                            char d[120];
                            snprintf(d, sizeof(d), "register 230 set to %u A (was %u A, %s), verified by exact reread", (unsigned) id(gentle_v_a), (unsigned) before, id(gentle_pending_forced) ? "forced decrease" : "ordinary change");
                            id(gentle_charge_note).execute((int) (src == ecco_gentle::SRC_IMPORT ? ecco_gentle::R_IMPORT_STEPDOWN : ecco_gentle::R_ACCEPT), std::string(d));
                      else:
                        - lambda: |-
"""),
         _blk(r"""
                              id(gentle_charge_status).publish_state(msg);
                            }
                            // the LAST permitted forced decrease (it went straight to the floor): the budget is spent, the value only goes down or is restored from here on
                            bool budget_spent = src == ecco_gentle::SRC_IMPORT && id(gentle_forced_writes) >= ecco_gentle::kMaxForcedDecreases;
                            char d[140];
                            snprintf(d, sizeof(d), "register 230 set to %u A (was %u A, %s), verified by exact reread", (unsigned) id(gentle_v_a), (unsigned) before,
                                     budget_spent ? "last forced decrease: budget spent, no raise follows" : id(gentle_pending_forced) ? "forced decrease" : "ordinary change");
                            id(gentle_charge_note).execute((int) (budget_spent ? ecco_gentle::R_FORCED_CAP : src == ecco_gentle::SRC_IMPORT ? ecco_gentle::R_IMPORT_STEPDOWN : ecco_gentle::R_ACCEPT), std::string(d));
                      else:
                        - lambda: |-
""")),
    Edit(3, 'hunk 3: gcl1 lines 22717-22721: }',
         _blk(r"""
            }
          }
          bool charging_over = id(gentle_seen_charging) && id(gentle_low_frames) >= 3;
          bool soc_ok = ecco_gentle::fresh(ms, id(dump_soc_last_update_ms), ecco_gentle::kTelemetryMaxAgeMs) &&
                        id(ecco_battery_soc).has_state() && !std::isnan(id(ecco_battery_soc).state);
"""),
         _blk(r"""
            }
          }
          // (Phase 2 fix A: a measured end of charging counts only while the battery frames are still fresh; a stale count never releases a lowered value)
          bool charging_over = id(gentle_seen_charging) && id(gentle_low_frames) >= 3 &&
                               ecco_gentle::fresh(ms, id(dump_bp_last_ms), ecco_gentle::kTelemetryMaxAgeMs);
          bool soc_ok = ecco_gentle::fresh(ms, id(dump_soc_last_update_ms), ecco_gentle::kTelemetryMaxAgeMs) &&
                        id(ecco_battery_soc).has_state() && !std::isnan(id(ecco_battery_soc).state);
""")),
    Edit(4, 'hunk 4: gcl1 lines 22776-22791: if (t.lease_age_s >= 90u) alert = ecco_gentle::R_CT_BLIND;',
         _blk(r"""
              if (t.lease_age_s >= 90u) alert = ecco_gentle::R_CT_BLIND;
            } else {
              uint16_t floor_eff = ecco_gentle::effective_floor(id(gentle_floor_a), id(gentle_plan_floor));
              uint32_t since_write_s = id(gentle_last_write_ms) == 0 ? ecco_gentle::kNever : (uint32_t) (ms - id(gentle_last_write_ms)) / 1000u;
              ecco_gentle::ImportStep st = ecco_gentle::import_protect(ct_ok, mean_w, latest_w, id(gentle_import_ceiling_w), in_force, floor_eff,
                                                                       id(gentle_forced_writes), since_write_s, id(gentle_last_drop_w));
              bool breach = st.request_a != 0 || st.reason == ecco_gentle::R_IMPORT_AT_FLOOR || st.reason == ecco_gentle::R_FORCED_CAP;
              bool clean = id(gentle_q_a) == 0 && id(gentle_p_a) == id(gentle_v_a);
              // An attempt of ours that did not complete (P below V: its write may have landed, its answer was lost) is finished first with the SAME value:
              // the ownership read then finds V or P, never a foreign value. Bounded; then the common end path takes over. Only while the apply can ACCEPT
              // it: with the forced budget spent (R_FORCED_CAP), or a value now below the floor (a later plan raised it: R_BELOW_FLOOR), it would be refused at
              // every tick and nothing would be raised, so those cases fall to the alert branch below (a breach that cannot be answered is surfaced, never silent).
              bool retry = id(gentle_q_a) == 0 && id(gentle_p_a) < id(gentle_v_a) && id(gentle_protect_fail_count) < ecco_gentle::kProtectRetryMax &&
                           id(gentle_forced_writes) < ecco_gentle::kMaxForcedDecreases && id(gentle_p_a) >= floor_eff &&
                           (id(gentle_protect_fail_count) > 0 || breach);
              if (retry) {
"""),
         _blk(r"""
              if (t.lease_age_s >= 90u) alert = ecco_gentle::R_CT_BLIND;
            } else {
              // Phase 2 fix B: the protective answer never obeys the plan's floor (a Home Assistant helper that a restart returns to its default): its floor
              // is the dongle's default raised only by the dongle's own staged minimum
              uint16_t floor_eff = ecco_gentle::protective_floor(id(gentle_floor_a));
              uint32_t since_write_s = id(gentle_last_write_ms) == 0 ? ecco_gentle::kNever : (uint32_t) (ms - id(gentle_last_write_ms)) / 1000u;
              ecco_gentle::ImportStep st = ecco_gentle::import_protect(ct_ok, mean_w, latest_w, id(gentle_import_ceiling_w), in_force, floor_eff,
                                                                       id(gentle_forced_writes), since_write_s, id(gentle_last_drop_w));
              bool breach = st.request_a != 0 || st.reason == ecco_gentle::R_IMPORT_AT_FLOOR || st.reason == ecco_gentle::R_FORCED_CAP;
              bool clean = id(gentle_q_a) == 0 && id(gentle_p_a) == id(gentle_v_a);
              // An attempt of ours that did not complete (P below V: its write may have landed, its answer was lost) is finished first with the SAME value:
              // the ownership read then finds V or P, never a foreign value. Bounded; then the common end path takes over. Only while the apply can ACCEPT
              // it: with the forced budget spent (R_FORCED_CAP), a value below the protective floor, or the LAST permitted forced decrease with an unfinished value
              // that is not the floor (R_FORCED_TARGET: the last forced write goes straight to the floor), it would be refused at every tick and nothing would be
              // raised, so those cases fall to the alert branch below (a breach that cannot be answered is surfaced, never silent).
              bool retry = id(gentle_q_a) == 0 && id(gentle_p_a) < id(gentle_v_a) && id(gentle_protect_fail_count) < ecco_gentle::kProtectRetryMax &&
                           id(gentle_forced_writes) < ecco_gentle::kMaxForcedDecreases && id(gentle_p_a) >= floor_eff &&
                           (id(gentle_forced_writes) + 1 < ecco_gentle::kMaxForcedDecreases || id(gentle_p_a) == floor_eff) &&
                           (id(gentle_protect_fail_count) > 0 || breach);
              if (retry) {
""")),
)
assert len(EDITS) == 4 and [e.n for e in EDITS] == list(range(1, 4 + 1))


def _swap(text: str, find: str, put: str, what: str, state: str) -> str:
    k = text.count(find)
    if k != 1:
        raise AssertionError(f"gcl2 scope: {what} must be {state} exactly once, found {k}x: {find[:70]!r}")
    i = text.index(find)
    return text[:i] + put + text[i + len(find):]


def add_gcl2_firmware(text: str) -> str:
    """Applies gcl2 to a firmware text that has none of it (generates the change; the suite's round trip). Every `before` must be unique and no `after`
    may already be present."""
    out = text
    for e in EDITS:
        if e.after in out:
            raise AssertionError(f"gcl2 scope: edit {e.n} already present")
        out = _swap(out, e.before, e.after, f"edit {e.n} anchor", "found")
    return out


def pre_gcl2_firmware(text: str) -> str:
    """The firmware text with exactly gcl2's edits undone (the exact-match reverter of chain entry gcl2). Every edit must occur exactly once, in place,
    else AssertionError; after the revert every base anchor must again be unique. Reproduces the firmware as of gcl1 byte for byte (BASE_FW_SHA)."""
    out = text
    for e in reversed(EDITS):
        out = _swap(out, e.after, e.before, f"edit {e.n}", "present")
    for e in EDITS:
        k = out.count(e.before)
        if k != 1:
            raise AssertionError(f"gcl2 scope: the edit {e.n} anchor must be unique once the edit is removed, found {k}x")
    return out


pre_gcl2_firmware.edits = tuple((e.before, e.after) for e in EDITS)   # the PEX contract: a reverter exposes its exact (before, after) pairs
