// The three read-only panels: Solar trust, the Morning report and the Road to everyday use. Each is built only from sensors that exist now; an unreadable input is said
// in words and never drawn as a calm figure. No control, no link, no call. Every loop here has a fixed bound.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { productionViolations } from "../../ecco-design/src/wording.ts";
import { COPY } from "../src/copy.ts";
import { normaliseConfig, ROAD_FEATURES, VIEWS } from "../src/config.ts";
import { ASK_ANSWER_WITHIN_MIN, attemptedWindow, classifyResult, gentleNow } from "../src/model/panels.ts";
import type { RoadInput } from "../src/model/panels.ts";
import { renderCard } from "../src/view/dock.ts";
import { ENTITIES, NOW, SLUG, baseStates, config, model, richAdvice, s, statesWith, templateToString, textNodes, textOf } from "./support.ts";
import type { StrategyConfig } from "../src/config.ts";
import type { StrategyModel } from "../src/model/strategy.ts";
import type { States } from "../../ecco-design/src/types.ts";

const GENTLE_IDS = {
  gentle_automation: "input_boolean.ecco_gentle_automation_enabled",
  gentle_unattended: "input_boolean.ecco_gentle_unattended_allowed",
  gentle_readiness: "sensor.ecco_readiness_gentle",
  gentle_readiness_held: "sensor.ecco_readiness_gentle_display",
  gentle_scheduler: "automation.ecco_gentle_nightly_start",
} as const;
const NIGHTLY = { nightly_last_result: "input_text.ecco_nightly_last_result", nightly_last_attempt: "input_text.ecco_nightly_last_attempt", solar_accuracy: "sensor.ecco_solar_accuracy", solar_dampening: "sensor.ecco_intent_pv_dampening" } as const;
const cfg = (view: string, over: Record<string, unknown> = {}, ents: Record<string, string> = {}) => config({ view, entities: { ...ENTITIES, ...GENTLE_IDS, ...NIGHTLY, ...ents }, ...over });
const READY: States = {
  [GENTLE_IDS.gentle_automation]: s("on"),
  [GENTLE_IDS.gentle_unattended]: s("on"),
  [GENTLE_IDS.gentle_readiness]: s("UNATTENDED_READY", { attended_blockers: "NONE", unattended_blockers: "NONE" }),
  [GENTLE_IDS.gentle_scheduler]: s("on"),
};
const render = (m: StrategyModel, c: StrategyConfig) => {
  const markup = templateToString(renderCard(m, c, () => undefined));
  return { markup, text: textOf(markup), nodes: textNodes(markup) };
};
const lintAll = (name: string, r: { markup: string; nodes: string[] }): void => {
  assert.doesNotMatch(r.markup, /<button|<a[ >]|callService|@click/, name);
  assert.ok(!/\b(?:sensor|binary_sensor|input_[a-z]+|switch|button|script|automation)\.[a-z0-9_]{3,}/.test(r.markup), `${name}: an entity id reached the markup`);
  for (const node of r.nodes) {
    assert.deepEqual(productionViolations(node), [], `${name}: "${node}"`);
    assert.ok(node.length <= 260, `${name}: too long: ${node}`);
    assert.ok(/^[\x20-\x7e]*$/.test(node), `${name}: not ASCII: ${node}`);
    assert.ok(!/undefined|NaN|\[object|\{[a-zA-Z]+\}/.test(node), `${name}: unfilled value in "${node}"`);
  }
};
const epoch = (iso: string): string => String(Date.parse(iso) / 1000);

test("the views exist and the road block is checked by name", () => {
  for (const v of ["tonight", "solar", "morning", "road"]) assert.ok((VIEWS as readonly string[]).includes(v), v);
  assert.deepEqual([...ROAD_FEATURES], ["gentle", "free_power", "dump", "solar"]);
  const ok = normaliseConfig({ type: "custom:ecco-strategy-card", view: "road", road: { gentle: { proof: "Supervised test passed on 22 Dec.", next: "First attended night." } } });
  assert.equal(ok.road.gentle.proof, "Supervised test passed on 22 Dec.");
  assert.equal(ok.road.dump.proof, null);
  for (const [bad, re] of [
    [{ nope: {} }, /road.nope is not a known feature/],
    [{ gentle: { proofs: "x" } }, /road.gentle.proofs is not a known option/],
    [{ gentle: "text" }, /must be a mapping/],
    [{ gentle: { proof: "caf\u00e9" } }, /plain ASCII/],
    [{ gentle: { proof: "x".repeat(201) } }, /at most 200/],
    [{ gentle: { next: 5 } }, /plain ASCII/],
  ] as const) assert.throws(() => normaliseConfig({ type: "custom:ecco-strategy-card", view: "road", road: bad }), re);
  assert.equal(normaliseConfig({ type: "custom:ecco-strategy-card", view: "road", road: { gentle: { proof: "" } } }).road.gentle.proof, null);
  for (const k of ["nightly_last_result", "nightly_last_attempt", "solar_accuracy", "solar_dampening", "nightly_next_start"]) assert.equal(normaliseConfig({ type: "custom:ecco-strategy-card", entities: { [k]: "sensor.x" } }).entities[k as "solar_accuracy"], "sensor.x");
});

test("other views build no panel", () => {
  for (const v of ["both", "today", "tomorrow", "tomorrow-dock", "tonight"]) assert.equal(model(baseStates(NOW), cfg(v)).panel, null, v);
});

// ---- Solar trust --------------------------------------------------------------------------------------------------------------------------

test("Solar trust: today's made-so-far against its forecast, tomorrow's one corrected figure, and no accuracy claim without a record", () => {
  const m = model(richAdvice(baseStates(NOW)), cfg("solar"));
  assert.ok(m.panel && m.panel.kind === "solar");
  if (!m.panel || m.panel.kind !== "solar") return;
  const p = m.panel.solar;
  assert.match(p.headline, /^Tomorrow's solar is 9\.8 kWh, corrected by ECCO Intelligence\.$/);
  assert.deepEqual(p.tiles.map((t) => t.key), ["solar", "forecast-today", "solar", "accuracy", "dampening"]);
  assert.equal(p.tiles[0]?.label, COPY.solarTrust.todaySoFar);
  assert.equal(p.tiles[0]?.figure.n, "0.4");
  assert.equal(p.tiles[1]?.figure.n, "3.8");
  assert.equal(p.tiles[1]?.kindLabel, "Forecast");
  assert.equal(p.tiles[2]?.figure.n, "9.8");
  // the accuracy sensor is configured here but not published: unreadable, never a good score
  const acc = p.tiles[3];
  assert.equal(acc?.figure.hasValue, false);
  assert.equal(acc?.sub, COPY.solarTrust.accuracyUnreadable);
  assert.deepEqual(p.facts.map((f) => f.label), [COPY.solarTrust.confidence, COPY.solarTrust.intelligence, COPY.solarTrust.quality, ""]);
});

test("Solar trust: not configured is 'not measured yet'; a published record shows as reported; a broken record is unreadable", () => {
  const none = model(baseStates(NOW), config({ view: "solar", entities: { ...ENTITIES } }));
  const accNone = (none.panel as { kind: "solar"; solar: { tiles: { key: string; figure: { hasValue: boolean }; sub: string }[] } }).solar.tiles.find((t) => t.key === "accuracy");
  assert.equal(accNone?.figure.hasValue, false);
  assert.equal(accNone?.sub, COPY.solarTrust.accuracyNone);
  for (const [state, want] of [["87", "87"], ["87.6", "88"], ["0", "0"], ["100", "100"]] as const) {
    const m = model({ ...baseStates(NOW), [NIGHTLY.solar_accuracy]: s(state) }, cfg("solar"));
    const t = (m.panel as { kind: "solar"; solar: { tiles: { key: string; figure: { n: string; unit: string; hasValue: boolean }; kindLabel: string | null }[] } }).solar.tiles.find((x) => x.key === "accuracy");
    assert.deepEqual([t?.figure.n, t?.figure.unit, t?.kindLabel], [want, "%", "Reported"], state);
  }
  for (const bad of ["unavailable", "unknown", "250", "-3", "good", ""]) {
    const m = model({ ...baseStates(NOW), [NIGHTLY.solar_accuracy]: s(bad) }, cfg("solar"));
    const t = (m.panel as { kind: "solar"; solar: { tiles: { key: string; figure: { hasValue: boolean }; sub: string }[] } }).solar.tiles.find((x) => x.key === "accuracy");
    assert.equal(t?.figure.hasValue, false, bad);
    assert.equal(t?.sub, COPY.solarTrust.accuracyUnreadable, bad);
  }
});

test("Solar trust: the correction in use is the share of the forecast ECCO counts on; a factor outside 0 to 1 or an unreadable one is not shown as a share", () => {
  const dampening = (state: string | undefined) => {
    const over: States = state === undefined ? {} : { [NIGHTLY.solar_dampening]: s(state) };
    const m = model({ ...baseStates(NOW), ...over }, cfg("solar"));
    return (m.panel as { kind: "solar"; solar: { tiles: { key: string; figure: { n: string; unit: string; hasValue: boolean }; kindLabel: string | null; sub: string }[] } }).solar.tiles.find((x) => x.key === "dampening");
  };
  for (const [state, want] of [["0.85", "85"], ["1.00", "100"], ["1", "100"], ["0", "0"], ["0.756", "76"]] as const) {
    const t = dampening(state);
    assert.deepEqual([t?.figure.n, t?.figure.unit, t?.kindLabel], [want, "%", "Reported"], state);
  }
  for (const bad of ["unavailable", "unknown", "1.5", "-0.1", "high", "", undefined]) {
    const t = dampening(bad);
    assert.equal(t?.figure.hasValue, false, String(bad));
    assert.equal(t?.sub, COPY.solarTrust.dampeningUnreadable, String(bad));
  }
  // not configured: no tile at all (an older dashboard is unchanged)
  const none = model(baseStates(NOW), config({ view: "solar", entities: { ...ENTITIES } }));
  assert.equal((none.panel as { kind: "solar"; solar: { tiles: { key: string }[] } }).solar.tiles.some((x) => x.key === "dampening"), false);
});

test("Solar trust: no corrected figure says so plainly; no figure at all says none is counted on", () => {
  const blocked = model(statesWith("all_open_blocked", NOW), cfg("solar"));
  const hb = (blocked.panel as { kind: "solar"; solar: { headline: string } }).solar.headline;
  assert.match(hb, /^Tomorrow's solar is 4\.4 kWh from the weather services\. It has not been corrected\.$/);
  const bare: States = { ...baseStates(NOW) };
  delete bare[ENTITIES.solar_tomorrow];
  delete bare["sensor.ecco_intel_pv_tomorrow"];
  const gone = model(bare, cfg("solar"));
  assert.equal((gone.panel as { kind: "solar"; solar: { headline: string } }).solar.headline, COPY.solarTrust.headlineNone);
  const noToday: States = { ...baseStates(NOW), [ENTITIES.solar_today]: s("unavailable") };
  const t = (model(noToday, cfg("solar")).panel as { kind: "solar"; solar: { tiles: { key: string; figure: { hasValue: boolean }; sub: string }[] } }).solar.tiles.find((x) => x.key === "forecast-today");
  assert.equal(t?.figure.hasValue, false);
});

test("Solar trust renders with the one advice-only sentence, no control and clean Production wording", () => {
  for (const [name, states] of [["corrected", richAdvice(baseStates(NOW))], ["blocked", statesWith("all_open_blocked", NOW)], ["paused", statesWith("paused", NOW)], ["stale", statesWith("stale", NOW)]] as const) {
    for (const surface of ["flat", "dock"]) {
      const c = cfg("solar", { surface });
      const r = render(model(states, c), c);
      assert.match(r.markup, /data-panel="solar"/, name);
      assert.equal((r.text.match(/Advice only:/g) ?? []).length, 1, `${name}: the advice sentence once`);
      lintAll(`${name}/${surface}`, r);
    }
  }
});

// ---- Morning report -----------------------------------------------------------------------------------------------------------------------

const AT_NIGHT = epoch("2030-01-16T00:30:00Z");
const morning = (over: States, c = cfg("morning"), now = NOW) => {
  const m = model({ ...baseStates(now), ...READY, ...over }, c, now);
  assert.ok(m.panel && m.panel.kind === "morning");
  return (m.panel as { kind: "morning"; morning: ReturnType<typeof Object> & { headline: string; who: { kind: string; word: string }; resultLine: string | null; tiles: { key: string; figure: { n: string; unit: string; hasValue: boolean }; sub: string }[]; note: string } }).morning;
};

test("Morning report: a recent start by ECCO says so, with who controlled it, the window and the battery", () => {
  const p = morning({ [NIGHTLY.nightly_last_result]: s("STARTED - the guarded start reports the lease active (requested by the nightly schedule)"), [NIGHTLY.nightly_last_attempt]: s(AT_NIGHT) });
  assert.equal(p.headline, COPY.morning.headlineRan);
  assert.deepEqual(p.who, { kind: "ecco", word: COPY.morning.whoWords.ecco });
  assert.equal(p.resultLine, COPY.morning.resultStarted, "the package's own sentence (it names the lease) is replaced by plain words");
  const by = Object.fromEntries(p.tiles.map((t) => [t.key, t]));
  assert.equal(by.window?.figure.n, "00:30");
  assert.equal(by.battery?.figure.n, "57");
  assert.equal(by.battery?.sub, "Gentle target 80 %.");
  assert.equal(by.bought?.figure.n, "7.3");
  assert.equal(by.charged?.figure.n, "5.3");
  assert.equal(by.bought?.sub, COPY.morning.sinceMidnight);
  assert.equal(p.note, COPY.morning.sinceMidnightNote);
});

test("Morning report: a night ECCO did not start says why in the package's plain words, and the inverter is the one that charged", () => {
  const p = morning({ [NIGHTLY.nightly_last_result]: s("SKIPPED MISSED - The scheduled start fell before Home Assistant started, so it was NOT started late. The inverter's own cheap-rate charge is not affected."), [NIGHTLY.nightly_last_attempt]: s(AT_NIGHT) });
  assert.equal(p.headline, COPY.morning.headlineNotStarted);
  assert.deepEqual(p.who, { kind: "inverter", word: COPY.morning.whoWords.inverter });
  assert.match(p.resultLine ?? "", /^Gentle was not started: The scheduled start fell before Home Assistant started/);
  const other = morning({ [NIGHTLY.nightly_last_result]: s("BLOCKED R_START_X - the request was refused and needs the owner"), [NIGHTLY.nightly_last_attempt]: s(AT_NIGHT) });
  assert.equal(other.headline, COPY.morning.headlineNotStarted);
  assert.doesNotMatch(other.resultLine ?? "", /R_START_X/, "a code is never printed");
});

test("Morning report: an old result is never last night's; no attempt ever recorded says no start was recorded", () => {
  const old = morning({ [NIGHTLY.nightly_last_result]: s("STARTED - x"), [NIGHTLY.nightly_last_attempt]: s(epoch("2030-01-13T00:30:00Z")) });
  assert.equal(old.headline, COPY.morning.headlineNoRecord);
  assert.equal(old.resultLine, null);
  assert.equal(old.tiles.some((t) => t.key === "window"), false, "an old window is not shown as last night's");
  const never = morning({ [NIGHTLY.nightly_last_result]: s(""), [NIGHTLY.nightly_last_attempt]: s("") });
  assert.equal(never.headline, COPY.morning.headlineNoRecord);
  // no attempt is recorded: nothing shows who charged, so the inverter's schedule is not named
  assert.deepEqual(never.who, { kind: "unknown", word: COPY.morning.whoWords.unknown });
  assert.doesNotMatch(never.headline, /inverter/i);
});

test("Morning report: an input that cannot be read, or is not set up, is said, and Gentle still running is said first", () => {
  for (const bad of ["unavailable", "unknown"]) {
    const p = morning({ [NIGHTLY.nightly_last_result]: s(bad), [NIGHTLY.nightly_last_attempt]: s(AT_NIGHT) });
    assert.equal(p.headline, COPY.morning.headlineUnreadable, bad);
    assert.equal(p.who.kind, "unknown");
  }
  assert.equal(morning({ [NIGHTLY.nightly_last_result]: s("STARTED - x"), [NIGHTLY.nightly_last_attempt]: s("not a number") }).headline, COPY.morning.headlineUnreadable);
  const missing = model({ ...baseStates(NOW), ...READY, [NIGHTLY.nightly_last_result]: s("STARTED - x") }, cfg("morning"));
  assert.equal((missing.panel as { kind: "morning"; morning: { headline: string } }).morning.headline, COPY.morning.headlineUnreadable, "the attempt record is missing from Home Assistant");
  const notSetUp = model({ ...baseStates(NOW), ...READY }, config({ view: "morning", entities: { ...ENTITIES, ...GENTLE_IDS } }));
  assert.equal((notSetUp.panel as { kind: "morning"; morning: { headline: string } }).morning.headline, COPY.morning.headlineNotSetUp);
  const running = morning({ [ENTITIES.gentle_active]: s("on"), [NIGHTLY.nightly_last_result]: s("STARTED - x"), [NIGHTLY.nightly_last_attempt]: s(AT_NIGHT) });
  assert.equal(running.headline, COPY.morning.headlineRunning);
});

test("Morning report: counters and the battery that cannot be read are Not available, never 0", () => {
  const p = morning({
    [NIGHTLY.nightly_last_result]: s("STARTED - x"), [NIGHTLY.nightly_last_attempt]: s(AT_NIGHT),
    [ENTITIES.energy_grid_import_today]: s("unavailable"), [ENTITIES.energy_battery_charge_today]: s("-1"), [ENTITIES.gentle_auto_inputs]: s("BAD;SOC_UNKNOWN;x"),
  });
  const by = Object.fromEntries(p.tiles.map((t) => [t.key, t]));
  for (const k of ["bought", "charged", "battery"]) assert.equal(by[k]?.figure.hasValue, false, k);
});

test("Morning report: classifyResult and attemptedWindow", () => {
  assert.equal(classifyResult("STARTED - anything").kind, "started");
  assert.equal(classifyResult("SKIPPED BY DESIGN HOLD_BATTERY - tonight Gentle charge was not started (an override is active); no retry").kind, "not_started");
  assert.equal(classifyResult("FIX INPUT TARGET - the plan was refused").kind, "not_started");
  assert.equal(classifyResult("something else").kind, "other");
  assert.match(classifyResult("SKIPPED MISSED - It was late").line, /^Gentle was not started: It was late\.$/);
  assert.equal(attemptedWindow(null, NOW, "Europe/London"), null);
  assert.equal(attemptedWindow("soon", NOW, "Europe/London"), null);
  assert.deepEqual(attemptedWindow(AT_NIGHT, NOW, "Europe/London"), { clock: "00:30", recent: true, later: false, ageMin: 100 });
  assert.deepEqual(attemptedWindow(epoch("2030-01-10T00:30:00Z"), NOW, "Europe/London"), { clock: "00:30", recent: false, later: false, ageMin: 8740 });
  // the night before last is not last night's, even though it is inside 36 hours (now is 07:00: last night's window is 6.5 hours back, the one before 30.5)
  const seven = Date.parse("2030-01-16T07:00:00Z");
  assert.equal(attemptedWindow(epoch("2030-01-16T00:30:00Z"), seven, "Europe/London")?.recent, true);
  assert.equal(attemptedWindow(epoch("2030-01-15T00:30:00Z"), seven, "Europe/London")?.recent, false);
  // the edges of last night: 18:00 the evening before counts, 17:59 does not; 08:00 this morning does not count
  assert.equal(attemptedWindow(epoch("2030-01-15T18:00:00Z"), seven, "Europe/London")?.recent, true);
  assert.equal(attemptedWindow(epoch("2030-01-15T17:59:00Z"), seven, "Europe/London")?.recent, false);
  assert.equal(attemptedWindow(epoch("2030-01-16T08:00:00Z"), Date.parse("2030-01-16T09:00:00Z"), "Europe/London")?.recent, false);
  // a daytime window is not a night
  assert.equal(attemptedWindow(epoch("2030-01-15T14:00:00Z"), seven, "Europe/London")?.recent, false);
  // in the evening, last night is still the night that ended this morning
  assert.equal(attemptedWindow(epoch("2030-01-16T00:30:00Z"), Date.parse("2030-01-16T20:00:00Z"), "Europe/London")?.recent, true);
  assert.equal(attemptedWindow(epoch("2030-01-17T00:30:00Z"), NOW, "Europe/London")?.recent, false, "a window in the future is not last night");
  // a window that began after last night ended (08:00 or later today) is a later window, never last night's; one still in the future is neither
  const noon = Date.parse("2030-01-16T14:00:00Z");
  assert.deepEqual(attemptedWindow(epoch("2030-01-16T12:00:00Z"), noon, "Europe/London"), { clock: "12:00", recent: false, later: true, ageMin: 120 });
  assert.equal(attemptedWindow(epoch("2030-01-16T08:00:00Z"), noon, "Europe/London")?.later, true);
  assert.equal(attemptedWindow(epoch("2030-01-16T07:59:00Z"), noon, "Europe/London")?.later, false);
  assert.equal(attemptedWindow(epoch("2030-01-16T16:00:00Z"), noon, "Europe/London")?.later, false, "a window that has not begun is not later yet");
});

test("Morning report renders with no control and clean Production wording", () => {
  for (const [name, over] of [
    ["started", { [NIGHTLY.nightly_last_result]: s("STARTED - x"), [NIGHTLY.nightly_last_attempt]: s(AT_NIGHT) }],
    ["skipped", { [NIGHTLY.nightly_last_result]: s("SKIPPED MISSED - The scheduled start fell before Home Assistant started, so it was NOT started late."), [NIGHTLY.nightly_last_attempt]: s(AT_NIGHT) }],
    ["unreadable", { [NIGHTLY.nightly_last_result]: s("unavailable"), [NIGHTLY.nightly_last_attempt]: s(AT_NIGHT) }],
  ] as const) {
    const c = cfg("morning");
    const r = render(model({ ...baseStates(NOW), ...READY, ...over }, c), c);
    assert.match(r.markup, /data-panel="morning"/, name);
    lintAll(name, r);
  }
});

// ---- Morning report: the failure results, who controlled it, the pending text, a replaced record, plain words ----------------------------------------------

const NIGHTLY_YAML = new URL("../../../home-assistant/packages/ecco_gentle_nightly.yaml", import.meta.url);

/** The first words of every text the nightly start package writes into its result helper, read from the package itself (bounded scan, no network). */
function writtenResultPrefixes(): string[] {
  const lines = readFileSync(NIGHTLY_YAML, "utf8").split(/\r?\n/);
  assert.ok(lines.length > 100 && lines.length < 20000, "the nightly package was read");
  const found = new Set<string>();
  const indentOf = (l: string): number => l.length - l.trimStart().length;
  for (let i = 0; i < lines.length; i += 1) {
    if (!/^\s*entity_id:\s*input_text\.ecco_nightly_last_result\s*$/.test(lines[i] ?? "")) continue;
    let v = -1;
    for (let j = i + 1; j <= i + 4 && j < lines.length; j += 1) if (/^\s*value:/.test(lines[j] ?? "")) { v = j; break; }
    if (v < 0) continue;
    const first = (lines[v] ?? "").replace(/^\s*value:\s*/, "");
    const block: string[] = [first];
    if (/^[>|][-+]?\s*$/.test(first)) {
      block.length = 0;
      for (let k = v + 1; k < lines.length && k < v + 12; k += 1) {
        const l = lines[k] ?? "";
        if (l.trim() !== "" && indentOf(l) <= indentOf(lines[v] ?? "")) break;
        block.push(l);
      }
    }
    for (const seg of block.join("\n").replace(/\{%-?[^%]*-?%\}/g, "\n").split("\n")) {
      const c = seg.trim().replace(/^["']?(?:\{\{\s*\(?\s*)?["']?/, "");
      const m = /^[A-Z]+(?: [A-Z]+)*/.exec(c);
      if (m && m[0].length >= 5) found.add(m[0]);
    }
  }
  return [...found].sort();
}

test("Morning report: every first word the nightly package writes is a known kind, so a new one fails here (STARTED, SKIPPED, SKIPPED BY DESIGN, GAVE UP, FIX INPUT, BLOCKED, ASKED)", () => {
  const written = writtenResultPrefixes();
  for (const must of ["STARTED", "SKIPPED", "SKIPPED BY DESIGN", "GAVE UP", "FIX INPUT", "BLOCKED"]) assert.ok(written.some((w) => w === must || w.startsWith(`${must} `)), `the package no longer writes ${must}: update this test and the card together`);
  const KNOWN: Record<string, string> = { STARTED: "started", SKIPPED: "not_started", "GAVE UP": "not_started", "FIX INPUT": "not_started", BLOCKED: "not_started", ASKED: "pending" };
  for (const w of written) {
    const first = Object.keys(KNOWN).find((k) => w === k || w.startsWith(`${k} `));
    assert.ok(first !== undefined, `the package writes the result "${w} ..." that the Morning report does not know: classify it before wiring the view`);
    const kind = classifyResult(`${w} X_CODE - Plain words.`).kind;
    assert.equal(kind, KNOWN[first as string], w);
  }
  // the card's own table agrees on the codes it must never print and on the two results that are not a start
  assert.equal(classifyResult("GAVE UP for tonight - the request was refused (R_BUS_BUSY) and one retry was refused too; the inverter's own cheap-rate charge is not affected").kind, "not_started");
  assert.equal(classifyResult("ASKED - waiting for the answer").kind, "pending");
  assert.equal(classifyResult("RETRYING - something new").kind, "other", "an unknown first word is never read as a start or as a plain failure");
});

test("Morning report: GAVE UP for tonight is a night that was not started, said so, with its reason and without its code", () => {
  const gaveUp = "GAVE UP for tonight - the request was refused (R_BUS_BUSY) and one retry was refused too; the inverter's own cheap-rate charge is not affected";
  const p = morning({ [NIGHTLY.nightly_last_result]: s(gaveUp), [NIGHTLY.nightly_last_attempt]: s(AT_NIGHT) });
  assert.equal(p.headline, COPY.morning.headlineNotStarted);
  assert.notEqual(p.headline, COPY.morning.headlineUnreadable);
  assert.equal(p.resultLine, "Gentle was not started: The request was refused and one retry was refused too; the inverter's own cheap-rate charge is not affected.");
  assert.doesNotMatch(p.resultLine ?? "", /R_BUS_BUSY|\(/);
});

test("Morning report: the pending text says ECCO asked and nothing more, and an old pending text is never last night's", () => {
  const pending = morning({ [NIGHTLY.nightly_last_result]: s("ASKED - waiting for the answer"), [NIGHTLY.nightly_last_attempt]: s(AT_NIGHT) });
  assert.equal(pending.headline, COPY.morning.headlineAsked);
  assert.deepEqual(pending.who, { kind: "unknown", word: COPY.morning.whoWords.unknown });
  assert.equal(pending.resultLine, COPY.morning.resultAsked);
  assert.doesNotMatch(`${pending.headline} ${pending.resultLine}`, /started Gentle last night|inverter/i, "asking is not starting");
  const old = morning({ [NIGHTLY.nightly_last_result]: s("ASKED - waiting for the answer"), [NIGHTLY.nightly_last_attempt]: s(epoch("2030-01-13T00:30:00Z")) });
  assert.equal(old.headline, COPY.morning.headlineNoRecord);
  assert.equal(old.resultLine, null);
});

test("Morning report: ASKED inside the answer time is an attempt under way; after it no answer came; either way it is never a start and never last night's start", () => {
  const ASKED = "ASKED - waiting for the answer";
  const unknown = { kind: "unknown", word: COPY.morning.whoWords.unknown };
  const at = (iso: string, attempt = AT_NIGHT) => morning({ [NIGHTLY.nightly_last_result]: s(ASKED), [NIGHTLY.nightly_last_attempt]: s(attempt) }, cfg("morning"), Date.parse(iso));
  // 10 minutes after the window began: under way
  const under = at("2030-01-16T00:40:00Z");
  assert.equal(under.headline, COPY.morning.headlineAskedNow);
  assert.equal(under.resultLine, COPY.morning.resultAskedNow);
  assert.deepEqual(under.who, unknown);
  assert.match(under.headline, /waiting for the answer/);
  assert.doesNotMatch(`${under.headline} ${under.resultLine}`, /started Gentle|was not started|inverter|no answer was recorded/i, "an attempt under way claims nothing yet");
  // the edge: exactly the answer time is still under way, one minute more is not
  const edgeMs = Date.parse("2030-01-16T00:30:00Z") + ASK_ANSWER_WITHIN_MIN * 60000;
  assert.equal(at(new Date(edgeMs).toISOString()).headline, COPY.morning.headlineAskedNow);
  assert.equal(at(new Date(edgeMs + 60000).toISOString()).headline, COPY.morning.headlineAsked);
  assert.equal(at(new Date(edgeMs + 60000).toISOString()).resultLine, COPY.morning.resultAsked);
  // the answer time covers the longest start delay the package takes (60 minutes) and its own run (11 minutes)
  assert.ok(ASK_ANSWER_WITHIN_MIN >= 60 + 11);
  // the morning after: no answer was recorded, still nobody is named and nothing is credited
  const next = at("2030-01-16T07:00:00Z");
  assert.equal(next.headline, COPY.morning.headlineAsked);
  assert.deepEqual(next.who, unknown);
  // a window that has not begun yet is not an attempt under way and not last night's
  const future = at("2030-01-16T00:10:00Z");
  assert.equal(future.headline, COPY.morning.headlineNoRecord);
  assert.equal(future.resultLine, null);
  // the pending text is never a start: with ECCO's own earlier STARTED text gone, no case names ECCO as the one who started it
  for (const iso of ["2030-01-16T00:31:00Z", "2030-01-16T01:30:00Z", "2030-01-16T05:00:00Z", "2030-01-16T07:59:00Z"]) {
    const p = at(iso);
    assert.notEqual(p.who.kind, "ecco", iso);
    assert.notEqual(p.headline, COPY.morning.headlineRan, iso);
  }
  // under way, rendered: no control, clean Production wording
  const c = cfg("morning");
  const r = render(model({ ...baseStates(Date.parse("2030-01-16T00:40:00Z")), ...READY, [NIGHTLY.nightly_last_result]: s(ASKED), [NIGHTLY.nightly_last_attempt]: s(AT_NIGHT) }, c, Date.parse("2030-01-16T00:40:00Z")), c);
  assert.match(r.text, /waiting for the answer/);
  lintAll("asked under way", r);
});

test("Morning report: while Gentle still runs only a recorded start names ECCO; a pending text, a failure or an old start never does", () => {
  const unknown = { kind: "unknown", word: COPY.morning.whoWords.unknown };
  const run = (result: string, attempt = AT_NIGHT) => morning({ [ENTITIES.gentle_active]: s("on"), [NIGHTLY.nightly_last_result]: s(result), [NIGHTLY.nightly_last_attempt]: s(attempt) });
  assert.deepEqual(run("STARTED - x").who, { kind: "ecco", word: COPY.morning.whoWords.ecco });
  for (const r of ["ASKED - waiting for the answer", "SKIPPED NOT_READY - Gentle was not ready", "GAVE UP for tonight - the request was refused (R_BUS_BUSY)", "BLOCKED R_X - no", "something else"]) {
    const p = run(r);
    assert.equal(p.headline, COPY.morning.headlineRunning, r);
    assert.deepEqual(p.who, unknown, r);
  }
  // a start from the night before last, with Gentle running now, is not last night's either
  assert.deepEqual(run("STARTED - x", epoch("2030-01-13T00:30:00Z")).who, unknown);
});

test("Morning report: the inverter's own schedule is named only when nothing else explains the night", () => {
  const at = (result: string, now = NOW) => morning({ [NIGHTLY.nightly_last_result]: s(result), [NIGHTLY.nightly_last_attempt]: s(AT_NIGHT) }, cfg("morning"), now);
  const inverter = { kind: "inverter", word: COPY.morning.whoWords.inverter };
  const unknown = { kind: "unknown", word: COPY.morning.whoWords.unknown };
  assert.deepEqual(at("SKIPPED MISSED - The scheduled start fell before Home Assistant started.").who, inverter);
  assert.deepEqual(at("SKIPPED NOT_READY - Gentle is not ready for a scheduled start (NOT_READY; blockers PLAN_INVALID).").who, inverter);
  assert.deepEqual(at("BLOCKED R_START_X - the request was refused and needs the owner").who, inverter);
  assert.deepEqual(at("GAVE UP for tonight - the request was refused (R_BUS_BUSY)").who, inverter);
  // a session that was already open (the owner's, for example), or an override of his: not shown to be the schedule
  const open = at("SKIPPED ALREADY_ACTIVE - A lease, restore or operator decision is already open, so tonight's Gentle charge was not requested.");
  assert.equal(open.headline, COPY.morning.headlineNotStarted);
  assert.deepEqual(open.who, unknown);
  assert.equal(open.resultLine, "Gentle was not started: A charge session was already open.", "the package's own sentence names a lease: the card's plain sentence is used instead");
  for (const r of ["SKIPPED BY DESIGN HOLD_BATTERY - tonight Gentle charge was not started (an override is active); no retry", "SKIPPED SKIP_TONIGHT - Skip tonight is active.", "SKIPPED OVERRIDE_ACTIVE - A Hold battery is active."]) assert.deepEqual(at(r).who, unknown, r);
  // a window of today that began after last night ended has replaced the record: said, and nobody is named
  const noon = Date.parse("2030-01-16T14:00:00Z");
  const replaced = morning({ [NIGHTLY.nightly_last_result]: s("STARTED - x"), [NIGHTLY.nightly_last_attempt]: s(epoch("2030-01-16T12:00:00Z")) }, cfg("morning"), noon);
  assert.equal(replaced.headline, COPY.morning.headlineReplaced);
  assert.deepEqual(replaced.who, unknown);
  assert.equal(replaced.resultLine, null, "the old STARTED text is not shown as last night's");
  assert.equal(replaced.tiles.some((x) => x.key === "window"), false);
});

test("Morning report: the package speaks of tonight's charge, the report is read the next morning: it says that night's, and a sentence that needed a word swap uses the card's plain sentence", () => {
  const line = (t: string): string => classifyResult(t).line;
  assert.equal(line("SKIPPED NOT_READY - Gentle is not ready (NOT_READY), so tonight's Gentle charge was not requested."), "Gentle was not started: Gentle is not ready, so that night's Gentle charge was not requested.");
  assert.equal(line("SKIPPED BY DESIGN HOLD_BATTERY - tonight Gentle charge was not started (an override is active); no retry"), "Gentle was not started: That night's Gentle charge was not started (an override is active); no retry.");
  // an override that is called Skip tonight keeps its name: only "tonight's Gentle charge" is the night
  assert.match(line("SKIPPED OVERRIDE_ACTIVE - A Hold battery or Skip tonight override is active, so tonight's Gentle charge was not requested."), /Skip tonight override is active, so that night's Gentle charge was not requested\.$/);
  // the recovery latch sentence is rewritten by the word swap into an awkward one: the card's own sentence is used, and it keeps the unreadable case
  assert.equal(line("SKIPPED RECOVERY_LATCH - The ECCO recovery latch is set or cannot be read, so tonight's Gentle charge was not requested."), "Gentle was not started: A recovery was waiting to be cleared, or its state could not be read.");
  for (const t of ["SKIPPED NOT_READY - x, so tonight's Gentle charge was not requested.", "SKIPPED BY DESIGN HOLD_BATTERY - tonight Gentle charge was not started"]) assert.doesNotMatch(line(t), /\btonight\b/i, t);
});

test("Morning report: the codes of the package never reach the screen, and every real failure text passes the Production wording check", () => {
  const texts = [
    "SKIPPED NOT_READY - Gentle is not ready for a scheduled start (UNATTENDED_NOT_READY; blockers LIVE_NOT_MATCH,OWNER_NOT_PRESENT), so tonight's Gentle charge was not requested.",
    "GAVE UP for tonight - the request was refused (R_BUS_BUSY) and one retry was refused too; the inverter's own cheap-rate charge is not affected",
    "BLOCKED R_START_X - the request was refused and needs the owner (or the reason is not known, which is treated as blocking); no retry",
    "FIX INPUT TARGET - the plan was refused; no retry until the input changes",
    "SKIPPED RECOVERY_LATCH - The ECCO recovery latch is set or cannot be read, so tonight's Gentle charge was not requested.",
    "SKIPPED START_SCRIPT_UNAVAILABLE - The guarded Gentle start script is not available or is already running, so tonight's Gentle charge was not requested.",
    "SKIPPED NOT_READY - Gentle is not ready for a scheduled start (NOT_READY; blockers LIVE_NOT_MATCH,OWNER_NOT_PRESENT,PLAN_INV",
    "BLOCKED R_START_X - the request was refused by R_BUS_BUSY and needs the owner",
  ];
  for (const text of texts) {
    const c = classifyResult(text);
    assert.equal(c.kind, "not_started", text);
    assert.doesNotMatch(c.line, /\b[A-Z][A-Z0-9]*_[A-Z0-9_]+\b|\(\s*\)/, `a code or an empty bracket reached the line: ${c.line}`);
    assert.equal(c.line.split("(").length, c.line.split(")").length, `a bracket is left open: ${c.line}`);
    assert.deepEqual(productionViolations(c.line), [], c.line);
    assert.ok(c.line.length <= 200 && /^[\x20-\x7e]*$/.test(c.line), c.line);
    const conf = cfg("morning");
    const r = render(model({ ...baseStates(NOW), ...READY, [NIGHTLY.nightly_last_result]: s(text), [NIGHTLY.nightly_last_attempt]: s(AT_NIGHT) }, conf), conf);
    lintAll(text.slice(0, 30), r);
    assert.match(r.text, /Gentle was not started/);
  }
  assert.equal(classifyResult(texts[0] as string).line, "Gentle was not started: Gentle is not ready for a scheduled start, so that night's Gentle charge was not requested.");
  assert.equal(classifyResult(texts[6] as string).line, "Gentle was not started: Gentle is not ready for a scheduled start.", "a bracket cut off by the 250 character limit is dropped");
});

// ---- Road to everyday use -------------------------------------------------------------------------------------------------------------------

const ROAD = { gentle: { proof: "Supervised 60 A test passed on 22 Dec.", next: "First attended night." }, free_power: { next: "Supervised session." } };
const road = (over: States, c = cfg("road", { road: ROAD })) => {
  const m = model({ ...baseStates(NOW), ...over }, c);
  assert.ok(m.panel && m.panel.kind === "road");
  return (m.panel as { kind: "road"; road: { rows: { feature: string; name: string; now: string; nowTone: string; proof: string | null; next: string | null }[]; note: string } }).road;
};

test("Road: four features, what each does now from the live sensors, and the written proof and next step carried through as written", () => {
  const r = road(READY);
  assert.deepEqual(r.rows.map((x) => [x.feature, x.name]), [["gentle", "Gentle Charging"], ["free_power", "Free Power"], ["dump", "Dump to Grid"], ["solar", "Solar Intelligence"]]);
  assert.equal(r.rows[0]?.now, COPY.road.gentle.ecco);
  assert.equal(r.rows[0]?.proof, "Supervised 60 A test passed on 22 Dec.");
  assert.equal(r.rows[0]?.next, "First attended night.");
  assert.equal(r.rows[1]?.proof, null);
  assert.equal(r.rows[1]?.next, "Supervised session.");
  assert.equal(r.rows[2]?.proof, null);
  assert.equal(r.rows[1]?.now, COPY.road.session.idle);
  assert.match(r.rows[3]?.now ?? "", /Advice only\.$/);
  assert.equal(r.note, COPY.road.recordedNote);
});

test("Road: Gentle by who starts it; running now; settings that cannot be read are Not known, never a promise", () => {
  assert.equal(road({ ...READY, [GENTLE_IDS.gentle_automation]: s("off") }).rows[0]?.now, COPY.road.gentle.inverter);
  assert.equal(road({ ...READY, [GENTLE_IDS.gentle_scheduler]: s("off") }).rows[0]?.now, COPY.road.gentle.needsYou);
  assert.equal(road({ ...READY, [GENTLE_IDS.gentle_automation]: s("unavailable") }).rows[0]?.now, COPY.road.gentle.unknown);
  assert.equal(road({ ...READY, [ENTITIES.gentle_active]: s("on") }).rows[0]?.now, COPY.road.gentle.running);
  assert.equal(road({ ...READY, [ENTITIES.gentle_active]: s("unavailable") }).rows[0]?.now, COPY.road.gentle.unknown);
  const attended = road({ ...READY, [GENTLE_IDS.gentle_readiness]: s("ATTENDED_READY", { attended_blockers: "NONE", unattended_blockers: "UNATTENDED_NOT_ALLOWED" }) }).rows[0];
  assert.equal(attended?.now, COPY.road.gentle.attended);
});

test("Road: a start that is only a check at the opening is never worded as a certainty; each reason has its own words", () => {
  const input = (why: "ready" | "attended" | "pending" | "attended_pending"): RoadInput => ({ cfg: cfg("road"), src: { running: { on: [], unreadable: [], notSetUp: false } }, advice: "idle", gentleStart: { who: "ecco", why }, gentleRunning: false } as unknown as RoadInput);
  const said = (["ready", "attended", "pending", "attended_pending"] as const).map((w) => gentleNow(input(w)).text);
  assert.equal(new Set(said).size, 4, "four reasons, four sentences");
  assert.equal(said[0], COPY.road.gentle.ecco);
  assert.equal(said[1], COPY.road.gentle.attended);
  assert.equal(said[2], COPY.road.gentle.pending);
  assert.equal(said[3], COPY.road.gentle.attendedPending);
  for (const w of [said[2], said[3]]) assert.match(w as string, /only if it is ready/);
  for (const w of said) assert.doesNotMatch(w, /each night\.$|starts it each night/, "no sentence claims a regular nightly start before one has happened");
  for (const w of said) assert.deepEqual(productionViolations(w), [], w);
});

test("Road: Free Power and Dump to Grid by their schedule and running flag; unreadable is Not known", () => {
  const armed: States = { ...READY, [ENTITIES.free_power_armed]: s("on"), [ENTITIES.free_power_start]: s("2030-01-17 12:00:00"), [ENTITIES.free_power_duration]: s("60") };
  assert.equal(road(armed).rows[1]?.now, COPY.road.session.armed);
  assert.equal(road({ ...armed, [ENTITIES.free_power_active]: s("on") }).rows[1]?.now, COPY.road.session.running);
  assert.equal(road({ ...READY, [ENTITIES.free_power_armed]: s("unavailable") }).rows[1]?.now, COPY.road.session.unknown);
  assert.equal(road({ ...READY, [ENTITIES.dump_active]: s("unknown") }).rows[2]?.now, COPY.road.session.unknown);
  assert.equal(road({ ...READY, [ENTITIES.dump_active]: s("on") }).rows[2]?.now, COPY.road.session.running);
});

test("Road: the solar row follows Intelligence's own state", () => {
  const states = (f: "paused" | "stale" | "all_open_blocked" | "starting") => ({ ...statesWith(f, NOW), ...READY });
  const rows = (st: States) => (model(st, cfg("road", { road: ROAD })).panel as { kind: "road"; road: { rows: { now: string }[] } }).road.rows[3]?.now ?? "";
  assert.match(rows(states("paused")), /^Paused\./);
  assert.match(rows(states("stale")), /^Advice is out of date\./);
  assert.match(rows(states("all_open_blocked")), /^Blocked/);
  assert.match(rows(states("starting")), /^Not enough data yet\./);
});

test("Road renders with the written lines labelled as recorded, an honest line where nothing is written, no control and clean wording", () => {
  const c = cfg("road", { road: ROAD });
  const r = render(model({ ...baseStates(NOW), ...READY }, c), c);
  assert.match(r.markup, /data-panel="road"/);
  assert.match(r.text, /Recorded proof Supervised 60 A test passed on 22 Dec\./);
  assert.match(r.text, new RegExp(`Recorded proof ${COPY.road.noProof.replace(".", "\\.")}`));
  assert.match(r.text, /Next step First attended night\./);
  assert.ok(r.text.includes(COPY.road.recordedNote));
  lintAll("road", r);
  // a card with nothing written still says so for all four
  const bare = cfg("road");
  const rb = render(model({ ...baseStates(NOW), ...READY }, bare), bare);
  assert.equal((rb.text.match(new RegExp(COPY.road.noProof.replace(".", "\\."), "g")) ?? []).length, 4);
  assert.equal((rb.text.match(new RegExp(COPY.road.noNext.replace(".", "\\."), "g")) ?? []).length, 4);
  assert.ok(SLUG.length > 0);
});

test("a panel view with no time zone says why and draws no panel", () => {
  for (const v of ["solar", "morning", "road"]) {
    const c = cfg(v);
    const m = { ...model(baseStates(NOW), c), ready: false, notice: COPY.notes.noTimeZone, panel: null } as StrategyModel;
    const r = render(m, c);
    assert.ok(r.text.includes(COPY.notes.noTimeZone), v);
    assert.doesNotMatch(r.markup, /data-panel=/, v);
  }
});
