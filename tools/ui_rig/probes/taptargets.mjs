// 6.3 Tap targets: every control is at least 44 x 44 CSS px; the STOP GRID CHARGING button is at least 56 px high. An inline link inside running text is
// exempt (listed, not judged).
import { verdict } from './common.mjs';
export const id = 'tap-targets';
export const title = 'Tap targets';
const TOL = 0.5;

export function judge(data) {
  const off = [];
  let checked = 0;
  const exempt = [];
  for (const r of data.rows) {
    if (r.inline) { exempt.push(r.path); continue; }
    checked++;
    const minH = r.f4 ? 56 : 44;
    if (r.w + TOL < 44 || r.h + TOL < minH) off.push({ path: r.path, kinds: ['tap-target'], name: r.name, w: r.w, h: r.h, min: [44, minH], f4: r.f4, disabled: r.disabled });
  }
  return verdict({ id, title, checked, offenders: off, notes: exempt.length ? [`${exempt.length} inline link(s) exempt`] : [] });
}
export async function run(rig) { return judge(await rig.page.call('tapTargets')); }
