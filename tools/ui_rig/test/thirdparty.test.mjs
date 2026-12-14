import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { THIRD_PARTY, available, loadList, dirOf } from '../lib/thirdparty.mjs';

test('the nine third-party cards of UI_SPEC 7.1 are listed, card-mod first, every sample uses repository placeholder ids only', () => {
  assert.equal(THIRD_PARTY.length, 9);
  assert.deepEqual(THIRD_PARTY.map((t) => t.name).sort(), ['apexcharts-card', 'button-card', 'card-mod', 'layout-card', 'mini-graph-card', 'mushroom', 'power-flow-card-plus', 'stack-in-card', 'sunsynk-power-flow-card']);
  assert.equal(THIRD_PARTY.slice().sort((a, b) => a.order - b.order)[0].name, 'card-mod');
  const text = JSON.stringify(THIRD_PARTY);
  assert.ok(!/\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b/.test(text));
});
test('available() and loadList() read only what is in the folder named, in load order, as modules; a missing folder is an empty list', () => {
  const saved = process.env.ECCO_RIG_THIRDPARTY;
  delete process.env.ECCO_RIG_THIRDPARTY;             // with no folder named and no environment variable there is nothing to load
  try { assert.deepEqual(available(null), []); assert.deepEqual(loadList(undefined), []); } finally { if (saved !== undefined) process.env.ECCO_RIG_THIRDPARTY = saved; }
  assert.deepEqual(loadList('C:/this/does/not/exist'), []);
  const dir = mkdtempSync(join(tmpdir(), 'rig-tp-'));
  for (const t of THIRD_PARTY.filter((x) => ['card-mod', 'button-card', 'mushroom'].includes(x.name))) { mkdirSync(join(dir, t.file, '..'), { recursive: true }); writeFileSync(join(dir, t.file), '/* fake */'); }
  assert.deepEqual(available(dir).map((t) => t.name).sort(), ['button-card', 'card-mod', 'mushroom']);
  assert.deepEqual(loadList(dir).map((t) => `${t.name}:${t.mode}`), ['card-mod:module', 'button-card:module', 'mushroom:module']);
  assert.deepEqual(loadList(dir, ['button-card']).map((t) => t.name), ['button-card']);
  assert.equal(dirOf('x'), 'x');
});
