// Source guards for the Fold card: display only (no service, no network, no storage), no entity id, no raw colour outside the generated design block,
// the generated block present once, plain ASCII, and the README states what the card will not do.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('..', import.meta.url));
const src = readFileSync(root + 'ecco-fold-card.js', 'utf8').replace(/\r\n/g, '\n');
const readme = readFileSync(root + 'README.md', 'utf8').replace(/\r\n/g, '\n');
const begin = src.indexOf('// <ecco-design:begin');
const end = src.indexOf('// <ecco-design:end>');
const outside = src.slice(0, begin) + src.slice(end);
const code = outside.replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');

test('the generated design block is present exactly once, tokens only, and the file is plain ASCII', () => {
  assert.ok(begin > 0 && end > begin);
  assert.equal((src.match(/<ecco-design:begin/g) || []).length, 1);
  assert.match(src.slice(begin, begin + 80), /parts=tokens const=DESIGN_CSS/);
  assert.match(src, /const DESIGN_CSS = String\.raw`/);
  assert.ok(!/[^\x00-\x7f]/.test(src), 'plain ASCII');
});

test('display only: no service call, no websocket call, no network, no storage, no cookie, no eval, no dynamic import, no timer loop', () => {
  // the guard's own pattern names these words (it REFUSES a tile that holds them), so the calls are looked for in their call form
  assert.doesNotMatch(code, /\.\s*(callService|callWS|callApi|fetchWithAuth)\s*\(/, 'no call into hass');
  assert.doesNotMatch(code, /\bfetch\s*\(|XMLHttpRequest\s*\(|new\s+XMLHttpRequest|sendBeacon\s*\(|new\s+WebSocket|new\s+EventSource/, 'no network');
  assert.doesNotMatch(code, /\b(localStorage|sessionStorage|indexedDB)\s*[.\[]|document\s*\.\s*cookie/, 'no storage');
  assert.doesNotMatch(code, /\beval\s*\(|new\s+Function\s*\(|\bimport\s*\(|\bsetInterval\s*\(/, 'no eval, no dynamic import, no timer loop');
  assert.doesNotMatch(code, /https?:\/\//, 'no URL');
});

test('no entity id is spelled in the card and no site prefix', () => {
  assert.doesNotMatch(code, /\b(sensor|binary_sensor|button|switch|number|select|input_boolean|input_number|input_select|input_datetime|input_text|script|automation|light)\.[a-z0-9_]+/);
  assert.doesNotMatch(code, /ecco_clock_dongle|_ecco_/);
});

test('no raw colour and no Home Assistant variable in the card source outside the generated design block (identity rules I5 and I14)', () => {
  assert.doesNotMatch(code, /#[0-9a-fA-F]{3,8}\b/);
  assert.doesNotMatch(code, /var\(--(primary|secondary|card|ha|paper|mdc|state)-/);
  assert.doesNotMatch(code, /rgba?\(|hsla?\(/);
});

test('the card reads no hass state: the only use of hass is to hand it to the tiles it hosts, and its theme flag', () => {
  const uses = [...code.matchAll(/\bhass\b[^;\n]*/g)].map((m) => m[0]);
  assert.ok(uses.length > 0);
  assert.doesNotMatch(code, /hass\.states|\.states\[|\.attributes/, 'no entity is read');
  assert.match(code, /h\.themes\.darkMode/, 'the theme flag is the one thing read');
});

test('the README says what the card will not fold and that the choice is not stored', () => {
  assert.match(readme, /never folds/i);
  assert.match(readme, /STOP GRID CHARGING/);
  assert.match(readme, /no storage|nothing is stored|not stored/i);
  assert.match(readme, /display only/i);
});
