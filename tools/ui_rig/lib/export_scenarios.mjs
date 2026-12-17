// Export the scenario table as JSON for the ecco_sim custom integration (Python, isolated Home Assistant): the states of the base scenario once, and for every other
// scenario only what differs from it (set and remove), plus the series the history seed needs and golden anchor values of the synthetic day so the Python port can be
// checked against this one. The table of states has ONE source (lib/entities.mjs and lib/scenarios.mjs); the JSON is generated and a test fails when it is stale.
import { buildWorld, SCENARIOS } from './scenarios.mjs';
import { seriesMap, energyMap, SD } from './entities.mjs';

const same = (a, b) => a.state === b.state && JSON.stringify(a.attributes || {}) === JSON.stringify(b.attributes || {}) && (a.ageS || 0) === (b.ageS || 0);

export function exportScenarios(baseId = 'idle') {
  const base = buildWorld(baseId);
  const out = { format: 'ecco-ui-rig-scenarios/1', synthetic: true, note: 'SYNTHETIC DATA, NOT A LIVE SYSTEM. Entity ids use the repository placeholder device slug only.', base: baseId, base_now_ms: base.nowMs,
    base_states: base.states, series: seriesMap(), energy: energyMap(), scenarios: {}, golden: golden() };
  for (const id of Object.keys(SCENARIOS)) {
    const w = buildWorld(id);
    const set = {}, remove = [];
    for (const [k, v] of Object.entries(w.states)) if (!(k in base.states) || !same(v, base.states[k])) set[k] = v;
    for (const k of Object.keys(base.states)) if (!(k in w.states)) remove.push(k);
    out.scenarios[id] = { label: w.label, now_ms: w.nowMs, expect: w.expect, connected: w.connected, is_admin: w.isAdmin, set, remove };
  }
  return out;
}

/** Anchor values of the synthetic day (the same numbers the earlier renders show), for the Python port to match. */
export function golden() {
  const at = (day, ms) => { const r = SD.rowAt(SD.simDay(day), ms); return { t: r.t, pv: Math.round(r.pv), house: Math.round(r.house), bat: Math.round(r.bat), grid: Math.round(r.grid), soc: Math.round(r.soc * 10) / 10 }; };
  const rows = SD.simDay(SD.D13), now = SD.D13 + (2 * 60 + 10) * 60000;
  return {
    night_0210: at(SD.D13, now), noon_1200: at(SD.D12, SD.D12 + 12 * 3600000), evening_2140: at(SD.D12, SD.D12 + 21 * 3600000 + 40 * 60000),
    kwh_0210: Object.fromEntries(['solar', 'house', 'import', 'export', 'charge', 'discharge'].map((k) => [k, Math.round(SD.kwhOf(rows, k, now) * 100) / 100])),
    day_minus_3_pv_sum_w: Math.round(SD.simDay(SD.D12 - 3 * SD.DAY).reduce((a, r) => a + r.pv, 0)),
  };
}

/** The committed file's exact text: indented JSON, every non-ASCII character escaped, one final newline. */
export function serialise(obj) {
  return JSON.stringify(obj, null, 1).replace(/[\u0080-\uffff]/g, (c) => '\\u' + c.charCodeAt(0).toString(16).padStart(4, '0')) + '\n';
}
