// The Phone Fold card (HA7): its configuration, the rule that holds the panel open while the forecast cannot be trusted, and the element on a phone and on a wider card. Each test below FAILS on the
// tree before this change (the card is new). A hand-made mutant list proves that removing any one reason of the rule makes the rule test fail.
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { describe, it } from "node:test";
import { fileURLToPath, pathToFileURL } from "node:url";

import { PHONE_FOLD_BELOW_PX } from "../../ecco-design/src/phonefold.ts";
import { CONTENTS_DEFAULT, DEFAULT_STALE_HOURS, TITLE_DEFAULT, WORDS, childConfig, forecastFold, normaliseConfig } from "../src/model.ts";
import type { Fold, StatesLike } from "../src/model.ts";
import { FakeChild, FakeRoot, installDomShim } from "./dom-shim.ts";
import type { FakeNode, FakeRegion } from "./dom-shim.ts";

const SRC = join(dirname(fileURLToPath(import.meta.url)), "..", "src");
const shim = installDomShim();
const mod = await import("../src/ecco-phone-fold-card.ts");
const { EccoPhoneFoldCard, TAG } = mod;
type Card = InstanceType<typeof EccoPhoneFoldCard>;

const NOW = Date.parse("2026-12-16T12:00:00Z");
const HOUR = 3_600_000;
const W = "weather.forecast_home";
const DAMP = "sensor.ecco_intent_pv_dampening";
const iso = (msAgo: number): string => new Date(NOW - msAgo).toISOString();
const RAW = {
  type: `custom:${TAG}`,
  weather: W,
  dampening: DAMP,
  cards: [
    { type: "custom:ecco-weather-solar-card", layout: "daily_compact", daily_days: 7, grid_options: { columns: "full", rows: "auto" } },
    { type: "entities", title: "Forecast dampening in use and the advised windows", entities: [{ type: "simple-entity", entity: DAMP }] },
  ],
};
const calm = (): StatesLike => ({ [W]: { state: "cloudy", last_updated: iso(20 * 60_000) }, [DAMP]: { state: "0.85", last_updated: iso(60_000) } });

describe("configuration", () => {
  it("a good configuration is kept; the defaults are plain words and the weather card's own 3 h limit", () => {
    const c = normaliseConfig(RAW);
    assert.equal(c.title, TITLE_DEFAULT);
    assert.equal(c.contents, CONTENTS_DEFAULT);
    assert.equal(c.staleHours, DEFAULT_STALE_HOURS);
    assert.equal(DEFAULT_STALE_HOURS, 3);
    assert.equal(c.cards.length, 2);
    assert.equal(c.theme, "auto");
  });

  it("a mistake is refused by name: an unknown option, a missing or bad entity id, a bad limit, a bad card list", () => {
    const bad: Array<[Record<string, unknown>, RegExp]> = [
      [{ ...RAW, phone_fold: true }, /unknown option 'phone_fold'/], [{ ...RAW, weather: undefined }, /weather must be/], [{ ...RAW, weather: "Weather.X" }, /weather must be/],
      [{ ...RAW, dampening: "x" }, /dampening must be/], [{ ...RAW, stale_hours: 0 }, /stale_hours/], [{ ...RAW, stale_hours: 200 }, /stale_hours/], [{ ...RAW, stale_hours: "3" }, /stale_hours/],
      [{ ...RAW, theme: "red" }, /theme/], [{ ...RAW, cards: [] }, /cards must list/], [{ ...RAW, cards: [{ type: "" }] }, /every card needs a type/], [{ ...RAW, cards: [1] }, /every card needs a type/],
      [{ ...RAW, cards: Array.from({ length: 7 }, () => ({ type: "markdown" })) }, /cards must list/], [{ ...RAW, title: "x".repeat(81) }, /title/], [{ ...RAW, title: "caf\u00e9" }, /title/],
    ];
    for (const [cfg, re] of bad) assert.throws(() => normaliseConfig(cfg), re, JSON.stringify(cfg).slice(0, 80));
    assert.throws(() => normaliseConfig(null), /mapping/);
    assert.throws(() => normaliseConfig([RAW]), /mapping/);
  });

  it("a hosted card loses the keys of Home Assistant's own wrapper and keeps card_mod", () => {
    const c = childConfig({ type: "custom:x", grid_options: { columns: "full" }, visibility: [], layout_options: {}, view_layout: {}, card_mod: { style: "a" }, layout: "daily_compact" });
    assert.deepEqual(c, { type: "custom:x", card_mod: { style: "a" }, layout: "daily_compact" });
  });
});

type RuleFn = (s: StatesLike, c: { weather: string; dampening: string; staleHours: number }, now: number) => Fold;
const CFG = { weather: W, dampening: DAMP, staleHours: 3 };
/** HA8 (VH3-04): a configuration that also watches one hosted-tile entity (the dump-window sensor, whose normal state NONE is readable); lateAndTiles.test.ts has the full set. */
const TILE = "sensor.ecco_intent_dump_window";
const CFG_T = { ...CFG, tiles: [TILE] };
const CASES: Array<[string, string, () => StatesLike]> = [
  ["weather", "missing", () => ({ [DAMP]: { state: "0.85" } })],
  ["weather", "unavailable", () => ({ ...calm(), [W]: { state: "unavailable", last_updated: iso(1000) } })],
  ["weather", "unknown", () => ({ ...calm(), [W]: { state: "unknown", last_updated: iso(1000) } })],
  ["weather", "empty", () => ({ ...calm(), [W]: { state: "", last_updated: iso(1000) } })],
  ["weather-stale", "four hours old", () => ({ ...calm(), [W]: { state: "cloudy", last_updated: iso(4 * HOUR) } })],
  ["weather-stale", "no usable time", () => ({ ...calm(), [W]: { state: "cloudy" } })],
  ["weather-stale", "an unreadable time", () => ({ ...calm(), [W]: { state: "cloudy", last_updated: "yesterday" } })],
  ["dampening", "missing", () => ({ [W]: calm()[W] })],
  ["dampening", "unavailable", () => ({ ...calm(), [DAMP]: { state: "unavailable" } })],
  ["dampening", "unknown", () => ({ ...calm(), [DAMP]: { state: "unknown" } })],
  ["dampening", "not a number", () => ({ ...calm(), [DAMP]: { state: "high" } })],
  ["dampening", "below zero", () => ({ ...calm(), [DAMP]: { state: "-0.1" } })],
  ["dampening", "above one", () => ({ ...calm(), [DAMP]: { state: "1.2" } })],
];

function assertRule(rule: RuleFn): void {
  const ok = rule(calm(), CFG, NOW);
  assert.deepEqual({ forced: ok.forced, reasons: ok.reasons, status: ok.status }, { forced: false, reasons: [], status: "Forecast dampening in use: 0.85" }, "a fresh weather entity and a readable factor fold");
  for (const edge of ["0", "1", "0.00", "1.00", "0.5"]) assert.equal(rule({ ...calm(), [DAMP]: { state: edge } }, CFG, NOW).forced, false, `a factor of ${edge} is trusted`);
  assert.equal(rule({ ...calm(), [W]: { state: "cloudy", last_updated: iso(2 * HOUR + 59 * 60_000) } }, CFG, NOW).forced, false, "just inside the limit");
  for (const [code, what, make] of CASES) {
    const r = rule(make(), CFG, NOW);
    assert.equal(r.forced, true, `${what}: must hold the panel open`);
    assert.ok(r.reasons.includes(code), `${what}: ${code} in ${JSON.stringify(r.reasons)}`);
  }
  const t = rule({ ...calm(), [TILE]: { state: "unavailable" } }, CFG_T, NOW);
  assert.ok(t.forced && t.reasons.includes("tile"), "a hosted tile's entity that cannot be read holds the panel open (HA8)");
  assert.equal(rule({ ...calm(), [TILE]: { state: "NONE" } }, CFG_T, NOW).forced, false, "NONE is a normal state of the dump-window sensor (HA8)");
}

describe("R3(d): the rule", () => {
  it("every reason holds the panel open and is named; the calm world folds and says the dampening figure", () => {
    assertRule(forecastFold);
    assert.equal(forecastFold(calm(), CFG, NOW).status, "Forecast dampening in use: 0.85");
    assert.equal(forecastFold(CASES[0]![2](), CFG, NOW).status, WORDS.weatherUnread);
    assert.equal(forecastFold(CASES[4]![2](), CFG, NOW).status, WORDS.weatherStale);
    assert.equal(forecastFold(CASES[8]![2](), CFG, NOW).status, WORDS.dampeningUnread);
    assert.equal(forecastFold(calm(), { ...CFG, staleHours: 0.25 }, NOW).forced, true, "the limit is the configured one");
  });

  it("MUTANTS: removing any one reason, or widening the limit, makes the rule test fail", async () => {
    const dir = mkdtempSync(join(tmpdir(), "ecco-phonefold-mut-"));
    const src = readFileSync(join(SRC, "model.ts"), "utf8");
    const load = async (name: string, text: string): Promise<RuleFn> => {
      const f = join(dir, `${name}.ts`);
      writeFileSync(f, text);
      return ((await import(pathToFileURL(f).href)) as { forecastFold: RuleFn }).forecastFold;
    };
    assertRule(await load("control", src));
    const codes = [...new Set([...src.matchAll(/r\.push\("([a-z-]+)"\)/g)].map((m) => m[1] as string))];
    assert.deepEqual(codes.sort(), ["dampening", "tile", "weather", "weather-stale"], "HA8 added the tile reason");
    const survivors: string[] = [];
    for (const code of codes) {
      try {
        assertRule(await load(`mut_${code}`, src.replace(`r.push("${code}")`, "void 0")));
        survivors.push(code);
      } catch {
        /* caught */
      }
    }
    assert.deepEqual(survivors, []);
    for (const [name, from, to] of [
      ["stale-forever", "nowMs - at > cfg.staleHours * HOUR_MS", "false"],
      ["factor-range", "n < 0 || n > 1", "n < 0"],
      ["no-timestamp-ok", "at === null || nowMs - at > cfg.staleHours * HOUR_MS", "at !== null && nowMs - at > cfg.staleHours * HOUR_MS"],
    ] as const) {
      assert.ok(src.includes(from), name);
      let caught = false;
      try {
        assertRule(await load(`mut_${name}`, src.replace(from, to)));
      } catch {
        caught = true;
      }
      assert.equal(caught, true, `${name} must be caught`);
    }
  });
});

interface Made {
  card: Card;
  root: FakeRoot;
  made: FakeChild[];
  setWidth: (w: number | null) => void;
  set: (s: StatesLike) => void;
  tap: () => void;
}

function mount(width: number | null = 390, states: StatesLike = calm(), raw: Record<string, unknown> = RAW): Made {
  const card: Card = new EccoPhoneFoldCard();
  card.now = () => NOW;
  let w = width;
  card.widthPx = () => w;
  const made: FakeChild[] = [];
  card.useEnv({
    isDefined: () => true,
    whenDefined: () => Promise.resolve(),
    createElement: (tag) => {
      const c = new FakeChild(tag);
      made.push(c);
      return c as unknown as HTMLElement;
    },
    delay: () => new Promise(() => undefined),
  });
  card.setConfig(raw);
  const root = (card as unknown as { shadowRoot: FakeRoot }).shadowRoot;
  let cur = states;
  const set = (s: StatesLike): void => {
    cur = s;
    card.hass = { states: s, themes: { darkMode: true } };
  };
  set(states);
  return { card, root, made, setWidth: (x) => { w = x; set(cur); }, set, tap: () => root.click({ "data-pfold-toggle": "" }) };
}
const settle = async (): Promise<void> => {
  for (let i = 0; i < 6; i++) await Promise.resolve();
};
const kidsOf = (m: Made): FakeRegion => m.root.regions.get("kids") as FakeRegion;
const modeOf = (m: Made): string | null => kidsOf(m).attrs.get("data-pfold-mode") ?? null;
const heldKids = (m: Made): FakeNode[] => (kidsOf(m).children as FakeNode[]);

describe("the element", () => {
  it("is defined once, announced once and offers a stub configuration", () => {
    assert.equal(shim.defined.get(TAG), EccoPhoneFoldCard);
    assert.equal(TAG, "ecco-phone-fold-card");
    assert.equal((shim.window.customCards ?? []).filter((c) => c.type === TAG).length, 1);
    assert.deepEqual(normaliseConfig({ ...EccoPhoneFoldCard.getStubConfig(), type: `custom:${TAG}` }).cards.length, 1);
  });

  it("R1: at 600 px and above, or with the width unknown, there is no heading and no chrome: the hosted cards are made at once and drawn one under the other", async () => {
    for (const w of [PHONE_FOLD_BELOW_PX, 768, 1280, 1920, null]) {
      const m = mount(w);
      await settle();
      assert.equal(m.root.region("fold"), "", `no heading at ${w}`);
      assert.deepEqual([...kidsOf(m).attrs.keys()], [], `no attribute on the container at ${w}`);
      assert.equal(heldKids(m).length, 2, `both hosted cards are in the panel at ${w}`);
      assert.deepEqual(m.made.map((c) => c.tag), ["ecco-weather-solar-card", "hui-entities-card"], "both hosted cards are made (with Home Assistant's own helper in the browser; by tag here)");
    }
  });

  it("the card measures itself: its own width on a page under 600 px; a narrow column on a wide page is not a phone", async () => {
    const m = mount(null);
    // the real measurement path: the card reads clientWidth and its owner document's window into _width (the test's own widthPx override is not used)
    const el = m.card as unknown as { clientWidth?: number; ownerDocument?: unknown; _measure: () => void; _width: number | null };
    const widthOf = (own: number | undefined, page: number | undefined): number | null => {
      el.clientWidth = own;
      el.ownerDocument = page === undefined ? undefined : { defaultView: { innerWidth: page } };
      el._measure();
      return el._width;
    };
    assert.equal(widthOf(358, 390), 358, "a phone");
    for (const [own, page] of [[450, 768], [450, 1280], [499, 600]] as const) assert.ok((widthOf(own, page) ?? 0) >= PHONE_FOLD_BELOW_PX, `${own} px column on a ${page} px page is not a phone`);
    assert.equal(widthOf(358, undefined), 358, "no page information: the card's own width decides");
    assert.equal(widthOf(undefined, 390), null, "an unmeasured card is not a phone");
  });

  it("R2: folded at 390 px with nothing wrong: ONE heading button, the dampening figure as the status line, the container hidden and nothing made", async () => {
    const m = mount(390);
    await settle();
    const head = m.root.region("fold");
    assert.equal(modeOf(m), "folded");
    assert.equal((head.match(/<button/g) ?? []).length, 1);
    assert.match(head, /<button type="button" class="ecco-pfold__btn" id="ecco-pfold-weather-head" aria-expanded="false" aria-controls="ecco-pfold-weather-body" aria-disabled="false" data-pfold-toggle>/);
    assert.ok(head.includes(TITLE_DEFAULT) && head.includes(CONTENTS_DEFAULT));
    assert.match(head, /data-pfold-status title="Forecast dampening in use: 0.85">Forecast dampening in use: 0.85<\/span>/);
    const a = kidsOf(m).attrs;
    assert.equal(a.get("id"), "ecco-pfold-weather-body");
    assert.equal(a.get("role"), "region");
    assert.equal(a.get("aria-labelledby"), "ecco-pfold-weather-head");
    assert.equal(a.get("hidden"), "");
    assert.equal(m.made.length, 0, "no hosted card is made while folded (the weather card subscribes to forecasts when it connects)");
    assert.equal(heldKids(m).length, 0);
  });

  it("R2: a tap opens it (the hosted cards are made and get hass, the status line goes), a second tap folds it (the cards are kept, hidden); the tap sends nothing", async () => {
    const m = mount(390);
    m.tap();
    await settle();
    assert.equal(modeOf(m), "open");
    assert.match(m.root.region("fold"), /aria-expanded="true"/);
    assert.ok(!m.root.region("fold").includes("data-pfold-status"));
    assert.equal(kidsOf(m).attrs.has("hidden"), false);
    assert.equal(m.made.length, 2);
    assert.deepEqual((m.made[0]?.config as Record<string, unknown>), { type: "custom:ecco-weather-solar-card", layout: "daily_compact", daily_days: 7 }, "the wrapper's own keys are not forwarded");
    assert.ok((m.made[0] as FakeChild).hass !== undefined && (m.made[0] as FakeChild).hass !== null, "the hosted card got hass");
    m.tap();
    assert.equal(modeOf(m), "folded");
    assert.equal(m.made.length, 2, "the cards are kept, not made again");
    m.tap();
    assert.equal(modeOf(m), "open");
    assert.equal(m.made.length, 2);
  });

  it("R3(d): a forecast that cannot be trusted holds the panel open at 390 px whatever the person tapped, and says why; a tap does nothing; when it is trusted again the choice returns", async () => {
    const stale = { ...calm(), [W]: { state: "cloudy", last_updated: iso(5 * HOUR) } };
    for (const [name, s, words] of [["stale", stale, WORDS.weatherStale], ["unavailable", { ...calm(), [W]: { state: "unavailable" } }, WORDS.weatherUnread], ["no factor", { ...calm(), [DAMP]: { state: "unknown" } }, WORDS.dampeningUnread]] as const) {
      const m = mount(390, s as StatesLike);
      await settle();
      assert.equal(modeOf(m), "held", name);
      assert.match(m.root.region("fold"), /aria-expanded="true" aria-controls="ecco-pfold-weather-body" aria-disabled="true"/, name);
      assert.ok(m.root.region("fold").includes(words), `${name}: the heading says why`);
      assert.equal(kidsOf(m).attrs.has("hidden"), false);
      assert.equal(heldKids(m).length, 2, `${name}: the panel is drawn`);
      m.tap();
      assert.equal(modeOf(m), "held", `${name}: a tap does nothing`);
      m.set(calm());
      assert.equal(modeOf(m), "folded", `${name}: the ignored tap left no choice behind`);
    }
    const m = mount(390);
    m.tap();
    m.set(stale);
    assert.equal(modeOf(m), "held");
    m.set(calm());
    assert.equal(modeOf(m), "open", "opened by the person, held, trusted again: open");
  });

  it("R3(d): the held states are not folded at any phone width, and the same states at 768 px draw the plain panel", async () => {
    const stale = { ...calm(), [W]: { state: "cloudy", last_updated: iso(5 * HOUR) } };
    for (const w of [320, 390, 599]) assert.equal(modeOf(mount(w, stale)), "held", String(w));
    for (const w of [600, 768, 1280]) {
      const m = mount(w, stale);
      assert.equal(modeOf(m), null);
      assert.equal(m.root.region("fold"), "");
    }
  });

  it("the width crossing 600 px (a rotation) keeps the person's choice: open at 390, plain at 768, open again at 390", async () => {
    const m = mount(390);
    m.tap();
    await settle();
    assert.equal(modeOf(m), "open");
    m.setWidth(768);
    assert.equal(modeOf(m), null);
    assert.equal(m.root.region("fold"), "");
    assert.equal(heldKids(m).length, 2, "the cards stay in the panel");
    m.setWidth(390);
    assert.equal(modeOf(m), "open");
    m.setWidth(599);
    assert.equal(modeOf(m), "open");
    m.setWidth(600);
    assert.equal(modeOf(m), null);
  });

  it("a hosted card that is not installed is replaced by a plain sentence; the other still shows", async () => {
    const card: Card = new EccoPhoneFoldCard();
    card.now = () => NOW;
    card.widthPx = () => 768;
    card.useEnv({ isDefined: () => false, whenDefined: () => new Promise(() => undefined), createElement: (t) => new FakeChild(t) as unknown as HTMLElement, delay: () => Promise.resolve("timeout") });
    card.setConfig(RAW);
    card.hass = { states: calm() };
    for (let i = 0; i < 12; i++) await Promise.resolve();
    const root = (card as unknown as { shadowRoot: FakeRoot }).shadowRoot;
    const kids = root.regions.get("kids") as FakeRegion;
    const first = kids.children[0] as FakeNode;
    assert.equal((first.children[0] as FakeNode).textContent, WORDS.notInstalled);
  });

  it("the source calls no service, opens no connection and stores nothing", () => {
    const src = ["ecco-phone-fold-card.ts", "model.ts"].map((f) => readFileSync(join(SRC, f), "utf8")).join("\n").replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:"'`])\/\/.*$/gm, "$1");
    assert.doesNotMatch(src, /callService|callApi|callWS|fetch\s*\(|XMLHttpRequest|WebSocket|EventSource|localStorage|sessionStorage|indexedDB|document\.cookie|sendBeacon|subscribeMessage|sendMessage/);
    // the only entities it reads are the ones named in its configuration: the two options and (HA8, VH3-04) the list `tiles` that `normaliseConfig` derives from the hosted cards' own configuration (lateAndTiles.test.ts)
    assert.deepEqual([...src.matchAll(/states\[([^\]]+)\]/g)].map((m) => m[1]).sort(), ["cfg.dampening", "cfg.weather", "id"]);
  });
});
