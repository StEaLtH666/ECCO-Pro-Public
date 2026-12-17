// HA8 (review VH3-01): the TOU editor folds again on a site where the editor has been used. What is proved here, and what each test did on the tree before this change (90e0c797):
//   - on a site whose last result is APPLIED two hours ago with the write-seen latch ON (what the editor package leaves behind after every Apply), a REFUSED one a week ago, or an expired
//     REVIEWED one, the editor was HELD OPEN at 390 px for ever (reasons editor and write-seen); now it folds once the result is SETTLED_S (30 minutes) old, with a one-line status that says
//     what the last result was;
//   - only an applied, refused or expired-review result ever settles; failed, uncertain, unrecognised and in-progress results hold the editor open at every age;
//   - an unreadable, missing or future stamp never settles; a write-seen latch that cannot be read holds the editor open at every age; every other reason (draft, typed, sent, error, blocker,
//     read-only, slot, a running Apply, a live review, locked, unavailable) wins over settled;
//   - the folded status says the same true thing as the open editor, the person's tap opens the body with the outcome and its Undo, and a rotation across 600 px keeps an unsaved edit;
//   - a hand-made mutant list (the threshold, its boundary, the kind list, the unreadable-latch rule, the unreadable-stamp rule, the state test, a future stamp) that the matrix kills.
// The constants the test needs from the rule are read through a namespace import, so a tree without them fails on the assertions and not on the import.
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { describe, it } from "node:test";
import { fileURLToPath, pathToFileURL } from "node:url";

import * as F from "../src/fold.ts";
import type { TouFold } from "../src/fold.ts";
import { H_IN_FLIGHT, H_LOCK, H_RESULT, H_WRITE_SEEN, SCRIPT_APPLY, context, dongleIds, editorView, londonMinutes, normalizeConfig, slotIds, slotView } from "../src/model.ts";
import type { PanelInput } from "../src/render.ts";
import type { Draft, HassEntityLike, StatesLike } from "../src/types.ts";
import { FakeRoot, installDomShim, makeEl } from "./dom-shim.ts";
import { APPLIED_TEXT, NOW, PREFIX, applied, baseStates, ent, iso, reviewed, withEntity, withState } from "./fixtures.ts";

const SRC = join(dirname(fileURLToPath(import.meta.url)), "..", "src");
installDomShim();
const mod = await import("../src/ecco-tou-settings-card.ts");
const { EccoTouSettingsCard, CARD_TAG } = mod;
type Card = InstanceType<typeof EccoTouSettingsCard>;

/** The decision of 17 Dec 2026: 30 minutes. Written out here so that the test does not read the number from the code it tests. */
const SETTLED = 1800;
const D = dongleIds(PREFIX);
const S3 = slotIds(PREFIX, 3);
const calm = (): StatesLike => withState(baseStates(), H_WRITE_SEEN, "off");

const TEXT = {
  applied: APPLIED_TEXT,
  refused: "REFUSED - slot 3 is owned by another writer",
  review_refused: "REVIEW REFUSED - supervision not stable or a failback episode is open",
  reviewed: "REVIEWED - slot 3 target SOC (register 270) 20 % -> 90 %; confirm with: SET SLOT 3 TARGET SOC 90 REVIEW 4321",
  failed: "FAILED - slot 3 target SOC: firmware readback disagrees",
  uncertain: "UNCERTAIN - slot 3: the outcome could not be proven",
  unknown: "WHAT IS THIS",
  in_progress: "IN PROGRESS - slot 3 target SOC: waiting for the readback",
} as const;
type Kind = keyof typeof TEXT;
const SETTLING: Kind[] = ["applied", "refused", "review_refused", "reviewed"];
const HOLDING: Kind[] = ["failed", "uncertain", "unknown", "in_progress"];
const AGES: Array<[string, number]> = [["59 s", 59], ["5 min", 300], ["29 min 59 s", 1799], ["30 min", 1800], ["2 h", 7200], ["7 days", 604800]];
type Latch = "on" | "off" | "unavailable" | "unknown";
const LATCHES: Latch[] = ["on", "off", "unavailable", "unknown"];

/** The calm world with the editor's last result `kind`, changed `agoS` seconds ago, and the write-seen latch in state `latch`. The plan record reads "used", so a REVIEWED text is an expired review. */
function world(kind: Kind, agoS: number, latch: Latch): StatesLike {
  return withState(withState(calm(), H_RESULT, TEXT[kind], agoS * 1000), H_WRITE_SEEN, latch);
}

/** The same, as the editor leaves it after a real Apply: the owner-edit record agrees and slot 3 shows the new value (so the Undo is offered). */
const appliedWorld = (agoS: number, latch: Latch): StatesLike => withState(applied(calm(), agoS), H_WRITE_SEEN, latch);

/** The same states with the result helper's stamp two hours old (an inconsistent but possible read: the plan record is live, the result stamp is not). */
const staleStamp = (s: StatesLike): StatesLike => withEntity(s, H_RESULT, ent(String(s[H_RESULT]?.state ?? ""), 7_200_000));

function inputFor(states: StatesLike, over: Partial<PanelInput> = {}): PanelInput {
  const config = normalizeConfig({ type: `custom:${CARD_TAG}` });
  const now = new Date(NOW);
  const ctx = context(states, config, NOW, now);
  const slots = [1, 2, 3, 4, 5, 6].map((n) => slotView(states, config, n, NOW, londonMinutes(NOW), ctx));
  const editor = editorView(states, config, NOW, now, ctx, slots);
  return { config, states, editor, slots, ctx, draft: null, typed: "", ackTyped: "", sent: null, canCall: true, startInfo: false, lastError: null, nowMs: NOW, powerLabel: "Power", touEnabled: "on", configAgeText: "", ...over };
}

interface Call { domain: string; service: string; data: unknown }
function mount(states: StatesLike, width: number | null = 390) {
  const card: Card = new EccoTouSettingsCard();
  card.now = () => NOW;
  card.setConfig({ type: `custom:${CARD_TAG}`, phone_fold: true });
  const root = (card as unknown as { shadowRoot: FakeRoot }).shadowRoot;
  const calls: Call[] = [];
  const set = (s: StatesLike): void => { card.hass = { states: s, callService: (domain: string, service: string, data: unknown) => { calls.push({ domain, service, data }); return Promise.resolve(undefined); } }; };
  set(states);
  const setWidth = (x: number | null): void => { (card as unknown as { clientWidth: number }).clientWidth = x ?? 0; card.connectedCallback(); };
  setWidth(width);
  return { card, root, calls, set, setWidth, tap: () => root.dispatch("click", makeEl("button", { "data-pfold-toggle": "" })) };
}
const modeOf = (m: ReturnType<typeof mount>): string | null => (m.root.regions.get("foldbody") as unknown as { attrs: Map<string, string> }).attrs.get("data-pfold-mode") ?? null;
const statusOf = (m: ReturnType<typeof mount>): string => /data-pfold-status title="([^"]*)"/.exec(m.root.region("fold"))?.[1] ?? "";

describe("VH3-01: the reproduction (a site where the editor has been used)", () => {
  it("the constant is 30 minutes", () => {
    assert.equal((F as unknown as { SETTLED_S?: number }).SETTLED_S, SETTLED);
  });

  it("APPLIED two hours ago with the write-seen latch ON (the state the editor package leaves after every Apply) folds at 390 px", () => {
    const m = mount(appliedWorld(7200, "on"));
    assert.equal(modeOf(m), "folded", "was held for ever: reasons editor and write-seen");
    assert.equal(m.root.region("slots"), "");
    assert.equal(m.root.region("panel"), "");
  });

  it("a REFUSED result a week old, a REVIEW REFUSED one, and an expired REVIEWED one fold too (latch off or on)", () => {
    for (const kind of ["refused", "review_refused", "reviewed"] as const) {
      for (const latch of ["off", "on"] as const) {
        assert.equal(modeOf(mount(world(kind, 604800, latch))), "folded", `${kind}, latch ${latch}`);
      }
    }
  });

  it("the same worlds, fresh (59 s), are held open", () => {
    for (const kind of SETTLING) assert.equal(modeOf(mount(world(kind, 59, "off"))), "held", kind);
  });
});

describe("the settled rule, result kind x age x latch", () => {
  it("applied, refused, refused-review and expired-review results settle exactly at SETTLED_S; a latch that cannot be read holds the editor at every age", () => {
    for (const kind of SETTLING) {
      for (const [label, age] of AGES) {
        for (const latch of LATCHES) {
          const settled = age >= SETTLED;
          const r = touFold(world(kind, age, latch));
          const want = [...(settled ? [] : ["editor"]), ...(latch === "off" || (latch === "on" && settled) ? [] : ["write-seen"])].sort();
          assert.deepEqual([...r.reasons].sort(), want, `${kind} ${label} latch ${latch}`);
          assert.equal(r.forced, want.length > 0, `${kind} ${label} latch ${latch}`);
        }
      }
    }
  });

  it("a latch that is missing holds the editor open (the editor is then unavailable)", () => {
    const r = touFold(withEntity(world("applied", 7200, "off"), H_WRITE_SEEN, undefined));
    assert.equal(r.forced, true);
    assert.ok(r.reasons.includes("write-seen") && r.reasons.includes("editor"));
  });

  it("a latch with a state the card does not recognise is not a readable ON: it holds the editor open", () => {
    const r = touFold(world("applied", 7200, "maybe" as unknown as Latch));
    assert.deepEqual(r.reasons, ["write-seen"]);
  });

  it("failed, uncertain, unrecognised and in-progress results hold the editor open at every age and with every latch, until the person acknowledges", () => {
    for (const kind of HOLDING) {
      for (const [label, age] of AGES) {
        for (const latch of LATCHES) {
          const r = touFold(world(kind, age, latch));
          assert.equal(r.forced, true, `${kind} ${label} latch ${latch}`);
          assert.ok(r.reasons.includes("editor"), `${kind} ${label} latch ${latch}: ${JSON.stringify(r.reasons)}`);
          if (kind === "unknown" || kind === "in_progress") assert.ok(r.reasons.includes("result"), `${kind}: the result text is not one the card recognises`);
        }
      }
    }
  });

  it("ACKNOWLEDGED and no result are the idle editor: unchanged (folds with the latch off, held with it on or unreadable)", () => {
    for (const latch of LATCHES) {
      const idle = withState(calm(), H_WRITE_SEEN, latch);
      assert.deepEqual(touFold(idle).reasons, latch === "off" ? [] : ["write-seen"], `acknowledged, latch ${latch}`);
      const none = withEntity(idle, H_RESULT, ent("", 7_200_000));
      assert.deepEqual(touFold(none).reasons, latch === "off" ? [] : ["write-seen"], `no result, latch ${latch}`);
    }
  });

  it("an unreadable stamp never settles: no stamp, a stamp that is not a time, and a stamp in the future (one minute beyond the skew tolerance, two hours, a week)", () => {
    const at = (e: HassEntityLike): StatesLike => withEntity(withState(calm(), H_WRITE_SEEN, "off"), H_RESULT, e);
    const noStamp: HassEntityLike = { state: TEXT.applied };
    const notATime: HassEntityLike = { state: TEXT.applied, last_changed: "not a time", last_updated: "not a time" };
    const empty: HassEntityLike = { state: TEXT.applied, last_changed: "", last_updated: "" };
    const future = (s: number): HassEntityLike => ({ state: TEXT.applied, last_changed: iso(-s * 1000), last_updated: iso(-s * 1000) });
    for (const [name, e] of [["no stamp", noStamp], ["not a time", notATime], ["empty", empty], ["61 s ahead", future(61)], ["2 h ahead", future(7200)], ["a week ahead", future(604800)]] as const) {
      const r = touFold(at(e));
      assert.deepEqual(r.reasons, ["editor"], name);
    }
    // the same entity with a readable old stamp settles (the control)
    assert.deepEqual(touFold(at({ state: TEXT.applied, last_changed: iso(7_200_000), last_updated: iso(7_200_000) })).reasons, []);
  });

  it("every other reason wins over settled: a settled APPLIED world plus one more reason is held and names that reason", () => {
    const settledWorld = (): StatesLike => world("applied", 7200, "off");
    const draft: Draft = { slot: 3, setting: "target_soc", value: "90" };
    const cases: Array<[string, string, () => PanelInput]> = [
      ["draft", "an edit not saved", () => inputFor(settledWorld(), { draft })],
      ["typed", "a confirmation phrase typed", () => inputFor(settledWorld(), { typed: "SET SLOT" })],
      ["typed", "an acknowledgement phrase typed", () => inputFor(settledWorld(), { ackTyped: "I HAVE" })],
      ["sent", "a Review sent", () => inputFor(settledWorld(), { sent: { kind: "review", ageSeconds: 2 } })],
      ["error", "a call that did not complete", () => inputFor(settledWorld(), { lastError: "the service refused" })],
      ["read-only", "no service interface", () => inputFor(settledWorld(), { canCall: false })],
      ["blocker", "supervision not stable", () => inputFor(withState(settledWorld(), D.supervisionStable, "off"))],
      ["blocker", "the dongle is offline", () => inputFor(withState(settledWorld(), D.telemetryOnline, "off"))],
      ["slot", "a slot value unavailable", () => inputFor(withState(settledWorld(), S3.soc, "unavailable"))],
      ["editor", "an Apply is running or in flight (BUSY)", () => inputFor(withState(settledWorld(), H_IN_FLIGHT, "on"))],
      ["editor", "the Apply script is running (BUSY)", () => inputFor(withState(settledWorld(), SCRIPT_APPLY, "on"))],
      ["editor", "edits are locked (LOCKED)", () => inputFor(withState(settledWorld(), H_LOCK, "on"))],
      ["editor", "a live REVIEWED plan", () => inputFor(reviewed(settledWorld(), 3, "target_soc", "90", "20", "4321", 30))],
      ["editor", "a live REVIEWED plan whose result stamp is old", () => inputFor(staleStamp(reviewed(settledWorld(), 3, "target_soc", "90", "20", "4321", 30)))],
      ["editor", "the editor is unavailable (a required entity is missing)", () => inputFor(withEntity(settledWorld(), H_LOCK, undefined))],
    ];
    for (const [code, what, make] of cases) {
      const r = touFold(make());
      assert.equal(r.forced, true, `${what}: must hold the editor open`);
      assert.ok(r.reasons.includes(code), `${what}: ${code} in ${JSON.stringify(r.reasons)}`);
    }
    assert.equal(touFold(inputFor(settledWorld())).forced, false, "the control: the settled world alone folds");
  });
});

describe("the folded status says what the last result was, and the open editor says the same", () => {
  it("one plain line per settled kind; a calm idle card keeps its own line", () => {
    assert.equal(touFold(world("applied", 7200, "on")).status, "Applied and verified; saved profile differs");
    assert.equal(touFold(world("refused", 7200, "on")).status, "Refused: nothing written");
    assert.equal(touFold(world("review_refused", 7200, "off")).status, "Refused: nothing written");
    assert.equal(touFold(world("reviewed", 7200, "off")).status, "Review expired: nothing was written");
    assert.equal(touFold(withState(calm(), H_RESULT, "ACKNOWLEDGED - the owner checked the TOU slots; edits unlocked")).status, F.FOLD_CALM);
    assert.equal((F as unknown as Record<string, string>).FOLD_SETTLED_APPLIED, "Applied and verified; saved profile differs");
  });

  it("a settled world that something else holds open keeps the old wording (unsaved, applied, look)", () => {
    assert.equal(touFold(inputFor(world("applied", 7200, "off"), { draft: { slot: 3, setting: "target_soc", value: "90" } })).status, F.FOLD_UNSAVED);
    assert.equal(touFold(inputFor(withState(world("applied", 7200, "off"), D.supervisionStable, "off"))).status, F.FOLD_APPLIED);
    assert.equal(touFold(inputFor(withState(world("refused", 7200, "off"), D.supervisionStable, "off"))).status, F.FOLD_LOOK);
  });

  it("at 390 px the heading carries that line, the open editor (one tap) shows the outcome with the same words, and an applied result still offers its Undo", () => {
    const done = mount(appliedWorld(7200, "on"));
    assert.equal(statusOf(done), "Applied and verified; saved profile differs");
    done.tap();
    assert.equal(modeOf(done), "open");
    const panel = done.root.region("panel");
    assert.ok(panel.includes("Applied and verified"), "the open editor names the outcome");
    assert.ok(panel.includes("The saved fallback profile now differs"), "and carries the note the status refers to");
    assert.match(panel, /Undo: review slot 3 target SOC back to 20 %/, "the body is drawn as before, with its Undo");
    assert.equal((done.root.region("slots").match(/data-action="edit"/g) ?? []).length, 18);
    assert.equal(done.calls.length, 0, "a tap sends nothing");

    const refused = mount(world("refused", 7200, "on"));
    assert.equal(statusOf(refused), "Refused: nothing written");
    refused.tap();
    assert.ok(refused.root.region("panel").includes("Refused: nothing written"));

    const expired = mount(world("reviewed", 7200, "on"));
    assert.equal(statusOf(expired), "Review expired: nothing was written");
    expired.tap();
    assert.ok(expired.root.region("panel").includes("Review expired or not current"));
  });

  it("the card's own status line and badges stay outside the fold while it is folded", () => {
    const m = mount(world("applied", 7200, "on"));
    assert.equal(modeOf(m), "folded");
    assert.ok(m.root.region("status").includes("Ready to review an edit") || m.root.region("status").includes("Next Apply advised"), m.root.region("status"));
    assert.ok(m.root.region("badges").includes("TOU master on"));
  });
});

describe("time and width", () => {
  it("a result that is 29 min 59 s old is held; the card folds when a later Home Assistant update finds it 30 minutes old, with no helper written", () => {
    const states = world("applied", 1780, "on");
    const m = mount(states);
    assert.equal(modeOf(m), "held");
    m.card.now = () => NOW + 19_000; // 1799 s: a redraw (the card redraws after 15 s) still holds it
    m.set(states);
    assert.equal(modeOf(m), "held");
    m.card.now = () => NOW + 35_000; // 1815 s
    m.set(states);
    assert.equal(modeOf(m), "folded");
    assert.equal(m.calls.length, 0, "the card wrote nothing");
  });

  it("an unsaved edit in a settled world survives the width crossing 600 px and the editor is not folded away under it", () => {
    const m = mount(appliedWorld(7200, "on"));
    const draftOf = (): Draft | null => (m.card as unknown as { _draft: Draft | null })._draft;
    m.tap();
    m.root.dispatch("click", makeEl("button", { "data-action": "edit", "data-slot": "3", "data-setting": "target_soc" }));
    assert.equal(modeOf(m), "held", "an edit in progress holds the editor");
    const typed = makeEl("input", { "data-action": "value" });
    typed.value = "93";
    m.root.dispatch("input", typed);
    const writes = m.root.writesOf("panel");
    m.setWidth(768);
    assert.equal(modeOf(m), null);
    assert.deepEqual(draftOf(), { slot: 3, setting: "target_soc", value: "93" });
    m.setWidth(390);
    assert.equal(modeOf(m), "held");
    assert.deepEqual(draftOf(), { slot: 3, setting: "target_soc", value: "93" });
    assert.equal(m.root.writesOf("panel"), writes, "the editor row was not rewritten: the input keeps its text");
  });

  it("at 600 px and above the settled world is drawn as a card without the option draws it (no heading)", () => {
    const s = world("applied", 7200, "on");
    const plain = mount(s, null);
    const wide = mount(s, 768);
    assert.equal(wide.root.region("fold"), "");
    for (const region of ["badges", "status", "slots", "panel"]) assert.equal(wide.root.region(region), plain.root.region(region), region);
  });
});

describe("MUTANTS: the matrix kills a hand-made defect of each part of the settled rule", () => {
  /** Every violation of the decision the rule shows over a compact matrix: empty for the real rule. */
  function violations(rule: (i: PanelInput) => TouFold): string[] {
    const bad: string[] = [];
    const check = (name: string, states: StatesLike, forced: boolean, over: Partial<PanelInput> = {}): void => {
      try {
        const r = rule(inputFor(states, over));
        if (r.forced !== forced) bad.push(name);
      } catch {
        bad.push(`${name} (threw)`);
      }
    };
    check("applied 59 s holds", world("applied", 59, "off"), true);
    check("applied 5 min holds", world("applied", 300, "on"), true);
    check("applied 29:59 holds", world("applied", 1799, "off"), true);
    check("applied 30:00 settles", world("applied", 1800, "on"), false);
    check("applied 2 h settles", world("applied", 7200, "off"), false);
    check("applied 7 days settles", world("applied", 604800, "on"), false);
    check("refused settles", world("refused", 7200, "on"), false);
    check("review refused settles", world("review_refused", 7200, "on"), false);
    check("expired review settles", world("reviewed", 7200, "on"), false);
    check("failed never settles", world("failed", 604800, "off"), true);
    check("uncertain never settles", world("uncertain", 604800, "off"), true);
    check("unrecognised never settles", world("unknown", 604800, "off"), true);
    check("in progress never settles", world("in_progress", 604800, "off"), true);
    check("latch unavailable holds", world("applied", 7200, "unavailable"), true);
    check("latch unknown holds", world("applied", 604800, "unknown"), true);
    check("no stamp holds", withEntity(world("applied", 7200, "off"), H_RESULT, { state: TEXT.applied }), true);
    check("future stamp holds", withEntity(world("applied", 7200, "off"), H_RESULT, { state: TEXT.applied, last_changed: iso(-7_200_000), last_updated: iso(-7_200_000) }), true);
    check("a running Apply wins", withState(world("applied", 7200, "off"), H_IN_FLIGHT, "on"), true);
    check("a live review wins", reviewed(world("applied", 7200, "off"), 3, "target_soc", "90", "20"), true);
    check("a live review whose result stamp is old still wins", staleStamp(reviewed(calm(), 3, "target_soc", "90", "20", "4321", 30)), true);
    check("a draft wins", world("applied", 7200, "off"), true, { draft: { slot: 3, setting: "target_soc", value: "90" } });
    check("an idle editor with the latch on holds", withState(calm(), H_WRITE_SEEN, "on"), true);
    check("an idle editor folds", calm(), false);
    return bad;
  }

  it("the matrix passes the real rule and fails each mutant", async () => {
    const dir = mkdtempSync(join(tmpdir(), "ecco-toufold-settled-"));
    const src = readFileSync(join(SRC, "fold.ts"), "utf8");
    const modelUrl = pathToFileURL(join(SRC, "model.ts")).href;
    let n = 0;
    const load = async (text: string): Promise<(i: PanelInput) => TouFold> => {
      const f = join(dir, `m${n++}.ts`);
      writeFileSync(f, text.replace(/from "\.\/model\.ts"/g, `from "${modelUrl}"`));
      return ((await import(pathToFileURL(f).href)) as { touFold: (i: PanelInput) => TouFold }).touFold;
    };
    assert.deepEqual(violations(await load(src)), [], "the real rule");
    const mutants: Array<[string, string, string]> = [
      ["threshold far too short", "SETTLED_S = 1800", "SETTLED_S = 60"],
      ["threshold far too long", "SETTLED_S = 1800", "SETTLED_S = 604801"],
      ["boundary: exactly 30 minutes is not yet settled", ">= SETTLED_S", "> SETTLED_S"],
      ["applied no longer settles", '"applied", ', ""],
      ["refused no longer settles", '"refused", ', ""],
      ["review refused no longer settles", '"review_refused", ', ""],
      ["expired review no longer settles", ', "reviewed"]', "]"],
      ["failed settles", '"applied", ', '"applied", "failed", '],
      ["uncertain settles", '"applied", ', '"applied", "uncertain", '],
      ["unreadable latch no longer holds a settled editor", 'seen === "on" && settled', 'seen !== "off" && settled'],
      ["settled latch ON still holds", 'seen === "on" && settled', "false"],
      ["an unreadable stamp counts as settled", "at !== null && (nowMs", "at === null || (nowMs"],
      ["a future stamp counts as settled", "(nowMs - at) / 1000", "Math.abs(nowMs - at) / 1000"],
      ["the state test is dropped (a busy or locked editor with an old result settles)", 'e.state !== "OUTCOME" || ', ""],
      ["settled no longer lifts the editor reason", 'e.state !== "IDLE" && !settled', 'e.state !== "IDLE"'],
    ];
    const survivors: string[] = [];
    for (const [name, from, to] of mutants) {
      assert.ok(src.includes(from), `the mutant "${name}" must match the source: ${from}`);
      const mutated = src.replace(from, to);
      assert.notEqual(mutated, src, name);
      const bad = violations(await load(mutated));
      if (bad.length === 0) survivors.push(name);
    }
    assert.deepEqual(survivors, [], "no mutant survives the matrix");
  });
});

/** The pure rule applied to a set of states with no other input (the editor view is derived from the states). */
function touFold(states: StatesLike | PanelInput): TouFold {
  const input = "editor" in (states as object) && "slots" in (states as object) ? (states as PanelInput) : inputFor(states as StatesLike);
  return (F as unknown as { touFold: (i: PanelInput) => TouFold }).touFold(input);
}
