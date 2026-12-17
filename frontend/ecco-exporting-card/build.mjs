// Build script for the ECCO Exporting Card.
//
// Bundles src/ecco-exporting-card.ts into one dependency-free browser file at dist/ecco-exporting-card.js (the same HACS "plugin" shape as
// the Energy Actions card: one <script type="module"> a user adds as a dashboard resource). The bundle holds ECCO's own source (this card,
// the session kit, the pure modules it imports from the Energy Actions card and the design package) plus Lit.
//
// `lit` is aliased to THIS package's copy, so the session kit (whose own folder may hold another copy of Lit) and the card share one Lit.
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
  entryPoints: ["src/ecco-exporting-card.ts"],
  outfile: "dist/ecco-exporting-card.js",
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
  console.log("Built dist/ecco-exporting-card.js");
}
