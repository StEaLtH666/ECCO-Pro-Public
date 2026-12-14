import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { exportScenarios, serialise, golden } from '../lib/export_scenarios.mjs';
import { SCENARIOS } from '../lib/scenarios.mjs';
import { REPO } from './helpers.mjs';

const FILE = join(REPO, 'tools', 'ui_rig', 'ecco_sim', 'custom_components', 'ecco_sim', 'data', 'scenarios.json');

test('the committed scenario file for ecco_sim is the generated one (regenerate with: node cli.mjs export-scenarios)', () => {
  const committed = readFileSync(FILE, 'utf8').replace(/\r\n/g, '\n');
  assert.equal(committed, serialise(exportScenarios()), 'data/scenarios.json is stale');
});
test('the export holds every scenario once, only the difference from the base, ASCII only and no real site prefix', () => {
  const o = exportScenarios();
  assert.deepEqual(Object.keys(o.scenarios).sort(), Object.keys(SCENARIOS).sort());
  assert.equal(Object.keys(o.scenarios.idle.set).length, 0);
  assert.ok(Object.keys(o.scenarios.latch_unreadable.set).length < 120);
  const text = serialise(o);
  assert.ok(!/[^\x20-\x7e\n]/.test(text));
  assert.equal(o.synthetic, true);
  assert.equal(golden().night_0210.house, 1400);
});
