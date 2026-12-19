// ecco-scene-shell: the Real House scene as the setting of a Production view (UI_SPEC 3.1). It draws the plate (private build) or the
// designed vector garden (public build), puts the live figures on it as pins, animates the power routes, draws the protections row,
// the navigation tiles and the Today dock, and hosts the feature cards by tag name as heavy-glass docks.
//
// READ-ONLY. Its only controls are navigation links. It calls no service. Its one network message is the read-only websocket
// media_source/resolve_media for a configured plate id (guarded by isAllowedWs). Plate and scene work is decoration: a failed plate,
// a failed child card or a missing entity never removes a safety statement (R12).
//
// No decorators (so the node tests can import the pure parts), no entity id in this file, no private path or plate name.

import { LitElement, nothing, unsafeCSS, type PropertyValues, type TemplateResult } from "lit";
import { ECCO_COMPONENTS_CSS, ECCO_SCENE_CSS, ECCO_TOKENS_CSS } from "./design-copy/design-css.ts";
import { SHELL_EXTRA_CSS } from "./shell-extras.css.ts";
import { parseConfig, type ShellConfig, readIds } from "./config.ts";
import { COPY } from "./copy.ts";
import { applyChildAttrs, browserEnv, createChild, entryKey, pushHass, waitForRegistration, type ChildResult, type HostedElement } from "./host/childHost.ts";
import { isAllowedWs, type WsMessage } from "./guard.ts";
import { refsChanged, stateRefs, type RefList } from "./model/fingerprint.ts";
import { CARD_GAUGE_EVENT, GAUGE_EVENT, GAUGE_REQUEST_EVENT, parseGaugeModel, sameGauge } from "./model/gaugeModel.ts";
import { cssUrl } from "./model/css.ts";
import { browserNavEnv, navigateTo, plainLeftClick } from "./model/navigate.ts";
import { buildShellModel, type ModelInput, type ShellModel } from "./model/shellModel.ts";
import { type HealthWordFn } from "./model/nav.ts";
import { PlateController, type PlateEnv } from "./model/plate.ts";
import { PROFILE_EVENT, registryOf, resolveProfile } from "./profile/registry.ts";
import { resolvePerf, type PerfLevel } from "./model/perf.ts";
import type { PinKey } from "./model/pins.ts";
import type { Size } from "./model/geometry.ts";
import { vectorDataUrl } from "./scene/vector.ts";
import { placeholderDock } from "./view/sections.ts";
import { composeShell, sceneViewOf } from "./view/compose.ts";
import { sceneView } from "./view/scene.ts";
import type { GaugeModel } from "./view/gauge.ts";
import type { StatesLike } from "../../ecco-energy-actions-card/src/plan/adapter.ts";

export const TAG = "ecco-scene-shell";
export const VERSION = "0.1.0";

interface HassLike {
  states: StatesLike;
  config?: { time_zone?: string };
  callWS?: <T>(msg: WsMessage) => Promise<T>;
  hassUrl?: (path?: string) => string;
}

interface KidRecord {
  key: string;
  result: ChildResult | null;
}

const CARD_SIZE = { home: 8, gentle: 7, masters: 6, strategy: 8, history: 6 } as const;
const TICK_MS = 30_000;
const PLATE_POLL_MS = 60_000;

export class EccoSceneShell extends LitElement {
  static styles = [
    unsafeCSS(ECCO_TOKENS_CSS),
    unsafeCSS(ECCO_COMPONENTS_CSS),
    unsafeCSS(ECCO_SCENE_CSS),
    unsafeCSS(SHELL_EXTRA_CSS),
  ];

  // ---- state (plain fields; renders are requested explicitly through the fingerprint gate) ------------------------------------
  private _config: ShellConfig | null = null;
  private _hass: HassLike | undefined;
  private _ids: string[] = [];
  private _refs: RefList | null = null;
  private _nowMs = Date.now();
  private _shellW = 0;
  private _stage: Size | null = null;
  private _perf: PerfLevel = "full";
  private _lowReason = false;
  private _frames: number[] = [];
  private _gauge: GaugeModel | null = null;
  private _measuredPins: Partial<Record<PinKey, Size>> = {};
  private _measuredChip: Size | null = null;
  private _kids = new Map<number, KidRecord>();
  private _plate: PlateController | null = null;
  private _plateKey = "";
  private _lowCopy: { url: string; data: string } | null = null;
  private _ro: ResizeObserver | null = null;
  private _tick = 0;
  private _plateTick = 0;
  private _fade = 0;
  private _raf = 0;
  private _roFrame = 0;
  private _renders = 0;
  private _model: ShellModel | null = null;
  /** Home Assistant's pure healthWord(states), supplied by the pack once lane D's ecco-design exists (README). */
  healthWord: HealthWordFn | undefined;

  // ---- Home Assistant card API ---------------------------------------------------------------------------------------------
  static getStubConfig(): Record<string, unknown> {
    return {
      type: `custom:${TAG}`,
      mode: "home",
      nodes: { solar: "sensor.ecco_pv_power", house: "sensor.ecco_house_power", battery_power: "sensor.ecco_battery_power", battery_soc: "sensor.ecco_battery_soc", grid_power: "sensor.ecco_grid_power" },
    };
  }

  setConfig(raw: unknown): void {
    const r = parseConfig(raw);
    if (!r.ok || !r.config) throw new Error(`ECCO scene shell: ${r.errors.join(" ")}`);
    const prevKeys = this._config ? this._config.docks.map(entryKey) : [];
    this._config = r.config;
    this._ids = readIds(r.config);
    this._refs = null;
    this._plateKey = "";
    this._plate = null;
    if (prevKeys.join("|") !== r.config.docks.map(entryKey).join("|")) this._kids.clear();
    this._applyHostAttrs();
    if (this.isConnected) this._measurePerf();
    this.requestUpdate();
  }

  set hass(h: HassLike | undefined) {
    this._hass = h;
    // every child gets the new hass; they gate their own renders (UI_SPEC 3.1.3)
    for (const rec of this._kids.values()) if (rec.result?.kind === "element") pushHass(rec.result.element, h);
    const refs = stateRefs(h?.states, this._ids);
    if (refsChanged(this._refs, refs)) {
      this._refs = refs;
      this.requestUpdate();
    }
  }
  get hass(): HassLike | undefined {
    return this._hass;
  }

  getCardSize(): number {
    return this._config ? CARD_SIZE[this._config.mode] : 8;
  }
  getGridOptions(): { columns: "full"; rows: "auto" } {
    return { columns: "full", rows: "auto" };
  }

  /** For the hosting proof (F1): how many times the shell has rendered. A child updating live must not change it. */
  get renderCount(): number {
    return this._renders;
  }

  // ---- lifecycle ------------------------------------------------------------------------------------------------------------
  connectedCallback(): void {
    super.connectedCallback();
    this.addEventListener(GAUGE_EVENT, this._onGauge as EventListener);
    this.addEventListener(CARD_GAUGE_EVENT, this._onGauge as EventListener);
    // a private profile may register after the shell has drawn (module resources load in any order): it asks for a new render
    window.addEventListener(PROFILE_EVENT, this._onProfile);
    this._tick = window.setInterval(() => {
      this._nowMs = Date.now();
      this._pollPlate();
      this.requestUpdate();
    }, TICK_MS);
    this._plateTick = window.setInterval(() => this._pollPlate(), PLATE_POLL_MS);
    this._measurePerf();
  }

  disconnectedCallback(): void {
    super.disconnectedCallback();
    this.removeEventListener(GAUGE_EVENT, this._onGauge as EventListener);
    this.removeEventListener(CARD_GAUGE_EVENT, this._onGauge as EventListener);
    window.removeEventListener(PROFILE_EVENT, this._onProfile);
    window.clearInterval(this._tick);
    window.clearInterval(this._plateTick);
    window.clearTimeout(this._fade);
    window.cancelAnimationFrame(this._raf);
    window.clearTimeout(this._roFrame);
    this._roFrame = 0;
    this._ro?.disconnect();
    this._ro = null;
  }

  private _onGauge = (ev: CustomEvent): void => {
    ev.stopPropagation();
    const next = parseGaugeModel(ev.detail);
    if (sameGauge(next, this._gauge)) return;
    this._gauge = next;
    this.requestUpdate();
  };

  private _onProfile = (): void => {
    this.requestUpdate();
  };

  private _applyHostAttrs(): void {
    const c = this._config;
    this.setAttribute("data-ecco-perf", this._perf);
    if (c?.motion === "off") this.setAttribute("data-ecco-motion", "off");
    else this.removeAttribute("data-ecco-motion");
  }

  /** `auto` perf: reduced transparency, a small device or two slow first frames make it low, and it stays low (UI_SPEC 2.5). */
  private _measurePerf(): void {
    const c = this._config;
    const sig = () => ({
      reducedTransparency: typeof matchMedia === "function" && matchMedia("(prefers-reduced-transparency: reduce)").matches,
      deviceMemory: (navigator as unknown as { deviceMemory?: number }).deviceMemory,
      hardwareConcurrency: navigator.hardwareConcurrency,
      frameMs: this._frames,
    });
    const apply = (): void => {
      const next = resolvePerf(c?.perf ?? "auto", sig(), this._lowReason);
      if (next === "low") this._lowReason = true;
      if (next !== this._perf) {
        this._perf = next;
        this._applyHostAttrs();
        this._lowCopy = null;
        this.requestUpdate();
      }
    };
    apply();
    if ((c?.perf ?? "auto") !== "auto" || this._frames.length >= 2 || typeof requestAnimationFrame !== "function") return;
    let last = 0;
    const step = (t: number): void => {
      if (last) this._frames.push(t - last);
      last = t;
      if (this._frames.length < 2) this._raf = requestAnimationFrame(step);
      else apply();
    };
    this._raf = requestAnimationFrame((t) => {
      last = t;
      this._raf = requestAnimationFrame(step);
    });
  }

  // ---- plate (private build) ------------------------------------------------------------------------------------------------
  private _plateEnv(): PlateEnv {
    const h = (): HassLike | undefined => this._hass;
    return {
      now: () => Date.now(),
      resolveMedia: async (id) => {
        const msg: WsMessage = { type: "media_source/resolve_media", media_content_id: id };
        // only the media ids of the profile in force (the YAML's own ids, or else the registered profile's) may be resolved
        if (!isAllowedWs(msg, this._model?.mediaIds ?? [])) throw new Error("call refused");
        const hs = h();
        if (!hs?.callWS) throw new Error("no websocket");
        const r = await hs.callWS<{ url?: string }>(msg);
        if (typeof r?.url !== "string") throw new Error("no url");
        return h()?.hassUrl ? h()!.hassUrl!(r.url) : r.url;
      },
      preload: (url) =>
        new Promise<boolean>((resolve) => {
          const img = new Image();
          img.onload = () => resolve(true);
          img.onerror = () => resolve(false);
          img.src = url;
        }),
    };
  }

  private _pollPlate(): void {
    const m = this._model;
    const ctl = this._plate;
    if (!m || !ctl) return;
    void ctl.want(m.plateRef).then((changed) => changed && this._plateChanged());
    void ctl.refreshIfDue().then((changed) => changed && this._plateChanged());
  }

  private _plateChanged(): void {
    window.clearTimeout(this._fade);
    this._lowCopy = null;
    this._fade = window.setTimeout(() => {
      if (this._plate?.endCrossfade()) this.requestUpdate();
    }, (this._config?.scene.crossfade_ms ?? 900) + 60);
    this.requestUpdate();
  }

  private _plateError = (url: string): void => {
    void this._plate?.reportError(url).then(() => this._plateChanged());
  };

  /** A pre-blurred 200 px copy of the plate, drawn once (perf low): the 46 px blur layer is not used then. */
  private _makeLowCopy(url: string): void {
    if (this._lowCopy?.url === url) return;
    this._lowCopy = { url, data: "" };
    const img = new Image();
    img.onload = () => {
      try {
        const cv = document.createElement("canvas");
        cv.width = 200;
        cv.height = Math.max(1, Math.round((200 * img.naturalHeight) / Math.max(1, img.naturalWidth)));
        const ctx = cv.getContext("2d");
        if (!ctx) return;
        ctx.drawImage(img, 0, 0, cv.width, cv.height);
        this._lowCopy = { url, data: cv.toDataURL("image/jpeg", 0.6) };
        this.requestUpdate();
      } catch {
        /* a tainted canvas: the plain URL is used */
      }
    };
    img.src = url;
  }

  // ---- children ------------------------------------------------------------------------------------------------------------
  private _ensureKids(): void {
    const c = this._config;
    if (!c) return;
    c.docks.forEach((entry, i) => {
      const key = entryKey(entry);
      const cur = this._kids.get(i);
      if (cur && cur.key === key) return;
      const rec: KidRecord = { key, result: null };
      this._kids.set(i, rec);
      void createChild(entry, browserEnv(), { perf: this._perf, motion: c.motion }).then((res) => {
        if (this._kids.get(i) !== rec) return;
        rec.result = res;
        if (res.kind === "element") pushHass(res.element, this._hass);
        else if (res.reason === "not-installed") {
          void waitForRegistration(entry, browserEnv()).then(() => {
            if (this._kids.get(i) === rec) {
              this._kids.delete(i);
              this._ensureKids();
              this.requestUpdate();
            }
          });
        }
        this.requestUpdate();
      });
    });
    for (const i of [...this._kids.keys()]) if (i >= c.docks.length) this._kids.delete(i);
  }

  private _attachKids(m: ShellModel): void {
    const root = this.renderRoot;
    for (const [i, rec] of this._kids) {
      const slot = root.querySelector(`[data-dock="${i}"]`);
      if (!slot || rec.result?.kind !== "element") continue;
      const el = rec.result.element as unknown as Node;
      if ((el as Node).parentNode !== slot) {
        slot.appendChild(el);
        // the child may have sent its gauge model before it was in the tree: ask again now that its event can reach the shell
        (el as unknown as EventTarget).dispatchEvent(new CustomEvent(GAUGE_REQUEST_EVENT));
      }
      applyChildAttrs(rec.result.element as HostedElement, { perf: this._perf, motion: this._config?.motion === "off" ? "off" : "auto", density: m.wall ? "wall" : "normal", sceneGauge: m.gaugeOnScene });
    }
  }

  // ---- measuring ------------------------------------------------------------------------------------------------------------
  private _observe(): void {
    if (this._ro) return;
    const shell = this.renderRoot.querySelector(".ecco-shell");
    if (typeof ResizeObserver === "undefined" || !shell) return;
    this._ro = new ResizeObserver((entries) => {
      let changed = false;
      for (const e of entries) {
        if (e.target === shell) {
          const w = Math.round(e.contentRect.width);
          if (w > 0 && Math.abs(w - this._shellW) >= 1) {
            this._shellW = w;
            changed = true;
          }
        } else {
          const w = Math.round(e.contentRect.width);
          const h = Math.round(e.contentRect.height);
          if (w > 0 && h > 0 && (!this._stage || Math.abs(this._stage.w - w) >= 1 || Math.abs(this._stage.h - h) >= 1)) {
            this._stage = { w, h };
            changed = true;
          }
        }
      }
      // applied in a later task: a render inside the observer's own delivery would resize observed boxes in the same frame
      if (changed && !this._roFrame) this._roFrame = window.setTimeout(() => {
        this._roFrame = 0;
        this.requestUpdate();
      }, 0);
    });
    this._ro.observe(shell);
    const stage = this.renderRoot.querySelector(".ecco-scene");
    if (stage) this._ro.observe(stage);
  }

  /** After a render: measure the real pin and chip boxes; when they differ from what the layout assumed, lay out once more. */
  private _measureBoxes(): void {
    const root = this.renderRoot;
    let changed = false;
    const pins: Partial<Record<PinKey, Size>> = {};
    root.querySelectorAll<HTMLElement>("[data-pin]").forEach((el) => {
      const k = el.dataset.pin as PinKey;
      const s = { w: Math.ceil(el.offsetWidth), h: Math.ceil(el.offsetHeight) };
      pins[k] = s;
      const prev = this._measuredPins[k];
      if (!prev || Math.abs(prev.w - s.w) > 2 || Math.abs(prev.h - s.h) > 2) changed = true;
    });
    const chipEl = root.querySelector<HTMLElement>(".ecco-title-chip");
    let chip: Size | null = null;
    if (chipEl) {
      chip = { w: Math.ceil(chipEl.offsetWidth), h: Math.ceil(chipEl.offsetHeight) };
      if (!this._measuredChip || Math.abs(this._measuredChip.w - chip.w) > 2 || Math.abs(this._measuredChip.h - chip.h) > 2) changed = true;
    }
    if (changed) {
      this._measuredPins = pins;
      this._measuredChip = chip;
      this.requestUpdate();
    }
  }

  protected willUpdate(): void {
    this._ensureKids();
  }

  protected updated(_changed: PropertyValues): void {
    this._renders += 1;
    this._observe();
    const m = this._model;
    if (m) {
      this._attachKids(m);
      this._measureBoxes();
      if (!this._plate) this._plate = new PlateController(this._plateEnv());
      const key = m.plateRef ? JSON.stringify(m.plateRef) : "";
      if (key !== this._plateKey) {
        this._plateKey = key;
        this._pollPlate();
      }
    }
  }

  // ---- render --------------------------------------------------------------------------------------------------------------
  private _go = (href: string, ev: Event): void => {
    if (!plainLeftClick(ev as MouseEvent)) return;
    if (navigateTo(href, browserNavEnv())) ev.preventDefault();
  };

  protected render(): TemplateResult | typeof nothing {
    const c = this._config;
    if (!c) return nothing;
    const w = this._shellW || this.getBoundingClientRect().width || 1000;
    const input: ModelInput = {
      config: c,
      states: this._hass?.states ?? {},
      nowMs: this._nowMs,
      timeZone: this._hass?.config?.time_zone,
      profile: resolveProfile(c.scene.profile, registryOf(typeof window !== "undefined" ? window : null)),
      shellW: w,
      measured: { pins: this._measuredPins, chip: this._measuredChip, stage: this._stage },
      gauge: this._gauge,
      healthFn: this.healthWord,
    };
    const m = buildShellModel(input);
    this._model = m;

    const view = this._plate?.view() ?? { url: null, previousUrl: null, vector: true, status: "none" as const };
    const useVector = view.vector;
    const vec = useVector ? { night: m.scene.night, moonPhase: m.scene.moonPhase, christmas: m.scene.season === "christmas" } : null;
    const low = this._perf === "low";
    if (low && view.url) this._makeLowCopy(view.url);
    // the blurred copy that bleeds into the chrome: the plate, or the drawn scene; with perf low the 46 px blur layer is not used (a
    // pre-blurred 200 px copy of a plate instead; the drawn scene has none)
    const plateUrlForBlur = useVector && vec ? (low ? null : vectorDataUrl(vec)) : low && this._lowCopy?.data ? this._lowCopy.data : view.url;
    const styleBits = [`--ecco-plate-url:${plateUrlForBlur ? cssUrl(plateUrlForBlur) : "none"}`];
    if (m.wall) styleBits.push("--ecco-wall-k:1.25");

    const scene = sceneView(sceneViewOf(m, c, view, this._plateError));

    const slots = c.docks.map((_d, i) => {
      const rec = this._kids.get(i);
      return rec?.result?.kind === "placeholder" ? placeholderDock(rec.result.tag, rec.result.reason) : nothing;
    });
    return composeShell({ m, c, perf: this._perf, style: styleBits.join(";"), scene, slots, go: this._go });
  }
}

if (typeof customElements !== "undefined" && !customElements.get(TAG)) customElements.define(TAG, EccoSceneShell);

if (typeof window !== "undefined") {
  const w = window as unknown as { customCards?: Array<{ type: string; name: string; description: string }> };
  w.customCards = w.customCards ?? [];
  if (!w.customCards.some((x) => x.type === TAG)) w.customCards.push({ type: TAG, name: "ECCO Scene Shell", description: COPY.card.description });
}
