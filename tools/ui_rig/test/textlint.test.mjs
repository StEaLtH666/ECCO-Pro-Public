import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, writeFileSync, mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { lintString, lintDump, lintCopyFile, collectStrings, KEY_PHRASES, MAX_LEN } from '../lib/textlint.mjs';
import { rawHex, surfaceVarReads, disabledGradient, lintTree } from '../lib/sourcelint.mjs';

const rules = (text, scope) => lintString(text, 'x', { scope }).map((f) => f.rule + ':' + f.detail);

test('form rules: ASCII, 200 characters, no exclamation mark, "80 %"', () => {
  assert.deepEqual(rules('All clear. ECCO is watching and nothing needs you.'), []);
  assert.ok(rules('Price \u00a31.20').some((r) => r.startsWith('F1')));
  assert.ok(rules('x'.repeat(MAX_LEN + 1)).some((r) => r.startsWith('F2')));
  assert.deepEqual(rules('x'.repeat(MAX_LEN)), []);
  assert.ok(rules('Done!').some((r) => r.startsWith('F3')));
  assert.ok(rules('Charging to 80% by 05:30.').some((r) => r.startsWith('F4')));
  assert.deepEqual(rules('Charging to 80 % by 05:30.'), []);
});
test('Production forbids the technical words, entity ids and instructions; Geek does not', () => {
  for (const bad of ['Register 230 is set', 'the lease ends', 'a snapshot was taken', 'SOC is 57', 'PV power', 'CT clamp', 'press F4', 'dead-man timer', 'SHADOW mode', 'failback', 'Fallback V1', 'V1 terms', 'Known-Good profile', 'TOU table', 'write-enable', 'Modbus', 'watchdog', 'transaction', 'Profile V2']) {
    assert.ok(rules(bad, 'production').some((r) => r.startsWith('P1')), bad);
    assert.ok(!rules(bad, 'geek').some((r) => r.startsWith('P')), 'geek may carry: ' + bad);
  }
  assert.ok(rules('see sensor.ecco_battery_soc', 'production').some((r) => r.startsWith('P2')));
  assert.ok(rules('the id ecco_thing', 'production').some((r) => r.startsWith('P2')));
  for (const adv of ['Press END now', 'then Force it', 'Accept the recovery', 'START the charge', 'tap Start to go']) assert.ok(rules(adv, 'production').some((r) => r.startsWith('P3')), adv);
  for (const fine of ['Start now', 'Arm', 'The charge ends by itself.', 'It starts at 00:30.', 'Start takes two steps: Arm, then Start now.']) assert.deepEqual(rules(fine, 'production'), [], fine);
  assert.deepEqual(rules('Battery level 57 %. Saved profile is valid. 5-minute safety timer armed.', 'production'), []);
});
test('rendered text: the key safety sentences occur once per view, the STOP button is counted as the label, not the caption', () => {
  const dump = (texts) => texts.map((t) => ({ text: t, tag: 'span', cls: '', card: 'c' }));
  const ok = dump(['STOP GRID CHARGING', 'STOP GRID CHARGING. It stops grid charging only; it changes nothing else.', 'Your reserve, 5 %, is a planning limit. It is not a guaranteed emergency reserve.', '11 kW import limit, never raised.', 'If lost, the dongle stops grid charging after 5 minutes.', 'Advice only: ECCO shows this and applies nothing.']);
  const r = lintDump(ok, { view: 'overview' });
  assert.deepEqual(r.findings, []);
  assert.deepEqual(r.counts, { reserve: 1, ceiling: 1, timer: 1, 'stop-button': 1, 'advice-only': 1 });
  const twice = lintDump([...ok, ...ok.slice(0, 1), { text: 'not a guaranteed emergency reserve', tag: 'p', cls: '', card: 'd' }], { view: 'overview' });
  assert.deepEqual(twice.findings.map((f) => f.text).sort(), ['reserve', 'stop-button']);
  assert.equal(KEY_PHRASES.length, 5);
  assert.equal(lintDump(dump(['Register 230', 'dead-man']), { scope: 'geek' }).findings.length, 0, 'Geek may repeat and may use the words');
});
test('copy.ts files are read through Node type stripping: strings found at any depth, functions counted not called', async () => {
  const dir = mkdtempSync(join(tmpdir(), 'rig-copy-'));
  const f = join(dir, 'copy.ts');
  writeFileSync(f, "export const COPY = { title: 'Gentle charging', nested: { a: 'Charging to 80% by 05:30', list: ['ok', 'Do it!'] }, fn: (n: number) => `n ${n}` };\nexport const ONE: string = 'Fine.';\n");
  const r = await lintCopyFile(f, { scope: 'production' });
  assert.equal(r.strings, 5);
  assert.deepEqual(r.functions, ['COPY.fn']);
  assert.deepEqual(r.findings.map((x) => x.rule).sort(), ['F3-exclamation', 'F4-percent-form']);
  assert.deepEqual(collectStrings({ a: ['x', { b: 'y' }] }).strings.map((s) => s.where), ['copy.a[0]', 'copy.a[1].b']);
});

test('source lint: raw hex, Home Assistant surface variables and a gradient on a disabled feature button', () => {
  assert.deepEqual(rawHex('a { color: #fff; } /* #123456 */\n// #abc\nb{background:#0f1830}').map((h) => h.value), ['#fff', '#0f1830']);
  assert.deepEqual(rawHex('const x = "#not-a-colour"; id="#main"'), []);
  assert.deepEqual(surfaceVarReads('c { color: var(--primary-text-color); background: var(--ecco-dock-solid); }').map((v) => v.value), ['--primary-text-color']);
  assert.equal(disabledGradient('.ecco-btn--feature[disabled] { background: linear-gradient(#fff,#000); }').length, 1);
  assert.equal(disabledGradient('.ecco-btn--feature[disabled] { background: none; border: 1px solid #fff; } .ecco-btn--feature { background: linear-gradient(#fff,#000); }').length, 0);
  const dir = mkdtempSync(join(tmpdir(), 'rig-src-'));
  mkdirSync(join(dir, 'frontend', 'ecco-fake-card', 'src'), { recursive: true });
  writeFileSync(join(dir, 'frontend', 'ecco-fake-card', 'src', 'a.ts'), "export const S = `a { color: #ff0000; background: var(--card-background-color); }`;\n");
  const f = lintTree(dir, ['ecco-fake-card', 'ecco-missing']);
  assert.deepEqual(f.map((x) => x.rule).sort(), ['I14-surface-variable', 'I5-raw-hex', 'missing']);
});

import { scanOutdated, OUTDATED } from '../lib/textlint.mjs';
test('AC-6: the outdated Start-button and V1 phrases are found in a text, with their lines', () => {
  assert.equal(OUTDATED.length, 11);
  const hits = scanOutdated('fine line\nPartial protection only: the Start button can still be pressed.\nKnown-Good profile in V1\nBackup reserve', 'ecco_geek.yaml');
  assert.deepEqual(hits.map((h) => `${h.where} ${h.detail}`), ['ecco_geek.yaml:2 Partial protection only', 'ecco_geek.yaml:2 can still be pressed', 'ecco_geek.yaml:3 in V1', 'ecco_geek.yaml:3 Known-Good', 'ecco_geek.yaml:4 Backup reserve']);
  assert.deepEqual(scanOutdated('Saved profile is valid. The dongle also refuses a start while this is on.'), []);
});
