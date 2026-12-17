// The Fold card in a real browser (headless Chrome): the heading is a real button a finger, a mouse and a keyboard can open; the tiles are created on the
// first opening and kept; a tile with a control stays open above the heading; a screen condition picks a variant; nothing is stored; and the rig's probes
// (overflow, text size, tap targets, contrast, console, accessibility) pass on the heading. SYNTHETIC DATA; the hosted tiles are the rig's stand-ins for the
// native cards (marked data-rig-standin and skipped by the probes), so this proves the card's own DOM, not the real cards and not the real Home Assistant.
import test, { before, after } from 'node:test';
import assert from 'node:assert/strict';
import { startRig, REPO, sleep } from './helpers.mjs';
import { findBundles } from '../lib/harness.mjs';
import { buildWorld } from '../lib/scenarios.mjs';
import { runProbes } from '../probes/index.mjs';

let rig;
before(async () => { rig = await startRig(); });
after(async () => { if (rig) await rig.stop(); });

const bundles = () => { const b = findBundles([REPO]); assert.ok(b['ecco-fold-card'], 'the Fold card bundle is found by its folder name'); return { 'ecco-fold-card': b['ecco-fold-card'] }; };
const note = (text) => ({ type: 'markdown', content: text });
const fold = (over = {}) => ({ type: 'custom:ecco-fold-card', title: 'Tariff details', contents: 'Rates, tariff intelligence, tariff now, coming up', grid_options: { columns: 'full', rows: 'auto' }, cards: [note('one'), { type: 'heading', heading: 'two' }, note('three')], ...over });
const viewOf = (card) => ({ max_columns: 4, sections: [{ column_span: 4, cards: [card] }] });
const load = (viewport, card, theme = 'dark') => rig.load({ viewport, theme, world: buildWorld('idle'), bundles: bundles(), view: viewOf(card) });

// the card's state as the page sees it
const probe = () => rig.evaluate(`(() => {
  const h = document.querySelector('ecco-fold-card'); const s = h.shadowRoot;
  const b = s.querySelector('.toggle'); const body = s.querySelector('[data-region="body"]'); const kept = s.querySelector('[data-region="kept"]');
  const r = b.getBoundingClientRect();
  return { hostH: Math.round(h.getBoundingClientRect().height), hostW: Math.round(h.getBoundingClientRect().width), btnH: Math.round(r.height), btnW: Math.round(r.width), btnY: Math.round(r.top),
    exp: b.getAttribute('aria-expanded'), controls: b.getAttribute('aria-controls'), tag: b.tagName, type: b.getAttribute('type'), name: b.innerText.replace(/\\s+/g, ' ').trim(),
    bodyHidden: body.hidden, bodyDisplay: getComputedStyle(body).display, bodyH: Math.round(body.getBoundingClientRect().height), kids: body.children.length,
    kidsVisible: Array.from(body.children).filter((k) => !k.hidden).length, keptKids: kept.children.length, keptY: kept.children.length ? Math.round(kept.getBoundingClientRect().top) : null,
    state: s.querySelector('[data-slot="state"]').textContent, count: s.querySelector('[data-slot="count"]').textContent,
    headHidden: s.querySelector('[data-region="head"]').hidden, region: body.getAttribute('role'), labelled: body.getAttribute('aria-labelledby'), theme: h.getAttribute('data-ecco-theme') };
})()`);
const center = () => rig.evaluate(`(() => { const b = document.querySelector('ecco-fold-card').shadowRoot.querySelector('.toggle'); const r = b.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; })()`);
const tap = async () => {
  const p = await center();
  for (const type of ['mousePressed', 'mouseReleased']) await rig.page.send('Input.dispatchMouseEvent', { type, x: p.x, y: p.y, button: 'left', clickCount: 1 });
  await sleep(250);
};
const key = async (name, code, vk, text) => {
  await rig.page.send('Input.dispatchKeyEvent', { type: 'keyDown', key: name, code, windowsVirtualKeyCode: vk, nativeVirtualKeyCode: vk, text });
  await rig.page.send('Input.dispatchKeyEvent', { type: 'keyUp', key: name, code, windowsVirtualKeyCode: vk, nativeVirtualKeyCode: vk });
  await sleep(250);
};

test('on a phone the fold starts closed: one real button of at least 48 px, aria-expanded false, a hidden region body, and nothing in it created yet', async () => {
  const rep = await load('phone390', fold());
  assert.equal(rep.mount.cards.length, 1); assert.ok(rep.mount.cards[0].ok, rep.mount.cards[0].error);
  const p = await probe();
  assert.deepEqual([p.tag, p.type, p.exp, p.controls, p.region, p.labelled], ['BUTTON', 'button', 'false', 'body', 'region', 'title']);
  assert.ok(p.btnH >= 48 && p.btnW >= 48, `touch target ${p.btnW} x ${p.btnH}`);
  assert.equal(p.bodyHidden, true); assert.equal(p.bodyDisplay, 'none'); assert.equal(p.kids, 0, 'nothing is created while closed');
  assert.equal(p.state, 'Show'); assert.equal(p.count, '3 tiles');
  assert.match(p.name, /Tariff details/); assert.match(p.name, /3 tiles/); assert.match(p.name, /Rates, tariff intelligence/);
  assert.ok(p.hostH <= 80, `a closed fold is one heading, ${p.hostH} px`);
  assert.equal(rig.page.exceptions.length, 0);
});

test('a tap opens it (the tiles are created, in order), a second tap closes it (they stay), a third opens it again without creating them twice', async () => {
  await load('phone390', fold());
  const closedH = (await probe()).hostH;
  await tap();
  const o = await probe();
  assert.deepEqual([o.exp, o.bodyHidden, o.kids, o.kidsVisible, o.state], ['true', false, 3, 3, 'Hide']);
  assert.ok(o.bodyH > 60 && o.hostH > closedH + 60, `open: body ${o.bodyH}, host ${o.hostH} against ${closedH}`);
  const order = await rig.evaluate(`Array.from(document.querySelector('ecco-fold-card').shadowRoot.querySelector('[data-region="body"]').children).map((k) => k.firstElementChild.tagName.toLowerCase())`);
  assert.deepEqual(order, ['hui-markdown-card', 'hui-heading-card', 'hui-markdown-card']);
  await tap();
  const c = await probe();
  assert.deepEqual([c.exp, c.bodyHidden, c.kids, c.state], ['false', true, 3, 'Show']);
  assert.ok(Math.abs(c.hostH - closedH) <= 2, 'closing returns the height');
  const mark = await rig.evaluate(`(() => { const k = document.querySelector('ecco-fold-card').shadowRoot.querySelector('[data-region="body"]').firstElementChild.firstElementChild; k.setAttribute('data-mine', '1'); return true; })()`);
  assert.equal(mark, true);
  await tap();
  const again = await rig.evaluate(`document.querySelector('ecco-fold-card').shadowRoot.querySelector('[data-region="body"]').firstElementChild.firstElementChild.getAttribute('data-mine')`);
  assert.equal(again, '1', 'the same tile element is still there: nothing was rebuilt');
  assert.equal((await probe()).kids, 3);
});

test('the keyboard opens and closes it: Enter and Space on the focused heading button', async () => {
  await load('phone390', fold());
  await rig.page.send('Emulation.setFocusEmulationEnabled', { enabled: true });
  try {
    await rig.evaluate(`document.querySelector('ecco-fold-card').shadowRoot.querySelector('.toggle').focus()`);
    assert.equal((await probe()).exp, 'false');
    await key('Enter', 'Enter', 13, '\r');
    assert.equal((await probe()).exp, 'true', 'Enter opens');
    await key('Enter', 'Enter', 13, '\r');
    assert.equal((await probe()).exp, 'false', 'Enter closes');
    await key(' ', 'Space', 32, ' ');
    assert.equal((await probe()).exp, 'true', 'Space opens');
    const ring = await rig.evaluate(`(() => { const b = document.querySelector('ecco-fold-card').shadowRoot.querySelector('.toggle'); const c = getComputedStyle(b); return { focus: b.matches(':focus-visible'), w: parseFloat(c.outlineWidth), style: c.outlineStyle }; })()`);
    assert.ok(ring.w >= 3 && ring.style !== 'none', `a visible focus ring: ${JSON.stringify(ring)}`);
  } finally { await rig.page.send('Emulation.setFocusEmulationEnabled', { enabled: false }); }
});

test('the width decides the start: closed at 390, 768 and 1280 px, open on a wall screen; a tap beats the width', async () => {
  for (const vp of ['phone390', 'tablet768', 'desktop1280']) { await load(vp, fold()); const p = await probe(); assert.equal(p.exp, 'false', vp); assert.equal(p.kids, 0, vp); }
  await load('wall1920', fold());
  await sleep(300);
  const w = await probe();
  assert.ok(w.hostW >= 1600, `a wall card is ${w.hostW} px wide`);
  assert.deepEqual([w.exp, w.bodyHidden, w.kids], ['true', false, 3], 'a wide screen starts open');
  await tap();
  assert.equal((await probe()).exp, 'false', 'the tap closes it');
  await load('phone390', fold({ default: 'open' }));
  assert.equal((await probe()).exp, 'true', 'default open');
  await load('wall1920', fold({ default: 'closed' }));
  await sleep(300);
  assert.equal((await probe()).exp, 'false', 'default closed');
});

test('a tile that carries a control is drawn open ABOVE the heading at every width, never inside the fold', async () => {
  const card = fold({ cards: [{ type: 'button', entity: 'button.example', name: 'Press me' }, note('one'), note('two')] });
  for (const vp of ['phone390', 'desktop1280']) {
    await load(vp, card);
    const p = await probe();
    assert.equal(p.exp, 'false', vp);
    assert.equal(p.keptKids, 1, `${vp}: the control is kept open`);
    assert.equal(p.kids, 0, `${vp}: the closed fold holds nothing yet`);
    assert.ok(p.keptY !== null && p.keptY < p.btnY, `${vp}: the open tile is above the heading`);
    assert.equal(p.count, '2 tiles', 'the count is the folded tiles only');
    const keptTag = await rig.evaluate(`document.querySelector('ecco-fold-card').shadowRoot.querySelector('[data-region="kept"]').firstElementChild.firstElementChild.tagName.toLowerCase()`);
    assert.equal(keptTag, 'hui-button-card');
    await tap();
    const o = await probe();
    assert.deepEqual([o.kids, o.keptKids], [2, 1], 'opening the fold does not move the control into it');
  }
});

test('a screen condition on a hosted tile is honoured: the wide variant is hidden on a phone, the narrow one on a wide screen, and the count follows', async () => {
  const wide = { ...note('wide variant'), visibility: [{ condition: 'screen', media_query: '(min-width: 700px)' }] };
  const narrow = { ...note('narrow variant'), visibility: [{ condition: 'screen', media_query: '(max-width: 699px)' }] };
  const card = fold({ default: 'open', cards: [note('always'), wide, narrow] });
  await load('phone390', card);
  let p = await probe();
  assert.deepEqual([p.kids, p.kidsVisible, p.count], [3, 2, '2 tiles']);
  const which = await rig.evaluate(`Array.from(document.querySelector('ecco-fold-card').shadowRoot.querySelector('[data-region="body"]').children).map((k) => k.hidden)`);
  assert.deepEqual(which, [false, true, false]);
  await load('tablet768', card);
  p = await probe();
  assert.deepEqual([p.kids, p.kidsVisible, p.count], [3, 2, '2 tiles']);
  assert.deepEqual(await rig.evaluate(`Array.from(document.querySelector('ecco-fold-card').shadowRoot.querySelector('[data-region="body"]').children).map((k) => k.hidden)`), [false, false, true]);
});

test('display only: no service, no websocket call, no storage, no cookie and no network request from opening and closing it', async () => {
  await load('phone390', fold());
  const before = await rig.evaluate('window.__rig.calls.length');
  await tap(); await tap(); await tap();
  const r = await rig.evaluate('({ calls: window.__rig.calls.slice(), ls: localStorage.length, ss: sessionStorage.length, cookie: document.cookie })');
  assert.equal(r.calls.length, before, 'no call of any kind was made');
  assert.deepEqual([r.ls, r.ss, r.cookie], [0, 0, '']);
  assert.equal(rig.page.blocked.length, 0, 'no network request');
});

test('a card that is not installed gives a plain sentence in its place and the other tiles still show', async () => {
  // a display tile (so it IS folded) whose card is not installed in this page: the rig loads no third-party bundle here
  await load('phone390', fold({ default: 'open', cards: [{ type: 'custom:button-card', name: 'X', tap_action: { action: 'none' } }, note('still here')] }));
  await sleep(3400);   // the rig's helper waits a moment for a lazily loaded custom card, as Home Assistant does
  const t = await rig.evaluate(`Array.from(document.querySelector('ecco-fold-card').shadowRoot.querySelector('[data-region="body"]').children).map((k) => k.innerText.replace(/\\s+/g, ' ').trim().slice(0, 90))`);
  assert.equal(t.length, 2);
  assert.match(t[0], /could not be shown/);
  const tags = await rig.evaluate(`Array.from(document.querySelector('ecco-fold-card').shadowRoot.querySelector('[data-region="body"]').children).map((k) => k.firstElementChild.tagName.toLowerCase())`);
  assert.deepEqual(tags, ['p', 'hui-markdown-card'], 'the sentence, then the other tile as built');
});

test('the rig probes pass on the heading in both themes and at three widths: overflow, text size, tap targets, contrast, console, accessibility', async () => {
  for (const theme of ['dark', 'light']) {
    for (const vp of ['phone390', 'tablet768', 'desktop1280']) {
      await load(vp, fold(), theme);
      const res = await runProbes(rig, { viewId: 'fold', theme, wall: false, allow: [] }, ['overflow', 'text-size', 'tap-targets', 'contrast', 'console', 'a11y']);
      for (const r of res) assert.notEqual(r.status, 'fail', `${theme}/${vp}: ${r.id} ${JSON.stringify(r.offenders).slice(0, 300)}`);
      const by = Object.fromEntries(res.map((r) => [r.id, r]));
      assert.equal(by['tap-targets'].status, 'pass', `${theme}/${vp}: the heading button was checked`);
      assert.equal(by['text-size'].status, 'pass'); assert.equal(by.contrast.status, 'pass'); assert.equal(by.a11y.status, 'pass');
    }
  }
});

test('the light theme follows Home Assistant: data-ecco-theme light on the host', async () => {
  await load('phone390', fold(), 'light');
  assert.equal((await probe()).theme, 'light');
  await load('phone390', fold(), 'dark');
  assert.equal((await probe()).theme, 'dark');
});
