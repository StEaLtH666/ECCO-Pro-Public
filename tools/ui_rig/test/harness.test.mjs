// The harness itself in headless Chrome: the clock, the hass stand-in (services recorded not executed, history and statistics from the synthetic day, the blocked
// network), the sections layout stand-in, the real strip card in every scenario at the three owner sizes, and the real third-party bundles when they are on this PC.
import test, { before, after } from 'node:test';
import assert from 'node:assert/strict';
import { startRig, STRIP_FILE, REPO } from './helpers.mjs';
import { findBundles } from '../lib/harness.mjs';
import { buildWorld, SCENARIOS, OWNER_SIZES, VIEWPORTS } from '../lib/scenarios.mjs';
import { stripView, STRIP_ENTITIES } from '../lib/views.mjs';
import { loadList, exercise, available } from '../lib/thirdparty.mjs';
import { SD } from '../lib/entities.mjs';

let rig;
before(async () => { rig = await startRig(); });
after(async () => { if (rig) await rig.stop(); });
const bundles = () => { const b = findBundles([REPO]); return { 'ecco-status-strip-card': b['ecco-status-strip-card'] }; };
const stripLoad = (scenario, viewport = 'phone390', theme = 'dark') => rig.load({ viewport, theme, world: buildWorld(scenario), bundles: bundles(), view: stripView() });

test('the bundles of the named worktree are found by folder name, plain-JS and built, and a private build is never read', () => {
  const b = findBundles([REPO]);
  for (const t of ['ecco-status-strip-card', 'ecco-energy-actions-card', 'ecco-power-flow-chart-card', 'ecco-weather-solar-card', 'ecco-recovery-panel-card']) assert.ok(b[t], t);
  for (const v of Object.values(b)) assert.ok(!/dist-private/.test(v.file));
});

test('the clock is frozen at the world moment and the stand-in answers history and statistics from the synthetic day', async () => {
  const rep = await stripLoad('gentle_running');
  assert.ok(rep.bundles.every((b) => b.ok), JSON.stringify(rep.bundles));
  const r = await rig.evaluate(`(async () => {
    const t0 = Date.now(); await new Promise((r) => setTimeout(r, 60)); const t1 = Date.now();
    const day0 = Math.floor(Date.now() / 86400000) * 86400000;
    const h = await window.__rig.hass.callWS({ type: 'history/history_during_period', start_time: new Date(day0).toISOString(), end_time: new Date(day0 + 86400000).toISOString(), entity_ids: ['sensor.ecco_battery_power', 'sensor.ecco_battery_soc', 'sensor.not_a_series'], minimal_response: true });
    const s = await window.__rig.hass.callWS({ type: 'recorder/statistics_during_period', start_time: new Date(day0 - 7 * 86400000).toISOString(), end_time: new Date(day0 + 86400000).toISOString(), statistic_ids: ['sensor.ecco_energy_pv_total'], period: 'day', types: ['change'] });
    const m = await window.__rig.hass.callWS({ type: 'recorder/statistics_during_period', start_time: new Date(day0 - 40 * 86400000).toISOString(), end_time: new Date(day0 + 86400000).toISOString(), statistic_ids: ['sensor.ecco_energy_pv_total'], period: 'month', types: ['change'] });
    return { frozen: t1 === t0, now: t0, bat: h['sensor.ecco_battery_power'], soc: h['sensor.ecco_battery_soc'], other: Object.keys(h), days: s['sensor.ecco_energy_pv_total'], months: m['sensor.ecco_energy_pv_total'] };
  })()`);
  assert.equal(r.frozen, true); assert.equal(r.now, SD.D13 + (2 * 60 + 10) * 60000);
  assert.deepEqual(r.other.sort(), ['sensor.ecco_battery_power', 'sensor.ecco_battery_soc']);
  assert.equal(r.bat.length, 27, 'history stops at the frozen now (00:00 to 02:10 is 27 five-minute rows)');
  assert.equal(r.bat[r.bat.length - 1].s, '-3000', 'the battery sensor is positive while DISCHARGING: charging 3 kW reads -3000');
  assert.equal(r.soc[r.soc.length - 1].s, '57');
  assert.equal(r.days.length, 8); assert.ok(r.days.every((x) => x.change >= 0 && x.end - x.start === 86400000));
  assert.ok(r.months.length >= 2);
});

test('services are recorded, never executed: a TRUSTED click on STOP GRID CHARGING reaches hass.callService once and no state changes', async () => {
  await stripLoad('gentle_running');
  const before = await rig.evaluate('JSON.stringify(Object.keys(window.__rig.states).length + ":" + window.__rig.states["sensor.ecco_clock_dongle_ecco_f4_state"].state)');
  const pos = await rig.evaluate(`(() => { const host = document.querySelector('ecco-status-strip-card'); const b = host.shadowRoot.querySelector('button[data-act="f4"]'); const r = b.getBoundingClientRect();   /* UI3: the restyled strip's emergency button (was button.f4btn) */ return { x: r.left + r.width / 2, y: r.top + r.height / 2, disabled: b.disabled }; })()`);
  assert.equal(pos.disabled, false);
  for (const type of ['mousePressed', 'mouseReleased']) await rig.page.send('Input.dispatchMouseEvent', { type, x: pos.x, y: pos.y, button: 'left', clickCount: 1 });
  await new Promise((r) => setTimeout(r, 200));
  const calls = await rig.evaluate('window.__rig.calls.filter((c) => c.kind === "service")');
  assert.equal(calls.length, 1);
  assert.deepEqual([calls[0].domain, calls[0].service, calls[0].data.entity_id], ['button', 'press', STRIP_ENTITIES.f4_button]);
  assert.equal(await rig.evaluate('JSON.stringify(Object.keys(window.__rig.states).length + ":" + window.__rig.states["sensor.ecco_clock_dongle_ecco_f4_state"].state)'), before);
});

test('the network is blocked and recorded: a card that tried to leave the machine is visible', async () => {
  await stripLoad('idle');
  await rig.evaluate("fetch('https://example.invalid/x').catch(() => {}); 1");
  await new Promise((r) => setTimeout(r, 200));
  assert.equal(rig.page.blocked.length, 1);
  assert.match(rig.page.blocked[0].url, /example\.invalid/);
});

test('the sections layout stand-in picks the columns of LAYOUT_BRIEF 5.1 (INFERRED, to be measured in the real frontend)', async () => {
  for (const [vp, cols, docked] of [['phone390', 1, false], ['tablet820', 2, false], ['docked900', 1, true], ['tablet1180', 2, true], ['desktop1440', 3, true], ['large1696', 4, true], ['wall1920', 4, false]]) {
    const rep = await rig.load({ viewport: vp, world: buildWorld('idle'), bundles: bundles(), view: stripView() });
    assert.equal(rep.mount.cols, cols, `${vp} columns`); assert.equal(rep.mount.docked, docked, `${vp} docked`);
  }
});

test('the strip renders in every scenario at the three owner sizes, with the level of the scenario and F4 exactly when expected (real DOM, real card)', async () => {
  const levels = [];
  for (const id of Object.keys(SCENARIOS)) {
    for (const vp of OWNER_SIZES) {
      const rep = await stripLoad(id, vp);
      assert.equal(rep.mount.cards.length, 1); assert.ok(rep.mount.cards[0].ok, `${id}/${vp}: ${rep.mount.cards[0].error}`);
      const dom = await rig.evaluate(`(() => { const h = document.querySelector('ecco-status-strip-card'); const c = h.shadowRoot.querySelector('[data-region="frame"]'); const reg = h.shadowRoot.querySelector('[data-region="f4"]'); return { level: c.dataset.level, f4: !!h.shadowRoot.querySelector('button[data-act="f4"]') && !reg.hidden, text: h.shadowRoot.querySelector('[data-part="headline"]').textContent }; })()`);   // UI3: the restyled strip's markup (frame, headline part, the emergency region that is hidden unless F4 is shown)
      const exp = SCENARIOS[id].expect;
      assert.equal(dom.level, exp.level, `${id}/${vp} level`); assert.equal(dom.f4, exp.f4Visible, `${id}/${vp} f4`);
      if (vp === OWNER_SIZES[0]) levels.push(`${id}:${dom.level}`);
      assert.equal(rig.page.exceptions.length, 0, `${id}/${vp}: ${JSON.stringify(rig.page.exceptions[0])}`);
    }
  }
  assert.ok(levels.length >= 17);
});

test('light and dark: the harness sets the Home Assistant theme variables and hass.themes.darkMode', async () => {
  await stripLoad('idle', 'phone390', 'light');
  const r = await rig.evaluate('({ dark: window.__rig.hass.themes.darkMode, text: getComputedStyle(document.documentElement).getPropertyValue("--primary-text-color").trim(), scheme: matchMedia("(prefers-color-scheme: light)").matches })');
  assert.deepEqual(r, { dark: false, text: '#212121', scheme: true });
});

const TP = process.env.ECCO_RIG_THIRDPARTY;
test('the real third-party bundles run against the stand-in (card-mod, button-card, mushroom, apexcharts, mini-graph, power-flow-card-plus, sunsynk, stack-in, layout-card)', { skip: !TP || available(TP).length === 0 }, async () => {
  const rep = await rig.load({ viewport: 'desktop1440', world: buildWorld('gentle_running'), thirdparty: loadList(TP), view: { sections: [] } });
  const rows = await exercise(rig.page, rep.thirdparty);
  for (const r of rows) console.log(`  ${r.status.padEnd(13)} ${r.name}${r.sample !== undefined ? '#' + r.sample : ''}: ${r.detail}`);
  assert.ok(rows.length >= 9);
  assert.ok(rep.thirdparty.every((t) => t.ok), JSON.stringify(rep.thirdparty.filter((t) => !t.ok)));
  assert.ok(rows.some((r) => r.name === 'button-card' && r.status === 'RENDERED'), 'the real button-card draws');
  assert.equal(rig.page.blocked.length, 0, 'no third-party card tried the network');
});
