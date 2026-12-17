// Hosting by tag against a faithful stand-in of loadCardHelpers. Home Assistant's real helper cannot run offline: the F1 gate of
// UI_SPEC 8.2 (README, "F1 probe") proves the same behaviour in the real frontend. Nothing here claims it did.
import { test } from "node:test";
import assert from "node:assert/strict";
import { ERROR_CARD_TAGS, REGISTER_WAIT_MS, applyChildAttrs, childConfig, createChild, entryKey, pushHass, waitForRegistration, type HostEnv, type HostedElement } from "../src/host/childHost.ts";

class FakeEl implements HostedElement {
  localName: string;
  hass: unknown = undefined;
  configs: unknown[] = [];
  attrs = new Map<string, string>();
  constructor(tag: string) {
    this.localName = tag;
  }
  setConfig(c: unknown): void {
    this.configs.push(c);
  }
  setAttribute(n: string, v: string): void {
    this.writes += 1;
    this.attrs.set(n, v);
  }
  removeAttribute(n: string): void {
    this.attrs.delete(n);
  }
  getAttribute(n: string): string | null {
    return this.attrs.get(n) ?? null;
  }
  hasAttribute(n: string): boolean {
    return this.attrs.has(n);
  }
  writes = 0;
}

interface Rig {
  env: HostEnv;
  defined: Set<string>;
  waiters: Map<string, Array<() => void>>;
  created: FakeEl[];
  helperCalls: Array<Record<string, unknown>>;
  delays: number[];
  fireDelay: () => void;
  define: (tag: string) => void;
}

function rig(opts: { helpers?: boolean; helperReturns?: (cfg: Record<string, unknown>) => HostedElement; helperThrows?: boolean } = {}): Rig {
  const defined = new Set<string>();
  const waiters = new Map<string, Array<() => void>>();
  const created: FakeEl[] = [];
  const helperCalls: Array<Record<string, unknown>> = [];
  const delays: number[] = [];
  const timers: Array<() => void> = [];
  const define = (tag: string): void => {
    defined.add(tag);
    for (const w of waiters.get(tag) ?? []) w();
    waiters.delete(tag);
  };
  const env: HostEnv = {
    isDefined: (t) => defined.has(t),
    whenDefined: (t) => (defined.has(t) ? Promise.resolve() : new Promise<void>((r) => waiters.set(t, [...(waiters.get(t) ?? []), r]))),
    createElement: (t) => {
      const e = new FakeEl(t);
      created.push(e);
      return e;
    },
    delay: (ms) => {
      delays.push(ms);
      return new Promise((r) => timers.push(() => r("timeout")));
    },
  };
  if (opts.helpers !== false) {
    env.loadCardHelpers = async () => ({
      createCardElement: (cfg) => {
        helperCalls.push(cfg);
        if (opts.helperThrows) throw new Error("bad config");
        if (opts.helperReturns) return opts.helperReturns(cfg);
        const e = new FakeEl(String(cfg.type).replace("custom:", ""));
        e.setConfig(cfg);
        created.push(e);
        return e;
      },
    });
  }
  return { env, defined, waiters, created, helperCalls, delays, fireDelay: () => timers.splice(0).forEach((t) => t()), define };
}

const SHARED = { perf: "auto", motion: "auto" } as const;
const ENTRY = { type: "custom:ecco-charging-card", view: "tonight" };

test("a registered child is created through the helper with surface dock and theme dark, and nothing else rewritten", async () => {
  const r = rig();
  r.define("ecco-charging-card");
  const res = await createChild(ENTRY, r.env, SHARED);
  assert.equal(res.kind, "element");
  assert.equal((res as { via: string }).via, "helpers");
  assert.deepEqual(r.helperCalls[0], { type: "custom:ecco-charging-card", view: "tonight", surface: "dock", theme: "dark", perf: "auto", motion: "auto" });
  assert.deepEqual(childConfig(ENTRY, SHARED), r.helperCalls[0]);
});

test("a child whose tag has not registered yet is waited for (3 s); registering in time gives the element, not an error card", async () => {
  const r = rig();
  const p = createChild(ENTRY, r.env, SHARED);
  await Promise.resolve();
  r.define("ecco-charging-card");
  const res = await p;
  assert.equal(res.kind, "element");
  assert.equal(REGISTER_WAIT_MS, 3000);
  assert.deepEqual(r.delays, [3000]);
});

test("a child that never registers shows the placeholder (never a blank), naming the tag", async () => {
  const r = rig();
  const p = createChild(ENTRY, r.env, SHARED);
  await Promise.resolve();
  r.fireDelay();
  const res = await p;
  assert.deepEqual(res, { kind: "placeholder", tag: "ecco-charging-card", reason: "not-installed" });
  assert.equal(r.helperCalls.length, 0, "the helper is never asked to build a card that does not exist");
});

test("a late registration is noticed (the dock is built then)", async () => {
  const r = rig();
  const late = waitForRegistration(ENTRY, r.env);
  r.define("ecco-charging-card");
  assert.equal(await late, true);
  assert.equal(await waitForRegistration(ENTRY, r.env), true);
  assert.equal(await waitForRegistration({ type: "markdown" }, r.env), false, "built-in cards are not waited for");
});

test("without loadCardHelpers: whenDefined with a 3 s timeout, then createElement and setConfig", async () => {
  const r = rig({ helpers: false });
  r.define("ecco-charging-card");
  const res = await createChild(ENTRY, r.env, SHARED);
  assert.equal(res.kind, "element");
  assert.equal((res as { via: string }).via, "fallback");
  assert.equal(r.created.length, 1);
  assert.equal((r.created[0]!.configs[0] as { surface: string }).surface, "dock");
  const none = rig({ helpers: false });
  const p = createChild(ENTRY, none.env, SHARED);
  await Promise.resolve();
  none.fireDelay();
  assert.equal(((await p) as { reason: string }).reason, "not-installed");
});

test("Home Assistant's own error card, or a throwing helper, becomes the 'could not be built' placeholder", async () => {
  const errCard = rig({ helperReturns: () => new FakeEl(ERROR_CARD_TAGS[0]!) });
  errCard.define("ecco-charging-card");
  assert.deepEqual(await createChild(ENTRY, errCard.env, SHARED), { kind: "placeholder", tag: "ecco-charging-card", reason: "not-built" });
  const thrower = rig({ helperThrows: true });
  thrower.define("ecco-charging-card");
  assert.equal(((await createChild(ENTRY, thrower.env, SHARED)) as { reason: string }).reason, "not-built");
});

test("built-in card types go straight to the helper (HA loads its own lazily); the tag maps to hui-*-card", async () => {
  const r = rig();
  const res = await createChild({ type: "markdown", content: "x" }, r.env, SHARED);
  assert.equal(res.kind, "element");
  assert.equal((res as { tag: string }).tag, "hui-markdown-card");
  assert.equal(r.delays.length, 0);
});

test("pushHass sets element.hass and never rebuilds; one failing child does not stop the others", () => {
  const a = new FakeEl("a");
  const bad = { get hass(): unknown { return undefined; }, set hass(_v: unknown) { throw new Error("child broke"); } } as unknown as HostedElement;
  const hass = { states: {} };
  assert.equal(pushHass(bad, hass), false);
  assert.equal(pushHass(a, hass), true);
  assert.equal(a.hass, hass);
  assert.equal(a.configs.length, 0, "no setConfig on a hass push");
});

test("the child handshake: theme dark always; perf, motion, wall density and the scene-gauge switch as attributes", () => {
  const e = new FakeEl("x");
  applyChildAttrs(e, { perf: "full", motion: "auto", density: "normal", sceneGauge: false });
  assert.deepEqual([...e.attrs], [["data-ecco-theme", "dark"], ["data-ecco-perf", "full"]]);
  applyChildAttrs(e, { perf: "low", motion: "off", density: "wall", sceneGauge: true });
  assert.equal(e.attrs.get("data-ecco-perf"), "low");
  assert.equal(e.attrs.get("data-ecco-motion"), "off");
  assert.equal(e.attrs.get("data-ecco-density"), "wall");
  assert.equal(e.attrs.get("data-scene-gauge"), "on");
  applyChildAttrs(e, { perf: "low", motion: "auto", density: "normal", sceneGauge: false });
  assert.equal(e.attrs.has("data-scene-gauge"), false);
  assert.equal(e.attrs.has("data-ecco-motion"), false);
});

test("a child is rebuilt only when ITS entry changes: the key is stable under key order", () => {
  assert.equal(entryKey({ type: "custom:a", view: "x", nested: { b: 1, a: 2 } }), entryKey({ nested: { a: 2, b: 1 }, view: "x", type: "custom:a" }));
  assert.notEqual(entryKey({ type: "custom:a", view: "x" }), entryKey({ type: "custom:a", view: "y" }));
});

test("applyChildAttrs is idempotent: an attribute that already has its value is not written again (no attributeChangedCallback loop with a child that re-emits from it)", () => {
  const e = new FakeEl("x");
  const a = { perf: "low", motion: "off", density: "wall", sceneGauge: true } as const;
  applyChildAttrs(e, a);
  const first = e.writes;
  assert.ok(first >= 4);
  applyChildAttrs(e, a);
  applyChildAttrs(e, a);
  assert.equal(e.writes, first, "a second identical call writes nothing");
  applyChildAttrs(e, { ...a, sceneGauge: false });
  assert.equal(e.writes, first, "removing an attribute is not a write");
  assert.equal(e.attrs.has("data-scene-gauge"), false);
});
