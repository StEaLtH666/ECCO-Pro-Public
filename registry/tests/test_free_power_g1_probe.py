#!/usr/bin/env python3
"""The G1 probe select for register 230 (chain entry g1p1): a ONE-OFF, ONE-SHOT proof tool, never a setting.

Owner decision 2026-11-30: a one-off live proof ("G1") that register 230 (Grid Charge Current) limits the battery charge current,
run by two short Free Power leases through the EXISTING proven transaction (230 at 185 A, then at 120 A). The only firmware change
(firmware/ecco_clock_dongle_stage3_4_free_power.yaml, two hunks, registry/tests/_g1p1_scope.py):

  * a RAM-only template select "Free Power G1 Probe Current" (id free_power_g1_amps_mode; Off, "185 A", "120 A"; initial Off; NO
    restore_value; it writes nothing by itself);
  * in the Free Power START lambda, right after the existing clamp of amps to the pre-lease value of register 230 and BEFORE the
    durable record is built, ONE block: the START reads the select, decides (armed AND the request is the maximum request,
    ${ecco_inverter_tou_power_ceiling_w} W), sets the select back to Off whenever it was armed (also when it ignores it), applies
    185 / 120 A in place of watts / volts when it applies, clamps to the pre-lease value again, and logs one warning when it was armed.

So an armed probe can only ever affect the very next START, and only a maximum-power one. Everything downstream is unchanged and keeps
using the one computed value: the durable record (reg230_intended = amps), the 230 write, its verify, the restore classifier, the
watchdog and the recovery all read free_power_target_reg230.

No I/O except reading repo files, a temporary directory and one read-only run of tools/analyze_write_surface.py per state. No
hardware, no ESPHome / C++ toolchain, no Home Assistant.

Sections:
  [1] the select: exact shape (options, initial Off, RAM only, no action of its own)
  [2] the START lambda: one read, one set-back to Off (also when ignored), the maximum-request rule, the log, the order (read, decide,
      reset, apply, clamp, log, then the durable value), the final clamp, the TOU power overlay untouched
  [3] the model of the START amps computation, built from the REAL lines: Off / unset is the proven computation; armed at the maximum
      request gives min(185 | 120, pre-lease); armed at any other request leaves the unmodified watts / volts value; the select is
      read BEFORE it is reset and is Off afterwards in every armed case
  [3c] the REAL start_free_power_override and restore_free_power_snapshot run end to end through registry/tests/_dump_sim.py: the
      register, the durable intended value and the runtime target agree, never above the pre-lease value, the select is Off after an
      armed START (one set-back call), a probe armed with a 3000 W request is ignored, ONE-SHOT (the second START is unmodified), and
      the restore order (232, 256-261, 268-279, then 230 last) is unchanged
  [4] nothing else reads the select; amps is not recomputed anywhere (the durable intended value, the restore paths, HA, the card)
  [5] the write surface is byte-identical to the base (tools/analyze_write_surface.py --json), 230 keeps its writers; the area map
  [6] the chain entry g1p1 (one select, firmware only) and the README note
  [7] mutation: eighteen mutants of the real text, each must be killed by at least one pin above
"""

from __future__ import annotations

import atexit
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
FIRMWARE_REL = "firmware/ecco_clock_dongle_stage3_4_free_power.yaml"
FIRMWARE_PATH = ROOT / FIRMWARE_REL
ANALYZER = ROOT / "tools" / "analyze_write_surface.py"

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _dump_sim as ds  # noqa: E402
import _free_power_action_sim as _sim  # noqa: E402
import _g1p1_scope as _g1  # noqa: E402
import _scope_chain as sc  # noqa: E402

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


if not FIRMWARE_PATH.is_file():
    print(f"  FAIL  required file not found: {FIRMWARE_PATH}")
    sys.exit(1)

SELECT_ID = _g1.SELECT_ID
START_ID = "start_free_power_override"
FW_TEXT = FIRMWARE_PATH.read_text(encoding="utf-8")

CLAMP = "if (amps > id(free_power_snapshot_reg230)) amps = id(free_power_snapshot_reg230);"
FORMULA = "uint16_t amps = (uint16_t) lroundf(watts / volts);"
TOU_LINE = "uint16_t tou_power_w = (uint16_t) lroundf(watts);"
# The exact statements of the ONE-SHOT probe block (the model, the order pin and the mutants all use these texts).
READ_STMT = f"auto g1_mode = id({SELECT_ID}).current_option();"
APPLIES_STMT = "const bool g1_applies = g1_armed && (watts == ${ecco_inverter_tou_power_ceiling_w}.0f);"
RESET_STMT = f'if (g1_armed) id({SELECT_ID}).make_call().set_option("Off").perform();'
ASSIGN_STMT = "if (g1_applies) amps = g1_185 ? 185 : 120;"
LOG_STMT = ('if (g1_armed) ESP_LOGW("free_power", "G1 probe %s (%s): request %.0f W, pre-lease register 230 = %u A, amps used = %u A", '
            'g1_applies ? "APPLIED" : "IGNORED", g1_185 ? "185 A" : "120 A", watts, (unsigned) id(free_power_snapshot_reg230), (unsigned) amps);')


class Unmodelled(Exception):
    """The START amps lines contain a statement this model does not know: fail closed (a changed shape must fail loudly)."""


def _no_comments(code: str) -> str:
    return re.sub(r"//[^\n]*", "", code)


def _code_only(text: str) -> str:
    """The firmware text without full-line YAML comments and without // comments (a comment is not code)."""
    return _no_comments(re.sub(r"(?m)^\s*#[^\n]*\n", "", text))


def _select_section(text: str) -> str:
    i = text.index("\nselect:\n")
    m = re.search(r"\n[a-z_]+:\n", text[i + 1:])
    return text[i + 1:i + 1 + (m.start() if m else len(text))]


def _select_entry(text: str):
    """The parsed select entries with id == SELECT_ID (a list: the pin requires exactly one)."""
    doc = yaml.load(_select_section(text), Loader=_sim._FirmwareLoader)
    return [s for s in doc["select"] if isinstance(s, dict) and s.get("id") == SELECT_ID]


def _no_strings(code: str) -> str:
    return re.sub(r'"[^"\n]*"', '""', code)


def _probe_block(start_body: str) -> str:
    """The braces block of the probe inside the START lambda: the first '{' that opens a line after the probe comment (the comment itself
    names the ${...} substitution, so its braces are skipped)."""
    i = start_body.index("// G1 probe (see the select")
    m = re.compile(r"\n[ ]+\{\n").search(start_body, i)
    o = m.end() - 2
    depth = 0
    for k in range(o, len(start_body)):
        if start_body[k] == "{":
            depth += 1
        elif start_body[k] == "}":
            depth -= 1
            if depth == 0:
                return start_body[o:k + 1]
    raise AssertionError("probe block is not closed")


def ceiling_of(fw_text: str) -> int:
    return int(re.search(r'ecco_inverter_tou_power_ceiling_w:\s*"(\d+)"', fw_text).group(1))


def model_start_amps(start_body: str, mode: str, watts: float, volts: float, snapshot_230: int, ceiling: int = 8000) -> dict:
    """Runs the REAL lines of the START lambda from `uint16_t amps = ...` to the tou_power_w line on one input, with a tiny interpreter
    that knows exactly the statements those lines use. `mode` is the select's state when the START begins ("" = never set). Returns
    {amps, tou, select (its state afterwards), read (what the START read), resets (set-back calls), logged (None or (verdict, mode,
    watts, pre-lease 230, amps used))}. Any other statement raises Unmodelled."""
    i = start_body.index("uint16_t amps = ")
    j = start_body.index(TOU_LINE)
    code = _no_comments(start_body[i:j + len(TOU_LINE)]).replace("${ecco_inverter_tou_power_ceiling_w}", str(ceiling))
    want_applies = APPLIES_STMT.replace("${ecco_inverter_tou_power_ceiling_w}", str(ceiling))
    env = {"amps": None, "tou": None, "select": mode, "read": None, "resets": 0, "logged": None}
    v: dict = {}
    for stmt in re.findall(r"\{|\}|[^;{}]+;", code):
        s = " ".join(stmt.split())
        if s in ("{", "}"):
            continue
        if s == FORMULA:
            env["amps"] = int(math.floor(watts / volts + 0.5)) & 0xFFFF
        elif s == "if (amps < 1) amps = 1;":
            if env["amps"] < 1:
                env["amps"] = 1
        elif s == CLAMP:
            if env["amps"] > snapshot_230:
                env["amps"] = snapshot_230
        elif s == READ_STMT:
            v["g1_mode"] = env["select"]
            env["read"] = env["select"]
        elif s == 'const bool g1_185 = (g1_mode == "185 A");':
            v["g1_185"] = (v["g1_mode"] == "185 A")
        elif s == 'const bool g1_120 = (g1_mode == "120 A");':
            v["g1_120"] = (v["g1_mode"] == "120 A")
        elif s == "const bool g1_armed = g1_185 || g1_120;":
            v["g1_armed"] = v["g1_185"] or v["g1_120"]
        elif s == want_applies:
            v["g1_applies"] = v["g1_armed"] and watts == float(ceiling)
        elif s == RESET_STMT:
            if v["g1_armed"]:
                env["select"] = "Off"
                env["resets"] += 1
        elif s == ASSIGN_STMT:
            if v["g1_applies"]:
                env["amps"] = 185 if v["g1_185"] else 120
        elif s == LOG_STMT:
            if v["g1_armed"]:
                env["logged"] = ("APPLIED" if v["g1_applies"] else "IGNORED", "185 A" if v["g1_185"] else "120 A", watts, snapshot_230,
                                 env["amps"])
        elif s == TOU_LINE:
            env["tou"] = int(math.floor(watts + 0.5)) & 0xFFFF
        else:
            raise Unmodelled(s)
    return env


def other_files_clean() -> bool:
    """True when no file outside the firmware YAML, its README note and the area map names the probe (the firmware's other files, the
    Home Assistant packages and dashboards, the deployment manifest, the frontend, Intelligence, the tools and the registry data)."""
    skip = {"firmware/README.md", "tools/firmware_areas.yaml", FIRMWARE_REL}
    needles = (SELECT_ID, "g1_probe_current", "free_power_g1")
    for d in ("firmware", "home-assistant", "deployment", "frontend", "intelligence", "tools", "registry", "custom_components"):
        base = ROOT / d
        if not base.is_dir():
            continue
        for p in base.rglob("*"):
            if not p.is_file() or "node_modules" in p.parts or p.suffix not in (".yaml", ".yml", ".h", ".ts", ".js", ".py", ".json", ".md"):
                continue
            rel = p.relative_to(ROOT).as_posix()
            if rel in skip or rel.startswith("registry/tests/") or rel.startswith("tools/tests/"):
                continue
            if any(n in p.read_text(encoding="utf-8", errors="replace") for n in needles):
                return False
    return True


OTHER_FILES_CLEAN = [other_files_clean()]   # does not depend on the firmware text: computed once


_WS_DIR = Path(tempfile.mkdtemp(prefix="g1probe_ws_"))   # ONE path for every run: the report names the firmware path
atexit.register(shutil.rmtree, _WS_DIR, True)
shutil.copytree(ROOT / "firmware" / "include", _WS_DIR / "include")


def run_write_surface(fw_text: str) -> tuple[int, str]:
    """tools/analyze_write_surface.py --json on `fw_text` (always at the same temporary path, so two runs are comparable byte for byte)."""
    fw = _WS_DIR / "fw.yaml"
    fw.write_text(fw_text, encoding="utf-8", newline="\n")
    done = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(ANALYZER), "--firmware", str(fw), "--json"],
                          capture_output=True, timeout=600, cwd=str(_WS_DIR))
    return done.returncode, done.stdout.decode("utf-8")


def sim_lease(fw_text: str, mode, pre_lease_230: int, watts: int = 8000, volts: float = 52.0, restore: bool = False,
              second_start: bool = False) -> dict:
    """The REAL start_free_power_override (and, with `restore`, the REAL restore_free_power_snapshot, and with `second_start` a SECOND START
    at the maximum request right after it) of `fw_text`, run end to end through registry/tests/_dump_sim.py (transpiled lambdas, real
    action tree, in-memory NVS, a register bank). `mode` None leaves the select unset; otherwise it is set to that option text. Returns
    what the lease did."""
    fw = ds.load_firmware_text(fw_text)
    sim = ds.Sim(fw)
    real_scripts = dict(sim.scripts)
    sim.scripts = dict(sim.scripts)
    sim.scripts["restore_free_power_snapshot"] = {"then": []}      # START would trigger it only on a failure: not under test here
    sim.scripts["poll_inverter_configuration"] = {"then": []}

    def env(w):
        sim.ent("free_power_write_enable").state = True
        sim.ent("configuration_online").state = True
        sim.g["ntp_synced"] = True
        sim.ent("ecco_battery_voltage").set(volts)
        sim.ent("free_power_duration_minutes").set(60)
        sim.ent("free_power_max_power").set(w)

    env(watts)
    if mode is not None:
        sim.ent(SELECT_ID).set(ds.CStr(mode))
    original = {
        230: pre_lease_230, 231: 0, 232: 0x0010,
        **dict(zip(range(256, 262), (1000, 1200, 800, 1000, 100, 3000))),
        **{a: 0 for a in range(262, 268)},
        **dict(zip(range(268, 274), (20, 20, 30, 10, 20, 50))),
        **dict(zip(range(274, 280), (0x0000, 0x0004, 0x0008, 0x0010, 0x0021, 0x0106))),
        244: 1, **{a: 0 for a in range(245, 256)},
    }
    sim.bank = dict(original)
    sim.execute("start_free_power_override")
    rec = sim.nvs.get(ds.Durable.FREE_POWER_DATA_TAG)
    sel = sim.ent(SELECT_ID)
    out = {
        "amps": sim.bank[230], "intended": getattr(rec, "reg230_intended", None), "target": sim.g.get("free_power_target_reg230"),
        "tou_intended": getattr(rec, "reg_tou_power_intended", None), "tou": [sim.bank[a] for a in range(256, 262)],
        "start_writes": [e[1] for e in sim.events if e[0] == "write"],
        "status": str(sim.ent("free_power_status").published[-1]) if sim.ent("free_power_status").published else "",
        "select": str(sel.state) if isinstance(sel.state, str) else None, "set_calls": list(getattr(sel, "set_calls", [])),
    }
    if restore or second_start:
        sim.scripts["restore_free_power_snapshot"] = real_scripts["restore_free_power_snapshot"]
        n0 = len(sim.modbus_log)
        sim.execute("restore_free_power_snapshot")
        owned = (230, 232, *range(256, 262), *range(268, 280))
        out["restore_writes"] = [a for k, a, v, o in sim.modbus_log[n0:] if k == "write"]
        out["restored_original"] = all(sim.bank.get(a) == original[a] for a in owned)
        out["marker_cleared"] = sim.g.get("free_power_marker_state") == 0 and not sim.g.get("free_power_snapshot_valid")
    if second_start:
        sim.scripts["restore_free_power_snapshot"] = {"then": []}
        env(8000)
        sim.execute("start_free_power_override")
        out["second_amps"] = sim.bank[230]
        out["second_set_calls"] = list(getattr(sel, "set_calls", []))
        out["second_select"] = str(sel.state) if isinstance(sel.state, str) else None
    return out


def evaluate(fw_text: str, base_text: str, base_surface: tuple, surface: bool = False) -> list[tuple[str, bool, str]]:
    """Every pin of this suite on one firmware text: (name, ok, detail) rows. A pin that cannot be evaluated is a FAILED pin."""
    rows: list[tuple[str, bool, str]] = []

    def row(name, fn):
        try:
            ok = fn()
            rows.append((name, bool(ok), ""))
        except Exception as exc:  # noqa: BLE001 - an unevaluable pin is a failed pin, never a skipped one
            rows.append((name, False, f"{type(exc).__name__}: {str(exc)[:160]}"))

    # ---- [1] the select -------------------------------------------------------------------------------------------------------------
    sel = []
    row("[1] exactly one select entry has the id free_power_g1_amps_mode", lambda: len(sel.append(_select_entry(fw_text)) or sel[0]) == 1)
    s0 = (sel[0][0] if sel and len(sel[0]) == 1 else {})
    row("[1] it is a template select named Free Power G1 Probe Current",
        lambda: s0.get("platform") == "template" and s0.get("name") == _g1.SELECT_NAME)
    row("[1] its options are exactly Off, 185 A, 120 A (in that order) and it starts at Off",
        lambda: s0.get("options") == ["Off", "185 A", "120 A"] and tuple(s0["options"]) == _g1.SELECT_OPTIONS
        and s0.get("initial_option") == "Off")
    row("[1] it is RAM only: no restore_value key, optimistic, and no action or lambda of its own (it writes nothing)",
        lambda: "restore_value" not in s0 and s0.get("optimistic") is True
        and set(s0) <= {"platform", "name", "id", "optimistic", "options", "initial_option", "icon"})
    row("[1] no restore_value text anywhere in the select's own block (a comment cannot hide one)",
        lambda: "restore_value" not in fw_text[fw_text.index("    id: free_power_g1_amps_mode\n"):
                                               fw_text.index("    id: free_power_g1_amps_mode\n") + 400].split("\n\n")[0])
    row("[1] the id is declared exactly once as an entity id",
        lambda: len(re.findall(r"^\s*id: " + SELECT_ID + r"\s*$", fw_text, re.M)) == 1)

    # ---- [2] the START lambda --------------------------------------------------------------------------------------------------------
    body = []
    row("[2] the START script contains the probe", lambda: body.append(_sim.script_body(fw_text, START_ID)) or True)
    b = body[0] if body else ""
    ceiling = []
    row("[2] the maximum request is the substitution ecco_inverter_tou_power_ceiling_w (8000 W) and it is exactly the bound of the Free Power "
        "request number free_power_max_power",
        lambda: ceiling.append(ceiling_of(fw_text)) or (ceiling[0] == 8000 and "max_value: ${ecco_inverter_tou_power_ceiling_w}" in
                                                         fw_text[fw_text.index("id: free_power_max_power"):fw_text.index("id: free_power_max_power") + 300]))
    ceil = ceiling[0] if ceiling else 8000
    row("[2] the START lambda reads the select exactly once (current_option) and sets it back exactly once (make_call().set_option(Off)."
        "perform()); the id occurs in the START text exactly three times (the comment, the read, the reset); the block never publishes it",
        lambda: b.count(f"id({SELECT_ID})") == 2 and b.count(f"id({SELECT_ID}).current_option()") == 1 and b.count(RESET_STMT) == 1
        and b.count(SELECT_ID) == 3 and "publish_state" not in _probe_block(b) and b.count(READ_STMT) == 1)

    def ordered():
        intended = b.index("data.reg230_intended = amps;")
        pos = [b.index(FORMULA), b.index(CLAMP), b.index(READ_STMT), b.index(APPLIES_STMT), b.index(RESET_STMT), b.index(ASSIGN_STMT),
               b.rindex(CLAMP, 0, intended), b.index(LOG_STMT), intended, b.index("ecco_durable::commit_record("),
               b.index("id(free_power_target_reg230) = amps;")]
        return all(x < y for x, y in zip(pos, pos[1:]))   # strictly increasing: the final clamp is a second, later clamp

    row("[2] ordering: formula < first clamp < READ the select < DECIDE (g1_applies) < RESET to Off < apply 185 / 120 < final clamp < log < "
        "the durable intended value < the commit < the runtime target", ordered)
    row("[2] the set-back to Off is guarded by g1_armed (ANY armed probe is consumed), never by g1_applies: it also happens when the probe is ignored",
        lambda: RESET_STMT in b and "if (g1_armed) id(" in RESET_STMT and "g1_applies" not in RESET_STMT
        and b.index(APPLIES_STMT) < b.index(RESET_STMT) < b.index(ASSIGN_STMT))
    row("[2] the override applies only to the maximum request: g1_applies = armed AND watts == the ceiling substitution (exact statement), "
        "and the only assignment of 185 / 120 is guarded by g1_applies",
        lambda: b.count(APPLIES_STMT) == 1 and b.count(ASSIGN_STMT) == 1 and b.count("? 185 : 120") == 1
        and len(re.findall(r"\bamps\s*=\s*(?:185|120|g1_185)", _no_comments(b))) == 1)
    row("[2] the probe block ENDS (apart from the log) with the clamp to the pre-lease value: exactly one clamp inside the block, after the "
        "apply, and no assignment of amps after it",
        lambda: (lambda blk: blk.count(CLAMP) == 1 and blk.index(ASSIGN_STMT) < blk.index(CLAMP)
                 and not re.search(r"\bamps\s*[-+*/|&]?=(?!=)", blk[blk.index(CLAMP) + len(CLAMP):]))(_no_strings(_no_comments(_probe_block(b)))))
    row("[2] the probe block only reads (the select, the pre-lease reg230, the request) and assigns only its own locals and amps",
        lambda: sorted(set(re.findall(r"\b(\w+)\s*=(?!=)", _no_strings(_no_comments(_probe_block(b))))))
        == ["amps", "g1_120", "g1_185", "g1_applies", "g1_armed", "g1_mode"]
        and sorted(set(re.findall(r"id\((\w+)\)", _no_comments(_probe_block(b))))) == sorted([SELECT_ID, "free_power_snapshot_reg230"])
        and "->" not in _probe_block(b) and "publish_state" not in _probe_block(b))
    row("[2] the probe block never names volts or any TOU power value, and names the request watts only to compare it and to log it (twice)",
        lambda: not re.search(r"\b(volts|tou_power_w|reg_tou_power_intended|free_power_target_tou_power)\b",
                              _no_strings(_no_comments(_probe_block(b))))
        and len(re.findall(r"\bwatts\b", _no_strings(_no_comments(_probe_block(b))))) == 2)
    row("[2] EVIDENCE LOG: exactly one ESP_LOGW inside the block, only when armed, naming the verdict (APPLIED / IGNORED), the probe mode, "
        "the request watts, the pre-lease register 230 and the amps finally used; no other logging changed (one more ESP_LOG call than the base)",
        lambda: _probe_block(b).count("ESP_LOG") == 1 and b.count(LOG_STMT) == 1 and LOG_STMT in _probe_block(b)
        and "request %.0f W, pre-lease register 230 = %u A, amps used = %u A" in LOG_STMT
        and len(re.findall(r"ESP_LOG[A-Z]\(", fw_text)) == len(re.findall(r"ESP_LOG[A-Z]\(", base_text)) + 1
        and len(re.findall(r'ESP_LOGW\("free_power"', fw_text)) == len(re.findall(r'ESP_LOGW\("free_power"', base_text)) + 1)
    row("[2] the TOU power overlay value is still the requested watts, taken once, and no TOU line mentions amps or the probe",
        lambda: b.count(TOU_LINE) == 1
        and b.count("data.reg_tou_power_intended = tou_power_w;") == 1
        and b.count("id(free_power_target_tou_power) = tou_power_w;") == 1
        and not any(re.search(r"\bamps\b|g1_", ln)
                    for ln in _no_comments(b).replace("${ecco_inverter_tou_power_ceiling_w}", "").splitlines() if "tou_power" in ln)
        and b.index(TOU_LINE) > b.rindex(CLAMP, 0, b.index("data.reg230_intended = amps;")))
    row("[2] the durable intended value and the runtime target are the one computed amps, once each",
        lambda: b.count("data.reg230_intended = amps;") == 1 and b.count("id(free_power_target_reg230) = amps;") == 1
        and b.count("lroundf(watts / volts)") == 1 and b.count(FORMULA) == 1)
    row("[2] the 230 write and its verify use free_power_target_reg230, never a recomputation",
        lambda: "return std::vector<uint16_t>{id(free_power_target_reg230)};" in b
        and "id(free_power_verify_230_ok) = values[0] == id(free_power_target_reg230);" in b)

    # ---- [3] the model of the START amps computation, from the real lines ----------------------------------------------------------
    GRID = [(w, v, s) for w in (500.0, 1000.0, 3000.0, 4000.0, 6400.0, float(ceil)) for v in (48.3, 52.4, 55.1)
            for s in (40, 99, 120, 121, 150, 185, 186, 200, 250)]

    def unmodified(w, v, s):
        return min(max(int(math.floor(w / v + 0.5)), 1), s)

    def off_ok():
        for w, v, s in GRID:
            for mode in ("Off", ""):
                r = model_start_amps(b, mode, w, v, s, ceil)
                if (r["amps"], r["tou"]) != (unmodified(w, v, s), int(math.floor(w + 0.5))) or r["select"] != mode or r["resets"] or r["logged"]:
                    return False
        return True

    def armed_max_ok():
        for w, v, s in GRID:
            if w != ceil:
                continue
            for mode, val in (("185 A", 185), ("120 A", 120)):
                r = model_start_amps(b, mode, w, v, s, ceil)
                if (r["amps"] != min(val, s) or r["amps"] > s or r["tou"] != int(math.floor(w + 0.5)) or r["read"] != mode
                        or r["select"] != "Off" or r["resets"] != 1 or r["logged"] != ("APPLIED", mode, w, s, r["amps"])):
                    return False
        return True

    def armed_other_ok():
        for w, v, s in GRID:
            if w == ceil:
                continue
            for mode in ("185 A", "120 A"):
                r = model_start_amps(b, mode, w, v, s, ceil)
                if (r["amps"] != unmodified(w, v, s) or r["tou"] != int(math.floor(w + 0.5)) or r["read"] != mode
                        or r["select"] != "Off" or r["resets"] != 1 or r["logged"] != ("IGNORED", mode, w, s, r["amps"])):
                    return False
        return True

    row("[3] select Off or never set: the proven computation amps = clamp(round(watts / volts), 1, pre-lease 230), the TOU power = the request, "
        "the select is not touched and nothing is logged, over a grid of requests, volts and pre-lease values", off_ok)
    row("[3] armed (185 A / 120 A) with the MAXIMUM request: exactly min(value, pre-lease 230) - never above the pre-lease value; the START "
        "read the armed mode; the select is Off afterwards after exactly one set-back; one log says APPLIED; the TOU power is the request",
        armed_max_ok)
    row("[3] armed with ANY OTHER request (500 ... 6400 W, including 3000 W): the probe is ignored, amps is the unmodified watts / volts value "
        "(clamped to the pre-lease value), the select is STILL set back to Off, one log says IGNORED; the TOU power is the request",
        armed_other_ok)
    row("[3] a probe armed with a 3000 W request leaves exactly the unmodified value (round(3000 / 52.4) = 57 A at 52.4 V)",
        lambda: model_start_amps(b, "185 A", 3000.0, 52.4, 200, ceil)["amps"] == 57 == model_start_amps(b, "Off", 3000.0, 52.4, 200, ceil)["amps"])
    row("[3] the same model on the BASE firmware gives the same Off result (the change is a pure addition for Off)",
        lambda: all((lambda x, y: (x["amps"], x["tou"]) == (y["amps"], y["tou"]))(
            model_start_amps(_sim.script_body(base_text, START_ID), "Off", w, v, s), model_start_amps(b, "Off", w, v, s, ceil))
                    for w in (500.0, 3000.0, 8000.0) for v in (48.3, 52.4, 55.1) for s in (40, 120, 185, 250)))

    # ---- [3c] the REAL START and restore, end to end through the simulator ---------------------------------------------------------------
    def lease_ok(mode, pre, want_amps, watts=8000, restore=False):
        r = sim_lease(fw_text, mode, pre, watts=watts, restore=restore)
        armed = mode in ("185 A", "120 A")
        ok = (r["amps"] == want_amps and r["intended"] == want_amps and r["target"] == want_amps
              and r["tou_intended"] == watts and r["tou"] == [watts] * 6 and r["start_writes"] == [232, 230, 268, 256]
              and r["status"] == f"ACTIVE - VERIFIED OK; {want_amps}A grid charge; automatic restore armed"
              and (r["select"] == "Off" and r["set_calls"] == ["Off"] if armed else r["set_calls"] == [] and r["select"] in (None, mode)))
        if restore:
            ok = ok and r["restored_original"] and r["marker_cleared"] and r["restore_writes"] == [232, 256, 268, 230]
        return ok

    row("[3c] REAL START, select unset or Off, 8000 W at 52 V: writes the proven 154 A (never above the pre-lease 200 A); the durable "
        "intended value, the runtime target and the register agree; 256-261 = 8000 W; write order 232, 230, 268, 256; the select is not touched",
        lambda: lease_ok(None, 200, 154) and lease_ok("Off", 200, 154))
    row("[3c] REAL START with 185 A and with 120 A at 8000 W (pre-lease 200 A): writes exactly 185 / 120 to register 230; the durable intended "
        "value, the runtime target and the verified status all say so; the slot powers are still 8000 W; the select is Off afterwards (one set-back)",
        lambda: lease_ok("185 A", 200, 185) and lease_ok("120 A", 200, 120))
    row("[3c] REAL START never writes 230 above its pre-lease value: 185 A with pre-lease 120 A writes 120; 120 A with pre-lease 100 A writes 100",
        lambda: lease_ok("185 A", 120, 120) and lease_ok("120 A", 100, 100))
    row("[3c] REAL START with the probe armed and a 3000 W / 6400 W request: the probe is IGNORED - the unmodified round(watts / 52) is written "
        "(58 / 123 A), the slot powers are the request, and the select is STILL set back to Off",
        lambda: lease_ok("185 A", 200, 58, watts=3000) and lease_ok("120 A", 200, 58, watts=3000) and lease_ok("185 A", 200, 123, watts=6400))
    row("[3c] ONE-SHOT, end to end: START armed at 185 A -> 185 written, select Off, ONE set-back; the restore returns every register; a SECOND "
        "START at 8000 W then writes the unmodified 154 A and makes no further set-back call",
        lambda: (lambda r: r["amps"] == 185 and r["select"] == "Off" and r["set_calls"] == ["Off"] and r["restored_original"]
                 and r["second_amps"] == 154 and r["second_set_calls"] == ["Off"] and r["second_select"] == "Off")(
            sim_lease(fw_text, "185 A", 200, second_start=True)))
    row("[3c] REAL restore after a probe lease (185 A and 120 A): every owned register is ORIGINAL again, the marker is cleared, and the "
        "restore writes in the unchanged order 232, 256-261, 268-279 and register 230 LAST (the same order as without the probe)",
        lambda: lease_ok("185 A", 200, 185, restore=True) and lease_ok("120 A", 200, 120, restore=True)
        and lease_ok(None, 200, 154, restore=True))

    # ---- [4] nothing else reads the select; amps is not recomputed anywhere ---------------------------------------------------------
    outside = fw_text.replace(_select_section(fw_text), "").replace(b, "")
    row("[4] no code or comment outside the select block and the START script names the select id",
        lambda: SELECT_ID not in outside)
    row("[4] in the whole firmware, the select id occurs exactly four times (its id, the START comment, the START read, the START set-back)",
        lambda: fw_text.count(SELECT_ID) == 4 and fw_text.count(f"id({SELECT_ID})") == 2)
    row("[4] watts / volts is computed in exactly one place of the firmware code (comments aside)",
        lambda: len(re.findall(r"/\s*volts\b", _code_only(fw_text))) == 1)
    row("[4] every reg230_intended assignment is amps (START, once) or the runtime target free_power_target_reg230 - never recomputed",
        lambda: sorted(set(re.findall(r"reg230_intended\s*=\s*([^;]+);", _code_only(fw_text)))) == ["amps", "id(free_power_target_reg230)"]
        and len(re.findall(r"reg230_intended\s*=\s*amps;", _code_only(fw_text))) == 1)

    row("[4] no other firmware file, Home Assistant package or dashboard, deployment manifest, frontend or Intelligence file "
        "mentions the probe", lambda: OTHER_FILES_CLEAN[0])

    # ---- [5] the write surface ------------------------------------------------------------------------------------------------------
    if surface:
        got = run_write_surface(fw_text)
        row("[5] tools/analyze_write_surface.py --json succeeds on the change and its output is byte-identical to the base's",
            lambda: got[0] == 0 and base_surface[0] == 0 and got[1] == base_surface[1] and len(got[1]) > 1000)
        ws = json.loads(got[1])["write_surface"] if got[0] == 0 else {}
        wb = json.loads(base_surface[1])["write_surface"]
        row("[5] register 230 has exactly the same writers as at the base, and no register address is new",
            lambda: ws.get("230") == wb.get("230") and bool(wb.get("230")) and set(ws) == set(wb))
    area = yaml.safe_load((ROOT / "tools" / "firmware_areas.yaml").read_text(encoding="utf-8"))
    runs = [r for r in area["runs"] if r.get("first") == SELECT_ID or r.get("last") == SELECT_ID]
    row("[5] the firmware area map carries exactly one run for the select: section select, area free_power, n 1",
        lambda: len(runs) == 1 and runs[0]["section"] == "select" and runs[0]["first"] == runs[0]["last"] == SELECT_ID
        and runs[0]["area"] == "free_power" and runs[0]["n"] == 1)
    return rows


# ===========================================================================
print("[1]-[5] the pins on the real firmware")
# ===========================================================================
BASE_TEXT = _g1.pre_g1p1_firmware(FW_TEXT)
check("pre_g1p1_firmware reproduces the base firmware byte for byte (sha256 = the chain's fcp2 checkpoint) and the change is exactly "
      "its two hunks (round trip)",
      _g1.sha(BASE_TEXT) == _g1.BASE_FW_SHA and _g1.add_g1p1_firmware(BASE_TEXT) == FW_TEXT and len(_g1.EDITS) == 2)
BASE_SURFACE = run_write_surface(BASE_TEXT)
ROWS = evaluate(FW_TEXT, BASE_TEXT, BASE_SURFACE, surface=True)
for name, ok, detail in ROWS:
    check(name, ok, detail)

# ===========================================================================
print("")
print("[6] the chain entry g1p1 and the README note")
# ===========================================================================
E = sc.CHAIN.entry("g1p1")
check("g1p1 is the newest chain entry, after epc4; its chain-pinned edit is only the firmware YAML and its ONE frozen edit is the fbc3 "
      "firmware-tree pin of test_failback_shadow_ha_contract.py (which must read the README without the note)",
      sc.CHAIN.ids()[-1] == "g1p1" and sc.CHAIN.ids()[-2] == "epc4" and set(E.reverts) == {FIRMWARE_REL}
      and set(E.checkpoints) == {FIRMWARE_REL} and set(E.frozen_reverts) == {_g1.SHADOW_CONTRACT_REL} == set(E.frozen_checkpoints)
      and E.frozen_checkpoints[_g1.SHADOW_CONTRACT_REL] == _g1.sha((ROOT / _g1.SHADOW_CONTRACT_REL).read_text(encoding="utf-8"))
      and _g1.pre_g1p1_shadow_contract.edits == ((_g1.SHADOW_CONTRACT_OLD, _g1.SHADOW_CONTRACT_NEW),))
check("g1p1 declares exactly one new select and no other counted change, no op path, no include, no substitution, no banned token",
      dict(E.deltas) == {"selects": 1} and E.op_paths_changed == frozenset() and E.includes_added == () and not E.subst_added
      and not E.subst_changed and not E.subst_removed and E.banned_fw_added == 0 and not E.tags_declared)
check("g1p1's checkpoint is the sha256 of the live firmware, its added files exist and are exactly this suite and its scope module",
      E.checkpoints[FIRMWARE_REL] == sc.sha(FW_TEXT) and E.added_files == _g1.ADDED_FILES
      and all((ROOT / f).is_file() for f in E.added_files)
      and E.added_files == {"registry/tests/_g1p1_scope.py", "registry/tests/test_free_power_g1_probe.py"})
readme = (ROOT / "firmware" / "README.md").read_text(encoding="utf-8")
check("firmware/README.md ends with exactly the declared G1 probe note (the one section g1p1 appends; the older fbc3 firmware-tree pin reads the "
      "README without it), and the note names the select and says: one-off proof tool, RAM only, default Off, never a setting",
      readme.count(_g1.README_NOTE) == 1 and readme.endswith(_g1.README_NOTE) and _g1.pre_g1p1_readme(readme) + _g1.README_NOTE == readme
      and "Free Power G1 Probe Current" in _g1.README_NOTE and "one-off" in _g1.README_NOTE and "RAM only" in _g1.README_NOTE
      and "starts at Off" in _g1.README_NOTE and "never a setting" in _g1.README_NOTE
      and "ONE-SHOT" in _g1.README_NOTE and "sets it back to Off" in _g1.README_NOTE and "maximum request" in _g1.README_NOTE)

# ===========================================================================
print("")
print("[7] mutation: each mutant of the real text must be killed")
# ===========================================================================
INNER_CLAMP = "                        if (amps > id(free_power_snapshot_reg230)) amps = id(free_power_snapshot_reg230);\n"
IND = "                        "   # the probe block's statement indent


def _start_range(t: str):
    body0 = _sim.script_body(t, START_ID)
    i = t.index(body0)
    return i, i + len(body0)


def _in_start(t: str, old: str, new: str, count: int = 1) -> str:
    i, j = _start_range(t)
    assert t[i:j].count(old) >= 1, old[:60]
    return t[:i] + t[i:j].replace(old, new, count) + t[j:]


def m_drop_final_clamp(t):
    assert t.count(INNER_CLAMP) == 1
    return t.replace(INNER_CLAMP, "")


def m_read_after_persistence(t):
    i, j = _start_range(t)
    b0 = t[i:j]
    k0 = b0.index("                      // G1 probe (see the select")
    k1 = b0.index("                      // 2026-09-23 hardening (TOU Power ownership): the")
    block = b0[k0:k1]
    b1 = b0[:k0] + b0[k1:]
    at = b1.index("                      if (data_committed && marker_committed) {")
    return t[:i] + b1[:at] + block + b1[at:] + t[j:]


def m_probe_changes_tou_power(t):
    return _in_start(t, TOU_LINE, "uint16_t tou_power_w = (uint16_t) lroundf(amps * volts);")


def m_probe_changes_watts(t):
    return _in_start(t, ASSIGN_STMT, "if (g1_applies) { amps = g1_185 ? 185 : 120; watts = amps * volts; }")


def m_restore_value_true(t):
    return t.replace("    id: free_power_g1_amps_mode\n    optimistic: true\n",
                     "    id: free_power_g1_amps_mode\n    optimistic: true\n    restore_value: true\n", 1)


def m_second_reader(t):
    old = 'id(dump_status).publish_state("REJECTED - plausible live battery voltage required");'   # a Dump to Grid lambda, outside START
    assert t.count(old) == 1
    return t.replace(old, f"if (id({SELECT_ID}).current_option() != \"Off\") return; " + old, 1)


def m_extra_option(t):
    return t.replace('      - "120 A"\n    initial_option: "Off"', '      - "120 A"\n      - "150 A"\n    initial_option: "Off"', 1)


def m_initial_armed(t):
    return t.replace('    initial_option: "Off"\n    icon: "mdi:current-ac"', '    initial_option: "185 A"\n    icon: "mdi:current-ac"', 1)


def m_intended_hardcoded(t):
    return _in_start(t, "data.reg230_intended = amps;", "data.reg230_intended = 185;")


def m_value_above_limit(t):
    return _in_start(t, "g1_185 ? 185 : 120", "g1_185 ? 195 : 120")


def m_select_with_action(t):
    return t.replace('    initial_option: "Off"\n    icon: "mdi:current-ac"',
                     '    initial_option: "Off"\n    on_value:\n      then:\n        - lambda: |-\n          id(free_power_status).publish_state(x);\n'
                     '    icon: "mdi:current-ac"', 1)


def m_write_surface(t):
    old = ("                                  start_address: 230\n                                  values: !lambda |-\n"
           "                                    return std::vector<uint16_t>{id(free_power_target_reg230)};")
    assert t.count(old) == 1
    return t.replace(old, old.replace("start_address: 230", "start_address: 231"))


def m_no_reset(t):
    return _in_start(t, IND + RESET_STMT + "\n", "")


def m_reset_before_read(t):
    t = _in_start(t, IND + RESET_STMT + "\n", "")
    return _in_start(t, IND + READ_STMT + "\n", IND + f'id({SELECT_ID}).make_call().set_option("Off").perform();\n' + IND + READ_STMT + "\n")


def m_override_any_watts(t):
    return _in_start(t, APPLIES_STMT, "const bool g1_applies = g1_armed;")


def m_reset_only_when_applied(t):
    return _in_start(t, RESET_STMT, RESET_STMT.replace("if (g1_armed)", "if (g1_applies)"))


def m_no_log(t):
    return _in_start(t, IND + LOG_STMT + "\n", "")


def m_log_always(t):
    return _in_start(t, LOG_STMT, LOG_STMT.replace("if (g1_armed) ", "", 1))


MUTANTS = (
    ("drop the final clamp inside the probe block", m_drop_final_clamp, False),
    ("read the select after the durable record is committed", m_read_after_persistence, False),
    ("let the probe change tou_power_w (computed from amps)", m_probe_changes_tou_power, False),
    ("let the probe change the requested watts (and so the TOU overlay)", m_probe_changes_watts, False),
    ("make the select restore_value true", m_restore_value_true, False),
    ("a second reader of the select in another lambda", m_second_reader, False),
    ("a fourth option 150 A", m_extra_option, False),
    ("the select starts at 185 A instead of Off", m_initial_armed, False),
    ("the durable intended value is a hard-coded 185", m_intended_hardcoded, False),
    ("the 185 A option is really 195 A (above the proven limit, no longer min with the pre-lease value)", m_value_above_limit, False),
    ("the select gets an action of its own", m_select_with_action, False),
    ("the START 230 write goes to register 231 (write surface changes)", m_write_surface, True),
    ("ONE-SHOT broken: no set-back to Off at all", m_no_reset, False),
    ("ONE-SHOT broken: the set-back happens BEFORE the select is read", m_reset_before_read, False),
    ("the override applies at ANY request, not only the maximum one", m_override_any_watts, False),
    ("the set-back is removed in the ignored branch (reset only when the override applies)", m_reset_only_when_applied, False),
    ("the evidence log is removed", m_no_log, False),
    ("the evidence log fires even when the probe is Off", m_log_always, False),
)
check("the mutation list has eighteen mutants", len(MUTANTS) == 18)
check("the mutation harness is sound: every pin passes on the unmutated text", all(ok for _, ok, _ in ROWS) and len(ROWS) >= 25)
GOOD_PINS = {n for n, ok, _ in ROWS if ok}   # only a pin that passes on the real text can kill a mutant
for label, fn, surf in MUTANTS:
    try:
        mutated = fn(FW_TEXT)
        assert mutated != FW_TEXT, "the mutation changed nothing"
        rows = evaluate(mutated, BASE_TEXT, BASE_SURFACE, surface=surf)
        killed = [n for n, ok, _ in rows if not ok and n in GOOD_PINS]
        check(f"mutant killed: {label}", bool(killed), "SURVIVED: every pin still passes")
        if killed:
            print(f"        killed by {len(killed)} pin(s), first: {killed[0][:96]}")
    except AssertionError as exc:
        check(f"mutant killed: {label}", False, f"the mutation could not be applied: {exc}")

print("")
if FAILURES:
    print(f"{len(FAILURES)} FAILED:")
    for f in FAILURES:
        print(f"  - {f}")
    sys.exit(1)
print("All G1 probe checks passed.")
print("These pin the source of the probe select and the START amps computation; they prove nothing about the inverter.")
