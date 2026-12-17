// The phone fold: ONE small helper behind the four panels that fold on a phone (the owner's final dashboard decision of 16 Dec 2026: the guarded TOU editor, the Exporting start
// panel, the Gentle WHY panel, and the weather card with the forecast dampening tile). One implementation, one look, one set of tests; the cards that own a panel use it, and the
// read-only Fold card (frontend/ecco-fold-card, which can never hide a control) is NOT touched by it.
//
// What it decides (pure; the card passes its environment in):
//   plain   the card is not opted in (`phone_fold`), or its width is not known or is 600 px or more: the panel is drawn exactly as it always was (no heading, no wrapper)
//   folded  a phone and nothing holds the panel open: one heading button (56 px) with plain words and ONE live status line; the body is not drawn
//   open    a phone, nothing holds it open, and the person tapped the heading: heading and body
//   held    a phone and the panel's own rule says it must stay open (an edit not saved, a session starting or running, a protective hold, a stale forecast ...): the body is drawn
//           whatever the person tapped before and whatever the width; the heading stays (so the page does not jump) but a tap does nothing
// The panel's own forced-open rule belongs to the panel (its card computes `forced` from the entities the panel already reads, and an unknown or unavailable state is forced:
// fail safe). The person's choice is kept for the page view only: this module stores nothing, the card holds one boolean in its element.
//
// Markup: a heading BUTTON with aria-expanded and aria-controls (Enter and Space are the button's own), a visible focus ring, at least 56 px high; the body is a labelled region
// (hidden and EMPTY while folded, so nothing in it is reachable by keyboard or read by a screen reader). The same markup is made as a string (cards that write innerHTML) and as a
// template (cards that render with Lit: the card passes its own `html` tag, so this package keeps no dependency).
import { esc } from "./text.ts";

/** A card narrower than this (its own width, CSS px, on a page that is itself narrower than this) is a phone card. One constant for every panel. */
export const PHONE_FOLD_BELOW_PX = 600;
/** The height of the heading button: a finger target well above the 48 px floor of touch widths. */
export const PHONE_FOLD_HEAD_PX = 56;

export type FoldMode = "plain" | "folded" | "open" | "held";

/** A card of this width is a phone card. An unknown, zero or unusable width is NOT a phone: the card is drawn as before (nothing is hidden on a guess). */
export function isPhoneWidth(widthPx: unknown): boolean {
  return typeof widthPx === "number" && Number.isFinite(widthPx) && widthPx > 0 && widthPx < PHONE_FOLD_BELOW_PX;
}

/**
 * The width that decides "phone" for one card: the card's OWN width, unless the page itself is 600 px or wider. A card can never be wider than its page, so on a phone the two agree; but
 * a card in a narrow column or dock of a wide page (the Exporting card in the scene shell's dock is 400 to 500 px wide on a tablet and on a desktop) is NOT on a phone and keeps the
 * layout it always had. An unknown card width is unknown (null); an unknown or unusable page width leaves the card's own width to decide.
 */
export function foldWidth(ownPx: number | null | undefined, pagePx: number | null | undefined): number | null {
  const own = typeof ownPx === "number" && Number.isFinite(ownPx) && ownPx > 0 ? ownPx : null;
  if (own === null) return null;
  const page = typeof pagePx === "number" && Number.isFinite(pagePx) && pagePx > 0 ? pagePx : null;
  return page !== null && page >= PHONE_FOLD_BELOW_PX ? Math.max(own, page) : own;
}

/** What a card exposes for its width (a DOM element does): its own width, and through its owner document the page's window width. Nothing here reaches outside the element. */
export interface WidthSource {
  clientWidth?: number;
  ownerDocument?: { defaultView?: { innerWidth?: number } | null } | null;
}

/** The deciding width of a card, from the element itself (its own width and the page's): null when the card cannot be measured. */
export function measureFoldWidth(el: WidthSource): number | null {
  const own = typeof el.clientWidth === "number" ? el.clientWidth : null;
  const view = el.ownerDocument?.defaultView ?? null;
  const page = view !== null && typeof view.innerWidth === "number" ? view.innerWidth : null;
  return foldWidth(own, page);
}

export interface FoldDecision {
  /** The card's `phone_fold` option: the fold is opt-in per card instance (default off), so an existing dashboard is drawn exactly as before. */
  enabled: boolean;
  /** The card's own width in CSS px, or null when it cannot be measured yet. */
  widthPx: number | null | undefined;
  /** The panel's own rule: true while it must stay open (an unknown or unavailable state is true). */
  forced: boolean;
  /** The person's tap for this page view: true opened, false closed, null none yet. */
  userOpen: boolean | null;
}

export function foldMode(d: FoldDecision): FoldMode {
  if (d.enabled !== true || !isPhoneWidth(d.widthPx)) return "plain";
  if (d.forced) return "held";
  return d.userOpen === true ? "open" : "folded";
}

/** What a tap on the heading does to the person's choice: folded to open, open to folded; a held or plain panel ignores it. */
export function afterTap(userOpen: boolean | null, mode: FoldMode): boolean | null {
  if (mode === "folded") return true;
  if (mode === "open") return false;
  return userOpen;
}

export interface FoldHead {
  /** Lower-case letters, digits and hyphens: it makes the element ids (ecco-pfold-<id>-head and -body). */
  id: string;
  mode: Exclude<FoldMode, "plain">;
  /** The heading, plain words. */
  title: string;
  /** Plain words saying what is inside. */
  hint: string;
  /** ONE line, live, drawn only from entities the panel already reads. Shown while folded and while held (where it says why); hidden once the person opened the panel. */
  status: string;
}

export const headId = (id: string): string => `ecco-pfold-${id}-head`;
export const bodyId = (id: string): string => `ecco-pfold-${id}-body`;

/** True when the status line is drawn in this mode. */
export const showsStatus = (mode: Exclude<FoldMode, "plain">): boolean => mode !== "open";

const one = (s: string): string => String(s).replace(/\s+/g, " ").trim();

/** The heading alone, as a string: for a card that writes its heading and its body as two separate regions (the body keeps the ids and attributes of `foldBodyAttrs`). */
export function foldHeadHtml(h: FoldHead): string {
  const folded = h.mode === "folded";
  const status = showsStatus(h.mode) && one(h.status) !== "" ? `<span class="ecco-pfold__status" data-pfold-status title="${esc(one(h.status))}">${esc(one(h.status))}</span>` : "";
  return `<div class="ecco-pfold__head"><button type="button" class="ecco-pfold__btn" id="${headId(h.id)}" aria-expanded="${folded ? "false" : "true"}" aria-controls="${bodyId(h.id)}" aria-disabled="${h.mode === "held" ? "true" : "false"}" data-pfold-toggle>`
    + `<span class="ecco-pfold__text"><span class="ecco-pfold__title">${esc(one(h.title))}</span><span class="ecco-pfold__hint">${esc(one(h.hint))}</span>${status}</span>`
    + `<span class="ecco-pfold__chev" aria-hidden="true"></span></button></div>`;
}

/** What `writeHead` needs of the region that holds the heading: DOM members only, so a test passes a plain object. */
export interface HeadRegion {
  innerHTML: string;
  firstElementChild?: { firstElementChild?: { focus?: (o?: unknown) => void } | null } | null;
  getRootNode?: () => { activeElement?: unknown } | null;
}

/**
 * Writes the heading markup into its region and keeps the keyboard where it was: the heading button is replaced by the write (its status text and aria-expanded change), so a person who pressed
 * Enter or Space on it would otherwise lose the focus and could not press again to fold the panel. When the old button had the focus, the new one gets it.
 */
export function writeHead(region: HeadRegion, html: string): void {
  const old = region.firstElementChild?.firstElementChild ?? null;
  const root = typeof region.getRootNode === "function" ? region.getRootNode() : null;
  const hadFocus = old !== null && root !== null && root.activeElement === old;
  region.innerHTML = html;
  // (written without the optional-call form: the TOU card's authority pins refuse it anywhere in its bundle)
  const next = region.firstElementChild?.firstElementChild ?? null;
  if (hadFocus && next !== null && typeof next.focus === "function") next.focus({ preventScroll: true });
}

/** The attributes of the body region, for a card that sets them itself: the id the heading controls, the label, the mode, and `hidden` while folded (null: the attribute is absent). */
export function foldBodyAttrs(h: FoldHead): Record<string, string | null> {
  return { id: bodyId(h.id), role: "region", "aria-labelledby": headId(h.id), "data-pfold-mode": h.mode, hidden: h.mode === "folded" ? "" : null };
}

/** The heading and the body region as a string (cards that write innerHTML). `bodyHtml` is drawn only when the panel is not folded; every value is escaped here, the body is the card's own markup. */
export function foldHtml(h: FoldHead, bodyHtml: string): string {
  const folded = h.mode === "folded";
  return `<div class="ecco-pfold" data-pfold="${esc(h.id)}" data-pfold-mode="${h.mode}">${foldHeadHtml(h)}`
    + `<div class="ecco-pfold__body" id="${bodyId(h.id)}" role="region" aria-labelledby="${headId(h.id)}"${folded ? " hidden" : ""}>${folded ? "" : bodyHtml}</div></div>`;
}

/** A tagged-template function (Lit's `html`): the card passes its own, so this package imports nothing. */
export type TagFn<T> = (strings: TemplateStringsArray, ...values: unknown[]) => T;

/**
 * The same markup as a template (cards that render with Lit): `body` is the card's own template, drawn only when the panel is not folded; `nothing` is Lit's `nothing`;
 * `onToggle` is bound to the heading button (the card ignores it while held). Every attribute is always present, so the DOM keeps its shape and a focused heading keeps its focus.
 */
export function foldTpl<T>(html: TagFn<T>, nothing: unknown, h: FoldHead, body: unknown, onToggle: () => void): T {
  const folded = h.mode === "folded";
  const status = showsStatus(h.mode) ? one(h.status) : "";
  return html`<div class="ecco-pfold" data-pfold=${h.id} data-pfold-mode=${h.mode}>
    <div class="ecco-pfold__head"><button type="button" class="ecco-pfold__btn" id=${headId(h.id)} aria-expanded=${folded ? "false" : "true"} aria-controls=${bodyId(h.id)} aria-disabled=${h.mode === "held" ? "true" : "false"} data-pfold-toggle @click=${onToggle}><span class="ecco-pfold__text"><span class="ecco-pfold__title">${one(h.title)}</span><span class="ecco-pfold__hint">${one(h.hint)}</span>${status === "" ? nothing : html`<span class="ecco-pfold__status" data-pfold-status title=${status}>${status}</span>`}</span><span class="ecco-pfold__chev" aria-hidden="true"></span></button></div>
    <div class="ecco-pfold__body" id=${bodyId(h.id)} role="region" aria-labelledby=${headId(h.id)} ?hidden=${folded}>${folded ? nothing : body}</div></div>`;
}

/**
 * The look, on the design tokens only (no raw colour, no Home Assistant variable): a card with another style system (the TOU card) defines the five tokens it reads on its own host.
 * Tokens read: --ecco-text, --ecco-text-2, --ecco-tile, --ecco-border-strong, --ecco-focus, --ecco-r-field.
 */
export const PHONE_FOLD_CSS = `
.ecco-pfold { display: block; min-width: 0; }
.ecco-pfold__head { margin: 0; }
.ecco-pfold__btn { display: flex; align-items: center; gap: 12px; box-sizing: border-box; width: 100%; min-height: ${PHONE_FOLD_HEAD_PX}px; margin: 0; padding: 8px 14px; text-align: left; font: inherit; color: var(--ecco-text); background: var(--ecco-tile); border: 1px solid var(--ecco-border-strong); border-radius: var(--ecco-r-field); cursor: pointer; -webkit-tap-highlight-color: transparent; }
.ecco-pfold__btn:focus-visible { outline: 3px solid var(--ecco-focus); outline-offset: 2px; }
.ecco-pfold__btn[aria-disabled="true"] { cursor: default; }
.ecco-pfold__text { display: grid; gap: 2px; flex: 1 1 auto; min-width: 0; }
.ecco-pfold__title { font-size: 16px; font-weight: 600; line-height: 1.25; overflow-wrap: anywhere; }
.ecco-pfold__hint { font-size: 13px; line-height: 1.3; color: var(--ecco-text-2); overflow-wrap: anywhere; }
.ecco-pfold__status { display: block; min-width: 0; overflow: hidden; white-space: nowrap; text-overflow: ellipsis; font-size: 13px; font-weight: 600; line-height: 1.3; color: var(--ecco-text); }
.ecco-pfold__chev { flex: none; width: 9px; height: 9px; margin: 0 4px 3px 0; border-right: 2px solid currentColor; border-bottom: 2px solid currentColor; transform: rotate(45deg); transition: transform 160ms ease; }
.ecco-pfold__btn[aria-expanded="true"] .ecco-pfold__chev { margin: 3px 4px 0 0; transform: rotate(-135deg); }
.ecco-pfold__btn[aria-disabled="true"] .ecco-pfold__chev { display: none; }
.ecco-pfold__body { margin-top: 12px; min-width: 0; }
.ecco-pfold__body[hidden] { display: none; }
@media (prefers-reduced-motion: reduce) { .ecco-pfold__chev { transition: none; } }
`;
