// custom:ecco-charging-card: the master Charging card and the prominent Gentle Charging interface (UI_SPEC 3.3). One element, five views
// (tonight, gentle, master, settings, full). The element owns state and calls; the model (src/model) decides every number and sentence; the
// views (src/view) decide the look.
//
// What it can do to the system, and nothing else:
//   * the four Gentle helper writes (input_select / input_number / input_datetime), through the Gentle block's own closed list; the settings
//     view makes all four, every other view only the manual target and finish time;
//   * Skip tonight: the guarded override scripts of the plan package, for that one kind only;
//   * (phase 2) the calls of the Free Power slot, judged by the slot's own predicate.
// Every call passes `isAllowedCall` in `_send`, whoever built it; a call that does not is dropped and counted. The card has no button press,
// no switch, no END or RESTORE and no recovery control: STOP GRID CHARGING is the status strip's alone (one per screen), and this card only says
// where it is.
import { LitElement, css, html, nothing, unsafeCSS } from "lit";
import type { PropertyValues, TemplateResult } from "lit";
import { ECCO_COMPONENTS_CSS, ECCO_TOKENS_CSS } from "../../ecco-design/src/ecco-design.css.ts";
import { RenderGate } from "../../ecco-design/src/fingerprint.ts";
import { PHONE_FOLD_CSS, afterTap, foldMode, measureFoldWidth } from "../../ecco-design/src/phonefold.ts";
import { PerfSession, readPerfEnv } from "../../ecco-design/src/perf.ts";
import { PANEL_CSS } from "../../ecco-session-kit/src/view/parts.ts";
import { applyDensity, applyPerf, applyTheme } from "../../ecco-design/src/theme.ts";
import { DEFAULT_ADVICE_IDS } from "../../ecco-energy-actions-card/src/plan/adapter.ts";
import { GENTLE_IDS } from "../../ecco-energy-actions-card/src/plan/gentleAuto.ts";
import { HELPER_IDS } from "../../ecco-energy-actions-card/src/plan/helpers.ts";
import { PLAN_CONTROL_IDS } from "../../ecco-energy-actions-card/src/plan/planActions.ts";
import { validateConfig } from "./config.ts";
import { COPY } from "./copy.ts";
import type { CardConfig } from "./config.ts";
import { buildCardModel } from "./model/card.ts";
import type { CardModel } from "./model/card.ts";
import { isAllowedCall, manualSaveCalls } from "./model/controls.ts";
import type { CardView, SlotCall } from "./model/controls.ts";
import { resolveGentleIds } from "./model/ids.ts";
import type { StatesLike } from "./model/inputs.ts";
import { isKnownZone } from "./model/time.ts";
import { whyFold } from "./model/whyFold.ts";
import { showSlotEditor } from "./findSlotEditor.ts";
import type { NodeLike } from "./findSlotEditor.ts";
import { safely } from "./slot.ts";
import type { FreePowerSlot, SlotContext } from "./slot.ts";
import { fullView, gentleView, masterView, settingsView, tonightView } from "./view/views.ts";
import type { SheetState, ViewCtx, ViewHandlers } from "./view/views.ts";

interface HassLike {
  states: StatesLike;
  config?: { time_zone?: string };
  themes?: { darkMode?: boolean } | null;
  callService?: (domain: string, service: string, data?: Record<string, unknown>) => Promise<unknown> | void;
}

/** Every entity id inside a nested configuration block (the Free Power slot's blocks), for the render gate. */
function collectIds(block: unknown, into: string[]): void {
  if (typeof block === "string") {
    if (/^[a-z_]+\.[a-z0-9_]+$/.test(block)) into.push(block);
  } else if (typeof block === "object" && block !== null) for (const v of Object.values(block)) collectIds(v, into);
}

export const TAG = "ecco-charging-card";
export const TICK_MS = 30_000;

const CARD_SIZE: Readonly<Record<CardView, number>> = { tonight: 5, gentle: 8, master: 2, settings: 5, full: 12 };

export class EccoChargingCard extends LitElement {
  static properties = {
    _sheet: { state: true },
    _masterUser: { state: true },
    _tick: { state: true },
    // the scene shell sets data-scene-gauge="on" while IT draws the 270 degree gauge on the scene: the dock then draws none (UI_SPEC 3.3.1, 3.1.5)
    sceneGauge: { type: String, attribute: "data-scene-gauge" },
  };
  sceneGauge: string | null = null;

  /** A slot every new card picks up (phase 2: the session kit's Free Power panel registers itself here). */
  static defaultSlot: FreePowerSlot | (() => FreePowerSlot) | null = null;

  static styles = [
    unsafeCSS(ECCO_TOKENS_CSS),
    unsafeCSS(ECCO_COMPONENTS_CSS),
    PANEL_CSS, // the session kit's panel rules (the Free Power panel of the master view); inert in every other view
    unsafeCSS(PHONE_FOLD_CSS), // HA7: the shared phone fold (inert unless the card is opted in and is a phone card)
    css`
      :host { display: block; }
      .gentle-top { display: flex; flex-wrap: wrap; gap: var(--ecco-s-4); align-items: center; justify-content: center; margin-bottom: var(--ecco-s-3); }
      .gentle-top .ecco-gauge { --ecco-gauge-size: 220px; }
      @container (max-width: 459px) { .gentle-top .ecco-gauge { --ecco-gauge-size: 190px; } }
      .gentle-figures { flex: 1 1 260px; grid-template-columns: repeat(2, minmax(0, 1fr)); }
      @container (min-width: 380px) { .gentle-figures { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
      .gentle-top + .ecco-chips, .ecco-chips { margin: var(--ecco-s-2) 0; }
      .ecco-rail { margin: var(--ecco-s-3) 0; }
      .ecco-rail > .ecco-win { margin: 0; }
      .ecco-why, .ecco-meter, .ecco-metric[data-fig="cost"] { margin: var(--ecco-s-3) 0; }
      .ecco-metric[data-fig="cost"] { max-width: 260px; }
      .ecco-ctl { margin-top: var(--ecco-s-3); }
      .tonight-row { display: flex; align-items: center; gap: var(--ecco-s-4); margin-bottom: var(--ecco-s-2); }
      .tonight-fig { display: grid; gap: 2px; min-width: 0; }
      .tonight-value { font-size: clamp(30px, 9cqi, 40px); font-weight: var(--ecco-fw-num); letter-spacing: var(--ecco-ls-num); line-height: 1.1; font-variant-numeric: tabular-nums; }
      .tonight-fig.ecco-metric--na .tonight-value { font-size: clamp(20px, 6cqi, 28px); color: var(--ecco-state-unknown); overflow-wrap: anywhere; }
      .ecco-input { min-height: var(--ecco-tap); min-width: 88px; padding: 0 12px; border-radius: var(--ecco-r-field); border: 1px solid var(--ecco-border-strong); background: var(--ecco-tile); color: var(--ecco-text); font: inherit; }
      .ecco-master__slot:empty { display: none; }
      [data-view="settings"] .ecco-field { margin: 0 0 var(--ecco-s-4); }
      [data-view="settings"] .ecco-ctl__note { margin: 0 0 var(--ecco-s-3); }
      /* UI5: "In use now" - label left, value and its note right on a wide card; stacked on a narrow one */
      .ecco-inuse { margin: var(--ecco-s-3) 0; padding: var(--ecco-s-3) var(--ecco-s-4); border: 1px solid var(--ecco-hairline); border-radius: var(--ecco-r-field); }
      .ecco-inuse__head { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: var(--ecco-s-2); margin-bottom: var(--ecco-s-2); }
      .ecco-inuse__rows { display: grid; gap: var(--ecco-s-2); }
      .ecco-inuse__row { display: grid; grid-template-columns: minmax(0, 1fr); gap: 2px; padding-bottom: var(--ecco-s-2); border-bottom: 1px solid var(--ecco-hairline); }
      .ecco-inuse__row:last-child { border-bottom: 0; padding-bottom: 0; }
      .ecco-inuse__k { color: var(--ecco-text-2); font-size: var(--ecco-fs-sm); }
      .ecco-inuse__d { display: grid; gap: 2px; min-width: 0; overflow-wrap: anywhere; }
      .ecco-inuse__v { font-weight: var(--ecco-fw-num); }
      .ecco-inuse__row--na .ecco-inuse__v { color: var(--ecco-state-unknown); }
      .ecco-inuse__n { margin: 0; }
      .ecco-inuse__need { margin-top: var(--ecco-s-3); }
      .ecco-inuse__list { margin: 4px 0 0; padding-left: 1.2em; }
      @container (min-width: 460px) { .ecco-inuse__row { grid-template-columns: minmax(7.5em, 11em) minmax(0, 1fr); gap: var(--ecco-s-3); } }
      /* K1 (F2): on a wide dock (the Gentle page at the page width, 880 px and over) the facts sit in two columns, so that every fact stays visible without a page twice as tall as the scene */
      @container (min-width: 880px) {
        .ecco-inuse__rows { grid-template-columns: repeat(2, minmax(0, 1fr)); column-gap: var(--ecco-s-5); align-items: start; }
        .ecco-inuse__row:nth-last-child(2):nth-child(odd) { border-bottom: 0; padding-bottom: 0; }
      }
      /* UI5 (owner item 8): the Gentle settings in two columns on a wide card (mode and current left, your manual settings right), one column on a narrow one */
      [data-view="settings"] .settings-grid { display: grid; grid-template-columns: minmax(0, 1fr); gap: 0 var(--ecco-s-5); align-items: start; }
      @container (min-width: 640px) { [data-view="settings"] .settings-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
      [data-view="settings"] .ecco-manual > summary { min-height: var(--ecco-tap); display: flex; align-items: center; cursor: pointer; }
      [data-view="settings"] .ecco-manual { margin: 0 0 var(--ecco-s-4); }
      .ecco-why .ecco-details > summary { min-height: var(--ecco-tap); display: flex; align-items: center; cursor: pointer; }
      a.ecco-btn { text-decoration: none; }
      .ecco-gauge--grey .ecco-gauge__label { color: var(--ecco-text-2); }
      /* a grey or dim state tints the drawing only, never the words: no opacity on anything that carries text */
      .ecco-gauge[data-grey="1"] > svg, .ecco-ring[data-grey="1"] > svg { filter: grayscale(1); }
      .ecco-gauge[data-dim="1"] > svg, .ecco-ring[data-dim="1"] > svg { filter: saturate(0.55); }
      .ecco-gauge__tick { opacity: 1; }
      /* the unit beside a large figure is read as body text (7 : 1): the full text colour, not the quiet one */
      .ecco-metric__value .ecco-unit { color: var(--ecco-text); }
      :host([data-ecco-density="wall"]) .ecco-metric__value .ecco-unit { font-size: max(0.6em, 28px); }
      /* a control that cannot be used is a quiet outlined tile with its words still readable, never a faded one (UI_SPEC I12) */
      .ecco-ctl > .ecco-btn[disabled] { opacity: 1; background: transparent; border-style: dashed; color: var(--ecco-text-2); }
      .ecco-win--dim .ecco-win__track { filter: saturate(0.4); }
      /* 11 px caps need 0.06em of tracking (UI_SPEC 6.3): the small pill is made to the rule */
      .ecco-pill--sm { letter-spacing: 0.08em; }
      /* a control may wrap its words and never spills out of its cell */
      .ecco-ctl > .ecco-btn { box-sizing: border-box; min-width: 0; white-space: normal; height: auto; min-height: var(--ecco-tap); padding-block: 8px; }
      @container (max-width: 459px) { .ecco-ctl { grid-template-columns: minmax(0, 1fr); } }
    `,
  ];

  /** The clock the card reads at every render; a test replaces it. */
  now: () => number = () => Date.now();
  /** The Free Power slot of the master view (phase 2). */
  freePowerSlot: FreePowerSlot | null = typeof EccoChargingCard.defaultSlot === "function" ? EccoChargingCard.defaultSlot() : EccoChargingCard.defaultSlot;
  /** Calls the allow-list dropped (kept short; a test and the Geek diagnostics read it). */
  readonly dropped: unknown[] = [];

  private _config: CardConfig | null = null;
  private _errors: string[] = [COPY.config.notConfigured];
  private _hass: HassLike | null = null;
  private _gate = new RenderGate([]);
  private _perf = new PerfSession();
  private _timer: ReturnType<typeof setInterval> | null = null;
  private _model: CardModel | null = null;
  private _gaugeJson = "";
  private _resize: { disconnect(): void } | null = null;
  private _sheet: SheetState = { open: false, target: "", finish: "", error: null };
  private _masterUser: boolean | null = null;
  private _tick = 0;
  /** HA7: the card's own width in CSS px (null until it is measured); a test replaces `widthPx`. */
  private _width: number | null = null;
  /** HA7: the person's tap on the WHY heading, for this page view only (no storage, no entity, no helper, no call). */
  private _foldUser: boolean | null = null;
  /** The card's own width, or null when it cannot be measured. Under 600 px (and `phone_fold: true`) the WHY panel folds. */
  widthPx: () => number | null = () => this._width;

  static getStubConfig(): Record<string, unknown> {
    return { view: "gentle", device: "ecco_clock_dongle" };
  }

  setConfig(raw: unknown): void {
    const r = validateConfig(raw);
    this._errors = r.errors;
    this._config = r.config;
    this._model = null;
    if (r.config) {
      const ids = resolveGentleIds(r.config.device, r.config.gentle);
      const watched: string[] = [
        ...Object.values(ids),
        ...Object.values(GENTLE_IDS),
        ...Object.values(HELPER_IDS),
        PLAN_CONTROL_IDS.start_script,
        PLAN_CONTROL_IDS.cancel_script,
        PLAN_CONTROL_IDS.last_result,
        ...Object.values(DEFAULT_ADVICE_IDS),
      ];
      for (const n of [1, 2, 3, 4, 5, 6]) for (const f of ["time", "power", "soc", "charge"]) watched.push(`sensor.${r.config.device}_ecco_timezone${n}_${f}`);
      if (r.config.plan.reserve) watched.push(r.config.plan.reserve);
      if (r.config.plan.battery_soc) watched.push(r.config.plan.battery_soc);
      for (const block of [r.config.free_power, r.config.schedule, r.config.sources]) collectIds(block, watched); // the Free Power slot's own entities
      this._gate.setIds(watched);
    }
    this.requestUpdate();
  }

  set hass(h: HassLike) {
    this._hass = h;
    if (!this._config) return;
    const theme = applyTheme(this, h, this._config, this._config.surface);
    const perf = this._perf.resolve(this._config.perf, readPerfEnv(typeof window === "undefined" ? null : (window as never)));
    applyPerf(this, perf);
    if (this._gate.update(h.states, [theme, perf])) this.requestUpdate();
  }

  get hass(): HassLike | null {
    return this._hass;
  }

  getCardSize(): number {
    return CARD_SIZE[this._config?.view ?? "gentle"];
  }

  getGridOptions(): { columns: "full"; rows: "auto" } {
    return { columns: "full", rows: "auto" };
  }

  /** The model the last render used (the scene shell reads `gaugeModel`; tests read the rest). */
  get cardModel(): CardModel | null {
    return this._model;
  }

  /** One model, two places: the shell draws the 270 degree gauge on the scene from this (UI_SPEC 3.3.1). */
  get gaugeModel(): CardModel["hero"]["gauge"] | null {
    return this._model ? this._model.hero.gauge : null;
  }

  /** The shell asks for the gauge model right after it attached the card (a card may have published before it was in the tree). */
  private _onGaugeRequest = (ev: Event): void => {
    ev.stopPropagation();
    this._gaugeJson = "";
    this._publishGauge();
  };

  connectedCallback(): void {
    super.connectedCallback();
    this.addEventListener("ecco-scene-gauge-request", this._onGaugeRequest);
    this.freePowerSlot?.bind?.({ requestUpdate: () => this.requestUpdate() });
    if (this._timer === null) this._timer = setInterval(() => (this._tick += 1), TICK_MS);
    const t = this._timer as unknown as { unref?: () => void };
    if (t && typeof t.unref === "function") t.unref(); // node tests only; browsers return a number
    if (this._resize === null && typeof ResizeObserver !== "undefined") {
      const ro = new ResizeObserver(() => {
        this._density();
        this._measure();
      });
      ro.observe(this);
      this._resize = ro;
    }
    this._measure();
  }

  disconnectedCallback(): void {
    this.removeEventListener("ecco-scene-gauge-request", this._onGaugeRequest);
    this.freePowerSlot?.dispose?.();
    if (this._timer !== null) clearInterval(this._timer);
    this._timer = null;
    this._resize?.disconnect();
    this._resize = null;
    super.disconnectedCallback();
  }

  /** HA7: read the card's own width; a redraw only when the card crosses the 600 px line (a rotation), never on every pixel. */
  private _measure(): void {
    const next = measureFoldWidth(this as unknown as Parameters<typeof measureFoldWidth>[0]); // the card's own width, on a page that is itself under 600 px (a dock on a wide page is not a phone)
    const before = foldMode({ enabled: true, widthPx: this._width, forced: false, userOpen: null }) === "plain";
    const after = foldMode({ enabled: true, widthPx: next, forced: false, userOpen: null }) === "plain";
    this._width = next;
    if (before !== after) this.requestUpdate();
  }

  // ---- calls ---------------------------------------------------------------------------------------------------------------------------

  /** The ONE way this card makes a call. Returns true when the call was sent, false when the allow-list (or a missing hass) dropped it. */
  send(call: unknown): boolean {
    const cfg = this._config;
    if (!cfg || !this._hass?.callService) return false;
    const slot = this.freePowerSlot;
    const ok = isAllowedCall(call, { view: cfg.view, slotPredicate: slot ? (c) => safely(() => slot.isCall(c), false) : null });
    if (!ok) {
      this.dropped.push(call);
      if (this.dropped.length > 20) this.dropped.shift();
      return false;
    }
    const c = call as SlotCall;
    void Promise.resolve(this._hass.callService(c.domain, c.service, c.data as Record<string, unknown>)).catch(() => undefined);
    return true;
  }

  private _navigate(path: string): void {
    if (!/^\/[A-Za-z0-9/_-]*$/.test(path)) return;
    if (typeof history === "undefined" || typeof window === "undefined") return;
    history.pushState(null, "", path);
    window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
  }

  private _handlers(): ViewHandlers {
    return {
      navigate: (p) => this._navigate(p),
      openSheet: () => {
        const c = this._model?.change;
        this._sheet = { open: true, target: c?.initialTarget === null || c?.initialTarget === undefined ? "" : String(c.initialTarget), finish: c?.initialFinish ?? "", error: null };
        this.requestUpdate();
      },
      closeSheet: () => {
        this._sheet = { ...this._sheet, open: false, error: null };
        this.requestUpdate();
      },
      setSheetTarget: (v) => {
        this._sheet = { ...this._sheet, target: v };
      },
      setSheetFinish: (v) => {
        this._sheet = { ...this._sheet, finish: v };
      },
      saveSheet: () => {
        const r = manualSaveCalls(this._sheet.target, this._sheet.finish);
        if (!r.ok) {
          this._sheet = { ...this._sheet, error: r.error };
          this.requestUpdate();
          return;
        }
        let sent = 0;
        for (const call of r.calls) if (this.send(call)) sent += 1;
        this._sheet = sent === r.calls.length ? { open: false, target: "", finish: "", error: null } : { ...this._sheet, error: "The settings could not be sent." };
        this.requestUpdate();
      },
      skip: () => {
        const c = this._model?.skip.call;
        if (c) this.send(c);
      },
      toggleMaster: () => {
        this._masterUser = !this._masterOpen();
        this.requestUpdate();
      },
      setting: (call) => {
        if (call) this.send(call);
      },
      schedule: () => this._showSchedule(),
    };
  }

  /** UI5: "See the inverter schedule". The slot editor is the next card of the Settings page: scroll it into view, or open the settings page when it is not here. Reads the page, writes nothing. */
  private _showSchedule(): void {
    const root = typeof document === "undefined" ? null : (document as unknown as NodeLike);
    if (showSlotEditor(root)) return;
    const path = this._config?.settings_path;
    if (path) this._navigate(path);
  }

  private _slotContext(states: StatesLike, nowMs: number, tz: string): SlotContext {
    const cfg = this._config as CardConfig;
    // measuredW: the battery power as MEASURED (null when unreadable or the telemetry is old): the slot's running sentence prints it or "--", never a requested number
    return { states, nowMs, tz, measuredW: this._model?.inputs.chargeW ?? null, send: (c) => this.send(c), config: cfg as unknown as Record<string, unknown> };
  }

  private _masterOpen(): boolean {
    if (this._masterUser !== null) return this._masterUser;
    const hero = this._model?.hero;
    const slot = this.freePowerSlot;
    const cfg = this._config;
    const h = this._hass;
    let slotWants = false;
    if (slot?.wantsOpen && cfg && h && this._model) {
      const tz = cfg.time_zone ?? h.config?.time_zone ?? "UTC";
      slotWants = safely(() => slot.wantsOpen?.(this._slotContext(h.states, this.now(), tz)) === true, false);
    }
    return (hero?.master.autoOpen ?? false) || slotWants;
  }

  // ---- render --------------------------------------------------------------------------------------------------------------------------

  private _errorCard(lines: readonly string[]): TemplateResult {
    return html`<ha-card class="ecco-card ecco-scope"><div class="ecco-banner ecco-banner--note" role="alert" data-config-error><div class="ecco-banner__body">
      <p class="ecco-banner__title">${COPY.config.title}</p>${lines.map((l) => html`<p class="ecco-banner__text">${l}</p>`)}</div></div></ha-card>`;
  }

  protected render(): TemplateResult {
    const cfg = this._config;
    if (!cfg) return this._errorCard(this._errors);
    const h = this._hass;
    if (!h) return this._errorCard([COPY.config.waiting]);
    const tz = cfg.time_zone ?? h.config?.time_zone;
    if (!tz || !isKnownZone(tz)) return this._errorCard([COPY.config.zone]);
    const nowMs = this.now();
    const model = buildCardModel(cfg, h.states, nowMs, tz);
    this._model = model;
    const slot = this.freePowerSlot;
    const slotContent = slot && (cfg.view === "master" || cfg.view === "full") ? safely(() => slot.render(this._slotContext(h.states, nowMs, tz)), nothing) : null;
    // UI5: the master head says Ready only when something can really start; the slot says whether Free Power can (null: it cannot say)
    const startable = slot?.startability && (cfg.view === "master" || cfg.view === "full") ? safely(() => slot?.startability?.(this._slotContext(h.states, nowMs, tz)) ?? null, null) : null;
    // the session in words (running, scheduled, failed, unreadable): a slot that throws is treated as absent, as for the panel
    const slotStatus = slot?.status && (cfg.view === "master" || cfg.view === "full") ? safely(() => slot?.status?.(this._slotContext(h.states, nowMs, tz)) ?? null, null) : null;
    const ctx: ViewCtx = {
      cfg,
      model,
      sheet: this._sheet,
      masterOpen: cfg.view === "full" ? true : this._masterOpen(),
      on: this._handlers(),
      slot,
      slotContent,
      slotReady: startable === null ? null : startable.ready,
      slotStatus,
      gaugeSize: 220,
      sceneGauge: this.sceneGauge === "on",
      fold: this._whyFold(cfg, model),
    };
    switch (cfg.view) {
      case "tonight": return tonightView(ctx);
      case "master": return masterView(ctx);
      case "settings": return settingsView(ctx);
      case "full": return fullView(ctx);
      default: return gentleView(ctx);
    }
  }

  /** HA7: the WHY panel folded on a phone, or null (the panel is drawn exactly as it always was: not opted in, not a phone, no panel to fold). */
  private _whyFold(cfg: CardConfig, model: CardModel): ViewCtx["fold"] {
    if (cfg.phone_fold !== true || (cfg.view !== "gentle" && cfg.view !== "full") || !model.hero.why.visible) return null;
    const w = whyFold(model.hero, model.inputs);
    const mode = foldMode({ enabled: true, widthPx: this.widthPx(), forced: w.forced, userOpen: this._foldUser });
    if (mode === "plain") return null;
    return {
      head: { id: "why", mode, title: COPY.whyFold.title, hint: COPY.whyFold.hint, status: mode === "held" ? COPY.whyFold.held : model.hero.why.layer1 },
      onToggle: () => {
        this._foldUser = afterTap(this._foldUser, mode);
        this.requestUpdate();
      },
    };
  }

  /** Wall density when `wall` says so, or when `wall` is auto and the card is 1600 px wide or more (UI_SPEC 3.1.5). */
  private _density(): void {
    const cfg = this._config;
    if (!cfg) return;
    const w = (this as unknown as { clientWidth?: number }).clientWidth;
    applyDensity(this, cfg.wall, typeof w === "number" && w > 0 ? w : null);
  }

  protected updated(_changed: PropertyValues): void {
    this._density();
    this._publishGauge();
  }

  private _publishGauge(): void {
    const g = this._model?.hero.gauge;
    if (!g) return;
    const json = JSON.stringify(g);
    if (json === this._gaugeJson) return;
    this._gaugeJson = json;
    this.dispatchEvent(new CustomEvent("ecco-gauge-model", { detail: g, bubbles: true, composed: true }));
  }
}

if (typeof customElements !== "undefined" && !customElements.get(TAG)) customElements.define(TAG, EccoChargingCard);

if (typeof window !== "undefined") {
  const w = window as unknown as { customCards?: unknown[] };
  w.customCards = [
    ...(w.customCards ?? []),
    { type: TAG, name: COPY.cardName, description: COPY.config.pickerDescription },
  ];
}
