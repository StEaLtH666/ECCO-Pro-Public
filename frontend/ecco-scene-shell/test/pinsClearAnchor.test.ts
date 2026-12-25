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
/** The phones the Production dashboards are used on: 390 to 430 px is every current iPhone and most Android phones; 600 px is a large phone or a small tablet held upright. */
const WIDTHS = [390, 412, 430, 480, 600] as const;
/**
 * A narrow Android phone. Both pills only just fit side by side at 360 px with their estimated sizes, and the title chip of the home and gentle modes is taller than the Charge and export
 * page's, so three combinations are NOT covered at 360 px and are not claimed: the home and gentle modes with the grid focus, and any pill mode with the panorama focus (the
 * panorama belongs to the Power flow page, whose history mode has no pills at all). Everything else, the Gentle page (gentle, battery focus) and the Charge and export page (masters,
 * grid focus) included, is covered at 360 px.
 */
const NARROW_PHONE = 360;
const notClaimed = (mode: ShellMode, w: number, focus: string | undefined): boolean => w === NARROW_PHONE && (focus === "panorama" || (focus === "grid" && mode !== "masters"));
const FOCUSES = [undefined, "battery", "grid", "solar", "panorama"] as const;
const PIN_MODES: readonly ShellMode[] = ["masters", "home", "gentle"];

const modelAt = (mode: ShellMode, w: number, focus?: string) =>
  buildShellModel({ config: baseConfig({ mode, ...(focus ? { focus } : {}) }), states: calmStates(), nowMs: NIGHT_MS, timeZone: "Europe/London", shellW: w });

test("the clearance is a small positive number", () => {
  assert.ok(ANCHOR_KEEP_OUT > COVER_R && ANCHOR_KEEP_OUT <= 40);
  assert.ok((MODES as readonly string[]).includes("masters"));
});

test("on a phone neither the Battery pin nor the Grid pin lies over its own equipment (every scene mode, every phone width, every focus view)", () => {
  const bad: string[] = [];
  let checked = 0;
  for (const mode of PIN_MODES) for (const w of [...WIDTHS, NARROW_PHONE]) for (const focus of FOCUSES) {
    if (notClaimed(mode, w, focus)) continue;
    const m = modelAt(mode, w, focus);
    for (const key of ["battery", "grid"] as const) {
      const p = m.placement.placed.find((x) => x.key === key);
      if (!p) {
        bad.push(`${mode} ${w} ${focus ?? "-"}: the ${key} pin was dropped`);
        continue;
      }
      checked += 1;
      const { box, anchorAt: a } = p;
      const covers = a.x >= box.x - COVER_R && a.x <= box.x + box.w + COVER_R && a.y >= box.y - COVER_R && a.y <= box.y + box.h + COVER_R;
      if (covers) bad.push(`${mode} ${w} ${focus ?? "-"}: ${key} box (${box.x | 0},${box.y | 0},${box.w | 0}x${box.h | 0}) covers its anchor (${a.x | 0},${a.y | 0})`);
    }
  }
  assert.deepEqual(bad, []);
  assert.ok(checked >= PIN_MODES.length * WIDTHS.length * FOCUSES.length * 2, `${checked} placements checked`);
});

test("the move costs nothing else on a phone: Battery and Grid are still placed, no two pins overlap, every pin is inside the stage, nothing is forced from 390 px (the panorama focus is left out: no page puts pills on it, and its tiny stage was not compared with the old placement)", () => {
  const bad: string[] = [];
  for (const mode of PIN_MODES) for (const w of [...WIDTHS, NARROW_PHONE]) for (const focus of FOCUSES) {
    if (focus === "panorama") continue;
    const m = modelAt(mode, w, focus);
    const label = `${mode} ${w} ${focus ?? "-"}`;
    const keys = m.placement.placed.map((p) => p.key);
    if (!(keys.includes("battery") && keys.includes("grid"))) bad.push(`${label}: Battery and Grid do not both stay`);
    if (w >= 390 && !m.placement.placed.every((p) => !p.forced)) bad.push(`${label}: a pin was forced`);
    const boxes = m.placement.placed.map((p) => p.box);
    boxes.forEach((b, i) => boxes.slice(i + 1).forEach((c, j) => { if (rectsOverlap(b, c)) bad.push(`${label}: pins ${i} and ${i + 1 + j} overlap`); }));
    for (const p of m.placement.placed) if (!(p.box.x >= 0 && p.box.x + p.box.w <= m.stage.w + 0.001)) bad.push(`${label}: ${p.key} outside the stage`);
  }
  assert.deepEqual(bad, []);
});

test("a mid or wide stage places the Battery pin as before (the corner slot is the phone's only)", () => {
  const m = buildShellModel({ config: baseConfig({ mode: "home" }), states: calmStates(), nowMs: NIGHT_MS, timeZone: "Europe/London", shellW: 1440, measured: { stage: { w: 960, h: 600 } } });
  const b = m.placement.placed.find((p) => p.key === "battery")!;
  assert.ok(b.box.x <= b.anchorAt.x + 60, "beside the cabinet, as the existing geometry test says");
});
