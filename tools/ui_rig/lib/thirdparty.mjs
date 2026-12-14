// The real third-party card bundles (UI_SPEC 7.1 item 3), loaded into the rig page instead of placeholders wherever they can run against the stand-in.
// The bundles are NEVER part of the repository: the folder that holds them is named on the command line (--thirdparty <dir>) or by the environment variable
// ECCO_RIG_THIRDPARTY. Each card gets a sample configuration drawn from the synthetic world; the report says, per card, what really happened:
//   RENDERED     the real element was defined, took its configuration and the hass stand-in, and drew content in its shadow root;
//   DEFINED_ONLY the real element was defined but did not draw (it needs a part of Home Assistant the rig does not have: the reason is recorded);
//   FAILED       the bundle did not load or the element was never defined.
// Native Home Assistant cards cannot run without Home Assistant: they are drawn by ONE labelled stand-in (bootstrap.js) and never counted as proof.
import { createHash } from 'node:crypto';
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

const ent = {
  soc: 'sensor.ecco_battery_soc', bat: 'sensor.ecco_battery_power', grid: 'sensor.ecco_grid_power', house: 'sensor.ecco_house_power', pv: 'sensor.ecco_pv_power',
};

/** name, file (relative to the folder), the element the bundle should define, and the sample card configurations that exercise it. */
export const THIRD_PARTY = Object.freeze([
  { name: 'card-mod', file: 'lovelace-card-mod/card-mod.js', tags: [], modifiesOthers: true, order: 0, samples: [] },
  { name: 'button-card', file: 'button-card/button-card.js', tags: ['button-card'], order: 1, samples: [{ type: 'custom:button-card', entity: ent.soc, name: 'Battery', show_state: true, card_mod: { style: ':host { outline: 2px solid rgb(1, 2, 3); }' } }] },
  { name: 'mushroom', file: 'lovelace-mushroom/mushroom.js', tags: ['mushroom-entity-card'], order: 2, samples: [{ type: 'custom:mushroom-entity-card', entity: ent.soc, name: 'Battery' }, { type: 'custom:mushroom-template-card', primary: 'Rig', secondary: 'template card', icon: 'mdi:flash' }] },
  { name: 'apexcharts-card', file: 'apexcharts-card/apexcharts-card.js', tags: ['apexcharts-card'], order: 3, samples: [{ type: 'custom:apexcharts-card', graph_span: '24h', header: { show: true, title: 'House power' }, series: [{ entity: ent.house }] }] },
  { name: 'mini-graph-card', file: 'mini-graph-card/mini-graph-card-bundle.js', tags: ['mini-graph-card'], order: 4, samples: [{ type: 'custom:mini-graph-card', entities: [ent.house], hours_to_show: 24, name: 'House' }] },
  { name: 'power-flow-card-plus', file: 'power-flow-card-plus/power-flow-card-plus.js', tags: ['power-flow-card-plus'], order: 5,
    samples: [{ type: 'custom:power-flow-card-plus', entities: { battery: { entity: ent.bat, state_of_charge: ent.soc }, grid: { entity: ent.grid }, solar: { entity: ent.pv }, home: { entity: ent.house } } }] },
  { name: 'sunsynk-power-flow-card', file: 'sunsynk-power-flow-card/sunsynk-power-flow-card.js', tags: ['sunsynk-power-flow-card'], order: 6,
    samples: [{ type: 'custom:sunsynk-power-flow-card', cardstyle: 'lite', show_solar: true, battery: { energy: 15000, shutdown_soc: 5 }, solar: { mppts: 2, show_daily: false }, load: { show_daily: false }, grid: { show_nonessential: false } }] },
  { name: 'stack-in-card', file: 'stack-in-card/stack-in-card.js', tags: ['stack-in-card'], order: 7,
    samples: [{ type: 'custom:stack-in-card', cards: [{ type: 'custom:button-card', entity: ent.soc }, { type: 'custom:button-card', entity: ent.grid }] }] },
  { name: 'layout-card', file: 'lovelace-layout-card/layout-card.js', tags: [], viewOnly: true, order: 8, samples: [] },
]);

export const dirOf = (opt) => opt || process.env.ECCO_RIG_THIRDPARTY || null;

/** Which of the bundles exist in the folder (never throws on a missing folder: an empty list). */
export function available(dir) {
  const d = dirOf(dir);
  if (!d) return [];
  return THIRD_PARTY.filter((t) => existsSync(join(d, t.file))).map((t) => ({ ...t, path: join(d, t.file), bytes: readFileSync(join(d, t.file)).length, sha256: createHash('sha256').update(readFileSync(join(d, t.file))).digest('hex').slice(0, 12) }));
}

/** Load order matters as in Home Assistant: card-mod first (it patches elements as they appear). */
export function loadList(dir, only = null) {
  return available(dir).filter((t) => !only || only.includes(t.name)).sort((a, b) => a.order - b.order).map((t) => ({ name: t.name, file: t.path, mode: 'module' }));
}

/** Mount the samples of every loaded card into the page and say what each did. `page` is the rig's Page; the cards are loaded already (rig.load with thirdparty). */
export async function exercise(page, loaded, { samples = {} } = {}) {
  const rows = [];
  for (const t of THIRD_PARTY) {
    const l = loaded.find((x) => x.name === t.name);
    if (!l) { rows.push({ name: t.name, status: 'NOT_PRESENT', detail: 'the bundle is not in the folder' }); continue; }
    if (!l.ok) { rows.push({ name: t.name, status: 'FAILED', loadMode: l.mode, detail: `the bundle did not run: ${l.error}` }); continue; }
    const defined = l.defined || [];
    if (!t.samples.length) { rows.push({ name: t.name, status: t.viewOnly || t.modifiesOthers ? 'DEFINED_ONLY' : 'DEFINED_ONLY', loadMode: l.mode, defined, detail: t.viewOnly ? 'layout-card is a VIEW layout: it patches the Home Assistant sections and masonry views, which do not exist here' : 'card-mod patches elements as they appear; its effect is checked on the button-card sample' }); continue; }
    for (const [i, cfg] of (samples[t.name] ? [samples[t.name]] : t.samples).entries()) {
      const r = await page.evaluate(`(async function(){
        var rig = window.__rig, cfg = ${JSON.stringify(cfg)};
        var el = await (await window.loadCardHelpers()).createCardElement(cfg);
        var err = el.hasAttribute('data-rig-error') ? (el._cfg && el._cfg.error) : null;
        var slot = document.createElement('div'); slot.className = 'rig-slot'; slot.style.cssText = 'width:420px;min-height:60px';
        document.getElementById('rig-root').appendChild(slot); slot.appendChild(el);
        if (rig.hass) el.hass = rig.hass;
        await rig.settle(500);
        var root = el.shadowRoot, n = root ? root.querySelectorAll('*').length : 0;
        var text = root ? (root.textContent || '').replace(/\\s+/g, ' ').trim().slice(0, 80) : (el.textContent || '').trim().slice(0, 80);
        var h = el.getBoundingClientRect().height;
        var outline = getComputedStyle(el).outlineColor;
        return { tag: el.tagName.toLowerCase(), error: err, shadowNodes: n, text: text, height: Math.round(h), outline: outline };
      })()`, { timeoutMs: 30000 });
      const modOk = cfg.card_mod ? /rgb\(1, 2, 3\)/.test(r.outline) : null;
      let status = 'RENDERED', detail = `${r.shadowNodes} shadow nodes, height ${r.height} px, text "${r.text}"`;
      if (r.error) { status = 'DEFINED_ONLY'; detail = `the card refused its sample configuration: ${r.error}`; }
      else if ((r.shadowNodes < 2 && !r.text) || (r.height < 10 && !r.text)) { status = 'DEFINED_ONLY'; detail = `defined but drew nothing visible (${r.shadowNodes} shadow nodes, height ${r.height} px)`; if (t.name === 'stack-in-card') detail += ': it reaches into the internals of the real hui-stack-card, which is a stand-in here'; }
      rows.push({ name: t.name, sample: i, status, loadMode: l.mode, defined, tag: r.tag, detail, cardMod: modOk });
    }
  }
  // card-mod hooks the hui-card wrapper Home Assistant puts around every card; the rig has no such wrapper, so say plainly whether its style reached the sample
  const mod = rows.find((r) => r.cardMod !== null && r.cardMod !== undefined);
  const cm = rows.find((r) => r.name === 'card-mod');
  if (mod && cm) {
    cm.detail = mod.cardMod ? 'its style reached the button-card sample' : 'defined, but its style did NOT reach the button-card sample: card-mod hooks the hui-card wrapper of the real frontend, which the rig does not have';
    cm.cardModApplied = !!mod.cardMod;
  }
  return rows;
}
