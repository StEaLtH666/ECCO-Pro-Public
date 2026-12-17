// HA8 (review VH3-03 and VH3-04) on the Phone Fold card. What each test did on the tree before this change (90e0c797), and what is proved:
//   VH3-03  a hosted custom card whose bundle registers AFTER the 3 s wait left the sentence "A card in this panel is not installed." in the panel until the page was reloaded, at every width; now the
//           card replaces its placeholder when the tag registers (after 3 s, after 30 s, with hass pushes and a rotation in between), makes ONE card, hands it its configuration and hass, adds no listener,
//           does not loop, and ignores a tile that a new setConfig dropped;
//   VH3-04  the panel could sit folded behind the calm "Forecast dampening in use" status while the other entities the hosted tile shows (the latest-finish and dump-window intent sensors on the
//           Production dashboard) were missing, unavailable or unknown; now each of them holds the panel open, one test per entity, taken from the hosted cards' own configuration.
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { describe, it } from "node:test";
import { fileURLToPath, pathToFileURL } from "node:url";

import * as M from "../src/model.ts";
import { WORDS, forecastFold, normaliseConfig } from "../src/model.ts";
import type { Fold, HostedCard, StatesLike } from "../src/model.ts";
import { FakeChild, FakeRoot, installDomShim } from "./dom-shim.ts";
import type { FakeNode, FakeRegion } from "./dom-shim.ts";

/** Read through the namespace so that a tree without the function fails the tests that use it instead of failing to load the whole file. */
const hostedEntities = (cards: readonly HostedCard[], skip: readonly string[]): string[] => (M as unknown as { hostedEntities: (c: readonly HostedCard[], s: readonly string[]) => string[] }).hostedEntities(cards, skip);
const SRC = join(dirname(fileURLToPath(import.meta.url)), "..", "src");
installDomShim();
const mod = await import("../src/ecco-phone-fold-card.ts");
const { EccoPhoneFoldCard, TAG } = mod;
type Card = InstanceType<typeof EccoPhoneFoldCard>;

const NOW = Date.parse("2026-12-17T12:00:00Z");
const iso = (msAgo: number): string => new Date(NOW - msAgo).toISOString();
const W = "weather.forecast_home";
const DAMP = "sensor.ecco_intent_pv_dampening";
const FINISH = "sensor.ecco_intent_tonight_latest_finish";
const DUMP = "sensor.ecco_intent_dump_window";
/** The shape the Production dashboard generates: the weather card (compact daily) and the entities tile with the dampening row and the two advised-window rows. */
const RAW = {
  type: `custom:${TAG}`,
  weather: W,
  dampening: DAMP,
  grid_options: { columns: "full", rows: "auto" },
  cards: [
    { type: "custom:ecco-weather-solar-card", layout: "daily_compact", daily_days: 7, grid_options: { columns: "full", rows: "auto" } },
    { type: "entities", title: "Forecast dampening in use and the advised windows", show_header_toggle: false, state_color: true, entities: [
      { type: "simple-entity", entity: DAMP, name: "Intent pv dampening" },
      { type: "simple-entity", entity: FINISH, name: "Intent tonight latest finish" },
      { type: "simple-entity", entity: DUMP, name: "Intent dump window" },
    ] },
  ],
};
const calm = (): StatesLike => ({
  [W]: { state: "cloudy", last_updated: iso(20 * 60_000) },
  [DAMP]: { state: "0.85", last_updated: iso(60_000) },
  [FINISH]: { state: "2026-12-18T06:30:00+00:00", last_updated: iso(60_000) },
  [DUMP]: { state: "NONE", last_updated: iso(60_000) },
});

// ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- VH3-04

describe("VH3-04: the entities the hosted cards show hold the panel open", () => {
  const cfg = normaliseConfig(RAW);

  it("the watched entities come from the hosted cards' own configuration: the two advised-window sensors; the weather and dampening entities have their own reasons", () => {
    assert.deepEqual(cfg.tiles, [FINISH, DUMP]);
    assert.deepEqual(hostedEntities(RAW.cards as HostedCard[], [W, DAMP]), [FINISH, DUMP]);
  });

  it("the derivation: bare ids, `entity`, mapping rows; rows that are not entities and non-ids name nothing; no repeats; the weather card's `entities` MAPPING is not scanned; at most 24", () => {
    const cards = [
      { type: "entities", entities: ["sensor.a", { entity: "sensor.b" }, { type: "section", label: "x" }, { type: "divider" }, "not an id", { entity: 5 }, "sensor.a", { type: "weblink", url: "https://example.invalid" }] },
      { type: "gauge", entity: "sensor.c" },
      { type: "custom:ecco-weather-solar-card", entities: { weather: "weather.other", blend_today: "sensor.d" } },
      { type: "glance", entities: [{ entity: "sensor.e" }, "sensor.f"] },
    ];
    assert.deepEqual(hostedEntities(cards, []), ["sensor.a", "sensor.b", "sensor.c", "sensor.e", "sensor.f"]);
    assert.deepEqual(hostedEntities(cards, ["sensor.b"]), ["sensor.a", "sensor.c", "sensor.e", "sensor.f"]);
    const many = [{ type: "entities", entities: Array.from({ length: 40 }, (_, i) => `sensor.x${i}`) }];
    assert.equal(hostedEntities(many, []).length, 24);
    assert.deepEqual(hostedEntities([{ type: "markdown", content: "A display tile." }], []), []);
  });

  it("the calm world folds; a tile entity that is missing, unavailable, unknown or empty holds the panel open, one case per entity", () => {
    const ok = forecastFold(calm(), cfg, NOW);
    assert.deepEqual({ forced: ok.forced, reasons: ok.reasons, status: ok.status }, { forced: false, reasons: [], status: "Forecast dampening in use: 0.85" });
    for (const id of cfg.tiles) {
      const missing = calm();
      delete missing[id];
      for (const [what, states] of [["missing", missing], ["unavailable", { ...calm(), [id]: { state: "unavailable" } }], ["unknown", { ...calm(), [id]: { state: "unknown" } }], ["empty", { ...calm(), [id]: { state: "" } }], ["not text", { ...calm(), [id]: { state: undefined } }], ["unavailable (upper case)", { ...calm(), [id]: { state: "Unavailable" } }]] as const) {
        const r = forecastFold(states as StatesLike, cfg, NOW);
        assert.equal(r.forced, true, `${id} ${what}: must hold the panel open`);
        assert.deepEqual(r.reasons, ["tile"], `${id} ${what}`);
        assert.equal(r.status, WORDS.tileUnread, `${id} ${what}: the heading says why`);
      }
    }
  });

  it("NONE is a normal state of the dump-window sensor (no window advised): it does not hold the panel open", () => {
    for (const none of ["NONE", "none", "None"]) assert.equal(forecastFold({ ...calm(), [DUMP]: { state: none } }, cfg, NOW).forced, false, none);
    assert.equal(forecastFold({ ...calm(), [DUMP]: { state: "2026-12-17T23:00:00+00:00;2026-12-18T01:00:00+00:00;4000" } }, cfg, NOW).forced, false);
  });

  it("the older reasons keep their words and their order of precedence in the status; a tile reason adds to them", () => {
    const stale = { ...calm(), [W]: { state: "cloudy", last_updated: iso(5 * 3_600_000) }, [DUMP]: { state: "unavailable" } };
    const r = forecastFold(stale, cfg, NOW);
    assert.deepEqual(r.reasons, ["weather-stale", "tile"]);
    assert.equal(r.status, WORDS.weatherStale);
    const d = forecastFold({ ...calm(), [DAMP]: { state: "unknown" }, [FINISH]: { state: "unavailable" } }, cfg, NOW);
    assert.deepEqual(d.reasons, ["dampening", "tile"]);
    assert.equal(d.status, WORDS.dampeningUnread);
  });

  it("a configuration without a hosted entities card has no tile to watch", () => {
    const bare = normaliseConfig({ ...RAW, cards: [RAW.cards[0]] });
    assert.deepEqual(bare.tiles, []);
    assert.equal(forecastFold({ [W]: calm()[W], [DAMP]: calm()[DAMP] }, bare, NOW).forced, false);
  });

  it("at 390 px the panel is held open (not folded) while the latest-finish or the dump-window sensor cannot be read, says why, and folds again when it can", async () => {
    for (const id of [FINISH, DUMP]) {
      const m = mount(390, { ...calm(), [id]: { state: "unavailable" } });
      await settle();
      assert.equal(modeOf(m), "held", id);
      assert.ok(m.root.region("fold").includes(WORDS.tileUnread), `${id}: the heading says why`);
      assert.equal(heldKids(m).length, 2, `${id}: the panel is drawn`);
      m.tap();
      assert.equal(modeOf(m), "held", `${id}: a tap does nothing`);
      m.set(calm());
      assert.equal(modeOf(m), "folded", `${id}: readable again, the ignored tap left no choice behind`);
    }
    assert.equal(modeOf(mount(390, calm())), "folded", "the control");
  });

  it("the card reads no entity of its own choosing: every state it looks at is one the configuration names", () => {
    const src = ["ecco-phone-fold-card.ts", "model.ts"].map((f) => readFileSync(join(SRC, f), "utf8")).join("\n").replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:"'`])\/\/.*$/gm, "$1");
    assert.deepEqual([...src.matchAll(/states\[([^\]]+)\]/g)].map((m) => m[1]).sort(), ["cfg.dampening", "cfg.weather", "id"]);
    assert.ok(/cfg\.tiles/.test(src), "the loop runs over the configuration's own list");
  });

  it("MUTANTS: removing the tile reason, or treating NONE as unreadable, or ignoring the list, is caught", async () => {
    const dir = mkdtempSync(join(tmpdir(), "ecco-phonefold-tiles-"));
    const src = readFileSync(join(SRC, "model.ts"), "utf8");
    const load = async (name: string, text: string): Promise<(s: StatesLike, c: typeof cfg, n: number) => Fold> => {
      const f = join(dir, `${name}.ts`);
      writeFileSync(f, text);
      return ((await import(pathToFileURL(f).href)) as { forecastFold: (s: StatesLike, c: typeof cfg, n: number) => Fold }).forecastFold;
    };
    const violations = (rule: (s: StatesLike, c: typeof cfg, n: number) => Fold): string[] => {
      const bad: string[] = [];
      if (rule(calm(), cfg, NOW).forced) bad.push("calm folds");
      for (const id of cfg.tiles) {
        for (const state of ["unavailable", "unknown", ""]) if (!rule({ ...calm(), [id]: { state } }, cfg, NOW).forced) bad.push(`${id} ${state || "empty"} holds`);
        const missing = calm();
        delete missing[id];
        if (!rule(missing, cfg, NOW).forced) bad.push(`${id} missing holds`);
      }
      if (rule({ ...calm(), [DUMP]: { state: "NONE" } }, cfg, NOW).forced) bad.push("NONE is normal");
      return bad;
    };
    assert.deepEqual(violations(await load("control", src)), []);
    const mutants: Array<[string, string, string]> = [
      ["the tile reason removed", 'r.push("tile")', "void 0"],
      ["the list ignored", "(cfg.tiles ?? []).some(", "([] as string[]).some("],
      ["none treated as unreadable", 'new Set(["", "unknown", "unavailable"])', 'new Set(["", "unknown", "unavailable", "none"])'],
      ["unavailable treated as readable", 'new Set(["", "unknown", "unavailable"])', 'new Set(["", "unknown"])'],
      ["a missing entity treated as readable", "tileText(states[id]) === null", "(states[id] !== undefined && tileText(states[id]) === null)"],
    ];
    const survivors: string[] = [];
    for (const [name, from, to] of mutants) {
      assert.ok(src.includes(from), name);
      if (violations(await load(`m_${survivors.length}_${name.length}`, src.replace(from, to))).length === 0) survivors.push(name);
    }
    assert.deepEqual(survivors, []);
  });
});

// ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- VH3-03

interface Made {
  card: Card;
  root: FakeRoot;
  made: FakeChild[];
  tags: () => string[];
  setWidth: (w: number | null) => void;
  set: (s: StatesLike) => void;
  tap: () => void;
}

/** A card with a controllable registry: `defined` holds the tags that are registered; `register(tag)` registers one and resolves what waits for it. `delay` is the 3 s wait, already over. */
function mount(width: number | null, states: StatesLike = calm(), raw: Record<string, unknown> = RAW, reg = registry()): Made & { reg: ReturnType<typeof registry> } {
  const card: Card = new EccoPhoneFoldCard();
  card.now = () => NOW;
  let w = width;
  card.widthPx = () => w;
  const made: FakeChild[] = [];
  card.useEnv({
    isDefined: (tag) => reg.defined.has(tag),
    whenDefined: (tag) => reg.when(tag),
    createElement: (tag) => {
      const c = new FakeChild(tag);
      made.push(c);
      return c as unknown as HTMLElement;
    },
    delay: () => Promise.resolve("timeout"),
  });
  card.setConfig(raw);
  const root = (card as unknown as { shadowRoot: FakeRoot }).shadowRoot;
  let cur = states;
  const set = (s: StatesLike): void => {
    cur = s;
    card.hass = { states: s, themes: { darkMode: true } };
  };
  set(states);
  return { card, root, made, reg, tags: () => made.map((c) => c.tag), setWidth: (x) => { w = x; set(cur); }, set, tap: () => root.click({ "data-pfold-toggle": "" }) };
}

function registry() {
  const defined = new Set<string>(["hui-entities-card"]);
  const waiting = new Map<string, Array<() => void>>();
  const asked: string[] = [];
  return {
    defined,
    asked,
    when: (tag: string): Promise<unknown> => {
      asked.push(tag);
      return defined.has(tag) ? Promise.resolve() : new Promise<void>((res) => { waiting.set(tag, [...(waiting.get(tag) ?? []), res]); });
    },
    register: (tag: string): void => {
      defined.add(tag);
      for (const r of waiting.get(tag) ?? []) r();
      waiting.delete(tag);
    },
  };
}

const settle = async (): Promise<void> => {
  for (let i = 0; i < 12; i++) await Promise.resolve();
};
const kidsOf = (m: Made): FakeRegion => m.root.regions.get("kids") as FakeRegion;
const modeOf = (m: Made): string | null => kidsOf(m).attrs.get("data-pfold-mode") ?? null;
const heldKids = (m: Made): FakeNode[] => kidsOf(m).children as FakeNode[];
const slot = (m: Made, i: number): FakeNode => heldKids(m)[i] as FakeNode;
const textOf = (n: FakeNode): string[] => (n.children as FakeNode[]).map((c) => c.textContent);

describe("VH3-03: a hosted card that registers late replaces its placeholder", () => {
  for (const [name, laterHassPushes] of [["after the 3 s wait", 0], ["after 30 s, with Home Assistant pushing states meanwhile", 4]] as const) {
    it(`the weather card registers ${name}: the placeholder is replaced by the card, which has its configuration and hass`, async () => {
      const m = mount(768);
      await settle();
      assert.deepEqual(textOf(slot(m, 0)), [WORDS.notInstalled], "the placeholder is shown after the wait");
      assert.equal(m.made.length, 1, "only the entities card exists so far");
      for (let i = 0; i < laterHassPushes; i++) m.set({ ...calm(), [DAMP]: { state: "0.8" + i, last_updated: iso(1000) } });
      m.reg.register("ecco-weather-solar-card");
      await settle();
      assert.deepEqual(m.tags(), ["hui-entities-card", "ecco-weather-solar-card"], "exactly one weather card was made");
      const kids = (slot(m, 0).children as FakeNode[]);
      assert.equal(kids.length, 1, "the slot holds the card only: the placeholder sentence is gone");
      assert.ok(kids[0] instanceof FakeChild && (kids[0] as FakeChild).tag === "ecco-weather-solar-card");
      const weather = m.made.find((c) => c.tag === "ecco-weather-solar-card") as FakeChild;
      assert.deepEqual(weather.config, { type: "custom:ecco-weather-solar-card", layout: "daily_compact", daily_days: 7 }, "its configuration, without the wrapper's own keys");
      assert.ok(weather.hass !== undefined && weather.hass !== null, "it got hass");
      const before = weather.hass;
      m.set({ ...calm(), [DAMP]: { state: "0.5", last_updated: iso(500) } });
      assert.notEqual(weather.hass, before, "a hass push after the registration reaches it");
      assert.equal(heldKids(m).length, 2, "the second tile is untouched");
    });
  }

  it("a late registration at a phone width, in the open panel, works the same and the folded panel stays folded", async () => {
    const m = mount(390);
    assert.equal(modeOf(m), "folded");
    assert.equal(m.made.length, 0, "nothing is made while folded");
    m.tap();
    await settle();
    assert.equal(modeOf(m), "open");
    assert.deepEqual(textOf(slot(m, 0)), [WORDS.notInstalled]);
    m.tap(); // folded again: the placeholder stays where it is, hidden with the panel
    assert.equal(modeOf(m), "folded");
    m.reg.register("ecco-weather-solar-card");
    await settle();
    assert.equal((slot(m, 0).children as FakeNode[]).length, 1);
    assert.equal(m.made.filter((c) => c.tag === "ecco-weather-solar-card").length, 1);
    m.tap();
    assert.equal(modeOf(m), "open");
    assert.equal(m.made.filter((c) => c.tag === "ecco-weather-solar-card").length, 1, "opening it again makes nothing more");
  });

  it("a rotation across 600 px between the placeholder and the registration does not make a second card or leave the sentence", async () => {
    const m = mount(768);
    await settle();
    m.setWidth(390);
    m.setWidth(768);
    m.reg.register("ecco-weather-solar-card");
    await settle();
    m.setWidth(390);
    m.setWidth(768);
    assert.equal(m.made.filter((c) => c.tag === "ecco-weather-solar-card").length, 1);
    assert.equal((slot(m, 0).children as FakeNode[]).length, 1);
  });

  it("no double instance, no leaked listener, no loop: one registration makes one card; a second registration signal makes nothing; the click listener count does not change; the registry was asked once per tag", async () => {
    const m = mount(768);
    await settle();
    const clicks = (m.root.listeners.get("click") ?? []).length;
    assert.equal(clicks, 1);
    m.reg.register("ecco-weather-solar-card");
    m.reg.register("ecco-weather-solar-card");
    await settle();
    m.set(calm());
    m.set(calm());
    await settle();
    assert.equal(m.made.filter((c) => c.tag === "ecco-weather-solar-card").length, 1);
    assert.equal((m.root.listeners.get("click") ?? []).length, clicks);
    assert.equal(m.reg.asked.filter((t) => t === "ecco-weather-solar-card").length, 2, "once for the first wait and once for the late registration, never again");
  });

  it("a card that never registers keeps its sentence, and nothing loops or is made", async () => {
    const m = mount(768);
    await settle();
    for (let i = 0; i < 5; i++) m.set(calm());
    await settle();
    assert.deepEqual(textOf(slot(m, 0)), [WORDS.notInstalled]);
    assert.equal(m.made.filter((c) => c.tag === "ecco-weather-solar-card").length, 0);
    assert.equal(m.reg.asked.filter((t) => t === "ecco-weather-solar-card").length, 2);
  });

  it("a new setConfig between the placeholder and the registration drops the old tile: its late answer is ignored", async () => {
    const m = mount(768);
    await settle();
    const oldSlot = slot(m, 0);
    m.card.setConfig(RAW);
    m.card.hass = { states: calm() };
    await settle();
    m.reg.register("ecco-weather-solar-card");
    await settle();
    assert.deepEqual(textOf(oldSlot), [WORDS.notInstalled], "the dropped tile's slot is untouched");
    assert.equal(m.made.filter((c) => c.tag === "ecco-weather-solar-card").length, 1, "the new configuration's own tile made its card; the dropped one made none");
  });

  it("a hosted card that registers but cannot be built keeps the sentence and does not loop", async () => {
    const reg = registry();
    const card: Card = new EccoPhoneFoldCard();
    card.now = () => NOW;
    card.widthPx = () => 768;
    let calls = 0;
    card.useEnv({
      loadCardHelpers: () => Promise.resolve({ createCardElement: () => { calls += 1; return Promise.resolve({ localName: "hui-error-card" } as unknown as HTMLElement); } }),
      isDefined: (t) => reg.defined.has(t),
      whenDefined: (t) => reg.when(t),
      createElement: (t) => new FakeChild(t) as unknown as HTMLElement,
      delay: () => Promise.resolve("timeout"),
    });
    card.setConfig({ ...RAW, cards: [RAW.cards[0]] });
    card.hass = { states: calm() };
    await settle();
    reg.register("ecco-weather-solar-card");
    await settle();
    card.hass = { states: calm() };
    await settle();
    const root = (card as unknown as { shadowRoot: FakeRoot }).shadowRoot;
    const kids = root.regions.get("kids") as FakeRegion;
    assert.equal(((kids.children[0] as FakeNode).children as FakeNode[]).length, 1);
    assert.equal(calls, 1, "the helper was asked once for the late registration and never again");
  });

  it("the late-registration code adds no listener, timer, storage or call of its own", () => {
    const src = readFileSync(join(SRC, "ecco-phone-fold-card.ts"), "utf8").replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:"'`])\/\/.*$/gm, "$1");
    const body = /private _lateRegistration[\s\S]*?\n  }\n/.exec(src)?.[0] ?? "";
    assert.ok(body.length > 100, "the method exists");
    assert.doesNotMatch(body, /addEventListener|setTimeout|setInterval|localStorage|callService|fetch\s*\(/);
  });
});

// keep the unused import honest: FakeRoot is the stand-in the helpers above are typed with
void FakeRoot;
