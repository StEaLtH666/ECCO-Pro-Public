// 6.3 Scroll budget (UI_SPEC 4.2): the height of the view against the budget of its view and size class. A view without a budget for that size is n/a.
import { verdict, sizeClass } from './common.mjs';
export const id = 'scroll-budget';
export const title = 'Scroll budget';

// css px of scroll per view and size class (UI_SPEC 4.2). null: the specification gives no budget for that size.
export const BUDGETS = Object.freeze({
  overview: { phone: 2800, tablet: 2300, desktop: 1500, wall: 1050 },
  gentle: { phone: 1900, tablet: 1500, desktop: 1100, wall: null },
  'charge-export': { phone: 1300, tablet: null, desktop: null, wall: null },          // collapsed; 2700 with any open state
  'charge-export-open': { phone: 2700, tablet: null, desktop: null, wall: null },
  intelligence: { phone: 3300, tablet: 2600, desktop: 2200, wall: null },
  'power-flow': { phone: 1500, tablet: 1300, desktop: 1300, wall: null },
  settings: { phone: 3000, tablet: 1800, desktop: 1500, wall: null },
  'system-health': { phone: 1100, tablet: null, desktop: null, wall: null },
});
/** The view ids of the dashboards at the release candidate onto the budget names. */
export const VIEW_ALIASES = Object.freeze({ 'ecco-overview': 'overview', overview: 'overview', 'ecco-gentle': 'gentle', 'ecco-charge-export': 'charge-export', 'ecco-intelligence': 'intelligence', intelligence: 'intelligence',
  'ecco-power-flow': 'power-flow', 'ecco-settings': 'settings', 'ecco-system-health': 'system-health' });

export function judge(data, ctx = {}) {
  const key = VIEW_ALIASES[ctx.viewId] || ctx.viewId;
  const cls = sizeClass(ctx.width || data.innerWidth);
  const budget = BUDGETS[key] ? BUDGETS[key][cls] : null;
  const h = data.viewHeight || data.scrollHeight;
  if (!budget) return verdict({ id, title, checked: 0, offenders: [], naReason: `no budget for view ${key || '(unnamed)'} at size class ${cls}`, measured: { height: h, class: cls } });
  const off = h > budget ? [{ path: 'view', kinds: ['over-budget'], height: h, budget, over: h - budget, view: key, sizeClass: cls }] : [];
  return verdict({ id, title, checked: 1, offenders: off, measured: { height: h, budget, class: cls, view: key } });
}
export async function run(rig, ctx = {}) { return judge(await rig.page.call('scroll'), { width: rig.viewport && rig.viewport.w, ...ctx }); }
