// Shared build settings of the ECCO Strategy Card (imported by build.mjs and by test/build.test.ts; running this file does nothing).
//
// The card imports the PURE reading functions of the Intelligence card (deriveModel, the guards, the closed word lists) so that both
// cards apply exactly the same null rule, validity rule and watchdog rule. That file also registers its own custom element and a
// card-picker entry when it is loaded in a browser. A strategy bundle must not register another card's element (the real
// Intelligence card is a separate resource and would then be shadowed by a copy), so the plugin below cuts that one registration
// block out of the imported text at bundle time. The cut is exact and tested (test/build.test.ts): it removes the block that follows
// the marker comment and nothing else. The Intelligence card's own file is never edited.
import { readFile } from "node:fs/promises";

export const INTELLIGENCE_FILTER = /ecco-intelligence-card[\\/]ecco-intelligence-card\.js$/;
export const REGISTRATION_MARKER = "// The only import-time side effect: register the element and the card picker entry.";

/** The Intelligence card text without its import-time registration block (everything from the marker to the end of the file). */
export function withoutRegistration(text) {
  const at = text.indexOf(REGISTRATION_MARKER);
  if (at < 0) throw new Error("ecco-strategy-card build: the registration marker of the Intelligence card was not found");
  return text.slice(0, at);
}

export const stripIntelligenceRegistration = {
  name: "strip-intelligence-registration",
  setup(b) {
    b.onLoad({ filter: INTELLIGENCE_FILTER }, async (args) => ({ contents: withoutRegistration(await readFile(args.path, "utf8")), loader: "js" }));
  },
};

export const options = {
  entryPoints: ["src/ecco-strategy-card.ts"],
  outfile: "dist/ecco-strategy-card.js",
  bundle: true,
  format: "esm",
  target: ["es2021"],
  plugins: [stripIntelligenceRegistration],
  legalComments: "eof",
};
