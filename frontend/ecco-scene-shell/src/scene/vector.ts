// The designed public fallback scene (UI_SPEC 3.1.4): an inline SVG on the SAME 1448 x 1086 canvas as the plate, so anchors, crops,
// pins and routes land in the same places. It is drawn, not a gradient: dusk sky with stars and a moon, two ridges, lawn, a slate
// garden path (the battery route lies on it), the solar array, the house with lit windows and a chimney, the inverter on the garage
// wall, a pool, the battery cabinet, the pylon, hedges with flowers and garden lamps.
//
// The equipment stands on the V4 routing anchors (equipment boxes of routing-v4.ts), so the V4 power routes drawn over it end on
// the right things. It is the same TYPE of garden as the owner's, not a copy of any plate: nothing here is traced from a private
// picture. No text is drawn. Glows read --ecco-scene-lamp. Day and night are two palette objects (night is the drawn look; day
// swaps the sky, the lawn and drops the window glow to 25 %). The Christmas option (christmas: true, scene/christmas.ts) adds warm roof
// lights, wrapped trees, a tree on the lawn, frost and light snow; without it the drawing is exactly as before.
import { christmasLayers } from "./christmas.ts";

export interface VectorOptions {
  night: boolean;
  /** 0 = new moon, 0.5 = full; null draws a fixed disc (no sun data). Night only. */
  moonPhase?: number | null;
  /** The lamp colour of the glows. Default reads the token (inline use); an image copy cannot read page variables and passes a colour. */
  lamp?: string;
  /** Dress the garden for Christmas (the scene key christmas_day or christmas_night). Day and night variants follow `night`. */
  christmas?: boolean;
}

export interface Palette {
  skyTop: string;
  skyMid: string;
  skyLow: string;
  ridge1: string;
  ridge2: string;
  lawnTop: string;
  lawnBottom: string;
  lawnBand: string;
  wallFront: string;
  wallSide: string;
  wallGarage: string;
  roof: string;
  roofDark: string;
  windowGlowOpacity: number;
  windowLit: boolean;
  lampOpacity: number;
  stars: boolean;
  moon: boolean;
  path: string;
  pathLine: string;
  hedge: string;
  poolRim: string;
}

export const NIGHT: Palette = {
  skyTop: "#070f26",
  skyMid: "#15305c",
  skyLow: "#274a6b",
  ridge1: "#0d2142",
  ridge2: "#0a1c36",
  lawnTop: "#143a2a",
  lawnBottom: "#0a2418",
  lawnBand: "#0b2a1c",
  wallFront: "#d9c9a6",
  wallSide: "#a99874",
  wallGarage: "#bfae8a",
  roof: "#243659",
  roofDark: "#1b2b4b",
  windowGlowOpacity: 1,
  windowLit: true,
  lampOpacity: 1,
  stars: true,
  moon: true,
  path: "#33415c",
  pathLine: "#5a6f94",
  hedge: "#0d3a22",
  poolRim: "#6b4a2f",
};

export const DAY: Palette = {
  skyTop: "#6fb1ea",
  skyMid: "#a9d1f3",
  skyLow: "#cfe6fb",
  ridge1: "#6f9bc4",
  ridge2: "#5a86b0",
  lawnTop: "#2f6b3a",
  lawnBottom: "#24552e",
  lawnBand: "#285f33",
  wallFront: "#efe2c4",
  wallSide: "#c9b98f",
  wallGarage: "#dccdaa",
  roof: "#44587f",
  roofDark: "#38496b",
  windowGlowOpacity: 0.25,
  windowLit: false,
  lampOpacity: 0.12,
  stars: false,
  moon: false,
  path: "#7e8aa3",
  pathLine: "#a7b2c8",
  hedge: "#1f5a30",
  poolRim: "#8a6a47",
};

const f1 = (n: number): string => (Math.round(n * 10) / 10).toString();

/** The moon: a fixed disc, or the lit part of a phase. `phase` 0 = new, 0.5 = full. */
export function moonSvg(cx: number, cy: number, r: number, phase: number | null): string {
  const halo = `<circle cx="${cx}" cy="${cy}" r="${r * 2.1}" fill="#bcd0ff" opacity=".12"/>`;
  if (phase === null || !Number.isFinite(phase)) return `${halo}<circle cx="${cx}" cy="${cy}" r="${r}" fill="#e8eefc" opacity=".92"/>`;
  const p = ((phase % 1) + 1) % 1;
  const c = Math.cos(2 * Math.PI * p); // 1 new ... -1 full
  const dark = `<circle cx="${cx}" cy="${cy}" r="${r}" fill="#1c2b4d" opacity=".92"/>`;
  if ((1 - c) / 2 < 0.02) return `${halo}${dark}`; // new moon: only the dark disc
  const waxing = p < 0.5;
  const rx = f1(Math.abs(c) * r);
  const top = `${cx} ${cy - r}`;
  const bottom = `${cx} ${cy + r}`;
  const limbSweep = waxing ? 1 : 0;
  const crescent = c > 0;
  const termSweep = waxing ? (crescent ? 0 : 1) : crescent ? 1 : 0;
  const d = `M${top} A${r} ${r} 0 0 ${limbSweep} ${bottom} A${rx} ${r} 0 0 ${termSweep} ${top}Z`;
  return `${halo}${dark}<path d="${d}" fill="#e8eefc" opacity=".95"/>`;
}

export function vectorSceneSvg(opts: VectorOptions): string {
  const P = opts.night ? NIGHT : DAY;
  const lamp = opts.lamp ?? "rgb(var(--ecco-scene-lamp))";
  const lampStop = (o: number): string => `style="stop-color:${lamp}" stop-opacity="${o}"`;
  const win = (x: number, y: number, w: number, h: number): string => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="3" fill="${P.windowLit ? "url(#ecco-vs-win)" : "#a9c6e4"}"/>`;
  const lampGlow = (x: number, y: number, r: number): string => `<circle cx="${x}" cy="${y}" r="${r}" fill="url(#ecco-vs-lamp)" opacity="${P.lampOpacity}"/>`;
  const X = opts.christmas ? christmasLayers(opts.night) : null;
  const s: string[] = [];
  s.push(`<svg viewBox="0 0 1448 1086" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false">`);
  s.push(
    `<defs>` +
      `<linearGradient id="ecco-vs-sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${P.skyTop}"/><stop offset=".55" stop-color="${P.skyMid}"/><stop offset="1" stop-color="${P.skyLow}"/></linearGradient>` +
      `<linearGradient id="ecco-vs-lawn" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${P.lawnTop}"/><stop offset="1" stop-color="${P.lawnBottom}"/></linearGradient>` +
      `<radialGradient id="ecco-vs-lamp"><stop offset="0" ${lampStop(0.95)}/><stop offset=".35" ${lampStop(0.35)}/><stop offset="1" ${lampStop(0)}/></radialGradient>` +
      `<radialGradient id="ecco-vs-win"><stop offset="0" stop-color="#ffe3a8" stop-opacity="${P.windowGlowOpacity}"/><stop offset="1" stop-color="#ffb256" stop-opacity="${P.windowGlowOpacity}"/></radialGradient>` +
      `<linearGradient id="ecco-vs-pool" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#44d6f2"/><stop offset="1" stop-color="#1b7fb0"/></linearGradient>` +
      `<linearGradient id="ecco-vs-panel" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#16346a"/><stop offset="1" stop-color="#0c1d42"/></linearGradient>` +
      `</defs>`,
  );
  // 1 sky, stars and moon
  s.push(`<rect width="1448" height="1086" fill="url(#ecco-vs-sky)"/>`);
  if (P.stars)
    s.push(
      `<g fill="#cfe1ff" opacity=".8"><circle cx="140" cy="90" r="2"/><circle cx="360" cy="150" r="1.6"/><circle cx="620" cy="70" r="2.2"/><circle cx="880" cy="120" r="1.6"/><circle cx="1180" cy="60" r="2"/><circle cx="1330" cy="190" r="1.6"/><circle cx="520" cy="190" r="1.4"/><circle cx="240" cy="230" r="1.4"/></g>`,
    );
  if (P.moon) s.push(moonSvg(1010, 128, 30, opts.moonPhase ?? null));
  // 2 two silhouette ridges
  s.push(`<path d="M0 300 C180 250 330 290 520 262 C720 232 900 292 1100 258 C1260 232 1360 262 1448 246 L1448 440 L0 440Z" fill="${P.ridge1}"/>`);
  s.push(`<path d="M0 340 C220 310 420 350 640 326 C860 300 1060 350 1250 322 C1340 310 1400 326 1448 318 L1448 470 L0 470Z" fill="${P.ridge2}"/>`);
  if (X) s.push(X.ridge);
  // 3 lawn with a darker foreground band
  s.push(`<rect x="0" y="400" width="1448" height="686" fill="url(#ecco-vs-lawn)"/>`);
  s.push(`<path d="M0 560 L1448 470 L1448 520 L0 640Z" fill="${P.lawnBand}" opacity=".8"/>`);
  s.push(`<path d="M0 1086 L0 860 L520 800 L1010 790 L1448 840 L1448 1086Z" fill="${P.lawnBand}" opacity=".9"/>`);
  if (X) s.push(X.lawn);
  // 4 the garden path (slate with a highlight line): the battery route lies on it
  const pathPts = "M125 548 L168 540 L320 503 L532 660 L654 704 L744 738 L843 732 L985 688";
  s.push(`<path d="${pathPts}" fill="none" stroke="${P.path}" stroke-width="30" stroke-linecap="round" stroke-linejoin="round" opacity=".92"/>`);
  s.push(`<path d="${pathPts}" fill="none" stroke="${P.pathLine}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" opacity=".6"/>`);
  // 5 pylon (behind the garage): lattice, the top light on the pylon_light anchor
  s.push(
    `<g stroke="#6f7f9f" stroke-width="5" fill="none" stroke-linejoin="round"><path d="M1272 432 L1319 100 L1366 432 M1262 432 L1376 432 M1295 300 L1343 300 M1288 250 L1350 250 M1249 228 L1388 228 M1259 228 L1319 190 L1380 228"/>` +
      `<path d="M1295 300 L1343 360 M1343 300 L1295 360 M1288 250 L1350 306 M1350 250 L1288 306 M1280 372 L1358 372 M1272 432 L1358 372 M1366 432 L1280 372" stroke-width="3" opacity=".85"/></g>`,
  );
  s.push(`<circle cx="1319.5" cy="89.5" r="5" fill="#ff7a6b"/>` + lampGlow(1319.5, 89.5, 34));
  // 6 the main roof and the solar array on it
  s.push(`<path d="M300 498 L480 246 L928 262 L928 474Z" fill="${P.roof}"/>`);
  if (X) s.push(X.roofMain);
  s.push(`<path d="M480 246 L928 262 L928 290 L500 272Z" fill="${P.roofDark}"/>`);
  s.push(`<path d="M500 298 L810 284 L812 440 L480 452Z" fill="url(#ecco-vs-panel)" stroke="#4a76c2" stroke-width="3"/>`);
  s.push(`<path d="M590 294 L592 446 M690 289 L694 443 M780 286 L784 441 M494 346 L810 332 M488 399 L811 386" stroke="#4a76c2" stroke-width="1.6" opacity=".8" fill="none"/>`);
  // slate courses on the main roof, left and right of the array, and on the garage roof
  s.push(`<path d="M330 460 L520 244 M360 420 L497 266 M890 280 L890 470 M860 276 L860 472 M830 272 L830 470 M958 470 L1116 538 M1000 454 L1180 520 M1060 442 L1250 504" stroke="${P.roofDark}" stroke-width="2.2" fill="none" opacity=".8"/>`);
  // 7 the house front, windows, porch, wall light
  s.push(`<path d="M330 500 L924 474 L924 706 L330 772Z" fill="${P.wallFront}"/>`);
  s.push(`<path d="M330 500 L924 474 L924 482 L330 508Z" fill="${P.wallSide}" opacity=".55"/>`);
  s.push(win(380, 560, 78, 92) + win(500, 552, 78, 92) + win(700, 530, 70, 96) + win(800, 574, 112, 112) + win(826, 430, 90, 100));
  // window frames: a cross bar and a mullion on each window, and a sill
  const frames: Array<[number, number, number, number]> = [[380, 560, 78, 92], [500, 552, 78, 92], [700, 530, 70, 96], [800, 574, 112, 112], [826, 430, 90, 100]];
  s.push(`<g stroke="${P.wallSide}" stroke-width="3" fill="none" opacity=".85">` + frames.map(([x, y, w, h]) => `<path d="M${x + w / 2} ${y} V${y + h} M${x} ${y + h / 2} H${x + w}"/><rect x="${x}" y="${y}" width="${w}" height="${h}" rx="3"/><path d="M${x - 5} ${y + h + 4} H${x + w + 5}" stroke-width="5"/>`).join("") + `</g>`);
  s.push(`<path d="M597 508 L664 540 L664 674 L597 650Z" fill="#6b4a2f" opacity=".85"/><path d="M606 520 L655 545 L655 664 L606 645Z" fill="${P.windowLit ? "url(#ecco-vs-win)" : "#a9c6e4"}"/>`);
  s.push(`<circle cx="784" cy="594.5" r="4" fill="#ffd9a0"/>` + lampGlow(784, 594.5, 40));
  s.push(lampGlow(418, 606, 70) + lampGlow(539, 598, 70) + lampGlow(735, 578, 64));
  // 8 chimney (on the garage roof, beside the main roof)
  s.push(`<rect x="905" y="256" width="72" height="222" fill="#6b3d36"/><rect x="899" y="250" width="84" height="12" fill="#4d2a26"/><path d="M905 330 L977 330 M905 400 L977 400" stroke="#4d2a26" stroke-width="2" opacity=".7"/>`);
  // 9 the garage: roof with the second array, the inverter wall, the door wall and the garage door
  s.push(`<path d="M924 478 L990 436 L1306 436 L1349 506 L1112 578 L924 486Z" fill="${P.roof}"/>`);
  if (X) s.push(X.roofGarage);
  s.push(`<path d="M992 486 L1118 545 L1299 500 L1171 446Z" fill="url(#ecco-vs-panel)" stroke="#4a76c2" stroke-width="3"/>`);
  s.push(`<path d="M924 486 L1112 578 L1112 738 L924 706Z" fill="${P.wallGarage}"/>`);
  s.push(`<path d="M1112 578 L1349 507 L1349 742 L1112 738Z" fill="${P.wallSide}"/>`);
  s.push(`<path d="M1133 598 L1313 548 L1313 676 L1133 720Z" fill="#3a4a66"/><path d="M1133 634 L1313 584 M1133 670 L1313 620 M1133 704 L1313 652" stroke="#2a3652" stroke-width="3" opacity=".8" fill="none"/>`);
  // 10 the inverter on the garage wall (its underside is the connection bar of the routes)
  s.push(`<rect x="958" y="526" width="60" height="112" rx="6" fill="#e7ecf5" opacity=".95"/><rect x="968" y="540" width="40" height="24" rx="3" fill="#1d2a47"/><circle cx="1010" cy="590" r="3.4" fill="#5eead4"/><path d="M958 622 L1018 642" stroke="#9aa7c2" stroke-width="3"/>`);
  // 11 the battery cabinet on the battery_cabinet anchor
  s.push(
    `<path d="M100 432 L170 438 L170 526 L100 516Z" fill="#e9eef7"/><path d="M170 438 L206 420 L206 512 L170 526Z" fill="#b7c3d6"/><path d="M100 432 L136 414 L206 420 L170 438Z" fill="#f6f8fc"/>` +
      `<rect x="112" y="452" width="46" height="8" rx="2" fill="#38b26b" opacity=".9"/><circle cx="118" cy="480" r="3" fill="#5eead4"/>`,
  );
  // 11b trees and a back fence on the lawn horizon, a patio slab, stepping stones and planters (the same TYPE of garden, not a copy)
  s.push(`<g fill="${P.hedge}"><ellipse cx="60" cy="430" rx="70" ry="96"/><ellipse cx="1400" cy="560" rx="60" ry="110"/><ellipse cx="1240" cy="420" rx="46" ry="70"/></g>`);
  s.push(`<g fill="#2a1d14" opacity=".85"><rect x="54" y="470" width="12" height="52"/><rect x="1394" y="620" width="12" height="60"/></g>`);
  s.push(`<g stroke="${P.roofDark}" stroke-width="4" opacity=".7">` + Array.from({ length: 10 }, (_v, i) => `<path d="M${230 + i * 30} 392 V${430 + (i % 2) * 4}"/>`).join("") + `<path d="M230 404 H500 M230 420 H500" stroke-width="2"/></g>`);
  s.push(`<path d="M330 650 L490 640 L520 678 L360 696Z" fill="${P.path}" opacity=".75"/>`);
  s.push(`<g fill="${P.pathLine}" opacity=".55">` + [[210, 770], [250, 790], [300, 810], [360, 828], [430, 842], [520, 850]].map(([x, y]) => `<ellipse cx="${x}" cy="${y}" rx="22" ry="8"/>`).join("") + `</g>`);
  s.push(`<g><rect x="1068" y="640" width="26" height="46" rx="4" fill="#cfd8e8" opacity=".9"/><circle cx="1081" cy="652" r="3" fill="#5eead4"/></g>`);
  s.push(`<g fill="#7a4a34"><path d="M900 690 L930 690 L926 722 L904 722Z"/><path d="M1000 700 L1034 700 L1030 730 L1004 730Z"/></g><g fill="${P.hedge}"><circle cx="915" cy="680" r="16"/><circle cx="1017" cy="690" r="18"/></g>`);
  // 12 pool, hedges, flowers
  s.push(`<ellipse cx="1090" cy="905" rx="150" ry="62" fill="${P.poolRim}"/><ellipse cx="1090" cy="897" rx="132" ry="50" fill="url(#ecco-vs-pool)"/>`);
  s.push(`<g fill="${P.hedge}"><ellipse cx="640" cy="474" rx="260" ry="30"/><ellipse cx="420" cy="800" rx="170" ry="30"/><ellipse cx="760" cy="840" rx="150" ry="26"/><ellipse cx="1310" cy="820" rx="150" ry="30"/><ellipse cx="560" cy="1000" rx="190" ry="32"/><ellipse cx="240" cy="640" rx="120" ry="24"/></g>`);
  s.push(`<g fill="#e86fa0" opacity=".85"><circle cx="520" cy="470" r="7"/><circle cx="640" cy="462" r="6"/><circle cx="760" cy="470" r="7"/><circle cx="260" cy="636" r="6"/></g>`);
  s.push(`<g fill="#f3ecff" opacity=".85"><circle cx="1240" cy="816" r="6"/><circle cx="1320" cy="828" r="7"/><circle cx="470" cy="996" r="6"/><circle cx="400" cy="796" r="6"/></g>`);
  // 13 garden lamps along the path: warm 46 px glows with a 4 px core
  const lamps: Array<[number, number]> = [
    [232, 530],
    [450, 622],
    [610, 690],
    [700, 722],
    [900, 722],
    [1160, 960],
    [300, 980],
  ];
  s.push(`<g>` + lamps.map(([x, y]) => lampGlow(x, y, 46)).join("") + `</g>`);
  s.push(`<g fill="#ffd9a0" opacity="${P.lampOpacity}">` + lamps.map(([x, y]) => `<circle cx="${x}" cy="${y}" r="4"/>`).join("") + `</g>`);
  if (X) s.push(X.top);
  s.push(`</svg>`);
  return s.join("");
}

/** The drawn scene as a data URL, for the blurred copy that bleeds into the card chrome (--ecco-plate-url) when there is no plate. */
export function vectorDataUrl(opts: VectorOptions): string {
  return `data:image/svg+xml;utf8,${encodeURIComponent(vectorSceneSvg({ ...opts, lamp: "rgb(255,178,86)" }))}`;
}
