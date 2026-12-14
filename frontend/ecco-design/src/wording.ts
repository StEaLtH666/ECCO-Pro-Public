// Production wording (UI_SPEC 5.3, data map 3.7, COPY_AUDIT section 8): one word for each thing, one table, one test.
//
//   productionWords(text)        swaps the technical words a source sentence may carry for the Production words
//   productionViolations(text)   the lint of UI_SPEC 5.3 and 6.4 for ONE Production string (empty = clean)
//   lintCopy(copy)               the same lint over a whole copy.ts object (strings, arrays and nested objects)
//   outdatedPhrases(text)        the AC-6 list of phrases the R1 reconciliation retired (applies to Production AND Geek)
//
// Production never shows: register, Modbus, lease, snapshot, transaction, watchdog, SOC, PV, CT, F4, dead-man, SHADOW, failback, V1,
// Known-Good, Fallback, TOU, write-enable, Profile V2, END as an instruction, Force, Accept, an entity id or the text "ecco_".
// Geek may carry all of them. The swap table is the ONLY place that maps the source word to the Production word.
import { MAX_TEXT, isPlainAscii } from "./text.ts";

interface Swap {
  /** What a source sentence says (global, never sticky). */
  from: RegExp;
  /** What Production says. */
  to: string;
}

// Longer phrases before shorter ones. The Grid-tick phrase keeps its instruction form: the source sentence "Check the Grid ticks of the TOU
// slots on the inverter display" reads "Check the Grid tick of each time slot on the inverter display" after the swap (UI_SPEC 5.3).
const SWAPS: readonly Swap[] = [
  { from: /\bGrid ticks of the TOU slots\b/gi, to: "Grid tick of each time slot" },
  { from: /\b(?:the\s+)?lease is (?:active|open)\b/gi, to: "a charge session is open" },
  { from: /\blease ends\b/gi, to: "the charge ends" },
  { from: /\bregister 230\b/gi, to: "charge current" },
  { from: /\bdurable records?\b/gi, to: "saved inverter settings" },
  { from: /\bsnapshots?\b/gi, to: "saved inverter settings" },
  { from: /\bimport ceiling\b/gi, to: "house import limit" },
  { from: /\brecovery latch\b/gi, to: "recovery waiting to be cleared" },
  { from: /\bdead-?man\b/gi, to: "5-minute safety timer" },
  { from: /\bSHADOW\b/g, to: "advice only" },
];

const capitalise = (s: string): string => (s ? s.charAt(0).toUpperCase() + s.slice(1) : s);

/**
 * The Production form of a sentence. A replacement is capitalised only where the match starts a sentence ("Lease ends" becomes "The
 * charge ends"; "the SHADOW mode" becomes "the advice only mode"); every "80%" becomes "80 %". Words that have no swap (a bare
 * "lease", "SOC", an entity id) are left for productionViolations to report, not guessed.
 */
export function productionWords(text: string): string {
  let t = String(text);
  for (const s of SWAPS) {
    t = t.replace(s.from, (m: string, offset: number, whole: string) => (offset === 0 || /[.!?:]\s*$/.test(whole.slice(0, offset)) ? capitalise(s.to) : s.to));
  }
  return t.replace(/(\d)[ \t]?%/g, "$1 %");
}

export interface Violation {
  rule: string;
  match: string;
}

const join = (...p: string[]): string => p.join("");

// A phrase is built from fragments so this file does not itself contain the retired wording (the AC-6 scan reads card sources).
const OUTDATED: readonly string[] = [
  join("Partial protection", " only"),
  join("can still", " be pressed"),
  join("firmware gate (a", " flash"),
  join("Fallback", " V1"),
  join("in ", "V1"),
  join("Known", "-Good"),
  join("OPEN THE SAFETY", " TAB"),
  join("Observe", " only"),
  join("Backup", " reserve"),
  join("failback", " shadow"),
  join("Stage", " A"),
];

/** The retired phrases found in `text` (case-sensitive except "Backup reserve" and "failback shadow", which are matched either way). */
export function outdatedPhrases(text: string): string[] {
  const t = String(text);
  const lower = t.toLowerCase();
  const found: string[] = [];
  for (const p of OUTDATED) {
    const hit = p === join("Backup", " reserve") || p === join("failback", " shadow") ? lower.includes(p.toLowerCase()) : t.includes(p);
    if (hit) found.push(p);
  }
  return found;
}

// Case-insensitive whole words.
const WORDS_ANY_CASE: readonly string[] = [
  "registers?",
  "modbus",
  "leases?",
  "snapshots?",
  "transactions?",
  "watchdog",
  "soc",
  "pv",
  "ct",
  "f4",
  "dead-?man",
  "failback",
  "v1",
  "known-good",
  "fallback",
  "tou",
  "write-enable",
  "profile v2",
];
// Exact case: the mode name, and the capitalised words that name a control or an instruction.
const WORDS_EXACT: readonly string[] = ["SHADOW", "END", "Force", "Accept"];

const DOMAINS =
  "sensor|binary_sensor|button|switch|input_boolean|input_number|input_select|input_text|input_datetime|input_button|script|automation|number|select|text|datetime|light|climate|weather|sun|person|update|event|time|date|counter|timer|scene|media_player|calendar|fan|cover|lock|siren|vacuum|water_heater";
const ENTITY_ID_RE = new RegExp(`\\b(?:${DOMAINS})\\.[a-z0-9_]{3,}\\b`, "g");
const ANY_CASE_RE = new RegExp(`\\b(?:${WORDS_ANY_CASE.join("|")})\\b`, "gi");
const EXACT_RE = new RegExp(`\\b(?:${WORDS_EXACT.join("|")})\\b`, "g");
// An instruction to press or use a control that Production never advises, or to raise a current or limit.
// A negated or descriptive mention ("will not raise the current", "no room to raise the current") says what ECCO does not do; it is not advice (UI3, lane D request A4b).
const ADVICE_RE = /\b(?:press|tap|click|hit|use|try|choose|select|run)\s+(?:END|Force|Accept|Start)\b|(?<!\b(?:not|never|cannot|can't|no room to|room to|nothing to)\s)\b(?:raise|increase|turn up)\s+(?:the\s+)?(?:current|limit|import limit|reserve)\b/gi;

function collect(out: Violation[], rule: string, re: RegExp, text: string): void {
  re.lastIndex = 0;
  for (const m of text.matchAll(re)) out.push({ rule, match: m[0] });
}

/**
 * The Production text lint for ONE string (UI_SPEC 5.3 and 6.4), empty when clean: plain ASCII, at most 200 characters, no
 * exclamation mark, "80 %" with a space, none of the forbidden words, no entity id, no "ecco_", no retired phrase, no advice to
 * press END, Force, Accept or Start or to raise a current. A heuristic for the advice rule: it finds the common forms, and a
 * reviewer still reads the deck.
 */
export function productionViolations(text: string): Violation[] {
  const t = String(text);
  const out: Violation[] = [];
  if (!isPlainAscii(t)) out.push({ rule: "not-ascii", match: t.replace(/[\x20-\x7e]/g, "") });
  if (t.length > MAX_TEXT) out.push({ rule: "too-long", match: `${t.length} characters` });
  if (t.includes("!")) out.push({ rule: "exclamation", match: "!" });
  collect(out, "percent-spacing", /\d%/g, t);
  collect(out, "forbidden-word", ANY_CASE_RE, t);
  collect(out, "forbidden-word", EXACT_RE, t);
  collect(out, "entity-id", ENTITY_ID_RE, t);
  if (t.includes("ecco_")) out.push({ rule: "ecco-substring", match: "ecco_" });
  for (const p of outdatedPhrases(t)) out.push({ rule: "outdated-phrase", match: p });
  collect(out, "advises-action", ADVICE_RE, t);
  return out;
}

/** Lint every string of a copy object (strings, arrays and nested objects; functions are skipped). Lines read "path: rule: match". */
export function lintCopy(copy: unknown, path = "copy"): string[] {
  const lines: string[] = [];
  const walk = (v: unknown, p: string): void => {
    if (typeof v === "string") {
      for (const x of productionViolations(v)) lines.push(`${p}: ${x.rule}: ${x.match}`);
    } else if (Array.isArray(v)) {
      v.forEach((e, i) => walk(e, `${p}[${i}]`));
    } else if (v && typeof v === "object") {
      for (const [k, e] of Object.entries(v as Record<string, unknown>)) walk(e, `${p}.${k}`);
    }
  };
  walk(copy, path);
  return lines;
}
