// Shared building blocks of the Free Power and Dump to Grid panels (Lit templates on the v0.2 components). A part draws what the view model
// says and attaches the handlers of the PanelIO; it builds no service call and names no entity (the controller does, through the allow-list).
//
// Rules the parts keep: a number the card cannot read prints "--" (never the minimum of its slider, never 0); a control that is off is the
// quiet outlined tile with the reason written beside it; the confirm label never changes the size of its button; touch targets are the
// design's 44 px (the stylesheet sets them).
import { css, html, nothing } from "lit";
import type { TemplateResult } from "lit";
import { unsafeHTML } from "lit/directives/unsafe-html.js";
import { icon } from "../../../ecco-design/src/icons.ts";
import type { IconName } from "../../../ecco-design/src/icons.ts";
import { productionViolations, productionWords } from "../../../ecco-design/src/wording.ts";
import { ARM_SUMMARY, CAPTIONS, LABELS, PANEL, REFUSAL_NO_ANSWER, REFUSAL_WAITING } from "../copy.ts";
import { durText, fill, kwText, pctText } from "../format.ts";
import type { PanelIO } from "../controller.ts";
import type { FieldVM, SessionVM } from "../vm.ts";
import { heldPieces } from "../deck.ts";
import type { StagedKey } from "../staged.ts";

/** The icons the panels draw: the card puts them in its sprite. */
export const PANEL_ICONS: readonly IconName[] = ["lock", "clock", "calendar", "alert", "check", "bolt", "arrowout", "undo", "info", "play", "shield"];

export const ico = (name: IconName): TemplateResult => html`${unsafeHTML(icon(name))}`;

/** Card-specific rules of the panels: tokens only (no raw colour, no Home Assistant variable). */
export const PANEL_CSS = css`
  .ecco-panel-stack {
    display: grid;
    gap: var(--ecco-s-4);
  }
  .ecco-chips-row {
    display: flex;
    flex-wrap: wrap;
    gap: var(--ecco-s-2);
  }
  .ecco-panel-input {
    box-sizing: border-box;
    width: 100%;
    min-height: var(--ecco-tap);
    padding: 0 var(--ecco-s-3);
    border-radius: var(--ecco-r-field);
    border: 1px solid var(--ecco-border-strong);
    background: var(--ecco-tile);
    color: var(--ecco-text);
    font: inherit;
  }
  .ecco-panel-input:disabled {
    opacity: 0.6;
    cursor: not-allowed;
  }
  .ecco-panel-note {
    margin: 0;
    font-size: var(--ecco-fs-sm);
    line-height: 1.4;
    color: var(--ecco-text-2);
  }
  /* the shared token --ecco-feature-fill resolves --ecco-a where the token is declared (the host), so a feature accent set lower down never reaches it:
     the enabled feature button is therefore filled here, from the accent of the card it is in (reported to the design owner) */
  .ecco-btn--feature:not([disabled]):not([aria-disabled="true"]),
  .ecco-btn--feature:not([disabled]):not([aria-disabled="true"]):hover {
    background: linear-gradient(135deg, var(--ecco-a), color-mix(in srgb, var(--ecco-a) 70%, var(--ecco-bg-top)));
  }
  .ecco-panel-note--warn {
    color: var(--ecco-warn-ink);
  }
  .ecco-panel-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--ecco-s-2) var(--ecco-s-3);
  }
  .ecco-panel-row > .ecco-btn {
    flex: 1 1 160px;
  }
  .ecco-panel-banner {
    display: flex;
    gap: 10px;
    align-items: flex-start;
    flex-wrap: wrap;
  }
  .ecco-panel-banner__text {
    flex: 1 1 200px;
    min-width: 0;
  }
  .ecco-panel-banner__line {
    margin: 0;
    font-weight: var(--ecco-fw-strong);
  }
`;

// ---- the schedule helper's last answer, in Production words ---------------------------------------------------------------------------------

/** The scheduling helper's own last answer as a plain sentence. The helper writes ARMED, REJECTED - ..., BLOCKED - ..., CANCELLED, STARTED OK, FAILED TO START ... */
export function plainResult(text: string | undefined): string | null {
  const t = (text ?? "").trim();
  if (t === "" || t === "unknown" || t === "unavailable") return null;
  const word = /^[A-Za-z]+/.exec(t)?.[0]?.toUpperCase() ?? "";
  const rest = productionWords(t.replace(/^[A-Za-z ]+?\s*-\s*/, "").trim());
  const restOk = rest !== "" && rest !== t && productionViolations(rest).length === 0;
  switch (word) {
    case "ARMED":
      return PANEL.scheduleArmed;
    case "CANCELLED":
      return PANEL.scheduleCancelled;
    case "STARTED":
      return PANEL.scheduleStarted;
    case "REJECTED":
    case "BLOCKED":
      return restOk ? fill(PANEL.scheduleNotArmed, { t: rest }) : PANEL.scheduleGeneric;
    case "FAILED":
      return PANEL.scheduleFailed;
    default: {
      const line = productionWords(t);
      return productionViolations(line).length === 0 && /[a-z]/.test(line) ? line : null;
    }
  }
}

// ---- parts -----------------------------------------------------------------------------------------------------------------------------------

export function modeSeg(io: PanelIO): TemplateResult {
  const isNow = io.mode === "now";
  return html`
    <div class="ecco-seg" role="radiogroup" aria-label=${PANEL.nowSeg}>
      <button type="button" class="ecco-seg__opt" role="radio" data-act="mode-now" aria-checked=${isNow ? "true" : "false"} @click=${() => io.setMode("now")}>${LABELS.now}</button>
      <button type="button" class="ecco-seg__opt" role="radio" data-act="mode-later" aria-checked=${isNow ? "false" : "true"} @click=${() => io.setMode("later")}>${LABELS.later}</button>
    </div>
  `;
}

export interface SliderOpts {
  field: FieldVM;
  label: string;
  /** The text of a value: "2.0 kW", "30 %", "1 h". Called with null it must return "--". */
  format: (n: number | null) => string;
  /** The small italic word after the label ("set by you"). */
  tag?: string;
  /** A read-only mark on the track (the planning reserve): its percentage of the track and its words. */
  mark?: { pct: number; text: string } | null;
  /** A plain sentence under the track when there is no mark (nothing is drawn silently). */
  note?: string | null;
  io: PanelIO;
}

const clampPct = (v: number, min: number, max: number): number => (max > min ? Math.max(0, Math.min(100, ((v - min) / (max - min)) * 100)) : 0);

/** Where a value sits along a slider's track, as a percentage (0 to 100). */
export const trackPct = clampPct;

export function sliderField(o: SliderOpts): TemplateResult {
  const f = o.field;
  const readable = f.value !== null;
  const shown = o.format(f.value);
  const fillPct = readable ? clampPct(f.value as number, f.min, f.max) : 0;
  const key: StagedKey = f.key;
  return html`
    <div class="ecco-field" data-field=${key}>
      <div class="ecco-field__row">
        <span class="ecco-field__k">${o.label}${o.tag ? html` <span class="ecco-kind">${o.tag}</span>` : nothing}</span>
        <span class="ecco-field__v" data-value>${shown}</span>
      </div>
      <div class="ecco-slider-wrap">
        <input
          type="range"
          class="ecco-slider"
          style=${`--ecco-fill:${fillPct.toFixed(1)}%`}
          min=${String(f.min)}
          max=${String(f.max)}
          step=${String(f.step)}
          .value=${String(readable ? f.value : f.min)}
          ?disabled=${f.disabled || !readable}
          aria-label=${`${o.label}, ${shown}`}
          @input=${(e: Event) => o.io.preview(key, Number((e.target as HTMLInputElement).value))}
          @change=${(e: Event) => o.io.commit(key, Number((e.target as HTMLInputElement).value))}
        />
        ${o.mark ? html`<i class="ecco-slider__mark" style=${`--ecco-mark:${o.mark.pct.toFixed(1)}`} aria-hidden="true"></i>` : nothing}
      </div>
      ${o.mark ? html`<p class="ecco-panel-note" data-mark>${o.mark.text}</p>` : o.note ? html`<p class="ecco-panel-note" data-mark-note>${o.note}</p>` : nothing}
    </div>
  `;
}

/** The common lengths of a session, in minutes. A chip is shown only when the entity's own range and step allow it. */
export const COMMON_MINUTES: readonly number[] = [30, 60, 120, 180];

export function durationField(field: FieldVM, label: string, format: (n: number | null) => string, io: PanelIO): TemplateResult {
  const options = COMMON_MINUTES.filter((m) => m >= field.min && m <= field.max && Math.abs((m - field.min) / field.step - Math.round((m - field.min) / field.step)) < 1e-9);
  return html`
    <div class="ecco-field" data-field-chips=${field.key}>
      ${sliderField({ field, label, format, tag: LABELS.setByYou, io })}
      ${options.length
        ? html`<div class="ecco-chips-row" role="group" aria-label=${PANEL.durationChips}>
            ${options.map(
              (m) => html`<button type="button" class="ecco-chip ecco-chip--btn" data-minutes=${String(m)} aria-pressed=${field.value === m ? "true" : "false"} ?disabled=${field.disabled} @click=${() => io.commit(field.key, m)}>${format(m)}</button>`,
            )}
          </div>`
        : nothing}
    </div>
  `;
}

/** Held: what holds a start, in the held-notice box. Nothing is drawn unless the state is held. */
export function heldNotice(vm: SessionVM): TemplateResult | typeof nothing {
  if (vm.state !== "held") return nothing;
  const h = heldPieces(vm);
  return html`
    <div class="ecco-held" role="status" data-notice="held">
      ${ico("lock")}
      <div><p class="ecco-panel-banner__line">${PANEL.heldBy}: ${h.reason}.</p>${h.extra.map((l) => html`<p class="ecco-panel-note">${l}</p>`)}</div>
    </div>
  `;
}

/** The dongle's answer to the Start this page sent. */
export function attemptNotice(io: PanelIO): TemplateResult | typeof nothing {
  const a = io.attempt;
  if (a.phase === "refused") {
    return html`<div class="ecco-refuse" role="status" data-notice="refused">${ico("alert")}<p class="ecco-panel-banner__line">${a.text}</p></div>`;
  }
  if (a.phase === "waiting") return html`<p class="ecco-panel-note" role="status" data-notice="waiting">${REFUSAL_WAITING}</p>`;
  if (a.phase === "no_answer") return html`<p class="ecco-panel-note" role="status" data-notice="no-answer">${REFUSAL_NO_ANSWER}</p>`;
  return nothing;
}

/**
 * The scheduled run, once Home Assistant has CONFIRMED the arm, and its one Cancel. While the state is "planned" the master head already
 * says when and how much, so only the Cancel is drawn (one statement of each fact per view); in any other state (a schedule armed behind a
 * hold or a running session) the lines are drawn too, so the pending run is never hidden.
 */
export function scheduleBanner(vm: SessionVM, io: PanelIO, lineOf: (vm: SessionVM) => string): TemplateResult | typeof nothing {
  const s = vm.schedule;
  if (!s.banner) return nothing;
  const cancel = html`<button type="button" class="ecco-btn ecco-btn--tonal" data-act="cancel-schedule" aria-label=${LABELS.cancelScheduled} @click=${() => io.cancelSchedule()}>${LABELS.cancel}</button>`;
  if (vm.state === "planned") return html`<div class="ecco-panel-row" data-notice="schedule">${cancel}</div>`;
  return html`
    <div class="ecco-timebox" data-notice="schedule">
      <div class="ecco-panel-banner">
        ${ico("calendar")}
        <div class="ecco-panel-banner__text">
          <p class="ecco-panel-banner__line">${lineOf(vm)}</p>
          <p class="ecco-panel-note">${s.startsIn ? fill(PANEL.scheduleStartsIn, { t: s.startsIn }) : PANEL.scheduleStarting}</p>
        </div>
        ${cancel}
      </div>
    </div>
  `;
}

export interface ArmStartLabels {
  arm: string;
}

/** Arm (or Disarm) and Start now. Start is the feature button; off, it is the quiet outlined tile with the reason beside it. */
export function armStartRow(vm: SessionVM, io: PanelIO, labels: ArmStartLabels): TemplateResult {
  const why = !vm.canStart && vm.startOffWhy && (vm.armed || vm.interlocked || vm.holdReasons.length > 0) ? fill(PANEL.startOff, { why: vm.startOffWhy }) : null;
  return html`
    <div class="ecco-panel-stack">
      ${vm.armed ? html`<p class="ecco-panel-note" data-armed>${CAPTIONS.armedLine}</p>` : nothing}
      <div class="ecco-panel-row">
        <button type="button" class="ecco-btn ecco-btn--tonal" data-act="arm" ?disabled=${!vm.canArm} aria-pressed=${vm.armed ? "true" : "false"} @click=${() => io.arm()}>${vm.armed ? LABELS.disarm : labels.arm}</button>
        <button type="button" class="ecco-btn ecco-btn--feature" data-act="start" ?disabled=${!vm.canStart} @click=${() => io.start()}>${ico("play")}${LABELS.startNow}</button>
      </div>
      ${why ? html`<p class="ecco-panel-note" data-start-off>${why}</p>` : nothing}
      <p class="ecco-panel-note">${CAPTIONS.startTwoSteps}</p>
    </div>
  `;
}

/** End and restore settings: one button for a RUNNING session; the first tap asks "Tap again to confirm." and the second inside the window sends. */
export function endRow(vm: SessionVM, io: PanelIO): TemplateResult | typeof nothing {
  if (vm.state !== "running") return nothing;
  return html`
    <div class="ecco-panel-stack" data-section="end">
      <button type="button" class="ecco-btn ecco-btn--tonal ecco-btn--block" data-act="end" ?disabled=${!vm.canEnd} aria-live="polite" @click=${() => io.tapEnd()}>
        ${ico("undo")}${io.confirming ? LABELS.confirmTap : LABELS.endRestore}
      </button>
      <p class="ecco-panel-note">${CAPTIONS.settingsBack}</p>
    </div>
  `;
}

/** The scheduling helper's last answer, when there is one worth saying. */
export function resultLine(vm: SessionVM): TemplateResult | typeof nothing {
  const line = plainResult(vm.schedule.lastResult);
  if (!line) return nothing;
  return html`<p class="ecco-panel-note ${vm.schedule.rejected || vm.schedule.blocked ? "ecco-panel-note--warn" : ""}" role="status" data-result>${fill(PANEL.lastAnswer, { t: line })}</p>`;
}

/**
 * What a first tap on Arm schedule says back (start, power, length and, for Dump to Grid, the stop level), from the values the helpers hold NOW: the second tap arms exactly this.
 * A value that cannot be read prints "--" (Arm schedule is held then, so this is never what gets armed).
 */
export function armSummaryLine(vm: SessionVM): string {
  const s = vm.schedule;
  const values = { when: s.startText, kw: kwText(s.powerW), stop: pctText(s.stopSoc), dur: durText(s.durationMin) };
  return fill(vm.kind === "dump" ? ARM_SUMMARY.dump : ARM_SUMMARY.free_power, values);
}

/**
 * The Arm schedule button and what stands with it. The first tap sends nothing: the label turns into "Tap again to arm." and the line under the button repeats start, power, length and
 * stop level. A held arm (an unreadable value, or the card's own hold) is the quiet disabled tile with the reason written beside it.
 */
export function armScheduleArea(vm: SessionVM, io: PanelIO): TemplateResult {
  const s = vm.schedule;
  const hold = io.scheduleHold;
  const confirming = io.armScheduleConfirming && hold === null;
  return html`
    <div class="ecco-panel-stack" data-section="arm-schedule">
      <button type="button" class="ecco-btn ecco-btn--tonal ecco-btn--block" data-act="arm-schedule" ?disabled=${s.locked || !s.canArm || hold !== null} aria-live="polite" @click=${() => io.armSchedule()}>
        ${ico("calendar")}${confirming ? LABELS.confirmArm : LABELS.armSchedule}
      </button>
      ${confirming
        ? html`<p class="ecco-panel-note" role="status" data-notice="arm-summary">${armSummaryLine(vm)} ${ARM_SUMMARY.nothingSent}</p>`
        : hold !== null && !s.locked
          ? html`<p class="ecco-panel-note ecco-panel-note--warn" data-notice="schedule-hold">${fill(PANEL.scheduleHoldOff, { why: hold })}</p>`
          : nothing}
    </div>
  `;
}

/** The LATER panel: start time, the scheduled values, Arm schedule. */
export function laterPanel(vm: SessionVM, io: PanelIO, o: { blurb: string; fields: TemplateResult[] }): TemplateResult {
  const s = vm.schedule;
  return html`
    <div class="ecco-panel-stack" data-panel="later">
      <p class="ecco-panel-note">${o.blurb}</p>
      <div class="ecco-field">
        <label class="ecco-field__k" for="ecco-schedule-start">${LABELS.startField}</label>
        <input
          id="ecco-schedule-start"
          type="datetime-local"
          class="ecco-panel-input"
          data-field="schedule_start"
          .value=${s.datetimeLocal}
          min=${s.minDatetimeLocal}
          ?disabled=${s.locked}
          @change=${(e: Event) => io.setScheduleStart((e.target as HTMLInputElement).value)}
        />
      </div>
      ${o.fields}
      ${s.helpersAvailable ? nothing : html`<p class="ecco-panel-note" data-notice="no-helpers">${CAPTIONS.scheduleHelpersMissing}</p>`}
      ${resultLine(vm)}
      ${armScheduleArea(vm, io)}
      ${s.locked ? html`<p class="ecco-panel-note">${CAPTIONS.scheduleLocked}</p>` : nothing}
    </div>
  `;
}
