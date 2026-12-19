// The Christmas layer of the drawn garden (L1-C3, owner decision D1): warm lights along the roof lines, light strings wrapped round
// the three trees, a decorated tree on the lawn, a wreath on the door, frost on the roofs and the lawn, and light snow. Generic art on
// the SAME 1448 x 1086 canvas as the rest of the drawing: nothing is traced from a private picture, nothing is text or an image.
// Day and night are two variants (lights at about half strength by day, a stronger frost tint by day); the scene key christmas_day
// or christmas_night (sceneChoice.ts, by DATE from 1 December to 3 January) picks which.
//
// Everything is deterministic (the snow comes from a fixed seed, no Math.random), so the bundle and the tests are stable. The layer
// keeps clear of the routes: the tree stands 24 plate px or more from every power route (test/vector.test.ts measures it).
// Glows use the drawn scene's own lamp gradient (#ecco-vs-lamp), so --ecco-scene-lamp still decides their colour inline.

/** The Christmas tree's footprint on the lawn (plate px), for the clearance test. */
export const TREE_BOX = { x: 672, y: 784, w: 136, h: 190 } as const;

/** Light strings: the eave, the gable and ridge, and the garage roof line (plate px). */
export const ROOF_LINES: readonly string[] = ["M330 500 L924 474", "M300 498 L480 246 L928 262", "M924 478 L990 436 L1306 436 L1349 506"];

/** The three trees on the lawn horizon: centre and radii (the same ellipses the drawing paints). */
export const TREE_WRAPS: ReadonlyArray<readonly [number, number, number, number]> = [
  [60, 430, 70, 96],
  [1400, 560, 60, 110],
  [1240, 420, 46, 70],
];

const dots = (d: string, gap: number, width: number, colour: string, opacity: number, offset = 0): string =>
  `<path d="${d}" fill="none" stroke="${colour}" stroke-width="${width}" stroke-linecap="round" stroke-dasharray="0.1 ${gap}"${offset ? ` stroke-dashoffset="${offset}"` : ""} opacity="${opacity}"/>`;

const ellipseDots = (cx: number, cy: number, rx: number, ry: number, gap: number, width: number, colour: string, opacity: number, offset = 0): string =>
  `<ellipse cx="${cx}" cy="${cy}" rx="${rx}" ry="${ry}" fill="none" stroke="${colour}" stroke-width="${width}" stroke-linecap="round" stroke-dasharray="0.1 ${gap}"${offset ? ` stroke-dashoffset="${offset}"` : ""} opacity="${opacity}"/>`;

const glow = (x: number, y: number, r: number, opacity: number): string => `<circle cx="${x}" cy="${y}" r="${r}" fill="url(#ecco-vs-lamp)" opacity="${opacity}"/>`;

/** A fixed pseudo-random sequence (a small linear congruential generator): the same flakes every time. */
function seeded(seed: number): () => number {
  let x = seed >>> 0;
  return () => {
    x = (Math.imul(x, 1664525) + 1013904223) >>> 0;
    return x / 4294967296;
  };
}

const f1 = (n: number): string => (Math.round(n * 10) / 10).toString();

export function snowflakes(night: boolean): string {
  const rnd = seeded(20261201);
  const out: string[] = [];
  for (let i = 0; i < 46; i++) {
    const x = rnd() * 1448;
    const y = rnd() * 880;
    const r = 1.2 + rnd() * 2;
    const o = 0.55 + rnd() * 0.35;
    out.push(`<circle cx="${f1(x)}" cy="${f1(y)}" r="${f1(r)}" opacity="${f1(o)}"/>`);
  }
  return night ? `<g fill="#f4f8ff">${out.join("")}</g>` : `<g fill="#ffffff" stroke="#bcd3ea" stroke-width=".8">${out.join("")}</g>`;
}

const STAR = "M740 770 L743.5 778 L752 778.5 L745.5 784 L747.5 792.5 L740 788 L732.5 792.5 L734.5 784 L728 778.5 L736.5 778Z";

function tree(night: boolean): string {
  const green = night ? "#0f4a2c" : "#1c6b3d";
  const greenLow = night ? "#0b3a22" : "#175a33";
  const s: string[] = [];
  s.push(glow(740, 870, 120, night ? 0.5 : 0.1));
  s.push(`<rect x="734" y="938" width="12" height="18" fill="#4a2f1c"/>`);
  s.push(`<path d="M740 790 L700 852 L780 852Z" fill="${green}"/><path d="M740 820 L688 897 L792 897Z" fill="${greenLow}"/><path d="M740 850 L674 940 L806 940Z" fill="${green}"/>`);
  s.push(`<path d="M700 852 L740 790 L780 852 M688 897 L740 820 L792 897 M674 940 L740 850 L806 940" fill="none" stroke="#f4f8ff" stroke-width="3" stroke-linejoin="round" opacity="${night ? 0.45 : 0.75}"/>`);
  const zig = "M726 832 L754 852 L712 878 L768 894 L700 922 L784 936";
  s.push(dots(zig, 11, 5, "#ff6b5e", night ? 0.95 : 0.6));
  s.push(dots(zig, 11, 5, "#ffd966", night ? 0.95 : 0.6, 5.5));
  s.push(dots(zig, 22, 3, "#fff1c9", night ? 1 : 0.7, 11));
  s.push(`<path d="${STAR}" fill="#ffd966"/>` + glow(740, 782, 34, night ? 0.9 : 0.25));
  // the whole tree is drawn 16 px lower than its coordinates above, so it clears the battery route by 24 px or more
  return `<g transform="translate(0 16)">${s.join("")}</g>`;
}

export interface ChristmasLayers {
  /** Palette overlay on the far ridges, drawn right after them. */
  ridge: string;
  /** Frost on the lawn, drawn right after the lawn and its bands. */
  lawn: string;
  /** Frost on the main roof, drawn right after the roof and before the array. */
  roofMain: string;
  /** Frost on the garage roof, drawn right after the roof and before its array. */
  roofGarage: string;
  /** Lights, the tree, the wreath and the snow, drawn last. */
  top: string;
}

export const MAIN_ROOF = "M300 498 L480 246 L928 262 L928 474Z";
export const GARAGE_ROOF = "M924 478 L990 436 L1306 436 L1349 506 L1112 578 L924 486Z";

export function christmasLayers(night: boolean): ChristmasLayers {
  const lightO = night ? 1 : 0.5;
  const glowO = night ? 0.36 : 0.1;
  const top: string[] = [];
  // roof lines: a soft glow, then warm white and amber bulbs on alternate steps
  for (const d of ROOF_LINES) {
    top.push(dots(d, 15, 13, "#ffd58a", glowO));
    top.push(dots(d, 15, 5, "#fff1c9", lightO));
    top.push(dots(d, 15, 5, "#ffb256", lightO, 7.5));
  }
  // the three trees: two wraps each
  for (const [cx, cy, rx, ry] of TREE_WRAPS) {
    top.push(ellipseDots(cx, cy, rx, ry, 13, 4.5, "#fff1c9", lightO));
    top.push(ellipseDots(cx, cy, rx * 0.62, ry * 0.62, 13, 4.5, "#ffb256", lightO, 6));
  }
  top.push(tree(night));
  // a wreath on the porch door
  top.push(`<g><circle cx="630" cy="592" r="12" fill="none" stroke="#2f7a45" stroke-width="6"/><circle cx="630" cy="579" r="4.5" fill="#d9483b"/></g>`);
  // warmer windows at night
  if (night) top.push(glow(418, 606, 96, 0.55) + glow(539, 598, 96, 0.55) + glow(735, 578, 88, 0.5));
  top.push(snowflakes(night));
  return {
    ridge: `<path d="M0 300 C180 250 330 290 520 262 C720 232 900 292 1100 258 C1260 232 1360 262 1448 246 L1448 440 L0 440Z" fill="#e8f0f8" opacity="${night ? 0.16 : 0.3}"/>`,
    lawn: `<rect x="0" y="400" width="1448" height="686" fill="#eef4f8" opacity="${night ? 0.2 : 0.4}"/>`,
    roofMain: `<path d="${MAIN_ROOF}" fill="#f2f7fb" opacity="${night ? 0.5 : 0.82}"/>`,
    roofGarage: `<path d="${GARAGE_ROOF}" fill="#f2f7fb" opacity="${night ? 0.5 : 0.82}"/>`,
    top: top.join(""),
  };
}
