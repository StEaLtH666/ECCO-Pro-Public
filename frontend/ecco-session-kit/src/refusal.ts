// The dongle's own refusal of a start, in plain words (UI_SPEC 5.1.5). The dongle publishes ONE acknowledgement line per request in
// sensor.<dev>_ecco_request_ack: `seq=<n>;feat=<GENTLE|FREE_POWER|DUMP>;res=<ACCEPTED|REFUSED>;rc=<reason name>;up=<uptime s>`. The card
// maps the reason name to a sentence; an unknown name reads "refused, retry later". A refusal is shown ONLY as the answer to a request this
// page sent (the AttemptTracker): the line outlives the moment, so reading it on its own would show yesterday's refusal today.
import { REFUSALS, REFUSAL_UNKNOWN } from "./copy.ts";
import type { SessionKind } from "./types.ts";

export interface RequestAck {
  seq: number | null;
  feat: string;
  res: string;
  rc: string;
  up: number | null;
}

/** The twelve reason names the owner's deck words (UI_SPEC 5.1.5). */
export const REFUSAL_CODES: readonly string[] = Object.freeze(Object.keys(REFUSALS));

const FEAT: Record<SessionKind, string> = { free_power: "FREE_POWER", dump: "DUMP" };

/** Parse one acknowledgement line; null when it is not that shape (a missing field is a bad line, never a guess). */
export function parseRequestAck(text: string | null | undefined): RequestAck | null {
  if (typeof text !== "string") return null;
  const parts = text.trim().split(";");
  const f: Record<string, string> = {};
  for (const p of parts) {
    const i = p.indexOf("=");
    if (i <= 0) return null;
    f[p.slice(0, i).trim()] = p.slice(i + 1).trim();
  }
  if (!f["feat"] || !f["res"] || f["rc"] === undefined) return null;
  const num = (v: string | undefined): number | null => (v !== undefined && /^\d+$/.test(v) ? Number(v) : null);
  return { seq: num(f["seq"]), feat: f["feat"], res: f["res"], rc: f["rc"], up: num(f["up"]) };
}

/** The sentence for a reason name; any other name is the honest fallback. */
export function refusalSentence(code: string | null | undefined): string {
  return typeof code === "string" && Object.prototype.hasOwnProperty.call(REFUSALS, code) ? (REFUSALS[code] as string) : REFUSAL_UNKNOWN;
}

export type AttemptPhase = "none" | "waiting" | "accepted" | "refused" | "no_answer";

export interface AttemptResult {
  phase: AttemptPhase;
  /** The reason name when refused (empty for a name the dongle did not give), else null. */
  code: string | null;
  /** The sentence to print when refused. */
  text: string | null;
  /** Which answer it was: the dongle's acknowledgement, or the guarded script's own last result. */
  source: "dongle" | "script" | null;
}

const NONE: AttemptResult = { phase: "none", code: null, text: null, source: null };

/** After this long without a new answer the card stops saying "waiting". */
export const ANSWER_WAIT_MS = 30_000;

/** Parse a guarded script's last result: "REFUSED CODE - sentence" gives CODE; anything else is not a refusal. */
export function parseScriptRefusal(text: string | null | undefined): string | null {
  if (typeof text !== "string") return null;
  const m = /^REFUSED ([A-Z][A-Z0-9_]*)\b/.exec(text.trim());
  return m ? (m[1] as string) : null;
}

/**
 * What this page asked, and what came back. `begin` remembers the two answer texts that stood when the owner pressed Start; only a CHANGE
 * of either text is read as an answer to that press (the reserve panel's rule). The dongle's acknowledgement counts when its `feat` is this
 * kind and it says REFUSED or ACCEPTED; the guarded script's last result counts when it says REFUSED. `scriptText` maps a script code to a
 * sentence (the Exporting card owns that table); an unmapped code falls back to the unknown sentence.
 */
export class AttemptTracker {
  private before: { ack: string | null; script: string | null; atMs: number } | null = null;
  private readonly kind: SessionKind;
  private readonly scriptText: ((code: string) => string | null) | undefined;

  // (explicit fields, not parameter properties: Node's type stripping cannot erase those)
  constructor(kind: SessionKind, scriptText?: (code: string) => string | null) {
    this.kind = kind;
    this.scriptText = scriptText;
  }

  begin(ackRaw: string | null | undefined, scriptRaw: string | null | undefined, nowMs: number): void {
    this.before = { ack: ackRaw ?? null, script: scriptRaw ?? null, atMs: nowMs };
  }

  reset(): void {
    this.before = null;
  }

  get pending(): boolean {
    return this.before !== null;
  }

  result(ackRaw: string | null | undefined, scriptRaw: string | null | undefined, nowMs: number): AttemptResult {
    const b = this.before;
    if (b === null) return NONE;
    const ack = ackRaw ?? null;
    const script = scriptRaw ?? null;
    if (script !== null && script !== b.script) {
      const code = parseScriptRefusal(script);
      if (code !== null) return { phase: "refused", code, text: this.scriptText?.(code) ?? REFUSAL_UNKNOWN, source: "script" };
    }
    if (ack !== null && ack !== b.ack) {
      const a = parseRequestAck(ack);
      if (a !== null && a.feat === FEAT[this.kind]) {
        if (a.res === "REFUSED") return { phase: "refused", code: a.rc, text: refusalSentence(a.rc), source: "dongle" };
        if (a.res === "ACCEPTED") return { phase: "accepted", code: null, text: null, source: "dongle" };
      }
    }
    return nowMs - b.atMs > ANSWER_WAIT_MS ? { phase: "no_answer", code: null, text: null, source: null } : { phase: "waiting", code: null, text: null, source: null };
  }
}
