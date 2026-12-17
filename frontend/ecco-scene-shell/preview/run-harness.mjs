// Runs the offline preview harness in headless Chrome, one instance at a time, and checks the shell's geometry in the REAL browser layout
// engine (a local tool, not part of the card; it proves the shell's own markup and CSS on synthetic data and NOTHING about Home Assistant).
//
//   node preview/run-harness.mjs --out <folder> --tmp <scratch folder> [--jobs <json file>] [--chrome <path to chrome.exe>] [--python <python>]
//
// Needs dist/ecco-scene-shell.js (npm run build) and Python with Pillow only to crop phone-width screenshots (Chrome clamps a headless
// window to about 500 px: a phone frame is rendered left-aligned in a 520 px window and cropped). Per job it writes <name>.png,
// <name>.probe.json and a line in checks.json. A job is { mode, width, state, tag?, extra?: [harness arguments] }.
// Checks (each one must hold, nothing passes by default): the probe completed; no horizontal overflow; the lip overlap is exactly 44 or
// 52 px in a stacked layout, the dock column is beside the stage from 1000 px in the side layout; every pin lies inside the stage and
// above stage height - lip - 8; pins overlap neither each other nor the title chip; a phone has at most four pins; docks blur (or are
// solid under perf low); the stand-in version of gate F1 (a child-only change does not re-render the shell and keeps the plate node);
// a synthetic plate shows as a plate and a broken one falls back to the drawn scene; no script error.

import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const arg = (n, d) => {
  const i = process.argv.indexOf(`--${n}`);
  return i < 0 ? d : process.argv[i + 1];
};
const OUT = arg("out", null);
const TMP = arg("tmp", null);
if (!OUT || !TMP) throw new Error("--out <folder> and --tmp <scratch folder> are required");
const CHROME = arg("chrome", "C:/Program Files/Google/Chrome/Application/chrome.exe");
const PYTHON = arg("python", "python");
const jobsFile = arg("jobs", null);
const jobs = jobsFile
  ? JSON.parse(readFileSync(jobsFile, "utf8"))
  : [
      { mode: "home", width: 1440, state: "calm" },
      { mode: "home", width: 820, state: "calm" },
      { mode: "home", width: 390, state: "calm" },
      { mode: "gentle", width: 1184, state: "calm" },
      { mode: "masters", width: 390, state: "calm" },
    ];
mkdirSync(OUT, { recursive: true });
mkdirSync(TMP, { recursive: true });
const profile = join(TMP, "chrome-profile");

export function checksFor(probe, job) {
  const checks = [];
  const ck = (id, ok, detail) => checks.push({ id, ok: !!ok, detail });
  if (!probe || probe.stage_ !== "done") {
    ck("probe-complete", false, probe && probe.stage_);
    return checks;
  }
  const st = probe.stage;
  const lip = probe.lip;
  ck("probe-complete", true);
  ck("no-horizontal-overflow", probe.scrollWidthOk);
  const stacked = !(probe.layout === "side" && probe.cls === "wide");
  const want = probe.cls === "narrow" ? 44 : 52;
  if (stacked) {
    const ov = Math.round(st.y + st.h - lip.y);
    ck("lip-overlap-exact", Math.abs(ov - want) <= 1, { got: ov, want });
  } else ck("dock-column-beside-stage", lip.x >= st.x + st.w - 1, { lipX: lip.x, stageRight: st.x + st.w });
  const floor = st.y + st.h - (stacked ? want : 0) - 8;
  const pins = Object.entries(probe.pins || {});
  ck("pins-above-lip-floor", pins.every(([, r]) => r.y + r.h <= floor + 0.6), pins.map(([k, r]) => [k, Math.round(r.y + r.h - floor)]));
  ck("pins-inside-stage", pins.every(([, r]) => r.x >= st.x - 0.5 && r.x + r.w <= st.x + st.w + 0.5 && r.y >= st.y - 0.5));
  const overlap = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
  const clash = [];
  for (let i = 0; i < pins.length; i++) {
    for (let j = i + 1; j < pins.length; j++) if (overlap(pins[i][1], pins[j][1])) clash.push(`${pins[i][0]}/${pins[j][0]}`);
    if (probe.chip && overlap(pins[i][1], probe.chip)) clash.push(`${pins[i][0]}/chip`);
  }
  ck("pins-do-not-overlap-each-other-or-the-title-chip", clash.length === 0, clash);
  ck("phone-at-most-4-pins", probe.cls !== "narrow" || pins.length <= 4, pins.length);
  ck("docks-blur-or-solid", (probe.docks || []).filter(Boolean).every((d) => /blur/.test(d.backdrop || "") || probe.perfAttr === "low"), (probe.docks || []).map((d) => d && d.backdrop));
  if (probe.f1) {
    ck("f1-standin-shell-not-rerendered", probe.f1.renderCountBefore === probe.f1.renderCountAfter, probe.f1);
    ck("f1-standin-plate-node-unchanged", probe.f1.samePlateNode);
    ck("f1-standin-child-updated", probe.f1.childText === null || probe.f1.childText === "2", probe.f1.childText);
  }
  const plateArg = (job.extra || []).join(" ");
  if (/--plate synthetic/.test(plateArg)) ck("synthetic-plate-shows-as-a-plate", probe.sceneMode === "plate" && probe.plateImgs >= 1, { mode: probe.sceneMode, imgs: probe.plateImgs });
  if (/--plate broken/.test(plateArg)) ck("broken-plate-falls-back-to-the-drawn-scene", probe.sceneMode === "vector" && probe.plateImgs === 0, { mode: probe.sceneMode, imgs: probe.plateImgs });
  ck("no-script-errors", (probe.errors || []).length === 0, probe.errors);
  return checks;
}

const run = (args) => execFileSync(CHROME, ["--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--no-default-browser-check", `--user-data-dir=${profile}`, ...args], { stdio: ["ignore", "pipe", "pipe"], maxBuffer: 64 * 1024 * 1024, timeout: 90000 });

if (import.meta.url === new URL(process.argv[1], "file:").href || process.argv[1].endsWith("run-harness.mjs")) {
  const results = [];
  for (const j of jobs) {
    const name = `${j.mode}-${j.state}-${j.width}${j.tag ? `-${j.tag}` : ""}`;
    const html = join(TMP, `h-${name}.html`);
    execFileSync("node", ["preview/make-harness.mjs", "--out", html, "--mode", j.mode, "--width", String(j.width), "--state", j.state, ...(j.extra || []), "--probe"], { cwd: root, stdio: "pipe" });
    const winW = Math.max(520, j.width + 16);
    let dom = "";
    try {
      dom = run([`--window-size=${winW},1400`, "--virtual-time-budget=6000", "--dump-dom", `file:///${html.replace(/\\/g, "/")}`]).toString("utf8");
    } catch (e) {
      dom = (e.stdout || "").toString("utf8");
    }
    const m = /<pre id="probe-out"[^>]*>([\s\S]*?)<\/pre>/.exec(dom);
    let probe = null;
    try {
      probe = m ? JSON.parse(m[1].replace(/&quot;/g, '"').replace(/&amp;/g, "&")) : null;
    } catch {
      probe = null;
    }
    writeFileSync(join(OUT, `${name}.probe.json`), JSON.stringify(probe, null, 1));
    const png = join(OUT, `${name}.png`);
    const h = Math.min(5200, Math.max(900, Math.ceil(((probe && probe.pageH) || 1400) + 40)));
    try {
      run([`--window-size=${winW},${h}`, "--virtual-time-budget=4000", `--screenshot=${png}`, `file:///${html.replace(/\\/g, "/")}`]);
    } catch {
      /* Chrome's own stderr chatter */
    }
    if (existsSync(png) && j.width < 500) {
      execFileSync(PYTHON, ["-I", "-B", "-X", "utf8", "-c", `from PIL import Image; im=Image.open(r'${png}'); im.crop((0,0,min(${j.width + 8},im.width),im.height)).save(r'${png}')`]);
    }
    const checks = checksFor(probe, j);
    const failed = checks.filter((c) => !c.ok);
    results.push({ name, checks, failed: failed.map((c) => c.id) });
    console.log(`${name}: ${failed.length ? "FAILED " + failed.map((c) => c.id).join(", ") : "all checks pass"}`);
  }
  writeFileSync(join(OUT, "checks.json"), JSON.stringify(results, null, 1));
  try {
    rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 500 });
  } catch {
    /* a lock on the profile folder is cleaned up with the scratch folder */
  }
  process.exit(results.some((r) => r.failed.length) ? 1 : 0);
}
