// The strategy docks (Lit templates). A function of the model and the config only: no state, no clock, no hass. Tests render these templates to
// text without a browser (test/support/render.ts); the visual check is a headless Chrome capture of the built bundle.
import { html, nothing } from "lit";
import type { TemplateResult } from "lit";
import { unsafeHTML } from "lit/directives/unsafe-html.js";
import { KIND_LABEL } from "../../../ecco-design/src/honest.ts";
import { sprite } from "../../../ecco-design/src/icons.ts";
import { COPY, GEEK, fill } from "../copy.ts";
import type { StrategyConfig } from "../config.ts";
import type { Lane, LanesModel } from "../model/actions.ts";
import type { DayModel, DockSummary, GeekModel, StatusLine, StrategyModel } from "../model/strategy.ts";
import type { WhyModel } from "../model/why.ts";
import { confidenceEl, ico, pillEl, segEl, stepEl, sunEl, tileEl } from "./parts.ts";
import { buildTonight } from "../model/tonight.ts";
import { tonightEl } from "./tonight.ts";
import { panelEl } from "./panels.ts";

const ACCENT: Record<DayModel["accent"], string> = { gentle: "ecco-a-gentle", free: "ecco-a-free", dump: "ecco-a-dump", accent: "ecco-a-accent" };

// ---- lanes -------------------------------------------------------------------------------------------------------------------------------

function laneEl(l: Lane): TemplateResult {
  return html`<div class="ecco-timeline__lane" data-lane="${l.key}">
    <div class="ecco-timeline__label"><span>${l.label}</span><span class="ecco-lane-note" data-state="${l.state}">${l.note}</span></div>
    <div class="ecco-timeline__track">${l.segs.map((s) => segEl(s, l.accent))}</div>
  </div>`;
}

export function lanesEl(l: LanesModel): TemplateResult {
  const style = l.nowPct !== null ? `--ecco-now:${l.nowPct.toFixed(2)}` : "";
  return html`<div class="ecco-timeline ecco-lanes ${l.isToday ? "ecco-timeline--now" : ""}" style="${style}" role="group" aria-label="${COPY.aria.lanes}">
    <div class="ecco-timeline__axis">
      ${l.axis.map((a, i) => html`<span class="ecco-timeline__tick ${i === 0 ? "ecco-timeline__tick--first" : i === l.axis.length - 1 ? "ecco-timeline__tick--last" : ""} ${l.nowPct !== null && Math.abs(l.nowPct - i * 25) < 12 ? "ecco-tick--under-now" : ""}" style="--ecco-at:${i * 25}">${a}</span>`)}
    </div>
    <div class="ecco-timeline__lanes">${l.sun ? sunEl(l.sun) : nothing}${l.lanes.map(laneEl)}</div>
  </div>`;
}

// ---- the reasoning -------------------------------------------------------------------------------------------------------------------

export function whyEl(w: WhyModel, geek: boolean): TemplateResult {
  return html`<details class="ecco-details ecco-reasons" ?open=${w.open}>
    <summary><span>${w.summary}</span>${ico("chevron")}</summary>
    <div class="ecco-details__body">
      <ul class="ecco-whylist">${w.clauses.map((c) => html`<li>${c}</li>`)}</ul>
      ${w.moreNote ? html`<p class="ecco-caption">${w.moreNote}</p>` : nothing}
      <p class="ecco-caption">${w.statement}</p>
      ${w.neverProposes ? html`<p class="ecco-caption">${w.neverProposes}</p>` : nothing}
      ${w.assumptions ? html`<p class="ecco-caption ecco-assumptions">${w.assumptions}</p>` : nothing}
      ${geek && w.codes.length ? codesEl(w) : nothing}
    </div>
  </details>`;
}

function codesEl(w: WhyModel): TemplateResult {
  return html`<div class="ecco-geek-codes">
    <p class="ecco-eyebrow">${GEEK.codes}</p>
    ${w.codes.map((c) => html`<div class="ecco-kv"><span class="ecco-kv__k"><span class="ecco-mono">${c.code}</span> (${c.from}${c.known ? "" : `, ${GEEK.unknownCode}`})</span><span class="ecco-kv__v">${fill(GEEK.tiers, { n: c.tier })}</span></div>`)}
  </div>`;
}

// ---- one day -----------------------------------------------------------------------------------------------------------------------------

function costEl(day: DayModel): TemplateResult {
  const c = day.cost;
  if (c.between) {
    return html`<div class="ecco-tile ecco-tile--bar ecco-a-import ecco-cost"><div class="ecco-tile__body">
      <span class="ecco-tile__label">${c.label} <span class="ecco-kind">${c.kindWord}</span></span>
      <span class="ecco-tile__value"><span class="ecco-value" data-state="known"><span class="ecco-value__n">${c.between}</span></span></span>
      <span class="ecco-tile__sub">${c.note}</span>
    </div></div>`;
  }
  return html`<div class="ecco-tile ecco-tile--bar ecco-tile--na ecco-a-import ecco-cost"><div class="ecco-tile__body">
    <span class="ecco-tile__label">${c.label}</span>
    <span class="ecco-tile__value"><span class="ecco-value" data-state="unavailable"><span class="ecco-value__n">${COPY.tiles.na}</span></span></span>
    <span class="ecco-tile__sub">${c.reason}</span>
  </div></div>`;
}

export function dayBody(day: DayModel, cfg: StrategyConfig): TemplateResult {
  const geek = cfg.mode === "geek";
  const accent = ACCENT[day.accent];
  return html`
    <header class="ecco-dock__head">
      <div class="ecco-dock__titles">
        <p class="ecco-strat__date">${day.eyebrow}</p>
        <h2 class="ecco-strat__h">${day.headline}</h2>
      </div>
      <div class="ecco-chips">${day.pills.map(pillEl)}</div>
    </header>
    <div class="ecco-strat">
      <div class="ecco-day__detail">${day.detail.map((d) => html`<p class="ecco-caption ecco-detail-line">${d}</p>`)}</div>
      <div class="ecco-strat__row ecco-conf-row">
        <span class="ecco-sec__h">${COPY.confidence.label}</span>
        ${confidenceEl(day.confidence, accent)}
        <span class="ecco-caption ecco-conf-cap">${day.confidenceCaption}</span>
      </div>
      ${whyEl(day.why, geek)}
      <section class="ecco-sec">
        <h3 class="ecco-sec__h">${COPY.plan.heading}</h3>
        ${lanesEl(day.lanes)}
        ${day.steps.length ? html`<ol class="ecco-steps ${accent}">${day.steps.map(stepEl)}</ol>` : nothing}
        ${day.stepsFootnote ? html`<p class="ecco-caption">${day.stepsFootnote}</p>` : nothing}
        ${day.lanes.sun ? html`<p class="ecco-caption ecco-sun-caption">${COPY.plan.sunCaption}</p>` : nothing}
      </section>
      <section class="ecco-sec">
        <h3 class="ecco-sec__h">${day.which === "today" ? COPY.tiles.headToday : COPY.tiles.headTomorrow}</h3>
        <div class="ecco-day__tiles">${day.tiles.map(tileEl)}</div>
        ${costEl(day)}
      </section>
    </div>
  `;
}

/** One day as a section: a glass dock on the scene or a quiet panel on a flat page. */
export function dayEl(day: DayModel, cfg: StrategyConfig): TemplateResult {
  const flat = cfg.surface === "flat";
  const live = day.which === "today" && day.activity !== null && day.activity !== "none" && day.activity !== "unknown";
  return html`<section class="ecco-day ${flat ? "ecco-panel" : "ecco-dock"} ${live ? "ecco-dock--live" : ""} ${ACCENT[day.accent]}" data-day="${day.which}" data-state="${day.state}" aria-label="${fill(COPY.aria.dock, { day: day.eyebrow })}">
    ${dayBody(day, cfg)}
  </section>`;
}

// ---- the small Home dock ---------------------------------------------------------------------------------------------------------------

export function compactEl(day: DayModel, dock: DockSummary, cfg: StrategyConfig, onNavigate: (e: Event) => void): TemplateResult {
  const flat = cfg.surface === "flat";
  return html`<section class="ecco-day ecco-compact ${flat ? "ecco-panel" : "ecco-dock"} ecco-a-gentle" data-day="${day.which}" data-state="${day.state}" aria-label="${fill(COPY.aria.dock, { day: dock.eyebrow })}">
    <p class="ecco-strat__date">${dock.eyebrow}</p>
    <h2 class="ecco-strat__h">${dock.headline}</h2>
    ${dock.weatherLine ? html`<p class="ecco-caption ecco-compact__weather">${dock.weatherLine}</p>` : nothing}
    ${dock.solarChip ? html`<p class="ecco-compact__solar"><span class="ecco-chip ecco-chip--tone ecco-a-solar">${dock.solarChip} <span class="ecco-kind">${KIND_LABEL.forecast}</span></span></p>` : nothing}
    <div class="ecco-strat__row">
      ${confidenceEl(day.confidence, "ecco-a-gentle")}
      ${dock.confidenceNote ? html`<span class="ecco-caption">${dock.confidenceNote}</span>` : nothing}
      ${day.pills.map(pillEl)}
    </div>
    ${cfg.link ? html`<a class="ecco-chip ecco-chip--btn ecco-compact__link" href="${cfg.link}" @click=${onNavigate}>${COPY.dock.openStrategy}${ico("chevron")}</a>` : nothing}
  </section>`;
}

// ---- status line, advice bar, Geek block -----------------------------------------------------------------------------------------------

export function statusLineEl(s: StatusLine): TemplateResult {
  return html`<p class="ecco-statusline" data-tone="${s.tone}" role="status">
    <span class="ecco-sl__i"><b>${COPY.status.intelligence}</b> ${s.intelligence}</span>
    <span class="ecco-sl__i"><b>${COPY.status.qualityLabel}</b> ${s.quality}</span>
    <span class="ecco-sl__i" data-stale="${s.stale ? "true" : "false"}">${s.updated}</span>
  </p>`;
}

export function adviceBarEl(): TemplateResult {
  return html`<div class="ecco-advice-bar" role="note">${ico("eye")}<p>${COPY.adviceBar}</p></div>`;
}

export function geekEl(g: GeekModel): TemplateResult {
  const row = (k: string, v: string | null): TemplateResult => html`<div class="ecco-kv"><span class="ecco-kv__k">${k}</span><span class="ecco-kv__v ecco-mono">${v ?? "--"}</span></div>`;
  return html`<section class="ecco-geek" aria-label="${GEEK.label}">
    <p class="ecco-banner ecco-banner--note">${GEEK.banner}</p>
    ${row(GEEK.status, g.status)}${row(GEEK.generated, g.generated)}${row(GEEK.valid, g.valid)}
    ${row(GEEK.withheld, g.withheld || GEEK.withheldNo)}${row(GEEK.pause, g.pause)}${row(GEEK.watchdog, g.watchdog)}${row(GEEK.integration, g.integration)}
    <p class="ecco-eyebrow">${GEEK.confidenceItems}</p>
    ${g.items.map((i) => html`<div class="ecco-kv"><span class="ecco-kv__k ecco-mono">${i.key}</span><span class="ecco-kv__v">${i.status ?? "--"}, ${i.confidence ?? GEEK.notRated}${i.blockers.length ? `, ${GEEK.blockersWord}: ${i.blockers.join(" ")}` : ""}</span></div>`)}
    <details class="ecco-details"><summary><span>${GEEK.ids}</span>${ico("chevron")}</summary><div class="ecco-details__body">${g.ids.map((id) => html`<div class="ecco-mono">${id}</div>`)}</div></details>
  </section>`;
}

// ---- the whole card --------------------------------------------------------------------------------------------------------------------

export function renderCard(m: StrategyModel, cfg: StrategyConfig, onNavigate: (e: Event) => void): TemplateResult {
  const flat = cfg.surface === "flat";
  const sprites = unsafeHTML(sprite(["eye", "chevron"]));
  const wrapOpen = (inner: TemplateResult): TemplateResult =>
    flat
      ? html`<ha-card class="ecco-card ecco-scope">${sprites}${inner}</ha-card>`
      : html`<div class="ecco-bare ecco-scope">${sprites}${inner}</div>`;
  if (!m.ready || !m.today || !m.tomorrow) {
    return wrapOpen(html`<div class="ecco-root"><p class="ecco-caption ecco-notice" role="status">${m.notice ?? COPY.notes.noClock}</p></div>`);
  }
  const head = cfg.view === "both" || cfg.mode === "geek" ? html`<div class="ecco-card__head"><div><div class="ecco-wordmark"><span class="ecco-wordmark__e">E</span>CCO</div><h2 class="ecco-title">${COPY.name}</h2></div></div>` : nothing;
  const status = cfg.status_line ? statusLineEl(m.status) : nothing;
  const bar = cfg.advice_bar ? adviceBarEl() : nothing;
  const geek = cfg.mode === "geek" ? geekEl(m.geek) : nothing;
  let body: TemplateResult;
  if (cfg.view === "tomorrow-dock") body = compactEl(m.tomorrow, m.tomorrow.dock, cfg, onNavigate);
  else if (cfg.view === "tonight") body = tonightEl(buildTonight(m), cfg);
  else if (cfg.view === "solar") body = html`${adviceBarEl()}${panelEl(m.panel, cfg)}`; // advice only: the one sentence, once
  else if (cfg.view === "morning" || cfg.view === "road") body = panelEl(m.panel, cfg);
  else if (cfg.view === "today") body = dayEl(m.today, cfg);
  else if (cfg.view === "tomorrow") body = dayEl(m.tomorrow, cfg);
  else body = html`<div class="ecco-days">${dayEl(m.today, cfg)}${dayEl(m.tomorrow, cfg)}</div>`;
  return wrapOpen(html`<div class="ecco-root" data-view="${cfg.view}">${head}${status}${bar}${body}${geek}</div>`);
}
