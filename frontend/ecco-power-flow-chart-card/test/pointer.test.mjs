// UI5 lane D (L4-C3, L4-C5): the element measures the inner width of the chart box, and the tooltip and the crosshair appear only over the plot.
import test from 'node:test';
import assert from 'node:assert/strict';
import { installFakeDom } from './fakedom.mjs';
import { CFG, NOW, hist } from './helpers.mjs';

installFakeDom();
const mod = await import('../ecco-power-flow-chart-card.js?pointer');
const tick = () => new Promise((r) => setImmediate(r));

/** A shadow root with just enough querySelector for the chart box, the drawing, the tip and the crosshair. */
function parts(boxWidth) {
  const rect = (w, h) => ({ left: 0, top: 0, width: w, height: h });
  const tip = { style: { display: 'none' }, innerHTML: '', offsetWidth: 150, offsetHeight: 90, left: '', top: '' };
  const cross = { style: { display: 'none' }, setAttribute() {} };
  const svg = { getBoundingClientRect: () => rect(boxWidth, 400) };
  const wrap = { getBoundingClientRect: () => rect(boxWidth, 400) };
  const map = { '[data-part="svg"]': svg, '[data-part="tip"]': tip, '[data-part="cross"]': cross, '[data-part="chartwrap"]': wrap };
  return { tip, cross, query: (sel) => map[sel] || null };
}

async function make(boxWidth) {
  const el = new mod.EccoPowerFlowChartCard();
  el.connectedCallback();
  const pt = parts(boxWidth);
  el.shadowRoot.querySelector = pt.query;
  el._now = () => NOW;
  el.setConfig(CFG);
  el.hass = { states: {}, config: { time_zone: 'Europe/London' }, callWS: async (m) => (m.type === 'history/history_during_period' ? Object.fromEntries(m.entity_ids.map((id) => [id, hist(Date.parse(m.start_time), NOW, 15, () => 300)])) : {}) };
  await tick(); await tick();
  return { el, pt, root: el.shadowRoot };
}
const fire = (root, type, ev) => { for (const fn of root.listeners[type] || []) fn(ev); };
const inChart = { closest: (sel) => (sel === '[data-part="chartwrap"]' ? {} : null) };
const outside = { closest: () => null };

test('the width the chart is drawn at is the inner width of the chart box, not the host', async () => {
  const { el, root } = await make(600);
  assert.equal(el._width, 600);
  assert.match(root.innerHTML, /viewBox="0 0 600 372"/, 'drawn at 600 px: 0.62 of the width');
  el.disconnectedCallback();
});

test('over the plot the tip and the crosshair show; over the buttons, the legend or the margins they do not', async () => {
  const { el, pt, root } = await make(640);
  const midX = 330; const midY = 190;
  fire(root, 'pointermove', { target: inChart, clientX: midX, clientY: midY, pointerType: 'mouse' });
  assert.equal(pt.tip.style.display, 'block');
  assert.equal(pt.cross.style.display, '');
  fire(root, 'pointermove', { target: outside, clientX: midX, clientY: midY, pointerType: 'mouse' });
  assert.equal(pt.tip.style.display, 'none', 'the target is not in the chart box (a button)');
  assert.equal(pt.cross.style.display, 'none');
  fire(root, 'pointermove', { target: inChart, clientX: midX, clientY: midY, pointerType: 'mouse' });
  fire(root, 'pointermove', { target: inChart, clientX: midX, clientY: 5, pointerType: 'mouse' });
  assert.equal(pt.tip.style.display, 'none', 'above the plot');
  fire(root, 'pointermove', { target: inChart, clientX: midX, clientY: midY, pointerType: 'mouse' });
  fire(root, 'pointermove', { target: inChart, clientX: midX, clientY: 380, pointerType: 'mouse' });
  assert.equal(pt.tip.style.display, 'none', 'on the axis labels, below the plot');
  fire(root, 'pointermove', { target: inChart, clientX: 636, clientY: midY, pointerType: 'mouse' });
  assert.equal(pt.tip.style.display, 'none', 'in the right margin');
  el.disconnectedCallback();
});

test('a mouse that leaves hides the tip; a finger that is lifted leaves it until the next tap outside the plot', async () => {
  const { el, pt, root } = await make(640);
  fire(root, 'pointerdown', { target: inChart, clientX: 330, clientY: 190, pointerType: 'touch' });
  assert.equal(pt.tip.style.display, 'block');
  fire(root, 'pointerleave', { pointerType: 'touch' });
  assert.equal(pt.tip.style.display, 'block', 'a lifted finger does not hide the tip');
  assert.ok(Number.parseFloat(pt.tip.style.top) < 190, 'on touch the tip is above the finger');
  fire(root, 'pointerdown', { target: outside, clientX: 330, clientY: 10, pointerType: 'touch' });
  assert.equal(pt.tip.style.display, 'none', 'a tap elsewhere closes it');
  fire(root, 'pointermove', { target: inChart, clientX: 330, clientY: 190, pointerType: 'mouse' });
  fire(root, 'pointerleave', { pointerType: 'mouse' });
  assert.equal(pt.tip.style.display, 'none');
  el.disconnectedCallback();
});

test('the pointer reads the same height as the drawing (chart_height included)', async () => {
  const el = new mod.EccoPowerFlowChartCard();
  el.connectedCallback();
  el.setConfig({ ...CFG, chart_height: 500 });
  el._width = 700;
  assert.equal(el._height(), 500);
  el.setConfig(CFG);
  assert.equal(el._height(), 380);
  el.disconnectedCallback();
});
