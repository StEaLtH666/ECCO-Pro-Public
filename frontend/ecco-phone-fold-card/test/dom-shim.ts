// A minimal stand-in for the browser pieces the Phone Fold card touches: HTMLElement with an open shadow root, customElements, window.customCards and a document that makes plain elements. Install it
// BEFORE importing the card module (the card's class extends HTMLElement at evaluation time). Nothing here is a browser: it proves structure and behaviour, not layout.
export class FakeNode {
  tag: string;
  className = "";
  hidden = false;
  textContent = "";
  children: unknown[] = [];
  attrs = new Map<string, string>();
  constructor(tag = "div") {
    this.tag = tag;
  }
  get localName(): string {
    return this.tag;
  }
  appendChild(n: unknown): unknown {
    this.children.push(n);
    return n;
  }
  /** HA8: the late-registration path removes the placeholder sentence a hosted card was standing in for. */
  removeChild(n: unknown): unknown {
    const i = this.children.indexOf(n);
    if (i >= 0) this.children.splice(i, 1);
    return n;
  }
  setAttribute(name: string, value: string): void {
    this.attrs.set(name, value);
  }
  removeAttribute(name: string): void {
    this.attrs.delete(name);
  }
  getAttribute(name: string): string | null {
    return this.attrs.has(name) ? (this.attrs.get(name) as string) : null;
  }
}

export class FakeRegion extends FakeNode {
  private _html = "";
  writes = 0;
  get innerHTML(): string {
    return this._html;
  }
  set innerHTML(v: string) {
    this._html = v;
    this.writes += 1;
  }
}

type Listener = (ev: unknown) => void;
export class FakeRoot {
  private _html = "";
  regions = new Map<string, FakeRegion>();
  listeners = new Map<string, Listener[]>();
  ownerDocument = { createElement: (tag: string) => new FakeNode(tag) };
  get innerHTML(): string {
    return this._html;
  }
  set innerHTML(v: string) {
    this._html = v;
    this.regions = new Map();
    for (const m of v.matchAll(/data-region="([a-z]+)"/g)) this.regions.set(m[1] ?? "", new FakeRegion("div"));
  }
  querySelector(selector: string): FakeRegion | null {
    const m = /^\[data-region="([a-z]+)"\]$/.exec(selector);
    if (!m) throw new Error(`the card used an unexpected selector: ${selector}`);
    return this.regions.get(m[1] ?? "") ?? null;
  }
  addEventListener(type: string, fn: Listener): void {
    this.listeners.set(type, [...(this.listeners.get(type) ?? []), fn]);
  }
  /** A click whose target is a fake element that matches a selector when it carries the attribute. */
  click(attrs: Record<string, string>): void {
    const el = { closest: (sel: string) => (sel === "[data-pfold-toggle]" && "data-pfold-toggle" in attrs ? el : null) };
    for (const fn of this.listeners.get("click") ?? []) fn({ type: "click", target: el });
  }
  region(name: string): string {
    return this.regions.get(name)?.innerHTML ?? "";
  }
}

export class FakeHTMLElement {
  shadowRoot: FakeRoot | null = null;
  clientWidth = 0;
  private _attrs = new Map<string, string>();
  attachShadow(init: { mode: string }): FakeRoot {
    if (init.mode !== "open") throw new Error("the card must use an open shadow root");
    this.shadowRoot = new FakeRoot();
    return this.shadowRoot;
  }
  getAttribute(n: string): string | null {
    return this._attrs.has(n) ? (this._attrs.get(n) as string) : null;
  }
  setAttribute(n: string, v: string): void {
    this._attrs.set(n, v);
  }
  removeAttribute(n: string): void {
    this._attrs.delete(n);
  }
}

export function installDomShim(): { defined: Map<string, unknown>; window: { customCards?: Array<Record<string, unknown>> } } {
  const g = globalThis as Record<string, unknown>;
  const defined = new Map<string, unknown>();
  const win: { customCards?: Array<Record<string, unknown>> } = {};
  g.HTMLElement = FakeHTMLElement;
  g.customElements = { get: (t: string) => defined.get(t), define: (t: string, c: unknown) => void defined.set(t, c), whenDefined: (t: string) => Promise.resolve(defined.get(t)) };
  g.window = win;
  g.document = { createElement: (tag: string) => new FakeNode(tag) };
  return { defined, window: win };
}

/** A hosted card stand-in: records the configuration it was given and the last hass it received. */
export class FakeChild extends FakeNode {
  config: unknown = null;
  hass: unknown = undefined;
  setConfig(c: unknown): void {
    this.config = c;
  }
}
