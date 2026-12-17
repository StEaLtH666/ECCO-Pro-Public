"""Ghost wiring, part 2 (WP6, architecture 7.3): the SHADOW comparison of what Intelligence advised for a night against what ran.

The advice log (intelligence/scorecard.py record_advice, installed with Ghost U2) holds every charge-target advice with its window and
target. The Ghost (ghost_compare.py) SIMULATES what the advice would have earned. This module is the plain, factual side: for each
night it sets the advice that was current when the night's charge window opened against the target that was actually used and the
battery level the night ended at.

  match_advice(rows, window_start, window_end)      the latest usable advice issued before the window opened
  compare_night(advice_rows, ran)                   one night's row
  build_block(advice_rows, ran_records, ...)        the bounded, JSON-safe diagnostics block (`ecco-intel-advice-vs-ran/1`)
  nights_from_advice(advice_rows, now, tzinfo)      the finished nights the advice log names (local date, window start, window end)
  end_level(history, window_end)                    the level a window ended at: the highest SOC of its last hour
  ran_records_from_history(history, windows)        start and end SOC of each window from the hourly history (target left unknown)

INTELLIGENCE CONTROLLED NOTHING. The block says what happened beside what was advised; it applies nothing and writes nothing (no
register, no helper, no entity). A "ran" record is whatever the caller knows: the effective Gentle target of the night
(sensor.ecco_gentle_effective_target_soc, HA-107) and its basis when the caller has them, the start and end SOC from the recorder.
Without the target the target comparison is TARGET_UNKNOWN (never guessed) and only the level the night ended at is compared.

THE RULES (each fails closed and says why; no figure is invented):
  * Advice counts for a night only when it is a charge_target row, status OK, with a finite target in 0..100, issued AT OR BEFORE
    the window opened (advice issued later is hindsight and is never matched) and whose own window overlaps the night's window.
    Among those the LATEST issued is the one the owner last saw. A conservative-fallback advice is matched but is told apart
    (FALLBACK_ADVICE): it was not a computed target.
  * The owner's own overrides are not compared as disagreements: Skip tonight is SKIPPED, Prepare for power cut (100 percent by
    rule) is OVERRIDDEN, Hold battery is HELD. The target verdict is never "ran below advice" for a night the owner skipped.
  * FOLLOWED when the target that ran is within TARGET_TOL_PCT of the advice; RAN_ABOVE / RAN_BELOW otherwise.
  * The level the night ended at is compared with the advice target on its own: ADVICE_REACHED within REACH_TOL_PCT, else
    ENDED_ABOVE_ADVICE or ENDED_BELOW_ADVICE; END_UNKNOWN when it was not recorded.

ROW FORMATS. An advice row is read in either of two spellings of the same record: the Scorecard mapping (`issued_at`, `window_start`,
`window_end`, `advice_id` as a number or as text "advice_log:N"; what RuntimeStateStore.advice_rows, Scorecard.advice_records and
tools/advice_export.py return) or the advice_log table's own columns (`issued_utc`, `window_start_utc`, `window_end_utc`). The Scorecard
spelling wins when a row carries both.

Pure: no clock, file, network, store or write. Every threshold is a PROPOSED engineering value (not an owner value) and named.
Extension point (post-v1, nothing built): a `discharge_window` kind and a daytime-Gentle kind would add their own match rule beside
`match_advice`; the block's `kinds` member lists the kinds compared so a later kind is visible without a schema change.
"""

from __future__ import annotations

import json
import math
from datetime import date, datetime, timezone
from typing import Any, Mapping, Sequence

ADVICE_VS_RAN_VERSION = "ecco-advice-vs-ran/1"
SCHEMA = "ecco-intel-advice-vs-ran/1"
KINDS_COMPARED = ("charge_target",)

# PROPOSED engineering constants (not owner values)
TARGET_TOL_PCT = 2.0            # a ran target within this of the advice is FOLLOWED (a whole-point resolution and one rounding step)
REACH_TOL_PCT = 3.0             # a level within this of the advice target is REACHED (an hourly mean SOC has about this much noise)
MAX_NIGHTS = 14
MAX_BYTES = 8192
OVERRIDE_POWER_CUT_PCT = 100.0

# target verdicts
V_FOLLOWED, V_ABOVE, V_BELOW = "FOLLOWED", "RAN_ABOVE_ADVICE", "RAN_BELOW_ADVICE"
V_SKIPPED, V_OVERRIDDEN, V_HELD = "SKIPPED", "OVERRIDDEN", "HELD"
V_NO_ADVICE, V_TARGET_UNKNOWN, V_FALLBACK = "NO_ADVICE_LOGGED", "TARGET_UNKNOWN", "FALLBACK_ADVICE"
TARGET_VERDICTS = (V_FOLLOWED, V_ABOVE, V_BELOW, V_SKIPPED, V_OVERRIDDEN, V_HELD, V_NO_ADVICE, V_TARGET_UNKNOWN, V_FALLBACK)
# reach verdicts
R_REACHED, R_ENDED_ABOVE, R_ENDED_BELOW, R_END_UNKNOWN, R_NOT_ASSESSED = (
    "ADVICE_REACHED", "ENDED_ABOVE_ADVICE", "ENDED_BELOW_ADVICE", "END_UNKNOWN", "NOT_ASSESSED")
REACH_VERDICTS = (R_REACHED, R_ENDED_ABOVE, R_ENDED_BELOW, R_END_UNKNOWN, R_NOT_ASSESSED)
# constant words a caller may give for the basis of the target that ran (anything else is shown as UNKNOWN)
BASES = ("CONFIGURED", "INTENT", "OWNER_ACCEPTED", "POWER_CUT_PREPARE", "UNKNOWN")

# failure reasons of a small block
RS_NO_RECORDS, RS_BAD_INPUT, RS_EXCEPTION, RS_SIZE = "NO_RAN_RECORDS", "BAD_INPUT", "EXCEPTION", "SIZE_BOUND"
RS_NO_ADVICE = "NO_ADVICE_LOGGED"      # the advice log holds no row in the period (the link's reason; not a night's verdict)


def _fin(x: Any) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _pct(x: Any) -> float | None:
    return float(x) if _fin(x) and 0.0 <= x <= 100.0 else None


def _time(x: Any) -> datetime | None:
    """An aware datetime from a datetime or an ISO text WITH an offset; anything else (naive, text, None) is None."""
    if isinstance(x, datetime):
        return x if x.tzinfo is not None and x.utcoffset() is not None else None
    if isinstance(x, str):
        try:
            d = datetime.fromisoformat(x.replace("Z", "+00:00"))
        except ValueError:
            return None
        return d if d.tzinfo is not None and d.utcoffset() is not None else None
    return None


def _iso(d: datetime | None) -> str | None:
    return None if d is None else d.astimezone(timezone.utc).isoformat()


def _r(x: float | None, nd: int = 1) -> float | None:
    return None if x is None else round(float(x), nd)


def _pick(r: Mapping, *keys: str) -> Any:
    """The first of `keys` that `r` carries with a value (the Scorecard spelling is listed first)."""
    for k in keys:
        v = r.get(k)
        if v is not None:
            return v
    return None


def _seq(advice_id: Any) -> int:
    """The ordering number of an advice id: a number as it is, "advice_log:N" as N, anything else -1 (never raises)."""
    if _fin(advice_id):
        return int(advice_id)
    if isinstance(advice_id, str):
        tail = advice_id.rsplit(":", 1)[-1]
        if tail.isdigit() and len(tail) <= 15:
            return int(tail)
    return -1


def _issued(r: Mapping) -> datetime | None:
    return _time(_pick(r, "issued_at", "issued_utc"))


def _window(r: Mapping) -> tuple[datetime | None, datetime | None]:
    return _time(_pick(r, "window_start", "window_start_utc")), _time(_pick(r, "window_end", "window_end_utc"))


def match_advice(rows: Sequence[Mapping], window_start: datetime, window_end: datetime) -> tuple[Mapping | None, int]:
    """(the advice row the owner last saw before the window opened, the number of usable rows that overlapped the window).
    Rows that are not mappings, not charge_target, not OK, without a finite target, issued after the window opened or without a
    window that overlaps are skipped. Ties on the issue time keep the later row (the higher advice_id, then list order)."""
    best, best_key, n = None, None, 0
    for i, r in enumerate(rows or ()):
        if not isinstance(r, Mapping) or r.get("kind") != "charge_target" or r.get("status") != "OK":
            continue
        if _pct(r.get("target_soc_pct")) is None:
            continue
        issued, (ws, we) = _issued(r), _window(r)
        if issued is None or ws is None or we is None or not we > ws or issued > window_start:
            continue
        if not (ws < window_end and we > window_start):
            continue
        n += 1
        key = (issued, _seq(r.get("advice_id")), i)
        if best_key is None or key >= best_key:
            best, best_key = r, key
    return best, n


def compare_night(advice_rows: Sequence[Mapping], ran: Mapping) -> dict:
    """One night's row from the advice rows and one ran record. Never raises for any content (a malformed record is NO window and
    NO comparison, said as such)."""
    ws, we = _time(ran.get("window_start_utc")), _time(ran.get("window_end_utc"))
    out: dict = {"night": ran.get("night") if isinstance(ran.get("night"), str) and len(ran.get("night")) == 10 else None,
                 "advice_target_pct": None, "advice_issued_utc": None, "advice_rows": 0, "conservative_fallback": None,
                 "ran_target_pct": _r(_pct(ran.get("ran_target_pct"))),
                 "target_basis": ran.get("target_basis") if ran.get("target_basis") in BASES else "UNKNOWN",
                 "target_verdict": V_NO_ADVICE, "start_soc_pct": _r(_pct(ran.get("start_soc_pct"))),
                 "end_soc_pct": _r(_pct(ran.get("end_soc_pct"))), "reach_verdict": R_NOT_ASSESSED,
                 "delta_target_pct": None, "delta_end_pct": None}
    adv, n = (match_advice(advice_rows, ws, we) if ws is not None and we is not None and we > ws else (None, 0))
    out["advice_rows"] = n
    if adv is not None:
        target = _pct(adv.get("target_soc_pct"))
        out.update(advice_target_pct=_r(target), advice_issued_utc=_iso(_issued(adv)),
                   conservative_fallback=bool(adv.get("conservative_fallback")))
    owner = "SKIPPED" if ran.get("skipped") is True else ("HELD" if ran.get("hold") is True else None)
    power_cut = ran.get("power_cut_prepare") is True or (out["ran_target_pct"] == OVERRIDE_POWER_CUT_PCT
                                                         and out["target_basis"] == "POWER_CUT_PREPARE")
    if adv is None:
        out["target_verdict"] = V_NO_ADVICE
    elif owner == "SKIPPED":
        out["target_verdict"] = V_SKIPPED
    elif owner == "HELD":
        out["target_verdict"] = V_HELD
    elif power_cut:
        out["target_verdict"] = V_OVERRIDDEN
    elif out["conservative_fallback"]:
        out["target_verdict"] = V_FALLBACK
    elif out["ran_target_pct"] is None:
        out["target_verdict"] = V_TARGET_UNKNOWN
    else:
        d = out["ran_target_pct"] - out["advice_target_pct"]
        out["delta_target_pct"] = _r(d)
        out["target_verdict"] = V_FOLLOWED if abs(d) <= TARGET_TOL_PCT + 1e-9 else (V_ABOVE if d > 0 else V_BELOW)
    # the level the night ended at, against the advice target, on its own
    if adv is None or owner is not None or power_cut:
        out["reach_verdict"] = R_NOT_ASSESSED
    elif out["end_soc_pct"] is None:
        out["reach_verdict"] = R_END_UNKNOWN
    else:
        de = out["end_soc_pct"] - out["advice_target_pct"]
        out["delta_end_pct"] = _r(de)
        out["reach_verdict"] = R_REACHED if abs(de) <= REACH_TOL_PCT + 1e-9 else (R_ENDED_ABOVE if de > 0 else R_ENDED_BELOW)
    return out


def summarise(nights: Sequence[Mapping]) -> dict:
    """Counts by verdict and the mean absolute differences, over the nights given (every figure None when there is nothing)."""
    tv = {v: 0 for v in TARGET_VERDICTS}
    rv = {v: 0 for v in REACH_VERDICTS}
    for n in nights:
        tv[n["target_verdict"]] += 1
        rv[n["reach_verdict"]] += 1
    compared = tv[V_FOLLOWED] + tv[V_ABOVE] + tv[V_BELOW]
    dt = [abs(n["delta_target_pct"]) for n in nights if n["delta_target_pct"] is not None]
    de = [abs(n["delta_end_pct"]) for n in nights if n["delta_end_pct"] is not None]
    return {"nights": len(nights), "target_compared": compared, "target_verdicts": tv, "reach_verdicts": rv,
            "follow_rate": None if compared == 0 else _r(tv[V_FOLLOWED] / compared, 3),
            "mean_abs_target_delta_pct": None if not dt else _r(sum(dt) / len(dt)),
            "mean_abs_end_delta_pct": None if not de else _r(sum(de) / len(de))}


def small_block(status: str, reason: str) -> dict:
    return {"schema": SCHEMA, "version": ADVICE_VS_RAN_VERSION, "read_only": True, "intelligence_controlled_nothing": True,
            "status": status, "reason": reason, "kinds": list(KINDS_COMPARED), "nights": []}


def build_block(advice_rows: Sequence[Mapping], ran_records: Sequence[Mapping]) -> dict:
    """The diagnostics block: one row per ran record (newest MAX_NIGHTS, oldest first) and the summary. Never raises."""
    try:
        return _build(advice_rows, ran_records)
    except Exception:  # noqa: BLE001 - diagnostics must never fail; nothing of the input is kept
        return small_block("ERROR", RS_EXCEPTION)


def _build(advice_rows, ran_records) -> dict:
    if not isinstance(advice_rows, (list, tuple)) or not isinstance(ran_records, (list, tuple)):
        return small_block("ERROR", RS_BAD_INPUT)
    recs = [r for r in ran_records if isinstance(r, Mapping)]
    if not recs:
        return small_block("NO_DATA", RS_NO_RECORDS)
    recs = sorted(recs, key=lambda r: (_time(r.get("window_start_utc")) or datetime.min.replace(tzinfo=timezone.utc)))
    nights = [compare_night(advice_rows, r) for r in recs[-MAX_NIGHTS:]]
    block = {"schema": SCHEMA, "version": ADVICE_VS_RAN_VERSION, "read_only": True, "intelligence_controlled_nothing": True,
             "status": "OK", "reason": None, "kinds": list(KINDS_COMPARED), "summary": summarise(nights), "nights": nights,
             "truncated": False}
    while len(json.dumps(block, separators=(",", ":"), sort_keys=True).encode("utf-8")) > MAX_BYTES:
        if not block["nights"]:
            return small_block("ERROR", RS_SIZE)
        block["nights"] = block["nights"][1:]
        block["truncated"] = True
    return block


def nights_from_advice(advice_rows: Sequence[Mapping], now: datetime, tzinfo: Any,
                       max_nights: int = MAX_NIGHTS) -> list[tuple[date, datetime, datetime]]:
    """The finished nights the advice log names, as [(local date, window start, window end)] oldest first, at most `max_nights`.

    A night is the charge window of a usable charge_target advice (the rules of match_advice: OK, a finite target, a valid window,
    issued at or before the window opened). The night's local date is the date its window opened on, in `tzinfo` (the caller's site
    zone). When several advice rows name windows that open on the same local date the window of the one issued last is kept: it is
    the window the owner last saw. Only windows that have ENDED at `now` are listed (an open window has no end level yet). A night on
    which no advice was logged is not listed: the log is the only source of the window here, so a night without advice is invisible,
    not reported as 'no advice'. Never raises for any row content."""
    now_t = _time(now)
    if now_t is None or tzinfo is None:
        return []
    best: dict[date, tuple] = {}
    for i, r in enumerate(advice_rows or ()):
        if not isinstance(r, Mapping) or r.get("kind") != "charge_target" or r.get("status") != "OK" or _pct(r.get("target_soc_pct")) is None:
            continue
        issued, (ws, we) = _issued(r), _window(r)
        if issued is None or ws is None or we is None or not we > ws or issued > ws or we > now_t:
            continue
        try:
            night = ws.astimezone(tzinfo).date()
        except (ValueError, OverflowError, OSError):
            continue
        key = (issued, _seq(r.get("advice_id")), i)
        if night not in best or key >= best[night][0]:
            best[night] = (key, ws, we)
    out = [(n, v[1], v[2]) for n, v in sorted(best.items())]
    return out[-max_nights:] if max_nights > 0 else []


HOUR_S = 3600


def end_level(history: Any, we: datetime, tol_hours: int = 2) -> float | None:
    """The level a window ended at, from the hourly history: the HIGHEST SOC the hour shows (the hour's maximum, its mean when the
    maximum was not recorded) for the LAST hour inside the window, the hour that contains the second before `we`. Why not the hour that
    contains `we`: that hour lies after the window when it ends on the hour, and the battery's morning load has already pulled its mean
    down; and why not the mean of the last hour: the battery is still rising to its target in it. The maximum is the level the charge
    reached; for a night on which the battery only discharged it overstates the end by at most one hour's discharge. When that hour is
    missing the nearest recorded hour within `tol_hours` is used (an earlier one before a later one); otherwise None, never a guess."""
    t = int(we.timestamp()) - 1
    start = t - t % HOUR_S
    for off in sorted(range(-tol_hours, tol_hours + 1), key=lambda o: (abs(o), o)):
        r = history.get(start + off * HOUR_S)
        if r is None:
            continue
        v = getattr(r, "soc_max", None)
        if not _fin(v):
            v = getattr(r, "soc_mean", None)
        if _fin(v):
            return v
    return None


def ran_records_from_history(history: Any, windows: Sequence[tuple[date | str, datetime, datetime]],
                             tol_hours: int = 2) -> list[dict]:
    """Ran records from the hourly history for windows [(night, start, end)]: the SOC when each window opened (History.soc_at, the mean of
    the hour containing the start, which refuses a reading further than `tol_hours` from the time asked) and the level it ended at
    (end_level), the target left UNKNOWN. A window the history does not cover has no SOC (None), never a guess."""
    out = []
    for night, ws, we in windows:
        if _time(ws) is None or _time(we) is None or not we > ws:
            continue
        s, e = history.soc_at(ws, tol_hours), end_level(history, we, tol_hours)
        out.append({"night": night.isoformat() if isinstance(night, date) else night, "window_start_utc": _iso(ws),
                    "window_end_utc": _iso(we), "ran_target_pct": None, "target_basis": "UNKNOWN",
                    "start_soc_pct": _pct(s), "end_soc_pct": _pct(e)})
    return out


def render_text(block: Mapping) -> str:
    """A compact terminal report of a block (also of one read back from a diagnostics download)."""
    if not isinstance(block, Mapping) or block.get("schema") != SCHEMA:
        return "not an advice-versus-ran block"
    lines = ["Advice versus what ran (SHADOW: Intelligence controlled nothing)"]
    if block.get("status") != "OK":
        lines.append(f"  {block.get('status')}: {block.get('reason')}")
        return "\n".join(lines)
    s = block["summary"]
    lines.append(f"  nights {s['nights']}, target compared {s['target_compared']}, follow rate {s['follow_rate']}, "
                 f"mean target delta {s['mean_abs_target_delta_pct']} points, mean end delta {s['mean_abs_end_delta_pct']} points")
    for n in block["nights"]:
        lines.append(f"  {n['night']}: advice {n['advice_target_pct']} ran {n['ran_target_pct']} ({n['target_basis']}) "
                     f"end {n['end_soc_pct']} -> {n['target_verdict']}, {n['reach_verdict']}")
    return "\n".join(lines)
