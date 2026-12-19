// The verdict of every probe, judged on hand-made data (no browser): a probe can fail, can pass, and says n/a when nothing was there to check.
import test from 'node:test';
import assert from 'node:assert/strict';
import { verdict, contrastRatio, luminance, composite, lipFor, sizeClass, STATUS, errorVerdict } from '../probes/common.mjs';
import * as overflow from '../probes/overflow.mjs';
import * as textsize from '../probes/textsize.mjs';
import * as tap from '../probes/taptargets.mjs';
import * as contrast from '../probes/contrast.mjs';
import * as cons from '../probes/console.mjs';
import * as motion from '../probes/motion.mjs';
import * as perf from '../probes/perf.mjs';
import * as theme from '../probes/theme.mjs';
import * as geometry from '../probes/geometry.mjs';
import * as f4 from '../probes/f4.mjs';
import * as scroll from '../probes/scroll.mjs';
import * as hosting from '../probes/hosting.mjs';
import * as a11y from '../probes/a11y.mjs';
import * as identity from '../probes/identity.mjs';
import { PROBES, BY_ID } from '../probes/index.mjs';

test('a verdict is pass only when something was checked, n/a when nothing was, fail with any offender; an error is a failure', () => {
  assert.equal(verdict({ id: 'x', title: 'x', checked: 3, offenders: [] }).status, STATUS.PASS);
  assert.equal(verdict({ id: 'x', title: 'x', checked: 0, offenders: [] }).status, STATUS.NA);
  assert.equal(verdict({ id: 'x', title: 'x', checked: 0, offenders: [{}] }).status, STATUS.FAIL);
  assert.equal(errorVerdict('x', 'x', new Error('boom')).status, STATUS.FAIL);
  assert.equal(PROBES.length, 14);
  for (const p of PROBES) { assert.equal(typeof p.judge, 'function', p.id); assert.equal(typeof p.run, 'function', p.id); assert.ok(BY_ID[p.id]); }
});

test('WCAG arithmetic: white on black 21, grey on grey about 1.2, alpha composition', () => {
  assert.ok(Math.abs(contrastRatio([255, 255, 255], [0, 0, 0]) - 21) < 1e-6);
  assert.ok(contrastRatio([138, 138, 138], [119, 119, 119]) < 1.3);
  assert.deepEqual(composite([255, 255, 255], 0.5, [0, 0, 0]).map(Math.round), [128, 128, 128]);
  assert.ok(luminance([255, 255, 255]) > 0.99);
  assert.equal(lipFor(390), 44); assert.equal(lipFor(700), 52); assert.equal(lipFor(1200), 0);
  assert.deepEqual([359, 599, 600, 1199, 1440, 1920].map(sizeClass), ['phone', 'phone', 'tablet', 'tablet', 'desktop', 'wall']);
});

test('overflow: a document wider than the viewport and an element outside its container fail; none passes; nothing checked is n/a', () => {
  assert.equal(overflow.judge({ docOverflow: true, scrollWidth: 500, innerWidth: 390, checked: 5, offenders: [] }).status, 'fail');
  assert.equal(overflow.judge({ docOverflow: false, scrollWidth: 390, innerWidth: 390, checked: 5, offenders: [{ path: 'a', kinds: ['x'] }] }).status, 'fail');
  assert.equal(overflow.judge({ docOverflow: false, scrollWidth: 390, innerWidth: 390, checked: 5, offenders: [] }).status, 'pass');
});
test('text size: 12 px floor, 11 px only for tracked caps, wall labels 14 and figures 28', () => {
  const row = (o) => ({ path: 'p', text: 't', size: 12, upper: false, trackEm: 0, wall: false, kind: 'text', ...o });
  assert.equal(textsize.judge({ rows: [row({ size: 11.5 })] }).status, 'fail');
  assert.equal(textsize.judge({ rows: [row({ size: 11, upper: true, trackEm: 0.1 })] }).status, 'pass');
  assert.equal(textsize.judge({ rows: [row({ size: 11, upper: true, trackEm: 0.02 })] }).status, 'fail');
  assert.equal(textsize.judge({ rows: [row({ size: 12, wall: true, kind: 'label' })] }).status, 'fail');
  assert.equal(textsize.judge({ rows: [row({ size: 24, wall: true, kind: 'figure' })] }).status, 'fail');
  assert.equal(textsize.judge({ rows: [row({ size: 28, wall: true, kind: 'figure' }), row({ size: 14, wall: true, kind: 'label' })] }).status, 'pass');
  assert.equal(textsize.judge({ rows: [] }).status, 'n/a');
});
test('tap targets: 44 x 44, the F4 button 56 high, an inline link exempt', () => {
  const r = (o) => ({ path: 'p', tag: 'button', name: 'b', w: 44, h: 44, disabled: false, inline: false, f4: false, ...o });
  assert.equal(tap.judge({ rows: [r({ w: 30 })] }).status, 'fail');
  assert.equal(tap.judge({ rows: [r({ f4: true, h: 48 })] }).status, 'fail');
  assert.equal(tap.judge({ rows: [r({ f4: true, h: 56 }), r({})] }).status, 'pass');
  assert.equal(tap.judge({ rows: [r({ w: 10, h: 10, inline: true, tag: 'a' })] }).status, 'n/a');
});
test('contrast: light text on a bright backdrop fails, dark panel passes, body text needs 7 : 1', () => {
  const it = (o) => ({ path: 'p', text: 't', x: 0, y: 0, w: 10, h: 10, color: [255, 255, 255], alpha: 1, size: 16, weight: 400, body: false, ...o });
  const dark = { p95: [20, 30, 50], p05: [10, 15, 30], med: [15, 22, 40], n: 10 };
  const bright = { p95: [240, 240, 240], p05: [20, 30, 50], med: [130, 130, 130], n: 10 };
  assert.equal(contrast.judge({ items: [it({})], samples: [dark] }).status, 'pass');
  assert.equal(contrast.judge({ items: [it({ color: [232, 232, 240] })], samples: [bright] }).status, 'fail');
  assert.equal(contrast.judge({ items: [it({ color: [129, 144, 176], body: true })], samples: [{ p95: [15, 24, 48], p05: [15, 24, 48], med: [15, 24, 48], n: 5 }] }).status, 'fail');
  assert.equal(contrast.judge({ items: [it({ color: [129, 144, 176], body: false })], samples: [{ p95: [15, 24, 48], p05: [15, 24, 48], med: [15, 24, 48], n: 5 }] }).status, 'pass');
  assert.equal(contrast.judge({ items: [it({ color: [40, 40, 40] })], samples: [{ p95: [250, 250, 250], p05: [235, 235, 235], med: [245, 245, 245], n: 5 }] }).status, 'pass');   // dark text on light
  assert.equal(contrast.judge({ items: [], samples: [] }).status, 'n/a');
  assert.equal(contrast.judge({ items: [it({ alpha: 0.4 })], samples: [dark] }).status, 'fail', 'alpha is composited before the ratio');
});
test('contrast of graphics that carry meaning: 3 : 1 against the median of the four strips round the box', () => {
  const g = (o) => ({ path: 'p', kind: 'background', x: 10, y: 10, w: 100, h: 14, color: [232, 238, 252], alpha: 1, ...o });
  const dark = { p95: [32, 36, 44], p05: [32, 36, 44], med: [32, 36, 44], n: 5 };
  const mid = { p95: [58, 61, 70], p05: [58, 61, 70], med: [58, 61, 70], n: 5 };
  const four = (s) => [s, s, s, s];
  assert.equal(contrast.judge({ items: [], samples: [], graphics: { items: [g({})], samples: [four(dark)] } }).status, 'pass');
  assert.equal(contrast.judge({ items: [], samples: [], graphics: { items: [g({ color: [74, 77, 86] })], samples: [four(mid)] } }).status, 'fail');
  assert.equal(contrast.judge({ items: [], samples: [], graphics: { items: [g({ color: [74, 77, 86] })], samples: [four(mid)] } }).offenders[0].kinds[0], 'contrast-graphic');
  // one noisy strip (a neighbouring element) does not decide: the median does
  assert.equal(contrast.judge({ items: [], samples: [], graphics: { items: [g({})], samples: [[dark, dark, dark, { p95: [240, 240, 240], p05: [240, 240, 240], med: [240, 240, 240], n: 5 }]] } }).status, 'pass');
  assert.equal(contrast.judge({ items: [], samples: [], graphics: { items: [g({})], samples: [[null, null, null, null]] } }).status, 'n/a');
  assert.equal(contrast.strips({ x: 10, y: 20, w: 50, h: 8 }).length, 4);
  assert.deepEqual(contrast.strips({ x: 10, y: 20, w: 50, h: 8 })[0], { x: 10, y: 15, w: 50, h: 3 });
});
test('console: exceptions, console.error, blocked requests and card errors fail; an allow-list entry needs a reason', () => {
  const base = { exceptions: [], console: [], logs: [], blocked: [], failed: [], pageErrors: [], cards: [] };
  assert.equal(cons.judge(base).status, 'pass');
  assert.equal(cons.judge({ ...base, exceptions: [{ text: 'boom', url: '', line: 1 }] }).status, 'fail');
  assert.equal(cons.judge({ ...base, console: [{ type: 'error', text: 'x' }, { type: 'log', text: 'fine' }] }).offenderCount, 1);
  assert.equal(cons.judge({ ...base, blocked: [{ url: 'https://example.invalid/', type: 'Fetch' }] }).status, 'fail');
  assert.equal(cons.judge({ ...base, cards: [{ type: 'custom:x', ok: false, error: 'missing' }] }).status, 'fail');
  assert.equal(cons.judge({ ...base, console: [{ type: 'error', text: 'known warning' }] }, { allow: [{ pattern: 'known', reason: 'documented' }] }).status, 'pass');
  assert.throws(() => cons.judge(base, { allow: [{ pattern: 'x' }] }), /reason/);
  // the two run-wide allowances carry their reasons and are reported, not hidden
  const ro = cons.judge({ ...base, pageErrors: [{ kind: 'error', message: 'ResizeObserver loop completed with undelivered notifications.' }], failed: [{ url: 'file:///C:/local/ecco/scenes/09_christmas_night.png', error: 'net::ERR_FILE_NOT_FOUND', canceled: false }] });
  assert.equal(ro.status, 'pass');
  assert.equal(ro.measured.allowed.length, 2);
  assert.ok(ro.measured.allowed.every((x) => x.allowedBy.length > 20));
  assert.equal(cons.judge({ ...base, failed: [{ url: 'file:///C:/somewhere/else.png', error: 'net::ERR_FILE_NOT_FOUND', canceled: false }] }).status, 'fail');
  assert.ok(cons.DEFAULT_ALLOW.every((x) => x.reason));
});
test('reduced motion and perf low: an infinite running animation, a changing screenshot, a backdrop-filter or a translucent dock fail', () => {
  const none = { checked: 0, rows: [] };
  assert.equal(motion.judge({ animations: { checked: 1, rows: [{ infinite: true, playState: 'running', name: 'spin', target: 't' }] }, identical: true }).status, 'fail');
  assert.equal(motion.judge({ animations: { checked: 1, rows: [{ infinite: true, playState: 'paused', name: 'spin' }] }, identical: true }).status, 'pass');
  assert.equal(motion.judge({ animations: none, identical: false }).status, 'fail');
  assert.equal(motion.judge({ animations: none, identical: true }).status, 'pass');
  const dock = { path: 'd', cls: 'ecco-dock', backdrop: 'none', bgRgb: [15, 24, 48, 1], solidRgb: [15, 24, 48] };
  assert.equal(perf.judge({ animations: none, glass: { checked: 1, rows: [dock] } }).status, 'pass');
  assert.equal(perf.judge({ animations: none, glass: { checked: 1, rows: [{ ...dock, backdrop: 'blur(12px)' }] } }).status, 'fail');
  assert.equal(perf.judge({ animations: none, glass: { checked: 1, rows: [{ ...dock, bgRgb: [20, 30, 58, 0.5] }] } }).status, 'fail');
  assert.equal(perf.judge({ animations: none, glass: none }).status, 'n/a');
});
test('theme: scene surfaces stay dark in a light Home Assistant, flat ones follow it', () => {
  const r = (surface, t) => ({ path: 'p', theme: t, surface });
  assert.equal(theme.judge({ rows: [r('scene', 'light')], haDark: false }, { theme: 'light' }).status, 'fail');
  assert.equal(theme.judge({ rows: [r('flat', 'dark')], haDark: false }, { theme: 'light' }).status, 'fail');
  assert.equal(theme.judge({ rows: [r('scene', 'dark'), r('flat', 'light')], haDark: false }, { theme: 'light' }).status, 'pass');
  assert.equal(theme.judge({ rows: [], haDark: true }, {}).status, 'n/a');
});
test('geometry: the lip, the pin collisions and the phone pin count', () => {
  const R = (x, y, w, h) => ({ x, y, w, h });
  const base = { shells: 1, shellWidth: 360, stage: R(0, 0, 360, 300), lipVar: 44, lipBand: null, chips: [{ path: 'c', r: R(10, 10, 100, 30) }], docks: [{ path: 'd', r: R(0, 256, 360, 80) }], pins: [{ path: 'a', r: R(20, 80, 90, 40) }, { path: 'b', r: R(200, 120, 90, 40) }] };
  assert.equal(geometry.judge(base).status, 'pass');
  assert.equal(geometry.judge({ ...base, docks: [{ path: 'd', r: R(0, 300, 360, 80) }] }).status, 'fail');
  assert.equal(geometry.judge({ ...base, pins: [{ path: 'a', r: R(20, 80, 90, 40) }, { path: 'b', r: R(60, 100, 90, 40) }] }).status, 'fail');
  assert.equal(geometry.judge({ ...base, pins: [{ path: 'a', r: R(20, 15, 90, 40) }] }).status, 'fail');
  assert.equal(geometry.judge({ ...base, pins: [{ path: 'a', r: R(20, 260, 90, 30) }] }).status, 'fail');
  assert.equal(geometry.judge({ ...base, pins: Array.from({ length: 5 }, (_, i) => ({ path: 'p' + i, r: R(i * 70, 80, 60, 30) })) }, { viewportWidth: 390 }).status, 'fail');
  assert.equal(geometry.judge({ ...base, shellWidth: 1200, docks: [{ path: 'd', r: R(800, 0, 400, 500) }] }).status, 'pass', 'a wide shell has no lip');
  assert.equal(geometry.judge({ shells: 0, stage: null, docks: [], pins: [], chips: [] }).status, 'n/a');
});
test('F4: count against the expectation, height, company, and enabled while unknown (UI-01)', () => {
  const b = (o) => ({ path: 'b', name: 'STOP GRID CHARGING', disabled: false, h: 56, w: 200, region: 'r', beside: [], ...o });
  assert.equal(f4.judge({ f4: [b()] }, { expectF4: true }).status, 'pass');
  assert.equal(f4.judge({ f4: [b(), b()] }, { expectF4: true }).status, 'fail');
  assert.equal(f4.judge({ f4: [] }, { expectF4: true }).status, 'fail');
  assert.equal(f4.judge({ f4: [b()] }, { expectF4: false }).status, 'fail');
  assert.equal(f4.judge({ f4: [] }, { expectF4: false }).status, 'pass');
  assert.equal(f4.judge({ f4: [b({ h: 48 })] }, { expectF4: true }).status, 'fail');
  assert.equal(f4.judge({ f4: [b({ beside: ['END'] })] }, { expectF4: true }).status, 'fail');
  assert.equal(f4.judge({ f4: [b({ disabled: true })] }, { expectF4: true, expectEnabled: true }).status, 'fail');
  assert.equal(f4.judge({ f4: [b({ disabled: true })] }, { expectF4: true }).status, 'pass');
  assert.equal(f4.judge({ f4: [b()] }, {}).status, 'n/a');
});
test('scroll budget: over budget fails, within passes, no budget is n/a', () => {
  assert.equal(scroll.judge({ viewHeight: 7551, innerWidth: 390 }, { viewId: 'ecco-overview' }).status, 'fail');
  assert.equal(scroll.judge({ viewHeight: 2400, innerWidth: 390 }, { viewId: 'overview' }).status, 'pass');
  assert.equal(scroll.judge({ viewHeight: 1500, innerWidth: 820 }, { viewId: 'system-health' }).status, 'n/a');
  assert.equal(scroll.judge({ viewHeight: 1500, innerWidth: 1440 }, { viewId: 'overview' }).status, 'pass');
  assert.equal(scroll.BUDGETS.overview.phone, 2800); assert.equal(scroll.BUDGETS.gentle.desktop, 1100);
});
test('hosting: a replaced plate, a shell re-render, a backdrop root and a dead child each fail', () => {
  const ok = { begin: { ok: true, figure: '1' }, end: { ok: true, figure: '42', plateSame: true, shellMutations: 0 }, roots: { checked: 1, rows: [{ dock: 'd', backdrop: 'blur(8px)', roots: [] }] }, geometry: null };
  assert.equal(hosting.judge(ok).status, 'pass');
  assert.equal(hosting.judge({ ...ok, end: { ...ok.end, plateSame: false } }).status, 'fail');
  assert.equal(hosting.judge({ ...ok, end: { ...ok.end, shellMutations: 3 } }).status, 'fail');
  assert.equal(hosting.judge({ ...ok, end: { ...ok.end, figure: '1' } }).status, 'fail');
  assert.equal(hosting.judge({ ...ok, roots: { checked: 1, rows: [{ dock: 'd', backdrop: 'blur(8px)', roots: [{ path: 'w', why: ['filter'] }] }] } }).status, 'fail');
  assert.equal(hosting.judge({ ...ok, roots: { checked: 1, rows: [{ dock: 'd', backdrop: 'none', roots: [] }] } }).status, 'fail');
  assert.equal(hosting.judge({ begin: { ok: false, why: 'shell not found' } }).status, 'fail');
  const withEnd = (e) => ({ ...ok, end: { ...ok.end, ...e } });
  assert.equal(hosting.judge(withEnd({ renderCount0: 4, renderCount1: 4 })).status, 'pass');
  assert.equal(hosting.judge(withEnd({ renderCount0: 4, renderCount1: 5 })).status, 'fail');
  assert.equal(hosting.judge(withEnd({ setConfigCalls: 1 })).status, 'fail');
  assert.equal(hosting.judge(withEnd({ childHassNewest: false })).status, 'fail');
  assert.equal(hosting.judge(withEnd({ childHassNewest: null })).status, 'pass', 'a child with no readable hass is not judged on it');
  const good = { structure: { ok: true, docks: [{ tag: 'a-card' }, { tag: 'b-card' }], placeholders: 0, errors: 0 }, expectDocks: ['a-card', 'b-card'] };
  assert.equal(hosting.judge({ ...ok, ...good }).status, 'pass');
  assert.equal(hosting.judge({ ...ok, ...good, expectDocks: ['a-card', 'c-card'] }).status, 'fail');
  assert.equal(hosting.judge({ ...ok, ...good, structure: { ...good.structure, placeholders: 1 } }).status, 'fail');
  assert.equal(hosting.judge({ ...ok, ...good, structure: { ...good.structure, errors: 1 } }).status, 'fail');
});
test('a11y: strip roles, names, gauge labels, tabindex, title-only and the focus ring', () => {
  const d = { strips: [], controls: [], gauges: [], tabindex: [], titleOnly: [], focus: [] };
  assert.equal(a11y.judge({ ...d, strips: [{ path: 's', level: 'ok', role: 'status', loud: false }] }).status, 'pass');
  assert.equal(a11y.judge({ ...d, strips: [{ path: 's', level: 'critical', role: 'status', loud: true }] }).status, 'fail');
  assert.equal(a11y.judge({ ...d, controls: [{ path: 'b', tag: 'button', name: '' }] }).status, 'fail');
  assert.equal(a11y.judge({ ...d, gauges: [{ path: 'div.ecco-ring', label: '', role: '' }] }).status, 'fail');
  assert.equal(a11y.judge({ ...d, tabindex: [{ path: 'x', tabindex: '3' }] }).status, 'fail');
  assert.equal(a11y.judge({ ...d, focus: [{ path: 'b', name: 'Go', focusVisible: true, outlineStyle: 'none', outlineWidth: 0, boxShadow: 'none' }] }).status, 'fail');
  assert.equal(a11y.judge({ ...d, focus: [{ path: 'b', name: 'Go', focusVisible: true, outlineStyle: 'solid', outlineWidth: 3, boxShadow: 'none' }] }).status, 'pass');
});
test('identity: one shell with a known crop and a title chip; a safety sentence in a closed details fails', () => {
  const ok = { shells: [{ crop: 'garden' }], titleChips: 1, closedDetails: [] };
  assert.equal(identity.judge(ok, { expectShell: true }).status, 'pass');
  assert.equal(identity.judge({ ...ok, shells: [{ crop: 'forest' }] }, { expectShell: true }).status, 'fail');
  assert.equal(identity.judge({ ...ok, shells: [{ crop: 'sky', focus: 'panorama' }] }, { expectShell: true }).status, 'pass');
  assert.equal(identity.judge({ ...ok, shells: [{ crop: 'sky', focus: 'none' }] }, { expectShell: true }).status, 'pass');
  assert.equal(identity.judge({ ...ok, shells: [{ crop: 'sky', focus: 'moon' }] }, { expectShell: true }).status, 'fail');
  assert.equal(identity.judge({ ...ok, shells: [] }, { expectShell: true }).status, 'fail');
  assert.equal(identity.judge({ ...ok, titleChips: 0 }, { expectShell: true }).status, 'fail');
  assert.equal(identity.judge({ ...ok, closedDetails: [{ path: 'd', text: 'It is not a guaranteed emergency reserve.' }] }, {}).status, 'fail');
  assert.equal(identity.judge({ ...ok, closedDetails: [{ path: 'd', text: 'What Hold battery does' }] }, {}).status, 'pass');
});
