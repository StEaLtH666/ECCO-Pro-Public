// When the time-slot editor may fold on a phone (HA7, the owner's final dashboard decision of 16 Dec 2026; HA8 added the settled test, review VH3-01). Pure.
//
// The six slots and the guarded editor fold behind one heading ONLY while nothing is going on. The editor is HELD OPEN, whatever the person tapped and whatever the width, while ANY of these is true
// (each has a reason code, tested one by one; the rule is a whitelist: only an idle or settled editor with readable, current slots and no warning of its own folds):
//   editor      the editor is anything but idle and not settled: unavailable, locked, applying (a write in flight), a plan reviewed and waiting for its confirmation, or an outcome on show that is not
//               yet settled (refused, failed, uncertain, unknown, applied: the applied outcome carries the note that the saved profile now differs)
//   draft       an edit was started in this card and is not saved
//   typed       a confirmation or acknowledgement phrase has been typed
//   sent        a Review, Apply or Acknowledge was sent and its answer has not come back (a write in flight)
//   error       the last service call did not complete
//   write-seen  the editor's write-seen latch cannot be read (always), or is on and the editor is not settled
//   blocker     the card's own status line names a condition (locked, busy, owned by Free Power or Dump to Grid, offline, stale configuration, heartbeat, supervision, clock change, write in progress,
//               RTC correction, a write or recovery arm, a scheduled start within 15 minutes)
//   result      the editor's last result text is one the card does not recognise
//   read-only   Home Assistant offered the card no service interface
//   slot        a slot value is unavailable, has no usable timestamp, or is stale
// SETTLED (HA8, VH3-01). The editor package never clears its last-result helper and leaves the write-seen latch on after every Apply, so a site where the editor has ever been used would otherwise hold
// the editor open for ever. An outcome is SETTLED when its state is OUTCOME, its result is applied, refused (a refused Apply or a refused Review) or an expired review (a review result with no live plan),
// and the result helper's last change is readable and at least SETTLED_S (30 minutes) old. A missing, unreadable or future stamp never settles. While settled the editor reason does not hold the panel,
// and a readable latch that is ON does not hold it either; a latch that cannot be read still holds it at every age. A failed, an uncertain, an unrecognised or an in-progress result never settles (it stays
// open until the person acknowledges it), and every other reason above wins over settled. The folded status line then says what the last result was, in the open editor's own words.
// The status line, the badges and the footer are NOT in the fold: they stay where they were.
import { H_RESULT, H_WRITE_SEEN, changedMs, outcomeTitle, stateText } from "./model.ts";
import type { PanelInput } from "./render.ts";
import type { EditorView, ResultKind, StatesLike } from "./types.ts";

export interface TouFold {
  /** True while the editor must stay open. */
  forced: boolean;
  /** The reason codes (empty when the editor may fold). */
  reasons: string[];
  /** The one-line live status: whether all six slots are as saved or an edit is not saved. */
  status: string;
}

export const FOLD_TITLE = "Time slots and the guarded editor";
export const FOLD_HINT = "The six inverter time slots, with Review, typed confirmation and Apply";
export const FOLD_CALM = "All six slots are as saved; no edit is waiting";
export const FOLD_UNSAVED = "An edit is not saved";
export const FOLD_APPLIED = "The last edit was applied and verified";
export const FOLD_LOOK = "Open: the editor needs a look";
/** How old (seconds) an applied, refused or expired-review result must be before the editor may fold again (the coordinator's decision of 17 Dec 2026: 30 minutes). */
export const SETTLED_S = 1800;
/** What the folded line says about a settled result (the open editor's own title, and for an applied edit the note that the saved profile now differs). */
export const FOLD_SETTLED_APPLIED = `${outcomeTitle("applied")}; saved profile differs`;
export const FOLD_SETTLED_REFUSED = outcomeTitle("refused");
export const FOLD_SETTLED_EXPIRED = "Review expired: nothing was written";

/** The results that can settle: an applied edit, a refused Apply or Review, and an expired review. Nothing else (failed, uncertain, unrecognised and in-progress results never do). */
const SETTLED_KINDS: readonly ResultKind[] = ["applied", "refused", "review_refused", "reviewed"];

/** True when the editor shows an outcome that is old enough to be settled (see the header). The stamp is the result helper's last change, never a clock of the card's own. */
export function isSettled(e: EditorView, states: StatesLike, nowMs: number): boolean {
  if (e.state !== "OUTCOME" || !SETTLED_KINDS.includes(e.result.kind)) return false;
  const at = changedMs(states[H_RESULT]);
  return at !== null && (nowMs - at) / 1000 >= SETTLED_S;
}

function settledStatus(kind: ResultKind): string {
  return kind === "applied" ? FOLD_SETTLED_APPLIED : kind === "reviewed" ? FOLD_SETTLED_EXPIRED : FOLD_SETTLED_REFUSED;
}

export function touFold(input: PanelInput): TouFold {
  const r: string[] = [];
  const e = input.editor;
  const settled = isSettled(e, input.states, input.nowMs);
  if (e.state !== "IDLE" && !settled) r.push("editor");
  if (input.draft !== null) r.push("draft");
  if (input.typed !== "" || input.ackTyped !== "") r.push("typed");
  if (input.sent !== null) r.push("sent");
  if (input.lastError !== null) r.push("error");
  const seen = stateText(input.states, H_WRITE_SEEN);
  if (!(seen === "off" || (seen === "on" && settled))) r.push("write-seen");
  if (e.blockers.length > 0) r.push("blocker");
  if (input.ctx.resultProblem !== null) r.push("result");
  if (!input.canCall) r.push("read-only");
  if (input.slots.some((v) => !v.available || v.ageSeconds === null || (!v.fresh && v.currentBy === "none"))) r.push("slot");
  const unsaved = input.draft !== null || input.typed !== "" || input.ackTyped !== "" || input.sent !== null || e.state === "REVIEWED" || e.state === "BUSY";
  const applied = e.state === "OUTCOME" && e.result.kind === "applied";
  const status = r.length === 0 ? (settled ? settledStatus(e.result.kind) : FOLD_CALM) : unsaved ? FOLD_UNSAVED : applied ? FOLD_APPLIED : FOLD_LOOK;
  return { forced: r.length > 0, reasons: r, status };
}
