// The pure core of the Fold card: configuration, what may be folded (and what never is), visibility, the open state and the markup.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  TAG, WIDE_OPEN_FROM, FOLDABLE_TYPES, SAFE_ACTIONS, WORDS, validateConfig, foldability, foldBlockers, partition, childConfig, screenQueries,
  isVisible, defaultOpen, resolveOpen, countText, renderSkeleton, esc, moreInfoReadOnly,
} from '../ecco-fold-card.js';
import { tile, chart, heading, markdown, good, controls, hiddenControls } from './helpers.mjs';

test('the tag, the wide-open width and the lists the card works from', () => {
  assert.equal(TAG, 'ecco-fold-card');
  assert.equal(WIDE_OPEN_FROM, 1600, "the design package's wall width");
  assert.deepEqual([...FOLDABLE_TYPES], ['heading', 'markdown', 'custom:apexcharts-card', 'custom:button-card']);
  assert.deepEqual([...SAFE_ACTIONS], ['none', 'more-info']);
});

// ---- configuration --------------------------------------------------------------------------------------------------------------------
test('a good configuration is accepted and normalised', () => {
  const r = validateConfig(good());
  assert.equal(r.ok, true, r.errors.join(' '));
  assert.deepEqual([r.config.title, r.config.mode, r.config.openFrom, r.config.theme, r.config.cards.length], ['Tariff details', 'auto', 1600, 'auto', 3]);
  const r2 = validateConfig({ title: 'T', cards: [markdown()], default: 'open', open_from: 900, theme: 'light', grid_options: { columns: 'full', rows: 'auto' }, visibility: [] });
  assert.equal(r2.ok, true);
  assert.deepEqual([r2.config.mode, r2.config.openFrom, r2.config.theme], ['open', 900, 'light']);
});

test('a bad configuration is refused with a reason for each fault and never throws', () => {
  const bad = (cfg) => validateConfig(cfg);
  assert.equal(bad(null).ok, false);
  assert.equal(bad([]).ok, false);
  assert.match(bad({ cards: [markdown()] }).errors.join(' '), /title is required/);
  assert.match(bad({ title: '  ', cards: [markdown()] }).errors.join(' '), /title is required/);
  assert.match(bad({ title: 'café', cards: [markdown()] }).errors.join(' '), /plain text/);
  assert.match(bad({ title: 'x'.repeat(81), cards: [markdown()] }).errors.join(' '), /80 characters/);
  assert.match(bad({ title: 'T', contents: 'y'.repeat(201), cards: [markdown()] }).errors.join(' '), /200 characters/);
  assert.match(bad({ title: 'T' }).errors.join(' '), /cards must list/);
  assert.match(bad({ title: 'T', cards: [] }).errors.join(' '), /cards must list/);
  assert.match(bad({ title: 'T', cards: [{ name: 'no type' }] }).errors.join(' '), /cards\[0\] needs a type/);
  assert.match(bad({ title: 'T', cards: [markdown()], default: 'sometimes' }).errors.join(' '), /default must be/);
  assert.match(bad({ title: 'T', cards: [markdown()], open_from: 100 }).errors.join(' '), /open_from/);
  assert.match(bad({ title: 'T', cards: [markdown()], open_from: '1600' }).errors.join(' '), /open_from/);
  assert.match(bad({ title: 'T', cards: [markdown()], theme: 'blue' }).errors.join(' '), /theme must be/);
  assert.match(bad({ title: 'T', cards: [markdown()], colour: 'red' }).errors.join(' '), /colour is not a known option/);
});

// ---- what may be folded ---------------------------------------------------------------------------------------------------------------
test('the display tiles of the Production dashboard may be folded: a button-card with tap_action none, an ApexCharts card, a heading, a markdown note', () => {
  for (const [name, c] of [['tile', tile('Tariff now')], ['chart', chart()], ['heading', heading()], ['markdown', markdown()]]) {
    const f = foldability(c);
    assert.equal(f.foldable, true, `${name}: ${f.reasons.join('; ')}`);
    assert.deepEqual(f.reasons, []);
  }
  // more-info is a read: it opens the entity's details and changes nothing
  assert.equal(foldability(tile('X', { tap_action: { action: 'more-info' } })).foldable, true);
  assert.equal(foldability(tile('X', { tap_action: { action: 'more-info' }, hold_action: { action: 'none' }, double_tap_action: { action: 'none' } })).foldable, true);
});

test('a tile that carries any control, action or script that could act is NEVER foldable, with a reason (17 kinds)', () => {
  const list = controls();
  assert.ok(list.length >= 17);
  for (const [what, c, why] of list) {
    const f = foldability(c);
    assert.equal(f.foldable, false, `${what} must not be foldable`);
    assert.match(f.reasons.join(' | '), why, `${what}: ${f.reasons.join(' | ')}`);
  }
});

test('VD-02: a control EMBEDDED in a tile, or behind a more-info dialog, is never folded (each of these folded on 9a8ef71)', () => {
  const list = hiddenControls();
  assert.ok(list.length >= 16);
  for (const [what, c, why] of list) {
    const f = foldability(c);
    assert.equal(f.foldable, false, `${what} must not be foldable`);
    assert.match(f.reasons.join(' | '), why, `${what}: ${f.reasons.join(' | ')}`);
  }
  // and through partition: every one of them is drawn open, above the heading, never folded
  const p = partition(list.map(([, c]) => c));
  assert.equal(p.folded.length, 0);
  assert.equal(p.kept.length, list.length);
});

test('VD-02: what stays foldable: a more-info on a read-only entity, a display of a control entity with tap none, nested display cards, ApexCharts series kinds', () => {
  const ok = (what, c) => { const f = foldability(c); assert.equal(f.foldable, true, `${what}: ${f.reasons.join('; ')}`); };
  for (const eid of ['sensor.example', 'binary_sensor.example', 'weather.example', 'sun.sun', 'person.example', 'calendar.example']) {
    ok(`more-info on ${eid} in the action`, tile('X', { tap_action: { action: 'more-info', entity: eid } }));
    ok(`more-info on ${eid} as the card entity`, tile('X', { entity: eid, tap_action: { action: 'more-info' } }));
  }
  ok('a tile that SHOWS a switch state but has tap none (a display, no dialog)', tile('X', { entity: 'switch.example', tap_action: { action: 'none' }, hold_action: { action: 'none' } }));
  ok('a tile whose more-info has no entity at all opens nothing', tile('X', { tap_action: { action: 'more-info' } }));
  ok('a nested markdown card (a foldable type)', tile('X', { custom_fields: { note: { card: { type: 'markdown', content: 'A note.' } } } }));
  ok('a nested button-card that says tap_action none', tile('X', { custom_fields: { a: { card: tile('inner') } } }));
  ok('ApexCharts series kinds and option blocks that carry a type of their own are not cards', {
    ...chart(),
    series: [{ entity: 'sensor.ecco_clock_dongle_ecco_battery_soc', type: 'area', name: 'A' }, { entity: 'sensor.example', type: 'column', name: 'B' }, { entity: 'sensor.example2', type: 'line' }],
    all_series_config: { type: 'line' },
    apex_config: { chart: { type: 'area' }, stroke: { curve: 'smooth' } },
    yaxis: [{ decimals: 1, apex_config: { title: { text: 'p/kWh' } } }],
  });
  ok('a heading with no badges', heading());
});

test('VD-02: the entity rule is exported and reads only the domain: read-only kinds pass, a control kind or an unreadable id does not', () => {
  for (const eid of ['sensor.a', 'binary_sensor.a', 'weather.home', 'sun.sun', 'person.x', 'zone.home', 'device_tracker.x', 'calendar.x', 'event.x', 'image.x', 'proximity.x']) assert.equal(moreInfoReadOnly(eid), true, eid);
  for (const eid of ['button.a', 'switch.a', 'script.a', 'input_boolean.a', 'input_button.a', 'input_number.a', 'input_select.a', 'input_text.a', 'input_datetime.a', 'number.a', 'select.a', 'text.a', 'light.a', 'fan.a', 'cover.a',
    'climate.a', 'lock.a', 'siren.a', 'valve.a', 'automation.a', 'scene.a', 'update.a', 'media_player.a', 'vacuum.a', 'alarm_control_panel.a', 'todo.a', 'humidifier.a']) assert.equal(moreInfoReadOnly(eid), false, eid);
  for (const bad of [undefined, null, '', 'sensor', 'sensor.', '.sensor', 'Sensor.A', 'sensor.a b', 'sensor.a.b', ['sensor.a'], { entity: 'sensor.a' }, 7]) assert.equal(moreInfoReadOnly(bad), false, JSON.stringify(bad));
});

test('the guard fails closed on what it cannot read: no type, not an object, an unknown action word', () => {
  assert.equal(foldability(null).foldable, false);
  assert.equal(foldability('markdown').foldable, false);
  assert.equal(foldability({}).foldable, false);
  assert.equal(foldability(tile('X', { tap_action: { action: 'fire-dom-event' } })).foldable, false);
  assert.equal(foldability(tile('X', { tap_action: { action: 'url', url_path: 'https://example.invalid' } })).foldable, false);
  assert.equal(foldability(tile('X', { tap_action: { action: 'assist' } })).foldable, false);
  assert.equal(foldability(tile('X', { tap_action: {} })).foldable, false, 'an empty tap_action says nothing');
  assert.equal(foldability(tile('X', { tap_action: 'none' })).foldable, false, 'only the object form is recognised');
  assert.ok(foldBlockers(tile('X', { custom_fields: { a: 'x', b: ['[[[ return window.open("x"); ]]]'] } })).length > 0, 'script text inside a list');
});

test('partition keeps the order inside each group and puts every non-display tile in the open group', () => {
  const cards = [tile('A'), { type: 'custom:ecco-controls-card' }, chart(), tile('B', { tap_action: { action: 'toggle' } }), markdown()];
  const p = partition(cards);
  assert.deepEqual(p.folded.map((x) => x.index), [0, 2, 4]);
  assert.deepEqual(p.kept.map((x) => x.index), [1, 3]);
  assert.ok(p.kept.every((x) => x.reasons.length > 0));
  assert.ok(p.folded.every((x) => x.reasons.length === 0));
  assert.deepEqual(partition([]), { folded: [], kept: [] });
});

test("childConfig drops the options of Home Assistant's own wrapper (a hosted card does not get the wrapper) and keeps everything else", () => {
  const c = { ...chart(), visibility: [{ condition: 'screen', media_query: '(min-width: 1px)' }], layout_options: { x: 1 }, view_layout: { y: 1 } };
  const own = childConfig(c);
  for (const k of ['visibility', 'grid_options', 'layout_options', 'view_layout']) assert.ok(!(k in own), k);
  assert.ok('card_mod' in own && 'series' in own && 'section_mode' in own && own.type === 'custom:apexcharts-card');
  assert.ok('grid_options' in c, 'the input is not modified');
});

// ---- visibility -----------------------------------------------------------------------------------------------------------------------
test('a screen condition is honoured; a tile without one, or with a condition of another kind, always shows', () => {
  const wide = tile('W', { visibility: [{ condition: 'screen', media_query: '(min-width: 1696px)' }] });
  const narrow = tile('N', { visibility: [{ condition: 'screen', media_query: '(max-width: 1695px)' }] });
  const at = (px) => (q) => (q.includes('min-width') ? px >= 1696 : px <= 1695);
  assert.equal(isVisible(wide, at(1920)), true);
  assert.equal(isVisible(wide, at(1280)), false);
  assert.equal(isVisible(narrow, at(1920)), false);
  assert.equal(isVisible(narrow, at(390)), true);
  assert.equal(isVisible(tile('P'), () => false), true, 'no visibility at all');
  assert.equal(isVisible(tile('S', { visibility: [{ condition: 'state', entity: 'sensor.example', state: 'on' }] }), () => false), true, 'a state condition is not evaluated and never hides a tile');
  assert.equal(isVisible(tile('T', { visibility: [{ condition: 'screen', media_query: '(a)' }, { condition: 'screen', media_query: '(b)' }] }), (q) => q === '(a)'), false, 'all screen conditions must match');
  assert.equal(isVisible(wide, () => { throw new Error('no matchMedia'); }), true, 'a failing media query shows the tile');
  assert.deepEqual(screenQueries(wide), ['(min-width: 1696px)']);
  assert.deepEqual(screenQueries(tile('X')), []);
  assert.deepEqual(screenQueries(tile('X', { visibility: 'nonsense' })), []);
});

// ---- open or closed -------------------------------------------------------------------------------------------------------------------
test('auto starts closed on a phone, a tablet and a laptop, and open from 1600 px; closed and open fix it; the width is the card width', () => {
  for (const w of [0, 320, 366, 390, 768, 820, 1000, 1184, 1280, 1440, 1599]) assert.equal(defaultOpen('auto', w), false, `${w}`);
  for (const w of [1600, 1696, 1850, 1920, 2560]) assert.equal(defaultOpen('auto', w), true, `${w}`);
  for (const w of [0, 390, 1920]) { assert.equal(defaultOpen('closed', w), false); assert.equal(defaultOpen('open', w), true); }
  assert.equal(defaultOpen('auto', 900, 900), true, 'open_from');
  assert.equal(defaultOpen('auto', 899, 900), false);
  for (const bad of [undefined, null, NaN, '1700', Infinity]) assert.equal(defaultOpen('auto', bad), false, `an unmeasured or unreadable width stays closed: ${String(bad)}`);
});

test("the person's own tap wins over the default, in both directions, whatever the width", () => {
  assert.equal(resolveOpen(null, 'auto', 390), false);
  assert.equal(resolveOpen(true, 'auto', 390), true);
  assert.equal(resolveOpen(false, 'auto', 1920), false);
  assert.equal(resolveOpen(false, 'open', 390), false, 'closing an open-by-default fold sticks');
  assert.equal(resolveOpen(true, 'closed', 390), true);
  assert.equal(resolveOpen(undefined, 'auto', 1700), true, 'no choice yet follows the default');
});

test('the heading count is one tile or n tiles, in plain words', () => {
  assert.equal(countText(1), '1 tile');
  assert.equal(countText(2), '2 tiles');
  assert.equal(countText(4), '4 tiles');
  assert.equal(countText(0), '0 tiles');
  assert.equal(WORDS.show, 'Show');
  assert.equal(WORDS.hide, 'Hide');
});

// ---- markup ---------------------------------------------------------------------------------------------------------------------------
test('the markup: one heading with a real button (type button, aria-expanded false, aria-controls), a region body that starts hidden, the open tiles above the heading', () => {
  const html = renderSkeleton(validateConfig(good()).config);
  assert.match(html, /<h3 class="head"[^>]*><button type="button" class="toggle" id="toggle" aria-expanded="false" aria-controls="body" data-act="toggle">/);
  assert.match(html, /<div class="body" id="body" role="region" aria-labelledby="title" data-region="body" hidden><\/div>/);
  assert.match(html, /<span class="title" id="title">Tariff details<\/span>/, 'the region is labelled by the title alone, not by the whole button text');
  assert.ok(html.indexOf('data-region="kept"') < html.indexOf('data-region="head"'), 'the open tiles come first');
  assert.match(html, /<span class="contents">Rates chart and tariff tiles<\/span>/);
  assert.match(html, /<span class="state" data-slot="state">Show<\/span>/);
  assert.match(html, /aria-hidden="true" focusable="false"/, 'the chevron is decoration');
  assert.doesNotMatch(html, /\son[a-z]+=|javascript:|<script/i, 'no inline handler, no script');
});

test('the markup escapes the title and the contents, and omits the contents line when there is none', () => {
  const c = validateConfig({ title: 'A & B <i>', contents: 'x "y" <b>', cards: [markdown()] }).config;
  const html = renderSkeleton(c);
  assert.match(html, /A &amp; B &lt;i&gt;/);
  assert.match(html, /x &quot;y&quot; &lt;b&gt;/);
  assert.doesNotMatch(html, /<i>|<b>/);
  assert.doesNotMatch(renderSkeleton(validateConfig({ title: 'Only a title', cards: [markdown()] }).config), /class="contents"/);
  assert.equal(esc(null), '');
  assert.equal(esc('a<b'), 'a&lt;b');
});

test('the stylesheet: a 48 px or taller heading button, a visible focus ring, no raw colour and no Home Assistant variable outside the generated token block', () => {
  const html = renderSkeleton(validateConfig(good()).config);
  const css = html.slice(html.indexOf('<style>'), html.indexOf('</style>'));
  assert.match(css, /\.toggle\{[^}]*min-height:52px/);
  assert.match(css, /\.toggle:focus-visible\{outline:3px solid var\(--ecco-focus\)/);
  const own = css.slice(css.lastIndexOf(':host{display:block;font-family'));
  assert.doesNotMatch(own, /#[0-9a-fA-F]{3,8}\b/, 'no raw colour');
  assert.doesNotMatch(own, /var\(--(primary|secondary|card|ha|paper|mdc)-/, 'no Home Assistant variable');
  assert.match(own, /prefers-reduced-motion:reduce/);
});
