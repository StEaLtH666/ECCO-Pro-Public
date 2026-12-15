// A minimal DOM for the element tests: elements that record attributes, children and text, a shadow root whose innerHTML is a markup STRING
// (querySelector answers one persistent node per selector, as the card asks for them after it sets the markup), a `document`, and a
// custom element registry. Enough to prove the card's behaviour without a browser; the real DOM is proven in the Chrome rig tests.
const camel = (s) => s.replace(/-([a-z])/g, (_m, c) => c.toUpperCase());

export class FakeNode {
  constructor(tag) {
    this.localName = tag;
    this.tagName = tag.toUpperCase();
    this.attrs = {};
    this.dataset = {};
    this.children = [];
    this.parentNode = null;
    this.hidden = false;
    this.textContent = '';
    this.className = '';
    this.listeners = {};
  }
  setAttribute(k, v) { this.attrs[k] = String(v); if (k.startsWith('data-')) this.dataset[camel(k.slice(5))] = String(v); }
  getAttribute(k) { return Object.prototype.hasOwnProperty.call(this.attrs, k) ? this.attrs[k] : null; }
  removeAttribute(k) { delete this.attrs[k]; }
  appendChild(c) { this.children.push(c); c.parentNode = this; return c; }
  removeChild(c) { this.children = this.children.filter((x) => x !== c); c.parentNode = null; return c; }
  addEventListener(t, fn) { (this.listeners[t] = this.listeners[t] || []).push(fn); }
  closest(sel) {
    // [data-act] only: the one selector the card uses
    const m = /^\[data-([a-z-]+)\]$/.exec(sel);
    for (let n = this; n; n = n.parentNode) if (m && n.attrs['data-' + m[1]] !== undefined) return n;
    return null;
  }
}

export function installFakeDom() {
  const defs = {};
  const doc = { createElement: (t) => new FakeNode(t) };
  const nodes = {};
  class Root {
    constructor() { this._html = ''; this.listeners = {}; this.ownerDocument = doc; }
    set innerHTML(v) {
      this._html = v;
      for (const k of Object.keys(nodes)) delete nodes[k];
    }
    get innerHTML() { return this._html; }
    querySelector(sel) {
      if (!(sel in nodes)) {
        const n = new FakeNode('x');
        if (sel === '[data-region="body"]') n.hidden = /data-region="body" hidden/.test(this._html);
        if (sel === '.toggle') n.attrs['aria-expanded'] = /aria-expanded="true"/.test(this._html) ? 'true' : 'false';
        nodes[sel] = n;
      }
      return nodes[sel];
    }
    addEventListener(type, fn) { (this.listeners[type] = this.listeners[type] || []).push(fn); }
    /** A click on a node (the target carries its own closest). */
    click(target) { for (const fn of this.listeners.click || []) fn({ isTrusted: true, target }); }
  }
  const roots = [];
  globalThis.HTMLElement = class {
    constructor() { this._attrs = {}; }
    attachShadow() { const r = new Root(); roots.push(r); this.shadowRoot = r; return r; }
    setAttribute(k, v) { this._attrs[k] = String(v); }
    getAttribute(k) { return Object.prototype.hasOwnProperty.call(this._attrs, k) ? this._attrs[k] : null; }
    getBoundingClientRect() { return { width: this._width || 0 }; }
  };
  globalThis.customElements = { get: (t) => defs[t], define: (t, c) => { defs[t] = c; } };
  globalThis.window = { customCards: [] };
  globalThis.document = doc;
  return { defs, roots, nodes, doc };
}

/** A stand-in for the card helper, the registry and matchMedia: what the card's environment gives it. */
export function fakeEnv({ matches = () => true, defined = () => true } = {}) {
  const created = [];
  const late = {};
  const defd = new Set();
  const listeners = {};
  const env = {
    created,
    listeners,
    loadCardHelpers: async () => ({
      createCardElement: async (cfg) => {
        const el = new FakeNode(cfg.type.startsWith('custom:') ? cfg.type.slice(7) : 'hui-' + cfg.type + '-card');
        el.config = cfg;
        el.hass = undefined;
        created.push(el);
        return el;
      },
    }),
    isDefined: (t) => defd.has(t) || defined(t),
    whenDefined: (t) => new Promise((res) => { (late[t] = late[t] || []).push(res); }),
    define: (t) => { defd.add(t); (late[t] || []).forEach((r) => r()); },
    createElement: (t) => new FakeNode(t),
    delay: () => new Promise((r) => r('timeout')),
    matches: (q) => matches(q),
    listen: (q, fn) => { (listeners[q] = listeners[q] || []).push(fn); return () => { listeners[q] = (listeners[q] || []).filter((x) => x !== fn); }; },
    fire: (q) => (listeners[q] || []).forEach((fn) => fn()),
  };
  return env;
}

export const tick = () => new Promise((r) => setTimeout(r, 0));
