// THE LIVE ORACLE (UI_SPEC 9: "the legacy card stays frozen and is the oracle"). This test bundles the REAL Energy Actions card with esbuild (node platform,
// into the temp folder, as the card's own tests do), constructs it, feeds it states, renders it, reads the buttons and sliders it draws and presses them,
// and compares what the real card shows and sends with what the kit says and sends for the same states. If an esbuild is not on the PC the test is
// SKIPPED with its reason (never passed): then only the transcription oracle (parity.test.ts) stands.
//
// Compared per scenario: the pill (the display state), whether the Arm and Start buttons are enabled, whether an End and restore button is enabled in a
// running session, and for every enabled control the exact service call the real card sends (domain, service, data).
import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import path from "node:path";
import { SessionController } from "../src/controller.ts";
import type { Scheduler } from "../src/confirm.ts";
import { siblingVisualState } from "../src/read.ts";
import { sessionVM } from "../src/vm.ts";
import type { StatesLike } from "../src/types.ts";
import { all, fire, isDisabled, render } from "./support/walk.ts";
import type { El } from "./support/walk.ts";
import { CONFIG, DUMP, FP, FP_SCHEDULE, NOW, fakeHost } from "./support/fixtures.ts";

const here = path.dirname(fileURLToPath(import.meta.url));
const legacyRoot = path.join(here, "..", "..", "ecco-energy-actions-card");
const kitRoot = path.join(here, "..");

interface LegacyCard {
  setConfig(c: unknown): void;
  render(): unknown;
  hass?: unknown;
  [k: string]: unknown;
}

async function loadLegacy(): Promise<{ Card: new () => LegacyCard } | { skip: string }> {
  let esbuild: typeof import("esbuild");
  try {
    esbuild = await import("esbuild");
  } catch (e) {
    return { skip: `esbuild is not installed here (${String(e).slice(0, 80)})` };
  }
  const g = globalThis as Record<string, unknown>;
  g["window"] = g["window"] ?? {};
  const dir = mkdtempSync(join(tmpdir(), "ui2b-legacy-"));
  try {
    const outfile = join(dir, "card.mjs");
    await esbuild.build({
      entryPoints: [join(legacyRoot, "src", "ecco-energy-actions-card.ts")],
      outfile,
      bundle: true,
      format: "esm",
      platform: "node",
      conditions: ["node"],
      target: ["node24"],
      logLevel: "silent",
      nodePaths: [join(kitRoot, "node_modules")],
      tsconfigRaw: { compilerOptions: { experimentalDecorators: true, useDefineForClassFields: false } },
    });
    const mod = (await import(pathToFileURL(outfile).href)) as Record<string, unknown>;
    return { Card: mod["EccoEnergyActionsCard"] as new () => LegacyCard };
  } catch (e) {
    return { skip: `the real card could not be bundled here (${String(e).slice(0, 160)})` };
  } finally {
    try {
      rmSync(dir, { recursive: true, force: true });
    } catch {
      /* a locked temp file is not a test failure */
    }
  }
}

type Raw = string | undefined;
const noTimers: Scheduler = { now: () => 0, setTimeout: () => 0, clearTimeout: () => undefined };

function states(fp: { f: [Raw, Raw, Raw, Raw]; status: Raw }, dump: { f: [Raw, Raw, Raw, Raw]; status: Raw }, extra: Record<string, string> = {}): StatesLike {
  const s: StatesLike = {};
  const put = (id: string, v: Raw): void => void (v !== undefined && (s[id] = { state: v }));
  put(FP.active, fp.f[0]); put(FP.write_enable, fp.f[1]); put(FP.operation_in_progress, fp.f[2]); put(FP.snapshot_valid, fp.f[3]); put(FP.status, fp.status);
  put(DUMP.active, dump.f[0]); put(DUMP.write_enable, dump.f[1]); put(DUMP.operation_in_progress, dump.f[2]); put(DUMP.snapshot_valid, dump.f[3]); put(DUMP.status, dump.status);
  s[FP.max_charge_power] = { state: "5000", attributes: { min: 500, max: 8000, step: 100 } };
  s[FP.duration] = { state: "60", attributes: { min: 1, max: 240, step: 1 } };
  s[DUMP.export_power] = { state: "2000", attributes: { min: 500, max: 8000, step: 100 } };
  s[DUMP.stop_soc] = { state: "30", attributes: { min: 10, max: 90, step: 1 } };
  s[DUMP.duration] = { state: "40", attributes: { min: 1, max: 240, step: 1 } };
  s[FP.ends_at] = { state: "2026-12-13 12:00:00" };
  s[DUMP.ends_at] = { state: "2026-12-13 12:00:00" };
  for (const [k, v] of Object.entries(extra)) s[k] = { state: v };
  return s;
}

const classOf = (e: El): string[] => (e.attrs["class"] ?? "").split(/\s+/).filter(Boolean);
const has = (e: El, c: string): boolean => classOf(e).includes(c);

interface Facts {
  pill: string | null;
  arm: { disabled: boolean; click: () => void } | null;
  start: { disabled: boolean; click: () => void } | null;
  end: { disabled: boolean; click: () => void } | null;
  sliders: { label: string; commit: (v: string) => void }[];
}

function factsOf(tile: El): Facts {
  const pill = all(tile, (e) => has(e, "state-pill"))[0];
  const m = pill ? classOf(pill).find((c) => c.startsWith("state-") && c !== "state-pill") : undefined;
  const btn = (cls: string) => {
    const b = all(tile, (e) => e.tag === "button" && has(e, cls))[0];
    return b ? { disabled: isDisabled(b), click: () => fire(b, "click") } : null;
  };
  const sliders = all(tile, (e) => e.tag === "input" && has(e, "number-control-slider")).map((e, i) => ({ label: String(i), commit: (v: string) => fire(e, "change", v) }));
  return { pill: m ? m.slice(6) : null, arm: btn("arm-toggle"), start: btn("start-button"), end: btn("end-restore-button"), sliders };
}

const asTriple = (c: { domain: string; service: string; data: Record<string, unknown> }): string => JSON.stringify([c.domain, c.service, c.data]);

test("the REAL Energy Actions card and the kit agree on every state, button and call", async (t) => {
  const loaded = await loadLegacy();
  if ("skip" in loaded) {
    t.skip(loaded.skip);
    return;
  }
  const { Card } = loaded;
  const legacy = (s: StatesLike): { calls: string[]; fp: Facts; dump: Facts; card: LegacyCard } => {
    const calls: string[] = [];
    const card = new Card();
    card.setConfig({ type: "custom:ecco-energy-actions-card", free_power: FP, schedule: FP_SCHEDULE, dump_to_grid: DUMP });
    card["_nowMs"] = NOW;
    card.hass = { states: s, callService: (d: string, sv: string, data: Record<string, unknown>) => { calls.push(asTriple({ domain: d, service: sv, data })); return Promise.resolve(); } };
    const tree = render(card.render());
    const fpTile = all(tree, (e) => has(e, "free-power-tile"))[0] as El;
    const dumpTile = all(tree, (e) => has(e, "dump-to-grid-tile"))[0] as El;
    return { calls, fp: factsOf(fpTile), dump: factsOf(dumpTile), card };
  };

  const FLAG = ["on", "off", "unavailable"] as const;
  const STATUS = ["Inactive", "ACTIVE - VERIFIED OK", "STARTING - taking fresh inverter snapshot", "END DEFERRED - Modbus bus busy with another transaction; watchdog will retry", "OPERATOR DECISION REQUIRED - automatic recovery is blocked", "RESTORE BLOCKED - live inverter state matches neither", "REJECTED - arm Free Power Write Enable first"];
  const SIB: [string, { f: [Raw, Raw, Raw, Raw]; status: Raw }][] = [
    ["ready", { f: ["off", "off", "off", "off"], status: "Inactive" }],
    ["active", { f: ["on", "on", "off", "on"], status: "ACTIVE - VERIFIED OK" }],
    ["busy", { f: ["off", "off", "on", "off"], status: "STARTING - x" }],
    ["unavailable", { f: ["unavailable", "off", "off", "off"], status: "Inactive" }],
  ];
  const bad: string[] = [];
  let scenarios = 0;
  let controlsPressed = 0;
  const note = (m: string): void => void (bad.length < 40 && bad.push(m));

  const kitCalls = (kind: "free_power" | "dump", s: StatesLike, act: "arm" | "start" | "end" | "end2" | "power" | "stop", value = 0): string[] => {
    const host = fakeHost(s, NOW);
    const c = new SessionController({ kind, config: () => CONFIG, host, scheduler: noTimers });
    const io = c.io();
    if (act === "arm") io.arm();
    else if (act === "start") io.start();
    else if (act === "end") io.tapEnd();
    else if (act === "end2") (io.tapEnd(), c.io().tapEnd());
    else if (act === "power") io.commit("power", value);
    else io.commit("stop_soc", value);
    return host.calls.map(asTriple);
  };

  for (const status of STATUS) {
    for (const a of FLAG) for (const b of FLAG) for (const c of FLAG) for (const d of FLAG) {
      for (const [sibName, sib] of SIB) {
        scenarios += 1;
        const own = { f: [a, b, c, d] as [Raw, Raw, Raw, Raw], status };
        const s = states(own, sib);
        const L = legacy(s);
        const lab = `fp[${a},${b},${c},${d}] "${status.slice(0, 24)}" dump=${sibName}`;
        const sibV = siblingVisualState("free_power", CONFIG, s);
        const vm = sessionVM("free_power", FP, FP_SCHEDULE, s, sibV, NOW);
        if (L.fp.pill !== vm.display) note(`${lab}: pill ${L.fp.pill} vs kit ${vm.display}`);
        const armOn = L.fp.arm ? !L.fp.arm.disabled : false;
        const startOn = L.fp.start ? !L.fp.start.disabled : false;
        if (armOn !== vm.canArm) note(`${lab}: arm enabled ${armOn} vs kit ${vm.canArm}`);
        if (startOn !== vm.canStart) note(`${lab}: start enabled ${startOn} vs kit ${vm.canStart}`);
        const endOn = L.fp.end ? !L.fp.end.disabled : false;
        if (vm.canEnd && !endOn) note(`${lab}: kit ends where the real card has no enabled End button`);
        if (vm.visual === "active" && endOn !== vm.canEnd) note(`${lab}: End in a running session: card ${endOn} vs kit ${vm.canEnd}`);
        // the calls
        if (armOn && L.fp.arm) {
          const before = L.calls.length;
          L.fp.arm.click();
          controlsPressed += 1;
          const got = L.calls.slice(before);
          const want = kitCalls("free_power", s, "arm");
          if (JSON.stringify(got) !== JSON.stringify(want)) note(`${lab}: arm call ${JSON.stringify(got)} vs kit ${JSON.stringify(want)}`);
        }
        if (startOn && L.fp.start) {
          const before = L.calls.length;
          L.fp.start.click();
          controlsPressed += 1;
          const got = L.calls.slice(before);
          const want = kitCalls("free_power", s, "start");
          if (JSON.stringify(got) !== JSON.stringify(want)) note(`${lab}: start call ${JSON.stringify(got)} vs kit ${JSON.stringify(want)}`);
        }
        if (vm.canEnd && L.fp.end) {
          const before = L.calls.length;
          L.fp.end.click();
          if (L.calls.length !== before) note(`${lab}: one tap on End sent a call`);
          L.fp.end.click();
          controlsPressed += 1;
          const got = L.calls.slice(before);
          const want = kitCalls("free_power", s, "end2");
          if (JSON.stringify(got) !== JSON.stringify(want)) note(`${lab}: end calls ${JSON.stringify(got)} vs kit ${JSON.stringify(want)}`);
        }
        // a slider release writes the same number.set_value
        if (L.fp.sliders[0] && !(vm.interlocked)) {
          const before = L.calls.length;
          L.fp.sliders[0].commit("3000");
          const got = L.calls.slice(before);
          const want = kitCalls("free_power", s, "power", 3000);
          if (!vm.fields[0]?.disabled && JSON.stringify(got) !== JSON.stringify(want)) note(`${lab}: slider call ${JSON.stringify(got)} vs kit ${JSON.stringify(want)}`);
        }
        // and the Dump to Grid tile against the same render, own flags on the other feature
        if (sibName === "ready") {
          const ds = states(sib, own);
          const D = legacy(ds);
          const dvm = sessionVM("dump", DUMP, undefined, ds, siblingVisualState("dump", CONFIG, ds), NOW);
          const dlab = lab.replace("fp[", "dump[");
          if (D.dump.pill !== dvm.display) note(`${dlab}: pill ${D.dump.pill} vs kit ${dvm.display}`);
          const dArm = D.dump.arm ? !D.dump.arm.disabled : false;
          const dStart = D.dump.start ? !D.dump.start.disabled : false;
          if (dArm !== dvm.canArm) note(`${dlab}: arm enabled ${dArm} vs kit ${dvm.canArm}`);
          if (dStart !== dvm.canStart) note(`${dlab}: start enabled ${dStart} vs kit ${dvm.canStart}`);
          if (dStart && D.dump.start) {
            const before = D.calls.length;
            D.dump.start.click();
            controlsPressed += 1;
            const got = D.calls.slice(before);
            const want = kitCalls("dump", ds, "start");
            if (JSON.stringify(got) !== JSON.stringify(want)) note(`${dlab}: start call ${JSON.stringify(got)} vs kit ${JSON.stringify(want)}`);
          }
          if (dArm && D.dump.arm) {
            const before = D.calls.length;
            D.dump.arm.click();
            controlsPressed += 1;
            const got = D.calls.slice(before);
            const want = kitCalls("dump", ds, "arm");
            if (JSON.stringify(got) !== JSON.stringify(want)) note(`${dlab}: arm call ${JSON.stringify(got)} vs kit ${JSON.stringify(want)}`);
          }
          if (dvm.canEnd && D.dump.end) {
            const before = D.calls.length;
            D.dump.end.click();
            D.dump.end.click();
            controlsPressed += 1;
            const got = D.calls.slice(before);
            const want = kitCalls("dump", ds, "end2");
            if (JSON.stringify(got) !== JSON.stringify(want)) note(`${dlab}: end calls ${JSON.stringify(got)} vs kit ${JSON.stringify(want)}`);
          }
        }
      }
    }
  }
  assert.deepEqual(bad, [], `${bad.length}+ disagreements with the real card (of ${scenarios} scenarios, ${controlsPressed} controls pressed)`);
  assert.ok(scenarios > 2000, `only ${scenarios} scenarios`);
  assert.ok(controlsPressed > 150, `only ${controlsPressed} controls pressed (an oracle that presses nothing proves nothing)`);
});
