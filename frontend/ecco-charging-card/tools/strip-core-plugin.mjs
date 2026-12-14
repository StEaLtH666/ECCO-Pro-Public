// esbuild plugin: the PURE CORE of the status strip card, without its custom element.
//
// The Charging card must never fall below the status strip (UI_SPEC 3.3.4: "the model first calls deriveStatus and takes the more severe
// of the two"), so it imports deriveStatus and the closed word tables from ecco-status-strip-card.js. That file is one module whose last
// section defines and REGISTERS the strip's custom element at import time. Bundled whole, the Charging card would register a copy of the
// strip card whenever its own bundle loaded first, and the strip's own (newer) bundle would then find the tag taken: the safety card
// would be a stale copy that nobody installed. So the bundle carries only sections 1 to 4 (constants, parsing, text tables, derivation),
// cut at the banner of section 5. The node tests import the real file, where customElements does not exist and the registration is guarded.
//
// Fails loudly (a build error, never a silent full import) when the banner is not found.
import { readFileSync } from "node:fs";

export const STRIP_CORE_MARKER = /^\/\/ =+\r?\n\/\/ 5\. renderers/m;

/** The strip source up to (not including) the banner of section 5. Throws when the banner is missing. */
export function stripCoreSource(source) {
  const m = STRIP_CORE_MARKER.exec(source);
  if (!m) throw new Error("ecco-charging-card build: the section 5 banner of ecco-status-strip-card.js was not found, so the pure core cannot be cut out (do not bundle the whole strip card)");
  return source.slice(0, m.index);
}

export function stripCorePlugin() {
  return {
    name: "ecco-strip-core",
    setup(build) {
      build.onLoad({ filter: /ecco-status-strip-card[\\/]ecco-status-strip-card\.js$/ }, (args) => {
        const source = readFileSync(args.path, "utf8");
        return { contents: stripCoreSource(source), loader: "js" };
      });
    },
  };
}
