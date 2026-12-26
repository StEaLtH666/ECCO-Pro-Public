// A pin never lies over the equipment it describes (DASH-11, the Charge and export page on a phone). The geometry is the generic V4 routing the private plates share, so the
// numbers here are the real ones. Every loop has a fixed bound: 3 modes x 6 widths x 5 focus views.
import { test } from "node:test";
import assert from "node:assert/strict";
import { MODES, type ShellMode } from "../src/config.ts";
import { rectsOverlap } from "../src/model/geometry.ts";
import { ANCHOR_KEEP_OUT, placePins, type PinSpec } from "../src/model/pins.ts";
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

test("when no place clears the equipment but a free place exists, the Battery and Grid pills take it: never forced onto another pill, never dropped", () => {
  // A stage so small that every place for a 100 x 30 pill touches the keep-out square of the battery cabinet or of the pylon: the strict search finds nothing, the search without the
  // wish finds the stacked places along the left edge. (The anchors and sizes are made up for this one case; the generic V4 numbers above are the real ones.)
  const spec = (key: "battery" | "grid", anchor: "battery_cabinet" | "pylon_light"): PinSpec => ({ key, anchor, tone: "neutral", icon: key === "battery" ? "battery" : "pylon", label: key, value: { text: "1", unit: "kW" }, sub: null, detail: null, kind: null, idle: false, unknown: false, ring: null, aria: key });
  const zero = { x: 0, y: 0 };
  const anchors = { main_pv: zero, garage_pv: zero, inverter: zero, house: zero, chimney: zero, battery_cabinet: { x: 35, y: 50 }, pylon_light: { x: 85, y: 50 } };
  const size = { w: 100, h: 30 };
  const placement = placePins([spec("battery", "battery_cabinet"), spec("grid", "pylon_light")], {
    stage: { w: 120, h: 100 },
    transform: { pw: 120, ph: 100, pl: 0, pt: 0, s: 1 },
    anchors: anchors as never,
    cls: "narrow",
    lip: 0,
    obstacles: [],
    sizes: { battery: size, grid: size },
  });
  assert.deepEqual(placement.dropped, []);
  assert.equal(placement.placed.length, 2);
  for (const p of placement.placed) assert.equal(p.forced, false, `${p.key} was forced`);
  const [a, b] = placement.placed.map((p) => p.box);
  assert.ok(a && b && !rectsOverlap(a, b), "the two pills do not overlap");
  for (const box of [a, b]) assert.ok(box && box.x >= 8 && box.x + box.w <= 112 && box.y >= 8 && box.y + box.h <= placement.floor, "inside the free area, above the floor");
  // the premise of the case: no place clears the equipment, so each pill had to take a place that touches a keep-out square (otherwise the strict search would have served and this case would prove nothing)
  const square = (c: { x: number; y: number }) => ({ x: c.x - ANCHOR_KEEP_OUT, y: c.y - ANCHOR_KEEP_OUT, w: 2 * ANCHOR_KEEP_OUT, h: 2 * ANCHOR_KEEP_OUT });
  for (const p of placement.placed) assert.ok(rectsOverlap(p.box, square(anchors.battery_cabinet)) || rectsOverlap(p.box, square(anchors.pylon_light)), `${p.key}: a clear place existed, so the fallback was not exercised`);
  // the same stage with room to clear the equipment: the clear place is taken, as before
  const roomy = placePins([spec("battery", "battery_cabinet")], { stage: { w: 400, h: 300 }, transform: { pw: 400, ph: 300, pl: 0, pt: 0, s: 1 }, anchors: { ...anchors, battery_cabinet: { x: 20, y: 250 } } as never, cls: "narrow", lip: 0, obstacles: [], sizes: { battery: size } });
  const box = roomy.placed[0]?.box;
  assert.ok(box && !(box.x < 35 && box.x + box.w > 5 && box.y < 265 && box.y + box.h > 235), "the pill keeps clear of the cabinet when it can");
});
