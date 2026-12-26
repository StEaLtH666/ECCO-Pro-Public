"""The solar coordination wiring: the notebook in the slot cycle, the one energy plan record, and the strict solar test on the stored days.

EVERYTHING HERE IS OFF. Three module switches, each False, none set by this code (a test or an explicit, reviewed, owner-approved edit sets one):

  solar_feed.SOLAR_RECORD_ENABLED       the notebook steps (work items D2 and D13): the PV forecasts as issued (evening and dawn), the 5-minute
                                        solar record (every cycle), the evening would-have-dumped record and its next-day grade, the retention
  plan_link.PLAN_ENABLED_DEFAULT        the plan capture: the cycle builds the ONE energy plan record and the read-only source sensor shows it
  solar_coord.STRICT_TRUST_ENABLED_DEFAULT   the strict HIGH solar test (solar_trust.py) is connected, read only, to the stored scored days

With all three OFF, build() returns None and the coordinator touches none of this: no job, no file, no entity, no state read. With a switch on, the
module only RECORDS and DISPLAYS: nothing here writes a setting, arms anything or reads an entity that is not named in the site file. The plan is
advice and display only (the record says so and the package re-checks it); the strict test can only ever withhold sun credit.

The optional hourly forecast source block of the site file (a sibling of `shadow_runtime`; ABSENT MEANS DISABLED):

    "solar_forecast_hourly": {"sources": {"<name>": {"entity": "sensor.x", "attribute": "<attribute>", "format": "solcast_periods" | "wh_period",
                                                      "fetched_attribute": "<attribute holding the provider's own fetch time>" (optional)}},
                              "planning_source": "<name>"}

`solcast_periods` reads a list of {period_start, pv_estimate, pv_estimate10, pv_estimate90}; `wh_period` a mapping {ISO time: Wh}. The planning source
(default: the first name in alphabetical order) is the forecast the strict test scores; the other sources feed only the two-source agreement test (H5).
Two sources must be two DIFFERENT entities, and for the agreement test to mean anything they must come from two different providers (round 3,
review SC-9: two attributes of one entity are refused, because one provider always agrees with itself).
A refused block is reported by field path only (never a value) and disables the forecast part, never anything else.

How old a forecast really is (round 3, review SC-3): a source is stored only when its entity says when it was last refreshed: the optional
`fetched_attribute` (a time the provider itself writes), else the state's own last_reported, else last_updated. The stored issue time is THAT time, not
the slot time, and a source with no such time, one in the future, or one older than the strict test's own age limit is refused (STATE_STALE), so a
forecast that stopped refreshing is never stored again as new. A restart of Home Assistant resets last_reported and last_updated, so a provider time
(`fetched_attribute`) is the stronger proof where the provider has one.

THE LIMIT OF THAT PROOF (round 4, R3B-SC-2). Without a `fetched_attribute`, last_reported (or last_updated) proves only that the ENTITY WAS WRITTEN, not
that the provider fetched a new forecast: an integration that re-writes its state on a timer from cached data would look fresh for ever (not just for 18
hours after a restart). This module cannot tell the two apart, so it does not hide the weakness: every verdict of the strict test carries a note
(FORECAST_FRESHNESS_WEAK) naming the sources that count for the decision day and have no fetched_attribute, and the diagnostics list the proof each
source has (PROVIDER_FETCH_TIME or STATE_WRITE_TIME). The note never changes the label. BEFORE THE STRICT SWITCH IS TURNED ON the owner decides: name a
`fetched_attribute` for every source that counts towards HIGH (and check in a supervised look that the provider really writes it), or accept the weaker
proof knowingly. Nothing here has been checked against a real provider's behaviour.

Which day is judged (round 3, review SC-1): the strict test is asked about the day whose sun the plan spends, the local date of the charge window's
end, which the cycle passes in (shadow_cycle._judged_day). It is never a day guessed from the clock. A cycle that cannot name the day gets NOT_HIGH.

What the strict test can and cannot know today (honest limits, each a fail-closed default):
  * it scores a day only when a forecast as issued before the day, and the 5-minute record of the day, both exist (a day with gaps is not scored);
  * the held-back signal (H7) has NO source yet, the would-have-dumped MODEL needs the owner's live export capacity and prices (H8), and the
    weather and the shade verdicts (H5, H6) have no source: until the hooks below are given, those tests are INSUFFICIENT_DATA and the label is never HIGH;
  * `Hooks` carries the five optional readers a later, approved step can supply; the defaults are all None.

Pure: no homeassistant import, no file, no clock (every time is an argument); every store call goes through RuntimeStateStore's own methods.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta, timezone
from typing import Any, Callable, Mapping

from intelligence import solar_record as srec
from intelligence import solar_trust as strust
from intelligence import would_dump as wd
from intelligence.advisory_contract import ItemStatus, SystemStatus
from intelligence.timeutil import day_bounds, local_date, local_wall, zone

from . import plan_link, solar_feed, sources

UTC = timezone.utc
STRICT_TRUST_ENABLED_DEFAULT = False
BLOCK = "solar_forecast_hourly"
PROOF_PROVIDER = "PROVIDER_FETCH_TIME"         # the source names an attribute in which the provider writes its own fetch time
PROOF_STATE_WRITE = "STATE_WRITE_TIME"         # the weak proof: only the time Home Assistant last wrote the entity's state (R3B-SC-2)
WEAK_PROOF_CODE = "FORECAST_FRESHNESS_WEAK"    # the first word of the note a verdict carries when a counted source has only the weak proof
FORMATS = ("solcast_periods", "wh_period")
ATTRIBUTE_PATTERN = r"[A-Za-z][A-Za-z0-9_]{0,63}"
MAX_SOURCES = 4                                # a safety cap on the block (not an owner value)
ISSUE_SLOTS_LOCAL = ((21, 30), (6, 0))         # PROPOSED: the forecasts are stored at the evening slot and the dawn slot (the notebook's own words)
DAILY_SLOT_LOCAL = (6, 0)                      # PROPOSED: the grade of the finished days, and the retention, run once a day at this slot
DUMP_RECORD_SLOT_LOCAL = (21, 30)              # PROPOSED: the would-have-dumped record is made once, at the evening slot
GRADE_DAYS_BACK = 6                            # PROPOSED: the daily job grades records of the last this many days
LOOKBACK_DAYS = 400                            # PROPOSED: the scored days reach back this far (the go window is 365 days)
MIN_KNOWN_SHARE = 0.90                         # PROPOSED: the share of the daylight buckets that must be recorded for a solar total to count
PV_MAX_GAP_BUCKETS = 6                         # PROPOSED: ... and no run of missing daylight buckets longer than this (30 minutes)
HOUSE_MIN_KNOWN_SHARE = 0.98                   # PROPOSED: the share of the whole day's buckets that must be recorded for a house-use total (review SC-5)
HOUSE_MAX_GAP_BUCKETS = 3                      # PROPOSED: ... and no run of missing buckets longer than this (15 minutes): the evening peak is never skipped
SOLAR_NOON_UTC_HOUR = 12                       # PROPOSED: the site is in Great Britain, so the sun is highest about 12:00 UTC (a quarter of an hour either way)
FUTURE_TOLERANCE_S = 120                       # PROPOSED: a refresh time this far ahead of the cycle is still a clock difference; more is refused
BUCKET_S = 300
RECORD_FIELDS = ("pv_w", "house_w", "grid_w", "soc_pct")


def flags() -> dict:
    """The three switches as they are now (read at start-up by build)."""
    return {"record": solar_feed.SOLAR_RECORD_ENABLED is True, "plan": plan_link.PLAN_ENABLED_DEFAULT is True,
            "strict_trust": STRICT_TRUST_ENABLED_DEFAULT is True}


# ---------------------------------------------------------------------------------------------------------------------
# the optional site-file block (absent = disabled)
# ---------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class ForecastSource:
    name: str
    entity: str
    attribute: str
    fmt: str
    fetched_attribute: str | None = None     # an attribute that holds the provider's own fetch time (optional)


@dataclass(frozen=True)
class ForecastMap:
    sources: tuple[ForecastSource, ...] = ()
    planning: str | None = None
    problem: str | None = None          # a field path and a fixed phrase, never a value from the site file

    @property
    def enabled(self) -> bool:
        return bool(self.sources)

    def entity_ids(self) -> tuple[str, ...]:
        return tuple(sorted({s.entity for s in self.sources}))


def proof_kind(src: ForecastSource) -> str:
    """Which proof of freshness a source has: the provider's own fetch time (a `fetched_attribute` is named) or only the state's write time (weak)."""
    return PROOF_PROVIDER if src.fetched_attribute is not None else PROOF_STATE_WRITE


def weak_proof_note(names: Any) -> str:
    """The note a strict-test verdict carries (R3B-SC-2): plain words, source names only (never an entity id or a value)."""
    return (f"{WEAK_PROOF_CODE}: {', '.join(sorted(names))} count as fresh only because Home Assistant wrote their state recently, which is weak proof: an "
            "integration that re-writes cached data on a timer looks fresh for ever. Name a fetched_attribute in the site file where the provider writes its own fetch time.")


def _doc(k: object) -> bool:
    return isinstance(k, str) and k.startswith("_")


def parse_forecast_sources(profile: object) -> ForecastMap:
    """The strict reader of the optional `solar_forecast_hourly` block. No block, or a profile that is not an object: disabled with no problem.
    A refused block: disabled, with the field path and a fixed phrase as `problem` (never the offending value)."""
    if not isinstance(profile, Mapping) or BLOCK not in profile:
        return ForecastMap()

    def refuse(text: str) -> ForecastMap:
        return ForecastMap(problem=f"{BLOCK}{text}")

    block = profile[BLOCK]
    if not isinstance(block, Mapping):
        return refuse(": must be an object")
    if any(not _doc(k) and k not in ("sources", "planning_source") for k in block):
        return refuse(": an unknown key (expected sources and planning_source)")
    raw = block.get("sources")
    if not isinstance(raw, Mapping):
        return refuse(".sources: must be an object of source name -> {entity, attribute, format}")
    out: list[ForecastSource] = []
    entities: set[str] = set()
    for i, (name, spec) in enumerate((kv for kv in raw.items() if not _doc(kv[0])), start=1):
        what = f".sources[{i}]"
        if not (isinstance(name, str) and re.fullmatch(srec.SOURCE_PATTERN, name)):
            return refuse(f"{what}: not a plain source name")
        if not isinstance(spec, Mapping) or any(not _doc(k) and k not in ("entity", "attribute", "format", "fetched_attribute") for k in spec):
            return refuse(f"{what}: must be an object with entity, attribute, format and optionally fetched_attribute only")
        entity, attribute, fmt = spec.get("entity"), spec.get("attribute"), spec.get("format")
        fetched = spec.get("fetched_attribute")
        if not sources.valid_entity_id(entity):
            return refuse(f"{what}.entity: not a valid entity id (a placeholder left in the site file?)")
        if not (isinstance(attribute, str) and re.fullmatch(ATTRIBUTE_PATTERN, attribute)):
            return refuse(f"{what}.attribute: not a plain attribute name")
        if fmt not in FORMATS:
            return refuse(f"{what}.format: one of {list(FORMATS)}")
        if fetched is not None and not (isinstance(fetched, str) and re.fullmatch(ATTRIBUTE_PATTERN, fetched)):
            return refuse(f"{what}.fetched_attribute: not a plain attribute name")
        if entity in entities:
            return refuse(f"{what}: the same entity as an earlier source (two sources must be two different providers)")
        entities.add(entity)
        out.append(ForecastSource(name, entity, attribute, fmt, fetched))
    if not out:
        return refuse(".sources: names no source")
    if len(out) > MAX_SOURCES:
        return refuse(f".sources: at most {MAX_SOURCES} sources")
    names = sorted(s.name for s in out)
    if len(set(names)) != len(names):
        return refuse(".sources: a source name is repeated")
    planning = block.get("planning_source", names[0])
    if planning not in names:
        return refuse(".planning_source: must name one of the sources")
    return ForecastMap(tuple(sorted(out, key=lambda s: s.name)), planning)


def read_forecast(src: ForecastSource, view: object, tz_name: str) -> tuple[list[dict], list[str]]:
    """The hourly rows of one source from the state view the coordinator copied, or ([], [problem codes]). An unavailable or unknown state is
    never read (its attributes may be old); a payload with any bad value is refused whole by the parsers. Never raises."""
    if not isinstance(view, Mapping):
        return [], ["STATE_MISSING"]
    st = view.get("state")
    if not isinstance(st, str) or st in sources.HA_NO_STATE:
        return [], ["STATE_UNAVAILABLE"]
    attrs = view.get("attributes")
    if not isinstance(attrs, Mapping) or src.attribute not in attrs:
        return [], ["ATTRIBUTE_MISSING"]
    try:
        if src.fmt == "solcast_periods":
            return srec.parse_solcast_periods(attrs[src.attribute], tz_name)
        return srec.parse_wh_period(attrs[src.attribute], tz_name)
    except Exception:  # noqa: BLE001 - a payload that cannot be read is no forecast
        return [], ["PARSE_ERROR"]


def _aware_time(v: object) -> datetime | None:
    """A timezone-aware time from a datetime or an ISO text, as UTC; anything else is None."""
    try:
        t = datetime.fromisoformat(v) if isinstance(v, str) else v
    except ValueError:
        return None
    if not isinstance(t, datetime) or t.tzinfo is None or t.tzinfo.utcoffset(t) is None:
        return None
    return t.astimezone(UTC)


def state_time(src: ForecastSource, view: object, now: datetime) -> tuple[datetime | None, str | None]:
    """(when the source was last refreshed, None) or (None, "STATE_STALE"). The time is the provider's own fetch time when the block names a
    `fetched_attribute`, else the state's last_reported, else its last_updated. Missing, unreadable, more than FUTURE_TOLERANCE_S ahead of `now`, or
    older than the strict test's own forecast age limit: STALE (round 3, review SC-3). A time a little ahead of `now` is clipped to `now`.
    WEAK WITHOUT a `fetched_attribute` (R3B-SC-2): last_reported proves only that the entity was written, not that the provider fetched anything new; see
    proof_kind and the note a verdict carries."""
    if not isinstance(view, Mapping) or not isinstance(now, datetime):
        return None, "STATE_STALE"
    if src.fetched_attribute is not None:
        attrs = view.get("attributes")
        t = _aware_time(attrs.get(src.fetched_attribute)) if isinstance(attrs, Mapping) else None
    else:
        t = next((x for x in (_aware_time(view.get("last_reported")), _aware_time(view.get("last_updated"))) if x is not None), None)
    if t is None:
        return None, "STATE_STALE"
    age_s = (now.astimezone(UTC) - t).total_seconds()
    if age_s < -FUTURE_TOLERANCE_S or age_s > float(strust.PROPOSED["max_forecast_age_h"]) * 3600.0:
        return None, "STATE_STALE"
    return min(t, now.astimezone(UTC)).replace(microsecond=0), None


def read_issue(src: ForecastSource, view: object, tz_name: str, now: datetime) -> tuple[list[dict], list[str], datetime | None]:
    """(rows, [], issue time) of one source, or ([], [problem code], None): read_forecast plus the freshness proof of state_time. This is what the
    notebook step stores: the issue time is the source's own refresh time, never the slot time. Never raises."""
    rows, problems = read_forecast(src, view, tz_name)
    if problems:
        return [], problems, None
    issued, why = state_time(src, view, now)
    if issued is None:
        return [], [why or "STATE_STALE"], None
    return rows, [], issued


# ---------------------------------------------------------------------------------------------------------------------
# the optional readers a later, approved step can supply (all default to None: nothing is read, nothing is guessed)
# ---------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Hooks:
    held_back: Callable[[Mapping], bool | None] | None = None            # (states) -> was solar throttled right now (None = no signal)
    settings: Callable[[Mapping], Mapping] | None = None                 # (states) -> the owner's live settings: permitted_export_kw, export_price_p, wear_p_per_kwh, ...
    verdict: Callable[[wd.WouldDumpInputs], Mapping | None] | None = None  # (inputs) -> the surplus model's answer (None: the model is not run, INPUTS_ONLY)
    actual_day: Callable[[Mapping], wd.ActualDay | None] | None = None    # (a stored record) -> what really happened (None: not measured yet: the grade stays empty and is tried again)
    decision_extras: Callable[[Any, date], Mapping] | None = None         # (cycle inputs, day) -> rain_or_heavy_cloud, shade_no_change, path_coverage


WOULD_DUMP_EXTRA_KEYS = ("permitted_export_kw", "export_price_p", "wear_p_per_kwh", "import_night_p", "import_day_p", "tariff_code_accepted",
                         "export_price_age_s", "stop_level_pct", "sun_pool_kwh", "bought_last_night_kwh")


def _fc(env: object, key: str):
    for f in getattr(env, "forecasts", ()):
        if f.key == key:
            return f
    return None


def would_dump_inputs(day: date, asof: datetime, env: object, plan: Mapping | None, sample: Mapping, cfg: object, extra: Mapping | None) -> wd.WouldDumpInputs:
    """The evening record's inputs from the cycle's own pieces: tomorrow's sun and house use from the published forecasts, the battery level from
    the sample, the reserve and capacity from the configuration, the trust label from the plan. Everything else the cycle does not read (the
    owner's export capacity, the prices) comes only from the optional `settings` hook; without it those inputs are None and the record says so."""
    pv, load = _fc(env, "pv_tomorrow"), _fc(env, "predicted_day_load")
    ok = lambda f: f is not None and f.status == ItemStatus.OK  # noqa: E731
    reserve = capacity = None
    if cfg is not None:
        try:
            reserve, capacity = float(cfg.effective_reserve(None, None).effective_pct), float(cfg.battery_capacity_kwh)
        except Exception:  # noqa: BLE001
            reserve = capacity = None
    solar = (plan or {}).get("solar") if isinstance(plan, Mapping) else None
    high = isinstance(solar, Mapping) and solar.get("confidence") == strust.HIGH
    kw = {k: v for k, v in (extra or {}).items() if k in WOULD_DUMP_EXTRA_KEYS}
    return wd.WouldDumpInputs(
        day=day, asof_utc=asof, soc_pct=sample.get("soc_pct"), effective_reserve_pct=reserve, capacity_kwh=capacity,
        solar_p10_kwh=pv.p10 if ok(pv) else None, solar_p50_kwh=pv.value if ok(pv) else None, house_p90_kwh=load.p90 if ok(load) else None,
        trust_label="HIGH" if high else "NOT_HIGH", trust_first_blocker=(solar or {}).get("first_blocker") if isinstance(solar, Mapping) else None,
        night_plan_state=plan.get("status") if isinstance(plan, Mapping) else None, **kw)


# ---------------------------------------------------------------------------------------------------------------------
# the strict solar test on the stored days (read only)
# ---------------------------------------------------------------------------------------------------------------------

def _z(t: datetime) -> str:
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _kwh(rows, field_name: str, n_field: str) -> float:
    return sum(r[field_name] * BUCKET_S / 3600.0 / 1000.0 for r in rows if r.get(n_field, 0) > 0 and r.get(field_name) is not None)


def _floor_bucket(t: datetime) -> datetime:
    return t.replace(minute=t.minute - t.minute % 5, second=0, microsecond=0)


def _coverage(rows: list[dict], n_field: str, t0: datetime, t1: datetime) -> tuple[int, int, int]:
    """(buckets recorded, buckets in the span, the longest run of missing buckets) over the 5-minute buckets of [t0, t1). A bucket is recorded when
    its own count for that signal is above zero. A span with no bucket in it has total 0."""
    total = round((t1 - t0).total_seconds() / BUCKET_S)
    z0, z1 = _z(t0), _z(t1)
    seen = sorted({round((datetime.fromisoformat(r["bucket_utc"]) - t0).total_seconds() / BUCKET_S)
                   for r in rows if z0 <= r["bucket_utc"] < z1 and r.get(n_field, 0) > 0})
    seen = [i for i in seen if 0 <= i < total]
    longest, prev = 0, -1
    for i in seen:
        longest = max(longest, i - prev - 1)
        prev = i
    return len(seen), total, max(longest, total - 1 - prev) if total > 0 else 0


def day_measurement(rows: list[dict], day: date, tz) -> dict:
    """What the 5-minute record says about one finished local day, None meaning not measured (never zero):
      * the solar total, only when the whole DAYLIGHT of that date (the hours around solar noon that the sun is up for, srec.daylight_hours) is
        recorded for at least MIN_KNOWN_SHARE of its buckets with no run of missing buckets longer than PV_MAX_GAP_BUCKETS (round 3, review SC-6:
        a day recorded only from 09:00 to 15:00 is not a measured day; its total would be far too low and would flatter 'same as lately');
      * the house-use total, only when at least HOUSE_MIN_KNOWN_SHARE of the whole day's buckets are recorded with no run of missing buckets longer
        than HOUSE_MAX_GAP_BUCKETS, and then each missing bucket is filled at the day's HIGHEST recorded house power, so the total errs high, never
        low (round 3, review SC-5: a skipped evening peak made the day look cheaper to run than it was, which makes the house-use test easier to pass);
      * a solar total with a few missing buckets is scaled up by the missing share (at most 10 percent, runs of at most 30 minutes);
      * the held-back share, only with a real signal (srec.held_back_share)."""
    start, end = day_bounds(day, tz)
    half = timedelta(hours=srec.daylight_hours(day) / 2.0)
    noon = datetime(day.year, day.month, day.day, SOLAR_NOON_UTC_HOUR, tzinfo=UTC)
    w0, w1 = max(_floor_bucket(noon - half), start), min(_floor_bucket(noon + half), end)
    pv_known, pv_n, pv_gap = _coverage(rows, "pv_n", w0, w1) if w1 > w0 else (0, 0, 0)
    h_known, h_n, h_gap = _coverage(rows, "house_n", start, end)
    pv_ok = pv_n > 0 and pv_known >= MIN_KNOWN_SHARE * pv_n and pv_gap <= PV_MAX_GAP_BUCKETS
    house_ok = h_n > 0 and h_known >= HOUSE_MIN_KNOWN_SHARE * h_n and h_gap <= HOUSE_MAX_GAP_BUCKETS
    house_peak = max((r["house_w"] for r in rows if r.get("house_n", 0) > 0 and r.get("house_w") is not None), default=0.0)
    return {"pv_kwh": _kwh(rows, "pv_w", "pv_n") * pv_n / pv_known if pv_ok else None,
            "house_kwh": _kwh(rows, "house_w", "house_n") + max(0.0, house_peak) * (h_n - h_known) * BUCKET_S / 3600.0 / 1000.0 if house_ok else None,
            "curtailed_share": srec.held_back_share(rows)}


def _as_issued(store, source: str, day: date, before: datetime) -> dict | None:
    """The newest forecast of `source` for `day` issued at or before `before`: {issued, p50, p10} (None when none, or when the list was part of a day)."""
    got = store.forecast_issued_as_of(source, day, before)
    if not got or any(g.get("partial_day") for g in got):
        return None
    lows = [g.get("kwh_low") for g in got]
    return {"issued": got[0]["issued_utc"], "p50": sum(g["kwh"] for g in got), "p10": sum(lows) if all(x is not None for x in lows) else None}


def scored_days(store, fmap: ForecastMap, tz_name: str, decision_day: date, lookback_days: int = LOOKBACK_DAYS, *,
                now: datetime) -> list[strust.ScoredDay]:
    """The FINISHED days before `decision_day`, scored from the notebook (READ ONLY): the planning source's forecast as it was issued before each
    day, the day's measured solar and house use, yesterday's solar as 'same as lately', the held-back share, and the would-have-dumped record and
    its grade. A day with nothing in the notebook is still listed (all None) and so counts for nothing. A day that has not ended at `now` is not
    listed at all (round 3, review SC-7: in the evening the decision day is tomorrow and today is still running)."""
    tz = zone(tz_name)
    first = decision_day - timedelta(days=lookback_days)
    recs = {r["day"]: r for r in store.would_dump_rows(first, decision_day)}
    out: list[strust.ScoredDay] = []
    prev_actual = None
    d = first
    while d < decision_day:
        start, end = day_bounds(d, tz)
        if end > now:
            break
        meas = day_measurement(store.solar_5min_rows(start, end), d, tz)
        fc = _as_issued(store, fmap.planning, d, start) if fmap.planning else None
        rec = recs.get(d.isoformat())
        verdict = (rec or {}).get("record", {}).get("verdict") if rec else None
        grade = ((rec or {}).get("grade_detail") or {}) if rec else {}
        out.append(strust.ScoredDay(
            day=d, leaf_season=strust.leaf_season_of(d),
            forecast_p50_kwh=None if fc is None else fc["p50"], forecast_p10_kwh=None if fc is None else fc["p10"],
            actual_kwh=meas["pv_kwh"], persistence_kwh=prev_actual, curtailed_share=meas["curtailed_share"],
            go=None if verdict is None else bool(verdict.get("model_run", verdict.get("run"))),
            go_wrong=(grade.get("wrong_go") if grade.get("grade") in (wd.G_CORRECT_GO, wd.G_WRONG_GO) else None) if rec else None,
            load_p90_kwh=((rec or {}).get("record", {}).get("inputs") or {}).get("house_p90_kwh") if rec else None,
            load_actual_kwh=meas["house_kwh"]))
        prev_actual = meas["pv_kwh"]
        d += timedelta(days=1)
    return out


class StoredTrust:
    """The strict test's provider (shadow_cycle.STRICT_TRUST_PROVIDER): (cycle inputs, day) -> solar_trust.TrustVerdict, from the stored days.
    READ ONLY. `day` is the day whose sun the plan spends, named by the cycle (shadow_cycle._judged_day): this provider never works it out from the
    clock (round 3, review SC-1), and without a day it says NOT_HIGH. The finished days are scored again whenever the decision day, the local date
    or any would-have-dumped grade changes, and are kept between (review SC-7); the decision day's own conditions (forecast age, the sources, the
    optional weather and shade readers) are worked out at every call. Runs in the engine's thread."""

    judges_a_day = True                    # the engine passes the day as the second argument (shadow_cycle._strict_trust_high)

    def __init__(self, store, fmap: ForecastMap, tz_name: str, hooks: Hooks | None = None, *, stage: int = 2,
                 lookback_days: int = LOOKBACK_DAYS) -> None:
        self.store, self.fmap, self.tz_name = store, fmap, tz_name
        self.hooks = hooks or Hooks()
        self.stage, self.lookback_days = stage, lookback_days
        self._cache: tuple[tuple, list[strust.ScoredDay]] | None = None
        self.calls = 0
        self.scored_runs = 0
        self.weak_sources: tuple[str, ...] = ()      # the sources the last verdict named as weak (R3B-SC-2)
        self._decision_weak: tuple[str, ...] = ()

    def decision(self, inputs: Any, day: date, now: datetime) -> strust.DecisionDay:
        """The decision day's own conditions. The forecast's age is the OLDEST age among the sources that have a forecast for the day (review
        SC-2): a second source that stopped updating can never vouch for a fresh first one. The sources that count and rest on the state's write time only
        (R3B-SC-2) are left in `_decision_weak` for the verdict's note; `__call__` resets it first, so a replaced `decision` can never leave a stale list."""
        dd, weak = self._decision_parts(inputs, day, now)
        self._decision_weak = weak
        return dd

    def _decision_parts(self, inputs: Any, day: date, now: datetime) -> tuple[strust.DecisionDay, tuple[str, ...]]:
        """(the decision day, the names of the counted sources whose freshness rests on the state's write time only: R3B-SC-2)."""
        ages: list[float] = []
        kwh: list[float] = []
        weak: list[str] = []
        planning_seen = False
        for s in self.fmap.sources:
            fc = _as_issued(self.store, s.name, day, now)
            if fc is None:
                continue
            if proof_kind(s) != PROOF_PROVIDER:
                weak.append(s.name)
            kwh.append(fc["p50"])
            ages.append((now - datetime.strptime(fc["issued"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)).total_seconds() / 3600.0)
            planning_seen = planning_seen or s.name == self.fmap.planning
        extra: Mapping = {}
        if self.hooks.decision_extras is not None:
            try:
                extra = self.hooks.decision_extras(inputs, day) or {}
            except Exception:  # noqa: BLE001 - a reader that fails proves nothing
                extra = {}
        dd = strust.DecisionDay(season=strust.leaf_season_of(day), forecast_age_h=max(ages) if (ages and planning_seen) else None, sources_kwh=tuple(kwh),
                                rain_or_heavy_cloud=extra.get("rain_or_heavy_cloud"), shade_no_change=extra.get("shade_no_change"),
                                path_coverage=extra.get("path_coverage"))
        return dd, tuple(sorted(weak))

    def _not_high(self, text: str) -> strust.TrustVerdict:
        return strust.TrustVerdict(strust.NOT_HIGH, self.stage, {}, (), (), "DAY_UNKNOWN", text, (), 0)

    def __call__(self, inputs: Any, day: date | None = None) -> strust.TrustVerdict:
        self.calls += 1
        self.weak_sources = ()
        if not isinstance(day, date):
            return self._not_high("the day whose sun is spent was not named")
        now = inputs.now.astimezone(UTC)
        first = day - timedelta(days=self.lookback_days)
        graded = tuple((r["day"], r.get("grade"), r.get("graded_utc")) for r in self.store.would_dump_rows(first, day))
        key = (day, local_date(now, zone(self.tz_name)), graded)
        if self._cache is None or self._cache[0] != key:
            self._cache = (key, scored_days(self.store, self.fmap, self.tz_name, day, self.lookback_days, now=now))
            self.scored_runs += 1
        self._decision_weak = ()
        dd = self.decision(inputs, day, now)
        weak = self._decision_weak
        verdict = strust.assess(self._cache[1], day, dd, stage=self.stage)
        self.weak_sources = weak
        # R3B-SC-2: the weakness is part of the output, never the label: a counted source with only the state's write time as proof is named in a note
        return replace(verdict, notes=verdict.notes + (weak_proof_note(weak),)) if weak else verdict


# ---------------------------------------------------------------------------------------------------------------------
# the coordination: what the coordinator holds
# ---------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class StepInput:
    """Plain data for one notebook step (made on the event loop, used in the executor)."""
    kind: str
    slot: datetime
    at: datetime
    sample: Mapping
    views: Mapping[str, Any]
    env: Any
    plan: Mapping | None
    cfg: Any
    extra: Mapping
    held_back: bool | None


@dataclass
class Coordination:
    store: Any
    tz_name: str
    record: bool
    plan: bool
    strict: bool
    forecast_map: ForecastMap
    hooks: Hooks = field(default_factory=Hooks)
    capture: plan_link.PlanCapture | None = None
    provider: StoredTrust | None = None
    # a step that raises or times out is counted by the coordinator (coord_failures, coord_timeouts), not here: this object never sees it
    counters: dict = field(default_factory=lambda: {"steps": 0, "samples": 0, "forecasts": 0, "forecast_refusals": 0, "would_dump": 0, "grades": 0,
                                                   "plan_changes": 0})
    last: dict = field(default_factory=dict)

    @property
    def record_enabled(self) -> bool:
        return self.record

    def _local(self, t: datetime) -> tuple[int, int]:
        loc = t.astimezone(zone(self.tz_name))
        return loc.hour, loc.minute

    def issue_due(self, slot: datetime) -> bool:
        return self.record and self.forecast_map.enabled and self._local(slot) in ISSUE_SLOTS_LOCAL

    # --- the plan --------------------------------------------------------------------------------------------------------
    def plan_for(self, env: object) -> dict | None:
        """The capture's plan, only when it was made in the very cycle that made `env` (a late result of an abandoned cycle never rides along)."""
        plan = self.capture.last_plan if self.capture is not None else None
        gen = getattr(env, "generated_at", None)
        if not isinstance(plan, dict) or not isinstance(gen, datetime):
            return None
        try:
            return plan if datetime.fromisoformat(plan["generated_at"]) == gen else None
        except (KeyError, TypeError, ValueError):
            return None

    def plan_payload(self, env: object) -> tuple[str, dict]:
        """(state, attributes) of the source sensor for the envelope just published: NO_PLAN while the envelope carries no number (starting, paused,
        stale, failed), otherwise what plan_link.source_payload says about this cycle's own plan."""
        if getattr(env, "status", None) in SystemStatus.NULL:
            return plan_link.source_payload(None)
        return plan_link.source_payload(self.plan_for(env))

    # --- one notebook step -----------------------------------------------------------------------------------------------
    def prepare(self, kind: str, slot: datetime, at: datetime, states: Mapping, views: Mapping, env: object, cfg: object, entity_map: object) -> StepInput:
        sample = solar_feed.sample_from_states(entity_map, states) if entity_map is not None else {}
        held = None
        extra: Mapping = {}
        for hook, name in ((self.hooks.held_back, "held_back"), (self.hooks.settings, "settings")):
            if hook is None:
                continue
            try:
                v = hook(states)
            except Exception:  # noqa: BLE001 - a reader that fails gives no signal
                v = None
            if name == "held_back":
                held = v if isinstance(v, bool) else None
            else:
                extra = v if isinstance(v, Mapping) else {}
        return StepInput(kind, slot, at, sample, dict(views), env, self.plan_for(env), cfg, extra, held)

    def run_step(self, inp: StepInput) -> dict:
        """The executor side: every write of the step, each isolated (the store never raises). Returns small codes only."""
        res: dict = {"sample": "none", "forecasts": {}, "would_dump": "n/a", "graded": 0, "retention": "n/a"}
        if inp.sample:
            fields = {k: v for k, v in inp.sample.items() if k in RECORD_FIELDS}
            if inp.held_back is not None:
                fields["held_back"] = inp.held_back
            r = self.store.record_solar_sample(inp.at, **fields)
            res["sample"] = "ok" if r.get("ok") else str(r.get("error"))
            self.counters["samples"] += 1 if r.get("ok") else 0
        if inp.kind == "SLOT" and self.issue_due(inp.slot):
            for s in self.forecast_map.sources:
                rows, problems, issued = read_issue(s, inp.views.get(s.entity), self.tz_name, inp.at)
                if problems:
                    res["forecasts"][s.name] = problems[0]
                    self.counters["forecast_refusals"] += 1
                    continue
                r = self.store.record_forecast_issue(issued, s.name, rows)
                res["forecasts"][s.name] = "ok" if r.get("ok") else str(r.get("error"))
                self.counters["forecasts"] += 1 if r.get("ok") else 0
                self.counters["forecast_refusals"] += 0 if r.get("ok") else 1
        if inp.kind == "SLOT" and self._local(inp.slot) == DUMP_RECORD_SLOT_LOCAL and inp.env is not None:
            res["would_dump"] = self._would_dump(inp)
        if inp.kind == "SLOT" and self._local(inp.slot) == DAILY_SLOT_LOCAL:
            res["graded"] = self._grade(inp.at)
            r = self.store.enforce_solar_retention(inp.at)
            res["retention"] = "ok" if r.get("ok") else str(r.get("error"))
        self.counters["steps"] += 1
        self.last = res
        return res

    def _would_dump(self, inp: StepInput) -> str:
        day = local_date(inp.slot, zone(self.tz_name)) + timedelta(days=1)       # the morning the Dump would run
        try:
            wi = would_dump_inputs(day, inp.at, inp.env, inp.plan, inp.sample, inp.cfg, inp.extra)
            verdict = self.hooks.verdict(wi) if self.hooks.verdict is not None else None
            rec = wd.build_record(wi, verdict)
        except Exception:  # noqa: BLE001 - no record is no record; nothing else depends on it
            return "NOT_BUILT"
        r = self.store.record_would_dump(rec, inp.at)
        if not r.get("ok"):
            return str(r.get("error"))
        self.counters["would_dump"] += 1 if r.get("result") else 0
        return "written" if r.get("result") else "already_recorded"

    def _grade(self, now: datetime) -> int:
        """The next-day grade of every MODEL record of the last days that has none (an INPUTS_ONLY record asked no question, so it has no grade). The
        actual day comes only from the optional `actual_day` hook, never a guess. While the actual day is not measured (no hook, or it says None) the
        grade is left EMPTY and tried again the next morning (round 3, review SC-8): a wrong go whose reading arrived a day late must still be
        found. UNGRADED is written only on the last morning of the look-back, when the record would otherwise leave it for good."""
        today = local_date(now, zone(self.tz_name))
        n = 0
        for r in self.store.would_dump_rows(today - timedelta(days=GRADE_DAYS_BACK), today):
            if r.get("grade") is not None or r.get("mode") != wd.MODE_MODEL:
                continue
            try:
                actual = self.hooks.actual_day(r) if self.hooks.actual_day is not None else None
                if actual is None and (today - date.fromisoformat(r["day"])).days < GRADE_DAYS_BACK:
                    continue
                g = wd.grade_record(r["record"], actual)
            except Exception:  # noqa: BLE001
                continue
            w = self.store.record_would_dump_grade(date.fromisoformat(r["day"]), g, now)
            if w.get("ok") and w.get("result"):
                n += 1
        self.counters["grades"] += n
        return n

    def diagnostics(self) -> dict:
        return {"flags": {"record": self.record, "plan": self.plan, "strict_trust": self.strict},
                "forecast_sources": len(self.forecast_map.sources), "forecast_block_problem": self.forecast_map.problem,
                "forecast_freshness_proof": {s.name: proof_kind(s) for s in self.forecast_map.sources},
                "strict_trust_weak_proof": None if self.provider is None else list(self.provider.weak_sources),
                "counters": dict(self.counters), "last_step": dict(self.last),
                "strict_trust_calls": None if self.provider is None else self.provider.calls,
                "plan_calls": None if self.capture is None else self.capture.calls}

    def close(self) -> None:
        """Take the strict provider out of the engine again (the unload of the entry)."""
        if self.provider is not None:
            install_trust_provider(None, expected=self.provider)


def install_trust_provider(provider: Any, *, expected: Any = None) -> None:
    """Set (or, with None, clear) shadow_cycle.STRICT_TRUST_PROVIDER. With `expected`, clear only when the engine still holds that provider."""
    from intelligence import shadow_cycle
    if provider is None and expected is not None and shadow_cycle.STRICT_TRUST_PROVIDER is not expected:
        return
    shadow_cycle.STRICT_TRUST_PROVIDER = provider


def build(site: Any, store: Any, tz_name: str, hooks: Hooks | None = None) -> Coordination | None:
    """The coordination for the switches as they are NOW; None when all three are off (then the coordinator does nothing new at all)."""
    f = flags()
    if not any(f.values()):
        return None
    fmap = parse_forecast_sources(getattr(site, "profile", None)) if (f["record"] or f["strict_trust"]) else ForecastMap()
    c = Coordination(store=store, tz_name=tz_name, record=f["record"], plan=f["plan"], strict=f["strict_trust"], forecast_map=fmap,
                     hooks=hooks or Hooks())
    if f["plan"]:
        c.capture = plan_link.PlanCapture()
    if f["strict_trust"]:
        c.provider = StoredTrust(store, fmap, tz_name, c.hooks)
        install_trust_provider(c.provider)
    return c
