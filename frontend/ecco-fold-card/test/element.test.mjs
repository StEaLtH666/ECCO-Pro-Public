// The element's behaviour with a fake DOM and a fake card helper: the folded tiles are created on the first opening only, kept alive afterwards, given
// hass while the fold is open, and never lost; a tile that may not be folded is open from the start; the person's tap is remembered for the page view
// only; a media query decides which variant of a tile shows and the count; a missing card gives a plain placeholder, never a blank.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { installFakeDom, fakeEnv, FakeNode, tick } from './fakedom.mjs';
import { tile, chart, heading, markdown, good } from './helpers.mjs';

const dom = installFakeDom();
const { EccoFoldCard, TAG, WORDS } = await import('../ecco-fold-card.js');

function make(cfg = good(), { env = fakeEnv(), width = 390, hass } = {}) {
  const card = new EccoFoldCard();
  card._width = width;
  card._env = env;
  card.setConfig(cfg);
  card.connectedCallback();
  if (hass !== undefined) card.hass = hass;
  const n = (sel) => card.shadowRoot.querySelector(sel);
  return { card, env, n };
}
const states = (name) => ({ states: { x: { state: name } }, themes: { darkMode: true } });

test('the element is registered once, with its picker entry, and has a stub configuration that validates', () => {
  assert.equal(dom.defs[TAG], EccoFoldCard);
  assert.equal(globalThis.window.customCards.filter((c) => c.type === TAG).length, 1);
  assert.match(globalThis.window.customCards[0].description, /never folded/);
  const stub = EccoFoldCard.getStubConfig();
  assert.doesNotThrow(() => new EccoFoldCard().setConfig(stub));
  assert.deepEqual(new EccoFoldCard().getGridOptions(), { columns: 'full', rows: 'auto' });
});

test('a bad configuration throws, so Home Assistant shows its error card with the reason instead of a silent blank', () => {
  const card = new EccoFoldCard();
  assert.throws(() => card.setConfig({ cards: [markdown()] }), /ECCO fold card: title is required/);
  assert.throws(() => card.setConfig({ title: 'T', cards: [markdown()], bogus: 1 }), /bogus is not a known option/);
});

test('closed at 390 px: the heading says what is inside and how many tiles, the body is hidden, nothing in it is created yet', async () => {
  const { card, env, n } = make(good(), { width: 390 });
  await tick();
  assert.equal(card.state.open, false);
  assert.equal(n('.toggle').getAttribute('aria-expanded'), 'false');
  assert.equal(n('[data-region="body"]').hidden, true);
  assert.equal(n('[data-slot="state"]').textContent, WORDS.show);
  assert.equal(n('[data-slot="count"]').textContent, '3 tiles');
  assert.equal(n('[data-region="head"]').hidden, false);
  assert.deepEqual(env.created, [], 'closed folded tiles are not created: the page does not pay for what nobody opened');
  assert.equal(card.state.started, false);
  assert.equal(card.getCardSize(), 1);
});

test('a tap opens it: the tiles are created once, in the configured order, with the wrapper options removed, and receive hass', async () => {
  const { card, env, n } = make(good(), { width: 390, hass: states('a') });
  const button = new FakeNode('button');
  button.setAttribute('data-act', 'toggle');
  const label = new FakeNode('span');
  button.appendChild(label);
  card.shadowRoot.click(label);   // a tap on the words inside the button
  await tick();
  assert.equal(card.state.open, true);
  assert.equal(n('.toggle').getAttribute('aria-expanded'), 'true');
  assert.equal(n('[data-region="body"]').hidden, false);
  assert.equal(n('[data-slot="state"]').textContent, WORDS.hide);
  assert.equal(n('.fold').getAttribute('data-open'), 'true');
  assert.deepEqual(env.created.map((e) => e.config.type), ['custom:apexcharts-card', 'custom:button-card', 'custom:button-card']);
  assert.deepEqual(env.created.map((e) => e.config.name ?? null), [null, 'Tariff now', 'Coming up']);
  assert.ok(env.created.every((e) => !('visibility' in e.config) && !('grid_options' in e.config)), 'the wrapper options are not forwarded');
  assert.ok('card_mod' in env.created[0].config, 'card_mod is kept');
  const body = n('[data-region="body"]');
  assert.equal(body.children.length, 3);
  assert.deepEqual(body.children.map((w) => w.children[0] === env.created[body.children.indexOf(w)]), [true, true, true], 'each wrapper holds its tile, in order');
  assert.ok(env.created.every((e) => e.hass && e.hass.states.x.state === 'a'), 'every tile has hass');
  assert.equal(card.getCardSize(), 8);
});

test('closing hides the body and keeps the tiles alive: a second opening creates nothing and the tiles get the newest hass at once', async () => {
  const { card, env, n } = make(good(), { width: 390, hass: states('a') });
  card.toggle();
  await tick();
  assert.equal(env.created.length, 3);
  card.toggle();
  assert.equal(card.state.open, false);
  assert.equal(n('[data-region="body"]').hidden, true);
  assert.equal(n('[data-slot="state"]').textContent, WORDS.show);
  card.hass = states('b');
  assert.ok(env.created.every((e) => e.hass.states.x.state === 'a'), 'a closed fold does not push hass into its hidden tiles');
  card.toggle();
  await tick();
  assert.equal(env.created.length, 3, 'nothing is created twice');
  assert.ok(env.created.every((e) => e.hass.states.x.state === 'b'), 'on opening, the newest hass is handed over');
  card.hass = states('c');
  assert.ok(env.created.every((e) => e.hass.states.x.state === 'c'), 'while open every push reaches every tile');
});

test('auto is open at 1600 px and wider, closed below it; a resize that crosses the width follows the default until the person taps', async () => {
  const { card, env } = make(good(), { width: 1920 });
  await tick();
  assert.equal(card.state.open, true, 'a wide screen starts open');
  assert.equal(env.created.length, 3);
  const b = make(good(), { width: 1599 });
  assert.equal(b.card.state.open, false);
  b.card._w = 1700;
  b.card._applyOpen();
  assert.equal(b.card.state.open, true, 'no tap yet: the default follows the width');
  b.card.toggle();
  assert.equal(b.card.state.open, false);
  b.card._w = 1920;
  b.card._applyOpen();
  assert.equal(b.card.state.open, false, "the person's choice wins over the width");
  assert.equal(b.card.state.userChoice, false);
});

test('default closed and default open fix the start whatever the width', async () => {
  assert.equal(make({ ...good(), default: 'closed' }, { width: 1920 }).card.state.open, false);
  assert.equal(make({ ...good(), default: 'open' }, { width: 390 }).card.state.open, true);
});

test('the choice is kept in the element only: no storage, no cookie, no service call, no network (the card never calls hass at all)', async () => {
  const calls = [];
  globalThis.localStorage = { setItem: () => calls.push('local'), getItem: () => null };
  globalThis.sessionStorage = { setItem: () => calls.push('session'), getItem: () => null };
  const { card } = make(good(), { width: 390, hass: { states: {}, callService: () => calls.push('service'), callWS: () => calls.push('ws'), themes: {} } });
  card.toggle();
  card.toggle();
  await tick();
  assert.deepEqual(calls, []);
  delete globalThis.localStorage;
  delete globalThis.sessionStorage;
});

test('a tile that may not be folded is drawn above the heading, open from the start, at any width, whatever the configuration asked', async () => {
  const control = tile('Toggle me', { tap_action: { action: 'toggle' } });
  const { card, env, n } = make({ ...good(), cards: [control, { type: 'custom:ecco-controls-card' }, tile('Quiet')] }, { width: 390, hass: states('a') });
  await tick();
  assert.equal(card.state.open, false);
  assert.equal(card.state.kept, 2);
  assert.equal(card.state.folded, 1);
  assert.deepEqual(env.created.map((e) => e.config.name ?? e.config.type), ['Toggle me', 'custom:ecco-controls-card'], 'the open tiles exist at once; the folded one waits');
  const kept = n('[data-region="kept"]');
  assert.equal(kept.children.length, 2);
  assert.ok(kept.children.every((w) => w.hidden === false), 'visible');
  assert.ok(env.created.every((e) => e.hass), 'and they receive hass');
  assert.equal(n('[data-slot="count"]').textContent, '1 tile', 'the count is the folded tiles only');
});

test('with nothing foldable the card is only the open tiles: no heading at all', async () => {
  const { card, n } = make({ title: 'T', cards: [{ type: 'custom:ecco-controls-card' }] }, { width: 390 });
  await tick();
  assert.equal(card.state.folded, 0);
  assert.equal(n('[data-region="head"]').hidden, true);
});

test('a screen condition decides which variant of a tile shows and the count; a media query change updates both', async () => {
  const wide = tile('Coming up', { visibility: [{ condition: 'screen', media_query: '(min-width: 1696px)' }] });
  const narrow = tile('Coming up', { visibility: [{ condition: 'screen', media_query: '(max-width: 1695px)' }] });
  let px = 390;
  const env = fakeEnv({ matches: (q) => (q.includes('min-width') ? px >= 1696 : px <= 1695) });
  const { card, n } = make({ title: 'T', cards: [chart(), wide, narrow] }, { env, width: 390 });
  assert.equal(n('[data-slot="count"]').textContent, '2 tiles', 'one of the two variants counts');
  card.toggle();
  await tick();
  const body = n('[data-region="body"]');
  assert.deepEqual(body.children.map((w) => w.hidden), [false, true, false], 'the wide variant is hidden on a phone');
  px = 1920;
  env.fire('(min-width: 1696px)');
  assert.deepEqual(body.children.map((w) => w.hidden), [false, false, true], 'the narrow variant is hidden on a wide screen');
  assert.equal(n('[data-slot="count"]').textContent, '2 tiles');
  assert.equal(card.state.visibleFolded, 2);
  assert.deepEqual(Object.keys(env.listeners).sort(), ['(max-width: 1695px)', '(min-width: 1696px)'], 'one listener per query');
  card.disconnectedCallback();
  assert.ok(Object.values(env.listeners).every((l) => l.length === 0), 'listeners are removed when the card leaves the page');
});

test('a card that is not installed, or refuses its configuration, gives a plain placeholder in its place and the other tiles still show', async () => {
  const env = fakeEnv({ defined: (t) => t !== 'apexcharts-card' });
  const { card, n } = make(good(), { env, width: 390 });
  card.toggle();
  await tick();
  await tick();
  const body = n('[data-region="body"]');
  assert.equal(body.children.length, 3);
  assert.match(body.children[0].children[0].textContent, /not installed/);
  assert.equal(body.children[1].children[0].config.name, 'Tariff now');
  const env2 = fakeEnv();
  env2.loadCardHelpers = async () => ({ createCardElement: async () => { const e = new FakeNode('hui-error-card'); return e; } });
  const b = make({ title: 'T', cards: [tile('A')] }, { env: env2, width: 390 });
  b.card.toggle();
  await tick();
  assert.match(b.n('[data-region="body"]').children[0].children[0].textContent, /did not accept its configuration/);
  const env3 = fakeEnv();
  env3.loadCardHelpers = async () => { throw new Error('helper failed'); };
  const c = make({ title: 'T', cards: [tile('A')] }, { env: env3, width: 390 });
  c.card.toggle();
  await tick();
  assert.match(c.n('[data-region="body"]').children[0].children[0].textContent, /did not accept/);
});

test('hass sets the theme attribute (follows Home Assistant, config wins) and a theme config is honoured', () => {
  const { card } = make(good(), { width: 390, hass: { states: {}, themes: { darkMode: false } } });
  assert.equal(card.getAttribute('data-ecco-theme'), 'light');
  card.hass = { states: {}, themes: { darkMode: true } };
  assert.equal(card.getAttribute('data-ecco-theme'), 'dark');
  const forced = make({ ...good(), theme: 'light' }, { width: 390, hass: { states: {}, themes: { darkMode: true } } });
  assert.equal(forced.card.getAttribute('data-ecco-theme'), 'light');
});

test('a new configuration keeps the person\'s choice and rebuilds the tiles', async () => {
  const { card, env } = make(good(), { width: 390 });
  card.toggle();
  await tick();
  assert.equal(env.created.length, 3);
  card.setConfig({ ...good(), title: 'Renamed' });
  assert.equal(card.state.open, true, 'the choice survives a reconfiguration');
  await tick();
  assert.equal(env.created.length, 6, 'the tiles are created again for the new configuration');
});

test('the heading, a heading card and a chart are all folded by default configuration', () => {
  const { card } = make({ title: 'T', cards: [heading(), chart(), markdown(), tile('x')] }, { width: 390 });
  assert.equal(card.state.folded, 4);
  assert.equal(card.state.kept, 0);
});

test('a card whose bundle loads late replaces its placeholder when the tag registers (a slow Home Assistant start), in place and in order', async () => {
  let ready = false;
  const env = fakeEnv({ defined: (t) => ready || t !== 'button-card' });
  const { card, n } = make({ title: 'T', cards: [tile('Late one'), markdown()] }, { env, width: 390, hass: states('a') });
  card.toggle();
  await tick();
  await tick();
  const body = n('[data-region="body"]');
  assert.match(body.children[0].children[0].textContent, /not installed/, 'first the plain sentence');
  ready = true;
  env.define('button-card');
  await tick();
  await tick();
  assert.equal(body.children.length, 2, 'still two wrappers, same order');
  assert.equal(body.children[0].children.length, 1, 'the sentence was removed, one tile in its place');
  assert.equal(body.children[0].children[0].config.name, 'Late one');
  assert.ok(body.children[0].children[0].hass, 'and it has hass');
});
