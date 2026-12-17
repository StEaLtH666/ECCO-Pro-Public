// Shared helpers for the node tests (not a test file: the test glob is test/*.test.mjs).
import { fileURLToPath } from 'node:url';
import path from 'node:path';

export const here = path.dirname(fileURLToPath(import.meta.url));
export const cardDir = path.resolve(here, '..');
export const card = await import('../ecco-power-flow-chart-card.js');

/** Placeholder ids only: the real ids live in the dashboard YAML. */
export const IDS = Object.freeze({ solar: 'sensor.example_pv_power', house: 'sensor.example_house_power', battery: 'sensor.example_battery_power', grid: 'sensor.example_grid_power', soc: 'sensor.example_battery_soc' });
export const ENERGY = Object.freeze({ solar: 'sensor.example_energy_pv_total', house: 'sensor.example_energy_load_total', import: 'sensor.example_energy_import_total', export: 'sensor.example_energy_export_total', charge: 'sensor.example_energy_charge_total', discharge: 'sensor.example_energy_discharge_total' });
export const TODAY = Object.freeze({ solar: 'sensor.example_energy_pv_today', house: 'sensor.example_energy_load_today', import: 'sensor.example_energy_import_today', export: 'sensor.example_energy_export_today', charge: 'sensor.example_energy_charge_today', discharge: 'sensor.example_energy_discharge_today' });
export const CFG = Object.freeze({ entities: IDS, energy: ENERGY, today: TODAY });

/** Saturday 12 Dec 2026 15:00 UTC (London = UTC in winter). */
export const NOW = Date.UTC(2026, 11, 12, 15, 0, 0);
export const TZ = 'Europe/London';
export const day = (kind, offset, now = NOW, tz = TZ) => card.periodBounds(kind, offset, now, tz);

/** Compressed history rows {s, lu} every `stepMin` minutes from t0 to t1 with value f(i). */
export function hist(t0, t1, stepMin, f) {
  const rows = [];
  let i = 0;
  for (let t = t0; t <= t1; t += stepMin * 60000) { rows.push({ s: String(f(i, t)), lu: t / 1000 }); i += 1; }
  return rows;
}
export function stats(starts, endOf, field, f) {
  return starts.map((t, i) => ({ start: t, end: endOf(t), [field]: f(i, t) }));
}
