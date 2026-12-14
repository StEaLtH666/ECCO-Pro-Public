// The esbuild options of the scene shell, shared by build.mjs and test/build.test.ts.
//
// ONE special rule: the shell imports deriveStatus and validateConfig from the status strip card (the SAME model the strip uses, so data-stopped can
// never disagree with the strip). That file registers its own custom element and card-picker entry as an import-time side effect, its section 5
// holds the renderers and the specification stylesheet (about 100 KB the shell has its own copy of), and its section 6 holds the element class with
// the F4 service call. The plugin below keeps sections 1 to 4 (constants, parsing, text tables, derivation) and cuts everything from the banner of
// section 5, so the shell bundle never defines the strip's element, never contains its F4 call and does not carry the strip's stylesheet twice
// (UI3: before the strip restyle the renderers were small; now the stylesheet is part of section 5). The build FAILS if the banner is missing,
// so a restyle of that file is noticed.

import { readFileSync } from "node:fs";

export const STRIP_MARKER = /^\/\/ =+\r?\n\/\/ 5\. renderers/m;

export const cutStripRegistration = {
  name: "cut-strip-registration",
  setup(b) {
    b.onLoad({ filter: /ecco-status-strip-card[\\/]ecco-status-strip-card\.js$/ }, (args) => {
      const src = readFileSync(args.path, "utf8");
      const m = STRIP_MARKER.exec(src);
      if (!m) throw new Error("ecco-scene-shell build: the status strip's section 5 banner was not found; review how the shell imports deriveStatus.");
      // keep everything before the banner of section 5 (sections 1 to 4: constants, parsing, text tables, derivation)
      return { contents: src.slice(0, m.index), loader: "js" };
    });
  },
};

export function makeOptions({ watch = false, absWorkingDir } = {}) {
  return {
    entryPoints: ["src/ecco-scene-shell.ts"],
    outfile: "dist/ecco-scene-shell.js",
    bundle: true,
    format: "esm",
    target: ["es2021"],
    minify: !watch,
    sourcemap: watch ? "inline" : false,
    legalComments: "eof",
    logLevel: "warning",
    plugins: [cutStripRegistration],
    ...(absWorkingDir ? { absWorkingDir } : {}),
  };
}
