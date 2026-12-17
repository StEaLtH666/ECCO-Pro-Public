import test from "node:test";
import assert from "node:assert/strict";
import { lintCopy, outdatedPhrases, productionViolations, productionWords } from "../src/wording.ts";

test("the swap table of UI_SPEC 5.3 and data map 3.7, one row each (mid-sentence, so the case of the replacement is as written)", () => {
  const rows: Array<[string, string]> = [
    ["when lease is active", "when a charge session is open"],
    ["lease is open", "A charge session is open"],
    ["when lease ends", "when the charge ends"],
    ["set register 230 to 60 A", "set charge current to 60 A"],
    ["a durable record", "a saved inverter settings"],
    ["the snapshot", "the saved inverter settings"],
    ["the import ceiling", "the house import limit"],
    ["the recovery latch", "the recovery waiting to be cleared"],
    ["the dead-man", "the 5-minute safety timer"],
    ["the SHADOW mode", "the advice only mode"],
    ["at 80%", "at 80 %"],
    ["Grid ticks of the TOU slots", "Grid tick of each time slot"],
  ];
  for (const [from, want] of rows) assert.equal(productionWords(from), want, from);
});

test("source sentences that read well after the swap", () => {
  assert.equal(productionWords("Lease is active"), "A charge session is open");
  assert.equal(productionWords("Lease ends 05:30"), "The charge ends 05:30");
  assert.equal(productionWords("dead-man"), "5-minute safety timer");
  assert.equal(productionWords("Deadman"), "5-minute safety timer");
  assert.equal(productionWords("Snapshots are kept"), "Saved inverter settings are kept");
  assert.equal(productionWords("SHADOW"), "Advice only");
  assert.equal(productionWords("Done. SHADOW is on"), "Done. Advice only is on");
  assert.equal(productionWords("the SHADOW pill"), "the advice only pill");
  assert.equal(productionWords("shadow of a tree"), "shadow of a tree", "only the capitalised mode name is swapped");
  // the real sentence of the Gentle package (GS-01): the swap yields the instruction form of UI_SPEC 5.3
  assert.equal(
    productionWords("Check the Grid ticks of the TOU slots on the inverter display."),
    "Check the Grid tick of each time slot on the inverter display.",
  );
  assert.deepEqual(productionViolations(productionWords("Check the Grid ticks of the TOU slots on the inverter display.")), []);
});

test("percent spacing: 80% and 80 % and 80  % all become 80 %, once", () => {
  assert.equal(productionWords("80%"), "80 %");
  assert.equal(productionWords("80 %"), "80 %");
  assert.equal(productionWords("to 80% and 100% by 05:30"), "to 80 % and 100 % by 05:30");
});

test("productionWords is idempotent and never touches a clean sentence", () => {
  const clean = "Charging at 60 A (3.0 kW) towards 80 %.";
  assert.equal(productionWords(clean), clean);
  for (const s of ["lease ends 05:30 at 80%", "SHADOW dead-man snapshot"]) assert.equal(productionWords(productionWords(s)), productionWords(s));
});

test("productionViolations: each forbidden word of UI_SPEC 5.3 is found, case rules as written", () => {
  const bad = ["register", "Modbus", "a lease", "leases", "snapshot", "transaction", "watchdog", "SOC", "soc", "PV", "CT", "F4", "dead-man", "deadman", "SHADOW", "failback", "V1", "Known-Good", "Fallback", "TOU", "write-enable", "Profile V2", "Press END", "Force", "Accept"];
  for (const w of bad) {
    const v = productionViolations(`Something ${w} here.`);
    assert.ok(v.length > 0, `"${w}" must be flagged`);
  }
  // ordinary words that merely contain a forbidden one are fine
  for (const ok of ["The record is saved.", "Your reserve is a planning limit.", "Protection", "We accept your choice.", "by force", "Ending soon", "Each octopus", "Soccer", "PVC pipe is not here", "The Grid tick of each time slot"]) {
    assert.deepEqual(productionViolations(ok), [], ok);
  }
});

test("productionViolations: entity ids, ecco_, exclamation, non-ASCII, length, 80%", () => {
  assert.ok(productionViolations("See sensor.battery_power").some((x) => x.rule === "entity-id"));
  assert.ok(productionViolations("button.press_it now").some((x) => x.rule === "entity-id"));
  assert.ok(productionViolations("input_boolean.hold").some((x) => x.rule === "entity-id"));
  assert.ok(productionViolations("the ecco_thing").some((x) => x.rule === "ecco-substring"));
  assert.ok(productionViolations("Done!").some((x) => x.rule === "exclamation"));
  assert.ok(productionViolations("caf\u00e9").some((x) => x.rule === "not-ascii"));
  assert.ok(productionViolations("x".repeat(201)).some((x) => x.rule === "too-long"));
  assert.deepEqual(productionViolations("x".repeat(200)), []);
  assert.ok(productionViolations("to 80%").some((x) => x.rule === "percent-spacing"));
  assert.deepEqual(productionViolations("to 80 %"), []);
  assert.deepEqual(productionViolations("e.g. at 10.5 kW and 12.34p, GBP 0.43, version 1.2"), []);
});

test("advice to press END, Force, Accept or Start, or to raise a current, is found; the labelled buttons are not", () => {
  for (const s of ["Press END to stop.", "Tap Start to begin.", "Use Force now.", "click Accept", "Raise the current to 100 A.", "increase the limit", "Try Start again"]) {
    assert.ok(productionViolations(s).some((x) => x.rule === "advises-action" || x.rule === "forbidden-word"), s);
  }
  for (const ok of ["Start now", "Arm", "Look at the inverter display.", "Untick Grid at the inverter display.", "The start time is 00:30.", "Charging starts at 00:30."]) {
    assert.deepEqual(productionViolations(ok), [], ok);
  }
});

test("outdatedPhrases: the AC-6 list is found in any mode (built from fragments, so this file does not carry them whole)", () => {
  const j = (...p: string[]): string => p.join("");
  const phrases = [j("Partial protection", " only"), j("can still", " be pressed"), j("firmware gate (a", " flash"), j("Fallback", " V1"), j("in ", "V1"), j("Known", "-Good"), j("OPEN THE SAFETY", " TAB"), j("Observe", " only"), j("Backup", " reserve"), j("failback", " shadow"), j("Stage", " A")];
  for (const p of phrases) assert.deepEqual(outdatedPhrases(`xx ${p} yy`), [p], p);
  assert.deepEqual(outdatedPhrases(`${j("backup", " RESERVE")} and ${j("FAILBACK", " Shadow")}`), [j("Backup", " reserve"), j("failback", " shadow")], "these two are matched in any case");
  assert.deepEqual(outdatedPhrases("Your reserve is a planning limit."), []);
  assert.deepEqual(outdatedPhrases("Stage 3 of 4"), []);
});

test("lintCopy walks strings, arrays and nested objects with a path, and skips functions", () => {
  const copy = { title: "All clear.", nested: { list: ["fine", "a lease here"], f: () => "SOC" }, n: 3 };
  assert.deepEqual(lintCopy(copy, "c"), ["c.nested.list[1]: forbidden-word: lease"]);
  assert.deepEqual(lintCopy({ a: "ok" }), []);
});

test("UI3 (lane D requests A4b, A4c): 'The lease is active' keeps its article and sentence case; a negated or descriptive 'raise the current' is not advice, an instruction still is", () => {
  assert.equal(productionWords("The lease is active at 60 A"), "A charge session is open at 60 A");
  assert.equal(productionWords("Stopped while the lease is open."), "Stopped while a charge session is open.");
  assert.equal(productionWords("when lease is active"), "when a charge session is open");
  for (const ok of ["ECCO will not raise the current.", "There is no room to raise the current.", "It can never raise the current by itself.", "ECCO cannot raise the reserve.", "Room to raise the current is 0 A."]) {
    assert.deepEqual(productionViolations(ok).filter((v) => v.rule === "advises-action"), [], ok);
  }
  for (const bad of ["Raise the current now.", "You can raise the current.", "Please increase the limit.", "Turn up the reserve."]) {
    assert.ok(productionViolations(bad).some((v) => v.rule === "advises-action"), bad);
  }
});
