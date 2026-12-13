// A minimal DOM for the element tests: a custom element base class with a shadow root that records innerHTML and listeners.
export function installFakeDom() {
  const defs = {};
  const roots = [];
  globalThis.HTMLElement = class {
    attachShadow() {
      const root = {
        innerHTML: '',
        listeners: {},
        addEventListener(type, fn) { (this.listeners[type] = this.listeners[type] || []).push(fn); },
        click(target, trusted = true) { for (const fn of this.listeners.click || []) fn({ isTrusted: trusted, target }); },
      };
      roots.push(root);
      this.shadowRoot = root;
      return root;
    }
  };
  globalThis.customElements = { get: (t) => defs[t], define: (t, c) => { defs[t] = c; } };
  globalThis.window = { customCards: [] };
  return { defs, roots };
}

/** A click target that behaves like an element carrying data-act. */
export const actTarget = (act) => ({ closest: (sel) => (sel === '[data-act]' ? { dataset: { act } } : null) });
export const plainTarget = () => ({ closest: () => null });
