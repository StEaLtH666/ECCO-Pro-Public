// The shell's own blocks around the scene: the Today dock, the advice bar, the protections row, the navigation tiles and the
// placeholder dock. Templates only; every number and text arrives from the models and copy.ts.

import { html, nothing, type TemplateResult } from "lit";
import { COPY, fill } from "../copy.ts";
import type { NavTile } from "../model/nav.ts";
import type { ProtectionItem } from "../model/protections.ts";
import type { TodayVM } from "../model/today.ts";
import { icon } from "./icons.ts";

const TILE_CLASS = { solar: "ecco-a-solar", house: "ecco-a-house", import: "ecco-a-import", export: "ecco-a-export", battery: "ecco-a-battery" } as const;
const CHIP_CLASS = { ok: "ecco-t-ok", warn: "ecco-t-warn", info: "ecco-t-info", solar: "ecco-a-solar", neutral: "ecco-t-neutral" } as const;
const NAV_CLASS = { free: "ecco-a-free", gentle: "ecco-a-gentle", dump: "ecco-a-dump", import: "ecco-a-import", ok: "ecco-t-ok", warn: "ecco-t-warn", neutral: "ecco-t-neutral" } as const;
const PROTECT_CLASS = { ok: "ecco-t-ok", import: "ecco-a-import", warn: "ecco-t-warn", info: "ecco-t-info" } as const;

export function todayDock(t: TodayVM): TemplateResult {
  return html`<section class="ecco-dock ecco-a-solar ecco-shell__today" aria-label=${t.eyebrow}>
    <header class="ecco-dock__head"><span class="ecco-eyebrow">${t.eyebrow}</span>
      ${t.forecast ? html`<span class=${`ecco-chip ecco-chip--tone ${CHIP_CLASS[t.forecast.tone]}`}>${t.forecast.text}${t.forecast.kind ? html` <span class="ecco-kind">${t.forecast.kind}</span>` : nothing}</span>` : nothing}
    </header>
    ${t.tiles.length
      ? html`<div class="ecco-tiles">${t.tiles.map(
          (x) => html`<div class=${`ecco-tile ecco-tile--bar ${TILE_CLASS[x.tone]}`} data-tile=${x.key}>
            <div class="ecco-tile__body"><span class="ecco-tile__label">${x.label}</span>
              <span class="ecco-tile__value">${x.value === null ? COPY.pins.none : html`${x.value} <span class="ecco-unit">${x.unit}</span>`}</span>
              ${x.sub ? html`<span class="ecco-tile__sub">${x.sub}</span>` : html`<span class="ecco-tile__sub ecco-kind">${x.kind}</span>`}</div></div>`,
        )}</div>`
      : nothing}
    ${t.tariff ? html`<div class="ecco-shell__tariff"><span class=${`ecco-chip ecco-chip--tone ${CHIP_CLASS[t.tariff.tone]}`}>${t.tariff.text}</span></div>` : nothing}
  </section>`;
}

export function adviceBar(forecast: string | null = null): TemplateResult {
  return html`<div class="ecco-advice-bar ecco-a-gentle" data-advice>${icon("sparkle")}<p>${COPY.advice.sentence}${forecast ? html` <b data-advice-forecast>${forecast}.</b>` : nothing}</p></div>`;
}

export function placeholderDock(tag: string, reason: "not-installed" | "not-built"): TemplateResult {
  const text = fill(reason === "not-installed" ? COPY.placeholder.notInstalled : COPY.placeholder.notBuilt, { tag });
  return html`<section class="ecco-dock ecco-t-neutral ecco-shell__placeholder" data-placeholder=${tag} role="status"><p class="ecco-shell__placeholder-text">${text}</p></section>`;
}

export function protectionsRow(items: ProtectionItem[]): TemplateResult | typeof nothing {
  if (!items.length) return nothing;
  return html`<section class="ecco-dock ecco-protect-wrap ecco-shell__protect" aria-label=${COPY.protections.heading}>
    <p class="ecco-eyebrow ecco-shell__protect-h">${COPY.protections.heading}</p>
    <div class="ecco-protect">${items.map(
      (p) => html`<div class=${`ecco-protect__item ${PROTECT_CLASS[p.tone]}`} data-protect=${p.key}><span class="ecco-icon-badge ecco-icon-badge--tint">${icon(p.icon)}</span><p class="ecco-protect__text"><b>${p.title}</b>${p.text ? html` ${p.text}` : nothing}</p></div>`,
    )}</div>
  </section>`;
}

export function navTiles(tiles: NavTile[], go: (href: string, ev: Event) => void): TemplateResult {
  return html`<nav class="ecco-nav-tiles" aria-label=${COPY.nav.ariaLabel}>${tiles.map(
    (t) => html`<a class=${`ecco-nav-tile ${NAV_CLASS[t.accent]}`} href=${t.href} data-nav=${t.key} @click=${(ev: Event) => go(t.href, ev)}>
      <span class="ecco-icon-badge ecco-icon-badge--tint">${icon(t.icon)}</span>
      <span><span class="ecco-nav-tile__title">${t.title}</span><span class="ecco-nav-tile__line">${t.line}</span></span>
      ${icon("chevron", "ecco-icon ecco-icon--sm")}
    </a>`,
  )}</nav>`;
}
