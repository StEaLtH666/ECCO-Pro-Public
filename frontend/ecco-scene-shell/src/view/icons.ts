// Inline stroke icons (24 x 24, UI_SPEC 2.6): the Real House card's own paths plus the few the specification adds. One sprite per
// shadow root, only the icons the shell uses. No icon font, no ha-icon, no CDN.

import { html, svg, type TemplateResult } from "lit";
import { ICONS as REAL_HOUSE_ICONS } from "../../../ecco-flow-3d-card/src/scene/icons.ts";

export const EXTRA_ICONS = {
  bolt: "M13 2.5L5 13.5h6.5L10.5 21.5 19 10.5h-6.5L13 2.5z",
  shieldcheck: "M12 3l7 3v5c0 4.6-3 8-7 10-4-2-7-5.4-7-10V6l7-3zM9 12l2 2 4-4",
  gauge: "M3.5 16a8.5 8.5 0 1 1 17 0M12 16l4-5M12 14.8a1.2 1.2 0 1 0 0 2.4 1.2 1.2 0 0 0 0-2.4z",
  sparkle: "M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3zM19 15.5l.7 1.8 1.8.7-1.8.7-.7 1.8-.7-1.8-1.8-.7 1.8-.7.7-1.8z",
  chart: "M4 4v16h16M7.5 15l3.5-4.5 3 2.5 4.5-6",
} as const;

export const ICON_PATHS: Record<string, string> = { ...REAL_HOUSE_ICONS, ...EXTRA_ICONS };

/** The icons the shell draws (pins, protections, navigation). */
export const SHELL_ICONS = ["home", "sun", "battery", "pylon", "forecast", "bolt", "shieldcheck", "clock", "gauge", "swap", "sparkle", "chart", "heart", "chevron", "alert"] as const;

export function iconSprite(names: readonly string[] = SHELL_ICONS): TemplateResult {
  return html`<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false"><defs>${names.map(
    (n) => svg`<symbol id=${`i-${n}`} viewBox="0 0 24 24"><path d=${ICON_PATHS[n] ?? ""} fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"></path></symbol>`,
  )}</defs></svg>`;
}

export function icon(name: string, cls = "ecco-icon"): TemplateResult {
  return html`<svg class=${cls} width="22" height="22" aria-hidden="true" focusable="false"><use href=${`#i-${name}`}></use></svg>`;
}
