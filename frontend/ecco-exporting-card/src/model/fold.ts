// When the Exporting controls may fold on a phone (HA7, the owner's final dashboard decision of 16 Dec 2026). Pure.
//
// The controls (the Dump to Grid panel: power, stop level, duration, Arm, Start, the schedule) fold behind one heading ONLY while nothing is happening. They are HELD OPEN, whatever the person
// tapped and whatever the width, while ANY of these is true (each has a reason code, tested one by one; the rule is a whitelist: only an idle session with nothing else going on folds):
//   state       the session is anything but idle: scheduled (starting), running, held (an override, a hold, an interlock), stopped by a safety end, needs you (a fault, an owed restore),
//               unknown, or a word this card does not know
//   session     a running or failed session (the card's own forced-open rule)
//   attention   the shared attention rule opens the card: starting, scheduled, ending, a failure, a recovery that is not settled, a hold, or a state that cannot be read (unknown opens)
//   armed       the page armed a start and has not sent it, or the Arm helper reads on
//   answer      the dongle's or the guarded script's answer to a Start this page sent is on the card (waiting, accepted, refused, no answer): the refusal is never folded away
//   confirming  a first tap on End and restore waits for its second
//   hold        a start is held by an interlock or by a reason the dongle or the plan states
//   setting     a slider value was sent and its entity has not confirmed it yet (a write in flight)
// The session's own status, the figures and the reserve sentence are NOT in the fold. End and restore IS inside the fold body (HA8, review VH3-07, corrected): the body is the whole Dump to Grid panel, which draws
// only the End and restore control while a session is running; a running session holds the panel open (reasons state and session), so the control is drawn whenever it exists. When idle the body holds the start controls.
import type { PanelIO } from "../../../ecco-session-kit/src/controller.ts";
import type { SessionVM } from "../../../ecco-session-kit/src/vm.ts";
import { FOLD } from "../copy.ts";
import type { ExportView } from "./exportVm.ts";

export interface ExportFold {
  /** True while the controls must stay open. */
  forced: boolean;
  /** The reason codes (empty when the controls may fold). */
  reasons: string[];
  /** The one-line live status: whether an export is running (or scheduled, held, over, needing you), from the entities the card already reads. */
  status: string;
}

const STATE_WORDS: Readonly<Record<string, string>> = FOLD.state;

export function exportFold(view: ExportView, vm: SessionVM, io: PanelIO): ExportFold {
  const r: string[] = [];
  if (view.state !== "idle") r.push("state");
  if (view.forcedOpen) r.push("session");
  if (view.attentionOpen) r.push("attention");
  if (vm.armed) r.push("armed");
  if (io.attempt.phase !== "none") r.push("answer");
  if (io.confirming) r.push("confirming");
  if (vm.interlocked || vm.holdReasons.length > 0) r.push("hold");
  if ([...vm.fields, ...vm.schedule.fields].some((f) => f.value !== f.entityValue)) r.push("setting");
  return { forced: r.length > 0, reasons: r, status: statusLine(view, vm, io) };
}

/** One line, plain words: the session's state first; in an idle card the page's own pending business (armed, an answer, a refusal, a setting on its way) before the calm "no export is running". */
function statusLine(view: ExportView, vm: SessionVM, io: PanelIO): string {
  if (view.state !== "idle") return STATE_WORDS[view.state] ?? FOLD.look;
  if (io.attempt.phase === "refused") return FOLD.refused;
  if (io.attempt.phase !== "none") return FOLD.answer;
  if (vm.armed) return FOLD.armed;
  if ([...vm.fields, ...vm.schedule.fields].some((f) => f.value !== f.entityValue)) return FOLD.setting;
  if (view.attentionOpen) return FOLD.look;
  return FOLD.state.idle;
}
