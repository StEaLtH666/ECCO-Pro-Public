"""Config builder for an isolated instance (runs inside the ecco-l3 distribution).

build_config(BuildOptions(...)) writes <lane>/<name>/config/ from a package SOURCE: any directory that holds home-assistant/packages
(a worktree, or a commit tree the Windows driver exported). It never reads or writes anything outside the lane directory except the
(read-only) source.

Isolation rules baked in (the brief of 14 Dec 2026):
  * http binds 127.0.0.1 on the lane's own port; no default_config (no discovery, cloud, analytics, bluetooth, usb);
  * packages that would reach a real host are left out: DEFAULT_EXCLUDE (the InfluxDB outlook package queries a database host);
  * every `!secret name` of the packages gets a random TEST value (secrets.yaml of the instance only, never a site value);
  * the dongle simulator (ecco_dongle_sim) is the only 'device'; the Companion app is replaced by a notify capture.
"""
from __future__ import annotations

import fnmatch
import hashlib
import json
import re
import secrets as _secrets
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import paths

DEFAULT_EXCLUDE = ["ecco_battery_outlook_influx.yaml"]
SECRET_RE = re.compile(r"!secret\s+([A-Za-z0-9_]+)")


@dataclass
class BuildOptions:
    src: str                                   # directory holding home-assistant/packages (and optionally dashboards, custom_components)
    lane: str = paths.DEFAULT_LANE
    name: str = "inst"
    port: int = 18131
    include: list[str] = field(default_factory=lambda: ["*.yaml"])
    exclude: list[str] = field(default_factory=lambda: list(DEFAULT_EXCLUDE))
    sim: bool = False                          # install the dongle simulator + notify capture
    sim_scenario: str = "normal_night"         # scenario the simulator starts in
    sim_options: dict = field(default_factory=dict)  # extra keys of the ecco_dongle_sim: block (e.g. {"autorun": False})
    dashboards: bool = False                   # copy home-assistant/dashboards to <config>/ecco/dashboards and register the product ones
    custom: list[str] = field(default_factory=list)  # custom_components of the source to copy (e.g. ["ecco_intelligence"])
    custom_kits: list[str] = field(default_factory=list)  # kit roots (a folder holding custom_components/<name>), e.g. the output of tools/build_ha_integration.py
    extra_yaml: str = ""                       # appended verbatim to configuration.yaml (a file path or text starting with a newline)
    clock: str = ""                            # ISO time for run_hass --clock; recorded in the manifest, used at start
    registry_dir: str = ""                     # source dir of registry/*.py models for the simulator (default: <src>/registry)
    seed: str = ""                             # a saved restore-state (profiles.snapshot) copied into <config>/.storage before the first start
    www: list[str] = field(default_factory=list)       # "SRC[:NAME]": a folder copied to <config>/www/<NAME> (served as /local/<NAME>/): built card bundles, never committed
    resources: list[str] = field(default_factory=list)  # lovelace module resource URLs to register (YAML resource mode), e.g. /local/ecco/ecco-flow-3d-card.js
    time_zone: str = "UTC"                     # the instance's zone; the simulator's local-time texts follow it
    stubs: bool = False                        # install ecco_ext_stubs (tariff, forecasts, weather) and the sun integration
    stubs_profile: str = "winter_night"
    netns: bool = True                         # the offline-namespace start (the kernel-level isolation route, ha_offline_start.sh) is the DEFAULT; False = the Python-level guard only
    recorder_commit_s: int = 1
    src_info: dict = field(default_factory=dict)  # provenance of the source (commit sha, repo), recorded in the manifest


def _digest(files: list[Path]) -> str:
    h = hashlib.sha256()
    for f in sorted(files, key=lambda p: p.name):
        h.update(f.name.encode())
        h.update(b"\0")
        h.update(f.read_bytes())
        h.update(b"\0")
    return h.hexdigest()


def select_packages(src: Path, include: list[str], exclude: list[str]) -> list[Path]:
    pk = src / "home-assistant" / "packages"
    if not pk.is_dir():
        raise SystemExit(f"no home-assistant/packages under {src}")
    out = []
    for f in sorted(pk.glob("*.yaml")):
        if not any(fnmatch.fnmatch(f.name, pat) for pat in include):
            continue
        if any(fnmatch.fnmatch(f.name, pat) for pat in exclude):
            continue
        out.append(f)
    return out


PRODUCT_DASHBOARDS = {
    "ecco-production": ("ecco_production.yaml", "ECCO Production", "mdi:home-lightning-bolt", False),
    "ecco-geek": ("ecco_geek.yaml", "ECCO Geek", "mdi:chip", True),
}


def _config_text(o: BuildOptions, cfg: Path, dash_present: list[str]) -> str:
    lines = [
        "# ISOLATED TEST INSTANCE (synthetic data, not a live system). Loopback only. Built by tools/ha_iso (lane H1).",
        "homeassistant:",
        f"  name: ECCO isolated test ({o.lane}/{o.name})",
        "  unit_system: metric",
        f"  time_zone: {o.time_zone}",
        "  currency: GBP",
        "  country: GB",
        "  packages: !include_dir_named packages",
        "http:",
        "  server_host: 127.0.0.1",
        f"  server_port: {o.port}",
        "api:",
        "websocket_api:",
        "frontend:",
        "config:",
        "history:",
        "logbook:",
        "recorder:",
        f"  db_url: sqlite:///{cfg}/home-assistant_v2.db",
        f"  commit_interval: {o.recorder_commit_s}",
        "system_log:",
        "  fire_event: true",
        "persistent_notification:",
        "webhook:",
        "script:",
        "automation:",
        "logger:",
        "  default: info",
    ]
    if dash_present:
        lines.append("lovelace:")
        if o.resources:
            lines.append("  resources:")
            for u in o.resources:
                lines += [f"    - url: {u}", "      type: module"]
        lines.append("  dashboards:")
        for slug in dash_present:
            fn, title, icon, admin = PRODUCT_DASHBOARDS[slug]
            lines += [
                f"    {slug}:",
                "      mode: yaml",
                f"      title: \"{title}\"",
                f"      icon: {icon}",
                "      show_in_sidebar: true",
                f"      require_admin: {'true' if admin else 'false'}",
                f"      filename: \"ecco/dashboards/{fn}\"",
            ]
    if o.sim:
        lines.append("ecco_dongle_sim:")
        lines.append(f"  scenario: {o.sim_scenario}")
        lines.append(f"  tz: {o.time_zone}")
        for k, v in o.sim_options.items():
            lines.append(f"  {k}: {json.dumps(v)}")
    if o.stubs:
        lines += ["sun:", "ecco_ext_stubs:", f"  profile: {o.stubs_profile}"]
    if o.extra_yaml:
        txt = Path(o.extra_yaml).read_text(encoding="utf-8") if Path(o.extra_yaml).is_file() else o.extra_yaml
        lines.append(txt.rstrip("\n"))
    return "\n".join(lines) + "\n"


SIM_MODELS = ("ecco_r1_contract.py", "f4_model.py", "safe_release_model.py", "r1_small_model.py", "fallback_profile_v2.py", "urm_model.py",
              "fallback_capture.py", "fallback_profile.py", "fallback_durable.py", "gentle_charge_model.py",
              "ecco_entity_contract.json")


def install_sim(cfg: Path, src: Path, registry_dir: str = "") -> None:
    """(Re)install the dongle simulator into <cfg>/custom_components and the SOURCE's registry models next to it (so the simulator answers
    the contract of the tree under test, not of the harness's own tree). The instance must be stopped: Python keeps the old modules."""
    dst = cfg / "custom_components" / "ecco_dongle_sim"
    if dst.exists():
        shutil.rmtree(dst)
    (cfg / ".storage" / "ecco_dongle_sim.state").unlink(missing_ok=True)      # a snapshot of an older model must never be loaded into a newer one
    shutil.copytree(paths.SIM_SRC, dst, ignore=shutil.ignore_patterns("__pycache__", "tests"))
    regenerate_entities(dst, src)
    reg = Path(registry_dir) if registry_dir else src / "registry"
    mdl = dst / "models"
    mdl.mkdir(exist_ok=True)
    for fn in SIM_MODELS:
        if (reg / fn).is_file():
            shutil.copyfile(reg / fn, mdl / fn)


def regenerate_entities(dst: Path, src: Path) -> dict:
    """The simulator answers the SOURCE under test: when the source holds the firmware YAML the instance's entities.json is generated from IT (the ESPHome definition is the entity contract of the real
    dongle), so a firmware that adds, removes or changes an entity is followed with no manual step. A source without firmware keeps the bundled list. Returns what was done (also written to
    <sim>/ENTITIES_SOURCE.json of the instance)."""
    fw = src / "firmware" / "ecco_clock_dongle_stage3_4_free_power.yaml"
    info: dict = {"from": "bundled entities.json (the source holds no firmware YAML)"}
    if fw.is_file():
        import sys

        sys.path.insert(0, str(paths.SIM_SRC.parent))
        import gen_dongle_entities as g

        device, slug, rows = g.build_rows(str(fw))
        old = json.loads((dst / "entities.json").read_text(encoding="utf-8"))["entities"]
        (dst / "entities.json").write_text(json.dumps({"device_name": device, "slug": slug, "entities": rows}, indent=0, sort_keys=True), encoding="utf-8", newline="\n")
        info = {"from": "the firmware YAML of the source", "entities": len(rows), "bundled": len(old),
                "added": sorted({r["entity_id"] for r in rows} - {r["entity_id"] for r in old})[:50], "removed": sorted({r["entity_id"] for r in old} - {r["entity_id"] for r in rows})[:50]}
    (dst / "ENTITIES_SOURCE.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    return info


def seed_provenance(seed_dir: Path, digest_now: str, registry_copy: Path) -> dict:
    """A seed carries the entity registry of the instance that made it. Home Assistant keeps a registered entity id, so a seed made from a DIFFERENT package set can carry ids the new packages
    would not choose (a script that failed validation is registered under an id derived from its alias: script.ecco_alert_reset then does not exist after the package is fixed). This reports whether the seed
    was made from the same packages and names every script whose registered id is not script.<key>; it prints a warning and the result is recorded in the manifest. Nothing is changed."""
    note: dict = {"seed": seed_dir.name, "same_packages": None, "script_ids_not_key": []}
    src = seed_dir / "source.json"
    if src.is_file():
        s = json.loads(src.read_text(encoding="utf-8"))
        note["made_from"] = (s.get("src_info") or {}).get("commit")
        note["same_packages"] = s.get("packages_digest_sha256") == digest_now
    try:
        reg = json.loads(registry_copy.read_text(encoding="utf-8"))
        for e in reg["data"]["entities"]:
            if e.get("platform") == "script" and e.get("unique_id") and e.get("entity_id") != "script." + e["unique_id"]:
                note["script_ids_not_key"].append({"unique_id": e["unique_id"], "entity_id": e["entity_id"]})
    except (OSError, KeyError, ValueError):
        pass
    if note["same_packages"] is False or note["same_packages"] is None or note["script_ids_not_key"]:
        import sys

        print("WARNING seed %s: same packages %s; %d script(s) registered under an id that is not script.<key> (%s). Entity ids the dashboards use may not exist in this instance; "
              "make the seed from the SAME source (snapshot-state of an instance built from it)." % (note["seed"], note["same_packages"], len(note["script_ids_not_key"]),
                                                                   ", ".join(x["unique_id"] for x in note["script_ids_not_key"][:3])), file=sys.stderr)
    return note


def install_stubs(cfg: Path) -> None:
    dst = cfg / "custom_components" / "ecco_ext_stubs"
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(paths.STUBS_SRC, dst, ignore=shutil.ignore_patterns("__pycache__", "tests"))


def build_config(o: BuildOptions) -> dict:
    allowed = paths.allowed_ports(o.lane)
    if allowed and o.port not in allowed:
        raise SystemExit(f"port {o.port} is not one of lane {o.lane}'s ports {allowed}")
    src = Path(o.src)
    inst = paths.instance_dir(o.lane, o.name)
    cfg = paths.config_dir(o.lane, o.name)
    run = paths.run_dir(o.lane, o.name)
    for p in (inst, cfg, run):
        paths.assert_writable(p, o.lane)
    if (run / "pid").exists():
        raise SystemExit(f"{o.name} has a pid file ({run / 'pid'}); stop it before rebuilding")
    if cfg.exists():
        shutil.rmtree(cfg)
    (cfg / "packages").mkdir(parents=True)
    run.mkdir(parents=True, exist_ok=True)
    pkgs = select_packages(src, o.include, o.exclude)
    for f in pkgs:
        shutil.copyfile(f, cfg / "packages" / f.name)
    # secrets: a random TEST value for every !secret the selected packages (and the extra yaml) name
    names: dict[str, str] = {}
    for f in pkgs:
        for m in SECRET_RE.finditer(f.read_text(encoding="utf-8")):
            names[m.group(1)] = ""
    for n in names:
        names[n] = ("ecco_iso_" + _secrets.token_hex(16)) if "webhook" in n else ("iso_test_" + _secrets.token_hex(12))
    (cfg / "secrets.yaml").write_text("".join(f"{k}: {v}\n" for k, v in names.items()) or "# no secrets named by the packages\n", encoding="utf-8")
    (cfg / "secrets.yaml").chmod(0o600)
    # dashboards
    dash_present: list[str] = []
    dsrc = src / "home-assistant" / "dashboards"
    if o.dashboards and dsrc.is_dir():
        (cfg / "ecco" / "dashboards").mkdir(parents=True)
        for f in sorted(dsrc.glob("*.yaml")):
            shutil.copyfile(f, cfg / "ecco" / "dashboards" / f.name)
        for slug, (fn, *_r) in PRODUCT_DASHBOARDS.items():
            if (dsrc / fn).is_file():
                dash_present.append(slug)
    # custom components of the source
    (cfg / "custom_components").mkdir(exist_ok=True)
    for c in o.custom:
        cs = src / "custom_components" / c
        if not cs.is_dir():
            raise SystemExit(f"custom component {c} not in the source")
        shutil.copytree(cs, cfg / "custom_components" / c, ignore=shutil.ignore_patterns("__pycache__", "tests"))
    for spec in o.www:
        sp, _, nm = spec.partition("::")
        sp_path = Path(sp)
        if not sp_path.is_dir():
            raise SystemExit(f"--www {sp}: not a folder")
        shutil.copytree(sp_path, cfg / "www" / (nm or sp_path.name), ignore=shutil.ignore_patterns("__pycache__", ".git", "node_modules"))
    seed_note: dict = {}
    if o.seed:
        sd = paths.lane_dir(o.lane) / "seeds" / o.seed / "core.restore_state"
        if not sd.is_file():
            raise SystemExit(f"no seed {o.seed} ({sd}): create it with `snapshot-state --name <stopped instance> --label {o.seed}`")
        (cfg / ".storage").mkdir(exist_ok=True)
        shutil.copyfile(sd, cfg / ".storage" / "core.restore_state")
        if (sd.parent / "core.entity_registry").is_file():
            shutil.copyfile(sd.parent / "core.entity_registry", cfg / ".storage" / "core.entity_registry")
        seed_note = seed_provenance(sd.parent, _digest(pkgs), cfg / ".storage" / "core.entity_registry")
    kit_names: list[str] = []
    for kit in o.custom_kits:
        cc = Path(kit) / "custom_components"
        if not cc.is_dir():
            raise SystemExit(f"{kit} holds no custom_components folder")
        for comp in sorted(p for p in cc.iterdir() if p.is_dir()):
            shutil.copytree(comp, cfg / "custom_components" / comp.name, ignore=shutil.ignore_patterns("__pycache__", "tests"))
            kit_names.append(comp.name)
    if o.sim:
        install_sim(cfg, src, o.registry_dir)
    if o.stubs:
        install_stubs(cfg)
    if o.netns:
        (inst / ".netns").write_text("offline-namespace start (ha_offline_start.sh)\n")
    elif (inst / ".netns").exists():
        (inst / ".netns").unlink()
    (cfg / "configuration.yaml").write_text(_config_text(o, cfg, dash_present), encoding="utf-8")
    manifest = {
        "built_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "lane": o.lane, "name": o.name, "port": o.port,
        "src": str(src), "packages": [f.name for f in pkgs],
        "packages_digest_sha256": _digest(pkgs),
        "excluded": [f.name for f in (src / "home-assistant" / "packages").glob("*.yaml") if f not in pkgs],
        "secret_names": sorted(names),
        "sim": o.sim, "sim_scenario": o.sim_scenario if o.sim else None, "dashboards": dash_present, "custom": o.custom + kit_names,
        "stubs": o.stubs, "time_zone": o.time_zone, "netns": o.netns, "www": o.www, "resources": o.resources, "seed": o.seed or None,
        "clock": o.clock or None, "src_info": o.src_info, "seed_provenance": seed_note or None,
        "evidence_class": "SIMULATED",
    }
    (run / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    return manifest
