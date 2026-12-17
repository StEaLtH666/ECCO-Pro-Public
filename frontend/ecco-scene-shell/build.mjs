// Build script for the ECCO scene shell.
//
// Bundles src/ecco-scene-shell.ts into one dependency-free browser module at dist/ecco-scene-shell.js (the HACS "plugin" /
// Lovelace resource shape). Deterministic: same sources and lockfile give byte-identical output (test/build.test.ts), so a bundle
// hash identifies a source state exactly. Hash bundles over LF-normalised content (core.autocrlf makes a checkout CRLF).
// The options (and the one plugin, which keeps the status strip's own registration out of this bundle) live in tools/bundle-options.mjs.
//
//   node build.mjs          production build (minified)
//   node build.mjs --watch  rebuild on change, unminified, inline sourcemap

import { build, context } from "esbuild";
import { makeOptions } from "./tools/bundle-options.mjs";

const watch = process.argv.includes("--watch");
const options = makeOptions({ watch });

if (watch) {
  const ctx = await context(options);
  await ctx.watch();
  console.log("Watching for changes...");
} else {
  await build(options);
  console.log("Built dist/ecco-scene-shell.js");
}
