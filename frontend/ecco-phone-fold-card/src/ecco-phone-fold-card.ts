// ECCO Phone Fold card (HA7, the owner's final dashboard decision of 16 Dec 2026): hosts the weather card and the forecast dampening tile of the Intelligence view and folds them behind one heading on
// a phone (the card's own width under 600 px). At 600 px and above it draws the hosted cards one under the other, with no heading and no chrome, as the two cards stood side by side before.
//
// READ-ONLY: the card calls no service and stores nothing (the person's tap lives in this element for the page view only). It reads the weather entity, the dampening factor and the other entities its
// hosted cards show (HA8, VH3-04: the `tiles` of its configuration) to say whether the forecast can be trusted, and hands the Home Assistant object to the cards it hosts, as the Fold card does. It is NOT the read-only Fold card (frontend/ecco-fold-card), which refuses
// to host an ECCO card and is left exactly as it is: this card hosts only what the dashboard names, and it holds the panel OPEN while the forecast is unavailable, stale or untrusted (model.ts).
import { ECCO_TOKENS_CSS } from "../../ecco-design/src/ecco-design.css.ts";
import { PHONE_FOLD_BELOW_PX, PHONE_FOLD_CSS, afterTap, foldBodyAttrs, foldHeadHtml, foldMode, measureFoldWidth, writeHead } from "../../ecco-design/src/phonefold.ts";
import type { FoldMode } from "../../ecco-design/src/phonefold.ts";
import { applyTheme } from "../../ecco-design/src/theme.ts";
import { TAG, VERSION, WORDS, childConfig, forecastFold, normaliseConfig } from "./model.ts";
import type { Config, HostedCard, StatesLike } from "./model.ts";

export { TAG, VERSION };
/** How long a hosted custom card may take to register before the panel says it is not installed. */
export const REGISTER_WAIT_MS = 3000;

const STYLE = `${ECCO_TOKENS_CSS}
:host { display: block; }
.kids { display: grid; gap: var(--row-gap, 8px); min-width: 0; }
.kids[hidden] { display: none; }
.kid { min-width: 0; }
.kid[hidden] { display: none; }
.miss { margin: 0; padding: 8px 12px; color: var(--ecco-text-2); font-size: 13px; }
${PHONE_FOLD_CSS}`;

/** What the card needs of the browser: injected in tests. */
export interface Env {
  loadCardHelpers?: () => Promise<{ createCardElement: (cfg: HostedCard) => Promise<HTMLElement> | HTMLElement }>;
  isDefined: (tag: string) => boolean;
  whenDefined: (tag: string) => Promise<unknown>;
  createElement: (tag: string) => HTMLElement & { setConfig?: (c: unknown) => void };
  delay: (ms: number) => Promise<string>;
}

export function browserEnv(): Env {
  const w = typeof window !== "undefined" ? (window as unknown as { loadCardHelpers?: () => Promise<{ createCardElement: (cfg: HostedCard) => Promise<HTMLElement> | HTMLElement }> }) : {};
  return {
    loadCardHelpers: typeof w.loadCardHelpers === "function" ? () => (w.loadCardHelpers as NonNullable<typeof w.loadCardHelpers>)() : undefined,
    isDefined: (tag) => customElements.get(tag) !== undefined,
    whenDefined: (tag) => customElements.whenDefined(tag),
    createElement: (tag) => document.createElement(tag) as HTMLElement & { setConfig?: (c: unknown) => void },
    delay: (ms) => new Promise((r) => setTimeout(() => r("timeout"), ms)),
  };
}

const tagOf = (cfg: HostedCard): string => (cfg.type.startsWith("custom:") ? cfg.type.slice(7) : `hui-${cfg.type}-card`);

type Made = { kind: "element"; element: HTMLElement } | { kind: "placeholder"; reason: "not-installed" | "not-built" };

/** Creates one hosted card through Home Assistant's own helper (else the registered element); never throws. */
export async function createChild(cfg: HostedCard, env: Env): Promise<Made> {
  const config = childConfig(cfg);
  const tag = tagOf(cfg);
  try {
    if (cfg.type.startsWith("custom:") && !env.isDefined(tag)) {
      await Promise.race([env.whenDefined(tag).then(() => "defined"), env.delay(REGISTER_WAIT_MS)]);
      if (!env.isDefined(tag)) return { kind: "placeholder", reason: "not-installed" };
    }
    if (env.loadCardHelpers) {
      const helpers = await env.loadCardHelpers();
      const el = await helpers.createCardElement(config);
      if (!el || el.localName === "hui-error-card") return { kind: "placeholder", reason: "not-built" };
      return { kind: "element", element: el };
    }
    const el = env.createElement(tag);
    if (typeof el.setConfig === "function") el.setConfig(config);
    return { kind: "element", element: el };
  } catch {
    return { kind: "placeholder", reason: "not-built" };
  }
}

interface RegionLike {
  innerHTML: string;
  hidden?: boolean;
  firstElementChild?: { firstElementChild?: { focus?: (o?: unknown) => void } | null } | null;
  getRootNode?: () => { activeElement?: unknown } | null;
  setAttribute(name: string, value: string): void;
  removeAttribute(name: string): void;
  appendChild(node: unknown): unknown;
}
interface RootLike {
  innerHTML: string;
  querySelector(selector: string): RegionLike | null;
  addEventListener(type: string, listener: (ev: Event) => void): void;
}
interface Kid {
  cfg: HostedCard;
  wrap: unknown;
  made: Made | null;
}

const Base = (typeof HTMLElement !== "undefined" ? HTMLElement : class {}) as typeof HTMLElement;

export class EccoPhoneFoldCard extends Base {
  /** The clock the card reads for the weather entity's age; a test replaces it. */
  now: () => number = () => Date.now();
  private _config: Config | null = null;
  private _hass: { states?: unknown; themes?: { darkMode?: boolean } | null } | null = null;
  private _root: RootLike | null = null;
  private _env: Env | null = null;
  private _wired = false;
  private _width: number | null = null;
  private _resizeWatch: { disconnect(): void } | null = null;
  /** The person's tap on the heading, for this page view only (no storage, no entity, no helper, no call). */
  private _user: boolean | null = null;
  private _mode: FoldMode = "plain";
  private _kids: Kid[] = [];
  private _started = false;
  private _shown = "";
  /** The card's own width in CSS px, or null when it cannot be measured. Under 600 px the weather card and the dampening tile fold. */
  widthPx: () => number | null = () => this._width;

  static getStubConfig(): Record<string, unknown> {
    return { weather: "weather.forecast_home", dampening: "sensor.ecco_intent_pv_dampening", cards: [{ type: "markdown", content: "A display tile." }] };
  }

  setConfig(raw: unknown): void {
    this._config = normaliseConfig(raw);
    this._kids = this._config.cards.map((cfg) => ({ cfg, wrap: null, made: null }));
    this._started = false;
    this._shown = "";
    this._build();
    this._render();
  }

  set hass(h: unknown) {
    this._hass = h !== null && typeof h === "object" ? (h as { states?: unknown; themes?: { darkMode?: boolean } | null }) : null;
    this._look();
    for (const k of this._kids) this._push(k);
    this._render();
  }

  getCardSize(): number {
    return this._mode === "folded" ? 1 : 6;
  }

  getGridOptions(): { columns: "full"; rows: "auto" } {
    return { columns: "full", rows: "auto" };
  }

  connectedCallback(): void {
    this._ensureRoot();
    if (this._resizeWatch === null && typeof ResizeObserver !== "undefined") {
      const watch = new ResizeObserver(() => this._measure());
      watch.observe(this);
      this._resizeWatch = watch;
    }
    this._measure();
  }

  disconnectedCallback(): void {
    this._resizeWatch?.disconnect();
    this._resizeWatch = null;
  }

  private _ensureRoot(): RootLike | null {
    if (this._root) return this._root;
    const host = this as unknown as { shadowRoot: RootLike | null; attachShadow?: (i: { mode: string }) => RootLike };
    this._root = host.shadowRoot ?? (typeof host.attachShadow === "function" ? host.attachShadow({ mode: "open" }) : null);
    if (!this._env) this._env = browserEnv();
    return this._root;
  }

  /** Test seam: the environment (the card helper, the registry) the hosted cards are made with. */
  useEnv(env: Env): void {
    this._env = env;
  }

  private _build(): void {
    const root = this._ensureRoot();
    if (!root || !this._config) return;
    root.innerHTML = `<style>${STYLE}</style><div data-region="fold"></div><div class="kids" data-region="kids"></div>`;
    if (!this._wired) {
      root.addEventListener("click", (ev) => this._onClick(ev));
      this._wired = true;
    }
  }

  private _region(name: string): RegionLike | null {
    return this._root ? this._root.querySelector(`[data-region="${name}"]`) : null;
  }

  private _look(): void {
    if (!this._config || typeof (this as unknown as { setAttribute?: unknown }).setAttribute !== "function") return;
    applyTheme(this, this._hass, { theme: this._config.theme }, "flat");
  }

  /** Read the card's width (its own, on a page under 600 px); a redraw only when the card crosses the 600 px line (a rotation), never on every pixel. */
  private _measure(): void {
    const next = measureFoldWidth(this as unknown as Parameters<typeof measureFoldWidth>[0]); // the card's own width, on a page that is itself under 600 px
    const before = this._width !== null && this._width < PHONE_FOLD_BELOW_PX;
    const after = next !== null && next < PHONE_FOLD_BELOW_PX;
    this._width = next;
    if (before !== after) this._render();
  }

  private _onClick(ev: Event): void {
    const target = ev.target as unknown as { closest?: (selector: string) => unknown } | null;
    if (target && typeof target.closest === "function" && target.closest("[data-pfold-toggle]")) {
      this._user = afterTap(this._user, this._mode);
      this._render();
    }
  }

  /** The mode now: plain (no heading), folded, open or held. */
  private _decide(): { mode: FoldMode; status: string } {
    const cfg = this._config as Config;
    const states = (this._hass && typeof this._hass.states === "object" && this._hass.states !== null ? this._hass.states : {}) as StatesLike;
    const f = forecastFold(states, cfg, this.now());
    return { mode: foldMode({ enabled: true, widthPx: this.widthPx(), forced: f.forced, userOpen: this._user }), status: f.status };
  }

  private _render(): void {
    const cfg = this._config;
    // before the first hass nothing is known: draw nothing and make nothing (an empty state map would read as an unreadable forecast and make the hosted cards at once); hass arrives with the card
    if (!cfg || !this._root || !this._hass) return;
    const { mode, status } = this._decide();
    this._mode = mode;
    // the hosted cards are made the first time the panel is shown (a plain card at once), then kept alive: closing only hides them
    if (mode !== "folded") this._start();
    const head = mode === "plain" ? null : { id: "weather", mode, title: cfg.title, hint: cfg.contents, status };
    const fold = this._region("fold");
    const kids = this._region("kids");
    const html = head ? foldHeadHtml(head) : "";
    if (fold && this._shown !== html) {
      writeHead(fold, html);
      this._shown = html;
    }
    if (kids) {
      const attrs = head ? foldBodyAttrs(head) : { id: null, role: null, "aria-labelledby": null, "data-pfold-mode": null, hidden: null };
      for (const [name, value] of Object.entries(attrs)) {
        if (value === null) kids.removeAttribute(name);
        else kids.setAttribute(name, value);
      }
    }
  }

  private _doc(): { createElement(tag: string): HTMLElement } | null {
    const root = this._root as unknown as { ownerDocument?: { createElement(tag: string): HTMLElement } } | null;
    return (root && root.ownerDocument) || (typeof document !== "undefined" ? document : null);
  }

  private _start(): void {
    if (this._started || !this._env) return;
    const host = this._region("kids");
    const doc = this._doc();
    if (!host || !doc) return;
    this._started = true;
    for (const k of this._kids) {
      const wrap = doc.createElement("div");
      wrap.className = "kid";
      host.appendChild(wrap);
      k.wrap = wrap;
    }
    for (const k of this._kids) {
      void createChild(k.cfg, this._env).then((made) => {
        if (!this._kids.includes(k)) return; // a new setConfig dropped this tile: its late answer is ignored
        k.made = made;
        this._fill(k);
        if (made.kind === "placeholder" && made.reason === "not-installed") this._lateRegistration(k);
      });
    }
  }

  /**
   * HA8 (VH3-03): a hosted card whose bundle registers after the 3 s wait (a slow Home Assistant start or a slow mobile load) replaces its placeholder when its tag registers, in place: the same
   * handling as the Fold card (frontend/ecco-fold-card). It makes the card once through the same path (Home Assistant's helper, the card's configuration), puts it where the placeholder was and
   * hands it hass again (`_fill` does both). Nothing loops: it waits on the registry's own promise once per placeholder, a card that is still not buildable keeps its sentence, a tile that a new
   * setConfig dropped is ignored, and a tile that already holds a card is never given a second one (a dropped tile makes no card at all). It adds no listener.
   */
  private _lateRegistration(k: Kid): void {
    const env = this._env;
    if (!env) return;
    const placeholder = (): boolean => this._kids.includes(k) && k.made !== null && k.made.kind === "placeholder";
    void env.whenDefined(tagOf(k.cfg)).then(() => (placeholder() ? createChild(k.cfg, env) : null)).then((made) => {
      const wrap = k.wrap as (HTMLElement & { children?: ArrayLike<unknown>; removeChild?: (n: unknown) => unknown }) | null;
      if (made === null || !placeholder() || !wrap || made.kind !== "element") return;
      while (wrap.children && wrap.children.length > 0 && typeof wrap.removeChild === "function") wrap.removeChild(wrap.children[0]);
      k.made = made;
      this._fill(k);
    }, () => undefined);
  }

  private _fill(k: Kid): void {
    const wrap = k.wrap as HTMLElement | null;
    const doc = this._doc();
    if (!wrap || !k.made || !doc) return;
    if (k.made.kind === "element") {
      wrap.appendChild(k.made.element);
      this._push(k);
    } else {
      const p = doc.createElement("p");
      p.className = "miss";
      p.textContent = k.made.reason === "not-installed" ? WORDS.notInstalled : WORDS.notBuilt;
      wrap.appendChild(p);
    }
  }

  private _push(k: Kid): void {
    if (!this._hass || !k.made || k.made.kind !== "element") return;
    try {
      (k.made.element as unknown as { hass: unknown }).hass = this._hass;
    } catch {
      /* a card that rejects hass reports its own errors */
    }
  }
}

if (typeof customElements !== "undefined" && typeof HTMLElement !== "undefined") {
  if (!customElements.get(TAG)) customElements.define(TAG, EccoPhoneFoldCard);
  if (typeof window !== "undefined") {
    const w = window as unknown as { customCards?: Array<Record<string, unknown>> };
    w.customCards = w.customCards || [];
    if (!w.customCards.some((c) => c && c.type === TAG)) {
      w.customCards.push({ type: TAG, name: "ECCO Phone Fold", description: "Hosts the weather card and the forecast dampening tile and folds them behind one heading on a phone. Held open while the forecast cannot be trusted.", preview: false });
    }
  }
}
