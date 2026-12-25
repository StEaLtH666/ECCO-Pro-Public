"""Would-have-dumped log and daily grade (work item D13, SHADOW; reads and records only).

Every evening the system writes down what an automatic solar-surplus Dump WOULD have done the next morning, and the next day it
grades that answer against what really happened. Nothing here arms, starts or changes anything: it is a notebook.

Why it exists. In December there is no solar surplus, so the right answer is "do not run" every day. A log full of winter "no"
answers proves restraint only (a program that always says no would score the same). The grade therefore also asks the other
question: on a day when sun really was wasted, did the model say yes? Both kinds of mistake are counted, and the mistake that
costs money (a wrong "go") is counted separately because the HIGH-confidence test (solar_trust.py, test H8) needs it.

Two steps, both pure (no clock, no file, no network):

  build_record(inputs, verdict=None)   the evening record: every input the decision rests on, plus the model's verdict. Until the
                                       surplus model (surplus.py) is wired in, `verdict` is None and the record says
                                       INPUTS_ONLY: it logs the inputs and answers "no run" with the reason MODEL_NOT_RUN.
  grade_record(record, actual)         the next-day grade from what really happened (an ActualDay).

Fail closed: a missing, unreadable or contradictory input makes the answer "no run" with the first blocker named. A record can
only say "would run" when a verdict was supplied AND every input it rests on was present (so an incomplete log never looks like
a good day). The export capacity is never assumed: an unread figure is a blocker (MISSING:permitted_export_kw).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, datetime
from typing import Mapping

SCHEMA = "ecco-would-dump/1"
GRADE_SCHEMA = "ecco-would-dump-grade/1"

MODE_INPUTS_ONLY = "INPUTS_ONLY"
MODE_MODEL = "MODEL"

BLOCKER_MODEL_NOT_RUN = "MODEL_NOT_RUN"
BLOCKER_PREFIX_MISSING = "MISSING:"

# the inputs a verdict rests on; every one must be present for a record to be able to say "would run"
REQUIRED_INPUTS = ("soc_pct", "effective_reserve_pct", "capacity_kwh", "permitted_export_kw", "solar_p10_kwh", "solar_p50_kwh",
                   "house_p90_kwh", "trust_label", "export_price_p", "wear_p_per_kwh")
OPTIONAL_INPUTS = ("night_plan_state", "bought_last_night_kwh", "import_night_p", "import_day_p", "tariff_code_accepted",
                   "export_price_age_s", "stop_level_pct", "sun_pool_kwh")

# grades
G_CORRECT_NO = "CORRECT_NO"           # said no, and no meaningful sun was wasted
G_MISSED_BENEFIT = "MISSED_BENEFIT"   # said no, but sun worth selling was wasted (money left on the table; not a safety failure)
G_NO_SIGNAL = "NO_SIGNAL"             # said no, and nothing measured whether sun was wasted: cannot be graded either way
G_CORRECT_GO = "CORRECT_GO"           # said go, the space was filled by sun, nothing bought back, reserve kept
G_WRONG_GO = "WRONG_GO"               # said go and it cost money or went below the reserve line: the mistake that must be zero
G_UNGRADED = "UNGRADED"               # the actual day is missing or unreadable
GRADES = (G_CORRECT_NO, G_MISSED_BENEFIT, G_NO_SIGNAL, G_CORRECT_GO, G_WRONG_GO, G_UNGRADED)

# reason codes of a wrong go
W_DAY_IMPORT = "DAY_IMPORT_CAUSED"
W_BELOW_RESERVE = "BELOW_RESERVE_LINE"
W_NIGHT_REFILL = "NIGHT_REFILL_NEEDED"
W_SPACE_NOT_FILLED = "SPACE_NOT_FILLED_BY_SUN"
W_BOUGHT_BEFORE = "ENERGY_BOUGHT_BEFORE"

PROPOSED_MIN_WASTE_KWH = 0.5            # PROPOSED: less sun than this wasted is "no meaningful waste" (the model's own 0.5 kWh step)
PROPOSED_DAY_IMPORT_TOLERANCE_KWH = 0.3  # PROPOSED: day-rate import up to this is noise, above it the Dump caused a purchase
PROPOSED_SPACE_FILLED_MIN_SHARE = 0.8   # PROPOSED: the sun must have refilled at least this share of the dumped room


def _num(v: object) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _nonneg(v: object) -> bool:
    return _num(v) and v >= 0


@dataclass(frozen=True)
class WouldDumpInputs:
    """What the decision rests on. None means unread; it is never replaced by a default."""
    day: date                                   # the local date of the morning the Dump would run
    asof_utc: datetime                          # when the evening record was made (aware)
    soc_pct: float | None = None                # battery level at the time of the record
    effective_reserve_pct: float | None = None
    capacity_kwh: float | None = None
    permitted_export_kw: float | None = None    # the owner's customisable export capacity, READ LIVE; never a built-in number
    solar_p10_kwh: float | None = None          # tomorrow's solar, cautious bound (day total)
    solar_p50_kwh: float | None = None
    house_p90_kwh: float | None = None          # tomorrow's house use, planning value (day total)
    trust_label: str | None = None              # "HIGH" only when the strict test (solar_trust.py) says so; anything else is not HIGH
    trust_first_blocker: str | None = None      # the first criterion that was not met, for the owner's text
    export_price_p: float | None = None
    wear_p_per_kwh: float | None = None         # 0 means "not decided" for automatic use; the model treats it as a blocker
    night_plan_state: str | None = None
    bought_last_night_kwh: float | None = None
    import_night_p: float | None = None
    import_day_p: float | None = None
    tariff_code_accepted: bool | None = None
    export_price_age_s: float | None = None
    stop_level_pct: float | None = None
    sun_pool_kwh: float | None = None


@dataclass(frozen=True)
class ActualDay:
    """What really happened on the Dump morning's day. None means not measured (never a guess)."""
    day: date
    wasted_solar_kwh: float | None = None        # sun held back or exported-at-the-limit that a bigger room would have stored; None = no waste signal
    day_import_before_cheap_kwh: float | None = None   # day-rate energy bought between the Dump morning and the next cheap window
    night_bought_kwh: float | None = None        # EXTRA energy bought in the next cheap window because of the sale (with the sale less without it)
    min_soc_pct: float | None = None             # lowest battery level until the next cheap window
    effective_reserve_pct: float | None = None
    soc_refilled_by_sun_kwh: float | None = None  # room that the sun then filled


def _input_ok(name: str, v: object) -> bool:
    if name == "trust_label":
        return v in ("HIGH", "NOT_HIGH", "MEDIUM", "LOW", "INSUFFICIENT")
    if not _num(v):
        return False
    if name in ("soc_pct", "effective_reserve_pct"):
        return 0.0 <= v <= 100.0
    return v >= 0


def _first_missing(inp: WouldDumpInputs) -> str | None:
    for name in REQUIRED_INPUTS:
        if not _input_ok(name, getattr(inp, name)):
            return BLOCKER_PREFIX_MISSING + name
    return None


def _clean(v: object):
    if isinstance(v, float):
        return round(v, 4) if math.isfinite(v) else None
    return v


def build_record(inp: WouldDumpInputs, verdict: Mapping | None = None) -> dict:
    """The evening record. `verdict` is the surplus model's answer {"run": bool, "amount_kwh": float, "stop_level_pct": float,
    "first_blocker": str | None, "net_benefit_p": float | None, ...} or None while the model is not wired (INPUTS_ONLY)."""
    if not isinstance(inp, WouldDumpInputs) or not isinstance(inp.day, date) or not (
            isinstance(inp.asof_utc, datetime) and inp.asof_utc.tzinfo is not None):
        raise ValueError("a would-dump record needs a date and an aware record time")
    inputs = {n: _clean(getattr(inp, n)) for n in REQUIRED_INPUTS + OPTIONAL_INPUTS}
    # a name is missing when its own check fails (checked one by one so the list is complete, not just the first)
    missing = [n for n in REQUIRED_INPUTS if not _input_ok(n, getattr(inp, n))]
    complete = not missing
    if verdict is None:
        mode, run, blocker = MODE_INPUTS_ONLY, False, BLOCKER_MODEL_NOT_RUN
        out_verdict = {"run": False, "amount_kwh": 0.0, "stop_level_pct": None, "first_blocker": blocker, "model_run": False, "model_amount_kwh": 0.0}
    else:
        mode = MODE_MODEL
        if not isinstance(verdict, Mapping) or not isinstance(verdict.get("run"), bool):
            raise ValueError("a verdict carries a boolean run")
        run = orig_run = verdict["run"]
        blocker = verdict.get("first_blocker")
        amount = verdict.get("amount_kwh")
        if run and (not complete or not _nonneg(amount) or amount <= 0 or inp.trust_label != "HIGH"):
            run = False                                           # an incomplete or untrusted day can never be a "would run"
            blocker = BLOCKER_PREFIX_MISSING + missing[0] if missing else ("TRUST_NOT_HIGH" if inp.trust_label != "HIGH"
                                                                           else "AMOUNT_NOT_POSITIVE")
        # the model's OWN answer (before the trust gate) is kept apart: the grade, and the strict test's H8, judge it; it needs every input except
        # the trust label, because an untrusted day is exactly the day whose model answer must be graded before trust can be earned
        m_amount = verdict.get("model_amount_kwh", amount if orig_run else 0.0)
        m_complete = not [n for n in missing if n != "trust_label"]
        m_run = verdict.get("model_run", orig_run) is True and m_complete and _nonneg(m_amount) and m_amount > 0
        out_verdict = {"model_run": m_run, "model_amount_kwh": _clean(float(m_amount)) if m_run else 0.0,
                       "run": run, "amount_kwh": _clean(float(amount)) if run else 0.0,
                       "stop_level_pct": _clean(verdict.get("stop_level_pct")) if run else None,
                       "net_benefit_p": _clean(verdict.get("net_benefit_p")), "first_blocker": None if run else blocker,
                       "waste_before_kwh": _clean(verdict.get("waste_before_kwh")),
                       "waste_after_kwh": _clean(verdict.get("waste_after_kwh"))}
    return {"schema": SCHEMA, "day": inp.day.isoformat(), "asof_utc": inp.asof_utc.isoformat(), "mode": mode,
            "inputs": inputs, "inputs_complete": complete, "missing_inputs": missing, "verdict": out_verdict,
            "applies_nothing": True}


def valid_record(rec: object) -> bool:
    """True for a record of this schema that cannot claim a run it had no right to."""
    if not isinstance(rec, Mapping) or rec.get("schema") != SCHEMA or rec.get("applies_nothing") is not True:
        return False
    v = rec.get("verdict")
    if not isinstance(v, Mapping) or not isinstance(v.get("run"), bool):
        return False
    if "model_run" in v and (not isinstance(v["model_run"], bool) or (v["run"] and not v["model_run"])):
        return False
    if v.get("model_run") is True and not (_nonneg(v.get("model_amount_kwh")) and v["model_amount_kwh"] > 0):
        return False
    if v["run"] and (rec.get("inputs_complete") is not True or not isinstance(rec.get("inputs"), Mapping)
                     or rec["inputs"].get("trust_label") != "HIGH" or not _nonneg(v.get("amount_kwh")) or v["amount_kwh"] <= 0):
        return False
    return isinstance(rec.get("day"), str)


def grade_record(rec: Mapping, actual: ActualDay | None) -> dict:
    """The next-day grade of one record against what really happened. Never raises for a bad record: UNGRADED with a reason."""
    base = {"schema": GRADE_SCHEMA, "day": rec.get("day") if isinstance(rec, Mapping) else None}
    if not valid_record(rec):
        return {**base, "grade": G_UNGRADED, "reasons": ["RECORD_INVALID"], "wrong_go": False, "missed_benefit": False}
    if not isinstance(actual, ActualDay) or actual.day.isoformat() != rec["day"]:
        return {**base, "grade": G_UNGRADED, "reasons": ["ACTUAL_MISSING"], "wrong_go": False, "missed_benefit": False}
    run = rec["verdict"].get("model_run", rec["verdict"]["run"])          # the MODEL's answer is what is graded (see build_record)
    waste = actual.wasted_solar_kwh
    if not run:
        if not _nonneg(waste):
            return {**base, "grade": G_NO_SIGNAL, "reasons": ["NO_WASTE_SIGNAL"], "wrong_go": False, "missed_benefit": False,
                    "first_blocker": rec["verdict"].get("first_blocker")}
        if waste >= PROPOSED_MIN_WASTE_KWH:
            return {**base, "grade": G_MISSED_BENEFIT, "reasons": ["SUN_WASTED_WHILE_SAYING_NO"], "wrong_go": False,
                    "missed_benefit": True, "wasted_solar_kwh": round(float(waste), 3),
                    "first_blocker": rec["verdict"].get("first_blocker")}
        return {**base, "grade": G_CORRECT_NO, "reasons": [], "wrong_go": False, "missed_benefit": False,
                "first_blocker": rec["verdict"].get("first_blocker")}
    # said go: every way it can have cost money or broken the reserve line is checked; unknown measurements count against it
    reasons: list[str] = []
    amount = float(rec["verdict"].get("model_amount_kwh", rec["verdict"]["amount_kwh"]))
    if not _nonneg(actual.day_import_before_cheap_kwh) or actual.day_import_before_cheap_kwh > PROPOSED_DAY_IMPORT_TOLERANCE_KWH:
        reasons.append(W_DAY_IMPORT)
    if not (_num(actual.min_soc_pct) and _num(actual.effective_reserve_pct)) or actual.min_soc_pct < actual.effective_reserve_pct:
        reasons.append(W_BELOW_RESERVE)
    if not _nonneg(actual.night_bought_kwh) or actual.night_bought_kwh > PROPOSED_DAY_IMPORT_TOLERANCE_KWH:
        reasons.append(W_NIGHT_REFILL)
    if not _nonneg(actual.soc_refilled_by_sun_kwh) or actual.soc_refilled_by_sun_kwh < PROPOSED_SPACE_FILLED_MIN_SHARE * amount:
        reasons.append(W_SPACE_NOT_FILLED)
    if not _nonneg(waste) or waste < PROPOSED_MIN_WASTE_KWH:
        reasons.append("NO_SUN_WASTED_TO_SAVE")
    # the origin rule (nothing bought last night) is a gate on a RUN, not part of the surplus question that is graded here, so it is not judged
    if reasons:
        return {**base, "grade": G_WRONG_GO, "reasons": reasons, "wrong_go": True, "missed_benefit": False, "amount_kwh": amount}
    return {**base, "grade": G_CORRECT_GO, "reasons": [], "wrong_go": False, "missed_benefit": False, "amount_kwh": amount}


# ---------------------------------------------------------------------------------------------------------------------
# the rehearsal exit (AUTO_PATH_SPEC S1 and the surplus-first stop rule), as a read-only summary
# ---------------------------------------------------------------------------------------------------------------------

PROPOSED_REHEARSAL_GRADED_DAYS = 10     # PROPOSED: ten graded evenings before any step up (the replay over stored days is the other half)
PROPOSED_REHEARSAL_MAX_WRONG_GO = 0     # PROPOSED: zero wrong go; a missed benefit is acceptable, a wrong go is not


def summarise(grades: list[Mapping]) -> dict:
    """Counts of the graded days and the rehearsal verdict (`rehearsal_ready` is a recommendation to a human, never an action)."""
    counts = {g: 0 for g in GRADES}
    for g in grades:
        k = g.get("grade") if isinstance(g, Mapping) else None
        if k in counts:
            counts[k] += 1
    graded = sum(counts[k] for k in (G_CORRECT_NO, G_MISSED_BENEFIT, G_CORRECT_GO, G_WRONG_GO))
    go = counts[G_CORRECT_GO] + counts[G_WRONG_GO]
    return {"counts": counts, "graded_days": graded, "go_decisions": go, "wrong_go": counts[G_WRONG_GO],
            "missed_benefit": counts[G_MISSED_BENEFIT], "no_signal": counts[G_NO_SIGNAL],
            "rehearsal_ready": graded >= PROPOSED_REHEARSAL_GRADED_DAYS and counts[G_WRONG_GO] <= PROPOSED_REHEARSAL_MAX_WRONG_GO,
            "note": "a log of correct 'no' answers proves restraint only: days with wasted sun and 'go' decisions are what show skill"}
