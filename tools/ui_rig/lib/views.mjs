// Views for the rig: a view is {sections: [{column_span, cards: [...]}]}, the shape of a Home Assistant sections view (the generated dashboards, turned into JSON by
// views/extract_views.py, give the real ones). The strip-only view is built here from the entity map of the production strip, so tests need no file.
import { readFileSync } from 'node:fs';
import { d } from './entities.mjs';

/** The 23 keys of the status strip and the entities they read (the production dashboard's own mapping, placeholder slug). */
export const STRIP_ENTITIES = Object.freeze({
  recovery_latch: 'binary_sensor.ecco_recovery_latch', recovery_banner: 'sensor.ecco_recovery_banner', recovery_status: d('sensor', 'ecco_recovery_status'),
  f4_state: d('sensor', 'ecco_f4_state'), f4_button: d('button', 'stop_grid_charging'), deadman_armed: d('binary_sensor', 'ecco_deadman_armed'),
  gentle_active: d('binary_sensor', 'gentle_charge_active'), free_power_active: d('binary_sensor', 'free_power_active'), dump_active: d('binary_sensor', 'dump_to_grid_active'),
  readiness: 'sensor.ecco_readiness_gentle', readiness_blockers: 'sensor.ecco_readiness_gentle_blockers', target_soc: 'sensor.ecco_gentle_effective_target_soc',
  target_basis: 'sensor.ecco_gentle_target_basis', window_start: 'sensor.ecco_gentle_window_start', window_end: 'sensor.ecco_gentle_window_end', auto_status: 'sensor.ecco_gentle_auto_status',
  start_inhibit: d('sensor', 'ecco_start_inhibit'), alert_active: 'binary_sensor.ecco_alert_active', plan_export_hold: 'sensor.ecco_plan_export_hold',
  intent_status: 'sensor.ecco_intent_tonight_status', intent_target: 'sensor.ecco_intent_tonight_target_soc', planned_stop_owed: d('binary_sensor', 'ecco_planned_stop_owed'),
  baseline_tick_overdue: d('binary_sensor', 'ecco_baseline_tick_overdue'),
});

export function stripView(extra = {}) {
  return { sections: [{ column_span: 4, cards: [{ type: 'custom:ecco-status-strip-card', grid_options: { columns: 'full', rows: 'auto' }, entities: { ...STRIP_ENTITIES }, ...extra }] }], max_columns: 4 };
}

export function loadViewsFile(file) { return JSON.parse(readFileSync(file, 'utf8')); }
/** Pick a view of a dashboard JSON by its path ("ecco-overview") or index. */
export function pickView(doc, which) {
  const v = typeof which === 'number' ? doc.views[which] : doc.views.find((x) => x.path === which || x.title === which);
  if (!v) throw new Error(`no view ${which} in ${doc.dashboard}; have: ${doc.views.map((x) => x.path).join(', ')}`);
  return v;
}
export const cardsOf = (view) => view.sections.flatMap((s) => s.cards);
