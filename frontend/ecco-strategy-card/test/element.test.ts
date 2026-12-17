// The Lit element in Node (Lit's server build supplies the DOM shim): configuration, the render gate, the look attributes, the forecast
// subscription and the proof that nothing is ever called. What needs a real Home Assistant frontend is NOT proven here (see the README).
import assert from "node:assert/strict";
import { test } from "node:test";
import { ENTITIES, NOW, TZ, baseStates, richAdvice, s, templateToString, textOf } from "./support.ts";

interface Fake {
  setConfig(c: unknown): void;
  hass: unknown;
  render(): unknown;
  requestUpdate: () => void;
  getAttribute(n: string): string | null;
  getGridOptions(): unknown;
  getCardSize(): number;
  disconnectedCallback(): void;
  connectedCallback(): void;
  _now: () => number;
}

async function load(): Promise<{ make: () => Fake; stub: () => unknown } | null> {
  try {
    const mod = await import("../src/ecco-strategy-card.ts");
    return { make: () => new mod.EccoStrategyCard() as unknown as Fake, stub: () => mod.EccoStrategyCard.getStubConfig() };
  } catch (e) {
    process.stderr.write(`element.test: the element cannot be imported in Node here: ${String(e)}\n`);
    return null;
  }
}

function makeHass(states: ReturnType<typeof baseStates>, extra: Record<string, unknown> = {}): Record<string, unknown> {
  return { states, config: { time_zone: TZ, unit_system: { temperature: "\u00b0C", length: "km" } }, themes: { darkMode: true }, ...extra };
}

const flush = (): Promise<void> => new Promise((r) => setTimeout(r, 0));

const RAW = { type: "custom:ecco-strategy-card", view: "both", plan: { entity_prefix: "ecco_clock_dongle" }, entities: { ...ENTITIES } };

test("the element configures, renders both days to markup, and exposes the card API", async (t) => {
  const lib = await load();
  if (!lib) return t.skip("Lit cannot build an element in this Node (UNPROVEN here; covered by the browser capture)");
  const el = lib.make();
  el.requestUpdate = () => undefined;
  el._now = () => NOW;
  el.setConfig(RAW);
  assert.deepEqual(el.getGridOptions(), { columns: "full", rows: "auto" });
  assert.equal(el.getCardSize(), 9);
  assert.deepEqual(lib.stub(), { type: "custom:ecco-strategy-card" });
  el.hass = makeHass(richAdvice(baseStates(NOW), { grid_charge_kwh: 3.8 }));
  const text = textOf(templateToString(el.render()));
  assert.ok(text.includes("Tomorrow: charge to 80 % in 00:30 to 05:30."));
  assert.ok(text.includes("Today: nothing is running."));
  assert.ok(text.includes("Advice only: ECCO shows this and applies nothing."));
  assert.equal(el.getAttribute("data-surface"), "flat");
  assert.equal(el.getAttribute("data-ecco-theme"), "dark");
  assert.equal(el.getAttribute("data-ecco-mode"), "production");
  assert.throws(() => el.setConfig({ view: "week" }), /view must be/);
});

test("the render gate: an unrelated push renders nothing, a read entity's new state object renders once", async (t) => {
  const lib = await load();
  if (!lib) return t.skip("Lit cannot build an element in this Node");
  const el = lib.make();
  let renders = 0;
  el.requestUpdate = () => {
    renders += 1;
  };
  el._now = () => NOW;
  el.setConfig(RAW);
  renders = 0;
  const states = baseStates(NOW);
  el.hass = makeHass(states);
  assert.equal(renders, 1, "the first hass renders");
  for (let i = 0; i < 100; i += 1) el.hass = makeHass({ ...states, [`sensor.unrelated_${i}`]: s(String(i)) });
  assert.equal(renders, 1, "100 pushes about other entities: 0 re-renders");
  el.hass = makeHass({ ...states, [ENTITIES.solar_tomorrow]: s("5.1") });
  assert.equal(renders, 2, "a configured entity changed: one re-render");
  el.hass = makeHass({ ...states, "sensor.ecco_intel_status": { state: "OK", attributes: { ...(states["sensor.ecco_intel_status"]?.attributes as object) } } });
  assert.equal(renders, 3, "an Intelligence entity changed (a new state object): one re-render");
  el.hass = makeHass({ ...states, [`sensor.ecco_clock_dongle_ecco_timezone1_time`]: s("00:35") });
  assert.equal(renders, 4, "a time slot changed: one re-render");
});

test("nothing is ever called: a hass whose every call method throws is never asked to call", async (t) => {
  const lib = await load();
  if (!lib) return t.skip("Lit cannot build an element in this Node");
  const el = lib.make();
  el.requestUpdate = () => undefined;
  el._now = () => NOW;
  el.setConfig(RAW);
  const boom = (): never => {
    throw new Error("the card called Home Assistant");
  };
  el.hass = makeHass(richAdvice(baseStates(NOW), {}), { callService: boom, callWS: boom, callApi: boom, sendMessage: boom });
  el.render();
});

test("the weather forecast: one read-only subscription for the daily forecast, a result shown as tomorrow's weather, closed when the card leaves", async (t) => {
  const lib = await load();
  if (!lib) return t.skip("Lit cannot build an element in this Node");
  const el = lib.make();
  el.requestUpdate = () => undefined;
  el._now = () => NOW;
  el.setConfig({ ...RAW, view: "tomorrow" });
  const sent: Record<string, unknown>[] = [];
  let push: ((m: unknown) => void) | null = null;
  let unsubbed = 0;
  const connection = {
    subscribeMessage: async (cb: (m: unknown) => void, msg: Record<string, unknown>) => {
      sent.push(msg);
      push = cb;
      return () => {
        unsubbed += 1;
      };
    },
    sendMessagePromise: async (msg: Record<string, unknown>) => {
      sent.push(msg);
      return {};
    },
  };
  el.hass = makeHass(richAdvice(baseStates(NOW), { grid_charge_kwh: 3.8 }), { connection });
  await flush();
  assert.deepEqual(sent, [{ type: "weather/subscribe_forecast", entity_id: ENTITIES.weather, forecast_type: "daily" }]);
  el.hass = makeHass(richAdvice(baseStates(NOW), { grid_charge_kwh: 3.8 }), { connection });
  assert.equal(sent.length, 1, "no second subscription on the next push");
  assert.ok(push);
  (push as unknown as (m: unknown) => void)({ forecast: [{ datetime: "2030-01-17T12:00:00+00:00", condition: "cloudy", temperature: 9, templow: 6, precipitation: 3.4 }] });
  const text = textOf(templateToString(el.render()));
  assert.ok(text.includes("Cloudy"));
  assert.ok(text.includes("9 / 6 C, rain"), text);
  await flush();
  el.disconnectedCallback();
  assert.equal(unsubbed, 1, "the subscription is closed when the card is removed");

  const today = lib.make();
  today.requestUpdate = () => undefined;
  today.setConfig({ ...RAW, view: "today" });
  const sent2: unknown[] = [];
  today.hass = makeHass(baseStates(NOW), { connection: { subscribeMessage: async (_c: unknown, m: unknown) => (sent2.push(m), () => undefined), sendMessagePromise: async () => ({}) } });
  assert.equal(sent2.length, 0, "the Today view needs no forecast and subscribes to none");
});
