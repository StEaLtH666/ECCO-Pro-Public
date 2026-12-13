"""The scoring block of the diagnostics download, from the integration's own data (no homeassistant import; runs in the executor, never
on the event loop). Read-only: it reads, it scores, it returns a dict. It writes nothing, calls no service, adds no entity, changes no
contract, applies nothing and gives no control authority; the block appears only in the diagnostics download, under the top-level key
`scoring` (a sibling of `ghost`, never inside it: the Ghost block's schema is pinned).

    scoring_block(job, store) -> dict       (never raises: a failure is a small block with a status and a constant reason)
    unavailable(reason) -> dict             the small block for a failure before any computation
    error_block(exc) -> dict                the small block for an exception (its class name only, never its message)

It carries two sub-blocks, each with its own schema, status and bound, each failing on its own:

  `solar_input`     the PV forecast the plan rests on against what the roof made, every day (intelligence/solar_input.py, WP6 7.3):
                    forecast versus actual, the factor in use (the model ratio, capped at 1.00), how it relates to the scored ratio. The
                    forecast sources are labelled by POSITION (FORECAST_1, FORECAST_2, ...), never by the site file's source name.
                    Curtailment is not known from the hourly recorder history, so the block says `curtailment_known: false`, and the
                    winter tree-shade model's season call is not available here (it needs per-array samples that only the offline
                    tools hold), so the season check reads NOT_ASSESSED. The PV skill gate stays HELD; nothing is applied.
  `advice_vs_ran`   for each finished night the advice log names, the advice that was current when the night's charge window opened
                    against the battery level the night ended at (intelligence/advice_vs_ran.py). The target that ran is not recorded
                    anywhere this module can read for a past night, so the target verdict is TARGET_UNKNOWN (never guessed) and only
                    the level reached is compared. A night on which no advice was logged is not listed (the log is the only source of
                    the window here).

Where it is computed, and why there. LAZILY, when the owner downloads the diagnostics, from data the coordinator already holds: the last
cycle's EngineJob (without its recorder rows), the recorder statistics the coordinator caches for the slot, turned into a History by a
THROW-AWAY HistoryReuse (the coordinator's own reused history is never touched and no recorder read happens), and the logged advice read
through RuntimeStateStore.advice_rows (SQLite mode=ro; the slot cycle writes the log, this module only reads it). So it adds nothing to
the poll, refresh or slot cycles: its cost is paid by the download only, in the executor, with a time budget (PROPOSED_SCORING_BUDGET_S)
and one job at a time. The history is as of the LAST cycle (the block says so: as_of).

The block carries dates, kWh, ratios, percentages, constant words and position labels only: never an entity id, a coordinate, a source
name, an advice id or an exception message. Its numbers ARE site-derived behaviour (daily PV, SOC), and TO_REDACT does not remove them:
review a download before sharing it.

PROPOSED (engineering suggestion, NOT an owner value): PROPOSED_SCORING_BUDGET_S.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta

from intelligence import advice_vs_ran, solar_input
from intelligence.pv import PvModel, actual_pv_kwh
from intelligence.timeutil import local_date, zone

from . import engine_link

SCHEMA = "ecco-intel-scoring-diagnostics/1"
PROPOSED_SCORING_BUDGET_S = 20.0              # the download waits at most this long for the scoring block (then: TIME_BUDGET)
ADVICE_LOOKBACK_DAYS = advice_vs_ran.MAX_NIGHTS + 3     # advice issued up to three days before a night's window can still be in force

# the constant reason codes of a small block (a test pins that the coordinator's own fallback uses the same words)
R_NO_CYCLE, R_NO_STATISTICS, R_BUSY, R_BUDGET = "NO_CYCLE_YET", "NO_STATISTICS_READ", "BUSY", "TIME_BUDGET"
R_ADVICE_LOG, R_IMPORT, R_EXCEPTION = "ADVICE_LOG_UNREADABLE", "IMPORT_FAULT", "EXCEPTION"
REASONS = (R_NO_CYCLE, R_NO_STATISTICS, R_BUSY, R_BUDGET, R_ADVICE_LOG, R_IMPORT, R_EXCEPTION)


def _small(status: str, reason: str, **extra) -> dict:
    out = {"schema": SCHEMA, "read_only": True, "intelligence_controlled_nothing": True, "applies_nothing": True, "status": status,
           "reason": reason, "solar_input": None, "advice_vs_ran": None}
    out.update(extra)
    return out


def unavailable(reason: str) -> dict:
    """The block of a failure before any computation (UNAVAILABLE and a constant reason code)."""
    return _small("UNAVAILABLE", reason if reason in REASONS else R_EXCEPTION)


def error_block(exc: BaseException) -> dict:
    """The block of an exception: its class name only (never its message, which could hold a site value)."""
    name = type(exc).__name__
    return _small("ERROR", R_EXCEPTION, error_type=name if name.isidentifier() and len(name) <= 40 else "UNKNOWN")


def scoring_block(job: engine_link.EngineJob | None, store) -> dict:
    """The diagnostics block for `job` (the last cycle's job, its `statistics` set by the caller) and the state store. Never raises."""
    try:
        return _block(job, store)
    except Exception as exc:  # noqa: BLE001 - diagnostics must never fail the download; only the exception class is kept
        return error_block(exc)


def _block(job: engine_link.EngineJob | None, store) -> dict:
    if job is None:
        return unavailable(R_NO_CYCLE)
    now = job.now
    _rows, _truncated, history, _newest_end, pv_history, _parsed, _reused = engine_link.HistoryReuse().history(job)
    if history is None:
        return unavailable(R_NO_STATISTICS)
    tz_name = job.site_facts.tz
    zi = zone(tz_name)
    asof = local_date(now, zi)
    out = _small("OK", None, as_of=now.isoformat())
    out["solar_input"] = _solar(history, pv_history, job.base_cfg, tz_name, asof)
    out["advice_vs_ran"] = _advice(history, store, now, zi)
    return out


def _solar(history, pv_history, base_cfg, tz_name: str, asof) -> dict:
    """The solar input sub-block (never raises): the forecast sources by position label, the daily actuals from the hourly history."""
    try:
        names = sorted(str(k) for k in (pv_history or {}))[:solar_input.MAX_SOURCES]
        by_name = {n: pv_history[n] for n in names if n in pv_history}
        labels = {n: f"FORECAST_{i + 1}" for i, n in enumerate(names)}
        forecasts = {labels[n]: by_name[n] for n in names if n in by_name}
        days = [asof - timedelta(days=k) for k in range(1, solar_input.WINDOW_DAYS + 1)]
        actuals = {}
        for d in days:
            a = actual_pv_kwh(history, d, tz_name)
            if a is not None:
                actuals[d] = a
        model = PvModel(history, replace(base_cfg, tz=tz_name), {n: by_name[n] for n in names if n in by_name})
        ratios = {labels[n]: model.ratio(n, asof) for n in names if n in by_name}
        return solar_input.build_block(forecasts, actuals, asof=asof, model_ratios=ratios, curtailed=frozenset(), shade_call=None,
                                       curtailment_known=False)
    except Exception:  # noqa: BLE001 - a fault of the solar scoring is a small block; the advice sub-block and the download stand
        return solar_input.small_block("ERROR", R_EXCEPTION)


def _advice(history, store, now: datetime, zi) -> dict:
    """The advice-versus-ran sub-block (never raises): the advice log's finished nights against the SOC the hourly history shows."""
    try:
        rows = store.advice_rows(now - timedelta(days=ADVICE_LOOKBACK_DAYS), now + timedelta(days=1))
    except Exception:  # noqa: BLE001 - an unreadable log is not an empty one
        return advice_vs_ran.small_block("UNAVAILABLE", R_ADVICE_LOG)
    try:
        if not rows:
            return advice_vs_ran.small_block("NO_DATA", advice_vs_ran.RS_NO_ADVICE)
        nights = advice_vs_ran.nights_from_advice(rows, now, zi)
        return advice_vs_ran.build_block(rows, advice_vs_ran.ran_records_from_history(history, nights))
    except Exception:  # noqa: BLE001 - a fault of the comparison is a small block
        return advice_vs_ran.small_block("ERROR", R_EXCEPTION)
