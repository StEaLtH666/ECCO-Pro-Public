// The Tonight list (Lit templates). A function of the model and the config only: no state, no clock, no hass. It prints the rows of model/tonight.ts, each with the
// word of who acts, and the advice rows apart under their own heading. It has no control and makes no call.
import { html, nothing } from "lit";
import type { TemplateResult } from "lit";
import { COPY, fill } from "../copy.ts";
import type { StrategyConfig } from "../config.ts";
import type { TonightModel, TonightRow } from "../model/tonight.ts";

const WHO_CLASS: Record<TonightRow["who"], string> = {
  inverter: "ecco-a-import",
  ecco: "ecco-a-gentle",
  you: "ecco-t-warn",
  advice: "ecco-t-neutral",
  unknown: "ecco-t-neutral",
};

/** One row: the time, the title with who acts (and its own tag), the detail and the estimate on the right. */
export function tonightRowEl(r: TonightRow): TemplateResult {
  return html`<li class="ecco-step ecco-step--${r.state} ${WHO_CLASS[r.who]}" data-who="${r.who}">
    <span class="ecco-step__time">${r.time}</span>
    <span class="ecco-step__dot"></span>
    <div>
      <div class="ecco-step__title">${r.title} <span class="ecco-tag ecco-tag--quiet" data-part="who" aria-label="${fill(COPY.tonight.whoAria, { who: r.whoWord })}">${r.whoWord}</span>${r.tag ? html` <span class="ecco-tag ecco-tag--quiet">${r.tag}</span>` : nothing}</div>
      <div class="ecco-step__detail">${r.detail}</div>
    </div>
    ${r.estimate ? html`<span class="ecco-step__est"><span>${r.estimate.text}</span><span class="ecco-kind">${r.estimate.kind}</span></span>` : html`<span></span>`}
  </li>`;
}

function listEl(rows: readonly TonightRow[], divider: string | null): TemplateResult {
  const first = divider === null ? -1 : rows.findIndex((r) => r.afterMidnight);
  return html`<ol class="ecco-steps ecco-a-gentle" data-part="tonight-list">${rows.map((r, i) => html`${i === first ? html`<li class="ecco-step ecco-step--divider" data-part="divider" role="presentation"><span class="ecco-step__time"></span><span class="ecco-step__dot"></span><div class="ecco-step__detail">${divider}</div><span></span></li>` : nothing}${tonightRowEl(r)}`)}</ol>`;
}

export function tonightEl(t: TonightModel, cfg: StrategyConfig): TemplateResult {
  const flat = cfg.surface === "flat";
  if (!t.ready) return html`<div class="ecco-root"><p class="ecco-caption ecco-notice" role="status">${t.notice ?? COPY.notes.noClock}</p></div>`;
  return html`<section class="ecco-day ${flat ? "ecco-panel" : "ecco-dock"} ecco-a-gentle" data-day="tonight" aria-label="${COPY.tonight.aria}">
    <header class="ecco-dock__head">
      <div class="ecco-dock__titles">
        <p class="ecco-strat__date">${t.eyebrow}</p>
        <h2 class="ecco-strat__h">${COPY.tonight.title}</h2>
      </div>
    </header>
    <div class="ecco-strat">
      <p class="ecco-caption ecco-detail-line" data-part="range">${t.range}</p>
      ${t.actor ? html`<p class="ecco-caption ecco-detail-line" data-part="actor">${t.actor}</p>` : nothing}
      <section class="ecco-sec">
        <h3 class="ecco-sec__h">${COPY.tonight.planHeading}</h3>
        ${t.rows.length ? listEl(t.rows, t.dividerLabel) : html`<p class="ecco-caption ecco-notice" role="status" data-part="empty">${t.empty}</p>`}
        ${t.footnote ? html`<p class="ecco-caption" data-part="footnote">${t.footnote}</p>` : nothing}
      </section>
      ${t.advice.length
        ? html`<section class="ecco-sec" data-part="advice">
            <h3 class="ecco-sec__h">${COPY.tonight.adviceHeading}</h3>
            <ol class="ecco-steps">${t.advice.map(tonightRowEl)}</ol>
          </section>`
        : nothing}
    </div>
  </section>`;
}
