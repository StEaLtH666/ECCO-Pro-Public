// The element's API and its render gate, in Node (no DOM): Lit's Node build supplies a minimal HTMLElement, so the element can be
// constructed and driven. It never renders here (rendering needs a connected element: the offline Chrome harness covers that).
import { test } from "node:test";
import assert from "node:assert/strict";
import { EccoSceneShell, TAG } from "../src/ecco-scene-shell.ts";
import { parseConfig } from "../src/config.ts";
import { entryKey } from "../src/host/childHost.ts";
import { NODES, STRIP, baseConfig, calmStates } from "./helpers.ts";

type Spy = { shell: EccoSceneShell; updates: () => number };
function make(over: Record<string, unknown> = {}): Spy {
  const shell = new EccoSceneShell();
  let n = 0;
  const orig = shell.requestUpdate.bind(shell);
  shell.requestUpdate = ((...a: unknown[]) => {
    n += 1;
    return (orig as (...x: unknown[]) => unknown)(...a);
  }) as typeof shell.requestUpdate;
  const c = baseConfig(over);
  shell.setConfig({ type: "custom:ecco-scene-shell", mode: c.mode, nodes: c.nodes, strip_entities: c.strip_entities, today: c.today, protections: c.protections, ...over });
  return { shell, updates: () => n };
}

test("the card's tag, stub configuration and sizes (UI_SPEC 3.1.3 point 4)", () => {
  assert.equal(TAG, "ecco-scene-shell");
  const stub = EccoSceneShell.getStubConfig();
  assert.equal(stub.type, "custom:ecco-scene-shell");
  assert.equal(parseConfig(stub).ok, true, "the card-picker stub is a valid configuration");
  for (const [mode, size] of [["home", 8], ["gentle", 7], ["masters", 6], ["strategy", 8], ["history", 6]] as const) {
    const { shell } = make({ mode });
    assert.equal(shell.getCardSize(), size, mode);
    assert.deepEqual(shell.getGridOptions(), { columns: "full", rows: "auto" });
  }
});

test("setConfig refuses a bad configuration loudly (Home Assistant shows its error card), and accepts a good one", () => {
  const { shell } = make();
  assert.throws(() => shell.setConfig({ mode: "nonsense" }), /ECCO scene shell: .*mode/);
  assert.throws(() => shell.setConfig(null), /needs a configuration/);
  assert.doesNotThrow(() => shell.setConfig({ mode: "history" }));
});

test("the render gate: 100 pushes that change no entity the shell reads cause no re-render; a read entity changing causes one", () => {
  const { shell, updates } = make();
  const states = calmStates();
  shell.hass = { states };
  const first = updates();
  for (let i = 0; i < 100; i++) shell.hass = { states: { ...states, "sensor.example_unrelated": { state: String(i) } } };
  assert.equal(updates(), first, "unrelated pushes");
  shell.hass = { states: { ...states, [NODES.house]: { state: "1500" } } };
  assert.equal(updates(), first + 1, "a node changed");
  shell.hass = { states: { ...states, [NODES.house]: { state: "1500" }, [STRIP.recovery_latch]: { state: "on" } } };
  assert.equal(updates(), first + 2, "a strip entity changed");
});

test("every child gets every hass (they gate their own renders); the shell never rebuilds a child on a hass push", () => {
  const { shell } = make({ docks: [{ type: "custom:ecco-charging-card", view: "tonight" }] });
  const child: { hass?: unknown; configs: number } = { configs: 0 };
  const rec = { key: entryKey({ type: "custom:ecco-charging-card", view: "tonight" }), result: { kind: "element", element: child, via: "helpers", tag: "ecco-charging-card" } };
  (shell as unknown as { _kids: Map<number, unknown> })._kids.set(0, rec);
  const a = { states: calmStates() };
  shell.hass = a;
  assert.equal(child.hass, a);
  const b = { states: { ...a.states, "sensor.example_unrelated": { state: "1" } } };
  shell.hass = b;
  assert.equal(child.hass, b, "even a push that does not re-render the shell reaches the child");
  assert.equal(child.configs, 0, "no setConfig on a push");
  assert.equal((shell as unknown as { _kids: Map<number, unknown> })._kids.get(0), rec, "the record is untouched");
});

test("a changed dock entry rebuilds the children; an unchanged configuration keeps them", () => {
  const { shell } = make({ docks: [{ type: "custom:ecco-charging-card", view: "tonight" }] });
  const kids = (shell as unknown as { _kids: Map<number, unknown> })._kids;
  kids.set(0, { key: "x", result: null });
  shell.setConfig({ mode: "home", docks: [{ type: "custom:ecco-charging-card", view: "tonight" }] });
  assert.equal(kids.size, 1, "same docks: kept");
  shell.setConfig({ mode: "home", docks: [{ type: "custom:ecco-charging-card", view: "gentle" }] });
  assert.equal(kids.size, 0, "a changed dock: rebuilt");
});

test("the F1 helper: renderCount starts at zero (a render counter for the hosting proof)", () => {
  assert.equal(make().shell.renderCount, 0);
});
