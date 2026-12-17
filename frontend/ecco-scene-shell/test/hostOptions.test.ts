// Home Assistant's own card options are not forwarded to a hosted child (the isolated Home Assistant run showed that createCardElement does not apply them and a strict child refuses them).
import { test } from "node:test";
import assert from "node:assert/strict";
import { HUI_CARD_OPTIONS, childConfig } from "../src/host/childHost.ts";

const SHARED = { perf: "full", motion: "auto" } as never;

test("hui-card options are stripped from the config a child is created with, nothing else is", () => {
  const entry = { type: "custom:ecco-strategy-card", view: "today", plan: { entity_prefix: "ecco_clock_dongle" }, visibility: [{ condition: "screen", media_query: "(min-width: 700px)" }], grid_options: { columns: 6 }, card_mod: { style: ":host { outline: 1px solid red; }" }, layout_options: { grid_columns: 2 }, view_layout: { "grid-column": "span 2" } } as never;
  const cfg = childConfig(entry, SHARED);
  for (const k of HUI_CARD_OPTIONS) assert.equal(k in cfg, false, k + " must not be forwarded");
  assert.equal(cfg["type"], "custom:ecco-strategy-card");
  assert.equal(cfg["view"], "today");
  assert.deepEqual(cfg["plan"], { entity_prefix: "ecco_clock_dongle" });
  assert.equal(cfg["surface"], "dock");
  assert.equal(cfg["theme"], "dark");
});

test("the entry itself is not mutated, and an entry without options comes out as before", () => {
  const entry = { type: "custom:ecco-charging-card", view: "tonight", visibility: [] } as never;
  childConfig(entry, SHARED);
  assert.ok("visibility" in (entry as object));
  const plain = childConfig({ type: "custom:ecco-charging-card", view: "gentle" } as never, SHARED);
  assert.deepEqual(plain, { type: "custom:ecco-charging-card", view: "gentle", surface: "dock", theme: "dark", perf: "full", motion: "auto" });
});
