// The words of the master head, from the view model (pure). The held reason is shared by both features; the Free Power deck is here for the
// Charging card (UI_SPEC 3.3.6); Dump to Grid's own deck lives in the Exporting card.
import { FREE_POWER_DECK } from "./copy.ts";
import { durText, fill, kwText } from "./format.ts";
import type { SessionVM } from "./vm.ts";

export interface DeckText {
  headline: string;
  detail: string[];
}

export const HELD_WORDS = {
  busy: "the inverter is busy",
  deferred: "waiting for the inverter",
  interlock: "another operation holds the inverter",
  busyLine: "Waiting for the inverter (busy). ECCO retries by itself.",
  more: "and {n} more",
} as const;

/** Why a session is held, in one phrase (no full stop), plus the sentences that explain it. Only meaningful when `vm.state` is "held". */
export function heldPieces(vm: SessionVM): { reason: string; extra: string[] } {
  if (vm.visual === "busy") return { reason: HELD_WORDS.busy, extra: [HELD_WORDS.busyLine] };
  if (vm.visual === "deferred") return { reason: HELD_WORDS.deferred, extra: [HELD_WORDS.busyLine] };
  if (vm.interlocked) return { reason: HELD_WORDS.interlock, extra: vm.interlockText ? [vm.interlockText] : [] };
  const [first, ...rest] = vm.holdReasons;
  const more = rest.length ? ` (${fill(HELD_WORDS.more, { n: String(rest.length) })})` : "";
  return { reason: `${first ?? HELD_WORDS.deferred}${more}`, extra: rest.length ? [`${rest.map((r) => r.charAt(0).toUpperCase() + r.slice(1)).join(". ")}.`] : [] };
}

/** What a stopped session says it ended for ("time reached", "stopped for safety"). */
export function endedWhy(vm: SessionVM): string {
  return vm.lastEnd.words ?? "ended";
}

export interface FreePowerDeckContext {
  /** The measured charging power in watts (never the staged number), null when unreadable or the telemetry is old. */
  measuredW?: number | null;
  timeZone?: string;
}

export function freePowerDeck(vm: SessionVM, ctx: FreePowerDeckContext = {}): DeckText {
  const d = FREE_POWER_DECK;
  switch (vm.state) {
    case "planned": {
      const s = vm.schedule;
      return {
        headline: fill(d.plannedHeadline, { when: s.startText, kw: kwText(s.powerW), dur: durText(s.durationMin) }),
        detail: [s.startsIn ? fill(d.plannedDetail, { t: s.startsIn }) : d.plannedDetail.replace("Starts in {t}. ", "Starting now. ")],
      };
    }
    case "running": {
      // time left and the end, as Dump to Grid says them; a time that is not there is left out of the sentence, never printed as "--"
      const t = vm.countdown && vm.endsClock ? d.runningHeadline : vm.endsClock ? d.runningHeadlineLate : d.runningHeadlineNoEnd;
      return {
        headline: fill(t, { kw: kwText(ctx.measuredW ?? null), left: vm.countdown, end: vm.endsClock }),
        detail: [d.runningDetail],
      };
    }
    case "held": {
      const h = heldPieces(vm);
      return { headline: fill(d.heldHeadline, { reason: h.reason }), detail: [d.heldDetailNothing, ...h.extra] };
    }
    case "stopped":
      return { headline: fill(d.stoppedHeadline, { why: endedWhy(vm) }), detail: [d.stoppedDetail] };
    case "needs_you":
      return { headline: d.needsYouHeadline, detail: [d.needsYouDetail, ...(vm.failureLine ? [vm.failureLine] : [])] };
    case "unknown":
      return { headline: d.unknownHeadline, detail: [d.unknownDetail] };
    default:
      return { headline: d.idleHeadline, detail: [d.idleDetail] };
  }
}
