// A DOCK is owned by the scene shell: the card must not clear the wall density attribute the shell sets on it (found in the isolated Home Assistant run, lane D2).
import { test, before } from "node:test";
import assert from "node:assert/strict";
import { DEV, IDS, NOW, TZ, base, helpers } from "./support/fixtures.ts";
import { loadCardClass } from "./support/loadCard.ts";
import type { CardClass, CardInstance } from "./support/loadCard.ts";

let Card: CardClass;
before(async () => {
  Card = await loadCardClass();
});

function mount(surface: string, wall: unknown, clientWidth: number, preset: string | null): { card: CardInstance; attrs: Map<string, string> } {
  const card = new Card();
  const attrs = new Map<string, string>();
  if (preset) attrs.set("data-ecco-density", preset);
  Object.assign(card as unknown as Record<string, unknown>, {
    setAttribute: (n: string, v: string) => attrs.set(n, v),
    removeAttribute: (n: string) => attrs.delete(n),
    getAttribute: (n: string) => attrs.get(n) ?? null,
    hasAttribute: (n: string) => attrs.has(n),
    clientWidth,
  });
  card.now = () => NOW;
  card.setConfig({ type: "custom:ecco-charging-card", view: "tonight", device: DEV, surface, wall, plan: { reserve: "input_number.ecco_minimum_reserve_soc", battery_soc: IDS.battery_soc } });
  card.hass = { states: helpers(base()), config: { time_zone: TZ }, themes: { darkMode: true }, callService: () => Promise.resolve() };
  return { card, attrs };
}
const update = (c: CardInstance): void => (c as unknown as { updated(m: Map<string, unknown>): void }).updated(new Map());

test("a dock keeps the wall density the shell gave it, however narrow the dock is", () => {
  const { card, attrs } = mount("dock", "auto", 520, "wall");
  update(card);
  assert.equal(attrs.get("data-ecco-density"), "wall");
});

test("a flat card still decides from its own width (wall from 1600 px, normal below it)", () => {
  const wide = mount("flat", "auto", 1700, null);
  update(wide.card);
  assert.equal(wide.attrs.get("data-ecco-density"), "wall");
  const narrow = mount("flat", "auto", 520, "wall");
  update(narrow.card);
  assert.equal(narrow.attrs.has("data-ecco-density"), false);
  const forced = mount("flat", true, 400, null);
  update(forced.card);
  assert.equal(forced.attrs.get("data-ecco-density"), "wall");
});
