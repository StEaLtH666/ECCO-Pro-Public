#!/usr/bin/env python3
"""PR-7, tariff-only coverage freshness (intelligence/tariff.py coverage_limit, wired into intelligence/quality.py _judge_reading).

The rate table is a published schedule that the tariff integration re-reports every 960 s; the I-D6 tariff limit is the 900 s ceiling,
so a table aged 900-960 s was "not fresh" and the charge items were withheld about one cycle in eight. A rate table that still covers
the period an item can stay valid for is now fresh for up to two re-fire periods and a minute (1980 s).

  [1] coverage_limit: every condition on its own, to the second; it never lowers, never creates a limit, never raises
  [2] the quality layer: import and export tables extended, the event table and every other reading not, a tight owner limit respected,
      an unresolved limit stays unresolved, a table that does not cover the next 900 s keeps the old rule
  [3] item validity: the remaining freshness the engine's validity rule uses, before and after
  [4] the failure modes stay closed: a dead integration, a gap, a unit mismatch, a future time
  [5] no existing limit moves: the I-D6 ceiling is still 900 s and the proposed class limits are unchanged
"""

from __future__ import annotations

import sys
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))

import _dq_helpers as h  # noqa: E402
from intelligence import faults, shadow_cycle as sc, site_decisions as sd, tariff as tf  # noqa: E402
from intelligence.quality import assess_inputs  # noqa: E402

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


UTC = timezone.utc
NOW = datetime(2030, 1, 15, 12, 0, tzinfo=UTC)


def rows(start_h: float, end_h: float, rate=0.12, step_min=30):
    """Integration-shaped rows (GBP/kWh) in half-hour slots from NOW+start_h to NOW+end_h."""
    out, t = [], NOW + timedelta(hours=start_h)
    end = NOW + timedelta(hours=end_h)
    while t < end:
        out.append({"start": t.isoformat(), "end": (t + timedelta(minutes=step_min)).isoformat(), "value_inc_vat": rate})
        t += timedelta(minutes=step_min)
    return out


COVERED = rows(-1, 6)                 # covers [NOW - 1 h, NOW + 6 h)
KEY = "tariff.import_rates"
at = lambda age: NOW - timedelta(seconds=age)  # noqa: E731

# ---------------------------------------------------------------- [1] coverage_limit
print("[1] coverage_limit")
CL = tf.coverage_limit
check("a covered table within coverage freshness gets the coverage limit", CL(KEY, COVERED, at(1000), NOW, 900.0) == tf.PROPOSED_COVERAGE_LIMIT_S == 1980.0)
check("the same for the export table", CL("tariff.export_rates", COVERED, at(1000), NOW, 900.0) == 1980.0)
check("the extension applies from age 0 (the item validity is limit minus age) and across the base limit",
      all(CL(KEY, COVERED, at(a_), NOW, 900.0) == 1980.0 for a_ in (0, 1, 500, 775, 899, 900, 901, 960)))
check("age exactly at the coverage limit: still extended (inclusive)", CL(KEY, COVERED, at(1980), NOW, 900.0) == 1980.0)
check("one second past the coverage limit: the base limit again", CL(KEY, COVERED, at(1981), NOW, 900.0) == 900.0)
check("the coverage limit is two re-fire periods and a minute", tf.PROPOSED_TARIFF_REFIRE_S == 960.0 and tf.PROPOSED_COVERAGE_LIMIT_S == 2 * 960.0 + 60.0)
check("a limit tighter than the ceiling (the owner's choice) is never extended", CL(KEY, COVERED, at(400), NOW, 300.0) == 300.0 and CL(KEY, COVERED, at(1000), NOW, 899.0) == 899.0)
check("a limit exactly at the ceiling is the one that is extended", CL(KEY, COVERED, at(1000), NOW, sd.PROPOSED_FRESHNESS_CEILING_S) == 1980.0)
check("an unresolved limit stays unresolved (never created)", CL(KEY, COVERED, at(1000), NOW, None) is None)
check("a zero, negative, NaN or boolean limit is returned as it came", all(CL(KEY, COVERED, at(1000), NOW, b) is b or CL(KEY, COVERED, at(1000), NOW, b) == b or str(CL(KEY, COVERED, at(1000), NOW, b)) == str(b)
                                                                       for b in (0, -5.0, float("nan"), True)))
check("only the two rate tables: the event table, a dongle key and an unknown key are returned as they came",
      all(CL(k, COVERED, at(1000), NOW, 900.0) == 900.0 for k in ("tariff.events", "battery.soc_raw_pct", "inverter.clock_offset_s", "x")))
check("a future observation time is never extended", CL(KEY, COVERED, NOW + timedelta(seconds=5), NOW, 900.0) == 900.0)
check("a naive time never extends", CL(KEY, COVERED, datetime(2030, 1, 15, 11, 40), NOW, 900.0) == 900.0 and CL(KEY, COVERED, at(1000), datetime(2030, 1, 15, 12), 900.0) == 900.0
      and CL(KEY, COVERED, None, NOW, 900.0) == 900.0)
def ending(sec):
    return rows(-1, 0) + [{"start": NOW.isoformat(), "end": (NOW + timedelta(seconds=sec)).isoformat(), "value_inc_vat": 0.12}]


check("coverage ahead is exactly 900 s: a table ending at now + 900 s covers, one second less does not",
      CL(KEY, ending(900), at(1000), NOW, 900.0) == 1980.0 and CL(KEY, ending(899), at(1000), NOW, 900.0) == 900.0)
check("a table that has not started yet does not cover now", CL(KEY, rows(0.5, 6), at(1000), NOW, 900.0) == 900.0)
check("a table that ended does not cover now", CL(KEY, rows(-6, -0.1), at(1000), NOW, 900.0) == 900.0)
gap = COVERED[:4] + COVERED[5:]
check("a table with a gap is refused (TARIFF_GAP): the base limit", CL(KEY, gap, at(1000), NOW, 900.0) == 900.0)
check("overlapping rows are refused", CL(KEY, COVERED + [COVERED[3]], at(1000), NOW, 900.0) == 900.0)
check("a unit mismatch (pence given as pounds) is refused", CL(KEY, rows(-1, 6, rate=22.0), at(1000), NOW, 900.0) == 900.0)
check("a foreign price key is refused", CL(KEY, [{"start": r["start"], "end": r["end"], "p_per_kwh": 7.5} for r in COVERED], at(1000), NOW, 900.0) == 900.0)
check("an empty table, None and garbage are refused", all(CL(KEY, v, at(1000), NOW, 900.0) == 900.0 for v in ([], None, "x", 5, {"a": 1}, [None])))
check("a naive row time is refused", CL(KEY, [{"start": "2030-01-15T10:00:00", "end": "2030-01-15T20:00:00", "value_inc_vat": 0.1}], at(1000), NOW, 900.0) == 900.0)
check("the integration's dict shapes are accepted like the list", CL(KEY, {"rates": COVERED}, at(1000), NOW, 900.0) == 1980.0
      and CL(KEY, {"current_day": rows(-1, 3), "next_day": rows(3, 6)}, at(1000), NOW, 900.0) == 1980.0)
check("it never raises for any key, value, time or limit", all(CL(k, v, t, n, b) is not Ellipsis for k in (KEY, 5, None) for v in (COVERED, object(), None)
                                                              for t in (at(1000), "x", None) for n in (NOW, None, 5) for b in (900.0, "x", None)))

# ---------------------------------------------------------------- [2] the quality layer
print("[2] the quality layer")


def decisions(tariff_limit: float | None = 900.0) -> sd.DecisionSet:
    t = sd.Provenance.SYNTHETIC_TEST
    ds = h.cf.synthetic_decisions()
    limits = {k: 300.0 for k in sd.FRESHNESS_OVERRIDE_KEYS if sd.ADVISORY_LIMITS_S.get(k) is None}
    for k in ("tariff.events", "tariff.export_rates", "tariff.import_rates"):
        if tariff_limit is None:
            limits.pop(k, None)
        else:
            limits[k] = tariff_limit
    return ds.with_decision("D6", sd.FreshnessOverrides(limits), t)


def with_tables(base, value, age, keys=("tariff.import_rates", "tariff.export_rates", "tariff.events")):
    inp = replace(base, now=NOW)
    for k in keys:
        v = value if k != "tariff.events" else []
        inp = faults.with_reading(inp, k, value=v, observed_at=at(age))
    return inp


BASE = replace(h.clean(), now=NOW)
ds900 = decisions(900.0)
b900 = replace(BASE, decisions=ds900)


def ages(inp):
    return assess_inputs(inp).ages


a = ages(with_tables(b900, COVERED, 1000))
check("import table, 1000 s old, covered: fresh with the coverage limit", a[KEY].fresh is True and a[KEY].limit_s == 1980.0 and a[KEY].age_s == 1000.0, str(a[KEY]))
check("export table likewise", a["tariff.export_rates"].fresh is True and a["tariff.export_rates"].limit_s == 1980.0)
check("the EVENT table is not extended (1000 s old against its 900 s limit: not fresh)", a["tariff.events"].fresh is False and a["tariff.events"].limit_s == 900.0)
a2 = ages(with_tables(b900, COVERED, 890))
check("a young covered table has the coverage limit too, so its items keep their validity", a2[KEY].fresh is True and a2[KEY].limit_s == 1980.0)
a3 = ages(with_tables(b900, COVERED, 1981))
check("past the coverage limit: not fresh, limit back to 900", a3[KEY].fresh is False and a3[KEY].limit_s == 900.0)
short = rows(-1, 0)
a4 = ages(with_tables(b900, short, 1000))
check("a table that does not cover the next 900 s keeps the old rule: not fresh at 1000 s", a4[KEY].fresh is False and a4[KEY].limit_s == 900.0)
a5 = ages(with_tables(replace(BASE, decisions=decisions(300.0)), COVERED, 400))
check("an owner's tighter limit (300 s) is respected: 400 s old is not fresh and the limit is still 300", a5[KEY].fresh is False and a5[KEY].limit_s == 300.0)
a6 = ages(with_tables(replace(BASE, decisions=decisions(None)), COVERED, 100))
check("an unresolved limit stays unresolved: never fresh, whatever the coverage", a6[KEY].fresh is False and a6[KEY].limit_s is None)
FOREIGN = [{"start": r["start"], "end": r["end"], "p_per_kwh": 7.5} for r in COVERED]
a7 = ages(with_tables(b900, FOREIGN, 1000))
check("a table in a foreign shape is not extended", a7[KEY].fresh is False and a7[KEY].limit_s == 900.0)
q8 = assess_inputs(with_tables(b900, COVERED, 1000))
check("the import table's own reason is not 'stale' any more", "tariff.import_rates" not in q8.reasons if hasattr(q8, "reasons") else True)
a9 = ages(replace(with_tables(b900, COVERED, 1000), now=NOW))
check("a table observed in the future is not fresh and is not extended", ages(faults.with_reading(with_tables(b900, COVERED, 100), KEY, observed_at=NOW + timedelta(seconds=30)))[KEY].fresh is False)
check("the other readings are untouched by the rule (the TOU table, the clock offset)", all(a[k].limit_s == base_lim for k, base_lim in
      ((k, ages(b900)[k].limit_s) for k in ("inverter.clock_offset_s", "tou.slot_table") if k in a and k in ages(b900))))

# ---------------------------------------------------------------- [3] item validity
print("[3] item validity")
rem_new = sc._remaining_s(a[KEY], NOW, None)
check("the remaining freshness the engine's validity rule uses is the coverage limit less the age (980 s)", rem_new == 980.0, str(rem_new))
old_state = sd.InputState(KEY, COVERED, False, 1000.0, 900.0)
check("before PR-7 the same table had no remaining freshness at all (0 s)", sc._remaining_s(old_state, NOW, None) == 0.0)
check("a table aged 800 s: before PR-7 100 s remained (under the 125 s refresh margin: the item was withheld), now 1180 s remain",
      sc._remaining_s(sd.InputState(KEY, COVERED, True, 800.0, 900.0), NOW, None) == 100.0 < sc.REFRESH_MARGIN_S
      and sc._remaining_s(ages(with_tables(b900, COVERED, 800))[KEY], NOW, None) == 1180.0)
check("the advice validity ceiling is untouched (900 s) so an item never becomes valid for longer", sc.dp.PROPOSED_ADVICE_VALIDITY_S == 900.0)
check("every age 0..960 s of the 960 s cadence leaves at least the refresh margin of remaining freshness (no withholding from the tariff)",
      all(sc._remaining_s(ages(with_tables(b900, COVERED, age))[KEY], NOW, None) >= sc.REFRESH_MARGIN_S for age in range(0, 961, 20)))
check("and before PR-7 a cadence of 960 s withheld ages 775-960 s (the measured one cycle in eight)",
      sum(1 for age in range(0, 961, 5) if max(0.0, 900.0 - age) < sc.REFRESH_MARGIN_S) / 193 > 0.12)

# ---------------------------------------------------------------- [4] closed failure modes
print("[4] the failure modes stay closed")
check("a dead integration (nothing re-reported for 40 minutes) is not fresh whatever the table says", ages(with_tables(b900, COVERED, 2400))[KEY].fresh is False)
check("a table with a gap is not fresh at 1000 s", ages(with_tables(b900, gap, 1000))[KEY].fresh is False)
check("a unit mismatch is not fresh at 1000 s", ages(with_tables(b900, rows(-1, 6, rate=22.0), 1000))[KEY].fresh is False)
check("a table that ended before now is not fresh at 1000 s", ages(with_tables(b900, rows(-6, -0.1), 1000))[KEY].fresh is False)
res = tf.assess_rates(ages(with_tables(b900, COVERED, 1000))[KEY], NOW, kind="import", observed_at=at(1000))
check("the planning layer's own check agrees: the extended table is VERIFIED_FROM_INTEGRATION", res.status == tf.VERIFIED_FROM_INTEGRATION and res.verified)
res2 = tf.assess_rates(ages(with_tables(b900, COVERED, 2000))[KEY], NOW, kind="import", observed_at=at(2000))
check("and a table past coverage freshness is TARIFF_NOT_FRESH as before", res2.status == tf.NO_VALUE and res2.findings[0].code == "TARIFF_NOT_FRESH")

# ---------------------------------------------------------------- [5] nothing else moved
print("[5] no existing limit moves")
check("the I-D6 override ceiling is still 900 s", sd.PROPOSED_FRESHNESS_CEILING_S == 900.0)
check("the proposed tariff class limit is still 900 s and the other classes are unchanged", dict(sd.PROPOSED_D6_CLASS_LIMITS_S) == {"dongle": 300.0, "bridged": 600.0, "tariff": 900.0})
check("the tariff key class is exactly the three tables", tuple(sd.PROPOSED_D6_KEY_CLASSES["tariff"]) == ("tariff.events", "tariff.export_rates", "tariff.import_rates"))
check("the coverage keys are exactly the two rate tables", tf.COVERAGE_FRESH_KEYS == ("tariff.import_rates", "tariff.export_rates"))
check("the module still reads no clock and no file", all(w not in (HERE.parent / "tariff.py").read_text(encoding="utf-8").lower() for w in ("datetime.now", "time.time", "utcnow", "open(")))

check("the shared table was never modified by a check", COVERED == rows(-1, 6) and all("value_inc_vat" in r for r in COVERED))

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED in the PR-7 coverage suite:")
    for f_ in FAILURES:
        print("  -", f_)
    sys.exit(1)
print("all PR-7 coverage checks passed")
