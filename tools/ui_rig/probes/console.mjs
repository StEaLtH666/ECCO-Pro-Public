// 6.3 Console and network: no exception, no console.error, no error-level log entry, no failed or blocked request, outside an allow-list that
// carries a reason for every entry. The rig blocks every network request at the browser, so a blocked request is a card trying to leave the machine.
import { verdict } from './common.mjs';
export const id = 'console';
export const title = 'Console and network';

const matches = (a, text) => (a.pattern instanceof RegExp ? a.pattern.test(text) : String(text).includes(String(a.pattern)));

/** Allowed in EVERY run, each with its reason (UI_SPEC 6.3: Home Assistant's own known warnings, and the run having no scene plate). Cases may add more. */
export const DEFAULT_ALLOW = Object.freeze([
  { pattern: /ResizeObserver loop (completed with undelivered notifications|limit exceeded)/, reason: 'benign Chrome notice: a ResizeObserver callback changed layout; Home Assistant and most cards produce it and nothing fails' },
  { pattern: '/local/ecco/scenes/', reason: 'a run without a scene plate: the public 3D card asks for its plate pack, which is not part of the rig (the card draws its own scene); a plate run supplies the plates' },
]);

export function judge(data, ctx = {}) {
  const allow = [...DEFAULT_ALLOW, ...(ctx.allow || [])];
  for (const a of allow) if (!a.reason) throw new Error('every allow-list entry needs a reason: ' + String(a.pattern));
  const events = [];
  for (const e of data.exceptions || []) events.push({ kind: 'exception', text: e.text, where: `${e.url}:${e.line}` });
  for (const c of data.console || []) if (c.type === 'error') events.push({ kind: 'console.error', text: c.text });
  for (const l of data.logs || []) if (l.level === 'error') events.push({ kind: 'log', text: l.text, where: l.url });
  for (const b of data.blocked || []) events.push({ kind: 'network-blocked', text: b.url, where: b.type });
  for (const f of data.failed || []) if (!f.canceled) events.push({ kind: 'request-failed', text: f.error, where: f.url });
  for (const e of data.pageErrors || []) events.push({ kind: 'page-' + e.kind, text: e.message });
  for (const c of data.cards || []) if (!c.ok) events.push({ kind: 'card-error', text: `${c.type}: ${c.error}` });
  const kept = [], allowed = [];
  for (const e of events) { const a = allow.find((x) => matches(x, e.text + ' ' + (e.where || ''))); if (a) allowed.push({ ...e, allowedBy: a.reason }); else kept.push({ path: e.kind, kinds: [e.kind], message: e.text, where: e.where || '' }); }
  return verdict({ id, title, checked: 1, offenders: kept, notes: allowed.length ? [`${allowed.length} event(s) allowed with a reason`] : [], measured: { events: events.length, allowed } });
}
export async function run(rig, ctx = {}) {
  const s = await rig.summary();
  const p = rig.page;
  return judge({ exceptions: p.exceptions, console: p.console, logs: p.logs, blocked: p.blocked, failed: p.failed, pageErrors: s.errors, cards: s.cards }, ctx);
}
