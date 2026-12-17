// UI3: the element keeps a fold the user toggled across state pushes, does not paint an unchanged panel again, and writes the look attributes on its host.
import test from 'node:test';
import assert from 'node:assert/strict';
import { installFakeDom } from './fakedom.mjs';
import { CFG, NOW, pack, RECOVERED } from './helpers.mjs';

installFakeDom();
const mod = await import('../ecco-recovery-panel-card.js?folds');

function make(over = {}, cfg = CFG) {
  const el = new mod.EccoRecoveryPanelCard();
  const attrs = {};
  el.setAttribute = (k, v) => { attrs[k] = v; };
  el.getAttribute = (k) => (k in attrs ? attrs[k] : null);
  el.removeAttribute = (k) => { delete attrs[k]; };
  el.connectedCallback();
  el._now = () => NOW;
  el.setConfig(cfg);
  const push = (o, extra = {}) => { el.hass = { states: pack(o), config: { time_zone: 'UTC' }, themes: extra.themes, callService: () => {} }; };
  push(over);
  return { el, root: el.shadowRoot, push, attrs };
}
const summaryClick = (fold, isOpen) => ({ closest: (sel) => (sel === 'summary' ? { parentElement: { open: isOpen, dataset: { fold } } } : null) });

test('a fold the user opened stays open when the next state push arrives, and a fold the user closed stays closed while a latch asks for it open', () => {
  const { root, push, el } = make();
  assert.doesNotMatch(root.innerHTML, /data-fold="journal" open>/);
  root.click(summaryClick('journal', false), true);
  push({});
  assert.match(root.innerHTML, /data-fold="journal" open>/, 'opened by the user, kept');
  push(RECOVERED);
  assert.match(root.innerHTML, /data-fold="record" open>/, 'the latch opens the record by itself');
  root.click(summaryClick('record', true), true);
  push(RECOVERED);
  assert.doesNotMatch(root.innerHTML, /data-fold="record" open>/, 'closed by the user, kept');
  el.disconnectedCallback();
});

test('an untrusted click on a summary changes nothing', () => {
  const { root, push } = make();
  root.click(summaryClick('journal', false), false);
  push({});
  assert.doesNotMatch(root.innerHTML, /data-fold="journal" open>/);
});

test('a state push that changes nothing a person can see does not paint again (the DOM, the focus and the folds are kept)', () => {
  const { root, push } = make();
  let writes = 0;
  let html = root.innerHTML;
  Object.defineProperty(root, 'innerHTML', { get: () => html, set: (v) => { writes += 1; html = v; } });
  push({}); push({}); push({ recovery_status: 'ECCO is idle and supervised.' });
  assert.equal(writes, 0, 'identical panel, no write');
  push({ recovery_status: 'something else' });
  assert.equal(writes, 1, 'a visible change paints once');
});

test('the host carries the theme, the surface, and motion and perf only when asked; a dock is always dark', () => {
  const a = make();
  assert.equal(a.attrs['data-ecco-theme'], 'dark');
  assert.equal(a.attrs['data-surface'], 'flat');
  assert.equal('data-ecco-motion' in a.attrs, false);
  a.push({}, { themes: { darkMode: false } });
  assert.equal(a.attrs['data-ecco-theme'], 'light', 'a light Home Assistant theme');
  const b = make({}, { ...CFG, theme: 'light', surface: 'dock', motion: 'off', perf: 'low' });
  assert.equal(b.attrs['data-ecco-theme'], 'dark');
  assert.equal(b.attrs['data-surface'], 'dock');
  assert.equal(b.attrs['data-ecco-motion'], 'off');
  assert.equal(b.attrs['data-ecco-perf'], 'low');
  assert.match(b.root.innerHTML, /class="ecco-dock card /);
});

test('show_f4: false is read from the configuration by the element', () => {
  const { root } = make({}, { ...CFG, show_f4: false });
  assert.doesNotMatch(root.innerHTML, /data-act="f4"/);
  assert.match(root.innerHTML, /<div class="top solo">/);
});
