"""run_mutations.py: does a check of the lane-H2 suites FAIL when the package is wrong? (Windows side, standard library only.)

A test that cannot fail does not count. For each mutation a COPY of the exported source is changed by one text replacement (the original string must occur exactly once), an
instance is built from the copy, the named suite section is run, and the checks that must fail are looked up in its JSON result. A mutation is KILLED when every named check fails;
SURVIVED when one holds (the check is too weak: fix the check, not the mutation). The copy is the only thing changed; the repository, the pinned commit and the seeds are untouched.

  PY tools/ha_iso/scenarios/run_mutations.py --src rev:<repo>@<commit> --label L --out DIR [--only M1,M2] [--list]
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
ISO = HERE.parent / "iso.py"

# id, file under home-assistant/packages, old, new, suite, --only sections, --cases, the checks that must fail
MUTATIONS = [
    # 21 Dec 2026: the 11 kW rule is a WARN raised by a direct call in its automation; the text of that call occurs once with the source line after it (the sensor attribute carries the same text, so the anchor includes the next line)
    ("M1_wording", "ecco_alerts.yaml", 'a warning only. If you can, switch off a large load."\n          source: binary_sensor.ecco_alert_h1_import_high', 'a warning only. If you can, switch off all loads."\n          source: binary_sensor.ecco_alert_h1_import_high', "alerts", "cat", "import_high", ["cat.import_high.text"]),
    ("M2_threshold", "ecco_alerts.yaml", "> 11000", "> 11300", "alerts", "cat", "import_high", ["cat.import_high.raise"]),
    ("M3_family", "ecco_alert_scripts.yaml", "{%- if short in ['SUPERVISOR_LOST', 'BRIDGE_LOST'] -%}deadman", "{%- if short in ['SUPERVISOR_LOST'] -%}deadman", "alerts", "raise", "", ["raise.family.ALR_BRIDGE_LOST"]),
    ("M4_replay", "ecco_alerts.yaml", "j.run_id == p_run and j.seq > p_seq", "j.run_id == p_run and j.seq >= p_seq", "alerts", "webhook", "", ["wh.replay"]),
    ("M5_nolatch", "ecco_alerts.yaml", "and is_state('binary_sensor.ecco_clock_dongle_ecco_recovery_required', 'on') }}", "}}", "alerts", "cat", "f4_fired", ["cat.f4_fired.miss5", "cat.f4_fired.miss6"]),
    ("M6_repeat", "ecco_alert_scripts.yaml", "                seconds: 30", "                seconds: 60", "alerts", "esc", "", ["esc.repeat"]),
    ("M7_confirm", "ecco_reserve_control.yaml", "not (cf is boolean and cf)", "false", "scripts", "reserve", "", ["res.table06"]),
    # round 2 (lane H2, final head 419a49e)
    ("M8_replace_phrase", "ecco_fallback_profile_actions.yaml", 'confirmation: "SAVE {{ rid }} REPLACE CORRUPT"', 'confirmation: "SAVE {{ rid }}"', "scripts", "fallback", "", ["fb.corrupt.replace"]),
    ("M9_high_water_reset", "ecco_fallback_status.yaml", "{%- if trigger.id == 'reset' -%}{{ cur }}", "{%- if trigger.id == 'reset' -%}{{ [prev, cur] | max }}", "scripts", "fallback", "", ["fb.hw.reset"]),
]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src")
    ap.add_argument("--label", default="mut")
    ap.add_argument("--out", default="")
    ap.add_argument("--only", default="")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--seed", default="permissive_cfe3643")
    a = ap.parse_args(argv)
    if a.list:
        for m in MUTATIONS:
            print(m[0], m[1], "->", m[4], m[5], m[6] or "-", "must fail:", ",".join(m[7]))
        return 0
    if not a.src or not a.out:
        return 2
    import iso as driver

    lane, ports = os.environ.get("ECCO_ISO_LANE", "h2"), os.environ.get("ECCO_ISO_PORTS", "18135,18136")
    os.environ["ECCO_ISO_LANE"], os.environ["ECCO_ISO_PORTS"] = lane, ports
    port = ports.split(",")[0]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    root, _info = driver.export_commit(a.src[4:])
    scratch = Path(os.environ.get("ECCO_ISO_SCRATCH", "C:/ECCO/workstreams/_tmp/iso/h2"))
    chosen = [m for m in MUTATIONS if not a.only or m[0] in a.only.split(",")]
    rows = []
    for mid, fn, old, new, suite, sections, cases, must in chosen:
        dst = scratch / f"mut_{mid}"
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(root, dst)
        f = dst / "home-assistant" / "packages" / fn
        t = f.read_text(encoding="utf-8")
        if t.count(old) != 1:
            rows.append((mid, "NOT RUN", f"the anchor occurs {t.count(old)} times in {fn}"))
            continue
        f.write_text(t.replace(old, new), encoding="utf-8", newline="")
        name = f"m_{mid}"[:28]
        base = [sys.executable, "-I", "-B", "-X", "utf8", str(ISO)]
        b = subprocess.run([*base, "build", "--name", name, "--port", port, "--src", str(dst).replace("\\", "/"), "--sim", "--stubs", "--sim-option", "time_pub_s=15", "--seed", a.seed, "--dashboards"], capture_output=True, text=True)
        if b.returncode:
            rows.append((mid, "NOT RUN", "build failed: " + (b.stdout + b.stderr)[-150:]))
            continue
        try:
            s = subprocess.run([*base, "start", "--name", name, "--clock", "2026-12-15T02:30:00+00:00"], capture_output=True, text=True)
            if '"running": true' not in s.stdout:
                rows.append((mid, "NOT RUN", "start failed"))
                continue
            cmd = [*base, "scenario", "run", suite, "--name", name, "--out", str(out).replace("\\", "/"), "--label", f"{a.label}_{mid}", "--only", sections]
            if cases:
                cmd += ["--cases", cases]
            subprocess.run(cmd, capture_output=True, text=True)
            j = out / f"{suite}_{a.label}_{mid}.json"
            d = json.loads(j.read_text(encoding="utf-8"))
            failed = {c["id"] for c in d["checks"] if not c["ok"]}
            held = [c for c in must if c not in failed]
            rows.append((mid, "KILLED" if not held else "SURVIVED", f"must fail {must}; failed: {sorted(failed)[:6]}; still held: {held}"))
        finally:
            subprocess.run([*base, "stop", "--name", name], capture_output=True, text=True)
    lines = [f"# mutations {a.label}", "", "| mutation | verdict | detail |", "|---|---|---|"] + [f"| {m} | {v} | {d} |" for m, v, d in rows]
    (out / f"MUTATIONS_{a.label}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0 if all(v == "KILLED" for _m, v, _d in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
