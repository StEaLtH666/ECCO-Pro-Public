// The text lint of UI_SPEC 6.4 over the kit's one copy file, and the strings the deck gives verbatim.
import { test } from "node:test";
import assert from "node:assert/strict";
import { lintCopy } from "../../ecco-design/src/wording.ts";
import * as copy from "../src/copy.ts";

/**
 * One row of the deck used to trip the heuristic "never advise a raise": R_RAISE_NO_HEADROOM (UI_SPEC 5.1.5) says "...room to raise the current safely.
 * Nothing was changed." It REPORTS what the dongle did; it advises nothing. UI3 (lane D request A4b, lane B deviation 13): the lint now treats a negated or
 * descriptive "raise the current" ("no room to raise", "will not raise") as a report, so the row passes the lint as the deck gives it and the exemption this
 * file carried is gone: no kit string needs one.
 */
test("every string of the kit's copy file passes the Production lint (ASCII, 200 characters, no forbidden word, no entity id, '80 %'), with no exemption at all", () => {
  assert.deepEqual(lintCopy({ ...copy }), []);
});

test("the row that needed the exemption is still the deck's words, and an instruction to raise the current is still flagged", () => {
  assert.match(String(copy.REFUSALS.R_RAISE_NO_HEADROOM), /raise the current/);
  assert.deepEqual(lintCopy({ REFUSALS: { R_RAISE_NO_HEADROOM: String(copy.REFUSALS.R_RAISE_NO_HEADROOM) } }), []);
  assert.deepEqual(lintCopy({ x: "Raise the current now." }), ["copy.x: advises-action: Raise the current"]);
});

test("no kit string names an entity, a register, a lease or the retired wording", () => {
  const flat = JSON.stringify({ ...copy });
  for (const bad of ["ecco_", "binary_sensor", "register", "snapshot", "SOC", "TOU", "Fallback", "Known-Good", "V1", "Partial protection"]) {
    assert.equal(flat.includes(bad), false, bad);
  }
  // whole words only: "lease" is inside "please", and the firmware's token OTHER_LEASE is a key, never printed
  assert.equal(/\b(?:lease|leases)\b/i.test(JSON.stringify(Object.values({ ...copy }))), false, "the word lease");
});

test("the safety sentences are the deck's, word for word", () => {
  assert.equal(copy.CAPTIONS.startTwoSteps, "Start takes two steps: Arm, then Start now. The arm works once. The dongle checks again and can still refuse.");
  assert.equal(copy.CAPTIONS.settingsSaved, "Your original settings are saved when it starts and put back when it ends.");
  assert.equal(copy.LABELS.endRestore, "End and restore settings");
  assert.equal(copy.LABELS.confirmTap, "Tap again to confirm.");
  assert.equal(copy.CAPTIONS.armedLine, "Armed. Ready to start.");
  assert.equal(copy.INTERLOCK.gentle, "Gentle Charging holds the inverter.");
});
