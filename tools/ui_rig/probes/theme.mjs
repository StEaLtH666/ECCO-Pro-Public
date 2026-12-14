// 6.3 Light and dark: with the Home Assistant theme dark and light, scene views (the shell, docks) stay Night and flat surfaces follow the theme.
// Run once per theme; the matrix runner runs the whole probe set in both. A page with no ECCO surface (no data-ecco-theme anywhere) is n/a.
import { verdict } from './common.mjs';
export const id = 'theme';
export const title = 'Light and dark';

export function judge(data, ctx = {}) {
  const ha = ctx.theme || (data.haDark ? 'dark' : 'light');
  const off = [];
  for (const r of data.rows) {
    const want = r.surface === 'scene' || r.surface === 'dock' ? 'dark' : (ctx.cardTheme && ctx.cardTheme !== 'auto' ? ctx.cardTheme : ha);
    if (r.theme !== want) off.push({ path: r.path, kinds: ['theme'], surface: r.surface, found: r.theme, expected: want, haTheme: ha });
  }
  return verdict({ id, title, checked: data.rows.length, offenders: off, naReason: 'no element carries data-ecco-theme (no ECCO design surface on this page)' });
}
export async function run(rig, ctx = {}) { return judge(await rig.page.call('surfaces'), { theme: rig.theme, ...ctx }); }
