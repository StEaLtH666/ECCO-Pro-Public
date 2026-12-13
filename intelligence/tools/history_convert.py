#!/usr/bin/env python3
"""Convert a generic Home Assistant history export (the repository's root tools/ha_history_export.py, offline data tooling outside this package;
this converter only reads the JSON it prints and never imports or runs it) into the exports the offline tools read.

  (a) the SHADE export  "ecco-shade-export-v1"      per-array power samples (5-minute means from raw history, or the hourly / 5-minute
      long-term statistics), with a curtailment flag where the battery was full and export was at its limit;
  (b) the GHOST export  "ecco-intel-ghost-export/1"  30-minute slots of energy flows and prices (format: the docstring of
      intelligence/tools/ghost_report.py on branch dev/intel-value-ghost).

Entity ids come from the site's git-ignored profile section `history_export` (profiles/site_profile.example.json), never from this
repository. Read-only and offline: reads one JSON file, prints one JSON file. Nothing here talks to Home Assistant.

    python -I -B -X utf8 intelligence/tools/history_convert.py shade <history.json> --profile <site.local.json> [--interval 300] > shade.json
    python -I -B -X utf8 intelligence/tools/history_convert.py ghost <history.json> --profile <site.local.json> --tz <zone> > ghost.json
    python -I -B -X utf8 intelligence/tools/history_convert.py request shade|ghost --profile <site.local.json> --mode history|statistics \\
        --start <ISO> --end <ISO> [--period hour|5minute]        # prints the base64 argument for tools/ha_history_export.py

Data lessons the GHOST converter applies (each has a test):
  * every half-hour slot is priced at its MIDPOINT: Home Assistant records a tariff change a few seconds AFTER the boundary, so the value
    at the slot start is still the old rate;
  * the daily energy counters are quantised to 0.1 kWh and do not balance. The per-slot energy is the counter difference, and the
    imbalance goes into HOUSE LOAD (load = pv + import + discharge - export - charge, never below 0), so the metered import and export
    stay exact (a measured load counter, if configured, is compared and reported, not used);
  * the counters reset at LOCAL MIDNIGHT: a slot that starts at local midnight counts from 0, whatever the counter still shows for
    the first seconds; other drops to about zero are resets too, small drops are noise;
  * entities may be `unavailable` / `unknown`: a gap of at most `max_gap_slots` slots with known counter values on both sides is spread evenly
    over its slots; anything else is dropped, and the longest unbroken run of good slots is exported (the report says what was dropped)."""

from __future__ import annotations

import argparse
import base64
import bisect
import json
import math
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Mapping, Sequence
from zoneinfo import ZoneInfo

HISTORY_FORMAT = "ecco-ha-history/1"
SHADE_FORMAT = "ecco-shade-export-v1"
GHOST_FORMAT = "ecco-intel-ghost-export/1"
INVALID_STATES = ("unavailable", "unknown", "", "none")
COUNTERS = ("pv_energy", "import_energy", "export_energy", "charge_energy", "discharge_energy")
SLOT_KEYS = {"pv_energy": "pv", "import_energy": "import", "export_energy": "export", "charge_energy": "charge", "discharge_energy": "discharge"}


def _num(state) -> float | None:
    if isinstance(state, (int, float)) and not isinstance(state, bool):
        v = float(state)
    elif isinstance(state, str) and state.strip().lower() not in INVALID_STATES:
        try:
            v = float(state)
        except ValueError:
            return None
    else:
        return None
    return v if math.isfinite(v) else None


class Series:
    """A step series of (utc epoch, value or None). None = unavailable / unknown / not a number. A value holds until the next row."""

    def __init__(self, rows: Sequence[Sequence], scale: float = 1.0, nonneg: bool = False):
        """`nonneg`: a negative reading is not power (sensor offset), so it counts as unavailable."""
        pts = sorted(((float(r[0]), _num(r[1])) for r in rows), key=lambda p: p[0])
        self.t = [p[0] for p in pts]
        self.v = [None if p[1] is None or (nonneg and p[1] < 0) else p[1] * scale for p in pts]

    def __len__(self) -> int:
        return len(self.t)

    def value_before(self, t: float) -> float | None:
        """State just before `t` (rows strictly earlier); None when there is none or it is unavailable."""
        i = bisect.bisect_left(self.t, t) - 1
        return self.v[i] if i >= 0 else None

    def value_at(self, t: float) -> float | None:
        i = bisect.bisect_right(self.t, t) - 1
        return self.v[i] if i >= 0 else None

    def last_valid_at(self, t: float) -> float | None:
        """The most recent valid value at or before `t`, even if the state is unavailable now (for tariffs)."""
        i = bisect.bisect_right(self.t, t) - 1
        while i >= 0 and self.v[i] is None:
            i -= 1
        return self.v[i] if i >= 0 else None

    def mean_over(self, a: float, b: float, max_hold_s: float) -> tuple[float | None, float]:
        """(time-weighted mean over the valid time inside [a, b), valid seconds). A value is trusted for at most `max_hold_s` seconds."""
        i = max(0, bisect.bisect_right(self.t, a) - 1)
        acc = valid = 0.0
        while i < len(self.t) and self.t[i] < b:
            v = self.v[i]
            if v is not None:
                end = min(b, self.t[i + 1] if i + 1 < len(self.t) else b, self.t[i] + max_hold_s)
                lo = max(a, self.t[i])
                if end > lo:
                    acc += v * (end - lo)
                    valid += end - lo
            i += 1
        return (acc / valid if valid > 0 else None), valid


def load_history(obj: Mapping) -> Mapping:
    if obj.get("format") != HISTORY_FORMAT:
        raise ValueError(f"unsupported history format {obj.get('format')!r}")
    return obj


# ---------------------------------------------------------------------------------------------------- the profile
def _section(profile: Mapping) -> Mapping:
    sec = profile.get("history_export")
    if not isinstance(sec, Mapping):
        raise ValueError("the profile has no 'history_export' section (see profiles/site_profile.example.json)")
    return sec


def request_entities(profile: Mapping, group: str) -> list[str]:
    sec = _section(profile)
    ids: list[str] = []
    if group == "shade":
        for a in sec["pv_arrays"].values():
            ids.append(a["power"])
        cur = sec.get("curtailment") or {}
        ids += [cur[k] for k in ("soc", "export_power") if cur.get(k)]
    elif group == "ghost":
        g = sec["ghost"]
        ids += [g[k] for k in COUNTERS] + [g["soc"], g["import_rate"]]
        ids += [g[k] for k in ("export_rate", "load_energy") if g.get(k)]
    else:
        raise ValueError("group must be 'shade' or 'ghost'")
    seen: dict[str, None] = {}
    for i in ids:
        seen[i] = None
    return list(seen)


def make_request(profile: Mapping, group: str, mode: str, start: str, end: str, period: str = "hour", **extra) -> str:
    """The base64 argument for the root tools/ha_history_export.py, with the entity ids taken from the (git-ignored) site profile."""
    req = {"mode": mode, "entities": request_entities(profile, group), "start": start, "end": end, "period": period, **extra}
    return base64.b64encode(json.dumps(req).encode("utf-8")).decode("ascii")


def arrays_json(profile: Mapping) -> dict:
    """arrays.json for tools/shade_report.py from the profile's pv_arrays geometry (kwp, tilt_deg, azimuth_deg)."""
    return {n: {k: a[k] for k in ("kwp", "tilt_deg", "azimuth_deg", "performance_ratio") if k in a} for n, a in _section(profile)["pv_arrays"].items()}


# ---------------------------------------------------------------------------------------------------- (a) shade export
def _curtail_flag(soc: float | None, exp_w: float | None, cur: Mapping) -> bool:
    if soc is None or exp_w is None or soc < float(cur.get("soc_full_pct", 98.0)):
        return False
    limit = cur.get("export_limit_w")
    return exp_w >= float(cur.get("export_near_frac", 0.95)) * float(limit) if limit else exp_w > 0.0


def to_shade_export(hist: Mapping, profile: Mapping, interval_s: int | None = None, min_coverage: float = 0.5, max_hold_s: float = 1800.0) -> dict:
    """Per-array power samples (utc interval start, mean watts[, true when curtailed]). Raw history is resampled to `interval_s`
    (default 300) as time-weighted means over the valid time of each bin (unavailable time does not count; a bin with under
    `min_coverage` valid is dropped; a reading is trusted for `max_hold_s` after it was recorded). Statistics rows are used as they are
    (period hour = 3600 s, 5minute = 300 s)."""
    load_history(hist)
    sec = _section(profile)
    cur = sec.get("curtailment") or {}
    ents = hist["entities"]
    stats_mode = hist["mode"] == "statistics"
    interval = (3600 if hist.get("period") == "hour" else 300) if stats_mode else int(interval_s or 300)
    arrays: dict[str, list] = {}
    flags = 0
    soc_id, exp_id = cur.get("soc"), cur.get("export_power")
    have_cur = bool(soc_id and exp_id and soc_id in ents and exp_id in ents)
    if stats_mode:
        soc_m = {int(r[0]): r[1] for r in ents.get(soc_id, [])} if have_cur else {}
        exp_m = {int(r[0]): r[1] for r in ents.get(exp_id, [])} if have_cur else {}
        exp_scale = float(cur.get("export_power_scale_to_w", 1.0))
    else:
        soc_s = Series(ents[soc_id]) if have_cur else None
        exp_s = Series(ents[exp_id], float(cur.get("export_power_scale_to_w", 1.0)), nonneg=True) if have_cur else None
    t_start = datetime.fromisoformat(hist["start"]).timestamp()
    t_end = datetime.fromisoformat(hist["end"]).timestamp()
    for name, a in sec["pv_arrays"].items():
        pid = a["power"]
        scale = float(a.get("power_scale_to_w", 1.0))
        rows: list = []
        if pid not in ents:
            arrays[name] = rows
            continue
        if stats_mode:
            for r in ents[pid]:
                m = _num(r[1])
                t0 = int(r[0])
                if m is None or m < 0 or t0 % interval:
                    continue
                flag = have_cur and _curtail_flag(soc_m.get(t0), None if exp_m.get(t0) is None else exp_m[t0] * exp_scale, cur)
                flags += bool(flag)
                rows.append([t0, round(m * scale, 3), True] if flag else [t0, round(m * scale, 3)])
        else:
            s = Series(ents[pid], scale, nonneg=True)
            b = math.ceil(t_start / interval) * interval
            while b + interval <= t_end:
                mean, valid = s.mean_over(b, b + interval, max_hold_s)
                if mean is not None and valid >= min_coverage * interval and mean >= 0:
                    flag = False
                    if have_cur:
                        em, ev = exp_s.mean_over(b, b + interval, max_hold_s)
                        flag = _curtail_flag(soc_s.value_at(b + interval / 2), em if ev >= min_coverage * interval else None, cur)
                    flags += bool(flag)
                    rows.append([b, round(mean, 3), True] if flag else [b, round(mean, 3)])
                b += interval
        arrays[name] = rows
    return {"format": SHADE_FORMAT, "interval_s": interval, "arrays": arrays,
            "_report": {"curtailed_samples": flags, "curtailment_configured": have_cur, "samples": {k: len(v) for k, v in arrays.items()}}}


# ---------------------------------------------------------------------------------------------------- (b) ghost export
def _is_local_midnight(t: float, tz: ZoneInfo) -> bool:
    d = datetime.fromtimestamp(t, tz)
    return d.hour == 0 and d.minute == 0 and d.second == 0


def _slot_deltas(end_val: list, start_val: list, mid: list[bool], max_gap_slots: int, rep: dict) -> list:
    """Per-slot energy (kWh) from counter values at the slot boundaries, or None where it cannot be recovered. `end_val[k]` is the counter
    just before boundary k, `start_val[k]` what slot k counts from (0 at local midnight)."""
    n = len(start_val) - 1
    out: list = [None] * n

    def step(a: float, b: float) -> float:
        if b >= a:
            return b - a
        if b <= 0.5 * a:                      # fell to about zero: a counter reset, the new total is the energy since
            rep["resets_detected"] += 1
            return b
        rep["small_decreases"] += 1           # a 0.1 kWh wobble is noise, not energy
        return 0.0
    for k in range(n):
        if start_val[k] is not None and end_val[k + 1] is not None:
            out[k] = step(start_val[k], end_val[k + 1])
    k = 0
    while k < n:
        if out[k] is not None:
            k += 1
            continue
        a = k
        while k < n and out[k] is None:
            k += 1
        b = k                                                   # slots a..b-1 are unknown
        ok = (a > 0 and start_val[a] is not None and b <= n and end_val[b] is not None and (b - a) <= max_gap_slots
              and not any(mid[j] for j in range(a + 1, b)))
        if ok:
            total = step(start_val[a], end_val[b])
            for j in range(a, b):
                out[j] = total / (b - a)
            rep["gap_slots_spread"] += b - a
    return out


def to_ghost_export(hist: Mapping, profile: Mapping, tz_name: str, *, step_minutes: int = 30, max_gap_slots: int = 6, advice: Sequence | None = None) -> dict:
    """30-minute slots (pv, load, import, export, charge, discharge in kWh, import_p / export_p in pence per kWh at the slot midpoint,
    soc_pct at the slot end) from RAW history of the daily counters. See the module docstring for the data lessons applied."""
    load_history(hist)
    if hist["mode"] != "history":
        raise ValueError("the ghost export needs raw history (counters and rates), not statistics")
    if step_minutes != 30:
        raise ValueError("only 30-minute slots are supported")
    g = _section(profile)["ghost"]
    tz = ZoneInfo(tz_name)
    ents = hist["entities"]
    for key in list(COUNTERS) + ["soc", "import_rate"]:
        if g[key] not in ents:
            raise ValueError(f"the history has no data for {key}")
    step = step_minutes * 60
    t_start = datetime.fromisoformat(hist["start"]).timestamp()
    t_end = datetime.fromisoformat(hist["end"]).timestamp()
    b0 = math.ceil(t_start / step) * step
    bounds = []
    b = b0
    while b <= t_end:
        bounds.append(b)
        b += step
    n = len(bounds) - 1
    if n < 1:
        raise ValueError("the period holds no complete slot")
    mid = [_is_local_midnight(x, tz) for x in bounds]
    rep = {"resets_detected": 0, "small_decreases": 0, "gap_slots_spread": 0, "slots_total": n, "midpoint_priced": True, "rate_fallbacks": 0,
           "negative_load_slots": 0, "negative_load_kwh_clipped": 0.0}
    deltas: dict[str, list] = {}
    for key in COUNTERS:
        s = Series(ents[g[key]])
        end_val = [s.value_before(x) for x in bounds]
        start_val = [0.0 if mid[k] else end_val[k] for k in range(len(bounds))]
        deltas[key] = _slot_deltas(end_val, start_val, mid, max_gap_slots, rep)
    soc_s = Series(ents[g["soc"]])
    soc_end = [soc_s.value_before(x) for x in bounds]
    meas_load = None
    if g.get("load_energy") and g["load_energy"] in ents:
        s = Series(ents[g["load_energy"]])
        ev = [s.value_before(x) for x in bounds]
        meas_load = _slot_deltas(ev, [0.0 if mid[k] else ev[k] for k in range(len(bounds))], mid, max_gap_slots, {"resets_detected": 0, "small_decreases": 0, "gap_slots_spread": 0})
    rate_unit = g.get("rate_unit", "gbp")
    mult = 100.0 if rate_unit == "gbp" else 1.0
    imp_s = Series(ents[g["import_rate"]])
    exp_s = Series(ents[g["export_rate"]]) if g.get("export_rate") and g["export_rate"] in ents else None
    const_exp = g.get("export_p_const")
    good = []
    slots: list[dict | None] = []
    imbalance = 0.0
    for k in range(n):
        d = {key: deltas[key][k] for key in COUNTERS}
        soc = soc_end[k + 1]
        m = bounds[k] + step / 2.0                                  # the slot MIDPOINT: HA records a tariff change seconds after the boundary
        ip = imp_s.last_valid_at(m)
        ep = exp_s.last_valid_at(m) if exp_s is not None else (None if const_exp is None else float(const_exp) / mult)
        if any(v is None for v in d.values()) or soc is None or ip is None or ep is None:
            slots.append(None)
            continue
        if imp_s.value_at(m) is None or (exp_s is not None and exp_s.value_at(m) is None):
            rep["rate_fallbacks"] += 1
        bal = d["pv_energy"] + d["import_energy"] + d["discharge_energy"] - d["export_energy"] - d["charge_energy"]
        load = bal
        if bal < 0:
            rep["negative_load_slots"] += 1
            rep["negative_load_kwh_clipped"] += -bal
            load = 0.0
        if meas_load is not None and meas_load[k] is not None:
            imbalance += meas_load[k] - load
        slots.append({"t": datetime.fromtimestamp(bounds[k], tz).isoformat(), "pv": round(d["pv_energy"], 4), "load": round(load, 4), "import": round(d["import_energy"], 4),
                      "export": round(d["export_energy"], 4), "charge": round(d["charge_energy"], 4), "discharge": round(d["discharge_energy"], 4),
                      "import_p": round(ip * mult, 4), "export_p": round(ep * mult, 4), "soc_pct": round(soc, 2)})
    # the longest unbroken run of good slots
    best = (0, 0)
    k = 0
    while k < n:
        if slots[k] is None:
            k += 1
            continue
        a = k
        while k < n and slots[k] is not None:
            k += 1
        if k - a > best[1] - best[0]:
            best = (a, k)
    run = slots[best[0]:best[1]]
    if not run:
        raise ValueError("no usable run of slots in this history")
    soc0 = soc_s.value_before(bounds[best[0]])
    rep.update({"slots_exported": len(run), "slots_dropped": n - len(run), "first_slot": run[0]["t"], "last_slot": run[-1]["t"],
                "negative_load_kwh_clipped": round(rep["negative_load_kwh_clipped"], 4),
                "measured_load_minus_balance_kwh": None if meas_load is None else round(imbalance, 3),
                "note": "load is the per-slot balance (pv + import + discharge - export - charge), so import and export are exactly the metered counters"})
    opts = {k: g[k] for k in ("export_limit_kw", "wear_p_per_kwh", "opening_cost_p_per_kwh", "limits") if k in g}
    out = {"format": GHOST_FORMAT, "site": {"tz": tz_name, **(g.get("site") or {})}, "step_minutes": step_minutes, "soc0_pct": round(soc0, 2) if soc0 is not None else run[0]["soc_pct"],
           "export_limit_kw": opts.get("export_limit_kw"), "wear_p_per_kwh": opts.get("wear_p_per_kwh"), "opening_cost_p_per_kwh": opts.get("opening_cost_p_per_kwh"),
           "limits": opts.get("limits") or {"max_charge_kw": None, "max_discharge_kw": None}, "slots": run, "advice": list(advice or []), "_report": rep}
    return out


# ---------------------------------------------------------------------------------------------------- CLI
def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("shade", "ghost"):
        p = sub.add_parser(name)
        p.add_argument("history")
        p.add_argument("--profile", required=True)
        p.add_argument("--tz")
        p.add_argument("--interval", type=int, default=300)
        p.add_argument("--advice", help="JSON list of advice records to carry into the ghost export")
    r = sub.add_parser("request")
    r.add_argument("group", choices=("shade", "ghost"))
    r.add_argument("--profile", required=True)
    r.add_argument("--mode", choices=("history", "statistics"), required=True)
    r.add_argument("--start", required=True)
    r.add_argument("--end", required=True)
    r.add_argument("--period", default="hour")
    a = ap.parse_args(argv)
    profile = json.loads(Path(a.profile).read_text(encoding="utf-8"))
    try:
        if a.cmd == "request":
            print(make_request(profile, a.group, a.mode, a.start, a.end, a.period))
            return 0
        hist = json.loads(Path(a.history).read_text(encoding="utf-8"))
        if a.cmd == "shade":
            res = to_shade_export(hist, profile, a.interval)
        else:
            if not a.tz:
                raise ValueError("--tz is required for the ghost export")
            adv = json.loads(Path(a.advice).read_text(encoding="utf-8")) if a.advice else None
            res = to_ghost_export(hist, profile, a.tz, advice=adv)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"history_convert: bad input: {exc}", file=sys.stderr)
        return 2
    report = res.pop("_report", None)                 # the report goes to stderr; the export on stdout is exactly the documented format
    if report is not None:
        print(json.dumps(report, sort_keys=True), file=sys.stderr)
    print(json.dumps(res, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
