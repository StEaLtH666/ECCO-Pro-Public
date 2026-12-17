#!/usr/bin/env python3
"""Offline suite of the ecco_sim integration source and the seed tool (no Home Assistant needed). SYNTHETIC DATA.

Run: python -I -B -X utf8 tools/ui_rig/ecco_sim/tests/test_ecco_sim.py     (prints PASS / FAIL lines, exits 1 on any failure)

UNRUN, by design (they need Home Assistant, which is not on this machine): custom_components/ecco_sim/__init__.py (async_setup, the service registration) and
seed/seed_history.py write_recorder (the recorder classes). Everything they call is tested here.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIM = HERE.parent
sys.path.insert(0, str(SIM / 'custom_components'))
sys.path.insert(0, str(SIM / 'seed'))

from ecco_sim import synthday as sd  # noqa: E402
from ecco_sim.answers import answer_call  # noqa: E402
from ecco_sim.refusals import REFUSALS, UNKNOWN_TEXT, refusal_code_for, text_for  # noqa: E402
from ecco_sim.scenario_store import load_store, plan_apply, resolve, scenario_ids, select_options  # noqa: E402
import seed_history as seed  # noqa: E402

FAILURES: list[str] = []


def check(name: str, cond: bool, detail: str = '') -> None:
    if cond:
        print(f'  PASS  {name}')
    else:
        FAILURES.append(name)
        print(f'  FAIL  {name}' + (f' - {detail}' if detail else ''))


STORE = load_store()
EXPECTED = ['idle', 'gentle_planned', 'gentle_running', 'gentle_reduced', 'free_power_armed', 'free_power_running', 'dump_running', 'override_on', 'recovery_latched',
            'f4_unconfirmed', 'deadman_armed', 'ha_lost', 'telemetry_stale', 'intelligence_stale', 'bad_auto_inputs', 'no_grid_slot', 'latch_unreadable']

print('[1] the synthetic day port matches the Node side (golden anchors written by lib/export_scenarios.mjs)')
G = STORE['golden']
rows13 = sd.sim_day(sd.D13)
n = sd.row_at(rows13, sd.D13 + (2 * 60 + 10) * 60000)
g = G['night_0210']
check('288 rows a day', len(rows13) == 288)
check('02:10 on 13 Dec: house, battery, grid, level equal the golden anchors', (round(n['house']), round(n['bat']), round(n['grid']), round(n['soc'] * 10) / 10) == (g['house'], g['bat'], g['grid'], g['soc']), str((n, g)))
m = sd.row_at(sd.sim_day(sd.D12), sd.D12 + 12 * 3600000)
check('12:00 on 12 Dec: PV 850 W, house 1400 W, battery -550 W', (round(m['pv']), round(m['house']), round(m['bat'])) == (G['noon_1200']['pv'], G['noon_1200']['house'], G['noon_1200']['bat']))
e = sd.row_at(sd.sim_day(sd.D12), sd.D12 + 21 * 3600000 + 40 * 60000)
check('21:40 on 12 Dec equals the golden anchor', (round(e['house']), round(e['soc'] * 10) / 10) == (G['evening_2140']['house'], G['evening_2140']['soc']), str(e))
for k, v in G['kwh_0210'].items():
    check(f'today so far {k} at 02:10 = {v} kWh', round(sd.kwh_of(rows13, k, sd.D13 + (2 * 60 + 10) * 60000), 2) == v)
check('an ordinary day is the same on a second call and differs from its neighbour', sd.sim_day(sd.D12 - 3 * sd.DAY) == sd.sim_day(sd.D12 - 3 * sd.DAY) and sd.sim_day(sd.D12 - 3 * sd.DAY) != sd.sim_day(sd.D12 - 4 * sd.DAY))
check('the PV of day -3 sums to the golden figure', round(sum(r['pv'] for r in sd.sim_day(sd.D12 - 3 * sd.DAY))) == G['day_minus_3_pv_sum_w'])

print('[2] the scenario table')
check('the 17 states of UI_SPEC 4.5 and the extra scenarios are all present', all(s in scenario_ids(STORE) for s in EXPECTED) and len(scenario_ids(STORE)) >= 22)
check('the select helper offers every scenario', select_options(STORE) == scenario_ids(STORE))
check('format and synthetic marker', STORE['format'] == 'ecco-ui-rig-scenarios/1' and STORE['synthetic'] is True)
base = resolve(STORE, 'idle')
check('idle resolves to the base states', base == STORE['base_states'] and len(base) > 250)
run = resolve(STORE, 'gentle_running')
check('gentle running: 57 %, battery charging 3 kW (-3000, positive is discharge), grid 4400, package sentence', (run['sensor.ecco_battery_soc']['state'], run['sensor.ecco_battery_power']['state'], run['sensor.ecco_grid_power']['state']) == ('57.0', '-3000', '4400')
      and run['sensor.ecco_gentle_auto_status']['state'] == 'Charging at 60 A (Auto), on track to reach 80% by 03:22.')
check('23 fields in auto_inputs while charging', len(run['sensor.ecco_gentle_auto_inputs']['state'].split(';')) == 23)
check('no Grid slot: the window sensors are unavailable and auto_inputs is BAD with the window code', resolve(STORE, 'no_grid_slot')['sensor.ecco_gentle_window_start']['state'] == 'unavailable'
      and resolve(STORE, 'no_grid_slot')['sensor.ecco_gentle_auto_inputs']['state'].startswith('BAD;WINDOW_UNDERIVABLE'))
check('latch unreadable and Intelligence stale are the states they say', resolve(STORE, 'latch_unreadable')['binary_sensor.ecco_recovery_latch']['state'] == 'unavailable' and resolve(STORE, 'intelligence_stale')['sensor.ecco_intel_status']['state'] == 'STALE')
check('install day: the never-pressed F4 button reads unknown, not unavailable', resolve(STORE, 'install_day')['button.ecco_clock_dongle_stop_grid_charging']['state'] == 'unknown')
ids = set()
for sid in scenario_ids(STORE):
    ids |= set(resolve(STORE, sid))
bad = [i for i in ids if not re.fullmatch(r'[a-z_]+\.[a-z0-9_]+', i)]
check('every entity id is well formed and uses the placeholder slug only', not bad, str(bad[:3]))
check('the only device slug in any id is the placeholder (every id that names a dongle names ecco_clock_dongle)', all('ecco_clock_dongle' in i for i in ids if 'dongle' in i))
check('the file is plain ASCII', not re.search(rb'[^\x20-\x7e\n]', (SIM / 'custom_components' / 'ecco_sim' / 'data' / 'scenarios.json').read_bytes()))
plan = plan_apply({'sensor.old_one', 'sensor.ecco_battery_soc'}, {'sensor.ecco_battery_soc': {'state': '50', 'attributes': {'unit_of_measurement': '%'}}, 'sensor.new_one': {'state': 'x'}})
check('plan_apply sets every target state and removes the rest', plan['remove'] == ['sensor.old_one'] and [p[0] for p in plan['set']] == ['sensor.ecco_battery_soc', 'sensor.new_one'] and plan['set'][1][2] == {})
sw = plan_apply(set(resolve(STORE, 'idle')), resolve(STORE, 'no_grid_slot'))
check('moving between two scenarios removes nothing that both hold', sw['remove'] == [] and len(sw['set']) == len(resolve(STORE, 'no_grid_slot')))

print('[3] refusals: the dongle\'s own words (UI_SPEC 5.1.5)')
check('twelve codes, each with plain words, none advising END, Force, Accept or START', len(REFUSALS) == 12 and all(not re.search(r'\b(END|Force|Accept|START)\b', t) and t.isascii() and len(t) <= 200 for _, t in REFUSALS.values()))
check('an unknown code reads the honest fallback', text_for(4242) == UNKNOWN_TEXT and text_for('R_NOT_A_REASON') == UNKNOWN_TEXT)
check('a name maps to its code', text_for('R_START_SKIP_TONIGHT') == REFUSALS[92][1])


def flat(sid: str) -> dict:
    return {k: v['state'] for k, v in resolve(STORE, sid).items()}


check('a start with the recovery latched or unreadable is refused with 90', refusal_code_for(flat('recovery_latched'), 'gentle') == 90 and refusal_code_for(flat('latch_unreadable'), 'free_power') == 90)
check('Skip tonight refuses with 92', refusal_code_for(flat('override_on'), 'gentle') == 92)
check('an idle house would start', refusal_code_for(flat('idle'), 'dump') is None)
check('another lease open refuses with 124 (and the same lease does not)', refusal_code_for(flat('free_power_running'), 'dump') == 124 and refusal_code_for(flat('free_power_running'), 'free_power') is None)
check('a lost Home Assistant link refuses with 96', refusal_code_for(flat('ha_lost'), 'gentle') == 96)

print('[4] how the sim answers a card\'s service call (recorded, never sent anywhere)')
r = answer_call('button', 'press', {'entity_id': 'button.ecco_clock_dongle_stop_grid_charging'}, flat('gentle_running'))
check('STOP GRID CHARGING always works, ends the charge and leaves a recovery waiting', r['ok'] and r['patch']['binary_sensor.ecco_recovery_latch'] == 'on' and r['patch']['binary_sensor.ecco_clock_dongle_gentle_charge_active'] == 'off')
r = answer_call('script', 'turn_on', {'entity_id': 'script.ecco_dump_to_grid_start_guarded'}, flat('recovery_latched'))
check('a guarded Dump start in a latched recovery is refused with the dongle words', (not r['ok']) and r['code'] == 90 and 'recovery is open' in r['text'])
r = answer_call('script', 'turn_on', {'entity_id': 'script.ecco_dump_to_grid_start_guarded'}, flat('idle'))
check('and starts when nothing refuses', r['ok'] and r['patch']['binary_sensor.ecco_clock_dongle_dump_to_grid_active'] == 'on')
r = answer_call('input_number', 'set_value', {'entity_id': 'input_number.ecco_minimum_reserve_soc', 'value': 10}, flat('idle'))
check('a helper write patches the helper', r['ok'] and r['patch'] == {'input_number.ecco_minimum_reserve_soc': '10'})
r = answer_call('light', 'turn_on', {'entity_id': 'light.x'}, flat('idle'))
check('a call the sim does not know does nothing, and says so', r['ok'] and r['patch'] == {} and 'no effect' in r['text'])

print('[5] the seed tool (pure part)')
w = sd.World()
now = sd.D13 + (2 * 60 + 10) * 60000
hist = seed.history_rows(w, 'battery_out', sd.D13, now + 1)
check('history: 27 five-minute rows from 00:00 to 02:10, the battery sensor positive while discharging (charging 3 kW reads -3000)', len(hist) == 27 and hist[-1] == (now, '-3000'))
check('the level has one decimal', seed.history_rows(w, 'soc', sd.D13, now + 1)[-1][1] == '57.0')
plan = seed.plan_seed(STORE, now)
s = seed.summarise(plan)
check('eight days of history for the five power series', s['history_series'] >= 5 and all(len(v) > 0 for v in plan['history'].values()))
last_end = seed.complete_until(now)
first = next(iter(plan['stats_energy'].values()))
day_rows = [x for x in first if x['end'] - x['start'] == sd.DAY]
hour_rows = [x for x in first if x['end'] - x['start'] == sd.HOUR]
check('six total_increasing counters: 365 daily rows of the year before, then hourly rows of the year up to the last complete hour', s['counters'] == 6 and len(day_rows) == 365 and len(hour_rows) == (last_end - (sd.midnight_utc(now) - 365 * sd.DAY)) // sd.HOUR and s['energy_rows'] == 6 * len(first), str(s))
check('no seeded bucket reaches into the hour that holds now or the hour before it (the recorder compiles those itself)', all(x['end'] <= last_end for rows in plan['stats_energy'].values() for x in rows) and last_end <= now - sd.HOUR)
check('statistics sums only grow, the change of a bucket is never negative, and the join of the daily and the hourly stretch has no jump', all(b['sum'] >= a['sum'] for a, b in zip(first, first[1:])) and all(x['change'] >= 0 for x in first)
      and abs(hour_rows[0]['sum'] - day_rows[-1]['sum'] - hour_rows[0]['change']) < 0.002 and day_rows[-1]['end'] == hour_rows[0]['start'])
check('each counter ends on its own state in the scenario table, less only what the open hours add', all(0 <= float(STORE['base_states'][eid]['state']) - rows[-1]['state'] < 5.0 for eid, rows in plan['stats_energy'].items()), str({eid: (STORE['base_states'][eid]['state'], rows[-1]['state']) for eid, rows in plan['stats_energy'].items()}))
try:
    seed.energy_chain(w, 'house', sd.midnight_utc(now) - 730 * sd.DAY, sd.midnight_utc(now) - 365 * sd.DAY, now, 100.0)
    check('a counter state below the energy of the window is refused (the base of the scenario table is too small)', False, 'it was accepted')
except ValueError as exc:
    check('a counter state below the energy of the window is refused (the base of the scenario table is too small)', 'raise the counter base' in str(exc))
mean = plan['stats_mean']['sensor.ecco_clock_dongle_ecco_pv_power']
check('measurement series carry mean, minimum and maximum per complete bucket, minimum <= mean <= maximum', all(r['min'] <= r['mean'] <= r['max'] for r in mean) and mean[-1]['end'] <= last_end and plan['attrs']['sensor.ecco_clock_dongle_ecco_pv_power']['unit_of_measurement'] == 'W')
check('the seed is deterministic', seed.summarise(seed.plan_seed(STORE, now)) == s)
from ecco_sim.scenario_store import age_timestamp  # noqa: E402
check('a state gets the last-updated time of the scenario moment minus its age, and no time when it carries no age', age_timestamp({'ageS': 8}, 1797087600000) == 1797087592.0 and age_timestamp({}, 1797087600000) is None)
check('the lifetime counters of the table start high enough for two seeded years (30,000 kWh)', float(STORE['base_states']['sensor.ecco_energy_pv_total']['state']) >= 30000)
check('the daily solar statistic of 12 Dec equals the energy of that simulated day', abs([x for x in seed.energy_stat_rows(w, 'solar', sd.D12, sd.D12 + sd.DAY, 'day', now)][0]['change'] - round(sd.kwh_of(sd.sim_day(sd.D12), 'solar', sd.D12 + sd.DAY), 3)) < 0.002)
try:
    seed.write_recorder(str(HERE), plan)
    check('write_recorder refuses cleanly where Home Assistant is not importable', False, 'it ran')
except SystemExit as exc:
    check('write_recorder refuses cleanly where Home Assistant is not importable (UNRUN otherwise)', 'not importable' in str(exc))

print('[6] the generic fill of ids that a dashboard names and the table does not supply')
from ecco_sim.scenario_store import merge_filled, load_filled  # noqa: E402
sys.path.insert(0, str(SIM.parent / 'iso'))
import fill_ids as fill  # noqa: E402
text = 'entities: [sensor.ecco_battery_soc, sensor.ecco_new_flag, input_number.ecco_new_level, script.turn_on, button.press, sensor.site_ecco_clock_dongle_x, input_datetime.ecco_when]'
got = fill.fill({'sensor.ecco_battery_soc'}, [text])
check('only unknown ids are filled; service names and an id with a prefix before the device slug are not', sorted(got) == ['input_datetime.ecco_when', 'input_number.ecco_new_level', 'sensor.ecco_new_flag'], str(sorted(got)))
check('a template fragment is not an entity id and is not filled', 'input_number.ecco_manual_slot_' not in fill.fill(set(), ['x: input_number.ecco_manual_slot_{{ n }}']) and not fill.fill(set(), ['x: input_number.ecco_manual_slot_{{ n }}']))
check('every filler is marked, and a number or helper carries the attributes the card needs to draw it', all(v['attributes'].get('ecco_sim_filled') is True for v in got.values()) and got['input_number.ecco_new_level']['attributes']['max'] == 100 and got['input_datetime.ecco_when']['attributes']['has_date'] is True)
check('a state the scenario supplies is never replaced by a filler', merge_filled({'sensor.a': {'state': '1'}}, {'sensor.a': {'state': '0'}, 'sensor.b': {'state': '0'}}) == {'sensor.a': {'state': '1'}, 'sensor.b': {'state': '0'}})
check('an absent fill file is an empty fill', load_filled(HERE / 'no_such_file.json') == {})

print()
if FAILURES:
    print(f'{len(FAILURES)} failure(s)')
    sys.exit(1)
print('ALL PASS')
