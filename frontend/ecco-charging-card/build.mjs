// Build script for the ECCO Charging Card.
//
// Bundles src/entry.ts (the card and the Free Power slot) into one dependency-free browser file at dist/ecco-charging-card.js, the same HACS "plugin" (Lovelace
// resource) shape as the sibling cards: one <script type="module"> file, no build step on the user's side.
//
// Usage:
//   node build.mjs          one-off production build (minified)
//   node build.mjs --watch  rebuild on change, unminified, with inline sourcemap

import { build, context } from "esbuild";
import { fileURLToPath } from "node:url";
import path from "node:path";
import { stripCorePlugin } from "./tools/strip-core-plugin.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));

const watch = process.argv.includes("--watch");

const options = {
  entryPoints: ["src/entry.ts"], // the card plus the session kit's Free Power panel in its master slot (UI3)
  outfile: "dist/ecco-charging-card.js",
  bundle: true,
  format: "esm",
  target: ["es2021"],
  minify: !watch,
  sourcemap: watch ? "inline" : false,
  legalComments: "eof",
  plugins: [stripCorePlugin()],
  // `lit` is THIS package's copy, so the session kit (whose own folder may hold another copy) and the card share one Lit (UI3)
  alias: { lit: path.join(here, "node_modules", "lit") },
};

if (watch) {
  const ctx = await context(options);
  await ctx.watch();
  console.log("Watching for changes...");
} else {
  await build(options);
  console.log("Built dist/ecco-charging-card.js");
}
