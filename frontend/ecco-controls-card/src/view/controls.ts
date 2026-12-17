// The Controls card's template (Lit, v0.2 components): the Overrides panel and the Your reserve panel on one flat card, each folded to one line with
// its controls behind a native <details>. A template draws what the view models say and attaches the handlers of the core; it builds no call and reads
// no entity.
//
// What is always visible (UI_SPEC 4.4, 5.4): which overrides are on, with their time left and a CANCEL (the safe direction, so it never hides behind a
// fold); why overrides cannot be started; the one sentence that an administrator can still change them; and your reserve with its words "planning
// limit". The reserve line stands next to the field it explains (in the panel body), once.
import { html, nothing } from "lit";
import type { TemplateResult } from "lit";
import { unsafeHTML } from "lit/directives/unsafe-html.js";
import { icon, sprite } from "../../../ecco-design/src/icons.ts";
import { fill } from "../../../ecco-session-kit/src/format.ts";
import { CARD, LINES, RESERVE } from "../copy.ts";
import type { OverridesPanel } from "../model/overrides.ts";
import type { ReservePanel } from "../model/reserve.ts";
import type { ControlsConfig } from "../config.ts";

const SPRITE = sprite(["sliders", "shield", "chevron", "undo", "clock", "alert", "info"]);
const ico = (n: Parameters<typeof icon>[0]): TemplateResult => html`${unsafeHTML(icon(n))}`;

export interface ControlsHandlers {
  start(kind: string, choiceId: string): void;
  cancel(kind: string): void;
  typeReserve(text: string): void;
  setReserve(): void;
  confirmReserve(): void;
  keepReserve(): void;
}

export interface ControlsProps {
  cfg: ControlsConfig;
  overrides: OverridesPanel;
  reserve: ReservePanel;
  /** Whether the controls of each panel are open (the owner's choice; closed by default: one line each). */
  openOverrides: boolean;
  openReserve: boolean;
  onToggle(panel: "overrides" | "reserve", open: boolean): void;
  on: ControlsHandlers;
}

function overridesBody(p: ControlsProps): TemplateResult {
  const o = p.overrides;
  return html`
    <div class="ecco-panel-stack" data-section="overrides-body">
      ${o.kinds.map(
        (k) => html`
          <div class="ecco-panel-stack" data-kind=${k.kind}>
            <p class="ecco-panel-banner__line">${k.label}</p>
            <p class="ecco-panel-note" data-line="one-liner">${k.oneLiner}</p>
            ${k.reserveLine ? html`<p class="ecco-panel-note" data-line="reserve-now">${k.reserveLine}</p>` : nothing}
            ${k.kind === "skip_tonight" && !k.running ? html`<p class="ecco-panel-note" data-line="status">${k.status}</p>` : nothing}
            ${k.choices.length
              ? html`<div class="ecco-chips-row" role="group" aria-label=${fill(CARD.startGroup, { label: k.label, verb: k.running ? LINES.startAgainFor : LINES.startFor })}>
                  <span class="ecco-panel-note">${k.running ? LINES.startAgainFor : LINES.startFor}</span>
                  ${k.choices.map(
                    (c) => html`<button type="button" class="ecco-chip ecco-chip--btn" data-act="start" data-kind=${k.kind} data-choice=${c.id} ?data-default=${c.isDefault} aria-pressed="false" aria-label=${fill(CARD.startOne, { label: k.label, len: c.label })} @click=${() => p.on.start(k.kind, c.id)}>${c.label}</button>`,
                  )}
                </div>`
              : nothing}
            ${k.notOffered ? html`<p class="ecco-panel-note" data-line="not-offered">${k.notOffered}</p>` : nothing}
          </div>
        `,
      )}
      ${o.generalSentence ? html`<p class="ecco-panel-note" data-line="sentence">${o.generalSentence}</p>` : nothing}
    </div>
  `;
}

function overridesSection(p: ControlsProps): TemplateResult {
  const o = p.overrides;
  const running = o.kinds.filter((k) => k.running);
  return html`
    <section class="ecco-panel-stack ecco-a-accent" data-panel="overrides">
      <div class="ecco-panel-head">
        <h3 class="ecco-master__title">${CARD.overrides}</h3>
        <span class="ecco-field__v" data-summary>${o.summary}</span>
      </div>
      ${running.map(
        (k) => html`
          <div class="ecco-timebox" data-running=${k.kind}>
            <p class="ecco-panel-banner__line">${k.label}. ${k.status}</p>
            <p class="ecco-panel-note" data-line="sentence">${k.sentence}</p>
            ${k.belowReserve ? html`<p class="ecco-panel-note" data-line="below-reserve">${k.belowReserve}</p>` : nothing}
            ${k.cancel
              ? html`<button type="button" class="ecco-btn ecco-btn--tonal" data-act="cancel" data-kind=${k.kind} aria-label=${fill(CARD.cancelOne, { label: k.label })} @click=${() => p.on.cancel(k.kind)}>${ico("undo")}${LINES.cancel}</button>`
              : nothing}
          </div>
        `,
      )}
      ${o.kinds.map((k) => (k.readback ? html`<p class="ecco-panel-note" role="status" data-readback=${k.readback.outcome}>${k.readback.text}</p>` : nothing))}
      ${o.notice ? html`<div class="ecco-held" role="status" data-notice="overrides">${ico("info")}<p class="ecco-panel-banner__line">${o.notice}</p></div>` : nothing}
      ${o.installed
        ? html`<details class="ecco-details" data-fold="overrides" ?open=${p.openOverrides} @toggle=${(e: Event) => p.onToggle("overrides", (e.target as HTMLDetailsElement).open)}>
            <summary>${ico("sliders")}<span>${CARD.startFold}</span>${ico("chevron")}</summary>
            <div class="ecco-details__body">${overridesBody(p)}</div>
          </details>`
        : nothing}
      ${o.lastAnswer ? html`<p class="ecco-panel-note" role="status" data-line="answer">${o.lastAnswer}</p>` : nothing}
      ${o.installed ? html`<p class="ecco-panel-note" data-line="administrator">${o.administrator}</p>` : nothing}
    </section>
  `;
}

function reserveBody(p: ControlsProps): TemplateResult {
  const r = p.reserve;
  return html`
    <div class="ecco-panel-stack" data-section="reserve-body">
      <div class="ecco-field__row" data-figure="reserve-own"><span class="ecco-field__k">${RESERVE.yours}</span><span class="ecco-field__v">${r.ownerText}</span></div>
      <div class="ecco-field__row" data-figure="reserve-plan"><span class="ecco-field__k">${RESERVE.plan}</span><span class="ecco-field__v">${r.planText}</span></div>
      ${r.notes.map((n) => html`<p class="ecco-panel-note" data-line="reserve-note">${n}</p>`)}
      <div class="ecco-field">
        <label class="ecco-field__k" for="ecco-reserve-input">${r.fieldLabel}</label>
        <div class="ecco-panel-row">
          <input id="ecco-reserve-input" class="ecco-panel-input" type="number" inputmode="numeric" data-field="reserve" min=${String(r.lo)} max=${String(r.hi)} step="1" .value=${r.fieldText} ?disabled=${!r.enabled} aria-label=${r.fieldAria} @input=${(e: Event) => p.on.typeReserve((e.target as HTMLInputElement).value)} />
          <button type="button" class="ecco-btn ecco-btn--tonal" data-act="reserve-set" ?disabled=${!r.enabled || r.setText === null} @click=${() => p.on.setReserve()}>${r.setText ?? CARD.set}</button>
        </div>
      </div>
      ${r.offWhy ? html`<p class="ecco-panel-note" role="note" data-line="reserve-off">${r.offWhy}</p>` : nothing}
      ${r.enabled && r.problem ? html`<p class="ecco-panel-note" role="note" data-line="reserve-problem">${r.problem}</p>` : nothing}
      ${r.enabled && r.confirm
        ? html`<div class="ecco-held" role="alert" data-notice="reserve-confirm">
            ${ico("alert")}
            <div class="ecco-panel-stack">
              <p class="ecco-panel-banner__line">${r.confirm.text}</p>
              <div class="ecco-panel-row">
                <button type="button" class="ecco-btn ecco-btn--tonal" data-act="reserve-confirm" @click=${() => p.on.confirmReserve()}>${r.confirm.yes}</button>
                <button type="button" class="ecco-btn" data-act="reserve-keep" @click=${() => p.on.keepReserve()}>${r.confirm.keep}</button>
              </div>
            </div>
          </div>`
        : nothing}
      ${r.request ? html`<p class="ecco-panel-note" role="status" data-line="reserve-request">${r.request}</p>` : nothing}
      <p class="ecco-panel-note" data-line="reserve-effect">${RESERVE.effect}</p>
      <div class="ecco-held" role="note" data-notice="reserve">
        ${ico("shield")}
        <p class="ecco-panel-banner__line" data-safety="reserve-line">${RESERVE.line}</p>
      </div>
    </div>
  `;
}

function reserveSection(p: ControlsProps): TemplateResult | typeof nothing {
  const r = p.reserve;
  if (!r.shown) return nothing;
  return html`
    <section class="ecco-panel-stack ecco-a-battery" data-panel="reserve">
      <div class="ecco-panel-head">
        <h3 class="ecco-master__title">${CARD.reserve}</h3>
        <span class="ecco-field__v" data-summary>${r.summary}</span>
      </div>
      <details class="ecco-details" data-fold="reserve" ?open=${p.openReserve} @toggle=${(e: Event) => p.onToggle("reserve", (e.target as HTMLDetailsElement).open)}>
        <summary>${ico("shield")}<span>${CARD.reserveFold}</span>${ico("chevron")}</summary>
        <div class="ecco-details__body">${reserveBody(p)}</div>
      </details>
    </section>
  `;
}

export function controlsCard(p: ControlsProps): TemplateResult {
  const inner = html`${unsafeHTML(SPRITE)}<div class="ecco-panel-stack">${overridesSection(p)}${reserveSection(p)}</div>`;
  if ((p.cfg.surface ?? "flat") === "flat") return html`<ha-card class="ecco-scope ecco-card" role="group" aria-label=${CARD.group}>${inner}</ha-card>`;
  return html`<section class="ecco-scope ecco-dock" role="group" aria-label=${CARD.group}>${inner}</section>`;
}

