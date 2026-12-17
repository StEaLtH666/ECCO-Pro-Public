// Build script for the ECCO Strategy Card.
//
// Bundles src/ecco-strategy-card.ts into one dependency-free browser file, dist/ecco-strategy-card.js (the same HACS "plugin" /
// Lovelace resource shape as the sibling cards). The settings, and the one build-time plugin, are in build.config.mjs.
//
// Usage:
//   node build.mjs          one-off production build (minified)
//   node build.mjs --watch  rebuild on change, unminified, with inline sourcemap

import { build, context } from "esbuild";
import { options } from "./build.config.mjs";

const watch = process.argv.includes("--watch");
const o = { ...options, minify: !watch, sourcemap: watch ? "inline" : false };

if (watch) {
  const ctx = await context(o);
  await ctx.watch();
  console.log("Watching for changes...");
} else {
  await build(o);
  console.log("Built dist/ecco-strategy-card.js");
}
