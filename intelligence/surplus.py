"""Solar-surplus and net-benefit model for an automatic Dump to Grid (work item D3; ADVICE ONLY, never applied).

Question answered. "If a little battery energy were sold in the early morning, would the sun then refill the space that would
otherwise have been wasted, and would that earn money without ever buying energy back?" Answer: a verdict with a number or, far
more often, "no run" with the FIRST reason. At a flat export price a Dump is worth running only when the battery would otherwise
be full AND the spare sun would be above what the owner may export; most days, and every day in winter, the answer is no.

This module is pure arithmetic over hourly steps. It reads no clock, no file and no network, changes no setting and is called by
nothing that acts. Every limit it uses (the permitted export capacity, the reserve, the prices) is an ARGUMENT, read live by the
caller: no export power, price, battery size or proof level is built into the logic (the PROPOSED numbers below are tolerances of
the model itself and are named as such).

The design follows docs of the 23 Dec 2026 surplus-first specification (section 3, gate G13) with the two blockers of its adversarial
review closed in the arithmetic:

  B1  The value of a Dump is found by simulating the day WITH and WITHOUT it over the same horizon (the end of the Dump to the start
      of the next cheap window). The Dump passes only if the battery ends within END_GAP_TOLERANCE_KWH of the no-Dump level on the
      cautious path, and any shortfall is valued at the DAY import price, never at the cheap night price. A Dump that the sun does
      not refill therefore always fails. (Test: test_a_dump_the_sun_does_not_refill_always_fails.)
  B2  The stop level covers the LARGEST running shortfall (house use at its planning value less sun at its cautious value, summed
      hour by hour) from the end of the Dump to the start of the next cheap window, plus the reserve and the safety margin, not just
      the use until the sun is due. It is the same function (needed_level_pct) the night plan uses for tomorrow's morning level, so
      a Dump can never sell below the level the night plan wants. A day with no hour in which the cautious sun covers the planning
      use has no useful sun, and the answer is no run. The reserve must also hold on a poor-sun path (POOR_SUN_SHARE of the cautious
      sun): a Dump never uses up the margin that a bad forecast would need.

Paths. cautious = house at its planning (p90) value, sun at its cautious (p10) value; central = p50 both; poor = p90 house and a
fraction of the cautious sun. A Dump must pass on the cautious path and still earn on the central path.

Efficiency. The worse of the configured round trip and ROUND_TRIP_FLOOR is used for every conversion (until a measured figure exists).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from typing import Callable, Sequence

# --- PROPOSED tolerances of the model (engineering proposals, not owner values; every one can only make the answer more cautious) ---
AMOUNT_STEP_KWH = 0.5                 # candidate amounts go up in steps of this size
MIN_WASTE_SAVED_KWH = 0.5             # the Dump must save at least this much sun from being wasted (cautious path)
MIN_GAIN_P_PER_KWH = 1.0              # the cautious net benefit after wear must be at least this per kWh sold
END_GAP_TOLERANCE_KWH = 0.2           # review B1: the battery must end the horizon within this of the no-Dump level
GS_SHARE = 0.9                        # at most this share of the genuine surplus may be sold
ROUND_TRIP_FLOOR = 0.85               # the efficiency used is the worse of the configured one and this, until measured
POOR_SUN_SHARE = 0.30                 # review B2: the reserve must also hold when only this share of the cautious sun arrives
BOUGHT_LAST_NIGHT_MAX_KWH = 1.0       # more than this bought into the battery last night: no run (origin rule)
QUESTION_LOAD_MARGIN = 1.15           # the graded surplus QUESTION (H8) uses the middle house use plus this margin, not the planning (p90) value
FEATURE_STOP_MIN_PCT = 10.0           # the Dump feature's own stop-level range (dump_advice.py)
FEATURE_STOP_MAX_PCT = 90.0
MAX_STEP_HOURS = 1.0 + 1e-9           # a step is an hour or less, never a day total
MAX_STEPS = 60
USEFUL_SUN_EPS_KWH = 1e-9

# the reasons, in the order they are judged (the first that fails is the first blocker)
B_TRUST = "TRUST_NOT_HIGH"
B_EXPORT_UNKNOWN = "EXPORT_CAPACITY_UNKNOWN"
B_EXPORT_OFF = "SOLAR_EXPORT_OFF"
B_WEAR = "WEAR_NOT_SET"
B_PRICE = "PRICE_UNUSABLE"
B_INPUT = "INPUT_UNUSABLE"
B_NIGHT_CHARGE = "NIGHT_CHARGE_PLANNED"
B_BOUGHT = "BOUGHT_LAST_NIGHT"
B_SUN_POOL = "SUN_POOL_EMPTY"
B_NO_SUN = "NO_USEFUL_SUN"
B_NO_HEADROOM = "NO_HEADROOM"
B_STOP_RANGE = "STOP_LEVEL_ABOVE_FEATURE_RANGE"
B_NO_SURPLUS = "NO_GENUINE_SURPLUS"
B_NO_WASTE = "NO_WASTE_TO_SAVE"
B_NOT_REFILLED = "NOT_REFILLED_BY_SUN"
B_POOR_SUN = "RESERVE_AT_RISK_ON_POOR_SUN"
B_BENEFIT = "NET_BENEFIT_TOO_LOW"
B_NO_AMOUNT = "NO_AMOUNT_FITS"
ORDER = (B_TRUST, B_EXPORT_UNKNOWN, B_EXPORT_OFF, B_WEAR, B_PRICE, B_INPUT, B_NIGHT_CHARGE, B_BOUGHT, B_SUN_POOL, B_NO_SUN,
         B_NO_HEADROOM, B_STOP_RANGE, B_NO_SURPLUS, B_NO_WASTE, B_NOT_REFILLED, B_POOR_SUN, B_BENEFIT, B_NO_AMOUNT)

TEXT = {
    B_TRUST: "The solar forecast has not earned HIGH confidence, so the energy is kept.",
    B_EXPORT_UNKNOWN: "The permitted export capacity is not set, so the energy is kept.",
    B_EXPORT_OFF: "Solar export is switched off or unread in the inverter, so the energy is kept. Switching it on would be worth more than any Dump.",
    B_WEAR: "No battery wear price has been chosen, so the energy is kept.",
    B_PRICE: "A price is missing, old or from a tariff that has not been accepted, so the energy is kept.",
    B_INPUT: "A reading the sums need is missing or not a number, so the energy is kept.",
    B_NIGHT_CHARGE: "A night charge is planned, so there is no room-making sale.",
    B_BOUGHT: "Energy was bought into the battery last night, so nothing may be sold.",
    B_SUN_POOL: "The battery holds no solar energy of its own to sell.",
    B_NO_SUN: "No hour is forecast in which the cautious sun covers the house, so nothing is sold.",
    B_NO_HEADROOM: "The battery is already at the level it must keep.",
    B_STOP_RANGE: "The level to keep is above what the Dump feature allows.",
    B_NO_SURPLUS: "There is no genuine surplus: the cautious sun does not exceed the house plus the space in the battery.",
    B_NO_WASTE: "On the cautious forecast no sun would be wasted, so room-making would save nothing.",
    B_NOT_REFILLED: "The sun would not refill the space, so the sale would have to be bought back.",
    B_POOR_SUN: "On a poor-sun day the battery would fall below the reserve, so the energy is kept.",
    B_BENEFIT: "The gain after battery wear is too small.",
    B_NO_AMOUNT: "No amount passes every test.",
}


def _num(v: object) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _nonneg(v: object) -> bool:
    return _num(v) and v >= 0


def _aware(t: object) -> bool:
    return isinstance(t, datetime) and t.tzinfo is not None and t.tzinfo.utcoffset(t) is not None


# ---------------------------------------------------------------------------------------------------------------------
# inputs
# ---------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class HourStep:
    """One step (at most an hour) of the horizon. Energies are AC kWh for THIS step, never a day total."""
    start: datetime                 # aware
    hours: float                    # the length of the step, 0 < hours <= 1
    load_p50: float
    load_p90: float
    pv_p10: float
    pv_p50: float
    export_p: float | None = None   # the export price (p per kWh) in this step; None = unknown

    def valid(self) -> bool:
        return (_aware(self.start) and _num(self.hours) and 0 < self.hours <= MAX_STEP_HOURS
                and all(_nonneg(x) for x in (self.load_p50, self.load_p90, self.pv_p10, self.pv_p50))
                and self.load_p90 + 1e-9 >= self.load_p50 and self.pv_p50 + 1e-9 >= self.pv_p10
                and (self.export_p is None or _num(self.export_p)))


@dataclass(frozen=True)
class BatteryParams:
    capacity_kwh: float
    eta_one_way: float              # 0 < eta <= 1, from the worse of the configured and measured round trip
    max_soc_pct: float
    reserve_pct: float              # the EFFECTIVE reserve (a hard floor)
    margin_pct: float               # the safety margin above it
    export_cap_kw: float            # the permitted solar export power (the owner's customisable setting, read live)

    def valid(self) -> bool:
        return (_num(self.capacity_kwh) and self.capacity_kwh > 0 and _num(self.eta_one_way) and 0 < self.eta_one_way <= 1
                and _num(self.max_soc_pct) and 0 < self.max_soc_pct <= 100 and _num(self.reserve_pct) and 0 <= self.reserve_pct < 100
                and _num(self.margin_pct) and 0 <= self.margin_pct <= 20 and _num(self.export_cap_kw) and self.export_cap_kw > 0
                and self.reserve_pct + self.margin_pct < self.max_soc_pct)


def eta_one_way_for(round_trip: float | None, measured_round_trip: float | None = None) -> float | None:
    """sqrt of the WORSE of the configured round trip, the measured one (when there is one) and ROUND_TRIP_FLOOR; None for a bad figure."""
    vals = [v for v in (round_trip, measured_round_trip) if v is not None]
    if not vals or not all(_num(v) and 0.5 <= v <= 1.0 for v in vals):
        return None
    return math.sqrt(min(min(vals), ROUND_TRIP_FLOOR))


def permitted_export_kw(*, owner_kw: float | None, margin_kw: float = 0.0, inverter_limit_kw: float | None = None,
                        measured_setting_kw: float | None = None, solar_export_enabled: bool | None = None) -> tuple[float | None, str | None]:
    """The permitted solar export power: the LOWEST of the owner's figure less its margin, the inverter's limit and the measured
    setting, or (None, reason). Nothing is assumed: an unset owner figure is EXPORT_CAPACITY_UNKNOWN; solar export not confirmed ON
    is SOLAR_EXPORT_OFF (review M5: an off switch would make every spare kWh look wasted); a figure of zero or less is no permission."""
    if solar_export_enabled is not True:
        return None, B_EXPORT_OFF
    if not _num(owner_kw) or not _num(margin_kw) or margin_kw < 0:
        return None, B_EXPORT_UNKNOWN
    cands = [owner_kw - margin_kw]
    for extra in (inverter_limit_kw, measured_setting_kw):
        if extra is not None:
            if not _num(extra):
                return None, B_EXPORT_UNKNOWN
            cands.append(extra)
    v = min(cands)
    return (None, B_EXPORT_UNKNOWN) if v <= 0 else (float(v), None)


# ---------------------------------------------------------------------------------------------------------------------
# the simulation
# ---------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class SimResult:
    end_stored_kwh: float           # battery-side energy at the end
    end_soc_pct: float
    min_soc_pct: float
    wasted_kwh: float               # spare sun above the permitted export once the battery was full
    export_kwh: float
    export_value_p: float | None    # None when a price was unknown in a step that exported
    import_kwh: float               # house energy the grid had to carry because the battery was at its floor
    first_full_index: int | None
    stored_at_first_surplus_kwh: float | None


def simulate(soc_pct: float, steps: Sequence[tuple[float, float, float, float | None]], bp: BatteryParams) -> SimResult:
    """steps: (hours, load_kwh, pv_kwh, export_price) per step. The sun first serves the house, then fills the battery, then is
    exported up to the permitted power; what is left is wasted. A deficit comes from the battery down to the reserve, then from the grid."""
    cap, eta = bp.capacity_kwh, bp.eta_one_way
    top = bp.max_soc_pct / 100.0 * cap
    floor = bp.reserve_pct / 100.0 * cap
    stored = max(0.0, min(top, soc_pct / 100.0 * cap))
    lo = stored
    wasted = exp_kwh = imp = 0.0
    value: float | None = 0.0
    first_full = first_surplus_store = None
    for i, (hours, load, pv, price) in enumerate(steps):
        net = pv - load
        if net >= 0:
            if first_surplus_store is None and net > USEFUL_SUN_EPS_KWH:
                first_surplus_store = stored
            room_ac = max(0.0, (top - stored) / eta)
            charge_ac = min(net, room_ac)
            stored += charge_ac * eta
            spare = net - charge_ac
            if stored >= top - 1e-9 and first_full is None:
                first_full = i
            if spare > 0:
                out = min(spare, bp.export_cap_kw * hours)
                wasted += spare - out
                exp_kwh += out
                if out > 0:
                    value = None if (price is None or value is None) else value + out * price
        else:
            need = -net
            avail_ac = max(0.0, stored - floor) * eta
            use = min(need, avail_ac)
            stored -= use / eta
            imp += need - use
        lo = min(lo, stored)
    return SimResult(stored, stored / cap * 100.0, lo / cap * 100.0, wasted, exp_kwh, value, imp, first_full, first_surplus_store)


def _path(steps: Sequence[HourStep], which: str, poor_share: float = POOR_SUN_SHARE) -> list[tuple[float, float, float, float | None]]:
    if which == "central":
        return [(s.hours, s.load_p50, s.pv_p50, s.export_p) for s in steps]
    if which == "poor":
        return [(s.hours, s.load_p90, s.pv_p10 * poor_share, s.export_p) for s in steps]
    return [(s.hours, s.load_p90, s.pv_p10, s.export_p) for s in steps]


def running_shortfall_kwh(steps: Sequence[HourStep]) -> float:
    """B2: the largest running shortfall, in AC kWh: house at its planning value less sun at its cautious value, summed hour by hour,
    at its worst point. This is how much the battery must hold at the START of the steps for the house never to need the grid before
    the horizon ends (the battery's own ceiling is ignored: it can only make a later surplus smaller, never an earlier deficit)."""
    acc = worst = 0.0
    for s in steps:
        acc += s.load_p90 - s.pv_p10
        worst = max(worst, acc)
    return worst


def needed_level_pct(steps: Sequence[HourStep], bp: BatteryParams) -> float:
    """The battery level that must be held at the START of the steps: reserve + margin + the largest running shortfall as a
    percentage of the battery (rounded UP to a whole percent). The night plan and the Dump use this one function."""
    pct = bp.reserve_pct + bp.margin_pct + running_shortfall_kwh(steps) / bp.eta_one_way / bp.capacity_kwh * 100.0
    return float(math.ceil(pct - 1e-9))


def has_useful_sun(steps: Sequence[HourStep]) -> bool:
    """True when at least one step has the cautious sun covering the planning house use, with something over."""
    return any(s.pv_p10 - s.load_p90 > USEFUL_SUN_EPS_KWH for s in steps)


def genuine_surplus_kwh(steps: Sequence[HourStep], soc_start_pct: float, bp: BatteryParams) -> tuple[float, float]:
    """(genuine surplus, room) in AC kWh: the sum of the hourly excess of cautious sun over the house at its planning value, less
    the room in the battery when that excess starts (no night charge, no Dump), floored at zero. Hour by hour, never a day total."""
    excess = sum(max(0.0, s.pv_p10 - s.load_p90) for s in steps)
    sim = simulate(soc_start_pct, _path(steps, "cautious"), bp)
    st = sim.stored_at_first_surplus_kwh
    room_ac = 0.0 if st is None else max(0.0, (bp.max_soc_pct / 100.0 * bp.capacity_kwh - st) / bp.eta_one_way)
    return max(0.0, excess - room_ac), room_ac


# ---------------------------------------------------------------------------------------------------------------------
# the verdict
# ---------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class DumpRequest:
    soc_start_pct: float | None                 # battery level when the Dump would start (the morning)
    steps: tuple[HourStep, ...]                 # from the end of the Dump to the start of the next cheap window
    battery: BatteryParams | None
    export_price_now_p: float | None            # what a kWh sold now earns
    import_day_p: float | None                  # the day import price (values any shortfall)
    wear_p_per_kwh: float | None                # 0 or None = not decided = no run
    trust_high: bool | None                     # the strict test of solar_trust.py, never the published label
    prices_ok: bool | None                      # prices finite, fresh for the whole horizon, tariff accepted (A4 ecco_auto_value)
    night_charge_planned: bool | None           # the night plan's answer (True = no sale)
    bought_last_night_kwh: float | None         # grid energy into the battery last night (origin rule)
    sun_pool_kwh: float | None                  # solar energy the battery holds that may be sold (solar_pool.py)
    power_kw: float | None = None               # the Dump's request power, when known
    duration_min: float | None = None
    daily_cap_kwh: float | None = None          # the owner's daily cap (None = no cap beyond the other limits)
    permitted_export_error: str | None = None   # a blocker already found when the permitted export was worked out
    min_run_gain_p: float = 0.0                 # stage 3 adds 10 p a run if the owner agrees; 0 = off


@dataclass(frozen=True)
class Candidate:
    amount_kwh: float
    net_cautious_p: float | None
    net_central_p: float | None
    waste_saved_kwh: float
    end_gap_kwh: float
    extra_import_kwh: float
    min_soc_cautious_pct: float
    min_soc_poor_pct: float
    passes: bool
    failed: tuple[str, ...]


@dataclass(frozen=True)
class SurplusVerdict:
    run: bool
    amount_kwh: float
    stop_level_pct: float | None                # the battery level the Dump may sell down to (rounded UP)
    needed_level_pct: float | None              # the B2 level that must be kept at the start of the horizon
    first_blocker: str | None
    blockers: tuple[str, ...]
    genuine_surplus_kwh: float | None
    room_kwh: float | None
    waste_before_kwh: float | None
    waste_after_kwh: float | None
    net_benefit_p: float | None                 # cautious path
    net_benefit_central_p: float | None
    end_gap_kwh: float | None
    reasons: tuple[str, ...]                    # plain English, first blocker first
    candidates: tuple[Candidate, ...] = field(default_factory=tuple)
    # the model's OWN answer, before the trust gate: what it would say if the sun had earned HIGH. The would-have-dumped log grades THIS (the
    # strict test's H8 needs graded go decisions, which would never exist if only trusted days were logged); `run` stays False without trust.
    model_run: bool = False
    model_amount_kwh: float = 0.0

    def as_record_verdict(self) -> dict:
        """The mapping would_dump.build_record expects."""
        return {"run": self.run, "amount_kwh": self.amount_kwh if self.run else 0.0,
                "stop_level_pct": self.stop_level_pct if self.run else None, "net_benefit_p": self.net_benefit_p,
                "first_blocker": self.first_blocker, "waste_before_kwh": self.waste_before_kwh,
                "waste_after_kwh": self.waste_after_kwh, "model_run": self.model_run, "model_amount_kwh": self.model_amount_kwh,
                "model_stop_level_pct": self.stop_level_pct if self.model_run else None}


def _no(blockers: list[str], **kw) -> SurplusVerdict:
    ordered = tuple(b for b in ORDER if b in blockers)
    first = ordered[0]
    base = dict(run=False, amount_kwh=0.0, stop_level_pct=None, needed_level_pct=None, genuine_surplus_kwh=None, room_kwh=None,
                waste_before_kwh=None, waste_after_kwh=None, net_benefit_p=None, net_benefit_central_p=None, end_gap_kwh=None,
                candidates=())
    base.update(kw)
    return SurplusVerdict(first_blocker=first, blockers=ordered, reasons=tuple(TEXT[b] for b in ordered), **base)


def evaluate(req: DumpRequest) -> SurplusVerdict:
    """The verdict for one request. Never raises for any value: every unusable input is a blocker and the answer is no run.

    Two answers are kept apart. `run` is the full answer: every gate, the trust gate and the origin gates (nothing bought, a sun pool, no night
    charge planned) included. `model_run` is the SURPLUS QUESTION alone: with the sun trusted and the origin gates set aside, would selling a
    little now be refilled by sun that would otherwise be wasted, at a gain, with the reserve kept? The would-have-dumped log grades that question
    every day (for the strict test's H8), because a day on which the origin gates say no would otherwise never give a decision to grade and the
    sun could never earn HIGH. `model_run` is for the log and its grade, never for action: only `run` can ever be acted on."""
    if not isinstance(req, DumpRequest):
        return _no([B_INPUT])
    full = _evaluate(replace(req, trust_high=True))
    cap = req.battery.capacity_kwh if isinstance(req.battery, BatteryParams) and req.battery.valid() else 0.0
    # the SURPLUS QUESTION of the strict test's H8 ("P10 surplus with a 15 percent margin"): the cautious sun against the middle house use plus a
    # margin. It is milder than the planning value the full answer uses, so it gives decisions to grade on days the full answer refuses; a go here
    # that proves right says nothing about acting, and the full answer is only ever stricter.
    q_steps = tuple(replace(t, load_p90=max(t.load_p50, t.load_p50 * QUESTION_LOAD_MARGIN)) if isinstance(t, HourStep) and t.valid() else t
                    for t in (req.steps if isinstance(req.steps, (tuple, list)) else ()))
    question = _evaluate(replace(req, trust_high=True, night_charge_planned=False, bought_last_night_kwh=0.0, sun_pool_kwh=cap, steps=q_steps))
    # a go of the full answer is always a go of the question (the full answer is the stricter one on the origin gates, but not always the milder
    # on the load, so the two are joined: what could be acted on is always among the decisions that are graded)
    q_run = full.run or question.run
    q_amount = full.amount_kwh if full.run else (question.amount_kwh if question.run else 0.0)
    if req.trust_high is True:
        return replace(full, model_run=q_run, model_amount_kwh=q_amount)
    bl = [B_TRUST] + list(full.blockers)
    ordered = tuple(b for b in ORDER if b in bl)
    return SurplusVerdict(run=False, amount_kwh=0.0, stop_level_pct=full.stop_level_pct if full.run else None, needed_level_pct=full.needed_level_pct,
                          first_blocker=ordered[0], blockers=ordered, genuine_surplus_kwh=full.genuine_surplus_kwh, room_kwh=full.room_kwh,
                          waste_before_kwh=full.waste_before_kwh, waste_after_kwh=full.waste_after_kwh, net_benefit_p=full.net_benefit_p,
                          net_benefit_central_p=full.net_benefit_central_p, end_gap_kwh=full.end_gap_kwh,
                          reasons=tuple(TEXT[b] for b in ordered), candidates=full.candidates, model_run=q_run, model_amount_kwh=q_amount)


def _evaluate(req: DumpRequest) -> SurplusVerdict:
    bl: list[str] = []
    if req.permitted_export_error:
        bl.append(req.permitted_export_error if req.permitted_export_error in TEXT else B_EXPORT_UNKNOWN)
    if req.trust_high is not True:
        bl.append(B_TRUST)
    if not (_num(req.wear_p_per_kwh) and req.wear_p_per_kwh > 0):
        bl.append(B_WEAR)
    if req.prices_ok is not True or not _num(req.export_price_now_p) or not _num(req.import_day_p) or req.import_day_p < 0:
        bl.append(B_PRICE)
    if req.night_charge_planned is not False:
        bl.append(B_NIGHT_CHARGE)
    if not _nonneg(req.bought_last_night_kwh):
        bl.append(B_BOUGHT)
    elif req.bought_last_night_kwh > BOUGHT_LAST_NIGHT_MAX_KWH:
        bl.append(B_BOUGHT)
    if not _nonneg(req.sun_pool_kwh) or req.sun_pool_kwh < AMOUNT_STEP_KWH:
        bl.append(B_SUN_POOL)
    bp = req.battery
    steps = tuple(req.steps) if isinstance(req.steps, (tuple, list)) else ()
    usable = (bp is not None and bp.valid() and _num(req.soc_start_pct) and 0 <= req.soc_start_pct <= 100 and 0 < len(steps) <= MAX_STEPS
              and all(isinstance(s, HourStep) and s.valid() for s in steps)
              and all(a.start < b.start for a, b in zip(steps, steps[1:])))
    if not usable:
        bl.append(B_INPUT)
        return _no(bl)
    assert bp is not None
    soc0 = float(req.soc_start_pct)
    needed = needed_level_pct(steps, bp)
    if not has_useful_sun(steps):
        bl.append(B_NO_SUN)
    stop_floor = float(max(needed, FEATURE_STOP_MIN_PCT))
    if needed > FEATURE_STOP_MAX_PCT:
        bl.append(B_STOP_RANGE)
    if soc0 <= stop_floor + 1e-9:
        bl.append(B_NO_HEADROOM)
    gs, room = genuine_surplus_kwh(steps, soc0, bp)
    base_c = simulate(soc0, _path(steps, "cautious"), bp)
    if gs <= 0:
        bl.append(B_NO_SURPLUS)
    if base_c.wasted_kwh < MIN_WASTE_SAVED_KWH:
        bl.append(B_NO_WASTE)
    info = dict(needed_level_pct=needed, genuine_surplus_kwh=round(gs, 3), room_kwh=round(room, 3),
                waste_before_kwh=round(base_c.wasted_kwh, 3))
    if bl:
        return _no(bl, **info)

    # candidate amounts
    eta, cap = bp.eta_one_way, bp.capacity_kwh
    limits = [GS_SHARE * gs, float(req.sun_pool_kwh), (soc0 - stop_floor) / 100.0 * cap * eta]
    if _nonneg(req.power_kw) and _nonneg(req.duration_min) and req.power_kw > 0 and req.duration_min > 0:
        limits.append(min(req.power_kw, bp.export_cap_kw) * req.duration_min / 60.0)
    if _nonneg(req.daily_cap_kwh):
        limits.append(float(req.daily_cap_kwh))
    a_max = math.floor(min(limits) / AMOUNT_STEP_KWH + 1e-9) * AMOUNT_STEP_KWH
    base_m = simulate(soc0, _path(steps, "central"), bp)
    cands: list[Candidate] = []
    n = int(round(a_max / AMOUNT_STEP_KWH))
    for k in range(1, n + 1):
        a = k * AMOUNT_STEP_KWH
        s0 = soc0 - a / eta / cap * 100.0
        dc = simulate(s0, _path(steps, "cautious"), bp)
        dm = simulate(s0, _path(steps, "central"), bp)
        dp = simulate(s0, _path(steps, "poor"), bp)
        failed: list[str] = []
        waste_saved = base_c.wasted_kwh - dc.wasted_kwh
        end_gap = max(0.0, (base_c.end_stored_kwh - dc.end_stored_kwh) * eta)
        extra_imp = max(0.0, dc.import_kwh - base_c.import_kwh)

        def net(base: SimResult, dump: SimResult) -> float | None:
            if base.export_value_p is None or dump.export_value_p is None:
                return None
            lost = base.export_value_p - dump.export_value_p
            gap = max(0.0, (base.end_stored_kwh - dump.end_stored_kwh) * eta)
            imp = max(0.0, dump.import_kwh - base.import_kwh)
            return (req.export_price_now_p * a - lost - req.import_day_p * (imp + gap) - req.wear_p_per_kwh * a)
        nc, nm = net(base_c, dc), net(base_m, dm)
        if waste_saved < MIN_WASTE_SAVED_KWH - 1e-9:
            failed.append(B_NO_WASTE)
        if end_gap > END_GAP_TOLERANCE_KWH + 1e-9 or extra_imp > 1e-9:
            failed.append(B_NOT_REFILLED)
        # B2: on a poor-sun day the house must never need the grid because of the sale (the battery never reaches the reserve), and on
        # the cautious path the sale must not take the battery below the reserve plus margin where the day without it stayed above
        if dp.import_kwh > 1e-9 or (dc.min_soc_pct < bp.reserve_pct + bp.margin_pct - 1e-9
                                    and dc.min_soc_pct < base_c.min_soc_pct - 1e-9):
            failed.append(B_POOR_SUN)
        if nc is None or nm is None or nc < max(MIN_GAIN_P_PER_KWH * a, req.min_run_gain_p) - 1e-9 or nm <= 0:
            failed.append(B_BENEFIT)
        cands.append(Candidate(a, None if nc is None else round(nc, 2), None if nm is None else round(nm, 2), round(waste_saved, 3),
                               round(end_gap, 3), round(extra_imp, 3), round(dc.min_soc_pct, 2), round(dp.min_soc_pct, 2),
                               not failed, tuple(failed)))
    ok = [c for c in cands if c.passes]
    if not ok:
        why = [b for b in ORDER if any(b in c.failed for c in cands)] or [B_NO_AMOUNT]
        return _no(why if cands else [B_NO_AMOUNT], candidates=tuple(cands), **info)
    best = max(ok, key=lambda c: (round(c.net_cautious_p or 0.0, 2), -c.amount_kwh))
    s_after = soc0 - best.amount_kwh / eta / cap * 100.0
    stop = float(math.ceil(max(s_after, stop_floor) - 1e-9))
    dc = simulate(s_after, _path(steps, "cautious"), bp)
    return SurplusVerdict(run=True, amount_kwh=best.amount_kwh, stop_level_pct=stop, needed_level_pct=needed, first_blocker=None,
                          blockers=(), genuine_surplus_kwh=round(gs, 3), room_kwh=round(room, 3),
                          waste_before_kwh=round(base_c.wasted_kwh, 3), waste_after_kwh=round(dc.wasted_kwh, 3),
                          net_benefit_p=best.net_cautious_p, net_benefit_central_p=best.net_central_p,
                          end_gap_kwh=best.end_gap_kwh, reasons=(), candidates=tuple(cands))


# ---------------------------------------------------------------------------------------------------------------------
# building steps from the cycle's hourly view (daily_plan.HourlyView)
# ---------------------------------------------------------------------------------------------------------------------

def steps_from_hourly(load: Callable[[datetime], float], pv: Callable[[datetime], float], load_hi: float, pv_lo: float,
                      start: datetime, end: datetime, export_price_p: Callable[[datetime], float | None] | float | None = None
                      ) -> tuple[HourStep, ...]:
    """Hour steps in [start, end) from per-hour p50 callables (as daily_plan.HourlyView: kWh of the full hour starting at an aware
    hour boundary). load_hi is p90 / p50 of the load and pv_lo is p10 / p50 of the sun. A partial first or last hour is scaled by its
    share. Returns () for a bad range or an hour whose figure is unusable (the caller then has no steps, and the verdict is INPUT_UNUSABLE)."""
    if not (_aware(start) and _aware(end)) or not end > start or (end - start) > timedelta(hours=MAX_STEPS):
        return ()
    if not (_num(load_hi) and load_hi >= 1.0 and _num(pv_lo) and 0.0 <= pv_lo <= 1.0):
        return ()
    out: list[HourStep] = []
    t = start.replace(minute=0, second=0, microsecond=0)
    while t < end:
        a, b = max(t, start), min(t + timedelta(hours=1), end)
        frac = (b - a).total_seconds() / 3600.0
        if frac > 0:
            try:
                l50, p50 = float(load(t)), float(pv(t))
            except (TypeError, ValueError, ZeroDivisionError):
                return ()
            if not (_nonneg(l50) and _nonneg(p50)):
                return ()
            price = export_price_p(a) if callable(export_price_p) else export_price_p
            out.append(HourStep(a, frac, l50 * frac, l50 * load_hi * frac, p50 * pv_lo * frac, p50 * frac,
                                float(price) if _num(price) else None))
        t += timedelta(hours=1)
    return tuple(out)
