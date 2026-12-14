import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, mkdirSync, writeFileSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { writeResults, tableFor, worst } from '../lib/results.mjs';
import { writeContactSheet } from '../lib/contact.mjs';

const probe = (id, status, offenders = []) => ({ id, status, offenders, offenderCount: offenders.length });
const mkCase = (name, probes) => ({ case: { name }, probes, textLint: { summary: { 'P1-forbidden-word': 2 } }, filled: { generic: ['sensor.a'] }, load: { bundles: [], thirdparty: [{ name: 'x', ok: false, error: 'boom' }], mount: { bad: [] } } });

test('RESULTS.md counts pass, fail and n/a per probe, lists the worst offenders and the lint and load problems', () => {
  const dir = mkdtempSync(join(tmpdir(), 'rig-res-'));
  mkdirSync(join(dir, 'overview'));
  const off = [{ kinds: ['text-size'], path: 'strip >> span' }];
  writeFileSync(join(dir, 'overview', 'a.json'), JSON.stringify(mkCase('a', [probe('text-size', 'fail', off), probe('f4', 'pass')])));
  writeFileSync(join(dir, 'overview', 'b.json'), JSON.stringify(mkCase('b', [probe('text-size', 'fail', off), probe('f4', 'n/a')])));
  const cases = [mkCase('a', [probe('text-size', 'fail', off), probe('f4', 'pass')]), mkCase('b', [probe('text-size', 'fail', off), probe('f4', 'n/a')])];
  assert.match(tableFor(cases), /\| text-size \| 0 \| 2 \| 0 \| 2 \|/);
  assert.match(tableFor(cases), /\| f4 \| 1 \| 0 \| 1 \| 0 \|/);
  assert.equal(worst(cases, 'text-size')[0], '  - text-size strip >> span (2 case(s), first: a)');
  assert.deepEqual(writeResults(dir, 'header'), ['overview']);
  const md = readFileSync(join(dir, 'RESULTS.md'), 'utf8');
  assert.match(md, /P1-forbidden-word 4/);
  assert.match(md, /third-party x: boom/);
  assert.match(md, /filled generically .*: 2/);
});
test('the contact sheet lists every picture with its verdicts and says what it is', () => {
  const dir = mkdtempSync(join(tmpdir(), 'rig-sheet-'));
  mkdirSync(join(dir, 'png')); mkdirSync(join(dir, 'strip'));
  writeFileSync(join(dir, 'png', 'case1.png'), 'x');
  writeFileSync(join(dir, 'strip', 'case1.json'), JSON.stringify({ case: { name: 'case1' }, probes: [{ id: 'f4', status: 'pass' }] }));
  assert.equal(writeContactSheet(dir, 'T'), 1);
  const html = readFileSync(join(dir, 'index.html'), 'utf8');
  assert.match(html, /case1/); assert.match(html, /f4:pass/); assert.match(html, /SYNTHETIC DATA/);
});
