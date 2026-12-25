// A pin never lies over the equipment it describes (DASH-11, the Charge and export page on a phone). The geometry is the generic V4 routing the private plates share, so the
// numbers here are the real ones. Every loop has a fixed bound: 3 modes x 6 widths x 5 focus views.
import { test } from "node:test";
import assert from "node:assert/strict";
import { MODES, type ShellMode } from "../src/config.ts";
import { rectsOverlap } from "../src/model/geometry.ts";
import { ANCHOR_KEEP_OUT } from "../src/model/pins.ts";
import { buildShellModel } from "../src/model/shellModel.ts";
import { NIGHT_MS, baseConfig, calmStates } from "./helpers.ts";

/** A pin that comes within this many px of its own anchor (the equipment's centre) is on top of it. */
const COVER_R = 14;
const WIDTHS = [360, 390, 412, 430, 480, 600] as const;
const FOCUSES = [undefined, "battery", "grid", "solar", "panorama"] as const;
const PIN_MODES: readonly ShellMode[] = ["masters", "home", "gentle"];

const modelAt = (mode: ShellMode, w: number, focus?: string) =>
  buildShellModel({ config: baseConfig({ mode, ...(focus ? { focus } : {}) }), states: calmStates(), nowMs: NIGHT_MS, timeZone: "Europe/London", shellW: w });

test("the clearance is a small positive number", () => {
  assert.ok(ANCHOR_KEEP_OUT > COVER_R && ANCHOR_KEEP_OUT <= 40);
  assert.ok((MODES as readonly string[]).includes("masters"));
});

test("on a phone neither the Battery pin nor the Grid pin lies over its own equipment (every scene mode, every phone width, every focus view)", () => {
  let checked = 0;
  for (const mode of PIN_MODES) for (const w of WIDTHS) for (const focus of FOCUSES) {
    const m = modelAt(mode, w, focus);
    for (const key of ["battery", "grid"] as const) {
      const p = m.placement.placed.find((x) => x.key === key);
      assert.ok(p, `${mode} ${w} ${focus ?? "-"}: the ${key} pin is never dropped`);
      if (!p) continue;
      checked += 1;
      const { box, anchorAt: a } = p;
      const covers = a.x >= box.x - COVER_R && a.x <= box.x + box.w + COVER_R && a.y >= box.y - COVER_R && a.y <= box.y + box.h + COVER_R;
      assert.equal(covers, false, `${mode} ${w} ${focus ?? "-"}: the ${key} pin box (${box.x | 0},${box.y | 0},${box.w | 0}x${box.h | 0}) covers its anchor (${a.x | 0},${a.y | 0})`);
    }
  }
  assert.equal(checked, PIN_MODES.length * WIDTHS.length * FOCUSES.length * 2);
});

test("the move costs nothing else on a phone: Battery and Grid are still placed, no pin is forced, no two pins overlap", () => {
  for (const mode of PIN_MODES) for (const w of WIDTHS) for (const focus of FOCUSES) {
    const m = modelAt(mode, w, focus);
    const label = `${mode} ${w} ${focus ?? "-"}`;
    const keys = m.placement.placed.map((p) => p.key);
    assert.ok(keys.includes("battery") && keys.includes("grid"), `${label}: Battery and Grid stay`);
    assert.ok(m.placement.placed.every((p) => !p.forced), `${label}: nothing forced`);
    const boxes = m.placement.placed.map((p) => p.box);
    boxes.forEach((b, i) => boxes.slice(i + 1).forEach((c, j) => assert.equal(rectsOverlap(b, c), false, `${label}: pins ${i} and ${i + 1 + j} overlap`)));
    // every pin stays inside the stage
    for (const p of m.placement.placed) assert.ok(p.box.x >= 0 && p.box.x + p.box.w <= m.stage.w + 0.001, `${label}: ${p.key} inside the stage`);
  }
});

test("a mid or wide stage places the Battery pin as before (the corner slot is the phone's only)", () => {
  const m = buildShellModel({ config: baseConfig({ mode: "home" }), states: calmStates(), nowMs: NIGHT_MS, timeZone: "Europe/London", shellW: 1440, measured: { stage: { w: 960, h: 600 } } });
  const b = m.placement.placed.find((p) => p.key === "battery")!;
  assert.ok(b.box.x <= b.anchorAt.x + 60, "beside the cabinet, as the existing geometry test says");
});
