// A contact sheet as one HTML page that lists every PNG of a render folder with its caption (case name, probe verdicts). Offline evidence only: the page links the
// PNGs by relative path and is never committed. A sheet built from private plates carries private pixels; with the public cards it carries none.
import { readdirSync, readFileSync, writeFileSync, existsSync } from 'node:fs';
import { join, basename } from 'node:path';

const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

/** `dir` holds png/ and the per-case JSON of one or more matrices (dir/<step>/*.json). Writes dir/index.html and returns the number of pictures. */
export function writeContactSheet(dir, title = 'ECCO render rig contact sheet') {
  const png = join(dir, 'png');
  const files = existsSync(png) ? readdirSync(png).filter((f) => f.endsWith('.png')).sort() : [];
  const verdicts = {};
  for (const step of readdirSync(dir, { withFileTypes: true })) {
    if (!step.isDirectory() || step.name === 'png') continue;
    for (const f of readdirSync(join(dir, step.name)).filter((x) => x.endsWith('.json'))) {
      try { const r = JSON.parse(readFileSync(join(dir, step.name, f), 'utf8')); if (r.case) verdicts[r.case.name] = r.probes.map((p) => `${p.id}:${p.status}`).join(' '); } catch { /* a summary file */ }
    }
  }
  const figs = files.map((f) => `<figure><a href="png/${esc(f)}"><img loading="lazy" src="png/${esc(f)}" alt="${esc(f)}"></a><figcaption>${esc(basename(f, '.png'))}<br><small>${esc(verdicts[basename(f, '.png')] || '')}</small></figcaption></figure>`);
  const html = `<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><title>${esc(title)}</title><style>body{font-family:system-ui,sans-serif;background:#0b0e13;color:#e7ecf3;margin:16px}`
    + `.row{display:flex;flex-wrap:wrap;gap:14px;align-items:flex-start}figure{margin:0;width:360px}img{width:100%;border:1px solid #2a3140;border-radius:8px}figcaption{font-size:12px;color:#9aa6b8;margin-top:4px}small{color:#7d8aa5}</style></head><body>`
    + `<h1>${esc(title)}</h1><p>SYNTHETIC DATA - OFFLINE RENDER - NOT A LIVE SYSTEM. ${files.length} pictures.</p><div class="row">${figs.join('\n')}</div></body></html>`;
  writeFileSync(join(dir, 'index.html'), html, 'utf8');
  return files.length;
}
