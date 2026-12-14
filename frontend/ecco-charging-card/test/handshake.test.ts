// UI3: the handshake with the scene shell. The card answers the shell's request for its gauge model, and draws no gauge of its own
// while the shell draws it on the scene (data-scene-gauge="on").
import { test, before } from "node:test";
import assert from "node:assert/strict";
import { DEV, IDS, NOW, TZ, charging } from "./support/fixtures.ts";
import type { States } from "./support/fixtures.ts";
import { flatten, loadCardClass } from "./support/loadCard.ts";
import type { CardClass } from "./support/loadCard.ts";

let Card: CardClass;
before(async () => {
  Card = await loadCardClass();
});

function mount(states: States, cfg: Record<string, unknown> = {}) {
  const card = new Card();
  card.now = () => NOW;
  card.setConfig({ type: "custom:ecco-charging-card", view: "gentle", device: DEV, plan: { reserve: "input_number.ecco_minimum_reserve_soc", battery_soc: IDS.battery_soc }, ...cfg });
  card.hass = { states, config: { time_zone: TZ }, themes: { darkMode: true }, callService: () => Promise.resolve() };
  return card;
}

test("the shell's request makes the card publish its gauge model again (it may have published before it was in the tree)", () => {
  const card = mount(charging());
  flatten(card.render());
  const events: Array<{ type: string; detail: { levelPct?: number } }> = [];
  (card as unknown as { dispatchEvent: (e: unknown) => boolean }).dispatchEvent = (e) => { events.push(e as never); return true; };
  (card as unknown as { updated: (c: unknown) => void }).updated(new Map());
  assert.equal(events.length, 1, "first publication");
  (card as unknown as { updated: (c: unknown) => void }).updated(new Map());
  assert.equal(events.length, 1, "unchanged: not repeated");
  let stopped = false;
  (card as unknown as { _onGaugeRequest: (e: Event) => void })._onGaugeRequest({ stopPropagation: () => { stopped = true; } } as unknown as Event);
  assert.equal(stopped, true, "the request does not travel further up the tree");
  assert.equal(events.length, 2, "published again on request");
  assert.equal(events[1]?.type, "ecco-gauge-model");
  assert.equal(events[1]?.detail.levelPct, 57.4);
});

test("while the shell draws the gauge (data-scene-gauge on) the dock draws none and the number stays in the title; off, it draws its own", () => {
  const own = mount(charging());
  assert.match(flatten(own.render()), /class="ecco-gauge /, "no shell: the dock draws the gauge");
  const hosted = mount(charging());
  (hosted as unknown as { sceneGauge: string }).sceneGauge = "on";
  const markup = flatten(hosted.render());
  assert.doesNotMatch(markup, /class="ecco-gauge /, "the shell draws it on the plate");
  (hosted as unknown as { sceneGauge: string | null }).sceneGauge = null;
  assert.match(flatten(hosted.render()), /class="ecco-gauge /, "the shell took it away again: the dock draws it");
});
