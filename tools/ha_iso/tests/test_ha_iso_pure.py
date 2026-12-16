"""Offline tests of the pure (no Home Assistant import) parts of tools/ha_iso: YAML merge-loss scan, log parsing and
classification, declared-entity extraction, package selection, path translation, commit-tree export.

Run:  python -I -B -X utf8 tools/ha_iso/tests/test_ha_iso_pure.py        (Windows or the distribution; PyYAML only)
Convention of the repository's offline suites: check() collects FAILURES, the script exits 1 when any check failed.
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from ecco_iso import build, declared, failopen, guarded, logs, paths, probe, profiles, proc, simcheck, yamlscan  # noqa: E402

FAILURES: list[str] = []


def check(cond: bool, what: str) -> None:
    if not cond:
        FAILURES.append(what)
        print("FAIL", what)
    else:
        print("PASS", what)


# -- yamlscan: the merge-loss class ----------------------------------------------------------------------------------------
TXT = """
script:
  s1:
    fields:
      f:
        selector:
          boolean: {}
      g:
        selector:
          text:
    sequence:
      - action: x.y
        data: {}
      - {}
input_boolean:
  empty_helper: {}
  null_helper:
  named_helper:
    name: Named
template:
  - sensor:
      - name: A
        attributes: {}
        state: "1"
input_select:
  sel:
    options: [0, 1, "x", false]
automation:
  - alias: a
    triggers: []
    options: [0, 1]
"""
r = yamlscan.scan_text(TXT)
dropped = {i["path"] for i in r["items"] if i.get("dropped_by_merge")}
check("script.s1.fields.f.selector.boolean" in dropped, "empty mapping under mappings is predicted dropped (the selector case)")
check("input_boolean.empty_helper" in dropped, "an empty-mapping helper is predicted dropped")
check("input_boolean.null_helper" not in {i["path"] for i in r["items"]}, "a null helper is kept (not a mapping)")
check("script.s1.sequence.0.data" not in dropped, "an empty mapping inside a list item is NOT dropped (the merge does not recurse into list items)")
check("script.s1.sequence.1" in dropped, "an empty mapping AS a list item is dropped (remove_falsy)")
check("template.0.sensor.0.attributes" not in dropped, "an empty mapping inside a template block (list item) is not dropped")
check({"input_select.sel.options.0", "input_select.sel.options.3"} <= dropped and "input_select.sel.options.2" not in dropped,
      "falsy scalars in a list reached through mappings are predicted dropped, truthy ones kept")
check("automation.0.options.0" not in dropped, "falsy scalars inside a list item (an automation) are not touched by the merge")
a = yamlscan.scan_text("a: &x [1]\nb: *x\nc: 1\nc: 2\nd:\n  <<: {z: 1}\n")
check(len(a["anchors"]) == 1 and len(a["aliases"]) == 1, "anchors and aliases are counted")
check(len(a["duplicate_keys"]) == 1 and a["duplicate_keys"][0]["path"] == "c", "a duplicate key is found with its path")
check(len(a["merge_keys"]) == 1, "a YAML merge key is found")
with tempfile.TemporaryDirectory() as td:
    p = Path(td) / "pk.yaml"
    p.write_text("x: !secret abc\ny: !include foo.yaml\n", encoding="utf-8")
    d = yamlscan.plain_load(p)
    check(d["x"] == "<!secret:abc>" and d["y"] == "<!include:foo.yaml>", "unknown tags load as placeholders instead of failing")

# -- logs ------------------------------------------------------------------------------------------------------------------
LOG = """\x1b[33m2026-12-14 13:33:53.173+00:00 WARNING (MainThread) [aiohttp_fast_zlib] zlib_ng and isal are not available\x1b[0m
2026-12-14 13:33:53.404+00:00 ERROR (MainThread) [homeassistant.components.script] Script with alias 'ECCO ALERT - x' could not be validated and has been disabled: Only one type can be specified.
2026-12-14 13:33:54.000+00:00 ERROR (MainThread) [homeassistant.components.automation] Automation with alias 'ECCO - y' failed to setup triggers and has been disabled: bad
Traceback (most recent call last):
  File "x.py", line 1
2026-12-14 13:33:56.132+00:00 WARNING (MainThread) [homeassistant.components.sensor] Entity sensor.ecco_a (<class 'x'>) is using state class 'measurement' which is impossible considering device class ('energy')
2026-12-14 13:33:56.133+00:00 WARNING (MainThread) [homeassistant.components.sensor] Entity sensor.ecco_b (<class 'x'>) is using state class 'measurement' which is impossible considering device class ('energy')
2026-12-14 13:34:06.738+00:00 WARNING (MainThread) [homeassistant.helpers.template] Template variable warning: 'None' has no attribute 'last_changed' when rendering '{{ states.sensor.ecco_clock_dongle_x.last_changed }}'
2026-12-14 13:34:07.000+00:00 ERROR (ImportExecutor_0) [homeassistant.components.camera.img_util] Error loading libturbojpeg; Camera snapshot
2026-12-14 13:34:08.000+00:00 ERROR (MainThread) [something.unknown] mysterious thing
2026-12-14 13:34:09.000+00:00 INFO (MainThread) [homeassistant.core] fine
"""
recs = logs.parse_log(LOG)
check(len(recs) == 9, "ANSI codes are stripped and every record is parsed (got %d)" % len(recs))
check(len(recs[2]["extra"]) == 2, "traceback lines attach to their record")
check(logs.classify(recs[0])[0] == "HA_NOISE", "zlib noise is HA_NOISE")
check(logs.classify(recs[1])[0] == "OURS", "a disabled script is OURS")
check(logs.classify(recs[6])[0] == "ENVIRONMENT", "libturbojpeg is ENVIRONMENT")
check(logs.classify(recs[7])[0] == "UNCLASSIFIED", "an unknown message is UNCLASSIFIED (never silently ignored)")
s = logs.summarise(recs)
sc = [e for e in s["distinct"] if e["rule"] == "O-STATECLASS"]
check(len(sc) == 1 and sc[0]["count"] == 2 and len(sc[0]["entities"]) == 2, "entity ids are grouped into one distinct row with both entities listed")
di = logs.disabled_items(recs)
check(len(di) == 2 and di[0]["kind"] == "Script" and di[1]["part"] == "triggers", "disabled scripts and automations are extracted")
check(len(logs.template_errors(recs)) == 1, "the template warning is extracted")
check("<test-webhook-id>" in logs.redact("x ecco_iso_" + "0123456789abcdef" * 2 + " y"), "test webhook ids are redacted from reports")

# -- declared --------------------------------------------------------------------------------------------------------------
with tempfile.TemporaryDirectory() as td:
    (Path(td) / "ecco_t.yaml").write_text(
        "input_boolean:\n  ecco_a:\n    name: A\nscript:\n  ecco_s:\n    sequence: []\nautomation:\n  - alias: 'ECCO - Do It (now)'\n    triggers: []\n"
        "template:\n  - sensor:\n      - name: ECCO Thing 1\n        state: '1'\n      - state: '2'\n    binary_sensor:\n      - name: ECCO Flag\n        state: 'true'\n"
        "sensor:\n  - platform: statistics\n    name: ECCO Peak 15m\n", encoding="utf-8")
    ents, unnamed = declared.declared_entities(td)
check({"input_boolean.ecco_a", "script.ecco_s", "automation.ecco_do_it_now", "sensor.ecco_thing_1", "binary_sensor.ecco_flag", "sensor.ecco_peak_15m"} == set(ents),
      "declared entity ids follow Home Assistant's naming (got %s)" % sorted(ents))
check(len(unnamed) == 1, "a nameless template entity is reported as unnamed")

# -- build -----------------------------------------------------------------------------------------------------------------
with tempfile.TemporaryDirectory() as td:
    pk = Path(td) / "home-assistant" / "packages"
    pk.mkdir(parents=True)
    for n in ("ecco_a.yaml", "ecco_b.yaml", "ecco_battery_outlook_influx.yaml", "README.md"):
        (pk / n).write_text("x: 1\n", encoding="utf-8")
    sel = [p.name for p in build.select_packages(Path(td), ["*.yaml"], build.DEFAULT_EXCLUDE)]
    check(sel == ["ecco_a.yaml", "ecco_b.yaml"], "the InfluxDB package is excluded by default and non-yaml files are ignored (got %s)" % sel)
    sel = [p.name for p in build.select_packages(Path(td), ["ecco_a*"], [])]
    check(sel == ["ecco_a.yaml"], "include and exclude globs work")
check(build.SECRET_RE.findall("a: !secret ecco_alert_webhook_id\nb: !secret   other_1") == ["ecco_alert_webhook_id", "other_1"], "!secret names are found")

# -- build with options: zone, stubs, resources, www, kits, netns marker (a throw-away ISO_HOME) -------------------------------------------------
with tempfile.TemporaryDirectory() as td:
    home = Path(td) / "iso"
    old_home = paths.ISO_HOME
    paths.ISO_HOME = home
    try:
        src = Path(td) / "src"
        (src / "home-assistant" / "packages").mkdir(parents=True)
        (src / "home-assistant" / "dashboards").mkdir(parents=True)
        (src / "home-assistant" / "packages" / "ecco_a.yaml").write_text("input_boolean:\n  ecco_a:\n    name: A\nsecret_user: !secret iso_x\n", encoding="utf-8")
        (src / "home-assistant" / "dashboards" / "ecco_production.yaml").write_text("title: p\nviews: []\n", encoding="utf-8")
        (src / "registry").mkdir()
        card = Path(td) / "cards"
        card.mkdir()
        (card / "a.js").write_text("//", encoding="utf-8")
        kit = Path(td) / "kit" / "custom_components" / "fake_comp"
        kit.mkdir(parents=True)
        (kit / "manifest.json").write_text("{}", encoding="utf-8")
        o = build.BuildOptions(src=str(src), name="t1", port=18131, sim=False, dashboards=True, time_zone="Europe/London", stubs=True, netns=True, www=[f"{card}::ecco"],
                               resources=["/local/ecco/a.js"], custom_kits=[str(Path(td) / "kit")])
        man = build.build_config(o)
        cfgd = paths.config_dir("h1", "t1")
        cfg_txt = (cfgd / "configuration.yaml").read_text(encoding="utf-8")
        check("time_zone: Europe/London" in cfg_txt, "the instance time zone is configurable")
        check("ecco_ext_stubs:" in cfg_txt and "\nsun:" in cfg_txt and (cfgd / "custom_components" / "ecco_ext_stubs" / "manifest.json").exists(), "stubs: the block, the sun integration and the component are installed")
        check("resources:" in cfg_txt and "- url: /local/ecco/a.js" in cfg_txt and (cfgd / "www" / "ecco" / "a.js").exists(), "card resources are registered and the www folder is copied")
        check((cfgd / "custom_components" / "fake_comp" / "manifest.json").exists() and "fake_comp" in man["custom"], "a custom kit root is copied into custom_components")
        check((paths.instance_dir("h1", "t1") / ".netns").exists() and man["netns"] is True and proc.use_netns("h1", "t1"), "the offline-namespace marker is written and read back")
        o2 = build.BuildOptions(src=str(src), name="t1", port=18131, netns=False)
        build.build_config(o2)
        check(not (paths.instance_dir("h1", "t1") / ".netns").exists() and not proc.use_netns("h1", "t1"), "a rebuild without --netns removes the marker")
        cmd = proc.netns_command(Path("/c/x"), 18131, "2026-12-15T02:10:00+00:00")
        check(cmd[-2:] == ["--clock", "2026-12-15T02:10:00+00:00"] and cmd[1].endswith("ha_offline_start.sh") and Path(cmd[2]).as_posix() == "/c/x" and cmd[3] == "18131", "the offline-namespace command carries the config, the port and the clock")
    finally:
        paths.ISO_HOME = old_home

# -- profiles and the fail-open graph -----------------------------------------------------------------------------------------------
st = profiles.steps("permissive_unattended", "2026-12-15 02:10:00", "20261215")
check(any(s[2].get("value", "").startswith("inv1|d=20261215|") for s in st) and any(s[1] == "set_datetime" for s in st), "the unattended profile writes the fresh inventory record and the drill time")
try:
    profiles.steps("nope", "", "")
    check(False, "an unknown profile is refused")
except SystemExit:
    check(True, "an unknown profile is refused")
with tempfile.TemporaryDirectory() as td:
    (Path(td) / "ecco_t.yaml").write_text(
        "template:\n  - binary_sensor:\n      - name: ECCO Gate\n        state: \"{{ is_state('sensor.ecco_mid', 'OK') }}\"\n"
        "  - sensor:\n      - name: ECCO Mid\n        state: \"{{ states('sensor.ecco_clock_dongle_ecco_x') }}\"\n"
        "      - name: ECCO Island\n        state: '1'\n", encoding="utf-8")
    g = failopen.dependency_graph(Path(td))
    check(g["binary_sensor.ecco_gate"] == {"sensor.ecco_mid"} and "sensor.ecco_clock_dongle_ecco_x" in g["sensor.ecco_mid"], "the dependency graph follows the template text (got %s)" % g)
    check(failopen.path_to(g, "binary_sensor.ecco_gate", "sensor.ecco_clock_dongle_ecco_x") == ["binary_sensor.ecco_gate", "sensor.ecco_mid", "sensor.ecco_clock_dongle_ecco_x"], "the path from a permissive output to the dongle entity is found")
    perm = failopen.permissive_set({"binary_sensor.ecco_gate": ("on", None), "sensor.ecco_mid": ("OK", None), "sensor.ecco_island": ("1", None)}, g)
    check(set(perm) == {"binary_sensor.ecco_gate", "sensor.ecco_mid"}, "only outputs that depend on a dongle entity are permissive candidates (got %s)" % sorted(perm))

with tempfile.TemporaryDirectory() as td:
    # prose outside {{ }} is not a dependency; an id inside an expression is; state_attr('<id>', ...) pulls in the attribute templates of <id>
    (Path(td) / "ecco_t1b.yaml").write_text(
        "template:\n  - sensor:\n      - name: ECCO Core\n        state: \"{{ states('sensor.ecco_clock_dongle_ecco_state_only') }}\"\n"
        "        attributes:\n          fact: \"{{ states('sensor.ecco_clock_dongle_ecco_fact_src') }}\"\n"
        "      - name: ECCO Reader\n        state: \"{{ state_attr('sensor.ecco_core', 'fact') }}\"\n"
        "        attributes:\n          note: \"see sensor.ecco_clock_dongle_ecco_prose_only in the manual {{ 1 }}\"\n", encoding="utf-8")
    g2 = failopen.dependency_graph(Path(td))
    check("sensor.ecco_clock_dongle_ecco_state_only" in g2["sensor.ecco_core"] and "sensor.ecco_clock_dongle_ecco_fact_src" not in g2["sensor.ecco_core"],
          "a derived entity's value depends on its state template, not on its attribute templates (got %s)" % sorted(g2["sensor.ecco_core"]))
    check("sensor.ecco_clock_dongle_ecco_fact_src" in g2["sensor.ecco_reader"], "state_attr('<id>', ...) pulls in the attribute templates of <id> (got %s)" % sorted(g2["sensor.ecco_reader"]))
    check("sensor.ecco_clock_dongle_ecco_prose_only" not in g2["sensor.ecco_reader"] and "sensor.ecco_clock_dongle_ecco_prose_only" not in g2["sensor.ecco_core"],
          "an entity id in the prose of an attribute text is not a dependency")

with tempfile.TemporaryDirectory() as td:
    (Path(td) / "ecco_t2.yaml").write_text(
        "template:\n  - triggers:\n      - trigger: time_pattern\n        minutes: '/5'\n    sensor:\n      - name: ECCO Slow\n        state: '1'\n"
        "  - triggers:\n      - trigger: state\n        entity_id: sensor.x\n    sensor:\n      - name: ECCO Fast\n        state: '1'\n", encoding="utf-8")
    check(failopen.time_triggered(Path(td)) == {"sensor.ecco_slow"}, "a template block with a time_pattern trigger is recognised as time-triggered (not judged by the per-entity matrix)")
check(failopen.kind_of("binary_sensor.ecco_alert_cond_x", None) == "ALARM_STAYS_QUIET" and failopen.kind_of("binary_sensor.ecco_charge_start_allowed", None) == "GATE_STAYS_OPEN",
      "an alarm output and a permit output are told apart")

with tempfile.TemporaryDirectory() as td:
    (Path(td) / "ecco_t3.yaml").write_text(
        "script:\n  ecco_s_guarded:\n    sequence:\n      - condition: template\n        value_template: \"{{ is_state('binary_sensor.ecco_g', 'on') and states('sensor.ecco_clock_dongle_ecco_direct') != '' }}\"\n"
        "template:\n  - binary_sensor:\n      - name: ECCO G\n        state: \"{{ is_state('sensor.ecco_clock_dongle_ecco_deep', 'on') }}\"\n", encoding="utf-8")
    ids = {"sensor.ecco_clock_dongle_ecco_direct", "sensor.ecco_clock_dongle_ecco_deep", "sensor.ecco_clock_dongle_ecco_other"}
    check(guarded.script_dongle_deps(Path(td), "script.ecco_s_guarded", ids) == ["sensor.ecco_clock_dongle_ecco_deep", "sensor.ecco_clock_dongle_ecco_direct"],
          "a guarded script's dongle dependencies are the entities it names and those its template gates read, transitively")
check({"free_power", "dump", "gentle"} == set(guarded.SCRIPTS) and all(v["script"].startswith("script.") for v in guarded.SCRIPTS.values()), "the three guarded start scripts are listed")

# -- simcheck: the port basis against the firmware of a source, and the entity list regenerated from it ----------------------------------------------------
check(simcheck.norm_hash(b"a\r\nb\n") == simcheck.norm_hash(b"a\nb\n"), "the port-basis hash ignores the line-ending difference")
FW = """esphome:
  name: ecco-clock-dongle
  friendly_name: ECCO Clock Dongle
sensor:
  - platform: template
    name: ECCO Alpha
    unit_of_measurement: W
  - platform: template
    name: Hidden
    internal: true
binary_sensor:
  - platform: template
    name: ECCO Beta
"""
with tempfile.TemporaryDirectory() as td:
    src = Path(td) / "src"
    (src / "firmware" / "include").mkdir(parents=True)
    (src / simcheck.FW_YAML).write_text(FW, encoding="utf-8")
    (src / "firmware" / "include" / "ecco_x.h").write_text("// x\n", encoding="utf-8")
    now = simcheck.firmware_files(src)
    check(set(now) == {simcheck.FW_YAML, "firmware/include/ecco_x.h"}, "the firmware files of a source are the entity YAML and every header")
    cmp0 = simcheck.compare_files(now, dict(now))
    check(cmp0["differs"] == [] and cmp0["new"] == [] and cmp0["missing"] == [] and len(cmp0["same"]) == 2, "an identical source matches its own basis")
    (src / "firmware" / "include" / "ecco_x.h").write_text("// changed\n", encoding="utf-8")
    (src / "firmware" / "include" / "ecco_y.h").write_text("// new\n", encoding="utf-8")
    cmp1 = simcheck.compare_files(simcheck.firmware_files(src), now)
    check(cmp1["differs"] == ["firmware/include/ecco_x.h"] and cmp1["new"] == ["firmware/include/ecco_y.h"], "a changed header and a new header are named")
    dst = Path(td) / "sim"
    dst.mkdir()
    (dst / "entities.json").write_text('{"device_name": "x", "slug": "x", "entities": [{"entity_id": "sensor.ecco_clock_dongle_old"}]}', encoding="utf-8")
    info = build.regenerate_entities(dst, src)
    import json as _json

    got = {r["entity_id"] for r in _json.loads((dst / "entities.json").read_text(encoding="utf-8"))["entities"]}
    check(got == {"sensor.ecco_clock_dongle_ecco_alpha", "binary_sensor.ecco_clock_dongle_ecco_beta"} and info["removed"] == ["sensor.ecco_clock_dongle_old"], "the instance's entity list is generated from the source's firmware (internal entities left out) (got %s)" % sorted(got))
    nofw = Path(td) / "nofw"
    nofw.mkdir()
    (dst / "entities.json").write_text('{"device_name": "x", "slug": "x", "entities": []}', encoding="utf-8")
    info2 = build.regenerate_entities(dst, nofw)
    check("bundled" in info2["from"], "a source without firmware keeps the bundled entity list")
basis = simcheck.load_basis()
check(basis.get("commit", "").startswith("6650f56") and len(basis.get("files", {})) >= 20 and simcheck.FW_YAML in basis["files"], "the simulator ships its port basis (the firmware files it was last made to agree with)")

from ecco_iso import inventory  # noqa: E402

with tempfile.TemporaryDirectory() as td:
    (Path(td) / "d.yaml").write_text('content: "<div>input_select.ecco_a<br>input_boolean.ecco_b<br>sensor.ecco_c</div>"\n  x: sensor.ecco_d_ ~ n\n', encoding="utf-8")
    import collections

    r = collections.defaultdict(lambda: {"files": set(), "lines": []})
    inventory._scan_file(Path(td) / "d.yaml", r, "dashboard")
    ids = sorted(k for k, _dyn in r)
    check({"input_select.ecco_a", "input_boolean.ecco_b", "sensor.ecco_c"} <= set(ids), "two ids a few characters apart ('<br>') are both found by the inventory scan (got %s)" % ids)

# -- seed provenance ---------------------------------------------------------------------------------------------------------------------------------------
with tempfile.TemporaryDirectory() as td:
    import json as _j

    sd = Path(td) / "seedx"
    sd.mkdir()
    (sd / "source.json").write_text(_j.dumps({"packages_digest_sha256": "aaa", "src_info": {"commit": "abc"}}), encoding="utf-8")
    regp = Path(td) / "reg.json"
    regp.write_text(_j.dumps({"data": {"entities": [
        {"platform": "script", "unique_id": "ecco_alert_reset", "entity_id": "script.ecco_alert_owner_reset_after_verification_clears_the_alert_latches_only"},
        {"platform": "script", "unique_id": "ecco_ok", "entity_id": "script.ecco_ok"}]}}), encoding="utf-8")
    n1 = build.seed_provenance(sd, "bbb", regp)
    check(n1["same_packages"] is False and n1["made_from"] == "abc" and [x["unique_id"] for x in n1["script_ids_not_key"]] == ["ecco_alert_reset"],
          "a seed made from other packages is reported, with the script registered under an id that is not script.<key> (got %s)" % n1)
    n2 = build.seed_provenance(sd, "aaa", regp)
    check(n2["same_packages"] is True, "a seed made from the same packages is recognised")

from ecco_iso import matrix  # noqa: E402

check(all(matrix._ok_class("sensor.ecco_x", w, None) is True for w in ("ATTENDED_READY", "UNATTENDED_READY", "CLEAR", "IN_SYNC", "Healthy", "TRUSTED")),
      "the permit words of the readiness gate, the schedule gates and the sync sensor are OK-class (they must be in the fail-open baseline)")
check(all(matrix._ok_class("sensor.ecco_x", w, None) is False for w in ("NOT_READY", "RECOVERY_LATCH", "BLOCKED", "DONGLE_UNREADABLE")),
      "the refusal words are not OK-class (NOT_READY ends in _READY but is a refusal)")

rep = {"baseline_fully_permissive": True, "times_s": [3, 65], "elapsed_s": 5, "baseline": {"sensor.ecco_readiness_gentle": "ATTENDED_READY", "sensor.ecco_schedule_gate_dump": "CLEAR"},
       "rows": [{"entity": "ecco_grid_power_ct_clamp", "condition": "unavailable",
                 "reads": {"3": {"sensor.ecco_readiness_gentle": "ATTENDED_READY", "sensor.ecco_schedule_gate_dump": "CLEAR"},
                           "65": {"sensor.ecco_readiness_gentle": "NOT_READY", "sensor.ecco_schedule_gate_dump": "CLEAR"}}}]}
md = probe.render(rep, "t")
check("readiness_gentle: ATTENDED_READY -> NOT_READY (65 s)" in md and "schedule_gate_dump" in md.split("|")[-2], "the probe report names the output that closed late with its delay and the one that never changed")

steady = {"binary_sensor.ecco_time_trusted_for_leases": ("on", None), "sensor.ecco_time_trust": ("TRUSTED", None), "sensor.ecco_grid_power": ("450.0", None), "binary_sensor.ecco_alert_cond_x": ("off", "problem")}
now = {"binary_sensor.ecco_time_trusted_for_leases": ("off", None), "sensor.ecco_time_trust": ("UNTRUSTED", None), "sensor.ecco_grid_power": ("452.0", None), "binary_sensor.ecco_alert_cond_x": ("on", "problem")}
check(matrix.recovering_permits(steady, now) == {"binary_sensor.ecco_time_trusted_for_leases", "sensor.ecco_time_trust", "binary_sensor.ecco_alert_cond_x"},
      "a permit that was open at the steady baseline and is closed now is RECOVERING and is not judged (a drifting measurement is not held back)")

check(logs.classify({"logger": "homeassistant.components.switch", "msg": "Ignored unload request for config entry  (01ABC) in marketplace.switch; no platform is loaded"})[0] == "HARNESS",
      "the unload notice of a network entry the harness removed is a harness line, not an unclassified warning")

# -- driver ----------------------------------------------------------------------------------------------------------------
import iso  # noqa: E402

check(iso.to_wsl("C:/ECCO/x") == "/mnt/c/ECCO/x" and iso.to_wsl("C:\\ECCO\\x") == "/mnt/c/ECCO/x" and iso.to_wsl("--flag") == "--flag" and iso.to_wsl("/home/a") == "/home/a",
      "Windows paths translate to /mnt paths, other arguments pass through")

repo = HERE.parents[2]
try:
    import os

    os.environ["ECCO_ISO_SCRATCH"] = tempfile.mkdtemp(prefix="isoexp_", dir=os.environ.get("TEMP"))
    iso.SCRATCH = Path(os.environ["ECCO_ISO_SCRATCH"])
    path, info = iso.export_commit(f"{repo}@HEAD")
    check((Path(path) / "home-assistant" / "packages").is_dir() and len(info["commit"]) == 40, "a commit tree exports with git plumbing only")
    pkgs = sorted((Path(path) / "home-assistant" / "packages").glob("*.yaml"))
    check(len(pkgs) > 30, "the exported tree holds the packages (%d)" % len(pkgs))
except Exception as e:  # noqa: BLE001
    check(False, f"commit export raised {type(e).__name__}: {e}")

# -- the isolation guard (run_hass.py --guard-selftest exits before Home Assistant is imported, so it runs anywhere) ------------------------------------
import json as _json
import subprocess

r = subprocess.run([sys.executable, "-B", str(HERE.parent / "ecco_iso" / "run_hass.py"), "x", "--guard-selftest"], capture_output=True, text=True)
try:
    gs = _json.loads(r.stdout.strip().splitlines()[-1])
except Exception:  # noqa: BLE001
    gs = {}
check(r.returncode == 0 and gs.get("ok") is True, "the isolation guard refuses a non-loopback connect and a name lookup and lets loopback through (%s)" % gs)
check(gs.get("public_connect") == "refused" and gs.get("name_lookup") == "refused", "both refusals are the guard's own (not a network error)")

if FAILURES:
    print(f"\n{len(FAILURES)} FAILED")
    sys.exit(1)
print("\nALL PASS")
