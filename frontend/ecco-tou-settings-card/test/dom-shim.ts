// A minimal, recording stand-in for the browser pieces the card touches: HTMLElement + an open shadow root,
// customElements, window.customCards, and network / timer APIs that must never be used. Install it BEFORE importing the
// card module (the card's class extends HTMLElement at evaluation time).
import type { StatesLike } from "../src/types.ts";

type Listener = (ev: unknown) => void;

/** HA8: a text field of a region, as far as the browser-like model needs it (the focus, the selection, an unsaved change). */
export class FakeField {
  tag = "input";
  attrs = new Map<string, string>();
  value = "";
  selectionStart: number | null = 0;
  selectionEnd: number | null = 0;
  /** true after the person typed into it and before the browser committed (`change`). */
  dirty = false;
  region: FakeRegion | null;
  constructor(region: FakeRegion | null, attrs: Map<string, string>) {
    this.region = region;
    this.attrs = attrs;
    this.value = attrs.get("value") ?? "";
    this.selectionStart = this.selectionEnd = this.value.length;
  }
  getAttribute(name: string): string | null {
    return this.attrs.has(name) ? (this.attrs.get(name) ?? "") : null;
  }
  focus(_o?: unknown): void {
    if (this.region && this.region.root) this.region.root.activeElement = this;
  }
  setSelectionRange(start: number, end: number): void {
    this.selectionStart = start;
    this.selectionEnd = end;
  }
}

export class FakeRegion {
  private _html = "";
  writes = 0;
  value: unknown = undefined;
  /** HA7: the attributes the card sets on a region (the body wrapper of the phone fold). */
  attrs = new Map<string, string>();
  /** HA8: the browser-like model: the text fields of the current content, and whether a rewrite is in progress. */
  fields: FakeField[] = [];
  rewriting = false;
  root: FakeRoot | null;
  constructor(root: FakeRoot | null = null) {
    this.root = root;
  }
  setAttribute(name: string, value: string): void {
    this.attrs.set(name, value);
  }
  removeAttribute(name: string): void {
    this.attrs.delete(name);
  }
  get innerHTML(): string {
    return this._html;
  }
  set innerHTML(v: string) {
    const root = this.root;
    if (root === null || !root.browserLike) {
      this._html = v;
      this.writes++;
      return;
    }
    // HA8, the browser as Chrome does it: assigning innerHTML while another assignment to the same element is removing its children throws NotFoundError; removing the focused field takes the
    // focus away, and a removed field with an unsaved change fires `change` from inside the removal.
    if (this.rewriting) throw new Error("NotFoundError: Failed to set the 'innerHTML' property on 'Element': The node to be removed is no longer a child of this node.");
    this.rewriting = true;
    try {
      const focused = root.activeElement;
      if (focused !== null && focused.region === this) {
        root.activeElement = null;
        if (focused.dirty) {
          focused.dirty = false;
          root.dispatch("change", focused);
        }
      }
      this._html = v;
      this.writes++;
      this.fields = FakeRegion.parseFields(v, this);
    } finally {
      this.rewriting = false;
    }
  }
  static parseFields(html: string, region: FakeRegion): FakeField[] {
    const out: FakeField[] = [];
    for (const m of html.matchAll(/<input\b([^>]*)>/g)) {
      const attrs = new Map<string, string>();
      for (const a of (m[1] ?? "").matchAll(/([a-z][a-z-]*)(?:="([^"]*)")?/g)) attrs.set(a[1] ?? "", unescapeHtml(a[2] ?? ""));
      out.push(new FakeField(region, attrs));
    }
    return out;
  }
}

/** The shadow root: replacing its HTML replaces its regions, like the DOM does. */
export class FakeRoot {
  private _html = "";
  regions = new Map<string, FakeRegion>();
  listeners = new Map<string, Listener[]>();
  shellWrites = 0;
  /** HA8: the field that has the focus (a shadow root's activeElement), and whether the browser-like model of FakeRegion is on (a test turns it on with enableBrowser()). */
  activeElement: FakeField | null = null;
  browserLike = false;
  enableBrowser(): void {
    this.browserLike = true;
    for (const r of this.regions.values()) r.fields = FakeRegion.parseFields(r.innerHTML, r);
  }
  get innerHTML(): string {
    return this._html;
  }
  set innerHTML(v: string) {
    this._html = v;
    this.shellWrites++;
    this.regions = new Map();
    for (const m of v.matchAll(/data-region="([a-z]+)"/g)) this.regions.set(m[1] ?? "", new FakeRegion(this));
    if (v.includes('data-action="search"')) this.regions.set("@search", new FakeRegion());
  }
  querySelector(selector: string): FakeRegion | null {
    const m = /^\[data-region="([a-z]+)"\]$/.exec(selector);
    if (m) return this.regions.get(m[1] ?? "") ?? null;
    if (selector === 'input[data-action="search"]') return this.regions.get("@search") ?? null;
    // HA8: a text field inside a region, `[data-region="panel"] input[data-action="value"]`: answered with the field (the card only reads its focus members)
    const f = /^\[data-region="([a-z]+)"\] input\[data-action="([a-z-]+)"\]$/.exec(selector);
    if (f) return (this.regions.get(f[1] ?? "")?.fields.find((x) => x.attrs.get("data-action") === f[2]) ?? null) as unknown as FakeRegion | null;
    throw new Error(`the card used an unexpected selector: ${selector}`);
  }
  addEventListener(type: string, fn: Listener): void {
    const list = this.listeners.get(type) ?? [];
    list.push(fn);
    this.listeners.set(type, list);
  }
  dispatch(type: string, target: unknown): void {
    for (const fn of this.listeners.get(type) ?? []) fn({ type, target });
  }
  region(name: string): string {
    return this.regions.get(name)?.innerHTML ?? "";
  }
  writesOf(name: string): number {
    return this.regions.get(name)?.writes ?? -1;
  }
}

export class FakeHTMLElement {
  shadowRoot: FakeRoot | null = null;
  attachShadow(init: { mode: string }): FakeRoot {
    if (init.mode !== "open") throw new Error("the card must use an open shadow root");
    if (this.shadowRoot) throw new Error("attachShadow called twice");
    this.shadowRoot = new FakeRoot();
    return this.shadowRoot;
  }
}

export interface FakeEl {
  tag: string;
  attrs: Map<string, string>;
  value?: unknown;
  getAttribute(name: string): string | null;
  closest(selector: string): FakeEl | null;
}

function unescapeHtml(s: string): string {
  return s.replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&");
}

export function makeEl(tag: string, attrs: Record<string, string> | Map<string, string>): FakeEl {
  const map = attrs instanceof Map ? attrs : new Map(Object.entries(attrs));
  const el: FakeEl = {
    tag,
    attrs: map,
    getAttribute: (name) => (map.has(name) ? (map.get(name) ?? "") : null),
    closest: (selector) => {
      // HA7: the phone fold's heading button is found the same way the action buttons are
      if (selector !== "[data-action]" && selector !== "[data-pfold-toggle]") throw new Error(`unexpected closest() selector ${selector}`);
      return map.has(selector === "[data-action]" ? "data-action" : "data-pfold-toggle") ? el : null;
    },
  };
  return el;
}

/** Every <button> / <input> start tag in `html`, as an element the card's handlers can be given as an event target. */
export function elementsIn(html: string): FakeEl[] {
  const out: FakeEl[] = [];
  for (const m of html.matchAll(/<(button|input)\b([^>]*)>/g)) {
    const attrs = new Map<string, string>();
    for (const a of (m[2] ?? "").matchAll(/([a-z][a-z-]*)(?:="([^"]*)")?/g)) attrs.set(a[1] ?? "", unescapeHtml(a[2] ?? ""));
    out.push(makeEl(m[1] ?? "", attrs));
  }
  return out;
}

export interface Recorder {
  /** every property read on the hass object */
  reads: string[];
  /** every forbidden thing that happened: service / websocket / API calls, writes to hass or its states, network, timers */
  calls: string[];
}

/** A Home Assistant object that records every property read and every call; its states map refuses (and records) writes. */
export function recordingHass(states: StatesLike, rec: Recorder): unknown {
  const spy = (name: string) => (..._args: unknown[]) => {
    rec.calls.push(name);
    return Promise.resolve(undefined);
  };
  const guard = <T extends object>(obj: T, label: string): T =>
    new Proxy(obj, {
      set(_t, p) {
        rec.calls.push(`${label} set ${String(p)}`);
        return false;
      },
      deleteProperty(_t, p) {
        rec.calls.push(`${label} delete ${String(p)}`);
        return false;
      },
      defineProperty(_t, p) {
        rec.calls.push(`${label} define ${String(p)}`);
        return false;
      },
    });
  const guardedStates: StatesLike = {};
  for (const [k, v] of Object.entries(states)) guardedStates[k] = v ? guard({ ...v, attributes: guard({ ...(v.attributes ?? {}) }, `${k}.attributes`) }, k) : v;
  const real = {
    states: guard(guardedStates, "states"),
    callService: spy("hass.callService"),
    callWS: spy("hass.callWS"),
    callApi: spy("hass.callApi"),
    fetchWithAuth: spy("hass.fetchWithAuth"),
    sendMessage: spy("hass.sendMessage"),
    connection: {
      sendMessage: spy("connection.sendMessage"),
      sendMessagePromise: spy("connection.sendMessagePromise"),
      subscribeMessage: spy("connection.subscribeMessage"),
      subscribeEvents: spy("connection.subscribeEvents"),
    },
    user: { is_admin: true, name: "Owner" },
  };
  return new Proxy(real, {
    get(t, p, r) {
      rec.reads.push(String(p));
      return Reflect.get(t, p, r);
    },
    has(t, p) {
      rec.reads.push(`has ${String(p)}`);
      return Reflect.has(t, p);
    },
    ownKeys(t) {
      rec.reads.push("ownKeys");
      return Reflect.ownKeys(t);
    },
    set(_t, p) {
      rec.calls.push(`hass set ${String(p)}`);
      return false;
    },
  });
}

export interface Shim {
  defined: Map<string, unknown>;
  window: { customCards?: Array<Record<string, unknown>> };
  rec: Recorder;
  /** Run `fn` with setTimeout / setInterval / requestAnimationFrame / queueMicrotask recording into rec.calls. */
  noTimers<T>(fn: () => T): T;
}

export function installDomShim(): Shim {
  const g = globalThis as unknown as Record<string, unknown>;
  const defined = new Map<string, unknown>();
  const rec: Recorder = { reads: [], calls: [] };
  const win: { customCards?: Array<Record<string, unknown>> } = {};
  g.HTMLElement = FakeHTMLElement;
  g.customElements = {
    define(name: string, ctor: unknown) {
      if (defined.has(name)) throw new Error(`${name} defined twice`);
      defined.set(name, ctor);
    },
    get(name: string) {
      return defined.get(name);
    },
  };
  g.window = win;
  g.fetch = (..._a: unknown[]) => {
    rec.calls.push("fetch");
    return Promise.reject(new Error("no network in tests"));
  };
  for (const name of ["XMLHttpRequest", "WebSocket", "EventSource", "BroadcastChannel", "Worker"]) {
    g[name] = class {
      constructor() {
        rec.calls.push(name);
      }
    };
  }
  return {
    defined,
    window: win,
    rec,
    noTimers<T>(fn: () => T): T {
      const saved = {
        setTimeout: g.setTimeout,
        setInterval: g.setInterval,
        requestAnimationFrame: g.requestAnimationFrame,
        queueMicrotask: g.queueMicrotask,
      };
      for (const k of Object.keys(saved)) {
        g[k] = () => {
          rec.calls.push(k);
          return 0;
        };
      }
      try {
        return fn();
      } finally {
        Object.assign(g, saved);
      }
    },
  };
}
