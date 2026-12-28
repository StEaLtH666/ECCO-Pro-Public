"""Offline suite: the deployment manifest lists the right packages, in full and closed (pull request 96 coverage gap TM-G1).

deployment/ha-manifest.yaml is the list the deploy tool copies to the house. Before 28 Dec 2026 the list lacked all eight packages of the automatic path while the schedule gate it already named needs two
of them, and no suite failed: the manifest was pinned as text only. A list that leaves out the permission package disarms every armed schedule; one that leaves out the lease guard silently removes the soft
guard. This suite PARSES the real manifest and the real packages and proves, with the list changed in memory (nothing on disk is touched):

  [1] complete    every package file in home-assistant/packages is a listed source exactly once, except ecco_tou_schedule.yaml, which must NOT be listed; every listed source exists; every destination is
                  /config/packages/<same file name>; the method is ssh_file_copy; nobody lists a file twice; the eight packages of pull request 96 carry the recorded restart flag
  [2] closed      every ecco entity that a LISTED package reads is defined by a listed package, with exactly ONE exception that is pinned: the two entities of the manual TOU schedule package
                  (binary_sensor.ecco_tou_schedule_valid and sensor.ecco_tou_slot_1_start_minute, read by ecco_runtime_config.yaml, defined only in the unlisted ecco_tou_schedule.yaml)
  [3] who needs whom   the schedule gate reads entities defined by the permission package and the export permission package; the changed Free Power schedule reads the permission and the session package;
                  the lease guard reads the permission and session packages: so they must all be in the list (this is the "install them together" rule, derived from the code and not from a comment)
  [4] the comment the group comment above the eight stanzas states the install-together rule (a text pin, labelled as one)
  [6] no twice   no helper, script or template entity and no automation id is defined by two packages (the package merge model computes this list and the older suite discards it)
  [5] mutation    take each of the eight out of the list, one at a time: completeness catches every one; closure catches the five that others read (permission, export permission, evidence, sessions, lease
                  guard) and does NOT catch messages, value and night plan (the reason completeness is needed too); a changed destination, method or restart flag and a duplicate stanza are caught

Test-only. No Home Assistant, no network, no hardware. I/O: reads repo files.
"""
from __future__ import annotations

import copy
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


class TolerantLoader(yaml.SafeLoader):
    """A package may carry a !secret tag; it is read as its text (nothing is resolved)."""


TolerantLoader.add_multi_constructor("!", lambda loader, suffix, node: loader.construct_scalar(node) if isinstance(node, yaml.ScalarNode) else None)

MANIFEST_PATH = ROOT / "deployment" / "ha-manifest.yaml"
MANIFEST_TEXT = MANIFEST_PATH.read_text(encoding="utf-8")
MANIFEST = yaml.safe_load(MANIFEST_TEXT)
PKG_DIR = ROOT / "home-assistant" / "packages"
TRACKED = sorted(p.name for p in PKG_DIR.glob("*.yaml"))
NOT_LISTED = "ecco_tou_schedule.yaml"
EIGHT = {
    "ecco_auto_evidence.yaml": True,
    "ecco_export_permission.yaml": True,
    "ecco_auto_value.yaml": False,
    "ecco_auto_permission.yaml": True,
    "ecco_night_plan.yaml": False,
    "ecco_auto_sessions.yaml": True,
    "ecco_auto_messages.yaml": True,
    "ecco_lease_guard_auto.yaml": True,
}
CLOSURE_EXCEPTION = {"binary_sensor.ecco_tou_schedule_valid", "sensor.ecco_tou_slot_1_start_minute"}

HELPERS = ("input_boolean", "input_number", "input_text", "input_datetime", "input_select", "counter", "timer")
REF = re.compile(r"\b(?:sensor|binary_sensor|input_boolean|input_number|input_text|input_datetime|input_select|script|button|number|select|switch)\.ecco_[a-z0-9_]*[a-z0-9](?![a-z0-9_])")


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def defined_by(doc: dict) -> set[str]:
    """The entity ids a package defines: its helpers, scripts and template entities (by name and by unique id)."""
    out: set[str] = set()
    for dom in HELPERS:
        for key in (doc.get(dom) or {}):
            out.add(f"{dom}.{key}")
    for key in (doc.get("script") or {}):
        out.add(f"script.{key}")
    for blk in (doc.get("template") or []):
        if not isinstance(blk, dict):
            continue
        for dom in ("sensor", "binary_sensor", "button", "number", "select", "switch"):
            for ent in (blk.get(dom) or []):
                if isinstance(ent, dict):
                    if ent.get("name"):
                        out.add(f"{dom}.{slug(str(ent['name']))}")
                    if ent.get("unique_id"):
                        out.add(f"{dom}.{ent['unique_id']}")
    return out


def reads_of(text: str) -> set[str]:
    """The ecco entity ids a package text names outside its comments. The dongle's own entities are the firmware's business and are left out."""
    body = re.sub(r"(?m)^\s*#.*$", "", text)
    return {m for m in REF.findall(body) if "ecco_clock_dongle" not in m}


DEFS: dict[str, set[str]] = {}
READS: dict[str, set[str]] = {}
for name in TRACKED:
    txt = (PKG_DIR / name).read_text(encoding="utf-8")
    DEFS[name] = defined_by(yaml.load(txt, Loader=TolerantLoader) or {})
    READS[name] = reads_of(txt)
ALL_DEFINED = set().union(*DEFS.values())
EXTERNAL = set().union(*READS.values()) - ALL_DEFINED         # read by some package and defined by none: the intelligence, the dongle's helpers and Home Assistant itself


def listed_names(stanzas: list) -> list[str]:
    return [Path(s["source"]).name for s in stanzas]


def completeness(stanzas: list) -> list[str]:
    """Every problem of the list as a plain word, [] when it is complete and well formed."""
    bad: list[str] = []
    names = listed_names(stanzas)
    for n in TRACKED:
        if n == NOT_LISTED:
            if n in names:
                bad.append(f"{n} must not be listed")
        elif names.count(n) != 1:
            bad.append(f"{n} listed {names.count(n)} times")
    for n in names:
        if n not in TRACKED:
            bad.append(f"{n} is listed but is not a package file")
    dests = [s["destination"] for s in stanzas]
    for dst in set(dests):
        if dests.count(dst) != 1:
            bad.append(f"destination {dst} twice")
    for s in stanzas:
        n = Path(s["source"]).name
        if s["source"] != f"home-assistant/packages/{n}":
            bad.append(f"{n} source path")
        if s["destination"] != f"/config/packages/{n}":
            bad.append(f"{n} destination")
        if s["method"] != "ssh_file_copy":
            bad.append(f"{n} method")
        if not isinstance(s.get("restart_required"), bool):
            bad.append(f"{n} restart flag")
        if n in EIGHT and s.get("restart_required") != EIGHT[n]:
            bad.append(f"{n} restart flag is not the recorded {EIGHT[n]}")
    for n in EIGHT:
        if names.count(n) != 1:
            bad.append(f"{n} of the automatic path not listed once")
    return bad


def closure_gap(stanzas: list) -> set[str]:
    """Entities that a LISTED package reads and that only an UNLISTED package defines."""
    names = set(listed_names(stanzas)) & set(TRACKED)
    listed_defs = set().union(*(DEFS[n] for n in names)) if names else set()
    listed_reads = set().union(*(READS[n] for n in names)) if names else set()
    return {e for e in (listed_reads - listed_defs) if e in ALL_DEFINED}


def needs(pkg: str) -> set[str]:
    """The packages that define something this package reads (never itself)."""
    out: set[str] = set()
    for e in READS[pkg]:
        for n in TRACKED:
            if n != pkg and e in DEFS[n]:
                out.add(n)
    return out


STANZAS = MANIFEST["home_assistant_packages"]

print("[1] complete")
check("the manifest has a package list and every stanza has the four keys", isinstance(STANZAS, list) and all({"source", "destination", "method", "restart_required"} <= set(s) for s in STANZAS), str(len(STANZAS)))
check("every package file is listed exactly once, ecco_tou_schedule.yaml is not, destinations, methods and the eight restart flags are right", completeness(STANZAS) == [], str(completeness(STANZAS)))
check("every listed source file exists", all((ROOT / s["source"]).is_file() for s in STANZAS), str([s["source"] for s in STANZAS if not (ROOT / s["source"]).is_file()]))
check("the eight packages of the automatic path are in the list (none missing) with the flags recorded for them", [(Path(s["source"]).name, s["restart_required"]) for s in STANZAS if Path(s["source"]).name in EIGHT and EIGHT[Path(s["source"]).name] == s["restart_required"]] != [] and len([s for s in STANZAS if Path(s["source"]).name in EIGHT]) == 8, "")
check("exactly the manual TOU package is left out of the list", sorted(set(TRACKED) - set(listed_names(STANZAS))) == [NOT_LISTED], str(sorted(set(TRACKED) - set(listed_names(STANZAS)))))

print("[2] closed")
gap = closure_gap(STANZAS)
check("every ecco entity read by a listed package is defined by a listed package, except the two TOU entities (pinned)", gap == CLOSURE_EXCEPTION, str(sorted(gap)))
check("those two are defined only by the unlisted TOU package and read only by the runtime config package", all(DEFS["ecco_tou_schedule.yaml"] >= {e} for e in CLOSURE_EXCEPTION) and {n for n in TRACKED if READS[n] & CLOSURE_EXCEPTION and n != "ecco_tou_schedule.yaml"} == {"ecco_runtime_config.yaml"}, "")
check("the only entity of the automatic path's own namespace that no package defines is the Dump advice sensor the intelligence must publish one day (the parked Dump arranger reads it; today nobody publishes it)",
      sorted(e for e in EXTERNAL if "ecco_auto_" in e) == ["sensor.ecco_auto_dump_advice"], str(sorted(e for e in EXTERNAL if "ecco_auto_" in e)))

print("[3] who needs whom (derived from the code)")
gate_needs = needs("ecco_schedule_gate.yaml")
check("the schedule gate needs the permission package and the export permission package", {"ecco_auto_permission.yaml", "ecco_export_permission.yaml"} <= gate_needs, str(sorted(gate_needs)))
check("the changed Free Power schedule needs the permission package and the session package", {"ecco_auto_permission.yaml", "ecco_auto_sessions.yaml"} <= needs("ecco_free_power_schedule.yaml"), str(sorted(needs("ecco_free_power_schedule.yaml"))))
check("the lease guard needs the permission and session packages; the session and message packages need the permission and evidence packages", {"ecco_auto_permission.yaml", "ecco_auto_sessions.yaml"} <= needs("ecco_lease_guard_auto.yaml") and {"ecco_auto_permission.yaml", "ecco_auto_evidence.yaml"} <= needs("ecco_auto_sessions.yaml") and {"ecco_auto_permission.yaml", "ecco_auto_evidence.yaml"} <= needs("ecco_auto_messages.yaml"), "")
check("the export permission package needs the evidence package", "ecco_auto_evidence.yaml" in needs("ecco_export_permission.yaml"), str(sorted(needs("ecco_export_permission.yaml"))))
check("every package that those need is in the list", all(n in listed_names(STANZAS) for p in ("ecco_schedule_gate.yaml", "ecco_free_power_schedule.yaml", "ecco_lease_guard_auto.yaml", "ecco_auto_sessions.yaml", "ecco_auto_messages.yaml", "ecco_auto_permission.yaml", "ecco_export_permission.yaml") for n in needs(p)), "")

print("[4] the group comment (a text pin)")
low = MANIFEST_TEXT.lower()
for need in ("the automatic path of pull request 96", "install them together", "one deployment", "ecco_schedule_gate.yaml refuses by design when its partners are missing", "without ecco_auto_permission.yaml every armed schedule is disarmed",
             "without ecco_export_permission.yaml every dump"):
    check(f"PIN the manifest says: {need!r}", need in low, "")

print("[5] mutation")
check("control: the real list is complete and closed except the pinned exception", completeness(STANZAS) == [] and closure_gap(STANZAS) == CLOSURE_EXCEPTION, "")
for name in EIGHT:
    mut = [s for s in STANZAS if Path(s["source"]).name != name]
    comp = completeness(mut)
    gap2 = closure_gap(mut) - CLOSURE_EXCEPTION
    check(f"mutant caught by completeness: {name} taken out of the list", bool(comp) and any(name in c for c in comp), str(comp[:3]))
    if name in ("ecco_auto_permission.yaml", "ecco_export_permission.yaml", "ecco_auto_evidence.yaml", "ecco_auto_sessions.yaml", "ecco_lease_guard_auto.yaml"):
        check(f"mutant caught by closure as well: {name} taken out of the list leaves entities that others read undefined", bool(gap2), str(sorted(gap2)[:3]))
    else:
        check(f"closure alone cannot see {name} (nothing reads it): completeness is what catches it", gap2 == set(), str(sorted(gap2)[:3]))
dup = copy.deepcopy(STANZAS) + [copy.deepcopy(next(s for s in STANZAS if s["source"].endswith("ecco_auto_permission.yaml")))]
check("mutant caught: a stanza listed twice", bool(completeness(dup)), str(completeness(dup)[:2]))
for key, newval in (("destination", "/config/packages/other_name.yaml"), ("method", "scp"), ("restart_required", False)):
    mut = copy.deepcopy(STANZAS)
    tgt = next(s for s in mut if s["source"].endswith("ecco_auto_permission.yaml"))
    tgt[key] = newval
    check(f"mutant caught: the permission stanza's {key} changed", bool(completeness(mut)), str(completeness(mut)[:2]))
mut = copy.deepcopy(STANZAS) + [{"source": "home-assistant/packages/ecco_tou_schedule.yaml", "destination": "/config/packages/ecco_tou_schedule.yaml", "method": "ssh_file_copy", "restart_required": True}]
check("mutant caught: the TOU package listed after all (it is installed by its own route)", bool(completeness(mut)), str(completeness(mut)[:2]))

print("[6] no definition twice (the package merge model of test_ha_package_merge_safe.py computes the duplicates and throws the list away)")
AUTO_IDS: dict[str, list[str]] = {}
for _n in TRACKED:
    _doc = yaml.load((PKG_DIR / _n).read_text(encoding="utf-8"), Loader=TolerantLoader) or {}
    _a = _doc.get("automation") or []
    for _x in ([_a] if isinstance(_a, dict) else _a):
        if isinstance(_x, dict) and _x.get("id"):
            AUTO_IDS.setdefault(str(_x["id"]), []).append(_n)


def duplicates(defs: dict[str, set[str]]) -> dict[str, list[str]]:
    seen: dict[str, list[str]] = {}
    for pkg_name, ents in defs.items():
        for e in ents:
            seen.setdefault(e, []).append(pkg_name)
    return {e: v for e, v in seen.items() if len(v) > 1}


check("no helper, script or template entity is defined by two packages (643 entities at the time of writing)", duplicates(DEFS) == {} and sum(len(v) for v in DEFS.values()) >= 600, str(list(duplicates(DEFS))[:3]))
check("no automation id is used by two packages (101 ids at the time of writing)", all(len(v) == 1 for v in AUTO_IDS.values()) and len(AUTO_IDS) >= 100, str([k for k, v in AUTO_IDS.items() if len(v) > 1][:3]))
mut_defs = {k: set(v) for k, v in DEFS.items()}
mut_defs["ecco_night_plan.yaml"].add(sorted(DEFS["ecco_auto_permission.yaml"])[0])
check("mutant caught: an entity of the permission package defined in a second package is reported", len(duplicates(mut_defs)) == 1, str(duplicates(mut_defs)))

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED in the manifest closure suite:")
    for failure in FAILURES:
        print("  -", failure)
    sys.exit(1)
print("all the manifest closure checks passed")
