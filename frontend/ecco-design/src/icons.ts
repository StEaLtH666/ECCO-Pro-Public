// Icon sprite (UI_SPEC 2.6, design system section 8). Inline SVG only: 24 x 24 grid, stroke only (the stylesheet's `.ecco-icon` sets
// fill none, stroke currentColor, width --ecco-stroke, round caps and joins), no icon font, no ha-icon, no CDN.
//
// A `<use>` pointing into the same shadow root works; a sprite in the page document does not reach into a shadow root, so every card
// renders its OWN symbol block, holding only the icons it uses (a few hundred bytes each):
//   html`${unsafeHTML(sprite(["sun", "home", "battery"]))}  ...  ${unsafeHTML(icon("sun"))}`
//
// The first 32 are the design system's table (the first 15 of them are the Real House card's own, scene/icons.ts). The last eight
// (cloud, sliders, play, pause, menu, plus, minus, back) are named by UI_SPEC 2.6 without path data; lane D drew them on the same grid
// and weight (recorded as a deviation in the lane handover).
export const ICON_PATHS = {
  sun: "M12 7.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9zM12 2v2.2M12 19.8V22M2 12h2.2M19.8 12H22M4.9 4.9l1.6 1.6M17.5 17.5l1.6 1.6M4.9 19.1l1.6-1.6M17.5 6.5l1.6-1.6",
  pylon: "M9 22l3-19 3 19M6 22h12M7.2 9h9.6M8.4 14.5h7.2M4 9l3.2 3.5M20 9l-3.2 3.5M5 14.5l3.4 3M19 14.5l-3.4 3",
  home: "M3.5 11.5L12 4l8.5 7.5M6 10v10h12V10M10 20v-5h4v5",
  battery: "M7 5.5h10a1.5 1.5 0 0 1 1.5 1.5v13A1.5 1.5 0 0 1 17 21.5H7A1.5 1.5 0 0 1 5.5 20V7A1.5 1.5 0 0 1 7 5.5zM9.5 2.5h5M8.5 13.5h7v5h-7z",
  clock: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7v5l3.5 2",
  plug: "M9 3v5M15 3v5M6 8h12v4a6 6 0 0 1-12 0V8zM12 18v3",
  target: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9zM12 11a1 1 0 1 0 0 2 1 1 0 0 0 0-2z",
  leaf: "M5 19C6 11 11 5 20 4c0 9-5 15-13 15M5 19l7-7",
  swap: "M4 8h13l-3-3M20 16H7l3 3",
  heart: "M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.5A4 4 0 0 1 19 10c0 5.5-7 10-7 10z",
  chevron: "M9 6l6 6-6 6",
  forecast: "M12 6.5a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v1.6M4.9 4.9l1.2 1.2M19.1 4.9l-1.2 1.2M2 10.5h1.6M20.4 10.5H22M3 19h18M6 22h12",
  inverter: "M4 5h16v14H4zM8 9h8M8 13h5M16 15.5h.01",
  alert: "M12 3l10 18H2L12 3zM12 10v5M12 18v.5",
  moon: "M20 14.5A8.5 8.5 0 0 1 9.5 4 8.5 8.5 0 1 0 20 14.5z",
  shield: "M12 3l7 3v5c0 4.6-3 8-7 10-4-2-7-5.4-7-10V6l7-3z",
  shieldcheck: "M12 3l7 3v5c0 4.6-3 8-7 10-4-2-7-5.4-7-10V6l7-3zM9 12l2 2 4-4",
  bolt: "M13 2.5L5 13.5h6.5L10.5 21.5 19 10.5h-6.5L13 2.5z",
  calendar: "M5 5.5h14a1 1 0 0 1 1 1V19a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6.5a1 1 0 0 1 1-1zM4 10h16M8 3.5v4M16 3.5v4",
  info: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 11v5.5M12 7.6v.01",
  check: "M5 12.5l4.5 4.5L19 7.5",
  stop: "M8.3 3h7.4L21 8.3v7.4L15.7 21H8.3L3 15.7V8.3L8.3 3zM9.5 9.5h5v5h-5z",
  gauge: "M3.5 16a8.5 8.5 0 1 1 17 0M12 16l4-5M12 14.8a1.2 1.2 0 1 0 0 2.4 1.2 1.2 0 0 0 0-2.4z",
  sparkle: "M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3zM19 15.5l.7 1.8 1.8.7-1.8.7-.7 1.8-.7-1.8-1.8-.7 1.8-.7.7-1.8z",
  chart: "M4 4v16h16M7.5 15l3.5-4.5 3 2.5 4.5-6",
  lock: "M6 11h12v9H6zM8.5 11V8a3.5 3.5 0 0 1 7 0v3M12 14.5v2.5",
  undo: "M9 6L4 11l5 5M4 11h9a6 6 0 0 1 6 6v1",
  bell: "M6 17v-6a6 6 0 0 1 12 0v6l1.5 2h-15L6 17zM10 21h4",
  eye: "M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12zM12 9.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z",
  arrowin: "M12 4v12M7 11l5 5 5-5M5 20h14",
  arrowout: "M12 20V8M7 13l5-5 5 5M5 4h14",
  close: "M6 6l12 12M18 6L6 18",
  // drawn by lane D (UI_SPEC 2.6 names them without path data): cloud, sliders, play, pause (concept C); menu, plus, minus, back (concept A)
  cloud: "M7.5 18.5a4.5 4.5 0 0 1-.6-8.96 6 6 0 0 1 11.3 1.7 3.6 3.6 0 0 1-.6 7.26H7.5z",
  sliders: "M4 7h8M16 7h4M4 17h4M12 17h8M14 4.5v5M10 14.5v5",
  play: "M8 5.5v13l11-6.5L8 5.5z",
  pause: "M8.5 5.5v13M15.5 5.5v13",
  menu: "M4 7h16M4 12h16M4 17h16",
  plus: "M12 5v14M5 12h14",
  minus: "M5 12h14",
  back: "M19 12H6M11 6l-6 6 6 6",
} as const;

export type IconName = keyof typeof ICON_PATHS;

export const ICON_NAMES = Object.freeze(Object.keys(ICON_PATHS)) as readonly IconName[];

export const isIconName = (n: unknown): n is IconName => typeof n === "string" && Object.prototype.hasOwnProperty.call(ICON_PATHS, n);

/** The symbol id of an icon inside a card's own sprite. */
export const iconId = (name: IconName): string => `i-${name}`;

/**
 * One hidden `<svg>` holding a `<symbol>` per requested icon, in the order given, duplicates dropped. An unknown name throws a
 * RangeError: it is a coding error that a test must find, never a silently missing glyph.
 */
export function sprite(names: readonly IconName[]): string {
  const seen = new Set<string>();
  let body = "";
  for (const n of names) {
    if (!isIconName(n)) throw new RangeError(`unknown icon name: ${String(n)}`);
    if (seen.has(n)) continue;
    seen.add(n);
    body += `<symbol id="${iconId(n)}" viewBox="0 0 24 24"><path d="${ICON_PATHS[n]}"/></symbol>`;
  }
  return `<svg class="ecco-sprite" width="0" height="0" aria-hidden="true" focusable="false" style="position:absolute">${body}</svg>`;
}

export interface IconOptions {
  size?: "sm" | "lg";
  /** Extra class names (plain tokens only). */
  cls?: string;
}

/** `<svg class="ecco-icon"><use href="#i-sun"/></svg>`, decorative (the word next to it carries the meaning). */
export function icon(name: IconName, opts: IconOptions = {}): string {
  if (!isIconName(name)) throw new RangeError(`unknown icon name: ${String(name)}`);
  const cls = ["ecco-icon", opts.size ? `ecco-icon--${opts.size}` : "", opts.cls && /^[A-Za-z0-9_ -]+$/.test(opts.cls) ? opts.cls : ""].filter(Boolean).join(" ");
  return `<svg class="${cls}" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="#${iconId(name)}"/></svg>`;
}
