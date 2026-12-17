// Build script for the ECCO Controls Card.
//
// Bundles src/ecco-controls-card.ts into one dependency-free browser file at dist/ecco-controls-card.js (one <script type="module"> a user
// adds as a dashboard resource). The bundle holds ECCO's own source (this card, the pure modules it imports from the Energy Actions card
// and the plan core, the design package) plus Lit.
//
// Usage:
//   node build.mjs          one-off production build (minified)
//   node build.mjs --watch  rebuild on change, unminified, with inline sourcemap

import { build, context } from "esbuild";
import { fileURLToPath } from "node:url";
import path from "node:path";

const here = path.dirname(fileURLToPath(import.meta.url));
const watch = process.argv.includes("--watch");

const options = {
  entryPoints: ["src/ecco-controls-card.ts"],
  outfile: "dist/ecco-controls-card.js",
  bundle: true,
  format: "esm",
  target: ["es2021"],
  minify: !watch,
  sourcemap: watch ? "inline" : false,
  legalComments: "eof",
  alias: { lit: path.join(here, "node_modules", "lit") },
};

if (watch) {
  const ctx = await context(options);
  await ctx.watch();
  console.log("Watching for changes...");
} else {
  await build(options);
  console.log("Built dist/ecco-controls-card.js");
}
