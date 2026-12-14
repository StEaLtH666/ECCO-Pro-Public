// 6.3 Contrast: render the page, record every text node's rectangle and computed colour, make all text transparent, screenshot, sample the backdrop under
// each rectangle and compute the WCAG contrast of the text colour (alpha composited) against it. The backdrop sample is the 95th percentile luminance pixel
// for light text (the brightest part of the picture is its worst case) and the 5th percentile pixel for dark text. 4.5 : 1 for all text, 7 : 1 for body text
// (strip title, headline figures, copy). Graphics that carry meaning ([data-ecco-meaning] and the ring, gauge, meter, marker and orb classes) need 3 : 1 against what is next to
// them: the median over four thin strips just outside the element's box of the contrast of its own colour (stroke, else fill, border or background).
import { verdict, luminance, contrastRatio, composite } from './common.mjs';
export const id = 'contrast';
export const title = 'Contrast (rendered pixels)';

const median = (a) => { const s = a.slice().sort((x, y) => x - y); return s[Math.floor((s.length - 1) / 2)]; };

/** Four thin strips (3 px, 2 px outside the box) around a graphic: top, bottom, left, right. */
export function strips(g) {
  const t = 3, gap = 2;
  return [{ x: g.x, y: g.y - gap - t, w: g.w, h: t }, { x: g.x, y: g.y + g.h + gap, w: g.w, h: t }, { x: g.x - gap - t, y: g.y, w: t, h: g.h }, { x: g.x + g.w + gap, y: g.y, w: t, h: g.h }];
}

/** Graphics: {items, samples} where samples[i] is the four strip samples (or nulls) of item i. 3 : 1 by default. */
export function judgeGraphics({ items, samples }, ctx = {}) {
  const min = ctx.minGraphic === undefined ? 3 : ctx.minGraphic;
  const rows = [];
  items.forEach((g, i) => {
    const ss = (samples[i] || []).filter(Boolean);
    if (!ss.length) return;
    const ratios = ss.map((s) => contrastRatio(composite(g.color, g.alpha, s.med), s.med));
    rows.push({ path: g.path, kind: g.kind, ratio: Math.round(median(ratios) * 100) / 100, fg: g.color, bg: ss[0].med });
  });
  return { checked: rows.length, offenders: rows.filter((r) => r.ratio + 0.005 < min).map((r) => ({ path: r.path, kinds: ['contrast-graphic'], what: r.kind, ratio: r.ratio, req: min, fg: r.fg, bg: r.bg })), worst: rows.slice().sort((a, b) => a.ratio - b.ratio).slice(0, 10) };
}

export function judge({ items, samples, graphics }, ctx = {}) {
  const min = ctx.min === undefined ? 4.5 : ctx.min, minBody = ctx.minBody === undefined ? 7 : ctx.minBody;
  const rows = [];
  let skipped = 0;
  items.forEach((it, i) => {
    const s = samples[i];
    if (!s) { skipped++; return; }
    const lt = luminance(it.color), lbg = luminance(s.med);
    const bg = lt > lbg ? s.p95 : s.p05;
    const eff = composite(it.color, it.alpha, bg);
    const ratio = contrastRatio(eff, bg);
    rows.push({ path: it.path, text: it.text, ratio: Math.round(ratio * 100) / 100, req: it.body ? minBody : min, body: it.body, size: it.size, fg: eff.map(Math.round), bg: bg.slice() });
  });
  const off = rows.filter((r) => r.ratio + 0.005 < r.req).map((r) => ({ path: r.path, kinds: ['contrast'], text: r.text, ratio: r.ratio, req: r.req, fg: r.fg, bg: r.bg }));
  const worst = rows.slice().sort((a, b) => (a.ratio - a.req) - (b.ratio - b.req)).slice(0, 10);
  const g = graphics ? judgeGraphics(graphics, ctx) : { checked: 0, offenders: [], worst: [] };
  return verdict({ id, title, checked: rows.length + g.checked, offenders: [...off, ...g.offenders], notes: skipped ? [`${skipped} text rectangle(s) outside the screenshot`] : [], measured: { worst, min, minBody, graphics: { checked: g.checked, worst: g.worst } } });
}

export async function run(rig, ctx = {}) {
  const page = rig.page;
  const vp = page.viewport;
  const dpr0 = page.dpr;
  await page.viewportSet({ w: vp.w, h: vp.h, dpr: 1 });          // a screenshot at 1x keeps the pixel data small; layout is the same
  try {
    await page.evaluate('window.__rig.settle(250)');
    const data = await page.call('contrastCollect', ctx.contrast || {});
    const gdata = await page.call('graphicsCollect', ctx.graphics || {});
    // one list of rectangles to sample: the text boxes, then four strips round every graphic
    const rects = data.items.map((it) => ({ x: it.x, y: it.y, w: it.w, h: it.h }));
    gdata.items.forEach((g) => rects.push(...strips(g)));
    const out = new Array(rects.length).fill(null);
    await page.call('hideText', true);
    try {
      const STRIP = 6000, W = Math.max(data.pageW, gdata.pageW, vp.w), H = Math.max(data.pageH, gdata.pageH);
      for (let y0 = 0; y0 < H; y0 += STRIP) {
        const h = Math.min(STRIP, H - y0);
        const idx = [];
        rects.forEach((r, i) => { if (r.y >= y0 && r.y < y0 + h) idx.push(i); });
        if (!idx.length) continue;
        const png = await page.screenshot({ clip: { x: 0, y: y0, w: W, h } });
        const shifted = idx.map((i) => ({ x: Math.max(0, rects[i].x), y: rects[i].y - y0, w: rects[i].w, h: Math.min(rects[i].h, h - (rects[i].y - y0)) }));
        const res = await page.call('sampleBackdrops', png.toString('base64'), shifted, 1);
        idx.forEach((i, k) => { out[i] = res[k]; });
      }
    } finally { await page.call('hideText', false); }
    const textSamples = out.slice(0, data.items.length);
    const gsamples = gdata.items.map((_, gi) => out.slice(data.items.length + gi * 4, data.items.length + gi * 4 + 4));
    return judge({ items: data.items, samples: textSamples, graphics: { items: gdata.items, samples: gsamples } }, ctx);
  } finally { await page.viewportSet({ w: vp.w, h: vp.h, dpr: dpr0 }); }
}
