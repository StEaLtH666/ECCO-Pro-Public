// A fake DOM that supports the REGION path of the status strip: a shadow root whose skeleton holds `data-region` elements, each a
// recording node (innerHTML writes counted, attributes kept, never recreated), plus a host with attributes. The string-only fake of
// fakedom.mjs has no querySelector, which is how the strip knows to use its whole-string path there.
export function installRegionDom() {
  const defs = {};
  class Node {
    constructor(name) { this.name = name; this.attrs = {}; this.writes = 0; this._html = ''; this.id = Math.random(); }
    set innerHTML(v) { this._html = v; this.writes += 1; }
    get innerHTML() { return this._html; }
    setAttribute(k, v) { this.attrs[k] = String(v); }
    removeAttribute(k) { delete this.attrs[k]; }
    getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; }
    get hidden() { return 'hidden' in this.attrs; }
  }
  globalThis.HTMLElement = class {
    constructor() { this._attrs = {}; }
    setAttribute(k, v) { this._attrs[k] = String(v); }
    getAttribute(k) { return k in this._attrs ? this._attrs[k] : null; }
    removeAttribute(k) { delete this._attrs[k]; }
    attachShadow() {
      const regions = {};
      const root = {
        _skeleton: '', regions, listeners: {}, builds: 0,
        set innerHTML(v) {
          this._skeleton = v; this.builds += 1;
          for (const k of Object.keys(regions)) delete regions[k];
          for (const m of v.matchAll(/data-region="([a-z0-9]+)"/g)) regions[m[1]] = new Node(m[1]);
        },
        get innerHTML() {
          return `${this._skeleton.replace(/data-region="[a-z0-9]+"[^>]*>/g, '>')}`
            + Object.entries(regions).map(([n, r]) => `<!--${n}${Object.entries(r.attrs).map(([k, v]) => ` ${k}="${v}"`).join('')}-->${r.innerHTML}`).join('');
        },
        querySelector(sel) { const m = /\[data-region="([a-z0-9]+)"\]/.exec(sel); return m ? regions[m[1]] || null : null; },
        addEventListener(type, fn) { (this.listeners[type] = this.listeners[type] || []).push(fn); },
        click(target, trusted = true) { for (const fn of this.listeners.click || []) fn({ isTrusted: trusted, target }); },
      };
      this.shadowRoot = root;
      return root;
    }
  };
  globalThis.customElements = { get: (t) => defs[t], define: (t, c) => { defs[t] = c; } };
  globalThis.window = { customCards: [] };
  return { defs };
}
