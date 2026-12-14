// Motion helpers (UI_SPEC 3.0 item 6, design system 11). The stylesheets own every loop and stop it under prefers-reduced-motion and
// data-ecco-motion="off"; this module has only the one thing a card must do in script: register the `--ecco-n` custom property ONCE if
// it uses `.ecco-count` (a rolling integer for a NON-safety figure; a safety value never rolls). `@property` inside a shadow root is
// ignored by the browser, so the registration happens at document level through CSS.registerProperty.
//
// Several cards each bundle their own copy of this module, so "once" cannot be a module flag: a second registration of the same
// name throws, and that throw is read as "already registered", not as an error.

export interface CssRegistry {
  registerProperty?: (definition: { name: string; syntax: string; inherits: boolean; initialValue: string }) => void;
}

export const COUNT_PROPERTY = "--ecco-n";

const done = new WeakSet<object>();

/**
 * Register `--ecco-n` as a non-inheriting integer (initial value 0) on `css` (pass the global `CSS`). Returns true when the property is
 * registered now or already was, false when the browser cannot register it (then the figure simply does not roll: the true text is
 * always in the DOM, so nothing is lost).
 */
export function registerCountProperty(css: CssRegistry | null | undefined): boolean {
  if (!css || typeof css.registerProperty !== "function") return false;
  if (done.has(css)) return true;
  try {
    css.registerProperty({ name: COUNT_PROPERTY, syntax: "<integer>", inherits: false, initialValue: "0" });
  } catch {
    // another copy of this module (another card's bundle) registered it first: that is the state we want
  }
  done.add(css);
  return true;
}
