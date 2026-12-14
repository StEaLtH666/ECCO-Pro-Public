// The parity run: replay the Energy Actions card's fixtures through the kit and through the card's own lines (legacyOracle.ts), and list every
// disagreement. It ASSERTS NOTHING itself: `parity.test.ts` expects an empty list from the real kit, and `mutation.test.ts` expects a
// non-empty list from each mutated kit, so a comparison that cannot fail is caught.
//
// What is replayed:
//   * every string literal of the six legacy test files named in UI_SPEC 3.4.2 (freePowerState, dumpState, interlock, schedule, dumpSchedule,
//     trackSelection) is used as a firmware status text, against every combination of the flags (on, off, unavailable, unknown) of each feature;
//   * the odd raw states (blank, missing entity, a stray word) against a representative set of statuses;
//   * every sibling visual state, every schedule arm state (on, off, unavailable, no block), the end-time texts, the attributes of the sliders.
// What is compared: the classifier inputs, the visual state, the display state, the interlock and its sentence, Start, Arm, End, the countdown,
// the schedule's Arm, the sliders' min, max and step, and the scheduled power ceiling.
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";
import type { DumpToGridEntities, FreePowerEntities, ScheduleEntities, SessionConfig, StatesLike, VisualState } from "../../src/types.ts";
import type { SessionOptions, SessionVM } from "../../src/vm.ts";
import { siblingVisualState } from "../../src/read.ts";
import { CONFIG, DUMP, FP, FP_SCHEDULE, NOW } from "./fixtures.ts";
import { dumpInputs, fpInputs, legacyCountdown, legacyDumpLater, legacyDumpTile, legacyDumpVisual, legacyFpLater, legacyFpVisual, legacyFreePowerTile, legacyNumberControl } from "./legacyOracle.ts";

export interface KitApi {
  readFreePowerInputs(cfg: FreePowerEntities, states: StatesLike): unknown;
  readDumpInputs(cfg: DumpToGridEntities, states: StatesLike): unknown;
  sessionVM(kind: "free_power" | "dump", cfg: FreePowerEntities | DumpToGridEntities, schedule: ScheduleEntities | undefined, states: StatesLike, sibling: VisualState | null, nowMs: number, opts?: SessionOptions): SessionVM;
}

const here = path.dirname(fileURLToPath(import.meta.url));
export const LEGACY_TESTS = ["freePowerState", "dumpState", "interlock", "schedule", "dumpSchedule", "trackSelection"].map((n) => path.join(here, "..", "..", "..", "ecco-energy-actions-card", "test", `${n}.test.ts`));

/** Every double-quoted string literal of the six legacy test files (the status texts, last results and ids they use as inputs). */
export function harvestLiterals(): string[] {
  const out = new Set<string>();
  for (const f of LEGACY_TESTS) {
    const src = readFileSync(f, "utf8");
    for (const m of src.matchAll(/"((?:[^"\\\n]|\\.){3,})"/g)) {
      const s = (m[1] as string).replace(/\\"/g, '"');
      if (!/^\.\.?\//.test(s) && !s.startsWith("node:")) out.add(s);
    }
  }
  return [...out].sort();
}

const REPRESENTATIVE = ["Inactive", "ACTIVE - VERIFIED OK", "STARTING - taking fresh inverter snapshot", "RESTORING - confirming live inverter state before writing", "END DEFERRED - another inverter write is active",
  "OPERATOR DECISION REQUIRED - automatic recovery is blocked", "RESTORE BLOCKED - live inverter state matches neither", "REJECTED - arm Free Power Write Enable first", "START FAILED - nothing written", "", "unknown", "unavailable"];

const FLAGS = ["on", "off", "unavailable", "unknown"] as const;
const ODD_FLAGS = ["on", "off", "", undefined, "maybe"] as const;

type Raw = string | undefined;

function fpStates(f: [Raw, Raw, Raw, Raw], status: Raw): StatesLike {
  const s: StatesLike = {};
  const put = (id: string, v: Raw): void => void (v !== undefined && (s[id] = { state: v }));
  put(FP.active, f[0]);
  put(FP.write_enable, f[1]);
  put(FP.operation_in_progress, f[2]);
  put(FP.snapshot_valid, f[3]);
  put(FP.status, status);
  return s;
}

function dumpStates(f: [Raw, Raw, Raw, Raw], status: Raw): StatesLike {
  const s: StatesLike = {};
  const put = (id: string, v: Raw): void => void (v !== undefined && (s[id] = { state: v }));
  put(DUMP.active, f[0]);
  put(DUMP.write_enable, f[1]);
  put(DUMP.operation_in_progress, f[2]);
  put(DUMP.snapshot_valid, f[3]);
  put(DUMP.status, status);
  return s;
}

function* flagCombos(values: readonly Raw[]): Generator<[Raw, Raw, Raw, Raw]> {
  for (const a of values) for (const b of values) for (const c of values) for (const d of values) yield [a, b, c, d];
}

/** The seven visual states of a feature, as entity states (the sibling of the other feature). */
const SIBLING_FLAGS: Record<string, { f: [Raw, Raw, Raw, Raw]; status: Raw }> = {
  unavailable: { f: ["unavailable", "off", "off", "off"], status: "Inactive" },
  recovery_attention: { f: ["off", "off", "off", "on"], status: "RECOVERY REQUIRED - saved snapshot found" },
  deferred: { f: ["on", "off", "on", "on"], status: "END DEFERRED - another inverter write is active" },
  busy: { f: ["off", "off", "on", "off"], status: "STARTING - taking fresh inverter snapshot" },
  active: { f: ["on", "on", "off", "on"], status: "ACTIVE - VERIFIED OK" },
  armed: { f: ["off", "on", "off", "off"], status: "Inactive" },
  ready: { f: ["off", "off", "off", "off"], status: "Inactive" },
};

function merge(...parts: StatesLike[]): StatesLike {
  return Object.assign({}, ...parts) as StatesLike;
}

export interface ParityOptions {
  /** Stop after this many disagreements (a mutant needs only one). */
  limit?: number;
  /** Which part to run; default all. */
  parts?: readonly ("inputs" | "tiles" | "schedule" | "fields" | "time")[];
}

export function runParity(api: KitApi, opts: ParityOptions = {}): string[] {
  const limit = opts.limit ?? Number.POSITIVE_INFINITY;
  const parts = new Set(opts.parts ?? ["inputs", "tiles", "schedule", "fields", "time"]);
  const bad: string[] = [];
  const note = (m: string): boolean => {
    bad.push(m);
    return bad.length >= limit;
  };
  const literals = harvestLiterals();
  const fpCfg = FP;
  const dumpCfg: DumpToGridEntities = { ...DUMP, guarded_start: "script.ecco_dump_to_grid_start_guarded" };
  const dumpNoSched: DumpToGridEntities = { ...dumpCfg, schedule: undefined };
  const session: SessionConfig = { free_power: fpCfg, schedule: FP_SCHEDULE, dump_to_grid: dumpCfg };

  // ---- 1. the classifier inputs and the visual state: every legacy literal x every flag combination, and the odd raw states ----
  if (parts.has("inputs")) {
    const check = (label: string, states: StatesLike): boolean => {
      const a = JSON.stringify(api.readFreePowerInputs(fpCfg, states));
      const b = JSON.stringify(fpInputs(fpCfg, states));
      if (a !== b) return note(`${label}: free power inputs ${a} != ${b}`);
      const c = JSON.stringify(api.readDumpInputs(dumpCfg, states));
      const d = JSON.stringify(dumpInputs(dumpCfg, states));
      if (c !== d) return note(`${label}: dump inputs ${c} != ${d}`);
      return false;
    };
    const vmCheck = (label: string, kind: "free_power" | "dump", states: StatesLike): boolean => {
      const sibling = siblingVisualState(kind, session, states);
      const vm = api.sessionVM(kind, kind === "dump" ? dumpCfg : fpCfg, kind === "free_power" ? FP_SCHEDULE : undefined, states, sibling, NOW);
      const legacy = kind === "dump" ? legacyDumpTile(dumpCfg, states, legacyFpVisual(fpCfg, states)) : legacyFreePowerTile(fpCfg, FP_SCHEDULE, states, legacyDumpVisual(dumpCfg, states));
      return compareTile(label, kind, vm, legacy, note);
    };
    for (const status of [...literals, undefined]) {
      for (const f of flagCombos(FLAGS)) {
        const label = `fp[${f.join(",")}] "${String(status).slice(0, 40)}"`;
        if (check(label, merge(fpStates(f, status), dumpStates(f, status)))) return bad;
      }
    }
    for (const status of [...REPRESENTATIVE, undefined]) {
      for (const f of flagCombos(ODD_FLAGS)) {
        const states = merge(fpStates(f, status), dumpStates(f, status));
        const label = `odd[${f.map(String).join(",")}] "${String(status)}"`;
        if (check(label, states)) return bad;
        if (vmCheck(label + " fp", "free_power", states)) return bad;
        if (vmCheck(label + " dump", "dump", states)) return bad;
      }
    }
  }

  // ---- 2. tiles: own state x sibling state x schedule arm state ----
  if (parts.has("tiles")) {
    const siblings = Object.entries(SIBLING_FLAGS);
    const arms: Raw[] = ["on", "off", "unavailable", "unknown", undefined];
    for (const status of REPRESENTATIVE) {
      for (const f of flagCombos(FLAGS)) {
        for (const [sibName, sib] of siblings) {
          for (const arm of arms) {
            const own = fpStates(f, status);
            const other = dumpStates(sib.f, sib.status);
            const sched: StatesLike = arm === undefined ? {} : { [FP_SCHEDULE.armed]: { state: arm }, [DUMP.schedule!.armed]: { state: arm } };
            const states = merge(own, other, sched);
            const lab = `fp[${f.join(",")}] "${status.slice(0, 30)}" sibling=${sibName} arm=${String(arm)}`;
            const sibV = siblingVisualState("free_power", session, states);
            const vm = api.sessionVM("free_power", fpCfg, FP_SCHEDULE, states, sibV, NOW);
            if (compareTile(lab, "free_power", vm, legacyFreePowerTile(fpCfg, FP_SCHEDULE, states, legacyDumpVisual(dumpCfg, states)), note)) return bad;
            const dstates = merge(dumpStates(f, status), fpStates(sib.f, sib.status), sched);
            const dvm = api.sessionVM("dump", dumpCfg, undefined, dstates, siblingVisualState("dump", session, dstates), NOW);
            if (compareTile(lab.replace("fp", "dump"), "dump", dvm, legacyDumpTile(dumpCfg, dstates, legacyFpVisual(fpCfg, dstates)), note)) return bad;
          }
        }
        // a sibling that is not configured at all is never ownership
        const lone = fpStates(f, status);
        const loneVm = api.sessionVM("free_power", fpCfg, undefined, lone, siblingVisualState("free_power", { free_power: fpCfg }, lone), NOW);
        if (compareTile(`lone fp[${f.join(",")}]`, "free_power", loneVm, legacyFreePowerTile(fpCfg, undefined, lone, null), note)) return bad;
        const dloneStates = dumpStates(f, status);
        const dloneVm = api.sessionVM("dump", dumpNoSched, undefined, dloneStates, siblingVisualState("dump", { dump_to_grid: dumpNoSched }, dloneStates), NOW);
        if (compareTile(`lone dump[${f.join(",")}]`, "dump", dloneVm, legacyDumpTile(dumpNoSched, dloneStates, null), note)) return bad;
      }
    }
  }

  // ---- 3. the schedule: Arm, lock, the helpers ----
  if (parts.has("schedule")) {
    const starts = ["2026-12-13 12:00:00", "2026-12-13 10:59:59", "2026-12-13 11:00:00", "2026-12-13 11:00:01", "Inactive", "", "2026-12-14 00:30:00"];
    const arms: Raw[] = ["on", "off", "unavailable", "unknown"];
    for (const start of starts) {
      for (const arm of arms) {
        for (const missing of [undefined, DUMP.schedule!.stop_soc, DUMP.schedule!.power, DUMP.schedule!.duration]) {
          const sched: StatesLike = {
            [FP_SCHEDULE.armed]: { state: arm as string }, [FP_SCHEDULE.start]: { state: start }, [FP_SCHEDULE.power]: { state: "5000", attributes: { max: 8000 } },
            [FP_SCHEDULE.duration]: { state: "60" }, [FP_SCHEDULE.status]: { state: "IDLE", attributes: { effective_power_limit_w: "6000" } },
            [DUMP.schedule!.armed]: { state: arm as string }, [DUMP.schedule!.start]: { state: start }, [DUMP.schedule!.power]: { state: "2000" },
            [DUMP.schedule!.stop_soc]: { state: "30" }, [DUMP.schedule!.duration]: { state: "40" },
          };
          if (missing) delete sched[missing];
          const states = merge(fpStates(["off", "off", "off", "off"], "Inactive"), dumpStates(["off", "off", "off", "off"], "Inactive"), sched);
          const vm = api.sessionVM("free_power", fpCfg, FP_SCHEDULE, states, null, NOW);
          const l = legacyFpLater(FP_SCHEDULE, states, NOW);
          if (vm.schedule.armedRaw !== l.armedRaw || vm.schedule.locked !== l.locked || vm.schedule.canArm !== l.canArmSchedule || vm.schedule.banner !== (l.armedRaw === true))
            if (note(`fp schedule start="${start}" arm=${String(arm)}: kit ${JSON.stringify([vm.schedule.armedRaw, vm.schedule.locked, vm.schedule.canArm, vm.schedule.banner])} legacy ${JSON.stringify([l.armedRaw, l.locked, l.canArmSchedule])}`)) return bad;
          const pf = vm.schedule.fields.find((f) => f.key === "schedule_power");
          if (!pf || pf.max !== l.effectivePowerMax) if (note(`fp schedule power ceiling ${pf?.max} != ${l.effectivePowerMax}`)) return bad;
          const dvm = api.sessionVM("dump", dumpCfg, undefined, states, null, NOW);
          const dl = legacyDumpLater(dumpCfg, states, NOW);
          if (dvm.schedule.armedRaw !== dl.armedRaw || dvm.schedule.locked !== dl.locked || dvm.schedule.helpersAvailable !== dl.helpersAvailable || dvm.schedule.canArm !== dl.canArmSchedule)
            if (note(`dump schedule start="${start}" arm=${String(arm)} missing=${String(missing)}: kit ${JSON.stringify([dvm.schedule.armedRaw, dvm.schedule.locked, dvm.schedule.helpersAvailable, dvm.schedule.canArm])} legacy ${JSON.stringify(dl)}`)) return bad;
        }
      }
    }
  }

  // ---- 4. the sliders' range ----
  if (parts.has("fields")) {
    const attrCases: Record<string, unknown>[] = [{}, { min: 100, max: 4000, step: 50 }, { min: "100", max: "4000", step: "50" }, { min: "x", max: null, step: undefined }, { min: Number.NaN, max: Number.POSITIVE_INFINITY }];
    for (const attrs of attrCases) {
      for (const value of ["1500", "unavailable", "unknown", ""]) {
        const states = merge(fpStates(["off", "off", "off", "off"], "Inactive"), dumpStates(["off", "off", "off", "off"], "Inactive"), {
          [FP.max_charge_power]: { state: value, attributes: attrs }, [FP.duration]: { state: value, attributes: attrs },
          [DUMP.export_power]: { state: value, attributes: attrs }, [DUMP.stop_soc]: { state: value, attributes: attrs }, [DUMP.duration]: { state: value, attributes: attrs },
        });
        const fvm = api.sessionVM("free_power", fpCfg, undefined, states, null, NOW);
        const dvm = api.sessionVM("dump", dumpCfg, undefined, states, null, NOW);
        const want: [string, { min: number; max: number; step: number }, SessionVM][] = [
          ["power", legacyNumberControl(states, FP.max_charge_power, { min: 500, max: 8000, step: 100 }), fvm],
          ["duration", legacyNumberControl(states, FP.duration, { min: 1, max: 240, step: 1 }), fvm],
          ["power", legacyNumberControl(states, DUMP.export_power, { min: 500, max: 8000, step: 100 }), dvm],
          ["stop_soc", legacyNumberControl(states, DUMP.stop_soc, { min: 10, max: 90, step: 1 }), dvm],
          ["duration", legacyNumberControl(states, DUMP.duration, { min: 1, max: 240, step: 1 }), dvm],
        ];
        for (const [key, l, vm] of want) {
          const f = vm.fields.find((x) => x.key === key);
          if (!f || f.min !== l.min || f.max !== l.max || f.step !== l.step)
            if (note(`${vm.kind} field ${key} attrs=${JSON.stringify(attrs)}: kit ${JSON.stringify(f && [f.min, f.max, f.step])} legacy ${JSON.stringify(l)}`)) return bad;
          // an unreadable entity is never a number
          if (f && value !== "1500" && f.value !== null) if (note(`${vm.kind} field ${key} read "${value}" as ${f.value}`)) return bad;
        }
      }
    }
  }

  // ---- 5. the end time and the countdown ----
  if (parts.has("time")) {
    for (const ends of ["2026-12-13 12:00:00", "2026-12-13 11:00:01", "2026-12-13 11:00:00", "2026-12-13 10:00:00", "2026-12-13T11:20:30", "Inactive", "", "2026-12-13 11:59:59"]) {
      const states = merge(fpStates(["on", "on", "off", "on"], "ACTIVE - VERIFIED OK"), dumpStates(["on", "on", "off", "on"], "ACTIVE - VERIFIED OK"), { [FP.ends_at]: { state: ends }, [DUMP.ends_at]: { state: ends } });
      const want = legacyCountdown(ends, NOW);
      const fvm = api.sessionVM("free_power", fpCfg, undefined, states, null, NOW);
      const dvm = api.sessionVM("dump", dumpCfg, undefined, states, null, NOW);
      if (fvm.countdown !== want || dvm.countdown !== want) if (note(`countdown "${ends}": kit ${fvm.countdown}/${dvm.countdown} legacy ${want}`)) return bad;
    }
  }
  return bad;
}

type Tile = ReturnType<typeof legacyFreePowerTile>;

function compareTile(label: string, kind: "free_power" | "dump", vm: SessionVM, l: Tile, note: (m: string) => boolean): boolean {
  const same: [string, unknown, unknown][] = [
    ["visual", vm.visual, l.visual],
    ["display", vm.display, l.display],
    ["interlocked", vm.interlocked, l.interlocked],
    ["interlock text", vm.interlockText, l.interlockText],
    ["canStart", vm.canStart, l.canStart],
    ["canArm", vm.canArm, l.canArm],
    // End and restore is offered for a RUNNING session only: the card's own gate for that body, nothing for the recovery variants
    ["canEnd", vm.canEnd, l.visual === "active" && l.canEndActive],
  ];
  for (const [what, a, b] of same) if (a !== b && note(`${label} (${kind}) ${what}: kit ${String(a)} legacy ${String(b)}`)) return true;
  // the kit may only ever be MORE restrictive than the card
  if (vm.canStart && !l.canStart && note(`${label} (${kind}) kit starts where the card would not`)) return true;
  if (vm.canArm && !l.canArm && note(`${label} (${kind}) kit arms where the card would not`)) return true;
  if (vm.canEnd && !(l.canEndActive && l.visual === "active") && note(`${label} (${kind}) kit ends where the card would not`)) return true;
  return false;
}
