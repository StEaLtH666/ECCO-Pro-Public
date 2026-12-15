"""ecco_iso command line (runs inside the ecco-l3 distribution with the shared venv's Python).

Normally called through the Windows driver tools/ha_iso/iso.py. See tools/ha_iso/README.md for the full command list.

  build     --src DIR --name N --port P [--sim] [--scenario S] [--dashboards] [--custom X] [--exclude G] [--include G] [--extra-yaml F]
  start     --name N [--clock ISO] [--no-wait]       stop --name N        restart --name N       status --name N
  states    --name N [--prefix P]                    registry --name N    logs --name N [--boot K] [--level WARNING]
  call      --name N DOMAIN SERVICE [JSON]           template --name N TEXT    ws --name N JSON    webhook-id --name N
  report-load   --name N --out DIR --label L [--restart] [--src-info JSON]
  validate-merge --name N --out DIR --label L [--dashboards-from DIR]
  inventory --name N --src DIR --out DIR --label L
  guarded   --name N --out DIR --label L [--only-script free_power|dump|gentle]... [--limit K]   (the guarded start scripts under unavailable / unknown inputs)
  snapshot-state --name N --label L                                                         (stopped instance: save its restore state as a seed; build --seed L)
  dashboards --name N                                                                        (read the hosted dashboards back: views, cards, entities named and missing)
  profile   --name N --profile permissive_attended|permissive_unattended [--wait-s 900]    (owner-side helpers so that the gates open)
  failopen  --name N --out DIR --label L [--condition C]... [--limit K] [--only ID]...      (the fail-open matrix from a permissive baseline)
  probe     --name N --out DIR --label L [--only KEY]... [--condition C]... [--output ID]...     (gates and readiness words 3, 10, 30 and 65 s after one dongle entity went away)
  check-sim --src DIR [--out DIR --label L]                                                  (does the simulator's port basis match the firmware of the source? exit 3 when it does not)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import build, paths, proc
from .client import Ha


def _ha(a) -> Ha:
    cfg = paths.config_dir(a.lane, a.name)
    port = json.loads((paths.run_dir(a.lane, a.name) / "manifest.json").read_text())["port"]
    return Ha(cfg, port)


def _pp(x):
    print(json.dumps(x, indent=1, default=str))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="ecco_iso")
    ap.add_argument("cmd")
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--lane", default=paths.DEFAULT_LANE)
    ap.add_argument("--name", default="inst")
    ap.add_argument("--src")
    ap.add_argument("--port", type=int, default=18131)
    ap.add_argument("--include", action="append")
    ap.add_argument("--exclude", action="append")
    ap.add_argument("--sim", action="store_true")
    ap.add_argument("--scenario", default="normal_night")
    ap.add_argument("--sim-option", action="append", default=[], help="key=json-value for the ecco_dongle_sim: block")
    ap.add_argument("--dashboards", action="store_true")
    ap.add_argument("--www", action="append", default=[], help="SRC[::NAME]: copy a folder to <config>/www/NAME (served as /local/NAME/): built card bundles")
    ap.add_argument("--resource", action="append", default=[], help="register a lovelace module resource URL (e.g. /local/ecco/ecco-flow-3d-card.js)")
    ap.add_argument("--tz", default="UTC", help="the instance's time zone (the simulator's local-time texts follow it)")
    ap.add_argument("--stubs", action="store_true", help="install ecco_ext_stubs (tariff, forecasts, weather) and the sun integration")
    ap.add_argument("--stubs-profile", default="winter_night")
    ap.add_argument("--netns", action="store_true", help="the offline-namespace start (ha_offline_start.sh): this is the default")
    ap.add_argument("--no-netns", action="store_true", help="start with the Python-level isolation guard only (the weaker route)")
    ap.add_argument("--custom", action="append", default=[])
    ap.add_argument("--custom-kit", action="append", default=[], help="a kit root holding custom_components/<name> (tools/build_ha_integration.py output)")
    ap.add_argument("--extra-yaml", default="")
    ap.add_argument("--registry-dir", default="")
    ap.add_argument("--clock", default="")
    ap.add_argument("--no-wait", action="store_true")
    ap.add_argument("--boot", type=int)
    ap.add_argument("--level", default="WARNING")
    ap.add_argument("--prefix", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--label", default="")
    ap.add_argument("--restart", action="store_true")
    ap.add_argument("--src-info", default="{}")
    ap.add_argument("--dashboards-from", default="")
    ap.add_argument("--pythonpath", default="")
    ap.add_argument("--refs", default="")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--global", dest="glob", action="store_true", help="matrix: the whole dongle at once per condition, read after 75 s")
    ap.add_argument("--condition", action="append", default=[])
    ap.add_argument("--profile", default="permissive_attended")
    ap.add_argument("--seed", default="", help="build: start from a saved restore-state (see snapshot-state); snapshot-state --label NAME")
    ap.add_argument("--restrictive", action="append", default=[], help="failopen: run the restrictive half from this scenario (repeat for several)")
    ap.add_argument("--deep", action="store_true", help="selftest-sim: also run the behaviour self-test (about 3 minutes)")
    ap.add_argument("--wait-s", type=float, default=900.0)
    ap.add_argument("--only-script", action="append", default=[], help="guarded: free_power, dump, gentle (default all)")
    ap.add_argument("--only", action="append", default=[], help="failopen: limit to these dongle entity ids; probe: these dongle entity keys")
    ap.add_argument("--output", action="append", default=[], help="probe: the output entity ids to read (default: the readiness, schedule gate and start gate set)")
    a = ap.parse_args(argv)

    if a.cmd == "build":
        if not a.src:
            raise SystemExit("--src is required")
        simopts = {}
        for kv in a.sim_option:
            k, v = kv.split("=", 1)
            simopts[k] = json.loads(v)
        o = build.BuildOptions(src=a.src, lane=a.lane, name=a.name, port=a.port, sim=a.sim, sim_scenario=a.scenario, sim_options=simopts,
                               dashboards=a.dashboards, custom=a.custom, custom_kits=a.custom_kit, extra_yaml=a.extra_yaml, clock=a.clock,
                               registry_dir=a.registry_dir, src_info=json.loads(a.src_info), time_zone=a.tz, www=a.www, resources=a.resource, stubs=a.stubs, stubs_profile=a.stubs_profile,
                               netns=not a.no_netns, seed=a.seed)
        if a.include:
            o.include = a.include
        if a.exclude:
            o.exclude = list(build.DEFAULT_EXCLUDE) + a.exclude
        _pp(build.build_config(o))
    elif a.cmd == "sync-sim":
        if proc.alive(a.lane, a.name):
            raise SystemExit("stop the instance first (Python keeps the old simulator modules)")
        man = json.loads((paths.run_dir(a.lane, a.name) / "manifest.json").read_text())
        build.install_sim(paths.config_dir(a.lane, a.name), Path(man["src"]), a.registry_dir)
        if man.get("stubs"):
            build.install_stubs(paths.config_dir(a.lane, a.name))
        print("simulator reinstalled")
    elif a.cmd == "start":
        _pp(proc.start(a.lane, a.name, clock=a.clock, extra_pythonpath=a.pythonpath, wait=not a.no_wait))
    elif a.cmd == "stop":
        _pp(proc.stop(a.lane, a.name))
    elif a.cmd == "restart":
        _pp(proc.restart(a.lane, a.name, clock=a.clock, extra_pythonpath=a.pythonpath))
    elif a.cmd == "status":
        pid = proc.read_pid(a.lane, a.name)
        ha = _ha(a)
        _pp({"pid": pid, "alive": proc.alive(a.lane, a.name), "http_up": ha.up()})
    elif a.cmd == "states":
        for s in sorted(_ha(a).states(), key=lambda x: x["entity_id"]):
            if s["entity_id"].startswith(a.prefix):
                print(s["entity_id"], "=", str(s["state"])[:80])
    elif a.cmd == "registry":
        for r in sorted(_ha(a).entity_registry(), key=lambda x: x["entity_id"]):
            print(r["entity_id"], r.get("platform"), r.get("device_class") or r.get("original_device_class") or "-", r.get("disabled_by") or "")
    elif a.cmd == "logs":
        from . import logs, report

        text = report._boot_log_text(a.lane, a.name, a.boot)
        for r in logs.parse_log(text):
            if logs.LEVELS.index(r["level"]) >= logs.LEVELS.index(a.level):
                print(r["ts"], r["level"], r["logger"], logs.classify(r), r["msg"][:300])
    elif a.cmd == "call":
        dom, svc = a.rest[0], a.rest[1]
        data = json.loads(a.rest[2]) if len(a.rest) > 2 else {}
        _pp(_ha(a).call(dom, svc, data))
    elif a.cmd == "template":
        print(_ha(a).template(a.rest[0]))
    elif a.cmd == "ws":
        _pp(_ha(a).ws(json.loads(a.rest[0])))
    elif a.cmd == "webhook-id":
        # prints the TEST webhook id of the instance (a test secret of the isolated instance, never a live value)
        for ln in (paths.config_dir(a.lane, a.name) / "secrets.yaml").read_text().splitlines():
            if ln.startswith("ecco_alert_webhook_id"):
                print(ln.split(":", 1)[1].strip())
    elif a.cmd == "report-load":
        from . import report

        ha = _ha(a)
        d = report.collect_load(ha, a.lane, a.name, a.boot)
        rs = None
        if a.restart:
            rs = report.restart_probe(a.lane, a.name, ha.port, clock=a.clock, extra_pythonpath=a.pythonpath)
            if rs.get("restarted_ok"):
                d2 = report.collect_load(Ha(paths.config_dir(a.lane, a.name), ha.port), a.lane, a.name, None)
                rs["second_boot_log_counts"] = d2["log_counts"]
                first = {(e["level"], e["rule"], e["msg"][:120]) for e in d["log_distinct"]}
                rs["new_in_second_boot"] = [e for e in d2["log_distinct"] if (e["level"], e["rule"], e["msg"][:120]) not in first][:30]
        print("\n".join(report.write_report(d, a.out, a.label, rs)))
    elif a.cmd == "validate-merge":
        from . import merge_validator

        extra = []
        if a.dashboards_from:
            extra = sorted(str(p) for p in Path(a.dashboards_from).glob("*.yaml"))
        scratch = paths.instance_dir(a.lane, a.name) / "validate"
        paths.assert_writable(scratch, a.lane)
        merge_validator.make_scratch(paths.config_dir(a.lane, a.name), scratch)
        rep = merge_validator.run(scratch, extra)
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / f"MERGE_{a.label}.json").write_text(json.dumps(rep, indent=1, default=str), encoding="utf-8")
        print(str(out / f"MERGE_{a.label}.json"))
    elif a.cmd == "matrix":
        # matrix --name N --out DIR --label L [--scenario S] [--limit N] [--condition C]...
        from . import matrix

        ha = _ha(a)
        man = json.loads((paths.run_dir(a.lane, a.name) / "manifest.json").read_text())
        if a.glob:
            rep = matrix.run_global(a.lane, a.name, ha.port, scenario=a.scenario, conditions=tuple(a.condition) or ("unavailable", "unknown", "stale"))
            out = Path(a.out)
            out.mkdir(parents=True, exist_ok=True)
            (out / f"MATRIX_GLOBAL_{a.label}.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
            (out / f"MATRIX_GLOBAL_{a.label}.md").write_text(matrix.render_global(rep, a.label), encoding="utf-8")
            print("global matrix written")
            return 0
        rep = matrix.run_matrix(a.lane, a.name, ha.port, paths.config_dir(a.lane, a.name) / "packages", scenario=a.scenario,
                                limit=a.limit, conditions=tuple(a.condition) or ("unavailable", "unknown", "stale"), only=a.only or None)
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / f"MATRIX_{a.label}.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
        (out / f"MATRIX_{a.label}.md").write_text(matrix.render(rep, a.label), encoding="utf-8")
        print(len(rep["findings"]), "findings;", rep["elapsed_s"], "s")
    elif a.cmd == "guarded":
        from . import guarded

        ha = _ha(a)
        rep = guarded.run(a.lane, a.name, ha.port, paths.config_dir(a.lane, a.name) / "packages", a.only_script or ["free_power", "dump", "gentle"], limit=a.limit,
                          conditions=tuple(a.condition) or ("unavailable", "unknown"), only=a.only or None)
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / f"GUARDED_{a.label}.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
        (out / f"GUARDED_{a.label}.md").write_text(guarded.render(rep, a.label), encoding="utf-8")
        print(len(rep["findings"]), "findings")
    elif a.cmd == "snapshot-state":
        # the restore state of a STOPPED instance (helpers, restored binary sensors with their delay_on state) saved as a seed: a later build --seed starts permissive at once
        if proc.alive(a.lane, a.name):
            raise SystemExit("stop the instance first: Home Assistant writes the restore state on a graceful stop")
        stor = paths.config_dir(a.lane, a.name) / ".storage"
        src = stor / "core.restore_state"
        if not src.is_file():
            raise SystemExit("no restore state in that instance")
        dst = paths.lane_dir(a.lane) / "seeds" / (a.label or a.name)
        paths.assert_writable(dst, a.lane)
        dst.mkdir(parents=True, exist_ok=True)
        import shutil

        shutil.copyfile(src, dst / "core.restore_state")
        # Home Assistant 2026.12 keys a restored state by the ENTITY REGISTRY ID: the registry entries of the YAML-defined entities (helpers, template entities: no config entry)
        # must travel with the restore state, or a new configuration restores nothing. Entries that belong to a config entry (the simulator's, the stubs') are left out.
        reg = json.loads((stor / "core.entity_registry").read_text(encoding="utf-8"))
        keep = [e for e in reg["data"]["entities"] if not e.get("config_entry_id")]
        reg["data"]["entities"], reg["data"]["deleted_entities"] = keep, []
        (dst / "core.entity_registry").write_text(json.dumps(reg), encoding="utf-8")
        man = json.loads((paths.run_dir(a.lane, a.name) / "manifest.json").read_text())
        (dst / "source.json").write_text(json.dumps({"from_instance": a.name, "packages_digest_sha256": man.get("packages_digest_sha256"), "src_info": man.get("src_info"),
                                                     "packages": len(man.get("packages") or [])}, indent=1), encoding="utf-8")        # provenance: build --seed compares it with the new source
        _pp({"seed": a.label or a.name, "restore_state_bytes": (dst / "core.restore_state").stat().st_size, "registry_entries_kept": len(keep),
             "made_from": (man.get("src_info") or {}).get("commit")})
    elif a.cmd == "dashboards":
        from . import dashboards

        _pp(dashboards.readback(_ha(a)))
    elif a.cmd == "profile":
        from . import profiles

        _pp(profiles.apply(_ha(a), a.profile, wait_s=a.wait_s))
    elif a.cmd == "failopen":
        from . import failopen

        ha = _ha(a)
        if a.restrictive:
            rep = failopen.run_restrictive(a.lane, a.name, ha.port, paths.config_dir(a.lane, a.name) / "packages", a.restrictive, limit=a.limit,
                                           conditions=tuple(a.condition) or ("unavailable", "unknown"))
            out = Path(a.out)
            out.mkdir(parents=True, exist_ok=True)
            (out / f"FAILOPEN_RESTRICTIVE_{a.label}.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
            (out / f"FAILOPEN_RESTRICTIVE_{a.label}.md").write_text(failopen.render_restrictive(rep, a.label), encoding="utf-8")
            print(len(rep["findings"]), "TO_OK readings;", rep["elapsed_s"], "s")
            return 0
        rep = failopen.run_failopen(a.lane, a.name, ha.port, paths.config_dir(a.lane, a.name) / "packages", scenario=a.scenario, limit=a.limit,
                                    conditions=tuple(a.condition) or ("unavailable", "unknown"), only=a.only or None)
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / f"FAILOPEN_{a.label}.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
        (out / f"FAILOPEN_{a.label}.md").write_text(failopen.render(rep, a.label), encoding="utf-8")
        print(len(rep["findings"]), "candidates;", rep["elapsed_s"], "s")
    elif a.cmd == "selftest-sim":
        from . import selftest_sim

        r = selftest_sim.selftest(_ha(a), str(paths.SIM_SRC / "entities.json"))
        if a.deep:
            r += selftest_sim.selftest_deep(_ha(a))
        print("SELFTEST", "PASS" if all(x[0] for x in r) else "FAIL", f"{sum(1 for x in r if x[0])}/{len(r)}")
        return 0 if all(x[0] for x in r) else 1
    elif a.cmd == "probe":
        # probe --name N --out DIR --label L [--only KEY]... [--condition C]... [--output ENTITY_ID]...: what gates and readiness words read 3, 10, 30 and 65 s after ONE dongle entity went away
        from . import probe

        ha = _ha(a)
        rep = probe.run(a.lane, a.name, ha.port, keys=a.only or None, conditions=tuple(a.condition) or ("unavailable", "unknown"), outputs=a.output or None)
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / f"PROBE_{a.label}.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
        (out / f"PROBE_{a.label}.md").write_text(probe.render(rep, a.label), encoding="utf-8")
        print(len(rep["rows"]), "probes;", rep["elapsed_s"], "s")
    elif a.cmd == "check-sim":
        # check-sim --src DIR [--out DIR --label L]: does the simulator's port basis match the firmware of the source? (no instance needed)
        from . import simcheck

        if not a.src:
            raise SystemExit("--src is required")
        rep = simcheck.run(Path(a.src))
        text = simcheck.render(rep, a.label or a.src)
        if a.out:
            out = Path(a.out)
            out.mkdir(parents=True, exist_ok=True)
            (out / f"SIMCHECK_{a.label or 'src'}.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
            (out / f"SIMCHECK_{a.label or 'src'}.md").write_text(text, encoding="utf-8")
        print(text)
        return 0 if rep["port_basis_current"] else 3
    elif a.cmd == "gen-entities":
        # gen-entities --src <root holding firmware/> --out <entities.json> [--refs <ids file>]
        import gen_dongle_entities as g

        fw = str(Path(a.src) / "firmware" / "ecco_clock_dongle_stage3_4_free_power.yaml")
        return g.main(fw, a.out, a.refs or None)
    elif a.cmd == "inventory":
        from . import inventory

        print(inventory.run(a))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
