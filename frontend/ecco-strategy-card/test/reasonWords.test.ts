// Reason words: every code is checked against the contract and the integration source (read again on every run), an unknown code shows the honest
// fallback, and every string of the table passes the Production word lint.
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import path from "node:path";
import { test } from "node:test";
import { lintCopy } from "../../ecco-design/src/wording.ts";
import {
  BINDING_CODES,
  EXACT_CODES,
  FAMILY_PREFIXES,
  UNKNOWN_CONDITION,
  UNKNOWN_REASON,
  allReasonStrings,
  bindingWords,
  conditionWords,
  isKnownCode,
  reasonWords,
  safeCode,
  wordsSource,
} from "../src/model/reasonWords.ts";
import { repoRoot } from "./support.ts";

const SRC_DIR = path.join(repoRoot, "intelligence");
const sources = readdirSync(SRC_DIR)
  .filter((f) => f.endsWith(".py"))
  .map((f) => readFileSync(path.join(SRC_DIR, f), "utf8"));
const allSource = sources.join("\n");

// The places the integration puts a code that reaches a published entity: a reason, a blocker, a finding, a withheld item.
const CTX = /(?:Reason\(\s*|blocks\.code\(\s*\w+\s*,\s*|blocks\.block\(\s*\w+\s*,\s*|finding\(\s*|_f\(\s*|withheld_item\(\s*\w+\s*,\s*|withheld_forecast\(\s*\w+\s*,\s*|reason_codes\s*=\s*\(\s*|\bcode\s*=\s*|"code"\s*:\s*|Blocker\(\s*|_insufficient\(\s*\w+\s*,\s*\w+\s*,\s*)(["'])([A-Z][A-Z0-9_]{2,})\1/g;

function publishedCodes(): string[] {
  const out = new Set<string>();
  for (const text of sources) for (const m of text.matchAll(CTX)) out.add(m[2] as string);
  return [...out].sort();
}

test("the scan finds the integration's codes (so the coverage test below cannot pass by finding nothing)", () => {
  const codes = publishedCodes();
  assert.ok(codes.length > 150, `found ${codes.length}`);
  for (const must of ["TARGET", "SHORTFALL", "OVERNIGHT_LEARNED", "TECHNICAL_MIN_OVERRIDES_USER_RESERVE", "TARIFF_NOT_VERIFIED", "TOU_NO_GRID_SLOT", "HISTORY_GAP", "CHARGE_WINDOW_UNKNOWN"]) {
    assert.ok(codes.includes(must), must);
  }
});

test("coverage: every code the integration can publish has words (an exact entry, a pattern or a family), never the fallback", () => {
  const unknown = publishedCodes().filter((c) => !isKnownCode(c));
  assert.deepEqual(unknown, []);
});

test("no stale entry: every exact code of the table is a code the integration source really contains", () => {
  const missing = EXACT_CODES.filter((c) => !allSource.includes(`"${c}"`) && !allSource.includes(`'${c}'`));
  assert.deepEqual(missing, []);
});

test("every code the specification proposed is in the table with words that say what the source says", () => {
  const proposed = [
    "TARGET", "SHORTFALL", "CHARGE_WINDOW_LIMIT", "CONSERVATIVE_DEMAND_DEFAULT", "RETAIN_BATTERY", "PV_CREDIT_IGNORED", "SOC_NOT_FRESH", "WINDOW_NOT_OPEN", "CHANGED",
    "OVERNIGHT_LEARNED", "PRIOR_BLENDED", "REGIME_UNKNOWN", "REGIME_INSUFFICIENT_RECENT", "REGIME_LOW_RECENT", "REGIME_HIGH_RECENT", "INSUFFICIENT_HISTORY", "CONSERVATIVE_DEFAULT",
  ];
  for (const c of proposed) {
    assert.equal(wordsSource(c), "exact", c);
    assert.ok(allSource.includes(`"${c}"`), `${c} is in the integration source`);
    assert.equal(reasonWords(c).known, true);
  }
  assert.deepEqual([...BINDING_CODES].sort(), ["CHARGE_WINDOW", "DEMAND", "DESIRED_MORNING_SOC", "MAX_SOC", "NO_DEMAND_EVIDENCE", "RESERVE"]);
  for (const b of BINDING_CODES) assert.ok(allSource.includes(`"${b}"`), `binding ${b} is in the integration source`);
});

test("the specification's wording for the codes it proposed is kept where it was right", () => {
  assert.match(reasonWords("OVERNIGHT_LEARNED").words, /learned from your recent nights/);
  assert.match(reasonWords("PV_CREDIT_IGNORED").words, /solar is not counted on/);
  assert.match(reasonWords("CHARGE_WINDOW_LIMIT").words, /window is too short/);
  assert.equal(bindingWords("DEMAND"), "tomorrow's use");
  assert.equal(bindingWords("RESERVE"), "your reserve");
  assert.equal(bindingWords("NO_DEMAND_EVIDENCE"), "no history of your use yet");
  assert.equal(bindingWords("SOMETHING_NEW"), null);
  assert.equal(bindingWords(null), null);
});

test("an unknown code reads the honest fallback, with the code printed and nothing guessed", () => {
  const w = reasonWords("BRAND_NEW_CODE");
  assert.equal(w.known, false);
  assert.equal(w.tier, 1, "an unknown code is shown, never silent");
  assert.equal(w.words, UNKNOWN_REASON.replace("{code}", "BRAND_NEW_CODE"));
  assert.match(w.words, /ECCO Intelligence gave a reason this card does not know \(BRAND_NEW_CODE\)\./);
  assert.equal(wordsSource("BRAND_NEW_CODE"), "fallback");
  assert.equal(conditionWords("BRAND_NEW_CODE").known, false);
  assert.equal(conditionWords("BRAND_NEW_CODE").text, UNKNOWN_CONDITION.replace("{code}", "BRAND_NEW_CODE").replace(/\.$/, ""));
  // fixture-only and malformed codes
  assert.equal(reasonWords("SYNTHETIC_FIXTURE").known, false);
  for (const bad of [null, undefined, 42, "lower_case", "", "A", "X".repeat(80), "SENSOR.ECCO_X", "<script>"]) {
    const r = reasonWords(bad);
    assert.equal(r.known, false);
    assert.match(r.words, /\(unreadable code\)/);
  }
  assert.equal(safeCode("OK_CODE_1"), "OK_CODE_1");
  assert.equal(safeCode("not a code"), "unreadable code");
});

test("a pattern code (a decision number, a named input) has words; a family code is a tier 2 note naming its topic", () => {
  assert.equal(wordsSource("DECISION_D3_OPEN"), "pattern");
  assert.match(reasonWords("DECISION_D3_OPEN").words, /site decision has not been recorded/);
  assert.equal(wordsSource("DECISION_D8_INVALID"), "pattern");
  assert.equal(wordsSource("STALE_BATTERY_SOC"), "pattern");
  assert.equal(wordsSource("HISTORY_BRAND_NEW"), "family");
  const f = reasonWords("HISTORY_BRAND_NEW");
  assert.equal(f.tier, 2);
  assert.equal(f.topic, "your usage history");
  assert.equal(conditionWords("HISTORY_BRAND_NEW").text, "a check on your usage history did not pass");
  assert.ok(FAMILY_PREFIXES.includes("TARIFF_"));
});

test("tiers: plan reasons are tier 1, data limits tier 2 with a topic, bookkeeping tier 3", () => {
  assert.equal(reasonWords("SHORTFALL").tier, 1);
  assert.equal(reasonWords("OUTLIERS_CLIPPED").tier, 2);
  assert.ok(reasonWords("OUTLIERS_CLIPPED").topic);
  assert.equal(reasonWords("TOU_CLAIM_UNCERTAIN").tier, 3);
  assert.equal(reasonWords("PUBLISHED_TEXT_REDACTED").tier, 3);
});

test("a blocker clause reads as a clause: lower case start, no full stop", () => {
  for (const c of ["WINDOW_OVER", "DEMAND_NOT_AVAILABLE", "INPUT_EXPIRING", "TARIFF_GAP", "DECISION_D1_OPEN"]) {
    const t = conditionWords(c).text;
    assert.equal(t, t.charAt(0).toLowerCase() + t.slice(1), c);
    assert.ok(!t.endsWith("."), c);
  }
});

test("every string of the table passes the Production word lint (ASCII, at most 200 characters, no technical word, no entity id)", () => {
  assert.deepEqual(lintCopy(allReasonStrings()), []);
  for (const w of allReasonStrings()) assert.ok(w.length <= 200 && /^[\x20-\x7e]*$/.test(w), w);
});
