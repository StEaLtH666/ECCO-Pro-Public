// Prints the exact websocket queries the ECCO Power Flow chart card sends for each period at a given "now" and time zone.
// READ-ONLY use of the card's pure core (queryPlan, periodBounds): it renders nothing and calls nothing.
//   node chart_queries.mjs <time zone> <ISO now> [path to ecco-power-flow-chart-card.js]
// Output: JSON {period id: {label, start, end, mode, messages: [{name, type, period, types, start_time, end_time}]}}; the ids are placeholders.
// UI5 lane D (L4-C2): the day views now read the HOURLY change ('dayChange', period hour) and a year reads one more message ('splitDay', the daily change of
// the four counters of the Self-powered split). Both shapes are new and must be replayed in the isolated Home Assistant before they go live.
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

const tz = process.argv[2] || 'Europe/London';
const nowMs = Date.parse(process.argv[3] || '2026-12-14T11:30:00Z');
const cardPath = resolve(process.argv[4] || new URL('../../../frontend/ecco-power-flow-chart-card/ecco-power-flow-chart-card.js', import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1'));
const { queryPlan, periodBounds, PRESETS } = await import(pathToFileURL(cardPath).href);
const cfg = {
  entities: { solar: 'sensor.p_solar', house: 'sensor.p_house', battery: 'sensor.p_batt', grid: 'sensor.p_grid', soc: 'sensor.p_soc' },
  energy: { solar: 'sensor.e_solar', house: 'sensor.e_house', import: 'sensor.e_imp', export: 'sensor.e_exp', charge: 'sensor.e_chg', discharge: 'sensor.e_dis' },
  today: {},
};
const out = {};
const extra = [{ id: 'prev_week', kind: 'week', offset: -1 }, { id: 'prev_month', kind: 'month', offset: -1 }];
for (const p of [...PRESETS, ...extra]) {
  const b = periodBounds(p.kind, p.offset, nowMs, tz);
  const q = queryPlan(cfg, { kind: p.kind, offset: p.offset, startMs: b.startMs, endMs: b.endMs, edges: b.edges, label: b.label });
  out[p.id] = {
    label: b.label, start: new Date(b.startMs).toISOString(), end: new Date(b.endMs).toISOString(), mode: q.mode,
    messages: q.messages.map((m) => ({ name: m.name, type: m.msg.type, period: m.msg.period, types: m.msg.types, start_time: m.msg.start_time, end_time: m.msg.end_time, statistic_ids: m.msg.statistic_ids })),
  };
}
console.log(JSON.stringify(out, null, 1));
