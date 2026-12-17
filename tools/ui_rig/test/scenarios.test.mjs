import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { SCENARIOS, STATES_4_5, STRIP_STATES, INTEL_VARIANTS, VIEWPORTS, OWNER_SIZES, buildWorld } from '../lib/scenarios.mjs';
import { STRIP_ENTITIES } from '../lib/views.mjs';
import { parseAutoInputs } from '../lib/gentle_math.mjs';
import { legacyFill, idsIn } from '../lib/legacy.mjs';
import { STRIP_FILE } from './helpers.mjs';

test('the table covers the 17 states of UI_SPEC 4.5, the six strip states and the Intelligence variants', () => {
  assert.equal(STATES_4_5.length, 17);
  for (const s of [...STATES_4_5, ...Object.values(STRIP_STATES), ...INTEL_VARIANTS]) assert.ok(SCENARIOS[s], 'missing scenario ' + s);
  assert.equal(Object.keys(STRIP_STATES).length, 6);
  assert.deepEqual(OWNER_SIZES.map((k) => VIEWPORTS[k].w), [390, 820, 1440]);
  for (const k of ['phone360', 'phone390', 'phone412', 'tablet820', 'tablet1180', 'docked900', 'desktop1440', 'large1696', 'wall1920', 'wall2560']) assert.ok(VIEWPORTS[k], k);
});

test('every scenario builds, uses only repository placeholder entity ids and has no state without a string value', () => {
  for (const id of Object.keys(SCENARIOS)) {
    const w = buildWorld(id);
    assert.ok(Object.keys(w.states).length > 250, id);
    for (const [eid, s] of Object.entries(w.states)) {
      assert.match(eid, /^[a-z_]+\.[a-z0-9_]+$/, eid);
      assert.equal(typeof s.state, 'string', eid);
    }
  }
});

test('the data map ids are all supplied (when the design folder is present on this PC)', { skip: !process.env.ECCO_RIG_DATA_MAP || !existsSync(process.env.ECCO_RIG_DATA_MAP) }, () => {
  const ids = Object.keys(JSON.parse(readFileSync(process.env.ECCO_RIG_DATA_MAP, 'utf8')).entities);
  assert.equal(ids.length, 219);
  const w = buildWorld('gentle_running');
  assert.deepEqual(ids.filter((i) => !(i in w.states)), []);
});

test('gentle_running: house 1.4 kW, battery 3.0 kW charging, grid 4.4 kW, 57 %, the package sentence and 23 fields', () => {
  const w = buildWorld('gentle_running');
  const S = (id) => w.states[id].state;
  assert.equal(S('sensor.ecco_house_power'), '1400'); assert.equal(S('sensor.ecco_battery_power'), '-3000'); assert.equal(S('sensor.ecco_grid_power'), '4400'); assert.equal(S('sensor.ecco_battery_soc'), '57.0');
  assert.equal(S('sensor.ecco_gentle_auto_status'), 'Charging at 60 A (Auto), on track to reach 80% by 03:22.');
  const p = parseAutoInputs(S('sensor.ecco_gentle_auto_inputs'));
  assert.equal(p.fields, 23); assert.equal(p.ok, true);
});

test('honest fallbacks are scenarios: no Grid slot, BAD auto_inputs, stale Intelligence, unreadable latch, never-pressed buttons', () => {
  const ng = buildWorld('no_grid_slot').states;
  for (const id of ['sensor.ecco_gentle_window_start', 'sensor.ecco_gentle_window_end', 'sensor.ecco_nightly_next_start']) assert.equal(ng[id].state, 'unavailable');
  assert.equal(parseAutoInputs(ng['sensor.ecco_gentle_auto_inputs'].state).code, 'WINDOW_UNDERIVABLE');
  assert.equal(parseAutoInputs(buildWorld('bad_auto_inputs').states['sensor.ecco_gentle_auto_inputs'].state).code, 'IMPORT_INVALID');
  const st = buildWorld('intelligence_stale').states;
  assert.equal(st['sensor.ecco_intel_status'].state, 'STALE'); assert.equal(st['binary_sensor.ecco_intel_fresh'].state, 'off'); assert.equal(st['sensor.ecco_intent_tonight_status'].state, 'STALE');
  assert.equal(buildWorld('latch_unreadable').states['binary_sensor.ecco_recovery_latch'].state, 'unavailable');
  assert.equal(buildWorld('install_day').states[STRIP_ENTITIES.f4_button].state, 'unknown');
  assert.notEqual(buildWorld('idle').states[STRIP_ENTITIES.f4_button].state, 'unknown');
  const tel = buildWorld('telemetry_stale').states;
  assert.equal(tel['sensor.ecco_battery_soc'].state, 'unavailable'); assert.equal(tel['sensor.ecco_house_power'].state, 'unavailable');
  assert.equal(parseAutoInputs(tel['sensor.ecco_gentle_auto_inputs'].state).code, 'TELEMETRY_OFFLINE');
  assert.equal(buildWorld('ha_lost').connected, false);
});

test('window sensors read the Grid slot within 12 h: available in the afternoon, unavailable at 10:00', () => {
  assert.notEqual(buildWorld('idle').states['sensor.ecco_gentle_window_start'].state, 'unavailable');
  assert.equal(buildWorld('no_grid_slot').states['sensor.ecco_gentle_window_start'].state, 'unavailable');
});

test('the strip of the release candidate derives the level and F4 visibility each scenario declares (the model of record)', async () => {
  const strip = await import(pathToFileURL(STRIP_FILE).href);
  for (const id of Object.keys(SCENARIOS)) {
    const w = buildWorld(id);
    const m = strip.deriveStatus({ entities: STRIP_ENTITIES }, (eid) => w.states[eid], w.nowMs, { timeZone: 'UTC' });
    assert.equal(m.level, w.expect.level, `${id}: level ${m.level}`);
    assert.equal(m.f4.visible, w.expect.f4Visible, `${id}: f4 visible`);
  }
});

test('UI-01 is fixed in the restyled strip: a never-pressed button (unknown) leaves the strip F4 enabled, as the scenario declares (at d61ffb4 this was the defect and the assertion was false)', async () => {
  const strip = await import(pathToFileURL(STRIP_FILE).href);
  const w = buildWorld('install_day');
  const m = strip.deriveStatus({ entities: STRIP_ENTITIES }, (eid) => w.states[eid], w.nowMs, { timeZone: 'UTC' });
  assert.equal(w.expect.f4Enabled, true, 'the scenario declares the specified behaviour');
  // UI3: lane D's fix (the strip reads a never-pressed button as pressable) flips this one assertion, as the first version of this test said it would
  assert.equal(m.f4.enabled, true, 'the strip treats unknown as available and only unavailable or missing as disabled (review finding UI-01, fixed)');
});

test('legacyFill supplies the Energy Actions blocks from the moment and reports every generic id', () => {
  const w = buildWorld('free_power_running');
  const card = { type: 'custom:ecco-energy-actions-card', free_power: { active: 'binary_sensor.fx_active', status: 'sensor.fx_status', write_enable: 'switch.fx_we', start: 'button.fx_start' }, schedule: {}, dump_to_grid: {}, plan: {} };
  const r = legacyFill(w.states, [card, { type: 'entities', entities: ['sensor.fx_unmodelled', 'sensor.ecco_battery_soc'] }], w.moment);
  assert.equal(w.states['binary_sensor.fx_active'].state, 'on');
  assert.equal(w.states['sensor.fx_status'].state, 'Running');
  assert.ok(r.generic.includes('sensor.fx_unmodelled'));
  assert.deepEqual([...idsIn({ a: ['sensor.a_b', 'not an id'], b: { c: 'button.x_y' } })].sort(), ['button.x_y', 'sensor.a_b']);
});
