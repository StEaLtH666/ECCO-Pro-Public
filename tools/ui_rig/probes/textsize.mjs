// 6.3 Text size: every text node's computed font size is at least 12 px; 11 px only where the text is upper case with tracking of at least 0.06em;
// on a wall density page the labels are at least 14 px and the figures at least 28 px.
import { verdict } from './common.mjs';
export const id = 'text-size';
export const title = 'Text size';

export function judge(data, ctx = {}) {
  const off = [];
  for (const r of data.rows) {
    let min = r.upper && r.trackEm >= 0.06 ? 11 : 12;
    if (r.wall || ctx.wall) { if (r.kind === 'label') min = Math.max(min, 14); if (r.kind === 'figure') min = Math.max(min, 28); }
    if (r.size + 0.01 < min) off.push({ path: r.path, kinds: ['text-size'], text: r.text, size: r.size, min, kind: r.kind, upper: r.upper, trackEm: r.trackEm });
  }
  return verdict({ id, title, checked: data.rows.length, offenders: off, measured: { smallest: data.rows.length ? Math.min(...data.rows.map((r) => r.size)) : null } });
}
export async function run(rig, ctx = {}) { return judge(await rig.page.call('textSize'), ctx); }
