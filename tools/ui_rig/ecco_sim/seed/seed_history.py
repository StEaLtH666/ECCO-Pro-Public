#!/usr/bin/env python3
"""Seed tool of the isolated Home Assistant rig (UI_SPEC 7.2, "History"): the recorder history and long-term statistics of the synthetic day.  SYNTHETIC DATA.

    python -I -B -X utf8 seed_history.py --scenarios <scenarios.json> --now-ms <epoch ms> [--out-manifest <json>]          dry run (default): count and check the rows
    <venv python of the isolated instance> seed_history.py --scenarios ... --now-ms ... --write --config-dir <dir>         write through Home Assistant's own recorder classes
    ... --write --wipe                                                                                                    first remove what an earlier run of this tool wrote

The rows are made by pure functions (tested without Home Assistant): eight days of five-minute state rows for the power series and the battery level, hourly statistics
(mean, minimum, maximum) of those series for a year and daily ones for the year before, and the six total_increasing energy counters with hourly long-term statistics for
a year and daily statistics for the year before, in ONE running sum that ends exactly on the counter's state in the scenario table (so the recorder's own next compile
continues it without a jump). The WRITE step (write_recorder) is the only code that imports Home Assistant. It runs with Home Assistant STOPPED, from the venv of the
isolated instance, on a database that Home Assistant itself created (it refuses a database of another schema version), and uses the recorder's own table classes,
never hand-written SQL. Only complete hours are seeded: the hour that contains `now` and the one before it are left to the recorder (its own compile would otherwise collide
with a seeded row).  STATUS of write_recorder: RUN against Home Assistant 2026.12.2 (schema 53) in lane D2.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'custom_components'))
from ecco_sim import synthday as sd  # noqa: E402

FLOW = {'solar': 'solar', 'house': 'house', 'import': 'import', 'export': 'export', 'charge': 'charge', 'discharge': 'discharge'}
POWER_FIELDS = {'pv': lambda r: r['pv'], 'house': lambda r: r['house'], 'grid': lambda r: r['grid'], 'soc': lambda r: r['soc'], 'battery_out': lambda r: -r['bat']}
UNIT_CLASS = {'W': 'power', 'kWh': 'energy', '%': None}


def power_value(field: str, row: dict) -> str:
    """The state string of a power series: watts rounded, the battery level to one decimal; the battery sensor is positive while DISCHARGING."""
    v = POWER_FIELDS[field](row)
    return str(round(v * 10) / 10) if field == 'soc' else str(round(v))


def history_rows(world: sd.World, field: str, start_ms: int, end_ms: int) -> list[tuple[int, str]]:
    """Five-minute state rows (epoch ms, state) of one power series from start up to end (end is exclusive)."""
    out = []
    for day in range(sd.midnight_utc(start_ms), end_ms, sd.DAY):
        for r in world.day(day):
            if start_ms <= r['t'] < end_ms:
                out.append((r['t'], power_value(field, r)))
    return out


def bucket_starts(start_ms: int, end_ms: int, period: str) -> list[int]:
    step = {'hour': sd.HOUR, 'day': sd.DAY, '5minute': 300000}[period]
    first = (start_ms // step) * step
    return list(range(first, end_ms, step))


def complete_until(now_ms: int) -> int:
    """The end of the last hour the seed writes: the hour that holds `now` and the one before it belong to the recorder's own compile."""
    return (now_ms // sd.HOUR) * sd.HOUR - sd.HOUR


def _flow(r: dict, flow: str) -> float:
    return {'solar': r['pv'], 'house': r['house'], 'import': max(r['grid'], 0), 'export': max(-r['grid'], 0), 'charge': max(r['bat'], 0), 'discharge': max(-r['bat'], 0)}[flow]


def _energy_changes(world: sd.World, flow: str, start_ms: int, end_ms: int, period: str, last_ms: int) -> list[tuple[int, int, float]]:
    """(bucket start, bucket end, kWh) of every COMPLETE bucket between start and end that ends no later than last_ms."""
    step = {'hour': sd.HOUR, 'day': sd.DAY}[period]
    per = step // sd.STEP                       # five-minute rows per bucket: 12 in an hour, 288 in a day
    out = []
    for b0 in bucket_starts(start_ms, end_ms, period):
        if b0 + step > last_ms:
            break
        day = world.day(b0)
        i0 = (b0 - sd.midnight_utc(b0)) // sd.STEP
        out.append((b0, b0 + step, sum(_flow(r, flow) for r in day[i0:i0 + per]) / 12000.0))
    return out


def energy_stat_rows(world: sd.World, flow: str, start_ms: int, end_ms: int, period: str, now_ms: int, base_kwh: float = 0.0) -> list[dict]:
    """Long-term statistics of one total_increasing counter over one stretch: per COMPLETE bucket the energy of the flow (change) and the running sum and state of the counter."""
    rows = []
    total = base_kwh
    for b0, b1, v in _energy_changes(world, flow, start_ms, end_ms, period, complete_until(now_ms)):
        total += v
        rows.append({'start': b0, 'end': b1, 'change': round(v, 3), 'sum': round(total - base_kwh, 3), 'state': round(total, 3)})
    return rows


def energy_chain(world: sd.World, flow: str, daily_start: int, hourly_start: int, now_ms: int, final_state: float) -> list[dict]:
    """The daily rows of the year before and the hourly rows of the year in ONE running sum (so the change across the join is right), with the counter state
    shifted so that the LAST row ends on `final_state` (the counter's state in the scenario table at the scenario moment)."""
    last = complete_until(now_ms)
    parts = _energy_changes(world, flow, daily_start, hourly_start, 'day', last) + _energy_changes(world, flow, hourly_start, last, 'hour', last)
    total = sum(v for _, _, v in parts)
    offset = final_state - total
    if offset < 0:
        raise ValueError(f'the counter state {final_state} is below the energy of the seeded window ({round(total, 1)} kWh): raise the counter base of the scenario table')
    rows, run = [], 0.0
    for b0, b1, v in parts:
        run += v
        rows.append({'start': b0, 'end': b1, 'change': round(v, 3), 'sum': round(run, 3), 'state': round(offset + run, 3)})
    return rows


def mean_stat_rows(world: sd.World, field: str, start_ms: int, end_ms: int, period: str, now_ms: int) -> list[dict]:
    """Statistics of a measurement series (mean, minimum, maximum of its five-minute rows) per COMPLETE bucket."""
    step = {'hour': sd.HOUR, 'day': sd.DAY}[period]
    per = step // sd.STEP
    last = complete_until(now_ms)
    rows = []
    for b0 in bucket_starts(start_ms, end_ms, period):
        if b0 + step > last:
            break
        day = world.day(b0)
        i0 = (b0 - sd.midnight_utc(b0)) // sd.STEP
        vals = [float(power_value(field, r)) for r in day[i0:i0 + per]]
        rows.append({'start': b0, 'end': b0 + step, 'mean': round(sum(vals) / len(vals), 3), 'min': min(vals), 'max': max(vals)})
    return rows


def plan_seed(store: dict, now_ms: int, days: int = 8, hourly_days: int = 365, prev_year_days: int = 365) -> dict:
    """The whole seed as data: history rows for the power series, hourly statistics for `hourly_days`, daily statistics for the `prev_year_days` before that."""
    world = sd.World()
    series = store['series']
    energy = store['energy']
    base = store['base_states']
    start = sd.midnight_utc(now_ms) - (days - 1) * sd.DAY
    hourly_start = sd.midnight_utc(now_ms) - hourly_days * sd.DAY
    daily_start = hourly_start - prev_year_days * sd.DAY
    plan = {'now_ms': now_ms, 'history': {}, 'attrs': {}, 'stats_mean': {}, 'stats_energy': {}, 'energy_meta': {}}
    for eid, spec in series.items():
        plan['history'][eid] = history_rows(world, spec['field'], start, now_ms + 1)
        attrs = dict((base.get(eid) or {}).get('attributes') or {})
        plan['attrs'][eid] = attrs
        plan['stats_mean'][eid] = (mean_stat_rows(world, spec['field'], daily_start, hourly_start, 'day', now_ms)
                                   + mean_stat_rows(world, spec['field'], hourly_start, now_ms, 'hour', now_ms))
    for eid, flow in energy.items():
        if not eid.endswith('_total'):
            continue
        final_state = float(base[eid]['state'])
        plan['stats_energy'][eid] = energy_chain(world, flow, daily_start, hourly_start, now_ms, final_state)
        plan['energy_meta'][eid] = dict(base[eid]['attributes'])
    return plan


def summarise(plan: dict) -> dict:
    return {
        'now_ms': plan['now_ms'],
        'history_series': len(plan['history']), 'history_rows': sum(len(v) for v in plan['history'].values()),
        'mean_series': len(plan['stats_mean']), 'mean_rows': sum(len(v) for v in plan['stats_mean'].values()),
        'counters': len(plan['stats_energy']), 'energy_rows': sum(len(v) for v in plan['stats_energy'].values()),
    }


def write_recorder(config_dir: str, plan: dict, wipe: bool = False) -> dict:  # pragma: no cover - needs Home Assistant (run in lane D2)
    """Write the plan through the recorder's own table classes into <config_dir>/home-assistant_v2.db. Home Assistant must be STOPPED and the database must be one
    Home Assistant created itself (its schema version is checked). Returns what it wrote."""
    try:
        from sqlalchemy import create_engine, delete, select
        from sqlalchemy.orm import Session
        from homeassistant.components.recorder import db_schema as db
    except ImportError as err:
        raise SystemExit(f'Home Assistant is not importable here ({err}); run this from the venv of the isolated instance') from err
    path = Path(config_dir) / 'home-assistant_v2.db'
    if not path.exists():
        raise SystemExit(f'{path} does not exist: start Home Assistant once so that it creates its own database, stop it, then seed')
    engine = create_engine(f'sqlite:///{path}')
    done = {'states': 0, 'statistics': 0, 'states_meta': 0, 'statistics_meta': 0, 'attributes': 0, 'wiped_states': 0, 'wiped_statistics': 0}
    with Session(engine) as s:
        ver = s.execute(select(db.SchemaChanges.schema_version).order_by(db.SchemaChanges.change_id.desc())).scalars().first()
        if ver != db.SCHEMA_VERSION:
            raise SystemExit(f'the database is at schema {ver}, this Home Assistant writes schema {db.SCHEMA_VERSION}: let Home Assistant create/migrate it first')
        now_s = plan['now_ms'] / 1000.0

        def states_meta(eid):
            m = s.execute(select(db.StatesMeta).where(db.StatesMeta.entity_id == eid)).scalar_one_or_none()
            if m is None:
                m = db.StatesMeta(entity_id=eid)
                s.add(m)
                s.flush()
                done['states_meta'] += 1
            return m

        def stats_meta(eid, unit, has_mean, has_sum):
            m = s.execute(select(db.StatisticsMeta).where(db.StatisticsMeta.statistic_id == eid)).scalar_one_or_none()
            if m is None:
                mean_type = db.StatisticMeanType.ARITHMETIC.value if has_mean else db.StatisticMeanType.NONE.value
                m = db.StatisticsMeta(statistic_id=eid, source='recorder', unit_of_measurement=unit, unit_class=UNIT_CLASS.get(unit), has_mean=has_mean, has_sum=has_sum, name=None, mean_type=mean_type)
                s.add(m)
                s.flush()
                done['statistics_meta'] += 1
            return m

        if wipe:
            for eid in plan['history']:
                m = s.execute(select(db.StatesMeta).where(db.StatesMeta.entity_id == eid)).scalar_one_or_none()
                if m is not None:
                    done['wiped_states'] += s.execute(delete(db.States).where(db.States.metadata_id == m.metadata_id, db.States.last_updated_ts < now_s - 60)).rowcount
            for eid in list(plan['stats_mean']) + list(plan['stats_energy']):
                m = s.execute(select(db.StatisticsMeta).where(db.StatisticsMeta.statistic_id == eid)).scalar_one_or_none()
                if m is not None:
                    done['wiped_statistics'] += s.execute(delete(db.Statistics).where(db.Statistics.metadata_id == m.id)).rowcount
        for eid, rows in plan['history'].items():
            meta = states_meta(eid)
            shared = json.dumps(plan['attrs'][eid], separators=(',', ':'), sort_keys=False).encode()
            h = db.StateAttributes.hash_shared_attrs_bytes(shared)
            attr = s.execute(select(db.StateAttributes).where(db.StateAttributes.hash == h, db.StateAttributes.shared_attrs == shared.decode())).scalars().first()
            if attr is None:
                attr = db.StateAttributes(hash=h, shared_attrs=shared.decode())
                s.add(attr)
                s.flush()
                done['attributes'] += 1
            for t, v in rows:
                s.add(db.States(metadata_id=meta.metadata_id, state=v, attributes_id=attr.attributes_id, last_updated_ts=t / 1000.0, last_changed_ts=t / 1000.0, last_reported_ts=t / 1000.0))
                done['states'] += 1
        for eid, rows in plan['stats_mean'].items():
            meta = stats_meta(eid, plan['attrs'][eid].get('unit_of_measurement'), True, False)
            for r in rows:
                s.add(db.Statistics(metadata_id=meta.id, start_ts=r['start'] / 1000.0, mean=r['mean'], min=r['min'], max=r['max'], created_ts=now_s))
                done['statistics'] += 1
        for eid, rows in plan['stats_energy'].items():
            meta = stats_meta(eid, plan['energy_meta'][eid].get('unit_of_measurement'), False, True)
            for r in rows:
                s.add(db.Statistics(metadata_id=meta.id, start_ts=r['start'] / 1000.0, sum=r['sum'], state=r['state'], created_ts=now_s))
                done['statistics'] += 1
        s.commit()
    return done


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--scenarios', required=True)
    ap.add_argument('--now-ms', type=int, required=True)
    ap.add_argument('--out-manifest')
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--wipe', action='store_true', help='with --write: remove the rows an earlier run wrote before writing')
    ap.add_argument('--config-dir')
    a = ap.parse_args(argv)
    store = json.loads(Path(a.scenarios).read_text(encoding='utf-8'))
    plan = plan_seed(store, a.now_ms)
    summary = summarise(plan)
    print(json.dumps(summary))
    if a.write:
        if not a.config_dir:
            raise SystemExit('--write needs --config-dir')
        summary['written'] = write_recorder(a.config_dir, plan, wipe=a.wipe)
        print(json.dumps(summary['written']))
    if a.out_manifest:
        Path(a.out_manifest).write_text(json.dumps(summary, indent=1), encoding='ascii', newline='\n')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
