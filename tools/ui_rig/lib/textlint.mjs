// The text lint of UI_SPEC 6.4. Runs in node, no browser. Inputs: the strings of a card's src/copy.ts and the RENDERED text of a view fixture (the rig's textDump).
// Rules (scope "production" applies all, scope "geek" only the form rules; Geek may carry the technical words):
//   F1 plain ASCII, F2 at most 200 characters per string, F3 no exclamation mark, F4 the "80 %" form (a digit then % is wrong),
//   P1 no forbidden word of 5.3, P2 no entity id and no "ecco_", P3 nothing advises END, Force, Accept or START (the labelled buttons "Start now" and "Arm" are exempt),
//   V1 the key safety sentences occur at most once per view (rendered dumps only).
import { pathToFileURL } from 'node:url';

export const MAX_LEN = 200;
const DOMAINS = 'sensor|binary_sensor|input_boolean|input_number|input_select|input_text|input_datetime|number|button|script|switch|select|weather|sun|light|automation|update|event|text|calendar';

// forbidden on Production (5.3): word or pattern, the reason it is listed
export const FORBIDDEN = Object.freeze([
  ['register', /\bregisters?\b/i], ['Modbus', /\bmodbus\b/i], ['lease (noun)', /\bleases?\b/i], ['snapshot', /\bsnapshots?\b/i], ['transaction', /\btransactions?\b/i],
  ['watchdog', /\bwatchdog\b/i], ['SOC', /\bSOC\b/], ['PV', /\bPV\b/], ['CT', /\bCT\b/], ['F4', /\bF4\b/], ['dead-man', /\bdead-?man\b/i], ['SHADOW', /\bSHADOW\b/],
  ['failback', /\bfailback\b/i], ['V1', /\bV1\b/], ['Known-Good', /\bknown-?good\b/i], ['Fallback', /\bfallback\b/i], ['TOU', /\bTOU\b/], ['write-enable', /\bwrite-?enable\b/i],
  ['Profile V2', /\bProfile V2\b/i],
]);
const ENTITY_ID = new RegExp(`\\b(?:${DOMAINS})\\.[a-z0-9_]{3,}\\b`);
// An instruction to press END, Force, Accept or START. The labelled buttons "Start now" and "Arm" are exempt.
const ADVISE = [
  ['END', /\bEND\b/], ['Force', /\bForce\b/], ['Accept', /\bAccept\b/], ['START', /\bSTART\b/],
  ['press/tap/use Start', /\b(?:press|tap|click|use|then)\s+Start\b(?!\s+now)/i],
];

/** Lint one string. `where` names it. Returns [{rule, where, text, detail}]. */
export function lintString(text, where, { scope = 'production' } = {}) {
  const out = [];
  const add = (rule, detail) => out.push({ rule, where, text: String(text).slice(0, 120), detail });
  const s = String(text);
  if (/[^\x20-\x7e]/.test(s)) add('F1-ascii', 'a character outside plain ASCII');
  if (s.length > MAX_LEN) add('F2-length', `${s.length} characters`);
  if (s.includes('!')) add('F3-exclamation', 'exclamation mark');
  if (/\d%/.test(s)) add('F4-percent-form', 'write "80 %" with a space');
  if (scope === 'production') {
    for (const [name, re] of FORBIDDEN) if (re.test(s)) add('P1-forbidden-word', name);
    if (ENTITY_ID.test(s) || /ecco_/.test(s)) add('P2-entity-id', 'an entity id or the substring ecco_');
    for (const [name, re] of ADVISE) if (re.test(s)) add('P3-advises', name);
  }
  return out;
}

/** The strings of a module's exports: strings, arrays and plain objects, recursively. A function is not called; it is counted. */
export function collectStrings(value, path = 'copy', acc = { strings: [], functions: [] }) {
  if (typeof value === 'string') acc.strings.push({ text: value, where: path });
  else if (typeof value === 'function') acc.functions.push(path);
  else if (Array.isArray(value)) value.forEach((v, i) => collectStrings(v, `${path}[${i}]`, acc));
  else if (value && typeof value === 'object') for (const [k, v] of Object.entries(value)) collectStrings(v, `${path}.${k}`, acc);
  return acc;
}

/** Lint a card's copy.ts (loaded with Node's type stripping: every relative value import in it needs an explicit .ts extension). */
export async function lintCopyFile(file, opts = {}) {
  const mod = await import(pathToFileURL(file).href);
  const acc = { strings: [], functions: [] };
  for (const [k, v] of Object.entries(mod)) collectStrings(v, k, acc);
  const findings = acc.strings.flatMap((s) => lintString(s.text, s.where, opts));
  return { file, strings: acc.strings.length, functions: acc.functions, findings };
}

// the five key phrases of 6.4 and how many times each may appear in one view
export const KEY_PHRASES = Object.freeze([
  { id: 'reserve', re: /not a guaranteed emergency reserve/i, max: 1 },
  { id: 'ceiling', re: /never raised/i, max: 1 },
  { id: 'timer', re: /\b5 minutes\b/i, max: 1 },
  { id: 'stop-button', exact: 'STOP GRID CHARGING', max: 1 },
  { id: 'advice-only', re: /Advice only:/, max: 1 },
]);

/**
 * Lint the rendered text of one view fixture: {text, tag, cls, card}[] from window.__rig.textDump(). The per-string rules apply to every entry; the key
 * phrases are counted across the view (V1). The STOP GRID CHARGING count is the number of text nodes that ARE the button label, not the caption.
 */
export function lintDump(dump, { scope = 'production', view = 'view', phrases = KEY_PHRASES } = {}) {
  const findings = [];
  for (const e of dump) findings.push(...lintString(e.text, `${view}: ${e.card || e.tag}${e.cls ? '.' + e.cls.split(' ')[0] : ''}`, { scope }));
  const counts = {};
  if (scope === 'production') {
    for (const p of phrases) {
      const n = dump.filter((e) => (p.exact ? e.text.trim() === p.exact && e.cls.indexOf('aria:') !== 0 : p.re.test(e.text))).length;
      counts[p.id] = n;
      if (n > p.max) findings.push({ rule: 'V1-repeated-safety-sentence', where: view, text: p.id, detail: `${n} times, at most ${p.max}` });
    }
  }
  return { findings, counts };
}

export const summarise = (findings) => {
  const by = {};
  for (const f of findings) by[f.rule] = (by[f.rule] || 0) + 1;
  return by;
};

// AC-6 (UI_SPEC 6.5): phrases of the outdated Start-button warnings and of V1 terminology that must be gone from the generated YAML and from every card source in scope.
export const OUTDATED = Object.freeze(['Partial protection only', 'can still be pressed', 'firmware gate (a flash', 'Fallback V1', 'in V1', 'Known-Good', 'OPEN THE SAFETY TAB', 'Observe only', 'Backup reserve', 'failback shadow', 'Stage A']);
/** Every outdated phrase found in a text (case-sensitive: these are the exact strings of the list), with its line. */
export function scanOutdated(text, where = 'text') {
  const out = [];
  String(text).split('\n').forEach((line, i) => { for (const p of OUTDATED) if (line.includes(p)) out.push({ rule: 'AC6-outdated', where: `${where}:${i + 1}`, text: line.trim().slice(0, 120), detail: p }); });
  return out;
}
