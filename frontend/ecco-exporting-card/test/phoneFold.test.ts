// HA7 (the owner's final dashboard decision of 16 Dec 2026): the Exporting start panel folds on a phone. What is proved here, and what each test would have done on the tree before this change:
//   - the option is opt-in and validated (before: `phone_fold` was ignored and nothing could fold);
//   - a card that is not a phone card, or not opted in, draws EXACTLY what it drew before, in every state, closed or open (before and after are the same code path: the trees are equal);
//   - at 390 px an idle, open card keeps its figures, its session status and its reserve sentence and puts the Dump to Grid panel (power, stop level, duration, Arm, Start) behind ONE heading
//     button whose status line says whether an export is running; the panel is not drawn while folded;
//   - every reason the controls must stay open (a session starting, scheduled, running, held, ending, owing a stop, refused, failed, unknown, a start answered, a setting on its way) holds them open
//     at 390 px, whatever the person tapped, and the session's own End and restore control is never in the folded part;
//   - the person's tap is kept for the page view, never beats a held state, and survives the width crossing 600 px;
//   - a hand-made mutant list: removing any one reason makes the rule test fail.
import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { PHONE_FOLD_BELOW_PX } from "../../ecco-design/src/phonefold.ts";
import type { StatesLike } from "../../ecco-session-kit/src/types.ts";
import { all, byAct, byData, fire, render, text } from "../../ecco-session-kit/test/support/walk.ts";
import type { El } from "../../ecco-session-kit/test/support/walk.ts";
import { normaliseConfig } from "../src/config.ts";
import { ExportingCore } from "../src/core.ts";
import { FOLD } from "../src/copy.ts";
import { exportFold } from "../src/model/fold.ts";
import type { ExportFold } from "../src/model/fold.ts";
import { CFG, CONTROL, DUMP, EXTRA, NOW, RECOVERY, RUNNING, TZ, ds, fakeHost, noTimers, states } from "./support/fixtures.ts";

const SRC = join(dirname(fileURLToPath(import.meta.url)), "..", "src");
const FOLD_CFG = { ...CFG, phone_fold: true } as const;

function open(s: StatesLike, cfg: Record<string, unknown> = FOLD_CFG, width: number | null = 390, master: boolean | null = true) {
  const host = fakeHost(s, NOW, TZ);
  const core = new ExportingCore(host, noTimers);
  core.setConfig(cfg);
  let w = width;
  core.widthPx = () => w;
  if (master !== null) core.userOpen = master;
  const tree = (): El => render(core.template());
  return { core, host, tree, setWidth: (x: number | null) => { w = x; } };
}

/** A serialisation of a tree, for the equality of two renders. */
function ser(e: El | string): string {
  if (typeof e === "string") return e;
  return `<${e.tag} ${JSON.stringify(e.attrs)} ${Object.keys(e.bound).sort().join(",")}>${e.children.map(ser).join("")}</${e.tag}>`;
}

const head = (t: El): El | undefined => byData(t, "data-pfold-toggle")[0];
const mode = (t: El): string | undefined => byData(t, "data-pfold")[0]?.attrs["data-pfold-mode"];
const panel = (t: El): El | undefined => byData(t, "data-panel", "dump")[0];

// every scene of the card: the tests of the card itself use the same table
const SCENES: Record<string, StatesLike> = {
  idle: states(),
  armed: states([[DUMP.write_enable, "on"]]),
  planned: states([[ds.armed, "on"], [ds.start, "2099-01-01 12:00:00"]]),
  running: states(RUNNING),
  held: states([[EXTRA.plan_export_hold!, "held", { held_by: ["prepare_power_cut"] }]]),
  heldArmed: states([[EXTRA.plan_export_hold!, "held", { held_by: ["prepare_power_cut"] }], [DUMP.write_enable, "on"]]),
  stopped: states([[DUMP.last_end_reason as string, "TELEMETRY LOST - failing closed"]]),
  needs_you: states([[DUMP.status, "OPERATOR DECISION REQUIRED - x"], [DUMP.snapshot_valid, "on"]]),
  unknown: states([[DUMP.active, "unavailable"]]),
  ending: states([[CONTROL, "ENDING"]]),
  failed: states([[CONTROL, "FAULT"]]),
  unreadableControl: states([[CONTROL, "unavailable"]]),
  recoveryOpen: states([[RECOVERY, "PENDING"]]),
  recoveryUnreadable: states([[RECOVERY, "unavailable"]]),
};

// ---- the option -----------------------------------------------------------------------------------------------------------------------------

test("phone_fold is opt-in: absent or false is kept as it is, true is kept, anything else is refused", () => {
  assert.equal(normaliseConfig(CFG).phone_fold, undefined);
  assert.equal(normaliseConfig({ ...CFG, phone_fold: false }).phone_fold, false);
  assert.equal(normaliseConfig({ ...CFG, phone_fold: true }).phone_fold, true);
  for (const bad of ["yes", 1, null, "true", {}]) assert.throws(() => normaliseConfig({ ...CFG, phone_fold: bad }), /phone_fold must be true or false/, String(bad));
});

// ---- R1 ---------------------------------------------------------------------------------------------------------------------------------------

test("R1: at 600, 768 and 1280 px, or with the width unknown, an opted-in card draws EXACTLY what a card without the option draws (every scene, the master closed and open)", () => {
  for (const [name, s] of Object.entries(SCENES)) {
    for (const master of [null, true, false]) {
      const plain = ser(open(s, CFG, null, master).tree());
      for (const w of [PHONE_FOLD_BELOW_PX, 768, 820, 1280, 1920, null]) assert.equal(ser(open(s, FOLD_CFG, w, master).tree()), plain, `${name} master=${master} at ${w}`);
      assert.ok(!plain.includes("ecco-pfold") && !plain.includes("data-pfold"), `${name}: no fold chrome in the plain tree`);
    }
  }
});

test("R1: at 390 px a card that is NOT opted in is also drawn as before; so is an opted-in card whose master is closed (there is no body to fold)", () => {
  for (const [name, s] of Object.entries(SCENES)) {
    assert.equal(ser(open(s, CFG, 390, true).tree()), ser(open(s, CFG, 1280, true).tree()), `${name}: not opted in`);
  }
  const closed = open(states(), FOLD_CFG, 390, false).tree();
  assert.equal(mode(closed), undefined);
  assert.equal(byData(closed, "data-section", "body").length, 0);
});

// ---- R2 ---------------------------------------------------------------------------------------------------------------------------------------

test("R2: an idle, open card at 390 px: the figures, the reserve sentence and the head stay; the Dump to Grid panel is behind ONE heading with the status line 'No export is running'", () => {
  const { tree } = open(states());
  const t = tree();
  assert.equal(mode(t), "folded");
  const h = head(t) as El;
  assert.ok(h, "one heading button");
  assert.equal(byData(t, "data-pfold-toggle").length, 1);
  assert.equal(h.tag, "button");
  assert.equal(h.attrs["type"], "button");
  assert.equal(h.attrs["aria-expanded"], "false");
  assert.equal(h.attrs["aria-controls"], "ecco-pfold-export-body");
  assert.equal(h.attrs["aria-disabled"], "false");
  assert.ok(typeof h.bound["@click"] === "function");
  assert.equal(text(byData(t, "data-pfold-status")[0] as El), FOLD.state.idle);
  assert.ok(text(h).includes(FOLD.title) && text(h).includes(FOLD.hint));
  const body = byData(t, "id", "ecco-pfold-export-body")[0] as El;
  assert.equal(body.attrs["role"], "region");
  assert.equal(body.attrs["aria-labelledby"], "ecco-pfold-export-head");
  assert.equal(body.bound["?hidden"], true, "the body is hidden");
  assert.equal(body.children.length, 0, "and empty");
  assert.equal(panel(t), undefined, "the Dump to Grid panel is not drawn");
  for (const act of ["arm", "start"]) assert.equal(byAct(t, act), null, `no ${act} control while folded`);
  assert.equal(byData(t, "data-panel", "now").length, 0, "no slider panel");
  // what stays: the head with its headline and the pill, the figures and the reserve sentence ONCE
  assert.ok(text(byData(t, "class", "ecco-master__main")[0] as El).startsWith(open(states(), CFG, null, true).core.compute()!.view.headline));
  assert.ok(byData(t, "data-figure", "battery").length === 1 || byData(t, "data-section", "figures").length === 1);
  assert.equal(byData(t, "data-safety", "reserve-line").length, 1, "the reserve sentence is drawn once, outside the fold");
  assert.equal(byData(t, "data-notice", "reserve").length, 1);
});

test("R2: the person's tap opens it (the panel, the status line goes, the reserve sentence stays ONCE), a second tap folds it; the choice is the card's one boolean", () => {
  const o = open(states());
  fire(head(o.tree()) as El, "click");
  let t = o.tree();
  assert.equal(mode(t), "open");
  assert.equal((head(t) as El).attrs["aria-expanded"], "true");
  assert.ok(panel(t), "the panel is drawn once opened");
  assert.ok(byAct(t, "arm"), "Arm is there");
  assert.equal(byData(t, "data-pfold-status").length, 0, "no status line once opened");
  assert.equal(byData(t, "data-safety", "reserve-line").length, 1, "the reserve sentence is still drawn once (beside the stop-level slider)");
  assert.equal(o.core.foldUser, true);
  fire(head(t) as El, "click");
  t = o.tree();
  assert.equal(mode(t), "folded");
  assert.equal(panel(t), undefined);
  assert.equal(o.core.foldUser, false);
  // nothing is stored anywhere: no storage, cookie, helper or service call for the choice
  const src = readFileSync(join(SRC, "core.ts"), "utf8").replace(/\/\/.*$/gm, "");
  assert.doesNotMatch(src, /localStorage|sessionStorage|document\.cookie|indexedDB/);
  assert.equal(o.host.calls.length, 0, "a tap on the fold sends no call");
});

test("R2: the width crossing 600 px (a rotation) keeps the person's choice: open at 390, plain at 768, open again at 390", () => {
  const o = open(states());
  fire(head(o.tree()) as El, "click");
  assert.equal(mode(o.tree()), "open");
  o.setWidth(768);
  assert.equal(mode(o.tree()), undefined);
  assert.equal(ser(o.tree()), ser(open(states(), CFG, 768, true).tree()), "at 768 px exactly the card without the option");
  o.setWidth(390);
  assert.equal(mode(o.tree()), "open");
  o.setWidth(599);
  assert.equal(mode(o.tree()), "open");
  o.setWidth(600);
  assert.equal(mode(o.tree()), undefined);
});

// ---- R3: held open ----------------------------------------------------------------------------------------------------------------------------

test("R3(a): every scene but the calm idle one holds the controls open at 390 px, the session's own status and its End and restore control are in the open part, and a tap does nothing", () => {
  for (const [name, s] of Object.entries(SCENES)) {
    if (name === "idle") continue;
    const o = open(s);
    const t = o.tree();
    if (byData(t, "data-section", "body").length === 0) continue; // a card with no body has nothing to fold (it opens by itself when forced: see below)
    assert.equal(mode(t), "held", name);
    assert.equal((head(t) as El).attrs["aria-expanded"], "true", name);
    assert.equal((head(t) as El).attrs["aria-disabled"], "true", name);
    assert.ok(byData(t, "data-pfold-status").length === 1 && text(byData(t, "data-pfold-status")[0] as El) !== "", `${name}: the status line says why`);
    assert.ok(panel(t), `${name}: the panel is drawn`);
    const before = ser(t);
    fire(head(t) as El, "click");
    assert.equal(ser(o.tree()), before, `${name}: a tap on a held card does nothing`);
    assert.equal(o.core.foldUser, null, `${name}: and leaves no choice behind`);
  }
  // the running session: its End and restore control and its own status sit in the open part
  const run = open(SCENES.running!);
  const t = run.tree();
  assert.equal(mode(t), "held");
  assert.ok(byAct(t, "end") || all(t, (e) => e.tag === "button" && /End and restore/i.test(text(e))).length > 0, "the End and restore control is drawn");
  assert.ok(text(t).includes("Exporting 2.0 kW"), "the session's own headline is drawn");
});

test("R3(a): each reason, one at a time (a session starting, a start answered, a refusal, a setting on its way, a hold, a first tap on End), holds the controls open", () => {
  const cases: Array<[string, () => ReturnType<typeof open>, string]> = [
    ["armed", () => open(SCENES.armed!), "armed"],
    ["answer waiting", () => { const o = open(states()); o.core.ctl!.attempt.begin("old", "old", NOW); return o; }, "answer"],
    ["answer refused", () => {
      const o = open(states());
      o.core.ctl!.attempt.begin("seq=0;feat=DUMP;res=ACCEPTED;rc=NONE;up=10", "", NOW);
      o.host.state.states = states([[EXTRA.request_ack as string, "seq=1;feat=DUMP;res=REFUSED;rc=R_START_OVERRIDE;up=11"]]);
      return o;
    }, "answer"],
    ["setting on its way", () => { const o = open(states()); o.core.ctl!.io().commit("power", 3000); return o; }, "setting"],
    ["slider being dragged", () => { const o = open(states()); o.core.ctl!.io().preview("stop_soc", 40); return o; }, "setting"],
    ["end tapped once", () => { const o = open(SCENES.running!); o.core.ctl!.io().tapEnd(); return o; }, "confirming"],
    ["hold", () => open(SCENES.held!), "hold"],
    ["ending (the control state)", () => open(SCENES.ending!), "attention"],
    ["failed (the control state)", () => open(SCENES.failed!), "attention"],
    ["control state unreadable", () => open(SCENES.unreadableControl!), "attention"],
    ["recovery open", () => open(SCENES.recoveryOpen!), "attention"],
    ["recovery unreadable", () => open(SCENES.recoveryUnreadable!), "attention"],
  ];
  for (const [name, make, code] of cases) {
    const o = make();
    const t = o.tree();
    const f = exportFold(o.core.compute()!.view, o.core.compute()!.vm, o.core.ctl!.io());
    assert.equal(f.forced, true, `${name}: forced`);
    assert.ok(f.reasons.includes(code), `${name}: ${code} in ${JSON.stringify(f.reasons)}`);
    assert.equal(mode(t), "held", `${name}: rendered held`);
    assert.ok(panel(t), `${name}: the panel is drawn`);
  }
});

test("R3: an earlier tap never closes a held card, and when the hold ends the person's choice returns (folded stays folded, opened stays opened)", () => {
  const o = open(states());
  assert.equal(mode(o.tree()), "folded");
  o.host.state.states = SCENES.armed!;
  assert.equal(mode(o.tree()), "held");
  fire(head(o.tree()) as El, "click");
  assert.equal(mode(o.tree()), "held");
  o.host.state.states = states();
  assert.equal(mode(o.tree()), "folded", "the ignored tap left nothing behind");
  fire(head(o.tree()) as El, "click");
  assert.equal(mode(o.tree()), "open");
  o.host.state.states = SCENES.running!;
  assert.equal(mode(o.tree()), "held");
  o.host.state.states = states();
  assert.equal(mode(o.tree()), "open", "opened by the person, held, calm again: open");
});

test("R3: the status line says whether an export is running, from the entities the card already reads", () => {
  const word = (s: StatesLike): string => {
    const o = open(s);
    return text(byData(o.tree(), "data-pfold-status")[0] as El);
  };
  assert.equal(word(SCENES.idle!), "No export is running");
  assert.equal(word(SCENES.running!), "An export is running");
  assert.equal(word(SCENES.planned!), "An export is scheduled");
  assert.equal(word(SCENES.held!), "An export is on hold");
  assert.equal(word(SCENES.stopped!), "The last export ended early");
  assert.equal(word(SCENES.needs_you!), "An export needs you");
  assert.equal(word(SCENES.unknown!), "The export state cannot be read");
  assert.equal(word(SCENES.armed!), "Armed, waiting for Start");
  assert.equal(word(SCENES.ending!), "The export needs a look");
});

// ---- R4 ----------------------------------------------------------------------------------------------------------------------------------------

test("R4: whenever the controls are folded the card is idle with nothing else going on, and what the fold hides carries no End or restore control, no recovery or fault wording and no entity id", () => {
  for (const [name, s] of Object.entries(SCENES)) {
    const o = open(s);
    const t = o.tree();
    if (mode(t) !== "folded") continue;
    assert.equal(name, "idle", "only the calm idle card folds");
  }
  // the panel an idle card hides, drawn open for the same card
  const o = open(SCENES.idle!);
  fire(head(o.tree()) as El, "click");
  const hidden = text(panel(o.tree()) as El);
  assert.ok(hidden.length > 40, "the fold keeps the panel back");
  assert.doesNotMatch(hidden, /End and restore|restore|recovery|fault|alarm|latch|failed|refused/i, "the idle panel's own words explain that the dongle can still refuse; no refusal is on show");
  assert.doesNotMatch(hidden, /\b(sensor|binary_sensor|input_[a-z]+|switch|script|button|number)\.[a-z0-9_]{3,}/);
  const names = all(panel(o.tree()) as El, (e) => e.tag === "button").map((b) => text(b));
  assert.ok(names.length > 0 && names.every((n) => !/end|restore|stop grid/i.test(n)), `the controls inside the fold are start controls only: ${names.join(" / ")}`);
});

// ---- the hand-made mutant list ------------------------------------------------------------------------------------------------------------------

type RuleFn = (view: unknown, vm: unknown, io: unknown) => ExportFold;

/** One case per reason: [code, build a card]. The rule must name the code and force. The calm idle card must not be forced. */
const RULE_CASES: Array<[string, () => ReturnType<typeof open>]> = [
  ["state", () => open(SCENES.planned!)], ["state", () => open(SCENES.running!)], ["state", () => open(SCENES.held!)], ["state", () => open(SCENES.stopped!)],
  ["state", () => open(SCENES.needs_you!)], ["state", () => open(SCENES.unknown!)],
  ["session", () => open(SCENES.running!)], ["session", () => open(SCENES.needs_you!)],
  ["attention", () => open(SCENES.ending!)], ["attention", () => open(SCENES.failed!)], ["attention", () => open(SCENES.unreadableControl!)], ["attention", () => open(SCENES.recoveryOpen!)],
  ["armed", () => open(SCENES.armed!)],
  ["answer", () => { const o = open(states()); o.core.ctl!.attempt.begin("old", "old", NOW); return o; }],
  ["confirming", () => { const o = open(SCENES.running!); o.core.ctl!.io().tapEnd(); return o; }],
  ["hold", () => open(SCENES.held!)],
  ["setting", () => { const o = open(states()); o.core.ctl!.io().commit("power", 3000); return o; }],
];

function assertRule(rule: RuleFn): void {
  const calm = open(states());
  const c = calm.core.compute()!;
  const ok = rule(c.view, c.vm, calm.core.ctl!.io());
  assert.deepEqual({ forced: ok.forced, reasons: ok.reasons }, { forced: false, reasons: [] }, "the calm idle card folds");
  for (const [code, make] of RULE_CASES) {
    const o = make();
    const cc = o.core.compute()!;
    const r = rule(cc.view, cc.vm, o.core.ctl!.io());
    assert.equal(r.forced, true, `${code}: must hold the controls open`);
    assert.ok(r.reasons.includes(code), `${code}: named in ${JSON.stringify(r.reasons)}`);
  }
}

test("R3: every reason code is exercised by a case, and the real rule passes them all", () => {
  assertRule(exportFold as unknown as RuleFn);
  const codes = new Set(RULE_CASES.map((c) => c[0]));
  const src = readFileSync(join(SRC, "model", "fold.ts"), "utf8");
  const pushed = new Set([...src.matchAll(/r\.push\("([a-z-]+)"\)/g)].map((m) => m[1] as string));
  assert.deepEqual([...codes].sort(), [...pushed].sort(), "the cases cover exactly the reasons the rule can give");
});

test("MUTANTS: removing any one reason of the rule makes the held-case test fail", async () => {
  const dir = mkdtempSync(join(tmpdir(), "ecco-exportfold-mut-"));
  const src = readFileSync(join(SRC, "model", "fold.ts"), "utf8");
  const copyUrl = pathToFileURL(join(SRC, "copy.ts")).href;
  const load = async (name: string, body: string): Promise<RuleFn> => {
    const f = join(dir, `${name}.ts`);
    writeFileSync(f, body.replace('from "../copy.ts"', `from "${copyUrl}"`));
    return ((await import(pathToFileURL(f).href)) as { exportFold: RuleFn }).exportFold;
  };
  assertRule(await load("control", src));
  const survivors: string[] = [];
  for (const code of new Set([...src.matchAll(/r\.push\("([a-z-]+)"\)/g)].map((m) => m[1] as string))) {
    const mutated = src.replaceAll(`r.push("${code}")`, "void 0");
    assert.notEqual(mutated, src, code);
    try {
      assertRule(await load(`mut_${code}`, mutated));
      survivors.push(code);
    } catch {
      /* caught */
    }
  }
  assert.deepEqual(survivors, []);
  // widening the whitelist: "idle" no longer required
  const widened = src.replace('if (view.state !== "idle") r.push("state");', 'if (view.state === "needs_you") r.push("state");');
  assert.notEqual(widened, src);
  let caught = false;
  try {
    assertRule(await load("mut_widen", widened));
  } catch {
    caught = true;
  }
  assert.equal(caught, true, "a rule that lets a scheduled, running or held card fold is caught");
});
